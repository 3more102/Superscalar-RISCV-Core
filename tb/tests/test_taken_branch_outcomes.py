from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"reference_model"),str(ROOT/"scripts")]
from rv32im_model import RV32IM
from pipeline_model import simulate_dynamic
import riscv_encode as E


def test_taken_branch_to_sequential_pc_still_redirects():
    for op,a,b in ((E.beq,1,1),(E.bne,1,2),(E.blt,-1,1),(E.bge,1,-1),(E.bltu,1,-1),(E.bgeu,-1,1)):
        w=[E.addi(1,0,a),E.addi(2,0,b),op(1,2,4),E.addi(3,0,9),E.EBREAK]
        m=RV32IM(w).run()
        assert m.regs[3]==9 and m.trap=="breakpoint"
        for dual in (False,True):
            t=simulate_dynamic(m,enable_dual=dual)
            assert t.branch_count==1 and t.mispredict_count==1 and t.redirect_bubbles==2
        assert m.taken_branch_commits=={2}


def test_not_taken_same_destination_no_redirect():
    for op,a,b in ((E.beq,1,2),(E.bne,1,1),(E.blt,1,-1),(E.bge,-1,1),(E.bltu,-1,1),(E.bgeu,1,-1)):
        m=RV32IM([E.addi(1,0,a),E.addi(2,0,b),op(1,2,4),E.addi(3,0,9),E.EBREAK]).run()
        t=simulate_dynamic(m)
        assert t.branch_count==1 and t.mispredict_count==0 and t.redirect_bubbles==0
        assert m.taken_branch_commits==set()


def test_repeated_dynamic_branch_retains_per_commit_outcomes():
    # Loop through a fallthrough-target BNE twice, first taken then not.
    w=[E.addi(1,0,2),E.addi(2,0,0),E.addi(1,1,-1),E.bne(1,0,4),
       E.addi(2,2,1),E.bne(1,0,-12),E.EBREAK]
    m=RV32IM(w).run()
    branch_indices=[i for i,c in enumerate(m.commits) if c.instr&0x7f==0x63]
    t=simulate_dynamic(m)
    assert (t.branch_count,t.mispredict_count,t.redirect_bubbles)==(4,2,4)
    assert [i in m.taken_branch_commits for i in branch_indices]==[True,True,False,False]
    assert len(m.taken_branch_commits)==2
    assert m.regs[2]==2


def test_branch_trap_is_not_retired_or_recorded_as_taken():
    m=RV32IM([E.beq(0,0,2),E.EBREAK]).run()
    assert m.trap=="instruction_misaligned" and m.pc==0
    assert not m.commits and not m.taken_branch_commits
    assert simulate_dynamic(m).mispredict_count==0

def test_directed_fixture_exercises_all_six_fallthrough_branch_outcomes():
    from rv32im_model import load_hex
    m=RV32IM(load_hex(ROOT/"sw/hex/43_taken_fallthrough_branch.hex")).run()
    t=simulate_dynamic(m)
    assert (t.branch_count,t.mispredict_count,t.redirect_bubbles)==(12,6,12)
    assert m.taken_branch_commits=={2,4,6,8,10,12}
    assert m.regs[3]==9 and m.pc==60

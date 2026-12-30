"""Model both slots' external wait hazards at load/divider release."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'reference_model'))
sys.path.insert(0, str(ROOT/'scripts'))
import riscv_encode as E
from rv32im_model import RV32IM
from pipeline_model import simulate_dynamic


def test_slot1_waits_for_previous_load_while_slot0_issues():
    words = [E.lw(3,0,0), E.addi(4,0,7), E.addi(5,3,1), E.EBREAK]
    m = RV32IM(words).run()
    r = simulate_dynamic(m)
    # The younger load consumer replays; independent slot0 still issues.
    assert (r.total_cycles, r.dual_issue_cycles, r.single_issue_cycles) == (8,0,4)
    assert r.load_use_stalls == 0
    assert (m.regs[4],m.regs[5]) == (7,1)


def test_slot1_waits_for_divider_on_release_cycle():
    words = [E.addi(1,0,20), E.addi(2,0,3), E.div(3,1,2),
             E.addi(4,0,7), E.addi(5,3,1), E.EBREAK]
    m = RV32IM(words).run()
    r = simulate_dynamic(m)
    assert (r.total_cycles, r.dual_issue_cycles, r.single_issue_cycles) == (18,1,4)
    assert r.divider_stall_cycles == 9
    assert (m.regs[3],m.regs[4],m.regs[5]) == (6,7,7)


def test_independent_slot1_and_single_issue_controls():
    # Neither younger instruction reads the load destination.
    words = [E.lw(3,0,0), E.addi(4,0,7), E.addi(5,0,1), E.EBREAK]
    m = RV32IM(words).run()
    r = simulate_dynamic(m)
    assert (r.total_cycles, r.dual_issue_cycles, r.single_issue_cycles) == (7,1,2)
    r = simulate_dynamic(m,enable_dual=False)
    assert (r.total_cycles, r.dual_issue_cycles, r.single_issue_cycles) == (8,0,4)

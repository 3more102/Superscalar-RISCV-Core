from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"reference_model"),str(ROOT/"scripts")]
from issue_model import can_pair,issue_cycles,decode_meta
import riscv_encode as E


def instruction(opcode,f3,f7,rd=4,rs1=5,rs2=6):
    return (f7<<25)|(rs2<<20)|(rs1<<15)|(f3<<12)|(rd<<7)|opcode


def test_reserved_opimm_shift_and_op_combinations_never_pair():
    good=E.addi(1,0,7)
    illegal=[instruction(0x13,1,1),instruction(0x13,5,0x10),
             instruction(0x33,1,0x20),instruction(0x33,0,0x7f)]
    for bad in illegal:
        assert not decode_meta(bad).lane1
        assert not can_pair(good,bad)
        assert not can_pair(bad,good)
        result=issue_cycles([good,bad])
        assert result["dual_cycles"]==0 and result["single_cycles"]==2


def test_legal_alu_and_multiply_divide_keep_pair_rules():
    good=E.addi(1,0,7)
    for valid in (E.slli(4,5,3),E.srli(4,5,3),E.srai(4,5,3),E.sub(4,5,6),E.sra(4,5,6),E.add(4,5,6),E.addi(4,5,-2048)):
        assert can_pair(good,valid) and can_pair(valid,good)
    for special in (E.mul(4,5,6),E.div(4,5,6)):
        assert not can_pair(good,special)
    assert not can_pair(good,E.addi(4,1,1))
    assert not can_pair(good,E.addi(1,5,1))
    assert can_pair(E.addi(0,0,5),E.addi(1,0,2))


def test_all_funct3_funct7_legality_table():
    good=E.addi(1,0,7)
    for f3 in range(8):
        for f7 in range(128):
            opimm=(f3 in (0,2,3,4,6,7) or (f3==1 and f7==0) or (f3==5 and f7 in (0,0x20)))
            op=(f7==0 or (f7==0x20 and f3 in (0,5)))
            for opc,expected in ((0x13,opimm),(0x33,op)):
                word=instruction(opc,f3,f7)
                assert can_pair(good,word)==expected
                assert can_pair(word,good)==expected

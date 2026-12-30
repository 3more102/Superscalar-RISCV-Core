"""RV32I shift immediates encode only shamt 0 through 31."""
from pathlib import Path
import sys
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(ROOT/'reference_model'))
import riscv_encode as E
from rv32im_model import RV32IM


@pytest.mark.parametrize('encode', [E.slli,E.srli,E.srai])
@pytest.mark.parametrize('amount',[-1,-32,-33,32,33,63,4096])
def test_invalid_shift_immediate_does_not_alias(encode,amount):
    with pytest.raises(ValueError,match='shift amount'):
        encode(3,1,amount)


@pytest.mark.parametrize('encode,funct3,funct7',[(E.slli,1,0),(E.srli,5,0),(E.srai,5,32)])
def test_valid_immediate_encoding_and_execution(encode,funct3,funct7):
    for amount in range(32):
        word=encode(3,1,amount)
        expected=(funct7<<25)|(amount<<20)|(1<<15)|(funct3<<12)|(3<<7)|0x13
        assert word==expected
        model=RV32IM([E.lui(1,0x80000000),E.addi(1,1,1),word,E.EBREAK]).run()
        value=0x80000001
        if encode is E.slli:
            result=(value<<amount)&0xffffffff
        elif encode is E.srli:
            result=value>>amount
        else:
            result=((value-(1<<32))>>amount)&0xffffffff
        assert model.regs[3]==result
        assert model.trap=='breakpoint'

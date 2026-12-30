"""Signed RV32I I/S semantic encoders versus raw bitfield constructors."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import riscv_encode as E

I_OPS = (
    ('addi',0,0x13),('slti',2,0x13),('sltiu',3,0x13),
    ('xori',4,0x13),('ori',6,0x13),('andi',7,0x13),
    ('jalr',0,0x67),('lb',0,0x03),('lh',1,0x03),('lw',2,0x03),
    ('lbu',4,0x03),('lhu',5,0x03),
)
S_OPS = (('sb',0),('sh',1),('sw',2))


@pytest.mark.parametrize('name,f3,opc', I_OPS)
def test_i_signed_immediate_boundaries(name, f3, opc):
    encode = getattr(E, name)
    for immediate in (-2048,-1,0,1,2047):
        expected = ((immediate % 4096)<<20)|(9<<15)|(f3<<12)|(6<<7)|opc
        assert encode(6,9,immediate)==expected
    for immediate in (-2049,-4096,-2**31,2048,4095,4096,2**31):
        with pytest.raises(ValueError, match='signed 12-bit'):
            encode(6,9,immediate)


@pytest.mark.parametrize('name,f3', S_OPS)
def test_s_signed_immediate_boundaries(name, f3):
    encode=getattr(E,name)
    for immediate in (-2048,-1,0,1,2047):
        u=immediate%4096
        expected=((u//32)<<25)|(6<<20)|(9<<15)|(f3<<12)|((u%32)<<7)|0x23
        assert encode(6,9,immediate)==expected
    for immediate in (-2049,-4096,-2**31,2048,4095,4096,2**31):
        with pytest.raises(ValueError, match='signed 12-bit'):
            encode(6,9,immediate)


def test_raw_constructors_and_shift_fields_are_unchanged():
    # The low-level constructors deliberately allow raw bit patterns; e.g.
    # assembling malformed instruction fixtures or upper shift function bits.
    assert E.i_type(0xfff,9,0,6,0x13)==E.addi(6,9,-1)
    assert E.i_type(0xfff,9,3,6,0x03)==0xfff4b303
    assert E.s_type(0xfff,6,9,3)==0xfe64bfa3
    assert E.srai(6,9,31)==0x41f4d313

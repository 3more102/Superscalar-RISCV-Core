"""Match the existing finite, aligned-word testbench data-memory contract."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_model"))
sys.path.insert(0, str(ROOT / "scripts"))
from rv32im_model import RV32IM
import riscv_encode as E


@pytest.mark.parametrize("store,load,size,offset", [
    (E.sb, E.lbu, 1, 0),
    (E.sb, E.lb, 1, 3),
    (E.sh, E.lhu, 2, 0),
    (E.sh, E.lh, 2, 2),
    (E.sw, E.lw, 4, 0),
])
def test_out_of_range_bus_word_does_not_grow_memory(store, load, size, offset):
    words = [
        E.lui(1, 0x10000),
        E.addi(2, 0, -1),
        store(2, 1, offset),
        load(3, 1, offset),
        E.EBREAK,
    ]
    model = RV32IM(words).run()
    assert model.trap == "breakpoint"
    assert len(model.mem) == 65536
    assert model.regs[3] == 0
    assert model.commits[2].mem_write
    assert model.commits[2].mem_addr == 65536 + offset
    assert model.commits[2].mem_data == 0xffffffff


def test_partial_backing_word_is_unmapped():
    words = [
        E.addi(1, 0, 4),
        E.addi(2, 0, 0x55),
        E.sb(2, 1, 0),
        E.lbu(3, 1, 0),
        E.EBREAK,
    ]
    model = RV32IM(words, mem_size=6)
    model.mem[4] = 0xab
    model.run()
    assert model.trap == "breakpoint"
    assert model.regs[3] == 0
    assert model.mem[4] == 0xab
    assert len(model.mem) == 6


def test_last_complete_word_and_highest_unsigned_address():
    words = [
        E.lui(1, 0x10000), E.addi(1, 1, -4),
        E.addi(2, 0, -1), E.sw(2, 1, 0), E.lw(3, 1, 0),
        E.addi(1, 0, -1), E.sb(2, 1, 0), E.lbu(4, 1, 0),
        E.EBREAK,
    ]
    model = RV32IM(words).run()
    assert model.regs[3] == 0xffffffff
    assert model.regs[4] == 0
    assert model.mem[-4:] == b"\xff" * 4
    assert len(model.mem) == 65536


def test_unmapped_misaligned_access_still_traps_before_bus_write():
    words = [E.lui(1, 0x10000), E.addi(2, 0, 1), E.sw(2, 1, 1), E.EBREAK]
    model = RV32IM(words).run()
    assert model.trap == "store_misaligned"
    assert model.pc == 8
    assert len(model.commits) == 2
    assert len(model.mem) == 65536

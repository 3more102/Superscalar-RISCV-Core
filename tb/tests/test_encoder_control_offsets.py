"""Control-transfer immediates cannot silently wrap to another target."""
from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_model"))
sys.path.insert(0, str(ROOT / "scripts"))
from rv32im_model import RV32IM
import riscv_encode as E


@pytest.mark.parametrize("encode,limit", [
    (lambda imm: E.beq(1, 2, imm), 4096),
    (lambda imm: E.jal(1, imm), 1048576),
])
@pytest.mark.parametrize("direction", [-1, 1])
def test_out_of_range_even_offsets_rejected(encode, limit, direction):
    invalid = direction * limit - 2 if direction < 0 else limit
    with pytest.raises(ValueError, match="offset"):
        encode(invalid)


@pytest.mark.parametrize("encode,limit", [
    (lambda imm: E.beq(0, 0, imm), 4096),
    (lambda imm: E.jal(1, imm), 1048576),
])
@pytest.mark.parametrize("delta", [-4, 0, 4, 8])
def test_legal_aligned_offsets_reach_expected_pc(encode, limit, delta):
    model = RV32IM([encode(delta), E.EBREAK, E.EBREAK])
    commit = model.step()
    assert commit is not None
    assert model.pc == delta & 0xffffffff


@pytest.mark.parametrize("encode,limit", [
    (lambda imm: E.beq(0, 0, imm), 4096),
    (lambda imm: E.jal(1, imm), 1048576),
])
def test_minimum_maximum_and_odd_offsets(encode, limit):
    assert isinstance(encode(-limit), int)
    assert isinstance(encode(limit - 2), int)
    with pytest.raises(ValueError, match="even"):
        encode(1)
    # Even but not word-aligned is legal encoding: the core traps at execution.
    model = RV32IM([encode(2), E.EBREAK]).run()
    assert model.trap == "instruction_misaligned"

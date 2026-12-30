"""Exercise actual generation/regression commands against fixture corruption."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def checkout(tmp_path):
    for directory in ('scripts', 'reference_model', 'sw'):
        shutil.copytree(ROOT / directory, tmp_path / directory)
    return tmp_path


def run_script(checkout, script, *args):
    return subprocess.run([sys.executable, str(checkout / 'scripts' / script),
                           *args], cwd=checkout, text=True, capture_output=True)


def test_retained_register_goldens_are_checked(checkout):
    # Independent hand calculation: test 01 starts addi x1,x0,5.
    p = checkout / 'sw' / 'hex' / '01_alu.expected.json'
    original = json.loads(p.read_text())
    assert original['regs']['x1'] == '0x00000005'
    assert 'x12' not in original['regs']
    original['regs']['x1'] = '0x00000006'
    p.write_text(json.dumps(original))
    checked = run_script(checkout, 'run_reference_regression.py')
    assert checked.returncode == 1, checked.stdout + checked.stderr
    assert 'x1' in checked.stdout


def test_omitted_nonzero_register_is_not_a_dont_care(checkout):
    p = checkout / 'sw' / 'hex' / '01_alu.expected.json'
    exp = json.loads(p.read_text())
    del exp['regs']['x1']
    p.write_text(json.dumps(exp))
    checked = run_script(checkout, 'run_reference_regression.py')
    assert checked.returncode == 1, checked.stdout + checked.stderr
    assert 'x1' in checked.stdout


def test_generation_does_not_replace_checked_in_golden(checkout):
    p = checkout / 'sw' / 'hex' / '01_alu.expected.json'
    exp = json.loads(p.read_text())
    exp['regs']['x1'] = '0x00000006'
    p.write_text(json.dumps(exp))
    before = p.read_bytes()
    generated = run_script(checkout, 'gen_directed_tests.py')
    assert generated.returncode == 0, generated.stdout + generated.stderr
    assert p.read_bytes() == before
    checked = run_script(checkout, 'run_reference_regression.py')
    assert checked.returncode == 1, checked.stdout + checked.stderr


def test_missing_golden_requires_explicit_refresh(checkout):
    p = checkout / 'sw' / 'hex' / '01_alu.expected.json'
    p.unlink()
    generated = run_script(checkout, 'gen_directed_tests.py')
    assert generated.returncode != 0
    assert not p.exists()
    refreshed = run_script(checkout, 'gen_directed_tests.py', '--refresh-expected')
    assert refreshed.returncode == 0, refreshed.stdout + refreshed.stderr
    assert json.loads(p.read_text())['regs']['x1'] == '0x00000005'
    checked = run_script(checkout, 'run_reference_regression.py')
    assert checked.returncode == 0, checked.stdout + checked.stderr

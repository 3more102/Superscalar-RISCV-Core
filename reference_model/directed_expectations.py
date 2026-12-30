"""Checks for retained, sparse RV32IM directed-test register goldens."""


def directed_mismatches(model, expected):
    """Return architectural mismatches; unlisted registers must be zero."""
    errors = []
    for name, actual, wanted in (
        ('trap', model.trap, expected['trap']),
        ('trap_pc', model.pc, int(expected['trap_pc'], 16)),
        ('commits', len(model.commits), expected['commits']),
    ):
        if actual != wanted:
            errors.append(f'{name}: actual={actual} expected={wanted}')

    if len(model.regs) != 32:
        errors.append(f'register count: actual={len(model.regs)} expected=32')

    wanted_regs = [0] * 32
    valid_registers = {f'x{i}' for i in range(32)}
    for reg, value in expected['regs'].items():
        if reg not in valid_registers:
            raise ValueError(f'invalid expected register {reg!r}')
        word = int(value, 16)
        if not 0 <= word <= 0xffffffff:
            raise ValueError(f'expected register {reg} outside RV32 width')
        if reg == 'x0' and word != 0:
            raise ValueError('expected x0 must be zero')
        wanted_regs[int(reg[1:])] = word

    for i, (actual, wanted) in enumerate(zip(model.regs, wanted_regs)):
        if actual != wanted:
            errors.append(f'x{i}: actual=0x{actual:08x} expected=0x{wanted:08x}')
    return errors

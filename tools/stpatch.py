"""Edit compiled Smalltalk methods of KOJIN10.IM: a small assembler with labels, and splicing that keeps jumps right.

A method is: 4 header bytes (byte 2 = literal count), the literal oops, then bytecode. Jumps are relative: short forward
0x90+n / jumpFalse 0x98+n (distance n+1), long 0xA0..0xA7 (signed), 0xA8 jumpTrue and 0xAC jumpFalse (forward, 10 bit).
"""
import struct

JUMP, IF_TRUE, IF_FALSE = 'jump', 'true', 'false'


def oop(index):
    return 0x10000 + 8 * index


def split(method):
    count = method[2]
    literals = list(struct.unpack_from(f'<{count}I', method, 4))
    return bytearray(method[:4]), literals, bytes(method[4 + 4 * count:])


def join(header, literals, code):
    header = bytearray(header)
    header[2] = len(literals)
    return bytes(header) + struct.pack(f'<{len(literals)}I', *literals) + bytes(code)


def instructions(code):
    """(pc, bytes, jump kind or None, absolute target or None)."""
    pc = 0
    while pc < len(code):
        op = code[pc]
        size = 1
        if 0x80 <= op <= 0x86 or 0xa0 <= op <= 0xaf:
            size = 2
            if op in (0x84, 0x86) or op in (0x81, 0x82) and code[pc + 1] >> 6 == 2:
                size = 3
        end = pc + size
        kind = target = None
        if 0x90 <= op <= 0x9f:
            kind, target = (JUMP if op < 0x98 else IF_FALSE), end + (op & 7) + 1
        elif 0xa0 <= op <= 0xa7:
            kind, target = JUMP, end + (op - 0xa4) * 256 + code[pc + 1]
        elif 0xa8 <= op <= 0xaf:
            kind, target = (IF_TRUE if op < 0xac else IF_FALSE), end + (op & 3) * 256 + code[pc + 1]
        yield pc, bytes(code[pc:end]), kind, target
        pc = end


def _jump(kind, distance, short):
    if short and 1 <= distance <= 8 and kind != IF_TRUE:
        return bytes([(0x90 if kind == JUMP else 0x98) + distance - 1])
    if kind == JUMP:
        if not -1024 <= distance < 1024:
            raise ValueError('jump too far')
        return bytes([0xa4 + (distance >> 8), distance & 255])
    if not 0 <= distance < 1024:
        raise ValueError('conditional jump out of range')
    return bytes([(0xa8 if kind == IF_TRUE else 0xac) + (distance >> 8), distance & 255])


def assemble(items):
    """items: bytes, ('label', name), or (JUMP | IF_TRUE | IF_FALSE, label[, short]). Targets are labels."""
    sizes = [len(x) if isinstance(x, bytes) else 0 if x[0] == 'label' else 1 if len(x) > 2 and x[2] else 2
             for x in items]
    while True:
        at, pc = {}, 0
        for x, size in zip(items, sizes):
            if not isinstance(x, bytes) and x[0] == 'label':
                at[x[1]] = pc
            pc += size
        out, pc, grew = bytearray(), 0, False
        for n, x in enumerate(items):
            if isinstance(x, bytes):
                out += x
            elif x[0] != 'label':
                code = _jump(x[0], at[x[1]] - (pc + sizes[n]), sizes[n] == 1)
                if len(code) != sizes[n]:
                    sizes[n], grew = len(code), True
                out += code
            pc += sizes[n]
        if not grew:
            return bytes(out)


def splice(method, start, end, new):
    """Replace the whole instructions in code[start:end] with straight-line `new`. Jumps may not land inside the range."""
    header, literals, code = split(method)
    listed = list(instructions(code))
    bounds = {pc for pc, *_ in listed} | {len(code)}
    if start not in bounds or end not in bounds:
        raise ValueError(f'splice {start}:{end} cuts an instruction')
    items, done = [], False
    for pc, raw, kind, target in listed:
        items.append(('label', pc))
        if start <= pc < end or pc == start == end:
            if kind:
                raise ValueError('cannot remove a jump')
            if not done:
                items.append(bytes(new))
                done = True
            if start != end:
                continue
        if kind:
            if start < target < end:
                raise ValueError(f'jump into the replaced range at {pc}')
            items.append((kind, target, len(raw) == 1))
        else:
            items.append(raw)
    items.append(('label', len(code)))
    return join(header, literals, assemble(items))


def expect(method, start, hexed):
    """Guard a patch: the code at `start` must be these bytes."""
    want = bytes.fromhex(hexed)
    have = split(method)[2][start:start + len(want)]
    if have != want:
        raise ValueError(f'unexpected bytecode at {start}: {have.hex()} != {want.hex()}')

"""Disassemble compiled methods of KOJIN10.IM.

    python -X utf8 tools/stdis.py 5550 5563            # methods by object index
    python -X utf8 tools/stdis.py --find add: addCheck: # methods by selector
    python -X utf8 tools/stdis.py --users 5057          # methods that name this object in a literal
"""
import argparse
import struct
import sys

import disc
import psti
import st_refs

ARITH = ['+', '-', '<', '>', '<=', '>=', '=', '~=', '*', '/', '\\\\', '@', 'bitShift:', '//', 'bitAnd:', 'bitOr:']


class Image:
    def __init__(self):
        self.image = psti.unpack(disc.read('KOJIN10.IM'))
        self.objects = self.image.objects
        self.refs = st_refs.References(self.objects)
        raw = self.objects[7].data
        self.special = [self.name(w) for w, in struct.iter_unpack('<I', raw)][::2]

    def name(self, oop):
        if oop & 1:
            v = oop >> 1
            return str(v - 0x80000000 if v >= 0x40000000 else v)
        i = (oop - 0x10000) // 8
        if oop < 0x10000 or oop & 7 or i >= len(self.objects):
            return f'imm:{oop:08X}'
        return self.describe(i)

    def describe(self, i, depth=0):
        o = self.objects[i]
        if i in (1, 2, 3):
            return ['nil', 'true', 'false'][i - 1]
        if o.cls == st_refs.SYMBOL and not o.flags:
            return f"#{o.data.decode('cp932', 'replace')}({i})"
        if o.cls == st_refs.STRING and not o.flags:
            return f"'{o.data.decode('cp932', 'replace')}'({i})"
        if o.cls == st_refs.ASSOC and depth == 0:
            key, value = (w for w, in struct.iter_unpack('<I', o.data))
            return f'Assoc({self.name(key)} -> {self.name(value)})({i})'
        return f'obj{i}(cls {o.cls:#x}, {len(o.data)}B)'

    def dis(self, i):
        data = self.objects[i].data
        n = data[2]
        lits = [self.name(w) for w, in struct.iter_unpack('<I', data[4:4 + 4 * n])]
        code = data[4 + 4 * n:]
        sel = self.refs.methods.get(i)
        owners = [p for p, _ in self.refs.refs[i]]
        print(f"== {i} {self.refs.text(sel) if sel else '?'} hdr={data[:4].hex()} prim={self.objects[i].cls} in {owners}")
        for k, lit in enumerate(lits):
            print(f'   L{k} = {lit}')
        pc = 0
        while pc < len(code):
            at, op = pc, code[pc]
            pc += 1
            size = 1 if 0x80 <= op <= 0x86 or 0xa0 <= op <= 0xaf else 0
            size += op in (0x84, 0x86)
            if op in (0x81, 0x82) and code[pc] >> 6 == 2:
                size = 2
            args = code[pc:pc + size]
            pc += size
            print(f'{at:5} {code[at:pc].hex():8} {self.text(op, args, pc, lits)}')

    def text(self, op, a, pc, lits):
        low = op & 15
        if op < 0x10:
            return f'pushIV {op}'
        if op < 0x20:
            return f'pushTemp {low}'
        if op < 0x40:
            return f'pushLit {lits[op - 0x20]}'
        if op < 0x60:
            return f'pushLitVar {lits[op - 0x40]}'
        if op < 0x68:
            return f'popStoreIV {op & 7}'
        if op < 0x70:
            return f'popStoreTemp {op & 7}'
        if op < 0x7e:
            return ['self', 'true', 'false', 'nil', '-1', '0', '1', '2', '^self', '^true', '^false', '^nil', '^top',
                    'blockReturn'][op - 0x70]
        if op in (0x80, 0x81, 0x82):
            verb = ['push', 'store', 'popStore'][op - 0x80]
            kind, n = a[0] >> 6, a[0] & 63
            if op != 0x80 and kind == 2:
                v = (a[0] & 63) << 8 | a[1]
                return f'pushInt {v - 0x4000 if v & 0x2000 else v}'
            return f"{verb} {['IV', 'temp', 'lit', 'litVar'][kind]} {lits[n] if kind >= 2 else n}"
        if op in (0x83, 0x85):
            return f"{'super' if op == 0x85 else ''}send/{a[0] >> 5} {lits[a[0] & 31]}"
        if op in (0x84, 0x86):
            return f'send/{a[0]} {lits[a[1]]}'
        if op < 0x8a:
            return ['pop', 'dup', 'pushContext'][op - 0x87]
        if 0x90 <= op < 0x98:
            return f'jump {pc + (op & 7) + 1}'
        if 0x98 <= op < 0xa0:
            return f'jumpFalse {pc + (op & 7) + 1}'
        if 0xa0 <= op < 0xa8:
            return f'jump {pc + ((op - 0xa4) << 8) + a[0]}'
        if 0xa8 <= op < 0xb0:
            return f"jump{'True' if op < 0xac else 'False'} {pc + ((op & 3) << 8) + a[0]}"
        if 0xb0 <= op < 0xc0:
            return f'arith {ARITH[low]}'
        if op < 0xd0:
            return f'special {self.special[16 + low] if len(self.special) > 16 + low else low}'
        return f'send{(op - 0xd0) >> 4} {lits[low]}'

    def by_selector(self, names):
        return [m for m, s in self.refs.methods.items() if self.refs.text(s) in names]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('items', nargs='+')
    parser.add_argument('--find', action='store_true')
    parser.add_argument('--users', action='store_true')
    args = parser.parse_args()
    im = Image()
    if args.find:
        found = im.by_selector(set(args.items))
    elif args.users:
        wanted = {int(x) for x in args.items}
        for m in sorted(im.refs.methods):
            if wanted & set(st_refs.slots(im.objects[m])):
                print(m, im.refs.text(im.refs.methods[m]))
        return
    else:
        found = [int(x) for x in args.items]
    for i in found:
        im.dis(i)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()

"""Codec for unpackText:selectors:encodedBy:from:to: and the .T_ offset banks."""
import struct
from itertools import accumulate

from st_refs import slots
from tbl import Table


class PackedTable(Table):
    def __init__(self, lines):
        super().__init__(lines)
        # A zero-byte boundary prevents the greedy encoder combining adjacent
        # literal characters into a dictionary word (18 epilogue blocks).
        self.ctrl_enc['sep'] = b'', 0

    def read(self, data):
        text, used = self.decode(data, length=len(data))
        if used != len(data):
            raise ValueError('truncated inline command')
        if self.encode(text) == data:
            return text
        # Recover original code boundaries only for ambiguous strings.
        parts = []
        pos = 0
        while pos < len(data):
            for n in range(min(self.keylen, len(data) - pos), 0, -1):
                code = data[pos:pos+n]
                if code in self.ctrl:
                    n += self.ctrl[code][1]
                    break
                if code in self.dec:
                    break
            parts.append(self.decode(data, pos, n)[0])
            pos += n
        result = ''
        for part in parts:
            if self.encode(result + part) != self.encode(result) + self.encode(part):
                result += '{sep}'
            result += part
        if self.encode(result) != data:
            raise ValueError('cannot preserve dictionary encoding')
        return result


def characters(lengths):
    for high in range(32, 256):
        for low in range(256 if lengths[high] & 7 == 2 else 1):
            code = bytes([high, low]) if lengths[high] & 7 == 2 else bytes([high])
            try:
                yield code, code.decode('cp932')
            except UnicodeDecodeError:
                continue


def tables(objects):
    """Generate the two Thingy tables from the VM's length and expansion tables."""
    raw = ['08={bs}', '09={tab}', '0A={nl}', '0C={clear}', '0D={cr}']
    packed = [f'{n:02x}={{cmd{n}}}' for n in range(29)]
    packed.extend(['1D={call:1}', '1E={var:1}'])
    dictionary = {b: objects[i].data.decode('cp932')
                  for b, i in enumerate(slots(objects[5373]), 32) if i != 1}
    packed.extend(f'{b:02x}={word}' for b, word in dictionary.items())
    for code, char in characters(objects[317].data):
        entry = f'{code.hex()}={char}'
        raw.append(entry)
        packed.append(('1f' if code[0] in dictionary else '') + entry)
    return Table(raw), PackedTable(packed)


def split_bank(bank):
    size, = struct.unpack_from('>H', bank)
    if size < 2 or size % 2 or size > len(bank):
        raise ValueError('invalid offset table')
    offsets = struct.unpack_from(f'>{size // 2}H', bank)
    if offsets[-1] != len(bank) or any(a > b for a, b in zip(offsets, offsets[1:])):
        raise ValueError('invalid block boundaries')
    for start, end in zip(offsets, offsets[1:]):
        yield start, bank[start:end]


def join_bank(blocks):
    start = 2 * (1 + len(blocks))
    offsets = list(accumulate(map(len, blocks), initial=start))
    if offsets[-1] > 0xffff:
        raise ValueError('bank too large for 16-bit offsets')
    return struct.pack(f'>{len(offsets)}H', *offsets) + b''.join(blocks)


def split_block(block):
    """Return (selector, header, packed argument) triples and the trailing body."""
    commands = []
    if not block:
        return commands, b''
    pos = 1
    for _ in range(block[0]):
        start = pos
        tag = block[pos]
        pos += 1
        length = None
        if tag < 0x80:
            selector = tag >> 6
            pos += 3
        elif tag < 0xf0:
            selector = (tag >> 4) - 6
            length = tag & 15
        elif tag < 0xf8:
            selector = 9 + (tag & 7)
            pos += 4 if block[pos] & 128 else 2
        elif tag < 0xfe:
            selector = 17 + (tag & 7)
        else:
            selector = ((tag & 1) << 8) | block[pos]
            length = block[pos + 1]
            if length == 255:
                length = None
            pos += 2
        end = pos + (length or 0)
        if end > len(block):
            raise ValueError('truncated command')
        commands.append((selector, block[start:pos], None if length is None else block[pos:end]))
        pos = end
    return commands, block[pos:]


def join_block(commands, body):
    """Recompute both forms of argument length. Promote expanded names to extended."""
    out = bytearray([len(commands)])
    for selector, header, arg in commands:
        if arg is None:
            out.extend(header)
        elif len(header) == 1 and len(arg) <= 15:
            out.append((header[0] & 0xf0) | len(arg))
            out.extend(arg)
        elif len(arg) < 255:
            out.extend([0xfe | (selector >> 8), selector & 255, len(arg)])
            out.extend(arg)
        else:
            raise ValueError('command argument too long')
    out.extend(body)
    return bytes(out)

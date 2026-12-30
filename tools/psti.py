"""Read and rebuild the two object regions of KOJIN10.IM in object index order."""
import struct
import zlib
from dataclasses import dataclass

WORD = struct.Struct("<I")
ENTRY = struct.Struct("<IBBH")
HEADER = 0x100


def _crc(blob):
    crc = zlib.crc32(blob[:0x84] + bytes(4))
    return zlib.crc32(blob[0x88:], crc) ^ 0xffffffff


@dataclass(frozen=True)
class Object:
    cls: int
    flags: int
    data: bytes
    # Unused bytes can be nonzero, including a nil oop in an empty entry.
    padding: bytes


@dataclass
class Image:
    header: bytes
    split: int
    objects: list[Object]

    def pack(self, changes=None):
        """Replace bodies by object index, preserving oops, classes and flags."""
        changes = dict(changes or {})
        table = bytearray()
        regions = bytearray(), bytearray()
        for idx, obj in enumerate(self.objects):
            data = changes.pop(idx, obj.data)
            words = (len(data) + 3) // 4
            pad = -len(data) % 4
            if data == obj.data:
                body = data + obj.padding
            elif words:
                body = data + bytes(pad)
            else:
                body = WORD.pack(0x10008)  # nil
            if words <= 1:
                value, = WORD.unpack(body)
            else:
                region = regions[idx >= self.split]
                if words >= 255:
                    region.extend(WORD.pack(words))
                value = len(region)
                region.extend(body)
            table.extend(ENTRY.pack(value, min(words, 255), obj.flags | pad, obj.cls))
        if changes:
            raise ValueError(f"unknown object indices: {sorted(changes)}")
        start = HEADER + len(table)
        second = start + len(regions[0])
        out = bytearray(self.header) + table + regions[0] + regions[1]
        WORD.pack_into(out, 0x94, len(out))
        struct.pack_into("<II", out, 0xa0, len(self.objects), len(out) - start)
        struct.pack_into("<III", out, 0xac, self.split, self.split, len(self.objects) - self.split)
        WORD.pack_into(out, 0xbc, len(regions[0]))
        WORD.pack_into(out, 0xc4, len(regions[1]))
        struct.pack_into("<5I", out, 0xc8, HEADER, start, start, second, second)
        WORD.pack_into(out, 0x84, _crc(out))
        return bytes(out)


def unpack(blob):
    if blob[:4] != b"PstI" or len(blob) < HEADER or _crc(blob) != WORD.unpack_from(blob, 0x84)[0]:
        raise ValueError("bad PstI header or CRC")
    count, total, _, split, split2, rest = struct.unpack_from("<6I", blob, 0xa0)
    table, start, start2, second, second2 = struct.unpack_from("<5I", blob, 0xc8)
    if (table != HEADER or start != start2 or second != second2 or split != split2
            or split + rest != count or start != table + count * ENTRY.size
            or start + total != len(blob) or not start <= second <= len(blob)):
        raise ValueError("inconsistent PstI layout")
    objects = []
    cursor = start
    for i in range(count):
        value, words, flags, cls = ENTRY.unpack_from(blob, table + i * ENTRY.size)
        if words <= 1:
            body = WORD.pack(value)
        else:
            base, limit = (start, second) if i < split else (second, len(blob))
            pos = base + value
            if words == 255:
                words, = WORD.unpack_from(blob, pos - 4)
                cursor += 4
            if pos != cursor or pos + words * 4 > limit:
                raise ValueError(f"bad PstI object offset or size at index {i}")
            cursor = pos + words * 4
            body = blob[pos:cursor]
        size = words * 4 - (flags & 3)
        objects.append(Object(cls, flags & ~3, body[:size], body[size:]))
    if cursor != len(blob):
        raise ValueError("trailing PstI object memory")
    return Image(blob[:HEADER], split, objects)

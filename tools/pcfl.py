"""Read and rebuild the sector-aligned Pcfl directory and files of KOJIN11.DAT."""
import struct
from dataclasses import dataclass
from itertools import groupby

import plz

HEADER = 0x110
ENTRY = struct.Struct("<6HBB")
SECTOR = 2048
ALPHABET = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ/_."


def _name(words):
    return "".join(ALPHABET[w // 1600] + ALPHABET[w // 40 % 40] + ALPHABET[w % 40]
                   for w in words).rstrip()


def _words(name):
    digits = [ALPHABET.index(c) for c in name.ljust(12)]
    return tuple(1600 * a + 40 * b + c for a, b, c in zip(digits[::3], digits[1::3], digits[2::3]))


def _checksum(directory):
    return (sum(directory[:8]) + sum(directory[12:])) & 0xffffffff


@dataclass
class Archive:
    header: bytes
    files: dict[str, bytes]
    sectors: dict[str, int]

    def pack(self, changes=None):
        """Relocate packed files in original physical order and regenerate the sorted index."""
        changes = dict(changes or {})
        directory = bytearray(self.header)
        struct.pack_into("<HH", directory, 4, len(self.files), SECTOR)
        size = HEADER + len(self.files) * ENTRY.size
        out = bytearray(size + (-size % SECTOR))
        index = {}
        # Empty files point to the next file. Some backgrounds share a sector,
        # so split aliases only when their new contents differ.
        order = sorted(self.files, key=lambda n: (self.sectors[n], len(self.files[n])))
        for _, names in groupby(order, key=self.sectors.get):
            written = {}
            for name in names:
                data = changes.pop(name, self.files[name])
                if data not in written:
                    written[data] = len(out) // SECTOR
                    out.extend(data)
                    out.extend(bytes(-len(data) % SECTOR))
                sector = written[data]
                length = len(data)
                if max(sector, length) >= 1 << 24:
                    raise ValueError(f"Pcfl sector or size overflow for {name}")
                index[_words(name)] = sector, length
        if changes:
            raise ValueError(f"unknown Pcfl files: {sorted(changes)}")
        for words, (sector, length) in sorted(index.items()):
            directory.extend(ENTRY.pack(*words, sector & 0xffff, length & 0xffff, sector >> 16, length >> 16))
        struct.pack_into("<I", directory, 8, _checksum(directory))
        out[:size] = directory
        return bytes(out)

    def rebuild(self, changes=None):
        """Re-encode all PLZ members. Changes map filename to {stream index: decoded bytes}."""
        changes = dict(changes or {})
        packed = {}
        for name, data in self.files.items():
            if not data or name.endswith(".VB"):
                continue
            try:
                packed[name] = plz.repack(data, changes.pop(name, None), aligned=name.endswith(".SP"))
            except (ValueError, IndexError, struct.error) as exc:
                raise ValueError(f"{name}: {exc}") from exc
        if changes:
            raise ValueError(f"unknown or uncompressed Pcfl files: {sorted(changes)}")
        return self.pack(packed)


def unpack(blob):
    magic, count, sector_size, checksum = struct.unpack_from("<4sHHI", blob)
    end = HEADER + count * ENTRY.size
    if magic != b"Pcfl" or sector_size != SECTOR or _checksum(blob[:end]) != checksum:
        raise ValueError("bad Pcfl directory or checksum")
    files, sectors = {}, {}
    previous = ()
    for row in ENTRY.iter_unpack(blob[HEADER:end]):
        words = row[:4]
        lo, size_lo, hi, size_hi = row[4:]
        name = _name(words)
        sector = lo | (hi << 16)
        size = size_lo | (size_hi << 16)
        start = sector * SECTOR
        if words <= previous or start < end or start + size > len(blob):
            raise ValueError(f"bad Pcfl directory entry for {name}")
        files[name] = blob[start:start+size]
        sectors[name] = sector
        previous = words
    return Archive(blob[:HEADER], files, sectors)

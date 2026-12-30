"""PLZ streams in KOJIN11.DAT. See docs/re/disc-and-archive.md.

Keep the source encoder's match choices for exact rebuilds. A changed stream
gets a fresh greedy parse in the same mode, with mode 0 as a fallback.
"""
import struct
from itertools import chain

HEADER = struct.Struct("<4sIB3sIII")
MAGIC = b"PLZ\x1a"
MARK = b"\xff\x55\xaa"


def _decode(src, mode, size, matches):
    if mode == 0:
        if size != len(src):
            raise ValueError("bad raw PLZ size")
        return src
    bits = 9 + mode
    mask = (1 << bits) - 1
    out = bytearray(src[:1])
    i = 1
    while i < len(src):
        tag = src[i]
        i += 1
        if tag < 63:
            out.append((out[-1] + tag - 31) & 255)
        elif tag == 63:
            delta = src[i]
            i += 1
            if not delta:
                if len(out) != size or i != len(src):
                    raise ValueError("bad PLZ end position")
                return bytes(out)
            out.append((out[-1] + delta) & 255)
        else:
            if tag >= 128:
                code = ((tag & 127) << 8) | src[i]
                i += 1
                length = 2 + (code >> bits)
            else:
                code = ((tag & 63) << 16) | (src[i] << 8) | src[i+1]
                i += 2
                length = 2 + (1 << (15 - bits)) + (code >> bits)
            distance = 1 + (code & mask)
            pos = len(out)
            if distance > pos:
                raise ValueError("PLZ match before start")
            if matches is not None:
                matches.append((pos, length, distance))
            start = pos - distance
            if distance >= length:
                out.extend(out[start:start+length])
            else:
                out.extend((out[start:] * ((length + distance - 1) // distance))[:length])
        if len(out) > size:
            raise ValueError("PLZ exceeds declared size")
    raise ValueError("missing PLZ end marker")


def _greedy(data, bits):
    """Longest, nearest match, including overlapping copies."""
    limit = 1 + (1 << (15 - bits)) + (1 << (22 - bits))
    pos = 1
    while pos + 1 < len(data):
        start = max(0, pos - (1 << bits))
        length = 2
        hit = data.rfind(data[pos:pos+2], start, pos+1)
        if hit < 0:
            pos += 1
            continue
        stop = min(limit, len(data) - pos)
        while length < stop:
            if data[hit+length] != data[pos+length]:
                earlier = data.rfind(data[pos:pos+length+1], start, hit+length)
                if earlier < 0:
                    break
                hit = earlier
            length += 1
        yield pos, length, pos - hit
        pos += length


def _encode(data, mode, tag, matches=None):
    if not mode or not data:
        return HEADER.pack(MAGIC, tag, 0, MARK, len(data), len(data), len(data)) + data
    bits = 9 + mode
    long_min = 2 + (1 << (15 - bits))
    fresh = matches is None
    if fresh:
        matches = _greedy(data, bits)
    payload = bytearray(data[:1])
    pos = 1
    # In-place expansion needs room for the output so far plus all unread input.
    lead = 0
    for end, length, distance in chain(matches, [(len(data), 0, 0)]):
        while pos < end:
            delta = (data[pos] - data[pos-1]) & 255
            short = (delta + 31) & 255
            if short < 63:
                payload.append(short)
            else:
                payload.append(63)
                payload.append(delta)
            pos += 1
        if not length:
            break
        if length < long_min:
            code = 0x8000 | ((length - 2) << bits) | (distance - 1)
            payload.extend(code.to_bytes(2, "big"))
        else:
            code = 0x400000 | ((length - long_min) << bits) | (distance - 1)
            payload.extend(code.to_bytes(3, "big"))
        pos += length
        lead = max(lead, pos - len(payload))
    payload.extend(b"\x3f\x00")
    if fresh and len(payload) >= len(data):
        return _encode(data, 0, tag)
    return HEADER.pack(MAGIC, tag, mode, MARK, len(data), len(payload), len(payload) + lead) + payload


def _streams(blob, aligned):
    pos = 0
    while pos < len(blob):
        magic, tag, mode, mark, size, count, hint = HEADER.unpack_from(blob, pos)
        if magic != MAGIC or mark != MARK or mode > 4:
            raise ValueError(f"bad PLZ header at {pos:#x}")
        pos += HEADER.size
        end = pos + count
        next_pos = (end + 3) & ~3 if aligned else end
        if next_pos > len(blob) or any(blob[end:next_pos]):
            raise ValueError("truncated PLZ stream or invalid padding")
        yield blob[pos:end], mode, size, tag
        pos = next_pos


def unpack(blob, *, aligned=False):
    """Return the decoded byte strings in order. Use aligned=True for .SP."""
    return [_decode(src, mode, size, None) for src, mode, size, _ in _streams(blob, aligned)]


def repack(blob, changes=None, *, aligned=False):
    """Rebuild every stream. Optional changes map zero-based stream indices to bytes."""
    changes = dict(changes or {})
    out = bytearray()
    for i, (src, mode, size, tag) in enumerate(_streams(blob, aligned)):
        matches = []
        data = _decode(src, mode, size, matches)
        new = changes.pop(i, data)
        out.extend(_encode(new, mode, tag, matches if new == data else None))
        if aligned:
            out.extend(bytes(-len(out) % 4))
    if changes:
        raise ValueError(f"unknown PLZ streams: {sorted(changes)}")
    return bytes(out)

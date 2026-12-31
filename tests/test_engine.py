"""The engine patches (engine.py, stpatch.py, pages.py) and the pointers of the English VM image."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import disc  # noqa: E402
import engine  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import pages  # noqa: E402
import psti  # noqa: E402
import stpatch  # noqa: E402
import tlform  # noqa: E402

needs_dump = pytest.mark.skipif(not disc.CUE.is_file(), reason='needs the dump in rom/')


@needs_dump
def test_splicing_nothing_leaves_every_method_alone():
    objects = psti.unpack(disc.read('KOJIN10.IM')).objects
    changed = []
    for i, o in enumerate(objects):
        if o.flags & 0x80 and o.cls == 0 and len(o.data) > 4:
            try:
                same = stpatch.splice(o.data, 0, 0, b'') == o.data
            except (ValueError, IndexError):
                continue
            if not same:
                changed.append(i)
    # A short jump may be re-encoded only where the original used the long form for a short distance.
    assert len(changed) < len(objects) // 100, changed[:10]


@needs_dump
def test_english_image_has_only_real_pointers():
    src = extract.Source()
    before = [o.data for o in src.image.objects]
    im = psti.unpack(english.image(src, english.load()['IM']))
    count = len(im.objects)

    def bad(v):  # odd is a SmallInteger, bit 1 or 2 an immediate point
        return not v & 7 and not (v >= 0x10000 and (v - 0x10000) // 8 < count)

    for i, o in enumerate(im.objects):
        if i < len(before) and o.data == before[i]:
            continue
        if o.flags & 0x80:
            words = struct.unpack_from(f'<{o.data[2]}I', o.data, 4)
        elif o.flags & 0x40:
            words = struct.unpack(f'<{len(o.data) // 4}I', o.data)
        else:
            continue
        assert not [hex(v) for v in words if bad(v)], i
    # New pointer arrays carry the flags the game's own arrays have.
    assert {o.flags & ~3 for o in im.objects[len(before):] if o.cls == 11} == {0x48}


@needs_dump
def test_program_patch_changes_only_its_instructions():
    exe = disc.read('SLPS_013.54')
    out = engine.program(exe)
    assert len(out) == len(exe)
    changed = {i & ~3 for i, (a, b) in enumerate(zip(exe, out)) if a != b}
    assert changed == set(engine.DIRECTORY)
    with pytest.raises(ValueError):
        engine.program(bytes(out))


def test_long_stretch_gets_an_extra_wait():
    row = {'notes': 'hitAnyKey'}
    sentence = 'This sentence fills a good part of one row of the box. '
    text, added = pages.paginate(row, sentence * 5, 1)
    assert added >= 1
    for part in pages.stretches(row, text.replace(tlform.token(1), tlform.token(0))):
        assert len(pages.layout(part)) <= pages.ROWS


def test_short_stretch_is_left_alone():
    assert pages.paginate({'notes': ''}, 'A short line.', 1) == ('A short line.', 0)

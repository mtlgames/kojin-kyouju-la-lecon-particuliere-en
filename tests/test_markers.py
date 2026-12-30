"""Marker stress data and display-only Smalltalk indirection."""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / 'tools'))
import extract
import markers
import psti
import st_refs


def test_display_symbols():
    src = extract.Source()
    rows = json.loads((extract.SCRIPT / 'IM.json').read_text('utf8'))
    assert {r['ptr'] for r in rows if r['status'] == 'data'} == st_refs.FORMAT_DATA
    assert len(st_refs.FORMAT_DATA) == 64
    for r in rows:
        kind = markers.group(src, r)
        assert bool(kind) == (r['status'] != 'data')
        r['en'] = f"[{r['ptr']}]" if kind else ''
    old = list(src.image.objects)
    changes = markers.im_changes(src, rows)
    new = psti.unpack(src.image.pack(changes)).objects
    topics = [r['ptr'] for r in rows if r['box'] == 'topic']
    assert len(topics) == 138
    keys, index_of, labels = st_refs.slots(new[9479])[-3:]
    assert old[index_of].data == b'indexOf:'
    assert st_refs.slots(new[keys]) == topics
    for key, label in zip(topics, st_refs.slots(new[labels]), strict=True):
        assert old[key] == new[key]
        assert new[label].cls == st_refs.STRING
        assert new[label].data == f'[{key}]'.encode()
    for table in (2500, 9749):
        original, marked = st_refs.slots(old[table]), st_refs.slots(new[table])
        assert sorted(original) == sorted(marked)
        assert sorted(marked, key=lambda i: new[i].data) == marked
    for before, after in zip(st_refs.slots(old[5373]), st_refs.slots(new[5373]), strict=True):
        assert old[before].data == new[after].data
    symbols = {new[i].data for i in st_refs.slots(new[9749])}
    for subject in st_refs.slots(new[6067]):
        assert new[subject].data + new[6365].data in symbols
    for index in st_refs.FORMAT_DATA:
        assert old[index] == new[index]


def test_all_marker_controls_and_fixed_fields():
    widths = {name: int(limit) for name, _, limit, *_ in
              (line.split('\t') for line in (extract.ROOT / 'docs/boxes.tsv').read_text('utf8').splitlines()[1:])}
    src = extract.Source()
    seen = set()
    for path in sorted(extract.SCRIPT.glob('*.json')):
        for r in json.loads(path.read_text('utf8')):
            kind = markers.group(src, r)
            if not kind:
                assert r['status'] == 'data'
                continue
            code = markers.code(len(seen))
            assert code not in seen
            seen.add(code)
            text = markers.marker(r, kind, code, widths)
            assert text and text.isascii()
            assert extract.INLINE.findall(text) == extract.INLINE.findall(r['jp'])
            if kind == 'quiz':
                assert text.count('!') == 3
            if kind in ('results', 'day', 'month'):
                assert len(text) == len(r['jp'].encode('cp932'))
            if kind == 'disc':
                assert len(text) <= r['max']
            if kind == 'speaker':
                assert len(text) == 14 and len(src.packed.encode(text)) < 255
    assert len(seen) == 16924

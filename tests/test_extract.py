"""Phase 4. Prove the checked-in source rows against the original, including exclusions."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / 'tools'))
import check_rom
import disc
import extract
import pcfl
import scenario
import st_refs


@pytest.fixture(scope='module')
def corpus():
    check_rom.check()
    # disc.read caches dumpsxiso output. Reject stale or locally edited inputs.
    for name, digest in {
        'SLPS_013.54': '3f0bab7be9a617d45b52ba19f3684dfa16fb7240',
        'KOJIN10.IM': '4569e6cb06ffdaf6f04dcf753b5c869a5efe5bf3',
        'KOJIN11.DAT': '48ca75c25411b6d83b0e0f0fc374aaf7028893a2',
    }.items():
        assert hashlib.sha1(disc.read(name)).hexdigest() == digest, name
    src = extract.Source()
    files = pcfl.unpack(disc.read('KOJIN11.DAT')).files
    saved = {p.stem: json.loads(p.read_text(encoding='utf-8'))
             for p in extract.SCRIPT.glob('*.json')}
    return src, files, saved


def test_complete_source(corpus):
    src, files, saved = corpus
    generated = dict(src.groups(files))
    assert generated.keys() == saved.keys()
    assert len(saved) == 46
    seen = set()
    for name, expected in generated.items():
        for want, row in zip(expected, saved[name], strict=True):
            assert row['id'] not in seen
            seen.add(row['id'])
            for key in ('id', 'ptr', 'jp', 'prefix'):
                assert row.get(key) == want.get(key), (row['id'], key)
            if want['status'] == 'data':
                assert row['status'] == 'data' and not row['en']
            assert not re.search(r'\[[0-9A-F]{2}\]', row['jp']), row['id']
    assert len(seen) == 19927


def test_disc_errors(corpus):
    src, _, saved = corpus
    assert [r['ptr'] for r in saved['EXE']] == [0x45ecc, 0x45ef0, 0x45f08, 0x45f24, 0x45f38]
    rebuilt = bytearray()
    for row in saved['EXE']:
        assert row['ptr'] == 0x45ecc + len(rebuilt)
        encoded = src.raw.encode(row['jp'])
        assert len(encoded) <= row['max']
        rebuilt.extend(encoded + bytes(row['max'] + 1 - len(encoded)))
    assert rebuilt == src.exe[0x45ecc:0x45f50]


def test_object_references_and_bytes(corpus):
    src, _, saved = corpus
    refs = src.refs
    objects = refs.objects
    texts = {row['ptr']: row['jp'] for row in saved['IM']}
    roles = dict(refs.audit())
    assert len(texts) == 620
    assert roles[5072] == roles[4502] == 'topic'
    assert set(texts) == {i for i, role in roles.items() if role not in st_refs.DATA}
    assert Counter(objects[i].cls for i in roles) == {10: 746, 380: 3304}
    assert roles[2520] == 'punctuation parser'
    assert roles[2584] == 'name' and roles[2800] == 'shop'
    assert roles[5206] == roles[5152] == 'profile'
    assert 5206 in refs.selectors and '7490:9 push showInfo' in refs.uses(5206)
    assert roles[2610] == 'global key' and roles[2553] == 'instance variable'
    assert len(refs.methods) == 3200
    for m in refs.methods:
        method = objects[m]
        assert all(n < method.data[2] for n in st_refs.pushed_literals(method))
    for i in roles:
        data = objects[i].data
        if i in texts:
            assert refs.refs[i]
            text = texts[i]
        else:
            text, used = src.raw.decode(data, length=len(data))
            assert used == len(data)
        assert src.raw.encode(text) == data, i
    changes = {i: src.raw.encode(text) for i, text in texts.items()}
    assert src.image.pack(changes) == disc.read('KOJIN10.IM')


@pytest.mark.slow
def test_all_bank_ranges(corpus):
    src, files, saved = corpus
    unused = {'BM_11.T_', 'SE_11.T_'} | {f'XA_{n}.T_' for n in range(11, 22)}
    empty = {n for n, b in files.items() if n.endswith('.T_') and not b}
    assert len(src.active) == 44 and len(empty) == 19
    assert src.active == {v.data.decode('ascii') for v in src.image.objects
                          if v.cls == st_refs.STRING and not v.flags and v.data.endswith(b'.T_')}
    assert src.viewer['OH_12.T_'] == (0, 339, 691)
    assert src.viewer['PL_19.T_'] == (8, 2712, 3093)
    assert src.active.isdisjoint(unused | empty)
    assert {n for n in files if n.endswith('.T_')} == src.active | unused | empty
    assert not any(n.encode() in disc.read('KOJIN10.IM') for n in unused)
    counts = Counter()
    for filename, bank in extract.banks(files):
        active = filename in src.active
        name = filename[:-3]
        blocks = list(scenario.split_bank(bank))
        pos = 2 * (1 + len(blocks))
        rebuilt = []
        for number, (offset, block) in enumerate(blocks):
            assert offset == pos
            pos += len(block)
            commands, body = scenario.split_block(block)
            counts['active' if active else 'unused'] += 1
            if active:
                counts['commands'] += len(commands)
                counts['body'] += len(body)
                for sel, _, arg in commands:
                    assert src.selectors[sel] != 'nil'
                    if arg is not None:
                        counts['args'] += 1
                        # Arrows encode numeric deltas for asInteger.
                        text = src.packed.read(arg)
                        if not text.isascii() and not re.fullmatch('↑+|↓+', text):
                            assert src.selectors[sel] in {
                                'girlName:', 'parentName:', 'ZIC:', 'ZEN:', 'ZKL:'}
            else:
                # Debug banks include four out-of-range selectors. No dispatch needed.
                args = [(s, h, None if a is None else src.packed.encode(src.packed.read(a)))
                        for s, h, a in commands]
                data = src.packed.encode(src.packed.read(body))
                rebuilt.append(scenario.join_block(args, data) if block else b'')
        assert pos == len(bank)
        if active:
            counts['size'] += pos
            assert extract.rebuild_bank(name, bank, saved[name], src.packed) == bank, name
        else:
            assert scenario.join_bank(rebuilt) == bank, name
    assert counts == dict(active=13862, unused=12208, commands=77157,
                          args=24853, body=767923, size=1091897)


def test_structured_records(corpus):
    src, _, saved = corpus
    rows = [r for bank in saved.values() for r in bank]
    boxes = Counter(r['box'] for r in rows)
    assert boxes['speaker'] == 5440
    assert boxes['keyboard'] == 48
    assert boxes['commands'] == 1412 and boxes['empty'] == 1479
    assert boxes['movie'] == 38 and boxes['quiz'] == 984
    assert boxes['results'] == 36 and boxes['roster'] == 30
    assert sum('{sep}' in r['jp'] for r in rows) == 18
    for r in rows:
        if r['box'] == 'quiz':
            assert r['prefix'] in ('A', 'B', 'C') and r['jp'].count('!') == 3
        elif r['box'] == 'movie':
            assert re.fullmatch('[123][ABC][Aab ]{3}', r['prefix'])
        elif r['box'] == 'results':
            assert len(r['jp'].encode('cp932')) == 280
        elif r['box'] == 'speaker':
            assert len(src.packed.encode(r['jp'])) <= 15


def test_translation_safe_dump(tmp_path):
    extract.dump([('one', [{'jp': '。', 'en': '.'}])], tmp_path)
    extract.dump([('one', []), ('two', [])], tmp_path)
    assert json.loads((tmp_path / 'one.json').read_text(encoding='utf-8'))[0]['en'] == '.'
    assert (tmp_path / 'two.json').exists()


def test_dictionary_and_controls(corpus):
    src, _, _ = corpus
    text = ''.join(map(chr, range(32, 127)))
    encoded = src.packed.encode(text)
    assert encoded.count(b'\x1f') == 15
    assert src.packed.read(encoded) == text
    assert src.packed.read(b'0\x00\x1d\x20\x1e\x19') == '遥{cmd0}{call:20}{var:19}'
    assert src.raw.decode(b'\x0a\x0c', length=2)[0] == '{nl}{clear}'
    assert src.packed.read(b'\x0a\x0c') == '{cmd10}{cmd12}'
    with pytest.raises(ValueError):
        src.packed.read(b'\x1e')


def test_boundaries_and_expanded_speaker():
    for bad in (b'\0\3x', b'\0\4\0\5', b'\0\6\0\4\0\6'):
        with pytest.raises(ValueError):
            list(scenario.split_bank(bad))
    name = b'A longer speaker'
    block = scenario.join_block([(7, b'\xd1', name)], b'\0yes')
    commands, body = scenario.split_block(block)
    assert commands == [(7, b'\xfe\x07\x10', name)]
    assert body == b'\0yes'
    with pytest.raises(ValueError):
        scenario.join_bank([bytes(65532)])

"""Sprite packs (tools/ptx.py) and the English redraws (tools/gfx.py)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import batches  # noqa: E402
import disc  # noqa: E402
import gfx  # noqa: E402
import pcfl  # noqa: E402
import plz  # noqa: E402
import ptx  # noqa: E402

# sprites of each kind of sheet that hold no text to translate and must keep every pixel
UNTOUCHED = {'SHOP1': [5, 6, 9, 10, 16, 17, 23, 24, 27, 28, 34, 35, 36], 'SHOP9': [0, 1, 2, 3], 'SHOP6': [36], 'STAT1': [0, 1, 22, 26], 'ALT4': [0],
             'COMMON': [0, 1, 105, 167]}


@pytest.fixture(scope='module')
def archive():
    return pcfl.unpack(disc.read('KOJIN11.DAT'))


def repacked(name, archive):
    before = ptx.load(name, archive)
    pack = gfx.redraw(name, archive)
    return before, ptx.Pack(plz.repack(before.blob, pack.changes(), aligned=True))


def test_unedited_pack_reencodes_to_the_same_bytes(archive):
    for name in ('SHOP1', 'STAT1', 'PAGE1', 'ALT4'):
        assert ptx.load(name, archive).changes() == {}


@pytest.mark.parametrize('name', ['SHOP1', 'SHOP9', 'STAT1', 'ALT4'])
def test_redraw_changes_only_its_own_sprites(name, archive):
    before, after = repacked(name, archive)
    changed = {n for n in range(len(before.sprites)) if before.render(n).tobytes() != after.render(n).tobytes()}
    assert changed
    assert not changed & {n for n in UNTOUCHED[name] if n < len(before.sprites)}
    assert [s.box for s in before.sprites] == [s.box for s in after.sprites]
    assert before.rects == after.rects  # texture memory stays where the game loads it


def test_tables_cover_the_survey():
    assert sorted(int(r['sprite']) for r in gfx.table('films')) == list(range(1, 39))
    items = gfx.table('items')
    assert sorted(int(r['sprite']) for r in items if r['file'] == 'SHOP5') == list(range(53))
    assert sorted(int(r['sprite']) for r in items if r['file'] == 'SHOP6') == list(range(36))
    assert {(r['file'], r['sprite']) for r in gfx.table('plates')} == {(f'STAT{n}', k) for n in range(1, 7) for k in ('23', '24', '25')}
    assert {int(r['page']) for r in gfx.table('credits')} == set(range(1, 9))
    for name in ('films', 'items', 'plates', 'credits', 'songs', 'menus', 'labels'):
        for r in gfx.table(name):
            assert all(v.isascii() for k, v in r.items() if k != 'jp'), r


def test_drawn_names_match_the_script():
    entries = batches.index()
    shop = {e['jp'].replace('\u3000', ''): e['en'] for k, e in entries.items() if k.startswith('IM_') and e['box'] == 'item'}
    differ = [(r['file'], r['sprite'], r['en'], shop.get(r['jp'])) for r in gfx.table('items') if shop.get(r['jp']) != r['en']]
    sung = ' '.join(e['en'] for k, e in entries.items() if k.startswith('PL_12'))
    differ += [r[k] for r in gfx.table('songs') for k in ('song1', 'song2', 'song3') if r[k] and r[k] not in sung]
    films = ' '.join(e['en'] for k, e in entries.items() if k.startswith(('PL_19', 'IM_')))
    differ += [r['en'] for r in gfx.table('films') if r['en'].replace('/', ' ') not in films]
    assert not differ


@pytest.mark.slow
def test_every_sheet_redraws(archive):
    for name in gfx.SHEETS:
        assert gfx.redraw(name, archive).changes(), name


def test_redraw_is_deterministic_across_hash_seeds():
    import os
    import subprocess
    code = (
        "import hashlib, sys; sys.path.insert(0, 'tools'); "
        "import disc, gfx, pcfl; arc = pcfl.unpack(disc.read('KOJIN11.DAT')); "
        "out = [(n, sorted((k, hashlib.sha1(v).hexdigest()) for k, v in gfx.redraw(n, arc).changes().items())) "
        "for n in ('SHOP1', 'SHOP5', 'SHOP6', 'PAGE1')]; print(out)"
    )
    a = subprocess.check_output([sys.executable, '-X', 'utf8', '-c', code], cwd=ROOT,
                                env={**os.environ, 'PYTHONHASHSEED': '1'})
    b = subprocess.check_output([sys.executable, '-X', 'utf8', '-c', code], cwd=ROOT,
                                env={**os.environ, 'PYTHONHASHSEED': '2'})
    assert a == b

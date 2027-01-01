"""Phase 7 gate: the English disc holds the reviewed text and graphics and nothing else changed.

    python -X utf8 tools/phase7_check.py

Runs the translation gate (batches.py lint, grids, story pass, redrawn sprite sheets), the tests and lint (check.py),
the width gate on the English as drawn (boxes_en.py) and a check that docs/polish.md is fully ticked. Then it builds the
disc and compares it with the dump: only the VM image, the archive and the program differ; in the program only the
disc-error strings and engine.py's patch (romdiff.py); in the image only translated strings, the patched methods and the
tables that follow them; in the archive only the active banks, the redrawn sheets and the font; every script command of
the original is still there (the only additions are button waits); no Japanese is left in the program or the banks
(jp_left.py) or in a changed string of the image. Last, the built disc boots (emu.py --smoke).
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import disc
import engine
import english
import extract
import gfx
import pcfl
import plz
import psti
import scenario
import st_refs
import vwf_mips
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, '-X', 'utf8']
CUE = ROOT / 'build' / 'kojin_en.cue'
CHANGED = {'KOJIN10.IM', 'KOJIN11.DAT', 'SLPS_013.54'}
WAIT = (19, b'\xfa', None)  # hitAnyKey, added by pages.py
KEYBOARD_KEPT = range(8, 53)  # PL_11 blocks: the Kanji name-entry page (D16)
JAPANESE = re.compile(r'[぀-ヿ㐀-鿿]')
# The card title is the one Japanese-encoded English: full-width letters.
FULL_WIDTH = {3913, 7662, 7663}
# Image objects the build rewrites besides text and methods: the packed dictionary, the two symbol tables kept in byte
# order, and the topic menu's display lookup.
TABLES = {5373, 2500, 9749, 9479}


def fail(message):
    print('FAIL', message)
    sys.exit(1)


def step(*args):
    if subprocess.run([*PY, *map(str, args)], cwd=ROOT).returncode:
        fail(' '.join(map(str, args)))


def extracted(folder):
    disc.run(disc.tool('dumpsxiso'), '-x', 'tree', '-s', 'layout.xml', str(CUE), cwd=folder)
    return {name: (Path(folder) / 'tree' / name).read_bytes() for name in disc.FILES}


def check_exe(old, new, src, folder):
    allowed = [(r['ptr'], r['ptr'] + r['max']) for r in extract.exe_rows(src.exe, src.raw)]
    allowed += [(at, at + 3) for at in engine.DIRECTORY]
    allowed += vwf_mips.allowed_ranges()
    (folder / 'exe.orig').write_bytes(old)
    (folder / 'exe.new').write_bytes(new)
    step(f'{SKILL}/scripts/romdiff.py', folder / 'exe.orig', folder / 'exe.new',
         *(f'{lo:x}-{hi:x}' for lo, hi in allowed))


def check_image(new, src):
    base = src.image.objects
    built = psti.unpack(new).objects
    data = english.load()['IM']
    text = {r['ptr'] for r in data if r['status'] != 'data' and r['en']}
    text |= {int(key[3:]) for key in english.EMPTY}
    suffix = base[6365].data  # selectors built at run time from a subject and this suffix (markers.im_changes)
    symbols = {base[i].data: i for i in st_refs.slots(base[9749])}
    subjects = {symbols[base[i].data + suffix] for i in st_refs.slots(base[6067]) if i in text}
    allowed = text | subjects | TABLES | set(english.PUNCTUATION) | set(english.WEEKDAYS) | set(english.DIGITS) \
        | set(engine.methods(list(base)))
    changed = {i for i, o in enumerate(base) if built[i] != o}
    if changed - allowed:
        fail(f'image objects changed: {sorted(changed - allowed)[:8]}')
    added = range(len(base), len(built))
    kinds = {built[i].cls for i in added} - {st_refs.STRING, st_refs.SYMBOL, 11, engine.BYTE_ARRAY, engine.ASSOC}
    if kinds:
        fail(f'image objects added of class {kinds}')
    for i in [*changed, *added]:
        o = built[i]
        # A dictionary entry is copied as it was: it is an argument, never drawn.
        if o.cls not in (st_refs.STRING, st_refs.SYMBOL) or o.flags or i in added and o in base:
            continue
        shown = o.data.decode('cp932', 'replace')
        if i not in FULL_WIDTH and JAPANESE.search(shown) or re.search(r'\[(NL|CLEAR)\]', shown):
            fail(f'image object {i} holds {shown!r}')
    print(f'image: {len(changed)} objects changed, {len(added)} added')


def check_archive(old, new, src, folder):
    a, b = pcfl.unpack(old).files, pcfl.unpack(new).files
    if a.keys() != b.keys():
        fail('the archive lists different files')
    changed = {name for name in a if a[name] != b[name]}
    stray = sorted(changed - set(src.active) - {f'{sheet}.SP' for sheet in gfx.SHEETS} - {'A8X16RK.FN'})
    if stray:
        fail(f'unexpected archive files changed: {stray[:8]}')
    print(f'archive: {len(changed)} files changed')
    banks = 0
    for name, before in extract.banks(a):
        if name not in src.active:
            continue
        after, = plz.unpack(b[name])
        scanned = []
        for n, ((_, x), (_, y)) in enumerate(zip(scenario.split_bank(before), scenario.split_bank(after), strict=True)):
            was, now = scenario.split_block(x)[0], scenario.split_block(y)[0]
            kept = [c for c in was if c[0] not in extract.NAME_COMMANDS]
            same = [c for c in now[:len(was)] if c[0] not in extract.NAME_COMMANDS]
            if len(now) < len(was) or kept != same or any(c != WAIT for c in now[len(was):]) \
                    or [c[0] for c in now[:len(was)]] != [c[0] for c in was]:
                fail(f'{name} block {n}: script commands changed')
            # What is drawn: the text and the name plates. Other arguments are keys the script logic compares
            # (topics), kept byte for byte.
            if not (name == 'PL_11.T_' and n in KEYBOARD_KEPT):
                scanned.append(scenario.split_block(y)[1])
                scanned += [c[2] for c in now if c[0] in extract.NAME_COMMANDS]
        (folder / name).write_bytes(b'\0'.join(scanned))
        step(f'{SKILL}/scripts/jp_left.py', folder / name, '--sjis')
        banks += 1
    print(f'control codes: {banks} banks keep every command')


def main():
    step('tools/translate_check.py')
    step('tools/check.py')
    if '- [ ] ' in (ROOT / 'docs/polish.md').read_text('utf8'):
        fail('docs/polish.md has unticked lines')
    step('tools/boxes_en.py')
    step('build.py')
    src = extract.Source()
    original = {name: disc.read(name) for name in disc.FILES}
    with tempfile.TemporaryDirectory(dir=ROOT / 'work') as tmp:
        folder = Path(tmp)
        built = extracted(tmp)
        changed = {name for name in disc.FILES if built[name] != original[name]}
        if changed != CHANGED:
            fail(f'changed files: {sorted(changed)}')
        check_exe(original['SLPS_013.54'], built['SLPS_013.54'], src, folder)
        step(f'{SKILL}/scripts/jp_left.py', folder / 'exe.new', '--sjis')
        check_image(built['KOJIN10.IM'], src)
        check_archive(original['KOJIN11.DAT'], built['KOJIN11.DAT'], src, folder)
    step(f'{SKILL}/scripts/emu.py', CUE, '--out', 'work/qa/smoke', '--route', 'tools/routes/boot.txt', '--smoke')
    print('phase 7: ok')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()

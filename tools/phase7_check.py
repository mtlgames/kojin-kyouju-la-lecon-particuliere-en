"""Phase 7 gate: the English disc holds the reviewed text and graphics and nothing else changed.

    python -X utf8 tools/phase7_check.py

Runs the translation gate (batches.py lint, grids, story pass, redrawn sprite sheets), the tests, a check that
docs/polish.md is fully ticked, then builds the disc and compares it with the dump file by file: only the VM image, the
archive, the program's disc-error strings and engine.py's program patch differ, and every script command of the original is still there (the only
additions are button waits). Last, the built disc boots (emu.py --smoke).
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import disc
import engine
import extract
import pcfl
import plz
import scenario
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, '-X', 'utf8']
CUE = ROOT / 'build' / 'kojin_en.cue'
CHANGED = {'KOJIN10.IM', 'KOJIN11.DAT', 'SLPS_013.54'}
WAIT = (19, b'\xfa', None)  # hitAnyKey, added by pages.py


def fail(message):
    print('FAIL', message)
    sys.exit(1)


def step(*args):
    if subprocess.run([*PY, *args], cwd=ROOT).returncode:
        fail(' '.join(map(str, args)))


def extracted(folder):
    disc.run(disc.tool('dumpsxiso'), '-x', 'tree', '-s', 'layout.xml', str(CUE), cwd=folder)
    return {name: (Path(folder) / 'tree' / name).read_bytes() for name in disc.FILES}


def check_exe(old, new, src):
    allowed = set()
    for r in extract.exe_rows(src.exe, src.raw):
        allowed.update(range(r['ptr'], r['ptr'] + r['max'] + 1))
    for at in engine.DIRECTORY:
        allowed.update(range(at, at + 4))
    outside = [hex(i) for i, (a, b) in enumerate(zip(old, new, strict=True)) if a != b and i not in allowed]
    if outside:
        fail(f'program changed outside the error strings: {outside[:8]}')


def check_archive(old, new, src):
    a, b = pcfl.unpack(old).files, pcfl.unpack(new).files
    if a.keys() != b.keys():
        fail('the archive lists different files')
    changed = sorted(name for name in a if a[name] != b[name])
    stray = [n for n in changed if not (n.endswith(('.T_', '.SP')) or n == 'A8X16RK.FN' or n.endswith('.TI'))]
    print(f'archive: {len(changed)} files changed')
    banks = 0
    for name, before in extract.banks(a):
        if name not in src.active:
            continue
        after, = plz.unpack(b[name])
        for n, ((_, x), (_, y)) in enumerate(zip(scenario.split_bank(before), scenario.split_bank(after), strict=True)):
            was, now = scenario.split_block(x)[0], scenario.split_block(y)[0]
            kept = [c for c in was if c[0] not in extract.NAME_COMMANDS]
            same = [c for c in now[:len(was)] if c[0] not in extract.NAME_COMMANDS]
            if len(now) < len(was) or kept != same or any(c != WAIT for c in now[len(was):]) \
                    or [c[0] for c in now[:len(was)]] != [c[0] for c in was]:
                fail(f'{name} block {n}: script commands changed')
        banks += 1
    print(f'control codes: {banks} banks keep every command')
    return stray


def main():
    step('tools/translate_check.py')
    step('tools/check.py')
    if '- [ ] ' in (ROOT / 'docs/polish.md').read_text('utf8'):
        fail('docs/polish.md has unticked lines')
    step('build.py')
    src = extract.Source()
    with tempfile.TemporaryDirectory(dir=ROOT / 'work') as tmp:
        built = extracted(tmp)
    original = {name: disc.read(name) for name in disc.FILES}
    changed = {name for name in disc.FILES if built[name] != original[name]}
    if changed != CHANGED:
        fail(f'changed files: {sorted(changed)}')
    check_exe(original['SLPS_013.54'], built['SLPS_013.54'], src)
    if stray := check_archive(original['KOJIN11.DAT'], built['KOJIN11.DAT'], src):
        fail(f'unexpected archive files changed: {stray[:8]}')
    step(f'{SKILL}/scripts/emu.py', str(CUE), '--out', 'work/qa/smoke', '--route', 'tools/routes/boot.txt', '--smoke')
    print('phase 7: ok')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()

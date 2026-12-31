"""Disc-level leftover-Japanese, allowed-range diff, and debug-off checks for release.py.

    python -X utf8 tools/jp_left_check.py              full disc diff + jp_left on EXE, KOJIN10.IM, and 44 active banks
    python -X utf8 tools/jp_left_check.py --debug-off  verify no debug hooks, marker strings, or unlocked test flags
"""
import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import disc  # noqa: E402
import extract  # noqa: E402
import phase7_check  # noqa: E402
import psti  # noqa: E402
import st_refs  # noqa: E402
from skill import SKILL  # noqa: E402


def check_debug_off(built, original, src, folder):
    """Fail if the built disc carries debug/marker hooks or an unlocked TestEnable flag."""
    changed = {name for name in disc.FILES if built[name] != original[name]}
    if changed != phase7_check.CHANGED:
        phase7_check.fail(f'unexpected disc files changed: {sorted(changed)}')
    phase7_check.check_exe(original['SLPS_013.54'], built['SLPS_013.54'], src, folder)
    im = psti.unpack(built['KOJIN10.IM'])
    # Debug/warp globals in KOJIN10.IM (TestEnable=6439, Handshake=9015, initKojin trampoline=9434) must match original.
    for idx in (6439, 9015, 9434):
        if im.objects[idx] != src.image.objects[idx]:
            phase7_check.fail(f'debug object {idx} modified in KOJIN10.IM')
    # Marker prefix [IM_ or [PL_ must never appear in a release build.
    for i, o in enumerate(im.objects):
        if o.cls in (st_refs.STRING, st_refs.SYMBOL) and not o.flags:
            if o.data.startswith((b'[IM_', b'[PL_', b'[OH_')):
                phase7_check.fail(f'marker text found in KOJIN10.IM object {i}: {o.data[:32]!r}')
    print('debug_off: ok (no debug hooks, no marker strings, warp/test globals match original)')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--debug-off', action='store_true', help='run debug-off verification only')
    args = ap.parse_args()
    src = extract.Source()
    original = {name: disc.read(name) for name in disc.FILES}
    with tempfile.TemporaryDirectory(dir=ROOT / 'work') as tmp:
        folder = Path(tmp)
        built = phase7_check.extracted(tmp)
        if args.debug_off:
            check_debug_off(built, original, src, folder)
            return
        changed = {name for name in disc.FILES if built[name] != original[name]}
        if changed != phase7_check.CHANGED:
            phase7_check.fail(f'changed files: {sorted(changed)}')
        phase7_check.check_exe(original['SLPS_013.54'], built['SLPS_013.54'], src, folder)
        phase7_check.step(f'{SKILL}/scripts/jp_left.py', folder / 'exe.new', '--sjis')
        phase7_check.check_image(built['KOJIN10.IM'], src)
        phase7_check.check_archive(original['KOJIN11.DAT'], built['KOJIN11.DAT'], src, folder)
    print('jp_left_check: ok')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()

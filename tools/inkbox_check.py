"""Check alignment of centered boxes and menus with $SKILL/scripts/inkbox.py.

    python -X utf8 tools/inkbox_check.py

Runs inkbox.py on cold-boot screenshots from work/qa/tour/_raw/ for every centered box/banner class:
  - Title menu buttons (SHOP9.SP)
  - Karaoke song titles (SHOP7.SP)
  - Movie marquee banner (ALT4.SP)
  - Pupil status nameplate & university plates (STAT1.SP)
  - Native PS1 CD error message box (SLPS_013.54)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, '-X', 'utf8']
INKBOX = str(Path(SCRIPTS) / 'inkbox.py')

# (name, shot_path, extra_args, rects)
CHECKS = [
    # Karaoke song titles inside the white song card (SHOP7.SP)
    ('karaoke_songs', 'work/qa/tour/_raw/gfx_karaoke/f001440.png',
     ['--tol', '4', '--ink', '8,8,8', '--diff', '40'],
     ['192,102,216,16', '192,119,216,16']),
    # Movie marquee banner (ALT4.SP banner centered on theater sign: inner paper x=174..480)
    ('movie_marquee', 'work/qa/tour/_raw/gfx_movie_04/f001440.png',
     ['--tol', '4', '--bg', '222,222,213', '--diff', '40'],
     ['174,10,306,24']),
    # Native CD error message (centered inside the 48-cell box at y=112..128)
    ('disc_error', 'work/qa/tour/_raw/menu_disc_errors/disc_45ECC/final.png',
     ['--tol', '8', '--ink', '255,255,255', '--diff', '40'],
     ['112,112,288,16']),
    # Status nameplate (STAT1.SP Haruka Hodaka plate: paper x=227..384, w=158)
    ('status_plate', 'work/qa/tour/_raw/gfx_status_haruka/final.png',
     ['--tol', '3', '--ink', '0,0,8', '--diff', '40'],
     ['227,21,158,16']),
    # Title menu highlighted button (SHOP9.SP 96x16 green plate at x=208..304)
    ('title_button', 'work/qa/tour/_raw/gfx_title/f001440.png',
     ['--tol', '3', '--ink', '255,255,164', '--diff', '40'],
     ['208,193,96,16']),
]


def main():
    failed = 0
    for name, shot, args, rects in CHECKS:
        p = ROOT / shot
        if not p.exists():
            print(f'FAIL {name}: missing {shot}')
            failed += 1
            continue
        r = subprocess.run([*PY, INKBOX, str(p), *rects, *args], capture_output=True, encoding='utf8')
        out = (r.stdout + r.stderr).strip()
        status = 'ok  ' if r.returncode == 0 else 'FAIL'
        print(f'{status} {name}: {out}')
        failed += bool(r.returncode)
    return int(bool(failed))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    sys.exit(main())

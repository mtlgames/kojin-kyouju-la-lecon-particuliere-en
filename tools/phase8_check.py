"""Phase 8 gate: emulator QA passes across smoke, graphics, dialogue, menus, stress saves, inkbox and text coverage.

    python -X utf8 tools/phase8_check.py

Verifies every Phase 8 done-when condition on the current build:
- tests, lint, grids and sprite-pack slot budgets (tools/check.py)
- width gate on English as drawn (tools/boxes_en.py)
- cold-boot smoke (emu.py --smoke)
- centred-box ink alignment (tools/inkbox_check.py)
- 100% string coverage in the emulator (textcover.py on work/qa/cover and build/strings.tsv)
- read-only visual-QA gate with polish checklist (qa_gate.py check on work/qa/manifest.tsv)
- story-pass gate remains current after Phase 8 text fixes (qa_gate.py check on work/qa/story/manifest.tsv)
- manifest covers every graphics-text category (all 31 in-scope .SP packs) and all 5 stress-save sheets.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, '-X', 'utf8']
SCRIPTS_DIR = Path(SCRIPTS)
CUE = ROOT / 'build' / 'kojin_en.cue'

REQUIRED_SHEETS = {
    'gfx/title', 'gfx/option', 'gfx/omake',
    'gfx/shop_dept', 'gfx/shop_street', 'gfx/shop_conv',
    'gfx/karaoke', 'gfx/schedule', 'gfx/subject_select', 'gfx/credits',
    *(f'gfx/status_{p}' for p in ('haruka', 'nanako', 'yuuki', 'sae', 'remi', 'chihiro')),
    *(f'gfx/movie_{m:02d}' for m in range(4, 15)),
    'stress/max_load', 'stress/max_sched', 'stress/min_load', 'stress/min_sched', 'stress/late_sched',
    'menu/disc_errors', 'menu/save_menu', 'menu/load_menu', 'menu/name_entry',
}


def step(*args):
    rc = subprocess.run([*PY, *map(str, args)], cwd=ROOT).returncode
    if rc:
        print('FAIL', ' '.join(map(str, args)))
        sys.exit(rc)


def check_manifest_coverage():
    manifest = ROOT / 'work/qa/manifest.tsv'
    if not manifest.is_file():
        print('FAIL missing work/qa/manifest.tsv')
        sys.exit(1)
    ids = {line.split('\t')[0] for line in manifest.read_text('utf8').splitlines()
           if line and not line.startswith('#')}
    missing = sorted(REQUIRED_SHEETS - ids)
    if missing:
        print('FAIL manifest missing required sheets:', missing)
        sys.exit(1)
    print(f'manifest coverage: {len(ids)} sheets ({len(REQUIRED_SHEETS)} required present)')


def main():
    step('tools/check.py')
    step('tools/boxes_en.py')
    step(SCRIPTS_DIR / 'emu.py', CUE, '--out', 'work/qa/smoke', '--route', 'tools/routes/boot.txt', '--smoke')
    step('tools/inkbox_check.py')
    step(SCRIPTS_DIR / 'textcover.py', 'work/qa/cover', 'build/strings.tsv')
    check_manifest_coverage()
    step(SCRIPTS_DIR / 'qa_gate.py', 'check', 'work/qa/manifest.tsv', 'work/qa/verdicts', '--polish', 'docs/polish.md')
    step(SCRIPTS_DIR / 'qa_gate.py', 'check', 'work/qa/story/manifest.tsv', 'work/qa/story/verdicts')
    print('phase 8: ok')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()

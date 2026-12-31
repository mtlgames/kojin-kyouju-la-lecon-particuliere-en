"""Run full-disc text coverage in PCSX-Redux and check with textcover.py.

    python -X utf8 tools/coverage.py [--rom build/kojin_en.cue] [--out work/qa/cover] [--jobs 6]

Runs every active .T_ bank (all 9 character classes via tools/debug/cover.lua), every translated KOJIN10.IM
string/symbol (via cover.lua IM mode), and all 5 SLPS_013.54 disc errors (via tools/debug/disc_message.lua),
copies build/strings.tsv into OUT/strings.tsv, and exits with textcover.py's exit code.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import export_qa  # noqa: E402
from skill import SCRIPTS  # noqa: E402

SCRIPTS_DIR = Path(SCRIPTS)
sys.path.append(str(SCRIPTS_DIR))
from pool import run_cmd, run_pool  # noqa: E402

PY = [sys.executable, '-X', 'utf8']
EMU = str(SCRIPTS_DIR / 'emu.py')

CLASS_BY_PREFIX = {
    'OH': 'Haruka', 'ON': 'Nanako', 'OY': 'Yuuki', 'OS': 'Sae', 'OR': 'Remi',
    'OC': 'Chihiro', 'GY': 'Yumiko', 'GA': 'Ayumi', 'PL': 'Player',
}
EXE_PTRS = [0x45ECC, 0x45EF0, 0x45F08, 0x45F24, 0x45F38]


def file_sha(path):
    h = hashlib.sha1()
    h.update(Path(path).read_bytes())
    return h.hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom', default='build/kojin_en.cue')
    ap.add_argument('--out', default='work/qa/cover')
    ap.add_argument('--jobs', type=int, default=6)
    a = ap.parse_args()

    export_qa.export()
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'build/strings.tsv', out / 'strings.tsv')

    _, totals = export_qa.class_offsets()
    # Extract IM OT indices from build/strings.tsv
    im_ids = []
    for line in (ROOT / 'build/strings.tsv').read_text('utf8').splitlines():
        key, hx = line.split('\t')[:2]
        if key.startswith('IM_'):
            im_ids.append(int(hx, 16) - 0x100000)
    im_list = out / 'im_ids.txt'
    im_list.write_text('\n'.join(map(str, im_ids)) + '\n', 'utf8', newline='\n')

    # Build job table
    rom_bin = (ROOT / a.rom).with_suffix('.bin')
    base_key = file_sha(ROOT / 'tools/debug/cover.lua') + '_' + file_sha(ROOT / 'tools/engine.py') + '_' + str(rom_bin.stat().st_mtime_ns)

    jobs = {}
    for prefix, total in sorted(totals.items()):
        cls = CLASS_BY_PREFIX[prefix]
        frames = max(3000, total + 1800)
        jobs[f'bank_{prefix}'] = (
            [*PY, EMU, a.rom, '--out', str(out / f'bank_{prefix}'),
             '--script', 'tools/debug/cover.lua',
             '--var', f"VIEW_CLS='{cls}'", '--var', 'VIEW_FROM=1', '--var', f'VIEW_TO={total}',
             '--frames', str(frames)],
            120, total,
        )
    jobs['im_all'] = (
        [*PY, EMU, a.rom, '--out', str(out / 'im_all'),
         '--script', 'tools/debug/cover.lua',
         '--var', "VIEW_CLS='IM'", '--var', f"IM_FILE='{im_list.as_posix()}'",
         '--frames', str(len(im_ids) + 1800)],
        120, len(im_ids),
    )
    for ptr in EXE_PTRS:
        name = f'exe_{ptr:X}'
        jobs[name] = (
            [*PY, EMU, a.rom, '--out', str(out / name),
             '--debugger', '--script', 'tools/debug/disc_message.lua',
             '--script', 'tools/debug/warp.lua', '--var', "SCENE='schedule'",
             '--var', f'DISC_PTR={ptr}', '--frames', '1400'],
            120, 500,
        )

    def run_one(name):
        cmd, timeout, _ = jobs[name]
        job_dir = out / name
        job_dir.mkdir(parents=True, exist_ok=True)
        return run_cmd(cmd, job_dir / 'runner.log', timeout)

    res = run_pool(
        list(jobs.keys()),
        run_one,
        workers=a.jobs,
        key=lambda n: base_key + '_' + n,
        marker=lambda n: out / n / 'done',
        cost=lambda n: jobs[n][2],
    )
    bad = {k: v for k, v in res.items() if v not in ('ok', 'skipped')}
    for k, v in sorted(res.items()):
        print(f'  {k:12s}: {v}')
    if bad:
        print('FAILED coverage jobs:', bad)
        return 1

    tc = subprocess.run([*PY, str(SCRIPTS_DIR / 'textcover.py'), str(out), 'build/strings.tsv'], cwd=ROOT)
    return tc.returncode


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    sys.exit(main())

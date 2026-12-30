"""Phase 6 gate: exit 0 only when the translation is complete, reviewed and drawn.

    python -X utf8 tools/translate_check.py

Side by side: batches.py lint (every Japanese row has English that passes every check), grids.py --check (fixed grids), the
story pass (a current ok/fixed verdict for every chapter as it reads today), an accuracy report for every script file whose
Critical and Important lines are all answered in docs/review-rulings.tsv or fixed, and each sprite sheet of the graphics
survey redrawn from the original disc.
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
import gfx
import review
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, '-X', 'utf8']
PLATE = 14  # cells in the name plate (docs/re/markers.md)
SURVEY = {'SHOP1', 'SHOP5', 'SHOP6', 'SHOP7', 'SHOP9', 'COMMON', *(f'STAT{n}' for n in range(1, 7)),
          *(f'ALT{n}' for n in range(4, 15)), *(f'PAGE{n}' for n in range(1, 9))}  # docs/re/graphics.md


def run(name, *args):
    done = subprocess.run([*PY, *args], cwd=ROOT, encoding='utf8', capture_output=True)
    return name, done.returncode, (done.stdout + done.stderr).strip()


def chapters_current():
    """The story chapters on disk are the text of today."""
    out = ROOT / 'work/qa/story'
    before = {p.name: p.read_bytes() for p in (out / 'chapters').glob('*.txt')}
    fresh = ROOT / 'work/qa/story-now'
    for p in fresh.glob('*.txt'):
        p.unlink()
    name, code, text = run('chapters', 'tools/batches.py', 'chapters', '--out', str(fresh))
    if code:
        return name, code, text
    now = {p.name: p.read_bytes() for p in fresh.glob('*.txt')}
    old = sorted(k for k in now.keys() | before.keys() if now.get(k) != before.get(k))
    return 'story chapters', int(bool(old) or not now), f'{len(now)} chapters, changed since the pass: {old[:8]}'


def reviews():
    """Every script file with translated rows has an accuracy report, and no finding is left open."""
    files = {e['_row']['id'].rsplit('_', 1)[0] for e in batches.index().values()}
    missing = sorted(f for f in files if not (p := ROOT / f'work/review/{f}.md').exists()
                     or '### Assessment' not in p.read_text('utf8'))
    path = ROOT / 'docs/review-rulings.tsv'
    ruled = {line.split('\t')[0] for line in path.read_text('utf8').splitlines()[1:]} if path.exists() else set()
    entries, open_ = batches.index(), []
    for f in sorted(files - set(missing)):
        for severity, key, *_ in review.rows((ROOT / f'work/review/{f}.md').read_text('utf8')):
            seen = '' if severity == 'Minor' else shown(f).get(key)
            if key in entries and key not in ruled and batches.digest(entries[key]['en']) == seen:
                open_.append(key)
    return 'accuracy reviews', int(bool(missing or open_)), \
        f'{len(files)} files, no report: {missing[:9]}, findings neither fixed nor ruled: {len(open_)} {open_[:12]}'


def plates():
    """The rows no batch holds: every speaker plate is English, spelled one way and fits; no other text row is empty."""
    names, bad, count, keys = {}, [], 0, set(batches.index())
    for p in sorted((ROOT / 'script').glob('*.json')):
        for r in json.loads(p.read_text('utf8')):
            if r['status'] == 'data' or r['id'] in keys:
                continue
            count += 1
            if r['box'] == 'speaker':
                names.setdefault(r['jp'], r['en'])
            if not r['en'].isascii() or not r['en'].strip() or r['box'] == 'speaker' and (
                    len(r['en']) > PLATE or names[r['jp']] != r['en']):
                bad.append(r['id'])
    return 'name plates', int(bool(bad) or not names), f'{len(names)} names; {count} rows outside the batches, bad: {bad[:12]}'


def shown(name):
    path = ROOT / f'work/review/{name}.txt.hashes'
    return dict(line.split('\t')[:2] for line in path.read_text('utf8').splitlines())


def sheet(name):
    return run(f'gfx {name}', 'tools/gfx.py', name)


def main():
    if set(gfx.SHEETS) != SURVEY:
        print('graphics: the sheet list differs from the survey')
        return 1
    gate = f'{SKILL}/scripts/qa_gate.py'
    jobs = [lambda: run('lint', 'tools/batches.py', 'lint'), lambda: run('grids', 'tools/grids.py', '--check'),
            lambda: run('story pass', gate, 'check', 'work/qa/story/manifest.tsv', 'work/qa/story/verdicts'),
            chapters_current, reviews, plates, *(lambda n=n: sheet(n) for n in sorted(SURVEY))]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda job: job(), jobs))
    bad = 0
    for name, code, text in results:
        if code or not name.startswith('gfx'):
            print(f"{'FAIL' if code else 'ok  '} {name}: {text[-600:]}")
        bad += bool(code)
    print(f'{len(SURVEY)} sprite sheets, {sum(1 for n, c, _ in results if n.startswith("gfx") and c)} failed')
    return int(bool(bad))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    sys.exit(main())

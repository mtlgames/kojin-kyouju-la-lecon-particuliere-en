"""The English as each box draws it, for the width gate (skill boxes.py with docs/boxes.tsv).

    python -X utf8 tools/boxes_en.py     writes work/qa/boxes_en.tsv and checks it; exit 1 on a line over its box

Dialogue is wrapped as the patched window wraps it (pages.py) with each inserted text at its widest, so this checks the
rows the player sees. Other rows are split into their lines, fields or grid slots.
"""
import subprocess
import sys
from pathlib import Path

import disc
import english
import extract
import font_vwf
import pages
import pcfl
import plz
import scenario
import tlform
import tlrows
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work' / 'qa' / 'boxes_en.tsv'
SLOTS = {'results': 56, 'month': 8, 'day': 6}
# VWF pixel budgets for MessageWindow / wide_select groups (448px full row; 232px column 2 start).
VWF_PX = {
    'dialogue': 432, 'choice': 448, 'wide': 416, 'quiz-q': 448, 'quiz-a': 448,
    'schedule': 432, 'card': 448, 'question': 432,
    'item': 224, 'song': 224, 'school': 228, 'subject': 224, 'column': 224,
}


def drawn(text):
    return tlform.TAG.sub(lambda m: 'x' * tlrows.INSERTS.get(m[0].strip('[]'), 9), text)


def command_counts():
    """Block id -> how many script commands the original has (pages.py numbers its waits after them)."""
    archive = pcfl.unpack(disc.read('KOJIN11.DAT'))
    counts = {}
    for filename, bank in extract.banks(archive.files):
        for number, (_, block) in enumerate(scenario.split_bank(bank)):
            counts[f'{filename[:-3]}_{number:04}'] = len(scenario.split_block(block)[0])
    return counts


def rows():
    """(id, group, the English as drawn with a newline as \\n)."""
    active = {name[:-3] for name in extract.Source().active}
    counts = command_counts()
    for name, data in english.load().items():
        if name not in ('IM', 'EXE') and name not in active:
            continue
        tlform.attach_plates(data)
        for r in data:
            kind = tlrows.group(r) if r['status'] != 'data' else None
            en = r['en']
            if kind is None or not en:
                continue
            if r['box'] == 'dialogue' and kind != 'event':
                text, _ = pages.paginate(r, tlform.compile(r, en), counts[r['id']])
                lines = [line for box in pages.boxes(r, text) for line in box]
                yield r['id'], 'dialogue', '\\n'.join(lines)
                if kind != 'choice':
                    continue
            if kind == 'quiz':
                question, *answers = en.split('!')
                yield r['id'] + '#q', 'quiz-q', drawn(question.replace('/', '\\n'))
                yield r['id'] + '#a', 'quiz-a', drawn('\\n'.join(answers))
            elif kind in SLOTS:
                size = SLOTS[kind]
                yield r['id'], kind, '\\n'.join(en[i:i + size].rstrip() for i in range(0, len(en), size))
            else:
                text = en.replace('[NL]', '\n').replace('[CLEAR]', '')
                yield r['id'], kind, drawn('\\n'.join(tlrows.lines(text, {'box': kind})))


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    made = list(rows())
    OUT.write_text(''.join(f'{key}\t{group}\t\t{en}\n' for key, group, en in made), 'utf8', newline='\n')
    print(f'{len(made)} rows to check')
    rc = subprocess.run([sys.executable, '-X', 'utf8', f'{SKILL}/scripts/boxes.py', str(OUT), 'docs/boxes.tsv'],
                        cwd=ROOT).returncode
    over_px = []
    for key, group, en in made:
        limit = VWF_PX.get(group)
        if limit is None:
            continue
        for line in en.split('\\n'):
            px = font_vwf.row_width(line) if group == 'dialogue' else font_vwf.width_of(line)
            if px > limit:
                over_px.append((key, group, px, limit, line))
    if over_px:
        print(f'FAIL {len(over_px)} VWF pixel overflows:')
        for key, group, px, limit, line in over_px[:20]:
            print(f'  {key} ({group}): {px}px > {limit}px  {line!r}')
        return 1
    print(f'VWF pixel width: {len(made)} rows checked, 0 overflows')
    return rc


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    sys.exit(main())

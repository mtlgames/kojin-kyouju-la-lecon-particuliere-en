"""English for the rows drawn on fixed grids, which translators don't get: exam result cards and calendar lists.

    python -X utf8 tools/grids.py [--check]   write them into script/ (--check: exit 1 if one is missing or differs)

A result card is five slices of 56 cells; a month is 8 cells, a day 6 (docs/boxes.tsv: results, month, day).
"""
import json
import re
import sys
from pathlib import Path

import tlrows

ROOT = Path(__file__).resolve().parents[1]
# The picker's slots touch: a name of 8 letters would run into the next one (D19).
MONTHS = ['January', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'August', 'Sept.', 'October', 'Nov.', 'December']
CHOICES = {'第一志望校': 'First Choice', '第二志望校': 'Second Choice', '第三志望校': 'Third Choice', '第四志望校': 'Fourth Choice'}
FACULTIES = {'生活科学部': 'Home Economics', '文学部': 'Literature', '理学部': 'Science', '体育学部': 'Athletics',
             '外国語学部': 'Foreign Languages', '経済学部': 'Economics', '教育学部': 'Education', '芸術学部': 'Fine Arts',
             '法学部': 'Law'}


def universities():
    """JP name -> English from the glossary's Places table."""
    names = {'沢の水大学': 'Sawanomizu University'}
    for line in (ROOT / 'glossary.md').read_text('utf8').splitlines():
        cells = [c.strip() for c in line.strip('|').split('|')]
        if line.startswith('|') and re.search('大学校?$', cells[0]):
            names[cells[0]] = cells[1].split(' / ')[0]
    return names


def card(jp, people, schools):
    raw = jp.encode('cp932')
    name, _, rank, place, _ = (raw[i:i + 56].decode('cp932').strip() for i in range(0, 280, 56))
    person = people[re.sub(r'\s', '', name)]
    if rank == '全て不合格':
        body = ['', ' ' * 14 + 'Not accepted by any university', '']
    else:
        school, *faculty, passed = place.split()
        assert passed == '合格', jp
        body = ['', ' ' * 14 + f'{CHOICES[rank]}: Accepted',
                ' ' * 14 + ', '.join([schools[school], *(FACULTIES[f] for f in faculty)])]
    rows = [' ' * 10 + person, *body, '']
    rows += [''] * (5 - len(rows))
    assert all(len(r) <= 56 for r in rows), rows
    return ''.join(r.ljust(56) for r in rows)


def people():
    """Full names as the status plates have them."""
    rows = (ROOT / 'gfx/plates.tsv').read_text('utf8').splitlines()[1:]
    return {re.sub(r'\s', '', jp): en for _, sprite, jp, en in (r.split('\t') for r in rows) if sprite == '23'}


def english(row, names, schools):
    kind = tlrows.group(row)
    if kind == 'results':
        return card(row['jp'], names, schools)
    if kind == 'month':
        return ''.join(m.ljust(8) for m in MONTHS)
    if kind == 'day':
        return ''.join(str(n).rjust(4).ljust(6) for n in range(1, 32)) + ' ' * 6
    return None


def main(check):
    names, schools, count, wrong = people(), universities(), 0, []
    for path in sorted((ROOT / 'script').glob('*.json')):
        rows, touched = json.loads(path.read_text('utf8')), False
        for row in rows:
            if (en := english(row, names, schools)) is None:
                continue
            count += 1
            if row['en'] != en:
                wrong.append(row['id'])
                row['en'], touched = en, True
        if touched and not check:
            path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + '\n', 'utf8', newline='\n')
    print(f'{count} grid rows, {len(wrong)} ' + ('missing or different' if check else 'written'))
    return bool(wrong and check) or count != 38


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    sys.exit(main('--check' in sys.argv))

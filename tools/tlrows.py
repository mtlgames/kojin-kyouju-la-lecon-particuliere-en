"""What tools/batches.py needs to know about this game's rows: groups, budgets, duplicates and field checks.

An entry is the translator's view of one script row (tools/tlform.py). `_row` is the row itself, where the English goes.
"""
import re

import markers
import tlform

ROOT = markers.Path(__file__).resolve().parents[1]
BUDGETS = {name: int(width) for name, _, width, *_ in
           (line.split('\t') for line in (ROOT / 'docs/boxes.tsv').read_text('utf8').splitlines()[1:])}
BY_HAND = {'results', 'month', 'day'}  # fixed grids: written by a script, not by a translator
SONGS = 5657  # object whose slots are the karaoke songs
FRAGMENTS = {f'PL_12_{n:04}' for n in (*range(1, 15), *range(43, 47), 64, 65)}  # half of a card message each
# Choice lists of five or six options are drawn in two columns.
TWO_COLUMNS = {*(f'PL_15_{n:04}' for n in range(237, 243)), *(f'PL_19_{n:04}' for n in range(318, 323))}
# The player thinking aloud in the message window, which wraps: birthdays, a missed date, a look at her studying.
NARRATION = re.compile('そうい.*(誕生日|すっぽかした)|勉強を見に行くんだったな|^(OC_14_0160|OR_12_0395|OS_14_009[01]|OY_14_0061)')
# Longest text the game puts in, in cells; any other insert takes 9, a name part (engine.NAME_LETTERS). The price is
# "(12000 yen)...", the other costs "(6000 yen)". The rest is the longest string of IM.json the tag can name
# (tests/test_engine.py): a girlfriend is "Yoshimura-san", a nickname a name and "-kun".
INSERTS = {'PRICE': 14, 'DATE_COST': 12, 'TALK_COST': 12, 'MAHJONG_COST': 12, 'MIXER_COST': 12,
           'CHOSEN_ITEM': 26, 'FREE_DAYS': 22, 'CLUB': 20, 'CLUB_NAME': 20, 'CHOSEN_VALUE_TEXT': 20,
           'MEET_PLACE': 19, 'DATE_SPOT': 19, 'INVITE_SPOT': 19, 'UNIVERSITY': 18, 'GF_FULL': 16,
           'GF': 13, 'AYUMI': 13, 'YUMIKO': 13, 'CAR_DATE': 13,
           'ME_BY_GF': 13, 'ME_BY_AYUMI': 13, 'ME_BY_YUMIKO': 13, 'STAR_SIGN': 11, 'MEET_TIME': 10}
_songs = None


class _Source:
    """The one lookup markers.im_group makes, without unpacking the disc: songs are named in the row's notes."""
    class image:
        objects = {SONGS: None}


def group(row):
    if row['status'] == 'data':
        return None
    if row['box'] == 'dialogue' and is_choice(row):
        return 'choice'
    if not row['id'].startswith('IM_'):
        return markers.group(None, row)
    if row['box'] == 'date':
        return 'song' if re.search(rf'\b{SONGS}:', row['notes']) else 'destination'
    return markers.im_group(None, row)


def is_choice(row):
    """An answer the player picks that also changes a value: one short unquoted line, no wait in it."""
    notes = set(row['notes'].split('|'))
    text = tlform.INLINE.sub('', row['jp'])
    if '「' in text or len(text) > 30 or notes & (tlform.PAGE | {'newLine'}) or '[E]' in tlform.view(row):
        return False
    return not notes & tlform.PAUSES or row['id'][0] in 'GO' and not NARRATION.search(row['id'] + text)


def budget(row, kind):
    if kind in ('dialogue', 'speaker', None):
        return 0
    if row['id'] in TWO_COLUMNS:
        return 26
    if kind == 'card' and row['id'] in FRAGMENTS:
        return 28
    if kind == 'disc':
        return min(BUDGETS[kind], row['max'])
    return {'quiz': 54, 'choice': 54, 'event': 48}.get(kind) or BUDGETS[kind]


def entries(rows):
    """View entries of one script file, in file order. Name plates come from tlform.SPEAKERS, grids from a script."""
    tlform.attach_plates(rows)
    out = []
    for r in rows:
        kind = group(r)
        if kind is None or kind == 'speaker' or kind in BY_HAND:
            continue
        out.append({'id': r['id'], 'jp': tlform.view(r), 'en': r['en'], 'box': kind, 'max': budget(r, kind), '_row': r})
    return out


def clean(rows):
    """The rows as stored: working keys dropped, name plates filled in."""
    out = []
    for r in rows:
        r = {k: v for k, v in r.items() if k != '_plates'}
        if r['box'] == 'speaker':
            r['en'] = tlform.SPEAKERS[r['jp']]
        out.append(r)
    return out


def lines(text, entry):
    """The English as its window shows it."""
    if entry.get('box') == 'quiz':
        question, *answers = text.split('!')
        return [*question.split('/'), *answers]
    if entry.get('box') == 'card':
        return text.split('/')
    return text.split('\n')


def problems(entry, en):
    kind, row = entry.get('box'), entry.get('_row')
    if row is None:
        return []
    bad = []
    if row['box'] == 'dialogue':
        bad += tlform.problems(row, en)
        if not bad:
            names = row['notes'].split('|')
            made = tlform.compile(row, en)
            order = [x for x in commands(row['jp']) if names[x] not in tlform.PAUSES | {'newLine'}]
            if order != [x for x in commands(made) if names[x] not in tlform.PAUSES | {'newLine'}]:
                bad.append('command order changed by compile')
    if kind == 'choice' and row['box'] == 'dialogue':
        tags = tlform.TAG.findall(en)
        n = len(tlform.TAG.sub('', en)) + sum(INSERTS.get(t.strip('[]'), 9) for t in tags)
        if tags and n > entry['max']:
            bad.append(f"{n} cells with its inserted text, over the {entry['max']} limit")
    if kind == 'quiz':
        if en.count('!') != 3:
            bad.append('a quiz row is question!answer!answer!answer: exactly three !')
        elif len(en.split('!')[0].split('/')) > 2:
            bad.append('question over two lines')
        if '~' in en:
            bad.append('~ is drawn as a space')
        if any('/' in a for a in en.split('!')[1:]):
            bad.append('/ in an answer')
    return bad


def commands(text):
    """Command indices in order. Inserted text (var) is left out: a sentence may need its names in another order."""
    return [int(m[1]) if m[1] is not None else int(m[3], 16) for m in tlform.INLINE.finditer(text)
            if m[1] is not None or m[2] == 'call']

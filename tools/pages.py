"""Simulate the patched message window (engine.add_method, flush_method) and break stretches longer than the box.

A stretch runs from one button wait to the next; the box shows 3 rows of 54 cells and scrolls, so a longer stretch would
push lines off before the player can read them. paginate() puts an extra hitAnyKey after a sentence.
"""
import re

import tlform
import tlrows

WIDTH, ROWS = 54, 3
# Longest text the game inserts, in cells, where it is not a name (9).
LONG = {'PRICE': 14, 'DATE_COST': 12, 'TALK_COST': 12, 'MAHJONG_COST': 12, 'MIXER_COST': 12, 'MEET_PLACE': 24,
        'DATE_SPOT': 24, 'INVITE_SPOT': 24, 'FREE_DAYS': 36, 'MEET_TIME': 10, 'CHOSEN_ITEM': 24,
        'CANCELLED_THING': 20, 'UNIVERSITY': 28, 'CHOSEN_VALUE_TEXT': 20, 'CLUB_NAME': 20}
TOKEN = re.compile(r'\{(?:cmd(\d+)|(call|var):([0-9A-F]{2}))\}|.', re.S)
WAITS = tlform.PAGE


def atoms(row, text):
    """(start offset in text, kind, value): kind is 'char' (value = cells), 'newline' or 'wait'."""
    notes = row['notes'].split('|')
    for m in TOKEN.finditer(text):
        if m[1] is None and m[2] is None:
            yield m.start(), 'char', m[0]
            continue
        index = int(m[1]) if m[1] is not None else int(m[3], 16)
        name = notes[index] if index < len(notes) else 'hitAnyKey'
        if m[2] == 'var':
            yield from ((m.start(), 'char', 'x') for _ in range(LONG.get(tlform.VARS.get(name), 9)))
        elif name == 'newLine':
            yield m.start(), 'newline', ''
        elif name in WAITS:
            yield m.start(), 'wait', ''


def layout(stretch):
    """Rows the window uses for the atoms of one stretch: [(offset of the first atom in the row)]."""
    loc, margin, word, starts = 1, 1, [], []

    def newline():
        nonlocal loc
        loc = 1

    def flush():
        nonlocal loc, word
        if not word:
            return
        chars = [c for _, c in word]
        if chars == [' '] and loc > WIDTH:
            word = []
            return
        if chars != [' '] and loc + len(chars) > WIDTH + 1 and loc > margin:
            newline()
        if loc > WIDTH:
            newline()
        if loc <= 1:
            loc = margin
            starts.append(word[0][0])
        loc += len(chars)
        word = []

    for offset, kind, value in stretch:
        if kind == 'newline':
            flush()
            if loc > 1:
                newline()
            continue
        if word and (value == ' ' or word[0][1] == ' '):
            flush()
        word.append((offset, value))
        if value == tlform.OPEN:
            flush()
            margin = loc
        elif value == tlform.CLOSE:
            flush()
            margin = 1
    flush()
    return starts


def stretches(row, text):
    part = []
    for atom in atoms(row, text):
        if atom[1] == 'wait':
            yield part
            part = []
        else:
            part.append(atom)
    yield part


def paginate(row, text, commands):
    """(text with extra waits, how many). `commands` is the block's command count: the new ones are appended."""
    cuts = []
    for part in stretches(row, text):
        while len(starts := layout(part)) > ROWS:
            limit = starts[ROWS]  # first offset that no longer fits
            ends = [n + 1 for n, (offset, kind, value) in enumerate(part[:-1])
                    if offset < limit and kind == 'char' and value in '.!?' + tlform.CLOSE
                    and part[n + 1][2] in (' ', '')]
            if ends:
                at = ends[-1]
            else:  # no sentence ends in the first three rows: break before the fourth
                at = next(n for n, a in enumerate(part) if a[0] >= limit)
            rest = part[at:]
            while rest and rest[0][2] == ' ':
                rest = rest[1:]
            if not rest or len(rest) == len(part):
                break
            cuts.append(rest[0][0])
            part = rest
    out, last = '', 0
    for n, cut in enumerate(cuts):
        out += text[last:cut].rstrip(' ') + tlform.token(commands + n)
        last = cut
    return out + text[last:], len(cuts)


assert tlrows.INSERTS['PRICE'] == LONG['PRICE']

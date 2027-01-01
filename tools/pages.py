"""Simulate the patched message window (engine.add_method, flush_method, left_margin_method) and break stretches longer
than the box.

A stretch runs from one button wait to the next; the box shows 3 rows of 432 VWF pixels (54 * 8) and scrolls, so a
longer stretch would push lines off before the player can read them. paginate() puts an extra hitAnyKey after a
sentence.

The indent of a speech (Lmarg) outlives a hitAnyKey: only its closing quote, clearAll, reset and WAITXA end it.
"""
import re

import font_vwf
import tlform
import tlrows

WIDTH_CELLS = 54
WIDTH, ROWS = WIDTH_CELLS * 8, 3  # 432 VWF pixels and 54 cells per row
# Longest text the game inserts, in characters; a name part takes 9.
LONG = tlrows.INSERTS
MARGIN_ENDS = {'clearAll', 'reset', 'WAITXA'}
TOKEN = re.compile(r'\{(?:cmd(\d+)|(call|var):([0-9A-F]{2}))\}|.', re.S)
# WAITXA waits for voice playback and calls Screen>>reset (flushing LC and resetting Lmarg) without clearing the box.
WAITS = tlform.PAGE - {'WAITXA'}


def atoms(row, text):
    """(start offset in text, kind, value): kind is 'char' (value = cells), 'newline' or 'wait' (value: it also ends
    the speech indent)."""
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
        elif name == 'WAITXA':
            yield m.start(), 'reset', ''
        elif name in WAITS:
            yield m.start(), 'wait', name in MARGIN_ENDS


def layout(stretch, margin=1):
    """(rows, Lmarg after the atoms) for one stretch. A row is (offset of its first atom, its text as drawn)."""
    loc, col, word, rows = 1, 0, [], []

    def newline():
        nonlocal loc
        loc = 1

    def flush():
        nonlocal loc, col, word
        if not word:
            return
        chars = [c for _, c in word]
        w = font_vwf.width_of(''.join(chars))
        if chars == [' ']:
            if loc <= 1 or loc + w > WIDTH + 1 or col >= WIDTH_CELLS:
                word = []
                return
        elif loc > margin and (loc + w > WIDTH + 1 or col + len(chars) > WIDTH_CELLS):
            newline()
        if loc > WIDTH:
            newline()
        if loc <= 1:
            if margin > 1:
                loc, col = 1 + font_vwf.QUOTE_WIDTH, 1
                rows.append((word[0][0], ' '))
            else:
                loc, col = 1, 0
                rows.append((word[0][0], ''))
        loc += w
        col += len(chars)
        rows[-1] = rows[-1][0], rows[-1][1] + ''.join(chars)
        word = []

    for offset, kind, value in stretch:
        if kind == 'newline':
            flush()
            if loc > 1:
                newline()
            continue
        if kind == 'reset':
            flush()
            margin = 1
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
    return rows, margin


def stretches(row, text):
    """(atoms, whether the wait that ends them also ends the speech indent)."""
    part = []
    for atom in atoms(row, text):
        if atom[1] == 'wait':
            yield part, atom[2]
            part = []
        else:
            part.append(atom)
    yield part, False


def boxes(row, text):
    """The rows of every stretch of a block, with the indent carried from one to the next."""
    margin = 1
    for part, ends in stretches(row, text):
        rows, margin = layout(part, margin)
        yield [line for _, line in rows]
        if ends:
            margin = 1


def paginate(row, text, commands):
    """(text with extra waits, how many). `commands` is the block's command count: the new ones are appended."""
    cuts, margin = [], 1
    for part, ends in stretches(row, text):
        while len(rows := layout(part, margin)[0]) > ROWS:
            limit = rows[ROWS][0]  # first offset that no longer fits
            stops = [n + 1 for n, (offset, kind, value) in enumerate(part[:-1])
                     if offset < limit and kind == 'char' and value in '.!?' + tlform.CLOSE
                     and part[n + 1][2] in (' ', '')]
            if stops:
                at = stops[-1]
            else:  # no sentence ends in the first three rows: break before the fourth
                at = next(n for n, a in enumerate(part) if a[0] >= limit)
            rest = part[at:]
            while rest and rest[0][2] == ' ':
                rest = rest[1:]
            if not rest or len(rest) == len(part):
                break
            # If the break falls on an existing newLine, replace it with hitAnyKey (which already emits a newline)
            # instead of emitting both and leaving a blank row.
            cut_start = rest[0][0]
            if rest[0][1] == 'newline':
                m_nl = TOKEN.match(text, cut_start)
                cut_end = m_nl.end()
                rest = rest[1:]
                while rest and rest[0][2] == ' ':
                    rest = rest[1:]
                if not rest:
                    break
                cut_end = rest[0][0]
            else:
                cut_end = cut_start
            cuts.append((cut_start, cut_end))
            margin = layout(part[:at], margin)[1]
            part = rest
        margin = 1 if ends else layout(part, margin)[1]
    out, last = '', 0
    for n, (cut_start, cut_end) in enumerate(cuts):
        out += text[last:cut_start].rstrip(' ') + tlform.token(commands + n)
        last = cut_end
    return out + text[last:], len(cuts)

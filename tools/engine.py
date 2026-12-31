"""The engine changes of the English disc: word wrap, speech quotes, name entry, joined dates and names, font glyphs.

methods(objects) returns {object index: new bytes} for KOJIN10.IM. Every patch checks the original bytes first.
"""
import psti
import stpatch
from stpatch import IF_FALSE, IF_TRUE, JUMP, oop

SPACE, ASCII_VALUE, CONCAT = 2515, 811, 1056
ADD, FLUSH, ADD_CHECK, ADD_NAME, PICK_CELL, SCHEDULE_MESSAGE, FRIENDS_RESULT = 5550, 5549, 5563, 7595, 7605, 7077, 7725
INFO_CARD, DRAW_NAME, NAME_SCREEN = 7490, 7594, 7606
LECTURE_TIP, PUPIL_COUNT = 7953, 7715
MEET_PLACE, MOVIE_THEATER = 5682, 3141
ASK_STRING = 1224  # #asString
BIRTHDAY, REGISTRATION, RESULT_NAME, GF_NAME, CARD_TITLE, TRACK_HEADER, MCRD_LABEL = 7608, 7631, 7727, 5630, 7664, 7628, 7660
STRING, FIND_STRING, COPY = 10, 1129, 1227
SPEECH_OPEN, SPEECH_CLOSE = 5559, 5560
NAME_LETTERS = 9  # per name part; tlrows.INSERTS counts on it


def push_temp(n):
    return bytes([0x10 + n])


def push_lit(n):
    return bytes([0x20 + n]) if n < 32 else bytes([0x80, 0x80 | n])


def push_var(n):
    return bytes([0x40 + n])


def store_var(n):
    return bytes([0x82, 0xc0 | n])


def send0(n):
    """The one-byte form reaches literals 0-15 only: 0xd0 + 17 would be a send of one argument."""
    return bytes([0xd0 + n]) if n < 16 else bytes([0x83, n])


def send1(n):
    return bytes([0xe0 + n]) if n < 16 else bytes([0x83, 1 << 5 | n])


SELF, POP, NIL, ONE, RET_SELF = b'\x70', b'\x87', b'\x73', b'\x76', b'\x78'
ADD_OP, GT, LE, EQ = b'\xb0', b'\xb3', b'\xb4', b'\xb6'
IDENTICAL, SIZE = b'\xc6', b'\xc2'


def add_method(original):
    """add: keeps a whole word in LC; a space closes it, so flush can move the word to the next line.

    LC isNil ifFalse: [(ch = ' ' or: [LC = ' ']) ifTrue: [self flush]].
    LC isNil ifTrue: [LC := ch] ifFalse: [LC := LC , ch]
    """
    stpatch.expect(original, 0, '4173c6a807')
    header, literals, _ = stpatch.split(original)
    literals[3] = oop(SPACE)  # was the kinsoku table, which English does not need
    lc, space, concat, flush = 1, 3, 4, 10
    code = stpatch.assemble([
        push_var(lc), NIL, IDENTICAL, (IF_TRUE, 'start'),
        push_temp(0), push_lit(space), EQ, (IF_TRUE, 'flush'),
        push_var(lc), push_lit(space), EQ, (IF_FALSE, 'append'),
        ('label', 'flush'), SELF, send0(flush), POP, (JUMP, 'start'),
        ('label', 'append'), push_var(lc), push_temp(0), send1(concat), store_var(lc), RET_SELF,
        ('label', 'start'), push_temp(0), store_var(lc), RET_SELF,
    ])
    return stpatch.join(header, literals, code)


def flush_method(original):
    """flush writes the pending word, on a new line when it does not fit in the 54 cells."""
    stpatch.expect(original, 0, '4073c6a81b')
    header, literals, _ = stpatch.split(original)
    lc, loc, width, flush_string, left_margin, newline = range(6)
    margin, space = len(literals), len(literals) + 1
    literals += [literals_of_margin(), oop(SPACE)]
    code = stpatch.assemble([
        push_var(lc), NIL, IDENTICAL, (IF_TRUE, 'end'),
        push_var(lc), push_lit(space), EQ, (IF_FALSE, 'word'),
        push_var(loc), ONE, LE, (IF_TRUE, 'drop'),  # no space at the start of a row
        push_var(loc), push_var(width), GT, (IF_FALSE, 'draw'),
        ('label', 'drop'), NIL, store_var(lc), RET_SELF,  # nor past the last column
        ('label', 'word'),
        push_var(loc), push_var(lc), SIZE, ADD_OP, push_var(width), ONE, ADD_OP, GT, (IF_FALSE, 'draw'),
        push_var(loc), push_var(margin), GT, (IF_FALSE, 'draw'),
        SELF, send0(newline), POP,
        ('label', 'draw'),
        push_var(loc), push_var(width), GT, (IF_FALSE, 'margin'),
        SELF, send0(newline), POP,
        ('label', 'margin'),
        push_var(loc), ONE, LE, (IF_FALSE, 'print'),
        SELF, send0(left_margin), POP,
        ('label', 'print'),
        SELF, push_var(lc), send1(flush_string), POP,
        push_var(loc), push_var(lc), SIZE, ADD_OP, store_var(loc),
        NIL, store_var(lc),
        ('label', 'end'), RET_SELF,
    ])
    return stpatch.join(header, literals, code)


def literals_of_margin():
    return oop(2547)  # Assoc(#Lmarg -> 1)


def name_length(original):
    """addCharacterName:with: stops each name part at NAME_LETTERS bytes (was 12), a two-byte Kanji included."""
    stpatch.expect(original, 14, 'c281800cb2')
    stpatch.expect(original, 34, 'c213b181800cb2')
    limit = bytes([0x81, 0x80, NAME_LETTERS]) + LE
    size_of_new = b'\x11' + SIZE + ADD_OP  # + temp1 size
    original = stpatch.splice(original, 34, 41, SIZE + b'\x13\xb1' + size_of_new + limit)
    return stpatch.splice(original, 14, 19, SIZE + size_of_new + limit)


def ascii_numbers(original):
    """A number shown inside English dialogue: asString, where the original made full-width digits."""
    header, literals, code = stpatch.split(original)
    literals[literals.index(oop(2751))] = oop(ASK_STRING)  # #asKanjiString
    return stpatch.join(header, literals, code)


def lecture_tip(original, objects):
    """講義情報: 'Monday, period 1', not a Japanese comma and full-width digits."""
    header, literals, code = stpatch.split(ascii_numbers(original))
    literals[literals.index(oop(2867))] = add_string(objects, ', period ')
    return stpatch.join(header, literals, code)


def keyboard_cell(original):
    """selOnCV: a cell is a letter and a space. Accept any character above the space, and copy only that character.

    Kanji (two bytes) keep working: the copy runs to temp6 + mbLength - 1.
    """
    stpatch.expect(original, 77, '1116c083137 6b3'.replace(' ', ''))
    stpatch.expect(original, 93, '161676b0')
    header, literals, code = stpatch.split(original)
    mb_length = code[81] & 31
    value = len(literals)
    literals.append(oop(ASCII_VALUE))
    method = stpatch.join(header, literals, code)
    # temp6 + (temp1 at: temp6) mbLength - 1
    last = bytes([0x16, 0x11, 0x16, 0xc0, 0x83, mb_length, 0xb0, 0x76, 0xb1])
    method = stpatch.splice(method, 94, 97, last)
    return stpatch.splice(method, 80, 84, bytes([0x83, value, 0x81, 0x80, 32, 0xb3]))


def schedule_message(original):
    """'Monday' , ' ' , hour , ':00' (the original joined weekday and hour with nothing between)."""
    stpatch.expect(original, 29, 'eceb')
    header, literals, code = stpatch.split(original)
    space = len(literals)
    literals.append(oop(SPACE))
    method = stpatch.join(header, literals, code)
    concat = literals.index(oop(CONCAT))
    return stpatch.splice(method, 31, 31, push_lit(space) + send1(concat))


def friends_result(original):
    """The pupil's full name in one piece: the original drew the two kanji of the surname apart from the rest."""
    stpatch.expect(original, 15, '402d1021')
    stpatch.expect(original, 26, '402b1021')
    header, literals, code = stpatch.split(original)
    put_color = literals.index(oop(3872))  # at:put:color:
    whole = bytes([0x40, 0x2d, 0x10, 0x21, 0x83, 3 << 5 | put_color, 0x87])
    return stpatch.splice(original, 15, 38, whole)


def info_card(original):
    """showInfo hides a locked fact behind '?' after copying its label: 10 cells, where Japanese had 8 or 14 bytes."""
    stpatch.expect(original, 119, '127620')
    stpatch.expect(original, 138, '127681800e')
    original = stpatch.splice(original, 140, 143, bytes([0x81, 0x80, 10]))
    return stpatch.splice(original, 121, 122, bytes([0x81, 0x80, 10]))


def add_check(original):
    """addCheck: flush the closing word BEFORE resetting Lmarg/LMnest, so a wrapped last word keeps its quote indent."""
    stpatch.expect(original, 44, '7682c67582c07088d787d987')
    reordered = bytes.fromhex('70d7877682c67582c070d987')  # self flush. Lmarg := 1. LMnest := 0. self resetName.
    return stpatch.splice(original, 44, 56, reordered)


def given_name_column(original):
    """getCharacterNameBy:voices: shift 'First' label left one cell (0x28 -> 0x26) so it clears the underline like 'Last'."""
    header, literals, code = stpatch.split(original)
    literals[literals.index(0x00280002)] = 0x00260002
    return stpatch.join(header, literals, code)


def add_string(objects, text):
    """A new String object; returns its oop."""
    data = text.encode('cp932')
    objects.append(psti.Object(STRING, 0, data, bytes(-len(data) % 4)))
    return oop(len(objects) - 1)


def meet_place(original, objects):
    """デート待ち合わせ場所: a movie date meets at #映画館. That symbol stays (適当にぶらつく performs it as a selector),
    so the text a line shows is its own String."""
    header, literals, code = stpatch.split(original)
    literals[literals.index(oop(MOVIE_THEATER))] = add_string(objects, 'the movie theater')
    return stpatch.join(header, literals, code)


def month_and_day(original, objects):
    """getBirthdayBy:voices:on: the English month slots and columns.

    The chosen month is drawn from the start of its 8-byte slot (the Japanese slot began with two blanks), the day and
    its suffix move right of it, the day has no suffix and the button under the days reads 'Day'.
    """
    stpatch.expect(original, 545, '22b82 0b0'.replace(' ', ''))
    stpatch.expect(original, 559, '818005')
    stpatch.expect(original, 595, '1280a62d22')
    method = stpatch.splice(original, 595, 603, NIL)
    method = stpatch.splice(method, 559, 562, bytes([0x81, 0x80, 7]))
    method = stpatch.splice(method, 547, 548, ONE)
    header, literals, code = stpatch.split(method)
    literals[13] = add_string(objects, 'Day')  # was the suffix, now only the button
    literals[literals.index(0x0034000a)] = 0x003a000a
    literals[literals.index(0x00080002)] = 0x00000002  # 'Day' from the button's first cell, or its 'y' is cut off
    return stpatch.join(header, literals, code)


def registration_name(original, objects):
    """characterMake: 'Name  Given Family' on the sheet the registration screens share."""
    stpatch.expect(original, 68, '2b21')
    stpatch.expect(original, 75, '0d0e833c')
    header, literals, code = stpatch.split(original)
    space = len(literals)
    literals.append(oop(SPACE))
    literals[11] = add_string(objects, 'Name')  # was #名前, 'First' on the keyboard screen
    method = stpatch.join(header, literals, code)
    comma = code[77:79]
    return stpatch.splice(method, 75, 79, b'\x0e' + push_lit(space) + comma + b'\x0d' + comma)


def result_name(original):
    """showPlayerResult: given name first."""
    stpatch.expect(original, 17, '0d24e80ee8')
    header, literals, code = stpatch.split(original)
    code = bytearray(code)
    code[17], code[20] = 0x0e, 0x0d
    literals[literals.index(oop(7726))] = oop(SPACE)
    return stpatch.join(header, literals, code)


def girlfriend_name(original):
    """ＧＦの名前: the given name is the part before the space (the original skipped a two-kanji surname)."""
    stpatch.expect(original, 3, '10818005')
    header, literals, code = stpatch.split(original)
    space, find = len(literals), len(literals) + 1
    literals += [oop(SPACE), oop(FIND_STRING)]
    method = stpatch.join(header, literals, code)
    # temp0 copyFrom: 1 to: (temp0 findString: ' ') - 1
    new = b'\x10\x76\x10' + push_lit(space) + bytes([0x83, 1 << 5 | find]) + b'\x76\xb1\xf0'
    return stpatch.splice(method, 3, 10, new)


FULL_WIDTH = ''.join({' ': '　', "'": '’', '"': '”', '\\': '＼', '-': '－', '~': '～'}.get(c, chr(ord(c) + 0xfee0))
                     for c in map(chr, range(32, 127)))


def card_title(original, objects):
    """mcrdHeader:with: the console shows only Shift-JIS in the 64-byte card title, so the name is made full width.

    Only the given name is written: the prefix, slot and date leave 20 bytes, too few for both names.
    The loop replaces the two name concatenations (pc 99-102), so the System File branch, which jumps to pc 103,
    skips it and keeps its own title.
    """
    stpatch.expect(original, 76, 'a419')  # System File jumps to pc 103
    stpatch.expect(original, 99, '0de80ee8e86b13c2')
    header, literals, code = stpatch.split(original)
    concat, copy = literals.index(oop(CONCAT)), literals.index(oop(COPY))
    ascii_value, table = len(literals), len(literals) + 1
    literals += [oop(ASCII_VALUE), add_string(objects, FULL_WIDTH)]
    header[0] += 2  # frame size and temporary count: two more, for the name and the index
    header[1] += 2
    title, name, index = 3, 6, 7
    add = send1(concat)
    char = push_temp(name) + push_temp(index) + b'\xc0' + send0(ascii_value)
    # The index into the table is c * 2 - 63 (and one more for the second byte).
    double = char + b'\x77\xb8' + bytes([0x81, 0x80, 63]) + b'\xb1'
    loop = stpatch.assemble([
        bytes([0x68 + title]), b'\x0e', bytes([0x68 + name]), ONE, bytes([0x68 + index]),
        ('label', 'loop'), push_temp(index), push_temp(name), SIZE, LE, (IF_FALSE, 'end'),
        char + bytes([0x81, 0x80, 0x80]) + b'\xb2', (IF_FALSE, 'wide'),
        push_temp(title) + push_lit(table) + double + double + ONE + ADD_OP + bytes([0xf0 + copy]) + add,
        bytes([0x68 + title]), (JUMP, 'next'),
        ('label', 'wide'),
        push_temp(title) + push_temp(name) + push_temp(index) + push_temp(index) + ONE + ADD_OP
        + bytes([0xf0 + copy]) + add + bytes([0x68 + title]),
        push_temp(index) + ONE + ADD_OP + bytes([0x68 + index]),
        ('label', 'next'), push_temp(index) + ONE + ADD_OP + bytes([0x68 + index]), (JUMP, 'loop'),
        ('label', 'end'), push_temp(title),
    ])
    return stpatch.splice(stpatch.join(header, literals, code), 99, 103, loop)


def track_header(original):
    """getUnivNameBy:voices:on: shift 'Track' and 'Arts'/'Sciences' left one cell so 'Sciences' clears 'No. 1'."""
    header, literals, code = stpatch.split(original)
    for old, new in ((0x00040002, 0x00020002), (0x00100002, 0x000E0002)):
        literals[literals.index(old)] = new
    return stpatch.join(header, literals, code)


def mcrd_label(original):
    """makeMcrdFile:header: skip the 26-byte full-width 'Kojin Kyouju ' prefix (was 10-byte JP) and keep all 64 title bytes."""
    stpatch.expect(original, 11, '81800f818040')
    return stpatch.splice(original, 11, 17, bytes([0x81, 0x80, 31, 0x81, 0x80, 68]))


def methods(objects):
    changed = {
        ADD: add_method(objects[ADD].data),
        FLUSH: flush_method(objects[FLUSH].data),
        ADD_CHECK: add_check(objects[ADD_CHECK].data),
        ADD_NAME: name_length(objects[ADD_NAME].data),
        PICK_CELL: keyboard_cell(objects[PICK_CELL].data),
        SCHEDULE_MESSAGE: schedule_message(objects[SCHEDULE_MESSAGE].data),
        FRIENDS_RESULT: friends_result(objects[FRIENDS_RESULT].data),
        INFO_CARD: info_card(objects[INFO_CARD].data),
        NAME_SCREEN: given_name_column(objects[NAME_SCREEN].data),
        BIRTHDAY: month_and_day(objects[BIRTHDAY].data, objects),
        REGISTRATION: registration_name(objects[REGISTRATION].data, objects),
        RESULT_NAME: result_name(objects[RESULT_NAME].data),
        GF_NAME: girlfriend_name(objects[GF_NAME].data),
        CARD_TITLE: card_title(objects[CARD_TITLE].data, objects),
        LECTURE_TIP: lecture_tip(objects[LECTURE_TIP].data, objects),
        PUPIL_COUNT: ascii_numbers(objects[PUPIL_COUNT].data),
        MEET_PLACE: meet_place(objects[MEET_PLACE].data, objects),
        TRACK_HEADER: track_header(objects[TRACK_HEADER].data),
        MCRD_LABEL: mcrd_label(objects[MCRD_LABEL].data),
        # 「 and 」 open and close the name plate; the English stores the half-width brackets.
        SPEECH_OPEN: b'\xa2',
        SPEECH_CLOSE: b'\xa3',
    }
    return changed


# Opening KOJIN11.DAT reads its 0x69E6-byte directory as two CD requests, 13 sectors and a part of one. With the
# English image the heap moves, and at some buffer addresses the second request never gets its callback: black boot.
# Read the 14 whole sectors in one request instead. file offset -> (original instruction, replacement)
DIRECTORY = {
    0x6B4C: (0x02202021, 0x24047000),  # malloc(size):  move a0,s1          -> addiu a0,zero,0x7000
    0x6B88: (0x02203021, 0x24067000),  # read(.., size): move a2,s1          -> addiu a2,zero,0x7000
    0x6B8C: (0x10510005, 0x1C400005),  # read ok?:      beq v0,s1,+5        -> bgtz v0,+5
}


def program(exe):
    """The code patches to SLPS_013.54."""
    out = bytearray(exe)
    for at, (old, new) in DIRECTORY.items():
        if exe[at:at + 4] != old.to_bytes(4, 'little'):
            raise ValueError(f'unexpected instruction at {at:#x}')
        out[at:at + 4] = new.to_bytes(4, 'little')
    return out


QUOTES = {
    0xa2: ['........', '........', '..#...#.', '.#...#..', '.##..##.', '.##..##.'],
    0xa3: ['........', '........', '.##..##.', '.##..##.', '..#...#.', '.#...#..'],
}


def quote_glyphs(font):
    """A8X16RK.FN with curly double quotes in the slots of the half-width corner brackets."""
    out = bytearray(font)
    for code, rows in QUOTES.items():
        glyph = bytes(int(row.replace('#', '1').replace('.', '0'), 2) for row in rows)
        out[(code + 1) * 16:(code + 2) * 16] = glyph.ljust(16, b'\0')
    return bytes(out)


def keyboard_page(rows):
    """One name-entry page: 8 rows of 23 cells, two bytes a cell; the last byte of the last row is dropped."""
    assert len(rows) <= 8 and all(len(r) <= 23 for r in rows), rows
    rows = [*rows, *[''] * (8 - len(rows))]
    return ''.join(''.join(c.ljust(2) for c in row.ljust(23)) for row in rows)[:-1]


KEYBOARD = {
    'PL_11_0005': keyboard_page(['ABCDEFGHIJ', 'KLMNOPQRST', 'UVWXYZ', '', '0123456789', "-'.,!?"]),
    'PL_11_0006': keyboard_page(['abcdefghij', 'klmnopqrst', 'uvwxyz', '', '0123456789', "-'.,!?"]),
    'PL_11_0007': keyboard_page(['0123456789', '', "-'.,!?&*+=", ':;']),
}

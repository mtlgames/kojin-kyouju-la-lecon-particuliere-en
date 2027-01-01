"""The engine patches (engine.py, stpatch.py, pages.py) and the pointers of the English VM image."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import boxes_en  # noqa: E402
import disc  # noqa: E402
import engine  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import font_vwf  # noqa: E402
import pages  # noqa: E402
import psti  # noqa: E402
import st_refs  # noqa: E402
import stpatch  # noqa: E402
import tlform  # noqa: E402
import tlrows  # noqa: E402
import vwf_mips  # noqa: E402

needs_dump = pytest.mark.skipif(not disc.CUE.is_file(), reason='needs the dump in rom/')


@needs_dump
def test_splicing_nothing_leaves_every_method_alone():
    objects = psti.unpack(disc.read('KOJIN10.IM')).objects
    changed = []
    for i, o in enumerate(objects):
        if o.flags & 0x80 and o.cls == 0 and len(o.data) > 4:
            try:
                same = stpatch.splice(o.data, 0, 0, b'') == o.data
            except (ValueError, IndexError):
                continue
            if not same:
                changed.append(i)
    # A short jump may be re-encoded only where the original used the long form for a short distance.
    assert len(changed) < len(objects) // 100, changed[:10]


@needs_dump
def test_english_image_has_only_real_pointers():
    src = extract.Source()
    before = [o.data for o in src.image.objects]
    im = psti.unpack(english.image(src, english.load()['IM']))
    count = len(im.objects)

    def bad(v):  # odd is a SmallInteger, bit 1 or 2 an immediate point
        return not v & 7 and not (v >= 0x10000 and (v - 0x10000) // 8 < count)

    for i, o in enumerate(im.objects):
        if i < len(before) and o.data == before[i]:
            continue
        if o.flags & 0x80:
            words = struct.unpack_from(f'<{o.data[2]}I', o.data, 4)
        elif o.flags & 0x40:
            words = struct.unpack(f'<{len(o.data) // 4}I', o.data)
        else:
            continue
        assert not [hex(v) for v in words if bad(v)], i
    # New pointer arrays carry the flags the game's own arrays have.
    assert {o.flags & ~3 for o in im.objects[len(before):] if o.cls == 11} == {0x48}


@needs_dump
def test_program_patch_changes_only_its_instructions():
    exe = disc.read('SLPS_013.54')
    out = engine.program(exe, 9800)
    assert len(out) == len(exe)
    allowed = [(at, at + 3) for at in engine.DIRECTORY] + vwf_mips.allowed_ranges()
    outside = [i for i, (a, b) in enumerate(zip(exe, out)) if a != b and not any(lo <= i <= hi for lo, hi in allowed)]
    assert not outside, outside[:10]
    with pytest.raises(ValueError):
        engine.program(bytes(out), 9800)


def run(method, objects, temps, sends, ivs=(), start=0, stop=None, this='self'):
    """Interpret the bytecode two patched methods use. Strings are bytes; `sends` answers the other selectors."""
    header, literals, code = stpatch.split(method)
    listed = {pc: (raw, kind, target) for pc, raw, kind, target in stpatch.instructions(code)}

    def literal(n):
        return bytes(objects[(literals[n] - 0x10000) // 8].data)

    def send(selector, receiver, args):
        selector = selector.decode()
        if selector == ',':
            return receiver + args[0]
        if selector == 'copyFrom:to:':
            return receiver[args[0] - 1:args[1]]
        if selector == 'asciiValue':
            return receiver
        return sends[selector](receiver, *args)

    arith = {0xb0: lambda a, b: a + b, 0xb1: lambda a, b: a - b, 0xb2: lambda a, b: a < b,
             0xb3: lambda a, b: a > b, 0xb4: lambda a, b: a <= b, 0xb5: lambda a, b: a >= b,
             0xb6: lambda a, b: a == b, 0xb8: lambda a, b: a * b, 0xc6: lambda a, b: a is b}
    stack, pc = [], start
    for _ in range(20000):
        if stop and code[pc:pc + len(stop)] == stop:
            return temps
        raw, kind, target = listed[pc]
        op, pc = raw[0], pc + len(raw)
        if kind:
            if kind == stpatch.JUMP or stack.pop() == (kind == stpatch.IF_TRUE):
                pc = target
        elif op < 0x10:
            stack.append(ivs[op])
        elif op < 0x20:
            stack.append(temps[op - 0x10])
        elif op < 0x40:
            stack.append(literal(op - 0x20))
        elif op < 0x60:
            stack.append(sends['__var_get__'](literals[op - 0x40]))
        elif 0x68 <= op < 0x70:
            temps[op - 0x68] = stack.pop()
        elif op in (0x70, 0x73, 0x75, 0x76, 0x77):
            stack.append({0x70: this, 0x73: None, 0x75: 0, 0x76: 1, 0x77: 2}[op])
        elif op == 0x78:
            return this
        elif op == 0x7c:
            return stack.pop()
        elif op == 0x81 and raw[1] >> 6 == 2:
            stack.append(int.from_bytes(raw[1:], 'big') & 0x3fff)
        elif op == 0x81 and raw[1] >> 6 == 1:
            temps[raw[1] & 63] = stack[-1]
        elif op == 0x82 and raw[1] >> 6 == 3:
            sends['__var_set__'](literals[raw[1] & 63], stack.pop())
        elif op == 0x83:
            args = [stack.pop() for _ in range(raw[1] >> 5)][::-1]
            stack.append(send(literal(raw[1] & 31), stack.pop(), args))
        elif op == 0x87:
            stack.pop()
        elif op == 0x88:
            stack.append(stack[-1])
        elif op == 0xbb:
            y = stack.pop()
            stack.append((stack.pop(), y))
        elif op == 0xc0:
            index = stack.pop()
            stack.append(stack.pop()[index - 1])
        elif op == 0xc1:
            val = stack.pop()
            key = stack.pop()
            stack.append(sends['at:put:'](stack.pop(), key, val))
        elif op == 0xc2:
            stack.append(len(stack.pop()))
        elif op in arith:
            b = stack.pop()
            stack.append(arith[op](stack.pop(), b))
        elif op >= 0xd0:
            args = [stack.pop() for _ in range((op - 0xd0) >> 4)][::-1]
            stack.append(send(literal(op & 15), stack.pop(), args))
        else:
            raise AssertionError(f'opcode {op:#x}')
    raise AssertionError('no end')


def full_width(number, _=None):
    return str(number).translate(str.maketrans('0123456789', '０１２３４５６７８９')).encode('cp932')


@needs_dump
@pytest.mark.parametrize('name', ['', 'Christina', 'Ab', '亜'])
def test_memory_card_title_is_64_bytes(name):
    src = extract.Source()
    im = psti.unpack(english.image(src, english.load()['IM']))
    sends = {'asKanjiString:': full_width, 'month': lambda _: 12, 'day': lambda _: 31}
    for slot, system in ((0, True), (3, False)):
        temps = [None] * 8
        temps[4] = slot
        # From the prefix (pc 70) to the header's assembly, `header , title asByteArray`.
        start = 70
        out = run(im.objects[engine.CARD_TITLE].data, im.objects, temps, sends,
                  ivs={13: b'Family', 14: name.encode('cp932')}, start=start, stop=b'\x12\x13\xde')
        title = out[3]
        assert len(title) == 64, (slot, name)
        text = title.decode('cp932').rstrip('　')
        if system:
            assert text == 'Ｋｏｊｉｎ　Ｋｙｏｕｊｕ　Ｓｙｓｔｅｍ　Ｆｉｌｅ'
        else:
            wide = name.translate(str.maketrans({c: chr(ord(c) + 0xfee0) for c in map(chr, range(33, 127))}))
            assert text == ('Ｋｏｊｉｎ　Ｋｙｏｕｊｕ　３：１２／３１　' + wide).rstrip('　')


@needs_dump
def test_a_name_part_stops_at_nine_bytes():
    objects = psti.unpack(disc.read('KOJIN10.IM')).objects
    method = engine.name_length(objects[engine.ADD_NAME].data)

    def add(name, typed):
        kept = [name]
        sends = {'dictAt:': lambda *_: name, 'findString:': lambda s, c: s.find(c) + 1,
                 'with:with:': lambda s, a, b: s + a + b, 'updateCharacterName:': lambda *_: None,
                 'dictAt:put:': lambda _, key, value: kept.__setitem__(0, value)}
        temps = [None] * 8
        temps[0], temps[1] = 'key', typed
        run(method, objects, temps, sends)
        return kept[0]

    kanji = '亜'.encode('cp932')
    assert add(b'Abcdefgh', b'i') == b'Abcdefghi'
    assert add(b'Abcdefghi', b'j') == b'Abcdefghi j'  # a full first part: the letter starts the second
    assert add(b'Abcdefgh', kanji) == b'Abcdefgh ' + kanji
    assert add(b'Abcdefg', kanji) == b'Abcdefg' + kanji
    assert add(b'A Abcdefgh', b'i') == b'A Abcdefghi'
    assert add(b'A Abcdefghi', b'j') == b'A Abcdefghi'
    assert add(b'A Abcdefgh', kanji) == b'A Abcdefgh'


@needs_dump
def test_translated_weekdays_still_convert_to_their_number():
    src = extract.Source()
    im = psti.unpack(english.image(src, english.load()['IM']))
    # String>>asInteger, object 5343; the weekday symbols from Sunday on.
    names = [bytes(im.objects[i].data) for i in english.WEEKDAYS.values()]
    assert names[0] == b'Sunday' and names[6] == b'Saturday'
    assert [run(im.objects[5343].data, im.objects, [None] * 8, {}, this=name) for name in names] == list(range(7))


@needs_dump
def test_text_the_engine_inserts_is_english():
    """Every string or symbol a tlform.VARS method can return, its literal tables included."""
    src = extract.Source()
    refs = st_refs.References(src.image.objects)
    built = psti.unpack(english.image(src, english.load()['IM'])).objects
    japanese = []
    for method, selector in refs.methods.items():
        if refs.text(selector) not in {*tlform.VARS, 'blockNoName:'}:  # the hour the lesson times are built from
            continue
        literals = st_refs.slots(built[method])
        for n in st_refs.pushed_literals(built[method]):
            if n >= len(literals) or literals[n] is None:
                continue
            table = built[literals[n]].cls == 11
            for i in st_refs.slots(built[literals[n]]) if table else [literals[n]]:
                o = built[i] if i is not None else None
                if o and o.cls in (st_refs.STRING, st_refs.SYMBOL) and not o.flags and not o.data.isascii():
                    japanese.append((refs.text(selector), i, o.data.decode('cp932', 'replace')))
    assert not japanese


def test_insert_widths_cover_the_longest_string():
    rows = {r['ptr']: r['en'] for r in english.load()['IM']}
    longest = {'STAR_SIGN': (2822,), 'UNIVERSITY': (2643,), 'GF_FULL': (5980,), 'GF': (5976,), 'CLUB': (2681,),
               'CLUB_NAME': (2681,), 'CHOSEN_ITEM': (4614, 4117), 'MEET_PLACE': (5052,), 'DATE_SPOT': (5052,)}
    for tag, ids in longest.items():
        assert tlrows.INSERTS[tag] >= max(len(rows[i]) for i in ids), tag
    assert tlrows.INSERTS['FREE_DAYS'] >= len(rows[8158] + '18:00' + rows[8159])


@needs_dump
def test_every_stretch_of_every_bank_fits_the_box():
    active = {name[:-3] for name in extract.Source().active}
    counts = boxes_en.command_counts()
    bad = []
    for name, rows in english.load().items():
        if name not in active:
            continue
        tlform.attach_plates(rows)
        for r in rows:
            if r['box'] == 'dialogue' and r['en'] and tlrows.group(r) != 'event':
                text, _ = pages.paginate(r, tlform.compile(r, r['en']), counts[r['id']])
                bad += [r['id'] for box in pages.boxes(r, text) if len(box) > pages.ROWS]
    assert not bad, bad[:10]


def test_no_row_starts_with_a_space():
    row = {'notes': 'newLine'}
    rows, _ = pages.layout(list(pages.atoms(row, 'One.{cmd0} Two.')))
    assert [line for _, line in rows] == ['One.', 'Two.']


def test_the_speech_indent_outlives_a_wait():
    row = {'notes': 'hitAnyKey'}
    text = tlform.OPEN + 'Hello.{cmd0}' + 'word ' * 30 + tlform.CLOSE
    first, second = pages.boxes(row, text)
    assert second[0].startswith(' word') and max(map(font_vwf.row_width, second)) <= pages.WIDTH


def test_vwf_mips_assembles_without_hazards():
    block_a, block_b, block_c, block_d = vwf_mips.build_blocks(9800)
    assert len(block_a) <= vwf_mips.BLOCK_A_MAX - vwf_mips.BLOCK_A_ADDR
    assert len(block_b) <= vwf_mips.BLOCK_B_MAX - vwf_mips.BLOCK_B_ADDR
    assert len(block_c) <= vwf_mips.BLOCK_C_MAX - vwf_mips.BLOCK_C_ADDR
    assert len(block_d) <= vwf_mips.BLOCK_D_MAX - vwf_mips.BLOCK_D_ADDR
    assert len(font_vwf.vwf_table()) == font_vwf.VWF_TABLE_SIZE


@needs_dump
def test_vwf_flush_and_left_margin_bytecode_matches_pages():
    src = extract.Source()
    objs = list(src.image.objects)
    patched = engine.methods(objs)
    _, fl_lits, _ = stpatch.split(patched[engine.FLUSH])
    vwf_col_oop = fl_lits[-1]
    state = {
        stpatch.oop(2549): None,   # LC
        stpatch.oop(2546): 1,      # Loc
        stpatch.oop(5542): 54,     # Width
        stpatch.oop(2547): 1,      # Lmarg
        vwf_col_oop: 0,            # VwfCol
    }
    rows = []

    def newline(_):
        state[stpatch.oop(2546)] = 1

    def prin1(s):
        rows.append(s.decode('latin1'))

    def flush_string(_, s):
        if not rows or state[stpatch.oop(2546)] <= 1:
            rows.append('')
        rows[-1] += s.decode('latin1')

    def left_margin(_):
        run(patched[engine.LEFT_MARGIN], objs, [None] * 4, sends)

    sends = {
        '__var_get__': lambda oop: state[oop],
        '__var_set__': lambda oop, val: state.__setitem__(oop, val),
        'newline': newline,
        'leftMargin': left_margin,
        'prin1': prin1,
        'flushString:': flush_string,
    }
    # Simulate opening quote + long speech wrapping across rows
    state[stpatch.oop(2549)] = b'\xa2'
    run(patched[engine.FLUSH], objs, [None] * 4, sends)
    state[stpatch.oop(2547)] = state[stpatch.oop(2546)]  # Lmarg := Loc (= 9)
    for token in ('Hello', ' ', 'world,', ' ', 'this', ' ', 'is', ' ', 'a', ' ', 'proportional', ' ',
                  'wide', ' ', 'Arimo', ' ', 'dialog', ' ', 'font', ' ', 'wrapping', ' ', 'cleanly.'):
        state[stpatch.oop(2549)] = token.encode('latin1')
        run(patched[engine.FLUSH], objs, [None] * 4, sends)
    assert len(rows) == 2
    assert rows[0].startswith('\xa2Hello')
    assert rows[1].startswith(' ')
    assert all(len(r) <= 54 and font_vwf.row_width(r.replace('\xa2', '\uff62')) <= 432 for r in rows)


@needs_dump
def test_set_title_window_sizes_plate_by_vwf_width():
    src = extract.Source()
    objs = list(src.image.objects)
    patched = engine.methods(objs)
    # MsgWndParam[0] (6510) places TitleWindow at origin 12@140, vram 48@14, extent 16@1.
    assert patched[engine.TITLE_PARAM] == struct.pack('<4I', 0x00180232, 0x0060003a, 0x00200006, 0x000000ff)
    method = patched[engine.SET_TITLE_WINDOW]
    _, lits, _ = stpatch.split(method)
    vars_map = {lits[0]: 'TitleBase', lits[1]: 'TitleWindow', lits[2]: 'DrawnSem', lits[3]: 'Player'}
    for name, expected_sprite in (
        (b'', None),
        (b'Sae', 127),
        (b'Haruka', 128),
        (b'Yamamoto', 129),
        (b'Worried Man', 130),
        (b'Mystery Woman', 131),
    ):
        calls = []
        sends = {
            '__var_get__': lambda oop: vars_map[oop],
            'clear': lambda recv: calls.append(('clear', recv)),
            'changeWith:': lambda recv, sp: calls.append(('changeWith:', recv, sp)),
            'at:put:': lambda recv, pt, val: calls.append(('at:put:', recv, pt, val)),
            'NOSTAT': lambda recv: calls.append(('NOSTAT', recv)),
            'show': lambda recv: calls.append(('show', recv)),
            'initSignals': lambda recv: calls.append(('initSignals', recv)),
            'wait': lambda recv: calls.append(('wait', recv)),
        }
        run(method, objs, [name, None, None, None], sends)
        if expected_sprite is None:
            assert ('changeWith:', 'TitleBase', 127) not in calls
            assert not any(c[0] == 'at:put:' for c in calls)
        else:
            assert ('changeWith:', 'TitleBase', expected_sprite) in calls, (name, font_vwf.row_width(name.decode()), calls)
            assert ('at:put:', 'TitleWindow', (0, 0), name) in calls
        assert ('wait', 'DrawnSem') in calls


def test_long_stretch_gets_an_extra_wait():
    row = {'notes': 'hitAnyKey'}
    sentence = 'This sentence fills a good part of one row of the box. '
    text, added = pages.paginate(row, sentence * 5, 1)
    assert added >= 1
    for box in pages.boxes(row, text):
        assert len(box) <= pages.ROWS


def test_short_stretch_is_left_alone():
    assert pages.paginate({'notes': ''}, 'A short line.', 1) == ('A short line.', 0)


@needs_dump
def test_registration_name_uses_extended_literal_space():
    src = extract.Source()
    objs = list(src.image.objects)
    method = engine.registration_name(objs[engine.REGISTRATION].data, objs)
    _, lits, code = stpatch.split(method)
    space_idx = lits.index(stpatch.oop(engine.SPACE))
    assert space_idx >= 32
    assert bytes([0x0e, 0x80, 0x80 | space_idx]) in code


@needs_dump
def test_mcrd_label_skips_english_prefix():
    src = extract.Source()
    method = engine.mcrd_label(src.image.objects[engine.MCRD_LABEL].data)
    _, _, code = stpatch.split(method)
    assert code[11:17] == bytes([0x81, 0x80, 31, 0x81, 0x80, 68])


@needs_dump
def test_add_check_flushes_before_resetting_margin():
    src = extract.Source()
    method = engine.add_check(src.image.objects[engine.ADD_CHECK].data)
    _, _, code = stpatch.split(method)
    assert code[44:56] == bytes.fromhex('70d7877682c67582c070d987')


@needs_dump
def test_redrawn_sprite_packs_fit_original_slot_budgets():
    """PsxSpriteData>>import: (0x801B8BB8) allocates 10 fixed 4 KB slots; overflowing slots silently drops a pack."""
    import math
    import gfx
    import pcfl
    import ptx

    arc = pcfl.unpack(disc.read('KOJIN11.DAT'))
    over = []
    for name in sorted(gfx.SHEETS):
        orig = ptx.load(name, arc)
        mod = gfx.redraw(name, arc)
        ns = len(orig.sprites)
        ob = sum(len(s.pack()) for s in orig.sprites)
        mb = sum(len(s.pack()) for s in mod.sprites)
        oslots = max(math.ceil(ns / 32), math.ceil(ob / 4096))
        mslots = max(math.ceil(ns / 32), math.ceil(mb / 4096))
        if mslots > oslots:
            over.append((name, ob, mb, oslots, mslots))
    assert not over, over


@needs_dump
def test_playtest_engine_fixes():
    """Regression checks for the Phase 9 playtest engine patches."""
    src = extract.Source()
    objs = list(src.image.objects)
    # 1. restaurant_price replaces ' (\' and ')' with ' (' and ' yen)'
    m_rest = engine.restaurant_price(objs[engine.RESTAURANT_PRICE].data, objs)
    _, lits, _ = stpatch.split(m_rest)
    assert objs[(lits[4] - 0x10000) // 8].data == b' ('
    assert objs[(lits[2] - 0x10000) // 8].data == b' yen)'
    # 2. stats_player_name sets slot 1 to 'Player'
    m_stat = engine.stats_player_name(objs[engine.STATS_SELECTOR].data, objs)
    _, lits, _ = stpatch.split(m_stat)
    assert objs[(lits[-1] - 0x10000) // 8].data == b'Player'
    # 3. allgfx_cursor widens highlight bar to 154px (0x01340046)
    m_agr = engine.allgfx_cursor(objs[engine.OMAKES_AGR].data)
    _, lits, _ = stpatch.split(m_agr)
    assert 0x01340046 in lits and 0x00c80046 not in lits
    # 4. EvV: and ScR: clear their name window before drawing
    for mid, pc, lit, exp in ((engine.OMAKES_EVV, 490, 46, '882770128319'),
                              (engine.OMAKES_SCR, 141, 34, '227018840029')):
        m_omk = engine.omake_clear(objs[mid].data, pc, lit, exp)
        _, _, code = stpatch.split(m_omk)
        assert bytes([0x88, 0x84, 0x00, lit, 0x87]) in code
    # 5. wide_select adds PsxFontWindow wide box path for choices > 16 cells
    m_sel = engine.wide_select(objs[engine.WIDE_SELECT].data)
    hdr, lits, _ = stpatch.split(m_sel)
    assert hdr[1] == 8 and 0x0070000a in lits and stpatch.oop(6424) in lits
    # 6. month_and_day shifts month highlight left to 0@0 (L1) and widens to 64px (L41)
    m_bday = engine.month_and_day(objs[engine.BIRTHDAY].data, objs)
    _, lits, _ = stpatch.split(m_bday)
    assert len(lits) == len(stpatch.split(objs[engine.BIRTHDAY].data)[1])






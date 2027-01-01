"""Compile script/ and gfx/ into the three files of the English disc. build.py calls changes()."""
import json
import unicodedata

import disc
import engine
import extract
import font_vwf
import gfx
import markers
import pages
import pcfl
import plz
import psti
import scenario
import tlform

# IM rows the build words differently from their translation row: a suffix the engine joins to an already full weekday.
EMPTY = ('IM_5409', 'IM_5620', 'IM_5737', 'IM_5741', 'IM_4121')
JOINED = {'IM_3923': ':00',
          'IM_4028': 'Done ',  # 'Done' is drawn over 'First', one cell longer
          # The memory card title: the console shows only Shift-JIS there.
          'IM_3913': '／', 'IM_7662': 'Ｋｏｊｉｎ　Ｋｙｏｕｊｕ　', 'IM_7663': 'Ｓｙｓｔｅｍ　Ｆｉｌｅ'}
# Punctuation the engine joins into dialogue, kept as data rows: the '(' before a price, the dot of a silent pause.
PUNCTUATION = {8216: b'(', 5412: b'.'}
# String>>asInteger turns a weekday symbol into 0..6 by comparing its name with these: {comparison string: symbol}.
WEEKDAYS = {5332: 3182, 5334: 3185, 5335: 3188, 5337: 2839, 5338: 3192, 5340: 3195, 5341: 3198}
# Full-width digits the engine joins into messages: the lesson hours of blockNoName: and the count of 留守電件数.
DIGITS = (*range(5516, 5526), 5528, 5529, *range(8084, 8090))


def load():
    return {path.stem: json.loads(path.read_text('utf8')) for path in sorted(extract.SCRIPT.glob('*.json'))}


def bank(name, original, rows, packed):
    """The bank with English text. Dialogue goes through tlform, then long stretches get extra button waits."""
    tlform.attach_plates(rows)
    texts = {r['id']: r.get('prefix', '') + (r['en'] if r['box'] == 'dialogue' else tlform.compile(r, r['en'])
                                           or r['jp']) for r in rows}
    out, added = [], []
    by_id = {r['id']: r for r in rows}
    for number, (_, block) in enumerate(scenario.split_bank(original)):
        commands, _ = scenario.split_block(block)
        key = f'{name}_{number:04}'
        changed = []
        for n, (selector, header, arg) in enumerate(commands):
            if selector in extract.NAME_COMMANDS:
                arg = packed.encode(texts[f'{key}_c{n}'])
            elif arg is not None:
                arg = packed.encode(packed.read(arg))
            changed.append((selector, header, arg))
        row, text = by_id[key], texts[key]
        if key in engine.KEYBOARD:
            text = engine.KEYBOARD[key]
        elif row['box'] == 'dialogue' and row['en']:
            text, waits = pages.paginate(row, tlform.compile(row, row['en']), len(changed))
            changed += [(19, b'\xfa', None)] * waits  # hitAnyKey
            if waits:
                added.append((key, waits))
        body = packed.encode(text)
        if len(body) >= 0x4000 or len(changed) > 255:
            raise ValueError(f'{key}: block too large')
        out.append(scenario.join_block(changed, body) if block or body else b'')
    return scenario.join_bank(out), added


def image(src, rows):
    for r in rows:
        if r['id'] in JOINED:
            r['en'] = JOINED[r['id']]
        r['en'] = tlform.compile({'box': r['box']}, r['en'])  # [NL] and [CLEAR] to the engine's codes
    replacements = markers.im_changes(src, rows)
    for r in rows:
        if r['id'] in EMPTY:
            replacements[r['ptr']] = b''
    replacements |= PUNCTUATION
    replacements |= {string: replacements[symbol] for string, symbol in WEEKDAYS.items()}
    for i in DIGITS:
        replacements[i] = unicodedata.normalize('NFKC', src.image.objects[i].data.decode('cp932')).encode('ascii')
    patched = engine.methods(src.image.objects)
    if overlap := patched.keys() & replacements.keys():
        raise ValueError(f'two patches for objects {sorted(overlap)}')
    out = src.image.pack(replacements | patched)
    psti.unpack(out)
    return out


def font(data):
    return font_vwf.bitmap_font(data)


def changes():
    src = extract.Source()
    archive = pcfl.unpack(disc.read('KOJIN11.DAT'))
    data = load()
    streams = {name: plz.repack(archive.files[name], edits, aligned=True)
               for name, edits in gfx.changes(archive).items()}
    glyphs = archive.files['A8X16RK.FN']
    streams['A8X16RK.FN'] = plz.repack(glyphs, {0: font(plz.unpack(glyphs)[0])})
    for filename, original in extract.banks(archive.files):
        if filename in src.active:
            made, _ = bank(filename[:-3], original, data[filename[:-3]], src.packed)
            streams[filename] = plz.repack(archive.files[filename], {0: made})
            if plz.unpack(streams[filename]) != [made]:
                raise ValueError(filename)
    im = image(src, data['IM'])
    exe = engine.program(src.exe, engine.vwf_index(src.image.objects))
    for r in data['EXE']:
        start, size = r['ptr'], r['max'] + 1
        text = (r['en'] or r['jp']).encode('cp932')
        if len(text) >= size:
            raise ValueError(f"disc error string too long: {r['id']}")
        exe[start:start + size] = text.ljust(size, b'\0')
    return {'KOJIN10.IM': im, 'KOJIN11.DAT': archive.pack(streams), 'SLPS_013.54': bytes(exe)}

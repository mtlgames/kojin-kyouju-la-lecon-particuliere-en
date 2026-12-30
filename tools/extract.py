"""Dump the text inventory from the original disc. Never overwrite translations.

    python -X utf8 tools/extract.py
    python -X utf8 tools/extract.py --audit   # IM object:slot references, including data
"""
import argparse
import json
import re
import struct
from pathlib import Path

import check_rom
import disc
import pcfl
import plz
import psti
import scenario
import st_refs

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'script'
ERROR_START, ERROR_END = 0x45ecc, 0x45f50
NAME_COMMANDS = {7, 8}
# Order matches the high byte in viewer.lua's TEXT log.
ROUTES = (5509, 5527, 5427, 5453, 5478, 5504, 5556, 5570, 5118)
INLINE = re.compile(r'\{(?:cmd(\d+)|(?:call|var):([0-9A-F]{2}))\}')
QUIZ = re.compile(r'[ABC][^!]+(?:![^!]+){3}')


def row(key, ptr, jp, box, *, limit=None, status='todo', notes=''):
    return dict(id=key, ptr=ptr, jp=jp, en='', max=limit, box=box, status=status, notes=notes)


def exe_rows(exe, raw):
    pos = ERROR_START
    while pos < ERROR_END:
        end = exe.index(0, pos, ERROR_END)
        next_pos = (end + 4) & ~3
        if end == pos or any(exe[end:next_pos]) or next_pos > ERROR_END:
            raise ValueError(f'unexpected error message padding at {pos:#x}')
        text, _ = raw.decode(exe, pos, end - pos)
        yield row(f'EXE_{pos:05X}', pos, text, 'disc', limit=next_pos - pos - 1)
        pos = next_pos


def image_rows(refs, raw):
    for index, role in refs.audit():
        if role in st_refs.DATA:
            continue
        obj = refs.objects[index]
        text, _ = raw.decode(obj.data, length=len(obj.data))
        kind = 'Symbol' if obj.cls == st_refs.SYMBOL else 'String'
        if index in refs.selectors:
            kind += ' (selector)'
        uses = list(refs.uses(index))
        notes = kind + ' ' + ', '.join(uses[:4])
        if len(uses) > 4:
            notes += f' (+{len(uses) - 4})'
        status = 'data' if index in st_refs.FORMAT_DATA else 'todo'
        yield row(f'IM_{index:04}', index, text, role, status=status, notes=notes)


def banks(files):
    for name, packed in files.items():
        if name.endswith('.T_') and packed:
            bank, = plz.unpack(packed)
            yield name, bank


def dispatch(objects):
    """Class slot 13 holds associations of exclusive viewer ID limit -> filename."""
    for route, cls in enumerate(ROUTES):
        first = 1
        table = st_refs.slots(objects[cls])[13]
        for index in st_refs.slots(objects[table]):
            pair = objects[index]
            limit, = struct.unpack_from('<I', pair.data)
            if pair.cls != st_refs.ASSOC or not limit & 1 or limit >> 1 <= first:
                raise ValueError(f'bad script dispatch at object {index}')
            target = st_refs.slots(pair)[1]
            yield objects[target].data.decode('ascii'), (route, first, limit >> 1)
            first = limit >> 1


def classify(name, number, text, commands):
    if name == 'PL_11':
        if 5 <= number <= 52:
            return 'keyboard', 'data'
        if number in (53, 54):
            return 'calendar', 'todo'
    if not INLINE.sub('', text):
        return 'commands' if commands else 'empty', 'data'
    if name == 'PL_13' and not commands:
        return 'roster', 'todo'
    if name == 'PL_19' and 102 <= number <= 176 and not number % 2:
        return 'movie', 'todo'
    if (name == 'PL_14' or (name == 'PL_15' and 5 <= number <= 10)) and not commands:
        return 'results', 'todo'
    if name in ('PL_16', 'PL_17', 'PL_18') and QUIZ.fullmatch(text):
        return 'quiz', 'todo'
    if not commands:
        return 'prompt', 'todo'
    return 'dialogue', 'todo'


def bank_rows(name, bank, selectors, packed):
    for number, (offset, block) in enumerate(scenario.split_bank(bank)):
        commands, body = scenario.split_block(block)
        key = f'{name}_{number:04}'
        ptr = offset + 1
        labels = []
        for n, (sel, header, arg) in enumerate(commands):
            ptr += len(header)
            labels.append(selectors[sel])
            if sel in NAME_COMMANDS:
                yield row(f'{key}_c{n}', ptr, packed.read(arg), 'speaker',
                          limit=15, notes=selectors[sel])
            ptr += len(arg or b'')
        jp = packed.read(body)
        for short, long in INLINE.findall(jp):
            if (int(short) if short else int(long, 16)) >= len(commands):
                raise ValueError(f'bad command index in {key}')
        box, status = classify(name, number, jp, commands)
        prefix = {'movie': 5, 'quiz': 1}.get(box, 0)
        entry = row(key, offset, jp[prefix:], box, status=status,
                    limit=280 if box == 'results' else None, notes='|'.join(labels))
        if prefix:
            entry['prefix'] = jp[:prefix]
        yield entry


def rebuild_bank(name, bank, rows, packed, lang='jp'):
    """Apply script rows to the original command skeleton, including name arguments."""
    texts = {r['id']: r.get('prefix', '') + (r[lang] or r['jp']) for r in rows}
    rebuilt = []
    for number, (_, block) in enumerate(scenario.split_bank(bank)):
        commands, _ = scenario.split_block(block)
        key = f'{name}_{number:04}'
        changed = []
        for n, (sel, header, arg) in enumerate(commands):
            if sel in NAME_COMMANDS:
                arg = packed.encode(texts[f'{key}_c{n}'])
            elif arg is not None:
                arg = packed.encode(packed.read(arg))
            changed.append((sel, header, arg))
        body = packed.encode(texts[key])
        if not block and not body:
            rebuilt.append(b'')
        else:
            rebuilt.append(scenario.join_block(changed, body))
    return scenario.join_bank(rebuilt)


class Source:
    def __init__(self):
        self.exe = disc.read('SLPS_013.54')
        self.image = psti.unpack(disc.read('KOJIN10.IM'))
        self.refs = st_refs.References(self.image.objects)
        self.raw, self.packed = scenario.tables(self.image.objects)
        self.selectors = [self.refs.text(i) if i != 1 else 'nil'
                          for i in st_refs.slots(self.image.objects[9717])]
        self.viewer = dict(dispatch(self.image.objects))
        self.active = set(self.viewer)

    def groups(self, files):
        yield 'EXE', list(exe_rows(self.exe, self.raw))
        yield 'IM', list(image_rows(self.refs, self.raw))
        missing = self.active.copy()
        for filename, bank in banks(files):
            if filename in self.active:
                missing.remove(filename)
                _, first, end = self.viewer[filename]
                if struct.unpack_from('>H', bank)[0] != 2 * (end - first + 1):
                    raise ValueError(f'block count disagrees with class dispatch for {filename}')
                name = filename[:-3]
                yield name, list(bank_rows(name, bank, self.selectors, self.packed))
        if missing:
            raise ValueError(f'missing scenario files: {sorted(missing)}')


def dump(groups, folder=SCRIPT):
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in groups:
        path = folder / f'{name}.json'
        if path.exists():
            print(f'keeping {path.name}')
            continue
        with path.open('x', encoding='utf-8', newline='\n') as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print(f'{path.name}: {len(rows)} rows')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit', action='store_true', help='print object reference audit instead')
    args = parser.parse_args()
    check_rom.check()
    source = Source()
    if args.audit:
        for i, role in source.refs.audit():
            print(i, role, repr(source.refs.text(i)), *source.refs.uses(i), sep='\t')
    else:
        archive = pcfl.unpack(disc.read('KOJIN11.DAT'))
        dump(source.groups(archive.files))

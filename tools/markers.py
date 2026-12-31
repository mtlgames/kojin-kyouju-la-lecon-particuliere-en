"""Diagnostic build. Never edit the checked-in translations or the base disc."""
import json
import re
import struct
from pathlib import Path

import disc
import extract
import pcfl
import plz
import psti
import scenario
import st_refs

WORK = Path('work/marker')
CONTROL = re.compile(r'(\{(?:cmd\d+|call:..|var:..|sep)\})')
ALPHABET = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
TORTURE = ''.join(map(chr, range(32, 127))) + '  MWigjy'
FILL = ' The quick brown fox jumps over the lazy dog. 0123456789'


def im_group(src, r):
    i, box = r['ptr'], r['box']
    if i in st_refs.FORMAT_DATA:
        return None
    if i == 5346:
        return 'event'
    if i in (6783, 6789, 6799, 6800):
        return 'missing'
    if box == 'topic':
        return 'wide'
    if box == 'shop':
        return 'choice' if i in (3886, 3899, 3909) else 'item'
    if box == 'date':
        if i in st_refs.slots(src.image.objects[5657]):
            return 'song'
        return 'destination'
    if box == 'name':
        return 'name'
    if box == 'choice':
        return 'column'
    if 2573 <= i <= 2749 or i in (2768, 2796, 2822, 3152, 5024, 5031):
        if r['jp'].endswith('座'):
            return 'zodiac'
        if i in (2605,):
            return 'birth-label'
        if i in (2616, 2620, 2624, 2628):
            return 'blood'
        if '大学' in r['jp']:
            return 'college' if i in (2643,2646,2650,2656,2659,2663,2669,5024) else 'school'
        return 'column'
    if i in (2849, 2869):
        return 'name-label'
    if i in (4072, 4079, 4087, 4013, 4028):
        return 'tab'
    if i in (2905, 3122, 4158):
        return 'registration'
    if i == 4113:
        return 'birth-label'
    if i in (3241, 3258, 3274, 3297, 3313):
        return 'subject'
    if i in (4843, 4853):
        return 'track'
    if i in (3146, 3149, 4029, 4865, 4886, 4045, 5059, 5062, 5083):
        return 'choice'
    if i in (3764, 5352):
        return 'score'
    if i in (5152, 5206):
        return 'info-stat'
    if i in (5064, 5070):
        return 'info-title'
    if i == 5051:
        return 'unknown'
    if i in (4181, 4184, 5033, 4162, 5142):
        return 'outcome'
    if 7722 <= i <= 7728:
        return 'friend'
    if i in (7600, 7601):
        return 'default'
    if i in (5183, 5189):
        return 'slot'
    if i in (7662, 7663):
        return 'card-name'
    if i in (3984, 7657, 7658, 7669, 7670, 7671):
        return 'card'
    if 6922 <= i <= 7103:
        return 'schedule'
    if 7791 <= i <= 7796 or 6191 <= i <= 6239:
        return 'column'
    if i in (3913, 3923, 4121, 5056, 5060):
        return 'unit'
    if 5843 <= i <= 5994 and i != 5952:
        return 'person'
    # 5500..5511: weekdayName:, which only dialogue inserts use.
    if i in (2839, 3182, 3185, 3188, 3192, 3195, 3198, 5500, 5501, 5502, 5505, 5506, 5507, 5510, 5511):
        return 'weekday'
    if i in (3903, 3931, 3950, 3962):
        return 'choice'
    if i in (7758, 7760, 7762, 7797, 7798, 7805, 7868, 8049, 8150, 8153, 8163, 4020):
        return 'question'
    return 'inline'


def group(src, r):
    key, kind = r['id'], r['box']
    if key.startswith('IM_'):
        return im_group(src, r)
    if r['status'] == 'data':
        return None
    if kind == 'calendar':
        return 'month' if key.endswith('53') else 'day'
    if kind == 'dialogue' and key.startswith('PL_19_') and key[-4:] >= '0330':
        return 'event'
    if kind != 'prompt':
        return kind
    if re.fullmatch('O._11_000[0-6]', key):
        return 'bio-short' if key[-1] < '3' else 'bio'
    if key.startswith('PL_12') or key == 'PL_11_0080':
        return 'card'
    if key.startswith('PL_11') and key[-2:] < '79':
        return 'track-label' if key.endswith('78') else 'quiz-label'
    return 'choice'


def code(n):
    if n >= 36**3:
        raise ValueError(n)
    return ''.join(ALPHABET[(n // base) % 36] for base in (1296, 36, 1))


def fill(tag, width):
    if width < 5:
        return tag[-width:]
    return ('[' + tag + ']' + FILL)[:width-1] + ('M' if width > 5 else ']')


def marker(r, kind, tag, widths):
    key = r['id']
    width = widths.get(kind, 0)
    if kind in ('dialogue', 'event'):
        parts = CONTROL.split(r['jp'])
        first = True
        for n in range(0, len(parts), 2):
            if not parts[n]:
                continue
            cells = len(parts[n].encode('cp932'))
            if key == 'PL_11_0000':
                parts[n] = '[' + tag + ']' + TORTURE
            elif key == 'PL_11_0001':
                parts[n] = fill(tag, width) * 3
            elif kind == 'event' or key == 'PL_11_0002':
                parts[n] = fill(tag, width)
            else:
                size = min(width, max(5, cells if first else min(16, cells)))
                parts[n] = fill(tag, size)
            first = False
        return ''.join(p for p in parts if p != '{sep}')
    if kind == 'quiz':
        stress = key == 'PL_16_0001'
        question = fill(tag, widths['quiz-q'] if stress else 22)
        if stress:
            question += '/' + fill(tag, widths['quiz-q'])
        answers = [fill(tag, widths['quiz-a'] if stress else 8) for _ in range(3)]
        return '!'.join([question, *answers])
    if kind == 'results':
        return fill(tag, width) * 5
    if kind in ('month', 'day'):
        return ''.join(fill(tag, width) for _ in range(12 if kind == 'month' else 32))
    if kind == 'card':
        if key.startswith('PL_12_') and int(key[-4:]) in (*range(1,15), *range(43,47), 64, 65):
            width = 28
    if key == 'IM_6799':
        width = 6  # BG: prefix before the 8.3 filename and message
    if kind == 'disc':
        width = min(width, r['max'])
    if kind == 'schedule':
        return ('{clear}' if '{clear}' in r['jp'] else '') + '{nl}'.join(
            [fill(tag, width)] * (1 + r['jp'].count('{nl}')))
    if kind == 'default':
        return 'Miles' if key == 'IM_7600' else 'Ray'
    if key == 'IM_8149':
        return fill(tag, width - 1) + '~'
    return fill(tag, width)


def pointers(indices):
    return b''.join(struct.pack('<I', 0x10000 + 8 * i) for i in indices)


def ascii_font(font):
    """Use the original slash's reflection in the JIS yen slot."""
    if len(font) != 4112 or not font.startswith(b'PTI\x1a'):
        raise ValueError('unexpected A8X16RK font')
    chars = bytearray(font)
    src, dst = (ord('/') + 1) * 16, (ord('\\') + 1) * 16
    chars[dst:dst+16] = bytes(int(f'{row:08b}'[::-1], 2) for row in font[src:src+16])
    return bytes(chars)


def topic_labels(image, labels):
    """Insert a display-only lookup in Screen>>gatherSelectItems: before asString.

    Selection returns the original array index. perform:, ZIC:, ZEN: and ZKL:
    still see exactly the Japanese symbols held in zMap.
    """
    objects = image.objects

    def append(cls, flags, data):
        objects.append(psti.Object(cls, flags, data, bytes(-len(data) % 4)))
        return len(objects) - 1

    # 0x40 marks a pointer object; the game's own arrays also carry 0x08.
    keys = append(11, 0x48, pointers(labels))
    values = append(11, 0x48, pointers(append(10, 0, s) for s in labels.values()))
    method = bytearray(objects[9479].data)
    if method[2] != 7 or method[62:64] != b'\x12\xd4' or method[-5:] != b'\xa3\xd6\x11\xd5\x7c':
        raise ValueError('unexpected gatherSelectItems: method')
    # (keys indexOf: item) > 0 ifTrue: [item := values at: index].
    lookup = bytes.fromhex('27 12 e8 88 75 b3 9d 6a 29 12 c0 6a 90 87')
    method[2] += 3
    for pc in (12, 21):
        method[32 + pc] += len(lookup)
    method[32 + 49] -= len(lookup)
    method[62:62] = lookup
    method[32:32] = pointers([keys, 1097, values])
    return {9479: bytes(method)}


def im_changes(src, rows):
    replacements = {}
    topics = {}
    for r in rows:
        if r['en']:
            dest = topics if r['box'] == 'topic' else replacements
            dest[r['ptr']] = src.raw.encode(r['en'])
    if topics:
        replacements.update(topic_labels(src.image, topics))
    # The packed dictionary must not change under ZEN:/ZKL: arguments
    # containing a dictionary code for a girl's name.
    objects = src.image.objects
    dictionary = st_refs.slots(objects[5373])
    for n, index in enumerate(dictionary):
        if index in replacements:
            dictionary[n] = len(objects)
            objects.append(objects[index])
    replacements[5373] = pointers(dictionary)
    # Method 6366 builds a selector from the subject and suffix at run time.
    symbols = {objects[i].data: i for i in st_refs.slots(objects[9749])}
    suffix = objects[6365].data
    for index in st_refs.slots(objects[6067]):
        if index in replacements:
            replacements[symbols[objects[index].data + suffix]] = replacements[index] + suffix
    # Other labels retain their oops. The VM's symbol search uses byte order.
    for table in (2500, 9749):
        indices = st_refs.slots(objects[table])
        ordered = sorted(indices, key=lambda i: replacements.get(i, objects[i].data))
        replacements[table] = pointers(ordered)
    return replacements


def check_bank(src, original, bank):
    """Verify executable commands, including hidden keys, after resizing."""
    for (_, before), (_, after) in zip(scenario.split_bank(original),
                                       scenario.split_bank(bank), strict=True):
        old, _ = scenario.split_block(before)
        new, body = scenario.split_block(after)
        for a, b in zip(old, new, strict=True):
            if a[0] != b[0] or (a[0] not in extract.NAME_COMMANDS and a != b):
                raise ValueError('marker changed a script command')
        if len(body) >= 0x4000:
            raise ValueError('check packed block against the VM decode buffer')


def build():
    src = extract.Source()
    archive = pcfl.unpack(disc.read('KOJIN11.DAT'))
    widths = {}
    for line in Path('docs/boxes.tsv').read_text('utf8').splitlines()[1:]:
        name, _, width, *_ = line.split('\t')
        widths[name] = int(width)
    WORK.mkdir(exist_ok=True, parents=True)
    data = {}
    manifest = []
    for path in sorted(extract.SCRIPT.glob('*.json')):
        rows = json.loads(path.read_text('utf8'))
        data[path.stem] = rows
        for r in rows:
            kind = group(src, r)
            r['en'] = ''
            if kind:
                tag = code(len(manifest))
                r['en'] = marker(r, kind, tag, widths)
                manifest.append((tag, kind, r))
    font = archive.files['A8X16RK.FN']
    streams = {'A8X16RK.FN': plz.repack(font, {0: ascii_font(plz.unpack(font)[0])})}
    for filename, original in extract.banks(archive.files):
        if filename in src.active:
            bank = extract.rebuild_bank(filename[:-3], original, data[filename[:-3]], src.packed, 'en')
            check_bank(src, original, bank)
            streams[filename] = plz.repack(archive.files[filename], {0: bank})
            if plz.unpack(streams[filename]) != [bank]:
                raise ValueError(filename)
    exe = bytearray(src.exe)
    for r in data['EXE']:
        i, size = r['ptr'], r['max'] + 1
        if len(r['en']) >= size:
            raise ValueError(f"disc error string too long: {r['id']}")
        exe[i:i+size] = r['en'].encode('ascii').ljust(size, b'\0')
    objects = im_changes(src, data['IM'])
    image = src.image.pack(objects)
    psti.unpack(image)
    (WORK / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False), 'utf8')
    print(len(manifest), 'markers,', len(streams) - 1, 'banks, IM', len(image))
    return {'KOJIN10.IM': image, 'KOJIN11.DAT': archive.pack(streams), 'SLPS_013.54': bytes(exe)}

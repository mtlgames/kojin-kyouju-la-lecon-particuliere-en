"""Translator's form of a script row, and the way back to engine tokens.

    view(row)       -> the Japanese with codes reduced to what a translator needs
    compile(row, en) -> English in the engine's tokens, every command kept in order

The view drops the typing pauses (TCWAIT after a comma, KCWAIT after a full stop) and the mid-speech newLine, which only
time or wrap Japanese: compile puts pauses back after English punctuation. What stays:

    [P]        the box waits for a button, clears or runs an event here
    [E]        a face change, sound or timed wait inside the page
    [N]        a line break between two speakers on one page
    [SURNAME]  and the other names in VARS: text the game inserts
    <Haruka>   the name plate of the speech that follows. For reading only, never in the English

Speech is 「...」 in the engine: 「 opens the name plate and 」 closes it, so an English speech needs its pair of double
quotes. compile writes them as { and } placeholders OPEN and CLOSE (half-width corner brackets, redrawn as curly quotes).
"""
import re

INLINE = re.compile(r'\{(?:cmd(\d+)|(call|var):([0-9A-F]{2})|sep)\}')
TAG = re.compile(r'\[[^\]\n]*\]')
BREAKS = ('[P]', '[E]', '[N]')
OPEN, CLOSE = '\uff62', '\uff63'
PAUSES = {'TCWAIT', 'KCWAIT'}
PAGE = {'hitAnyKey', 'hitAnyKeyIfNoXA', 'clearAll', 'WAITXA', 'reset'}

SPEAKERS = {
    '遥': 'Haruka', '菜々子': 'Nanako', 'ちひろ': 'Chihiro', '麗美': 'Remi', '有希': 'Yuki', '沙絵': 'Sae', '沙耶': 'Saya',
    '松田': 'Matsuda', '遥の母': "Haruka's Mom", 'ちひろの母': "Chihiro's Mom", '有希の父': "Yuki's Dad", '仲居': 'Nakai',
    '亘': 'Wataru', '菜々子の祖母': "Nanako's Gran", '看護婦': 'Nurse', '高坂': 'Kosaka', '山本': 'Yamamoto',
    '？？？': '???', '兄貴': 'Aniki', '千葉': 'Chiba', '大貫': 'Onuki', '山代': 'Yamashiro', '店員': 'Clerk',
    '吉村': 'Yoshimura', '皇': 'Sumeragi', '謎の女': 'Mystery Woman', '女': 'Woman', '亜弓': 'Ayumi', '由美子': 'Yumiko',
    'ちひろ＆遥': 'Both Girls', '子供': 'Child', 'ちひろの姉？': 'Her Sister?', '千葉？': 'Chiba?', '沙耶？': 'Saya?',
    '怖そうな男': 'Scary Man', '倒れてる男': 'Fallen Man', '心配してる男': 'Worried Man', 'やろうども': 'The Boys',
    '田沼': 'Tanuma', '山代？': 'Yamashiro?', '穂高': 'Hodaka', '留守電': 'Machine'}
MOVED = {'GA_12_0042'}  # the original has Ayumi call the player by her own name: the name goes to his reply instead
STRAY = {'OH_13_0019': '遥', 'ON_11_0435': '菜々子'}  # a speaker's name typed into the text, left out of the English
UNOPENED = {'OH_16_0136', 'OR_13_0043'}  # the original forgot a 「 before a speech; the English may open it
PLATES = {'亜弓冠': 'Ayumi', '由美子冠': 'Yumiko', '菜々子冠': 'Nanako'}

VARS = {
    'プレイヤーの名字': 'SURNAME', 'プレイヤーの名前': 'FIRSTNAME', '名字': 'SURNAME', '名前': 'FIRSTNAME',
    'ＧＦの呼び方': 'GF', 'ＧＦの名前': 'GF_FIRST', 'ＧＦのフルネーム': 'GF_FULL', 'ＧＦからの呼び名': 'ME_BY_GF',
    '亜弓の呼び方': 'AYUMI', '由美子の呼び方': 'YUMIKO', '亜弓からの呼び名': 'ME_BY_AYUMI', '由美子からの呼び名': 'ME_BY_YUMIKO',
    'デート待ち合わせ時間': 'MEET_TIME', 'デート待ち合わせ場所': 'MEET_PLACE', 'デート曜日': 'DATE_DAY', 'デート先': 'DATE_SPOT',
    'キャンセルする日': 'CANCELLED_THING', '欲しい物の値段': 'PRICE', '選択教科': 'SUBJECT', '予習教科': 'PREP_SUBJECT',
    '教える曜日': 'LESSON_DAY', '悪い教科': 'WEAK_SUBJECT', '家庭教師次回': 'NEXT_LESSON', '選んだもの': 'CHOSEN_ITEM',
    '家庭教師可能曜日群': 'FREE_DAYS', '教える時間': 'LESSON_TIME', '報告者名': 'CALLER', '増加枠曜日': 'EXTRA_DAY',
    '増加枠時間': 'EXTRA_TIME', '教え子人数': 'PUPIL_COUNT', 'プレイヤーのサークル': 'CLUB', '車デート曜日': 'CAR_DAY',
    '選んだ値表示': 'CHOSEN_VALUE_TEXT', '選んだ値': 'CHOSEN_VALUE', 'プレイヤーの誘い先': 'INVITE_SPOT',
    'プレイヤーの大学': 'UNIVERSITY', '語り合い費用': 'TALK_COST', '麻雀費用': 'MAHJONG_COST', '合コン費用': 'MIXER_COST',
    '現在の教え子': 'PUPIL', 'プレイヤーサークルの名前': 'CLUB_NAME', 'プレイヤーの星座': 'STAR_SIGN',
    'デート費用文字列': 'DATE_COST', '教え子名': 'PUPIL_NAME', '後日合コン曜日': 'MIXER_DAY', '車デートの相手': 'CAR_DATE',
    'サークルの名前': 'CLUB_NAME', '留守電件数': 'MESSAGE_COUNT'}


def parse(row):
    """[('text', str) | ('var', n, name) | ('run', [command indices])], in order."""
    notes = row['notes'].split('|')
    items, pos = [], 0

    def command(n):
        if items and items[-1][0] == 'run':
            items[-1][1].append(n)
        else:
            items.append(('run', [n]))

    for m in INLINE.finditer(row['jp']):
        if m.start() > pos:
            items.append(('text', row['jp'][pos:m.start()]))
        pos = m.end()
        if m[1] is not None:
            command(int(m[1]))
        elif m[2] == 'call':
            command(int(m[3], 16))
        elif m[2] == 'var':
            n = int(m[3], 16)
            items.append(('var', n, notes[n]))
    if pos < len(row['jp']):
        items.append(('text', row['jp'][pos:]))
    merged = []
    for item in items:  # {sep} splits plain text
        if merged and item[0] == merged[-1][0] == 'text':
            merged[-1] = ('text', merged[-1][1] + item[1])
        else:
            merged.append(item)
    return merged


def runs(row):
    """The items with each run classified: ('run', indices, tag), tag '' for a hidden one."""
    notes, items = row['notes'].split('|'), parse(row)
    out = []
    for k, item in enumerate(items):
        if item[0] != 'run':
            out.append(item)
            continue
        names = [notes[n] for n in item[1]]
        rest = [x for x in names if x not in PAUSES]
        before = items[k - 1][1] if k and items[k - 1][0] == 'text' else ''
        after = items[k + 1][1] if k + 1 < len(items) and items[k + 1][0] == 'text' else ''
        if k in (0, len(items) - 1):
            tag = 'edge'
        elif not rest:
            tag = ''
        elif set(rest) == {'newLine'}:
            tag = '[N]' if before.rstrip(' 　').endswith('」') or after.lstrip(' 　').startswith('「') else ''
        elif set(rest) & PAGE:
            tag = '[P]'
        else:
            tag = '[E]'
        out.append(('run', item[1], tag))
    return out


def plate(row, indices):
    """English name plate set by a run, or None."""
    notes = row['notes'].split('|')
    for n in reversed(indices):
        if notes[n] in ('girlName:', 'parentName:'):
            return SPEAKERS.get(row['_plates'][n], '?')
        if notes[n] in PLATES:
            return PLATES[notes[n]]
    return None


def attach_plates(rows):
    """Give each block its name-plate arguments, which the extractor keeps in rows of their own (ID_cN)."""
    plates = {}
    for r in rows:
        if r['box'] == 'speaker':
            key, n = r['id'].rsplit('_c', 1)
            plates.setdefault(key, {})[int(n)] = r['jp']
    for r in rows:
        r['_plates'] = plates.get(r['id'], {})


def view(row):
    if row['box'] not in ('dialogue',):
        return row['jp'].replace('{nl}', '[NL]').replace('{clear}', '[CLEAR]')
    out = ''
    for item in runs(row):
        if item[0] == 'text':
            out += item[1].removeprefix(STRAY.get(row['id'], ''))
        elif item[0] == 'var':
            out += f'[{VARS[item[2]]}]'
        else:
            name = plate(row, item[1])
            out += ('' if item[2] == 'edge' else item[2]) + (f'<{name}>' if name else '')
    return out


def problems(row, en):
    """What compile could not map: break order, inserted text, speech quotes."""
    bad = []
    source = re.sub(r'<[^>]*>', '', view(row))
    want = [t for t in TAG.findall(source) if t in BREAKS]
    have = [t for t in TAG.findall(en) if t in BREAKS]
    if want != have:
        return [f'breaks differ: JP {"".join(want)} EN {"".join(have)}']
    split = re.compile('|'.join(map(re.escape, BREAKS)))
    for n, (jp, new) in enumerate(zip(split.split(source), split.split(en), strict=True), 1):
        jp, new = jp.strip(' 　'), new.strip()
        if row['id'] not in MOVED and sorted(TAG.findall(jp)) != sorted(TAG.findall(new)):
            bad.append(f'part {n}: inserted text differs: JP {TAG.findall(jp)} EN {TAG.findall(new)}')
        if jp and not new:
            bad.append(f'part {n} is empty')
        if jp == '」':  # a sound or face change before the speech closes
            if new != '"':
                bad.append(f'part {n} is only the closing double quote')
            continue
        if re.fullmatch('「[^「」]*」[^「」]+', jp):  # speech, then a thought in the same piece
            if not re.fullmatch('"[^"]*"[^"]+', new):
                bad.append(f'part {n}: speech and then a thought: "..." (...)')
            continue
        if row['id'] in UNOPENED and jp.endswith('」') and new.startswith('"'):
            jp = '「' + jp.removeprefix('「')
        if new.startswith('"') != jp.startswith('「'):
            bad.append(f'part {n}: opening double quote ' + ('missing' if jp.startswith('「') else 'not in the JP'))
        if new.endswith('"') != jp.endswith('」'):
            bad.append(f'part {n}: closing double quote ' + ('missing' if jp.endswith('」') else 'not in the JP'))
        if jp.startswith('「') and '"' in new.removeprefix('"').removesuffix('"') and jp.count('「') == 1:
            bad.append(f"part {n}: double quote inside speech, use '...'")
    if '<' in en:
        bad.append('name plate copied into the English')
    return bad


def pauses(text, comma, stop):
    """Typing pauses after punctuation followed by more text, as the Japanese has after 、 and 。"""
    if comma is not None:
        text = re.sub(r'(?<=[a-z\'"],) (?=\S)', f' {comma}', text)
    if stop is not None:
        text = re.sub(r'(?<=[.!?]) (?=[^\s.])', f' {stop}', text)
    return text


def token(n, kind='call'):
    return f'{{cmd{n}}}' if n < 29 else f'{{{kind}:{n:02X}}}'


def compile(row, en):
    """English in engine tokens. Every command except pauses and hidden line breaks stays, in the original order."""
    if row['box'] != 'dialogue':
        return en.replace('[NL]', '{nl}').replace('[CLEAR]', '{clear}')
    if bad := problems(row, en):
        raise ValueError(f"{row['id']}: {bad}")
    notes, items = row['notes'].split('|'), runs(row)
    first = {name: token(notes.index(name)) for name in ('TCWAIT', 'KCWAIT') if name in notes}
    chunks = re.split('(' + '|'.join(map(re.escape, BREAKS)) + ')', en)
    parts = zip(chunks[0::2], ['', *chunks[1::2]], strict=True)
    pending = [[]]  # inserted text per part, in the original order
    for item in items:
        if item[0] == 'run' and item[2] in BREAKS:
            pending.append([])
        elif item[0] == 'var':
            pending[-1].append(item)
    if row['id'] in MOVED:
        pending = [sum(pending, [])] * len(pending)
    pending = iter(pending)
    speaking = False
    # Per break, whether its run starts a new line, and whether the NEXT break is a non-clearing WAITXA run.
    break_runs = [item[1] for item in items if item[0] == 'run' and item[2] in BREAKS]
    lines = iter([False, *(any(notes[n] == 'newLine' for n in run) for run in break_runs)])
    waitxa_next = iter([*(any(notes[n] == 'WAITXA' for n in run)
                          and not any(notes[n] in (PAGE - {'WAITXA'}) for n in run) for run in break_runs), False])

    def part():
        nonlocal speaking
        (raw, before), queue = next(parts), list(next(pending))
        # A face change or sound inside the page: keep the space between the sentences around it, unless the run
        # starts a new line. Before a non-clearing WAITXA (which calls reset -> Loc:=1), keep a trailing space so it
        # draws before WAITXA rather than being dropped at Loc=1 afterwards.
        newline, keep_trail = next(lines), next(waitxa_next)
        text = raw.strip()
        lead = ' ' if before == '[E]' and raw[:1].isspace() and not newline else ''
        trail = ' ' if keep_trail and raw[-1:].isspace() else ''
        # Only a speech has engine quotes. Double quotes inside narration stay plain ASCII.
        if speaking or text.startswith('"'):
            pieces = text.split('"')
            text = pieces[0]
            for piece in pieces[1:]:
                speaking = not speaking
                text += (OPEN if speaking else CLOSE) + piece
        text = pauses(text, first.get('TCWAIT'), first.get('KCWAIT'))

        def insert(m):
            k = next(k for k, item in enumerate(queue) if f'[{VARS[item[2]]}]' == m[0])
            return f'{{var:{queue.pop(k)[1]:02X}}}'
        return lead + TAG.sub(insert, text) + trail

    out, opened = '', False
    for item in items:
        if item[0] == 'run' and item[2]:
            if item[2] != 'edge':
                opened = False
            out += ''.join(token(n) for n in item[1])
        elif not opened and item[0] != 'run':
            out, opened = out + part(), True
    return out

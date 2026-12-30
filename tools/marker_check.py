"""Phase 5. Rebuild, cold boot each width probe, verify ink, run boxes.py."""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import disc
import extract
import markers
import pcfl
import plz
import skill

sys.path.append(skill.SCRIPTS)
import sheet

QA = Path('work/qa/marker')
BOXES = Path('docs/boxes.tsv')
PY = [sys.executable, '-X', 'utf8']
ROUTES = {
    'registration': ('blood', '1600 -;5 circle;400 -'),
    'speaker': ('omake_score', '1600 -;5 circle;600 -'),
    'info': ('bio', '1600 -;5 circle;120 -'),
    'event': ('omake_event', '1600 -;5 circle;350 -'),
    'score': ('score', '1600 -;5 circle;350 -'),
    'track': ('college', '1600 -;5 circle;500 -;5 circle;500 -;5 circle;500 -;5 circle;500 -'),
}
FRAMES = {'results': 1900, 'epilogue_results': 2000, 'disc': 1400}

# Top left of a measured run, not the text window's outer frame.
ORIGIN = {
    'speaker': (16,140), 'choice': (32,168), 'wide': (32,168),
    'item': (32,168), 'song': (32,168), 'name': (32,168), 'zodiac': (240,168),
    'birth-label': (20,68), 'blood': (32,168), 'college': (32,168),
    'school': (32,168), 'name-label': (88,20), 'tab': (24,40),
    'subject': (32,168), 'score': (238,58), 'info-stat': (278,188),
    'info-title': (232,60), 'unknown': (342,104), 'outcome': (346,120),
    'friend': (94,120), 'default': (176,16), 'card-name': (32,184),
    'card': (32,136), 'schedule': (32,184), 'unit': (418,40),
    'person': (32,168), 'weekday': (160,168), 'question': (32,136),
    'inline': (336,168), 'month': (92,68), 'day': (92,108),
    'bio-short': (230,50), 'bio': (230,104), 'quiz-label': (160,72),
    'quiz-q': (32,136), 'quiz-a': (32,168), 'disc': (112,112),
    'results': (4,80), 'roster': (48,168), 'movie': (32,168),
    'column': (32,168), 'track': (96,72), 'track-label': (48,72),
    'destination': (246,98), 'slot': (32,168), 'event': (48,168),
    'registration': (80,32),
    'missing': (144,168),
}


def tour(name):
    out = QA / name
    cmd = PY + ['tools/skill.py', 'emu.py', 'build/kojin_marker.cue', '--out', str(out), '--smoke']
    if name == 'boot':
        cmd += ['--route', 'tools/routes/boot.txt']
    elif name == 'glyph':
        cmd += ['--script', 'tools/debug/viewer.lua', '--var', "VIEW_CLS='Player'",
                '--var', 'VIEW_FROM=1', '--var', 'VIEW_TO=3', '--mash', '30',
                '--mash-key', 'circle', '--frames', '3500']
    else:
        scene, route = ROUTES.get(name, (name, None))
        if name == 'disc':
            scene = 'schedule'
            cmd += ['--debugger', '--script', 'tools/debug/disc_message.lua']
        cmd += ['--script', 'tools/debug/warp.lua', '--var', f"SCENE='{scene}'"]
        cmd += ['--route-str', route] if route else ['--frames', str(FRAMES.get(name, 1600))]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf8')
    if result.returncode:
        raise RuntimeError(f'{name}: {result.stdout[-1200:]}')
    log = (out / 'log.txt').read_text('utf8')
    expected = {'glyph': 'VIEW_DONE Player 1..3', 'disc': 'CD message drawn', 'boot': 'final frame'}
    if expected.get(name, 'WARP ' + ROUTES.get(name, (name,))[0] + ' ') not in log:
        raise ValueError(f'{name}: missing scene trace')


def grid(text, stride):
    data = text.encode('cp932')
    if len(data) % stride:
        raise ValueError(f'partial cell in {text!r}')
    return [data[n:n+stride].decode('cp932') for n in range(0, len(data), stride)]


def dialogue(row, text):
    """Expand marker variables at their field budgets. Simulate native hard breaks.

    This is for stress markers only. Do not hard-wrap English translations here:
    the translation fit check must see the stored word breaks.
    """
    names = row['notes'].split('|')
    variables = {'プレイヤーの名前': 6, 'プレイヤーの名字': 6, 'デート先': 23,
                 'プレイヤーの大学': 18, 'プレイヤーの星座': 12, '選択教科': 8,
                 '教える曜日': 10, 'ＧＦのフルネーム': 16}
    def expand(match):
        command = names[int(match[1]) if match[1] else int(match[2], 16)]
        if match[0].startswith('{var:'):
            return 'W' * variables.get(command, 54)
        if command in ('newLine', 'clearAll', 'hitAnyKey', 'WAITXA'):
            return '\n'
        return ''
    plain = extract.INLINE.sub(expand, text.replace('{sep}', ''))
    return '\n'.join(line[n:n+54] for line in plain.splitlines() for n in range(0,len(line),54))


def drawn(row, kind, lang):
    text = row[lang]
    if kind == 'quiz':
        q, *answers = text.replace('~', ' ').split('!')
        if len(answers) != 3:
            raise ValueError(row['id'])
        yield 'quiz-q', q.replace('/', '\n')
        for answer in answers:
            yield 'quiz-a', answer
        return
    if kind in ('results', 'month', 'day'):
        for line in grid(text.replace('{sep}', ''), {'results': 56, 'month': 8, 'day': 6}[kind]):
            yield kind, line
        return
    if kind == 'dialogue' and lang == 'en':
        text = dialogue(row, text)
    else:
        text = markers.CONTROL.sub('', text)
    if kind == 'card':
        text = text.replace('/', '\n')
    yield kind, text.replace('{clear}', '').replace('{nl}', '\n')


def export(manifest):
    text = markers.WORK / 'text.tsv'
    seen = set()
    with text.open('w', encoding='utf8') as out:
        print('id\tgroup\tjp\ten', file=out)
        for tag, kind, row in manifest:
            key = row['id']
            if key in seen or (tag not in row['en'] and kind not in ('default','unit')):
                raise ValueError(f'duplicate ID or missing marker: {key}')
            seen.add(key)
            for n, (jp, en) in enumerate(zip(drawn(row, kind, 'jp'), drawn(row, kind, 'en'), strict=True)):
                if jp[0] != en[0]:
                    raise ValueError(key)
                fields = [key + (f'#{n+1}' if n else ''), jp[0], jp[1], en[1]]
                print('\t'.join(s.replace('\n', r'\n') for s in fields), file=out)
    expected = {r['id'] for path in extract.SCRIPT.glob('*.json')
                for r in json.loads(path.read_text('utf8')) if r['status'] != 'data'}
    if expected != seen:
        raise ValueError(f'marker scope differs from script: {sorted(expected ^ seen)[:10]}')
    return text


def verify_glyphs(manifest):
    font = pcfl.unpack(disc.read('KOJIN11.DAT')).files['A8X16RK.FN']
    glyphs = markers.ascii_font(plz.unpack(font)[0])[16:]
    verify_windows(manifest, glyphs)
    checked = set()
    for tag, kind, row in manifest:
        if row['id'] not in ('PL_11_0000', 'PL_11_0001', 'PL_11_0002'):
            continue
        page = int(row['id'][-1]) + 1
        checked.add(page)
        text = markers.CONTROL.sub('', row['en'])
        if page == 1 and markers.TORTURE not in text:
            raise ValueError('missing printable ASCII stress page')
        if page == 2 and len(text) != 162:
            raise ValueError('three-row stress marker must end at column 54')
        _, _, c, rows = sheet.read_png(QA / 'glyph' / f'PL_{page:04}_p02.png')
        for n, char in enumerate(text):
            x, y = 32 + n % 54 * 8, 168 + n // 54 * 16
            for dy in range(16):
                actual = sum(128 >> dx for dx in range(8)
                             if rows[y+dy][(x+dx)*c:(x+dx)*c+3] == b'\xff\xff\xff')
                if actual != glyphs[ord(char) * 16 + dy]:
                    raise ValueError(f'{tag} glyph mismatch at {x},{y+dy}: {char!r}')
    if checked != {1, 2, 3}:
        raise ValueError('missing glyph proof')


def verify_windows(manifest, glyphs):
    """Read the marker from each window using the native bitmap masks."""
    samples = {}
    for _, kind, row in manifest:
        for group, string in drawn(row, kind, 'en'):
            if group != 'dialogue':
                samples.setdefault(group, set()).add(string.splitlines()[0] if string else '')
    if samples.keys() != ORIGIN.keys():
        raise ValueError(samples.keys() ^ ORIGIN.keys())
    letters = {glyphs[i*16:i*16+16]: chr(i) for i in range(32,127)}
    for line in BOXES.read_text('utf8').splitlines()[1:]:
        group, _, limit, path, _ = line.split('\t')
        if group == 'dialogue':
            continue
        x,y = ORIGIN[group]
        step = 9 if group in ('outcome','friend','results','score','unit') else 8
        _, _, c, rows = sheet.read_png(path)
        def pixel(a,b):
            return rows[b][a*c:a*c+3]
        color = pixel(x+3,y)
        if group in ('default','unit'):
            color = pixel(x+1,y+1)
        def read(a,b,n):
            def char(left):
                mask = bytes(sum(128 >> i for i in range(8) if pixel(left+i,b+j) == color)
                             for j in range(16))
                return letters.get(mask,'?')
            return ''.join(char(a+i*step) for i in range(n))
        n = int(limit)
        if group == 'default':
            n = 5
        seen = read(x,y,16) + read(32,y+16,n-16) if group == 'inline' else read(x,y,n)
        if not any(seen == s[:n] for s in samples[group]):
            raise ValueError(f'{group}: expected a full marker at {x},{y}, got {seen!r}')


def main():
    subprocess.run(PY + ['build.py', '--markers'], check=True)
    manifest = json.loads((markers.WORK / 'manifest.json').read_text('utf8'))
    text = export(manifest)
    shots = {Path(line.split('\t')[3]) for line in BOXES.read_text('utf8').splitlines()[1:]}
    jobs = sorted({path.parent.name for path in shots} | {'boot'})
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(tour, jobs))
    verify_glyphs(manifest)
    print(f'{len(jobs)} cold boots, {len(ORIGIN)+1} windows, ASCII and three dialogue rows verified', flush=True)
    subprocess.run(PY + ['tools/skill.py', 'boxes.py', str(text), str(BOXES)], check=True)


if __name__ == '__main__':
    main()

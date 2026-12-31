"""English lettering for the sprite packs. Everything is redrawn at build time from the player's own disc.

    python -X utf8 tools/gfx.py [NAME ...] [--compare]   repack in memory; --compare writes work/gfx/en/NAME.png
                                                         (Japanese sheet above, English below, read back from the pack)

changes(archive) gives pcfl's rebuild {file: {stream: bytes}}. The words come from gfx/*.tsv, fonts from fonts/.
"""
import sys
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import disc
import pcfl
import plz
import ptx

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / 'gfx'
FONTS = {'sans': ('Arimo.ttf', [700]), 'serif': ('PTSerif-Bold.ttf', None), 'narrow': ('PTSansNarrow-Bold.ttf', None),
         'fredoka': ('Fredoka.ttf', [650, 100]), 'bangers': ('Bangers-Regular.ttf', None),
         'anton': ('Anton-Regular.ttf', None), 'kaushan': ('KaushanScript-Regular.ttf', None)}
CLEAR = (0, 0, 0, 0)
WHITE = (255, 255, 255, 255)


def table(name):
    head, *lines = (GFX / f'{name}.tsv').read_text('utf8').splitlines()
    return [dict(zip(head.split('\t'), line.split('\t'), strict=True)) for line in lines if line]


@cache
def font(name, size):
    path, axes = FONTS[name]
    face = ImageFont.truetype(ROOT / 'fonts' / path, size)
    if axes:
        face.set_variation_by_axes(axes)
    return face


def rgb(text):
    return (*bytes.fromhex(text), 255)


def lettering(text, name, size, fill, outline=None, shadow=None, smooth=False, slant=0, width=None):
    """The words alone, trimmed to their ink. width squeezes a line that is longer."""
    face = font(name, size)
    pad = 4
    w, h = int(face.getlength(text)) + 4 * pad + size, 2 * size + 2 * pad
    mask = Image.new('L', (w, h))
    draw = ImageDraw.Draw(mask)
    draw.fontmode = 'L' if smooth else '1'
    draw.text((2 * pad, pad), text, 255, face)
    if slant:
        mask = mask.transform((w + slant * 6, h), Image.Transform.AFFINE, (1, slant / 10, -slant * h / 20, 0, 1, 0),
                              Image.Resampling.BICUBIC)
    left, top, right, bottom = mask.getbbox()
    mask = mask.crop((left, 0, right, h))
    if width and mask.width > width:
        mask = mask.resize((width, h), Image.Resampling.LANCZOS)
        if not smooth:
            mask = mask.point(lambda v: 255 * (v >= 112))
    grown = Image.new('L', (mask.width + 4, h + 4))
    grown.paste(mask, (2, 2))
    out = Image.new('RGBA', grown.size)
    if shadow:
        color, dx, dy = shadow
        under = Image.new('L', grown.size)
        under.paste(mask, (2 + dx, 2 + dy))
        out.paste(color, (0, 0), under)
    if outline:
        ring = Image.new('L', grown.size)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            from PIL import ImageChops
            ring = ImageChops.lighter(ring, ImageChops.offset(grown, dx, dy))
        out.paste(outline, (0, 0), ring)
    layer = Image.new('RGBA', grown.size, fill)
    layer.putalpha(grown)
    return Image.alpha_composite(out, layer)


def place(image, words, x, y):
    """Composite at the given top left, over transparency too."""
    layer = Image.new('RGBA', image.size)
    layer.paste(words, (x, y))
    return Image.alpha_composite(image, layer)


def centred(image, words, cx, baseline_top):
    return place(image, words, round(cx - words.width / 2), baseline_top)


def trimmed(words):
    return words.crop(words.getbbox())


@cache
def cells():
    """The game's own 8x16 letters as masks."""
    data = plz.unpack(pcfl.unpack(disc.read('KOJIN11.DAT')).files['A8X16RK.FN'])[0][16:]
    return {chr(c): Image.frombytes('1', (8, 16), data[(c) * 16:(c) * 16 + 16]) for c in range(32, 127)}


def grid_text(image, text, x, y, fill=WHITE, shadow=(32, 41, 41, 255)):
    """Fixed 8-pixel letters: on a plate every repeated letter shares its texture."""
    for n, char in enumerate(text):
        if char != ' ':
            if shadow:
                image.paste(shadow, (x + 8 * n + 1, y + 1), cells()[char])
    for n, char in enumerate(text):
        if char != ' ':
            image.paste(fill, (x + 8 * n, y), cells()[char])


# ---- one function per kind of sheet ----

def options(pack):
    """SHOP1: options and extras, lit and dimmed."""
    words = {r['jp']: r['en'] for r in table('menus')}
    names = ['サウンド', '音声', 'BGM', 'アジャスト', 'おまけ', None, None, 'ステレオ', 'モノラル', None, None, 'イベントビジュアル',
             'サウンドルーム', '合格発表', 'カラオケボックス', 'オールグラフィック', None, None]
    images = {}
    for base, fill, outline in ((0, (172, 0, 41, 255), (246, 230, 238, 255)), (18, (123, 0, 32, 255), (172, 156, 164, 255))):
        for n, name in enumerate(names):
            if name:
                *_, w, h = pack.sprites[base + n].box
                old = pack.render(base + n).getbbox()
                text = trimmed(lettering(words[name], 'fredoka', 19, fill, outline, width=w - 6))
                top = round((old[1] + old[3] - text.height) / 2)
                y = max(0, min(h - text.height, top))
                canvas = Image.new('RGBA', (w, h))
                # Options labels (0..8) are left-aligned at x=3 like the original; Omake labels (11..15) are centred.
                images[base + n] = place(canvas, text, 3, y) if n < 9 else centred(canvas, text, w / 2, y)
    pack.replace(images)


def title(pack):
    """SHOP9: title menu. The plain and the highlighted copy of each entry."""
    words = {r['jp']: r['en'] for r in table('menus')}
    images, plates = {}, {}
    for n, name in enumerate(('つづきから', 'はじめから', 'オプション')):
        text = trimmed(lettering(words[name], 'serif', 14, (24, 65, 172, 255), (230, 230, 246, 255), slant=2))
        images[4 + n] = centred(Image.new('RGBA', (96, 16)), text, 48, (16 - text.height) // 2)
        plate = Image.new('RGBA', (96, 16), (131, 156, 139, 255))
        text = trimmed(lettering(words[name], 'serif', 14, (255, 255, 164, 255), slant=2))
        plates[7 + n] = centred(plate, text, 48, (16 - text.height) // 2)
    pack.replace(images)
    pack.patch(plates)


def items(pack, name):
    """SHOP5 and SHOP6: gift bars. Icon left, price right, compact bar strips so each pack stays <= 2 slots."""
    images = {}
    for r in table('items'):
        if r['file'] == name:
            n = int(r['sprite'])
            image = pack.render(n)
            right = 244 if n != 23 or name == 'SHOP5' else 232
            ImageDraw.Draw(image).rectangle((36, 2, right, 21), fill=(65, 82, 82, 255))
            text = lettering(r['en'], 'sans', 12, WHITE, shadow=((32, 41, 41, 255), 1, 1), width=190)
            # Fixed baseline across all bars: sans 12 ink spans y=8..21, so y=-3 puts all ink+shadow in y=5..18.
            image = place(image, text, 40, -3)
            images[n] = image
    pack.patch_bars(images, 40, 232, 5, 19)


def songs(pack):
    """SHOP7: karaoke pages: genre and three songs."""
    images, paper = {}, (238, 238, 238, 255)
    for r in table('songs'):
        image = pack.render(int(r['sprite']))
        draw = ImageDraw.Draw(image)
        draw.rectangle((144, 4, 238, 26), fill=paper)
        draw.rectangle((30, 30, 180, 48), fill=paper)
        draw.rectangle((8, 53, 230, 107), fill=paper)
        head = trimmed(lettering('Song List', 'bangers', 21, (230, 160, 60, 255), (123, 49, 24, 255), smooth=True))
        image = place(image, head, 190 - head.width // 2, 15 - head.height // 2)
        genre = lettering(r['genre'], 'sans', 14, (8, 8, 8, 255), slant=2)
        image = place(image, genre, 32, 28)
        for k in (1, 2, 3):
            text = lettering(r[f'song{k}'], 'sans', 14, (8, 8, 8, 255), width=174)
            image = centred(image, text, 120, 35 + 17 * k)
        images[int(r['sprite'])] = image
    pack.patch(images)


def status(pack, number):
    """STAT1..6: name plate, two university plates, subject and score labels."""
    images = {}
    for r in table('plates'):
        if r['file'] == f'STAT{number}':
            n = int(r['sprite'])
            image = pack.render(n)
            paper, fill, shade = ((189, 172, 172, 255), (0, 0, 8, 255), (255, 255, 255, 255)) if n == 23 else \
                ((148, 131, 131, 255), WHITE, (32, 32, 32, 255))
            ImageDraw.Draw(image).rectangle((6, 2, image.width - 7, 19), fill=paper)
            face, size = ('sans', 15) if n == 23 else ('narrow', 13)
            text = trimmed(lettering(r['en'], face, size, fill, shadow=(shade, 1, 1), width=image.width - 14))
            images[n] = centred(image, text, image.width / 2, 11 - text.height // 2)
    images[58] = status_labels(pack.render(58))
    pack.patch(images)


def status_labels(image):
    white, dark = WHITE, (0, 0, 8, 255)
    labels = {r['jp']: r['en'] for r in table('labels')}
    draw = ImageDraw.Draw(image)
    for area in ((224, 44, 265, 107), (228, 110, 286, 133), (228, 135, 280, 153), (338, 135, 436, 153)):
        draw.rectangle(area, fill=CLEAR)
    # The portrait ends at x 219, so the subject column has 43 pixels.
    for k, name in enumerate(('国語*', '数学*', '英語*', '理科*', '社会*')):
        text = trimmed(lettering(labels[name], 'narrow', 12, white, dark, width=40))
        image = place(image, text, 265 - text.width, 44 + 12 * k)
    for name, right, middle in (('志望校', 286, 121), ('学力', 279, 144), ('合格ライン', 433, 144)):
        words = labels[name] + ('' if name == '志望校' else ':')
        text = trimmed(lettering(words, 'narrow', 15, white, dark))
        image = place(image, text, right - text.width, middle - text.height // 2)
    return image


def banners(pack):
    """ALT4..14: cinema marquees. The sprite number is the film's number."""
    films = {int(r['sprite']): r for r in table('films')}
    images = {}
    for n, sprite in enumerate(pack.sprites):
        if n in films and sprite.quads:
            r = films[n]
            image = pack.render(n)
            ImageDraw.Draw(image).rectangle((5, 2, 321, 36), fill=(222, 222, 213, 255))
            text = trimmed(lettering(r['en'], r['font'], int(r['size']), rgb(r['fill']),
                                     rgb(r['outline']) if r['outline'] else None, smooth=True,
                                     slant=int(r['slant']), width=300))
            images[n] = centred(image, text, 164, 20 - text.height // 2)
    pack.patch(images)


def credits(pack, page):
    image = Image.new('RGBA', (512, 1024))
    columns = {'one': (257,), 'head': (257,), 'small': (257,), 'two': (170, 344), 'wide': (146, 372),
               'three': (92, 257, 422), 'cast': (165, 345)}
    for r in table('credits'):
        if int(r['page']) != page:
            continue
        style, words = r['style'], [r['text'], *r['second'].split('|')]
        size = {'small': 10, 'head': 17}.get(style, 14)
        face = 'narrow' if style == 'small' else 'serif'

        def draw(text):
            return letters(text, face, size)
        y = int(r['y']) - (7 if style == 'small' else 10)
        if style == 'pair':
            a, b = draw(words[0]), draw(words[1])
            image = place(place(image, a, 255 - a.width, y), b, 263, y)
            continue
        for word, x in zip(words, columns[style]):
            if word:
                image = centred(image, draw(word), x, y)
    pack.replace({0: image})


def letters(text, face, size):
    """A line whose letters sit on whole pixels; each glyph's 1px right shadow touches the next letter so whole words
    pack as single quads (staying inside each credits page's 4 KB sprite-data slot)."""
    glyphs, x = [], 0
    for char in text:
        if char == ' ':
            x += size // 3 + 2
            continue
        glyph = glyph_of(char, face, size)
        glyphs.append((x, glyph))
        x += glyph.width
    out = Image.new('RGBA', (max(1, x), glyphs[0][1].height))
    for gx, glyph in glyphs:
        out = place(out, glyph, gx, 0)
    return out


@cache
def glyph_of(char, face, size):
    image = Image.new('RGBA', (3 * size, 2 * size))
    draw = ImageDraw.Draw(image)
    draw.fontmode = '1'
    f = font(face, size)
    # PTSerif-Bold 1-bit hinting lifts lowercase 'r' 1px above the x-height baseline at 14px and 17px.
    dy = 1 if face == 'serif' and char == 'r' else 0
    draw.text((size + 1, 3 + dy), char, (16, 16, 16, 255), f)
    draw.text((size, 2 + dy), char, WHITE, f)
    left, _, right, _ = image.getbbox()
    return image.crop((left, 0, right, image.height))


def common(pack):
    """COMMON: date suffixes, schedule tiles, subject buttons, parameter panel, Valentine cards."""
    words = {r['jp']: r['en'] for r in table('labels')}
    images = {}
    # 12月25日 becomes 12/25: a slash in the month's place, nothing after the day
    image = pack.render(2)
    ink = max(c for c in (image.getpixel((x, y)) for x in range(12) for y in range(7)) if c[3])
    image = Image.new('RGBA', image.size)
    ImageDraw.Draw(image).line((3, 6, 7, 0), fill=ink, width=2)
    images[2] = image
    tiles = {102: ('サークル', (156, 246, 189, 255), (0, 82, 123, 255)), 103: ('学祭', (222, 238, 255, 255), (148, 65, 0, 255)),
             104: ('試験', (32, 32, 24, 255), (255, 255, 65, 255)), 106: ('新歓飲', (16, 98, 49, 255), (255, 172, 238, 255))}
    for n, (name, paper, fill) in tiles.items():
        image = pack.render(n)
        ImageDraw.Draw(image).rectangle((2, 2, 45, 13), fill=paper)
        text = trimmed(lettering(words[name], 'narrow', 13, fill, width=42))
        images[n] = centred(image, text, 24, 8 - text.height // 2)
    image = pack.render(139)
    ImageDraw.Draw(image).rectangle((8, 1, 39, 30), fill=WHITE)
    text = trimmed(lettering(words['決定'], 'anton', 20, (123, 0, 0, 255), width=30))
    images[139] = centred(image, text, 24, 16 - text.height // 2)
    for n, name in enumerate(('国語', '数学', '英語', '理科', '社会'), 162):
        image = pack.render(n)
        ImageDraw.Draw(image).rectangle((8, 3, 79, 19), fill=(65, 82, 82, 255))
        # The game draws a mood face over the left 28 pixels.
        sz = 12 if len(words[name]) > 10 else 14
        text = trimmed(lettering(words[name], 'narrow', sz, WHITE, shadow=((32, 41, 41, 255), 1, 1), width=54))
        images[n] = centred(image, text, 56, 11 - text.height // 2)
    for n, name in ((175, '義理チョコ'), (176, 'チョコ'), (177, 'プレゼント')):
        image = pack.render(n)
        ImageDraw.Draw(image).rectangle((3, 42, 76, 59), fill=(65, 82, 82, 255))
        text = trimmed(lettering(words[name], 'narrow', 13, WHITE, shadow=((32, 41, 41, 255), 1, 1), width=72))
        images[n] = centred(image, text, 40, 51 - text.height // 2)
    image = pack.render(168)
    draw = ImageDraw.Draw(image)
    for k, name in enumerate(('体力', '国語', '数学', '英語', '理科', '社会')):
        y = 5 if not k else 10 + 12 * k
        draw.rectangle((5, y, 42, y + 12), fill=(0, 74, 65, 255))
        text = trimmed(lettering(words[f'{name}*'], 'narrow', 11, WHITE, width=37))
        image = place(image, text, 5, y + 7 - text.height // 2)
        draw = ImageDraw.Draw(image)
    images[168] = image
    pack.patch(images)


SHEETS = {'SHOP1': options, 'SHOP9': title, 'SHOP5': lambda p: items(p, 'SHOP5'), 'SHOP6': lambda p: items(p, 'SHOP6'),
          'SHOP7': songs, 'COMMON': common,
          **{f'STAT{n}': (lambda p, n=n: status(p, n)) for n in range(1, 7)},
          **{f'ALT{n}': banners for n in range(4, 15)},
          **{f'PAGE{n}': (lambda p, n=n: credits(p, n)) for n in range(1, 9)}}


def redraw(name, archive):
    pack = ptx.load(name, archive)
    SHEETS[name](pack)
    return pack


def changes(archive):
    return {f'{name}.SP': redraw(name, archive).changes() for name in SHEETS}


def compare(name, archive):
    """Japanese and English sheets, the English decoded again from the repacked bytes."""
    before, pack = ptx.load(name, archive), redraw(name, archive)
    after = ptx.Pack(plz.repack(before.blob, pack.changes(), aligned=True))
    changed = [n for n in range(len(before.sprites)) if before.render(n).tobytes() != after.render(n).tobytes()]
    pairs = [(n, side.render(n)) for n in changed for side in (before, after)]
    out = ROOT / 'work/gfx/en' / f'{name}.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    ptx.sheet(pairs).save(out)
    return f'{name}: {len(changed)} sprites changed'


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--compare']
    source = pcfl.unpack(disc.read('KOJIN11.DAT'))
    failed = 0
    for sheet_name in args or SHEETS:
        try:
            print(compare(sheet_name, source) if '--compare' in sys.argv else
                  f'{sheet_name}: {sorted(redraw(sheet_name, source).changes())}')
        except (ValueError, KeyError, FileNotFoundError) as error:
            failed += 1
            print(f'{sheet_name}: FAILED {error!r}')
    sys.exit(bool(failed))

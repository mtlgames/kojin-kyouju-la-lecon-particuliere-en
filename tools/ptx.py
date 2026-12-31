"""Sprite packs (.SP): decode, render, and replace whole sprites inside the original texture memory.

    python -X utf8 tools/ptx.py render SHOP1 [OUT.png] [--ids]   contact sheet of every sprite
    python -X utf8 tools/ptx.py export SHOP1 DIR                 one PNG per sprite (NN.png), at its own box

A pack is a Ptx sprite table, a CLUT image and one or more 8bpp texture images. A sprite is a 16-byte header (box at +8) and
groups of quads sharing a texture page and a CLUT. Quads are normally 8x8 multiples, deduplicated over the whole file.

    group   uint16 count (bit 15: last group), uint8 page, uint8 clut
            texture bytes start at VRAM byte x = 256 * (page // 4 + 1); page % 4 is the blend mode
            palette row = clut row 2 * (clut - header[6])
    quad    int16 x*2+extended, int16 y*2+semitransparent, uint8 u, v, width-1, height-1
    extended quads carry 4 more bytes: uint32 n draws the tile n more times to the left; or, when the last byte is 1,
    a flat fill: uint16 width and height in place of u, v, w, h, then R, G, B, 1
"""
import struct
import sys
from pathlib import Path

from PIL import Image

import disc
import pcfl
import plz

VRAM_W = 2048


class Quad:
    __slots__ = ('page', 'clut', 'x', 'y', 'semi', 'u', 'v', 'w', 'h', 'repeat', 'fill')

    def __init__(self, page, clut, x, y, semi, u, v, w, h, repeat=0, fill=None):
        self.page, self.clut, self.x, self.y, self.semi = page, clut, x, y, semi
        self.u, self.v, self.w, self.h, self.repeat, self.fill = u, v, w, h, repeat, fill

    def pack(self):
        extended = bool(self.repeat or self.fill)
        head = struct.pack('<hh', self.x * 2 + extended, self.y * 2 + self.semi)
        if self.fill:
            return head + struct.pack('<HH', self.w, self.h) + self.fill
        head += struct.pack('<4B', self.u, self.v, self.w - 1, self.h - 1)
        return head + (struct.pack('<I', self.repeat) if self.repeat else b'')


class Sprite:
    def __init__(self, blob):
        self.header = blob[:16]
        self.box = struct.unpack_from('<4h', blob, 8)
        self.quads, self.groups = [], []
        pos = 16
        while True:
            count, page, clut = struct.unpack_from('<HBB', blob, pos)
            pos += 4
            group = []
            for _ in range(count & 0x7fff):
                x, y, u, v, w, h = struct.unpack_from('<hh4B', blob, pos)
                pos += 8
                quad = Quad(page, clut, x >> 1, y >> 1, y & 1, u, v, w + 1, h + 1)
                if x & 1:
                    extra = blob[pos:pos + 4]
                    pos += 4
                    if extra[3] == 1:
                        quad.w, quad.h = struct.unpack('<HH', bytes([u, v, w, h]))
                        quad.fill = extra
                    else:
                        quad.repeat, = struct.unpack('<I', extra)
                group.append(quad)
            self.groups.append((page, clut, group))
            self.quads += group
            if count & 0x8000:
                break
        if pos != len(blob):
            raise ValueError('data after the last group')

    def pack(self):
        out = bytearray(self.header)
        for n, (page, clut, quads) in enumerate(self.groups):
            last = 0x8000 if n == len(self.groups) - 1 else 0
            out += struct.pack('<HBB', len(quads) | last, page, clut)
            for quad in quads:
                out += quad.pack()
        return bytes(out)


def rgba(word):
    if not word:
        return 0, 0, 0, 0
    return (word & 31) * 255 // 31, (word >> 5 & 31) * 255 // 31, (word >> 10 & 31) * 255 // 31, 255


class Pack:
    def __init__(self, blob):
        self.blob = blob
        self.streams = plz.unpack(blob, aligned=True)
        ptx = self.streams[0]
        if ptx[:3] != b'Ptx':
            raise ValueError('not a Ptx sprite pack')
        self.base = ptx[6]
        table = 12 + 8 * ptx[5]
        self.first, count = struct.unpack_from('<HH', ptx, 8)
        self.head = ptx[:table]
        sizes = struct.unpack_from(f'<{count}I', ptx, table)
        pos = table + 4 * count
        self.sprites = []
        for size in sizes:
            self.sprites.append(Sprite(ptx[pos:pos + size]))
            pos += size
        if pos != len(ptx):
            raise ValueError('data after the last sprite')
        self.vram = bytearray(VRAM_W * 512)
        self.rects = []
        for stream in self.streams[1:]:
            x, y, w, h = rect = struct.unpack_from('<4H', stream, 8)
            self.rects.append(rect)
            for row in range(h):
                at = (y + row) * VRAM_W + x
                self.vram[at:at + w] = stream[16 + row * w:16 + (row + 1) * w]
        self.clut_x, self.clut_y = self.rects[0][:2]

    def palette(self, clut):
        at = (self.clut_y + 2 * (clut - self.base)) * VRAM_W + self.clut_x
        return [rgba(w) for w in struct.unpack_from('<256H', self.vram, at)]

    def texel(self, page, u, v):
        return v * VRAM_W + 256 * (page // 4 + 1) + u

    def render(self, n):
        sprite = self.sprites[n]
        bx, by, bw, bh = sprite.box
        image = Image.new('RGBA', (max(1, bw), max(1, bh)))
        px = image.load()
        palettes = {}

        def put(x, y, color):
            x, y = x - bx, y - by
            if 0 <= x < image.width and 0 <= y < image.height and color[3]:
                px[x, y] = color

        for q in sprite.quads:
            if q.fill:
                for y in range(q.h):
                    for x in range(q.w):
                        put(q.x + x, q.y + y, (*q.fill[:3], 255))
                continue
            pal = palettes.get(q.clut) or palettes.setdefault(q.clut, self.palette(q.clut))
            for k in range(q.repeat + 1):
                for y in range(q.h):
                    at = self.texel(q.page, q.u, q.v + y)
                    for x in range(q.w):
                        put(q.x - k * q.w + x, q.y + y, pal[self.vram[at + x]])
        return image

    # ---- replacing sprites ----

    def cells(self, sprites):
        """8x8 texture cells, as (byte x // 8, y // 8), that these sprites draw from."""
        used = set()
        for sprite in sprites:
            for q in sprite.quads:
                if not q.fill:
                    x = 256 * (q.page // 4 + 1) + q.u
                    used |= {(cx, cy) for cx in range(x // 8, (x + q.w - 1) // 8 + 1)
                             for cy in range(q.v // 8, (q.v + q.h - 1) // 8 + 1)}
        return used

    def replace(self, images, gap=1):
        """{sprite number: RGBA image of the sprite's box}. Colours snap to those the original sprite draws with.

        Each picture is cut into words (ink separated by at least `gap` blank columns), equal pieces share texture,
        and all of it goes into cells no untouched sprite uses. A picture may be split per CLUT only if the original
        used one CLUT: for others the CLUT with the closest colours is chosen for the whole picture.
        """
        kept = [s for n, s in enumerate(self.sprites) if n not in images]
        busy = self.cells(kept)
        space = Space(self.rects[1:], busy)
        placed, jobs = {}, []
        for n, image in images.items():
            sprite = self.sprites[n]
            if image.size != tuple(sprite.box[2:]):
                raise ValueError(f'sprite {n}: picture {image.size}, box {sprite.box[2:]}')
            clut, colors, semi, blend = self.style(sprite)
            index = snap(image, colors)
            for x, y, w, h, data in pieces(index, image.width, image.height, gap):
                jobs.append((n, clut, semi, blend, x, y, w, h, data))
        for key in sorted({j[6:] for j in jobs}, key=lambda k: (-k[1], -k[0], k[2])):
            w, h, data = key
            tx, ty = space.take(w, h)
            for row in range(h):
                at = ty * 1 * VRAM_W + row * VRAM_W + tx
                self.vram[at:at + w] = data[row * w:(row + 1) * w]
            placed[key] = tx, ty
        for n in images:
            sprite, groups = self.sprites[n], {}
            bx, by = sprite.box[:2]
            for m, clut, semi, blend, x, y, w, h, data in jobs:
                if m == n:
                    tx, ty = placed[w, h, data]
                    page = 4 * (tx // 256 - 1) + blend
                    groups.setdefault((page, clut), []).append(Quad(page, clut, bx + x, by + y, semi, tx % 256, ty, w, h))
            sprite.groups = [(page, clut, quads) for (page, clut), quads in groups.items()] or [(0, self.base, [])]
            sprite.quads = [q for _, _, quads in sprite.groups for q in quads]
        return space.free()

    def patch(self, images):
        """{sprite number: RGBA image of the sprite's box}, for text on an opaque plate: only 8x8 cells whose pixels
        changed get new texture, and a cell equal to one already in the file reuses it. Text on an 8-pixel grid
        therefore costs one set of cells per letter."""
        grids = {}
        for n, image in images.items():
            sprite, before = self.sprites[n], self.render(n)
            if image.size != before.size:
                raise ValueError(f'sprite {n}: picture {image.size}, box {before.size}')
            bx, by = sprite.box[:2]
            grid, covered = {}, set()
            for q in sprite.quads:
                for k in range(q.repeat + 1):
                    for dy in range(0, q.h, 8):
                        for dx in range(0, q.w, 8):
                            x, y = q.x - k * q.w + dx, q.y + dy
                            w, h = min(8, q.w - dx), min(8, q.h - dy)
                            grid[x, y] = Quad(q.page, q.clut, x, y, q.semi, q.u + dx, q.v + dy, w, h, 0, q.fill)
            for (x, y), q in grid.items():
                area = (x - bx, y - by, x - bx + q.w, y - by + q.h)
                covered |= {(px, py) for px in range(area[0], area[2]) for py in range(area[1], area[3])}
                new = image.crop(area)
                if new.tobytes() != before.crop(area).tobytes():
                    q.fill = None
                    q.page = -1
                    q.u = new
            spill = [(x, y) for y in range(image.height) for x in range(image.width)
                     if (x, y) not in covered and image.getpixel((x, y))[3] >= 128]
            if spill:  # new cells beside the original ones, on their grid
                clut, _, semi, _ = self.style(sprite)
                ox, oy = min(x for x, _ in grid) - bx, min(y for _, y in grid) - by
                for cx, cy in sorted({((x - ox) // 8 * 8 + ox, (y - oy) // 8 * 8 + oy) for x, y in spill}):
                    part = image.crop((cx, cy, cx + 8, cy + 8))
                    if any((cx + dx, cy + dy) in covered for dx in range(8) for dy in range(8)):
                        raise ValueError(f'sprite {n}: new cell at {cx},{cy} overlaps an original quad')
                    grid[cx + bx, cy + by] = Quad(-1, clut, cx + bx, cy + by, semi, part, 0, 8, 8)
            grids[n] = grid
        # texture still in use: every untouched sprite, and the cells kept in the patched ones
        probe = [s for n, s in enumerate(self.sprites) if n not in images]
        for grid in grids.values():
            left = Sprite.__new__(Sprite)
            left.quads = [q for q in grid.values() if q.page >= 0]
            probe.append(left)
        busy = self.cells(probe)
        known = {}
        for cx, cy in sorted(busy):
            data = b''.join(self.vram[(cy * 8 + r) * VRAM_W + cx * 8:][:8] for r in range(8))
            known.setdefault(data, (cx * 8, cy * 8))
        space = Space(self.rects[1:], busy)
        snapped, freq, styles = {}, {}, {}
        for n, grid in grids.items():
            styles[n] = self.style(self.sprites[n])
            colors = {}
            for pos, q in grid.items():
                if q.page >= 0:
                    continue
                if q.clut not in colors:
                    pal = self.palette(q.clut)
                    colors[q.clut] = {c: pal.index(c) for c in reversed(pal)}
                    colors[q.clut].setdefault((0, 0, 0, 0), 0)
                tile = Image.new('RGBA', (8, 8))
                tile.paste(q.u, (0, 0))
                data, _ = snap(tile, colors[q.clut])
                snapped[n, pos] = data
                if data not in known:
                    freq[data] = freq.get(data, 0) + 1
        # Deduplicate repeated background/bevel tiles first so joined() collapses runs into repeat quads.
        for data, count in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0])):
            if count >= 3 and len(set(data)) <= 3:
                tx, ty = space.take(8, 8)
                for r in range(8):
                    at = (ty + r) * VRAM_W + tx
                    self.vram[at:at + 8] = data[r * 8:r * 8 + 8]
                known[data] = tx, ty
        for n, grid in grids.items():
            blend = styles[n][3]
            pending = {}
            for pos, q in grid.items():
                if q.page >= 0:
                    continue
                data = snapped[n, pos]
                if data in known:
                    tx, ty = known[data]
                    q.page, q.u, q.v = 4 * (tx // 256 - 1) + blend, tx % 256, ty
                else:
                    pending[pos] = q
            # Pack contiguous changed cells into rectangles so joined() emits fewer quads (4 KB slot budget).
            used = set()
            for x, y in sorted(pending, key=lambda p: (p[1], p[0])):
                if (x, y) in used:
                    continue
                q0 = pending[x, y]
                w = 8
                while w < 128 and (x + w, y) in pending and (x + w, y) not in used:
                    qn = pending[x + w, y]
                    if qn.clut != q0.clut or qn.semi != q0.semi or qn.w != 8 or qn.h != 8:
                        break
                    w += 8
                h = 8
                while h < 32 and all(
                    (x + dx, y + h) in pending and (x + dx, y + h) not in used
                    and pending[x + dx, y + h].clut == q0.clut and pending[x + dx, y + h].semi == q0.semi
                    and pending[x + dx, y + h].w == 8 and pending[x + dx, y + h].h == 8
                    for dx in range(0, w, 8)
                ):
                    h += 8
                try:
                    tx, ty = space.take(w, h)
                    for dy in range(0, h, 8):
                        for dx in range(0, w, 8):
                            pos = (x + dx, y + dy)
                            used.add(pos)
                            data = snapped[n, pos]
                            for r in range(8):
                                at = (ty + dy + r) * VRAM_W + tx + dx
                                self.vram[at:at + 8] = data[r * 8:r * 8 + 8]
                            known.setdefault(data, (tx + dx, ty + dy))
                            q = pending[pos]
                            q.page, q.u, q.v = 4 * ((tx + dx) // 256 - 1) + blend, (tx + dx) % 256, ty + dy
                except ValueError:
                    used.add((x, y))
                    data = snapped[n, (x, y)]
                    if data not in known:
                        tx, ty = space.take(8, 8)
                        for r in range(8):
                            at = (ty + r) * VRAM_W + tx
                            self.vram[at:at + 8] = data[r * 8:r * 8 + 8]
                        known[data] = tx, ty
                    tx, ty = known[data]
                    q0.page, q0.u, q0.v = 4 * (tx // 256 - 1) + blend, tx % 256, ty
            sprite = self.sprites[n]
            sprite.groups = joined(grid)
            sprite.quads = [q for _, _, quads in sprite.groups for q in quads]
        return space.free()

    def patch_bars(self, images, x0, x1, y0, y1):
        """Patch horizontal bar sprites (e.g. SHOP5/SHOP6): keeps/diffs edges outside [x0..x1], and packs [x0..x1]
        into repeated top/bottom bevel strips plus one text strip + repeated trailing background in [y0..y1]."""
        kept_grids, edge_pending, styles = {}, {}, {}
        for n, image in images.items():
            sprite, before = self.sprites[n], self.render(n)
            if image.size != before.size:
                raise ValueError(f'sprite {n}: picture {image.size}, box {before.size}')
            bx, by = sprite.box[:2]
            styles[n] = self.style(sprite)
            grid = {}
            for q in sprite.quads:
                for k in range(q.repeat + 1):
                    for dy in range(0, q.h, 8):
                        for dx in range(0, q.w, 8):
                            x, y = q.x - k * q.w + dx, q.y + dy
                            w, h = min(8, q.w - dx), min(8, q.h - dy)
                            grid[x, y] = Quad(q.page, q.clut, x, y, q.semi, q.u + dx, q.v + dy, w, h, 0, q.fill)
            kept = {}
            for (x, y), q in grid.items():
                lx = x - bx
                if x0 <= lx < x1:
                    continue
                area = (lx, y - by, lx + q.w, y - by + q.h)
                new = image.crop(area)
                if new.tobytes() != before.crop(area).tobytes():
                    q.fill = None
                    q.page = -1
                    q.u = new
                    edge_pending[n, (x, y)] = q
                kept[x, y] = q
            kept_grids[n] = kept
        probe = [s for n, s in enumerate(self.sprites) if n not in images]
        for grid in kept_grids.values():
            left = Sprite.__new__(Sprite)
            left.quads = [q for q in grid.values() if q.page >= 0]
            probe.append(left)
        busy = self.cells(probe)
        known = {}
        for cx, cy in sorted(busy):
            data = b''.join(self.vram[(cy * 8 + r) * VRAM_W + cx * 8:][:8] for r in range(8))
            known.setdefault(data, (cx * 8, cy * 8))
        space = Space(self.rects[1:], busy)
        pal_cache = {}

        def pal_map(clut):
            if clut not in pal_cache:
                pal = self.palette(clut)
                m = {c: pal.index(c) for c in reversed(pal)}
                m.setdefault((0, 0, 0, 0), 0)
                pal_cache[clut] = m
            return pal_cache[clut]

        for (n, _), q in edge_pending.items():
            tile = Image.new('RGBA', (8, 8))
            tile.paste(q.u, (0, 0))
            data, _ = snap(tile, pal_map(q.clut))
            if data not in known:
                tx, ty = space.take(8, 8)
                for r in range(8):
                    at = (ty + r) * VRAM_W + tx
                    self.vram[at:at + 8] = data[r * 8:r * 8 + 8]
                known[data] = tx, ty
            tx, ty = known[data]
            q.page, q.u, q.v = 4 * (tx // 256 - 1) + styles[n][3], tx % 256, ty

        bar_h, strip_jobs, bar_meta = y1 - y0, [], {}
        for n, image in images.items():
            clut, _, semi, blend = styles[n]
            cmap = pal_map(clut)
            h_img = image.height
            top_data, _ = snap(image.crop((x1 - 8, 0, x1, y0)), cmap)
            bot_data, _ = snap(image.crop((x1 - 8, y1, x1, h_img)), cmap)
            idata, _ = snap(image.crop((x0, y0, x1, y1)), cmap)
            bw = x1 - x0
            slate_idx = idata[(bar_h // 2) * bw + (bw - 1)]
            slate_col = bytes([slate_idx]) * (8 * bar_h)
            last_ink = next((x for x in range(bw - 1, -1, -1) if any(idata[r * bw + x] != slate_idx for r in range(bar_h))), -1)
            tw = min(((last_ink + 1 + 7) // 8) * 8, bw) if last_ink >= 0 else 0
            for sx in range(0, tw, 64):
                sw = min(64, tw - sx)
                tdata = b''.join(idata[r * bw + sx:r * bw + sx + sw] for r in range(bar_h))
                strip_jobs.append((n, clut, semi, blend, x0 + sx, y0, sw, bar_h, tdata))
            bar_meta[n] = (clut, semi, blend, top_data, bot_data, slate_col, tw, h_img - y1)

        all_keys = {j[6:] for j in strip_jobs}
        for _, _, _, top_d, bot_d, sl_d, _, bh_bot in bar_meta.values():
            all_keys |= {(8, y0, top_d), (8, bh_bot, bot_d), (8, bar_h, sl_d)}
        placed = {}
        for key in sorted(all_keys, key=lambda k: (-k[1], -k[0], k[2])):
            w, h, data = key
            tx, ty = space.take(w, h)
            for r in range(h):
                at = (ty + r) * VRAM_W + tx
                self.vram[at:at + w] = data[r * w:(r + 1) * w]
            placed[key] = tx, ty

        cols_n = (x1 - x0) // 8
        for n in images:
            sprite = self.sprites[n]
            bx, by = sprite.box[:2]
            groups = {}
            for page, clut, qs in joined(kept_grids[n]):
                groups.setdefault((page, clut), []).extend(qs)
            clut, semi, blend, top_d, bot_d, sl_d, tw, bh_bot = bar_meta[n]
            for th_, td_, y_pos in ((y0, top_d, 0), (bh_bot, bot_d, y1)):
                tx, ty = placed[8, th_, td_]
                page = 4 * (tx // 256 - 1) + blend
                groups.setdefault((page, clut), []).append(
                    Quad(page, clut, bx + x0 + (cols_n - 1) * 8, by + y_pos, semi, tx % 256, ty, 8, th_, cols_n - 1))
            rem = (x1 - x0 - tw) // 8
            if rem > 0:
                tx, ty = placed[8, bar_h, sl_d]
                page = 4 * (tx // 256 - 1) + blend
                groups.setdefault((page, clut), []).append(
                    Quad(page, clut, bx + x0 + tw + (rem - 1) * 8, by + y0, semi, tx % 256, ty, 8, bar_h, rem - 1))
            for m, clut2, semi2, blend2, sx, sy, sw, sh, sdata in strip_jobs:
                if m == n:
                    tx, ty = placed[sw, sh, sdata]
                    page = 4 * (tx // 256 - 1) + blend2
                    groups.setdefault((page, clut2), []).append(
                        Quad(page, clut2, bx + sx, by + sy, semi2, tx % 256, ty, sw, sh))
            sprite.groups = [(page, clut, qs) for (page, clut), qs in groups.items()]
            sprite.quads = [q for _, _, qs in sprite.groups for q in qs]
        return space.free()

    def style(self, sprite):
        """(clut, {colour: palette index}, semitransparent, blend) of a sprite's commonest quads."""
        weight = {}
        for q in sprite.quads:
            if not q.fill:
                key = q.clut, q.semi, q.page % 4
                weight[key] = weight.get(key, 0) + q.w * q.h
        clut, semi, blend = max(weight, key=weight.get)
        pal, colors = self.palette(clut), {}
        for q in sprite.quads:
            if q.fill or q.clut != clut:
                continue
            for y in range(q.h):
                at = self.texel(q.page, q.u, q.v + y)
                for value in self.vram[at:at + q.w]:
                    colors.setdefault(pal[value], value)
        if (0, 0, 0, 0) not in colors:
            colors[0, 0, 0, 0] = pal.index((0, 0, 0, 0))
        return clut, colors, semi, blend

    def changes(self):
        """{stream index: bytes} for pcfl's rebuild."""
        blobs = [s.pack() for s in self.sprites]
        ptx = self.head + struct.pack(f'<{len(blobs)}I', *map(len, blobs)) + b''.join(blobs)
        out = {0: ptx}
        for n, (x, y, w, h) in enumerate(self.rects, 1):
            rows = b''.join(self.vram[(y + row) * VRAM_W + x:(y + row) * VRAM_W + x + w] for row in range(h))
            out[n] = self.streams[n][:16] + rows
        return {n: data for n, data in out.items() if data != self.streams[n]}


def joined(grid):
    """Groups of quads from 8x8 cells: neighbours that continue each other in the texture become one wide/tall quad,
    equal horizontal neighbours become one repeated tile (which repeats leftwards)."""
    groups = {}
    for _, q in sorted(grid.items(), key=lambda item: (item[1].y, item[1].x)):
        row = groups.setdefault((q.page, q.clut), [])
        last = row[-1] if row else None
        if last and last.y == q.y and last.h == q.h and last.semi == q.semi:
            if q.fill and q.fill == last.fill and last.x + last.w == q.x:
                last.w += q.w
                continue
            if not q.fill and not last.fill:
                if last.w == q.w == 8 and (last.u, last.v) == (q.u, q.v) and last.x + 8 == q.x:
                    last.x, last.repeat = q.x, last.repeat + 1
                    continue
                if not last.repeat and last.x + last.w == q.x and last.w % 8 == 0 and last.u + last.w + q.w <= 256 \
                        and (last.u + last.w, last.v) == (q.u, q.v):
                    last.w += q.w
                    continue
        row.append(q)
    out = []
    for (page, clut), quads in groups.items():
        by_col = []
        for q in sorted(quads, key=lambda q: (q.x, q.y)):
            last = by_col[-1] if by_col else None
            if last and last.x == q.x and last.w == q.w and last.semi == q.semi and last.repeat == q.repeat \
                    and last.y + last.h == q.y:
                if q.fill and q.fill == last.fill:
                    last.h += q.h
                    continue
                if not q.fill and not last.fill and last.u == q.u and last.v + last.h == q.v \
                        and last.v // 256 == (last.v + last.h + q.h - 1) // 256:
                    last.h += q.h
                    continue
            by_col.append(q)
        out.append((page, clut, by_col))
    return out


def snap(image, colors):
    """Palette index of the nearest allowed colour per pixel; alpha under half is transparent."""
    opaque = [c for c in colors if c[3]]
    cache = {}

    def index(c):
        if c not in cache:
            if c[3] < 128 or not opaque:
                cache[c] = colors[0, 0, 0, 0]
            else:
                cache[c] = colors[min(opaque, key=lambda o: sum((a - b) ** 2 for a, b in zip(o[:3], c[:3])))]
        return cache[c]

    data = image.convert('RGBA').tobytes()
    clear = colors[0, 0, 0, 0]
    return bytes(index(tuple(data[k:k + 4])) for k in range(0, len(data), 4)), clear


def pieces(index, width, height, gap=1):
    """(x, y, w, h, bytes) for each run of ink: rows split at blank lines, then at runs of >= `gap` blank columns."""
    data, clear = index

    def bands(blank, size):
        start = None
        for n in range(size + 1):
            if n == size or blank(n):
                if start is not None:
                    yield start, n
                    start = None
            elif start is None:
                start = n

    def x_bands(blank, size):
        cols = [x for x in range(size) if not blank(x)]
        if not cols:
            return
        start = prev = cols[0]
        for x in cols[1:]:
            if x - prev > gap:
                yield start, prev + 1
                start = x
            prev = x
        yield start, prev + 1

    for top, bottom in bands(lambda y: not any(data[y * width + x] != clear for x in range(width)), height):
        for y0 in range(top, bottom, 32):
            y1 = min(bottom, y0 + 32)
            for left, right in x_bands(lambda x: all(data[y * width + x] == clear for y in range(y0, y1)), width):
                for x0 in range(left, right, 64):
                    x1 = min(right, x0 + 64)
                    yield x0, y0, x1 - x0, y1 - y0, b''.join(
                        data[y * width + x0:y * width + x1] for y in range(y0, y1))


class Space:
    """Free texture bytes: 8x8 cells nobody uses, filled pixel by pixel, never across a 256-byte page."""

    def __init__(self, rects, busy):
        self.left = {}
        for x, y, w, h in rects:
            for cy in range(y // 8, (y + h) // 8):
                for cx in range(x // 8, (x + w) // 8):
                    if (cx, cy) not in busy:
                        for row in range(8):
                            self.left.setdefault(cy * 8 + row, bytearray(VRAM_W))[cx * 8:cx * 8 + 8] = b'\1' * 8

    def take(self, w, h):
        need = b'\1' * w
        for y in sorted(self.left):
            rows = [self.left.get(y + k) for k in range(h)]
            if None in rows or y // 256 != (y + h - 1) // 256:
                continue
            x = rows[0].find(need)
            while x >= 0:
                if x // 256 != (x + w - 1) // 256:
                    x = rows[0].find(need, (x // 256 + 1) * 256)
                    continue
                bad = next((r for r in rows if r[x:x + w] != need), None)
                if bad is None:
                    for r in rows:
                        r[x:x + w] = bytes(w)
                    return x, y
                x = rows[0].find(need, max(x + 1, x + bad[x:x + w].rfind(0) + 1))
        raise ValueError(f'texture full: no room for {w}x{h}')

    def take_cell(self):
        """One free 8x8 cell on the 8-pixel grid."""
        if not hasattr(self, 'grid'):
            self.grid = [(x, y) for y in sorted(self.left) if y % 8 == 0
                         for x in range(0, VRAM_W, 8) if self.left[y][x]]
        if not self.grid:
            raise ValueError('texture full: no free cell')
        x, y = self.grid.pop(0)
        for row in range(8):
            self.left[y + row][x:x + 8] = bytes(8)
        return x, y

    def free(self):
        return sum(map(sum, self.left.values()))


def load(name, archive=None):
    archive = archive or pcfl.unpack(disc.read('KOJIN11.DAT'))
    return Pack(archive.files[f'{name}.SP'])


def sheet(images, width=1024, back=(40, 60, 90)):
    from PIL import ImageDraw
    x = y = tall = 0
    spots = []
    for n, image in images:
        w, h = image.width + 6, image.height + 14
        if x and x + w > width:
            x, y, tall = 0, y + tall, 0
        spots.append((n, image, x, y))
        x, tall = x + w, max(tall, h)
    canvas = Image.new('RGB', (width, max(16, y + tall)), back)
    draw = ImageDraw.Draw(canvas)
    for n, image, x, y in spots:
        draw.text((x + 2, y), str(n), fill=(255, 255, 0))
        canvas.paste(image, (x + 2, y + 12), image)
    return canvas


def main(argv):
    command, name, *rest = argv
    pack = load(name)
    images = [(n, pack.render(n)) for n, s in enumerate(pack.sprites) if s.quads]
    if command == 'render':
        out = Path(rest[0] if rest else f'work/gfx/{name}.png')
        out.parent.mkdir(parents=True, exist_ok=True)
        sheet(images).save(out)
        print(out, len(images), 'sprites')
    elif command == 'export':
        out = Path(rest[0])
        out.mkdir(parents=True, exist_ok=True)
        for n, image in images:
            image.save(out / f'{n:02}.png')
        print(out, len(images), 'sprites')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])

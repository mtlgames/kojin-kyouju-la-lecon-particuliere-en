"""MIPS R3000A VWF renderer patch for SLPS_013.54.

Hooks drawFontWindow (0x801AED88) at 0x801AEECC for MessageWindow / wide_select rows
(vram_x == 0, cols == 56, fontSpace.x == 8, 6 <= vram_y <= 11).

Code lives in the two dead half-height Kanji slots of 0x801AE580:
  - Block A: 0x801AE948..0x801AEBC0 (632 bytes = 158 instructions): vwf_row_hook + vwf_upload_row
  - Block B: 0x801AEC44..0x801AED10 (204 bytes = 51 instructions):  emit_sprt helper

Jump table entries 9 and 10 at 0x801AC06C/0x801AC070 are redirected to 0x801AED10 (skip).
"""
import struct

BASE = 0x801AB800  # file offset = vaddr - BASE (t_addr = 0x801AC000 at file 0x800)

BLOCK_A_ADDR, BLOCK_A_MAX = 0x801AE948, 0x801AEBC0
BLOCK_B_ADDR, BLOCK_B_MAX = 0x801AEC44, 0x801AED10
HOOK_ADDR = 0x801AEECC
JTAB_PATCH = 0x801AC06C  # 2 words (flags 0xA, 0xB -> 0x801AED10)

# Registers
ZERO = 0
V0, V1 = 2, 3
A0, A1, A2, A3 = 4, 5, 6, 7
T0, T1, T2, T3, T4, T5, T6, T7 = 8, 9, 10, 11, 12, 13, 14, 15
S0, S1, S2, S3, S4, S5, S6, S7 = 16, 17, 18, 19, 20, 21, 22, 23
T8, T9 = 24, 25
SP, FP, RA = 29, 30, 31


def _r(op, rs, rt, rd, sh, fn):
    return (op << 26) | (rs << 21) | (rt << 16) | (rd << 11) | (sh << 6) | fn


def _i(op, rs, rt, imm):
    return (op << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)


def _j(op, target):
    return (op << 26) | ((target >> 2) & 0x03FFFFFF)


def _load_target(word):
    op = word >> 26
    if op in (0x20, 0x21, 0x23, 0x24, 0x25):  # lb, lh, lw, lbu, lhu
        return (word >> 16) & 31
    return 0


def _reads_regs(word):
    op = word >> 26
    rs, rt = (word >> 21) & 31, (word >> 16) & 31
    if op == 0:
        fn = word & 63
        if fn in (0x00, 0x02, 0x03):  # sll, srl, sra
            return (rt,)
        if fn == 0x08:  # jr
            return (rs,)
        return (rs, rt)
    if op in (0x02, 0x03, 0x0F):  # j, jal, lui
        return ()
    if op in (0x04, 0x05, 0x28, 0x29, 0x2B):  # beq, bne, sb, sh, sw
        return (rs, rt)
    return (rs,)


class Asm:
    """Minimal two-pass MIPS R3000A assembler with automatic load-delay hazard checking."""

    def __init__(self, origin):
        self.origin = origin
        self.items = []
        self.labels = {}

    def pc(self):
        return self.origin + 4 * len(self.items)

    def label(self, name):
        assert name not in self.labels, f'duplicate label {name}'
        self.labels[name] = self.pc()

    def emit(self, word):
        self.items.append(word)

    def nop(self):
        self.emit(0)

    def move(self, rd, rs):
        self.emit(_r(0, rs, 0, rd, 0, 0x21))

    def addu(self, rd, rs, rt):
        self.emit(_r(0, rs, rt, rd, 0, 0x21))

    def subu(self, rd, rs, rt):
        self.emit(_r(0, rs, rt, rd, 0, 0x23))

    def or_(self, rd, rs, rt):
        self.emit(_r(0, rs, rt, rd, 0, 0x25))

    def sltu(self, rd, rs, rt):
        self.emit(_r(0, rs, rt, rd, 0, 0x2B))

    def sll(self, rd, rt, sh):
        self.emit(_r(0, 0, rt, rd, sh, 0x00))

    def srl(self, rd, rt, sh):
        self.emit(_r(0, 0, rt, rd, sh, 0x02))

    def jr(self, rs):
        self.emit(_r(0, rs, 0, 0, 0, 0x08))

    def addiu(self, rt, rs, imm):
        self.emit(_i(0x09, rs, rt, imm))

    def sltiu(self, rt, rs, imm):
        self.emit(_i(0x0B, rs, rt, imm))

    def andi(self, rt, rs, imm):
        self.emit(_i(0x0C, rs, rt, imm))

    def ori(self, rt, rs, imm):
        self.emit(_i(0x0D, rs, rt, imm))

    def lui(self, rt, imm):
        self.emit(_i(0x0F, 0, rt, imm))

    def lw(self, rt, off, rs):
        self.emit(_i(0x23, rs, rt, off))

    def lbu(self, rt, off, rs):
        self.emit(_i(0x24, rs, rt, off))

    def lhu(self, rt, off, rs):
        self.emit(_i(0x25, rs, rt, off))

    def sb(self, rt, off, rs):
        self.emit(_i(0x28, rs, rt, off))

    def sh(self, rt, off, rs):
        self.emit(_i(0x29, rs, rt, off))

    def sw(self, rt, off, rs):
        self.emit(_i(0x2B, rs, rt, off))

    def j(self, target):
        self.emit(('j', 0x02, target))

    def jal(self, target):
        self.emit(('j', 0x03, target))

    def beq(self, rs, rt, target):
        self.emit(('b', 0x04, rs, rt, target))

    def bne(self, rs, rt, target):
        self.emit(('b', 0x05, rs, rt, target))

    def bltz(self, rs, target):
        self.emit(('b', 0x01, rs, 0, target))

    def bgez(self, rs, target):
        self.emit(('b', 0x01, rs, 1, target))

    def beqz(self, rs, target):
        self.beq(rs, ZERO, target)

    def bnez(self, rs, target):
        self.bne(rs, ZERO, target)

    def link(self, ext=None):
        syms = dict(ext or {})
        syms.update(self.labels)
        words = []
        for idx, it in enumerate(self.items):
            here = self.origin + 4 * idx
            if isinstance(it, int):
                w = it
            elif it[0] == 'j':
                _, op, tgt = it
                addr = syms[tgt] if isinstance(tgt, str) else tgt
                assert (addr >> 28) == (here >> 28)
                w = _j(op, addr)
            elif it[0] == 'b':
                _, op, rs, rt, tgt = it
                addr = syms[tgt] if isinstance(tgt, str) else tgt
                delta = (addr - (here + 4)) >> 2
                assert -32768 <= delta <= 32767, f'branch out of range: {tgt}'
                w = _i(op, rs, rt, delta)
            else:
                raise ValueError(it)
            words.append(w)
        # Verify no R3000A load-delay-slot hazards
        for i in range(len(words) - 1):
            reg = _load_target(words[i])
            if reg and reg in _reads_regs(words[i + 1]):
                addr = self.origin + 4 * i
                raise AssertionError(f'R3000A load-delay hazard at 0x{addr:08x}: r{reg}')
        return b''.join(struct.pack('<I', w) for w in words)


def build_blocks(vwf_obj_idx):
    """Assemble Block B (emit_sprt) and Block A (vwf_row_hook + vwf_upload_row)."""
    # ---- Block B (0x801AEC44): emit_sprt(x_off=$s5, u=$s6, w=$s7, tpage=$s0) ----
    # Uses drawFontWindow's frame at sp+0x10 (allocates 0x10 bytes to save $ra).
    # Preserves/updates $s1 (pkt_ptr) and $s4 (cur_tpage); preserves $fp (shade).
    b = Asm(BLOCK_B_ADDR)
    b.label('emit_sprt')
    b.addiu(SP, SP, -0x10)
    b.sw(RA, 0x0C, SP)
    b.beq(S4, S0, 'same_tp')
    b.nop()
    b.bltz(S4, 'set_tp')
    b.move(A1, ZERO)
    # Flush DR_TPAGE for previous tpage $s4
    b.move(A0, S1)
    b.sll(V0, S4, 1)
    b.lui(T0, 0x1F80)
    b.addu(V0, V0, T0)
    b.lhu(A3, 0x324, V0)
    b.jal(0x801BEF14)           # SetDrawTPage(p, 0, 0, tpage_hw)
    b.move(A2, ZERO)
    b.lw(T0, 0x10 + 0x2C, SP)   # ctx
    b.lw(T1, 0x10 + 0x34, SP)   # ot_offset
    b.move(A1, S1)
    b.jal(0x801BEC3C)           # AddPrim(ot, p)
    b.addu(A0, T0, T1)
    b.addiu(S1, S1, 8)
    b.label('set_tp')
    b.move(S4, S0)
    b.label('same_tp')
    # Fill SPRT packet at $s1 (size 0x14); interleave loads/stores for zero R3000A delay stalls
    b.lw(T0, 0x10 + 0x6C, SP)   # origin.x
    b.lhu(T2, 0x10 + 0x24, SP)  # screen_y
    b.lbu(T4, 0x10 + 0x38, SP)  # v = vram_px_y
    b.lhu(T5, 0x10 + 0x30, SP)  # clut
    b.addu(T0, T0, S5)          # x = origin.x + x_off
    b.sb(FP, 4, S1)
    b.sb(FP, 5, S1)
    b.sb(FP, 6, S1)
    b.sh(T0, 8, S1)
    b.sh(T2, 10, S1)
    b.sb(S6, 12, S1)            # u
    b.sb(T4, 13, S1)            # v
    b.sh(T5, 14, S1)            # clut
    b.sh(S7, 16, S1)            # w
    b.addiu(V0, ZERO, 16)       # h = 16
    b.move(A0, S1)
    b.jal(0x801BEE08)           # SetSprt($s1)
    b.sh(V0, 18, S1)
    b.lw(A1, 0x10 + 0x78, SP)   # semi_trans
    b.jal(0x801BECF0)           # SetSemiTrans($s1, flag)
    b.move(A0, S1)
    b.lw(T0, 0x10 + 0x2C, SP)   # ctx
    b.lw(T1, 0x10 + 0x34, SP)   # ot_offset
    b.move(A1, S1)
    b.jal(0x801BEC3C)           # AddPrim(ot, $s1)
    b.addu(A0, T0, T1)
    b.lw(RA, 0x0C, SP)
    b.addiu(S1, S1, 0x14)
    b.jr(RA)
    b.addiu(SP, SP, 0x10)

    block_b = b.link()
    assert BLOCK_B_ADDR + len(block_b) <= BLOCK_B_MAX, (
        f'Block B overflow: {len(block_b)} > {BLOCK_B_MAX - BLOCK_B_ADDR}')

    # ---- Block A (0x801AE948): vwf_row_hook + vwf_upload_row ----
    a = Asm(BLOCK_A_ADDR)
    a.label('vwf_row_hook')
    # Check: vram_x == 0, cols == 56, fontSpace.x == 8, 6 <= vram_y <= 11
    a.lw(T0, 0x88, SP)
    a.lw(T1, 0x90, SP)
    a.bnez(T0, 'fallback')
    a.lw(T2, 0x80, SP)
    a.addiu(T1, T1, -56)
    a.bnez(T1, 'fallback')
    a.lw(T3, 0x8C, SP)
    a.addiu(T2, T2, -8)
    a.bnez(T2, 'fallback')
    a.addiu(T3, T3, -6)
    a.sltiu(T3, T3, 6)
    a.beqz(T3, 'fallback')
    a.lw(T0, 0x28, SP)         # delay slot: preload row_cells (T0 unused at fallback)

    # Pass 1 (read-only): if any cell has (flags & 0x0F) >= 2 (2-byte Shift-JIS: memory card
    # titles, Kanji player names), fall back to native drawFontWindow with dirty bits intact.
    a.move(T2, ZERO)
    a.addiu(T1, T0, 224)
    a.move(T3, ZERO)
    a.label('scan_loop')
    a.lbu(V0, 3, T0)
    a.addiu(T0, T0, 4)
    a.andi(V1, V0, 0x0F)
    a.sltiu(V1, V1, 2)
    a.beqz(V1, 'fallback')
    a.andi(V1, V0, 0x10)
    a.or_(T2, T2, V1)
    a.andi(V1, V0, 0x0F)
    a.bne(T0, T1, 'scan_loop')
    a.or_(T3, T3, V1)

    # Blank row -> skip VRAM upload & SPRTs
    a.beqz(T3, 'next_row')
    a.nop()
    # Dirty row -> clear dirty bits, rasterize proportionally, and upload 448x16 strip to VRAM
    a.beqz(T2, 'draw_sprts')
    a.nop()
    a.jal('vwf_upload_row')
    a.addiu(SP, SP, -0x20)     # delay slot: allocate frame for vwf_upload_row

    # Emit 3 SPRTs in reverse OT order: tpage 1 (192px), then tpage 0 (128px + 128px)
    a.label('draw_sprts')
    a.addiu(S5, ZERO, 256)
    a.move(S6, ZERO)
    a.addiu(S7, ZERO, 192)
    a.jal('emit_sprt')
    a.addiu(S0, ZERO, 1)

    a.addiu(S5, ZERO, 128)
    a.addiu(S6, ZERO, 128)
    a.addiu(S7, ZERO, 128)
    a.jal('emit_sprt')
    a.move(S0, ZERO)

    a.move(S5, ZERO)
    a.move(S6, ZERO)
    a.addiu(S7, ZERO, 128)
    a.jal('emit_sprt')
    a.move(S0, ZERO)

    a.label('next_row')
    a.j(0x801AF4F0)
    a.nop()

    a.label('fallback')
    a.move(S5, S6)
    a.j(0x801AEED4)
    a.addiu(S0, S1, 0x12)

    # ---- vwf_upload_row: rasterize 56 cells at (0x20+0x28)($sp) into 448x16 4bpp DMA buffer ----
    # Caller already decremented $sp by 0x20: 0x10..0x17 = RECT, 0x18 = saved $ra.
    # Free to clobber $s0, $s2, $s3, $s5, $s6, $s7 (not live across rows in drawFontWindow).
    a.label('vwf_upload_row')
    a.sw(RA, 0x18, SP)

    # Check DMA upload buffer capacity (3584 = 0xE00 bytes)
    a.lw(S2, 0x20 + 0xA0, SP)  # dma_buf_ptr (void**)
    a.lw(S5, 0x20 + 0x2C, SP)  # ctx
    a.lw(S3, 0, S2)            # dma_buf
    a.lw(V1, 4, S5)            # ctx->dma_end
    a.addiu(V0, S3, 0xE00)
    a.sltu(V0, V1, V0)         # dma_end < dma_buf + 0xE00?
    a.beqz(V0, 'dma_ok')
    a.move(T0, S3)             # delay slot: preload zero_loop start
    a.jal(0x801BF56C)          # DrawSync(0)
    a.move(A0, ZERO)
    a.ori(V0, ZERO, 0x9EF0)
    a.addu(S3, S5, V0)         # dma_buf = ctx + 0x9EF0
    a.sw(S3, 0, S2)
    a.move(T0, S3)
    a.label('dma_ok')

    # Zero-clear 0xE00 bytes at $s3 (T0 already = S3)
    a.addiu(T1, S3, 0xE00)
    a.label('zero_loop')
    a.addiu(T0, T0, 4)
    a.bne(T0, T1, 'zero_loop')
    a.sw(ZERO, -4, T0)

    # Load live VWF font table pointer from Smalltalk OT: *(0x80010000 + vwf_obj_idx * 8)
    ot_addr = 0x80010000 + vwf_obj_idx * 8
    lo = ot_addr & 0xFFFF
    hi = (ot_addr >> 16) + (1 if lo >= 0x8000 else 0)
    a.lui(S6, hi)
    a.lw(S6, lo, S6)           # $s6 = vwf_table base (0..255 = widths, 256.. = 164*32 bitmaps)
    a.lw(T8, 0x20 + 0x28, SP)  # row_cells
    a.move(S0, ZERO)           # c = 0
    a.move(S7, ZERO)           # px = 0
    a.move(S5, ZERO)           # empty_run = 0

    a.label('cell_loop')
    a.lbu(V0, 3, T8)
    a.lbu(T0, 0, T8)           # ch (fills load delay of V0)
    a.andi(V1, V0, 0xEF)
    a.sb(V1, 3, T8)            # clear dirty bit 0x10 right here during rasterization!
    a.andi(V0, V0, 0x0F)
    a.bnez(V0, 'has_char')
    a.lbu(T9, 2, T8)           # color_idx (fills branch delay)

    # Empty cell (space / margin / column padding)
    a.addiu(S5, S5, 1)
    a.bnez(S0, 'not_col0')
    a.addiu(V1, ZERO, 1)
    # Leading indent at col 0 -> advance by opening-quote width (0xA2)
    a.lbu(V0, 0xA2, S6)
    a.j('cell_next')
    a.addu(S7, S7, V0)
    a.label('not_col0')
    a.bne(S5, V1, 'cell_next')
    a.lbu(V0, 0x20, S6)        # delay slot: preload width(0x20) (harmless if branched)
    # Single space -> advance by width(0x20)
    a.j('cell_next')
    a.addu(S7, S7, V0)

    a.label('has_char')
    # If empty_run >= 2, snap px = max(px, c * 8) for two-column lists
    a.sltiu(V0, S5, 2)
    a.bnez(V0, 'no_snap')
    a.move(S5, ZERO)
    a.sll(V0, S0, 3)       # c * 8
    a.sltu(V1, S7, V0)     # px < c * 8?
    a.beqz(V1, 'no_snap')
    a.nop()
    a.move(S7, V0)
    a.label('no_snap')

    a.sltiu(V0, T0, 164)   # clamp ch < 164
    a.bnez(V0, 'ch_ok')
    a.andi(T9, T9, 0x0F)
    a.addiu(T0, ZERO, 0x20)
    a.label('ch_ok')
    a.addu(V1, S6, T0)
    a.lbu(T1, 0, V1)       # adv = widths[ch]
    a.sll(T2, T0, 5)       # ch * 32 (also fills load delay of T1)
    a.addu(V0, S7, T1)     # px + adv
    a.sltiu(V1, V0, 449)   # px + adv <= 448?
    a.beqz(V1, 'upload_done')
    a.addu(T2, S6, T2)

    # Blit 16 rows of glyph ch at x = $s7 with 4bpp color $t9
    a.addiu(T2, T2, 256)   # glyph_ptr = vwf_table + 256 + ch * 32
    a.move(T3, S3)         # dst_row = dma_buf
    a.addiu(T4, ZERO, 16)  # row_count = 16

    a.label('row_loop')
    a.lhu(T5, 0, T2)       # 16-bit scanline (MSB 0x8000 = leftmost)
    a.addiu(T2, T2, 2)
    a.beqz(T5, 'row_skip')
    a.sll(T5, T5, 16)      # shift into bits 31..16 so bit 31 = sign bit!
    a.move(T6, S7)         # cur_x = px

    a.label('bit_loop')
    a.bgez(T5, 'bit_next')
    a.srl(V1, T6, 1)       # byte_off = cur_x >> 1
    a.addu(V1, T3, V1)     # byte_ptr
    a.lbu(T7, 0, V1)
    a.andi(V0, T6, 1)
    a.beqz(V0, 'lo_nib')
    a.sll(V0, T9, 4)
    a.j('st_nib')
    a.or_(T7, T7, V0)
    a.label('lo_nib')
    a.or_(T7, T7, T9)
    a.label('st_nib')
    a.sb(T7, 0, V1)

    a.label('bit_next')
    a.sll(T5, T5, 1)
    a.bnez(T5, 'bit_loop')
    a.addiu(T6, T6, 1)

    a.label('row_skip')
    a.addiu(T4, T4, -1)
    a.bnez(T4, 'row_loop')
    a.addiu(T3, T3, 224)

    a.addu(S7, S7, T1)     # px += adv

    a.label('cell_next')
    a.addiu(S0, S0, 1)
    a.sltiu(V0, S0, 56)
    a.bnez(V0, 'cell_loop')
    a.addiu(T8, T8, 4)

    # LoadImage(&rect, dma_buf)
    a.label('upload_done')
    a.lhu(V0, 0x20 + 0x38, SP)    # vram_px_y
    a.sh(ZERO, 0x10, SP)          # rect.x = 0 (also fills load delay of V0)
    a.sh(V0, 0x12, SP)            # rect.y
    a.addiu(V0, ZERO, 112)        # 56 * 2 halfwords
    a.sh(V0, 0x14, SP)            # rect.w
    a.addiu(V0, ZERO, 16)
    a.sh(V0, 0x16, SP)            # rect.h
    a.addiu(A0, SP, 0x10)
    a.jal(0x801BF818)             # LoadImage(&rect, dma_buf)
    a.move(A1, S3)
    a.lw(RA, 0x18, SP)
    a.addiu(V0, S3, 0xE00)
    a.sw(V0, 0, S2)               # *dma_buf_ptr += 0xE00
    a.jr(RA)
    a.addiu(SP, SP, 0x20)

    block_a = a.link({'emit_sprt': BLOCK_B_ADDR})
    assert BLOCK_A_ADDR + len(block_a) <= BLOCK_A_MAX, (
        f'Block A overflow: {len(block_a)} > {BLOCK_A_MAX - BLOCK_A_ADDR}')
    return block_a, block_b


def patches(vwf_obj_idx):
    """Return {file_offset: (expected_bytes_or_None, replacement_bytes)} for SLPS_013.54."""
    block_a, block_b = build_blocks(vwf_obj_idx)
    hook = struct.pack('<2I', _j(0x02, BLOCK_A_ADDR), 0)
    hook_orig = struct.pack('<2I', 0x02C0A821, 0x26300012)  # move $s5,$s6; addiu $s0,$s1,0x12
    jtab = struct.pack('<2I', 0x801AED10, 0x801AED10)
    jtab_orig = struct.pack('<2I', 0x801AE948, 0x801AEC44)
    return {
        HOOK_ADDR - BASE: (hook_orig, hook),
        JTAB_PATCH - BASE: (jtab_orig, jtab),
        BLOCK_A_ADDR - BASE: (None, block_a),
        BLOCK_B_ADDR - BASE: (None, block_b),
    }


def allowed_ranges():
    """Byte ranges (lo, hi inclusive) in SLPS_013.54 touched by the VWF patch, for romdiff.py."""
    return [
        (HOOK_ADDR - BASE, HOOK_ADDR - BASE + 7),
        (JTAB_PATCH - BASE, JTAB_PATCH - BASE + 7),
        (BLOCK_A_ADDR - BASE, BLOCK_A_MAX - BASE - 1),
        (BLOCK_B_ADDR - BASE, BLOCK_B_MAX - BASE - 1),
    ]

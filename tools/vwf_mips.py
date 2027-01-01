"""MIPS R3000A VWF renderer patch for SLPS_013.54.

Hooks drawFontWindow (0x801AED88) at 0x801AEECC for:
  - MessageWindow / wide_select rows (vram_x == 0, cols == 56, fontSpace.x == 8, 6 <= vram_y <= 11)
  - TitleWindow speaker name plates  (vram_x == 48, cols == 16, fontSpace.x == 8, vram_y == 14)

Code lives in the four dead half-height slots of 0x801AE580 and drawFontWindow:
  - Block A: 0x801AE948..0x801AEBC0 (632 bytes = 158 instructions): vwf_upload_row
  - Block B: 0x801AEC44..0x801AED10 (204 bytes = 51 instructions):  emit_sprt helper
  - Block C: 0x801AE728..0x801AE7B8 (144 bytes = 36 instructions):  title_start_px + title_sprt
  - Block D: 0x801AF06C..0x801AF140 (212 bytes = 53 instructions):  vwf_row_hook + title_check + scan_loop + draw_sprts

Jump table entries in 0x801AE580 (0x801AC068..0x801AC073, flags 9-11 -> 0x801AED10) and drawFontWindow
(0x801AC098, flag 9 -> 0x801AF4C4) are redirected to skip.
"""
import struct

BASE = 0x801AB800  # file offset = vaddr - BASE (t_addr = 0x801AC000 at file 0x800)

BLOCK_A_ADDR, BLOCK_A_MAX = 0x801AE948, 0x801AEBC0
BLOCK_B_ADDR, BLOCK_B_MAX = 0x801AEC44, 0x801AED10
BLOCK_C_ADDR, BLOCK_C_MAX = 0x801AE728, 0x801AE7B8
BLOCK_D_ADDR, BLOCK_D_MAX = 0x801AF06C, 0x801AF140
HOOK_ADDR = 0x801AEECC
JTAB_PATCH = 0x801AC068   # 3 words (flags 9, 10, 11 -> 0x801AED10)
JTAB2_PATCH = 0x801AC098  # 1 word  (drawFontWindow flag 9 -> 0x801AF4C4)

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

    # ---- Block D (0x801AF06C): vwf_row_hook + title_check + scan_loop + draw_sprts ----
    d = Asm(BLOCK_D_ADDR)
    d.label('vwf_row_hook')
    # Check: vram_x == 0 (MessageWindow/wide_select) or vram_x == 48 (TitleWindow)
    d.lw(T0, 0x88, SP)
    d.lw(T1, 0x90, SP)
    d.bnez(T0, 'title_check')
    d.lw(T2, 0x80, SP)
    d.addiu(T1, T1, -56)
    d.bnez(T1, 'fallback')
    d.lw(T3, 0x8C, SP)
    d.addiu(T2, T2, -8)
    d.bnez(T2, 'fallback')
    d.addiu(T3, T3, -6)
    d.sltiu(T3, T3, 6)
    d.beqz(T3, 'fallback')
    d.lw(T0, 0x28, SP)         # delay slot: preload row_cells (T0 unused at fallback)
    d.move(T2, ZERO)           # fills load delay of T0
    d.j('scan_start')
    d.addiu(T1, T0, 224)       # 56 cells * 4 bytes

    d.label('title_check')
    d.addiu(T0, T0, -48)
    d.bnez(T0, 'fallback')
    d.addiu(T1, T1, -16)
    d.bnez(T1, 'fallback')
    d.lw(T3, 0x8C, SP)
    d.addiu(T2, T2, -8)
    d.bnez(T2, 'fallback')
    d.addiu(T3, T3, -14)
    d.bnez(T3, 'fallback')
    d.lw(T0, 0x28, SP)
    d.move(T2, ZERO)
    d.addiu(T1, T0, 64)        # 16 cells * 4 bytes

    # Pass 1 (read-only): if any cell has (flags & 0x0F) >= 2 (2-byte Shift-JIS), fall back cleanly.
    d.label('scan_start')
    d.move(T3, ZERO)
    d.label('scan_loop')
    d.lbu(V0, 3, T0)
    d.addiu(T0, T0, 4)
    d.andi(V1, V0, 0x0F)
    d.sltiu(V1, V1, 2)
    d.beqz(V1, 'fallback')
    d.andi(V1, V0, 0x10)
    d.or_(T2, T2, V1)
    d.andi(V1, V0, 0x0F)
    d.bne(T0, T1, 'scan_loop')
    d.or_(T3, T3, V1)

    d.beqz(T3, 'next_row')
    d.nop()
    d.beqz(T2, 'draw_sprts')
    d.nop()
    d.jal('vwf_upload_row')
    d.addiu(SP, SP, -0x20)
    d.j('draw_sprts')
    d.nop()

    # ---- Block A (0x801AE948): draw_sprts + next_row + fallback + vwf_upload_row ----
    a = Asm(BLOCK_A_ADDR)
    a.label('draw_sprts')
    a.lw(V0, 0x88, SP)
    a.addiu(S5, ZERO, 256)
    a.bnez(V0, 'title_sprt')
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

    a.label('title_sprt')
    # Single 128px SPRT on tpage 1 at u = 128 (VRAM x = 96 halfwords = 384px)
    a.move(S5, ZERO)
    a.addiu(S6, ZERO, 128)
    a.addiu(S7, ZERO, 128)
    a.jal('emit_sprt')
    a.addiu(S0, ZERO, 1)
    a.j('next_row')
    a.nop()

    # ---- vwf_upload_row: rasterize cols (56 or 16) cells into (cols*8)x16 4bpp DMA buffer ----
    # Caller already decremented $sp by 0x20: 0x10..0x17 = RECT, 0x18 = saved $ra.
    # Free to clobber $s0, $s2, $s3, $s5, $s6, $s7 (not live across rows in drawFontWindow).
    a.label('vwf_upload_row')
    a.sw(RA, 0x18, SP)

    # Check DMA upload buffer capacity (dma_bytes = cols << 6: 0xE00 for 56, 0x400 for 16)
    a.lw(S2, 0x20 + 0xA0, SP)  # dma_buf_ptr (void**)
    a.lw(S5, 0x20 + 0x2C, SP)  # ctx
    a.lw(T9, 0x20 + 0x90, SP)  # cols (56 or 16)
    a.lw(S3, 0, S2)            # dma_buf
    a.lw(V1, 4, S5)            # ctx->dma_end
    a.sll(T4, T9, 6)           # dma_bytes = cols << 6
    a.addu(V0, S3, T4)
    a.sltu(V0, V1, V0)         # dma_end < dma_buf + dma_bytes?
    a.beqz(V0, 'dma_ok')
    a.move(T0, S3)             # delay slot: preload zero_loop start
    a.jal(0x801BF56C)          # DrawSync(0)
    a.move(A0, ZERO)
    a.ori(V0, ZERO, 0x9EF0)
    a.addu(S3, S5, V0)         # dma_buf = ctx + 0x9EF0
    a.sw(S3, 0, S2)
    a.move(T0, S3)
    a.lw(T9, 0x20 + 0x90, SP)  # reload cols (DrawSync clobbers T-regs)
    a.nop()
    a.sll(T4, T9, 6)
    a.label('dma_ok')

    # Zero-clear dma_bytes at $s3 (T0 already = S3)
    a.addu(T1, S3, T4)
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
    a.lw(V0, 0x20 + 0x88, SP)  # vram_x (0 = MessageWindow, 48 = TitleWindow)
    a.move(S0, ZERO)           # c = 0
    a.beqz(V0, 'px_zero')
    a.move(S7, ZERO)           # px = 0 (default)
    a.jal('title_start_px')    # returns centered start px in $s7 (clobbers only T0..T5, V0, V1)
    a.nop()
    a.label('px_zero')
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
    a.lw(V0, 0x20 + 0x90, SP)  # cols (fills load delay of T1)
    a.sll(T2, T0, 5)       # ch * 32
    a.sll(V0, V0, 3)       # max_px = cols * 8 (448 or 128)
    a.addu(V1, S7, T1)     # px + adv
    a.addiu(V0, V0, 1)     # max_px + 1
    a.sltu(V1, V1, V0)     # px + adv <= max_px?
    a.beqz(V1, 'upload_done')
    a.addu(T2, S6, T2)

    # Blit 16 rows of glyph ch at x = $s7 with 4bpp color $t9 (row stride = cols << 2 in $a3)
    a.lw(A3, 0x20 + 0x90, SP)
    a.addiu(T2, T2, 256)   # glyph_ptr = vwf_table + 256 + ch * 32
    a.sll(A3, A3, 2)       # row_stride = cols * 4 (224 or 64)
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
    a.addu(T3, T3, A3)

    a.addu(S7, S7, T1)     # px += adv

    a.label('cell_next')
    a.lw(V1, 0x20 + 0x90, SP)  # cols
    a.addiu(S0, S0, 1)
    a.sltu(V0, S0, V1)
    a.bnez(V0, 'cell_loop')
    a.addiu(T8, T8, 4)

    # LoadImage(&rect, dma_buf)
    a.label('upload_done')
    a.lw(T0, 0x20 + 0x88, SP)     # vram_x (0 or 48)
    a.lw(T1, 0x20 + 0x90, SP)     # cols (56 or 16)
    a.lhu(V0, 0x20 + 0x38, SP)    # vram_px_y
    a.sll(T0, T0, 1)              # rect.x = vram_x * 2 (0 or 96)
    a.sll(T1, T1, 1)              # rect.w = cols * 2 (112 or 32)
    a.sh(T0, 0x10, SP)            # rect.x
    a.sh(V0, 0x12, SP)            # rect.y
    a.sh(T1, 0x14, SP)            # rect.w
    a.addiu(V0, ZERO, 16)
    a.sh(V0, 0x16, SP)            # rect.h
    a.addiu(A0, SP, 0x10)
    a.jal(0x801BF818)             # LoadImage(&rect, dma_buf)
    a.move(A1, S3)
    a.lw(V1, 0x20 + 0x90, SP)     # cols
    a.lw(RA, 0x18, SP)
    a.sll(V1, V1, 6)              # dma_bytes = cols << 6
    a.addu(V0, S3, V1)
    a.sw(V0, 0, S2)               # *dma_buf_ptr += dma_bytes
    a.jr(RA)
    a.addiu(SP, SP, 0x20)

    # ---- Block C (0x801AE728): TitleWindow pixel-centering ----
    c = Asm(BLOCK_C_ADDR)
    c.label('title_start_px')
    # Compute pixel-centered start_px in $s7 for TitleWindow (row_cells = $t8, vwf_table = $s6).
    # Sums widths up to the last non-empty cell; maps total_w -> TitleBase box_w (56,72,88,104,120).
    c.move(T0, T8)                # ptr
    c.addiu(T1, T8, 64)           # end (16 cells)
    c.lbu(T5, 0x20, S6)           # space width (preloaded once)
    c.move(T2, ZERO)              # cur_w = 0
    c.move(T3, ZERO)              # total_w = 0 (at last ink cell)
    c.label('tw_loop')
    c.lbu(V0, 3, T0)
    c.lbu(T4, 0, T0)              # ch (fills load delay of V0; 0..255 all valid in widths[256])
    c.andi(V0, V0, 0x0F)
    c.beqz(V0, 'tw_sp')
    c.addiu(T0, T0, 4)
    c.addu(V1, S6, T4)
    c.lbu(V0, 0, V1)
    c.nop()
    c.addu(T2, T2, V0)
    c.j('tw_next')
    c.move(T3, T2)                # total_w = cur_w (includes trailing 2px gap)
    c.label('tw_sp')
    c.addu(T2, T2, T5)
    c.label('tw_next')
    c.bne(T0, T1, 'tw_loop')
    c.sltiu(V0, T3, 49)           # delay slot: preload <= 48 check!
    # Map total_w ($t3) -> box_w ($t2): <=48 -> 56; >=97 -> 120; else ((t3-1)&~15)+24
    c.bnez(V0, 'bw_done')
    c.addiu(T2, ZERO, 56)
    c.sltiu(V0, T3, 97)
    c.beqz(V0, 'bw_done')
    c.addiu(T2, ZERO, 120)
    c.addiu(T2, T3, -1)
    c.andi(T2, T2, 0xFFF0)
    c.addiu(T2, T2, 24)
    c.label('bw_done')
    # ink_w = total_w - 2; start_px = max(0, (box_w - ink_w) >> 1)
    c.addiu(T3, T3, -2)
    c.subu(V0, T2, T3)
    c.bltz(V0, 'tw_ret')
    c.move(S7, ZERO)
    c.srl(S7, V0, 1)
    c.label('tw_ret')
    c.jr(RA)
    c.nop()

    # Cross-link Blocks A, C, D
    all_syms = {'emit_sprt': BLOCK_B_ADDR, **a.labels, **c.labels, **d.labels}
    block_a = a.link(all_syms)
    block_c = c.link(all_syms)
    block_d = d.link(all_syms)
    assert BLOCK_A_ADDR + len(block_a) <= BLOCK_A_MAX, (
        f'Block A overflow: {len(block_a)} > {BLOCK_A_MAX - BLOCK_A_ADDR}')
    assert BLOCK_C_ADDR + len(block_c) <= BLOCK_C_MAX, (
        f'Block C overflow: {len(block_c)} > {BLOCK_C_MAX - BLOCK_C_ADDR}')
    assert BLOCK_D_ADDR + len(block_d) <= BLOCK_D_MAX, (
        f'Block D overflow: {len(block_d)} > {BLOCK_D_MAX - BLOCK_D_ADDR}')
    return block_a, block_b, block_c, block_d


def patches(vwf_obj_idx):
    """Return {file_offset: (expected_bytes_or_None, replacement_bytes)} for SLPS_013.54."""
    block_a, block_b, block_c, block_d = build_blocks(vwf_obj_idx)
    hook = struct.pack('<2I', _j(0x02, BLOCK_D_ADDR), 0)
    hook_orig = struct.pack('<2I', 0x02C0A821, 0x26300012)  # move $s5,$s6; addiu $s0,$s1,0x12
    jtab = struct.pack('<3I', 0x801AED10, 0x801AED10, 0x801AED10)
    jtab_orig = struct.pack('<3I', 0x801AE728, 0x801AE948, 0x801AEC44)
    jtab2 = struct.pack('<I', 0x801AF4C4)
    jtab2_orig = struct.pack('<I', 0x801AF06C)
    return {
        HOOK_ADDR - BASE: (hook_orig, hook),
        JTAB_PATCH - BASE: (jtab_orig, jtab),
        JTAB2_PATCH - BASE: (jtab2_orig, jtab2),
        BLOCK_A_ADDR - BASE: (None, block_a),
        BLOCK_B_ADDR - BASE: (None, block_b),
        BLOCK_C_ADDR - BASE: (None, block_c),
        BLOCK_D_ADDR - BASE: (None, block_d),
    }


def allowed_ranges():
    """Byte ranges (lo, hi inclusive) in SLPS_013.54 touched by the VWF patch, for romdiff.py."""
    return [
        (HOOK_ADDR - BASE, HOOK_ADDR - BASE + 7),
        (JTAB_PATCH - BASE, JTAB_PATCH - BASE + 11),
        (JTAB2_PATCH - BASE, JTAB2_PATCH - BASE + 3),
        (BLOCK_A_ADDR - BASE, BLOCK_A_MAX - BASE - 1),
        (BLOCK_B_ADDR - BASE, BLOCK_B_MAX - BASE - 1),
        (BLOCK_C_ADDR - BASE, BLOCK_C_MAX - BASE - 1),
        (BLOCK_D_ADDR - BASE, BLOCK_D_MAX - BASE - 1),
    ]

# English build

What `build.py` changes and what each change depends on. All **verified** unless marked.

## Files

`tools/english.py` returns three files. `tools/phase7_check.py` compares the built disc with the dump and fails on a
change to any other file.

| File | Change |
|---|---|
| `KOJIN10.IM` | translated strings and symbols (`tools/markers.py` `im_changes`), method patches (`tools/engine.py`), VWF font table (`ByteArray`) and `VwfCol` (`Association`) |
| `KOJIN11.DAT` | 44 script banks, the redrawn sprite sheets, hand-crafted 8×16 `A8X16RK.FN` glyphs (`tools/font_vwf.py`) |
| `SLPS_013.54` | five disc error messages, three instructions in the archive open (below), and the MIPS R3000A proportional VWF renderer hook (`tools/vwf_mips.py`) |

## Methods

Disassemble any method with `python -X utf8 tools/stdis.py <object>`; patch it with `tools/stpatch.py`. Each patch
asserts the bytes it replaces. The list is `engine.methods()`.

Send bytecodes: `0xD0..0xFF` hold the literal index in 4 bits, so only literals 0-15. Past that use `0x83 nn`
(`engine.send0`/`send1` do). `tests/test_engine.py` runs the patched card-title and name-entry methods in a small
interpreter.

## Text that rows do not cover

Objects `st_refs.py` keeps out of `script/` or marks as data, but the English build still has to change:

- `String>>asInteger` (5343) compares a weekday symbol's name with seven Japanese strings. They get the translated names (`english.WEEKDAYS`), or every date lands on Sunday.
- `#映画館` (3141) is both a `perform:` selector and the movie date's meeting place. `engine.meet_place` gives 5682 its own String and leaves the symbol alone.
- The full-width digit tables of `blockNoName:` and `留守電件数` become ASCII (`english.DIGITS`).

## New objects

A new pointer object (an array) needs flags `0x48`, the value of the game's own arrays, not `0x40`. With `0x40` the
topic-menu table booted black.

## Proportional wide VWF dialog & name-plate font

`tools/font_vwf.py` packs an original hand-crafted 16-row pixel-perfect wide VWF font (9px cap, 7px x-height, uniform
2px vertical stems, unbroken horizontal strokes) into a 5,504-byte table (256 pixel widths + 164 × 32-byte 16×16 1bpp
bitmaps covering `0x00..0xA3`, including mirror-symmetric curly quotes at `0xA2`/`0xA3`), stored as a pinned `ByteArray`
literal shared by `Screen>>flush` (`5549`) and `Screen>>setTitleWindow:` (`9464`).

`tools/vwf_mips.py` hooks `drawFontWindow` (`0x801AED88`) at `0x801AEECC` for both:
- `MessageWindow` and `wide_select` rows (`vram_x == 0`, `cols == 56`, `fontSpace.x == 8`, `6 <= vram_y <= 11`), rasterized proportionally into a 448×16 4bpp strip with col-0 indent alignment (`widths[0xA2] = 8px`) and 2-space column snapping (`px = max(px, c * 8)` for two-column menus), uploaded via `LoadImage`, and drawn as 3 `SPRT`s across tpages 1 and 0;
- `TitleWindow` speaker name plates (`vram_x == 48`, `cols == 16`, `fontSpace.x == 8`, `vram_y == 14`, configured in `MsgWndParam[0]` `6510` at `origin 12@140`, `vram 48@14`, `extent 16@1` so it sits cleanly past `InfoWindow`'s `0..47@14` on tpage 1 `u=128..255`), sized to `TitleBase` sprites `127..131` (inner widths `56..120` px) by `Screen>>setTitleWindow:` (`9464`), pixel-centered inside the selected plate (`S7 = max(0, (box_w - ink_w) >> 1)`), and drawn as a single 128×16 `SPRT`.

Its code fits in the four unused half-height Kanji slots (`0x801AE728..0x801AE7B8`, `0x801AE948..0x801AEBC0`,
`0x801AEC44..0x801AED10`, and `0x801AF06C..0x801AF140`, redirecting jump table entries 9–11 at `0x801AC068..0x801AC073`
to `0x801AED10` and `drawFontWindow` flag 9 at `0x801AC098` to `0x801AF4C4`). Rows containing 2-byte Shift-JIS
(`flags & 0x0F >= 2`, e.g., memory card titles and Kanji player names) fall back seamlessly to the native renderer with
dirty bits intact. Fixed-grid windows (name entry, birthday, bio cards, epilogue results, disc errors) keep the native
fixed-cell path using the matching hand-crafted 8×16 `A8X16RK.FN`.

`Screen>>flush` (`5549`) and `Screen>>leftMargin` (`5547`) wrap dialogue by both VWF pixel width (`<= 432px`) and cell
count (`<= 54` via the added `VwfCol` `Association`), matching `tools/pages.py`.

## Boot lock in the archive open

`SLPS_013.54` reads the `KOJIN11.DAT` directory (0x69E6 bytes) into a heap buffer at `0x801B22FC`, as two requests to
its CD queue: 13 sectors, then 0x1E6 bytes of the 14th. The heap starts after the object memory, so the buffer address
moves with the size of the translation. At some addresses (seen: `0x111C98`, `0x111C8C`, `0x111C80`) the second request
is handed to `libds` and its callback never runs: black screen, the VM looping in `initKojin` (object 6891).

The patch (`engine.program()`) allocates and reads 14 whole sectors in one request and accepts any positive length.

| File offset | Address | Before | After |
|---|---|---|---|
| `0x6B4C` | `0x801B234C` | `move a0,s1` | `addiu a0,zero,0x7000` |
| `0x6B88` | `0x801B2388` | `move a2,s1` | `addiu a2,zero,0x7000` |
| `0x6B8C` | `0x801B238C` | `beq v0,s1` | `bgtz v0` |

**Guess:** why the callback is lost. It was only seen on PCSX-Redux with OpenBIOS; the unmodified game never reached
those addresses in 26 layouts.

Every other file load uses the same queue. A boot smoke test of one build proves that build only, so after a change to
the queue or the memory layout sweep the layouts: add a spare object of 4, 8, 12 ... bytes to the image and smoke each.

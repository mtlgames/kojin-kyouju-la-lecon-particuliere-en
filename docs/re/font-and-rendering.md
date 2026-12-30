# Font, Text Rendering, and Wrapping

Phase 5 resolved the font choice. Use the native grid with the ASCII backslash correction. See [marker measurements](markers.md) and [boxes.tsv](../boxes.tsv) for the tested limits and the difference between the input label and the speaker strip.

## Display Mode & Native Half-Width ASCII Support (**verified** via `0x801ADD80`, `0x801AE580`, `0x801AED88`)

- **Screen resolution**: `512 × 240` (interlaced/high-res horizontal mode).
- **Text plane**: a `64 columns × 16 rows` cell grid stored in the GPU state struct at `*(0x1F800260) + 0x19EF0` (each cell = 4 bytes: `uint16 char_code`, `uint8 color_idx (0..15)`, `uint8 flags`).
- **Native 1-byte half-width AND 2-byte full-width rendering** (`0x801ADE44..0x801AE150`):
  - **2-byte Shift-JIS** (`0x81..0x9F`, `0xE0..0xF0`): consumes **2 cells** (`$a3 += 2`), rasterized as `16 × 16` from PS1 BIOS kanji ROM via `Krom2RawAdd` (`B0:51`, stub at `0x801C28A0`, called at `0x801C21D0`/`0x801C21F0`/`0x801C2220`).
  - **1-byte half-width** (`0x20..0x7E`, `0xA1..0xDF`): consumes **1 cell** (`$a3 += 1`), rasterized as **`8 × 16`** from **`A8X16RK.FN`**!
  - **Space (`0x20`)** and **full-width space (`0x8140`)**: clear the cell(s) (`flags = 0`) and advance 1 or 2 cells.
  - **Control bytes (`0x08..0x0D`)**: BS, TAB (8-cell stops), LF, FF (clear window), CR.

## `A8X16RK.FN` Font (`KOJIN11.DAT`) (**verified** by decompressing and inspecting all 256 glyphs)

- Format: `PLZ\x1a` (mode 2, 1,598 B) → `PTI\x1a` (4,112 B = 16 B header + 256 × 16 B raw 1bpp bitmaps, MSB = leftmost pixel, 8 px wide × 16 px tall).
- Loaded at startup by `PsxSystem>>#initKojin` (`idx=6891`) into render struct offset `+0x1B400` (`0x801AE6B4`).
- **Glyph coverage**: 190 non-empty glyphs (`0x01..0xDF`). The original JIS slot at `0x5C` draws yen. The diagnostic build mirrors the slash for a backslash. The emulator check matches all printable ASCII pixels after that change.
- Glyphs are clean, legible 8×16 bitmaps (capitals ~13 px tall, lowercase ~9 px tall with descenders on `g`/`p`/`q`/`y`).
- Rasterizer (`0x801AE580`, specifically `0x801AE6DC..0x801AE760`) expands each 1bpp row to 4bpp using LUT `0x801F15EC` and color mask table `0x801F166C` (16 colors), with optional bold/double-strike mode (`0x801AE728`), uploads to VRAM font cache, and `0x801AED88` emits `8 × 16` GPU `SPRT` packets spaced by the window's `fontSpace:` (`0x801AEE14` horizontal advance, `0x801AEDB4` vertical advance).

## Wrapping & Box Layout (`KOJIN10.IM`) (**verified** from method literals)

- **Main dialogue box**:
  - Managed by `MessageWindow` / `MessageBase` / `MessageWindow2` / `Screen` (`Obj[5057]`).
  - Line width global: `Assoc(#メッセージ桁数 -> Int(54))` = **54 half-width cells** (= 27 full-width Japanese characters = 432 px at 8 px/cell).
  - `Screen>>#add:` (`idx=5550`) wraps using `#メッセージ桁数`, `#leftMargin`, `#Loc`, and kinsoku string `'、。」）？'` (`idx=2520`).
  - **Important for Phase 5 (Engine spike & marker build)**:
    - Because Japanese wraps character-by-character at column 54, `Screen>>#add:` will break English **mid-word** unless we either pre-wrap English lines with explicit newlines (`\n` / `#newLine`) OR patch `Screen>>#add:` for word-wrapping! Pre-wrapping to measured pixel/cell budgets (or Smalltalk word-wrap + `boxes.py` gate) will be evaluated in Phase 5.
    - Every `PsxFontWindow` created by `newFontWindow:extent:at:` (status screens, menus, name entry, schedule, epilogue cards, `PL_14.T_`) has its own `(cols, rows)` extent and `fontSpace:` — all must be measured individually in Phase 5 for `docs/boxes.tsv`.
    - `SmallInteger>>#asKanjiString` (`idx=5362`) formats numbers using full-width digits (`Obj[5350]`) and `'－'`; check in Phase 5 whether keeping full-width or switching to half-width ASCII digits looks better with English labels.
- **Name Entry**:
  - Driven by `PL_11.T_[5..9]` (character selection grids) and `#プレイヤーのクラス>>#selOnCV:` / `#deleteCharacterName:` (which uses `#mbLength`).
  - Because `PL_11.T_[6]` already provides full-width `A-Z`, `a-z`, `0-9`, we should check in Phase 5 whether half-width ASCII name entry works cleanly (especially save-file roundtrip and dialogue interpolation!).

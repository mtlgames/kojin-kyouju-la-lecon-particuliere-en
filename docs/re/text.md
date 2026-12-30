# Text Encoding, Script Format, Control Codes, and Ranges

## Complete Text Inventory (**verified** across all disc files)

| Source | Location | Encoding | Scope / Count |
|---|---|---|---|
| **Scenario & UI scripts (`.T_`)** | `KOJIN11.DAT` (44 active `.T_` files) | `PLZ` → uint16 BE offset table → `unpackText` dictionary + Shift-JIS | **13,872 blocks** (~1.05 MB decoded JP text): 6 pupil routes (`OH_11..16`, `ON_11..15`, `OY_11..15`, `OS_11..15`, `OR_11..15`, `OC_11..15`), 2 GF routes (`GY_11..12`, `GA_11..12`), player/UI/name-entry/epilogues (`PL_11..19`). Note: `PL_13.T_` (64 blocks) is BG/FG macro commands with no prose; `PL_11.T_[5..9]` are name-entry character tables. |
| **Unused debug `.T_` files** | `KOJIN11.DAT` (`BM_11`, `SE_11`, `XA_11..21`) + 19 empty `.T_` files | Same `.T_` format (4 blocks in `SE_11.T_` reference out-of-range selectors `303..306`) | 12,198 blocks (not referenced anywhere in `KOJIN10.IM`; sound-test leftovers — exclude from translation, confirm in Phase 4/5). |
| **Smalltalk `String` objects** | `KOJIN10.IM`, `cls=0x000A` | Raw Shift-JIS (CP932) | 278 JP `String` objects total. Mix of **display UI text** (schedule descriptions, memory card/save/load messages, menus, default player name `'真鍋'`/`'学'`, friends' names `'仲居  満哉'`, `'山本  順久'`, `'高坂  武'`, `'松田  章'`, prompts) and **non-text** (instance variable names, kinsoku `'、。」）？'` at `idx=2520`). |
| **Smalltalk `Symbol` objects** | `KOJIN10.IM`, `cls=0x017C` | Raw Shift-JIS (CP932) | 466 JP `Symbol`s not used as method selectors or class names. Includes **directly drawn display text** (verified in `#教え子共通クラス>>#showInfo` & `#プレイヤーのクラス>>#ScR:`): universities, zodiac signs, blood types, clubs, shop/gift item names, UI labels (`#家庭教師代`, `#円`, `#回`, `#デート回数`, `#ｽﾛｯﾄ1:`, `#オート`, etc.). Must be audited per-reference in Phase 4 so internal keys/flags are never translated. |
| **EXE disc error messages** | `SLPS_013.54`, `0x801F16CC..0x801F174B` (file `0x45ECC..0x45F4B`) | NUL-terminated Shift-JIS (CP932) | 5 strings (`ディスクホルダーを閉じてください`, `ディスク読み込みエラー`, `ディスクが認識できません`, `ディスクが違います`, `ディスクをチェック中`). |

## `.T_` Binary Format (**verified** from `0x801BA888`, `0x801BA674`, and 26,066/26,070 blocks decoded)

### File Container
1. Decompress `PLZ\x1a` stream via `PsxCompressedData>>#expandTo: ByteArray` (no fixed 32 KB limit; file limit is the **uint16 offset table max = 65,535 bytes**; largest original `.T_` is `PL_14.T_` at 33,095 bytes, leaving ~32 KB headroom per file).
2. Starts with `N + 1` **big-endian `uint16`** byte offsets (`N = (offs[0] // 2) - 1`, `offs[N] == len(file)`).
3. Block `i` is `data[offs[i] : offs[i+1]]`.

### Packed Block Format (`unpackText:selectors:encodedBy:from:to:` at `0x801BA888`)
Returns a Smalltalk `Array` of length `count + 1`: `result[0]` = decoded dialogue `String`, `result[1..count]` = `Association(selector -> arg)` commands.

- Byte 0: `count` (number of commands, `0..255`).
- Next `count` commands (loop reading tag `b = *src++`):
  - `(b & 0x80) == 0`: **30-bit unsigned int arg** (4 bytes total): `sel = (b >> 6) & 1` (`0=#XA:`, `1=nil`), `arg = ((b & 0x3F) << 24) | (src[0]<<16) | (src[1]<<8) | src[2]`.
  - `0x80 <= b <= 0xEF`: **short string arg** (`0..15` encoded bytes): `sel = ((b >> 4) & 7) + 2` (`2=#FG:`, `3=#FG2:`, `4=#BG:`, `5=#BGN:`, `7=#girlName:`, `8=#parentName:`), `len = b & 0x0F`, arg decoded by `0x801BA674` (max 256 decoded bytes).
  - `0xF0 <= b <= 0xF7`: **signed integer arg**: `sel = (b & 7) + 9` (`9=#WAIT:`, `10=#REST:`). Next byte `a3 = src[0]`: if `a3 & 0x80`, 31-bit signed int (4 bytes); else 15-bit signed int (2 bytes).
  - `0xF8 <= b <= 0xFD`: **0-arg command** (`arg = nil`): `sel = (b & 7) + 17` (`17=#clearAll`, `18=#newLine`, `19=#hitAnyKey`, `20=#WAITXA`, `21=#TCWAIT`, `22=#KCWAIT`).
  - `0xFE` / `0xFF`: **extended command**: `sel = ((b & 1) << 8) | src[0]` (index into `CvSelectorsMap`, `Obj[9717]`, 302 entries `0..301`); `alen = src[1]`. If `alen == 0xFF`, `arg = nil`; else `alen` bytes decoded by `0x801BA674`.
- Remaining bytes `[pos : end]` are decoded by `0x801BA674` into `result[0]` (allocated buffer = **`0x4000` = 16,384 bytes**, verified at `0x801BAA28`; largest original block is 3,259 bytes).

### Dictionary String Codec (`0x801BA674`)
Uses `encodedBy` (`Obj[5373]`, 224 entries for bytes `0x20..0xFF`) and the Shift-JIS byte-length table (`Obj[317]`, `oop 0x109E8`, `entry & 7` = 1 or 2):
- `0x00..0x1C`: copied verbatim (1 byte) — **inline command call** for command index `b`!
- `0x1D <n>`, `0x1E <n>`: copied verbatim (2 bytes) — **extended command call** (`0x1D`) and **string interpolation** (`0x1E`, inserts return value of command `n`, e.g., `#プレイヤーの名前`, `#ＧＦの名前`, `#デート先`)!
- `0x1F <char>`: **literal escape** — skips `0x1F`, copies 1 or 2 raw bytes verbatim. Required when encoding ASCII bytes that collide with non-nil `encodedBy` slots!
- `0x20..0xFF`: look up `encodedBy[b - 0x20]`:
  - If `nil`: copy 1 or 2 raw Shift-JIS bytes verbatim.
  - Else: emit the dictionary entry's bytes! Non-nil slots in `0x20..0x7E` are ONLY 15 bytes:
    - `0x30..0x37` (`'0'..'7'`): `遥`, `菜々子`, `有希`, `沙絵`, `麗美`, `ちひろ`, `由美子`, `亜弓`
    - `0x44` (`'D'`): `OR_`, `0x46` (`'F'`): `GY_`, `0x56` (`'V'`): `YY_`
    - `0x60..0x63` (`` '`' ``, `'a'`, `'b'`, `'c'`): `家庭教師`, `先生`, `わたし`, `あたし`
  - Non-nil slots in `0xA0..0xF9` map 1-byte codes to full-width punctuation (`？。「」、・…ー`) and all hiragana (`を`..`ゎ`).
- **Implication for English encoding**: Any ASCII character in `0x20..0x7E` except those 15 bytes encodes as 1 raw byte; those 15 bytes (`0-7`, `D`, `F`, `V`, `` ` ``, `a`, `b`, `c`) simply get a `0x1F` prefix (2 bytes) — OR in Phase 5 we can keep `encodedBy` intact and escape them cleanly!

## Text Control Codes & Markup (**verified** in `.T_` and `KOJIN10.IM`)

- **`.T_` dialogue blocks** (interpreted by `Screen>>#conversation:with:` `idx=5564`):
  - `0x00..0x1C`: execute command `0..28` from the block's command array (`#BG:`, `#FG:`, `#XA:`, `#clearAll`, `#newLine`, `#hitAnyKey`, `#TCWAIT`, `#KCWAIT`, etc.).
  - `0x1D <n>`: execute command `n` (for `n >= 29`).
  - `0x1E <n>`: execute command `n` and interpolate its returned string into the dialogue text.
  - Note: **Never reorder, drop, or alter command indices** in translation! Every `0x00..0x1C`, `0x1D <n>`, `0x1E <n>` token must roundtrip intact.
- **`PL_12.T_` UI strings & `KOJIN10.IM` `String`s**:
  - `0x0A` (`\n`): newline (`0x801AE0C4`).
  - `0x0C` (`\x0c`): clear window & reset cursor to `(0, 0)` (`0x801ADF6C`).
  - `0x08` (BS), `0x09` (TAB, 8-cell stops), `0x0D` (CR): handled in `0x801ADF44..0x801AE0F8`.
  - `/` (in `PL_12.T_` prompts, e.g. `で原因不明の/エラーが発生しました。`): line-break delimiter parsed by Smalltalk UI helpers (**guess** on exact callers — verify in Phase 4/5).
  - `~` (e.g. `KOJIN10.IM[8149]` `'あれ？~空いている枠がないぞ'`): wait/line marker (**guess** — verify in Phase 4/5).

## Non-Text Exclusions (DO NOT TRANSLATE)

1. `KOJIN10.IM` `String` objects referenced by Class `instanceVariables` arrays (79+ objects).
2. `KOJIN10.IM` `Symbol` objects used as method selectors, class names, or internal state/dictionary keys.
3. `KOJIN10.IM` `String[2520]` = `'、。」）？'` (kinsoku line-break table — update deliberately if changing wrapping, never translate as prose).
4. `KOJIN10.IM` file/asset name strings (`'kojin11.dat'`, `'A8X16RK.FN'`, `'COMMON'`, `'SHOP1'`, `'OH_11.T_'`, etc.).
5. `PL_13.T_` (BG/FG macro blocks) and command arguments (`#BG:`, `#FG:`, `#BGM:`, `#FG2:`, etc.) inside `.T_` blocks.
6. `BM_11.T_`, `SE_11.T_`, `XA_11..21.T_` (unreferenced debug sound-test tables).

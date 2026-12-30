# Text Encoding, Script Format, Control Codes, and Ranges

## Complete Text Inventory (**verified** across all disc files)

| Source | Location | Encoding | Scope / Count |
|---|---|---|---|
| **Scenario & UI** | 44 active `.T_` files in `KOJIN11.DAT` | 13,862 blocks, 1,091,897 bytes after PLZ. Six pupil routes, two girlfriend routes and Player. Includes 30 names in `PL_13`. |
| **Unused scripts** | `BM_11`, `SE_11`, `XA_11..21` | 12,208 blocks, absent from all nine class tables. Four commands in `SE_11` have selectors 303..306. Another 19 files are empty. |
| **Smalltalk Strings** | `KOJIN10.IM`, class 10, raw bytes | 746 objects, 277 with non-ASCII text. 136 display candidates after removing instance variables, parser strings and numeric comparison data. The extra class 10 entry counted during recon is a compiled method. |
| **Smalltalk Symbols** | `KOJIN10.IM`, class 380, raw bytes | 3,304 objects, 1,771 with non-ASCII text. 467 outside method selectors and class names. 484 extracted symbols including shared selectors after the zType audit. |
| **Disc errors** | `SLPS_013.54`, file `0x45ECC..0x45F4F`, RAM `0x801F16CC..0x801F174F` | Five NUL-terminated CP932 strings on word boundaries. Final text ends at file byte `0x45F4B` inclusive, followed by four zero bytes. |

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
  - `msgShow:` (method 7636) copies the message and replaces `/` (Character 97) with LF (Character 60). In `quizAns:` (7915), `/` becomes LF and `~` becomes a space (Character 82). Don't generalize that rule to IM[8149], which goes through `addString:`. Verify its tilde on the marker build.

## Non-Text Exclusions (DO NOT TRANSLATE)

1. Class instance variable names (115 non-ASCII Strings).
2. Class names, state keys, selector-only references and the expansion dictionary. Keep lookup identities intact even where a display label is needed.
3. `KOJIN10.IM` `String[2520]` = `'、。」）？'` (kinsoku line-break table — update deliberately if changing wrapping, never translate as prose).
4. `KOJIN10.IM` file/asset name strings (`'kojin11.dat'`, `'A8X16RK.FN'`, `'COMMON'`, `'SHOP1'`, `'OH_11.T_'`, etc.).
5. Command-only blocks and command parameters except for `girlName:` and `parentName:`. In particular, `ZIC:`, `ZEN:` and `ZKL:` pass their Japanese arguments through `asSymbol` and `zMap indexOf:` in methods 5713, 5715 and 5716. Arrows in stat commands are numbers for `asInteger`.
6. `BM_11.T_`, `SE_11.T_`, `XA_11..21.T_` (unreferenced debug sound-test tables).

## Reproducing the extraction

Run `python -X utf8 tools/extract.py` at the repo root. It verifies the dump and creates missing JSON files only. Run `python -X utf8 -m pytest -q tests/test_extract.py` to compare the checked-in Japanese to the original. The tests check the hashes of the unpacked files as well as the disc, then reconstruct the complete decompressed banks, IM and EXE error region. They also parse and rebuild unused banks without dispatching their commands.

Each class's slot 13 lists associations of exclusive upper limit to filename. `Source.viewer[filename]` gives the route number, first ID and exclusive limit. Add the zero-based block number to the first ID to get `VIEW_FROM`. For example, `OH_12_0000` is Haruka 339. Every table span matches the offset count, including zero-length blocks.

### Script format

- Each bank has one row per block. The ID ends in the zero-based decimal block number. `ptr` is the original decompressed block offset. Nameplate rows carry an additional `_cN` suffix and point at the argument bytes. IM pointers are object indices. EXE pointers are file offsets.
- Use `jp` for reconstruction and `en` for English. `rebuild_bank(..., lang='en')` falls back to Japanese for empty translations. `max` is a byte budget where known. Nameplates have 15 packed bytes in short form. Extended lengths need testing in the VM. The 36 result templates across PL_14 and PL_15 expand to exactly 280 bytes each. Measure the actual boxes and field positions in phase 5.
- `notes` lists selectors in command-index order separated by pipes. `{cmdN}` uses decimal N. `{call:XX}` and `{var:XX}` use hex. Only `{sep}` is a zero-byte hint for Japanese dictionary encoding. Omit it from English. Raw strings use `{nl}`, `{clear}`, `{bs}`, `{tab}` and `{cr}`. Both codecs are generated from objects 317 and 5373 using `tools/tbl.py`.
- The 984 quiz rows keep their initial A/B/C code in `prefix`. Preserve the three `!` separators and answer order. The 38 film titles in PL_19 keep five leading metadata characters in `prefix`. Encode the prefix with the text. Spaces in both fields matter.
- The 2,939 data rows comprise 1,479 empty blocks, 1,412 command-only blocks and the 48 name-entry tables in PL_11[5..52]. Handle those tables in the keyboard patch. PL_11[53..54] holds calendar grids. PL_13[27..35,42..62] holds names even though the same bank contains graphics commands.

### Smalltalk reference audit

`python -X utf8 tools/extract.py --audit` prints all 4,050 strings and symbols, classification and incoming object:slot references, omitting the ubiquitous intern arrays 2500 and 9749. A method reference records whether the bytecode pushes that literal as a value. IM.json abbreviates long reference lists. See `tools/st_refs.py` for table membership and specific literal slots checked.

The marker gate verifies labels on the profile and score screens. Object 5206 (家庭教師代) is pushed in showInfo and sent in method 8128. Object 5152 (デート回数) is pushed in both showInfo and ScR:. The eight name symbols also expand dictionary codes. Keep the dictionary expansions independent of display changes.

Method 7799 selects conversation labels by zType and then sends the chosen selector with perform:. Read each zMap with the next object's parallel byte array. Types 200 to 207, 209 and 210 identify 138 distinct topic symbols, including 4502 and 5072 which lack question marks. The marker image leaves these symbols intact. Method 9479 looks up the display strings after unwrapping Association keys, before asString. The result still refers to the original option index. See [the marker notes](markers.md) for the other shared references and the limits of the test.

An unmasked scan for CP932 kana runs and full names across archive streams, other IM bodies and the EXE found hits in scenario text, BG/SP graphics data and the known EXE messages. All seven EXE kana runs fell inside the error region. Static coverage cannot prove which labels are actually drawn, detect every code-built string, or read lettering in pixels. The marker tour and graphics survey cover those separately.

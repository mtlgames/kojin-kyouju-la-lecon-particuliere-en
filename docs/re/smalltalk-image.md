# `'Play'` Smalltalk Virtual Image (`KOJIN10.IM`)

All game logic, state, menus, schedule/status UI, character classes, and dialogue dispatch live in `KOJIN10.IM` (462,440 bytes = `0x70E68`), executed by the Smalltalk VM in `SLPS_013.54`.

## `PstI` File Format (**verified** from loader `0x801E6C60..0x801E7220` + CRC32 match)

### Header (`0x000..0x0FF`, 256 bytes)
| Offset | Type | Value | Meaning |
|---:|---|---|---|
| `0x00` | `char[4]` | `"PstI"` | Magic (`0x49747350`) + ASCII banner `"This is 'Play' Smalltalk Virtual Image.\nDo not dump this file.\nAre you sure?\n"` |
| `0x74..0x7B` | `uint32[2]` | `0, 0` | Checked `== 0` (`0x801E6CF8..0x801E6D14`) |
| `0x80` | `uint32` | `0x000000F1` | VM version (checked `== *(0x801F5678)` = `0xF1`) |
| `0x84` | `uint32` | `0xB1042C81` | **CRC32 checksum** (`0x801F1588`, table at `0x801F51F0`, init `0xFFFFFFFF`, no final XOR) over header (with `0x84..0x87` zeroed) + Object Table + Region 1 + Region 2 (`im[0x100:]`). **Verified**: matches `0xB1042C81`. |
| `0x88, 0x8C, 0x98` | `uint32` | `4, 4, 4` | Word/alignment sizes (checked `== 4`) |
| `0x94` | `uint32` | `0x00070E68` | Total file size |
| `0x9C` | `uint32` | `0x00010000` | Object Table RAM base (`oop` of entry 0) |
| `0xA0` | `uint32` | `0x0000261C` | Object Table entry count (`9,756` entries × 8 B = `0x130E0` B) |
| `0xA4` | `uint32` | `0x0005DC88` | Total Object Memory size (`0x20B8 + 0x5BBD0`) |
| `0xAC, 0xB0` | `uint32` | `0x000001D3` | Split index (`467`): entries `0..466` relocate against Region 1 |
| `0xB4` | `uint32` | `0x00002449` | Count 2 (`9,289`): entries `467..9755` relocate against Region 2 |
| `0xBC` | `uint32` | `0x000020B8` | Region 1 byte size (`0x131E0..0x15298`) |
| `0xC4` | `uint32` | `0x0005BBD0` | Region 2 byte size (`0x15298..0x70E68`) |
| `0xC8` | `uint32` | `0x00000100` | File offset of Object Table |
| `0xCC, 0xD0` | `uint32` | `0x000131E0` | File offset of Region 1 |
| `0xD4, 0xD8` | `uint32` | `0x00015298` | File offset of Region 2 |

### Object Table (`0x00100..0x131DF`, 9,756 × 8 bytes)
An object's `oop` is `0x00010000 + idx * 8` (bit 0 = 0; odd `oop`s are 31-bit signed `SmallInteger` = `oop >> 1`).
Special indices: `idx=1` (`0x10008`) = `nil`, `idx=2` (`0x10010`) = `true`, `idx=3` (`0x10018`) = `false`.

Each 8-byte entry (`<IBBH`):
- `+0x00` (`uint32 val`):
  - If `b4 == 0`: empty object.
  - If `b4 == 1`: **inline 1-word object** (`val` itself holds the 1..4 bytes directly, NOT relocated!).
  - If `b4 >= 2`: byte offset into Region 1 (`idx < 467`) or Region 2 (`idx >= 467`). Loader adds region RAM base at `0x801E7084..0x801E70FC`.
- `+0x04` (`uint8 b4`): size in 32-bit words; if `0xFF`, actual word count is stored as `uint32` immediately before the object body (`*(off - 4)`).
- `+0x05` (`uint8 b5`):
  - Bits `0..1`: unused trailing pad bytes (`byte_length = words * 4 - (b5 & 3)`).
  - Bit 6 (`0x40`): pointer object (contains `oop` slots rather than raw bytes).
  - Bit 7 (`0x80`): `CompiledMethod` (header 4 bytes: `b2` = literal count, followed by `b2` `oop` literals, then bytecodes; `cls` field stores primitive ID `0` if none).
- `+0x06` (`uint16 cls`): class index (or primitive ID for `CompiledMethod`):
  - `0x000A`: `String` (747 objects)
  - `0x000B`: `Array`
  - `0x0176`: `Association` (`key`, `value`)
  - `0x017C`: `Symbol` (3,304 objects — interned; compared by pointer identity `==`!)
  - `0x017D`: `UniqueString`
  - `0x0183`: `ByteArray`

### Repacking Notes (**verified** from loader)
- `tools/psti.py` reconstructs both regions in object index order. On this dump the bodies and extended word counts occupy each region consecutively with no gaps. Unused bytes in the last word can be nonzero. Preserve them and the value field of empty entries for byte identity. `psti.unpack(blob).pack({index: new_bytes})` updates body locations, the split-region offsets and sizes, and the CRC without changing object indices. Tested with inline, empty, ordinary and extended bodies.
- Growing `String` or `Symbol` objects in `KOJIN10.IM` is clean and safe: append new 4-byte-aligned object bodies to Region 2 (prepending a 4-byte word count if `words >= 0xFF`), update `val`/`b4`/`b5` in the Object Table entry (keeping the exact same `idx`/`oop` so all `==` references remain valid!), update header `0x94` (file size), `0xA4` (total mem), `0xC4` (Region 2 size), and recompute CRC32 at `0x84`.
- **Caution on `Symbol`s**: if runtime code ever hashes/interns a translated `Symbol` via `String>>#asSymbol`, its bucket in `SymbolTable`/`OtherSymbolTable` would need updating; however, display `Symbol`s referenced as literal oops are compared by `==` and printed via their bytes directly. Verify during Phase 5 marker build whether any display `Symbol` is looked up by string content.

## Primitive Table & Key VM Entry Points (**verified** at `0x801F17B4`)

In class `methods` arrays, pure-primitive methods are stored directly as `SmallInteger` oops (`(val >> 1) & 0xFFF` = primitive ID, with high tags `0x1xxx`/`0x3xxx`/`0x20003xxx`). The VM dispatches `prim_id` via `*(0x801F17B4 + prim_id * 4)`:

| Prim ID | MIPS Addr | Smalltalk Selector | Role |
|---:|---|---|---|
| `0x09E` | `0x801ECDF8` | `Character>>#mbLength` | Multibyte byte length (table `Obj[317]`) |
| `0x0AB` | `0x801EEC5C` | `String>>#characterCount` | Multibyte character count |
| `0x0BF` | `0x801BA888` | `String class>>#unpackText:selectors:encodedBy:from:to:` | `.T_` block unpacker |
| `0x0C1` | `0x801B5834` | `PsxCompressedData>>#expandSize` | Read `PLZ` uncompressed size |
| `0x0C2` | `0x801B5964` | `PsxCompressedData>>#expandTo:` | Decompress `PLZ` |
| `0x0CC` | `0x801B5E08` | `PsxCompressedData>>#separateAdditional` | Split concatenated `PLZ` streams (`.SP`) |
| `0x109` | `0x801B855C` | `PsxFontWindow class>>#newAt:extent:` | Create text window |
| `0x10A` | `0x801B8FB0` | `PsxFontWindow>>#clear:extent:` | Clear cell rect |
| `0x10B` | `0x801B9118` | `PsxFontWindow>>#copy:extent:to:clear:` | Scroll/copy cells |
| `0x10C` | `0x801B94A8` | `PsxFontWindow>>#at:put:color:from:to:` | Draw string → calls `0x801ADD80` |
| `0x10F` | `0x801B8BB8` | `PsxSpriteData>>#import:` | Load `Ptx` sprite bank |
| `0x111` | `0x801B763C` | `PsxSystem>>#loadTextureImage:` | Upload `PTI\x1a` to VRAM (`LoadImage`) |

## External `.T_` Script Dispatch & Debug Tool Leads (**verified** in `KOJIN10.IM`)

- Character classes (`#遥のクラス`, `#菜々子のクラス`, `#有希のクラス`, `#沙絵のクラス`, `#麗美のクラス`, `#ちひろのクラス`, `#由美子のクラス`, `#亜弓のクラス`, `#プレイヤーのクラス`) map event selectors directly to `SmallInteger` values `0x20xxx` (`131,072+`), which identify external `.T_` script blocks (e.g., `#菜々子のクラス >> #クリスマスイブ` = `0x20663`, `#プレイヤーのクラス >> #一日自宅療養` = `0x20A11`).
- Built-in debug/test infrastructure exists in `KOJIN10.IM` (huge head start for Phase 2):
  - Global `Assoc(#TestEnable -> true)` (used by `#プレイヤーのクラス >> #Agr:`, etc.)
  - `#DebugWindow`, `#InfoWindow`, `#testPrintSt`, `#msgTest:if:then:if:then:`
  - Event methods can be invoked directly by selector or `.T_` block ID from a Phase 2 debug hook.

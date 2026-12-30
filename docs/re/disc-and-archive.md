# Disc, Executable, Archive (`Pcfl`), and Compression (`PLZ`)

No prior English or foreign-language fan patches or public RE tools were found (web search 2026-12-31).

## Disc Layout (**verified** via `dumpsxiso` / `work/disc/layout.xml`)

Publisher/developer: `MAINICHI COMMUNICATIONS INC. / SCIO / STINGRAY` (1998-02-16).

| File | Size (bytes) | Role |
|---|---:|---|
| `SYSTEM.CNF` | 68 | `BOOT = cdrom:\SLPS_013.54;1`, `TCB = 4`, `EVENT = 16`, `STACK = 801AC000` |
| `SLPS_013.54` | 303,104 | PS-X EXE: `'Play' Smalltalk` VM + PS1 I/O, `Pcfl`, `PLZ`, GPU/font engine |
| `KOJIN10.IM` | 462,440 | `PstI` Smalltalk Virtual Image (all game logic, classes, UI strings & symbols) |
| `KOJIN11.DAT` | 102,961,152 | `Pcfl` archive (1,917 entries: `.SP`, `.BG`, `.T_`, `.SEQ`, `.VH`, `.VB`, `.FN`, `.BI`) |
| `VOICES.XA` | 561,910,784 | Interleaved XA-ADPCM voice tracks (Mode 2 Form 2) |
| `OPENING.STR` | 33,993,472 | Opening FMV (MDEC 320×240 @ 15 fps + 37800 Hz stereo XA audio, 14,552 sectors) |
| `license_data.dat` | 28,032 | PS1 disc license sectors |

## `SLPS_013.54` Header & Memory Map (**verified** from PS-X EXE header & disassembly)

- **Header (`0x000..0x7FF`)**: `PS-X EXE`, `PC0 = 0x801D3350`, `T_ADDR = 0x801AC000`, `T_SIZE = 0x49800` (`0x801AC000..0x801F5800`), `S_ADDR = 0x801FFFF0`. File offset `off >= 0x800` maps to RAM `0x801AC000 + (off - 0x800)` (for `armips`: `.open FILE, 0x801AB800`).
- **Smalltalk VM heap / image load area**: `0x80010000` upward (Object Table loaded at `0x00010000` / KSEG0 `0x80010000`; Object Memory allocated downward from VM heap top below `SLPS_013.54` at `0x801AC000` — **verified** in `0x801E6D4C..0x801E6EA8`, where `0x801FAE00` stores heap upper bound).
- **VM scratchpad globals**: `0x1F800200..0x1F8003FF` (`0x1F800260` = GPU/font engine state pointer; `0x1F800330` = Smalltalk process list head).
- **Free-space candidates inside `SLPS_013.54`** (**guess** — zero runs ≥ 128 B; must be verified with `disasm.py xref` + write-watch before use):
  - `0x801F2CD4..0x801F2D55` (129 B)
  - `0x801F3479..0x801F44E4` (4,203 B)
  - `0x801F4810..0x801F4C25` (1,045 B)
  - `0x801F5151..0x801F51E0` (143 B)
  - `0x801F5679..0x801F5800` (391 B, tail of EXE image; note `0x801F5678` holds VM version byte `0xF1`!)
  - Note: `0x801F5800..0x801FFFF0` (`0xA7F0` B) is BSS + stack (e.g. `0x801F87C0`, `0x801FAE00` are live BSS globals) — NOT free without profiling.
  - Because `KOJIN10.IM` and `KOJIN11.DAT` are dynamically sized files on disc, text/graphics edits do **not** require fixed-size in-place packing in the EXE.

## `Pcfl` Archive Format (`KOJIN11.DAT`) (**verified** from `0x801B2350..0x801B2814` + full parse)

### Header (`0x000..0x10F`, 272 bytes)
| Offset | Type | Value in `KOJIN11.DAT` | Meaning |
|---:|---|---|---|
| `0x00` | `char[4]` | `"Pcfl"` | Magic (`0x6C666350`) |
| `0x04` | `uint16` | `1917` (`0x077D`) | Entry count |
| `0x06` | `uint16` | `2048` (`0x0800`) | Sector size (checked `== 0x800` at `0x801B23BC`) |
| `0x08` | `uint32` | `0x0028B321` | **Checksum**: unsigned 32-bit byte sum of `data[0 : 0x110 + count * 14]` with bytes `0x08..0x0B` zeroed (`0x801B2410..0x801B243C`). **Verified**: matches `0x0028B321`. |
| `0x0C` | `uint32` | `0` | Reserved |
| `0x10` | `uint8[256]` | lookup table | Case-insensitive ASCII → base-40 code (`0x00`=' ', `0x01..0x0A`='0'..'9', `0x0B..0x24`='A'..'Z'/'a'..'z', `0x25`='/'/'\\', `0x26`='_', `0x27`='.', `0xFF`=invalid). |

### Directory Table (`0x110 .. 0x110 + count * 14`, ends `0x69E6`, 14 sectors total)
Each entry is **14 bytes** (`<HHHHHHBB`):
- `+0x00..0x07`: `uint16 w[4]` — 12-char filename encoded in MSB-first radix-40 (`w = c0*1600 + c1*40 + c2`), space-padded (`0x00`) on the right. **Entries MUST be sorted ascending by `(w0, w1, w2, w3)`** because lookup (`0x801B25CC..0x801B26E0`) uses binary search.
- `+0x08`: `uint16 sector_lo`, `+0x0C`: `uint8 sector_hi` → `sector = sector_lo | (sector_hi << 16)` (offset = `sector * 2048`).
- `+0x0A`: `uint16 size_lo`, `+0x0D`: `uint8 size_hi` → `size = size_lo | (size_hi << 16)` (0..16 MiB).

### Contents Summary (1,917 entries; total 50,274 sectors = 102,961,152 B)
- `.SP`: 969 (sprite packs: concatenated `PLZ` streams, `Ptx` + `PTI` CLUT + `PTI` pixels)
- `.BG`: 810 (backgrounds: single `PLZ` → `PTI` 512×240 16-bit RGB555; note `D_02A_*.BG` and `D_02B_*.BG` intentionally alias the same sectors)
- `.T_`: 76 (57 non-empty, 19 zero-byte; `PLZ` → big-endian uint16 offset table + packed dialogue/command blocks)
- `.SEQ`: 56 (PS1 MIDI BGM sequences, `PLZ`)
- `.VH`: 2 (`SPX.VH`, `ED_VAB.VH`, `PLZ`), `.VB`: 2 (`SPX.VB`, `ED_VAB.VB`, raw uncompressed — the only 2 non-`PLZ` files)
- `.FN`: 1 (`A8X16RK.FN`, `PLZ` → `PTI` 8×16 1bpp ANK font)
- `.BI`: 1 (`SVICONS.BI`, `PLZ` → 9 memory card icons)

## `PLZ\x1a` Compression (**verified** from `0x801B57FC..0x801B5B40`, `0x801F10A8..0x801F1588`, and 1,896/1,896 files decompressed with 0 errors)

### Header (`0x18` = 24 bytes)
| Offset | Type | Meaning |
|---:|---|---|
| `0x00` | `char[4]` | `"PLZ\x1a"` (`0x1A5A4C50`) |
| `0x04` | `uint32` | Non-checked tag/timestamp/hash (**guess**; never read by `SLPS_013.54` decompressor) |
| `0x08` | `uint8` | Compression mode `0..4` (dispatched via `0x801F1C20`) |
| `0x09` | `uint8[3]` | `FF 55 AA` (verified alongside mode byte at `0x801B5810`: `(word8 & 0xFFFFFF00) == 0xAA55FF00`) |
| `0x0C` | `uint32` | Uncompressed size in bytes |
| `0x10` | `uint32` | Compressed payload size (excluding the 24-byte header); used by `#separateAdditional` (`0x801B5F08`) to find the next stream at `(cur + 0x18 + comp_len + 3) & ~3` |
| `0x14` | `uint32` | Maximum of bytes already decoded plus bytes still to read from the payload at any token boundary, including EOF. Equals raw size for mode 0. Verified across all 3,835 streams. |

### Stream Format
- **Mode 0**: raw uncompressed copy (`memcpy` of `out_size` bytes from `+0x18`). Very handy for fast prototyping and guaranteed roundtrip!
- **Modes 1–4** (`0x801F10A8`, `0x801F11E0`, `0x801F1318`, `0x801F1450`): delta-coded literals + LZ77 back-references with `dbits = 9 + mode` (`10, 11, 12, 13` distance bits):
  1. Emit first byte literally: `out[0] = *src++`.
  2. Loop reading tag `b = *src++`:
     - `b & 0x80` (2-byte short match): `b2 = *src++`, `dist = (((b << 8) | b2) & ((1 << dbits) - 1)) + 1`, `len = ((b >> (dbits - 8)) & ((1 << (15 - dbits)) - 1)) + 2`. Copy `len` bytes from `out - dist` (overlapping allowed).
     - `b & 0x40` (3-byte long match): `a0 = *src++; v1 = *src++`, `dist = (((a0 << 8) | v1) & ((1 << dbits) - 1)) + 1`, `len = ((((b << 8) | a0) >> (dbits - 8)) & ((1 << (22 - dbits)) - 1)) + (1 << (15 - dbits)) + 2`. Copy `len` bytes from `out - dist`.
     - `b == 0x3F` (escaped delta / EOF): `d = *src++`. If `d == 0`, return `len(out)`. Else emit `(out[-1] + d) & 0xFF`.
     - `0x00 <= b <= 0x3E` (short delta): emit `(out[-1] + b - 0x1F) & 0xFF`.
- **Multi-stream files (`.SP`)**: multiple `PLZ\x1a` blocks concatenated at 4-byte-aligned offsets (`#separateAdditional` at `0x801B5E08`).

## Rebuilding (verified by `tests/test_identity.py`)

`pcfl.unpack(blob).files` maps names to packed bytes. Use `plz.unpack(data, aligned=True)` for sprites, including final zero padding. `COMMON.SP` has four streams and the other 968 sprite packs have three each. For other compressed files use `plz.unpack(data)[0]`.

`Archive.rebuild({filename: {stream_index: new_bytes}})` decodes and re-encodes every stream. Unchanged streams retain their original LZ match positions, lengths and distances. The writer regenerates delta literals, match codes, EOF, sizes and the buffer hint. Changed streams use greedy longest-nearest matches in their original mode and fall back to raw mode if compression saves no space.

`Archive.pack` takes already packed replacements. It preserves physical file order, assigns empty entries the next file's sector, keeps aliases together while their contents match, then sorts the directory by encoded name and recalculates its checksum.

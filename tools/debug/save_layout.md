# PS1 Memory Card Save Layout (`BISLPS-01354*`)
#
# Verified from `KOJIN10.IM` (`Tutor>>composeSave`/`loadComposed:`, `Player>>save:`,
# `KojinHuman>>save:`, `Girl>>save:`, `Pupil>>save:`, `GF>>save:`, `Player>>writeMcrdBlock:...`)
# and `SLPS_013.54` (`0x801BBCBC..0x801BBD00`, `0x801F1588` CRC32), plus live roundtrip load on
# PCSX-Redux (`tools/debug/save.py`).

## Memory Card Block Structure (1 block = 8,192 bytes = 64 × 128-byte frames)

- **Directory entry (Block 0, Frame `blk`, 128 bytes)**:
  - `+0x00`: `0x51` (in-use single-block file)
  - `+0x0A..0x1D`: ASCII filename `BISLPS-013541` (slot 1), `BISLPS-013540` (system file), etc.
  - `+0x7F`: standard PS1 frame XOR checksum (`XOR` of bytes `0x00..0x7E`).
- **Save Block (`blk * 0x2000`, 8,192 bytes)**:
  - **`+0x000..0x1FF` (Frames 0..3, 512 B, `crc: false`)**: PS1 SC header
    - `+0x00..0x03`: `'S' 'C' 0x11 0x01`
    - `+0x04..0x43`: 64-byte Shift-JIS title (`個人教授　１：　４月　６日　<family><given>`, padded with `\u3000`)
    - `+0x44..0x5F`: 28 bytes zero
    - `+0x60..0x1FF`: 416 bytes CLUT + 16×16 icon from `SVICONS.BI`
  - **`+0x200..0xDFF` (Frames 4..27, 3,072 B, `crc: true`)**: Primary copy
    - `+0x00..0x03`: `uint32` CRC32 (IEEE 802.3 reversed poly `0xEDB88320`, table `0x801F51F0`, init `0xFFFFFFFF`, no final XOR) computed over `\x00\x00\x00\x00 + chunk[4 : 6 + plen]`
    - `+0x04..0x05`: `uint16` `plen` (byte length of `Tutor composeSave` payload)
    - `+0x06..0x06+plen-1`: `Tutor composeSave` payload
  - **`+0xE00..0x19FF` (Frames 28..51, 3,072 B, `crc: true`)**: Identical mirror/backup copy

## `Tutor composeSave` Payload Layout (`2,735+` bytes)

All multi-byte integers are little-endian (`short` = signed 16-bit; `int` = 29-bit signed two's complement stored in 32-bit; `val` = 1-byte 0-based index into `Obj[5311]`, where `0=nil`, `1=false`, `2=true`, `3..6=blood`, `7=#デート`, `8=#家庭教師`, `9..=universities/etc.`).

1. **Header (9 bytes)**: `[0x00, 0x09, 0x07]` version + 6 zero bytes.
2. **6 Pupils** in `人物群` (`Obj[6042]`) order (`Haruka`, `Nanako`, `Yuuki`, `Sae`, `Remi`, `Chihiro`):
   - `KojinHuman>>save:` (5 B): `すっぽかし(val)`, `先輩ヘルプ(i32)`
   - `Girl>>save:` (51 B + `dCount`): `誕生日(val)`, `金出した(val)`, `デート可(val)`, `前振り(i32)`, `tCalled(i32)`, `最終デート日(i32)`, `デート回数(i32)`, `デート費用総額(i32)`, `7×i32 zero (28 B)`, `dCount` (`16,16,16,14,16,16` B)
   - `Pupil>>save:` (70 B + `zCalled` + `deviations`):
     - `ラブラブ度`, `友好度`, `信頼度`, `保護者信頼度`, `国語`, `英語`, `数学`, `社会`, `理科` (9 × `i16` = 18 B)
     - `志望校(val)`, `ヤマはった(val)`, `着任回数(u8)`, `家庭教師状態(val; 1=false=actively teaching)`, `枠(u8)`, `枠2(u8)`, `バイト初(val)`, `クビ情報(i32)`, `キャンセル(u8)`, `さぼり(u8)`, `保護者電話(val)`, `依頼状態(u8)`, `家庭教師回数(i32)`, `貢ぎ総額(i32)`, `バイト代総額(i32)`, `6×i32 zero (24 B)`, `合格(val)` (52 B)
     - `zCalled` (`81,79,55,68,71,74` B), `deviations` (`45` B each)
   - Subclass `save:` tail (`4, 3, 3, 3, 2, 1` B respectively)
3. **2 Girlfriends** (`Yumiko`, `Ayumi`):
   - `KojinHuman>>save:` (5 B) + `Girl>>save:` (51 B + 16 B `dCount`)
   - `GF>>save:` (44 B): `傷心度(i16)`, `今彼女(val)`, `告白(val)`, `さらば日(i32)`, `遊んだ回数(i32)`, `8×i32 zero (32 B)`
4. **Player (`Obj[6336]`)**:
   - `KojinHuman>>save:` (5 B) + `誕生日(i32)`, `サークル(val)`, `大学(val)`, `血液型(val)` (7 B)
   - `魅力`, `誘われ度`, `疲労度`, `疲労度下限`, `サークル出席数` (5 × `i16` = 10 B)
   - `所持金` (`i32` = 4 B)
   - `国語`, `数学`, `英語`, `社会`, `理科` (5 × `i16` = 10 B)
   - `gf==Ayumi(val)`, `同サークル(val)`, `先輩回数(u8)`, `先輩宿泊(u8)`, `健康(val)`, `病気回数(u8)`, `合コン回数(u8)`, `合コン週(u8)`, `街ぶら回数(i16)`, `コンビニ初(val)`, `友人回数(i32)`, `講義情報(28 B)`, `8×i32 zero (32 B)` (75 B)
   - `saveName:`: `len_given(u8) + given_bytes + len_family(u8) + family_bytes` (Shift-JIS / ASCII)
   - `saveSchedule:` × 2 (usual + this week): `7` days × (`6` slots + 6 `val` bytes) = 50 B each
   - `saveItems:`: 89 items × (`stock(i16)` + 6 B extra array) = 712 B, then `n_held(u8) + item_ids[n_held]`
   - `DATE` (`i32` = 4 B, March-1 Gregorian day count; `729428` = `1997-04-06`)

## Usage

```powershell
python -X utf8 tools/debug/save.py inspect work/saves/base.mcd
python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/test_rich.mcd `
    --money 999999 --date 1997-10-15 --family 真鍋 --given 学 --love 100 --scores 900 --items 1,2,3
```

# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract is next. The phase 3 identity build passed on 2026-12-31.
- **Done:**
  - Phase 0 (Setup): repo wired (`tools/skill.py`, hooks, `rom.sha1`), tools fetched (PCSX-Redux qa-3, armips, xdelta3, mkpsxiso 2.30), `tools/disc.py` unpacks/repacks byte-identical (`tests/test_identity.py`), emulator selfcheck passes on OpenBIOS.
  - Phase 1 (Research and recon): all subsystems reverse-engineered and documented in `docs/re/` (`disc-and-archive.md`, `smalltalk-image.md`, `text.md`, `font-and-rendering.md`, `graphics.md`):
    - `KOJIN11.DAT` (`Pcfl` archive, 1,917 entries, sorted MSB radix-40 names, verified byte-sum checksum `0x0028B321`) and `PLZ\x1a` compression (modes 0–4, 1,896/1,896 files decompressed with 0 errors; `.SP` uses 4-byte-aligned concatenated streams).
    - `KOJIN10.IM` (`PstI` Smalltalk Virtual Image, 9,756 OT entries, verified CRC32 `0xB1042C81`, primitive table at `0x801F17B4`).
    - Text: 44 active `.T_` files (13,872 blocks; `unpackText` at `0x801BA888`, `encodedBy` `Obj[5373]`, 302-entry `CvSelectorsMap` `Obj[9717]`), `KOJIN10.IM` `String` (`0x000A`) & display-used `Symbol` (`0x017C`) objects, and 5 Shift-JIS disc error strings in `SLPS_013.54` (`0x801F16CC..0x801F174B`).
    - Font: `A8X16RK.FN` already has full printable ASCII `0x21..0x7E` in clean 8×16 bitmaps, rendered natively as 1-cell half-width alongside 2-cell BIOS Shift-JIS on a 64×16 grid (`#メッセージ桁数 = 54`).
    - Graphics survey (`docs/re/graphics.md`): 32 active `.SP` files in scope (`SHOP1/5/6/7/9`, `STAT1..6`, `ALT4..14`, `PAGE1..8`, `COMMON.SP`); `SHOP8.SP` confirmed 0 references in `KOJIN10.IM`; main title logo (`LOGO*.BG`) kept Japanese per D5; `SHOP2..4.SP`, `SVICONS.BI`, `*_EP_*.BG`, and demo leftovers (`DEMOBG`/`DEMOBACK`/`LOGO_NOT`) triaged.
  - Phase 2 (Debug tool):
    - Cold-boot warp tool (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`): reaches all **50 scenes** (title, options with unlocked omake, screen adjust, omake + all 5 submenus, name entry, prologue, weekly schedule, all 6 pupil status screens `STAT1..6` + personal info card `showInfo`, all 3 shops `SHOP5/6`, karaoke `SHOP7`, car rental, subject select, choice menu, save/load screens, dialogue across all 6 pupils + 2 GFs, all 11 monthly movie marquees `ALT4..14`, ending, epilogue results `PL_14.T_`, and credits `PAGE1..8.SP`) at full speed without `--debugger` via live Smalltalk OT-based RAM patching. Opt-in `GOD`, `NOENC`, `FAST`.
    - Save editor (`tools/debug/save.py`, `tools/debug/save_layout.md`, `tests/test_save.py`): verified exact 2,735-byte `Tutor>>composeSave` layout + mirrored IEEE-802.3 CRC32 (`0x801F1588`) + SC header title update; real game-written base save `work/saves/base.mcd` and edited test saves `work/saves/test_rich.mcd` / `work/saves/test_late.mcd` pass cold-boot `scene_states.py regen --sav-cases` (Title → Continue → Slot 1 → Schedule).
    - String viewer (`tools/debug/viewer.lua`): cold-boots and displays any range of `.T_` block IDs across all 9 character classes (`Haruka..Ayumi`, `Player`) through `Screen>>conversation:with:`, shooting every page on `MySTATOK` (`hitAnyKey`) and logging `TEXT <hex_id>` for `textcover.py`.
    - `scene_states.py regen` passed **52/52** (50 scenes + 2 edited saves), 0 misses, 0 duplicate pictures; states + proof shots in `work/states/`.
  - Phase 3 (Identity build) passed all 11 tests in `tests/test_identity.py`. `build.py` now rebuilds both the Smalltalk image and the archive, including all 3,835 PLZ streams. The unedited BIN matches the dump (SHA-1 `070ee165143235d0101596950bd8eeb87523600c`, built 2026-12-31 02:15:41 local). PCSX-Redux cold boot reached the Japanese title menu (`work/qa/smoke/final.png`). Edited containers have roundtrip tests. In-game testing of changed content starts with the marker build.
- **Next (phase 4 — Extract):**
  - Use `tools/pcfl.py`, `tools/plz.py` and `tools/psti.py` with the inventory in `docs/re/text.md`. Extract the 44 active script files, audit display references to Smalltalk strings and symbols, and include the five EXE messages. Prove byte roundtrips and range coverage, accounting for excluded commands and unused scripts.
- **Content note:** all-ages console dating sim (1998); the player is 2 years older than the pupils he tutors, who are high-school seniors. A 2019 Game*Spark review says nothing explicit happens. If the script has a scene that sexualises a pupil, flag it here instead of writing it up.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's GUI window (setup's last manual step); real SCPH-5500 BIOS compatibility on another emulator before release; `OPENING.STR` audio track (whether it has sung Japanese lyrics requiring subtitles).
- **Waiting on the user:** nothing.

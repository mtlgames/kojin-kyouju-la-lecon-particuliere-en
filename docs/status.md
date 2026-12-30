# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next; research and recon (phase 1) is done. Last build: the unedited disc, byte-identical to the dump (2026-12-31).
- **Done:**
  - Phase 0 (Setup): repo wired (`tools/skill.py`, hooks, `rom.sha1`), tools fetched (PCSX-Redux qa-3, armips, xdelta3, mkpsxiso 2.30), `tools/disc.py` unpacks/repacks byte-identical (`tests/test_identity.py`), emulator selfcheck passes on OpenBIOS.
  - Phase 1 (Research and recon): all subsystems reverse-engineered and documented in `docs/re/` (`disc-and-archive.md`, `smalltalk-image.md`, `text.md`, `font-and-rendering.md`, `graphics.md`):
    - `KOJIN11.DAT` (`Pcfl` archive, 1,917 entries, sorted MSB radix-40 names, verified byte-sum checksum `0x0028B321`) and `PLZ\x1a` compression (modes 0–4, 1,896/1,896 files decompressed with 0 errors; `.SP` uses 4-byte-aligned concatenated streams).
    - `KOJIN10.IM` (`PstI` Smalltalk Virtual Image, 9,756 OT entries, verified CRC32 `0xB1042C81`, primitive table at `0x801F17B4`).
    - Text: 44 active `.T_` files (13,872 blocks; `unpackText` at `0x801BA888`, `encodedBy` `Obj[5373]`, 302-entry `CvSelectorsMap` `Obj[9717]`), `KOJIN10.IM` `String` (`0x000A`) & display-used `Symbol` (`0x017C`) objects, and 5 Shift-JIS disc error strings in `SLPS_013.54` (`0x801F16CC..0x801F174B`).
    - Font: `A8X16RK.FN` already has full printable ASCII `0x21..0x7E` in clean 8×16 bitmaps, rendered natively as 1-cell half-width alongside 2-cell BIOS Shift-JIS on a 64×16 grid (`#メッセージ桁数 = 54`).
    - Graphics survey (`docs/re/graphics.md`): 33 `.SP` files in scope (`SHOP1/5/6/7/8/9`, `STAT1..6`, `ALT4..14`, `PAGE1..8`, `COMMON.SP`); main title logo (`LOGO*.BG`) kept Japanese per D5; `SHOP2..4.SP`, `SVICONS.BI`, `*_EP_*.BG`, and demo leftovers (`DEMOBG`/`DEMOBACK`/`LOGO_NOT`) triaged.
- **Next (phase 2 — Debug tool):**
  - Build the cold-boot warp tool (`tools/debug/scenes.tsv` + Lua/Smalltalk hook) so `scene_states.py regen` reaches title, options, extras/omake, name entry, schedule, status (`STAT1..6`), shop (`SHOP5/6`), karaoke (`SHOP7`), car rental (`SHOP8`), movie theater (`ALT4..14`), dialogue/events across routes, and endings/credits (`PAGE1..8`), plus a string viewer.
  - Strong leads in `KOJIN10.IM`: `Assoc(#TestEnable -> true)`, `#DebugWindow`, `#InfoWindow`, `#msgTest:if:then:if:then:`, `#epilogue`, and direct `.T_` event selectors (`0x20xxx`) on character classes.
- **Content note:** all-ages console dating sim (1998); the player is 2 years older than the pupils he tutors, who are high-school seniors. A 2019 Game*Spark review says nothing explicit happens. If the script has a scene that sexualises a pupil, flag it here instead of writing it up.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's GUI window (setup's last manual step); real SCPH-5500 BIOS compatibility on another emulator before release; `OPENING.STR` audio track (whether it has sung Japanese lyrics requiring subtitles).
- **Waiting on the user:** nothing.

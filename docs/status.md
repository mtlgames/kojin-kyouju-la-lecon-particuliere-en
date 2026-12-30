# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon is next; setup (phase 0) is done. Last build: the unedited disc, byte-identical to the dump (2026-12-31).
- **Done:**
  - Repo wired (hooks, `tools/skill.py`, `rom.sha1`), tools fetched: PCSX-Redux qa-3, armips, xdelta3, mkpsxiso 2.30.
  - `tools/disc.py` unpacks and repacks the disc; `tests/test_identity.py` (slow) proves an unedited pack is the dump, which is most of phase 3.
  - Emulator self-check passes on the original: boot, input, Lua. Guard canary blocked in the session.
- **Next (phase 1):**
  - The disc has 6 game files: `SLPS_013.54` (the VM, loads at 0x801AC000), `KOJIN10.IM` (462 KB, "'Play' Smalltalk Virtual Image"), `KOJIN11.DAT` (98 MB, starts with `Pcfl`), `VOICES.XA`, `OPENING.STR`, `SYSTEM.CNF`. Expect strings as Smalltalk objects in the image and scripts, graphics and the font in the DAT; none of this is checked yet.
  - The BIOS hang: the VM's process scheduler is around 0x801B1D80, process list head at scratchpad 0x1F800330.
  - New game from the title: down, circle, then the memory card prompts (circle through them) lead to name entry (kana / alphanumeric / symbol tabs). Message screens are 512x240 with a small font.
- **Content note:** all-ages console dating sim (1998); the player is 2 years older than the pupils he tutors, who are high-school seniors. A 2019 Game*Spark review says nothing explicit happens. If the script has a scene that sexualises a pupil, flag it here instead of writing it up.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's GUI window (setup's last manual step): this was an unattended run, only headless input is proven. The hang with a real SCPH-5500 BIOS is the original disc's too, so it is not a patch bug, but test the release on another emulator with a real BIOS before publishing.
- **Waiting on the user:** nothing.

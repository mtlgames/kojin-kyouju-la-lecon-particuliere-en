# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `platform-ps1.md` / `setup.md`: on PCSX-Redux qa-3 with `-fastboot`, the original disc of this game hangs on black with the SCPH-5500 BIOS (its VM idles in its process scheduler, VRAM stays all zero) but boots with the bundled OpenBIOS. When a clean dump boots black, try `--bios tools/pcsx/openbios.bin` before debugging the game. Without a `scph*.bin` in `tools/bios/`, every skill script falls back to OpenBIOS.
- `emulator-qa.md`: `emu.py --selfcheck` presses at frame 900, still inside this game's logos: `--frames 2000 --mash-key circle` passes.
- `setup.md`: run `doctor.py` and `pytest` one after the other: doctor drops a failing canary test into `tests/` for a moment, and a pytest beside it collects it.
- `pipeline.md` (Identity build) — PLZ's buffer hint can exceed decoded size plus two. Take the peak of decoded bytes plus unread payload across token boundaries. Smalltalk object padding can contain nonzero bytes.

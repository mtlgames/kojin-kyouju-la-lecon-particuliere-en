# Reverse-engineering notes

One file per subsystem (disc/archive, Smalltalk image, text, font/rendering, graphics). Every finding is marked with
its verification state:

- **verified** — proven by disassembly, checksum/CRC match, 100% decode/decompress test, or emulator observation.
- **guess** — inferred from patterns; promote to verified before code depends on it.

Addresses are for the dump in `rom.sha1` (`SLPS_013.54`, loaded at `0x801AC000`).

| File | Covers | State |
|---|---|---|
| [disc-and-archive.md](disc-and-archive.md) | Disc layout, `SLPS_013.54` header/RAM/free space, `Pcfl` (`KOJIN11.DAT`) archive, `PLZ\x1a` compression | verified |
| [smalltalk-image.md](smalltalk-image.md) | `PstI` (`KOJIN10.IM`) Smalltalk Virtual Image, Object Table, CRC32, primitives, `.T_` dispatch | verified |
| [text.md](text.md) | Text ranges (`.T_`, `KOJIN10.IM` String/Symbol, EXE), `.T_` binary/dictionary codec, control codes, limits | verified |
| [font-and-rendering.md](font-and-rendering.md) | `A8X16RK.FN` 8×16 font, BIOS `Krom2RawAdd`, `PsxFontWindow` 64×16 cell engine, wrapping | verified |
| [english-build.md](english-build.md) | Files the English build changes, engine patches, the boot lock in the archive open | verified |
| [markers.md](markers.md) | Diagnostic disc, display aliases, field limits and proof shots for translation | verified on representative marker windows |
| [graphics.md](graphics.md) | `PTI\x1a` / `Ptx` formats and full graphics-text survey (`.SP`, `.BG`, `SVICONS.BI`, `OPENING.STR`) | verified (survey complete; runtime re-check in phase 5/8) |

# English build

What `build.py` changes and what each change depends on. All **verified** unless marked.

## Files

`tools/english.py` returns three files. `tools/phase7_check.py` compares the built disc with the dump and fails on a
change to any other file.

| File | Change |
|---|---|
| `KOJIN10.IM` | translated strings and symbols (`tools/markers.py` `im_changes`), method patches (`tools/engine.py`) |
| `KOJIN11.DAT` | 44 script banks, the redrawn sprite sheets, the font's two quote glyphs |
| `SLPS_013.54` | five disc error messages, three instructions in the archive open (below) |

## Methods

Disassemble any method with `python -X utf8 tools/stdis.py <object>`; patch it with `tools/stpatch.py`. Each patch
asserts the bytes it replaces. The list is `engine.methods()`.

Send bytecodes: `0xD0..0xFF` hold the literal index in 4 bits, so only literals 0-15. Past that use `0x83 nn`
(`engine.send0`/`send1` do). `tests/test_engine.py` runs the patched card-title and name-entry methods in a small
interpreter.

## Text that rows do not cover

Objects `st_refs.py` keeps out of `script/` or marks as data, but the English build still has to change:

- `String>>asInteger` (5343) compares a weekday symbol's name with seven Japanese strings. They get the translated names (`english.WEEKDAYS`), or every date lands on Sunday.
- `#映画館` (3141) is both a `perform:` selector and the movie date's meeting place. `engine.meet_place` gives 5682 its own String and leaves the symbol alone.
- The full-width digit tables of `blockNoName:` and `留守電件数` become ASCII (`english.DIGITS`).

## New objects

A new pointer object (an array) needs flags `0x48`, the value of the game's own arrays, not `0x40`. With `0x40` the
topic-menu table booted black.

## Boot lock in the archive open

`SLPS_013.54` reads the `KOJIN11.DAT` directory (0x69E6 bytes) into a heap buffer at `0x801B22FC`, as two requests to
its CD queue: 13 sectors, then 0x1E6 bytes of the 14th. The heap starts after the object memory, so the buffer address
moves with the size of the translation. At some addresses (seen: `0x111C98`, `0x111C8C`, `0x111C80`) the second request
is handed to `libds` and its callback never runs: black screen, the VM looping in `initKojin` (object 6891).

The patch (`engine.program()`) allocates and reads 14 whole sectors in one request and accepts any positive length.

| File offset | Address | Before | After |
|---|---|---|---|
| `0x6B4C` | `0x801B234C` | `move a0,s1` | `addiu a0,zero,0x7000` |
| `0x6B88` | `0x801B2388` | `move a2,s1` | `addiu a2,zero,0x7000` |
| `0x6B8C` | `0x801B238C` | `beq v0,s1` | `bgtz v0` |

**Guess:** why the callback is lost. It was only seen on PCSX-Redux with OpenBIOS; the unmodified game never reached
those addresses in 26 layouts.

Every other file load uses the same queue. A boot smoke test of one build proves that build only, so after a change to
the queue or the memory layout sweep the layouts: add a spare object of 4, 8, 12 ... bytes to the image and smoke each.

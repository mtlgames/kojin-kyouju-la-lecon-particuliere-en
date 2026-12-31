# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `platform-ps1.md` / `setup.md`: on PCSX-Redux qa-3 with `-fastboot`, the original disc of this game hangs on black with the SCPH-5500 BIOS (its VM idles in its process scheduler, VRAM stays all zero) but boots with the bundled OpenBIOS. When a clean dump boots black, try `--bios tools/pcsx/openbios.bin` before debugging the game. Without a `scph*.bin` in `tools/bios/`, every skill script falls back to OpenBIOS.
- `emulator-qa.md`: `emu.py --selfcheck` presses at frame 900, still inside this game's logos: `--frames 2000 --mash-key circle` passes.
- `setup.md`: run `doctor.py` and `pytest` one after the other: doctor drops a failing canary test into `tests/` for a moment, and a pytest beside it collects it.
- `pipeline.md` (Identity build) — PLZ's buffer hint can exceed decoded size plus two. Take the peak of decoded bytes plus unread payload across token boundaries. Smalltalk object padding can contain nonzero bytes.
- `pipeline.md` (Extract) — A greedy table encoder can join adjacent literal characters into a dictionary word even when neither code has an alias. A zero-byte `{sep}` preserves those boundaries in 18 Kojin blocks.
- `platform-ps1.md` — In the Play VM, check flags before class IDs. A CompiledMethod with primitive number 10 looks like a String. Selectors can also be pushed as display labels.
- `platform-ps1.md` — A populated 0x5C font slot can still draw yen. Test the whole ASCII range against actual bitmap shapes.
- `pipeline.md` (Width gate) — A choice list can change from one column to two based on the number of options. Include the scroll arrow and the name-entry cursor when measuring the last column.
- `platform-ps1.md` — Replacing a Play symbol at a fixed oop still changes its text in the packed dictionary. Preserve old expansions and sort the intern arrays by encoded bytes again.
- `platform-ps1.md`: a text engine can open its name plate from a character in the text (here 「, tested in `Screen>>addCheck:`), so plain ASCII quotes lose the plate. Read what each punctuation test does before choosing English quotes.
- `graphics.md`: sprite tables with an odd coordinate bit may carry extra bytes (repeat count or flat fill). If a composite looks scrambled, check the texture page formula against several sprites before blaming the packing.
- `graphics.md`: lettering drawn glyph by glyph on whole pixels lets a tile deduplicator share letters. A 512×1024 credits page in English fits the texture its Japanese used.
- `translation.md` (batches.py): `split` writes `build/terms_bNNN.txt` once. After a first wave fills the glossary, the terms files of batches not yet sent out are stale and need a refresh command.
- `translation.md` (batches.py): copying one translation to identical rows is wrong for one-character rows (日 is a date suffix and Sunday). Check rows of one or two characters by use.
- `translation.md` §Review: a player answer can carry typing pauses and look like dialogue to the classifier. Check the width of every row the game draws in the answer menu, with inserts at their longest.
- `translation.md` §Story pass: codex sometimes writes `## Issues` where the parser wants `### Issues`. Normalise the headings before reading the verdict.
- `translation.md` §Story pass: apply only Critical and Important fixes after the first round. Each Minor fix changes the chapter, voids its verdict and brings new Minors in the next round.
- `graphics.md` §Parallel redraws: item names drawn in a sprite sheet and typed in the script drift apart when a review changes the script. Test that both spell them the same (`test_drawn_names_match_the_script`).
- `platform-ps1.md`: in the Play VM a new pointer object needs flags 0x48 like the game's arrays; 0x40 booted black.
- `pipeline.md` (§Checks): one booting build proves one memory layout. This game locked in its CD queue at 3 heap addresses of 30: pad the image in 4-byte steps and smoke each before trusting a boot.
- `batches.py fix` applies nothing when one row of the file fails. Read its last line, or good fixes are lost without a sound.
- `platform-ps1.md`: this Play VM's one-byte sends (0xD0-0xFF) reach literals 0-15 only; a patch that adds literals must use 0x83. Only running the method (a small interpreter in the tests) caught it.
- `pipeline.md` (§Checks): export the English as each box draws it and run `boxes.py` on it. Here it found `[NL]`/`[CLEAR]` built literally into the schedule messages, which every other check passed.

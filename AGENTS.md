# Kojin Kyouju: La Leçon Particulière (PS1) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path. Below, `emu.py` = `python -X utf8 tools/skill.py emu.py`.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/kojin_en.bin + .cue (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this). Whole-disc tests: `python -X utf8 -m pytest -m slow tests`; build against dump: `python -X utf8 tools/phase7_check.py`
- Smoke:    `python -X utf8 tools/skill.py emu.py build/kojin_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/kojin_en.cue --warp tools/debug/warp.lua --out work/states --jobs 4 --resume --sav-cases "work/saves/test_*.mcd" --sav-route "2000 -;6 start;900 -;6 circle;2200 -;6 circle;700 -" --sav-flag 0x8001D1A0=0xBA8C` (never ask the user to play to a scene)
- Viewer:   `emu.py build/kojin_en.cue --out work/qa/view --script tools/debug/viewer.lua --var "VIEW_CLS='Haruka'" --var "VIEW_FROM=9" --var "VIEW_TO=11" --mash 30 --mash-key circle --frames 4000`
- Save:     `python -X utf8 tools/debug/save.py inspect|edit ...` (layout in `tools/debug/save_layout.md`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (phase 9 adds it: patch + verify; never publish without the user)
- After a clone: `git config core.hooksPath tools/hooks`

## Paths
- Original disc: `rom/Kojin Kyouju - La Lecon Particuliere (Japan).cue` + `.bin` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked by `tools/disc.py` into `work/disc/tree/`.
- Emulator: this repo's own copy in `tools/pcsx/` (PCSX-Redux QA fork qa-3; gitignored; version and URL in its `SOURCE.txt`). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Emulator runs use PCSX-Redux's OpenBIOS: with SCPH-5500 the original disc hangs on black there. Don't put a `scph*.bin` in `tools/bios/`.
- The game is Smalltalk: `KOJIN10.IM` is a "'Play' Smalltalk Virtual Image", `SLPS_013.54` its VM.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.

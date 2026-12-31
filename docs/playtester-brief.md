# Playtester brief - Kojin Kyouju: La Leçon Particulière

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/kojin_en.cue`), a session dir of your own, and a goal. Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them.
- Turn budget (default 60 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/kojin_en.cue --wait 2000   # once: cold boot
python -X utf8 tools/skill.py play.py SESSION circle                                # press Circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION down circle --gap 30 --wait 120       # menu move + confirm
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 150 --every 60  # dialogue pages
python -X utf8 tools/skill.py play.py SESSION --back 2                              # undo 2 steps
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it.
- Do NOT pass `--bios`: PCSX-Redux uses OpenBIOS here.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 90` or `circle --wait 90`.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 120`..`180` and `--every 60` so no page goes unread.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, `triangle`, then `--back` and take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (outside the intentional exceptions below); garbage or missing glyphs; text clipped by or
  spilling out of its box; a line cut mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question, a broken variable token
  (e.g. player name, date, money, subject).
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Kojin Kyouju: La Leçon Particulière, PS1)
- **Controls:**
  - `circle` = Confirm / advance dialogue / select
  - `cross` = Cancel / back
  - `up`, `down`, `left`, `right` = Move cursor
  - `start` = Skip opening logos / FMV; confirm on some screens
  - `l1` / `r1` = Switch tabs/pages in Name Entry (`ABC`, `abc`, `123`, `Kanji`) or Karaoke / Status
  - `triangle` / `square` = Secondary menu actions where prompted on screen
- **Boot timing:** Cold boot shows MYCOM logo and opening movie (~2000 frames); pressing `start` skips the movie to the Title screen (~900 frames).
- **Memory Card screens:** "Checking the Memory Card" can take ~1500–2200 frames; wait (`--wait 1500`) rather than assuming a freeze.
- **Weekly Schedule screen:** Top/right grid sets Mon–Sun activities (morning/afternoon/evening). Bottom icons let you check Pupil Status, Save/Load, Options, and Execute Week.
- **Intentional design (do NOT file as bugs):**
  - The main title calligraphy logo (`個人教授` + `La Leçon Particulière`) and publisher logo (`MYCOM 毎日コミュニケーションズ`) stay Japanese (D5).
  - Real-life Japanese street signs, posters, and shop fronts in background photographs stay as photographed.
  - The 4th tab of Name Entry (`Kanji`) intentionally keeps Japanese kanji characters (D16).
  - Birthday picker uses `Feb.`, `Sept.`, `Nov.` (D19); admission quiz uses `No. 1`..`No. 11` (D14).
  - Memory card header strings (`Kojin Kyouju`, slot name) use full-width Shift-JIS letters because the PS1 BIOS requires Shift-JIS (D17).
  - Shops immediately buy the highlighted item on `circle` with no description panel or confirmation prompt (original game behavior).

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.

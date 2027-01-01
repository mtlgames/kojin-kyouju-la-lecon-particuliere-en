# Visual-QA reviewer brief - Kojin Kyouju: La Leçon Particulière

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (except the standing non-bugs listed below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- the main title calligraphy logo (`個人教授` + `La Leçon Particulière`) and publisher logo (`MYCOM 毎日コミュニケーションズ`) stay Japanese per decision D5;
- background photography (real Japanese street signs, posters, karaoke wall flyers, shop fronts in `.BG` photos) stays as photographed;
- the Kanji tab on the name-entry keyboard stays Japanese per decision D16 (tabs read `ABC`, `abc`, `123`, `Kanji`);
- the birthday picker uses `Feb.`, `Sept.`, `Nov.` per decision D19;
- the admission quiz counter uses `No. 1`..`No. 11` per decision D14;
- stress-save sheets intentionally use extreme player names (`WWWWWWWWW`, `MMMMMWWWW`, `A`, `B`) and max/min stats (`999999`, `0`) to test overflow;
- dynamic 432 px VWF word wrap placing the final word of a ~45–65 char sentence on line 2 or 3 of a 3-line dialogue box (including when the sentence starts on the preceding page such as `dlg/prologue_2` or `dlg/dlg_haruka_2`), and lines beside a gift icon (including the first tile of `dlg/dlg_ayumi_2` immediately after the Present icon fades out) wrapping at the narrower icon width (only mid-word splits, overflow past the right border, or truncated lines are issues);
- disc error messages (`menu/disc_errors`) sit on integer 8 px fixed cells of a 48-cell window (already verified within tolerance by `tools/inkbox_check.py`: left 33 / right 41 at 1× game px);
- shop item sprites (`gfx/shop_dept`, `gfx/shop_street`, `SHOP5.SP`/`SHOP6.SP`) are pre-rendered graphics unchanged from v1.0, and their slight vertical optical offset matches the existing approved sheets;
- 3-line dialogue boxes scrolling up one line as the next speaker starts typing on line 3 (normal game scrolling, not a broken page cut);
- speaker name plates growing in 16 px (2-cell) sprite steps, which leaves one extra 8 px cell on the right for odd-length English names like `Onuki` or `Nishimura` (original engine tile-stepping); the player's own spoken lines never show a name plate (so a frame where EN advanced to the player's reply while JP is still on the pupil's line has no plate on EN);
- the top-left HUD date panel uses a gold `/` between month and day (`4 / 6`, `10 / 15`), and the schedule timetable cells and bottom-left buttons are picture icons with no text;
- memory-card header strings (`Kojin Kyouju`, `System File`, slot date/name) are drawn in full-width Shift-JIS because the PS1 BIOS card manager only displays Shift-JIS (decision D17); on load screens (`menu/load_menu`, `stress/max_load`, `stress/min_load`), EN skips the full 26-byte `"Kojin Kyouju "` prefix so only `1: M/D Name` is shown, whereas JP (loading the same EN stress save) only skipped 10 bytes and left `"Kyouju "` visible;
- Date Spots on the pupil info card reuse the lowercase dialogue destination strings (`the local park`, `the seaside park`, `karaoke`);
- shop screens (`gfx/shop_dept`, `gfx/shop_street`, `gfx/shop_conv`) have no item description panel or confirmation prompt (`Player>>shopping:with:with:`): the bottom box is empty while browsing in both builds, pressing Circle immediately buys the highlighted item and closes the shop, and shop stock/order is randomly shuffled per visit so EN and JP sides naturally list different items or row orders from the same shop pool;
- Omake karaoke (`menu/omake_karaoke`) is an audio-only song selector with no lyrics or text detail view on selection (identical to the Japanese original); `gfx/karaoke` shows 4 pages at 2× zoom and continues with the Pops page on `gfx/karaoke_2`;
- `menu/car_rental` captures the same lead-in monologue frame as `tour_jp/menu/car_rental.png` (not a missing detail view);
- on weekly schedule sheets (`stress/late_sched`), the single-digit day numbers `2..5` sitting tightly beside the yellow `MON..THU` badges are original unmodified schedule sprites.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.

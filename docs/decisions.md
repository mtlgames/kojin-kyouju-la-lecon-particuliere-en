# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers in the harness prompt (one set for every game).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-31 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-31 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. No official English release or earlier patch turned up in a web search (2026-12-31), so Hepburn |
| D3 | 2026-12-31 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-31 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first; abbreviate only as a flagged last resort |
| D5 | 2026-12-31 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); leave the original logo only if it has no official English version |
| D6 | 2026-12-31 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint |
| D7 | 2026-12-31 | Saves the user already has | provide, none | None: build the debug tool |
| D8 | 2026-12-31 | Review agent | claude, codex, opencode, antigravity | The harness's setting, through the skill's `review_agent.py`: codex up to phase 7, antigravity:gemini-4-neon-high since |
| D9 | 2026-12-31 | Forms of address (agent default, pre-approved) | one form for all, per character | 先生 Sensei; Sae's センセ Teach; Haruka's おにいちゃん Onii-chan |
| D10 | 2026-12-31 | Lines that sexualise a pupil (agent default) | translate, soften, replace | Replaced by D20. (Originally replaced 139 rows with harmless lines and set three sizes to "It's a secret".) |
| D11 | 2026-12-31 | Speech quotes in the engine (agent default, for phase 7) | corner brackets, ASCII quotes, curly quotes | 「 and 」 drive the name plate, so English speech is stored with the half-width brackets 0xA2/0xA3, drawn as curly quotes, and `addCheck:` is patched to look for them |
| D12 | 2026-12-31 | Opening movie song (agent default) | subtitle the lyrics, leave | Left as it is: the credits name a sung theme that was also sold on CD, so its words are not reproduced. The movie has no spoken lines in the credits or script |
| D13 | 2026-12-31 | Quiz questions built on Japanese wordplay or with a wrong answer (agent default) | translate literally, adapt | Adapted so the question works in English; the first answer stays the right one, because the game keeps it there. A question the original got wrong is corrected. Jokes in the wrong answers keep their sound where possible, with the Japanese reading in brackets |
| D14 | 2026-12-31 | Player answers longer than a row (agent default) | abbreviate, 2 rows, reword | Reworded to one row of 54 cells, 40 before a price, with no abbreviations. Labels of 8 cells keep a short form: "Social" and "No. 1" (`docs/review-rulings.tsv`) |
| D15 | 2026-12-31 | Player name length (agent default) | keep 12 bytes, widen | Each name part takes up to 9 letters: the longest that fits the name plate and the inserts in every line |
| D16 | 2026-12-31 | Name-entry pages (agent default) | drop the kanji page, keep it | Kept, beside capitals, small letters and figures with punctuation. Tabs read ABC, abc, 123 and Kanji |
| D17 | 2026-12-31 | Name on the memory card title (agent default) | both names, given only | Given name only, in full width: the console shows only Shift-JIS there and 20 bytes are left |
| D18 | 2026-12-31 | Screen-adjust messages longer than their box (agent default) | widen, shorten | Shortened, keeping every instruction |
| D19 | 2026-12-31 | Month names in the birthday picker (agent default, last-resort abbreviation) | rebuild the picker's grid, abbreviate the longest | The 8-cell slots of a 48-cell panel leave no gap after "February" and "November", so those read "Feb." and "Nov." beside "Sept." |
| D20 | 2027-01-01 | Faithfulness of text scripts (replaces D10) | keep D10 neutral replacements, translate faithfully | Translate faithfully to the original Japanese source; revert D10 and all toned-down or reworded lines, including restoring three-size measurements and original scene dialogue. |
| D21 | 2027-01-01 | Dialog & speaker name-plate font | keep original 8×16 Japanese ANK font, wider proportional VWF font | Replaced dialogue, choice, and character speaker name-plate (`TitleWindow`) font with an original hand-crafted pixel-perfect wider proportional VWF (`tools/font_vwf.py`: 9px cap, 7px x-height, uniform 2px vertical stems, unbroken horizontal strokes, aligned `i` dot) rendered via a MIPS R3000A hook in `SLPS_013.54` (`tools/vwf_mips.py`) + dual pixel/cell Smalltalk wrapping and VWF-width `TitleBase` sizing/pixel-centering in `KOJIN10.IM` (`tools/engine.py`), paired with matching hand-crafted 8×16 glyphs in `A8X16RK.FN` for fixed-grid windows. |

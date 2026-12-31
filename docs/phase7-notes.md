# Notes for phase 7 (insert, fit, check)

Written while translating. The engine work is built (`docs/re/english-build.md`). The list of things to look at on
screen is phase 8's.

## Engine work

- Stored text: `tlform.compile(row, en)` turns the English of a dialogue row into engine tokens. It keeps every command in
  the original order and puts typing pauses back after commas and full stops.
- Speech quotes (decision D11): `Screen>>addCheck:` (object 5563) opens the name plate at 「 and closes it at 」. The English
  stores U+FF62 / U+FF63 (bytes 0xA2 / 0xA3, which need the 0x1F escape). Point literals 2 and 3 of `addCheck:` at those
  one-byte strings and draw font slots 0xA2 / 0xA3 as curly quotes. A plain ASCII double quote never triggers the plate.
- Word wrap: `Screen>>add:` (object 5550) breaks after 54 cells (`#メッセージ桁数`) wherever that falls. Wrap by words, in
  `add:` or in the build. Inserted names have to be counted at run time or at their longest.
- Pages: a piece of text between two button waits holds 3 rows. A longer one needs an extra `hitAnyKey` (0xFA, no argument).
- Player answers are one row of 54 cells. `tlrows.INSERTS` holds the longest text of each cost insert: `[PRICE]` ends up as
  "(12000 yen)..." (rows IM_8216, IM_8217).
- `gfx.changes(archive)` returns the redrawn sprite sheets. `build.py` doesn't call it yet.
- Topic menu: display strings go in a separate table, as `markers.im_changes` shows. The lookup symbols stay Japanese.
- Dates: IM_5409 joins the weekday and "." (return the full weekday instead). IM_3923 and method 7077 join weekday and hour
  with no space. Save titles use "/" (IM_3913) and "," (IM_4121).
- Name entry: the 48 keyboard tables PL_11_0005 to PL_11_0052 are data rows and still Japanese. The English build needs a
  keyboard with capitals, small letters and punctuation. Nothing may be missing from it without the user's say-so.
- Film genres IM_3160 to IM_3210 are data rows, left Japanese because the code compares them. Check that none is ever drawn.
- Names over 15 packed bytes need `scenario.join_block` to be promoted (`docs/re/markers.md`).
- `tlform.STRAY`: two rows carry a pupil's name typed into the text before her speech. The English leaves it out.

## To look at on screen

- [ ] OH_11_0187 0189 0190 0197 - assume EXTRA_DAY / LESSON_DAY are bare day names
- [ ] OC_14_0070 0072 0107-0111 0120 0121 - gift never named
- [ ] GA_12_0042 - JP inserts [GF] where Ayumi greets the player: likely an original bug, should be ME_BY_GF
- [ ] GA_12_0103 0113 0114 0116 0117, OC_15_0035-0057 0255-0257 - wording assumes DATE_DAY / FREE_DAYS without "on"
- [ ] GY_12_0150 - very long stretch between waits
- [ ] OH_12_0320-0340 - "about [X], something's come up" wording assumes no "on" in CANCELLED_THING / DATE_DAY
- [ ] OH_14_0184 - month inferred
- [ ] ON_15_0178 0179 0180 - "on [FREE_DAYS]"
- [ ] OR_12_0023 0239 0243, OS_13_0211 - replies to answers in other batches
- [ ] OS_14_0152 - "on [EXTRA_DAY]"
- [ ] OR_14_0088-0094 - scene reworded (a painting): check the event picture shown with it
- [ ] OR_14_0167 0170 - "on [CANCELLED_THING]"
- [ ] PL_12_0043-0046 0082-0085 - memory card message halves: check how they join on screen
- [ ] PL_11_0078 - 'Track' after Arts/Sciences: check on screen
- [ ] PL_15_0193 0195 0206 0208 0219 0221 - cost inserts stand alone after [P]: must read as a phrase
- [ ] b160 b161 PL_15_0037 0039 0040 0099 0107 0108 - pieces over 3 rows: auto-split pages
- [ ] IM_3313 - widen the subject column so it can read Social Studies

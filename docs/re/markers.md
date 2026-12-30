# Marker build and window measurements

Run `python -X utf8 tools/marker_check.py` from the project root. It verifies the dump, runs `build.py --markers`, cold-boots the new image with PCSX-Redux, checks the rendered glyphs, and runs the skill's `boxes.py`. A single probe can be repeated with the scene names in `tools/marker_check.py` and `tools/debug/warp.lua`.

| Output | Meaning |
|---|---|
| `build/kojin_marker.cue` | Diagnostic disc. Plain `build.py` still produces the Japanese identity build. |
| `work/marker/manifest.json` | Triples of base-36 marker, group and row, in sorted script file order. Look up the three characters inside the brackets. Short fields use the tail of the tag. Default name stress values are Miles and Ray. |
| `work/marker/text.tsv` | Rendered marker fields for the width check. Multiple fields of one record have #2, #3 etc. |
| [boxes.tsv](../boxes.tsv) | Measured English cell budgets and proof paths. `ORIGIN` in the checker records the first pixel of each sample. |
| `work/qa/marker/` | Generated screenshots and emulator logs. The three glyph samples are in `glyph/PL_0001_p02.png` through `PL_0003_p02.png`. |

## Using the results for translation

- Start with all 16,924 non-data rows. Use `markers.group(src, row)` for the measured group. The 3,003 data rows include 48 keyboard layouts and 64 Smalltalk objects listed in `st_refs.FORMAT_DATA`. Preserve them. Handle keyboard layout, input and saves as code. The registration probe inserts odd-length ASCII names into the player object. It does not type them at the keyboard.
- Use the native 8×16 font. `markers.ascii_font` reflects the slash into slot 0x5C. Reuse it when inserting English. Only that slot changes. Check any intended yen signs separately. The full-width digits and rating symbols still work alongside Latin text.
- Wrap dialogue by words at 54 cells, allowing for name and other runtime substitutions. Honor page waits, explicit newlines, speakers and resets. Keep the original number of lines where a smaller prompt shares the renderer. The marker checker simulates character wrapping on diagnostic text. For final English, lint the actual stored breaks, including the last line. The exploratory exporter reserves a whole row for variables without a specific bound. Measure real expansions before fitting.
- The title strip fits 14 cells. The VM displayed an extended speaker argument in the score introduction. Use `scenario.join_block` to promote names over 15 packed bytes. Name entry labels only have five cells before the cursor.
- One-column choices fit 56 cells, two-column lists fit 26 per column and the scrolling topic list fits 52 before the arrow. Check the number of options in the caller. For reused labels take the smaller budget. The profile card shows 18 cells on its first three lines and 32 on the next four. On the second page destination names have 23 cells before the rating.
- Quiz questions get two lines of 56, answers one each. Keep the leading grade, all three ! separators and answer order. The engine turns / into a break in the question and ~ into space. Some original questions exceed a row. Insert / explicitly for English. The ~ in IM 8149 renders literally through addString:.
- Keep the movie prefix intact. Method 8052 uses the first five characters for logic. The film probe sends the title alone through a native list. The actual cinema selection is ALT artwork. Shop pages, karaoke pages, status headings, title options and subject buttons also require the separate graphics pass.
- Results are five 56-byte rows with a 9px horizontal advance. Pad each row. The friend's full name on the following card is split after four bytes with a gap before the rest. Rework that split for Western name order. Calendar records are 12 × 8 and 32 × 6 bytes with a blank last day slot. Preserve all fixed strides.
- Disc errors share a 48-cell centered line. Respect each EXE slot's byte limit including space for NUL. The RAM-only probe redirects a draw to the native disc handler and skips the drive reset. For card messages budget the prefix and suffix together. The cards probe shows components in a wide list. A complete SC title still has to fit its 64-byte save field.

## Shared Smalltalk objects

`markers.im_changes` demonstrates insertion on this dump. Append display Strings for the 138 zMap topics and resolve them only in gatherSelectItems: (9479), leaving the selector oops, Japanese spellings and ZIC:/ZEN:/ZKL: arguments alone. The two parallel arrays are literals in that method. Other labels retain their oops and the two intern arrays are re-sorted. Preserve the original bytes of dictionary entries at 5373. Method 6366 looks up a subject concatenated with ＋: so its corresponding selector must change with the subject. Check for duplicate symbol spellings when inserting final English.

The gate checks one representative run per group against the native font bitmap, including the three full rows, the literal backslash and double spaces. Some probes feed isolated real values to the native renderer to exercise otherwise conditional layouts. This establishes rendering budgets. It does not exercise every caller, every variable combination, save compatibility, all movie artwork, or every branch after selection. Those still need the translated build and the full QA tour.

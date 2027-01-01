# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| A8X16RK.FN | Player's original Japanese disc, KOJIN11.DAT | Original game asset | No standalone redistribution | Native 8×16 fixed-grid menus, name entry, birthday picker, bio cards, epilogue results, disc errors | Replaced ASCII 0x20..0x7E and curly quotes 0xA2/0xA3 at build time with original hand-crafted 8×16 pixel bitmaps (`tools/font_vwf.py`), preserving 0x00..0x1F game symbols. No third-party font file is used. |
| tools/font_vwf.py (VWF) | Original hand-crafted pixel font in this repo | Repo licence (original work) | Yes | Proportional wide VWF dialogue, choice, and character speaker name-plate (`TitleWindow`) font (5,504-byte table packed into `KOJIN10.IM`, drawn by `tools/vwf_mips.py`) | Original 16-row hand-crafted pixel bitmaps (9px cap, 7px x-height, uniform 2px vertical stems) |
| fonts/Arimo.ttf | github.com/google/fonts, ofl/arimo, fetched 2026-12-31 | SIL OFL 1.1 (fonts/Arimo-OFL.txt) | Yes | Name plates (`STAT*.SP`), karaoke pages, shop bars, one marquee | None |
| fonts/PTSerif-Bold.ttf | github.com/google/fonts, ofl/ptserif, fetched 2026-12-31 | SIL OFL 1.1 (fonts/PTSerif-OFL.txt) | Yes | Credits, title menu, marquees | None |
| fonts/PTSansNarrow-Bold.ttf | github.com/google/fonts, ofl/ptsansnarrow, fetched 2026-12-31 | SIL OFL 1.1 (fonts/PTSansNarrow-OFL.txt) | Yes | University plates, labels, tiles | None |
| fonts/Fredoka.ttf | github.com/google/fonts, ofl/fredoka, fetched 2026-12-31 | SIL OFL 1.1 (fonts/Fredoka-OFL.txt) | Yes | Options and extras menu, marquees | None |
| fonts/Bangers-Regular.ttf | github.com/google/fonts, ofl/bangers, fetched 2026-12-31 | SIL OFL 1.1 (fonts/Bangers-OFL.txt) | Yes | Marquees, Song List heading | None |
| fonts/Anton-Regular.ttf | github.com/google/fonts, ofl/anton, fetched 2026-12-31 | SIL OFL 1.1 (fonts/Anton-OFL.txt) | Yes | Marquees, OK button | None |
| fonts/KaushanScript-Regular.ttf | github.com/google/fonts, ofl/kaushanscript, fetched 2026-12-31 | SIL OFL 1.1 (fonts/KaushanScript-OFL.txt) | Yes | Marquees | None |

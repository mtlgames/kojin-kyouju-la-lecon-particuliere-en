# Kojin Kyouju: La Leçon Particulière English translation

Unofficial English fan translation of **Kojin Kyouju: La Leçon Particulière** (個人教授, PlayStation, Mainichi
Communications, 1998): the source text and tools that build the xdelta3 patch.

This repository holds no game data you can play; you need your own dump of the Japanese disc.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card (`.mcd`) or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story (all 6 pupil routes, 2 girlfriend routes, prologue, epilogues) | Translated (100% of 11,484 active strings verified in emulator) |
| Menus, weekly schedule, shops, items, memory card & disc-error messages | Translated |
| Quizzes (admission & tutoring lessons) | Translated (Japanese wordplay quizzes adapted; factual errors corrected) |
| Title menu, options, extras, status plates, shop/karaoke lists, movie marquees | Translated (31 sprite sheets redrawn); main calligraphy logo (`個人教授`) and photographed Japanese street/shop signs left as original |
| Name entry | Translated (`ABC`, `abc`, `123` pages added; `Kanji` tab kept in Japanese) |
| Credits (cast & staff scroll) | Translated (staff names without official English spellings use Hepburn readings) |
| Opening movie song | Left as original (sung commercial theme with no spoken dialogue) |

## Base disc

`Kojin Kyouju - La Lecon Particuliere (Japan).bin` (SLPS-01354, [Redump](http://redump.org/disc/13181/)),
719,519,136 bytes:

| Hash | Value |
|---|---|
| CRC32 | `8EC20F47` |
| MD5 | `4193d3a5560acda067c8d6b1ab0a3a05` |
| SHA-1 | `070ee165143235d0101596950bd8eeb87523600c` |

## Playing the patch

Apply the `.xdelta` patch to your clean `.bin` dump with [xdelta3](https://github.com/jmacd/xdelta) (or Delta Patcher),
and keep the original `.cue` file pointing at the patched `.bin`:

```sh
xdelta3 -d -s "Kojin Kyouju - La Lecon Particuliere (Japan).bin" Kojin_Kyouju_EN_v1.0.xdelta kojin_en.bin
```

- **Cold boot:** start the patched disc from a cold boot, not from a savestate made on the Japanese disc or an earlier
  patch version. Memory card saves (`.mcd`) work across builds.
- **Tested emulator:** PCSX-Redux (QA fork qa-3, OpenBIOS). Compatibility with SCPH-5500 BIOS on other emulators or
  real hardware has not been manually tested yet.

## Known issues & translation notes

- **Original title logo & photography:** the main title calligraphy (`個人教授` + `La Leçon Particulière`), publisher
  logos, and Japanese signage inside photographic backgrounds remain as in the original release.
- **Name entry & memory card titles:** the 4th name-entry tab keeps the original `Kanji` page beside `ABC`, `abc`, and
  `123`. Each name part accepts up to 9 letters. Memory card save titles show the player's given name in full-width
  Shift-JIS because the PlayStation BIOS memory card manager displays only Shift-JIS.
- **Birthday picker & admission quiz:** the birthday month picker abbreviates `Feb.`, `Sept.`, and `Nov.` to fit its
  8-cell columns; the admission quiz counter reads `No. 1`–`No. 11`.
- **Matsuda ending epilogue fade:** in the Matsuda bad ending, the epilogue results cards fade over a black screen
  instead of white (inherited from the original Japanese game's `SLOWBG:` + `whiteInOut` sequence).
- **Content note:** 139 rows that sexualised high-school pupils were replaced with harmless lines that keep their
  scenes working (`docs/content-flags.md`).

## What's here

| Path | What it is |
|---|---|
| `build.py` | Builds the patched disc (`build/kojin_en.bin` + `.cue`). |
| `glossary.md` | Binding names, terms and style rules. |
| `script/`, `gfx/`, `fonts/` | English script banks, sprite-text tables, and SIL OFL fonts (`docs/fonts.md`). |
| `tools/` | Python build, QA, and release chain (`tools/release.py`). |
| `tests/` | pytest suite (disc-dependent tests skip when the dump is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress; phase gates. |
| `docs/screenshots/` | 4 in-game screenshots of the English build. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build your own patched disc

Needs Python 3.12+, [mkpsxiso](https://github.com/Lameguy64/mkpsxiso) 2.30 in `tools/mkpsxiso/`, and your own dump of
the Japanese game.

```sh
git clone https://github.com/mtlgames/kojin-kyouju-la-lecon-particuliere-en
cd kojin-kyouju-la-lecon-particuliere-en
# copy your .bin and .cue to rom/ under the names in rom.sha1 (the build refuses any other dump)
python -X utf8 build.py                                # -> build/kojin_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Credits & licence

- **Tools and English translation:** MIT licence.
- **Fonts:** Arimo, PT Serif, PT Sans Narrow, Fredoka, Bangers, Anton, Kaushan Script (all SIL Open Font License 1.1;
  see `docs/fonts.md`).
- The original Japanese text is Mainichi Communications' and is included in `script/` only so the translation can be
  checked against it. *Kojin Kyouju: La Leçon Particulière* is © Mainichi Communications; this project is unofficial
  and not affiliated with them. Do not share pre-patched discs.
- The translation was made with extensive AI assistance (Claude by Anthropic, OpenAI Codex, and Google Gemini).
  Corrections are very welcome.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

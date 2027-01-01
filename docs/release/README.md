# Kojin Kyouju: La Leçon Particulière — English Translation v{VERSION}

Unofficial English fan translation of **Kojin Kyouju: La Leçon Particulière** (個人教授, PlayStation, Mainichi
Communications, 1998, SLPS-01354).

This archive contains **only the xdelta3 patch** and this README — no copyrighted game data or pre-patched disc images
are included. You need your own clean dump of the Japanese PlayStation disc.

## Disc hashes

- **Required base disc (`Kojin Kyouju - La Lecon Particuliere (Japan).bin`):**
  {BASE}
- **Patched disc (`kojin_en.bin`):**
  {PATCHED}

## How to patch

1. Obtain a clean Redump-verified dump of `Kojin Kyouju - La Lecon Particuliere (Japan).bin` + `.cue`.
2. Apply `Kojin_Kyouju_EN_v{VERSION}.xdelta` to the `.bin` using [xdelta3](https://github.com/jmacd/xdelta) or Delta
   Patcher:
   ```sh
   xdelta3 -d -s "Kojin Kyouju - La Lecon Particuliere (Japan).bin" Kojin_Kyouju_EN_v{VERSION}.xdelta kojin_en.bin
   ```
3. Create or edit a `.cue` file next to `kojin_en.bin`:
   ```
   FILE "kojin_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
4. **Cold boot** the patched disc. Do not load savestates created on the Japanese disc or an earlier patch version
   (memory card `.mcd` saves work normally).

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (all 6 pupils, 2 girlfriends, prologue, epilogues) | Translated faithfully (100% of 11,484 strings), with a custom hand-crafted proportional wide VWF font for dialogue, choices, and speaker name plates |
| Menus, weekly schedule, shops, items, memory card & disc errors | Translated |
| Quizzes (admission & lessons) | Translated (Japanese wordplay adapted; factual errors corrected) |
| Graphics with text (menus, status plates, shop/karaoke lists, movie marquees) | Translated (31 sprite sheets); main calligraphy logo (`個人教授`) and photographed signage kept |
| Name entry | Translated (`ABC`, `abc`, `123` pages added; `Kanji` tab kept) |
| Cast & staff credits | Translated (best-guess Hepburn for staff without official spellings) |
| Opening movie song | Left as original (sung commercial theme, no spoken lines) |

## Emulator & known notes

- **Tested in:** PCSX-Redux (QA fork qa-3, OpenBIOS). Other emulators / real PS1 hardware with SCPH-5500 BIOS have not
  been manually tested yet.
- Memory card save titles show the player's given name in full-width Shift-JIS (PS1 BIOS requirement).
- Birthday month picker uses `Feb.`, `Sept.`, and `Nov.` to fit its 8-cell columns; admission quiz uses `No. 1`–`No. 11`.
- In the Matsuda bad ending, the epilogue results cards fade over black instead of white (original Japanese game bug).

## Credits & licence

- Source code, build tools, and bug tracker:
  https://github.com/mtlgames/kojin-kyouju-la-lecon-particuliere-en
- Tools and English translation: MIT licence. Fonts (Arimo, PT Serif, PT Sans Narrow, Fredoka, Bangers, Anton, Kaushan
  Script): SIL Open Font License 1.1.
- Unofficial fan translation; not affiliated with Mainichi Communications. No pre-patched ROMs/discs.
- Created with extensive AI assistance (Claude by Anthropic, OpenAI Codex, and Google Gemini).

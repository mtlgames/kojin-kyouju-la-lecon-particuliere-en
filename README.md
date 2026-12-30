# Kojin Kyouju: La Leçon Particulière English translation

Unofficial English fan translation of **Kojin Kyouju: La Leçon Particulière** (個人教授, PlayStation, Mainichi
Communications, 1998): the source text and tools that build the patch.

**Work in progress: there is no patch to play yet.** This repository holds no game data you can play; you need your
own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, schedule, items, system messages | Not started |
| Quizzes | Not started |
| Title screen and graphics with text | Not started |
| Name entry | Not started |
| Credits | Not started |

## Base disc

`Kojin Kyouju - La Lecon Particuliere (Japan).bin` (SLPS-01354), 719,519,136 bytes:

| Hash | Value |
|---|---|
| CRC32 | `8EC20F47` |
| MD5 | `4193d3a5560acda067c8d6b1ab0a3a05` |
| SHA-1 | `070ee165143235d0101596950bd8eeb87523600c` |

## What's here

| Path | What it is |
|---|---|
| `build.py` | Builds the patched disc. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain. |
| `tests/` | pytest suite (disc-dependent tests skip when the dump is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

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

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text is Mainichi Communications' and is included only so
the translation can be checked against it. Kojin Kyouju: La Leçon Particulière is (c) Mainichi Communications; this
project is not affiliated with them. Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.

# Translator brief - Kojin Kyouju: La Leçon Particulière (PlayStation, 1998)

You translate part of the Japanese script into English for a fan patch. It is an all-ages life sim: from April to
February the player, a second-year university student, tutors up to six high-school seniors for their entrance exams,
goes to lectures and part-time jobs, and gets on better or worse with the people around him.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Don't edit anything outside `work/tl/`, don't merge or commit.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - one voice per character, with example pairs. Match it.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (rulings at the top of `glossary.md`).
3. `docs/synopsis.md` - who is who.

## Input: `work/tl/<batch>.tsv`
`id<TAB>(empty)<TAB>form<TAB>limit<TAB>Japanese`. limit is the hard maximum of characters per line, empty for dialogue.
Dialogue wraps by itself: aim for at most 150 characters between two [P]. Rows are in script order. A short unquoted row
before a reply is usually the player's chosen answer to the question above it; several in a row are alternatives.

Codes in the Japanese:
- `[P]` button wait, `[E]` face change or sound, `[N]` new line for the next speaker. Copy every one, same order, and
  keep each piece of text between the same two codes. Don't add spaces around [P] and [N]; put one after [E] when the
  sentence goes on.
- `[SURNAME]`, `[GF]`, `[DATE_DAY]`, `[PRICE]`... text the game inserts. Copy each one, inside its own piece; it may move
  within the piece. No a/an right before it, no suffix glued on it except an honorific (`[SURNAME]-san`).
- `<Haruka>` says who speaks next. No name plate: the player speaks (in quotes) or thinks (without). Never copy it.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`, no accents.
- A piece that starts with 「 starts with `"`, one that ends with 」 ends with `"`, and only those. The engine opens the
  name plate on that quote. Inside speech use '...' for a quotation, never a second pair of double quotes.
- `choice`, `column`, `destination` and other short forms: one line, no final period on a menu label; the player's
  spoken answers keep natural punctuation.
- `quiz`: `question!right or wrong!answers!in this order` - exactly three `!` as separators, none in the text. `/` breaks a
  question into two lines (at most two, 54 characters each); write your own where the English needs it. The order of the
  answers and which one is right must stay. Where the question tests Japanese (kanji, idioms, readings), adapt it so an
  English reader can answer it and the same position is right: e.g. ask what the word means, romanising it.
- `card`: `/` breaks the line. Rows with limit 28 are halves of one message ("The memory card in slot 1" + "is damaged.").

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible: register markers carry voice and must turn into English devices, not vanish.
- Names and terms exactly as in the glossary, never abbreviated. If a line can't fit its limit without losing meaning,
  keep the meaning as well as you can and report it as `LONG: id`.
- Honorifics stay (-san, -chan, -kun). 先生 for the player is "Sensei", Sae's センセ is "Teach".
- 「授業を始める」 and its many variants close most chats: vary them the way the Japanese does.

## Content
The pupils (Haruka, Chihiro, Nanako, Yuki, Remi, Sae) are high-school students. Some rows make a pupil's body, her
measurements, underwear or undressing a matter of sexual interest, by the player, a friend or herself. Don't translate
those. Write a harmless line that fits the same slot, keeps the codes and lets the replies around it make sense (her
clothes, her mood, her studying, a silly joke; for measurements "It's a secret"), and report `FLAG: id`. Ordinary things
stay as they are: a crush, a date, a compliment on an outfit, a swimming lesson, a bruise from training.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this, under 25 lines)
Batches written and entry count; then any lines: `NEW TERM: jp -> en` (names, places, items that can recur only),
`UNSURE: id - note`, `LONG: id - note`, `FLAG: id`.

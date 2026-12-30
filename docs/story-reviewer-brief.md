# Story reviewer brief - Kojin Kyouju: La Leçon Particulière

You read one bank of scenes of a Japanese -> English fan translation straight through, in script order, judging what
per-batch review (single lines, +-2 context) can't see. The game is an all-ages PlayStation life sim (1998): a university
student tutors six high-school seniors. Read-only: no edits, no git, no subagents, no processes. Return the report as
your final message.

## The chapter
`>> id | | JP` with the English on the next line. Read ALL of it before judging, to its last line `## END - N entries`;
state N. A bank is not one story: the game picks scenes by date and affection, and neighbouring rows are often replies to
different answers. `<Haruka>` names the next speaker; no name means the player speaks (in quotes) or thinks. `[P]` is a
button wait, `[E]` a face change, `[SURNAME]`, `[GF]`... inserted text.

## Judge, across the whole chapter
- Continuity: inside a scene each line follows from the one before; question, chosen answer and reply fit together;
  callbacks are kept; who knows what stays coherent.
- Voice: each character sounds like the same person all chapter and matches the style-reference row: quirks, register,
  forms of address. Name the line where a voice drifts or goes neutral.
- Emotion: shyness, anger, disappointment and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.
- Rows where the Japanese remarks on a pupil's body and the English says something harmless instead (docs/content-flags.md)
  follow a ruling of this project. Don't report them and don't suggest wording.

## Report
### Issues
#### Critical (continuity break, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass; at most 8)
One line each: `- id - JP gist - problem - the whole corrected English row`, copying every code and quote mark.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.

A player's answer (one short unquoted line) holds 54 characters, 40 when `[PRICE]` follows. Report an issue only when
you can name the fault; a line that is merely one of several good wordings is no issue.

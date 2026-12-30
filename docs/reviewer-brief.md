# Translation reviewer brief - Kojin Kyouju: La Leçon Particulière

You review part of a Japanese -> English fan translation of an all-ages PlayStation life sim (1998): a university
student tutors six high-school seniors for their entrance exams. Read-only: no edits, no git, no subagents, no
processes. The check tool already enforced ids, control codes, encoding, width and glossary spellings: judge translation
quality. Return the report as your final message; the controller saves it.

## The pairs
`>> id | JP` with the English on the next line; unmarked entries are context. Read ALL of it, to its last line
`## END - N entries`; state N in your report. `<Haruka>` names the speaker of the speech that follows; no name means the
player speaks (in quotes) or thinks (without). `[P]` is a button wait, `[E]` a face change, `[SURNAME]`, `[GF]`... text the
game inserts. A short unquoted row before a reply is one of the player's possible answers, so neighbouring rows are
often alternatives.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what
  it means. Japanese drops subjects: check who does what.
- Consistency: glossary names exactly; honorific relationships stable within a scene.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row: quirks and register must come through, not be normalised.
- Quiz rows (`question!answer!answer!answer`): the right answer must stay in the same position, be right for the
  English question, and the other two must be wrong. Adapted Japanese-language questions are intended.
- Rows listed in docs/content-flags.md, and any row where the Japanese remarks on a pupil's body and the English says
  something harmless instead: that is a ruling of this project, not an error. Don't report them and don't suggest wording.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker, quiz answer wrong)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, voice flattened, joke dead)
#### Minor (style: deferred to one polish pass; at most the 15 that matter most)
One line each, ready to apply: `id<TAB>problem in a few words<TAB>the whole corrected English row`, copying every code and
quote mark of the row, in Minor too: a finding without its row can't be applied. The number and order of [P], [E] and [N]
must stay. An answer of the player (one short unquoted line) and a menu row hold at most 54 characters.
### Assessment
Approved | Needs fixes - one sentence why.

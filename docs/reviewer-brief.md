# Translation reviewer brief - NUGA-CEL! Nurture Garment Celebration

You review one batch of a JP->English fan translation. Read-only: no edits, no git, no subagents.
The game is a CERO C slapstick strategy RPG that knows it is a game: girls conquer the 23 wards of Tokyo in costumes.
The check tool already enforced ids, control codes, encoding, width, glossary spellings and stub lines: judge
translation quality. Return the report as your final message; the controller saves it.

## Inputs (in or named by your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, until its last line,
  `## END - N entries`; state N in your report. `#n` is a line break, `#Kn[..]`, `#X[..]`, `#Color[..]`, `#Speed[..]`,
  `#Scale[..]` are control codes: ignore them.
- `docs/style-reference.md` (voices), `glossary.md` (rulings at the top), `docs/phrases.tsv` (agreed puns and gags),
  `docs/synopsis.md` (plot, who is who). Identical lines are shared by the build, so a line may serve several scenes.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly; honorifics kept as in the Japanese (-san, -chan, -sama, Onee-sama).
- Jokes and wordplay that lost their punch; abbreviated names or terms.
- Voice, against each speaker's style-reference row: quirks, register and emotional intensity must come through, not be
  normalised into neutral prose.
- Naturalness: calques, stiff or subtitle-like English, wrong register for the scene.
- Tone: innuendo as mild as the Japanese, never racier.

Hard limits, not findings: random hero names (`sd_12`) have 6 letters, recruit and monster names 10; a name there may be a
different natural Japanese name or a short joke. Menu rows have the width in the glossary's lists.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened, joke dead)
#### Minor (style: deferred to one polish pass; at most the 8 most useful)
Each on one line: `id - JP gist - problem - suggested EN`. The suggestion is the complete new line with all its control
codes, ready to use, in plain ASCII (plus ♪ ★), no longer than the box allows (about 105 letters for dialogue).
Report only what you would defend: no alternatives that are merely as good.
### Assessment
Approved | Needs fixes - one sentence why.

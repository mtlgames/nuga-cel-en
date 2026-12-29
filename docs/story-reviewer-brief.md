# Story reviewer brief - NUGA-CEL! Nurture Garment Celebration

You read one chapter of a JP->English fan translation straight through, in story order, the way a player meets it, judging
what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (in or named by your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before judging,
  until its last line, `## END - N entries`. `#n` is a line break; the other `#Name[..]` are control codes: ignore them.
  The speaker is a hint from portrait slots and can be wrong around choices and interruptions.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character), `glossary.md`
  (rulings at the top), `docs/phrases.tsv` (agreed puns and gags).
- Lines that are word for word the same in Japanese for the same speaker share one English line across the game.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass; at most the 5 most useful)
Each on one line: `id - JP gist - problem - suggested EN`. The suggestion is the complete new line with all its control
codes, ready to use, in plain ASCII (plus ♪ ★), about 105 letters at most. Report only what you would defend.
Write `None.` under an empty heading.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.

# Playtester brief - NUGA-CEL! Nurture Garment Celebration (PS2)

You play a translated PS2 build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (`build/nuga_cel_en.iso`), a session dir of your own, and a goal. Optional: `--sav` (a memory card `.ps2`) or
  `--state` (a `.p2s` savestate made on this same build) to start near the scene.
- Turn budget (default 60–80 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for binding character and term names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/nuga_cel_en.iso --wait 600
python -X utf8 tools/skill.py play.py SESSION circle
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 200 --every 60
python -X utf8 tools/skill.py play.py SESSION --back 2
```
Each call prints one PNG path (640x480). Read that PNG with your file-read tool, then decide the next press. Never
read a PNG in the same batch of tool calls as the command that makes it.

- **PS2 buttons:** `circle`, `cross`, `square`, `triangle`, `up`, `down`, `left`, `right`, `l1`, `r1`, `l2`, `r2`,
  `start`, `select`.
- **Confirm / cancel:** Japanese PS2 controls — **`circle` confirms**, **`cross` cancels**. `start` skips logos and
  opening movies, and confirms on the Name Entry screen.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- **Typed text:** English bubbles type at the Japanese character speed, so a long line can take ~120–180 frames to
  finish typing. Pressing `circle` while text is still typing completes the line at once; pressing `circle` again
  (when the pink heart appears) advances to the next line.
- **Long dialogue / cutscenes:** batch `circle` presses with `--gap 180` (or two quick `circle`s spaced ~30 frames to
  skip typing and advance, with `--every 60` so no page goes unread). Read all contact sheets printed before the final
  shot. Size the batch to stop inside the scene so you don't accidentally pick a default choice or rush past a menu.
- `--back` reuses step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, `triangle`, then `--back` and
  try another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (text, labels, menus, signs, banners — note: the opening movie's painted name cards have
  Japanese art with English captions underneath by design, and the tiny kanji 会 on Maya's school armband is painted art);
- Garbage or missing glyphs, stray pixels across letters, control codes shown as text (`#n`, `#Color`, `#Swap`);
- Text clipped by or spilling out of its box, running over prices/icons/hearts, or off-centre in a centred button;
- Broken line breaks: a word split mid-line, a page cut off mid-sentence, an empty box where text belongs;
- English that reads wrong: typos, a name differing from `glossary.md`, a menu label that doesn't match what the
  option does, a choice whose answer doesn't match the question;
- Name entry & save/load round-trip: typed name shows in Western order (Given Surname) and survives saving and loading;
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (NUGA-CEL!)
- **Boot & Title:** Logos -> Warning/Notice -> Opening Movie -> Title (`New Game`, `Continue`, `Gallery`). `start` skips
  each logo/movie cleanly.
- **Name Entry:** Opens on Latin letters (`ABC`). Default is two halves (Given / Surname, max 6 letters each). `circle`
  types a letter, `cross` deletes, `select` picks a random name, `start` confirms.
- **World Map (Main Menu):** 2x3 grid (`Move`, `Party`, `Shop`, `Info`, `System`, `End`). `circle` opens a submenu,
  `cross` backs out.
- **Shop & Synthesis:** `Buy`, `Try On`, `Sell`, `Synthesis` (`Costumes` / `Items`), `Mend`. `triangle` toggles
  descriptions/details; `r1`/`l1` switch tabs.
- **Party:** `Status` (`l2`/`r2` switch girls, `triangle` details, `square` skills), `Equip` (`r1` tabs, `select`
  quick actions), `Recruit` (roulette), `Dismiss`, `Clinic` (Heal).
- **Battle:** Turn-based command menu (`Fight`, `Skills`, `Defend`, `Change Clothes`, `Items`, `Formation`, `Run Away`),
  `square` shows Character Details. `triangle` in Skills/Items shows descriptions. Note: "Gaem Ovar" is the game's
  intentional joke spelling of Game Over (Japanese ガメオベラ).
- **Dungeon:** Move between rooms/nodes, search for items, trigger events/traps, or exit with `triangle` -> Exit.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.p2s`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress), `text` (Japanese, overflow, garbage,
wrong name), `wording` (reads badly, misleading). If no issues were found, write `None.`
### Notes
Controls, transitions, and anything notable observed for the next playtester.

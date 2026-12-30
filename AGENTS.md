# NUGA-CEL! Nurture Garment Celebration (PS2) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: read the SKILL.md in the folder that `python tools/skill.py` prints). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/nuga_cel_en.iso (from phase 3 on; checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this; `--slow` adds ISO rebuilds and emulator runs)
- Markers:  `python -X utf8 tools/marker.py --check` (separate `build/marker.iso`, cold boots, glyphs, width gate and evidence in `work/qa/marker/`; see `docs/re/marker.md`)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/nuga_cel_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom "rom/Nuga-Cel!.iso" --warp tools/debug/warp.lua --out work/states --jobs 3 --sav-cases "work/saves/*.ps2" --sav-route "600 -;4 start;200 -;4 start;200 -;4 start;200 -;4 start;200 -;4 start;200 -;4 start;300 -;6 circle;260 -;6 circle;60 -;6 left;30 -;6 circle;260 -;6 circle;550 -" --sav-flag 00394218=00217EC0`
- Viewer:   `python -X utf8 tools/debug/viewer.py --rom "rom/Nuga-Cel!.iso" --out work/qa/viewer --state-in work/states/ev_dialogue.p2s --event 3 --limit 20 --sheet`
- Setup:    `python -X utf8 tools/doctor_check.py` (repo wiring, guard, smoke boot of the original dump)
- Release:  `python -X utf8 tools/release.py --version X.Y` (phase 9; patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Text:     `python -X utf8 tools/batches.py fix FILE.tsv --since none` (id, English), then `lint`; reviews: `tools/review.py story --jobs 7`, `tools/findings.py`
- Graphics: `python -X utf8 tools/gfx.py GROUP` draws `gfx/GROUP.tsv` (if `gfx/mk/GROUP.py` exists, edit and run that instead of the table) with a comparison sheet, `--check` all; after a change in `tools/art2.py`: `tools/art2.py dump`
- Movies:   `python -X utf8 tools/movies.py --shots` plays the build's movies and shoots the English over them (`script/movies.tsv`)
- Names:    `python -X utf8 tools/name_check.py` (emulator, 1 to 4 minutes: name entry pages, typing, name order, save and load; `--only CASE`)
- Phase 6:  `python -X utf8 tools/phase6_check.py` (text, story verdicts still on the current script, name entry labels, graphics, movies)
- Phase 7:  `python -X utf8 tools/phase7_check.py` (build, tests and lint, phase 6, `disc_check.py`, polish ticked)
- QA tour:  order and commands in `docs/qa.md` (`tools/tour.py` story, `tools/flows.py` menus and battles, `tools/menu_view.py`, `tools/textcov.py`, `tools/texcov.py`, codex verdicts); `python -X utf8 tools/phase8_check.py` checks it all
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)

## Paths
- Original ISO: `rom/Nuga-Cel!.iso` (PS2 DVD, SLPM-55193; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: PCSX2 QA fork `qa-2` in `tools/pcsx2-headless/`, Japanese BIOS in `tools/bios/`, `tools/xdelta3/`, `tools/armips/`, `tools/mkps2iso/`: all gitignored, fetched by the skill's `fetch_emu.py` (`pcsx2-headless`, `ps2-bios`, ...); URLs in each `SOURCE.txt`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Skill quirks: `docs/skill-gotchas.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Independent slow steps (emulator runs, test files) go side by side; own analysis scripts finish in about a minute. Never drop a check to save time.
- Subagents: dispatch the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose. Independent reviews: codex through the skill's `review_agent.py`.
- Tone: the source is a CERO C slapstick comedy. Translate its innuendo faithfully, never racier than the Japanese; graphics work edits text only, never the character art.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.

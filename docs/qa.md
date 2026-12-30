# QA tour of a build

Everything runs from the repo root on `build/nuga_cel_en.iso`, headless. Two jobs at a time: each emulator takes about
0.8 GB, and with other work on the machine three of them end now and then with exit 1 for want of memory (the runners
retry). Never put `timeout` in front of a runner: it dies and its emulators stay.

1. `python -X utf8 tools/build.py`
2. States of the build (its code is in them): `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/nuga_cel_en.iso --warp tools/debug/warp.lua --out work/states_en --jobs 2`, then the same with `--resume` until it exits 0.
3. Runs and sheets (`work/qa/run/`, `work/qa/tour/`); each skips what is unchanged:
   - `tools/tour.py --jobs 2`: every line of every story script, one shot each (`play_event.lua`).
   - `tools/flows.py --jobs 2`: menus, map, battles, dungeons, endings, stress saves (`flow.lua` plays a plan of key presses). `GIVE` in a case swaps one archive entry for others of its kind (`loads.lua`), which shows all plates, armies, banners and backgrounds.
   - `tools/menu_view.py`: table strings no save reaches, swapped into the game's own windows (`swap.lua`).
   - `--jp` on tour and flows: the same on the original disc (`work/qa/tour_jp/`), for the sheets with whole screens.
4. What was seen: `tools/textcov.py strings`, then `tools/skill.py textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv`; `tools/texcov.py` for redrawn textures (`docs/gfx_unloaded.tsv`).
5. Verdicts, by codex:
   - `tools/skill.py qa_gate.py init work/qa/manifest.tsv work/qa/tour --glob "*_*.png" --build build/nuga_cel_en.iso --text-src "script/**" --export build/text.tsv --cover work/qa/cover --strings build/strings.tsv`
   - `tools/skill.py qa_gate.py todo work/qa/manifest.tsv work/qa/verdicts --out-dir work/qa/chunks`
   - `tools/skill.py vqa.py codex work/qa/chunks/chunk_NN_*.txt --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md --glossary glossary.md --jp work/qa/tour_jp`
6. `tools/centre.py` (choices, `docs/centred.tsv`), `tools/movies.py --shots`, `tools/name_check.py`, and `tools/phase8_check.py` for all of it.

`tools/skill.py qa_gate.py scope work/qa/manifest.tsv` names the scenes a new build makes stale.

# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (not started; phases 0 to 8 passed). `build/nuga_cel_en.iso` is the English game: text, font, labels, scenery, sound effects and movies.
- **Done:**
  - Phases 0–5: setup, notes in `docs/re/`, debug tool (`tools/debug/`), identity build, extraction (8,989 rows in `script/`), marker build with measured boxes (`docs/boxes.tsv`). Details: git history of this file, `docs/re/README.md`.
  - Phase 6 (Translate): `python -X utf8 tools/phase6_check.py` exits 0.
    - Text: `batches.py lint` 0 problems on 8,989 rows; every chapter has a current story-pass `ok` from codex (`work/qa/story/`).
    - Engine: proportional font, long strings in short records, English over the movies, one-byte typed names (six letters per half), names centred on their plates. One file: `tools/english.asm`; notes in `docs/re/font.md`, `docs/re/debug.md` and `docs/re/graphics.md` §6.
    - Graphics: every row of `gfx/todo.tsv` drawn at build time from `gfx/*.tsv` (generators of the large tables in `gfx/mk/`).
  - Phase 7 (Insert, fit, check): `python -X utf8 tools/phase7_check.py` exits 0. Every write goes through `tools/writes.py`; `disc_check.py`, `ref_check.py` and `fields.py` hold the result against the declared edits.
  - Phase 8 (QA in the emulator): `python -X utf8 tools/phase8_check.py` exits 0 on the build with SHA-1 `d6c9896f`; order of the steps in `docs/qa.md`. A change to code, font, graphics or tools makes all 910 sheets stale, which costs a full round (about an hour and a half); a change in `script/` only the scenes that show it.
    - Tour: every line of every story script, 190 plans through menus, map, battles, dungeons, endings and stress saves, and the table strings no save reaches, each on a sheet with a codex verdict.
    - Found and fixed: titles of the battle windows off the middle ("Recovery", "Full List", "Skills"), the prologue's narration that never became a sentence, stat panels of two tutorial pages, speaker names off the middle of their plates, the bar behind Yes/No in the formation prompt, shop signs on three dungeon maps still in Japanese, the hit lettering of skills 12 and 20, specks of Japanese beside labels of the tutorial pages, second lines of tutorial captions starting elsewhere, lone words at the end of wrapped text.
- **Open Minor findings of the reviews:** `phase7_check.py` runs neither `boxes.py` on English placements nor a branch-target check on the patched spans. "Buy" and "Cancel" under the shop list stand 4 px further right than the Japanese labels.
- **Next (phase 9):** release zip with `tools/release.py --version X.Y` (from the skill's `assets/release.py`), agent playtest of every chapter on the release candidate, 4 page screenshots in `docs/screenshots/`, base ROM hashes in the README. Never publish.
- **Coverage limits:** the tour jumps between lines and gives itself items, so it proves the text and pictures, not that a whole playthrough works; that is the phase 9 playtest. The save title in the console's own memory-card browser was not looked at. Strings and textures no run shows, each with its reason: `docs/text_unshown.tsv`, `docs/gfx_unloaded.tsv`.
- **Not tested:** typing on a real keyboard in the emulator window (`humanqa.py play`): unattended run, only scripted input was checked.
- **Open bugs:** none known in the English. The seven trap messages ("The trap reduced HP.") never show: the script draws them after closing its window, on the Japanese disc too. A cold boot sometimes ends without a message, on the original disc as often as on the build, so it is the emulator (`docs/skill-gotchas.md`). The runners retry.
- **Waiting on the user** (nothing blocks; sensible defaults are in place):
  - Names follow the Latin spellings on the shirts in the opening movie (Rayre, Selena, Kurette).
  - Readings of a few staff names are our best guess: Masahito Tochio, Konomi Mashimo, Dai Fukutani and others in `script/movies.tsv`. "Vi-vo" comes from a secondary source.
  - Chiyo's surname is read Nagase; "Green Seeds" for グリーンシーズ; Selena says "Onee-sama".
  - The hero's random and typed names are at most six letters (the save record's size).
  - Four scenery textures stay as they are because nothing on them can be read (`keep` rows in `gfx/todo.tsv`). "Close to You / Bunkyo Shops" on the rusty sign (`model_9_103`) is partly a guess: rust hides the Japanese.
  - The name cards in the opening and the "strip" armband in the prologue stay Japanese art with an English caption, because the lettering is part of the painted picture. For the same reason the 会 (student council) on the armband of Maya's school costume stays, and so do the company logos in the credits.
  - Text in bubbles types at the Japanese speed per letter, so an English line takes about twice as long to appear; a button press shows it at once, as in the original.
  - Of the last review rounds' Minor remarks, those that were only taste were not applied (marked in `docs/polish.md`).

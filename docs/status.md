# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (not started). `build/nuga_cel_en.iso` is the English game: text, font, labels, scenery, sound effects and movies.
- **Done:**
  - Phases 0–5: setup, notes in `docs/re/`, debug tool (`tools/debug/`), identity build, extraction (8,989 rows in `script/`), marker build with measured boxes (`docs/boxes.tsv`). Details: git history of this file, `docs/re/README.md`.
  - Phase 6 (Translate): `python -X utf8 tools/phase6_check.py` exits 0.
    - Text: `batches.py lint` 0 problems on 8,989 rows; every chapter has a current story-pass `ok` from codex (`work/qa/story/`).
    - Engine: proportional font, long strings in short records, English over the movies, one-byte typed names (six letters per half). One file: `tools/english.asm`; notes in `docs/re/font.md` and `docs/re/graphics.md` §6.
    - Graphics: every row of `gfx/todo.tsv` drawn at build time from `gfx/*.tsv` (generators of the large tables in `gfx/mk/`).
  - Phase 7 (Insert, fit, check): `python -X utf8 tools/phase7_check.py` exits 0: build, tests and lint, phase 6, `tools/fields.py`, `tools/disc_check.py`, `docs/polish.md` fully ticked. `tools/name_check.py` last passed on the build before the review fixes.
  - Phase 7 review fixes (the three Important findings):
    - `disc_check.py`: the build must equal a fresh application of the edits byte for byte; declared ranges, growth and font cells are checked and may not overlap.
    - `tools/ref_check.py`: follows every pointer in the built files, looks for readers of the old Japanese, and runs `jp_left` over the executable and text members. Every run left has a reason in `tools/jp_left.tsv`.
    - `tools/fields.py`: format strings are measured with the widest real names, full-width numbers, icons, scale changes and all 90 recipes (`tools/recipes.tsv`). This found and fixed an overflowing synthesis line (`elf_38EEB0`) and a missing space in "Name's HP restored" (`elf_38FB28`).
  - Phase 7 second review fixes (its three Important findings; the ISO is byte-identical to the one before them):
    - Every write goes through `tools/writes.py`; `disc_check.py` holds the log against the built files (still there, began from the Japanese bytes, no two overlap, nothing else differs). `ref_check.py` checks each installed jump and the assembled routines.
    - A script pointer has to land on a string block with a sound header inside the script's declared size.
    - The single-name prompt (`elf_390670`) is measured with ten letters; rows are counted on the filled layout, per `#Pos` field.
  - Open Minor findings of the phase 7 reviews:
    - `batches.stub()` (orphaned word) runs before wrapping, so about 145 wrapped rows end on a lone word.
    - A line exactly at the box limit before `#n` is accepted (162 placements): watch in phase 8 for a skipped line.
    - `phase7_check.py` runs neither `boxes.py` on English placements nor a branch-target check on the patched spans.
  - Seen in the emulator: 36 of 36 scenes (`work/qa/en/`, before the phase 7 text fixes) and all four movies (`work/qa/movies/`; 0003 re-shot after its subtitle fixes).
- **Next (phase 8):**
  1. Set the phase 8 check in `docs/status.json` to the real command; make the manifest from a new tour of this build (`--jobs 3`, then `--resume`).
  2. Not yet seen in the game: strings built from parts (`elf_38EEB0` synthesis line, events 204 and 205 with `#X[-20]`), result banners, roulette, and the sound effects `11effect_20` (SL / A / SH!, three pieces that must line up) and `11effect_12` (BAM, POW, THUD, WHAM, wider than the single letters they replace). Seen and right: SMASH, SLASH, STAB, BOOM, MISS, also from mirrored textures.
  3. Stress saves: typed names can now be as wide as "WWWWWW".
- **Coverage limits:** 36 scenes and the movies were looked at, not every line. Rare messages, the save title in the BIOS browser and substituted names are for phase 8.
- **Not tested:** typing on a real keyboard in the emulator window (`humanqa.py play`): unattended run, only scripted input was checked. The single-name mode of the name entry (10 letters, a script command) has no test case: no scene that opens it is known.
- **Open bugs:** none known. A cold boot sometimes ends without a message, on the original disc as often as on the build, so it is the emulator (`docs/skill-gotchas.md`). Use `--jobs 3`, then `--resume`.
- **Waiting on the user** (nothing blocks; sensible defaults are in place):
  - Names follow the Latin spellings on the shirts in the opening movie (Rayre, Selena, Kurette).
  - Readings of a few staff names are our best guess: Masahito Tochio, Konomi Mashimo, Dai Fukutani and others in `script/movies.tsv`. "Vi-vo" comes from a secondary source.
  - Chiyo's surname is read Nagase; "Green Seeds" for グリーンシーズ; Selena says "Onee-sama".
  - The hero's random and typed names are at most six letters (the save record's size).
  - Four scenery textures stay as they are because nothing on them can be read (`keep` rows in `gfx/todo.tsv`). "Close to You / Bunkyo Shops" on the rusty sign (`model_9_103`) is partly a guess: rust hides the Japanese.
  - The name cards in the opening and the "strip" armband in the prologue stay Japanese art with an English caption, because the lettering is part of the painted picture.
  - Of the last two review rounds' Minor remarks, those that were only taste were not applied (marked in `docs/polish.md`).

# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check (not started). `build/nuga_cel_en.iso` is the English game: text, font, labels, scenery, sound effects and movies.
- **Done:**
  - Phases 0–5: setup, notes in `docs/re/`, debug tool (`tools/debug/`), identity build, extraction (8,989 rows in `script/`), marker build with measured boxes (`docs/boxes.tsv`). Details: git history of this file, `docs/re/README.md`.
  - Phase 6 (Translate): `python -X utf8 tools/phase6_check.py` exits 0.
    - Text: `batches.py lint` 0 problems on 8,989 rows. Batches reviewed by codex; three story rounds, last one 22 of 22 chapters `ok` without Critical or Important findings (`work/qa/story/`).
    - Engine: proportional font, long strings in short records, English over the movies. One file: `tools/english.asm`; notes in `docs/re/font.md` and `docs/re/graphics.md` §6.
    - Graphics: every row of `gfx/todo.tsv` drawn at build time from `gfx/*.tsv`. A second survey added event pictures, battle stages and sound effects that the first had missed (`docs/re/graphics.md` §7). The large tables are written by the generators in `gfx/mk/`.
    - Seen in the emulator from a cold boot: 36 of 36 scenes (`work/qa/en/`) and all four movies (`work/qa/movies/`).
- **Next (phase 7):**
  1. Name entry (`0x37D310`–`0x37DA9C`, `docs/re/text.md`). The grid still opens on kana with 英 数 記 難, and a typed name holds three full-width letters per half. Everything on the page is data, so put A–Z with both cases, digits and signs on the first page. Then look at storing one-byte letters: the field holds 6 bytes, and random names already use six letters. Not a "technical limit" until the store at `0x223730` and its callers are read.
  2. `docs/polish.md`: 54 open remarks of the last story round, all Minor. Apply or reject each, then tick it. An edit makes its chapter's verdict stale: re-run `batches.py chapters`, `qa_gate.py init` and `tools/review.py story --jobs 7` once at the end, or `phase6_check.py` fails.
  3. `romdiff.py`-style check that nothing outside the allowed ranges is written; set the phase 7 check in `docs/status.json`.
  4. Look at in the game: strings built from parts (`elf_38EEB0` synthesis line, `elf_383CF0` save title with surname and given name, events 204 and 205 with `#X[-20]`), result banners, roulette, and the sound effects not seen yet: `11effect_20` (SL / A / SH!, three pieces that must line up) and `11effect_12` (BAM, POW, THUD, WHAM, wider than the single letters they replace). Seen and right: SMASH, SLASH, STAB, BOOM, MISS, also from mirrored textures.
- **Coverage limits:** 36 scenes and the movies were looked at, not every line. Rare messages, the save title in the BIOS browser and substituted names are for phase 8.
- **Not tested:** typing on a real keyboard in the emulator window (`humanqa.py play`): unattended run, only scripted input was checked.
- **Open bugs:** none known. With eight emulators at once, 2 of 36 cold boots (`battle`, `party_heal`) ended without a message; both passed 4 of 4 when repeated alone, so it is taken for an emulator failure. Use `--jobs 3`.
- **Waiting on the user** (nothing blocks; sensible defaults are in place):
  - Names follow the Latin spellings on the shirts in the opening movie (Rayre, Selena, Kurette).
  - Readings of a few staff names are our best guess: Masahito Tochio, Konomi Mashimo, Dai Fukutani and others in `script/movies.tsv`. "Vi-vo" comes from a secondary source.
  - Chiyo's surname is read Nagase; "Green Seeds" for グリーンシーズ; Selena says "Onee-sama".
  - The hero's random names are at most six letters.
  - Four scenery textures stay as they are because nothing on them can be read (`keep` rows in `gfx/todo.tsv`). "Close to You / Bunkyo Shops" on the rusty sign (`model_9_103`) is partly a guess: rust hides the Japanese.
  - The name cards in the opening stay Japanese art with an English caption, because the lettering is part of the painted picture.

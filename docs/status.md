# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check (not started). `build/nuga_cel_en.iso` is the English game: text, font, labels, scenery, sound effects and movies.
- **Done:**
  - Phases 0–5: setup, notes in `docs/re/`, debug tool (`tools/debug/`), identity build, extraction (8,989 rows in `script/`), marker build with measured boxes (`docs/boxes.tsv`). Details: git history of this file, `docs/re/README.md`.
  - Phase 6 (Translate): `python -X utf8 tools/phase6_check.py` exits 0.
    - Text: `batches.py lint` 0 problems on 8,989 rows. Batches reviewed by codex; three story rounds, last one 22 of 22 chapters `ok` without Critical or Important findings (`work/qa/story/`).
    - Engine: proportional font, long strings in short records, English over the movies. One file: `tools/english.asm`; notes in `docs/re/font.md` and `docs/re/graphics.md` §6.
    - Graphics: every row of `gfx/todo.tsv` drawn at build time from `gfx/*.tsv`. A second survey added event pictures, battle stages and sound effects that the first had missed (`docs/re/graphics.md` §7). The large tables are written by the generators in `gfx/mk/`.
    - Review of the phase, all three Important findings fixed: "Experience" in full (its sprite record was widened too), Old School Suit (Tag), the hero's given name first in all three places, English page selectors in a name entry that opens on the letters. `python -X utf8 tools/name_check.py` tests every page switch, typing, saving and loading (`work/qa/name/`). Batches b029, b030 and b034 were reviewed again: approved.
    - Seen in the emulator from a cold boot: 36 of 36 scenes (`work/qa/en/`) and all four movies (`work/qa/movies/`).
- **Next (phase 7):**
  1. Name entry: a typed name still holds only three full-width letters per half, while random names hold six one-byte letters. Not a technical limit: the field is 6 bytes. To store one-byte letters, change the functions around the typed name at `0x1983F50`, all read and short: store `0x2220C0`, erase and L1/R1 `0x2221F0`, load `0x222530`, trim `0x223300`, cursor `0x222D00`, next place `0x223260`, drawing `0x222F00`. Then extend `tools/name_check.py`.
  2. `docs/polish.md`: 62 open remarks, all Minor (54 of the last story round, 8 on costume and character names). Apply or reject each, then tick it. An edit makes its chapter's verdict stale: re-run `batches.py chapters`, `qa_gate.py init` and `tools/review.py story --jobs 7` once at the end, or `phase6_check.py` fails.
  3. `romdiff.py`-style check that nothing outside the allowed ranges is written; set the phase 7 check in `docs/status.json`.
  4. Two Minor remarks of the phase 6 review: some prologue subtitles are 61 letters long or run at 19–20 letters per second (`script/movies.tsv` lines 12, 14, 15, 18; aim for 40 and 15), drawn plain on a 97-pixel black bar instead of outlined; and `gfx.py --check` does not test for pixels changed outside the declared rectangles (67 textures, for example `minku_122_102_s09`; the skill's `rectcover.py --new`).
  5. Look at in the game: strings built from parts (`elf_38EEB0` synthesis line, events 204 and 205 with `#X[-20]`), result banners, roulette, and the sound effects not seen yet: `11effect_20` (SL / A / SH!, three pieces that must line up) and `11effect_12` (BAM, POW, THUD, WHAM, wider than the single letters they replace). Seen and right: SMASH, SLASH, STAB, BOOM, MISS, also from mirrored textures.
- **Coverage limits:** 36 scenes and the movies were looked at, not every line. Rare messages, the save title in the BIOS browser and substituted names are for phase 8.
- **Not tested:** typing on a real keyboard in the emulator window (`humanqa.py play`): unattended run, only scripted input was checked.
- **Open bugs:** none known. With eight emulators at once, 2 of 36 cold boots (`battle`, `party_heal`) ended without a message; both passed 4 of 4 when repeated alone. It also happens with three at once, on the original disc as often (4 of 15 runs) as on the build (2 of 9), so it is the emulator (`docs/skill-gotchas.md`). Use `--jobs 3`, then `--resume`.
- **Waiting on the user** (nothing blocks; sensible defaults are in place):
  - Names follow the Latin spellings on the shirts in the opening movie (Rayre, Selena, Kurette).
  - Readings of a few staff names are our best guess: Masahito Tochio, Konomi Mashimo, Dai Fukutani and others in `script/movies.tsv`. "Vi-vo" comes from a secondary source.
  - Chiyo's surname is read Nagase; "Green Seeds" for グリーンシーズ; Selena says "Onee-sama".
  - The hero's random names are at most six letters.
  - Four scenery textures stay as they are because nothing on them can be read (`keep` rows in `gfx/todo.tsv`). "Close to You / Bunkyo Shops" on the rusty sign (`model_9_103`) is partly a guess: rust hides the Japanese.
  - The name cards in the opening stay Japanese art with an English caption, because the lettering is part of the painted picture.

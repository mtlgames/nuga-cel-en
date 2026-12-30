# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (passed). v1.0 published 2026-12-31: https://github.com/mtlgames/nuga-cel-en/releases/tag/v1.0, repo public. Patched ISO SHA-1 `d6c9896f84916db374675bc86b8d393b9a3a291b`, CRC32 `027A3A5F`; `release/Nuga_Cel_EN_v1.0.zip` stays local too.
- **Cleaned 2026-12-31** with `clean.py --yes`: `build/`, emulator runs, `tools/armips/`, `tools/pcsx2-headless/` and `tools/xdelta3/` are gone. Before building or testing: `python -X utf8 tools/skill.py fetch_emu.py pcsx2-headless` (also `armips`, `xdelta3`), then `tools/build.py`. Dump, BIOS, saves, scene states and QA verdicts were kept.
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
  - Phase 9 (Release): `python -X utf8 tools/release.py --version 1.0 --force` exits 0.
    - Release archive: `release/Nuga_Cel_EN_v1.0.zip` (1,199,713 bytes, SHA-1 `c7cd1283b45ab0c3f2936e8676477fce2239cea8`) holding `Nuga_Cel_EN_v1.0.xdelta` (1,195,718 bytes, SHA-1 `7ae7b1d1528df6c6814676874b05e59f09e9b4d5`, re-applied byte-exact to clean original, `patchaudit.py` 0 original data, 2.4 MB carried) and filled `README.md`.
    - Release gates: build, `check.py`, cold-boot smoke, `disc_check.py` (431 kept Japanese runs with reasons), `qa_gate.py` (910 tour sheets + 22 story chapters, 0 stale), 4 page screenshots committed in `docs/screenshots/` (`01-title.png`, `02-dialogue.png`, `03-battle.png`, `04-menu.png`), `textcover.py` (8,475/8,491 shown, 16 waived), `tools/windows.py --check` (19,960 placements across 63 measured boxes, 0 problems), `docs/polish.md` and `docs/bugs.md` all ticked, `README.md` / `docs/README.md` placeholder-free with verified base disc hashes, `tools/debug_off.py` clean.
    - Agent playtest: 17 `play.py` sessions across cold boot, name entry, prologue, all World Map/Shop/Party/System menus, full battle, dungeon, Chapters 2–10, Good & Bad Endings + Credits + Clear Data save, Gallery, and Game Over; all 7 reported items triaged and ruled in `docs/bugs.md` (zero unfixed translation bugs).
- **Open Minor findings of the reviews:** `phase7_check.py` runs neither `boxes.py` on English placements (now gated in Phase 9 via `tools/windows.py --check`) nor a branch-target check on the patched spans. "Buy" and "Cancel" under the shop list stand 4 px further right than the Japanese labels.
- **Next:** Player bug reports (`gh issue list --label bug`). No person has played the game from start to finish yet.
- **Coverage limits:** the tour jumps between lines and gives itself items, and the 17 chapter playtests cover every chapter and system flow interactively; the save title in the console's own memory-card browser was not looked at. Strings and textures no run shows, each with its reason: `docs/text_unshown.tsv`, `docs/gfx_unloaded.tsv`.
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

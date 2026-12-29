# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). The current build is the unedited Japanese game.
- **Done:**
  - Phase 0: emulator (`pcsx2-headless` qa-2), BIOS and patch tools fetched; `tools/doctor_check.py` green; boot route reaches the title menu.
  - Phase 1 (Research and recon): complete and verified in `docs/re/` (`disc.md`, `containers.md`, `text.md`, `font.md`, `graphics.md`).
    - Disc: ISO9660+UDF 1.02, no hardcoded LBAs (`FC.DIR` + ISO paths), 32 MB `DUMMY.DAT` tail; ELF `SLPM_551.93` has unused `PH[1]` at `0x01985000` before `InitHeap` (`0x001001D0`).
    - Containers: all uncompressed (`.UNI` 20-sector header, `CLC2`, `CL3L`, `STCM2L`, `SDL `, `TLL000`, `ART2` 4bpp/8bpp CSM1-swizzled, `CO2R`).
    - Text in four sources including the debug menu in MINKU 1 and the Latin name-entry grid at `0x0037D9C0`. See phase 4 for the verified counts. All 14 `#...` control codes verified from `0x00203570..0x00204060`.
    - Font: native 1-byte ASCII renderer via `HalfFont` (`01_MINKU.UNI:0`) + `0x0029FB20` lookup table, fixed 14 px advance at `0x002045D8` (clean 1-hook VWF target); embedded 904 KB SJIS font at `0x0029FCA0`.
    - Graphics survey: all Japanese `ART2` textures mapped across `01_MINKU`, `06_TAKA`, `07_FUZZY`, `MEMORY`, and `CG` (28 area banners `3601..3628` + 17 tutorial screenshots `3917..3940`), with all 26 UI duplicate copies listed; all 5 `.SFD` movies cataloged (`0003.SFD` voiced prologue with burned-in JP subs; `0004`/`0005.SFD` credits).
  - Phase 2 (Debug tool): complete and verified (`39/39 ok`, 36 cold-boot scenes + 3 edited PS2 memory card saves via `scene_states.py regen`).
    - `tools/debug/warp.lua` + `tools/debug/scenes.tsv`: hooks `MainScript` load (`0x0012771C`), `g_SaveData` (`0x00393AB0` -> `0x003B1C80`), World Map state ptr (`0x00394218`), Name Entry (`0x00394208`), Gallery MC bypass (`0x00213A04`), Battle actors (`0x00712610`, stride `0x540`), and `GOD`/`NOENC`/`FAST` cheats; covers all 36 screens (boot/title/name-entry/gallery/load/debug-menu, World Map + all 15 submenus incl. shop/try-on/sell/item-synth/costume-synth/status/equip/recruit/dismiss/heal/info/options/save, formation, battle/skills/victory-result, dungeon, prologue/tutorial/dialogue/choice/synth-tutorial, good/bad endings, and both game overs).
    - `tools/debug/save.py` + `tools/debug/save_layout.md` + `tests/test_debug_save.py`: edits `BISLPM-55193FILE01/dat01.dat` (`0x13C5C` bytes, no in-file checksum) inside 8 MB `.ps2` memory cards with full PS2 16-byte page ECC recomputation; verified against `work/saves/{base,rich,late_day}.ps2` cold-booting through Title → Continue to World Map.
    - `tools/debug/viewer.lua` + `tools/debug/viewer.py`: hooks `OP 0x00CD` (`0x001CCA00` / `0x001CCD44 -> 0x002032D0`) to display any string IDs through the game's own dialogue box (cold boot or `--state-in work/states/ev_dialogue.p2s`), logging `TEXT <id>` and saving shots/sheets.
  - Phase 3 (Identity build) passed. `python -X utf8 tools/build.py --identity` rebuilds all 38 files, including 6,481 members of 11 UNI archives, and compares every byte before saving `build/identity.iso`. Keep this path independent of translation edits. See `docs/re/disc.md` for the ISO9660 short name fix.
    - `python -X utf8 tools/check.py --slow` passed all 11 tests including the independent SHA-1 comparison. The default `build/nuga_cel_en.iso` matched `rom.sha1` and cold-booted to the title menu (`work/qa/smoke/final.png`).
  - Phase 4 (Extract) passed. `python -X utf8 tools/extract.py --check` verified 8,989 rows in 184 banks against the original disc. `python -X utf8 tools/check.py --slow` passed all 17 tests. The dump command without `--check` only creates missing files.
    - `script/` contains 6,203 event rows (6,265 nonempty physical strings + 16 empty speaker slots across 213 members), 83 MINKU rows, 1,912 SDL fields, 379 tooltip slots, 359 ELF literals and 53 name-entry records. See `docs/re/text.md` for the schema, coverage and exclusions.
- **Next:** Phase 5. Keep the identity path independent. Implement marker insertion for the 8,533 editable rows, including all duplicate `members`. Review the 456 protected rows against real screens, particularly the keyboard and diagnostic labels. Test the font/VWF decision on a cold boot, measure each box in-game and run the skill's `boxes.py` width gate before translation. The JSON `max` is the original byte budget.
- **Not tested:** typing on a real keyboard in the emulator window (`humanqa.py play`): unattended run, only scripted input was checked.
- **Open bugs:** none.
- **Waiting on the user:** nothing.

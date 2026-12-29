# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started; phase 1 is done). No build yet.
- **Done:**
  - Phase 0: emulator (`pcsx2-headless` qa-2), BIOS and patch tools fetched; `tools/doctor_check.py` green; boot route reaches the title menu.
  - Phase 1 (Research and recon): complete and verified in `docs/re/` (`disc.md`, `containers.md`, `text.md`, `font.md`, `graphics.md`).
    - Disc: ISO9660+UDF 1.02, no hardcoded LBAs (`FC.DIR` + ISO paths), 32 MB `DUMMY.DAT` tail; ELF `SLPM_551.93` has unused `PH[1]` at `0x01985000` before `InitHeap` (`0x001001D0`).
    - Containers: all uncompressed (`.UNI` 20-sector header, `CLC2`, `CL3L`, `STCM2L`, `SDL `, `TLL000`, `ART2` 4bpp/8bpp CSM1-swizzled, `CO2R`).
    - Text: 4 sources (`05_EVENT.UNI` 6,413 JP strings across 213 `STCM2L` [152 unique], `01_MINKU.UNI` 81 JP strings incl. leftover debug menu in `id=1`, `02_SD.UNI` 16 `SDL ` tables + 378 `TLL000` tooltips, `SLPM_551.93` ~358 `.rodata` strings + name-entry tables with English `A-Z`/`a-z` at `0x0037D9C0`). All 14 `#...` control codes verified from `0x00203570..0x00204060`.
    - Font: native 1-byte ASCII renderer via `HalfFont` (`01_MINKU.UNI:0`) + `0x0029FB20` lookup table, fixed 14 px advance at `0x002045D8` (clean 1-hook VWF target); embedded 904 KB SJIS font at `0x0029FCA0`.
    - Graphics survey: all Japanese `ART2` textures mapped across `01_MINKU`, `06_TAKA`, `07_FUZZY`, `MEMORY`, and `CG` (28 area banners `3601..3628` + 17 tutorial screenshots `3917..3940`), with all 26 UI duplicate copies listed; all 5 `.SFD` movies cataloged (`0003.SFD` voiced prologue with burned-in JP subs; `0004`/`0005.SFD` credits).
- **Next:** Phase 2 (Debug tool): build `tools/debug/` warp/state generator (`scene_states.py regen tools/debug/scenes.tsv ...`), leveraging the leftover developer debug menu in `01_MINKU.UNI` `id=1` (`main.DAT`: script launcher, CG check, battle select, world map warp, formation with all costumes) and EE RAM/Lua hooks, plus edited save cases and a string viewer.
- **Not tested:** typing on a real keyboard in the emulator window (`humanqa.py play`): unattended run, only scripted input was checked.
- **Open bugs:** none.
- **Waiting on the user:** nothing.

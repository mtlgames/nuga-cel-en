# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `pipeline.md` (Extract, tbl.py): two decimal digits inside a native control like `#I[12]` look like a hex byte escape. The local `GameTable` quotes the opening bracket for the encoder while retaining the original command in JSON.

- `pipeline.md` (Identity build, PS2): mkps2iso 1.1.1 preserved the UDF name but expanded the original ISO9660 alias `SOUNDM~1.IRX` to `SOUNDMOD_HD.IRX`. Restore the short record and both directory lengths for a byte match (see `docs/re/disc.md`).
- `translation.md` / `SKILL.md` (Step 0): with context-mode installed, a Bash result or whole-file Read above ~4 KB comes back as a stub; read files in line ranges and split shell output into small calls.
- `emulator-qa.md` (emu.py `--selfcheck`): on this PS2 disc Start at frame 900 meets a black screen; the built-in retry with start, circle and cross then passes.
- `emulator-qa.md` (`pcsx2-headless` parallel `scene_states.py regen`): `--jobs 4` occasionally hits a frame-1 exit 1 startup failure on Windows; `--jobs 3` ran 39/39 cleanly.
- `platform-ps2.md` (PS2 Memory Card `.ps2` save editing): an 8 MB PCSX2 `.ps2` image stores 16-byte Hamming ECC after every 512-byte page (528-byte raw pages), and a brand-new PCSX2 card is unformatted until formatted in-game; save editors must traverse the PS2 MC FAT and recompute page ECC on every written page.

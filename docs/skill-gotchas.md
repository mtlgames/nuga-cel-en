# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `platform-ps2.md` (ELF growth): bump the initialized libc sbrk word as well as InitHeap. A clean boot still lost the first 4 KB of relocated strings to the file cache. Compare PH[1] to live eeMemory.bin.
- `emulator-qa.md` (battle warps): loaded archive sizes affect heap addresses. Use the battle context pointer at 0x394254. The main script flag alone passed with victory still on the command menu.
- `emulator-qa.md` (viewer reruns): a v*.png input glob reads viewer_sheet.png on the second run. Match only numbered shots.
- `emulator-qa.md` (SetText hooks): preserve the engine-generated Scale, Speed and Pos prefix when swapping dialogue payloads. Without the inset, the viewer placed line one 36 px above the normal speech text.

- `pipeline.md` (Extract, tbl.py): two decimal digits inside a native control like `#I[12]` look like a hex byte escape. The local `GameTable` quotes the opening bracket for the encoder while retaining the original command in JSON.

- `pipeline.md` (Identity build, PS2): mkps2iso 1.1.1 preserved the UDF name but expanded the original ISO9660 alias `SOUNDM~1.IRX` to `SOUNDMOD_HD.IRX`. Restore the short record and both directory lengths for a byte match (see `docs/re/disc.md`).
- `translation.md` / `SKILL.md` (Step 0): with context-mode installed, a Bash result or whole-file Read above ~4 KB comes back as a stub; read files in line ranges and split shell output into small calls.
- `emulator-qa.md` (emu.py `--selfcheck`): on this PS2 disc Start at frame 900 meets a black screen; the built-in retry with start, circle and cross then passes.
- `emulator-qa.md` (`pcsx2-headless` parallel `scene_states.py regen`): `--jobs 4` occasionally hits a frame-1 exit 1 startup failure on Windows; `--jobs 3` ran 39/39 cleanly.
- `platform-ps2.md` (PS2 Memory Card `.ps2` save editing): an 8 MB PCSX2 `.ps2` image stores 16-byte Hamming ECC after every 512-byte page (528-byte raw pages), and a brand-new PCSX2 card is unformatted until formatted in-game; save editors must traverse the PS2 MC FAT and recompute page ECC on every written page.

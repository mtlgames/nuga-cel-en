# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `platform-ps2.md` (disc compare): `dumps2iso` writes some names in upper case (`SLPM_551.93`, `02_SD.uni`); match them case-blind, or a per-file allow list silently applies to nothing and every byte reads as stray.
- `translation.md` (review rounds): each story round after the gate passes adds Minor remarks, many reversing the last round's. Apply real faults, tick the rest as taste, and stop.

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
- `graphics.md` (Survey): a survey that clears an archive must have looked at it. Event pictures, battle stages and 36 sound effects were listed as having no Japanese; the first tour of the English build showed them. Make contact sheets of every texture, also of art archives.
- `pipeline.md` (Checks): `batches.py check` passes with untranslated rows; only `lint` lists missing English. Use `lint` in the phase 6 check.
- `emulator-qa.md` (emu.py `--var`): `FRAMES` is the driver's own global; a script variable of that name stops the run early. Use another name.
- `emulator-qa.md` (`pcsx2-headless` parallel): with `--jobs 8` 2 of 36 cold boots died partway without a message; the same scenes passed 4 of 4 on their own. Rerun with `--resume` before looking for a bug.
- `translation.md` (Voiced FMV): text can be drawn over a PS2 movie at the player's return. The player has no new picture on every second frame, so draw then too, and into the movie's own layer, after its tiles.
- `translation.md` (Story pass): an `ok` verdict still lists new minor remarks each round. Stop at a round without Critical or Important findings; every later edit makes its chapter stale.
- `emulator-qa.md` (`pcsx2-headless`): it also dies midway with `--jobs 3`: exit 1, empty stderr, no `final frame` in the log. The same 2,085-frame plan died in 4 of 15 runs on the original disc and 2 of 9 on the English build (another project ran six emulators at the time). Before blaming the patch, repeat the plan on the original; retry only runs with that signature, and print each retry.
- `graphics.md` (Edit and re-import): a label that fits its cell in the texture can still be cut on one screen: sprite records in the ELF hold their own u, v, w, h. "Experience" passed the fit check and lost its last letter on the result cards. Shoot every screen that shows a widened label.
- `translation.md` (name order): search the code for uses of the name fields, not only the script for `%s%s`. An ASCII-only format string has no row in the script, so the third place that shows the hero's name was missed twice.
- `emulator-qa.md` (guard): a heredoc into a `.py` or `.tsv` file is blocked and takes the whole command with it; use the file-edit tool for each new source file.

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
- `emulator-qa.md` (guard): a heredoc into a `.py` or `.tsv` file is blocked and takes the whole command with it; use the file-edit tool for each new source file. The words `sed -i` anywhere in a command do the same.
- `emulator-qa.md` (hooks): to see art no route reaches (place names, army names, banners, backgrounds), hook the archive's request function and hand it another entry of the same kind. One run then shows a whole set, in the game's own layout. Change the first request, not the table lookup: a queue looks the entry up twice.
- `emulator-qa.md` (§Text coverage): do the same count for graphics: log every archive entry the game loads and compare it with the list of redrawn textures. It lists the rows nobody has seen.
- `emulator-qa.md` (jumping into a script): start after the line before the target, so the portrait and name plate calls run. Jumps to the line itself gave wrong names, and codex reported them as translation bugs.
- `emulator-qa.md` (typewriter text): `#Speed` codes inside a line leave half of it undrawn in a shot at a fixed delay; zero them in the test script.
- `emulator-qa.md` (idle priority): emulators started by `emu.py` get no CPU while another project runs `ocr_jp.py` (4 processes, 20 cores): boots end with exit 124 after 0 to 13 s of CPU time. Wait for it, then `--resume`.
- `pool.py`: killing the runner (`timeout 100 python flows.py`) leaves its emulators alive, writing into the run folder of the next try. Stop the tree by PID instead.
- `graphics.md` (Edit and re-import): a sound effect cut into pieces (ズ, バ, ッ) is moved, turned and repeated piece by piece by the game. Film the hit every 4 frames before splitting an English word over them.
- `graphics.md` (Survey): big pictures count too: three dungeon maps were full of shop signs and had been cleared as backgrounds.
- `pipeline.md` (centred names): a box can centre its text by byte count, which only fits full-width letters. Look at one short and one long name with narrow letters (Lily, Murasaki) before calling a plate done.
- `pipeline.md` (automatic wrap): a position code at the start of a line (`#X[-20]`) holds for that line only. A wrapper that adds breaks has to repeat it, or the second line starts elsewhere.
- `graphics.md` (Edit and re-import): after the redraws, scan for strokes of the original just outside each cleared rectangle (`rectcover.py` against original and result). Reviewers saw the specks on 2 of 9 pages.
- `emulator-qa.md` (story tours): a script that mashes the button while nothing is drawn closes the next line a few frames after it opens. The line counts as drawn, but no shot shows it (90 of 4,900 lines here). Count a line as covered only when its own shot exists.
- `emulator-qa.md` (centred highlight): the x of an option can place both its text and its highlight bar. Moving it centres nothing; look for the bar's own offset, and measure ink against the bar, not against a guess.
- `qa_gate.py`: run `init` after the last text change and before the review. Verdicts written before `init` count as older than the sheet and are dropped.
- `emulator-qa.md` (story tours): a script that jumps between lines can stay on a black screen (fade-in skipped) or lose its fights and take the defeat branch, and still log every line as drawn. Look for shots without the name plate or bubble, and check the fights end in a victory.
- `emulator-qa.md` (cheats): refill the HP the fight uses, not the character sheet's; compare the number on the screen with the one written.
- `graphics.md` (Edit and re-import): when a cleared label is filled with columns from elsewhere, make sure those columns are empty in every variant of the picture: the same panel on another page had numbers there.
- `emulator-qa.md` (story tours): a runner that presses the button during quiet stretches closes a line in the frame it opens, and its shot shows the scene without a bubble. Measure the longest gap between two lines first (here 400 frames) and press only after it; then list the shots without a name plate, by script, and look at them.

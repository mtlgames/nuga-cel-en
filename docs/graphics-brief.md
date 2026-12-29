# Graphics brief - NUGA-CEL! Nurture Garment Celebration (PS2)

You redraw Japanese text drawn as graphics (labels, plates, panels) in English for a fan patch.
Work only on the groups named in your dispatch, one at a time, each finished before the next.
Do all the drawing yourself; do not dispatch subagents. Edit the lettering only, never the character art.

## Read first
1. `python -X utf8 tools/gfx.py --help` (the generator and its TSV format), `gfx/menu.tsv`, `gfx/status.tsv` if present,
   `gfx/styles.json`: how this game's labels are made. Use those styles; don't invent another approach.
2. `gfx/todo.tsv`: your rows (`<group>:` in the last column). Look at every texture yourself: the list may miss a label.
   `work/gfx/jp/<key>.png` is the original.
3. `docs/gfx_cells.tsv`: `texture<TAB>u,v,w,h` = the pieces the game cuts out of a sheet (`texture` is the last part of
   the key, with underscores). A label must stay inside its cell; the cell's free space around the Japanese is yours. A
   label that isn't listed: stay inside the Japanese ink box, or up to a clean plate's edge on a whole panel.
4. `glossary.md` (names and the menu terms at the end) and `script/elf.json`: the same term as in the text menus.

## You may write only
`gfx/<group>.tsv`, `gfx/<group>.json` (extra styles, same format as styles.json). Scratch goes to `work/gfx/`. Don't edit
tools, the build, the glossary or another group's files; don't run the build or an emulator; don't commit. If you need
a change to shared code, describe it in your report.

## Style
- One font (Fredoka), one size, colour and outline per label class: the same label on two panels looks the same.
- Match the original's colours, outline and position. Measure colours in the PNG, don't guess.
- Full words. Squeeze (`xmin` down to 0.75) or a smaller size before a shorter word; stat columns are fixed as HP, Atk,
  Def, Mag, Res, Spd. If a full word can't fit, report the shortest wording you'd accept.
- Rebuild the background behind the Japanese (`rows`, `cols`, `copy:x,y` from a clean spot, `ink`, `cv`): no smear, no
  rest of a stroke, no flat patch over a pattern. For a repeating pattern `copy` from one period away is best.
- Keep a clean gap to icons, frames and the place where the game writes numbers or names (the empty lines and bars).

## Check every image
- `python -X utf8 tools/gfx.py <group>` prints size and squeeze per label and writes `work/gfx/<group>_cmp*.png`
  (Japanese left, English right). Read every sheet: each letter readable, nothing left of the Japanese, nothing clipped.
  Zoom in with `--key KEY --zoom 4` where a background was rebuilt.
- A "colour N away from the palette" note above 100: compare the colours closely.

## Report (your final message)
Per group: textures done; not done and why; new terms (`JP<TAB>EN`); labels you had to shorten; shared-code changes.

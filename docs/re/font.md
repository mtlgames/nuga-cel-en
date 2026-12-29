# Font and text rendering engine

All findings below are **verified** by disassembly of `SLPM_551.93` (`0x001C6554`, `0x00203570..0x002049F4`, `0x00207420`, `0x00207F40`) and rendering `01_MINKU.UNI` id=0 (`work/re/halffont.png`).

## Dual-font architecture

The engine natively supports **two** fonts inside the same string:

### 1. Half-width 1-byte font (`HalfFont`)
- **Asset:** `UNION/01_MINKU.UNI` entry `id=0`, 256×256 4bpp `ART2` named `半角ﾌｫﾝﾄ`, loaded at boot by `0x001C6554` via `0x00189F80(1, 0, ..., "HalfFont")`.
- **Layout:** 16 columns × 9 rows of outlined 16×28 px cells (144 glyphs total):
  - `0x00..0x09`: `0`–`9`
  - `0x0A..0x23`: `A`–`Z`
  - `0x24..0x3D`: `a`–`z`
  - `0x3E..0x77`: 58 half-width katakana + dakuten/handakuten (available to repurpose for extra English punctuation if ever needed)
  - `0x78..0x8A`: `! " % & ' ( ) * + , - . / : < = > ? _`
  - `0x8B..0x8D`: `｡ ､ ･`
- **Lookup table:** 256-byte table in `SLPM_551.93` at vaddr `0x0029FB20` (file `0x19FBA0`), mapping byte `0x00..0xFF` → cell index (`0xFF` = unmapped/blank).
  - Unmapped printable ASCII currently at `0xFF`: ` ` (`0x20`, handled as explicit space advance), `#` (`0x23`, control code prefix), `$`, `;`, `@`, `[`, `\`, `]`, `^`, `` ` ``, `{`, `|`, `}`, `~`. Adding `;`, `$`, `~`, `[`, `]` only requires drawing them into unused half-width katakana cells in `01_MINKU.UNI:0` and setting their byte in `0x0029FB20`.
- **Positioning & advance (`0x002044BC..0x00204618`):**
  - Creates a glyph node of `type = 1` in the 28-byte glyph node pool at `0x0195CAB0`:
    - `x = cursor_x + 8.0 * scale`, `y = cursor_y + 13.0 * scale`
    - `draw_width = 16.0 * scale * width_factor` (stored at `+0x0E($s3)`)
  - Advances `cursor_x` (`-0x744C($gp)`) by **`14.0 * scale * width_factor`** (`0x002045D8`: `lui $a2, 0x4160` = `14.0f`).

### 2. Embedded full-width 2-byte Shift-JIS font
- **Asset:** Embedded directly in `SLPM_551.93` at vaddr `0x0029FCA0..0x0037CB62` (`0xDCEC2` = 904,386 bytes).
- **Header (`0x0029FCA0`):**
  - `0x00`: `"FF"`, `0x02`: `u16 n_glyphs = 7119` (`0x1BCF`), `0x04`: `u16 n_ranges = 93` (`0x005D`)
  - `0x10`: `u32 total_size = 0xDCEC2`
  - `0x14`: `u32 range_table_off = 0x20` (8-byte entries: `(u16 lo, u16 hi, u16 base_idx, u16 unk)`)
  - `0x18`: `u32 width_index_off = 0x308`
  - `0x1C`: `u32 bitmap_off = 0xE180`
- **Lookup & cache:** `0x00207F40(sjis_u16, &width_out, 0)` resolves glyph index & pixel width; `0x00207420(sjis_u16)` manages a 256-slot dynamic GS texture cache at `0x01980AC0`.
- **Advance (`0x00204584..0x002045D0`):** `cursor_x += (width - 4.0) * scale * width_factor` (`0x00204584`: `lui $v1, 0xC080` = `-4.0f`).

## Glyph node structure & line alignment

- **verified** (`0x002042C0..0x002049F4`):
  - Pool at `0x0195CAB0`, stride = 28 bytes (`0x1C`):
    - `+0x00` `u16 type` (`1` = HalfFont, `2` = FullFont, `3` = Icon `#I`, `4` = `#Kn` trigger)
    - `+0x02` `u16 glyph_id`
    - `+0x04` `u16 next` (`0x270F` = list end)
    - `+0x06` `u16 speed`, `+0x08` `u16 color`
    - `+0x0A` `s16 x`, `+0x0C` `s16 y`, `+0x0E` `s16 w`
    - `+0x10` `f32 scale`, `+0x14` `f32 width_factor`, `+0x18` `f32 delay`
  - Line alignment pass `0x002046B0` walks the current line's nodes, computes `[min_x, max_x]` using `x` and `x + w`, and shifts all nodes for `#Style[1]` (center) or `#Style[2]` (right).

## The English build (verified in the emulator)

- **Proportional spacing.** The hook at `0x2045D8` (`advance` in `tools/english.asm`) replaces the fixed 14.0 by a table of 256 floats, `vwf.advances()`. The engine still multiplies by scale and width and rounds per letter; `vwf.measure()` does the same, so the width checks match the screen.
- **Palette.** The text engine never uses the texture's own palette: it builds a TEX0 with tbp + 1 (`0x1C51`) and the CLUT at `0x1C40` + `#Color`. Only four indices show: 0 clear, 1 grey halo at half alpha, 2 text colour at 3/4, 3 text colour. The texture's own CLUT (tbp `0x1C50`) is free, and holds white at rising alpha for the movie text.
- **Long strings.** Fixed `SDL ` fields hold 15 or 63 bytes. The hook at `0x204098` (`copy`) expands byte `01` + two characters `'0'..'o'` into a string from a table in PH[1] (`english.Pool`). 135 strings use it. Names typed or stored in the save must not (`english.LITERAL`).
- **Typed names.** The original kept one two-byte character per place (3 per half) in `0x1983F50`, with the cursor at `0x1983F48` and `0x1983F44` bit 0 choosing a single name of 5 places. The build replaces store `0x2220C0`, load `0x222530`, copy out `0x2223C0`, clear `0x2224C0`, next place `0x223260`, drawing `0x222F00`, the L1 step at `0x222344` and the cursor position at `0x222DC0` (`name_*` in `tools/english.asm`): one byte per unit, 6 + 6 units (or 10), two units per slot of the art. Letters, digits and `! ? - . '` are stored as ASCII, the rest as typed. `tools/name_check.py` tests it.
- **PH[1]** (`0x1985000`, limit `0x10000`): vertical-name code, then `english.bin` at `0x1986000`–`0x1988000`, then strings and movie lists. The build prints the bytes used.
- Cell `0x77` is a solid block, drawn stretched for the rectangles over the movies.

## Original phase 5 proposal (superseded)

The [marker tour](marker.md) verified the native advance with the game's existing scale factors. Retain fixed spacing and use paired half-width characters in the short vertical strips. Revisit proportional spacing if English fitting needs it.

1. Use **1-byte ASCII** (`HalfFont`) for all English text: halves byte length (fitting fixed-width `02_SD.UNI` `SDL ` structs cleanly) and avoids touching the 904 KB Shift-JIS glyph cache.
2. Hook `0x002044BC..0x00204618` (placed in `PH[1]` at `0x01985000`) to replace the fixed `14.0f` advance (and `draw_width` / `x` centering) with a per-ASCII-byte **proportional advance table (VWF)**, keeping `#Scale`, `#Width`, and `#Style[1]` centering working automatically via `0x002046B0`.
3. Redraw `01_MINKU.UNI` id=0 (`HalfFont`) with a crisp proportional Latin typeface (open-licence font in `fonts/`) + add missing punctuation (`;`, `$`, `~`, `[`, `]`, `—`/`…`) into unused katakana slots and update `0x0029FB20`.

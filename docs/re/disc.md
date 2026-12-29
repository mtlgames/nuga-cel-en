# Disc layout and first look at the text

Phase 0 notes, a starting point for the phase 1 recon. Sector = 2048 bytes; addresses are for the dump in `rom.sha1`.

- **verified** (ISO9660 directory walk): DVD image, 2,140,930,048 bytes. Boot ELF `SLPM_551.93` (sector 323, 2,701,104 bytes, plain ELF).

| File | Sector | Bytes | Content |
|---|---|---|---|
| `DATA/BGM.AFS`, `DATA/SE.AFS` | 2087, 163451 | 166,522,880 / 427,311,104 | CRI AFS audio (by name; not opened) |
| `DATA/MOVIE/0000/0001-0005.SFD` | 83419... | 6-54 MB each | CRI Sofdec movies. The logos, fiction notice (Japanese text) and opening (cast names in Japanese) play before the title |
| `UNION/01_MINKU.UNI` | 372997 | 45,606,912 | ~2,284 runs that look like Shift-JIS text, not read yet |
| `UNION/02_SD.UNI` | 395266 | 331,776 | Item, costume, skill and facility names and descriptions |
| `UNION/04_MODEL.UNI` | 395428 | 28,471,296 | not opened |
| `UNION/05_EVENT.UNI` | 409330 | 2,635,776 | Dialogue: ~4,600 strings, ~3,570 unique |
| `UNION/06_TAKA.UNI` | 410617 | 37,748,736 | Shift-JIS hits look like noise from binary data |
| `UNION/07_FUZZY.UNI` | 429049 | 2,721,792 | ~68 strings, not read yet |
| `UNION/11EFFECT.UNI`, `CG.UNI`, `CG_STAND.UNI`, `DOT.UNI`, `MEMORY.UNI` | 430378... | 9.5 / 220 / 769 / 207 / 0.4 MB | graphics by name; `MEMORY.UNI` has no text |
| `DUMMY.DAT` | 1019502 | 32,000,000 | padding by name |

- **verified** (read in the clear with cp932): text is uncompressed Shift-JIS in the ELF (~160 strings), `05_EVENT.UNI` and `02_SD.UNI`.
- **verified** (seen in strings), meaning **guess**: control codes are ASCII: `#n` line break, `#Color[n]` text colour, `#Kn[a,b]` (speaker slot and expression?), `#X[n]` x offset.
- **guess**: `.UNI` starts with little-endian u16 pairs (e.g. `05_EVENT`: 1,0x13, 2,0x15, 3,5, 4,10), probably id and size in sectors, or id and count. Entry format, pointers and free space: open.
- **guess**: strings repeat between files' sub-entries (e.g. `05_EVENT` 0x126b18 and 0x247b18), so every edit must reach each copy.

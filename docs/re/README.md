# Reverse-engineering notes

One file per subsystem (disc/ELF, containers, text, font, graphics). Mark every finding with how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a passing roundtrip test, or disassembly.
- **guess** - and why it seems likely. Promote it to verified before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `disc.md` | Prior work, ISO9660+UDF file table, `FC.DIR`, ELF memory map, free space (`PH[1]`, `DUMMY.DAT`) | verified |
| `containers.md` | `.UNI`, `CLC2`, `CL3L`, `STCM2L`, `SDL `, `TLL000`, `ART2` (4bpp/8bpp CSM1), `CO2R` (no compression) | verified |
| `text.md` | Shift-JIS + native 1-byte ASCII, all 4 text sources, exact `SDL ` field capacities, pointers, 14 control codes, name entry, debug menu | verified |
| `font.md` | `HalfFont` (`01_MINKU:0`) + `0x0029FB20` map, embedded 904 KB SJIS font (`0x0029FCA0`), glyph nodes, alignment, VWF plan | verified |
| `marker.md` | Insertion, PH[1], sbrk, vertical names, box measurements and coverage limits | verified on marker routes |
| `debug.md` | How to reach any screen: save and battle fields, archive requests, ward panels, dungeons, name entry | verified |
| `graphics.md` | Full static survey of all Japanese `ART2` UI/battle/banner/tutorial textures, duplicate copies, and all 5 `.SFD` movies | verified |

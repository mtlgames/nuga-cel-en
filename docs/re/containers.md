# Archive and binary container formats

All formats below are **uncompressed** (verified across all 11 `.UNI` archives — no LZ/Huffman compression is used anywhere on the disc).

## `.UNI` archive (all 11 files in `UNION/`)

- **verified** (header walk across all 11 `.UNI` files + `0x00127478` / `0x00189830` disassembly):
  - Fixed **20-sector (`0xA000` = 40,960 bytes)** header table at offset `0`.
  - Table consists of `(u16 id, u16 sector_count)` pairs (little-endian), terminated by `(0x0000, 0x0000)` and zero-padded to sector 20.
  - Entry data starts immediately at sector 20 (`0xA000`) and is stored contiguously, each entry occupying `sector_count * 2048` bytes (zero-padded to a 2048-byte sector boundary).
  - Checked on all 11 `.UNI` files: `20 + sum(sector_count) == file_size // 2048` with zero non-zero bytes after the terminator.
  - Repacking an entry that grows only requires updating its `u16 sector_count` in the 20-sector header and adjusting subsequent entry offsets (offsets are computed cumulatively from `sector_count`, not stored explicitly).

## `CLC2` sub-archive

- **verified** (parsed across `01_MINKU`, `04_MODEL`, `05_EVENT`, `06_TAKA`, `07_FUZZY`, `11EFFECT`, `MEMORY`):
  - `0x00`: magic `b"CLC2"` (4 bytes)
  - `0x04`: `u32 count`
  - `0x08`: `count` entries of 12 bytes: `(u32 sub_id, u32 byte_offset, u32 byte_size)`
  - Entry payloads follow (typically 16-byte aligned; e.g. `count=1` starts at `0x20`).
  - Contains `ART2` textures and/or `STCM2L` scripts.

## `CL3L` sub-archive (`01_MINKU.UNI`, 18 entries)

- **verified** (parsed all 18 `CL3L` entries in `01_MINKU.UNI`, e.g. `id=1, 9, 10, 11, 111, 500..553, 599`):
  - `0x00`: magic `b"CL3L"`, `0x04`: `0`, `0x08`: `1`, `0x0C`: `u32 section_count` (1), `0x10`: `u32 section_table_off` (`0x40`).
  - Section header at `0x40` (0x80 bytes): `name[0x20]` (`"FILE_COLLECTION\0..."`), `0x20`: `u32 file_count`, `0x24`: `u32 total_data_size`, `0x28`: `u32 file_table_off` (`0xC0`).
  - File table at `0xC0`: `file_count` entries of **`0x230` bytes** each:
    - `0x000..0x1FF`: NUL-terminated filename (cp932, e.g. `main.DAT`, `tokyo23.ar2`, `火.ar2`)
    - `0x200`: `u32 index_or_flags`
    - `0x204`: `u32 rel_offset` (relative to `file_table_off = 0xC0`, so absolute offset = `0xC0 + rel_offset`)
    - `0x208`: `u32 byte_size`
  - Payloads are `STCM2L` (`*.DAT`), `ART2` (`*.ar2`), or `CO2R` (`*.co2`).

## `STCM2L` script container

- **verified** (100% parse across all 297 `STCM2L` files in 6 `.UNI` archives, 0 failures, 0 uncovered kana runs):
  - `0x00..0x1F`: `"STCM2L <build timestamp>\0"`
  - `0x20`: `u32 export_table_off`, `0x24`: `u32 export_count`
  - `0x50`: `"GLOBAL_DATA\0"` section
  - Find the `"CODE_START_\0"` marker (12 bytes) after variable-length global data. Bytecode runs from `CODE_START_ + 12` to the `"EXPORT_DATA\0"` marker.
  - Each bytecode instruction:
    - `u32 is_call` (`0` = engine opcode, `1` = local script call to byte offset `op`)
    - `u32 op` (opcode id or call target byte offset)
    - `u32 param_count`
    - `u32 instr_size` (total bytes of header + params + inline data blocks)
    - `param_count * 12` bytes of params: `(u32 p0, u32 p1, u32 p2)`
    - Inline data blocks inside `[pos + 16 + param_count * 12, pos + instr_size)`:
      - String block header (16 bytes): `(u32 dtype=0, u32 dword_len, u32 flag=1, u32 byte_len)` followed by `byte_len` bytes (`dword_len * 4`, NUL-padded Shift-JIS/ASCII).
      - Referenced by a parameter whose `p0` equals the file-relative byte offset of the 16-byte block header.
  - After `"EXPORT_DATA\0"` (12 bytes) at `export_table_off`, each of the `export_count` records is `0x28` bytes, `(u32 type, char name[32], u32 addr)`. Type 0 addresses an instruction, type 1 addresses global data. Some VM arithmetic opcodes reserve 12 zero bytes ahead of inline blocks. Type 0 inline blocks also hold signed integers, including `-1` after some debug options.
  - **Relocation note:** Appending relocated/expanded string blocks between the last instruction and `EXPORT_DATA` (updating `p0` and `export_table_off`, leaving every instruction at its original offset) preserves all `is_call` and branch target offsets. Verify branch opcodes before moving any instruction itself.

## `SDL ` fixed-record table (`02_SD.UNI`, 20 entries)

- **verified** (ELF descriptor table at `0x0029E250` + all 20 `SDL ` files in `02_SD.UNI`):
  - `0x00..0x1B`: `"SDL Sep 24 2008 16:37:59\0..."`
  - `0x20..0x2F`: table name (e.g. `"OriginChara"`, `"OriginItem"`)
  - `0x60`: `u32 record_count` (note: other header dwords around `0x30..0xFF` contain uninitialized Windows PC tool stack values like `0x7C80xxxx`; preserve verbatim on rebuild)
  - `0x100`: `record_count` contiguous fixed-size structs. Exact `stride` per table is hardcoded in the ELF descriptor table at `0x0029E250` (24-byte entries: `(uni_slot=2, uni_id, name_ptr, stride, g_data_ptr, g_cnt_ptr)`, terminated by `0xFFFFFFFF`).

## `TLL000` string table (`02_SD.UNI` id=18)

- **verified** (`02_SD.UNI` entry 18):
  - `0x00`: `"TLL000\0\0"`
  - `0x08`: `u32 count` (379)
  - `0x0C`: `u32 ptr_table_off` (`0x54`)
  - `0x10`: `u32 data_off` (`0x640` = `0x54 + 379 * 4`)
  - `0x54..0x63F`: `count` little-endian `u32` file-relative offsets to NUL-terminated cp932 strings (used for UI tooltips / speech-bubble help text). Current data ends at `0x592D` inside a `0x6000`-byte (12-sector) entry, and can grow freely by adding sectors to `02_SD.UNI` id=18.

## `ART2` texture (`01_MINKU`, `06_TAKA`, `07_FUZZY`, `11EFFECT`, `CG`, `CG_STAND`, `MEMORY`)

- **verified** (pixel-perfect match of rendered `title_font` and `title_logo` against emulator title shot `work/qa/b2/final.png`):
  - `0x00`: `"ART2"`
  - `0x04`: `u32 bpp` (`4` or `8`; only 4 and 8 occur across the entire disc)
  - `0x08`: `u32 width`
  - `0x0C`: `u32 height`
  - `0x10..0x1F`: `char name[16]` (NUL-padded cp932/ASCII)
  - `0x20`: pixel indices (`width * height * bpp // 8` bytes; for 4bpp, low nibble = left pixel, high nibble = right pixel; row-major linear)
  - Immediately after pixels (`0x20 + pix_bytes`): RGBA32 CLUT (alpha range `0x00..0x80` where `0x80` = opaque):
    - **4bpp:** 16 colors (`0x40` bytes, padded to `0x100` bytes in `CL3L` `.ar2` files), **linear** (unswizzled).
    - **8bpp:** 256 colors (`0x400` bytes), **PS2 CSM1 swizzled** (within each 32-entry block, entries `8..15` and `16..23` are swapped).

## `CO2R` sprite animation (`DOT.UNI`, `06_TAKA.UNI`, `01_MINKU.UNI:111/tansaku_cyan.co2`)

- **verified** (header inspection): Prefixed by a `u32` header offset (`0x20`) then `"CO2R"`. Holds chibi battle/map sprite animations; contains no Japanese text.

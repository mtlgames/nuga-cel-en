# Disc layout, ELF memory map, and free space

Addresses are for the dump in `rom.sha1` (`rom/Nuga-Cel!.iso`, PS2 DVD-5, `SLPM-55193`). Sector size = 2048 bytes.

## Prior work

- **verified** (web searches 2026-12-30): No earlier English fan translation patch or public `.UNI` modding tool exists for *NUGA-CEL!* (PS2) or *Motto NUGA-CEL!* (PSP).
- **verified** (ELF `.comment` at `0x2935AD`): Built with `MW MIPS C Compiler (2.4.1.01) PlayStation2`, Idea Factory / Lupinus **STCM2L / CLC2 / CL3L / ART2** engine.

## Disc filesystem and file table

- **verified** (sector 16–20 scan): Hybrid **ISO9660 + UDF 1.02** (`CD001` at sectors 16–17, `BEA01` at 18, `NSR02` at 19, `TEA01` at 20). Image size = 2,140,930,048 bytes (1,045,376 sectors). Rebuild with `mkps2iso` (`tools/mkps2iso/`) to preserve valid UDF 1.02 descriptors.
- **verified** (`SYSTEM.CNF` at LBA 322): `BOOT2 = cdrom0:\SLPM_551.93;1`, `VER = 1.02`, `VMODE = NTSC`.
- **verified** (ELF scan + disassembly at `0x00127470` / `0x00189830`): **No hardcoded file LBAs in the ELF.** All `.IRX`/sound files load by ISO9660 path (`cdrom0:\...`), movies load via `DATA\MOVIE\%04d\%04d.SFD`, and the 2 `.AFS` + 11 `.UNI` archives are listed in `FC.DIR` (LBA 1642, 234 bytes, CRLF text) and opened by slot index `1..11` via `0x00189830(slot, path)`.

| File(s) | LBA range | Bytes | Role |
|---|---|---|---|
| `SYSTEM.CNF` | 322..323 | 57 | PS2 boot config |
| `SLPM_551.93` | 323..1642 | 2,701,104 | Main EE ELF (unpacked, unencrypted) |
| `FC.DIR` | 1642..1643 | 234 | Archive index (`DATA\*.AFS`, `UNION\*.UNI`) |
| `CRI/CRI_ADXI.IRX`, `MODULES/*` | 1643..2087 | ~1.0 MB | IOP drivers (CRI ADX, pad, memory card, sound) |
| `DATA/BGM.AFS`, `DATA/SE.AFS` | 2087..83397, 163451..372099 | 166.5 MB / 427.3 MB | CRI AFS audio |
| `DATA/ICON.ICO`, `SE.BD/HD`, `SEQ.SQ` | 83397..83419, 372099..372997 | ~1.9 MB | Save icon and sequenced SE |
| `DATA/MOVIE/0000/0001..0005.SFD` | 83419..163451 | 6.1–54.4 MB each | CRI Sofdec MPEG-1 + ADX movies (see `graphics.md`) |
| `UNION/01_MINKU.UNI` | 372997..395266 | 45,606,912 | HalfFont, UI `ART2`s, main/debug/gameover `CL3L`/`STCM2L` |
| `UNION/02_SD.UNI` | 395266..395428 | 331,776 | 20 `SDL ` game-data tables + 1 `TLL000` tooltip table |
| `UNION/04_MODEL.UNI` | 395428..409330 | 28,471,296 | 3D/model `CLC2`/`STCM2L` data (no Japanese text) |
| `UNION/05_EVENT.UNI` | 409330..410617 | 2,635,776 | 213 event `CLC2`/`STCM2L` scripts (152 unique) |
| `UNION/06_TAKA.UNI` | 410617..429049 | 37,748,736 | Battle UI `ART2`s, results, character cut-ins, 2 `STCM2L` (no text) |
| `UNION/07_FUZZY.UNI` | 429049..430378 | 2,721,792 | World-map/name-entry/enemy-name UI `ART2`s, 2 `STCM2L` (no text) |
| `UNION/11EFFECT.UNI` | 430378..435018 | 9,502,720 | Battle effect `ART2`s (313) & `STCM2L` (50; no player text) |
| `UNION/CG.UNI` | 435018..542623 | 220,375,040 | 2,127 `ART2`s: icons, CGs, 28 area banners, 17 tutorial shots |
| `UNION/CG_STAND.UNI` | 542623..918168 | 769,116,160 | 2,911 `ART2` standing sprites + 1 `FLN\0` index |
| `UNION/DOT.UNI` | 918168..1019302 | 207,122,432 | 944 `CO2R` chibi sprite animation packs |
| `UNION/MEMORY.UNI` | 1019302..1019502 | 409,600 | Save/load UI `ART2`s (`obj`, `3401..3406`) |
| `DUMMY.DAT` | 1019502..1035127 | 32,000,000 | Padding at disc tail |

## Identity rebuild

- **Verified** with `python -X utf8 tools/build.py --identity` and `tests/test_identity.py`. The tool checks the source SHA-1, extracts all 38 files and the XML project with `dumps2iso`, rebuilds all 11 UNI archives with `tools/uni.py`, then runs `mkps2iso` 1.1.1. The XML order alone reproduces every original LBA. Omitting `dumps2iso -l` allows file sizes to change in future builds.
- **Verified** by sector comparison. The raw rebuild differs in 17 bytes across two sectors. UDF correctly uses `soundmod_hd.irx`, but the original ISO9660 directory uses `SOUNDM~1.IRX;1` instead of the generated `SOUNDMOD_HD.IRX;1`. The last record at LBA 263 + 696 bytes shrinks from 64 to 62 bytes. The directory length drops from 760 to 758 in both byte orders in the root's MODULES entry (LBA 261 + 322 bytes) and MODULES' own dot entry (LBA 263). `restore_module_alias` checks those records before editing them. Keep the fix for translated builds, and revisit the offsets if the directory tree changes.

## ELF (`SLPM_551.93`) layout and EE memory map

- **verified** (ELF headers, `.reginfo`, CRT0 disassembly `0x00100008..0x0010020C`):
  - Entry point: `0x00100008`; `$gp = 0x0039B470`.
  - `PH[0]` (`PT_LOAD`): file `0x000080..0x293580` → vaddr `0x00100000..0x00393500` (`filesz = 0x293500`), `memsz = 0x1885000` (`.bss` spans `0x00393500..0x01985000`, explicitly zeroed by CRT0 at `0x00100120..0x00100194`).
  - `PH[1]` (`PT_LOAD`): file `0x293580`, vaddr `0x01985000`, `filesz = 0`, `memsz = 0`.
  - Main stack (`InitMainThread` syscall `0x3c` at `0x001001C8`): 1 MB at top of 32 MB EE RAM (`0x01F00000..0x02000000`).
  - Heap (`InitHeap` syscall `0x3d` at `0x001001E4`): `0x01985000..0x01F00000` (`a0 = 0x01985000`, `a1 = -1`).

| ELF vaddr range | File offset range | Content |
|---|---|---|
| `0x00100000..0x00274900` | `0x000080..0x174980` | `.text` (EE R5900 code; last `jr $ra` at `0x00274880`) |
| `0x00274900..0x0029FB1F` | `0x174980..0x19FB9F` | Static data/tables (incl. `0x0029DBD0` icon table, `0x0029E250` `SDL` table) |
| `0x0029FB20..0x0029FC1F` | `0x19FBA0..0x19FC9F` | `HalfFont` 256-byte ASCII→glyph-index lookup table |
| `0x0029FCA0..0x0037CB62` | `0x19FD20..0x27CBE2` | Embedded full-width Shift-JIS bitmap font (`0xDCEC2` bytes = 904 KB) |
| `0x0037CB64..0x003824BF` | `0x27CBE4..0x28253F` | Tables incl. name-entry character grids (`0x0037D950..0x0037DA9C`) |
| `0x003824C0..0x003934FF` | `0x282540..0x29357F` | `.rodata` strings (paths, format strings, ~358 Shift-JIS UI/debug strings) |
| `0x00393500..0x01984FFF` | (zeroed `.bss`) | Runtime globals, glyph cache (`0x01980AC0`), glyph nodes (`0x0195CAB0`) |

## Free space

- **Disc (verified):** Because there are no hardcoded LBAs, any `.UNI` file can grow by whole 2048-byte sectors when rebuilt via `mkps2iso`. `DUMMY.DAT` (32 MB) can be shrunk or kept as needed; DVD-5 has >2.5 GB of headroom.
- **ELF / EE RAM (verified by CRT0 disassembly, to be boot-verified in phase 5):**
  - **Recommended:** Populate existing `PH[1]` at `0x01985000` (e.g. `0x20000` = 128 KB) for MIPS hooks, VWF width table, and relocated ELF strings, and bump `InitHeap` base at `0x001001D0`/`0x001001D8` (`lui/addiu`) from `0x01985000` to `0x019A5000`. CRT0's `.bss` clear ends at `0x01985000`, so `PH[1]` is loaded cleanly and never overwritten by `.bss` or heap.
  - Note: Do **not** blindly reuse zero runs in `0x00274A14..0x0029E220` without write-watch verification, as they sit inside `.data`.

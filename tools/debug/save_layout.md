# NUGA-CEL! Save Data Layout (`g_SaveData` / `dat01.dat`)

All findings below are **verified** by disassembly (`0x001272DC`, `0x0012E780`, `0x001C6FC0..0x001C7248`, `0x001C8670`, `0x001D8FC0`, `0x001DAF80`, `0x001DBE90`) and by editing a game-written `memcard1.ps2` and loading it in-game via Title → Continue.

## Memory card container (`memcard1.ps2`)

- Standard Sony PS2 8 MB Memory Card image (`8,650,752` bytes = `16,384` pages × `528` bytes = `512` data + `16` Hamming ECC bytes).
- Directory per slot: `BISLPM-55193FILE01` .. `FILE15`, containing `icon.sys`, `icon.ico`, `BISLPM-55193FILE01` (header stub), and **`dat01.dat`** (`0x13C5C` = `80,988` bytes).
- **No in-file checksum or encryption:** `0x0012E780` writes `g_SaveData` (`0x13C5C` bytes) verbatim to `dat01.dat`, and `0x001C7134` reads it verbatim back into `g_SaveData`. Only the standard PS2 Memory Card 16-byte page ECC must be recomputed when editing `.ps2` pages (handled by `tools/debug/save.py`).
- Live EE RAM pointer: `*(u32*)0x00393AB0` (`-0x79C0($gp)`), deterministically allocated at **`0x003B1C80`**.

## `dat01.dat` / `g_SaveData` (`0x13C5C` bytes)

| Offset | Size | Type | Field |
|---|---:|---|---|
| `0x00000` | `0x10` | `char[8]×2` | Header copy of protagonist name (slot list display) |
| `0x00010` | `4` | `u32` | Header copy of Money (`G`) |
| `0x00014` | `12` | `u32[3]` | Header copy of Date (`year`, `month`, `day`) |
| `0x00020` | `12` | `u32[3]` | Header summary counts (`chars`, `costumes`, `conquered_areas`) |
| `0x00038` | `8` | `u8[8]` | Real-time clock save timestamp |
| `0x00040` | `8` | `char[8]` | Protagonist surname (NUL-terminated cp932/ASCII) |
| `0x00048` | `8` | `char[8]` | Protagonist given name (NUL-terminated cp932/ASCII) |
| `0x00050` | `4` | `u32` | Money (`G`; New Game default `500`) |
| `0x00054` | `12` | `u32[3]` | In-game Date (`year=3000`, `month=7`, `day=27`) |
| `0x00060` | `4` | `u32` | Elapsed days |
| `0x00064` | `0xC1E8` | `Char[170]` | Character records, stride **`0x124`** (292 bytes): `+0x00` flags (`bit0=active`), `+0x04` name (32B), `+0x28` origin_id, `+0x2C` slot, `+0xBC` Lv, `+0xC0` EXP, `+0xC4` cur_HP, `+0xC8` max_HP, `+0xD4..+0xE4` ATK/DEF/MAG/MDEF/SPD, `+0xF4` auto skills (`u32[3]`), `+0x100` battle skills (`u32[6]`), `+0x118` fatigue, `+0x11C` max_fatigue |
| `0x0C24C` | `4` | `u32` | Recruited character count |
| `0x0C250` | `0x78` | `s32[30]` | Recruited character indices (`-1` = empty) |
| `0x0D0B4` | `0xF9C` | `s32[999]` | Owned item IDs (`OriginItem`, `-1` = empty) |
| `0x0E050` | `4` | `u32` | Owned item count |
| `0x0E054` | `0x2838` | `Costume[99]` | Owned costume instances, stride **`0x68`** (104 bytes) |
| `0x1088C` | `0x18C` | `s32[99]` | Owned costume index list (`-1` = empty) |
| `0x10A18` | `4` | `u32` | Owned costume count |
| `0x10F10` | `0x1000` | `s32[1024]` | `STCM2L` global script variables `var[0..]` (`OP 0xC8/0xC9`): `var[1..2]` saved `(slot, id)`, `var[3..4]` next `(slot, id)`, `var[5]` skip mode, `var[10]` light/dark route, `var[12..13]` fallback `(slot, id)`, `var[22]` time of day (`0` morning / `1` noon / `2` night), `var[50..53]` battle `(bg, enemy_faction, enemy_formation, turns)` |
| `0x11F10` | `0x1D4C` | `u32[1875]` | 60,000-bit global event/gallery flag bitfield (`0x001C8670` / `0x001C86F0`): gallery costumes `0x4330..0x4372`, gallery CGs/endings `0x4394..0x447F` |

## Battle actor table (EE `.bss`, static)

- Base **`0x00712610`**, stride **`0x540`**, 6 slots (`0..2` allies, `3..5` enemies):
  - `+0x04`: name (`char[32]`)
  - `+0xC4`: `u32 cur_hp`, `+0xC8`: `u32 max_hp`
  - `+0xD4..+0xE4`: `ATK`, `DEF`, `MAG`, `MDEF`, `SPD`

# Text encoding, ranges, pointers, and control codes

## Encoding

- **verified** (disassembly of parser loop `0x00204128..0x00204618` + cp932 decoding):
  - **2-byte Shift-JIS (cp932):** Lead byte `0x81..0x9F` or `0xE0..0xFC` + trail byte `0x40..0x7E` or `0x80..0xFC` → rendered from the embedded full-width font at `0x0029FCA0` (`docs/re/font.md`).
  - **1-byte ASCII & half-width katakana:** Any byte not matching a valid 2-byte Shift-JIS pair → natively rendered from `HalfFont` (`01_MINKU.UNI` id=0) via the 256-byte lookup table at `0x0029FB20`! Byte `0x20` (ASCII space) advances the cursor without drawing a glyph (`0x00204224`).
  - **Control-code escape:** Byte `0x23` (`'#'`) always enters the control-code parser (`0x0020357C`); avoid literal `#` in translated text (or verify if `##` escapes it in phase 5).

## Text sources and ranges

All player-visible text lives in **four** uncompressed locations (100% of `.UNI` files and ELF scanned):

### 1. `UNION/05_EVENT.UNI` (Dialogue, speakers, choices, event narration)
- **verified** (100% `STCM2L` parse across all 213 entries; 0 uncovered kana runs):
  - 213 entries (152 unique `CLC2`/`STCM2L` blobs; **61 exact-duplicate entries**, e.g. groups `114..119`, `120..125`, `126..130`, etc. — every copy must be updated on insert).
  - **6,413 Japanese inline strings** (3,763 unique) across `STCM2L` opcodes:
    - `0xCD` (4,691): dialogue box lines
    - `0xD1` (1,025): speaker name tags
    - `0xD3` (235): choice options
    - `0xF9` (148): floating / narration / tutorial lines
    - `0x0C` (166): debug log strings (`ムラサキ好感度-3`, etc. — verify in phase 5 whether never displayed)
    - Note: `0xE7`/`0xED`/`0xE5`/`0x06` inline blocks with `0xF8F3` bytes are binary data, not strings (filter cleanly during extraction).
  - Pointer format: `STCM2L` parameter `p0` = file-relative byte offset to 16-byte string header `(0, dwlen, 1, bytelen)`.

### 2. `UNION/01_MINKU.UNI` (System/map `STCM2L` scripts + leftover debug menu)
- **verified** (100% `STCM2L` parse across all 18 `CL3L` entries):
  - **81 Japanese inline strings** (56 unique):
    - `id=1` (`main.DAT`, 36 strings, op `0xB9`/`0xBC`): **Leftover developer debug menu!** Options include `ゲームスタート`, `スクリプト起動` (script launcher), `イベント立ちえチェック` (standing CG viewer), `選んでバトル` (battle select), `いきなりワーるドマップ` (world map warp), `編成する※服自動追加されます` (formation with all costumes), `ロード`, time-of-day (`朝`/`昼`/`夜`). **High-value target for Phase 2 debug tool!**
    - `id=10`/`11`/`500..553`/`599`: 5 in-game map/event `0xF9` messages (`ミナトの支配力が１減少！`), 4 `0xD1` speakers (`？？？？？`), 2 `0xD3` choices (`見る`), plus `0x0C` debug prints (`★スクリプト：一日のはじまり`, `★スクリプト：ゲームオーバー`).

### 3. `UNION/02_SD.UNI` (Database tables `SDL ` + tooltips `TLL000`)
- **verified** (ELF descriptor table `0x0029E250` + byte-span scan of all 21 entries):
  - Entry `18` (`TLL000`): **378 non-empty tooltip/help strings** (379 slots, `u32` offset table at `0x54`, strings from `0x640`). Fully relocatable within `02_SD.UNI` entry 18.
  - 16 text-bearing `SDL ` fixed-record tables (4 tables `15, 16, 17, 20` have no text). Fixed byte capacities per struct field (verified from next non-zero field offset across all records; subtract 1 byte for NUL terminator):

| ID | Table | Records | Stride | String fields: `offset (capacity bytes)` |
|---:|---|---:|---:|---|
| 0 | `OriginChara` | 248 | `0xC8` | `0x00` (32B: name) |
| 1 | `OriginCostume` | 155 | `0xE8` | `0x00` (32B: name), `0x20` (64B: description) |
| 2 | `OriginArmy` | 25 | `0x84` | `0x00` (32B: name), `0x24` (32B: note) |
| 3 | `OriginSkillAuto` | 60 | `0x16C` | `0x00` (16B: name), `0x10` (128B: description) |
| 4 | `OriginItem` | 104 | `0xF0` | `0x00` (16B: name), `0x10` (64B: desc), `0xB0` (64B: battle effect) |
| 5 | `OriginWeapon` | 36 | `0x30` | `0x00` (32B: name) |
| 6 | `OriginClassified` | 81 | `0x44` | `0x00` (64B: category/effect label) |
| 7 | `OriginArea` | 25 | `0x80` | `0x00` (32B: ward name) |
| 8 | `OriginFacilities` | 39 | `0x78` | `0x00` (32B: name), `0x20` (64B: description) |
| 9 | `OriginRandName` | 129 | `0x20` | `0x00` (32B: random recruit name) |
| 10 | `OriginDungeonPreset` | 9 | `0xE8` | `0x00` (32B: dungeon name) |
| 11 | `OriginSkillBattle` | 39 | `0x16C` | `0x00` (16B: name), `0x10` (128B: desc), `0xEC` (128B: target/power) |
| 12 | `OriginHeroRandomName` | 128 | `0x10` | `0x00` (8B: surname), `0x08` (8B: given name) |
| 13 | `OriginEvent` | 114 | `0x40` | `0x00` (28B: event title) |
| 14 | `OriginItemRelease` | 20 | `0x110` | `0x00` (256B: shop unlock notice) |
| 19 | `OriginRoulette` | 7 | `0x70` | `0x00` (16B: character name) |

### 4. `SLPM_551.93` (ELF `.rodata` UI, system, battle, memory card, and name-entry strings)
- **verified** (scan of `0x003824C0..0x003934FF` and `0x0037D950..0x0037DA9C`):
  - **~358 Shift-JIS strings** in `0x003824C0..0x003934FF` (includes memory-card messages, shop/synthesis/dungeon/battle prompts, `はい`/`いいえ`, sort labels, plus internal debug error strings like `MEM_Entry` / `スクリプトエラーだぞ` to mark non-player/data).
  - Also 1 isolated string `"なし"` at `0x0029C790` (verify callers during extraction).
  - **Pointer formats (verified):** Referenced both by MIPS `lui`/`addiu` pairs in `.text` (`0x00100000..0x00274900`) and by 32-bit pointer tables in `.data` (128 data-section pointer hits). Relocating long strings to `PH[1]` (`0x01985000+`) only requires patching those `lui/addiu` pairs and `.data` pointers.
  - **Name-entry character tables (verified):**
    - `0x0037D950`: Hiragana grid + mode labels `英数`, `記`, `難`
    - `0x0037D9C0`: Full-width Latin grid `ａ..ｚ`, `．・’＠`, `Ａ..Ｚ` (both lowercase and uppercase already exist!)
    - `0x0037DA40`: Full-width digits `１..０`, circled numbers, Roman numerals, formal kanji numerals.
  - Note: `04_MODEL.UNI`, `06_TAKA.UNI`, `07_FUZZY.UNI`, `11EFFECT.UNI` have **no** player-facing Shift-JIS strings (prior scan hits in `01_MINKU`/`06_TAKA`/`07_FUZZY` were 8bpp `ART2` pixel noise).

## Control codes

- **verified** (disassembly of parser `0x00203570..0x00204060` + string table at `0x0038FCE0..0x0038FD5F`):

| Code | Args | Meaning (verified from disassembly) |
|---|---|---|
| `#n` | none | Line break (flushes line alignment via `0x002046B0`, advances Y by `LineH`) |
| `#Color[n]` | int `0..15` | Set text color index (`>= 16` resets to `0`) |
| `#Pos[x,y]` | int, int | Flush current line alignment, set absolute cursor `(x, y)` |
| `#Speed[n]` | int/float | Set typing speed (`0` = instant) |
| `#Effect[n]` | int | Set glyph visual effect |
| `#Swap[n]` | int | Substitute dynamic runtime string (e.g. protagonist's custom name) via `sprintf` |
| `#Scale[f]` | float | Set uniform glyph scale factor (e.g. `0.75`, `0.8`, `1.0`) |
| `#I[n]` | int `0..99` | Inline icon glyph (type 3; width table at `0x0029DBD0`, 24-byte entries) |
| `#Kn[slot,expr]` | int `0..2`, int | Inline portrait/expression trigger node (e.g. `#Kn[1,0]`, `#Kn[1,9999]`) |
| `#Style[n]` | int | Line alignment / style (`0` = left, `1` = centered, `2` = right; handled by `0x002046B0`) |
| `#LineH[n]` | int | Set line height in pixels |
| `#Width[f]` | float | Horizontal width/advance scale factor (e.g. `0.8`, `0.85`, `0.9`) |
| `#X[n]` | int | Horizontal offset / cursor X adjustment |
| `#Y[n]` | int | Vertical offset / cursor Y adjustment |

Format strings in the ELF also use standard C `printf` specifiers (`%s`, `%d`, `%f`) expanded before reaching the text parser.

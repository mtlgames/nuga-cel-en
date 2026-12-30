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
  - **6,265 nonempty Japanese inline strings** (3,760 distinct texts) plus 16 empty name tags. The phase 4 instruction walk supersedes the earlier 6,413 estimate.
    - `0xCD` (4,691): dialogue box lines
    - `0xD1` (1,025 nonempty + 16 empty): speaker name tags
    - `0xD3` (235): choice options
    - `0xF9` (148): floating / narration / tutorial lines
    - `0x0C` (166): debug log strings (`ムラサキ好感度-3`, etc. — verify in phase 5 whether never displayed)
    - Note: `0xE7`/`0xED`/`0xE5`/`0x06` inline blocks with `0xF8F3` bytes are binary data, not strings (filter cleanly during extraction).
  - Pointer format: `STCM2L` parameter `p0` = file-relative byte offset to 16-byte string header `(0, dwlen, 1, bytelen)`.

### 2. `UNION/01_MINKU.UNI` (System/map `STCM2L` scripts + leftover debug menu)
- **verified** (100% `STCM2L` parse across all 18 `CL3L` entries):
  - **83 inline strings** including 65 non-ASCII strings (55 distinct texts).
    - `id=1` (`main.DAT`) contains 29 debug options (`0xB9`), 13 labels (`0xBC`) and 4 speaker tags (`0xD1`). Options include `ゲームスタート`, `スクリプト起動`, `イベント立ちえチェック` and `いきなりワーるドマップ`. Each of six `戻る` options has a second, signed integer block.
    - `id=502` and `599` contain 5 map/event messages (`0xF9`). Both choices (`0xD3`) are in `599`. There are 18 debug prints (`0x0C`) in scripts 502–505 and 548–553.
    - `id=9` and `553` use 12 texture keys (`0xC5`), including `火` and `★`. Preserve those identifiers.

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
| 6 | `OriginClassified` | 81 | `0x44` | `0x00` (64B: category/effect label; never shown: its only reader, `0x1DF540`, takes the number at +0x40) |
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
- Effect messages (`0x38E5F0`..`0x38E650`, written by `0x1DF860`) begin with a text of the caller: "Name: Skill " (`0x38E5E0`), nothing (`0x38FEA8`), or "Name's " (`0x38FB28`, only for an item used on a girl; no such item is about money). The tables' counts and pointers are pairs from `gp-0x7994`/`-0x7990` (table 4), 8 bytes per table.
- **verified** (scan of `0x003824C0..0x003934FF` and `0x0037D950..0x0037DA9C`):
  - **~358 Shift-JIS strings** in `0x003824C0..0x003934FF` (includes memory-card messages, shop/synthesis/dungeon/battle prompts, `はい`/`いいえ`, sort labels, plus internal debug error strings like `MEM_Entry` / `スクリプトエラーだぞ` to mark non-player/data).
  - The isolated `なし` at `0x0029C790` has 11 references in the memory manager. At `0x18CD00` the caller loads it alongside the `MEM_Entry` diagnostic at `0x38C670`.
  - **Pointer formats (verified):** The 359 literals have 201 direct pointer sites and 345 MIPS instruction pairs. Some pairs span a matching `sq`/`lq` stack spill (e.g. `0x1DFA54..0x1DFA60`). No reference found by these patterns points inside a literal. Exclude the font bitmap, which contains two false hits for `0x38F000`. Verify relocation and signed low halves in the marker build.
  - **Name-entry character tables (verified):**
    - `0x0037D310`: 50 records of 32 bytes, each with a 16-byte variants/selector field at +4, including `英字`, `数字`, `第二水準`.
      Record (verified by disassembly of `0x223A40`, `0x2248C0`, `0x224BE0`): +0 `s32` kind (0 = the variants listed here, 2 = Latin page, 3 = number page, 4 = punctuation variants, 5 = kanji range), +4 up to 8 two-byte characters, +0x14 `s32` number of variants, +0x18 `s32` first Shift-JIS code of the kanji that follow, +0x1C `s32` how many. Cell n of the grid opens record n, so grid and records can be rewritten together without code.
    - The grid drawer `0x224500` reads two-byte characters up to a NUL: five per row, 25 per half, 40 px apart. The chosen character is a 16-bit code at `0x01983F78`; the page is `0x01983F7C`. Up to three two-byte characters fit a name half.
    - **English build** (`tools/keypad.py`, `script/keyboard.tsv`; every switch tested by `tools/name_check.py`): the grids are rebuilt in PH[1] with each typed character unchanged. Page selectors are cells `01 '0'+n`, drawn by `key_label` as ABC, 123, !?&, Kanji, Kana. Pages: 0 kana, 1 variants of a kana cell (records above), 2 letters, 3 digits. It opens on 2 (init `0x223500`) and stays on 2 and 3 while typing (`key_pick`, from `0x223ACC`); Cross goes 1 → 0, 0 and 3 → 2, and leaves from 2 (`key_cancel`, from `0x223B28`). Chosen cell: `0x01983F7E` on page 0, `0x01983F80` on the others. Typed name: `0x01983F50`, three two-byte cells per half, surname first.
    - `0x0037D950`: Hiragana grid + mode labels `英数`, `記`, `難`
    - `0x0037D9C0`: Full-width Latin grid `ａ..ｚ`, `．・’＠`, `Ａ..Ｚ` (both lowercase and uppercase already exist!)
    - `0x0037DA40`: Full-width digits `１..０`, circled numbers, Roman numerals, formal kanji numerals.
  - Note: `04_MODEL.UNI`, `06_TAKA.UNI`, `07_FUZZY.UNI`, `11EFFECT.UNI` have **no** player-facing Shift-JIS strings (prior scan hits in `01_MINKU`/`06_TAKA`/`07_FUZZY` were 8bpp `ART2` pixel noise).

### The hero's name

Surname at +0x40 and given name at +0x48 of the save data (`*0x00393AB0`), copied to +0 and +8 for the save list. Verified: the English build keeps that order in the save and swaps the arguments where both are shown (`NAME_ORDER` in `tools/english.py`):

| Shown | Call | Format |
|---|---|---|
| Confirmation of the name entry | `0x21D1E4` | `elf_3906C0` |
| Save and load list | `0x131C30` | `elf_383CF0` |
| Ruler of a ward, world map | `0x230EC4` | `0x3916F0`, ASCII only, so it has no row in `script/`; `0x2200A0` returns the two halves |

`#Swap[0]` is the surname alone and `#Swap[1]` the given name; only event 62 uses one (`#Swap[0]`).

## Extraction and coverage

`python -X utf8 tools/extract.py` creates missing UTF-8 JSON banks and the canonical CP932 table. It preserves existing files. Use `python -X utf8 tools/extract.py --check` to verify the original ISO hash, decode and re-encode each field with padding, and compare the source text and locations to the committed banks. The translation field defaults to `en` and can be selected with `--lang`.

| Bank | Rows | Location |
|---|---:|---|
| `event_NNN` | 6,203 | 152 distinct scripts. Apply each row to **every** ID in `members`, covering 6,281 physical slots. |
| `minku_NNN` | 83 | Same STCM2L format. For both script groups, add `base` to `offset` or `ptr` for member-relative positions. The word at `ptr` contains `offset - 16` relative to the script. |
| `sd_NN` | 2,291 | Member-relative offsets. 1,912 fixed fields have zero-based `record` and `field` byte offset. The 379 tooltip rows give the pointer word location in `ptr`. |
| `elf` | 359 | EE virtual addresses. Each `ptr` entry holds one pointer address or two instruction addresses in high/low order. |
| `keyboard` | 53 | EE addresses. Treat input variants and grids as engine data. Test selector labels and both Latin cases separately in phase 5. |

IDs use the source bank and original hexadecimal payload address. `max` counts bytes before the required NUL in the original slot. For ELF literals only the observed string and terminator are claimed. Measure rendered widths separately. Dialogue `speaker` is a linear hint from slot 0, 1 or 2. Opcode `0xCE` selects an OriginChara record or clears with 9999, `0xD1` supplies a label and `0xCD` selects the speaking slot. Branches and runtime names may change the actual speaker.

The 456 `data` rows preserve empty fields, zero placeholders, control-only tooltips, keyboard data, resource keys and diagnostic strings. Review the classification against marker shots if any of these appear to players. The 8,533 `todo` rows include punctuation, ASCII labels and debug menu options. The table escapes tab and newline bytes as `[09]` and `[0A]`. Use `GameTable` to keep decimal arguments such as `#Color[12]` literal.

The check walks all 297 STCM2L files including duplicates, verifies inline references and export targets, and rejects uncovered kana runs in code, SDL records and ELF literals. Global model and sprite data contain Japanese animation names such as `泣きループ` in MINKU 553. The separate phase 4 scan of all 11 UNI archives found NUL-terminated OriginChara names of at least two characters only in EVENT and SD. Coverage here excludes text rendered into graphics or movies and strings assembled at runtime. Check those against the graphics survey and marker build.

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

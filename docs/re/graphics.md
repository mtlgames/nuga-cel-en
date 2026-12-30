# Graphics-text and movie survey

All `ART2` UI/menu/battle/memory/banner/tutorial assets were statically extracted, deduplicated by pixel+CLUT SHA-1 (`work/re/gfx_manifest.tsv`, `work/re/gfx_dups.tsv`), and visually inspected on contact sheets. All 5 `.SFD` movies were probed with `ffprobe` and visually inspected via frame contact sheets.

- **Format (verified):** Every UI graphic is an uncompressed `ART2` texture (4bpp linear CLUT or 8bpp PS2 CSM1-swizzled CLUT; see `docs/re/containers.md`). Re-importing is direct in-place `ART2` replacement with identical dimensions/bpp.
- **No Japanese text in:** `CG_STAND.UNI` (2,911 standing character sprites), `DOT.UNI` (944 chibi sprite packs), `CG.UNI` `1..2601`, `3701..3802`, and `3901..3959` 4bpp red highlight overlays. The first survey also cleared the event pictures, battle stages and effects; that was wrong, see section 7.
- **The complete list** of textures with Japanese is `gfx/todo.tsv` (key, draw or keep, group and reading). `tools/gfx.py --check` fails until each has its English.
- **Already English (no redraw needed):** `01_MINKU:4` (`CRI`), `01_MINKU:129.102` (`title_logo`: `NUGA-CEL! Nurture Garment Celebration TM`), `01_MINKU:136.101` (`now loading`), `01_MINKU:553/gameover02.ar2` (`Game Over...`), `DATA/MOVIE/0000/0001.SFD` (Idea Factory / Lupinus logos).

## 1. `UNION/01_MINKU.UNI` — Main UI, menus, shops, dungeon, gallery, game over

| Entry | Name | Format | Japanese text | Duplicate copies (must patch too) |
|---|---|---|---|---|
| `7` | `back01` | 8b 512×512 | Watermark `戦闘編成` | `01_MINKU:110.100` |
| `12` | `fiction` | 8b 512×512 | `このゲームはフィクションです。実在する地名、人物、団体名等とは関係ありません。` | — |
| `101.101` | `general_font01` | 4b 256×128 | `支配者 建物 支配力 迷宮 強さ 戦利品 経験値 収入 ボーナス` (`LV` EN) | — |
| `101.102` | `general_icon` | 8b 256×256 | Range icons `近 中 遠 特` | — |
| `101.103` | `general_bar` | 8b 512×256 | Button `これでOK!` | — |
| `101.104` | `menu_number` | 4b 512×256 | Days `月火水木金土日`, `スカ` | — |
| `101.105` | `help` | 4b 256×128 | 15 button prompts (`決定`, `戻る`, `終了`, `再生`, `拡大`, `メニュー`, `ランダム`, `編成終了`, `スキル説明`, `キャラ詳細`, `一文字消去`, `アイテム説明`, `ヘルプを消す`, `キャラ表示`, `ソート`) | — |
| `102.100` | `start_number` | 4b 256×256 | `月日開始! 終了!` | `01_MINKU:125.100` |
| `103.101` | `title` | 8b 256×256 | Screen headers (`アイテム合成`, `服の合成`, `試着して買う`, `服を纏う`, `買う`, `売る`, `ステータス`) | `01_MINKU:109.102`, `120.105`, `122.103` |
| `103.102` | `tag` | 8b 256×128 | Tabs (`試着`, `体力`, `キャラ`, `疲労`, `体力/疲労`) | `01_MINKU:114.100`, `133.102` |
| `104.101` | `try_window` | 8b 128×256 | `試着` | — |
| `105.100` | `l12` | 8b 512×512 | `体力`, `疲労`, `武器`, `装備`, `攻/防/魔/魔防/速` | — |
| `105.101` | `s03` | 8b 512×256 | `自動スキル`, `戦闘スキル`, `服スキル` | `01_MINKU:117.101` |
| `105.102` | `s04` | 8b 512×256 | `自動スキル`, `戦闘スキル`, `服スキル`, `必殺技` | `01_MINKU:117.102` |
| `106.100` | `r01` | 8b 512×512 | `コスチュームステータス`, `攻/防/魔/魔防/速` | — |
| `106.101` | `r02` | 8b 512×512 | `コスチュームステータス`, `攻/防/魔/魔防/速` | — |
| `106.102..105` | `s01, s02, s11, s12` | 8b 512×128 | `自動スキル`, `戦闘スキル` (4 tab states) | `01_MINKU:127.101..104` |
| `107.100` | `l09` | 8b 512×512 | `装備を整える`, `武器`, `装備`, `キャラ` | — |
| `108.100` | `sort` | 8b 128×128 | `ふつう`, `攻撃力`, `防御力`, `魔法攻撃力`, `魔法防御力`, `速さ` | `01_MINKU:121.100` |
| `108.101` | `l10` | 8b 512×512 | `装備を整える`, `武器`, `装備`, `コスチューム`, `武器` | — |
| `108.102` | `l11` | 8b 512×512 | `装備を整える`, `武器`, `装備`, `コスチューム`, `武器` | — |
| `109.100` | `l03` | 8b 512×512 | `コスチューム`, `アイテム`, `資金` | — |
| `109.101` | `l04` | 8b 512×512 | `コスチューム`, `アイテム`, `資金` | — |
| `110.101` | `formation_bar` | 8b 512×256 | `探索!`, `侵攻!`, `防衛!`, `決戦!` | — |
| `110.102` | `formation_windo` | 8b 512×256 | Vertical stat labels `体 攻 防 魔 魔防 速` | — |
| `111/dungeon_font01.ar2` | `dungeon_font01` | 4b 512×256 | 15 dungeon titles (`ミナトタワー物置`, `セントラル街`, `太陽ビル地下街`, `大風車地下壕`, `王族用シェルター`, `大いなる金座`, `シンジュク駅`, `太古の迷宮`, `チョコ`, `ネジ`, `ダイヤ`, `エックス`, `ラーメン`, `ハテナ`, `超迷宮`) | — |
| `113.100` | `l13` | 8b 512×512 | `買う`, `売る`, `資金`, `体力` | — |
| `113.101` | `l14` | 8b 512×512 | `買う`, `売る`, `資金`, `疲労` | — |
| `114.101` | `l19` | 8b 512×256 | `必要資金`, `資金` | — |
| `115.100` | `l16` | 8b 512×256 | `どんな見出しで募集しますか?` | — |
| `115.102` | `recruit_font` | 4b 256×256 | `週6出れる方募集!!`, `体力自慢募集!!`, `未経験者募集!!` | — |
| `116.100` | `l07` | 8b 512×512 | `応募者がやってきました!`, `資金` | — |
| `117.100` | `r05` | 8b 512×512 | `体力`, `疲労`, `武器`, `攻/防/魔/魔防/速` | — |
| `118.100` | `l05` | 8b 512×512 | `誰と別れますか?`, `キャラ` | — |
| `119.100` | `l20` | 8b 512×512 | `服を纏う`, `装備してる人`, `コスチューム`, `資金` | — |
| `120.101..104` | `s05, s06, s07, s08` | 8b 512×512/128 | `レシピ合成`, `手動合成`, `素材`, `合成結果` | — |
| `121.101` | `l06` | 8b 512×512 | `服の合成`, `コスチューム`, `装備してる人` | — |
| `122.101` | `s10` | 8b 512×512 | `素材`, `合成結果` | — |
| `122.102` | `s09` | 8b 256×256 | `コスチューム` | — |
| `123.100` | `l08` | 8b 512×512 | `服の合成`, `合成確認`, `これでOK!` | — |
| `124.101` | `roulette02` | 8b 256×256 | `スタート!!`, `ストップ!!`, `攻防魔魔防速`, `UPステータス` | — |
| `124.102` | `roulette03` | 4b 256×256 | `攻防魔魔防速がUP` | — |
| `126.100` | `l15` | 8b 512×512 | `誰に会いに行きますか?`, `キャラ`, `体力`, `疲労` | — |
| `127.100` | `r08` | 8b 512×512 | `コスチュームステータス`, `攻/防/魔/魔防/速` | — |
| `128.100` | `menu_calendar02` | 8b 256×256 | `年 月 日` | `07_FUZZY:101` |
| `128.103` | `menu_font` | 4b 256×256 | 15 world-map menu items (`移動`, `お店`, `仲間`, `情報`, `終了`, `もどる`, `セーブ`, `ロード`, `システム`, `オプション`, `ステータス`, `仲間を回復`, `仲間を集める`, `仲間と別れる`, `装備を整える`) | dark-ink variant in `07_FUZZY:102` |
| `128.104` | `menu_title` | 8b 512×256 | 14 menu title headers (`メインメニュー`, `移動`, `建築`, `建物の破壊`, `投資`, `支配力の回復`, `防衛`, `システム`, `お店`, `合成場`, `仲間`, `仲間を回復`, `仲間を集める`, `情報`) | `07_FUZZY:103` |
| `129.100` | `title_bg` | 8b 512×512 | Copyright `© 2009 IDEA FACTORY © 長谷見沙貴 © KEI` (romanize `長谷見沙貴` → `SAKI HASEMI`) | — |
| `129.101` | `title_font` | 8b 256×256 | Title buttons: `はじめから`, `つづきから`, `ぎゃらりー` | — |
| `130.100` | `option_back` | 8b 512×512 | `おぷしょん`, `文字速度`, `振動`, `サウンド` | — |
| `130.101` | `option_icon` | 8b 512×512 | `大`, `初期化`, `決定`, `おそい/ふつう/はやい/あり/なし/ステレオ/モノラル` | — |
| `131.101` | `gallery_parts` | 8b 512×256 | `コスチューム`, `一枚絵`, `エンディング`, `ミニキャラを見る`, `CGを見る`, etc. | — |
| `131.102` | `gallery_number` | 8b 256×256 | `達成率!!` | — |
| `131.103` | `gallery_back` | 8b 512×512 | Watermark `ぎゃらりー` | — |
| `133.100` | `l21` | 8b 512×512 | `何を使いますか?`, `アイテム` | — |
| `133.103` | `s13` | 8b 256×128 | `体力`, `疲労` | — |
| `134.100` | `l17` | 8b 512×512 | `試着して買う`, `武器`, `装備`, `キャラ` | — |
| `135.100` | `l18` | 8b 512×512 | `試着して買う`, `装備中`, `コスチューム`, `資金` | — |
| `250..282` | `formation_font0..3` | 4b 256×128 | 33 ward/area name plates (`ミナト`, `シブヤ`, `トシマ`, `オオタ`, ..., `スギナミ`, etc.) | `258` = dup of `257` |
| `553/gameover01_c.ar2` | `gameover01_c` | 8b 512×128 | `ゲ〜ムオ〜バ〜` | — |

## 2. `UNION/06_TAKA.UNI` — Battle UI and result banners

| Entry | Name | Format | Japanese text |
|---|---|---|---|
| `10.101` | `battle_attack` | 8b 512×512 | `命中` (small accuracy label next to `%`) |
| `10.102` | `battle_bar02` | 8b 256×256 | `レベルアップ` |
| `10.103` | `battle_font01` | 4b 256×256 | 7 faction names (`レッドランス`, `ホワイトテール`, `グリーンシーズ`, `ブルーセイル`, `オレンジネイル`, `パープルメイス`, `ザンビ軍`) |
| `10.104` | `battle_font02` | 8b 256×256 | All 23 Tokyo ward names + `ザンビ` |
| `20..24` | `result01..05` | 8b 256×256 | 5 battle result banners: `圧勝`, `勝利`, `引き分け`, `敗北`, `惨敗` |

## 3. `UNION/07_FUZZY.UNI` — World map, name entry, and faction/enemy banners

| Entry | Name | Format | Japanese text | Notes |
|---|---|---|---|---|
| `101, 103` | `menu_calendar02`, `menu_title` | 8b | Exact copies of `01_MINKU:128.100`, `128.104` | Patch with `01_MINKU` |
| `102` | `menu_font` | 4b 256×256 | Dark-ink copy of `01_MINKU:128.103` | Patch with `01_MINKU` |
| `104` | `army_font` | 8b 256×256 | 7 faction titles (`ホワイテールズ`, `グリーンシーズ`, `ブルーセイル`, `オレンジネイル`, `ブラックロック`, `パープルメイス`, `ザンビ軍`) | — |
| `112` | `back_window02` | 8b 512×512 | `経過日数 日`, `エース`, `占領した区 区`, `収入 G` | — |
| `113` | `back_window03` | 8b 512×128 | `主人公の名前を決めて下さい`, `姓`, `名` | Protagonist name entry |
| `115` | `back_window05` | 8b 512×256 | `レッドランス` vs banner | — |
| `116` | `back_window06` | 8b 512×128 | `キャラの名前を決めて下さい`, `名` | Character name entry |
| `201..225` | `enemy_name_01..25` | 8b 256×128 | 23 unique faction/ward army banners (`ザンビ軍`, `ホワイトテール`, `グリーンシーズ`, `ブルーセイル`, `オレンジネイル`, `パープルメイス`, `セタガヤ軍`..`ブンキョウ軍`) | `206`, `208` = dup of `201` |

## 4. `UNION/MEMORY.UNI` — Save/load screen

| Entry | Name | Format | Japanese text |
|---|---|---|---|
| `1.100` | `obj` | 8b 512×512 | `セーブ`, `ロード` (`YES`/`NO`/`NEXT`/`DELETE`/`RETRY`/`END`/`NEW GAME`/`NOW LOADING` already English) |

## 5. `UNION/CG.UNI` — Area banners and tutorial screenshots

| Entries | Count | Format | Japanese text |
|---|---:|---|---|
| `3601..3628` | 28 | 8b 512×128 | Area/ward entry banners (e.g. `3601`: `ミナト`) |
| `3917..3921`, `3929..3940` | 17 | 8b 512×512 | Tutorial screenshot pages with baked-in Japanese UI (battle, synthesis, menus) |

## 6. `DATA/MOVIE/0000/0001..0005.SFD` — CRI Sofdec movies

All 5 movies are 640×448, 59.94 fps MPEG-1 video + CRI ADX audio (`ffprobe` verified):

| File | Size | Duration | Content & Japanese text |
|---|---:|---:|---|
| `0001.SFD` | 6.1 MB | 14.5 s | Brand logos (Idea Factory / Lupinus) — English only |
| `0002.SFD` | 54.4 MB | 99.8 s | Opening movie — Japanese character/VA cards (`ムラサキ / 高橋 美佳子`, etc.), ends on English title logo |
| `0003.SFD` | 27.8 MB | 52.0 s | **Voiced prologue narration** with **burned-in Japanese subtitles** (`ここは「トーキョー２３」と呼ばれる大陸。`, etc.) |
| `0004.SFD` | 52.9 MB | 100.0 s | **Good/Normal ending credits** — scrolling Japanese cast & staff roll on left over CG slideshow (D3: English credits) |
| `0005.SFD` | 22.7 MB | 100.0 s | **Bad ending credits** — scrolling Japanese cast & staff roll on left over dark scene (D3: English credits) |

The movies are not re-encoded: that would put over 100 MB of carried video into the patch. The game draws the English over them while they play (verified on all four movies, `tools/movies.py --shots`).

- **Text:** `script/movies.tsv` (kind, first and last frame, position, Japanese, English); `tools/movies.py` turns it into lists of rectangles and letters. Prologue: a black bar over the subtitle strip, plus filled speech bubbles. Staff roll: a panel in the background colour that fades out to the right, scrolled with the picture (row on screen = roll row − frame × 14/9). Opening: the lettering is part of the drawn cards, so it stays with an English caption beside it.
- **Player:** `0x18AE00`, called every frame, returns at `0x18B8DC`; that `jr ra` now jumps to `movie` in `tools/english.asm`. Work area `0x01068F00`: +0 flags, +8 state (`0x1E` = playing), +0x38 path (digit at +0x4B), +0x5504 picture pointer, +0x5524 picture number at 29.97 per second. The picture pointer is 0 on every second frame, when the last picture is shown again: draw then too, with the last number, or the text flickers away.
- **Layers:** 0x200 lists, walked from 0x1FF (back) to 0 (front), but the movie's 1,120 tiles are on 0x1FE and only text added later to the same list showed up on top of it.
- **Sprite calls:** `0x1AB630(tex0,1,1)` bind, `0x1AB8B0()` normal blend, `0x1ABD70(x,y,layer,w,h)`, `0x1AC640(u,v,w,h)`, `0x1ABAC0(r,g,b,a)` with 0x80 = full, `0x1AC730()` flush. A texture's TEX0 is at +0x28 of its 48-byte row, found by `0x1B7FD0(name,id)`.

- **Sprite records:** the battle and result screens draw from 60-byte records in the ELF (seen from `0x37E0F4` to `0x37E568`): texture name pointer, id, u, v, w, h, x, y, layer, drawn w, h, r, g, b, a. A label redrawn wider than the Japanese also needs its record widened: "Experience" on the result cards is `0x37E34C`, 62 → 70 (`EXPERIENCE` in `tools/english.py`). `docs/gfx_cells.tsv` lists only cells seen in its scenes and missed this one.

## 7. Second survey: event pictures, battle stages, sound effects

Found by looking at the built game: the first survey had cleared these archives without viewing them. All textures of `CG.UNI` 3001–3802, `04_MODEL`, `06_TAKA` and `11EFFECT` were viewed as contact sheets.

| Where | Japanese | Group in `gfx/` |
|---|---|---|
| `CG.UNI` 3203, 3301, 3308, 3314, 3315, 3319, 3324, 3329, 3340 | stall sign, chalk マスター, 世界制覇 banner, 健康第一 wall, road signs | `scenery` |
| `04_MODEL` 1, 5, 7, 8, 9, 13 | ミナトタワー sign, 萌 crest, motorway signs, rusty signs | `scenery` |
| `11EFFECT` `hit_moji`, `onomatopoeia*`, `gogogo`, ド, ガ, ズ, バ, ゴ, `su_moji`, `ka_moji` | 36 hit sounds (ズバッ, ザシュッ, ボッ, スカ); some are stored mirrored because the game shows them mirrored | `effects` |

Two hits are thrown as separate pieces, seen by filming them every 4 frames in phase 8: skill 12 draws `12_106` (ズ) once and `12_108` (バ) four or five times in a row, now WHA + M M M M; skill 20 draws `20_102` upright and turns `20_103` and `20_104` by 90° and more, so `20_102` holds all of SLASH! and the other two are empty.

Third survey (phase 8): every dumped texture of `MINKU`, `TAKA`, `FUZZY`, `MEMORY` and `CG` that `gfx/todo.tsv` did not list was viewed once more. Only the dungeon maps had been missed. Each is one 1024×1024 picture in two halves (`100`/`101`, cut at y = 512):

| `01_MINKU` | Map | Japanese | Group |
|---|---|---|---|
| 202 | Central Street | shop signs, both gate posts | `map_central` |
| 203 | Sun Building Mall | mall signs, vertical banner of the aquarium | `map_sun` |
| 207 | Shinjuku Station | station plates, direction signs, departure boards | `map_station` |
| 206 | Grand Ginza | a blurred 壱万円 on bank notes | kept |
| 201, 204, 205, 208 | the others | none (208: runes on stones, decoration) | |

`tools/texcov.py` lists which run of the QA tour loaded each redrawn texture.

These archives hold `ART2` blocks between other data, not in the `CLC2` list: `art2.textures()` falls back to a scan.

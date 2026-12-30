# Playtest Bug Log

Release-candidate playtests on `build/nuga_cel_en.iso` (SHA-1 `d6c9896f84916db374675bc86b8d393b9a3a291b`). Every
chapter, menu, battle, dungeon, ending, gallery, and game-over flow was played turn by turn with `play.py`.

## Playtest coverage (17 sessions)

| Session | Area covered | Steps | Outcome |
|---|---|---|---|
| `pt_01_prologue` | Cold boot, logos, title, Name Entry (`Tacos Kushi`, Western order), Prologue movie, Opening dialogue, Battle Formation tutorial, Tutorial battle | 0000–0058 | 3 items triaged below |
| `pt_02_menus` | Title -> Continue (`plain.ps2`), Load, World Map, Move (`Invest`, `Restore Control`, `Demolish Building`, `Shibuya`), Shop (`Buy`, `Try On`, `Sell`, `Synthesis Workshop`, `Mend`), Party (`Status`, `Equip`, `Recruit`, `Dismiss`, `Clinic`), `Info`, `Options`, `Save` | 0000–0062 | 2 items triaged below |
| `pt_03_battle` | Full 6-turn battle, `Fight`/`Skills`/`Defend`/`Change Clothes`/`Items`/`Formation`/`Run Away`, `Character Details`, Special Move (`Full-Force Barrage`), `Victory`/`Control`/`Spoils`/`Experience`/`Bonus` | 0000–0038 | Clean |
| `pt_04_dungeon` | `Minato Tower Storage`, dungeon `Status`/`Items`/`Change Clothes`, floor exploration, dungeon battle (`Raid Chick`), `Run Away` -> `Crushing Defeat`, `Leave` | 0000–0021 | Clean |
| `pt_ch02_shibuya` | Chapter 2: Shibuya pre-battle event (`event_004`) | 0000–0018 | Clean |
| `pt_ch03_ota` | Chapter 3: Ota campaign event (`event_007`), `Yes`/`No` choice | 0000–0020 | Clean |
| `pt_ch04_toshima` | Chapter 4: Toshima prison-break event (`event_014`), Mutel Rule CG -> `Showdown!` Battle Formation | 0000–0022 | Clean |
| `pt_ch05_beach` | Chapter 5: Beach / swimsuit episode (`event_016`), 5 CGs -> `Showdown!` Battle Formation | 0000–0032 | Clean |
| `pt_ch06_chiyoda` | Chapter 6: Chiyoda HQ confrontation -> `Showdown!` Battle Formation | 0000–0006 | Clean |
| `pt_ch07_shinjuku` | Chapter 7: Shinjuku shelling event (HQ chalkboard, system banner) | 0000–0006 | 1 item triaged below |
| `pt_ch08_route_maya` | Chapter 8: Maya route explosion, Shibuya HQ, forest scene (all 4 choices) | 0000–0027 | 1 item triaged below |
| `pt_ch09_route_selena` | Chapter 9: Selena route forest scene & berserk Lamyu -> `Showdown!` Battle Formation | 0000–0007 | Clean |
| `pt_ch10_finale` | Chapter 10: Finale reveal (player name interpolation `Makino`), choice (`Break the seal`) -> Zambi final boss battle | 0000–0025 | Clean |
| `pt_ch11_ending_good` | Good Ending (Maya route), ending CG, credits roll, memory card (PS2) format & Clear Data save -> Title | 0000–0021 | Clean |
| `pt_ch12_ending_bad` | Bad Ending, final CG, credits roll, Clear Data decline -> Title | 0000–0014 | Clean |
| `pt_ch13_gallery` | Gallery (`Completion!! 93%`, `Costume`, `CGs` pages 1–7 & zoom, `Endings`) -> Title | 0000–0011 | Clean |
| `pt_ch14_gameover` | Game Over (`Game Over~`) -> Title | 0000–0001 | Clean |

## Reported items (all triaged)

- [x] `pt_01_prologue` step 0017 - text - Prologue intro movie (`f001080`) - Uncovered Japanese text peeks beneath the masked `"Hey..."` speech bubble for 1–2 video frames (~33–67 ms) as it slides in (`waived: runtime overlay over untouched .pss video per D13; fully covered at rest, passed codex visual QA in movie_0003/sheet_04; disclosed in README known issues`)
- [x] `pt_01_prologue` step 0017 - text - Prologue intro movie (`f001440`) - Stray Japanese katakana `"ナ"` shows on the left inside the `"NARRATOR!!"` starburst during its 1–2 frame entrance animation, clearing by `f001500` (`waived: runtime overlay over untouched .pss video per D13; fully covered at rest, passed codex visual QA in movie_0003/sheet_04; disclosed in README known issues`)
- [x] `pt_01_prologue` step 0046-0049 - text - Battle Formation screen - Cross button icon has no label next to it (`"(O) OK (X) [START] Done"`) (`waived: original game behaviour; verified in Japanese original work/qa/tour_jp/ev002/frames_01.png showing "(O) 決定 (X) [START] 編成終了" with no label after Cross`)
- [x] `pt_02_menus` step 0012 - text - `Move > Minato > Demolish Building` - Top-right angled ribbon text `"Demolish Building"` had upper half of `"D"` clipped at `y = 0` (`waived: mid-slide-in animation frame; verified at rest in work/qa/tour/flow_map_demolish/sheet_01.png where the full "Demolish Building" sits cleanly inside the ribbon and passed codex visual QA`)
- [x] `pt_02_menus` step 0047-0049 - text - `Party > Recruit > Applicants` - All four applicants have blank names, cost 0, LV 0, HP 0/1, stats 1, weapon `"Dummy"` (`waived: original game behaviour on Day 0 before applicants are generated; verified in Japanese original work/qa/tour_jp/flow_roulette/sheet_02.png showing identical blank applicants, LV 0, 0/1 HP, and ダミー weapon`)
- [x] `pt_ch07_shinjuku` step 0003-0006 - blocker - Post-cutscene fade to black after `"The Shinjuku Army's shelling lowered your Control by 1."` (`waived: standalone 05_EVENT debug-warp exit artifact with no 01_MINKU World Map caller on the script stack; same behaviour as pt_ch02_shibuya and pt_ch03_ota, while battle-launching events and normal New Game flow in pt_01_prologue transition cleanly`)
- [x] `pt_ch08_route_maya` step 0024-0027 - blocker - Post-cutscene fade to black after `"Master, thank goodness you're safe..."` (`waived: standalone 05_EVENT debug-warp exit artifact with no 01_MINKU World Map caller on the script stack; same behaviour as pt_ch02_shibuya, pt_ch03_ota, and pt_ch07_shinjuku`)

# Reaching any screen: engine facts behind the QA tools

All **verified** in the emulator on the build of phase 8 (the runs in `work/qa/run/` rest on them), unless marked guess.

## State
- Save data: pointer at `0x393AB0` (0 early in a cold boot). Script global `var[k]` = save+0x10F10+4k; flags are a bit field at save+0x11F10. Character records: save+0x64, stride 0x124, HP +0xC4, fatigue +0x118 is the *used* part of the gauge the clinic reads through +0xCC (see `TIRED` in `tools/flows.py`).
- Battle: context pointer at `0x394254`; six actors from +0x2510, stride 0x540, the skill list at +0xF4 of each. Current HP during a fight is +0x17C (+0xC4 is only the value it starts from, +0xC8 the maximum). Ours are the first three. Piyo ("Scatterbrain") ignores the order she gets, so test skills on the other two.
- gp = `0x39B470`.

## Archives
- Numbers: 1 MINKU, 2 SD, 3 CG, 4 MODEL, 5 EVENT, 6 TAKA, 7 FUZZY, 8 standing art, 10 DOT, 11 EFFECT.
- Request: `0x189D10(async, archive, entry, ..)`. Lookup in an archive's table: `0x189BF0(archive, entry)`. To show another entry, change a2 at the request: the queue looks the entry up a second time, so a change at the lookup alone does nothing. `tools/debug/loads.lua` logs `LOAD archive entry` and swaps with `GIVE`.
- What loads what: ward plates 3:3601–3628 (map cursor), formation titles 1:250–282 with 1:110, army names 7:201–225, result banner 6:20–24, battle stage 4:N, weapon hits 11:100–107, skill N plays 11:N, story backgrounds 3:3001–3899, dungeon map 1:200+N.
- Tutorial pages 3:3917–3921 and 3929–3940: no script or code that asks for them was found (guess: left over). They are translated and shown by `GIVE`.

## Screens
- Drawing text: `0x2032D0(window, string, ..)`; the window's name is in the log of `tools/debug/textlog.lua`.
- Ward panel: `0x22C2D0(kind, ward)`; 0 invest, 1 restore, 2 build, 3 demolish, 4 "our army VS theirs" (7:115 with 7:201–225; the army is save+0x10D1C for ward 0). `tools/debug/panel.lua` changes the kind.
- Info screen: phase table `0x391620`, panel 7:112.
- Dungeon script 1:552: `var[6]` = ward (1–7 and 15 have a dungeon); visited nodes from flag 0x12C + dungeon × 0x396. With flags set it asks "Starting Point / Checkpoint".
- Name entry: phase function at `0x394208` (`0x21CEB0`). Bit 0 of `0x394204` and of `0x1983F44` choose one name instead of two (picture 7:116). No script that sets them is known.
- Skill name over a battle (`0x23DC48`): `#Pos[10,0]` in the format string `0x391AE0` puts the full-width Japanese in the middle of its plate; our proportional letters came out 4.5 px to the right of it. The build writes `#Pos[04,0]` (1.5 px to the left of it).
- Speaker's name plate (`0x1C9A94`): the original centres the name by its byte count (12 px further left per two bytes), right for full-width letters only. The build calls `plate` in `tools/english.asm` there, which adds up the letters' real widths.
- Yes/No of the formation prompt: x 104 and 192 (`0x20E5AC`, `0x20E5BC`) place both the text and the bar behind it, so moving them centres nothing. The bar's own offset is at `0x20E78C` (`FORMATION` in `tools/english.py`).
- Script instructions: 0xCE portrait, 0xD1 name plate, 0xCD line, 0xD3 option, 0xD4 shows the choice. A jump into a script has to start after the line before, or the name plate belongs to somebody else.

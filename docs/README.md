# NUGA-CEL! Nurture Garment Celebration (PS2) — English Translation v{VERSION}

Unofficial English fan translation of **NUGA-CEL! Nurture Garment Celebration** (PlayStation 2, Idea Factory, 2009).

This archive contains only an xdelta3 patch and this README. It holds no game data; you need your own dump of the
Japanese PlayStation 2 DVD (`SLPM-55193`). Do not share pre-patched disc images.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (all routes, side events, endings) | Translated |
| Menus, items, costumes, skills, system messages | Translated |
| Name entry | Translated (opens on Latin `ABC`; `123`, `!?&`, `Kanji`, and `Kana` pages preserved) |
| Title screen, battle effects, signage & graphics with text | Translated (4 unreadable scenery signs and painted artwork lettering kept as original art) |
| Opening movie, prologue movie & ending credits | Translated (English captions/text rendered over the original movies) |

## Base disc & patched image hashes

Apply the `.xdelta` patch to a clean Japanese dump of **NUGA-CEL! Nurture Garment Celebration** (`SLPM-55193`, Redump):

- **Base ISO:** `{BASE}`
- **Base MD5:** `20a8d26b46792df3c4d0e581197bc203`
- **Patched ISO:** `{PATCHED}`

## How to patch

Use **Delta Patcher** (GUI) or **xdelta3** (CLI):

```sh
xdelta3 -d -s "Nuga-Cel!.iso" "Nuga_Cel_EN_v{VERSION}.xdelta" "nuga_cel_en.iso"
```

## Running the patched game

- Tested in **PCSX2** (headless QA fork `qa-2` with Japanese PS2 BIOS).
- **Cold boot:** Start from a fresh boot or an in-game memory card save — do not load savestates made on the Japanese
  disc or an earlier patch version.

## Known issues & notes

- Saves created on the Japanese disc load, but character names already written into the save (your protagonist and
  recruited girls) stay in Japanese because the game copies names into the save record when created.
- Protagonist names are limited to 6 characters per half (given name and surname), matching the save record size.
- Painted Japanese lettering that is part of character or movie artwork stays as original art: the painted name cards in
  the opening movie and the armband in the prologue movie (both carry English captions), the student council kanji on
  Maya's school costume armband, and company logos in the credits.
- Because English movie text is rendered at runtime over the untouched original `.pss` video, a sliver of Japanese can
  briefly peek for 1–2 frames as the prologue movie's animated speech bubbles slide or pop into place before settling
  behind their English masks.
- Four tiny/unreadable background scenery textures remain unchanged.
- Speech bubbles type at the original character speed; pressing Circle reveals the full line at once, as in the
  original game.
- Seven dungeon trap notices draw after the game closes its text window, showing only the cursor — this happens on the
  original Japanese disc as well.
- The save-file title shown inside the PS2 console's own Memory Card browser remains untranslated.

## Credits & licence

- **Tools & English translation:** MIT licence (source at https://github.com/mtlgames/nuga-cel-en).
- **Font:** Fredoka (SIL OFL 1.1), rendered into the game's HalfFont texture and redrawn labels at build time.
- **Original game:** NUGA-CEL! Nurture Garment Celebration is (c) 2009 Idea Factory, Saki Hasemi, and KEI. This is an
  unofficial fan project not affiliated with the rights holders.
- **AI disclosure:** This translation was produced with extensive AI assistance. Bug reports and corrections are welcome
  at https://github.com/mtlgames/nuga-cel-en/issues.

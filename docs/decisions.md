# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-30 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Standing answer in the harness prompt. |
| D2 | 2026-12-30 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-30 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-30 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first. |
| D5 | 2026-12-30 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-30 | Specs and plans | need approval, pre-approved | Pre-approved: continue through every checkpoint. The run ends at a built, verified release zip; no publishing, no visibility change. |
| D7 | 2026-12-30 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py`. |
| D8 | 2026-12-30 | Suggestive content (agent's call, not the user's) | - | The script was sampled first: swimsuit and embarrassment comedy, nothing explicit, no stated ages. Translate faithfully, never racier than the source; stop and note it here if a scene turns out otherwise. |
| D9 | 2026-12-30 | Spelling of the heroines' names (agent's call under D2) | Hepburn, the opening movie | The shirts in the opening movie carry the official Latin names: Rayre, Selena, Kurette and the others in `glossary.md`. |
| D10 | 2026-12-30 | English font (agent's call under D4) | native fixed 14 px letters, proportional font | Proportional: fixed letters gave 24 per bubble line, Fredoka with its own advances about 32. |
| D11 | 2026-12-30 | Strings longer than the fixed 15 or 63 bytes (agent's call under D4) | shorten, code change | A small hook looks long strings up in a table, so no item or skill name is abbreviated. |
| D12 | 2026-12-30 | Hero's random names (agent's call) | any length, 6 letters | At most 6 letters per half: they are typed into, and saved in, a 6-byte field. |
| D13 | 2026-12-30 | Movies (agent's call under D3 and D5) | re-encode, draw over them | Drawn over them while they play: re-encoding would put over 100 MB of the original video in the patch. The name cards in the opening are part of the painted picture, so they stay and get an English caption. |
| D14 | 2026-12-30 | Battle sound effects and signs in the scenery (agent's call under D5) | keep as art, redraw | Redrawn in English like every other label. |
| D15 | 2026-12-30 | Page selectors of the name entry (agent's call under D4 and D5) | symbols, English labels | Labels ABC, 123, !?&, Kanji and Kana. The game opens on the Latin letters and stays there while typing; every original character can still be typed. |
| D16 | 2026-12-30 | Old School Suit (Tag) (agent's call under D4) | Old School Swimsuit (Name Tag), Old School Suit (Tag), Tagged Old Swimsuit | The full name overflows four lists, up to 239 of 163 pixels. Keeps school and the old design; the description says swimsuit. |
| D17 | 2026-12-31 | Publishing v1.0 | - | The user asked to publish, then clean up. Replaces the "no publishing, no visibility change" part of D6 for v1.0; a later release still needs the user's word. |

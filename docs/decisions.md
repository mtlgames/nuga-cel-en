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

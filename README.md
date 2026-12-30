# NUGA-CEL! Nurture Garment Celebration English translation

Unofficial English fan translation of **NUGA-CEL! Nurture Garment Celebration** (PlayStation 2, Idea Factory, 2009):
the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game (`SLPM-55193`). Do not share pre-patched ROMs
or disc images.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a
savestate or memory card save helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story (all routes, side events, endings) | Translated, verified in emulator |
| Menus, items, costumes, skills, system messages | Translated, verified in emulator |
| Name entry | Translated (`ABC`, `123`, `!?&`, `Kanji`, `Kana`; Western name order) |
| Title screen, battle effects, scenery signs & graphics with text | Translated (4 unreadable scenery textures and painted artwork lettering kept as original art) |
| Movies & credits | Translated (English text/captions rendered over the original movies) |

## Base disc

- **Game:** NUGA-CEL! Nurture Garment Celebration (`SLPM-55193`, Japan, Redump)
- **Size:** 2,140,930,048 bytes
- **CRC32:** `D7229CB5`
- **MD5:** `20a8d26b46792df3c4d0e581197bc203`
- **SHA-1:** `469819af70a4fec79c1b21872824f5fa6aa00071`

## Emulator & cold-boot note

- Tested in **PCSX2** (headless QA fork `qa-2` with Japanese PS2 BIOS).
- **Cold boot:** Always start from a fresh boot or an in-game memory card save. Savestates from the Japanese disc or an
  older build carry old code and textures.

## Known issues & notes

- Saves from the Japanese game load, but names already stored in them (protagonist and recruited girls) stay Japanese:
  the game copies a name into the save when it first appears.
- Protagonist given name and surname are at most 6 characters each (matching the save record size).
- Painted Japanese lettering inside character or movie artwork stays as original art: the opening movie name cards and
  prologue armband (both with English captions), the student council kanji on Maya's school armband, and company logos
  in the credits. Four unreadable scenery signs also remain unchanged.
- Because English movie text is rendered at runtime over the untouched original `.pss` video, a sliver of Japanese can
  briefly peek for 1–2 frames as the prologue movie's animated speech bubbles slide or pop into place before settling
  behind their English masks.
- Seven dungeon trap messages draw after the game closes its text window (showing only the cursor), matching the
  Japanese disc.
- Speech bubbles type at the Japanese character speed; pressing Circle shows the line at once, as in the original.
- The save-file title shown in the PS2 console's own Memory Card browser was not translated.
- See [Issues](../../issues) for any open bug reports.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Redrawn English label, banner, battle effect and scenery tables. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics, movies, lint, QA, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build from source

Use Python 3.12+ on Windows and your own Japanese dump (`rom/Nuga-Cel!.iso`). Extract the
[mkps2iso 1.1.1 Windows archive](https://github.com/N4gtan/mkps2iso/releases/download/v1.1.1/mkps2iso-1.1.1-win64.zip)
under `tools/mkps2iso/` so both executables are in `tools/mkps2iso/mkps2iso-1.1.1-win64/`, and place `armips.exe` in
`tools/armips/`.

```sh
git clone https://github.com/mtlgames/nuga-cel-en
cd nuga-cel-en
# copy your dump to: rom/Nuga-Cel!.iso (checked against rom.sha1)
python -X utf8 tools/build.py --identity               # -> build/identity.iso (byte-identical check)
python -X utf8 tools/build.py                          # -> build/nuga_cel_en.iso
python -X utf8 tools/check.py --slow                   # pytest suite including a full rebuild
python -X utf8 tools/release.py --version 1.0          # -> release/Nuga_Cel_EN_v1.0.zip
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & licence

Tools and English translation: MIT. Font: Fredoka (SIL OFL 1.1, see `docs/fonts.md`). The original Japanese text in
`script/` is Idea Factory's and is included only so the translation can be checked against it. NUGA-CEL! is (c) 2009
Idea Factory, Saki Hasemi and KEI; this project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.

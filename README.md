# NUGA-CEL! Nurture Garment Celebration English translation

Unofficial English fan translation of **NUGA-CEL! Nurture Garment Celebration** (PlayStation 2, Idea Factory, 2009):
the source text and tools that build the patch. Work in progress: no patch yet.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Done, seen in the emulator |
| Menus, items, skills, system messages | Done, seen in the emulator |
| Title screen, logos, graphics with text | Done, seen in the emulator |
| Movies, credits | Done: English text over the original movies |

Saves from the Japanese game load, but names already stored in them (yours and those of the girls you recruited) stay
Japanese: the game copies a name into the save when it first appears.

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Verify the unedited disc build

The current build reproduces the Japanese disc byte for byte. Use Python 3.12+ on Windows and your own dump. Extract the [mkps2iso 1.1.1 Windows archive](https://github.com/N4gtan/mkps2iso/releases/download/v1.1.1/mkps2iso-1.1.1-win64.zip) under `tools/mkps2iso/` so both executables are in `tools/mkps2iso/mkps2iso-1.1.1-win64/`.

```sh
git clone https://github.com/mtlgames/nuga-cel-en
cd nuga-cel-en
# copy your dump to: rom/Nuga-Cel!.iso
#   (2140930048 bytes, SHA-1 469819af70a4fec79c1b21872824f5fa6aa00071; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py --identity               # -> build/identity.iso after byte comparison
python -X utf8 tools/check.py --slow                   # pytest suite including a full rebuild
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Idea Factory's and is included only so
the translation can be checked against it. NUGA-CEL! is (c) 2009 Idea Factory, Saki Hasemi and KEI; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.

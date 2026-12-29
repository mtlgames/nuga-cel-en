# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started; phase 0 is done). No build yet.
- **Done:** phase 0: emulator (PCSX2 QA fork qa-2), BIOS and patch tools fetched; `emu.py --selfcheck` passes on the original; the in-session guard blocks `sed -i`; boot route reaches the title menu; `tools/doctor_check.py` green. First look at the disc in `docs/re/disc.md`.
- **Next:** phase 1 (SKILL.md table): `.UNI` container format, string pointers, control codes, free space, font, graphics-text survey (title menu, menus, movies with Japanese text). Three web searches (2026-12-30) turned up no earlier English patch; romhacking.net and GBAtemp not checked directly.
- **Not tested:** typing on a real keyboard in the emulator window (`humanqa.py play`): unattended run, only scripted input was checked.
- **Open bugs:** none.
- **Waiting on the user:** nothing.

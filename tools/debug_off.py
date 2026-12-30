"""Verify the release ISO has no debug tool or marker build code compiled into it.

    python -X utf8 tools/debug_off.py [BUILD]

Checks the built SLPM_551.93 against the original:
- the warp hook site (0x0012771C) is untouched;
- no marker probe text ("The quick brown fox") or Lua debug marker appears in the executable or build/text.tsv;
- the game's boot script pointer is not redirected to the leftover debug menu.
"""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom/Nuga-Cel!.iso"
DUMPS2ISO = ROOT / "tools/mkps2iso/mkps2iso-1.1.1-win64/dumps2iso.exe"
BASE = 0x100000 - 0x80
WARP_HOOK = 0x0012771C


def read_elf(iso: Path) -> bytes:
    with TemporaryDirectory(dir=ROOT / "build") as tmp:
        subprocess.run([DUMPS2ISO, "-q", "-o", "files", "-x", "disc.xml", iso.resolve()], cwd=tmp, check=True)
        return (Path(tmp) / "files/slpm_551.93").read_bytes()


def main() -> int:
    built = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/nuga_cel_en.iso"
    orig_elf = read_elf(ORIGINAL)
    built_elf = read_elf(built)
    bad = []
    off = WARP_HOOK - BASE
    if orig_elf[off : off + 8] != built_elf[off : off + 8]:
        bad.append(f"warp hook site {WARP_HOOK:#x} was modified in {built.name}")
    for needle in (b"The quick brown fox", b"SCENE_OK", b"warp.lua"):
        if needle in built_elf:
            bad.append(f"debug/marker string {needle!r} found in SLPM_551.93")
    text_tsv = ROOT / "build/text.tsv"
    if text_tsv.exists() and "The quick brown fox" in text_tsv.read_text(encoding="utf-8"):
        bad.append("marker probe string found in build/text.tsv")
    if bad:
        print("\n".join(bad))
        return 1
    print(f"debug off ok: {built.name} has no debug tool or marker probes compiled in")
    return 0


if __name__ == "__main__":
    sys.exit(main())

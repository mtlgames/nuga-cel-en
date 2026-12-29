"""Build the PS2 disc from the supported Japanese dump."""
import argparse
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import check_rom
from uni import SECTOR, read_uni, write_uni

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom/Nuga-Cel!.iso"
TOOLS = ROOT / "tools/mkps2iso/mkps2iso-1.1.1-win64"


def restore_module_alias(image: Path) -> None:
    """Restore the mastered ISO9660 short name. UDF keeps soundmod_hd.irx."""
    # SLPM-55193, mkps2iso 1.1.1. This is the last record of MODULES.
    # Only the name, its record length and the two directory sizes change.
    long_name = b"SOUNDMOD_HD.IRX;1"
    short_name = b"SOUNDM~1.IRX;1"
    record = 263 * SECTOR + 696
    sizes = (261 * SECTOR + 322 + 10, 263 * SECTOR + 10)  # root entry and "."
    with image.open("r+b") as disc:
        disc.seek(record)
        entry = disc.read(64)
        if entry[:1] != b"\x40" or entry[32:] != bytes([len(long_name)]) + long_name + bytes(14):
            raise ValueError("unexpected MODULES/SOUNDMOD_HD.IRX directory record")
        for pos in sizes:
            disc.seek(pos)
            if disc.read(8) != struct.pack("<I", 760) + struct.pack(">I", 760):
                raise ValueError("unexpected ISO9660 MODULES directory size")
        disc.seek(record)
        disc.write(b"\x3e")
        disc.seek(record + 32)
        disc.write(bytes([len(short_name)]) + short_name + bytes(3))
        for pos in sizes:
            disc.seek(pos)
            disc.write(struct.pack("<I", 758) + struct.pack(">I", 758))


def repack_archives(folder: Path) -> None:
    archives = sorted(folder.glob("*.uni"))
    if len(archives) != 11:
        raise ValueError(f"expected 11 UNI archives, found {len(archives)}")
    members = 0
    for archive in archives:
        rebuilt = archive.with_suffix(".tmp")
        with archive.open("rb") as source, rebuilt.open("xb") as dest:
            members += write_uni(dest, read_uni(source))
        rebuilt.replace(archive)
    print(f"Rebuilt {len(archives)} UNI archives ({members} members)", flush=True)


def verify_identical(original: Path, rebuilt: Path) -> None:
    with original.open("rb") as src, rebuilt.open("rb") as dst:
        while True:
            block = src.read(1024 * 1024)
            if block != dst.read(1024 * 1024):
                raise ValueError(f"disc mismatch in block starting at byte {src.tell() - len(block)}")
            if not block:
                return


def build(output: Path, edits=None) -> None:
    """edits: None rebuilds the original, a dict inserts marker text, a function changes the unpacked tree."""
    check_rom.check()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        image = work / "disc.iso"
        # Let mkps2iso assign LBAs in XML order so later edits can grow files.
        subprocess.run([TOOLS / "dumps2iso.exe", "-q", "-o", "files", "-x", "disc.xml", ORIGINAL],
                       cwd=work, check=True)
        if edits is None:
            repack_archives(work / "files/union")
        elif callable(edits):
            edits(work / "files")
        else:
            from insert import insert
            insert(work / "files", edits)
        subprocess.run([TOOLS / "mkps2iso.exe", "-q", "-o", image.name, "disc.xml"],
                       cwd=work, check=True)
        restore_module_alias(image)
        if edits is None:
            verify_identical(ORIGINAL, image)
        image.replace(output)
    print(f"{output} ({output.stat().st_size:,} bytes)")


def build_identity(output: Path) -> None:
    build(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true", help="verify the unedited build separately")
    args = parser.parse_args()
    if args.identity:
        build_identity(ROOT / "build/identity.iso")
    else:
        import english
        build(ROOT / "build/nuga_cel_en.iso", english.apply)

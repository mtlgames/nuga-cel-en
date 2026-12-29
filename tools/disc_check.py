"""Nothing on the English disc differs from the Japanese one outside the places the build is meant to write.

    python -X utf8 tools/disc_check.py [BUILD]       # default build/nuga_cel_en.iso

Both discs are unpacked (files move on the English disc, so the images cannot be compared directly). Allowed:
- slpm_551.93: the pointer slots of script/elf.json, the hook and patch sites listed here, and data appended after it;
- UNION archives: string fields, their pointer and length words and appended script text; the textures named in
  gfx/*.tsv; the HalfFont (01_minku member 0);
- every other file: nothing.
Exit code 0 when that holds; else the first stray offsets of each file.
"""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import art2
import english
import gfx
import insert
import keypad
from stcm import require, subfiles, u32
from uni import read_uni

ROOT = Path(__file__).resolve().parents[1]
BASE = english.BASE
SCRIPT_ARCHIVES = {'01_minku.uni': 'minku', '02_sd.uni': 'sd', '05_event.uni': 'event'}
# (address, bytes) of the code and data the build patches in place.
SITES = [
    (0x250, 2), (0x54 + 4, 4), (0x54 + 16, 8),                  # file offsets: InitHeap, PH[1]
    (0x273294, 4),                                              # libc sbrk
    (0x1F92D4, 4), (0x2108B4, 4), (0x212258, 4), (0x24D198, 4), (0x258C28, 4), (0x25A340, 4), (0x25B430, 4),
    (0x25BD04, 4), (0x3920D0, 44), (0x392AC0, 44),              # vertical names
    (english.ADVANCE, 8), (english.COPY, 16), (english.PLAYER_END, 4),
    *[(addr, len(old)) for addr, old, _ in english.NAME_ORDER],
    (english.EXPERIENCE + 16, 4), (english.EXPERIENCE + 36, 4),
    *[(addr, 8) for _, sites in keypad.GRIDS.values() for addr in sites],
    (0x2245E4, 4), (0x224774, 4), (0x223ACC, 8), (0x223B28, 4), (0x223520, 8),        # name entry pages
    (0x2220C0, 8), (0x222530, 8), (0x2223C0, 8), (0x2224C0, 8), (0x223260, 8),        # typed name
    (0x222F00, 8), (0x222344, 20), (0x222DC0, 8),
]
FILE_OFFSETS = 0x1000           # addresses below this in SITES are offsets into the file


def unpack(image, folder):
    subprocess.run([ROOT/'tools/mkps2iso/mkps2iso-1.1.1-win64/dumps2iso.exe', '-q', '-o', 'files', '-x', 'disc.xml',
                    Path(image).resolve()], cwd=folder, check=True)
    return Path(folder)/'files'


def stray(old, new, allowed):
    """Offsets of bytes that differ within len(old) and lie in no allowed (start, size)."""
    n = min(len(old), len(new))
    changed = np.frombuffer(old, np.uint8, n) != np.frombuffer(new, np.uint8, n)
    for start, size in allowed:
        changed[start:start+size] = False
    out = np.flatnonzero(changed).tolist()
    if len(new) < len(old):
        out.append(len(new))
    return out


def banks():
    """{archive prefix: {member: rows}} and the ELF rows."""
    members, elf = {}, []
    for path in sorted((ROOT/'script').glob('*.json')):
        rows = json.loads(path.read_text(encoding='utf-8'))
        prefix = path.stem.split('_')[0]
        if path.stem == 'elf':
            elf = rows
            continue
        if path.stem != 'sd_18':    # the tooltip table is rebuilt whole; elsewhere only rows with English are written
            rows = [row for row in rows if row['en'] and row['status'] != 'data']
        if prefix in SCRIPT_ARCHIVES.values() and rows:
            for member in rows[0].get('members', [int(path.stem.split('_')[1])]):
                members.setdefault(prefix, {})[member] = rows
    return members, elf


def elf_allowed(rows):
    out = [(addr if addr < FILE_OFFSETS else addr - BASE, size) for addr, size in SITES]
    out += [(english.vwf.LUT - BASE + code, 1) for code in insert.CELLS]
    for row in rows:
        if row['en']:
            for ref in row['ptr']:
                out += [(p - BASE, 4 if len(ref) == 1 else 2) for p in ref]
    return out


def script_allowed(data, rows):
    """(ranges, end of the original script): anything after the end may be appended text."""
    head = rows[0]['base']
    parts = list(subfiles(data))
    end = head + parts[-1][1]
    out = []
    for row in rows:
        out += [(head + row['offset'], row['max'] + 1), (head + row['ptr'], 4)]
    if data[:4] == b'CLC2':
        out.append((16, 4))
    else:
        out += [(u32(data, 0x68) + (len(parts) - 1)*0x230 + 0x208, 4), (0x64, 4)]
    return out, end


def database_allowed(data, rows):
    if data.startswith(b'TLL000'):
        return [(row['ptr'], 4) for row in rows] + [(1600, len(data))]
    return [(row['offset'], row['max'] + 1) for row in rows]


def textures_allowed(data, redrawn):
    return [(offset, size) for offset, size, _ in art2.textures(data)
            if art2.digest(data[offset:offset+size]) in redrawn]


def archive(name, old, new, rows, redrawn):
    """Problems in one UNION archive."""
    bad = []
    with old.open('rb') as a, new.open('rb') as b:
        pairs = zip(read_uni(a), read_uni(b), strict=True)
        for (member, before), (other, after) in pairs:
            require(member == other, f'{name}: member order')
            if before == after or (name == '01_minku.uni' and member == 0 and len(before) == len(after)):
                continue
            allowed = textures_allowed(before, redrawn) if name in art2.ARCHIVES else []
            grows = False
            if member in rows:
                if name == '02_sd.uni':
                    ranges = database_allowed(before, rows[member])
                    grows = before.startswith(b'TLL000')
                    allowed += ranges
                else:
                    ranges, end = script_allowed(before, rows[member])
                    allowed += ranges + [(end, len(before))]
                    require(not any(before[end:]), f'{name}:{member}: data after the script')
                    grows = True
            at = stray(before, after, allowed)
            if len(after) != len(before) and not grows:
                at.append(min(len(after), len(before)))
            if at:
                bad.append(f'{name} member {member}: {len(at)} stray bytes, first at {at[0]:#x}')
    return bad


def compare(old, new):
    members, elf_rows = banks()
    keys = {key for group in gfx.groups() for key in gfx.by_key(group)}
    index = [line.split('\t') for line in art2.INDEX.read_text(encoding='utf8').splitlines()]
    redrawn = {row[1] for row in index if row[0] in keys}
    names = [{p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()} for root in (old, new)]
    bad = [f'only on one disc: {name}' for name in sorted(names[0] ^ names[1])]
    changed = 0
    for name in sorted(names[0] & names[1]):
        a, b = old/name, new/name
        if a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes():
            continue
        changed += 1
        if a.name.lower() == 'slpm_551.93':
            at = stray(a.read_bytes(), b.read_bytes(), elf_allowed(elf_rows))
            if at:
                bad.append(f'{name}: {len(at)} stray bytes, first at offsets {[hex(x) for x in at[:8]]}')
        elif a.parent.name.lower() == 'union':
            prefix = SCRIPT_ARCHIVES.get(a.name.lower())
            bad += archive(a.name.lower(), a, b, members.get(prefix, {}), redrawn)
        else:
            bad.append(f'{name}: changed')
    return bad, changed, len(names[0])


def main():
    build = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'build/nuga_cel_en.iso'
    with TemporaryDirectory(dir=ROOT/'build') as tmp:
        folders = []
        for label, image in (('jp', ROOT/'rom/Nuga-Cel!.iso'), ('en', build)):
            (Path(tmp)/label).mkdir()
            folders.append(unpack(image, Path(tmp)/label))
        bad, changed, total = compare(*folders)
    print('\n'.join(bad) or f'{total} files, {changed} changed, every change in a declared place')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

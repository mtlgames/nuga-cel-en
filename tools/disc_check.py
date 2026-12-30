"""The English disc holds exactly the writes the build declares, and the game reads the intended text through them.

    python -X utf8 tools/disc_check.py [BUILD]       # default build/nuga_cel_en.iso

Three discs are unpacked (files move on the English disc, so the images cannot be compared directly): the Japanese
one, the build, and the Japanese one with the build's edits applied afresh.
- The write log of that fresh edit (tools/writes.py) holds on the build: every write is still there, began from the
  Japanese bytes and overlaps no other, and nothing else differs but zero padding.
- The build equals the fresh edit byte for byte: every write has its expected new bytes, nothing else is on the disc.
- The fresh edit differs from the Japanese disc only in declared ranges, which do not overlap:
  - slpm_551.93: the pointer slots of script/elf.json, the hook and patch sites listed here, and the second segment,
    exactly as long as its program header says;
  - UNION archives: string fields, their pointer and length words, script text appended for the longer lines (the
    member grows by those blocks and its sector padding, no more); the textures named in gfx/*.tsv; in the HalfFont
    (01_minku member 0) the cells of the English glyphs and the palette;
  - every other file: nothing.
- tools/ref_check.py: every pointer leads to the intended text, nothing still reads the Japanese of a translated row,
  and every Japanese run left has a reason.
Exit code 0 when all hold.
"""
import subprocess
import sys
from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory

import numpy as np

import art2
import english
import gfx
import insert
import keypad
import ref_check
import vwf
import writes
from stcm import require, subfiles, u32
from uni import SECTOR, read_uni

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT/'rom/Nuga-Cel!.iso'
BASE = english.BASE
SCRIPT_ARCHIVES = ref_check.ARCHIVES
FONT_ROW, FONT_PALETTE = 128, 32 + 256*128
# (address, bytes) of the code and data the build patches in place.
SITES = [
    (0x250, 2), (0x54 + 4, 4), (0x54 + 16, 8),                  # file offsets: InitHeap, PH[1]
    (0x273294, 4),                                              # libc sbrk
    (0x1F92D4, 4), (0x2108B4, 4), (0x212258, 4), (0x24D198, 4), (0x258C28, 4), (0x25A340, 4), (0x25B430, 4),
    (0x25BD04, 4), (0x3920D0, 44), (0x392AC0, 44),              # vertical names
    (english.ADVANCE, 8), (english.COPY, 16), (english.PLAYER_END, 4), (english.NAME_PLATE, 28),
    *[(addr, len(old)) for addr, old, _ in english.NAME_ORDER + english.PLATES + english.FORMATION],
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


def files(root):
    """Relative paths in lower case: the inserter writes its own spelling of an archive's name."""
    return {p.relative_to(root).as_posix().lower() for p in root.rglob('*') if p.is_file()}


def padded(size):
    return -(-size // SECTOR)*SECTOR


def stray(old, new, allowed):
    """Offsets of bytes that differ, or that only one of the two has, and lie in no allowed (start, size)."""
    n = min(len(old), len(new))
    changed = np.ones(max(len(old), len(new)), bool)
    changed[:n] = np.frombuffer(old, np.uint8, n) != np.frombuffer(new, np.uint8, n)
    for start, size in allowed:
        changed[start:start+size] = False
    return np.flatnonzero(changed).tolist()


def overlaps(ranges):
    """Declared writes that share a byte with the one before them; the same range twice counts."""
    out, end = [], 0
    for start, size in sorted(ranges):
        if start < end:
            out.append((start, size))
        end = max(end, start + size)
    return out


def report(label, old, new, allowed):
    bad = [f'{label}: declared writes overlap at {start:#x}' for start, _ in overlaps(allowed)]
    at = stray(old, new, allowed)
    if at:
        bad.append(f'{label}: {len(at)} stray bytes, first at offsets {[hex(x) for x in at[:8]]}')
    return bad


def log_problems(label, old, new, records, zero_from):
    """The build's write log against the finished file (or member): every write still holds its bytes, started from the
    bytes of the Japanese disc and overlaps no other; anything else that differs is zero padding from `zero_from` on."""
    bad = [f'{label}: two writes at {start:#x}' for start, _ in overlaps([(at, len(b)) for at, _, b in records])]
    for at, before, after in records:
        had = old[at:at+len(before)]        # past the original's end the build writes over its own zero padding
        if before[:len(had)] != had or any(before[len(had):]):
            bad.append(f'{label}: the write at {at:#x} did not start from the original bytes')
        if new[at:at+len(after)] != after:
            bad.append(f'{label}: the write at {at:#x} is not in the finished file')
    stray_at = stray(old, new, [(at, len(after)) for at, _, after in records])
    unlogged = [x for x in stray_at if x < zero_from or x < len(new) and new[x]]
    if unlogged:
        bad.append(f'{label}: {len(unlogged)} bytes changed by no logged write, first at {unlogged[0]:#x}')
    return bad


def written(japanese, built, log):
    """log_problems over every file and UNION member that differs or has logged writes."""
    bad, log = [], dict(log)
    for name in sorted(files(japanese) & files(built)):
        a, b = japanese/name, built/name
        if name.startswith('union/'):
            with a.open('rb') as x, b.open('rb') as y:
                for (member, before), (_, after) in zip(read_uni(x), read_uni(y), strict=True):
                    records = log.pop(f'{name}#{member}', [])
                    if records or before != after:
                        tail = 1600 if before.startswith(b'TLL000') else len(before)
                        bad += log_problems(f'{name} member {member}', before, after, records, tail)
        else:
            before, after = a.read_bytes(), b.read_bytes()
            records = log.pop(name, [])
            if records or before != after:
                bad += log_problems(name, before, after, records, len(before))
    return bad + [f'{target}: written, but not on the disc' for target in sorted(log)]


def elf_allowed(rows):
    out = [(addr if addr < FILE_OFFSETS else addr - BASE, size) for addr, size in SITES]
    out += [(english.vwf.LUT - BASE + code, 1) for code in insert.CELLS]
    for row in rows:
        if row['en']:
            for ref in row['ptr']:
                out += [(p - BASE, 4 if len(ref) == 1 else 2) for p in ref]
    return out


def elf_problems(old, new, rows):
    """The executable grows by its second segment only: padding to 16 bytes, then what the program header declares."""
    pos, size = unpack_from('<I', new, english.PHDR+4)[0], unpack_from('<I', new, english.PHDR+16)[0]
    bad = []
    if pos != -(-len(old) // 16)*16 or not 0 < size <= english.LIMIT or len(new) != pos + size:
        bad.append(f'executable: {len(new):#x} bytes, the second segment declares {size:#x} at {pos:#x}')
    if any(new[len(old):pos]):
        bad.append('executable: data in the padding before the second segment')
    return bad + report('executable', old, new, elf_allowed(rows) + [(len(old), max(pos + size - len(old), 0))])


def font_allowed(lut):
    cells = {lut[code] for code in vwf.CHARS} | set(insert.CELLS.values()) | {vwf.SOLID}
    out = [(FONT_PALETTE, 64)]
    for cell in cells:
        out += [(32 + (cell//16*28 + y)*FONT_ROW + cell % 16*8, 8) for y in range(28)]
    return out


def font_problems(old, new, lut):
    bad = [] if len(old) == len(new) else ['HalfFont: size changed']
    return bad + report('HalfFont', old, new, font_allowed(lut))


def script_allowed(data, rows, raws):
    """(ranges, length of the member) for a script whose longer lines are appended as new blocks."""
    head = rows[0]['base']
    parts = list(subfiles(data))
    end = head + parts[-1][1]
    out = []
    grown = end
    for row in rows:
        if row['id'] not in raws:
            continue
        out += [(head + row['offset'], row['max'] + 1), (head + row['ptr'], 4)]
        if len(raws[row['id']]) >= row['max'] + 1:
            grown += 16 + ((len(raws[row['id']]) + 4) & ~3)
    if data[:4] == b'CLC2':
        out.append((16, 4))
    else:
        out += [(u32(data, 0x68) + (len(parts) - 1)*0x230 + 0x208, 4), (0x64, 4)]
    return out + [(end, grown - end)], max(len(data), padded(grown))


def database_allowed(data, rows, raws):
    """(ranges, length of the member). The tooltip table is rebuilt: pointers, then the strings back to back."""
    if data.startswith(b'TLL000'):
        end = 1600 + sum(len(raws[row['id']]) + 1 for row in rows)
        return [(row['ptr'], 4) for row in rows] + [(1600, end - 1600)], padded(end)
    return [(row['offset'], row['max'] + 1) for row in rows if row['id'] in raws], len(data)


def textures_allowed(data, redrawn):
    return [(offset, size) for offset, size, _ in art2.textures(data)
            if art2.digest(data[offset:offset+size]) in redrawn]


def member_problems(label, before, after, rows, raws, redrawn, sd):
    """One archive member: what may change and how long it may get."""
    allowed, length = textures_allowed(before, redrawn), len(before)
    if rows:
        ranges, length = (database_allowed if sd else script_allowed)(before, rows, raws)
        allowed += ranges
    bad = []
    if len(after) != length:
        bad.append(f'{label}: {len(after)} bytes, the declared writes make {length}')
    elif length > len(before):
        end = max(start + size for start, size in ranges)       # of the declared blocks; zero padding follows
        last = max(end, len(before))
        allowed.append((last, length - last))
        if any(after[end:]):
            bad.append(f'{label}: data after the last declared block')
    elif sd and before.startswith(b'TLL000'):
        allowed.append((1600, len(before) - 1600))
    return bad + report(label, before, after, allowed)


def edits():
    """({bank: [(row, raw)]}, {row id: raw}) as the build inserts them."""
    banks = english.banks(english.Pool())
    return banks, {row['id']: raw for bank in banks.values() for row, raw in bank}


def boundary(old, new):
    """Problems with what differs between the Japanese disc and the freshly edited one."""
    banks, raws = edits()
    members = {}
    for bank, entries in banks.items():
        name, _, number = bank.partition('_')
        if entries and number:     # not the executable
            rows = [row for row, _ in entries]
            for member in rows[0].get('members') or [int(number)]:
                members.setdefault(name, {})[member] = rows
    keys = {key for group in gfx.groups() for key in gfx.by_key(group)}
    index = [line.split('\t') for line in art2.INDEX.read_text(encoding='utf8').splitlines()]
    redrawn = {row[1] for row in index if row[0] in keys}
    names = [files(root) for root in (old, new)]
    bad = [f'only on one disc: {name}' for name in sorted(names[0] ^ names[1])]
    lut = (new/'slpm_551.93').read_bytes()[vwf.LUT - BASE:vwf.LUT - BASE + 256]
    for name in sorted(names[0] & names[1]):
        a, b = old/name, new/name
        if a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes():
            continue
        if a.name.lower() == 'slpm_551.93':
            bad += elf_problems(a.read_bytes(), b.read_bytes(), [row for row, _ in banks['elf']])
        elif a.parent.name.lower() == 'union':
            prefix = SCRIPT_ARCHIVES.get(a.name.lower())
            with a.open('rb') as x, b.open('rb') as y:
                for (member, before), (other, after) in zip(read_uni(x), read_uni(y), strict=True):
                    require(member == other, f'{name}: member order')
                    if before == after:
                        continue
                    if a.name.lower() == '01_minku.uni' and member == 0:
                        bad += font_problems(before, after, lut)
                    else:
                        bad += member_problems(f'{name} member {member}', before, after,
                                               members.get(prefix, {}).get(member), raws, redrawn, prefix == 'sd')
        else:
            bad.append(f'{name}: changed')
    return bad


def differences(expected, built):
    """Files of the build that are not the fresh edit, byte for byte."""
    names = [files(root) for root in (expected, built)]
    bad = [f'only on one disc: {name}' for name in sorted(names[0] ^ names[1])]
    for name in sorted(names[0] & names[1]):
        a, b = (expected/name).read_bytes(), (built/name).read_bytes()
        if a != b:
            at = stray(a, b, [])
            bad.append(f'{name}: {len(at)} bytes are not what the build writes, first at {at[0]:#x}')
    return bad


def main():
    build = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'build/nuga_cel_en.iso'
    with TemporaryDirectory(dir=ROOT/'build') as tmp:
        folders = []
        for label, image in (('jp', ORIGINAL), ('en', build), ('expected', ORIGINAL)):
            (Path(tmp)/label).mkdir()
            folders.append(unpack(image, Path(tmp)/label))
        japanese, built, expected = folders
        english.apply(expected)
        bad = written(japanese, built, writes.LOG)
        bad += differences(expected, built)
        bad += boundary(japanese, expected)
        problems, lines, _ = ref_check.check(japanese, built)
        bad += problems
    print('\n'.join(lines))
    print('\n'.join(bad[:40]) or 'the build is exactly the declared writes')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

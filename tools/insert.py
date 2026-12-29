"""Insertion for the verified SLPM-55193 disc tree."""
import subprocess
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory

import writes
from stcm import require, subfiles, u32
from uni import read_uni, write_uni

VERTICAL_CALLS = (0x1F92D4, 0x2108B4, 0x212258, 0x24D198, 0x258C28, 0x25A340, 0x25B430, 0x25BD04)

# Each row is five bits. Double pixels, using the original outline palette.
# Literal '#' uses B1 (unused kana), since 23 starts a command.
PUNCT = {
    0xB1: (10, 10, 31, 10, 31, 10, 10),
    ord('$'): (4, 15, 20, 14, 5, 30, 4),
    ord(';'): (0, 12, 12, 0, 12, 4, 8),
    ord('@'): (14, 17, 23, 21, 23, 16, 14),
    ord('['): (14, 8, 8, 8, 8, 8, 14),
    ord('\\'): (16, 16, 8, 4, 2, 1, 1),
    ord(']'): (14, 2, 2, 2, 2, 2, 14),
    ord('^'): (4, 10, 17, 0, 0, 0, 0),
    0x60: (8, 4, 0, 0, 0, 0, 0),
    ord('{'): (6, 8, 8, 16, 8, 8, 6),
    ord('|'): (4, 4, 4, 4, 4, 4, 4),
    ord('}'): (12, 2, 2, 1, 2, 2, 12),
    ord('~'): (0, 0, 9, 21, 18, 0, 0),
}
CELLS = dict(zip(PUNCT, range(0x3E, 0x78)))


def half_font(data):
    require(data[:4] == b'ART2' and u32(data, 4) == 4 and u32(data, 8) == 256, "HalfFont")
    out = bytearray(data)
    for code, cell in CELLS.items():
        ink = {(3 + x*2 + dx, 6 + y*2 + dy)
               for y, bits in enumerate(PUNCT[code]) for x in range(5) if bits & (16 >> x)
               for dx in range(2) for dy in range(2)}
        edge = {(x + dx, y + dy) for x, y in ink
                for dx in range(-2, 3) for dy in range(-2, 3) if dx*dx + dy*dy <= 5}
        for y in range(28):
            start = 32 + (cell // 16 * 28 + y) * 128 + (cell % 16) * 8
            line = [3 if (x, y) in ink else int((x, y) in edge) for x in range(16)]
            out[start:start+8] = bytes(a + 16*b for a, b in zip(line[::2], line[1::2]))
    return out


def executable(data, edits):
    """Use the empty second PT_LOAD. Keep the ELF section table intact."""
    out = bytearray(data)
    base = 0x100000 - 0x80
    ph = 0x54
    start = 0x1985000
    require(u32(out, ph+8) == start and u32(out, ph+16) == 0, "unexpected PH[1]")
    require(u32(out, 0x250) == 0x3C040198 and u32(out, 0x258) == 0x24845000, "InitHeap")
    for code, cell in CELLS.items():
        writes.put(out, 0x29FB20 - base + code, bytes((cell,)))
    out.extend(bytes(-len(out) % 16))
    pos = len(out)
    # libc sbrk has its own initial break, independent of the InitHeap syscall.
    require(u32(out, 0x273294-base) == start, "libc sbrk")
    writes.pack('<I', out, 0x273294-base, start+0x10000)
    tools = Path(__file__).resolve().parent
    with TemporaryDirectory() as tmp:
        subprocess.run([tools/'armips/armips.exe', tools/'vertical.asm'], cwd=tmp, check=True)
        writes.append(out, (Path(tmp)/'vertical.bin').read_bytes())
    for site in VERTICAL_CALLS:
        require(u32(out, site-base) == 0x0C074268, 'vertical text call')
        writes.pack('<I', out, site-base, 0x0C000000 | (start >> 2))
    for addr in (0x3920D0, 0x392AC0):
        p = addr - base
        fmt = b'#Speed[0]#Color[7]#Scale[0.62]#LineH[15]%s'
        require(out[p:p+len(fmt)] == fmt, 'vertical name format')
        writes.put(out, p, b'#Speed[0]#Color[7]#Scale[0.58]#LineH[12]%s')
    # Exercise signed low halves of relocated pointers on every build.
    out.extend(bytes(0x3000 - (len(out)-pos)))
    for row, raw in edits:
        target = start + len(out) - pos
        require(row["ptr"], row["id"])
        for ref in row["ptr"]:
            if len(ref) == 1:
                p = ref[0] - base
                require(u32(out, p) == row["offset"], row["id"])
                writes.pack("<I", out, p, target)
            else:
                hi, lo = (p - base for p in ref)
                bias = 0 if u32(out, lo) >> 26 == 13 else 0x8000
                writes.pack('<H', out, hi, (target + bias) >> 16)
                writes.pack('<H', out, lo, target & 65535)
                high = (u32(out, hi) & 65535) << 16
                low = ((u32(out, lo) + bias) & 65535) - bias
                require(high + low == target, row["id"])
        writes.append(out, raw + bytes(16 - len(raw) % 16))
    size = len(out) - pos
    require(0 < size <= 0x10000, "second segment size")
    writes.pack('<I', out, ph+4, pos)
    writes.pack('<II', out, ph+16, size, size)
    writes.pack('<H', out, 0x250, (start + 0x10000) >> 16)
    return out


def script(data, edits):
    # Larger blocks go after the export array. No jumps or inline numbers move.
    head = edits[0][0]["base"]
    parts = list(subfiles(data))
    require(parts[-1][0] == head, "script must be last")
    end = head + parts[-1][1]
    require(not any(data[end:]), "trailing data")
    out = bytearray(data[:end])
    for row, raw in edits:
        ptr = head + row["ptr"]
        size = row["max"] + 1
        p = head + row["offset"]
        require(u32(out, ptr) == p - head - 16, row["id"])
        if len(raw) >= size:
            writes.put(out, p, bytes(size))
            size = (len(raw) + 4) & ~3
            writes.pack('<I', out, ptr, len(out) - head)
            writes.append(out, pack('<4I', 0, size // 4, 1, size) + raw.ljust(size, b'\0'))
        else:
            writes.put(out, p, raw.ljust(size, b'\0'))
        q = head + u32(out, ptr) + 16
        require(out[q:q+len(raw)+1] == raw+b'\0', row["id"])
    if data[:4] == b'CLC2':
        writes.pack('<I', out, 16, len(out) - head)
    else:
        table = u32(data, 0x68)
        writes.pack('<I', out, table + (len(parts)-1)*0x230 + 0x208, len(out) - head)
        writes.pack('<I', out, 0x64, ((len(out)+63) & ~63) - table)
    return out


def database(data, edits):
    if data.startswith(b'TLL000'):
        out = bytearray(data[:1600])
        require(len(edits) == 379, "all tooltip slots required")
        for row, raw in edits:
            writes.pack('<I', out, row['ptr'], len(out))
            writes.append(out, raw + b'\0')
    else:
        out = bytearray(data)
        for row, raw in edits:
            size = row['max'] + 1
            require(len(raw) < size, f"{row['id']} exceeds {size-1} bytes")
            writes.put(out, row['offset'], raw.ljust(size, b'\0'))
    return out


def insert(tree, banks, font=True):
    """`font`: draw the missing punctuation into HalfFont; the English build redraws the whole font afterwards."""
    elf = tree / 'slpm_551.93'
    with writes.to('slpm_551.93'):
        elf.write_bytes(executable(elf.read_bytes(), banks['elf']))
    for name, prefix in [('minku', '01'), ('sd', '02'), ('event', '05')]:
        path = tree / 'union' / f'{prefix}_{name}.uni'
        pending = {}
        for bank, edits in banks.items():
            if bank.startswith(name + '_') and edits:
                for member in edits[0][0].get('members', [int(bank.split('_')[1])]):
                    require(member not in pending, bank)
                    pending[member] = edits

        def changed(source):
            for member, data in read_uni(source):
                if name == 'minku' and member == 0:
                    data = half_font(data) if font else data
                elif member in pending:
                    func = database if name == 'sd' else script
                    with writes.to(f'union/{prefix}_{name}.uni#{member}'):
                        data = func(data, pending.pop(member))
                yield member, data

        tmp = path.with_suffix('.new')
        with path.open('rb') as source, tmp.open('xb') as dest:
            write_uni(dest, changed(source))
        require(not pending, str(pending.keys()))
        tmp.replace(path)

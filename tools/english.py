"""English text to disc edits: encoding, long strings for short records, the two renderer hooks and the font."""
import json
import re
import subprocess
from pathlib import Path
from struct import pack, pack_into, unpack_from
from tempfile import TemporaryDirectory

import gfx
import movies
import vwf
from adapter import wrap
from extract import JP, GameTable
from insert import insert
from marker import protected
from stcm import require

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x100000 - 0x80          # ELF address minus file offset, first segment
PHDR = 0x54
SEGMENT, CODE, CODE_END = 0x1985000, 0x1986000, 0x1988000
LIMIT = 0x10000                 # insert.py moves the heap this far
ADVANCE, COPY, PLAYER_END = 0x2045D8, 0x204098, 0x18B8DC
COMMAND = re.compile(rb'(#[A-Za-z]+\[[^]]*\]|#n|%[-.0-9]*[dsf])')
# Typed into the name entry and stored in the save: no escapes.
LITERAL = {'OriginHeroRandomName_given', 'OriginHeroRandomName_surname', 'OriginChara_name', 'OriginRandName_name'}
codec = GameTable.load(JP)


class Pool:
    """Long strings, named by the byte 01 and two characters from '0' (6 bits each)."""

    def __init__(self):
        self.strings = {}

    def escape(self, raw):
        n = self.strings.setdefault(raw, len(self.strings))
        require(n < 4096, 'too many long strings')
        return bytes((1, 0x30 + (n >> 6), 0x30 + (n & 63)))

    def fit(self, raw, size):
        """Swap the longest runs between commands for escapes until it fits."""
        parts = COMMAND.split(raw)
        while sum(map(len, parts)) > size:
            i = max(range(0, len(parts), 2), key=lambda k: len(parts[k]))
            if len(parts[i]) <= 3:
                return None
            parts[i] = self.escape(parts[i])
        return b''.join(parts)


def encode(row):
    raw = codec.encode(wrap(row, row['en']))
    require(b'\0' not in raw and not re.search(rb'[\x01-\x1f]', raw), f"{row['id']}: control byte")
    return raw


def banks(pool):
    edits = {}
    for path in sorted((ROOT/'script').glob('*.json')):
        rows = []
        for row in json.loads(path.read_text(encoding='utf8')):
            if not row['en'] or protected(row):
                if path.stem == 'sd_18':    # the tooltip table is rebuilt whole
                    rows.append((row, codec.encode(row['jp'])))
                continue
            raw = encode(row)
            if 'field' in row and len(raw) > row['max']:
                require(row['box'] not in LITERAL, f"{row['id']}: {len(raw)} bytes, room for {row['max']}")
                short = pool.fit(raw, row['max'])
                require(short is not None, f"{row['id']}: does not fit {row['max']} bytes")
                raw = short
            rows.append((row, raw))
        edits[path.stem] = rows
    return edits


def patch_elf(data, pool):
    out = bytearray(data)
    pos, start = unpack_from('<II', out, PHDR+4)
    require(start == SEGMENT and pos + unpack_from('<I', out, PHDR+16)[0] == len(out), 'PH[1]')
    with TemporaryDirectory() as tmp:
        tools = ROOT/'tools'
        subprocess.run([tools/'armips/armips.exe', tools/'english.asm', '-sym', 'english.sym'], cwd=tmp, check=True)
        code = bytearray((Path(tmp)/'english.bin').read_bytes())
        symbols = {}
        for line in (Path(tmp)/'english.sym').read_text(encoding='utf8').splitlines():
            addr, _, name = line.strip('\x1a').partition(' ')
            if name:
                symbols[name.strip().lower()] = int(addr, 16)
    at = symbols['advances'] - CODE
    code[at:at+1024] = pack('<256f', *vwf.advances())
    out.extend(bytes(-len(out) % 4))
    blob, pointers = movies.build().pack(start + len(out) - pos, out[vwf.LUT-BASE:vwf.LUT-BASE+256])
    out += blob
    at = symbols['movies'] - CODE
    code[at:at+24] = pack('<6I', *pointers)
    require(symbols['strings'] == CODE + len(code), 'string table must end the code')
    for raw in pool.strings:
        code += pack('<I', start + len(out) - pos)
        out += raw + b'\0'
    out.extend(bytes(-len(out) % 16))
    require(CODE + len(code) <= CODE_END, 'too many long strings for the gap')
    gap = pos + CODE - start
    require(not any(out[gap:gap+len(code)]), 'gap in PH[1] is in use')
    out[gap:gap+len(code)] = code
    size = len(out) - pos
    require(size <= LIMIT, f'PH[1] is {size:#x} bytes')
    pack_into('<II', out, PHDR+16, size, size)

    require(unpack_from('<II', out, ADVANCE-BASE) == (0x3C064160, 0x44860800), 'advance site')
    pack_into('<II', out, ADVANCE-BASE, 0x0C000000 | symbols['advance'] >> 2, 0)
    require(unpack_from('<II', out, COPY-BASE) == (0x8F828BA8, 0x90420000), 'copy site')
    # jal copy; nop; b 2040F4; nop
    pack_into('<4I', out, COPY-BASE, 0x0C000000 | symbols['copy'] >> 2, 0,
              0x10000000 | (0x2040F4 - COPY - 12) >> 2, 0)
    require(unpack_from('<II', out, PLAYER_END-BASE) == (0x03E00008, 0), 'movie player site')
    pack_into('<I', out, PLAYER_END-BASE, 0x08000000 | symbols['movie'] >> 2)
    print(f"PH[1]: {size:,} of {LIMIT:,} bytes, {len(pool.strings)} long strings", flush=True)
    return out


def apply(tree):
    pool = Pool()
    insert(tree, banks(pool))
    elf = tree/'slpm_551.93'
    data = patch_elf(elf.read_bytes(), pool)
    elf.write_bytes(data)
    vwf.patch_archive(tree/'union/01_minku.uni', data[vwf.LUT-BASE:vwf.LUT-BASE+256])
    gfx.apply(tree/'union')

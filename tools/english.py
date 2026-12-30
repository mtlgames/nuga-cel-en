"""English text to disc edits: encoding, long strings for short records, the two renderer hooks and the font."""
import json
import re
import subprocess
from pathlib import Path
from struct import pack, unpack_from
from tempfile import TemporaryDirectory

import gfx
import keypad
import movies
import vwf
import writes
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
NAME_PLATE = 0x1C9A94           # jal strlen; nop; li v1,2; four shifts and adds that make v0 = length/2*12
# Hero's name, surname first in the save record and in the original arguments: (address, original bytes, new bytes).
NAME_ORDER = [
    (0x21D1DC, pack('<2I', 0x27A60010, 0x27A70020), pack('<2I', 0x27A60020, 0x27A70010)),   # confirmation, sp+10 / 20
    (0x131C1C, pack('<2I', 0x72003628, 0x26070008), pack('<2I', 0x26060008, 0x72003E28)),   # save slot, s0 / s0+8
    (0x230EBC, pack('<2I', 0x72203628, 0x72603E28), pack('<2I', 0x72603628, 0x72203E28)),   # ruler of a ward, s1 / s3
    # The ruler's format has only ASCII and so no row in script/. Its slot is 48 bytes long.
    (0x3916F0, b'#Speed[0]#Scale[0.9]#Style[1]%s%s\0\0', b'#Speed[0]#Scale[0.9]#Style[1]%s %s\0'),
]
# Name of a skill and of an item on the plate at the top of a battle: "#Pos[10,0]" makes up for the width the engine
# takes a full-width letter to have. Proportional letters are in the middle with 4. "Defend" on it has a row in script/.
PLATE = '#Pos[10,0]', '#Pos[04,0]'
PLATES = [(addr, *(f'#Scale[0.8]#Style[3]{p}'.encode() for p in PLATE)) for addr in (0x391AE0, 0x391B80)]
PLATE_ROW = 'elf_391C00'
# "Yes" and "No" under "Head out in this formation?": the bar behind the chosen one starts at the x of its text - 12 -
# half its width (addiu t0,a3,-12), right for full-width letters. Proportional ones are 7 pixels further right.
FORMATION = [(0x20E78C, pack('<I', 0x24E8FFF4), pack('<I', 0x24E8FFFB))]
# Label "Experience" on the cards after a battle: the sprite record (texture, id, u, v, w, h, x, y, layer, drawn w, h)
# cuts 62 pixels out of general_font01, made for the shorter 経験値. The texture has 70 there and the card has room.
EXPERIENCE = 0x37E34C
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


# Layout codes the Japanese doesn't have, for places made for its shorter or longer words: (after this text, add this).
LAYOUT = {
    # titles of the battle windows, centred: #X is counted from the window's left edge, also after a #Pos
    'elf_392D50': [('', '#X[21]')],                 # Fight
    'elf_392E30': [('', '#X[19]')],                 # Skills
    'elf_392FF0': [('', '#X[-17]')],                # Change Clothes
    'elf_3930A0': [('#Color[7]', '#X[20]')],        # Items
    'elf_3932D0': [('#Color[7]', '#X[7]')],         # Run Away
    'elf_38FBB0': [('#Scale[0.8]', '#X[78]')],      # Item, and its three pages
    'elf_38FB58': [('', '#X[62]')],
    'elf_38FB60': [('', '#X[72]')],
    'elf_38FB68': [('', '#X[83]')],
    'elf_392F88': [('', '#X[19]')],                 # orders of the wardrobe: Full List, By Durability, ..
    'elf_392F90': [('', '#X[8]')],
    'elf_392FA0': [('', '#X[-3]')],
    'elf_392FB0': [('', '#X[19]')],
    'elf_392FC0': [('', '#X[15]')],
    'elf_392FD0': [('', '#X[20]')],
    'elf_392FD8': [('', '#X[7]')],
    'elf_392FE8': [('', '#X[20]')],
    'elf_38FC80': [('#Scale[0.75]', '#X[77]'),      # and the fatigue in its 59 px cell
                   ('%s#Pos[%d,%d]', '#Width[0.8]'), ('Fatigue %s', '#Width[1.0]')],
}


def encode(row):
    text = wrap(row, row['en'])
    for before, code in LAYOUT.get(row['id'], ()):
        require(before in text, f"{row['id']}: {before!r} is gone, look at LAYOUT")
        at = text.index(before) + len(before)
        text = text[:at] + code + text[at:]
    if row['id'] == PLATE_ROW:
        require(PLATE[0] in text, 'position of "Defend"')
        text = text.replace(*PLATE)
    raw = codec.encode(text)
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


def replace_sites(elf, sites):
    """NAME_ORDER swaps the two name arguments of each sprintf that shows the hero's whole name; the record keeps its
    order. PLATES moves the names on the battle's plate, FORMATION the bar behind the answers of a prompt."""
    for addr, old, new in sites:
        size = len(old)
        require(elf[addr-BASE:addr-BASE+size] == old and len(new) == size, f'site {addr:#x}')
        writes.put(elf, addr-BASE, new)


def assemble():
    """(code block of english.asm, {label: address})."""
    with TemporaryDirectory() as tmp:
        tools = ROOT/'tools'
        subprocess.run([tools/'armips/armips.exe', tools/'english.asm', '-sym', 'english.sym'], cwd=tmp, check=True)
        code = bytearray((Path(tmp)/'english.bin').read_bytes())
        symbols = {}
        for line in (Path(tmp)/'english.sym').read_text(encoding='utf8').splitlines():
            addr, _, name = line.strip('\x1a').partition(' ')
            if name:
                symbols[name.strip().lower()] = int(addr, 16)
    return code, symbols


def patch_elf(data, pool):
    out = bytearray(data)
    pos, start = unpack_from('<II', out, PHDR+4)
    require(start == SEGMENT and pos + unpack_from('<I', out, PHDR+16)[0] == len(out), 'PH[1]')
    code, symbols = assemble()
    at = symbols['advances'] - CODE
    code[at:at+1024] = pack('<256f', *vwf.advances())
    out.extend(bytes(-len(out) % 4))
    blob, pointers = movies.build().pack(start + len(out) - pos, out[vwf.LUT-BASE:vwf.LUT-BASE+256])
    writes.append(out, blob)
    at = symbols['movies'] - CODE
    code[at:at+24] = pack('<6I', *pointers)
    blob, grids, table, targets = keypad.build(start + len(out) - pos)
    writes.append(out, blob)
    at = symbols['key_labels'] - CODE
    require(symbols['key_targets'] == symbols['key_labels'] + len(table), 'KEY_COUNT in english.asm')
    code[at:at+len(table)+len(targets)] = table + targets
    require(symbols['strings'] == CODE + len(code), 'string table must end the code')
    for raw in pool.strings:
        code += pack('<I', start + len(out) - pos)
        writes.append(out, raw + b'\0')
    out.extend(bytes(-len(out) % 16))
    require(CODE + len(code) <= CODE_END, 'too many long strings for the gap')
    gap = pos + CODE - start
    require(not any(out[gap:gap+len(code)]), 'gap in PH[1] is in use')
    writes.put(out, gap, code)
    size = len(out) - pos
    require(size <= LIMIT, f'PH[1] is {size:#x} bytes')
    writes.revise(out, PHDR+16, pack('<II', size, size))

    require(unpack_from('<II', out, ADVANCE-BASE) == (0x3C064160, 0x44860800), 'advance site')
    writes.pack('<II', out, ADVANCE-BASE, 0x0C000000 | symbols['advance'] >> 2, 0)
    require(unpack_from('<II', out, COPY-BASE) == (0x8F828BA8, 0x90420000), 'copy site')
    # jal copy; nop; b 2040F4; nop
    writes.pack('<4I', out, COPY-BASE, 0x0C000000 | symbols['copy'] >> 2, 0,
                0x10000000 | (0x2040F4 - COPY - 12) >> 2, 0)
    require(unpack_from('<II', out, PLAYER_END-BASE) == (0x03E00008, 0), 'movie player site')
    writes.pack('<I', out, PLAYER_END-BASE, 0x08000000 | symbols['movie'] >> 2)
    require(unpack_from('<7I', out, NAME_PLATE-BASE) ==
            (0x0C048A5C, 0, 0x24030002, 0x00021042, 0x00022040, 0x00822821, 0x00051080), 'name plate site')
    writes.pack('<7I', out, NAME_PLATE-BASE, 0x0C000000 | symbols['plate'] >> 2, 0, 0x24030002, 0, 0, 0, 0)
    keypad.patch(out, BASE, grids, symbols)
    replace_sites(out, NAME_ORDER + PLATES + FORMATION)
    at = EXPERIENCE - BASE
    require(unpack_from('<10I', out, at+4) == (9999, 68, 56, 62, 28, 175, 316, 490, 62, 28), 'experience label')
    writes.pack('<I', out, at+16, 70)
    writes.pack('<I', out, at+36, 70)
    print(f"PH[1]: {size:,} of {LIMIT:,} bytes, {len(pool.strings)} long strings", flush=True)
    return out


def apply(tree):
    writes.LOG.clear()
    pool = Pool()
    insert(tree, banks(pool), font=False)
    elf = tree/'slpm_551.93'
    with writes.to('slpm_551.93'):
        data = patch_elf(elf.read_bytes(), pool)
    elf.write_bytes(data)
    vwf.patch_archive(tree/'union/01_minku.uni', data[vwf.LUT-BASE:vwf.LUT-BASE+256])
    gfx.apply(tree/'union')

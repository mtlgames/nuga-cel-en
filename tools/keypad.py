"""Name entry: English page selectors, kept apart from the characters that can be typed.

    python -X utf8 tools/keypad.py        # check; exit code 1 on a problem

The original mixes both in one grid of two-byte cells (script/keyboard.json). Here every typed character keeps its
code and its order, and the selectors (script/keyboard.tsv) become cells of byte 01 and '0' + label number.
`key_label` in tools/english.asm draws those from a table and `key_pick` opens their page. The game opens on the
letters, stays there while typing, and Cross goes back to them from the digits and the kana.
"""
import json
import re
import sys
from pathlib import Path
from struct import pack, unpack_from

import vwf
import writes
from stcm import require

ROOT = Path(__file__).resolve().parents[1]
KANA, LETTERS, DIGITS = 0, 2, 3
# page: (row in keyboard.json, sites of the lui + addiu pairs that load the grid)
GRIDS = {
    KANA: ('keyboard_37D950', [0x224598]),
    LETTERS: ('keyboard_37D9C0', [0x224718, 0x224D0C, 0x224D30]),
    DIGITS: ('keyboard_37DA40', [0x224728, 0x224D68, 0x224D8C]),
}
COLUMNS, CELLS = 10, 70         # the page scrolls beyond 70 cells
PITCH, GLYPH = 40, 24           # pixels between cells, width of a full-width character
SCALE = 0.85
GAP = '\u3000'                  # draws nothing, and key_pick ignores it
EXTRA = '！？－♪'               # fills the last row of letters with symbols a name may need
JAL, J, SPRINTF = 0x0C000000, 0x08000000, 0x122258


def labels():
    """[(key, page or None, Japanese, English)] in the order of the label numbers."""
    rows = [line.split('\t') for line in (ROOT/'script/keyboard.tsv').read_text(encoding='utf-8').splitlines()
            if line and not line.startswith('#')]
    require(rows[0] == ['key', 'page', 'jp', 'en'] and all(len(r) == 4 for r in rows), 'keyboard.tsv columns')
    return [(key, None if page == '-' else int(page), jp, en) for key, page, jp, en in rows[1:]]


def source():
    """{page: characters of the original grid}"""
    rows = {r['id']: r['jp'] for r in json.loads((ROOT/'script/keyboard.json').read_text(encoding='utf-8'))}
    return {page: rows[name] for page, (name, _) in GRIDS.items()}


def pages():
    """{page: cells}. A cell is a character, or the number of a label."""
    names = labels()
    number = {key: n for n, (key, *_) in enumerate(names)}
    selector = {jp: n for n, (_, _, jp, _) in enumerate(names)}
    grid = source()

    def with_row(cells, first, second):
        gaps = [GAP] * (-len(cells) % COLUMNS)
        return [*cells, *gaps, number[first], GAP, number[second]]

    return {KANA: [selector.get(c, c) for c in grid[KANA]],
            LETTERS: with_row(grid[LETTERS] + EXTRA, 'digits', 'kana'),
            DIGITS: with_row(grid[DIGITS], 'letters', 'kana')}


def width(en):
    return vwf.measure(en, SCALE)


def check():
    """Problems in words. Every selector needs an English label that fits, every original character must stay."""
    bad = []
    names = labels()
    for key, _, _, en in names:
        if not re.fullmatch('[ -~]+', en):
            bad.append(f'{key}: no English label')
        elif width(en) > PITCH:
            bad.append(f'{key}: {width(en)}px of {PITCH}px')
    selectors = {jp for _, _, jp, _ in names}
    cells = pages()
    for page, original in source().items():
        typed = [c for c in cells[page] if isinstance(c, str)]
        wanted = [c for c in original if page != KANA or c not in selectors]
        if typed[:len(wanted)] != wanted:
            bad.append(f'page {page}: characters differ from the original grid')
        if len(cells[page]) > CELLS:
            bad.append(f'page {page}: {len(cells[page])} cells, room for {CELLS}')
    if len(cells[KANA]) != len(source()[KANA]):
        bad.append('kana page: its cells must stay in step with the 50 records')
    return bad


def encode(cells):
    return b''.join(c.encode('cp932') if isinstance(c, str) else bytes((1, 0x30 + c)) for c in cells) + b'\0'


def build(base):
    """Data to load at address `base`: (bytes, {page: address of its grid}, label table, page of each label)."""
    out, table, targets, grids = bytearray(), bytearray(), bytearray(), {}
    for page, cells in pages().items():
        grids[page] = base + len(out)
        out += encode(cells)
    for _, page, _, en in labels():
        # centred on the character it stands in for
        table += pack('<Ihh', base + len(out), round((GLYPH - width(en))/2), round(13*(1 - SCALE)))
        out += f'#Scale[{SCALE}]{en}#Scale[1.0]'.encode('ascii') + b'\0'
        targets.append(page or 0)
    return bytes(out), grids, bytes(table), bytes(targets)


def patch(elf, base, grids, symbols):
    """Redirect the code that draws, picks and cancels. `base` is the EE address of file offset 0."""
    def word(addr, old, new):
        require(unpack_from('<I', elf, addr - base)[0] == old, f'name entry site {addr:#x}')
        writes.pack('<I', elf, addr - base, new)

    for page, (name, sites) in GRIDS.items():
        low = int(name.split('_')[1], 16) & 0xFFFF
        for addr in sites:
            load = unpack_from('<I', elf, addr + 4 - base)[0]
            require(load & 0xFC00FFFF == 0x24000000 | low, f'name entry grid {addr:#x}')
            word(addr, 0x3C020038, 0x3C020000 | (grids[page] + 0x8000) >> 16)
            word(addr + 4, load, load & 0xFFFF0000 | grids[page] & 0xFFFF)
    for addr in (0x2245E4, 0x224774):
        word(addr, JAL | SPRINTF >> 2, JAL | symbols['key_label'] >> 2)
    word(0x223ACC, 0x3C010198, J | symbols['key_pick'] >> 2)
    word(0x223AD0, 0x84223F80, 0)
    word(0x223B28, 0x1640000C, J | symbols['key_cancel'] >> 2)
    # First page: letters. $at still holds 01980000 from the store before.
    word(0x223520, 0xA4203F7C, 0x24030000 | LETTERS)            # li v1,2
    word(0x223524, 0x3C010198, 0xA4233F7C)                      # sh v1,3F7C(at)
    # The typed name keeps one byte per letter: these functions are replaced whole.
    for addr, first, name in ((0x2220C0, 0x27BDFFE0, 'name_put'), (0x222530, 0x27BDFFA0, 'name_load'),
                              (0x2223C0, 0x27BDFFC0, 'name_get'), (0x2224C0, 0x27BDFFF0, 'name_clear'),
                              (0x223260, 0x3C010198, 'name_next'), (0x222F00, 0x27BDFED0, 'name_draw')):
        second = unpack_from('<I', elf, addr + 4 - base)[0]
        word(addr, first, J | symbols[name] >> 2)
        word(addr + 4, second, 0)
    # L1: jal name_back in place of the one-place step, and the cursor's position.
    word(0x222344, 0x3C010198, JAL | symbols['name_back'] >> 2)
    for addr in (0x222348, 0x22234C, 0x222350, 0x222354):
        word(addr, unpack_from('<I', elf, addr - base)[0], 0)
    word(0x222DC0, 0x3C010198, J | symbols['name_cursor'] >> 2)
    word(0x222DC4, 0x8C223F44, 0)


if __name__ == '__main__':
    problems = check()
    print('\n'.join(problems) or f'{len(labels())} selectors in English, every typed character kept')
    sys.exit(1 if problems else 0)

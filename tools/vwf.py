"""Proportional English font: glyphs drawn into HalfFont's 16x28 cells, and the renderer's per-letter advance.

    python -X utf8 tools/vwf.py [OUT.png]    preview sheet and sample lines

The text renderer (docs/re/font.md) adds a fixed 14 * scale * width factor after every one-byte letter. The hook in
tools/english.asm looks the 14 up in `advances()` instead. The glyph sits at the left of its cell.

The game draws HalfFont with its own palette per #Color, never the texture's. Only four indices show:
0 clear, 1 grey halo at half alpha, 2 text colour at 3/4, 3 text colour.
"""
import sys
from functools import lru_cache
from pathlib import Path
from struct import unpack_from

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import writes
from uni import read_uni, write_uni

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT/'fonts/Fredoka.ttf'
WDTH, WGHT = 75, 600
SIZE = 23          # pixels per em; caps come out 16 px high, like the Japanese font
XSCALE = 0.90      # the font's own narrowest width still gives only 32 letters in a speech bubble
BASELINE = 21      # row of the baseline in the 28-row cell
LEFT = 1           # columns kept for the halo
MAX_INK = 14       # widest ink that leaves the halo inside the cell
SUPER = 8
DIGIT = 11         # one width for all digits: numbers stay in columns
SPACE = 6
GAP = 1.2          # room between letters
HASH = 0xB1        # draws a literal '#', which is a command introducer in the text
# byte -> character drawn. The other kana cells stay unused.
CHARS = {**{c: chr(c) for c in range(0x21, 0x7F) if c != 0x23}, HASH: '#'}
SOLID = 0x77       # cell of an unused kana, filled for the rectangles of tools/movies.py
LUT = 0x29FB20    # ELF address of the 256-byte table byte -> cell, 0xFF = none


@lru_cache(None)
def face():
    font = ImageFont.truetype(str(FONT), SIZE*SUPER)
    font.set_variation_by_axes([WGHT, WDTH])    # the file's axis order
    return font


@lru_cache(None)
def glyph(char):
    """(ink mask at SUPER times 16x28, advance in cell pixels)."""
    font = face()
    x0, y0, x1, y1 = font.getbbox(char, anchor='ls')
    ink = Image.new('L', (x1-x0, y1-y0))
    ImageDraw.Draw(ink).text((-x0, -y0), char, font=font, fill=255, anchor='ls')
    ink = ink.resize((min(MAX_INK*SUPER, round(ink.width*XSCALE)), ink.height), Image.LANCZOS)
    width = ink.width/SUPER
    left = LEFT*SUPER
    advance = round(width + GAP)
    if char.isdigit():
        left += int(max(0, DIGIT - GAP - width)*SUPER/2)
        advance = DIGIT
    big = Image.new('L', (16*SUPER, 28*SUPER))
    big.paste(ink, (left, BASELINE*SUPER + y0))
    return big, advance


def advances():
    table = [14.0]*256
    table[0x20] = float(SPACE)
    for code, char in CHARS.items():
        table[code] = float(glyph(char)[1])
    return table


@lru_cache(None)
def cell_pixels(char):
    """28 rows of 16 palette indices."""
    ink = glyph(char)[0].resize((16, 28), Image.BOX)
    solid = ink.point(lambda v: 255 if v > 80 else 0)
    near = solid.filter(ImageFilter.MaxFilter(3))
    return [[3 if ink.getpixel((x, y)) > 165 else 2 if ink.getpixel((x, y)) > 80
             else 1 if near.getpixel((x, y)) else 0 for x in range(16)] for y in range(28)]


def patch_font(data, lut):
    """Redraw the ART2 texture of 01_MINKU:0. `lut` is the 256-byte byte-to-cell table in use."""
    if data[:4] != b'ART2' or unpack_from('<3I', data, 4) != (4, 256, 256):
        raise ValueError('HalfFont header')
    out = bytearray(data)
    for code, char in CHARS.items():
        cell = lut[code]
        if cell == 0xFF:
            raise ValueError(f'no cell for {char!r}')
        for y, row in enumerate(cell_pixels(char)):
            start = 32 + (cell//16*28 + y)*128 + cell % 16*8
            writes.put(out, start, bytes(a | b << 4 for a, b in zip(row[::2], row[1::2])))
    # tools/movies.py draws with the texture's own palette (after the pixels), without the halo.
    writes.put(out, 32 + 256*128, b''.join(bytes((255, 255, 255, a)) for a in (0, 0, 0x50, *[0x80]*13)))
    for y in range(28):
        start = 32 + (SOLID//16*28 + y)*128 + SOLID % 16*8
        writes.put(out, start, bytes([0x33]*8))
    return out


def _font_member(data, lut):
    with writes.to('union/01_minku.uni#0'):
        return patch_font(data, lut)


def patch_archive(path, lut):
    """HalfFont is member 0 of 01_minku.uni."""
    tmp = path.with_suffix('.new')
    with path.open('rb') as source, tmp.open('xb') as dest:
        write_uni(dest, ((m, _font_member(d, lut) if m == 0 else d) for m, d in read_uni(source)))
    tmp.replace(path)


_table = None


def measure(text, factor=1.0):
    """Drawn width of plain text at scale * width factor, rounded per letter as the engine does."""
    global _table
    if _table is None:
        _table = advances()
    total = 0
    for char in text:
        code = HASH if char == '#' else ord(char)
        total += int(_table[code]*factor + 0.5) if code < 256 else int(24*factor + 0.5)
    return total


def sample(lines, scale, back, color):
    img = Image.new('RGB', (640, int(34*len(lines)*scale)+8), back)
    shades = [(0, 0, 0, 0), (110, 110, 100, 128), (*color, 190), (*color, 255)]
    for n, line in enumerate(lines):
        x = 6
        for char in line:
            if char != ' ':
                tile = Image.new('RGBA', (16, 28))
                tile.putdata([shades[p] for row in cell_pixels(char) for p in row])
                tile = tile.resize((round(16*scale), round(28*scale)), Image.BILINEAR)
                img.paste(tile, (x, int(4+34*n*scale)), tile)
            x += measure(char, scale)
    return img


if __name__ == '__main__':
    text = ['The quick brown fox jumps over the lazy dog!', "Lady Master, it's Murasaki! WWW MMM mmm www",
            'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz', '0123456789 $%&@#*+-=/<>[]{}()',
            '''.,:;!?'"~^_`|\\ illicit fillip "What?!"''']
    parts = [sample(text, 1, (236, 226, 196), (24, 20, 8)), sample(text, 0.8, (236, 226, 196), (24, 20, 8)),
             sample(text[:2], 0.8, (40, 60, 90), (255, 255, 255))]
    sheet = Image.new('RGB', (480, sum(p.height for p in parts)))
    y = 0
    for part in parts:
        sheet.paste(part, (0, y))
        y += part.height
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'work/re/vwf.png'
    sheet.resize((sheet.width*2, sheet.height*2), Image.NEAREST).save(out)
    line = 'Ah, geez! Would you please stop talking about that already? Honestly, I only came because Master asked me.'
    print(out, f'{len(line)*269/measure(line, 0.8):.1f} letters per bubble line')

"""English over the movies, drawn at run time: script/movies.tsv -> the item lists read by tools/english.asm.

The movies themselves stay untouched: a patch with re-encoded video would carry most of the original.

    python -X utf8 tools/movies.py --check          rows, widths, plain ASCII
    python -X utf8 tools/movies.py --shots [0003 ..] play the build's movies and shoot each kind of row
                                                    (needs build/nuga_cel_en.iso; shots in work/qa/movies)

script/movies.tsv, frames at 29.97 per second counted from 0:
    bar      a b        first and last frame of the taller lower black bar that hides the burnt-in subtitles
    sub      a b        a subtitle in that bar; | breaks the line
    oval     a b        the speech bubble of the prologue, refilled
    burst    a b        the spiky bubble, refilled
    caption  a b [c]    outlined line at the bottom right (or centred at row c), for lettering that stays part of the picture
    roll     a b c d    staff roll line: top and bottom row on the roll (row on screen = row - frame * 14/9),
                        left and right end of the Japanese; | starts the second column
    end      a b        last card, fading in and out
"credits" rows belong to both staff rolls: 0004 (dark on white) and 0005 (white on black).
"""
import csv
import re
import subprocess
import sys
from pathlib import Path
from struct import pack

import vwf
from stcm import require

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT/'script/movies.tsv'
ITEM = 20
END = pack('<h', 0x7FFF) + bytes(ITEM-2)
SCROLL = 0x8000
FULL = 0x80                     # alpha 1.0; colours are halved the same way
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
CELL = (16, 28)
ROLL = (14, 24)                 # letter cell in the staff roll, which has 23 pixels per line
COLUMNS = (48, 89, 232)         # headings and parts, names, cast
CREDITS = {'0004': ((253, 253, 253), (20, 16, 24)), '0005': ((0, 0, 0), (235, 235, 235))}
BAR_TOP = 351


def rows():
    with TABLE.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def layout(text, cell):
    """(letters, width) of one line; letters are (character, rounded advance) pairs."""
    scale = cell[0]/CELL[0]
    advances = vwf.advances()
    at, out = 0.0, []
    for char in text:
        step = advances[ord(char)]*scale
        if char == ' ':
            require(out, f'line starts with a space: {text!r}')
            out[-1][1] += round(at+step) - round(at)
        else:
            out.append([char, round(at+step) - round(at)])
        at += step
    return tuple(map(tuple, out)), round(at)


class Lists:
    def __init__(self):
        self.items = {}
        self.texts = {}

    def add(self, movie, first, last, x, y, w, h, color, alpha=FULL, text=None, scroll=False):
        half = [(c+1)//2 for c in color]
        head = pack('<H5h4B', first | (SCROLL if scroll else 0), last, x, y, w, h, *half, alpha)
        self.items.setdefault(movie, []).append((head, text))

    def line(self, movie, first, last, x, y, text, cell, color, alpha=FULL, center=False, right=False, outline=None,
             scroll=False):
        data, width = layout(text, cell)
        x -= width//2 if center else width if right else 0
        require(0 <= x and x+width <= 640, f'{movie}: {width} pixels: {text!r}')
        self.texts.setdefault(data, len(self.texts))
        if outline is not None:
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                self.add(movie, first, last, x+dx, y+dy, *cell, outline, alpha, data, scroll)
        self.add(movie, first, last, x, y, *cell, color, alpha, data, scroll)
        return x, width

    def pack(self, base, lut):
        """Data for `base`, and the six pointers for movies 0000 to 0005. `lut` is the byte-to-cell table in use."""
        blob, at = bytearray(), {}
        for data in self.texts:
            at[data] = base + len(blob)
            for char, step in data:
                require(lut[ord(char)] != 0xFF, f'no letter {char!r}')
                blob += bytes((lut[ord(char)], step))
            blob += b'\xff'
        blob += bytes(-len(blob) % 4)
        pointers = [0]*6
        for movie, items in self.items.items():
            pointers[int(movie)] = base + len(blob)
            for head, text in items:
                blob += head + pack('<I', at[text] if text else 0)
            blob += END
        return bytes(blob), pointers


def oval(lists, first, last):
    """Inside of the prologue's round bubble, in rows of 4 pixels."""
    cx, cy, rx, ry = 322, 329.5, 160, 47
    for y in range(284, 376, 4):
        half = int(rx*(1 - ((y+2-cy)/ry)**2)**0.5)
        lists.add('0003', first, last, cx-half, y, 2*half, 4, (218, 206, 169))


def roll(lists, table):
    """The staff roll: one panel behind each block of lines, fading out to the right, then the lines."""
    lines = []
    for row in table:
        a, b, left, right = (int(row[k]) for k in 'abcd')
        columns = row['en'].split('|')
        starts = [COLUMNS[0], COLUMNS[2]] if len(columns) == 2 else [COLUMNS[left >= 80]]
        placed = [(x, t) for x, t in zip(starts, columns) if t]
        end = max(right + (24 if b-a < 15 else 12), *(x + layout(t, ROLL)[1] for x, t in placed))
        lines.append([a, b, min(left, placed[0][0])-6, end, placed])
    middles = []
    for line, after in zip(lines, lines[1:]+[None]):
        a, b = line[:2]
        if b-a > 13:
            middles.append((a+b)//2)
        elif after and after[1]-after[0] > 13 and after[1]-b < 40:
            middles.append((after[0]+after[1])//2 - 23)     # kana headings measure short
        else:
            middles.append(b-8)
    blocks = []
    for middle, (_, _, x0, x1, _) in zip(middles, lines):
        if blocks and middle-13 <= blocks[-1][1]+4:
            blocks[-1][1:] = [middle+13, min(x0, blocks[-1][2]), max(x1, blocks[-1][3])]
        else:
            blocks.append([middle-13, middle+13, x0, x1])
    for name, (paper, ink) in CREDITS.items():
        for y0, y1, x0, x1 in blocks:
            when = max(0, (y0-448)*9//14), y1*9//14 + 1
            lists.add(name, *when, x0, y0, x1-x0, y1-y0, paper, scroll=True)
            for n in range(8):
                lists.add(name, *when, x1+4*n, y0, 4, y1-y0, paper, FULL*(8-n)//9, scroll=True)
        for middle, line in zip(middles, lines):
            for x, text in line[4]:
                lists.line(name, max(0, (middle-13-448)*9//14), (middle+13)*9//14 + 1, x, middle-11, text, ROLL, ink,
                           scroll=True)


def build():
    lists = Lists()
    roll(lists, [row for row in rows() if row['kind'] == 'roll'])
    for row in rows():
        movie, kind, text = row['movie'], row['kind'], row['en']
        a, b = int(row['a']), int(row['b'])
        if kind == 'bar':
            lists.add(movie, a, b, 0, BAR_TOP, 640, 448-BAR_TOP, BLACK)
        elif kind == 'sub':
            lines = text.split('|')
            top = {1: 374, 2: 360}[len(lines)]
            for n, line in enumerate(lines):
                lists.line(movie, a, b, 320, top+28*n, line, CELL, WHITE, center=True)
        elif kind == 'oval':
            oval(lists, a, b)
            lists.line(movie, a, b, 322, 316, text, CELL, BLACK, center=True)
        elif kind == 'burst':
            lists.add(movie, a, b, 188, 306, 250, 48, (236, 189, 180))
            lists.line(movie, a, b, 316, 310, text, (24, 42), BLACK, center=True)
        elif kind == 'caption':
            if row['c']:
                lists.line(movie, a, b, 320, int(row['c']), text, CELL, WHITE, center=True, outline=BLACK)
            else:
                lists.line(movie, a, b, 616, 408, text, CELL, WHITE, right=True, outline=BLACK)
        elif kind == 'roll':
            pass
        elif kind == 'end':
            for name in CREDITS:
                lists.add(name, a, b, 60, 206, 520, 40, BLACK)
                steps = 6
                fade = [(a+4*n, a+4*n+3, FULL*(n+1)//(steps+1)) for n in range(steps)]
                fade += [(a+4*steps, b-4*steps, FULL)]
                fade += [(b-4*n+1, b-4*n+4, FULL*n//(steps+1)) for n in range(steps, 0, -1)]
                for first, last, alpha in fade:
                    lists.line(name, first, last, 320, 211, text, CELL, WHITE, alpha, center=True)
        else:
            require(False, f'kind {kind!r}')
    return lists


def check():
    bad = 0
    for n, row in enumerate(rows(), 2):
        if None in row.values() or None in row:
            print(f'line {n}: wrong number of columns')
            bad += 1
        elif (row['jp'] and not row['en']) or not re.fullmatch(r'[ -~]*', row['en']):
            print(f"line {n}: English {row['en']!r}")
            bad += 1
    lists = build()
    blob, _ = lists.pack(0x1980000, bytes(256))
    print(f"{len(rows())} movie rows, {sum(map(len, lists.items.values()))} items, {len(blob):,} bytes, {bad} problems")
    return bad


# Cold boot shows movie 0001 first; the shot script swaps the number in its path.
SHOTS = {
    '0002': [885, 965, 1125, 1275, 1350, 1430, 2230, 2350],
    '0003': [150, 320, 500, 700, 900, 1020, 1110, 1200, 1245, 1330, 1430, 1500],
    '0004': [60, 200, 330, 520, 760, 1000, 1240, 1500, 1800, 2100, 2350, 2600, 2890, 2930, 2985],
    '0005': [60, 200, 520, 1500, 2350, 2930],
}


def shots(out, image, only=None):
    out.mkdir(parents=True, exist_ok=True)
    jobs = {}
    for movie, frames in SHOTS.items():
        if only and movie not in only:
            continue
        jobs[movie] = subprocess.Popen(
            [sys.executable, '-X', 'utf8', str(ROOT/'tools/skill.py'), 'emu.py', str(image), '--out', str(out/movie),
             '--script', str(ROOT/'tools/debug/movie.lua'), '--var', f'MOVIE={int(movie)}',
             '--var', 'AT={' + ','.join(map(str, frames)) + '}', '--route-str', f'{1200 + 2*frames[-1]} -'],
            cwd=ROOT, stdout=(out/f'{movie}.txt').open('w', encoding='utf8'), stderr=subprocess.STDOUT)
    failed = 0
    for movie, job in jobs.items():
        code = job.wait()
        found = len(list((out/movie).glob('mov_*.png')))
        print(f'{movie}: exit {code}, {found} of {len(SHOTS[movie])} shots')
        wrong = bool(code) or found != len(SHOTS[movie])
        failed += wrong
        if not wrong:
            sheets(movie, [out/movie/f'mov_{int(movie)}_{frame:05d}.png' for frame in SHOTS[movie]])
    return failed


def sheets(movie, paths):
    """Whole screens, three to a sheet, beside those of the QA tour, so the reviewer's gate covers them."""
    import tour
    dest = tour.QA/f'tour/movie_{movie}'
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob('*.png'):
        old.unlink()
    for i in range(0, len(paths), 3):
        tour.sheet(paths[i:i+3], dest/f'sheet_{i//3 + 1:02d}.png', '--div', '1', '--cols', '1')


if __name__ == '__main__':
    if '--shots' in sys.argv:
        rest = [a for a in sys.argv[1:] if a != '--shots']
        sys.exit(1 if shots(ROOT/'work/qa/movies', ROOT/'build/nuga_cel_en.iso', rest) else 0)
    sys.exit(1 if check() else 0)

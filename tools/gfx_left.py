"""Specks of the Japanese left beside the cleared rectangles of the redrawn textures.

    python -X utf8 tools/gfx_left.py [GROUP ..]        default: every group; exit 1 if one leaves more than a trace

For each `clear` rectangle of gfx/GROUP.tsv: strokes of the original that run past its edge (rectcover.py), and are
still there in the redrawn picture. A stroke that reaches the border of the widened window belongs to the art.
A row whose leftovers were looked at and are part of the picture goes into docs/gfx_left.tsv: key, x,y,w,h, reason.
"""
import sys
from pathlib import Path

import numpy as np

import art2
import gfx
from skill import SKILL

sys.path.append(str(Path(SKILL)/'scripts'))
import rectcover  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
KNOWN = ROOT/'docs/gfx_left.tsv'
PAD, DIFF, STRONG = 4, 60, 110      # window around the rectangle; contrast of ink; contrast that shows in the game


def picture(data):
    return art2.rgba(data).astype(int)


def left(old, new, rect):
    """Pixels past the rectangle that are ink of its text, strong, and unchanged."""
    x, y, w, h = rect
    height, width = old.shape[:2]
    if x < 0 or y < 0 or x+w > width or y+h > height or w*h > 60000 or min(w, h) < 4:      # < 4: a part of a mask
        return 0
    x0, y0, x1, y1 = max(x-PAD-1, 0), max(y-PAD-1, 0), min(x+w+PAD+1, width), min(y+h+PAD+1, height)
    window = old[y0:y1, x0:x1]
    rows = [[tuple(p) for p in line] for line in window.tolist()]
    side = rectcover.spill(rows, (x-x0, y-y0, w, h), PAD, DIFF)
    if side[4] or not any(side[:4]):
        return 0
    l, r, t, b = side[:4]
    same = (old == new).all(2)
    count = 0
    for j in range(max(y-t, 0), min(y+h+b, height)):
        for i in range(max(x-l, 0), min(x+w+r, width)):
            if x <= i < x+w and y <= j < y+h or not same[j, i]:
                continue
            around = np.median(old[max(j-6, 0):j+7, max(i-6, 0):i+7].reshape(-1, 4), axis=0)
            if abs(old[j, i, :3] - around[:3]).max() > STRONG and old[j, i, 3] > 60:
                count += 1
    return count


def main():
    groups = sys.argv[1:] or sorted(p.stem for p in (ROOT/'gfx').glob('*.tsv') if p.stem != 'todo')
    known = {tuple(line.split('\t')[:2]) for line in KNOWN.read_text(encoding='utf8').splitlines()
             if line and line[0] != '#'} if KNOWN.exists() else set()
    bad = total = 0
    pictures = {}
    for group in groups:
        for n, key, clear, how, *_, text in gfx.rows(group):
            out = ROOT/f'gfx/out/{group}/{key}.png'
            if clear == '-' or how == 'keep' or not out.exists():
                continue
            if key not in pictures:
                from PIL import Image
                pictures = {key: (picture((art2.JP/f'{key}.art2').read_bytes()),
                                  np.asarray(Image.open(out).convert('RGBA')).astype(int))}
            old, new = pictures[key]
            for part in clear.split(';'):
                total += 1
                count = left(old, new, tuple(map(int, part.split(','))))
                if count > 1 and (key, part) not in known:
                    bad += 1
                    print(f'{group}.tsv:{n}: {key} {part}: {count} px of the original beside {text!r}')
    print(f'{total} rectangles, {bad} with leftovers')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

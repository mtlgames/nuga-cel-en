"""Contact sheet of textures over grey, 1:1, cropped to their ink, with key and crop origin.

    python -X utf8 tools/gfx_sheet.py OUT.png KEY|GLOB ..  [--en]    --en: the redrawn image where one exists
    python -X utf8 tools/gfx_sheet.py --boxes KEY|GLOB ..            x,y,w,h of each blob of ink (transparent textures)
"""
import sys
from fnmatch import fnmatch

import numpy as np
from PIL import Image, ImageDraw

from art2 import JP, ROOT

WIDTH = 1040


def redrawn():
    return {p.stem: p for p in (ROOT/'gfx/out').glob('*/*.png')}


def boxes(patterns, gap=7):
    """x,y,w,h of each blob of ink on a transparent texture; blobs closer than `gap` pixels are one."""
    import cv2
    for path in sorted(p for p in JP.glob('*.png') if any(fnmatch(p.stem, x) for x in patterns)):
        ink = (np.array(Image.open(path).convert('RGBA'))[..., 3] > 8).astype(np.uint8)
        near = cv2.dilate(ink, np.ones((3, gap), np.uint8))
        count, labels = cv2.connectedComponents(near)
        found = []
        for n in range(1, count):
            ys, xs = np.nonzero((labels == n) & (ink > 0))
            found.append((ys.min(), xs.min(), xs.max()-xs.min()+1, ys.max()-ys.min()+1))
        print(path.stem, ' '.join(f'{x},{y},{w},{h}' for y, x, w, h in sorted(found)))


def main():
    if '--boxes' in sys.argv:
        return boxes([a for a in sys.argv[1:] if a != '--boxes'])
    args = [a for a in sys.argv[1:] if a != '--en']
    out, patterns = args[0], args[1:]
    english = redrawn() if '--en' in sys.argv else {}
    x = y = row = 0
    placed = []
    for p in patterns:
        for path in sorted(JP.glob('*.png')):
            if not fnmatch(path.stem, p):
                continue
            img = Image.open(english.get(path.stem, path)).convert('RGBA')
            box = Image.fromarray((np.array(img)[..., 3] > 8).astype(np.uint8)*255).getbbox() or (0, 0, 8, 8)
            crop = img.crop(box)
            w, h = max(crop.width, 8*len(path.stem)//2+40), crop.height+16
            if x and x + w > WIDTH:
                x, y, row = 0, y+row, 0
            placed.append((x, y, crop, f'{path.stem} {box[0]},{box[1]}'))
            x += w + 6
            row = max(row, h)
    sheet = Image.new('RGB', (WIDTH, y+row), (120, 120, 130))
    draw = ImageDraw.Draw(sheet)
    for x, y, crop, text in placed:
        draw.text((x, y), text, fill=(255, 255, 0))
        sheet.paste(crop, (x, y+12), crop)
    sheet.save(out)
    print(out, sheet.size, len(placed))


if __name__ == '__main__':
    main()

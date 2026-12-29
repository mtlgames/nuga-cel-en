"""The halftone watermark page rebuilt under the old letters: gingham from a period away, then the two dot
lattices drawn again with radii fitted to the dots that show. Used by system.py."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

S = 4
GX, GY = 101/3, 42          # gingham period


def rebuild(src, mask):
    h, w = mask.shape
    a = src[..., :3].astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    orange = (b < 110) & (g > 120)
    cream = (g > 214) & (b > 138)
    dots = cv2.dilate((orange | cream).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    clean = ~dots & ~mask
    clean[h:, :] = False
    back = a.copy()
    shifts = sorted(((k*GX, m*GY) for k in range(-8, 9) for m in range(-5, 6) if k or m),
                    key=lambda s: np.hypot(s[0], s[1]*1.6))
    for y, x in zip(*np.nonzero(mask)):
        got = []
        for dx, dy in shifts:
            sx, sy = int(round(x+dx)), int(round(y+dy))
            if 0 <= sx < w and 0 <= sy < 340 and clean[sy, sx]:
                got.append(a[sy, sx])
                if len(got) == 5:
                    break
        back[y, x] = np.median(got, 0)

    big = Image.new('RGB', (w*S, h*S))
    big.paste(Image.fromarray(back.round().astype(np.uint8)).resize((w*S, h*S), Image.NEAREST))
    draw = ImageDraw.Draw(big)
    for found, offset in ((orange, 0), (cream, 20)):
        sites, known = [], []
        for j in range(-1, 14):
            cy = 11.6 + 25*j
            for i in range(-1, 10):
                cx = 16.3 + 40*i + 20*(j % 2) + offset
                if not (0 <= cx < 340 and 0 <= cy < 300):
                    continue
                x0, x1 = max(0, int(cx-19)), int(cx+20)
                y0, y1 = max(0, int(cy-24)), int(cy+25)
                _, labels = cv2.connectedComponents(found[y0:y1, x0:x1].astype(np.uint8))
                label = labels[min(labels.shape[0]-1, int(round(cy))-y0), int(round(cx))-x0]
                sites.append((cx, cy))
                part = labels == label
                touched = mask[y0:y1, x0:x1]
                if not label:
                    if not touched[max(0, int(cy)-y0-4):int(cy)-y0+5, max(0, int(cx)-x0-3):int(cx)-x0+4].any():
                        known.append((cx, cy, 0.0, None))
                    continue
                grown = cv2.dilate(part.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
                if (grown & touched).any():
                    continue
                radius = np.sqrt(part.sum()/np.pi/1.25)
                known.append((cx, cy, radius, np.median(a[y0:y1, x0:x1][part], 0)))
        design = np.array([[1, x, y, x*x, x*y, y*y] for x, y, _, _ in known])
        fit = np.linalg.lstsq(design[[k[2] > 0 for k in known]],
                              np.array([k[2] for k in known if k[2] > 0]), rcond=None)[0]
        coloured = [k for k in known if k[3] is not None]
        for cx, cy in sites:
            near = sorted(coloured, key=lambda k: (k[0]-cx)**2 + (k[1]-cy)**2)[:4]
            # a neighbourhood with no dots has none here either
            empty = sum(1 for k in sorted(known, key=lambda k: (k[0]-cx)**2 + (k[1]-cy)**2)[:4] if k[2] == 0)
            radius = float(np.dot(fit, [1, cx, cy, cx*cx, cx*cy, cy*cy]))
            if radius < 0.8 or empty >= 3:
                continue
            colour = tuple(int(v) for v in np.median([k[3] for k in near], 0))
            draw.ellipse([(cx+0.5-radius)*S, (cy+0.5-radius*1.25)*S, (cx+0.5+radius)*S, (cy+0.5+radius*1.25)*S],
                         fill=colour)
    painted = np.asarray(big.resize((w, h), Image.BOX))
    out = src.copy()
    out[..., :3][mask] = painted[mask]
    return out

"""Write gfx/map_sun.tsv: the signs of the Sun Building Mall dungeon map in English. The two textures are one
1024x1024 picture, worked on joined and split at y=512 (styles in gfx/map_sun.json, lettering as in scenery.py).

    python -X utf8 gfx/mk/map_sun.py

The picture has a ruled grid over everything: it is divided out, the signs are cleaned and lettered on the flat
picture, and the grid is laid back over the changed pixels.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tools'), str(Path(__file__).resolve().parent)]
import gfx
import scenery
from scenery import dilate, emit, inpaint, load, poly, put

scenery.STYLES.update(gfx.styles('map_sun'))

KEYS = ('minku_203_100_dungeonmap03a', 'minku_203_101_dungeonmap03b')
HALF = 512
GRID = 0.905        # how much a ruled line darkens what is under it


def grid():
    yy, xx = np.mgrid[:2*HALF, :2*HALF]
    g = np.ones(xx.shape)
    g[(xx - 48) % 37 < 2] *= GRID
    g[(yy - 31) % 30 < 2] *= GRID
    return g[..., None]


def lum(c):
    return c[..., :3] @ np.array([0.3, 0.59, 0.11])


def hexa(c):
    return '#%02x%02x%02x' % tuple(int(v) for v in np.clip(c[:3], 0, 255).round())


def lettering(a, text, style, quad, **more):
    """scenery.put on a crop of the picture round the quad."""
    q = np.array(quad, float)
    x0, y0 = np.floor(q.min(0)).astype(int) - 12
    x1, y1 = np.ceil(q.max(0)).astype(int) + 12
    x0, y0 = max(x0, 0), max(y0, 0)
    put(a[y0:y1, x0:x1], text, style, q - [x0, y0], **more)


def wipe(a, points, slope, threshold, grow=1):
    """Clean a sign's face: lines running along its slant; what differs from the line's median is lettering and is
    filled from the rest of the line, so stripes and shading along the sign stay. Returns the lettering's colour."""
    area = poly(a.shape, *points)
    ys, xs = np.nonzero(area)
    line = np.round(ys - slope*xs).astype(int)
    colours = a[ys, xs, :3].astype(float)
    ink = np.zeros(a.shape[:2], bool)
    for t in np.unique(line):
        here = line == t
        ink[ys[here], xs[here]] = np.abs(colours[here] - np.median(colours[here], axis=0)).max(1) > threshold
    found = a[ink].astype(float)
    light = lum(found)
    colour = np.median(found[light >= np.percentile(light, 75)], axis=0)
    ink = dilate(ink, grow) & area
    marked = ink[ys, xs]
    for t in np.unique(line[marked]):
        for spread in range(64):        # the corners' short lines borrow from their neighbours
            clean = (np.abs(line - t) <= spread) & ~marked
            if clean.sum() >= 4:
                break
        here = (line == t) & marked
        order = np.argsort(xs[clean])
        for i in range(3):
            a[ys[here], xs[here], i] = np.interp(xs[here], xs[clean][order], colours[clean][order, i]).round()
    return colour


def sign(a, text, face, quad, slope, threshold=16, style='sign', fill=None, grow=1):
    colour = wipe(a, face, slope, threshold, grow)
    lettering(a, text, style, quad, fill=fill or hexa(colour))


def slanted(x0, x1, top, slope, height):
    """Quad of a sign's lettering from x0 to x1 with vertical sides; `top` is the top line's y at x0."""
    end = top + slope*(x1 - x0)
    return [(x0, top), (x1, end), (x1, end+height), (x0, top+height)]


def along(start, end, height):
    """Quad for text reading from `start` to `end`, the middle line of the letters."""
    p, q = np.array(start, float), np.array(end, float)
    d = (q - p)/np.linalg.norm(q - p)
    up = np.array((d[1], -d[0]))*height/2
    return [p+up, q+up, q-up, p-up]


def turned(cx, cy, w, h, degrees):
    """Quad of a w x h box turned counterclockwise about its middle."""
    t = np.radians(degrees)
    right = np.array((np.cos(t), -np.sin(t)))*w/2
    down = np.array((np.sin(t), np.cos(t)))*h/2
    c = np.array((cx, cy))
    return [c-right-down, c+right-down, c+right+down, c-right+down]


# ---- the dolphin's logo

def sun_city(a):
    # everything that was 太陽: rebuild the floor, the star and the disc behind it, then letter the arc
    old = poly(a.shape, (409, 196), (427, 192), (425.5, 177), (440, 171), (459, 171), (464, 180), (463.5, 203),
               (457, 206), (450, 210), (446, 217), (443, 225), (426, 227), (417, 219), (408, 214))
    red = np.median(a[229:234, 422:430, :3].reshape(-1, 3), axis=0)
    r, g_, b = scenery.chans(a)
    blue = (b - r > 30) & ~old & poly(a.shape, (385, 150), (500, 150), (500, 178), (430, 200), (420, 250), (385, 250))
    scenery.smooth(a, old, blue)
    centre = np.array((472.0, 231.0))

    def star(outer, inner):
        points = []
        for i in range(32):
            t = np.radians(i*11.25)
            r = outer if i % 2 == 0 else inner
            points.append(centre + r*np.array((np.cos(t), -np.sin(t))))
        return poly(a.shape, *points)

    grain = np.random.default_rng(1).normal(0, 2.5, a.shape[:2])[..., None]
    a[..., :3][old] = np.clip(a[..., :3][old] + grain[old]*2, 0, 255).round()
    body = star(54, 44)
    rim = dilate(body, 2) & ~body
    for mask, colour in ((old & rim, (66, 60, 74)), (old & body, red)):
        a[..., :3][mask] = np.clip(np.array(colour) + grain[mask], 0, 255).round()
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    disc = old & ((xx - centre[0])**2 + (yy - centre[1])**2 <= 40**2)
    ys = yy[disc]
    for i, stops in enumerate(zip((226, 204, 134), (226, 186, 120), (228, 170, 108))):
        a[ys, xx[disc], i] = np.clip(np.interp(ys, (191, 205, 232), stops) + grain[disc][:, 0], 0, 255).round()
    lettering(a, 'S', 'sun_s', turned(426.5, 210.5, 26, 22, 44))
    lettering(a, 'u', 'sun_u', turned(440, 197, 26, 22, 28))
    lettering(a, 'n', 'sun_n', turned(454.5, 189.5, 26, 22, 12))


# ---- the aquarium's banner

def banner(a):
    r, g, b = scenery.chans(a)
    light = lum(a.astype(float))
    title = poly(a.shape, (698, 109), (751, 128), (747, 170), (721, 316), (716, 322), (697, 320), (690, 313),
                 (661, 311), (665, 280), (675, 225), (688, 165))
    side = poly(a.shape, (747, 129), (771, 137), (757, 200), (741, 292), (734, 350), (712, 346), (722, 290),
                (736, 200))
    ink = (title & ((b - g > 8) | (light < 214))) | (side & (light < 208))
    ink = dilate(ink, 2) & (title | side)
    inpaint(a, ink, 4)
    lettering(a, 'Sun Aquarium', 'aqua', along((722.5, 118), (687.5, 313), 36))
    lettering(a, 'To the Paradise of Sea and Fish', 'aqua_side', along((760.5, 131), (725, 345), 15))


# ---- street flags

FLAGS = [('1st St.', 311, 183), ('2nd St.', 383, 420), ('3rd St.', 576, 587), ('4th St.', 576, 753),
         ('5th St.', 416, 922)]


def flags(a):
    for text, x, y in FLAGS:
        r, g, b = scenery.chans(a)
        area = np.zeros(a.shape[:2], bool)
        area[y+1:y+21, x+1:x+48] = True
        green = area & (g - r > 12) & (g > 140) & (r < 200)
        ys, xs = np.nonzero(green)
        colour = np.median(a[green], axis=0)
        inpaint(a, dilate(green, 2) & area, 3)
        cx, cy = (xs.min() + xs.max() + 1)/2, (ys.min() + ys.max() + 1)/2
        lettering(a, text, 'flag', turned(cx, cy, 46, 15, 0), fill=hexa(colour*0.88))


# ---- shops

def shops(a):
    # "The・服", cut by the top of the map
    sign(a, 'The Clothes', [(781, 3), (829, 3), (829, 26), (820, 24), (786, 11)],
         slanted(783, 828, 0.5, 0.36, 12), 0.36, 18, 'tiny')
    sign(a, 'Celeb', [(128, 164), (186, 143), (188, 161), (129, 182)], slanted(131, 185, 164.5, -0.34, 15), -0.34)
    sign(a, 'Boutique All Over Sachiko', [(372, 122), (534, 68), (535, 87), (373, 139)],
         slanted(376, 533, 120.5, -0.32, 15), -0.32, 13)
    sign(a, 'Taiyaki', [(616, 125), (668, 134.5), (668, 152), (616, 142.5)], slanted(618, 667, 126, 0.2, 15), 0.2)
    sign(a, 'Crepes', [(840, 250), (897, 265), (897, 284), (840, 269)], slanted(843, 894, 253.5, 0.26, 16), 0.26)
    sign(a, 'Gifts', [(925, 266), (975, 275), (975, 294), (925, 284)], slanted(927, 972, 269, 0.18, 16), 0.18)
    sign(a, 'Soft Serve', [(575, 307), (627.5, 320.5), (627.5, 338), (576, 324)],
         slanted(577, 626, 307.5, 0.27, 17), 0.27, grow=1)
    sign(a, 'Info', [(36, 390), (101, 390), (101, 404.5), (36, 404.5)], slanted(38, 100, 390, 0, 15), 0, 14,
         'info')
    sign(a, 'Info', [(587, 871), (648, 871), (648, 885.5), (587, 885.5)], slanted(589, 646, 871, 0, 15), 0, 14,
         'info')
    sign(a, 'Dango', [(815, 547), (866, 561), (866, 579), (815, 565)], slanted(818, 864, 550, 0.29, 16), 0.29)
    sign(a, 'Italian', [(897, 545), (950, 560), (950, 577), (897, 562)], slanted(898, 949, 547.5, 0.28, 16), 0.28)
    # 洋服の.. between two of the street's shields, the rest of the name hidden by the second one
    shields = (poly(a.shape, (684, 622), (697, 618), (699, 640), (690, 649), (680, 644))
               | poly(a.shape, (737, 644), (752, 636), (757, 660), (744, 668), (736, 662)))
    keep = a[shields].copy()
    colour = wipe(a, [(697, 621), (714, 627), (754, 642), (749, 650), (737, 653), (697, 639)], 0.38, 14)
    a[shields] = keep
    lettering(a, 'Clothing', 'sign', slanted(698.5, 746, 622.5, 0.37, 14), fill=hexa(colour))
    # 三連星: the star at the end stays
    sign(a, 'Tri-SAY Clothing', [(732, 857), (880.5, 908), (879.5, 932), (732, 881)],
         slanted(739, 878, 862.5, 0.34, 18), 0.34, 14)


def main():
    parts = [load(key) for key in KEYS]
    original = np.vstack([a for _, a in parts])
    g = grid()
    flat = original.copy()
    flat[..., :3] = np.clip(original[..., :3]/g, 0, 255).round()
    a = flat.copy()
    sun_city(a)
    banner(a)
    flags(a)
    shops(a)
    changed = (a != flat).any(2)
    out_picture = original.copy()
    out_picture[changed] = a[changed]
    out_picture[..., :3][changed] = np.clip(a[..., :3][changed]*g[changed], 0, 255).round()
    out = ['# signs of the Sun Building Mall map; written by gfx/mk/map_sun.py (change that, not this file)',
           'key\tclear\thow\tbox\tstyle\talign\ttext']
    for i, (key, (blob, _)) in enumerate(zip(KEYS, parts)):
        out += emit(key, blob, out_picture[i*HALF:(i+1)*HALF])
    (ROOT/'gfx/map_sun.tsv').write_text('\n'.join(out)+'\n', encoding='utf8', newline='\n')
    print(len(out)-2, 'rows')


if __name__ == '__main__':
    main()

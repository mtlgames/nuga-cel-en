"""Write gfx/map_central.tsv: the signs of the Central Street dungeon map. The two textures are one picture
(upper and lower half), so the signs are redrawn on the joined picture and split again at y=512.

    python -X utf8 gfx/mk/map_central.py
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenery
from scenery import ROOT, chans, dilate, emit, gfx, inpaint, load, poly

scenery.STYLES.update(gfx.styles('map_central'))
KEYS = ['minku_202_100_dungeonmap02a', 'minku_202_101_dungeonmap02b']


def grid(shape):
    """Gain of the faint map grid lying over everything: 2 px lines every 37 across and every 30 down."""
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    lines = np.isin(xx % 37, (11, 12)) | np.isin(yy % 30, (1, 2))
    return np.where(lines, 0.92, 1.0)[..., None]


def lum(a):
    r, g, b = chans(a)
    return (30*r + 59*g + 11*b)/100


def plate(a, area, limit, spread=2, face=None):
    """Clean the lettering off a smooth face: fit its colour, pixels `limit` away from the fit are lettering.
    `face`: the face's colour, where lettering covers so much that the commonest colour is not it."""
    ys, xs = np.nonzero(area)
    colour = a[ys, xs, :3].astype(float)
    terms = np.stack([np.ones(len(xs)), (xs - xs.mean())/32, (ys - ys.mean())/32], 1)
    # start from the commonest colour: lettering can cover much of a face, but no single shade as much
    bins = (colour//20) @ (1, 16, 256)
    values, counts = np.unique(bins, return_counts=True)
    common = np.median(colour[bins == values[counts.argmax()]], 0)
    if face:
        common = np.array(gfx.color(face)[:3])
    keep = np.abs(colour - common).max(1) < limit*1.5
    for _ in range(6):
        fit = np.linalg.lstsq(terms[keep], colour[keep], rcond=None)[0]
        keep = np.abs(colour - terms @ fit).max(1) < limit
    ink = np.zeros(area.shape, bool)
    ink[ys[~keep], xs[~keep]] = True
    ink = dilate(ink, spread) & area
    # the fit of the clean pixels, also where the grown mask leaves hardly any of them
    noise = np.random.default_rng(1).normal(0, 1.8, (int(ink.sum()), 1))
    a[ink, :3] = np.clip(terms[ink[ys, xs]] @ fit + noise, 0, 255).round()
    return ink


def letter_colour(before, after, ink):
    """Median of the original pixels that differ most from the cleaned face."""
    far = np.abs(before[..., :3].astype(int) - after[..., :3]).sum(2)[ink]
    pick = far >= np.percentile(far, 75)
    return '#%02x%02x%02x' % tuple(int(c) for c in np.median(before[ink][pick][:, :3], axis=0))


def line(p, q, h):
    """Quad of height h for text running from p to q (the middle of the line)."""
    p, q = np.array(p, float), np.array(q, float)
    d = (q - p)/np.linalg.norm(q - p)
    up = np.array((d[1], -d[0]))*h/2
    return [p+up, q+up, q-up, p-up]


FILLS = {}


def put(a, text, style, quad, fill):
    """scenery.put on the window round the quad: it supersamples the whole array it is given."""
    q = np.array(quad)
    x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - 8, 0)
    x1, y1 = np.ceil(q.max(0)).astype(int) + 8
    scenery.put(a[y0:y1, x0:x1], text, style, q - (x0, y0), fill=fill)


def sign(a, area, limit, *labels, spread=2, fill=None, face=None):
    """`fill`: the colour of the letters' faces; measured when the letters are darker than the face they are on."""
    before = a.copy()
    ink = plate(a, area, limit, spread, face)
    fill = fill or letter_colour(before, a, ink)
    for text, style, p, q, h in labels:
        FILLS[text] = fill
        put(a, text, style, line(p, q, h), fill=fill)


def green(a, area, over, spread=2):
    """Clean green lettering off a face with other things painted on it."""
    before = a.copy()
    r, g, b = chans(a)
    ink = dilate(area & (g - r > over), spread) & area
    inpaint(a, ink, 4)
    noise = np.random.default_rng(1).normal(0, 1.8, (int(ink.sum()), 1))
    a[ink, :3] = np.clip(a[ink, :3] + noise, 0, 255).round()
    return letter_colour(before, a, ink)


def board(a, face, fill, *labels):
    """The white face of an A-board: nothing on it but lettering, so the whole of it is refitted."""
    r, g, b = chans(a)
    bare = face & (lum(a) > 135) & (np.abs(g - r) < 14) & (r - b < 45)
    ys, xs = np.nonzero(bare)
    terms = lambda ys, xs: np.stack([np.ones(len(xs)), (xs - 500)/32, (ys - 650)/32], 1)
    fit = np.linalg.lstsq(terms(ys, xs), a[ys, xs, :3].astype(float), rcond=None)[0]
    # soft edge: the face's own pixels get the fit, the ones round them half of it
    cover = cv2.GaussianBlur(face.astype(np.float32), (0, 0), 0.6)
    ys, xs = np.nonzero(cover > 0.15)
    k = np.clip((cover[ys, xs, None] - 0.15)/0.7, 0, 1)
    noise = np.random.default_rng(1).normal(0, 1.8, (len(ys), 1))
    a[ys, xs, :3] = np.clip(a[ys, xs, :3]*(1-k) + (terms(ys, xs) @ fit + noise)*k, 0, 255).round()
    for text, p, q, h in labels:
        FILLS[text] = fill
        put(a, text, 'mc_board', line(p, q, h), fill=fill)


def post(a, face, discs):
    """Clean a gate post: each disc (later ones on top) and the bare face are refilled from their own pixels only,
    so the discs keep their round edges."""
    before = a.copy()
    r, g, b = chans(a)
    letter = g - r > 6
    ink = (dilate(letter, 2) & face & (lum(a) > 95)) | (dilate(letter, 1) & face) | (dilate(face, 2) & (g - r > 14))
    clean = face & ~dilate(letter, 2) & (lum(a) > 120)
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    which = np.zeros(a.shape[:2], int)
    for i, (x, y, radius) in enumerate(discs, 1):
        which[(xx-x)**2 + (yy-y)**2 <= radius**2] = i
    ys, xs = np.nonzero(face)
    window = (slice(ys.min()-12, ys.max()+13), slice(xs.min()-12, xs.max()+13))
    for i in range(len(discs)+1):
        here = (ink & (which == i))[window]
        if here.any():
            part = a[window].copy()
            inpaint(part, ~(clean & (which == i))[window], 3)
            a[window][here] = part[here]
    return letter_colour(before, a, ink & letter)


def signs(a):
    s = a.shape

    # the plate on the street lamp
    area = poly(s, (319, 424.5), (325, 420.5), (377, 406), (385, 408), (387, 413), (383, 418), (330, 434), (321, 433))
    sign(a, area, 26, ('Central', 'mc_lamp', (322, 427.5), (383, 411.5), 16), spread=2, fill='#70a448')

    sign(a, poly(s, (570, 262), (628, 262), (625, 290), (574, 290)), 24,
         ('Loans', 'mc_plate', (573, 276), (627, 276), 27), face='#d4c8c0')

    # insurance / life: two colours on one box
    sign(a, poly(s, (510.5, 317.5), (571, 328.5), (571, 354), (507, 342.5)), 30,
         ('Insurance', 'mc_life', (510, 330), (570, 340.5), 21), fill='#d4ccc4')
    sign(a, poly(s, (507, 343.5), (570, 355.5), (567, 378), (506, 367)), 30,
         ('Life', 'mc_life', (509, 355), (567, 366.5), 22), fill='#d8d8bc')

    sign(a, poly(s, (482, 384), (498.5, 385.5), (502.5, 433), (487, 430)), 24,
         ('Tsubakiya', 'mc_vert', (492, 383), (497, 434), 13), fill='#ece0d0')

    sign(a, poly(s, (578, 477), (628.5, 493), (621.5, 501.5), (571, 486)), 27,
         ('Rental', 'mc_awning', (579, 483), (627, 497), 13), fill='#c4ccc4')

    # Central Inc.: the plain part of the board is refitted; over the drawing only the green letters go
    plate(a, poly(s, (667, 519.5), (702, 529.5), (702, 570), (661, 556.5)), 14, 3)
    fill = green(a, poly(s, (701, 534), (750, 548), (750, 560), (741, 580), (701, 569.5)), 15, 2)
    put(a, 'Central', 'mc_corp', line((669, 538), (741, 558.5), 18), fill=fill)
    put(a, 'Inc.', 'mc_corp', line((670, 553.5), (738, 573), 17), fill=fill)

    sign(a, poly(s, (619, 545), (633, 549), (633.5, 597), (620, 591)), 24,
         ('Ramen', 'mc_vert', (627.5, 544), (628.5, 594), 14), fill='#e8e0d0')

    sign(a, poly(s, (185.5, 617), (199, 619), (203.5, 667), (189.5, 665.5)), 22,
         ('Cafe', 'mc_vert', (193, 619), (198.5, 665), 14), fill='#e8e8d8')

    # A-boards
    board(a, poly(s, (591, 586.5), (604.5, 591), (600, 627), (581, 621.5)), '#5c9844',
          ('Tanmen', (598, 590), (591, 623), 13))
    board(a, poly(s, (428, 647), (441, 642.5), (452, 678), (433, 684.5)), '#d0604c',
          ('Coffee', (440.3, 645), (448.5, 679.5), 8.5), ('¥100', (431, 649), (439, 682.5), 8.5))
    board(a, poly(s, (681, 719.5), (694.5, 724), (689.5, 762), (670.5, 754.5)), '#649c4c',
          ('Cheap', (687.5, 723), (680.5, 757), 13))

    sign(a, poly(s, (251, 746), (319, 746), (315, 776), (255, 776)), 20,
         ('100 Yen', 'mc_plate', (254, 761.5), (315, 761.5), 27), fill='#9888ac', face='#ccbcac')

    sign(a, poly(s, (702, 666), (767, 666), (764, 696), (706, 696)), 24,
         ('PC Co.', 'mc_plate', (704, 681), (766, 681), 27), face='#ccc8b4')

    # the two gate posts: one word on each of the two straight stretches. Front face and the painted discs
    for area, discs, upper, lower in (
            (poly(s, (339, 707), (361, 704), (363, 713), (346, 731), (343, 765), (350, 812), (339.5, 812), (330, 764),
                  (335, 728)),
             ((351.5, 724, 10), (341, 739, 9.7), (344.5, 760, 10), (346, 779, 10), (348, 796, 10.3)),
             ((357, 705), (336.5, 762)), ((336, 765), (345, 812))),
            (poly(s, (437, 705), (450, 705), (462, 713), (471, 760), (461, 810), (450, 810), (456.5, 766), (449, 730),
                  (437, 716)),
             ((447.5, 722, 9.7), (455, 742, 10.2), (459, 761, 10.2), (456, 780, 10), (453, 798, 10.5)),
             ((440.5, 704), (464.5, 761)), ((466, 764), (456, 811)))):
        fill = post(a, area, discs)
        put(a, 'Central', 'mc_post', line(*upper, 15), fill=fill)
        put(a, 'Street', 'mc_post', line(*lower, 15), fill=fill)

    # awnings
    sign(a, poly(s, (639, 603), (692, 620), (685, 630), (631, 611)), 17,
         ('Rairaiken', 'mc_awning', (637, 608), (687, 624.5), 13), fill='#c8d8b0')
    sign(a, poly(s, (147, 964), (195, 946.5), (202, 955), (195, 958), (153, 974)), 17,
         ('Software', 'mc_awning', (150, 968.5), (198, 952), 13), fill='#c4dcac')
    sign(a, poly(s, (217, 951.5), (270, 934), (276, 942.5), (224, 962)), 17,
         ('Contents', 'mc_awning', (221, 956.5), (275, 938.5), 13), fill='#e4c8b8')
    sign(a, poly(s, (487, 880.5), (538, 897), (531, 908), (480, 890)), 17,
         ('Celebs', 'mc_awning', (487, 886), (532, 901), 13), fill='#cce0b4')
    sign(a, poly(s, (193, 767), (243, 779), (237, 788), (187, 775)), 15,
         ('Madam G', 'mc_awning', (192, 772), (239, 783), 13), fill='#c0d4a0')
    sign(a, poly(s, (573, 751), (618, 737), (628, 744), (589, 761.5)), 18,
         ('Crepes', 'mc_awning', (578, 757), (624, 742), 13), fill='#e8e4b0')


def main():
    halves = [load(key) for key in KEYS]
    joined = np.vstack([a for _, a in halves])
    gain = grid(joined.shape)
    flat = joined.copy()
    flat[..., :3] = np.clip(joined[..., :3]/gain, 0, 255).round()
    drawn = flat.copy()
    signs(drawn)
    changed = (drawn != flat).any(2)
    out = joined.copy()
    out[..., :3][changed] = np.clip(drawn[..., :3]*gain, 0, 255).round()[changed]
    work = ROOT/'work/gfx/map_central'
    work.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(work/'en.png')
    text = ['# the signs of the Central Street map; written by gfx/mk/map_central.py (change that, not this file)',
            'key\tclear\thow\tbox\tstyle\talign\ttext']
    for i, (key, (blob, _)) in enumerate(zip(KEYS, halves)):
        text += emit(key, blob, out[512*i:512*(i+1)])
    (ROOT/'gfx/map_central.tsv').write_text('\n'.join(text)+'\n', encoding='utf8', newline='\n')
    print(len(text)-2, 'rows')
    for name, fill in FILLS.items():
        print(name, fill)


if __name__ == '__main__':
    main()

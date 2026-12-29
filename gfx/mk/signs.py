"""Writes gfx/signs.tsv: python -X utf8 gfx/mk/signs.py

The shop signs need their background rebuilt under irregular lettering. It is painted here and
written as `fill:` rows (one per colour), so gfx.py needs nothing new.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
import art2  # noqa: E402

W, H, S = 512, 128, 4
lines = []


def load(key):
    return art2.rgba((art2.JP/f'{key}.art2').read_bytes())


def pts(origin, scale, points):
    """Points read off a zoomed crop, back to texture pixels."""
    return [(origin[0] + x/scale, origin[1] + y/scale) for x, y in points]


def poly(points):
    im = Image.new('L', (W*S, H*S))
    ImageDraw.Draw(im).polygon([(x*S, y*S) for x, y in points], fill=255)
    return np.array(im.resize((W, H), Image.LANCZOS)) > 100


def gradient(stops):
    """(H, W, 4) vertical gradient from [(y, '#rrggbb'), ..]."""
    ys = [y for y, _ in stops]
    cols = np.array([[int(c[i:i+2], 16) for i in (1, 3, 5)] for _, c in stops], float)
    column = np.stack([np.interp(range(H), ys, cols[:, i]) for i in range(3)], 1)
    out = np.full((H, W, 4), 255, np.uint8)
    out[..., :3] = column[:, None].round()
    return out


def layer():
    im = Image.new('RGBA', (W*S, H*S))
    return im, ImageDraw.Draw(im)


def over(base, im):
    small = im.resize((W, H), Image.LANCZOS)
    out = Image.fromarray(base, 'RGBA')
    out.alpha_composite(small)
    return np.array(out)


def scale(points):
    return [(x*S, y*S) for x, y in points]


def emit(key, before, after):
    """One row per colour, each holding all the pixel runs of that colour."""
    changed = (before != after).any(2)
    after = after.copy()
    after[after[..., 3] < 8] = 0
    # fewer colours: the texture has a 256 colour palette anyway
    q = (after.astype(int)//6*6 + 3).clip(0, 255).astype(np.uint8)
    q[after[..., 3] == 255, 3] = 255
    q[after[..., 3] == 0] = 0
    runs = {}
    for y in range(H):
        x = 0
        while x < W:
            if not changed[y, x]:
                x += 1
                continue
            c, start = q[y, x], x
            while x < W and changed[y, x] and (q[y, x] == c).all():
                x += 1
            runs.setdefault('#%02x%02x%02x%02x' % tuple(c), []).append(f'{start},{y},{x-start},1')
    for colour, rects in runs.items():
        lines.append(f'{key}\t{";".join(rects)}\tfill:{colour}\t-\t-\tc\t-')


def label(key, box, style, text, align='c'):
    lines.append(f'{key}\t-\tkeep\t{",".join(map(str, box))}\t{style}\t{align}\t{text}')


# ---- the general store, red and white

TAG = pts((80, 0), 7, [(90, 175), (100, 162), (225, 130), (255, 112), (300, 112), (330, 110), (420, 92), (500, 76),
                       (670, 36), (705, 58), (718, 182), (600, 204), (490, 218), (460, 235), (330, 262),
                       (200, 306), (108, 298), (86, 250)])
TITLE = pts((80, 0), 7, [(586, 212), (730, 180), (750, 156), (842, 156), (862, 182), (948, 188), (978, 248),
                         (1002, 285), (1006, 243), (1052, 236), (1060, 162), (1132, 162), (1152, 182),
                         (1190, 192), (1240, 160), (1332, 160), (1352, 196), (1428, 248), (1424, 578),
                         (1352, 586), (1062, 586), (1042, 545), (1000, 525), (992, 565), (900, 596),
                         (640, 592), (566, 515), (566, 420), (588, 300)])
STAR = [(213.5, 13), (226, 12), (232, 3.5), (237.5, 16), (251, 27), (240, 29.5), (241, 41), (230, 33), (218, 39),
        (221.5, 25)]
BANNER = {
    'cg_3625_3625': [(30, '#fefcf3'), (45, '#fefcf3'), (50, '#fef9dd'), (55, '#f9f3a9'), (61, '#f9f076'),
                     (68, '#f5eb55'), (90, '#f4e948')],
    'cg_3628_3628': [(30, '#fffdf3'), (43, '#fffdf3'), (50, '#e2e2f3'), (56, '#bebdee'), (62, '#969cef'),
                     (68, '#787df1'), (75, '#565ef2'), (90, '#4a52f1')],
}


def store(key, star):
    a = load(key)
    ys, xs = np.mgrid[0:H, 0:W]
    # widened by the outline's soft edge, but not into the hair, the star's upper points or the candy
    mask = cv2.dilate((poly(TAG) | poly(TITLE)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    mask &= ~((xs < 96) & (ys < 36)) & ~((xs >= 212) & (xs <= 253) & (ys < 22)) & ~((xs >= 277) & (ys < 34))
    mask &= ~((xs < 158) & (ys > 38) & ~poly(TAG))      # the hat and the sword
    mask &= ~((xs > 278) & (ys > 62))                   # the star on the right
    top = np.interp(xs, [96, 108, 220, 284], [41, 32, 31, 36])
    new = a.copy()
    new[mask & (ys < top)] = 0
    inside = mask & (ys >= top)
    new[inside] = gradient(BANNER[key])[inside]
    new[mask & (ys >= top) & (ys < top+2)] = (1, 1, 1, 255)
    # the ribbon that runs on under the big letters
    im, d = layer()
    ribbon = scale([(150, 80), (162, 83.5), (178, 86), (196, 86), (214, 84.5)])
    d.line(ribbon, fill=(1, 1, 1, 255), width=int(9*S), joint='curve')
    d.line(ribbon, fill=tuple(int(c) for c in a[85, 196]) if a[85, 196, 3] else (1, 1, 1, 255),
           width=int(5*S), joint='curve')
    painted = over(new, im)
    new[mask] = painted[mask]
    # the lower points of the star that the lettering covered
    im, d = layer()
    d.polygon(scale(STAR), fill=star)
    d.line(scale(STAR + STAR[:1]), fill=(1, 1, 1, 255), width=int(2.2*S), joint='curve')
    painted = over(new, im)
    new[mask] = painted[mask]
    emit(key, a, new)


store('cg_3625_3625', (255, 196, 26, 255))
label('cg_3625_3625', (90, 7, 96, 34), 'tag_red', 'General Store')
label('cg_3625_3625', (160, 22, 100, 40), 'spear_red', 'Red')
label('cg_3625_3625', (176, 52, 112, 40), 'spear_red', 'Spear')
store('cg_3628_3628', (255, 214, 66, 255))
label('cg_3628_3628', (90, 7, 96, 34), 'tag_white', 'General Store')
label('cg_3628_3628', (166, 26, 112, 38), 'spear_white', 'White')
label('cg_3628_3628', (176, 52, 112, 40), 'spear_white', 'Spear')

# ---- the clinic

KEY = 'cg_3627_3627'
TEXT = pts((80, 20), 7, [(72, 125), (130, 100), (330, 100), (360, 106), (440, 96), (582, 100), (600, 105), (700, 84),
                         (835, 90), (902, 125), (920, 95), (1020, 90), (1100, 84), (1200, 106), (1252, 90),
                         (1545, 90), (1566, 130), (1566, 232), (1535, 245), (1545, 390), (1530, 422),
                         (1240, 424), (1218, 414), (912, 426), (888, 405), (832, 416), (585, 416), (570, 392),
                         (576, 296), (470, 305), (440, 296), (302, 300), (280, 290), (250, 282), (230, 300),
                         (76, 296), (68, 240), (84, 215), (72, 188)])
CAPSULE = pts((80, 20), 7, [(1262, 482), (1278, 440), (1330, 405), (1400, 348), (1448, 345), (1470, 372),
                            (1450, 425), (1350, 500), (1290, 510)])
PILL = pts((80, 20), 7, [(1415, 440), (1450, 395), (1520, 385), (1570, 420), (1575, 470), (1430, 480)])
CROSS = pts((80, 20), 7, [(1190, 0), (1375, 0), (1375, 72), (1335, 75), (1330, 96), (1245, 96), (1240, 75),
                          (1190, 70)])
a = load(KEY)
mask = cv2.dilate(poly(TEXT).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
mask &= ~poly(CAPSULE) & ~poly(PILL) & ~poly(CROSS)
ys, xs = np.mgrid[0:H, 0:W]
mask &= ~((xs < 102) & (ys >= 60))      # what she sits on
grey = gradient([(30, '#eaeaea'), (40, '#e4e4e5'), (50, '#cdcccf'), (58, '#b4b1b5'), (66, '#9e9a9e'),
                 (75, '#85828a'), (86, '#716f71')])
blue = gradient([(28, '#8c6cf0'), (35, '#7450ec'), (43, '#5a30e8'), (52, '#4a1cd8'), (62, '#3d14ca'),
                 (74, '#2f0fa0'), (86, '#290e8c')])
new = a.copy()
new[mask] = np.where((xs < 169)[..., None], grey, blue)[mask]
# right of the bar's rounded end there is nothing
END = [(258, 30), (263, 34), (273, 41), (279, 50), (280, 60), (277, 70), (275, 80), (268, 86)]
end = np.interp(ys, [y for _, y in END], [x for x, _ in END])
new[mask & (xs > end)] = 0
new[mask & (xs > end-2) & (xs <= end)] = (1, 1, 1, 255)
# an outline for the tools where the lettering used to run into them
tools = ((a[..., 3] > 128) & ~mask).astype(np.uint8)
new[mask & (xs > end) & (cv2.dilate(tools, np.ones((3, 3), np.uint8)) > 0)] = (1, 1, 1, 255)
# the big cross's left arm, the rod and the small pill, which the last character covered
im, d = layer()
d.rectangle(scale([(286, 40), (312, 72.5)]), fill=(1, 1, 1, 255))
d.rectangle(scale([(288, 42), (312, 70.5)]), fill=(108, 255, 162, 255))
d.rectangle(scale([(292, 46), (312, 66.5)]), fill=(198, 252, 150, 255))
d.line(scale([(290, 66), (304, 63.5)]), fill=(1, 1, 1, 255), width=int(10*S))
d.line(scale([(292, 65.7), (304, 63.6)]), fill=(92, 134, 190, 255), width=int(6.5*S))
d.ellipse(scale([(298, 70.5), (310, 82.5)]), fill=(150, 156, 180, 255), outline=(1, 1, 1, 255), width=int(1.6*S))
painted = over(new, im)
arm = mask & (xs >= 284) & (painted[..., 3] > 128) & (painted != new).any(2)
new[arm] = painted[arm]
# the bottom of the tape roll
im, d = layer()
d.ellipse(scale([(101.5, 12), (127.5, 42)]), fill=(150, 190, 235, 255), outline=(1, 1, 1, 255), width=int(2*S))
d.ellipse(scale([(107.5, 13.5), (126, 40.5)]), fill=(76, 132, 212, 255), outline=(40, 70, 120, 255), width=S)
painted = over(new, im)
roll = mask & (ys < 44) & (xs < 130)
new[roll] = painted[roll]
# the scissors' shanks, hidden by the lettering
im, d = layer()
for shank in ([(169, 29), (156, 40), (137, 53), (124.5, 64)], [(176, 34), (164, 43), (152, 53), (146.5, 64)]):
    d.line(scale(shank), fill=(1, 1, 1, 255), width=int(5.5*S), joint='curve')
    d.line(scale(shank), fill=(120, 118, 124, 255), width=int(2.5*S), joint='curve')
painted = over(new, im)
new[mask] = painted[mask]
emit(KEY, a, new)
label(KEY, (92, 34, 71, 32), 'clinic_small', 'Minato')
label(KEY, (161, 29, 133, 47), 'clinic_big', 'Clinic')

# ---- the synthesis workshop: the three discs become one plate in the discs' colours

KEY = 'cg_3626_3626'
a = load(KEY)


def rounded(inset):
    im = Image.new('L', (W*S, H*S))
    ImageDraw.Draw(im).rounded_rectangle([(88+inset)*S, (13+inset)*S, (271-inset)*S, (88-inset)*S],
                                         (28-inset)*S, fill=255)
    return im


ys, xs = np.mgrid[0:H*S, 0:W*S]/S
t = np.clip(((xs-88)*0.35 + (ys-13)*1.6)/(183*0.35 + 75*1.6), 0, 1)
stops = [(0, (248, 218, 104)), (0.3, (246, 150, 76)), (0.65, (244, 62, 78)), (1, (240, 40, 70))]
ramp = np.dstack([np.interp(t, [s for s, _ in stops], [c[i] for _, c in stops]) for i in range(3)])
ramp = Image.fromarray(ramp.round().astype(np.uint8), 'RGB').convert('RGBA')
plate = Image.new('RGBA', (W*S, H*S))
for inset, paint in ((0, (8, 2, 2, 255)), (3, ramp), (8.5, (8, 2, 2, 255)), (10.5, (74, 18, 22, 255))):
    fill = paint if isinstance(paint, Image.Image) else Image.new('RGBA', plate.size, paint)
    plate.paste(fill, (0, 0), rounded(inset))
# the weapons lie in front of the plate
front = [
    [(0, 290), (90, 330), (242, 520), (228, 552), (150, 548), (0, 515)],
    [(0, 505), (70, 515), (300, 610), (392, 655), (392, 720), (300, 720), (0, 580)],
    [(1345, 80), (1425, 100), (1548, 455), (1492, 470), (1352, 175)],
    [(1462, 55), (1610, 55), (1610, 345), (1470, 335), (1452, 200)],
    [(1515, 360), (1610, 360), (1610, 525), (1470, 600), (1438, 565), (1515, 450)],
]
keep = np.zeros((H, W), bool)
for shape in front:
    keep |= poly(pts((60, 0), 7, shape))
new = over(a, plate)
new[keep] = a[keep]
emit(KEY, a, new)
label(KEY, (98, 20, 163, 62), 'synthesis', 'Synthesis|Workshop')

# ---- the army list

ARMIES = [('White Tail', 'grey'), ('Green Seeds', 'green'), ('Blue Sail', 'blue'), ('Orange Nail', 'orange'),
          ('Black Rock', 'black'), ('Purple Mace', 'purple'), ('Zambi Army', 'red')]
KEY = 'fuzzy_104_armyfont'
lines.append(f'{KEY}\t0,0,256,256\tclear\t-\t-\tc\t-')
for i, (name, colour) in enumerate(ARMIES):
    label(KEY, (1, 36*i + 2, 232, 33), f'army_{colour}', name, 'ct')

# ---- the army plates: letters above the bar cleared, the bar under them rebuilt from its clean stretch

# key, name, first emblem column (above the bar), two clean bar columns (left end colour, right end)
PLATES = [
    ('fuzzy_201_enemyname01', 'Zambi Army', 172, 146, 172, 'zambi'),
    ('fuzzy_202_enemyname01', 'White Tail', 181, 193, 188, 'white'),
    ('fuzzy_203_enemyname03', 'Green Seeds', 182, 186, 194, 'green'),
    ('fuzzy_204_enemyname04', 'Blue Sail', 175, 172, 196, 'blue'),
    ('fuzzy_205_enemyname05', 'Orange Nail', 186, 185, 188, 'orange'),
    ('fuzzy_207_enemyname07', 'Purple Mace', 182, 184, 190, 'purple'),
]
for key, name, emblem, left, right, colour in PLATES:
    lines.append(f'{key}\t0,0,{emblem},56\tclear\t-\t-\tc\t-')
    if key == 'fuzzy_202_enemyname01':
        lines.append(f'{key}\t181,40,4,16\tclear\t-\t-\tc\t-')
    lines.append(f'{key}\t0,56,24,20\tclear\t-\t-\tc\t-')
    lines.append(f'{key}\t24,56,1,20\tcopy:{left},56\t-\t-\tc\t-')
    lines.append(f'{key}\t25,56,{right-25},20\trows\t-\t-\tc\t-')
    label(key, (3, 6, emblem-3, 62), f'plate_{colour}', name, 'cb')

(ROOT/'gfx/signs.tsv').write_text(
    '# shop signs and army plates; written by gfx/mk/signs.py\n'
    'key\tclear\thow\tbox\tstyle\talign\ttext\n' + '\n'.join(lines) + '\n', encoding='utf8')
print(len(lines), 'rows')

"""Write gfx/map_station.tsv: the signs of the dungeon map of Shinjuku Station. The two textures are one 1024x1024
picture, so the work is done on the joined picture and split at the seam. A faint grid lies over the whole map: it is
taken off, the lettering is cleaned and redrawn underneath, and it is put back on every changed pixel.

    python -X utf8 gfx/mk/map_station.py
"""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
sys.path.insert(0, str(ROOT/'gfx/mk'))
import gfx
import scenery
from scenery import dilate, emit, load, poly, put, smooth, surface

KEYS = ('minku_207_100_dungeonmap07a', 'minku_207_101_dungeonmap07b')


def grid_lines():
    """The overlay: lines 30 px apart down the picture, about 36.9 px apart across it."""
    mask = np.zeros((1024, 1024), bool)
    for y in range(31, 1000, 30):
        mask[y:y+2] = True
    for k in range(26):
        x = int(48.4 + 36.99*k)
        mask[:, x:x+2] = True
    return mask


def strength(a, grid):
    """Per channel, how much a grid line darkens what is under it."""
    p = a[..., :3].astype(float)
    ratios = []
    for axis, lines in ((1, grid.all(0)), (0, grid.all(1))):
        beside = (np.roll(p, 3, axis) + np.roll(p, -3, axis))/2
        here = lines[None, :] if axis == 1 else lines[:, None]
        pick = here & (beside.sum(2) > 200) & (np.abs(np.roll(p, 3, axis) - np.roll(p, -3, axis)).max(2) < 8)
        ratios.append(np.median(p[pick]/beside[pick], axis=0))
    return np.mean(ratios, 0)


def lum(a):
    return 0.3*a[..., 0] + 0.59*a[..., 1] + 0.11*a[..., 2]


class Map:
    def __init__(self, a):
        self.original = a
        self.grid = grid_lines()
        self.k = strength(a, self.grid)
        self.a = a.copy()
        self.a[..., :3][self.grid] = np.clip(a[..., :3][self.grid]/self.k, 0, 255).round()
        self.flat = self.a.copy()
        self.changed = np.zeros(a.shape[:2], bool)

    def lettered(self, points, yellow=False, rim=1):
        """Dark lettering off a flat sign face (white, or the yellow band): every pixel darker than the face takes
        the colour of a tilted plane through the face's brightest pixels."""
        area = poly(self.a.shape, *points)
        light = lum(self.flat)
        rb = self.flat[..., 0].astype(int) - self.flat[..., 2]
        kind = rb > 50 if yellow else rb < 20
        level = np.percentile(light[area & kind], 70 if yellow else 80)
        # strokes by their contrast with what is beside them, so that the face's shaded rim is left alone
        soft = light.astype(np.float32)
        contrast = cv2.morphologyEx(soft, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) - soft
        # the frame round the face is the dark that goes on beyond the lettering's polygon
        _, parts = cv2.connectedComponents((light < level - 95).astype(np.uint8), connectivity=4)
        outside = np.unique(parts[dilate(area, 4) & ~dilate(area, 3)])
        frame = np.isin(parts, outside[outside > 0])
        ink = dilate(area & ((contrast > 11) | (light < level - 45)) & ~dilate(frame, rim), 1) & dilate(area, 1) & ~frame
        sample = dilate(area, 3) & kind & ~ink & (np.abs(light - level) < 16) & ~self.grid
        surface(self.a, ink, sample, 1, 1)
        self.changed |= ink

    def clean(self, points, mode, grow=2, step=14):
        area = poly(self.a.shape, *points)
        kernel = np.ones((11, 11), np.uint8)
        light = lum(self.flat).astype(np.float32)
        if mode == 'dark':
            ink = cv2.morphologyEx(light, cv2.MORPH_CLOSE, kernel) - light > step
        elif mode == 'light':
            # white letters and the dark shadow under them: whatever is off the plate's colour
            plate = np.median(self.flat[area][:, :3], axis=0)
            ink = np.abs(self.flat[..., :3].astype(float) - plate).max(2) > step*1.6
        else:
            warm = self.flat[..., 0].astype(np.float32) - self.flat[..., 2]
            ink = warm - cv2.morphologyEx(warm, cv2.MORPH_OPEN, np.ones((13, 13), np.uint8)) > step
        ink = dilate(ink & area, grow) & dilate(area, 1)
        rest = dilate(area, 6) & ~ink
        level = np.median(light[area & ~ink] if (area & ~ink).any() else light[rest])
        sample = dilate(area, 4) & ~dilate(ink, 1) & (np.abs(light - level) < 22)
        if mode == 'dark':
            sample &= np.abs(self.flat[..., 0].astype(int) - self.flat[..., 2]
                             - np.median(self.flat[area & ~ink][:, 0].astype(int) - self.flat[area & ~ink][:, 2])) < 30
        smooth(self.a, ink, sample)
        self.changed |= ink

    def panel(self, points):
        """Paint out yellow lettering on a board: a smooth surface through the board's colour, feathered in."""
        area = poly(self.a.shape, *points)
        rb = self.flat[..., 0].astype(int) - self.flat[..., 2]
        light = lum(self.flat)
        near = dilate(area, 25)
        base = np.median(rb[near & (rb < 0)])
        level = np.median(light[area & (rb < base + 8)])
        lettering = dilate(near & (rb > base + 12), 3)
        sample = near & ~lettering & (np.abs(light - level) < 13) & (np.abs(rb - base) < 9) & ~self.grid
        # the board's light frame is solid; lone bright pixels are lettering
        frame = cv2.morphologyEx(((light > level + 20) & (rb < base + 8)).astype(np.uint8), cv2.MORPH_OPEN,
                                 np.ones((3, 3), np.uint8)) > 0
        ink = dilate(area & (rb > base + 10), 4) & dilate(area, 1) & ~dilate(frame, 2)
        soft = dilate(ink, 4)
        bare = self.a.copy()
        smooth(bare, soft, sample)
        grain = np.random.default_rng(1).normal(0, 1.6, soft.shape)
        # feather only where the board goes on, so that nothing fades onto the frame
        mix = cv2.GaussianBlur(ink.astype(np.float32), (0, 0), 1.8)
        mix = np.maximum(mix, ink.astype(np.float32)) * (soft & (ink | (np.abs(light - level) < 22)))
        new = self.a[..., :3]*(1 - mix[..., None]) + (bare[..., :3] + grain[..., None])*mix[..., None]
        self.a[..., :3][soft] = np.clip(new[soft], 0, 255).round()
        self.changed |= mix > 0

    def seam(self, x0, x1, y0, y1):
        """Yellow lettering seen through the map's frame: each column of the frame takes its own colour back."""
        for x in range(x0, x1):
            rb = self.flat[y0:y1, x, 0].astype(int) - self.flat[y0:y1, x, 2]
            warm = dilate((rb > np.percentile(rb, 25) + 9)[:, None], 1)[:, 0]
            ys = np.arange(y0, y1)
            for c in range(3):
                self.a[ys[warm], x, c] = np.interp(ys[warm], ys[~warm], self.flat[ys[~warm], x, c]).round()
            self.changed[ys[warm], x] = True

    def keep(self, x, y, r):
        """Leave a line's colour dot as it was."""
        yy, xx = np.mgrid[:1024, :1024]
        self.changed[(xx-x)**2 + (yy-y)**2 <= r*r] = False

    def strip(self, points):
        """Blank a row of the departure display: it is flat and dark behind the lettering."""
        area = poly(self.a.shape, *points)
        part = self.flat[area][:, :3].astype(float)
        dark = np.median(part[lum(part) <= np.percentile(lum(part), 30)], axis=0)
        ys, xs = np.nonzero(area)
        grain = np.random.default_rng(1).normal(0, 1.6, len(ys))[:, None]
        self.a[ys, xs, :3] = np.clip(dark + grain, 0, 255).round()
        self.changed |= area

    def colour(self, points, mode):
        """The lettering's colour in the original: the mean of the pixels farthest from the plate."""
        part = self.flat[poly(self.a.shape, *points)][:, :3].astype(float)
        light = lum(part)
        if mode == 'dark':
            pick = part[light <= np.percentile(light, 8)]
        elif mode == 'light':
            pick = part[light >= np.percentile(light, 92)]
        else:
            warm = part[:, 0] - part[:, 2]
            pick = part[warm >= np.percentile(warm, 92)]
        return '#%02x%02x%02x' % tuple(int(v) for v in np.median(pick, axis=0).round())

    def line(self, text, start, end, cap, fill, align='c', stretch=1.0, weight=600, shadow=None, xmin=0.7):
        """`start`, `end`: the middle of the capitals at the left and right limit of the line; `cap`: their height."""
        p0, p1 = np.array(start, float), np.array(end, float)
        size = round(cap/gfx.CAP*2)/2
        style = {**gfx.DEFAULT, 'size': size, 'min': size*0.6, 'wdth': 100, 'xmin': xmin, 'weight': weight,
                 'fill': fill, 'shadow': shadow, 'strokes': [[0.2, fill]]}
        scenery.STYLES['_line'] = style
        natural = gfx.width(text, size, style, 100) + 1.5
        room = np.linalg.norm((p1-p0)*[stretch, 1])
        if natural < room:
            spare = (p1-p0)*(1 - natural/room)
            if align == 'l':
                p1 = p1 - spare
            elif align == 'r':
                p0 = p0 + spare
            else:
                p0, p1 = p0 + spare/2, p1 - spare/2
        down = np.array((0, cap*0.85))
        quad = np.array([p0-down, p1-down, p1+down, p0+down])
        x0, y0 = np.floor(quad.min(0)).astype(int) - 8
        x1, y1 = np.ceil(quad.max(0)).astype(int) + 9
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(1024, x1), min(1024, y1)
        part = self.a[y0:y1, x0:x1]
        before = part.copy()
        put(part, text, '_line', quad - (x0, y0), stretch)
        self.changed[y0:y1, x0:x1] |= (part != before).any(2)

    def result(self):
        out = self.original.copy()
        put_back = self.a.copy()
        put_back[..., :3][self.grid] = (self.a[..., :3][self.grid]*self.k).round()
        out[self.changed] = put_back[self.changed]
        return out


# ---- the two station name plates

def station(m):
    for points, start, end in (
            ([(153, 49), (211, 31), (214, 61), (205, 63), (167, 73), (163, 80), (153, 81)], (144, 61), (222, 40)),
            ([(768, 14), (836, 33), (836, 66), (826, 63), (776, 48), (768, 45)], (763, 27), (844, 49))):
        fill = m.colour(points, 'dark')
        m.clean(points, 'dark')
        m.line('Shinjuku Sta.', start, end, 16, fill, stretch=1.35, weight=600)


# ---- platform name signs

def platforms(m):
    def sign(areas, lines, cap, stretch=1.2):
        fill = m.colour(areas[0], 'dark')
        for points in areas:
            m.clean(points, 'dark')
        for text, start, end, align in lines:
            m.line(text, start, end, cap, fill, align, stretch)

    sign([[(327, 119), (379, 128), (379, 147), (362, 144), (327, 137)]],
         [('Hatsudai', (326, 129), (379, 139), 'c')], 13.5)
    sign([[(636, 111), (689, 124), (687, 143), (636, 131)]],
         [('Sanchome', (635, 123), (690, 135), 'c')], 12.5)
    # two destinations on a narrow face: one line each, the first to the left, the second to the right
    sign([[(278, 267), (307, 248), (323, 234), (324, 255), (302, 270), (279, 287)]],
         [('Shibuya', (280, 265), (318, 245), 'l'), ('Ikebukuro', (281, 279), (324, 256), 'r')], 10.5)
    sign([[(517, 206), (570, 194), (570, 214), (517, 224)]],
         [('Yoyogi', (519, 204), (570, 195), 'l'), ('Okubo', (519, 218), (570, 209), 'r')], 11)
    sign([[(590, 284), (617, 288), (644, 297), (644, 323), (617, 316), (590, 304)]],
         [('Yoyogi', (592, 295), (643, 306), 'l'), ('Shin-Okubo', (592, 309), (644, 320), 'r')], 10.5)
    sign([[(174, 351), (211, 343), (211, 356), (174, 364)]],
         [('Yotsuya', (174.5, 348.5), (211, 341.5), 'l'), ('Nakano', (174.5, 360), (211, 353), 'r')], 8.5)
    sign([[(729, 483), (749, 473), (778, 458), (778, 480), (756, 492), (731, 508), (729, 505)]],
         [('Sanchome', (731, 491), (775, 469), 'l'), ('Minami', (732, 505), (776, 483), 'r')], 10.5)
    sign([[(444, 550), (461, 539), (491, 522), (492, 545), (446, 573)]],
         [('Sasazuka', (444, 562), (494, 537), 'c')], 14, 1.25)
    sign([[(280, 712), (305, 717), (311, 709), (326.5, 712), (326.5, 736), (310, 733), (310, 725), (280, 720)]],
         [('Yoyogi', (282, 708), (324, 717), 'l'), ('Tocho-mae', (281.5, 721), (323.5, 729.5), 'r')], 10)


# ---- direction signs

def directions(m):
    def cut(points, yellow=False, rim=1):
        fill = m.colour(points, 'dark')
        m.lettered(points, yellow, rim)
        return fill

    def band(points):
        """The word on the yellow band."""
        return cut(points, True)

    # transfer (right)
    ink = band([(141.5, 221), (166, 218), (166, 236), (141.5, 239)])
    m.line('Transfer', (138.5, 229.5), (169, 225.5), 10, ink, stretch=1.5, weight=700)
    cut([(168.5, 215), (207.5, 210.5), (207.5, 232.5), (182, 235.5), (181, 229), (168, 230)])
    m.line('Saikyo', (168, 223), (206, 218.5), 9, ink, 'r', 1.15)
    m.line('Sobu', (168, 234.5), (206, 230), 9, ink, 'r', 1.15)
    # gates (left)
    ink = band([(446.5, 314), (468, 312), (468, 328), (446.5, 330)])
    m.line('Gates', (443.5, 322), (471.5, 319.5), 10, ink, stretch=1.25, weight=700)
    cut([(472, 304), (511, 300), (512, 308.5), (502, 310), (502, 325), (473, 329)])
    m.line('Shinjuku Line', (469.5, 310.5), (512, 306), 7, ink, 'r', 1.3)
    m.line('Chuo', (473, 317.5), (503, 314.5), 7, ink, 'r', 1.15)
    m.line('Shonan', (473, 325), (503, 322), 7, ink, 'r', 1.15)
    # west exit (right)
    ink = band([(406, 349), (425, 351), (425, 366), (406, 364)])
    m.line('West', (404.5, 353), (427.5, 355.5), 7.5, ink, stretch=1.2, weight=700)
    m.line('Exit', (404.5, 362.5), (427.5, 365), 7.5, ink, stretch=1.2, weight=700)
    cut([(369, 342), (403, 346), (403, 349), (396, 351), (396, 366), (369, 361)])
    m.line('Shinjuku Line', (367.5, 345), (405, 349.5), 6.5, ink, 'r', 1.4)
    m.line('Marunouchi', (367.5, 352.5), (396, 356), 6.5, ink, 'r', 1.4)
    m.line('Oedo', (367.5, 359.8), (396, 363.3), 6.5, ink, 'r', 1.2)
    # gates (right)
    ink = band([(788, 376), (813, 378), (813, 394), (788, 392)])
    m.line('Gates', (787, 383.5), (817, 386), 10, ink, stretch=1.25, weight=700)
    cut([(740, 364), (785, 368), (783, 374), (775, 375), (775, 396), (740, 390)])
    m.line('Shinjuku Line', (739, 369.5), (785, 375), 7, ink, 'r', 1.3)
    m.line('Marunouchi', (738, 377), (775, 381.5), 7, ink, 'r', 1.3)
    m.line('Subway', (738, 385.5), (775, 390), 7, ink, 'r', 1.15)
    # east exit (up)
    ink = band([(283, 639), (305, 637), (305, 654), (283, 656)])
    m.line('East', (281.5, 643), (307, 640.5), 8, ink, stretch=1.2, weight=700)
    m.line('Exit', (281.5, 653.5), (307, 651), 8, ink, stretch=1.2, weight=700)
    # its first line all but touches the frame
    cut([(312, 630.5), (357, 626), (357, 636), (344, 636.5), (344, 652), (312, 655.5)], rim=0)
    m.line('Chuo Line', (310, 637), (355, 631.5), 7.5, ink, 'r', 1.2)
    m.line('West', (310, 645.5), (343.5, 641.5), 7.5, ink, 'r', 1.2)
    m.line('East', (310, 653.5), (343.5, 649.5), 7.5, ink, 'r', 1.2)
    for x, y, r in ((507.8, 313, 3.8), (507.8, 322.5, 3.8), (400.7, 354.5, 3.3), (400.7, 362, 3.3),
                    (781.7, 381, 4.2), (781.7, 390, 4.2), (352, 640.5, 4.3), (352, 649.5, 4.3)):
        m.keep(x, y, r)


# ---- departure boards

def departures(m):
    def led(points, start, end):
        fill = m.colour(points, 'warm')
        m.strip(points)
        m.line('Local', start, end, 8.5, fill, 'r', 1.15, 700)

    led([(85.5, 313), (121, 311.5), (121, 322.5), (85.5, 325)], (86, 318.8), (120, 316.6))
    led([(85.5, 329.5), (121, 326), (121, 337), (85.5, 341.5)], (86, 335.3), (120, 331.6))
    led([(751.5, 250), (788, 249), (788, 260), (751.5, 261.5)], (752, 255.8), (787, 254.6))
    led([(751.5, 266), (788, 263), (788, 274), (751.5, 277)], (752, 271.5), (787, 268.8))
    for points, text, start, end in (
            ([(87, 303), (120, 303), (120, 312), (87, 313)], 'Shonan', (87, 308.5), (120, 308)),
            ([(752.5, 241), (788, 241), (788, 249), (752.5, 250)], 'Yamanote', (755, 245), (789, 245.5))):
        fill = m.colour(points, 'light')
        m.clean(points, 'light', 1, 14)
        m.line(text, start, end, 7.5, fill, 'l', 1.2)


# ---- the green gate signs

def gates(m):
    shade = [0.8, 1.0, '#1e3c2cc0', 0.3]

    def sign(points, lines, cap, stretch):
        fill = m.colour(points, 'light')
        m.clean(points, 'light', 2, 16)
        for text, start, end in lines:
            m.line(text, start, end, cap, fill, 'l', stretch, 700, shade)

    sign([(166, 466), (208, 453), (210, 476), (169, 487)], [('Chuo', (168.5, 480), (209, 470))], 13, 1.1)
    sign([(425, 741), (471, 750), (478, 757), (478, 787), (425, 775)],
         [('Yamanote', (427, 749), (476, 759)), ('Sobu', (427, 760), (476, 770.5)),
          ('Saikyo', (427, 771), (476, 782))], 9, 1.2)
    sign([(801, 675), (843, 655), (852, 670), (853, 686), (807, 707), (801, 700)],
         [('Keio', (803, 684), (849, 668)), ('Shonan', (803, 697.5), (851, 681))], 10.5, 1.15)


# ---- the brown direction boards

def boards(m):
    # every line has its English beside it: only the Japanese column goes
    for points in ([(942, 296), (1000, 301), (1000, 362), (942, 355)],
                   [(128, 792), (194.5, 782), (194.5, 839), (131, 848), (130, 836), (127, 834)],
                   [(797, 911), (890, 921), (874, 977), (798, 971)]):
        m.panel(points)
    # the end of the upper column shows through the map's frame
    m.seam(1001, 1012, 297, 358)
    # the board cut off at the left edge: its English is off the picture, so the column is translated
    area = [(42, 386), (106, 377), (106, 431), (42, 444)]
    fill = m.colour(area, 'warm')
    m.panel(area)
    for n, text in enumerate(['Tocho-mae', 'Kokyun Bldg.', 'Tombolo Bldg.', 'Event Space', 'Mitsuboshi Dept.']):
        y = 390.5 + 11.7*n
        m.line(text, (43.5, y), (105, y - 8.2), 7.5, fill, 'l', 1.15)


def main():
    loaded = [load(key) for key in KEYS]
    m = Map(np.vstack([a for _, a in loaded]))
    for job in (station, platforms, directions, departures, gates, boards):
        job(m)
    a = m.result()
    for n, (blob, _) in enumerate(loaded):
        print(f'colour {gfx.art2.encode(blob, a[512*n:512*(n+1)])[1]:.0f} away from the palette')
    out =['# Shinjuku Station map signs; written by gfx/mk/map_station.py (change that, not this file)',
           'key\tclear\thow\tbox\tstyle\talign\ttext']
    for n, (key, (blob, _)) in enumerate(zip(KEYS, loaded)):
        out += emit(key, blob, a[512*n:512*(n+1)])
    (ROOT/'gfx/map_station.tsv').write_text('\n'.join(out)+'\n', encoding='utf8', newline='\n')
    print(len(out)-2, 'rows; grid strength', m.k.round(3))


if __name__ == '__main__':
    main()

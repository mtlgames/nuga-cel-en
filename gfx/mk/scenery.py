"""Write gfx/scenery.tsv: clean the lettering off the painted signs, draw the English onto each sign's slant or curve
(styles in gfx/scenery.json, drawn by tools/gfx.py's lettering) and emit every changed pixel as fill rows.

    python -X utf8 gfx/mk/scenery.py
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
import art2
import gfx

STYLES = gfx.styles('scenery')
S = 4       # design and output supersampling


def load(key):
    blob = (art2.JP/f'{key}.art2').read_bytes()
    return blob, art2.rgba(blob).copy()


def poly(shape, *points):
    mask = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(mask, [np.round(np.array(points)*16).astype(np.int32)], 255, cv2.LINE_8, 4)
    return mask > 0


def disc(shape, x, y, r):
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    return (xx-x)**2 + (yy-y)**2 <= r*r


def dilate(mask, r):
    if not r:
        return mask
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
    return cv2.dilate(mask.astype(np.uint8), kernel) > 0


def inpaint(a, mask, radius=4):
    a[..., :3][mask] = cv2.inpaint(a[..., :3].copy(), mask.astype(np.uint8)*255, radius, cv2.INPAINT_TELEA)[mask]


def surface(a, mask, sample, dx=3, dy=2):
    """Fill `mask` with a polynomial surface fitted to the `sample` pixels (smooth gradients)."""
    def terms(ys, xs):
        u, v = xs/256-1, ys/256-1
        return np.stack([u**i * v**j for i in range(dx+1) for j in range(dy+1)], 1)
    ys, xs = np.nonzero(sample)
    fit = np.linalg.lstsq(terms(ys, xs), a[ys, xs, :3].astype(float), rcond=None)[0]
    ys, xs = np.nonzero(mask)
    a[ys, xs, :3] = np.clip(terms(ys, xs) @ fit, 0, 255).round()


def slanted_gradient(a, mask, stops, slant, y0):
    """Fill `mask` with colours running sideways: `stops` are (x at row y0, colour), the bands lean by `slant`."""
    ys, xs = np.nonzero(mask)
    at = xs + slant*(ys - y0)
    grain = np.random.default_rng(1).normal(0, 2.5, len(ys))
    for i in range(3):
        level = np.interp(at, [x for x, _ in stops], [gfx.color(c)[i] for _, c in stops])
        a[ys, xs, i] = np.clip(level + grain, 0, 255).round()


# the clinic's wall panel, read between and above the letters of the original
WALL = [(115, '#9182ed'), (145, '#a69bee'), (185, '#aea6fb'), (225, '#cac4f8'), (262, '#e0dafa'), (300, '#d4e2f2'),
        (330, '#c7e5e8'), (362, '#d8ecc8'), (382, '#ebedac'), (398, '#ecd7a9'), (412, '#e5a9aa')]


def smooth(a, mask, sample):
    """Fill `mask` with the weighted mean of the nearby `sample` pixels: the narrowest blur that reaches some."""
    weight = sample.astype(np.float32)
    colour = a[..., :3].astype(np.float32)*weight[..., None]
    left = mask.copy()
    for sigma in (3, 6, 12, 24, 48):
        total = cv2.GaussianBlur(weight, (0, 0), sigma)
        here = left & ((total > 0.12) if sigma < 48 else (total > 0))
        mean = cv2.GaussianBlur(colour, (0, 0), sigma)/np.maximum(total, 1e-6)[..., None]
        a[..., :3][here] = mean[here].round().clip(0, 255)
        left &= ~here
    # soften the steps between the blur widths
    blurred = cv2.GaussianBlur(a[..., :3].copy(), (0, 0), 1.5)
    a[..., :3][mask] = blurred[mask]


def put(a, text, style, quad, stretch=1.0, sag=(0, 0), only=None, fill=None, noise=0):
    """Draw `text` into `quad` (top left, top right, bottom right, bottom left of the text in texture pixels).
    stretch: how much the game widens the texture. sag: how far the middle of the top and of the bottom line hangs
    below the corners. only: mask of the pixels the lettering may cover (the rest is in front of it)."""
    st = dict(STYLES[style])
    if fill:
        st['fill'] = fill
    q = np.array(quad, float)
    shown = q * [stretch, 1]
    w = round((np.linalg.norm(shown[1]-shown[0]) + np.linalg.norm(shown[2]-shown[3]))/2)
    h = round((np.linalg.norm(shown[3]-shown[0]) + np.linalg.norm(shown[2]-shown[1]))/2)
    size, wdth, xscale = gfx.fit(text, w, h, st)
    big = {**st, 'size': size*S, 'strokes': [[s[0]*S, *s[1:]] for s in st['strokes']]}
    if st['shadow']:
        dx, dy, shade, *blur = st['shadow']
        big['shadow'] = [dx*S, dy*S, shade, *[b*S for b in blur]]
    layer, (x, y) = gfx.lettering(text, (0, 0, w*S, h*S), big, 'c', (size*S, wdth, xscale))
    design = Image.new('RGBA', (w*S, h*S))
    design.alpha_composite(layer.crop((max(0, -x), max(0, -y), layer.width, layer.height)), (max(0, x), max(0, y)))
    d = np.asarray(design, float)/255
    d[..., :3] *= d[..., 3:]
    H, W = a.shape[:2]
    to_design = cv2.getPerspectiveTransform(q.astype(np.float32),
                                            np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]))
    ys, xs = (np.mgrid[:H*S, :W*S] + 0.5)/S
    def uv(yy):
        p = to_design @ np.stack([xs.ravel(), yy.ravel(), np.ones(xs.size)])
        return (p[0]/p[2]).reshape(xs.shape), (p[1]/p[2]).reshape(xs.shape)
    u, v = uv(ys)
    for _ in range(3):
        hang = (sag[0] + (sag[1]-sag[0])*np.clip(v, 0, 1)) * np.clip(4*u*(1-u), 0, 1)
        u, v = uv(ys - hang)
    # far outside the quad the homography can fold back onto it
    near = (xs > q[:, 0].min()-4) & (xs < q[:, 0].max()+4) & (ys > q[:, 1].min()-4) & (ys < q[:, 1].max()+max(sag)+4)
    u = np.where(near, u, -1)
    out = cv2.remap(d.astype(np.float32), (u*w*S - 0.5).astype(np.float32), (v*h*S - 0.5).astype(np.float32),
                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    out = out.reshape(H, S, W, S, 4).mean((1, 3))
    if noise:
        grain = np.random.default_rng(1).uniform(1-noise, 1, (H, W))
        out *= grain[..., None]
    if only is not None:
        out *= only[..., None]
    alpha = out[..., 3:]
    base = a.astype(float)/255
    under = base[..., 3:]
    total = alpha + under*(1-alpha)
    rgb = out[..., :3] + base[..., :3]*under*(1-alpha)
    changed = alpha[..., 0] > 0.004
    a[changed] = (np.dstack([rgb/np.maximum(total, 1e-6), total])[changed]*255).round().clip(0, 255)


def rectangles(mask):
    """Runs of the mask, runs below one another joined."""
    done, open_ = [], {}
    for y in range(mask.shape[0]+1):
        runs = set()
        if y < mask.shape[0]:
            edges = np.flatnonzero(np.diff(np.concatenate(([0], mask[y].astype(np.int8), [0]))))
            runs = {(int(a), int(b-a)) for a, b in zip(edges[::2], edges[1::2])}
        for run in list(open_):
            if run not in runs:
                top = open_.pop(run)
                done.append((run[0], top, run[1], y-top))
        for run in runs:
            open_.setdefault(run, y)
    return sorted(done, key=lambda r: (r[1], r[0]))


def emit(key, blob, a):
    before = art2.rgba(blob)
    after = art2.rgba(art2.encode(blob, a)[0])
    changed = (before != after).any(2)
    rows = []
    for colour in np.unique(after[changed], axis=0):
        rects = rectangles(changed & (after == colour).all(2))
        rows.append('\t'.join([key, ';'.join(','.join(map(str, r)) for r in rects),
                               'fill:#%02x%02x%02x%02x' % tuple(colour), '-', '-', 'c', '-']))
    return rows


def chans(a):
    return [a[..., i].astype(int) for i in range(3)]


# ---- event backgrounds (512x448 shown at 640x448)

WIDE = 1.25


def piyoko(a):
    r, g, b = chans(a)
    letters = poly(a.shape, (0, 296), (22, 298), (108, 330), (135, 340), (150, 366), (178, 398), (192, 415),
                   (192, 436), (170, 448), (150, 444), (120, 428), (95, 412), (60, 405), (0, 372))
    ducks = disc(a.shape, 196.5, 386.5, 20) | disc(a.shape, 219.5, 413, 12.5)
    ink = ((np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) > 75) | (g < 180)) & letters & ~ducks
    ink = dilate(ink, 4) & dilate(letters, 1) & ~ducks
    smooth(a, ink, dilate(letters, 8) & ~ink & ~dilate(ducks, 3) & (g > 190))
    flag = poly(a.shape, (280, 376), (298, 383), (276, 448), (248, 448), (260, 420))
    ink = dilate(flag & ((r - b > 55) | (g < 190)) & ~poly(a.shape, (244, 420), (262, 420), (250, 448), (244, 448)), 2) & flag
    smooth(a, ink, flag & ~ink)
    put(a, 'Piyoko', 'piyo_big', [(8, 306), (104, 345), (91, 391), (-3, 352)], WIDE)
    put(a, 'Manju', 'piyo_small', [(106, 357), (176, 385), (166, 418), (96, 390)], WIDE)
    # down the banner at the right, cut off by the screen
    top, down = np.array((285.5, 383.0)), np.array((-0.33, 0.944))
    up = np.array((0.944, 0.33))*9
    end = top + down*64
    put(a, 'Piyoko', 'piyo_flag', [top+up, end+up, end-up, top-up], WIDE)


def master(a):
    r, g, b = chans(a)
    area = poly(a.shape, (353, 212), (367, 212), (371, 253), (359, 253))
    pink = dilate(area & (r > g - 4) & (r > 95), 2) & area
    inpaint(a, pink, 3)
    # turned clockwise: reads downwards along the same line as the Japanese
    put(a, 'Master', 'chalk', [(368, 214), (371, 253), (357, 254), (354, 215)], WIDE, noise=0.25)


def banner(a):
    r, g, b = chans(a)
    light = ((r+g+b > 450)).astype(np.uint8)
    light &= poly(a.shape, (140, 90), (364, 90), (336, 190), (170, 190)).astype(np.uint8)
    _, labels = cv2.connectedComponents(light, connectivity=4)
    cloth = (labels == labels[140, 165]).astype(np.uint8)
    outer, _ = cv2.findContours(cloth, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cloth = cv2.drawContours(np.zeros(cloth.shape, np.uint8), outer, -1, 1, -1) > 0
    inner = cv2.erode(cloth.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    ink = dilate((r+g+b < 560) & inner, 3) & cv2.erode(cloth.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    surface(a, ink, inner & ~dilate(ink, 1) & (r+g+b > 640), 4, 3)
    put(a, 'World|Domination', 'banner', [(159, 104), (344, 104), (327, 165), (180, 165)], WIDE, sag=(19, 10))


def health(a):
    r, g, b = chans(a)
    wall = poly(a.shape, (96, 142), (135, 147), (200, 164), (256, 168), (320, 164), (380, 150), (420, 140), (398, 253),
                (300, 258), (200, 258), (122, 250))
    white = (r > 236) & (g > 232) & (b > 215)
    yellow = (r > 232) & (g > 200) & (b < 172)       # the letters' outline; the wall's own yellow is paler
    # lettering: bright blobs of the wall (the lamp arm's white is fenced off by its black outline)
    bright = ((white | yellow) & wall).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(bright, connectivity=4)
    arm = poly(a.shape, (103, 228), (104, 195), (115, 170), (122, 155), (134, 159), (158, 175), (156, 182), (140, 172),
               (128, 176), (122, 185), (123, 212), (128, 262), (118, 262))
    head = poly(a.shape, (152.5, 184), (160, 174), (174, 171), (183, 179), (185, 192), (179.5, 205), (167.5, 212),
                (162.5, 210), (161, 200), (152.5, 192))
    arm |= cv2.erode(head.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    letters = np.zeros(wall.shape, bool)
    for i in range(1, n):
        blob = labels == i
        if stats[i, cv2.CC_STAT_AREA] > 25 and (blob & arm).sum() < 0.5*blob.sum() and stats[i, cv2.CC_STAT_LEFT] < 392:
            letters |= blob
    dark = (r + g + b < 360) | ((b - r > 95) & (r < 110))
    front = dilate(dark, 1) | arm
    grow = dilate(letters, 4) & wall & ~front
    # the wall and everything on it, not the machines: what is reachable from the letters without crossing an outline
    open_ = (wall & ~front).astype(np.uint8)
    _, reach = cv2.connectedComponents(open_, connectivity=4)
    ids = np.unique(reach[grow])
    behind = np.isin(reach, ids[ids > 0])
    # the paint's soft halo next to the outlines goes too
    grow |= dilate(grow, 3) & (yellow | white) & wall & ~dark & ~arm
    sample = behind & wall & ~dilate(grow, 2) & ~dilate(front, 2) & ~yellow
    slanted_gradient(a, grow, WALL, slant=0.45, y0=200)
    put(a, 'Health First', 'health', [(183, 170), (391, 170), (391, 221), (183, 221)], WIDE, sag=(5, 5), only=behind | grow)


def cotton(a):
    r, g, b = chans(a)
    area = poly(a.shape, (440, 421), (512, 440), (512, 452), (436, 452))
    ink = dilate(area & (r + g + b < 200), 2) & poly(a.shape, (440, 421), (512, 440), (512, 452), (438, 452))
    inpaint(a, ink, 5)
    put(a, 'Cotton Candy', 'cotton', [(446, 423), (545, 449), (540, 469), (441, 443)], WIDE)


# the big road sign: points in cg_3314 and where the other pictures have them
POINTS = {'3314': [(163, 30.6), (99, 38), (170.6, 70), (127, 57.5)],
          '3315': [(156, 208), (97.4, 183), (149, 247), (113.6, 213.6)],
          '3340': [(155.5, 13), (85, 22), (162.5, 56), (115, 43)]}


def road_sign(a, which, boxes):
    """`boxes`: the two Japanese names as polygons in this picture."""
    move = np.linalg.lstsq(np.c_[POINTS['3314'], np.ones(4)], np.array(POINTS[which], float), rcond=None)[0]
    at = lambda quad: np.c_[quad, np.ones(len(quad))] @ move
    r, g, b = chans(a)
    lum = 0.3*r + 0.59*g + 0.11*b
    arrow = tuple(np.round(at([(160.5, 52)])[0]).astype(int))
    colour = np.median(a[arrow[1]-1:arrow[1]+2, arrow[0]-1:arrow[0]+2, :3].reshape(-1, 3), axis=0)
    for box in boxes:
        area = poly(a.shape, *box)
        floor = np.percentile(lum[area], 35)
        top = 0.3*colour[0] + 0.59*colour[1] + 0.11*colour[2]
        ink = dilate(area & (lum > floor + (top-floor)*0.2), 1) & area
        inpaint(a, ink, 3)
    fill = '#%02x%02x%02x' % tuple(int(c) for c in colour)
    put(a, 'Harajuku', 'road', at([(107.5, 22), (153, 29.3), (151, 41.3), (105.5, 34)]), WIDE, fill=fill)
    nudge = (1.4, 0) if which == '3340' else (0, 0)     # the night picture's sign is a little narrower there
    put(a, 'Some|where', 'road', at([(88.5, 43.5), (111, 47.2), (108, 65), (85.5, 61.3)]) + nudge, WIDE, fill=fill)


def drive_sign(a, quad, inner, fill='#e8e6f4'):
    r, g, b = chans(a)
    area = poly(a.shape, *inner)
    ink = dilate(area & (r + g + b > (r[area] + g[area] + b[area]).mean() + 45), 1) & area
    inpaint(a, ink, 3)
    put(a, 'Drive Safe~', 'drive', quad, WIDE, fill=fill)


def cut_drive_sign(a, fill):
    # only the left end of the sign is on screen
    tl, bl = np.array((484.8, 140.0)), np.array((495.5, 165.0))
    along = np.array((0.87, -0.49))*96
    q = [tl, tl+along, bl+along, bl]
    inner = [(488, 141.5), (512, 129), (512, 154), (497, 162.5)]
    drive_sign(a, q, inner, fill)


ROAD_3314 = [[(123, 24), (150, 28), (148, 42), (122, 38)], [(88, 41), (108, 45), (105, 57), (86, 53)]]


def day(a):
    road_sign(a, '3314', ROAD_3314)
    cut_drive_sign(a, '#e8e6f4')


def sepia(a):
    road_sign(a, '3314', ROAD_3314)
    c = np.median(a[30:40, 162:165, :3].reshape(-1, 3), axis=0)
    cut_drive_sign(a, '#%02x%02x%02x' % tuple(int(v) for v in c))


def ruined(a):
    road_sign(a, '3315', [[(122, 184), (131, 184), (147, 201), (144, 211), (136, 208), (121, 193)],
                          [(84, 182), (93, 181), (100, 199), (92, 201), (84, 190)]])
    tl, bl = np.array((451.5, 223.0)), np.array((468.0, 240.5))
    along = np.array((53.0, -76.0))*1.12
    drive_sign(a, [tl, tl+along, bl+along, bl],
               [(456, 223), (505, 152), (512, 149), (512, 180), (468, 237)])
    # the red light
    r, g, b = chans(a)
    lamp = disc(a.shape, 475.8, 149.3, 8.2)
    inpaint(a, lamp & dilate((g > 45) & lamp, 1), 3)
    put(a, '!', 'danger', [(470.5, 139.5), (484.5, 143.5), (480.5, 159), (466.5, 155)], WIDE)


def night(a):
    road_sign(a, '3340', [[(112, 9), (141, 12), (139, 25), (110, 21)], [(75, 27), (93, 30), (90, 41), (74, 38)]])
    cotton(a)


# ---- battle stages

def tower(a):
    r, g, b = chans(a)
    area = poly(a.shape, (18, 348.5), (74, 348.5), (74, 366.3), (18, 366.3))
    ink = dilate(area & (g > 125), 2) & poly(a.shape, (16, 348), (76, 348), (76, 367), (16, 367))
    inpaint(a, ink, 4)
    put(a, 'Minato Tower', 'tower', [(8, 348), (84, 348), (84, 366), (8, 366)])


def crest(a):
    r, g, b = chans(a)
    area = poly(a.shape, (227, 192), (244, 192), (247, 198), (247, 216), (242, 223), (230, 223), (224, 216), (224, 198))
    inpaint(a, dilate(area & (r < 105), 1) & area, 3)
    put(a, 'MOE', 'moe', [(224, 196), (249, 196), (249, 218), (224, 218)])


def turned(x0, y0, x1, y1):
    """Quad for text that reads downwards."""
    return [(x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def motorway(a):
    source = a.copy()
    r, g, b = chans(source)

    def clean(x0, y0, x1, y1, ink):
        area = np.zeros(a.shape[:2], bool)
        area[y0:y1, x0:x1] = True
        inpaint(a, dilate(area & ink, 1) & area, 3)

    clean(75, 63, 94, 153, (r < 170) | (b - r > 40))      # blue on white
    clean(54, 64, 74, 86, r > 70)                         # next
    clean(36, 85, 66, 137, r > 70)                        # Harajuku
    clean(72, 167, 89, 199, r > 90)                       # Shinjuku
    clean(39, 180, 66, 199, r > 90)                       # exit
    # the display of the amber board is flat dark grey
    part = a[73:187, 105:121]
    lit = (part[..., 0].astype(int) - part[..., 2] > 8) | (part[..., 0] > 90)
    part[..., :3] = np.median(part[~lit][:, :3], axis=0)
    put(a, 'Shuto Ultra-Expressway', 'way_blue', turned(76, 63, 93, 153))
    put(a, 'Next:', 'way_white', turned(56, 64, 72, 86))
    put(a, 'Harajuku', 'way_white', turned(42, 85, 66, 138))
    put(a, 'Shinjuku', 'way_white', turned(73, 169, 87, 197))
    put(a, 'Exit', 'way_white', turned(46, 182, 63, 196))
    put(a, 'Jam to Minato Tower: 10 KM', 'amber', turned(104, 75, 119, 188))


def amber_boards(a):
    r, g, b = chans(a)
    for x0, y0, x1, y1 in ((11, 12, 117, 29), (5, 46, 125, 63)):
        area = np.zeros(a.shape[:2], bool)
        area[y0:y1, x0:x1] = True
        # flat in each row: the display shades from top to bottom only
        ink = dilate(area & (r - b > 12), 2) & area
        good = [y for y in range(y0, y1) if (area[y] & ~ink[y]).sum() > 8]
        line = np.array([np.median(a[y, area[y] & ~ink[y], :3], axis=0) for y in good])
        for y in range(y0, y1):
            a[y, ink[y], :3] = [np.interp(y, good, line[:, i]) for i in range(3)]
    put(a, 'Jam to Minato Tower: 10 KM', 'amber', [(11, 12), (116, 12), (116, 29), (11, 29)])
    put(a, 'Jam to Minato Tower: 10 KM', 'amber', [(9, 46), (121, 46), (121, 63), (9, 63)])


def rusty(a):
    r, g, b = chans(a)
    lum = (30*r + 59*g + 11*b)/100
    local = cv2.blur(lum.astype(np.float32), (11, 11))
    area = np.zeros(a.shape[:2], bool)
    area[160:179, 8:84] = True
    # the light letters and the dark shadow under them
    ink = dilate(area & (lum > local + 14), 2) & area
    inpaint(a, ink, 4)
    put(a, 'Close to You', 'rusty_small', [(10, 153), (68, 153), (68, 164), (10, 164)])
    put(a, 'Bunkyo Shops', 'rusty', [(8, 164), (86, 164), (86, 180), (8, 180)])


def jewel(a):
    # the dome-shaped green plate over the door: everything inside its rim is lettering or flat green
    inside = poly(a.shape, (99, 152.6), (99.5, 148), (102.5, 143.5), (107, 140.5), (115, 137.6), (133, 137.6),
                  (140, 140.5), (145.5, 144), (149, 148.5), (149.5, 152.6))
    ys, xs = np.nonzero(inside)
    dark, light = np.array(gfx.color('#637131')[:3]), np.array(gfx.color('#77903a')[:3])
    mix = np.clip((ys - 138)/6, 0, 1)[:, None]
    grain = np.random.default_rng(1).normal(0, 4, len(ys))[:, None]
    a[ys, xs, :3] = np.clip(dark + (light - dark)*mix + grain, 0, 255).round()
    put(a, 'Jewel', 'jewel', [(101, 138), (148, 138), (148, 153), (101, 153)])


JOBS = {'cg_3203_3203': piyoko, 'cg_3301_3301': master, 'cg_3308_3308': banner, 'cg_3314_3314': day,
        'cg_3315_3315': ruined, 'cg_3319_3319': health, 'cg_3329_3329': sepia, 'cg_3340_3340': night,
        'model_1_101_testtx2': tower, 'model_13_100_testtx2': tower, 'model_5_104_d': crest,
        'model_7_101_k': motorway, 'model_7_104_Zganban': amber_boards, 'model_8_109_d': jewel,
        'model_9_103_bh1jq': rusty}


def main():
    out = ['# painted signs; written by gfx/mk/scenery.py (change that, not this file)',
           'key\tclear\thow\tbox\tstyle\talign\ttext']
    for key, job in JOBS.items():
        blob, a = load(key)
        job(a)
        out += emit(key, blob, a)
    (ROOT/'gfx/scenery.tsv').write_text('\n'.join(out)+'\n', encoding='utf8', newline='\n')
    print(len(out)-2, 'rows')


if __name__ == '__main__':
    main()

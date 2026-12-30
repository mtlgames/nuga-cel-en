"""Writes gfx/system.tsv. Background repairs that gfx.py has no `how` for (radial orbs, periodic
paper, emblem art under the old letters) are computed here and emitted as fill: rows, one per colour.

    python -X utf8 gfx/mk/system.py
"""
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
import art2  # noqa: E402
import gallery  # noqa: E402

OUT = []
S = 4


def load(key):
    return art2.rgba((art2.JP/f'{key}.art2').read_bytes()).copy()


def row(key, clear='-', how='keep', box='-', style='-', align='c', text='-'):
    OUT.append('\t'.join([key, clear, how, box, style, align, text]))


def note(text):
    OUT.append(f'# {text}')


def emit(key, source, target):
    """fill: rows that turn source into target."""
    changed = (source != target).any(2) & ~((source[..., 3] == 0) & (target[..., 3] == 0))
    colors = defaultdict(list)
    open_runs = {}
    for y in range(source.shape[0] + 1):
        runs = {}
        if y < source.shape[0]:
            xs = np.nonzero(changed[y])[0]
            i = 0
            while i < len(xs):
                x0 = xs[i]
                c = tuple(int(v) for v in target[y, x0])
                if c[3] == 0:
                    c = (0, 0, 0, 0)
                j = i
                while j+1 < len(xs) and xs[j+1] == xs[j]+1 and tuple(int(v) for v in target[y, xs[j+1]]) == c:
                    j += 1
                runs[(int(x0), int(xs[j]-x0+1), c)] = True
                i = j+1
        for k in list(open_runs):
            if k not in runs:
                x, w, c = k
                colors[c].append(f'{x},{open_runs[k]},{w},{y-open_runs.pop(k)}')
        for k in runs:
            open_runs.setdefault(k, y)
    for c, rects in colors.items():
        row(key, ';'.join(rects), 'fill:#%02x%02x%02x%02x' % c)


def poly(shape, points):
    """Anti-aliased polygon coverage 0..1."""
    h, w = shape[:2]
    m = Image.new('L', (w*S, h*S))
    ImageDraw.Draw(m).polygon([(x*S, y*S) for x, y in points], fill=255)
    return np.asarray(m.resize((w, h), Image.BOX), float)/255


def ellipse(shape, cx, cy, rx, ry):
    h, w = shape[:2]
    m = Image.new('L', (w*S, h*S))
    ImageDraw.Draw(m).ellipse([(cx-rx)*S, (cy-ry)*S, (cx+rx)*S, (cy+ry)*S], fill=255)
    return np.asarray(m.resize((w, h), Image.BOX), float)/255


def rgb(text):
    return np.array([int(text[i:i+2], 16) for i in (1, 3, 5)] + [255], float)


def over(img, cover, color):
    """Composite a colour (or an image) over img with coverage, straight alpha."""
    top = rgb(color) if isinstance(color, str) else color.astype(float)
    a = img.astype(float)
    ta = cover*(top[..., 3]/255)
    ba = a[..., 3]/255
    out_a = ta + ba*(1-ta)
    num = top[..., :3]*ta[..., None] + a[..., :3]*(ba*(1-ta))[..., None]
    col = np.where(out_a[..., None] > 0, num/np.maximum(out_a[..., None], 1e-6), 0)
    res = np.dstack([col, out_a*255]).round().clip(0, 255).astype(np.uint8)
    img[...] = np.where((cover > 0)[..., None], res, img)


def disc(n):
    y, x = np.mgrid[-n:n+1, -n:n+1]
    return (x*x + y*y <= n*n + n).astype(np.uint8)


def near(img, color, tol):
    return (np.abs(img[..., :3].astype(int) - rgb(color)[:3].astype(int)).max(2) <= tol) & (img[..., 3] > 150)


def region(shape, x, y, w, h):
    m = np.zeros(shape[:2], bool)
    m[y:y+h, x:x+w] = True
    return m


# ---------------------------------------------------------------- watermark 戦闘編成
def back01():
    k = 'minku_7_back01'
    # the gingham repeats every 101 px (three periods) along a row
    for x, w, sx in ((245, 101, 144), (346, 101, 144), (447, 63, 144)):
        row(k, f'{x},336,{w},100', f'copy:{sx},336')
    row(k, box='240,336,268,104', style='watermark', align='c', text='Battle|Formation')


# ---------------------------------------------------------------- formation bars
BARS = [('green', '#03e961', '#157713', 'Explore!'), ('red', '#fe6726', '#7c0268', 'Invade!'),
        ('blue', '#14c4ee', '#233277', 'Defend!'), ('purple', '#e603c4', '#562390', 'Showdown!')]


def formationbar():
    k = 'minku_110_101_formationbar'
    src = load(k)
    t = src.copy()
    for n, (name, light, dark, text) in enumerate(BARS):
        y = 56*n
        # the bar from the clean stretch between the label and the city
        t[y:y+56, 6:112] = src[y:y+56, 112:218]
        over(t, ellipse(t.shape, 60, y+46.5, 43, 9), dark)
        over(t, ellipse(t.shape, 60, y+46, 41, 7.2), light)
    emit(k, src, t)
    for n, (name, light, dark, text) in enumerate(BARS):
        # a dungeon's name starts 104 px into the bar; a ward's name is short and starts later
        x, w = (13, 94) if name == 'green' else (4, 122)
        row(k, box=f'{x},{56*n+9},{w},44', style=f'bar_{name}', align='c', text=text)


# ---------------------------------------------------------------- roulette
def roulette02():
    k = 'minku_124_101_roulette02'
    src = load(k)
    t = src.copy()
    # orbs: find each disc, repaint the lettering from the colour of its ring at the same radius
    band = src[160:206]
    solid = (band[..., 3] > 128).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(solid)
    orbs = sorted((s for s in stats[1:] if s[4] > 600), key=lambda s: s[0])
    assert len(orbs) == 5, [tuple(s) for s in orbs]
    yy, xx = np.mgrid[0:src.shape[0], 0:src.shape[1]]
    texts = ['Atk', 'Def', 'Mag', 'Res', 'Spd']
    for n, (x, y, w, h, _) in enumerate(orbs):
        cy = y + 160 + h/2 - 0.5
        cx = x + w/2 - 0.5
        radius = h/2
        if n == 3:      # the wide 魔防 halo sticks out of its disc
            cx = x + w/2 - 0.5
        r = np.hypot(xx-cx, yy-cy)
        inside = r <= radius + 0.3
        hsv_v = src[..., :3].astype(float) @ [0.3, 0.59, 0.11]
        # the whole face, the two glints kept
        glint = (src[..., :3].min(2) > 222) & (np.abs(yy-cy) > 10)
        core = (r < radius-2.4) & ~glint
        # profile: median colour of the clean pixels (above and below the letters) per radius
        clean = inside & (src[..., 3] > 200) & ((np.abs(yy-cy) > 11) | (r > radius-2.6)) & (hsv_v > 60)
        clean &= np.abs(xx-cx) < 9 if n == 3 else True
        prof = []
        for i in range(int(radius)+2):
            ring = clean & (np.abs(r-i) <= 0.6)
            prof.append(np.median(src[ring].astype(float), 0) if ring.sum() > 2 else None)
        # inner radii are all under the letters: take the innermost clean one, a little lighter
        first = next(i for i in range(8, len(prof)) if prof[i] is not None)
        prof = [prof[first] if p is None and i < first else p for i, p in enumerate(prof)]
        last = next(p for p in reversed(prof) if p is not None)
        prof = np.array([last if p is None else p for p in prof])
        paint = np.dstack([np.interp(r, range(len(prof)), prof[:, c]) for c in range(4)]).round().astype(np.uint8)
        t[core] = paint[core]
        if n == 3:
            box = region(src.shape, int(cx-27), int(cy-20), 55, 41)
            out = box & (r > radius-0.5)
            t[out] = 0
            over(t, np.clip(radius+0.5-r, 0, 1)*(box & (r > radius-3)), prof[int(radius)-1].round())
            ring = box & (r > radius-4.5) & (r <= radius-1.8) & (np.abs(yy-cy) <= 12)
            t[ring] = paint[ring]
        row_box = f'{int(round(cx))-18},{int(round(cy))-10},36,20'
        OUT_LABELS.append((k, row_box, texts[n]))
    emit(k, src, t)
    for kk, box, text in OUT_LABELS:
        row(kk, box=box, style='orb', text=text)
    row(k, '147,84,94,24', 'clear', '140,84,108,24', 'roulette_button', 'c', 'Start!!')
    row(k, '147,116,94,24', 'clear', '140,116,108,24', 'roulette_button', 'c', 'Stop!!')
    row(k, '2,210,142,30', 'clear', '4,212,138,25', 'roulette_button', 'c', 'Stat Up')


OUT_LABELS = []


def roulette03():
    k = 'minku_124_102_roulette03'
    for clear, box, align, text in (('0,0,44,44', '0,1,44,42', 'c', 'Atk'), ('44,0,44,44', '44,1,44,42', 'c', 'Def'),
                                    ('88,0,44,44', '88,1,44,42', 'c', 'Mag'), ('132,0,88,44', '133,1,86,42', 'c', 'Res'),
                                    ('0,44,44,44', '0,45,44,42', 'c', 'Spd')):
        row(k, clear, 'clear', box, 'roulette_piece', align, text)
    row(k, '44,44,44,44', 'clear')
    row(k, '88,44,44,44', 'clear', '90,45,42,42', 'roulette_piece', 'r', 'U')
    row(k, '132,44,44,44', 'clear', '132,45,43,42', 'roulette_piece', 'l', 'p!')


# ---------------------------------------------------------------- options
def optionback():
    k = 'minku_130_100_optionback'
    row(k, '205,65,110,35', 'ink', '200,64,120,36', 'opt_title', 'c', 'Options')
    row(k, '43,109,101,27', 'copy:300,109', '42,110,102,26', 'opt_pink', 'c', 'Text Speed')
    row(k, '60,146,66,27', 'copy:317,146', '42,147,102,26', 'opt_yellow', 'c', 'Vibration')
    row(k, '43,186,101,28', 'copy:300,186', '42,187,102,26', 'opt_blue', 'c', 'Sound')


def optionicon():
    k = 'minku_130_101_optionicon'
    src = load(k)
    # 小 / 大 at the ends of the eleven volume sliders, one per 40 px row
    for n in range(11):
        row(k, f'5,{10+40*n},24,31', 'clear', f'2,{15+40*n-n//3},29,22', 'opt_end', 'c', 'Min')
        row(k, f'236,{1+40*n},32,45', 'clear', f'236,{9+40*n-n//4},36,26', 'opt_end_big', 'c', 'Max')
    row(k, '298,13,78,29', 'fill:#73dad8', '294,12,86,31', 'opt_button', 'c', 'Reset')
    row(k, '428,17,55,27', 'fill:#f07578', '424,16,63,29', 'opt_button_red', 'c', 'OK')
    values = [('Slow', 282, 56), ('Normal', 282, 56), ('Fast', 282, 56), ('On', 282, 37), ('Off', 282, 37),
              ('Stereo', 282, 76), ('Mono', 282, 76)]
    ink = (src[..., 3] > 40) & region(src.shape, 280, 98, 90, 146)
    rows_ = ink[:, :].any(1)
    note(f'option values: rows with ink {int(rows_.sum())}')
    for n, (text, x, w) in enumerate(values):
        y = 101 + 20*n
        row(k, f'280,{y},84,{20 if n < 6 else 22}', 'clear', f'{x-1},{y},{max(w, 58)},19', 'opt_value', 'l', text)


# ---------------------------------------------------------------- gallery
def galleryparts():
    k = 'minku_131_101_galleryparts'
    for name, color, y, top, text, w in (('gal_orange', '#f1501b', 25, 18, 'Costume', 158),
                                         ('gal_blue', '#54a0ec', 105, 100, 'CGs', 100),
                                         ('gal_green', '#16c670', 185, 178, 'Endings', 164)):
        row(k, f'76,{top},{w},{y-top}', 'clear')
        row(k, f'76,{y},{w},{40 if name != "gal_orange" else 42}', f'fill:{color}', f'76,{top+1},190,{y+39-top}',
            name, 'l', text)
    row(k, '50,250,128,27', 'fill:#91fbae', '45,247,138,35', 'gal_small_green', 'c', 'Endings')
    row(k, '270,250,100,27', 'fill:#bbd9f7', '266,247,108,35', 'gal_small_blue', 'c', 'CGs')


def gallerynumber():
    k = 'minku_131_102_gallerynumber'
    row(k, '6,416,142,62', 'clear', '4,416,148,62', 'completion', 'c', 'Completion!!')


def galleryback():
    k = 'minku_131_103_galleryback'
    src = load(k)
    shape = src.shape
    mask = np.zeros(shape[:2], bool)
    mask |= poly(shape, [(44, 56), (52, 30), (78, 8), (92, 16), (108, 36), (126, 42), (126, 58), (112, 70), (100, 72),
                         (86, 96), (74, 100), (60, 86), (46, 66)]) > 0
    mask |= poly(shape, [(104, 78), (118, 78), (136, 90), (146, 108), (162, 106), (174, 130), (168, 140), (190, 140),
                         (212, 168), (208, 186), (202, 198), (240, 224), (236, 234), (224, 232), (196, 204),
                         (176, 202), (162, 184), (164, 170), (142, 172), (128, 160), (130, 140), (118, 130),
                         (98, 126), (96, 118)]) > 0
    mask |= poly(shape, [(214, 206), (222, 201), (250, 229), (249, 238), (240, 240), (214, 214)]) > 0
    mask =cv2.dilate(mask.astype(np.uint8), disc(2)).astype(bool)
    emit(k, src, gallery.rebuild(src, mask))
    row(k, box='18,93,248,74', style='gallery_mark', text='Gallery')


# ---------------------------------------------------------------- game over, save, load
def gameover():
    k = 'minku_553_102_gameover01c'
    row(k, '26,22,460,84', 'clear', '28,20,456,88', 'gameover', 'c', 'Game Over~')


def memory():
    k = 'memory_1_100_obj'
    row(k, '1,305,112,48', 'clear', '4,305,112,47', 'save', 'l', 'Save')
    row(k, '1,353,112,47', 'clear', '4,353,112,47', 'load', 'l', 'Load')


# ---------------------------------------------------------------- status notebook
def backwindow02():
    k = 'fuzzy_112_backwindow02'
    src = load(k)
    t = src.copy()
    # banner: everything that is not flat banner green inside the title area
    # the outline stays as drawn (it bulges around the letters), the inside becomes flat board again
    yy, xx = np.mgrid[0:src.shape[0], 0:src.shape[1]]
    solid = (src[..., 3] > 128).astype(np.uint8)
    title = region(src.shape, 258, 150, 138, 52) & ((xx < 368) | (yy >= 158 + (xx-345)*0.14 + 3))
    inner = cv2.erode(solid, disc(3)).astype(bool) & title
    t[inner] = rgb('#326246').astype(np.uint8)
    t[inner & ~cv2.erode(solid, disc(4)).astype(bool)] = (113, 158, 135, 255)
    # the bumps the old letters made in the top edge, straightened
    for x in range(266, 366):
        top = int(round(155 + max(0, x-302)*0.07))
        t[146:top, x] = 0
        t[top:top+4, x] = [(175, 226, 217, 255), (87, 135, 109, 255), (50, 98, 70, 255), (50, 98, 70, 255)]
        t[top+4:164, x] = (50, 98, 70, 255)
    # 日 after the number
    t[204:226, 366:390] = src[204:226, 340:364]
    # paper: letters (near black or near white) replaced from whole stripe periods to the right
    # paper: stripes every 30 px (taken from the clean columns 300..360) plus the slow shading along x,
    # measured on rows that are empty paper all the way
    period = 30
    clean_rows = [r for a, b in ((277, 281), (318, 323), (360, 365)) for r in range(a, b)]
    pred = src.copy().astype(float)
    for x in range(140, 300):
        sx = x + period*int(np.ceil((300-x)/period))
        shade = np.median(src[clean_rows, x, :3].astype(float) - src[clean_rows, sx, :3], 0)
        pred[244:356, x, :3] = src[244:356, sx, :3] + shade
    pred = pred.round().clip(0, 255).astype(np.uint8)
    r_, g_, b_ = (src[..., i].astype(int) for i in range(3))
    art = (r_ > g_ + 30) | ((b_ > r_ + 12) & (xx < 182))  # flag; stick man and the notebook's spine
    for x, y, w, h in ((170, 244, 78, 28), (150, 282, 124, 31), (183, 324, 58, 31)):
        part = region(src.shape, x, y, w, h)
        text = part & ~art & (np.abs(src[..., :3].astype(int) - pred[..., :3]).max(2) > 9)
        text = cv2.dilate(text.astype(np.uint8), disc(1)).astype(bool) & part & ~art
        t[text] = pred[text]
    # 区 after the number
    t[290:315, 366:392] = src[290:315, 336:362]
    emit(k, src, t)
    row(k, box='266,157,128,38', style='days', text='Days Passed')
    row(k, box='170,246,100,25', style='note', align='l', text='Ace')
    row(k, box='151,283,150,27', style='note', align='l', text='Wards Held')
    row(k, box='182,326,100,27', style='note', align='l', text='Income')


# ---------------------------------------------------------------- name entry
def names():
    k = 'fuzzy_113_backwindow03'
    row(k, '126,21,265,37', 'fill:#e5e1df', '110,22,296,34', 'name_title', 'c', 'Enter the hero’s name')
    row(k, '94,64,29,28', 'fill:#e5e1df', '89,67,34,23', 'name_field', 'c', 'Last')
    row(k, '266,64,30,28', 'fill:#e5e1df', '262,67,36,23', 'name_field', 'c', 'First')
    k = 'fuzzy_116_backwindow06'
    row(k, '126,21,265,37', 'fill:#e5e1df', '104,22,308,34', 'name_title', 'c', 'Enter the character’s name')
    row(k, '122,64,28,28', 'fill:#e5e1df', '105,67,46,23', 'name_field', 'r', 'Name')


# ---------------------------------------------------------------- Red Lance board
def backwindow05():
    k = 'fuzzy_115_backwindow05'
    src = load(k)
    t = src.copy()
    lum = src[..., :3].astype(float) @ [0.3, 0.59, 0.11]

    # banner letters: the board again above the underline bar, the bar's own bands below
    gone = poly(src.shape, [(186, 47), (214, 47), (214, 58), (345, 58), (347, 97), (186, 97)]) > 0
    a = src[..., :3].copy()
    rest = cv2.inpaint(a, cv2.dilate(gone.astype(np.uint8), disc(1)), 5, cv2.INPAINT_TELEA)
    t[..., :3][gone] = rest[gone]
    bar_col = 181
    for x in range(184, 338):
        t[93:113, x] = src[93:113, bar_col]
    # the bar's rounded end, over what is left of the last letter
    t[98:107, 338:341] = src[98:107, bar_col:bar_col+1]
    # 月 and 日 of the chalk date, and the two faint chalk notes
    for x, y, w, h in ((376, 74, 17, 15), (376, 102, 17, 14), (270, 41, 88, 22), (136, 118, 36, 28)):
        part = region(src.shape, x, y, w, h)
        ref = cv2.medianBlur(src[..., :3].copy(), 11)
        far = part & (np.abs(src[..., :3].astype(int) - ref.astype(int)).max(2) > 3)
        far = cv2.dilate(far.astype(np.uint8), disc(2)) & part.astype(np.uint8)
        fixed = cv2.inpaint(src[..., :3].copy(), far, 4, cv2.INPAINT_TELEA)
        t[..., :3][far.astype(bool)] = fixed[far.astype(bool)]
    del lum
    emit(k, src, t)
    row(k, box='180,48,166,54', style='army', align='c', text='Red Lance')
    row(k, box='376,73,17,18', style='chalk_date', text='/')
    row(k, box='262,42,96,22', style='chalk_red', text='We won’t lose!!')
    row(k, box='128,118,48,20', style='chalk_faint', text='We can!')


# ---------------------------------------------------------------- battle
def battle():
    k = 'taka_10_101_battleattack'
    row(k, '2,470,32,19', 'clear', '2,470,33,19', 'hit', 'c', 'Hit')
    k = 'taka_10_102_battlebar02'
    row(k, '124,146,93,32', 'clear', '122,148,94,28', 'levelup', 'c', 'Level Up')


# ---------------------------------------------------------------- results
def old_blob(src, halo, box):
    """The old lettering: its halo colour, holes filled, outline included."""
    x, y, w, h = box
    part = region(src.shape, x, y, w, h)
    m = (near(src, halo, 14) & part).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, disc(4))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(labels, [i for i in range(1, count) if stats[i, 4] > 300]).astype(np.uint8)
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    full = np.zeros_like(m)
    cv2.drawContours(full, contours, -1, 1, -1)
    return cv2.dilate(full, disc(4)).astype(bool)


EDGE = '#532d04'


def shape(img, points, fill, outline=EDGE, width=3.0, grad=None):
    """A filled, outlined polygon in the emblem's manner."""
    h, w = img.shape[:2]
    core = poly(img.shape, points)
    wide = (core > 0.5).astype(np.uint8)
    if width:
        big = Image.new('L', (w*S, h*S))
        d = ImageDraw.Draw(big)
        pts = [(x*S, y*S) for x, y in points]
        d.polygon(pts, fill=255)
        d.line(pts + pts[:2], fill=255, width=int(width*2*S), joint='curve')
        over(img, np.asarray(big.resize((w, h), Image.BOX), float)/255, outline)
    del wide
    if grad:
        y0, y1, a, b = grad
        k = np.clip((np.arange(h)-y0)/(y1-y0), 0, 1)[:, None]
        col = rgb(a)[None]*(1-k) + rgb(b)[None]*k
        over(img, core, np.broadcast_to(col[:, None], (h, w, 4)).copy())
    else:
        over(img, core, fill)


def star_art(a):
    outer = [(127, 50), (147, 100), (206, 108), (168, 143), (181, 204), (128, 171), (76, 204), (88, 143),
             (49, 108), (108, 100)]
    shape(a, outer, '#ffc93e', grad=(70, 200, '#ff9a26', '#ffd656'), width=3.4)
    inner = [(127, 68), (141, 110), (186, 115), (154, 143), (166, 188), (128, 162), (90, 188), (101, 143),
             (68, 115), (114, 110)]
    shape(a, inner, '#fffd9c', grad=(70, 190, '#ffee40', '#fffd9c'), width=0)


def flame_art(a):
    # the shield under the dragon: red rim, orange field, the sword's blade down to its guard
    shape(a, [(48, 76), (120, 74), (186, 80), (204, 96), (206, 112),(188, 132), (172, 150), (150, 174),
              (108, 160), (80, 138), (62, 122)], '#ff2a08', width=3)
    shape(a, [(58, 82), (120, 80), (180, 84), (196, 104),(176, 122), (158, 142), (136, 158), (112, 146),
              (86, 130), (70, 116)], '#fb8a34', width=0, grad=(95, 155, '#fb8a34', '#f6a066'))
    # the dragon's neck runs on across the field: a flame curl in the rim colour
    shape(a, [(84, 100), (112, 95), (140, 97), (160, 104), (176, 100), (170, 110), (152, 112), (134, 104),
              (108, 102)], '#ff2a08', width=0)
    shape(a, [(104, 112), (122, 104),(168, 170), (150, 182)], '#ff2a08', width=3)
    shape(a, [(110, 114), (118, 110), (162, 172), (154, 178)], '#f9a86c', width=0)


def sword_art(a):
    for flip in (False, True):
        def m(points):
            return [(248-x, y) if flip else (x, y) for x, y in points]
        # one blade from the upper tip to the hilt, as in the visible ends
        shape(a, m([(69, 64), (89, 71), (172, 171), (156, 185), (73, 85)]), '#35c99b',
              grad=(64, 180, '#14c896', '#c8f2e4'), width=3)
        shape(a, m([(76, 74), (80, 72), (166, 176), (163, 178)]), '#35403c', width=0)


def puddle_art(a):
    # the three blades, from each crossguard down into the water
    for (x0, y0), (x1, y1) in (((64, 93), (97, 160)), ((96, 86), (96, 160)), ((191, 89), (170, 160))):
        shape(a, [(x0-5, y0), (x0+5, y0), (x1+5, y1), (x1-5, y1)], '#9a90ee', width=2.6,
              grad=(90, 160, '#a89af4', '#3a5ab8'))
        shape(a, [(x0-0.8, y0), (x0+0.8, y0), (x1+0.8, y1), (x1-0.8, y1)], '#4a3a70', width=0)
    shape(a, [(58, 170), (68, 158), (104, 148), (158, 146), (198, 140), (202, 156), (207, 170), (190, 180),
              (104, 182), (70, 178)], '#8cc4fa', grad=(146, 182, '#2a6ee0', '#9fd0fe'), width=2.6)


def skull_art(a):
    shape(a, [(66, 80), (90, 62), (126, 55), (164, 62), (188, 80), (184, 102), (164, 116), (160, 146), (132, 156),
              (100, 148), (92, 116), (70, 104)], '#e59ae4', outline='#532d04', width=3)
    for pts in ([(56, 138), (70, 134), (198, 182), (192, 196), (178, 196), (54, 152)],
                [(198, 138), (184, 134), (56, 182), (62, 196), (76, 196), (200, 152)]):
        shape(a, pts, '#eab4ee', width=3)


RESULTS = [
    ('taka_20_result01', '#fffe7f', (50, 85, 160, 75), star_art, 'result1', 'Total|Victory', '26,66,204,116'),
    ('taka_21_result02', '#ffb3bf', (50, 85, 160, 90), flame_art, 'result2', 'Victory', '28,89,200,82'),
    ('taka_22_result03', '#e3ffbc', (10, 85, 236, 80), sword_art, 'result3', 'Draw', '14,84,228,88'),
    ('taka_23_result04', '#a9dafe', (55, 90, 155, 80), puddle_art, 'result4', 'Defeat', '36,93,186,80'),
    ('taka_24_result05', '#ea91a8', (45, 80, 165, 90), skull_art, 'result5', 'Crushing|Defeat', '24,68,208,116'),
]


def results():
    for key, halo, box, art, style, text, place in RESULTS:
        src = load(key)
        blob = old_blob(src, halo, box)
        if art is puddle_art:
            # the small sword stands in front of the old letters
            blob &= poly(src.shape, [(142, 152), (156, 156), (152, 167), (157, 174), (152, 181), (147, 177),
                                     (142, 193), (128, 192), (136, 173), (129, 168), (133, 161), (143, 165)]) < 0.5
            blob |= region(src.shape, 157, 104, 5, 16)    # a stray end of the old outline
        if art is flame_art:
            blob[:-2] |= blob[2:] & (np.arange(blob.shape[0]-2) < 100)[:, None]
            blob |= region(src.shape, 160, 161, 10, 7)    # a stray end of the old outline
        t = src.copy()
        t[blob] = 0
        drawn = np.zeros_like(src)
        art(drawn)
        t[blob] = drawn[blob]
        emit(key, src, t)
        row(key, box=place, style=style, text=text)


for job in (back01, formationbar, roulette02, roulette03, optionback, optionicon, galleryparts, gallerynumber,
            galleryback, gameover, memory, backwindow02, names, backwindow05, battle, results):
    job()

head = '# written by gfx/mk/system.py\nkey\tclear\thow\tbox\tstyle\talign\ttext\n'
(ROOT/'gfx/system.tsv').write_text(head + '\n'.join(OUT) + '\n', encoding='utf8')
print(len(OUT), 'rows')

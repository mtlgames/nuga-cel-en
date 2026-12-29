"""Redraw the Japanese labels in the game's textures from gfx/<group>.tsv.

    python -X utf8 tools/gfx.py GROUP ..          draw; gfx/out/<group>/<key>.png, plus work/gfx/<group>_cmp*.png
    python -X utf8 tools/gfx.py GROUP --key KEY   only that texture (a glob works); --zoom N for the comparison
    python -X utf8 tools/gfx.py --check           every group draws, every texture in gfx/todo.tsv is done

The comparison sheet shows Japanese left, English right, both as the game's palette shows them.

gfx/<group>.tsv, one label per row, tab separated, # starts a comment:

    key   clear        how    box         style   align  text
    ...   x,y,w,h      clear  x,y,w,h     name    c      Label

clear  rectangle holding the whole Japanese label, `-` for none; several joined by `;`
how    what goes there: clear = transparent; rows = blend from the left edge to the right edge of the rectangle, row by
       row (bars, plates); cols = blend from top to bottom; cv = inpaint the rectangle; ink = inpaint only pixels far
       from the `rows` blend; copy:x,y = the same-sized patch at x,y; fill:#rrggbb[aa] = flat colour; keep = nothing;
       lift:#rrggbb[,#rrggbb][+N][=#fill] = only the lettering: pixels near these colours and all they enclose (name the
       outermost outline), grown by N (1), are inpainted or set to the fill; the artwork between letters stays;
       shared:GLOB = the plate shared by all textures whose key matches: per pixel the median of those that show no
       lettering (dark, with a 6 px outline) there
box    where the English goes, `-` for the clear rectangle. Must stay inside the cell (docs/gfx_cells.tsv)
style  a name in gfx/styles.json or gfx/<group>.json; `name*0.8` scales its size; `-` with text `-` only clears
align  l, c or r, then optional t or b: `lt`
text   `|` is a line break

A style: size (px per em), min (smallest size allowed), wdth (75..100, the font's own width axis), xmin (narrowest
squeeze, 1 = none), weight (300..700), fill (colour, or a list from top to bottom), strokes ([[px, colour, blur], ..]
from the inside out), shadow [dx, dy, colour, blur], shear, rot (degrees), flip (mirrored left to
right, after rot: for textures the game shows mirrored), tracking, line (line height / size),
cap (size of the first letter of each word relative to the rest), same (all labels of this style in one texture share
the smallest size).
"""
import argparse
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from fnmatch import fnmatch
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageFont

import art2

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT/'gfx'
FONT = ROOT/'fonts/Fredoka.ttf'
SUPER = 4
DEFAULT = dict(size=20, min=9, wdth=100, xmin=0.8, weight=600, fill='#000', strokes=[], shadow=None, shear=0, rot=0, flip=False,
               tracking=0, line=1.05, cap=1, same=False, dx=0, dy=0)
CAP = 0.7       # height of a capital per em
HOWS = ('clear', 'rows', 'cols', 'cv', 'ink', 'keep')


class Bad(Exception):
    pass


def color(text):
    return ImageColor.getcolor(text, 'RGBA')


def rect(text):
    try:
        x, y, w, h = map(int, text.split(','))
    except ValueError:
        raise Bad(f'not a rectangle: {text!r}') from None
    return x, y, w, h


def styles(group):
    out = {}
    for path in (GFX/'styles.json', GFX/f'{group}.json'):
        if path.exists():
            for name, style in json.loads(path.read_text(encoding='utf8')).items():
                base = out[style['like']] if 'like' in style else DEFAULT
                unknown = set(style) - set(DEFAULT) - {'like'}
                if unknown:
                    raise Bad(f'{path.name} {name}: unknown {unknown}')
                out[name] = {**base, **{k: v for k, v in style.items() if k != 'like'}}
    return out


def rows(group):
    out = []
    for n, line in enumerate((GFX/f'{group}.tsv').read_text(encoding='utf8').splitlines(), 1):
        if not line or line.startswith(('#', 'key\t')):
            continue
        cells = line.split('\t')
        if len(cells) != 7:
            raise Bad(f'{group}.tsv:{n}: {len(cells)} columns, not 7')
        out.append((n, *cells))
    return out


# ---- text

@lru_cache(None)
def font(size, weight, wdth):
    f = ImageFont.truetype(str(FONT), size)
    f.set_variation_by_axes([weight, wdth])
    return f


def runs(line, cap):
    """Split so the first letter of each word can be larger."""
    if cap == 1:
        return [(line, 1)]
    out = []
    for word in re.split(r'( )', line):
        if word:
            out += [(word[0], cap), (word[1:], 1)] if word != ' ' and len(word) > 1 else [(word, 1)]
    return out


def width(line, size, st, wdth):
    total = 0
    for text, k in runs(line, st['cap']):
        total += font(round(size*k*SUPER), st['weight'], wdth).getlength(text) + st['tracking']*SUPER*len(text)
    return total/SUPER - st['tracking']


def edge(st):
    return sum(s[0] for s in st['strokes'])


def fit(text, w, h, st):
    """(size, wdth, xscale) that fits the box, outline included."""
    lines = text.split('|')
    size = st['size']
    while size >= st['min']:
        tall = size*(CAP*st['cap'] + st['line']*(len(lines)-1)) + 2*edge(st)
        room = w - 2*edge(st) - abs(st['shear'])*size*CAP
        for wdth in range(st['wdth'], 74, -5):
            need = max(width(line, size, st, wdth) for line in lines)
            if need <= room and tall <= h + 1:
                return size, wdth, 1.0
        if need*st['xmin'] <= room and tall <= h + 1:
            return size, wdth, room/need
        size -= 0.5
    raise Bad(f'does not fit {w}x{h} at {st["min"]} px: {text!r}')


def ink(text, size, wdth, xscale, st, align):
    """Text mask at SUPER scale with a margin, and the margin."""
    lines = text.split('|')
    pad = round((edge(st)+6)*SUPER) + round(size*SUPER)
    widths = [width(line, size, st, wdth)*SUPER for line in lines]
    big = round(max(widths))
    step = size*st['line']*SUPER
    capital = size*CAP*st['cap']*SUPER
    mask = Image.new('L', (big+2*pad, round(capital+step*(len(lines)-1))+2*pad))
    draw = ImageDraw.Draw(mask)
    for n, (line, w) in enumerate(zip(lines, widths)):
        x = pad + {'l': 0, 'c': (big-w)/2, 'r': big-w}[align]
        y = pad + capital + n*step
        for part, k in runs(line, st['cap']):
            f = font(round(size*k*SUPER), st['weight'], wdth)
            if st['tracking']:
                for char in part:
                    draw.text((x, y), char, font=f, fill=255, anchor='ls')
                    x += f.getlength(char) + st['tracking']*SUPER
            else:
                draw.text((x, y), part, font=f, fill=255, anchor='ls')
                x += f.getlength(part)
    if xscale != 1:
        inner = mask.crop((pad, 0, pad+big, mask.height)).resize((max(1, round(big*xscale)), mask.height), Image.LANCZOS)
        mask = Image.new('L', (inner.width+2*pad, mask.height))
        mask.paste(inner, (pad, 0))
    if st['shear']:
        k = st['shear']
        base = pad + capital
        mask = mask.transform(mask.size, Image.AFFINE, (1, k, -k*(base-capital/2), 0, 1, 0), Image.BICUBIC)
    return mask, pad


def grow(mask, px):
    """Dilate by a disc of px (at SUPER scale), smooth edge."""
    r = px*SUPER
    if r <= 0:
        return mask
    import cv2
    n = int(np.ceil(r))
    y, x = np.mgrid[-n:n+1, -n:n+1]
    kernel = (x*x + y*y <= r*r).astype(np.uint8)
    return Image.fromarray(cv2.dilate(np.array(mask), kernel))


def paint(size, mask, fill, top, bottom):
    """RGBA layer of `fill` (colour or top-to-bottom list) through the mask."""
    if isinstance(fill, str):
        layer = Image.new('RGBA', size, color(fill))
    else:
        stops = np.array([color(c) for c in fill], float)
        at = np.clip((np.arange(size[1])-top)/max(1, bottom-top), 0, 1)*(len(stops)-1)
        column = np.stack([np.interp(at, range(len(stops)), stops[:, i]) for i in range(4)], 1)
        layer = Image.fromarray(np.broadcast_to(column[:, None], (size[1], size[0], 4)).astype(np.uint8).copy(), 'RGBA')
    layer.putalpha(ImageChops.multiply(layer.getchannel('A'), mask))
    return layer


def lettering(text, box, st, align, fitted):
    """RGBA layer of the size of the box plus margins, and its top left corner."""
    x, y, w, h = box
    size, wdth, xscale = fitted
    mask, pad = ink(text, size, wdth, xscale, st, align[0])
    top, bottom = pad, mask.height-pad
    layer = Image.new('RGBA', mask.size)
    grown, strokes, total = mask, [], 0
    for px, stroke, *blur in st['strokes']:
        total += px
        grown = grow(mask, total)
        if blur:
            grown = grown.filter(ImageFilter.GaussianBlur(blur[0]*SUPER))
        strokes.append(paint(mask.size, grown, stroke, top, bottom))
    if st['shadow']:
        dx, dy, shade, *blur = st['shadow']
        cast = ImageChops.offset(grown, round(dx*SUPER), round(dy*SUPER))
        if blur:
            cast = cast.filter(ImageFilter.GaussianBlur(blur[0]*SUPER))
        layer.alpha_composite(paint(mask.size, cast, shade, top, bottom))
    for stroke in reversed(strokes):
        layer.alpha_composite(stroke)
    layer.alpha_composite(paint(mask.size, mask, st['fill'], top, bottom))
    if st['rot']:
        layer = layer.rotate(st['rot'], Image.BICUBIC)
    if st['flip']:
        layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
    # place the ink, outline included, in the box
    e = edge(st)*SUPER
    inner_w, inner_h = layer.width-2*pad + 2*e, layer.height-2*pad + 2*e
    left = {'l': 0, 'c': (w*SUPER-inner_w)/2, 'r': w*SUPER-inner_w}[align[0]]
    vertical = align[1:] or 'm'
    down = {'t': 0, 'm': (h*SUPER-inner_h)/2, 'b': h*SUPER-inner_h}[vertical]
    ox = (x+st['dx'])*SUPER + left - (pad-e)
    oy = (y+st['dy'])*SUPER + down - (pad-e)
    # onto the pixel grid
    gx, gy = int(ox//SUPER), int(oy//SUPER)
    canvas = Image.new('RGBA', ((layer.width//SUPER+2)*SUPER, (layer.height//SUPER+2)*SUPER))
    canvas.paste(layer, (round(ox-gx*SUPER), round(oy-gy*SUPER)))
    a = np.asarray(canvas, float)
    a[..., :3] *= a[..., 3:]/255
    a = a.reshape(canvas.height//SUPER, SUPER, canvas.width//SUPER, SUPER, 4).mean((1, 3))
    a[..., :3] = np.where(a[..., 3:] > 0, a[..., :3]*255/np.maximum(a[..., 3:], 1e-6), 0)
    return Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA'), (gx, gy)


# ---- background

def blend(a, x, y, w, h, axis):
    """Premultiplied blend between the lines just outside the rectangle."""
    p = a.astype(float)
    p[..., :3] *= p[..., 3:]/255
    H, W = a.shape[:2]
    if axis == 'rows':
        first, last = p[y:y+h, max(0, x-1)], p[y:y+h, min(W-1, x+w)]
        t = ((np.arange(w)+1)/(w+1))[None, :, None]
        out = first[:, None]*(1-t) + last[:, None]*t
    else:
        first, last = p[max(0, y-1), x:x+w], p[min(H-1, y+h), x:x+w]
        t = ((np.arange(h)+1)/(h+1))[:, None, None]
        out = first[None]*(1-t) + last[None]*t
    out[..., :3] = np.where(out[..., 3:] > 0, out[..., :3]*255/np.maximum(out[..., 3:], 1e-6), 0)
    return out.round().clip(0, 255).astype(np.uint8)


@lru_cache(None)
def shared(pattern):
    stack = np.stack([art2.rgba(p.read_bytes()) for p in sorted(art2.JP.glob(pattern+'.art2'))])
    if len(stack) < 5:
        raise Bad(f'shared:{pattern}: {len(stack)} textures are too few')
    import cv2
    # lettering: dark pixels, widened by the outline. What no texture shows is inpainted.
    dark = (stack[..., :3].astype(int).sum(3) < 330) & (stack[..., 3] > 0)
    dark &= dark.mean(0) < 0.9      # a frame is dark in all of them
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    free = np.stack([cv2.dilate(d.astype(np.uint8), kernel) == 0 for d in dark])
    out = np.ma.median(np.ma.array(stack, mask=np.repeat(~free[..., None], 4, 3)), axis=0).filled(0).astype(np.uint8)
    hidden = (~free.any(0)).astype(np.uint8)*255
    rgb = cv2.inpaint(out[..., :3].copy(), hidden, 3, cv2.INPAINT_TELEA)
    out[hidden > 0] = np.dstack([rgb, np.full(hidden.shape, 255, np.uint8)])[hidden > 0]
    return out


def lift(a, area, spec):
    """Remove lettering by colour: COLOURS[+GROW][=FILL]."""
    import cv2
    m = re.fullmatch(r'(#\w+(?:,#\w+)*)(?:\+(\d+))?(?:=(#\w+))?', spec)
    if not m:
        raise Bad(f'lift:{spec}: write lift:#rrggbb[,#rrggbb][+grow][=#fill]')
    x, y, w, h = area
    part = a[y:y+h, x:x+w]
    near = np.zeros((h, w), bool)
    for c in m[1].split(','):
        near |= (np.abs(part[..., :3].astype(int) - color(c)[:3]).max(2) < 60) & (part[..., 3] > 128)
    outer, _ = cv2.findContours(near.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    solid = cv2.drawContours(np.zeros((h, w), np.uint8), outer, -1, 255, -1)
    n = 2*int(m[2] or 1)+1
    solid = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)))
    if m[3]:
        part[solid > 0] = color(m[3])
        return
    mask = np.zeros(a.shape[:2], np.uint8)
    mask[y:y+h, x:x+w] = solid
    rgb = cv2.inpaint(a[..., :3].copy(), mask, 4, cv2.INPAINT_TELEA)
    a[mask > 0, :3] = rgb[mask > 0]


def background(a, area, how, source):
    x, y, w, h = area
    if x < 0 or y < 0 or x+w > a.shape[1] or y+h > a.shape[0]:
        raise Bad(f'rectangle {area} leaves the texture')
    part = a[y:y+h, x:x+w]
    if how == 'clear':
        part[:] = 0
    elif how in ('rows', 'cols'):
        part[:] = blend(a, x, y, w, h, how)
    elif how.startswith('copy:'):
        sx, sy = map(int, how[5:].split(','))
        patch = source[sy:sy+h, sx:sx+w]
        if patch.shape != part.shape:
            raise Bad(f'{how} leaves the texture')
        part[:] = patch
    elif how.startswith('lift:'):
        lift(a, area, how[5:])
    elif how.startswith('shared:'):
        part[:] = shared(how[7:])[y:y+h, x:x+w]
    elif how.startswith('fill:'):
        part[:] = color(how[5:])
    elif how in ('cv', 'ink'):
        import cv2
        mask = np.zeros(a.shape[:2], np.uint8)
        if how == 'cv':
            mask[y:y+h, x:x+w] = 255
        else:
            far = np.abs(part.astype(int) - blend(a, x, y, w, h, 'rows').astype(int)).max(2) > 24
            mask[y:y+h, x:x+w] = cv2.dilate(far.astype(np.uint8)*255, np.ones((3, 3), np.uint8))
        rgb = cv2.inpaint(a[..., :3].copy(), mask, 4, cv2.INPAINT_TELEA)
        alpha = cv2.inpaint(a[..., 3].copy(), mask, 4, cv2.INPAINT_TELEA)
        a[mask > 0] = np.dstack([rgb, alpha])[mask > 0]
    elif how != 'keep':
        raise Bad(f'unknown `how` {how!r}')


# ---- one texture

def draw(group, key, labels):
    """(new ART2 bytes, notes)."""
    path = art2.JP/f'{key}.art2'
    if not path.exists():
        raise Bad(f'{group}.tsv: no texture {key}')
    blob = path.read_bytes()
    source = art2.rgba(blob)
    a = source.copy()
    known = styles(group)
    todo, notes = [], []
    for n, _, clear, how, box, style, align, text in labels:
        where = f'{group}.tsv:{n} {key}'
        try:
            areas = [rect(c) for c in clear.split(';')] if clear != '-' else []
            for area in areas:
                background(a, area, how, source)
            if text == '-':
                continue
            name, _, scale = style.partition('*')
            if name not in known:
                raise Bad(f'unknown style {name!r}')
            st = dict(known[name])
            if scale:
                st['size'] *= float(scale)
            place = rect(box) if box != '-' else areas[0]
            if not re.fullmatch('[lcr][tmb]?', align):
                raise Bad(f'align {align!r}')
            todo.append([name, text, place, st, align, fit(text, *place[2:], st), n])
        except Bad as error:
            raise Bad(f'{where}: {error}') from None
    for name in {t[0] for t in todo if t[3]['same']}:
        size = min(t[5][0] for t in todo if t[0] == name)
        for t in todo:
            if t[0] == name:
                t[3] = {**t[3], 'size': size}
                t[5] = fit(t[1], *t[2][2:], t[3])
    canvas = Image.fromarray(a, 'RGBA')
    for name, text, place, st, align, fitted, n in todo:
        layer, (x, y) = lettering(text, place, st, align, fitted)
        layer = layer.crop((max(0, -x), max(0, -y), layer.width, layer.height))
        canvas.alpha_composite(layer, (max(0, x), max(0, y)))
        size, wdth, xscale = fitted
        notes.append(f'  {n}: {name} {size:g}px wdth {wdth}' + (f' squeezed {xscale:.2f}' if xscale < 1 else '')
                     + f'  {text}')
    out = np.array(canvas)
    # clear pixels in the empty parts keep the palette index they had
    new, error = art2.encode(blob, out)
    if error > 60:
        notes.append(f'  colour {error:.0f} away from the palette: compare the colours')
    return new, notes


SPILL = 8       # an outline or shadow may reach this far past a declared rectangle
WIDE_SPILL = {'minku_131_103_galleryback': 20}      # "Gallery" runs at an angle through its box, as the Japanese did


def spilled(key, blob, labels):
    """Visible pixels changed farther from every rectangle of the texture's rows than its outline may reach."""
    old = art2.rgba((art2.JP/f'{key}.art2').read_bytes())
    new = art2.rgba(blob)
    changed = (old != new).any(2) & ((old[..., 3] > 0) | (new[..., 3] > 0))
    reach = WIDE_SPILL.get(key, SPILL)
    for _, _, clear, _, box, *_ in labels:
        for x, y, w, h in map(rect, (clear.split(';') if clear != '-' else []) + ([box] if box != '-' else [])):
            changed[max(0, y-reach):y+h+reach, max(0, x-reach):x+w+reach] = False
    return int(changed.sum())


def groups():
    return sorted(p.stem for p in GFX.glob('*.tsv') if p.stem != 'todo')


def by_key(group):
    out = {}
    for row in rows(group):
        out.setdefault(row[1], []).append(row)
    return out


def _job(job):
    group, key, labels = job
    try:
        return group, key, *draw(group, key, labels), None
    except Bad as error:
        return group, key, None, [], str(error)


def render(only=None, pattern='*'):
    """[(group, key, blob, notes, error)] for every redrawn texture."""
    jobs, seen = [], {}
    for group in only or groups():
        for key, labels in by_key(group).items():
            if key in seen:
                raise Bad(f'{key} is in {seen[key]}.tsv and {group}.tsv')
            seen[key] = group
            if fnmatch(key, pattern):
                jobs.append((group, key, labels))
    if len(jobs) < 6:
        return [_job(j) for j in jobs]
    with ProcessPoolExecutor(6) as pool:
        return list(pool.map(_job, jobs, chunksize=2))


def apply(folder):
    """For the build: draw everything and write it into the unpacked UNION folder."""
    if not art2.INDEX.exists():
        art2.dump(folder)
    done = render()
    errors = [e for *_, e in done if e]
    if errors:
        raise Bad('\n'.join(errors))
    count = art2.apply(folder, {key: blob for _, key, blob, _, _ in done})
    print(f'{len(done)} redrawn textures, {count} copies written', flush=True)


def compare(group, items, zoom):
    """Sheets of Japanese | English, cropped to the changed area and its surroundings."""
    for old in (ROOT/'work/gfx').glob(f'{group}_cmp*.png'):
        old.unlink()
    pairs = []
    for key, blob in items:
        jp, en = art2.rgba((art2.JP/f'{key}.art2').read_bytes()), art2.rgba(blob)
        changed = np.argwhere((jp != en).any(2) & ((jp[..., 3] > 0) | (en[..., 3] > 0)))
        if not len(changed):
            print(f'  {key}: nothing changed')
            continue
        (y0, x0), (y1, x1) = changed.min(0), changed.max(0)
        box = (max(0, x0-10), max(0, y0-10), min(jp.shape[1], x1+11), min(jp.shape[0], y1+11))
        z = min(zoom, max(1, 760//(box[2]-box[0])))
        pair = [Image.fromarray(i, 'RGBA').crop(box) for i in (jp, en)]
        pair = [p.resize((p.width*z, p.height*z), Image.NEAREST) for p in pair]
        pairs.append((f'{key} at {box[0]},{box[1]} x{z}', pair))
    sheet, y, number = None, 0, 0
    for label, (jp, en) in pairs:
        if sheet is None or y+jp.height+14 > 1500:
            number += 1
            sheet = [Image.new('RGB', (1540, 1500), (120, 120, 130)), ROOT/f'work/gfx/{group}_cmp{number}.png', 0]
            y = 0
        draw_ = ImageDraw.Draw(sheet[0])
        draw_.text((2, y), label, fill=(255, 255, 0))
        sheet[0].paste(jp, (0, y+13), jp)
        sheet[0].paste(en, (jp.width+12, y+13), en)
        y += jp.height+18
        sheet[2] = max(sheet[2], y)
        sheet[0].crop((0, 0, 1540, min(1500, sheet[2]))).save(sheet[1])
    print(f'  {number} comparison sheets: work/gfx/{group}_cmp*.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('groups', nargs='*')
    parser.add_argument('--key', default='*')
    parser.add_argument('--zoom', type=int, default=2)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if not art2.INDEX.exists():
        art2.dump()
    try:
        done = render(args.groups or None, args.key)
    except Bad as error:
        sys.exit(str(error))
    errors = [e for *_, e in done if e]
    if args.check:
        need = [line.split('\t') for line in (GFX/'todo.tsv').read_text(encoding='utf8').splitlines()
                if line and not line.startswith('#')]
        have = {key for _, key, *_ in done}
        errors += [f'{key}: not redrawn ({what})' for key, state, what in need if state == 'draw' and key not in have]
        for group, key, blob, _, error in done:
            if not error and (n := spilled(key, blob, by_key(group)[key])):
                errors.append(f'{key}: {n} pixels changed far outside its rectangles')
        print(f'{len(have)} textures drawn, {len(errors)} problems')
    else:
        for group in args.groups or groups():
            mine = [d for d in done if d[0] == group]
            for _, key, blob, notes, error in mine:
                print(key if not error else f'{key}: FAILED')
                print('\n'.join(notes))
                if blob:
                    out = GFX/'out'/group
                    out.mkdir(parents=True, exist_ok=True)
                    Image.fromarray(art2.rgba(blob)).save(out/f'{key}.png')
            compare(group, [(key, blob) for _, key, blob, _, _ in mine if blob], args.zoom)
    for error in errors:
        print('ERROR', error)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())

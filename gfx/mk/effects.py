"""Write gfx/effects.tsv and gfx/effects.json: one row per letter, laid out on a slanted line and scaled so the
word fills the target area. Layout is done as it reads; mirrored textures mirror the letter positions and set `flip`.

    python -X utf8 gfx/mk/effects.py
"""
import json
import math
import sys

import numpy as np

sys.path.insert(0, 'tools')
import gfx  # noqa: E402

NAVY = ['#060c37', '#070c38', '#261139', '#521737']
W2 = [2.0, '#fcfcfc']
EDGE = [0.8, '#050505']
RED = ['#b00118', '#980525', '#6b0d39', '#48144b']
GOGO = ['#05002d', '#160e38', '#361438', '#461536']
FLAME = ['#f99822', '#fdb02a', '#fed836', '#fed836']
FLAME_EDGE = [[1.3, '#f99822'], [2.2, '#ab1d44']]

# colour classes: fill and strokes from the inside out
LOOKS = {
    'navy': (NAVY, [W2]),
    'navy_edge': (NAVY, [W2, EDGE]),
    'red': (RED, [[1.8, '#fcfcfc']]),
    'red_edge': (RED, [[1.8, '#fcfcfc'], EDGE]),
    'gogo': (GOGO, [[1.3, '#c4c4c6'], EDGE]),
    'bang': (['#a30026', '#870329', '#661435'], [[2.4, '#fefefe']]),
    'pow': (['#060029', '#28042a', '#431436'], [[1.8, '#fbfafb']]),
    'flame': (FLAME, FLAME_EDGE),
    'flame_edge': (FLAME, FLAME_EDGE + [[0.9, '#060002']]),
    'blaze': (['#ff8601', '#ffb701', '#ffd901', '#ffd901'], [[2.6, '#ca0400'], [1.0, '#050000']]),
    'volt': (['#3b4611', '#455515', '#578013'], [[1.6, '#f6f79a'], [0.8, '#e9c95b'], [0.8, '#050402']]),
    'volt_soft': (['#3b4512', '#445515', '#578015'], [[1.6, '#f9fca2'], [0.9, '#ebcc58']]),
    'volt_lime': (['#b5b803', '#b7b905', '#cfd139'], [[1.9, '#f6f6e9'], [0.8, '#555600']]),
    'volt_dark': (['#1d4216', '#264817', '#587a19'], [[1.8, '#ead716'], [1.0, '#050400']]),
    'water': (['#76f7fd', '#3c84ec', '#2737a7', '#4058fb'], [[1.8, '#e8f8f4'], [0.7, '#070707']]),
    'water_soft': (['#77f7fe', '#3c84eb', '#2838a8', '#4057f7'], [[1.8, '#e5f8f7']]),
    'gush': (['#359bf4', '#1226c7', '#0705b6', '#0100ac'], [[2.0, '#bbfdfd'], [0.8, '#050505']]),
}

# key suffix: (word, look, mirrored, baseline angle (+ rises), letter angle, shear, first/last size, target box)
# target box None = the Japanese ink box
def word(text, look, flip=False, line=-30, turn=-14, shear=0.2, sizes=(1.15, 0.9), box=None, gap=0.78):
    return dict(text=text, look=look, flip=flip, line=line, turn=turn, shear=shear, sizes=sizes, box=box, gap=gap)


def fire(look, flip):
    return word('BOOM!', look, flip, line=-40, turn=-13, sizes=(1.3, 0.9), box=(9, 10, 110, 108), gap=0.74)


def smash(look, flip):
    return word('SMASH!', look, flip, line=-39, turn=-14, shear=0.25, sizes=(1.3, 0.88), box=(6, 10, 116, 106),
                gap=0.76)


def splash(look, flip):
    return word('SPLASH!', look, flip, line=-40, turn=-15, sizes=(1.3, 0.9), box=(6, 8, 116, 112), gap=0.74)


def zap(look, flip):
    return word('ZAP!', look, flip, line=40, turn=16, shear=0.35, sizes=(1.25, 0.95), gap=0.74)


TEXT = {
    '1_115_hitmoji': word('SLASH!', 'navy', True, line=-43, turn=-18, shear=0.3, sizes=(1.25, 0.85)),
    '2_116_hitmoji': word('STAB!', 'navy', True, line=-45, turn=-20, shear=0.3, sizes=(1.2, 0.9)),
    '3_110_hitmoji': smash('navy', True),
    '6_108_do': word('BAM', 'red_edge', True, line=-24, turn=-10, sizes=(1.1, 1.0), box=(3, 6, 58, 52), gap=0.82),
    '7_114_hitmoji': word('POW!', 'pow', True, line=12, turn=8, sizes=(1.1, 0.95), box=(4, 13, 56, 34)),
    '7_115_hitmoji1': word('BANG!', 'bang', True, line=10, turn=8, sizes=(1.1, 0.95), box=(2, 12, 60, 36)),
    '7_116': word('BAM', 'red_edge', True, line=-24, turn=-10, sizes=(1.1, 1.0), box=(3, 6, 58, 52), gap=0.82),
    '7_117': word('RAT', 'red_edge', True, line=-24, turn=-10, sizes=(1.1, 1.0), box=(3, 7, 56, 50), gap=0.84),
    '8_113_gogogo': word('RRR', 'gogo', True, line=14, turn=-10, shear=0.1, sizes=(1.15, 0.95), box=(3, 9, 58, 46)),
    '8_114_hitmoji04': fire('flame_edge', True),
    '9_109_hitmoji': word('SLASH!', 'navy_edge', True, line=-40, turn=-16, shear=0.3, sizes=(1.25, 0.85),
                          box=(8, 8, 112, 108)),
    # Skill 12 throws one ズ and five バ along a line (ズバババババ), drawn three times as large and 32 px of the
    # texture apart: WHA and five M. ガ and ド were not seen; they are as small, and M can follow them too.
    '12_105': word('BAM', 'navy', line=8, turn=6, sizes=(1.0, 1.05), box=(28, 40, 54, 48)),
    '12_106': word('WHA', 'navy', line=8, turn=6, sizes=(1.0, 1.05), box=(26, 40, 56, 48)),
    '12_107': word('BOOM', 'navy', line=8, turn=6, sizes=(1.0, 1.05), box=(26, 40, 56, 48)),
    '12_108': word('M', 'navy', line=0, turn=6, sizes=(1.0, 1.0), box=(48, 47, 32, 34)),
    '14_106': word('RRR', 'gogo', False, line=14, turn=-10, shear=0.1, sizes=(1.15, 0.95), box=(3, 9, 58, 46)),
    '16_103_onomatopoeia': word('SLASH!', 'navy_edge', line=-43, turn=-18, shear=0.3, sizes=(1.25, 0.85)),
    '17_102_onomatopoeia': fire('flame_edge', False),
    '18_105_hitmoji': smash('navy_edge', True),
    '19_111_hitmoji': fire('flame_edge', True),
    '20_102_onomatopoeia01': word('SLASH!', 'navy_edge', line=-36, turn=-18, shear=0.3, sizes=(1.25, 0.85),
                                  box=(4, 6, 120, 116)),
    '21_104_onomatopoeia': zap('volt', False),
    '21_105_onomatopoeia02': word('STAB!', 'navy_edge', line=-45, turn=-20, shear=0.3, sizes=(1.2, 0.9)),
    '22_103_onomatopoeia': fire('flame_edge', False),
    '23_106_onomatopoeia': zap('volt_lime', False),
    '25_105_onomatopoeia': splash('water', False),
    '26_105_onomatopoeia': word('GUSH!', 'gush', line=-48, turn=-18, shear=0.25, sizes=(1.2, 0.95)),
    '27_103_onomatopoeia': word('CRACKLE!', 'volt_dark', line=44, turn=20, shear=0.3, sizes=(1.05, 1.0),
                                box=(5, 6, 118, 114), gap=0.75),
    '28_108_onomatopoeia': word('FWOOM!', 'blaze', line=-40, turn=-14, shear=0.1, sizes=(1.2, 0.95),
                                box=(5, 6, 118, 114), gap=0.75),
    '104_101_hitmoji': fire('flame', True),
    '105_101_hitmoji': splash('water_soft', True),
    '106_101_hitmoji': zap('volt_soft', True),
}

styles = {}
rows = []


def style(name, look, turn, shear, flip, weight=700, wdth=80):
    fill, strokes = LOOKS[look]
    styles[name] = {'size': 40, 'min': 6, 'wdth': wdth, 'xmin': 1, 'weight': weight, 'fill': fill,
                    'strokes': strokes, 'rot': turn, 'shear': shear, 'flip': flip}
    return {**gfx.DEFAULT, **styles[name]}


def letter(char, size, st, centre):
    """(box, fitted, alpha, corner) of one letter centred on `centre`."""
    box = (round(centre[0])-64, round(centre[1])-64, 128, 128)
    st = {**st, 'size': size}
    fitted = gfx.fit(char, *box[2:], st)
    layer, at = gfx.lettering(char, box, st, 'c', fitted)
    return box, fitted, np.asarray(layer)[..., 3], at


def layout(spec, st, base):
    """Letters as (char, size, centre) on a line from the origin."""
    text = spec['text']
    first, last = spec['sizes']
    a = math.radians(spec['line'])
    out, along, previous = [], 0, None
    for i, char in enumerate(text):
        size = base*(first + (last-first)*i/max(1, len(text)-1))
        size = round(size*2)/2
        width = gfx.width(char, size, st, st['wdth'])
        if previous is not None:
            along += (previous+width)/2*spec['gap'] + 0.8*gfx.edge(st)
        previous = width
        out.append((char, size, (along*math.cos(a), -along*math.sin(a))))
    return out


def extent(letters, st):
    x0 = y0 = 1e9
    x1 = y1 = -1e9
    for char, size, centre in letters:
        _, _, alpha, (gx, gy) = letter(char, size, st, centre)
        ys, xs = np.nonzero(alpha > 40)
        x0, y0 = min(x0, gx+xs.min()), min(y0, gy+ys.min())
        x1, y1 = max(x1, gx+xs.max()+1), max(y1, gy+ys.max()+1)
    return x0, y0, x1, y1


def emit(key, size, letters, box_of, name, clear):
    for i, (char, s, centre) in enumerate(letters):
        box = box_of(char, s, centre)
        rows.append([key, f'0,0,{size[0]},{size[1]}' if clear and not i else '-', 'clear' if clear and not i else 'keep',
                     ','.join(map(str, box)), f'{name}*{s/40:g}', 'c', char])


def main():
    todo = [line.split('\t')[0] for line in open('gfx/todo.tsv', encoding='utf-8') if 'effects:' in line]
    for key in todo:
        suffix = key.removeprefix('11effect_')
        size = gfx.art2.rgba((gfx.art2.JP/f'{key}.art2').read_bytes()).shape[1::-1]
        if suffix in TEXT:
            spec = TEXT[suffix]
            name = 'fx' + suffix.split('_hit')[0].split('_ono')[0]
            st = style(name, spec['look'], spec['turn'], spec['shear'], False)
            target = spec['box']
            if target is None:
                a = gfx.art2.rgba((gfx.art2.JP/f'{key}.art2').read_bytes())
                ys, xs = np.nonzero(a[..., 3] > 40)
                target = (xs.min(), ys.min(), xs.max()-xs.min()+1, ys.max()-ys.min()+1)
                if spec['flip']:
                    target = (size[0]-target[0]-target[2], *target[1:])
            tx, ty, tw, th = map(int, target)
            if spec['flip']:    # an explicit box is given as it reads
                pass
            # largest base size whose word fits the target
            lo, hi = 6.0, 90.0
            for _ in range(9):
                mid = (lo+hi)/2
                x0, y0, x1, y1 = extent(layout(spec, st, mid), st)
                lo, hi = (mid, hi) if x1-x0 <= tw and y1-y0 <= th else (lo, mid)
            letters = layout(spec, st, lo)
            x0, y0, x1, y1 = extent(letters, st)
            dx, dy = tx + (tw-(x1-x0))/2 - x0, ty + (th-(y1-y0))/2 - y0
            letters = [(c, s, (cx+dx, cy+dy)) for c, s, (cx, cy) in letters]
            st = style(name, spec['look'], spec['turn'], spec['shear'], spec['flip'])

            def box_of(char, s, centre, flip=spec['flip'], width=size[0]):
                x = width-centre[0] if flip else centre[0]
                return round(x)-48, round(centre[1])-48, 96, 96
            emit(key, size, letters, box_of, name, True)

    # Skill 20 throws three pieces, from the upper right to the lower left, and turns the two small ones by a quarter:
    # no way to read a split English word. The first and largest one holds all of it, the others are empty.
    for key in ('11effect_20_103_onomatopoeia02', '11effect_20_104_onomatopoeia03'):
        rows.append([key, '0,0,128,64', 'clear', '0,0,128,64', '-', 'c', '-'])

    # SU KA (a miss): stored turned a quarter to the left, so the English is too
    # the game draws the halves about 34 px apart along y: each is condensed to 36 px there, outline included
    style('miss', 'navy', 90, 0, False, wdth=75)
    for key, text, fill, ring, centre in (('11effect_100_101_sumoji', 'MI', '#fefefe', '#c1c1c1', (68, 34)),
                                          ('11effect_100_102_kamoji', 'SS', '#dbdbdb', '#a7a7a7', (74, 32))):
        name = 'miss_' + text.lower()
        styles[name] = {**styles['miss'], 'fill': fill, 'strokes': [[1.3, ring], [2.0, '#1e1e1e']], 'xmin': 0.35, 'tracking': 2.5}
        rows.append([key, '0,0,128,64', 'clear', f'{centre[0]-18},{centre[1]-32},36,64', f'{name}*1.45', 'c', text])
    del styles['miss']

    order = {k: i for i, k in enumerate(todo)}
    rows.sort(key=lambda r: order[r[0]])
    head = '# Sound effects. Generated by gfx/mk/effects.py: change that, not this file.\n'
    head += 'key\tclear\thow\tbox\tstyle\talign\ttext\n'
    (gfx.GFX/'effects.tsv').write_text(head + ''.join('\t'.join(r)+'\n' for r in rows), encoding='utf8', newline='\n')
    body = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v)}' for k, v in styles.items())
    (gfx.GFX/'effects.json').write_text('{\n'+body+'\n}\n', encoding='utf8', newline='\n')
    print(len({r[0] for r in rows}), 'textures,', len(rows), 'rows')


main()

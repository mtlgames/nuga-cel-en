"""Writes gfx/synth.tsv: plate and tab backgrounds are rebuilt from their own clean pixels and shape."""
from collections import defaultdict

import numpy as np
from PIL import Image

out = ['# written by gfx/mk/synth.py (background rebuild rows + labels)',
       'key\tclear\thow\tbox\tstyle\talign\ttext']


def bg(key, areas, how):
    areas = areas if isinstance(areas, str) else ';'.join('%d,%d,%d,%d' % a for a in areas)
    out.append('\t'.join([key, areas, how, '-', '-', 'c', '-']))


def label(key, box, style, text, clear='-', how='keep', align='c'):
    out.append('\t'.join([key, clear, how, box, style, align, text]))


def mix(a, b, t):
    a = np.array([int(a[i:i+2], 16) for i in (1, 3, 5)])
    b = np.array([int(b[i:i+2], 16) for i in (1, 3, 5)])
    return '#%02x%02x%02x' % tuple((a*(1-t) + b*t).round().astype(int))


# (|x - centre|, top border row), measured on the clean parts of the plates
NARROW = [(0, 51), (40, 51), (58, 52), (70, 53.5), (80, 55), (90, 56.5), (100, 59), (112, 62), (130, 73), (140, 78)]
WIDE = [(0, 51), (70, 54), (97, 57), (106, 59), (114, 61), (122, 63), (130, 68), (140, 78)]


def plate(key, x0, x1, dark, centre=256, curve=NARROW, down=0, band=(226, 286)):
    """Rows 54..77 (+down) between x0 and x1: plate fill, its bottom white line, and the curve at the ends."""
    xs_, ys_ = zip(*curve)
    exact = {x: float(np.interp(abs(x+0.5-centre), xs_, ys_)) + down for x in range(x0-3, x1+3)}
    # a short running mean takes the corners out of the measured curve
    soft = {x: float(np.mean([exact[x+d] for d in (-3, -2, -1, 0, 1, 2)])) for x in range(x0, x1)}
    top = {x: int(soft[x]) for x in soft}
    cl, cr = band
    grey_ = '#4d4c4b'
    rows = list(range(54+down, 77+down))
    fills = defaultdict(list)
    left, right = [], []
    for y in rows:
        rel = y - down
        t = {72: .15, 73: .3, 74: .55, 75: .8, 76: 1}.get(rel, 0)
        fills[mix(dark, grey_, t)].append((cl, y, cr-cl, 1))
        inside = [x for x in range(x0, x1) if top[x] + 3 <= y]
        a, b = inside[0], inside[-1] + 1
        edge = mix('#7d7c7b', '#676564', min(1, max(0, (rel-60)/10)))
        if a != x0:
            fills[edge].append((a, y, 1, 1))
            a += 1
        if b != x1:
            fills[edge].append((b-1, y, 1, 1))
            b -= 1
        if a < cl:
            left.append((a, y, cl-a, 1))
        if b > cr:
            right.append((cr, y, b-cr, 1))
    # the curve: panel background, dark border, light line, anti-aliased
    for x in range(x0, x1):
        if top[x] + 3 > rows[0]:
            t = soft[x]
            for y in range(50+down, top[x]+3):
                def cover(a, b):
                    return max(0.0, min(y+1, b) - max(y, a))
                above, border, line = cover(0, t), cover(t, t+1.8), cover(t+1.8, t+2.8)
                c = mix('#e6e2e0', dark, border / max(1e-6, above+border))
                c = mix(c, '#c4c3c4', line / max(1e-6, above+border+line))
                c = mix(c, '#807f80', max(0.0, 1-above-border-line))
                c = '#' + ''.join('%02x' % min(255, 8*round(int(c[i:i+2], 16)/8)) for i in (1, 3, 5))
                fills[c].append((x, y, 1, 1))
    fills['#ffffff'].append((x0, 77+down, x1-x0, 1))
    for colour, areas in fills.items():
        bg(key, areas, 'fill:' + colour)
    bg(key, left + right, 'rows')


def tab(key, x0, x1, donors, ymin, bottom, phase=16, panel=True, line=()):
    """Rebuild a tab's columns x0..x1-1 from its clean columns: same checker phase, border following the slope."""
    a = np.array(Image.open(f'work/gfx/jp/{key}.png').convert('RGBA')).astype(int)
    cols = [x for lo, hi in donors for x in range(lo, hi)]

    def edge_row(x):
        # first row of the dark top border
        for y in range(ymin, bottom):
            r, g, b, alpha = a[y, x]
            if alpha > 200 and r < 140 and g < 100 and b < 90 and r-b > 12:     # not the grey tab's
                return y
        raise ValueError(f'{key}: no border at {x}')

    fit = cols + [x for lo, hi in line for x in range(lo, hi)]     # columns clean at the top only
    slope, base = np.polyfit(fit, [edge_row(x) for x in fit], 1)

    def cost(x, s):
        off = (x - s) % phase
        return (min(off, phase-off), abs(x-s))

    runs = []       # [first column, width, donor offset]
    for x in range(x0, x1):
        s = min(cols, key=lambda s: cost(x, s))
        if runs and runs[-1][2] == s - x and runs[-1][1] < 8:
            runs[-1][1] += 1
        else:
            runs.append([x, 1, s - x])
    for x, w, dx in runs:
        # below `split` both this column and its donor are under their border, so rows copy level
        dy = int(round(slope*dx))
        split = min(bottom-1, bottom-dy,      # the shifted rows must not reach the sheet under the tab
                    int(round(max(slope*(x + w/2) + base, slope*(x + w/2 + dx) + base))) + 5)
        # a few rows over the border is all the Japanese sticks out; higher up are plates and buttons
        start = max(ymin, int(slope*(x + w/2) + base) - 7)
        bg(key, [(x, start, w, split-start)], 'copy:%d,%d' % (x+dx, start+dy))
        bg(key, [(x, split, w, bottom-split)], 'copy:%d,%d' % (x+dx, split))
    if not panel:
        return
    # over the border: the panel's dots, one period (95 px) to the right of the Japanese
    over = []       # [first column, width, first row, end row, donor offset]
    for x in range(x0, x1):
        start, end = max(ymin, int(slope*x + base) - 7), int(slope*x + base) - 1
        off = next(n for n in (95, 190) if x+n >= x1)
        if over and over[-1][2:] == [start, end, off]:
            over[-1][1] += 1
        else:
            over.append([x, 1, start, end, off])
    for x, w, start, end, off in over:
        if end > start:
            bg(key, [(x, start, w, end-start)], 'copy:%d,%d' % (x+off, start))


def grey(key, x0, x1, line, fill, bottom):
    """The flat grey tab: nothing above the top border, the border, the plate down to `bottom(x)`."""
    (ax, ay), (bx, by) = line
    fills = defaultdict(list)
    for x in range(x0, x1):
        exact = ay + (by-ay)*(x-ax)/(bx-ax)
        t = int(np.ceil(exact))
        soft = 32*round(255*(t-exact)/32)       # the part of the row above that the border covers
        clear_from = max(t-6, 118) if x >= 347 else t-6     # the R1 button ends above row 118
        if t > clear_from:
            fills['#00000000'].append((x, clear_from, 1, t-clear_from))
        fills['#423f3c'].append((x, max(t, clear_from), 1, 2))
        if soft and t-1 >= clear_from:
            fills['#423f3c%02x' % min(soft, 255)].append((x, t-1, 1, 1))
        if bottom(x) > t+2:
            fills[fill].append((x, max(t, clear_from)+2, 1, bottom(x)-max(t, clear_from)-2))
    for colour, areas in fills.items():
        bg(key, areas, 'fill:' + colour)


def title(key, box, text):
    label(key, box, 'synth_title', text)


# ---- どんな見出しで募集しますか?
label('minku_115_100_l16', '127,41,259,24', 'synth_ask', 'Which headline will you recruit with?', '129,40,257,25', 'rows')

# ---- chalk date (the scribbled-out weekday below it stays)
label('minku_115_101_r06', '355,262,24,56', 'synth_chalk', 'Day|X', '359,258,21,62', 'fill:#385a3f')

# ---- applicants
k = 'minku_116_100_l07'
plate(k, 141, 373, '#200a35', curve=WIDE)
title(k, '138,54,236,24', 'Applicants have arrived!')
tab(k, 128, 195, [(126, 128), (195, 203)], 94, 130)
label(k, '126,107,78,22', 'synth_tab', 'Applicants')
label(k, '229,273,48,24', 'synth_field', 'Funds', '228,270,42,28', 'copy:323,270', 'l')

# ---- part with
k = 'minku_118_100_l05'
plate(k, 168, 343, '#200a35')
title(k, '150,54,212,24', 'Who will you part with?')
tab(k, 149, 213, [(147, 149), (213, 219)], 90, 126)
label(k, '146,102,74,22', 'synth_tab', 'Character')

# ---- mend clothes
k = 'minku_119_100_l20'
plate(k, 208, 305, '#280c43')
title(k, '160,54,192,24', 'Mend Clothes')
bg(k, '208,87,81,30', 'copy:303,87')
bg(k, '167,87,41,30', 'copy:357,87')
bg(k, '167,112,17,4', 'fill:#dfdbd8')
bg(k, '184,112,105,4', 'copy:294,112')
label(k, '173,89,112,24', 'synth_field', 'Worn By')
tab(k, 133, 250, [(122, 133), (250, 278)], 116, 154)
label(k, '138,128,106,23', 'synth_tab', 'Costume')
label(k, '135,397,56,24', 'synth_field', 'Funds', '135,392,42,28', 'copy:230,392', 'l')

# ---- recipe / manual synthesis tabs
k = 'minku_120_101_s05'
tab(k, 131, 138, [(236, 272)], 116, 144, panel=False)     # beside the L1 button
tab(k, 138, 236, [(236, 272)], 108, 144, panel=False)
grey(k, 284, 373, ((284, 119.5), (372, 111)), '#999999', lambda x: 144)
label(k, '133,117,76,28', 'synth_tab_two', 'Recipe|Synthesis')
label(k, '290,117,82,28', 'synth_tab_off', 'Manual|Synthesis')
k = 'minku_120_102_s06'
bg(k, '132,116,6,28', 'fill:#a19b97')     # under the L1 button
grey(k, 138, 234, ((140, 111), (236, 121)), '#a19b97', lambda x: 144 if x < 207 else int(round(129 - (x-208)*.13)))
bg(k, '286,121,86,23', 'rows')
label(k, '133,117,76,28', 'synth_tab_off', 'Recipe|Synthesis')
label(k, '290,117,82,28', 'synth_tab_two', 'Manual|Synthesis')

# ---- materials / result tabs
k = 'minku_120_103_s07'
tab(k, 127, 176, [(122, 127), (176, 180), (190, 195)], 15, 52, panel=False)
label(k, '123,25,68,24', 'synth_tab_pink', 'Materials')
k = 'minku_120_104_s08'
tab(k, 282, 368, [(368, 385)], 103, 140, panel=False, line=[(278, 282)])
label(k, '292,115,78,23', 'synth_tab_pink', 'Result')
k = 'minku_122_101_s10'
tab(k, 66, 117, [(64, 66), (117, 133)], 102, 141, panel=False)
label(k, '64,117,70,23', 'synth_tab', 'Materials')
tab(k, 325, 414, [(415, 431)], 102, 141, panel=False, line=[(321, 326)])
bg(k, '330,121,6,4', 'copy:426,135')     # a speck of the donor column: same checker phase, six periods right
bg(k, '333,126,4,3', 'copy:429,137')
label(k, '334,115,82,23', 'synth_tab_pink', 'Result')

# ---- costume synthesis
k = 'minku_121_101_l06'
plate(k, 204, 305, '#230e38')
title(k, '160,54,192,24', 'Costume Synthesis')
tab(k, 159, 279, [(147, 159), (279, 294)], 117, 153, panel=False)     # START sits one period to the right
label(k, '164,130,108,23', 'synth_tab', 'Costume')
bg(k, '158,412,96,32', 'copy:253,412')
bg(k, '130,412,28,32', 'copy:320,412')
label(k, '134,416,114,24', 'synth_field', 'Worn By')

# ---- costume plate over the shirt icon
k = 'minku_122_102_s09'
bg(k, '38,118,36,22;38,97,8,21;127,97,86,43', 'clear')
bg(k, '46,98,81,20;74,118,53,22', 'cv')
label(k, '40,100,172,41', 'synth_big', 'Costume')

# ---- confirm synthesis
k = 'minku_123_100_l08'
plate(k, 204, 305, '#230e38')
title(k, '160,54,192,24', 'Costume Synthesis')
tab(k, 176, 262, [(171, 176), (262, 281)], 93, 128)
label(k, '168,103,114,23', 'synth_tab_pink', 'Confirm Synthesis')
label(k, '196,390,108,24', 'synth_ok', 'All Set!', '197,389,104,24', 'rows')

# ---- go and see
k = 'minku_126_100_l15'
plate(k, 101, 339, '#200a35', centre=208, curve=WIDE, down=3, band=(190, 260))
title(k, '110,57,222,24', 'Who will you go see?')
tab(k, 104, 169, [(102, 104), (169, 174)], 95, 133)
label(k, '101,109,72,22', 'synth_tab', 'Character')
bg(k, '118,434,43,25', 'copy:214,434')       # the checker, six periods to the right
bg(k, '111,434,7,25', 'rows')
label(k, '114,436,46,24', 'synth_hp', 'HP')
label(k, '264,436,41,21', 'synth_fatigue', 'Fatigue', '263,436,43,21', 'fill:#0b0b0b')

# ---- use what
k = 'minku_133_100_l21'
plate(k, 172, 337, '#200a35')
title(k, '160,54,192,24', 'What will you use?')
tab(k, 153, 232, [(149, 153), (232, 249)], 89, 127)
label(k, '150,100,86,22', 'synth_tab', 'Item')

with open('gfx/synth.tsv', 'w', encoding='utf8', newline='\n') as f:
    f.write('\n'.join(out) + '\n')

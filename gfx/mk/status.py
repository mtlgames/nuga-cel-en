"""Writes gfx/status.tsv: the panels repeat the same labels at different positions."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
out = ['# status panels; written by gfx/mk/status.py', 'key\tclear\thow\tbox\tstyle\talign\ttext']
key = ''


def row(clear, how='keep', box='-', style='-', align='c', text='-'):
    out.append('\t'.join((key, clear, how, box, style, align, text)))


def rect(x, y, w, h):
    return f'{x},{y},{w},{h}'


def stat_column(translucent):
    """Coloured stat labels over the faded bars, five rows 26 px apart, dashes under each."""
    names = (('atk', 'Atk'), ('def', 'Def'), ('mag', 'Mag'), ('res', 'Res'), ('spd', 'Spd'))
    for i in range(5):
        y = 84 + 26*i
        if i == 3:                            # the two-kanji label casts its shadow further
            row(rect(108, y-3, 5, 24), 'copy:108,84')
            row(rect(113, y-3, 49, 24), 'rows')
        else:
            row(rect(111, y-3, 43, 24), 'rows')
        row(rect(119, y+21, 36, 2), 'copy:169,%d' % (y+21))
        row(rect(155, y+21, 4, 2), 'copy:195,%d' % (y+21))
        if not translucent:
            row(rect(111, y+21, 8, 2), 'rows')
    row(rect(111, 211, 43, 4), 'rows')
    for i, (name, text) in enumerate(names):
        row('-', box=rect(111, 84 + 26*i - (i > 2), 41, 22), style=f'stat_{name}', text=text)


def title(translucent):
    if translucent:
        row(rect(155, 49, 202, 19), 'clear')
        row(rect(155, 68, 201, 6), 'fill:#5b453fb3')
    else:
        row(rect(155, 51, 202, 17), 'fill:#eeecea')
        row(rect(155, 68, 201, 6), 'fill:#77655e')
    row('-', box=rect(155, 50, 202, 24), style='title', text='Costume Status')


def gauge(x, y):
    row(rect(x, y, 54, 21), 'fill:#0a0a0a', rect(x+2, y, 50, 21), 'gauge', 'c', 'Fatigue')


def mix(a, b, t):
    return tuple(x + (y-x)*t for x, y in zip(a, b))


# orange checker of the selected tab: 8 px squares, both tones fade from top to bottom (y in minku_106_102_s01)
TONES = {19: ((255, 200, 64), (255, 160, 40)), 22: ((255, 184, 52), (255, 145, 36)),
         24: ((255, 170, 40), (255, 133, 31)), 28: ((255, 170, 40), (255, 138, 33)),
         30: ((255, 173, 47), (255, 138, 33)), 32: ((255, 176, 46), (255, 146, 36)),
         34: ((255, 181, 52), (255, 150, 37)), 36: ((255, 188, 58), (252, 164, 46)),
         39: ((255, 200, 66), (255, 178, 50))}


def tone(y, light):
    keys = sorted(TONES)
    a = max([k for k in keys if k <= y], default=keys[0])
    b = min([k for k in keys if k >= y], default=keys[-1])
    return mix(TONES[a][not light], TONES[b][not light], (y-a)/(b-a) if b > a else 0)


def tab_pixel(x, y, side, on):
    """RGBA of the tab without lettering at (x, y), in the coordinates of minku_106_102_s01."""
    top = 5.3 + (x-120)*0.12 if side == 'left' else 6.2 + (380-x)*0.122
    inward = x - (118.6 - (y-7)*0.135) if side == 'left' else 390.2 + (y-6)*0.147 - x
    total = [0, 0, 0, 0]
    for i in range(4):
        for j in range(4):
            sx, sy = (i+.5)/4 - .5, (j+.5)/4 - .5
            down = y + sy - top
            side_in = inward + (sx if side == 'left' else -sx)
            if down < 0 or side_in < 0:
                continue
            if down < 2.3 or side_in < 2.5:
                c = (76, 60, 27) if on else (64, 61, 60)
            elif not on:
                c = (161, 155, 151) if down < 4.6 or side_in < 4.5 else (153, 153, 153)
            else:
                light = ((x-286)//8 + (y-19)//8) % 2 == 0
                if down < 4.5:
                    c = (255, 244, 130)
                elif down < 6.5:
                    c = mix((255, 222, 85), tone(y, light), (down-4.5)/2)
                else:
                    c = tone(y, light)
                if down >= 4.5 and side_in < 5:  # pale rim inside the side border
                    c = mix(c, (255, 222, 85), (5-side_in)/2.5)
            total = [t+v for t, v in zip(total, (*c, 255))]
    alpha = total[3]/16
    if not alpha:
        return '#00000000'
    r, g, b = (round(v/(total[3]/255)) for v in total[:3])
    return '#%02x%02x%02x%02x' % (r, g, b, round(alpha))


def tab_back(side, on, x0, x1, y0, y1, shift):
    """Repaint the tab under the Japanese as rectangles of one colour."""
    runs = {}                                 # (x, width, colour) -> [[top, height], ..]
    for y in range(y0, y1):
        start, last = x0, tab_pixel(x0, y, side, on)
        for x in range(x0+1, x1+1):
            colour = tab_pixel(x, y, side, on) if x < x1 else None
            if colour != last:
                spans = runs.setdefault((start, x-start, last), [])
                if spans and sum(spans[-1]) == y:
                    spans[-1][1] += 1
                else:
                    spans.append([y, 1])
                start, last = x, colour
    for (x, w, colour), spans in runs.items():
        for y, h in spans:
            row(rect(x, y+shift, w, h), 'fill:' + colour)


def tabs(shift_left, shift_right, selected, end=39, end_on=41):
    """The shifts are the panel's height offset from minku_106_102_s01; end/end_on = where an unselected and a
    selected tab meet the panel."""
    left = 'tab_on' if selected == 'left' else 'tab_off'
    right = 'tab_on' if selected == 'right' else 'tab_off'
    # the selected tab runs on to the panel, the other one ends at its border
    tab_back('left', selected == 'left', 114, 213, 13, end_on if selected == 'left' else end, shift_left)
    row('-', box=rect(115, shift_left+14, 106, 23), style=left, text='Auto Skills')
    tab_back('right', selected == 'right', 297, 399, 14, end_on if selected == 'right' else end, shift_right)
    row('-', box=rect(285, shift_right+15, 113, 23), style=right, text='Battle Skills')


# party status
key = 'minku_105_100_l12'
row(rect(106, 101, 39, 25), 'copy:207,101')
row(rect(102, 106, 4, 20), 'copy:102,189')   # the white border the Japanese outline ran into, below the round corner
row(rect(104, 103, 2, 3), 'copy:104,189')
row(rect(104, 133, 2, 24), 'copy:104,189')
row('-', box=rect(107, 103, 40, 21), style='stat', align='l', text='HP')
gauge(249, 102)
row(rect(106, 133, 41, 25), 'copy:207,133')
row('-', box=rect(107, 134, 55, 22), style='row', align='l', text='Weapon')
row(rect(106, 161, 40, 21), 'copy:170,161')
row('-', box=rect(108, 161, 68, 22), style='row_blue', align='l', text='Costume')
row(rect(104, 189, 2, 130), 'fill:#ffffff')
row(rect(106, 189, 1, 130), 'fill:#e5e1df')
row(rect(107, 189, 41, 130), 'rows')
for i, text in enumerate(('Atk', 'Def', 'Mag', 'Res', 'Spd')):
    row('-', box=rect(104, 193 + round(24.5*i), 40, 22), style='stat', text=text)

# skill tabs: 105_101 and 105_102 with the list, 106_102..105 the comparison boxes
key = 'minku_105_101_s03'
tabs(57, 57, 'left', end=40, end_on=40)
row(rect(119, 101, 82, 24), 'copy:199,101', rect(121, 102, 92, 21), 'mark_suit', 'l', 'Costume Skills')
row(rect(118, 130, 81, 58), 'copy:198,130')
row(rect(119, 158, 80, 2), 'copy:213,158')
row(rect(119, 185, 80, 2), 'copy:213,185')
row('-', box=rect(116, 148, 92, 22), style='mark_own', text='Innate Skills')

key = 'minku_105_102_s04'
tabs(52, 52, 'right')
row(rect(119, 97, 82, 19), 'copy:199,97', rect(121, 97, 92, 20), 'mark_suit', 'l', 'Costume Skills')
row(rect(119, 118, 80, 58), 'copy:199,118')
row(rect(119, 136, 82, 2), 'copy:218,136')
row(rect(119, 156, 82, 2), 'copy:218,156')
row('-', box=rect(117, 135, 92, 22), style='mark_own', text='Innate Skills')
row(rect(119, 178, 82, 18), 'copy:199,178', rect(121, 177, 90, 19), 'mark_special', 'l', 'Special')

for key, selected in (('minku_106_102_s01', 'left'), ('minku_106_103_s02', 'right'),
                      ('minku_106_104_s11', 'left'), ('minku_106_105_s12', 'right')):
    tabs(0, 0, selected)

# costume status
for key, translucent in (('minku_106_100_r01', False), ('minku_106_101_r02', False), ('minku_127_100_r08', True)):
    title(translucent)
    stat_column(translucent)

# formation cards: plain black labels down the left, a button under the last two
key = 'minku_110_102_formationwindo'
row(rect(123, 76, 40, 123), 'fill:#e5e1df')
row(rect(123, 173, 25, 26), 'copy:203,173')
row(rect(123, 199, 25, 1), 'fill:#ffffff')
for i, text in enumerate(('HP', 'Atk', 'Mag', 'Def', 'Res', 'Spd')):
    row('-', box=rect(124, 77 + round(20.8*i), 40, 20), style='stat_card', align='l', text=text)

# the three-column status panel
key = 'minku_117_100_r05'
row(rect(111, 85, 41, 23), 'copy:160,85')
row(rect(111, 108, 40, 2), 'copy:170,108')
row(rect(109, 85, 3, 23), 'copy:109,189')     # the white border the Japanese outline ran into
row(rect(111, 116, 1, 24), 'copy:108,189')
row('-', box=rect(112, 86, 40, 21), style='stat', align='l', text='HP')
gauge(255, 86)
row(rect(111, 116, 42, 24), 'copy:170,116')
row('-', box=rect(113, 117, 62, 22), style='row_blue', align='l', text='Weapon')
for x, y, w, box_x, text in ((137, 149, 25, 129, 'Atk'), (228, 149, 25, 220, 'Def'), (320, 149, 25, 312, 'Mag'),
                             (118, 175, 43, 120, 'Res'), (228, 175, 25, 220, 'Spd')):
    row(rect(x-1, y, w+1, 27), 'fill:#e5e1df', rect(box_x, y+1, 40, 22), 'stat', 'c', text)
    if x < 140:                               # shadow right of the label, above the dashes at x 161
        row(rect(161, y, 3, 19), 'fill:#e5e1df')

# the card under a comparison
key = 'minku_133_103_s13'
row(rect(114, 64, 39, 25), 'fill:#fed27c', rect(115, 66, 40, 21), 'hp_card', 'l', 'HP')
gauge(248, 66)

(ROOT/'gfx/status.tsv').write_text('\n'.join(out) + '\n', encoding='utf8', newline='\n')

"""Write gfx/tutorial.tsv: the tutorial screenshot pages repeat each other."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
import art2
import gfx

out = []


def tall(rects):
    """Coordinates below were read off a view 448 high of the 512 high textures: y * 8/7."""
    if rects == '-':
        return rects
    done = []
    for r in rects.split(';'):
        x, y, w, h = map(int, r.split(','))
        top = round(y * 8 / 7)
        done.append(f'{x},{top},{w},{round((y + h) * 8 / 7) - top}')
    return ';'.join(done)


def row(k, clear, how, box, style, text, align='c'):
    clear, box = tall(clear), tall(box)
    out.append('\t'.join([f'cg_{k}_{k}', clear, how, box, style, align, text]))


def higher(rect, by=2):
    """The view is 7/8 as high as the texture: boxes read off it can miss the top pixels of the letters."""
    x, y, w, h = map(int, rect.split(','))
    return f'{x},{y - by},{w},{h + by}'


def label(k, clear, how, style, text, box=None, align='c'):
    row(k, clear, how, box or clear.split(';')[0], style, text, align)
    if style in ('-', 't_title', 't_faint') or ';' in clear or not how.startswith(('rows', 'copy:')):
        return      # t_title: the plate's curved edge is right above; t_faint: the message band is
    cells = out[-1].split('\t')
    cells[1] = higher(cells[1])
    if how.startswith('copy:'):
        x, y = map(int, how[5:].split(','))
        cells[2] = f'copy:{x},{y - 2}'
    out[-1] = '\t'.join(cells)


def columns(k, x0, x1, y0, y1, ref, slope=0.0):
    """Rebuild columns x0..x1-1 from clean ones (true pixels): `ref` is a column or a range to cycle through; with a
    slope the copy is sheared, so a slanted edge is continued."""
    refs = list(ref) if isinstance(ref, range) else [ref]
    for x in range(x0, x1):
        r = refs[(x - x0) % len(refs)]
        dy = round(slope * (r - x))
        out.append('\t'.join([f'cg_{k}_{k}', f'{x},{y0},1,{y1 - y0}', f'copy:{r},{y0 + dy}', '-', '-', 'c', '-']))


def tab(k, text, style, x0, x1, bottom, edge, ref, box, stop=None, above=0):
    """Erase a tab's lettering: each column is a clean column of the same tab, shifted along the slanted top edge
    (edge = x, y of one point on it and its slope). stop=(x, y): from x on another tab covers the rows below y.
    above: pixels the Japanese stuck out over the edge."""
    ax, ay, slope = edge
    refs = list(ref)
    for x in range(x0, x1):
        r = refs[(x - x0) % len(refs)]
        dy = round(slope * (r - x))
        top = round(ay + slope * (x - ax)) - 1
        plate = bottom > 100 and (x < 46 or 216 <= x < 240)      # L1 and R1 sit just above the tab
        if plate:
            top = max(top, 98)
        end = stop[1] if stop and x >= stop[0] else bottom
        # only the upper part follows the slant; lower down the tab's level bottom edge must stay level
        mid = min(max(top + 9, round(ay + slope * (r - ax)) + 3), end)
        if not plate:
            top -= above
        for y0, y1, sy in ((top, mid, top + dy), (mid, end, mid)):
            if y1 > y0:
                out.append('\t'.join([f'cg_{k}_{k}', f'{x},{y0},1,{y1 - y0}', f'copy:{r},{sy}', '-', '-', 'c', '-']))
    out.append('\t'.join([f'cg_{k}_{k}', '-', 'keep', box, style, 'c', text]))


def grey_tab(k, text, box):
    """The inactive tab is flat grey: paint its inside and redraw the slanted edge (true pixels)."""
    img = art2.rgba((art2.JP/f'cg_{k}_{k}.art2').read_bytes())
    grey = '#%02x%02x%02x' % tuple(int(v) for v in np.median(img[108:122, 34:41, :3].reshape(-1, 3), 0))
    for x in range(44, 122):
        edge = round(100 + 0.11 * (x - 100))
        end = round(109.5 - 0.11 * (x - 105)) if x >= 105 else 124      # down to the border of the orange tab
        top = max(edge, 98) if x < 46 else edge
        if x >= 106:        # the Japanese stuck out over the edge: paper from six rows above
            out.append('\t'.join([f'cg_{k}_{k}', f'{x},{edge - 5},1,5', f'copy:{x},{edge - 11}', '-', '-', 'c', '-']))
        for y0, y1, colour in ((top, top + 2, '#3a3430'), (top + 2, end, grey)):
            out.append('\t'.join([f'cg_{k}_{k}', f'{x},{y0},1,{y1 - y0}', f'fill:{colour}', '-', '-', 'c', '-']))
    out.append('\t'.join([f'cg_{k}_{k}', '-', 'keep', box, 't_tab_off', 'c', text]))


def sign(k):
    """The workshop sign behind the cat: the plate of signs.tsv cg_3626, 0.8 wide and 4 lower here."""
    src = art2.rgba((art2.JP/'cg_3626_3626.art2').read_bytes())
    plate = src.copy()
    for n, _, clear, how, *rest in gfx.rows('signs'):
        if _ == 'cg_3626_3626' and clear != '-':
            for c in clear.split(';'):
                gfx.background(plate, gfx.rect(c), how, src)
    here = art2.rgba((art2.JP/f'cg_{k}_{k}.art2').read_bytes())

    def placed(img):
        small = Image.fromarray(img, 'RGBA').resize((round(img.shape[1] * 0.8), img.shape[0]), Image.BILINEAR)
        base = Image.fromarray(here, 'RGBA').copy()
        base.alpha_composite(small, (0, 4))
        return np.asarray(base, int)

    before, after = placed(src), placed(plate)
    cat = (np.abs(before - here.astype(int))[..., :3].mean(2) > 45)
    cat[:, :198] = False
    changed = (np.abs(after - before).max(2) > 12) & ~cat
    colour = (after // 6) * 6 + 3
    for y in range(changed.shape[0]):
        x = 0
        while x < changed.shape[1]:
            if not changed[y, x]:
                x += 1
                continue
            end = x + 1
            while end < changed.shape[1] and changed[y, end] and (colour[y, end] == colour[y, x]).all():
                end += 1
            r, g, b = np.minimum(colour[y, x][:3], 255)
            out.append('\t'.join([f'cg_{k}_{k}', f'{x},{y},{end - x},1', f'fill:#{r:02x}{g:02x}{b:02x}', '-', '-',
                                  'c', '-']))
            x = end
    out.append('\t'.join([f'cg_{k}_{k}', '-', 'keep', '84,22,122,64', 't_sign', 'c', 'Synthesis|Workshop']))


def turned(k, cx, cy, length, style, text):
    """Vertical name: blank lines make the unrotated layer tall enough to turn without clipping."""
    row(k, '-', 'keep', f'{cx - length // 2},{cy - 50},{length},100', style, f'||{text}||')


# ---- battle cards (3917, 3918)
for k in (3917, 3918):
    label(k, '227,211,60,18', 'rows', 't_fight', 'Fight')
    label(k, '195,208,23,23', 'fill:#322317', 't_range', 'Near', '193,211,27,19')
    cut = k == 3918    # the result strip covers the lower part of the cards
    for x, name, cy, length, jh in ((62, 'Kurette', 225 if cut else 232, 34 if cut else 48, 50),
                                   (439, 'Maya', 224, 30, 30),
                                   (462, 'Murasaki', 225 if cut else 234, 34 if cut else 50, 52),
                                   (486, 'Rayre', 225 if cut else 229, 34 if cut else 40, 42)):
        w = 11
        label(k, f'{x},205,{w},{38 if cut else jh + 3}', 'rows', '-', '-')
        turned(k, x + w // 2 + 1, cy, length, 't_side', name)

for y, text in zip((274, 293, 312, 331, 350, 369), ('HP', 'Atk', 'Mag', 'Def', 'Res', 'Spd')):
    for x in (81, 348):
        w = 29 if text == 'Res' else 17
        label(3917, f'{x},{y - 8},{w},17', 'rows', 't_card', text, f'{x},{y - 8},{17 if text == "HP" else 22},17', 'l')
for y, text in ((350, 'Res'), (369, 'Spd')):    # below the strip on 3918
    for x in (81, 348):
        w = 29 if text == 'Res' else 17
        label(3918, f'{x},{y - 8},{w},17', 'rows', 't_card', text, f'{x},{y - 8},22,17', 'l')
label(3917, '219,307,24,17', 'rows', 't_hit', 'Hit')

# battle results: only the lettering goes, the emblems stay
for clear, style, text, box in (('28,270,58,35', 't_res1', 'Total|Victory', '20,268,74,40'),
                                ('120,274,57,36', 't_res2', 'Victory', '112,274,72,36'),
                                ('212,276,90,31', 't_res3', 'Draw', '212,274,90,34'),
                                ('338,280,56,31', 't_res4', 'Defeat', '330,280,72,32'),
                                ('431,270,57,35', 't_res5', 'Crushing|Defeat', '420,268,80,40')):
    label(3918, clear, 'cv', style, text, box)

# ---- main screen (3919)
label(3919, '79,11,12,13', 'cv', 't_cal', 'Yr', '79,11,14,13')
label(3919, '30,84,13,13', 'cv', 't_cal', 'Mo', '28,84,17,13')
label(3919, '94,57,13,11', 'cv', 't_cal_small', 'Day', '91,56,19,12')
label(3919, '132,19,16,21', 'fill:#f4f4f8', 't_sun', 'Sun', '129,21,22,19')
for x, y, w, text in ((60, 146, 35, 'Move'), (60, 167, 35, 'Shop'), (45, 188, 64, 'System'),
                      (188, 146, 35, 'Party'), (188, 167, 35, 'Info'), (188, 188, 35, 'End')):
    how = 'cols' if text == 'Move' else 'rows'
    label(3919, f'{x},{y},{w},17', how, 't_menu', text, f'{x - 6},{y},{w + 12},17')

# ---- ward panels (3920 Minato, 3921 Shibuya)
for k in (3920, 3921):
    label(k, '427,27,38,26', 'lift:#101010,#383010+2', 't_ribbon', 'Move', '427,27,38,26')
    label(k, '117,22,90,38', 'rows', 't_ward', 'Minato' if k == 3920 else 'Shibuya', '110,22,106,34')
    columns(k, 77, 130, 83, 110, range(134, 160))
    label(k, '-', 'keep', 't_label', 'Ruler', '76,75,54,19')
    tags = [(111, 46, 'Control'), (137, 33, 'Income' if k == 3920 else 'Power'), (163, 33, 'Building'),
            (189, 33, 'Dungeon')]
    for y, w, text in tags:
        columns(k, 37, 40 + w, round(y * 8 / 7) - 3, round((y + 19) * 8 / 7), 87 if text == 'Control' else 76)
        label(k, '-', 'keep', 't_label', text, f'37,{y},50,18', 'l')
label(3920, '106,163,111,17', 'rows', 't_value', 'Minato Tower', '106,162,150,17', 'l')
label(3920, '106,189,147,18', 'rows', 't_value', 'Minato Tower Storage', '103,189,154,17', 'l')
label(3921, '176,73,36,21', 'rows', 't_value', 'Ruu', '160,76,70,18')
label(3921, '106,163,56,17', 'rows', 't_value', 'Nanako Statue', '106,162,150,17', 'l')
label(3921, '106,189,112,18', 'rows', 't_value', 'Central Street', '106,189,150,17', 'l')
for n, (w, text) in {0: (76, 'Get Ready, Get Ready!'), 1: (170, 'Minato Tower Storage: Explore'),
                     3: (124, 'Invest in This Ward'), 4: (186, 'Restore Control of This Ward'),
                     5: (139, "Demolish This Ward's Building")}.items():
    y = (223, 249, 275, 302, 328, 354)[n]
    if n:
        label(3920, f'64,{y},{w},17', 'rows', 't_line', text, f'65,{y},191,17', 'l')
    else:       # the bar of the cursor ends in a dark curve on the left: no edge to blend from
        columns(3920, 65, 138, 253, 274, range(138, 142))
        label(3920, '-', 'keep', 't_line', text, f'65,{y},191,17', 'l')
label(3921, '64,249,141,17', 'rows', 't_line_off', 'Central Street: Explore', '65,249,191,17', 'l')
label(3921, '64,275,125,17', 'rows', 't_line', 'Attack This Ward', '65,275,191,17', 'l')

# ---- synthesis menu (3929, 3935)
for k in (3929, 3935):
    # further left than the Japanese: the cat's ear covers the window from x = 212
    label(k, '104,94,88,23', 'rows', 't_choice', 'Costume Synthesis', '49,97,156,20')
    label(k, '74,122,148,22', 'rows', 't_choice', 'Item Synthesis', '49,123,156,21')


# ---- item synthesis (3930-3934)
def item(k, x, y, w, text, style='t_line', wide=130, align='l'):
    # the left list: a blank stretch of the same row (the frame beside it is no clean edge to blend from)
    how = f'copy:{x + 98},{round((y - 9) * 8 / 7)}' if x == 32 else 'rows'
    label(k, f'{x - 2 if x == 32 else x - 1},{y - 9},{w + 1},19', how, style, text, f'{x},{y - 8},{wide},17', align)


for k in range(3930, 3935):
    label(k, '210,30,98,19', 'rows', 't_title', 'Item Synthesis', '190,32,138,16')
    if k < 3932:
        tab(k, 'Recipe|Synthesis', 't_tab', 42, 123, 124, (122, 103, 0.14), range(122, 129), '46,99,74,27', above=4)
        tab(k, 'Manual|Synthesis', 't_tab_off', 167, 234, 124, (163, 102, -0.116), range(161, 167), '168,99,68,26')
        tab(k, 'Materials', 't_tab_pink', 275, 314, 126, (325, 108, 0.27), range(315, 327), '272,103,58,20', above=5)
    else:
        grey_tab(k, 'Recipe|Synthesis', '45,99,60,26')
        tab(k, 'Manual|Synthesis', 't_tab', 167, 236, 124, (232, 93, -0.147), range(150, 165), '168,99,68,26')
    if k > 3932:
        tab(k, 'Result', 't_tab_pink', 383, 453, 127, (455, 108, 0.19), range(453, 459), '386,105,68,19', above=7)

for k in (3930, 3931):
    item(k, 32, 124, 45, 'Milk', 't_line_off')
    item(k, 32, 150, 45, 'Bad Bacteria')
    item(k, 278, 126, 46, 'Good Bacteria')
    item(k, 278, 152, 46, 'Pomegranate Fruit')
label(3931, '190,187,130,18', 'rows', 't_line', 'Made Bad Bacteria!', '100,187,312,18')
for y, text in zip((127, 153, 178, 204, 229), ['Good Bacteria'] * 2 + ['Pagoda Tree Fruit'] * 3):
    item(3932, 32, y, 66, text, wide=170)
for k in (3933, 3934):
    item(k, 32, 127, 50, 'Good Bacteria', 't_line_off')
    item(k, 32, 153, 66, 'Ordinary Cloth', wide=170)
    if k == 3933:
        item(k, 32, 178, 66, 'Ordinary Cloth', wide=170)
        item(k, 32, 204, 50, 'Pomegranate Fruit', wide=170)
        item(k, 271, 204, 50, 'Bad Bacteria')
    else:    # the rows under the message band show through it
        label(k, '31,168,66,12', 'rows', 't_faint', 'Ordinary Cloth', '32,170,170,17', 'l')
        label(k, '31,196,50,16', 'rows', 't_faint', 'Pomegranate Fruit', '32,196,170,17', 'l')
        label(k, '270,196,50,16', 'rows', 't_faint', 'Bad Bacteria', '271,196,130,17', 'l')
label(3934, '175,187,161,18', 'rows', 't_line', 'Made Aid-Band!', '100,187,312,18')


for k in (3929, 3935):
    sign(k)


# ---- costume synthesis
def stats(k):
    # The whole column at once: the old labels cast shadows above and below their own rows. The clean columns are the
    # empty paper right of the numbers, and the bars two dashes (16 pixels) further right.
    columns(k, 262, 291, 50, 182, range(381, 392))
    columns(k, 291, 302, 50, 182, range(307, 318))
    for y, text, style in ((56, 'Atk', 't_atk'), (78, 'Def', 't_def'), (101, 'Mag', 't_mag'), (124, 'Res', 't_res'),
                           (146, 'Spd', 't_spd')):
        label(k, '-', 'keep', style, text, f'264,{y - 9},30,18')
    for y in (73, 99, 125, 151, 177):                    # the dashed line under each row, five dashes on
        out.append('\t'.join([f'cg_{k}_{k}', f'262,{y},29,2', f'copy:302,{y}', '-', '-', 'c', '-']))
    label(k, '298,17,160,20', 'rows', 't_status', 'Costume Status', '296,18,164,18')
    tab(k, 'Auto Skills', 't_tab_off', 266, 345, 221, (346, 199, 0.157), range(344, 349), '265,199,84,22')
    tab(k, 'Battle Skills', 't_tab', 410, 492, 223, (450, 192, -0.146), range(400, 410), '410,198,82,23')
    label(k, '356,200,36,16', 'rows', 't_line', 'Ironclad', '330,199,88,17')


def prompt(k, x, y, w, text, wide):
    label(k, f'{x},{y},{w},16', 'rows', 't_help', text, f'{x},{y},{wide},16', 'l')


for k in (3936, 3938):
    label(k, '94,19,69,19', 'rows', 't_title', 'Costume Synthesis', '60,21,138,17')
    stats(k)

tab(3936, 'Costume', 't_tab', 57, 148, 93, (140, 71, 0.14), range(51, 58), '62,70,84,21', above=4)
for y, w, text in ((95, 57, 'Blazer'), (121, 87, 'Ironclad Sailor'), (146, 73, 'Tunic'), (172, 59, 'Ao Dai'),
                   (197, 59, 'Pajamas')):
    item(3936, 75, y, w, text, 't_costume', wide=132)
columns(3936, 37, 128, 384, 411, range(134, 160))
label(3936, '-', 'keep', 't_field', 'Worn By', '34,339,100,19')
label(3936, '169,340,31,18', 'rows', 't_value', 'Maya', '160,340,60,18')
prompt(3936, 342, 357, 24, 'OK', 25)
prompt(3936, 389, 357, 23, 'Back', 25)
prompt(3936, 436, 357, 58, 'Skill Info', 59)

for k in (3937, 3939):
    label(k, '226,29,65,19', 'rows', 't_title', 'Costume Synthesis', '190,31,138,17')
    tab(k, 'Materials', 't_tab', 187, 224, 96, (226, 73, 0.27), range(224, 237), '184,73,56,20', above=5)
    tab(k, 'Result', 't_tab_pink', 395, 462, 95, (465, 76, 0.19), range(462, 476), '394,73,70,20', above=7)
    label(k, '16,144,134,33', 'lift:#3a2410,#ffffff+1', 't_big', 'Costume', '14,143,138,34')
    label(k, '21,184,62,17', 'rows', 't_costume', 'Blazer', '23,184,120,17', 'l')
    item(k, 200, 99, 61, 'Red Cloth Scrap', wide=108)
    label(k, '393,91,45,17', 'rows', 't_line', 'Atk+1', '380,91,72,17')
    prompt(k, 416, 33, 23, 'OK', 24)
    prompt(k, 462, 33, 24, 'Back', 25)

tab(3938, 'Confirm Synthesis', 't_tab_pink', 69, 138, 96, (138, 76, 0.18), range(138, 148), '66,75,84,19', above=7)
for y, w, text in ((92, 61, 'Blazer'), (162, 61, 'Red Cloth Scrap'), (232, 61, 'Blazer')):
    label(3938, f'99,{y},{w},17', 'rows', 't_line', text, '66,%d,126,17' % y)
label(3938, '90,315,78,18', 'rows', 't_allset', 'All Set!', '88,314,82,20')
label(3938, '356,242,36,17', 'rows', 't_line', 'Ironclad', '330,242,88,17')
label(3938, '235,357,22,16', 'cols', 't_help', 'OK', '235,357,21,16', 'l')
prompt(3938, 281, 357, 23, 'Back', 24)
prompt(3938, 329, 357, 57, 'Skill Info', 58)
prompt(3938, 431, 357, 59, 'Character', 60)

# ---- roulette (3940)
label(3940, '69,232,113,19', 'rows', 't_stat_up', 'Stat Up', '69,232,113,19')
for x, w, text, box in ((42, 15, 'Atk', '40,264,19,17'), (81, 15, 'Def', '79,264,19,17'),
                        (119, 15, 'Mag', '117,264,19,17'), (149, 32, 'Res', '150,264,30,17'),
                        (196, 15, 'Spd', '194,264,19,17')):
    label(3940, f'{x},262,{w},21', 'lift:#101010+1', 't_orb', text, box)

(ROOT/'gfx/tutorial.tsv').write_text(
    '# tutorial screenshot pages; written by gfx/mk/tutorial.py\nkey\tclear\thow\tbox\tstyle\talign\ttext\n'
    + '\n'.join(out) + '\n', encoding='utf8')
print(len(out), 'rows')

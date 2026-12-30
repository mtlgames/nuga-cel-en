"""Every string of the game's tables in the menu window that shows it, on the built disc.

    python -X utf8 tools/menu_view.py [CASE ..]       default: all; needs work/states_en (tools/scene_tour.py)

Each case starts from the state of a real screen and swaps the text of its windows for the next strings
(tools/debug/swap.lua): the game's own renderer, font, position and scale. A case runs again only when its strings or
the engine changed.
  work/qa/run/view_CASE/    frames and log
  work/qa/tour/view_CASE/   sheets of the windows, cropped, at full size
  work/qa/cover/view_CASE/  the strings shown
"""
import hashlib
import sys
from functools import cache
from pathlib import Path

import textcov
import tour
import vwf
from tour import QA, ROOT, SCRIPTS, run_cmd, run_pool, sheet

STATES = ROOT/'work/states_en'
CODE = [ROOT/'tools/debug/swap.lua', ROOT/'tools/menu_view.py', *(ROOT/f for f in tour.ENGINE)]
S0 = b'#Speed[0]'


@cache
def table(name, box):
    """Bytes of every distinct English string of one kind, in table order."""
    return list(dict.fromkeys(raw for row, raw in textcov.rows()[0] if row['id'].startswith(name) and row['box'] == box))


def widest(strings, n):
    return sorted(strings, key=lambda raw: -vwf.measure(raw.decode('cp932'), 0.8))[:n]


def pages(strings, n):
    return [strings[i:i+n] for i in range(0, len(strings), n)]


def wide(number, size):
    """A number as the game writes it: full-width digits, right-aligned."""
    return str(number).rjust(size).translate({**{0x30+i: 0xFF10+i for i in range(10)}, 0x20: 0x3000}).encode('cp932')


def listing(before, names, after=b'#n'):
    return S0 + b'#LineH[29]#Scale[0.8]' + b''.join(before + n + after for n in names)


def costumes():
    line = b'#Color[0]#Width[0.9]#X[15]#I[299]#X[40]'
    price = b'#X[162]#Width[0.7]' + wide(99999, 7) + b'#n'
    return [{'WinStatusL2': listing(line, p, price)} for p in pages(table('sd_01', 'OriginCostume_name'), 9)]


def recipes():
    line = b'#Color[0]#Color[3]#X[15]#I[299]#X[40]'
    return [{'WinStatusL2': S0 + b'#LineH[29]#Scale[0.8]#Width[0.9]' + b''.join(line + n + b'#n' for n in p)}
            for p in pages(widest(table('sd_01', 'OriginCostume_name'), 16), 8)]


def items():
    names = table('sd_04', 'OriginItem_name')
    texts = table('sd_04', 'OriginItem_description') + table('sd_01', 'OriginCostume_description')
    lists = pages(names, 9)
    out = []
    for i, text in enumerate(texts):
        a, b = names[2*i % len(names)], names[(2*i+1) % len(names)]
        part = b'#X[637]#Width[0.5]' + '９９'.encode('cp932') + b'#X[661]' + '／９９'.encode('cp932') + b'#n'
        out.append({'ItemComList1': listing(b'#Color[0]#Width[0.9]', lists[i % len(lists)],
                                            b'#X[200]#Width[0.7]' + wide(99, 3) + b'#n'),
                    'WinTxtItemCom': S0 + b'#Scale[0.8]#LineH[29]#Pos[434,132]' + b''.join(
                        b'#Color[0]#Width[0.9]' + n + part for n in (a, b)),
                    'MW_ItemHelp': S0 + b'#Scale[0.8]#Color[9]' + text})
    return out


def skills():
    names = table('sd_03', 'OriginSkillAuto_name') + table('sd_11', 'OriginSkillBattle_name')
    texts = table('sd_03', 'OriginSkillAuto_description') + table('sd_11', 'OriginSkillBattle_description')
    lists = pages(names, 5)
    return [{'MkCharacterStatusWin': S0 + b'#LineH[20]#Scale[0.8]#Style[1]' + b''.join(
                b'#Color[0]' + n + b'#n' for n in lists[i % len(lists)]),
             'MW_CharacterStatus': S0 + b'#Scale[0.8]#Color[9]' + text} for i, text in enumerate(texts)]


def battle_skills():
    names = table('sd_11', 'OriginSkillBattle_name')
    ranges = [raw for _, raw in elf((0x38FC40, 0x38FC50))]
    texts = table('sd_11', 'OriginSkillBattle_target')
    frame = elf((0x38FC80, 0x38FC80))[0][1]

    def panel(i, text):
        at = iter((b'64', b'2', b'10', b'72', b'117', b'72', b'14', b'98'))
        words = iter((ranges[i % len(ranges)], wide(4, 1), text))       # no skill costs more than 4 (sd_11 +0x9C)
        return textcov.FORMAT.sub(lambda m: next(words if m[0] == b'%s' else at), frame)

    return [{'WinBtItemTxt': panel(i, t),
             'NGB_ItemSelect': S0 + b'#LineH[21]#Scale[0.75]#Style[1]#Color[0]#Width[0.9]' + names[i % len(names)] + b'#n'}
            for i, t in enumerate(texts)]


def item_effects():
    names = table('sd_04', 'OriginItem_name')
    return [{'WinBtItemTxt': S0 + b'#Pos[53,1]#Scale[0.8]Item#Pos[70,27]Recovery#Pos[14,98]#Scale[0.8]' + t}
            for t in table('sd_04', 'OriginItem_effect')] if names else []


def battle_lists():
    gear = widest(table('sd_01', 'OriginCostume_name'), 12)
    slots = ['t_mj_skill_00', 't_mj_skill_01', 't_mj_skill_02', 't_mj_skill_sp']
    return [{w: S0 + b'#Color[7]#I[299]' + n for w, n in zip(slots, p)} for p in pages(gear, 4)]


def names():
    people = (table('sd_00', 'OriginChara_name') + table('sd_09', 'OriginRandName_name')
              + table('sd_19', 'OriginRoulette_name') + table('sd_06', 'OriginClassified_label'))
    weapons = table('sd_05', 'OriginWeapon_name')
    wear = widest(table('sd_01', 'OriginCostume_name'), 20)
    return [{'WinStatusL2': S0 + b'#LineH[29]#Scale[0.8]#Style[1]' + b''.join(b'#Color[0]' + n + b'#n' for n in p),
             'WinStatusL1': S0 + b'#Style[0]#Scale[0.8]#Width[0.85]#Pos[246,64]' + weapons[i % len(weapons)]
             + b'#Pos[246,94]' + wear[i % len(wear)]}
            for i, p in enumerate(pages(list(dict.fromkeys(people)), 8))]


def wards():
    titles = pages(table('sd_13', 'OriginEvent_title'), 6)
    values = pages(list(dict.fromkeys(
        table('sd_07', 'OriginArea_name') + table('sd_08', 'OriginFacilities_name')
        + table('sd_10', 'OriginDungeonPreset_name') + table('sd_02', 'OriginArmy_name')
        + table('sd_02', 'OriginArmy_note'))), 2)
    out = []
    for i in range(max(len(titles), len(values))):
        rows, two = titles[i % len(titles)], values[i % len(values)]
        out.append({'menu_window': S0 + b'#Scale[0.75]' + b''.join(
                        b'#Pos[32,%d]' % (6+30*k) + n for k, n in enumerate(rows)),
                    'menu_state_window': S0 + b'#Scale[0.9]' + b''.join(
                        b'#Pos[82,%d]' % (130+30*k) + n for k, n in enumerate(two))})
    return out


def helps(small):
    texts = [raw for raw in table('sd_18', 'tooltip') if (b'#Scale[0.75]' in raw) == small]
    return [textcov.SPEED.sub(S0, raw) for raw in texts]


def map_help():
    texts = helps(True) + [S0 + b'#Scale[0.75]' + t for t in table('sd_08', 'OriginFacilities_description')]
    return [{'message_window': t} for t in texts]


def tips():
    return [{'menu_text_window': t} for t in helps(False)]


def cards():
    texts = [raw for row, raw in textcov.rows()[0] if row['box'] == 'memory_card' and row['offset'] < 0x383C60]
    slots = [raw for _, raw in elf((0x383C60, 0x383CA0))]        # a slot without a game, or with a broken one
    return ([{'mcMessWin04': S0 + b'#Color[0]#Scale[0.8]' + t} for t in texts]
            + [{'mcMessWin04': t} for t in slots])


def asks():
    """The questions of the map, one line over Yes / No."""
    return [{'menu_q_window': textcov.SPEED.sub(S0, raw)} for row, raw in textcov.rows()[0]
            if row['box'] == 'tooltip' and '#Scale[0.75]' in row['jp'] and '#n' not in row['jp']]


# Widest words the game can put into a message, for each %s in turn.
FILL = {0x38D600: (b'Vara Noir', b'Setagaya'), 0x38D620: (b'Setagaya',), 0x38D6E0: (b'Vara Noir',),
        0x38E690: (b'Super Sketchy Herb',), 0x38ECC0: (b'Super Sketchy Herb',), 0x38E670: (b'Old School Suit (Tag)',),
        0x38F170: (b'Harrietta',), 0x38E5E0: (b'Harrietta', b'Old School Suit (Tag)'),
        0x38E630: (b"Harrietta's ", b'Setagaya', b'99')}


def filled(row, raw):
    words = list(FILL.get(row['offset'], ()))
    person = [b"Harrietta's "] if raw.startswith(b'%s') and not words else []
    words = person + words + ['９９９'.encode('cp932')]*3
    return textcov.FORMAT.sub(lambda m: words.pop(0), raw)


def elf(*ranges):
    return [(row, raw) for row, raw in textcov.rows()[0]
            if row['id'].startswith('elf_') and any(a <= row['offset'] <= b for a, b in ranges)]


def notices():
    """Messages in the band across the screen: day's end, dungeon, items, workshop, party, new goods in the shop."""
    texts = [filled(row, raw) for row, raw in elf((0x38D600, 0x38D780), (0x38E5E0, 0x38E8F0), (0x38EBE0, 0x38ECC0),
                                                  (0x38F150, 0x38F190))]
    out = [{'EmployErrMess': S0 + b'#Scale[0.8]' + t} for t in texts + table('sd_14', 'OriginItemRelease_notice')]
    own = elf((0x38FE00, 0x38FE00), (0x38FE90, 0x38FE90), (0x3907E0, 0x390820))       # dungeon, places not ready
    return out + [{'EmployErrMess': S0 + filled(row, raw)} for row, raw in own]


def map_panel():
    """The list of a ward's actions and the panel with an action's price, each with every text it can hold."""
    actions = [raw for _, raw in elf((0x390860, 0x390910))]
    helps = [raw for _, raw in elf((0x390930, 0x390A60))]
    prices = [raw for _, raw in elf((0x391560, 0x3915B0))]
    buttons = [raw for _, raw in elf((0x391490, 0x391510))]
    body = lambda raw, head: textcov.FORMAT.sub(lambda m: head if m[0] == b'%s' else b'0', raw)
    out = []
    for i in range(max(len(helps), len(actions))):
        lines = pages(actions, 6)[i % len(pages(actions, 6))]
        out.append({'menu_window': S0 + b'#Scale[0.75]' + b''.join(
                        b'#Pos[32,%d]' % (6+30*k) + (b'Grand Ginza' + t if t.startswith(b':') else t)
                        for k, t in enumerate(lines)),
                    'menu_other_window': body(buttons[1 + i % 2], b'#Scale[0.8]#Pos[0,5]' + helps[i % len(helps)]),
                    'menu_other_sel_window': body(prices[i % len(prices)], b'#Scale[0.9]#Speed[0]#LineH[28]')})
    return out


def heroes():
    """The names of the Random button, letter by letter in their boxes."""
    given = table('sd_12', 'OriginHeroRandomName_given')
    family = table('sd_12', 'OriginHeroRandomName_surname')
    out = []
    for i in range(max(len(given), len(family))):
        text = S0 + b'#Scale[1.0]'
        for x, name in ((77, family[i % len(family)]), (252, given[i % len(given)])):
            text += b''.join(b'#Pos[%d,51]%c' % (x + 22.5*k, c) for k, c in enumerate(name))
        out.append({'name_input_window': text})
    return out


def battle_notes():
    """Refusals and the orders of the wardrobe, in the two title lines of a battle window."""
    heads = [raw for _, raw in elf((0x393000, 0x393000), (0x393120, 0x393150), (0x393280, 0x393320))]
    lines = [raw for _, raw in elf((0x392F88, 0x392FE8), (0x393080, 0x393090), (0x3931B0, 0x3931B0))]
    color = lambda raw: raw if raw.startswith(b'#') else S0 + b'#Color[7]' + raw
    return [{'taka_font_data': color(heads[i % len(heads)]), 't_mj_cha_syou': color(lines[i % len(lines)])}
            for i in range(max(len(heads), len(lines)))]


TOGGLE = '4 down;12 -|4 up;12 -'
# name: (state, strings, route to the screen, routes that redraw it, crop x,y,w,h, sheet columns, sheets hold)
CASES = {
    'costumes': ('shop_buy', costumes, '4 -', TOGGLE, '0,40,330,380', 3, 6),
    'recipes': ('synth_costume', recipes, '4 -', TOGGLE, '0,90,330,320', 3, 6),
    'items': ('synth_item', items, '4 -', TOGGLE, '0,40,640,420', 2, 6),
    'skills': ('party_status', skills, '20 -;4 triangle;90 -', TOGGLE, '0,250,640,230', 2, 12),
    'battle_skills': ('battle_skill', battle_skills, '20 -;4 down;30 -;4 triangle;100 -', '4 down;14 -|4 up;14 -',
                      '220,240,200,240', 5, 10),
    'battle_lists': ('battle', battle_lists, '20 -;4 down;18 -;4 down;18 -;4 down;18 -;4 circle;90 -', '10 -',
                     '220,240,200,240', 5, 10),
    'names': ('shop_tryon', names, '4 -', TOGGLE, '0,40,330,400', 3, 6),
    'wards': ('map_move', wards, '10 -', '4 cross;60 -;4 circle;80 -', '0,70,330,410', 3, 6),
    'map_help': ('map_move', map_help, '10 -;4 down;30 -;4 down;30 -', '4 down;30 -|4 up;30 -', '320,330,320,150', 3, 24),
    'tips': ('world_map', tips, '10 -', '4 down;16 -|4 up;16 -', '0,296,400,130', 3, 30),
    'cards': ('load_menu', cards, '10 -', '4 circle;70 -', '0,340,640,140', 2, 12),
    'asks': ('map_move', asks, '10 -;4 down;40 -;4 circle;100 -', '4 cross;60 -;4 circle;80 -', '330,290,310,130', 3, 24),
    'notices': ('world_map', notices, '20 -;4 right;24 -;4 circle;60 -;4 down;24 -;4 right;24 -;4 circle;100 -',
                '4 circle;50 -;4 circle;70 -', '0,170,640,140', 2, 12),
    'map_panel': ('map_move', map_panel, '10 -;4 down;40 -;4 down;40 -;4 down;40 -;4 circle;100 -',
                  '4 cross;80 -;4 circle;100 -', '0,0,640,480', 1, 3),
    'heroes': ('name_entry', heroes, '4 -', '4 select;14 -', '110,20,410,90', 4, 40),
    'battle_notes': ('battle', battle_notes, '20 -;4 down;18 -;4 down;18 -;4 down;18 -;4 circle;90 -',
                     '4 cross;50 -;4 circle;80 -', '220,220,200,260', 5, 10),
    'item_effects': ('battle_skill', item_effects, '20 -;4 down;30 -;4 triangle;100 -', '4 down;14 -|4 up;14 -',
                     '220,240,200,240', 5, 10),
}


def steps(name):
    out = []
    for i, step in enumerate(CASES[name][1](), 1):
        out += [f'{i}\t{window}\t{text.hex()}' for window, text in step.items()]
    return '\n'.join(out) + '\n'


def play(name):
    state, _, enter, keys, crop, cols, hold = CASES[name]
    out = QA/'run'/f'view_{name}'
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.png'):
        old.unlink()
    (out/'swap.tsv').write_text(steps(name), encoding='ascii', newline='\n')
    count = len(CASES[name][1]())
    code = run_cmd([sys.executable, '-X', 'utf8', str(Path(SCRIPTS)/'emu.py'), str(tour.ISO['']), '--out', str(out),
                    '--state-in', str(STATES/f'{state}.p2s'), '--script', str(CODE[0]),
                    '--var', f"SWAP_FILE=[[{(out/'swap.tsv').as_posix()}]]", '--var', f"ENTER='{enter}'",
                    '--var', f"KEYS='{keys}'", '--frames', str(400+count*260), '--timeout', '900'], out/'emu.log', 1000)
    shots = sorted(out.glob('s0*.png'))
    if code == 0 and len(shots) != count:
        code = 5
    if code == 0:
        dest = QA/'tour'/f'view_{name}'
        dest.mkdir(parents=True, exist_ok=True)
        for old in dest.glob('*.png'):
            old.unlink()
        for i, part in enumerate(pages(shots, hold), 1):
            sheet(part, dest/f'sheet_{i:02d}.png', '--crop', crop, '--cols', str(cols), '--max', str(hold))
        textcov.cover(f'view_{name}', [out])
    return code


def recipe(name):
    h = hashlib.sha1(steps(name).encode())
    for path in CODE:
        h.update(path.read_bytes())
    return h.hexdigest()


def main():
    chosen = sys.argv[1:] or list(CASES)
    result = run_pool(chosen, play, workers=4, key=recipe, marker=lambda n: QA/'run'/f'view_{n}'/'done', retries=1)
    for name, how in result.items():
        print(name, how)
    return any(how.startswith('FAIL') for how in result.values())


if __name__ == '__main__':
    sys.exit(main())

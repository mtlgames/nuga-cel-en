"""Menus, fights and everything the game shows between scenes, played on the built disc and on the Japanese one.

    python -X utf8 tools/flows.py [--jp] [CASE ..]      default: all cases on the built disc (a glob works)
    python -X utf8 tools/flows.py --list

A case starts from a scene state (work/states_en, work/states; made by scene_states.py, see AGENTS.md), from a save
of SAVES loaded on a cold boot, or from the cold boot itself (state None), and follows a plan. Steps of a plan:
  D U L R O X T S    d-pad, circle, cross, triangle, square; also L1 R1 L2 R2 START SELECT
  D:60               the same, then 60 frames of rest (24 without a number); w60 only the rest
  !                  a shot; ~400 circle every 24 frames for 400 frames; START+T buttons together, T@90 held 90 frames
A case runs again when the disc, its state or its plan changed.
  work/qa/run/flow_CASE/   frames and log (run_jp/ on the Japanese disc)
  work/qa/tour/flow_CASE/  sheet_*.png, one column of whole screens; tour_jp/ the same shots in Japanese
  work/qa/cover/flow_CASE/ the strings shown
"""
import argparse
import hashlib
import re
import sys
from fnmatch import fnmatch
from functools import cache
from pathlib import Path

import textcov
import tour
from tour import QA, ROOT, SCRIPTS, run_cmd, run_pool, sheet

STATES = {'': ROOT/'work/states_en', '_jp': ROOT/'work/states'}
LUA = [ROOT/'tools/debug/textlog.lua', ROOT/'tools/debug/flow.lua', ROOT/'tools/debug/loads.lua']
# Attack 999: +D4 of a fighter, 540 apart, three girls first. Writing the hit points does nothing: the screen and the
# damage code use another copy.
STRONG_ALLIES = 'b+D4=999;b+614=999;b+B54=999'
STRONG_ENEMIES = 'b+1094=999;b+15D4=999;b+1B14=999;b+10A4=999;b+15E4=999;b+1B24=999'
TIRED = 's+128=1;s+130=1;s+24C=1;s+254=1;s+370=1;s+378=1'   # HP and fatigue of the first three girls
KEYS = {'D': 'down', 'U': 'up', 'L': 'left', 'R': 'right', 'O': 'circle', 'X': 'cross', 'T': 'triangle', 'S': 'square'}

# Options of tools/debug/save.py on work/saves/base.ps2. With all 30 girls or 99 costumes both discs die on the world map
# (the made-up records, not a limit of the translation).
SAVES = {
    'stress_full': ['--stress', '25,60', '--surname', 'WWWWWW', '--given', 'WWWWWW', '--money', '999999',
                    '--date', '3000-12-28', '--elapsed', '154', '--max-stats', '--unlock-gallery'],
    'stress_narrow': ['--stress', '6,12', '--surname', 'i', '--given', 'l', '--money', '1',
                      '--date', '3000-08-01', '--elapsed', '5'],
}
CONTINUE = ('600 -;4 start;200 -;4 start;200 -;4 start;200 -;4 start;200 -;4 start;200 -;4 start;300 -;6 circle;260 -;'
            '6 circle;60 -;6 left;30 -;6 circle;260 -;6 circle;550 -')

# name: (state, plan[, words written every frame[, words written once]])
CASES = {
    # fights
    'fight': ('battle', 'O:60 ! O:60 ! O:120 ! w200 ! w200 !'),
    'items': ('battle', 'U:18 U:18 U:18 O:80 ! T:80 ! X:30 L1:40 !'),
    'form': ('battle', 'U:18 U:18 O:80 ! O:60 ! X:60 X:60 D:20 O:80 ! O:100 !'),
    'runaway': ('battle', 'U:18 O:80 ! L:20 O:200 ! w200 !'),
    'details': ('battle', 'S:90 ! R1:60 ! X:60 D:18 D:18 D:18 O:80 ! R1:40 ! R1:40 ! R1:40 ! T:80 !'),
    'clothes': ('battle', 'D:18 D:18 D:18 O:80 ! R:40 ! S:40 ! SELECT:40 ! L2:40 ! T:40 ! O:30 !'),
    'items_none': ('battle', 'U:18 U:18 U:18 O:80 R1:40 ! R1:40 ! R1:40 ! O:20 ! w40 !'),
    'items_some': ('battle', 'U:18 U:18 U:18 O:80 ! T:80 ! D:40 ! D:40 ! T:60 ! O:80 !', '',
                   's+E050=4;s+D0B4=36;s+D0B8=46;s+D0BC=52;s+D0C0=30'),
    'skill_info': ('battle_skill', 'D:40 T:90 ! D:40 ! D:40 !'),
    'defend': ('battle', 'D:18 D:18 O:80 ! O:80 ! w120 !'),
    'lose': ('battle', '~1500 ! ~200 ! ~200 ! ~200 ! ~200 ! ~300 !', STRONG_ENEMIES),
    'levelup': ('battle', '~1300 ! ~100 ! ~100 ! ~100 ! ~100 ! ~100 ! ~200 ! ~300 !',
                STRONG_ALLIES, 's+124=99;s+248=99;s+36C=99'),
    # shop
    'shop_tips': ('shop_menu', 'D:300 ! D:300 ! D:300 ! D:300 !'),
    'shop_buy': ('shop_buy', 'T:70 ! T:40 O:80 ! L:30 O:150 ! O:90 ! X:200 !'),
    'shop_sell': ('shop_sell', 'R1:70 ! O:70 ! L:30 O:150 ! O:90 !'),
    'shop_tryon': ('shop_tryon', 'O:90 ! O:90 ! L:30 O:150 !'),
    'shop_mend': ('shop_menu', 'D D D D O:150 ! O:90 ! L:30 O:150 !', '', 's+E090=3;s+E0F8=3'),
    'synth_menu': ('shop_menu', 'D D D O:400 ! D:300 !'),
    'synth_costume': ('synth_costume', 'O:90 ! O:120 ! O:150 ! w200 !'),
    # The costume's type before the synthesis is overwritten: another type after it opens the roulette of its bonus.
    'synth_roulette': ('synth_costume', 'O:90 O:120 O:150 ! w100 ! w100 ! O:60 ! w200 ! O:200 ! O:200 !', '194A34C=99'),
    'synth_recipe': ('shop_menu', 'D D D O:400 D:60 O:200 ! O:120 ! O:150 ! O:200 !', '',
                     's+E050=6;s+D0B4=75;s+D0B8=101;s+D0BC=75;s+D0C0=101;s+D0C4=75;s+D0C8=101'),
    # Nothing made yet, only the materials: the line under the list names the two that are mixed first.
    'synth_mix': ('shop_menu', 'D D D O:400 O:200 ! O:120 ! w60 ! D:60 !', '',
                  's+E050=6;s+D0B4=75;s+D0B8=101;s+D0BC=75;s+D0C0=101;s+D0C4=75;s+D0C8=101'),
    'synth_item': ('synth_item','O:90 ! R1:70 ! O:60 ! D:40 O:90 ! L:30 O:200 ! w200 !'),
    # party
    'status': ('party_status', 'T:80 ! X:40 R2:70 ! S:60 ! R2:70 !'),
    'equip': ('party_equip', 'T:80 ! X:40 D:40 O:80 ! R1:60 ! SELECT:180 !'),
    'roulette': ('party_recruit', 'O:60 ! w60 ! O:60 ! O:60 ! O:60 ! w300 !'),
    'roulette2': ('party_recruit', 'D:30 O:120 ! X:120 D:30 O:120 !'),
    'dismiss': ('party_dismiss', 'O:90 ! L:30 O:200 ! O:200 !'),
    'heal': ('party_heal', 'w200 ! D:300 ! D:300 ! D:300 ! O:90 ! L:30 O:300 !', '', TIRED),
    'heal_hp': ('party_heal', 'D:180 O:90 ! X:180 D:180 O:90 !', '', TIRED),
    'heal_one': ('party_heal', 'O:100 ! R1:80 ! O:300 !', '', TIRED),
    # map
    'map_wards': ('map_move', 'X:80 ! R:90 ! U:90 ! L:90 !'),
    'map_tips': ('map_move', 'D:60 ! D:60 ! D:60 ! D:60 !'),
    'map_invest': ('map_move', 'D D D O:100 ! L:30 O:200 ! w120 !'),
    'map_restore': ('map_move', 'D D D D O:100 ! L:30 O:150 !'),
    'map_demolish': ('map_move', 'D D D D D:60 ! O:100 ! O:100 ! L:30 O:200 ! w200 !'),
    'map_attack': ('map_move', 'X:80 R:90 O:120 ! D D:40 ! O:300 ! L:30 O:400 ! L:30 O:60 ! w60 ! w60 ! w60 ! w60 ! w100 !'
                               ' w200 ! w300 !'),
    'map_ruled': ('map_move', 'X:80 L:90 O:120 ! D D:40 !'),
    'map_explore': ('map_move', 'D:40 O:100 ! U:30 O:400 ! w200 ! O:60 ! O:60 O:120 ! START:120 ! L:30 O:500 ! w300 !'),
    'info': ('info_menu', 'R:80 ! U:80 ! O:90 !'),
    'endday': ('world_map', 'D D R O:120 ! O:300 ! O:200 ! O:200 ! O:200 ! ~500 ! ~500 ! ~500 !'),
    'endday_none': ('world_map', 'D D R O:150 O:150 U:40 ! O:150 ! w100 ! w100 ! w100 ! w100 ! w200 ! w200 !'),
    'party_menu': ('world_map', 'R O:200 ! D:260 ! D:260 ! R:260 !'),
    'system_menu': ('world_map', 'D D O:200 ! D:260 ! R:260 ! U:260 !'),
    'dungeon': ('dungeon', 'w60 ! O:90 ! X:60 D O:90 ! X:60 D O:90 !'),
    'dungeon_out': ('dungeon', 'D D D O:120 ! O:120 ! w200 !'),
    # title and system
    'options': ('system_options', 'L:30 ! D:30 L:30 ! D:30 L:30 ! D D D D:30 O:90 !'),
    'title': ('title', '! R:40 ! R:40 ! L L L:40 !'),
    'gal_costume': ('gallery', 'O:150 ! D:60 ! O:120 !'),
    'gal_cg': ('gallery', 'D:40 O:150 ! R:60 ! O:120 !'),
    'gal_ending': ('gallery', 'D:40 D:40 O:150 ! D:60 !'),
    'names': ('name_entry', '! START:80 ! X:60 SELECT:60 ! START:80 ! X:60 X:80 ! O:80 !'),
    'names_modes': ('name_entry', 'U:40 ! O:60 ! U:40 R:40 ! O:60 !'),
    'names_symbols': ('name_entry', 'D D D D D D R R:30 O:40 ! D D D D L L:30 O:40 !'),
    'names_kanji': ('name_entry', 'D D D D D D R R:30 O:40 D D D D L:30 O:40 !'),
    # one name instead of two: a mode no script of the game was found to use
    'name_single': ('@name_entry', '@1300 =394204=1 =1983F44=1 w20 O O O O:60 ! START:90 !', '', '',
                    {'GIVE': '7:113-113=116'}),
    'gal_faces': ('gallery', 'O:150 ' + ('R2:20 '*12 + '! R1:40 ')*8),
    'heal_tired': ('party_heal', 'D D:240 O:120 ! L:30 O:300 !', '', TIRED),
    'debug_sprite': ('debug_menu', 'D D O:200 ! D O:120 ! D O:120 ! D O:120 ! D O:120 ! D O:120 !'),
    'debug_battle': ('debug_menu', 'D D D O:200 ! O:120 ! O:120 ! O:120 ! O:120 !'),
    'debug_script': ('debug_menu', 'D O:120 ! D O:120 !'),
    'tutorial_synth': ('ev_synth_tut', 'w200 ! O:200 ! O:200 ! O:200 ! O:200 ! O:200 ! O:200 !'),
    'tv_mode': (None, 'T+X@900:60 ! w200 !'),
    'tv_progressive': (None, 'T+X@900:60 D:30 O:200 ! L:30 O:300 !'),
    # leftover scripts of the menu archive, entered line by line ("&member", offsets of the lines)
    'script_502': ('&502', '10116'),
    'script_599': ('&599', '5032 5132 5220'),
    # the widest and the emptiest saves
    'stress_map': ('stress_full', '! O:120 ! X:80 D O:400 !'),
    'stress_buy': ('stress_full', 'D O:240 O:150 ! R1:70 ! O:80 ! O:120 !'),
    'stress_sell': ('stress_full', 'D O:240 D D O:150 ! D D D D D D D D D D ! R1:70 ! O:80 ! O:120 !'),
    'stress_synth': ('stress_full', 'D O:240 D D D O:200 D O:150 ! O:90 ! O:90 ! O:200 ! w200 !'),
    'stress_costume': ('stress_full', 'D O:240 D D D O:200 O:150 ! O:90 ! O:90 ! O:90 ! O:200 !'),
    'stress_party': ('stress_full', 'R O:60 O:180 ! D D D D D D ! O:150 ! S:60 !'),
    'stress_equip': ('stress_full', 'R O:60 R O:180 ! O:150 ! D D D D D D ! T:80 !'),
    'stress_dismiss': ('stress_full', 'R O:60 D R O:180 ! D D D D D:300 ! O:90 !'),
    'stress_info': ('stress_full', 'D R O:120 !'),
    'stress_save': ('stress_full', 'D D O:60 O:300 ! O:200 !'),
    'narrow_map': ('stress_narrow', '! D O:400 ! O:150 ! O:90 !'),
    'narrow_party': ('stress_narrow', 'R O:60 O:180 ! O:150 !'),
}
# Every scene of the debug tool from a cold boot ("@name"): what a screen draws while it opens, with fresh textures.
SCENES = {row[0]: row[1:] for row in (line.split('\t') for line in (ROOT/'tools/debug/scenes.tsv').read_text(
    encoding='utf8').splitlines() if line and not line.startswith('#'))}
# The hit sound of every skill: number N in place of the first skill of the second and third girl (skill N plays
# 11EFFECT N). The first one, Piyo, is a "Scatterbrain": she forgets her orders.
HIT_SOUNDS = [1, 2, 3, 6, 7, 8, 9, 12, 14, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27, 28]
# A moving picture: many shots, the ones that changed on one sheet.
FILM = {'crop': '0,0,640,300', 'div': 2, 'cols': 5, 'hold': 200, 'options': ['--changed', '0.12']}
CASES.update({f'effect_{n}': ('battle', 'O:50 O:50 D:18 O:60 O:50 O:50 D:18 O:60 O:50 O:50 w330' + ' w8 !'*125,
                                f'b+F4={n};b+634={n}', '', FILM) for n in HIT_SOUNDS})
# These four ask for a target the plan does not give: skill 21 plays with their archive in place of its own.
CASES.update({f'effect_{n}': (*CASES['effect_21'][:4], FILM | {'GIVE': f'11:21-21={n}'}) for n in (2, 19, 23, 28)})
# Frames after the scene's proof shot until the English line is typed out and its choices are up.
TYPING = {'ev_dialogue': 550, 'ev_ending_bad': 150, 'ev_prologue': 150, 'party_heal': 200}
CASES.update({f'open_{name}': (f'@{name}', f'@{int(row[1] or 1800) + TYPING.get(name, 0)} !')
              for name, row in SCENES.items()})
CASES['open_ev_choice'] = ('@ev_choice', '@1450 O:90 !')
CASES['typing_skip'] = ('@ev_dialogue', '@1160 O:20 !')      # a press shows the rest of the line at once
# Drawn text that depends on the place, the army or the outcome: the game is handed one entry after the other of the
# same kind (GIVE, tools/debug/loads.lua). Last field: variables for the scripts, "crop", "cols", "hold" for the sheets.
PLATE = {'crop': '0,0,640,120', 'cols': 2, 'hold': 14}
CASES.update({
    'plates_ward': ('map_move', 'X:80 ' + 'R:120 O:60 ! X:60 L:120 O:60 ! X:60 '*14, '', '', PLATE | {'GIVE': '3:3601-3628'}),
    'plates_area': ('map_move', 'D:40 ' + 'O:100 U:30 O:240 ! X:200 '*33, '', '', PLATE | {'GIVE': '1:250-282'}),
    'armies': ('map_move', 'D D D ' + 'O:100 ! X:100 '*25, '', '',
               {'GIVE': '7:200-225=201,202,203,204,205,206,207,208,209,210,211,212,213,214,215,216,217,218,219,220,221,'
                        '222,223,224,225', 'PANEL': 4, 'crop': '0,250,330,230', 'cols': 4, 'hold': 28}),
    'map_build': ('map_move', 'D D D O:160 !', '', '', {'PANEL': 2}),
})
CASES.update({f'stage_{n}': ('@battle', '@1150 !', '', '', {'GIVE': f'4:1-99={n}'}) for n in (1, 5, 7, 8, 9, 13)})
CASES.update({f'result_{n}': ('@battle_result', '@3000 ! @3200 !', '', '', {'GIVE': f'6:20-24={n}'}) for n in range(20, 25)})
CASES.update({f'hit_{n}': ('battle', 'O:50 O:50 O:50 O:50 O:50 O:50 w200' + ' w8 !'*60, '', '',
                           FILM | {'GIVE': f'11:100-107={n}'}) for n in (100, 104, 105, 106)})
CASES.update({f'dungeon_{n}': ('@dungeon', '@800 !', f's+10F28={n};s+11F34/440=-1') for n in (1, 2, 3, 4, 5, 6, 7, 15)})
CASES.update({f'scenery_{n}': ('@ev_dialogue', '@1010 ! @1700 !', '', '', {'GIVE': f'3:3001-3899={n}'})
              for n in (3203, 3301, 3308, 3314, 3315, 3319, 3329, 3340)})
# Pages with screenshots of the menus. No script that shows them was found: they stand in for a background.
CASES.update({f'tutorial_{n}': ('@ev_dialogue', '@1000 ! @1010 !', '', '', {'GIVE': f'3:3001-3899={n}'})
              for n in (*range(3917, 3922), *range(3929, 3941))})


def compile_plan(plan):
    """The plan in flow.lua's own words; the shots get the names s01, s02, .."""
    out, n = ['20 -'], 0
    for token in plan.split():
        if token == '!':
            n += 1
            out.append(f'!s{n:02d}')
        elif token[0] in '~@=':
            out.append(token)
        elif re.fullmatch(r'w\d+', token):
            out.append(f'{token[1:]} -')
        else:
            keys, _, rest = token.partition(':')
            keys, _, hold = keys.partition('@')
            out += [f'{hold or 4} ' + '+'.join(KEYS.get(k, k.lower()) for k in keys.split('+')), f'{rest or 24} -']
    return ';'.join(out), [f's{i:02d}' for i in range(1, n+1)]


def run_dir(name, side=''):
    return QA/f'run{side}'/f'flow_{name}'


def emu(iso, out, *options, frames='30000'):
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.png'):
        old.unlink()
    return run_cmd([sys.executable, '-X', 'utf8', str(Path(SCRIPTS)/'emu.py'), str(iso), '--out', str(out),
                    *map(str, options), '--frames', frames, '--timeout', '600'], out/'emu.log', 700)


def make_save(name):
    """The edited save, loaded from the title of a cold boot, as a state on the world map."""
    card = ROOT/f'work/saves/en/{name}.ps2'
    code = run_cmd([sys.executable, '-X', 'utf8', str(ROOT/'tools/debug/save.py'), str(ROOT/'work/saves/base.ps2'),
                    '-o', str(card), '--english', *SAVES[name]], QA/f'run/{name}.log', 60)
    out = QA/'run'/name
    code = code or emu(tour.ISO[''], out, '--sav', card, '--route-str', CONTINUE, '--state-out',
                       STATES['']/f'{name}.p2s', '--script', LUA[0], frames='5200')
    if code == 0 and not list(out.glob('*.png')):
        code = 5
    return code


def play(name, side=''):
    state, plan, poke, once, extra = CASES[name] + ('', '', '', '', {})[len(CASES[name]):]
    out = run_dir(name, side)
    if state and state[0] == '&':
        code = emu(tour.ISO[side], out, '--script', LUA[0], '--script', ROOT/'tools/debug/play_event.lua',
                   '--var', 'SLOT=1', '--var', f'EVENT={state[1:]}', '--var', 'ARMED=true',
                   '--var', "JUMPS='" + ','.join(f'{p}:{p}' for p in plan.split()) + "'", frames='4000')
        return code or finish(name, side, [out/f't{int(p):08X}_1.png' for p in plan.split()])
    steps, shots = compile_plan(plan)
    options = ['--state-in', STATES[side]/f'{state}.p2s'] if state and state[0] != '@' else []
    for key, value in (('PLAN', steps), ('POKE', poke), ('ONCE', once)):
        options += ['--var', f"{key}='{value}'"]
    if 'GIVE' in extra:
        options += ['--var', f"GIVE='{extra['GIVE']}'"]
    if 'PANEL' in extra:
        options += ['--var', f"PANEL={extra['PANEL']}", '--script', ROOT/'tools/debug/panel.lua']
    for path in LUA:
        options += ['--script', path]
    if state and state[0] == '@':
        address, value = SCENES[state[1:]][0].split('=')
        options += ['--script', ROOT/'tools/debug/warp.lua', '--var', f"SCENE='{state[1:]}'",
                    '--var', f'SCENE_FLAG=0x{address}', '--var', f'SCENE_VAL=0x{value}']
    code = emu(tour.ISO[side], out, *options)
    if code == 0 and state and state[0] == '@':       # the warp's own check: at the end, or once when the plan goes on
        marks = re.findall(r'^SCENE_(OK|FAIL)', (out/'log.txt').read_text(encoding='utf8', errors='replace'), re.M)
        code = 0 if 'OK' in (marks[-1:] if name.startswith('open_') else marks) else 6
    return code or finish(name, side, [out/f'{s}.png' for s in shots], extra)


def finish(name, side, shots, extra={}):
    """Sheets and coverage of a run."""
    code = 0 if all(s.exists() for s in shots) else 5
    if code == 0:
        dest = QA/f'tour{side}'/f'flow_{name}'
        dest.mkdir(parents=True, exist_ok=True)
        for old in dest.glob('*.png'):
            old.unlink()
        hold = extra.get('hold', 3)
        crop = ['--crop', extra['crop']] if 'crop' in extra else []
        for i in range(0, len(shots), hold):
            sheet(shots[i:i+hold], dest/f'sheet_{i//hold+1:02d}.png', '--div', str(extra.get('div', 1)), *crop,
                  '--cols', str(extra.get('cols', 1)), '--max', str(min(hold, 40)), *extra.get('options', []))
        if not side:
            textcov.cover(f'flow_{name}', [run_dir(name, side)])
    return code


@cache
def disc(side):
    with open(tour.ISO[side], 'rb') as f:
        return hashlib.file_digest(f, 'sha1').hexdigest()


def recipe(name, side=''):
    save = SAVES.get(CASES[name][0])
    return hashlib.sha1(repr((disc(side), CASES[name], save)).encode()
                        + b''.join(p.read_bytes() for p in LUA)).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('names', nargs='*')
    ap.add_argument('--jp', action='store_true')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--jobs', type=int, default=5)
    args = ap.parse_args()
    if args.list:
        print(*CASES, sep='\n')
        return 0
    side = '_jp' if args.jp else ''
    chosen = [c for c in CASES if not args.names or any(fnmatch(c, n) for n in args.names)]
    if args.jp:      # the edited saves hold English names: no twins
        chosen = [c for c in chosen if CASES[c][0] not in SAVES]
    saves = [s for s in SAVES if any(CASES[c][0] == s for c in chosen)]
    result = run_pool(saves, make_save, workers=2, marker=lambda s: QA/'run'/s/'done', retries=1,
                      key=lambda s: hashlib.sha1((disc('') + repr(SAVES[s])).encode()
                                                 + (ROOT/'tools/debug/save.py').read_bytes()).hexdigest())
    result.update(run_pool(chosen, lambda n: play(n, side), workers=args.jobs, key=lambda n: recipe(n, side),
                           marker=lambda n: run_dir(n, side)/'done', retries=1))
    for name, how in result.items():
        if how != 'skipped':
            print(name, how)
    return any(how.startswith('FAIL') for how in result.values())


if __name__ == '__main__':
    sys.exit(main())

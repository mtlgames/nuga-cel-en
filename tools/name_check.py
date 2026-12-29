"""Test the name entry of the English build in the emulator: every page switch, typing, and the order of the names.

    python -X utf8 tools/name_check.py [--only CASE ..]

One cold boot to the name entry, then the cases side by side from its state, each checked in RAM by
tools/debug/name_entry.lua. The case `save` confirms a random name, reads it off the confirmation, the world map and
the save slot, and saves; a cold boot then loads that memory card and reads the slot again. Shots and logs:
work/qa/name/<case>/. Exit code 0 when all pass.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/qa/name'
ISO = ROOT/'build/nuga_cel_en.iso'
STATE = OUT/'start.p2s'
JOBS = 3
KANA = 'page=2 down*6 right*2 cell=62 circle page=0 '
CASES = {
    'letters': 'page=2 shot=open circle name=61 page=2 cell=0 down*3 right circle name=6142 page=2 cell=31 shot=typed',
    # six letters fill a half, the seventh is the given name's first
    'six': 'circle*7 name=616161616161612020 shot=typed',
    # Square blanks the cursor's place and steps back; L1 and R1 only step
    'erase': 'circle*3 square name=616161 square name=616120 l1 right circle name=626120 r1*3 circle name=626120206220',
    # no room for a kana behind the sixth unit: it goes one to the left
    'kana_end': 'r1*5 ' + KANA + 'circle page=1 circle page=0 name=2020202082A0 shot=typed',
    # a letter over a kana blanks its other half; L1 steps over a whole kana
    'kana_over': KANA + 'circle page=1 circle page=0 name=82A0 cross page=2 l1 circle name=6120 shot=typed',
    'long': 'circle*6 down circle*6 names start w60 shot=confirm',
    'digits': 'down*6 cell=60 circle page=3 cell=0 shot=page circle name=31 page=3 down*5 cell=50 circle page=2 cell=0',
    'digits_kana': 'down*6 circle page=3 down*5 right*2 cell=52 circle page=0 cross page=2',
    'digits_back': 'down*6 circle page=3 cross page=2',
    'gap': 'down*6 right cell=61 circle page=2 name=20',
    'kana': KANA + 'shot=page circle page=1 shot=variants right circle page=0 name=829F cross page=2',
    'kana_back': KANA + 'circle page=1 cross page=0 cross page=2 cross w60 shot=quit',
    'kana_letters': KANA + 'down*2 left*2 circle page=2 cell=0 circle name=61',
    'kana_digits': KANA + 'down*2 left circle page=3 circle name=31',
    'kana_symbols': KANA + 'down*4 left*2 circle page=1 shot=page circle name=815B page=0',
    'kana_kanji': KANA + 'down*4 left circle page=1 shot=page circle name=989F page=0',
    'typed': 'down*3 circle down circle r1*4 up circle names start w60 shot=confirm',
    'save': 'select w30 names shot=entry start w60 shot=confirm up circle map w60 shot=map '
            'circle w90 circle w120 shot=ruler cross w60 cross w90 '
            'down*2 circle w60 circle w350 shot=list circle w60 shot=ask left circle w400 shot=saved',
}


def emu(out, *args):
    out.mkdir(parents=True, exist_ok=True)
    path = out/'log.txt'
    for _ in range(3):
        path.unlink(missing_ok=True)
        done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/skill.py', 'emu.py', ISO, '--out', out,
                               *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              encoding='utf-8', errors='replace')
        (out/'run.txt').write_text(done.stdout + done.stderr, encoding='utf-8')
        log = path.read_text(encoding='cp932', errors='replace') if path.exists() else ''
        # The emulator sometimes dies without a message, on the original disc too (docs/skill-gotchas.md). A run that
        # reaches its end logs "final frame", a failed step PLAN_FAIL: those are results and never repeated.
        if done.returncode != 1 or 'final frame' in log or 'PLAN_' in log:
            break
        print(f'     {out.name}: the emulator died without a message', flush=True)
    return done.returncode, log


def order(log, sites, names=None):
    """Problems with the order of the names at the given sites."""
    if names is None:
        found = re.search(r'NAMES ([^|\n]*)\|([^\n]*)', log)
        if not found:
            return ['no name was typed'], None
        names = found[1].rstrip(' \u3000'), found[2].rstrip(' \u3000')
    surname, given = names
    bad = [] if surname != given else ['the two names are the same']
    for site in sites:
        texts = re.findall(rf'HERO {site} ([^\n]*)', log)
        if not any(f'{given} {surname}' in t for t in texts):
            bad.append(f'{site}: {given} {surname} not in {texts}')
    return bad, names


def case(name):
    out = OUT/name
    plan = CASES[name]
    code, log = emu(out, '--state-in', STATE, '--script', 'tools/debug/name_entry.lua', '--var', f"PLAN='{plan}'",
                    '--frames', 6000 if name == 'save' else 2400,
                    *(('--sav', 'work/saves/base.ps2') if name == 'save' else ()))
    bad = [] if code == 0 and 'PLAN_OK' in log else [f'exit {code}', *log.strip().splitlines()[-2:]]
    names = None
    if not bad and name in ('typed', 'long', 'save'):
        bad, names = order(log, ['confirm', 'ruler'] if name == 'save' else ['confirm'])
    if not bad and name == 'save':
        code, log = emu(OUT/'load', '--sav', out/'memcard1.ps2', '--script', 'tools/debug/warp.lua', '--script',
                        'tools/debug/name_entry.lua', '--var', "SCENE='load_menu'", '--var', "PLAN='w1240 shot=slots'",
                        '--frames', 1600)
        bad = order(log, ['slot'], names)[0] if code == 0 else [f'load: exit {code}']
    print(f'ok   {name}' + (f': {names[1]} {names[0]}' if names else '') if not bad else f'FAIL {name}: {bad}', flush=True)
    return not bad


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--only', nargs='+', choices=CASES, default=list(CASES))
    args = parser.parse_args()
    code, log = emu(OUT/'start', '--script', 'tools/debug/warp.lua', '--var', "SCENE='name_entry'", '--frames', 1320,
                    '--state-out', STATE, '--smoke')
    if code:
        sys.exit(f'FAIL cold boot: exit {code}\n{log[-500:]}')
    with ThreadPoolExecutor(JOBS) as pool:
        # the longest case first
        passed = list(pool.map(case, sorted(args.only, key=lambda c: c != 'save')))
    sys.exit(0 if all(passed) else 1)


if __name__ == '__main__':
    main()

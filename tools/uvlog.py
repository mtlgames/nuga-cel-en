"""Which cells of each interface texture the game draws, and where: docs/gfx_cells.tsv.

    python -X utf8 tools/uvlog.py            run every scene state on the Japanese disc, then write the table
    python -X utf8 tools/uvlog.py --table    only rebuild the table from work/qa/uv/*/log.txt

A redrawn label must stay inside its cell; the space around the Japanese ink up to the cell's edge is free.
"""
import re
import struct
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/qa/uv'
TABLE = ROOT/'docs/gfx_cells.tsv'
WALK = '20 -;' + ''.join(f'3 {k};12 -;' for k in ['down']*4 + ['right']*3 + ['up']*2 + ['left']*2 + ['r1', 'l1', 'square'])
# Screens that only show their labels after a press or a wait.
EXTRA = {
    'formation': '3 circle;40 -;3 circle;60 -', 'battle': '240 -', 'battle_skill': '3 circle;400 -',
    'battle_result': '400 -', 'dungeon': '200 -', 'title': '60 -', 'shop_tryon': '3 circle;60 -;3 circle;60 -',
    'synth_item': '3 circle;60 -;3 circle;60 -', 'synth_costume': '3 circle;60 -;3 circle;60 -',
    'party_equip': '3 circle;60 -;3 circle;60 -', 'party_recruit': '3 circle;60 -;3 circle;120 -',
    'party_heal': '3 circle;60 -;3 circle;120 -', 'party_dismiss': '3 circle;60 -', 'party_status': '3 circle;60 -',
    'map_move': '3 circle;60 -;3 circle;120 -', 'system_options': '3 circle;40 -', 'gallery': '3 circle;80 -',
    'info_menu': '3 circle;60 -', 'load_menu': '3 circle;60 -', 'shop_buy': '3 circle;60 -', 'shop_sell': '3 circle;60 -',
}


def run(state):
    out = OUT/state.stem
    done = subprocess.run(
        [sys.executable, '-X', 'utf8', str(ROOT/'tools/skill.py'), 'emu.py', str(ROOT/'rom/Nuga-Cel!.iso'),
         '--out', str(out), '--state-in', str(state), '--script', str(ROOT/'tools/debug/uvlog.lua'),
         '--route-str', WALK + EXTRA.get(state.stem, '20 -')],
        cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
    return state.stem, done.returncode, done.stdout[-300:]


def table():
    cells = defaultdict(lambda: [set(), set()])
    for log in sorted(OUT.glob('*/log.txt')):
        names = {}
        lines = log.read_text(encoding='utf8', errors='replace').splitlines()
        for line in lines:
            if m := re.match(r'TEX (\d+) (.+)', line):
                raw = b''.join(struct.pack('<I', int(w, 16)) for w in m[2].split())
                names[m[1]] = raw[0x14:0x24].split(b'\0')[0].decode('cp932', 'replace')
        for line in lines:
            if m := re.match(r'CELL (\S+) (.+)', line):
                n = list(map(int, m[2].split()))
                u0, u1, v0, v1 = *sorted((n[0], n[2])), *sorted((n[1], n[3]))
                if m[1] in names and u1 > u0 and v1 > v0:
                    cell = cells[names[m[1]], v0, u0, u1-u0, v1-v0]
                    cell[0].add(log.parent.name)
                    cell[1].add(f'{abs(n[6]-n[4])}x{abs(n[7]-n[5])}')
    rows = [f"{name}\t{u},{v},{w},{h}\t{' '.join(sorted(size)[:3])}\t{' '.join(sorted(scenes)[:4])}"
            for (name, v, u, w, h), (scenes, size) in sorted(cells.items())]
    TABLE.write_text('texture\tu,v,w,h\tdrawn\tscenes\n' + '\n'.join(rows) + '\n', encoding='utf8')
    print(f'{len(rows)} cells of {len({k[0] for k in cells})} textures in {TABLE.relative_to(ROOT)}')


def main():
    if '--table' not in sys.argv:
        states = sorted((ROOT/'work/states').glob('*.p2s'))
        with ThreadPoolExecutor(6) as pool:
            failed = [(name, code, text) for name, code, text in pool.map(run, states) if code]
        for item in failed:
            print('FAILED', *item)
        if failed:
            return 1
    table()


if __name__ == '__main__':
    sys.exit(main())

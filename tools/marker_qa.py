"""Cold-boot marker evidence, then navigate submenus using only those states."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from zipfile import ZipFile

from build import ROOT
from stcm import require, u32

OUT = ROOT / "work/qa/marker"
ISO = ROOT / "build/marker.iso"
STATES = OUT / 'states'
ROUTES = {
    'skill': ('shop_buy', '6 triangle;90 -'),
    'auto': ('party_status', '6 triangle;100 -'),
    'random': ('name_entry', '6 select;60 -'),
    'confirm': ('name_entry', '6 select;60 -;6 start;90 -'),
    'ward': ('map_move', '6 right;80 -'),
    'items': ('shop_buy', '6 r1;90 -'),
    'debug': ('debug_menu', '6 down;24 -;6 down;20 -;6 circle;120 -'),
    'detail': ('battle_skill', '6 triangle;100 -'),
    'target': ('battle_skill', '6 down;24 -;6 triangle;100 -'),
    'gear': ('battle', '6 down;18 -;6 down;18 -;6 down;18 -;6 circle;100 -'),
    'bag': ('battle', '6 up;18 -;6 up;18 -;6 up;18 -;6 circle;100 -'),
    'later': ('ev_dialogue', '6 circle;120 -'),
    'slots': ('system_save', '6 left;30 -;6 circle;350 -;6 circle;150 -'),
    'latin': ('name_entry', '6 down;18 -;6 down;18 -;6 left;18 -;6 left;18 -;6 circle;90 -'),
    'buy': ('shop_buy', '6 circle;100 -'),
    'cost': ('map_move', '6 down;18 -;' * 4 + '6 circle;90 -'),
}


def run(*args):
    subprocess.run([sys.executable, '-X', 'utf8', *args], cwd=ROOT,
                   check=True, stdin=subprocess.DEVNULL)


def route(name):
    if name == 'lesson':
        run('tools/skill.py', 'emu.py', ISO, '--out', OUT/name, '--smoke',
            '--state-in', STATES/'ev_tutorial.p2s', '--frames', '1200',
            '--mash', '26', '--mash-key', 'circle', '--shot-every', '150')
        return
    if name == 'video':
        run('tools/skill.py', 'emu.py', ISO, '--out', OUT/name, '--smoke',
            '--route-str', '1200 triangle+cross;120 -')
        return
    scene, keys = ROUTES[name]
    run('tools/skill.py', 'emu.py', ISO, '--out', OUT/name,
        '--state-in', STATES/(scene+'.p2s'), '--route-str', keys, '--smoke')


def torture():
    # Map the one literal hash to HalfFont's spare kana byte.
    chars = ''.join(chr(i) if i != 35 else 'ｱ' for i in range(32, 127)) + '  OK'
    lines = [chars[i:i+18] for i in range(0, len(chars), 18)]
    path = OUT/'glyphs.tsv'
    path.write_text('gl0\t'+'#n'.join(lines[:3])+'\ngl54\t'+'#n'.join(lines[3:])+'\n',
                    encoding='utf8')
    run('tools/debug/viewer.py', '--rom', ISO, '--out', OUT/'glyphs', '--tsv', path,
        '--settle', '45', '--sheet')


def smoke():
    run('tools/skill.py', 'emu.py', ISO, '--out', OUT/'smoke', '--route', 'tools/routes/boot.txt',
        '--smoke')


def tour():
    args = ('tools/skill.py', 'scene_states.py', 'regen', 'tools/debug/scenes.tsv',
            '--rom', ISO, '--warp', 'tools/debug/warp.lua', '--out', STATES, '--resume')
    try:
        run(*args, '--jobs', '3')
    except subprocess.CalledProcessError:
        run(*args, '--jobs', '2')


def verify_memory():
    # A successful boot alone missed sbrk overwriting the first kilobytes of PH[1].
    with ZipFile(STATES/'load_menu.p2s') as state:
        ram = state.read('eeMemory.bin')
    ptr = u32(ram, 0x276F70)
    require(0x1988000 <= ptr < 0x1995000 and ram[ptr:ptr+1] == b'[', 'memory-card pointer')
    require(u32(ram, 0x273294) >= 0x1995000, 'sbrk overlaps ELF edits')
    with ISO.open('rb') as disc:
        start = 323 * 2048
        disc.seek(start)
        header = disc.read(128)
        disc.seek(start+u32(header, 0x58))
        size = u32(header, 0x64)
        require(size > 0x3000 and ram[0x1985000:0x1985000+size] == disc.read(size),
                'relocated text or vertical code changed in RAM')
    # The script flag alone also matches before the first battle command.
    # Check the renderer's final line buffer for the actual loot ID.
    for scene, prefix in [('battle_result', b'[5KK]'), ('world_map', b'[69E]'),
                          ('ev_dialogue', b'[4V3]'), ('system_save', b'[00F]')]:
        with ZipFile(STATES/(scene+'.p2s')) as state:
            line = state.read('eeMemory.bin')[0x195F6B0:0x195F700]
        require(line.startswith(prefix), f'{scene}: expected {prefix!r}, got {line[:12]!r}')


def check():
    def retry(func, *args):
        # A busy emulator pool can exit without even producing a frame.
        for attempt in range(3):
            try:
                return func(*args)
            except subprocess.CalledProcessError:
                if attempt == 2:
                    raise

    with ThreadPoolExecutor(2) as pool:
        job = pool.submit(retry, tour)
        retry(smoke)
        retry(torture)
        job.result()
    verify_memory()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda name: retry(route, name), [*ROUTES, 'video', 'lesson']))
    for name in ('v0001_gl0.png', 'v0002_gl54.png'):
        proof(OUT/'glyphs'/name)


def proof(path):
    require(path.stat().st_mtime >= ISO.stat().st_mtime and
            path.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'), f"missing or stale proof {path}")

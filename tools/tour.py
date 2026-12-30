"""The QA tour's story part: play every event of the built disc and shoot each text box.

    python -X utf8 tools/tour.py [ev003 ev062 ..]       play, then sheets and coverage (all 152 scripts by default)
    python -X utf8 tools/tour.py --jp [..]              the same on the Japanese disc: twins of choices and captions
    python -X utf8 tools/tour.py --sheets [..]          only redo sheets and coverage from the last runs

Each script is played once per answer to its choices (tools/debug/play_event.lua). A run is skipped while the event's
text and the engine are those of its last pass, so a killed tour goes on where it stopped.
  work/qa/run/evNNN_pK/     frames and log of a run (run_jp/ for the Japanese disc)
  work/qa/tour/evNNN/       lines_*.png: text boxes, 2 x 8 at full size; frames_*.png: choices and captions, whole screens
  work/qa/tour_jp/evNNN/    frames_*.png, same ids
  work/qa/cover/evNNN/      the strings the script's runs showed (tools/textcov.py)
Exit code 1 when a run failed or a line of a played script was never shown.
"""
import argparse
import hashlib
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
import textcov  # noqa: E402
from pool import run_cmd, run_pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT/'work/qa'
ISO = {'': ROOT/'build/nuga_cel_en.iso', '_jp': ROOT/'rom/Nuga-Cel!.iso'}
LUA = [ROOT/'tools/debug/textlog.lua', ROOT/'tools/debug/loads.lua', ROOT/'tools/debug/play_event.lua']
# What draws an event besides its own text: engine code and font. The text counts as wrapped and encoded for the disc.
ENGINE = ['tools/english.py', 'tools/english.asm', 'tools/vertical.asm', 'tools/vwf.py', 'tools/debug/play_event.lua']
# Scripts in which a line's bubble opens later than usual (two girls walk in, the picture fades), found by their shots
# without a name plate; and one that begins on a dark screen, where a jump would stay in the dark.
SPECIAL = {event: ['SETTLE=110'] for event in (2, 22, 31, 36, 41, 46, 62, 63, 90, 94, 95, 146)}
SPECIAL |= {57: [f'JUMP_FROM={0x1600}'], 79: [f'JUMP_FROM={0x169C}'], 89: [f'JUMP_FROM={0x2924}']}
BOX_CROP = '0,310,640,165'
JOBS = 7
JUMPS = {}      # run name: the lines it has to jump to


@cache
def events():
    """{first member: rows with English} of the distinct scripts."""
    out = {}
    for path in sorted((ROOT/'script').glob('event_*.json')):
        rows = json.loads(path.read_text(encoding='utf8'))
        if any(r['en'] for r in rows):
            out[int(path.stem[6:])] = [r for r in rows if r['en']]
    return out


def picks(rows):
    """How often to play a script: once per option of its largest choice."""
    offsets = [r['ptr'] for r in rows if r['box'] == 'choice']
    best = run = 0
    for a, b in zip([None, *offsets], offsets):
        run = run + 1 if a is not None and b - a < 160 else 1
        best = max(best, run)
    return max(1, min(best, 4))


def run_dir(name, side=''):
    return QA/f'run{side}'/name


def missing(event):
    """Rows of a script that none of its runs showed."""
    scene = f'ev{event:03d}'
    found = textcov.cover(scene, [r for r in QA.glob(f'run/{scene}_p*') if (r/'log.txt').exists()])
    return [r for r in events()[event] if r['id'] not in found]


def jumps(event):
    """start:line pairs for play_event.lua: each line not shown yet, from the portrait and name tag set before it."""
    starts, held = textcov.instructions()[5, event]
    ops = textcov.opcodes()[event]
    lost = {r['id'] for r in missing(event)}
    out = []
    for i, off in enumerate(starts):
        if not any(r['id'] in lost for r in held.get(off, ())) or ops[off] == 0xD1:
            continue
        line = off
        if ops[off] == 0xD3:      # the options are set one by one and shown by the next instruction, D4
            line = next(s for s in starts[i:] if ops[s] == 0xD4)
        k = i                     # portraits, name tag, calls since the line before: one empties a choice's list
        while k and ops[starts[k-1]] not in (0, 0xCD, 0xF9, 0xD4, 0x06, 0x07) and ops[starts[k-1]] < 0x10000:
            k -= 1
        if (pair := f'{starts[k]}:{line}') not in out:
            out.append(pair)
    for i, off in enumerate(starts):   # a name tag whose own line was shown with another speaker
        if ops[off] == 0xD1 and any(r['id'] in lost for r in held.get(off, ())):
            line = next((s for s in starts[i:] if ops[s] == 0xCD), None)
            if line and not any(j.endswith(f':{line}') for j in out):
                out.append(f'{off}:{line}')
    last = {s for s in starts if ops[s] == 0xD4}          # an answer can lead into a fight or a lesson,
    last.add(next((s for s in starts if ops[s] == 0xCD), None))      # and the start of the script to nowhere
    return ','.join(sorted(out, key=lambda pair: int(pair.split(':')[1]) in last))


def play(name, side=''):
    event, pick = int(name[2:5]), name[7:]
    out = run_dir(name, side)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.png'):
        old.unlink()
    cmd = [sys.executable, '-X', 'utf8', str(Path(SCRIPTS)/'emu.py'), str(ISO[side]), '--out', str(out),
           '--var', f'EVENT={event}', '--var', f'PICK={pick if pick != "j" else 0}', '--frames', '45000',
           '--timeout', '1200']      # with other work on the machine a long script runs at a tenth of its usual speed
    cmd += [x for var in SPECIAL.get(event, ()) for x in ('--var', var)]
    if pick == 'j':
        cmd += ['--var', f"JUMPS='{JUMPS[name]}'"]
    for path in LUA:
        cmd += ['--script', str(path)]
    code = run_cmd(cmd, out/'emu.log', 1300)
    log = (out/'log.txt').read_text(encoding='utf8', errors='replace') if (out/'log.txt').exists() else ''
    if code == 0 and not re.search(r'^(ENDED|STUCK|LOOP) ', log, re.M):
        code = 5          # the emulator stopped early; a script that is stuck shows in the list of missing lines
    return code


def recipe(name, side=''):
    h = hashlib.sha1()
    if not side:
        for path in ENGINE:
            h.update((ROOT/path).read_bytes())
        for row, raw in textcov.rows()[0]:
            if row['id'].startswith((f'event_{name[2:5]}_', 'sd_00_')):
                h.update(textcov.norm(raw) + b'\0')
    h.update((JUMPS.get(name, '') + ' '.join(SPECIAL.get(int(name[2:5]), ()))).encode())
    return h.hexdigest()


def sheet(paths, out, *options):
    code = run_cmd([sys.executable, '-X', 'utf8', str(Path(SCRIPTS)/'sheet.py'), *map(str, paths), '--out', str(out),
                    *options], out.with_suffix('.log'), 300)
    if code:
        raise RuntimeError(f'sheet.py failed: {out.with_suffix(".log").read_text(encoding="utf8")}')
    out.with_suffix('.log').unlink()


def make_sheets(event, side=''):
    """Sheets from one shot per script line, in script order, whichever answers led to it. Returns lines not shown."""
    scene = f'ev{event:03d}'
    rows = events()[event]
    runs = [run_dir(f'{scene}_p{k}', side) for k in [*range(picks(rows)), 'j']]
    runs = [r for r in runs if (r/'log.txt').exists()]
    shots = {}
    for run in runs:
        for line in (run/'log.txt').read_text(encoding='utf8', errors='replace').splitlines():
            if line.startswith('SHOT '):
                _, off, name, _ = line.split()
                n = int(name.split('_')[1][0])
                if (run/name).exists():
                    shots.setdefault((int(off, 16), n if n == 1 else 9), run/name)
    starts, held = textcov.instructions()[5, event]
    lines, frames = [], []
    for (off, n), path in sorted(shots.items()):
        if n == 1:
            (lines if any(r['box'] == 'dialogue' for r in held.get(off, [])) else frames).append(path)
    out = QA/f'tour{side}'/scene
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.png'):
        old.unlink()
    if not side:
        for i in range(0, len(lines), 16):
            sheet(lines[i:i+16], out/f'lines_{i//16+1:02d}.png', '--crop', BOX_CROP, '--cols', '2', '--max', '16')
    for i in range(0, len(frames), 3):
        sheet(frames[i:i+3], out/f'frames_{i//3+1:02d}.png', '--div', '1', '--cols', '1', '--max', '3')
    return [] if side else [r['id'] for r in missing(event)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('names', nargs='*')
    ap.add_argument('--jp', action='store_true')
    ap.add_argument('--sheets', action='store_true')
    ap.add_argument('--jobs', type=int, default=JOBS)
    args = ap.parse_args()
    side = '_jp' if args.jp else ''
    chosen = [int(n[2:]) for n in args.names] or list(events())
    if args.jp:    # only scripts that have a choice or a caption need a twin
        chosen = [e for e in chosen if any(r['box'] != 'dialogue' and r['box'] != 'speaker' for r in events()[e])]
    failed = {}
    def run(names):
        result = run_pool(names, lambda n: play(n, side), workers=args.jobs, key=lambda n: recipe(n, side),
                          marker=lambda n: run_dir(n, side)/'done', retries=2,
                          cost=lambda n: len(events()[int(n[2:5])]))
        failed.update({n: r for n, r in result.items() if r.startswith('FAIL')})
        print(f"{len(names)} runs, {sum(r == 'skipped' for r in result.values())} still current, {len(failed)} failed",
              flush=True)

    if not args.sheets:
        run([f'ev{e:03d}_p{k}' for e in chosen for k in range(picks(events()[e]))])
        for e in chosen if not side else ():
            old = run_dir(f'ev{e:03d}_pj')
            plain = [r/'done' for r in QA.glob(f'run/ev{e:03d}_p[0-9]')]
            if (old/'log.txt').exists() and not ((old/'done').exists() and all(
                    p.exists() and p.stat().st_mtime < (old/'done').stat().st_mtime for p in plain)):
                (old/'log.txt').unlink()          # its list of lines came from older runs
                (old/'done').unlink(missing_ok=True)
            if not (old/'done').exists() and (todo := jumps(e)):
                JUMPS[old.name] = todo
        run(list(JUMPS))
        for item in sorted(failed.items()):
            print('  ', *item)
    lost = []
    with ProcessPoolExecutor(4) as pool:      # other sessions share the memory
        for rows in pool.map(make_sheets, chosen, [side]*len(chosen)):
            lost += rows
    print(f'{len(lost)} lines not shown')
    for row in lost:
        print('  ', row)
    return 1 if failed or lost else 0


if __name__ == '__main__':
    sys.exit(main())

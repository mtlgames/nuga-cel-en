"""Is the text of the choices and centred boxes in the middle? Measured on the QA tour's shots with inkbox.py.

    python -X utf8 tools/centre.py            every choice of the story scripts and every box of docs/centred.tsv
    python -X utf8 tools/centre.py -v         prints the margins of each

Choices: tools/tour.py shoots each one; their rows stand 28 px apart around the middle of the band (y 259) and every
option is centred on x 320. docs/centred.tsv: run, shot, x,y,w,h, "R,G,B" of the letters, what it is; the rectangle
lies around the middle the game aims at (taken from the code or the Japanese disc). The side bearing of the
letters allows a few px (TOLERANCE). Exit code 1 when one is off, holds no text or has no shot.
"""
import contextlib
import io
import re
import sys
from pathlib import Path

from skill import SKILL

sys.path.append(str(Path(SKILL)/'scripts'))
import inkbox  # noqa: E402
import textcov  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT/'work/qa/run'
ROW, MIDDLE, WIDTH = 28, 259, 440
TOLERANCE = 8          # difference of the margins: up to 4 px off the middle, with the bearing of "..." and "S"
BLACK = (0, 0, 0)


def choices():
    """(shot, rectangle, label) of every option the tour shot."""
    seen = set()
    for run in sorted(RUNS.glob('ev*_p*')):
        log = run/'log.txt'
        if not log.exists():
            continue
        event = int(run.name[2:5])
        starts, held = textcov.instructions()[5, event]
        at = {p: i for i, p in enumerate(starts)}
        for off, name in re.findall(r'^SHOT ([0-9A-F]+) (\S+_1\.png)', log.read_text(encoding='utf8', errors='replace'),
                                    re.M):
            i, options = at.get(int(off, 16)), []
            while i and any(r['box'] == 'choice' for r in held.get(starts[i-1], [])):
                i -= 1
                options.insert(0, held[starts[i]][0])
            if not options or (event, off) in seen or not (run/name).exists():
                continue
            seen.add((event, off))
            if len(options) > 4:       # the debug menus scroll
                continue
            top = MIDDLE - ROW*len(options)//2
            for k, row in enumerate(options):
                yield run/name, (320 - WIDTH//2, top + k*ROW + 2, WIDTH, ROW - 4), BLACK, f"{row['id']} {row['en']!r}"


def listed():
    for line in (ROOT/'docs/centred.tsv').read_text(encoding='utf8').splitlines():
        if line and line[0] != '#':
            run, shot, rect, ink, what = line.split('\t')
            yield (RUNS/run/shot, tuple(int(v) for v in rect.split(',')), tuple(int(v) for v in ink.split(',')),
                   f'{run}: {what}')


def main():
    verbose = '-v' in sys.argv[1:]
    bad = total = 0
    for shot, rect, ink, label in [*choices(), *listed()]:
        total += 1
        text = io.StringIO()
        code = 3
        if shot.exists():
            with contextlib.redirect_stdout(text):
                code = inkbox.check(str(shot), [rect], TOLERANCE, False, 100, None, ink)
        bad += code != 0
        if code or verbose:
            print('ok  ' if not code else 'OFF ', label, text.getvalue().strip() or f'no shot {shot}')
    print(f'{total} centred texts measured, {bad} off')
    return 1 if bad or not total else 0


if __name__ == '__main__':
    sys.exit(main())

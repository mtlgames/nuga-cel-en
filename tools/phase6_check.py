"""The done-when of phase 6 in one command: every line, label and movie in English, every chapter reviewed.

    python -X utf8 tools/phase6_check.py

Side by side: batches.py lint (every Japanese row has English and fits its box), the story-pass gate (a current ok or
fixed verdict for every chapter), the reviewed chapters against the script as it is now, keypad.py (the page selectors
of the name entry), gfx.py --check (every texture in gfx/todo.tsv drawn), movies.py --check.
Exit code 0 when all pass.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = 'work/qa/story'
PARTS = {
    'text': ['tools/batches.py', 'lint'],
    'story': [str(Path(SKILL)/'scripts/qa_gate.py'), 'check', f'{STORY}/manifest.tsv', f'{STORY}/verdicts'],
    'name entry': ['tools/keypad.py'],
    'graphics': ['tools/gfx.py', '--check'],
    'movies': ['tools/movies.py', '--check'],
}


def python(*args):
    done = subprocess.run([sys.executable, '-X', 'utf8', *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
    return done.returncode == 0, done.stdout.strip().splitlines() or ['']


def differences(old, new):
    """Names of the chapter files that are missing on one side or not the same."""
    old, new = ({p.name: p.read_bytes() for p in Path(d).glob('*.txt')} for d in (old, new))
    return sorted(name for name in old.keys() | new.keys() if old.get(name) != new.get(name))


def current_chapters():
    """The reviewers read files made from the script. An edit since then leaves the verdicts on old text."""
    with TemporaryDirectory() as tmp:
        ok, lines = python('tools/batches.py', 'chapters', '--out', tmp)
        if not ok:
            return False, lines
        stale = differences(ROOT/STORY/'chapters', tmp)
    return not stale, [f'changed since the review: {name}' for name in stale] or ['same text as reviewed']


def run(part):
    name, job = part
    ok, lines = job() if callable(job) else python(*job)
    print(f'ok   {name}: {lines[-1]}' if ok else f'FAIL {name}\n' + '\n'.join(lines[-30:]), flush=True)
    return ok


if __name__ == '__main__':
    parts = [*PARTS.items(), ('chapters', current_chapters)]
    with ThreadPoolExecutor(len(parts)) as pool:
        sys.exit(0 if all(list(pool.map(run, parts))) else 1)

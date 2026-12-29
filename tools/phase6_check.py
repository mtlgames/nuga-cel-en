"""The done-when of phase 6 in one command: every line, label and movie in English, every chapter reviewed.

    python -X utf8 tools/phase6_check.py

Side by side: batches.py lint (every Japanese row has English and fits its box), the story-pass gate (a current ok or
fixed verdict for every chapter), gfx.py --check (every texture in gfx/todo.tsv drawn), movies.py --check.
Exit code 0 when all pass.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = 'work/qa/story'
PARTS = {
    'text': ['tools/batches.py', 'lint'],
    'story': [str(Path(SKILL)/'scripts/qa_gate.py'), 'check', f'{STORY}/manifest.tsv', f'{STORY}/verdicts'],
    'graphics': ['tools/gfx.py', '--check'],
    'movies': ['tools/movies.py', '--check'],
}


def run(part):
    name, args = part
    done = subprocess.run([sys.executable, '-X', 'utf8', *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
    lines = done.stdout.strip().splitlines() or ['']
    print(f'ok   {name}: {lines[-1]}' if done.returncode == 0 else f'FAIL {name}\n' + '\n'.join(lines[-30:]), flush=True)
    return done.returncode == 0


if __name__ == '__main__':
    with ThreadPoolExecutor(len(PARTS)) as pool:
        sys.exit(0 if all(list(pool.map(run, PARTS.items()))) else 1)

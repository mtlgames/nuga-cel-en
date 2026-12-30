"""The done-when of phase 8 in one command: the build was seen in the emulator, screen by screen.

    python -X utf8 tools/phase8_check.py

Smoke boot of the build first. Then side by side: qa_gate.py check (every sheet of the tour ran on this build and has
an ok or fixed verdict from an independent reviewer), textcover.py (every string was drawn, or docs/text_unshown.tsv
says why not), texcov.py (every redrawn texture was loaded by one of those runs, or docs/gfx_unloaded.tsv says why
not), centre.py (choices and centred boxes), gfx_left.py (strokes of the Japanese beside redrawn labels) and the sheets
of the stress saves being part of the gate.
The runs come from tools/tour.py, tools/flows.py and tools/menu_view.py; docs/qa.md has the order.
Exit code 0 when all pass.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from phase6_check import ROOT, run
from skill import SKILL

SCRIPTS = Path(SKILL)/'scripts'
QA = 'work/qa'
STRESS = ['narrow_map', 'narrow_party', *(f'stress_{s}' for s in (
    'buy', 'costume', 'dismiss', 'equip', 'info', 'map', 'party', 'save', 'sell', 'synth'))]


def stress():
    """Menu sheets of the two edited saves (everything full and long, everything narrow) in the manifest."""
    ids = [line.split('\t')[0] for line in (ROOT/QA/'manifest.tsv').read_text(encoding='utf-8').splitlines()]
    have = {i.split('/')[0] for i in ids}
    want = {f'flow_{s}' for s in STRESS}
    return want <= have, [f'not in the manifest: {g}' for g in sorted(want - have)] or [f'{len(want)} runs']


PARTS = {
    'visual qa': [SCRIPTS/'qa_gate.py', 'check', f'{QA}/manifest.tsv', f'{QA}/verdicts'],
    'text shown': [SCRIPTS/'textcover.py', f'{QA}/cover', 'build/strings.tsv', '--waive', 'docs/text_unshown.tsv'],
    'textures loaded': ['tools/texcov.py'],
    'centred text': ['tools/centre.py'],
    'no specks of Japanese': ['tools/gfx_left.py'],
}

if __name__ == '__main__':
    if not run(('smoke', [SCRIPTS/'emu.py', 'build/nuga_cel_en.iso', '--out', f'{QA}/smoke', '--route',
                          'tools/routes/boot.txt', '--smoke'])):
        sys.exit(1)
    parts = [*PARTS.items(), ('stress saves', stress)]
    with ThreadPoolExecutor(len(parts)) as pool:
        sys.exit(0 if all(list(pool.map(run, parts))) else 1)

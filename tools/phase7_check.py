"""The done-when of phase 7 in one command: the disc builds with everything in it and passes every static check.

    python -X utf8 tools/phase7_check.py

First the build (text, font, redrawn graphics and movie text). Then side by side: check.py (tests and text lint with its
control codes; format strings are measured with the widest names, numbers and every recipe), phase6_check.py (graphics
drawn, inside their rectangles; story verdicts on the current script), fields.py (the recipe list matches the disc),
disc_check.py (only the declared writes, every pointer leads to its text, the Japanese left has reasons) and
docs/polish.md fully ticked.
Exit code 0 when all pass.
"""
import sys
from concurrent.futures import ThreadPoolExecutor

from phase6_check import ROOT, run


def polished():
    open_lines = [line for line in (ROOT/'docs/polish.md').read_text(encoding='utf-8').splitlines()
                  if line.startswith('- [ ]')]
    return not open_lines, open_lines or ['every remark ticked']


if __name__ == '__main__':
    if not run(('build', ['tools/build.py'])):
        sys.exit(1)
    parts = [('check', ['tools/check.py']), ('phase 6', ['tools/phase6_check.py']),
             ('disc', ['tools/disc_check.py']), ('recipes', ['tools/fields.py']), ('polish', polished)]
    with ThreadPoolExecutor(len(parts)) as pool:
        sys.exit(0 if all(list(pool.map(run, parts))) else 1)

"""Which screens loaded each texture of gfx/todo.tsv: the graphics side of text coverage.

    python -X utf8 tools/texcov.py            lists the textures no run loaded; exit 1 if one has no reason
    python -X utf8 tools/texcov.py --where ID the runs that loaded that texture

Reads the "LOAD archive entry" and "GIVE archive a>b" lines tools/debug/loads.lua writes into work/qa/run/*/log.txt. A loaded file is
not a seen one: the sheets of those runs are what visual QA passes. Textures in the memory-card overlay, movies and
others the loader never touches carry a reason in docs/gfx_unloaded.tsv (id prefix, reason).
"""
import argparse, collections, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT/'work/qa/run'
REASONS = ROOT/'docs/gfx_unloaded.tsv'
BANKS = {'minku': 1, 'sd': 2, 'cg': 3, 'model': 4, 'event': 5, 'taka': 6, 'fuzzy': 7, 'stand': 8, 'dot': 10,
         '11effect': 11, 'effect': 11}


def rows(path):
    lines = [x.split('\t') for x in path.read_text(encoding='utf8').splitlines() if x and x[0] != '#']
    return lines


def loaded():
    """{(archive, entry): run names}"""
    out = collections.defaultdict(set)
    for log in sorted(RUNS.glob('*/log.txt')):
        text = log.read_text(encoding='utf8', errors='replace')
        for a, e in re.findall(r'^LOAD (\d+) (\d+)', text, re.M):
            out[int(a), int(e)].add(log.parent.name)
        for a, e in re.findall(r'^GIVE (\d+) \d+>(\d+)', text, re.M):
            out[int(a), int(e)].add(log.parent.name)
    return out


def place(ident):
    m = re.match(r'(11effect|[a-z]+)_(\d+)', ident)
    return (BANKS.get(m[1]), int(m[2])) if m else (None, None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--where')
    args = ap.parse_args()
    runs = loaded()
    if args.where:
        print(*sorted(runs.get(place(args.where), [])) or ['no run loaded it'], sep='\n')
        return 0
    reasons = [(r[0], r[1]) for r in rows(REASONS) if len(r) > 1 and r[1]] if REASONS.exists() else []
    todo = rows(ROOT/'gfx/todo.tsv')
    bad = waived = 0
    for r in todo:
        if r[1] == 'keep' or runs.get(place(r[0])):
            continue
        if any(r[0].startswith(p) for p, _ in reasons):
            waived += 1
            continue
        bad += 1
        print('NOT LOADED', *r[:4], sep='  ')
    print(f'{len(todo)} rows, {waived} with a reason, {bad} loaded by no run')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

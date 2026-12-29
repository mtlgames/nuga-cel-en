"""Collect the findings of review reports (docs/reviewer-brief.md, docs/story-reviewer-brief.md) for the controller.

    python -X utf8 tools/findings.py REPORT.md ..  [--level critical|important|minor] [--out FIXES.tsv]

Prints level, id, current English and the reviewer's line, and flags suggestions `batches.py fix` would refuse.
--out writes id<TAB>suggestion for every finding shown, and for other rows with the same Japanese and English;
rows with the same Japanese but other English are listed as TWIN. Then `batches.py fix FILE --since none`.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ('critical', 'important', 'minor')


def script():
    out = {}
    for path in (ROOT/'script').glob('*.json'):
        data = json.loads(path.read_text(encoding='utf8'))
        for row in data['rows'] if isinstance(data, dict) else data:
            out[row['id']] = row
    return out


def findings(path):
    """(level, id, whole line, suggestion)."""
    level = None
    for line in path.read_text(encoding='utf8').splitlines():
        if m := re.match(r'#+\s*(\w+)', line):
            level = m[1].lower() if m[1].lower() in LEVELS else None
            continue
        m = re.match(r'[\s*\-`]*((?:event|minku|sd|elf|name)_[0-9A-Za-z_]+)[`*]*\s*(?:-|–|—|:)\s*(.+)', line)
        if level and m:
            parts = re.split(r'\s[-–—]\s', m[2])
            text = parts[-1].strip().strip('`').strip()
            if len(text) > 1 and text[0] == text[-1] == '"' and text.count('"') == 2:
                text = text[1:-1]
            yield level, m[1], ' - '.join(parts[:-1]), text


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('reports', nargs='+', type=Path)
    parser.add_argument('--level', choices=LEVELS)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--over', type=Path, help='my rulings: id<TAB>English replaces a suggestion, id<TAB>- rejects it')
    args = parser.parse_args()
    rows, seen = script(), {}
    for path in args.reports:
        for level, key, why, text in findings(path):
            if args.level and level != args.level:
                continue
            if key not in rows:
                print(f'?? {path.stem} {key}: unknown id')
                continue
            print(f"{level[:4].upper()} {key}\n  JP  {rows[key]['jp']}\n  NOW {rows[key]['en']}\n  WHY {why}\n  NEW {text}")
            seen[key] = text
    if args.over:
        for line in args.over.read_text(encoding='utf8').splitlines():
            key, text = line.split('\t')
            seen.pop(key, None) if text == '-' else seen.update({key: text})
    twins = {}
    for key, row in rows.items():
        twins.setdefault(re.sub(r'#n|\s', '', row['jp']), []).append(key)
    for key, text in list(seen.items()):
        for other in twins[re.sub(r'#n|\s', '', rows[key]['jp'])]:
            if other not in seen and rows[other]['en'] == rows[key]['en']:
                seen[other] = text
            elif seen.get(other, rows[other]['en']) != text and len(rows[key]['jp']) > 12:
                print(f"TWIN {key} / {other}: {rows[other]['jp']}\n  {text}\n  {seen.get(other, rows[other]['en'])}")
    if args.out:
        args.out.write_text(''.join(f'{k}\t{v}\n' for k, v in seen.items()), encoding='utf8', newline='\n')
    print(f'{len(seen)} findings', file=sys.stderr)


if __name__ == '__main__':
    main()

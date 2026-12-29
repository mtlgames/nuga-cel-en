"""Write each event's lines in script order to work/story/NNN.txt and print an index (read only)."""
import json

from build import ROOT


def load(name):
    doc = json.loads((ROOT/f'script/{name}.json').read_text(encoding='utf8'))
    return doc if isinstance(doc, list) else doc['entries']


def main():
    out = ROOT/'work/story'
    out.mkdir(parents=True, exist_ok=True)
    titles = [r['jp'] for r in load('sd_13')]
    first = {}
    for path in sorted((ROOT/'script').glob('event_*.json')):
        n = path.stem[-3:]
        lines, repeats = [], 0
        rows = load(path.stem)
        for r in rows:
            if r['status'] == 'data' or r['box'] == 'speaker':
                continue
            if len(r['jp']) > 12 and first.setdefault(r['jp'], n) != n:
                repeats += 1
            text = r['jp'].replace('#n', ' / ')
            lines.append(f"{r['id'][10:]} {r['box'][:3]} {r.get('speaker', '')}: {text}")
        (out/f'{n}.txt').write_text('\n'.join(lines)+'\n', encoding='utf8')
        title = titles[int(n)] if int(n) < len(titles) else ''
        print(n, title, f'copies={len(rows[0]["members"])} lines={len(lines)} repeats={repeats}', sep=' ')


if __name__ == '__main__':
    main()

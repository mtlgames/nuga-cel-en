"""This game's text format for tools/batches.py: control codes, automatic wrapping, pixel limits, repeated lines.

`en` holds flowing text. `wrap` adds the `#n` breaks for the box, here for the checks and in tools/english.py for the
build, so a fix never has to move line breaks. Write `#n` only for a break that must stay.
"""
import json
import re
from pathlib import Path

import fields
import vwf
import windows
from marker import protected

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT/'script'
TOKEN = re.compile(r'##?[A-Za-z]+\[[^]\n]*\]|#n|\[[0-9A-F]{2}\]')
FREE = {'#n'}
VARIABLE = r'(?:%s|%\d*d|#Swap\[\d+\])'
HONORIFICS = {'さん': '-san', 'ちゃん': '-chan', '様': '-sama', 'さま': '-sama', 'くん': '-kun', '君': '-kun'}
NEWLINE = '#n'
SYMBOLS = set('♪★☆○×△□◎●◆◇■▲▼→←↑↓※♂♀∞♭')
# Groups whose text runs on over several rows.
WRAP = {'bubble_right', 'bubble_left', 'panel', 'caption', 'tutorial', 'memory_card', 'description', 'passive_detail',
        'skill_detail', 'tooltip', 'map_help', 'notice', 'prompt', 'confirm', 'video', 'formation'}
FULL_WIDTH_CELL = 14.0        # what docs/boxes.tsv's advance column assumes per letter at scale 1
NAME_INK = 11.0               # allowance per letter of a substituted name or number

_limits = windows.limits()


def canon(rows):
    """{row id: id of the first row with the same box, speaker and text}. Batches hold only the first one."""
    first, result = {}, {}
    for r in rows:
        result[r['id']] = first.setdefault((r['box'], r.get('speaker', ''), r['jp']), r['id'])
    return result


_canon = None


def canonical(entry):
    global _canon
    if _canon is None:
        _canon = canon([r for p in sorted(SCRIPT.glob('*.json')) for r in json.loads(p.read_text(encoding='utf-8'))
                        if not protected(r)])
    return _canon.get(entry['id'], entry['id'])


def is_text(entry):
    return not protected(entry)


def needs_english(entry):
    return is_text(entry) and not entry.get('en') and canonical(entry) == entry['id']


def boxes(entry):
    """[(group, pixels, rows, scale factor)] for each window that shows the row."""
    out = []
    for group in windows.groups(entry):
        px, rows, advance, _ = _limits[group]
        out.append((group, px, rows, advance/FULL_WIDTH_CELL))
    return out


def ink(text, factor):
    """Pixels, with 'M' runs from windows.drawn's substitutions counted as an average letter."""
    return sum(int(NAME_INK*factor + 0.5) if c == '\1' else vwf.measure(c, factor) for c in text)


def shown(entry, text):
    """Independent lines after cursor resets; substituted text as \\1."""
    return windows.drawn(entry, text, '\1').split('\n')


def wrap(entry, text):
    """Greedy word wrap for boxes that hold running text."""
    sizes = [(px, factor) for group, px, rows, factor in boxes(entry) if group in WRAP and rows > 1]
    if not sizes or '#Pos' in text or not is_text(entry):
        return text

    def over(line, before):
        """`before` is the text ahead of the line: it has used up that many of the format's arguments."""
        if fields.formatted(entry):
            return any(fields.layout(line, factor, fields.values(entry, factor)[before.count('%s'):])[0][1] > px
                       for px, factor in sizes)
        return any(ink(''.join(shown(entry, line)), factor) > px for px, factor in sizes)

    out = []
    for part in text.split(NEWLINE):
        line = ''
        shift = re.match(r'(?:#X\[-?\d+\])?', part)[0]       # holds for one line only: every new line repeats it
        for word in part.split(' '):
            trial = f'{line} {word}' if line else word
            if line and over(trial, ''.join(out)):
                out.append(line)
                line = shift + word
            else:
                line = trial
        # No line with a single word at the end of a part: it takes one from the line above when that keeps two.
        # A name or number put in for "%s" may stand alone.
        if (out and ' ' not in line.strip() and '%' not in line and part.count(' ') > 2
                and not part.startswith(line) and ' ' in out[-1]):
            head, _, word = out[-1].rpartition(' ')
            joined = f'{shift}{word} {line.removeprefix(shift)}'
            if (' ' in head or len(head) > 20) and not over(joined, ''.join(out[:-1]) + head):
                out[-1], line = head, joined
        out.append(line)
    return NEWLINE.join(out)


def format_problems(entry, group, px, rows, factor, text):
    """A format string of the executable, filled with the widest strings the game has for each slot."""
    base = 1.0 if '#Scale' in text else factor   # text ahead of the first #Scale is drawn at full size
    if group == 'synthesis':   # one line that names two ingredients and the result: measure every recipe
        filled = fields.recipes()
    else:
        filled = [fields.values(entry, factor)]
    bad = []
    line, wide = max((x for args in filled for x in fields.layout(text, base, args)), key=lambda x: x[1])
    if wide > px:
        bad.append(f'{group}: {wide}px of {px}px: {line!r}')
    tall = max(fields.height(text, base, args) for args in filled)
    if tall > rows:
        bad.append(f'{group}: {tall} rows, room for {rows}')
    return bad


def width_problems(entry, en):
    bad = []
    text = wrap(entry, en)
    for group, px, rows, factor in boxes(entry):
        if group in ('turn_strip', 'formation_strip'):
            if len(en) > 2*rows:
                bad.append(f'{group}: {len(en)} letters, room for {2*rows}')
            continue
        if group == 'input':
            if len(en) > 6:
                bad.append(f'name entry: {len(en)} letters, room for 6')
            continue
        if fields.formatted(entry):
            # The year, month and day are joined into one line of the save slot: elf_383CF0 measures them there.
            if group != 'date':
                bad += format_problems(entry, group, px, rows, factor, text)
            continue
        widths = [re.sub(r' +/$', '', s) if group == 'stats' else s     # the slash between HP and maximum HP
                  for s in shown(entry, text)]
        wide = max(widths, key=lambda s: ink(s, factor))
        if ink(wide, factor) > px:
            bad.append(f'{group}: {ink(wide, factor)}px of {px}px: {wide!r}'.replace('\\x01', 'n'))
        tall = max(len(shown(entry, s)) for s in re.split(r'#Pos\[[^]]*\]', text))
        if tall > rows:
            bad.append(f'{group}: {tall} rows, room for {rows} (shorten by about '
                       f'{sum(ink(s, factor) for s in shown(entry, text)[rows:])/(8.8*factor):.0f} letters)')
    size = len(TOKEN.sub('', en).encode('cp932', 'replace'))
    if entry['box'] in ('OriginChara_name', 'OriginRandName_name', 'OriginHeroRandomName_given',
                        'OriginHeroRandomName_surname') and size > entry['max']:
        bad.append(f"{size} bytes, room for {entry['max']}")
    if size == 1 and entry['box'] != 'dialogue':
        bad.append('the engine skips one-byte strings: write two characters or more')
    return bad


def limit_label(entry):
    """About how many letters fit: rows x letters."""
    names = [b[0] for b in boxes(entry)]
    if 'input' in names:
        return '6'
    if 'turn_strip' in names:
        return '10'
    best = min(((rows if g in WRAP else 1)*int(px/(8.8*f)), rows if g in WRAP else 1, int(px/(8.8*f)))
               for g, px, rows, f in boxes(entry))
    return f'{best[1]}x{best[2]}' if best[1] > 1 else f'{best[2]}'


def lines(en):
    return TOKEN.sub('', en.replace(NEWLINE, '\n')).split('\n')


def encodable(char):
    return ' ' <= char <= '~' and char != '#' or char in SYMBOLS


def story(synopsis):
    """[(chapter, rows)] from `## heading` and its `scripts:` line. Repeats and name tags are left out."""
    out, heading = [], None
    for line in synopsis.read_text(encoding='utf-8').splitlines():
        if line.startswith('## '):
            heading = line[3:].strip()
        elif heading and line.lower().startswith('scripts:'):
            rows = []
            for name in line.split(':', 1)[1].split():
                for path in sorted(SCRIPT.glob(name)):
                    rows += json.loads(path.read_text(encoding='utf-8'))
            if rows := [r for r in rows if in_story(r)]:
                out.append((heading, rows))
    return out


def in_story(entry):
    """What the story pass reads: dialogue, choices, narration and the voiced menu help, repeats too (routes are read
    whole). Event 213 is the developers' costume viewer."""
    return (is_text(entry) and entry['box'] in ('dialogue', 'choice', 'narration', 'tooltip')
            and not entry['id'].startswith('event_213'))

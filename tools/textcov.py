"""Which strings of script/ a run showed, from the DRAW lines of tools/debug/textlog.lua.

    python -X utf8 tools/textcov.py strings               write build/strings.tsv (id, key) and build/text.tsv
    python -X utf8 tools/textcov.py cover SCENE RUNDIR..  write work/qa/cover/SCENE/log.txt for textcover.py
    python -X utf8 tools/textcov.py show RUNDIR..         print the strings the runs drew that match no row

A line of a script is known by the instruction that drew it. Text of the tables and the executable is known by its
content: the whole string, a filled format string, or a part between two control commands. The engine's escapes for
long strings are expanded first. The key in strings.tsv stands for the id (its CRC32), not an address: the disc
moves strings, the ids stay.
"""
import json
import re
import sys
import zlib
from bisect import bisect_right
from collections import defaultdict
from functools import cache
from pathlib import Path
from struct import unpack_from

import english
import stcm

ROOT = Path(__file__).resolve().parents[1]
COVER = ROOT/'work/qa/cover'
DIALOGUE = 0x1CCD44             # caller of the text routine for a line in a bubble
CODES = re.compile(rb'#[A-Za-z]+\[[^]]*\]')
SPEED = re.compile(rb'#Speed\[[^]]*\]')
SPLIT = re.compile(rb'#[A-Za-z]+\[[^]]*\]|#n')
FORMAT = re.compile(rb'%[-+.0-9]*[sdfc]')


@cache
def rows():
    """[(row, bytes on the disc before escapes)] of every string the build writes in English."""
    pool = english.Pool()
    out = []
    for edits in english.banks(pool).values():
        out += [(row, english.encode(row)) for row, _ in edits if row['en'] and not english.protected(row)]
    return out, list(pool.strings)


def key(row_id):
    return f'{zlib.crc32(row_id.encode()):08X}'


@cache
def instructions():
    """{(archive slot, member): (instruction offsets, [rows of each])}."""
    by_member = defaultdict(list)
    for row, _ in rows()[0]:
        name = row['id'].split('_')[0]
        if name in ('event', 'minku'):
            for m in row.get('members', [int(row['id'].split('_')[1])]):
                by_member[5 if name == 'event' else 1, m].append(row)
    out = {}
    with open(ROOT/'rom/Nuga-Cel!.iso', 'rb') as disc:
        for name, members, base, data in stcm.scripts(disc):
            if name not in ('event', 'minku'):
                continue
            p = data.index(b'CODE_START_\0') + 12
            end = stcm.u32(data, 32) - 12
            starts = []
            while p < end:
                starts.append(p)
                p += stcm.u32(data, p+12)
            for m in members:
                slot = 5 if name == 'event' else 1
                held = defaultdict(list)
                for row in by_member[slot, m]:
                    if row.get('base', base) == base:
                        held[starts[bisect_right(starts, row['ptr'])-1]].append(row)
                old = out.get((slot, m))
                if held or not old:
                    out[slot, m] = (starts, held)
    return out


@cache
def opcodes():
    """{event member: {instruction offset: opcode, -1 for a call}}."""
    out = {}
    with open(ROOT/'rom/Nuga-Cel!.iso', 'rb') as disc:
        for name, members, _, data in stcm.scripts(disc):
            if name == 'event':
                starts = instructions()[5, members[0]][0]
                ops = {p: -1 if stcm.u32(data, p) else stcm.u32(data, p+4) for p in starts}
                out.update(dict.fromkeys(members, ops))
    return out


def norm(raw):
    pool = rows()[1]
    raw = re.sub(rb'\x01(.)(.)', lambda m: pool[(m[1][0]-0x30 << 6) + m[2][0]-0x30], raw, flags=re.S)
    return SPEED.sub(b'', raw)


@cache
def tables():
    """Exact strings, their parts, long strings to look for inside a text, and format strings."""
    exact, parts, long, formats = defaultdict(set), defaultdict(set), [], []
    for row, raw in rows()[0]:
        if row['id'].startswith(('event', 'minku')):
            continue
        raw = norm(raw)
        exact[raw].add(row['id'])
        if FORMAT.search(raw):
            pieces = FORMAT.split(raw)
            kinds = [m[0][-1:] for m in FORMAT.finditer(raw)]
            body = re.escape(pieces[0])
            for kind, piece in zip(kinds, pieces[1:]):
                body += (rb'(.*?)' if kind == b's' else rb'([-+. \d]*)' if kind != b'c' else rb'(.)') + re.escape(piece)
            solid = len(re.sub(rb'[^A-Za-z]', b'', CODES.sub(b'', b''.join(pieces))))
            formats.append((re.compile(body, re.S), row['id'], solid))
        else:
            plain = CODES.sub(b'', raw).strip()
            if plain:
                parts[plain].add(row['id'])
            if len(plain) >= 8:
                long.append((raw, plain, row['id']))
    return exact, parts, long, formats


@cache
def by_content(text):
    """Ids of the table and executable strings inside one drawn text (normalised)."""
    exact, parts, long, formats = tables()
    found = set(exact.get(text, ()))
    plain = CODES.sub(b'', text)
    found |= parts.get(plain.strip(), set())
    if spots := re.findall(rb'#Pos\[(\d+),51\]([^#])', text):      # the name entry: one letter per box, two names
        for half in (range(0, 240), range(240, 640)):
            found |= parts.get(b''.join(c for x, c in spots if int(x) in half).strip(), set())
    for seg in SPLIT.split(text):
        found |= parts.get(seg.strip(), set())
    for raw, bare, row_id in long:
        if raw in text or bare in plain:
            found.add(row_id)
    for regex, row_id, solid in formats:
        m = regex.fullmatch(text)
        if not m and solid >= 3:
            m = regex.search(text)
        if m:
            found.add(row_id)
            for group in m.groups():
                if group and group != text and re.search(rb'[A-Za-z]', group):
                    found |= by_content(group)
    return frozenset(found)


def draws(run):
    """(slot, member, caller, instruction offset, frame, text) for each DRAW line."""
    where = None
    for line in (Path(run)/'log.txt').read_text(encoding='utf-8', errors='replace').splitlines():
        if line.startswith('SCRIPT '):
            _, slot, member, _ = line.split()
            where = int(slot), int(member)
        elif line.startswith('DRAW '):
            _, caller, off, frame, text = line.split()
            yield where, int(caller, 16), int(off, 16), int(frame[1:]), bytes.fromhex(text)


def script_rows(where, off, text, english_text=True):
    """Rows of the script line drawn at an instruction: its own, or the choices and the name tag set before it."""
    if where not in instructions():
        return []
    starts, held = instructions()[where]
    if off not in held and not (starts and starts[0] <= off <= starts[-1]):
        return []
    plain = [CODES.sub(b'', part).strip() for part in re.split(rb'#n', norm(text))]
    # A label of the debug menu is drawn with its number: "Background 1", "34816 Byte".
    plain += [p.decode('cp932', 'replace').strip('0123456789０１２３４５６７８９ ').encode('cp932', 'replace')
              for p in plain]
    whole = CODES.sub(b'', norm(text)).strip()
    own = held.get(off, [])
    if own and own[0]['box'] in ('dialogue', 'narration'):
        body = CODES.sub(b'', norm(english.encode(own[0]))).strip()
        if not english_text or body == whole or own[0]['jp'].count('#Swap'):
            return own
    out = []
    before = [r for s in starts if s <= off for r in held.get(s, ())][::-1]
    if english_text:
        for want in dict.fromkeys([whole, *plain]):
            for row in before:
                if row['box'] in ('choice', 'speaker', 'debug_option', 'debug_label') and \
                        CODES.sub(b'', norm(english.encode(row))).strip() == want:
                    out.append(row)
                    break
    return out


def ids(run):
    found = {}
    lost = []
    # The story tour (play_event.lua) names its shots by instruction: a line closed before its shot was not seen.
    shots = {int(off, 16) for off in re.findall(r'^SHOT ([0-9A-F]{8}) t', (Path(run)/'log.txt').read_text(
        encoding='utf-8', errors='replace'), re.M)}
    for where, caller, off, frame, text in draws(run):
        if caller == DIALOGUE and shots and off not in shots:
            continue
        hit = [r['id'] for r in script_rows(where, off, text)]
        hit += by_content(norm(text))
        if not hit and re.search(rb'[A-Za-z\x81-\xfc]', CODES.sub(b'', text).replace(b'#n', b'')):
            lost.append((caller, frame, text))
        for i in hit:
            found.setdefault(i, frame)
    return found, lost


def cover(scene, runs):
    found = {}
    for run in runs:
        found.update(ids(run)[0])
    # A name tag is one fixed window: the same name in the same script draws the same picture, whoever's line it is.
    # The game skips the drawing when the name is already up, so its other copies leave no trace of their own.
    for _, held in instructions().values():
        tags = [r for rows_ in held.values() for r in rows_ if r['box'] == 'speaker']
        seen = {r['en']: found[r['id']] for r in tags if r['id'] in found}
        found.update({r['id']: seen[r['en']] for r in tags if r['id'] not in found and r['en'] in seen})
    out = COVER/scene
    out.mkdir(parents=True, exist_ok=True)
    # Drawn is not seen: the lines listed as never visible stay out of the log, though the scene has played them.
    unseen = {line.split('\t')[0] for line in (ROOT/'docs/text_unshown.tsv').read_text(encoding='utf-8').splitlines()}
    (out/'log.txt').write_text(''.join(f'TEXT {key(i)}\n' for i in sorted(found) if i not in unseen), encoding='utf-8')
    return found


def strings():
    keys = [key(r['id']) for r, _ in rows()[0]]
    assert len(set(keys)) == len(keys), 'two ids share a key'
    (ROOT/'build/strings.tsv').write_text(''.join(f"{r['id']}\t{key(r['id'])}\n" for r, _ in rows()[0]),
                                          encoding='utf-8')
    (ROOT/'build/text.tsv').write_text('id\tgroup\tjp\ten\n' + ''.join(
        f"{r['id']}\t{r['box']}\t{r['jp']}\t{r['en']}\n" for r, _ in rows()[0]), encoding='utf-8')
    print(f'{len(keys)} strings')


if __name__ == '__main__':
    command, args = sys.argv[1], sys.argv[2:]
    if command == 'strings':
        strings()
    elif command == 'cover':
        print(len(cover(args[0], args[1:])), 'strings')
    else:
        for run in args:
            found, lost = ids(run)
            print(f'{run}: {len(found)} strings known')
            for caller, frame, text in lost:
                print(f'  {caller:06X} f{frame} {text.decode("cp932", "replace")}')

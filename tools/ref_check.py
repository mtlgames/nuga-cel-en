"""What the English disc actually shows: follow the game's own pointers in the built files and compare the text there.

Run by tools/disc_check.py on the two unpacked discs.
- Every reference of every extracted row is followed: a translated row must lead to its English, any other row to its
  original Japanese. Rows followed are counted per table. A script pointer has to land on a string block with a sound
  header, inside the declared script.
- The hooks the text depends on (long strings, font, movies, name entry) jump to the assembled routines.
- No code or pointer word of the executable may still lead to the Japanese of a translated row.
- jp_left.py's scan over the executable's text ranges, its second segment and the text members: every Japanese run
  left must have a reason in tools/jp_left.tsv (the old literal of a moved row needs none: the check above covers it).
"""
import json
import sys
from collections import Counter
from struct import pack, unpack_from

import english
from elf_text import END, references
from insert import VERTICAL_CALLS
from marker import protected
from skill import SCRIPTS
from stcm import blocks, require, subfiles, u32
from uni import read_uni

sys.path.append(SCRIPTS)
import jp_left  # noqa: E402

ROOT = english.ROOT
KNOWN = ROOT/'tools/jp_left.tsv'     # key, run, reason
TEXT_START = 0x37C000                # keyboard tables, then the string literals up to END
ARCHIVES = {'01_minku.uni': 'minku', '02_sd.uni': 'sd', '05_event.uni': 'event'}


def cstr(data, at):
    return bytes(data[at:data.index(0, at)])


def intended(row):
    """The bytes the game has to read for this row."""
    if row['en'] and not protected(row):
        return english.encode(row)
    return english.codec.encode(row['jp'])


def offset_of(data, addr):
    """File offset of an address in either segment of an executable."""
    if addr >= english.SEGMENT:
        return unpack_from('<I', data, english.PHDR+4)[0] + addr - english.SEGMENT
    return addr - english.BASE


def pointer(data, ref):
    """The address one reference loads: a data word, or LUI + ADDIU / ORI / DADDIU."""
    if len(ref) == 1:
        return u32(data, ref[0] - english.BASE)
    hi, lo = (u32(data, p - english.BASE) for p in ref)
    low = lo & 0xFFFF
    if lo >> 26 != 13 and low >= 0x8000:
        low -= 0x10000
    return ((hi & 0xFFFF) << 16) + low


def expander(built):
    """Undo the byte-01 escapes with the string table the built executable holds."""
    _, symbols = english.assemble()
    table = offset_of(built, symbols['strings'])

    def expand(raw):
        parts = raw.split(b'\x01')
        out = parts[0]
        for part in parts[1:]:
            n = (part[0] - 0x30 << 6) + part[1] - 0x30
            out += cstr(built, offset_of(built, u32(built, table + 4*n))) + part[2:]
        return out
    return expand


def hooks(symbols):
    """[(address, words)] the built executable has to hold for the game to reach the code of english.asm and
    vertical.asm. Written down here apart from the patchers, so the two have to agree."""
    def jal(name):
        return 0x0C000000 | symbols[name] >> 2

    def jump(name):
        return 0x08000000 | symbols[name] >> 2

    skip = 0x10000000 | (0x2040F4 - english.COPY - 12) >> 2     # b past the loop the call replaces
    return [(english.ADVANCE, [jal('advance'), 0]), (english.COPY, [jal('copy'), 0, skip, 0]),
            (english.PLAYER_END, [jump('movie'), 0]),
            (0x1C9A94, [jal('plate'), 0, 0x24030002, 0, 0, 0, 0]),
            (0x2245E4, [jal('key_label')]), (0x224774, [jal('key_label')]),
            (0x223ACC, [jump('key_pick'), 0]), (0x223B28, [jump('key_cancel')]),
            *[(addr, [jump(name), 0]) for addr, name in (
                (0x2220C0, 'name_put'), (0x222530, 'name_load'), (0x2223C0, 'name_get'), (0x2224C0, 'name_clear'),
                (0x223260, 'name_next'), (0x222F00, 'name_draw'), (0x222DC0, 'name_cursor'))],
            (0x222344, [jal('name_back'), 0, 0, 0, 0]),
            *[(addr, [0x0C000000 | english.SEGMENT >> 2]) for addr in VERTICAL_CALLS]]


def hook_problems(built, code, symbols):
    """Jumps that do not lead to their routine, and routines that are not the assembled ones."""
    bad = []
    for addr, words in hooks(symbols):
        at = addr - english.BASE
        if built[at:at+4*len(words)] != pack(f'<{len(words)}I', *words):
            bad.append(f'hook at {addr:#x}: not the jump to its routine')
    size = symbols['advances'] - english.CODE       # the tables behind the code are filled in by the build
    at = offset_of(built, english.CODE)
    if built[at:at+size] != code[:size]:
        bad.append('the hook routines are not the assembled english.asm')
    return bad


def follow_elf(original, built, rows, want=intended):
    """(problems, rows followed) for the executable's table."""
    bad, followed = [], 0
    for row in rows:
        text = want(row)
        for ref in row['ptr']:
            require(pointer(original, ref) == row['offset'], f"{row['id']}: original reference")
            target = pointer(built, ref)
            at = offset_of(built, target)
            found = cstr(built, at) if 0 <= at < len(built) else None
            if found != text:
                bad.append(f"{row['id']}: reference {ref[0]:#x} leads to {target:#x}, not to the intended text")
        followed += 1
    return bad, followed


def stale(built, rows, want=intended):
    """Readers that still load the Japanese of a translated row, anywhere in it."""
    segment = bytes(0x100000) + bytes(built[0x100000 - english.BASE:END - english.BASE])
    refs = references(segment)
    bad = []
    for row in rows:
        if want(row) == english.codec.encode(row['jp']):
            continue
        for addr in range(row['offset'], row['offset'] + row['max'] + 1):
            bad += [f"{row['id']}: {ref[0]:#x} still reads the Japanese at {addr:#x}" for ref in refs.get(addr, [])]
    return bad


def block_header(data, at, size):
    """Byte length of the string block at `at` if it is well formed and ends inside `size`, else None."""
    if at + 16 > size:
        return None
    kind, words, flag, length = unpack_from('<4I', data, at)
    return length if kind == 0 and flag == 1 and 0 < length == 4*words and at + 16 + length <= size else None


def block_starts(original, data, head, characters):
    """(where a text pointer may lead, offsets from the script's start; declared end of the script): the inline blocks
    of the original code and the chain of blocks appended behind the original script."""
    length = u32(original, head + 32) + 40*u32(original, head + 36)     # through the export table
    starts = {body - 16 for _, _, body, _, _ in blocks(original[head:head + length], characters)}
    at, end = (dict(subfiles(x))[head] for x in (original, data))       # the script's own entry, not always the last
    while at < end and (n := block_header(data, head + at, head + end)):
        starts.add(at)
        at += 16 + n
    require(at >= end, f'appended block at {at:#x} has a bad header')
    return starts, end


def follow_member(original, data, rows, expand, sd, characters=(), want=intended):
    bad = []
    if not sd:
        head = rows[0]['base']
        try:
            starts, end = block_starts(original, data, head, characters)
        except ValueError as error:
            return [f"{rows[0]['id']}: {error}"], len(rows)
    for row in rows:
        if sd:
            at = u32(data, row['ptr']) if data.startswith(b'TLL000') else row['offset']
            found = expand(cstr(data, at))
        else:
            v = u32(data, head + row['ptr'])
            n = block_header(data, head + v, head + end) if v in starts else None
            body = bytes(data[head+v+16:head+v+16+n]) if n else b''
            if b'\0' not in body:
                bad.append(f"{row['id']}: the pointer does not lead to a string block with a sound header")
                continue
            found = body[:body.index(0)]
        if found != want(row):
            bad.append(f"{row['id']}: the built file does not lead to the intended text")
    return bad, len(rows)


def banks():
    """{table name: rows}"""
    return {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((ROOT/'script').glob('*.json'))
            if p.stem != 'keyboard'}


def members_of(bank, rows):
    return rows[0].get('members') or [int(bank.split('_')[1])]


def japanese(data, lo, hi):
    """[(offset, run)]: kana and kanji runs of two characters or more."""
    return [(s, data[s:e].decode('cp932', 'replace')) for s, e in jp_left.scan(data, jp_left.sjis_char, lo, hi, 2)]


def owner(rows, at):
    return next((r for r in rows if r['offset'] <= at < r['offset'] + r['max'] + 1), None)


def elf_runs(built, tables):
    """{(key, run)} left in the executable's text ranges and second segment."""
    keyboard = json.loads((ROOT/'script/keyboard.json').read_text(encoding='utf-8'))
    out = set()
    for s, run in japanese(built, TEXT_START - english.BASE, END - english.BASE):
        row = owner(tables['elf'] + keyboard, s + english.BASE)
        if row and row in tables['elf'] and intended(row) != english.codec.encode(row['jp']):
            continue    # the old literal of a moved row: stale() shows that nothing reads it
        out.add((row['id'] if row else f'elf@{s + english.BASE:06X}', run))
    pos, size = unpack_from('<I', built, english.PHDR+4)[0], unpack_from('<I', built, english.PHDR+16)[0]
    out |= {('PH1', run) for _, run in japanese(built, pos, pos + size)}
    return out


def member_runs(original, data, rows, label, characters):
    """{(key, run)} left in one member: a database whole; in a script every inline string block of the code, extracted
    or not, and whatever was appended to it."""
    if 'base' not in rows[0]:
        return {((owner(rows, s) or {}).get('id', f'{label}@{s:X}'), run) for s, run in japanese(data, 0, len(data))}
    head = rows[0]['base']
    old_size, size = (list(subfiles(x))[-1][1] for x in (original, data))
    length = u32(original, head + 32) + 40*u32(original, head + 36)     # through the export table
    spans = [(body, body + n) for _, _, body, n, _ in blocks(original[head:head + length], characters)]
    out = set()
    for lo, hi in spans + [(old_size, size)]:     # offsets from the start of the script, as in the rows
        for s, run in japanese(data, head + lo, head + hi):
            row = owner(rows, s - head)
            out.add((row['id'] if row else f'{label}@{s:X}', run))
    return out


def known():
    out = {}
    for line in KNOWN.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            key, run, reason = line.split('\t')
            require(reason, f'{key}: no reason')
            out[key, run] = reason
    return out


def check(old, new):
    """(problems, report lines, {(key, run)} of Japanese left) for two unpacked discs."""
    tables = banks()
    original, built = ((root/'slpm_551.93').read_bytes() for root in (old, new))
    expand = expander(built)
    bad = hook_problems(built, *english.assemble())
    problems, followed = follow_elf(original, built, tables['elf'])
    bad += problems
    counts = Counter(elf=followed)
    bad += stale(built, tables['elf'])
    left = elf_runs(built, tables)
    characters = [r['jp'] for r in tables['sd_00']]     # speaker names, for the script walker
    translated = Counter(elf=sum(bool(r['en']) and not protected(r) for r in tables['elf']))
    for name, prefix in ARCHIVES.items():
        wanted = {}
        for bank, rows in tables.items():
            if bank.startswith(prefix + '_') and rows:
                translated[prefix] += sum(bool(r['en']) and not protected(r) for r in rows)*len(members_of(bank, rows))
                for member in members_of(bank, rows):
                    wanted[member] = rows
        seen = set()
        with (old/'union'/name).open('rb') as a, (new/'union'/name).open('rb') as b:
            for (member, before), (_, data) in zip(read_uni(a), read_uni(b), strict=True):
                if member not in wanted:
                    continue
                seen.add(member)
                rows = wanted[member]
                problems, n = follow_member(before, data, rows, expand, prefix == 'sd', characters)
                bad += [f'{name} member {member}: {p}' for p in problems]
                counts[prefix] += n
                left |= member_runs(before, data, rows, f'{prefix}_{member:03d}', characters)
        bad += [f'{name}: member {member} with text is missing' for member in sorted(set(wanted) - seen)]
    reasons = known()
    bad += [f'Japanese left with no reason: {key} {run!r}' for key, run in sorted(left - set(reasons))]
    report = [f'{name}: {counts[name]} rows followed, {translated[name]} of them in English'
              for name in ('elf', 'sd', 'minku', 'event')]
    report.append(f'{len(left)} Japanese runs kept, each with a reason')
    return bad, report, left

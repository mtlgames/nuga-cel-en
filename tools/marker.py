"""Build an instrumented English text disc and measure the engine."""
import argparse
import hashlib
import json
import re
from collections import defaultdict

import marker_qa
import windows
from build import ROOT, build, check_rom
from marker_qa import OUT, ISO
from stcm import require

CONTROL = re.compile(r'##?[A-Za-z]+\[[^]]*\]|%[-.0-9]*[dsf]')
FILL = " The quick brown fox jumps over the lazy dog. " * 2


def protected(row):
    if row["status"] == "data":
        return True
    if row['id'].startswith(('elf_', 'minku_')):
        return not re.search('[ぁ-ヿ一-龯Ａ-ＺA-Za-z]', CONTROL.sub('', row['jp']))
    return False


def tag(n):
    digits = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    return ''.join(digits[(n // d) % 36] for d in (1296, 36, 1))


def probe(row, code, width):
    label = '[' + code + ']' if width >= 5 else code
    lines = []
    for line in row['jp'].split('#n'):
        body = []
        # Keep printf arguments and cursor commands in their original order.
        parts = re.split('(' + CONTROL.pattern + ')', line)
        for i, part in enumerate(parts):
            if i % 2:
                body.append(part)
            elif part.strip():
                body.append((label + FILL)[:width] if not any(code in s for s in body)
                            or '#Pos' in parts[i-1] else '')
        lines.append(''.join(body))
    if row['box'] == 'dialogue':
        lines[0] = '#Speed[0]' + lines[0]
    return '#n'.join(lines)


def banks():
    edits = defaultdict(list)
    n = 0
    index = []
    for path in sorted((ROOT / 'script').glob('*.json')):
        for row in json.loads(path.read_text(encoding='utf8')):
            if protected(row):
                if path.stem == 'sd_18':
                    edits[path.stem].append((row, row['jp'].encode('cp932')))
                continue
            n += 1
            box = row['box']
            width = {'dialogue': 24, 'choice': 21, 'narration': 21, 'speaker': 10,
                     'tooltip': 21, 'memory_card': 45, 'debug_option': 27,
                     'ui': 6, 'battle': 10, 'name_menu': 7,
                     'OriginChara_name': 8, 'OriginRandName_name': 8,
                     'OriginCostume_name': 14, 'OriginItem_name': 13,
                     'OriginItem_description': 19, 'OriginWeapon_name': 12,
                     'OriginCostume_description': 19, 'OriginFacilities_description': 21,
                     'OriginSkillAuto_description': 23, 'OriginSkillBattle_description': 13,
                     'OriginSkillAuto_name': 14, 'OriginSkillBattle_name': 12,
                     'OriginFacilities_name': 15, 'OriginDungeonPreset_name': 15,
                     'OriginHeroRandomName_given': 6, 'OriginHeroRandomName_surname': 6,
                     }.get(box, 10)
            if path.stem == 'elf':
                p = row['offset']
                if p in (0x390360, 0x392AF0, 0x392100, 0x390778, 0x390780):
                    width = 2
                elif p in (0x3901B0, 0x390E60, 0x390E80, 0x390EA0, 0x390EC0, 0x38FC80,
                           0x383CD8, 0x383CE0, 0x383CE8):
                    width = 3
                elif p in (0x390AA0, 0x390B10) or 0x390B78 <= p <= 0x390BA8:
                    width = 17
                elif p in (0x390170, 0x38FFE0, 0x390040):
                    width = 23
                elif 0x38FD78 <= p <= 0x38FDA8 or p == 0x392980:
                    width = 12
                elif 0x38F958 <= p <= 0x38F980:
                    width = 19
                elif 0x383C60 <= p <= 0x383CF0:
                    width = 8
            if '#Swap' in row['jp']:
                width = 10
            code = 'x' + tag(n)[-1] if width == 2 else tag(n)
            while True:
                msg = probe(row, code, width)
                if 'field' not in row or len(msg) <= row['max']:
                    break
                width -= 1
                require(width >= 3, row['id'])
            require(code in msg, row['id'])
            edits[path.stem].append((row, msg.encode('ascii')))
            index.append('\t'.join([code, row['id'], box, msg]))
    require(n == 8491 and len({l.split('\t')[0] for l in index}) == n, 'marker coverage')
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/'index.tsv').write_text('\n'.join(index)+'\n', encoding='utf8')
    print(f"{n} markers", flush=True)
    return edits


def checked_build(edits, force):
    # The harness rechecks this phase after later translation edits. Key the
    # marker image to its actual inputs, independent of the English fields.
    recipe = hashlib.sha256()
    for name in ('marker.py', 'insert.py', 'build.py', 'vertical.asm', 'uni.py', 'stcm.py'):
        recipe.update((ROOT/'tools'/name).read_bytes())
    for bank, entries in edits.items():
        recipe.update(bank.encode())
        for row, raw in entries:
            meta = {k: v for k, v in row.items() if k not in ('en', 'notes', 'status')}
            recipe.update(json.dumps(meta, sort_keys=True).encode() + raw)
    stamp = OUT/'build.sha256'
    def signature():
        with ISO.open('rb') as f:
            return recipe.hexdigest() + ' ' + hashlib.file_digest(f, 'sha256').hexdigest()
    if not force and ISO.exists() and stamp.exists() and stamp.read_text() == signature():
        check_rom.check()
    else:
        build(ISO, edits)
        stamp.write_text(signature(), encoding='ascii')


def check(edits):
    text = OUT/'text.tsv'
    windows.export(edits, text)
    marker_qa.check()
    for _, _, _, shot in windows.limits().values():
        marker_qa.proof(ROOT/shot)
    marker_qa.run('tools/skill.py', 'boxes.py', text, 'docs/boxes.tsv')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    edits = banks()
    checked_build(edits, not args.check)
    if args.check:
        check(edits)

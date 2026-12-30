"""Map extracted rows to measured layout variants and export the drawn text."""
import re
from pathlib import Path

from build import ROOT
from stcm import require

# Use all applicable boxes. Lists, equipped fields and detail panels differ.
SHARED = {
    'dialogue': ('bubble_right', 'bubble_left', 'panel'),
    'speaker': ('tag',),
    'OriginChara_name': ('tag', 'actor', 'formation_strip', 'turn_strip', 'roster'),
    'OriginRandName_name': ('actor', 'formation_strip', 'turn_strip', 'roster'),
    'OriginRoulette_name': ('actor',),
    'OriginHeroRandomName_given': ('input',),
    'OriginHeroRandomName_surname': ('input',),
    'OriginCostume_name': ('shop_costume', 'equipped', 'recipe', 'battle_gear'),
    'OriginItem_name': ('shop_item', 'ingredient', 'ingredient_count', 'loot'),
    'OriginWeapon_name': ('equipped',),
    'OriginCostume_description': ('description',),
    'OriginItem_description': ('description',),
    'OriginItem_effect': ('target',),
    'OriginSkillAuto_description': ('passive_detail',),
    'OriginSkillAuto_name': ('passive',),
    'OriginSkillBattle_name': ('skill', 'battle_list', 'battle_detail'),
    'OriginSkillBattle_description': ('skill_detail',),
    'OriginSkillBattle_target': ('target',),
    'OriginDungeonPreset_name': ('map_value', 'map_destination'),
    'OriginFacilities_name': ('map_value',),
    'OriginFacilities_description': ('map_help',),
    'OriginArea_name': ('map_value',),
    'OriginArmy_name': ('map_value',),
    'OriginArmy_note': ('map_value',),
    'OriginEvent_title': ('map_action',),
    'OriginItemRelease_notice': ('panel',),
    'OriginClassified_label': ('debug_option',),
}


def groups(row):
    box, p = row['box'], row['offset']
    if box in SHARED:
        return SHARED[box]
    if box == 'tooltip':
        if '#Scale[0.75]' not in row['jp']:
            return ('tooltip',)
        return ('map_help' if '#n' in row['jp'] else 'map_confirm',)
    if box == 'narration':
        return ('caption' if row['id'].startswith('minku') else 'tutorial',)
    if box == 'memory_card':
        if 0x383CD8 <= p <= 0x383CE8:
            return ('date',)
        return ('slot' if p >= 0x383C60 else 'memory_card',)
    if box not in ('ui', 'battle'):
        return (box,)
    if p in (0x390360, 0x392AF0):
        return ('stats',)
    if p == 0x392100:
        return ('hp',)
    if box == 'battle':
        if p == 0x392980:
            return ('commands',)
        if p in (0x3918B0, 0x3918E0, 0x393350):
            return ('yes_no',)
        return ('battle_label',)
    if p in (0x390778, 0x390780):
        return ('input_button',)
    if 0x390E60 <= p <= 0x390EC0:
        return ('input_mode',)
    if p == 0x38D8C0:
        return ('video',)
    if p in (0x38E9C8, 0x38E9D0, 0x38E9E0):
        return ('purchase',)
    if 0x38FD78 <= p <= 0x38FDA8:
        return ('dungeon',)
    if p in (0x390AA0, 0x390B10):
        return ('shop',)
    if 0x390B78 <= p <= 0x390BA8:
        return ('heal',)
    if p in (0x38FFE0, 0x390040, 0x390170):
        return ('formation',)
    if p == 0x3901B0:
        return ('deploy',)
    if 0x38F958 <= p <= 0x38F980:
        return ('recruit',)
    if 0x390860 <= p <= 0x390910:
        return ('map_action',)
    if 0x390930 <= p <= 0x390A60:
        return ('tooltip',)
    if p in (0x38FBB0, 0x38FC80) or 0x38FC40 <= p <= 0x38FC50:
        return ('detail_label',)
    if p == 0x38F690:
        return ('level',)
    if 0x390630 <= p <= 0x390710:
        return ('confirm',)
    if p == 0x38EEB0:
        return ('synthesis',)
    if 0x391490 <= p <= 0x3915B0:
        return ('map_cost',)
    if 0x38D600 <= p <= 0x38D780 or 0x38E5E0 <= p <= 0x38E8F0:
        return ('notice',)
    return ('prompt',)


# Substitutions start afresh per literal. A %s that carries a previously
# formatted screen contributes no new ink to this fragment.
ARGUMENTS = {
    0x383CF0: (6, 6, 7, 5, 5),
    0x38F690: (8, 12, 14, 7, 3, 3, 3, 3, 3, 3),
    0x38EEB0: (13, 13, 13),
    0x3906C0: (6, 6),
    0x390670: (8,),
    0x38FC80: (12, 2, 13),
    0x38FBB0: (13,),
    0x38E630: (8, 10, 3),
    0x38E5E0: (8, 10),
}
COMMAND = re.compile(r'##?[A-Za-z]+\[[^]]*\]|%[-.0-9]*[dsf]')


def drawn(row, msg, fill='M'):
    """Return independent lines after cursor resets, including variable ink."""
    p = row['offset']
    args = iter(ARGUMENTS.get(p, ()))
    def expand(match):
        token = match[0]
        if token.startswith('#Pos'):
            return '\n'
        if token.startswith('#Swap'):
            return fill*12
        if token.startswith('#I['):
            return fill*2
        if token == '%s':
            if (0x390E60 <= p <= 0x390EC0 or 0x391490 <= p <= 0x3915B0):
                return ''
            default = 4 if p in (0x383CD8, 0x383CE0, 0x383CE8) else 14
            return fill*next(args, default)
        if token.startswith('%'):
            return '999'
        return ''
    return COMMAND.sub(expand, msg.replace('#n', '\n')).strip('\n')


def limits():
    result = {}
    for line in (ROOT/'docs/boxes.tsv').read_text(encoding='utf8').splitlines():
        if not line or line.startswith('#'):
            continue
        key, mode, px, shot, rows, advance, note = line.split('\t')
        require(key not in result and mode == 'px' and note, key)
        result[key] = (int(px), int(rows), float(advance), shot)
    return result


def export(edits, output: Path):
    windows = limits()
    used = set()
    lines = []
    failures = []
    for bank in edits.values():
        for row, raw in bank:
            if row['status'] == 'data':
                continue
            msg = raw.decode('ascii')
            en = drawn(row, msg)
            jp = drawn(row, row['jp'])
            for i, group in enumerate(groups(row)):
                key = row['id'] + (f'#{i+1}' if i else '')
                used.add(group)
                px, height, advance, shot = windows[group]
                parts = en.split('\n')
                # The two narrow vertical name strips pair letters after five.
                if group in ('turn_strip', 'formation_strip'):
                    n = 2 if len(en) > 5 else 1
                    parts = [en[j:j+n] for j in range(0, len(en), n)]
                width = max(map(len, parts))*advance
                # #Pos starts another field, not another line of the same box.
                rows = max(len(drawn(row, s).split('\n')) for s in re.split(r'#Pos\[[^]]*\]', msg))
                if group in ('turn_strip', 'formation_strip'):
                    rows = len(parts)
                if width > px or rows > height:
                    failures.append(f'{key} {group}: {width:.1f}px x {len(parts)} > {px}px x {height}')
                lines.append('\t'.join((key, group, jp.replace('\n', r'\n'), r'\n'.join(parts))))
    require(used == windows.keys(), f'unused measurements: {windows.keys()-used}')
    require(not failures, f'{len(failures)} overflows: {failures[:10]}')
    output.write_text('\n'.join(lines)+'\n', encoding='utf8')
    print(f'{len(lines)} placements checked against {len(used)} measured boxes', flush=True)


def export_english(output: Path):
    """Export every translated English placement mapped to its measured docs/boxes.tsv group."""
    import adapter
    import english
    windows = limits()
    used = set()
    lines = []
    for bank in english.banks(english.Pool()).values():
        for row, _ in bank:
            if not row['en'] or english.protected(row):
                continue
            en = drawn(row, adapter.wrap(row, row['en']))
            jp = drawn(row, row['jp'])
            for i, group in enumerate(groups(row)):
                key = row['id'] + (f'#{i+1}' if i else '')
                used.add(group)
                parts = en.split('\n')
                if group in ('turn_strip', 'formation_strip'):
                    n = 2 if len(en) > 5 else 1
                    parts = [en[j:j+n] for j in range(0, len(en), n)]
                lines.append('\t'.join((key, group, jp.replace('\n', r'\n'), r'\n'.join(parts))))
    require(used == windows.keys(), f'unused measurements: {windows.keys()-used}')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('\n'.join(lines) + '\n', encoding='utf8')
    print(f'{len(lines)} English placements exported for {len(used)} measured boxes', flush=True)


if __name__ == '__main__':
    import subprocess
    import sys
    from skill import SCRIPTS
    if '--check' not in sys.argv:
        sys.exit('usage: python -X utf8 tools/windows.py --check')
    out = ROOT/'build/boxes_text.tsv'
    export_english(out)
    sys.exit(subprocess.run([sys.executable, '-X', 'utf8', str(Path(SCRIPTS)/'boxes.py'),
                             str(out), str(ROOT/'docs/boxes.tsv')], cwd=ROOT).returncode)

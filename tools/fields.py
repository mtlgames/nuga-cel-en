"""What the game puts into each %s of the executable's format strings, and how wide the result is drawn.

    python -X utf8 tools/fields.py [--write]     # compare tools/recipes.tsv with the disc (or write it)

Each slot gets the widest string the game can put there, taken from the English tables: not an estimate per letter.
`#Scale` and `#Width` change the letter size, `#I[n]` draws an icon, `#Pos` and `#n` start a new line.
The call sites were read in the disassembly; the address of each format is its key in SLOTS.
"""
import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from struct import unpack_from

import vwf

ROOT = Path(__file__).resolve().parents[1]
RECIPES = ROOT/'tools/recipes.tsv'     # result, ingredient, ingredient: sd_04 record numbers
TYPED = 6                              # letters per half of a typed name (tools/english.asm)
SINGLE = 10                            # letters of a single typed name (name entry mode 1, tools/english.asm)
# What the name entry stores as one byte (docs/re/font.md). Everything else it offers takes two places for 24px.
TYPEABLE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!?-.'"
# Icon widths from the table at 0x29DBD0 (24-byte entries, +16). The cursor moves (width - 2) * scale.
ICONS = {0: 26, 17: 20}
TOKEN = re.compile(r'(##?[A-Za-z]+\[[^]]*\]|#n|%[-.0-9]*[dsf])')

# Format strings by address: one kind per %s. Numbers are full-width digits from the formatter at 1D0950, which
# clamps to the digits its caller asks for: 9 for money, no limit for amounts of HP, fatigue and control (the HP
# display is %3d, and a ward's control is a percentage).
SLOTS = {
    0x383CD8: ('n3',), 0x383CE0: ('n2',), 0x383CE8: ('n2',),
    0x383CF0: ('typed', 'typed', 'year', 'month', 'day'),
    0x38D600: ('army', 'area'), 0x38D620: ('area',), 0x38D6E0: ('army', 'area'),
    0x38D740: ('money',), 0x38D760: ('money',), 0x38D780: ('money',),
    0x38E5E0: ('name', 'skill'), 0x38FB28: ('name',),
    0x38E5F0: ('prefix', 'n3'), 0x38E600: ('prefix', 'n3'),
    0x38E610: ('prefix', 'money'), 0x38E620: ('prefix', 'money'),
    0x38E630: ('prefix', 'area', 'n3'), 0x38E650: ('prefix',),
    0x38E670: ('item',), 0x38E690: ('item',), 0x38ECC0: ('item',),
    0x38E6D0: ('n3',), 0x38E700: ('n3',), 0x38E730: ('n3',),
    0x38ED98: ('n3',), 0x38EDA0: ('n3',), 0x38EDA8: ('n3',), 0x38EDB0: ('n3',), 0x38EDB8: ('n3',),
    0x38EDC0: ('n3',),
    0x38EEB0: ('ingredient', 'ingredient', 'result'),
    0x38F170: ('name',),
    0x38F690: ('name', 'weapon', 'costume', 'n3') + ('mark',)*6,
    0x38FBB0: ('item',), 0x38FC80: ('range', 'n2', 'target'),
    0x390670: ('single',), 0x3906C0: ('typed', 'typed'),
}
# %s that carries a whole screen built before (or a button label): no new ink in these fragments.
CARRIED = {0x390E60, 0x390E80, 0x390EA0, 0x390EC0, 0x391490, 0x3914D0, 0x391510, 0x391560, 0x391580, 0x3915B0}


@lru_cache(None)
def rows(bank):
    return json.loads((ROOT/f'script/{bank}.json').read_text(encoding='utf-8'))


def names(bank, box):
    return [r['en'] for r in rows(bank) if r['box'] == box and r['en'] and r['status'] != 'data']


def elf_en(offset):
    return next(r['en'] for r in rows('elf') if r['offset'] == offset)


def fill(fmt, *values):
    for value in values:
        fmt = fmt.replace('%s', value, 1)
    return fmt


def widest(strings, factor=1.0):
    return max(strings, key=lambda s: vwf.measure(s, factor))


def typed():
    return widest(TYPEABLE)*TYPED


@lru_cache(None)
def candidates(kind):
    """Every string that can reach a slot of this kind (for names and numbers: the widest one stands for all)."""
    if kind[0] == 'n' and kind[1:].isdigit():
        return ('９'*int(kind[1:]),)
    if kind == 'money':
        return ('９'*9,)
    if kind == 'typed':
        return (typed(),)
    if kind == 'single':
        return (widest(TYPEABLE)*SINGLE,)
    if kind == 'name':
        return (typed(), *names('sd_00', 'OriginChara_name'), *names('sd_09', 'OriginRandName_name'))
    if kind == 'item':
        return tuple(names('sd_04', 'OriginItem_name'))
    if kind == 'weapon':
        return tuple(names('sd_05', 'OriginWeapon_name'))
    if kind == 'costume':
        return tuple(names('sd_01', 'OriginCostume_name'))
    if kind == 'skill':
        return tuple(names('sd_03', 'OriginSkillAuto_name') + names('sd_11', 'OriginSkillBattle_name'))
    if kind == 'army':
        return tuple(names('sd_02', 'OriginArmy_name'))
    if kind == 'area':
        return tuple(names('sd_07', 'OriginArea_name'))
    if kind == 'target':
        return tuple(line for s in names('sd_11', 'OriginSkillBattle_target') for line in s.split('#n'))
    if kind == 'range':
        return tuple(elf_en(p) for p in (0x38FC40, 0x38FC48, 0x38FC50))
    if kind == 'mark':
        return ('△', '○', '◎')
    if kind == 'year':
        return (fill(elf_en(0x383CD8), widest(candidates('n3'))),)
    if kind == 'month':
        return (fill(elf_en(0x383CE0), widest(candidates('n2'))),)
    if kind == 'day':
        return (fill(elf_en(0x383CE8), widest(candidates('n2'))),)
    if kind == 'prefix':   # "Name: Skill " or "Name's ", built before the notice that starts with it
        name = widest(candidates('name'))
        return (fill(elf_en(0x38E5E0), name, widest(candidates('skill'))), fill(elf_en(0x38FB28), name))
    raise ValueError(kind)


def recipes():
    """[(ingredient, ingredient, result)] as English item names."""
    item = {r['record']: r['en'] for r in rows('sd_04') if r['box'] == 'OriginItem_name'}
    out = []
    for line in RECIPES.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            result, a, b = map(int, line.split('\t'))
            out.append((item[a], item[b], item[result]))
    return out


def formatted(entry):
    """Whether the row is a format string of the executable with something to put in."""
    return entry['id'].startswith('elf_') and '%s' in entry['jp'] and entry['offset'] not in CARRIED


def values(entry, factor):
    """The strings for the row's %s, the widest for each slot."""
    kinds = SLOTS[entry['offset']]
    if len(kinds) != entry['jp'].count('%s'):
        raise ValueError(f"{entry['id']}: {entry['jp'].count('%s')} slots, {len(kinds)} known")
    return [widest(candidates(k), factor) for k in kinds]


def layout(text, factor, args=()):
    """[(line, pixels)] as drawn. `factor` is the box's scale * width until the string sets its own."""
    args = iter(args)
    scale = width = None
    lines = [['', 0]]
    for i, part in enumerate(TOKEN.split(text)):
        size = factor if scale is None and width is None else (scale or 1)*(width or 1)
        if i % 2 == 0:
            add, px = part, vwf.measure(part, size)
        elif part == '#n' or part.startswith(('#Pos', '##Pos')):
            lines.append(['', 0])
            continue
        elif part.startswith('#Scale'):
            scale = float(part[part.index('[')+1:-1])
            continue
        elif part.startswith('#Width'):
            width = float(part[part.index('[')+1:-1])
            continue
        elif part.startswith('#I['):
            icon = int(part[3:part.index(',') if ',' in part else -1])
            add, px = '[icon]', int((ICONS[icon] - 2)*(scale or factor) + 0.5)
        elif part.startswith('%'):
            add = next(args, '') if part == '%s' else '999'
            px = vwf.measure(add, size)
        else:
            continue
        lines[-1][0] += add
        lines[-1][1] += px
    return [tuple(line) for line in lines]


def height(text, factor, args):
    """Rows the filled string takes. Each `#Pos` field starts again, so the tallest field counts."""
    left, tall = list(args), 0
    for field in re.split(r'##?Pos\[[^]]*\]', text):
        n = field.count('%s')
        lines = layout(field, factor, left[:n])
        del left[:n]
        while lines and not lines[-1][0]:       # a break at the end draws nothing
            lines.pop()
        tall = max(tall, len(lines))
    return tall


def disc_recipes():
    from extract import ORIGINAL
    from stcm import archive, u32
    with ORIGINAL.open('rb') as disc:
        data = next(d for m, d in archive(disc, 'sd') if m == 4)
    out = ['# result\tingredient\tingredient  (sd_04 records; python -X utf8 tools/fields.py --write)']
    for i in range(u32(data, 0x60)):
        a, b = unpack_from('<2I', data, 256 + 240*i + 0x54)
        if a or b:
            out.append(f'{i}\t{a}\t{b}')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    if '--write' in sys.argv:
        RECIPES.write_text(disc_recipes(), encoding='utf-8', newline='\n')
    elif RECIPES.read_text(encoding='utf-8') != disc_recipes():
        sys.exit('tools/recipes.tsv differs from the disc')
    print(f'{len(recipes())} recipes')

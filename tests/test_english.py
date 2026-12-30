"""Text wrapping, long strings, the proportional font, textures and the movie lists. No disc and no emulator."""
import json
import sys
from pathlib import Path
from struct import pack, pack_into, unpack_from

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import adapter  # noqa: E402
import art2  # noqa: E402
import disc_check  # noqa: E402
import english  # noqa: E402
import fields  # noqa: E402
import findings  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import keypad  # noqa: E402
import movies  # noqa: E402
import phase6_check  # noqa: E402
import ref_check  # noqa: E402
import vwf  # noqa: E402
from elf_text import END  # noqa: E402

ROW = next(r for r in json.loads((ROOT/'script/event_003.json').read_text(encoding='utf8'))
           if r['box'] == 'dialogue' and r['en'])
LUT = bytes(range(256))


def test_disc_check_finds_a_byte_outside_the_allowed_ranges():
    old = bytes(16)
    new = bytearray(old + b'more')
    new[2] = new[9] = 1
    assert disc_check.stray(old, bytes(new), [(2, 1), (16, 4)]) == [9]
    assert disc_check.stray(old, bytes(new), [(0, 16)]) == [16, 17, 18, 19]     # growth has to be declared
    assert disc_check.stray(old, old[:8], [(0, 8)]) == list(range(8, 16))
    assert disc_check.overlaps([(0, 4), (8, 4), (3, 2), (8, 4)]) == [(3, 2), (8, 4)]   # the same range twice too


def grown_elf():
    """A blank executable and the same with a second segment of 32 bytes."""
    old = bytes(0x3A0001 - english.BASE)
    pos = -(-len(old) // 16)*16
    new = bytearray(old.ljust(pos, b'\0') + bytes(32))
    pack_into('<I', new, english.PHDR+4, pos)
    pack_into('<II', new, english.PHDR+16, 32, 32)
    return old, new


def test_disc_check_rejects_a_byte_after_the_second_segment():
    old, new = grown_elf()
    assert disc_check.elf_problems(old, bytes(new), []) == []
    assert disc_check.elf_problems(old, bytes(new) + b'\1', [])
    new[len(old)] = 1                   # the padding up to 16 bytes
    assert disc_check.elf_problems(old, bytes(new), [])


def test_disc_check_allows_only_glyph_and_palette_changes_in_the_font():
    font = b'ART2' + pack('<3I', 4, 256, 256) + bytes(16 + 256*128 + 64)
    drawn = bytearray(font)
    drawn[disc_check.FONT_PALETTE] = 1
    drawn[32 + (ord('A')//16*28)*128 + ord('A') % 16*8] = 1
    assert disc_check.font_problems(font, bytes(drawn), LUT) == []
    assert disc_check.font_problems(font, b'X' + bytes(drawn[1:]), LUT)          # ART2 -> XRT2
    drawn[32 + 100*128 + 100] = 1       # cell 0x3C is no glyph of the English font
    assert disc_check.font_problems(font, bytes(drawn), bytes(256))


def synthesis_images():
    """The synthesis prompt's two instructions and string, before and after moving the string to PH[1]."""
    row = next(r for r in json.loads((ROOT/'script/elf.json').read_text(encoding='utf8')) if r['id'] == 'elf_38EEB0')
    old = bytearray(END - english.BASE)
    (hi, lo), = row['ptr']
    pack_into('<I', old, hi - english.BASE, 0x3C070039)     # lui a3, 0x39
    pack_into('<I', old, lo - english.BASE, 0x24E5EEB0)     # addiu a1, a3, -0x1150
    at = row['offset'] - english.BASE
    jp = english.codec.encode(row['jp'])
    old[at:at+len(jp)] = jp
    pos = len(old)
    new = old + ref_check.intended(row) + b'\0'
    pack_into('<I', new, english.PHDR+4, pos)
    pack_into('<I', new, hi - english.BASE, 0x3C070198)
    pack_into('<I', new, lo - english.BASE, 0x24E55000)
    return row, old, new


def test_a_prompt_pointed_back_at_the_japanese_is_reported():
    row, old, new = synthesis_images()
    assert ref_check.follow_elf(old, new, [row]) == ([], 1)
    assert ref_check.stale(new, [row]) == []
    for p in row['ptr'][0]:                                 # the two original instructions again
        new[p - english.BASE:p - english.BASE + 4] = old[p - english.BASE:p - english.BASE + 4]
    assert ref_check.follow_elf(old, new, [row])[0]
    assert ref_check.stale(new, [row])


def test_every_recipe_fits_the_synthesis_line_at_its_real_width():
    row = synthesis_images()[0]
    assert len(fields.recipes()) == 90
    assert not adapter.width_problems(row, row['en'])
    long = row['en'].replace('to use.', 'and use it.')
    assert any(p.startswith('synthesis') for p in adapter.width_problems(row, long))


def test_substitutions_use_the_widest_string_the_game_has():
    typed = fields.typed()
    assert len(typed) == 6 and vwf.measure(typed) == vwf.measure('WWWWWW') == 90      # M is as wide as W
    assert vwf.measure(fields.candidates('n3')[0]) == 72        # full-width digits, not 'M's
    assert max(map(vwf.measure, fields.candidates('item'))) >= 130
    prefix = fields.candidates('prefix')
    name = fields.widest(fields.candidates('name'))
    assert vwf.measure(name) > vwf.measure(typed)               # a listed name is wider still
    assert any(p.startswith(f'{name}: ') for p in prefix) and f"{name}'s " in prefix    # with the space
    for box in ('OriginChara_name', 'OriginRandName_name'):
        assert not adapter.width_problems({'id': 'sd_00_000000', 'box': box, 'offset': 0, 'jp': '名', 'max': 31}, typed)


def test_measure_rounds_each_letter_like_the_engine():
    table = vwf.advances()
    assert vwf.measure('Wi 1') == sum(int(table[ord(c)] + 0.5) for c in 'Wi 1')
    assert vwf.measure('ii', 0.8) == 2*int(table[ord('i')]*0.8 + 0.5)
    assert table[ord('W')] > table[ord('i')] and len({table[c] for c in b'0123456789'}) == 1


def test_wrap_breaks_between_words_only():
    text = 'The quick brown fox jumps over the lazy dog and keeps running through the long night. ' * 2
    out = adapter.wrap(ROW, text.strip())
    lines = out.split('#n')
    assert len(lines) > 1 and ' '.join(lines) == text.strip()
    for group, px, rows, factor in adapter.boxes(ROW):
        assert all(adapter.ink(line, factor) <= px for line in lines)


def test_wrap_repeats_the_shift_at_the_start_of_a_caption():
    row = next(r for r in json.loads((ROOT/'script/event_002.json').read_text(encoding='utf8'))
               if r['id'] == 'event_002_0074E0')
    lines = adapter.wrap(row, '#X[-20]This time, please put Murasaki in the bottom lane, back row.').split('#n')
    assert len(lines) == 2 and all(line.startswith('#X[-20]') for line in lines)


def test_escape_keeps_commands_and_arguments():
    pool = english.Pool()
    raw = b'#Color[2]a long description that will not fit#n%s more words here'
    short = pool.fit(raw, 30)
    assert len(short) <= 30 and b'#Color[2]' in short and b'#n' in short and b'%s' in short
    for text, n in pool.strings.items():
        short = short.replace(bytes((1, 0x30 + (n >> 6), 0x30 + (n & 63))), text)
    assert short == raw
    assert pool.fit(b'#Color[2]#Color[3]#Color[4]', 10) is None


@pytest.mark.parametrize('bpp', [4, 8])
def test_texture_keeps_untouched_pixels(bpp):
    rng = np.random.default_rng(1)
    colors = 16 if bpp == 4 else 256
    clut = rng.integers(0, 256, (colors, 4), np.uint8)
    clut[:, 3] = 0x80
    blob = b'ART2' + pack('<3I', bpp, 16, 16) + b'test'.ljust(16, b'\0') + rng.bytes(256*bpp//8) + clut.tobytes()
    image = art2.rgba(blob)
    assert bytes(art2.encode(blob, image)[0]) == blob
    image[3, 5] = art2.rgba(blob)[9, 9]
    changed = bytes(art2.encode(blob, image)[0])
    assert len(changed) == len(blob)
    assert (art2.rgba(changed) == image).all()


def test_textures_nested_in_a_model_are_found():
    texture = b'ART2' + pack('<3I', 4, 16, 16) + bytes(16) + bytes(128 + 64)
    data = b'XXXX' + bytes(60) + texture + bytes(12) + texture
    assert [(p, n) for p, _, n in art2.textures(data)] == [(64, 0), (64 + len(texture) + 12, 1)]


def test_mirrored_lettering():
    st = {**gfx.DEFAULT, 'size': 20}
    plain, flipped = (np.asarray(gfx.lettering('L', (0, 0, 32, 32), {**st, 'flip': f}, 'c', (20, 100, 1))[0])[..., 3] > 128
                      for f in (False, True))
    assert plain.any() and (plain.sum(0)[plain.sum(0) > 0][0] > plain.sum(0)[plain.sum(0) > 0][-1])
    assert flipped.sum(0)[flipped.sum(0) > 0][0] < flipped.sum(0)[flipped.sum(0) > 0][-1]


def test_movie_lists_end_and_point_at_letters():
    lists = movies.Lists()
    lists.add('0003', 10, 20, 1, 2, 3, 4, (255, 255, 255))
    lists.line('0003', 10, 20, 100, 200, 'Hi', movies.CELL, (255, 255, 255))
    base = 0x1990000
    blob, pointers = lists.pack(base, LUT)
    assert len(pointers) == 6
    at = pointers[3] - base
    assert unpack_from('<6h', blob, at) == (10, 20, 1, 2, 3, 4)
    assert unpack_from('<I', blob, at + 16)[0] == 0                             # a plain rectangle
    letters = unpack_from('<I', blob, at + movies.ITEM + 16)[0] - base
    assert blob[letters] == ord('H') and blob[letters + 2] == ord('i') and blob[letters + 4] == 0xFF
    assert unpack_from('<h', blob, at + 2*movies.ITEM)[0] == 0x7FFF


def test_shipped_movie_lists_are_clean():
    assert not movies.check()


def test_name_entry_selectors_are_english_and_apart_from_the_letters():
    assert not keypad.check()
    names = [key for key, *_ in keypad.labels()]
    pages = keypad.pages()
    for page, first in ((keypad.LETTERS, 'digits'), (keypad.DIGITS, 'letters')):
        cells = pages[page]
        at = next(i for i, c in enumerate(cells) if isinstance(c, int))
        assert at % keypad.COLUMNS == 0 and cells[at:] == [names.index(first), keypad.GAP, names.index('kana')]
    kana = pages[keypad.KANA]
    assert {i: names[c] for i, c in enumerate(kana) if isinstance(c, int)} == {
        38: 'letters', 39: 'digits', 48: 'symbols', 49: 'kanji'}
    data, grids, table, targets = keypad.build(0x1990000)
    assert len(table) == 8*len(names) and list(targets) == [2, 3, 0, 0, 0]
    letters = data[grids[keypad.LETTERS] - 0x1990000:]
    assert letters.startswith('ａｂｃ'.encode('cp932'))
    assert letters[120:127] == bytes((1, 0x30 + names.index('digits'))) + b'\x81\x40' + bytes((1, 0x34, 0))
    text = unpack_from('<I', table, 0)[0] - 0x1990000
    assert data[text:].startswith(b'#Scale[0.85]ABC#Scale[1.0]\0')


def test_a_lost_character_or_a_japanese_selector_is_reported(monkeypatch):
    good = keypad.labels()
    monkeypatch.setattr(keypad, 'labels', lambda: [('letters', 2, '英', '英'), *good[1:]])
    assert keypad.check() == ['letters: no English label']
    monkeypatch.setattr(keypad, 'labels', lambda: good)
    pages = keypad.pages()
    monkeypatch.setattr(keypad, 'pages', lambda: {**pages, keypad.LETTERS: pages[keypad.LETTERS][1:]})
    assert any('differ from the original' in p for p in keypad.check())


def test_replaced_sites_require_the_original_bytes():
    sites = english.NAME_ORDER + english.PLATES + english.FORMATION
    elf = bytearray(0x3A0000 - english.BASE)
    with pytest.raises(ValueError, match='site 0x'):
        english.replace_sites(elf, sites)
    for addr, old, _ in sites:
        elf[addr-english.BASE:addr-english.BASE+len(old)] = old
    english.replace_sites(elf, sites)
    assert all(elf[addr-english.BASE:].startswith(new) for addr, _, new in sites)


def test_defend_stands_in_the_middle_of_its_plate():
    row = next(r for r in json.loads((ROOT/'script/elf.json').read_text(encoding='utf8'))
               if r['id'] == english.PLATE_ROW)
    assert english.encode(row) == b'#Scale[0.8]#Style[3]#Pos[04,0]#Speed[0]#Color[7]Defend'


def test_story_verdicts_go_stale_with_the_script(tmp_path):
    old, new = tmp_path/'old', tmp_path/'new'
    for folder, files in ((old, {'a': 'x', 'b': 'x', 'c': 'x'}), (new, {'a': 'x', 'b': 'y', 'd': 'x'})):
        folder.mkdir()
        for name, text in files.items():
            (folder/f'{name}.txt').write_text(text)
    assert phase6_check.differences(old, new) == ['b.txt', 'c.txt', 'd.txt']


def test_findings_reads_level_reason_and_suggestion(tmp_path):
    report = tmp_path/'r.md'
    report.write_text('## Important\n- event_001_000001 - what - why it matters - "New text!"\n## Verdict\n'
                      '- event_001_000002 - not - a - finding\n', encoding='utf8')
    assert list(findings.findings(report)) == [('important', 'event_001_000001', 'what - why it matters', 'New text!')]


def test_a_write_that_a_later_step_undoes_is_reported():
    old, records = bytes(16), [[4, bytes(2), b'ab']]
    done = bytes(4) + b'ab' + bytes(10)
    assert disc_check.log_problems('file', old, done, records, len(old)) == []
    assert disc_check.log_problems('file', old, old, records, len(old))                  # the original bytes again
    assert disc_check.log_problems('file', old, done, records*2, len(old))               # written twice
    assert disc_check.log_problems('file', old, done[:-1] + b'x', records, len(old))     # a write nobody logged


def test_an_overwritten_hook_is_reported():
    """The verifier undoes byte 01 itself, so it has to see that the game still does."""
    names = ('advance copy movie key_label key_pick key_cancel name_put name_load name_get name_clear name_next '
             'name_draw name_cursor name_back plate').split()
    symbols = {name: english.CODE + 16*n for n, name in enumerate(names)}
    symbols['advances'] = english.CODE + 16*len(names)
    code = bytes(range(1, 16*len(names) + 1))
    built = bytearray(0x3A0000)
    pack_into('<I', built, english.PHDR+4, len(built))
    built += bytes(english.CODE - english.SEGMENT) + code
    for addr, words in ref_check.hooks(symbols):
        pack_into(f'<{len(words)}I', built, addr - english.BASE, *words)
    assert ref_check.hook_problems(built, code, symbols) == []
    built[english.COPY - english.BASE:english.COPY - english.BASE + 16] = bytes(16)
    assert ref_check.hook_problems(built, code, symbols)


def small_script():
    """A CLC2 member with one instruction and its inline string 'old', and the row for it."""
    start = 40 + 12                                             # after CODE_START_
    header = start + 16 + 12
    body = (pack('<4I', 0, 0xCD, 1, 48) + pack('<3I', header, 0xFF000000, 0xFF000000)
            + pack('<4I', 0, 1, 1, 4) + b'old\0')
    head = bytearray(start)
    pack_into('<II', head, 32, start + len(body) + 12, 0)       # export table, no entries
    head[40:] = b'CODE_START_\0'
    script = bytes(head) + body + b'EXPORT_DATA\0'
    data = bytearray(2048)
    data[:4] = b'CLC2'
    pack_into('<4I', data, 4, 1, 0, 32, len(script))
    data[32:32+len(script)] = script
    return data, dict(id='test', base=32, ptr=start + 16, max=3, offset=header + 16)


@pytest.mark.parametrize('raw', [b'new', b'a longer line'])      # in place, and appended
def test_a_script_pointer_has_to_land_on_a_sound_block_header(raw):
    data, row = small_script()
    out = insert.script(data, [(row, raw)])

    def follow():
        return ref_check.follow_member(data, out, [row], None, False, want=lambda _: raw)[0]

    assert follow() == []
    block = 32 + unpack_from('<I', out, 32 + row['ptr'])[0]
    out[block:block+16] = bytes(16)
    assert follow()


def test_the_single_name_prompt_reserves_ten_letters():
    assert vwf.measure(fields.candidates('single')[0]) == 150
    row = next(r for r in json.loads((ROOT/'script/elf.json').read_text(encoding='utf8')) if r['id'] == 'elf_390670')
    assert not adapter.width_problems(row, row['en'])
    # 464px on one line with ten letters: the build has to break before the name.
    long = "#Style[1]#Scale[1.0]This character's new name will be %s"
    assert adapter.wrap(row, long).endswith('#n%s')


def test_a_line_holding_only_the_variable_counts_as_a_row():
    row = next(r for r in json.loads((ROOT/'script/elf.json').read_text(encoding='utf8')) if r['id'] == 'elf_390670')
    taller = row['en'].replace('Is that okay?', 'Is that#nall right?')
    assert any('4 rows' in p for p in adapter.width_problems(row, taller))

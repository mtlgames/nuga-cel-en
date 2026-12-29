"""Text wrapping, long strings, the proportional font, textures and the movie lists. No disc and no emulator."""
import json
import sys
from pathlib import Path
from struct import pack, unpack_from

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import adapter  # noqa: E402
import art2  # noqa: E402
import english  # noqa: E402
import findings  # noqa: E402
import gfx  # noqa: E402
import movies  # noqa: E402
import vwf  # noqa: E402

ROW = next(r for r in json.loads((ROOT/'script/event_003.json').read_text(encoding='utf8'))
           if r['box'] == 'dialogue' and r['en'])
LUT = bytes(range(256))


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


def test_findings_reads_level_reason_and_suggestion(tmp_path):
    report = tmp_path/'r.md'
    report.write_text('## Important\n- event_001_000001 - what - why it matters - "New text!"\n## Verdict\n'
                      '- event_001_000002 - not - a - finding\n', encoding='utf8')
    assert list(findings.findings(report)) == [('important', 'event_001_000001', 'what - why it matters', 'New text!')]

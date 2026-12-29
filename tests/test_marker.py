"""Regression tests for the marker inserter, independent of PCSX2."""
import sys
from pathlib import Path
from struct import pack_into

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import insert  # noqa: E402
import marker  # noqa: E402
import windows  # noqa: E402
from stcm import u32  # noqa: E402


def test_bigger_inline_string_keeps_code_in_place():
    # One CLC2 member, 100 bytes of script, followed by sector padding.
    data = bytearray(2048)
    data[:4] = b'CLC2'
    pack_into('<4I', data, 4, 1, 0, 32, 100)
    pack_into('<I', data, 32+40, 60)
    data[108:112] = b'old\0'
    data[112:132] = b'X' * 20
    row = dict(id='test', base=32, ptr=40, max=3, offset=76)
    out = insert.script(data, [(row, b'longer')])
    assert u32(out, 72) == 100
    assert u32(out, 16) == 124
    assert out[108:132] == bytes(4) + b'X'*20
    assert u32(out, 136) == 2 and u32(out, 144) == 8
    assert out[148:] == b'longer\0\0'
    assert len(insert.script(data, [(row, b'abc')])) == 132


def test_fixed_record_nul_and_neighbours():
    row = dict(id='tiny', max=3, offset=1)
    assert insert.database(b'!old\0?', [(row, b'a')]) == b'!a\0\0\0?'
    with pytest.raises(ValueError, match='exceeds 3'):
        insert.database(b'!old\0?', [(row, b'abcd')])


def test_marker_controls_and_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(marker, 'OUT', tmp_path)
    edits = marker.banks()
    codes = [line.split('\t')[0] for line in (tmp_path/'index.tsv').read_text().splitlines()]
    assert len(codes) == len(set(codes)) == 8491
    assert len(edits['sd_18']) == 379
    for bank, entries in edits.items():
        for row, raw in entries:
            if row['status'] == 'data':
                assert bank == 'sd_18'
                continue
            msg = raw.decode('ascii')
            if row['box'] == 'dialogue':
                msg = msg.removeprefix('#Speed[0]')
            assert [marker.CONTROL.findall(s) for s in row['jp'].split('#n')] == [
                marker.CONTROL.findall(s) for s in msg.split('#n')]
            if 'field' in row:
                assert len(raw) <= row['max']
    windows.export(edits, tmp_path/'text.tsv')
    row, _ = edits['event_003'][0]
    edits['event_003'][0] = row, b'M'*25
    with pytest.raises(ValueError, match='overflows'):
        windows.export(edits, tmp_path/'bad.tsv')


def test_custom_cells_and_art2_boundaries():
    assert len(set(insert.CELLS.values())) == len(insert.CELLS) == 13
    assert set(insert.CELLS.values()) <= set(range(0x3e, 0x78))
    assert insert.CELLS[0xb1] == 0x3e
    data = bytearray(34816)
    data[:4] = b'ART2'
    pack_into('<III', data, 4, 4, 256, 256)
    data[0x8020:] = b'P'*(len(data)-0x8020)
    out = insert.half_font(data)
    assert out[:32] == data[:32] and out[0x8020:] == data[0x8020:]
    changed = {((i // 128) // 28) * 16 + (i % 128) // 8
               for i, b in enumerate(out[32:0x8020]) if b}
    assert changed == set(insert.CELLS.values())

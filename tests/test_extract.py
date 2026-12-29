"""Disc coverage plus small fixtures that work without the original game."""
import json
import sys
from pathlib import Path
from struct import pack, pack_into

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402
from stcm import blocks  # noqa: E402


@pytest.mark.skipif(not extract.ORIGINAL.exists(), reason="requires the Japanese disc")
def test_original_disc():
    extract.run(check=True)


def test_commands_punctuation_unknowns_and_padding():
    codec = extract.GameTable.load(extract.JP)
    make = extract.row_factory(codec, "en")
    raw = "　……#Color[12]#I[09]#n！ ".encode("cp932") + b"\t\xff"
    data = raw + bytes(3)
    row = make("test", data, 0, len(data), "message")
    assert row["jp"] == "　……#Color[12]#I[09]#n！ [09][FF]"
    assert codec.encode(row["jp"]) == raw
    with pytest.raises(ValueError, match="padding"):
        make("test", data + b"x", 0, len(data) + 1, "message")
    with pytest.raises(ValueError, match="padding"):
        make("test", raw, 0, len(raw), "message")


def test_unmasked_scan_detects_missing_or_truncated_text():
    data = b"\0" + "ミナト".encode("cp932") + b"\0"
    extract.check_runs(data, 0, len(data), [{"offset": 1, "max": 6}])
    for rows in ([], [{"offset": 1, "max": 2}]):
        with pytest.raises(ValueError, match="uncovered"):
            extract.check_runs(data, 0, len(data), rows)


def test_inline_pointer_and_export():
    data = bytearray(0xC0) + b"CODE_START_\0"
    start = len(data)
    header = start + 28
    data += pack("<7I", 0, 0xD3, 1, 48, header, 0, 0)
    data += pack("<4I", 0, 1, 1, 4) + b"Yes\0" + b"EXPORT_DATA\0"
    pack_into("<II", data, 32, len(data), 1)
    data += pack("<I32sI", 0, b"main", start)
    assert blocks(data, []) == [(0xD3, start + 16, header + 16, 4, "")]
    pack_into("<I", data, len(data) - 4, header)
    with pytest.raises(ValueError, match="targets"):
        blocks(data, [])
    pack_into("<I", data, start + 16, header + 1)
    with pytest.raises(ValueError, match="inline"):
        blocks(data, [])


def test_verifier_preserves_translation_and_rejects_source_drift(tmp_path):
    bank = tmp_path / "test.json"
    rows = [{"id": "test", "jp": "はい", "en": "", "ptr": 44, "status": "todo"}]
    translated = dict(rows[0], en="Yes", status="translated")
    bank.write_text(json.dumps([translated]), encoding="utf-8")
    extract.verify(bank, rows, "en")
    assert json.loads(bank.read_text(encoding="utf-8")) == [translated]
    for bad in ([], [dict(translated, jp="")], [dict(translated, ptr=48)]):
        bank.write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(ValueError):
            extract.verify(bank, rows, "en")


def test_portrait_slots_and_duplicate_members():
    def read(number):
        path = extract.SCRIPT / f"event_{number:03d}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    assert [r["speaker"] for r in read(1) if r["box"] == "dialogue"][:4] == [
        "クレット", "ナレーション", "クレット", "ナレーション"]
    assert [r["speaker"] for r in read(3)[:4]] == ["レイア", "セレナ", "セレナ", "ピヨ"]
    assert read(114)[0]["members"] == list(range(114, 120))

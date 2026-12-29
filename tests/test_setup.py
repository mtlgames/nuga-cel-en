"""Repo wiring that every phase relies on."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_phases_complete():
    phases = json.loads((ROOT / "docs/status.json").read_text(encoding="utf-8"))["phases"]
    assert [p["phase"] for p in phases] == list(range(10))


def test_rom_hash_listed():
    lines = [x for x in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    assert len(lines) == 1 and len(lines[0].split()[0]) == 40

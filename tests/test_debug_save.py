"""Unit tests for tools/debug/save.py (PS2 Memory Card ECC and save editing)."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import save as save_mod  # noqa: E402


def test_ecc_known_zero_page():
    zero = b"\x00" * 512
    ecc = save_mod.ps2_page_ecc(zero)
    assert len(ecc) == 16
    assert ecc[12:] == b"\x00\x00\x00\x00"
    # Recomputing ECC on identical data is deterministic and non-trivial
    assert ecc == save_mod.ps2_page_ecc(zero)


def test_save_roundtrip_on_base_card():
    base = ROOT / "work/saves/base.ps2"
    if not base.exists():
        pytest.skip("work/saves/base.ps2 not generated")
    mc = save_mod.PS2MemCard(base.read_bytes())
    dat = mc.read_save(1)
    assert len(dat) == save_mod.SAVE_SIZE
    struct.pack_into("<I", dat, 0x10, 123456)
    struct.pack_into("<I", dat, 0x50, 123456)
    mc.write_save(dat, 1)
    mc2 = save_mod.PS2MemCard(mc.to_bytes())
    dat2 = mc2.read_save(1)
    assert struct.unpack_from("<I", dat2, 0x10)[0] == 123456
    assert struct.unpack_from("<I", dat2, 0x50)[0] == 123456

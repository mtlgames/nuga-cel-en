"""The no-edit disc must survive both archive and filesystem reconstruction."""
import hashlib
import sys
from io import BytesIO
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
from uni import HEADER_SIZE, SECTOR, read_uni, write_uni  # noqa: E402


@pytest.mark.slow
@pytest.mark.skipif(not build.ORIGINAL.exists(), reason="requires the Japanese disc")
def test_identity(tmp_path):
    image = tmp_path / "identity.iso"
    build.build_identity(image)
    lines = (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
    expected, = [line.split()[0] for line in lines if line.strip() and not line.startswith("#")]
    with image.open("rb") as f:
        assert hashlib.file_digest(f, "sha1").hexdigest() == expected


def test_uni_sector_counts_and_padding():
    first = b"a" * (SECTOR + 1)
    last = b"b" * SECTOR
    out = BytesIO()
    assert write_uni(out, [(0, first), (513, last)]) == 2
    padded = first + bytes(SECTOR - 1)
    header = bytes.fromhex("00 00 02 00 01 02 01 00") + bytes(HEADER_SIZE - 8)
    assert out.getvalue() == header + padded + last
    out.seek(0)
    assert list(read_uni(out)) == [(0, padded), (513, last)]


@pytest.mark.parametrize("delta", [-1, 1])
def test_uni_rejects_wrong_payload_length(delta):
    header = bytes.fromhex("01 00 01 00") + bytes(HEADER_SIZE - 4)
    with pytest.raises(ValueError, match="truncated|unlisted"):
        list(read_uni(BytesIO(header + bytes(SECTOR + delta))))


@pytest.mark.parametrize("data", [b"ab", b"abd", b"abc\x00"])
def test_compare_rejects_short_changed_or_long_image(tmp_path, data):
    original = tmp_path / "original"
    rebuilt = tmp_path / "rebuilt"
    original.write_bytes(b"abc")
    rebuilt.write_bytes(data)
    with pytest.raises(ValueError, match="disc mismatch"):
        build.verify_identical(original, rebuilt)

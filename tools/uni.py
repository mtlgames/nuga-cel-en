"""Read and rebuild NUGA-CEL! UNION archives, one sector-padded member at a time."""
from collections.abc import Iterable, Iterator
from struct import Struct
from typing import BinaryIO

SECTOR = 2048
HEADER_SIZE = 20 * SECTOR
ENTRY = Struct("<HH")


def read_uni(source: BinaryIO) -> Iterator[tuple[int, bytes]]:
    """Yield (id, data) in disc order. The table stores no unpadded lengths."""
    header = source.read(HEADER_SIZE)
    if len(header) != HEADER_SIZE:
        raise ValueError("truncated UNI header")
    for offset in range(0, HEADER_SIZE, ENTRY.size):
        member, sectors = ENTRY.unpack_from(header, offset)
        if not sectors:
            if any(header[offset:]):
                raise ValueError("invalid UNI terminator or nonzero header padding")
            if source.read(1):
                raise ValueError("unlisted data after last UNI member")
            return
        data = source.read(sectors * SECTOR)
        if len(data) != sectors * SECTOR:
            raise ValueError(f"truncated UNI member {member}")
        yield member, data
    raise ValueError("missing UNI terminator")


def write_uni(dest: BinaryIO, entries: Iterable[tuple[int, bytes]]) -> int:
    """Write to a fresh seekable file. Recompute the sector counts and zero padding."""
    header = bytearray(HEADER_SIZE)
    dest.write(header)
    count = 0
    for member, data in entries:
        if (count + 1) * ENTRY.size >= HEADER_SIZE:
            raise ValueError("no room for UNI terminator")
        padding = -len(data) % SECTOR
        sectors = (len(data) + padding) // SECTOR
        if not 1 <= sectors <= 0xFFFF:
            raise ValueError(f"invalid sector count {sectors} for UNI member {member}")
        ENTRY.pack_into(header, count * ENTRY.size, member, sectors)
        dest.write(data)
        dest.write(bytes(padding))
        count += 1
    dest.seek(0)
    dest.write(header)
    dest.seek(0, 2)
    return count

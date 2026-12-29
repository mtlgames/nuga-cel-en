"""Locate and walk the original STCM2L scripts, including non-dialogue archives."""
from collections import Counter
from io import BytesIO
from struct import unpack_from

from uni import SECTOR, read_uni

# Exclusive end LBAs on the SHA-1-checked Japanese disc.
ARCHIVES = {
    "minku": (372997, 395266), "sd": (395266, 395428),
    "model": (395428, 409330), "event": (409330, 410617),
    "taka": (410617, 429049), "fuzzy": (429049, 430378), "effect": (430378, 435018),
}
BOX = {0x0C: "log", 0xB9: "debug_option", 0xBC: "debug_label", 0xC5: "texture",
       0xCD: "dialogue", 0xD1: "speaker", 0xD3: "choice", 0xF9: "narration"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def u32(data, pos):
    return unpack_from("<I", data, pos)[0]


def archive(disc, name):
    start, end = ARCHIVES[name]
    disc.seek(start * SECTOR)
    yield from read_uni(BytesIO(disc.read((end - start) * SECTOR)))


def subfiles(data):
    if data.startswith(b"CLC2"):
        for i in range(u32(data, 4)):
            yield unpack_from("<II", data, 12 + i * 12)
    elif data.startswith(b"CL3L"):
        section = u32(data, 0x10)
        table = u32(data, section + 0x28)
        for i in range(u32(data, section + 0x20)):
            offset, size = unpack_from("<II", data, table + i * 0x230 + 0x204)
            yield table + offset, size


def scripts(disc):
    """Group identical event members only. Never merge by shared words."""
    counts = Counter()
    for name in ARCHIVES:
        if name == "sd":
            continue
        groups = {}
        for member, data in archive(disc, name):
            found = 0
            for offset, size in subfiles(data):
                if not data.startswith(b"STCM2L", offset):
                    continue
                require(offset + size <= len(data), f"truncated {name} {member}")
                found += 1
                counts[name] += 1
                script = data[offset:offset + size]
                if name == "event":
                    require(offset == 32, "unexpected event layout")
                    groups.setdefault(script, []).append(member)
                else:
                    yield name, [member], offset, script
            require(found == data.count(b"STCM2L"), f"missed script in {name} {member}")
        if name == "event":
            require(len(groups) == 152, "event duplicate groups changed")
            for script, members in groups.items():
                yield name, members, 32, script
    require(counts == dict(minku=18, event=213, model=12, taka=2, fuzzy=2, effect=50),
            f"missing STCM2L files: {counts}")


def blocks(data, characters):
    """Walk in code order. Speaker hints follow the three independent portrait slots."""
    start = data.index(b"CODE_START_\0") + 12
    exports, count = unpack_from("<II", data, 32)
    end = exports - 12
    require(data[end:exports] == b"EXPORT_DATA\0" and exports + 40 * count == len(data),
            "invalid STCM2L export table")
    targets = set()
    for entry in range(exports, len(data), 40):
        kind, addr = u32(data, entry), u32(data, entry + 36)
        if kind == 0:
            targets.add(addr)
        else:
            require(kind == 1 and 0x50 <= addr < start, "invalid global export")
    instructions = set()
    params = Counter()
    rows = []
    speakers = {}
    p = start
    while p < end:
        instructions.add(p)
        call, op, n, size = unpack_from("<4I", data, p)
        q = p + 16 + 12 * n
        require(call in (0, 1) and q <= p + size <= end, f"bad instruction at {p:#x}")
        if call:
            targets.add(op)
        args = range(p + 16, q, 12)
        params.update(u32(data, a) for a in args)
        if not call and op in (0xCD, 0xCE, 0xD1):
            slot = u32(data, args[0]) - 0xFF000000
            if op == 0xCE:
                char = u32(data, args[1]) - 0xFF000000
                speakers[slot] = "" if char == 9999 else characters[char]
        while q < p + size:
            # Some VM arithmetic operations reserve an extra parameter of zeros.
            if op >= 0xFFFFFF00 and data[q:q + 12] == bytes(12):
                q += 12
                continue
            kind, words, flag, length = unpack_from("<4I", data, q)
            body = q + 16
            refs = [a for a in args if u32(data, a) == q]
            require(len(refs) == 1 and flag == 1 and 0 < length == words * 4
                    and body + length <= p + size, f"bad inline block at {q:#x}")
            if kind == 1:
                require(length == 4, "unexpected floating-point block")
            elif kind == 0 and length == 4 and data[body + 1:body + 4] == b"\xff" * 3:
                require(op in (6, 0x38, 0xB9, 0xE5, 0xE7, 0xED) or op >= 0xFFFFFF00,
                        f"unexpected signed argument to {op:#x}")
            else:
                require(kind == 0, f"unknown STCM2L type {kind}")
                if op == 0xD1:
                    speakers[slot] = data[body:body + length].rstrip(b"\0").decode("cp932")
                speaker = speakers.get(slot, "") if op == 0xCD else ""
                rows.append((op, refs[0], body, length, speaker))
            q = body + length
        require(q == p + size, f"inline overrun at {p:#x}")
        p += size
    require(p == end and targets <= instructions, f"invalid targets: {targets - instructions}")
    for op, ref, body, length, speaker in rows:
        header = body - 16
        require(params[header] == 1 and not any(addr in params for addr in range(header + 1, body + length)),
                f"shared or interior reference at {header:#x}")
    return rows

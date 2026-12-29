"""Dump missing script banks or verify them against the original SLPM-55193 ISO."""
import argparse
import json
import re
from collections import Counter
from struct import unpack_from

import check_rom
from build import ORIGINAL, ROOT
from elf_text import END, START, extract_elf, load_segment
from stcm import BOX, archive, blocks, require, scripts, u32
from tbl import Table

SCRIPT = ROOT / "script"
JP = ROOT / "tbl/jp.tbl"
# SDL fields are (offset, total bytes including the NUL, purpose).
NAME = (0, 32, "name")
SHORT = (0, 16, "name")
DESC = (32, 64, "description")
SKILL = (16, 128, "description")
FIELDS = {
    0: [NAME], 1: [NAME, DESC], 2: [NAME, (36, 32, "note")], 3: [SHORT, SKILL],
    4: [SHORT, (16, 64, "description"), (176, 64, "effect")],
    5: [NAME], 6: [(0, 64, "label")], 7: [NAME], 8: [NAME, DESC], 9: [NAME],
    10: [NAME], 11: [SHORT, SKILL, (236, 128, "target")],
    12: [(0, 8, "surname"), (8, 8, "given")], 13: [(0, 28, "title")],
    14: [(0, 256, "notice")], 15: [], 16: [], 17: [], 19: [SHORT], 20: [],
}
KANA = re.compile(rb"\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]")
KANA_RUN = re.compile(b"(?:" + KANA.pattern + b"){2,}")


def check_runs(data, start, end, rows, pattern=KANA_RUN):
    """Scan the entire range before testing membership in the extracted spans."""
    spans = iter(sorted((r["offset"], r["offset"] + r["max"] + 1) for r in rows))
    lo = hi = -1
    for hit in pattern.finditer(data, start, end):
        while hi <= hit.start():
            lo, hi = next(spans, (end, end))
        require(lo <= hit.start() and hit.end() <= hi, f"uncovered text at {hit.start():#x}")


class GameTable(Table):
    def encode(self, text):
        # tbl's [AB] is a byte escape, but #I[12] contains literal ASCII brackets.
        text = re.sub(r"(#[A-Za-z]+)\[(?=[0-9A-Fa-f]{2}\])", r"\1[5B]", text)
        return super().encode(text)


def japanese_table():
    """Canonical printable CP932. Leave control bytes and vendor aliases escaped."""
    for i in range(0x20, 0xFD00):
        if not (i < 0x7F or 0xA1 <= i <= 0xDF or 0x81 <= i >> 8 <= 0x9F
                or 0xE0 <= i >> 8 <= 0xEF or 0xFA <= i >> 8 <= 0xFC):
            continue
        key = i.to_bytes(1 if i < 256 else 2, "big")
        try:
            char = key.decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(char) == 1 and char.encode("cp932") == key:
            yield key.hex().upper() + "=" + (r"\s" if char == " " else char)


def row_factory(codec, lang):
    def make(bank, data, offset, size, box, *, protected=False, **metadata):
        key = f"{bank}_{offset:06X}"
        field = data[offset:offset + size]
        raw, nul, pad = field.partition(b"\0")
        require(len(field) == size and nul and not any(pad), f"{key}: invalid padding")
        jp, used = codec.decode(raw, length=len(raw))
        encoded = codec.encode(jp)
        require(used == len(raw) and encoded == raw and encoded.ljust(size, b"\0") == field,
                f"{key}: byte roundtrip failed")
        if bank in ("sd_04", "sd_11", "sd_18") and jp in ("00", "000", "0#n0", "0#n0#n0",
                                                          "#Scale[0.75]#Speed[0]"):
            protected = True
        return {"id": key, "offset": offset, "max": size - 1, **metadata,
                "box": box, "jp": jp, lang: "", "status": "data" if protected or not jp else "todo",
                "notes": ""}
    return make


def script_banks(disc, make, characters, names):
    totals = Counter()
    for source, members, base, data in scripts(disc):
        bank = f"{source}_{members[0]:03d}"
        rows = []
        for op, ref, pos, length, speaker in blocks(data, characters):
            totals[source, op if source != "effect" else 0] += len(members)
            if source == "effect":
                require(data[pos:pos + length].rstrip(b"\0") in (b"tail", b"tail_01", b"tail_02", b"tail_03"),
                        "unexpected effect resource")
                continue
            box = BOX[op]
            row = make(bank, data, pos, length, box, members=members, base=base, ptr=ref,
                       op=op, protected=box in ("log", "texture"))
            if box == "dialogue":
                row["speaker"] = speaker
            rows.append(row)
        # GLOBAL_DATA includes embedded MGP2, CO2R and ART2 assets. Look for
        # padded names there too, but restrict kana runs to code and exports.
        check_runs(data, 0, len(data), rows, names)
        check_runs(data, data.index(b"CODE_START_\0"), len(data), rows)
        if rows:
            yield bank, rows
    expected = {
        "event": {0xCD: 4691, 0xD1: 1041, 0xD3: 235, 0x0C: 166, 0xF9: 148},
        "minku": {0xB9: 29, 0xBC: 13, 0xC5: 12, 0x0C: 18, 0xD1: 4, 0xD3: 2, 0xF9: 5},
        "effect": {0: 50},
    }
    require(totals == {(s, op): n for s, counts in expected.items() for op, n in counts.items()},
            f"STCM2L text coverage changed: {totals}")


def tooltips(data, make):
    count, table, start = unpack_from("<III", data, 8)
    require(data.startswith(b"TLL000") and (count, table, start) == (379, 84, 1600),
            "bad TLL header")
    cursor = start
    rows = []
    for index in range(count):
        ptr = table + index * 4
        require(u32(data, ptr) == cursor, f"gap or overlap at tooltip {index}")
        end = data.index(0, cursor) + 1
        rows.append(make("sd_18", data, cursor, end - cursor, "tooltip", ptr=ptr, record=index))
        cursor = end
    require(cursor == 0x592D and not any(data[cursor:]), "unaccounted tooltip data")
    return rows


def database(disc, elf, make):
    descriptors = {}
    for i in range(20):
        slot, member, name, stride = unpack_from("<4I", elf, 0x29E250 + i * 24)
        require(slot == 2 and stride, "invalid SDL descriptor")
        descriptors[member] = (elf[name:elf.index(0, name)].decode("ascii"), stride)
    require(descriptors.keys() == FIELDS.keys(), "missing SDL descriptor")
    total = 0
    seen = set()
    for member, data in archive(disc, "sd"):
        bank = f"sd_{member:02d}"
        require(member not in seen, f"duplicate {bank}")
        seen.add(member)
        if member == 18:
            yield bank, tooltips(data, make)
            continue
        table, stride = descriptors[member]
        count = u32(data, 0x60)
        end = 256 + stride * count
        require(data.startswith(b"SDL ") and end <= len(data) and not any(data[end:]),
                f"{table}: bad record range")
        rows = []
        for index in range(count):
            pos = 256 + index * stride
            record = data[pos:pos + stride]
            cursor = 0
            for field, size, role in FIELDS[member]:
                require(cursor <= field and field + size <= stride, f"{table}: invalid field")
                require(not KANA.search(record[cursor:field]), f"{table} {index}: kana before field")
                rows.append(make(bank, data, pos + field, size, f"{table}_{role}", record=index,
                                 field=field))
                cursor = field + size
            require(not KANA.search(record[cursor:]), f"{table} {index}: kana after fields")
        if rows:
            yield bank, rows
            total += len(rows)
    require(seen == set(range(21)) and total == 1912, f"SDL coverage: {seen}, {total} fields")


def extract(codec, lang="en"):
    make = row_factory(codec, lang)
    with ORIGINAL.open("rb") as disc:
        elf = load_segment(disc)
        sd = dict(database(disc, elf, make))
        yield from sd.items()
        characters = [r["jp"] for r in sd["sd_00"]]
        keys = {s.encode("cp932") for s in characters if len(s) >= 2}
        names = re.compile(b"|".join(re.escape(key) + b"\0" for key in sorted(keys)))
        yield from script_banks(disc, make, characters, names)
        system = dict(extract_elf(elf, make))
        check_runs(elf, START, END, system["elf"])
        check_runs(elf, 0x37C000, END, system["elf"] + system["keyboard"], names)
        yield from system.items()


def verify(path, expected, lang):
    actual = json.loads(path.read_text(encoding="utf-8-sig"))
    require(len(actual) == len(expected), f"{path.name}: row count changed")
    for row, source in zip(actual, expected):
        for key, value in source.items():
            if key not in (lang, "status", "notes"):
                require(row.get(key) == value, f"{source['id']}: changed {key}")
        require(isinstance(row.get(lang), str) and "status" in row, f"{source['id']}: missing fields")
        if source["status"] == "data":
            require(row["status"] == "data" and not row[lang], f"{source['id']}: protected data")


def run(check, lang="en"):
    check_rom.check()
    table = "\n".join(japanese_table()) + "\n"
    if not check and not JP.exists():
        JP.parent.mkdir(exist_ok=True)
        JP.write_text(table, encoding="utf-8", newline="\n")
    require(JP.read_text(encoding="utf-8") == table, "jp.tbl differs from canonical CP932")
    banks = {}
    for bank, rows in extract(GameTable.load(JP), lang):
        require(bank not in banks, f"duplicate bank {bank}")
        banks[bank] = rows
    ids = [r["id"] for rows in banks.values() for r in rows]
    require(len(set(ids)) == len(ids) == 8989, "missing or duplicate row IDs")
    if not check:
        SCRIPT.mkdir(exist_ok=True)
        for bank, rows in banks.items():
            path = SCRIPT / f"{bank}.json"
            if not path.exists():
                with path.open("x", encoding="utf-8", newline="\n") as out:
                    json.dump(rows, out, indent=1, ensure_ascii=False)
                    out.write("\n")
    require(set(banks) == {p.stem for p in SCRIPT.glob("*.json")}, "missing or extra script banks")
    for bank, rows in banks.items():
        verify(SCRIPT / f"{bank}.json", rows, lang)
    print(f"{len(banks)} banks, {sum(map(len, banks.values()))} rows: coverage and byte roundtrip OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify only, never write")
    parser.add_argument("--lang", default="en", help="translation field (default en)")
    args = parser.parse_args()
    if not re.fullmatch("[a-z]{2}", args.lang) or args.lang in ("jp", "id", "op"):
        parser.error("expected a two-letter target language")
    run(args.check, args.lang)

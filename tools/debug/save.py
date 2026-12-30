"""NUGA-CEL! (SLPM-55193) PS2 Memory Card (.ps2) save editor.

Reads and edits BISLPM-55193FILE01/dat01.dat (0x13C5C = 80,988 bytes, raw g_SaveData with
no in-file checksum) inside an 8 MB PCSX2 memory card image, recomputing the 16-byte PS2
Memory Card page ECC for every modified 512-byte page.

Always starts from a real game-written base card (e.g. work/saves/base.ps2), never zeros.

Examples:
    python -X utf8 tools/debug/save.py work/saves/base.ps2 --dump
    python -X utf8 tools/debug/save.py work/saves/base.ps2 -o work/saves/rich.ps2 --money 999999 --date 3000-08-15 --max-stats --all-items --unlock-gallery
    python -X utf8 tools/debug/save.py work/saves/base.ps2 -o work/saves/stress_long.ps2 --surname WWWWWWWW --given WWWWWWWW --money 999999 --date 3000-12-31 --all-items
"""
import argparse
import json
import struct
import sys
from pathlib import Path

RAW_PAGE = 528  # 512 data + 16 ECC spare
SAVE_SIZE = 0x13C5C  # 80,988 bytes

# Standard Sony PS2 Memory Card Hamming ECC lookup table (per 128-byte quarter-page).
_XORTABLE = (
    0x00, 0x87, 0x96, 0x11, 0xA5, 0x22, 0x33, 0xB4, 0xB4, 0x33, 0x22, 0xA5, 0x11, 0x96, 0x87, 0x00,
    0xC3, 0x44, 0x55, 0xD2, 0x66, 0xE1, 0xF0, 0x77, 0x77, 0xF0, 0xE1, 0x66, 0xD2, 0x55, 0x44, 0xC3,
    0xD2, 0x55, 0x44, 0xC3, 0x77, 0xF0, 0xE1, 0x66, 0x66, 0xE1, 0xF0, 0x77, 0xC3, 0x44, 0x55, 0xD2,
    0x11, 0x96, 0x87, 0x00, 0xB4, 0x33, 0x22, 0xA5, 0xA5, 0x22, 0x33, 0xB4, 0x00, 0x87, 0x96, 0x11,
    0xE1, 0x66, 0x77, 0xF0, 0x44, 0xC3, 0xD2, 0x55, 0x55, 0xD2, 0xC3, 0x44, 0xF0, 0x77, 0x66, 0xE1,
    0x22, 0xA5, 0xB4, 0x33, 0x87, 0x00, 0x11, 0x96, 0x96, 0x11, 0x00, 0x87, 0x33, 0xB4, 0xA5, 0x22,
    0x33, 0xB4, 0xA5, 0x22, 0x96, 0x11, 0x00, 0x87, 0x87, 0x00, 0x11, 0x96, 0x22, 0xA5, 0xB4, 0x33,
    0xF0, 0x77, 0x66, 0xE1, 0x55, 0xD2, 0xC3, 0x44, 0x44, 0xC3, 0xD2, 0x55, 0xE1, 0x66, 0x77, 0xF0,
    0xF0, 0x77, 0x66, 0xE1, 0x55, 0xD2, 0xC3, 0x44, 0x44, 0xC3, 0xD2, 0x55, 0xE1, 0x66, 0x77, 0xF0,
    0x33, 0xB4, 0xA5, 0x22, 0x96, 0x11, 0x00, 0x87, 0x87, 0x00, 0x11, 0x96, 0x22, 0xA5, 0xB4, 0x33,
    0x22, 0xA5, 0xB4, 0x33, 0x87, 0x00, 0x11, 0x96, 0x96, 0x11, 0x00, 0x87, 0x33, 0xB4, 0xA5, 0x22,
    0xE1, 0x66, 0x77, 0xF0, 0x44, 0xC3, 0xD2, 0x55, 0x55, 0xD2, 0xC3, 0x44, 0xF0, 0x77, 0x66, 0xE1,
    0x11, 0x96, 0x87, 0x00, 0xB4, 0x33, 0x22, 0xA5, 0xA5, 0x22, 0x33, 0xB4, 0x00, 0x87, 0x96, 0x11,
    0xD2, 0x55, 0x44, 0xC3, 0x77, 0xF0, 0xE1, 0x66, 0x66, 0xE1, 0xF0, 0x77, 0xC3, 0x44, 0x55, 0xD2,
    0xC3, 0x44, 0x55, 0xD2, 0x66, 0xE1, 0xF0, 0x77, 0x77, 0xF0, 0xE1, 0x66, 0xD2, 0x55, 0x44, 0xC3,
    0x00, 0x87, 0x96, 0x11, 0xA5, 0x22, 0x33, 0xB4, 0xB4, 0x33, 0x22, 0xA5, 0x11, 0x96, 0x87, 0x00,
)


def ps2_ecc_128(buf: bytes) -> bytes:
    c0 = c1 = c2 = 0
    for i, b in enumerate(buf):
        v = _XORTABLE[b]
        c0 ^= v
        if v & 0x80:
            c1 ^= (~i) & 0x7F
            c2 ^= i & 0x7F
    return bytes((~c0 & 0x77, ~c1 & 0x7F, ~c2 & 0x7F))


def ps2_page_ecc(page: bytes) -> bytes:
    assert len(page) == 512
    return b"".join(ps2_ecc_128(page[i : i + 128]) for i in range(0, 512, 128)) + b"\x00\x00\x00\x00"


class PS2MemCard:
    """Minimal PS2 8 MB Memory Card (.ps2) reader/in-place file editor with ECC recalculation."""

    def __init__(self, data: bytes):
        if len(data) != 16384 * RAW_PAGE:
            raise ValueError(f"Expected 8 MB PS2 card ({16384 * RAW_PAGE} bytes), got {len(data)}")
        self.mc = bytearray(data)
        sb = self.read_page(0)
        if not sb.startswith(b"Sony PS2 Memory Card Format "):
            raise ValueError("Not a formatted PS2 memory card image")
        (
            self.page_len,
            self.ppc,
            self.ppb,
            _,
            self.clusters,
            self.alloc_off,
            self.alloc_end,
            self.root_cluster,
        ) = struct.unpack_from("<HHHHIIII", sb, 0x28)
        self.ifc_list = struct.unpack_from("<32I", sb, 0x50)
        self.cluster_size = self.page_len * self.ppc

    def read_page(self, p: int) -> bytes:
        off = p * RAW_PAGE
        return bytes(self.mc[off : off + 512])

    def write_page(self, p: int, data: bytes) -> None:
        assert len(data) == 512
        off = p * RAW_PAGE
        self.mc[off : off + 512] = data
        self.mc[off + 512 : off + RAW_PAGE] = ps2_page_ecc(data)

    def read_cluster(self, abs_cluster: int) -> bytes:
        base = abs_cluster * self.ppc
        return b"".join(self.read_page(base + i) for i in range(self.ppc))

    def write_cluster(self, abs_cluster: int, data: bytes) -> None:
        assert len(data) == self.cluster_size
        base = abs_cluster * self.ppc
        for i in range(self.ppc):
            self.write_page(base + i, data[i * 512 : (i + 1) * 512])

    def read_fat(self, rel_cluster: int) -> int:
        ifc_cl = self.ifc_list[rel_cluster // 65536]
        fat_cl = struct.unpack_from("<I", self.read_cluster(ifc_cl), ((rel_cluster // 256) % 256) * 4)[0]
        return struct.unpack_from("<I", self.read_cluster(fat_cl), (rel_cluster % 256) * 4)[0]

    def chain(self, start_rel: int) -> list[int]:
        out, c = [], start_rel
        while True:
            out.append(c)
            nxt = self.read_fat(c)
            if nxt == 0xFFFFFFFF:
                break
            c = nxt & 0x7FFFFFFF
        return out

    def read_file_by_cluster(self, start_rel: int, length: int) -> bytes:
        raw = b"".join(self.read_cluster(self.alloc_off + c) for c in self.chain(start_rel))
        return raw[:length]

    def list_dir(self, start_rel: int, count: int | None = None) -> list[tuple[str, int, int, int]]:
        if count is None:
            first = self.read_cluster(self.alloc_off + start_rel)[:512]
            count = struct.unpack_from("<I", first, 4)[0]
        raw = self.read_file_by_cluster(start_rel, count * 512)
        out = []
        for i in range(count):
            e = raw[i * 512 : (i + 1) * 512]
            mode, _, length = struct.unpack_from("<HHI", e, 0)
            clust = struct.unpack_from("<I", e, 0x10)[0]
            name = e[0x40:0x60].split(b"\0", 1)[0].decode("ascii", errors="replace")
            if mode & 0x8000:
                out.append((name, mode, length, clust))
        return out

    def find_save_entry(self, slot: int = 1) -> tuple[str, int, int]:
        dir_name = f"BISLPM-55193FILE{slot:02d}"
        for name, _mode, count, clust in self.list_dir(self.root_cluster):
            if name == dir_name:
                for fn, _fm, flen, fclust in self.list_dir(clust, count):
                    if fn == "dat01.dat":
                        return dir_name, fclust, flen
        raise FileNotFoundError(f"{dir_name}/dat01.dat not found on memory card")

    def read_save(self, slot: int = 1) -> bytearray:
        _, fclust, flen = self.find_save_entry(slot)
        if flen != SAVE_SIZE:
            raise ValueError(f"Unexpected dat01.dat length {flen} (expected {SAVE_SIZE})")
        return bytearray(self.read_file_by_cluster(fclust, flen))

    def write_save(self, save: bytes, slot: int = 1) -> None:
        if len(save) != SAVE_SIZE:
            raise ValueError(f"Save payload must be {SAVE_SIZE} bytes, got {len(save)}")
        _, fclust, _ = self.find_save_entry(slot)
        cl = self.chain(fclust)
        # Preserve trailing bytes past SAVE_SIZE in the last cluster
        tail_raw = bytearray(b"".join(self.read_cluster(self.alloc_off + c) for c in cl))
        tail_raw[:SAVE_SIZE] = save
        for idx, c in enumerate(cl):
            chunk = bytes(tail_raw[idx * self.cluster_size : (idx + 1) * self.cluster_size])
            self.write_cluster(self.alloc_off + c, chunk)

    def to_bytes(self) -> bytes:
        return bytes(self.mc)


def encode_fixed(text: str, cap: int) -> bytes:
    raw = text.encode("cp932")
    if len(raw) >= cap:
        raise ValueError(f"String {text!r} ({len(raw)} bytes) exceeds capacity {cap - 1}")
    return raw + b"\0" * (cap - len(raw))


def set_flag_bit(save: bytearray, flag_id: int, val: int = 1) -> None:
    word_off = 0x11F10 + (flag_id // 32) * 4
    bit = 1 << (flag_id % 32)
    cur = struct.unpack_from("<I", save, word_off)[0]
    cur = (cur | bit) if val else (cur & ~bit)
    struct.pack_into("<I", save, word_off, cur)


def dump_summary(save: bytes) -> str:
    h_money, h_y, h_m, h_d, h_ch, h_co, h_ar = struct.unpack_from("<7I", save, 0x10)
    surname = save[0x40:0x48].split(b"\0", 1)[0].decode("cp932", errors="replace")
    given = save[0x48:0x50].split(b"\0", 1)[0].decode("cp932", errors="replace")
    money, y, m, d, elapsed = struct.unpack_from("<5I", save, 0x50)
    rcnt = struct.unpack_from("<I", save, 0xC24C)[0]
    rids = struct.unpack_from(f"<{min(rcnt, 30)}i", save, 0xC250)
    icnt = struct.unpack_from("<I", save, 0xE050)[0]
    ccnt = struct.unpack_from("<I", save, 0x10A18)[0]
    v_slot, v_id = struct.unpack_from("<2i", save, 0x10F14)
    lines = [
        f"Header:   {h_y}/{h_m}/{h_d} money={h_money}G chars={h_ch} costumes={h_co} areas={h_ar}",
        f"Hero:     surname={surname!r} given={given!r}",
        f"Live:     {y}/{m}/{d} (elapsed={elapsed}) money={money}G script=({v_slot}, {v_id})",
        f"Party:    {rcnt} chars {list(rids)}, items={icnt}, costumes={ccnt}",
    ]
    for cid in rids[:10]:
        off = 0x64 + cid * 0x124
        nm = save[off + 4 : off + 36].split(b"\0", 1)[0].decode("cp932", errors="replace")
        lv, exp, hp, mhp = struct.unpack_from("<4I", save, off + 0xBC)
        atk, df, mag, mdf, spd = struct.unpack_from("<5I", save, off + 0xD4)
        fat, mfat = struct.unpack_from("<2I", save, off + 0x118)
        lines.append(
            f"  char[{cid:2d}] {nm:12s} Lv{lv:2d} HP {hp}/{mhp} ATK={atk} DEF={df} MAG={mag} MDEF={mdf} SPD={spd} FAT={fat}/{mfat}"
        )
    return "\n".join(lines)


def edit_save(save: bytearray, args: argparse.Namespace) -> None:
    if args.english:
        in_english(save)
    if args.stress:
        stress(save, *(int(n) for n in args.stress.split(",")))
    if args.money is not None:
        struct.pack_into("<I", save, 0x10, args.money)
        struct.pack_into("<I", save, 0x50, args.money)
    if args.date is not None:
        y, m, d = (int(x) for x in args.date.split("-"))
        struct.pack_into("<3I", save, 0x14, y, m, d)
        struct.pack_into("<3I", save, 0x54, y, m, d)
    if args.elapsed is not None:
        struct.pack_into("<I", save, 0x60, args.elapsed)
    if args.surname is not None:
        save[0x40:0x48] = encode_fixed(args.surname, 8)
    if args.given is not None:
        save[0x48:0x50] = encode_fixed(args.given, 8)
    for spec in args.char_name or []:
        idx_s, name = spec.split("=", 1)
        off = 0x64 + int(idx_s) * 0x124 + 4
        save[off : off + 32] = encode_fixed(name, 32)
    if args.max_stats:
        rcnt = struct.unpack_from("<I", save, 0xC24C)[0]
        rids = struct.unpack_from(f"<{min(rcnt, 30)}i", save, 0xC250)
        for cid in rids:
            off = 0x64 + cid * 0x124
            struct.pack_into("<I", save, off + 0xBC, 99)  # Lv 99
            struct.pack_into("<2I", save, off + 0xC4, 999, 999)  # HP 999/999
            struct.pack_into("<5I", save, off + 0xD4, 999, 999, 999, 999, 999)
            struct.pack_into("<I", save, off + 0x118, 0)  # fatigue 0
    if args.all_items:
        # OriginItem has 104 records (ids 1..103 valid). Fill inventory slots 0..102.
        items = list(range(1, 104))
        for i, iid in enumerate(items):
            struct.pack_into("<i", save, 0xD0B4 + i * 4, iid)
        for i in range(len(items), 999):
            struct.pack_into("<i", save, 0xD0B4 + i * 4, -1)
        struct.pack_into("<I", save, 0xE050, len(items))
    if args.unlock_gallery:
        for fid in range(0x4330, 0x4480):
            set_flag_bit(save, fid, 1)
    if args.script is not None:
        slot_s, id_s = args.script.split(":")
        struct.pack_into("<2i", save, 0x10F14, int(slot_s), int(id_s))


CHAR, CHAR_SIZE = 0x64, 0x124
COSTUME, COSTUME_SIZE = 0xE054, 0x68
WORN = 0x58  # a girl's record holds a copy of the costume she wears, name first


def english(table: str, field: str) -> list[tuple[str, str]]:
    """(Japanese, English) of one name column of script/<table>.json, in table order."""
    path = Path(__file__).resolve().parents[2] / "script" / f"{table}.json"
    return [(r["jp"], r["en"]) for r in json.loads(path.read_text(encoding="utf8")) if r["box"] == field and r["en"]]


def in_english(save: bytearray) -> None:
    """The base card was written by the Japanese disc, which copies names into the save: give them in English."""
    names = dict(english("sd_00", "OriginChara_name"))
    wear = dict(english("sd_01", "OriginCostume_name"))

    def swap(off: int, words: dict[str, str]) -> None:
        jp = bytes(save[off : off + 32]).split(b"\0", 1)[0].decode("cp932")
        save[off : off + 32] = encode_fixed(words.get(jp, jp), 32)

    for i in range(30):
        cid = struct.unpack_from("<i", save, 0xC250 + 4 * i)[0]
        if cid >= 0:
            swap(CHAR + cid * CHAR_SIZE + 4, names)
            swap(CHAR + cid * CHAR_SIZE + WORN, wear)
    for i in range(99):
        idx = struct.unpack_from("<i", save, 0x1088C + 4 * i)[0]
        if idx >= 0:
            swap(COSTUME + idx * COSTUME_SIZE, wear)


def stress(save: bytearray, girls: int, costumes: int) -> None:
    """Fill the roster and the wardrobe with the longest names the game can put there, and the bag with every item."""
    recruits = sorted({en for _, en in english("sd_09", "OriginRandName_name")}, key=len)[::-1]
    wear = sorted({en for _, en in english("sd_01", "OriginCostume_name")}, key=len)[::-1]
    for cid in range(5, girls):
        off = CHAR + cid * CHAR_SIZE
        save[off : off + CHAR_SIZE] = save[CHAR + CHAR_SIZE * (cid % 5) : CHAR + CHAR_SIZE * (cid % 5 + 1)]
        save[off + 4 : off + 36] = encode_fixed(recruits[cid - 5], 32)
        struct.pack_into("<I", save, off + 0x2C, cid)
        struct.pack_into("<i", save, 0xC250 + 4 * cid, cid)
    struct.pack_into("<I", save, 0xC24C, girls)
    for idx in range(5, costumes):
        off = COSTUME + idx * COSTUME_SIZE
        save[off : off + COSTUME_SIZE] = save[COSTUME + COSTUME_SIZE * (idx % 5) : COSTUME + COSTUME_SIZE * (idx % 5 + 1)]
        save[off : off + 32] = encode_fixed(wear[(idx - 5) % len(wear)], 32)
        struct.pack_into("<i", save, 0x1088C + 4 * idx, idx)
    struct.pack_into("<I", save, 0x10A18, costumes)
    for cid in range(girls):
        save[CHAR + cid * CHAR_SIZE + WORN : CHAR + cid * CHAR_SIZE + WORN + 32] = encode_fixed(wear[cid], 32)
    bag = [i for i in range(1, 104) for _ in range(9)]
    struct.pack_into(f"<{len(bag)}i", save, 0xD0B4, *bag)
    struct.pack_into("<I", save, 0xE050, len(bag))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("card", help="input PS2 memory card (.ps2), e.g. work/saves/base.ps2")
    ap.add_argument("-o", "--out", help="output PS2 memory card (.ps2)")
    ap.add_argument("--slot", type=int, default=1, help="save slot number (1..15, default 1)")
    ap.add_argument("--dump", action="store_true", help="print save summary")
    ap.add_argument("--money", type=int)
    ap.add_argument("--date", help="YYYY-MM-DD (e.g. 3000-08-15)")
    ap.add_argument("--elapsed", type=int)
    ap.add_argument("--surname", help="protagonist surname (<=7 bytes)")
    ap.add_argument("--given", help="protagonist given name (<=7 bytes)")
    ap.add_argument("--char-name", action="append", help="IDX=NAME (<=31 bytes, repeatable)")
    ap.add_argument("--max-stats", action="store_true", help="set recruited chars to Lv 99, 999 stats, 0 fatigue")
    ap.add_argument("--all-items", action="store_true", help="populate all 103 OriginItem entries")
    ap.add_argument("--unlock-gallery", action="store_true", help="unlock all gallery costumes/CGs/endings")
    ap.add_argument("--script", help="saved script SLOT:ID (e.g. 1:503)")
    ap.add_argument("--english", action="store_true", help="names of the girls and costumes as the English disc writes them")
    ap.add_argument("--stress", metavar="GIRLS,COSTUMES", help="e.g. 30,99: that many, with the longest names; every item x9")
    args = ap.parse_args(argv)

    mc = PS2MemCard(Path(args.card).read_bytes())
    save = mc.read_save(args.slot)
    if args.dump and not args.out:
        print(dump_summary(save))
        return 0
    edit_save(save, args)
    if args.out:
        mc.write_save(save, args.slot)
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(mc.to_bytes())
        print(f"Wrote {out_p}")
    if args.dump:
        print(dump_summary(save))
    return 0


if __name__ == "__main__":
    sys.exit(main())

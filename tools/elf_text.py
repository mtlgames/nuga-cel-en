"""Text and references in the SLPM-55193 load segment, indexed by EE address."""
import re
from collections import defaultdict
from struct import unpack_from

from stcm import require, u32
from uni import SECTOR

START = 0x3824C0
END = 0x393500
NONE = 0x29C790


def load_segment(disc):
    disc.seek(323 * SECTOR + 0x80)
    data = bytes(0x100000) + disc.read(END - 0x100000)
    require(len(data) == END, "truncated ELF")
    return data


def references(data):
    """Collect data pointers and verified LUI + low-half instruction pairs."""
    refs = defaultdict(list)
    # Exclude glyph bitmaps and literal pools (false pointers in SJIS pairs).
    for first, last in ((0x274900, 0x29FCA0), (0x37C000, START), (0x393400, END)):
        for p in range(first, last, 4):
            target = u32(data, p)
            if START <= target < END:
                refs[target].append([p])
    for p in range(0x100000, 0x274900, 4):
        hi = u32(data, p)
        if hi >> 21 != 0x1E0 or (hi & 0xFFFF) not in (0x2A, 0x38, 0x39):
            continue
        reg = hi >> 16 & 31
        q = p + 4
        # The compiler also spills and reloads the same register with SQ / LQ.
        store = u32(data, q)
        if store >> 16 == (0x7FA0 | reg) and u32(data, q + 4) == store - 0x04000000:
            q += 8
        lo = u32(data, q)
        if lo >> 26 in (9, 13, 25) and lo >> 21 & 31 == reg:
            low = lo & 0xFFFF if lo >> 26 == 13 else unpack_from("<h", data, q)[0]
            target = ((hi & 0xFFFF) << 16) + low
            if START <= target < END or target == NONE:
                refs[target].append([p, q])
    return refs


def literals(data):
    """Scan NUL runs independently of the pointer search, without alignment steps."""
    yield NONE, data[NONE:data.index(0, NONE)]
    for hit in re.finditer(rb"[^\0]+", data[START:END]):
        raw = hit[0]
        if raw.isascii():
            continue
        p = START + hit.start()
        # High halves of the CRI float constants 0x48e00000 / 0xc8e00000.
        if 0x384E70 <= p < 0x385680 and p % 4 == 2 and raw in (b"\xe0H", b"\xe0\xc8"):
            continue
        # A three-byte run ending in the high byte of an EE pointer is a
        # jump/data table word. Some of these decode to e.g. 牲8 or 図".
        if len(raw) == 3 and p % 4 == 0 and 0x100000 <= u32(data, p) < END:
            continue
        text = raw.decode("cp932", errors="replace")
        if re.search(r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f-\x80\ue000-\uf8ff�]", text):
            continue
        if len(raw) >= 4 or (len(raw) == 2 and len(text) == 1):
            yield p, raw


def classify(p, raw):
    if (p == NONE or p < 0x382DE0 or 0x38C000 <= p < 0x38D570
            or 0x38DBF0 <= p <= 0x38DD90 or p in (0x3904A0, 0x3904D0)
            or 0x391910 <= p <= 0x391AC0 or p in (0x392F10, 0x392F50)
            or raw.endswith(b"\n")):
        return "diagnostic"
    if p in (0x382E20, 0x382EB0, 0x382EC8):
        return "save_title"
    if p == 0x38E130:
        return "texture"  # inside the ward -fx resource table
    if p < 0x384000:
        return "memory_card"
    if 0x3903C0 <= p <= 0x390440:
        return "ending_key"
    if 0x390788 <= p <= 0x3907B8:
        return "name_menu"
    if p >= 0x391800:
        return "battle"
    return "ui"


def extract_elf(data, make):
    refs = references(data)
    result = []
    for p, raw in literals(data):
        require(p in refs, f"unreferenced ELF literal {p:#x}")
        require(not any(q in refs for q in range(p + 1, p + len(raw))),
                f"interior reference in ELF string {p:#x}")
        box = classify(p, raw)
        result.append(make("elf", data, p, len(raw) + 1, box, ptr=refs[p],
                           protected=box in ("diagnostic", "texture", "ending_key")))
    require(len(result) == 359, f"unexpected ELF literal count {len(result)}")
    yield "elf", result

    # 50 fixed records with mode, 16-byte character field, count and range.
    # Input glyphs and selector labels are coupled to the keyboard logic.
    keyboard = []
    for p in range(0x37D314, 0x37D950, 32):
        keyboard.append(make("keyboard", data, p, 16, "variants", protected=True))
    for p, size in ((0x37D950, 112), (0x37D9C0, 128), (0x37DA40, 96)):
        keyboard.append(make("keyboard", data, p, size, "grid", protected=True))
    yield "keyboard", keyboard

"""NUGA-CEL! in-game String Viewer runner.

Shows any string IDs (from 05_EVENT.UNI, 02_SD.UNI, a TSV file, or literal CLI strings) inside
the game's own OP 0x00CD dialogue box, producing one PNG per string, optional contact sheets,
and "TEXT <id> f<frame> <hex>" log lines for textcover.py.

Examples:
    python -X utf8 tools/debug/viewer.py --rom "rom/Nuga-Cel!.iso" --out work/qa/viewer --event 3 --limit 6 --sheet
    python -X utf8 tools/debug/viewer.py --rom "rom/Nuga-Cel!.iso" --out work/qa/viewer --text "t1=Hello!#nLine 2" --sheet
    python -X utf8 tools/debug/viewer.py --rom "rom/Nuga-Cel!.iso" --out work/qa/viewer --tsv strings.tsv --state-in work/states/ev_dialogue.p2s --sheet
"""
import argparse
import os
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

EV_LBA = 409330
EV_SIZE = 2635776


def extract_event_strings(iso_path: Path, event_id: int) -> list[tuple[str, bytes]]:
    with open(iso_path, "rb") as f:
        f.seek(EV_LBA * 2048)
        data = f.read(EV_SIZE)
    pos, sec = 0, 20
    blob = None
    while pos < 0xA000:
        uid, sc = struct.unpack_from("<HH", data, pos)
        pos += 4
        if uid == 0 and sc == 0:
            break
        if uid == event_id:
            blob = data[sec * 2048 : (sec + sc) * 2048]
            break
        sec += sc
    if blob is None:
        raise ValueError(f"05_EVENT.UNI id={event_id} not found")
    if blob[:4] == b"CLC2":
        cnt = struct.unpack_from("<I", blob, 4)[0]
        st = None
        for i in range(cnt):
            _sid, soff, ssz = struct.unpack_from("<III", blob, 8 + i * 12)
            sub = blob[soff : soff + ssz]
            if sub[:6] == b"STCM2L":
                st = sub
                break
        blob = st
    assert blob is not None and blob[:6] == b"STCM2L"
    cs = blob.index(b"CODE_START_\0") + 12
    ce = blob.index(b"EXPORT_DATA\0")
    out = []
    p = cs
    n = 0
    while p < ce:
        is_call, op, pcnt, isz = struct.unpack_from("<IIII", blob, p)
        if not is_call and op == 0xCD:
            dpos = p + 16 + pcnt * 12
            end = p + isz
            while dpos + 16 <= end:
                dt, dwlen, flg, blen = struct.unpack_from("<IIII", blob, dpos)
                if dt == 0 and flg == 1 and dpos + 16 + dwlen * 4 <= end:
                    raw = blob[dpos + 16 : dpos + 16 + blen].split(b"\0", 1)[0]
                    if raw:
                        out.append((f"ev{event_id:03d}_{n:04d}", raw))
                        n += 1
                    dpos += 16 + dwlen * 4
                else:
                    break
        p += isz
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="rom/Nuga-Cel!.iso")
    ap.add_argument("--out", required=True)
    ap.add_argument("--event", type=int, help="show OP 0xCD strings from 05_EVENT.UNI entry ID")
    ap.add_argument("--offset", type=int, default=0, help="start index into --event or --tsv")
    ap.add_argument("--limit", type=int, default=0, help="max strings to show (0 = all)")
    ap.add_argument("--tsv", help="input TSV with id<TAB>text (UTF-8, encoded as cp932)")
    ap.add_argument("--text", action="append", help="literal id=text string (repeatable)")
    ap.add_argument("--state-in", help="optional .p2s savestate (e.g. work/states/ev_dialogue.p2s)")
    ap.add_argument("--settle", type=int, default=22, help="frames to wait per string (default 22)")
    ap.add_argument("--sheet", action="store_true", help="build contact sheet of viewer shots")
    ap.add_argument("--crop", default="190,260,445,175", help="dialogue box crop for --sheet (default 190,260,445,175)")
    args = ap.parse_args(argv)

    rows: list[tuple[str, bytes]] = []
    if args.event is not None:
        rows.extend(extract_event_strings(Path(args.rom), args.event))
    if args.tsv:
        for line in Path(args.tsv).read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 2:
                rows.append((parts[0], parts[1].encode("cp932", errors="replace")))
    for spec in args.text or []:
        sid, txt = spec.split("=", 1) if "=" in spec else (f"s{len(rows)+1:04d}", spec)
        rows.append((sid, txt.encode("cp932", errors="replace")))

    if args.offset:
        rows = rows[args.offset :]
    if args.limit:
        rows = rows[: args.limit]
    if not rows:
        sys.exit("viewer.py: no strings selected (pass --event, --tsv, or --text)")

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    str_file = out_dir / "viewer_strings.tsv"
    with open(str_file, "w", encoding="utf-8", newline="\n") as f:
        for sid, raw in rows:
            f.write(f"{sid}\t{raw.hex().upper()}\n")

    frames = (120 if args.state_in else 1150) + len(rows) * (args.settle + 5) + 120
    lua_path = str_file.as_posix()
    cmd = [
        sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py"),
        args.rom, "--out", str(out_dir),
        "--script", str((ROOT / "tools/debug/viewer.lua").resolve()),
        "--var", f"STRINGS_FILE=[[{lua_path}]]",
        "--var", f"SETTLE_FRAMES={args.settle}",
        "--frames", str(frames), "--smoke",
    ]
    if args.state_in:
        cmd += ["--state-in", args.state_in]
    rc = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL).returncode
    if rc != 0:
        return rc

    if args.sheet:
        shots = sorted(out_dir.glob("v[0-9]*_*.png"))
        if shots:
            scmd = [
                sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "sheet.py"),
                *[str(p) for p in shots],
                "--out", str(out_dir / "viewer_sheet.png"),
                "--cols", "2", "--zoom", "1",
            ]
            if args.crop:
                scmd += ["--crop", args.crop]
            subprocess.run(scmd, cwd=ROOT, stdin=subprocess.DEVNULL, check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Phase 0 check: the skill's doctor with --guard and the smoke command, runnable from any shell.

`python -X utf8 tools/doctor_check.py`. Smoke boots the original dump to the title menu, so it proves the setup
before any build exists."""
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SCRIPTS

REPO = Path(__file__).resolve().parents[1]
SMOKE = ('python -X utf8 tools/skill.py emu.py "rom/Nuga-Cel!.iso" --out work/qa/smoke '
         "--route tools/routes/boot.txt --smoke")

if __name__ == "__main__":
    # stdin=DEVNULL: a harness may start this without a valid stdin handle, which breaks emu.py's Popen.
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/doctor.py", str(REPO), "--guard",
                             "--smoke", SMOKE], cwd=REPO, stdin=subprocess.DEVNULL).returncode)

"""Phase 0 check: the skill's doctor with --guard, and beside it a build plus a smoke boot of it to the title menu.

    python -X utf8 tools/doctor_check.py

The two run at the same time (they share nothing); exit 0 only when both pass.
"""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
SMOKE = [*PY, str(Path(SCRIPTS, "emu.py")), "build/kojin_en.cue", "--out", "work/qa/smoke",
         "--route", "tools/routes/boot.txt", "--smoke"]

if __name__ == "__main__":
    doctor = subprocess.Popen([*PY, str(Path(SCRIPTS, "doctor.py")), str(ROOT), "--guard"], cwd=ROOT)
    smoke = subprocess.run([*PY, "build.py"], cwd=ROOT).returncode or subprocess.run(SMOKE, cwd=ROOT).returncode
    print(f"doctor: exit {doctor.wait()}  build + smoke: exit {smoke}")
    sys.exit(bool(doctor.returncode or smoke))

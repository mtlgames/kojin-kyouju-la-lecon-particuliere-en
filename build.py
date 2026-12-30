"""build.py: build the English disc.

    python -X utf8 build.py      -> build/kojin_en.bin + build/kojin_en.cue

Checks the dump against rom.sha1 first. Close any emulator that has the image open.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import disc  # noqa: E402
import pcfl  # noqa: E402
import psti  # noqa: E402

OUT = ROOT / "build" / "kojin_en.bin"


def changes(objects=None, streams=None):
    """Rebuild both containers, optionally replacing object bodies and decoded PLZ streams."""
    image = psti.unpack(disc.read("KOJIN10.IM"))
    archive = pcfl.unpack(disc.read("KOJIN11.DAT"))
    return {"KOJIN10.IM": image.pack(objects), "KOJIN11.DAT": archive.rebuild(streams)}


if __name__ == "__main__":
    check_rom.check()
    disc.pack(changes(), OUT)
    print("built", OUT.relative_to(ROOT))

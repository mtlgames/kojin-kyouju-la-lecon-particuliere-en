"""build.py: build the English disc.

    python -X utf8 build.py      -> build/kojin_en.bin + build/kojin_en.cue

Checks the dump against rom.sha1 first. Close any emulator that has the image open.
"""
import argparse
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--markers', action='store_true', help='build diagnostic kojin_marker.cue')
    parser.add_argument('--japanese', action='store_true', help='identity build, kojin_identity.cue')
    args = parser.parse_args()
    check_rom.check()
    if args.markers:
        import markers
        OUT = OUT.with_name('kojin_marker.bin')
        disc.pack(markers.build(), OUT)
    elif args.japanese:
        OUT = OUT.with_name('kojin_identity.bin')
        disc.pack(changes(), OUT)
    else:
        import english
        disc.pack(english.changes(), OUT)
    print("built", OUT.relative_to(ROOT))

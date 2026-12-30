"""disc.py: unpack the original disc once into work/disc/, and pack a changed file tree back into a .bin/.cue.

    python -X utf8 tools/disc.py unpack      work/disc/tree/ + work/disc/layout.xml (skipped when they exist)

pack(changes, out) takes {name on disc: bytes} and writes out (a .bin) and its .cue. With no changes the image is
byte-identical to the dump (tests/test_identity.py). work/disc/ is never written after the unpack: each pack
works on its own temporary tree of hard links.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUE = ROOT / "rom" / "Kojin Kyouju - La Lecon Particuliere (Japan).cue"
WORK = ROOT / "work" / "disc"
TREE, LAYOUT = WORK / "tree", WORK / "layout.xml"
FILES = ("SYSTEM.CNF", "SLPS_013.54", "KOJIN10.IM", "KOJIN11.DAT", "VOICES.XA", "OPENING.STR", "license_data.dat")


def tool(name):
    hit = next(iter(sorted((ROOT / "tools" / "mkpsxiso").rglob(name + ("*.exe" if os.name == "nt" else "")))), None)
    if not hit:
        sys.exit("mkpsxiso is missing: python tools/skill.py fetch_emu.py mkpsxiso")
    return str(hit)


def run(*cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit(f"{Path(cmd[0]).name}: exit {r.returncode}\n{r.stdout.decode('utf-8', 'replace')[-1500:]}")


def unpack():
    if LAYOUT.is_file() and all((TREE / f).is_file() for f in FILES):
        return
    WORK.mkdir(parents=True, exist_ok=True)
    # relative -x: dumpsxiso writes it verbatim into layout.xml, and pack() needs paths that follow the XML
    run(tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", str(CUE), cwd=WORK)


def read(name):
    unpack()
    return (TREE / name).read_bytes()


def pack(changes, out):
    unpack()
    unknown = set(changes) - set(FILES)
    if unknown:
        raise ValueError(f"not on the disc: {sorted(unknown)}")
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="pack", dir=WORK))
    try:
        (tmp / "tree").mkdir()
        for name in FILES:
            if name in changes:
                (tmp / "tree" / name).write_bytes(changes[name])
            else:
                os.link(TREE / name, tmp / "tree" / name)
        shutil.copy(LAYOUT, tmp / "layout.xml")
        run(tool("mkpsxiso"), "-y", "-o", str(out), "-c", str(out.with_suffix(".cue")), "layout.xml", cwd=tmp)
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    if sys.argv[1:] != ["unpack"]:
        sys.exit(__doc__)
    unpack()
    print("unpacked", TREE)

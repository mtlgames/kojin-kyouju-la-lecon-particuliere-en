"""The disc tools change nothing by themselves: an unedited pack is the original dump, and an edited one carries the edit."""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402

pytestmark = pytest.mark.skipif(not disc.CUE.is_file(), reason="needs the dump in rom/")


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def test_boot_file_is_the_exe():
    assert b"SLPS_013.54" in disc.read("SYSTEM.CNF")
    assert disc.read("SLPS_013.54")[:8] == b"PS-X EXE"


@pytest.mark.slow
def test_unedited_pack_is_the_dump(tmp_path):
    want = next(line.split()[0] for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
                if line.endswith(".bin"))
    disc.pack({}, tmp_path / "id.bin")
    assert sha1(tmp_path / "id.bin") == want


@pytest.mark.slow
def test_edit_reaches_the_image(tmp_path):
    marker = b"identity test marker"
    exe = bytearray(disc.read("SLPS_013.54"))
    exe[0x4C:0x4C + len(marker)] = marker
    disc.pack({"SLPS_013.54": bytes(exe)}, tmp_path / "edit.bin")
    with open(tmp_path / "edit.bin", "rb") as f:
        assert marker in f.read(0x100000)
    assert marker not in disc.read("SLPS_013.54")

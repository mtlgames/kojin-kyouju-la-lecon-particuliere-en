"""End-to-end identity build and relocation checks for the original dump."""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT))
import build  # noqa: E402
import check_rom  # noqa: E402
import disc  # noqa: E402
import pcfl  # noqa: E402
import plz  # noqa: E402
import psti  # noqa: E402

needs_dump = pytest.mark.skipif(not disc.CUE.is_file(), reason="needs the dump in rom/")


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


@needs_dump
def test_boot_file_is_the_exe():
    assert b"SLPS_013.54" in disc.read("SYSTEM.CNF")
    assert disc.read("SLPS_013.54")[:8] == b"PS-X EXE"


@pytest.mark.slow
def test_unedited_pack_is_the_dump(tmp_path):
    # The phase gate must fail, not skip, if either dump file is missing.
    check_rom.check()
    want = next(line.split()[0] for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
                if line.endswith(".bin"))
    rebuilt = build.changes()
    assert set(rebuilt) == {"KOJIN10.IM", "KOJIN11.DAT"}
    for name, data in rebuilt.items():
        if data != disc.read(name):
            pytest.fail(f"{name} did not roundtrip")
    disc.pack(rebuilt, tmp_path / "id.bin")
    assert sha1(tmp_path / "id.bin") == want


@needs_dump
@pytest.mark.slow
def test_edit_reaches_the_image(tmp_path):
    marker = b"identity test marker"
    exe = bytearray(disc.read("SLPS_013.54"))
    exe[0x4C:0x4C + len(marker)] = marker
    disc.pack({"SLPS_013.54": bytes(exe)}, tmp_path / "edit.bin")
    with open(tmp_path / "edit.bin", "rb") as f:
        assert marker in f.read(0x100000)
    assert marker not in disc.read("SLPS_013.54")


@needs_dump
def test_object_relocation():
    raw = disc.read("KOJIN10.IM")
    image = psti.unpack(raw)
    assert len(image.objects) == 9756
    assert image.pack() == raw
    # Exercise both regions, inline, empty, regular and extended sizes.
    edits = {next(i for i, obj in enumerate(image.objects) if len(obj.data) > 4): b"x" * 31,
             543: b"abc", 544: b"", 545: b"y" * 1016, 546: b"z" * 1017, 552: b"longer"}
    new = psti.unpack(image.pack(edits))
    for i, obj in enumerate(image.objects):
        assert new.objects[i].data == edits.get(i, obj.data)
        assert (new.objects[i].cls, new.objects[i].flags) == (obj.cls, obj.flags)
    with pytest.raises(ValueError, match="CRC"):
        psti.unpack(raw[:-1] + bytes([raw[-1] ^ 1]))


@needs_dump
def test_archive_relocation():
    raw = disc.read("KOJIN11.DAT")
    archive = pcfl.unpack(raw)
    assert len(archive.files) == 1917
    assert archive.pack() == raw
    a, b = "D_02A_1.BG", "D_02B_1.BG"
    assert archive.sectors[a] == archive.sectors[b]
    edits = {a: b"x" * 70000, "BG_11.T_": b"new", "A8X16RK.FN": b"y" * 2049}
    new = pcfl.unpack(archive.pack(edits))
    assert new.sectors[a] != new.sectors[b]
    assert new.files == archive.files | edits
    with pytest.raises(ValueError, match="checksum"):
        pcfl.unpack(raw[:8] + bytes(4) + raw[12:])


@needs_dump
def test_sprite_stream_edit():
    common = pcfl.unpack(disc.read("KOJIN11.DAT")).files["COMMON.SP"]
    original = plz.unpack(common, aligned=True)
    assert len(original) == 4
    assert plz.repack(common, aligned=True) == common
    edited = plz.repack(common, {1: b"changed" * 200}, aligned=True)
    original[1] = b"changed" * 200
    assert plz.unpack(edited, aligned=True) == original
    assert plz.repack(edited, aligned=True) == edited


@pytest.mark.parametrize("mode", range(5))
def test_plz_fresh_compression(mode):
    data = bytes(range(256)) * 3 + b"abcabcabd" * 12 + b"!" * 5000 + b"\x80\x7f"
    packed = plz._encode(data, mode, 123)
    assert packed[8] == mode
    assert plz.unpack(packed) == [data]
    assert plz.repack(packed) == packed
    assert plz.unpack(plz.repack(packed, {0: b"\x01\xff"})) == [b"\x01\xff"]

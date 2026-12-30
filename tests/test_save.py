"""Unit tests for tools/debug/save.py (PS1 memory card save editor)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools" / "debug"))

import save as save_mod  # noqa: E402


def test_ymd_roundtrip():
    assert save_mod.ymd_to_date(1997, 4, 6) == 729428
    assert save_mod.date_to_ymd(729428) == (1997, 4, 6)
    for y, m, d in [(1997, 4, 15), (1997, 10, 15), (1997, 12, 31), (1998, 1, 19), (1998, 2, 15)]:
        n = save_mod.ymd_to_date(y, m, d)
        assert save_mod.date_to_ymd(n) == (y, m, d)


def test_psti_crc32_known_vector():
    # Standard IEEE-802.3 reversed CRC32 without final XOR:
    # standard crc32("123456789") == 0xCBF43926, so without final XOR it is 0xCBF43926 ^ 0xFFFFFFFF == 0x340BC6D9
    assert save_mod.psti_crc32(b"123456789") == (0xCBF43926 ^ 0xFFFFFFFF)


def test_base_mcd_roundtrip(tmp_path):
    base = ROOT / "work" / "saves" / "base.mcd"
    if not base.exists():
        return
    raw = base.read_bytes()
    blk_idx, fname, payload, lo = save_mod.read_save(raw, slot=1)
    assert fname == "BISLPS-013541"
    assert lo.total_len == len(payload)
    # Write back unchanged payload and re-verify CRC & layout
    rebuilt = save_mod.write_save(raw, blk_idx, bytes(payload), slot=1)
    _, _, payload2, lo2 = save_mod.read_save(rebuilt, slot=1)
    assert bytes(payload2) == bytes(payload)
    assert lo2.date_off == lo.date_off

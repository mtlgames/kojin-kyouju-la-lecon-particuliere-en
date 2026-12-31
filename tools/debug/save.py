"""PS1 Memory Card save editor for Kojin Kyouju: La Lecon Particuliere (SLPS-01354).

Reads a real game-written PS1 memory card (.mcd, 131,072 bytes) containing a
BISLPS-01354* save block, parses every field of Tutor>>composeSave, lets you
edit player stats/money/name/date/items/pupils, recomputes both mirrored CRC32
copies and updates the PS1 SC header title, and writes a valid .mcd.

    python -X utf8 tools/debug/save.py inspect work/saves/base.mcd
    python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/test_rich.mcd \
        --money 999999 --date 1997-10-15 --family 真鍋 --given 学 --love 100 --scores 900 --items 1,2,3
"""
from __future__ import annotations

import argparse
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

# Standard IEEE 802.3 reversed CRC32 (matches SLPS_013.54 0x801F51F0 / 0x801F1588: init 0xFFFFFFFF, no final XOR)
_CRC_TBL = []
for _i in range(256):
    _c = _i
    for _ in range(8):
        _c = (_c >> 1) ^ 0xEDB88320 if (_c & 1) else (_c >> 1)
    _CRC_TBL.append(_c & 0xFFFFFFFF)


def psti_crc32(data: bytes) -> int:
    c = 0xFFFFFFFF
    for b in data:
        c = _CRC_TBL[(c ^ b) & 0xFF] ^ (c >> 8)
    return c & 0xFFFFFFFF


def ymd_to_date(y: int, m: int, d: int) -> int:
    """Matches Tutor class>>year:month:day: (Method[5472])."""
    if m < 3:
        y -= 1
        m += 12
    return 365 * y + y // 4 - y // 100 + y // 400 + (153 * m - 447) // 5 + d


def date_to_ymd(n: int) -> tuple[int, int, int]:
    """Inverse of ymd_to_date (brute search around 1997-1999 or exact)."""
    # Exact March-1 Gregorian inverse
    for y in range(1996, 2001):
        for m in range(1, 13):
            for d in range(1, 32):
                if ymd_to_date(y, m, d) == n:
                    return y, m, d
    return (0, 0, 0)


# Exact per-character variable array sizes + subclass save: tail bytes (verified from KOJIN10.IM & base.mcd)
PUPIL_SPECS = [
    ("Haruka",  16, 81, 45, 4),
    ("Nanako",  16, 79, 45, 3),
    ("Yuuki",   16, 55, 45, 3),
    ("Sae",     14, 68, 45, 3),
    ("Remi",    16, 71, 45, 2),
    ("Chihiro", 16, 74, 45, 1),
]
GF_SPECS = [
    ("Yumiko", 16),
    ("Ayumi",  16),
]


def _dec_i16(buf: bytes, off: int) -> int:
    return struct.unpack_from("<h", buf, off)[0]


def _enc_i16(buf: bytearray, off: int, v: int) -> None:
    struct.pack_into("<h", buf, off, v)


def _dec_i32(buf: bytes, off: int) -> int:
    v = struct.unpack_from("<I", buf, off)[0]
    return v - (1 << 29) if v >= (1 << 28) else v


def _enc_i32(buf: bytearray, off: int, v: int) -> None:
    if v < 0:
        v += (1 << 29)
    struct.pack_into("<I", buf, off, v & 0xFFFFFFFF)


@dataclass
class SaveOffsets:
    pupils: dict[str, dict[str, int]]
    gfs: dict[str, dict[str, int]]
    player_start: int
    money: int
    charm: int
    fatigue: int
    stats: int        # 5 x i16: kokugo, math, eng, soc, sci
    name_start: int
    name_end: int
    sched_start: int
    items_start: int
    held_start: int
    held_end: int
    date_off: int
    total_len: int


def parse_payload_layout(payload: bytes) -> SaveOffsets:
    pos = 0
    ver = tuple(payload[0:3])
    if ver != (0, 9, 7):
        raise ValueError(f"unexpected save version {ver}, expected (0, 9, 7)")
    pos += 9  # 3 version bytes + 6 reserved bytes

    pupils: dict[str, dict[str, int]] = {}
    for name, dc_len, zc_len, dv_len, extra_len in PUPIL_SPECS:
        start = pos
        # KojinHuman (5B) + Girl (3*1B + 5*4B + 7*4B = 51B) + dCount
        pos += 5 + 51 + dc_len
        p_stats = pos  # love, friend, trust, parent_trust, kokugo, eng, math, soc, sci (9 x i16 = 18B)
        pos += 18
        # desire(1), yama(1), assign_cnt(1), tutor_state(1), slot1(1), slot2(1), baito_first(1),
        # fired_info(4), cancel_cnt(1), skip_cnt(1), parent_call(1), req_state(1),
        # tutor_cnt(4), gift_total(4), wage_total(4), 6*0(24), passed(1) = 52B
        tutor_state = pos + 3
        passed = pos + 51
        pos += 52 + zc_len + dv_len + extra_len
        pupils[name] = {
            "start": start,
            "love": p_stats,
            "friend": p_stats + 2,
            "trust": p_stats + 4,
            "parent_trust": p_stats + 6,
            "scores": p_stats + 8,  # 5 x i16
            "tutor_state": tutor_state,
            "passed": passed,
        }

    gfs: dict[str, dict[str, int]] = {}
    for name, dc_len in GF_SPECS:
        start = pos
        pos += 5 + 51 + dc_len
        hurt = pos
        # hurt(2), current_gf(1), confess(1), bye_day(4), play_cnt(4), 8*0(32) = 44B
        pos += 44
        gfs[name] = {"start": start, "hurt": hurt}

    # Player
    player_start = pos
    # KojinHuman(5) + bday(4) + circle(1) + univ(1) + blood(1) = 12B
    pos += 12
    charm = pos       # charm(2), invite(2), fatigue(2), fatigueMin(2), circleAtt(2) = 10B
    fatigue = pos + 4
    pos += 10
    money = pos       # i32 = 4B
    pos += 4
    stats = pos       # kokugo, math, eng, soc, sci (5 x i16 = 10B)
    pos += 10
    # gf==Ayumi(1), sameCircle(1), senpaiCnt(1), senpaiStay(1), health(1), sickCnt(1),
    # gokonCnt(1), gokonWk(1), buratsu(2), convFirst(1), friendCnt(4), lectures(28), 8*0(32) = 75B
    pos += 75
    name_start = pos
    given_len = payload[pos]
    pos += 1 + given_len
    family_len = payload[pos]
    pos += 1 + family_len
    name_end = pos

    sched_start = pos
    for _ in range(2):  # usual schedule + this week's schedule
        n_days = payload[pos]
        pos += 1
        for _ in range(n_days):
            n_slots = payload[pos]
            pos += 1 + n_slots

    items_start = pos
    pos += 89 * 8  # 89 items * (2B stock + 6B extra array)
    held_start = pos
    n_held = payload[pos]
    pos += 1 + n_held
    held_end = pos

    date_off = pos
    pos += 4
    if pos != len(payload):
        raise ValueError(f"save layout mismatch: parsed {pos} bytes, payload is {len(payload)} bytes")

    return SaveOffsets(
        pupils=pupils, gfs=gfs, player_start=player_start,
        money=money, charm=charm, fatigue=fatigue, stats=stats,
        name_start=name_start, name_end=name_end,
        sched_start=sched_start, items_start=items_start,
        held_start=held_start, held_end=held_end,
        date_off=date_off, total_len=len(payload),
    )


def find_save_block(mcd: bytes, slot: int = 1) -> tuple[int, str]:
    """Locate PS1 memory card block index (1..15) for BISLPS-01354 save slot."""
    for blk in range(1, 16):
        frame = mcd[blk * 128 : (blk + 1) * 128]
        if frame[0] == 0x51:
            fname = frame[10:30].split(b"\x00", 1)[0].decode("ascii", "ignore")
            if fname == f"BISLPS-01354{slot}" or (slot == 0 and fname.startswith("BISLPS-01354")):
                return blk, fname
    raise ValueError(f"no BISLPS-01354{slot} save block found in memory card")


def read_save(mcd: bytes, slot: int = 1) -> tuple[int, str, bytearray, SaveOffsets]:
    blk_idx, fname = find_save_block(mcd, slot)
    blk = mcd[blk_idx * 0x2000 : (blk_idx + 1) * 0x2000]
    stored_crc, plen = struct.unpack_from("<IH", blk, 0x200)
    raw = blk[0x200 : 0x206 + plen]
    calc = psti_crc32(b"\x00\x00\x00\x00" + raw[4:])
    if calc != stored_crc:
        raise ValueError(f"CRC mismatch on block {blk_idx}: stored=0x{stored_crc:08X} calc=0x{calc:08X}")
    payload = bytearray(blk[0x206 : 0x206 + plen])
    layout = parse_payload_layout(bytes(payload))
    return blk_idx, fname, payload, layout


def _to_fw_num(n: int) -> str:
    s = f"{n:2d}"
    out = []
    for ch in s:
        if ch == " ":
            out.append("\u3000")
        else:
            out.append(chr(ord("０") + int(ch)))
    return "".join(out)


def write_save(mcd: bytes, blk_idx: int, payload: bytes, slot: int = 1,
               date_val: int | None = None, family: str | None = None, given: str | None = None) -> bytes:
    if len(payload) + 6 > 24 * 128:
        raise ValueError(f"payload too large ({len(payload)}B > {24*128-6}B)")
    out = bytearray(mcd)
    base = blk_idx * 0x2000

    # Update SC title header if date or name changed
    if date_val is not None or family is not None or given is not None:
        y, m, d = date_to_ymd(date_val) if date_val is not None else (1997, 4, 6)
        if (given or "").isascii() and (family or "").isascii():
            fw = lambda s: "".join({" ": "\u3000", "'": "’", '"': "”", "\\": "＼", "-": "－", "~": "～"}.get(c, chr(ord(c) + 0xFEE0)) for c in s)
            title = f"Ｋｏｊｉｎ\u3000Ｋｙｏｕｊｕ\u3000{_to_fw_num(slot)}：{_to_fw_num(m)}／{_to_fw_num(d)}\u3000{fw((given or '')[:9])}"
        else:
            nm = (family or "") + (given or "")
            title = f"個人教授\u3000{_to_fw_num(slot)}：{_to_fw_num(m)}月{_to_fw_num(d)}日\u3000{nm}"
        tb = title.encode("cp932", "replace")[:64]
        while len(tb) < 64:
            if len(tb) + 2 <= 64:
                tb += "\u3000".encode("cp932")
            else:
                tb += b" "
        out[base + 4 : base + 68] = tb

    # Write both mirrored CRC-protected copies at +0x200 and +0xE00
    chunk = bytearray(24 * 128)
    struct.pack_into("<H", chunk, 4, len(payload))
    chunk[6 : 6 + len(payload)] = payload
    crc = psti_crc32(bytes(chunk[: 6 + len(payload)]))
    struct.pack_into("<I", chunk, 0, crc)
    out[base + 0x200 : base + 0x200 + len(chunk)] = chunk
    out[base + 0xE00 : base + 0xE00 + len(chunk)] = chunk
    return bytes(out)


def cmd_inspect(args) -> int:
    mcd = Path(args.mcd).read_bytes()
    blk_idx, fname, payload, lo = read_save(mcd, args.slot)
    given_len = payload[lo.name_start]
    given = payload[lo.name_start + 1 : lo.name_start + 1 + given_len].decode("cp932", "replace")
    f_off = lo.name_start + 1 + given_len
    fam_len = payload[f_off]
    family = payload[f_off + 1 : f_off + 1 + fam_len].decode("cp932", "replace")
    date_val = _dec_i32(payload, lo.date_off)
    y, m, d = date_to_ymd(date_val)
    n_held = payload[lo.held_start]
    held = list(payload[lo.held_start + 1 : lo.held_end])
    print(f"File: {args.mcd}  block={blk_idx} ({fname})  payload={len(payload)}B  CRC=OK")
    print(f"Date: {y:04d}-{m:02d}-{d:02d} (DATE={date_val})")
    print(f"Player: family={family!r} given={given!r} money={_dec_i32(payload, lo.money)} "
          f"charm={_dec_i16(payload, lo.charm)} fatigue={_dec_i16(payload, lo.fatigue)}")
    st = [_dec_i16(payload, lo.stats + i * 2) for i in range(5)]
    print(f"Player stats (JP/Math/EN/Soc/Sci): {st}  held_items({n_held}): {held}")
    for nm, po in lo.pupils.items():
        sc = [_dec_i16(payload, po["scores"] + i * 2) for i in range(5)]
        print(f"  {nm:8s}: love={_dec_i16(payload, po['love'])} friend={_dec_i16(payload, po['friend'])} "
              f"trust={_dec_i16(payload, po['trust'])} state={payload[po['tutor_state']]} "
              f"passed={payload[po['passed']]} scores={sc}")
    return 0


def cmd_edit(args) -> int:
    mcd = Path(args.src).read_bytes()
    blk_idx, fname, payload, lo = read_save(mcd, args.slot)

    # Read current name first
    given_len = payload[lo.name_start]
    cur_given = payload[lo.name_start + 1 : lo.name_start + 1 + given_len].decode("cp932", "replace")
    f_off = lo.name_start + 1 + given_len
    fam_len = payload[f_off]
    cur_family = payload[f_off + 1 : f_off + 1 + fam_len].decode("cp932", "replace")

    # Apply fixed-offset edits first
    if args.money is not None:
        _enc_i32(payload, lo.money, args.money)
    if args.charm is not None:
        _enc_i16(payload, lo.charm, args.charm)
    if args.fatigue is not None:
        _enc_i16(payload, lo.fatigue, args.fatigue)
    if args.stats is not None:
        for i in range(5):
            _enc_i16(payload, lo.stats + i * 2, args.stats)
    if args.love is not None:
        for po in lo.pupils.values():
            _enc_i16(payload, po["love"], args.love)
            _enc_i16(payload, po["friend"], args.love)
            _enc_i16(payload, po["trust"], args.love)
            _enc_i16(payload, po["parent_trust"], args.love)
    if args.scores is not None:
        for po in lo.pupils.values():
            for i in range(5):
                _enc_i16(payload, po["scores"] + i * 2, args.scores)
    if args.teach_all:
        for po in lo.pupils.values():
            payload[po["tutor_state"]] = 1  # value index 1 = false (currently teaching!)
    date_val = _dec_i32(payload, lo.date_off)
    if args.date is not None:
        y, m, d = (int(x) for x in args.date.split("-"))
        date_val = ymd_to_date(y, m, d)
        _enc_i32(payload, lo.date_off, date_val)

    # Apply variable-length edits (held items & name) from tail to head so offsets stay valid
    if args.items is not None:
        ids = [int(x) for x in args.items.split(",") if x.strip()]
        held_blob = bytes([len(ids)]) + bytes(ids)
        payload[lo.held_start : lo.held_end] = held_blob

    new_family = args.family if args.family is not None else cur_family
    new_given = args.given if args.given is not None else cur_given
    if args.family is not None or args.given is not None:
        gb = new_given.encode("cp932")
        fb = new_family.encode("cp932")
        name_blob = bytes([len(gb)]) + gb + bytes([len(fb)]) + fb
        payload[lo.name_start : lo.name_end] = name_blob

    # Re-verify layout cleanly before writing!
    parse_payload_layout(bytes(payload))
    out_mcd = write_save(mcd, blk_idx, bytes(payload), slot=args.slot,
                         date_val=date_val, family=new_family, given=new_given)
    Path(args.dst).parent.mkdir(parents=True, exist_ok=True)
    Path(args.dst).write_bytes(out_mcd)
    print(f"Wrote {args.dst} (payload={len(payload)}B, CRC=OK)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_in = sub.add_parser("inspect", help="Inspect a .mcd save file and verify its CRC32")
    p_in.add_argument("mcd")
    p_in.add_argument("--slot", type=int, default=1)

    p_ed = sub.add_parser("edit", help="Edit a .mcd save file and recompute CRC32")
    p_ed.add_argument("src")
    p_ed.add_argument("dst")
    p_ed.add_argument("--slot", type=int, default=1)
    p_ed.add_argument("--money", type=int)
    p_ed.add_argument("--charm", type=int)
    p_ed.add_argument("--fatigue", type=int)
    p_ed.add_argument("--stats", type=int, help="Set all 5 player academic stats")
    p_ed.add_argument("--love", type=int, help="Set all 6 pupils' love/friend/trust/parent_trust")
    p_ed.add_argument("--scores", type=int, help="Set all 6 pupils' 5 subject scores")
    p_ed.add_argument("--teach-all", action="store_true", help="Mark all 6 pupils as actively tutored")
    p_ed.add_argument("--date", help="YYYY-MM-DD (e.g. 1997-10-15)")
    p_ed.add_argument("--family", help="Player family name (Shift-JIS / ASCII)")
    p_ed.add_argument("--given", help="Player given name (Shift-JIS / ASCII)")
    p_ed.add_argument("--items", help="Comma-separated held item indices (1..89)")

    args = ap.parse_args()
    if args.cmd == "inspect":
        return cmd_inspect(args)
    return cmd_edit(args)


if __name__ == "__main__":
    sys.exit(main())

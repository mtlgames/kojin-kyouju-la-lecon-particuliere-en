"""Export build/text.tsv and build/strings.tsv for qa_gate.py and textcover.py.

    python -X utf8 tools/export_qa.py

build/text.tsv     id<TAB>group<TAB>jp<TAB>en  (all translated rows; used by qa_gate.py init --export)
build/strings.tsv  id<TAB>hex_id               (every active .T_ block, IM text object, and EXE disc error)

Hex IDs match tools/debug/viewer.lua and tools/debug/warp.lua logs (`TEXT <hex_id>`):
  0x000001..0x08FFFF  active .T_ blocks (bank * 0x10000 + 1-based class index; bank 0..8 = OH,ON,OY,OS,OR,OC,GY,GA,PL)
  0x100000..0x10FFFF  KOJIN10.IM text objects (0x100000 + OT index)
  0x200000..0x200004  SLPS_013.54 disc error messages (0x200000 + index)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import disc  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import pcfl  # noqa: E402
import plz  # noqa: E402
import scenario  # noqa: E402
import tlrows  # noqa: E402

BANKS = {'OH': 0, 'ON': 1, 'OY': 2, 'OS': 3, 'OR': 4, 'OC': 5, 'GY': 6, 'GA': 7, 'PL': 8}


def class_offsets():
    """Return {bank_stem: 1-based start offset inside its character class dispatch table}."""
    arch = pcfl.unpack(disc.read('KOJIN11.DAT'))
    by_prefix = {}
    for filename in sorted(extract.Source().active):
        raw, = plz.unpack(arch.files[filename])
        n = len(list(scenario.split_bank(raw)))
        by_prefix.setdefault(filename[:2], []).append((filename[:-3], n))
    offsets = {}
    totals = {}
    for prefix, items in by_prefix.items():
        cur = 1
        for stem, n in items:
            offsets[stem] = (BANKS[prefix], cur, n)
            cur += n
        totals[prefix] = cur - 1
    return offsets, totals


def esc(s):
    return s.replace('\t', ' ').replace('\r', '').replace('\n', '\\n')


def export():
    out_dir = ROOT / 'build'
    out_dir.mkdir(parents=True, exist_ok=True)
    active = {name[:-3] for name in extract.Source().active}
    offsets, _ = class_offsets()
    data = english.load()

    text_lines = []
    str_lines = []

    for stem, rows in sorted(data.items()):
        if stem not in ('IM', 'EXE') and stem not in active:
            continue
        for r in rows:
            if r['status'] == 'data' or not r.get('en'):
                continue
            kind = tlrows.group(r) or r.get('box', '')
            text_lines.append(f"{r['id']}\t{kind}\t{esc(r['jp'])}\t{esc(r['en'])}\n")
            if stem == 'IM':
                str_lines.append(f"{r['id']}\t{0x100000 + r['ptr']:06X}\n")
            elif stem == 'EXE':
                str_lines.append(f"{r['id']}\t{0x200000 + r['ptr']:06X}\n")
            else:
                # Skip command-only name plate sub-rows (_cN) in strings.tsv since the parent block ID covers them
                if '_c' in r['id']:
                    continue
                bank, base, _ = offsets[stem]
                blk_no = int(r['id'].split('_')[-1])
                cur_id = base + blk_no
                hex_id = bank * 0x10000 + cur_id
                str_lines.append(f"{r['id']}\t{hex_id:06X}\n")

    (out_dir / 'text.tsv').write_text(''.join(text_lines), 'utf8', newline='\n')
    (out_dir / 'strings.tsv').write_text(''.join(str_lines), 'utf8', newline='\n')
    print(f"wrote build/text.tsv ({len(text_lines)} rows) and build/strings.tsv ({len(str_lines)} rows)")


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    export()

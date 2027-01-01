"""QA tour runner: builds readable contact sheets for every graphics asset, menu, dialogue route, and stress save.

    python -X utf8 tools/tour.py --rom build/kojin_en.cue --out work/qa/tour [--jobs 6] [SHEET_ID ...]
    python -X utf8 tools/tour.py --rom "rom/Kojin Kyouju - La Lecon Particuliere (Japan).cue" --out work/qa/tour_jp [--jobs 6]

Sheet IDs match across EN and JP tours so `vqa.py --jp work/qa/tour_jp` pairs every sheet side by side.
Each job is keyed on its inputs + ROM mtime via `$SKILL/scripts/pool.py`, so reruns skip unchanged sheets.
Dialogue sheets are cropped to the nameplate + text box at --zoom 2; menus and graphics are full-frame --div 1.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from skill import SCRIPTS  # noqa: E402

SCRIPTS_DIR = Path(SCRIPTS)
sys.path.append(str(SCRIPTS_DIR))
from pool import run_cmd, run_pool  # noqa: E402

PY = [sys.executable, '-X', 'utf8']
EMU = str(SCRIPTS_DIR / 'emu.py')
SHEET = str(SCRIPTS_DIR / 'sheet.py')
WARP = 'tools/debug/warp.lua'
DISC_LUA = 'tools/debug/disc_message.lua'

# (id, spec dict)
# spec keys:
#   scene: warp.lua SCENE name (or None for cold-boot sav route)
#   sav: optional --sav path
#   route: --route-str
#   mash: (interval, key)
#   frames: total frames
#   shot_every: frame cadence (default None -> use final.png only)
#   from_f: --from for sheet.py
#   changed: --changed for sheet.py
#   crop: --crop x,y,w,h
#   zoom: --zoom N
#   div: --div N (default 1)
#   cols: --cols N (default 2)
#   max_tiles: --max N (default 8)
#   debugger: bool
#   extra_scripts: list of extra script/var args
#   multi_final: list of (subname, extra_args) to combine their final.pngs into one sheet
def make_specs(is_jp=False):
    sav_late = 'work/saves/test_late.mcd' if is_jp else 'work/saves/stress_late.mcd'
    sav_max = 'work/saves/stress_max.mcd'
    sav_min = 'work/saves/stress_min.mcd'
    load_route = '2000 -;6 start;900 -;6 circle;2200 -;6 circle;700 -'

    specs = {}

    # ---- Group 1: Graphics-text survey (all 31 in-scope .SP packs) ----
    specs['gfx/title'] = dict(
        scene='title', sav=sav_late,
        route='1150 -;6 down;90 -;6 down;90 -', frames=1450, shot_every=90,
        from_f=1100, changed=0.005, cols=2, max_tiles=4,
    )
    specs['gfx/option'] = dict(
        scene='option',
        route='1400 -;6 down;60 -;6 down;60 -;6 down;60 -', frames=1700, shot_every=120,
        from_f=1350, changed=0.005, cols=2, max_tiles=4,
    )
    specs['gfx/omake'] = dict(
        scene='omake',
        route='1400 -;6 down;60 -;6 down;60 -', frames=1650, shot_every=120,
        from_f=1350, changed=0.005, cols=2, max_tiles=4,
    )
    for shop in ('shop_dept', 'shop_street', 'shop_conv'):
        route = ('1650 -;6 down;120 -;6 down;120 -' if shop == 'shop_conv'
                 else '1650 -;6 down;40 -;6 down;40 -;6 down;40 -;6 down;40 -;6 down;40 -;6 down;120 -')
        specs[f'gfx/{shop}'] = dict(
            scene=shop,
            route=route,
            frames=2200, shot_every=150, from_f=1500, changed=0.015, cols=1, max_tiles=2, zoom=2,
        )
    specs['gfx/karaoke'] = dict(
        scene='karaoke',
        route='1400 -;6 right;160 -;6 right;160 -;6 right;160 -;6 right;160 -;6 right;160 -',
        frames=2500, shot_every=160, from_f=1350, changed=0.01, cols=2, max_tiles=6, zoom=2,
    )
    for pupil in ('haruka', 'nanako', 'yuuki', 'sae', 'remi', 'chihiro'):
        specs[f'gfx/status_{pupil}'] = dict(
            scene=f'status_{pupil}', frames=1600, zoom=2,
        )
    for m in range(4, 15):
        if m == 10:
            specs[f'gfx/movie_{m:02d}'] = dict(
                scene=f'movie_{m:02d}',
                route='1450 -;6 down;90 -;6 down;90 -',
                frames=1750, shot_every=150, from_f=1450, changed=0.008, cols=1, max_tiles=2, zoom=2,
            )
        else:
            specs[f'gfx/movie_{m:02d}'] = dict(
                scene=f'movie_{m:02d}',
                route='1450 -;6 down;90 -;6 down;90 -;6 down;90 -',
                frames=1850, shot_every=90, from_f=1400, changed=0.008, cols=2, max_tiles=4,
            )
    specs['gfx/credits'] = dict(
        scene='credits', frames=17500, shot_every=450,
        from_f=2300, changed=0.02, cols=1, max_tiles=2, zoom=2,
    )
    specs['gfx/schedule'] = dict(
        scene='schedule',
        route='1450 -;6 right;80 -;6 down;80 -;6 circle;120 -',
        frames=1950, shot_every=220, from_f=1440, changed=0.015, cols=1, max_tiles=2, zoom=2,
    )
    specs['gfx/subject_select'] = dict(
        scene='subject_select', frames=1600, crop='24,140,464,96', zoom=2,
    )

    # ---- Group 2: Menus, submenus, detail views, registration, save/load, disc errors ----
    specs['menu/screen_adjust'] = dict(scene='screen_adjust', frames=1600, zoom=2)
    specs['menu/omake_event'] = dict(
        scene='omake_event',
        route='1500 -;6 circle;250 -;6 down;80 -;6 circle;250 -',
        frames=2300, shot_every=250, from_f=1450, changed=0.01, cols=2, max_tiles=4, zoom=2,
    )
    specs['menu/omake_sound'] = dict(
        scene='omake_sound',
        route='1500 -;6 down;60 -;6 down;60 -;6 circle;200 -',
        frames=2050, shot_every=200, from_f=1450, changed=0.01, cols=1, max_tiles=2, zoom=2,
    )
    specs['menu/omake_score'] = dict(
        scene='score',
        route='1000 -;6 circle;200 -;6 circle;250 -',
        frames=1700, shot_every=250, from_f=1100, changed=0.01, cols=1, max_tiles=2, zoom=2,
    )
    specs['menu/omake_karaoke'] = dict(
        scene='omake_karaoke',
        route='1500 -;6 right;150 -;6 right;150 -',
        frames=2000, shot_every=150, from_f=1450, changed=0.01, cols=2, max_tiles=4, zoom=2,
    )
    specs['menu/omake_allgfx'] = dict(
        scene='omake_allgfx',
        route='1500 -;6 circle;250 -;6 circle;250 -',
        frames=2200, shot_every=250, from_f=1450, changed=0.01, cols=1, max_tiles=2, zoom=2,
    )
    specs['menu/name_entry'] = dict(
        scene='name_entry',
        route='1500 -;6 r1;120 -;6 r1;120 -',
        frames=1950, shot_every=140, from_f=1480, changed=0.008, cols=1, max_tiles=2, zoom=2,
    )
    specs['menu/blood'] = dict(scene='blood', frames=1600, zoom=2)
    specs['menu/birthday'] = dict(
        scene='birthday',
        route='1500 -;6 circle;120 -', frames=1800, shot_every=150,
        from_f=1450, changed=0.01, cols=1, max_tiles=2, zoom=2,
    )
    specs['menu/college'] = dict(
        scene='college',
        route='1100 -;6 circle;200 -;6 circle;200 -;6 down;40 -;6 circle;200 -;6 circle;200 -',
        frames=2400, shot_every=280, from_f=1900, changed=0.01, cols=1, max_tiles=2, zoom=2,
    )
    specs['menu/club'] = dict(scene='club', frames=1600, zoom=2)
    specs['menu/status_info'] = dict(scene='status_info', frames=1600, zoom=2)
    specs['menu/bio'] = dict(
        scene='bio',
        route='1500 -;6 circle;180 -;6 circle;180 -',
        frames=2100, shot_every=200, from_f=1600, changed=0.01, cols=1, max_tiles=2, zoom=2,
    )
    specs['menu/car_rental'] = dict(scene='car_rental', frames=1600, zoom=2)
    specs['menu/dlg_choice'] = dict(scene='dlg_choice', frames=1600, zoom=2)
    specs['menu/topics'] = dict(scene='topics', frames=1600, zoom=2)
    specs['menu/school'] = dict(scene='school', frames=1600, zoom=2)
    specs['menu/songs'] = dict(scene='songs', frames=1600, zoom=2)
    specs['menu/subjects'] = dict(scene='subjects', frames=1600, zoom=2)
    specs['menu/dates'] = dict(scene='dates', frames=1600, zoom=2)
    specs['menu/items'] = dict(scene='items', frames=1600, zoom=2)
    specs['menu/names'] = dict(scene='names', frames=1600, zoom=2)
    specs['menu/cards'] = dict(scene='cards', frames=1600, zoom=2)
    specs['menu/campus'] = dict(scene='campus', frames=1600, zoom=2)
    specs['menu/save_menu'] = dict(scene='save_menu', sav=sav_late, frames=2500, zoom=2)
    specs['menu/load_menu'] = dict(scene='load_menu', sav=sav_late, frames=2500, zoom=2)
    specs['menu/epilogue_results'] = dict(scene='epilogue_results', frames=2600, zoom=2)
    specs['menu/results'] = dict(scene='results', frames=2000, zoom=2)
    specs['menu/disc_errors'] = dict(
        multi_final=[
            (f'disc_{ptr:X}', ['--debugger', '--script', DISC_LUA, '--script', WARP,
                               '--var', "SCENE='schedule'", '--var', f'DISC_PTR={ptr}', '--frames', '1400'])
            for ptr in (0x45ECC, 0x45EF0, 0x45F08, 0x45F24, 0x45F38)
        ],
        crop='64,96,384,48', zoom=2, cols=1, max_tiles=5,
    )

    # ---- Group 3: Dialogue routes (text-box crops at --zoom 2 --cols 2) ----
    for dlg in ('prologue', 'dlg_haruka', 'dlg_nanako', 'dlg_yuuki', 'dlg_sae',
                'dlg_remi', 'dlg_chihiro', 'dlg_yumiko', 'dlg_ayumi', 'ending_haruka'):
        specs[f'dlg/{dlg}'] = dict(
            scene=dlg, mash=(70, 'circle'), frames=3400 if dlg == 'ending_haruka' else 2600, shot_every=65,
            from_f=1150, changed=0.015, crop='0,130,512,108', zoom=2, cols=2, max_tiles=8,
        )

    # ---- Group 4: Stress saves (max 9-letter widest names, max money 999999, min 1-letter/0, Feb stage) ----
    specs['stress/max_load'] = dict(
        scene='load_menu', sav=sav_max, frames=2700, crop='0,120,512,120', zoom=2,
    )
    specs['stress/max_sched'] = dict(
        scene=None, sav=sav_max, route=load_route, frames=6000, zoom=2,
    )
    specs['stress/min_load'] = dict(
        scene='load_menu', sav=sav_min, frames=2700, crop='0,120,512,120', zoom=2,
    )
    specs['stress/min_sched'] = dict(
        scene=None, sav=sav_min, route=load_route, frames=6000, zoom=2,
    )
    specs['stress/late_sched'] = dict(
        scene=None, sav=sav_late, route=load_route, frames=6000, zoom=2,
    )
    return specs


def run_sheet(sid, spec, rom, out_dir, raw_dir, timeout=180):
    job_raw = raw_dir / sid.replace('/', '_')
    if job_raw.exists():
        shutil.rmtree(job_raw, ignore_errors=True)
    job_raw.mkdir(parents=True, exist_ok=True)
    out_png = out_dir / f'{sid}.png'
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Remove old overflow pages (sheet_2.png etc.) before regenerating
    for old in out_png.parent.glob(f'{out_png.stem}_*.png'):
        old.unlink(missing_ok=True)

    if 'multi_final' in spec:
        finals = []
        for subname, extra in spec['multi_final']:
            sub_dir = job_raw / subname
            sub_dir.mkdir(parents=True, exist_ok=True)
            cmd = [*PY, EMU, rom, '--out', str(sub_dir), *extra]
            code = run_cmd(cmd, sub_dir / 'runner.log', timeout)
            if code:
                return code
            fpng = sub_dir / 'final.png'
            if not fpng.exists():
                return 2
            finals.append(str(fpng))
        scmd = [*PY, SHEET, *finals, '--div', '1', '--cols', str(spec.get('cols', 2)),
                '--max', str(spec.get('max_tiles', 6)), '--out', str(out_png)]
        if spec.get('crop'):
            scmd += ['--crop', spec['crop']]
        if spec.get('zoom'):
            scmd += ['--zoom', str(spec['zoom'])]
        return run_cmd(scmd, job_raw / 'sheet.log', 60)

    cmd = [*PY, EMU, rom, '--out', str(job_raw)]
    if spec.get('debugger'):
        cmd.append('--debugger')
    if spec.get('sav'):
        cmd += ['--sav', spec['sav']]
    if spec.get('scene'):
        cmd += ['--script', WARP, '--var', f"SCENE='{spec['scene']}'"]
    if spec.get('route'):
        cmd += ['--route-str', spec['route']]
    if spec.get('mash'):
        interval, key = spec['mash']
        cmd += ['--mash', str(interval), '--mash-key', key]
    cmd += ['--frames', str(spec['frames'])]
    if spec.get('shot_every'):
        cmd += ['--shot-every', str(spec['shot_every'])]

    code = run_cmd(cmd, job_raw / 'runner.log', timeout)
    if code:
        return code

    # Build contact sheet or zoomed single-frame shot
    if spec.get('shot_every'):
        scmd = [*PY, SHEET, str(job_raw), '--div', str(spec.get('div', 1)),
                '--cols', str(spec.get('cols', 2)), '--max', str(spec.get('max_tiles', 8)),
                '--out', str(out_png)]
        if spec.get('from_f') is not None:
            scmd += ['--from', str(spec['from_f'])]
        if spec.get('changed') is not None:
            scmd += ['--changed', str(spec['changed'])]
        if spec.get('crop'):
            scmd += ['--crop', spec['crop']]
        if spec.get('zoom'):
            scmd += ['--zoom', str(spec['zoom'])]
        rc = run_cmd(scmd, job_raw / 'sheet.log', 60)
        if rc or not out_png.exists():
            # Fallback to final.png if --changed filtered all frames
            fpng = job_raw / 'final.png'
            if fpng.exists():
                scmd2 = [*PY, SHEET, str(fpng), '--div', '1', '--zoom', str(spec.get('zoom', 2)), '--out', str(out_png)]
                if spec.get('crop'):
                    scmd2 += ['--crop', spec['crop']]
                return run_cmd(scmd2, job_raw / 'sheet_fb.log', 60)
            return rc or 2
        return 0
    else:
        fpng = job_raw / 'final.png'
        if not fpng.exists():
            return 2
        scmd = [*PY, SHEET, str(fpng), '--div', '1', '--zoom', str(spec.get('zoom', 2)), '--out', str(out_png)]
        if spec.get('crop'):
            scmd += ['--crop', spec['crop']]
        return run_cmd(scmd, job_raw / 'sheet.log', 60)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom', default='build/kojin_en.cue')
    ap.add_argument('--out', default='work/qa/tour')
    ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--jp', action='store_true', help='Japanese original reference tour')
    ap.add_argument('only', nargs='*', help='Optional sheet IDs (or group prefixes like gfx/ or dlg/)')
    a = ap.parse_args()

    is_jp = a.jp or 'Japan' in a.rom or 'tour_jp' in a.out
    specs = make_specs(is_jp=is_jp)
    names = list(specs.keys())
    if a.only:
        names = [n for n in names if any(n == p or n.startswith(p) for p in a.only)]
        if not names:
            sys.exit(f'no sheet ids matched {a.only}')

    out_dir = ROOT / a.out
    raw_dir = out_dir / '_raw'
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)

    # emu.py isolates memcard1 per run but shares tools/pcsx/memcard2.mcd; reset Slot 2 to a clean formatted card.
    mc1, mc2 = ROOT / 'tools/pcsx/memcard1.mcd', ROOT / 'tools/pcsx/memcard2.mcd'
    if mc1.is_file() and mc2.is_file():
        shutil.copy2(mc1, mc2)

    rom_bin = (ROOT / a.rom).with_suffix('.bin')
    rom_tag = f"{rom_bin.name}_{rom_bin.stat().st_size}_{rom_bin.stat().st_mtime_ns}"
    warp_sha = hashlib.sha1((ROOT / WARP).read_bytes()).hexdigest()[:10]
    tour_sha = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:10]

    def key_for(sid):
        h = hashlib.sha1(f'{rom_tag}|{warp_sha}|{tour_sha}|{sid}|{specs[sid]!r}'.encode()).hexdigest()[:14]
        return h

    def cost_for(sid):
        s = specs[sid]
        return s.get('frames', 7000)

    res = run_pool(
        names,
        lambda sid: run_sheet(sid, specs[sid], a.rom, out_dir, raw_dir),
        workers=a.jobs,
        key=key_for,
        marker=lambda sid: raw_dir / f"{sid.replace('/', '_')}.done",
        cost=cost_for,
    )
    ok = sum(v in ('ok', 'skipped') for v in res.values())
    bad = {k: v for k, v in res.items() if v not in ('ok', 'skipped')}
    print(f'{a.out}: {ok}/{len(res)} sheets ok ({sum(v == "skipped" for v in res.values())} skipped)')
    if bad:
        for k, v in sorted(bad.items()):
            print(f'  FAIL {k}: {v}')
        return 1
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    sys.exit(main())

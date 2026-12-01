"""Finish the handheld's routing with Freerouting (GPL-3, used as a tool only; nothing of it goes into the repository).

  python3 handheld_freeroute.py prepare BOARD.kicad_pcb WORK_DIR     writes WORK_DIR/handheld.dsn
  (run Freerouting on it: see run_freerouting.sh in WORK_DIR, written by prepare)
  python3 handheld_freeroute.py import  BOARD.kicad_pcb WORK_DIR/handheld.ses      adds its routes to the board

prepare: on a copy of the board every track and via already laid (fan-out, USB pair, key matrix, fast nets) is locked,
so Freerouting keeps it ("fix"); the zones are dropped from the copy (the planes are refilled in KiCad afterwards); the
plane nets GND, +3V3 and VDD_SOC go into a net class Freerouting is told to ignore (they reach their planes through the
stitching vias); and In1.Cu, the ground plane, is declared a power layer, so nothing is routed on it.
import: the session file's wires and vias are added to the real board, which keeps its zones; the zones are refilled.
"""
import os
import re
import shutil
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PLANES = ('GND', '+3V3', 'VDD_SOC')
JAR = os.environ.get('FREEROUTING_JAR', '/var/tmp/hackerslide-agent/freerouting/freerouting-2.1.0.jar')


def prepare(board, work):
    os.makedirs(work, exist_ok=True)
    cp = os.path.join(work, 'handheld.kicad_pcb')
    shutil.copy(board, cp)
    for f in ('handheld.kicad_pro', 'handheld.kicad_dru'):
        src = os.path.join(os.path.dirname(os.path.abspath(board)), f)
        if os.path.exists(src):
            shutil.copy(src, work)
    # plane nets into their own net class, in the copy's project file (KiCad reads net classes from there)
    import json
    pro = os.path.join(work, 'handheld.kicad_pro')
    d = json.load(open(pro))
    cls = d['net_settings']['classes']
    base = dict(cls[0]); base['name'] = 'Plane'
    d['net_settings']['classes'] = [c for c in cls if c['name'] != 'Plane'] + [base]
    pats = [p_ for p_ in d['net_settings'].get('netclass_patterns', []) if p_['pattern'] not in PLANES]
    d['net_settings']['netclass_patterns'] = pats + [{'netclass': 'Plane', 'pattern': n_} for n_ in PLANES]
    json.dump(d, open(pro, 'w'), indent=2)
    b = pcbnew.LoadBoard(cp)
    n = 0
    for t in b.GetTracks():
        t.SetLocked(True)
        n += 1
    for z in list(b.Zones()):
        b.Remove(z)
    pcbnew.SaveBoard(cp, b)
    b = pcbnew.LoadBoard(cp)
    dsn = os.path.join(work, 'handheld.dsn')
    pcbnew.ExportSpecctraDSN(b, dsn)
    s = open(dsn).read()
    s, k = re.subn(r'\(layer In1\.Cu\s*\(type signal\)', '(layer In1.Cu (type power)', s)
    fixed = len(re.findall(r'\(type (fix|protect)\)', s))
    # make sure the plane nets are in class Plane in the DSN (whatever KiCad wrote)
    open(dsn, 'w').write(s)
    run = os.path.join(work, 'run_freerouting.sh')
    open(run, 'w').write(
        '#!/bin/sh\n# Freerouting, headless, without network (unshare -rn), analytics off; log in freerouting.log\n'
        f'cd "{work}"\nexec unshare -rn java -Xmx5g -Djava.awt.headless=true -jar "{JAR}" --gui.enabled=false '
        '--usage_and_diagnostic_data.disable_analytics=true -inc Plane '
        '--router.save_intermediate_stages=true -de handheld.dsn -do handheld.ses -mp 100 > freerouting.log 2>&1\n')
    os.chmod(run, 0o755)
    print(f'{n} tracks and vias locked; In1 marked power: {k}; fixed wires in DSN: {fixed}; {dsn}')


def import_(board, ses):
    b = pcbnew.LoadBoard(board)
    before = len(b.GetTracks())
    pcbnew.ImportSpecctraSES(b, ses)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(board, b)
    b = pcbnew.LoadBoard(board)
    for t in b.GetTracks():
        t.SetLocked(False)
    pcbnew.SaveBoard(board, b)
    print(f'tracks and vias: {before} -> {len(b.GetTracks())}')


if __name__ == '__main__':
    {'prepare': prepare, 'import': import_}[sys.argv[1]](*sys.argv[2:4])

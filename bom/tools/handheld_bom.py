"""Hamnix handheld bill of materials, from the schematic's netlist, with stock and price read live from JLCPCB.

  python3 bom/tools/handheld_bom.py            writes bom/handheld/handheld-bom.csv

Reads hardware/handheld/netlist.json (written by hardware/scripts/handheld_design.py): every fitted part that is in the BOM,
grouped by its LCSC code.  For each code it asks JLCPCB's parts interface (the one make_bom.py uses) for stock and the
quantity-1 price, today.  Parts JLCPCB does not stock in useful numbers, and the parts that are not on the board (panel,
cell, speaker, printed parts), come from OFF_BOARD / DIGIKEY below with the date they were read (phase 1 survey).
Nothing is ordered or quoted.
"""
import csv
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
from make_bom import jlc, price_at  # noqa: E402

TODAY = datetime.date.today().isoformat()
# board parts bought outside JLCPCB's shelf: LCSC code -> (supplier, part, unit USD, stock, date, url, note)
DIGIKEY = {'C3216699': ('DigiKey', 'MIMXRT1062DVJ6B', 14.55, 468, '2026-11-29',
                        'https://www.digikey.com/en/products/result?keywords=MIMXRT1062DVJ6B',
                        'JLCPCB has 1: consign it or use JLCPCB global sourcing')}
OFF_BOARD = [
    # ref, function, qty, maker, MPN, supplier, supplier part, USD, stock, date, url, note
    ('DS1', 'Display 3.5in IPS 320x480 ST7796U with capacitive touch (ST1633i)', 1, 'Displaytech', 'DT035CTFT-IPS-SHB-PTS', 'DigiKey',
     'DT035CTFT-IPS-SHB-PTS', 52.71, 141, '2026-11-29', 'https://www.digikey.com/en/products/result?keywords=DT035CTFT',
     'plugs into J4; the 40-pin FPC connector is PROVISIONAL until the outline drawing is read'),
    ('BT1', 'LiPo 1S 1200 mAh 66.0 x 51.5 x 3.3 mm with PCM, 2 wires 70 mm', 1, 'Jauch', 'LP305166JH+PCM+2 WIRES 70MM', 'DigiKey',
     'LP305166JH+PCM+2 WIRES 70MM', 11.02, 311, '2026-11-29', 'https://www.digikey.com/en/products/result?keywords=LP305166JH',
     'crimp a JST ACH housing ACHR-02V-S onto the wires: pin 1 +, pin 2 -'),
    ('BT1-P', 'Cell plug housing, JST ACH 2 positions (mates J2)', 1, 'JST', 'ACHR-02V-S', 'JLCPCB', 'C398510', 0.0978, 8554, '2026-11-29',
     'https://jlcpcb.com/partdetail/C398510', 'hand-crimped onto the cell wires'),
    ('BT1-C', 'Crimp contacts for ACHR, 28-30 AWG', 2, 'JST', 'SACH-003G-P0.2', 'JLCPCB', 'C567010', 0.0457, 32466, '2026-11-29',
     'https://jlcpcb.com/partdetail/C567010', 'check the Jauch wire gauge (not given in its data sheet); ACH carries 2 A'),
    ('LS1', 'Speaker 8 ohm 0.7 W 15 x 11 x 3.2 mm, wire leads', 1, 'PUI Audio', 'AS01508AO-WP-R', 'DigiKey', 'AS01508AO-WP-R', 4.19, 63,
     '2026-11-29', 'https://www.digikey.com/en/products/result?keywords=AS01508AO-WP-R', 'wires to the pads J6'),
    ('-', 'PCB 4 layers 0.8 mm, 59.6 x 55.8 mm, JLCPCB stack-up with 3313 prepreg (USB pair 90 ohm)', 1, 'JLCPCB', '', 'JLCPCB', '',
     None, None, '', '', 'not quoted (no quote requested); parts on both sides'),
    ('-', 'Back shell, front plate, power button (printed)', 1, '', '', '', '', None, None, '', '',
     'mechanical/handheld/step; FDM or resin'),
    ('-', 'Key sheet with 37 plunger caps (printed; caps PLA/resin, sheet TPU 95A)', 1, '', '', '', '', None, None, '', '', 'mechanical/handheld/step/membrane.step + keycaps.step'),
]


def main():
    nl = json.load(open(os.path.join(ROOT, 'hardware', 'handheld', 'netlist.json')))
    groups = {}
    for c in nl['components']:
        if c['dnp'] or not c.get('in_bom', True):
            continue
        f = c['fields']
        key = f.get('LCSC') or f.get('MPN') or c['value']
        g = groups.setdefault(key, dict(refs=[], value=c['value'], mpn=f.get('MPN', ''), maker=f.get('Manufacturer', ''),
                                         fp=c['footprint'].split(':')[-1], descr=f.get('Description', '')))
        g['refs'].append(c['ref'])
    rows = []
    for code, g in sorted(groups.items(), key=lambda kv: (kv[1]['refs'][0][0], -len(kv[1]['refs']))):
        n = len(g['refs'])
        if code in DIGIKEY:
            sup, part, price, stock, date, url, note = DIGIKEY[code]
            stock_s = f'{stock} (JLCPCB: see note)'
        else:
            c = None
            for _ in range(3):
                try:
                    c = jlc(code)
                    break
                except Exception:
                    time.sleep(2)
            time.sleep(0.3)
            sup, part, url, date = 'JLCPCB', code, f'https://jlcpcb.com/partdetail/{code}', TODAY
            price = price_at(c, n) if c else None
            stock_s = str(c['stockCount']) if c else 'not found'
            note = ('' if not c else ('basic' if c.get('componentLibraryType') == 'base' else 'extended'))
            if c and c['stockCount'] < n * 5:
                note += '; LOW STOCK'
        refs = ' '.join(sorted(g['refs'], key=lambda r: (r.rstrip('0123456789'), int(''.join(ch for ch in r if ch.isdigit()) or 0))))
        rows.append([refs, g['value'] + (f' ({g["descr"]})' if g['descr'] else ''), n, g['maker'], g['mpn'], g['fp'], sup, part,
                     price, stock_s, date, url, note])
    for o in OFF_BOARD:
        ref, fn, qty, mk, mpn, sup, part, price, stock, date, url, note = o
        rows.append([ref, fn, qty, mk, mpn, '', sup, part, price, '' if stock is None else stock, date, url, note])
    out = os.path.join(ROOT, 'bom', 'handheld', 'handheld-bom.csv')
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['refdes', 'part', 'qty', 'maker', 'maker_part_number', 'footprint', 'supplier', 'supplier_part', 'unit_price_usd',
                    'stock_seen', 'date_seen', 'url', 'note'])
        w.writerows(rows)
    total = sum((r[8] or 0) * r[2] for r in rows)
    low = [r[0] for r in rows if 'LOW' in r[12] or r[9] == 'not found']
    print(f'{len(rows)} lines, {sum(r[2] for r in rows if r[6] == "JLCPCB")} JLCPCB parts; parts total about ${total:.2f}; '
          f'low or missing: {low}')


if __name__ == '__main__':
    main()

"""Library items for the Hamnix handheld (called from mklib.py, which writes hardware/lib).

Every item is drawn here from the dimensions in a public document, cited at each function; no vendor CAD file is copied.
Sources are listed in hardware/lib/SOURCES.md.
"""
import csv
import os

from kigen import uid

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = 'ABCDEFGHJKLMNP'


def rt1062_symbol(multi_symbol):
    """NXP i.MX RT1062 in the 196 MAPBGA 12 x 12 mm package, from hardware/handheld/data/ballmap.csv (IMXRT1060CEC
    Rev. 4, Tables 85 and 86; made by handheld_data.py)."""
    rows = list(csv.DictReader(open(os.path.join(HERE, '..', 'handheld', 'data', 'ballmap.csv'))))
    assert len(rows) == 196
    def key(r):
        n = r['name']
        return (n.rstrip('0123456789'), int(n[-2:]) if n[-2:].isdigit() else 0, r['ball'])
    out_sup = {'VDD_HIGH_CAP', 'VDD_SNVS_CAP', 'VDD_USB_CAP', 'NVCC_PLL'}
    passive = {'DCDC_LP', 'DCDC_SENSE', 'GPANAIO', 'VDD_SOC_IN'}
    def et(r):
        n = r['name']
        if r['kind'] == 'ground':
            return 'power_in'
        if r['kind'] == 'supply':
            return 'power_out' if n in out_sup else 'passive' if n in passive else 'input' if n == 'DCDC_PSWITCH' else 'power_in'
        if n.startswith('GPIO_'):
            return 'bidirectional'
        return {'POR_B': 'input', 'ONOFF': 'input', 'TEST_MODE': 'input', 'PMIC_ON_REQ': 'output',
                'PMIC_STBY_REQ': 'output', 'WAKEUP': 'bidirectional'}.get(n, 'passive')
    pick = lambda f: [(r['ball'], r['name'], et(r)) for r in sorted((r for r in rows if f(r)), key=key)]
    sup = pick(lambda r: r['kind'] == 'supply')
    gnd = pick(lambda r: r['kind'] == 'ground')
    emc = pick(lambda r: r['name'].startswith('GPIO_EMC'))
    ad = pick(lambda r: r['name'].startswith('GPIO_AD'))
    b = pick(lambda r: r['name'].startswith(('GPIO_B0', 'GPIO_B1')))
    sd = pick(lambda r: r['name'].startswith('GPIO_SD'))
    misc = pick(lambda r: r['kind'] == 'signal' and not r['name'].startswith('GPIO_'))
    units = [(sup, gnd), (emc[:21], emc[21:]), (ad[:16], ad[16:]), (b[:16], b[16:]), (sd, misc)]
    assert sum(len(l) + len(r) for l, r in units) == 196
    return multi_symbol('MIMXRT1062_MAPBGA196', units, descr='NXP i.MX RT1061/RT1062, 196 MAPBGA 12 x 12 mm, 0.8 mm pitch',
                        footprint='hackerslide:NXP_MAPBGA-196_12x12mm_Layout14x14_P0.8mm')


def mapbga196(fp_text, rect):
    # IMXRT1060CEC Rev.4 Figure 54 (SOT1968-1): 14 x 14 balls, 0.8 mm pitch, 12 x 12 mm body, balls 0.38-0.48 mm.
    # Lands 0.40 mm, solder-mask defined by the board's default expansion; ball A1 at top left (pin-1 corner).
    name = 'NXP_MAPBGA-196_12x12mm_Layout14x14_P0.8mm'
    body = ''
    for i, r in enumerate(ROWS):
        for c in range(1, 15):
            x, y = -5.2 + 0.8 * (c - 1), -5.2 + 0.8 * i
            body += (f'\t(pad "{r}{c}" smd circle (at {x:.2f} {y:.2f}) (size 0.4 0.4) (layers "F.Cu" "F.Paste" "F.Mask") '
                     f'(uuid "{uid(name, r, c)}"))\n')
    body += rect('F.Fab', -6, -6, 6, 6, w=0.1, tag=name)
    body += rect('F.CrtYd', -6.5, -6.5, 6.5, 6.5, tag=name)
    body += rect('F.SilkS', -6.15, -6.15, 6.15, 6.15, w=0.12, tag=name + 's')
    body += f'\t(fp_circle (center -6.6 -6.6) (end -6.45 -6.6) (stroke (width 0.25) (type solid)) (fill none) (layer "F.SilkS") (uuid "{uid(name, "p1")}"))\n'
    return name, fp_text(name, 'NXP 196 MAPBGA (SOT1968-1), 12 x 12 mm, 0.8 mm pitch, 1.52 mm max. Source: IMXRT1060CEC Rev.4 Fig. 54.',
                         body, ref_y=-7.2, val_y=7.2)


def gt_tc066a(fp_text, rect):
    # G-Switch GT-TC066A-H0035-L1 drawing (JLCPCB C778137): body 3.7 x 3.7 x 0.35 mm, "P.C.B LAND DIMENSION": four lands
    # 0.9 x 0.6 mm (2.0 inner / 3.8 outer across, 2.75 centre to centre the other way).  The drawing joins terminals 1-2
    # and 3-4 but does not show which land is which, so only two DIAGONAL lands carry the key's nets: they are on
    # opposite contacts whichever way the terminals pair (rows or columns).  The other two lands are soldered for strength.
    name = 'SW_GSwitch_GT-TC066A_3.7x3.7mm'
    body = ''
    for num, x, y in (('1', -1.45, -1.375), ('', 1.45, -1.375), ('', -1.45, 1.375), ('2', 1.45, 1.375)):
        body += (f'\t(pad "{num}" smd rect (at {x} {y}) (size 0.9 0.6) (layers "F.Cu" "F.Paste" "F.Mask") '
                 f'(uuid "{uid(name, x, y)}"))\n')
    body += rect('F.Fab', -1.85, -1.85, 1.85, 1.85, w=0.1, tag=name)
    body += rect('F.CrtYd', -2.1, -2.0, 2.1, 2.0, tag=name)
    return name, fp_text(name, 'G-Switch GT-TC066A-H0035 tact switch, 3.7 x 3.7 x 0.35 mm, 160 gf. Lands from the maker drawing '
                               '(JLCPCB C778137); nets on two diagonal lands only (terminal pairing not shown in the drawing).',
                         body, ref_y=-2.6, val_y=2.6)


def hro_m14(fp_text, rect):
    # HRO TYPE-C-31-M-14 drawing (JLCPCB C223907, 2017-12-26), "PCB layout": a mid-mount receptacle sunk 1.10 mm into a cut-out
    # at the board edge.  Origin: the datum line through the rear shell legs; +Y toward the board edge, which is 6.43 mm away.
    # Shell legs (oval plated slots) at x = +-5.575 (11.15 apart), y = 0 and y = 4.68; lands 1.0 x 1.65.  Contact lands
    # 0.65-1.75 mm behind the datum (so 1.1 long, centre y = -1.2), 0.5 mm pitch, standard USB-C 16-pin order (as the
    # M-12 drawing and KiCad's M-12 footprint).  Cut-out (Dwgs.User, cut by the board script): 9.2 x 5.9 mm at the edge.
    # TODO(verify): the drawing is a small raster; read the land widths and the cut-out again from a sample.
    name = 'USB_C_Receptacle_HRO_TYPE-C-31-M-14_MidMount'
    body = ''
    sig = [('A1', -3.25, 0.6), ('B12', -3.25, 0.6), ('A4', -2.45, 0.6), ('B9', -2.45, 0.6), ('B8', -1.75, 0.3),
           ('A5', -1.25, 0.3), ('B7', -0.75, 0.3), ('A6', -0.25, 0.3), ('A7', 0.25, 0.3), ('B6', 0.75, 0.3),
           ('A8', 1.25, 0.3), ('B5', 1.75, 0.3), ('A9', 2.45, 0.6), ('B4', 2.45, 0.6), ('A12', 3.25, 0.6), ('B1', 3.25, 0.6)]
    for num, x, w in sig:
        body += (f'\t(pad "{num}" smd rect (at {x} -1.2) (size {w} 1.1) (layers "F.Cu" "F.Paste" "F.Mask") '
                 f'(uuid "{uid(name, num)}"))\n')
    for i, (x, y) in enumerate(((-5.575, 0), (5.575, 0), (-5.575, 4.68), (5.575, 4.68))):
        body += (f'\t(pad "S1" thru_hole oval (at {x} {y}) (size 1.0 1.65) (drill oval 0.6 1.25) (layers "*.Cu" "*.Mask") '
                 f'(uuid "{uid(name, "s", i)}"))\n')
    body += rect('Dwgs.User', -4.6, 0.53, 4.6, 6.43, w=0.1, tag=name + 'cut')
    body += rect('F.Fab', -4.47, -0.6, 4.47, 7.0, w=0.1, tag=name)
    body += rect('F.CrtYd', -6.3, -2.1, 6.3, 7.2, tag=name)
    return name, fp_text(name, 'HRO TYPE-C-31-M-14 USB-C 16P mid-mount (sunk 1.1 mm), 2.86 mm overall. Board edge at y = 6.43; '
                               'cut out the Dwgs.User rectangle. Source: HRO drawing (JLCPCB C223907). TODO(verify) with a sample.',
                         body, ref_y=-2.8, val_y=7.8)


def wire_pads(fp_text, rect):
    # two solder lands for a pair of wires (speaker): plain shapes, no source
    name = 'WirePads_1x02_P2.5mm'
    body = ''.join(f'\t(pad "{n}" smd roundrect (at {x} 0) (size 1.6 2.2) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.25) '
                   f'(uuid "{uid(name, n)}"))\n' for n, x in (('1', -1.25), ('2', 1.25)))
    body += rect('F.CrtYd', -2.3, -1.4, 2.3, 1.4, tag=name)
    return name, fp_text(name, 'Two solder lands, 2.5 mm apart, for wire leads', body, ref_y=-2, val_y=2)


def footprints(fp_text, rect, fh34):
    return [mapbga196(fp_text, rect), gt_tc066a(fp_text, rect), hro_m14(fp_text, rect), wire_pads(fp_text, rect), fh34(40)]

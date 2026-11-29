"""Hamnix handheld: ball map and pin mux tables of the NXP i.MX RT1062 (MIMXRT1062DVJ6B, 196 MAPBGA 12 x 12 mm, 0.8 mm).

  python3 -I handheld_data.py DS_TXT RM_TXT SDK_IOMUXC_H      (writes hardware/handheld/data/ballmap.csv, pinmux.csv)

The two CSV files are committed; this script only records how they were made, so it is not part of the normal build.
Sources (downloaded by the phase-1 survey to /var/tmp/hackerslide-agent/dl-handheld-nxp/ and dl-mcux-legacy-8a28976/,
text taken with pdftotext -layout; the PDFs are NXP's and are not committed):
  DS   IMXRT1060CEC Rev. 4 (04/2024), Table 85 (supplies) and Table 86 (functional contacts) of the 12 x 12 mm package
  RM   IMXRT1060RM Rev. 3 (07/2021), chapter 11 IOMUXC, the MUX_MODE field of every SW_MUX_CTL_PAD_<pad> register
  SDK  MCUXpresso SDK devices/MIMXRT1062/drivers/fsl_iomuxc.h (BSD-3-Clause), the IOMUXC_<pad>_<function> macros
Every pad's function list comes from the SDK header; each (pad, function, ALT) is then looked up in the RM table and the
result recorded in the column rm_check, so a function only one source knows is visible.
"""
import collections
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'handheld', 'data')
ROWS = 'ABCDEFGHJKLMNP'           # 14 rows, no I or O

# DS Table 85 (supplies, ground, sense and reference contacts), copied by hand from the text and checked by count below
SUPPLIES = {
    'DCDC_IN': 'L1 L2', 'DCDC_IN_Q': 'K4', 'DCDC_GND': 'N1 N2', 'DCDC_LP': 'M1 M2', 'DCDC_PSWITCH': 'K3', 'DCDC_SENSE': 'J5',
    'GPANAIO': 'N10', 'NGND_KEL0': 'K9', 'NVCC_EMC': 'E6 F5', 'NVCC_GPIO': 'E9 F10 J10', 'NVCC_PLL': 'P10', 'NVCC_SD0': 'J6',
    'NVCC_SD1': 'K5', 'VDDA_ADC_3P3': 'N14', 'VDD_HIGH_CAP': 'P8', 'VDD_HIGH_IN': 'P12', 'VDD_SNVS_CAP': 'M10',
    'VDD_SNVS_IN': 'M9', 'VDD_SOC_IN': 'F6 F7 F8 F9 G6 G9 H6 H9 J9', 'VDD_USB_CAP': 'K8',
    'VSS': 'A1 A14 B5 B10 E2 E13 G7 G8 H7 H8 J7 J8 K2 K13 L9 N5 N8 P1 P14'}
# names the text layout cut short in Table 86
FIX = {'PMIC_STBY_RE': 'PMIC_STBY_REQ', 'USB_OTG1_CHD': 'USB_OTG1_CHD_B', 'USB_OTG1_VBU': 'USB_OTG1_VBUS',
       'USB_OTG2_VBU': 'USB_OTG2_VBUS'}


def ring(ball):
    r, c = ROWS.index(ball[0]), int(ball[1:]) - 1
    return min(r, c, 13 - r, 13 - c) + 1


def balls_from_ds(txt):
    lines = txt.split('\n')
    a = next(i for i, l in enumerate(lines) if 'Table 86 shows an alpha-sorted list' in l)
    b = next(i for i, l in enumerate(lines) if i > a and '12 x 12 mm, 0.8 mm pitch, ball map' in l)
    out = {}
    for l in lines[a:b]:
        m = re.match(r'\s*([A-Z][A-Z0-9_]+)\s+([A-P]\d{1,2})\s+(\S+)\s+(.*)$', l)
        if not m:
            continue
        name = FIX.get(m.group(1), m.group(1))
        rest = m.group(4).split()
        grp = m.group(3).replace('VDD_SNVS_I', 'VDD_SNVS_IN') if m.group(3) != '—' else ''
        out[m.group(2)] = dict(name=name, kind='signal', group=grp, default=' '.join(rest[1:4]) if len(rest) > 3 else '')
    for name, bl in SUPPLIES.items():
        for x in bl.split():
            assert x not in out, x
            out[x] = dict(name=name, kind='ground' if name in ('VSS', 'DCDC_GND', 'NGND_KEL0') else 'supply', group='', default='')
    assert len(out) == 196, len(out)
    assert all(f'{r}{c}' in out for r in ROWS for c in range(1, 15))
    return out


def rm_triples(txt):
    """(pad, ALTk) -> {function} from the RM's register descriptions (chapter 11, SW_MUX_CTL_PAD_<pad>, field MUX_MODE:
    "ALT3 - Select mux mode: ALT3 mux port: SAI1_MCLK of instance: sai1"), a regular text unlike Table 10-1's columns."""
    trip, pad = {}, None
    for l in txt.split('\n'):
        m = re.match(r'\s*11\.\d+\.\d+\s+SW_MUX_CTL_PAD_(GPIO_[A-Z0-9_]+?_\d\d) SW MUX Control', l)
        if m:
            pad = m.group(1)
            continue
        if re.match(r'\s*11\.\d+\.\d+\s', l):
            pad = None
        m = re.search(r'(ALT\d) . Select mux mode: ALT\d mux port: (\S+) of instance', l)
        if m and pad:
            trip.setdefault((pad, m.group(1)), set()).add(m.group(2))
    return trip


def norm(name):
    """compare names the two sources spell differently: LPUART1_TX / LPUART1_TXD, FLEXPWM1_PWMX02 / FLEXPWM1_PWM2_X"""
    n = name.replace('_', '').replace('FLEXSPIA', 'FLEXSPIA').upper()
    n = re.sub(r'(TX|RX)D$', r'\1', n)
    n = re.sub(r'PWM(\d)X$', r'PWMX0\1', n)
    n = re.sub(r'PWM(\d)([AB])$', r'PWM\g<2>0\1', n)
    return n


def sdk_funcs(text):
    d = collections.defaultdict(dict)
    for m in re.finditer(r'#define IOMUXC_(GPIO_\w+?_\d\d)_(\w+) 0x\w+U, 0x(\w)U', text):
        if not m.group(1).startswith('GPIO_SPI_'):        # GPIO_SPI_B*: the RT1064's in-package flash, no balls
            d[m.group(1)][int(m.group(3), 16)] = m.group(2)
    return d


def main(ds, rm, sdk):
    balls = balls_from_ds(open(ds).read())
    trip = rm_triples(open(rm).read())
    funcs = sdk_funcs(open(sdk).read())
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'ballmap.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['ball', 'name', 'kind', 'power_group', 'ring', 'reset_default', 'source'])
        for r in ROWS:
            for c in range(1, 15):
                b = f'{r}{c}'
                x = balls[b]
                w.writerow([b, x['name'], x['kind'], x['group'], ring(b), x['default'],
                            'IMXRT1060CEC Rev.4 Table 86' if x['kind'] == 'signal' else 'IMXRT1060CEC Rev.4 Table 85'])
    pads = {x['name']: b for b, x in balls.items() if x['name'].startswith('GPIO_')}
    assert set(pads) == set(funcs), sorted(set(pads) ^ set(funcs))
    miss = 0
    with open(os.path.join(OUT, 'pinmux.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['pad', 'ball', 'ring'] + [f'ALT{i}' for i in range(10)] + ['rm_check', 'source'])
        for pad in sorted(pads, key=lambda p: (re.sub(r'\d\d$', '', p), p)):
            alts = funcs[pad]
            notfound = []
            for k, v in alts.items():
                rmn = trip.get((pad, f'ALT{k}'))
                if v.startswith('GPIO') or (rmn and any(norm(x) == norm(v) or norm(x).startswith(norm(v)) or norm(v).startswith(norm(x)) for x in rmn)):
                    continue
                notfound.append(f'ALT{k}:{v}' + (f'(RM:{"/".join(sorted(rmn))})' if rmn else ''))
            miss += len(notfound)
            w.writerow([pad, pads[pad], ring(pads[pad])] + [alts.get(i, '') for i in range(10)] +
                       ['all found' if not notfound else 'not in RM table: ' + ' '.join(notfound),
                        'fsl_iomuxc.h (MCUXpresso SDK, MIMXRT1062) checked against IMXRT1060RM Rev.3 chapter 11 SW_MUX_CTL_PAD registers'])
    print(len(balls), 'balls,', len(pads), 'pads;', miss, 'SDK functions without the same (pad, ALT) in the RM registers')


if __name__ == '__main__':
    main(*sys.argv[1:4])

"""Hamnix handheld main board: schematic source (every sheet, every net).

  python3 handheld_design.py ../handheld          writes the KiCad schematic, netlist.json and docs/handheld/pins.md

DRAFT, NOT BUILT.  Decisions: docs/decisions/0010-hamnix-handheld.md (David's choices).  Parts and stock:
docs/handheld/parts-survey.md.  The brain is an NXP i.MX RT1062 (MIMXRT1062DVJ6B, 196 MAPBGA 12 x 12 mm, 0.8 mm).  Its
ball map and pin mux are hardware/handheld/data/ballmap.csv and pinmux.csv (made by handheld_data.py from NXP's data sheet,
reference manual and SDK header); every pad function used below is checked against pinmux.csv when this script runs.

Power: USB-C -> BQ24074 (power path) -> VSYS; VSYS -> TPS63802 buck-boost -> +3V3 (enabled by the RT1062's PMIC_ON_REQ);
VSYS -> TPS7A0230 -> VDD_SNVS_IN (3.0 V, always on); the RT1062 makes its own core voltage (internal DC-DC, L1).
"""
import csv
import os
import sys

import handheld_layout as HL_LANDSCAPE
import handheld_portrait_layout as HL_PORTRAIT
from kigen import Design
from parts import C, CAP, R, RES, TP, TVS, fields

# test pads left out of the 6-layer board (2026-12-03) because their net already has another probe point; the board
# could not route them (each listed with that probe point in docs/handheld/README.md)
DROPPED_TPS = {'TP8'}        # BOOT_MODE1: R82's pad and the RECOVERY key SW62

HERE = os.path.dirname(os.path.abspath(__file__))
# which layout the build makes: 'portrait' (David's choice, 2026-11-29) or 'landscape' (the first layout, kept for reference)
VARIANT = os.environ.get('HH_VARIANT', 'portrait')
HL = HL_PORTRAIT if VARIANT == 'portrait' else HL_LANDSCAPE
LOW = VARIANT == 'portrait'       # portrait: every part under the board at most 2.4 mm high
DATA = os.path.join(HERE, '..', 'handheld', 'data')
DOCS = os.path.join(HERE, '..', '..', 'docs', 'handheld')
BALLS = list(csv.DictReader(open(os.path.join(DATA, 'ballmap.csv'))))
MUX = {r['pad']: r for r in csv.DictReader(open(os.path.join(DATA, 'pinmux.csv')))}
BY_NAME = {}
for _r in BALLS:
    BY_NAME.setdefault(_r['name'], []).append(_r['ball'])

# parts the catalogue lacked (JLCPCB codes; stock read 2026-11-29 through JLCPCB's parts interface, recorded in the BOM)
RES.update({'1.5k': ('C25867', '0402WGF1501TCE'), '2.2M': ('C11490', '0402WGF2204TCE'), '3.3': ('C270612', '0402WGF330KTCE'),
            '511k': ('C64042', '0402WGF5113TCE'), '91k': ('C4147', '0402WGF9102TCE')})
C0402 = 'Capacitor_SMD:C_0402_1005Metric'
CAP.update({'10p': ('C1545', '0402CG100J500NT', C0402), '220n': ('C16772', 'CL05B224KO5NNNC', C0402),
            '1n': ('C53547', '0402CG102J500NT', C0402),
            '22u/0603': ('C59461', 'CL10A226MQ8NRNC', 'Capacitor_SMD:C_0603_1608Metric')})

U = {}          # ball -> net
PINS = []       # (net, pad, ball, function, alt, note) for docs/handheld/pins.md


def pad(name, net):
    """Connect every ball called `name` (a supply such as VDD_SOC_IN, or a dedicated pin such as POR_B) to `net`."""
    for b in BY_NAME[name]:
        assert b not in U, (name, b, U[b], net)
        U[b] = net


def io(padname, func, net, note=''):
    """Connect GPIO pad `padname` to `net`, used as `func`: a function from the pad's ALT list (pinmux.csv) or 'GPIO'."""
    m = MUX['GPIO_' + padname]
    alts = {f'ALT{i}': m[f'ALT{i}'] for i in range(10) if m[f'ALT{i}']}
    if func == 'GPIO':
        alt = 'ALT5'
        func = alts['ALT5']
        assert func.startswith('GPIO'), (padname, func)
    else:
        hits = [a for a, f in alts.items() if f == func]
        assert hits, f'{padname} has no function {func}: {alts}'
        alt = hits[0]
    pad('GPIO_' + padname, net)
    PINS.append((net, 'GPIO_' + padname, m['ball'], func, alt, note))


def dedicated(name, net, note=''):
    pad(name, net)
    for b in BY_NAME[name]:
        PINS.append((net, name, b, name, '-', note))


def build():
    d = Design('handheld', 'Hamnix handheld main board', comments=[
        'Rev 0.1 DRAFT, not built. NXP i.MX RT1062, 16 MB PSRAM, 16 MB NOR, ST7796U touch panel, ' + f'{len(HL.keys())} keys ({VARIANT}), ESP32-C6 (off by default).',
        'Pad functions checked against hardware/handheld/data/pinmux.csv (NXP IMXRT1060RM rev 3 and MCUXpresso SDK). Pin table: docs/handheld/pins.md.'])

    # ================================================================================ brain: supplies
    p = d.sheet('mcu_power', 'Brain: supplies, core converter and decoupling', paper='A2', notes=[
        'Follows NXP MIMXRT105060HDUG rev 0/4 (hardware development guide) tables 1-3 and the data sheet IMXRT1060CEC rev 4.',
        'All pad banks at 3.3 V: NVCC_GPIO, NVCC_EMC (PSRAM is a 3.3 V part), NVCC_SD0 (NOR flash), NVCC_SD1 (microSD).',
        'Core: internal DC-DC from DCDC_IN (+3V3) through L1 (4.7 uH, HDG: 4.7-10 uH, > 1 A, < 0.2 ohm) to VDD_SOC, sensed at',
        '    DCDC_SENSE and fed to the nine VDD_SOC_IN balls. Bulk on VDD_SOC about 33 uF in all (HDG figure 3 text).',
        'DCDC_PSWITCH must rise >= 1 ms after DCDC_IN is stable (HDG table 3): R1 22k x C1 100n, time constant 2.2 ms.',
        'VDD_SNVS_IN: 3.0 V always-on LDO from VSYS (power sheet), up before +3V3 because +3V3 waits for PMIC_ON_REQ (HDG table 3).',
        'Decoupling: HDG table 2 minimum quantities, 0402 for 0.22 and 4.7 uF, 0603 for 22 uF. Place them on the balls named.',
        'NVCC_PLL and VDD_USB_CAP are on-chip LDO outputs that HDG table 2 does not list: 0.22 uF + 1 uF each (the i.MX family',
        '    practice), TODO(verify) against NXP\'s MIMXRT1060-EVK schematic, which could not be read automatically.',
        'GPANAIO: no connect (HDG table 10). NGND_KEL0 and DCDC_GND to GND. TEST_MODE to GND (HDG: float or GND).',
        'USB_OTG2 and USB_OTG1_CHD_B are not used: left unconnected (HDG rev 4: "recommended not to connect" unused USB pads).',
        'CCM_CLK1_P/N unused: unconnected (HDG table 4).'])
    for n in ('DCDC_IN', 'DCDC_IN_Q', 'VDD_HIGH_IN', 'NVCC_GPIO', 'NVCC_EMC', 'NVCC_SD0', 'NVCC_SD1', 'VDDA_ADC_3P3'):
        pad(n, '+3V3')
    pad('VDD_SOC_IN', 'VDD_SOC'); pad('DCDC_SENSE', 'VDD_SOC'); pad('DCDC_LP', 'DCDC_LP')
    pad('DCDC_PSWITCH', 'DCDC_PSWITCH'); pad('VDD_SNVS_IN', 'VDD_SNVS_IN')
    pad('VDD_HIGH_CAP', 'VDD_HIGH_CAP'); pad('VDD_SNVS_CAP', 'VDD_SNVS_CAP'); pad('VDD_USB_CAP', 'VDD_USB_CAP')
    pad('NVCC_PLL', 'NVCC_PLL')
    for n in ('VSS', 'DCDC_GND', 'NGND_KEL0'):
        pad(n, 'GND')
    p.add('L1', 'Device', 'L', '4.7uH', 'Inductor_SMD:L_Murata_DFE201610P', {'1': 'DCDC_LP', '2': 'VDD_SOC'},
          fields=fields('C3223763', 'DFE201612E-4R7M=P2', 'Murata', Description='4.7 uH, 2.0 x 1.6 x 1.2 mm; RT1062 core converter'))
    R(p, 'R1', '22k', '+3V3', 'DCDC_PSWITCH', note='PSWITCH delay, 2.2 ms time constant')
    C(p, 'C1', '100n', 'DCDC_PSWITCH')
    DEC = [('+3V3', ['220n', '220n', '220n', '4.7u', '22u/0603']),                    # DCDC_IN L1/L2, K4
           ('VDD_SOC', ['220n'] * 5 + ['4.7u', '22u/0603', '4.7u']),                  # VDD_SOC_IN F6-F9 ... (+ one more 4.7 for ~33 uF)
           ('+3V3', ['220n', '4.7u']),                                                # VDD_HIGH_IN P12
           ('VDD_HIGH_CAP', ['220n', '4.7u']),                                        # P8
           ('VDD_SNVS_IN', ['220n']),                                                 # M9
           ('VDD_SNVS_CAP', ['220n', '4.7u']),                                        # M10
           ('+3V3', ['220n', '1u']),                                                  # VDDA_ADC_3P3 N14
           ('+3V3', ['100n', '4.7u']), ('+3V3', ['100n', '4.7u']),                    # NVCC_SD0 J6, NVCC_SD1 K5
           ('+3V3', ['100n', '100n', '4.7u']),                                        # NVCC_EMC E6/F5
           ('+3V3', ['100n', '100n', '100n', '4.7u']),                                # NVCC_GPIO E9/F10/J10
           ('NVCC_PLL', ['220n', '1u']), ('VDD_USB_CAP', ['220n', '1u'])]
    n = 300
    for net, vals in DEC:
        for v in vals:
            C(p, f'C{n}', v, net)
            n += 1

    # ================================================================================ brain: clocks, reset, boot, debug
    k = d.sheet('mcu_core', 'Brain: clocks, reset, boot, debug', paper='A2', notes=[
        '24 MHz: NDK NX3225GA, CL 8 pF: 10 pF each side assumes about 3 pF of pad and pin. 2.2M from XTALI to GND (HDG table 4).',
        '32.768 kHz: Epson FC-135, CL 7 pF, 10 pF each side, no bias resistor (on chip, HDG table 4). MEASURE both on the first board.',
        'POR_B: U5 (TPS3840DL30, open drain, 3.0 V on +3V3, ~60 ms from C93) holds it low until +3V3 is good; RESET key SW61 on',
        '    its manual-reset input. POR_B has an internal 100k pull-up to the SNVS supply (HDG table 10), so no external one.',
        'Power key SW60: ONOFF (on-chip pull-up and debounce). Off: short press turns on; on: press = interrupt, 5 s = forced off.',
        'Boot (RM chapter 9): BOOT_MODE[1:0] = 10 internal boot, from the FlexSPI NOR because all BOOT_CFG pins read 0 (pulled',
        '    down here, BOOT_CFG1[7:4] = 0000). RECOVERY key SW62 pulls BOOT_MODE1 low: 00 = boot from fuses, which with BT_FUSE_SEL',
        '    unblown goes straight to the ROM serial downloader (USB HID 1FC9:0135 or LPUART1). NEVER BURN BT_FUSE_SEL OR ANY BOOT',
        '    FUSE: the recovery key depends on it. A blank or broken flash also falls into the downloader by itself (RM 9.3.5).',
        'BOOT_CFG pads GPIO_B0_04..15 are used only as outputs, or as key-row inputs that nothing drives during reset (keys are',
        '    scanned by driving the columns), each with a pull-down: 10k on the key rows, 100k on the outputs (HDG table 9).',
        'Debug: Tag-Connect TC2030 (no legs) with the Cortex pin order: 1 3V3, 2 SWDIO, 3 nRESET(POR_B), 4 SWCLK, 5 GND, 6 SWO.',
        '    JTAG_MOD 4.7k to GND (HDG table 5). Console LPUART1 on test pads (also the ROM\'s UART downloader port).',
        'Status LED D2 (green) on GPIO_AD_B0_00, charge LED on the power sheet: both on the top side, seen through the front.'])
    dedicated('XTALI', 'XTAL24_I'); dedicated('XTALO', 'XTAL24_O')
    dedicated('RTC_XTALI', 'XTAL32_I'); dedicated('RTC_XTALO', 'XTAL32_O')
    k.add('Y1', 'Device', 'Crystal_GND24', '24MHz', 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
          {'1': 'XTAL24_I', '3': 'XTAL24_O', '2': 'GND', '4': 'GND'},
          fields=fields('C156248', 'NX3225GA-24MHZ-STD-CRG-2', 'NDK', Description='24 MHz, CL 8 pF'))
    C(k, 'C80', '10p', 'XTAL24_I'); C(k, 'C81', '10p', 'XTAL24_O')
    R(k, 'R80', '2.2M', 'XTAL24_I', 'GND', note='XTALI bias, HDG table 4: close to ball P11')
    k.add('Y2', 'Device', 'Crystal', '32.768kHz', 'Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm', {'1': 'XTAL32_I', '2': 'XTAL32_O'},
          fields=fields('C48615', 'Q13FC13500002', 'Epson', Description='FC-135 32.768 kHz, CL 7 pF'))
    C(k, 'C82', '10p', 'XTAL32_I'); C(k, 'C83', '10p', 'XTAL32_O')
    dedicated('POR_B', 'POR_B', 'held low by U5 until +3V3 is good; RESET key; Tag-Connect nRESET')
    dedicated('ONOFF', 'ONOFF', 'power key SW60 to GND')
    dedicated('PMIC_ON_REQ', 'PMIC_ON_REQ', 'enables the 3.3 V converter U10 (high = on)')
    dedicated('PMIC_STBY_REQ', 'PMIC_STBY_REQ', 'test pad only')
    dedicated('WAKEUP', 'WAKEUP', 'test pad only (GPIO5_IO00, SNVS domain)')
    dedicated('TEST_MODE', 'GND', 'NXP: float or GND')
    dedicated('USB_OTG1_DP', 'USB_DP', 'USB-C data, 90 ohm pair'); dedicated('USB_OTG1_DN', 'USB_DM', 'USB-C data, 90 ohm pair')
    dedicated('USB_OTG1_VBUS', 'VBUS', 'USB-C VBUS (5 V tolerant input), 1 uF')
    k.add('U5', 'hackerslide', 'TPS3840DL', 'TPS3840DL30', 'Package_TO_SOT_SMD:SOT-23-5',
          {'1': 'POR_B', '2': '+3V3', '3': 'GND', '4': 'RESET_BTN_N', '5': 'POR_CT'},
          fields=fields('C2862542', 'TPS3840DL30DBVR', 'Texas Instruments', Description='POR_B supervisor, 3.0 V, open drain, MR input'))
    C(k, 'C93', '100n', 'POR_CT'); C(k, 'C94', '100n', '+3V3'); C(k, 'C95', '100n', 'POR_B')
    sw = lambda ref, val, a, b, note: k.add(ref, 'Switch', 'SW_Push', val, 'hackerslide:SW_GSwitch_GT-TC066A_3.7x3.7mm', {'1': a, '2': b},
                                            fields=fields('C778137', 'GT-TC066A-H0035-L1', 'G-Switch', Description=note))
    k.add('SW60', 'Switch', 'SW_Push', 'POWER', 'Button_Switch_SMD:SW_SPST_EVQP7C', {'1': 'ONOFF', '2': 'GND'},
          fields=fields('C388883', 'EVQP7C01P', 'Panasonic', Description='side-actuated power key on the right edge'))
    sw('SW61', 'RESET', 'RESET_BTN_N', 'GND', 'pin-hole key in the back shell')
    sw('SW62', 'RECOVERY', 'BOOT_MODE1', 'GND', 'pin-hole key: hold while pressing RESET for the ROM serial downloader')
    io('AD_B0_04', 'SRC_BOOT_MODE00', 'BOOT_MODE0', 'boot strap, 10k to GND')
    io('AD_B0_05', 'SRC_BOOT_MODE01', 'BOOT_MODE1', 'boot strap, 10k to +3V3; RECOVERY key to GND (readable as GPIO1_IO05 later)')
    R(k, 'R81', '10k', 'BOOT_MODE0', 'GND')
    R(k, 'R82', '10k', 'BOOT_MODE1', '+3V3', note='logic 1 through 10k to NVCC_GPIO (HDG table 9)')
    io('AD_B0_06', 'JTAG_TMS', 'SWDIO', 'SWD data (Tag-Connect 2)')
    io('AD_B0_07', 'JTAG_TCK', 'SWCLK', 'SWD clock (Tag-Connect 4)')
    io('AD_B0_10', 'ARM_TRACE_SWO', 'SWO', 'SWO trace (Tag-Connect 6)')
    io('AD_B0_08', 'JTAG_MOD', 'JTAG_MOD', '4.7k to GND (HDG table 5)')
    R(k, 'R83', '4.7k', 'JTAG_MOD', 'GND')
    k.add('J3', 'Connector', 'Conn_ARM_SWD_TagConnect_TC2030-NL', 'SWD', 'Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical',
          {'1': '+3V3', '2': 'SWDIO', '3': 'POR_B', '4': 'SWCLK', '5': 'GND', '6': 'SWO'},
          fields={'Description': 'Tag-Connect TC2030-CTX-NL cable footprint: no part is fitted'}, in_bom=False)
    io('AD_B0_12', 'LPUART1_TX', 'UART1_TX', 'console; ROM serial downloader UART')
    io('AD_B0_13', 'LPUART1_RX', 'UART1_RX', 'console; ROM serial downloader UART')
    io('AD_B0_00', 'GPIO', 'LED_STATUS', 'status LED (high = on)')
    R(k, 'R84', '1k', 'LED_STATUS', 'LED_STATUS_A')
    k.add('D2', 'Device', 'LED', 'green', 'LED_SMD:LED_0603_1608Metric', {'2': 'LED_STATUS_A', '1': 'GND'},
          fields=fields('C12624', 'KT-0603G', 'Hubei KENTO', Description='status, top side'))
    for i, net in enumerate(('UART1_TX', 'UART1_RX', 'POR_B', 'PMIC_ON_REQ', 'PMIC_STBY_REQ', 'WAKEUP', 'ONOFF', 'BOOT_MODE1',
                             'VDD_SOC', 'VDD_SNVS_IN', 'DCDC_PSWITCH', 'SWDIO', 'SWCLK')):
        if f'TP{i + 1}' in DROPPED_TPS:
            continue
        TP(k, f'TP{i + 1}', net)

    # ================================================================================ memory
    m = d.sheet('memory', 'Boot NOR flash (FlexSPI) and 16 MB PSRAM (FlexSPI2)', paper='A3', notes=[
        'NOR: W25Q128JV (16 MB, 3.3 V, Q type: quad enable set at the factory) on FlexSPI port A, the ROM\'s primary pads',
        '    GPIO_SD_B1_06..11 (RM table 9-1). GPIO_SD_B1_05 (FLEXSPI_A_DQS) is left unconnected so the read strobe can loop back.',
        'PSRAM: two APS6404L (8 MB each) on FlexSPI2 port A, as the Teensy 4.1 places its PSRAM: GPIO_EMC_24 SS0 (U3), GPIO_EMC_22',
        '    SS1 (U4), EMC_25 SCLK, EMC_26..29 DATA0..3. 3.3 V parts: 109 MHz wrapped burst at 3.3 V (APS6404L data sheet rev 2.3).',
        'Route each bus short and length-matched (+-1 mm within a bus); chip selects pulled up so the parts stay deselected at reset.'])
    io('SD_B1_06', 'FLEXSPIA_SS0_B', 'FLASH_CS', 'NOR select')
    io('SD_B1_07', 'FLEXSPIA_SCLK', 'FLASH_SCK')
    io('SD_B1_08', 'FLEXSPIA_DATA00', 'FLASH_D0')
    io('SD_B1_09', 'FLEXSPIA_DATA01', 'FLASH_D1')
    io('SD_B1_10', 'FLEXSPIA_DATA02', 'FLASH_D2')
    io('SD_B1_11', 'FLEXSPIA_DATA03', 'FLASH_D3')
    m.add('U2', 'Memory_Flash', 'W25Q128JVP', 'W25Q128JVPIQ', 'Package_SON:WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm',
          {'1': 'FLASH_CS', '2': 'FLASH_D1', '3': 'FLASH_D2', '4': 'GND', '5': 'FLASH_D0', '6': 'FLASH_SCK', '7': 'FLASH_D3',
           '8': '+3V3', '9': 'GND'}, fields=fields('C190862', 'W25Q128JVPIQ', 'Winbond', Description='16 MB QSPI NOR, WSON-8 6 x 5, 0.8 mm'))
    R(m, 'R20', '10k', 'FLASH_CS', '+3V3'); C(m, 'C100', '100n', '+3V3'); C(m, 'C101', '1u', '+3V3')
    io('EMC_24', 'FLEXSPI2_A_SS0_B', 'PSRAM_CS0', 'PSRAM U3')
    io('EMC_22', 'FLEXSPI2_A_SS1_B', 'PSRAM_CS1', 'PSRAM U4')
    io('EMC_25', 'FLEXSPI2_A_SCLK', 'PSRAM_SCK')
    io('EMC_26', 'FLEXSPI2_A_DATA00', 'PSRAM_D0')
    io('EMC_27', 'FLEXSPI2_A_DATA01', 'PSRAM_D1')
    io('EMC_28', 'FLEXSPI2_A_DATA02', 'PSRAM_D2')
    io('EMC_29', 'FLEXSPI2_A_DATA03', 'PSRAM_D3')
    for i, ref in enumerate(('U3', 'U4')):
        m.add(ref, 'Memory_RAM', 'APS6404L-3SQRx-ZR', 'APS6404L-3SQR-ZR', 'Package_SON:Winbond_USON-8-1EP_3x2mm_P0.5mm_EP0.2x1.6mm',
              {'1': f'PSRAM_CS{i}', '2': 'PSRAM_D1', '3': 'PSRAM_D2', '4': 'GND', '5': 'PSRAM_D0', '6': 'PSRAM_SCK', '7': 'PSRAM_D3',
               '8': '+3V3', '9': 'GND'}, fields=fields('C3040877', 'APS6404L-3SQR-ZR', 'AP Memory', Description='8 MB QSPI PSRAM, USON-8 3 x 2'))
        R(m, f'R{21 + i}', '10k', f'PSRAM_CS{i}', '+3V3')
        C(m, f'C{102 + 2 * i}', '100n', '+3V3'); C(m, f'C{103 + 2 * i}', '1u', '+3V3')

    # ================================================================================ power
    pw = d.sheet('power', 'USB-C, charger with power path, battery, fuel gauge, 3.3 V, always-on 3.0 V', paper='A2', notes=[
        'USB-C (HRO TYPE-C-31-M-14, mid-mount, sunk 1.1 mm) as a USB 2.0 device and 5 V sink: 5.1k on CC1 and CC2.',
        'USB D+/D- go straight to the RT1062 USB1 PHY (its ROM downloader port) through U7 (ESD). Route as a 90 ohm pair.',
        'Charger U8 BQ24074 (TI SLUS810N): power path, the device runs from USB while the cell charges. ISET 2.2k: 890/2.2k = 405 mA',
        '    (the Jauch cell allows 0.5 C = 600 mA). ILIM 1.5k: 1550/1.5k = 1.03 A input limit, selected by EN2 = 1 (tied to VSYS so',
        '    the limit holds while +3V3 is off), EN1 = 0. CE low: always charges. TS: 10k fixed (the cell has no thermistor).',
        '    TMR and ITERM open: default safety timers and 10 % termination (table 7-1). CHG drives the red charge LED D3 directly.',
        'Cell: Jauch LP305166JH (1,200 mAh, 3.3 mm, PCM inside, two 70 mm wires) on a JST SH plug J2: pin 1 +, pin 2 -. CRIMP TO MATCH.',
        'Fuel gauge U9 MAX17048 (0x36) on I2C1, alert to GAUGE_ALRT_N.',
        '3.3 V: U10 TPS63802 buck-boost (holds 3.3 V down to an empty cell), 511k/91k = 3.31 V, enabled by PMIC_ON_REQ; 1M keeps',
        '    the enable low while the SNVS domain starts.',
        'Always-on: U11 TPS7A0230 (3.0 V, 25 nA) from VSYS feeds VDD_SNVS_IN only (RTC, ON/OFF logic).',
        'Measuring current (feasibility 2c): test pads on VBUS, VSYS, VBAT, +3V3 and both sides of the cell plug.'])
    pw.add('J1', 'Connector', 'USB_C_Receptacle_USB2.0_16P', 'TYPE-C-31-M-14', 'hackerslide:USB_C_Receptacle_HRO_TYPE-C-31-M-14_MidMount',
           {'A4': 'VBUS', 'A9': 'VBUS', 'B4': 'VBUS', 'B9': 'VBUS', 'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND',
            'S1': 'GND', 'A5': 'CC1', 'B5': 'CC2', 'A6': 'USB_DP', 'B6': 'USB_DP', 'A7': 'USB_DM', 'B7': 'USB_DM'},
           fields=fields('C223907', 'TYPE-C-31-M-14', 'Korean Hroparts', Description='USB-C 16P mid-mount, sunk 1.1 mm'))
    R(pw, 'R30', '5.1k', 'CC1', 'GND'); R(pw, 'R31', '5.1k', 'CC2', 'GND')
    pw.add('U7', 'Power_Protection', 'USBLC6-2P6', 'USBLC6-2P6', 'Package_TO_SOT_SMD:SOT-666',
           {'1': 'USB_DP', '6': 'USB_DP', '3': 'USB_DM', '4': 'USB_DM', '5': 'VBUS', '2': 'GND'},
           fields=fields('C15999', 'USBLC6-2P6', 'STMicroelectronics', Description='USB ESD'))
    pw.add('D4', 'Device', 'D_TVS', 'SMF6.0A', 'Diode_SMD:D_SOD-123F', {'1': 'VBUS', '2': 'GND'},
           fields=fields('C123790', 'SMF6.0A', 'MDD', Description='VBUS TVS, 6 V stand-off'))
    C(pw, 'C200', '1u', 'VBUS')       # USB_OTG1_VBUS, HDG table 2 (10 V)
    C(pw, 'C201', '4.7u/25V', 'VBUS')
    pw.add('U8', 'Battery_Management', 'BQ24074RGT', 'BQ24074RGTR', 'Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm',
           {'1': 'CHG_TS', '2': 'VBAT', '3': 'VBAT', '4': 'GND', '5': 'VSYS', '6': 'GND', '7': 'CHG_PG_N', '8': 'GND',
            '9': 'CHG_STAT_N', '10': 'VSYS', '11': 'VSYS', '12': 'CHG_ILIM', '13': 'VBUS', '16': 'CHG_ISET', '17': 'GND'},
           fields=fields('C54313', 'BQ24074RGTR', 'Texas Instruments', Description='1.5 A linear charger, power path'))
    R(pw, 'R32', '2.2k', 'CHG_ISET', 'GND', note='charge current 405 mA')
    R(pw, 'R33', '1.5k', 'CHG_ILIM', 'GND', note='input limit 1.03 A')
    R(pw, 'R34', '10k', 'CHG_TS', 'GND', note='TS: no thermistor in the pack')
    R(pw, 'R35', '100k', 'CHG_PG_N', '+3V3')
    R(pw, 'R36', '2.2k', 'VSYS', 'CHG_LED_A')
    pw.add('D3', 'Device', 'LED', 'red', 'LED_SMD:LED_0603_1608Metric', {'2': 'CHG_LED_A', '1': 'CHG_STAT_N'},
           fields=fields('C2286', 'KT-0603R', 'Hubei KENTO', Description='charging (driven by the charger itself), top side'))
    C(pw, 'C202', '10u', 'VSYS'); C(pw, 'C203', '10u', 'VBAT')
    if LOW:
        pw.add('J2', 'Connector_Generic_MountingPin', 'Conn_01x02_MountingPin', 'BATT', 'Connector_JST:JST_ACH_BM02B-ACHSS-GAN-ETF_1x02-1MP_P1.20mm_Vertical',
               {'1': 'VBAT', '2': 'GND', 'MP': 'GND'},
               fields=fields('C5118738', 'BM02B-ACHSS-GAN-ETF(LF)(SN)', 'JST', Description='cell plug, JST ACH 1.2 mm, 1.4 mm high, 2 A: 1 = +, 2 = -'))
    else:
        pw.add('J2', 'Connector_Generic_MountingPin', 'Conn_01x02_MountingPin', 'BATT', 'Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal',
               {'1': 'VBAT', '2': 'GND', 'MP': 'GND'},
               fields=fields('C160402', 'SM02B-SRSS-TB(LF)(SN)', 'JST', Description='cell plug: 1 = +, 2 = -'))
    pw.add('U9', 'hackerslide', 'MAX17048', 'MAX17048G+T10', 'Package_DFN_QFN:TDFN-8-1EP_2x2mm_P0.5mm_EP0.8x1.2mm',
           {'1': 'GND', '2': 'VBAT', '3': 'VBAT', '4': 'GND', '5': 'GAUGE_ALRT_N', '6': 'GND', '7': 'I2C1_SCL', '8': 'I2C1_SDA', '9': 'GND'},
           fields=fields('C2682616', 'MAX17048G+T10', 'Analog Devices / Maxim', Description='fuel gauge, address 0x36'))
    C(pw, 'C204', '100n', 'VBAT'); R(pw, 'R37', '100k', 'GAUGE_ALRT_N', '+3V3')
    pw.add('U10', 'hackerslide', 'TPS63802', 'TPS63802DLAR', 'hackerslide:Texas_DLA0010A_VSON-HR-10_3x2mm',
           {'10': 'VSYS', '1': 'PMIC_ON_REQ', '2': 'GND', '3': 'GND', '8': 'GND', '9': 'BB_L1', '7': 'BB_L2', '6': '+3V3',
            '4': 'BB_FB', '5': 'BB_PG'}, fields=fields('C2845237', 'TPS63802DLAR', 'Texas Instruments', Description='3.3 V, 2 A buck-boost, 11 uA'))
    pw.add('L2', 'Device', 'L', '0.47uH', 'Inductor_SMD:L_Murata_DFE201610P', {'1': 'BB_L1', '2': 'BB_L2'},
           fields=fields('C668312', 'DFE201612E-R47M=P2', 'Murata', Description='0.47 uH, 2.0 x 1.6 x 1.2 mm (TI table 10-2)'))
    R(pw, 'R38', '511k', '+3V3', 'BB_FB'); R(pw, 'R39', '91k', 'BB_FB', 'GND')
    R(pw, 'R40', '100k', 'BB_PG', '+3V3'); R(pw, 'R41', '1M', 'PMIC_ON_REQ', 'GND', note='enable defined while SNVS starts')
    C(pw, 'C205', '10u', 'VSYS'); C(pw, 'C206', '22u/0603', '+3V3'); C(pw, 'C207', '22u/0603', '+3V3')
    pw.add('U11', 'Regulator_Linear', 'AP2112K-1.8', 'TPS7A0230', 'Package_TO_SOT_SMD:SOT-23-5',
           {'1': 'VSYS', '2': 'GND', '3': 'VSYS', '5': 'VDD_SNVS_IN'},
           fields=fields('C3747031', 'TPS7A0230PDBVR', 'Texas Instruments', Description='3.0 V always on, 25 nA (SOT-23-5 version)'))
    C(pw, 'C208', '1u', 'VSYS'); C(pw, 'C209', '1u', 'VDD_SNVS_IN')
    for i, net in enumerate(('VBUS', 'VSYS', 'VBAT', '+3V3', 'BB_PG', 'CHG_PG_N', 'CHG_STAT_N', 'GND', 'GND')):
        TP(pw, f'TP{20 + i}', net)

    # ================================================================================ display
    dp = d.sheet('display', 'Display: ST7796U panel with ST1633i touch, backlight', paper='A3', notes=[
        'Panel Displaytech DT035CTFT-IPS-SHB-PTS. Pin table from its specification V1.1 (2025-07-11), section 2: 39 pins listed;',
        '    the FPC CONNECTOR J4 IS PROVISIONAL: Displaytech\'s outline drawing (pitch, contact side, length) is not published.',
        '    J4 pin k = panel pin k, pin 40 unused. Check against the drawing or a sample before ordering.',
        'SPI on LPSPI4 (GPIO_B0_00..03), 4-line with D/C. The panel brings out no TE pin. RGB pins 7-26 tied to GND (unused).',
        'Touch ST1633i on I2C1 (2.2k pull-ups here), interrupt and reset. Panel reset and touch reset come from BOOT_CFG pads with',
        '    100k pull-downs: both stay in reset until the firmware runs.',
        'Backlight: 6 white LEDs in series, 60 mA at 11.4-13.4 V (spec 3.3). U12 TPS61169: 204 mV / 3.3 ohm = 62 mA at full PWM;',
        '    dim with PWM (5-100 kHz) on CTRL from FlexPWM2 A2 (GPIO_B0_10). Off until the firmware drives it (100k pull-down).'])
    io('B0_00', 'LPSPI4_PCS0', 'LCD_CS_N', 'panel chip select')
    io('B0_01', 'LPSPI4_SDI', 'LCD_MISO', 'panel read-back')
    io('B0_02', 'LPSPI4_SDO', 'LCD_MOSI')
    io('B0_03', 'LPSPI4_SCK', 'LCD_SCK')
    io('B0_04', 'GPIO', 'LCD_DC', 'BOOT_CFG0: output only, 100k pull-down')
    io('B0_05', 'GPIO', 'LCD_RST_N', 'BOOT_CFG1: output only, 100k pull-down (panel held in reset)')
    io('B0_06', 'GPIO', 'TOUCH_RST_N', 'BOOT_CFG2: output only, 100k pull-down (touch held in reset)')
    io('B0_10', 'FLEXPWM2_PWMA02', 'BL_PWM', 'BOOT_CFG6: backlight PWM, 100k pull-down')
    io('B1_08', 'GPIO', 'TOUCH_INT_N', 'touch interrupt, 10k pull-up')
    io('AD_B1_00', 'LPI2C1_SCL', 'I2C1_SCL', 'touch 0x55, gauge 0x36, codec 0x10')
    io('AD_B1_01', 'LPI2C1_SDA', 'I2C1_SDA')
    J4 = {'1': 'LCD_RST_N', '2': 'LCD_CS_N', '3': 'LCD_DC', '4': 'LCD_SCK', '5': 'LCD_MOSI', '6': 'LCD_MISO',
          '27': '+3V3', '28': '+3V3', '29': 'GND', '30': 'GND', '31': 'TOUCH_RST_N', '32': 'TOUCH_INT_N', '33': 'I2C1_SDA',
          '34': 'I2C1_SCL', '35': '+3V3', '36': '+3V3', '38': 'LED_A', '39': 'LED_K', 'MP': 'GND'}
    for pn in range(7, 27):
        J4[str(pn)] = 'GND'
    dp.add('J4', 'Connector_Generic_MountingPin', 'Conn_01x40_MountingPin', 'FH34SRJ-40S-0.5SH',
           'hackerslide:Hirose_FH34SRJ-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal', J4,
           fields=fields('C506798', 'FH34SRJ-40S-0.5SH(50)', 'Hirose', Description='panel FPC, PROVISIONAL (outline drawing not published)'))
    C(dp, 'C40', '10u', '+3V3'); C(dp, 'C41', '100n', '+3V3'); C(dp, 'C42', '100n', '+3V3')
    R(dp, 'R42', '2.2k', 'I2C1_SCL', '+3V3'); R(dp, 'R43', '2.2k', 'I2C1_SDA', '+3V3')
    R(dp, 'R44', '10k', 'TOUCH_INT_N', '+3V3')
    dp.add('U12', 'hackerslide', 'TPS61169', 'TPS61169DCKR', 'Package_TO_SOT_SMD:SOT-353_SC-70-5',
           {'5': 'VSYS', '4': 'BL_PWM', '1': 'BL_SW', '3': 'LED_K', '2': 'GND'},
           fields=fields('C71045', 'TPS61169DCKR', 'Texas Instruments', Description='backlight boost'))
    if LOW:
        dp.add('L3', 'Device', 'L', '10uH', 'Inductor_SMD:L_Sunlord_SWPA3015S', {'1': 'VSYS', '2': 'BL_SW'},
               fields=fields('C45403', 'SWPA3015S100MT', 'Sunlord', Description='10 uH, Isat 0.77 A, 3 x 3 x 1.5 mm (peak about 0.5 A here)'))
    else:
        dp.add('L3', 'Device', 'L', '10uH', 'Inductor_SMD:L_Sunlord_SWPA4030S', {'1': 'VSYS', '2': 'BL_SW'},
               fields=fields('C38117', 'SWPA4030S100MT', 'Sunlord', Description='10 uH, Isat 1.95 A, 4 x 4 x 3 mm'))
    dp.add('D5', 'Device', 'D_Schottky', 'NSR0240H', 'Diode_SMD:D_SOD-323', {'2': 'BL_SW', '1': 'LED_A'},
           fields=fields('C152519', 'NSR0240HT1G', 'onsemi', Description='the diode the TPS61169 data sheet recommends'))
    C(dp, 'C43', '2.2u/50V', 'LED_A'); C(dp, 'C44', '4.7u', 'VSYS')
    R(dp, 'R45', '3.3', 'LED_K', 'GND', note='LED current 62 mA at full PWM')
    for i, net in enumerate(('LED_A', 'BL_PWM', 'TOUCH_INT_N', 'LCD_SCK')):
        TP(dp, f'TP{40 + i}', net)

    # ================================================================================ audio
    au = d.sheet('audio', 'Audio: speaker amplifier, headphone codec and jack, microphone', paper='A2', notes=[
        'One I2S bus, SAI1, as the Teensy 4.1 uses it: MCLK GPIO_AD_B1_09, BCLK = SAI1_RX_BCLK (AD_B1_11), LRCLK = SAI1_RX_SYNC',
        '    (AD_B1_10), TX data GPIO_B1_01 (transmitter run synchronous to the receiver clocks), RX data GPIO_B1_00.',
        'Speaker: U13 MAX98357A takes the I2S data and drives the 8 ohm speaker bridge-tied. A BTL class-D output cannot feed',
        '    headphones (neither output is ground), so the 3-pole jack has its own driver: U14 ES8316 (capless headphone outputs,',
        '    charge pump), on the same I2S data and I2C1 (0x10). Firmware mutes the amplifier (AMP_SD low) when a plug is in (HP_DET).',
        '    AMP_SD through 560k: high = (L+R)/2 mono, low = shutdown (MAX98357A table 5 with its internal 100k).',
        'ES8316 circuit as on the hack pad and the Linux design (Everest application circuit); DVDD/CPVDD 1.8 V from U15.',
        'Jack J5 PJ-3528S sunk in a notch at the right edge: 1 sleeve, 2/3 signals (which is tip: not stated; firmware can swap),',
        '    4-5 switch (polarity learned by firmware).',
        'Microphone MK1 ICS-43434 (I2S, LR = GND: left slot) on SAI1 RX; bottom port through a hole in the board, sound from the',
        '    front below the keys. Speaker LS1 (PUI AS01508AO-WP-R, wire leads) lies beside the cell under the panel: J6 pads.'])
    io('AD_B1_09', 'SAI1_MCLK', 'SAI_MCLK', 'codec master clock')
    io('AD_B1_11', 'SAI1_RX_BCLK', 'SAI_BCLK', 'bit clock (TX synchronous to RX)')
    io('AD_B1_10', 'SAI1_RX_SYNC', 'SAI_LRCK', 'frame clock')
    io('B1_01', 'SAI1_TX_DATA00', 'SAI_TXD', 'to amplifier and codec')
    io('B1_00', 'SAI1_RX_DATA00', 'SAI_RXD', 'from the microphone')
    io('B0_13', 'GPIO', 'AMP_SD', 'BOOT_CFG9: amplifier on/off, 100k pull-down')
    io('AD_B1_04', 'GPIO', 'HP_DET', 'headphone plug switch (also codec GPIO1)')
    au.add('U13', 'Audio', 'MAX98357A', 'MAX98357AETE+T', 'Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm',
           {'1': 'SAI_TXD', '3': 'GND', '4': 'AMP_SDMODE', '7': 'VSYS', '8': 'VSYS', '9': 'SPK_P', '10': 'SPK_N', '11': 'GND',
            '14': 'SAI_LRCK', '15': 'GND', '16': 'SAI_BCLK'},
           fields=fields('C910544', 'MAX98357AETE+T', 'Analog Devices / Maxim', Description='I2S class-D amplifier, 9 dB (GAIN open); exposed pad left unconnected (GND is on pins 3, 11, 15; 0.7 W needs no heat path)'))
    R(au, 'R50', '560k', 'AMP_SD', 'AMP_SDMODE', note='0.5 V on SD_MODE: (L+R)/2')
    C(au, 'C50', '10u', 'VSYS'); C(au, 'C51', '100n', 'VSYS')
    au.add('J6', 'Connector', 'Conn_01x02_Pin', 'SPEAKER', 'hackerslide:WirePads_1x02_P2.5mm', {'1': 'SPK_P', '2': 'SPK_N'},
           fields={'Description': 'wire pads for LS1 (PUI AS01508AO-WP-R)'}, in_bom=False)
    au.add('U15', 'Regulator_Linear', 'AP2112K-1.8', 'AP2112K-1.8TRG1', 'Package_TO_SOT_SMD:SOT-23-5',
           {'1': '+3V3', '2': 'GND', '3': '+3V3', '5': '+1V8A'},
           fields=fields('C176944', 'AP2112K-1.8TRG1', 'Diodes Incorporated', Description='1.8 V for the codec'))
    C(au, 'C52', '1u', '+3V3'); C(au, 'C53', '1u', '+1V8A')
    au.add('U14', 'hackerslide', 'ES8316', 'ES8316', 'Package_DFN_QFN:VQFN-32-1EP_4x4mm_P0.4mm_EP2.8x2.8mm',
           {'1': 'I2C1_SCL', '32': 'I2C1_SDA', '31': 'GND', '2': 'SAI_MCLK', '6': 'SAI_BCLK', '8': 'SAI_LRCK', '7': 'SAI_TXD',
            '10': 'HP_DET', '11': 'CODEC_GPIO2', '12': 'CODEC_GPIO3', '3': '+1V8A', '4': '+3V3', '22': 'AVDD_CODEC',
            '14': '+1V8A', '20': 'HP_L', '19': 'HP_R', '30': 'CODEC_LIN1', '29': 'CODEC_RIN1', '26': 'MICBIAS', '21': 'DACVREF',
            '24': 'ADCVREF', '25': 'VMID', '15': 'CPTOP', '16': 'CPBOT', '13': 'CPVSSP', '18': 'HPGND', '5': 'GND', '23': 'GND',
            '17': 'GND', '33': 'GND'}, fields=fields('C365735', 'ES8316', 'Everest Semiconductor', Description='headphone codec, 0x10'))
    R(au, 'R51', '0', '+3V3', 'AVDD_CODEC', note='a ferrite bead fits here if noise shows up')
    for i, net in enumerate(('+1V8A', '+3V3', 'AVDD_CODEC', '+1V8A')):
        C(au, f'C{54 + i}', '100n', net)
    C(au, 'C58', '10u', 'AVDD_CODEC'); C(au, 'C59', '1u', 'DACVREF'); C(au, 'C60', '1u', 'ADCVREF'); C(au, 'C61', '1u', 'VMID')
    C(au, 'C62', '1u', 'CPTOP', 'CPBOT'); C(au, 'C63', '4.7u', 'CPVSSP'); C(au, 'C64', '1u', 'MICBIAS')
    C(au, 'C65', '1u', 'CODEC_LIN1', 'HPGND'); C(au, 'C66', '1u', 'CODEC_RIN1', 'HPGND')
    R(au, 'R52', '33', 'HP_L', 'JACK_A'); R(au, 'R53', '33', 'HP_R', 'JACK_B')
    R(au, 'R54', '100k', 'HP_DET', '+3V3', note='jack switch to GND')
    R(au, 'R55', '100k', 'CODEC_GPIO2', 'GND'); R(au, 'R56', '100k', 'CODEC_GPIO3', 'GND')
    R(au, 'R57', '0', 'HPGND', 'GND', note='single join of the headphone ground, at the jack')
    au.add('J5', 'hackerslide', 'PJ-3528S', 'PJ-3528S', 'hackerslide:Jack_3.5mm_XKB_PJ-3528S_EdgeNotch',
           {'3': 'JACK_A', '2': 'JACK_B', '1': 'HPGND', '5': 'HP_DET', '4': 'GND'},
           fields=fields('C2764617', 'PJ-3528S', 'XKB Connection', Description='3-pole jack, sunk in a board-edge notch'))
    TVS(au, 'D6', 'JACK_A'); TVS(au, 'D7', 'JACK_B')
    au.add('MK1', 'Sensor_Audio', 'ICS-43434', 'ICS-43434', 'Sensor_Audio:InvenSense_ICS-43434-6_3.5x2.65mm',
           {'1': 'SAI_LRCK', '2': 'GND', '3': 'GND', '4': 'SAI_BCLK', '5': '+3V3', '6': 'SAI_RXD'},
           fields=fields('C5656610', 'ICS-43434', 'TDK InvenSense', Description='I2S microphone, left slot, bottom port'))
    C(au, 'C67', '100n', '+3V3')
    for i, net in enumerate(('SAI_BCLK', 'SAI_LRCK', 'SAI_TXD', 'SAI_RXD', 'HP_DET')):
        TP(au, f'TP{50 + i}', net)

    # ================================================================================ radio
    rf = d.sheet('radio', 'Network co-processor: ESP32-C6-MINI-1, off by default', paper='A3', notes=[
        'Wi-Fi 6 / Bluetooth LE co-processor (no classic Bluetooth, no HaLow on this board: decision 0010).',
        'Power: U17 TPS22917 load switch from +3V3, ON = ESP_PWR_EN (BOOT_CFG10 pad, 100k pull-down, and the switch\'s own smart',
        '    pull-down): the module is fully unpowered until the firmware turns it on. CT 1 nF: about 3 ms ramp (inrush ~40 mA). QOD open: slowest output fall.',
        'ESP_EN (CHIP_PU) from BOOT_CFG11 (100k pull-down) and ESP_BOOT (IO9 strap; low at EN rise = download mode) let the RT1062',
        '    reset the module and load its firmware through UART0 (LPUART2) with Espressif\'s ROM protocol. IO8 10k pull-up (strap).',
        'Data: LPSPI3 (GPIO_AD_B1_12..15) to the C6 SPI pins (IO6 CLK, IO7 MOSI, IO2 MISO, IO18 CS) with HANDSHAKE (IO3) and',
        '    DATA_READY (IO1), the line set ESP-Hosted uses; or the UART for ESP-AT. C6 USB (IO12/13) on test pads for bench work.',
        'FIRMWARE RULE: while ESP_PWR_EN is low, keep every line to the module low or high-impedance (no back-powering).',
        'Antenna: the module\'s PCB antenna at the board\'s bottom-left corner; KiCad\'s keep-out zone of the footprint applies.'])
    io('AD_B1_12', 'LPSPI3_PCS0', 'ESP_CS', 'to C6 IO18')
    io('AD_B1_13', 'LPSPI3_SDI', 'ESP_MISO', 'from C6 IO2')
    io('AD_B1_14', 'LPSPI3_SDO', 'ESP_MOSI', 'to C6 IO7')
    io('AD_B1_15', 'LPSPI3_SCK', 'ESP_SCK', 'to C6 IO6')
    io('AD_B1_02', 'LPUART2_TX', 'ESP_RXD', 'to C6 RXD0 (ROM loader, ESP-AT)')
    io('AD_B1_03', 'LPUART2_RX', 'ESP_TXD', 'from C6 TXD0')
    io('B0_14', 'GPIO', 'ESP_PWR_EN', 'BOOT_CFG10: module power, 100k pull-down = off')
    io('B0_15', 'GPIO', 'ESP_EN', 'BOOT_CFG11: module CHIP_PU, 100k pull-down')
    io('B1_09', 'GPIO', 'ESP_BOOT', 'C6 IO9 strap (drive only while powered)')
    io('B1_10', 'GPIO', 'ESP_HANDSHAKE', 'from C6 IO3')
    io('B1_11', 'GPIO', 'ESP_DATA_READY', 'from C6 IO1')
    rf.add('U17', 'Power_Management', 'TPS22917DBV', 'TPS22917DBVR', 'Package_TO_SOT_SMD:SOT-23-6',
           {'1': '+3V3', '2': 'GND', '3': 'ESP_PWR_EN', '4': 'ESP_CT', '6': 'ESP_3V3'},
           fields=fields('C2681320', 'TPS22917DBVR', 'Texas Instruments', Description='2 A load switch, 80 mohm, smart ON pull-down'))
    C(rf, 'C70', '1n', 'ESP_CT'); C(rf, 'C71', '1u', '+3V3')
    C(rf, 'C72', '10u', 'ESP_3V3'); C(rf, 'C73', '100n', 'ESP_3V3'); C(rf, 'C74', '100n', 'ESP_EN')
    nets = {'1': 'GND', '2': 'GND', '3': 'ESP_3V3', '8': 'ESP_EN', '15': 'ESP_SCK', '16': 'ESP_MOSI', '5': 'ESP_MISO',
            '24': 'ESP_CS', '6': 'ESP_HANDSHAKE', '13': 'ESP_DATA_READY', '23': 'ESP_BOOT', '22': 'ESP_IO8',
            '30': 'ESP_RXD', '31': 'ESP_TXD', '17': 'ESP_USB_DM', '18': 'ESP_USB_DP'}
    for g in (11, 14) + tuple(range(36, 54)):
        nets[str(g)] = 'GND'
    rf.add('U16', 'RF_Module', 'ESP32-C6-MINI-1', 'ESP32-C6-MINI-1-N4', 'RF_Module:ESP32-C6-MINI-1', nets,
           fields=fields('C5736265', 'ESP32-C6-MINI-1-N4', 'Espressif', Description='Wi-Fi 6 + BLE 5 module, 13.2 x 16.6 x 2.4'))
    R(rf, 'R60', '10k', 'ESP_IO8', 'ESP_3V3', note='IO8 strap high')
    for i, net in enumerate(('ESP_3V3', 'ESP_TXD', 'ESP_RXD', 'ESP_USB_DM', 'ESP_USB_DP', 'ESP_EN', 'ESP_BOOT')):
        TP(rf, f'TP{60 + i}', net)

    # ================================================================================ card
    cd = d.sheet('card', 'microSD card (USDHC1), switched supply', paper='A3', notes=[
        'USDHC1 on GPIO_SD_B0_00..05, 4-bit, 3.3 V signalling (NVCC_SD1 at 3.3 V). Socket Molex 104031-0811 (1.42 mm, push-pull,',
        '    detect switch). The card supply is switched by U19 (TPS22917, SD_PWR_EN, off by default): an idle card draws',
        '    hundreds of microamps. Pull-ups go to the switched rail so a powered-down card is not fed through them.',
        'ESD: two TPD4E05U06 at the socket.'])
    io('SD_B0_00', 'USDHC1_CMD', 'SD_CMD')
    io('SD_B0_01', 'USDHC1_CLK', 'SD_CLK')
    io('SD_B0_02', 'USDHC1_DATA0', 'SD_D0')
    io('SD_B0_03', 'USDHC1_DATA1', 'SD_D1')
    io('SD_B0_04', 'USDHC1_DATA2', 'SD_D2')
    io('SD_B0_05', 'USDHC1_DATA3', 'SD_D3')
    io('AD_B1_05', 'GPIO', 'SD_CD_N', 'card detect switch, 100k pull-up')
    io('EMC_21', 'GPIO', 'SD_PWR_EN', 'card supply switch (switch pull-down = off)')
    cd.add('J7', 'Connector', 'Micro_SD_Card_Det2', 'microSD', 'Connector_Card:microSD_HC_Molex_104031-0811',
           {'1': 'SD_D2', '2': 'SD_D3', '3': 'SD_CMD', '4': 'SD_3V3', '5': 'SD_CLK', '6': 'GND', '7': 'SD_D0', '8': 'SD_D1',
            '9': 'SD_CD_N', '10': 'GND', '11': 'GND'}, fields=fields('C585350', '1040310811', 'Molex', Description='microSD, 1.42 mm'))
    cd.add('U19', 'Power_Management', 'TPS22917DBV', 'TPS22917DBVR', 'Package_TO_SOT_SMD:SOT-23-6',
           {'1': '+3V3', '2': 'GND', '3': 'SD_PWR_EN', '4': 'SD_CT', '6': 'SD_3V3'},
           fields=fields('C2681320', 'TPS22917DBVR', 'Texas Instruments', Description='card supply switch'))
    C(cd, 'C75', '1n', 'SD_CT'); C(cd, 'C76', '10u', 'SD_3V3'); C(cd, 'C77', '100n', 'SD_3V3')
    for i, net in enumerate(('SD_CMD', 'SD_D0', 'SD_D1', 'SD_D2', 'SD_D3')):
        R(cd, f'R{70 + i}', '47k', net, 'SD_3V3')
    R(cd, 'R75', '100k', 'SD_CD_N', '+3V3')
    for ref, ns in (('U20', ('SD_CLK', 'SD_CMD', 'SD_D0', 'SD_D1')), ('U21', ('SD_D2', 'SD_D3', 'SD_CD_N', None))):
        pins = {'3': 'GND', '8': 'GND'}
        for pin, net in zip(('1', '2', '4', '5'), ns):
            if net:
                pins[pin] = net
        cd.add(ref, 'Power_Protection', 'TPD4E05U06DQA', 'TPD4E05U06DQAR', 'Package_SON:USON-10_2.5x1.0mm_P0.5mm', pins,
               fields=fields('C138714', 'TPD4E05U06DQAR', 'Texas Instruments', Description='card ESD'))
    TP(cd, 'TP70', 'SD_3V3')
    for i, (pd, net) in enumerate((('AD_B1_06', 'SPARE1'), ('AD_B1_07', 'SPARE2'), ('AD_B0_02', 'SPARE3'), ('AD_B0_03', 'SPARE4'))):
        io(pd, 'GPIO', net, 'spare, test pad (LPUART3 TX/RX on AD_B1_06/07)')
        TP(cd, f'TP{71 + i}', net)

    # ================================================================================ keyboard
    nk = len(HL.keys())
    kb = d.sheet('keyboard', f'Keyboard: {nk} keys on a {max(k["mrow"] for k in HL.keys()) + 1} x 10 matrix, scanned by the RT1062', paper='A2', notes=[
        f'Layout: hardware/scripts/{HL.__name__}.py ({VARIANT}; docs/handheld/README.md shows it). Proposal, open for David.',
        'Columns KC0-9 are outputs (driven high one at a time; all high while asleep), rows KR0-4 are inputs with 10k pull-downs',
        '    (they are BOOT_CFG pads: nothing drives them while the chip leaves reset). Each key: switch from its column to a',
        '    diode, diode anode to the switch, cathode to the row, so any combination reads without ghosting.',
        '    Asleep: all columns high, a key raises its row and the GPIO interrupt wakes the chip; idle current is zero.',
        'Space has two switches on one matrix position. Switches: G-Switch GT-TC066A-H0035 (0.35 mm) on the top side; diodes',
        '    on the bottom side under each switch.'])
    cols = ['EMC_20', 'EMC_17', 'EMC_16', 'EMC_13', 'EMC_40', 'EMC_19', 'EMC_14', 'EMC_39', 'EMC_18', 'EMC_15']
    rows = ['B0_07', 'B0_08', 'B0_09', 'B0_11', 'B0_12']
    nrow = max(k['mrow'] for k in HL.keys()) + 1
    for c, pd in enumerate(cols):
        io(pd, 'GPIO', f'KC{c}', 'key column (output)')
    for r, pd in enumerate(rows):
        if r < nrow:
            io(pd, 'GPIO', f'KR{r}', f'BOOT_CFG{[3, 4, 5, 7, 8][r]}: key row (input), 10k pull-down')
            R(kb, f'R{100 + r}', '10k', f'KR{r}', 'GND')
        else:                                   # a BOOT_CFG pad the matrix does not need: held low, test pad
            io(pd, 'GPIO', f'BOOT_CFG{[3, 4, 5, 7, 8][r]}', 'unused BOOT_CFG pad: 10k pull-down, test pad')
            R(kb, f'R{100 + r}', '10k', f'BOOT_CFG{[3, 4, 5, 7, 8][r]}', 'GND')
            TP(kb, f'TP{80 + r}', f'BOOT_CFG{[3, 4, 5, 7, 8][r]}')
    nsw = 0
    for key in HL.keys():
        node = f'K{key["mrow"]}_{key["mcol"]}'
        for j, _xy in enumerate(key['switches']):
            nsw += 1
            kb.add(f'SW{nsw}', 'hackerslide', 'KeySwitch', key['name'], 'hackerslide:SW_GSwitch_GT-TC066A_3.7x3.7mm',
                   {'1': f'KC{key["mcol"]}', '2': node},
                   fields=fields('C778137', 'GT-TC066A-H0035-L1', 'G-Switch', Description=f'key "{key["name"]}", matrix {key["mrow"]},{key["mcol"]}'))
        kb.add(f'D{10 + key["mrow"] * 10 + key["mcol"]}', 'Device', 'D', '1N4148W4', 'Diode_SMD:D_SOD-882',
               {'2': node, '1': f'KR{key["mrow"]}'},
               fields=fields('C42432416', '1N4148W4', 'BORN', Description='key diode, DFN1006'))
    assert nsw == sum(len(k['switches']) for k in HL.keys())
    # BOOT_CFG outputs: 100k pull-downs (key rows have their own 10k above)
    for i, net in enumerate(('LCD_DC', 'LCD_RST_N', 'TOUCH_RST_N', 'BL_PWM', 'AMP_SD', 'ESP_PWR_EN', 'ESP_EN')):
        R(k, f'R{90 + i}', '100k', net, 'GND', note='BOOT_CFG pad: defined low at reset')

    # the brain, with every ball claimed above
    p.add('U1', 'hackerslide', 'MIMXRT1062_MAPBGA196', 'MIMXRT1062DVJ6B', 'hackerslide:NXP_MAPBGA-196_12x12mm_Layout14x14_P0.8mm', dict(U),
          fields=fields('C3216699', 'MIMXRT1062DVJ6B', 'NXP', Description='i.MX RT1062, 600 MHz, 196 MAPBGA 12 x 12 mm 0.8 mm; buy at DigiKey (468 on 2026-11-29)'))
    return d


def pins_doc():
    used = {r for (_n, r, *_x) in PINS}
    free = sorted(p for p in MUX if p not in used)
    rows = ['# Hamnix handheld: RT1062 pin table', '',
            'Generated by `hardware/scripts/handheld_design.py`. **Draft, not built.**', '',
            'Every function below is looked up, when the script runs, in [`hardware/handheld/data/pinmux.csv`](../../hardware/handheld/data/pinmux.csv):',
            'the pad\'s ALT list from NXP\'s MCUXpresso SDK header `fsl_iomuxc.h` (MIMXRT1062), each entry cross-checked against the',
            'MUX_MODE field of the pad\'s SW_MUX_CTL register in the reference manual (IMXRT1060RM rev 3, chapter 11): all 124 pads',
            'agree. Ball positions are from the data sheet (IMXRT1060CEC rev 4, table 86, 12 x 12 mm package). Ring 1 = outer row of balls.', '',
            '| Net | Pad | Ball | Ring | Function | Mode | Note |', '|---|---|---|---|---|---|---|']
    ring = {r['ball']: r['ring'] for r in BALLS}
    for net, padn, ball, func, alt, note in sorted(PINS, key=lambda t: (t[1].startswith('GPIO'), t[1])):
        rows.append(f'| {net} | {padn} | {ball} | {ring[ball]} | {func} | {alt} | {note} |')
    rows += ['', f'**Pads not used ({len(free)}):** ' + ', '.join(f'{p} ({MUX[p]["ball"]})' for p in free) + '.', '',
             'Boot-relevant pads: GPIO_B0_04..15 are BOOT_CFG[0..11] and must read 0 at reset (pull-downs); GPIO_AD_B0_04/05 are',
             'BOOT_MODE0/1; GPIO_SD_B1_05 (FLEXSPI_A_DQS) stays unconnected; never burn BT_FUSE_SEL (the recovery key needs it unburnt).', '']
    os.makedirs(DOCS, exist_ok=True)
    open(os.path.join(DOCS, 'pins.md'), 'w').write('\n'.join(rows))


if __name__ == '__main__':
    d = build()
    probs = d.check()
    for prob in probs:
        print('CHECK:', prob)
    flagged = d.write(sys.argv[1])
    pins_doc()
    sig = [b for b in BALLS if b['kind'] == 'signal']
    print(f'{len(U)} of 196 balls connected ({sum(1 for b in sig if b["ball"] in U)} of {len(sig)} signal balls); '
          f'{len(d.parts)} parts; PWR_FLAG on {sorted(flagged)}')

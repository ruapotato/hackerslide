# Hamnix handheld: feasibility (phase 1, 2026-11-29)

For [decisions/0010](../decisions/0010-hamnix-handheld.md). Parts and stock are in
[parts-survey.md](parts-survey.md). Nothing here is laid out; numbers are for David to decide from.

**Primary documents read** (downloaded to `/var/tmp/hackerslide-agent/dl-handheld-*`, not committed):

| Key | Document |
|---|---|
| DS | NXP IMXRT1060CEC, *i.MX RT1060 Crossover Processors for Consumer Products*, Rev. 4, 04/2024 (copy hosted by PJRC; nxp.com refused automated downloads) |
| RM | NXP IMXRT1060RM, *i.MX RT1060 Processor Reference Manual*, Rev. 3, 07/2021 (copy hosted by PJRC) |
| HDG | NXP MIMXRT105060HDUG, *Hardware Development Guide for the MIMXRT1050/MIMXRT1060*, Rev. 0 08/2018 and Rev. 4 10/2019 (NXP community copies) |
| T41 | PJRC Teensy 4.1 schematic (`pjrc.com/teensy/schematic41.png`) and the Teensy 4.1 product page |
| ESP | Espressif ESP32-C6-MINI-1 data sheet v1.5; ESP-IDF "Low power mode in Wi-Fi scenarios" (ESP32-C6) |
| ST | Sitronix ST7796S data sheet V1.0 (LCDwiki copy); QD3525 panel specification rev A; Displaytech DT035CTFT-IPS-SHB specification V1.1 |

**Licence of the Teensy schematic.** PJRC's schematic page carries no licence statement, so it is treated as
all rights reserved: **nothing is copied from it**. It is used only to compare facts (which regulator
arrangement, which pins carry flash and PSRAM), which are not protected; our circuits come from NXP's documents.

---

## 2a. Can the RT1062 be fanned out on 4 layers at JLCPCB's standard rules?

**Yes, for the 12 x 12 mm, 0.8 mm package (MIMXRT1062DVJ6B), with ordinary through vias and no via-in-pad.**
**Two layers: no.**

### What the package is

DS Figure 54 (SOT1968-1): 196 balls in a full 14 x 14 grid, 0.8 mm pitch, balls 0.38-0.48 mm, 1.52 mm
maximum height. DS Table 85 lists 54 supply and ground balls; the other 142 are signals (127 of them GPIO).

Counting by ring from the edge (ring 1 = outermost), from DS Tables 85 and 86:

| Ring | Signal balls | Supply | Ground |
|---|---|---|---|
| 1 | 41 | 6 | 5 |
| 2 | 32 | 3 | 9 |
| 3 | 33 | 3 | 0 |
| 4 | 26 | 1 | 1 |
| 5 | 11 | 8 | 1 |
| 6 | 0 | 10 | 2 |
| 7 | 0 | 0 | 4 |

The centre (rings 5-7) is mostly VDD_SOC_IN and VSS, which go straight down by via to the planes. The DC-DC
balls (DCDC_IN L1/L2, DCDC_LP M1/M2, DCDC_GND N1/N2) are on the outer ring, so the switching loop stays at the
package edge.

### How many signals this design needs

A first pin plan (buses on the pads the ROM and the Teensy use, the rest picked from the outer rings):

| Group | Balls | Lines |
|---|---|---|
| Boot NOR, FlexSPI A (the ROM's default pads) | GPIO_SD_B1_06-11 | 6 |
| Two PSRAMs, FlexSPI2 | GPIO_EMC_22, 24-29 | 7 |
| microSD, USDHC1 | GPIO_SD_B0_00-05 | 6 |
| Display, LPSPI4 | GPIO_B0_00-03 | 4 |
| I2C1 (touch, gauge) | GPIO_AD_B1_00/01 | 2 |
| SAI1 (amplifier, microphone) | AD_B1_09/10/11, B1_00/01 | 5 |
| Radio co-processor, LPSPI3 | AD_B1_12-15 | 4 |
| Console/ROM UART, SWD, BOOT_MODE straps | AD_B0_12/13, AD_B0_06/07, AD_B0_04/05 | 6 |
| Dedicated: 24 MHz and 32 kHz crystals, USB1 D+/D-/VBUS, POR_B, ONOFF, PMIC_ON_REQ, WAKEUP, TEST_MODE | | 12 |
| Plain GPIO: display DC/reset/TE/backlight, touch INT/RST, charger and gauge interrupts, card detect, amplifier enable, keyboard 5 x 10 matrix (15), radio control (4 + 1 select), HaLow reserve (3), motor, LED, spare | outer rings | 38 |
| **Total** | | **90** |

Where they sit: **62 in rings 1-2** (escape on the top layer between the balls), **28 in rings 3-5** (one via
each, then out on an inner or the bottom layer). The ones that matter in the inner rings are USB D+/D- (L8/M8),
the first PSRAM select (D3), two flash lines (L3/L4), two display SPI lines (E7/E8), I2C (J11/K11). TEST_MODE
(K6) just goes to ground.

### Geometry against JLCPCB's published rules (jlcpcb.com/capabilities/pcb-capabilities, read 2026-11-29)

JLCPCB multilayer minimums: trace/space 0.09/0.09 mm ("3 mil is acceptable in BGA fan-outs"); via 0.15 mm
hole / 0.25 mm pad; BGA pad ≥ 0.2 mm (ENIG below 0.25); BGA pad to trace ≥ 0.1 mm (0.09 multilayer). Vias
with 0.2-0.25 mm holes **and** pads under 0.45 mm "cost more". Filled and capped via-in-pad is the default only
from 6 layers.

- Pads 0.40 mm on 0.8 mm pitch leave **0.40 mm between pads**: one 0.10 mm trace with 0.15 mm each side.
- A dog-bone via in the middle of four balls sits 0.566 mm from each ball centre. A **0.25 mm hole / 0.45 mm
  pad** via (not in the surcharge class) clears the 0.40 mm ball pads by 0.141 mm. Between two such vias on the
  0.8 mm grid there is 0.35 mm: one 0.10 mm trace with 0.125 mm each side.
- NXP's own RT1050 EVKB, the reference for this package, is **a 4-layer board** (HDG 7.1 "The recommended stackup
  is four layers"), with 14/8 mil vias (0.36 / 0.20 mm) and 4 mil traces / 3.79 mil space in the BGA area
  (HDG rev 4 p.16). Those sit inside JLCPCB's capability; the 0.20 mm hole with a pad under 0.45 mm is in the
  surcharge class, which the 0.25/0.45 via above avoids.
- One trace per channel is enough: ring 2 has 10-12 balls per side against 13 channels between ring-1 balls,
  and the 28 inner signals need on average 7 of the 12 via channels per side.

Proposed stack: top signal, ground plane, 3.3 V / DC-DC core pour with a few slow signals, bottom signal. The
inner-ring signals and USB use the bottom layer over the power layer or the top over ground; USB is routed as a
90 Ω pair on the top layer over the unbroken ground (HDG layout recommendations for USB). Board thickness 0.8 mm (an assumption; JLCPCB
lists 0.4-4.5 mm boards; confirm the 4-layer stack name at order time).

### The 0.65 mm package (the one JLCPCB stocks: MIMXRT1062CVL5B, 1,269)

10 x 10 mm, 0.65 mm pitch. A dog-bone via sits 0.46 mm from the ball centres, so it must be the minimum
0.15/0.25 mm via (surcharge class) and every channel runs at the 0.09 mm minimum. It is **not impossible on 4
layers, but it uses JLCPCB's limits with no margin**; the usual answer is via-in-pad, which JLCPCB does by
default only from 6 layers. Recommendation: the 0.8 mm DVJ6B from DigiKey.

### Two layers

**Not possible for this design.** On two layers the bottom layer has to carry both the 28 inner-ring signals
and the 54 supply/ground connections, so there is no continuous reference plane under high-speed USB (90 Ω), the
133 MHz FlexSPI buses to PSRAM and flash, the 50 MHz card bus and the DC-DC switching loop. NXP recommends four
layers and builds its own boards with four. There is no smaller or leaded RT1060: DS Table 1 lists only the two
196-ball packages; the RT1064 (flash inside) has the same packages and no 0.8 mm stock (DigiKey 0, JLC 0).

---

## 2b. Programming and booting without PJRC's loader chip

### What the ROM offers (RM chapter 9)

- **Boot mode** is sampled from BOOT_MODE1/BOOT_MODE0 (GPIO_AD_B0_05/AD_B0_04, both 100 kΩ pull-down inside) on
  the rising edge of POR_B (RM Table 9-2): **00** boot from fuses, **01** serial downloader, **10** internal
  boot.
- **Internal boot (10)** with the BOOT_CFG pins low selects **serial NOR on FlexSPI** (BOOT_CFG1[7:4] = 0000b,
  RM chapter 9, boot device selection) on the primary pads GPIO_SD_B1_06-11. The ROM reads a 512-byte FlexSPI configuration block at offset 0
  of the flash, then the image header at 0x1000. "If an error occurs during the internal boot, the boot code jumps
  to the Serial Downloader" (RM 9.3.5): **a blank or broken flash falls into the downloader by itself.**
- **Boot from fuses (00)** with the fuse BT_FUSE_SEL still 0 (as shipped) "jumps directly to the Serial
  Downloader" (RM 9.3.3).
- **Serial downloader (01, or the fallbacks above)**: USB OTG1 as a HID device, **VID 0x1FC9, PID 0x0135**,
  strings "NXP Semiconductors" / "S Blank" (RM Table 9-48), or LPUART1 on GPIO_AD_B0_12/13. It loads an image
  into on-chip RAM and jumps to it. It does not program flash itself; the loaded program does that.

### Tools

| Tool | Licence | Use |
|---|---|---|
| NXP SPSDK (`sdphost`, `blhost`, `nxpimage`), github.com/nxp-mcuxpresso/spsdk | BSD-3-Clause (LICENSE file read) | `sdphost` speaks the ROM's serial-download protocol; `nxpimage` builds the boot headers |
| NXP MCUXpresso Secure Provisioning Tool | proprietary freeware | not needed |
| A small Python tool of our own (hidapi) | ours | The SDP commands needed are few (write file to RAM, jump); a couple of hundred lines |
| `imx_usb_loader` (boundarydevices) | LGPL-2.1 | Has no RT1060 entry (no 0x0135 in its device list); not usable as is |

### PJRC's loader chip

PJRC sells it: "Bootloader Chip for DIY Teensy 4.0 & 4.1 Projects", **IC_MKL02Z32_T4_QFN16, $6.25**
(pjrc.com/store/ic_mkl02_t4.html, read 2026-11-29), for IMXRT1062DV\*6A/B with listed flash chips and a required
24 MHz crystal. The page shows a price but no stock figure, and the chip's firmware is closed. It would make the
board a "Teensy" to the Teensy Loader. **Not recommended**: the ROM path needs no extra part and keeps the boot
chain ours.

### Recommended path (matches the Feather's stage-0 + flasher)

1. **Flash layout:** FlexSPI configuration block at 0, image header at 0x1000, **stage-0** (small, rarely
   changed) with the **flasher** inside it, then the Hamnix Micro image slot, then the file system.
2. **Stage-0** runs first, checks the image (length, CRC, version) and a key held at power-on (for example Fn +
   Esc); if the image is bad or the key is held it starts the flasher, otherwise it jumps to Hamnix Micro.
3. **The flasher runs from on-chip RAM** (ITCM), because the NOR cannot be read for code while it is being
   erased. It enumerates as a USB serial port and speaks the same update protocol as the Feather port.
4. **Self-update from Hamnix Micro:** Hamnix writes the new image into the file system or a second slot, sets a
   flag and resets; stage-0 copies and verifies it. Stage-0 updates itself only through the same path with a
   copy-then-switch step.
5. **Recovery key (hardware, when stage-0 itself is broken):** BOOT_MODE0 stays low (internal pull-down);
   BOOT_MODE1 has a 10 kΩ pull-up (normal: 10 = internal boot); a **RECOVERY key pulls BOOT_MODE1 to ground**
   (00 = boot from fuses, and with BT_FUSE_SEL never blown, the ROM goes to the serial downloader). Hold it and
   press reset or power. The PC then runs `sdphost` or our script to load the flasher into RAM, and re-writes
   stage-0. **Rule: never blow BT_FUSE_SEL or any boot fuse.** One key, one resistor; no MOSFET needed.
6. **Bench access:** SWD pads (GPIO_AD_B0_06 SWDIO, AD_B0_07 SWCLK) and LPUART1 pads (also the ROM's UART
   downloader), as test points.

The Teensy's MKL02 also sequences DCDC_PSWITCH (T41 schematic); without it, the HDG power-up rules are met by
the always-on SNVS supply first, an RC delay of ≥ 1 ms on DCDC_PSWITCH after DCDC_IN, and a supervisor holding
POR_B low until 3.3 V is good (HDG Table 3, "Power Up Sequence Requirement").

---

## 2c. Power and battery life

### Figures from the documents

| Item | Value | Source |
|---|---|---|
| RT1062 at 600 MHz, whole Teensy 4.0 board | about 100 mA at 3.3 V; less at 528 MHz and below; core 1.25 V at 600, 1.15 V at ≤ 528, 0.95 V at 24 MHz | T41 product page ("Power Consumption", "CPU Voltage Control") |
| RT1062 maximum (core-mark from RAM, 95 °C) | DCDC_IN 110 mA + VDD_HIGH_IN 50 mA | DS Table 12 |
| SYSTEM IDLE (WFI, 24 MHz on, system PLL on, all RAM kept) | DCDC_IN 4.04 mA + VDD_HIGH_IN 7.66 mA + SNVS 0.032 mA = **38.7 mW** | DS Table 13 |
| LOW POWER IDLE (WFI, PLLs off, 24 MHz RC oscillator, all RAM kept, peripherals powered) | 1.11 + 0.309 + 0.048 mA = **4.84 mW** | DS Table 13 |
| SUSPEND (DSM: CPU power-gated, only 32 kHz RTC, 64 KB RAM kept) | 0.19 + 0.029 + 0.020 mA = **0.789 mW** | DS Table 13 |
| SNVS only (everything off but the RTC) | 0.02 mA at 3.3 V = **0.066 mW** | DS Table 13 |
| PSRAM APS6404L standby | 100 µA typ, 140 µA max at 25 °C, each | APS6404L data sheet rev 2.3 |
| Display controller ST7796S | normal mode 12 mA typ (16 max) at 60 Hz; standby 25 µA | ST section 7.3 |
| Backlight, kit-type glass (QD3525) | 6 LEDs in parallel, 90 mA typ at 3.2 V = 0.29 W for 300 cd/m² (module) | QD3525 spec 3.2 |
| Backlight, Displaytech | 60 mA at 11.4-13.4 V = about 0.74 W for 1,000 cd/m² (850 with touch) | DT spec 3.3 |
| ESP32-C6 associated, auto light-sleep | **0.92 mA DTIM1, 0.37 mA DTIM3, 0.17 mA DTIM10** (shielded box) | ESP (ESP-IDF) |
| ESP32-C6 off (CHIP_PU low) / deep sleep | 1 µA / 7 µA | ESP Table 6-8 |
| Fuel gauge MAX17048 | about 23 µA active (from earlier designs; to re-read) | - |

The backlight dominates. At a comfortable indoor 150 cd/m² either panel costs about **0.13-0.15 W** (Displaytech
0.11 W of LED power plus a boost converter at about 85 %; the kit glass about 0.145 W).

### Estimates (energy-only; 1,200 mAh Jauch cell = 4.4 Wh; GlobTek 1,950 mAh = 7.2 Wh; 3.3 V converter taken as
90 % efficient at normal load, 85 % at a few milliamps; Wi-Fi traffic taken as 2.5 x the shielded-box figure)

| Case | Budget | Battery side | Jauch 4.4 Wh | GlobTek 7.2 Wh |
|---|---|---|---|---|
| **Terminal idle, screen on, as built first** (150 cd/m², controller 60 Hz, touch on, MCU in SYSTEM IDLE between keys, Wi-Fi off) | backlight 140 + controller 40 + RT1062 39 + touch ≈ 10 + PSRAM/flash/gauge ≈ 2 mW | **≈ 240 mW** | **≈ 18 h** | ≈ 30 h |
| Same, tuned (100 cd/m², controller at a lower frame rate ≈ 20 mW, MCU in LOW POWER IDLE between keys, touch in monitor mode) | 95 + 20 + 5 + 1 + 2 | **≈ 125 mW** | **≈ 35 h** | ≈ 57 h |
| **Screen off, Wi-Fi associated (DTIM3), MCU in LOW POWER IDLE** | Wi-Fi ≈ 3 + RT1062 4.8 + PSRAM 0.7 + panel standby, gauge, converter ≈ 0.3 | **≈ 10 mW** | **≈ 18 days** | ≈ 30 days |
| Same, but the RT1062 kept in SYSTEM IDLE (a TCP/IP stack with timers on the RT1062) | ≈ 45 mW | ≈ 50 mW | ≈ 3.5 days | ≈ 6 days |
| **Deep sleep** (SUSPEND, PSRAM kept, Wi-Fi off, panel off) | 0.79 + 0.66 + 0.3 | **≈ 2 mW** | **≈ 3 months** | ≈ 5 months |
| Off with clock running (SNVS only, PSRAM and 3.3 V off) | ≈ 0.07 + gauge/PCM leakage | ≈ 0.1 mW | limited by the cell's self-discharge | |

These are arithmetic from typical figures, not measurements. The first board should have a current-sense
resistor and test points on the cell and 3.3 V lines so that they can be measured.

### What makes it really power-efficient

1. **Backlight**: PWM dimming from a timer (the Displaytech boost driver takes PWM on its enable), auto-dim after
   seconds, off after a minute; light-on-dark console colours do not save power on an LCD, so brightness is the
   lever.
2. **The ST7796 keeps its own frame memory**: after drawing, the RT1062 can stop all SPI traffic and sleep; the
   panel shows the image by itself. Draw only changed cells (the 80 x 24 console makes that natural). Lower the
   panel's frame rate (FRMCTR) and use its idle mode for static screens.
3. **RT1062 in LOW POWER IDLE whenever waiting for a key** (keys wake it through GPIO interrupts); run at 24-150
   MHz for the shell and step up to 600 MHz only for builds. SYSTEM IDLE costs eight times LOW POWER IDLE.
4. **Wi-Fi off by default** (CHIP_PU low, 1 µA). When on, keep the TCP/IP stack on the ESP32-C6 (ESP-AT, or our
   own 9P `/net` firmware) so the RT1062 is not woken by every beacon; use DTIM3 or longer.
5. **SUSPEND for "closed"**: only 64 KB of RAM survives and the CPU restarts through the ROM, so Hamnix needs a
   resume path; PSRAM costs 0.66 mW to keep, so either keep it (3 months) or save state to flash and power it
   down through a load switch (longer).
6. **Soft power through the SNVS domain**: the always-on 3.0 V LDO (25 nA) feeds VDD_SNVS_IN; the power key goes
   to ONOFF; the RT1062's PMIC_ON_REQ enables the 3.3 V converter (as the Teensy enables its regulator). "Off" is
   then 0.066 mW with the clock kept.

---

## 2d. Thickness: a first stack for David to decide

The board sits beside the cell, so the body has two zones: the **keyboard zone** (keys over the board, parts on
the board's underside) and the **screen zone** (glass over the cell). The body is as thick as the thicker zone.
Allowances marked (a) are assumptions, not datasheet numbers.

### Keyboard zone (board, keys, parts below)

| Layer | Thickness | Note |
|---|---|---|
| Keycaps standing in the front shell, incl. travel and clearance | 1.2 (a) | flat caps 0.8, 0.2 proud, 0.2 clearance |
| Tact switch | 0.35 | G-Switch GT-TC066A-H0035 (0.6 with the Alps part) |
| PCB, 4 layers | 0.8 (a) | |
| Gap | 0.1 (a) | |
| **Tallest underside part** | **2.4** | **ESP32-C6-MINI-1 module** (13.2 x 16.6 x 2.4). Next: FGH100M HaLow 2.2 (not fitted), USB-C 1.76 above its face (TYPE-C-31-M-14, sunk 1.1), RT1062 1.52, microSD 1.42 |
| Gap | 0.1 (a) | |
| Back shell | 0.8 (a) | printed or moulded |
| **Total** | **5.75** | **5.1** if the radio is the bare ESP32-C6 chip (then USB-C, 1.76, is the tallest) |

### Screen zone (glass over the cell)

| Layer | Thickness, option B (recommended parts) | Option A | Option D |
|---|---|---|---|
| Panel with touch and cover | **5.50** Displaytech DT035CTFT-IPS-SHB-PTS | 3.3 kit-type QD3525 2.5 + touch 0.8 (+0.1 tape) = 3.4 | 3.50 Displaytech without touch + 0.5 window + 0.1 gap = 4.1 (a) |
| Gap (cable fold, tolerance) | 0.2 (a) | 0.2 | 0.2 |
| **Cell** | **3.3 + 0.3 swelling = 3.6** (Jauch LP305166JH) | 3.6 | 3.6 |
| Back shell | 0.8 (a) | 0.8 | 0.8 |
| **Total** | **10.1** | **8.0** | **8.7** |

Tallest part on each side: **screen side, the panel (5.5 mm) and the cell (3.3 mm)**; **board side, the
ESP32-C6 module (2.4 mm)**, then the USB-C socket. The speaker (3.2 mm) and the vibration motor (2.7 mm) go in
the screen zone beside the cell, below the cell-plus-gap height, so they set nothing.

### Choices

| Body | Panel | Cell | Thickness | Notes |
|---|---|---|---|---|
| **B (recommended parts)** | Displaytech with touch (orderable) | Jauch 3.3 mm, 1,200 mAh | **≈ 10.1 mm** | thinner than a BlackBerry Q10 |
| B + bigger cell | Displaytech with touch | GlobTek 4.5 mm (+0.3), 1,950 mAh | ≈ 11.3 mm | needs a ≥ 64 mm wide body |
| D | Displaytech without touch, own window | Jauch | ≈ 8.7 mm | no touch screen (keyboard device) |
| A | kit-type glass + 0.8 mm touch | Jauch | ≈ 8.0 mm | **not orderable bare today** (parts-survey 15) |

For comparison: **BlackBerry Q10 ≈ 10.35 mm; the hack pad 15.4 mm** (`docs/hack-pad-stack.md`). The keyboard
zone (5.1-5.75 mm) is not the limit in any option, so the board side has room for a taller part (for example a
headphone jack, 4.1 mm, at the edge) without making the device thicker, as long as it fits under the screen-zone
height. Thickness is David's decision.

---

## Risks and open points

1. **Display**: the recommended panel's outline drawing (cable pitch, contact side, bend) is not in its PDF;
   the 40-pin connector is provisional. Its touch chip is the ST1633i, not the kit's FT6336U (new small driver).
2. **RT1062 supply**: DigiKey 468, JLCPCB 1; JLCPCB must source it or it is consigned.
3. **16 MB PSRAM** only (two APS6404L); the 16 MB ISSI chip that would give 32 MB has no stock.
4. **0.35 mm switch**: unknown maker, 100,000-press life; Alps 0.6 mm is the proven fall-back.
5. **HaLow**: one module in stock (216), closed `morselib` driver library under its own licence, US channel plan
   to check, antenna not chosen. Recommended for a later board.
6. **Bluetooth audio**: the ESP32-C6 has Bluetooth LE only; headphones (A2DP) need the original ESP32 module.
7. **Battery figures** are estimates from typical numbers; swelling allowance is assumed.
8. **Power-up sequencing** without the Teensy's MKL02: SNVS first, DCDC_PSWITCH RC delay, POR_B supervisor
   (HDG Table 3). Get it wrong and "the IMXRT may fail to boot" (PJRC's note on the same chip).
9. **Recovery** relies on never blowing BT_FUSE_SEL; the build notes must say so.

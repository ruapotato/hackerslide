# Hamnix handheld

A BlackBerry-style pocket computer to run [Hamnix Micro](../decisions/0010-hamnix-handheld.md) very power-efficiently: a
3.5" 480 x 320 touch panel used in landscape above an 11-column keyboard, in one flat body of
**92.0 x 102.5 x 10.1 mm**. The brain is the Teensy 4.1's chip, an NXP i.MX RT1062, soldered on a 4-layer board with
16 MB of PSRAM and 16 MB of NOR flash. Decisions: [0010](../decisions/0010-hamnix-handheld.md); phase 1:
[parts survey](parts-survey.md), [feasibility](feasibility.md).

**A portrait alternative** (screen upright, 37-key BlackBerry-style keyboard, 63 x 127 x 10.1 mm) is drawn as a body and render concept for David to choose between: [portrait-concept.md](portrait-concept.md).

**Status: a design, not built (rev 0.1 draft).** Every picture below is a render of an unbuilt design; the screen
content is composited. See [Status](#status) for what is finished and what is open.

![Hero render: the handheld with an 80 x 24 Hamnix shell on its screen](../img/handheld/hh_hero.jpg)

| | |
|---|---|
| ![Exploded view](../img/handheld/hh_explode.jpg) | ![Size against a credit card](../img/handheld/hh_card.jpg) |
| Exploded: back shell, cell and speaker, main board, key sheet and caps, panel, front plate (render) | Against a credit card (render) |
| ![Board top](../img/handheld/hh_board_top.jpg) | ![Board bottom](../img/handheld/hh_board_bottom.jpg) |
| Main board, key side: 51 switches (render of the KiCad board) | Main board, parts side, turned over (render of the KiCad board) |

![Side view with the thickness](../img/handheld/hh_side.jpg)

Beside a Purism Librem 5 on a desk (renders of an unbuilt design; the Librem 5 is modelled from its published dimensions).
Handheld **92.0 x 102.5 x 10.1 mm** (from its body model); Librem 5 **152 x 74 x 15 mm** (Purism's specification; corner
radii, edge rounding and bezels estimated from photos, lock screen generic). Ruler zero at the handheld's left edge.

| | |
|---|---|
| ![Top-down on a desk with a mm ruler](../img/handheld/desk_top.jpg) | ![Three-quarter view on the desk](../img/handheld/desk_34.jpg) |
| Top-down, mm ruler along the bottom (render) | Three-quarter, both lying flat (render) |

![Edge view: 10.1 mm against 15 mm](../img/handheld/desk_edge.jpg)

Full-size stills (1920 x 1080) are kept outside the repository in `~/Videos/hackerslide/handheld/`.

## What is in it

```
 USB-C ──ESD──┬── VBUS ──► BQ24074 charger/power path ──► VSYS ─┬─► TPS63802 buck-boost ──► +3V3 (on when PMIC_ON_REQ)
 (device,     │                │  BAT                            ├─► TPS7A0230 3.0 V ──► VDD_SNVS_IN (RTC, power key; always on)
  5 V sink)   │          Jauch 1,200 mAh cell (JST SH plug)       ├─► TPS61169 ──► panel backlight (6 LEDs, PWM)
              │          MAX17048 fuel gauge (I2C1)               └─► MAX98357A ──► speaker
              └── D+/D- (90 ohm) ──────────────┐
                                               ▼
   W25Q128 16 MB NOR ◄─ FlexSPI ─┐   ┌──────────────────────┐   ┌─ LPSPI4 + DC/RST ──► ST7796U panel (40-pin FPC)
   2 x APS6404L 16 MB ◄ FlexSPI2 ┼───┤  NXP i.MX RT1062     ├───┼─ I2C1 ──► ST1633i touch, MAX17048, ES8316
   microSD (switched) ◄─ USDHC1 ─┘   │  600 MHz, 1 MB SRAM  │   ├─ SAI1 I2S ──► MAX98357A (speaker), ES8316 (3-pole jack)
   50 keys, 5 x 10 matrix ◄─ GPIO ───┤  internal core DC-DC │   │            ◄── ICS-43434 microphone
   24 MHz + 32.768 kHz crystals ─────┤  ROM USB downloader  │   └─ LPSPI3 + LPUART2 ──► ESP32-C6-MINI-1 (Wi-Fi 6, BLE)
   POWER, RESET, RECOVERY keys ──────┤                      │                           behind a load switch: off by default
   Tag-Connect SWD, UART pads ───────┘                      └──────────────────────────
```

- **Brain:** MIMXRT1062DVJ6B (196 MAPBGA, 12 x 12 mm, 0.8 mm). Pin table, checked against NXP's pin mux:
  [pins.md](pins.md).
- **Boot and recovery:** boots from the NOR flash through NXP's ROM. Holding RECOVERY (pin hole in the back) while
  pressing RESET starts the ROM's USB serial downloader. **Never burn BT_FUSE_SEL or any boot fuse.**
- **Power:** "off" leaves only the 3.0 V always-on domain (RTC and power key, about 0.07 mW). The radio and the card are
  powered only when the firmware switches them on.
- **Keyboard:** G-Switch 0.35 mm tact switches under a printed key sheet; diodes on every key; asleep, a key press raises a
  row and wakes the chip with no idle current. Layout (proposal for David):

```
 Esc   1    2    3    4    5    6    7    8    9    0
 Tab   Q    W    E    R    T    Y    U    I    O    P
 Ctrl  A    S    D    F    G    H    J    K    L    Bksp
 Shift Z    X    C    V    B    N    M    .    Up   Enter
 Fn    Sym  [        Space           ]   Left Down Right
```
  Sym layer (second legend on each key): `| ~ " ' { } [ ] < >` on Q-P, `& $ / \ - _ = + :` on A-L, `! @ # % ^ ; ,` on Z-M,
  F1-F10 on the digits, Home/PgUp/PgDn/End on the arrows, Del on Bksp, `` ` `` on Esc, `?` on `.`.

## Status

| Part | State |
|---|---|
| Schematic (`hardware/handheld/*.kicad_sch`, generated) | Every net drawn; ERC clean (0 violations) |
| Pin table ([pins.md](pins.md)) | Every pad function checked against `hardware/handheld/data/pinmux.csv` (NXP SDK header cross-checked with the reference manual's IOMUXC registers: all 124 pads agree) |
| Board (`hardware/handheld/handheld.kicad_pcb`) | Outline from the body, placement, BGA fan-out, power/ground stitching, hand-laid USB pair. **Routing paused (David is choosing between this landscape layout and a portrait concept):** the grid router's first pass and one repair round are in; 164 of 479 connections made, **315 still open**, DRC 0 errors. Hand-laid: USB pair, BGA fan-out, plane stitching. FlexSPI and crystal nets are router-made and not yet matched (`handheld_lengths.py`: NOR spread 39 mm, PSRAM 44 mm): they need hand routing in the next pass. Schematic parity reports 53 name-only conflicts on unused BGA pads (kigen names unconnected pins without the unit letter); fixed when the board is regenerated |
| Body (`mechanical/src/handheld.py`) | Shells, key sheet and caps, panel, cell, speaker, board with its parts; collision check clean (78 pairs). [Stack](stack.md): **10.10 mm** |
| Renders | Six stills, above |
| BOM ([bom/handheld](../../bom/handheld/README.md)) | From the schematic, stock read 2026-11-29: all parts in stock |

## Open items

For David:
- **Key layout** above is a proposal (11 across, Ctrl where Caps Lock usually is). The physical rows have 11 keys; the
  matrix is 5 x 10 as asked.
- **Panel connector J4 is provisional.** Displaytech's specification gives the 39-pin table but not the outline drawing
  (FPC pitch, contact side, length, where the tail leaves). The board assumes a 0.5 mm, 40-way FPC leaving the panel's right
  edge, folding behind it and running down beside the cell to J4 at the board's top-right. Read the drawing or measure a
  sample before ordering. The panel brings out no TE pin.
- **Thickness** is 10.10 mm with the chosen parts (screen zone: shell 0.8 + cell 3.3 + swell 0.3 + gap 0.2 + panel 5.5).
  The keyboard zone is built to the same height (6.6 mm of room under the board, 3.0 mm used), so the body is one flat slab.

Engineering items to close before ordering (each has a bench step):
- The HRO TYPE-C-31-M-14 footprint and its board cut-out were read off a small raster drawing: check with a sample.
- G-Switch GT-TC066A: the drawing does not say which lands pair; the footprint uses two diagonal lands, which works
  either way. Press-feel and the 100,000-press life are unknown (Alps SKSWCFE010 0.6 mm is the fall-back).
- NVCC_PLL and VDD_USB_CAP decoupling (0.22 + 1 uF) follow i.MX practice; confirm against NXP's MIMXRT1060-EVK schematic.
- Decoupling sits around the BGA on the parts side, not under it: the far side is the key side and must stay flat.
- Crystal load capacitors are calculated (10 pF each): measure the 24 MHz frequency on the first board.
- USB pair impedance assumes JLCPCB's 4-layer stack-up with 3313 prepreg at 0.8 mm (0.13 / 0.15 mm = 91 ohm).
- PJ-3528S: which terminal is the tip, and the switch polarity, are not stated (firmware can swap channels and learn the
  switch); its lands sit 0.1 mm from its notch (allowed by a board rule for J5 only).
- Cell wires: Jauch does not give the gauge; JST SH contacts take 28-32 AWG.
- Firmware rules: keep every line to the ESP32-C6 low or high-impedance while its power is off; never burn boot fuses.

## How to regenerate

Needs KiCad 9 (`kicad-cli`, python `pcbnew`), a venv with CadQuery, numpy, scikit-image and Pillow
(`/var/tmp/hackerslide-agent/venv` here) and, for renders, Blender 4.1 with GPU Cycles.

```sh
cd hardware/scripts
python3 mklib.py                                   # library: RT1062 symbol, BGA, switch, USB-C, FPC footprints
python3 handheld_design.py ../handheld             # schematic, netlist.json, docs/handheld/pins.md
python3 handheld_pcb.py ../handheld                # outline, placement, fan-out, planes (unrouted)
VENV=... python3 handheld_pcb.py ../handheld --route-only   # grid router + DRC repair loop (hours)
./check.sh ../handheld handheld /tmp               # ERC, DRC, schematic parity
cd ../../mechanical/src && $VENV/bin/python handheld.py     # body, collision check, docs/handheld/stack.md
cd ../render && ./handheld_assets.sh && \
  for s in hh_hero hh_explode hh_board_top hh_board_bottom hh_side hh_card; do
    ~/bin/blender-4.1.0-linux-x64/blender -b --factory-startup -P handheld_scene.py -- $s ~/Videos/hackerslide/handheld; done
cd ../.. && python3 bom/tools/handheld_bom.py      # BOM with today's stock
```

`hardware/scripts/handheld_data.py` documents how the ball map and pin mux tables were made from NXP's documents (those are
not redistributed); it is not part of the normal build.

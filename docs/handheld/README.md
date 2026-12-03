# Hamnix handheld (version 2: the custom board with its own keyboard)

A BlackBerry-style pocket computer to run [Hamnix Micro](../decisions/0010-hamnix-handheld.md) very power-efficiently:
the 3.5" 320 x 480 touch panel upright above a 37-key thumb keyboard, in one flat body of **63 x 135 x 10.1 mm**
(portrait, David's choice). The brain is the Teensy 4.1's chip, an NXP i.MX RT1062, soldered on a **6-layer** board
with 16 MB of PSRAM and 16 MB of NOR flash. Decisions: [0010](../decisions/0010-hamnix-handheld.md) (the device),
[0011](../decisions/0011-hack-tablet-v1.md) (version 1 is the hack tablet, this is version 2; 6 layers and the
keys-front / parts-back split, 2026-12-02); phase 1: [parts survey](parts-survey.md), [feasibility](feasibility.md);
the portrait concept it grew from: [portrait-concept.md](portrait-concept.md).

**Status: a design, not built.** Every picture is a render of an unbuilt design; the screen content is composited.
See [Status](#status).

![Hero render: the version 2 handheld, 63 x 135 x 10.1 mm](../img/handheld/v2_hero.jpg)

| | |
|---|---|
| ![Exploded view](../img/handheld/v2_explode.jpg) | ![Side view](../img/handheld/v2_side.jpg) |
| Exploded: back shell, cell, board, key sheet and caps, panel, front plate (render) | Side view (render) |
| ![Board, key side](../img/handheld/v2_board_top.jpg) | ![Board, parts side](../img/handheld/v2_board_bottom.jpg) |
| Board, front (key) side: the 38 switches, two LEDs, speaker pads (render of the KiCad board) | Board, back (parts) side (render of the KiCad board) |

## Layout: keys on the front, the computer on the back

One board, under the keys and under the panel's lower 20 mm; the cell lies behind the panel.

- **Front side (faces the user):** the 38 key switches, and only what must face the front: the two LEDs (status,
  charge; seen through holes in the deck) and the speaker's two wire pads (the speaker sits on the board's front,
  under its grille). The rest of the front copper is signal and ground.
- **Back side (faces the back shell):** every other part: RT1062, PSRAM, NOR flash, both crystals, power section,
  codec and amplifier, radio module, USB-C, jack, microSD, the key diodes, the test pads (moved from the front under the
  panel on 2026-12-02; they are reached with the back shell off) and the pin-hole keys. The microphone is on the back
  with its port through the board.

### Board footprint: keys only, or 20 mm under the panel

David asked whether the board should stop at the panel's edge (keys-only footprint, the cell behind the whole screen)
instead of running 20 mm under the panel's lower end. As drawn it keeps the 20 mm.

| | Board under the panel's lower 20 mm (drawn) | Keys-only board, stops at the panel's edge |
|---|---|---|
| Board area | about 59.6 x 63.8 mm | about 59.6 x 44.5 mm: **about 31 % less** |
| What sits in those 20 mm now | the RT1062 (its upper half), NOR flash, both crystals, panel connector, cell plug, the core inductor and capacitors, the charger and 3.3 V converter | all of it moves under the keys, on the back between the 38 key diodes, the radio, USB-C, jack and microSD |
| Cell | Jauch LP305166JH, 66 x 51.5 x 3.3 mm, 1,200 mAh, under the panel's upper part | room for a cell up to about 85 x 51.5 mm behind the whole panel: about 1,550 mAh at 3.3 mm by volume, **if an orderable cell of that size exists (not searched)** |
| Body thickness with a 6-layer board thicker than 0.8 mm | grows by the extra board thickness, unless the parts under the board below the panel are lowered (see [stack.md](stack.md)) | stays 10.1 mm for any of JLCPCB's 0.8 / 1.2 / 1.6 mm: the key plungers absorb it |
| Routing | 6 layers, DRC 0 errors, 14 connections still open (see [Board](#board)) | starts again from placement in a third less area, with the BGA, memories and power section beside the key diodes; harder than the drawn board |

Recommendation: keep the 20 mm for the first board (it routes, and its parts are placed for short fast nets); the
keys-only board is the way to a bigger cell and to a thicker 6-layer board without a thicker body, and could be the
next revision once the first board has run. David's choice.

## Board

- **Stack-up: 6 layers** ([stack.md](stack.md#board-6-layers)): F.Cu keys + signal, In1 ground, In2 signal,
  In3 +3V3 plane (with the VDD_SOC island) + signal, In4 ground, B.Cu parts + signal. Every signal layer lies next to a
  ground plane. Through vias 0.40 / 0.20 mm, 0.1 mm track and space (JLCPCB standard multilayer rules).
- **Thickness:** drawn at 0.8 mm. JLCPCB lists 6-layer boards at 0.8 mm but publishes impedance-controlled 6-layer
  stack-ups only from 1.2 mm; the options and their body thickness are in [stack.md](stack.md). David's decision.
- **USB pair:** laid by the script from the receptacle to the RT1062's own vias, 0.13 / 0.15 mm on F.Cu over In1
  (90.9 ohm with 3313 outer prepreg), lengths matched with trombones on D+: both lines 52.75 mm from receptacle land to the RT1062 via (equal by construction); the ESD array (U7) is tapped through a via on each line just outside the pair, no stub. Whole-net copper, stubs at the receptacle included: D+ 59.3 mm, D- 59.1 mm.
- **Crystals:** straight above their balls at the BGA's top edge, tracks laid by the script, 24 MHz 8.9 / 7.0 mm and 32.768 kHz 5.7 / 6.3 mm (XI / XO, with the load capacitors placed against the crystal pads), no vias; guarded by the
  B.Cu ground pour round them, the In4 ground plane under them and a rule area that keeps every other net's tracks off
  F.Cu, In2 and In3 over them.
- **FlexSPI:** routed first; **not length-matched yet**: NOR spread 12.6 mm (SCK 21.0, D0-D3 11.0 / 13.8 / 14.4 / 8.4 mm), PSRAM spread 22.4 mm (D3 takes a 37 mm detour; SCK 16.7, D0-D2 20.4 / 14.8 / 18.4 mm). `handheld_tune.py` found no straight runs long enough for the trombones. 22 mm is about 150 ps against a 7.5 ns clock at 133 MHz.
- **Routing:** **DRC 0 errors, schematic parity clean, 14 connections still open** (the 4-layer board stopped at 88). Still open:
  four test-pad links (BOOT_MODE1 to TP8, UART1_RX to TP2, SPARE1 to TP71, CHG_PG_N to TP25), two codec pins to their
  parts (CODEC_GPIO3, HP_R), the charger's CHG_PG_N pull-up, six long RT1062 nets (DCDC_PSWITCH, BOOT_MODE1 to R82,
  SAI_BCLK, SD_D2, PSRAM_CS1, KC7), and one 0.1 mm +3V3 layer change beside the Tag-Connect. What blocks them is room on the
  back side. All 304 parts and 44 test pads sit there; the packed passives end up 7-15 mm from the codec and the
  charger, and the test pads go wherever space is left. Our grid router, with its keep-the-best endgame, stalls at
  9-20 open whatever the seed (best seen 9, on a placement without the crystal and ESD fixes). Ways forward: (a) put
  the bare test pads back on the front under the panel (no parts there, but against "everything else on the back";
  David's call), (b) fewer test pads, (c) close the last ones by hand or with a stronger router, (d) more room (see
  the keys-only trade-off; it goes the other way).

## What is in it

```
 USB-C ──ESD──┬── VBUS ──► BQ24074 charger/power path ──► VSYS ─┬─► TPS63802 buck-boost ──► +3V3 (on when PMIC_ON_REQ)
 (device,     │                │  BAT                            ├─► TPS7A0230 3.0 V ──► VDD_SNVS_IN (RTC, power key; always on)
  5 V sink)   │          Jauch 1,200 mAh cell (JST plug)          ├─► TPS61169 ──► panel backlight (6 LEDs, PWM)
              │          MAX17048 fuel gauge (I2C1)               └─► MAX98357A ──► speaker
              └── D+/D- (90 ohm) ──────────────┐
                                               ▼
   W25Q128 16 MB NOR ◄─ FlexSPI ─┐   ┌──────────────────────┐   ┌─ LPSPI4 + DC/RST ──► ST7796U panel (40-pin FPC)
   2 x APS6404L 16 MB ◄ FlexSPI2 ┼───┤  NXP i.MX RT1062     ├───┼─ I2C1 ──► touch, MAX17048, ES8316
   microSD (switched) ◄─ USDHC1 ─┘   │  600 MHz, 1 MB SRAM  │   ├─ SAI1 I2S ──► MAX98357A (speaker), ES8316 (3-pole jack)
   37 keys, 4 x 10 matrix ◄─ GPIO ───┤  internal core DC-DC │   │            ◄── ICS-43434 microphone
   24 MHz + 32.768 kHz crystals ─────┤  ROM USB downloader  │   └─ LPSPI3 + LPUART2 ──► ESP32-C6-MINI-1 (Wi-Fi 6, BLE)
   POWER, RESET, RECOVERY keys ──────┤                      │                           behind a load switch: off by default
   Tag-Connect SWD, UART pads ───────┘                      └──────────────────────────
```

- **Brain:** MIMXRT1062DVJ6B (196 MAPBGA, 12 x 12 mm, 0.8 mm). Pin table, checked against NXP's pin mux:
  [pins.md](pins.md).
- **Boot and recovery:** boots from the NOR flash through NXP's ROM. Holding RECOVERY (pin hole in the back) while
  pressing RESET starts the ROM's USB serial downloader. **Never burn BT_FUSE_SEL or any boot fuse.**
- **Power:** "off" leaves only the 3.0 V always-on domain (RTC and power key). The radio and the card are powered only
  when the firmware switches them on.
- **Keyboard:** G-Switch 0.35 mm tact switches under a printed key sheet with plungers; a diode on every key. Layout
  (David, 2026-11-30) in [portrait-concept.md](portrait-concept.md#keyboard).

## Status

| Part | State |
|---|---|
| Schematic (`hardware/handheld/*.kicad_sch`, generated) | Every net drawn; ERC 0 errors |
| Pin table ([pins.md](pins.md)) | Every pad function checked against NXP's pin mux |
| Board (`hardware/handheld/handheld.kicad_pcb`) | **6 layers, version 2 (2026-12-02).** Keys on the front, every other part on the back. USB pair, crystals and BGA fan-out are scripted. DRC 0 errors, schematic parity clean, **14 connections open** (see [Board](#board)). FlexSPI is not length-matched yet |
| Body (`mechanical/src/handheld_portrait.py`) | Shells, key sheet and caps, panel, cell, speaker, board with its parts from the real placement; collision check clean. [Stack](stack.md): **10.10 mm** with a 0.8 mm board |
| Renders | Above; full-size stills in `~/Videos/hackerslide/handheld/` |
| BOM ([bom/handheld](../../bom/handheld/README.md)) | From the schematic, stock read 2026-11-29 (no part changed since) |

## Open items

For David:
- **Body thickness / board thickness:** 0.8 mm 6-layer (body stays 10.1 mm, no published impedance-controlled
  stack-up) or 1.2 / 1.6 mm with one (body 10.5 / 10.9 mm, or 10.1 mm with lower parts under the panel and shorter key
  plungers): [stack.md](stack.md).
- **Board footprint:** keep the 20 mm under the panel (drawn) or go keys-only for a bigger cell (table above).
- **Panel connector J4 is provisional** until Displaytech's outline drawing is read (FPC pitch, contact side, tail).

Engineering items to close before ordering (each has a bench step):
- The HRO TYPE-C-31-M-14 footprint and its board cut-out were read off a small raster drawing: check with a sample.
- G-Switch GT-TC066A: which lands pair is not stated; the footprint's diagonal lands work either way.
- NVCC_PLL and VDD_USB_CAP decoupling follow i.MX practice; confirm against NXP's MIMXRT1060-EVK schematic.
- Crystal load capacitors are calculated (10 pF each): measure the 24 MHz frequency on the first board.
- PJ-3528S: tip terminal and switch polarity are not stated (firmware can swap channels and learn the switch).
- Firmware rules: keep every line to the ESP32-C6 low or high-impedance while its power is off; never burn boot fuses.

## How to regenerate

Needs KiCad 9 (`kicad-cli`, python `pcbnew`), a venv with CadQuery, numpy, scipy, scikit-image and Pillow
(`/var/tmp/hackerslide-agent/venv` here) and, for renders, Blender 4.1 with GPU Cycles. All headless.

```sh
cd hardware/scripts
python3 mklib.py                                   # library: RT1062 symbol, BGA, switch, USB-C, FPC footprints
python3 handheld_design.py ../handheld             # schematic, netlist.json, docs/handheld/pins.md
python3 handheld_pcb.py ../handheld                # outline, placement, fan-out, USB pair, crystals, planes (unrouted)
# the committed board: GR_SEED=3 for the plain passes, then endgame rounds (keep-the-best) on the result
GR_SEED=3 VENV=... HH_EG_CLR=0.11,0.12 python3 handheld_pcb.py ../handheld --route-only
VENV=... HH_EG_CLR=0.11,0.12 python3 handheld_pcb.py ../handheld --endgame-only     # repeat while it improves
python3 handheld_tune.py ../handheld/handheld.kicad_pcb    # FlexSPI length matching (trombones, each checked by DRC)
python3 handheld_lengths.py                        # USB, crystal, FlexSPI lengths
./check.sh ../handheld handheld /tmp               # ERC, DRC, schematic parity
cd ../../mechanical/src && $VENV/bin/python handheld_portrait.py     # body, collision check, docs/handheld/stack.md
cd ../render && ./handheld_portrait_assets.sh && \
  for s in portrait_hero portrait_explode portrait_side portrait_board_top portrait_board_bottom; do
    ~/bin/blender-4.1.0-linux-x64/blender -b --factory-startup -P handheld_portrait_scene.py -- $s ~/Videos/hackerslide/handheld; done
# (kept as ~/Videos/hackerslide/handheld/v2_*.png; docs/img/handheld/v2_*.jpg are those at 1280 x 720)
```

The landscape layout (92 x 102.5 mm, 4 layers) stays buildable with `HH_VARIANT=landscape`; its board, renders and
this page's earlier text are in the git history.

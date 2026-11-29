# Hamnix Micro development kit: bill of materials

The development kit is the first Hamnix Micro machine built from parts you can buy
([decision 0010](../../docs/decisions/0010-hamnix-handheld.md)): a Teensy 4.1 with
PSRAM, a 3.5" colour SPI touch screen and a 50-key I2C keyboard, beside the
Feather nRF52840 Express that Hamnix Micro runs on today. The handheld will use
the same chip, screen type and keyboard design.

The full list is in [`devkit-bom.csv`](devkit-bom.csv). David ordered the parts on
2026-11-28/29. Nothing has been bought, quoted or requested for this list.

![The kit on a desk mat, from above](../../docs/img/devkit/dk_top.jpg)

## What was ordered

| # | Part | Price (USD) | Basis |
|---|------|------------:|-------|
| 1 | Teensy 4.1 "Fully Loaded" with 32 MB PSRAM (ProtoSupplies DEV-24-P16) | 57.95 | listed price, checked 2026-11-29 ([page](https://protosupplies.com/product/teensy-4-1-fully-loaded/)) |
| 2 | Hosyond 3.5" 320 x 480 IPS module, ST7796U + FT6336U capacitive touch | 15.19 | what David paid (Amazon); **not re-checked** |
| 3 | 50-key I2C keyboard, CardKB V1.1 type | ~17 | $16-18 from David's listing; **exact price not recorded** |
| 4 | 0.1" male header strips | 4.95 | reference price, Adafruit 392; **David's seller not recorded** |
| 5 | USB-A socket to bare wires lead (for the USB host pads) | n/a | **no verified price** |
| 6 | Jumper wires | 3.95 | reference price, Adafruit 266; **David's seller not recorded** |

**Totals.** Prices that are either checked or paid: **$73.14** (items 1 and 2).
With the keyboard at about $17 and reference prices for the headers and jumpers,
the order comes to **about $99**, plus the USB-A lead, shipping and tax.

Already owned: the Feather nRF52840 Express (Adafruit 4062, $24.95 listed on
2026-11-29) and a PL2303 USB-serial cable. Adafruit 954, the reference for the
cable, costs $9.95 and now ships with a CP2102 chip. Neither is counted in the
total.

Shown in the renders but not ordered: a half-size breadboard, four M3 x 20
standoffs under the screen, a Grove-to-jumper cable for the keyboard (Seeed
110990028 costs $3.50 for 5; the keyboard may come with one) and two micro-USB
cables. They show one way to lay out and wire the kit. Female-female jumpers
alone would also do.

## Notes on the parts

- **Teensy 4.1 "Fully Loaded" (32 MB).** ProtoSupplies fits two 16 MB PSRAM chips
  (IS66WVS16M8FBLL-104NLI) under the board. The second chip takes the footprint
  meant for an extra flash chip, so this version has **no extra flash chip**.
  The board comes with both 1x24 headers and the 2x3 2 mm Ethernet header
  fitted. The USB host and VBAT headers are **not fitted** unless asked for in
  the order notes. The USB-A lead is soldered to the host pads (+5V, D-, D+,
  GND, GND) or to a 5-pin header strip. ProtoSupplies shows no stock count for
  this version. It says it keeps "a small number" and that backorders ship in
  1-2 business days.
- **Display.** The module matches lcdwiki's MSP3526 (3.5" IPS, ST7796U, FT6336U).
  Its 14 pins in order: VCC, GND, LCD_CS, LCD_RST, LCD_RS, SDI (MOSI), SCK, LED,
  SDO (MISO), CTP_SCL, CTP_RST, CTP_SDA, CTP_INT, SD_CS. Hosyond's own drawing
  was not found. The model uses lcdwiki's outline drawing
  (`3.5inch_SPI_Module_MSP3526_Size.pdf`, V1.0, 2023-04-15).
- **Keyboard.** M5Stack lists the CardKB V1.1 at 84 x 54 x 6.3 mm, with an
  ATmega8A, I2C address 0x5F and a 4-pin socket (GND, 5V, SDA, SCL). **Check
  before wiring:** the board is specified for 5 V, and the Teensy 4.1's pins are
  **not 5 V tolerant**. Either run the keyboard from 3.3 V (to be tested: the
  ATmega8A is rated from 2.7 V) or put a level shifter on SDA and SCL. The
  renders show it on 3.3 V.
- **Hamnix Micro on the Teensy.** The OS builds for the board (`BOARD=teensy41`),
  but **it has not run on hardware yet**. No display driver or keyboard driver
  is bound on that board yet. The OS's text screen and TCA8418 key scanner
  driver exist for other boards. The CardKB, unlike the TCA8418, is a
  microcontroller at I2C address 0x5F that sends key codes, so it needs its own
  small driver.

## Wiring drawn in the renders (a proposal, untested)

The wiring is drawn so the pictures look plausible. It is not a tested pin map.
The jumpers are loose: each has its own seeded length (12-13 cm between its
housings), its housings sit at slightly different angles, and its shape is settled
by a small rope relaxation (`devkit_wires.py`: gravity, length, bending stiffness,
the mat, the parts' boxes, clearance to the other wires). `devkit_scene.py ...
--check` reports any wire that touches a part (none) or another wire (some touch
where they cross, which is allowed).

| Display pin | Teensy 4.1 | | Keyboard wire | Teensy 4.1 |
|---|---|---|---|---|
| VCC | 3.3V (the pin beside 12) | | GND (black) | GND |
| GND | GND | | 5V (red) | 3.3V (see the note above) |
| LCD_CS | 10 | | SDA (yellow) | 18 (SDA) |
| LCD_RST | 8 | | SCL (white) | 19 (SCL) |
| LCD_RS (D/C) | 9 | | | |
| SDI (MOSI) | 11 (MOSI) | | | |
| SCK | 13 (SCK) | | | |
| LED (backlight) | 7 | | | |
| SDO (MISO) | 12 (MISO) | | | |
| CTP_SCL / CTP_SDA | 16 (SCL1) / 17 (SDA1) | | | |
| CTP_RST / CTP_INT | 20 / 21 | | | |

## Renders

The kit is modelled in
[`mechanical/render/devkit_scene.py`](../../mechanical/render/devkit_scene.py).
The sizes and their sources are in `devkit_parts.py`, and the textures come
from `devkit_assets.py`. To regenerate:

```
cd mechanical/render
python3 devkit_assets.py                       # textures and the screen picture
BLENDER=~/bin/blender-4.1.0-linux-x64/blender ./devkit_render.sh ~/Videos/hackerslide/devkit
```

| | |
|---|---|
| ![3/4 view](../../docs/img/devkit/dk_hero.jpg) | ![The screen](../../docs/img/devkit/dk_screen.jpg) |
| ![The Feather beside the Teensy](../../docs/img/devkit/dk_lineage.jpg) | |

**The screen picture is composited for the render.** The Teensy port has not run
on hardware, and no display is bound on that board yet. The picture follows the
console layout in the OS's graphics plan (`docs/graphics-plan.md`, branch
`gfxreview`): 480 x 320 landscape, the X11 misc-fixed 6 x 13 font (public domain),
80 x 24 cells, light text on dark. Today's text screen draws 8 x 16 cells (60 x 20)
black on white, so this layout is the planned one. The commands and the form of
their output are real shell sessions from the Feather (the OS's `docs/tour.md`).
The board name is the string `boards/teensy41/board.ad` returns: `Hamnix Micro 0.8
(Teensy 4.1 (NXP i.MX RT1062))`. The cards in the lineage shot say "first real
board" (the Feather; the OS ran in emulators before it, and as Hamnix on x86
before that) and "next: Teensy 4.1 + 32 MB". The handheld is where it is going.

**What is drawn from drawings and what is approximate**

- From published drawings and figures:
  - Teensy 4.1: outline, pin rows, micro-USB, USB host and Ethernet pad
    positions, button, side pad column and PSRAM footprints, from PJRC's
    dimension drawing (`pjrc.com/teensy/dimensions_teensy41.png`).
  - Display: outline, glass, active area, thickness, holes and header
    position, from lcdwiki's MSP3526 drawing.
  - Keyboard: outline, from M5Stack's figures.
  - Feather: outline and pin rows, from Adafruit's figures.
- Approximate, read off product photos:
  - the chips on the Teensy and Feather, and the Teensy's SD socket length;
  - the keyboard's key positions, measured off M5Stack's photo;
  - the Feather's mounting holes (the usual Feather positions, not verified);
  - the colour of Hosyond's PCB (black, as on lcdwiki's photos; not verified);
  - the Feather's blue PCB, black battery socket and module can, from Adafruit's own product photo for 4062;
  - all silkscreen and traces, which are decoration.
- No maker's logo or brand text is drawn. The keyboard has plain legends and no
  web address.
- No third-party 3D model is used. PJRC publishes none; it links user models
  with no stated licence. lcdwiki offers an MSP3526 3D model with no stated
  licence. Neither was downloaded into the repository or used.

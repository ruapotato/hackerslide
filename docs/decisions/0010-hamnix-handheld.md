# 0010 A Hamnix Micro handheld (BlackBerry style) and a development kit

**Status:** direction decided (David, 2026-11-29). Parts, layout and thickness not yet chosen.

## Context

Hamnix Micro runs on a real Feather nRF52840 (shell, files, 9P over serial
and USB, flash storage, self-update). David has ordered a development kit
for the next stage: a ProtoSupplies Teensy 4.1 "Fully Loaded" with 32 MB of
PSRAM, a 3.5" 320 x 480 IPS SPI panel (ST7796U, capacitive touch FT6336U),
and a 50-key I2C keyboard of the M5Stack CardKB kind.

## Decision (David, 2026-11-29)

- **A new device, separate from the hack pad** ([0009](0009-hack-pad.md)),
  which stays as recorded. Working name: the Hamnix handheld.
- **It becomes `main`** (David, later the same day: "This becomes the new
  main the other gets a branch"). The hack pad continues on the branch
  `hack-pad`; its files stay on `main` until the new design replaces them.
- **Form:** BlackBerry style: screen above, keyboard below, in one flat body;
  the board sits next to the battery and the screen lies over the battery.
  Purpose: to run Hamnix Micro in a very power-efficient way. "As thin as
  possible" (David); the thickness itself remains his decision.
- **Board:** simple, 2 or 4 layers.
- **Brain on the board:** the NXP i.MX RT1062 (the Teensy 4.1's chip), with
  PSRAM and flash, soldered on; not a plugged-in Teensy.
- **Screen:** a 3.5" colour SPI panel of the development kit's kind (ST7796),
  so that what is written for the kit carries over.
- **Keyboard:** tact switches on our own board, scanned directly (the
  CardKB's construction, with a Ctrl key).
- **The final device will have:** audio out, a microphone, Wi-Fi, Bluetooth;
  possibly long-range Wi-Fi (802.11ah, "HaLow").

## Also asked for

- A bill of materials for the development kit, and one for the handheld.
- Renders: the handheld's board and body as "the device we are moving
  towards", and the development kit (Teensy, screen, keyboard, the Feather).
- A development-kit video: the kit as the first development version built
  from off-the-shelf parts; what Hamnix Micro is, what it can do and what is
  planned; its lineage (a microcontroller OS in its own language, then x86
  as Hamnix on a PC where it matured, now brought back to microcontrollers);
  the aim of a Plan 9-like system with a modern shell on power-efficient
  hardware.

## Open

- Whether 4 layers are enough under a 196-ball 0.8 mm BGA; how the board is
  programmed without the Teensy's loader chip (NXP's ROM loader over USB, or
  a loader chip if PJRC sells one for custom boards).
- Radio parts: Wi-Fi/Bluetooth module, and an 802.11ah module, under the stock
  rule (the parts rule: in production, orderable in ones, listed
  stock).
- Audio codec or amplifier, microphone, charger and fuel gauge, battery.
- Key layout and switch part (thinnest tact switch in stock).
- Thickness: the stack will be computed and put to David.

## Rules that still hold

Every part in active production and orderable in ones with visible stock.
Transmitting is regulated; certification is deferred until anything is sold
(as for the hack pad).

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


## Choices after the parts survey (David, 2026-11-29)

From [parts-survey](../handheld/parts-survey.md) and [feasibility](../handheld/feasibility.md):

- **Touch screen**, about 10.1 mm body (the Displaytech 3.5" ST7796 panel with
  capacitive touch, 5.5 mm).
- **Battery: 1,200 mAh, 3.3 mm** (Jauch LP305166JH).
- **A 3-pole headphone jack** besides the speaker.
- **Not on the first board:** classic Bluetooth audio (so the ESP32-C6, BLE
  only) and HaLow (a later revision).
- **Battery on a small plug**, not soldered tabs.

- **Layout: portrait** (David, 2026-11-29: "it's a BlackBerry style"), after
  seeing both: the screen upright over a 4-row BlackBerry-style thumb keyboard,
  63 x 127 x 10.1 mm ([portrait-concept](../handheld/portrait-concept.md)). The
  landscape layout (92 x 102.5 mm) is kept in the history as an alternative.
- **Body 63 x 135 x 10.1 mm** (David, 2026-12-01: "Body 8 mm taller", when asked how to free board room after the
  first routing attempts left the area round the processor too crowded): body and main board 8 mm taller than the
  portrait concept's 127 mm; width and thickness unchanged; In1 stays a solid ground plane.

## Open

Phase 1 research done 2026-11-29: [parts survey](../handheld/parts-survey.md),
[feasibility](../handheld/feasibility.md), [draft BOM](../../bom/handheld/handheld-bom-draft.csv).
Proposals below await David; nothing is laid out.

- **4 layers: yes** for the 12 x 12 mm, 0.8 mm RT1062 (MIMXRT1062DVJ6B, DigiKey 468;
  JLCPCB 1) with 0.25/0.45 mm through vias and no via-in-pad; 90 signals needed, 28 of them
  in inner rings. **2 layers: no.** The 0.65 mm package JLCPCB stocks only at its minimum rules.
- **Programming: NXP's ROM serial downloader** (USB HID 1FC9:0135, `sdphost` from NXP's
  BSD-3 SPSDK or our own script), stage-0 + flasher in NOR for self-update, a RECOVERY key on
  BOOT_MODE1 (never blow BT_FUSE_SEL). PJRC sells its MKL02 loader chip ($6.25, no stock
  figure shown); not needed.
- Proposed parts: 2 x APS6404L (16 MB; the 16 MB ISSI chip has no stock), W25Q128JV,
  TPS63802 + TPS7A0230, BQ24074 + MAX17048, Jauch LP305166JH (3.3 mm, 1,200 mAh),
  G-Switch 0.35 mm keys (Alps 0.6 mm fall-back), ESP32-C6-MINI-1 as network co-processor,
  MAX98357A + ICS-43434 + 15 x 11 mm speaker, Molex 1.42 mm microSD, Displaytech
  DT035CTFT-IPS-SHB-PTS (ST7796U with touch; the kit's bare glass is not orderable).
- For David: touch or not (10.1 vs 8.7 mm); cell 1,200 or 1,950 mAh; headphone jack or not;
  Bluetooth Classic audio (needs the original ESP32) or LE only; HaLow now or later (one module
  in stock, closed driver library); key layout.
- **Thickness** (David's decision): about 10.1 mm with the recommended parts (keyboard zone
  5.75 mm, screen zone 10.1 mm); 8.7 mm without touch; BlackBerry Q10 10.35 mm, hack pad 15.4 mm.

- **Phase 2 (2026-11-29), for David to review:** schematic, board, body and renders in
  [docs/handheld/README.md](../handheld/README.md): a 92 x 102.5 x 10.1 mm slab with the panel in landscape (so the
  80 x 24 console fits), an 11-across key layout proposal, the panel connector still provisional.

## Rules that still hold

Every part in active production and orderable in ones with visible stock.
Transmitting is regulated; certification is deferred until anything is sold
(as for the hack pad).

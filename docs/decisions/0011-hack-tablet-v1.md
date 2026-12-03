# 0011 Version 1 is the hack tablet; version 2 is the custom-board keyboard handheld

**Status:** decided (David, 2026-12-02). Thickness not yet chosen.

## Context

The custom handheld board of [0010](0010-hamnix-handheld.md) (i.MX RT1062
soldered on, 4 layers, keyboard on the board) stalled at 88 open
connections after routing. As a stop-gap David asked for a case around the
development kit's own modules, with no board of ours: first with the CardKB
(`mechanical/src/kit_case.py`, 92.1 x 164.6 x 10.8 mm, judged too big),
then without a keyboard, as a "hack tablet": "skinny and thin is the name
of the game", phone-like, with audio playback and a headphone jack.

## Decision (David, 2026-12-02)

"For version one, I think it's really good (Hack tablet). For a version
two, I really like the custom keyboard version."

- **Version 1: the hack tablet** (`mechanical/src/hack_tablet.py`,
  `mechanical/kit_case_tablet/`): 59.6 x 108.8 mm (updated 2026-12-02, was
  102.1), the 3.5" screen filling the front; behind it one layer with the
  Teensy 4.1 (turned over) beside a flat LiPo cell (about 4.5 x 36 x 85,
  ~1,380 mAh estimated). Below the Teensy: the charger (Adafruit #6092,
  bq25185 + 3.3 V buck, connectors off) lying over the socket board of a
  microSD extender whose card slot is in the right wall. A 6.7 mm chin below
  the screen holds a headphone jack fed from the Teensy's MQS pins and an
  optional Grove socket for a CardKB; the slide switch (power) is in the top
  wall. Two-part shell that David prints himself in PLA on his FDM printer;
  M2 screws into heat-set inserts.
- **Input on version 1:** touch only, through Flick Micro's on-screen
  keyboard (firmware a0bf352; a short swipe up from the bottom brings it
  up, a full swipe goes home, f8ed926). A CardKB may be plugged into the
  Grove socket.
- **Version 2: the custom-board handheld with its own keyboard**, as in
  0010 (portrait, BlackBerry-style thumb keyboard, 4 layers). Its routing
  work stays on `main` (`hardware/handheld/`) and continues when it is
  taken up again.

## Facts as drawn (updated 2026-12-02)

- **Power:** Adafruit #6092 (29.21 x 19.05 from Adafruit's PCB file; about
  3.25 mm with USB-C, terminal blocks and JST removed: 1.6 board and 0.2 of
  leftover solder are estimates, 1.45 is the SOT-23-5 buck's datasheet
  maximum). Wiring: Teensy VUSB pad -> VU; 3V -> Teensy 3.3V pin, with the
  VIN-VUSB pads cut and VIN unconnected; EN through the slide switch to GND
  is the power switch; cell -> BAT; a 1M/1M divider from BAT to A0. Not yet
  confirmed by David over the alternative (#6092 buck off, Pololu #5719 at
  3.7 V into VIN); `POWER='pololu'` draws that one, and it fits the same
  59.6 x 108.8 x 16.19 body with the Pololu in the bottom row.
- **microSD:** the Teensy's socket is at its inner end, inside the case. A
  one-piece FPC extender (10 cm type, e.g. Amazon B0D7YZ5PG3: card-shaped
  plug, ~6.5 mm flex, push-push socket on a 21.5 x 18.1 board) plugs into
  it; the flex folds under the charger; the card goes in and out of a slot
  with a finger scoop in the right wall, without opening the case.
- **Length:** 108.8 mm, set by the bottom row: the jack (14.5 mm deep with
  its nose) has to sit below the cell once the charger and the socket board
  fill the strip under the Teensy.

## Still open (David's)

- **Thickness of version 1:** 16.2 mm as drawn (PSRAM fitted, the screen's
  microSD socket kept); 15.4 with the socket removed; 16.0 / 15.2 without
  PSRAM (the charger stack over the microSD board then sets the layer; the
  cell stays 4.5 mm, ~1,380 mAh). Smaller savings: a 0.8 mm face skin,
  windows in the floor, foam instead of the 0.2 mm air gap.
- **Charger choice:** #6092 with its own buck (drawn) or #6092 + Pololu
  #5719 into VIN; both fit.
- **To measure when the parts arrive:** the screen's back parts (height and
  where they sit: the largest lever, up to 2.1 mm), whether the Teensy has
  PSRAM fitted, the Grove socket, the slide switch, a real cell close to
  4.5 x 36 x 85; the #6092 with its connectors off; the extender's board
  and socket height, flex width, where a latched card sits (in the slot and
  in the Teensy's socket).
- **Known weak spot:** no screw at the top-right corner over the Teensy (a
  hook ridge holds that side); a fourth screw costs ~6 mm of cell width.
- **Battery voltage:** with the #6092 buck the 3.3 V rail follows the cell
  down to about 3.0 V near empty (Adafruit's note); the Pololu option keeps
  3.7 V into VIN, so the Teensy's own regulator holds 3.3 V.

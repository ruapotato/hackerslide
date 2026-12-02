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
  `mechanical/kit_case_tablet/`): 59.6 x 102.1 mm, the 3.5" screen filling
  the front; behind it one layer with the Teensy 4.1 (turned over) beside a
  flat LiPo cell (about 4.5 x 36 x 85, ~1,380 mAh estimated), the charger
  (Adafruit #2124), a headphone jack fed from the Teensy's MQS pins, an
  optional Grove socket for a CardKB, a slide switch. Two-part shell that
  David prints himself in PLA on his FDM printer; M2 screws into heat-set
  inserts.
- **Input on version 1:** touch only, through Flick Micro's on-screen
  keyboard (firmware a0bf352; a short swipe up from the bottom brings it
  up, a full swipe goes home, f8ed926). A CardKB may be plugged into the
  Grove socket.
- **Version 2: the custom-board handheld with its own keyboard**, as in
  0010 (portrait, BlackBerry-style thumb keyboard, 4 layers). Its routing
  work stays on `main` (`hardware/handheld/`) and continues when it is
  taken up again.

## Still open (David's)

- **Thickness of version 1:** 16.2 mm as drawn (PSRAM fitted, the screen's
  microSD socket kept); 15.4 with the socket removed; 14.8 / 14.0 without
  PSRAM (the cell drops to ~920 mAh). Smaller savings: a 0.8 mm face skin,
  windows in the floor, foam instead of the 0.2 mm air gap.
- **To measure when the parts arrive:** the screen's back parts (height and
  where they sit: the largest lever, up to 2.1 mm), whether the Teensy has
  PSRAM fitted, the Grove socket, the slide switch, a real cell close to
  4.5 x 36 x 85.
- **Known weak spot:** no screw at the top-right corner over the Teensy (a
  hook ridge holds that side); a fourth screw costs ~6 mm of cell width.
- **Battery voltage:** the cell feeds the Teensy's VIN (rated from 3.6 V);
  the last part of the charge may sag the 3.3 V rail.

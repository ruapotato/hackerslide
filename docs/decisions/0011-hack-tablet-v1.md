# 0011 Version 1 is the hack tablet; version 2 is the custom-board keyboard handheld

**Status:** decided (David, 2026-12-02). Updated 2026-12-03: version 1 is a dev kit for bring-up on a breadboard; the printed case is parked.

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
  flat LiPo cell (about 4.5 x 36 x 78, ~1,260 mAh estimated; updated
  2026-12-02). Below the Teensy: the charger (Adafruit #6092, bq25185 +
  3.3 V buck, connectors off). Below the cell: a headphone jack fed from the
  Teensy's MQS pins and an optional Grove socket for a CardKB; the slide
  switch (power) is in the top wall. Two-part shell that David prints
  himself in PLA on his FDM printer; M2 screws into heat-set inserts.
- **Input on version 1:** touch only, through Flick Micro's on-screen
  keyboard (firmware a0bf352; a short swipe up from the bottom brings it
  up, a full swipe goes home, f8ed926). A CardKB may be plugged into the
  Grove socket.
- **Version 2: the custom-board handheld with its own keyboard**, as in
  0010 (portrait, BlackBerry-style thumb keyboard, 4 layers). Its routing
  work stays on `main` (`hardware/handheld/`) and continues when it is
  taken up again.

## Version 2: board direction (David, 2026-12-02)

- **"If we have to do six layers so be it."** Version 2's board may have 6 layers; this replaces "simple, 2 or 4
  layers" of 0010 for version 2.
- **Architecture:** the keyboard on one side of the board, the computer parts on the other; that single board sits
  next to (below) the screen and the cell goes behind the screen. Drawn as: key switches (and the two LEDs and the
  speaker's pads, which must face the front) on the front side, everything else on the back side; the board keeps
  its 20 mm under the panel's lower end (the trade-off against a keys-only footprint is in
  [docs/handheld/README.md](../handheld/README.md#board-footprint-keys-only-or-20-mm-under-the-panel)).
- **Thickness (David, 2026-12-03):** "v2 as thin as we can, with still good battery life": the 6-layer board stays
  0.8 mm, the body 10.1 mm, the 20 mm strip under the panel and the 1,200 mAh cell stay. Accepted with it: JLCPCB
  publishes no impedance-controlled 6-layer stack-up at 0.8 mm, so the USB pair (0.13 / 0.15 mm, about 91 ohm with
  3313 outer prepreg) is **not impedance-controlled**.
- **Test pads (David, 2026-12-03):** "up to you"; they may go on the front under the panel (no parts there) if that
  helps the routing, and redundant ones may be cut; keys stay on the front and every real part on the back. As
  routed: all test pads stay on the back; one cut, TP8 (BOOT_MODE1, which R82's pad and the RECOVERY key also reach).

## Facts as drawn (updated 2026-12-02)

- **Power:** Adafruit #6092 (29.21 x 19.05 from Adafruit's PCB file; about
  3.25 mm with USB-C, terminal blocks and JST removed: 1.6 board and 0.2 of
  leftover solder are estimates, 1.45 is the SOT-23-5 buck's datasheet
  maximum). Wiring: Teensy VUSB pad -> VU; 3V -> Teensy 3.3V pin, with the
  VIN-VUSB pads cut and VIN unconnected; EN through the slide switch to GND
  is the power switch; cell -> BAT; a 1M/1M divider from BAT to A0. Not yet
  confirmed by David over the alternative (#6092 buck off, Pololu #5719 at
  3.7 V into VIN); `POWER='pololu'` draws that one: same 59.6 x 102.1 x
  16.19 body, the Pololu in the bottom row, the cell down to 4.5 x 36 x 75
  (~1,210 mAh).
- **microSD (David, 2026-12-02: no extender):** the card stays in the
  Teensy's own socket, which faces the back (the Teensy is turned over).
  The charger is raised (z 3.4 to 6.7 mm) so the card pushes out and slides
  out toward the bottom under it; the model checks that way is clear of
  everything left in the front once the back is off. The extender layout is
  still there as `SDX_EXT=True` (needs the 108.8 mm chin).
- **Opening:** screen down, three M2 x 10 socket-head screws out of the
  back (into M2 x 3 brass heat-set inserts in the front shell's posts,
  through the screen's holes), lift the back off; nothing else is undone,
  no screw is inside. The Teensy and the charger stay in the front on foam
  pads to the screen's back; the cell lies on its leads. The top-right
  corner (no screw: the Teensy's USB end is under that hole) is held by the
  right-wall hook ridge, now run into the corner.
- **Length:** 102.1 mm (screen plus walls). The charger fills the strip
  under the Teensy, so the jack (14.5 mm deep with its nose) sits below the
  cell, which is shortened from 85 to 78 mm. Keeping the 85 mm cell
  (~1,380 mAh) instead takes a 6.7 mm chin: 108.8 mm (`CHIN=None`).

## Update 2026-12-03 (David)

Version 1 "will mostly just be a dev kit": bring-up on a breadboard (Teensy
4.1, screen, #6092 charger and cell wired loose). A full case may come
later; the case model above stays in the repo as is, regenerable, but is
parked. So thickness, length or capacity, and the case-specific charger
fit below no longer block anything. The #6092 with its own buck stays the
default for the breadboard. Version 2 (the custom board) is to be "as thin
as we can, with still good battery life": the 0.8 mm board and 10.1 mm body.

## Parked with the case (were David's open items)

- **Thickness of version 1:** 16.2 mm as drawn (PSRAM fitted, the screen's
  microSD socket kept); 15.4 with the socket removed; 15.9 / 15.1 without
  PSRAM (the raised charger then sets the layer; the cell drops to 4.0 mm,
  ~1,120 mAh). Smaller savings: a 0.8 mm face skin, windows in the floor,
  foam instead of the 0.2 mm air gap.
- **Length or capacity:** 102.1 mm with a 78 mm cell (drawn) or 108.8 mm
  with the 85 mm cell.
- **Charger choice:** #6092 with its own buck (drawn) or #6092 + Pololu
  #5719 into VIN; both fit.
- **To measure when the parts arrive:** the screen's back parts (height and
  where they sit: the largest lever, up to 2.1 mm), whether the Teensy has
  PSRAM fitted, the Grove socket, the slide switch, a real cell close to
  4.5 x 36 x 78; the #6092 with its connectors off; where a latched card
  sits in the Teensy's socket and how far it throws the card out.
- **Known weak spot:** no screw at the top-right corner over the Teensy (the
  hook ridge holds that side, into the corner); a fourth screw costs ~6 mm
  of cell width.
- **Battery voltage:** with the #6092 buck the 3.3 V rail follows the cell
  down to about 3.0 V near empty (Adafruit's note); the Pololu option keeps
  3.7 V into VIN, so the Teensy's own regulator holds 3.3 V.

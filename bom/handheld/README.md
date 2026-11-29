# Hamnix handheld: bill of materials

`handheld-bom.csv` is generated: `python3 bom/tools/handheld_bom.py` reads the schematic's netlist
(`hardware/handheld/netlist.json`, from `hardware/scripts/handheld_design.py`), groups the fitted parts by their JLCPCB/LCSC
code and asks JLCPCB's parts interface for stock and the quantity-1 price on the day it runs. Parts that are bought
elsewhere (the RT1062 at DigiKey) and the parts that are not on the board (panel, cell, speaker, cell plug, printed
parts) carry the figures read on the date in their row. **Nothing has been ordered or quoted.**

Columns: refdes, part (value and what it does), qty per device, maker, maker part number, footprint, supplier, supplier
part, unit price (USD, quantity 1), stock seen, date seen, link, note (JLCPCB basic/extended, sourcing remarks).

State on 2026-11-29: 70 lines, 287 parts from JLCPCB's shelf plus the RT1062 from DigiKey (468 in stock; JLCPCB has 1,
so consign it or use JLCPCB's global sourcing). Every line has visible stock; the thinnest are L2 (382), J5 (881) and
U3/U4 (1,149). Parts total about USD 123 for one device (board fab and assembly not included).

`handheld-bom-draft.csv` is the phase-1 draft, kept for reference. Changes from it, all checked against stock the same
day: MAX98357A in TQFN-16 (C910544) instead of WLP-9 (easier to fit and inspect); TPS7A0230 in SOT-23-5 (C3747031,
22,369 in stock) instead of the 1 x 1 mm X2SON; TPS3840DL30 (C2862542) instead of TPS3839 (open drain with a reset-key
input); added ES8316 + AP2112K-1.8 (headphone driver for the 3-pole jack: the speaker amplifier's bridge-tied output cannot
drive headphones), PJ-3528S jack, two TPS22917 load switches (radio and card supply off by default), the Tag-Connect
debug footprint (no part), status and charge LEDs, and the JST SH housing and contacts for the cell plug. The vibration
motor was left out.

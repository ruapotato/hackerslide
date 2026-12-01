# Hamnix handheld: portrait concept (for comparison)

David asked (2026-11-29, after the first renders) whether the screen could be turned 90 degrees with a smaller
BlackBerry-style keyboard under it. This is that version as a **body and render concept only**: there is no schematic
or board change and no board layout for it yet. Both versions are renders of unbuilt designs.

![Portrait concept, hero render](../img/handheld/portrait_hero.jpg)

| | |
|---|---|
| ![On the desk: landscape design, portrait concept, Librem 5 stand-in, 300 mm rule](../img/handheld/portrait_desk.jpg) | ![Exploded](../img/handheld/portrait_explode.jpg) |
| Landscape design, portrait concept and a Librem 5 stand-in (render) | Exploded: shell, cell, board (concept blocks), key sheet with plunger caps, panel, front plate (render) |

![Side view with the thickness](../img/handheld/portrait_side.jpg)

## Side by side

| | Landscape (current design) | Portrait concept |
|---|---|---|
| Body | **92.0 x 102.5 x 10.1 mm** | **63.0 x 127.0 x 10.1 mm** |
| Screen | 3.5" 480 x 320 landscape | same panel upright, 320 x 480 |
| Console (6 x 13 font) | **80 x 24** | **53 x 36** |
| Keys | 50 keys (51 switches), 5 rows of 11 | **37 keys (38 switches), 4 rows of 10** |
| Key pitch / cap | 7.6 x 6.4 mm / 6.8 x 5.8 mm | **5.9 x 5.6 mm / 5.4 x 5.0 mm** |
| Key matrix | 5 x 10 (15 GPIO) | 4 x 10 (14 GPIO) |
| Digits, symbols | own number row; Sym layer | on Alt and Sym, BlackBerry style |
| Cell (Jauch 66 x 51.5 x 3.3) | under the panel, long side across | under the panel, **turned upright: fits** (panel 54.4 wide) |
| Main board | under the keys only, 88.6 x 43.5 mm, at Z 7.4 | under the keys **and** the panel's lower 20 mm, about 59.6 x 55.8 mm, at Z 3.4 |
| Under the board | 6.6 mm of room (3.0 used) | 2.6 mm: every part on that side must be 2.4 mm or less |
| Key stack above the board | 1.9 mm (switch, nub, sheet, deck) | 5.9 mm (switch, 4.2 mm plunger, sheet, deck) |
| Speaker | beside the cell under the panel | on the board's top, below the keys, grille in the front |

For comparison (makers' figures): BlackBerry Q10 119.6 x 66.8 x 10.35 mm; BlackBerry Bold 9900 115 x 66 x 10.5 mm;
KEYone 149.1 x 72.4 x 9.4 mm; Key2 151.4 x 71.8 x 8.5 mm; Librem 5 152 x 74 x 15 mm. The portrait concept is narrower
than all of them and about as tall as a Q10 plus a centimetre (the Q10's square screen is shorter than our 3.5" panel).

## Keyboard

```
 Q    W    E    R    T    Y    U    I    O    P
 A    S    D    F    G    H    J    K    L    Bksp
 Tab  Z    X    C    V    B    N    M    Sym  Enter
 Ctrl Alt  Shift [     Space      ] Fn  Esc  .
```

Laid out for the command line (David, 2026-11-30): Ctrl at the far left of the bottom row and Tab at the far left of
the row above, where a PC keyboard has them. Alt layer (orange on the caps): digits 1-0 on the top row, as on a PC
keyboard; the shell's most used punctuation on the home and bottom rows (`| - / ~ _ : ; ' "` and `\ < > $ * & , !`),
Del on Bksp, `` ` `` on Esc, `?` on `.`. Sym opens the rest (`( ) [ ] { } # @ + = % ^`). Fn: arrows on E/S/D/F,
Home/End/PgUp/PgDn, F1-F10 on the top row.
**Pitch 5.9 mm across** (the body's 59 mm between the walls, 10 columns) with 5.4 mm caps: inside the 5.5-6 mm of a
BlackBerry Bold or Q10 key, so it stays thumb-typeable; flat caps without the BlackBerry's sculpted frets, which a
printed cap could add.

## Software consequence

320 px across with the 6 x 13 console font gives **53 columns x 36 rows** instead of 80 x 24. Long lines wrap more
(ls -l, compiler messages, 80-column files); a 4 x 6 font would give 80 x 80 but is hard to read on a 3.5" panel. The
render's screen shows the 53 x 36 console (composited).

## What changes on the board

- **Outline and height:** a new outline (under the keys and the panel's lower 20 mm) and the board moves 4 mm lower in
  the body, so the parts under it must fit in 2.4 mm: two swaps from the current BOM, the backlight inductor (L3, 3.0 mm:
  a 1.5 mm part of the same value) and the cell plug (J2, 2.9 mm: a lower plug, or move it to the top side by the speaker).
- **Keyboard matrix:** 4 x 10 instead of 5 x 10 (one row line freed); 38 switches instead of 51.
- **Panel connector:** in portrait the panel's tail leaves its bottom short edge, toward the board: it folds back into the
  0.4 mm gap under the panel and round the board's top edge to J4 on the parts side. Still provisional until Displaytech's
  outline drawing is read, as in the landscape design.
- **Antenna and edges:** ESP32-C6 antenna on the right edge beside the keys; jack and USB-C at the bottom edge, microSD on
  the left, power key on the right, as now.
- **Schematic:** unchanged apart from the keyboard sheet and the two part swaps.

**Effort to re-place and re-route:** the scripts carry over (library, schematic, BGA fan-out, USB pair, plane stitching,
body model, renders); the placement table in `handheld_pcb.py` and the outline are new, which is about the work of the
first placement here. Routing starts again from zero either way: the landscape board was paused at 164 of 479 connections,
and its fast buses (FlexSPI, crystals) still need the hand routing that is planned for whichever layout David picks.

## Files

`hardware/scripts/handheld_portrait_layout.py` (dimensions, key layout), `mechanical/src/handheld_portrait.py` (body,
collision check clean over 66 pairs, stack 10.1 mm in both zones), `mechanical/render/handheld_portrait_scene.py` and
`handheld_portrait_screen.py` (renders; full-size stills in `~/Videos/hackerslide/handheld/portrait_*.png`).

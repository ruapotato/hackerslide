"""Hamnix handheld: the dimensions both the board script and the body model use (one place, so they cannot drift).

Frame: X across the device (left to right, seen from the front), Y up the device (0 = the bottom edge, where USB-C is),
Z through it (0 = the outside of the back shell, the screen faces +Z).  All in mm.

The device is a BlackBerry-style flat slab: a 3.5" 480 x 320 panel used in landscape above an 11-column keyboard.  The
battery lies under the panel; the main board lies under the keyboard, beside the battery (both rest on the back shell).
"""

BODY_W, BODY_H, BODY_T, CORNER_R, WALL = 92.0, 102.5, 10.1, 5.0, 1.5

# --- Z stack (David's thickness target about 10.1 mm; see docs/handheld/stack.md, written by mechanical/src/handheld.py)
BACK = 0.8                       # [est] back shell, printed
CELL_T, CELL_SWELL = 3.3, 0.3    # [ds] Jauch LP305166JH; swelling allowance [est]
PANEL_GAP = 0.2                  # [est] between cell and panel back (FPC fold, tolerance)
PANEL_T = 5.5                    # [ds] Displaytech DT035CTFT-IPS-SHB-PTS (panel, touch, cover lens)
PCB_T = 0.8                      # 4 layers (JLCPCB offers 0.8 mm 4-layer)
SWITCH_H = 0.35                  # [ds] G-Switch GT-TC066A-H0035
NUB = 0.2                        # [est] key nub under the membrane
MEMBRANE = 0.3                   # [est] printed TPU key sheet
DECK = 1.0                       # [est] front shell top skin over the keyboard; caps flush with its top
Z_CELL = BACK
Z_PANEL = BACK + CELL_T + CELL_SWELL + PANEL_GAP
Z_TOP = Z_PANEL + PANEL_T
Z_DECK = Z_TOP - DECK
Z_MEMBRANE = Z_DECK - 0.05 - MEMBRANE
Z_PCB_TOP = Z_MEMBRANE - NUB - SWITCH_H
Z_PCB = Z_PCB_TOP - PCB_T
UNDER_ROOM = Z_PCB - BACK        # height for the parts on the board's underside
assert abs(Z_TOP - BODY_T) < 1e-6, Z_TOP

# --- panel (landscape) and what lies under it
PANEL = dict(w=86.24, h=54.40)                          # [ds] outline
AA = dict(w=73.44, h=48.96)                             # [ds] active area of a 3.5" 320 x 480 (QD3525 spec; Displaytech same size)
PANEL_X0 = (BODY_W - PANEL['w']) / 2
PANEL_Y1 = BODY_H - 2.5
PANEL_Y0 = PANEL_Y1 - PANEL['h']
AA_X0 = PANEL_X0 + 4.4                                  # [est] the FPC side (right) has the wider border; drawing not published
AA_Y0 = PANEL_Y0 + (PANEL['h'] - AA['h']) / 2
CELL = dict(w=66.0, h=51.5)                             # [ds] Jauch LP305166JH
CELL_X0, CELL_Y0 = WALL + 0.5, PANEL_Y0 + 1.4
SPEAKER = dict(w=15.0, h=11.0, t=3.2)                   # [ds] PUI AS01508AO-WP-R, beside the cell under the panel
SPK_X0, SPK_Y0 = CELL_X0 + CELL['w'] + 3.0, PANEL_Y1 - 1.0 - SPEAKER['h']

# --- keyboard: 5 rows, 11 columns on the physical grid; 50 keys on a 5 x 10 matrix
PITCH_X, PITCH_Y = 7.6, 6.4
CAP_W, CAP_H = 6.8, 5.8
KEY_X0 = (BODY_W - 11 * PITCH_X) / 2
KEY_Y1 = PANEL_Y0 - 2.6                                 # top of the key field
ROWS = [
    ['Esc', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
    ['Tab', 'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
    ['Ctrl', 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', 'Bksp'],
    ['Shift', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', '.', 'Up', 'Enter'],
    ['Fn', 'Sym', ('Space', 6), 'Left', 'Down', 'Right'],
]
# second legend (Sym layer): the shell's punctuation within one key press
SYM = dict(zip('QWERTYUIOPASDFGHJKLZXCVBNM', '|~"\'{}[]<>&$/\\-_=+:!@#%^;,'))
SYM.update({'1': 'F1', '2': 'F2', '3': 'F3', '4': 'F4', '5': 'F5', '6': 'F6', '7': 'F7', '8': 'F8', '9': 'F9', '0': 'F10',
            '.': '?', 'Up': 'PgUp', 'Down': 'PgDn', 'Left': 'Home', 'Right': 'End', 'Bksp': 'Del', 'Esc': '`'})


def keys():
    """[{name, row, col (physical), x, y (centre), w (key widths), switches [(x, y)], mrow, mcol}]"""
    out = []
    for r, row in enumerate(ROWS):
        c = 0
        for k in row:
            name, w = (k if isinstance(k, tuple) else (k, 1))
            x = KEY_X0 + (c + w / 2) * PITCH_X
            y = KEY_Y1 - (r + 0.5) * PITCH_Y
            sw = [(x, y)] if w == 1 else [(x - (w / 2 - 1) * PITCH_X * 0.75, y), (x + (w / 2 - 1) * PITCH_X * 0.75, y)]
            out.append(dict(name=name, row=r, col=c, x=x, y=y, w=w, switches=sw, sym=SYM.get(name, '')))
            c += w
    # matrix: physical rows 0-3, columns 0-9 -> matrix (row, col); their 11th key -> matrix row 4, column = row;
    # physical row 4 (6 keys) -> matrix row 4, columns 4-9
    extra = 0
    for k in out:
        if k['row'] < 4 and k['col'] < 10:
            k['mrow'], k['mcol'] = k['row'], k['col']
        elif k['row'] < 4:
            k['mrow'], k['mcol'] = 4, k['row']
        else:
            k['mrow'], k['mcol'] = 4, 4 + extra
            extra += 1
    pos = [(k['mrow'], k['mcol']) for k in out]
    assert len(out) == 50 and len(set(pos)) == 50, len(out)
    return out


# --- main board (under the keyboard)
BOARD = dict(x0=WALL + 0.2, y0=WALL + 0.2, x1=BODY_W - WALL - 0.2, y1=PANEL_Y0 - 0.4, r=CORNER_R - WALL - 0.2)
USB_X, USB_CUT = 46.0, (9.2, 5.9)                       # USB-C centre; its board cut-out (w, depth from the edge)
JACK_X, JACK_Y, JACK_NOTCH = 2.5, 7.6, (7.6, 13.4)       # jack collar line, centre line; its notch at the left edge (w, depth):
                                                        # the collar (2.5 mm) then ends flush with the body's outside


def board_outline():
    """Board edge as a polygon (layout coordinates, counter-clockwise): rounded rectangle, USB-C cut-out in the bottom
    edge, jack notch in the left edge (which reaches into the bottom-left corner arc)."""
    import math
    b = BOARD
    x0, y0, x1, y1, r = b['x0'], b['y0'], b['x1'], b['y1'], b['r']
    jy, (jw, jd) = JACK_Y, JACK_NOTCH
    (uw, ud), ux = USB_CUT, USB_X
    pts = []

    def arc(cx, cy, a0, a1, n=8):
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts += [(ux - uw / 2, y0), (ux - uw / 2, y0 + ud), (ux + uw / 2, y0 + ud), (ux + uw / 2, y0)]
    arc(x1 - r, y0 + r, -90, 0)
    arc(x1 - r, y1 - r, 0, 90)
    arc(x0 + r, y1 - r, 90, 180)
    yb = jy - jw / 2
    a0 = 180 + math.degrees(math.asin((y0 + r - yb) / r)) if yb < y0 + r else 180
    pts += [(x0, jy + jw / 2), (x0 + jd, jy + jw / 2), (x0 + jd, yb)]
    if yb >= y0 + r:
        pts.append((x0, yb))
    arc(x0 + r, y0 + r, a0, 270)
    return pts


# KiCad page position of the layout origin: pcb x = PCB_X0 + x, pcb y = PCB_Y0 - y
PCB_X0, PCB_Y0 = 50.0, 150.0


def pcb(x, y):
    return PCB_X0 + x, PCB_Y0 - y


if __name__ == '__main__':
    print(f'body {BODY_W} x {BODY_H} x {Z_TOP:.2f}; board {BOARD}; room under the board {UNDER_ROOM:.2f}')
    print(f'z: panel {Z_PANEL:.2f}, pcb {Z_PCB:.2f}-{Z_PCB_TOP:.2f}, membrane {Z_MEMBRANE:.2f}, deck {Z_DECK:.2f}')
    for k in keys():
        print(k['name'], k['mrow'], k['mcol'], round(k['x'], 2), round(k['y'], 2))

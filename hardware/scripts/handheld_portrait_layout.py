"""Hamnix handheld, PORTRAIT layout (David's choice, 2026-11-29, decision 0010): the dimensions the board script, the body
model and the renders share.

The same 3.5" 320 x 480 panel turned upright at the top of a tall, narrow body, with a BlackBerry-style thumb keyboard
below it.  Frame as handheld_layout: X across, Y up (USB-C edge at 0), Z out.

The board is LOWER than in the landscape design so that it can also run under the panel (in the 20 mm the cell leaves
free there): parts under it at most 2.4 mm (ESP32-C6 module), and the keys reach the deck through 5.5 mm of key stack.
"""
import handheld_layout as LS     # shared part data (panel outline, cell, switch, thickness parts)

BODY_W, BODY_H, CORNER_R, WALL = 63.0, 135.0, 6.0, 1.5
EXTRA = 8.0                        # David, 2026-12-01: "Body 8 mm taller" - all of it between the keys and the panel (board room)
BACK, PCB_T, SWITCH_H, DECK = LS.BACK, LS.PCB_T, LS.SWITCH_H, LS.DECK
CELL_T, CELL_SWELL, PANEL_GAP, PANEL_T = LS.CELL_T, LS.CELL_SWELL, LS.PANEL_GAP, LS.PANEL_T
UNDER = 2.4 + 0.2                  # tallest part under the board (ESP32-C6-MINI-1, 2.4) plus air
Z_CELL = BACK
Z_PANEL = BACK + CELL_T + CELL_SWELL + PANEL_GAP           # 4.6
Z_TOP = Z_PANEL + PANEL_T                                  # 10.1
Z_PCB = BACK + UNDER                                       # 3.4
Z_PCB_TOP = Z_PCB + PCB_T                                  # 4.2: 0.4 mm below the panel's back
Z_DECK = Z_TOP - DECK
SHEET = 0.3                                                # printed key sheet carrying the key plungers
Z_SHEET = Z_DECK - 0.05 - SHEET
assert Z_PCB_TOP <= Z_PANEL - 0.3

PANEL = dict(w=LS.PANEL['h'], h=LS.PANEL['w'])             # 54.40 wide x 86.24 tall (portrait)
AA = dict(w=LS.AA['h'], h=LS.AA['w'])                      # 48.96 x 73.44
PANEL_X0 = (BODY_W - PANEL['w']) / 2
PANEL_Y1 = BODY_H - 2.5
PANEL_Y0 = PANEL_Y1 - PANEL['h']
AA_X0 = PANEL_X0 + (PANEL['w'] - AA['w']) / 2
AA_Y0 = PANEL_Y0 + 8.4                                     # [est] FPC end (bottom) has the wider border, as before
CELL = dict(w=LS.CELL['h'], h=LS.CELL['w'])                # the Jauch cell turned: 51.5 wide x 66.0 tall, under the panel's top
CELL_X0 = (BODY_W - CELL['w']) / 2
CELL_Y1 = PANEL_Y1 - 0.5
CELL_Y0 = CELL_Y1 - CELL['h']

PITCH_X, PITCH_Y = 5.9, 5.6
CAP_W, CAP_H = 5.4, 5.0
KEY_X0 = (BODY_W - 10 * PITCH_X) / 2
KEY_Y1 = PANEL_Y0 - 2.0 - EXTRA
ROWS = [
    ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
    ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', 'Bksp'],
    ['Tab', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', 'Sym', 'Enter'],
    ['Ctrl', 'Alt', 'Shift', ('Space', 4), 'Fn', 'Esc', '.'],
]
# Alt layer, for the command line (David, 2026-11-30): digits on the top row as on a PC keyboard; the shell's most used
# punctuation on the home and bottom rows (pipe, dash, slash, tilde, underscore, quotes, redirections, $ * &)
ALT = dict(Q='1', W='2', E='3', R='4', T='5', Y='6', U='7', I='8', O='9', P='0',
           A='|', S='-', D='/', F='~', G='_', H=':', J=';', K="'", L='"', Bksp='Del',
           Tab='\\', Z='<', X='>', C='$', V='*', B='&', N=',', M='!', Esc='`', **{'.': '?'})
# Fn layer: arrows on E/S/D/F, page and line moves, F1-F10 on the top row (not drawn on the caps)
KEY_Y0 = KEY_Y1 - len(ROWS) * PITCH_Y
SPEAKER = dict(w=15.0, h=11.0, t=3.2)                      # on top of the board, below the keys, firing through the front
SPK_X0, SPK_Y0 = 32.5, 2.2                                 # between the LEDs and the radio's antenna corner
BOARD = dict(x0=WALL + 0.2, y0=WALL + 0.2, x1=BODY_W - WALL - 0.2, y1=CELL_Y0 - 0.5)   # under keys and the panel's lower 20 mm


BOARD['r'] = CORNER_R - WALL - 0.2
USB_X, USB_CUT = 2.0 + 3.5 * 5.9, (9.2, 5.9)                          # USB-C off centre: the radio's antenna takes the bottom-right corner
JACK_X, JACK_Y, JACK_NOTCH = 2.5, 7.6, (7.6, 13.4)
USB_PAIR_X = KEY_X0 + 3.5 * PITCH_X                        # the USB pair runs up between the lands of key column 3
PCB_X0, PCB_Y0 = 50.0, 150.0
PCB_T = LS.PCB_T


def pcb(x, y):
    return PCB_X0 + x, PCB_Y0 - y


def board_outline():
    """rounded rectangle (top corners square: they lie under the panel), USB-C cut-out, jack notch"""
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
    pts += [(x1, y1), (x0, y1)]
    yb = jy - jw / 2
    a0 = 180 + math.degrees(math.asin((y0 + r - yb) / r)) if yb < y0 + r else 180
    pts += [(x0, jy + jw / 2), (x0 + jd, jy + jw / 2), (x0 + jd, yb)]
    if yb >= y0 + r:
        pts.append((x0, yb))
    arc(x0 + r, y0 + r, a0, 270)
    return pts


def keys():
    out = []
    for r, row in enumerate(ROWS):
        c = 0
        for k in row:
            name, w = (k if isinstance(k, tuple) else (k, 1))
            x = KEY_X0 + (c + w / 2) * PITCH_X
            y = KEY_Y1 - (r + 0.5) * PITCH_Y
            sw = [(x, y)] if w == 1 else [(x - (w / 2 - 1) * PITCH_X, y), (x + (w / 2 - 1) * PITCH_X, y)]
            out.append(dict(name=name, row=r, col=c, x=x, y=y, w=w, switches=sw, sym=ALT.get(name, ''),
                            mrow=r, mcol=c))     # matrix column = the physical column the key starts in
            c += w
    assert len({(k['mrow'], k['mcol']) for k in out}) == len(out)
    return out


if __name__ == '__main__':
    ks = keys()
    print(f'body {BODY_W} x {BODY_H} x {Z_TOP:.2f}; {len(ks)} keys, {sum(len(k["switches"]) for k in ks)} switches; '
          f'pitch {PITCH_X} x {PITCH_Y}; board {BOARD}; cell y {CELL_Y0:.1f}-{CELL_Y1:.1f}; keys y {KEY_Y0:.1f}-{KEY_Y1:.1f}')

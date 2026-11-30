"""Hamnix handheld, PORTRAIT CONCEPT (2026-11-29, for David to compare with the landscape design): dimensions only.

The same 3.5" 320 x 480 panel turned upright at the top of a tall, narrow body, with a BlackBerry-style thumb keyboard
below it.  No board layout yet: this module gives the body, panel, cell, board outline and key positions that
mechanical/src/handheld_portrait.py and the renders use.  Frame as handheld_layout: X across, Y up (USB-C edge at 0), Z out.

The board is LOWER than in the landscape design so that it can also run under the panel (in the 20 mm the cell leaves
free there): parts under it at most 2.4 mm (ESP32-C6 module), and the keys reach the deck through 5.5 mm of key stack.
"""
import handheld_layout as LS     # shared part data (panel outline, cell, switch, thickness parts)

BODY_W, BODY_H, CORNER_R, WALL = 63.0, 127.0, 6.0, 1.5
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
KEY_Y1 = PANEL_Y0 - 2.0
ROWS = [
    ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
    ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', 'Del'],
    ['Shift', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', 'Sym', 'Enter'],
    ['Fn', 'Alt', 'Ctrl', ('Space', 4), 'Esc', 'Tab', '.'],
]
# Alt layer, BlackBerry style: digits on W E R / S D F / Z X C, 0 on Space; the shell's punctuation on the rest
ALT = dict(Q='#', W='1', E='2', R='3', T='(', Y=')', U='_', I='-', O='+', P='@', A='*', S='4', D='5', F='6', G='/', H=':',
           J=';', K="'", L='"', Z='7', X='8', C='9', V='?', B='!', N=',', M='.', Space='0', Del='Bksp', Esc='`', Tab='|')
# Fn layer: arrows on E/S/D/F, page and line moves, F1-F10 on the top row (not drawn on the caps)
KEY_Y0 = KEY_Y1 - len(ROWS) * PITCH_Y
SPEAKER = dict(w=15.0, h=11.0, t=3.2)                      # on top of the board, below the keys, firing through the front
SPK_X0, SPK_Y0 = BODY_W - WALL - 3.5 - SPEAKER['w'], 2.2
BOARD = dict(x0=WALL + 0.2, y0=WALL + 0.2, x1=BODY_W - WALL - 0.2, y1=CELL_Y0 - 0.5)   # under keys and the panel's lower 20 mm


def keys():
    out = []
    for r, row in enumerate(ROWS):
        c = 0
        for k in row:
            name, w = (k if isinstance(k, tuple) else (k, 1))
            x = KEY_X0 + (c + w / 2) * PITCH_X
            y = KEY_Y1 - (r + 0.5) * PITCH_Y
            sw = [(x, y)] if w == 1 else [(x - (w / 2 - 0.75) * PITCH_X, y), (x + (w / 2 - 0.75) * PITCH_X, y)]
            out.append(dict(name=name, row=r, col=c, x=x, y=y, w=w, switches=sw, sym=ALT.get(name, '')))
            c += w
    return out


if __name__ == '__main__':
    ks = keys()
    print(f'body {BODY_W} x {BODY_H} x {Z_TOP:.2f}; {len(ks)} keys, {sum(len(k["switches"]) for k in ks)} switches; '
          f'pitch {PITCH_X} x {PITCH_Y}; board {BOARD}; cell y {CELL_Y0:.1f}-{CELL_Y1:.1f}; keys y {KEY_Y0:.1f}-{KEY_Y1:.1f}')

"""Sizes and layout of the development-kit parts, shared by devkit_assets.py (Pillow textures) and devkit_scene.py.

Plain Python (no Blender, no Pillow).  Millimetres.  Each board has its own frame: origin at the board's centre, X along
its length, Y across, Z up from the underside of the PCB.  Where a number comes from is said next to it; "approx." means
read off product photos at the stated outline, not from a drawing.  bom/devkit/README.md lists the sources.
"""

IN = 25.4
P = 2.54                      # header pitch

# ------------------------------------------------------------------------------------------------- Teensy 4.1 (PJRC)
# From PJRC's dimension drawing (pjrc.com/teensy/dimensions_teensy41.png): outline 60.96 x 17.78 x 1.57, rows 15.24
# apart, micro-USB 7.5 wide x 3.07 high x 5.0 deep standing 0.6 proud, USB host row of 5 at 11.43 mm from the first
# pin, Ethernet 2 x 3 at 2.0 mm pitch at 13.97, button at 41.66, the five-pad column at 45.72, PSRAM footprints under
# the far end.  The chips' sizes and the SD socket's length: approx., from PJRC's photo at the drawing's scale.
_X0 = -30.48 + 1.27           # x of the first pin (the drawing's datum) in the board's frame
TEENSY = dict(
    L=60.96, W=17.78, T=1.57,
    pins=24, row_y=0.3 * IN,             # pin rows at y = +-7.62
    usb=dict(x=-30.48, w=7.5, d=5.0, h=3.07, over=0.6),
    sd=dict(x1=30.9, l=12.6, w=14.2, h=1.85),                  # microSD socket on the +X end, card slot on the edge
    mcu=dict(x=-1.5, y=0.0, s=10.0, h=1.2),                    # MIMXRT1062DVJ6B, 196-ball BGA
    chips=[dict(x=-20.0, y=4.0, l=3.0, w=3.0, h=0.8),          # small QFNs and the W25Q64 flash: approx.
           dict(x=-12.0, y=-1.0, l=3.5, w=3.5, h=0.8),
           dict(x=10.5, y=-3.6, l=3.5, w=3.5, h=0.8),
           dict(x=6.5, y=5.2, l=2.6, w=2.0, h=0.7)],
    crystal=dict(x=6.6, y=3.6, l=3.2, w=2.5, h=0.8),
    button=dict(x=_X0 + 41.66, y=0.0, l=4.2, w=3.2, h=1.8),
    led=dict(x=-25.0, y=-5.5),
    host=dict(x=_X0 + 6.35, y=-4.45, n=5),                     # 5-pin USB host pads, a row along X (no header fitted)
    eth=dict(x=_X0 + 12.0, y=5.3, nx=2, ny=3, pitch=2.0),      # 2 x 3 2 mm Ethernet header (fitted on "Fully Loaded")
    side=dict(x=_X0 + 45.72, n=5),                             # VBAT, 3.3V, GND, Program, On/Off pads
    psram=[dict(x=_X0 + 49.91, y=0.0, l=5.3, w=5.3), dict(x=_X0 + 49.91 + 6.86, y=0.0, l=4.9, w=3.9)],
)

# ----------------------------------------------------------------------------------------- Feather nRF52840 Express
# Outline 50.8 x 22.86 (Adafruit: 51 x 23 x 7.2), 16- and 12-pin rows 0.8 in apart, blue PCB, micro-USB at one end:
# Adafruit's page and photos.  Hole positions are the usual Feather ones (not verified); parts approx.
# No logo or brand text is drawn.
FEATHER = dict(
    L=50.8, W=22.86, T=1.6,
    row_y=0.4 * IN, long_n=16, short_n=12, short_off=2,        # the 12-pin row starts 2 pitches in from the USB end
    usb=dict(x=-25.4, y=0.0, w=7.5, d=5.0, h=3.0, over=0.8),
    jst=dict(x=-19.5, y=-5.5, l=6.0, w=8.0, h=4.5),
    swd=dict(x=-3.0, y=1.0, l=6.4, w=3.6, h=2.0),
    module=dict(x=16.5, y=0.0, l=15.5, w=10.0, h=2.2),         # the nRF52840 module under its shield
    holes=[(-22.86, 8.89), (-22.86, -8.89), (22.86, 8.89), (22.86, -8.89)],
)

# ---------------------------------------------------------------------------------------- 3.5" ST7796U SPI module
# lcdwiki MSP3526 outline drawing (V1.0, 2023-04-15), the module the Hosyond listing matches: PCB 98.00 x 55.50 x 1.60;
# touch glass 84.96 x 55.50 starting 6.54 from the far end; active area 73.44 x 48.96 starting 9.65 from it; module
# 5.90 thick; holes 3.2 mm on 92.0 x 49.5; 14-pin header 2.00 in from the near end, pins 8.4 below the PCB.
# Landscape here, header at +X.  Black PCB as on lcdwiki's photos (Hosyond's colour not verified).
DISPLAY = dict(
    L=98.0, W=55.5, T=1.6,
    glass=dict(x0=-49.0 + 6.54, l=84.96, w=55.5, h=4.3),
    active=dict(cx=-49.0 + 9.65 + 73.44 / 2, l=73.44, w=48.96),
    va=dict(l=74.04, w=49.56),
    header=dict(x=49.0 - 2.0, n=14, below=8.4),
    holes=[(-46.0, 24.75), (-46.0, -24.75), (46.0, 24.75), (46.0, -24.75)],
    standoff=20.0,
    pins=['VCC', 'GND', 'LCD_CS', 'LCD_RST', 'LCD_RS', 'SDI', 'SCK', 'LED', 'SDO', 'CTP_SCL', 'CTP_RST', 'CTP_SDA',
          'CTP_INT', 'SD_CS'],
)

# ------------------------------------------------------------------------------------------- CardKB-type keyboard
# 84.0 x 54.0 x 6.3 (M5Stack's CardKB V1.1 page).  Key positions measured off M5Stack's product photo: rows of 12, 12,
# 11, 11 at 5.8 mm pitch, rows 12.1 mm apart, a 4-key cross at lower left, the 4-pin socket on the left edge.
# Plain legends; no maker's logo or web address.
KEYBOARD = dict(L=84.0, W=54.0, T=1.2, pitch=5.8,
                rows=[(-26.9, 16.5, ['Esc', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', 'Bksp']),
                      (-26.9, 4.7, ['Tab', 'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', 'fn']),
                      (-21.1, -7.9, ['Shift', 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', 'Enter']),
                      (-21.1, -20.0, ['Sym', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', ',', '.', 'Space'])],
                shifted={'1': '!', '2': '@', '3': '#', '4': '$', '5': '%', '6': '^', '7': '&', '8': '*', '9': '(',
                         '0': ')', 'Q': '{', 'W': '}', 'E': '[', 'R': ']', 'T': '/', 'Y': '\\', 'U': '|', 'I': '~',
                         'O': "'", 'P': '"', 'A': ';', 'S': ':', 'D': '`', 'F': '+', 'G': '-', 'H': '_', 'J': '=',
                         'K': '?', ',': '<', '.': '>'},
                arrows=dict(x=-33.2, y=-15.7, d=5.5),
                grove=dict(x=-38.5, y=7.5), mcu=dict(x=-35.5, y=-1.6), led=dict(x=-27.2, y=-5.2),
                hole=dict(x=-37.8, y=22.3, d=3.0), switch=4.4, radius=4.0)

# ------------------------------------------------------------------------------------------------- breadboard
BREADBOARD = dict(L=82.5, W=54.5, H=8.5)      # a half-size board (shown for wiring; not in the order)
BB_COLS = [-13.97, -11.43, -8.89, -6.35, -3.81, 3.81, 6.35, 8.89, 11.43, 13.97]    # y of columns a-j
TEENSY_ON_BB = -1.27          # the Teensy's 0.6 in rows sit in columns c and h

# ------------------------------------------------------------------------------------------------- layout on the mat
MAT = (420.0, 280.0, 2.0)
# (x, y, rotation in degrees) of each part's centre on the mat
LAYOUT = dict(
    display=(-55.0, 52.0, 0.0),
    keyboard=(-55.0, -58.0, 0.0),
    breadboard=(70.0, 8.0, 90.0),
    feather=(150.0, -10.0, 90.0),
    hostlead=(165.0, -100.0, 150.0),
)


def teensy_pins():
    """(x, y) of the 48 edge pins in the Teensy's frame."""
    t = TEENSY
    return [((i - (t['pins'] - 1) / 2) * P, s * t['row_y']) for s in (1, -1) for i in range(t['pins'])]


def feather_pins():
    f = FEATHER
    out = [((i - (f['long_n'] - 1) / 2) * P, f['row_y']) for i in range(f['long_n'])]
    out += [((i + f['short_off'] - (f['long_n'] - 1) / 2) * P, -f['row_y']) for i in range(f['short_n'])]
    return out


def keyboard_keys():
    """(label, x, y) of the 50 switches in the keyboard's frame."""
    k = KEYBOARD
    out = [(label, x0 + i * k['pitch'], y) for x0, y, row in k['rows'] for i, label in enumerate(row)]
    a = k['arrows']
    out += [('Up', a['x'], a['y'] + a['d']), ('Down', a['x'], a['y'] - a['d']),
            ('Left', a['x'] - a['d'], a['y']), ('Right', a['x'] + a['d'], a['y'])]
    return out


assert len(keyboard_keys()) == 50

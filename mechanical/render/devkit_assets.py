"""Textures for devkit_scene.py: the desk mat, the board tops and bottoms, the keyboard legends, the panel picture.

  python3 devkit_assets.py [OUT_DIR]      (Pillow; default $DK_ASSETS or /var/tmp/hackerslide-agent/render/devkit)

Drawn here, not photographed: green Teensy, dark Feather, white keyboard with plain legends.  No maker's logo or brand
text is drawn on any board.  The pads, traces and labels are decoration in plausible places, not the real artwork.
"""
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import devkit_parts as D        # noqa: E402
import devkit_screen            # noqa: E402

PX = 24                         # pixels per mm
DJ = '/usr/share/fonts/truetype/dejavu/'


def font(mm, bold=True, mono=False):
    name = ('DejaVuSansMono' if mono else 'DejaVuSans') + ('-Bold' if bold else '') + '.ttf'
    return ImageFont.truetype(DJ + name, max(6, int(mm * PX)))


class Canvas:
    """A board picture in the board's frame: origin at the centre, y up."""

    def __init__(self, L, W, colour):
        self.L, self.W = L, W
        self.im = Image.new('RGB', (int(L * PX), int(W * PX)), colour)
        self.d = ImageDraw.Draw(self.im)

    def p(self, x, y):
        return ((x + self.L / 2) * PX, (self.W / 2 - y) * PX)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        a, b = self.p(x0, y1), self.p(x1, y0)
        self.d.rectangle((*a, *b), fill=fill, outline=outline, width=width)

    def circle(self, x, y, r, fill=None, outline=None, width=1):
        cx, cy = self.p(x, y)
        self.d.ellipse((cx - r * PX, cy - r * PX, cx + r * PX, cy + r * PX), fill=fill, outline=outline, width=width)

    def line(self, pts, fill, width_mm):
        self.d.line([self.p(*q) for q in pts], fill=fill, width=max(1, int(width_mm * PX)), joint='curve')

    def text(self, x, y, s, size, fill, anchor='mm', bold=True, mono=False, rot=0):
        if rot:
            f = font(size, bold, mono)
            w, h = int(f.getlength(s)) + 4, int(size * PX * 1.3)
            t = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(t).text((w / 2, h / 2), s, font=f, fill=fill, anchor='mm')
            t = t.rotate(rot, expand=True)
            cx, cy = self.p(x, y)
            self.im.paste(t, (int(cx - t.width / 2), int(cy - t.height / 2)), t)
        else:
            self.d.text(self.p(x, y), s, font=font(size, bold, mono), fill=fill, anchor=anchor)

    def save(self, path):
        self.im.save(path)


def traces(c, rng, colour, n, box, width=0.18):
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        pts = [(x, y)]
        for _ in range(rng.randint(2, 4)):
            if rng.random() < 0.5:
                x = min(x1, max(x0, x + rng.uniform(-8, 8)))
            else:
                y = min(y1, max(y0, y + rng.uniform(-4, 4)))
            pts.append((x, y))
        c.line(pts, colour, width)
        c.circle(*pts[-1], 0.3, fill=colour)


def pad_ring(c, x, y, gold=(200, 160, 70)):
    c.circle(x, y, 0.85, fill=gold)
    c.circle(x, y, 0.45, fill=(20, 20, 20))


def mat(out):
    """A dark green-grey self-healing cutting mat with a 10 mm grid, finer 5 mm ticks on the edges."""
    L, W, _ = D.MAT
    s = 8
    im = Image.new('RGB', (int(L * s), int(W * s)), (30, 46, 42))
    d = ImageDraw.Draw(im)
    rng = random.Random(3)
    for _ in range(30000):                      # mottled surface
        x, y = rng.randrange(im.width), rng.randrange(im.height)
        v = rng.randint(-6, 6)
        d.point((x, y), fill=(30 + v, 46 + v, 42 + v))
    for i in range(0, int(L) + 1, 10):
        d.line(((i * s, 0), (i * s, im.height)), fill=(64, 88, 80) if i % 50 else (96, 124, 112), width=2 if i % 50 else 3)
    for j in range(0, int(W) + 1, 10):
        d.line(((0, j * s), (im.width, j * s)), fill=(64, 88, 80) if j % 50 else (96, 124, 112), width=2 if j % 50 else 3)
    f = ImageFont.truetype(DJ + 'DejaVuSans.ttf', 22)
    for i in range(10, int(L), 10):
        d.text((i * s, 6), str(i), font=f, fill=(110, 138, 126), anchor='mt')
    im.save(out)


def teensy(top, bottom):
    t = D.TEENSY
    rng = random.Random(41)
    green, trace, silk, gold = (22, 98, 52), (34, 122, 66), (235, 238, 230), (205, 165, 80)
    c = Canvas(t['L'], t['W'], green)
    traces(c, rng, trace, 60, (-28, -6, 28, 6))
    for x, y in D.teensy_pins():
        pad_ring(c, x, y, gold)
    h = t['host']
    for i in range(h['n']):
        pad_ring(c, h['x'] + i * D.P, h['y'], gold)
    for i in range(t['side']['n']):
        pad_ring(c, t['side']['x'], (2 - i) * D.P, gold)
    e = t['eth']
    c.rect(e['x'] - 1.6, e['y'] - 2 * e['pitch'] - 1.6, e['x'] + e['pitch'] + 1.6, e['y'] + 1.6, outline=silk, width=3)
    # the row along +Y (GND, 0-12, 3.3V, 24-32) and the row along -Y (VIN, GND, 3.3V, 23-14, 13, GND, 41-33), from the USB end
    up = ['G'] + [str(i) for i in range(13)] + ['3V'] + [str(i) for i in range(24, 33)]
    dn = ['VIN', 'G', '3V'] + [str(i) for i in range(23, 12, -1)] + ['G'] + [str(i) for i in range(41, 32, -1)]
    pins = D.teensy_pins()
    for (x, y), s_ in zip(pins[:24], up):
        c.text(x, y - 1.6, s_, 0.8, silk)
    for (x, y), s_ in zip(pins[24:], dn):
        c.text(x, y + 1.6, s_, 0.8, silk)
    c.text(-7.0, -5.0, 'Teensy 4.1', 1.0, silk)
    c.save(top)
    b = Canvas(t['L'], t['W'], green)
    traces(b, rng, trace, 50, (-28, -6, 28, 6))
    for x, y in pins:
        pad_ring(b, x, y, gold)
    for p in t['psram']:
        for k in range(4):
            for sgn in (-1, 1):
                x = p['x'] + (k - 1.5) * 1.27
                b.rect(x - 0.3, sgn * (p['w'] / 2 + 0.9) - 0.7, x + 0.3, sgn * (p['w'] / 2 + 0.9) + 0.7, fill=gold)
    for i in range(5):
        b.rect(-26 + i * 2.54 - 0.6, -0.9, -26 + i * 2.54 + 0.6, 0.9, fill=gold)
    b.save(bottom)


def breadboard(out):
    """A half-size solderless breadboard: 30 rows of a-e / f-j, a power-rail pair on each long side."""
    bb = D.BREADBOARD
    c = Canvas(bb['L'], bb['W'], (236, 234, 226))
    hole, red, blue, ink = (60, 60, 62), (200, 50, 50), (50, 80, 190), (120, 120, 120)
    for r in range(30):
        x = (r - 14.5) * D.P
        for y in D.BB_COLS:
            c.rect(x - 0.5, y - 0.5, x + 0.5, y + 0.5, fill=hole)
        if r % 5 == 4 or r == 0:
            c.text(x, D.BB_COLS[0] - 2.2, str(r + 1), 1.0, ink, bold=False)
    for sgn in (-1, 1):
        for y in (sgn * 20.6, sgn * 23.14):
            for r in range(25):
                x = (r + r // 5 - 14.0) * D.P
                c.rect(x - 0.5, y - 0.5, x + 0.5, y + 0.5, fill=hole)
        c.line([(-38, sgn * 18.9), (38, sgn * 18.9)], red if sgn > 0 else blue, 0.3)
        c.line([(-38, sgn * 24.9), (38, sgn * 24.9)], blue if sgn > 0 else red, 0.3)
    c.rect(-40, -1.0, 40, 1.0, fill=(214, 212, 204))
    for y, ch in zip(D.BB_COLS, 'abcdefghij'):
        c.text(-38.8, y, ch, 1.0, ink, bold=False)
    c.save(out)


def feather(top):
    f = D.FEATHER
    rng = random.Random(52840)
    base, trace, silk, gold = (22, 52, 120), (34, 68, 144), (236, 238, 236), (205, 165, 80)
    c = Canvas(f['L'], f['W'], base)
    traces(c, rng, trace, 50, (-24, -9, 24, 9))
    for x, y in D.feather_pins():
        pad_ring(c, x, y, gold)
    for x, y in f['holes']:
        c.circle(x, y, 1.9, fill=gold)
        c.circle(x, y, 1.25, fill=(10, 10, 10))
    names = ['RST', '3V', 'AREF', 'GND', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'SCK', 'MO', 'MI', 'RX', 'TX', 'DFU']
    for (x, y), s_ in zip(D.feather_pins()[:16], names):
        c.text(x, y - 1.7, s_, 0.7, silk)
    names2 = ['BAT', 'EN', 'USB', '13', '12', '11', '10', '9', '6', '5', 'SCL', 'SDA']
    for (x, y), s_ in zip(D.feather_pins()[16:], names2):
        c.text(x, y + 1.7, s_, 0.7, silk)
    c.text(4.0, -4.6, 'nRF52840 Express', 0.9, silk)
    c.save(top)


SPECIAL = {'Esc': ('box', 'Esc'), 'Tab': ('box', 'Tab'), 'Bksp': ('box', '\u232b'), 'fn': ('fill', 'fn'),
           'Shift': ('fill', '\u21e7'), 'Sym': ('fill', 'Sym'), 'Enter': ('plain', '\u21b5'), 'Space': ('plain', 'SPACE')}


def keyboard(top):
    """White board, black legends printed above each switch as on the CardKB: a big letter, its shifted symbol small
    at the upper right; the special keys boxed or inverted.  No logo, no web address."""
    k = D.KEYBOARD
    white, ink, grey = (240, 241, 238), (22, 22, 26), (200, 202, 198)
    c = Canvas(k['L'], k['W'], white)
    ly = 5.4                                          # legend centre above the switch centre
    for label, x, y in D.keyboard_keys():
        c.rect(x - 2.6, y - 2.6, x + 2.6, y + 2.6, outline=grey, width=2)
        if label in ('Up', 'Down', 'Left', 'Right'):
            continue
        kind, text = SPECIAL.get(label, ('key', label))
        if kind == 'key':
            c.text(x - 0.3, y + ly, text, 3.0, ink)
            if label in k['shifted']:
                c.text(x + 1.9, y + ly + 1.3, k['shifted'][label], 1.5, ink)
        elif kind == 'box':
            c.rect(x - 2.6, y + ly - 1.5, x + 2.6, y + ly + 1.5, outline=ink, width=4)
            c.text(x, y + ly, text, 1.7 if len(text) > 1 else 2.6, ink)
        elif kind == 'fill':
            c.rect(x - 2.6, y + ly - 1.6, x + 2.6, y + ly + 1.6, fill=ink)
            c.text(x, y + ly, text, 1.8 if len(text) > 1 else 2.8, white)
        else:
            c.text(x, y + ly, text, 3.0 if len(text) == 1 else 1.3, ink)
    a = k['arrows']
    for dx, dy, ch in ((0, 1, '\u25b2'), (0, -1, '\u25bc'), (-1, 0, '\u25c0'), (1, 0, '\u25b6')):
        c.text(a['x'] + dx * 2.6, a['y'] + dy * 2.6, ch, 1.4, ink)
    h = k['hole']
    c.circle(h['x'], h['y'], h['d'] / 2 + 0.6, fill=(205, 205, 200))
    c.circle(h['x'], h['y'], h['d'] / 2, fill=(15, 15, 15))
    for i in range(6):                                 # the ISP pads along the bottom edge
        c.circle(-35.5 + i * 2.54, -25.4, 0.7, fill=(205, 165, 80))
    c.text(30.0, -25.2, 'I2C 0x5F', 1.6, ink)
    c.save(top)


def display_back(out):
    """The module's black PCB, seen at its ends beyond the glass: the header's pin names, the mounting holes."""
    m = D.DISPLAY
    black, silk, gold = (16, 17, 19), (232, 232, 226), (205, 165, 80)
    c = Canvas(m['L'], m['W'], black)
    hx = m['header']['x']
    for i, s_ in enumerate(m['pins']):
        y = (6.5 - i) * D.P
        pad_ring(c, hx, y, gold)
        c.text(hx - 1.5, y, s_, 0.55, silk, anchor='rm')
    for x, y in m['holes']:
        c.circle(x, y, 2.35, fill=gold)
        c.circle(x, y, 1.6, fill=(12, 12, 12))
    c.save(out)


def main(out):
    os.makedirs(out, exist_ok=True)
    mat(os.path.join(out, 'mat.png'))
    teensy(os.path.join(out, 'teensy-top.png'), os.path.join(out, 'teensy-bottom.png'))
    feather(os.path.join(out, 'feather-top.png'))
    keyboard(os.path.join(out, 'keyboard-top.png'))
    breadboard(os.path.join(out, 'breadboard-top.png'))
    display_back(os.path.join(out, 'display-pcb.png'))
    devkit_screen.main(os.path.join(out, 'screen.png'))
    print('\n'.join(sorted(os.listdir(out))))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('DK_ASSETS', '/var/tmp/hackerslide-agent/render/devkit'))

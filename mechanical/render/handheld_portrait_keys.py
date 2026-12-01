"""Picture of the portrait keyboard layout (for David's review): every key at its position and size, main legend in
white, Alt layer in orange.  python3 handheld_portrait_keys.py OUT.png   (Pillow)"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'hardware', 'scripts'))
import handheld_portrait_layout as L  # noqa: E402

PX = 22                                   # pixels per mm
DJ = '/usr/share/fonts/truetype/dejavu/'


def main(out):
    keys = L.keys()
    x0, x1 = L.KEY_X0 - 2, L.KEY_X0 + 10 * L.PITCH_X + 2
    y1, y0 = L.KEY_Y1 + 2, L.KEY_Y0 - 9
    W, H = int((x1 - x0) * PX), int((y1 - y0) * PX)
    im = Image.new('RGB', (W, H), (24, 26, 30))
    d = ImageDraw.Draw(im)
    big = ImageFont.truetype(DJ + 'DejaVuSans-Bold.ttf', int(1.9 * PX))
    mid = ImageFont.truetype(DJ + 'DejaVuSans-Bold.ttf', int(1.25 * PX))
    sm = ImageFont.truetype(DJ + 'DejaVuSans-Bold.ttf', int(1.15 * PX))
    note = ImageFont.truetype(DJ + 'DejaVuSans.ttf', int(1.15 * PX))
    p = lambda x, y: ((x - x0) * PX, (y1 - y) * PX)
    for k in keys:
        w = k['w'] * L.PITCH_X - (L.PITCH_X - L.CAP_W)
        a, b = p(k['x'] - w / 2, k['y'] + L.CAP_H / 2), p(k['x'] + w / 2, k['y'] - L.CAP_H / 2)
        d.rounded_rectangle((*a, *b), radius=int(0.8 * PX), fill=(58, 61, 68), outline=(90, 94, 102), width=2)
        cx, cy = p(k['x'], k['y'])
        name = {'Shift': 'Shift', 'Enter': 'Enter', 'Space': 'Space'}.get(k['name'], k['name'])
        f = big if len(name) == 1 else mid
        d.text((cx, cy + 0.5 * PX), name, font=f, fill=(235, 235, 230), anchor='mm')
        if k['sym']:
            d.text((cx, cy - 1.6 * PX), k['sym'], font=sm, fill=(245, 160, 50), anchor='mm')
    d.text((0.8 * PX, H - 6.2 * PX), f'{len(keys)} keys, pitch {L.PITCH_X} x {L.PITCH_Y} mm, caps {L.CAP_W} x {L.CAP_H} mm '
           '(0.35 mm switches under a printed key sheet)', font=note, fill=(200, 200, 195))
    d.text((0.8 * PX, H - 4.2 * PX), 'orange: Alt layer (digits on the top row, command-line punctuation). Sym: ( ) [ ] { } # @ + = % ^', font=note,
           fill=(245, 160, 50))
    d.text((0.8 * PX, H - 2.2 * PX), 'Fn: arrows on E S D F, Home/End/PgUp/PgDn, F1-F10 on the top row. Proposal for David.',
           font=note, fill=(200, 200, 195))
    im.save(out)


if __name__ == '__main__':
    main(sys.argv[1])

"""Pictures for handheld_desk_scene.py: the phone's lock screen and the ruler's face.

  python3 handheld_desk_assets.py OUT_DIR        (Pillow; Blender imports only the ruler constants)

phone_screen.png: a generic lock screen for the Librem 5 stand-in (720 x 1440, the panel's resolution): a gradient, a
status bar of plain shapes, a clock, a date and a swipe bar.  No logo, no maker's icons.
ruler.png: the face of a 300 mm steel rule, 20 px per mm, millimetre ticks along the top edge, numbered every 10 mm,
zero 10 mm in from the left end.
"""
import os
import sys

SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

RULER_MM, RULER_W_MM, ZERO_MM, PX = 300, 30, 10, 20


def phone_screen(out):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 720, 1440
    im = Image.new('RGB', (W, H))
    top, bot = (28, 52, 92), (70, 28, 74)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    # soft blobs in the wallpaper
    over = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    o = ImageDraw.Draw(over)
    o.ellipse((-260, 820, 520, 1600), fill=(120, 70, 160, 60))
    o.ellipse((300, 180, 1000, 880), fill=(60, 120, 190, 50))
    im = Image.alpha_composite(im.convert('RGBA'), over).convert('RGB')
    d = ImageDraw.Draw(im)
    ink = (236, 238, 242)
    f = ImageFont.truetype
    d.text((28, 22), '10:42', font=f(BOLD, 30), fill=ink)
    # signal bars, a wifi fan, a battery
    x = W - 210
    for i in range(4):
        d.rectangle((x + i * 14, 50 - i * 8 - 8, x + i * 14 + 9, 50), fill=ink)
    cx, cy = W - 122, 52
    for r in (30, 20, 10):
        d.pieslice((cx - r, cy - r, cx + r, cy + r), 225, 315, fill=ink)
        d.pieslice((cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5), 225, 315, fill=(28, 52, 92))
    d.rounded_rectangle((W - 80, 28, W - 34, 52), 5, outline=ink, width=3)
    d.rectangle((W - 33, 35, W - 29, 45), fill=ink)
    d.rectangle((W - 75, 33, W - 46, 47), fill=ink)
    d.text((W / 2, 380), '10:42', font=f(SANS, 190), fill=ink, anchor='mm')
    d.text((W / 2, 520), 'Sunday 29 November', font=f(SANS, 40), fill=(210, 214, 224), anchor='mm')
    d.rounded_rectangle((W / 2 - 110, H - 70, W / 2 + 110, H - 58), 6, fill=(220, 222, 230))
    d.ellipse((W / 2 - 36, H - 210, W / 2 + 36, H - 138), outline=ink, width=4)
    d.rectangle((W / 2 - 12, H - 180, W / 2 + 12, H - 158), fill=ink)
    d.arc((W / 2 - 10, H - 196, W / 2 + 10, H - 168), 180, 360, fill=ink, width=4)
    im.save(out)


def ruler(out):
    from PIL import Image, ImageDraw, ImageFont
    W, H = (RULER_MM) * PX, RULER_W_MM * PX
    im = Image.new('RGB', (W, H), (182, 186, 190))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(BOLD, int(3.4 * PX))
    ink = (18, 18, 20)
    for mm in range(0, RULER_MM - ZERO_MM - 4):
        x = (ZERO_MM + mm) * PX
        n = 7.5 if mm % 10 == 0 else 5.0 if mm % 5 == 0 else 3.0
        d.rectangle((x - 2, 0, x + 2, int(n * PX)), fill=ink)
        if mm % 10 == 0:
            d.text((x, int(10.5 * PX)), str(mm), font=font, fill=ink, anchor='mm')
    d.text((int(4 * PX), int(22 * PX)), 'mm', font=ImageFont.truetype(SANS, int(3 * PX)), fill=ink, anchor='lm')
    im.save(out)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    phone_screen(os.path.join(sys.argv[1], 'phone_screen.png'))
    ruler(os.path.join(sys.argv[1], 'ruler.png'))

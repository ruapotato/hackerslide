"""The picture on the development kit's 3.5" panel in the renders: a Hamnix Micro shell session.

  python3 devkit_screen.py OUT.png [FONT_H]      (Pillow)

Drawn the way the OS's text screen (firmware/drivers/display/textcon.ad) draws: 480 x 320 landscape, cells of 8 x 16
pixels (the public-domain font8x8 the OS links, every row doubled), so 60 columns by 20 rows, black on white.  FONT_H is
firmware/third_party/font8x8/font8x8_basic.h of the Hamnix Micro source (default $HM_FONT, else the agent's checkout).
The picture is scaled 3x with square pixels so the panel's pixels show in a close-up.

COMPOSITED FOR THE RENDER: the Teensy 4.1 port has not run on hardware and no display driver is bound on that board
yet.  The commands and the shape of their output are the shell's real ones (docs/tour.md of the OS, run on the
Feather); the board name is the one boards/teensy41/board.ad returns.  (ps is left out: its rows are 60 to 62
columns wide, so on a 60-column screen the longer process names wrap onto the next line.)
"""
import os
import re
import sys

from PIL import Image

COLS, ROWS, CW, CH = 60, 20, 8, 16
SCALE = 3
FONT = os.environ.get('HM_FONT', '/var/tmp/hackerslide-agent/os/firmware/third_party/font8x8/font8x8_basic.h')

SESSION = r"""hamsh$ cat /proc/version
Hamnix Micro 0.8 (Teensy 4.1 (NXP i.MX RT1062))
hamsh$ echo hello from the teensy > /tmp/note
hamsh$ echo a second line >> /tmp/note
hamsh$ cat /tmp/note | tr a-z A-Z
HELLO FROM THE TEENSY
A SECOND LINE
hamsh$ wc < /tmp/note
2 7 36
hamsh$ rm /tmp/note
hamsh$ ls /
tmp
etc
home
dev
bin
proc
srv
fd
hamsh$ """


def glyphs(path):
    """The 128 glyphs of font8x8_basic.h: eight bytes each, bit 0 the left-most pixel."""
    rows = re.findall(r'\{([^{}]*)\}', open(path).read().split('font8x8_basic[128][8]', 1)[1])
    return [[int(v, 16) for v in r.split(',') if v.strip()] for r in rows[:128]]


def main(out, font_path=FONT):
    g = glyphs(font_path)
    ink, paper = (18, 18, 22), (246, 246, 240)          # "black on white", as textcon draws it
    im = Image.new('RGB', (COLS * CW, ROWS * CH), paper)
    px = im.load()
    lines = SESSION.split('\n')
    lines = lines[-ROWS:]
    for row, line in enumerate(lines):
        for col, ch in enumerate(line[:COLS]):
            bits = g[ord(ch) & 0x7F]
            for y in range(8):
                for x in range(8):
                    if bits[y] >> x & 1:
                        for dy in (0, 1):
                            px[col * CW + x, row * CH + y * 2 + dy] = ink
    cx, cy = len(lines[-1]), len(lines) - 1             # the cursor: an inverse cell after the prompt
    for y in range(CH):
        for x in range(CW):
            px[cx * CW + x, cy * CH + y] = ink
    im.resize((COLS * CW * SCALE, ROWS * CH * SCALE), Image.NEAREST).save(out)


if __name__ == '__main__':
    main(sys.argv[1], *sys.argv[2:3])

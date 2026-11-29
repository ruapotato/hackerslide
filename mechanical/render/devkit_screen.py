"""The picture on the development kit's 3.5" panel in the renders: a Hamnix Micro shell session.

  python3 devkit_screen.py OUT.png      (Pillow)

Drawn as the OS's graphics plan (docs/graphics-plan.md of the OS, branch gfxreview) lays out the console for this
panel: landscape 480 x 320, the X11 misc-fixed 6 x 13 font (public domain; read from the system's
/usr/share/fonts/X11/misc/6x13.pcf.gz, or $DK_FONT), so 80 x 24 cells, light text on a dark ground (the plan gives the
text screen colours).  The picture is scaled 3x with square pixels so the panel's pixels show in a close-up.

COMPOSITED FOR THE RENDER: the Teensy 4.1 port has not run on hardware, no display driver is bound on that board yet,
and the 6 x 13 console is a plan (today's text screen draws 8 x 16 cells, 60 x 20, black on white).  The commands and
the shape of their output are the shell's real ones (docs/tour.md of the OS, run on the Feather); the board name is
the one boards/teensy41/board.ad returns.
"""
import gzip
import os
import sys

from PIL import Image, PcfFontFile

COLS, ROWS, CW, CH = 80, 24, 6, 13
W, H = 480, 320
SCALE = 3
FONT = os.environ.get('DK_FONT', '/usr/share/fonts/X11/misc/6x13.pcf.gz')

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
    """Cell bitmaps (6 x 13, mode 1) of the PCF font, by character code."""
    f = PcfFontFile.PcfFontFile(gzip.open(path) if path.endswith('.gz') else open(path, 'rb'))
    return {i: g[3] for i, g in enumerate(f.glyph) if g}


def main(out, font_path=FONT):
    g = glyphs(font_path)
    ink, paper = (214, 218, 210), (12, 15, 20)        # one colour: the shell prints no colour codes
    im = Image.new('RGB', (W, H), paper)
    lines = SESSION.split('\n')[-ROWS:]
    x0, y0 = 0, (H - ROWS * CH) // 2                    # 24 rows of 13 leave 8 pixel rows: 4 above, 4 below
    for row, line in enumerate(lines):
        assert len(line) <= COLS, line
        for col, ch in enumerate(line):
            gl = g.get(ord(ch))
            if gl is None or ch == ' ':
                continue
            im.paste(Image.new('RGB', gl.size, ink), (x0 + col * CW, y0 + row * CH), gl)
    cx, cy = len(lines[-1]), len(lines) - 1             # the cursor: a block after the prompt
    im.paste(ink, (x0 + cx * CW, y0 + cy * CH, x0 + cx * CW + CW, y0 + cy * CH + CH))
    im.resize((W * SCALE, H * SCALE), Image.NEAREST).save(out)


if __name__ == '__main__':
    main(sys.argv[1])

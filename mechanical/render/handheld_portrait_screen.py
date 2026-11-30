"""The picture on the PORTRAIT concept's panel: the same 6 x 13 console upright, 320 x 480 px = 53 columns x 36 rows.

  python3 handheld_portrait_screen.py OUT.png

Drawn by devkit_screen.py (X11 misc-fixed 6 x 13, light on dark, scaled 3x) with the panel turned: 53 x 36 instead of
80 x 24.  COMPOSITED FOR THE RENDER: the device is not built; commands and output shapes are the shell's real ones.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import devkit_screen as D  # noqa: E402

D.COLS, D.ROWS, D.W, D.H = 53, 36, 320, 480
D.SESSION = r"""hamsh$ cat /proc/version
Hamnix Micro 0.8 (Hamnix handheld (NXP i.MX RT1062))
hamsh$ cat /dev/battery
1200 mAh, 91%, discharging
hamsh$ ls /dev
cons
keyboard
draw
audio
sd0
net
battery
hamsh$ bind /dev/sd0 /mnt/card
hamsh$ ls /mnt/card
notes
src
music
hamsh$ cat /mnt/card/notes/todo
- port the keyboard driver to 4 x 10
- 53 columns: wrap ls -l
- try the radio on the bus
hamsh$ echo 53 by 36 > /tmp/size
hamsh$ cat /tmp/size | tr a-z A-Z
53 BY 36
hamsh$ wc < /mnt/card/notes/todo
3 18 72
hamsh$ ps
  1 init
  2 hamsh
  7 kbd
  9 netd
hamsh$ date
Sun Nov 29 18:04:11 2026
hamsh$ """

if __name__ == '__main__':
    D.main(sys.argv[1])

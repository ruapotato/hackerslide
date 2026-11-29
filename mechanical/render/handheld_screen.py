"""The picture on the handheld's panel in the renders: an 80 x 24 Hamnix Micro shell, light on dark.

  python3 handheld_screen.py OUT.png

Same drawing as devkit_screen.py (480 x 320 landscape, X11 misc-fixed 6 x 13, scaled 3x); only the session differs.
COMPOSITED FOR THE RENDER: the handheld is not built; the commands and the shape of their output are the shell's real ones
(docs/tour.md of the OS), the board line is what a port to this board would print.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import devkit_screen as D  # noqa: E402

D.SESSION = r"""hamsh$ cat /proc/version
Hamnix Micro 0.8 (Hamnix handheld (NXP i.MX RT1062))
hamsh$ ls /dev
cons
keyboard
draw
audio
sd0
net
hamsh$ cat /dev/battery
1200 mAh, 87%, discharging
hamsh$ echo plan 9 in a pocket > /tmp/note
hamsh$ cat /tmp/note | tr a-z A-Z
PLAN 9 IN A POCKET
hamsh$ bind /dev/sd0 /mnt/card
hamsh$ ls /mnt/card
notes
src
hamsh$ wc < /tmp/note
1 5 19
hamsh$ """

if __name__ == '__main__':
    D.main(sys.argv[1])

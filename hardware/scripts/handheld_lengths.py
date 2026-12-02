"""Routed length of the handheld's fast buses (FlexSPI NOR, FlexSPI2 PSRAM, USB, card), per net and the spread per bus.

  python3 handheld_lengths.py [BOARD.kicad_pcb]      (system python: pcbnew)

Length = all track segments of the net (a through via counts its board thickness, 0.8 mm).  Branches (two PSRAMs on one
bus) are summed, so for those nets the number is the total copper, a fair proxy for the spread between nets.
"""
import os
import sys
from collections import defaultdict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BUSES = {'FlexSPI NOR': ['FLASH_SCK', 'FLASH_CS', 'FLASH_D0', 'FLASH_D1', 'FLASH_D2', 'FLASH_D3'],
         'FlexSPI2 PSRAM': ['PSRAM_SCK', 'PSRAM_CS0', 'PSRAM_CS1', 'PSRAM_D0', 'PSRAM_D1', 'PSRAM_D2', 'PSRAM_D3'],
         'USB': ['USB_DP', 'USB_DM'], 'microSD': ['SD_CLK', 'SD_CMD', 'SD_D0', 'SD_D1', 'SD_D2', 'SD_D3'],
         'Crystals': ['XTAL24_I', 'XTAL24_O', 'XTAL32_I', 'XTAL32_O']}


def main(path):
    b = pcbnew.LoadBoard(path)
    L, vias = defaultdict(float), defaultdict(int)
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            vias[n] += 1
            L[n] += 0.8
        else:
            L[n] += pcbnew.ToMM(t.GetLength())
    out = []
    for bus, nets in BUSES.items():
        ls = [L[n] for n in nets if '_CS' not in n]          # chip selects are not matched
        out.append(f'{bus}: ' + ', '.join(f'{n} {L[n]:.1f} mm ({vias[n]} vias)' for n in nets) +
                   f'; spread {max(ls) - min(ls):.1f} mm (without CS)')
    print('\n'.join(out))
    return out


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'handheld', 'handheld.kicad_pcb'))

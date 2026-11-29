"""3D models (pictures only) for the Hamnix handheld footprints KiCad has none for.  Called from models3d.py.

Envelope dimensions from the data sheets cited in hardware/lib/SOURCES.md; footprint coordinates (y down) as in models3d.
"""
import cadquery as cq


def models(M):
    box, union, qfn = M.box, M.union, M.qfn
    METAL, GOLD, BLACK, DARK, TIN, CREAM = M.METAL, M.GOLD, M.BLACK, M.DARK, M.TIN, M.CREAM

    def bga():
        body = box(-6, -6, 0.32, 6, 6, 1.45).edges('|Z').chamfer(0.15)
        sub = box(-6, -6, 0.22, 6, 6, 0.32)
        dot = cq.Workplane('XY').circle(0.45).extrude(0.02).translate((-4.8, 4.8, 1.45))
        balls = union([cq.Workplane('XY').sphere(0.22).translate((-5.2 + 0.8 * i, -5.2 + 0.8 * j, 0.18))
                       for i in range(14) for j in range(14) if i in (0, 13) or j in (0, 13)])
        return [(body, BLACK), (sub, cq.Color(0.15, 0.25, 0.12)), (dot, DARK), (balls, TIN)]

    def gswitch():
        base = box(-1.85, -1.85, 0.0, 1.85, 1.85, 0.25).edges('|Z').chamfer(0.5)
        dome = cq.Workplane('XY').circle(1.3).extrude(0.1).translate((0, 0, 0.25))
        legs = union([box(sx * 1.45 - 0.35, sy * 1.375 - 0.25, 0.0, sx * 1.45 + 0.35, sy * 1.375 + 0.25, 0.12)
                      for sx in (-1, 1) for sy in (-1, 1)])
        return [(base, cq.Color(0.86, 0.70, 0.20)), (dome, METAL), (legs, TIN)]

    def usb_m14():
        # mid-mount: 2.86 high, 1.10 of it below the board face, mouth toward +y (the board edge at y = 6.43)
        w, h, y0, y1, t, z0 = 8.94, 2.86, -0.6, 6.75, 0.25, -1.10
        def stadium(ww, hh):
            return cq.Workplane('XZ').slot2D(ww, hh).extrude(-(y1 - y0)).translate((0, -y1, z0 + h / 2))
        shell = stadium(w, h).cut(stadium(w - 2 * t, h - 2 * t).translate((0, -0.6, 0))
                                  .intersect(box(-9, y0 + 0.6, -3, 9, y1 + 1, 9)))
        tongue = box(-3.35, y0 + 0.8, z0 + h / 2 - 0.35, 3.35, y1 - 0.9, z0 + h / 2 + 0.35)
        ears = union([box(x - 0.5, -0.8, -0.1, x + 0.5, 5.5, 0.15) for x in (-5.0, 5.0)])
        return [(shell.union(ears), METAL), (tongue, BLACK)]

    def pj3528s():
        # 3-pole jack sunk in a notch: body 6.0 wide, 4.1 high with 2.15 above the mounting face, collar toward -y
        body = box(-3.0, 0.0, -1.95, 3.0, 12.2, 2.15).edges('|Y').chamfer(0.4)
        collar = cq.Workplane('XZ').circle(2.5).extrude(2.5).translate((0, 2.5, 0.1))
        bore = cq.Workplane('XZ').circle(1.8).extrude(16).translate((0, 2.6, 0.1))
        tabs = union([box(sx * 4.55 - 0.6, y - 0.8, 0.0, sx * 4.55 + 0.6, y + 0.8, 0.25)
                      for sx, y in ((1, 2.4), (-1, 2.4), (-1, 5.7), (-1, 11.3), (1, 11.3))])
        return [(body.union(collar).cut(bore), BLACK), (tabs, TIN)]

    def esp32c6_mini():
        # ESP32-C6-MINI-1: 13.2 x 16.6 x 2.4; shield over the pad area, PCB antenna toward -y
        pcb = box(-6.6, -11.3, 0.0, 6.6, 5.3, 0.8)
        can = box(-6.1, -5.0, 0.8, 6.1, 4.9, 2.4)
        ant = box(-5.5, -10.8, 0.8, 5.5, -6.2, 0.83)
        return [(pcb, cq.Color(0.10, 0.12, 0.30)), (can, METAL), (ant, GOLD)]

    def plain(w, h, z, colour):
        return lambda: [(box(-w / 2, -h / 2, 0, w / 2, h / 2, z), colour)]

    def tagconnect():
        return [(union([cq.Workplane('XY').circle(0.39).extrude(0.03).translate((x, y, 0))
                        for x in (-1.27, 0, 1.27) for y in (-0.635, 0.635)]), GOLD)]

    def wirepads():
        return [(union([box(x - 0.8, -1.1, 0, x + 0.8, 1.1, 0.03) for x in (-1.25, 1.25)]), TIN)]

    return {
        'NXP_MAPBGA-196_12x12mm_Layout14x14_P0.8mm': bga,
        'SW_GSwitch_GT-TC066A_3.7x3.7mm': gswitch,
        'USB_C_Receptacle_HRO_TYPE-C-31-M-14_MidMount': usb_m14,
        'Jack_3.5mm_XKB_PJ-3528S_EdgeNotch': pj3528s,
        'Hirose_FH34SRJ-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal': M.fh34(40),
        'JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal': lambda: M.jst_sh(2),
        'ESP32-C6-MINI-1': esp32c6_mini,
        'TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm': qfn(3.0, 0.75, 4, 0.5, 0.25),
        'VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm': qfn(3.0, 0.9, 4, 0.5, 0.25),
        'Texas_DLA0010A_VSON-HR-10_3x2mm': plain(2.0, 3.0, 1.0, BLACK),
        'L_Murata_DFE201610P': plain(2.0, 1.6, 1.2, DARK),
        'Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical': tagconnect,
        'WirePads_1x02_P2.5mm': wirepads,
    }

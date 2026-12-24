#!/usr/bin/env python3
"""Rebuild the Raspberry Pi 5 + DLP160CP EVM enclosure (2 printed parts).

Run with FreeCAD (GUI macro) or headless:

    freecadcmd build_enclosure.py [--outdir DIR]

The script builds the two solids parametrically, freezes them into two
`Part::Feature` objects in a clean document (no construction history), then writes:

    rpi5_dlp160cp_enclosure.FCStd   clean FreeCAD document (2 solids)
    rpi5_dlp160cp_enclosure.step    STEP of both parts
    rpi5_dlp160cp_boitier.stl       part 1 - Pi case
    rpi5_dlp160cp_plateau_evm.stl   part 2 - EVM tray

Coordinates: origin = bottom-left corner of the Raspberry Pi PCB, Z = 0 at the
bottom of the case. See README.md for the full dimension table.
"""
import os
import sys

import FreeCAD
import Part

# ----------------------------------------------------------------------------
# Parameters (mm) - Raspberry Pi 5 mechanical drawing + TI DLPDLCR160CPEVM base
# ----------------------------------------------------------------------------
PI_X, PI_Y = 85.0, 56.0          # Raspberry Pi 5 PCB
PI_HOLE_DX, PI_HOLE_DY = 58.0, 49.0
PI_HOLE_OFF = 3.5                # holes inset from the board edges
PI_HOLE_Z = (3.5, 52.5)          # hole rows (Y), the 49 mm spacing

CLEAR = 0.3                      # clearance around the Pi PCB
WALL = 3.45                      # wall thickness
BOTTOM = 2.0                     # bottom plate thickness
Z_CAVITY_TOP = 24.0              # top of the case walls (= underside of tray)

BOSS_R, BOSS_TOP = 3.0, 5.0      # Pi standoffs (4x)
BOSS_PILOT_R, BOSS_PILOT_Z0 = 1.2, 0.5

PAD_XY = [(2.2, -4.5), (82.8, -4.5), (2.2, 60.5), (82.8, 60.5)]  # tray screw bosses
PAD_R, PAD_Z0, PAD_Z1 = 3.0, 13.5, 24.0
PAD_PILOT_R, PAD_PILOT_Z0 = 1.35, 15.0

# wall openings: (x0, x1, y0, y1, z0, z1)
OPENINGS = [
    (4.2, 18.2, -5.0, 0.0, 3.5, 13.0),     # USB-C (widened for thick plug overmolds)
    (20.5, 31.1, -5.0, 0.0, 4.5, 12.5),    # micro-HDMI 1
    (33.9, 44.5, -5.0, 0.0, 4.5, 12.5),    # micro-HDMI 2
    (85.0, 90.0, -0.3, 36.8, 6.0, 25.0),   # RJ45 + lower USB-A stack
    (85.0, 90.0, 39.3, 54.7, 6.0, 25.0),   # upper USB-A stack
    (-5.0, 0.0, 21.0, 36.0, 2.6, 25.0),    # micro-SD U-slot (allows top drop-in with card installed)
    (8.0, 57.0, 56.0, 61.0, 12.0, 17.0),   # 40-pin GPIO ribbon slot
]
VENTS_X = (27.0, 58.0)           # bottom vent slots
VENTS_DY = 2.5
VENTS_Y0 = (10.75, 16.75, 22.75, 30.75, 36.75, 42.75)

# EVM tray
EVM_BASE_X, EVM_BASE_Y = 68.5, 58.5      # TI plastic base plate
EVM_CLEAR = 0.5                          # clearance per side
POCKET_W = EVM_BASE_X + 2 * EVM_CLEAR    # 69.5
POCKET_D = EVM_BASE_Y + 2 * EVM_CLEAR    # 59.5
POCKET_CENTER = (PI_X / 2, PI_Y / 2)     # centred on the Pi
PLATE_T = 3.0                            # tray plate (= lid)
RIM_T, RIM_H = 2.0, 5.0                  # retaining rim
OPENING_W, OPENING_D = 60.0, 50.0        # centre opening (tray is not solid)
EAR_R = 4.0
SCREW_CLEAR_R, CBORE_R, CBORE_D = 1.7, 3.1, 2.0

# outer envelope of both parts (= cavity + 2 * wall)
OUT_X0, OUT_X1 = -(CLEAR + WALL), PI_X + CLEAR + WALL      # -3.75 .. 88.75  (92.5)
OUT_Y0, OUT_Y1 = -(CLEAR + WALL), PI_Y + CLEAR + WALL      # -3.75 .. 59.75  (63.5)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, FreeCAD.Vector(x0, y0, z0))


def cyl(cx, cy, r, z0, z1):
    return Part.makeCylinder(r, z1 - z0, FreeCAD.Vector(cx, cy, z0))


def build_case():
    """Part 1: Pi 5 case (bottom + walls + standoffs + tray screw bosses)."""
    x0, x1 = OUT_X0, OUT_X1
    y0, y1 = OUT_Y0, OUT_Y1
    solid = box(x0, x1, y0, y1, 0.0, Z_CAVITY_TOP)

    holes_x = (PI_HOLE_OFF, PI_HOLE_OFF + PI_HOLE_DX)
    for hx in holes_x:
        for hy in PI_HOLE_Z:
            solid = solid.fuse(cyl(hx, hy, BOSS_R, BOTTOM - 1.0, BOSS_TOP))
    for px, py in PAD_XY:
        solid = solid.fuse(cyl(px, py, PAD_R, PAD_Z0, PAD_Z1))

    cutters = [box(-CLEAR, PI_X + CLEAR, -CLEAR, PI_Y + CLEAR, BOTTOM, Z_CAVITY_TOP + 1.0)]
    cutters += [box(*o) for o in OPENINGS]
    cutters += [box(VENTS_X[0], VENTS_X[1], vy, vy + VENTS_DY, -1.0, BOTTOM + 1.0)
                for vy in VENTS_Y0]
    for hx in holes_x:
        for hy in PI_HOLE_Z:
            cutters.append(cyl(hx, hy, BOSS_PILOT_R, BOSS_PILOT_Z0, BOSS_TOP + 1.0))
    for px, py in PAD_XY:
        cutters.append(cyl(px, py, PAD_PILOT_R, PAD_PILOT_Z0, PAD_Z1 + 1.0))

    for c in cutters:
        solid = solid.cut(c)
    return solid.removeSplitter()


def build_tray():
    """Part 2: EVM tray (plate + rim + pocket + centre opening + 4 ears)."""
    x0, x1 = OUT_X0, OUT_X1
    y0, y1 = OUT_Y0, OUT_Y1
    z_plate = Z_CAVITY_TOP
    z_deck = z_plate + PLATE_T

    solid = box(x0, x1, y0, y1, z_plate, z_deck)
    for px, py in PAD_XY:
        solid = solid.fuse(cyl(px, py, EAR_R, z_plate, z_deck))

    cx, cy = POCKET_CENTER
    px0, px1 = cx - POCKET_W / 2, cx + POCKET_W / 2
    py0, py1 = cy - POCKET_D / 2, cy + POCKET_D / 2
    solid = solid.fuse(box(px0 - RIM_T, px1 + RIM_T, py0 - RIM_T, py1 + RIM_T,
                           z_deck, z_deck + RIM_H))

    ox0, ox1 = cx - OPENING_W / 2, cx + OPENING_W / 2
    oy0, oy1 = cy - OPENING_D / 2, cy + OPENING_D / 2
    cutters = [
        box(px0, px1, py0, py1, z_deck, z_deck + RIM_H + 1.0),   # pocket
        box(ox0, ox1, oy0, oy1, z_plate - 1.0, z_deck + 1.0),    # centre opening
    ]
    for px, py in PAD_XY:
        cutters.append(cyl(px, py, SCREW_CLEAR_R, z_plate - 1.0, z_deck + 1.0))
        cutters.append(cyl(px, py, CBORE_R, z_deck - CBORE_D, z_deck + 1.0))

    for c in cutters:
        solid = solid.cut(c)
    return solid.removeSplitter()


def main():
    argv = sys.argv[1:]
    here = os.path.dirname(os.path.abspath(__file__))
    outdir = argv[argv.index("--outdir") + 1] if "--outdir" in argv else here
    os.makedirs(outdir, exist_ok=True)
    doc_prefs = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Document")
    backup_before = doc_prefs.GetBool("CreateBackupFiles", True)
    doc_prefs.SetBool("CreateBackupFiles", False)   # no .FCBak next to the outputs

    case = build_case()
    tray = build_tray()
    expected = {"Boitier_RPi5": 27741.5, "Plateau_EVM": 11376.6}
    for name, shape in (("Boitier_RPi5", case), ("Plateau_EVM", tray)):
        bb = shape.BoundBox
        print(f"{name}: valid={shape.isValid()} closed={shape.isClosed()} "
              f"volume={shape.Volume:.1f} (expected ~{expected[name]}) "
              f"bbox=({bb.XMin:.2f},{bb.YMin:.2f},{bb.ZMin:.2f})-"
              f"({bb.XMax:.2f},{bb.YMax:.2f},{bb.ZMax:.2f})")

    doc = FreeCAD.newDocument("rpi5_dlp160cp_enclosure")
    for name, shape in (("Boitier_RPi5", case), ("Plateau_EVM", tray)):
        obj = doc.addObject("Part::Feature", name)
        obj.Label = name
        obj.Shape = shape.copy()
    doc.recompute()

    fcstd = os.path.join(outdir, "rpi5_dlp160cp_enclosure.FCStd")
    doc.saveAs(fcstd)
    print("saved", fcstd)

    import Import
    import MeshPart

    step = os.path.join(outdir, "rpi5_dlp160cp_enclosure.step")
    Import.export([doc.getObject("Boitier_RPi5"), doc.getObject("Plateau_EVM")], step)
    print("saved", step)
    for obj_name, stl_name in (("Boitier_RPi5", "rpi5_dlp160cp_boitier.stl"),
                               ("Plateau_EVM", "rpi5_dlp160cp_plateau_evm.stl")):
        mesh = MeshPart.meshFromShape(Shape=doc.getObject(obj_name).Shape,
                                      LinearDeflection=0.05, AngularDeflection=0.3,
                                      Relative=False)
        stl = os.path.join(outdir, stl_name)
        mesh.write(stl)
        print("saved", stl, "triangles:", mesh.CountFacets)

    import Mesh
    three_mf = os.path.join(outdir, "rpi5_dlp160cp_enclosure.3mf")
    try:
        Mesh.export([doc.getObject("Boitier_RPi5"), doc.getObject("Plateau_EVM")], three_mf)
        print("saved", three_mf)
    except Exception as exc:  # 3MF export is optional (needs the 3MF module)
        print("3MF export skipped:", exc)

    doc_prefs.SetBool("CreateBackupFiles", backup_before)


# FreeCADCmd executes scripts without __name__ == "__main__", so call directly.
main()

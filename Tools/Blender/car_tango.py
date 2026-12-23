"""Tango (car 6), "premium toy" version: a spirited rally hatchback. A compact, slightly boxy smooth body with flared
arches, an upright hatch, a bar of four round spot lamps in front of the grille, a roof scoop and a big white
roof-edge spoiler, white door roundels and side stripes, square tail lights, mud flaps, one round exhaust and white
6-spoke wheels. Built with toykit.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_tango.py -- --out Art/Cars/tango
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit, toykit
importlib.reload(carkit); importlib.reload(toykit)
from carkit import *
from toykit import C, ribbon, lamp, mirrors, disc, canopy_point
from mathutils import Matrix, Vector

CAR = "tango"
COLORS = {"Paint": "#FF7A14", "Accent": "#FFFFFF"}
toykit.setup(
    R=0.37, FY=-1.30, RY=1.30, YF=-1.92, YB=1.99, ARCH=0.08, XW=0.50,
    TOP=[(-1.92, 0.76), (-1.6, 0.86), (-1.0, 0.92), (0.0, 0.94), (1.0, 0.95), (1.7, 0.95), (1.99, 0.92)],
    ZC=[(-1.92, 0.56), (0.0, 0.60), (1.99, 0.62)], BOT=0.27,
    W=0.86, FLARE=0.085, FLARE_SIG=0.34, PLAN_F=7.0, PLAN_R=10.0, SIDE_F=5.5, SIDE_R=9.0,
    TOP_EXP=0.48, BOT_EXP=0.36, TUMBLE=0.08,
    CY0=-0.78, CYP=0.35, CY1=1.88, CZ0=0.90, CH=0.50, CW=0.73, CAN_F=1.9, CAN_R=8.0, CAN_WE=0.25, CAN_SHAPE=4.2,
)

root = new_scene(CAR)
shell = toykit.build_shell(30, 11, toykit.SHELL_T)
canopy = toykit.canopy(24)
glass = toykit.windows((-0.70, -0.20), None, [(-0.30, 0.40), (0.52, 1.40)], wb=26)
glass.append(toykit.patch(1.835, 1.877, 14, 90, 4, 6, "Glass", mirror_b=True))   # window on the upright hatch
tg = toykit.Target([shell, canopy] + glass)
body = MeshBuilder()
body.add(shell, canopy, *glass)

roof = lambda y: canopy_point(y, 90).z
# Roof scoop on the front of the roof, big white roof-edge spoiler over the hatch.
body.add(box((0, -0.05, roof(-0.05) + 0.04), (0.42, 0.36, 0.09), "Paint", bevel=0.04, segments=2))
body.add(box((0, -0.24, roof(-0.05) + 0.04), (0.32, 0.02, 0.05), "Trim"))
body.add(box((0, 1.80, roof(1.70) + 0.02), (1.36, 0.40, 0.05), "Accent", bevel=0.02, rot=(-4, 0, 0)))
body.add(box((0.62, 1.78, roof(1.70) - 0.03), (0.04, 0.34, 0.12), "Accent", bevel=0.01), mirror=True)
# Front: dark grille, small corner headlights, a bar of four round spot lamps in front of the grille.
grille = [(x, -3.0, 0.62) for x in [-0.40 + 0.08 * i for i in range(11)]]
body.add(ribbon(tg, grille, (0, 1, 0), (0, 0, 1), (-0.08, 0.0, 0.08), "Trim", avoid=(), min_dot=0.05, off=0.008))
body.add(lamp(tg, (0.64, -3.0, 0.66), (0, 1, 0), 0.08, "HeadLight", sides=12), mirror=True)
bar_y = tg.hit((0, -3.0, 0.50), (0, 1, 0))[0].y - 0.08
body.add(box((0, bar_y, 0.50), (1.16, 0.06, 0.05), "Trim", bevel=0.015))
for x in (0.17, 0.48):
    body.add(lathe([(0, -0.06), (0.085, -0.06), (0.095, 0.0), (0.08, 0.02), (0.055, 0.035), (0, 0.045)], 12,
                   ["Trim", "Trim", "HeadLight", "HeadLight", "HeadLight"],
                   Matrix.Translation((x, bar_y - 0.02, 0.58)) @ carkit._align_x(Vector((0, -1, 0)))), mirror=True)
body.add(ribbon(tg, [(x, -3.0, 0.36) for x in [-0.72 + 0.09 * i for i in range(17)]], (0, 1, 0), (0, 0, 1), (-0.06, 0.06), "Trim",
                avoid=(), min_dot=0.05, off=0.01))
# White roundels on the front doors and thin side stripes.
body.add(disc(tg, (2.0, -0.32, 0.58), (-1, 0, 0), 0.17, "Accent", sides=16), mirror=True)
ys = [C.FY + C.RA + 0.05 + i * 0.08 for i in range(int((C.RY - C.FY - 2 * C.RA - 0.1) / 0.08) + 1)]
body.add(ribbon(tg, [(2.0, y, 0.40) for y in ys], (-1, 0, 0), (0, 0, 1), (-0.02, 0.02), "Accent", min_dot=0.2), mirror=True)
# Rear: square tail lights, bumper, single round exhaust, mud flaps behind every wheel.
for z in (0.70,):
    sq = [(0.58, 3.0, z + dz) for dz in (-0.09, -0.03, 0.03, 0.09)]
    body.add(ribbon(tg, sq, (0, -1, 0), (1, 0, 0), (-0.09, 0.0, 0.09), "TailLight", avoid=(), min_dot=0.05, off=0.012), mirror=True)
body.add(ribbon(tg, [(x, 3.0, 0.40) for x in [-0.72 + 0.09 * i for i in range(17)]], (0, -1, 0), (0, 0, 1), (-0.06, 0.06), "Trim",
                avoid=(), min_dot=0.05, off=0.01))
body.add(cylinder((0.40, 1.88, 0.30), (0.40, 2.03, 0.30), 0.055, "Rim", 12, cap_mat="Trim"))
for wy in (C.FY, C.RY):
    body.add(box((0.80, wy + C.RA + 0.06, 0.25), (0.22, 0.025, 0.30), "Trim", bevel=0.008), mirror=True)
mirrors(body, -0.56, 1.04)
body_ob = body.build("Body", COLORS, root, smooth_angle=C.SMOOTH)

wheels = add_wheels(root, COLORS, C.FY, C.RY, C.TRACK, C.R,
                    lambda: toykit.toy_wheel(spokes=6, spoke_mat="Accent", dish_mat="Trim", lip_mat="Rim"))
toykit.smooth_wheels(wheels)

lod = MeshBuilder()
parts, ltg = toykit.lod_body()
lod.add(*parts)
lod_wheels(lod, C.FY, C.RY, C.TRACK, C.R, "Accent", C.TW)
lod.add(box((0, 1.80, roof(1.70) + 0.02), (1.36, 0.40, 0.05), "Accent"))
lod.add(box((0, bar_y, 0.58), (1.16, 0.06, 0.16), "HeadLight"))
lod.add(box((0.58, 1.96, 0.70), (0.20, 0.08, 0.20), "TailLight"), mirror=True)
lod.add(box((0.93, -0.32, 0.58), (0.04, 0.32, 0.32), "Accent"), mirror=True)
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=C.SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.10, 1.95, 1.45), budget="detailed")

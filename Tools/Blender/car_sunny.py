"""Sunny (car 3), "premium toy" version: a chunky, friendly muscle coupe. Long bonnet with a raised scoop, a compact
near-black roof set well back, two broad near-black stripes over bonnet, roof and boot, a wide chrome-framed grille,
two pairs of round headlights, a three-segment tail-light bar, a ducktail lip, twin exhaust tips and deep hubs with
wider rear tyres. Built with toykit.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_sunny.py -- --out Art/Cars/sunny
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit, toykit
importlib.reload(carkit); importlib.reload(toykit)
from carkit import *
from toykit import C, ribbon, lamp, mirrors, spline

CAR = "sunny"
COLORS = {"Paint": "#FFCC14", "Accent": "#1F1F26"}
toykit.setup(
    R=0.38, FY=-1.30, RY=1.30, YF=-2.17, YB=2.17, ARCH=0.07,
    TOP=[(-2.17, 0.74), (-1.8, 0.84), (-1.0, 0.88), (0.0, 0.90), (1.0, 0.92), (1.8, 0.93), (2.17, 0.90)],
    ZC=[(-2.17, 0.52), (0.0, 0.55), (2.17, 0.58)], BOT=0.20,
    W=0.935, FLARE=0.055, FLARE_SIG=0.42, PLAN_F=9.0, PLAN_R=9.0, SIDE_F=7.0, SIDE_R=8.0,
    TOP_EXP=0.42, BOT_EXP=0.32, TUMBLE=0.05,
    CY0=-0.30, CYP=0.55, CY1=1.40, CZ0=0.84, CH=0.42, CW=0.74, CAN_F=2.4, CAN_R=2.2, CAN_WE=0.4, CAN_SHAPE=3.6,
)

root = new_scene(CAR)
shell = toykit.build_shell(30, 11, toykit.SHELL_T)
canopy = toykit.canopy(22, mat=lambda i, j, c, n: "Accent")          # near-black roof
glass = toykit.windows((-0.22, 0.25), (1.00, 1.32), [(0.22, 0.58), (0.68, 1.02)], wb=36, rb=40)
tg = toykit.Target([shell, canopy] + glass)
body = MeshBuilder()
body.add(shell, canopy, *glass)

# Bonnet scoop (Trim) and the two broad stripes over bonnet, roof and boot.
zb = spline(C.TOP, -1.05)
body.add(box((0, -1.05, zb + 0.04), (0.56, 0.62, 0.10), "Trim", bevel=0.04, segments=2))
body.add(box((0, -1.32, zb + 0.05), (0.40, 0.05, 0.06), "Trim", bevel=0.02))
ys = [C.YF + 0.03 + i * 0.06 for i in range(int((C.YB - C.YF) / 0.06))]
body.add(ribbon(tg, [(0.42, y, 3.0) for y in ys], (0, 0, -1), (1, 0, 0), (-0.09, 0.0, 0.09), "Accent", min_dot=0.45,
                avoid=("Glass", "Trim")), mirror=True)
# Wide grille: chrome frame with a dark inset, two pairs of round headlights.
grille = [(x, -3.0, 0.56) for x in [-0.42 + 0.07 * i for i in range(13)]]
body.add(ribbon(tg, grille, (0, 1, 0), (0, 0, 1), (-0.10, 0.0, 0.10), "Rim", avoid=(), min_dot=0.05, off=0.006))
body.add(ribbon(tg, grille[1:-1], (0, 1, 0), (0, 0, 1), (-0.075, 0.0, 0.075), "Trim", avoid=(), min_dot=0.05, off=0.011))
for x in (0.55, 0.76):
    body.add(lamp(tg, (x, -3.0, 0.60), (0, 1, 0), 0.075, "HeadLight", sides=14), mirror=True)
body.add(ribbon(tg, [(x, -3.0, 0.34) for x in [-0.72 + 0.08 * i for i in range(19)]], (0, 1, 0), (0, 0, 1),
                (-0.05, 0.05), "Rim", avoid=(), min_dot=0.05, off=0.01))           # chrome front bumper
# Rear: three-segment tail-light bar, ducktail lip, chrome bumper, twin rectangular exhausts.
for x0, x1 in ((-0.84, -0.30), (-0.24, 0.24), (0.30, 0.84)):
    seg = [(x0 + (x1 - x0) * k / 5, 3.0, 0.72) for k in range(6)]
    body.add(ribbon(tg, seg, (0, -1, 0), (0, 0, 1), (-0.055, 0.055), "TailLight", avoid=(), min_dot=0.05, off=0.012))
zt = tg.hit((0, 2.02, 3.0), (0, 0, -1))[0].z          # top of the boot near the tail
body.add(prism([(1.80, zt - 0.03), (2.04, zt - 0.03), (2.10, zt + 0.07), (1.86, zt + 0.02)], -0.74, 0.74, "Paint", bevel=0.012))
body.add(ribbon(tg, [(x, 3.0, 0.42) for x in [-0.72 + 0.08 * i for i in range(19)]], (0, -1, 0), (0, 0, 1),
                (-0.045, 0.045), "Rim", avoid=(), min_dot=0.05, off=0.01))
body.add(box((0, 1.98, 0.27), (1.1, 0.30, 0.12), "Trim", bevel=0.03))
body.add(box((0.36, 2.10, 0.27), (0.16, 0.16, 0.08), "Rim", bevel=0.02), mirror=True)
mirrors(body, 0.05, 0.98, pod="Accent")
body_ob = body.build("Body", COLORS, root, smooth_angle=C.SMOOTH)

count = [0]
def wheel():
    count[0] += 1
    return toykit.toy_wheel(spokes=5, deep=1.0, width=0.30 if count[0] <= 2 else 0.33)
wheels = add_wheels(root, COLORS, C.FY, C.RY, C.TRACK, C.R, wheel)
toykit.smooth_wheels(wheels)

lod = MeshBuilder()
parts, ltg = toykit.lod_body(paint=None)
lod.add(*parts)
lod.add(ribbon(ltg, [(0.42, y, 3.0) for y in [C.YF + 0.1 + i * 0.3 for i in range(15)]], (0, 0, -1), (1, 0, 0), (-0.09, 0.09),
               "Accent", off=0.015, min_dot=0.45), mirror=True)
lod_wheels(lod, C.FY, C.RY, C.TRACK, C.R, "Rim", C.TW)
lod.add(box((0, -1.05, zb + 0.04), (0.56, 0.62, 0.10), "Trim"))
lod.add(box((0, -2.12, 0.57), (0.84, 0.08, 0.20), "Trim"))
lod.add(box((0.65, -2.10, 0.60), (0.34, 0.10, 0.16), "HeadLight"), mirror=True)
lod.add(box((0, 2.14, 0.72), (1.66, 0.08, 0.11), "TailLight"))
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=C.SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.40, 2.00, 1.30), budget="detailed")

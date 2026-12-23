"""Frost (car 7), "premium toy" version: a sleek icy concept supercar. A very low, long arrow body with a pointed but
rounded nose, a glass jet-fighter canopy far forward that tapers into a painted fairing, two ice-blue fins joined by a
thin wing, slim angled headlight blades, a blue splitter, two thin blue side lines, a thin wrap-around tail strip, a
dark diffuser with blue strakes and blue turbine hubs. Built with toykit.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_frost.py -- --out Art/Cars/frost
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit, toykit
importlib.reload(carkit); importlib.reload(toykit)
from carkit import *
from toykit import C, ribbon, mirrors

CAR = "frost"
COLORS = {"Paint": "#E6F2FF", "Accent": "#26A6FF"}
toykit.setup(
    R=0.37, FY=-1.35, RY=1.35, YF=-2.16, YB=2.14, ARCH=0.06,
    TOP=[(-2.16, 0.54), (-1.7, 0.63), (-1.0, 0.68), (0.0, 0.73), (1.0, 0.78), (1.7, 0.80), (2.14, 0.76)],
    ZC=[(-2.16, 0.38), (0.0, 0.45), (2.14, 0.50)], BOT=0.16,
    W=0.90, FLARE=0.065, FLARE_SIG=0.38, PLAN_F=3.6, PLAN_R=7.0, SIDE_F=4.2, SIDE_R=7.0, TUMBLE=0.10,
    CY0=-1.15, CYP=-0.30, CY1=1.10, CZ0=0.66, CH=0.50, CW=0.60, CAN_F=1.9, CAN_R=1.35, CAN_WE=0.45, CAN_SHAPE=2.4,
)

root = new_scene(CAR)
shell = toykit.build_shell(32, 11, toykit.SHELL_T)
canopy = toykit.canopy(26, mat=lambda i, j, c, n: "Glass" if c.y < 0.42 and c.z > C.CZ0 + 0.03 else "Paint")
tg = toykit.Target([shell, canopy])
body = MeshBuilder()
body.add(shell, canopy)

# Slim angled headlight blades on the nose, blue splitter under it.
def line(p0, p1, n): return [(p0[0] + (p1[0] - p0[0]) * k / n, p0[1] + (p1[1] - p0[1]) * k / n, 3.0) for k in range(n + 1)]
d = (0.36, 0.30); ln = math.hypot(*d); across = (-d[1] / ln, d[0] / ln, 0)
body.add(ribbon(tg, line((0.26, -1.96), (0.62, -1.62), 6), (0, 0, -1), across, (-0.035, 0.035), "HeadLight", min_dot=0.2, off=0.012), mirror=True)
body.add(box((0, -1.86, 0.22), (0.92, 0.36, 0.035), "Accent", bevel=0.015))
# Two thin blue lines along each side.
ys = [C.YF + 0.55 + i * 0.08 for i in range(int((C.YB - C.YF - 0.9) / 0.08) + 1)]
for z in (0.50, 0.42):
    body.add(ribbon(tg, [(2.0, y, z) for y in ys], (-1, 0, 0), (0, 0, 1), (-0.012, 0.012), "Accent", min_dot=0.25), mirror=True)
# Rear: fins joined by a thin wing, wrap-around tail strip, diffuser with blue strakes.
zt = tg.hit((0.62, 1.80, 3.0), (0, 0, -1))[0].z
body.add(prism([(1.42, zt - 0.02), (2.02, zt - 0.02), (2.10, zt + 0.34), (1.86, zt + 0.36)], 0.60, 0.65, "Accent", bevel=0.008), mirror=True)
FOIL = [(1.80, zt + 0.33), (1.86, zt + 0.36), (2.00, zt + 0.37), (2.10, zt + 0.35), (2.02, zt + 0.32)]
body.add(prism([(y, z) for y, z in reversed(FOIL)], -0.65, 0.65, "Accent", bevel=0.006))
tail = [(x, 3.0, 0.62) for x in [-0.82 + 0.082 * i for i in range(21)]]
body.add(ribbon(tg, tail, (0, -1, 0), (0, 0, 1), (-0.022, 0.022), "TailLight", avoid=(), min_dot=0.05, off=0.012))
body.add(box((0, 1.98, 0.27), (1.20, 0.34, 0.16), "Trim", bevel=0.03))
for x in (-0.42, -0.14, 0.14, 0.42):
    body.add(box((x, 2.02, 0.27), (0.025, 0.34, 0.15), "Accent"))
mirrors(body, -0.62, 0.84)
body_ob = body.build("Body", COLORS, root, smooth_angle=C.SMOOTH)

wheels = add_wheels(root, COLORS, C.FY, C.RY, C.TRACK, C.R,
                    lambda: toykit.toy_wheel(spokes=9, twist=38, spoke_mat="Accent", dish_mat="Trim", lip_mat="Rim", spoke_w=0.75))
toykit.smooth_wheels(wheels)

lod = MeshBuilder()
lod_shell = toykit.build_shell(12, 5, toykit.SHELL_T_LOD)
lod_can = toykit.canopy(8, toykit.CAN_B_LOD, lambda i, j, c, n: "Glass" if c.y < 0.42 and c.z > C.CZ0 + 0.03 else "Paint")
lod.add(lod_shell, lod_can)
lod_wheels(lod, C.FY, C.RY, C.TRACK, C.R, "Accent", C.TW)
lod.add(prism([(1.42, zt - 0.02), (2.02, zt - 0.02), (2.10, zt + 0.34), (1.86, zt + 0.36)], 0.60, 0.65, "Accent"), mirror=True)
lod.add(box((0, 1.98, zt + 0.35), (1.30, 0.22, 0.03), "Accent"))
lod.add(box((0, 2.10, 0.62), (1.4, 0.06, 0.05), "TailLight"))
lod.add(box((0.46, -1.85, 0.52), (0.30, 0.14, 0.04), "HeadLight", rot=(0, 0, 38)), mirror=True)
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=C.SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.35, 1.95, 1.20), budget="detailed")

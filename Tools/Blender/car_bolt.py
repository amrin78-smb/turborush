"""Bolt (car 8, the final unlock), "premium toy" version: a wide, low hyper-racer. A narrow-waisted smooth body with
pronounced pontoon front fenders, a compact teardrop cabin, a two-element rear wing on a swan-neck pylon with cyan end
plates, a full-width tail-light bar, a big diffuser, cyan glow lines (nose, skirts, diffuser), cyan lightning-bolt door
decals and cyan Y-spoke hubs. Built with toykit.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_bolt.py -- --out Art/Cars/bolt
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit, toykit
importlib.reload(carkit); importlib.reload(toykit)
from carkit import *
from toykit import C, ribbon, mirrors, tube
import bmesh
from mathutils import Vector

CAR = "bolt"
COLORS = {"Paint": "#FF5CA8", "Accent": "#33E6FF", "Glow": "#33E6FF"}
toykit.setup(
    R=0.38, FY=-1.35, RY=1.35, YF=-2.17, YB=2.15, ARCH=0.06,
    TOP=[(-2.17, 0.46), (-1.7, 0.58), (-1.0, 0.66), (0.0, 0.70), (1.0, 0.74), (1.7, 0.76), (2.15, 0.72)],
    ZC=[(-2.17, 0.38), (0.0, 0.44), (2.15, 0.50)], BOT=0.17,
    W=0.80, FLARE=0.15, FLARE_SIG=0.46, PLAN_F=4.0, PLAN_R=8.0, SIDE_F=3.8, SIDE_R=7.0, TUMBLE=0.12,
    CY0=-0.78, CYP=0.02, CY1=1.25, CZ0=0.64, CH=0.48, CW=0.52, CAN_F=1.9, CAN_R=1.6, CAN_WE=0.45, CAN_SHAPE=2.5,
)


def fender(cx, cy, cz, rx, ry, rz, mat, u=16, v=10):
    """Open half-ellipsoid shell over a wheel (the underside is left open)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    bmesh.ops.delete(bm, geom=[vt for vt in bm.verts if vt.co.z < -0.05], context='VERTS')
    for vt in bm.verts:
        vt.co = Vector((vt.co.x * rx + cx, vt.co.y * ry + cy, vt.co.z * rz + cz))
    return carkit._finish_part(bm, mat)


root = new_scene(CAR)
shell = toykit.build_shell(32, 11, toykit.SHELL_T)
canopy = toykit.canopy(24)
glass = toykit.windows((-0.70, -0.18), (0.80, 1.10), [(-0.30, 0.55)], wb=30, rb=36)
FX, FZ, RX, RYF, RZ = 0.78, 0.48, 0.22, 0.62, 0.36
pods = [fender(FX, C.FY, FZ, RX, RYF, RZ, "Paint")]
tg = toykit.Target([shell, canopy] + glass + pods)
body = MeshBuilder()
body.add(shell, canopy, *glass)
body.add(pods[0], mirror=True)
# Cyan edges on the pontoons and side pods.
sx = 0.62
edge = [Vector((FX + RX * sx * 1.03, C.FY + RYF * 1.03 * math.sqrt(1 - sx * sx) * math.cos(math.radians(a)),
                FZ + RZ * 1.03 * math.sqrt(1 - sx * sx) * math.sin(math.radians(a)))) for a in range(8, 173, 12)]
body.add(tube(edge, 0.02, "Accent", sides=6), mirror=True)
ys = [C.FY + 0.66 + i * 0.08 for i in range(int((C.RY - C.FY - 1.10) / 0.08) + 1)]
body.add(ribbon(tg, [(2.0, y, 0.33) for y in ys], (-1, 0, 0), (0, 0, 1), (-0.022, 0.022), "Accent", min_dot=0.2), mirror=True)
# Glow: skirt lines, full-width nose strip.
body.add(ribbon(tg, [(2.0, y, 0.24) for y in ys], (-1, 0, 0), (0, 0, 1), (-0.014, 0.014), "Glow", min_dot=0.1, avoid=()), mirror=True)
nose = [(x, -3.0, 0.40) for x in [-0.62 + 0.0775 * i for i in range(17)]]
body.add(ribbon(tg, nose, (0, 1, 0), (0, 0, 1), (-0.02, 0.02), "Glow", avoid=(), min_dot=0.05, off=0.012))
# Two small angled headlights on the nose top.
def line(p0, p1, n): return [(p0[0] + (p1[0] - p0[0]) * k / n, p0[1] + (p1[1] - p0[1]) * k / n, 3.0) for k in range(n + 1)]
d = (0.22, 0.22); ln = math.hypot(*d); across = (-d[1] / ln, d[0] / ln, 0)
body.add(ribbon(tg, line((0.20, -1.98), (0.42, -1.76), 4), (0, 0, -1), across, (-0.03, 0.03), "HeadLight", min_dot=0.2, off=0.012), mirror=True)
# Lightning-bolt decals on the doors (two slanted bars).
for (y0, z0, y1, z1) in ((-0.30, 0.62, 0.02, 0.48), (-0.12, 0.50, 0.24, 0.34)):
    rows = [(2.0, y0 + (y1 - y0) * k / 4, z0 + (z1 - z0) * k / 4) for k in range(5)]
    body.add(ribbon(tg, rows, (-1, 0, 0), (0, 1, 0), (-0.05, 0.05), "Accent", min_dot=0.2), mirror=True)
# Rear: full-width tail-light bar, big diffuser with a glow outline, swan-neck pylon and a two-element wing.
tail = [(x, 3.0, 0.60) for x in [-0.82 + 0.082 * i for i in range(21)]]
body.add(ribbon(tg, tail, (0, -1, 0), (0, 0, 1), (-0.035, 0.035), "TailLight", avoid=(), min_dot=0.05, off=0.012))
body.add(box((0, 2.0, 0.28), (1.40, 0.36, 0.18), "Trim", bevel=0.04))
body.add(box((0, 2.19, 0.375), (1.30, 0.015, 0.018), "Glow"))
for x in (-0.40, 0.0, 0.40):
    body.add(box((x, 2.04, 0.27), (0.03, 0.34, 0.16), "Trim"))
zt = tg.hit((0, 1.55, 3.0), (0, 0, -1))[0].z
body.add(tube([(0, 1.50, zt - 0.02), (0, 1.56, zt + 0.16), (0, 1.68, zt + 0.28), (0, 1.84, zt + 0.30)], 0.04, "Trim", sides=8))
W1 = [(1.70, zt + 0.28), (1.76, zt + 0.32), (1.92, zt + 0.34), (2.08, zt + 0.31), (1.94, zt + 0.28)]
W2 = [(1.98, zt + 0.38), (2.04, zt + 0.41), (2.14, zt + 0.42), (2.20, zt + 0.40), (2.08, zt + 0.37)]
for foil in (W1, W2):
    body.add(prism([(y, z) for y, z in reversed(foil)], -0.88, 0.88, "Paint", bevel=0.006))
body.add(prism([(1.66, zt + 0.22), (2.22, zt + 0.28), (2.24, zt + 0.46), (1.86, zt + 0.40)], 0.88, 0.91, "Accent", bevel=0.006), mirror=True)
mirrors(body, -0.50, 0.80)
body_ob = body.build("Body", COLORS, root, smooth_angle=C.SMOOTH)

wheels = add_wheels(root, COLORS, C.FY, C.RY, C.TRACK, C.R,
                    lambda: toykit.toy_wheel(spokes=3, spoke_mat="Accent", dish_mat="Trim", lip_mat="Rim", spoke_w=1.7))
toykit.smooth_wheels(wheels)

lod = MeshBuilder()
parts, ltg = toykit.lod_body()
lod.add(*parts)
lod.add(fender(FX, C.FY, FZ, RX, RYF, RZ, "Paint", 8, 5), mirror=True)
lod_wheels(lod, C.FY, C.RY, C.TRACK, C.R, "Accent", C.TW)
lod.add(box((0, 1.95, zt + 0.33), (1.76, 0.36, 0.04), "Paint"))
lod.add(box((0.89, 1.95, zt + 0.34), (0.03, 0.5, 0.22), "Accent"), mirror=True)
lod.add(box((0, 1.70, zt + 0.15), (0.06, 0.08, 0.3), "Trim"))
lod.add(box((0, 2.12, 0.60), (1.5, 0.06, 0.07), "TailLight"))
lod.add(box((0, -2.08, 0.40), (1.2, 0.06, 0.04), "Glow"))
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=C.SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.40, 2.00, 1.20), budget="detailed")

"""Grape (car 5), "premium toy" version: a playful high-riding off-road buggy. A short chunky smooth tub with an
open cab, a pink tubular roll cage, pink wheel-arch trims, side nerf bars, a chunky bumper with round headlights and
two spot lamps, a spare wheel with a pink hub on the back, and big chunky tyres. Built with toykit.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_grape.py -- --out Art/Cars/grape
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit, toykit
importlib.reload(carkit); importlib.reload(toykit)
from carkit import *
from toykit import C, ribbon, lamp, tube, ellipsoid
from mathutils import Matrix, Vector

CAR = "grape"
COLORS = {"Paint": "#8F4CEB", "Accent": "#FF99E6"}
toykit.setup(
    R=0.40, TW=0.36, FY=-1.325, RY=1.325, YF=-1.86, YB=1.66, ARCH=0.09, XW=0.45,
    TOP=[(-1.86, 0.90), (-1.5, 1.00), (-1.0, 1.04), (-0.62, 1.02), (-0.40, 0.86), (0.60, 0.86), (0.85, 1.00),
         (1.3, 1.04), (1.66, 1.00)],
    ZC=[(-1.86, 0.70), (0.0, 0.70), (1.66, 0.72)], BOT=0.44,
    W=0.86, FLARE=0.05, FLARE_SIG=0.40, PLAN_F=6.0, PLAN_R=7.0, SIDE_F=5.0, SIDE_R=6.0, TUMBLE=0.06,
)

root = new_scene(CAR)
shell = toykit.build_shell(30, 11, toykit.SHELL_T)
body = MeshBuilder()
body.add(shell)

# Open cab: two seats, dashboard and a windscreen.
for x in (0.34,):
    body.add(box((x, 0.18, 1.00), (0.42, 0.40, 0.28), "Trim", bevel=0.06, segments=2), mirror=True)
    body.add(box((x, 0.42, 1.30), (0.42, 0.12, 0.50), "Trim", bevel=0.05, segments=2, rot=(-10, 0, 0)), mirror=True)
body.add(box((0, -0.50, 1.00), (1.30, 0.22, 0.20), "Trim", bevel=0.06, segments=2))
body.add(box((0, -0.64, 1.25), (1.24, 0.04, 0.34), "Glass", bevel=0.015, rot=(-18, 0, 0)))
body.add(box((0, -0.66, 1.43), (1.30, 0.07, 0.05), "Accent", bevel=0.02, rot=(-18, 0, 0)))
# Chunky front bumper first (the spot lamps sit on it), round headlight eyes on the nose.
body.add(box((0, -1.91, 0.56), (1.56, 0.24, 0.22), "Trim", bevel=0.07, segments=2))
tg = toykit.Target([shell])
body.add(lamp(tg, (0.50, -3.0, 0.86), (0, 1, 0), 0.13, "HeadLight"), mirror=True)
for x in (0.32,):
    body.add(cylinder((x, -1.90, 0.66), (x, -1.90, 0.74), 0.03, "Trim", 6), mirror=True)
    body.add(lathe([(0, -0.05), (0.075, -0.05), (0.085, 0.0), (0.07, 0.02), (0.05, 0.035), (0, 0.045)], 12,
                   ["Trim", "Trim", "HeadLight", "HeadLight", "HeadLight"],
                   Matrix.Translation((x, -1.92, 0.81)) @ carkit._align_x(Vector((0, -1, 0)))), mirror=True)
# Pink wheel-arch trims (round tubes around each opening) and side nerf bars.
for wy in (C.FY, C.RY):
    xa = toykit.half_width(wy) - 0.01
    arc = [(xa, wy + (C.RA + 0.02) * math.cos(math.radians(a)), C.R + (C.RA + 0.02) * math.sin(math.radians(a)))
           for a in range(0, 181, 15)]
    body.add(tube(arc, 0.045, "Accent", sides=6), mirror=True)
body.add(tube([(0.90, C.FY + C.RA + 0.10, 0.50), (0.94, -0.3, 0.48), (0.94, 0.3, 0.48), (0.90, C.RY - C.RA - 0.10, 0.50)],
              0.04, "Trim", sides=6), mirror=True)
# Pink roll cage: front and rear hoops, roof rails, rear stays, ball joints.
FH, RH, TOPZ, XC = -0.58, 0.62, 1.56, 0.62
hoop = lambda y, x0, z0: [(x0, y, z0), (XC, y, TOPZ - 0.12), (XC * 0.7, y, TOPZ), (-XC * 0.7, y, TOPZ), (-XC, y, TOPZ - 0.12), (-x0, y, z0)]
body.add(tube(hoop(FH, 0.70, 1.02), 0.04, "Accent", sides=8))
body.add(tube(hoop(RH, 0.74, 0.86), 0.04, "Accent", sides=8))
body.add(tube([(XC * 0.7, FH, TOPZ), (XC * 0.7, RH, TOPZ)], 0.035, "Accent", sides=8), mirror=True)
body.add(tube([(XC, RH, TOPZ - 0.12), (0.62, 1.38, 1.04)], 0.035, "Accent", sides=8), mirror=True)
for p in ((XC * 0.7, FH, TOPZ), (XC * 0.7, RH, TOPZ)):
    body.add(ellipsoid(p, (0.06, 0.06, 0.06), "Accent", 8, 5), mirror=True)
# Rear: round tail lights, bumper, spare wheel on a bracket.
body.add(lamp(tg, (0.62, 3.0, 0.82), (0, -1, 0), 0.08, "TailLight", sides=12), mirror=True)
body.add(box((0, 1.70, 0.58), (1.40, 0.16, 0.16), "Trim", bevel=0.05))
body.add(box((0, 1.70, 0.92), (0.16, 0.14, 0.30), "Trim", bevel=0.03))
spare = toykit.toy_wheel(sides=14, spokes=5, spoke_mat="Accent", dish_mat="Trim", lip_mat="Rim")
spare.transform(Matrix.Translation((0, 1.87, 0.98)) @ Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Diagonal((1, 0.86, 0.86, 1)))
body.add(spare)
body_ob = body.build("Body", COLORS, root, smooth_angle=C.SMOOTH)

wheels = add_wheels(root, COLORS, C.FY, C.RY, C.TRACK, C.R,
                    lambda: toykit.toy_wheel(spokes=5, spoke_mat="Rim", dish_mat="Trim", lip_mat="Rim", deep=0.8))
toykit.smooth_wheels(wheels)

lod = MeshBuilder()
parts, ltg = toykit.lod_body(canopy_on=False)
lod.add(*parts)
lod_wheels(lod, C.FY, C.RY, C.TRACK, C.R, "Rim", C.TW)
lod.add(box((0, -1.91, 0.56), (1.56, 0.24, 0.22), "Trim"))
lod.add(box((0.50, -1.83, 0.86), (0.24, 0.08, 0.22), "HeadLight"), mirror=True)
for y in (FH, RH):
    lod.add(box((0.66, y, 1.28), (0.08, 0.08, 0.56), "Accent"), mirror=True)
    lod.add(box((0, y, TOPZ - 0.04), (1.40, 0.08, 0.08), "Accent"))
lod.add(box((0.44, 0.02, TOPZ - 0.04), (0.08, 1.20, 0.08), "Accent"), mirror=True)
lod.add(cylinder((0, 1.72, 0.98), (0, 2.02, 0.98), 0.34, "Tyre", 8, cap_mat="Accent"))
lod.add(box((0, -0.64, 1.25), (1.24, 0.04, 0.34), "Glass"))
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=C.SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.10, 2.00, 1.60), budget="detailed")

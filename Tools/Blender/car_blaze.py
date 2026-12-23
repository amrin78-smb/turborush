"""Blaze (car 1, the mascot), "premium toy" version: a smooth, rounded wedge coupe with a bubble canopy,
friendly round headlight eyes, white racing stripes over bonnet, roof and boot, a white wing and chunky 5-spoke wheels.
Built with toykit (smooth parametric body, ray-cast decals, canopy window patches).

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_blaze.py -- --out Art/Cars/blaze
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit, toykit
importlib.reload(carkit); importlib.reload(toykit)
from carkit import *
from toykit import C, ribbon, lamp, mirrors

CAR = "blaze"
COLORS = {"Paint": "#ED291F", "Accent": "#FFFFFF"}
toykit.setup()   # the kit's defaults are Blaze's proportions

root = new_scene(CAR)
shell = toykit.build_shell(30, 11, toykit.SHELL_T)
canopy = toykit.canopy()
glass = toykit.windows((-0.70, -0.20), (0.62, 1.04), [(-0.38, 0.08), (0.20, 0.64)])
tg = toykit.Target([shell, canopy] + glass)
body = MeshBuilder()
body.add(shell, canopy, *glass)

# Racing stripes: bonnet -> roof -> boot, split where they would cross the glass.
ys = [C.YF + 0.02 + i * 0.06 for i in range(int((C.YB - C.YF) / 0.06))]
body.add(ribbon(tg, [(0.19, y, 3.0) for y in ys], (0, 0, -1), (1, 0, 0), (-0.07, 0.0, 0.07), "Accent", min_dot=0.45), mirror=True)
# White side skirts between the wheels.
sk = [C.FY + C.RA + 0.08 + i * 0.1 for i in range(int((C.RY - C.FY - 2 * C.RA - 0.16) / 0.1) + 1)]
body.add(ribbon(tg, [(2.0, y, 0.33) for y in sk], (-1, 0, 0), (0, 0, 1), (-0.06, 0.0, 0.06), "Accent", min_dot=0.3), mirror=True)
# Friendly face: round headlight eyes and a smiling grille (chrome surround, dark opening standing just proud).
body.add(lamp(tg, (0.50, -3.0, 0.53), (0, 1, 0), 0.135, "HeadLight"), mirror=True)
smile = [(x, -3.0, 0.41 - 0.06 * (1 - (x / 0.24) ** 2)) for x in [-0.24 + 0.048 * i for i in range(11)]]
body.add(ribbon(tg, smile, (0, 1, 0), (0, 0, 1), (-0.045, 0.0, 0.045), "Rim", avoid=(), min_dot=0.05, off=0.006))
body.add(ribbon(tg, smile[1:-1], (0, 1, 0), (0, 0, 1), (-0.026, 0.026), "Trim", avoid=(), min_dot=0.05, off=0.011))
# Rear: big round tail-light pods, dark diffuser with two chrome exhausts.
body.add(lamp(tg, (0.57, 3.0, 0.66), (0, -1, 0), 0.145, "TailLight"), mirror=True)
body.add(box((0, 1.86, 0.27), (1.00, 0.30, 0.14), "Trim", bevel=0.03))
body.add(cylinder((0.30, 1.90, 0.27), (0.30, 2.08, 0.27), 0.062, "Rim", 12, cap_mat="Trim"), mirror=True)
mirrors(body, -0.50, 0.93)
# Wing: a white aerofoil on two short dark struts, red end plates.
FOIL = [(1.66, 1.105), (1.70, 1.135), (1.80, 1.152), (1.95, 1.145), (2.08, 1.120), (2.10, 1.108), (1.95, 1.096), (1.78, 1.092)]
body.add(prism([(y, z) for y, z in reversed(FOIL)], -0.86, 0.86, "Accent", bevel=0.008))
body.add(box((0.875, 1.88, 1.11), (0.03, 0.40, 0.12), "Paint", bevel=0.012), mirror=True)
body.add(box((0.42, 1.90, 0.98), (0.05, 0.12, 0.24), "Trim", bevel=0.012, rot=(-8, 0, 0)), mirror=True)
body_ob = body.build("Body", COLORS, root, smooth_angle=C.SMOOTH)

wheels = add_wheels(root, COLORS, C.FY, C.RY, C.TRACK, C.R, toykit.toy_wheel)
toykit.smooth_wheels(wheels)

# LOD1: the same surfaces at low resolution, blocky wheels, the big colour blocks only.
lod = MeshBuilder()
parts, ltg = toykit.lod_body()
lod.add(*parts)
lys = [C.YF + 0.1 + i * 0.3 for i in range(int((C.YB - C.YF - 0.2) / 0.3) + 1)]
lod.add(ribbon(ltg, [(0.19, y, 3.0) for y in lys], (0, 0, -1), (1, 0, 0), (-0.07, 0.07), "Accent", off=0.015, min_dot=0.45), mirror=True)
lod_wheels(lod, C.FY, C.RY, C.TRACK, C.R, "Rim", C.TW)
lod.add(box((0, 1.88, 1.12), (1.76, 0.42, 0.05), "Accent"))
lod.add(box((0.42, 1.90, 0.98), (0.05, 0.12, 0.24), "Trim"), mirror=True)
lod.add(box((0.57, 2.06, 0.66), (0.26, 0.10, 0.22), "TailLight"), mirror=True)
lod.add(box((0.50, -2.0, 0.53), (0.24, 0.10, 0.22), "HeadLight"), mirror=True)
lod.add(box((0, 1.86, 0.27), (1.00, 0.30, 0.14), "Trim"))
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=C.SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.25, 1.95, 1.25), budget="detailed")

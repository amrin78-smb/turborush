"""Zoom (car 2), "premium toy" version: a cheerful egg-shaped bubble hatch, short and tall, big wheels at the corners,
a tall glasshouse with a painted roof, a yellow roof light bar and roof spoiler, a yellow waist stripe, big round
headlight eyes, two tall tail-light strips on the near-vertical hatch, yellow dished hubs. Built with toykit.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_zoom.py -- --out Art/Cars/zoom
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit, toykit
importlib.reload(carkit); importlib.reload(toykit)
from carkit import *
from toykit import C, ribbon, lamp, mirrors

CAR = "zoom"
COLORS = {"Paint": "#1A73F5", "Accent": "#FFD91A"}
toykit.setup(
    R=0.40, FY=-1.30, RY=1.30, YF=-2.0, YB=2.0, ARCH=0.06,
    TOP=[(-2.0, 0.80), (-1.7, 0.90), (-1.3, 0.95), (0.0, 0.97), (1.0, 0.97), (1.6, 0.96), (2.0, 0.92)],
    ZC=[(-2.0, 0.60), (0.0, 0.60), (2.0, 0.62)], BOT=0.24,
    W=0.90, FLARE=0.06, PLAN_F=3.2, PLAN_R=6.0, SIDE_F=4.0, SIDE_R=6.0, TUMBLE=0.14,
    CY0=-1.42, CYP=0.25, CY1=1.84, CZ0=0.90, CH=0.57, CW=0.76, CAN_F=1.45, CAN_R=4.5, CAN_WE=0.30, CAN_SHAPE=3.0,
)

root = new_scene(CAR)
shell = toykit.build_shell(28, 11, toykit.SHELL_T)
canopy = toykit.canopy(24)
glass = toykit.windows((-1.25, -0.35), (1.48, 1.80), [(-0.42, 0.40), (0.52, 1.30)], wb=20, rb=14)
tg = toykit.Target([shell, canopy] + glass)
body = MeshBuilder()
body.add(shell, canopy, *glass)

roof = lambda y: toykit.canopy_point(y, 90).z
# Roof light bar (a flat rounded box across the roof) and the roof spoiler over the rear window.
body.add(box((0, 0.05, roof(0.05) + 0.04), (1.0, 0.26, 0.10), "Accent", bevel=0.045, segments=2))
body.add(box((0, -0.06, roof(-0.06) + 0.005), (0.7, 0.06, 0.06), "Trim", bevel=0.02))
body.add(box((0, 1.52, roof(1.52) + 0.03), (1.20, 0.34, 0.05), "Accent", bevel=0.02, rot=(-6, 0, 0)))
# Waist stripe along both sides.
ys = [C.YF + 0.15 + i * 0.08 for i in range(int((C.YB - C.YF - 0.3) / 0.08) + 1)]
body.add(ribbon(tg, [(2.0, y, 0.74) for y in ys], (-1, 0, 0), (0, 0, 1), (-0.028, 0.028), "Accent", min_dot=0.2), mirror=True)
# Big round headlight eyes, rounded dark bumpers front and back.
body.add(lamp(tg, (0.44, -3.0, 0.70), (0, 1, 0), 0.165, "HeadLight"), mirror=True)
bump = [(x, -3.0, 0.36) for x in [-0.78 + 0.13 * i for i in range(13)]]
body.add(ribbon(tg, bump, (0, 1, 0), (0, 0, 1), (-0.07, 0.0, 0.07), "Trim", avoid=(), min_dot=0.05, off=0.012))
bump_r = [(x, 3.0, 0.38) for x in [-0.78 + 0.13 * i for i in range(13)]]
body.add(ribbon(tg, bump_r, (0, -1, 0), (0, 0, 1), (-0.07, 0.0, 0.07), "Trim", avoid=(), min_dot=0.05, off=0.012))
# Two tall tail-light pods on the hatch corners.
body.add(lamp(tg, (0.60, 3.0, 0.76), (0, -1, 0), 0.075, "TailLight", sides=12, squash=2.6, dome=0.03), mirror=True)
mirrors(body, -0.70, 1.04)
body_ob = body.build("Body", COLORS, root, smooth_angle=C.SMOOTH)

wheels = add_wheels(root, COLORS, C.FY, C.RY, C.TRACK, C.R,
                    lambda: toykit.toy_wheel(spokes=6, spoke_mat="Accent", dish_mat="Accent", lip_mat="Rim", deep=0.35))
toykit.smooth_wheels(wheels)

lod = MeshBuilder()
parts, ltg = toykit.lod_body()
lod.add(*parts)
lod_wheels(lod, C.FY, C.RY, C.TRACK, C.R, "Accent", C.TW)
lod.add(box((0, 0.05, roof(0.05) + 0.04), (1.0, 0.26, 0.10), "Accent"))
lod.add(box((0, 1.52, roof(1.52) + 0.03), (1.20, 0.34, 0.05), "Accent"))
lod.add(box((0.46, -1.93, 0.70), (0.28, 0.10, 0.28), "HeadLight"), mirror=True)
lod.add(box((0.60, 1.95, 0.75), (0.12, 0.08, 0.40), "TailLight"), mirror=True)
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=C.SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.00, 1.95, 1.50), budget="detailed")

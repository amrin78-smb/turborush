"""Mint (car 4), "premium toy" version: a smooth, calm electric runabout. One soft arc from nose to tail, a teardrop
cabin with a panoramic glass roof framed by white rails, white lower door panels and mirror caps (two-tone), thin
full-width light strips front and rear (no grille), a small integrated tail lip and aero disc wheels with 3 slots.
Built with toykit.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_mint.py -- --out Art/Cars/mint
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit, toykit
importlib.reload(carkit); importlib.reload(toykit)
from carkit import *
from toykit import C, ribbon, lamp, mirrors, canopy_point, canopy_normal

CAR = "mint"
COLORS = {"Paint": "#2ECC85", "Accent": "#FFFFFF"}
toykit.setup(
    R=0.37, FY=-1.30, RY=1.30, YF=-2.07, YB=2.07, ARCH=0.07,
    TOP=[(-2.07, 0.62), (-1.5, 0.76), (-0.8, 0.83), (0.0, 0.85), (1.0, 0.86), (1.7, 0.83), (2.07, 0.74)],
    ZC=[(-2.07, 0.48), (0.0, 0.52), (2.07, 0.56)], BOT=0.18,
    W=0.92, FLARE=0.035, FLARE_SIG=0.45, PLAN_F=5.0, PLAN_R=4.0, SIDE_F=4.6, SIDE_R=3.2, TUMBLE=0.12,
    CY0=-1.00, CYP=0.10, CY1=1.72, CZ0=0.76, CH=0.55, CW=0.74, CAN_F=1.8, CAN_R=1.55, CAN_WE=0.40, CAN_SHAPE=2.4,
)

root = new_scene(CAR)
shell = toykit.build_shell(30, 11, toykit.SHELL_T)
canopy = toykit.canopy(24)
glass = toykit.windows((-0.92, -0.35), (1.05, 1.55), [(-0.30, 0.30), (0.42, 1.02)], wb=34, rb=34)
glass.append(toykit.patch(-0.28, 0.95, 46, 90, 8, 4, "Glass", mirror_b=True))      # panoramic glass roof
tg = toykit.Target([shell, canopy] + glass)
body = MeshBuilder()
body.add(shell, canopy, *glass)

# White roof rails framing the glass roof.
rail = [canopy_point(y, 40) + canopy_normal(y, 40) * 0.025 for y in [-0.82 + 0.12 * i for i in range(20) if -0.82 + 0.12 * i < 1.52]]
body.add(toykit.tube(rail, 0.03, "Accent", sides=6), mirror=True)
# Two-tone: white lower door panels between the wheels.
ys = [C.FY + C.RA + 0.05 + i * 0.1 for i in range(int((C.RY - C.FY - 2 * C.RA - 0.1) / 0.1) + 1)]
body.add(ribbon(tg, [(2.0, y, 0.42) for y in ys], (-1, 0, 0), (0, 0, 1), (-0.13, -0.04, 0.05, 0.13), "Accent", min_dot=0.2), mirror=True)
# Thin full-width light strips (no grille), small tail lip.
front = [(x, -3.0, 0.60) for x in [-0.76 + 0.095 * i for i in range(17)]]
body.add(ribbon(tg, front, (0, 1, 0), (0, 0, 1), (-0.03, 0.03), "HeadLight", avoid=(), min_dot=0.05, off=0.012))
rear = [(x, 3.0, 0.70) for x in [-0.74 + 0.0925 * i for i in range(17)]]
body.add(ribbon(tg, rear, (0, -1, 0), (0, 0, 1), (-0.028, 0.028), "TailLight", avoid=(), min_dot=0.05, off=0.012))
body.add(ribbon(tg, [(x, -3.0, 0.32) for x in [-0.6 + 0.1 * i for i in range(13)]], (0, 1, 0), (0, 0, 1), (-0.04, 0.04), "Trim",
                avoid=(), min_dot=0.05, off=0.01))
zt = tg.hit((0, 1.95, 3.0), (0, 0, -1))[0].z
body.add(prism([(1.86, zt - 0.02), (2.02, zt - 0.05), (2.05, zt), (1.90, zt + 0.02)], -0.62, 0.62, "Paint", bevel=0.01))
mirrors(body, -0.62, 0.92, pod="Accent")
body_ob = body.build("Body", COLORS, root, smooth_angle=C.SMOOTH)

wheels = add_wheels(root, COLORS, C.FY, C.RY, C.TRACK, C.R,
                    lambda: toykit.toy_wheel(disc=True, spokes=3, spoke_mat="Trim", dish_mat="Rim", lip_mat="Rim", spoke_w=0.9))
toykit.smooth_wheels(wheels)

lod = MeshBuilder()
parts, ltg = toykit.lod_body()
lod.add(*parts)
lod.add(ribbon(ltg, [(2.0, y, 0.42) for y in ys[::2]], (-1, 0, 0), (0, 0, 1), (-0.13, 0.13), "Accent", off=0.015, min_dot=0.2), mirror=True)
lod_wheels(lod, C.FY, C.RY, C.TRACK, C.R, "Rim", C.TW)
lod.add(box((0, -2.02, 0.60), (1.4, 0.08, 0.06), "HeadLight"))
lod.add(box((0, 2.0, 0.70), (1.3, 0.08, 0.06), "TailLight"))
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=C.SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.15, 1.95, 1.35), budget="detailed")

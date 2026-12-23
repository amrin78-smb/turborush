"""Contact sheet of a car .blend: side, front, rear three-quarter and top (Workbench, material colours).
Run: blender -b <Car_x.blend> -P Tools/Blender/car_views.py -- <out.png>"""
import bpy, math, os, sys, tempfile
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'MATERIAL'
sc.display.shading.show_cavity = True
sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new("W")
for o in list(sc.objects):
    if o.type in ('CAMERA', 'LIGHT') or o.name == "Body_LOD1": o.hide_render = True
cam = bpy.data.objects.new("ViewCam", bpy.data.cameras.new("ViewCam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 5.0
sc.render.resolution_x, sc.render.resolution_y = 800, 500
views = [((9, 0, 0.6), "side"), ((0, -9, 0.6), "front"), ((5.5, 6.5, 3.5), "rear34"), ((0.01, 0, 9), "top")]
if os.environ.get("VIEWS") == "rear": views[3] = ((0, 9, 0.7), "rear")
tmp = tempfile.mkdtemp()
files = []
for pos, name in views:
    cam.location = Vector(pos) + Vector((0, 0, 0.0))
    d = Vector((0, 0, 0.6)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(tmp, name + ".png")
    bpy.ops.render.render(write_still=True)
    files.append(sc.render.filepath)
imgs = [bpy.data.images.load(f) for f in files]
W, H = 800, 500
sheet = bpy.data.images.new("sheet", W * 2, H * 2)
px = [0.0] * (W * 2 * H * 2 * 4)
for k, im in enumerate(imgs):
    ox, oy = (k % 2) * W, (1 - k // 2) * H
    p = list(im.pixels)
    for y in range(H):
        row = p[y * W * 4:(y + 1) * W * 4]
        i0 = ((oy + y) * W * 2 + ox) * 4
        px[i0:i0 + W * 4] = row
sheet.pixels = px
sheet.filepath_raw = out
sheet.file_format = 'PNG'
sheet.save()
print("VIEWS", out)

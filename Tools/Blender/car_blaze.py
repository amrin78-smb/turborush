"""Blaze (car 1, the mascot), "premium toy" version: a smooth, rounded wedge coupe with a bubble canopy,
friendly round headlight eyes, white racing stripes over bonnet, roof and boot, a white wing and chunky 5-spoke wheels.

Unlike the flat low-poly cars, the body is a parametric surface (smooth cross-sections lofted along the car), shaded
smooth with hard edges only at material borders and real creases. Decals (stripes, skirts, the smile intake) are
ray-cast onto the body so they hug its curves; the windows are patches on the canopy surface.

Run: blender -b --factory-startup --python-exit-code 1 -P Tools/Blender/car_blaze.py -- --out Art/Cars/blaze
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, carkit
importlib.reload(carkit)
from carkit import *
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

CAR = "blaze"
COLORS = {"Paint": "#ED291F", "Accent": "#FFFFFF"}
R, TRACK, FY, RY, TW = 0.37, 1.60, -1.33, 1.30, 0.30
YF, YB = -2.065, 2.085           # nose and tail of the shell (lamps and exhausts stand a little proud)
HALF = (YB - YF) / 2
YMID = (YB + YF) / 2
RA = R + 0.07                   # wheel-arch radius
XW = 0.55                       # wheel wells start this far from the centre line
SMOOTH = 42                     # degrees: sharper edges stay hard


def spline(pts, y):
    """Catmull-Rom through (y, value) control points (clamped at the ends)."""
    ys = [p[0] for p in pts]; vs = [p[1] for p in pts]
    if y <= ys[0]: return vs[0]
    if y >= ys[-1]: return vs[-1]
    i = max(j for j in range(len(ys) - 1) if ys[j] <= y)
    t = (y - ys[i]) / (ys[i + 1] - ys[i])
    p0 = vs[i - 1] if i > 0 else vs[i]; p1, p2 = vs[i], vs[i + 1]
    p3 = vs[i + 2] if i + 2 < len(vs) else vs[i + 1]
    return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


# ---------------------------------------------------------------- body shell
TOP = [(-2.125, 0.62), (-1.70, 0.75), (-1.25, 0.81), (-0.70, 0.86), (0.0, 0.88), (0.70, 0.89), (1.30, 0.90),
       (1.80, 0.91), (2.125, 0.90)]
ZC = [(-2.125, 0.42), (-1.40, 0.47), (0.0, 0.50), (1.40, 0.52), (2.125, 0.54)]
BOT = 0.17


def ends(u, p):
    """Rounds the nose and tail: 1 along most of the car, falling to 0 at the very ends (superellipse)."""
    u = min(1.0, abs(u))
    return (1.0 - u ** p) ** (1.0 / p)


def half_width(y):
    flare = 0.04 * (math.exp(-((y - FY) / 0.38) ** 2) + math.exp(-((y - RY) / 0.38) ** 2))
    return (0.915 + flare) * ends((y - YMID) / HALF, 7.0)


def arch_z(y):
    """Height of the wheel-arch opening above station y (None outside the arches)."""
    for wy in (FY, RY):
        d = y - wy
        if abs(d) < RA:
            return R + math.sqrt(RA * RA - d * d)
    return None


# Section angles: -90 = bottom centre, 0 = side, 90 = top centre.
SHELL_T = [-90, -62, -38, -18, 0, 16, 32, 46, 58, 68, 76, 83, 90]
SHELL_T_LOD = [-90, -40, 0, 30, 55, 75, 90]


def shell_section(y, thetas):
    """Right-side section points (x, z) bottom -> top."""
    eh = ends((y - YMID) / HALF, 4.5)
    a = half_width(y)
    zc = spline(ZC, y)
    ht = (spline(TOP, y) - zc) * eh
    hb = (zc - BOT) * eh
    pts = []
    for t in thetas:
        r = math.radians(t)
        c, s = abs(math.cos(r)), math.sin(r)
        if s >= 0:
            x = a * c ** (2 / 3.0) * (1 - 0.10 * s * s)        # rounded top with a little tumblehome
            z = zc + ht * s ** (2 / 3.0)
        else:
            x = a * c ** (2 / 4.5)                           # flatter floor
            z = zc - hb * (-s) ** (2 / 4.5)
        pts.append([x, z])
    za = arch_z(y)
    if za is not None:
        za = min(za, spline(TOP, y) - 0.05)
        side = [i for i, (x, z) in enumerate(pts) if x > XW or thetas[i] >= 0]
        zlo, zhi = min(pts[i][1] for i in side), pts[-1][1]
        if za > zlo:
            for i in side:  # squeeze the side wall up above the wheel, keeping the point order
                pts[i][1] = za + (pts[i][1] - zlo) / (zhi - zlo) * (zhi - za)
    return pts


def stations(base_n, arch_n):
    ys = [YMID + HALF * math.sin(math.pi * (i / (base_n - 1) - 0.5)) for i in range(base_n)]
    for wy in (FY, RY):
        ys += [wy - RA - 0.004, wy + RA + 0.004]
        ys += [wy + RA * 0.999 * math.sin(math.pi * (i / (arch_n - 1) - 0.5)) for i in range(arch_n)]
    ys = sorted(ys)
    out = []
    for y in ys:
        if not out or y - out[-1] > 0.025 or y in (YF, YB):
            out.append(y)
    return out


def grid_surface(rings, matfn, closed=True, axis_z=None):
    """Skin rings of Vectors (same length). A ring whose points coincide becomes a single pole vertex.
    matfn(i, j, centre, normal) -> material for the face between rings i, i+1 and ring points j, j+1; the normal
    points away from the line x = 0, z = axis_z(y) (default: the face centre height)."""
    bm = bmesh.new()
    vs = []
    for ring in rings:
        spread = max((p - ring[0]).length for p in ring)
        vs.append([bm.verts.new(ring[0])] * len(ring) if spread < 1e-6 else [bm.verts.new(p) for p in ring])
    m = len(rings[0])
    for i in range(len(vs) - 1):
        A, B = vs[i], vs[i + 1]
        for j in range(m if closed else m - 1):
            k = (j + 1) % m
            quad = [A[j], A[k], B[k], B[j]]
            uniq = []
            for v in quad:
                if v not in uniq: uniq.append(v)
            if len(uniq) < 3: continue
            f = bm.faces.new(uniq)
            c = f.calc_center_median()
            f.normal_update()
            n = f.normal.copy()
            if n.dot(c - Vector((0, c.y, axis_z(c.y) if axis_z else c.z))) < 0: n = -n
            f.material_index = MATS.index(matfn(i, j, c, n))
    return carkit._finish_part(bm, None)


def build_shell(base_n, arch_n, thetas):
    rings = []
    n = len(thetas)
    for y in stations(base_n, arch_n):
        right = shell_section(y, thetas)
        ring = [Vector((x, y, z)) for x, z in right] + [Vector((-x, y, z)) for x, z in reversed(right[1:-1])]
        rings.append(ring)
    lower = thetas.index(0)

    def mat(i, j, c, nrm):
        # dark underside and wheel wells (faces looking down, or the lower section inside an arch); paint elsewhere
        jj = j if j < n - 1 else 2 * n - 3 - j   # mirror the ring index onto the right side
        well = arch_z(c.y) is not None and jj < lower
        return "Trim" if nrm.z < -0.55 or well else "Paint"
    return grid_surface(rings, mat, axis_z=lambda y: spline(ZC, y))


# ---------------------------------------------------------------- canopy
CY0, CYP, CY1 = -0.80, 0.18, 1.18     # canopy front base, peak, rear base
CZ0, CH, CW = 0.74, 0.47, 0.70        # base height, height, half width


def canopy_e(y):
    if y <= CYP:
        return ends((CYP - y) / (CYP - CY0), 2.1)
    return ends((y - CYP) / (CY1 - CYP), 2.5)


def canopy_point(y, b):
    """b in degrees: -20 (below the base, hidden) .. 0 (base, side) .. 90 (roof centre); negative x for the left side
    is handled by the caller."""
    e = canopy_e(y)
    h, w = CH * e, CW * e ** 0.45
    r = math.radians(max(b, 0.0))
    x = w * math.cos(r) ** (2 / 2.6)
    z = CZ0 + h * math.sin(r) ** (2 / 2.6)
    if b < 0:
        z -= 0.10
    return Vector((x, y, z))


def canopy_normal(y, b, side=1):
    p = canopy_point(y, b)
    dy = canopy_point(y + 0.01, b) - canopy_point(y - 0.01, b)
    db = canopy_point(y, min(b + 1, 90)) - canopy_point(y, max(b - 1, 0))
    n = db.cross(dy) if b < 90 else Vector((0, 0, 1))
    if n.length < 1e-9: n = Vector((0, 0, 1))
    n.normalize()
    if n.dot(p - Vector((0, p.y, CZ0))) < 0: n = -n
    return n


CAN_B = [-20, 0, 10, 20, 30, 40, 50, 60, 70, 80, 90]
CAN_B_LOD = [-20, 0, 25, 50, 75, 90]


def canopy_rings(n_rings, betas):
    ys = [CY0 + (CY1 - CY0) * (0.5 - 0.5 * math.cos(math.pi * i / (n_rings - 1))) for i in range(n_rings)]
    rings = []
    for y in ys:
        right = [canopy_point(y, b) for b in betas]
        ring = right + [Vector((-p.x, p.y, p.z)) for p in reversed(right[:-1])]
        rings.append(ring)
    return rings


def flip(p):
    return Vector((-p.x, p.y, p.z))


def patch(y0, y1, b0, b1, ny, nb, mat, off=0.008, mirror_b=False):
    """A window: a grid patch on the canopy, lifted off the surface. With mirror_b the patch runs across the roof
    from b0 on the right over 90 to b0 on the left (windscreen, rear window)."""
    bm = bmesh.new()
    cols = []
    for k in range(nb + 1):
        cols.append((b0 + (b1 - b0) * k / nb, 1))
    if mirror_b:
        cols += [(b0 + (b1 - b0) * k / nb, -1) for k in range(nb - 1, -1, -1)]
    grid = []
    for i in range(ny + 1):
        y = y0 + (y1 - y0) * i / ny
        row = []
        for b, sx in cols:
            p = canopy_point(y, b) + canopy_normal(y, b) * off
            row.append(bm.verts.new(p if sx > 0 else flip(p)))
        grid.append(row)
    for i in range(ny):
        for k in range(len(cols) - 1):
            f = bm.faces.new([grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]])
            f.material_index = MATS.index(mat)
    return carkit._finish_part(bm, None)


# ---------------------------------------------------------------- decals cast onto the body

def ribbon(bvh, faces, rows, cast, across, offsets, mat, off=0.008, avoid=("Glass",), min_dot=0.25):
    """A strip hugging the surface: for each row origin (a point outside the body), rays along `cast` from
    origin + across * o (o in offsets) give the vertices. Rows whose rays miss, hit an avoided material or a surface
    facing away from the ray (dot < min_dot) split the strip."""
    bm = bmesh.new()
    cast = Vector(cast).normalized(); across = Vector(across)
    prev = None
    for origin in rows:
        hits = []
        for o in offsets:
            loc, nrm, idx, _ = bvh.ray_cast(Vector(origin) + across * o, cast)
            if loc is None or MATS[faces[idx].material_index] in avoid or -nrm.dot(cast) < min_dot:
                hits = None; break
            hits.append(bm.verts.new(loc + nrm * off))
        if hits and prev:
            for k in range(len(offsets) - 1):
                f = bm.faces.new([prev[k], hits[k], hits[k + 1], prev[k + 1]])
                f.material_index = MATS.index(mat)
        prev = hits
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    return carkit._finish_part(bm, None)


def lamp(bvh, origin, cast, radius, lens, sides=16, dome=0.05):
    """A round lamp with a dark bezel, set on the body where a ray from `origin` along `cast` hits it."""
    loc, nrm, _, _ = bvh.ray_cast(Vector(origin), Vector(cast).normalized())
    if loc is None: raise RuntimeError(f"lamp ray from {origin} missed the body")
    prof = [(0, -0.03), (radius * 1.18, -0.03), (radius * 1.2, 0.012), (radius * 1.08, 0.022), (radius, 0.018),
            (radius * 0.8, 0.018 + dome * 0.55), (radius * 0.45, 0.018 + dome * 0.9), (0, 0.018 + dome)]
    mats = ["Trim", "Trim", "Trim", "Trim", lens, lens, lens]
    facing = (nrm - Vector(cast).normalized() * 1.5).normalized()   # face mostly along the ray, a little with the body
    return lathe(prof, sides, mats, Matrix.Translation(loc) @ carkit._align_x(facing))


def ellipsoid(center, radii, mat, u=12, v=8):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for vt in bm.verts:
        vt.co = Vector((vt.co.x * radii[0], vt.co.y * radii[1], vt.co.z * radii[2])) + Vector(center)
    return carkit._finish_part(bm, mat)


# ---------------------------------------------------------------- wheel

def toy_wheel(sides=16):
    """Right-hand wheel at the origin (spin axis X, rim toward +X): a rounded tyre, a chrome lip, a dark dish and
    five chunky chrome spokes around a hub. The tread has a vertex exactly at the bottom so it touches the ground."""
    h = TW / 2
    prof = [(0, -h), (R * 0.80, -h), (R * 0.95, -h * 0.86), (R, -h * 0.55), (R, h * 0.55), (R * 0.95, h * 0.86),
            (R * 0.84, h), (R * 0.68, h * 1.02), (R * 0.63, h * 0.90), (R * 0.60, h * 0.40), (R * 0.17, h * 0.40),
            (R * 0.15, h * 0.85), (0, h * 0.92)]
    mats = ["Tyre", "Tyre", "Tyre", "Tyre", "Tyre", "Tyre", "Rim", "Rim", "Trim", "Trim", "Rim", "Rim"]
    bm = lathe(prof, sides, mats)
    for k in range(5):  # spokes: tapered bars from hub to lip, standing proud of the dark dish
        a = 2 * math.pi * k / 5 + math.pi / 2
        d, s = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
        r0, r1, w0, w1 = R * 0.14, R * 0.62, 0.045, 0.030
        x0, x1 = h * 0.40, h * 0.86
        quad = lambda r, w, x: [Vector((x, 0, 0)) + d * r + s * w, Vector((x, 0, 0)) + d * r - s * w]
        pts = [Vector((h * 0.38, 0, 0)) + d * r0 + s * w0, Vector((h * 0.38, 0, 0)) + d * r0 - s * w0,
               Vector((h * 0.38, 0, 0)) + d * r1 - s * w1, Vector((h * 0.38, 0, 0)) + d * r1 + s * w1]
        top = [p + Vector((x1 - h * 0.38 - (0.03 if i >= 2 else 0), 0, 0)) for i, p in enumerate(pts)]
        sb = bmesh.new()
        lo = [sb.verts.new(p) for p in pts]; hi = [sb.verts.new(p) for p in top]
        sb.faces.new(list(reversed(lo))); sb.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            sb.faces.new([lo[i], lo[j], hi[j], hi[i]])
        for f in sb.faces: f.material_index = MATS.index("Rim")
        carkit._finish_part(sb, None)
        vmap = {v: bm.verts.new(v.co) for v in sb.verts}
        for f in sb.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts]); nf.material_index = f.material_index
        sb.free()
    return carkit._finish_part(bm, None)


# ---------------------------------------------------------------- assemble
root = new_scene(CAR)

shell = build_shell(30, 11, SHELL_T)
canopy = grid_surface(canopy_rings(24, CAN_B), lambda i, j, c, n: "Paint")
glass = [
    patch(-0.70, -0.20, 34, 90, 7, 6, "Glass", mirror_b=True),                   # windscreen
    patch(0.62, 1.04, 36, 90, 5, 6, "Glass", mirror_b=True),                     # rear window (seen from the chase camera)
]
for y0, y1 in ((-0.38, 0.08), (0.20, 0.64)):                                     # side windows with a B pillar between
    g = patch(y0, y1, 6, 27, 4, 3, "Glass")
    glass += [g, mirror_x(g)]

# Ray targets for the decals: shell + canopy + glass in one bmesh.
target = bmesh.new()
for part in [shell, canopy] + glass:
    vm = {v: target.verts.new(v.co) for v in part.verts}
    for f in part.faces:
        nf = target.faces.new([vm[v] for v in f.verts]); nf.material_index = f.material_index
target.faces.ensure_lookup_table()
target.normal_update()
bvh = BVHTree.FromBMesh(target)
tf = target.faces

body = MeshBuilder()
body.add(shell, canopy, *glass)

# Racing stripes: bonnet -> roof -> boot, split where they would cross the glass.
ys = [YF + 0.02 + i * 0.06 for i in range(int((YB - YF) / 0.06))]
for xc in (0.19,):
    s = ribbon(bvh, tf, [(xc, y, 3.0) for y in ys], (0, 0, -1), (1, 0, 0), (-0.07, 0.0, 0.07), "Accent", min_dot=0.45)
    body.add(s, mirror=True)
# White side skirts between the wheels.
skirt_rows = [(2.0, y, 0.0) for y in [FY + RA + 0.08 + i * 0.1 for i in range(int((RY - FY - 2 * RA - 0.16) / 0.1) + 1)]]
body.add(ribbon(bvh, tf, [(x, y, 0.33) for x, y, _ in skirt_rows], (-1, 0, 0), (0, 0, 1), (-0.06, 0.0, 0.06), "Accent", min_dot=0.3), mirror=True)
# Friendly face: round headlight eyes and a smiling intake.
body.add(lamp(bvh, (0.50, -3.0, 0.53), (0, 1, 0), 0.135, "HeadLight"), mirror=True)
smile = [(x, -3.0, 0.41 - 0.06 * (1 - (x / 0.24) ** 2)) for x in [-0.24 + 0.048 * i for i in range(11)]]
# The smile is a little grille: a chrome surround with the dark opening standing just proud of it.
body.add(ribbon(bvh, tf, smile, (0, 1, 0), (0, 0, 1), (-0.045, 0.0, 0.045), "Rim", avoid=(), min_dot=0.05, off=0.006))
body.add(ribbon(bvh, tf, smile[1:-1], (0, 1, 0), (0, 0, 1), (-0.026, 0.026), "Trim", avoid=(), min_dot=0.05, off=0.011))
# Rear: big round tail-light pods, dark diffuser with two chrome exhausts.
body.add(lamp(bvh, (0.57, 3.0, 0.66), (0, -1, 0), 0.145, "TailLight"), mirror=True)
body.add(box((0, 1.86, 0.27), (1.00, 0.30, 0.14), "Trim", bevel=0.03))
for x in (0.30,):
    body.add(cylinder((x, 1.90, 0.27), (x, 2.08, 0.27), 0.062, "Rim", 12, cap_mat="Trim"), mirror=True)
# Door mirrors: body-coloured pods on short stalks, dark mirror glass facing back toward the chase camera.
MY = -0.50
mx = canopy_point(MY, 0).x
body.add(ellipsoid((mx + 0.11, MY, 0.93), (0.075, 0.095, 0.058), "Paint", 10, 6), mirror=True)
body.add(ellipsoid((mx + 0.11, MY + 0.07, 0.93), (0.058, 0.03, 0.043), "Glass", 8, 4), mirror=True)
body.add(cylinder((mx - 0.04, MY + 0.02, 0.87), (mx + 0.06, MY, 0.92), 0.026, "Paint", 6), mirror=True)
# Wing: a white aerofoil on two short dark struts, red end plates.
FOIL = [(1.66, 1.105), (1.70, 1.135), (1.80, 1.152), (1.95, 1.145), (2.08, 1.120), (2.10, 1.108), (1.95, 1.096), (1.78, 1.092)]
body.add(prism([(y, z) for y, z in reversed(FOIL)], -0.86, 0.86, "Accent", bevel=0.008))
body.add(box((0.875, 1.88, 1.11), (0.03, 0.40, 0.12), "Paint", bevel=0.012), mirror=True)
body.add(box((0.42, 1.90, 0.98), (0.05, 0.12, 0.24), "Trim", bevel=0.012, rot=(-8, 0, 0)), mirror=True)
body_ob = body.build("Body", COLORS, root, smooth_angle=SMOOTH)

wheels = add_wheels(root, COLORS, FY, RY, TRACK, R, toy_wheel)
for w in wheels.values():
    for p in w.data.polygons: p.use_smooth = True
    w.data.set_sharp_from_angle(angle=math.radians(SMOOTH))

# LOD1: the same surfaces at low resolution, blocky wheels, the big colour blocks only.
lod = MeshBuilder()
lod_shell = build_shell(12, 5, SHELL_T_LOD)
lod_canopy = grid_surface(canopy_rings(8, CAN_B_LOD), lambda i, j, c, n: "Paint" if c.z > CZ0 + CH * 0.85 and -0.3 < c.y < 0.6
                          else ("Glass" if c.z > CZ0 + 0.06 else "Paint"))
lod.add(lod_shell, lod_canopy)
lod_target = bmesh.new()
for part in (lod_shell, lod_canopy):
    vm = {v: lod_target.verts.new(v.co) for v in part.verts}
    for f in part.faces:
        nf = lod_target.faces.new([vm[v] for v in f.verts]); nf.material_index = f.material_index
lod_target.faces.ensure_lookup_table()
lod_target.normal_update()
lod_bvh = BVHTree.FromBMesh(lod_target)
lod_ys = [YF + 0.1 + i * 0.3 for i in range(int((YB - YF - 0.2) / 0.3) + 1)]
lod.add(ribbon(lod_bvh, lod_target.faces, [(0.19, y, 3.0) for y in lod_ys], (0, 0, -1), (1, 0, 0), (-0.07, 0.07), "Accent",
               off=0.015, min_dot=0.45), mirror=True)
lod_wheels(lod, FY, RY, TRACK, R, "Rim", TW)
lod.add(box((0, 1.88, 1.12), (1.76, 0.42, 0.05), "Accent"))
lod.add(box((0.42, 1.90, 0.98), (0.05, 0.12, 0.24), "Trim"), mirror=True)
lod.add(box((0.57, 2.06, 0.66), (0.26, 0.10, 0.22), "TailLight"), mirror=True)
lod.add(box((0.50, -2.0, 0.53), (0.24, 0.10, 0.22), "HeadLight"), mirror=True)
lod.add(box((0, 1.86, 0.27), (1.00, 0.30, 0.14), "Trim"))
lod_ob = lod.build("Body_LOD1", COLORS, root, smooth_angle=SMOOTH)

finish(CAR, root, body_ob, wheels, lod_ob, out_dir_from_argv(CAR), spec_limits(4.25, 1.95, 1.25), budget="detailed")

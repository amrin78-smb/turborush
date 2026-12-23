"""Premium-toy car kit (Blender 5.x): the parts of the "premium toy" look first made for Blaze, parameterised so every
car can use them.

- body shell: smooth superellipse cross-sections lofted along the car, rounded nose and tail, wheel arches cut by
  squeezing the side walls up over each wheel; dark underside and wheel wells
- canopy: a bubble cabin with window patches lying on its surface
- decals ray-cast onto the body (stripes, skirts, grilles) so they hug its curves
- round lamps with bezels, ellipsoids, door mirrors, spoked toy wheels with rounded tyres

A car script calls setup(...) with its proportions, then builds and assembles parts. Shading is smooth with hard
edges above C.SMOOTH degrees and at material borders (carkit.MeshBuilder.build(smooth_angle=...)).
"""
import math
from types import SimpleNamespace
import bmesh
import carkit
from carkit import MATS, lathe
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

# Defaults are Blaze's proportions.
C = SimpleNamespace()
DEFAULTS = dict(
    R=0.37, TRACK=1.60, FY=-1.33, RY=1.30, TW=0.30,
    YF=-2.065, YB=2.085,          # nose and tail of the shell
    ARCH=0.07,                    # wheel-arch radius = R + ARCH
    XW=0.55,                      # wheel wells start this far from the centre line
    SMOOTH=42,
    # shell
    TOP=[(-2.125, 0.62), (-1.70, 0.75), (-1.25, 0.81), (-0.70, 0.86), (0.0, 0.88), (0.70, 0.89), (1.30, 0.90),
         (1.80, 0.91), (2.125, 0.90)],
    ZC=[(-2.125, 0.42), (-1.40, 0.47), (0.0, 0.50), (1.40, 0.52), (2.125, 0.54)],
    BOT=0.17,
    W=0.915,                      # half width
    WIDTH=None,                   # optional spline (y, half width) instead of W
    FLARE=0.04, FLARE_SIG=0.38,   # fender bulge over each axle
    PLAN_F=7.0, PLAN_R=7.0,       # plan-view roundness of nose / tail (higher = blunter)
    SIDE_F=4.5, SIDE_R=4.5,       # side-view roundness of nose / tail
    TOP_EXP=2 / 3.0, BOT_EXP=2 / 4.5, TUMBLE=0.10,
    # canopy
    CY0=-0.80, CYP=0.18, CY1=1.18, CZ0=0.74, CH=0.47, CW=0.70,
    CAN_F=2.1, CAN_R=2.5, CAN_WE=0.45, CAN_SHAPE=2.6, CAN_X=0.0,
)


def setup(**kw):
    C.__dict__.clear()
    C.__dict__.update(DEFAULTS)
    for k, v in kw.items():
        if k not in DEFAULTS: raise KeyError(k)
        setattr(C, k, v)
    C.HALF = (C.YB - C.YF) / 2
    C.YMID = (C.YB + C.YF) / 2
    C.RA = C.R + C.ARCH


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


def ends(u, p):
    """1 along most of the car, falling to 0 at the very ends (superellipse)."""
    u = min(1.0, abs(u))
    return (1.0 - u ** p) ** (1.0 / p)


def _u(y):
    return (y - C.YMID) / C.HALF


def half_width(y):
    flare = C.FLARE * (math.exp(-((y - C.FY) / C.FLARE_SIG) ** 2) + math.exp(-((y - C.RY) / C.FLARE_SIG) ** 2))
    base = spline(C.WIDTH, y) if C.WIDTH else C.W
    return (base + flare) * ends(_u(y), C.PLAN_F if y < C.YMID else C.PLAN_R)


def arch_z(y):
    """Height of the wheel-arch opening above station y (None outside the arches)."""
    for wy in (C.FY, C.RY):
        d = y - wy
        if abs(d) < C.RA:
            return C.R + math.sqrt(C.RA * C.RA - d * d)
    return None


SHELL_T = [-90, -62, -38, -18, 0, 16, 32, 46, 58, 68, 76, 83, 90]
SHELL_T_LOD = [-90, -40, 0, 30, 55, 75, 90]


def shell_section(y, thetas):
    """Right-side section points (x, z) bottom -> top. Angles: -90 bottom centre, 0 side, 90 top centre."""
    eh = ends(_u(y), C.SIDE_F if y < C.YMID else C.SIDE_R)
    a = half_width(y)
    zc = spline(C.ZC, y)
    ht = (spline(C.TOP, y) - zc) * eh
    hb = (zc - C.BOT) * eh
    pts = []
    for t in thetas:
        r = math.radians(t)
        c, s = abs(math.cos(r)), math.sin(r)
        if s >= 0:
            x = a * c ** C.TOP_EXP * (1 - C.TUMBLE * s * s)
            z = zc + ht * s ** C.TOP_EXP
        else:
            x = a * c ** C.BOT_EXP
            z = zc - hb * (-s) ** C.BOT_EXP
        pts.append([x, z])
    za = arch_z(y)
    if za is not None:
        za = min(za, spline(C.TOP, y) - 0.05)
        side = [i for i, (x, z) in enumerate(pts) if x > C.XW or thetas[i] >= 0]
        zlo, zhi = min(pts[i][1] for i in side), pts[-1][1]
        if za > zlo and zhi - zlo > 1e-6:
            for i in side:
                pts[i][1] = za + (pts[i][1] - zlo) / (zhi - zlo) * (zhi - za)
    return pts


def stations(base_n, arch_n):
    ys = [C.YMID + C.HALF * math.sin(math.pi * (i / (base_n - 1) - 0.5)) for i in range(base_n)]
    for wy in (C.FY, C.RY):
        ys += [wy - C.RA - 0.004, wy + C.RA + 0.004]
        ys += [wy + C.RA * 0.999 * math.sin(math.pi * (i / (arch_n - 1) - 0.5)) for i in range(arch_n)]
    ys = sorted(y for y in ys if C.YF < y < C.YB)
    out = [C.YF]
    for y in ys:
        if y - out[-1] > 0.025 and C.YB - y > 0.012:
            out.append(y)
    out.append(C.YB)   # the end stations are always exact (they are the nose and tail poles)
    return out


def grid_surface(rings, matfn, closed=True, axis_z=None):
    """Skin rings of Vectors (same length). A ring whose points coincide becomes a single pole vertex.
    matfn(i, j, centre, normal) -> material; the normal points away from x = 0, z = axis_z(y) (default: face height)."""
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
            uniq = []
            for v in (A[j], A[k], B[k], B[j]):
                if v not in uniq: uniq.append(v)
            if len(uniq) < 3: continue
            f = bm.faces.new(uniq)
            c = f.calc_center_median()
            f.normal_update()
            n = f.normal.copy()
            if n.dot(c - Vector((0, c.y, axis_z(c.y) if axis_z else c.z))) < 0: n = -n
            f.material_index = MATS.index(matfn(i, j, c, n))
    return carkit._finish_part(bm, None)


def build_shell(base_n, arch_n, thetas, paint=None):
    """paint(c, nrm) -> material for the upper body (default "Paint"); the underside and wheel wells are Trim."""
    rings = []
    n = len(thetas)
    for y in stations(base_n, arch_n):
        right = shell_section(y, thetas)
        rings.append([Vector((x, y, z)) for x, z in right] + [Vector((-x, y, z)) for x, z in reversed(right[1:-1])])
    lower = thetas.index(0)

    def mat(i, j, c, nrm):
        jj = j if j < n - 1 else 2 * n - 3 - j
        well = arch_z(c.y) is not None and jj < lower
        if (nrm.z < -0.55 and abs(nrm.y) < 0.45) or well: return "Trim"   # underside, but not a blunt nose/tail cap
        return paint(c, nrm) if paint else "Paint"
    return grid_surface(rings, mat, axis_z=lambda y: spline(C.ZC, y))


# ---------------------------------------------------------------- canopy
CAN_B = [-20, 0, 10, 20, 30, 40, 50, 60, 70, 80, 90]
CAN_B_LOD = [-20, 0, 25, 50, 75, 90]


def canopy_e(y):
    if y <= C.CYP:
        return ends((C.CYP - y) / (C.CYP - C.CY0), C.CAN_F)
    return ends((y - C.CYP) / (C.CY1 - C.CYP), C.CAN_R)


def canopy_point(y, b):
    """b in degrees: -20 (below the base, hidden) .. 0 (base, side) .. 90 (roof centre); right side."""
    e = canopy_e(y)
    h, w = C.CH * e, C.CW * e ** C.CAN_WE
    r = math.radians(max(b, 0.0))
    x = w * math.cos(r) ** (2 / C.CAN_SHAPE)
    z = C.CZ0 + h * math.sin(r) ** (2 / C.CAN_SHAPE)
    if b < 0:
        z -= 0.10
    return Vector((x, y, z))


def canopy_normal(y, b):
    p = canopy_point(y, b)
    dy = canopy_point(y + 0.01, b) - canopy_point(y - 0.01, b)
    db = canopy_point(y, min(b + 1, 90)) - canopy_point(y, max(b - 1, 0))
    n = db.cross(dy) if b < 90 else Vector((0, 0, 1))
    if n.length < 1e-9: n = Vector((0, 0, 1))
    n.normalize()
    if n.dot(p - Vector((0, p.y, C.CZ0))) < 0: n = -n
    return n


def canopy_rings(n_rings, betas):
    ys = [C.CY0 + (C.CY1 - C.CY0) * (0.5 - 0.5 * math.cos(math.pi * i / (n_rings - 1))) for i in range(n_rings)]
    rings = []
    for y in ys:
        right = [canopy_point(y, b) for b in betas]
        rings.append(right + [Vector((-p.x, p.y, p.z)) for p in reversed(right[:-1])])
    return rings


def canopy(n_rings=24, betas=CAN_B, mat=lambda i, j, c, n: "Paint"):
    return grid_surface(canopy_rings(n_rings, betas), mat)


def flip(p):
    return Vector((-p.x, p.y, p.z))


def patch(y0, y1, b0, b1, ny, nb, mat, off=0.008, mirror_b=False):
    """A window: a grid patch on the canopy, lifted off the surface. With mirror_b the patch runs across the roof
    from b0 on the right over 90 to b0 on the left (windscreen, rear window)."""
    bm = bmesh.new()
    cols = [(b0 + (b1 - b0) * k / nb, 1) for k in range(nb + 1)]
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


def windows(front, rear, sides, wb=34, rb=36):
    """Windscreen (y0, y1), rear window (y0, y1) and side windows [(y0, y1), ...] mirrored to both sides."""
    out = []
    if front: out.append(patch(front[0], front[1], wb, 90, 7, 6, "Glass", mirror_b=True))
    if rear: out.append(patch(rear[0], rear[1], rb, 90, 5, 6, "Glass", mirror_b=True))
    for y0, y1 in sides:
        g = patch(y0, y1, 6, 27, 4, 3, "Glass")
        out += [g, carkit.mirror_x(g)]
    return out


# ---------------------------------------------------------------- decals cast onto the body
class Target:
    """Ray target made of several parts (bmeshes)."""

    def __init__(self, parts):
        self.bm = bmesh.new()
        for part in parts:
            vm = {v: self.bm.verts.new(v.co) for v in part.verts}
            for f in part.faces:
                nf = self.bm.faces.new([vm[v] for v in f.verts]); nf.material_index = f.material_index
        self.bm.faces.ensure_lookup_table()
        self.bm.normal_update()
        self.bvh = BVHTree.FromBMesh(self.bm)
        self.faces = self.bm.faces

    def hit(self, origin, cast):
        loc, nrm, idx, _ = self.bvh.ray_cast(Vector(origin), Vector(cast).normalized())
        return loc, nrm, (MATS[self.faces[idx].material_index] if idx is not None else None)


def ribbon(tg, rows, cast, across, offsets, mat, off=0.008, avoid=("Glass",), min_dot=0.25):
    """A strip hugging the surface: rays along `cast` from each row origin + across * o. Misses, avoided
    materials or surfaces facing away (dot < min_dot) split the strip."""
    bm = bmesh.new()
    cast = Vector(cast).normalized(); across = Vector(across)
    prev = None
    for origin in rows:
        hits = []
        for o in offsets:
            loc, nrm, m = tg.hit(Vector(origin) + across * o, cast)
            if loc is None or m in avoid or -nrm.dot(cast) < min_dot:
                hits = None; break
            hits.append(bm.verts.new(loc + nrm * off))
        if hits and prev:
            for k in range(len(offsets) - 1):
                f = bm.faces.new([prev[k], hits[k], hits[k + 1], prev[k + 1]])
                f.material_index = MATS.index(mat)
        prev = hits
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    return carkit._finish_part(bm, None)


def disc(tg, origin, cast, radius, mat, sides=14, off=0.009):
    """A round decal (roundel, badge) lying on the surface where a ray hits it."""
    loc, nrm, _ = tg.hit(origin, cast)
    if loc is None: raise RuntimeError(f"disc ray from {origin} missed the body")
    bm = bmesh.new()
    ax = nrm.orthogonal().normalized(); ay = nrm.cross(ax)
    c = bm.verts.new(loc + nrm * off)
    ring = []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        o = Vector(origin) + (ax * math.cos(a) + ay * math.sin(a)) * radius
        l2, n2, _ = tg.hit(o, cast)
        p = (l2 + n2 * off) if l2 is not None else loc + (ax * math.cos(a) + ay * math.sin(a)) * radius + nrm * off
        ring.append(bm.verts.new(p))
    for k in range(sides):
        f = bm.faces.new([c, ring[k], ring[(k + 1) % sides]])
        f.normal_update()
        if f.normal.dot(nrm) < 0: f.normal_flip()
        f.material_index = MATS.index(mat)
    return carkit._finish_part(bm, None)


def lamp(tg, origin, cast, radius, lens, sides=16, dome=0.05, squash=1.0):
    """A round lamp with a dark bezel, set on the body where a ray from `origin` along `cast` hits it.
    squash < 1 makes it an oval (narrower vertically)."""
    loc, nrm, _ = tg.hit(origin, cast)
    if loc is None: raise RuntimeError(f"lamp ray from {origin} missed the body")
    prof = [(0, -0.03), (radius * 1.18, -0.03), (radius * 1.2, 0.012), (radius * 1.08, 0.022), (radius, 0.018),
            (radius * 0.8, 0.018 + dome * 0.55), (radius * 0.45, 0.018 + dome * 0.9), (0, 0.018 + dome)]
    mats = ["Trim", "Trim", "Trim", "Trim", lens, lens, lens]
    facing = (nrm - Vector(cast).normalized() * 1.5).normalized()
    sq = Matrix.Diagonal((1.0, 1.0, squash, 1.0)) if squash != 1.0 else Matrix()
    return lathe(prof, sides, mats, Matrix.Translation(loc) @ carkit._align_x(facing) @ sq)


def ellipsoid(center, radii, mat, u=12, v=8):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for vt in bm.verts:
        vt.co = Vector((vt.co.x * radii[0], vt.co.y * radii[1], vt.co.z * radii[2])) + Vector(center)
    return carkit._finish_part(bm, mat)


def mirrors(body, my, z, pod="Paint"):
    """Door mirrors: pods on short stalks beside the canopy base at station my, glass facing back."""
    mx = canopy_point(my, 0).x
    body.add(ellipsoid((mx + 0.11, my, z), (0.075, 0.095, 0.058), pod, 10, 6), mirror=True)
    body.add(ellipsoid((mx + 0.11, my + 0.07, z), (0.058, 0.03, 0.043), "Glass", 8, 4), mirror=True)
    body.add(carkit.cylinder((mx - 0.04, my + 0.02, z - 0.06), (mx + 0.06, my, z - 0.01), 0.026, pod, 6), mirror=True)


def tube(pts, radius, mat, sides=8, cap=True):
    """Smooth tube through points (for roll cages, bars)."""
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        q = Vector((0, 0, 1)).rotation_difference(d)
        rings.append([bm.verts.new(p + q @ Vector((math.cos(2 * math.pi * s / sides) * radius,
                                                   math.sin(2 * math.pi * s / sides) * radius, 0))) for s in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(sides):
            bm.faces.new((r0[s], r0[(s + 1) % sides], r1[(s + 1) % sides], r1[s]))
    if cap:
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return carkit._finish_part(bm, mat)


# ---------------------------------------------------------------- wheel

def toy_wheel(sides=16, spokes=5, spoke_mat="Rim", lip_mat="Rim", dish_mat="Trim", knobbly=0.0, deep=1.0, twist=0.0,
              width=None, disc=False, spoke_w=1.0):
    """Right-hand wheel at the origin (spin axis X, rim toward +X): rounded tyre, a lip, a dark dish and chunky spokes
    around a hub. twist (degrees) curves the spokes into turbine blades; disc=True closes the dish flush (aero cover,
    the spokes then read as shallow slots); knobbly > 0 adds off-road tread blocks. The tread has a vertex exactly at
    the bottom so the wheel touches the ground."""
    R, h = C.R, (width or C.TW) / 2
    prof = [(0, -h), (R * 0.80, -h), (R * 0.95, -h * 0.86), (R, -h * 0.55), (R, h * 0.55), (R * 0.95, h * 0.86),
            (R * 0.84, h), (R * 0.68, h * 1.02), (R * 0.63, h * 0.90), (R * 0.60, h * 0.40), (R * 0.17, h * 0.40),
            (R * 0.15, h * 0.85), (0, h * 0.92)]
    if disc:  # flush aero cover: the dish rises to the lip
        prof[8:13] = [(R * 0.63, h * 0.95), (R * 0.40, h * 1.0), (R * 0.17, h * 1.0), (R * 0.15, h * 1.02), (0, h * 1.04)]
    mats = ["Tyre", "Tyre", "Tyre", "Tyre", "Tyre", "Tyre", lip_mat, lip_mat, dish_mat, dish_mat, spoke_mat, spoke_mat]
    if knobbly:  # tyre a little smaller so the blocks reach the same radius
        k = 1 - knobbly
        prof = [(r * k if i < 6 and r > R * 0.9 else r, z) for i, (r, z) in enumerate(prof)]
    bm = lathe(prof, sides, mats)

    def add(sb):
        carkit._finish_part(sb, None)
        vmap = {v: bm.verts.new(v.co) for v in sb.verts}
        for f in sb.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts]); nf.material_index = f.material_index
        sb.free()

    def prism(lo_pts, hi_pts, mat):
        sb = bmesh.new()
        lo = [sb.verts.new(p) for p in lo_pts]; hi = [sb.verts.new(p) for p in hi_pts]
        sb.faces.new(list(reversed(lo))); sb.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            sb.faces.new([lo[i], lo[j], hi[j], hi[i]])
        for f in sb.faces: f.material_index = MATS.index(mat)
        add(sb)

    for k in range(spokes):
        a = 2 * math.pi * k / spokes + math.pi / 2
        d, s = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
        a1 = a + math.radians(twist)
        d1, s1 = Vector((0, math.cos(a1), math.sin(a1))), Vector((0, -math.sin(a1), math.cos(a1)))
        r0, r1 = R * 0.14, R * 0.62
        w0, w1 = spoke_w * 0.045 * (5 / max(spokes, 5)) ** 0.6, spoke_w * 0.030 * (5 / max(spokes, 5)) ** 0.6
        base = Vector((h * (0.98 if disc else 0.38), 0, 0))
        pts = [base + d * r0 + s * w0, base + d * r0 - s * w0, base + d1 * r1 - s1 * w1, base + d1 * r1 + s1 * w1]
        lift = (0.035 if disc else (h * 0.86 - h * 0.38)) * deep
        prism(pts, [p + Vector((lift - (0.03 * deep if i >= 2 and not disc else 0), 0, 0)) for i, p in enumerate(pts)], spoke_mat)
    if knobbly:  # tread blocks around the tyre
        n = sides
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            d, s = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
            r0, r1, hw, ww = R * (1 - knobbly) - 0.01, R, h * 0.75, 0.05
            lo = [d * r0 + s * ww + Vector((hw, 0, 0)), d * r0 - s * ww + Vector((hw, 0, 0)),
                  d * r0 - s * ww - Vector((hw, 0, 0)), d * r0 + s * ww - Vector((hw, 0, 0))]
            prism(lo, [p + d * (r1 - r0) for p in lo], "Tyre")
    return carkit._finish_part(bm, None)


def smooth_wheels(wheels):
    for w in wheels.values():
        for p in w.data.polygons: p.use_smooth = True
        w.data.set_sharp_from_angle(angle=math.radians(C.SMOOTH))


def lod_body(base_n=12, arch_n=5, can_rings=8, canopy_on=True, paint=None):
    """Low-resolution shell (+ canopy with glass blocks) for LOD1. Returns (parts, Target)."""
    parts = [build_shell(base_n, arch_n, SHELL_T_LOD, paint)]
    if canopy_on:
        parts.append(grid_surface(canopy_rings(can_rings, CAN_B_LOD),
                                  lambda i, j, c, n: "Paint" if c.z > C.CZ0 + C.CH * 0.85 and C.CY0 + 0.5 < c.y < C.CY1 - 0.55
                                  else ("Glass" if c.z > C.CZ0 + 0.06 else "Paint")))
    return parts, Target(parts)

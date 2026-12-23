# Turbo Rush 3D scenery props (Blender 5.x, run headless):
#   blender -b --factory-startup -P Tools/Blender/props.py
# Writes Art/Props/Props.fbx (+ .blend and a preview PNG). Every prop is one mesh object "Prop_<id>", origin at the
# centre of its base on the ground, Z up, metres. Colours live in the corner colour attribute "Col":
#   alpha 1.0 = multiply by the track's tint A (leaves, walls, rocks), alpha 0.5 = tint B (roofs), alpha 0 = fixed colour.
# Ambient occlusion is baked with Cycles into the colours (a ground plane is present during the bake, so bases darken
# where they meet the ground). SceneryBuilder stamps these meshes into its merged chunks at race load.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, noise

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Art", "Props")
OUT = os.path.normpath(OUT)
DRAFT = os.environ.get("PROPS_DRAFT") == "1"

# Triangle budgets (the Redmi A3 shows ~45 % of the props on Low; see SceneryBuilder).
BUDGET = {"tree": 220, "pine": 160, "palm": 280, "cactus": 240, "rock": 340, "bush": 140,
          "house": 460, "windmill": 620, "gantry_tower": 240, "gantry_beam": 320}

TINT_A, TINT_B, FIXED = 1.0, 0.5, 0.0


# ---------------------------------------------------------------- helpers
class Part:
    """Accumulates geometry in one bmesh; faces carry an RGBA colour and a smooth flag."""

    def __init__(self):
        self.bm = bmesh.new()
        self.col = {}

    def faces_since(self, n):
        self.bm.faces.ensure_lookup_table()
        return list(self.bm.faces)[n:]

    def mark(self):
        return len(self.bm.faces)

    def paint(self, faces, rgba, smooth=False, shade=None):
        """shade(face_centre) -> multiplier (e.g. lighter on top) applied to rgb."""
        for f in faces:
            c = rgba
            if shade:
                k = shade(f.calc_center_median())
                c = (rgba[0] * k, rgba[1] * k, rgba[2] * k, rgba[3])
            self.col[f] = c
            f.smooth = smooth

    def add_bm(self, src, matrix, rgba, smooth=False, shade=None):
        n = self.mark()
        me = bpy.data.meshes.new("tmp")
        src.to_mesh(me)
        me.transform(matrix)
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        faces = self.faces_since(n)
        self.paint(faces, rgba, smooth, shade)
        return faces

    def build(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.faces.ensure_lookup_table()
        cols = [self.col.get(f, (1, 0, 1, 0)) for f in self.bm.faces]
        smooth = [f.smooth for f in self.bm.faces]
        self.bm.to_mesh(me)
        attr = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
        for poly in me.polygons:
            poly.use_smooth = smooth[poly.index]
            for li in poly.loop_indices:
                attr.data[li].color = cols[poly.index]
        me.color_attributes.active_color = attr
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        self.bm.free()
        return ob


def double_sided(bm):
    """Adds a flipped copy of every face (separate vertices) so thin parts show from both sides."""
    geom = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))["geom"]
    bmesh.ops.reverse_faces(bm, faces=[g for g in geom if isinstance(g, bmesh.types.BMFace)])
    return bm


def icosphere(subdiv, radius):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    return bm


def cone(segments, r1, r2, depth, cap_ends=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap_ends, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth)
    return bm  # centred on the origin, axis Z


def cube(size):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return bm


def grid_box(size, cuts=2):
    """Box with its faces split into a grid, so baked vertex AO can form a gradient across big walls."""
    bm = cube(size)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)
    return bm


def lumpy(bm, seed, amount, scale=1.6):
    off = Vector((seed * 7.31, seed * 3.17, seed * 5.53))
    for v in bm.verts:
        n = noise.noise(v.co * scale + off)
        v.co += v.co.normalized() * n * amount
    return bm


def T(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    from mathutils import Euler
    return Matrix.Translation(Vector(loc)) @ Euler(tuple(math.radians(a) for a in rot)).to_matrix().to_4x4() @ Matrix.Diagonal(Vector(scale)).to_4x4()


def seg_matrix(p0, p1):
    """Matrix mapping a Z-axis primitive of depth 1 centred at the origin onto segment p0->p1."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    return Matrix.Translation((p0 + p1) / 2) @ rot @ Matrix.Diagonal(Vector((1, 1, d.length))).to_4x4()


def tube(part, pts, radii, sides, rgba, smooth=True, cap=True, shade=None):
    """Smooth tube through points (rings perpendicular to the path)."""
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        q = Vector((0, 0, 1)).rotation_difference(d)
        ring = []
        for s in range(sides):
            a = s / sides * math.tau
            ring.append(bm.verts.new(p + q @ Vector((math.cos(a) * radii[i], math.sin(a) * radii[i], 0))))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(sides):
            bm.faces.new((r0[s], r0[(s + 1) % sides], r1[(s + 1) % sides], r1[s]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return part.add_bm(bm, Matrix(), rgba, smooth, shade)


def height_shade(lo, hi, k0=0.78, k1=1.08):
    return lambda c: k0 + (k1 - k0) * max(0.0, min(1.0, (c.z - lo) / max(1e-3, hi - lo)))


TRUNK = (0.45, 0.30, 0.20, FIXED)
TRUNK_L = (0.52, 0.36, 0.24, FIXED)


# ---------------------------------------------------------------- props
def tree(name, seed, lumps):
    rnd = random.Random(seed)
    p = Part()
    h = 3.0 + rnd.random() * 0.6
    tube(p, [(0, 0, -0.4), (0, 0, h * 0.5), (0.05, 0, h)], [0.42, 0.32, 0.26], 6, TRUNK)
    # one short branch into the canopy
    tube(p, [(0, 0, h * 0.55), (0.7, 0.2, h * 0.95)], [0.16, 0.1], 5, TRUNK, cap=False)
    top = h + 1.1
    for i, (dx, dy, dz, r) in enumerate(lumps):
        bm = lumpy(icosphere(2 if r > 1.7 else 1, r), seed * 10 + i, 0.22 * r)
        bmesh.ops.scale(bm, vec=(1, 1, 0.88), verts=bm.verts)
        p.add_bm(bm, T((dx, dy, top + dz)), (1, 1, 1, TINT_A), True, height_shade(top - 2.4, top + 2.4))
    return p.build(name)


def pine(name, seed, tiers):
    rnd = random.Random(seed)
    p = Part()
    tube(p, [(0, 0, -0.4), (0, 0, 2.6)], [0.34, 0.24], 6, TRUNK)
    z = 1.7
    for i, (r, hgt) in enumerate(tiers):
        bm = bmesh.new()
        n = 10
        apex = bm.verts.new((0, 0, z + hgt))
        rim = []
        for s in range(n):
            a = s / n * math.tau + rnd.random() * 0.2
            rr = r * (1.0 if s % 2 == 0 else 0.8)
            rim.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z - (0.25 if s % 2 == 0 else 0.0))))
        for s in range(n):
            bm.faces.new((rim[s], rim[(s + 1) % n], apex))
        bm.faces.new(list(reversed(rim)))
        k = 0.82 + 0.06 * i
        p.add_bm(bm, Matrix(), (k * 0.85, k * 0.95, k * 0.85, TINT_A), False)
        z += hgt * 0.55
    return p.build(name)


def palm(name, seed, bend):
    rnd = random.Random(seed)
    p = Part()
    pts, radii = [], []
    segs = 6
    H = 7.0 + rnd.random()
    for i in range(segs + 1):
        t = i / segs
        pts.append((bend * t * t * 2.2, 0, -0.3 + t * H))
        radii.append(0.36 - 0.12 * t)
    # trunk rings: alternate two browns by building per segment
    for i in range(segs):
        tube(p, pts[i:i + 2], radii[i:i + 2], 6, TRUNK if i % 2 == 0 else (0.6, 0.46, 0.3, FIXED), cap=(i == segs - 1))
    crown = Vector(pts[-1])
    for c in range(2):
        a = c / 2 * math.tau + 0.6
        bm = icosphere(1, 0.22)
        p.add_bm(bm, T(crown + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, -0.25))), (0.42, 0.3, 0.16, FIXED), True)
    fronds = 6
    for f in range(fronds):
        a = f / fronds * math.tau + rnd.random() * 0.3
        d = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-d.y, d.x, 0))
        L = 4.2 + rnd.random() * 0.8
        bm = bmesh.new()
        n = 3
        spine, left, right = [], [], []
        for i in range(n + 1):
            t = i / n
            c = crown + d * (L * t) + Vector((0, 0, 0.9 * math.sin(t * math.pi * 0.8) - 1.6 * t * t))
            w = 0.95 * math.sin(math.pi * min(1.0, t * 1.15 + 0.05))
            droop = Vector((0, 0, -0.35 * w))
            spine.append(bm.verts.new(c + Vector((0, 0, 0.12))))
            left.append(bm.verts.new(c + side * w + droop))
            right.append(bm.verts.new(c - side * w + droop))
        for i in range(n):
            for (a0, a1) in ((left, spine), (spine, right)):
                bm.faces.new((a0[i], a0[i + 1], a1[i + 1], a1[i]))
        double_sided(bm)  # fronds are seen from below too
        p.add_bm(bm, Matrix(), (0.95, 1.0, 0.9, TINT_A), True, lambda c, cz=crown.z: 0.8 + 0.3 * max(0.0, min(1.0, (c.z - cz + 1.6) / 2.0)))
    return p.build(name)


def cactus(name, seed, arms):
    p = Part()
    G = (0.30, 0.60, 0.32, FIXED)

    def ribbed(p0, p1, r, sides=10, steps=3):
        # alternating radius gives the saguaro ribs; smooth shading keeps it soft
        bm = bmesh.new()
        rings = []
        d = (Vector(p1) - Vector(p0))
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        for i in range(steps + 1):
            c = Vector(p0) + d * (i / steps)
            ring = []
            for s in range(sides):
                a = s / sides * math.tau
                rr = r * (1.0 if s % 2 == 0 else 0.86)
                ring.append(bm.verts.new(c + q @ Vector((math.cos(a) * rr, math.sin(a) * rr, 0))))
            rings.append(ring)
        for r0, r1 in zip(rings, rings[1:]):
            for s in range(sides):
                bm.faces.new((r0[s], r0[(s + 1) % sides], r1[(s + 1) % sides], r1[s]))
        top = bm.verts.new(Vector(p1) + d.normalized() * r * 0.8)
        for s in range(sides):
            bm.faces.new((rings[-1][s], rings[-1][(s + 1) % sides], top))
        return p.add_bm(bm, Matrix(), G, True, height_shade(0, 6, 0.85, 1.05))

    H = 5.2
    ribbed((0, 0, -0.3), (0, 0, H), 0.48)
    for (side, z0, out, up) in arms:
        x = side * 0.42
        tube(p, [(x, 0, z0), (x + side * out * 0.7, 0, z0 + 0.15), (x + side * out, 0, z0 + 0.5)], [0.3, 0.3, 0.3], 6, G, cap=False)
        ribbed((x + side * out, 0, z0 + 0.45), (x + side * out, 0, z0 + 0.5 + up), 0.3, 8, 2)
    bm = icosphere(1, 0.2)
    p.add_bm(bm, T((0.1, 0.0, H + 0.38), scale=(1, 1, 0.6)), (1.0, 0.45, 0.65, FIXED), True)  # a pink flower
    return p.build(name)


def rock(name, seed, squash):
    p = Part()
    # Smooth-shaded weathered boulder (a finer icosphere so the silhouette stays round up close).
    bm = lumpy(icosphere(3, 1.0), seed, 0.3, 1.1)
    bmesh.ops.scale(bm, vec=squash, verts=bm.verts)
    for v in bm.verts:
        v.co.z = max(v.co.z, -0.25)
    p.add_bm(bm, T((0, 0, 0.3)), (1, 1, 1, TINT_A), True, height_shade(-0.3, 1.0, 0.82, 1.08))
    return p.build(name)


def bush(name, seed):
    p = Part()
    for i, (dx, dy, r) in enumerate([(0, 0, 0.9), (0.6, 0.3, 0.65), (-0.5, 0.35, 0.6)]):
        bm = lumpy(icosphere(2 if i == 0 else 1, r), seed * 5 + i, 0.2 * r)
        p.add_bm(bm, T((dx, dy, r * 0.65), scale=(1, 1, 0.8)), (0.9, 1.0, 0.85, TINT_A), True, height_shade(0, 1.4, 0.75, 1.05))
    return p.build(name)


WALL = (1, 1, 1, TINT_A)
ROOF = (1, 1, 1, TINT_B)
GLASS = (0.55, 0.78, 0.95, FIXED)
FRAME = (0.97, 0.97, 0.95, FIXED)
DOOR = (0.55, 0.35, 0.22, FIXED)
STONE = (0.62, 0.6, 0.58, FIXED)


def window(p, centre, normal, w=1.1, h=1.2):
    n = Vector(normal)
    rot = Vector((0, -1, 0)).rotation_difference(n).to_matrix().to_4x4()
    p.add_bm(cube((w + 0.24, 0.1, h + 0.24)), Matrix.Translation(Vector(centre) + n * 0.03) @ rot, FRAME)
    p.add_bm(cube((w, 0.1, h)), Matrix.Translation(Vector(centre) + n * 0.07) @ rot, GLASS)


def gable_roof(p, w, d, z, rise, over=0.45):
    """Gable along X: two slabs and two gable triangles (walls colour)."""
    bm = bmesh.new()
    x, y = w / 2 + over, d / 2 + over
    a, b = bm.verts.new((-x, -y, z - 0.15)), bm.verts.new((x, -y, z - 0.15))
    c, e = bm.verts.new((x, 0, z + rise)), bm.verts.new((-x, 0, z + rise))
    f, g = bm.verts.new((x, y, z - 0.15)), bm.verts.new((-x, y, z - 0.15))
    bm.faces.new((a, b, c, e)); bm.faces.new((g, e, c, f))
    double_sided(bm)  # undersides, visible below the eaves
    p.add_bm(bm, Matrix(), ROOF, False, lambda cc: 0.9 + 0.1 * (cc.z - z) / max(rise, 0.1))
    gb = bmesh.new()
    for sx in (-1, 1):
        v0, v1, v2 = gb.verts.new((sx * w / 2, -d / 2, z)), gb.verts.new((sx * w / 2, d / 2, z)), gb.verts.new((sx * w / 2, 0, z + rise - 0.1))
        gb.faces.new((v0, v1, v2) if sx > 0 else (v1, v0, v2))
    p.add_bm(gb, Matrix(), WALL, False)


def house_cottage(name):
    p = Part()
    w, d, h = 8.0, 6.5, 3.6
    p.add_bm(cube((w + 0.3, d + 0.3, 0.5)), T((0, 0, 0.0)), STONE)  # plinth
    p.add_bm(grid_box((w, d, h)), T((0, 0, h / 2)), WALL)
    gable_roof(p, w, d, h, 2.6)
    p.add_bm(cube((0.8, 0.8, 2.2)), T((w * 0.28, d * 0.2, h + 2.0)), (0.75, 0.38, 0.3, FIXED))  # chimney
    p.add_bm(cube((1.3, 0.12, 2.1)), T((0, -d / 2 - 0.04, 1.3)), DOOR)
    p.add_bm(cube((2.0, 1.0, 0.25)), T((0, -d / 2 - 0.6, 0.12)), STONE)  # step
    for x in (-2.6, 2.6):
        window(p, (x, -d / 2, 2.0), (0, -1, 0))
        window(p, (x, d / 2, 2.0), (0, 1, 0))
    window(p, (w / 2, 0, 2.0), (1, 0, 0))
    window(p, (-w / 2, 0, 2.0), (-1, 0, 0))
    return p.build(name)


def house_tall(name):
    p = Part()
    w, d, h = 7.0, 7.0, 6.4
    p.add_bm(cube((w + 0.3, d + 0.3, 0.5)), T((0, 0, 0.0)), STONE)
    p.add_bm(grid_box((w, d, h)), T((0, 0, h / 2)), WALL)
    # hip roof: pyramid frustum
    bm = cone(4, (w / 2 + 0.5) * math.sqrt(2), 0.6, 2.6)
    p.add_bm(bm, T((0, 0, h + 1.2), rot=(0, 0, 45)), ROOF, False)
    p.add_bm(cube((1.3, 0.12, 2.1)), T((-1.6, -d / 2 - 0.04, 1.3)), DOOR)
    # porch roof on posts
    p.add_bm(cube((3.4, 1.8, 0.2)), T((-1.6, -d / 2 - 0.9, 2.8)), ROOF)
    for x in (-3.1, -0.1):
        p.add_bm(cube((0.18, 0.18, 2.6)), T((x, -d / 2 - 1.6, 1.4)), FRAME)
    for z in (2.0, 4.6):
        window(p, (1.8, -d / 2, z), (0, -1, 0))
        window(p, (-1.8, d / 2, z), (0, 1, 0)); window(p, (1.8, d / 2, z), (0, 1, 0))
        window(p, (w / 2, 0, z), (1, 0, 0)); window(p, (-w / 2, 0, z), (-1, 0, 0))
    window(p, (-1.6, -d / 2, 4.6), (0, -1, 0))
    return p.build(name)


def house_hut(name):
    """Beach hut on short stilts with a striped awning: for Coastal."""
    p = Part()
    w, d, h = 5.0, 4.4, 3.0
    for x in (-w / 2 + 0.3, w / 2 - 0.3):
        for y in (-d / 2 + 0.3, d / 2 - 0.3):
            p.add_bm(cube((0.3, 0.3, 1.2)), T((x, y, 0.3)), DOOR)
    p.add_bm(cube((w + 1.0, d + 1.6, 0.2)), T((0, -0.4, 0.9)), (0.78, 0.62, 0.42, FIXED))  # deck
    p.add_bm(grid_box((w, d, h)), T((0, 0, 1.0 + h / 2)), WALL)
    gable_roof(p, w, d, 1.0 + h, 1.4, 0.35)
    p.add_bm(cube((1.1, 0.12, 2.0)), T((0, -d / 2 - 0.04, 2.0)), DOOR)
    window(p, (1.5, -d / 2, 2.6), (0, -1, 0), 0.8, 0.8)
    window(p, (-1.5, -d / 2, 2.6), (0, -1, 0), 0.8, 0.8)
    for i in range(6):  # awning stripes
        x = -w / 2 + (i + 0.5) * w / 6
        p.add_bm(cube((w / 6, 1.3, 0.08)), T((x, -d / 2 - 0.6, 3.5), rot=(-18, 0, 0)), (0.95, 0.95, 0.95, FIXED) if i % 2 else ROOF)
    return p.build(name)


def windmill(name):
    p = Part()
    TOWER, CAP, SAIL, WOOD = (0.97, 0.95, 0.9, FIXED), (0.86, 0.28, 0.22, FIXED), (0.98, 0.97, 0.94, FIXED), (0.55, 0.4, 0.28, FIXED)
    p.add_bm(cone(8, 3.7, 2.4, 14.0), T((0, 0, 7.0 - 0.6)), TOWER, False, height_shade(0, 14, 0.9, 1.04))
    p.add_bm(cube((4.6 * 1.0, 4.6, 0.4)), T((0, 0, 4.6), rot=(0, 0, 22.5)), WOOD)  # gallery
    p.add_bm(cone(8, 2.9, 0.4, 3.2), T((0, 0, 13.4 + 1.6)), CAP, True)
    p.add_bm(cube((1.3, 0.2, 2.2)), T((0, -3.62, 1.1), rot=(-4, 0, 0)), DOOR)
    for z, a in ((6.5, 0), (9.5, 180), (9.5, 90)):
        r = 3.7 - (3.7 - 2.4) * z / 14 + 0.02
        ca, sa = math.cos(math.radians(a - 90)), math.sin(math.radians(a - 90))
        window(p, (ca * r, sa * r, z), (ca, sa, 0), 0.7, 0.9)
    hub = Vector((0, -3.0, 14.2))
    p.add_bm(cone(8, 0.55, 0.45, 1.4), seg_matrix(hub + Vector((0, 1.2, 0)), hub - Vector((0, 0.3, 0))), WOOD, True)
    for b in range(4):
        a = math.radians(20 + b * 90)
        dvec = Vector((math.cos(a), 0, math.sin(a)))
        perp = Vector((-dvec.z, 0, dvec.x))
        r0, r1 = hub + dvec * 0.6, hub + dvec * 8.6
        p.add_bm(cube((0.22, 0.22, 1.0)), seg_matrix(r0, r1 + dvec * 0.3), WOOD)
        bm = bmesh.new()
        q = [bm.verts.new(v) for v in (r0 + dvec * 1.2, r1, r1 + perp * 1.9, r0 + dvec * 1.2 + perp * 1.2)]
        bm.faces.new(q)
        double_sided(bm)
        for v in bm.verts:
            v.co.y -= 0.12
        p.add_bm(bm, Matrix(), SAIL, False)
        for t in (0.35, 0.65):  # lattice bars across the sail
            s0 = r0 + dvec * (1.2 + (8.0 - 1.2) * t)
            p.add_bm(cube((0.1, 0.1, 1.0)), seg_matrix(s0 + Vector((0, -0.18, 0)), s0 + perp * (1.2 + 0.7 * t) + Vector((0, -0.18, 0))), WOOD)
    return p.build(name)


CHECK_W, CHECK_K = (0.97, 0.97, 0.97, FIXED), (0.1, 0.1, 0.12, FIXED)


def gantry_tower(name):
    """One side post of the start gantry (mirrored by the game). Tint A = the track's barrier colour."""
    p = Part()
    p.add_bm(cube((1.6, 1.6, 0.6)), T((0, 0, 0.3)), (0.6, 0.6, 0.62, FIXED))
    p.add_bm(grid_box((0.9, 0.9, 8.6)), T((0, 0, 4.6)), (1, 1, 1, TINT_A), False, height_shade(0, 9, 0.85, 1.05))
    for z in (2.0, 4.0, 6.0):  # bands
        p.add_bm(cube((1.0, 1.0, 0.3)), T((0, 0, z)), CHECK_W)
    # three start lights facing the grid (-Y side), on a small panel
    p.add_bm(cube((0.5, 0.25, 1.7)), T((0, -0.55, 6.8)), CHECK_K)
    for i, c in enumerate([(1.0, 0.25, 0.2), (1.0, 0.8, 0.15), (0.3, 1.0, 0.35)]):
        bm = icosphere(1, 0.19)
        p.add_bm(bm, T((0, -0.68, 7.4 - i * 0.55), scale=(1, 0.5, 1)), (*c, FIXED), True)
    return p.build(name)


def gantry_beam(name):
    """Beam 1 m wide in X (the game stretches it across the road), 1.6 m tall, chequered on both faces."""
    p = Part()
    p.add_bm(cube((1.0, 0.8, 1.6)), T((0, 0, 0)), (1, 1, 1, TINT_A))
    cols, rows = 16, 2
    for face in (-1, 1):
        for r in range(rows):
            for c in range(cols):
                x0, x1 = -0.5 + c / cols, -0.5 + (c + 1) / cols
                z0, z1 = -0.6 + r * 0.6, r * 0.6
                y = face * 0.42
                bm = bmesh.new()
                q = [bm.verts.new(v) for v in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
                bm.faces.new(q if face < 0 else list(reversed(q)))
                p.add_bm(bm, Matrix(), CHECK_W if (r + c) % 2 == 0 else CHECK_K)
    return p.build(name)


# ---------------------------------------------------------------- build, bake, export
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    props = [
        ("tree", tree("Prop_tree_a", 1, [(0, 0, 0, 2.0), (0.9, 0.5, -0.6, 1.3), (-0.8, -0.4, -0.4, 1.2)])),
        ("tree", tree("Prop_tree_b", 2, [(0, 0, 0.2, 1.9), (-0.7, 0.7, -0.5, 1.35)])),
        ("tree", tree("Prop_tree_c", 3, [(0, 0, -0.2, 2.2), (0.3, -0.9, 0.3, 1.25), (-0.6, 0.6, 0.5, 1.15)])),
        ("pine", pine("Prop_pine_a", 4, [(2.6, 3.2), (2.1, 3.0), (1.5, 2.6)])),
        ("pine", pine("Prop_pine_b", 5, [(2.3, 3.6), (1.8, 3.2), (1.3, 2.8), (0.8, 2.0)])),
        ("palm", palm("Prop_palm_a", 6, 0.6)),
        ("palm", palm("Prop_palm_b", 7, -0.9)),
        ("cactus", cactus("Prop_cactus_a", 8, [(1, 1.9, 1.0, 1.5), (-1, 2.7, 0.8, 1.1)])),
        ("cactus", cactus("Prop_cactus_b", 9, [(1, 2.4, 0.9, 1.3)])),
        ("rock", rock("Prop_rock_a", 10, (1.0, 0.9, 0.62))),
        ("rock", rock("Prop_rock_b", 11, (1.1, 0.8, 0.75))),
        ("rock", rock("Prop_rock_c", 12, (0.9, 1.0, 0.55))),
        ("bush", bush("Prop_bush_a", 13)),
        ("house", house_cottage("Prop_house_cottage")),
        ("house", house_tall("Prop_house_tall")),
        ("house", house_hut("Prop_house_hut")),
        ("windmill", windmill("Prop_windmill")),
        ("gantry_tower", gantry_tower("Prop_gantry_tower")),
        ("gantry_beam", gantry_beam("Prop_gantry_beam")),
    ]
    obs = [o for _, o in props]
    # lay out on a grid for the bake (far apart so they do not shade each other) and the preview
    for i, ob in enumerate(obs):
        ob.location = ((i % 5) * 30.0, (i // 5) * 30.0, 0)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(60, 45, 0))
    ground = bpy.context.active_object
    ground.name = "BakeGround"
    ground.location.z = -0.02
    # the beam floats in the game, so it must not get ground AO
    for ob in obs:
        if ob.name == "Prop_gantry_beam":
            ob.location.z = 30.0

    # Cycles AO bake into the colour attribute "AO", then Col *= mix(1, AO, strength)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16 if DRAFT else 96
    scene.world = bpy.data.worlds.new("W")
    scene.world.light_settings.distance = 2.5
    mat = bpy.data.materials.new("Bake")
    for ob in obs + [ground]:
        ob.data.materials.append(mat)
    for ob in obs:
        ao = ob.data.color_attributes.new("AO", 'FLOAT_COLOR', 'CORNER')
        ob.data.color_attributes.active_color = ao
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    scene.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.bake(type='AO')
    strength = {"rock": 0.55, "house": 0.6, "windmill": 0.55, "gantry_tower": 0.5, "gantry_beam": 0.4}
    report = []
    for kind, ob in props:
        me = ob.data
        col, ao = me.color_attributes["Col"], me.color_attributes["AO"]
        s = strength.get(kind, 0.7)
        for i in range(len(col.data)):
            c, a = col.data[i].color, ao.data[i].color[0]
            k = 1.0 - s + s * a
            col.data[i].color = (c[0] * k, c[1] * k, c[2] * k, c[3])
        me.color_attributes.remove(ao)
        me.color_attributes.active_color = me.color_attributes["Col"]
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        ok = tris <= BUDGET[kind]
        report.append((ob.name, tris, BUDGET[kind], ok))
    for n, t, b, ok in report:
        print(f"PROP {n:24s} {t:4d} tris (budget {b}) {'OK' if ok else 'OVER'}")
    if not all(r[3] for r in report) and not DRAFT:
        raise SystemExit("prop over budget")

    os.makedirs(OUT, exist_ok=True)
    # preview: workbench, vertex colours, with sample tints (the game tints from the track palette)
    sample = {"tree": ((0.42, 0.7, 0.3), None), "pine": ((0.25, 0.55, 0.3), None), "palm": ((0.3, 0.7, 0.3), None),
              "rock": ((0.62, 0.58, 0.52), None), "bush": ((0.4, 0.68, 0.3), None),
              "house": ((1.0, 0.93, 0.8), (0.85, 0.3, 0.25)), "gantry_tower": ((0.9, 0.2, 0.2), None), "gantry_beam": ((0.9, 0.2, 0.2), None)}
    for kind, ob in props:
        ta, tb = sample.get(kind, ((1, 1, 1), None))
        tb = tb or ta
        pv = ob.data.color_attributes.new("Preview", 'FLOAT_COLOR', 'CORNER')
        for i, c in enumerate(ob.data.color_attributes["Col"].data):
            c = c.color
            t = ta if c[3] > 0.75 else tb if c[3] > 0.25 else (1, 1, 1)
            pv.data[i].color = (c[0] * t[0], c[1] * t[1], c[2] * t[2], 1)
        ob.data.color_attributes.active_color = pv
    for i, ob in enumerate(obs):
        ob.location = ((i % 7) * 13.0, (i // 7) * 16.0, 0)
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.color_type = 'VERTEX'
    scene.display.shading.light = 'STUDIO'
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 96
    cam.rotation_euler = (math.radians(62), 0, math.radians(-18))
    cam.location = Vector((39, 22, 4)) + cam.rotation_euler.to_matrix() @ Vector((0, 0, 120))
    scene.camera = cam
    for ob in obs:
        if ob.name == "Prop_gantry_beam":
            ob.location.z = 9.0
            ob.scale.x = 10.0
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.filepath = os.path.join(OUT, "Props_preview.png")
    bpy.ops.render.render(write_still=True)

    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Props.blend"))
    # export at the origin
    bpy.data.objects.remove(ground)
    bpy.data.objects.remove(cam)
    for ob in obs:
        ob.location = (0, 0, 0)
        ob.scale = (1, 1, 1)
        ob.data.materials.clear()
        ob.data.color_attributes.remove(ob.data.color_attributes["Preview"])
        ob.data.color_attributes.active_color = ob.data.color_attributes["Col"]
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, "Props.fbx"), use_selection=True, object_types={'MESH'},
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z', axis_up='Y', bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type='FACE', use_triangles=True, colors_type='LINEAR',
        add_leaf_bones=False, bake_anim=False, use_custom_props=False)
    print("PROPS written", os.path.join(OUT, "Props.fbx"))


main()

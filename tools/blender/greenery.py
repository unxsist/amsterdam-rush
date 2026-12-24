"""Greenery & scenery kit (GoGo-lush streets): hedges, flower beds, clover tufts,
bushes, cherry / palm / cone trees, square planters, glowing bollards and a
small plaza fountain.

Style: big soft toy shapes, chunky pillow leaves (geo.leaf_cover / leaf_clump,
per-leaf shade variation in COLOR_0), sunny yellow-green `leaf.fresh`, deeper
`leaf.deep` for palms/topiaries; `tint` = per-instance blossom colour.
All static, one joined object, origin bottom-centre, front +Y."""
import math
import random

from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

import props

FRESH = "leaf.fresh"
DEEP = "leaf.deep"


def ground(o):
    lo, _ = util.bounds([o])
    o.data.transform(geo.to_matrix((0, 0, -lo.z)))
    return o


def bloom(pos, mat, r=0.08, eye="plain.yellow", tilt=(0, 0)):
    """Chunky flower head: a soft five-lobed cushion (6-seg lathe) + a round eye."""
    pos = Vector(pos)
    p = [geo.lathe([(0.0, -r * 0.35), (r * 0.75, -r * 0.3), (r, 0.0), (r * 0.8, r * 0.3), (0.0, r * 0.32)], pos, mat,
                   segs=6, shade="smooth", name="bloom"),
         geo.sphere(r * 0.42, pos + Vector((0, 0, r * 0.3)), eye, scale=(1, 1, 0.7), segs=6, rings=3, name="eye")]
    if tilt != (0, 0):
        geo.rotate_about(p, pos, (tilt[0], tilt[1], 0))
    return p


def mound(center, size, mat=FRESH, n=24, seed=0, leaf=0.3, p=2.4, zmin=-0.2, **kw):
    """Low leafy mound (superellipsoid core + pillow leaves)."""
    return geo.leaf_cover(center, geo.superellipsoid_fn(size, p), mat, n=n, seed=seed, leaf=leaf, zmin=zmin,
                          core_segs=(8, 5), **kw)


# --------------------------------------------------------------------------
# hedges, beds, tufts
# --------------------------------------------------------------------------
@model("hedge_block", "greenery", dims={"x": (1.9, 2.25), "y": (0.7, 1.0), "z": (0.8, 1.1)}, budget=1500)
def build_hedge_block():
    """2 m long rounded boxy hedge (lines up end to end along X)."""
    fn = geo.superellipsoid_fn((1.78, 0.68, 0.8), p=5.0, pz=4.0)
    p = geo.leaf_cover((0, 0, 0.42), fn, FRESH, n=96, seed=5, leaf=0.34, zmin=-0.8, droop=14, vary=0.16,
                       core_segs=(16, 10), lift=1.02)
    o = util.static(p, "hedge_block")
    return [ground(o)]


@model("flower_bed", "greenery", dims={"x": (1.9, 2.2), "y": (0.9, 1.2), "z": (0.5, 0.95)}, budget=1500)
def build_flower_bed():
    """2x1 m raised bed: fat rounded stone kerb, dark soil, leafy mounds with
    chunky blooms (`tint`, a few white)."""
    mats.set_color("tint", "#F2577A")
    L, D, H = 2.0, 1.0, 0.3
    p = [geo.sweep2d(geo.rrect_pts(0, 0, L - 0.24, D - 0.24, 0.12, 2), geo.round_profile(0.12, H, 0.05, 1, 0.0),
                     "plain.stucco", True, plane="xy", name="kerb"),
         geo.box((L - 0.22, D - 0.22, H - 0.04), (0, 0, (H - 0.04) / 2), "plain.soil", skip=("-z",), name="soil")]
    rnd = random.Random(3)
    spots = ((-0.6, 0.0, 0.62), (0.05, 0.05, 0.7), (0.62, -0.02, 0.6))
    for i, (x, y, s) in enumerate(spots):
        p += mound((x, y, H + 0.06), (s, 0.68, 0.42), n=16, seed=20 + i, leaf=0.26)
    k = 0
    for i, (x, y, s) in enumerate(spots):
        for j in range(4):
            a = j * math.tau / 4 + rnd.uniform(-0.4, 0.4) + i
            d = rnd.uniform(0.1, 0.22)
            fx, fy = x + math.cos(a) * d * s / 0.6, y + math.sin(a) * d
            fz = H + 0.06 + 0.2 - (d / 0.4) ** 2 * 0.12
            p += bloom((fx, fy, fz), "plain.white" if k % 5 == 2 else "tint", r=0.085,
                       tilt=(rnd.uniform(-15, 15), rnd.uniform(-15, 15)))
            k += 1
    return [util.static(p, "flower_bed")]


@model("grass_tuft", "greenery", dims={"x": (0.4, 0.8), "z": (0.15, 0.4)}, budget=700)
def build_grass_tuft():
    """Little clover-like tuft: a few three-lobed clover leaves + chunky blades."""
    p = []
    rnd = random.Random(7)
    for i in range(5):
        a = i * math.tau / 5 + rnd.uniform(-0.3, 0.3)
        d = 0.08 + 0.12 * (i % 2)
        c = Vector((math.cos(a) * d, math.sin(a) * d, rnd.uniform(0.09, 0.17)))
        p.append(geo.tube((c.x * 0.4, c.y * 0.4, 0.0), c, 0.012, FRESH, segs=4))
        rot = rnd.uniform(0, 360)
        for k in range(3):
            b = math.radians(rot + k * 120)
            lobe = geo.blob((0.11, 0.1, 0.035), c + Vector((math.cos(b) * 0.05, math.sin(b) * 0.05, 0.0)), FRESH,
                            p=2.0, rot=(0, -14, math.degrees(b)), segs=8, rings=3, name="lobe")
            p.append(lobe)
    for i in range(4):
        a = i * math.tau / 4 + 0.6
        base = Vector((math.cos(a) * 0.04, math.sin(a) * 0.04, 0))
        tip = base * 3.5 + Vector((0, 0, rnd.uniform(0.16, 0.22)))
        p.append(geo.tube(base, tip, 0.032, "leaf", r1=0.012, segs=5, shade="smooth"))
    ao_ = util.static(p, "grass_tuft")
    return [ground(ao_)]


# --------------------------------------------------------------------------
# bushes
# --------------------------------------------------------------------------
@model("bush_round_b", "greenery", dims={"x": (1.1, 1.8), "z": (0.8, 1.3)}, budget=1500)
def build_bush_round_b():
    """Big round puffy bush with a couple of side lumps (sunny green)."""
    p = geo.leaf_cover((0, 0, 0.5), geo.superellipsoid_fn((1.3, 1.22, 1.0), 2.3), FRESH, n=70, seed=9, leaf=0.34,
                       zmin=-0.45)
    p += mound((0.55, 0.32, 0.28), (0.62, 0.58, 0.5), n=18, seed=31, leaf=0.28)
    p += mound((-0.5, 0.3, 0.24), (0.52, 0.5, 0.44), n=14, seed=32, leaf=0.26, base_dark=0.05)
    return [ground(util.static(p, "bush_round_b"))]


@model("bush_flowering", "greenery", dims={"x": (1.0, 1.7), "z": (0.8, 1.3)}, budget=1500)
def build_bush_flowering():
    """Rounded shrub dotted with fat blossom balls (`tint`, hydrangea-ish)."""
    mats.set_color("tint", "#F49AC1")
    p = geo.leaf_cover((0, 0, 0.48), geo.superellipsoid_fn((1.25, 1.15, 0.95), 2.4), "leaf", n=62, seed=13,
                       leaf=0.33, zmin=-0.45)
    rnd = random.Random(5)
    fn = geo.superellipsoid_fn((1.25, 1.15, 0.95), 2.4)
    golden = math.pi * (3 - math.sqrt(5))
    n = 15
    for i in range(n):
        z = 1 - 1.35 * (i + 0.5) / n
        r = math.sqrt(max(0.0, 1 - z * z))
        d = Vector((math.cos(golden * i * 1.7) * r, math.sin(golden * i * 1.7) * r, z))
        q = fn(d) * 1.06 + Vector((0, 0, 0.48))
        s = rnd.uniform(0.22, 0.28)
        p.append(geo.blob((s, s, s * 0.8), q, "tint", p=2.6, rot=(0, 0, rnd.uniform(0, 90)), segs=8, rings=4,
                          name="blossom"))
    return [ground(util.static(p, "bush_flowering"))]


# --------------------------------------------------------------------------
# trees
# --------------------------------------------------------------------------
@model("tree_cherry", "greenery", dims={"z": (3.6, 5.0)}, budget=2500)
def build_tree_cherry():
    """Pink blossom tree: leaning chunky trunk forking into an umbrella of fluffy
    blossom clumps (canopy `tint`, so it can be white/pink/plum), a few petals
    on the ground."""
    mats.set_color("tint", "#F7A8C8")
    p = [props.trunk(2.0, 0.25, 0.17, flare=1.8, segs=9, mat="plain.wooddark", lean=(0.25, 0.0))]
    tips = []
    for a, l, z in ((10, 1.0, 3.0), (130, 0.95, 3.1), (250, 0.9, 2.95)):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        tip = d * l + Vector((0.25, 0, z))
        p.append(geo.tube((0.22, 0, 1.75), tip, 0.14, "plain.wooddark", r1=0.07, segs=6, shade="smooth"))
        tips.append(tip)
    clumps = [(Vector((0.2, 0, 3.75)), 0.95)]
    for k, t in enumerate(tips):
        clumps.append((t + Vector((0, 0, 0.35)), 0.82))
    for k in range(3):
        a = math.radians(70 + 120 * k)
        clumps.append((Vector((0.2 + math.cos(a) * 1.3, math.sin(a) * 1.3, 3.3)), 0.68))
    p += props.canopy(clumps, "tint", lambda R: int(34 * R), 0.62, seed=17, flat=0.86)
    rnd = random.Random(2)
    for i in range(9):  # fallen petals
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0.6, 1.7)
        p.append(geo.blob((0.2, 0.15, 0.025), (math.cos(a) * d, math.sin(a) * d, 0.012), "tint", p=2.0,
                          rot=(0, 0, rnd.uniform(0, 180)), segs=6, rings=2, name="petal"))
    return [ground(util.static(p, "tree_cherry"))]


def _frond(base, ang, length, rise, droop, w, seed):
    """One chunky palm frond: arcs up and out, droops at the tip, lobed edge."""
    rnd = random.Random(seed)
    d = Vector((math.cos(ang), math.sin(ang), 0))
    n = 12
    path, widths = [], []
    for i in range(n):
        t = i / (n - 1)
        h = rise * math.sin(t * math.pi * 0.6) - droop * t ** 2.2
        path.append(Vector(base) + d * (length * t) + Vector((0, 0, h)))
        env = math.sin(math.pi * (0.1 + 0.82 * t)) ** 0.55
        lobe = 1.0 if i % 2 == 0 else 0.7
        widths.append(max(0.06, w * env * (lobe if 0 < i < n - 1 else 1.0)) * rnd.uniform(0.95, 1.05))
    widths[0] = 0.04
    return geo.ribbon(path, widths, DEEP, thick=0.06, keel=0.18, name="frond")


@model("tree_palm", "greenery", dims={"z": (4.2, 6.0)}, budget=2500)
def build_tree_palm():
    """Chunky toy palm: curved trunk of stacked fat rings, a crown of broad
    lobed fronds (`leaf.deep`) and a bunch of coconuts."""
    p = []
    H = 4.4
    rings = 9
    lean = 0.75

    def axis(t):
        return Vector((lean * t ** 1.8, 0, H * t))
    for i in range(rings):
        t0, t1 = i / rings, (i + 1) / rings
        a, b = axis(t0), axis(t1)
        r0 = 0.24 - 0.07 * t0
        r1 = 0.24 - 0.07 * t1
        seg = geo.lathe([(0.0, 0.0), (r0 * 0.92, 0.0), (r0 * 1.04, 0.05), (r1 * 1.18, (b - a).length * 0.86),
                         (r1 * 0.95, (b - a).length * 1.02), (0.0, (b - a).length * 1.02)], (0, 0, 0),
                        "plain.trunk" if i % 2 == 0 else "plain.wood", segs=9, shade="smooth", name="ring")
        q = Vector((0, 0, 1)).rotation_difference((b - a).normalized())
        seg.data.transform(geo.to_matrix(a, q))
        p.append(seg)
    top = axis(1.0)
    p.append(geo.sphere(0.22, top + Vector((0, 0, 0.06)), DEEP, scale=(1, 1, 0.7), segs=8, rings=5, name="heart"))
    for k in range(3):
        a = k * math.tau / 3 + 0.5
        p.append(geo.sphere(0.13, top + Vector((math.cos(a) * 0.17, math.sin(a) * 0.17, -0.14)), "plain.wooddark",
                            segs=8, rings=5, name="coconut"))
    n = 8
    for k in range(n):
        ang = k * math.tau / n + (0.2 if k % 2 else 0.0)
        long_ = 2.4 if k % 2 == 0 else 2.0
        p.append(_frond(top + Vector((0, 0, 0.05)), ang, long_, 0.55 if k % 2 == 0 else 0.75,
                        2.0 if k % 2 == 0 else 1.5, 0.34, seed=k))
    o = util.static(p, "tree_palm")
    ao_ = ground(o)
    # recentre the trunk base on the origin (lean goes +X)
    return [ao_]


@model("tree_cone", "greenery", dims={"z": (3.2, 4.6)}, budget=2500)
def build_tree_cone():
    """Round-cone topiary / poplar: a plump leafy cone on a short trunk."""
    p = [props.trunk(0.9, 0.12, 0.09, flare=1.8, segs=8)]
    base = geo.superellipsoid_fn((1.6, 1.6, 3.2), p=2.2)
    fn = geo.taper_fn(base, lambda t: 1.0 - 0.72 * t ** 1.4 if t > 0.35 else 1.0 - 0.72 * 0.35 ** 1.4 -
                      (0.35 - t) * 0.35)
    p += geo.leaf_cover((0, 0, 2.3), fn, DEEP, n=150, seed=4, leaf=0.36, zmin=-0.92, droop=24, vary=0.2,
                        core_segs=(10, 8))
    return [ground(util.static(p, "tree_cone"))]


# --------------------------------------------------------------------------
# planters, lights, fountain
# --------------------------------------------------------------------------
@model("planter_square", "greenery", dims={"x": (0.9, 1.3), "z": (1.2, 1.8)}, budget=1500)
def build_planter_square():
    """Chunky white cube planter (soft rim, tint band) with a round bush."""
    mats.set_color("tint", "#7FB8E6")
    S = 0.9
    p = [geo.box((S, S, 0.66), (0, 0, 0.36), "plain.white", bevel=0.09, seg=2, bevel_edges="vis", name="planter"),
         geo.box((S + 0.08, S + 0.08, 0.1), (0, 0, 0.69), "plain.white", bevel=0.045, seg=2, name="rim"),
         geo.box((S + 0.03, S + 0.03, 0.1), (0, 0, 0.42), "tint", bevel=0.04, seg=1, name="band"),
         geo.box((S - 0.08, S - 0.08, 0.06), (0, 0, 0.03), "plain.stone", bevel=0.02, name="foot"),
         geo.box((S - 0.1, S - 0.1, 0.04), (0, 0, 0.73), "plain.soil", name="soil")]
    p += geo.leaf_cover((0, 0, 1.12), geo.superellipsoid_fn((0.98, 0.98, 0.84), 2.4), FRESH, n=56, seed=21,
                        leaf=0.3, zmin=-0.55)
    return [ground(util.static(p, "planter_square"))]


@model("bollard_light", "greenery", dims={"z": (0.6, 1.0)}, budget=500)
def build_bollard_light():
    """Small glowing plaza bollard: soft dark post, wide glowing band, round cap."""
    d = "plain.black"
    p = [geo.lathe([(0.0, 0.0), (0.17, 0.0), (0.17, 0.06), (0.13, 0.1), (0.12, 0.56), (0.0, 0.56)], (0, 0, 0), d,
                   segs=14, name="post"),
         geo.cyl(0.115, 0.14, (0, 0, 0.63), "lamp", segs=14, name="glow"),
         geo.lathe([(0.0, 0.0), (0.145, 0.0), (0.15, 0.05), (0.12, 0.1), (0.0, 0.13)], (0, 0, 0.7), d, segs=14,
                   name="cap")]
    return [util.static(p, "bollard_light")]


@model("fountain_small", "greenery", dims={"x": (2.4, 3.2), "z": (1.4, 2.2)}, budget=1500)
def build_fountain_small():
    """Round plaza fountain: fat stone rim, plain blue water, pedestal with a
    bowl spilling chunky water arcs and a little jet on top."""
    st, w = "plain.stucco", "plain.water"
    R = 1.4
    p = [geo.lathe([(0.0, 0.0), (R, 0.0), (R + 0.04, 0.06), (R, 0.34), (R - 0.03, 0.42), (R - 0.14, 0.46),
                    (R - 0.25, 0.42), (R - 0.27, 0.2), (0.0, 0.2)], (0, 0, 0), st, segs=16, name="basin")]
    p.append(geo.lathe([(R - 0.26, 0.0), (R - 0.26, 0.12), (0.0, 0.12)], (0, 0, 0.2), w, segs=16, name="water"))
    p.append(geo.lathe([(0.0, 0.0), (0.42, 0.0), (0.36, 0.1), (0.2, 0.2), (0.17, 0.75), (0.22, 0.85), (0.0, 0.85)],
                       (0, 0, 0.3), st, segs=12, name="pedestal"))
    p.append(geo.lathe([(0.0, 0.0), (0.22, 0.0), (0.58, 0.14), (0.66, 0.26), (0.6, 0.3), (0.0, 0.3)], (0, 0, 1.08), st,
                       segs=16, name="bowl"))
    p.append(geo.lathe([(0.57, 0.0), (0.57, 0.04), (0.0, 0.04)], (0, 0, 1.32), w, segs=12, name="bowlwater"))
    # water arcing from the bowl lip down into the basin (chunky tapered spouts)
    for k in range(6):
        a = k * math.tau / 6
        d = Vector((math.cos(a), math.sin(a), 0))
        pts = [d * (0.62 + 0.42 * t) + Vector((0, 0, 1.33 + 0.12 * t - 1.1 * t * t)) for t in
               (0.0, 0.33, 0.66, 1.0)]
        p.append(geo.ribbon(pts, [0.08, 0.075, 0.065, 0.06], w, thick=0.08, keel=0.0, up=tuple(d),
                            name="spill"))
        p.append(geo.blob((0.2, 0.2, 0.08), pts[-1] + Vector((0, 0, -0.01)), "plain.white", p=2.0, segs=6,
                          rings=3, name="splash"))
    # little jet: stacked soft blobs
    p.append(geo.cyl(0.07, 0.16, (0, 0, 1.44), st, segs=8, name="spout"))
    p.append(geo.blob((0.2, 0.2, 0.34), (0, 0, 1.68), w, p=2.0, segs=10, rings=6, name="jet"))
    p.append(geo.blob((0.3, 0.3, 0.12), (0, 0, 1.52), w, p=2.0, segs=10, rings=4, name="jetfoot"))
    return [util.static(p, "fountain_small")]

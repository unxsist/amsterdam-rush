"""Plaza landmarks: cute toy showpieces for each city's plaza corner
(~6-10 m footprint fits a 16x16 m plaza corner). Static, origin bottom-centre,
front +Y, except the windmill (multi-part: `Body` + `Sails`, pivot at the hub)."""
import math

from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

import citykits as K
import greenery
import props

BRONZE = "plain.bronze"
BRONZE_L = "plain.bronzelight"
MOSAIC = K.MOSAIC


def _colors():
    mats.get(BRONZE, "#B0744A")
    mats.get(BRONZE_L, "#D69B66")
    mats.get("plain.jade", "#3E9C88")
    mats.get("plain.vermilion", "#E5533D")


def beam(a, b, w0, w1=None, mat=BRONZE, bevel=0.06, name="beam"):
    """Square tapered beam from point a to b (w = full width at a / b)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    w1 = w0 if w1 is None else w1
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o = geo.box((w0, w0, d.length), (0, 0, 0), mat, taper=(w1 / w0, w1 / w0), bevel=bevel, seg=1, name=name)
    o.data.transform(geo.to_matrix((a + b) / 2, q))
    return o


def plaza_pad(sx, sy, mat="plain.stucco", h=0.16):
    return geo.box((sx, sy, h), (0, 0, h / 2), mat, bevel=h * 0.45, seg=2, bevel_edges="vis", name="pad")


def nlathe(prof, segs, mat, rot=(0, 0, 0), name="nlathe"):
    """Lathe with exactly `segs` sides (no automatic extra segments): octagons."""
    keep = geo.SEG_SCALE
    geo.set_seg_scale(None)
    try:
        return geo.lathe(prof, (0, 0, 0), mat, segs=segs, rot=rot, name=name)
    finally:
        geo.set_seg_scale(keep)


# --------------------------------------------------------------------------
# Paris: mini Eiffel tower
# --------------------------------------------------------------------------
@model("landmark_eiffel", "landmarks", dims={"x": (4.5, 7.0), "z": (9.0, 11.0)}, budget=5000)
def build_landmark_eiffel():
    """Chunky toy Eiffel tower ~10 m: four splayed legs joined by big arches,
    two platforms with gold rails, tapering top and a glowing beacon."""
    _colors()
    p = [plaza_pad(5.8, 5.8, h=0.16)]
    z1, z2, z3 = 3.0, 6.0, 8.9
    foot, mid, top = 2.15, 0.95, 0.46
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(beam((sx * foot, sy * foot, 0.1), (sx * mid, sy * mid, z1), 0.7, 0.46, name="leg"))
            p.append(geo.box((0.95, 0.95, 0.22), (sx * foot, sy * foot, 0.25), BRONZE_L, bevel=0.08, seg=1,
                             name="legfoot"))
            p.append(beam((sx * mid * 0.95, sy * mid * 0.95, z1), (sx * top, sy * top, z2), 0.4, 0.28, name="leg2"))
    # big base arches on all four sides (half-tori)
    for k in range(4):
        a = geo.torus(1.62, 0.17, (0, 0, 0.95), BRONZE_L, rot=(90, 0, 0), segs=14, rsegs=5,
                      arc=(0.0, math.pi), name="arch")
        geo.move(a, (0, -1.82, 0))
        geo.rotate_about(a, (0, 0, 0), (0, 0, 90 * k))
        p.append(a)
    # cross braces on the middle section (chunky X on each side)
    for k in range(4):
        q = []
        for s in (-1, 1):
            q.append(beam((s * 0.78, 0.8, z1 + 0.35), (-s * 0.5, 0.52, z2 - 0.45), 0.12, 0.1, BRONZE_L, bevel=0.03,
                          name="brace"))
        geo.rotate_about(q, (0, 0, 0), (0, 0, 90 * k))
        p += q
    # platforms with gold rails
    for (z, w, th) in ((z1, 2.75, 0.34), (z2, 1.3, 0.26)):
        p.append(geo.box((w, w, th), (0, 0, z + th / 2), BRONZE_L, bevel=0.1, seg=2, name="deck"))
        p.append(geo.sweep2d(geo.rrect_pts(0, 0, w - 0.12, w - 0.12, 0.08, 1),
                             geo.round_profile(0.08, z + th + 0.32, 0.03, 1, z + th), "plain.gold", True,
                             plane="xy", name="rail"))
    # spire: tapering column to the top cabin, beacon on a mast
    p.append(beam((0, 0, z2 + 0.2), (0, 0, z3), 0.62, 0.3, name="spire"))
    for zz in (z2 + 1.0, z2 + 1.9):
        w = 0.62 - (zz - z2 - 0.2) / (z3 - z2 - 0.2) * 0.32
        p.append(geo.box((w + 0.1, w + 0.1, 0.1), (0, 0, zz), BRONZE_L, bevel=0.03, name="band"))
    p.append(geo.box((0.5, 0.5, 0.42), (0, 0, z3 + 0.2), BRONZE_L, bevel=0.1, seg=2, name="cabin"))
    p.append(geo.cyl(0.05, 0.75, (0, 0, z3 + 0.75), BRONZE, segs=6, name="mast"))
    p.append(geo.sphere(0.15, (0, 0, z3 + 1.18), "lamp", segs=10, rings=6, name="beacon"))
    # little flower beds at two corners of the pad (lush plaza)
    for sx in (-1, 1):
        p += greenery.mound((sx * 2.55, 2.55, 0.28), (0.6, 0.6, 0.4), n=12, seed=40 + sx, leaf=0.26)
        p += greenery.bloom((sx * 2.5, 2.6, 0.55), "plain.pink" if sx < 0 else "plain.red", r=0.1)
    return [K.B.clamp_z(util.static(p, "landmark_eiffel"), 99.0)]


# --------------------------------------------------------------------------
# Tokyo: five-tier pagoda
# --------------------------------------------------------------------------
def pagoda_roof(R, z0, rise, mat="plain.jade", flick=0.32):
    """Square concave roof (eave half-width R at z0) with flicked-up corners."""
    r2 = math.sqrt(2)
    prof = [(R * 0.62 * r2, z0 - 0.02), (R * r2, z0 - 0.02), (R * r2, z0 + 0.1), (R * 0.82 * r2, z0 + rise * 0.3),
            (R * 0.55 * r2, z0 + rise * 0.72), (R * 0.32 * r2, z0 + rise), (0.0, z0 + rise + 0.02)]
    o = K.square_lathe(prof, (0, 0, 0), mat, name="proof")
    cs = [R * f for f in (-0.75, -0.4, 0.0, 0.4, 0.75)]
    geo.cut(o, "x", cs)
    geo.cut(o, "y", cs)

    def f(v):
        ax, ay = abs(v.x), abs(v.y)
        m = max(ax, ay)
        if m < R * 0.5:
            return v
        c = min(ax, ay) / max(m, 1e-6)
        w = (m - R * 0.5) / (R * 0.5)
        return Vector((v.x, v.y, v.z + flick * (c ** 2.2) * w ** 2))
    geo.deform(o, f)
    return o


@model("landmark_pagoda", "landmarks", dims={"x": (5.0, 8.0), "z": (8.0, 10.5)}, budget=5000)
def build_landmark_pagoda():
    """Toy five-tier pagoda ~9 m: stone plinth with steps, vermilion tiers with
    white panels, jade upturned roofs and a gold spire."""
    _colors()
    mats.set_color("tint", "#F7A8C8")
    red, wh = "plain.vermilion", "plain.white"
    p = [plaza_pad(6.4, 6.4, mat="plain.stone", h=0.5)]
    p.append(geo.box((1.6, 0.9, 0.25), (0, 3.55, 0.125), "plain.stone", bevel=0.06, seg=1, name="step"))
    z = 0.5
    n = 5
    for i in range(n):
        w = 2.9 - i * 0.38
        h = 1.2 - i * 0.07
        p.append(geo.box((w, w, h), (0, 0, z + h / 2), red, bevel=0.08, seg=1, bevel_edges="z", name="tier"))
        for k in range(4):  # white panel + dark door/window on every side
            q = [geo.box((w * 0.56, 0.06, h * 0.62), (0, w / 2 + 0.01, z + h * 0.5), wh, bevel=0.03, name="panel"),
                 geo.box((w * 0.22, 0.05, h * 0.48), (0, w / 2 + 0.04, z + h * 0.46),
                         "plain.wooddark" if i == 0 else "window", bevel=0.02, name="opening")]
            geo.rotate_about(q, (0, 0, 0), (0, 0, 90 * k))
            p += q
        rz = z + h
        R = w / 2 + 0.75 - i * 0.04
        p.append(geo.box((w + 0.2, w + 0.2, 0.1), (0, 0, rz + 0.02), "plain.wooddark", bevel=0.03, name="bracket"))
        p.append(pagoda_roof(R, rz + 0.06, 0.55 - i * 0.03))
        z = rz + 0.36
    # spire: gold rings on a pole + a jewel
    top = z + 0.2
    p.append(geo.cyl(0.08, 1.6, (0, 0, top + 0.6), "plain.gold", segs=8, name="pole"))
    for k in range(5):
        p.append(geo.torus(0.2 - k * 0.02, 0.05, (0, 0, top + 0.2 + k * 0.22), "plain.gold", segs=8, rsegs=3,
                           name="ring"))
    p.append(geo.sphere(0.18, (0, 0, top + 1.5), "plain.gold", scale=(1, 1, 1.3), segs=10, rings=6, name="jewel"))
    # stone lanterns + little cherry puffs by the steps
    for sx in (-1, 1):
        x = sx * 2.4
        p.append(geo.cyl(0.14, 0.7, (x, 2.6, 0.85), "plain.stone", segs=8, name="lpost"))
        p.append(geo.box((0.5, 0.5, 0.36), (x, 2.6, 1.36), "plain.stone", bevel=0.06, name="lhead"))
        p.append(geo.box((0.3, 0.52, 0.2), (x, 2.6, 1.36), "lamp", name="llight"))
        p.append(K.square_lathe([(0.48, 0.0), (0.48, 0.06), (0.0, 0.3)], (x, 2.6, 1.54), "plain.stone", name="lroof"))
        tr = props.trunk(0.9, 0.09, 0.06, flare=1.6, segs=7, mat="plain.wooddark")
        geo.move(tr, (sx * 2.45, -2.45, 0.5))
        p.append(tr)
        p += geo.leaf_clump((sx * 2.45, -2.45, 1.75), 0.62, "tint", n=24, seed=50 + sx, flat=0.85, leaf=0.36)
    return [util.static(p, "landmark_pagoda")]


# --------------------------------------------------------------------------
# Barcelona: cute mini Sagrada Família
# --------------------------------------------------------------------------
def spindle(x, y, h, r, mat="plain.sand", seed=0):
    """Bulging bell-tower spindle with mosaic bands and a colourful finial."""
    prof = [(0.0, 0.0), (r, 0.0), (r * 1.04, h * 0.25), (r * 1.0, h * 0.5), (r * 0.82, h * 0.7), (r * 0.5, h * 0.88),
            (r * 0.18, h * 0.98), (0.0, h)]
    p = [geo.lathe(prof, (x, y, 0), mat, segs=12, name="spindle")]
    for k, f in enumerate((0.42, 0.62)):
        rr = r * (1.02 if f < 0.5 else 0.9)
        p.append(geo.torus(rr, 0.09, (x, y, h * f), MOSAIC[(seed + k) % len(MOSAIC)], segs=10, rsegs=3,
                           name="mband"))
    # finial: a cluster of mosaic balls + a cross-ish top
    c = Vector((x, y, h + 0.12))
    p.append(geo.sphere(0.24, c, MOSAIC[(seed + 2) % len(MOSAIC)], segs=8, rings=5, name="fball"))
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        p.append(geo.sphere(0.12, c + Vector((math.cos(a) * 0.22, math.sin(a) * 0.22, 0.05)),
                            MOSAIC[(seed + k + 3) % len(MOSAIC)], segs=6, rings=4, name="fball"))
    p.append(geo.blob((0.14, 0.14, 0.42), c + Vector((0, 0, 0.36)), "plain.white", p=3, segs=6, rings=4,
                      name="fcross"))
    # three window slits facing front
    for k in range(3):
        p.append(geo.box((0.13, 0.035, 0.5), (x, y + r * 0.99, h * (0.2 + k * 0.17)), "plain.wooddark",
                         name="slit"))
    return p


@model("landmark_sagrada", "landmarks", dims={"x": (5.0, 8.0), "z": (8.0, 10.5)}, budget=6000)
def build_landmark_sagrada():
    """Toy mini Sagrada Família ~9.5 m: sandy nave with a big portal and a rose
    window, four bulging spindle towers with mosaic bands + colourful finials,
    and a tall central tower with a star."""
    _colors()
    s = "plain.sand"
    p = [plaza_pad(7.0, 6.0, h=0.16)]
    # nave: rounded block with a pitched roof
    p.append(geo.box((5.2, 4.0, 3.2), (0, -0.6, 1.6 + 0.16), s, bevel=0.25, seg=2, bevel_edges="vis", name="nave"))
    roof = geo.prism([(-2.6, 0.0), (0.0, 1.2), (2.6, 0.0)], 4.0, (0, -0.6, 3.36), "plain.jade", plane="xz",
                     bevel=0.08, name="naveroof")
    p.append(roof)
    # portal facade
    yf = 1.4
    p.append(geo.box((3.4, 0.3, 3.6), (0, yf + 0.15, 1.8 + 0.16), s, bevel=0.15, seg=2, bevel_edges="vis",
                     name="facade"))
    p.append(K.arch_frame(0, 1.3, 1.2, yf + 0.3, "plain.white", t=0.18, d=0.2, z0=0.16, n=8))
    p.append(K.arch_glass(0, 1.3, 1.2, yf + 0.29, z0=0.16, mat="plain.wooddark", n=8))
    # rose window with mosaic petals
    rz = 2.75
    p.append(geo.torus(0.5, 0.1, (0, yf + 0.33, rz), "plain.white", rot=(90, 0, 0), segs=16, rsegs=4,
                       rscale=(1.0, 1.4), name="rose"))
    p.append(geo.lathe([(0.45, 0.0), (0.45, 0.04), (0.0, 0.04)], (0, yf + 0.28, rz), "window", rot=(-90, 0, 0),
                       segs=14, name="roseglass"))
    for k in range(6):
        a = k * math.tau / 6
        p.append(geo.sphere(0.1, (math.cos(a) * 0.27, yf + 0.34, rz + math.sin(a) * 0.27), MOSAIC[k], segs=8,
                            rings=4, name="petal"))
    p.append(geo.sphere(0.12, (0, yf + 0.35, rz), "plain.yellow", segs=8, rings=4, name="petal"))
    # gable on the facade
    p.append(geo.prism([(-1.7, 0.0), (0.0, 1.1), (1.7, 0.0)], 0.3, (0, yf + 0.15, 3.76), s, plane="xz", bevel=0.08,
                       name="fgable"))
    # four spindles across the front + central tower
    for i, (x, h) in enumerate(((-2.55, 6.6), (-1.3, 7.8), (1.3, 7.8), (2.55, 6.6))):
        tw = spindle(x, yf + 0.05, h, 0.5 if abs(x) < 2 else 0.46, seed=i)
        geo.move(tw, (0, 0, 0.16))
        p += tw
    ct = spindle(0, -1.2, 8.7, 0.65, seed=4)
    geo.move(ct, (0, 0, 0.16))
    p += ct
    # star on the central tower (two crossed flat stars)
    star = [(math.cos(math.pi / 2 + k * math.pi / 5) * (0.38 if k % 2 == 0 else 0.16),
             math.sin(math.pi / 2 + k * math.pi / 5) * (0.38 if k % 2 == 0 else 0.16)) for k in range(10)]
    for rz_ in (0, 90):
        st = geo.prism(star, 0.08, (0, 0, 0), "plain.yellow", plane="xz", bevel=0.02, name="star")
        st.data.transform(geo.to_matrix((0, -1.2, 9.5 + 0.16), (0, 0, rz_)))
        p.append(st)
    # mosaic benches/planters on the pad corners: chunky colour mounds
    for sx in (-1, 1):
        p += greenery.mound((sx * 3.05, 2.45, 0.3), (0.7, 0.7, 0.45), n=12, seed=60 + sx, leaf=0.26)
        p += greenery.bloom((sx * 3.0, 2.5, 0.6), "plain.coral", r=0.1)
    return [K.B.clamp_z(util.static(p, "landmark_sagrada"), 99.0)]


# --------------------------------------------------------------------------
# Amsterdam: Dutch windmill (multi-part: Body + Sails, pivot at the hub)
# --------------------------------------------------------------------------
HUB = Vector((0.0, 1.38, 5.95))


@model("landmark_windmill", "landmarks", parts=["Body", "Sails"], dims={"x": (5.0, 7.0), "z": (7.5, 9.0)},
       budget=5000)
def build_landmark_windmill():
    """Toy Dutch windmill ~8.3 m: brick base, a wooden stage with flower boxes,
    green octagonal body with white windows, thatch cap; `Sails` (four lattice
    sails, white frames + canvas) spin around the hub axis (Blender +Y)."""
    _colors()
    mats.get("plain.thatch", "#C79A5B")
    b = []
    b.append(geo.lathe([(0.0, 0.0), (2.05, 0.0), (2.05, 0.16), (1.95, 0.2), (0.0, 0.2)], (0, 0, 0), "plain.stone",
                       segs=16, name="pad"))
    b.append(nlathe([(1.85, 0.2), (1.8, 1.9), (1.72, 2.0), (0.0, 2.0)], 8, "plain.brick", rot=(0, 0, 22.5),
                    name="base"))
    b.append(nlathe([(1.72, 2.0), (1.0, 5.55), (1.07, 5.65), (0.0, 5.65)], 8, "plain.green", rot=(0, 0, 22.5),
                    name="body"))
    # white band rings
    for z, r in ((2.05, 1.74), (5.55, 1.04)):
        b.append(geo.torus(r, 0.07, (0, 0, z), "plain.white", segs=16, rsegs=4, name="trim"))
    # stage (gallery) ring with posts, rail and flower boxes
    sz = 2.0
    b.append(geo.lathe([(1.7, sz - 0.12), (2.55, sz - 0.12), (2.55, sz), (1.7, sz)], (0, 0, 0), "plain.wood", segs=16,
                       name="deck"))
    b.append(geo.torus(2.48, 0.05, (0, 0, sz + 0.75), "plain.white", segs=20, rsegs=4, name="rail"))
    for k in range(10):
        a = k * math.tau / 10 + 0.31
        b.append(geo.cyl(0.035, 0.75, (math.cos(a) * 2.48, math.sin(a) * 2.48, sz + 0.37), "plain.white", segs=5,
                         name="rpost"))
        if k % 2 == 0:  # diagonal braces from the brick base up to the deck edge
            b.append(geo.tube((math.cos(a) * 1.8, math.sin(a) * 1.8, sz - 0.9),
                              (math.cos(a) * 2.4, math.sin(a) * 2.4, sz - 0.1), 0.045, "plain.wooddark", segs=5))
    for k, a in enumerate((math.radians(130), math.radians(50))):
        c = Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, sz))
        q = K.planter_strip(0, 0, 0, 0.8, d=0.26, box="plain.red", seed=k)
        geo.rotate_about(q, (0, 0, 0), (0, 0, math.degrees(a) + 90))
        geo.move(q, c)
        b += q
    # door + windows (front) with red/white shutters
    door = K.kdoor(0.0, 0.85, 1.75, 0.0, mat="plain.red", trim="plain.white", arch=True, step=False)
    geo.rotate_about(door, (0, 0, 0), (-1.5, 0, 0))
    geo.move(door, (0, 1.69, 0.2))
    b += door
    for (z, ap) in ((3.1, 1.36), (4.5, 1.08)):
        w = K.kwin(0.0, -0.28, 0.42, 0.56, 0.0, trim="plain.white", t=0.09, out=0.1, sill=False, bar=True,
                   shutters="plain.red", shutter_rail=False)
        geo.rotate_about(w, (0, 0, 0), (-11, 0, 0))
        geo.move(w, (0, ap + 0.01, z))
        b += w
    # thatch cap: soft boat-shaped blob + ridge, windshaft housing
    b.append(geo.blob((2.2, 2.5, 1.2), (0, 0.05, 5.85), "plain.thatch", p=2.6, segs=14, rings=8, name="cap"))
    b.append(geo.box((0.3, 2.1, 0.18), (0, 0.05, 6.42), "plain.wooddark", bevel=0.08, name="capridge"))
    b.append(geo.cyl(0.22, 0.5, (0, 1.15, 5.95), "plain.wooddark", rot=(90, 0, 0), segs=10, name="shafthouse"))
    # tail pole down the back to the stage
    b.append(geo.tube((0, -1.0, 5.6), (0, -2.4, 2.4), 0.07, "plain.wooddark", segs=6))
    # tulip patch by the door
    for sx in (-1, 1):
        b += greenery.mound((sx * 1.2, 2.25, 0.25), (0.7, 0.45, 0.35), n=10, seed=70 + sx, leaf=0.22)
        for k in range(2):
            b += greenery.bloom((sx * 1.2 + (k - 0.5) * 0.25, 2.3, 0.48), ("plain.red", "plain.yellow")[k], r=0.08)
    body = util.part(b, "Body", (0, 0, 0))

    # --- sails (built around the hub, in the XZ plane, facing +Y)
    s = []
    s.append(geo.cyl(0.14, 0.5, HUB + Vector((0, 0.2, 0)), "plain.wooddark", rot=(90, 0, 0), segs=10, name="axle"))
    s.append(geo.sphere(0.24, HUB + Vector((0, 0.46, 0)), "plain.red", segs=10, rings=6, name="hubcap"))
    L = 2.75
    for k in range(4):
        arm = [geo.box((0.13, 0.12, L), (0, 0, L / 2 + 0.1), "plain.wooddark", bevel=0.03, name="whip")]
        x0, x1 = 0.08, 0.68
        for x in (x0, x1):
            arm.append(geo.box((0.06, 0.035, L - 0.55), (x, 0.0, (L + 0.65) / 2), "plain.white", name="rail"))
        for j in range(7):
            z = 0.62 + j * (L - 0.7) / 6
            arm.append(geo.box(((x1 - x0) + 0.04, 0.035, 0.05), ((x0 + x1) / 2, 0.0, z), "plain.white", name="bar"))
        arm.append(geo.box((x1 - x0 - 0.04, 0.03, L - 0.85), ((x0 + x1) / 2, -0.04, (L + 0.6) / 2), "plain.canvas",
                           name="cloth"))
        arm.append(geo.box((0.6, 0.04, 0.2), ((x0 + x1) / 2, 0.02, L - 0.05), "plain.red", name="tip"))
        geo.rotate_about(arm, (0, 0, 0), (0, 45 + 90 * k, 0))
        geo.move(arm, HUB + Vector((0, 0.32, 0)))
        s += arm
    sails = util.part(s, "Sails", tuple(HUB))
    return [body, sails]

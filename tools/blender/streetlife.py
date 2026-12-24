"""Living-world props: market stall, flower cart, herring stand, street organ, balloon,
bike rack, planter box (see DESIGN.md asset contract).

Static models: one joined object each, origin bottom-centre, front = +Y.
Everything is sized to read from the high game camera: chunky tops, bold colour blocks.
"""
import math
import random

import bmesh
from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

TAU = math.tau

# the only extra plain colours used by this module (shared between models)
EXTRA = {
    "plain.orange": "#FF9B33",   # oranges / tulips
    "plain.lime": "#A8D84E",     # green apples / pears
}


def extra(*names):
    for n in names:
        mats.get(n, EXTRA[n])


# --------------------------------------------------------------------------
# local helpers (kept here so other modules can change freely)
# --------------------------------------------------------------------------
def sweep(points, r, mat, segs=4, r1=None, cap=True, name="sweep"):
    """Tube along a 3D polyline (parallel-transport frames). r1 tapers to the end."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    bm = bmesh.new()
    t0 = (pts[1] - pts[0]).normalized()
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    u = t0.cross(ref).normalized()
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t.normalize()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        rr = r if r1 is None else r + (r1 - r) * i / (n - 1)
        rings.append([bm.verts.new(p + (u * math.cos(TAU * j / segs) + v * math.sin(TAU * j / segs)) * rr)
                      for j in range(segs)])
    for i in range(n - 1):
        A, B = rings[i], rings[i + 1]
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((A[j], A[k], B[k], B[j]))
    if cap:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return geo.finish(bm, mat, name, shade="smooth")


def spiral_pts(c, R, a0, turns, n, rot=(0, 0, 0), shrink=0.3, sign=1):
    """Points of a flat spiral in the local XZ plane (front-facing), transformed by rot then moved to c."""
    M = geo.to_matrix(c, rot)
    out = []
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0) + sign * TAU * turns * t
        rho = R * (1.0 - (1.0 - shrink) * t)
        out.append(M @ Vector((rho * math.cos(a), 0.0, rho * math.sin(a))))
    return out


def scroll(c, R, a0, turns=1.1, r=0.03, sign=1, rot=(0, 0, 0), mat="plain.gold", n=7, ball=True):
    """Gilded curl: tapered spiral tube + a little ball at the eye."""
    pts = spiral_pts(c, R, a0, turns, n, rot, sign=sign)
    p = [sweep(pts, r, mat, segs=4, r1=r * 0.6, name="scroll")]
    if ball:
        p.append(geo.sphere(r * 1.25, pts[-1], mat, segs=5, rings=3, name="scrollball"))
    return p


def wedge_wheel(c, r, h, cut_deg, rind, inner, segs=10, rot=(0, 0, 0), name="cheese"):
    """Cylinder with a wedge cut out (cut faces in `inner`). Wedge opening faces +Y."""
    bm = bmesh.new()
    a0 = math.radians(90 + cut_deg / 2)
    a1 = math.radians(90 - cut_deg / 2) + TAU
    arc = [a0 + (a1 - a0) * i / segs for i in range(segs + 1)]
    cb, ct = bm.verts.new((0, 0, 0)), bm.verts.new((0, 0, h))
    B = [bm.verts.new((r * math.cos(a), r * math.sin(a), 0)) for a in arc]
    T = [bm.verts.new((r * math.cos(a), r * math.sin(a), h)) for a in arc]
    bm.faces.new([cb] + B[::-1]).material_index = 0
    bm.faces.new([ct] + T).material_index = 0
    for i in range(segs):
        bm.faces.new((B[i], B[i + 1], T[i + 1], T[i])).material_index = 0
    bm.faces.new((cb, B[0], T[0], ct)).material_index = 1
    bm.faces.new((cb, ct, T[-1], B[-1])).material_index = 1
    return geo.finish(bm, [rind, inner], name, loc=c, rot=rot)


def gouda(c, r=0.17, h=0.11, mat="plain.yellow", segs=7, rot=(0, 0, 0)):
    """Fat cheese wheel with rounded (bulging) rim."""
    prof = [(0.0, 0.0), (r * 0.88, 0.0), (r, h * 0.5), (r * 0.88, h), (0.0, h)]
    return geo.lathe(prof, c, mat, rot=rot, segs=segs, name="gouda")


def tulip(c, mat, r=0.05, segs=5):
    """Chunky closed tulip cup (pentagonal from above), centred at the cup base."""
    return geo.lathe([(0.0, -0.4 * r), (0.95 * r, 0.25 * r), (0.8 * r, 1.25 * r), (0.0, 0.85 * r)], c, mat,
                     segs=segs, shade="smooth", name="tulip")


def bunch(c, mat, n=6, R=0.075, r=0.05, seed=0, leafmound=True, mound_r=0.12, blades=2):
    """Dome of tulip heads on a leafy mound, as seen in a bucket. c = mound centre."""
    rnd = random.Random(seed)
    c = Vector(c)
    p = []
    if leafmound:
        p.append(geo.sphere(mound_r, c, "leaf", segs=5, rings=2, scale=(1, 1, 0.7), rot=(0, 0, seed * 17),
                            name="mound"))
        for i in range(blades):
            a = rnd.uniform(0, TAU) + i * TAU / max(1, blades)
            d = Vector((math.cos(a), math.sin(a), 0))
            p.append(geo.tube(c + d * 0.03, c + d * (mound_r + 0.05) + Vector((0, 0, 0.12)), 0.022, "leaf", segs=3,
                              r1=0.004, name="blade"))
    p.append(tulip(c + Vector((0, 0, mound_r * 0.7)), mat, r * 1.05))
    for i in range(n - 1):
        a = TAU * i / (n - 1) + rnd.uniform(-0.25, 0.25)
        d = Vector((math.cos(a) * R, math.sin(a) * R, mound_r * 0.45 + rnd.uniform(-0.02, 0.02)))
        p.append(tulip(c + d, mat, r))
    return p


def bucket(c, mat="plain.metal", r=0.13, h=0.26, segs=7):
    """Zinc flower bucket (bottom-centre c)."""
    return geo.lathe([(r * 0.78, 0.0), (r, h * 0.92), (r * 1.08, h)], c, mat, segs=segs, name="bucket")


def bucket_of_tulips(c, mat, seed=0, r=0.13, h=0.26, n=6, bmat="plain.metal", blades=2):
    c = Vector(c)
    return [bucket(c, bmat, r, h)] + bunch(c + Vector((0, 0, h + 0.02)), mat, n=n, R=r * 0.62, seed=seed,
                                            mound_r=r * 0.95, blades=blades)


def fruit_crate(c, mat, size=(0.55, 0.4, 0.16), fr=0.08, rot=(0, 0, 0), seed=0, nx=None, ny=None,
                fruit_segs=(5, 3), wood="plain.wood", slat="plain.wooddark"):
    """Wooden crate heaped with fruit; c = bottom-centre (before rot about c)."""
    rnd = random.Random(seed)
    c = Vector(c)
    sx, sy, sz = size
    q = [geo.box((sx, sy, sz), c + Vector((0, 0, sz / 2)), wood, name="crate")]
    q.append(geo.box((sx + 0.02, sy + 0.02, 0.045), c + Vector((0, 0, sz * 0.62)), slat, name="slat"))
    # filler so no wood shows between the fruit
    q.append(geo.box((sx - 0.05, sy - 0.05, 0.02), c + Vector((0, 0, sz + 0.005)), mat, name="fill"))
    nx = nx or max(2, int(round((sx - 0.04) / (2 * fr))))
    ny = ny or max(2, int(round((sy - 0.04) / (2 * fr))))
    stepx, stepy = (sx - 0.06) / nx, (sy - 0.06) / ny
    for i in range(nx):
        for j in range(ny):
            x = -sx / 2 + 0.03 + stepx * (i + 0.5) + rnd.uniform(-0.01, 0.01)
            y = -sy / 2 + 0.03 + stepy * (j + 0.5) + rnd.uniform(-0.01, 0.01)
            z = sz + fr * 0.35 + rnd.uniform(0, 0.02)
            q.append(geo.sphere(fr, c + Vector((x, y, z)), mat, segs=fruit_segs[0], rings=fruit_segs[1],
                                rot=(0, 0, rnd.uniform(0, 60)), name="fruit"))
    geo.rotate_about(q, c, rot)
    return q


def price_tag(c, rot=(0, 0, 0), stick=0.14):
    """Little white price card on a stick."""
    c = Vector(c)
    q = [geo.tube(c, c + Vector((0, 0, stick)), 0.008, "plain.wooddark", segs=3, name="tagstick"),
         geo.box((0.13, 0.025, 0.09), c + Vector((0, 0, stick + 0.035)), "plain.white", name="tag"),
         geo.box((0.07, 0.03, 0.022), c + Vector((0, 0, stick + 0.035)), "plain.red", name="tagprice")]
    geo.rotate_about(q, c, rot)
    return q


def striped_awning(x0, x1, n, y_back, y_front, z_back, z_front, cycle, thick=0.05, val_h=0.16, val_back=False):
    """Sloping stripe awning (stripes run back->front) with a scalloped valance at the front."""
    p = []
    sw = (x1 - x0) / n
    depth = y_front - y_back
    ang = math.degrees(math.atan2(z_back - z_front, depth))
    L = math.hypot(depth, z_back - z_front)
    for i in range(n):
        x = x0 + sw * (i + 0.5)
        m = cycle[i % len(cycle)]
        p.append(geo.box((sw + 0.002, L, thick), (x, (y_back + y_front) / 2, (z_back + z_front) / 2), m,
                         rot=(-ang, 0, 0), name="slat"))
        ys = [y_front] + ([y_back] if val_back else [])
        for yv in ys:
            zv = z_front if yv == y_front else z_back
            h = sw / 2 + 0.001
            shape = [(h, 0.01), (-h, 0.01)] + geo.arc_pts(0, -val_h + sw * 0.3, sw / 2, 180, 360, 3, ry=sw * 0.3)
            p.append(geo.prism(shape, 0.035, (x, yv, zv), m, name="valance"))
    return p


# --------------------------------------------------------------------------
# 1. market stall
# --------------------------------------------------------------------------
@model("market_stall", "streetlife", dims={"x": (2.6, 3.4), "y": (1.7, 2.4), "z": (2.3, 2.9)}, budget=3500)
def build_market_stall():
    mats.set_color("tint", "#3D9BE9")
    extra("plain.orange", "plain.lime")
    p = []
    W = 2.8
    ty0, ty1, tz = -0.35, 0.72, 0.86          # table depth range + top height
    tyc = (ty0 + ty1) / 2
    # table: chunky top, plank front, legs
    p.append(geo.box((W, ty1 - ty0, 0.07), (0, tyc, tz + 0.035), "plain.wood", bevel=0.025, name="top"))
    p.append(geo.box((W - 0.1, 0.05, 0.62), (0, ty1 - 0.06, tz - 0.31), "plain.wood", name="front"))
    for i in range(3):
        x = -W / 2 + 0.1 + i * (W - 0.2) / 2
        p.append(geo.box((0.1, 0.05, 0.62), (x, ty1 - 0.03, tz - 0.31), "plain.wooddark", name="batten"))
    for x in (-W / 2 + 0.08, W / 2 - 0.08):
        p.append(geo.box((0.08, 0.08, tz), (x, ty0 + 0.08, tz / 2), "plain.wooddark", name="leg"))
    # stepped riser at the back
    p.append(geo.box((W - 0.1, 0.48, 0.2), (0, ty0 + 0.27, tz + 0.17), "plain.wooddark", name="riser"))
    # painted sign on the front planks
    p.append(geo.box((0.9, 0.04, 0.3), (0.0, ty1 + 0.01, tz - 0.25), "plain.white", name="sign"))
    p.append(geo.box((0.7, 0.05, 0.08), (0.0, ty1 + 0.015, tz - 0.25), "tint", name="signstripe"))

    tilt = -20
    # front row (on the table top): oranges, apples, pears, cheese board
    zf, yf = tz + 0.07, 0.43
    p += fruit_crate((-1.02, yf, zf), "plain.orange", rot=(tilt, 0, 0), seed=1)
    p += fruit_crate((-0.42, yf, zf), "plain.red", rot=(tilt, 0, 3), seed=2)
    p += fruit_crate((0.18, yf, zf), "plain.lime", rot=(tilt, 0, -2), seed=3)
    p.append(geo.box((0.62, 0.42, 0.04), (0.85, yf, zf + 0.02), "plain.wooddark", bevel=0.015, name="board"))
    p.append(wedge_wheel((0.78, yf + 0.0, zf + 0.04), 0.18, 0.13, 60, "plain.yellow", "plain.cream",
                         rot=(0, 0, -25)))
    for dx, dy, a in ((1.02, 0.1, 30), (1.0, -0.1, -40)):
        q = geo.prism([(0, 0), (0.17, -0.055), (0.17, 0.055)], 0.11, (dx, yf + dy, zf + 0.04), "plain.yellow",
                      cap_mat="plain.cream", plane="xy", name="wedge")
        geo.rotate_about(q, (dx, yf + dy, zf), (0, 0, a))
        p.append(q)
    # back row (on the riser): lemons, a crate of tulip bunches, stacked Gouda wheels
    zb, yb = tz + 0.27, ty0 + 0.26
    p += fruit_crate((-1.02, yb, zb), "plain.yellow", rot=(tilt, 0, 0), seed=4)
    q = [geo.box((0.6, 0.42, 0.14), (-0.4, yb, zb + 0.07), "plain.wood", name="crate"),
         geo.box((0.62, 0.44, 0.04), (-0.4, yb, zb + 0.09), "plain.wooddark", name="slat")]
    for i, m in enumerate(("plain.red", "plain.yellow", "plain.pink")):
        x = -0.58 + i * 0.18
        q.append(geo.box((0.1, 0.3, 0.07), (x, yb - 0.08, zb + 0.15), "leaf", rot=(6, 0, 0), name="stems"))
        q.append(geo.box((0.13, 0.08, 0.1), (x, yb - 0.02, zb + 0.17), "plain.cream", name="wrap"))
        for k, (dx, dy) in enumerate(((-0.04, 0.09), (0.04, 0.11), (0.0, 0.17))):
            q.append(tulip((x + dx, yb + dy, zb + 0.18), m, 0.055))
            geo.rotate_about(q[-1], (x + dx, yb + dy, zb + 0.18), (-70, 0, 0))
    geo.rotate_about(q, (-0.4, yb, zb), (tilt * 0.5, 0, 2))
    p += q
    for k, (x, y, n) in enumerate(((0.3, yb, 3), (0.78, yb + 0.02, 2))):
        for j in range(n):
            p.append(gouda((x + (j % 2) * 0.015, y, zb + j * 0.11), r=0.19, rot=(0, 0, 13 * j + k * 7)))
    p.append(gouda((1.12, yb - 0.02, zb), r=0.13, h=0.09))
    # price tags
    for x in (-1.0, -0.4):
        p += price_tag((x, yf + 0.06, zf + 0.12), rot=(tilt, 0, 0), stick=0.1)

    # awning: 4 poles, striped canvas sloping down to the front, scalloped valance
    yb_a, yf_a, zb_a, zf_a = -1.0, 0.38, 2.62, 2.36
    for x in (-1.48, 1.48):
        p.append(geo.box((0.07, 0.07, zb_a), (x, yb_a + 0.08, zb_a / 2), "plain.white", name="pole"))
        p.append(geo.box((0.07, 0.07, zf_a), (x, yf_a - 0.08, zf_a / 2), "plain.white", name="pole"))
    p += striped_awning(-1.6, 1.6, 8, yb_a, yf_a, zb_a, zf_a, ("tint", "plain.white"), thick=0.06, val_h=0.2)
    p.append(geo.box((3.24, 0.08, 0.08), (0, yb_a - 0.01, zb_a + 0.03), "plain.white", bevel=0.02, name="ridge"))
    # a bucket of tulips on the ground at the front corner
    p += bucket_of_tulips((-1.2, 0.98, 0), "plain.red", seed=10, r=0.12, h=0.3, n=5, blades=0)
    return [util.static(p, "market_stall")]


# --------------------------------------------------------------------------
# 2. flower cart (three-wheeled bakfiets)
# --------------------------------------------------------------------------
def wheel(c, R, mat="plain.dark", hub="plain.metal", segs=10, axis="x", t=0.035):  # noqa: E302
    rot = (0, 90, 0) if axis == "x" else (90, 0, 0)
    p = [geo.torus(R - t, t, c, mat, rot=rot, segs=segs, rsegs=3, name="tyre")]
    if hub:
        p.append(geo.cyl(0.05, 0.09, c, hub, rot=rot, segs=6, name="hub"))
    return p


@model("flower_cart", "streetlife", dims={"x": (0.9, 1.6), "y": (1.8, 2.4), "z": (0.9, 1.4)}, budget=2000)
def build_flower_cart():
    mats.set_color("tint", "#9C6ADE")   # purple tulips (per-instance)
    extra("plain.orange")
    p = []
    g = "plain.green"
    # front box between two small wheels
    bx, by0, by1, bz0, bz1 = 0.78, 0.12, 1.0, 0.28, 0.72
    byc = (by0 + by1) / 2
    p.append(geo.box((bx, by1 - by0, bz1 - bz0), (0, byc, (bz0 + bz1) / 2), g, bevel=0.03, name="box"))
    p.append(geo.box((bx + 0.06, by1 - by0 + 0.06, 0.06), (0, byc, bz1), "plain.wood", bevel=0.02, name="rim"))
    p.append(geo.box((bx - 0.08, by1 - by0 - 0.08, 0.03), (0, byc, bz1 - 0.02), "plain.wooddark", name="inside"))
    # painted panel on the front + sides
    p.append(geo.box((bx - 0.16, 0.03, 0.26), (0, by1 + 0.01, (bz0 + bz1) / 2), "plain.cream", name="panel"))
    for s in (-1, 1):
        p.append(geo.box((0.03, by1 - by0 - 0.16, 0.26), (s * (bx / 2 + 0.01), byc, (bz0 + bz1) / 2), "plain.cream",
                         name="panel"))
        p.append(tulip((s * (bx / 2 + 0.03), byc, (bz0 + bz1) / 2 - 0.04), "plain.red", 0.07))
        geo.rotate_about(p[-1], (s * (bx / 2 + 0.03), byc, (bz0 + bz1) / 2), (0, 0, 90))
    p.append(tulip((0, by1 + 0.03, (bz0 + bz1) / 2 - 0.04), "plain.red", 0.07))
    fw_y, fw_r = 0.56, 0.21
    for s in (-1, 1):
        p += wheel((s * (bx / 2 + 0.08), fw_y, fw_r), fw_r, segs=8, hub=None)
        p.append(geo.torus(fw_r + 0.03, 0.03, (s * (bx / 2 + 0.08), fw_y, fw_r), g, rot=(0, 90, 0), segs=4, rsegs=3,
                           rscale=(0.4, 1.0), arc=(math.radians(105), math.radians(255)), name="fender"))
    p.append(geo.box((bx + 0.2, 0.05, 0.05), (0, fw_y, fw_r), "plain.dark", name="axle"))
    # buckets of tulips in the box (2 x 2)
    cols = [("tint", "plain.red"), ("plain.yellow", "plain.pink")]
    for i, x in enumerate((-0.19, 0.19)):
        for j, y in enumerate((byc - 0.2, byc + 0.2)):
            p += bucket_of_tulips((x, y, bz1 - 0.2), cols[j][i], seed=i * 2 + j, r=0.15, h=0.3, n=6, blades=1)
    # rear bike half: frame from the box back to the rear wheel
    rw = Vector((0, -0.86, 0.33))
    bb = Vector((0, -0.25, 0.3))
    seat = Vector((0, -0.46, 0.84))
    head = Vector((0, 0.04, 0.95))
    T = 0.032
    p += wheel(tuple(rw), 0.33)
    p.append(geo.torus(0.36, 0.035, tuple(rw), g, rot=(0, 90, 0), segs=4, rsegs=3, rscale=(0.4, 1.0),
                       arc=(math.radians(100), math.radians(270)), name="fender"))
    for a, b, t in ((Vector((0, by0, 0.32)), bb, T * 1.2), (bb, seat, T), (seat, rw, T * 0.8), (bb, rw, T * 0.8),
                    (Vector((0, by0, 0.62)), head + Vector((0, 0, -0.12)), T), (head + Vector((0, 0, -0.14)), head, T)):
        p.append(geo.tube(a, b, t, g, segs=4, name="frame"))
    for s in (-1, 1):
        p.append(geo.tube(head, (s * 0.3, head.y - 0.14, head.z + 0.05), 0.022, "plain.metal", segs=4))
        p.append(geo.box((0.06, 0.12, 0.06), (s * 0.3, head.y - 0.18, head.z + 0.05), "plain.dark", name="grip"))
    p.append(geo.tube(seat, seat + Vector((0, 0.02, 0.1)), 0.02, "plain.metal", segs=4))
    p.append(geo.box((0.22, 0.3, 0.08), seat + Vector((0, 0.02, 0.13)), "plain.wooddark", taper=(0.8, 1.0), bevel=0.02,
                     name="saddle"))
    p.append(geo.box((0.05, 0.6, 0.13), (0.07, (bb.y + rw.y) / 2, (bb.z + rw.z) / 2 + 0.02), g,
                     rot=(-math.degrees(math.atan2(rw.z - bb.z, rw.y - bb.y)) + 180, 0, 0), name="guard"))
    # rear rack
    p.append(geo.box((0.16, 0.4, 0.025), (0, rw.y + 0.02, rw.z + 0.4), "plain.metal", name="rack"))
    # lamp on the box front, kickstand
    p.append(geo.cyl(0.06, 0.08, (0.28, by1 + 0.04, bz1 - 0.08), "lamp", rot=(90, 0, 0), segs=6, name="lamp"))
    p.append(geo.tube(rw + Vector((0.06, 0.1, -0.05)), (0.18, rw.y + 0.3, 0.016), 0.016, "plain.dark", segs=4))
    # one bucket on the ground beside the cart
    p += bucket_of_tulips((0.62, 0.0, 0.0), "plain.orange", seed=12, r=0.13, h=0.3, n=5, blades=0)
    return [util.static(p, "flower_cart")]


# --------------------------------------------------------------------------
# 3. herring stand
# --------------------------------------------------------------------------
def fish_outline(L=1.0, H=0.42, n=6):
    """Side profile (x, z) of a chunky cartoon fish centred at 0, head at +x."""
    body = []
    for i in range(n + 1):  # top arc head -> tail
        a = math.pi * i / n
        body.append((L * 0.36 * math.cos(a) + 0.08, H / 2 * math.sin(a) * (1.0 - 0.25 * (i / n))))
    pts = body[:-1] + [(-L * 0.3, H * 0.05), (-L * 0.5, H * 0.42), (-L * 0.44, 0.0), (-L * 0.5, -H * 0.42),
                       (-L * 0.3, -H * 0.05)]
    for i in range(1, n):  # bottom arc tail -> head
        a = math.pi + math.pi * i / n
        pts.append((L * 0.36 * math.cos(a) + 0.08, H / 2 * math.sin(a) * (1.0 - 0.25 * ((n - i) / n))))
    return pts


@model("herring_stand", "streetlife", dims={"x": (2.2, 3.0), "y": (1.8, 3.0), "z": (2.6, 3.8)}, budget=2200)
def build_herring_stand():
    p = []
    W, D, H = 2.3, 1.7, 2.1
    yf = D / 2
    p.append(geo.box((W + 0.08, D + 0.08, 0.18), (0, 0, 0.09), "plain.navy", bevel=0.03, name="plinth"))
    p.append(geo.box((W, D, H - 0.18), (0, 0, 0.18 + (H - 0.18) / 2), "plain.white", bevel=0.07, name="body"))
    # serving hatch: dark opening, counter, glass vitrine with herring
    hx, hz0, hz1 = 1.6, 1.0, 1.85
    p.append(geo.box((hx, 0.04, hz1 - hz0), (0, yf + 0.005, (hz0 + hz1) / 2), "plain.dark", skip=("-y",),
                     name="hatch"))
    p.append(geo.box((hx + 0.16, 0.05, 0.08), (0, yf + 0.03, hz1 + 0.04), "plain.blue", name="lintel"))
    for s in (-1, 1):
        p.append(geo.box((0.08, 0.05, hz1 - hz0 + 0.12), (s * (hx / 2 + 0.04), yf + 0.03, (hz0 + hz1) / 2),
                         "plain.blue", name="jamb"))
    p.append(geo.box((hx + 0.3, 0.46, 0.07), (0, yf + 0.18, hz0), "plain.wood", bevel=0.025, name="counter"))
    p.append(geo.box((0.9, 0.3, 0.22), (-0.25, yf + 0.14, hz0 + 0.035 + 0.11), "glass", bevel=0.02, name="vitrine"))
    for i in range(2):
        p.append(geo.capsule(0.035, 0.22, (-0.42 + i * 0.3, yf + 0.14, hz0 + 0.08), "plain.metal", rot=(0, 90, 15),
                             segs=5, rings=3, name="haring"))
    # herring on a tray with onions + little flags (top-down readable)
    p.append(geo.box((0.32, 0.2, 0.03), (0.5, yf + 0.2, hz0 + 0.05), "plain.white", name="tray"))
    p.append(geo.capsule(0.04, 0.26, (0.5, yf + 0.2, hz0 + 0.085), "plain.metal", rot=(0, 90, 0), segs=5, rings=3,
                         name="haring"))
    for dx in (-0.06, 0.06):
        p.append(geo.box((0.035, 0.035, 0.03), (0.5 + dx, yf + 0.27, hz0 + 0.1), "plain.cream", name="onion"))
    p.append(geo.tube((0.56, yf + 0.2, hz0 + 0.1), (0.56, yf + 0.2, hz0 + 0.25), 0.006, "plain.white", segs=3))
    for k, m in enumerate(("plain.red", "plain.white", "plain.blue")):
        p.append(geo.box((0.09, 0.012, 0.025), (0.61, yf + 0.2, hz0 + 0.235 - k * 0.025), m, name="miniflag"))
    # striped barrel roof: stripes run front->back, cycling red / white / blue
    n = 7
    ox = 0.18
    sw = (W + 2 * ox) / n
    Ry = D / 2 + 0.28
    rz0, rise = H - 0.02, 0.55
    outer = geo.arc_pts(0, rz0, Ry, 180, 0, 5, ry=rise)
    inner = geo.arc_pts(0, rz0, Ry - 0.07, 0, 180, 5, ry=rise - 0.07)
    roof = [(y, z) for y, z in outer] + [(y, z) for y, z in inner]
    cyc = ("plain.red", "plain.white", "plain.blue")
    for i in range(n):
        x = -(W / 2 + ox) + sw * (i + 0.5)
        m = cyc[i % 3]
        p.append(geo.prism(roof, sw + 0.003, (x, 0, 0), m, plane="yz", name="roof"))
        for s in (-1, 1):
            semi = geo.arc_pts(0, 0, sw / 2, 180, 360, 3, ry=sw * 0.4)
            p.append(geo.prism(semi, 0.05, (x, s * (Ry - 0.03), rz0 + 0.005), m, name="scallop"))
    # end caps of the roof (white), slightly inset
    for s in (-1, 1):
        p.append(geo.prism(geo.arc_pts(0, rz0, Ry - 0.02, 0, 180, 5, ry=rise - 0.02), 0.04,
                           (s * (W / 2 + ox - 0.02), 0, 0), "plain.white", plane="yz", name="cap"))
    # silver fish on a post, jumping over the ridge
    top = rz0 + rise
    p.append(geo.tube((0.0, 0, top - 0.05), (0.0, 0, top + 0.28), 0.035, "plain.navy", segs=6, name="post"))
    fz = top + 0.56
    fp = [geo.prism(fish_outline(1.05, 0.46), 0.13, (0, 0, 0), "plain.metal", bevel=0.035, seg=1, name="fish")]
    fp.append(geo.prism([(-0.05, 0.0), (0.18, 0.0), (0.05, 0.16)], 0.06, (0, 0, 0.17), "plain.blue", name="fin"))
    for s in (-1, 1):
        fp.append(geo.sphere(0.055, (0.33, s * 0.07, 0.04), "plain.white", segs=6, rings=3, name="eye"))
        fp.append(geo.sphere(0.03, (0.35, s * 0.1, 0.04), "plain.dark", segs=5, rings=3, name="pupil"))
        fp.append(geo.box((0.03, 0.02, 0.22), (0.18, s * 0.066, 0.0), "plain.blue", rot=(0, 10, 0), name="gill"))
    for o in fp:
        o.data.transform(geo.to_matrix(scale=1.4))
    geo.rotate_about(fp, (0, 0, 0), (0, -12, 0))
    geo.move(fp, (0.0, 0, fz))
    p += fp
    # little Dutch flag on the back-left corner
    fx, fy = -(W / 2 - 0.12), -(D / 2 - 0.12)
    p.append(geo.tube((fx, fy, H - 0.1), (fx, fy, H + 1.15), 0.025, "plain.white", segs=6, name="flagpole"))
    p.append(geo.sphere(0.045, (fx, fy, H + 1.17), "plain.gold", segs=6, rings=4, name="knob"))
    for k, m in enumerate(("plain.red", "plain.white", "plain.blue")):
        z = H + 1.06 - k * 0.11
        p.append(geo.box((0.5, 0.025, 0.11), (fx + 0.26, fy + 0.02, z), m, rot=(0, 0, -8), name="flag"))
    # menu board on the side, standing table out front
    p.append(geo.box((0.05, 0.9, 0.7), (W / 2 + 0.03, 0.05, 1.35), "plain.navy", bevel=0.02, name="menu"))
    for k in range(3):
        p.append(geo.box((0.03, 0.62, 0.07), (W / 2 + 0.06, 0.05, 1.55 - k * 0.17), "plain.white", name="menuline"))
    tx, ty = 1.05, yf + 0.62
    p.append(geo.cyl(0.25, 0.05, (tx, ty, 1.05), "plain.white", segs=8, name="tabletop"))
    p.append(geo.cyl(0.04, 1.03, (tx, ty, 0.52), "plain.navy", segs=5, name="tableleg"))
    p.append(geo.cyl(0.2, 0.04, (tx, ty, 0.02), "plain.navy", segs=6, name="tablefoot"))
    p.append(geo.box((0.26, 0.14, 0.025), (tx - 0.03, ty + 0.02, 1.09), "plain.white", rot=(0, 0, 20), name="tray"))
    p.append(geo.capsule(0.035, 0.22, (tx - 0.03, ty + 0.02, 1.115), "plain.metal", rot=(0, 90, 20), segs=5,
                         rings=3, name="haring"))
    return [util.static(p, "herring_stand")]


# --------------------------------------------------------------------------
# 4. street organ (draaiorgel)
# --------------------------------------------------------------------------
def spoked_wheel(c, R, rim="plain.wooddark", spoke="plain.wood", hub="plain.gold", n_sp=3, axis="y", t=0.045,
                 segs=12, rsegs=3):
    rot = (90, 0, 0) if axis == "y" else (0, 90, 0)
    c = Vector(c)
    p = [geo.torus(R - t, t, c, rim, rot=rot, segs=segs, rsegs=rsegs, rscale=(1.0, 1.3), name="rim")]
    for i in range(n_sp):
        a = 180 * i / n_sp
        if axis == "y":
            p.append(geo.box((2 * (R - t), 0.035, 0.04), c, spoke, rot=(0, a, 0), name="spoke"))
        else:
            p.append(geo.box((0.035, 2 * (R - t), 0.04), c, spoke, rot=(a, 0, 0), name="spoke"))
    p.append(geo.cyl(0.07, 0.12, c, hub, rot=rot, segs=6, name="hub"))
    return p


def bulb(c, r=0.04):
    """Cheap glowing lamp bulb (lamp role)."""
    return geo.sphere(r, c, "lamp", segs=6, rings=2, name="bulb")


def figurine(c, coat, hat="plain.dark", face="plain.white", bell=True, side=1):
    """Tiny painted organ doll (≈0.36 m) with a raised arm ringing a bell."""
    c = Vector(c)
    q = [geo.lathe([(0.0, 0.0), (0.09, 0.0), (0.075, 0.12), (0.05, 0.2), (0.0, 0.22)], c, coat, segs=7,
                   shade="smooth", name="doll")]
    q.append(geo.sphere(0.065, c + Vector((0, 0, 0.27)), face, segs=6, rings=4, name="head"))
    q.append(geo.cyl(0.075, 0.02, c + Vector((0, 0, 0.32)), hat, segs=6, name="brim"))
    q.append(geo.cyl(0.045, 0.08, c + Vector((0, 0, 0.36)), hat, segs=6, name="hat"))
    sh = c + Vector((side * 0.06, 0, 0.18))
    hand = c + Vector((side * 0.14, 0.02, 0.3))
    q.append(geo.tube(sh, hand, 0.022, coat, segs=4, name="arm"))
    if bell:
        q.append(geo.cyl(0.05, 0.07, hand + Vector((0, 0, 0.02)), "plain.gold", r2=0.02, segs=6, name="bell"))
    return q


@model("street_organ", "streetlife", dims={"x": (2.0, 2.8), "y": (1.0, 1.7), "z": (2.3, 2.9)}, budget=4500)
def build_street_organ():
    mats.set_color("tint", "#E85A9B")
    p = []
    gold, cream = "plain.gold", "plain.cream"
    # ---- cart: chassis + 4 big spoked wheels
    cz = 0.5
    p.append(geo.box((2.05, 1.0, 0.1), (0, 0, cz + 0.05), "plain.wooddark", name="chassis"))
    p.append(geo.box((2.1, 1.04, 0.05), (0, 0, cz + 0.12), gold, name="chassistrim"))
    for x in (-0.68, 0.68):
        p.append(geo.box((0.06, 1.3, 0.06), (x, 0, 0.42), "plain.dark", name="axle"))
        for y in (-0.6, 0.6):
            # rear pair hides behind the front pair from the game camera: cheaper
            p += spoked_wheel((x, y, 0.42), 0.42, segs=10 if y > 0 else 8, n_sp=3 if y > 0 else 2)
    # ---- cabinet behind the facade
    cab_z0, cab_h = cz + 0.14, 1.2
    p.append(geo.box((1.92, 0.86, cab_h), (0, -0.04, cab_z0 + cab_h / 2), "tint", bevel=0.04, name="cab"))
    for s in (-1, 1):
        p.append(geo.box((0.03, 0.62, 0.7), (s * 0.965, -0.06, cab_z0 + 0.6), cream, name="sidepanel"))
        p.append(geo.box((0.035, 0.68, 0.06), (s * 0.97, -0.06, cab_z0 + 0.98), gold, name="sidetrim"))
        p.append(geo.box((0.035, 0.68, 0.06), (s * 0.97, -0.06, cab_z0 + 0.22), gold, name="sidetrim"))
    # arched carousel-striped lid (tint / cream facets) with gold edges + a stack of folded music books
    lid = geo.arc_pts(0, cab_z0 + cab_h - 0.02, 0.48, 180, 0, 6, ry=0.2)
    lid = [(y - 0.04, z) for y, z in lid]
    lo = geo.prism(lid, 1.96, (0, 0, 0), "tint", cap_mat=cream, plane="yz", name="lid")
    for i in range(len(lid) - 1):
        lo.data.polygons[2 + i].material_index = 1 if i % 2 else 0
    p.append(lo)
    for x in (-0.99, 0.99):
        p.append(geo.prism(lid, 0.05, (x, 0, 0), gold, plane="yz", name="lidedge"))
    for k in range(3):
        p.append(geo.box((0.42, 0.3, 0.04), (-0.45 + 0.01 * k, -0.18, cab_z0 + cab_h + 0.13 + 0.04 * k),
                         cream if k % 2 == 0 else "plain.wood", rot=(0, 0, 4 * k - 6), name="book"))
    # ---- big crank flywheel on the +x side
    fwc = Vector((1.06, 0.05, cab_z0 + 0.62))
    p.append(geo.cyl(0.04, 0.14, fwc + Vector((-0.06, 0, 0)), "plain.dark", rot=(0, 90, 0), segs=6, name="shaft"))
    p += spoked_wheel(fwc, 0.36, rim="plain.red", spoke=gold, hub=gold, n_sp=3, axis="x", t=0.04, segs=10)
    hpt = fwc + Vector((0.04, 0.0, 0.28))
    p.append(geo.tube(hpt, hpt + Vector((0.2, 0, 0)), 0.025, "plain.dark", segs=5, name="crankpin"))
    p.append(geo.capsule(0.045, 0.16, hpt + Vector((0.22, 0, 0)), "plain.wood", rot=(0, 90, 0), segs=5, rings=3,
                         name="crankgrip"))
    # coin cup hanging at the other side
    p.append(geo.lathe([(0.0, 0.0), (0.07, 0.0), (0.09, 0.12), (0.095, 0.13)], (-1.04, 0.32, cab_z0 + 0.6), gold,
                       segs=6, name="cup"))
    # ---- facade (front, +Y)
    fy = 0.47        # facade centre plane
    fd = 0.1
    ff = fy + fd / 2  # front face
    z0 = cz + 0.12
    half = [(-1.1, z0), (-1.1, 1.45)] + geo.arc_pts(-0.7, 1.45, 0.4, 180, 90, 3)[1:] + \
           [(-0.55, 1.85), (-0.55, 1.96)] + geo.arc_pts(0, 1.96, 0.55, 180, 90, 4)
    contour = geo.mirror_x_contour(half)
    p.append(geo.prism(contour, fd, (0, fy, 0), cream, name="facade"))
    p.append(geo.band(contour, 0.06, fd + 0.04, (0, fy, 0), gold, inward=0.015, name="facadetrim"))
    # central arch panel (tint) + pipes
    arch = [(-0.45, 1.0)] + geo.arc_pts(0, 1.96, 0.45, 180, 0, 6) + [(0.45, 1.0)]
    p.append(geo.prism(arch, 0.03, (0, ff + 0.01, 0), "tint", name="archpanel"))
    p.append(geo.band(arch, 0.04, 0.05, (0, ff + 0.015, 0), gold, name="archtrim"))
    np_ = 7
    for i in range(np_):
        x = -0.33 + 0.66 * i / (np_ - 1)
        top = 1.62 + 0.4 * math.cos(math.pi * x / 0.8)
        m = gold if i % 2 == 0 else "plain.white"
        p.append(geo.lathe([(0.016, 1.08), (0.042, 1.18), (0.042, top)], (x, ff + 0.06, 0), m, segs=5, name="pipe"))
        if m == gold:
            p.append(geo.box((0.04, 0.02, 0.035), (x, ff + 0.095, 1.28), "plain.dark", name="mouth"))
    # drum + bells under the pipes
    p.append(geo.cyl(0.2, 0.13, (0, ff + 0.08, 0.86), "plain.red", rot=(90, 0, 0), segs=10, name="drum"))
    p.append(geo.cyl(0.15, 0.02, (0, ff + 0.15, 0.86), "plain.white", rot=(90, 0, 0), segs=10, name="drumhead"))
    p.append(geo.cyl(0.225, 0.08, (0, ff + 0.06, 0.86), gold, rot=(90, 0, 0), segs=10, name="drumrim"))
    for s in (-1, 1):
        p.append(geo.cyl(0.08, 0.1, (s * 0.33, ff + 0.08, 0.9), gold, r2=0.03, segs=8, name="bell"))
    # side wing panels (tint, arched) with small white pipes
    for s in (-1, 1):
        cx = s * 0.82
        wing = [(cx - 0.2, 0.75)] + geo.arc_pts(cx, 1.36, 0.2, 180, 0, 3) + [(cx + 0.2, 0.75)]
        p.append(geo.prism(wing, 0.03, (0, ff + 0.01, 0), "tint", name="wingpanel"))
        p.append(geo.band(wing, 0.035, 0.05, (0, ff + 0.015, 0), gold, name="wingtrim"))
        for k in range(3):
            x = cx + s * (-0.1 + 0.1 * k)
            top = 1.44 - 0.08 * k
            p.append(geo.cyl(0.036, top - 1.0, (x, ff + 0.05, 1.0), "plain.white" if k % 2 == 0 else gold, segs=5,
                             anchor="bottom", name="wpipe"))
        # round gold medallion low on the wing
        p.append(geo.cyl(0.1, 0.04, (cx, ff + 0.04, 0.88), gold, rot=(90, 0, 0), segs=8, name="medal"))
        p.append(geo.cyl(0.065, 0.04, (cx, ff + 0.06, 0.88), "plain.blue", rot=(90, 0, 0), segs=8, name="medalin"))
        # figurine standing on the shoulder
        p.append(geo.cyl(0.1, 0.05, (s * 0.8, fy, 1.86), gold, segs=6, name="pedestal"))
        p += figurine((s * 0.8, fy, 1.885), "plain.blue" if s < 0 else "plain.red", side=-s)
        # shoulder scrolls
        p += scroll((s * 0.6, ff + 0.03, 1.98), 0.12, 0 if s > 0 else 180, turns=1.1, sign=1 if s > 0 else -1,
                    r=0.032)
    # lamp bulbs along the arch + shoulders
    for i in range(11):
        a = math.radians(180 * i / 10)
        p.append(bulb((0.58 * math.cos(a), ff + 0.03, 1.96 + 0.58 * math.sin(a)), 0.04))
    for s in (-1, 1):
        for i in range(2):
            a = math.radians(180 - 30 - 30 * i) if s < 0 else math.radians(30 + 30 * i)
            p.append(bulb((s * 0.7 + 0.44 * math.cos(a), ff + 0.03, 1.45 + 0.44 * math.sin(a)), 0.035))
    # crest on top: gold medallion with tint heart + flanking scrolls + bulb
    ctop = 1.96 + 0.55
    p.append(geo.cyl(0.17, 0.08, (0, fy, ctop + 0.08), gold, rot=(90, 0, 0), segs=10, name="crest"))
    p.append(geo.cyl(0.115, 0.1, (0, fy, ctop + 0.08), "tint", rot=(90, 0, 0), segs=10, name="crestin"))
    p.append(bulb((0, fy + 0.06, ctop + 0.08), 0.055))
    for s in (-1, 1):
        p += scroll((s * 0.24, ff, ctop - 0.06), 0.1, 180 if s > 0 else 0, turns=1.0, sign=-s, r=0.03)
    p.append(geo.sphere(0.05, (0, fy, ctop + 0.3), gold, segs=5, rings=3, name="finial"))
    return [util.static(p, "street_organ")]


# --------------------------------------------------------------------------
# 5. balloon
# --------------------------------------------------------------------------
@model("balloon", "streetlife", dims={"x": (0.4, 0.6), "y": (0.4, 0.6), "z": (1.1, 1.3)}, budget=400)
def build_balloon():
    mats.set_color("tint", "#FF5A7A")
    p = []
    zb = 0.72
    r = 0.245
    prof = [(0.0, 0.0), (0.075, 0.03), (0.165, 0.11), (0.228, 0.23), (r, 0.34), (0.215, 0.445), (0.12, 0.51),
            (0.0, 0.525)]
    p.append(geo.lathe(prof, (0, 0, zb), "tint", segs=14, shade="smooth", name="balloon"))
    p.append(geo.lathe([(0.0, -0.035), (0.03, -0.03), (0.012, 0.0), (0.02, 0.02), (0.0, 0.03)], (0, 0, zb - 0.005),
                       "tint", segs=6, shade="smooth", name="knot"))
    # cartoon highlight sticker on the upper-front-left
    p.append(geo.sphere(0.075, (0.085, 0.18, zb + 0.38), "plain.white", segs=5, rings=3, scale=(0.7, 0.35, 1.4),
                        rot=(28, 0, -28), name="shine"))
    # thin string with a gentle S curve
    pts = [(0.03 * math.sin(t * math.pi * 1.5), 0.02 * math.sin(t * math.pi), t * (zb - 0.035))
           for t in (i / 6 for i in range(7))]
    p.append(sweep(pts, 0.006, "plain.white", segs=4, name="string"))
    return [util.static(p, "balloon")]


# --------------------------------------------------------------------------
# 6. bike rack
# --------------------------------------------------------------------------
def lowpoly_bike(frame, extra_item=None, kid=False):
    """Very cheap Dutch omafiets, wheels at y=+-0.55, front +Y, centred on x=0."""
    R = 0.33
    wf, wr = Vector((0, 0.55, R)), Vector((0, -0.55, R))
    bb = Vector((0, 0.0, 0.3))
    seat = Vector((0, -0.18, 0.84))
    hl, hh = Vector((0, 0.42, 0.62)), Vector((0, 0.38, 0.86))
    T = 0.038
    f = []
    for c in (wf, wr):
        f.append(geo.torus(R - 0.04, 0.04, c, "plain.dark", rot=(0, 90, 0), segs=9, rsegs=3, name="tyre"))
        f.append(geo.torus(R + 0.025, 0.03, c, frame, rot=(0, 90, 0), segs=4, rsegs=3, rscale=(0.4, 1.3),
                           arc=(math.radians(110), math.radians(250)) if c is wf else
                           (math.radians(100), math.radians(265)), name="fender"))
    for a, b, t in ((hl, bb, T), (bb, seat, T), (seat, wr, T * 0.8), (bb, wr, T * 0.8), (hl, hh, T * 1.2),
                    (hl, wf, T * 0.9)):
        f.append(geo.tube(a, b, t, frame, segs=4, name="frame"))
    top = hh + Vector((0, 0, 0.14))
    f.append(geo.tube(hh, top, T, "plain.metal", segs=4))
    for s in (-1, 1):
        f.append(geo.tube(top, (s * 0.24, top.y - 0.14, top.z + 0.02), 0.02, "plain.metal", segs=3))
        f.append(geo.box((0.05, 0.1, 0.05), (s * 0.25, top.y - 0.17, top.z + 0.02), "plain.dark", name="grip"))
    f.append(geo.tube(seat, seat + Vector((0, 0, 0.1)), 0.02, "plain.metal", segs=3))
    f.append(geo.box((0.17, 0.25, 0.07), seat + Vector((0, 0.02, 0.13)), "plain.wooddark", taper=(0.7, 1.0),
                     name="saddle"))
    f.append(geo.box((0.05, 0.56, 0.12), (0.07, (bb.y + wr.y) / 2, (bb.z + wr.z) / 2 + 0.02), frame,
                     rot=(-math.degrees(math.atan2(wr.z - bb.z, wr.y - bb.y)) + 180, 0, 0), name="guard"))
    f.append(geo.box((0.14, 0.4, 0.025), (0, wr.y + 0.03, wr.z + R + 0.08), "plain.metal", name="rack"))
    if extra_item == "basket":
        f.append(geo.box((0.36, 0.28, 0.2), (0, wf.y + 0.04, 0.82), "plain.wood", taper=(1.1, 1.1), name="basket"))
        f.append(geo.box((0.3, 0.22, 0.02), (0, wf.y + 0.04, 0.92), "plain.wooddark", name="basketin"))
    elif extra_item == "crate":
        f.append(geo.box((0.4, 0.34, 0.24), (0, wf.y + 0.02, 0.84), "plain.teal", bevel=0.02, name="crate"))
        f.append(geo.box((0.32, 0.26, 0.02), (0, wf.y + 0.02, 0.96), "plain.dark", name="cratein"))
    elif extra_item == "bags":
        for s in (-1, 1):
            f.append(geo.box((0.12, 0.34, 0.26), (s * 0.15, wr.y + 0.03, wr.z + R + 0.0), "plain.blue", bevel=0.03,
                             name="pannier"))
    if kid:
        c = wr + Vector((0, 0.03, R + 0.22))
        f.append(geo.box((0.3, 0.3, 0.1), c, "plain.yellow", bevel=0.03, name="kidseat"))
        f.append(geo.box((0.3, 0.07, 0.32), c + Vector((0, -0.13, 0.15)), "plain.yellow", bevel=0.03,
                         name="kidback"))
    return f


@model("bike_rack", "streetlife", dims={"x": (2.2, 2.9), "y": (1.6, 2.0), "z": (0.95, 1.3)}, budget=2600)
def build_bike_rack():
    p = []
    m = "plain.metal"
    xs = (-0.93, -0.31, 0.31, 0.93)
    # steel rack: two long rails on feet + a wheel hoop per slot (front wheels go in at y=+0.55)
    ry = 0.55
    for z in (0.18, 0.52):
        p.append(geo.tube((-1.25, ry, z), (1.25, ry, z), 0.025, m, segs=5, name="rail"))
    for x in (-1.25, 1.25):
        p.append(geo.tube((x, ry, 0.0), (x, ry, 0.56), 0.03, m, segs=5, name="foot"))
        p.append(geo.box((0.08, 0.4, 0.03), (x, ry, 0.015), m, name="footplate"))
    for x in xs:
        for s in (-1, 1):
            p.append(geo.tube((x + s * 0.06, ry - 0.1, 0.18), (x + s * 0.06, ry - 0.1, 0.52), 0.016, m, segs=3,
                              name="clamp"))
    setup = (("tint2", "basket", False, 0.0, 3), ("plain.dark", None, True, 0.08, -2),
             ("tint2", "bags", False, -0.04, 2), ("plain.red", "crate", False, 0.06, -3))
    for x, (fm, ex, kid, dy, lean) in zip(xs, setup):
        b = lowpoly_bike(fm, ex, kid)
        geo.rotate_about(b, (0, 0, 0), (0, lean, 0))
        geo.move(b, (x, dy, 0))
        p += b
    o = util.static(p, "bike_rack")
    lo, _ = util.bounds([o])
    o.data.transform(geo.to_matrix((0, 0, -lo.z)))
    return [o]


# --------------------------------------------------------------------------
# 7. window planter box
# --------------------------------------------------------------------------
@model("planter_box", "streetlife", dims={"x": (0.9, 1.1), "y": (0.22, 0.42), "z": (0.32, 0.5)}, budget=600)
def build_planter_box():
    p = []
    W, D, H = 1.0, 0.25, 0.19
    p.append(geo.box((W, D, H), (0, 0, H / 2), "plain.wood", bevel=0.025, name="box"))
    p.append(geo.box((W + 0.03, 0.03, 0.05), (0, D / 2 + 0.005, H - 0.04), "plain.wooddark", name="trim"))
    # greenery: overlapping puffs that hide the soil, two trailing over the front edge
    for i, x in enumerate((-0.4, -0.2, 0.0, 0.2, 0.4)):
        p.append(geo.ico(0.12, (x, -0.01 + 0.02 * (i % 2), H + 0.04), "leaf", subdiv=1, jitter=0.1, seed=i,
                         scale=(1.0, 0.95, 0.75), rot=(0, 0, i * 30), name="puff"))
    for i, x in enumerate((-0.28, 0.31)):
        p.append(geo.ico(0.08, (x, D / 2 + 0.02, H - 0.05), "leaf", subdiv=1, jitter=0.1, seed=7 + i,
                         scale=(1.1, 0.7, 1.2), name="trail"))
    # chunky geranium heads + white trailing flowers
    rnd = random.Random(3)
    cols = ("plain.red", "plain.pink", "plain.red", "plain.white", "plain.red", "plain.pink", "plain.red")
    for i, x in enumerate((-0.42, -0.28, -0.12, 0.03, 0.17, 0.3, 0.43)):
        y = rnd.uniform(-0.03, 0.06)
        z = H + 0.12 + rnd.uniform(-0.02, 0.03)
        p.append(geo.sphere(0.07, (x, y, z), cols[i], segs=5, rings=3, scale=(1, 1, 0.8), rot=(0, 0, i * 20),
                            name="flower"))
    for x, y in ((-0.35, -0.08), (-0.05, 0.08), (0.32, -0.06)):
        p.append(geo.sphere(0.045, (x, y, H + 0.13), "plain.white", segs=5, rings=3, scale=(1, 1, 0.7),
                            name="bloom"))
    return [util.static(p, "planter_box")]

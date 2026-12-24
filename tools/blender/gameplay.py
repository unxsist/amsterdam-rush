"""Gameplay / weather props: handheld umbrella, rain cloud, VIP crown, dizzy star
(see DESIGN.md asset contract, "Gameplay & weather props").

Static, one joined object each. Category `gameplay`: no ground plane in the AO bake
(they float, sit on heads or in hands), so every origin is free to be where the
game attaches them (umbrella: the hand grip; cloud / star: centre; crown: bottom).
"""
import math

import bmesh
from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model
from streetlife import sweep

TAU = math.tau


def _rounded_star(R, r, n=5, k=2, cut=0.18):
    """Star contour (x, z) with each corner clipped into `k`+1 points (soft tips)."""
    raw = []
    for i in range(2 * n):
        a = math.pi / 2 + i * math.pi / n
        rr = R if i % 2 == 0 else r
        raw.append(Vector((rr * math.cos(a), rr * math.sin(a))))
    out = []
    N = len(raw)
    for i in range(N):
        P, A, B = raw[i], raw[i - 1], raw[(i + 1) % N]
        p0 = P + (A - P) * cut
        p2 = P + (B - P) * cut
        for j in range(k + 1):
            t = j / k
            q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * P + t * t * p2
            out.append((q.x, q.y))
    return out


def puffy_contour(contour, thick, mat, rings=(0.62,), lift=(0.78,), name="puffy"):
    """Low-poly 'inflated' flat shape in the XZ plane: equator = contour, inner
    rings scaled toward the centroid and pushed out along ±Y, poles at ±thick/2."""
    cx = sum(p[0] for p in contour) / len(contour)
    cz = sum(p[1] for p in contour) / len(contour)
    bm = bmesh.new()
    n = len(contour)
    h = thick / 2
    eq = [bm.verts.new((x, 0.0, z)) for x, z in contour]
    for s in (-1, 1):
        prev = eq
        for rr, ll in zip(rings, lift):
            ring = [bm.verts.new((cx + rr * (x - cx), s * h * ll, cz + rr * (z - cz))) for x, z in contour]
            for j in range(n):
                k = (j + 1) % n
                bm.faces.new((prev[j], prev[k], ring[k], ring[j]))
            prev = ring
        pole = bm.verts.new((cx, s * h, cz))
        for j in range(n):
            bm.faces.new((prev[j], prev[(j + 1) % n], pole))
    return geo.finish(bm, mat, name, shade="smooth")


# --------------------------------------------------------------------------
# umbrella_open
# --------------------------------------------------------------------------
def canopy(R=0.5, z_rim=0.6, dome=0.27, n=8, k=4, rings=6, inner_rings=3, thick=0.03,
           mats_=("tint", "plain.white"), sag=0.055, scallop=0.045):
    """Umbrella canopy shell: `n` gores (alternating mats_), each gently bowed in
    between the ribs with a scalloped rim; solid (top + underside + rim strip)."""
    S = n * k
    Rs = (R * R + dome * dome) / (2 * dome)            # sphere radius of the cap
    phi_max = math.asin(min(1.0, R / Rs))
    zc = z_rim - Rs * math.cos(phi_max)                # sphere centre

    def pt(t, j, under=False):
        u = (j % k) / k
        th = TAU * j / S
        ph = phi_max * t
        f = 1.0 - sag * math.sin(math.pi * u) * t       # fabric pulls in between the ribs
        r = Rs * math.sin(ph) * f
        z = zc + Rs * math.cos(ph) + scallop * math.sin(math.pi * u) * t ** 3
        if under:
            r *= 1.0 - thick * 0.6
            z -= thick
        return (r * math.cos(th), r * math.sin(th), z)

    bm = bmesh.new()
    top = [[bm.verts.new(pt((i + 1) / rings, j)) for j in range(S)] for i in range(rings)]
    bot = [[bm.verts.new(pt((i + 1) / inner_rings, j, True)) for j in range(S)] for i in range(inner_rings)]
    apex = bm.verts.new((0, 0, zc + Rs))
    apex_b = bm.verts.new((0, 0, zc + Rs - thick))

    def mi(j):
        return (j // k) % 2

    for j in range(S):
        jj = (j + 1) % S
        bm.faces.new((apex, top[0][j], top[0][jj])).material_index = mi(j)
        bm.faces.new((apex_b, bot[0][jj], bot[0][j])).material_index = mi(j)
        for ring_set, flip in ((top, False), (bot, True)):
            for i in range(len(ring_set) - 1):
                q = (ring_set[i][j], ring_set[i + 1][j], ring_set[i + 1][jj], ring_set[i][jj])
                bm.faces.new(q[::-1] if flip else q).material_index = mi(j)
        bm.faces.new((top[-1][j], bot[-1][j], bot[-1][jj], top[-1][jj])).material_index = mi(j)
    rib_tips = [Vector(pt(1.0, j * k)) for j in range(n)]
    return geo.finish(bm, list(mats_), "canopy", shade="smooth"), rib_tips, zc + Rs


@model("umbrella_open", "gameplay", dims={"x": (0.95, 1.1), "y": (0.95, 1.1), "z": (1.0, 1.25)}, budget=1100)
def build_umbrella_open():
    """Handheld open umbrella, origin at the hand grip: J handle below, shaft up
    to a striped 8-gore canopy (`tint` / white, ≈1.0 m) with ball rib tips."""
    mats.set_color("tint", "#F2554A")
    p = []
    cano, tips, z_apex = canopy(R=0.5, z_rim=0.6, dome=0.27)
    p.append(cano)
    p.append(geo.tube((0, 0, 0.1), (0, 0, z_apex - 0.01), 0.018, "plain.metal", segs=6, name="shaft"))
    p.append(geo.sphere(0.035, (0, 0, z_apex + 0.02), "plain.white", scale=(1, 1, 1.3), segs=8, rings=5,
                        name="finial"))
    for t in tips:
        p.append(geo.sphere(0.022, t + Vector((0, 0, -0.012)), "plain.white", segs=5, rings=3, name="ribtip"))
    # chunky wooden J handle: straight grip through the hand (z -0.1 .. 0.12), hook below
    hook = [(0.0, 0.0, 0.13), (0.0, 0.0, 0.0), (0.0, 0.0, -0.1)]
    for i in range(1, 8):
        a = math.pi * i / 7
        hook.append((0.065 - 0.065 * math.cos(a), 0.0, -0.1 - 0.075 * math.sin(a)))
    hook.append((0.13, 0.0, -0.06))
    p.append(sweep(hook, 0.026, "plain.wooddark", segs=7, r1=0.022, name="handle"))
    p.append(geo.sphere(0.022, hook[-1], "plain.wooddark", segs=7, rings=4, name="handlecap"))
    p.append(geo.cyl(0.03, 0.035, (0, 0, 0.14), "plain.metal", segs=8, name="ferrule"))
    return [util.static(p, "umbrella_open")]


# --------------------------------------------------------------------------
# rain_cloud
# --------------------------------------------------------------------------
# (x, y, z, radius, z-squash): a fat base row + a few top puffs
CLOUD_PUFFS = [(-1.45, 0.05, -0.15, 0.6, 0.85), (-0.7, -0.1, 0.0, 0.85, 0.9), (0.25, 0.08, 0.12, 0.98, 0.9),
               (1.2, -0.05, -0.05, 0.75, 0.88), (-0.25, 0.25, 0.42, 0.62, 0.9), (0.75, -0.2, 0.4, 0.55, 0.9),
               (0.3, 0.55, -0.05, 0.6, 0.85), (-0.85, 0.45, -0.12, 0.5, 0.85)]


@model("rain_cloud", "gameplay", dims={"x": (3.6, 4.4), "y": (1.7, 2.4), "z": (1.3, 1.7)}, budget=1800)
def build_rain_cloud():
    """Puffy cartoon cloud of overlapping soft lobes with a flattened belly,
    `plain.cloud`; origin at the bbox centre."""
    mats.get("plain.cloud")
    p = []
    for x, y, z, r, sq in CLOUD_PUFFS:
        p.append(geo.sphere(r, (x, y, z), "plain.cloud", scale=(1.0, 0.92, sq), segs=10, rings=7, name="puff"))
    zb = -0.55

    def belly(v):
        if v.z < zb:
            v.z = zb + (v.z - zb) * 0.22
        return v

    geo.deform(p, belly)
    o = util.static(p, "rain_cloud")
    lo, hi = util.bounds([o])
    o.data.transform(geo.to_matrix(-(lo + hi) / 2))
    return [o]


# --------------------------------------------------------------------------
# vip_crown
# --------------------------------------------------------------------------
def crown_shell(r=0.16, flare=0.025, hb=0.12, hp=0.13, n=5, per=6, thick=0.025, mat="plain.gold"):
    """Crown wall: a flared ring whose top edge rises into `n` rounded points."""
    S = n * per
    bm = bmesh.new()

    def top_h(j):
        u = (j % per) / per                      # 0 at a valley, 0.5 at a point
        s = 1.0 - abs(2 * u - 1)                 # triangle wave 0..1
        return hb + hp * (s ** 1.6)

    vs = [0.0, 1.0]                              # height fractions of the wall
    outer, inner = [], []
    for f in vs:
        ro, ri = [], []
        for j in range(S):
            a = TAU * (j + per / 2) / S + math.pi / 2   # points at 90° (+Y front) + k * 72°
            z = top_h(j) * f
            rr = r + flare * (z / (hb + hp))
            ro.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
            ri.append(bm.verts.new(((rr - thick) * math.cos(a), (rr - thick) * math.sin(a), z)))
        outer.append(ro)
        inner.append(ri)
    for j in range(S):
        jj = (j + 1) % S
        for i in range(len(vs) - 1):
            bm.faces.new((outer[i][j], outer[i][jj], outer[i + 1][jj], outer[i + 1][j]))
            bm.faces.new((inner[i][jj], inner[i][j], inner[i + 1][j], inner[i + 1][jj]))
        bm.faces.new((outer[-1][j], outer[-1][jj], inner[-1][jj], inner[-1][j]))
        bm.faces.new((outer[0][jj], outer[0][j], inner[0][j], inner[0][jj]))
    tips = []
    for m in range(n):
        j = m * per + per // 2
        v = outer[-1][j].co
        tips.append(Vector((v.x, v.y, v.z)) * Vector((1 - thick / 2 / r, 1 - thick / 2 / r, 1)))
    return geo.finish(bm, mat, "crown", shade="smooth"), tips


@model("vip_crown", "gameplay", dims={"x": (0.35, 0.46), "y": (0.35, 0.46), "z": (0.26, 0.36)}, budget=1000)
def build_vip_crown():
    """Chunky golden crown (`plain.gold`): five rounded points with ball tips,
    a fat rim, red/blue gems and a red velvet cap inside; origin bottom-centre."""
    mats.get("plain.gold")
    mats.get("plain.red")
    mats.get("plain.sky")
    p = []
    shell, tips = crown_shell()
    p.append(shell)
    p.append(geo.torus(0.168, 0.026, (0, 0, 0.028), "plain.gold", segs=16, rsegs=6, rscale=(1.0, 1.05), name="rim"))
    for t in tips:
        p.append(geo.sphere(0.034, t + Vector((0, 0, 0.022)), "plain.gold", segs=7, rings=4, name="ball"))
    for m in range(5):
        a = TAU * m / 5 + math.pi / 2                  # under each point
        c = Vector((0.176 * math.cos(a), 0.176 * math.sin(a), 0.085))
        g = geo.sphere(0.03, c, "plain.red" if m % 2 == 0 else "plain.sky", scale=(0.5, 1.0, 1.15), segs=5, rings=4,
                       rot=(0, 0, math.degrees(a)), name="gem")
        p.append(g)
    # velvet cap filling the crown (reads as a crown from the high camera)
    p.append(geo.sphere(0.145, (0, 0, 0.09), "plain.red", scale=(1, 1, 0.62), segs=10, rings=6, name="cap"))
    p.append(geo.sphere(0.03, (0, 0, 0.185), "plain.gold", segs=6, rings=4, name="capball"))
    o = util.static(p, "vip_crown")
    lo, _ = util.bounds([o])
    o.data.transform(geo.to_matrix((0, 0, -lo.z)))
    return [o]


# --------------------------------------------------------------------------
# dizzy_star
# --------------------------------------------------------------------------
@model("dizzy_star", "gameplay", dims={"x": (0.16, 0.2), "y": (0.05, 0.09), "z": (0.15, 0.2)}, budget=220)
def build_dizzy_star():
    """Tiny puffy 5-point star (`plain.gold`) standing in the XZ plane, facing ±Y;
    origin at its centre."""
    mats.get("plain.gold")
    o = puffy_contour(_rounded_star(0.108, 0.056, k=1, cut=0.2), 0.07, "plain.gold", name="dizzy_star")
    o = util.static([o], "dizzy_star")
    lo, hi = util.bounds([o])
    o.data.transform(geo.to_matrix(-(lo + hi) / 2))
    return [o]

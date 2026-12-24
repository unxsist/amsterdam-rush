"""Street props (static, one joined object each, origin bottom-centre)."""
import math

from mathutils import Vector

from lib import geo, mats, spec, util
from lib.registry import model

PROP_BUDGET = 800


# --------------------------------------------------------------------------
# vegetation: puffy cloud canopies built from clustered soft spheres
# --------------------------------------------------------------------------
def puffs(center, R, mat, n=6, seed=0, flat=0.8, segs=10, rings=6, top=True):
    """Cloud-like canopy: a big core sphere ringed by a few large soft lobes
    (bumpy toy silhouette from above, smooth up close). Returns parts."""
    import random
    rnd = random.Random(seed)
    c = Vector(center)
    p = [geo.sphere(R * 0.86, c, mat, scale=(1, 1, flat), segs=segs + 2, rings=rings + 2, name="core")]
    for i in range(n):
        a = math.tau * (i + rnd.uniform(-0.15, 0.15)) / n
        rr = R * rnd.uniform(0.48, 0.58)
        d = R * 0.62
        z = rnd.uniform(-0.3, 0.05) * R * flat
        p.append(geo.sphere(rr, c + Vector((math.cos(a) * d, math.sin(a) * d, z)), mat, scale=(1, 1, 0.92),
                            segs=segs, rings=rings, name="puff"))
    if top:
        for i in range(2):
            a = math.pi * i + 0.7
            p.append(geo.sphere(R * 0.5, c + Vector((math.cos(a) * R * 0.28, math.sin(a) * R * 0.28,
                                                     R * flat * 0.5)), mat, segs=segs, rings=rings, name="toppuff"))
    return p


def trunk(h, r0, r1, flare=1.9, segs=9, mat="plain.trunk", lean=(0.0, 0.0)):
    """Chunky tapered trunk with a soft root flare (lathe) + optional lean."""
    prof = [(0.0, 0.0), (r0 * flare, 0.0), (r0 * flare * 0.92, 0.05), (r0 * 1.25, 0.2), (r0 * 1.05, 0.42),
            (r0, h * 0.3), ((r0 + r1) / 2, h * 0.65), (r1, h), (0.0, h + r1 * 0.3)]
    o = geo.lathe(prof, (0, 0, 0), mat, segs=segs, shade="smooth", name="trunk")
    if lean != (0.0, 0.0):
        geo.deform(o, lambda v: Vector((v.x + lean[0] * (v.z / h) ** 2, v.y + lean[1] * (v.z / h) ** 2, v.z)))
    return o


def canopy(clumps, mat, leaves, leaf, seed, flat=0.85, zmin=-0.45):
    """clumps: [(center, R)]: leafy clumps + a branch from `stem` to each."""
    p = []
    ztop = max(c.z for c, _ in clumps)
    for i, (c, R) in enumerate(clumps):
        p += geo.leaf_clump(c, R, mat, n=leaves(R), seed=seed * 31 + i, flat=flat, leaf=leaf, zmin=zmin,
                            base_dark=min(0.12, (ztop - c.z) * 0.08) + (0.04 if i % 2 else 0.0))
    return p


@model("tree_elm", "props", dims={"z": (6.0, 8.5)}, budget=2500)
def build_tree_elm():
    """Vase-shaped elm: chunky flared trunk forking into branches that carry an
    umbrella of leafy clumps (many pillowy leaves, slightly varied tint)."""
    p = [trunk(3.2, 0.3, 0.2, flare=1.8)]
    tops = []
    for a, l, z in ((20, 1.35, 4.9), (140, 1.25, 5.0), (260, 1.3, 4.85)):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        tip = d * l + Vector((0, 0, z))
        p.append(geo.tube((0, 0, 2.6), tip, 0.17, "plain.trunk", r1=0.08, segs=7, shade="smooth"))
        tops.append(tip)
    clumps = [(Vector((0, 0, 6.05)), 1.2)]
    for k, t in enumerate(tops):
        clumps.append((t + Vector((0, 0, 0.5)), 1.1))
        a = math.radians(80 + 120 * k)
        clumps.append((Vector((math.cos(a) * 1.55, math.sin(a) * 1.55, 5.6)), 0.95))
    p += canopy(clumps, "leaf", lambda R: int(30 * R), 0.82, seed=3, flat=0.6)
    return [util.static(p, "tree_elm")]


@model("tree_round", "props", dims={"z": (3.5, 5.0)}, budget=2500)
def build_tree_round():
    """Round street tree: flared trunk, a little side branch, and a dome of leafy
    clumps (canopy is the per-instance `tint`)."""
    mats.set_color("tint", "#8FD16E")  # variant tree: canopy is per-instance tint
    p = [trunk(2.4, 0.17, 0.11, flare=1.9, segs=8)]
    p.append(geo.tube((0, 0, 1.7), (0.5, 0.25, 2.55), 0.07, "plain.trunk", r1=0.04, segs=6, shade="smooth"))
    p.append(geo.tube((0, 0, 1.9), (-0.45, -0.2, 2.75), 0.07, "plain.trunk", r1=0.04, segs=6, shade="smooth"))
    clumps = [(Vector((0, 0, 3.55)), 0.95)]
    for k in range(4):
        a = math.radians(45 + 90 * k)
        clumps.append((Vector((math.cos(a) * 0.82, math.sin(a) * 0.82, 3.05 + 0.12 * (k % 2))), 0.78))
    p += canopy(clumps, "tint", lambda R: int(46 * R), 0.62, seed=7, flat=0.88)
    return [util.static(p, "tree_round")]


@model("bush", "props", dims={"z": (0.7, 1.3)}, budget=1500)
def build_bush():
    """Leafy shrub: a few overlapping clumps of chunky leaves + pink/white blossoms."""
    p = []
    for i, (c, r) in enumerate((((0, 0, 0.55), 0.52), ((0.55, 0.15, 0.42), 0.4), ((-0.52, -0.08, 0.44), 0.42),
                                ((0.1, -0.42, 0.38), 0.36), ((-0.2, 0.4, 0.4), 0.36))):
        p += geo.leaf_clump(c, r, "leaf", n=int(52 * r), seed=11 + i, flat=0.88, leaf=0.36, zmin=-0.25)
    for i, (x, y, z) in enumerate(((0.3, 0.45, 0.78), (-0.35, 0.35, 0.82), (0.6, -0.2, 0.7), (-0.1, -0.3, 0.97),
                                   (0.1, 0.15, 1.08))):
        p.append(geo.blob((0.17, 0.17, 0.12), (x, y, z), "plain.pink" if i % 2 else "plain.white", p=2.6,
                          rot=(0, 0, 30 * i), segs=6, rings=4))
    o = util.static(p, "bush")
    lo, _ = util.bounds([o])
    o.data.transform(geo.to_matrix((0, 0, -lo.z)))
    return [o]


# --------------------------------------------------------------------------
# street furniture
# --------------------------------------------------------------------------
@model("lamp_post", "props", dims={"z": (3.4, 4.6)}, budget=1200)
def build_lamp_post():
    """Amsterdam canal lamp: fluted green cast-iron post, scroll bracket and a
    hanging lantern with a crown."""
    g = "plain.green"
    p = [geo.lathe([(0.22, 0.0), (0.22, 0.12), (0.17, 0.2), (0.17, 0.32), (0.12, 0.4), (0.11, 0.7), (0.14, 0.76),
                    (0.08, 0.84), (0.065, 3.2), (0.1, 3.26), (0.1, 3.34), (0.0, 3.4)], (0, 0, 0), g, segs=10,
                   name="pole")]
    for z in (1.4, 2.4):
        p.append(geo.torus(0.075, 0.025, (0, 0, z), g, segs=10, rsegs=4, name="ring"))
    p.append(geo.sphere(0.08, (0, 0, 3.45), "plain.gold", segs=8, rings=5, name="finial"))
    # curved arm with a curly scroll underneath
    p.append(geo.torus(0.36, 0.045, (0.36, 0, 3.2), g, rot=(90, 0, 0), segs=8, rsegs=5,
                       arc=(math.radians(0), math.radians(180)), name="arm"))
    p.append(geo.torus(0.13, 0.03, (0.2, 0, 3.02), g, rot=(90, 0, 0), segs=8, rsegs=4,
                       arc=(math.radians(-90), math.radians(200)), name="scroll"))
    lx = 0.72
    p.append(geo.tube((lx, 0, 3.2), (lx, 0, 3.05), 0.035, g, segs=6))
    # lantern: crown cap, glowing glass, little base + drip finial
    p.append(geo.lathe([(0.0, 0.0), (0.24, 0.0), (0.26, 0.04), (0.1, 0.18), (0.05, 0.22), (0.0, 0.26)],
                       (lx, 0, 2.86), g, segs=8, name="crown"))
    p.append(geo.cyl(0.19, 0.42, (lx, 0, 2.65), "lamp", r2=0.23, segs=8, name="glass"))
    for k in range(4):
        a = math.tau * k / 4 + math.pi / 8
        p.append(geo.tube((lx + math.cos(a) * 0.2, math.sin(a) * 0.2, 2.44),
                          (lx + math.cos(a) * 0.235, math.sin(a) * 0.235, 2.86), 0.018, g, segs=4))
    p.append(geo.cyl(0.16, 0.08, (lx, 0, 2.4), g, r2=0.2, segs=8, name="base"))
    p.append(geo.sphere(0.06, (lx, 0, 2.32), "plain.gold", segs=6, rings=4, name="drip"))
    return [util.static(p, "lamp_post")]


@model("bollard", "props", dims={"z": (0.75, 1.0)}, budget=PROP_BUDGET)
def build_bollard():
    """Amsterdammertje: red-brown cast-iron post with three white X's."""
    b = "plain.bollard"
    p = [geo.lathe([(0.115, 0.0), (0.115, 0.05), (0.1, 0.08), (0.088, 0.64), (0.07, 0.68), (0.07, 0.72),
                    (0.092, 0.74), (0.092, 0.8), (0.06, 0.86), (0.0, 0.875)], (0, 0, 0), b, segs=10,
                   name="post")]
    for z in (0.22, 0.38, 0.54):
        for sy in (-1, 1):
            r = 0.094 - (z - 0.08) * 0.02
            for a in (40, -40):
                p.append(geo.box((0.025, 0.03, 0.13), (0, sy * r, z), "plain.white", rot=(0, a, 0), name="x"))
    return [util.static(p, "bollard")]


def bike_parts(frame_mat, rider=False):
    """Dutch omafiets in world space (front +Y). Returns (frame, wheel_f, wheel_r) part lists."""
    R = spec.BIKE_WHEEL_R
    wf, wr = Vector(spec.BIKE_WHEEL_FRONT), Vector(spec.BIKE_WHEEL_REAR)
    bb = Vector(spec.BIKE_CRANK)
    head_lo, head_hi = Vector((0, 0.40, 0.62)), Vector((0, 0.36, 0.86))
    seat = Vector((0, -0.17, 0.86))
    f = []
    T = 0.03
    f.append(geo.tube(head_lo, bb, T, frame_mat, segs=4))                   # down tube (step-through)
    f.append(geo.tube(bb, seat, T, frame_mat, segs=4))                      # seat tube
    f.append(geo.tube(seat, wr, T * 0.8, frame_mat, segs=4))                # seat stay
    f.append(geo.tube(bb, wr, T * 0.8, frame_mat, segs=4))                  # chain stay
    f.append(geo.tube(head_lo, head_hi, T * 1.3, frame_mat, segs=4))       # head tube
    f.append(geo.tube(head_lo, wf, T * 0.9, frame_mat, segs=4))             # fork
    # stem + swept-back handlebar
    g = Vector(spec.BIKE_GRIP)
    top = head_hi + Vector((0, 0.0, 0.16))
    f.append(geo.tube(head_hi, top, T, "plain.metal", segs=4))
    for s in (-1, 1):
        f.append(geo.tube(top, Vector((s * g.x, g.y + 0.05, g.z)), 0.022, "plain.metal", segs=4))
        f.append(geo.box((0.06, 0.13, 0.06), (s * g.x, g.y, g.z), "plain.rubber" if not rider else "plain.dark",
                         name="grip"))
    # saddle + seat post
    sp = Vector(spec.BIKE_SADDLE)
    f.append(geo.tube(seat, sp, 0.02, "plain.metal", segs=4))
    f.append(geo.box((0.2, 0.3, 0.08), sp + Vector((0, 0.02, 0.03)), "plain.seat", taper=(0.8, 1.0), name="saddle"))
    # chain guard
    f.append(geo.box((0.05, 0.62, 0.14), (0.07, (bb.y + wr.y) / 2, (bb.z + wr.z) / 2 + 0.02), frame_mat,
                     rot=(math.degrees(math.atan2(wr.z - bb.z, wr.y - bb.y)) - 180, 0, 0), name="guard"))
    # fenders + rear rack + front lamp
    for c in (wf, wr):
        # torus in the YZ plane after rot (0,90,0): angle a maps to (y=sin a, z=cos a) -> 0 is the top
        fe = geo.torus(R + 0.035, 0.04, (0, 0, 0), frame_mat, segs=6, rsegs=3, rscale=(0.45, 1.0),
                       arc=(math.radians(-70), math.radians(110)) if c is wr else
                       (math.radians(-110), math.radians(60)), name="fender")
        fe.data.transform(geo.to_matrix(c, (0, 90, 0)) @ geo.to_matrix((0, 0, 0), (0, 0, 90)))
        f.append(fe)
    f.append(geo.box((0.18, 0.42, 0.03), (0, wr.y + 0.02, wr.z + R + 0.1), "plain.dark", name="rack"))
    f.append(geo.cyl(0.05, 0.08, head_lo + Vector((0, 0.07, 0.05)), "lamp", rot=(90, 0, 0), segs=6, name="lamp"))
    # crank + pedals
    f.append(geo.cyl(0.09, 0.03, bb + Vector((0.06, 0, 0)), "plain.metal", rot=(0, 90, 0), segs=6, name="ring"))
    wheels = []
    for c in (wf, wr):
        w = [geo.torus(R - 0.035, 0.042, c, "plain.rubber", rot=(0, 90, 0), segs=12, rsegs=4, name="tyre"),
             geo.torus(R - 0.08, 0.012, c, "plain.metal", rot=(0, 90, 0), segs=10, rsegs=3, name="rim"),
             geo.cyl(0.05, 0.1, c, "plain.metal", rot=(0, 90, 0), segs=6, name="hub")]
        for k in range(3):
            w.append(geo.box((0.012, 2 * (R - 0.08), 0.012), c, "plain.metal", rot=(k * 60, 0, 0), name="spoke"))
        wheels.append(w)
    return f, wheels[0], wheels[1]


@model("bike_parked", "props", dims={"y": (1.5, 1.9), "z": (1.0, 1.3)}, budget=1500)
def build_bike_parked():
    mats.set_color("tint2", "#2C4F8C")  # frame colour is per instance (game passes tint2)
    f, w1, w2 = bike_parts("tint2")
    # kickstand + crate on the rack with flowers + front basket
    f.append(geo.tube((0.06, -0.1, 0.3), (0.2, -0.25, 0.0), 0.015, "plain.dark", segs=4))
    wr = Vector(spec.BIKE_WHEEL_REAR)
    cz = wr.z + spec.BIKE_WHEEL_R + 0.22
    f.append(geo.box((0.32, 0.38, 0.2), (0, wr.y, cz), "plain.wood", bevel=0.02, name="crate"))
    for i, (dx, dy) in enumerate(((-0.07, -0.08), (0.06, 0.05), (0.0, 0.1), (0.08, -0.1))):
        f.append(geo.sphere(0.07, (dx, wr.y + dy, cz + 0.12), ("plain.red", "plain.white", "plain.pink",
                                                               "plain.yellow")[i], segs=6, rings=4, name="flower"))
    f.append(geo.sphere(0.12, (0, wr.y, cz + 0.06), "leaf", scale=(1.2, 1.4, 0.6), segs=6, rings=4, name="greens"))
    o = util.static(f + w1 + w2, "bike_parked")
    o.data.transform(geo.to_matrix((0, 0, 0), (0, -6, 0)))  # leaning on its stand
    lo, _ = util.bounds([o])
    o.data.transform(geo.to_matrix((0, 0, -lo.z)))
    return [o]


@model("bench", "props", dims={"x": (1.5, 1.9)}, budget=700)
def build_bench():
    p = []
    for s in (-1, 1):
        x = s * 0.72
        p.append(geo.box((0.09, 0.52, 0.42), (x, 0.0, 0.21), "plain.green", bevel=0.03, name="leg"))
        p.append(geo.box((0.09, 0.1, 0.52), (x, -0.25, 0.66), "plain.green", rot=(-12, 0, 0), bevel=0.02,
                         name="back"))
        p.append(geo.torus(0.12, 0.035, (x, 0.08, 0.62), "plain.green", rot=(90, 0, 90), segs=8, rsegs=4,
                           arc=(0, math.pi), name="arm"))
    for i in range(3):
        p.append(geo.box((1.72, 0.15, 0.06), (0, 0.17 - i * 0.165, 0.45), "plain.wood", bevel=0.025, name="slat"))
    for i in range(2):
        p.append(geo.box((1.72, 0.06, 0.14), (0, -0.27 - i * 0.035, 0.62 + i * 0.18), "plain.wood", rot=(-12, 0, 0),
                         bevel=0.025, name="backslat"))
    return [util.static(p, "bench")]


def tulip(top, mat, r=0.075, lean=(0, 0)):
    """Chunky tulip head: a cup + three petal tips, readable from above."""
    t = Vector(top)
    p = [geo.lathe([(0.0, -r * 0.6), (r * 0.8, -r * 0.35), (r, r * 0.4), (r * 0.9, r * 1.1), (0.0, r * 0.7)],
                   t, mat, segs=6, shade="smooth", name="tulip")]
    for k in range(3):
        a = math.tau * k / 3
        p.append(geo.sphere(r * 0.42, t + Vector((math.cos(a) * r * 0.62, math.sin(a) * r * 0.62, r * 1.15)), mat,
                            scale=(0.8, 0.8, 1.2), segs=5, rings=3, name="petal"))
    if lean != (0, 0):
        geo.rotate_about(p, t, (lean[0], lean[1], 0))
    return p


@model("planter_tulips", "props", dims={"x": (1.2, 1.8)}, budget=1800)
def build_planter_tulips():
    mats.set_color("tint", "#F05A6E")
    p = [geo.box((1.5, 0.6, 0.45), (0, 0, 0.225), "plain.wood", bevel=0.05, seg=2, name="box")]
    for sy in (-1, 1):
        p.append(geo.box((1.62, 0.1, 0.08), (0, sy * 0.31, 0.47), "plain.wooddark", bevel=0.025, name="rim"))
    for sx in (-1, 1):
        p.append(geo.box((0.1, 0.52, 0.08), (sx * 0.76, 0, 0.47), "plain.wooddark", bevel=0.025, name="rim"))
    for x in (-0.5, 0.0, 0.5):
        p.append(geo.box((0.04, 0.61, 0.36), (x, 0, 0.22), "plain.wooddark", name="plank"))
    p.append(geo.box((1.44, 0.54, 0.04), (0, 0, 0.47), "plain.soil", name="soil"))
    import random
    rnd = random.Random(4)
    for i in range(10):
        x = -0.6 + (i % 5) * 0.3 + rnd.uniform(-0.05, 0.05)
        y = -0.12 if i < 5 else 0.12
        x += 0.15 if i >= 5 else 0.0
        h = rnd.uniform(0.3, 0.42)
        lean = (rnd.uniform(-8, 8), rnd.uniform(-8, 8))
        p.append(geo.tube((x, y, 0.48), (x, y, 0.48 + h), 0.018, "leaf", segs=4))
        p += tulip((x, y, 0.48 + h), "tint", r=0.08, lean=lean)
        if i % 3 == 0:
            p.append(geo.sphere(0.14, (x + 0.05, y, 0.6), "leaf", scale=(0.3, 0.6, 1.0), rot=(0, 15, 0), segs=6,
                                rings=4, name="tleaf"))
    return [util.static(p, "planter_tulips")]


@model("cafe_set", "props", dims={"z": (2.0, 2.8)}, budget=2200)
def build_cafe_set():
    """Bistro table + 2 chairs under a striped parasol (tint/white panels, scalloped edge)."""
    mats.set_color("tint", "#F2C14E")
    p = [geo.lathe([(0.0, 0.0), (0.24, 0.0), (0.24, 0.03), (0.04, 0.06), (0.03, 0.7), (0.36, 0.7), (0.36, 0.76),
                    (0.0, 0.77)], (0, 0, 0), "plain.dark", segs=10, name="table")]
    p.append(geo.cyl(0.36, 0.03, (0, 0, 0.775), "plain.white", segs=12, bevel=0.01, name="top"))
    for s in (-1, 1):
        cx = s * 0.64
        p.append(geo.cyl(0.22, 0.06, (cx, 0, 0.45), "plain.wood", segs=10, bevel=0.02, name="seat"))
        for a in (45, 135, 225, 315):
            d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * 0.15
            p.append(geo.tube((cx + d.x, d.y, 0.43), (cx + d.x * 1.3, d.y * 1.3, 0.0), 0.016, "plain.dark", segs=4))
        back = geo.torus(0.2, 0.035, (cx, 0, 0.62), "plain.wood", rot=(90, 0, 90), segs=8, rsegs=4,
                         arc=(0, math.pi), name="back")
        geo.rotate_about(back, (cx, 0, 0.45), (0, -s * 10, 0))
        geo.move(back, (s * 0.19, 0, 0))
        p.append(back)
    # parasol: 8 alternating panels with a scalloped valance
    p.append(geo.tube((0, 0, 0.76), (0, 0, 2.35), 0.028, "plain.white", segs=6))
    n = 8
    Rr, zr, ztop = 1.2, 1.92, 2.38
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        m = "tint" if i % 2 == 0 else "plain.white"
        pa = Vector((Rr * math.cos(a0), Rr * math.sin(a0), zr))
        pb = Vector((Rr * math.cos(a1), Rr * math.sin(a1), zr))
        bm_pts = [(0.0, 0.0, ztop), tuple(pa), tuple((pa + pb) / 2 * 1.04 + Vector((0, 0, 0.06))), tuple(pb)]
        p.append(_panel(bm_pts, m))
        mid = (pa + pb) / 2
        sc = geo.sphere(Rr * math.sin(math.pi / n) * 0.82, mid - Vector((0, 0, 0.06)), m, scale=(1, 0.18, 0.4),
                        segs=8, rings=4, name="scallop")
        geo.rotate_about(sc, mid, (0, 0, math.degrees((a0 + a1) / 2) + 90))
        p.append(sc)
    p.append(geo.sphere(0.07, (0, 0, ztop + 0.03), "plain.white", segs=6, rings=4, name="tip"))
    # coffee cups + a little vase
    for (x, y) in ((0.12, 0.08), (-0.14, -0.05)):
        p.append(geo.cyl(0.045, 0.08, (x, y, 0.83), "plain.white", segs=8, name="cup"))
        p.append(geo.cyl(0.07, 0.012, (x, y, 0.795), "plain.white", segs=8, name="saucer"))
    p.append(geo.cyl(0.04, 0.12, (0.0, -0.18, 0.85), "glass", segs=6, name="vase"))
    p.append(geo.sphere(0.05, (0.0, -0.18, 0.95), "plain.red", segs=6, rings=4, name="flower"))
    return [util.static(p, "cafe_set")]


def _panel(pts, mat):
    """Single double-thick triangle-fan panel (parasol gore)."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in pts]
    bm.faces.new((vs[0], vs[1], vs[2]))
    bm.faces.new((vs[0], vs[2], vs[3]))
    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    down = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, -0.04), verts=down)
    return geo.finish(bm, mat, "gore", shade="flat")


@model("crates", "props", dims={"z": (0.6, 1.3)}, budget=1800)
def build_crates():
    """Stacked greengrocer crates: oranges, apples and a bunch of tulips (tops read from above)."""
    p = []

    def crate(c, rz, fruit, n=5):
        c = Vector(c)
        q = [geo.box((0.6, 0.42, 0.3), c + Vector((0, 0, 0.15)), "plain.wood", bevel=0.03, name="crate")]
        for z in (0.06, 0.24):
            q.append(geo.box((0.62, 0.44, 0.06), c + Vector((0, 0, z)), "plain.wooddark", name="slat"))
        if fruit:
            pts = ((-0.17, -0.08), (0.0, 0.07), (0.17, -0.06), (0.05, -0.1), (-0.12, 0.09), (0.18, 0.1))[:n]
            for i, (dx, dy) in enumerate(pts):
                q.append(geo.sphere(0.095, c + Vector((dx, dy, 0.32)), fruit, segs=7, rings=5, name="fruit"))
                if i % 2 == 0:
                    q.append(geo.sphere(0.025, c + Vector((dx, dy, 0.415)), "leaf", scale=(1.5, 0.8, 0.6), segs=4,
                                        rings=2, name="stalk"))
        geo.rotate_about(q, c, (0, 0, rz))
        return q

    p += crate((0, 0, 0), 0, None)
    p += crate((0.0, 0.0, 0.3), 8, "plain.yellow", 6)
    p += crate((0.68, 0.05, 0), -6, "plain.red", 6)
    # paper-wrapped tulip bunch leaning on the side
    bunch = [geo.cyl(0.09, 0.4, (0, 0, 0.2), "plain.canvas", r2=0.16, segs=8, name="paper")]
    for k in range(5):
        a = k * math.tau / 5
        bunch += tulip((math.cos(a) * 0.07, math.sin(a) * 0.07, 0.46 + (k % 2) * 0.04), "plain.pink" if k % 2 else
                       "plain.red", r=0.06)
    geo.rotate_about(bunch, (0, 0, 0), (12, -14, 0))
    geo.move(bunch, (-0.42, 0.18, 0.04))
    p += bunch
    return [util.static(p, "crates")]


@model("trash_bin", "props", dims={"z": (0.8, 1.2)}, budget=700)
def build_trash_bin():
    g = "plain.green"
    p = [geo.lathe([(0.0, 0.0), (0.25, 0.0), (0.27, 0.05), (0.28, 0.75), (0.3, 0.78), (0.3, 0.84), (0.22, 0.95),
                    (0.0, 0.98)], (0, 0, 0), g, segs=14, name="bin")]
    p.append(geo.box((0.28, 0.12, 0.08), (0, 0.27, 0.86), "plain.dark", rot=(-35, 0, 0), bevel=0.02, name="slot"))
    p.append(geo.torus(0.285, 0.03, (0, 0, 0.45), "plain.white", segs=14, rsegs=4, name="band"))
    p.append(geo.box((0.09, 0.09, 1.0), (0, -0.31, 0.5), "plain.dark", bevel=0.02, name="post"))
    p.append(geo.sphere(0.06, (0, -0.31, 1.02), "plain.dark", segs=6, rings=4, name="postcap"))
    # little city crosses (XXX) on the band
    for k in (-1, 0, 1):
        for a in (40, -40):
            p.append(geo.box((0.02, 0.02, 0.09), (k * 0.07, 0.3, 0.6), "plain.white", rot=(0, a, 0), name="x"))
    return [util.static(p, "trash_bin")]


@model("tram_stop", "props", dims={"x": (3.0, 5.2), "z": (2.4, 3.3)}, budget=1500)
def build_tram_stop():
    p = []
    L = 3.6
    # rounded roof (white top, blue band) + posts + back glass
    p.append(geo.blob((L + 0.4, 1.6, 0.2), (0, 0, 2.52), "plain.white", p=4, segs=16, rings=6, name="roof"))
    p.append(geo.box((L + 0.36, 1.56, 0.08), (0, 0, 2.42), "plain.blue", bevel=0.03, name="roofband"))
    for x in (-L / 2, L / 2):
        p.append(geo.box((0.1, 0.1, 2.42), (x, -0.55, 1.21), "plain.dark", bevel=0.02, name="post"))
    p.append(geo.box((L, 0.04, 1.85), (0, -0.55, 1.2), "glass", name="backglass"))
    p.append(geo.box((0.04, 1.0, 1.7), (-L / 2, -0.05, 1.15), "glass", name="sideglass"))
    p.append(geo.box((L, 0.06, 0.06), (0, -0.55, 0.28), "plain.dark", name="rail"))
    # bench
    p.append(geo.box((1.8, 0.38, 0.07), (0.5, -0.3, 0.46), "plain.wood", bevel=0.025, name="bench"))
    for x in (-0.3, 1.3):
        p.append(geo.box((0.06, 0.3, 0.44), (x, -0.32, 0.22), "plain.dark", name="bleg"))
    # info board + poster + sign pole with GVB-ish blue/white disc
    p.append(geo.box((0.7, 0.1, 1.1), (L / 2 - 0.25, -0.5, 1.25), "plain.blue", bevel=0.04, name="board"))
    p.append(geo.box((0.55, 0.1, 0.4), (L / 2 - 0.25, -0.48, 1.45), "lamp", name="screen"))
    p.append(geo.box((0.9, 0.03, 1.2), (-0.9, -0.52, 1.25), "plain.yellow", bevel=0.01, name="poster"))
    p.append(geo.sphere(0.25, (-0.9, -0.5, 1.4), "plain.red", scale=(1, 0.2, 1), segs=10, rings=5, name="posterdot"))
    p.append(geo.tube((-L / 2 - 0.4, 0.5, 0), (-L / 2 - 0.4, 0.5, 3.0), 0.045, "plain.metal", segs=6))
    p.append(geo.cyl(0.32, 0.07, (-L / 2 - 0.4, 0.5, 2.85), "plain.white", rot=(90, 0, 0), segs=14, bevel=0.02,
                     name="sign"))
    p.append(geo.cyl(0.23, 0.09, (-L / 2 - 0.4, 0.5, 2.85), "plain.blue", rot=(90, 0, 0), segs=14, name="signi"))
    # platform kerb with a yellow safety line
    p.append(geo.box((L + 1.4, 1.8, 0.12), (-0.2, 0, 0.06), "plain.stone", bevel=0.02, skip=("-z",), name="platform"))
    p.append(geo.box((L + 1.4, 0.08, 0.01), (-0.2, 0.75, 0.125), "plain.yellow", name="safety"))
    o = util.static(p, "tram_stop")
    return [o]

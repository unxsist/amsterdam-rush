"""Street clutter: small static props that make streets dense and charming
(flower pots, hanging baskets, café terrace, signs, lanterns).

Style: chunky clay-toy shapes: foliage is leafy clumps (pillow leaves over a
hidden core, see geo.leaf_clump), flower heads are little rounded cubes, pots
are fat terracotta lathes.
All static, one joined object, origin bottom-centre (exceptions noted),
front +Y.  `tint` = per-instance flower / parasol colour."""
import math
import random

from mathutils import Matrix, Vector

from lib import geo, mats, util
from lib.registry import model

TERRA = "plain.terracotta"
TERRA_D = "plain.terracottadark"
IRON = "plain.iron"


# --------------------------------------------------------------------------
# kit
# --------------------------------------------------------------------------
def vox_bush(center, size, mat="leaf", n=5, seed=0, flat=0.85, p=3.4, spread=0.42):
    """Soft leafy bush: a leaf clump (pillow leaves over a hidden core) ringed by
    n smaller coreless clumps, so the silhouette stays lumpy (name kept from the
    old voxel kit)."""
    rnd = random.Random(seed)
    c = Vector(center)
    s = size
    parts = geo.leaf_clump(c, s * 0.5, mat, n=20, seed=seed * 7 + 1, flat=flat, leaf=s * 0.36, zmin=-0.35,
                           name="bushcore")
    for i in range(n):
        a = math.tau * (i + rnd.uniform(-0.2, 0.2)) / n
        k = rnd.uniform(0.5, 0.66)
        d = s * spread
        z = rnd.uniform(-0.15, 0.25) * s * flat
        parts += geo.leaf_clump(c + Vector((math.cos(a) * d, math.sin(a) * d, z)), s * k * 0.5, mat, n=7,
                                seed=seed * 7 + 2 + i, flat=flat, leaf=s * 0.3, core=False, zmin=-0.1,
                                name="bushlobe")
    return parts


def flower(pos, mat, r=0.055, centre="plain.yellow"):
    """Little blocky flower head (rounded cube) with a yellow eye on top."""
    pos = Vector(pos)
    return [geo.blob((r * 2, r * 2, r * 1.3), pos, mat, p=3.2, rot=(0, 0, 45), segs=6, rings=4, name="flower"),
            geo.box((r * 0.75, r * 0.75, r * 0.4), pos + Vector((0, 0, r * 0.62)), centre, name="eye")]


def flowers_on(center, size, mats_, n, seed, z_top, r=0.05, spread=0.45):
    """Scatter flower heads over the top of a bush of `size` centred at center."""
    rnd = random.Random(seed)
    c = Vector(center)
    out = []
    for i in range(n):
        a = rnd.uniform(0, math.tau)
        d = math.sqrt(rnd.uniform(0.05, 1.0)) * size * spread
        z = z_top - (d / (size * spread)) ** 2 * size * 0.25
        out += flower(c + Vector((math.cos(a) * d, math.sin(a) * d, z - c.z)), mats_[i % len(mats_)], r=r)
    return out


def pot(r_top, h, loc=(0, 0, 0), segs=12, style="classic"):
    """Fat terracotta pot (lathe) with a rolled rim and dark soil. Returns (parts, soil_z)."""
    loc = Vector(loc)
    if style == "bowl":
        prof = [(0.0, 0.0), (r_top * 0.55, 0.0), (r_top * 0.62, h * 0.08), (r_top * 0.92, h * 0.55),
                (r_top * 0.98, h * 0.8)]
    elif style == "tall":
        prof = [(0.0, 0.0), (r_top * 0.72, 0.0), (r_top * 0.76, h * 0.06), (r_top * 0.9, h * 0.82)]
    else:
        prof = [(0.0, 0.0), (r_top * 0.66, 0.0), (r_top * 0.7, h * 0.06), (r_top * 0.88, h * 0.78)]
    rim0 = prof[-1][1]
    prof += [(r_top * 1.04, rim0), (r_top * 1.06, h * 0.9), (r_top * 1.02, h), (r_top * 0.9, h),
             (r_top * 0.88, h * 0.94), (0.0, h * 0.94)]
    n = len(prof) - 1
    bands = [TERRA] * (n - 6) + [TERRA_D, TERRA_D, TERRA, TERRA, TERRA, "plain.soil"]
    o = geo.lathe(prof, loc, TERRA, segs=segs, mats_per_band=bands, name="pot")
    return [o], loc.z + h * 0.94


def ground(o):
    lo, _ = util.bounds([o])
    o.data.transform(geo.to_matrix((0, 0, -lo.z)))
    return o


# --------------------------------------------------------------------------
# pots
# --------------------------------------------------------------------------
@model("pot_plant_a", "clutter", dims={"z": (0.6, 1.0)}, budget=900)
def build_pot_plant_a():
    """Terracotta pot with a round, blocky bush."""
    p, sz = pot(0.21, 0.36, segs=12)
    p += vox_bush((0, 0, sz + 0.2), 0.46, n=5, seed=2)
    p += [geo.blob((0.07, 0.07, 0.05), (x, y, z), "plain.white", p=3, segs=5, rings=3, name="bud")
          for x, y, z in ((0.12, 0.14, sz + 0.4), (-0.15, 0.05, sz + 0.37), (0.02, -0.16, sz + 0.39))]
    return [util.static(p, "pot_plant_a")]


@model("pot_plant_b", "clutter", dims={"z": (1.2, 1.7)}, budget=900)
def build_pot_plant_b():
    """Tall square-ish pot with a stacked cone topiary (cypress)."""
    p = [geo.box((0.38, 0.38, 0.42), (0, 0, 0.21), TERRA, bevel=0.04, seg=2, taper=(1.1, 1.1), name="pot"),
         geo.box((0.46, 0.46, 0.07), (0, 0, 0.43), TERRA_D, bevel=0.025, seg=1, name="rim"),
         geo.box((0.38, 0.38, 0.02), (0, 0, 0.465), "plain.soil", name="soil"),
         geo.cyl(0.035, 0.2, (0, 0, 0.55), "plain.trunk", segs=6, name="stem")]
    # three stacked rounded tiers, shrinking upwards, slightly rotated: chunky cypress
    z = 0.62
    for i, (s, h) in enumerate(((0.44, 0.36), (0.36, 0.32), (0.27, 0.28), (0.16, 0.2))):
        p.append(geo.blob((s, s, h), (0, 0, z + h / 2), "leaf", p=3.0, pz=2.4, rot=(0, 0, i * 22), segs=10, rings=6,
                          name="tier"))
        z += h * 0.72
    return [util.static(p, "pot_plant_b")]


@model("pot_plant_c", "clutter", dims={"z": (0.45, 0.8)}, budget=1800)
def build_pot_plant_c():
    """Low bowl pot overflowing with flowers (heads `tint`)."""
    mats.set_color("tint", "#F2577A")
    p, sz = pot(0.26, 0.26, segs=12, style="bowl")
    p += vox_bush((0, 0, sz + 0.08), 0.5, n=4, seed=5, flat=0.55, spread=0.45)
    p += flowers_on((0, 0, sz + 0.08), 0.5, ["tint", "tint", "plain.white"], 12, seed=3, z_top=sz + 0.23, r=0.065,
                    spread=0.5)
    # a trailing sprig over the rim
    p.append(geo.blob((0.1, 0.16, 0.08), (0.0, 0.27, sz - 0.04), "leaf", p=3, rot=(-35, 0, 0), segs=6, rings=4,
                      name="trail"))
    return [util.static(p, "pot_plant_c")]


# --------------------------------------------------------------------------
# hanging basket (origin at the hook top, hangs down to z < 0)
# --------------------------------------------------------------------------
@model("hanging_basket", "clutter", dims={"x": (0.45, 0.8), "z": (0.6, 1.0)}, budget=1800)
def build_hanging_basket():
    mats.set_color("tint", "#E8467C")
    p = [geo.torus(0.04, 0.012, (0, 0, -0.04), IRON, rot=(90, 0, 0), segs=8, rsegs=3, name="hook")]
    top = Vector((0, 0, -0.08))
    bz = -0.5
    br = 0.24
    for k in range(3):  # chains
        a = math.tau * k / 3 + 0.4
        p.append(geo.tube(top, (math.cos(a) * br * 0.95, math.sin(a) * br * 0.95, bz + 0.02), 0.008, IRON, segs=4))
    # wicker bowl: lathe with banded weave + rim
    prof = [(0.0, -0.17), (br * 0.45, -0.17), (br * 0.8, -0.12), (br, -0.03), (br * 1.06, 0.0), (br * 1.06, 0.03),
            (br * 0.9, 0.03), (0.0, 0.02)]
    p.append(geo.lathe(prof, (0, 0, bz), "plain.wood", segs=12,
                       mats_per_band=["plain.wooddark", "plain.wood", "plain.wooddark", "plain.wood", "plain.wood",
                                      "plain.wood", "plain.soil"], name="basket"))
    p += vox_bush((0, 0, bz + 0.07), 0.44, n=4, seed=8, flat=0.5, spread=0.5)
    p += flowers_on((0, 0, bz + 0.07), 0.44, ["tint", "plain.white", "tint", "plain.purple"], 10, seed=9,
                    z_top=bz + 0.18, r=0.055, spread=0.55)
    # foliage spilling over the rim: a bumpy ring hugging the basket, some with flowers
    rnd = random.Random(4)
    for k in range(7):
        a = math.tau * k / 7 + 0.2
        d = Vector((math.cos(a), math.sin(a), 0))
        low = k % 2 == 1
        c = Vector((0, 0, bz - (0.09 if low else 0.0))) + d * br * (0.98 if low else 1.04)
        sz_ = rnd.uniform(0.13, 0.16)
        p.append(geo.blob((sz_, sz_, sz_ * 0.85), c, "leaf", p=3.2, rot=(0, 0, math.degrees(a) + 20), segs=6,
                          rings=4, name="spill"))
        if k % 3 == 0:
            p += flower(c + d * 0.05 + Vector((0, 0, 0.02)), "tint", r=0.04)
    return [util.static(p, "hanging_basket")]


# --------------------------------------------------------------------------
# flower crate + long planter
# --------------------------------------------------------------------------
@model("flower_crate", "clutter", dims={"x": (0.5, 0.8), "z": (0.4, 0.75)}, budget=1800)
def build_flower_crate():
    """Wooden crate of potted flowers (florist / café step). Heads `tint` + white/yellow."""
    mats.set_color("tint", "#F25C54")
    p = [geo.box((0.64, 0.42, 0.26), (0, 0, 0.13), "plain.wood", bevel=0.025, seg=1, name="crate")]
    for z in (0.05, 0.2):
        for sy in (-1, 1):
            p.append(geo.box((0.66, 0.03, 0.07), (0, sy * 0.21, z), "plain.wooddark", bevel=0.01, name="slat"))
    for sx in (-1, 1):
        p.append(geo.box((0.04, 0.44, 0.28), (sx * 0.31, 0, 0.14), "plain.wooddark", bevel=0.01, name="end"))
        # cut-out handle
        p.append(geo.box((0.05, 0.14, 0.05), (sx * 0.31, 0, 0.21), "plain.dark", bevel=0.02, name="grip"))
    cols = ["tint", "plain.white", "plain.yellow", "tint", "plain.pink", "tint"]
    for i in range(6):
        x = -0.2 + (i % 3) * 0.2
        y = -0.1 if i < 3 else 0.1
        p.append(geo.cyl(0.07, 0.12, (x, y, 0.26), TERRA, r2=0.085, segs=8, name="minipot"))
        sz = 0.32
        p.append(geo.blob((0.17, 0.17, 0.12), (x, y, sz + 0.03), "leaf", p=3.4, rot=(0, 0, i * 25), segs=8, rings=5,
                          name="minibush"))
        p += flowers_on((x, y, sz + 0.03), 0.17, [cols[i]], 2, seed=i + 11, z_top=sz + 0.1, r=0.045)
    return [util.static(p, "flower_crate")]


@model("planter_long", "clutter", dims={"x": (1.5, 2.1), "z": (0.55, 0.95)}, budget=2100)
def build_planter_long():
    """Long wooden planter (terrace edge / canal railing) with a hedge and flower heads `tint`."""
    mats.set_color("tint", "#F2577A")
    L = 1.8
    p = [geo.box((L, 0.44, 0.38), (0, 0, 0.19), "plain.wood", bevel=0.04, seg=1, name="box")]
    for sy in (-1, 1):
        p.append(geo.box((L + 0.08, 0.08, 0.06), (0, sy * 0.23, 0.39), "plain.wooddark", bevel=0.02, name="rim"))
        for x in (-0.6, 0.0, 0.6):  # vertical plank seams
            p.append(geo.box((0.035, 0.02, 0.3), (x, sy * 0.225, 0.19), "plain.wooddark", name="seam"))
    for sx in (-1, 1):
        p.append(geo.box((0.08, 0.5, 0.06), (sx * (L / 2 + 0.0), 0, 0.39), "plain.wooddark", bevel=0.02, name="rim"))
        p.append(geo.box((0.12, 0.5, 0.06), (sx * (L / 2 - 0.08), 0, 0.03), "plain.wooddark", bevel=0.02, name="foot"))
    p.append(geo.box((L - 0.08, 0.36, 0.03), (0, 0, 0.4), "plain.soil", name="soil"))
    p.append(geo.blob((L - 0.06, 0.42, 0.26), (0, 0, 0.5), "leaf", p=3.6, segs=16, rings=6, name="hedge"))
    rnd = random.Random(21)
    for i in range(5):
        x = -0.72 + i * 0.36 + rnd.uniform(-0.04, 0.04)
        s_ = rnd.uniform(0.3, 0.36)
        p.append(geo.blob((s_, s_, s_ * 0.6), (x, rnd.uniform(-0.04, 0.04), 0.6), "leaf", p=3.4,
                          rot=(0, 0, rnd.uniform(0, 90)), segs=8, rings=5, name="lump"))
    for i in range(14):  # flowers scattered along the hedge top
        x = -0.8 + 1.6 * (i + rnd.uniform(-0.3, 0.3)) / 13
        y = rnd.uniform(-0.14, 0.14)
        p += flower((x, y, 0.66 + rnd.uniform(0, 0.06)), ["tint", "tint", "plain.white"][i % 3], r=0.05)
    return [util.static(p, "planter_long")]


# --------------------------------------------------------------------------
# café terrace
# --------------------------------------------------------------------------
def chalkboard_parts():
    """A-frame café menu board facing +Y (and -Y): wood frame, chalk panel, white
    'writing' strokes and a little pizza doodle. Parts, bottom at z=0."""
    p = []
    H, Wd = 0.92, 0.56
    ang = 12
    for s in (1, -1):
        side = []
        side.append(geo.box((Wd, 0.04, H), (0, 0, 0), "plain.wood", bevel=0.015, name="frame"))
        side.append(geo.box((Wd - 0.1, 0.05, H - 0.2), (0, 0, 0.03), "plain.chalk", name="chalk"))
        side.append(geo.box((Wd - 0.08, 0.03, 0.08), (0, 0.005, H / 2 - 0.08), "plain.wooddark", bevel=0.01,
                            name="header"))
        for k, wl in enumerate((0.3, 0.22, 0.26, 0.18)):  # chalk lines
            side.append(geo.box((wl, 0.055, 0.025), (-0.08 + wl / 2 - 0.1, 0, 0.22 - k * 0.09), "plain.white",
                                name="chalkline"))
        side.append(geo.prism([(0.08, 0.0), (0.2, 0.0), (0.14, 0.16)], 0.056, (0.0, 0, -0.27), "plain.yellow",
                              plane="xz", name="doodle"))
        side.append(geo.sphere(0.018, (0.14, 0.0, -0.22), "plain.red", segs=5, rings=3, name="pep"))
        geo.rotate_about(side, (0, 0, 0), (s * ang, 0, 0) if s > 0 else (-ang, 0, 180))
        geo.move(side, (0, s * (H / 2) * math.sin(math.radians(ang)), H / 2 * math.cos(math.radians(ang))))
        p += side
    p.append(geo.tube((-Wd / 2 + 0.04, -0.06, 0.4), (-Wd / 2 + 0.04, 0.06, 0.4), 0.008, IRON, segs=4))
    p.append(geo.tube((Wd / 2 - 0.04, -0.06, 0.4), (Wd / 2 - 0.04, 0.06, 0.4), 0.008, IRON, segs=4))
    lo, _ = util.bounds(p)
    geo.move(p, (0, 0, -lo.z))
    return p


@model("chalkboard_sign", "clutter", dims={"z": (0.8, 1.1)}, budget=700)
def build_chalkboard_sign():
    return [util.static(chalkboard_parts(), "chalkboard_sign")]


def _gore(pts, mat):
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in pts]
    bm.faces.new((vs[0], vs[1], vs[2]))
    bm.faces.new((vs[0], vs[2], vs[3]))
    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    down = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, -0.04), verts=down)
    return geo.finish(bm, mat, "gore", shade="flat")


def _chair(c, face_deg):
    c = Vector(c)
    q = [geo.box((0.36, 0.36, 0.06), c + Vector((0, 0, 0.46)), "plain.wood", bevel=0.025, name="seat")]
    for dx in (-0.14, 0.14):
        for dy in (-0.14, 0.14):
            q.append(geo.tube(c + Vector((dx, dy, 0.44)), c + Vector((dx * 1.15, dy * 1.15, 0.0)), 0.02, IRON, segs=4))
    q.append(geo.box((0.36, 0.06, 0.3), c + Vector((0, -0.17, 0.66)), "plain.wood", bevel=0.025, rot=(-8, 0, 0),
                     name="back"))
    for dx in (-0.14, 0.14):
        q.append(geo.tube(c + Vector((dx, -0.16, 0.46)), c + Vector((dx, -0.19, 0.78)), 0.018, IRON, segs=4))
    geo.rotate_about(q, c, (0, 0, face_deg))
    return q


@model("cafe_umbrella_table", "clutter", dims={"z": (2.1, 2.8)}, budget=1700)
def build_cafe_umbrella_table():
    """Round terrace table (white cloth, plates, glasses) + 2 wooden chairs under a
    12-gore striped parasol with a scalloped valance (`tint`/white)."""
    mats.set_color("tint", "#E8443A")
    p = [geo.lathe([(0.0, 0.0), (0.26, 0.0), (0.26, 0.04), (0.05, 0.08), (0.04, 0.7), (0.0, 0.7)], (0, 0, 0), IRON,
                   segs=10, name="table")]
    # tablecloth: drape with a tint hem
    p.append(geo.lathe([(0.0, 0.79), (0.42, 0.79), (0.45, 0.76), (0.46, 0.62), (0.44, 0.62), (0.0, 0.74)], (0, 0, 0),
                       "plain.white", segs=14,
                       mats_per_band=["plain.white", "plain.white", "tint", "tint", "plain.white"], name="cloth"))
    for x, y in ((0.18, 0.1), (-0.18, -0.08)):
        p.append(geo.cyl(0.11, 0.015, (x, y, 0.8), "plain.white", segs=10, name="plate"))
        p.append(geo.prism([(0, 0), (0.12, 0.03), (0.1, -0.05)], 0.02, (x - 0.05, y, 0.81), "plain.yellow",
                           plane="xy", name="slice"))
        p.append(geo.cyl(0.03, 0.1, (x * 0.2, y + 0.16 * (1 if y > 0 else -1), 0.84), "glass", segs=6, name="glass"))
    p.append(geo.cyl(0.035, 0.1, (0, 0, 0.84), "plain.white", segs=6, name="vase"))
    p += flower((0, 0, 0.92), "tint", r=0.035)
    p += _chair((0.68, 0.05, 0), 90)     # faces -X (the table)
    p += _chair((-0.68, -0.05, 0), -90)  # faces +X
    # parasol
    p.append(geo.tube((0, 0, 0.8), (0, 0, 2.4), 0.03, "plain.wooddark", segs=6))
    n = 12
    Rr, zr, ztop = 1.25, 1.95, 2.42
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        m = "tint" if i % 2 == 0 else "plain.white"
        pa = Vector((Rr * math.cos(a0), Rr * math.sin(a0), zr))
        pb = Vector((Rr * math.cos(a1), Rr * math.sin(a1), zr))
        p.append(_gore([(0.0, 0.0, ztop), tuple(pa), tuple((pa + pb) / 2 * 1.03 + Vector((0, 0, 0.05))), tuple(pb)],
                       m))
        mid = (pa + pb) / 2
        sc = geo.blob((Rr * math.sin(math.pi / n) * 1.9, 0.03, 0.16), mid - Vector((0, 0, 0.07)), m, p=2.2,
                      segs=8, rings=4, name="scallop")
        geo.rotate_about(sc, mid, (0, 0, math.degrees((a0 + a1) / 2) + 90))
        p.append(sc)
    p.append(geo.blob((0.12, 0.12, 0.1), (0, 0, ztop + 0.03), "plain.white", p=3, segs=6, rings=4, name="tip"))
    return [util.static(p, "cafe_umbrella_table")]


# --------------------------------------------------------------------------
# signs + lanterns
# --------------------------------------------------------------------------
@model("street_sign", "clutter", dims={"z": (2.2, 2.9)}, budget=800)
def build_street_sign():
    """Blue street-name plate (white border + white 'lettering' blocks) on an iron
    pole, plus a small white arrow plate under it. Plate faces ±Y."""
    p = [geo.cyl(0.05, 2.5, (0, 0, 1.25), IRON, segs=8, name="pole"),
         geo.cyl(0.08, 0.12, (0, 0, 0.06), IRON, r2=0.06, segs=8, name="foot"),
         geo.sphere(0.065, (0, 0, 2.53), IRON, segs=8, rings=4, name="cap")]
    pz = 2.22
    p.append(geo.box((0.9, 0.05, 0.32), (0, 0, pz), "plain.white", bevel=0.03, seg=2, name="plateback"))
    p.append(geo.box((0.84, 0.07, 0.26), (0, 0, pz), "plain.signblue", bevel=0.02, name="plate"))
    for s in (-1, 1):  # chunky 'lettering' on both faces
        x = -0.3
        for k, wl in enumerate((0.07, 0.1, 0.06, 0.1, 0.08, 0.07)):
            p.append(geo.box((wl, 0.01, 0.1), (x + wl / 2, s * 0.036, pz + (0.01 if k % 2 else -0.0)),
                             "plain.white", name="letter"))
            x += wl + 0.035
        p.append(geo.box((0.6, 0.01, 0.02), (0, s * 0.036, pz - 0.085), "plain.white", name="underline"))
    for z in (pz - 0.1, pz + 0.1):  # clamps
        p.append(geo.box((0.12, 0.12, 0.04), (0, 0, z), IRON, bevel=0.01, name="clamp"))
    # small arrow plate
    az = 1.86
    arrow = [(-0.3, -0.07), (0.16, -0.07), (0.16, -0.12), (0.3, 0.0), (0.16, 0.12), (0.16, 0.07), (-0.3, 0.07)]
    p.append(geo.prism(arrow, 0.05, (0.08, 0, az), "plain.white", plane="xz", bevel=0.01, name="arrow"))
    p.append(geo.prism([(x * 0.8, y * 0.7) for x, y in arrow], 0.06, (0.08, 0, az), "plain.red", plane="xz",
                       name="arrowin"))
    return [util.static(p, "street_sign")]


@model("wall_lantern", "clutter", dims={"y": (0.35, 0.7), "z": (0.5, 0.9)}, budget=700)
def build_wall_lantern():
    """Wall-mounted lamp. Origin = centre of the back plate on the wall plane
    (y=0); bracket + lantern stick out along +Y; bulb `lamp` glows at night."""
    p = [geo.box((0.16, 0.04, 0.3), (0, 0.02, 0.0), IRON, bevel=0.015, name="plate"),
         geo.sphere(0.03, (0, 0.045, 0.1), "plain.gold", segs=6, rings=3, name="bolt")]
    # curly bracket
    p.append(geo.tube((0, 0.04, 0.06), (0, 0.36, 0.06), 0.022, IRON, segs=6))
    p.append(geo.torus(0.09, 0.016, (0, 0.13, -0.03), IRON, rot=(90, 0, 90), segs=8, rsegs=3,
                       arc=(math.radians(-90), math.radians(140)), name="curl"))
    lx = Vector((0, 0.36, 0.0))
    p.append(geo.tube(lx + Vector((0, 0, 0.06)), lx + Vector((0, 0, -0.02)), 0.018, IRON, segs=4))
    # lantern: crown, glowing glass body, base + finial
    p.append(geo.lathe([(0.0, 0.0), (0.13, 0.0), (0.14, 0.025), (0.06, 0.1), (0.0, 0.14)], lx + Vector((0, 0, -0.12)),
                       IRON, segs=8, name="crown"))
    p.append(geo.cyl(0.09, 0.22, lx + Vector((0, 0, -0.24)), "lamp", r2=0.115, segs=8, name="glass"))
    for k in range(4):
        a = math.tau * k / 4 + math.pi / 8
        p.append(geo.tube(lx + Vector((math.cos(a) * 0.095, math.sin(a) * 0.095, -0.35)),
                          lx + Vector((math.cos(a) * 0.12, math.sin(a) * 0.12, -0.12)), 0.012, IRON, segs=3))
    p.append(geo.cyl(0.08, 0.05, lx + Vector((0, 0, -0.37)), IRON, r2=0.1, segs=8, name="base"))
    p.append(geo.sphere(0.035, lx + Vector((0, 0, -0.42)), "plain.gold", segs=6, rings=3, name="drip"))
    return [util.static(p, "wall_lantern")]


# --------------------------------------------------------------------------
# parked bike with a front basket
# --------------------------------------------------------------------------
@model("bike_basket", "clutter", dims={"y": (1.5, 1.95), "z": (1.0, 1.4)}, budget=2000)
def build_bike_basket():
    import props
    mats.set_color("tint2", "#3FA7A0")
    f, w1, w2 = props.bike_parts("tint2")
    f.append(geo.tube((0.06, -0.1, 0.3), (0.2, -0.25, 0.0), 0.015, IRON, segs=4))  # kickstand
    bc = Vector((0, 0.56, 0.98))
    f.append(geo.box((0.4, 0.32, 0.22), bc, "plain.wood", bevel=0.035, seg=1, name="basket"))
    for z in (-0.05, 0.05):
        f.append(geo.box((0.42, 0.34, 0.025), bc + Vector((0, 0, z)), "plain.wooddark", name="weave"))
    f.append(geo.box((0.42, 0.34, 0.04), bc + Vector((0, 0, 0.11)), "plain.wooddark", bevel=0.015, name="rim"))
    f.append(geo.capsule(0.05, 0.48, bc + Vector((-0.1, -0.02, 0.2)), "plain.gold", rot=(68, 0, 18), segs=6, rings=4,
                         name="baguette"))
    f += vox_bush(bc + Vector((0.07, 0.03, 0.15)), 0.2, n=3, seed=3, flat=0.7)
    f += flowers_on(bc + Vector((0.07, 0.03, 0.15)), 0.2, ["plain.red", "plain.yellow", "plain.white", "plain.pink"], 5,
                    seed=4, z_top=bc.z + 0.24, r=0.04)
    o = util.static(f + w1 + w2, "bike_basket")
    o.data.transform(geo.to_matrix((0, 0, 0), (0, -6, 0)))  # leaning on its stand
    return [ground(o)]


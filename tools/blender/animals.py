"""Ambient animals: pigeon, duck, cat, dog (see DESIGN.md asset contract).

Chunky chibi critters: big heads, big glossy eyes with white highlight dots,
blush cheeks. Built in world space, then split into named parts with the
origin at the pivot the game animates around (see each builder's docstring).

Pivots / animation (Blender axes; glTF/Godot: X same, Blender +Z -> +Y, Blender +Y -> -Z):
- pigeon: Body origin at the feet. WingL/WingR pivot on the shoulder, flap = rotate
  about the forward axis (Blender Y): WingR negative / WingL positive angle lifts the wing
  out and up (0..60 deg). Head pivot at the neck base: peck = rotate about X
  (negative = nose down, 0..-50 deg), bob = small translate along +Y.
- duck: origin at the waterline. Head pivot at the neck base: dabble/nod about X.
- cat: static.
- dog: Body origin on the ground under the torso. Head pivot at the neck (nod X,
  look Z). Tail pivot at the tail base (wag about Z, +-35 deg). LegsF / LegsB pivot at
  shoulder / hip height on the centre line (walk swing about X, +-30 deg, opposite phase).
"""
import math

import bmesh
from mathutils import Matrix, Vector

from lib import geo, mats, util
from lib.registry import model


# --------------------------------------------------------------------------
# local helpers (kept here so this file does not depend on characters.py)
# --------------------------------------------------------------------------
def on_ellipsoid(c, rad, yaw, pitch, out=0.0):
    """Point on an axis-aligned ellipsoid (centre c, radii rad=(rx, ry, rz)) in
    the direction yaw (from +Y towards +X) / pitch (up), pushed out by `out` m."""
    d = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    p = Vector((d.x * rad[0], d.y * rad[1], d.z * rad[2]))
    return Vector(c) + p + d * out


def lens(r, loc, mat, yaw=0.0, pitch=0.0, thick=None, scale=(1.0, 1.0), segs=8, name="lens"):
    """Cheap smooth bicone 'decal' (eyes, cheeks, patches): disc of radius r whose
    axis points along yaw/pitch (radians). scale=(width, height) in the disc plane;
    height runs along the surface meridian (down the face)."""
    t = (r * 0.6 if thick is None else thick) / 2
    return geo.lathe([(0.0, -t), (r, 0.0), (0.0, t)], loc, mat, segs=segs, shade="smooth",
                     rot=(-90 + math.degrees(pitch), 0, -math.degrees(yaw)), scale=(scale[0], scale[1], 1.0),
                     name=name)


def eye(c, rad, yaw, pitch, size, ring=None, segs=8):
    """Big glossy cartoon eye on an ellipsoid head (+ white highlight dot).
    ring = material of an optional iris ring behind it (pigeon)."""
    out = []
    if ring:
        out.append(lens(size * 1.32, on_ellipsoid(c, rad, yaw, pitch, -size * 0.12), ring, yaw, pitch,
                        thick=size * 0.5, scale=(0.95, 1.08), segs=segs, name="iris"))
    out.append(lens(size, on_ellipsoid(c, rad, yaw, pitch, size * 0.02), "plain.eye", yaw, pitch,
                    thick=size * 0.85, scale=(0.86, 1.14), segs=segs, name="eye"))
    s = 1 if yaw >= 0 else -1
    k = size / max(rad)
    out.append(lens(size * 0.34, on_ellipsoid(c, rad, yaw + s * k * 0.28, pitch + k * 0.45, size * 0.38),
                    "plain.white", yaw, pitch, thick=size * 0.3, segs=5, name="eyehi"))
    return out


def cheek(c, rad, yaw, pitch, size, mat="plain.blush"):
    return lens(size, on_ellipsoid(c, rad, yaw, pitch, 0.0), mat, yaw, pitch, thick=size * 0.45,
                scale=(1.0, 0.68), segs=6, name="cheek")


def sweep(pts, radii, mat, segs=10, seg_mats=None, caps=(True, True), name="sweep"):
    """Smooth tube along a polyline with per-point radius (tails, necks).
    seg_mats: optional material per segment (len(pts) - 1) for stripes/tips.
    caps: True = rounded end, False = flat n-gon end."""
    segs = geo._segs(segs, max(radii))
    P = [Vector(p) for p in pts]
    n = len(P)
    T = []
    for i in range(n):
        if i == 0:
            t = P[1] - P[0]
        elif i == n - 1:
            t = P[-1] - P[-2]
        else:
            t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
        T.append(t.normalized())
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = (ref - T[0] * ref.dot(T[0])).normalized()
    frames = []
    for i in range(n):
        if i > 0:  # parallel transport
            N = (N - T[i] * N.dot(T[i])).normalized()
        frames.append((N.copy(), T[i].cross(N)))
    names = list(dict.fromkeys(seg_mats or [mat]))
    bm = bmesh.new()
    ringv = []
    for i in range(n):
        Ni, Bi = frames[i]
        ringv.append([bm.verts.new(P[i] + (Ni * math.cos(math.tau * j / segs) + Bi * math.sin(math.tau * j / segs))
                                   * radii[i]) for j in range(segs)])
    for i in range(n - 1):
        mi = names.index(seg_mats[i]) if seg_mats else 0
        A, Bv = ringv[i], ringv[i + 1]
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((A[j], A[k], Bv[k], Bv[j])).material_index = mi
    for end, (ring, p, t, r) in enumerate(((ringv[0], P[0], -T[0], radii[0]), (ringv[-1], P[-1], T[-1], radii[-1]))):
        mi = names.index(seg_mats[0 if end == 0 else -1]) if seg_mats else 0
        if not caps[end]:
            bm.faces.new(ring if end else ring[::-1]).material_index = mi
            continue
        mid = [bm.verts.new(p + (v.co - p) * 0.7 + t * r * 0.6) for v in ring]
        pole = bm.verts.new(p + t * r * 0.9)
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((ring[j], ring[k], mid[k], mid[j])).material_index = mi
            bm.faces.new((mid[j], mid[k], pole)).material_index = mi
    return geo.finish(bm, names, name, shade="smooth")


def ellip(rad, c, mat, rot=(0, 0, 0), segs=10, rings=7, name="blob"):
    """Ellipsoid with radii rad=(rx, ry, rz) centred at c."""
    return geo.sphere(1.0, c, mat, scale=rad, rot=rot, segs=segs, rings=rings, name=name)


# --------------------------------------------------------------------------
# Pigeon
# --------------------------------------------------------------------------
@model("pigeon", "animals", parts=["Body", "WingL", "WingR", "Head"],
       dims={"z": (0.28, 0.42), "y": (0.3, 0.5)}, budget=800)
def build_pigeon():
    """Body origin at the feet (0,0,0). Wings pivot at the shoulder (flap about Y),
    Head pivot at the neck base (peck about X)."""
    mats.get("plain.pigeon", "#8C95A8")
    mats.get("plain.violet", "#9C6CC0")
    grey, light = "plain.pigeon", "plain.metal"

    # ---- body: plump egg (pale belly band) tilted nose-up, tail fan, pink feet
    prof = [(0.0, -0.095), (0.06, -0.083), (0.093, -0.04), (0.1, 0.012), (0.086, 0.058), (0.05, 0.088),
            (0.0, 0.096)]
    b = [geo.lathe(prof, (0, -0.01, 0.142), grey, rot=(14, 0, 0), scale=(0.93, 1.24, 1.0), segs=10,
                   mats_per_band=[light, light, grey, grey, grey, grey], shade="smooth", name="body")]
    # iridescent bib under the neck
    b.append(ellip((0.068, 0.04, 0.052), (0, 0.083, 0.18), "plain.teal", rot=(-20, 0, 0), segs=6, rings=4,
                   name="bib"))
    # tail: tapered fan with a dark tip band
    b.append(geo.box((0.07, 0.026, 0.11), (0, -0.165, 0.128), grey, rot=(80, 0, 0), taper=(1.5, 1.0),
                     name="tail"))
    b.append(geo.box((0.108, 0.03, 0.036), (0, -0.226, 0.138), "plain.dark", rot=(80, 0, 0), name="tailtip"))
    for s in (-1, 1):
        b.append(geo.cyl(0.013, 0.07, (s * 0.035, 0.0, 0.035), "plain.blush", segs=4, rot=(0, 0, 45), name="leg"))
        b.append(ellip((0.028, 0.036, 0.011), (s * 0.037, 0.02, 0.008), "plain.blush", segs=5, rings=3,
                       name="foot"))
    body = util.part(b, "Body", (0, 0, 0))

    # ---- wings: flattened teardrop lathe with two dark wing bars + dark primaries
    wings = []
    wprof = [(0.0, 0.0), (0.03, 0.02), (0.048, 0.065), (0.05, 0.1), (0.044, 0.128), (0.034, 0.155),
             (0.0, 0.205)]
    bands = [light, light, light, "plain.dark", light, "plain.dark"]
    for s, nm in ((-1, "WingL"), (1, "WingR")):
        sh = Vector((s * 0.07, 0.07, 0.2))
        w = geo.lathe(wprof, (0, 0, 0), light, segs=6, scale=(0.36, 1.0, 1.0), mats_per_band=bands,
                      shade="smooth", name="wing")
        # lay it along -Y, tip slightly down, top edge leaning in over the back
        geo.rotate_about(w, (0, 0, 0), (98, 0, 0))
        geo.rotate_about(w, (0, 0, 0), (0, s * 14, 0))
        geo.move(w, sh + Vector((s * 0.02, 0.0, -0.045)))
        wings.append(util.part([w], nm, sh))

    # ---- head (pivot at neck base): iridescent neck, round head, beak, big eyes
    nb = Vector((0, 0.07, 0.19))
    hc = Vector((0, 0.1, 0.287))
    hr = (0.07, 0.072, 0.068)
    h = [sweep([nb, nb + Vector((0, 0.012, 0.05)), hc + Vector((0, -0.01, -0.035))], [0.052, 0.05, 0.045],
               "plain.violet", segs=7, seg_mats=["plain.violet", "plain.teal"], caps=(False, False), name="neck"),
         ellip(hr, hc, grey, segs=10, rings=6, name="head")]
    h.append(geo.cyl(0.017, 0.052, hc + Vector((0, 0.088, -0.012)), "plain.dark", r2=0.003, rot=(-96, 0, 0),
                     segs=5, name="beak"))
    h.append(ellip((0.014, 0.016, 0.009), hc + Vector((0, 0.07, 0.003)), "plain.white", segs=4, rings=3,
                   name="cere"))
    for s in (-1, 1):
        h += eye(hc, hr, s * 0.62, 0.12, 0.022, ring="plain.gold")
    head = util.part(h, "Head", nb)
    return [body, head] + wings


# --------------------------------------------------------------------------
# Duck (mallard drake), origin at the waterline
# --------------------------------------------------------------------------
DUCK_SCALE = 0.87


@model("duck", "animals", parts=["Body", "Head"], dims={"y": (0.4, 0.52), "z": (0.28, 0.4)}, budget=900)
def build_duck():
    """Floats: origin on the waterline, hull 6 cm below z=0. Head pivot at the
    neck base (dabble/nod about X, look about Z)."""
    mats.get("plain.mallard", "#2E8A5C")
    mats.get("plain.chestnut", "#8E4E3A")
    flank, back = "plain.metal", "plain.road"

    # hull: pale grey flanks, darker folded-wing back on top (clean colour split)
    prof = [(0.0, -0.06), (0.08, -0.052), (0.115, -0.02), (0.12, 0.03), (0.113, 0.066), (0.088, 0.1),
            (0.046, 0.12), (0.0, 0.125)]
    b = [geo.lathe(prof, (0, -0.02, 0), flank, segs=12, scale=(1.0, 1.55, 1.0), rot=(-4, 0, 0), shade="smooth",
                   mats_per_band=[flank, flank, flank, flank, back, back, back], name="hull")]
    b.append(ellip((0.104, 0.08, 0.085), (0, 0.1, 0.06), "plain.chestnut", segs=8, rings=5, name="chest"))
    # blue speculum flashes on the folded wings
    for s in (-1, 1):
        b.append(lens(0.022, (s * 0.112, -0.07, 0.068), "plain.blue", s * 1.75, 0.35,
                      thick=0.01, scale=(1.7, 0.75), segs=6, name="speculum"))
    # back end: dark rump, upturned white tail, curly drake feather
    b.append(ellip((0.058, 0.055, 0.052), (0, -0.165, 0.075), "plain.dark", segs=6, rings=4, name="rump"))
    b.append(geo.cyl(0.052, 0.09, (0, -0.222, 0.104), "plain.white", r2=0.005, rot=(64, 0, 0), segs=5,
                     scale=(1.0, 0.4, 1.0), name="tail"))
    curl = [(0, -0.155, 0.1), (0, -0.16, 0.15), (0, -0.138, 0.178), (0, -0.115, 0.162)]
    b.append(sweep(curl, [0.016, 0.015, 0.013, 0.011], "plain.dark", segs=5, caps=(False, True), name="curl"))

    # head: green, white collar, yellow bill, big eyes
    nb = Vector((0, 0.11, 0.1))
    hc = Vector((0, 0.135, 0.245))
    hr = (0.076, 0.078, 0.072)
    h = [sweep([nb, nb + Vector((0, 0.005, 0.06)), hc + Vector((0, -0.01, -0.03))], [0.05, 0.043, 0.045],
               "plain.mallard", segs=7, caps=(False, False), name="neck"),
         geo.torus(0.045, 0.011, nb + Vector((0, 0.004, 0.05)), "plain.white", segs=8, rsegs=3, name="collar"),
         ellip(hr, hc, "plain.mallard", segs=10, rings=7, name="head")]
    h.append(ellip((0.036, 0.055, 0.017), hc + Vector((0, 0.085, -0.02)), "plain.yellow", rot=(-8, 0, 0),
                   segs=7, rings=4, name="bill"))
    for s in (-1, 1):
        h += eye(hc, hr, s * 0.58, 0.16, 0.023)
        h.append(cheek(hc, hr, s * 0.92, -0.12, 0.019))
    # modelled a bit large: shrink to ~0.47 m around the waterline origin
    k = Matrix.Scale(DUCK_SCALE, 4)
    for o in b + h:
        o.data.transform(k)
    body = util.part(b, "Body", (0, 0, 0))
    head = util.part(h, "Head", nb * DUCK_SCALE)
    return [body, head]


# --------------------------------------------------------------------------
# Cat (sitting, static)
# --------------------------------------------------------------------------
@model("cat", "animals", dims={"z": (0.42, 0.6)}, budget=1300)
def build_cat():
    """Sitting chibi cat, one static object, origin bottom-centre. Fur = tint
    (per-instance colour), tabby stripes = tint2."""
    mats.set_color("tint", "#F0A050")
    mats.set_color("tint2", "#C8702E")
    fur, stripe, white = "tint", "tint2", "plain.white"
    p = []
    # pear-shaped sitting body + haunches
    prof = [(0.0, 0.0), (0.12, 0.0), (0.133, 0.06), (0.118, 0.16), (0.08, 0.24), (0.0, 0.29)]
    p.append(geo.lathe(prof, (0, -0.02, 0), fur, segs=10, scale=(1.0, 0.92, 1.0), shade="smooth", name="body"))
    for s in (-1, 1):
        p.append(ellip((0.064, 0.098, 0.078), (s * 0.085, -0.04, 0.075), fur, segs=6, rings=4, name="haunch"))
        # front legs + white paws
        p.append(geo.limb((s * 0.045, 0.06, 0.17), (s * 0.048, 0.1, 0.04), 0.034, fur, segs=6, rings=4,
                          name="leg"))
        p.append(ellip((0.04, 0.05, 0.024), (s * 0.05, 0.125, 0.022), white, segs=6, rings=4, name="paw"))
    # white bib
    p.append(ellip((0.075, 0.041, 0.1), (0, 0.075, 0.17), white, rot=(-12, 0, 0), segs=6, rings=5, name="bib"))
    # tail wrapped round the right side to the front paws: striped, white tip
    tail = []
    for i in range(7):
        a = math.radians(-100 + i * 27)
        rr = 0.165 - 0.014 * max(0, i - 3)
        tail.append((math.cos(a) * rr, math.sin(a) * rr * 0.95 - 0.02, 0.035 + (0.012 if i == 6 else 0.0)))
    tail[0] = (0.0, -0.12, 0.06)
    tm = [fur, stripe, fur, stripe, fur, white]
    p.append(sweep(tail, [0.04, 0.038, 0.037, 0.036, 0.034, 0.032, 0.03], fur, segs=6, seg_mats=tm,
                   caps=(False, True), name="tail"))

    # big head (~45% of height)
    hc = Vector((0, 0.03, 0.365))
    hr = (0.142, 0.118, 0.115)
    p.append(ellip(hr, hc, fur, segs=12, rings=8, name="head"))
    for s in (-1, 1):
        base = on_ellipsoid(hc, hr, s * 0.62, 0.8, -0.022)
        p.append(geo.cyl(0.076, 0.122, base + Vector((0, 0, 0.044)), fur, r2=0.006, segs=4,
                         rot=(0, s * 20, 0), scale=(1.0, 0.5, 1.0), name="ear"))
        p.append(geo.cyl(0.047, 0.08, base + Vector((s * 0.004, 0.016, 0.034)), "plain.pink", r2=0.004, segs=4,
                         rot=(0, s * 20, 0), scale=(1.0, 0.35, 1.0), name="earin"))
    # tabby forehead stripes
    for dx in (-0.24, 0.0, 0.24):
        pt = 0.74 if dx == 0 else 0.68
        p.append(lens(0.028, on_ellipsoid(hc, hr, dx, pt, 0.0), stripe, dx, pt, thick=0.01, scale=(0.42, 1.35),
                      segs=6, name="tabby"))
    # face: big eyes, white muzzle puffs, pink nose, blush, whiskers
    for s in (-1, 1):
        p += eye(hc, hr, s * 0.4, 0.04, 0.036)
        p.append(ellip((0.038, 0.029, 0.03), hc + Vector((s * 0.03, 0.105, -0.06)), white, segs=6, rings=4,
                       name="muzzle"))
        p.append(cheek(hc, hr, s * 0.8, -0.24, 0.027))
        p.append(geo.box((0.045, 0.006, 0.006), hc + Vector((s * 0.105, 0.087, -0.05)), "plain.eye",
                         rot=(0, s * 8, s * 25), name="whisker"))
    p.append(ellip((0.026, 0.017, 0.016), hc + Vector((0, 0.134, -0.038)), "plain.pink", segs=6, rings=3,
                   name="nose"))
    return [util.static(p, "cat")]


# --------------------------------------------------------------------------
# Dog (small, multi-part)
# --------------------------------------------------------------------------
@model("dog", "animals", parts=["Body", "Head", "Tail", "LegsF", "LegsB"],
       dims={"y": (0.55, 0.72), "z": (0.45, 0.6)}, budget=1600)
def build_dog():
    """Body origin on the ground under the torso centre. Head pivot at the neck
    (nod X, look Z), Tail at the tail base (wag Z), LegsF/LegsB at shoulder/hip
    height on the centre line (walk swing X, front and back in opposite phase)."""
    mats.set_color("tint", "#D9A066")
    mats.set_color("tint2", "#6B4330")
    fur, patch, white = "tint", "tint2", "plain.white"
    leg_z = 0.17
    tz = 0.225  # torso centre height

    # ---- torso, white chest, dark saddle patch, neck stub with red collar + gold tag
    b = [geo.capsule(0.108, 0.33, (0, -0.01, tz), fur, rot=(90, 0, 0), scale=(0.95, 1.0, 1.0), segs=10,
                     rings=7, name="torso")]
    b.append(ellip((0.08, 0.06, 0.085), (0, 0.105, tz - 0.02), white, segs=6, rings=5, name="chest"))
    b.append(ellip((0.085, 0.1, 0.04), (0, -0.065, tz + 0.087), patch, segs=8, rings=4, name="saddle"))
    nk = Vector((0, 0.12, tz + 0.085))
    b.append(ellip((0.068, 0.068, 0.07), nk, fur, segs=6, rings=4, name="neck"))
    tilt = -25
    b.append(geo.torus(0.066, 0.018, nk + Vector((0, 0.005, 0.0)), "plain.red", rot=(tilt, 0, 0), segs=8,
                       rsegs=4, name="collar"))
    fwd = Vector((0, math.cos(math.radians(tilt)), math.sin(math.radians(tilt))))
    b.append(geo.cyl(0.02, 0.008, nk + Vector((0, 0.005, 0)) + fwd * 0.076 + Vector((0, 0.0, -0.026)),
                     "plain.gold", rot=(-80, 0, 0), segs=6, name="tag"))
    body = util.part(b, "Body", (0, 0, 0))

    # ---- legs: short and stubby; front pair with white socks, back pair with chunky thighs
    def legs(y, nm, sock, thigh):
        lp = []
        for s in (-1, 1):
            top = Vector((s * 0.062, y, leg_z + 0.02))
            ft = Vector((s * 0.064, y + 0.006, 0.04))
            lp.append(geo.limb(top, ft, 0.046 if thigh else 0.041, fur, r1=0.039, segs=6, rings=4, name="leg"))
            lp.append(ellip((0.046, 0.058, 0.03), (ft.x, ft.y + 0.016, 0.029), sock, segs=6, rings=4, name="paw"))
        return util.part(lp, nm, (0, y, leg_z))

    lf = legs(0.1, "LegsF", white, False)
    lb = legs(-0.115, "LegsB", fur, True)

    # ---- tail: perky curve up and back, white tip
    tb = Vector((0, -0.18, tz + 0.06))
    tail = sweep([tb, tb + Vector((0, -0.04, 0.05)), tb + Vector((0, -0.05, 0.11)), tb + Vector((0, -0.035, 0.155))],
                 [0.032, 0.029, 0.025, 0.021], fur, segs=6, seg_mats=[fur, fur, white], caps=(False, True),
                 name="tail")
    tail_o = util.part([tail], "Tail", tb)

    # ---- head: big round head, white snout + blaze, shiny nose, floppy dark ears
    nb = Vector((0, 0.14, tz + 0.1))
    hc = Vector((0, 0.19, 0.415))
    hr = (0.128, 0.115, 0.112)
    h = [ellip(hr, hc, fur, segs=12, rings=8, name="head")]
    sn = hc + Vector((0, 0.104, -0.04))
    h.append(ellip((0.07, 0.06, 0.05), sn, white, segs=8, rings=5, name="snout"))
    h.append(lens(0.032, on_ellipsoid(hc, hr, 0.0, 0.45, 0.0), white, 0.0, 0.45, thick=0.012, scale=(0.7, 1.7),
                  segs=6, name="blaze"))
    h.append(ellip((0.031, 0.022, 0.023), sn + Vector((0, 0.055, 0.022)), "plain.eye", segs=6, rings=4,
                   name="nose"))
    h.append(lens(0.009, sn + Vector((-0.01, 0.068, 0.036)), "plain.white", 0.0, 0.7, segs=5, name="nosehi"))
    h.append(ellip((0.021, 0.016, 0.011), sn + Vector((0, 0.042, -0.044)), "plain.pink", rot=(20, 0, 0),
                   segs=6, rings=3, name="tongue"))
    # dark patch around the left eye
    h.append(lens(0.05, on_ellipsoid(hc, hr, -0.45, 0.16, 0.0), patch, -0.45, 0.16, thick=0.014,
                  scale=(1.0, 0.95), segs=8, name="eyepatch"))
    for s in (-1, 1):
        h += eye(hc, hr, s * 0.42, 0.14, 0.031)
        h.append(cheek(hc, hr, s * 0.74, -0.2, 0.025))
        h.append(ellip((0.03, 0.065, 0.092), hc + Vector((s * 0.128, -0.012, -0.01)), patch, rot=(0, -s * 16, 0),
                       segs=6, rings=5, name="ear"))
    head = util.part(h, "Head", nb)
    return [body, head, tail_o, lf, lb]

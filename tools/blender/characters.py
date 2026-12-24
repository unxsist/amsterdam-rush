"""Chibi characters: rider, pedestrians a-e (shared pieces are reused by the
cyclist and the rowboat crew).

Proportions: head ~1:2.2 of the height, big low-set eyes with highlights,
blush, tiny smile. Silhouettes are designed to read from a high camera:
every pedestrian has a distinct top (cap, bucket hat, pigtails, flat cap,
cloud hair) and something on the body (bag, backpack, tote)."""
import math

from mathutils import Vector

from lib import geo, mats, spec, util
from lib.registry import model

# --------------------------------------------------------------------------
# shared chibi pieces (all built in world space; caller sets pivots)
# --------------------------------------------------------------------------


def _surf(c, r, ax, az, out=0.0):
    """Point on a (slightly squashed) head sphere at yaw ax / pitch az (radians)."""
    d = Vector((math.sin(ax) * math.cos(az), math.cos(ax) * math.cos(az), math.sin(az)))
    d = Vector((d.x * 1.05, d.y * 0.98, d.z * 0.95))
    return c + d * (r + out)


def face(c, r, look_down=0.0, blush=True, smile=True, eyes="dot", mouth="smile", glasses=None):
    """Big low-set oval eyes with two highlights, blush and a small mouth on a
    head centred at c with radius r (front = +Y).
    eyes: 'dot' | 'happy' (closed ^^ arcs) | 'none'.  mouth: 'smile' | 'open' | 'none'.
    glasses: None | 'round' | 'sun'."""
    c = Vector(c)
    parts = []
    ey = -0.10 - look_down
    for s in (-1, 1):
        ax = s * 0.36
        if eyes == "dot" and glasses != "sun":
            p = _surf(c, r, ax, ey, -0.012)
            parts.append(geo.sphere(r * 0.13, p, "plain.eye", rot=(math.degrees(-ey), 0, -math.degrees(ax)),
                                    scale=(0.78, 0.42, 1.22), segs=8, rings=6, name="eye"))
            hp = _surf(c, r, ax + s * 0.05, ey + 0.07, r * 0.035)
            parts.append(geo.sphere(r * 0.045, hp, "plain.white", segs=6, rings=4, name="eyehi"))
            hp2 = _surf(c, r, ax - s * 0.04, ey - 0.06, r * 0.03)
            parts.append(geo.sphere(r * 0.022, hp2, "plain.white", segs=5, rings=3, name="eyehi2"))
        elif eyes == "happy":
            p = _surf(c, r, ax, ey + 0.02, -0.004)
            arc = geo.torus(r * 0.09, r * 0.026, (0, 0, 0), "plain.eye", segs=6, rsegs=4,
                            arc=(math.radians(20), math.radians(160)), name="eyearc")
            arc.data.transform(geo.to_matrix(p, (90 - math.degrees(ey), 0, -math.degrees(ax))))
            parts.append(arc)
        if blush:
            bp = _surf(c, r, s * 0.62, -0.30 - look_down, -0.016)
            parts.append(geo.sphere(r * 0.15, bp, "plain.blush", rot=(0, 0, -math.degrees(s * 0.62)),
                                    scale=(1.0, 0.3, 0.62), segs=6, rings=4, name="cheek"))
        if glasses == "round":
            gp = _surf(c, r, ax, ey, r * 0.06)
            ring = geo.torus(r * 0.17, r * 0.03, (0, 0, 0), "plain.dark", segs=9, rsegs=3, name="glass")
            ring.data.transform(geo.to_matrix(gp, (90 - math.degrees(ey), 0, -math.degrees(ax))))
            parts.append(ring)
        elif glasses == "sun":
            gp = _surf(c, r, ax, ey + 0.02, r * 0.07)
            parts.append(geo.sphere(r * 0.2, gp, "plain.eye", rot=(math.degrees(-ey), 0, -math.degrees(ax)),
                                    scale=(1.05, 0.3, 0.8), segs=8, rings=4, name="shade"))
            hp = _surf(c, r, ax + s * 0.08, ey + 0.1, r * 0.12)
            parts.append(geo.sphere(r * 0.04, hp, "plain.white", scale=(1.6, 0.6, 0.8), segs=5, rings=3,
                                    name="shadehi"))
    if glasses:
        a, b = _surf(c, r, -0.14, ey + 0.03, r * 0.07), _surf(c, r, 0.14, ey + 0.03, r * 0.07)
        parts.append(geo.tube(a, b, r * 0.025, "plain.dark" if glasses == "round" else "plain.gold", segs=4,
                              name="bridge"))
        for s in (-1, 1):  # temples back to the ears
            a, b = _surf(c, r, s * 0.62, ey + 0.05, r * 0.03), _surf(c, r, s * 1.35, ey + 0.08, 0.0)
            parts.append(geo.tube(a, b, r * 0.022, "plain.dark" if glasses == "round" else "plain.gold", segs=4,
                                  name="temple"))
    if mouth == "smile":
        p = _surf(c, r, 0.0, -0.36 - look_down, -0.012)
        parts.append(geo.torus(r * 0.11, r * 0.03, p, "plain.eye", rot=(90 - math.degrees(-0.36), 0, 0),
                               segs=6, rsegs=4, arc=(math.radians(200), math.radians(340)), name="smile"))
    elif mouth == "open":
        p = _surf(c, r, 0.0, -0.36 - look_down, -0.03)
        parts.append(geo.sphere(r * 0.1, p, "plain.red", rot=(math.degrees(0.36), 0, 0), scale=(1.0, 0.5, 0.75),
                                segs=8, rings=4, name="mouth"))
    return parts


def hair_dome(c, r, mat, tilt=34, cover=106, segs=12, R=1.1):
    R = r * R
    prof = [(R * math.sin(math.radians(t)), R * math.cos(math.radians(t))) for t in range(0, cover + 1, 15)]
    prof[0] = (0.0, R)
    o = geo.lathe(prof, c, mat, segs=segs, shade="smooth", name="hair")
    geo.rotate_about(o, c, (tilt, 0, 0))
    return o


def fringe(c, r, mat, tilt, n=3, spread=0.42, size=0.26):
    parts = []
    rim = math.radians(90 - 106 + tilt) + 0.1
    for i in range(n):
        dx = -spread + 2 * spread * i / max(1, n - 1)
        d = Vector((math.sin(dx) * math.cos(rim), math.cos(dx) * math.cos(rim), math.sin(rim)))
        p = c + d * r * 0.99
        parts.append(geo.sphere(r * size, p, mat, scale=(1.25, 0.55, 0.85),
                                rot=(-math.degrees(rim) - 10, 0, -math.degrees(dx)), segs=8, rings=5, name="fringe"))
    return parts


def head(neck, r, hair="short", hair_mat="hair", skin="skin", fringe_on=True, **face_kw):
    """Head sphere sitting on `neck` point + face + hair style. Returns (parts, centre).
    hair: none | short | bob | bun | topknot | pigtails | spiky | cloud | sides | ponytail"""
    neck = Vector(neck)
    c = neck + Vector((0, 0, r * 0.9))
    parts = [geo.sphere(r, c, skin, scale=(1.06, 0.98, 0.95), segs=14, rings=10, name="head")]
    # little ears (read as cute bumps in silhouette)
    for s in (-1, 1):
        parts.append(geo.sphere(r * 0.2, c + Vector((s * r * 1.0, -r * 0.05, -r * 0.12)), skin,
                                scale=(0.6, 0.9, 1.0), segs=6, rings=4, name="ear"))
    parts += face(c, r, **face_kw)
    if hair == "none":
        return parts, c
    if hair == "sides":  # balding grandpa: hair only around the back and sides
        o = hair_dome(c, r, hair_mat, tilt=64, cover=78, R=1.06)
        parts.append(o)
        return parts, c
    tilt = {"bob": 30, "short": 40, "cloud": 30, "ponytail": 36}.get(hair, 36)
    if hair != "cloud":
        parts.append(hair_dome(c, r, hair_mat, tilt=tilt))
    if fringe_on and hair != "cloud":
        parts += fringe(c, r, hair_mat, tilt)
    if hair == "bob":
        for s in (-1, 1):
            parts.append(geo.sphere(r * 0.52, c + Vector((s * r * 0.82, -r * 0.2, -r * 0.33)), hair_mat,
                                    scale=(0.55, 0.95, 1.15), segs=8, rings=6, name="bob"))
    if hair in ("bun", "topknot"):
        bc = c + (Vector((0, -r * 0.45, r * 0.95)) if hair == "bun" else Vector((0, -r * 0.12, r * 1.12)))
        parts.append(geo.sphere(r * 0.42, bc, hair_mat, segs=10, rings=7, name="bun"))
        parts.append(geo.torus(r * 0.3, r * 0.07, bc - Vector((0, 0, r * 0.28)), "plain.pink", segs=10, rsegs=4,
                               name="scrunchie"))
    if hair == "pigtails":
        for s in (-1, 1):
            tc = c + Vector((s * r * 1.12, -r * 0.18, r * 0.2))
            parts.append(geo.sphere(r * 0.4, tc, hair_mat, scale=(0.95, 0.95, 1.15), segs=9, rings=6, name="tail"))
            parts.append(geo.sphere(r * 0.17, c + Vector((s * r * 0.86, -r * 0.1, r * 0.5)), "plain.pink",
                                    scale=(1.2, 0.7, 1.0), segs=6, rings=4, name="bow"))
            for k in (-1, 1):
                parts.append(geo.sphere(r * 0.14, c + Vector((s * r * 0.86, -r * 0.1 + k * r * 0.17, r * 0.55)),
                                        "plain.pink", scale=(0.6, 1.2, 0.8), segs=5, rings=3, name="bowloop"))
    if hair == "spiky":
        for dx, dy in ((-0.3, 0.1), (0.25, 0.15), (0.0, -0.3)):
            p = c + Vector((dx * r, dy * r, r * 1.0))
            parts.append(geo.cyl(r * 0.22, r * 0.45, p, hair_mat, r2=0.0, segs=6,
                                 rot=(-dy * 60, dx * 60, 0), name="spike"))
    if hair == "cloud":  # big curly afro-puff: clustered spheres, very readable from above
        for (dx, dy, dz, k) in ((0, -0.1, 0.75, 0.62), (-0.55, -0.15, 0.45, 0.5), (0.55, -0.15, 0.45, 0.5),
                                (-0.35, -0.55, 0.55, 0.5), (0.35, -0.55, 0.55, 0.5), (0, -0.7, 0.15, 0.5),
                                (-0.7, -0.45, 0.0, 0.42), (0.7, -0.45, 0.0, 0.42), (0, 0.3, 0.7, 0.45)):
            parts.append(geo.sphere(r * k, c + Vector((dx * r, dy * r, dz * r)), hair_mat, segs=8, rings=5,
                                    name="curl"))
    if hair == "ponytail":
        parts.append(geo.sphere(r * 0.25, c + Vector((0, -r * 0.85, r * 0.55)), hair_mat, segs=8, rings=5,
                                name="tie"))
        parts.append(geo.limb(c + Vector((0, -r * 1.0, r * 0.5)), c + Vector((0, -r * 1.35, -r * 0.4)), r * 0.28,
                              hair_mat, r1=r * 0.12, segs=8, rings=6, name="pony"))
    return parts, c


def bean_torso(base, h, w, d, mat_top, mat_bottom=None, split=0.22, segs=14):
    """Rounded bean torso standing on `base` (hip level), height h."""
    prof = [(0.0, 0.0), (0.80, 0.0), (0.98, 0.10), (1.0, 0.32), (0.96, 0.60), (0.84, 0.86), (0.55, 1.0), (0.0, 1.03)]
    prof = [(x * w / 2, z * h) for x, z in prof]
    bands = None
    if mat_bottom:
        bands = [mat_bottom, mat_bottom] + [mat_top] * 6
    return geo.lathe(prof, base, mat_top, segs=segs, scale=(1.0, d / w, 1.0), mats_per_band=bands,
                     shade="smooth", name="torso")


def shoe(p, r, mat="plain.dark", forward=1.0, sole=None):
    p = Vector(p)
    parts = [geo.sphere(r, p + Vector((0, r * 0.4 * forward, 0)), mat, scale=(0.9, 1.4, 0.66),
                        segs=8, rings=5, name="shoe")]
    if sole:
        parts.append(geo.sphere(r * 1.02, p + Vector((0, r * 0.4 * forward, -r * 0.22)), sole,
                                scale=(0.92, 1.42, 0.3), segs=8, rings=4, name="sole"))
    return parts


def arm(sh, hand, r, sleeve="tint", skin="skin", elbow=None, sleeve_frac=1.0):
    sh, hand = Vector(sh), Vector(hand)
    p = []
    if elbow is None:
        if sleeve_frac < 1.0:
            mid = sh.lerp(hand, sleeve_frac)
            p.append(geo.limb(sh, mid, r * 1.15, sleeve, r1=r * 1.05, name="sleeve"))
            p.append(geo.limb(mid, hand, r * 0.85, skin, r1=r * 0.8, name="forearm"))
        else:
            p.append(geo.limb(sh, hand, r, sleeve, r1=r * 0.88, name="arm"))
    else:
        p.append(geo.limb(sh, elbow, r, sleeve, r1=r * 0.92, name="upper"))
        p.append(geo.limb(elbow, hand, r * 0.92, sleeve, r1=r * 0.85, name="fore"))
    p.append(geo.sphere(r * 1.3, hand, skin, segs=8, rings=6, name="hand"))
    return p


# --------------------------------------------------------------------------
# Rider (seated, origin = seat contact)
# --------------------------------------------------------------------------
HEAD_SCALE = (1.05, 0.98, 0.95)  # matches _surf: face pieces + caps follow the squashed head sphere


def cute_face(c, r, ey=-0.12, ex=0.30):
    """GoGo-style hero face: two big dark oval eyes with one highlight each,
    small curved smile, two blush ovals. No brows, no nose: few, bold shapes."""
    c = Vector(c)
    parts = []
    for s in (-1, 1):
        ax = s * ex
        p = _surf(c, r, ax, ey, -0.016)
        parts.append(geo.sphere(r * 0.165, p, "plain.eye", rot=(math.degrees(-ey), 0, -math.degrees(ax)),
                                scale=(0.78, 0.4, 1.18), segs=8, rings=6, name="eye"))
        hp = _surf(c, r, ax + s * 0.055, ey + 0.085, r * 0.04)
        parts.append(geo.sphere(r * 0.058, hp, "plain.mark", rot=(math.degrees(-ey), 0, -math.degrees(ax)),
                                scale=(1.0, 0.5, 1.0), segs=6, rings=4, name="eyehi"))
        cp = _surf(c, r, s * 0.6, ey - 0.25, -0.014)
        parts.append(geo.sphere(r * 0.14, cp, "plain.blush", rot=(0, 0, -math.degrees(s * 0.6)),
                                scale=(1.0, 0.3, 0.62), segs=6, rings=4, name="cheek"))
    mp = _surf(c, r, 0.0, ey - 0.26, -0.008)
    parts.append(geo.torus(r * 0.075, r * 0.026, mp, "plain.eye", rot=(90 - math.degrees(ey - 0.26), 0, 0),
                           segs=8, rsegs=4, arc=(math.radians(210), math.radians(330)), name="smile"))
    return parts


def shell_cap(c, R, cover, mat, lip=0.05, segs=16, step=15, name="cap"):
    """Smooth dome around +Z (pole) down to `cover` degrees, ending in a soft rounded
    lip that curls back in by `lip` (relative): a clean chunky cap edge, no rim parts."""
    ri = R * (1.0 - lip)
    angs = list(range(0, cover, step)) + [cover]
    out = [(R * math.sin(math.radians(a)), R * math.cos(math.radians(a))) for a in angs]
    out[0] = (0.0, R)
    cm = math.radians(cover)
    rm = (R + ri) / 2
    bot = math.radians(cover + lip * 40)  # rounded underside of the lip
    prof = [(ri * math.sin(cm), ri * math.cos(cm)), (rm * math.sin(bot), rm * math.cos(bot))] + out[::-1]
    return geo.lathe(prof, c, mat, segs=segs, shade="smooth", name=name)


def stubby_shoe(p):
    """Round white toy shoe (one soft blob)."""
    return geo.blob((0.21, 0.27, 0.15), Vector(p) + Vector((0, 0.04, 0.0)), "plain.white", p=2.4, pz=2.2,
                    segs=8, rings=5, name="shoe")


def rider_head(neck, face_fn=None):
    """The rider's head on `neck` (world space): huge round head, face (`face_fn(c, r)`,
    default `cute_face`), one smooth hair cap with a side-swept fringe + bun, the purple
    half-dome helmet with its white stripe. Returns (parts, head centre).
    Also used by ui_renders.py (standing/cheering key-art poses)."""
    neck = Vector(neck)
    hr = 0.385
    c = neck + Vector((0, 0.03, hr * 0.86))
    hp = [geo.sphere(hr, c, "skin", scale=HEAD_SCALE, segs=14, rings=10, name="head")]
    hp += (face_fn or cute_face)(c, hr)

    def to_head(o):  # follow the squashed head sphere so skin never pokes through
        geo.deform(o, lambda v: c + Vector(((v - c).x * HEAD_SCALE[0], (v - c).y * HEAD_SCALE[1],
                                            (v - c).z * HEAD_SCALE[2])))
        return o
    # hair: ONE smooth cap tipped back (nape at the back) and rolled sideways, so the
    # front edge is a single diagonal side-swept fringe high on the forehead
    hair = shell_cap(c, hr * 1.045, 100, "hair", lip=0.07, segs=12, step=20, name="hair")
    geo.rotate_about(hair, c, (40, 0, 0))
    geo.rotate_about(hair, c, (0, -28, 0))
    hp.append(to_head(hair))
    # small round bun at the back (silhouette from the chase camera)
    hp.append(geo.sphere(hr * 0.36, c + Vector((0.0, -hr * 1.0, -hr * 0.02)), "hair", segs=8, rings=6,
                         name="bun"))

    # helmet: smooth purple half-dome on top, tipped back, ONE white front-to-back stripe
    HR = hr * 1.09
    hc = c + Vector((0, -hr * 0.02, hr * 0.03))
    cover = 66
    helm = to_head(shell_cap(hc, HR, cover, "brand", lip=0.07, segs=14, step=17, name="helmet"))
    stripe = geo.torus(HR * 0.998, 0.075, (0, 0, 0), "plain.white", segs=8, rsegs=3, rscale=(0.2, 1.0),
                       arc=(math.radians(90 - cover + 3), math.radians(90 + cover - 3)), name="stripe")
    stripe.data.transform(geo.to_matrix(hc, (90, 0, 90)))
    to_head(stripe)
    geo.rotate_about([helm, stripe], hc, (20, 0, 0))
    hp += [helm, stripe]
    return hp, c


@model("rider", "characters", parts=["Torso", "Head", "ArmL", "ArmR"],
       dims={"z": (1.35, 1.6)}, budget=2500)
def build_rider():
    """Chonky chibi delivery rider (GoGo-style): huge round head (~55% of the
    height) with a big-eyed face, one smooth hair cap with a side-swept fringe and
    a round bun, smooth purple half-dome helmet with one white stripe; stubby
    round purple jacket with a white collar, stubby arms with round mitten hands,
    short folded navy legs and round white shoes."""
    mats.set_color("tint2", "#2E3A5C")  # dark navy trousers by default
    seat = Vector(spec.SEAT)
    grip = Vector(spec.GRIP) - seat
    floor = spec.FLOOR_Z - seat.z
    LEAN = -8.0  # torso leans forward (rotation about X)

    # --- torso: stubby round jacket over navy hips, simple white collar
    t = [bean_torso((0, 0.0, -0.04), 0.42, 0.52, 0.42, "brand", "tint2", segs=12),
         geo.torus(0.135, 0.05, (0, 0.0, 0.37), "plain.white", segs=10, rsegs=4, rscale=(1.1, 0.9),
                   name="collar")]
    geo.rotate_about(t, (0, 0, 0), (LEAN, 0, 0))
    for s in (-1, 1):  # short stumpy legs folded forward onto the floorboard
        hip = Vector((s * 0.125, 0.05, 0.08))
        knee = Vector((s * 0.14, 0.23, 0.07))
        ankle = Vector((s * 0.145, 0.28, floor + 0.13))
        t.append(geo.limb(hip, knee, 0.125, "tint2", r1=0.12, segs=8, rings=5, name="thigh"))
        t.append(geo.limb(knee, ankle, 0.118, "tint2", r1=0.105, segs=8, rings=5, name="shin"))
        t.append(stubby_shoe(ankle + Vector((0, 0.0, -0.055))))
    torso = util.part(t, "Torso", (0, 0, 0))

    # --- head (origin at the neck): huge round head, face, hair cap + bun, helmet
    neck_rot = geo.to_matrix((0, 0, 0), (LEAN, 0, 0))
    neck = neck_rot @ Vector((0, 0.0, 0.38))
    hp, c = rider_head(neck)
    geo.rotate_about(hp, neck, (6, 0, 0))  # chin up a little so the face reads from the high game camera
    head_o = util.part(hp, "Head", neck)

    # --- stubby arms: one fat sleeve straight to a round mitten hand on the grip
    arms = []
    for s, nm in ((-1, "ArmL"), (1, "ArmR")):
        sh = neck_rot @ Vector((s * 0.215, 0.0, 0.29))
        hand = Vector((s * grip.x, grip.y - 0.01, grip.z + 0.03))
        wrist = hand + (sh - hand).normalized() * 0.07
        a = [geo.limb(sh, wrist, 0.095, "brand", r1=0.085, segs=8, rings=6, name="sleeve"),
             geo.sphere(0.092, hand, "skin", scale=(1.0, 1.08, 0.95), segs=8, rings=6, name="hand")]
        arms.append(util.part(a, nm, sh))
    return [torso, head_o] + arms


# --------------------------------------------------------------------------
# Pedestrians (standing)
# --------------------------------------------------------------------------
PED = {
    # leg, torso_h, head r, width, hair, shirt, pants, hair colour, skin
    "a": (0.30, 0.34, 0.29, 0.42, "sides", "#F28C8C", "#43577F", "#6B4330", "#F1C29C"),   # casual, cap + sling bag
    "b": (0.30, 0.35, 0.29, 0.44, "short", "#6EC6E8", "#F2E2B8", "#E2B65C", "#F8D2B6"),   # tourist
    "c": (0.22, 0.25, 0.265, 0.34, "pigtails", "#F7C948", "#E86F8E", "#3B2A22", "#E8B48C"),  # kid
    "d": (0.28, 0.35, 0.28, 0.44, "sides", "#9DB8A0", "#6B5A4A", "#DADADA", "#F1C29C"),    # grandpa
    "e": (0.33, 0.34, 0.28, 0.40, "cloud", "#F7A6C1", "#2C3E66", "#2B1D14", "#8D5A3B"),    # fashionable
}


def _hat_rot(parts, c, deg):
    geo.rotate_about(parts, c, (deg, 0, 0))
    return parts


def build_pedestrian(variant):
    leg, torso_h, hr, w, hair, shirt, pants, hairc, skinc = PED[variant]
    mats.set_color("tint", shirt)
    mats.set_color("tint2", pants)
    mats.set_color("hair", hairc)
    mats.set_color("skin", skinc)
    kid = variant == "c"
    hip_z = leg
    hunch = 0.05 if variant == "d" else 0.0

    # ---------------- body
    body = [bean_torso((0, 0, hip_z - 0.07), torso_h + 0.07, w, w * 0.8, "tint", "tint2")]
    neck = Vector((0, hunch, hip_z + torso_h - 0.01))
    if variant == "a":
        # crossbody sling bag: strap over the chest + bag on the hip (top visible from above)
        strap = geo.torus(w * 0.53, 0.018, (0, 0, 0), "plain.dark", segs=14, rsegs=4, scale=(1.0, 0.82, 1.0),
                          name="strap")
        strap.data.transform(geo.to_matrix((0, 0, hip_z + torso_h * 0.5), (0, 52, 0)))
        body.append(strap)
        body.append(geo.box((0.1, 0.24, 0.17), (-w * 0.52, 0.04, hip_z + 0.04), "plain.canvas", bevel=0.04, seg=2,
                            name="bag"))
        body.append(geo.box((0.11, 0.25, 0.07), (-w * 0.52, 0.04, hip_z + 0.11), "plain.dark", bevel=0.03, seg=2,
                            name="flap"))
    if variant == "b":
        # big backpack (teal, bright yellow pocket on top: readable from above) + camera
        bz = hip_z + torso_h * 0.52
        body.append(geo.blob((w * 0.78, 0.22, torso_h * 0.9), (0, -w * 0.4 - 0.08, bz), "plain.teal", p=3.2,
                             segs=14, rings=8, name="pack"))
        body.append(geo.blob((w * 0.5, 0.1, torso_h * 0.36), (0, -w * 0.4 - 0.2, bz - torso_h * 0.15),
                             "plain.yellow", p=3.0, segs=10, rings=5, name="pocket"))
        body.append(geo.blob((w * 0.66, 0.16, 0.09), (0, -w * 0.4 - 0.1, bz + torso_h * 0.45), "plain.yellow",
                             p=3.0, segs=10, rings=5, name="packtop"))
        for s in (-1, 1):
            body.append(geo.box((0.05, 0.04, torso_h * 0.7), (s * w * 0.26, w * 0.37, hip_z + torso_h * 0.55),
                                "plain.teal", rot=(-12, 0, 0), bevel=0.012, name="strap"))
        body.append(geo.box((0.14, 0.08, 0.1), (0.03, w * 0.41 + 0.02, hip_z + torso_h * 0.4),
                            "plain.dark", bevel=0.02, name="camera"))
        body.append(geo.cyl(0.038, 0.05, (0.03, w * 0.41 + 0.08, hip_z + torso_h * 0.4), "glass",
                            rot=(90, 0, 0), segs=8, name="lens"))
    if kid:
        # skirt flare
        body.append(geo.cyl(w * 0.6, 0.13, (0, 0, hip_z - 0.0), "tint2", r2=w * 0.47, segs=14, bevel=0.02,
                            name="skirt"))
        body.append(geo.sphere(0.045, (0, w * 0.4, hip_z + torso_h * 0.75), "plain.white", segs=6, rings=4,
                               name="button"))
    if variant == "d":
        # cardigan: buttons + pockets, slight hunch
        for i in range(3):
            body.append(geo.sphere(0.024, (0, w * 0.41, hip_z + 0.07 + i * 0.09), "plain.wood", segs=6, rings=3,
                                   name="button"))
        for s in (-1, 1):
            body.append(geo.box((0.12, 0.03, 0.1), (s * 0.11, w * 0.38, hip_z + 0.02), "tint", bevel=0.015,
                                name="pocket"))
        geo.deform(body, lambda v: Vector((v.x, v.y + max(0.0, v.z - hip_z) * 0.14, v.z)))
    if variant == "e":
        # long coat flare below the hips + oversized tote on the shoulder
        body.append(geo.cyl(w * 0.54, 0.2, (0, 0, hip_z - 0.06), "tint", r2=w * 0.49, segs=14, bevel=0.02,
                            name="coat"))
        tote = [geo.box((0.07, 0.34, 0.34), (0, 0, 0), "plain.yellow", bevel=0.03, seg=2, taper=(1.0, 0.86),
                        name="tote")]
        for k in (-1, 1):
            tote.append(geo.torus(0.1, 0.016, (k * 0.028, 0, 0.16), "plain.yellow", rot=(90, 0, 90),
                                  arc=(0, math.pi), segs=8, rsegs=3, name="handle"))
        geo.rotate_about(tote, (0, 0, 0), (0, 14, 0))
        geo.move(tote, (w * 0.62, -0.06, hip_z + 0.0))
        body += tote
        # gold necklace
        body.append(geo.torus(0.11, 0.012, (0, 0.02, hip_z + torso_h - 0.04), "plain.gold", rot=(-14, 0, 0),
                              segs=12, rsegs=3, name="necklace"))
    body_o = util.part(body, "Body", (0, 0, 0))

    # ---------------- head
    face_kw = {}
    if variant == "d":
        face_kw = dict(eyes="happy", glasses="round")
    elif variant == "e":
        face_kw = dict(glasses="sun")
    elif kid:
        face_kw = dict(mouth="open")
    hair_mat = "hair"
    if variant == "d":  # grandpa is always silver-haired (not the per-instance hair colour)
        hair_mat = "plain.silver"
        mats.get(hair_mat, "#E6E4EA")
    hp, c = head(neck, hr, hair=hair, hair_mat=hair_mat, fringe_on=variant not in ("a", "b", "d"), **face_kw)
    if variant == "a":
        # baseball cap (tint2 crown, white button + brim), worn slightly tilted
        cap = [geo.lathe([(0.0, hr * 1.14), (hr * 0.6, hr * 1.1), (hr * 0.93, hr * 0.84), (hr * 1.07, hr * 0.48),
                          (hr * 1.08, hr * 0.38), (0.0, hr * 0.38)], c, "tint2", segs=14, shade="smooth", name="cap"),
               geo.sphere(hr * 0.12, c + Vector((0, 0, hr * 1.14)), "plain.white", segs=6, rings=4, name="capbtn"),
               geo.blob((hr * 1.25, hr * 0.8, hr * 0.09), c + Vector((0, hr * 1.18, hr * 0.42)), "plain.white",
                        p=2.4, segs=12, rings=5, rot=(-12, 0, 0), name="brim")]
        hp += _hat_rot(cap, c, 10)
    if variant == "b":
        # bucket hat with a red band
        hat = [geo.lathe([(0.0, hr * 1.18), (hr * 0.70, hr * 1.15), (hr * 0.97, hr * 0.85), (hr * 1.04, hr * 0.42),
                          (hr * 1.55, hr * 0.18), (hr * 1.58, hr * 0.1), (hr * 0.9, hr * 0.28), (0.0, hr * 0.38)],
                         c, "plain.canvas", segs=14, name="hat"),
               geo.cyl(hr * 1.02, hr * 0.17, c + Vector((0, 0, hr * 0.57)), "plain.red", r2=hr * 0.99, segs=14,
                       name="hatband")]
        hp += _hat_rot(hat, c, 12)
    if variant == "d":
        # flat cap (tweed) + moustache
        cap = [geo.blob((hr * 2.25, hr * 2.35, hr * 0.62), c + Vector((0, hr * 0.12, hr * 0.78)), "plain.wooddark",
                        p=2.6, pz=2.2, segs=14, rings=8, name="flatcap"),
               geo.blob((hr * 1.7, hr * 0.85, hr * 0.12), c + Vector((0, hr * 1.02, hr * 0.62)), "plain.wooddark",
                        p=2.4, segs=12, rings=4, name="peak"),
               geo.sphere(hr * 0.1, c + Vector((0, hr * 0.1, hr * 1.09)), "plain.wood", segs=6, rings=3,
                          name="capbtn")]
        hp += _hat_rot(cap, c, -6)
        for s in (-1, 1):
            m = _surf(c, hr, s * 0.14, -0.27, -0.005)
            hp.append(geo.sphere(hr * 0.16, m, hair_mat, rot=(0, 0, -s * 20), scale=(1.4, 0.55, 0.62), segs=6, rings=4,
                                 name="tache"))
        hp.append(geo.sphere(hr * 0.13, _surf(c, hr, 0, -0.18, 0.0), "skin", segs=8, rings=5, name="nose"))
    if variant == "e":
        for s in (-1, 1):  # gold hoop earrings
            hp.append(geo.torus(hr * 0.13, hr * 0.03, c + Vector((s * hr * 1.06, -hr * 0.02, -hr * 0.42)),
                                "plain.gold", rot=(0, 90, 0), segs=8, rsegs=3, name="hoop"))
    head_o = util.part(hp, "Head", neck)

    # ---------------- limbs
    out = [body_o, head_o]
    arm_r = 0.065 if not kid else 0.058
    for s, nm in ((-1, "ArmL"), (1, "ArmR")):
        sh = Vector((s * (w / 2 - 0.03), hunch * 0.6, hip_z + torso_h * 0.78))
        hand = sh + Vector((s * 0.075, 0.02, -torso_h * 0.74))
        sleeve = 1.0 if variant in ("d", "e") else 0.55
        if variant == "d":  # hands clasped a little forward
            hand = sh + Vector((s * 0.04, 0.09, -torso_h * 0.7))
        out.append(util.part(arm(sh, hand, arm_r, "tint", sleeve_frac=sleeve), nm, sh))
    shoe_mat = {"a": "plain.white", "b": "plain.dark", "c": "plain.red", "d": "plain.wooddark", "e": "plain.white"}
    sole = {}
    for s, nm in ((-1, "LegL"), (1, "LegR")):
        hip = Vector((s * w * 0.21, 0, hip_z))
        ankle = Vector((s * w * 0.22, 0, 0.075))
        lr = 0.08 if not kid else 0.068
        if variant == "b":  # shorts: tint2 thigh, bare shins
            knee = hip.lerp(ankle, 0.45)
            lg = [geo.limb(hip, knee, lr * 1.12, "tint2", r1=lr * 1.05, name="shorts"),
                  geo.limb(knee, ankle, lr * 0.8, "skin", r1=lr * 0.72, name="shin")]
        elif kid:
            lg = [geo.limb(hip, ankle, lr, "skin", r1=lr * 0.85, name="leg")]
        else:
            lg = [geo.limb(hip, ankle, lr, "tint2", r1=lr * 0.85, name="leg")]
        lg += shoe(ankle + Vector((0, 0.0, -0.03)), 0.085 if not kid else 0.075, shoe_mat[variant],
                   sole=sole.get(variant))
        out.append(util.part(lg, nm, hip))
    return out


for _v, _h in (("a", (1.15, 1.4)), ("b", (1.15, 1.45)), ("c", (0.85, 1.12)), ("d", (1.1, 1.4)),
               ("e", (1.15, 1.45))):
    model(f"pedestrian_{_v}", "characters", parts=["Body", "Head", "ArmL", "ArmR", "LegL", "LegR"],
          dims={"z": _h}, budget=4000)((lambda v: (lambda: build_pedestrian(v)))(_v))


# --------------------------------------------------------------------------
# Chef (restaurant staff waving at the door): pedestrian part contract
# --------------------------------------------------------------------------
@model("chef", "characters", parts=["Body", "Head", "ArmL", "ArmR", "LegL", "LegR"],
       dims={"z": (1.5, 1.8)}, budget=4500)
def build_chef():
    mats.set_color("skin", "#F1C29C")
    mats.set_color("hair", "#4A3226")
    W = "plain.chefwhite"
    leg, torso_h, hr, w = 0.30, 0.36, 0.29, 0.50
    hip_z = leg

    # ---------------- body: round double-breasted jacket, red neckerchief, apron
    body = [bean_torso((0, 0, hip_z - 0.07), torso_h + 0.07, w, w * 0.84, W, "plain.dark")]
    # jacket skirt below the belt line (white over the trousers)
    body.append(geo.cyl(w * 0.5, 0.12, (0, 0, hip_z + 0.0), W, r2=w * 0.49, segs=14, bevel=0.02, name="jacketskirt"))
    # apron: slightly curved front panel, waist tie
    ap = geo.blob((w * 0.7, 0.06, 0.34), (0, w * 0.4, hip_z + 0.04), W, p=4, segs=10, rings=6, name="apron")
    geo.deform(ap, lambda v: Vector((v.x, v.y - (v.x / (w * 0.4)) ** 2 * 0.05, v.z)))
    body.append(ap)
    # double row of buttons
    for s in (-1, 1):
        for i in range(3):
            body.append(geo.sphere(0.022, (s * 0.075, w * 0.415 - i * 0.004, hip_z + 0.17 + i * 0.075), "plain.dark",
                                   segs=6, rings=3, name="button"))
    # red neckerchief: collar ring + knot + little tails (pops from above)
    nz = hip_z + torso_h - 0.03
    body.append(geo.torus(0.13, 0.04, (0, 0.0, nz), "plain.red", segs=12, rsegs=4, name="kerchief"))
    body.append(geo.sphere(0.05, (0, 0.14, nz - 0.03), "plain.red", segs=8, rings=5, name="knot"))
    for s in (-1, 1):
        body.append(geo.blob((0.06, 0.03, 0.11), (s * 0.035, 0.155, nz - 0.1), "plain.red", p=2.6,
                             rot=(0, s * 18, 0), segs=6, rings=4, name="kerchieftail"))
    body_o = util.part(body, "Body", (0, 0, 0))

    # ---------------- head: big moustache + sideburns + tall puffy toque
    neck = Vector((0, 0, hip_z + torso_h - 0.01))
    hp, c = head(neck, hr, hair="sides", eyes="happy", mouth="smile")
    for s in (-1, 1):
        m = _surf(c, hr, s * 0.17, -0.25, -0.01)
        hp.append(geo.sphere(hr * 0.19, m, "hair", rot=(0, 0, -s * 25), scale=(1.5, 0.6, 0.6), segs=8, rings=4,
                             name="tache"))
        tip = _surf(c, hr, s * 0.38, -0.2, -0.015)
        hp.append(geo.sphere(hr * 0.09, tip, "hair", segs=6, rings=3, name="tachecurl"))
    hp.append(geo.sphere(hr * 0.14, _surf(c, hr, 0, -0.16, 0.0), "skin", segs=8, rings=5, name="nose"))
    # toque: pleated band + big mushroom puff on top
    n0 = len(hp)
    band_z = c.z + hr * 0.82
    hp.append(geo.cyl(hr * 0.93, hr * 0.56, (c.x, c.y - 0.02, band_z), W, r2=hr * 1.02, segs=14, bevel=0.012,
                      name="toqueband"))
    for i in range(6):  # pleats as soft vertical ridges
        a = math.tau * i / 6 + 0.26
        hp.append(geo.capsule(hr * 0.09, hr * 0.56, (c.x + math.cos(a) * hr * 0.97, c.y - 0.02 + math.sin(a) * hr * 0.97,
                                                     band_z), W, segs=5, rings=3, name="pleat"))
    puff_c = Vector((c.x, c.y - 0.04, band_z + hr * 0.78))
    hp.append(geo.blob((hr * 2.45, hr * 2.35, hr * 1.35), puff_c, W, p=2.3, segs=14, rings=8, name="puff"))
    for i in range(5):  # cloud bumps around the crown
        a = math.tau * i / 5 + 0.3
        hp.append(geo.sphere(hr * 0.46, puff_c + Vector((math.cos(a) * hr * 0.72, math.sin(a) * hr * 0.72, hr * 0.32)),
                             W, segs=7, rings=4, name="puffbump"))
    geo.rotate_about(hp[n0:], c, (-8, 0, 0))
    head_o = util.part(hp, "Head", neck)

    # ---------------- limbs (rest pose; game waves ArmR)
    out = [body_o, head_o]
    for s, nm in ((-1, "ArmL"), (1, "ArmR")):
        sh = Vector((s * (w / 2 - 0.03), 0.0, hip_z + torso_h * 0.78))
        hand = sh + Vector((s * 0.08, 0.03, -torso_h * 0.72))
        a = arm(sh, hand, 0.072, W, sleeve_frac=0.62)
        # rolled-up cuff
        cuff = sh.lerp(hand, 0.62)
        a.append(geo.torus(0.07, 0.025, cuff, W, rot=(0, 0, 0), segs=10, rsegs=4, name="cuff"))
        out.append(util.part(a, nm, sh))
    for s, nm in ((-1, "LegL"), (1, "LegR")):
        hip = Vector((s * w * 0.21, 0, hip_z))
        ankle = Vector((s * w * 0.22, 0, 0.075))
        lg = [geo.limb(hip, ankle, 0.085, "plain.dark", r1=0.075, name="leg")]
        lg += shoe(ankle + Vector((0, 0.0, -0.03)), 0.088, "plain.dark", sole="plain.white")
        out.append(util.part(lg, nm, hip))
    return out

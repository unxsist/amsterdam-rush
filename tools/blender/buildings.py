"""Canal houses, gables, annex, restaurant/hub fronts, bridge pieces, houseboats."""
import math

from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

FLOOR = 2.6
W = 4.0          # house footprint
HALF = W / 2


# --------------------------------------------------------------------------
# modular facade parts (front-facing: wall plane at y = yf, facing +Y)
# --------------------------------------------------------------------------
def window(x, z0, w, h, yf, glass="window", trim="plain.white", t=0.13, bars=True, sill=True,
           out=0.15, transom=0.64, arch=False, shutters=None, flowers=False):
    """Recessed window: a chunky rounded frame swept around the opening (deep
    reveal), glass set back near the wall plane, soft sash bars, a fat rounded
    sill (reads from above), optional arched lintel + keystone, louvred shutters
    (material) and a flower box. z0 = bottom of glass."""
    p = []
    zc = z0 + h / 2
    p.append(geo.frame_ring(x, zc, w, h, yf, t=t, d=out, r=min(0.055, t * 0.42), seg=1, mat=trim, name="wframe"))
    gy = yf + 0.012
    p.append(geo.box((w + 0.04, 0.02, h + 0.04), (x, gy, zc), glass, skip=("-y",), name="wglass"))
    if bars:
        by = gy + 0.03
        p.append(geo.box((0.055, 0.05, h), (x, by, zc), trim, skip=("-y",), name="wbar"))
        p.append(geo.box((w, 0.05, 0.055), (x, by, z0 + h * transom), trim, skip=("-y",), name="wbar"))
    if sill:
        sd = out + 0.13
        p.append(geo.box((w + 2 * t + 0.14, sd, 0.11), (x, yf + sd / 2 - 0.01, z0 - t + 0.02), trim, bevel=0.04,
                         seg=2, bevel_edges="vis", skip=("-y",), name="wsill"))
    if arch:
        ld = out + 0.06
        p.append(geo.box((w + 2 * t + 0.12, ld, 0.17), (x, yf + ld / 2 - 0.01, z0 + h + t + 0.06), trim, bevel=0.045,
                         seg=2, bevel_edges="vis", skip=("-y",), name="wlintel"))
        p.append(geo.box((0.2, ld + 0.05, 0.26), (x, yf + (ld + 0.05) / 2, z0 + h + t + 0.08), trim, bevel=0.035,
                         taper=(1.3, 1.0), skip=("-y",), name="keystone"))
    if shutters:
        sw = w / 2 + t * 0.5
        for s in (-1, 1):
            sx = x + s * (w / 2 + t + sw / 2 + 0.02)
            p.append(geo.box((sw, 0.08, h + 2 * t), (sx, yf + 0.04, zc), shutters, bevel=0.03, seg=1, skip=("-y",),
                             name="shutter"))
            for k in range(3):
                p.append(geo.box((sw * 0.66, 0.05, 0.07), (sx, yf + 0.085, zc - h * 0.3 + k * h * 0.3), shutters,
                                 skip=("-y",), name="louvre"))
    if flowers:
        p += flower_box(x, z0 - t + 0.04, w + 2 * t + 0.1, yf + 0.06)
    return p


FLOWER_COLS = ("plain.red", "plain.white", "plain.gold", "plain.pink", "plain.red", "plain.purple")


def flower_box(x, ztop, w, yf, box="tint2", seed=0):
    """Window flower box under a sill: a fat rounded painted box, a soft
    rounded hedge with a couple of lumps spilling over the front and little
    rounded flower heads (red/white/gold/pink/purple)."""
    import random
    rnd = random.Random(seed + int(x * 10) + int(ztop * 7))
    yc = yf + 0.17
    p = [geo.box((w, 0.34, 0.26), (x, yc, ztop - 0.17), box, bevel=0.06, seg=2, bevel_edges="vis", name="fbox")]
    p.append(geo.blob((w - 0.06, 0.32, 0.24), (x, yc, ztop), "leaf", p=3.0, segs=10, rings=5, name="fhedge"))
    k = 1 if rnd.random() < 0.5 else -1  # a trailing lump over the front edge
    p.append(geo.blob((0.26, 0.18, 0.22), (x + k * w * 0.28, yc + 0.16, ztop - 0.1), "leaf", p=2.6, segs=6, rings=4,
                      name="ftrail"))
    n = max(3, int(round(w / 0.3)))
    off = rnd.randrange(6)
    for i in range(n):
        dx = -w / 2 + 0.13 + i * (w - 0.26) / (n - 1)
        fz = ztop + 0.11 + 0.03 * ((i + seed) % 2)
        fy = yc + rnd.uniform(-0.07, 0.07)
        p.append(geo.blob((0.13, 0.13, 0.1), (x + dx, fy, fz), FLOWER_COLS[(i + off) % 6], p=2.8,
                          rot=(0, 0, 45), segs=5, rings=3, name="flower"))
    return p


def mini_balcony(x, z, w, yf, rail="plain.dark", seed=0):
    """Small stone balcony slab with an iron railing and two potted blocky shrubs
    (one with flowers). z = slab top."""
    p = [geo.box((w, 0.55, 0.12), (x, yf + 0.27, z - 0.06), "plain.stone", bevel=0.03, name="mbslab"),
         geo.box((w - 0.1, 0.4, 0.1), (x, yf + 0.2, z - 0.16), "plain.stone", taper=(0.8, 0.7), name="mbcorbel")]
    p.append(geo.box((w, 0.05, 0.05), (x, yf + 0.52, z + 0.58), rail, name="mbrail"))
    for s in (-1, 1):
        p.append(geo.box((0.05, 0.52, 0.05), (x + s * (w / 2 - 0.025), yf + 0.27, z + 0.58), rail, name="mbrail"))
    nb = max(4, int(w / 0.2))
    for i in range(nb + 1):
        p.append(geo.box((0.03, 0.03, 0.56), (x - w / 2 + 0.03 + i * (w - 0.06) / nb, yf + 0.52, z + 0.29), rail,
                         name="mbbal"))
    for k, s in enumerate((-1, 1)):
        px = x + s * (w / 2 - 0.22)
        p.append(geo.cyl(0.12, 0.22, (px, yf + 0.27, z + 0.11), "plain.terracotta", r2=0.15, segs=8, name="mbpot"))
        p.append(geo.blob((0.34, 0.34, 0.32), (px, yf + 0.27, z + 0.38), "leaf", p=3.4, rot=(0, 0, 30 * k), segs=8,
                          rings=5, name="mbshrub"))
        if k == (seed % 2):
            for j in range(3):
                a = j * 2.1 + 0.4
                p.append(geo.box((0.09, 0.09, 0.07), (px + math.cos(a) * 0.1, yf + 0.27 + math.sin(a) * 0.1,
                                                      z + 0.53), FLOWER_COLS[j + seed % 3], rot=(0, 0, 45),
                                 name="mbflower"))
    return p


def small_window(x, z0, w, h, yf, glass="window", trim="plain.white"):
    return window(x, z0, w, h, yf, glass, trim, t=0.09, bars=False, sill=False, out=0.09)


def arch_path(x, w, h, z0=0.0, n=8):
    """Door opening outline: straight jambs + half-round top (CCW)."""
    return [(x - w / 2, z0), (x + w / 2, z0)] + geo.arc_pts(x, h, w / 2, 0, 180, n)[:]


def door(x, w, h, yf, mat="tint2", trim="plain.white", steps=3, transom=True, knob="plain.gold", railing=True,
         plant=False):
    """Front door: chunky rounded arched frame (fan light in the arch) around
    a recessed panelled door, and an Amsterdam stoop (rounded stone steps +
    little iron railings) sticking out onto the pavement."""
    p = []
    t = 0.14
    if transom:
        path = arch_path(x, w, h + 0.06, t)
    else:
        path = geo.rrect_pts(x, (h + t) / 2, w, h - t)
    p.append(geo.sweep2d(path, geo.round_profile(t, 0.17, 0.06, 2, -0.02), trim, True, loc=(0, yf, 0),
                         name="dframe"))
    p.append(geo.box((w + 0.04, 0.04, h + 0.02), (x, yf + 0.02, h / 2), mat, skip=("-y",), name="door"))
    for zz in (h * 0.28, h * 0.7):
        p.append(geo.box((w * 0.62, 0.05, h * 0.3), (x, yf + 0.05, zz), mat, bevel=0.025, seg=1, skip=("-y",),
                         name="dpanel"))
    p.append(geo.sphere(0.05, (x + w * 0.32, yf + 0.1, h * 0.5), knob, segs=6, rings=4, name="knob"))
    p.append(geo.box((0.18, 0.04, 0.06), (x, yf + 0.07, h * 0.52), knob, name="mailslot"))
    if transom:
        # half-round fan light with soft spokes
        fan = geo.prism([(0, 0)] + geo.arc_pts(0, 0, w / 2 + 0.01, 0, 180, 8), 0.03, (x, yf + 0.015, h + 0.06),
                        "window", plane="xz", name="fan")
        p.append(fan)
        for a in (45, 90, 135):
            p.append(geo.box((0.04, 0.04, w / 2), (x + math.cos(math.radians(a)) * w / 4, yf + 0.04,
                                                  h + 0.06 + math.sin(math.radians(a)) * w / 4), trim,
                             rot=(0, 90 - a, 0), name="spoke"))
        p.append(geo.box((w + 0.04, 0.08, 0.09), (x, yf + 0.04, h + 0.04), trim, bevel=0.025, name="dtrbar"))
    # stoop: rounded steps getting narrower going up, plus railings
    depth = 0.3
    for i in range(steps):
        sw = w + 0.55 - i * 0.12
        d = depth * (steps - i)
        p.append(geo.box((sw, d + 0.02, 0.17), (x, yf + d / 2, 0.08 + i * 0.16), "plain.stone", bevel=0.045, seg=2,
                         bevel_edges="vis", skip=("-y",), name="step"))
    if railing and steps >= 2:
        for s in (-1, 1):
            rx = x + s * (w / 2 + 0.22)
            top = steps * 0.16
            p.append(geo.tube((rx, yf + depth * steps - 0.05, 0.0), (rx, yf + depth * steps - 0.05, 0.75), 0.028,
                              "plain.dark", segs=6))
            p.append(geo.tube((rx, yf + depth * steps - 0.05, 0.75), (rx, yf + 0.05, top + 0.75), 0.028,
                              "plain.dark", segs=6))
            p.append(geo.sphere(0.055, (rx, yf + depth * steps - 0.05, 0.79), "plain.dark", segs=6, rings=4,
                                name="finial"))
    if plant:
        px = x + plant * (w / 2 + 0.55)
        p.append(geo.cyl(0.2, 0.36, (px, yf + 0.3, 0.18), "plain.stone", r2=0.24, segs=10, bevel=0.04, seg=1,
                         name="pot"))
        p.append(geo.blob((0.6, 0.6, 0.62), (px, yf + 0.3, 0.62), "leaf", p=2.6, segs=10, rings=6, name="shrub"))
    return p


def side_window(s, xface, y, z0, w, h, **kw):
    """Window on a wall facing +X (s=1) or -X (s=-1) at x=xface, centred at y."""
    win = window(-s * y, z0, w, h, 0.0, **kw)
    geo.rotate_about(win, (0, 0, 0), (0, 0, -90 * s))
    geo.move(win, (xface, 0, 0))
    return win


def facade_back(parts):
    """Rotate parts built on the front (+Y) to the back (-Y)."""
    geo.rotate_about(parts, (0, 0, 0), (0, 0, 180))
    return parts


def clamp_z(o, top):
    geo.deform(o, lambda v: Vector((v.x, v.y, max(0.0, min(top, v.z)))))
    return o


def clamp_x(o, half=2.0):
    """Keep a building exactly inside its 4 m slot (row houses touch)."""
    geo.deform(o, lambda v: Vector((max(-half, min(half, v.x)), v.y, v.z)))
    return o


# --------------------------------------------------------------------------
# house bodies
# --------------------------------------------------------------------------
HOUSE_COLORS = {2: "#F2A385", 3: "#9CCB9E", 4: "#F6CF6B"}


def house_body(floors):
    H = floors * FLOOR
    mats.set_color("tint", HOUSE_COLORS[floors])
    mats.set_color("tint2", {2: "#3F7D8C", 3: "#B8483F", 4: "#2F5A87"}[floors])
    yf = HALF
    wall = geo.box((W, W, H), (0, 0, H / 2), "tint", bevel=0.16, seg=2, bevel_edges="z", skip=("-z",), name="wall")
    p = []
    # rounded stone plinth + soft floor bands + a fat rounded cornice on corbels
    p.append(geo.box((W - 0.04, 0.16, 0.58), (0, yf + 0.04, 0.29), "plain.stone", bevel=0.06, seg=2,
                     skip=("-y", "-z"), name="plinth"))
    for k in range(1, floors):
        p.append(geo.box((W - 0.06, 0.13, 0.14), (0, yf + 0.05, k * FLOOR + 0.02), "plain.white", bevel=0.05, seg=2,
                         bevel_edges="vis", skip=("-y",), name="band"))
    p.append(geo.box((W - 0.02, 0.32, 0.28), (0, yf + 0.13, H - 0.14), "plain.white", bevel=0.09, seg=3,
                     skip=("-y",), name="cornice"))
    p.append(geo.box((W - 0.12, 0.16, 0.14), (0, yf + 0.06, H - 0.34), "plain.white", bevel=0.05, seg=2,
                     skip=("-y",), name="cornice2"))
    for i in range(4):
        p.append(geo.box((0.13, 0.2, 0.15), (-1.5 + i * 1.0, yf + 0.1, H - 0.48), "plain.white", bevel=0.04,
                         seg=1, bevel_edges="vis", taper=(1.0, 1.25), skip=("-y",), name="corbel"))
    # side pilasters (corner trims, soft white verticals from the street)
    for s in (-1, 1):
        p.append(geo.box((0.2, 0.11, H - 0.95), (s * (HALF - 0.17), yf + 0.04, 0.58 + (H - 0.98) / 2),
                         "plain.white", bevel=0.045, seg=2, skip=("-y",), name="pilaster"))
    # ground floor: door + stoop + big window (door side alternates per variant)
    ds = -1 if floors != 3 else 1
    p += door(ds * 0.95, 0.95, 2.05, yf, plant=(-1 if floors == 4 else 0) * ds or False)
    p += window(-ds * 0.8, 0.85, 1.3, 1.45, yf, out=0.08, flowers=floors == 2)
    # upper floors
    for k in range(1, floors):
        z0 = k * FLOOR + 0.6
        top = k == floors - 1
        h = 1.25 if top and floors > 2 else 1.5
        if floors == 3:
            for x in (-1.22, 0.0, 1.22):
                p += window(x, z0, 0.7, h, yf, transom=0.62, flowers=(k == 1 and x != 0.0) or (k == 2 and x != 0.0),
                            arch=(k == 2), sill=not (k == 2 and x == 0.0))
                if k == 2 and x == 0.0:
                    p += mini_balcony(0.0, z0 - 0.2, 1.15, yf, seed=floors)
        elif floors == 2:
            for x in (-0.95, 0.95):
                p += window(x, z0, 0.78, h, yf, arch=True, shutters="tint2", flowers=True)
        else:
            for x in (-0.9, 0.9):
                p += window(x, z0, 0.95, h, yf, arch=(k == 1), flowers=(k == 2 or (k == 3 and x > 0)))
            if k == 1:
                # little French balcony: iron railing across both windows (reads from above)
                bz = z0 - 0.15
                p.append(geo.box((3.2, 0.42, 0.1), (0, yf + 0.2, bz), "plain.stone", bevel=0.03, name="balcony"))
                p.append(geo.box((3.2, 0.05, 0.05), (0, yf + 0.38, bz + 0.62), "plain.dark", name="brail"))
                for i in range(7):
                    p.append(geo.box((0.04, 0.04, 0.6), (-1.55 + i * 3.1 / 6, yf + 0.38, bz + 0.33), "plain.dark",
                                     skip=("-z", "+z"), name="baluster"))
                for s in (-1, 1):
                    p.append(geo.box((0.04, 0.4, 0.05), (s * 1.6, yf + 0.2, bz + 0.62), "plain.dark", name="brail"))
                    p.append(geo.cyl(0.13, 0.24, (s * 1.3, yf + 0.2, bz + 0.17), "plain.terracotta", r2=0.16,
                                     segs=8, name="bpot"))
                    p.append(geo.blob((0.42, 0.4, 0.38), (s * 1.3, yf + 0.2, bz + 0.45), "leaf", p=2.8,
                                      rot=(0, 0, 25 * s), segs=8, rings=4, name="bplant"))
                    for j in range(2):
                        p.append(geo.box((0.1, 0.1, 0.08), (s * 1.3 + 0.1 - j * 0.18, yf + 0.3 - j * 0.1,
                                                            bz + 0.64), ("plain.red", "plain.pink")[j],
                                         rot=(0, 0, 45), name="bflower"))
    # back: one small window per floor + back door
    back = []
    for k in range(floors):
        if k == 0:
            back += [geo.box((0.9, 0.06, 2.0), (0.9, yf + 0.03, 1.0), "tint2", skip=("-y",), name="bdoor")]
            back += small_window(-0.8, 0.9, 0.8, 1.0, yf)
        else:
            back += small_window(0.0 if k % 2 else 0.6, k * FLOOR + 0.8, 0.8, 1.1, yf)
    p += facade_back(back)
    geo.ao_wall(wall, p, faces=(("y", 1), ("y", -1)))
    return clamp_z(clamp_x(util.static([wall] + p, f"house_body_{floors}")), H)


for _f in (2, 3, 4):
    model(f"house_body_{_f}", "buildings", dims={"x": (4.0, 4.0), "z": (_f * FLOOR, _f * FLOOR)},
          budget=4500)((lambda f: (lambda: [house_body(f)]))(_f))


# --------------------------------------------------------------------------
# gables
# --------------------------------------------------------------------------
GW = 1.87   # half width of the gable wall (trim band brings it to 2.0)
GY0, GY1 = 1.62, 2.0   # gable wall depth (front face flush with body front)


def _sym(half):
    return geo.mirror_x_contour(half)


def gable_contour(kind):
    if kind == "step":
        half = [(-GW, 0), (-GW, 0.75), (-1.42, 0.75), (-1.42, 1.42), (-0.97, 1.42), (-0.97, 2.08),
                (-0.52, 2.08), (-0.52, 2.78), (0.0, 2.78)]
        return _sym(half), 2.3
    if kind == "neck":
        half = [(-GW, 0)] + geo.arc_pts(-0.92, 0.5, GW - 0.92, 180, 90, 4, ry=0.5)
        half += [(-0.92, 2.3), (-1.04, 2.3), (-1.04, 2.42)]
        half += geo.arc_pts(0.0, 2.42, 1.04, 180, 90, 5, ry=0.5)
        return _sym(half), 2.35
    if kind == "bell":
        half = [(-GW, 0), (-GW, 0.32)]
        n = 8
        for i in range(1, n + 1):
            u = i / n
            z = 0.32 + u * 2.2
            w = 0.74 + (GW - 0.74) * (1 - u) ** 2.1
            half.append((-w, z))
        half += geo.arc_pts(0.0, 2.52, 0.74, 180, 90, 5, ry=0.46)[1:]
        return _sym(half), 2.35
    if kind == "spout":
        half = [(-GW, 0), (-GW, 0.3), (-0.62, 2.0), (-0.62, 2.72), (-0.34, 2.72), (-0.34, 2.86), (0.0, 2.86)]
        return _sym(half), 2.2
    if kind == "cornice":
        half = [(-GW, 0), (-GW, 1.12), (-0.72, 1.12)] + geo.arc_pts(0.0, 1.12, 0.72, 180, 90, 5, ry=0.52)[1:]
        return _sym(half), 2.55
    raise ValueError(kind)


GABLE_COLORS = {"step": "#E98F6F", "neck": "#8FC1E3", "bell": "#F2B6C6", "spout": "#B9D98C", "cornice": "#F4D58D"}


def chimney(x, y, z0, h):
    p = [geo.box((0.48, 0.48, h), (x, y, z0 + h / 2), "plain.brick", bevel=0.08, seg=2, bevel_edges="z",
                 name="chimney")]
    p.append(geo.box((0.56, 0.56, 0.12), (x, y, z0 + h * 0.62), "plain.white", bevel=0.05, seg=1, name="chimband"))
    p.append(geo.box((0.64, 0.64, 0.14), (x, y, z0 + h + 0.06), "plain.white", bevel=0.06, seg=2, bevel_edges="vis",
                     name="chimcap"))
    p.append(geo.cyl(0.1, 0.2, (x - 0.08, y, z0 + h + 0.22), "plain.brickdark", r2=0.085, segs=8, name="pot"))
    p.append(geo.cyl(0.08, 0.16, (x + 0.12, y + 0.06, z0 + h + 0.2), "plain.brickdark", r2=0.07, segs=8, name="pot"))
    return p


def dormer(s, y, ridge, zb=0.95, w=0.82):
    """Little dormer sticking out of the +-X roof slope (window faces +-X)."""
    p = []
    k = ridge / HALF          # roof rise per metre
    xf = s * (HALF - zb / k + 0.38)   # front face position
    xb = s * 0.25
    h = 0.75
    cx = (xf + xb) / 2
    p.append(geo.box((abs(xf - xb), w, h), (cx, y, zb + h / 2), "tint", bevel=0.06, seg=2, bevel_edges="z",
                     name="dormer"))
    roof = geo.prism([(-w / 2 - 0.14, 0.0), (0.0, 0.44), (w / 2 + 0.14, 0.0), (w / 2 + 0.14, -0.08),
                      (0.0, 0.36), (-w / 2 - 0.14, -0.08)], abs(xf - xb) + 0.16, (0, 0, 0), "plain.roof",
                     plane="xz", bevel=0.03, name="droof")
    roof.data.transform(geo.to_matrix((cx + s * 0.07, y, zb + h + 0.02), (0, 0, 90)))
    p.append(roof)
    win = window(0, zb + 0.14, 0.4, 0.42, 0.0, t=0.08, bars=True, sill=False, out=0.08, transom=0.5)
    geo.rotate_about(win, (0, 0, 0), (0, 0, -90 * s))
    geo.move(win, (xf, y, 0))
    p += win
    tri = geo.prism([(-w / 2 - 0.06, 0.0), (0.0, 0.4), (w / 2 + 0.06, 0.0)], 0.08, (0, 0, 0), "plain.white",
                    plane="xz", bevel=0.025, name="dtrim")
    tri.data.transform(geo.to_matrix((xf + s * 0.04, y, zb + h - 0.02), (0, 0, 90)))
    p.append(tri)
    return p


def gable(kind):
    mats.set_color("tint", GABLE_COLORS[kind])
    contour, ridge = gable_contour(kind)
    top = max(z for _, z in contour)
    p = []
    # roof behind: solid pitched core + overlapping tile courses (soft bands from above)
    roof_prof = [(-HALF, 0.0), (0.0, ridge), (HALF, 0.0)]
    ry0, ry1 = -HALF, GY0
    p.append(geo.prism(roof_prof, ry1 - ry0, (0, (ry0 + ry1) / 2, 0), "plain.roof", cap_mat="tint", name="roof"))
    # thick soft tile courses (rounded lower lips read as clay bands from above)
    p += geo.tile_roof(HALF - 0.04, ridge - 0.04, ry0 - 0.08, ry1 - 0.04, rows=5, thick=0.1, step=0.04, kick=6,
                       bevel=0.045, bseg=1, edges="vis")
    # fat ridge roll
    p.append(geo.cyl(0.13, ry1 - ry0 + 0.1, (0, (ry0 + ry1) / 2 - 0.06, ridge + 0.06), "plain.roof", rot=(90, 0, 0),
                     segs=10, bevel=0.05, name="ridgecap"))
    # dormer on one slope, chimney on the other (varies per kind)
    side = 1 if kind in ("step", "bell", "cornice") else -1
    if kind != "spout":
        p += dormer(side, -0.55, ridge)
    ch_h = min(1.05, 3.28 - (ridge * 0.55 + 0.1) - 0.3)
    p += chimney(-side * 1.0, -1.05, ridge * 0.5 + 0.1, ch_h)
    # front gable wall + crisp white trim band following the outline
    gwall = geo.prism(contour, GY1 - GY0, (0, (GY0 + GY1) / 2, 0), "tint", name="gwall")
    # chunky rounded white trim swept along the outline (right base -> top -> left base: u = outward)
    p.append(geo.sweep2d(contour[::-1], geo.round_profile(0.19, GY1 + 0.08, 0.07, 2, GY0 - 0.06, u0=-0.05),
                         "plain.white", closed=False, name="gtrim"))
    # attic windows
    yf = GY1
    if kind == "cornice":
        p += window(-0.95, 0.22, 0.7, 0.7, yf, bars=False, transom=0.5, sill=True)
        p += window(0.95, 0.22, 0.7, 0.7, yf, bars=False, transom=0.5, sill=True)
        # heavy cornice ledge + finial urns
        p.append(geo.box((W, 0.38, 0.26), (0, yf + 0.08, 1.1), "plain.white", bevel=0.09, seg=2, bevel_edges="vis",
                         name="ledge"))
        p.append(geo.sphere(0.15, (0, yf + 0.02, top + 0.18), "plain.white", segs=10, rings=6, name="finial"))
        for s in (-1, 1):
            p.append(geo.lathe([(0.0, 0.0), (0.12, 0.0), (0.06, 0.1), (0.14, 0.22), (0.1, 0.34), (0.0, 0.36)],
                               (s * 1.7, yf - 0.05, 1.22), "plain.white", segs=8, name="urn"))
        beam_z = 0.95
    else:
        p += window(0.0, 0.45, 0.82 if kind != "spout" else 0.7, 1.05, yf, transom=0.6,
                    flowers=kind in ("bell", "neck"))
        # round oculus high up
        oz = {"step": 2.25, "neck": 1.95, "bell": 2.15, "spout": 2.38}[kind]
        p.append(geo.torus(0.2, 0.07, (0, yf + 0.04, oz), "plain.white", rot=(90, 0, 0), segs=12, rsegs=5,
                           rscale=(1.0, 1.3), name="ocrim"))
        p.append(geo.cyl(0.16, 0.04, (0, yf + 0.02, oz), "window", rot=(90, 0, 0), segs=14, name="oc"))
        p.append(geo.box((0.04, 0.04, 0.3), (0, yf + 0.1, oz), "plain.white", name="ocbar"))
        p.append(geo.box((0.3, 0.04, 0.04), (0, yf + 0.1, oz), "plain.white", name="ocbar"))
        p.append(geo.sphere(0.15, (0, yf - 0.05, top + 0.2), "plain.white", segs=8, rings=5, name="finial"))
        beam_z = oz + 0.32
        if kind == "neck":
            # claw scroll ornaments on the shoulders
            for s in (-1, 1):
                p.append(geo.torus(0.16, 0.06, (s * 1.28, yf + 0.05, 0.85), "plain.white", rot=(90, 0, 0), segs=8,
                                   rsegs=3, name="scroll"))
        if kind == "step":
            for (x, z) in ((-1.42, 1.42), (-0.97, 2.08), (1.42, 1.42), (0.97, 2.08), (-1.87, 0.75), (1.87, 0.75)):
                p.append(geo.sphere(0.1, (x * 0.99, yf - 0.05, z + 0.2), "plain.white", segs=7, rings=4,
                                    name="stepball"))
    # hoist beam with hook + pulley
    p.append(geo.box((0.2, 0.8, 0.22), (0, yf + 0.32, beam_z), "plain.wooddark", bevel=0.06, seg=2, skip=("-y",),
                     name="hoist"))
    p.append(geo.cyl(0.08, 0.06, (0, yf + 0.62, beam_z - 0.15), "plain.dark", rot=(0, 90, 0), segs=10, bevel=0.02,
                     name="pulley"))
    p.append(geo.box((0.04, 0.04, 0.25), (0, yf + 0.66, beam_z - 0.32), "plain.dark", name="hook"))
    geo.ao_wall(gwall, p, faces=(("y", 1),), ground=(0.12,))
    return clamp_z(clamp_x(util.static([gwall] + p, f"gable_{kind}")), 99.0)


for _k in ("step", "neck", "bell", "spout", "cornice"):
    model(f"gable_{_k}", "buildings", dims={"x": (4.0, 4.0), "z": (2.5, 3.4)},
          budget=2500)((lambda k: (lambda: [gable(k)]))(_k))


# --------------------------------------------------------------------------
# annex (low back building with a little roof terrace)
# --------------------------------------------------------------------------
@model("annex", "buildings", dims={"x": (4.0, 4.0), "z": (2.6, 3.4)}, budget=3000)
def build_annex():
    mats.set_color("tint", "#EBD9C0")
    H = FLOOR
    wall = geo.box((W, W, H - 0.12), (0, 0, (H - 0.12) / 2), "tint", bevel=0.16, seg=2, bevel_edges="z",
                   skip=("-z",), name="wall")
    p = []
    # fat rounded parapet ring (one swept profile around the roof edge)
    p.append(geo.sweep2d(geo.rrect_pts(0, 0, W - 0.44, W - 0.44, 0.06, 2),
                         geo.round_profile(0.22, H + 0.02, 0.08, 2, H - 0.26), "plain.white", True, plane="xy",
                         name="parapet"))
    p.append(geo.box((W - 0.3, W - 0.3, 0.04), (0, 0, H - 0.115), "plain.roof", skip=("-z",), name="roof"))
    # roof terrace: wooden deck, skylight, potted plants, a chair
    p.append(geo.box((1.8, 1.6, 0.05), (-0.8, 0.7, H - 0.07), "plain.wood", name="deck"))
    for k in range(5):
        p.append(geo.box((1.8, 0.03, 0.01), (-0.8, 0.0 + k * 0.32, H - 0.04), "plain.wooddark", name="plank"))
    p.append(geo.box((0.9, 0.9, 0.16), (0.9, -0.7, H - 0.1), "glass", bevel=0.03, name="skylight"))
    p.append(geo.box((1.0, 1.0, 0.08), (0.9, -0.7, H - 0.13), "plain.white", bevel=0.02, name="skyframe"))
    for (x, y, r) in ((-1.5, 1.45, 0.3), (-0.3, 1.45, 0.24), (1.4, 1.4, 0.28)):
        p.append(geo.cyl(r * 0.7, r * 0.9, (x, y, H - 0.12 + r * 0.45), "plain.brick", r2=r * 0.8, segs=8,
                         name="pot"))
        p.append(geo.sphere(r, (x, y, H - 0.12 + r * 1.3), "leaf", segs=8, rings=5, name="plant"))
    p.append(geo.box((0.5, 0.5, 0.06), (-1.0, 0.4, H - 0.12 + 0.35), "plain.red", bevel=0.02, name="chair"))
    p.append(geo.box((0.5, 0.06, 0.4), (-1.0, 0.15, H - 0.12 + 0.55), "plain.red", bevel=0.02, name="chairback"))
    p.append(geo.cyl(0.1, 0.3, (1.5, -1.5, H - 0.12 + 0.15), "plain.metal", segs=8, name="vent"))
    p.append(geo.cyl(0.16, 0.06, (1.5, -1.5, H - 0.12 + 0.32), "plain.metal", segs=8, name="ventcap"))
    p += window(-0.9, 0.8, 1.3, 1.2, HALF, out=0.13)
    p += door(1.0, 0.9, 2.0, HALF, steps=1, transom=False, railing=False)
    p += facade_back(small_window(0.0, 1.0, 1.2, 0.9, HALF))
    geo.ao_wall(wall, p, faces=(("y", 1), ("y", -1)))
    return [clamp_x(util.static([wall] + p, "annex"))]


# --------------------------------------------------------------------------
# restaurant + hub fronts (8 x 4 x 5.2)
# --------------------------------------------------------------------------
def bpy_remove(o):
    import bpy
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)


def _wide_body(mat):
    """Returns (wall, parts): call geo.ao_wall(wall, parts) once the front is dressed."""
    H = 2 * FLOOR
    wall = geo.box((8.0, W, H), (0, 0, H / 2), mat, bevel=0.18, seg=2, bevel_edges="z", skip=("-z",), name="wall")
    p = [geo.box((8.0, 0.32, 0.28), (0, HALF + 0.13, H - 0.14), "plain.white", bevel=0.09, seg=2, bevel_edges="vis",
                 skip=("-y",), name="cornice"),
         geo.box((7.9, 0.16, 0.14), (0, HALF + 0.06, H - 0.36), "plain.white", bevel=0.05, seg=1, skip=("-y",),
                 name="cornice2")]
    back = []
    for x in (-2.5, 0.0, 2.5):
        back += small_window(x, FLOOR + 0.8, 0.9, 1.1, HALF)
    back += [geo.box((1.0, 0.06, 2.0), (2.6, HALF + 0.03, 1.0), "tint2", skip=("-y",), name="bdoor")]
    back += small_window(-1.5, 0.9, 1.2, 1.0, HALF)
    p += facade_back(back)
    return wall, p


def curved_awning(x0, x1, yf, z_top, depth, drop, n, mat_a="tint", mat_b="plain.white", th=0.07, valance=0.22):
    """Striped quarter-round 'Dutch' awning with a scalloped valance."""
    p = []
    sw = (x1 - x0) / n
    prof_o = [(depth * (1 - math.cos(math.radians(a))), z_top - drop * (1 - math.sin(math.radians(a))) ** 1.0)
              for a in range(90, -1, -15)]
    # outer arc from the wall (y=0, z_top) out and down to (depth, z_top-drop)
    prof_o = [(depth * math.sin(math.radians(a)), z_top - drop + drop * math.cos(math.radians(a)))
              for a in range(0, 91, 15)]
    prof_i = [(y - th * math.sin(math.radians(a)), z - th * math.cos(math.radians(a)))
              for (y, z), a in zip(prof_o, range(0, 91, 15))]
    poly = prof_o + prof_i[::-1]
    for i in range(n):
        x = x0 + sw * (i + 0.5)
        m = mat_a if i % 2 == 0 else mat_b
        p.append(geo.prism(poly, sw, (x, yf, 0), m, plane="yz", name="stripe"))
        # valance strip + half-round scallop
        p.append(geo.box((sw, 0.05, valance), (x, yf + depth - 0.02, z_top - drop - valance / 2 + 0.02), m,
                         name="valance"))
        sc = geo.prism([(0, 0)] + geo.arc_pts(0, 0, sw / 2, 180, 360, 6), 0.05, (0, 0, 0), m, plane="xz",
                       name="scallop")
        sc.data.transform(geo.to_matrix((x, yf + depth - 0.02, z_top - drop - valance + 0.03)))
        p.append(sc)
    # side cheeks
    for xx in (x0 - 0.02, x1 + 0.02):
        p.append(geo.prism(prof_o + [(0.0, z_top - drop)], 0.04, (xx, yf, 0), mat_a, plane="yz", name="cheek"))
    return p


@model("restaurant_front", "buildings", dims={"x": (8.0, 8.0), "z": (5.2, 5.2)}, budget=10000)
def build_restaurant():
    """Busy, inviting trattoria front: deep green shop frame, the ground floor set
    back ~1 m so the game camera looks into a warm lit room (pizza oven, counters,
    shelves, pendant lamps), deep striped scalloped awning,
    marquee bulbs around the sign, blade sign on a bracket, terracotta pots,
    flower ledges and an A-frame menu board."""
    import clutter
    mats.set_color("tint", "#E8443A")
    mats.set_color("tint2", "#2F5A47")
    yf = HALF
    G = "plain.green"
    D = 0.34                  # depth of the shop frame in front of the wall
    yo = yf + D               # front plane of the shop frame
    wall, p = _wide_body("plain.cream")
    zb, zt = 0.75, 2.65       # window opening bottom / top
    R = 1.05                  # ground floor recess behind the facade (lit interior depth)
    # split the body: full-depth upper floor, ground floor set back by R, solid cheeks at the corners
    upper = geo.box((8.0, W, 2 * FLOOR - zt), (0, 0, (2 * FLOOR + zt) / 2), "plain.cream", bevel=0.18, seg=2,
                    bevel_edges="z", skip=("-z",), name="wall")
    lower = geo.box((8.0, W - R, zt + 0.02), (0, -R / 2, (zt + 0.02) / 2), "plain.cream", bevel=0.18, seg=2,
                    bevel_edges="z", skip=("-z", "+z"), name="wall")
    cheeks = [geo.box((0.5, R + 0.02, zt + 0.02), (sx * 3.75, yf - R / 2, (zt + 0.02) / 2), "plain.cream",
                      bevel=0.18, seg=2, bevel_edges="z", skip=("-z", "+z", "-y"), name="wall") for sx in (-1, 1)]
    bpy_remove(wall)
    # --- frame: top beam (fascia), corner pillars, door pillars, risers under the windows
    p.append(geo.box((7.6, D + 0.06, 0.75), (0, yf + D / 2, zt + 0.375), G, bevel=0.07, seg=2, bevel_edges="vis",
                     skip=("-y",), name="fascia"))
    p.append(geo.box((7.74, D + 0.16, 0.12), (0, yf + D / 2 + 0.05, zt + 0.79), "plain.white", bevel=0.05, seg=2,
                     bevel_edges="vis", skip=("-y",), name="fasciacap"))
    for x, w in ((-3.65, 0.3), (3.65, 0.3), (-0.72, 0.18), (0.72, 0.18)):
        p.append(geo.box((w, D + 0.04, zt + 0.02), (x, yf + D / 2, (zt + 0.02) / 2), G, bevel=0.06, seg=2,
                         bevel_edges="vis", skip=("-y",), name="pillar"))
        p.append(geo.box((w + 0.1, D + 0.12, 0.14), (x, yf + D / 2 + 0.03, 0.07), G, bevel=0.04, seg=1,
                         skip=("-y",), name="pillarfoot"))
    for xc in (-2.155, 2.155):
        p.append(geo.box((2.75, D + 0.02, zb), (xc, yf + D / 2, zb / 2), G, bevel=0.05, seg=1, skip=("-y",),
                         name="riser"))
        for k in (-1, 1):  # recessed riser panels
            p.append(geo.box((1.1, 0.04, 0.4), (xc + k * 0.66, yo + 0.01, 0.36), "tint2", bevel=0.015, name="rpanel"))

        # outside: thin mullions + transom bar on the front plane (the glass itself is implied)
        for k in (-1, 1):
            p.append(geo.box((0.06, 0.05, zt - zb), (xc + k * 0.46, yo - 0.02, (zb + zt) / 2), G, name="mull"))
        p.append(geo.box((2.75, 0.05, 0.06), (xc, yo - 0.02, 2.2), G, name="transom"))
        # flower ledge under the window (sticks out over the pavement)
        p.append(geo.box((2.6, 0.34, 0.16), (xc, yo + 0.12, zb - 0.02), "plain.wood", bevel=0.05, seg=2,
                         bevel_edges="vis", name="ledge"))
        p.append(geo.blob((2.45, 0.3, 0.2), (xc, yo + 0.13, zb + 0.12), "leaf", p=3.6, segs=14, rings=6,
                          name="ledgehedge"))
        for i in range(3):
            fx = xc - 0.8 + i * 0.8
            p.append(geo.blob((0.34, 0.28, 0.22), (fx, yo + 0.14, zb + 0.2), "leaf", p=2.8, rot=(0, 0, 20 * i), segs=8,
                              rings=4, name="ledgelump"))
        for i in range(5):
            fx = xc - 1.0 + i * 0.5
            p += clutter.flower((fx, yo + 0.16 + 0.05 * (i % 2), zb + 0.28 + 0.03 * (i % 2)),
                                ("tint", "plain.white", "plain.yellow")[i % 3], r=0.055)
    # --- deep lit interior (the ground floor is recessed R behind the facade, so the
    # game camera looks into a warm room): glowing back wall over wood wainscot,
    # pizza oven, counters, shelves with jars, pendant lamps, a tiled floor
    yb = yf - R
    p.append(geo.box((7.4, 0.04, zt - 1.2), (0, yb + 0.02, (1.2 + zt) / 2), "window.shop", skip=("-y",),
                     name="shopglow"))
    p.append(geo.box((7.4, 0.08, 1.2), (0, yb + 0.04, 0.6), "plain.wood", bevel=0.03, skip=("-y",), name="wainscot"))
    p.append(geo.box((7.5, R + D, 0.04), (0, yb + (R + D) / 2, 0.02), "plain.stone", skip=("-z",), name="floor"))
    p.append(geo.box((7.5, R + 0.02, 0.06), (0, yb + R / 2, zt - 0.03), "plain.wood", name="ceiling"))
    ox = -2.6
    p.append(geo.lathe([(0.0, 0.0), (0.66, 0.0), (0.64, 0.28), (0.5, 0.6), (0.26, 0.78), (0.0, 0.82)],
                       (ox, yb + 0.3, 1.0), "plain.brick", segs=12, scale=(1.0, 0.6, 1.0), name="oven"))
    p.append(geo.box((1.5, 0.7, 1.0), (ox, yb + 0.35, 0.5), "plain.brickdark", bevel=0.06, seg=2, bevel_edges="vis",
                     skip=("-y",), name="ovenbase"))
    p.append(geo.box((0.52, 0.08, 0.36), (ox, yb + 0.68, 1.22), "lamp", bevel=0.1, seg=2, name="ovenfire"))
    p.append(geo.cyl(0.1, 0.9, (ox, yb + 0.25, zt - 0.4), "plain.metal", segs=10, name="flue"))
    # counters (front edge ~0.45 m behind the facade), pastry/bottles on top
    for xc, cw in ((-1.25, 1.0), (2.15, 2.6)):
        p.append(geo.box((cw, 0.55, 1.0), (xc, yb + 0.72, 0.5), "plain.wood", bevel=0.05, seg=2, bevel_edges="vis",
                         name="counter"))
        p.append(geo.box((cw + 0.1, 0.62, 0.07), (xc, yb + 0.72, 1.03), "plain.cream", bevel=0.03, seg=1,
                         name="countertop"))
    for i in range(6):  # bottles + jars on the right counter
        bx = 1.15 + i * 0.4
        p.append(geo.cyl(0.055, 0.24 if i % 2 else 0.15, (bx, yb + 0.66, 1.06 + (0.12 if i % 2 else 0.075)),
                         ("plain.green", "plain.red", "plain.gold")[i % 3], segs=8, name="bottle"))
    for i in range(2):  # cake domes on the left counter
        p.append(geo.cyl(0.16, 0.05, (-1.5 + i * 0.5, yb + 0.72, 1.09), "plain.white", segs=10, name="plate"))
        p.append(geo.sphere(0.13, (-1.5 + i * 0.5, yb + 0.72, 1.14), ("plain.pink", "plain.yellow")[i],
                            scale=(1, 1, 0.75), segs=10, rings=5, name="cake"))
    for z in (1.55, 2.05):  # shelves with jars on the back wall
        p.append(geo.box((2.6, 0.24, 0.05), (2.15, yb + 0.12, z), "plain.wooddark", bevel=0.015, name="shelf"))
        for i in range(5):
            p.append(geo.cyl(0.08, 0.2, (1.2 + i * 0.47, yb + 0.12, z + 0.125),
                             ("plain.red", "plain.yellow", "plain.white", "plain.green", "plain.pink")[(i + int(z * 2)) % 5],
                             segs=8, name="jar"))
    for x in (-1.5, 1.2, 2.9):  # pendant lamps
        p.append(geo.tube((x, yb + 0.55, zt - 0.02), (x, yb + 0.55, zt - 0.4), 0.01, "plain.dark", segs=4))
        p.append(geo.lathe([(0.0, 0.0), (0.18, 0.0), (0.07, 0.14), (0.0, 0.16)], (x, yb + 0.55, zt - 0.56),
                           "plain.dark", segs=10, name="shade"))
        p.append(geo.sphere(0.075, (x, yb + 0.55, zt - 0.57), "lamp", segs=8, rings=4, name="bulb"))
    # --- door (at the back of the recessed porch) with glazed upper half + brass handle, stone step
    p.append(geo.box((1.26, 0.03, zt - 0.1), (0, yb + 0.03, (zt - 0.1) / 2), "tint2", skip=("-y",), name="door"))
    p.append(geo.box((0.86, 0.03, 1.15), (0, yb + 0.05, 1.75), "window.shop", skip=("-y",), name="doorglass"))
    p.append(geo.box((0.06, 0.05, 0.3), (0.42, yb + 0.08, 1.2), "plain.gold", name="handle"))
    p.append(geo.box((1.6, 0.6, 0.14), (0, yo + 0.25, 0.07), "plain.stone", bevel=0.04, seg=1, bevel_edges="vis",
                     skip=("-z",), name="step"))
    # porch side walls (inside the door pillars)
    for sx in (-1, 1):
        p.append(geo.box((0.1, R + D, zt), (sx * 0.76, yb + (R + D) / 2, zt / 2), "plain.cream", skip=("-z",),
                         name="porchwall"))
    # door lanterns on the inner pillars
    for x in (-0.72, 0.72):
        p.append(geo.box((0.08, 0.2, 0.06), (x, yo + 0.08, 2.35), "plain.dark", name="lampbr"))
        p.append(geo.cyl(0.09, 0.22, (x, yo + 0.2, 2.2), "lamp", r2=0.11, segs=8, name="lantern"))
        p.append(geo.cyl(0.13, 0.06, (x, yo + 0.2, 2.34), "plain.dark", r2=0.05, segs=8, name="lanterncap"))
    # --- two deep striped awnings with big scallops (one per window, the door stays visible), iron arms
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.86, s * 3.78))
        p += curved_awning(x0, x1, yo - 0.02, 3.48, 1.0, 0.58, 6, valance=0.24)
        for xx in (x0 + 0.05, x1 - 0.05):
            p.append(geo.tube((xx, yo + 0.95, 2.92), (xx, yo, 2.4), 0.025, "plain.dark", segs=5))
    # --- sign board above the awning (blank: name is a Label3D in game) + marquee bulbs
    p.append(geo.box((4.1, 0.18, 1.0), (0, yf + 0.09, 4.1), G, bevel=0.09, seg=2, skip=("-y",), name="signbg"))
    p.append(geo.box((3.6, 0.1, 0.72), (0, yf + 0.18, 4.1), "plain.white", bevel=0.04, seg=1, skip=("-y",),
                     name="sign"))
    for i in range(10):
        x = -1.85 + i * (3.7 / 9)
        for z in (3.66, 4.54):
            p.append(geo.box((0.08, 0.06, 0.08), (x, yf + 0.2, z), "lamp", name="marquee"))
    # --- blade sign on a scroll bracket at the left corner (both faces readable from the street)
    bx = -3.72
    p.append(geo.box((0.12, 0.08, 0.32), (bx, yf + 0.04, 4.2), "plain.dark", bevel=0.02, name="bplate"))
    p.append(geo.tube((bx, yf + 0.04, 4.32), (bx, yf + 0.95, 4.32), 0.025, "plain.dark", segs=6))
    p.append(geo.torus(0.14, 0.018, (bx, yf + 0.25, 4.18), "plain.dark", rot=(90, 0, 90), segs=8, rsegs=3,
                       arc=(math.radians(-90), math.radians(180)), name="scroll"))
    for y in (yf + 0.4, yf + 0.85):
        p.append(geo.tube((bx, y, 4.32), (bx, y, 4.24), 0.01, "plain.dark", segs=3))
    p.append(geo.cyl(0.32, 0.07, (bx, yf + 0.62, 3.92), "tint", rot=(0, 90, 0), segs=16, bevel=0.02, name="blade"))
    p.append(geo.cyl(0.25, 0.09, (bx, yf + 0.62, 3.92), "plain.white", rot=(0, 90, 0), segs=16, name="bladein"))
    for s in (-1, 1):  # cloche icon on both faces
        p.append(geo.sphere(0.13, (bx + s * 0.045, yf + 0.62, 3.86), "plain.dark", scale=(0.2, 1.0, 0.8), segs=8,
                            rings=4, name="cloche"))
        p.append(geo.box((0.02, 0.32, 0.04), (bx + s * 0.05, yf + 0.62, 3.84), "plain.dark", name="clochebase"))
    # --- first floor: shuttered windows with flower boxes + a hanging basket bracket each
    for x in (-2.85, 2.85):
        p += window(x, 3.55, 0.95, 1.05, yf, transom=0.55, sill=False, shutters="tint2")
        p += flower_box(x, 3.5, 1.3, yf + 0.02, box="plain.wood", seed=3)
    # --- pavement dressing: chalkboard + terracotta pots either side of the door
    cb = clutter.chalkboard_parts()
    geo.rotate_about(cb, (0, 0, 0), (0, 0, 20))
    geo.move(cb, (-1.55, yo + 1.25, 0))
    p += cb
    for s in (-1, 1):
        pot, sz = clutter.pot(0.24, 0.42, (s * 1.12, yo + 0.38, 0), segs=10)
        p += pot
        p += clutter.vox_bush((s * 1.12, yo + 0.38, sz + 0.24), 0.52, n=3, seed=7 + s, flat=0.85)
        p += clutter.flowers_on((s * 1.12, yo + 0.38, sz + 0.24), 0.52, ["tint", "plain.white"], 4, seed=s + 3,
                                z_top=sz + 0.48, r=0.055)
    for x in (-3.25, 3.25):  # small box shrubs at the corners
        p.append(geo.box((0.5, 0.5, 0.4), (x, yo + 0.35, 0.2), "plain.wood", bevel=0.06, seg=2, bevel_edges="vis",
                         name="cornerbox"))
        p.append(geo.blob((0.56, 0.56, 0.52), (x, yo + 0.35, 0.62), "leaf", p=2.6, segs=10, rings=6, name="boxshrub"))
    geo.ao_wall(upper, p, faces=(("y", 1), ("y", -1)), ground=())
    geo.ao_wall(lower, p, faces=(("y", 1), ("y", -1)))
    return [clamp_x(clamp_z(util.static([upper, lower] + cheeks + p, "restaurant_front"), 2 * FLOOR), 4.0)]


@model("hub_front", "buildings", dims={"x": (8.0, 8.0), "z": (5.2, 5.2)}, budget=5500)
def build_hub():
    yf = HALF
    wall, p = _wide_body("brand")
    p.append(geo.box((7.9, 0.14, 0.45), (0, yf + 0.05, 0.225), "plain.dark", bevel=0.05, seg=2, bevel_edges="vis",
                     skip=("-y", "-z"), name="plinth"))
    # recessed garage door with roller-shutter ribs inside a chunky rounded white frame
    gx, gw, gh = -1.7, 3.6, 3.0
    p.append(geo.sweep2d([(gx - gw / 2, 0.0), (gx + gw / 2, 0.0), (gx + gw / 2, gh), (gx - gw / 2, gh)],
                         geo.round_profile(0.22, 0.2, 0.08, 2, -0.02), "plain.white", True, loc=(0, yf, 0),
                         name="gframe"))
    p.append(geo.box((gw + 0.04, 0.04, gh), (gx, yf + 0.02, gh / 2), "plain.metal", skip=("-y",), name="gdoor"))
    for i in range(7):
        p.append(geo.box((gw, 0.06, 0.1), (gx, yf + 0.06, 0.3 + i * 0.4), "plain.stone", bevel=0.03, seg=1,
                         skip=("-y",), name="rib"))
    # brand stripe band across the facade
    p.append(geo.box((7.9, 0.12, 0.22), (0, yf + 0.05, FLOOR + 0.05), "plain.white", bevel=0.05, seg=2,
                     bevel_edges="vis", skip=("-y",), name="band"))
    # battery swap wall: dark panel with 3x3 glowing slots
    bx = 2.45
    p.append(geo.box((2.5, 0.16, 2.5), (bx, yf + 0.07, 0.45 + 1.25), "plain.dark", bevel=0.08, seg=2, skip=("-y",),
                     name="batwall"))
    for r in range(3):
        for c in range(3):
            x = bx - 0.74 + c * 0.74
            z = 0.85 + r * 0.72
            p.append(geo.box((0.56, 0.08, 0.52), (x, yf + 0.18, z), "plain.white", bevel=0.05, skip=("-y",),
                             name="slot"))
            for k in range(3):
                p.append(geo.box((0.11, 0.04, 0.24), (x - 0.14 + k * 0.14, yf + 0.23, z), "lamp" if k < 3 - r % 3
                                 else "plain.stone", skip=("-y",), name="led"))
    # canopy over the battery wall
    p.append(geo.box((2.9, 1.0, 0.18), (bx, yf + 0.5, 3.1), "plain.white", bevel=0.08, seg=2, bevel_edges="vis",
                     name="canopy"))
    p.append(geo.box((2.92, 0.08, 0.12), (bx, yf + 1.0, 3.03), "plain.dark", bevel=0.03, name="canopyedge"))
    # upper floor: wide recessed window band in a fat rounded frame
    p.append(geo.frame_ring(-1.3, FLOOR + 1.3, 4.9, 1.22, yf, t=0.16, d=0.18, r=0.07, seg=2, name="wbandf"))
    p.append(geo.box((4.94, 0.03, 1.26), (-1.3, yf + 0.015, FLOOR + 1.3), "window", skip=("-y",), name="wband"))
    for x in (-2.95, -1.3, 0.35):
        p.append(geo.box((0.1, 0.07, 1.22), (x + 0.0, yf + 0.05, FLOOR + 1.3), "plain.white", bevel=0.025,
                         skip=("-y",), name="mull"))
    p.append(geo.box((5.3, 0.3, 0.12), (-1.3, yf + 0.14, FLOOR + 0.6), "plain.white", bevel=0.045, seg=2,
                     bevel_edges="vis", skip=("-y",), name="wbandsill"))
    # BIG round battery sign (white disc, dark battery whose cells glow at night)
    sx, sz = 2.85, FLOOR + 1.35
    p.append(geo.cyl(1.0, 0.2, (sx, yf + 0.1, sz), "plain.white", rot=(90, 0, 0), segs=24, bevel=0.06, seg=2,
                     name="logo"))
    p.append(geo.torus(0.88, 0.05, (sx, yf + 0.21, sz), "brand", rot=(90, 0, 0), segs=24, rsegs=4, name="logoring"))
    p.append(geo.box((1.1, 0.1, 0.62), (sx - 0.06, yf + 0.25, sz), "plain.dark", bevel=0.1, seg=2, name="battery"))
    p.append(geo.box((0.12, 0.1, 0.28), (sx + 0.56, yf + 0.25, sz), "plain.dark", bevel=0.03, name="batterytip"))
    for k in range(3):
        p.append(geo.box((0.24, 0.06, 0.42), (sx - 0.38 + k * 0.32, yf + 0.31, sz), "lamp", bevel=0.04,
                         name="cell"))
    # charging posts on the pavement: white pillars with brand caps + glowing ring + cable loop
    for x in (-3.3, -0.1):
        c = Vector((x, yf + 0.7, 0))
        p.append(geo.box((0.36, 0.3, 1.25), c + Vector((0, 0, 0.625)), "plain.white", bevel=0.1, seg=2,
                         name="post"))
        p.append(geo.box((0.4, 0.34, 0.2), c + Vector((0, 0, 1.3)), "brand", bevel=0.08, seg=2, name="postcap"))
        p.append(geo.box((0.22, 0.04, 0.26), c + Vector((0, 0.16, 0.95)), "lamp", bevel=0.03, name="screen"))
        p.append(geo.torus(0.13, 0.025, c + Vector((0.19, 0.0, 0.62)), "plain.dark", rot=(0, 90, 0), segs=10,
                           rsegs=4, name="cable"))
        p.append(geo.box((0.4, 0.34, 0.08), c + Vector((0, 0, 0.04)), "plain.dark", bevel=0.02, name="postbase"))
    # a planter + bench under the window
    p.append(geo.box((1.2, 0.45, 0.45), (1.0, yf + 0.3, 0.22), "plain.white", bevel=0.08, seg=2, bevel_edges="vis",
                     name="planter"))
    for k in range(3):
        p.append(geo.blob((0.5, 0.46, 0.44), (0.65 + k * 0.35, yf + 0.3, 0.56), "leaf", p=2.6, rot=(0, 0, 20 * k),
                          segs=10, rings=6, name="shrub"))
    geo.ao_wall(wall, p, faces=(("y", 1), ("y", -1)))
    return [clamp_z(util.static([wall] + p, "hub_front"), 2 * FLOOR)]


# --------------------------------------------------------------------------
# bridges
# --------------------------------------------------------------------------
def railing(x, y0, y1, z0, post="plain.green", n=None, h=1.0, mat_rail=None):
    """Chunky railing along Y at x, standing on z0."""
    mat_rail = mat_rail or post
    p = []
    L = y1 - y0
    n = n or max(2, int(round(L / 1.6)) + 1)
    for i in range(n):
        y = y0 + L * i / (n - 1)
        p.append(geo.box((0.13, 0.13, h), (x, y, z0 + h / 2), post, bevel=0.025, name="rpost"))
    p.append(geo.box((0.12, L, 0.1), (x, (y0 + y1) / 2, z0 + h - 0.08), mat_rail, bevel=0.03, name="rail"))
    p.append(geo.box((0.06, L, 0.06), (x, (y0 + y1) / 2, z0 + h * 0.45), mat_rail, name="rail2"))
    return p


@model("bridge_segment", "bridge", dims={"x": (8.0, 8.0), "y": (8.0, 8.0)}, budget=3000)
def build_bridge_segment():
    p = []
    # road deck (top at z=0) with pavements
    p.append(geo.box((5.6, 8.0, 0.14), (0, 0, -0.07), "plain.road", skip=("-z",), name="road"))
    for s in (-1, 1):
        p.append(geo.box((0.9, 8.0, 0.14), (s * 3.25, 0, -0.07), "plain.stone", skip=("-z",), name="pave"))
        p.append(geo.box((0.08, 8.0, 0.012), (s * 2.6, 0, 0.0), "plain.white", skip=("-z",), name="line"))
    # brick arch body (profile in the YZ plane, extruded along X = canal direction)
    arch = geo.arc_pts(0.0, -2.3, 2.9, 0, 180, 10, ry=1.45)
    prof = [(-4.0, -0.14), (-4.0, -3.6), (-2.9, -3.6)] + arch[::-1] + [(2.9, -3.6), (4.0, -3.6), (4.0, -0.14)]
    # arch: from (-2.9,-2.3) over the top to (2.9,-2.3) needs to be in that order
    prof = [(-4.0, -0.14), (-4.0, -3.6), (-2.9, -3.6), (-2.9, -2.3)] + arch[::-1][1:-1] + \
           [(2.9, -2.3), (2.9, -3.6), (4.0, -3.6), (4.0, -0.14)]
    body = geo.prism(prof, 7.7, (0, 0, 0), "plain.brick", plane="yz", name="arch")
    p.append(body)
    # white stone ring around the arch on both faces + keystone + edge coping
    ring = [(-2.9, -3.6), (-2.9, -2.3)] + arch[::-1][1:-1] + [(2.9, -2.3), (2.9, -3.6)]
    ring_band = [(y, z) for y, z in ring]
    for s in (-1, 1):
        b = geo.band(ring_band[::-1], 0.32, 0.14, loc=(0, 0, 0), mat="plain.white", name="archtrim")
        geo.rotate_about(b, (0, 0, 0), (0, 0, 90))
        geo.move(b, (s * 3.86, 0, 0))
        p.append(b)
        p.append(geo.box((0.2, 0.55, 0.6), (s * 3.9, 0, -0.95), "plain.white", taper=(1.0, 1.4), name="keystone"))
        p.append(geo.box((0.34, 8.0, 0.22), (s * 3.83, 0, -0.25), "plain.white", name="coping"))
        # low brick parapet + iron railing on top
        p.append(geo.box((0.34, 8.0, 0.45), (s * 3.83, 0, 0.225), "plain.brick", bevel=0.03, name="parapet"))
        p.append(geo.box((0.4, 8.0, 0.08), (s * 3.8, 0, 0.49), "plain.white", bevel=0.02, name="parapetcap"))
        p += railing(s * 3.83, -3.8, 3.8, 0.53, h=0.55, n=5)
        # flower boxes hanging on the railing (very Amsterdam, very readable from above)
        for y in (-1.9, 1.9):
            p.append(geo.box((0.32, 1.5, 0.26), (s * 3.62, y, 0.9), "plain.green", bevel=0.04, name="fbox"))
            for k in range(4):
                yy = y - 0.57 + k * 0.38
                p.append(geo.sphere(0.17, (s * 3.62, yy, 1.06), "leaf", scale=(1, 1, 0.8), segs=6, rings=4,
                                    name="fleaf"))
                p.append(geo.sphere(0.08, (s * 3.58, yy + 0.08, 1.18), ("plain.red", "plain.pink", "plain.white",
                                                                         "plain.red")[k], segs=5, rings=3,
                                    name="flower"))
    return [util.static(p, "bridge_segment")]


@model("drawbridge_leaf", "bridge", dims={"x": (5.9, 6.3), "y": (8.0, 8.0)}, budget=2200)
def build_drawbridge_leaf():
    p = []
    L = 8.0
    p.append(geo.box((5.4, L, 0.25), (0, L / 2, -0.125), "plain.wood", skip=(), name="deck"))
    for i in range(1, 10):
        p.append(geo.box((5.4, 0.05, 0.01), (0, i * L / 10, 0.0), "plain.wooddark", skip=("-z",), name="plank"))
    for s in (-1, 1):
        # white girders + white railing (Magere Brug style)
        p.append(geo.box((0.3, L, 0.75), (s * 2.85, L / 2, -0.15), "plain.white", bevel=0.04, name="girder"))
        p += railing(s * 2.85, 0.1, L - 0.1, 0.22, post="plain.white", n=6, h=0.85)
        for i in range(5):
            y = 0.8 + i * 1.6
            p.append(geo.box((0.06, 1.35, 0.06), (s * 2.85, y, 0.62), "plain.white", rot=(-33, 0, 0), name="cross"))
            p.append(geo.box((0.06, 1.35, 0.06), (s * 2.85, y, 0.62), "plain.white", rot=(33, 0, 0), name="cross"))
    for i in range(4):
        p.append(geo.box((5.4, 0.25, 0.3), (0, 0.6 + i * 2.2, -0.4), "plain.white", name="xbeam"))
    o = util.static(p, "drawbridge_leaf")
    return [o]


@model("drawbridge_frame", "bridge", dims={"x": (8.0, 8.0), "z": (5.5, 6.6)}, budget=1500)
def build_drawbridge_frame():
    """Magere-Brug style white gantry: two portal towers, a crossbeam over the
    road and two big balance beams reaching out over the leaf (+Y)."""
    p = []
    top = 5.3
    for s in (-1, 1):
        x = s * 3.7
        p.append(geo.box((0.6, 1.9, 0.5), (x, 0, 0.25), "plain.stone", bevel=0.05, name="pedestal"))
        for sy in (-1, 1):
            p.append(geo.box((0.4, 0.4, top - 0.5), (x, sy * 0.6, 0.5 + (top - 0.5) / 2), "plain.white", bevel=0.05,
                             name="leg"))
        for z in (1.9, 3.6):
            p.append(geo.box((0.3, 1.0, 0.24), (x, 0, z), "plain.white", name="rung"))
        # diagonal braces in the tower
        p.append(geo.box((0.2, 0.2, 2.0), (x, 0, 2.75), "plain.white", rot=(31, 0, 0), name="brace"))
        # big balance beam on top (along Y), reaching over the leaf
        p.append(geo.box((0.5, 7.4, 0.6), (x * 0.97, 0.9, top + 0.3), "plain.white", bevel=0.08, seg=2,
                         name="balance"))
        # tie rod down to the leaf + counterweight at the back
        p.append(geo.tube((x * 0.97, 4.4, top), (x * 0.97, 4.4, top - 2.6), 0.06, "plain.dark", segs=6))
        p.append(geo.box((0.6, 0.8, 0.7), (x * 0.97, -2.4, top - 0.35), "plain.dark", bevel=0.06, name="weight"))
        # lantern on the beam
        p.append(geo.cyl(0.08, 0.3, (x * 0.97, 0.0, top + 0.75), "plain.dark", segs=6, name="lpole"))
        p.append(geo.sphere(0.18, (x * 0.97, 0.0, top + 1.0), "lamp", segs=10, rings=6, name="lantern"))
    # crossbeams over the road + knee braces
    p.append(geo.box((7.9, 0.45, 0.45), (0, 0, top + 0.1), "plain.white", bevel=0.06, seg=2, name="cross"))
    p.append(geo.box((7.2, 0.25, 0.25), (0, 0, top - 0.55), "plain.white", bevel=0.03, name="cross2"))
    for s in (-1, 1):
        p.append(geo.box((0.22, 0.22, 1.5), (s * 3.05, 0, top - 0.75), "plain.white", rot=(0, s * 45, 0),
                         name="knee"))
    return [util.static(p, "drawbridge_frame")]


@model("barrier_post", "bridge", dims={"z": (1.05, 1.3)}, budget=500)
def build_barrier_post():
    p = [geo.box((0.4, 0.4, 0.06), (0, 0, 0.03), "plain.dark", bevel=0.02, name="base")]
    for i in range(4):
        m = "plain.red" if i % 2 == 0 else "plain.white"
        p.append(geo.box((0.2, 0.2, 0.2), (0, 0, 0.06 + 0.1 + i * 0.2), m, name="stripe"))
    p.append(geo.box((0.3, 0.34, 0.3), (0, 0, 1.0), "plain.white", bevel=0.05, seg=2, name="housing"))
    p.append(geo.cyl(0.09, 0.32, (0, 0, 1.0), "plain.dark", rot=(0, 90, 0), segs=10, name="axle"))
    p.append(geo.sphere(0.06, (0, 0, 1.18), "lamp", segs=8, rings=5, name="light"))
    return [util.static(p, "barrier_post")]


@model("barrier_arm", "bridge", dims={"y": (3.5, 4.2)}, budget=500)
def build_barrier_arm():
    p = [geo.cyl(0.11, 0.36, (0, 0, 0), "plain.red", rot=(0, 90, 0), segs=10, bevel=0.02, name="hub")]
    n = 7
    L = 3.5
    seg = (L - 0.2) / n
    for i in range(n):
        m = "plain.red" if i % 2 == 0 else "plain.white"
        p.append(geo.box((0.09, seg, 0.11), (0, 0.2 + seg * (i + 0.5), 0), m, name="arm"))
    p.append(geo.sphere(0.07, (0, L, 0), "plain.red", segs=8, rings=5, name="tip"))
    p.append(geo.box((0.12, 0.35, 0.22), (0, -0.3, 0), "plain.dark", bevel=0.03, name="counterweight"))
    return [util.static(p, "barrier_arm")]


# --------------------------------------------------------------------------
# houseboats (origin at waterline, length along Y)
# --------------------------------------------------------------------------
def hull(L, Wd, h_above, h_below, mat, bow=0.0, stern=0.0, name="hull"):
    """Flat barge hull; bow/stern = how far the ends taper (m)."""
    hl, hw = L / 2, Wd / 2
    prof = [(-hw, -hl + stern), (-hw + stern * 0.4, -hl), (hw - stern * 0.4, -hl), (hw, -hl + stern),
            (hw, hl - bow), (hw * 0.45, hl - bow * 0.15), (0, hl), (-hw * 0.45, hl - bow * 0.15), (-hw, hl - bow)]
    if bow == 0:
        prof = [(-hw, -hl + stern), (-hw + stern * 0.4, -hl), (hw - stern * 0.4, -hl), (hw, -hl + stern),
                (hw, hl), (-hw, hl)]
    o = geo.prism(prof, h_above + h_below, (0, 0, -h_below), mat, plane="xy", bevel=0.08, name=name)
    return o


@model("houseboat_a", "boats", dims={"y": (11.5, 12.6), "x": (3.8, 4.6)}, budget=4500)
def build_houseboat_a():
    mats.set_color("tint", "#C99A6B")  # warm wood cladding
    p = [hull(12.0, 4.0, 0.45, 0.6, "plain.dark")]
    p.append(geo.box((4.04, 12.04, 0.12), (0, 0, 0.4), "plain.white", name="gunwale"))
    # cabin
    cl, cw, ch = 9.0, 3.4, 2.3
    cy = -1.0
    p.append(geo.box((cw, cl, ch), (0, cy, 0.46 + ch / 2), "tint", bevel=0.06, seg=1, name="cabin"))
    p.append(geo.box((cw + 0.3, cl + 0.3, 0.14), (0, cy, 0.46 + ch + 0.07), "plain.white", bevel=0.03, name="roofedge"))
    p.append(geo.box((cw, cl, 0.04), (0, cy, 0.46 + ch + 0.15), "plain.roof", name="roof"))
    # big windows on both long sides + front glass door
    for s in (-1, 1):
        for y in (-4.3, -1.8, 0.8, 2.6):
            w = 1.6 if y != 2.6 else 1.0
            p += side_window(s, s * cw / 2, y, 1.2, w, 1.1, bars=False, sill=False, t=0.08)
    front = window(0, 0.65, 1.2, 1.7, 0.0, out=0.05, transom=0.5)
    geo.move(front, (0, cy + cl / 2, 0))
    p += front
    # front deck: planters, bench, lifebuoy
    p.append(geo.box((3.6, 2.2, 0.06), (0, 4.75, 0.48), "plain.wood", name="deck"))
    for x in (-1.3, 1.3):
        p.append(geo.box((0.6, 0.6, 0.45), (x, 5.2, 0.73), "plain.wooddark", bevel=0.04, name="pot"))
        p.append(geo.ico(0.42, (x, 5.2, 1.15), "leaf", subdiv=2, jitter=0.12, seed=int(x * 10), name="plant"))
    p.append(geo.torus(0.3, 0.08, (cw / 2 + 0.03, 2.0, 1.4), "plain.red", rot=(0, 90, 0), segs=12, rsegs=6,
                       name="buoy"))
    # roof terrace: deck, striped loungers, parasol, plants, stove flue, string lights
    rz = 0.46 + ch + 0.17
    p.append(geo.box((cw - 0.3, 4.6, 0.06), (0.1, cy + 1.6, rz + 0.03), "plain.wood", name="rdeck"))
    for k in range(6):
        p.append(geo.box((cw - 0.3, 0.03, 0.01), (0.1, cy - 0.6 + k * 0.8, rz + 0.065), "plain.wooddark",
                         name="rplank"))
    for x in (0.2, 1.0):
        p.append(geo.box((0.6, 1.5, 0.12), (x, cy + 2.4, rz + 0.25), "plain.white", bevel=0.04, name="lounger"))
        p.append(geo.box((0.6, 0.6, 0.1), (x, cy + 1.75, rz + 0.45), "plain.white", rot=(-40, 0, 0), bevel=0.04,
                         name="loungerback"))
        for k in range(3):
            p.append(geo.box((0.62, 0.18, 0.13), (x, cy + 2.0 + k * 0.4, rz + 0.26), "plain.teal", bevel=0.03,
                             name="cushion"))
    p.append(geo.tube((0.6, cy + 3.3, rz), (0.6, cy + 3.3, rz + 1.8), 0.03, "plain.white", segs=5))
    for i in range(8):
        a0, a1 = math.tau * i / 8, math.tau * (i + 1) / 8
        p.append(geo.prism([(0, 0), (math.cos(a0) * 1.0, math.sin(a0) * 1.0), (math.cos(a1) * 1.0, math.sin(a1) * 1.0)],
                           0.05, (0.6, cy + 3.3, rz + 1.6), "plain.red" if i % 2 else "plain.white", plane="xy",
                           name="parasol"))
    p.append(geo.cyl(0.12, 0.8, (1.1, -4.6, rz + 0.4), "plain.dark", segs=8, name="flue"))
    p.append(geo.cyl(0.2, 0.08, (1.1, -4.6, rz + 0.84), "plain.dark", segs=8, name="fluecap"))
    for i, y in enumerate((-4.3, -3.3, -2.3)):
        p.append(geo.cyl(0.24, 0.32, (-1.1, y, rz + 0.16), "plain.brick", r2=0.28, segs=8, name="rpot"))
        p.append(geo.sphere(0.36, (-1.1, y, rz + 0.55), "leaf", segs=8, rings=5, name="rplant"))
        p.append(geo.sphere(0.09, (-1.0, y + 0.1, rz + 0.82), ("plain.red", "plain.yellow", "plain.pink")[i],
                            segs=6, rings=3, name="bloom"))
    for s_ in (-1, 1):  # string lights along the roof edges
        for k in range(9):
            y = cy - cl / 2 + 0.5 + k * (cl - 1.0) / 8
            p.append(geo.sphere(0.07, (s_ * (cw / 2 + 0.12), y, rz - 0.05 - 0.08 * math.sin(k * math.pi / 2) ** 2),
                                "lamp", segs=6, rings=4, name="bulb"))
    # flower boxes under the side windows
    for s_ in (-1, 1):
        for y in (-4.3, 0.8):
            fb = flower_box(0, 1.15, 1.2, 0.0, box="plain.wood", seed=int(y))
            geo.rotate_about(fb, (0, 0, 0), (0, 0, -90 * s_))
            geo.move(fb, (s_ * cw / 2, -s_ * 0 + y * 1, 0))
            p += fb
    return [util.static(p, "houseboat_a")]


def _mt(x, y, z):
    from mathutils import Matrix
    return Matrix.Translation((x, y, z))


@model("houseboat_b", "boats", dims={"y": (11.5, 12.6), "x": (3.8, 4.6)}, budget=3500)
def build_houseboat_b():
    mats.set_color("tint", "#7FB7A4")
    p = [hull(12.0, 4.0, 0.7, 0.6, "plain.green", bow=2.2, stern=0.6)]
    p.append(geo.prism([(-2.02, -5.4), (-1.78, -6.02), (1.78, -6.02), (2.02, -5.4), (2.02, 3.8), (0.9, 5.67),
                        (0, 6.02), (-0.9, 5.67), (-2.02, 3.8)], 0.12, (0, 0, 0.66), "plain.white", plane="xy",
                       name="rubbing"))
    # long cabin with curved roof
    cl, cw = 7.2, 3.3
    cy = -1.4
    p.append(geo.box((cw, cl, 1.3), (0, cy, 0.7 + 0.65), "tint", bevel=0.05, name="cabin"))
    roof = [(-cw / 2 - 0.12, 0)] + geo.arc_pts(0, 0, cw / 2 + 0.12, 180, 0, 8, ry=0.75)[1:-1] + [(cw / 2 + 0.12, 0)]
    p.append(geo.prism(roof, cl + 0.3, (0, cy, 2.0), "plain.red", cap_mat="plain.white", name="roof"))
    # portholes along the sides
    for s in (-1, 1):
        for i in range(5):
            y = cy - cl / 2 + 0.8 + i * 1.4
            p.append(geo.cyl(0.26, 0.08, (s * cw / 2, y, 1.4), "plain.white", rot=(0, 90, 0), segs=8, name="prim"))
            p.append(geo.cyl(0.18, 0.1, (s * cw / 2, y, 1.4), "window", rot=(0, 90, 0), segs=8, name="port"))
        # flower boxes
        p.append(geo.box((0.25, 4.0, 0.25), (s * (cw / 2 + 0.12), cy, 0.95), "plain.wood", name="fbox"))
        for i in range(5):
            p.append(geo.sphere(0.16, (s * (cw / 2 + 0.15), cy - 1.6 + i * 0.8, 1.12),
                                "plain.pink" if i % 2 else "plain.yellow", segs=6, rings=3, name="flower"))
    # wheelhouse at the stern
    p.append(geo.box((2.2, 1.6, 1.2), (0, -5.0 + 0.2, 0.7 + 1.3 + 0.6), "plain.white", bevel=0.05, name="wheelh"))
    p.append(geo.box((2.0, 1.62, 0.6), (0, -4.8, 0.7 + 1.3 + 0.75), "window", name="whglass"))
    p.append(geo.box((2.5, 1.9, 0.12), (0, -4.8, 0.7 + 1.3 + 1.26), "plain.green", bevel=0.03, name="whroof"))
    # bow deck: bike + plant + mast stub
    p.append(geo.cyl(0.08, 1.6, (0, 3.6, 1.5), "plain.wood", segs=8, name="mast"))
    p.append(geo.ico(0.45, (-0.8, 3.2, 1.15), "leaf", subdiv=2, jitter=0.15, seed=3, name="plant"))
    p.append(geo.box((0.6, 0.6, 0.4), (-0.8, 3.2, 0.9), "plain.wooddark", name="pot"))
    p.append(geo.torus(0.3, 0.08, (cw / 2 + 0.05, 1.5, 1.6), "plain.white", rot=(0, 90, 0), segs=12, rsegs=6,
                       name="buoy"))
    # stove pipe, bench + table on the bow, laundry line with colourful washing, flag on the mast
    p.append(geo.cyl(0.1, 0.9, (0.9, -2.5, 2.9), "plain.dark", segs=8, name="flue"))
    p.append(geo.cyl(0.18, 0.08, (0.9, -2.5, 3.36), "plain.dark", segs=8, name="fluecap"))
    p.append(geo.box((1.4, 0.45, 0.1), (0.6, 4.0, 1.12), "plain.wood", bevel=0.03, name="bench"))
    p.append(geo.cyl(0.32, 0.05, (0.7, 3.2, 1.2), "plain.white", segs=10, name="table"))
    p.append(geo.cyl(0.04, 0.5, (0.7, 3.2, 0.95), "plain.dark", segs=6, name="tleg"))
    p.append(geo.tube((0, 3.6, 2.2), (0, -0.7, 2.62), 0.012, "plain.white", segs=4))
    for k, m in enumerate(("plain.yellow", "plain.pink", "plain.white", "plain.blue", "plain.red")):
        y = 3.1 - k * 0.8
        z = 2.2 + (3.6 - y) / 4.3 * 0.42
        p.append(geo.box((0.04, 0.42, 0.5 - (k % 2) * 0.12), (0, y, z - 0.26), m, bevel=0.015, name="laundry"))
    p.append(geo.prism([(0, 0), (-0.8, 0.2), (0, 0.4)], 0.03, (0, 3.6, 2.0), "plain.red", plane="yz",
                       name="pennant"))
    return [util.static(p, "houseboat_b")]

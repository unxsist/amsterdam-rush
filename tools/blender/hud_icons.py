"""Tutorial "new mechanic" card + HUD icons, same 256² sticker pipeline as icons.py
(Cycles soft light, white rim + soft drop shadow).

icon_box icon_freshness icon_drift icon_bridge icon_rain icon_sun icon_rainbow
icon_vip icon_fragile icon_rush icon_traffic icon_map icon_trophy icon_lock
icon_umbrella  (loaded in game as Tex.icon("icon_box") etc.)

Glyph icons are built in the XZ plane facing -Y (front=True lights, FRONT-style
camera); object icons (box, bridge, car) face +Y and use the 3/4 ICON_EULER view.
"""
import math

import numpy as np
from mathutils import Vector

import gameplay
from icons import (FRONT_EULER, _arc, _blob, _drop_pts, _glb, _mat, _pillow, _pillow_y, _round_poly, _shot,
                   _sparkle_pts, _star_pts, _static, _sweep, _xform2, clock_parts)
from lib import brand, geo, mats, render
from lib.registry import icon


def _front(elev=14, yaw=-8):
    """Camera euler for glyph icons: looking along +Y, `elev` degrees from above."""
    return (math.radians(90 - elev), 0.0, math.radians(yaw))


def _cloud_pts(circles, center, zb=None, n=180, smooth=2):
    """Outline of a union of circles (cx, cz, r) as seen from `center` (cartoon
    cloud); zb flattens the belly, `smooth` passes round the clamp corners."""
    c0 = np.array(center, dtype=float)
    out = []
    for i in range(n):
        t = -math.pi + math.tau * i / n
        d = np.array((math.cos(t), math.sin(t)))
        best = 0.0
        for cx, cz, r in circles:
            m = np.array((cx, cz)) - c0
            b = float(d @ m)
            disc = b * b - (float(m @ m) - r * r)
            if disc >= 0:
                best = max(best, b + math.sqrt(disc))
        q = c0 + d * best
        if zb is not None:
            q[1] = max(q[1], zb)
        out.append((float(q[0]), float(q[1])))
    for _ in range(smooth):
        out = [((out[i - 1][0] + 2 * out[i][0] + out[(i + 1) % n][0]) / 4,
                (out[i - 1][1] + 2 * out[i][1] + out[(i + 1) % n][1]) / 4) for i in range(n)]
    return out


def _drop(x, z, s, mat, rot=0.0, y=0.0, front=0.42, back=0.3, shine=True):
    """Puffy teardrop (tip up) of height 2*s at (x, z), rotated `rot` degrees in XZ."""
    pts = _xform2(_drop_pts(), s, rot, (x, z))
    c = _xform2([(0, -0.3)], s, rot, (x, z))[0]
    p = [_pillow(pts, front * s, back * s, mat, center=c, p=2.0, rings=12, y=y, name="drop")]
    if shine:
        hx, hz = _xform2([(-0.3, -0.2)], s, rot, (x, z))[0]
        p.append(_blob((hx, _pillow_y(pts, front * s, hx, hz, c, 2.0, y) + 0.02 * s, hz),
                       (0.09 * s, 0.04 * s, 0.2 * s), rot=(0, -12 - rot, 0)))
    return p


def _bowl(bowl, rim, soup, scale=1.0):
    """Chunky soup bowl (lathe) around +Z, rim at z≈0.16*scale; returns parts."""
    prof = [(0, -0.6), (0.36, -0.6), (0.4, -0.54), (0.66, -0.4), (0.88, -0.14), (0.98, 0.1), (1.0, 0.16)]
    prof = [(r * scale, z * scale) for r, z in prof]
    return [geo.lathe(prof, (0, 0, 0), bowl, segs=48, shade="smooth", name="bowl"),
            geo.torus(1.0 * scale, 0.07 * scale, (0, 0, 0.16 * scale), rim, segs=48, rsegs=10, name="rim"),
            geo.cyl(0.95 * scale, 0.04 * scale, (0, 0, 0.17 * scale), soup, segs=48, name="soup")]


def _noodle_top(z, noodle, egg_w, yolk, green, pink, s=1.0):
    """Ramen toppings on a soup surface at height z (radius ≈0.9*s)."""
    p = []
    for i, (r, a0) in enumerate(((0.28, 0.2), (0.45, 1.6), (0.62, 3.1))):
        p.append(geo.torus(r * s, 0.05 * s, (0.08 * s, 0.05 * s, z + 0.03 * s), noodle, segs=32, rsegs=8,
                           arc=(a0, a0 + 4.0), name="noodle"))
    p.append(geo.sphere(0.24 * s, (-0.4 * s, -0.12 * s, z + 0.05 * s), egg_w, scale=(1, 1, 0.45), segs=24, rings=12,
                        name="egg"))
    p.append(geo.sphere(0.12 * s, (-0.4 * s, -0.14 * s, z + 0.12 * s), yolk, scale=(1, 1, 0.45), segs=16, rings=8,
                        name="yolk"))
    p.append(geo.cyl(0.17 * s, 0.07 * s, (0.42 * s, -0.25 * s, z + 0.04 * s), egg_w, segs=24, bevel=0.025 * s, seg=2,
                     name="naruto"))
    p.append(geo.torus(0.08 * s, 0.025 * s, (0.42 * s, -0.25 * s, z + 0.08 * s), pink, segs=16, rsegs=6, name="swirl"))
    for i in range(5):
        a = 3.6 + i * 0.42
        p.append(geo.cyl(0.06 * s, 0.05 * s, (math.cos(a) * 0.62 * s, math.sin(a) * 0.62 * s, z + 0.04 * s), green,
                         segs=12, name="onion"))
    return p


# --------------------------------------------------------------------------
# mechanics
# --------------------------------------------------------------------------
@icon("icon_box")
def icon_box(path):
    """Open delivery box (house colour) with three foods inside."""
    org = _mat("bx_orange", "#7C4DDB", rough=0.38, coat=0.35)
    liner = _mat("bx_liner", "#CBD3DE", rough=0.3, coat=0.3)
    W, D, H, t = 1.3, 0.9, 0.46, 0.12
    p = [geo.sweep2d(geo.rrect_pts(0, 0, W, D, 0.18, 4), geo.round_profile(t, H, 0.065, 3, 0.0), org, closed=True,
                     plane="xy", name="wall"),
         geo.box((W + 0.02, D + 0.02, 0.1), (0, 0, 0.05), org, bevel=0.03, seg=2, name="floor"),
         geo.box((W - 0.02, D - 0.02, 0.02), (0, 0, 0.11), liner, name="floorliner")]
    p += brand.mark_on((0, D / 2 + t - 0.004, 0.07), "+y", size=0.34, depth=0.03)
    # lid hinged at the back top edge, flung open
    L = D + 2 * t
    lid = [geo.box((W + 2 * t, L, 0.13), (0, L / 2, 0.065), org, bevel=0.06, seg=3, name="lid"),
           geo.box((W + 2 * t - 0.16, L - 0.16, 0.02), (0, L / 2, -0.005), _mat("bx_lidin", "#FFB45C", rough=0.4),
                   bevel=0.008, name="lidliner"),
           geo.box((0.24, L - 0.04, 0.04), (0, L / 2, 0.14), _mat("bx_stripe", "#FFFFFF", rough=0.4), bevel=0.018,
                   seg=2, name="stripe")]
    geo.rotate_about(lid, (0, 0, 0), (122, 0, 0))
    geo.move(lid, (0, -D / 2 - t + 0.02, H - 0.02))
    p += lid
    o = _static(p, "box")
    objs = [o]
    for name, loc, s in (("fries", (-0.36, -0.14, 0.08), 1.6), ("burger", (0.3, 0.08, 0.1), 1.3),
                         ("icecream", (-0.04, 0.16, 0.06), 1.35)):
        for f in _glb("food_" + name):
            if f.parent is None:
                f.location = Vector(loc)
                f.scale = (s, s, s)
            objs.append(f)
    return _shot(objs, path, euler=(math.radians(56), 0, math.radians(180 - 24)))


@icon("icon_freshness")
def icon_freshness(path):
    """Steaming noodle bowl with a little thermometer (keep it hot!)."""
    bowl = _mat("fr_bowl", "#FF5F57", rough=0.35, coat=0.5)
    rim = _mat("fr_rim", "#FFF4E2", rough=0.5)
    soup = _mat("fr_soup", "#FFB838", rough=0.4)
    noodle = _mat("fr_noodle", "#FFE07A", rough=0.45)
    egg = _mat("fr_egg", "#FFFDF5", rough=0.45)
    yolk = _mat("fr_yolk", "#FF9F1C", rough=0.35, coat=0.4)
    green = _mat("fr_onion", "#5FD068", rough=0.45)
    pink = _mat("fr_pink", "#FF7A9A", rough=0.45)
    steam = _mat("fr_steam", "#EAF3FF", rough=0.5, coat=0.2)
    glass = _mat("fr_glass", "#F4F8FF", rough=0.25, coat=0.6)
    red = _mat("fr_red", "#FF3D4A", rough=0.3, coat=0.6)
    navy = _mat("fr_navy", "#2F2C4A", rough=0.4)
    p = _bowl(bowl, rim, soup) + _noodle_top(0.19, noodle, egg, yolk, green, pink, 0.95)
    for x0, h, ph in ((-0.5, 0.75, 0.0), (-0.05, 0.95, 2.2), (0.4, 0.7, 0.9)):
        zs = np.linspace(0.42, 0.42 + h, 22)
        pts = [(x0 + 0.11 * math.sin((z - 0.42) / 0.62 * math.tau * 0.9 + ph), z) for z in zs]
        rs = [0.1 - 0.035 * j / (len(zs) - 1) for j in range(len(zs))]
        p.append(_sweep(pts, rs, steam, ry=0.8, y=-0.1, name="steam"))
    # thermometer leaning on the bowl's right side, in front of it
    th = [geo.limb((0, 0, -0.42), (0, 0, 0.78), 0.15, glass, segs=32, rings=16, name="tube"),
          geo.sphere(0.27, (0, 0, -0.55), red, segs=32, rings=16, name="bulb"),
          geo.limb((0, -0.09, -0.4), (0, -0.09, 0.42), 0.075, red, segs=16, rings=8, name="fill")]
    for k in range(4):
        z = -0.1 + 0.2 * k
        th.append(geo.limb((0.08, -0.12, z), (0.16, -0.06, z), 0.022, navy, segs=8, rings=4, name="tick"))
    th.append(_blob((-0.08, -0.15, 0.45), (0.035, 0.03, 0.18)))
    th.append(_blob((-0.12, -0.22, -0.48), (0.07, 0.04, 0.07)))
    geo.rotate_about(th, (0, 0, 0), (0, 16, 0))
    geo.move(th, (0.98, -0.95, 0.02))
    o = _static(p + th, "fresh")
    return _shot([o], path, euler=_front(24, -6), front=True)


@icon("icon_drift")
def icon_drift(path):
    """Leaning scooter wheel with speed swooshes, skid marks and a spark."""
    tyre = _mat("dr_tyre", "#3B3848", rough=0.55)
    hub = _mat("dr_hub", "#7C4DDB", rough=0.35, coat=0.45)
    cap = _mat("dr_cap", "#F4F6FA", rough=0.3, coat=0.4)
    navy = _mat("dr_navy", "#2F2C4A", rough=0.4)
    swoosh = _mat("dr_swoosh", "#5BC0FF", rough=0.35, coat=0.4)
    mark = _mat("dr_mark", "#4A4558", rough=0.6)
    spark = _mat("dr_spark", "#FFD83A", rough=0.3, coat=0.5)
    spark2 = _mat("dr_spark2", "#FF9A1F", rough=0.3, coat=0.5)
    w = [geo.torus(0.6, 0.25, (0, 0, 0), tyre, rot=(90, 0, 0), segs=64, rsegs=16, rscale=(1.0, 1.15), name="tyre"),
         geo.cyl(0.46, 0.42, (0, 0, 0), hub, rot=(90, 0, 0), segs=48, bevel=0.1, seg=3, name="hub"),
         geo.cyl(0.16, 0.12, (0, -0.24, 0), cap, rot=(90, 0, 0), segs=32, bevel=0.05, seg=2, name="cap")]
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        w.append(geo.sphere(0.055, (0.3 * math.cos(a), -0.22, 0.3 * math.sin(a)), navy, scale=(1, 0.6, 1),
                            segs=12, rings=6, name="lug"))
    for k in range(18):  # chunky tread blocks
        a = math.tau * k / 18
        b = geo.box((0.12, 0.42, 0.08), (0.86 * math.cos(a), 0, 0.86 * math.sin(a)), tyre, bevel=0.035, seg=2,
                    rot=(0, -math.degrees(a) + 90, 0), name="tread")
        w.append(b)
    w.append(_blob((-0.28, -0.3, 0.52), (0.14, 0.05, 0.06), rot=(0, 40, 0)))
    geo.rotate_about(w, (0, 0, 0), (0, 0, 24))     # show a bit of the side
    geo.rotate_about(w, (0, 0, -0.85), (0, 16, 0))  # lean into the drift
    geo.move(w, (0.25, 0, 0.2))
    wc = (0.48, 0.17)                               # wheel centre after lean + move
    p = w
    # speed swooshes trailing on the left
    for (r, a0, a1, rad) in ((1.08, 112, 196, 0.09), (1.36, 124, 186, 0.075)):
        pts = _arc(wc[0], wc[1], r, a0, a1, 24)
        rs = [rad * (0.35 + 0.65 * math.sin(math.pi * i / (len(pts) - 1)) ** 0.6) for i in range(len(pts))]
        p.append(_sweep(pts, rs, swoosh, ry=0.8, y=0.0, name="swoosh"))
    # two curvy skid marks behind the contact point
    for dz, dy in ((0.0, 0.1), (-0.17, -0.1)):
        pts = [(x, -0.7 + dz + 0.09 * math.sin((x + 1.2) * 2.4)) for x in np.linspace(-1.3, 0.2, 20)]
        rs = [0.06 * (0.45 + 0.55 * i / 19) for i in range(20)]
        p.append(_sweep(pts, rs, mark, ry=0.5, y=dy, name="skid"))
    # spark at the contact patch
    p.append(_pillow(_xform2(_sparkle_pts(), 0.3, 12, (0.62, -0.74)), 0.1, 0.06, spark, center=(0.62, -0.74),
                     y=-0.45, name="spark"))
    p.append(_pillow(_xform2(_sparkle_pts(), 0.15, -10, (0.98, -0.62)), 0.06, 0.04, spark2, center=(0.98, -0.62),
                     y=-0.4, name="spark"))
    o = _static(p, "drift")
    return _shot([o], path, euler=_front(12, -6), front=True)


@icon("icon_bridge")
def icon_bridge(path):
    """Little Amsterdam drawbridge with its deck raised over the canal."""
    water = _mat("br_water", "#4FB8F0", rough=0.2, coat=0.6)
    foam = _mat("br_foam", "#E9F7FF", rough=0.3)
    brick = _mat("br_brick", "#E0705A", rough=0.5)
    stone = _mat("br_stone", "#F3E3C3", rough=0.5)
    wood = _mat("br_wood", "#E8A35C", rough=0.45, coat=0.2)
    plank = _mat("br_plank", "#C97E3E", rough=0.5)
    white = _mat("br_white", "#FAFAF7", rough=0.4, coat=0.2)
    red = _mat("br_red", "#FF4D4A", rough=0.35, coat=0.4)
    lamp = _mat("br_lamp", "#FFD84A", rough=0.3, coat=0.5)
    p = [geo.box((1.6, 1.5, 0.3), (0, 0, 0.0), water, bevel=0.08, seg=3, name="water")]
    for x, w in ((-0.25, 0.3), (0.3, 0.22)):
        p.append(_sweep([(x - w, 0.0), (x, 0.0), (x + w, 0.0)], 0.03, foam, ry=1.0, name="wave"))
        geo.rotate_about(p[-1], (0, 0, 0), (90, 0, 0))
        geo.move(p[-1], (0, -0.25 + (0.4 if x > 0 else 0), 0.155))
    for sx in (-1, 1):
        p.append(geo.box((0.95, 1.55, 0.7), (sx * 1.2, 0, 0.2), brick, bevel=0.12, seg=3, name="quay"))
        p.append(geo.box((1.05, 1.65, 0.14), (sx * 1.2, 0, 0.6), stone, bevel=0.06, seg=3, name="cap"))
    # deck leaf hinged at the left quay edge, raised ~62°
    hinge = Vector((-0.74, 0, 0.68))
    leaf = [geo.box((1.5, 1.1, 0.14), (0.75, 0, 0.07), wood, bevel=0.05, seg=2, name="deck")]
    for k in range(4):
        leaf.append(geo.box((0.04, 1.0, 0.02), (0.25 + 0.33 * k, 0, 0.145), plank, name="plank"))
    for sy in (-1, 1):
        leaf.append(geo.limb((0.08, sy * 0.5, 0.3), (1.45, sy * 0.5, 0.3), 0.04, white, segs=10, rings=5, name="rail"))
        for x in (0.1, 0.75, 1.42):
            leaf.append(geo.limb((x, sy * 0.5, 0.1), (x, sy * 0.5, 0.3), 0.035, white, segs=8, rings=4, name="post"))
    geo.rotate_about(leaf, (0, 0, 0), (0, -62, 0))
    geo.move(leaf, hinge)
    p += leaf
    # white portal with balance beams on the left quay
    for sy in (-1, 1):
        p.append(geo.limb((-1.42, sy * 0.62, 0.67), (-1.42, sy * 0.62, 1.95), 0.08, white, segs=12, rings=6,
                          name="mast"))
        p.append(geo.limb((-2.0, sy * 0.62, 1.55), (-0.42, sy * 0.62, 2.45), 0.075, white, segs=12, rings=6,
                          name="beam"))
        p.append(geo.limb((-0.45, sy * 0.55, 2.42), (-0.1, sy * 0.5, 2.0), 0.03, white, segs=8, rings=4,
                          name="rod"))
    p.append(geo.limb((-1.42, -0.62, 1.95), (-1.42, 0.62, 1.95), 0.07, white, segs=12, rings=6, name="cross"))
    # closed red/white barrier + light on the right quay
    p.append(geo.limb((0.98, -0.62, 0.67), (0.98, -0.62, 1.2), 0.06, white, segs=10, rings=5, name="bpost"))
    p.append(geo.sphere(0.11, (0.98, -0.62, 1.28), red, segs=16, rings=8, name="light"))
    p.append(geo.sphere(0.07, (0.98, -0.72, 1.3), lamp, segs=12, rings=6, name="glow"))
    for k in range(5):
        p.append(geo.limb((0.98 + 0.0, -0.62 + 0.25 * k, 0.95), (0.98, -0.62 + 0.25 * (k + 1), 0.95), 0.05,
                          red if k % 2 == 0 else white, segs=10, rings=5, name="arm"))
    o = _static(p, "bridge")
    return _shot([o], path, euler=(math.radians(62), 0, math.radians(180 + 30)))


# --------------------------------------------------------------------------
# weather
# --------------------------------------------------------------------------
RAIN_CLOUD = [(-0.62, -0.12, 0.42), (-0.12, 0.2, 0.56), (0.5, 0.02, 0.46), (0.06, -0.2, 0.4), (0.86, -0.2, 0.3),
              (-0.95, -0.24, 0.28)]


@icon("icon_rain")
def icon_rain(path):
    """Soft blue-grey cloud with three fat raindrops."""
    cloud = _mat("rn_cloud", "#CAD6EA", rough=0.45, coat=0.3)
    drop = _mat("rn_drop", "#3FA9FF", rough=0.25, coat=0.7)
    c = (0.0, 0.0)
    pts = _cloud_pts(RAIN_CLOUD, c, zb=-0.38)
    p = [_pillow(pts, 0.42, 0.3, cloud, center=c, p=2.2, rings=16, name="cloud")]
    for hx, hz, sz in ((-0.3, 0.45, (0.2, 0.06, 0.09)), (-0.62, 0.22, (0.07, 0.05, 0.06))):
        p.append(_blob((hx, _pillow_y(pts, 0.42, hx, hz, c, 2.2) + 0.04, hz), sz, rot=(0, 30, 0)))
    for x, z, s in ((-0.5, -0.78, 0.2), (0.08, -0.92, 0.22), (0.62, -0.74, 0.18)):
        p += _drop(x, z, s, drop, rot=-14, y=-0.1)
    o = _static(p, "rain", rot=(0, -4, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("icon_sun")
def icon_sun(path):
    """Puffy sun: glossy yellow disc ringed by soft orange rays."""
    core = _mat("sn_core", "#FFD23A", rough=0.3, coat=0.55)
    ray = _mat("sn_ray", "#FFA51F", rough=0.35, coat=0.5)
    circ = _arc(0, 0, 0.62, 0, 360, 96)[:-1]
    p = [_pillow(circ, 0.36, 0.24, core, center=(0, 0), p=2.0, rings=16, name="core")]
    tri = _round_poly([(-0.19, 0.0), (0.19, 0.0), (0.0, 0.34)], [0.06, 0.06, 0.1], 6)
    for k in range(8):
        a = 90 + 45 * k
        pts = _xform2(tri, 1.0, a - 90, (0.74 * math.cos(math.radians(a)), 0.74 * math.sin(math.radians(a))))
        cc = (0.84 * math.cos(math.radians(a)), 0.84 * math.sin(math.radians(a)))
        p.append(_pillow(pts, 0.14, 0.1, ray, center=cc, p=2.0, rings=8, y=0.04, name="ray"))
    p.append(_blob((-0.28, _pillow_y(circ, 0.36, -0.28, 0.3, (0, 0), 2.0) + 0.04, 0.3), (0.17, 0.06, 0.1),
                   rot=(0, 40, 0)))
    p.append(_blob((-0.47, _pillow_y(circ, 0.36, -0.47, 0.08, (0, 0), 2.0) + 0.03, 0.08), (0.06, 0.04, 0.06)))
    o = _static(p, "sun", rot=(0, -6, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("icon_rainbow")
def icon_rainbow(path):
    """Five-band puffy rainbow arching between two little clouds."""
    cols = ("#FF4D5E", "#FF9A1F", "#FFD83A", "#5FD068", "#3FA9FF")
    p = []
    r0, w = 1.0, 0.085
    for i, h in enumerate(cols):
        m = _mat("rb_%d" % i, h, rough=0.3, coat=0.5)
        r = r0 - 2 * w * i
        p.append(_sweep(_arc(0, -0.35, r, 0, 180, 64), w * 1.04, m, segs=20, ry=0.9, caps=False, name="band"))
    cloud = _mat("rb_cloud", "#EEF3FB", rough=0.4, coat=0.3)
    for sx in (-1, 1):
        cx = sx * (r0 - 2 * w * 2)
        circ = [(cx - 0.24, -0.42, 0.2), (cx + 0.02, -0.3, 0.27), (cx + 0.27, -0.44, 0.19)]
        pts = _cloud_pts(circ, (cx, -0.4), zb=-0.58)
        p.append(_pillow(pts, 0.3, 0.22, cloud, center=(cx, -0.42), p=2.2, rings=12, y=-0.08, name="cloud"))
        p.append(_blob((cx - 0.1, _pillow_y(pts, 0.3, cx - 0.1, -0.22, (cx, -0.42), 2.2, -0.08) + 0.03, -0.22),
                       (0.1, 0.04, 0.05), rot=(0, 30, 0)))
    p.append(_blob((-0.62, -0.2, 0.42), (0.13, 0.04, 0.05), rot=(0, 52, 0)))
    o = _static(p, "rainbow", rot=(0, -4, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("icon_umbrella")
def icon_umbrella(path):
    """Open striped umbrella (coral / white) with a J handle and two raindrops."""
    red = _mat("um_red", "#FF5A5F", rough=0.35, coat=0.45)
    white = _mat("um_white", "#FFFFFF", rough=0.4, coat=0.3)
    wood = _mat("um_wood", "#A8623A", rough=0.4, coat=0.4)
    metal = _mat("um_metal", "#C7D2DE", rough=0.3, coat=0.3)
    drop = _mat("um_drop", "#3FA9FF", rough=0.25, coat=0.7)
    cano, tips, apex = gameplay.canopy(R=1.0, z_rim=0.15, dome=0.52, n=8, k=10, rings=14, inner_rings=6, thick=0.05,
                                       mats_=(red, white), sag=0.06, scallop=0.1)
    p = [cano, geo.limb((0, 0, -0.95), (0, 0, apex), 0.035, metal, segs=12, rings=6, name="shaft"),
         geo.sphere(0.07, (0, 0, apex + 0.05), white, scale=(1, 1, 1.3), segs=16, rings=8, name="finial")]
    for t in tips:
        p.append(geo.sphere(0.045, t + Vector((0, 0, -0.02)), white, segs=12, rings=6, name="tip"))
    hook = [(0.0, -0.75), (0.0, -1.1)] + [(0.17 - 0.17 * math.cos(a), -1.1 - 0.17 * math.sin(a))
                                          for a in np.linspace(0, math.pi, 14)][1:] + [(0.34, -1.0)]
    p.append(_sweep(hook, 0.075, wood, segs=16, name="handle"))
    p.append(geo.cyl(0.07, 0.08, (0, 0, -0.72), metal, segs=24, bevel=0.02, seg=2, name="ferrule"))
    p.append(_blob((-0.45, -0.75, 0.42), (0.16, 0.05, 0.07), rot=(28, 30, 0)))
    geo.rotate_about(p, (0, 0, 0), (-14, -16, 0))
    p += _drop(-0.98, 0.95, 0.15, drop, rot=-14, y=-0.2)
    p += _drop(1.02, 0.55, 0.12, drop, rot=-14, y=-0.2)
    o = _static(p, "umbrella")
    return _shot([o], path, euler=_front(16, -6), front=True)


# --------------------------------------------------------------------------
# orders
# --------------------------------------------------------------------------
@icon("icon_vip")
def icon_vip(path):
    """Golden crown: five ball-tipped points, glossy gems, red velvet cap."""
    gold = _mat("vp_gold", "#FFC52E", rough=0.28, coat=0.65)
    deep = _mat("vp_deep", "#F0A21B", rough=0.3, coat=0.5)
    velvet = _mat("vp_velvet", "#E8384F", rough=0.6)
    gems = [_mat("vp_ruby", "#FF3D6A", rough=0.15, coat=0.9), _mat("vp_sapph", "#3F86FF", rough=0.15, coat=0.9),
            _mat("vp_emer", "#2FD08A", rough=0.15, coat=0.9)]
    spk = _mat("vp_spark", "#FFE45C", rough=0.3, coat=0.4)
    shell, tips = gameplay.crown_shell(r=0.72, flare=0.12, hb=0.5, hp=0.55, n=5, per=24, thick=0.1, mat=gold)
    p = [shell, geo.torus(0.76, 0.12, (0, 0, 0.1), deep, segs=72, rsegs=16, name="rim"),
         geo.sphere(0.66, (0, 0, 0.35), velvet, scale=(1, 1, 0.75), segs=40, rings=20, name="cap"),
         geo.sphere(0.12, (0, 0, 0.86), gold, segs=20, rings=10, name="capball")]
    for t in tips:
        p.append(geo.sphere(0.13, t + Vector((0, 0, 0.09)), gold, segs=24, rings=12, name="ball"))
    for m in range(5):
        a = math.pi / 2 + math.tau * m / 5
        rr = 0.72 + 0.12 * 0.32 / 1.05 + 0.04
        c = Vector((rr * math.cos(a), rr * math.sin(a), 0.33))
        p.append(geo.sphere(0.12 if m == 0 else 0.1, c, gems[m % 3] if m else gems[0], scale=(0.55, 1.0, 1.2),
                            rot=(0, 0, math.degrees(a)), segs=20, rings=10, name="gem"))
    for o in p:
        o.data.transform(geo.to_matrix((0, 0, 0), (0, 0, 180)))   # front point -> -Y (camera)
    p.append(_blob((-0.42, -0.72, 0.6), (0.06, 0.04, 0.16), rot=(0, 10, 0)))
    p.append(_blob((0.0, -0.98, 0.36), (0.035, 0.02, 0.05)))
    for (x, z, s) in ((1.0, 1.15, 0.26), (1.22, 0.75, 0.13), (-1.05, 0.95, 0.15)):
        p.append(_pillow(_xform2(_sparkle_pts(), s, 0, (x, z)), 0.09 * s / 0.26, 0.05, spk, center=(x, z), y=-0.2,
                         name="sparkle"))
    o = _static(p, "vip", rot=(0, -5, 0))
    return _shot([o], path, euler=_front(22, -6), front=True)


@icon("icon_fragile")
def icon_fragile(path):
    """Wobbly ramen bowl tipping over, broth drops spilling, wobble marks."""
    bowl = _mat("fg_bowl", "#FF5F57", rough=0.35, coat=0.5)
    rim = _mat("fg_rim", "#FFF4E2", rough=0.5)
    soup = _mat("fg_soup", "#FFB838", rough=0.3, coat=0.4)
    noodle = _mat("fg_noodle", "#FFE07A", rough=0.45)
    egg = _mat("fg_egg", "#FFFDF5", rough=0.45)
    yolk = _mat("fg_yolk", "#FF9F1C", rough=0.35, coat=0.4)
    green = _mat("fg_onion", "#5FD068", rough=0.45)
    pink = _mat("fg_pink", "#FF7A9A", rough=0.45)
    navy = _mat("fg_navy", "#2F2C4A", rough=0.4)
    p = _bowl(bowl, rim, soup) + _noodle_top(0.19, noodle, egg, yolk, green, pink, 0.95)
    p.append(_blob((-0.62, -0.75, -0.05), (0.16, 0.06, 0.1), rot=(0, 30, 0)))
    geo.rotate_about(p, (0, 0, -0.6), (0, 20, 0))      # tipping to the right
    # broth spilling off the low (right) rim
    for x, z, s, r in ((1.42, -0.12, 0.17, 40), (1.62, -0.5, 0.13, 25), (1.3, -0.7, 0.1, 15)):
        p += _drop(x, z, s, soup, rot=r, y=-0.3, shine=True)
    # wobble marks either side
    for sx, x0 in ((-1, -0.92), (1, 1.12)):
        for k, r in enumerate((0.26, 0.46)):
            a0, a1 = (145, 215) if sx < 0 else (-35, 35)
            p.append(_sweep(_arc(x0 - sx * 0.3, 0.62 - 0.05 * k * sx, r, a0, a1, 12), 0.055, navy, ry=0.6, y=-0.2,
                            name="wobble"))
    o = _static(p, "fragile")
    return _shot([o], path, euler=_front(26, -6), front=True)


@icon("icon_rush")
def icon_rush(path):
    """Red alarm clock dashing to the right, speed lines trailing."""
    p = clock_parts()
    geo.rotate_about(p, (0, 0, 0), (0, 14, 0))
    line = _mat("ru_line", "#5BC0FF", rough=0.35, coat=0.4)
    for z, x0, x1 in ((0.45, -1.85, -1.05), (0.0, -2.1, -1.15), (-0.45, -1.8, -1.0)):
        p.append(_sweep([(x0, z), (x1, z)], [0.06, 0.1], line, ry=0.8, y=0.1, name="speed"))
    for sx in (-1, 1):  # ringing marks over the bells
        c = (sx * 0.86 + 0.25, 1.15)
        p.append(_sweep(_arc(c[0] - sx * 0.2, c[1] - 0.2, 0.32, 60 if sx > 0 else 120, 20 if sx > 0 else 160, 10),
                        0.045, _mat("ru_ring", "#2F2C4A", rough=0.4), ry=0.6, y=0.0, name="ring"))
    o = _static(p, "rush", rot=(0, -4, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("icon_traffic")
def icon_traffic(path):
    """The bubbly city hatchback (game model), friendly face forward."""
    objs = _glb("car_hatch")
    m = next((mm for o in objs if o.type == "MESH" for s in o.material_slots
              for mm in [s.material] if mm and mm.name.split(".")[0] == "tint"), None)
    if m is not None:
        render.set_base_color(m, mats.hex_to_linear("#4FB7F2"))
    return _shot(objs, path, euler=(math.radians(64), 0, math.radians(180 - 36)))


@icon("icon_map")
def icon_map(path):
    """Three-panel folded city map with a river, park, dashed route and a red pin."""
    paper = _mat("mp_paper", "#FFF3D6", rough=0.5)
    park = _mat("mp_park", "#7FD06A", rough=0.45)
    river = _mat("mp_river", "#5BC0FF", rough=0.3, coat=0.4)
    road = _mat("mp_road", "#FFC86B", rough=0.45)
    route = _mat("mp_route", "#FF6A3D", rough=0.4)
    pin = _mat("mp_pin", "#FF4A5A", rough=0.3, coat=0.6)
    white = _mat("mp_white", "#FFFFFF", rough=0.4)
    X = [-1.0, -1 / 3, 1 / 3, 1.0]
    Y = [0.0, 0.24, 0.0, 0.24]

    def yat(x):
        return float(np.interp(x, X, Y))

    panels = []
    for i in range(3):
        w = X[i + 1] - X[i]
        b = geo.box((w - 0.012, 0.06, 1.5), ((X[i] + X[i + 1]) / 2, 0.0, 0.0), paper, bevel=0.025, seg=2,
                    name="panel")
        panels.append(b)
    deco = []
    deco.append(_pillow(_arc(-0.62, 0.32, 0.25, 0, 360, 40, rz=0.2)[:-1], 0.025, 0.01, park, y=-0.03, name="park"))
    deco.append(_pillow(_arc(0.2, -0.45, 0.22, 0, 360, 40, rz=0.16)[:-1], 0.025, 0.01, park, y=-0.03, name="park"))
    rv = [(x, -0.05 + 0.18 * math.sin(x * 2.8)) for x in np.linspace(-0.98, 0.98, 60)]
    deco.append(_sweep(rv, 0.07, river, ry=0.25, y=-0.03, caps=False, name="river"))
    for pts in ([(-0.2, 0.74), (-0.2, -0.74)], [(-0.98, 0.5), (0.98, 0.5)], [(-0.98, -0.55), (0.98, -0.55)]):
        xs = np.linspace(pts[0][0], pts[1][0], 40)
        zs = np.linspace(pts[0][1], pts[1][1], 40)
        deco.append(_sweep(list(zip(xs, zs)), 0.035, road, ry=0.25, y=-0.032, caps=False, name="road"))
    path_pts = [(-0.75, -0.55), (-0.45, -0.25), (-0.1, -0.2), (0.25, 0.1), (0.52, 0.2)]
    seg = []
    for a, b in zip(path_pts[:-1], path_pts[1:]):
        for t in np.linspace(0, 1, 3, endpoint=False):
            seg.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    for x, z in seg:
        deco.append(geo.sphere(0.045, (x, -0.05, z), route, scale=(1, 0.5, 1), segs=12, rings=6, name="dot"))
    flat = panels + deco
    geo.deform(flat, lambda v: Vector((v.x, v.y + yat(v.x), v.z)))
    # map pin standing on the destination
    tip = (0.55, 0.2)
    pp = [(0.0, -1.0)] + [(0.62 * math.cos(math.radians(a)), 0.25 + 0.62 * math.sin(math.radians(a)))
                          for a in np.linspace(-38, 218, 48)]
    pp = _round_poly(pp, [0.08] + [0] * 48, 4)
    pp = _xform2(pp, 0.62, 0, (tip[0], tip[1] + 0.62))
    py = yat(tip[0]) - 0.32
    pc = (tip[0], tip[1] + 0.62 * 1.2)
    pin_p = [_pillow(pp, 0.26, 0.2, pin, center=pc, p=2.2, rings=14, y=py, name="pin")]
    pin_p.append(geo.sphere(0.16, (pc[0], py - 0.2, pc[1]), white, scale=(1, 0.4, 1), segs=24, rings=12,
                            name="hole"))
    pin_p.append(_blob((pc[0] - 0.2, py - 0.22, pc[1] + 0.2), (0.07, 0.03, 0.05), rot=(0, 40, 0)))
    o = _static(flat + pin_p, "map", rot=(0, -6, 0))
    return _shot([o], path, euler=_front(16, -6), front=True)


# --------------------------------------------------------------------------
# meta
# --------------------------------------------------------------------------
@icon("icon_trophy")
def icon_trophy(path):
    """Shiny gold cup with handles and a star, on a navy plinth with a gold plate."""
    gold = _mat("tr_gold", "#FFC52E", rough=0.25, coat=0.7)
    deep = _mat("tr_deep", "#E9971A", rough=0.3, coat=0.5)
    navy = _mat("tr_navy", "#33407A", rough=0.4, coat=0.3)
    star = _mat("tr_star", "#FFE45C", rough=0.3, coat=0.5)
    cup = [(0.0, 0.05), (0.16, 0.05), (0.36, 0.14), (0.54, 0.34), (0.66, 0.62), (0.72, 0.9), (0.76, 1.02),
           (0.72, 1.07), (0.64, 1.02), (0.0, 0.92)]
    p = [geo.lathe(cup, (0, 0, 0), gold, segs=64, shade="smooth",
                   mats_per_band=[gold, gold, gold, gold, gold, gold, gold, deep, deep], name="cup"),
         geo.lathe([(0.0, -0.42), (0.36, -0.42), (0.3, -0.36), (0.12, -0.28), (0.09, -0.05), (0.14, 0.06),
                    (0.0, 0.08)], (0, 0, 0), gold, segs=48, shade="smooth", name="stem"),
         geo.sphere(0.15, (0, 0, -0.12), gold, scale=(1, 1, 0.75), segs=32, rings=16, name="knot"),
         geo.box((1.0, 0.72, 0.38), (0, 0, -0.62), navy, bevel=0.1, seg=4, name="base"),
         geo.box((0.84, 0.6, 0.12), (0, 0, -0.38), navy, bevel=0.05, seg=3, name="base2"),
         geo.box((0.5, 0.05, 0.16), (0, -0.36, -0.63), deep, bevel=0.025, seg=2, name="plate")]
    for sx in (-1, 1):
        h = geo.torus(0.28, 0.07, (0, 0, 0), gold, rot=(90, 0, 0), segs=40, rsegs=12,
                      arc=(math.radians(-110), math.radians(110)) if sx > 0 else
                      (math.radians(70), math.radians(290)), name="handle")
        geo.move(h, (sx * 0.62, 0, 0.66))
        p.append(h)
    st = _round_poly(_star_pts(0.26, 0.12), 0.03, 4)
    s = _pillow(st, 0.07, 0.02, star, center=(0, 0), p=2.0, rings=8, name="star")
    geo.move(s, (0, -0.64, 0.6))
    p.append(s)
    p.append(_blob((-0.42, -0.6, 0.72), (0.06, 0.04, 0.18), rot=(0, 18, 0)))
    o = _static(p, "trophy", rot=(0, 0, -8))
    return _shot([o], path, euler=_front(14, -6), front=True)


@icon("icon_lock")
def icon_lock(path):
    """Chunky golden padlock with a silver shackle and a navy keyhole."""
    gold = _mat("lk_gold", "#FFC233", rough=0.3, coat=0.6)
    deep = _mat("lk_deep", "#F0A21B", rough=0.35, coat=0.4)
    metal = _mat("lk_metal", "#AEB9C8", rough=0.25, coat=0.5)
    navy = _mat("lk_navy", "#2F2C4A", rough=0.4)
    p = [geo.box((1.5, 0.62, 1.2), (0, 0, -0.38), gold, bevel=0.26, seg=5, name="body"),
         geo.torus(0.47, 0.14, (0, 0, 0.32), metal, rot=(90, 0, 0), segs=48, rsegs=14,
                   arc=(-0.06, math.pi + 0.06), name="shackle")]
    for sx in (-1, 1):
        p.append(geo.limb((sx * 0.47, 0, 0.33), (sx * 0.47, 0, 0.05), 0.14, metal, segs=24, rings=12, name="leg"))
    p.append(geo.box((1.3, 0.05, 0.08), (0, -0.31, 0.04), deep, bevel=0.03, seg=2, name="band"))
    hole = _arc(0, -0.3, 0.16, -60, 240, 32)
    hole = _round_poly(hole + [(-0.11, -0.66), (0.11, -0.66)], [0] * len(hole) + [0.04, 0.04], 3)
    p.append(_pillow(hole, 0.03, 0.02, navy, center=(0, -0.38), p=3.0, rings=6, y=-0.31, name="keyhole"))
    p.append(_blob((-0.52, -0.33, -0.08), (0.11, 0.03, 0.05), rot=(0, 25, 0)))
    p.append(_blob((-0.53, -0.12, 0.22), (0.03, 0.02, 0.09)))
    o = _static(p, "lock", rot=(0, -6, 0))
    return _shot([o], path, euler=_front(14, -8), front=True)

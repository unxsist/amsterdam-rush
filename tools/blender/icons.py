"""UI icons: 256x256 transparent "sticker" PNGs rendered with Cycles (soft light).

Every icon is rendered at 2x, framed tightly on its projected silhouette, then
post-processed into a sticker: white anti-aliased rim around the alpha
silhouette + a faint soft drop shadow, downsampled to 256x256 RGBA.

Names match scripts/tex.gd: pizza ramen fries sushi icecream burger coin battery
house star scooter, plus emotes (emote_heart emote_happy emote_angry emote_wow
emote_music emote_sweat emote_question emote_star) and UI glyphs (streak clock
cold hot restaurant arrow). Tutorial-card / HUD icons (icon_*) live in hud_icons.py.
"""
import math
import os
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from lib import geo, mats, render, util
from lib.registry import ICONS, icon

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODELS = os.path.join(ROOT, "assets", "models")

ICON_EULER = (math.radians(58), 0.0, math.radians(180 - 28))
# frontal view for glyph icons built in the XZ plane facing -Y (slightly from above/left)
FRONT_EULER = (math.radians(90 - 12), 0.0, math.radians(-10))

OUT = 256          # final icon size
SS = 2             # supersampling factor for render + sticker pass
RIM = 6.0          # white outline radius (px at OUT)
SHADOW_DY = 3.0    # drop shadow offset down (px at OUT)
SHADOW_BLUR = 2.0  # drop shadow softness (px at OUT)
SHADOW_ALPHA = 0.28
SHADOW_RGB = (0.17, 0.14, 0.25)
PAD = 15.0         # px kept free around the subject so rim + shadow never clip
LIFT = 2.0         # px the subject sits above centre (room for the shadow below)
FILL = (OUT - 2 * PAD) / OUT


# --------------------------------------------------------------------------
# rendering + sticker post-process
# --------------------------------------------------------------------------
def _fit(cam, objs, fill=FILL, euler=ICON_EULER):
    """Point the ortho camera along `euler` and fit the projected vertices tightly."""
    from mathutils import Euler
    cam.rotation_euler = Euler(euler)
    bpy.context.view_layer.update()
    R = cam.rotation_euler.to_matrix()
    Rinv = np.array(R.transposed())
    pts = []
    for o in objs:
        if o.type != "MESH" or not o.data.vertices:
            continue
        n = len(o.data.vertices)
        co = np.empty(n * 3, dtype=np.float64)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(n, 3)
        mw = np.array(o.matrix_world)
        w = co @ mw[:3, :3].T + mw[:3, 3]
        pts.append(w @ Rinv.T)
    P = np.concatenate(pts)
    lo, hi = P.min(0), P.max(0)
    w, h = hi[0] - lo[0], hi[1] - lo[1]
    size = max(w, h) / fill
    cam.data.ortho_scale = size
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2 - size * LIFT / OUT, hi[2] + 50))
    cam.location = R @ c
    return cam


def _shift(a, dx, dy):
    """Shift a 2D array by integer pixels (positive dy = up in Blender's bottom-up rows)."""
    out = np.zeros_like(a)
    H, W = a.shape
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = a[ys, xs]
    return out


def _dilate(a, r):
    """Anti-aliased disc dilation of an alpha mask (distance-weighted max)."""
    ri = int(math.ceil(r + 1))
    H, W = a.shape
    p = np.pad(a, ri)
    out = np.zeros_like(a)
    for dy in range(-ri, ri + 1):
        for dx in range(-ri, ri + 1):
            wgt = min(1.0, r + 0.5 - math.hypot(dx, dy))
            if wgt <= 0:
                continue
            np.maximum(out, p[ri + dy:ri + dy + H, ri + dx:ri + dx + W] * wgt, out=out)
    return out


def _blur(a, r):
    """Cheap separable box blur, 3 passes (~gaussian)."""
    k = max(1, int(round(r)))
    for _ in range(3):
        for ax in (0, 1):
            p = np.pad(a, [(k + 1, k) if i == ax else (0, 0) for i in range(2)], mode="edge")
            c = np.cumsum(p, axis=ax)
            if ax == 0:
                a = (c[2 * k + 1:] - c[:-2 * k - 1]) / (2 * k + 1)
            else:
                a = (c[:, 2 * k + 1:] - c[:, :-2 * k - 1]) / (2 * k + 1)
    return a


def _sticker(src, dst):
    img = bpy.data.images.load(src)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    a = px[..., 3]
    pm = px[..., :3] * a[..., None]
    rim = _dilate(a, RIM * SS)
    rim = rim * rim * (3 - 2 * rim)  # smoothstep: crisp but still anti-aliased edge
    sh = _blur(_dilate(a, (RIM + 0.5) * SS), SHADOW_BLUR * SS)
    sh = _shift(sh, 0, -int(round(SHADOW_DY * SS))) * SHADOW_ALPHA
    # composite (premultiplied): shadow, white rim over it, subject on top
    C = np.empty((h, w, 3), dtype=np.float32)
    C[:] = np.array(SHADOW_RGB, dtype=np.float32) * sh[..., None]
    A = sh
    C = 1.0 * rim[..., None] + C * (1 - rim[..., None])
    A = rim + A * (1 - rim)
    C = pm + C * (1 - a[..., None])
    A = a + A * (1 - a)
    # downsample (box filter in premultiplied space)
    s = SS
    C = C.reshape(h // s, s, w // s, s, 3).mean((1, 3))
    A = A.reshape(h // s, s, w // s, s).mean((1, 3))
    rgb = np.where(A[..., None] > 1e-5, C / np.maximum(A[..., None], 1e-5), 0)
    out = np.concatenate([np.clip(rgb, 0, 1), np.clip(A, 0, 1)[..., None]], axis=2)
    oi = bpy.data.images.new("icon_out", w // s, h // s, alpha=True)
    oi.pixels = out.astype(np.float32).ravel()
    oi.filepath_raw = dst
    oi.file_format = "PNG"
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    oi.save()
    bpy.data.images.remove(oi)
    return dst


def _shot(objs, path, euler=ICON_EULER, fill=1.0, front=False, samples=40):
    """Render objs (tightly framed) and write a sticker icon to `path`.
    front=True: subject built facing -Y (glyph icons); lights are turned to match."""
    sc = render.setup_scene(res=(OUT * SS, OUT * SS), samples=samples, transparent=True)
    sc.view_settings.exposure = 0.15
    render.add_lights(strength=3.4)
    if front:
        for o in sc.objects:
            if o.type == "LIGHT":
                o.rotation_euler.z += math.pi
    cam = render._camera(ortho=True)
    _fit(cam, objs, FILL * fill, euler)
    tmp = os.path.join(tempfile.gettempdir(), "rush_icon_raw_%d.png" % os.getpid())
    render.render_to(tmp)
    _sticker(tmp, path)
    os.remove(tmp)
    return path


def _glb(name):
    return render.import_glb(os.path.join(MODELS, name + ".glb"))


def render_icon(name, path):
    return ICONS[name](path)


# --------------------------------------------------------------------------
# shape helpers (2D contours live in the XZ plane: x right, z up; front = -Y)
# --------------------------------------------------------------------------
def _mat(name, hexcol, rough=0.45, coat=0.0):
    """Icon material (plain.* role) with a bit more sheen than the in-game default."""
    m = mats.get("plain." + name, hexcol)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.12
    return "plain." + name


def _hl():
    """Pure white cartoon highlight material."""
    m = mats.get("plain.hl", "#FFFFFF")
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    b.inputs["Emission Strength"].default_value = 0.6
    return "plain.hl"


def _round_poly(pts, r, n=5):
    """Round each polygon corner with a quadratic bezier of size ~r."""
    out = []
    N = len(pts)
    for i in range(N):
        P = Vector(pts[i])
        A = Vector(pts[i - 1])
        B = Vector(pts[(i + 1) % N])
        rr = r[i] if isinstance(r, (list, tuple)) else r
        if rr <= 0:
            out.append(tuple(P))
            continue
        da = min(rr, 0.45 * (A - P).length)
        db = min(rr, 0.45 * (B - P).length)
        p0 = P + (A - P).normalized() * da
        p2 = P + (B - P).normalized() * db
        for k in range(n + 1):
            t = k / n
            q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * P + t * t * p2
            out.append((q.x, q.y))
    return out


def _xform2(pts, s=1.0, rot=0.0, off=(0, 0)):
    c, si = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    sx, sz = (s, s) if isinstance(s, (int, float)) else s
    return [(off[0] + c * x * sx - si * z * sz, off[1] + si * x * sx + c * z * sz) for x, z in pts]


def _polar(contour, center):
    """Return R(theta): boundary distance of a star-shaped contour from center."""
    cx, cz = center
    ang = np.array([math.atan2(z - cz, x - cx) for x, z in contour])
    rad = np.array([math.hypot(x - cx, z - cz) for x, z in contour])
    order = np.argsort(ang)
    ang, rad = ang[order], rad[order]
    return lambda t: float(np.interp(t, ang, rad, period=math.tau))


def _resample_polar(fn, center, n=200):
    cx, cz = center
    out = []
    for i in range(n):
        t = -math.pi + math.tau * i / n
        r = fn(t)
        out.append((cx + r * math.cos(t), cz + r * math.sin(t)))
    return out


def _centroid(contour):
    return (sum(p[0] for p in contour) / len(contour), sum(p[1] for p in contour) / len(contour))


def _pillow(contour, front, back=None, mat="plain.white", center=None, p=2.3, rings=12,
            y=0.0, name="pillow"):
    """Puffy 'inflated' shape: a star-shaped 2D contour (XZ) blown up into a
    soft pillow, `front` thick towards -Y and `back` towards +Y."""
    back = front if back is None else back
    cx, cz = center or _centroid(contour)
    rho = [math.sin(math.pi / 2 * i / rings) for i in range(1, rings + 1)]

    def h(r):
        return max(0.0, 1 - r ** p) ** (1 / p)

    bm = bmesh.new()

    def ring(r, yy):
        return [bm.verts.new((cx + r * (x - cx), y + yy, cz + r * (z - cz))) for x, z in contour]

    fr = [ring(r, -front * h(r)) for r in rho]           # last = equator (h=0)
    br = [ring(r, back * h(r)) for r in rho[:-1]] + [fr[-1]]
    n = len(contour)
    for rings_, pole in ((fr, bm.verts.new((cx, y - front, cz))), (br, bm.verts.new((cx, y + back, cz)))):
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((pole, rings_[0][j], rings_[0][k]))
        for i in range(len(rings_) - 1):
            A, B = rings_[i], rings_[i + 1]
            for j in range(n):
                k = (j + 1) % n
                bm.faces.new((A[j], B[j], B[k], A[k]))
    return geo.finish(bm, mat, name, shade="smooth")


def _pillow_y(contour, front, x, z, center=None, p=2.3, y=0.0):
    """Front surface Y of a _pillow at (x, z) (for sticking highlights on)."""
    c = center or _centroid(contour)
    R = _polar(contour, c)(math.atan2(z - c[1], x - c[0]))
    r = min(1.0, math.hypot(x - c[0], z - c[1]) / max(R, 1e-6))
    return y - front * max(0.0, 1 - r ** p) ** (1 / p)


def _sweep(pts, r, mat, segs=16, ry=1.0, y=0.0, caps=True, name="sweep"):
    """Round tube along a 2D polyline (XZ plane) with hemispherical end caps.
    r: radius or per-point list. ry squashes the tube depth (Y)."""
    P = [Vector((x, y, z)) for x, z in pts]
    n = len(P)
    rs = list(r) if isinstance(r, (list, tuple)) else [r] * n
    Y = Vector((0, 1, 0))
    bm = bmesh.new()
    angs = [math.tau * j / segs for j in range(segs)]

    def frame(i):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        return t, Vector((-t.z, 0, t.x))

    def ring(c, t, nr, rad):
        return [bm.verts.new(c + rad * (math.cos(b) * nr + ry * math.sin(b) * Y)) for b in angs]

    rings = []
    capn = 5
    if caps:
        t, nr = frame(0)
        rings.append([bm.verts.new(P[0] - t * rs[0])])
        for k in range(1, capn):
            ph = math.pi / 2 * k / capn
            rings.append(ring(P[0] - t * rs[0] * math.cos(ph), t, nr, rs[0] * math.sin(ph)))
    for i in range(n):
        t, nr = frame(i)
        rings.append(ring(P[i], t, nr, rs[i]))
    if caps:
        t, nr = frame(n - 1)
        for k in range(capn - 1, 0, -1):
            ph = math.pi / 2 * k / capn
            rings.append(ring(P[-1] + t * rs[-1] * math.cos(ph), t, nr, rs[-1] * math.sin(ph)))
        rings.append([bm.verts.new(P[-1] + t * rs[-1])])
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        for j in range(segs):
            k = (j + 1) % segs
            if len(A) == 1:
                bm.faces.new((A[0], B[j], B[k]))
            elif len(B) == 1:
                bm.faces.new((A[j], A[k], B[0]))
            else:
                bm.faces.new((A[j], A[k], B[k], B[j]))
    if not caps:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return geo.finish(bm, mat, name, shade="smooth")


def _arc(cx, cz, r, a0, a1, n=24, rz=None):
    return geo.arc_pts(cx, cz, r, a0, a1, n, rz)


def _bez(p0, p1, p2, n=12):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]


def _blob(loc, size, mat=None, rot=(0, 0, 0)):
    """Flattened ellipsoid (highlights, blush, eyes)."""
    return geo.sphere(1.0, loc, mat or _hl(), rot=rot, scale=size, segs=24, rings=12, name="blob")


def _wrap_sphere(obj, sx, sy, sz, cx=0.0, cz=0.0):
    """Features built with y=0 as 'skin' (negative = outward) -> stick onto the
    front of an ellipsoid with radii (sx, sy, sz) centred at the origin."""
    for v in obj.data.vertices:
        q = 1 - ((v.co.x - cx) / sx) ** 2 - ((v.co.z - cz) / sz) ** 2
        v.co.y += -sy * math.sqrt(max(q, 0.0))
    obj.data.update()
    return obj


def _static(parts, name, rot=None):
    o = util.static(parts, name)
    if rot:
        o.data.transform(geo.to_matrix((0, 0, 0), rot))
    return o


def _star_pts(R, r, n=5):
    pts = []
    for i in range(2 * n):
        a = math.pi / 2 + i * math.pi / n
        rr = R if i % 2 == 0 else r
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


def _heart_pts(n=160):
    pts = []
    for i in range(n):
        t = math.tau * i / n
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 16, z / 16))
    return pts


def _drop_pts(n=120, w=0.78):
    """Teardrop, tip up, bottom round; spans z -1..1."""
    return [(w * math.sin(t) * math.sin(t / 2) ** 1.2, math.cos(t)) for t in (math.tau * i / n for i in range(n))]


def _sparkle_pts(n=64, k=3.0):
    """4-point sparkle (astroid-like, concave sides)."""
    return [(math.copysign(abs(math.cos(t)) ** k, math.cos(t)), math.copysign(abs(math.sin(t)) ** k, math.sin(t)))
            for t in (math.tau * i / n for i in range(n))]


# --------------------------------------------------------------------------
# icons from the model .glb files
# --------------------------------------------------------------------------
FOOD_VIEW = {"pizza": (math.radians(40), 0.0, math.radians(180 - 20))}
for _f in ("pizza", "ramen", "fries", "sushi", "icecream", "burger"):
    icon(_f)((lambda f: (lambda path: _shot(_glb("food_" + f), path, euler=FOOD_VIEW.get(f, ICON_EULER))))(_f))


@icon("scooter")
def icon_scooter(path):
    objs = _glb("scooter")
    seat = bpy.data.objects["SeatSocket"].location.copy()
    for o in _glb("rider"):
        o.location += seat
        objs.append(o)
    return _shot(objs, path, euler=(math.radians(64), 0, math.radians(180 - 40)))


@icon("house")
def icon_house(path):
    objs = _glb("house_body_2")
    g = _glb("gable_bell")
    for o in g:
        o.location.z += 5.2
    return _shot(objs + g, path, euler=(math.radians(70), 0, math.radians(180 - 30)))


# --------------------------------------------------------------------------
# procedural icons
# --------------------------------------------------------------------------
@icon("coin")
def icon_coin(path):
    mats.get("plain.gold")
    mats.get("plain.coinrim", "#E09A1B")
    p = [geo.cyl(1.0, 0.24, (0, 0, 0), "plain.coinrim", segs=48, bevel=0.07, seg=3, name="coin"),
         geo.cyl(0.8, 0.27, (0, 0, 0), "plain.gold", segs=48, name="face")]
    star = _round_poly(_star_pts(0.5, 0.23), 0.05, 3)
    p.append(geo.prism(star, 0.32, (0, 0, -0.16), "plain.coinrim", plane="xy", name="star"))
    o = util.static(p, "coin")
    o.data.transform(geo.to_matrix((0, 0, 0), (75, 0, 20)))
    return _shot([o], path, euler=(math.radians(80), 0, math.radians(180)))


@icon("star")
def icon_star(path):
    mats.get("plain.gold")
    o = geo.prism(_star_pts(1.0, 0.48), 0.32, (0, 0, -0.16), "plain.gold", plane="xy", bevel=0.09, seg=2, name="star")
    # puff it up: push the centre forward
    for v in o.data.vertices:
        d = math.hypot(v.co.x, v.co.y)
        v.co.z *= 1.0 + max(0.0, 1.2 - d) * 1.4
    util.finalize(o)
    o.data.transform(geo.to_matrix((0, 0, 0), (78, 0, 12)))
    return _shot([o], path, euler=(math.radians(80), 0, math.radians(180)))


@icon("battery")
def icon_battery(path):
    mats.get("plain.battery", "#3A3F55")
    mats.get("plain.charge", "#5FD068")
    p = [geo.box((1.0, 0.6, 1.7), (0, 0, 0.85), "plain.battery", bevel=0.18, seg=3, name="shell"),
         geo.box((0.4, 0.3, 0.16), (0, 0, 1.75), "plain.metal", bevel=0.05, seg=2, name="tip")]
    for i in range(3):
        p.append(geo.box((0.74, 0.1, 0.38), (0, 0.27, 0.32 + i * 0.47), "plain.charge", bevel=0.06, seg=2,
                         name="cell"))
    bolt = [(-0.12, 0.42), (0.2, 0.42), (0.05, 0.08), (0.24, 0.08), (-0.14, -0.45), (-0.02, -0.05), (-0.22, -0.05)]
    p.append(geo.prism([(x * 1.1, z * 1.1) for x, z in bolt], 0.06, (0, 0.36, 0.85), "plain.white", name="bolt"))
    o = util.static(p, "battery")
    o.data.transform(geo.to_matrix((0, 0, 0), (0, 0, 18)))
    return _shot([o], path, euler=(math.radians(76), 0, math.radians(180 - 10)))


# ---- emotes ---------------------------------------------------------------
@icon("emote_heart")
def icon_emote_heart(path):
    red = _mat("heart", "#FF3D6A", rough=0.3, coat=0.6)
    c = (0, -0.12)
    pts = _heart_pts()
    p = [_pillow(pts, 0.52, 0.32, red, center=c, p=2.0, rings=16, name="heart")]
    hx, hz = -0.5, 0.42
    p.append(_blob((hx, _pillow_y(pts, 0.52, hx, hz, c, 2.0) + 0.04, hz), (0.17, 0.08, 0.11), rot=(0, 35, 0)))
    hx, hz = -0.72, 0.2
    p.append(_blob((hx, _pillow_y(pts, 0.52, hx, hz, c, 2.0) + 0.04, hz), (0.06, 0.05, 0.06)))
    o = _static(p, "heart", rot=(0, -8, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


def _face(col, name):
    """Round emoji face; returns (parts, (sx, sy, sz))."""
    S = (1.0, 0.82, 0.96)
    face = geo.sphere(1.0, (0, 0, 0), col, scale=S, segs=64, rings=32, name=name)
    return [face], S


@icon("emote_happy")
def icon_emote_happy(path):
    yel = _mat("face", "#FFD23A", rough=0.4, coat=0.3)
    dark = _mat("eye", "#3A2233", rough=0.4)
    mouth = _mat("mouth", "#7A2638", rough=0.5)
    tongue = _mat("tongue", "#FF7A8A", rough=0.5)
    blush = _mat("blush", "#FF8F8F", rough=0.6)
    p, S = _face(yel, "face")
    feats = []
    # closed happy eyes  ^ ^
    for sx in (-1, 1):
        feats.append(_sweep(_arc(sx * 0.36, 0.14, 0.17, 25, 155, 20), 0.07, dark, ry=0.6, y=-0.02, name="eye"))
    # wide open smile (D shape) + tongue
    sm = [(x, -0.12) for x in np.linspace(0.44, -0.44, 9)] + _arc(0, -0.12, 0.44, 180, 360, 28, rz=0.42)[1:-1]
    sm = _round_poly(sm, 0.06, 2)
    feats.append(_pillow(sm, 0.03, 0.1, mouth, center=(0, -0.3), p=4, rings=6, name="mouth"))
    feats.append(_pillow(_arc(0, -0.45, 0.22, 0, 360, 32, rz=0.11), 0.045, 0.05, tongue, name="tongue"))
    for f in feats:
        _wrap_sphere(f, *S)
    p += feats
    for sx in (-1, 1):
        x, z = sx * 0.66, -0.18
        yy = -S[1] * math.sqrt(max(0, 1 - x * x - (z / S[2]) ** 2))
        p.append(_blob((x, yy + 0.03, z), (0.16, 0.05, 0.1), blush, rot=(0, 0, sx * 35)))
    p.append(_blob((-0.42, -0.55, 0.58), (0.18, 0.06, 0.1), rot=(0, 40, 0)))
    o = _static(p, "happy", rot=(0, -6, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


def _vein(mat, s=1.0, off=(0, 0), y=0.0):
    """Manga anger mark: four inward-bent brackets."""
    out = []
    for k in range(4):
        pts = _arc(0.52, 0.52, 0.36, 180, 270, 14)
        pts = _xform2(pts, s, 90 * k, off)
        out.append(_sweep(pts, 0.085 * s, mat, ry=0.8, y=y, name="vein"))
    return out


@icon("emote_angry")
def icon_emote_angry(path):
    red = _mat("face", "#FF5A3D", rough=0.4, coat=0.3)
    dark = _mat("eye", "#3A1A26", rough=0.4)
    vein = _mat("vein", "#C8102E", rough=0.35, coat=0.4)
    p, S = _face(red, "face")
    feats = []
    for sx in (-1, 1):
        # furrowed brows slanting down to the middle
        feats.append(_sweep([(sx * 0.62, 0.42), (sx * 0.14, 0.2)], 0.085, dark, ry=0.6, y=-0.03, name="brow"))
        feats.append(_pillow(_arc(sx * 0.33, 0.02, 0.09, 0, 360, 24, rz=0.12), 0.05, 0.05, dark, name="eye"))
    # frown
    feats.append(_sweep(_arc(0, -0.62, 0.32, 40, 140, 20), 0.075, dark, ry=0.6, y=-0.02, name="frown"))
    for f in feats:
        _wrap_sphere(f, *S)
    p += feats
    p += _vein(vein, 0.5, (0.72, 0.72), y=-0.75)
    p.append(_blob((-0.45, -0.52, 0.6), (0.17, 0.06, 0.1), rot=(0, 40, 0)))
    o = _static(p, "angry", rot=(0, -4, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("emote_wow")
def icon_emote_wow(path):
    col = _mat("wow", "#FFA51F", rough=0.35, coat=0.5)
    bar = [(-0.18, -0.18), (0.18, -0.18), (0.31, 0.98), (-0.31, 0.98)]
    bar = _round_poly(bar, [0.16, 0.16, 0.3, 0.3], 10)
    p = [_pillow(bar, 0.34, 0.24, col, center=(0, 0.35), p=2.4, rings=14, name="bar"),
         geo.sphere(0.27, (0, 0, -0.58), col, scale=(1, 0.85, 1), segs=40, rings=20, name="dot")]
    p.append(_blob((-0.12, -0.33, 0.72), (0.06, 0.04, 0.16), rot=(0, 6, 0)))
    p.append(_blob((-0.09, -0.2, -0.47), (0.06, 0.04, 0.06)))
    o = _static(p, "wow", rot=(0, -8, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("emote_question")
def icon_emote_question(path):
    col = _mat("question", "#3F86FF", rough=0.35, coat=0.5)
    R = 0.2
    hook = _arc(0, 0.5, 0.42, 160, -40, 30)
    end = hook[-1]
    tail = _bez(end, (0.06, 0.12), (0.0, -0.06), 10)[1:] + [(0.0, -0.16)]
    pts = hook + tail
    rs = [R] * len(pts)
    p = [_sweep(pts, rs, col, segs=20, ry=0.85, name="hook"),
         geo.sphere(0.2, (0, 0, -0.56), col, scale=(1, 0.85, 1), segs=40, rings=20, name="dot")]
    p.append(_blob((-0.36, -0.15, 0.78), (0.11, 0.04, 0.06), rot=(0, 40, 0)))
    o = _static(p, "question", rot=(0, -8, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("emote_music")
def icon_emote_music(path):
    col = _mat("music", "#8A4DFF", rough=0.35, coat=0.5)
    heads = [(-0.42, -0.62), (0.5, -0.42)]
    tops = []
    p = []
    for i, (x, z) in enumerate(heads):
        p.append(geo.sphere(1.0, (x, 0, z), col, rot=(0, 22, 0), scale=(0.3, 0.2, 0.22), segs=40, rings=20,
                            name="head"))
        sx = x + 0.24
        top = 0.62 + 0.2 * i
        p.append(geo.limb((sx, 0, z + 0.02), (sx, 0, top), 0.075, col, segs=16, rings=8, name="stem"))
        tops.append((sx, top))
        p.append(_blob((x - 0.12, -0.18, z + 0.06), (0.08, 0.04, 0.05), rot=(0, 22, 0)))
    (x0, z0), (x1, z1) = tops
    beam = [(x0 - 0.075, z0 - 0.22), (x1 + 0.075, z1 - 0.22), (x1 + 0.075, z1 + 0.04), (x0 - 0.075, z0 + 0.04)]
    p.append(geo.prism(_round_poly(beam, 0.06, 3), 0.22, (0, 0, 0), col, bevel=0.05, seg=3, name="beam"))
    o = _static(p, "music", rot=(0, -6, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("emote_sweat")
def icon_emote_sweat(path):
    col = _mat("sweat", "#4CB8FF", rough=0.25, coat=0.7)
    pts = _drop_pts()
    c = (0, -0.3)
    p = [_pillow(pts, 0.45, 0.3, col, center=c, p=2.0, rings=16, name="drop")]
    hx, hz = -0.32, -0.15
    p.append(_blob((hx, _pillow_y(pts, 0.45, hx, hz, c, 2.0) + 0.04, hz), (0.09, 0.05, 0.2), rot=(0, -12, 0)))
    hx, hz = -0.34, -0.6
    p.append(_blob((hx, _pillow_y(pts, 0.45, hx, hz, c, 2.0) + 0.03, hz), (0.06, 0.04, 0.06)))
    o = _static(p, "sweat", rot=(0, 18, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("emote_star")
def icon_emote_star(path):
    gold = _mat("star", "#FFC52E", rough=0.3, coat=0.6)
    spk = _mat("sparkle", "#FFE45C", rough=0.3, coat=0.4)
    pts = _round_poly(_star_pts(1.0, 0.5), 0.13, 5)
    p = [_pillow(pts, 0.42, 0.26, gold, center=(0, 0), p=2.0, rings=16, name="star")]
    sp = _xform2(_sparkle_pts(), 0.2, 0, (-0.3, 0.3))
    p.append(_pillow(sp, 0.05, 0.05, _hl(), center=(-0.3, 0.3), y=_pillow_y(pts, 0.42, -0.3, 0.3, (0, 0), 2.0) + 0.02,
                     name="glint"))
    for (x, z, s) in ((0.92, 0.88, 0.3), (1.02, 0.42, 0.14)):
        p.append(_pillow(_xform2(_sparkle_pts(), s, 0, (x, z)), 0.1 * s / 0.3, 0.06, spk, center=(x, z),
                         y=-0.1, name="sparkle"))
    o = _static(p, "estar", rot=(0, -6, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


# ---- UI glyphs ------------------------------------------------------------
def _spline(ctrl, sharp=(), n=10):
    """Closed Catmull-Rom through ctrl points; indices in `sharp` become pointy tips."""
    P = [Vector(c) for c in ctrl]
    N = len(P)
    M = [Vector((0, 0)) if i in sharp else (P[(i + 1) % N] - P[i - 1]) * 0.5 for i in range(N)]
    out = []
    for i in range(N):
        a, b, ma, mb = P[i], P[(i + 1) % N], M[i], M[(i + 1) % N]
        for k in range(n):
            t = k / n
            h00, h10 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t
            h01, h11 = -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
            q = h00 * a + h10 * ma + h01 * b + h11 * mb
            out.append((q.x, q.y))
    return out


FLAME = [(0, -1.0), (0.56, -0.86), (0.82, -0.42), (0.8, 0.02), (0.66, 0.3), (0.78, 0.66), (0.44, 0.46),
         (0.3, 0.62), (0.06, 1.08), (-0.2, 0.7), (-0.4, 0.42), (-0.66, 0.6), (-0.74, 0.16), (-0.82, -0.3),
         (-0.58, -0.84)]
FLAME_TIPS = (5, 8, 11)
FLAME_IN = [(0, -1.0), (0.6, -0.8), (0.74, -0.3), (0.56, 0.2), (0.12, 0.98), (-0.3, 0.42), (-0.68, 0.1),
            (-0.72, -0.4), (-0.56, -0.84)]


@icon("streak")
def icon_streak(path):
    red = _mat("flame_r", "#FF4A2E", rough=0.4, coat=0.4)
    orn = _mat("flame_o", "#FF9A1F", rough=0.4, coat=0.4)
    yel = _mat("flame_y", "#FFE04A", rough=0.4, coat=0.4)
    outer = _spline(FLAME, FLAME_TIPS, 12)
    p = [_pillow(outer, 0.42, 0.3, red, center=(0, -0.3), rings=16, name="outer")]
    mid = _xform2(_spline(FLAME_IN, (4,), 12), 0.66, 0, (0.02, -0.3))
    p.append(_pillow(mid, 0.3, 0.1, orn, center=(0.02, -0.52), rings=14, y=-0.2, name="mid"))
    inner = _xform2(_drop_pts(120, 0.82), (0.34, 0.38), 4, (0.02, -0.58))
    p.append(_pillow(inner, 0.2, 0.1, yel, center=(0.02, -0.7), rings=12, y=-0.4, name="inner"))
    o = _static(p, "flame", rot=(0, -4, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


def clock_parts():
    """Red twin-bell alarm clock facing -Y (shared with hud_icons.icon_rush)."""
    body = _mat("clockbody", "#FF5446", rough=0.4, coat=0.4)
    face = _mat("clockface", "#FFF7E6", rough=0.6)
    navy = _mat("hand", "#2F2C4A", rough=0.4)
    bell = _mat("bell", "#FFC233", rough=0.3, coat=0.5)
    p = [geo.cyl(0.95, 0.5, (0, 0.12, 0), body, rot=(90, 0, 0), segs=64, bevel=0.14, seg=4, name="body"),
         geo.cyl(0.76, 0.1, (0, -0.15, 0), face, rot=(90, 0, 0), segs=64, name="face"),
         geo.torus(0.8, 0.09, (0, -0.16, 0), body, rot=(90, 0, 0), segs=64, rsegs=12, name="rim")]
    for k in range(12):
        a = math.tau * k / 12
        big = k % 3 == 0
        p.append(geo.sphere(0.065 if big else 0.035, (0.6 * math.sin(a), -0.2, 0.6 * math.cos(a)), navy,
                            scale=(1, 0.6, 1), segs=16, rings=8, name="tick"))
    p.append(geo.limb((0, -0.24, 0), (-0.3, -0.24, 0.17), 0.065, navy, segs=12, rings=6, name="hour"))
    p.append(geo.limb((0, -0.26, 0), (0.0, -0.26, 0.5), 0.05, navy, segs=12, rings=6, name="minute"))
    p.append(geo.sphere(0.09, (0, -0.3, 0), body, scale=(1, 0.7, 1), segs=16, rings=8, name="pin"))
    for sx in (-1, 1):
        b = geo.lathe([(0, 0), (0.3, 0), (0.29, 0.1), (0.24, 0.22), (0.13, 0.3), (0, 0.32)], (0, 0, 0), bell,
                      segs=32, shade="smooth", name="bell")
        b.data.transform(geo.to_matrix((sx * 0.56, 0.12, 0.72), (0, sx * 38, 0)))
        p.append(b)
        p.append(geo.sphere(0.07, (sx * 0.56 + sx * 0.32 * math.sin(math.radians(38)), 0.12,
                                   0.72 + 0.32 * math.cos(math.radians(38))), bell, segs=12, rings=6, name="knob"))
        p.append(geo.limb((sx * 0.48, 0.12, -0.72), (sx * 0.66, 0.12, -1.0), 0.09, navy, segs=12, rings=6,
                          name="foot"))
    p.append(geo.limb((0, 0.12, 0.9), (0, 0.12, 1.05), 0.05, navy, segs=10, rings=5, name="stalk"))
    p.append(geo.sphere(0.09, (0, 0.12, 1.08), navy, segs=12, rings=6, name="hammer"))
    p.append(_blob((-0.6, -0.28, 0.5), (0.12, 0.05, 0.06), rot=(0, 45, 0)))
    return p


@icon("clock")
def icon_clock(path):
    o = _static(clock_parts(), "clock", rot=(0, -4, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("cold")
def icon_cold(path):
    ice = _mat("ice", "#4FC6FF", rough=0.3, coat=0.6)
    pale = _mat("icepale", "#BDEBFF", rough=0.3, coat=0.4)
    p = []
    for k in range(6):
        a = math.radians(90 + 60 * k)
        d = (math.cos(a), math.sin(a))
        p.append(_sweep([(0, 0), (d[0] * 0.92, d[1] * 0.92)], 0.12, ice, ry=0.75, name="arm"))
        bx, bz = d[0] * 0.52, d[1] * 0.52
        for s in (-1, 1):
            b = a + s * math.radians(52)
            p.append(_sweep([(bx, bz), (bx + 0.32 * math.cos(b), bz + 0.32 * math.sin(b))], 0.09, ice, ry=0.75,
                            name="branch"))
    hexa = _round_poly([(0.32 * math.cos(math.radians(30 + 60 * k)), 0.32 * math.sin(math.radians(30 + 60 * k)))
                        for k in range(6)], 0.08, 3)
    p.append(_pillow(hexa, 0.18, 0.12, pale, center=(0, 0), y=-0.04, name="core"))
    o = _static(p, "snow", rot=(0, -6, 0))
    return _shot([o], path, euler=FRONT_EULER, front=True)


@icon("hot")
def icon_hot(path):
    bowl = _mat("bowl", "#2FB3D6", rough=0.35, coat=0.5)
    rim = _mat("bowlrim", "#FFF4E2", rough=0.5)
    soup = _mat("soup", "#FFB838", rough=0.4)
    steam = _mat("steam", "#FF6A4D", rough=0.4, coat=0.3)
    prof = [(0, -0.6), (0.36, -0.6), (0.4, -0.54), (0.66, -0.4), (0.88, -0.14), (0.98, 0.1), (1.0, 0.16)]
    p = [geo.lathe(prof, (0, 0, 0), bowl, segs=48, shade="smooth", name="bowl"),
         geo.torus(1.0, 0.07, (0, 0, 0.16), rim, segs=48, rsegs=10, name="rim"),
         geo.cyl(0.95, 0.04, (0, 0, 0.17), soup, segs=48, name="soup")]
    # three wavy steam curls rising out of the bowl
    for i, (x0, h, ph) in enumerate(((-0.45, 0.8, 0.0), (0.0, 1.0, 2.2), (0.45, 0.8, 0.9))):
        zs = np.linspace(0.42, 0.42 + h, 22)
        pts = [(x0 + 0.11 * math.sin((z - 0.42) / 0.62 * math.tau * 0.9 + ph), z) for z in zs]
        rs = [0.095 - 0.03 * j / (len(zs) - 1) for j in range(len(zs))]
        p.append(_sweep(pts, rs, steam, ry=0.8, y=-0.25, name="steam"))
    o = _static(p, "hot")
    return _shot([o], path, euler=(math.radians(90 - 22), 0, math.radians(-8)), front=True)


@icon("restaurant")
def icon_restaurant(path):
    plate = _mat("plate", "#7FD0F2", rough=0.35, coat=0.5)
    inner = _mat("plateinner", "#FFF6E6", rough=0.5)
    metal = _mat("silver", "#C7D2DE", rough=0.25, coat=0.3)
    handle = _mat("handle", "#7C4DDB", rough=0.4, coat=0.4)
    prof = [(0, 0.0), (0.6, 0.0), (0.64, 0.03), (0.92, 0.13), (1.0, 0.15), (1.02, 0.11), (0.98, 0.05), (0.62, -0.08),
            (0.5, -0.1), (0, -0.1)]
    pl = geo.lathe(prof, (0, 0, 0), plate, segs=64, shade="smooth",
                   mats_per_band=[inner, inner, plate, plate, plate, plate, plate, plate, plate], name="plate")
    pl.data.transform(geo.to_matrix((0, 0.2, 0), (90, 0, 0)))
    p = [pl]
    fork = [geo.limb((0, 0, -0.98), (0, 0, -0.1), 0.13, handle, r1=0.1, segs=16, rings=8, name="fhandle"),
            geo.limb((0, 0, -0.15), (0, 0, 0.35), 0.08, metal, segs=12, rings=6, name="neck"),
            geo.box((0.48, 0.15, 0.24), (0, 0, 0.38), metal, bevel=0.07, seg=2, name="fhead")]
    for t in (-0.17, 0.0, 0.17):
        fork.append(geo.limb((t, 0, 0.42), (t, 0, 0.94), 0.062, metal, segs=10, rings=5, name="tine"))
    blade = [(-0.14, -0.1), (0.16, -0.1), (0.18, 0.55), (0.08, 0.9), (-0.02, 0.98), (-0.14, 0.92)]
    blade = _round_poly(blade, [0.02, 0.02, 0.1, 0.12, 0.08, 0.04], 5)
    knife = [geo.limb((0, 0, -0.98), (0, 0, -0.12), 0.13, handle, r1=0.1, segs=16, rings=8, name="khandle"),
             geo.prism(blade, 0.11, (0, 0, 0), metal, bevel=0.04, seg=2, name="blade")]
    for o in fork:
        o.data.transform(geo.to_matrix((0, -0.42, 0.02), (0, 38, 0)))
    for o in knife:
        o.data.transform(geo.to_matrix((0, -0.3, 0.02), (0, -38, 0)))
    p += fork + knife
    o = _static(p, "restaurant", rot=(0, 0, 0))
    return _shot([o], path, euler=(math.radians(90 - 14), 0, math.radians(-8)), front=True)


@icon("arrow")
def icon_arrow(path):
    face = _mat("arrow", "#7C4DDB", rough=0.35, coat=0.4)
    side = _mat("arrowside", "#FFA94D", rough=0.35, coat=0.4)
    pts = [(0, 1.0), (0.82, 0.16), (0.32, 0.16), (0.32, -1.0), (-0.32, -1.0), (-0.32, 0.16), (-0.82, 0.16)]
    pts = _round_poly(pts, [0.2, 0.14, 0.08, 0.14, 0.14, 0.08, 0.14], 6)
    o = geo.prism(pts, 0.55, (0, 0, 0), side, cap_mat=face, bevel=0.15, seg=5, name="arrow")
    util.finalize(o)
    gl = _mat("arrowgloss", "#FFD2A1", rough=0.3)
    hl = [geo.limb((-0.5, 0, 0.32), (-0.2, 0, 0.64), 0.04, gl, segs=12, rings=6, name="gloss"),
          geo.limb((-0.15, 0, -0.02), (-0.15, 0, -0.36), 0.035, gl, segs=12, rings=6, name="gloss")]
    for h in hl:
        h.data.transform(geo.to_matrix((0, -0.28, 0), (0, 0, 0), (1, 0.4, 1)))
    o = _static([o] + hl, "arrow")
    return _shot([o], path, euler=(math.radians(90 - 18), 0, math.radians(-6)), front=True)

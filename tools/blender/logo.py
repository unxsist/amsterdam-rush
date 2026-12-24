"""Shared helpers for the lettering: gradient materials, extruded text and
polygon meshes, layer renders and 2D compositing in numpy. `ui_renders.py`
draws the actual logo with them."""
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FONT_PATH = os.path.join(ROOT, "assets", "fonts", "LilitaOne-Regular.ttf")
OUT_DIR = os.path.join(ROOT, "assets", "ui")

W, H = 1400, 760          # final logo size
SS = int(os.environ.get("LOGO_SS", "2"))          # supersampling factor for the renders
SAMPLES = int(os.environ.get("LOGO_SAMPLES", "48"))

NAVY = "#1B2340"
NAVY_DEEP = "#10162B"
YELLOW = "#FFC93C"
BLUE = "#1E5BD8"


# --------------------------------------------------------------------------
# colour / material helpers
# --------------------------------------------------------------------------
def lin(h):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def grad_mat(name, stops, side, emit=0.55, rough=0.32, coat=0.6, side_lo=0.35, side_hi=0.92):
    """Face colour = vertical gradient over the object's face (object custom
    props gy0/gy1 give the local y range), sides/bevels blend to `side`.
    stops: [(pos, hex), ...] bottom -> top."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    a0 = N.new("ShaderNodeAttribute")
    a0.attribute_type = "OBJECT"
    a0.attribute_name = "gy0"
    a1 = N.new("ShaderNodeAttribute")
    a1.attribute_type = "OBJECT"
    a1.attribute_name = "gy1"
    mr = N.new("ShaderNodeMapRange")
    L.new(sep.outputs["Y"], mr.inputs["Value"])
    L.new(a0.outputs["Fac"], mr.inputs["From Min"])
    L.new(a1.outputs["Fac"], mr.inputs["From Max"])
    ramp = N.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], lin(stops[0][1])
    els[1].position, els[1].color = stops[-1][0], lin(stops[-1][1])
    for p, c in stops[1:-1]:
        e = els.new(p)
        e.color = lin(c)
    L.new(mr.outputs["Result"], ramp.inputs["Fac"])
    geo = N.new("ShaderNodeNewGeometry")
    sepn = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sepn.inputs[0])
    mr2 = N.new("ShaderNodeMapRange")
    mr2.inputs["From Min"].default_value = side_lo
    mr2.inputs["From Max"].default_value = side_hi
    L.new(sepn.outputs["Z"], mr2.inputs["Value"])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(mr2.outputs["Result"], mix.inputs["Factor"])
    mix.inputs["A"].default_value = lin(side)
    L.new(ramp.outputs["Color"], mix.inputs["B"])
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    L.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.12
    em = N.new("ShaderNodeEmission")
    L.new(mix.outputs["Result"], em.inputs["Color"])
    em.inputs["Strength"].default_value = emit
    add = N.new("ShaderNodeAddShader")
    L.new(bsdf.outputs["BSDF"], add.inputs[0])
    L.new(em.outputs["Emission"], add.inputs[1])
    L.new(add.outputs["Shader"], out.inputs["Surface"])
    return m


def flat_mat(name, col, side=None, emit=0.55, rough=0.35, coat=0.5):
    return grad_mat(name, [(0.0, col), (1.0, col)], side or col, emit, rough, coat)


# --------------------------------------------------------------------------
# geometry: everything is a 2D curve (text or polygon) extruded + bevelled,
# converted to a mesh, then sheared so the extrusion reads down-right.
# --------------------------------------------------------------------------
_FONT = None


def font():
    global _FONT
    if _FONT is None:
        _FONT = bpy.data.fonts.load(FONT_PATH)
    return _FONT


def _curve_to_mesh(cu, name):
    tmp = bpy.data.objects.new("tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    me.name = name
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    return me


def text_mesh(s, size=1.0, extrude=0.06, bevel=0.035, offset=0.0, res=3):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = s
    cu.font = font()
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = res
    cu.offset = offset
    cu.resolution_u = 6
    return _curve_to_mesh(cu, "txt_" + s)


def poly_mesh(loops, extrude=0.04, bevel=0.02, res=2, name="poly"):
    """loops: list of closed point lists [(x, y), ...]; inner loops become holes."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = res
    for pts in loops:
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    return _curve_to_mesh(cu, name)


def mesh_bounds(me):
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def shear(me, sx=0.18, sy=0.55):
    """Push the back of the extrusion down-right (oblique 3D look, camera is
    straight on)."""
    zt = max(v.co.z for v in me.vertices)
    for v in me.vertices:
        d = zt - v.co.z
        v.co.x += d * sx
        v.co.y -= d * sy
    me.update()


def obj(me, mat, layer, loc=(0, 0, 0), rot=0.0, scale=1.0, gy=None):
    o = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.clear()
    me.materials.append(mat)
    o.location = loc
    o.rotation_euler = (0, 0, math.radians(rot))
    o.scale = (scale, scale, scale)
    (x0, y0, _), (x1, y1, _) = mesh_bounds(me)
    o["gy0"], o["gy1"] = gy if gy else (y0, y1)
    o["layer"] = layer
    for p in me.polygons:
        p.use_smooth = True
    return o


def centered_text(s, **kw):
    """Text mesh re-centred on x, baseline at y=0. Returns mesh, width, (y0, y1)."""
    me = text_mesh(s, **kw)
    (x0, y0, _), (x1, y1, _) = mesh_bounds(me)
    cx = (x0 + x1) / 2
    for v in me.vertices:
        v.co.x -= cx
    me.update()
    return me, x1 - x0, (y0, y1)


# --------------------------------------------------------------------------
# 2D shapes
# --------------------------------------------------------------------------
def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(cx, cy, r, n=28, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(math.tau * i / n), cy + ry * math.sin(math.tau * i / n)) for i in range(n)]


def star4(cx, cy, r, k=0.22, n=8):
    """Four-point sparkle with concave sides."""
    pts = []
    for i in range(4):
        a = math.tau * i / 4 + math.pi / 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        for j in range(1, n):
            t = j / n
            b = a + t * math.tau / 4
            rr = r * (k + (1 - k) * ((2 * t - 1) ** 2) ** 1.6)
            pts.append((cx + rr * math.cos(b), cy + rr * math.sin(b)))
    return pts


def stroke(p0, p1, w0, w1, bend=0.0, n=14):
    """Tapered (comet) stroke from p0 (width w0, round end) to p1 (width w1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0)
    L = d.length
    t = d / L
    nrm = Vector((-t.y, t.x))
    left, right = [], []
    for i in range(n + 1):
        u = i / n
        c = p0 + d * u + nrm * bend * 4 * u * (1 - u)
        w = (w0 + (w1 - w0) * u) / 2
        left.append(c + nrm * w)
        right.append(c - nrm * w)
    cap = []
    for i in range(1, 8):
        a = math.pi * i / 8
        cap.append(p0 + (-t) * math.sin(a) * w0 / 2 + nrm * math.cos(a) * w0 / 2)
    pts = [tuple(p) for p in right[::-1]] + [tuple(p) for p in left]
    # round cap at p0 (between left[0] and right[0])
    pts = [tuple(p) for p in left[::-1]][:-1] + [tuple(left[0])] + [tuple(c) for c in cap] + \
          [tuple(right[0])] + [tuple(p) for p in right[1:]]
    return pts


# --------------------------------------------------------------------------
# scene
# --------------------------------------------------------------------------
def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.use_auto_tile = False   # no EXR tile buffers in /tmp (tmpfs can be small)
    sc.render.resolution_x = W * SS
    sc.render.resolution_y = H * SS
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.filter_size = 1.2
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"


def render_layer(objs, layer, tmpdir):
    for o in objs:
        o.hide_render = o.get("layer") != layer
    path = os.path.join(tmpdir, f"logo_{layer}.png")
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32) / 255.0  # top-down, straight


def shift(a, dy, dx):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


def dilate(a, r):
    """Round dilation of a float mask by r pixels (repeated small disks)."""
    if r <= 0:
        return a.copy()
    out = a.copy()
    step = 3
    left = r
    while left > 0:
        s = min(step, left)
        offs = [(dy, dx) for dy in range(-s, s + 1) for dx in range(-s, s + 1) if dy * dy + dx * dx <= s * s + 0.5]
        acc = out.copy()
        for dy, dx in offs:
            np.maximum(acc, shift(out, dy, dx), out=acc)
        out = acc
        left -= s
    return out


def erode(a, r):
    return 1.0 - dilate(1.0 - a, r)


def _box(a, r, axis):
    c = np.cumsum(np.pad(a, [(r + 1, r) if i == axis else (0, 0) for i in range(2)], mode="edge"),
                  axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(a, r):
    """~Gaussian blur (3 box passes per axis)."""
    r = max(1, int(round(r / 1.7)))
    for _ in range(3):
        a = _box(_box(a, r, 0), r, 1)
    return a


def over(dst, rgb, a):
    """Composite straight-alpha colour `rgb` (H,W,3 or 3) with alpha `a` over premultiplied dst."""
    a = a[..., None]
    dst[..., :3] = rgb * a + dst[..., :3] * (1 - a)
    dst[..., 3:4] = a + dst[..., 3:4] * (1 - a)


def outline_stack(dst, alpha, r, ext=(0, 0), col=NAVY, deep=NAVY_DEEP):
    """Navy outline (dilate by r) + back extrusion shifted by ext px (dy, dx)."""
    o = dilate(alpha, r)
    o = np.clip((o - 0.5) * 1.6 + 0.5, 0, 1) if r > 0 else o
    dy, dx = ext
    n = max(abs(dy), abs(dx))
    if n:
        e = np.zeros_like(o)
        for k in range(1, n + 1):
            np.maximum(e, shift(o, round(dy * k / n), round(dx * k / n)), out=e)
        over(dst, srgb(deep), e)
    over(dst, srgb(col), o)
    return o


def gloss(dst, alpha, inset, width, strength=0.55, fade_rows=None):
    """Soft white crescent along the upper-left inner edge of a layer."""
    inner = erode(alpha, inset)
    hl = inner * (1.0 - shift(inner, width, width // 2))
    hl = blur(hl, max(1, width // 4))
    if fade_rows is not None:
        hl *= fade_rows[:, None]
    over(dst, np.array([1.0, 1.0, 0.97], dtype=np.float32), np.clip(hl * strength, 0, 1))


def save_png(rgba, path, size):
    from PIL import Image
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), mode="RGBA")
    # resize in premultiplied space to avoid dark fringes
    arr = np.asarray(im).astype(np.float32) / 255
    pm = arr.copy()
    pm[..., :3] *= pm[..., 3:4]
    chans = [Image.fromarray(pm[..., i]).resize(size, Image.LANCZOS) for i in range(4)]
    out = np.stack([np.asarray(c, dtype=np.float32) for c in chans], axis=2)
    out = np.clip(out, 0, 1)
    a = out[..., 3:4]
    out[..., :3] = np.where(a > 1e-4, out[..., :3] / np.maximum(a, 1e-4), 0)
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), mode="RGBA").save(path, optimize=True)
    return path

"""UI key art for the v2 art direction (premium console look) -> assets/ui/:

    logo_v2.png (1400x700) + logo_v2_small.png (700x350)
        white rounded-italic "Amsterdam" on a bouncy baseline, warm light-grey extrusion,
        soft dark drop shadow, purple brush swoosh underline, letter-spaced "RUSH".
    rider_cheer.png / rider_wave.png / rider_scooter.png (1024x1024)
        the in-game rider (characters.rider_head + the jacket/trouser kit) standing and
        cheering (^^ eyes, big open smile, both fists up), waving, and riding the scooter
        (vehicles.build_scooter) in a dynamic lean. All rebuilt in-memory at high tessellation;
        nothing is exported, assets/models/*.glb are untouched.

    blender -b --factory-startup -P tools/blender/build_all.py -- --only ui_renders
    blender -b --factory-startup -P tools/blender/ui_renders.py                  (all)
    blender -b --factory-startup -P tools/blender/ui_renders.py -- logo,cheer    (subset:
        logo | cheer | wave | scooter)
    env: UI_SAMPLES (characters, default 192), UI_LOGO_SS (logo supersampling, default 2),
         UI_FONT=lilita (compare with Lilita One), UI_PREVIEW=1 (also writes previews of each PNG
         over a light and a dark backdrop to tools/blender/previews/ui_*.png)

Look: Cycles, soft big key light, warm orange rim from behind, cool weak fill, transparent
film; characters get a shadow-catcher floor so the PNG carries a soft contact shadow.
The logo font is Nunito at weight 900: Blender cannot pick a weight from the variable
assets/fonts/Nunito.ttf, so tools/blender/fonts/Nunito-Black.ttf is a static instance of it
(fontTools + skia-pathops: `instancer.instantiateVariableFont(TTFont("Nunito.ttf"), {"wght": 900},
overlap=OverlapMode.REMOVE)`; overlapping contours would break Blender's curve fill; OFL).
"""
import contextlib
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "ui")
PREV_DIR = os.path.join(HERE, "previews")

import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from lib import geo, mats, util  # noqa: E402
import characters as ch  # noqa: E402
import vehicles  # noqa: E402
import logo as lg  # noqa: E402  (material + 2D compositing helpers of logo.py)

SAMPLES = int(os.environ.get("UI_SAMPLES", "192"))
LOGO_SS = int(os.environ.get("UI_LOGO_SS", "2"))
FONT_FILES = {"nunito": os.path.join(HERE, "fonts", "Nunito-Black.ttf"),
              "lilita": os.path.join(ROOT, "assets", "fonts", "LilitaOne-Regular.ttf")}

ACCENT = "#7C4DDB"
SHADOW = "#1A1524"   # warm near-black for drop shadows


# ==========================================================================
# shared: render setup, lights, toy materials, camera fitting
# ==========================================================================
def setup_cycles(res, samples, transparent=True):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.use_auto_tile = False
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.render.filter_size = 1.2
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    return sc


def world(color="#C9D3E3", strength=0.45):
    w = bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*mats.hex_to_linear(color), 1)
    bg.inputs["Strength"].default_value = strength
    return w


def area_light(name, target, direction, dist, power, size, color):
    """Area light at target + direction*dist, aimed at target."""
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power
    ld.size = size
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    d = Vector(direction).normalized()
    o.location = Vector(target) + d * dist
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def key_lights(target, cam_dir, scale=1.0):
    """Soft key (camera-left, high), warm rim (behind, right), cool fill (camera-right, low).
    cam_dir: unit vector from the target towards the camera (horizontal part used)."""
    f = Vector((cam_dir.x, cam_dir.y, 0)).normalized()
    right = Vector((-f.y, f.x, 0))           # camera right, as seen from the camera
    up = Vector((0, 0, 1))
    k = scale * scale
    area_light("key", target, f * 0.9 - right * 0.8 + up * 1.0, 5.5 * scale, 300 * k, 4.0 * scale,
               (1.0, 0.95, 0.88))
    rim = area_light("rim", target, -f * 1.0 + right * 0.7 + up * 0.6, 4.5 * scale, 450 * k, 1.6 * scale,
                     (1.0, 0.66, 0.36))
    rim2 = area_light("rim2", target, -f * 1.0 - right * 0.8 + up * 0.4, 4.5 * scale, 110 * k, 1.6 * scale,
                      (1.0, 0.78, 0.55))
    fill = area_light("fill", target, f * 0.8 + right * 1.0 + up * 0.15, 5.0 * scale, 70 * k, 5.0 * scale,
                      (0.82, 0.88, 1.0))
    # small soft top light: a grounded contact shadow right under the feet / wheels
    area_light("top", target, up + f * 0.15, 4.0 * scale, 90 * k, 1.2 * scale, (1.0, 0.97, 0.92))
    for o in (rim, rim2, fill):   # only the key casts a (contact) shadow onto the catcher
        o.data.use_shadow = False


def _bsdf(m):
    return m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None


def toy_look():
    """Upgrade the flat preview materials to soft toy plastic (in-memory only)."""
    for m in bpy.data.materials:
        b = _bsdf(m)
        if b is None:
            continue
        n = m.name.split(".001")[0]
        role = n.split(".")[0]
        rough, coat, coat_r = 0.55, 0.0, 0.25
        if role in ("brand", "tint"):
            rough, coat, coat_r = 0.42, 0.35, 0.22
        elif role == "tint2" or n == "plain.navy":
            rough, coat = 0.6, 0.15
        elif role == "skin":
            rough = 0.5
            b.inputs["Subsurface Weight"].default_value = 0.12
            b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3)
            b.inputs["Subsurface Scale"].default_value = 0.04
        elif role == "hair":
            rough, coat = 0.5, 0.2
        elif n in ("plain.eye", "plain.mouth"):
            rough, coat, coat_r = 0.25, 1.0, 0.06
        elif n == "plain.mark":
            rough, coat = 0.35, 0.4
        elif n in ("plain.white", "plain.cream", "plain.seat"):
            rough, coat = 0.45, 0.2
        elif n == "plain.rubber":
            rough = 0.7
        elif role == "glass":
            rough, coat, coat_r = 0.08, 1.0, 0.03   # clean see-through (alpha, no refraction grain)
            b.inputs["Alpha"].default_value = 0.42
        elif role == "lamp":
            rough = 0.2
            b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value
            b.inputs["Emission Strength"].default_value = 1.2
        b.inputs["Roughness"].default_value = rough
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = coat_r


def shadow_catcher(z=0.0, size=30):
    o = geo.box((size, size, 0.02), (0, 0, z - 0.01), "plain.white", name="__catcher")
    o.is_shadow_catcher = True
    o["catcher"] = True
    return o


def look_camera(target, direction, lens=70):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 200
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    d = Vector(direction).normalized()
    cam.location = Vector(target) + d * 6.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return cam


def _verts(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        if o.type != "MESH" or o.get("catcher"):
            continue
        ev = o.evaluated_get(dg)
        mw = ev.matrix_world
        pts += [mw @ v.co for v in ev.data.vertices]
    return pts


def fit_camera(cam, objs, margin=1.06, crop_bottom=0.0, x_bias=0.0, iters=4):
    """Dolly + lens shift so every vertex fits the frame (perspective).
    crop_bottom: fraction of the subject's height allowed below the frame edge."""
    sc = bpy.context.scene
    pts = _verts(objs)
    fwd = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    cd = cam.data
    cd.shift_x = cd.shift_y = 0.0
    for _ in range(iters):
        bpy.context.view_layer.update()
        co = [world_to_camera_view(sc, cam, p) for p in pts]
        xs = [c.x for c in co]
        ys = [c.y for c in co]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        y0 += (y1 - y0) * crop_bottom
        span = max(x1 - x0, y1 - y0)
        dist = (cam.location - _centroid(pts)).length
        new = dist * span * margin
        cam.location -= fwd * (new - dist)
        bpy.context.view_layer.update()
        co = [world_to_camera_view(sc, cam, p) for p in pts]
        xs = [c.x for c in co]
        ys = [c.y for c in co]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        y0 += (y1 - y0) * crop_bottom
        cd.shift_x += ((x0 + x1) / 2 - 0.5 - x_bias)
        cd.shift_y += ((y0 + y1) / 2 - 0.5)
    return cam


def _centroid(pts):
    c = Vector()
    for p in pts:
        c += p
    return c / max(1, len(pts))


def render_png(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def tidy_shadow(path, margin=0.09, floor=0.025):
    """The shadow catcher leaves pure-black, semi-transparent pixels (contact shadow + a faint
    floor haze). Drop the haze and fade the shadow out towards the frame edges so the PNG
    never ends in a hard shadow cut. Character pixels (incl. anti-aliased rims) are kept."""
    from PIL import Image
    im = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32) / 255.0
    h, w = im.shape[:2]
    a = im[..., 3]
    black = 1.0 - np.clip(im[..., :3].max(axis=2) / 0.12, 0, 1)        # 1 = pure shadow pixel
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.minimum(np.minimum(xx, w - 1 - xx) / w, np.minimum(yy, h - 1 - yy) / h)
    t = np.clip(d / margin, 0, 1)
    edge = t * t * (3 - 2 * t)
    shadow = np.clip((a - floor) / (1 - floor), 0, 1) * edge
    im[..., 3] = a * (1 - black) + shadow * black
    Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(path, optimize=True)
    return path


# ==========================================================================
# high-tessellation builds of the game pieces (key art is seen ~10x larger)
# ==========================================================================
def _catmull(profile, k):
    P = [Vector(p) for p in profile]
    n = len(P)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(n - 1, i + 2)]
        for j in range(k):
            t = j / k
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append((max(0.0, q.x) if p1.x > 1e-6 or p2.x > 1e-6 else 0.0, q.y))
    out.append(tuple(P[-1]))
    # poles stay poles
    out[0] = tuple(P[0])
    return out


@contextlib.contextmanager
def hires(factor=2.6, bevel=(0.3, 0.025)):
    """Temporarily raise the segment counts of every round primitive (spheres, blobs, tori,
    lathes via geo.SEG_SCALE; limbs/capsules and lathe profiles via thin wrappers)."""
    orig = {k: getattr(geo, k) for k in ("limb", "capsule", "lathe")}

    def limb(p0, p1, r, mat, r1=None, segs=8, rings=6, name="limb"):
        return orig["limb"](p0, p1, r, mat, r1=r1, segs=int(segs * factor), rings=int(rings * factor), name=name)

    def capsule(r, length, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), scale=1.0, segs=8, rings=6,
                r_top=None, name="capsule"):
        return orig["capsule"](r, length, loc, mat, rot, scale, int(segs * factor), int(rings * factor) // 2 * 2,
                               r_top, name)

    def lathe(profile, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), segs=16, scale=1.0, shade="auto",
              mats_per_band=None, name="lathe"):
        k = 3
        dense = _catmull(profile, k)
        mpb = None
        if mats_per_band:
            mpb = [mats_per_band[min(i, len(mats_per_band) - 1)] for i in range(len(profile) - 1) for _ in range(k)]
        return orig["lathe"](dense, loc, mat, rot, segs, scale, "smooth" if shade == "auto" else shade, mpb, name)

    geo.limb, geo.capsule, geo.lathe = limb, capsule, lathe
    geo.set_seg_scale((factor, 0.0))
    geo.set_auto_bevel(bevel)
    try:
        yield
    finally:
        geo.limb, geo.capsule, geo.lathe = orig["limb"], orig["capsule"], orig["lathe"]
        geo.set_seg_scale(None)
        geo.set_auto_bevel(None)


# ---- faces ---------------------------------------------------------------
def _d_mouth(p, rot, w, h, depth, mat):
    """'D'-shaped open mouth: lower half of an ellipsoid (flat top lip), local x right,
    y out of the face, z up; sunk into the head so only a thin lens shows."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    top = [v for v in bm.verts if v.co.z > 1e-4]
    bmesh.ops.delete(bm, geom=top, context="VERTS")
    edges = [e for e in bm.edges if e.is_boundary]
    bmesh.ops.edgeloop_fill(bm, edges=edges)
    for v in bm.verts:   # soften the flat top into a gentle smile curve
        v.co.z += 0.18 * (v.co.x ** 2) - 0.05
    return geo.finish(bm, mat, "mouth", p, rot, (w, depth, h), shade="smooth")


def make_face(eyes="happy", mouth="open", mouth_w=1.0):
    """Face builder for characters.rider_head(face_fn=...): eyes 'happy' (closed ^^ arcs) or
    'dot' (the game's big oval eyes + highlights); mouth 'open' (big D smile + tongue) or
    'smile' (the game's small curve). Blush always."""
    mats.get("plain.mouth", "#5E1F2C")
    mats.get("plain.tongue", "#F27C86")

    def face_fn(c, r):
        c = Vector(c)
        ey, ex = -0.12, 0.30
        parts = [o for o in ch.cute_face(c, r, ey=ey, ex=ex)]
        keep = []
        for o in parts:
            nm = o.name.split(".")[0]
            drop = (nm == "smile" and mouth != "smile") or nm == "eyehi" or (nm == "eye" and eyes != "dot")
            if drop:
                bpy.data.objects.remove(o, do_unlink=True)
            else:
                keep.append(o)
        parts = keep
        if eyes == "dot":   # highlight inside the eye, upper-left for both (one key light)
            for s in (-1, 1):
                hp = ch._surf(c, r, s * ex + 0.045, ey + 0.06, -0.002)
                parts.append(geo.sphere(r * 0.05, hp, "plain.mark", rot=(math.degrees(-ey), 0, -math.degrees(s * ex)),
                                        scale=(1.0, 0.35, 1.0), segs=16, rings=10, name="eyehi"))
        if eyes == "happy":
            for s in (-1, 1):
                ax = s * ex
                p = ch._surf(c, r, ax, ey + 0.03, -0.006)
                arc = geo.torus(r * 0.115, r * 0.036, (0, 0, 0), "plain.eye", segs=24, rsegs=10,
                                arc=(math.radians(14), math.radians(166)), name="eyearc")
                arc.data.transform(geo.to_matrix(p, (90 - math.degrees(ey + 0.03), 0, -math.degrees(ax))))
                parts.append(arc)
        if mouth == "open":
            mz = ey - 0.235
            p = ch._surf(c, r, 0.0, mz, -r * 0.055)
            rot = (-math.degrees(mz), 0, 0)
            parts.append(_d_mouth(p, rot, r * 0.17 * mouth_w, r * 0.17 * mouth_w, r * 0.1, "plain.mouth"))
            tp = ch._surf(c, r, 0.0, mz - 0.11 * mouth_w, r * 0.004)
            parts.append(geo.sphere(r * 0.085 * mouth_w, tp, "plain.tongue", rot=rot, scale=(1.2, 0.5, 0.7),
                                    segs=20, rings=12, name="tongue"))
        return parts
    return face_fn


@contextlib.contextmanager
def rider_face(face_fn):
    """Swap the face characters.rider_head() uses by default (for build_rider())."""
    orig = ch.cute_face
    ch.cute_face = lambda c, r, **kw: face_fn(c, r) if not kw else orig(c, r, **kw)
    try:
        yield
    finally:
        ch.cute_face = orig


# ---- standing rider ----------------------------------------------------------
def rider_standing(pose="cheer"):
    """The rider standing on the ground (z=0), facing +Y. pose: 'cheer' (both fists up,
    leaning back, ^^ eyes, big open smile) | 'wave' (near hand waving, other arm down)."""
    mats.set_color("tint2", "#2E3A5C")
    HIP = 0.34
    lean = {"cheer": 8.0, "wave": 2.0}[pose]
    face = make_face("happy", "open", mouth_w=1.3) if pose == "cheer" else make_face("dot", "open", mouth_w=1.0)
    body = []
    # legs: short stubby navy legs, slightly apart, round white shoes (toes out a little)
    for s in (-1, 1):
        hip = Vector((s * 0.12, 0.0, HIP + 0.05))
        ankle = Vector((s * 0.15, 0.015, 0.13))
        body.append(geo.limb(hip, ankle, 0.128, "tint2", r1=0.112, name="leg"))
        sh = ch.stubby_shoe((s * 0.155, 0.0, 0.075))
        geo.rotate_about(sh, (s * 0.155, 0.0, 0.0), (0, 0, -s * 12))
        body.append(sh)
    up = [ch.bean_torso((0, 0.0, HIP - 0.04), 0.42, 0.52, 0.42, "brand", "tint2", segs=14),
          geo.torus(0.135, 0.05, (0, 0.0, HIP + 0.37), "plain.white", segs=10, rsegs=4, rscale=(1.1, 0.9),
                    name="collar")]
    R = geo.to_matrix((0, 0, 0), (lean, 0, 0))
    hip_c = Vector((0, 0, HIP))

    def rot_pt(p):
        return hip_c + R @ (Vector(p) - hip_c)

    neck = rot_pt((0, 0, HIP + 0.38))
    hp, c = ch.rider_head(neck, face_fn=face)
    # chin up for the cheer, a friendly head tilt for the wave
    geo.rotate_about(hp, neck, (8, -4, -14) if pose == "cheer" else (4, 7, -12))
    # arms
    arms = []
    for s in (-1, 1):
        sh = rot_pt((s * 0.215, 0.0, HIP + 0.29))
        raise_ = pose == "cheer" or s > 0          # wave: the camera-near (+X, right) hand
        if raise_ and pose == "cheer":
            elbow = sh + Vector((s * 0.235, 0.06, 0.1))
            hand = elbow + Vector((s * 0.075, 0.05, 0.255))
            hs = (1.0, 0.95, 1.08)
        elif raise_:
            elbow = sh + Vector((s * 0.245, 0.05, 0.03))
            hand = elbow + Vector((s * 0.11, 0.0, 0.23))
            hs = (0.88, 0.62, 1.18)  # open mitten palm towards the camera
        else:
            elbow = sh + Vector((s * 0.1, 0.03, -0.17))
            hand = elbow + Vector((s * 0.04, 0.05, -0.15))
            hs = (1.0, 1.05, 1.0)
        wrist = hand + (elbow - hand).normalized() * 0.075
        a = [geo.limb(sh, elbow, 0.098, "brand", r1=0.093, name="upper"),
             geo.limb(elbow, wrist, 0.093, "brand", r1=0.086, name="fore"),
             geo.sphere(0.098, hand, "skin", scale=hs, rot=(0, -s * 12 if not raise_ else s * 10, 0),
                        segs=12, rings=8, name="hand")]
        if raise_ and pose == "wave":   # little thumb
            a.append(geo.sphere(0.04, hand + Vector((-s * 0.075, 0.02, -0.02)), "skin", scale=(1.0, 0.8, 1.3),
                                rot=(0, s * 30, 0), name="thumb"))
        arms += a
    geo.rotate_about(up, hip_c, (lean, 0, 0))
    objs = [util.part(body + up, "Body"), util.part(hp, "Head", neck), util.part(arms, "Arms")]
    return objs


def rider_on_scooter():
    """vehicles.build_scooter() + characters.build_rider() (seated on the SeatSocket),
    with a smiling open-mouth face. Returns (objects, root empty)."""
    sc_objs = vehicles.build_scooter()
    seat = next(o for o in sc_objs if o.name.startswith("SeatSocket")).location.copy()
    with rider_face(make_face("dot", "open", mouth_w=0.8)):
        r_objs = ch.build_rider()
    for o in r_objs:
        o.location += seat
    objs = [o for o in sc_objs + r_objs if o.type == "MESH"]
    root = bpy.data.objects.new("root", None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        o.parent = root
    return objs, root


# ---- character render ----------------------------------------------------------
def render_character(which, path):
    util.reset()
    setup_cycles((1024, 1024), SAMPLES)
    world("#C9D3E3", 0.42)
    with hires():
        if which == "scooter":
            objs, root = rider_on_scooter()
            # dynamic: lean into a turn (roll about the contact line), steer a touch
            root.rotation_euler = Euler((math.radians(0), math.radians(-9), math.radians(0)))
            hb = next(o for o in objs if o.name.startswith("Handlebar"))
            hb.rotation_euler = (0, 0, math.radians(-8))
            head = next(o for o in objs if o.name.startswith("Head"))
            head.rotation_euler = (math.radians(-4), 0, math.radians(-22))   # glance at the viewer
        else:
            objs = rider_standing(which)
    toy_look()
    shadow_catcher(0.0)
    bpy.context.view_layer.update()
    lo, hi = util.bounds(objs)
    target = (lo + hi) / 2
    if which == "scooter":
        az, el, lens = 38, 13, 58
    elif which == "cheer":
        az, el, lens = 30, 7, 70
    else:
        az, el, lens = 34, 7, 70
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)),
                math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    cam = look_camera(target, d, lens)
    key_lights(target, d, scale=1.0 if which != "scooter" else 1.25)
    if which == "scooter":
        fit_camera(cam, objs, margin=1.07)
    else:
        fit_camera(cam, objs, margin=1.05, crop_bottom=0.0)
    return tidy_shadow(render_png(path))


# ==========================================================================
# logo v2
# ==========================================================================
LW, LH = 1400, 700


def _font():
    path = FONT_FILES.get(os.environ.get("UI_FONT", "nunito"), FONT_FILES["nunito"])
    if not os.path.exists(path):
        path = FONT_FILES["lilita"]
    return bpy.data.fonts.load(path)


def glyph(fnt, s, size=1.0, extrude=0.07, bevel=0.03, res=4, space=1.0, mesh_bevel=True):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = s
    cu.font = fnt
    cu.size = size
    cu.extrude = extrude + (bevel if mesh_bevel else 0.0)
    cu.bevel_depth = 0.0 if mesh_bevel else bevel
    cu.bevel_resolution = res
    cu.resolution_u = 8
    cu.space_character = space
    me = lg._curve_to_mesh(cu, "txt_" + s)
    if not mesh_bevel:   # plain curve bevel (fine for the caps, which have no sharp notches)
        (x0, y0, _), (x1, y1, _) = lg.mesh_bounds(me)
        for v in me.vertices:
            v.co.x -= (x0 + x1) / 2
        me.update()
        return me, x1 - x0, (y0, y1)
    # round the rim with a clamped mesh bevel: the curve bevel spikes out of the font's
    # sharp concave notches (r, b), a clamped bevel can't overlap itself
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    rim = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(50)]
    bmesh.ops.bevel(bm, geom=rim, offset=bevel, offset_type="OFFSET", segments=res, profile=0.5,
                    affect="EDGES", clamp_overlap=True, harden_normals=False)
    bm.to_mesh(me)
    bm.free()
    (x0, y0, _), (x1, y1, _) = lg.mesh_bounds(me)
    cx = (x0 + x1) / 2
    for v in me.vertices:
        v.co.x -= cx
    me.update()
    return me, x1 - x0, (y0, y1)


def italic(me, k=0.2):
    for v in me.vertices:
        v.co.x += v.co.y * k
    me.update()


def flat_front(o):
    """Flat-shade the flat front cap (the triangulated fill), smooth bevel + sides."""
    for p in o.data.polygons:
        if p.normal.z > 0.999:
            p.use_smooth = False
    return o


def swoosh_pts(p0, p1, p2, w_max, n=60):
    """Brush swoosh along a quadratic bezier p0->p1->p2: blunt rounded start, fattest at ~30%,
    long tapered tail. Returns a closed polygon."""
    p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)

    def B(t):
        return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2

    def dB(t):
        return 2 * (1 - t) * (p1 - p0) + 2 * t * (p2 - p1)

    def width(t):
        rise = min(1.0, t / 0.3)
        rise = 0.55 + 0.45 * math.sin(rise * math.pi / 2)
        fall = 1.0 if t < 0.3 else (1 - (t - 0.3) / 0.7) ** 1.15
        return w_max * rise * fall

    left, right = [], []
    for i in range(n + 1):
        t = i / n
        c = B(t)
        tg = dB(t).normalized()
        nr = Vector((-tg.y, tg.x))
        w = width(t) / 2
        # brush: belly sits a bit lower than the spine (heavier bottom edge)
        left.append(c + nr * w * 0.85)
        right.append(c - nr * w * 1.15)
    # round blunt start cap
    t0 = dB(0).normalized()
    nr0 = Vector((-t0.y, t0.x))
    w0 = width(0) / 2
    cap = []
    for i in range(1, 12):
        a = math.pi * i / 12
        cap.append(p0 - nr0 * w0 * 0.15 + nr0 * math.cos(a) * w0 - t0 * math.sin(a) * w0 * 0.9)
    pts = [tuple(p) for p in left[::-1]] + [tuple(p) for p in cap] + [tuple(p) for p in right]
    # drop the duplicate tail tip
    return pts[1:] if (Vector(pts[0]) - Vector(pts[-1])).length < 1e-6 else pts


def build_logo_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    fnt = _font()
    white = lg.grad_mat("letters", [(0.0, "#F7F3EE"), (0.45, "#FFFEFC"), (1.0, "#FFFFFF")], side="#CBC2B6",
                        emit=0.35, rough=0.32, coat=0.5, side_lo=0.3, side_hi=0.9)
    accent = lg.grad_mat("swoosh", [(0.0, "#5B32B0"), (0.55, ACCENT), (1.0, "#9A72EE")], side="#432488",
                         emit=0.22, rough=0.4, coat=0.3)
    objs = []
    TILT = 7.0                     # whole lockup rises to the right
    ca, sa = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))

    def place(x, y):
        return (x * ca - y * sa, x * sa + y * ca)

    # ---- "Amsterdam" ----------------------------------------------------------
    word = "Amsterdam"
    scales = [1.16] + [1.0] * 8
    bob = [-0.03, 0.0, 0.035, -0.005, 0.03, -0.01, 0.025, 0.0, 0.03]   # gentle bouncy baseline
    rots = [3, -2, 2, -2.5, 2, -1.5, 3, -2, 2]
    gap = -0.045
    letters = []
    for chv, s in zip(word, scales):
        me, w, (y0, y1) = glyph(fnt, chv, size=1.0, extrude=0.075, bevel=0.03)
        italic(me, 0.16)
        (x0, _, _), (x1, _, _) = lg.mesh_bounds(me)
        letters.append((me, (x1 - x0) * s, s, y0, y1))
    total = sum(l[1] for l in letters) + gap * (len(letters) - 1)
    x = -total / 2
    word_l, word_r = x, x + total
    for i, (me, w, s, y0, y1) in enumerate(letters):
        cx = x + w / 2
        lg.shear(me, 0.05, 0.3)
        loc = place(cx, bob[i])
        # each letter sits in front of its left neighbour, so overlapping extrusions tuck behind
        o = flat_front(lg.obj(me, white, "word", loc=(*loc, 0.3 * i), rot=TILT + rots[i], scale=s,
                              gy=(-0.25, 0.95)))
        objs.append(o)
        x += w + gap

    # ---- purple brush swoosh under the word, sweeping in from the left ---------
    P0, P1, P2 = Vector((word_l + 0.05, -0.13)), Vector((word_l + 1.2, -0.33)), Vector((word_r - 0.9, -0.12))

    strokes = [swoosh_pts(P0, P1, P2, 0.165)]
    for k, sw in enumerate(strokes):
        me = lg.poly_mesh([sw], extrude=0.012, bevel=0.01, res=2, name="swoosh")
        lg.shear(me, 0.03, 0.25)
        (_, ya, _), (_, yb, _) = lg.mesh_bounds(me)
        objs.append(flat_front(lg.obj(me, accent, "swoosh", loc=(0, 0, -0.3 - 0.05 * k), rot=TILT,
                                      gy=(-0.42, -0.05))))

    # ---- RUSH: small letter-spaced white caps under the right end ---------
    txt = "RUSH"
    size = 0.42
    track = 0.03
    meshes, widths = [], []
    for chv in txt:
        if chv == " ":
            meshes.append(None)
            widths.append(size * 0.22)
            continue
        me, w, (y0, y1) = glyph(fnt, chv, size=size, extrude=0.03, bevel=0.012, res=3, mesh_bevel=False)
        italic(me, 0.12)
        meshes.append(me)
        widths.append(w)
    tw = sum(widths) + track * (len(txt) - 1)
    x = word_r - 0.0 - tw
    ty = -0.52
    TAG_TILT = 3.0
    for me, w in zip(meshes, widths):
        cx = x + w / 2
        x += w + track
        if me is None:
            continue
        lg.shear(me, 0.03, 0.3)
        lx, ly = cx, ty + (cx - word_r) * math.tan(math.radians(TAG_TILT))
        o = flat_front(lg.obj(me, white, "tag", loc=(*place(lx, ly), 0.2), rot=TILT + TAG_TILT,
                              gy=(-0.25, 0.95)))
        objs.append(o)

    # ---- camera / light --------------------------------------------------------
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    bpy.context.view_layer.update()
    lo = Vector((1e9, 1e9, 0))
    hi = Vector((-1e9, -1e9, 0))
    for o in objs:
        for v in o.data.vertices:
            w_ = o.matrix_world @ v.co
            lo.x, lo.y = min(lo.x, w_.x), min(lo.y, w_.y)
            hi.x, hi.y = max(hi.x, w_.x), max(hi.y, w_.y)
    aspect = LW / LH
    pad = 1.14
    cd.ortho_scale = max(hi.x - lo.x, (hi.y - lo.y) * aspect) * pad
    cam.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2 - 0.02, 10)
    cd.clip_end = 50
    key = bpy.data.lights.new("key", "AREA")
    key.energy = 700
    key.size = 7
    key.color = (1.0, 0.97, 0.92)
    ko = bpy.data.objects.new("key", key)
    ko.location = (-3, 5, 6)
    ko.rotation_euler = (Vector((3, -5, -6)).to_track_quat("-Z", "Y")).to_euler()
    sc.collection.objects.link(ko)
    rim = bpy.data.lights.new("rim", "AREA")
    rim.energy = 250
    rim.size = 4
    rim.color = (1.0, 0.8, 0.6)
    ro = bpy.data.objects.new("rim", rim)
    ro.location = (5, -2, 3)
    ro.rotation_euler = (Vector((-5, 2, -3)).to_track_quat("-Z", "Y")).to_euler()
    sc.collection.objects.link(ro)
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45
    return objs


def composite_logo(layers, S):
    h, w = layers["word"].shape[:2]
    dst = np.zeros((h, w, 4), dtype=np.float32)
    allA = np.zeros((h, w), dtype=np.float32)
    for k in layers:
        np.maximum(allA, layers[k][..., 3], out=allA)
    shc = lg.srgb(SHADOW)
    # soft ambient halo (reads on white), big soft drop shadow, tight contact shadow
    lg.over(dst, shc, lg.blur(allA, 10 * S) * 0.22)
    lg.over(dst, shc, lg.blur(lg.shift(lg.dilate(allA, 3 * S), 12 * S, 5 * S), 16 * S) * 0.42)
    lg.over(dst, shc, lg.blur(lg.shift(allA, 4 * S, 2 * S), 3 * S) * 0.35)

    sw = layers["swoosh"]
    lg.over(dst, sw[..., :3], sw[..., 3])
    # the word casts a short soft shadow onto the swoosh
    wa = np.maximum(layers["word"][..., 3], layers["tag"][..., 3])
    lg.over(dst, shc, lg.blur(lg.shift(wa, 6 * S, 3 * S), 5 * S) * 0.35 * sw[..., 3])
    for k in ("word", "tag"):
        L = layers[k]
        lg.over(dst, L[..., :3], L[..., 3])
    a = dst[..., 3:4]
    rgb = np.where(a > 1e-4, dst[..., :3] / np.maximum(a, 1e-4), 0)
    return np.concatenate([np.clip(rgb, 0, 1), np.clip(a, 0, 1)], axis=2)


def render_logo(out_dir=OUT_DIR):
    util.reset()
    objs = build_logo_scene()
    setup_cycles((LW * LOGO_SS, LH * LOGO_SS), 48)
    sc = bpy.context.scene
    sc.cycles.max_bounces = 3
    tmp = tempfile.mkdtemp(prefix="ui_logo_")
    try:
        layers = {}
        for k in ("swoosh", "word", "tag"):
            for o in objs:
                o.hide_render = o.get("layer") != k
            layers[k] = lg.render_layer(objs, k, tmp)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    rgba = composite_logo(layers, LOGO_SS)
    p1 = lg.save_png(rgba, os.path.join(out_dir, "logo_v2.png"), (LW, LH))
    p2 = lg.save_png(rgba, os.path.join(out_dir, "logo_v2_small.png"), (700, round(700 * LH / LW)))
    return [p1, p2]


# ==========================================================================
# previews + entry points
# ==========================================================================
def preview(path):
    """Debug: the PNG over a light and a dark backdrop, side by side."""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    out = Image.new("RGBA", (w * 2, h))
    for i, col in enumerate(((244, 238, 228, 255), (52, 60, 82, 255))):
        bg = Image.new("RGBA", (w, h), col)
        out.paste(Image.alpha_composite(bg, im), (i * w, 0))
    os.makedirs(PREV_DIR, exist_ok=True)
    p = os.path.join(PREV_DIR, "ui_" + os.path.basename(path))
    out.convert("RGB").save(p)
    return p


ALL = ("logo", "cheer", "wave", "scooter")


def build(only=None, out_dir=OUT_DIR):
    only = only or ALL
    out = []
    if "logo" in only:
        out += render_logo(out_dir)
    for k in ("cheer", "wave", "scooter"):
        if k in only:
            out.append(render_character(k, os.path.join(out_dir, f"rider_{k}.png")))
    if os.environ.get("UI_PREVIEW"):
        for p in out:
            print("[ui preview]", preview(p))
    return out


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sel = [s.strip() for s in argv[0].split(",")] if argv else None
    print("[ui_renders]", build(sel))

"""Preview + icon rendering (Cycles CPU, small sample counts + denoise)."""
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Vector

from . import mats, util

# 3/4 view: looking at the front (+Y) from front-right, from above.
VIEW_EULER = (math.radians(56), 0.0, math.radians(180 - 32))


def setup_scene(res=(320, 320), samples=16, transparent=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 2
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.render.threads_mode = "AUTO"
    world = bpy.data.worlds.get("W") or bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*mats.hex_to_linear("#DDE7F2"), 1)
    bg.inputs["Strength"].default_value = 0.6
    return sc


def add_lights(strength=3.2):
    sun = bpy.data.lights.new("key", "SUN")
    sun.energy = strength
    sun.angle = math.radians(14)
    sun.color = (1.0, 0.96, 0.9)
    so = bpy.data.objects.new("key", sun)
    so.rotation_euler = Euler((math.radians(40), math.radians(-18), math.radians(150)))
    bpy.context.scene.collection.objects.link(so)
    fill = bpy.data.lights.new("fill", "SUN")
    fill.energy = 0.8
    fill.angle = math.radians(40)
    fill.color = (0.85, 0.9, 1.0)
    fo = bpy.data.objects.new("fill", fill)
    fo.rotation_euler = Euler((math.radians(60), 0, math.radians(-60)))
    bpy.context.scene.collection.objects.link(fo)


def _camera(ortho=True, lens=50):
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO" if ortho else "PERSP"
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 500
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def frame(cam, objs, euler=VIEW_EULER, margin=1.12, bottom_pad=0.0):
    """Point camera along `euler` and fit the objects' bbox corners."""
    cam.rotation_euler = Euler(euler)
    R = cam.rotation_euler.to_matrix()
    Rinv = R.transposed()
    lo, hi = util.bounds(objs)
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    cs = [Rinv @ c for c in corners]
    xmin, xmax = min(c.x for c in cs), max(c.x for c in cs)
    ymin, ymax = min(c.y for c in cs), max(c.y for c in cs)
    zmax = max(c.z for c in cs)
    sc = bpy.context.scene
    aspect = sc.render.resolution_x / sc.render.resolution_y
    w, h = xmax - xmin, (ymax - ymin) * (1 + bottom_pad)
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2 - (ymax - ymin) * bottom_pad / 2
    if cam.data.type == "ORTHO":
        size = max(w, h * aspect) * margin
        cam.data.ortho_scale = size
        cam.location = R @ Vector((cx, cy, zmax + 50))
    else:
        rad = 0.5 * max(w, h) * margin
        fov = cam.data.angle
        d = rad / math.tan(fov / 2)
        cam.location = R @ Vector((cx, cy, zmax + d))
    return cam


def ground(z, color="#F4EEE4", size=400):
    from . import geo
    mats.get("plain.groundpreview", color)
    g = geo.box((size, size, 0.02), (0, 0, z - 0.01), "plain.groundpreview", name="__ground")
    return g


def label(cam, text, size_frac=0.075):
    """Text pinned to the bottom of an ortho camera view."""
    cu = bpy.data.curves.new("lbl", "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.align_y = "BOTTOM"
    s = cam.data.ortho_scale
    cu.size = s * size_frac
    m = mats.get("plain.labelpreview", "#3A3550")
    cu.materials.append(m)
    t = bpy.data.objects.new("lbl", cu)
    bpy.context.scene.collection.objects.link(t)
    t.parent = cam
    sc = bpy.context.scene
    aspect = sc.render.resolution_x / sc.render.resolution_y
    t.location = (0, -s / aspect / 2 + s * 0.02, -1.0)
    return t


def render_to(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def set_base_color(mat, lin_rgb):
    """Recolour an imported material. The glTF importer multiplies COLOR_0 (baked
    AO) into Base Color through a Mix node, so set the Mix's free colour input."""
    bc = mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
    col = (*lin_rgb[:3], 1.0)
    if bc.is_linked and bc.links[0].from_node.type == "MIX":
        mix = bc.links[0].from_node
        for inp in mix.inputs:
            if inp.type == "RGBA" and not inp.is_linked:
                inp.default_value = col
    else:
        bc.default_value = col
    mat.diffuse_color = col


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def tile(paths, out, cols, cell=(320, 320), bg=(0.96, 0.94, 0.9, 1.0)):
    """Compose PNG cells into one contact sheet with numpy."""
    rows = math.ceil(len(paths) / cols)
    W, H = cols * cell[0], rows * cell[1]
    sheet = np.zeros((H, W, 4), dtype=np.float32)
    sheet[:] = bg
    for i, p in enumerate(paths):
        img = bpy.data.images.load(p)
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
        r, c = divmod(i, cols)
        y0 = H - (r + 1) * cell[1]  # blender images are bottom-up
        x0 = c * cell[0]
        sheet[y0:y0 + h, x0:x0 + w] = px[:cell[1], :cell[0]]
        bpy.data.images.remove(img)
    out_img = bpy.data.images.new("sheet", W, H, alpha=True)
    out_img.pixels = sheet.ravel()
    out_img.filepath_raw = out
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)

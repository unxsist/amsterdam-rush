"""Scene / object utilities: reset, join, finalize normals, pivots, export, stats."""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

SHARP_ANGLE = math.radians(52)


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights,
                 bpy.data.images, bpy.data.curves, bpy.data.worlds, bpy.data.node_groups,
                 bpy.data.collections, bpy.data.fonts):
        for b in list(coll):
            try:
                coll.remove(b)
            except Exception:
                pass


def mark_sharp(bm, angle=SHARP_ANGLE):
    for e in bm.edges:
        if not e.smooth:
            continue
        if len(e.link_faces) != 2:
            continue
        if e.calc_face_angle(0.0) > angle:
            e.smooth = False


def join(objs, name):
    objs = [o for o in objs if o is not None]
    if os.environ.get("TRIS_DEBUG"):
        agg = {}
        for o in objs:
            agg[o.name.split(".")[0]] = agg.get(o.name.split(".")[0], 0) + tri_count(o)
        print("TRIS", name, sum(agg.values()), sorted(agg.items(), key=lambda kv: -kv[1])[:40])
    # per-part colour variation (lib/ao.py `vdark`): parts without it must read 0
    # (Blender fills missing colour attributes with white on join)
    if any("vdark" in o.data.color_attributes for o in objs if o.type == "MESH"):
        for o in objs:
            if o.type == "MESH" and "vdark" not in o.data.color_attributes:
                a = o.data.color_attributes.new("vdark", "FLOAT_COLOR", "POINT")
                a.data.foreach_set("color", [0.0] * (4 * len(o.data.vertices)))
    if len(objs) == 1:
        o = objs[0]
    else:
        with bpy.context.temp_override(active_object=objs[0], object=objs[0],
                                       selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
        o = objs[0]
    o.name = name
    o.data.name = name
    return o


def finalize(obj):
    """Clean junk + weighted normals (flat big faces, soft bevels)."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    if "wn" not in obj.vertex_groups:
        return obj
    mod = obj.modifiers.new("wn", "WEIGHTED_NORMAL")
    mod.vertex_group = "wn"
    mod.mode = "FACE_AREA"
    mod.weight = 50
    mod.keep_sharp = True
    mod.thresh = 0.01
    with bpy.context.temp_override(object=obj, active_object=obj):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.vertex_groups.clear()
    return obj


def static(parts, name):
    o = join(parts, name)
    finalize(o)
    return o


def part(parts, name, pivot=(0, 0, 0)):
    """Join parts into a named top-level object whose origin is `pivot`."""
    o = join(parts, name)
    finalize(o)
    pv = Vector(pivot)
    o.data.transform(Matrix.Translation(-pv))
    o.location = pv
    return o


def empty(name, loc):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.15
    e.location = loc
    bpy.context.scene.collection.objects.link(e)
    return e


def export_glb(objs, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True,
        export_apply=True, export_cameras=False, export_lights=False,
        export_animations=False, export_materials="EXPORT", export_normals=True,
        export_texcoords=False, export_extras=False, export_tangents=False,
        export_skins=False, export_morph=False,
        # baked AO lives in the active colour attribute -> COLOR_0
        export_vertex_color="ACTIVE", export_all_vertex_colors=False,
        export_active_vertex_color_when_no_material=True)


def tri_count(obj):
    if obj.type != "MESH":
        return 0
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def bounds(objs):
    bpy.context.view_layer.update()
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    return lo, hi

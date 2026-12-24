"""Per-vertex ambient occlusion baked into a colour attribute (exported as glTF COLOR_0).

Every exported model gets a CORNER-domain FLOAT_COLOR attribute `AO` (linear,
greyscale, 1 = open sky, floor `MIN_AO` in deep creases). It is computed by
ray casting a cosine-weighted hemisphere per (vertex, corner normal) against the
whole model (all parts in their rest pose) plus an optional ground/wall plane,
so walls darken where they meet the pavement, frames ring the windows, eaves
shade the wall below, etc.  In Godot the vertex colour multiplies the albedo.

Extra per-part colour variation (leaf clumps, flower heads) comes from an
optional POINT attribute `vdark` set on parts before joining (see `darken`):
final = AO * (1 - vdark).  Parts without it get 0 when joined -> no change.

Corners that share a vertex *and* a normal get the same value, so the attribute
never splits vertices beyond what the normals already do.
"""
import math
import random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ATTR = "AO"
VAR_ATTR = "vdark"
MIN_AO = 0.35
# role -> (floor, strength): lamps never darken, glass/lit interiors only a little
ROLE_AO = {"lamp": (1.0, 0.0), "window": (0.62, 0.8), "glass": (0.62, 0.7)}
SUFFIX_AO = {"window.shop": (0.72, 0.6)}


def _radical_inverse(i):
    b, f, r = i, 0.5, 0.0
    while b:
        r += f * (b & 1)
        b >>= 1
        f *= 0.5
    return r


def _hemisphere(n):
    """Cosine-weighted directions around +Z (Hammersley set)."""
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        phi = math.tau * _radical_inverse(i)
        r = math.sqrt(u)
        out.append((r * math.cos(phi), r * math.sin(phi), math.sqrt(max(0.0, 1.0 - u))))
    return out


def darken(objs, amount=0.0, rgb=None):
    """Per-part colour variation multiplied into the AO attribute.
    amount: uniform darkening 0..1; rgb: explicit multiplier (r, g, b) <= 1."""
    mul = rgb if rgb is not None else (1 - amount,) * 3
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        me = o.data
        a = me.color_attributes.get(VAR_ATTR) or me.color_attributes.new(VAR_ATTR, "FLOAT_COLOR", "POINT")
        val = (1 - mul[0], 1 - mul[1], 1 - mul[2], 0.0)
        for d in a.data:
            d.color = val
    return objs


def _plane_tris(plane, lo, hi, pad):
    """Occluder quads (as 2 tris). plane: ('z', h) infinite-ish ground,
    ('rect', x0, x1, y0, y1, z) footprint quad, ('y', y) wall plane."""
    if plane is None:
        return [], []
    kind = plane[0]
    if kind == "z":
        z = plane[1]
        x0, x1, y0, y1 = lo.x - pad, hi.x + pad, lo.y - pad, hi.y + pad
        v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    elif kind == "rect":
        _, x0, x1, y0, y1, z = plane
        v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    elif kind == "y":
        y = plane[1]
        x0, x1, z0, z1 = lo.x - pad, hi.x + pad, lo.z - pad, hi.z + pad
        v = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    else:
        raise ValueError(plane)
    return v, [(0, 1, 2), (0, 2, 3)]


def bake(objs, planes=(), dist=None, rays=48, min_ao=MIN_AO, gamma=2.0, isolate=lambda o: False, seed=1):
    """Bake AO into every mesh object in `objs` (world-space, all parts occlude
    each other unless `isolate(obj)`; isolated parts only see themselves).
    planes: occluder planes, see `_plane_tris`.  dist: max ray length (default
    scaled to the model size)."""
    meshes = [o for o in objs if o.type == "MESH" and len(o.data.polygons)]
    if not meshes:
        return
    bpy.context.view_layer.update()
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    world = {}
    for o in meshes:
        mw = o.matrix_world
        vs = [mw @ v.co for v in o.data.vertices]
        world[o.name] = vs
        for w in vs:
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    size = max(hi - lo)
    if dist is None:
        dist = max(0.08, min(0.6, 0.12 * size))
    pad = dist * 2 + 0.5

    def tree(objects, with_planes):
        verts, polys = [], []
        for o in objects:
            base = len(verts)
            verts += world[o.name]
            polys += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
        if with_planes:
            for pl in planes:
                pv, pp = _plane_tris(pl, lo, hi, pad)
                base = len(verts)
                verts += [Vector(v) for v in pv]
                polys += [tuple(base + i for i in t) for t in pp]
        return BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)

    shared = [o for o in meshes if not isolate(o)]
    shared_tree = tree(shared, True) if shared else None
    dirs = _hemisphere(rays)
    rnd = random.Random(seed)
    bias = max(4e-4, 1e-4 * size)

    for o in meshes:
        bvh = tree([o], False) if isolate(o) else shared_tree
        me = o.data
        mw3 = o.matrix_world.to_3x3()
        vs = world[o.name]
        roles = []
        for slot in me.materials:
            nm = slot.name if slot else "plain"
            ra = SUFFIX_AO.get(nm) or ROLE_AO.get(nm.split(".")[0]) or (min_ao, 1.0)
            roles.append(ra)
        var = me.color_attributes.get(VAR_ATTR)
        var_vals = [tuple(d.color) for d in var.data] if var else None
        cn = me.corner_normals
        loop_vi = [lp.vertex_index for lp in me.loops]
        out = [None] * len(me.loops)
        cache = {}
        for p in me.polygons:
            floor, strength = roles[p.material_index] if p.material_index < len(roles) else (min_ao, 1.0)
            for li in p.loop_indices:
                vi = loop_vi[li]
                n = (mw3 @ cn[li].vector).normalized()
                key = (vi, round(n.x, 2), round(n.y, 2), round(n.z, 2))
                ao = cache.get(key)
                if ao is None:
                    t = n.orthogonal().normalized()
                    b = n.cross(t)
                    a = rnd.random() * math.tau
                    ca, sa = math.cos(a), math.sin(a)
                    t, b = t * ca + b * sa, b * ca - t * sa
                    org = vs[vi] + n * bias
                    occ = 0.0
                    for dx, dy, dz in dirs:
                        d = t * dx + b * dy + n * dz
                        hit = bvh.ray_cast(org, d, dist)
                        if hit[0] is not None:
                            occ += 1.0 - hit[3] / dist
                    ao = 1.0 - occ / len(dirs)
                    cache[key] = ao
                v = 1.0 - strength * (1.0 - ao)
                v = floor + (1.0 - floor) * max(0.0, v) ** gamma
                if var_vals:
                    c = var_vals[vi]
                    lo_ = MIN_AO * 0.8
                    out[li] = (max(lo_, v * (1 - c[0])), max(lo_, v * (1 - c[1])), max(lo_, v * (1 - c[2])), 1.0)
                else:
                    out[li] = (v, v, v, 1.0)
        if var:
            me.color_attributes.remove(var)
        attr = me.color_attributes.get(ATTR) or me.color_attributes.new(ATTR, "FLOAT_COLOR", "CORNER")
        flat = [c for col in out for c in col]
        attr.data.foreach_set("color", flat)
        me.color_attributes.active_color = attr
        me.color_attributes.render_color_index = me.color_attributes.find(ATTR)
        # drop any other colour attributes so COLOR_0 is unambiguous
        for other in [a for a in me.color_attributes if a.name != ATTR]:
            me.color_attributes.remove(other)
        me.color_attributes.active_color = me.color_attributes[ATTR]

"""Small modular geometry helpers.

Every helper builds a mesh with bmesh, bakes its transform into the vertices
(objects always have identity transforms) and returns a new linked object
with one or more materials. Compose parts, then `util.join()` them.

Conventions: 1 unit = 1 m, front = +Y, up = +Z. `rot` is XYZ euler in degrees
(or a Matrix/Quaternion). Sizes are full extents (not half).
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from . import mats, util

TAU = math.tau

# Auto-soften (clay look): when set to (fraction, max_width), boxes built with
# bevel=0 get a chamfer of min(fraction * smallest side, max_width) and cylinders
# a soft rim; smooth/weighted normals make the chamfers read as rounded edges.
# build_all enables it per category (props, street life, clutter, food, vehicles,
# characters); buildings bevel their pieces explicitly.
AUTO_BEVEL = None


def set_auto_bevel(v):
    global AUTO_BEVEL
    AUTO_BEVEL = v


# Smoother silhouettes: (factor, min_radius). Round primitives whose radius (after
# scale) is >= min_radius get factor x more segments/rings; small details stay cheap.
SEG_SCALE = None


def set_seg_scale(v):
    global SEG_SCALE
    SEG_SCALE = v


def _segs(n, radius, minimum=3):
    if SEG_SCALE and radius >= SEG_SCALE[1]:
        return max(minimum, int(round(n * SEG_SCALE[0])))
    return n


def _smax(scale):
    return max(scale) if isinstance(scale, (tuple, list)) else scale


def _smid(scale):
    """Median scale: flat discs/petals don't count as big round shapes."""
    return sorted(scale)[1] if isinstance(scale, (tuple, list)) else scale


# --------------------------------------------------------------------------
# core
# --------------------------------------------------------------------------
def to_matrix(loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    if isinstance(rot, Quaternion):
        r = rot.to_matrix().to_4x4()
    elif isinstance(rot, Matrix):
        r = rot.to_4x4()
    else:
        r = Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4()
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    s = Matrix.Diagonal(Vector((scale[0], scale[1], scale[2], 1.0)))
    return Matrix.Translation(Vector(loc)) @ r @ s


def finish(bm, mat, name="part", loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0,
           shade="auto", recalc=True):
    """bmesh -> object. `mat` is a material name or list (faces carry indices).
    shade: 'auto' (smooth + weighted normals later), 'flat' (all edges sharp),
    'smooth' (no sharp edges at all, even at hard angles)."""
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    M = to_matrix(loc, rot, scale)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    if M.determinant() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = shade != "flat"
    if shade == "auto":
        util.mark_sharp(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        me.materials.append(mats.get(m))
    if shade == "smooth":
        # tag so util.finalize() does not re-sharpen by angle
        me["force_smooth"] = 1
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    if shade != "smooth":
        # hard-surface part: let util.finalize() apply face-area weighted normals here only
        vg = obj.vertex_groups.new(name="wn")
        vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    return obj


def _bevel(bm, width, seg, edges):
    if width <= 0 or not edges:
        return
    bmesh.ops.bevel(bm, geom=edges, offset=width, offset_type="OFFSET",
                    segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)


def _select_edges(bm, which):
    if which == "all":
        return bm.edges[:]
    zs = [v.co.z for v in bm.verts]
    zmax, zmin = max(zs), min(zs)
    out = []
    for e in bm.edges:
        a, b = e.verts[0].co, e.verts[1].co
        d = (b - a).normalized()
        if which == "z" and abs(d.z) > 0.99:
            out.append(e)
        elif which == "top" and abs(a.z - zmax) < 1e-5 and abs(b.z - zmax) < 1e-5:
            out.append(e)
        elif which == "topz" and ((abs(a.z - zmax) < 1e-5 and abs(b.z - zmax) < 1e-5) or abs(d.z) > 0.99):
            out.append(e)
        elif which == "notbottom" and not (abs(a.z - zmin) < 1e-5 and abs(b.z - zmin) < 1e-5):
            out.append(e)
        elif which == "front" and a.y > 0 and b.y > 0 and abs(a.y - b.y) < 1e-5:
            out.append(e)
        elif which == "vis" and not (abs(a.z - zmin) < 1e-5 and abs(b.z - zmin) < 1e-5):
            out.append(e)
    return out


def _drop_side_edges(bm, edges, sides):
    """Edges lying in a face that will be deleted (skip) need no bevel."""
    out = edges
    for s in sides:
        ax, sg = _DIRS[s]
        ext = max(v.co[ax] * sg for v in bm.verts)
        out = [e for e in out if not all(abs(v.co[ax] * sg - ext) < 1e-5 for v in e.verts)]
    return out


_DIRS = {"+x": (0, 1), "-x": (0, -1), "+y": (1, 1), "-y": (1, -1), "+z": (2, 1), "-z": (2, -1)}


def _delete_side(bm, sides):
    for s in sides:
        ax, sg = _DIRS[s]
        ext = max(v.co[ax] * sg for v in bm.verts)
        kill = [f for f in bm.faces
                if f.normal[ax] * sg > 0.999 and abs(f.calc_center_median()[ax] * sg - ext) < 1e-4]
        bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------
def box(size, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), bevel=0.0, seg=1,
        bevel_edges="all", skip=(), anchor="center", taper=None, shade="auto", name="box"):
    """Box of full extents `size`. anchor='bottom' puts loc at bottom-centre.
    bevel_edges: 'all' | 'z' | 'top' | 'topz' | 'notbottom' | 'vis' (all but the
    bottom ring: undersides are never seen from the game camera) | 'front'.
    Edges on skipped sides are never bevelled.
    taper=(sx, sy) scales the top face (for wedges / tapered panels).
    skip: sides to delete before transform, e.g. ('-z', '-y')."""
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    if taper:
        for v in bm.verts:
            if v.co.z > 0:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
    if anchor == "bottom":
        bmesh.ops.translate(bm, vec=(0, 0, sz / 2), verts=bm.verts[:])
    if bevel <= 0 and AUTO_BEVEL and min(sx, sy, sz) >= 0.04:
        bevel = min(AUTO_BEVEL[0] * min(sx, sy, sz), AUTO_BEVEL[1])
        seg = 1
    edges = _select_edges(bm, bevel_edges)
    if skip and bevel > 0:
        edges = _drop_side_edges(bm, edges, skip)
    _bevel(bm, bevel, seg, edges)
    bm.normal_update()
    if skip:
        _delete_side(bm, skip)
    return finish(bm, mat, name, loc, rot, 1.0, shade, recalc=not skip)


def cyl(r, h, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), segs=12, r2=None,
        bevel=0.0, seg=1, anchor="center", shade="auto", scale=1.0, name="cyl"):
    """Cylinder/cone along local Z. r2 = top radius (cone/taper)."""
    segs = _segs(segs, max(r, r2 or 0.0) * _smax(scale))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r, radius2=r if r2 is None else r2, depth=h)
    if anchor == "bottom":
        bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts[:])
    if bevel <= 0 and AUTO_BEVEL and r >= 0.04 and h >= 0.03 and (r2 is None or r2 >= 0.03):
        bevel = min(AUTO_BEVEL[0] * min(r, h), AUTO_BEVEL[1])
        seg = 1
    if bevel > 0:
        rim = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        _bevel(bm, bevel, seg, rim)
    return finish(bm, mat, name, loc, rot, scale, shade)


def sphere(r=1.0, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), scale=1.0,
           segs=12, rings=8, shade="smooth", name="sphere"):
    rr = r * _smid(scale)
    segs, rings = _segs(segs, rr), _segs(rings, rr)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    return finish(bm, mat, name, loc, rot, scale, shade)


def ico(r=1.0, loc=(0, 0, 0), mat="leaf", rot=(0, 0, 0), scale=1.0, subdiv=2,
        jitter=0.0, seed=0, shade="smooth", name="ico"):
    import random
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    if jitter:
        for v in bm.verts:
            v.co *= 1.0 + rnd.uniform(-jitter, jitter)
    return finish(bm, mat, name, loc, rot, scale, shade)


def capsule(r, length, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), scale=1.0,
            segs=8, rings=6, r_top=None, name="capsule"):
    """Capsule along local Z, centred. `length` = total length incl. caps.
    r_top optionally tapers the upper half."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    half = max(0.0, length / 2 - r)
    for v in bm.verts:
        if r_top is not None and v.co.z > 1e-6:
            k = r_top / r
            v.co.x *= k
            v.co.y *= k
            v.co.z *= k
        if v.co.z > 1e-6:
            v.co.z += half
        elif v.co.z < -1e-6:
            v.co.z -= half
    return finish(bm, mat, name, loc, rot, scale, "smooth")


def limb(p0, p1, r, mat, r1=None, segs=8, rings=6, name="limb"):
    """Capsule from point p0 to p1 (radius r at p0, r1 at p1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    L = d.length + 2 * r
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    rr = r if r1 is None else r1
    for v in bm.verts:
        if v.co.z > 1e-6:
            v.co.x *= rr / r
            v.co.y *= rr / r
            v.co.z = v.co.z * rr / r + d.length
    return finish(bm, mat, name, p0, q, 1.0, "smooth")


def tube(p0, p1, r, mat, segs=8, r1=None, shade="auto", name="tube"):
    """Cylinder between two points."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r, radius2=r if r1 is None else r1, depth=d.length)
    return finish(bm, mat, name, (p0 + p1) / 2, q, 1.0, shade)


def torus(R, r, loc=(0, 0, 0), mat="plain.rubber", rot=(0, 0, 0), segs=16, rsegs=6,
          scale=1.0, arc=None, rscale=(1.0, 1.0), name="torus"):
    """Torus in the XY plane around Z. arc=(a0,a1) radians makes a partial (open) torus.
    rscale scales the tube cross-section (radial, axial)."""
    segs = _segs(segs, R * _smax(scale))
    rsegs = _segs(rsegs, r * _smax(scale) * 3)
    bm = bmesh.new()
    closed = arc is None
    a0, a1 = (0.0, TAU) if closed else arc
    n = segs if closed else segs + 1
    rings = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs
        c, s = math.cos(a), math.sin(a)
        ring = []
        for j in range(rsegs):
            b = TAU * j / rsegs
            rr = R + r * rscale[0] * math.cos(b)
            ring.append(bm.verts.new((rr * c, rr * s, r * rscale[1] * math.sin(b))))
        rings.append(ring)
    m = n if closed else n - 1
    for i in range(m):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(rsegs):
            k = (j + 1) % rsegs
            bm.faces.new((A[j], B[j], B[k], A[k]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return finish(bm, mat, name, loc, rot, scale, "smooth")


def lathe(profile, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), segs=16, scale=1.0,
          shade="auto", mats_per_band=None, name="lathe"):
    """Revolve a (radius, z) profile (bottom -> top) around Z. r=0 makes a pole.
    Ends with r>0 get flat caps. mats_per_band: list of material names, one per
    profile segment (+ caps use first/last)."""
    segs = _segs(segs, max(r for r, _ in profile) * _smax(scale))
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(TAU * j / segs), r * math.sin(TAU * j / segs), z))
                          for j in range(segs)])
    matlist = mats_per_band or [mat]
    names = list(dict.fromkeys(matlist))

    def mi(i):
        if not mats_per_band:
            return 0
        return names.index(mats_per_band[min(i, len(mats_per_band) - 1)])

    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        if len(A) == 1 and len(B) == 1:
            continue
        for j in range(segs):
            k = (j + 1) % segs
            if len(A) == 1:
                f = bm.faces.new((A[0], B[j], B[k]))
            elif len(B) == 1:
                f = bm.faces.new((A[j], A[k], B[0]))
            else:
                f = bm.faces.new((A[j], A[k], B[k], B[j]))
            f.material_index = mi(i)
    if len(rings[0]) > 1:
        f = bm.faces.new(rings[0][::-1])
        f.material_index = mi(0)
    if len(rings[-1]) > 1:
        f = bm.faces.new(rings[-1])
        f.material_index = mi(len(rings) - 2)
    return finish(bm, names, name, loc, rot, scale, shade)


def prism(points, depth, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), cap_mat=None,
          plane="xz", bevel=0.0, seg=1, shade="auto", name="prism"):
    """Extrude a 2D polygon. plane='xz': points are (x, z), extruded along Y
    (centred, total `depth`). plane='yz': points are (y, z), extruded along X.
    plane='xy': points are (x, y), extruded along Z from 0 to depth.
    cap_mat: material for the two polygon faces (side walls use `mat`)."""
    bm = bmesh.new()

    def P(a, b, t):
        if plane == "xz":
            return (a, t, b)
        if plane == "yz":
            return (t, a, b)
        return (a, b, t)

    t0, t1 = (-depth / 2, depth / 2) if plane != "xy" else (0.0, depth)
    front = [bm.verts.new(P(a, b, t0)) for a, b in points]
    back = [bm.verts.new(P(a, b, t1)) for a, b in points]
    n = len(points)
    names = [mat] if cap_mat is None or cap_mat == mat else [mat, cap_mat]
    ci = 0 if len(names) == 1 else 1
    f1 = bm.faces.new(front)
    f2 = bm.faces.new(back[::-1])
    f1.material_index = f2.material_index = ci
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        _bevel(bm, bevel, seg, bm.edges[:])
    return finish(bm, names, name, loc, rot, 1.0, shade)


def band(contour, width, depth, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0),
         inward=0.0, name="band"):
    """Trim strip that follows an open 2D polyline `contour` (x, z) in the XZ
    plane, offset outward (left of travel direction) by `width`, extruded
    along Y by `depth` (centred). inward lets it also overlap the wall a bit."""
    inner = offset_polyline(contour, -inward) if inward else list(contour)
    outer = offset_polyline(contour, width)
    poly = outer + inner[::-1]
    return prism(poly, depth, loc=loc, mat=mat, rot=rot, name=name)


def rotate_about(objs, center, euler_deg):
    """Rotate already-built parts rigidly about a world point."""
    c = Vector(center)
    M = Matrix.Translation(c) @ to_matrix((0, 0, 0), euler_deg) @ Matrix.Translation(-c)
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        o.data.transform(M)
    return objs


def move(objs, offset):
    M = Matrix.Translation(Vector(offset))
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        o.data.transform(M)
    return objs


# --------------------------------------------------------------------------
# 2D helpers
# --------------------------------------------------------------------------
def offset_polyline(pts, d):
    """Offset open polyline to its left (travel direction) by d, mitred."""
    P = [Vector(p) for p in pts]
    n = len(P)
    normals = []
    for i in range(n - 1):
        t = (P[i + 1] - P[i]).normalized()
        normals.append(Vector((-t.y, t.x)))
    out = []
    for i in range(n):
        if i == 0:
            nn = normals[0]
            k = 1.0
        elif i == n - 1:
            nn = normals[-1]
            k = 1.0
        else:
            a, b = normals[i - 1], normals[i]
            nn = (a + b)
            if nn.length < 1e-6:
                nn = a
            nn.normalize()
            k = 1.0 / max(0.35, nn.dot(a))
        q = P[i] + nn * d * k
        out.append((q.x, q.y))
    return out


def arc_pts(cx, cy, r, a0, a1, n, ry=None):
    """Points on an (elliptic) arc, angles in degrees, inclusive."""
    ry = r if ry is None else ry
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def mirror_x_contour(half):
    """half: points from the left base (negative x) up to the centre top (x=0).
    Returns the full symmetric contour left->right."""
    right = [(-x, z) for x, z in reversed(half) if abs(x) > 1e-6]
    return list(half) + right


# --------------------------------------------------------------------------
# toy shapes
# --------------------------------------------------------------------------
def blob(size, loc=(0, 0, 0), mat="plain.white", rot=(0, 0, 0), p=3.0, segs=16, rings=10, pz=None,
         shade="smooth", name="blob"):
    """Superellipsoid ("squircle" pillow) of full extents `size`. p=2 is an
    ellipsoid, p=3..5 gets boxier with soft rounded corners: the toy look.
    pz: separate exponent for the vertical profile (default = p)."""
    pz = p if pz is None else pz
    rr = sorted(size)[1] / 2
    segs, rings = _segs(segs, rr), _segs(rings, rr)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    ex, ez = 2.0 / p, 2.0 / pz

    def f(c, e):
        return math.copysign(abs(c) ** e, c)

    for v in bm.verts:
        x, y, z = v.co
        rxy = math.hypot(x, y)
        cw, sw = (x / rxy, y / rxy) if rxy > 1e-9 else (0.0, 0.0)
        r = f(rxy, ez)
        v.co = Vector((r * f(cw, ex) * size[0] / 2, r * f(sw, ex) * size[1] / 2, f(z, ez) * size[2] / 2))
    return finish(bm, mat, name, loc, rot, 1.0, shade)


def deform(objs, fn):
    """Apply fn(Vector)->Vector to every vertex (world space, transforms are baked)."""
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        for v in o.data.vertices:
            v.co = fn(v.co.copy())
        o.data.update()
    return objs


def tile_roof(half_w, ridge, y0, y1, mat="plain.roof", rows=5, thick=0.07, step=0.045, overhang=0.0, kick=5.0,
              bevel=None, bseg=1, edges="all", name="tiles"):
    """Pitched roof (ridge along Y at x=0, eaves at x=+-half_w, z=0) made of
    overlapping tile courses: every course is a slab, the lower edge of each
    steps out so the roof reads as soft bands from above.  Returns parts."""
    p = []
    L = y1 - y0
    yc = (y0 + y1) / 2
    run = math.hypot(half_w, ridge)
    ang = math.degrees(math.atan2(ridge, half_w))
    seg = run / rows
    for s in (-1, 1):
        for i in range(rows):
            t = (i + 0.5) / rows
            # centre of the course on the slope, pushed out along the normal
            cx = s * half_w * (1 - t)
            cz = ridge * t
            nx, nz = s * math.sin(math.radians(ang)), math.cos(math.radians(ang))
            out = thick / 2 + step * (rows - i) / rows
            p.append(box((seg * 1.12 + (overhang if i == 0 else 0), L, thick),
                         (cx + nx * out + (s * overhang / 2 if i == 0 else 0), yc, cz + nz * out),
                         mat, rot=(0, s * (ang + kick), 0), bevel=min(0.025, thick * 0.3) if bevel is None else bevel,
                         seg=bseg, bevel_edges=edges, name=name))
    return p


# --------------------------------------------------------------------------
# clay-look helpers: profile sweeps (rounded frames / trims) + AO cuts
# --------------------------------------------------------------------------
def round_profile(t, d, r, seg=2, back=0.0, u0=0.0):
    """Cross-section of a chunky trim: u = 0 (inner edge) .. t (outer edge),
    v = back (behind, on the wall) .. d (front), front corners rounded by r."""
    r = min(r, t / 2 - 1e-4, d - back - 1e-4)
    pts = [(0.0, back)]
    for i in range(seg + 1):
        a = math.pi / 2 * i / seg            # inner front corner: (0, d-r) -> (r, d)
        pts.append((r - r * math.cos(a), d - r + r * math.sin(a)))
    for i in range(seg + 1):
        a = math.pi / 2 * i / seg            # outer front corner: (t-r, d) -> (t, d-r)
        pts.append((t - r + r * math.sin(a), d - r + r * math.cos(a)))
    pts.append((t, back))
    out = []
    for p in pts:
        if not out or (abs(p[0] - out[-1][0]) > 1e-6 or abs(p[1] - out[-1][1]) > 1e-6):
            out.append(p)
    return [(u + u0, v) for u, v in out]


def rrect_pts(cx, cz, w, h, r=0.0, k=2):
    """Closed rounded-rectangle path (CCW in x/z)."""
    if r <= 1e-6:
        return [(cx - w / 2, cz - h / 2), (cx + w / 2, cz - h / 2), (cx + w / 2, cz + h / 2), (cx - w / 2, cz + h / 2)]
    r = min(r, w / 2, h / 2)
    pts = []
    for (ox, oz, a0) in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                         (-w / 2 + r, -h / 2 + r, 180)):
        for i in range(k + 1):
            a = math.radians(a0 + 90 * i / k)
            pts.append((cx + ox + r * math.cos(a), cz + oz + r * math.sin(a)))
    return pts


def sweep2d(path, profile, mat, closed=True, loc=(0, 0, 0), rot=(0, 0, 0), plane="xz", caps=True, shade="auto",
            name="sweep2d"):
    """Sweep a (u, v) cross-section along a 2D `path` in `plane` (xz: facade,
    v extrudes along +Y; xy: plan, v extrudes along +Z). u is measured outward
    from the path (outward = away from the enclosed area for closed CCW paths,
    to the right of travel for open paths), mitred at corners."""
    P = [Vector(p) for p in path]
    n = len(P)
    if closed:
        area = sum(P[i].x * P[(i + 1) % n].y - P[(i + 1) % n].x * P[i].y for i in range(n))
        if area < 0:
            P = P[::-1]
    segn = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        t = (P[(i + 1) % n] - P[i]).normalized()
        segn.append(Vector((t.y, -t.x)))          # right of travel = outward for CCW
    offs = []
    for i in range(n):
        if closed:
            a, b = segn[i - 1], segn[i]
        else:
            a = segn[max(0, i - 1)]
            b = segn[min(len(segn) - 1, i)]
        m = a + b
        m = a if m.length < 1e-6 else m.normalized()
        offs.append(m / max(0.3, m.dot(a)))
    bm = bmesh.new()

    def V(q, v):
        return (q.x, v, q.y) if plane == "xz" else (q.x, q.y, v)

    rings = [[bm.verts.new(V(P[i] + offs[i] * u, v)) for (u, v) in profile] for i in range(n)]
    m = len(profile)
    for i in (range(n) if closed else range(n - 1)):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(m - 1):
            bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    if not closed and caps:
        for R in (rings[0], rings[-1]):
            try:
                bm.faces.new(R)
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(bm, mat, name, loc, rot, 1.0, shade, recalc=False)


def frame_ring(cx, cz, w, h, yf, t=0.12, d=0.14, r=0.045, seg=2, mat="plain.white", corner=0.0, back=-0.02,
               name="frame"):
    """Chunky rounded window/door frame around a w x h opening on a wall at y=yf
    (front +Y): a profile swept around the opening, so the glass can sit deep."""
    path = rrect_pts(cx, cz, w, h, corner, 2)
    return sweep2d(path, round_profile(t, d, r, seg, back), mat, True, loc=(0, yf, 0), name=name)


def cut(objs, axis, coords):
    """Bisect meshes with planes perpendicular to `axis` at `coords` (extra
    vertices so baked vertex AO has somewhere to live)."""
    ax = "xyz".index(axis)
    no = [0.0, 0.0, 0.0]
    no[ax] = 1.0
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for c in sorted(set(round(c, 4) for c in coords)):
            co = [0.0, 0.0, 0.0]
            co[ax] = c
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=no)
        bm.to_mesh(o.data)
        bm.free()
        if "wn" in o.vertex_groups:
            o.vertex_groups["wn"].add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    return objs


def merge_coords(cs, tol=0.06):
    out = []
    for c in sorted(cs):
        if not out or c - out[-1] > tol:
            out.append(c)
    return out


def part_rects(parts, axis, value, side=1, tol=0.06):
    """Rectangles (a0, a1, b0, b1) in the two tangent axes of every part that
    touches the wall plane `axis`=value (wall faces side*axis)."""
    ax = "xyz".index(axis)
    ta, tb = [i for i in range(3) if i != ax]
    out = []
    for o in parts:
        vs = [v.co for v in o.data.vertices]
        if not vs:
            continue
        mn = [min(v[i] for v in vs) for i in range(3)]
        mx = [max(v[i] for v in vs) for i in range(3)]
        near = mn[ax] if side > 0 else mx[ax]
        far = mx[ax] if side > 0 else mn[ax]
        if abs(near - value) <= tol or (min(near, far) < value < max(near, far)):
            out.append((mn[ta], mx[ta], mn[tb], mx[tb]))
    return out


def cut_around(obj, rects, axis="y", side=1, margin=0.14, inner=0.03, hlines=()):
    """Local AO refinement of a wall face (faces pointing side*axis): first
    horizontal lines (second tangent axis, normally z) at every rect's
    b0-margin, b0+inner, b1-inner, b1+margin (+ `hlines`), then vertical lines
    a0-margin, a0+inner, a1-inner, a1+margin only inside the strips the rect
    spans, so the baked vertex AO rings windows, sills, bands... without a
    full-wall grid."""
    ax = "xyz".index(axis)
    ta, tb = [i for i in range(3) if i != ax]
    bm = bmesh.new()
    bm.from_mesh(obj.data)

    def facing():
        return [f for f in bm.faces if f.normal[ax] * side > 0.9]

    def bisect(fs, axi, c):
        if not fs:
            return
        es = list({ed for f in fs for ed in f.edges})
        vs = list({v for f in fs for v in f.verts})
        co = [0.0, 0.0, 0.0]
        co[axi] = c
        no = [0.0, 0.0, 0.0]
        no[axi] = 1.0
        bmesh.ops.bisect_plane(bm, geom=fs + es + vs, dist=1e-4, plane_co=co, plane_no=no)
        bm.normal_update()

    hs = list(hlines)
    for (a0, a1, b0, b1) in rects:
        hs += [b0 - margin, b0 + inner, b1 - inner, b1 + margin]
    for c in merge_coords(hs, 0.05):
        bisect(facing(), tb, c)
    for (a0, a1, b0, b1) in rects:
        lo, hi = b0 - margin - 0.051, b1 + margin + 0.051
        for c in (a0 - margin, a0 + inner, a1 - inner, a1 + margin):
            fs = []
            for f in facing():
                cs = [v.co for v in f.verts]
                if min(q[tb] for q in cs) >= lo and max(q[tb] for q in cs) <= hi and \
                        min(q[ta] for q in cs) < c < max(q[ta] for q in cs):
                    fs.append(f)
            bisect(fs, ta, c)
    bm.to_mesh(obj.data)
    bm.free()
    if "wn" in obj.vertex_groups:
        obj.vertex_groups["wn"].add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    return obj


def cluster_rects(rects, gap=0.0):
    """Merge overlapping rects (grown by gap) into their union bboxes."""
    rs = [list(r) for r in rects]
    changed = True
    while changed:
        changed = False
        out = []
        for r in rs:
            for q in out:
                if not (r[1] + gap <= q[0] or q[1] + gap <= r[0] or r[3] + gap <= q[2] or q[3] + gap <= r[2]):
                    q[0], q[1], q[2], q[3] = min(q[0], r[0]), max(q[1], r[1]), min(q[2], r[2]), max(q[3], r[3])
                    changed = True
                    break
            else:
                out.append(r)
        rs = out
    return [tuple(r) for r in rs]


def ao_wall(wall, parts, faces=(("y", 1),), margin=0.14, ground=(0.14, 0.42), min_area=0.02, wide=0.8, gap=0.1):
    """Refine `wall` for vertex AO around the parts in `parts` touching its
    faces (list of (axis, side)); the wall plane is taken from the wall bbox.
    Touching parts are clustered (a window + its sill + flower box = one
    rect); parts spanning > `wide` of the wall (bands, plinth, cornice) only
    add horizontal lines. Also adds ground-contact lines (all faces)."""
    vs = [v.co for v in wall.data.vertices]
    zmin, zmax = min(v.z for v in vs), max(v.z for v in vs)
    for axis, side in faces:
        ax = "xyz".index(axis)
        ta = [i for i in range(3) if i != ax][0]
        span = max(v[ta] for v in vs) - min(v[ta] for v in vs)
        val = max(v[ax] for v in vs) if side > 0 else min(v[ax] for v in vs)
        rects, hl = [], []
        for r in part_rects(parts, axis, val, side):
            if (r[1] - r[0]) > wide * span:
                hl += [r[2] - margin * 0.7, r[2] + 0.02, r[3] - 0.02, r[3] + margin * 0.7]
            elif (r[1] - r[0]) * (r[3] - r[2]) >= min_area:
                rects.append(r)
        hl = [z for z in hl if zmin + 0.03 < z < zmax - 0.03]
        cut_around(wall, cluster_rects(rects, gap), axis, side, margin, hlines=hl)
    if ground:
        cut(wall, "z", [z for z in ground if zmin + 0.03 < z < zmax - 0.03])
    return wall


# --------------------------------------------------------------------------
# foliage: clumps of chunky leaf "lenses" (GoGo-style leafy canopies)
# --------------------------------------------------------------------------
def _leaf_lens(bm, c, n, tip, size, thick, layer, dark, rgb, double=False):
    """One pillowy leaf: rounded teardrop outline (8 rim verts) with a raised
    centre (8 tris; `double` adds an underside), in the plane normal to n."""
    n = n.normalized()
    tip = (tip - n * tip.dot(n)).normalized()
    side = n.cross(tip)
    L, Wd = size, size * 0.66
    rim2d = [(0.5, 0.0), (0.26, 0.4), (-0.08, 0.5), (-0.38, 0.33), (-0.5, 0.0), (-0.38, -0.33), (-0.08, -0.5),
             (0.26, -0.4)]
    rim = []
    for (a, b) in rim2d:
        # slight cup: the rim bends down away from the normal
        q = c + tip * (a * L) + side * (b * Wd) - n * ((abs(b) + max(0.0, -a) * 0.5) * thick * 0.7)
        rim.append(bm.verts.new(q))
    top = bm.verts.new(c + n * thick - tip * (0.04 * L))
    vs = rim + [top]
    k = len(rim)
    for i in range(k):
        bm.faces.new((rim[i], rim[(i + 1) % k], top))
    if double:
        bot = bm.verts.new(c - n * thick * 0.35)
        vs.append(bot)
        for i in range(k):
            bm.faces.new((rim[(i + 1) % k], rim[i], bot))
    col = (1 - rgb[0] * (1 - dark), 1 - rgb[1] * (1 - dark), 1 - rgb[2] * (1 - dark), 0.0)
    for v in vs:
        v[layer] = col


def leaf_clump(center, R, mat="leaf", n=40, seed=0, flat=0.85, leaf=0.42, core=True, zmin=-0.45, droop=28.0,
               vary=0.16, base_dark=0.0, name="clump"):
    """Leafy clump: a hidden low-poly core blob + `n` overlapping chunky leaves on
    its surface (Fibonacci spread, upper part only), tips draping outward/down
    like shingles. Per-leaf darkening/yellowing goes to the `vdark` attribute
    (multiplied into the baked AO). Returns parts."""
    import random
    rnd = random.Random(seed)
    c0 = Vector(center)
    out = []
    if core:
        global SEG_SCALE
        keep, SEG_SCALE = SEG_SCALE, None          # the core is mostly hidden: keep it cheap
        out.append(blob((R * 1.8, R * 1.8, R * 1.8 * flat), c0, mat, p=2.0, segs=7, rings=4, name=name + "core"))
        SEG_SCALE = keep
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("vdark")
    golden = math.pi * (3 - math.sqrt(5))
    pts = []
    i = 0
    total = int(n / max(0.2, (1 - zmin) / 2)) + 1
    while len(pts) < n and i < total * 3:
        z = 1 - 2 * (i + 0.5) / total
        i += 1
        if z < zmin:
            continue
        r = math.sqrt(max(0.0, 1 - z * z))
        a = golden * i + rnd.uniform(-0.3, 0.3)
        pts.append(Vector((math.cos(a) * r, math.sin(a) * r, z)))
    for d in pts:
        nrm = Vector((d.x, d.y, d.z / max(flat, 0.3))).normalized()
        pos = c0 + Vector((d.x * R, d.y * R, d.z * R * flat)) * rnd.uniform(1.0, 1.1)
        down = Vector((0, 0, -1))
        tip = down - nrm * down.dot(nrm)
        if tip.length < 1e-3:
            ang = rnd.uniform(0, math.tau)
            tip = Vector((math.cos(ang), math.sin(ang), 0))
        tip.normalize()
        # lift the leaf a little off the surface (shingle overlap), random twist
        lift = math.radians(droop * rnd.uniform(0.5, 1.0))
        nn = (nrm * math.cos(lift) - tip * math.sin(lift)).normalized()
        tw = math.radians(rnd.uniform(-35, 35))
        side = nn.cross(tip)
        tip2 = (tip * math.cos(tw) + side * math.sin(tw)).normalized()
        sz = leaf * rnd.uniform(0.85, 1.15)
        dark = min(0.6, base_dark + rnd.uniform(0.0, vary) + (1 - d.z) * 0.07)   # undersides a bit deeper
        rgb = (1.0, 1.0, 1.0) if rnd.random() < 0.7 else (0.96, 1.0, 0.8)   # some leaves a touch yellower
        _leaf_lens(bm, pos, nn, tip2, sz, sz * 0.15, layer, dark, rgb)
    out.append(finish(bm, mat, name, shade="smooth", recalc=False))
    return out


# --------------------------------------------------------------------------
# foliage on arbitrary soft shapes (boxy hedges, cones, teardrops)
# --------------------------------------------------------------------------
def superellipsoid_fn(size, p=3.0, pz=None):
    """Shape function for leaf_cover: unit direction -> point on the
    superellipsoid |x/a|^p + |y/b|^p + |z/c|^pz = 1 (full extents `size`) hit by
    the ray from the centre along it (radial projection keeps flat faces evenly
    sampled, unlike the parametric `blob` mapping)."""
    pz = p if pz is None else pz
    a, b, c = size[0] / 2, size[1] / 2, size[2] / 2

    def fn(d):
        x, y, z = d
        sxy = abs(x / a) ** p + abs(y / b) ** p
        sz = abs(z / c) ** pz
        if abs(p - pz) < 1e-9:
            t = (sxy + sz) ** (-1.0 / p)
        else:
            lo, hi = 0.0, 4.0 * max(a, b, c)
            for _ in range(40):
                t = (lo + hi) / 2
                if sxy * t ** p + sz * t ** pz > 1.0:
                    hi = t
                else:
                    lo = t
            t = (lo + hi) / 2
        return Vector((x * t, y * t, z * t))
    return fn


def taper_fn(base, k):
    """Wrap a shape fn: scale x/y by k(t) where t = 0 (bottom) .. 1 (top) of the base shape."""
    hz = base(Vector((0, 0, 1))).z

    def fn(d):
        q = base(d)
        t = (q.z / hz + 1) / 2 if hz > 1e-9 else 0.5
        s = k(max(0.0, min(1.0, t)))
        return Vector((q.x * s, q.y * s, q.z))
    return fn


def _shape_normal(fn, d, eps=0.02):
    d = Vector(d).normalized()
    t1 = d.orthogonal().normalized()
    t2 = d.cross(t1)
    a = fn((d + t1 * eps).normalized()) - fn((d - t1 * eps).normalized())
    b = fn((d + t2 * eps).normalized()) - fn((d - t2 * eps).normalized())
    n = a.cross(b)
    if n.length < 1e-9:
        return d
    n.normalize()
    if n.dot(fn(d)) < 0 and fn(d).length > 1e-6:
        n = -n
    return n


def shape_mesh(fn, center, mat, segs=10, rings=6, scale=1.0, shade="smooth", name="shape"):
    """Closed mesh of a shape fn (UV sphere mapped through fn)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    c = Vector(center)
    for v in bm.verts:
        v.co = c + fn(v.co.normalized()) * scale
    return finish(bm, mat, name, shade=shade)


def leaf_cover(center, fn, mat="leaf", n=60, seed=0, leaf=0.4, zmin=-0.3, droop=26.0, vary=0.16, base_dark=0.0,
               core=True, core_segs=(10, 6), lift=1.04, name="cover"):
    """Chunky pillow leaves spread evenly (farthest-point sampling by surface
    distance) over a shape fn (`superellipsoid_fn`, `taper_fn`...), tips draping
    down like shingles, plus a hidden core mesh of the same shape. zmin: lowest
    normalised height (-1..1) that still gets leaves. Returns parts."""
    import random
    rnd = random.Random(seed)
    c0 = Vector(center)
    out = []
    if core:
        out.append(shape_mesh(fn, c0, mat, core_segs[0], core_segs[1], scale=0.94, name=name + "core"))
    # candidates: area-ish uniform via many Fibonacci directions, then farthest-point picks
    m = max(600, n * 14)
    golden = math.pi * (3 - math.sqrt(5))
    hz = fn(Vector((0, 0, 1))).z
    cands = []
    for i in range(m):
        z = 1 - 2 * (i + 0.5) / m
        r = math.sqrt(max(0.0, 1 - z * z))
        d = Vector((math.cos(golden * i) * r, math.sin(golden * i) * r, z))
        q = fn(d)
        if hz > 1e-9 and q.z / hz < zmin:
            continue
        cands.append((d, q))
    if not cands:
        return out
    picked = [max(range(len(cands)), key=lambda k: cands[k][1].z)]
    dist = [(cands[k][1] - cands[picked[0]][1]).length for k in range(len(cands))]
    while len(picked) < min(n, len(cands)):
        k = max(range(len(cands)), key=lambda j: dist[j] * (0.85 + 0.3 * rnd.random()))
        picked.append(k)
        qk = cands[k][1]
        for j in range(len(cands)):
            dd = (cands[j][1] - qk).length
            if dd < dist[j]:
                dist[j] = dd
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("vdark")
    for k in picked:
        d, q = cands[k]
        nrm = _shape_normal(fn, d)
        pos = c0 + q * lift * rnd.uniform(1.0, 1.04)
        down = Vector((0, 0, -1))
        tip = down - nrm * down.dot(nrm)
        if tip.length < 1e-3:
            ang = rnd.uniform(0, math.tau)
            tip = Vector((math.cos(ang), math.sin(ang), 0))
        tip.normalize()
        lf = math.radians(droop * rnd.uniform(0.5, 1.0))
        nn = (nrm * math.cos(lf) - tip * math.sin(lf)).normalized()
        tw = math.radians(rnd.uniform(-35, 35))
        side = nn.cross(tip)
        tip2 = (tip * math.cos(tw) + side * math.sin(tw)).normalized()
        sz = leaf * rnd.uniform(0.88, 1.12)
        zn = q.z / hz if hz > 1e-9 else 0.0
        dark = min(0.6, base_dark + rnd.uniform(0.0, vary) + (1 - zn) * 0.05)
        rgb = (1.0, 1.0, 1.0) if rnd.random() < 0.7 else (0.96, 1.0, 0.8)
        _leaf_lens(bm, pos, nn, tip2, sz, sz * 0.15, layer, dark, rgb)
    out.append(finish(bm, mat, name, shade="smooth", recalc=False))
    return out


def ribbon(path, widths, mat, thick=0.04, keel=0.0, up=(0, 0, 1), shade="smooth", name="ribbon"):
    """Thick strip along a 3D polyline `path` with per-point half `widths`
    (palm fronds, banners, sashes). `up` gives the strip's face normal hint;
    keel > 0 folds the strip into a shallow V along its spine (frond rib)."""
    P = [Vector(p) for p in path]
    U = Vector(up).normalized()
    bm = bmesh.new()
    rows = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        s = t.cross(U)
        if s.length < 1e-6:
            s = t.orthogonal()
        s.normalize()
        nrm = s.cross(t).normalized()
        w = widths[i]
        k = keel * w
        top = [bm.verts.new(p - s * w - nrm * k), bm.verts.new(p + nrm * thick * 0.5), bm.verts.new(p + s * w - nrm * k)]
        bot = [bm.verts.new(p - s * w - nrm * (k + thick * 0.3)), bm.verts.new(p - nrm * thick * 0.5),
               bm.verts.new(p + s * w - nrm * (k + thick * 0.3))]
        rows.append((top, bot))
    for i in range(len(rows) - 1):
        (ta, ba), (tb, bb) = rows[i], rows[i + 1]
        for j in range(2):
            bm.faces.new((ta[j], ta[j + 1], tb[j + 1], tb[j]))
            bm.faces.new((ba[j + 1], ba[j], bb[j], bb[j + 1]))
        bm.faces.new((ba[0], ta[0], tb[0], bb[0]))
        bm.faces.new((ta[2], ba[2], bb[2], tb[2]))
    t0, b0 = rows[0]
    bm.faces.new((t0[0], b0[0], b0[1], t0[1]))
    bm.faces.new((t0[1], b0[1], b0[2], t0[2]))
    t1, b1 = rows[-1]
    bm.faces.new((t1[1], b1[1], b1[0], t1[0]))
    bm.faces.new((t1[2], b1[2], b1[1], t1[1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return finish(bm, mat, name, shade=shade, recalc=False)

"""The mark of the game as raised geometry: a tulip. Uses `plain.mark` (white)
so the scooter's trim recolour (`plain.white`) never touches it."""
from mathutils import Vector

from . import geo

MARK_MAT = "plain.mark"   # white, see mats.PALETTE


def tulip(size=0.36, depth=0.018, mat=MARK_MAT):
    """The mark in local XY (x right, y up), front facing +Z, bottom-centre at the
    origin, extruded 0..depth. Returns parts (world space at origin)."""
    s = size
    cup = [(-0.34, 0.90), (-0.36, 0.60), (-0.24, 0.42), (0.0, 0.34), (0.24, 0.42), (0.36, 0.60), (0.34, 0.90),
           (0.17, 0.72), (0.0, 1.0), (-0.17, 0.72)]
    stem = [(-0.05, 0.0), (0.05, 0.0), (0.05, 0.33), (-0.05, 0.33)]
    leaf = [(0.07, 0.02), (0.24, 0.10), (0.32, 0.30), (0.14, 0.22), (0.07, 0.14)]
    return [geo.prism([(x * s, y * s) for x, y in pts], depth * k, mat=mat, plane="xy", shade="flat", name=n)
            for pts, k, n in ((cup, 1.0, "mark_cup"), (stem, 0.9, "mark_stem"), (leaf, 0.9, "mark_leaf"))]


def place(parts, loc, face):
    """Rotate the parts so local +Z points along `face` ('+x', '-x', '-y', '+y'),
    then move to loc (bottom-centre of the mark on that face)."""
    rot = {"+x": (90, 0, 90), "-x": (90, 0, -90), "-y": (90, 0, 0), "+y": (90, 0, 180)}[face]
    M = geo.to_matrix(loc, rot)
    for o in parts:
        o.data.transform(M)
        if M.determinant() < 0:
            o.data.flip_normals()
    return parts


def mark_on(loc, face, size=0.36, depth=0.018, mat=MARK_MAT):
    return place(tulip(size, depth, mat), loc, face)


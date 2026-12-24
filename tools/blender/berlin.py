"""Berlin kit: pastel Altbau apartment blocks (bodies + zinc / roof-garden
tops), street props and the mini Fernsehturm landmark.

Same contract as the other city kits (citykits.py, DESIGN.md):
`berlin_body_2/3/4` = 4 m wide, 4 m deep wall block centred on the origin,
front +Y, flat top at floors x 2.6 m, walls `tint` (pastel), door / accents
`tint2`, glass `window`; `berlin_top_a/b` sit on the body top (origin = body
top centre), roof surfaces have "roof" in the material name.

Style: GoGo-toy: fat stucco window surrounds, balconies spilling plants, a
Spaeti with crates, cute flat street-art patches (dots, waves, hearts,
smileys) instead of real graffiti."""
import math
import random

from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

import buildings as B
import citykits as K
import clutter
import greenery
import storefronts as SF

FLOOR = B.FLOOR
W = B.W
HALF = B.HALF
YF = HALF
IRON = "plain.iron"
ST = "plain.stucco"
ZINC = "plain.roofzinc"
TOP_AO = K.TOP_AO


def _colors():
    mats.get(ZINC, "#A7B3C0")
    mats.get("plain.plinth", "#8E949C")
    mats.get("lamp.green", "#59D97A")
    mats.get("plain.anthracite", "#3B4048")


# --------------------------------------------------------------------------
# kit pieces
# --------------------------------------------------------------------------
def altbau_window(x, z0, w, h, yf, pediment=False, box=None, seed=0):
    """Tall Altbau window: fat stucco frame, cross bars, sill on little
    corbels, a hood (or a triangular pediment), optional flower box."""
    p = K.kwin(x, z0, w, h, yf, trim=ST, t=0.13, out=0.13, sill=box is None, bar=True, hood=not pediment)
    p.append(geo.box((w + 0.02, 0.05, 0.055), (x, yf + 0.04, z0 + h * 0.66), ST, skip=("-y",), name="transom"))
    if pediment:
        p.append(geo.prism([(-w / 2 - 0.26, 0.0), (w / 2 + 0.26, 0.0), (0.0, 0.34)], 0.18,
                           (x, yf + 0.08, z0 + h + 0.15), ST, plane="xz", bevel=0.04, name="pediment"))
    if box:
        p += B.flower_box(x, z0 - 0.08, w + 0.3, yf + 0.04, box=box, seed=seed)
    return p


def berlin_balcony(x, w, z, yf, seed=0, d=0.75):
    """Steel-and-concrete add-on balcony: slab, iron railing with flower
    boxes hung on it, a couple of pots and trailing greenery."""
    rnd = random.Random(seed)
    p = [geo.box((w, d, 0.16), (x, yf + d / 2, z - 0.08), ST, bevel=0.05, seg=1, bevel_edges="vis", skip=("-y",),
                 name="bslab")]
    p += K.iron_railing(x - w / 2 + 0.04, x + w / 2 - 0.04, yf + d - 0.05, z, h=0.75, spacing=0.3, sides=d - 0.12,
                        curls=False)
    p += K.planter_strip(x + rnd.uniform(-0.15, 0.15), yf + d + 0.05, z + 0.42, min(1.1, w - 0.3), d=0.22,
                         box="tint2", seed=seed, blooms=("plain.red", "plain.pink", "plain.white"))
    p += K.pot_plant(x - w / 2 + 0.3, yf + 0.3, z, s=1.4, bloom=None, seed=seed + 2)
    p += K.trailing(x + w / 2 - 0.25, yf + d + 0.02, z - 0.06, s=1.0, seed=seed)
    return p


def bike(x, y, frame="tint2", yaw=0.0):
    """Tiny parked bike (side view along X) for pavements."""
    q = []
    for dx in (-0.42, 0.42):
        q.append(geo.torus(0.3, 0.03, (dx, 0, 0.32), "plain.rubber", rot=(90, 0, 0), segs=12, rsegs=4, name="btyre"))
    for a, b in (((-0.42, 0, 0.32), (0.0, 0, 0.32)), ((0.0, 0, 0.32), (0.3, 0, 0.78)), ((-0.42, 0, 0.32),
                                                                                       (-0.1, 0, 0.72)),
                 ((-0.1, 0, 0.72), (0.0, 0, 0.32)), ((-0.1, 0, 0.72), (0.3, 0, 0.72)), ((0.3, 0, 0.78), (0.42, 0, 0.32))):
        q.append(geo.tube(a, b, 0.025, frame, segs=4))
    q.append(geo.box((0.2, 0.08, 0.05), (-0.12, 0, 0.78), "plain.dark", name="saddle"))
    q.append(geo.box((0.04, 0.4, 0.035), (0.3, 0, 0.86), "plain.dark", name="bar"))
    geo.rotate_about(q, (0, 0, 0), (0, 0, yaw))
    geo.move(q, (x, y, 0))
    return q


# --------------------------------------------------------------------------
# bodies
# --------------------------------------------------------------------------
BERLIN_WALL = {2: "#F4C3B5", 3: "#BFE3D3", 4: "#F3DFA2"}     # salmon / mint / sand
BERLIN_ACCENT = {2: "#3A6EA5", 3: "#C24D3B", 4: "#2F7A5A"}


def berlin_body(floors):
    _colors()
    H = floors * FLOOR
    mats.set_color("tint", BERLIN_WALL[floors])
    mats.set_color("tint2", BERLIN_ACCENT[floors])
    wall = K.body_wall(H)
    p = []
    # rusticated grey plinth + stucco bands + cornice
    p.append(geo.box((W - 0.02, 0.08, 0.7), (0, YF + 0.03, 0.35), "plain.plinth", bevel=0.03, skip=("-y", "-z"),
                     name="plinth"))
    p.append(geo.box((W, 0.22, 0.2), (0, YF + 0.09, FLOOR - 0.02), ST, bevel=0.06, seg=1, bevel_edges="vis",
                     skip=("-y",), name="band"))
    p.append(geo.box((W, 0.38, 0.28), (0, YF + 0.15, H - 0.14), ST, bevel=0.1, seg=2, skip=("-y",), name="cornice"))
    for i in range(9 if floors < 4 else 0):   # chunky dentils under the cornice
        p.append(geo.box((0.16, 0.12, 0.12), (-1.8 + i * 0.45, YF + 0.06, H - 0.36), ST, bevel=0.03,
                         skip=("-y",), name="dentil"))
    if floors == 2:
        # Spaeti: lit shop window with a coloured sign, glazed door, crates + bench outside
        p += K.kwin(-0.75, 0.75, 1.75, 1.55, YF, trim="plain.anthracite", glass="window.shop", t=0.12, out=0.14,
                    sill=True, bar=True, sill_mat="plain.anthracite")
        p.append(geo.box((2.3, 0.14, 0.44), (-0.75, YF + 0.07, 2.66), "plain.anthracite", bevel=0.05, seg=1,
                         skip=("-y",), name="shopsign"))
        for k, m in enumerate(("plain.yellow", "plain.pink", "plain.sky", "plain.yellow", "plain.mint")):
            p.append(geo.box((0.26, 0.035, 0.24), (-1.55 + k * 0.4, YF + 0.16, 2.66), m, name="sglyph"))
        p += K.kdoor(1.25, 0.95, 2.2, YF, mat="tint2", trim=ST, arch=False, glass=True, knob="plain.metal")
        for k in range(2):
            c = Vector((-1.45 + k * 0.5, YF + 0.42, 0.0))
            p.append(geo.box((0.42, 0.32, 0.3), c + Vector((0, 0, 0.15)), ("plain.orange", "plain.sky")[k],
                             bevel=0.03, name="crate"))
            for j in range(3):
                p.append(geo.cyl(0.04, 0.12, c + Vector((-0.12 + j * 0.12, 0, 0.36)),
                                 ("plain.green", "plain.dark", "plain.gold")[j], segs=6, name="bottle"))
        p.append(geo.box((1.0, 0.36, 0.06), (-0.2, YF + 0.32, 0.46), "plain.wood", bevel=0.02, name="bench"))
        for dx in (-0.4, 0.4):
            p.append(geo.box((0.06, 0.3, 0.44), (-0.2 + dx, YF + 0.32, 0.22), "plain.metal", name="benchleg"))
        p += SF.mural(0.45, 1.95, 0.08, 0.68, YF + 0.06, seed=floors, base="plain.pink", n=2, face=False)
        p += altbau_window(-0.95, FLOOR + 0.55, 0.78, 1.45, YF, box="tint2", seed=1)
        p += berlin_balcony(1.0, 1.4, FLOOR + 0.2, YF, seed=4)
        p += altbau_window(1.0, FLOOR + 0.3, 0.72, 1.75, YF)
    else:
        # grand double door with transom + a side window behind a little grille
        dx = 1.15 if floors == 3 else -1.15
        p += K.kdoor(dx, 1.2, 2.35, YF, mat="tint2", trim=ST, arch=True, step=True, knob="plain.gold")
        p.append(geo.box((0.04, 0.06, 1.4), (dx, YF + 0.07, 0.95), ST, name="doorsplit"))
        wx = -dx * 0.95
        p += K.kwin(wx, 0.95, 0.9, 1.3, YF, trim=ST, t=0.12, out=0.13, sill=True, bar=True)
        p += SF.mural(wx - 0.85, wx + 0.85, 0.06, 0.66, YF + 0.06, seed=floors + 5,
                      base=("plain.sky", "plain.yellow")[floors % 2], n=2, face=False)
        for k in range(1, floors):
            z = k * FLOOR
            if floors == 4:
                # white stucco Erker (box bay) on floors 1-3 at -X, balconies at +X on floors 1 + 3
                ex = -1.0
                if k == 1:
                    p.append(geo.box((1.7, 0.6, 3 * FLOOR - 0.2), (ex, YF + 0.28, FLOOR + (3 * FLOOR - 0.2) / 2 - 0.1),
                                     ST, bevel=0.1, seg=2, bevel_edges="z", skip=("-y",), name="erker"))
                    p.append(geo.box((1.82, 0.7, 0.16), (ex, YF + 0.33, FLOOR - 0.12), "tint2", bevel=0.05, seg=1,
                                     bevel_edges="vis", skip=("-y",), name="erkerbase"))
                    p.append(geo.box((1.82, 0.7, 0.16), (ex, YF + 0.33, 4 * FLOOR - 0.3), "tint2", bevel=0.05, seg=1,
                                     bevel_edges="vis", skip=("-y",), name="erkercap"))
                p += K.kwin(ex, z + 0.5, 1.05, 1.4, YF + 0.58, trim="plain.white", t=0.11, out=0.1, sill=True,
                            bar=True)
                if k == 2:
                    p += altbau_window(1.05, z + 0.5, 0.78, 1.5, YF, box="tint2", seed=k)
                else:
                    p += berlin_balcony(1.05, 1.5, z + 0.2, YF, seed=k * 3)
                    p += altbau_window(1.05, z + 0.3, 0.7, 1.75, YF, pediment=(k == 1))
            else:
                bal = k == 1
                p += altbau_window(-0.98, z + 0.5, 0.78, 1.5, YF, pediment=(k == 1), box="tint2" if k == 2 else None,
                                   seed=k)
                if bal:
                    p += berlin_balcony(0.98, 1.45, z + 0.2, YF, seed=k + 7)
                    p += altbau_window(0.98, z + 0.3, 0.72, 1.75, YF, pediment=True)
                else:
                    p += altbau_window(0.98, z + 0.5, 0.78, 1.5, YF, box="tint2", seed=k + 1)
            if k < floors - 1:
                p.append(geo.box((W - 0.04, 0.12, 0.12), (0, YF + 0.05, z + FLOOR - 0.04), ST, bevel=0.04, seg=1,
                                 skip=("-y",), name="band"))
    p += K.back_windows(floors)
    return K.finish_body(wall, p, f"berlin_body_{floors}", H, back=floors < 4)


for _f in (2, 3, 4):
    model(f"berlin_body_{_f}", "berlin", dims={"x": (4.0, 4.0), "y": (4.0, 5.2), "z": (_f * FLOOR, _f * FLOOR)},
          budget=4000)((lambda f: (lambda: [berlin_body(f)]))(_f))


# --------------------------------------------------------------------------
# tops: zinc roof / roof garden
# --------------------------------------------------------------------------
def berlin_top(kind):
    _colors()
    mats.set_color("tint", "#F3DFA2")
    p = []
    if kind == "a":
        # Berlin zinc roof: steep front + back slopes, flat top, two zinc dormers, chimney, solar panels
        p.append(geo.box((4.0, 3.92, 1.5), (0, 0, 0.75), ZINC, taper=(1.0, 0.52), bevel=0.06, seg=1,
                         bevel_edges="vis", name="roof"))
        for i in range(5):   # standing seams on the slopes (soft ribs)
            x = -1.6 + i * 0.8
            for s in (-1, 1):
                rib = geo.box((0.05, 0.05, 1.62), (x, s * 1.47, 0.75), ZINC, rot=(s * 30.5, 0, 0), name="seam")
                p.append(rib)
        p.append(geo.box((3.9, 2.04, 0.1), (0, 0, 1.52), ZINC, bevel=0.03, name="flat"))
        for x in (-0.95, 0.95):
            p.append(geo.box((0.9, 0.9, 1.0), (x, 1.3, 0.62), ZINC, bevel=0.08, seg=1, bevel_edges="vis",
                             name="dormer"))
            p.append(geo.box((1.04, 1.0, 0.12), (x, 1.32, 1.16), ZINC, bevel=0.04, rot=(-6, 0, 0), name="dcap"))
            p += K.kwin(x, 0.38, 0.5, 0.55, 1.75, trim="plain.white", t=0.08, out=0.08, sill=False, bar=True)
        p.append(geo.box((0.6, 0.6, 1.0), (1.2, -0.9, 1.9), "plain.brick", bevel=0.06, seg=1, bevel_edges="vis",
                         name="chimney"))
        p.append(geo.box((0.72, 0.72, 0.12), (1.2, -0.9, 2.42), ST, bevel=0.04, name="chimcap"))
        p.append(geo.box((1.5, 1.0, 0.08), (-0.6, -0.4, 1.68), "plain.navy", bevel=0.03,
                         name="solar"))
        for k in range(3):
            p.append(geo.box((0.035, 0.98, 0.035), (-1.1 + k * 0.5, -0.4, 1.725), "plain.white", name="solarline"))
        p.append(geo.box((3.94, 0.2, 0.28), (0, 1.92, 0.14), ST, bevel=0.06, seg=1, bevel_edges="vis",
                         name="gutter"))
        return K.finish_top(p, "berlin_top_a")
    # b: roof garden with raised beds, a little tree, deck chairs and string lights
    p.append(geo.box((3.9, 3.9, 0.06), (0, 0, 0.03), "plain.wood", skip=("-z",),
                     name="deck"))
    front = geo.box((W, 0.2, 0.62), (0, 1.9, 0.31), "tint", bevel=0.06, seg=1, bevel_edges="vis", name="parapet")
    p.append(front)
    p.append(geo.box((W, 0.28, 0.08), (0, 1.9, 0.64), "plain.white", bevel=0.03, name="coping"))
    for sx in (-1, 1):
        p.append(geo.box((0.2, 3.7, 0.62), (sx * 1.9, -0.1, 0.31), "tint", bevel=0.06, seg=1, bevel_edges="vis",
                         name="sidewall"))
        p.append(geo.box((0.28, 3.72, 0.08), (sx * 1.9, -0.1, 0.64), "plain.white", bevel=0.03, name="coping"))
    p.append(geo.box((3.6, 0.2, 0.62), (0, -1.9, 0.31), "tint", bevel=0.06, seg=1, bevel_edges="vis",
                     name="backwall"))
    # raised beds: veggies + flowers
    for k, (x, y) in enumerate(((-1.05, 1.2), (0.55, 1.2))):
        p.append(geo.box((1.2, 0.6, 0.42), (x, y, 0.27), "plain.wood", bevel=0.05, seg=1, bevel_edges="vis",
                         name="bed"))
        p += greenery.mound((x, y, 0.5), (1.05, 0.5, 0.32), n=10, seed=50 + k, leaf=0.24)
        for j in range(3):
            if k == 0:
                p.append(geo.sphere(0.07, (x - 0.35 + j * 0.35, y + 0.12, 0.66), "plain.red", segs=6, rings=4,
                                    name="tomato"))
            else:
                p += greenery.bloom((x - 0.35 + j * 0.35, y + 0.08, 0.68), ("plain.yellow", "plain.pink",
                                                                           "plain.white")[j], r=0.08)
    # little tree in a big pot
    pot, sz = clutter.pot(0.32, 0.5, (1.35, -1.25, 0.06), segs=10)
    p += pot
    import props
    tr = props.trunk(0.65, 0.06, 0.045, flare=1.3, segs=6)
    geo.move(tr, (1.35, -1.25, sz - 0.05))
    p.append(tr)
    p += geo.leaf_cover((1.35, -1.25, sz + 0.95), geo.superellipsoid_fn((0.95, 0.95, 0.8), 2.2), "leaf", n=22,
                        seed=21, leaf=0.3, zmin=-0.5, core_segs=(8, 5))
    # two striped deck chairs facing the street
    for i, x in enumerate((-1.2, -0.3)):
        c = Vector((x, -0.35, 0.06))
        p.append(geo.box((0.5, 0.06, 0.36), c + Vector((0, 0.3, 0.18)), "plain.wood", rot=(20, 0, 0), name="dcleg"))
        cl = geo.box((0.5, 0.7, 0.035), c + Vector((0, 0.05, 0.38)), ("plain.sky", "tint2")[i], rot=(-38, 0, 0),
                     name="dcloth")
        p.append(cl)
        p.append(geo.box((0.54, 0.05, 0.05), c + Vector((0, -0.27, 0.66)), "plain.wood", name="dctop"))
        p.append(geo.box((0.04, 0.85, 0.04), c + Vector((-0.27, 0.02, 0.36)), "plain.wood", rot=(-38, 0, 0),
                         name="dcside"))
        p.append(geo.box((0.04, 0.85, 0.04), c + Vector((0.27, 0.02, 0.36)), "plain.wood", rot=(-38, 0, 0),
                         name="dcside"))
    # string lights between two poles
    a, b = Vector((-1.75, -1.7, 0.0)), Vector((1.75, 0.4, 0.0))
    for q in (a, b):
        p.append(geo.cyl(0.035, 2.0, q + Vector((0, 0, 1.0)), "plain.dark", segs=6, name="lpole"))
    n = 9
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        z0 = 1.95 - 0.35 * (1 - (2 * t0 - 1) ** 2)
        z1 = 1.95 - 0.35 * (1 - (2 * t1 - 1) ** 2)
        pa, pb = a.lerp(b, t0) + Vector((0, 0, z0)), a.lerp(b, t1) + Vector((0, 0, z1))
        p.append(geo.tube(pa, pb, 0.008, "plain.dark", segs=3))
        if i:
            p.append(geo.sphere(0.06, pa - Vector((0, 0, 0.07)), "lamp", segs=6, rings=4, name="bulb"))
    p += K.pot_plant(1.45, 1.4, 0.06, s=1.4, bloom="plain.red", seed=7)
    return K.finish_top(p, "berlin_top_b", wall=front)


for _k in ("a", "b"):
    model(f"berlin_top_{_k}", "berlin", dims={"x": (4.0, 4.0), "z": (1.5, 3.1)}, budget=2500,
          ao=TOP_AO)((lambda k: (lambda: [berlin_top(k)]))(_k))


# --------------------------------------------------------------------------
# props
# --------------------------------------------------------------------------
@model("currywurst_stand", "cityprops", dims={"x": (2.0, 2.8), "z": (2.5, 3.4)}, budget=2500)
def build_currywurst_stand():
    """Imbiss kiosk: white hut with a service hatch (+Y), striped `tint`
    awning, glowing menu board, a giant currywurst on a paper tray as the roof
    sign, ketchup + mustard on the counter, a standing table."""
    _colors()
    mats.set_color("tint", "#F2A93B")
    anth = "plain.anthracite"
    p = [geo.box((2.2, 1.6, 2.2), (0, -0.1, 1.1), "plain.white", bevel=0.1, seg=2, bevel_edges="vis", name="hut"),
         geo.box((2.3, 1.7, 0.16), (0, -0.1, 2.28), anth, bevel=0.06, seg=1, name="roof"),
         geo.box((2.22, 0.06, 0.5), (0, 0.71, 0.3), "tint", bevel=0.02, name="skirt"),
         geo.box((1.5, 0.06, 0.9), (-0.2, 0.69, 1.45), "window.shop", name="hatch"),
         geo.box((1.7, 0.4, 0.08), (-0.2, 0.85, 1.0), "plain.metal", bevel=0.03, name="counter")]
    p += SF.straight_awning(-1.12, 1.12, 0.7, 2.2, 0.7, 0.32, 6, valance=0.16, scallop=True, arms=IRON)
    p.append(geo.box((0.5, 0.05, 0.7), (0.78, 0.71, 1.45), "lamp.white", bevel=0.02, name="menu"))
    for k, m in enumerate(("plain.coral", "plain.yellow", "plain.red")):
        p.append(geo.box((0.34, 0.035, 0.12), (0.78, 0.74, 1.68 - k * 0.2), m, name="menuline"))
    for x, m in ((-0.7, "plain.red"), (-0.55, "plain.yellow")):
        p.append(geo.cyl(0.045, 0.2, (x, 0.85, 1.14), m, segs=8, name="squeeze"))
        p.append(geo.cyl(0.015, 0.06, (x, 0.85, 1.27), m, r2=0.0, segs=4, name="nozzle"))
    p.append(geo.box((0.32, 0.2, 0.03), (0.1, 0.85, 1.06), "plain.white", name="plate"))
    for k in range(3):
        p.append(geo.capsule(0.03, 0.1, (0.0 + k * 0.1, 0.85, 1.09), "plain.coral", rot=(90, 0, 0), segs=6, rings=3,
                             name="wurst"))
    # roof sign: giant currywurst on a paper tray with a pick
    p.append(geo.box((1.5, 0.7, 0.22), (0, -0.1, 2.47), "plain.white", bevel=0.06, seg=1, taper=(1.12, 1.15),
                     name="tray"))
    w = geo.capsule(0.24, 1.5, (0, -0.1, 2.72), "plain.coral", rot=(0, 90, 0), segs=12, rings=8, name="bigwurst")
    p.append(w)
    for k in range(4):
        p.append(geo.box((0.04, 0.38, 0.06), (-0.45 + k * 0.3, -0.1, 2.94), "plain.terracottadark",
                         rot=(0, 20, 0), name="cut"))
    p.append(geo.blob((1.1, 0.42, 0.14), (0.05, -0.1, 2.93), "plain.red", p=2.2, segs=12, rings=4, name="sauce"))
    for k in range(5):
        p.append(geo.sphere(0.04, (-0.4 + k * 0.2, -0.05 + 0.06 * (k % 2), 3.0), "plain.orange", segs=5, rings=3,
                            name="curry"))
    p.append(geo.box((0.03, 0.03, 0.42), (0.45, -0.1, 3.08), "plain.wood", rot=(0, 15, 0), name="pick"))
    p.append(geo.box((0.06, 0.06, 0.12), (0.5, -0.1, 3.3), "plain.yellow", rot=(0, 15, 0), name="pickflag"))
    # standing table
    p.append(geo.cyl(0.3, 0.04, (0.95, 1.45, 1.05), "plain.white", segs=12, name="htable"))
    p.append(geo.cyl(0.035, 1.03, (0.95, 1.45, 0.52), anth, segs=6, name="hleg"))
    p.append(geo.cyl(0.2, 0.03, (0.95, 1.45, 0.015), anth, segs=10, name="hfoot"))
    return [util.static(p, "currywurst_stand")]


@model("berlin_bear", "cityprops", dims={"z": (1.8, 2.4)}, budget=2500)
def build_berlin_bear():
    """Cute painted Buddy-bear statue (`tint` body) standing with both arms
    up, painted with bold hearts/dots/stars, on a low stone plinth."""
    mats.set_color("tint", "#F28AB2")
    t = "tint"
    p = [geo.box((1.1, 0.9, 0.24), (0, 0, 0.12), "plain.stone", bevel=0.07, seg=2, bevel_edges="vis", name="plinth")]
    z0 = 0.24
    p.append(geo.blob((0.78, 0.6, 1.0), (0, 0, z0 + 0.85), t, p=2.2, pz=2.0, segs=14, rings=9, name="body"))
    p.append(geo.sphere(0.36, (0, 0.02, z0 + 1.55), t, scale=(1, 0.92, 0.9), segs=14, rings=8, name="head"))
    for s in (-1, 1):
        p.append(geo.sphere(0.13, (s * 0.26, 0.0, z0 + 1.85), t, scale=(1, 0.6, 1), segs=8, rings=5, name="ear"))
        p.append(geo.sphere(0.07, (s * 0.26, 0.06, z0 + 1.85), "plain.white", scale=(1, 0.5, 1), segs=6, rings=3,
                            name="earin"))
        p.append(geo.limb((s * 0.3, 0.0, z0 + 1.15), (s * 0.62, 0.05, z0 + 1.75), 0.13, t, r1=0.11, segs=8,
                          rings=5, name="arm"))
        p.append(geo.sphere(0.12, (s * 0.64, 0.06, z0 + 1.82), t, segs=8, rings=4, name="paw"))
        p.append(geo.limb((s * 0.2, 0.0, z0 + 0.45), (s * 0.24, 0.05, z0 + 0.1), 0.15, t, r1=0.15, segs=8, rings=5,
                          name="leg"))
        p.append(geo.blob((0.3, 0.38, 0.14), (s * 0.24, 0.1, z0 + 0.05), t, p=2.6, segs=8, rings=4, name="foot"))
        p.append(geo.sphere(0.045, (s * 0.12, 0.32, z0 + 1.62), "plain.eye", segs=6, rings=3, name="eye"))
    p.append(geo.sphere(0.15, (0, 0.3, z0 + 1.5), "plain.white", scale=(1.1, 0.8, 0.8), segs=10, rings=5,
                        name="snout"))
    p.append(geo.sphere(0.055, (0, 0.42, z0 + 1.55), "plain.eye", segs=6, rings=3, name="nose"))
    for s in (-1, 1):
        p.append(geo.sphere(0.06, (s * 0.2, 0.3, z0 + 1.46), "plain.blush", scale=(1, 0.5, 0.7), segs=6, rings=3,
                            name="blush"))
    # painted patches on the belly / back (flattened shapes on the surface)
    for k, (x, z, r, m) in enumerate(((0.0, 1.0, 0.16, "plain.yellow"), (-0.22, 0.7, 0.1, "plain.sky"),
                                      (0.2, 0.62, 0.11, "plain.mint"), (0.18, 1.25, 0.08, "plain.white"),
                                      (-0.2, 1.22, 0.09, "plain.lilac"))):
        p.append(geo.sphere(r, (x, 0.29 - abs(x) * 0.25, z0 + z), m, scale=(1, 0.35, 1), segs=8, rings=4,
                            name="patch"))
    p.append(geo.prism([(0.0, -0.12), (0.13, 0.02), (0.07, 0.11), (0.0, 0.05), (-0.07, 0.11), (-0.13, 0.02)], 0.05,
                       (0, 0.31, z0 + 1.0), "plain.red", plane="xz", name="heart"))
    for k, (x, z) in enumerate(((0.0, 0.85), (-0.28, 1.0), (0.28, 0.95))):
        p.append(geo.sphere(0.1, (x, -0.29, z0 + z), ("plain.yellow", "plain.sky", "plain.mint")[k],
                            scale=(1, 0.35, 1), segs=8, rings=4, name="patch"))
    return [util.static(p, "berlin_bear")]


def _ampelmann(c, mat, walking):
    """Flat Ampelmann figure (hat, round head, body, arms/legs) in the XZ plane
    facing +Y at c (height ~0.3)."""
    c = Vector(c)
    d = 0.03
    q = [geo.cyl(0.035, d, c + Vector((0, 0, 0.07)), mat, rot=(90, 0, 0), segs=8, name="amhead"),
         geo.box((0.12, d, 0.018), c + Vector((0, 0, 0.11)), mat, name="ambrim"),
         geo.box((0.06, d, 0.04), c + Vector((0, 0, 0.135)), mat, name="amhat"),
         geo.box((0.06, d, 0.1), c + Vector((0, 0, -0.02)), mat, name="ambody")]
    if walking:
        for a, dx in ((20, 0.025), (-20, -0.025)):
            q.append(geo.box((0.03, d, 0.1), c + Vector((dx, 0, -0.11)), mat, rot=(0, a, 0), name="amleg"))
        q.append(geo.box((0.03, d, 0.08), c + Vector((0.045, 0, 0.0)), mat, rot=(0, -40, 0), name="amarm"))
        q.append(geo.box((0.03, d, 0.08), c + Vector((-0.045, 0, -0.01)), mat, rot=(0, 40, 0), name="amarm"))
    else:
        q.append(geo.box((0.05, d, 0.1), c + Vector((0, 0, -0.11)), mat, name="amleg"))
        q.append(geo.box((0.2, d, 0.03), c + Vector((0, 0, 0.01)), mat, name="amarm"))
    return q


@model("ampelmann_light", "cityprops", dims={"z": (2.6, 3.4)}, budget=1500)
def build_ampelmann_light():
    """Berlin pedestrian light: grey pole, dark signal head with two big
    lenses: red Ampelmann (arms out, unlit) above, the glowing green walking
    Ampelmann (`lamp.green`) below; visors, yellow request box."""
    _colors()
    anth = "plain.anthracite"
    p = [geo.cyl(0.18, 0.12, (0, 0, 0.06), anth, segs=10, bevel=0.03, name="foot"),
         geo.cyl(0.06, 2.9, (0, 0, 1.45), "plain.metal", segs=8, name="pole"),
         geo.sphere(0.07, (0, 0, 2.92), "plain.metal", segs=6, rings=3, name="polecap")]
    hz = 2.2
    p.append(geo.box((0.46, 0.3, 1.0), (0, 0.18, hz), anth, bevel=0.08, seg=2, name="head"))
    for k, (dz, lens_mat, fig_mat, walking) in enumerate(((0.24, "plain.black", "plain.red", False),
                                                          (-0.24, "lamp.green", None, True))):
        c = Vector((0, 0.34, hz + dz))
        p.append(geo.cyl(0.19, 0.04, c, "plain.black" if fig_mat else "plain.dark", rot=(90, 0, 0), segs=14,
                         name="lensring"))
        p.append(geo.cyl(0.16, 0.04, c + Vector((0, 0.02, 0)), lens_mat if fig_mat else "plain.black",
                         rot=(90, 0, 0), segs=14, name="lens"))
        p += _ampelmann(c + Vector((0, 0.045, 0.0)), fig_mat or "lamp.green", walking)
        p.append(geo.torus(0.2, 0.03, c + Vector((0, 0.06, 0.02)), anth, rot=(90, 0, 0), segs=10, rsegs=3,
                           arc=(math.radians(10), math.radians(170)), name="visor"))
    p.append(geo.box((0.04, 0.2, 0.06), (0, 0.04, hz + 0.4), "plain.metal", name="bracket"))
    p.append(geo.box((0.04, 0.2, 0.06), (0, 0.04, hz - 0.4), "plain.metal", name="bracket"))
    # request box
    p.append(geo.box((0.22, 0.14, 0.3), (0, 0.1, 1.1), "plain.yellow", bevel=0.04, seg=1, name="reqbox"))
    p.append(geo.box((0.12, 0.035, 0.06), (0, 0.18, 1.18), "plain.white", name="reqsign"))
    p.append(geo.cyl(0.04, 0.04, (0, 0.18, 1.04), "plain.dark", rot=(90, 0, 0), segs=8, name="reqbutton"))
    return [util.static(p, "ampelmann_light")]


# --------------------------------------------------------------------------
# landmark: mini Fernsehturm
# --------------------------------------------------------------------------
@model("landmark_tvtower", "landmarks", dims={"x": (3.5, 7.0), "z": (11.0, 13.0)}, budget=5000)
def build_landmark_tvtower():
    """Toy Fernsehturm ~12 m: folded white pavilion skirt at the foot, slim
    tapering concrete shaft, silver sphere with a glowing window band
    (`lamp`), red-and-white antenna with a red beacon (`lamp.red`)."""
    import landmarks as LM
    p = [LM.plaza_pad(5.0, 5.0, h=0.16)]
    z0 = 0.16
    # folded pavilion skirt: six soft triangular sails around the foot
    for k in range(6):
        a = k * math.tau / 6
        q = geo.prism([(-0.8, 0.0), (0.8, 0.0), (0.0, 1.3)], 0.22, (0, 0, 0), "plain.white", plane="xz", bevel=0.06,
                      name="fold")
        geo.move(q, (0, 1.05, z0))
        geo.rotate_about(q, (0, 0, 0), (0, 0, math.degrees(a)))
        p.append(q)
    p.append(geo.cyl(1.0, 0.7, (0, 0, z0 + 0.35), "window", segs=12, name="pavilion"))
    p.append(geo.cyl(1.1, 0.12, (0, 0, z0 + 0.76), "plain.white", segs=12, bevel=0.04, name="pavroof"))
    # shaft
    p.append(geo.lathe([(0.62, 0.0), (0.55, 1.5), (0.36, 7.6), (0.33, 8.3)], (0, 0, z0 + 0.7), "plain.stone", segs=14,
                       name="shaft"))
    zs = z0 + 9.55
    R = 1.2
    p.append(geo.cyl(0.42, 0.22, (0, 0, zs - R - 0.02), "plain.stone", segs=12, name="collar"))
    p.append(geo.sphere(R, (0, 0, zs), "plain.metal", segs=20, rings=12, name="sphere"))
    p.append(geo.lathe([(R * 0.98, -0.16), (R * 1.04, -0.12), (R * 1.04, 0.12), (R * 0.98, 0.16)], (0, 0, zs + 0.15),
                       "lamp", segs=20, shade="smooth", name="windowband"))
    for dz in (-0.55, 0.62):   # soft panel bands
        rr = math.sqrt(max(0.0, R * R - dz * dz))
        p.append(geo.torus(rr, 0.03, (0, 0, zs + dz), "plain.zinc", segs=18, rsegs=3, name="panelband"))
    # antenna: red/white bands + beacon
    za = zs + R - 0.1
    h = 0.38
    for k in range(4):
        p.append(geo.cyl(0.13 - k * 0.018, h, (0, 0, za + h / 2 + k * h), ("plain.red", "plain.white")[k % 2],
                         r2=0.12 - k * 0.018, segs=8, name="antenna"))
    p.append(geo.cyl(0.03, 0.3, (0, 0, za + 4 * h + 0.15), "plain.metal", segs=5, name="tip"))
    p.append(geo.sphere(0.09, (0, 0, za + 4 * h + 0.33), "lamp.red", segs=8, rings=4, name="beacon"))
    # plaza greenery
    for sx in (-1, 1):
        p += greenery.mound((sx * 1.95, 1.95, 0.3), (0.7, 0.7, 0.45), n=12, seed=90 + sx, leaf=0.26)
        p += greenery.bloom((sx * 1.9, 2.0, 0.6), ("plain.pink", "plain.yellow")[sx > 0], r=0.1)
    return [K.B.clamp_z(util.static(p, "landmark_tvtower"), 99.0)]

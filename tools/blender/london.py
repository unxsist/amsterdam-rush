"""London kit: terraced townhouses (bodies + chimney-pot tops), street props
and the mini Big Ben landmark.

Same contract as the Paris / Tokyo / Barcelona kits (citykits.py, DESIGN.md):
`london_body_2/3/4` = 4 m wide, 4 m deep wall block centred on the origin,
front +Y, flat top at floors x 2.6 m, walls `tint` (brick / stucco colour),
front door `tint2`, glass `window`; `london_top_a/b` sit on the body top
(origin = body top centre), roof surfaces have "roof" in the material name.

Style: GoGo-toy: red / yellow-stock brick or white stucco, fat white sash
windows, canted bay windows, black spear railings, coloured doors with fan
lights, chunky chimney stacks full of terracotta pots."""
import math

from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

import buildings as B
import citykits as K
import greenery

FLOOR = B.FLOOR
W = B.W
HALF = B.HALF
YF = HALF
IRON = "plain.iron"
ST = "plain.stucco"
SLATE = "plain.roofslate"
TERRA = "plain.terracotta"
TOP_AO = K.TOP_AO
POSTRED = "plain.postred"


def _colors():
    mats.get(POSTRED, "#D8312B")


# --------------------------------------------------------------------------
# kit pieces
# --------------------------------------------------------------------------
def sash(x, z0, w, h, yf, trim="plain.white", sill=True, lintel=True, sill_mat=ST, box=None, seed=0):
    """White sash window: fat frame, one vertical + one meeting-rail bar, stone
    sill, flat stucco lintel with a keystone; optional flower box."""
    p = K.kwin(x, z0, w, h, yf, trim=trim, t=0.11, out=0.12, sill=sill and not box, bar=True, sill_mat=sill_mat)
    p.append(geo.box((w + 0.02, 0.05, 0.055), (x, yf + 0.04, z0 + h * 0.5), trim, skip=("-y",), name="sashbar"))
    if lintel:
        p.append(geo.box((w + 0.42, 0.12, 0.2), (x, yf + 0.06, z0 + h + 0.22), ST, bevel=0.04, seg=1, skip=("-y",),
                         name="lintel"))
        p.append(geo.box((0.18, 0.16, 0.26), (x, yf + 0.08, z0 + h + 0.22), ST, bevel=0.03, taper=(1.25, 1.0),
                         skip=("-y",), name="keystone"))
    if box:
        p += B.flower_box(x, z0 - 0.06, w + 0.3, yf + 0.04, box=box, seed=seed)
    return p


def spear_railing(x0, x1, y, h=0.92, mat=IRON, spacing=0.24):
    """Black area railing with spear tips (front of the house)."""
    L = x1 - x0
    xc = (x0 + x1) / 2
    p = [geo.box((L + 0.04, 0.06, 0.06), (xc, y, h - 0.12), mat, name="rail"),
         geo.box((L + 0.04, 0.05, 0.05), (xc, y, 0.12), mat, name="rail")]
    n = max(2, int(round(L / spacing)))
    for i in range(n + 1):
        x = x0 + L * i / n
        p.append(geo.box((0.035, 0.035, h - 0.06), (x, y, (h - 0.06) / 2), mat, skip=("-z", "+z"), name="baluster"))
        p.append(geo.cyl(0.04, 0.12, (x, y, h - 0.02), mat, r2=0.0, segs=4, name="spear"))
    for x in (x0, x1):
        p.append(geo.box((0.08, 0.08, h + 0.06), (x, y, (h + 0.06) / 2), mat, bevel=0.02, name="newel"))
        p.append(geo.sphere(0.06, (x, y, h + 0.1), mat, segs=6, rings=3, name="newelball"))
    return p


def bay(x, z0, z1, yf, w=1.75, wf=1.05, d=0.6, body=ST, trim="plain.white", cap=True, rail=False, seed=0):
    """Canted 3-sided bay window projecting d from the wall (z0..z1), one row
    of windows per floor, a fat cap on top (+ optional balcony railing)."""
    p = []
    pts = [(x - w / 2, yf - 0.04), (x + w / 2, yf - 0.04), (x + wf / 2, yf + d), (x - wf / 2, yf + d)]
    hb = z1 - z0
    bod = geo.prism(pts, hb, (0, 0, z0), body, plane="xy", bevel=0.03, name="bay")
    p.append(bod)
    side = math.hypot((w - wf) / 2, d)
    ang = math.degrees(math.atan2((w - wf) / 2, d))
    floors = max(1, int(round(hb / FLOOR)))
    for k in range(floors):
        zb = z0 + k * FLOOR + 0.55
        wh = min(1.45, hb - 0.85)
        # front window
        p += K.kwin(x, zb, wf - 0.32, wh, yf + d, trim=trim, t=0.09, out=0.08, sill=False, bar=True)
        p.append(geo.box((wf - 0.3, 0.05, 0.05), (x, yf + d + 0.04, zb + wh / 2), trim, name="sashbar"))
        # angled side windows
        for s in (-1, 1):
            win = K.kwin(0.0, zb, side - 0.3, wh, 0.0, trim=trim, t=0.08, out=0.08, sill=False, bar=False)
            geo.rotate_about(win, (0, 0, 0), (0, 0, s * (90 - ang)))
            mx = x + s * (w + wf) / 4
            my = yf + d / 2 - 0.02
            geo.move(win, (mx, my, 0))
            p += win
        if k:
            p.append(geo.prism([(a, b + 0.06 if b > yf else b) for a, b in pts], 0.14, (0, 0, z0 + k * FLOOR - 0.07),
                               trim, plane="xy", bevel=0.03, name="bayband"))
        p.append(geo.prism([(a + (0.06 if a > x else -0.06) * (1 if b > yf else 0), b + (0.08 if b > yf else 0))
                            for a, b in pts], 0.14, (0, 0, zb - 0.22), trim, plane="xy", bevel=0.03, name="baysill"))
    if cap:
        cp = [(x - w / 2 - 0.06, yf - 0.04), (x + w / 2 + 0.06, yf - 0.04), (x + wf / 2 + 0.08, yf + d + 0.1),
              (x - wf / 2 - 0.08, yf + d + 0.1)]
        p.append(geo.prism(cp, 0.18, (0, 0, z1), trim, plane="xy", bevel=0.05, name="baycap"))
        if rail:
            ztop = z1 + 0.18
            p += K.iron_railing(x - wf / 2, x + wf / 2, yf + d + 0.02, ztop, h=0.55, spacing=0.22, curls=False)
    return p


def portico(x, yf, w=1.5, h=2.55, d=0.62, balcony=True):
    """Two white columns carrying a flat porch slab (+ iron balcony on top)."""
    p = []
    for s in (-1, 1):
        cx = x + s * (w / 2 - 0.12)
        p.append(geo.cyl(0.1, h - 0.2, (cx, yf + d - 0.12, (h - 0.2) / 2 + 0.1), "plain.white", segs=10,
                         name="column"))
        p.append(geo.box((0.28, 0.28, 0.12), (cx, yf + d - 0.12, 0.06), "plain.white", bevel=0.03, name="plinth"))
        p.append(geo.box((0.26, 0.26, 0.1), (cx, yf + d - 0.12, h - 0.15), "plain.white", bevel=0.03,
                         name="capital"))
    p.append(geo.box((w + 0.2, d + 0.12, 0.24), (x, yf + d / 2, h + 0.02), "plain.white", bevel=0.07, seg=1,
                     bevel_edges="vis", skip=("-y",), name="entablature"))
    if balcony:
        p += K.iron_railing(x - w / 2, x + w / 2, yf + d, h + 0.14, h=0.6, spacing=0.22, sides=d - 0.05)
    return p


# --------------------------------------------------------------------------
# bodies
# --------------------------------------------------------------------------
LONDON_WALL = {2: "#B9563F", 3: "#F3ECE0", 4: "#D9B57C"}     # red brick / white stucco / yellow stock brick
LONDON_DOOR = {2: "#1F3B6C", 3: "#C9303A", 4: "#2F7A5A"}


def london_body(floors):
    H = floors * FLOOR
    mats.set_color("tint", LONDON_WALL[floors])
    mats.set_color("tint2", LONDON_DOOR[floors])
    wall = K.body_wall(H, bevel=0.12)
    p = []
    ds = -1 if floors == 3 else 1
    dx = ds * 1.2
    brick = floors != 3
    # ground floor: white stucco facing with soft rustication (brick bodies), string course, cornice
    if brick:
        p.append(geo.box((W - 0.02, 0.07, FLOOR - 0.08), (0, YF + 0.03, (FLOOR - 0.08) / 2), ST, bevel=0.02,
                         skip=("-y", "-z"), name="stuccobase"))
    for z in (0.75, 1.5):
        p.append(geo.box((W - 0.04, 0.05, 0.05), (0, YF + 0.075, z), ST, skip=("-y",), name="rustic"))
    p.append(geo.box((W, 0.2, 0.2), (0, YF + 0.08, FLOOR - 0.02), "plain.white", bevel=0.06, seg=1,
                     bevel_edges="vis", skip=("-y",), name="string"))
    p.append(geo.box((W, 0.36, 0.26), (0, YF + 0.14, H - 0.13), "plain.white", bevel=0.09, seg=2, skip=("-y",),
                     name="cornice"))
    p.append(geo.box((W - 0.04, 0.14, 0.12), (0, YF + 0.05, H - 0.38), "plain.white", bevel=0.04, seg=1,
                     skip=("-y",), name="cornice2"))
    # front door with fan light (+ portico on the stucco house)
    p += K.kdoor(dx, 0.9, 2.2, YF, mat="tint2", trim="plain.white", arch=True, step=True, knob="plain.gold")
    p.append(geo.box((0.16, 0.05, 0.05), (dx, YF + 0.07, 1.25), "plain.gold", name="letterbox"))
    if floors == 3:
        p += portico(dx, YF, w=1.5, h=2.5, d=0.6, balcony=False)
    # spear railings along the front (gap at the door)
    rl, rr = (-1.95, dx - 0.7) if ds > 0 else (dx + 0.7, 1.95)
    p += spear_railing(rl, rr, YF + 0.98)
    bx = -ds * 0.9
    if floors == 2:
        p += bay(bx, 0.0, FLOOR - 0.15, YF, cap=True, rail=True)
        p += sash(bx, FLOOR + 0.45, 0.82, 1.55, YF, lintel=True)
        p += sash(dx, FLOOR + 0.55, 0.78, 1.4, YF, box="tint2", seed=2)
    elif floors == 3:
        p += sash(bx, 0.7, 0.9, 1.6, YF, lintel=False)
        # piano nobile: long iron balcony + tall windows, smaller windows above
        z = FLOOR + 0.22
        p.append(geo.box((W - 0.1, 0.6, 0.14), (0, YF + 0.28, z - 0.07), "plain.white", bevel=0.05, seg=1,
                         bevel_edges="vis", skip=("-y",), name="bslab"))
        p += K.iron_railing(-1.92, 1.92, YF + 0.54, z, h=0.66, spacing=0.3, sides=0.46)
        for i, x in enumerate((-0.95, 0.95)):
            p += sash(x, z + 0.12, 0.8, 1.75, YF, sill=False, lintel=False)
            p.append(geo.box((1.2, 0.14, 0.16), (x, YF + 0.07, z + 2.08), ST, bevel=0.04, seg=1, skip=("-y",),
                             name="hood"))
            p += K.pot_plant(x + 0.55 * (1 if i else -1), YF + 0.3, z, s=1.2, bloom=("plain.red", "plain.pink")[i],
                             seed=i + 4)
            p += sash(x, 2 * FLOOR + 0.6, 0.72, 1.2, YF, lintel=False, box="plain.white", seed=i)
    else:
        p += bay(bx, 0.0, 2 * FLOOR - 0.12, YF, cap=True, rail=False)
        p += sash(dx, FLOOR + 0.55, 0.78, 1.4, YF, box="tint2", seed=3)
        for k in (2, 3):
            for i, x in enumerate((-0.95, 0.95)):
                p += sash(x, k * FLOOR + 0.5, 0.75, 1.35, YF, box="tint2" if k == 2 else None, seed=k + i)
    p += K.back_windows(floors)
    return K.finish_body(wall, p, f"london_body_{floors}", H, back=floors < 4)


for _f in (2, 3, 4):
    model(f"london_body_{_f}", "london", dims={"x": (4.0, 4.0), "y": (4.0, 5.2), "z": (_f * FLOOR, _f * FLOOR)},
          budget=4000)((lambda f: (lambda: [london_body(f)]))(_f))


# --------------------------------------------------------------------------
# tops: chimney pots everywhere
# --------------------------------------------------------------------------
def stack(x, y, h, length=1.4, pots=5, along="y"):
    """Brick party-wall chimney stack (`tint`) with a white cap and a row of
    terracotta pots (some taller)."""
    sx, sy = (0.55, length) if along == "y" else (length, 0.55)
    p = [geo.box((sx, sy, h), (x, y, h / 2), "tint", bevel=0.08, seg=1, bevel_edges="vis", name="stack"),
         geo.box((sx + 0.14, sy + 0.14, 0.14), (x, y, h + 0.05), "plain.stucco", bevel=0.05, seg=1,
                 bevel_edges="vis", name="stackcap")]
    for i in range(pots):
        t = (i + 0.5) / pots - 0.5
        px, py = (x, y + t * (length - 0.18)) if along == "y" else (x + t * (length - 0.18), y)
        tall = 0.36 if i % 2 else 0.28
        p.append(geo.cyl(0.085, tall, (px, py, h + 0.12 + tall / 2), TERRA, r2=0.07, segs=8, name="cpot"))
        p.append(geo.cyl(0.095, 0.05, (px, py, h + 0.12 + tall), TERRA, segs=8, name="cpotrim"))
    return p


def aerial(x, y, z):
    p = [geo.tube((x, y, z), (x, y, z + 0.8), 0.02, "plain.metal", segs=4)]
    for k, L in enumerate((0.7, 0.55, 0.4)):
        p.append(geo.box((0.03, L, 0.03), (x, y, z + 0.5 + k * 0.13), "plain.metal", name="aerialbar"))
    return p


def london_top(kind):
    mats.set_color("tint", "#B9563F")
    p = []
    if kind == "a":
        # pitched slate roof (ridge along X) behind a white parapet, gable walls in brick
        tri = [(-1.98, 0.0), (1.98, 0.0), (1.98, 0.14), (0.0, 1.62), (-1.98, 0.14)]
        p.append(geo.prism(tri, 3.6, (0, 0, 0.0), SLATE, plane="yz", bevel=0.05, name="roof"))
        p.append(geo.box((3.6, 0.16, 0.14), (0, 0, 1.6), "plain.zinc", bevel=0.05, name="ridge"))
        for sx in (-1, 1):
            g = geo.prism([(y, z * 0.98) for y, z in tri], 0.2, (sx * 1.88, 0, 0), "tint", plane="yz", name="gable")
            p.append(g)
        p.append(geo.box((W, 0.24, 0.62), (0, 1.88, 0.31), "plain.stucco", bevel=0.06, seg=1, bevel_edges="vis",
                         name="parapet"))
        p.append(geo.box((W, 0.32, 0.1), (0, 1.88, 0.66), "plain.white", bevel=0.04, name="coping"))
        p += K.mansard_dormer(0.0, 1.62, 0.25, w=0.68, h=0.95, depth=0.9, round_top=False)
        p += stack(1.68, -0.2, 2.1, length=1.6, pots=5)
        p += stack(-1.68, 0.3, 1.9, length=1.0, pots=3)
        p += aerial(1.68, -0.85, 2.24)
        p.append(geo.box((0.7, 0.6, 0.1), (-0.6, -1.05, 0.72), "glass", rot=(-39, 0, 0), bevel=0.03, name="skylight"))
        return K.finish_top(p, "london_top_a")
    # b: steep London mansard with two dormers, chimney stacks on both party walls
    p.append(geo.box((3.92, 3.92, 1.55), (0, 0, 0.775), SLATE, taper=(1.0, 0.5), bevel=0.06, seg=1,
                     bevel_edges="vis", name="mansard"))
    p.append(geo.box((3.9, 2.05, 0.12), (0, 0, 1.58), "plain.zinc", bevel=0.04, name="flat"))
    p.append(geo.box((W, 0.22, 0.5), (0, 1.9, 0.25), "plain.stucco", bevel=0.06, seg=1, bevel_edges="vis",
                     name="parapet"))
    p.append(geo.box((W, 0.3, 0.1), (0, 1.9, 0.54), "plain.white", bevel=0.04, name="coping"))
    for x in (-0.85, 0.85):
        p += K.mansard_dormer(x, 1.5, 0.3, w=0.6, h=0.95, depth=0.95, round_top=False)
    p += stack(1.7, 0.0, 2.15, length=1.9, pots=5)
    p += stack(-1.7, 0.0, 2.15, length=1.9, pots=5)
    p += aerial(-1.7, 0.75, 2.29)
    for k, x in enumerate((-0.6, 0.6)):   # little roof garden on the flat
        p += K.pot_plant(x, -0.45, 1.64, s=1.2, bloom=("plain.red", None)[k], seed=k + 3)
    return K.finish_top(p, "london_top_b")


for _k in ("a", "b"):
    model(f"london_top_{_k}", "london", dims={"x": (4.0, 4.0), "z": (1.5, 3.1)}, budget=2500,
          ao=TOP_AO)((lambda k: (lambda: [london_top(k)]))(_k))


# --------------------------------------------------------------------------
# props
# --------------------------------------------------------------------------
@model("phone_box", "cityprops", dims={"x": (0.9, 1.25), "z": (2.4, 2.8)}, budget=1800)
def build_phone_box():
    """Red K6 telephone kiosk: soft red box, domed roof over four round
    pediments, glowing TELEPHONE headers (`lamp.white`), gridded glass doors,
    a gold crown on each side."""
    _colors()
    red = POSTRED
    s = 1.0
    p = [geo.box((s + 0.12, s + 0.12, 0.14), (0, 0, 0.07), red, bevel=0.05, seg=1, name="plinth"),
         geo.box((s, s, 2.05), (0, 0, 1.165), red, bevel=0.08, seg=2, bevel_edges="vis", name="kiosk"),
         geo.box((s + 0.1, s + 0.1, 0.12), (0, 0, 2.25), red, bevel=0.04, name="band"),
         geo.blob((s - 0.04, s - 0.04, 0.5), (0, 0, 2.3), red, p=3.0, pz=2.2, segs=12, rings=6, name="dome")]
    seg = [(math.cos(math.radians(a)) * 0.46, math.sin(math.radians(a)) * 0.3) for a in range(0, 181, 20)]
    for k in range(4):
        q = [geo.prism(seg, 0.1, (0, s / 2 + 0.0, 2.3), red, plane="xz", name="pediment"),
             geo.box((0.7, 0.035, 0.18), (0, s / 2 + 0.03, 2.13), "lamp.white", name="header")]
        for i in range(5):
            q.append(geo.box((0.07, 0.035, 0.07), (-0.24 + i * 0.12, s / 2 + 0.05, 2.13), "plain.black",
                             name="letter"))
        # glass panel with a 3 x 6 grid of thin bars (thin: no auto-bevel)
        q.append(geo.box((0.72, 0.035, 1.6), (0, s / 2 + 0.005, 1.17), "glass", name="pane"))
        for i in (-1, 1):
            q.append(geo.box((0.035, 0.035, 1.6), (i * 0.12, s / 2 + 0.02, 1.17), red, name="gbar"))
        for j in range(5):
            q.append(geo.box((0.72, 0.035, 0.035), (0, s / 2 + 0.02, 0.5 + j * 0.27), red, name="gbar"))
        q.append(geo.sphere(0.06, (0, s / 2 + 0.06, 2.42), "plain.gold", scale=(1, 0.5, 1), segs=6, rings=3,
                            name="crown"))
        geo.rotate_about(q, (0, 0, 0), (0, 0, 90 * k))
        p += q
    p.append(geo.box((0.035, 0.05, 0.3), (0.38, s / 2 + 0.04, 1.2), "plain.gold", name="handle"))
    return [util.static(p, "phone_box")]


@model("post_box", "cityprops", dims={"x": (0.5, 0.8), "z": (1.3, 1.75)}, budget=900)
def build_post_box():
    """Red pillar box: fat cylinder with a wider rim, domed cap, black base,
    letter slot, white collection plate and a gold royal cypher."""
    _colors()
    red = POSTRED
    p = [geo.cyl(0.32, 0.16, (0, 0, 0.08), "plain.black", segs=12, bevel=0.04, name="base"),
         geo.cyl(0.28, 1.05, (0, 0, 0.68), red, segs=12, bevel=0.03, name="pillar"),
         geo.cyl(0.32, 0.1, (0, 0, 1.24), red, segs=12, bevel=0.03, name="rim"),
         geo.sphere(0.3, (0, 0, 1.28), red, scale=(1, 1, 0.62), segs=12, rings=6, name="cap"),
         geo.sphere(0.06, (0, 0, 1.47), red, segs=8, rings=4, name="knob"),
         geo.box((0.3, 0.08, 0.06), (0, 0.27, 1.08), "plain.black", bevel=0.02, name="slot"),
         geo.box((0.34, 0.04, 0.08), (0, 0.27, 1.13), red, bevel=0.015, name="slothood"),
         geo.box((0.26, 0.05, 0.2), (0, 0.27, 0.8), "plain.white", bevel=0.02, name="plate"),
         geo.box((0.16, 0.05, 0.14), (0, 0.27, 0.5), "plain.gold", bevel=0.02, name="cypher")]
    for k in range(3):
        p.append(geo.box((0.18, 0.06, 0.02), (0, 0.29, 0.84 - k * 0.04), "plain.black", name="platetext"))
    return [util.static(p, "post_box")]


@model("london_lamp", "cityprops", dims={"z": (3.6, 4.6)}, budget=1300)
def build_london_lamp():
    """Victorian street lamp: fluted black iron base, slim pole with a ladder
    bar, square tapered lantern with glowing panes (`lamp`), crown cap."""
    p = [geo.lathe([(0.0, 0.0), (0.24, 0.0), (0.24, 0.08), (0.2, 0.14), (0.16, 0.5), (0.2, 0.56), (0.12, 0.66),
                    (0.08, 1.0), (0.0, 1.0)], (0, 0, 0), IRON, segs=12, name="base"),
         geo.cyl(0.065, 2.5, (0, 0, 2.2), IRON, segs=8, name="pole"),
         geo.cyl(0.09, 0.08, (0, 0, 1.6), IRON, segs=8, name="collar"),
         geo.box((0.82, 0.06, 0.06), (0, 0, 3.15), IRON, bevel=0.02, name="ladderbar")]
    for s in (-1, 1):
        p.append(geo.sphere(0.05, (s * 0.42, 0, 3.15), IRON, segs=6, rings=3, name="barball"))
    p.append(geo.box((0.32, 0.32, 0.08), (0, 0, 3.47), IRON, bevel=0.02, name="lbase"))
    keep = geo.SEG_SCALE
    geo.set_seg_scale(None)
    p.append(geo.lathe([(0.2, 0.0), (0.3, 0.6), (0.0, 0.6)], (0, 0, 3.5), "lamp", segs=4, rot=(0, 0, 45),
                       name="lantern"))
    geo.set_seg_scale(keep)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        c0 = Vector((math.cos(a) * 0.28, math.sin(a) * 0.28, 3.5))
        c1 = Vector((math.cos(a) * 0.42, math.sin(a) * 0.42, 4.1))
        p.append(geo.tube(c0, c1, 0.022, IRON, segs=4))
    p.append(geo.lathe([(0.46, 0.0), (0.46, 0.05), (0.18, 0.22), (0.06, 0.3), (0.0, 0.32)], (0, 0, 4.08), IRON,
                       segs=4, rot=(0, 0, 45), name="cap"))
    p.append(geo.sphere(0.06, (0, 0, 4.44), IRON, segs=6, rings=3, name="finial"))
    return [util.static(p, "london_lamp")]


# --------------------------------------------------------------------------
# landmark: mini Big Ben
# --------------------------------------------------------------------------
def clock_face(c, r, yaw, rim="plain.gold"):
    """Glowing clock face (`lamp`) with a gold rim, hour dots and two hands,
    facing +Y rotated by yaw around the tower axis."""
    q = [geo.cyl(r, 0.06, (0, 0.03, 0), "lamp", rot=(90, 0, 0), segs=16, name="clock"),
         geo.torus(r, 0.07, (0, 0.06, 0), rim, rot=(90, 0, 0), segs=16, rsegs=3, name="clockrim")]
    for k in range(12):
        a = math.tau * k / 12
        q.append(geo.box((0.06, 0.03, 0.06 if k % 3 else 0.14), (math.cos(a) * r * 0.8, 0.07, math.sin(a) * r * 0.8),
                         "plain.navy", rot=(0, -math.degrees(a) + 90, 0), name="tick"))
    q.append(geo.box((0.06, 0.04, r * 0.55), (0, 0.09, r * 0.25), "plain.navy", name="hand"))
    hand = geo.box((0.06, 0.04, r * 0.75), (0, 0.1, r * 0.35), "plain.navy", name="hand")
    geo.rotate_about(hand, (0, 0, 0), (0, -110, 0))
    q.append(hand)
    q.append(geo.sphere(0.06, (0, 0.11, 0), "plain.gold", segs=6, rings=3, name="hub"))
    geo.move(q, c)
    geo.rotate_about(q, (0, 0, 0), (0, 0, yaw))
    return q


@model("landmark_bigben", "landmarks", dims={"x": (3.5, 7.0), "z": (10.0, 12.0)}, budget=6000)
def build_landmark_bigben():
    """Cute mini Big Ben ~11 m: sandy stone tower with gold pilaster strips
    and tall windows, a wider clock stage with four glowing clock faces
    (`lamp`), an open belfry, a steep slate spire with gold pinnacles and a
    lantern, on a stone plaza pad with flower beds."""
    import landmarks as LM
    sand = "plain.sand"
    p = [LM.plaza_pad(5.0, 5.0, h=0.16)]
    z0 = 0.16
    tw = 2.1
    zc0, zc1 = 6.3, 8.2
    # shaft
    p.append(geo.box((tw + 0.3, tw + 0.3, 0.6), (0, 0, z0 + 0.3), sand, bevel=0.1, seg=2, bevel_edges="vis",
                     name="plinth"))
    p.append(geo.box((tw, tw, zc0 - z0 - 0.6), (0, 0, (zc0 + z0 + 0.6) / 2), sand, bevel=0.12, seg=2,
                     bevel_edges="z", name="shaft"))
    for k in range(4):
        q = []
        for x in (-0.62, 0.0, 0.62):
            q.append(geo.box((0.16, 0.08, zc0 - z0 - 0.9), (x, tw / 2 + 0.02, (zc0 + z0 + 0.6) / 2), "plain.gold",
                             bevel=0.03, name="pilaster"))
        for x in (-0.31, 0.31):
            for zz in (1.6, 3.3):
                q.append(geo.box((0.3, 0.05, 1.1), (x, tw / 2 + 0.01, zz + 0.55), "window", bevel=0.02,
                                 name="slit"))
                q.append(geo.prism([(-0.15, 0.0), (0.15, 0.0), (0.0, 0.18)], 0.06, (x, tw / 2 + 0.01, zz + 1.1),
                                   "plain.gold", plane="xz", name="slithood"))
        q.append(geo.box((tw + 0.08, 0.1, 0.16), (0, tw / 2, 5.2), "plain.gold", bevel=0.04, name="band"))
        geo.rotate_about(q, (0, 0, 0), (0, 0, 90 * k))
        p += q
    # clock stage
    cw = tw + 0.45
    p.append(geo.box((cw + 0.16, cw + 0.16, 0.2), (0, 0, zc0 + 0.1), sand, bevel=0.06, seg=1, name="corbel"))
    p.append(geo.box((cw, cw, zc1 - zc0), (0, 0, (zc0 + zc1) / 2 + 0.1), sand, bevel=0.12, seg=2, name="clockstage"))
    for k in range(4):
        p += clock_face(Vector((0, cw / 2, (zc0 + zc1) / 2 + 0.1)), 0.86, 90 * k)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(geo.box((0.22, 0.22, zc1 - zc0 + 0.3), (sx * cw / 2, sy * cw / 2, (zc0 + zc1) / 2 + 0.15),
                             "plain.gold", bevel=0.06, seg=1, name="corner"))
    # belfry (open arcade) + spire
    zb0, zb1 = zc1 + 0.2, zc1 + 1.15
    p.append(geo.box((cw + 0.1, cw + 0.1, 0.16), (0, 0, zb0), "plain.gold", bevel=0.05, name="ledge"))
    p.append(geo.box((cw - 0.3, cw - 0.3, zb1 - zb0), (0, 0, (zb0 + zb1) / 2), "plain.navy", bevel=0.06,
                     name="belfry"))
    for k in range(4):
        q = []
        for x in (-0.75, -0.25, 0.25, 0.75):
            q.append(geo.box((0.14, 0.14, zb1 - zb0), (x, (cw - 0.3) / 2 + 0.04, (zb0 + zb1) / 2), sand,
                             bevel=0.03, name="bcol"))
        geo.rotate_about(q, (0, 0, 0), (0, 0, 90 * k))
        p += q
    p.append(geo.box((cw + 0.04, cw + 0.04, 0.18), (0, 0, zb1 + 0.09), sand, bevel=0.06, name="belfrycap"))
    zs = zb1 + 0.18
    r2 = math.sqrt(2)
    p.append(K.square_lathe([((cw / 2) * r2, 0.0), ((cw / 2 - 0.25) * r2, 0.5), (0.35 * r2, 1.6), (0.0, 1.88)],
                            (0, 0, zs), mat=SLATE, name="spire"))
    p.append(geo.box((0.5, 0.5, 0.36), (0, 0, zs + 1.4), "plain.gold", bevel=0.06, seg=1, name="lantern"))
    p.append(geo.cyl(0.035, 0.42, (0, 0, zs + 2.0), "plain.gold", segs=6, name="finialrod"))
    p.append(geo.sphere(0.09, (0, 0, zs + 2.24), "plain.gold", segs=8, rings=4, name="finial"))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(geo.cyl(0.11, 0.9, (sx * cw / 2, sy * cw / 2, zb0 + 0.5), "plain.gold", r2=0.02, segs=6, name="pinnacle"))
    # gold band on the slate
    p.append(geo.box((cw - 0.4, cw - 0.4, 0.07), (0, 0, zs + 0.55), "plain.gold", name="spireband"))
    # plaza: flower beds + bollard-ish posts
    for sx in (-1, 1):
        p += greenery.mound((sx * 1.95, 1.95, 0.3), (0.7, 0.7, 0.45), n=12, seed=80 + sx, leaf=0.26)
        p += greenery.bloom((sx * 1.9, 2.0, 0.6), ("plain.red", "plain.yellow")[sx > 0], r=0.1)
    return [K.B.clamp_z(util.static(p, "landmark_bigben"), 99.0)]

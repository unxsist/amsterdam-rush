"""City storefronts: a restaurant + a Rush hub per city.

Same contract as `restaurant_front` / `hub_front` (DESIGN.md): 8 x 4 m
footprint, flat top at 5.2 m, origin bottom-centre, front faces +Y. Awning /
accent `tint` (the game passes the restaurant colour), door `tint2`, glass
`window` / lit interiors `window.shop`, blank plain-white sign board above the
entrance (the game puts the name as a Label3D at (0, 2.3, 4.3) Blender), so
nothing sticks out in front of the board face (y < 2.27 for |x| < 2, 3.7 < z < 4.7).

Restaurants keep the recessed ground floor of `restaurant_front` (lit room
behind the shop frame, the camera looks inside); hubs keep the `hub_front`
features: garage door, battery-swap wall with glowing `lamp` slots, a big round
battery sign with `lamp` cells and two charging posts on the pavement.

Style: GoGo-toy, clear colour blocking, fat rounded pieces; each city gets its
own silhouette (Paris bistro, Tokyo izakaya, Barcelona tapas bar, London pub,
Berlin Imbiss)."""
import math
import random

from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

import buildings as B
import citykits as K
import clutter
import greenery

FLOOR = B.FLOOR
W = B.W
HALF = B.HALF
YF = HALF
H2 = 2 * FLOOR
SIGN_Z = 4.2           # centre of the blank sign board (Label3D at 4.3)
DIMS = {"x": (8.0, 8.0), "y": (4.0, 6.4), "z": (5.2, 5.2)}
IRON = "plain.iron"


def _c(name, hexcol):
    """Named plain colour (created once per build)."""
    mats.get(name, hexcol)
    return name


# --------------------------------------------------------------------------
# shells
# --------------------------------------------------------------------------
def recessed_shell(wall_mat, R=1.05, zt=2.65, cheek=0.5):
    """Restaurant body: full-depth upper floor, ground floor set back by R
    (lit room behind the shop frame), solid cheeks at the corners."""
    upper = geo.box((8.0, W, H2 - zt), (0, 0, (H2 + zt) / 2), wall_mat, bevel=0.18, seg=2, bevel_edges="z",
                    skip=("-z",), name="wall")
    lower = geo.box((8.0, W - R, zt + 0.02), (0, -R / 2, (zt + 0.02) / 2), wall_mat, bevel=0.18, seg=2,
                    bevel_edges="z", skip=("-z", "+z"), name="wall")
    cheeks = [geo.box((cheek, R + 0.02, zt + 0.02), (sx * (4.0 - cheek / 2), YF - R / 2, (zt + 0.02) / 2), wall_mat,
                      bevel=0.16, seg=2, bevel_edges="z", skip=("-z", "+z", "-y"), name="wall") for sx in (-1, 1)]
    return upper, lower, cheeks


def flat_shell(wall_mat):
    H = H2
    return geo.box((8.0, W, H), (0, 0, H / 2), wall_mat, bevel=0.18, seg=2, bevel_edges="z", skip=("-z",),
                   name="wall")


def back_side(door_mat="tint2"):
    back = []
    for x in (-2.5, 0.0, 2.5):
        back += B.small_window(x, FLOOR + 0.8, 0.9, 1.1, HALF)
    back += [geo.box((1.0, 0.06, 2.0), (2.6, HALF + 0.03, 1.0), door_mat, skip=("-y",), name="bdoor")]
    back += B.small_window(-1.5, 0.9, 1.2, 1.0, HALF)
    return B.facade_back(back)


def cornice(mat="plain.white", h=0.28, d=0.32):
    return [geo.box((8.0, d, h), (0, YF + d / 2 - 0.03, H2 - h / 2), mat, bevel=0.09, seg=2, bevel_edges="vis",
                    skip=("-y",), name="cornice"),
            geo.box((7.9, 0.16, 0.14), (0, YF + 0.06, H2 - h - 0.08), mat, bevel=0.05, seg=1, skip=("-y",),
                    name="cornice2")]


def finish_recessed(upper, lower, cheeks, p, name):
    geo.ao_wall(upper, p, faces=(("y", 1), ("y", -1)), ground=())
    geo.ao_wall(lower, p, faces=(("y", 1), ("y", -1)))
    return [B.clamp_x(B.clamp_z(util.static([upper, lower] + cheeks + p, name), H2), 4.0)]


def finish_flat(wall, p, name):
    geo.ao_wall(wall, p, faces=(("y", 1), ("y", -1)))
    return [B.clamp_x(B.clamp_z(util.static([wall] + p, name), H2), 4.0)]


# --------------------------------------------------------------------------
# shared pieces
# --------------------------------------------------------------------------
def sign_board(frame, w=3.6, h=0.78, z=SIGN_Z, yf=YF, face="plain.white", border=0.25, depth=0.18, bevel=0.09):
    """Blank name board (plain white face; the name is a Label3D in game) on a
    chunky rounded backing board. Face front plane at yf + depth + 0.05."""
    return [geo.box((w + 2 * border, depth, h + 2 * border * 0.9), (0, yf + depth / 2, z), frame, bevel=bevel, seg=2,
                    skip=("-y",), name="signbg"),
            geo.box((w, 0.1, h), (0, yf + depth, z), face, bevel=0.04, seg=1, skip=("-y",), name="sign")]


def marquee(w, z0, z1, yf, n=10, mat="lamp"):
    p = []
    for i in range(n):
        x = -w / 2 + i * w / (n - 1)
        for z in (z0, z1):
            p.append(geo.box((0.08, 0.06, 0.08), (x, yf, z), mat, name="marquee"))
    return p


def interior(yb, yo, zt, glow="window.shop", wains="plain.wood", floor="plain.stone", ceil="plain.wood", wz=1.2,
             porch=0.76, porch_mat="plain.cream", door="tint2", door_w=1.26, door_glass=True, handle="plain.gold",
             width=7.4):
    """Lit room behind a recessed shop frame: glowing back wall over a wainscot,
    floor, ceiling, back door (glazed) between two porch walls."""
    R = yo - yb
    p = [geo.box((width, 0.04, zt - wz), (0, yb + 0.02, (wz + zt) / 2), glow, skip=("-y",), name="shopglow"),
         geo.box((width, 0.08, wz), (0, yb + 0.04, wz / 2), wains, bevel=0.03, skip=("-y",), name="wainscot"),
         geo.box((width + 0.1, R, 0.04), (0, yb + R / 2, 0.02), floor, skip=("-z",), name="floor"),
         geo.box((width + 0.1, R - 0.3, 0.06), (0, yb + (R - 0.3) / 2, zt - 0.03), ceil, name="ceiling")]
    if door:
        p.append(geo.box((door_w, 0.03, zt - 0.1), (0, yb + 0.03, (zt - 0.1) / 2), door, skip=("-y",), name="door"))
        if door_glass:
            p.append(geo.box((door_w - 0.4, 0.03, 1.15), (0, yb + 0.05, 1.75), "window.shop", skip=("-y",),
                             name="doorglass"))
        p.append(geo.box((0.06, 0.05, 0.3), (door_w / 2 - 0.2, yb + 0.08, 1.2), handle, name="handle"))
    if porch:
        for sx in (-1, 1):
            p.append(geo.box((0.1, R, zt), (sx * porch, yb + R / 2, zt / 2), porch_mat, skip=("-z",),
                             name="porchwall"))
    return p


def pendant(x, y, ztop, drop=0.4, shade="plain.dark", kind="cone"):
    p = [geo.tube((x, y, ztop), (x, y, ztop - drop), 0.01, "plain.dark", segs=4)]
    if kind == "cone":
        p.append(geo.lathe([(0.0, 0.0), (0.18, 0.0), (0.07, 0.14), (0.0, 0.16)], (x, y, ztop - drop - 0.16), shade,
                           segs=10, name="shade"))
        p.append(geo.sphere(0.075, (x, y, ztop - drop - 0.17), "lamp", segs=8, rings=4, name="bulb"))
    else:  # globe
        p.append(geo.sphere(0.15, (x, y, ztop - drop - 0.13), "lamp", segs=10, rings=6, name="globe"))
        p.append(geo.cyl(0.06, 0.05, (x, y, ztop - drop + 0.01), "plain.gold", segs=8, name="gcap"))
    return p


def classic_frame(mat, yf, D, zb, zt, panel="tint2", fascia=0.75, cap="plain.white", door_half=0.72,
                  corner_w=0.3, mullions=True, transom=2.2):
    """Wooden shop frame (restaurant_front style): fascia, corner + door pillars
    with plinths, risers with recessed panels, thin mullions/transom.
    Returns (parts, window centres)."""
    yo = yf + D
    p = []
    if fascia:
        p.append(geo.box((7.6, D + 0.06, fascia), (0, yf + D / 2, zt + fascia / 2), mat, bevel=0.07, seg=2,
                         bevel_edges="vis", skip=("-y",), name="fascia"))
        if cap:
            p.append(geo.box((7.74, D + 0.16, 0.12), (0, yf + D / 2 + 0.05, zt + fascia + 0.04), cap, bevel=0.05,
                             seg=2, bevel_edges="vis", skip=("-y",), name="fasciacap"))
    xo = 4.0 - 0.2 - corner_w / 2
    for x, w in ((-xo, corner_w), (xo, corner_w), (-door_half, 0.18), (door_half, 0.18)):
        p.append(geo.box((w, D + 0.04, zt + 0.02), (x, yf + D / 2, (zt + 0.02) / 2), mat, bevel=0.06, seg=2,
                         bevel_edges="vis", skip=("-y",), name="pillar"))
        p.append(geo.box((w + 0.1, D + 0.12, 0.14), (x, yf + D / 2 + 0.03, 0.07), mat, bevel=0.04, seg=1,
                         skip=("-y",), name="pillarfoot"))
    x_in, x_out = door_half + 0.09, xo - corner_w / 2
    rw = x_out - x_in
    xcs = []
    for s in (-1, 1):
        xc = s * (x_in + rw / 2)
        xcs.append(xc)
        p.append(geo.box((rw, D + 0.02, zb), (xc, yf + D / 2, zb / 2), mat, bevel=0.05, seg=1, skip=("-y",),
                         name="riser"))
        if panel:
            for k in (-1, 1):
                p.append(geo.box((rw / 2 - 0.28, 0.04, zb * 0.53), (xc + k * rw / 4, yo + 0.01, zb * 0.48), panel,
                                 bevel=0.015, name="rpanel"))
        if mullions:
            for k in (-1, 1):
                p.append(geo.box((0.06, 0.05, zt - zb), (xc + k * rw / 6, yo - 0.02, (zb + zt) / 2), mat,
                                 name="mull"))
        if transom:
            p.append(geo.box((rw, 0.05, 0.06), (xc, yo - 0.02, transom), mat, name="transom"))
    return p, xcs


def straight_awning(x0, x1, yf, z_top, depth, drop, n, mat_a="tint", mat_b="plain.white", th=0.07, valance=0.28,
                    val_mat=None, scallop=False, cheeks=True, arms=IRON):
    """Sloped striped awning (stripes run down the slope), straight or
    scalloped valance; val_mat paints the whole valance one colour (lettering
    band). Returns parts."""
    p = []
    sw = (x1 - x0) / n
    zf = z_top - drop
    slope = [(0.0, z_top), (depth, zf), (depth, zf - th), (0.0, z_top - th)]
    for i in range(n):
        x = x0 + sw * (i + 0.5)
        m = mat_a if i % 2 == 0 else mat_b
        p.append(geo.prism(slope, sw, (x, yf, 0), m, plane="yz", name="stripe"))
        if val_mat is None:
            p.append(geo.box((sw, 0.05, valance), (x, yf + depth - 0.02, zf - valance / 2 + 0.02), m, name="valance"))
            if scallop:
                sc = geo.prism([(0, 0)] + geo.arc_pts(0, 0, sw / 2, 180, 360, 6), 0.05, (0, 0, 0), m, plane="xz",
                               name="scallop")
                sc.data.transform(geo.to_matrix((x, yf + depth - 0.02, zf - valance + 0.03)))
                p.append(sc)
    if val_mat is not None:
        p.append(geo.box((x1 - x0 + 0.04, 0.07, valance), (0.5 * (x0 + x1), yf + depth - 0.02,
                                                            zf - valance / 2 + 0.02), val_mat, bevel=0.025,
                         name="valance"))
    if cheeks:
        for xx in (x0 - 0.02, x1 + 0.02):
            p.append(geo.prism([(0.0, z_top), (depth, zf), (depth, zf - valance + 0.02), (0.0, z_top - th)], 0.04,
                               (xx, yf, 0), mat_a, plane="yz", name="cheek"))
    if arms:
        for xx in (x0 + 0.06, x1 - 0.06):
            p.append(geo.tube((xx, yf + depth - 0.05, zf - 0.02), (xx, yf, zf - 0.55), 0.022, arms, segs=5))
    return p


def lettering(x0, x1, y, zc, h, mat="plain.gold", seed=0, gap=0.11):
    """Row of chunky 'letter' blocks (no real text) across a band."""
    rnd = random.Random(seed)
    p = []
    x = x0
    while x < x1 - 0.12:
        w = rnd.choice((0.12, 0.16, 0.2, 0.16))
        if rnd.random() < 0.18 and x > x0 + 0.3:
            x += 0.16            # word gap
            continue
        tall = h * (1.0 if rnd.random() < 0.8 else 1.18)
        p.append(geo.box((w, 0.03, tall), (x + w / 2, y, zc), mat, name="letter"))
        x += w + gap * 0.5
    return p


def blade_sign(bx, yf, z, disc="tint", face="plain.white", icon=None, arm=IRON, r=0.32):
    """Round blade sign hanging from a scroll bracket (both faces readable)."""
    p = [geo.box((0.12, 0.08, 0.32), (bx, yf + 0.04, z + 0.28), arm, bevel=0.02, name="bplate"),
         geo.tube((bx, yf + 0.04, z + 0.4), (bx, yf + 0.95, z + 0.4), 0.025, arm, segs=6),
         geo.torus(0.14, 0.018, (bx, yf + 0.25, z + 0.26), arm, rot=(90, 0, 90), segs=8, rsegs=3,
                   arc=(math.radians(-90), math.radians(180)), name="scroll")]
    for y in (yf + 0.4, yf + 0.85):
        p.append(geo.tube((bx, y, z + 0.4), (bx, y, z + 0.32), 0.01, arm, segs=3))
    p.append(geo.cyl(r, 0.07, (bx, yf + 0.62, z), disc, rot=(0, 90, 0), segs=16, bevel=0.02, name="blade"))
    p.append(geo.cyl(r - 0.07, 0.09, (bx, yf + 0.62, z), face, rot=(0, 90, 0), segs=16, name="bladein"))
    if icon:
        for s in (-1, 1):
            p += icon(bx + s * 0.05, yf + 0.62, z, s)
    return p


def cup_icon(x, y, z, s):
    return [geo.box((0.03, 0.2, 0.18), (x, y, z - 0.02), "plain.dark", bevel=0.01, name="cup"),
            geo.torus(0.06, 0.018, (x, y + 0.12, z), "plain.dark", rot=(0, 90, 0), segs=8, rsegs=3, name="cuph"),
            geo.box((0.03, 0.3, 0.03), (x, y, z - 0.13), "plain.dark", name="saucer")]


def potted_topiary(x, y, box_mat="plain.iron", r=0.3, stem=0.55, seed=0, w=0.44):
    """Square planter with a lollipop topiary ball."""
    p = [geo.box((w, w, 0.48), (x, y, 0.24), box_mat, bevel=0.05, seg=1, bevel_edges="vis", name="planter"),
         geo.box((w - 0.06, w - 0.06, 0.04), (x, y, 0.48), "plain.soil", name="soil"),
         geo.cyl(0.035, stem, (x, y, 0.48 + stem / 2), "plain.trunk", segs=6, name="stem")]
    p += geo.leaf_cover((x, y, 0.48 + stem + r * 0.8), geo.superellipsoid_fn((2 * r, 2 * r, 2 * r), 2.2), "leaf",
                        n=18, seed=seed, leaf=r * 0.62, zmin=-0.7, core_segs=(8, 5))
    return p


# --- hub kit ---------------------------------------------------------------
def battery_wall(bx, yf, z0=0.45, panel="plain.dark", slot="plain.white", n=3, cell=0.74, depth=0.16):
    """hub_front battery-swap wall: dark panel with n x n slots whose LEDs glow
    (`lamp`), fuller towards the bottom row."""
    side = cell * n + 0.28
    p = [geo.box((side, depth, side), (bx, yf + depth / 2 - 0.01, z0 + side / 2), panel, bevel=0.08, seg=2,
                 skip=("-y",), name="batwall")]
    for r in range(n):
        for c in range(n):
            x = bx - cell * (n - 1) / 2 + c * cell
            z = z0 + 0.14 + cell / 2 + r * cell - 0.03
            p.append(geo.box((cell * 0.76, 0.08, cell * 0.7), (x, yf + depth + 0.02, z), slot, bevel=0.05,
                             skip=("-y",), name="slot"))
            for k in range(3):
                p.append(geo.box((0.11, 0.04, 0.24), (x - 0.14 + k * 0.14, yf + depth + 0.07, z),
                                 "lamp" if k < 3 - r % 3 else "plain.stone", skip=("-y",), name="led"))
    return p


def battery_sign(sx, sz, yf, disc="plain.white", ring="brand", body="plain.dark", r=1.0, segs=24, ring_r=0.05):
    """Big round battery sign (white disc, brand ring, dark battery with three
    glowing cells)."""
    k = r / 1.0
    p = [geo.cyl(r, 0.2, (sx, yf + 0.1, sz), disc, rot=(90, 0, 0), segs=segs, bevel=0.06, seg=2, name="logo"),
         geo.torus(0.88 * k, ring_r, (sx, yf + 0.21, sz), ring, rot=(90, 0, 0), segs=segs, rsegs=4, name="logoring"),
         geo.box((1.1 * k, 0.1, 0.62 * k), (sx - 0.06 * k, yf + 0.25, sz), body, bevel=0.1 * k, seg=2, name="battery"),
         geo.box((0.12 * k, 0.1, 0.28 * k), (sx + 0.56 * k, yf + 0.25, sz), body, bevel=0.03, name="batterytip")]
    for i in range(3):
        p.append(geo.box((0.24 * k, 0.06, 0.42 * k), (sx + (-0.38 + i * 0.32) * k, yf + 0.31, sz), "lamp",
                         bevel=0.04, name="cell"))
    return p


def charge_post(x, y, body="plain.white", cap="brand", base="plain.dark", style="box"):
    """Charging post: pillar with a brand cap, glowing screen and a cable loop."""
    c = Vector((x, y, 0))
    p = []
    if style == "round":   # Morris-column-ish post (Paris / Berlin Litfaßsäule)
        p.append(geo.cyl(0.2, 1.2, c + Vector((0, 0, 0.66)), body, segs=12, bevel=0.04, name="post"))
        p.append(geo.cyl(0.25, 0.1, c + Vector((0, 0, 0.05)), base, segs=12, bevel=0.03, name="postbase"))
        p.append(geo.sphere(0.24, c + Vector((0, 0, 1.3)), cap, scale=(1, 1, 0.65), segs=12, rings=6, name="postcap"))
        p.append(geo.cyl(0.215, 0.08, c + Vector((0, 0, 1.22)), base, segs=12, name="postband"))
        p.append(geo.box((0.2, 0.05, 0.24), c + Vector((0, 0.2, 0.95)), "lamp", bevel=0.03, name="screen"))
        p.append(geo.sphere(0.06, c + Vector((0, 0, 1.48)), cap, segs=6, rings=3, name="postknob"))
    else:
        p.append(geo.box((0.36, 0.3, 1.25), c + Vector((0, 0, 0.625)), body, bevel=0.1, seg=2, name="post"))
        p.append(geo.box((0.4, 0.34, 0.2), c + Vector((0, 0, 1.3)), cap, bevel=0.08, seg=2, name="postcap"))
        p.append(geo.box((0.22, 0.04, 0.26), c + Vector((0, 0.16, 0.95)), "lamp", bevel=0.03, name="screen"))
        p.append(geo.box((0.4, 0.34, 0.08), c + Vector((0, 0, 0.04)), base, bevel=0.02, name="postbase"))
    p.append(geo.torus(0.13, 0.025, c + Vector((0.21, 0.0, 0.62)), "plain.dark", rot=(0, 90, 0), segs=10, rsegs=4,
                       name="cable"))
    return p


def garage(gx, gw, gh, yf, frame="plain.white", door="plain.metal", rib="plain.stone", arch=False, ribs=7,
           fan="window"):
    """Recessed garage door with roller-shutter ribs in a chunky rounded frame;
    arch=True: arched carriage opening with a glazed fan light on top."""
    p = []
    if arch:
        hj = gh - gw / 2
        p.append(K.arch_frame(gx, gw, hj, yf, frame, t=0.22, d=0.2, n=10))
        p.append(geo.box((gw + 0.04, 0.04, hj), (gx, yf + 0.02, hj / 2), door, skip=("-y",), name="gdoor"))
        p.append(geo.prism([(0, 0)] + geo.arc_pts(0, 0, gw / 2 + 0.02, 0, 180, 10), 0.03, (gx, yf + 0.015, hj), fan,
                           plane="xz", name="fan"))
        for a in (30, 60, 90, 120, 150):
            p.append(geo.box((0.06, 0.05, gw / 2), (gx + math.cos(math.radians(a)) * gw / 4, yf + 0.04,
                                                   hj + math.sin(math.radians(a)) * gw / 4), frame,
                             rot=(0, 90 - a, 0), name="spoke"))
        p.append(geo.box((gw + 0.04, 0.09, 0.12), (gx, yf + 0.045, hj), frame, bevel=0.03, name="fanbar"))
        top = hj - 0.25
    else:
        p.append(geo.sweep2d([(gx - gw / 2, 0.0), (gx + gw / 2, 0.0), (gx + gw / 2, gh), (gx - gw / 2, gh)],
                             geo.round_profile(0.22, 0.2, 0.08, 2, -0.02), frame, True, loc=(0, yf, 0),
                             name="gframe"))
        p.append(geo.box((gw + 0.04, 0.04, gh), (gx, yf + 0.02, gh / 2), door, skip=("-y",), name="gdoor"))
        top = gh - 0.2
    for i in range(ribs):
        z = 0.3 + i * (top - 0.3) / max(1, ribs - 1)
        p.append(geo.box((gw, 0.06, 0.1), (gx, yf + 0.06, z), rib, bevel=0.03, seg=1, skip=("-y",), name="rib"))
    return p


# ==========================================================================
# PARIS
# ==========================================================================
@model("paris_restaurant_front", "storefronts", dims=DIMS, budget=10000)
def build_paris_restaurant_front():
    """Paris bistro: cream stone, navy wooden shop frame, one deep striped
    awning with a gold-lettered valance, rattan café chairs + marble tables on
    the pavement, flower ledges and iron balconettes with flower boxes; inside
    a zinc bar, wine shelves, a gilt mirror and globe lamps."""
    mats.set_color("tint", "#D9393E")
    mats.set_color("tint2", "#7A2836")
    navy = _c("plain.bistro", "#2B3A63")
    rattan = _c("plain.rattan", "#DDA65E")
    st = "plain.stucco"
    zb, zt, R, D = 0.7, 2.65, 1.05, 0.3
    yo = YF + D
    yb = YF - R
    upper, lower, cheeks = recessed_shell("plain.cream", R=R, zt=zt)
    p = cornice(st)
    fr, xcs = classic_frame(navy, YF, D, zb, zt, panel="tint2", fascia=0.62, cap="plain.gold")
    p += fr
    # flower ledges under the windows
    for xc in xcs:
        p += K.planter_strip(xc, yo + 0.13, zb - 0.1, 2.5, d=0.3, box=navy, seed=int(xc * 3) + 5,
                             blooms=("tint", "plain.white", "plain.pink"))
    # interior: zinc bar + wine shelves (right), banquette + mirror (left)
    p += interior(yb, yo, zt, wains="plain.wooddark", floor="plain.stone", porch_mat="plain.cream")
    bx = 2.15
    p.append(geo.box((2.5, 0.5, 1.0), (bx, yb + 0.7, 0.5), "plain.wooddark", bevel=0.05, seg=2, bevel_edges="vis",
                     name="bar"))
    p.append(geo.box((2.6, 0.6, 0.07), (bx, yb + 0.7, 1.03), "plain.zinc", bevel=0.03, seg=1, name="bartop"))
    p.append(geo.box((0.5, 0.3, 0.42), (bx + 0.7, yb + 0.66, 1.27), "plain.metal", bevel=0.06, seg=1,
                     name="espresso"))
    p.append(geo.sphere(0.12, (bx + 0.7, yb + 0.66, 1.52), "plain.gold", scale=(1, 1, 0.8), segs=8, rings=4,
                        name="eagle"))
    p.append(geo.cyl(0.22, 0.12, (bx - 0.6, yb + 0.72, 1.12), "glass", segs=12, name="cloche"))
    p.append(geo.sphere(0.2, (bx - 0.6, yb + 0.72, 1.18), "glass", scale=(1, 1, 0.8), segs=10, rings=5,
                        name="cloche"))
    for i in range(3):
        p.append(geo.sphere(0.07, (bx - 0.72 + i * 0.12, yb + 0.72, 1.12), "plain.gold", scale=(1.5, 0.8, 0.6),
                            segs=6, rings=3, name="croissant"))
    for z in (1.55, 2.0):
        p.append(geo.box((2.6, 0.22, 0.05), (bx, yb + 0.11, z), "plain.wooddark", bevel=0.015, name="shelf"))
        for i in range(7):
            p.append(geo.cyl(0.05, 0.26, (bx - 1.1 + i * 0.36, yb + 0.12, z + 0.155),
                             ("plain.green", "plain.red", "plain.green")[i % 3], segs=6,
                             name="wine"))
    lx = -2.15
    p.append(geo.box((2.0, 0.06, 1.0), (lx, yb + 0.08, 1.75), "plain.zinc", bevel=0.02, name="mirror"))
    p.append(geo.sweep2d(geo.rrect_pts(lx, 1.75, 2.0, 1.0, 0.0, 1), geo.round_profile(0.09, 0.1, 0.03, 1, -0.02),
                         "plain.gold", True, loc=(0, yb + 0.08, 0), name="mframe"))
    p.append(geo.box((2.4, 0.42, 0.5), (lx, yb + 0.29, 0.25), "plain.wooddark", bevel=0.04, name="banquette"))
    p.append(geo.box((2.4, 0.42, 0.12), (lx, yb + 0.3, 0.55), "tint", bevel=0.05, seg=1, name="cushion"))
    p.append(geo.box((2.4, 0.14, 0.5), (lx, yb + 0.14, 0.86), "tint", bevel=0.05, seg=1, name="backrest"))
    for x in (lx - 0.6, lx + 0.6):
        p.append(geo.cyl(0.24, 0.04, (x, yb + 0.82, 0.74), "plain.white", segs=12, name="ttop"))
        p.append(geo.cyl(0.03, 0.72, (x, yb + 0.82, 0.36), IRON, segs=6, name="tleg"))
        p.append(geo.cyl(0.035, 0.12, (x + 0.08, yb + 0.82, 0.82), "plain.red", segs=6, name="wineglass"))
    for x in (-2.6, -1.4, 1.4, 2.8):
        p += pendant(x, yb + 0.55, zt - 0.02, drop=0.28, kind="globe")
    # deep striped awning across the front, gold-lettered tint valance
    # two deep striped awnings (the door + lit porch stay visible), gold-lettered tint valances
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.84, s * 3.86))
        p += straight_awning(x0, x1, yo - 0.02, 3.48, 1.15, 0.55, 6, valance=0.32, val_mat="tint")
        p += lettering(x0 + 0.3, x1 - 0.3, yo - 0.02 + 1.15 + 0.04, 3.48 - 0.55 - 0.14, 0.16, seed=4 + s)
    # sign board (navy frame with a gold rim) + small marquee bulbs
    p += sign_board(navy, w=3.5, h=0.78, border=0.24)
    p.append(geo.sweep2d(geo.rrect_pts(0, SIGN_Z, 3.62, 0.9, 0.05, 1), geo.round_profile(0.05, 0.05, 0.02, 1, 0.0),
                         "plain.gold", True, loc=(0, YF + 0.18, 0), name="signrim"))
    # blade sign (coffee cup) at the right corner
    p += blade_sign(3.72, YF, 4.0, icon=cup_icon)
    # first floor: tall French windows with iron balconettes + flower boxes
    for x in (-2.95, 2.95):
        p += K.kwin(x, 3.35, 0.82, 1.2, YF, trim=st, t=0.12, out=0.13, sill=False, hood=True)
        p += K.iron_railing(x - 0.56, x + 0.56, YF + 0.42, 3.22, h=0.5, spacing=0.28, sides=0.4, curls=True)
        p.append(geo.box((1.2, 0.48, 0.1), (x, YF + 0.22, 3.17), st, bevel=0.04, seg=1, bevel_edges="vis",
                         skip=("-y",), name="bslab"))
        p += K.planter_strip(x, YF + 0.22, 3.22, 1.0, d=0.24, box="tint2", seed=int(x))
    # pavement: two marble café tables, each with two rattan chairs facing the street
    for xc in xcs:
        p += bistro_set(xc, yo + 0.95, rattan, seed=int(xc))
    # topiaries at the door + a menu board
    for s in (-1, 1):
        p += potted_topiary(s * 1.08, yo + 0.32, navy, r=0.26, stem=0.45, seed=11 + s)
    cb = clutter.chalkboard_parts()
    geo.rotate_about(cb, (0, 0, 0), (0, 0, -18))
    geo.move(cb, (-0.4, yo + 1.5, 0))
    p += cb
    p += back_side()
    return finish_recessed(upper, lower, cheeks, p, "paris_restaurant_front")


def bistro_set(x, y, rattan, seed=0):
    """Round marble-topped bistro table + two rattan chairs facing +Y (Paris
    café chairs look at the street)."""
    p = [geo.lathe([(0.0, 0.0), (0.22, 0.0), (0.22, 0.03), (0.04, 0.07), (0.035, 0.7), (0.0, 0.7)], (x, y, 0), IRON,
                   segs=10, name="tbase"),
         geo.cyl(0.32, 0.05, (x, y, 0.72), "plain.white", segs=14, bevel=0.015, name="ttop")]
    p.append(geo.cyl(0.04, 0.09, (x + 0.1, y + 0.05, 0.79), "plain.yellow", segs=6, name="cup"))
    p.append(geo.cyl(0.035, 0.14, (x - 0.1, y - 0.04, 0.81), "plain.red", segs=6, name="glass"))
    for s in (-1, 1):
        c = Vector((x + s * 0.56, y - 0.05, 0))
        p.append(geo.cyl(0.2, 0.07, c + Vector((0, 0, 0.46)), "tint", segs=12, bevel=0.02, name="seat"))
        for dx, dy in ((-0.13, -0.13), (0.13, -0.13), (-0.13, 0.13), (0.13, 0.13)):
            p.append(geo.tube(c + Vector((dx, dy, 0.44)), c + Vector((dx * 1.2, dy * 1.2, 0.0)), 0.018, rattan,
                              segs=4))
        for z in (0.62, 0.8):
            p.append(geo.torus(0.19, 0.03, c + Vector((0, 0, z)), rattan, segs=10, rsegs=4,
                               arc=(math.radians(195), math.radians(345)), name="cback"))
        for a in (215, 270, 325):
            q = c + Vector((math.cos(math.radians(a)) * 0.19, math.sin(math.radians(a)) * 0.19, 0))
            p.append(geo.tube(q + Vector((0, 0, 0.48)), q + Vector((0, 0, 0.8)), 0.018, rattan, segs=4))
    return p


@model("paris_hub_front", "storefronts", dims=DIMS, budget=6500)
def build_paris_hub_front():
    """Rush hub, Paris style: cream stone with rusticated ground floor, an
    arched purple carriage door with a fan light, battery wall under an purple
    marquise, big round battery sign, French windows with purple shutters,
    Morris-column charging posts, topiaries."""
    mats.set_color("tint", "#7C4DDB")
    mats.set_color("tint2", "#2D2D2D")
    st = "plain.stucco"
    wall = flat_shell("plain.cream")
    p = cornice(st)
    p += back_side()
    # rusticated ground floor: soft stone bands + plinth + entablature
    gx, gw = -1.45, 3.0
    for x0, x1 in ((-4.0, gx - gw / 2 - 0.16), (gx + gw / 2 + 0.16, 4.0)):   # bands broken by the arch
        p.append(geo.box((x1 - x0, 0.14, 0.42), ((x0 + x1) / 2, YF + 0.05, 0.21), st, bevel=0.05, seg=1,
                         skip=("-y", "-z"), name="plinth"))
        for z in (1.15, 1.95):
            p.append(geo.box((x1 - x0, 0.07, 0.1), ((x0 + x1) / 2, YF + 0.02, z), st, bevel=0.03, skip=("-y",),
                             name="rustic"))
        p.append(geo.box((x1 - x0, 0.3, 0.3), ((x0 + x1) / 2, YF + 0.12, FLOOR + 0.05), st, bevel=0.1, seg=2,
                         bevel_edges="vis", skip=("-y",), name="entab"))
    # arched carriage door (brand) with a glazed fan light
    p += garage(gx, gw, 3.0, YF, frame=st, door="brand", rib="plain.cream", arch=True, ribs=6)
    # battery wall under a striped purple marquise, round battery sign above it
    bx = 2.45
    p += battery_wall(bx, YF, z0=0.35, cell=0.68)
    p += B.curved_awning(bx - 1.3, bx + 1.3, YF, 3.02, 0.75, 0.42, 6, mat_a="brand", valance=0.18)
    p += battery_sign(2.95, FLOOR + 1.5, YF, r=0.9)
    # upper floor: sign board, French window with purple shutters + balconette over the arch side
    p += sign_board("brand", w=3.3, h=0.78, z=SIGN_Z, border=0.22)
    x = -3.05
    p += K.kwin(x, 3.35, 0.72, 1.2, YF, trim=st, t=0.11, out=0.13, sill=False, hood=True, shutters="brand")
    p += K.iron_railing(x - 0.5, x + 0.5, YF + 0.42, 3.25, h=0.5, spacing=0.28, sides=0.4)
    p.append(geo.box((1.1, 0.48, 0.1), (x, YF + 0.22, 3.2), st, bevel=0.04, seg=1, bevel_edges="vis",
                     skip=("-y",), name="bslab"))
    p += K.planter_strip(x, YF + 0.22, 3.25, 0.9, d=0.24, box="brand", seed=3)
    # charging posts (little Morris columns) + a topiary
    p += charge_post(-3.45, YF + 0.75, body=_c("plain.bistro", "#2B3A63"), cap="brand", style="round")
    p += charge_post(0.45, YF + 0.75, body="plain.bistro", cap="brand", style="round")
    p += potted_topiary(1.0, YF + 0.42, st, r=0.26, stem=0.4, seed=4)
    return finish_flat(wall, p, "paris_hub_front")


# --------------------------------------------------------------------------
# more shared dressing
# --------------------------------------------------------------------------
def frame_rw(corner_w=0.3, door_half=0.72):
    """Width of one window bay of classic_frame."""
    return (4.0 - 0.2 - corner_w) - door_half - 0.09


def hanging_basket(x, yw, z, out=0.5, blooms=("plain.red", "plain.white", "plain.pink", "plain.purple"), seed=0):
    """Flower basket hanging from a wall bracket (pub style). yw = wall plane."""
    rnd = random.Random(seed)
    c = Vector((x, yw + out, z))
    p = [geo.tube((x, yw, z + 0.42), (x, yw + out + 0.08, z + 0.42), 0.022, IRON, segs=5),
         geo.tube((x, yw, z + 0.1), (x, yw + out * 0.7, z + 0.42), 0.016, IRON, segs=4),
         geo.lathe([(0.0, -0.24), (0.14, -0.22), (0.26, -0.08), (0.28, 0.02), (0.0, 0.02)], c, "plain.wood", segs=10,
                   name="basket")]
    for a in (0, 120, 240):
        q = c + Vector((math.cos(math.radians(a)) * 0.24, math.sin(math.radians(a)) * 0.24, 0.0))
        p.append(geo.tube(q, Vector((x, yw + out, z + 0.42)), 0.008, IRON, segs=3))
    p.append(geo.blob((0.62, 0.62, 0.36), c + Vector((0, 0, 0.08)), "leaf", p=2.4, segs=10, rings=5, name="bbush"))
    for i in range(3):   # trailing lumps
        a = math.radians(i * 120 + 30)
        p.append(geo.blob((0.2, 0.2, 0.32), c + Vector((math.cos(a) * 0.25, math.sin(a) * 0.25, -0.18)), "leaf",
                          p=2.4, segs=6, rings=4, name="btrail"))
    for i in range(7):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0.05, 0.24)
        p += clutter.flower(c + Vector((math.cos(a) * d, math.sin(a) * d, 0.22 - d * 0.4)), blooms[i % len(blooms)],
                            r=0.055)
    return p


def barrel(x, y, h=0.95, r=0.32, top="plain.wooddark", seed=0):
    """Wine/beer barrel used as a standing table."""
    prof = [(0.0, 0.0), (r * 0.82, 0.0), (r * 0.92, h * 0.12), (r, h * 0.3), (r * 1.02, h * 0.5), (r, h * 0.7),
            (r * 0.92, h * 0.88), (r * 0.84, h), (0.0, h)]
    bands = ["plain.wood", "plain.dark", "plain.wood", "plain.wood", "plain.wood", "plain.wood", "plain.dark",
             top]
    return [geo.lathe(prof, (x, y, 0), "plain.wood", segs=12, mats_per_band=bands, name="barrel")]


def stool(x, y, h=0.7, seat="plain.red", r=0.17, ring=True):
    p = [geo.cyl(r, 0.07, (x, y, h), seat, segs=10, bevel=0.025, name="stool"),
         geo.cyl(0.04, h, (x, y, h / 2), "plain.dark", segs=6, name="stoolleg")]
    if ring:
        p.append(geo.torus(r * 0.75, 0.015, (x, y, h * 0.35), "plain.dark", segs=8, rsegs=3, name="footring"))
    return p


def pint(x, y, z):
    return [geo.cyl(0.045, 0.14, (x, y, z + 0.07), "plain.gold", segs=8, name="pint"),
            geo.cyl(0.047, 0.035, (x, y, z + 0.155), "plain.white", segs=8, name="foam")]


def nobori(x, y, mat="tint", h=2.7, w=0.5):
    """Tall vertical shop banner on a pole (Tokyo)."""
    p = [geo.cyl(0.035, h, (x - w / 2 - 0.04, y, h / 2), "plain.metal", segs=6, name="nobpole"),
         geo.cyl(0.12, 0.12, (x - w / 2 - 0.04, y, 0.06), "plain.dark", segs=8, bevel=0.02, name="nobbase"),
         geo.box((w + 0.06, 0.03, 0.03), (x - 0.02, y, h - 0.05), "plain.metal", name="nobarm"),
         geo.box((w, 0.03, h - 0.85), (x, y, (h + 0.75) / 2 - 0.08), mat, bevel=0.01, name="nobori"),
         geo.box((w * 0.16, 0.04, h - 0.95), (x - w / 2 + 0.06, y, (h + 0.75) / 2 - 0.08), "plain.white",
                 name="nobstripe")]
    for k in range(3):
        p.append(geo.box((w * 0.42, 0.045, 0.22), (x + 0.06, y, h - 0.45 - k * 0.42), "plain.white", name="nobglyph"))
    return p


MURAL = ("plain.pink", "plain.sky", "plain.yellow", "plain.mint", "plain.lilac", "plain.coral", "plain.orange")


def mural(x0, x1, z0, z1, y, seed=0, base="plain.lilac", n=6, face=True):
    """Cute flat street-art patch: rounded base panel + bold flat shapes
    (dots, wavy bands, a heart, a star, a smiley) 2-3 cm proud of the wall."""
    rnd = random.Random(seed)
    w, h = x1 - x0, z1 - z0
    xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
    p = [geo.prism(geo.rrect_pts(0, 0, w, h, min(w, h) * 0.22, 3), 0.03, (xc, y + 0.015, zc), base, plane="xz",
                   name="mbase")]
    cols = [c for c in MURAL if c != base]
    rnd.shuffle(cols)
    yy = y + 0.035
    # wavy band across
    wave = [(x0 + 0.15 + (w - 0.3) * i / 12, zc - h * 0.18 + 0.12 * math.sin(i * 1.3 + seed)) for i in range(13)]
    p.append(geo.band(wave, 0.16, 0.03, (0, yy, 0), cols[0], name="mwave"))
    # dots
    for i in range(n):
        r = rnd.uniform(0.09, 0.2)
        x = rnd.uniform(x0 + r + 0.08, x1 - r - 0.08)
        z = rnd.uniform(z0 + r + 0.08, z1 - r - 0.08)
        p.append(geo.cyl(r, 0.03, (x, yy + 0.005, z), cols[(i + 1) % len(cols)], rot=(90, 0, 0), segs=10,
                         name="mdot"))
    # heart + star + smiley
    hx, hz = x0 + w * 0.28, z0 + h * 0.66
    s = min(w, h) * 0.18
    heart = [(0, -s)] + [(s * 0.5 + s * 0.5 * math.cos(math.radians(a)), s * 0.25 + s * 0.5 * math.sin(math.radians(a)))
                         for a in range(-40, 181, 30)] + \
        [(-s * 0.5 + s * 0.5 * math.cos(math.radians(a)), s * 0.25 + s * 0.5 * math.sin(math.radians(a)))
         for a in range(0, 221, 30)]
    p.append(geo.prism(heart, 0.03, (hx, yy + 0.01, hz), "plain.red", plane="xz", name="mheart"))
    sx, sz = x0 + w * 0.74, z0 + h * 0.3
    star = [(math.cos(math.pi / 2 + k * math.pi / 5) * (s if k % 2 == 0 else s * 0.45),
             math.sin(math.pi / 2 + k * math.pi / 5) * (s if k % 2 == 0 else s * 0.45)) for k in range(10)]
    p.append(geo.prism(star, 0.03, (sx, yy + 0.01, sz), "plain.yellow", plane="xz", name="mstar"))
    if not face:
        return p
    fx, fz = x0 + w * 0.72, z0 + h * 0.72
    p.append(geo.cyl(s * 0.8, 0.03, (fx, yy + 0.005, fz), "plain.yellow", rot=(90, 0, 0), segs=12, name="mface"))
    for dx in (-0.3, 0.3):
        p.append(geo.cyl(s * 0.1, 0.03, (fx + dx * s, yy + 0.02, fz + s * 0.18), "plain.black", rot=(90, 0, 0),
                         segs=6, name="meye"))
    sm = geo.torus(s * 0.42, s * 0.06, (0, 0, 0), "plain.black", segs=8, rsegs=3,
                   arc=(math.radians(200), math.radians(340)), name="msmile")
    sm.data.transform(geo.to_matrix((fx, yy + 0.02, fz + s * 0.05), (90, 0, 0)))
    p.append(sm)
    return p


def bierbank(x, y, L=1.8, seed=0):
    """Beer-garden set: folding table + two benches (long axis X) with
    currywurst plates and beers."""
    p = [geo.box((L, 0.55, 0.05), (x, y, 0.76), "plain.wood", bevel=0.02, name="btop")]
    for s in (-1, 1):
        p.append(geo.box((0.04, 0.45, 0.74), (x + s * (L / 2 - 0.25), y, 0.37), "plain.metal", name="bleg"))
        p.append(geo.box((L, 0.25, 0.05), (x, y + s * 0.55, 0.46), "plain.wood", bevel=0.015, name="bench"))
        for t in (-1, 1):
            p.append(geo.box((0.04, 0.2, 0.44), (x + t * (L / 2 - 0.25), y + s * 0.55, 0.22), "plain.metal",
                             name="bleg"))
    for i, dx in enumerate((-0.5, 0.45)):
        p.append(geo.box((0.3, 0.2, 0.03), (x + dx, y - 0.08 + 0.16 * i, 0.8), "plain.white", bevel=0.01,
                         name="plate"))
        for k in range(3):
            p.append(geo.capsule(0.03, 0.12, (x + dx - 0.08 + k * 0.08, y - 0.08 + 0.16 * i, 0.83), "plain.coral",
                                 rot=(90, 0, 0), segs=6, rings=3, name="wurst"))
        p += pint(x + dx + 0.25, y + 0.1 - 0.2 * i, 0.785)
    return p


def roundel(sx, sz, yf, r=0.9, ring="brand", bar="plain.navy"):
    """London-Underground-style roundel carrying the battery: white disc,
    fat brand ring, navy bar with three glowing cells."""
    p = [geo.cyl(r, 0.16, (sx, yf + 0.08, sz), "plain.white", rot=(90, 0, 0), segs=24, bevel=0.05, seg=2,
                 name="logo"),
         geo.torus(r * 0.7, r * 0.17, (sx, yf + 0.18, sz), ring, rot=(90, 0, 0), segs=24, rsegs=6,
                   rscale=(1.0, 0.45), name="logoring"),
         geo.box((r * 2.35, 0.14, r * 0.5), (sx, yf + 0.26, sz), bar, bevel=0.06, seg=2, name="rbar")]
    for i in range(3):
        p.append(geo.box((r * 0.36, 0.06, r * 0.28), (sx - r * 0.5 + i * r * 0.5, yf + 0.34, sz), "lamp", bevel=0.03,
                         name="cell"))
    p.append(geo.box((r * 0.12, 0.08, r * 0.2), (sx + r * 0.84, yf + 0.33, sz), "lamp", bevel=0.02, name="celltip"))
    return p


def pillar_post(x, y, body="brand"):
    """Charging post shaped like a pillar box (London)."""
    c = Vector((x, y, 0))
    return [geo.cyl(0.24, 0.12, c + Vector((0, 0, 0.06)), "plain.black", segs=12, bevel=0.03, name="postbase"),
            geo.cyl(0.21, 1.0, c + Vector((0, 0, 0.62)), body, segs=12, bevel=0.03, name="post"),
            geo.cyl(0.235, 0.08, c + Vector((0, 0, 1.13)), body, segs=12, bevel=0.03, name="postrim"),
            geo.sphere(0.22, c + Vector((0, 0, 1.17)), body, scale=(1, 1, 0.6), segs=12, rings=6, name="postcap"),
            geo.box((0.2, 0.06, 0.05), c + Vector((0, 0.2, 0.98)), "plain.black", name="slot"),
            geo.box((0.18, 0.05, 0.22), c + Vector((0, 0.2, 0.72)), "lamp", bevel=0.03, name="screen"),
            geo.torus(0.13, 0.025, c + Vector((0.24, 0.0, 0.55)), "plain.dark", rot=(0, 90, 0), segs=10, rsegs=4,
                      name="cable")]


def spandrels(x, w, hj, top, y, depth, mat):
    """Wall pieces filling the rectangle above an arched opening (two concave halves)."""
    p = []
    for s in (-1, 1):
        arc = geo.arc_pts(x, hj, w / 2, 90, 180, 6) if s < 0 else geo.arc_pts(x, hj, w / 2, 0, 90, 6)
        if s < 0:   # top centre -> left springing
            pts = arc + [(x - w / 2, top), (x, top)]
        else:       # right springing -> top centre
            pts = arc + [(x, top), (x + w / 2, top)]
        p.append(geo.prism([(a - x, b) for a, b in pts], depth, (x, y, 0), mat, plane="xz", name="spandrel"))
    return p


# ==========================================================================
# TOKYO
# ==========================================================================
@model("tokyo_restaurant_front", "storefronts", dims=DIMS, budget=10000)
def build_tokyo_restaurant_front():
    """Izakaya / ramen shop: plaster upper floor with shoji windows, dark wood
    shop frame with wooden lattice screens, a little tiled eave roof, `tint`
    noren curtains over the door, glowing red lanterns (`lamp.red`), a hanging
    vertical sign, nobori banners; inside a counter with stools, sake shelves,
    menu tags and paper lantern pendants."""
    mats.set_color("tint", "#2F4C8F")
    mats.set_color("tint2", "#8A5A3C")
    wd, wood = "plain.wooddark", "plain.wood"
    plaster = _c("plain.plaster", "#F6EAD6")
    zb, zt, R, D = 0.55, 2.55, 1.05, 0.26
    yo, yb = YF + D, YF - R
    upper, lower, cheeks = recessed_shell(plaster, R=R, zt=zt)
    p = [geo.box((8.0, 0.26, 0.22), (0, YF + 0.1, H2 - 0.11), wd, bevel=0.07, seg=1, skip=("-y",), name="coping")]
    for x in (-3.88, 3.88):   # machiya timber posts on the upper floor
        p.append(geo.box((0.18, 0.12, H2 - 3.4), (x, YF + 0.04, (H2 + 3.4) / 2), wd, bevel=0.03, skip=("-y",),
                         name="tpost"))
    fr, xcs = classic_frame(wd, YF, D, zb, zt, panel=wood, fascia=0.0, cap=None, mullions=False, transom=None)
    p += fr
    rw = frame_rw()
    # wooden lattice (koshi) over the lower part of each window
    for xc in xcs:
        n = 13
        for i in range(n):
            x = xc - rw / 2 + 0.1 + i * (rw - 0.2) / (n - 1)
            p.append(geo.box((0.045, 0.04, 1.28), (x, yo - 0.01, zb + 0.64), wood, name="slat"))
        for z in (zb + 0.08, zb + 1.28):
            p.append(geo.box((rw, 0.06, 0.07), (xc, yo - 0.01, z), wd, name="lrail"))
    # little tiled eave roof over the ground floor (front lip + brackets)
    eave = K.corrugated_slope(-3.92, 3.92, [YF + 0.72, YF + 0.36, YF + 0.0], [3.08, 3.22, 3.4], ribs=24, amp=0.05,
                              mat="plain.roof", thick=0.08, sub=2, name="eave")
    p.append(eave)
    p.append(geo.box((7.86, 0.08, 0.14), (0, YF + 0.68, 2.98), wd, name="eavefascia"))
    p.append(geo.cyl(0.07, 7.9, (0, YF + 0.06, 3.42), "plain.roof", rot=(0, 90, 0), segs=8, name="eaveridge"))
    for x in (-3.65, -0.72, 0.72, 3.65):
        p.append(geo.box((0.1, 0.62, 0.1), (x, YF + 0.33, 2.93), wd, name="bracket"))
    # noren (tint) over the door, white crest + glyphs
    for i in range(3):
        nx = (i - 1) * 0.42
        p.append(geo.box((0.4, 0.04, 0.72), (nx, yo + 0.04, 2.08), "tint", bevel=0.015, name="noren"))
        p.append(geo.box((0.14, 0.05, 0.16), (nx, yo + 0.06, 1.95), "plain.white", name="nglyph"))
    p.append(geo.lathe([(0.12, 0.0), (0.12, 0.02), (0.0, 0.02)], (0, yo + 0.07, 2.25), "plain.white", rot=(-90, 0, 0),
                       segs=10, name="mon"))
    p.append(geo.tube((-0.7, yo + 0.04, 2.46), (0.7, yo + 0.04, 2.46), 0.03, wood, segs=6))
    # red paper lanterns by the door
    for sx in (-1, 1):
        x = sx * 1.12
        p += K.lantern((x, yo + 0.3, 2.0), r=0.24)
        p.append(geo.box((0.05, 0.36, 0.05), (x, yo + 0.13, 2.42), wd, name="lbracket"))
        p.append(geo.tube((x, yo + 0.3, 2.42), (x, yo + 0.3, 2.3), 0.012, "plain.black", segs=3))
    # interior: counter + stools (left), sake shelves + keg (right), menu tags, lantern pendants
    p += interior(yb, yo, zt, wains=wood, floor="plain.stone", ceil=wd, porch_mat=plaster, door=wd)
    lx = -2.15
    p.append(geo.box((2.5, 0.42, 1.0), (lx, yb + 0.25, 0.5), wood, bevel=0.04, seg=1, bevel_edges="vis",
                     name="counter"))
    p.append(geo.box((2.6, 0.5, 0.07), (lx, yb + 0.28, 1.03), wd, bevel=0.025, name="countertop"))
    for i in range(3):
        p += stool(lx - 0.8 + i * 0.8, yb + 0.85, h=0.68)
        p.append(geo.lathe([(0.0, 0.0), (0.07, 0.0), (0.13, 0.09), (0.13, 0.11), (0.0, 0.11)],
                           (lx - 0.8 + i * 0.8, yb + 0.3, 1.07), "plain.lacquer", segs=10, name="bowl"))
        p.append(geo.cyl(0.11, 0.02, (lx - 0.8 + i * 0.8, yb + 0.3, 1.16), "plain.yellow", segs=10, name="noodles"))
    rx = 2.15
    for z in (1.4, 1.95):
        p.append(geo.box((2.6, 0.24, 0.05), (rx, yb + 0.12, z), wd, bevel=0.015, name="shelf"))
        for i in range(6):
            big = i % 3 == 0
            p.append(geo.cyl(0.08 if big else 0.05, 0.36 if big else 0.26, (rx - 1.0 + i * 0.4, yb + 0.13,
                                                                            z + (0.205 if big else 0.155)),
                             ("plain.white", "plain.green", "plain.sky")[i % 3], segs=8, name="sake"))
    p.append(geo.cyl(0.3, 0.55, (rx + 0.6, yb + 0.6, 0.3), "plain.wood", segs=12, bevel=0.04, name="keg"))
    p.append(geo.torus(0.3, 0.025, (rx + 0.6, yb + 0.6, 0.45), "plain.dark", segs=12, rsegs=3, name="keghoop"))
    for i in range(12):   # menu tags along the top of the back wall
        x = -3.4 + i * 0.6 + (0.3 if i >= 6 else 0.0)
        if abs(x) < 0.8:
            continue
        p.append(geo.box((0.16, 0.03, 0.42), (x, yb + 0.06, 2.22), ("plain.white", "plain.yellow")[i % 2],
                         name="tag"))
    for x in (-2.7, -1.5, 1.5, 2.7):
        p += K.lantern((x, yb + 0.55, zt - 0.45), r=0.14, mat="lamp")
        p.append(geo.tube((x, yb + 0.55, zt - 0.02), (x, yb + 0.55, zt - 0.27), 0.01, "plain.black", segs=3))
    # sign board (dark wood frame) + hanging vertical sign on the right corner
    p += sign_board(wd, w=3.5, h=0.78, border=0.24)
    p += K.vertical_sign(3.76, YF, 3.5, 5.0, mat="tint", seed=5)
    # first floor: shoji windows (lit paper panes, dark grid), potted plants on the sills
    for x in (-2.95, 2.95):
        p += K.kwin(x, 3.42, 1.05, 1.1, YF, trim=wd, glass="window.shop", t=0.1, out=0.12, sill=True, bar=False)
        for k in (-1, 1):
            p.append(geo.box((0.035, 0.035, 1.1), (x + k * 0.26, YF + 0.04, 3.97), wd, skip=("-y",), name="shoji"))
        for z in (3.79, 4.15):
            p.append(geo.box((1.05, 0.035, 0.035), (x, YF + 0.04, z), wd, skip=("-y",), name="shoji"))
        p += K.pot_plant(x - 0.32, YF + 0.2, 3.36, s=0.8, bloom=None, seed=int(x))
        p += K.pot_plant(x + 0.3, YF + 0.2, 3.36, s=0.75, bloom="plain.pink", seed=int(x) + 1)
    # pavement: nobori banners, beer crates, potted bamboo, standing menu board
    p += nobori(-3.45, yo + 0.75, "tint")
    p += nobori(3.25, yo + 0.75, "plain.lacquer")
    for i, (dx, dz) in enumerate(((0, 0), (0.0, 0.32), (0.44, 0))):
        c = Vector((1.55 + dx, yo + 0.4, dz))
        p.append(geo.box((0.42, 0.32, 0.3), c + Vector((0, 0, 0.15)), "plain.yellow", bevel=0.03, name="crate"))
        for k in range(3):
            p.append(geo.cyl(0.04, 0.1, c + Vector((-0.12 + k * 0.12, 0, 0.33)), "plain.dark", segs=6,
                             name="bottle"))
    p.append(geo.box((0.5, 0.5, 0.42), (-1.35, yo + 0.38, 0.21), wood, bevel=0.04, seg=1, bevel_edges="vis",
                     name="bamboobox"))
    for k, (dx, dy, h) in enumerate(((-0.1, 0.05, 1.7), (0.1, -0.05, 2.0), (0.05, 0.12, 1.45))):
        x, y = -1.35 + dx, yo + 0.38 + dy
        p.append(geo.cyl(0.035, h, (x, y, 0.42 + h / 2), "plain.green", segs=6, name="bamboo"))
        p += geo.leaf_clump((x + 0.05, y, 0.42 + h - 0.05), 0.22, "leaf", n=8, seed=20 + k, leaf=0.2, core=False,
                            zmin=-0.6, name="bamboo")
    kb = [geo.box((0.46, 0.06, 1.0), (0, 0, 0.55), wood, bevel=0.02, name="kanban"),
          geo.box((0.36, 0.07, 0.72), (0, 0, 0.6), "plain.white", name="kface"),
          geo.box((0.06, 0.3, 0.1), (-0.18, 0, 0.05), wd, name="kfoot"),
          geo.box((0.06, 0.3, 0.1), (0.18, 0, 0.05), wd, name="kfoot")]
    for k in range(3):
        kb.append(geo.box((0.08, 0.08, 0.5), (-0.1 + k * 0.1, 0.0, 0.6), ("plain.black", "plain.lacquer",
                                                                          "plain.black")[k], name="kglyph"))
    geo.rotate_about(kb, (0, 0, 0), (0, 0, 15))
    geo.move(kb, (0.75, yo + 1.05, 0))
    p += kb
    p += back_side()
    return finish_recessed(upper, lower, cheeks, p, "tokyo_restaurant_front")


@model("tokyo_hub_front", "storefronts", dims=DIMS, budget=6500)
def build_tokyo_hub_front():
    """Rush hub, Tokyo style: pale tiled box with an purple stripe, metal
    shutter garage, the battery wall as a bank of purple vending-machine
    lockers with a glowing header, slanted purple awning, vertical blade sign,
    round battery sign, aluminium window with an AC unit, charging posts."""
    mats.set_color("tint", "#7C4DDB")
    mats.set_color("tint2", "#2D2D2D")
    tile = _c("plain.tile", "#EEF0F2")
    wall = flat_shell(tile)
    p = [geo.box((8.0, 0.3, 0.22), (0, YF + 0.1, H2 - 0.11), "plain.white", bevel=0.08, seg=2, skip=("-y",),
                 name="coping"),
         geo.box((7.96, 0.12, 0.26), (0, YF + 0.05, FLOOR + 0.06), "brand", bevel=0.05, seg=1, skip=("-y",),
                 name="band"),
         geo.box((7.96, 0.12, 0.38), (0, YF + 0.04, 0.19), "plain.metal", bevel=0.04, seg=1, skip=("-y", "-z"),
                 name="plinth")]
    p += back_side()
    p += garage(-1.65, 3.2, 2.45, YF, frame="plain.white", door="plain.metal", rib="plain.stone", ribs=6)
    bx = 2.35
    p += battery_wall(bx, YF, z0=0.3, panel="brand", slot="plain.white", cell=0.66, depth=0.3)
    p.append(geo.box((2.3, 0.3, 0.28), (bx, YF + 0.16, 2.72), "lamp.white", bevel=0.06, seg=1, skip=("-y",),
                     name="header"))
    for k in range(4):
        p.append(geo.box((0.3, 0.04, 0.12), (bx - 0.75 + k * 0.5, YF + 0.32, 2.72), "brand", name="hglyph"))
    p.append(geo.box((2.6, 0.95, 0.1), (bx, YF + 0.5, 3.12), "brand", rot=(-14, 0, 0), bevel=0.04, seg=1,
                     name="awning"))
    p.append(geo.box((2.62, 0.08, 0.2), (bx, YF + 0.97, 2.95), "plain.white", bevel=0.04, seg=1, name="awnlip"))
    p += battery_sign(2.95, FLOOR + 1.55, YF, r=0.88)
    p += sign_board("brand", w=3.3, h=0.78, border=0.22)
    p += K.vertical_sign(-3.8, YF, 2.95, 5.0, mat="brand", seed=2)
    p += K.tokyo_window(-2.8, 3.4, 1.0, 1.05, YF, curtain="plain.sky")
    p += K.pot_plant(-2.95, YF + 0.2, 3.32, s=0.8, bloom="plain.pink", seed=2)
    p += charge_post(-3.55, YF + 0.75)
    p += charge_post(0.25, YF + 0.75)
    p += K.pot_plant(0.85, YF + 0.4, 0.0, s=1.5, bloom=None, seed=4)
    return finish_flat(wall, p, "tokyo_hub_front")


# ==========================================================================
# BARCELONA
# ==========================================================================
def _bcn_tiles(x, z0, w, h, y, n=None, cols=("plain.sky", "plain.blue", "plain.yellow")):
    """White tile panel with diamond azulejos."""
    n = n or max(2, int(round(w / 0.32)))
    rows = max(1, int(round(h / 0.34)))
    p = [geo.box((w, 0.05, h), (x, y + 0.02, z0 + h / 2), "plain.white", bevel=0.02, skip=("-y",), name="tilepanel")]
    for r in range(rows):
        for i in range(n):
            tx = x - w / 2 + (i + 0.5) * w / n
            tz = z0 + (r + 0.5) * h / rows
            p.append(geo.box((0.17, 0.03, 0.17), (tx, y + 0.05, tz), cols[(i + r) % len(cols)], rot=(0, 45, 0),
                             skip=("-y",), name="azulejo"))
    return p


@model("bcn_restaurant_front", "storefronts", dims=DIMS, budget=10000)
def build_bcn_restaurant_front():
    """Tapas bar: warm stucco arcade with three arched openings in white
    frames ringed by colourful tiles, azulejo dado, scalloped striped awnings,
    terracotta pots with geraniums, wine-barrel tables; inside hanging hams,
    a tapas counter, wine shelves and pendant lamps."""
    mats.set_color("tint", "#E0473B")
    mats.set_color("tint2", "#2E7D6B")
    stucco = _c("plain.bcnstucco", "#F2C48E")
    st = "plain.stucco"
    zt, R, D = 2.95, 1.05, 0.3
    yo, yb = YF + D, YF - R
    upper, lower, cheeks = recessed_shell(stucco, R=R, zt=zt)
    p = [geo.box((8.0, 0.36, 0.26), (0, YF + 0.14, H2 - 0.13), st, bevel=0.1, seg=2, skip=("-y",), name="cornice")]
    # arcade layer in front of the recess: piers + spandrels around three arches
    arches = ((-2.2, 2.3, 1.8, 0.55), (0.0, 1.3, 2.1, 0.0), (2.2, 2.3, 1.8, 0.55))   # x, width, jamb, sill
    edges = [-4.0]
    for x, w, hj, sill in arches:
        edges += [x - w / 2, x + w / 2]
    edges.append(4.0)
    yc = YF + D / 2
    for i in range(0, len(edges), 2):
        x0, x1 = edges[i], edges[i + 1]
        p.append(geo.box((x1 - x0, D, zt), ((x0 + x1) / 2, yc, zt / 2), stucco, bevel=0.04, seg=1,
                         bevel_edges="z", skip=("-z", "-y"), name="pier"))
    for x, w, hj, sill in arches:
        p += spandrels(x, w, hj, zt, yc, D, stucco)
        if sill:
            p.append(geo.box((w, D, sill), (x, yc, sill / 2), stucco, skip=("-z", "-y"), name="sill"))
            p += _bcn_tiles(x, 0.06, w - 0.1, sill - 0.12, yo - 0.02, n=7)
            p.append(geo.box((w + 0.1, D + 0.14, 0.08), (x, yc + 0.06, sill), st, bevel=0.03, name="sillcap"))
        p.append(K.arch_frame(x, w, hj, yo, "plain.white", t=0.15, d=0.12, z0=sill, n=8))
        # tile chips ringing the arch
        for k in range(9):
            a = math.radians(10 + k * 160 / 8)
            r = w / 2 + 0.24
            p.append(geo.box((0.14, 0.03, 0.14), (x + math.cos(a) * r, yo + 0.01, hj + math.sin(a) * r),
                             K.MOSAIC[k % 6], rot=(0, 45 + math.degrees(-a), 0), name="chip"))
    p.append(geo.box((8.0, D + 0.12, 0.12), (0, yc + 0.05, zt + 0.02), st, bevel=0.04, seg=1, name="arcadecap"))
    for x in (-3.72, 3.72, -1.22, 1.22):   # tile dado on the piers
        p += _bcn_tiles(x, 0.06, 0.4 if abs(x) > 2 else 0.3, 0.9, yo - 0.02, n=1)
    # scalloped striped awnings over the window arches
    for x, w, hj, sill in arches:
        if sill:
            p += straight_awning(x - w / 2 - 0.2, x + w / 2 + 0.2, yo, 3.52, 0.95, 0.45, 6, valance=0.2,
                                 scallop=True)
    # interior: tile floor, hanging hams + barrels (left), tapas counter + wine shelves (right)
    p += interior(yb, yo, zt, wains=_c("plain.tilegreen", "#5FAE9B"), floor="plain.terracotta", ceil="plain.wood",
                  porch=0.0, door="tint2")
    lx = -2.2
    for i in range(3):
        x = lx - 0.6 + i * 0.6
        p.append(geo.tube((x, yb + 0.5, zt - 0.02), (x, yb + 0.5, zt - 0.3), 0.01, "plain.white", segs=3))
        p.append(geo.blob((0.2, 0.18, 0.5), (x, yb + 0.5, zt - 0.55), "plain.terracottadark", p=2.2, segs=8, rings=5,
                          name="jamon"))
    for i, x in enumerate((lx - 0.8, lx + 0.8)):
        p += barrel(x, yb + 0.45, h=0.8, r=0.28)
        p.append(geo.box((0.4, 0.3, 0.03), (x, yb + 0.45, 0.82), "plain.white", bevel=0.01, name="plate"))
    rx = 2.2
    p.append(geo.box((2.4, 0.45, 1.0), (rx, yb + 0.68, 0.5), "plain.wooddark", bevel=0.04, seg=1, bevel_edges="vis",
                     name="counter"))
    p += _bcn_tiles(rx, 0.15, 2.3, 0.4, yb + 0.9, n=6, cols=("plain.yellow", "plain.blue", "plain.coral"))
    p.append(geo.box((2.5, 0.52, 0.07), (rx, yb + 0.68, 1.03), "plain.white", bevel=0.025, name="countertop"))
    for i in range(5):   # tapas plates
        x = rx - 0.95 + i * 0.48
        p.append(geo.cyl(0.13, 0.03, (x, yb + 0.68, 1.08), "plain.white", segs=10, name="tplate"))
        p.append(geo.blob((0.16, 0.12, 0.08), (x, yb + 0.68, 1.12), ("plain.yellow", "plain.red", "plain.coral",
                                                                     "plain.green", "plain.orange")[i], p=2.4,
                          segs=6, rings=3, name="tapa"))
    for z in (1.45, 1.95):
        p.append(geo.box((2.6, 0.22, 0.05), (rx, yb + 0.11, z), "plain.wooddark", bevel=0.015, name="shelf"))
        for i in range(7):
            p.append(geo.cyl(0.05, 0.26, (rx - 1.1 + i * 0.36, yb + 0.12, z + 0.155),
                             ("plain.green", "plain.red", "plain.green")[i % 3], segs=6, name="wine"))
    for x in (-2.8, -1.6, 1.6, 2.8):
        p += pendant(x, yb + 0.65, zt - 0.02, drop=0.3, shade="plain.terracotta")
    # sign board (blue tile frame with yellow dots) + iron lanterns by the door
    p += sign_board("plain.blue", w=3.5, h=0.78, border=0.24)
    for k in range(10):
        for z in (SIGN_Z - 0.51, SIGN_Z + 0.51):
            p.append(geo.box((0.1, 0.04, 0.1), (-1.85 + k * 3.7 / 9, YF + 0.19, z), "plain.yellow", rot=(0, 45, 0),
                             name="sdot"))
    for sx in (-1, 1):
        x = sx * 0.95
        p.append(geo.box((0.05, 0.32, 0.05), (x, yo + 0.16, 2.75), IRON, name="lbracket"))
        p.append(geo.cyl(0.1, 0.26, (x, yo + 0.32, 2.5), "lamp", r2=0.12, segs=8, name="lantern"))
        p.append(geo.cyl(0.14, 0.07, (x, yo + 0.32, 2.66), IRON, r2=0.05, segs=8, name="lanterncap"))
        p.append(geo.tube((x, yo + 0.32, 2.7), (x, yo + 0.32, 2.75), 0.012, IRON, segs=3))
    # first floor: balcony doors with louvred shutters + flowery balconies
    for i, x in enumerate((-2.95, 2.95)):
        p += K.kwin(x, 3.22, 0.66, 1.42, YF, trim=st, t=0.1, out=0.12, sill=False, shutters="tint2", hood=True)
        p += K.bcn_balcony(x, 1.15, 3.2, YF, seed=i * 3 + 1, pots=2, flag=(i == 1))
    # pavement: barrel tables with stools, geranium pots, menu board
    for xc in (-2.2, 2.2):
        p += barrel(xc, yo + 1.0, h=0.95)
        p += pint(xc - 0.1, yo + 1.0, 0.95)
        p.append(geo.cyl(0.12, 0.03, (xc + 0.12, yo + 1.05, 0.965), "plain.white", segs=8, name="tplate"))
        for s in (-1, 1):
            p += stool(xc + s * 0.62, yo + 1.0, h=0.72, seat="plain.wood", r=0.16, ring=False)
    for sx in (-1, 1):
        pot, sz = clutter.pot(0.26, 0.46, (sx * 0.95, yo + 0.4, 0), segs=10)
        p += pot
        p += clutter.vox_bush((sx * 0.95, yo + 0.4, sz + 0.22), 0.5, n=3, seed=31 + sx, flat=0.85)
        p += clutter.flowers_on((sx * 0.95, yo + 0.4, sz + 0.22), 0.5, ["plain.red", "plain.pink"], 5, seed=sx + 9,
                                z_top=sz + 0.46, r=0.06)
    p += back_side()
    return finish_recessed(upper, lower, cheeks, p, "bcn_restaurant_front")


@model("bcn_hub_front", "storefronts", dims=DIMS, budget=6500)
def build_bcn_hub_front():
    """Rush hub, Barcelona style: ochre stucco, arched purple garage door
    with a fan light, battery wall framed in trencadís chips, round battery
    sign with a mosaic ring, flowery iron balcony, azulejo skirting, charging
    posts and an orange tree in a pot."""
    mats.set_color("tint", "#7C4DDB")
    mats.set_color("tint2", "#2E7D6B")
    stucco = _c("plain.bcnstucco", "#F2C48E")
    st = "plain.stucco"
    wall = flat_shell(stucco)
    p = [geo.box((8.0, 0.36, 0.26), (0, YF + 0.14, H2 - 0.13), st, bevel=0.1, seg=2, skip=("-y",), name="cornice")]
    p += back_side()
    gx, gw = -1.5, 3.0
    for x0, x1 in ((-4.0, gx - gw / 2 - 0.2), (gx + gw / 2 + 0.2, 4.0)):
        p += _bcn_tiles((x0 + x1) / 2, 0.04, x1 - x0 - 0.06, 0.5, YF, n=max(2, int((x1 - x0) / 0.36)))
        p.append(geo.box((x1 - x0, 0.26, 0.24), ((x0 + x1) / 2, YF + 0.1, FLOOR + 0.05), st, bevel=0.08, seg=2,
                         bevel_edges="vis", skip=("-y",), name="band"))
    p += garage(gx, gw, 3.05, YF, frame=st, door="brand", rib="plain.white", arch=True, ribs=6)
    for k in range(11):   # tile chips over the arch
        a = math.radians(8 + k * 164 / 10)
        r = gw / 2 + 0.34
        p.append(geo.box((0.16, 0.03, 0.16), (gx + math.cos(a) * r, YF + 0.01, 1.55 + math.sin(a) * r),
                         K.MOSAIC[k % 6], rot=(0, 45 - math.degrees(a), 0), name="chip"))
    bx = 2.45
    p += battery_wall(bx, YF, z0=0.62, cell=0.64)
    rnd = random.Random(5)
    side = 0.64 * 3 + 0.28
    for k in range(18):   # trencadís frame around the battery wall
        t = k / 18
        per = 4 * side
        d = t * per
        if d < side:
            x, z = bx - side / 2 + d, 0.62 - 0.12
        elif d < 2 * side:
            x, z = bx + side / 2 + 0.12, 0.62 + d - side
        elif d < 3 * side:
            x, z = bx + side / 2 - (d - 2 * side), 0.62 + side + 0.12
        else:
            x, z = bx - side / 2 - 0.12, 0.62 + side - (d - 3 * side)
        p.append(geo.blob((0.2, 0.06, 0.18), (x, YF + 0.04, z), K.MOSAIC[k % 6], p=2.4, rot=(0, rnd.uniform(0, 90), 0),
                          segs=6, rings=3, name="chip"))
    p += battery_sign(2.95, FLOOR + 1.55, YF, r=0.88)
    for k in range(14):
        a = math.tau * k / 14
        p.append(geo.box((0.12, 0.04, 0.12), (2.95 + math.cos(a) * 0.97, YF + 0.05, FLOOR + 1.55 + math.sin(a) * 0.97),
                         K.MOSAIC[k % 6], rot=(0, 45, 0), name="chip"))
    p += sign_board("brand", w=3.3, h=0.78, border=0.22)
    x = -3.05
    p += K.kwin(x, 3.22, 0.66, 1.42, YF, trim=st, t=0.1, out=0.12, sill=False, shutters="tint2", hood=True)
    p += K.bcn_balcony(x, 1.15, 3.2, YF, seed=2, pots=2)
    p += charge_post(-3.45, YF + 0.75)
    p += charge_post(0.4, YF + 0.75)
    pot, sz = clutter.pot(0.3, 0.5, (1.05, YF + 0.45, 0), segs=12)
    p += pot
    p.append(geo.cyl(0.04, 0.6, (1.05, YF + 0.45, sz + 0.3), "plain.trunk", segs=6, name="ostem"))
    p += geo.leaf_cover((1.05, YF + 0.45, sz + 0.85), geo.superellipsoid_fn((0.8, 0.8, 0.72), 2.2), greenery.DEEP,
                        n=26, seed=12, leaf=0.24, zmin=-0.5, core_segs=(8, 5))
    for k in range(6):
        a = k * 1.1
        p.append(geo.sphere(0.06, (1.05 + math.cos(a) * 0.4, YF + 0.45 + math.sin(a) * 0.4, sz + 0.82 + 0.1 * (k % 2)),
                            "plain.orange", segs=6, rings=4, name="orange"))
    return finish_flat(wall, p, "bcn_hub_front")


# ==========================================================================
# LONDON
# ==========================================================================
@model("london_restaurant_front", "storefronts", dims=DIMS, budget=10000)
def build_london_restaurant_front():
    """Victorian pub: red-brick upper floor with white sash windows + flower
    boxes, glossy oxblood pub front with a deep gold-lettered fascia, small-pane
    windows with café curtains, plain `tint` shop blinds, hanging flower
    baskets, brass globe lamps, a hanging pub sign; inside a bar with beer
    pumps, back-bar shelves, dartboard; beer barrels on the pavement."""
    mats.set_color("tint", "#2C7A57")
    mats.set_color("tint2", "#1F3B5C")
    ox = _c("plain.oxblood", "#7A2430")
    brick = "plain.brick"
    st = "plain.stucco"
    zb, zt, R, D = 0.8, 2.55, 1.05, 0.34
    yo, yb = YF + D, YF - R
    upper, lower, cheeks = recessed_shell(brick, R=R, zt=zt)
    p = cornice(st)
    fr, xcs = classic_frame(ox, YF, D, zb, zt, panel="plain.wooddark", fascia=0.82, cap="plain.gold",
                            transom=2.15)
    p += fr
    rw = frame_rw()
    yl = YF + D + 0.04
    p += lettering(-3.5, -1.0, yl, zt + 0.41, 0.3, seed=1)
    p += lettering(1.0, 3.5, yl, zt + 0.41, 0.3, seed=2)
    p.append(geo.box((1.5, 0.04, 0.5), (0, yl - 0.01, zt + 0.41), "plain.gold", bevel=0.015, name="fpanel"))
    p.append(geo.box((1.3, 0.05, 0.36), (0, yl, zt + 0.41), ox, name="fpanelin"))
    for xc in xcs:   # small panes + café curtains
        for k in (-2, -1, 1, 2):
            p.append(geo.box((0.04, 0.05, 0.7), (xc + k * rw / 6, yo - 0.02, 2.15 + 0.2), ox, name="pane"))
        p.append(geo.box((rw - 0.1, 0.03, 0.55), (xc, yo - 0.12, zb + 0.32), "plain.cream", bevel=0.01,
                         name="curtain"))
        p.append(geo.box((rw - 0.06, 0.04, 0.04), (xc, yo - 0.1, zb + 0.6), "plain.gold", name="crail"))
        # plain tint shop blind under the fascia
        p += straight_awning(xc - rw / 2 - 0.05, xc + rw / 2 + 0.05, yo, zt - 0.02, 0.85, 0.32, 1, mat_a="tint",
                             mat_b="tint", valance=0.18, arms=None, cheeks=True)
    # hanging baskets + brass lamps
    for x in (-3.7, 3.7):
        p += hanging_basket(x, yo + 0.05, 2.0, out=0.45, seed=int(x))
    for sx in (-1, 1):
        x = sx * 0.72
        p.append(geo.tube((x, yo + 0.02, 2.25), (x, yo + 0.3, 2.42), 0.02, "plain.gold", segs=5))
        p.append(geo.sphere(0.13, (x, yo + 0.32, 2.3), "lamp", segs=10, rings=6, name="globe"))
        p.append(geo.cyl(0.07, 0.07, (x, yo + 0.32, 2.45), "plain.gold", segs=8, name="gcap"))
    # interior: bar with pumps (right), tables + dartboard (left)
    p += interior(yb, yo, zt, wains="plain.wooddark", floor="plain.wood", ceil="plain.wooddark", porch_mat=ox,
                  door="tint2")
    rx = 2.15
    p.append(geo.box((2.5, 0.5, 1.0), (rx, yb + 0.7, 0.5), "plain.wooddark", bevel=0.05, seg=2, bevel_edges="vis",
                     name="bar"))
    p.append(geo.box((2.6, 0.6, 0.07), (rx, yb + 0.7, 1.03), "plain.wood", bevel=0.03, name="bartop"))
    for i in range(4):
        x = rx - 0.75 + i * 0.5
        p.append(geo.cyl(0.03, 0.34, (x, yb + 0.6, 1.24), "plain.gold", segs=6, name="pump"))
        p.append(geo.capsule(0.045, 0.16, (x, yb + 0.6, 1.46), ("plain.red", "plain.white", "plain.gold",
                                                                  "plain.blue")[i], segs=6, rings=3, name="pumphandle"))
        p += pint(x + 0.2, yb + 0.85, 1.065)
    p.append(geo.box((2.5, 0.06, 0.8), (rx, yb + 0.08, 1.85), "plain.zinc", bevel=0.02, name="mirror"))
    for z in (1.5, 2.15):
        p.append(geo.box((2.6, 0.22, 0.05), (rx, yb + 0.11, z), "plain.wooddark", name="shelf"))
        for i in range(8):
            p.append(geo.cyl(0.045, 0.24, (rx - 1.15 + i * 0.33, yb + 0.12, z + 0.145),
                             ("plain.green", "plain.gold", "plain.red", "plain.white")[i % 4], segs=6, name="bottle"))
    lx = -2.15
    p.append(geo.cyl(0.26, 0.05, (lx + 0.6, yb + 0.06, 1.75), "plain.black", rot=(90, 0, 0), segs=14, name="dart"))
    p.append(geo.torus(0.17, 0.035, (lx + 0.6, yb + 0.09, 1.75), "plain.red", rot=(90, 0, 0), segs=12, rsegs=3,
                       name="dartring"))
    p.append(geo.sphere(0.05, (lx + 0.6, yb + 0.1, 1.75), "plain.green", segs=6, rings=3, name="bull"))
    p.append(geo.box((0.9, 0.06, 0.65), (lx - 0.7, yb + 0.07, 1.75), "plain.gold", bevel=0.02, name="picture"))
    p.append(geo.box((0.76, 0.07, 0.5), (lx - 0.7, yb + 0.08, 1.75), "plain.green", name="pictureart"))
    for x in (lx - 0.6, lx + 0.6):
        p.append(geo.cyl(0.26, 0.04, (x, yb + 0.7, 0.74), "plain.wood", segs=12, name="ttop"))
        p.append(geo.cyl(0.04, 0.72, (x, yb + 0.7, 0.36), "plain.dark", segs=6, name="tleg"))
        p += pint(x, yb + 0.7, 0.76)
    for x in (-2.7, -1.5, 1.5, 2.7):
        p += pendant(x, yb + 0.6, zt - 0.02, drop=0.28, shade="plain.gold")
    # sign board (oxblood, gold rim) + hanging pub sign on the left corner
    p += sign_board(ox, w=3.5, h=0.78, border=0.24)
    p.append(geo.sweep2d(geo.rrect_pts(0, SIGN_Z, 3.62, 0.9, 0.05, 1), geo.round_profile(0.05, 0.05, 0.02, 1, 0.0),
                         "plain.gold", True, loc=(0, YF + 0.18, 0), name="signrim"))
    bx = -3.72
    p.append(geo.tube((bx, YF, 4.75), (bx, YF + 1.0, 4.75), 0.03, IRON, segs=6))
    p.append(geo.tube((bx, YF, 4.35), (bx, YF + 0.6, 4.75), 0.02, IRON, segs=5))
    for y in (YF + 0.3, YF + 0.85):
        p.append(geo.tube((bx, y, 4.75), (bx, y, 4.6), 0.01, IRON, segs=3))
    p.append(geo.box((0.1, 0.8, 0.95), (bx, YF + 0.58, 4.1), "plain.gold", bevel=0.03, name="pubsign"))
    p.append(geo.box((0.12, 0.66, 0.8), (bx, YF + 0.58, 4.1), "tint", name="pubsignin"))
    for s in (-1, 1):   # gold crown on both faces
        p.append(geo.prism([(-0.2, 0.0), (0.2, 0.0), (0.24, 0.24), (0.12, 0.12), (0.0, 0.28), (-0.12, 0.12),
                            (-0.24, 0.24)], 0.03, (0, 0, 0), "plain.gold", plane="xz",
                           name="crown"))
        cr = p[-1]
        geo.rotate_about(cr, (0, 0, 0), (0, 0, 90))
        geo.move(cr, (bx + s * 0.07, YF + 0.58, 3.98))
    # first floor: white sash windows with flower boxes
    for x in (-2.95, 2.95):
        p += K.kwin(x, 3.3, 0.9, 1.25, YF, trim="plain.white", t=0.12, out=0.13, sill=True, hood=False,
                    sill_mat=st)
        p.append(geo.box((0.94, 0.04, 0.05), (x, YF + 0.04, 3.92), "plain.white", skip=("-y",), name="sashbar"))
        p.append(geo.box((1.4, 0.18, 0.2), (x, YF + 0.08, 4.77), st, bevel=0.04, seg=1, skip=("-y",),
                         name="lintel"))
        p += B.flower_box(x, 3.2, 1.2, YF + 0.06, box="plain.white", seed=int(x) + 2)
    # pavement: beer barrels as standing tables, menu board
    for xc in xcs:
        p += barrel(xc, yo + 1.0, h=0.95, r=0.3)
        p += pint(xc - 0.08, yo + 1.0, 0.95)
        p += pint(xc + 0.1, yo + 0.92, 0.95)
    cb = clutter.chalkboard_parts()
    geo.rotate_about(cb, (0, 0, 0), (0, 0, 15))
    geo.move(cb, (0.55, yo + 1.3, 0))
    p += cb
    p += back_side()
    return finish_recessed(upper, lower, cheeks, p, "london_restaurant_front")


@model("london_hub_front", "storefronts", dims=DIMS, budget=6500)
def build_london_hub_front():
    """Rush hub, London style: white stucco ground floor under red brick,
    purple roller door in a black frame, navy battery wall under a purple
    blind, an Underground-style roundel carrying the battery, sash window with
    a flower box, pillar-box charging posts, hanging basket."""
    mats.set_color("tint", "#7C4DDB")
    mats.set_color("tint2", "#1F3B5C")
    st = "plain.stucco"
    wall = flat_shell("plain.brick")
    p = cornice(st)
    p += back_side()
    p.append(geo.box((7.98, 0.1, 2.75), (0, YF + 0.04, 1.375), st, bevel=0.03, skip=("-y", "-z"),
                     name="stuccobase"))
    for z in (0.95, 1.85):
        p.append(geo.box((7.98, 0.05, 0.06), (0, YF + 0.1, z), "plain.white", skip=("-y",), name="rustic"))
    p.append(geo.box((8.0, 0.3, 0.24), (0, YF + 0.14, 2.8), st, bevel=0.08, seg=2, bevel_edges="vis", skip=("-y",),
                     name="entab"))
    y1 = YF + 0.09
    p += garage(-1.6, 3.2, 2.4, y1, frame="plain.black", door="brand", rib="plain.orange", ribs=6)
    bx = 2.4
    p += battery_wall(bx, y1, z0=0.3, panel="plain.navy", cell=0.66)
    p += straight_awning(bx - 1.3, bx + 1.3, YF + 0.24, 2.7, 0.8, 0.3, 6, mat_a="brand", mat_b="plain.white",
                         valance=0.16, arms=None)
    p += roundel(2.85, FLOOR + 1.55, YF, r=0.85)
    p += sign_board("plain.navy", w=3.3, h=0.78, border=0.22)
    x = -3.0
    p += K.kwin(x, 3.25, 0.9, 1.3, YF, trim="plain.white", t=0.12, out=0.13, sill=True, sill_mat=st)
    p.append(geo.box((0.94, 0.04, 0.05), (x, YF + 0.04, 3.9), "plain.white", skip=("-y",), name="sashbar"))
    p.append(geo.box((1.4, 0.18, 0.2), (x, YF + 0.08, 4.77), st, bevel=0.04, seg=1, skip=("-y",), name="lintel"))
    p += B.flower_box(x, 3.15, 1.2, YF + 0.06, box="brand", seed=5)
    p += pillar_post(-3.55, YF + 0.75)
    p += pillar_post(0.35, YF + 0.75)
    p += hanging_basket(3.75, YF, 2.95, out=0.42, seed=3)
    return finish_flat(wall, p, "london_hub_front")


# ==========================================================================
# BERLIN
# ==========================================================================
@model("berlin_restaurant_front", "storefronts", dims=DIMS, budget=10000)
def build_berlin_restaurant_front():
    """Berlin Imbiss (currywurst): pastel Altbau upper floor with stucco window
    hoods and flower boxes, anthracite shop frame, striped `tint` awnings with
    a row of bulbs, cute street-art patches on the corners, beer-garden table
    on the pavement; inside a grill counter, a glowing menu lightbox and a
    drinks fridge."""
    mats.set_color("tint", "#F2A93B")
    mats.set_color("tint2", "#3A6EA5")
    alt = _c("plain.altbau", "#BFE3D3")
    anth = _c("plain.anthracite", "#3B4048")
    st = "plain.stucco"
    zb, zt, R, D = 0.85, 2.6, 1.05, 0.3
    yo, yb = YF + D, YF - R
    upper, lower, cheeks = recessed_shell(alt, R=R, zt=zt)
    p = cornice(st)
    p.append(geo.box((7.98, 0.12, 0.16), (0, YF + 0.05, 3.25), st, bevel=0.04, seg=1, skip=("-y",), name="band"))
    fr, xcs = classic_frame(anth, YF, D, zb, zt, panel=None, fascia=0.55, cap="plain.white", transom=2.1)
    p += fr
    rw = frame_rw()
    # stickers / street art on the risers instead of panels
    for i, xc in enumerate(xcs):
        p += mural(xc - rw / 2 + 0.12, xc + rw / 2 - 0.12, 0.1, zb - 0.08, yo, seed=7 + i, base="plain.sky" if i else
                   "plain.pink", n=4)
    # striped awnings with festoon bulbs on the valance
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.84, s * 3.86))
        p += straight_awning(x0, x1, yo - 0.02, 3.45, 1.0, 0.45, 6, valance=0.24)
        for k in range(6):
            p.append(geo.sphere(0.05, (x0 + 0.25 + k * (x1 - x0 - 0.5) / 5, yo + 1.02, 3.45 - 0.45 - 0.26), "lamp",
                                segs=6, rings=3, name="festoon"))
    # interior: grill counter + menu lightbox (right), drinks fridge + high table (left)
    p += interior(yb, yo, zt, wains=anth, floor="plain.stone", ceil="plain.wood", porch_mat=alt, door="tint2")
    rx = 2.15
    p.append(geo.box((2.5, 0.5, 1.0), (rx, yb + 0.72, 0.5), "plain.metal", bevel=0.04, seg=1, bevel_edges="vis",
                     name="counter"))
    p.append(geo.box((2.6, 0.58, 0.07), (rx, yb + 0.72, 1.03), "plain.white", bevel=0.03, name="countertop"))
    p.append(geo.box((0.9, 0.4, 0.08), (rx + 0.6, yb + 0.72, 1.1), "plain.dark", bevel=0.02, name="grill"))
    for k in range(4):
        p.append(geo.capsule(0.035, 0.3, (rx + 0.3 + k * 0.2, yb + 0.72, 1.17), "plain.coral", rot=(90, 0, 0), segs=6,
                             rings=3, name="wurst"))
    for k in range(2):
        p.append(geo.box((0.3, 0.2, 0.03), (rx - 0.7 + k * 0.42, yb + 0.72, 1.08), "plain.white", name="plate"))
        p.append(geo.box((0.22, 0.14, 0.04), (rx - 0.7 + k * 0.42, yb + 0.72, 1.11), "plain.red", name="curry"))
    p.append(geo.box((2.5, 0.08, 0.75), (rx, yb + 0.07, 1.9), "lamp.white", bevel=0.03, name="lightbox"))
    for k, m in enumerate(("plain.coral", "plain.yellow", "plain.red", "plain.green")):
        x = rx - 0.9 + k * 0.6
        p.append(geo.box((0.4, 0.04, 0.3), (x, yb + 0.12, 1.98), m, bevel=0.02, name="menupic"))
        p.append(geo.box((0.34, 0.04, 0.06), (x, yb + 0.12, 1.72), "plain.dark", name="menutext"))
    lx = -2.15
    p.append(geo.box((0.9, 0.55, 1.95), (lx - 0.65, yb + 0.3, 0.98), "plain.white", bevel=0.05, seg=1,
                     name="fridge"))
    p.append(geo.box((0.76, 0.05, 1.7), (lx - 0.65, yb + 0.58, 1.0), "lamp.white", name="fridgeglass"))
    for r in range(4):
        for c in range(4):
            p.append(geo.cyl(0.045, 0.24, (lx - 0.92 + c * 0.18, yb + 0.6, 0.36 + r * 0.42),
                             ("plain.orange", "plain.green", "plain.yellow", "plain.red")[(r + c) % 4], segs=6,
                             name="bottle"))
    p.append(geo.cyl(0.3, 0.04, (lx + 0.6, yb + 0.7, 1.05), "plain.wood", segs=12, name="htable"))
    p.append(geo.cyl(0.04, 1.03, (lx + 0.6, yb + 0.7, 0.52), anth, segs=6, name="hleg"))
    p += pint(lx + 0.55, yb + 0.7, 1.07)
    for x in (-2.7, -1.5, 1.5, 2.7):
        p += pendant(x, yb + 0.6, zt - 0.02, drop=0.3, shade="tint")
    # sign board + round blade sign with a sausage on the left corner
    p += sign_board(anth, w=3.5, h=0.78, border=0.24)

    def wurst_icon(x, y, z, s):
        return [geo.capsule(0.06, 0.4, (x, y, z), "plain.coral", rot=(90, 0, 0), segs=6, rings=3, name="iwurst"),
                geo.box((0.03, 0.04, 0.2), (x, y + 0.08, z + 0.12), "plain.dark", name="ifork")]
    p += blade_sign(-3.72, YF, 4.05, disc="tint", icon=wurst_icon)
    # first floor: Altbau windows with stucco hoods + flower boxes, street art at the corner
    for x in (-2.85, 2.85):
        p += K.kwin(x, 3.5, 0.82, 1.15, YF, trim=st, t=0.12, out=0.13, sill=True, hood=True)
        p += B.flower_box(x, 3.4, 1.15, YF + 0.06, box="tint2", seed=int(x) + 4)
    p += mural(3.38, 3.95, 0.12, 2.45, YF, seed=3, base="plain.yellow", n=3)
    # pavement: beer-garden set, menu board, bike rack hoop
    p += bierbank(-2.2, yo + 1.15, L=1.9)
    cb = clutter.chalkboard_parts()
    geo.rotate_about(cb, (0, 0, 0), (0, 0, -12))
    geo.move(cb, (1.2, yo + 1.0, 0))
    p += cb
    p += [geo.torus(0.35, 0.03, (2.6, yo + 0.9, 0.35), IRON, rot=(90, 0, 0), segs=10, rsegs=4,
                    arc=(0.0, math.pi), name="hoop")]
    for sx in (-1, 1):
        p.append(geo.tube((2.6 + sx * 0.35, yo + 0.9, 0.35), (2.6 + sx * 0.35, yo + 0.9, 0.0), 0.03, IRON, segs=5))
    p += back_side()
    return finish_recessed(upper, lower, cheeks, p, "berlin_restaurant_front")


@model("berlin_hub_front", "storefronts", dims=DIMS, budget=6500)
def build_berlin_hub_front():
    """Rush hub, Berlin style: light concrete box with a big cute street-art
    mural, steel roller door, battery wall under an anthracite canopy with an
    orange lip, round battery sign, charging posts, bike hoops and a planter
    of grasses."""
    mats.set_color("tint", "#7C4DDB")
    mats.set_color("tint2", "#2D2D2D")
    conc = _c("plain.concrete", "#DAD6CE")
    anth = _c("plain.anthracite", "#3B4048")
    wall = flat_shell(conc)
    p = [geo.box((8.0, 0.3, 0.24), (0, YF + 0.1, H2 - 0.12), anth, bevel=0.08, seg=2, skip=("-y",), name="coping"),
         geo.box((7.98, 0.12, 0.2), (0, YF + 0.05, FLOOR + 0.04), "brand", bevel=0.05, seg=1, skip=("-y",),
                 name="band"),
         geo.box((7.98, 0.12, 0.35), (0, YF + 0.04, 0.175), anth, bevel=0.04, seg=1, skip=("-y", "-z"),
                 name="plinth")]
    p += back_side()
    p += garage(-1.55, 3.2, 2.4, YF, frame=anth, door="plain.metal", rib="plain.stone", ribs=6)
    bx = 2.45
    p += battery_wall(bx, YF, z0=0.32, cell=0.66)
    p.append(geo.box((2.8, 1.0, 0.16), (bx, YF + 0.5, 2.92), anth, bevel=0.06, seg=1, name="canopy"))
    p.append(geo.box((2.82, 0.1, 0.14), (bx, YF + 1.0, 2.86), "brand", bevel=0.04, name="canopylip"))
    p += battery_sign(2.95, FLOOR + 1.55, YF, r=0.88)
    p += sign_board("brand", w=3.3, h=0.78, border=0.22)
    p += mural(-3.95, -2.15, 2.95, 4.95, YF, seed=11, base="plain.pink", n=7)
    p += mural(-0.05, 0.75, 0.42, 2.45, YF, seed=4, base="plain.mint", n=3)
    p += charge_post(-3.55, YF + 0.75, body=anth, cap="brand")
    p += charge_post(0.35, YF + 0.75, body=anth, cap="brand")
    p.append(geo.box((0.9, 0.45, 0.45), (1.1, YF + 0.95, 0.225), anth, bevel=0.05, seg=1, bevel_edges="vis",
                     name="planter"))
    for k in range(5):
        x = 0.78 + k * 0.16
        p.append(geo.blob((0.22, 0.22, 0.55), (x, YF + 0.95, 0.65), "leaf", p=2.0, rot=(0, (k - 2) * 8, 0), segs=6,
                          rings=4, name="grass"))
    return finish_flat(wall, p, "berlin_hub_front")

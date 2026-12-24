"""City vehicles: one signature car per city + the London double-decker.

Same part contract as `car_hatch` (DESIGN.md): `Body` (origin (0,0,0) on the
ground, front +Y) + `Wheel_FL/FR/RL/RR` with their origins on the axles (spin
around X). Body colour `tint` (the game passes the car colour; taxis/cabs get
black), glass `glass`, head lamps `lamp`. Toy look: soft blobs, big round
"eyes", chunky bumpers, a few bold colour blocks readable from above."""
import math

from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

import vehicles as V

CAR = ["Body", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"]


def wheels(x, y_front, y_rear, r, width=0.3, hub="plain.white", segs=12, hub_r=0.62):
    """Four wheel parts, origins at the axles (possibly asymmetric wheelbase)."""
    out = []
    for nm, sx, y in (("Wheel_FL", -1, y_front), ("Wheel_FR", 1, y_front), ("Wheel_RL", -1, y_rear),
                      ("Wheel_RR", 1, y_rear)):
        c = Vector((sx * x, y, r))
        out.append(util.part(V.wheel(c, r, width, hub=hub, segs=segs, hub_r=hub_r, rsegs=6), nm, c))
    return out


def eyes(b, x, y, z, r=0.15, ring="plain.metal", tilt=0.0):
    """Two round lamp 'eyes' with chrome rims + glints at (+-x, y, z)."""
    for s in (-1, 1):
        c = Vector((s * x, y, z))
        b.append(geo.cyl(r * 1.22, 0.1, c + Vector((0, -0.03, 0)), ring, rot=(90 - tilt, 0, 0), segs=14, bevel=0.025,
                         name="lampring"))
        b.append(geo.sphere(r, c + Vector((0, 0.02, 0)), "lamp", rot=(-tilt, 0, 0), scale=(1, 0.45, 1), segs=12,
                            rings=5, name="headlight"))
        b.append(geo.sphere(r * 0.3, c + Vector((-s * r * 0.35, r * 0.4, r * 0.38)), "plain.white",
                            scale=(1, 0.4, 1), segs=6, rings=3, name="glint"))


def tails(b, x, y, z, mat="plain.red", size=(0.16, 0.1, 0.2)):
    for s in (-1, 1):
        b.append(geo.blob(size, (s * x, y, z), mat, p=3, segs=8, rings=4, name="tail"))


def mirrors(b, x, y, z, mat="plain.white"):
    for s in (-1, 1):
        b.append(geo.sphere(0.09, (s * x, y, z), mat, scale=(0.6, 0.9, 0.7), segs=6, rings=4, name="mirror"))


def plate(b, y, z, w=0.48):
    b.append(geo.box((w, 0.03, 0.14), (0, y, z), "plain.white", bevel=0.01, name="plate"))


# --------------------------------------------------------------------------
# Paris: 2CV-style "duck" with a canvas roll-top
# --------------------------------------------------------------------------
@model("car_paris", "vehicles", parts=CAR, dims={"y": (3.7, 4.1), "x": (1.5, 1.95)}, budget=6000)
def build_car_paris():
    """Cute 2CV: low ribbed bonnet, tall round cabin, separate bulbous front
    wings with lamps on top, rear wheel spats, cream canvas roll-top pulled
    half back (seats peek out), chevron grille."""
    L, Wd, wr, wb = 3.85, 1.56, 0.34, 2.4
    mats.set_color("tint", "#9DCBE8")
    b = []
    zb = wr * 0.85
    # main tub + cabin
    b.append(geo.blob((Wd * 0.9, L * 0.86, 0.6), (0, -0.15, zb + 0.3), "tint", p=3.2, pz=2.6, segs=16, rings=8,
                      name="tub"))
    cy = -0.35
    b.append(geo.blob((Wd * 0.86, 2.0, 0.92), (0, cy, zb + 0.62), "tint", p=2.8, pz=2.2, segs=16, rings=8,
                      name="cabin"))
    # windows: windscreen + side glass bands
    b.append(geo.blob((Wd * 0.8, 0.5, 0.42), (0, cy + 0.68, zb + 0.92), "glass", p=3, segs=14, rings=6,
                      name="screen"))
    for s in (-1, 1):
        b.append(geo.blob((0.1, 1.3, 0.36), (s * Wd * 0.405, cy - 0.05, zb + 0.9), "glass", p=3.4, segs=12, rings=5,
                          name="sidewin"))
    # bonnet: sloping ribbed nose
    hood = geo.blob((Wd * 0.72, 1.35, 0.42), (0, 1.15, zb + 0.42), "tint", p=3.0, pz=2.4, segs=16, rings=8,
                    name="hood")
    geo.rotate_about(hood, (0, 1.15, zb + 0.42), (-9, 0, 0))
    b.append(hood)
    for x in (-0.24, -0.08, 0.08, 0.24):
        rib = geo.box((0.05, 1.05, 0.04), (x, 1.2, zb + 0.64), "tint", name="rib")
        geo.rotate_about(rib, (0, 1.15, zb + 0.42), (-9, 0, 0))
        b.append(rib)
    # grille with double chevron
    b.append(geo.blob((0.62, 0.12, 0.34), (0, L / 2 - 0.12, zb + 0.32), "plain.metal", p=3, segs=12, rings=5,
                      name="grille"))
    for dz in (0.0, 0.1):
        for s in (-1, 1):
            b.append(geo.box((0.2, 0.04, 0.04), (s * 0.08, L / 2 - 0.05, zb + 0.32 + dz), "plain.gold",
                             rot=(0, s * 25, 0), name="chevron"))
    # front wings (bulbous mudguards) with lamps on top, rear spats
    for s in (-1, 1):
        b.append(geo.blob((0.42, 1.15, 0.62), (s * (Wd / 2 - 0.12), wb / 2 + 0.05, wr + 0.12), "tint", p=2.4,
                          pz=2.2, segs=12, rings=6, name="wing"))
        c = Vector((s * (Wd / 2 - 0.14), wb / 2 + 0.3, wr + 0.5))
        b.append(geo.cyl(0.05, 0.12, c - Vector((0, 0, 0.07)), "plain.metal", segs=6, name="lampstalk"))
        b.append(geo.sphere(0.15, c + Vector((0, 0.02, 0.06)), "plain.metal", scale=(1, 0.9, 1), segs=12, rings=6,
                            name="lamppod"))
        b.append(geo.sphere(0.12, c + Vector((0, 0.1, 0.06)), "lamp", scale=(1, 0.5, 1), segs=12, rings=5,
                            name="headlight"))
        b.append(geo.blob((0.36, 0.95, 0.5), (s * (Wd / 2 - 0.1), -wb / 2, wr + 0.12), "tint", p=3, pz=2.4,
                          segs=10, rings=5, name="spat"))
    # canvas roll-top: front half closed, roll, rear open showing seats
    top = zb + 1.06
    b.append(geo.blob((Wd * 0.7, 0.95, 0.12), (0, cy + 0.3, top + 0.02), "plain.canvas", p=3.6, segs=14, rings=5,
                      name="canvas"))
    b.append(geo.cyl(0.11, Wd * 0.68, (0, cy - 0.22, top + 0.08), "plain.canvas", rot=(0, 90, 0), segs=10,
                     name="roll"))
    b.append(geo.blob((Wd * 0.66, 0.8, 0.08), (0, cy - 0.68, top - 0.02), "plain.seat", p=4, segs=12, rings=4,
                      name="opening"))
    for s in (-1, 1):
        b.append(geo.blob((0.42, 0.18, 0.3), (s * 0.3, cy - 0.5, top + 0.02), "plain.red", p=3, segs=8, rings=4,
                          name="seatback"))
    # bumpers, tails, mirrors, door handles, plate
    b.append(geo.blob((Wd * 0.86, 0.14, 0.12), (0, L / 2 - 0.02, zb + 0.06), "plain.metal", p=3, segs=12, rings=4,
                      name="bumper"))
    b.append(geo.blob((Wd * 0.86, 0.14, 0.12), (0, -L / 2 + 0.04, zb + 0.06), "plain.metal", p=3, segs=12, rings=4,
                      name="rbumper"))
    tails(b, Wd * 0.3, -L / 2 + 0.2, zb + 0.42, size=(0.12, 0.1, 0.16))
    mirrors(b, Wd / 2 + 0.03, cy + 0.6, zb + 0.82, "plain.metal")
    for s in (-1, 1):
        b.append(geo.box((0.04, 0.14, 0.04), (s * Wd * 0.44, cy + 0.1, zb + 0.6), "plain.metal", name="handle"))
    plate(b, -L / 2 - 0.01, zb + 0.24, 0.42)
    body = util.part(b, "Body", (0, 0, 0))
    return [body] + wheels(Wd / 2 - 0.16, wb / 2, -wb / 2, wr, width=0.24, hub="plain.white", segs=10)


# --------------------------------------------------------------------------
# Tokyo: boxy taxi with an andon roof sign and fender mirrors
# --------------------------------------------------------------------------
@model("car_tokyo", "vehicles", parts=CAR, dims={"y": (3.7, 4.2), "x": (1.55, 2.0)}, budget=6000)
def build_car_tokyo():
    """Boxy Tokyo taxi (kei-ish proportions): squared-off soft body, tall
    glasshouse, white roof with a glowing andon sign, fender mirrors, white
    belt stripe, lace seat covers peeking through the windows."""
    L, Wd, wr, wb = 3.9, 1.62, 0.33, 2.45
    mats.set_color("tint", "#2F8F6B")
    mats.set_color("tint2", "#F2C230")
    b = []
    zb = wr * 0.75
    bh = 0.62
    body = geo.blob((Wd, L, bh), (0, 0, zb + bh / 2), "tint", p=5.5, pz=3.4, segs=22, rings=10, name="lower")
    b.append(body)
    # white belt stripe
    for s in (-1, 1):
        b.append(geo.box((0.04, L * 0.86, 0.09), (s * (Wd / 2 - 0.005), 0.0, zb + bh * 0.62), "plain.white",
                         name="stripe"))
    top = zb + bh
    cy = -0.2
    b.append(geo.blob((Wd * 0.9, 2.15, 0.62), (0, cy, top + 0.24), "glass", p=6, pz=3.4, segs=20, rings=8,
                      name="cabin"))
    b.append(geo.blob((Wd * 0.92, 2.0, 0.14), (0, cy, top + 0.56), "plain.white", p=6, pz=3, segs=20, rings=6,
                      name="roof"))
    for s in (-1, 1):   # pillars + lace seat covers
        for y in (cy + 0.95, cy + 0.05, cy - 0.95):
            b.append(geo.box((0.07, 0.1, 0.42), (s * Wd * 0.435, y, top + 0.24), "tint", name="pillar"))
        b.append(geo.box((0.32, 0.2, 0.2), (s * 0.33, cy + 0.3, top + 0.38), "plain.white", name="lace"))
    # andon roof sign (glowing), tint2 base
    b.append(geo.box((0.6, 0.2, 0.08), (0, cy + 0.35, top + 0.66), "tint2", bevel=0.03, name="andonbase"))
    b.append(geo.prism([(-0.28, 0.0), (0.28, 0.0), (0.2, 0.22), (-0.2, 0.22)], 0.16, (0, cy + 0.35, top + 0.7),
                       "lamp", plane="xz", bevel=0.03, name="andon"))
    # face: squarish lamp eyes, grille bar, bumper
    yfr = L / 2
    for s in (-1, 1):
        c = Vector((s * Wd * 0.33, yfr - 0.03, zb + bh * 0.55))
        b.append(geo.blob((0.32, 0.1, 0.24), c + Vector((0, -0.02, 0)), "plain.metal", p=4, segs=10, rings=4,
                          name="lampring"))
        b.append(geo.blob((0.25, 0.08, 0.18), c + Vector((0, 0.03, 0)), "lamp", p=4, segs=10, rings=4,
                          name="headlight"))
        # fender mirrors (classic Japanese taxi)
        m = Vector((s * (Wd / 2 - 0.15), yfr - 0.5, top + 0.02))
        b.append(geo.cyl(0.015, 0.16, m + Vector((0, 0, 0.08)), "plain.dark", segs=4, name="fmstalk"))
        b.append(geo.blob((0.06, 0.12, 0.09), m + Vector((s * 0.02, 0, 0.18)), "plain.dark", p=3, segs=6, rings=4,
                          name="fmirror"))
    b.append(geo.box((0.5, 0.06, 0.12), (0, yfr - 0.02, zb + bh * 0.52), "plain.metal", bevel=0.03, name="grille"))
    b.append(geo.blob((Wd * 0.96, 0.18, 0.16), (0, yfr - 0.05, zb + 0.04), "plain.metal", p=4, segs=12, rings=4,
                      name="bumper"))
    b.append(geo.blob((Wd * 0.96, 0.18, 0.16), (0, -yfr + 0.05, zb + 0.04), "plain.metal", p=4, segs=12, rings=4,
                      name="rbumper"))
    tails(b, Wd * 0.36, -yfr + 0.06, zb + bh * 0.58, size=(0.22, 0.08, 0.2))
    for s in (-1, 1):
        b.append(geo.box((0.04, 0.4, 0.14), (s * (Wd / 2 + 0.005), 0.25, zb + bh * 0.38), "tint2", name="doorsign"))
    plate(b, -yfr - 0.03, zb + 0.3, 0.42)
    body = util.part(b, "Body", (0, 0, 0))
    return [body] + wheels(Wd / 2 - 0.17, wb / 2, -wb / 2, wr, width=0.26)


# --------------------------------------------------------------------------
# Barcelona: black-and-yellow taxi
# --------------------------------------------------------------------------
@model("car_bcn", "vehicles", parts=CAR, dims={"y": (4.1, 4.6), "x": (1.7, 2.1)}, budget=6000)
def build_car_bcn():
    """Barcelona taxi: rounded black saloon (`tint`, default black) with yellow
    doors (`tint2`, default taxi yellow), green roof light (`lamp.green`) on
    the taxi sign, round eyes and a chrome smile."""
    L, Wd, wr, wb = 4.3, 1.76, 0.36, 2.6
    mats.set_color("tint", "#2A2730")
    mats.set_color("tint2", "#F7C832")
    mats.get("lamp.green", "#59D97A")
    b = []
    zb = wr * 0.72
    bh = 0.66
    body = geo.blob((Wd, L, bh), (0, 0, zb + bh / 2), "tint", p=3.6, pz=2.6, segs=24, rings=12, name="lower")
    # yellow doors: paint the side faces between the wheel arches
    V._paint_faces(body, "tint2", lambda c, n: abs(n.x) > 0.45 and -0.85 < c.y < 0.95 and c.z > zb + 0.06)
    b.append(body)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.append(geo.blob((0.4, wr * 2.5, 0.48), (sx * (Wd / 2 - 0.16), sy * wb / 2, zb + 0.24), "tint", p=2.6,
                              segs=10, rings=5, name="fenderbulge"))
    top = zb + bh * 0.86
    cy = -0.2
    b.append(geo.blob((Wd * 0.84, 2.3, 0.6), (0, cy, top + 0.22), "glass", p=3.4, segs=20, rings=10, name="cabin"))
    roof = geo.blob((Wd * 0.86, 2.0, 0.18), (0, cy - 0.04, top + 0.52), "tint", p=3.6, pz=2.4, segs=20, rings=8,
                    name="roof")
    b.append(roof)
    for s in (-1, 1):
        b.append(geo.box((0.07, 0.12, 0.5), (s * Wd * 0.405, cy + 0.05, top + 0.24), "tint", bevel=0.03,
                         name="pillar"))
        b.append(geo.box((0.03, 0.9, 0.1), (s * (Wd / 2 + 0.02), 0.05, zb + bh * 0.45), "plain.black",
                         name="doorline"))
    # roof taxi sign + green light
    b.append(geo.box((0.7, 0.24, 0.16), (0, cy + 0.45, top + 0.66), "plain.white", bevel=0.05, seg=1, name="taxisign"))
    b.append(geo.box((0.5, 0.26, 0.08), (0, cy + 0.45, top + 0.66), "plain.black", name="taxitext"))
    b.append(geo.sphere(0.09, (0.26, cy + 0.45, top + 0.8), "lamp.green", segs=8, rings=4, name="greenlight"))
    # face
    eyes(b, Wd * 0.3, L / 2 - 0.12, zb + bh * 0.62, r=0.15, tilt=18)
    V._smile_bumper(b, Wd, L / 2, zb, smile_z=zb + bh * 0.3, smile_y=L / 2 - 0.08)
    b.append(geo.blob((Wd * 0.9, 0.2, 0.16), (0, -L / 2 + 0.02, zb + 0.08), "plain.metal", p=3, segs=12, rings=4,
                      name="rbumper"))
    tails(b, Wd * 0.3, -L / 2 + 0.16, zb + bh * 0.6)
    mirrors(b, Wd / 2 + 0.05, L * 0.14, top + 0.12, "plain.black")
    plate(b, -L / 2 - 0.04, zb + 0.3)
    body = util.part(b, "Body", (0, 0, 0))
    return [body] + wheels(Wd / 2 - 0.2, wb / 2, -wb / 2, wr, width=0.3)


# --------------------------------------------------------------------------
# London: black cab
# --------------------------------------------------------------------------
@model("car_london", "vehicles", parts=CAR, dims={"y": (4.2, 4.7), "x": (1.7, 2.1)}, budget=6000)
def build_car_london():
    """London black cab (FX4-ish): tall rounded body (`tint`, default black;
    the game passes black), bulbous front wings, big round eyes either side of
    a tall chrome grille, upright glasshouse, glowing yellow TAXI sign."""
    L, Wd, wr, wb = 4.45, 1.74, 0.36, 2.85
    mats.set_color("tint", "#2A2730")
    b = []
    zb = wr * 0.8
    bh = 0.7
    b.append(geo.blob((Wd * 0.94, L * 0.96, bh), (0, -0.05, zb + bh / 2), "tint", p=3.4, pz=2.6, segs=18, rings=9,
                      name="lower"))
    for s in (-1, 1):   # front wings + rear wings
        b.append(geo.blob((0.48, 1.35, 0.7), (s * (Wd / 2 - 0.2), wb / 2 + 0.1, zb + 0.28), "tint", p=2.6, pz=2.4,
                          segs=14, rings=8, name="wing"))
        b.append(geo.blob((0.44, 1.1, 0.64), (s * (Wd / 2 - 0.18), -wb / 2 - 0.05, zb + 0.28), "tint", p=2.8,
                          segs=12, rings=6, name="rwing"))
        b.append(geo.box((0.035, 0.12, 0.05), (s * Wd * 0.47, -0.1, zb + bh * 0.72), "plain.metal", name="handle"))
    top = zb + bh * 0.9
    cy = -0.35
    b.append(geo.blob((Wd * 0.86, 2.3, 0.82), (0, cy, top + 0.3), "glass", p=4.2, pz=3, segs=16, rings=8,
                      name="cabin"))
    b.append(geo.blob((Wd * 0.88, 2.2, 0.2), (0, cy - 0.03, top + 0.7), "tint", p=4, pz=2.4, segs=16, rings=6,
                      name="roof"))
    for s in (-1, 1):
        for y in (cy + 1.0, cy + 0.05, cy - 1.0):
            b.append(geo.box((0.07, 0.12, 0.7), (s * Wd * 0.425, y, top + 0.33), "tint", bevel=0.03,
                             name="pillar"))
    # TAXI sign
    b.append(geo.box((0.5, 0.2, 0.16), (0, cy + 0.95, top + 0.86), "lamp", bevel=0.05, seg=1, name="taxisign"))
    b.append(geo.box((0.32, 0.22, 0.06), (0, cy + 0.95, top + 0.86), "plain.black", name="taxitext"))
    # face: tall chrome grille + big round eyes on the wings, chrome bumpers
    yf = L / 2
    b.append(geo.blob((0.5, 0.14, 0.46), (0, yf - 0.1, zb + 0.42), "plain.metal", p=3.4, segs=12, rings=6,
                      name="grille"))
    for k in range(4):
        b.append(geo.box((0.03, 0.04, 0.34), (-0.12 + k * 0.08, yf - 0.02, zb + 0.42), "plain.dark", name="slat"))
    eyes(b, Wd * 0.33, yf - 0.06, zb + 0.5, r=0.16, tilt=6)
    b.append(geo.blob((Wd * 0.94, 0.18, 0.14), (0, yf + 0.03, zb + 0.04), "plain.metal", p=3, segs=12, rings=4,
                      name="bumper"))
    b.append(geo.blob((Wd * 0.94, 0.18, 0.14), (0, -yf + 0.04, zb + 0.06), "plain.metal", p=3, segs=12, rings=4,
                      name="rbumper"))
    tails(b, Wd * 0.34, -yf + 0.16, zb + 0.42, size=(0.12, 0.1, 0.22))
    mirrors(b, Wd / 2 + 0.06, yf - 0.85, zb + 0.72, "plain.metal")
    plate(b, -yf - 0.02, zb + 0.24, 0.5)
    body = util.part(b, "Body", (0, 0, 0))
    return [body] + wheels(Wd / 2 - 0.2, wb / 2, -wb / 2, wr, width=0.28, hub="plain.metal")


# --------------------------------------------------------------------------
# London: red double-decker (Routemaster-ish)
# --------------------------------------------------------------------------
BUS_L, BUS_W = 8.5, 2.5
BUS_YF, BUS_YR, BUS_R = 2.95, -2.35, 0.5


@model("bus_london", "vehicles", parts=CAR, dims={"y": (8.2, 8.8), "x": (2.4, 2.75), "z": (4.0, 4.5)},
       budget=8000)
def build_bus_london():
    """Red Routemaster-style double-decker ~8.5 m: soft red body (`tint`,
    default red), cream band between the decks, two rows of windows, a
    rounded front with a projecting bonnet, round eyes and a chrome grille,
    glowing destination blind, open rear platform with a pole."""
    L, Wd = BUS_L, BUS_W
    mats.set_color("tint", "#D9322B")
    b = []
    zb = 0.42
    z1 = 2.3                 # deck split
    H = 4.3
    # lower + upper deck shells (soft boxes), cream band
    b.append(geo.blob((Wd, L - 0.6, z1 - zb + 0.1), (0, -0.25, zb + (z1 - zb) / 2), "tint", p=6, pz=4, segs=24,
                      rings=10, name="lowerdeck"))
    b.append(geo.blob((Wd - 0.04, L - 0.5, H - z1 + 0.12), (0, -0.2, z1 + (H - z1) / 2 - 0.04), "tint", p=6, pz=3.2,
                      segs=24, rings=10, name="upperdeck"))
    b.append(geo.box((Wd + 0.04, L - 0.7, 0.18), (0, -0.25, z1), "plain.cream", bevel=0.06, seg=1, name="band"))
    # windows: lower + upper rows on both sides, front upper windscreen
    for s in (-1, 1):
        for i in range(5):
            y = 2.0 - i * 1.15
            b.append(geo.box((0.06, 0.95, 0.72), (s * (Wd / 2 + 0.005), y, 1.62), "glass", bevel=0.06, seg=1,
                             name="lwin"))
        for i in range(6):
            y = 2.75 - i * 1.17
            b.append(geo.box((0.06, 0.95, 0.7), (s * (Wd / 2 - 0.01), y, 3.32), "glass", bevel=0.06, seg=1,
                             name="uwin"))
    for s in (-1, 1):
        b.append(geo.box((0.95, 0.06, 0.72), (s * 0.55, L / 2 - 0.42, 3.32), "glass", bevel=0.06, seg=1,
                         name="fwin"))
        b.append(geo.box((0.95, 0.06, 0.7), (s * 0.55, -L / 2 + 0.07, 3.32), "glass", bevel=0.06, seg=1,
                         name="bwin"))
    # destination blind (front, glowing) + route number box
    b.append(geo.box((1.4, 0.08, 0.3), (0, L / 2 - 0.39, 2.68), "plain.black", bevel=0.04, name="destframe"))
    b.append(geo.box((1.2, 0.06, 0.2), (0, L / 2 - 0.35, 2.68), "lamp", name="dest"))
    # cab + bonnet at the front (driver's cab on the right, bonnet in the middle)
    b.append(geo.box((0.9, 0.08, 0.7), (0.6, L / 2 - 0.68, 1.65), "glass", bevel=0.06, seg=1, name="cabwin"))
    b.append(geo.blob((1.25, 0.9, 0.95), (0, L / 2 - 0.45, zb + 0.55), "tint", p=3.4, segs=14, rings=8,
                      name="bonnet"))
    b.append(geo.blob((0.62, 0.14, 0.62), (0, L / 2 + 0.0, zb + 0.55), "plain.metal", p=3.4, segs=12, rings=6,
                      name="grille"))
    for k in range(5):
        b.append(geo.box((0.4, 0.04, 0.04), (0, L / 2 + 0.07, zb + 0.35 + k * 0.1), "plain.dark", name="slat"))
    for s in (-1, 1):   # front wings with the eyes on them
        b.append(geo.blob((0.62, 1.1, 0.8), (s * (Wd / 2 - 0.3), BUS_YF + 0.1, zb + 0.32), "tint", p=2.6, pz=2.4,
                          segs=12, rings=8, name="wing"))
    eyes(b, Wd / 2 - 0.3, BUS_YF + 0.66, zb + 0.55, r=0.17, tilt=4)
    b.append(geo.blob((1.5, 0.22, 0.2), (0, L / 2 - 0.02, zb + 0.06), "plain.metal", p=3.4, segs=12, rings=4,
                      name="bumper"))
    b.append(geo.blob((Wd * 0.9, 0.2, 0.2), (0, -L / 2 + 0.2, zb + 0.08), "plain.dark", p=3.4, segs=12, rings=4,
                      name="rbumper"))
    # open rear platform (left side) with a pole + step, tail lights
    b.append(geo.box((1.1, 0.95, 0.12), (-Wd / 2 + 0.6, -L / 2 + 0.55, zb + 0.12), "plain.stone", bevel=0.04,
                     name="platform"))
    b.append(geo.box((0.05, 0.9, 1.6), (-Wd / 2 + 0.04, -L / 2 + 0.6, 1.4), "plain.seat", name="doorway"))
    b.append(geo.cyl(0.035, z1 - zb - 0.2, (-Wd / 2 + 0.14, -L / 2 + 0.25, (z1 + zb) / 2 + 0.05), "plain.yellow",
                     segs=6, name="pole"))
    tails(b, Wd / 2 - 0.2, -L / 2 + 0.06, 0.95, size=(0.16, 0.1, 0.22))
    # roof: soft vent + a little route plate on the side
    b.append(geo.blob((1.0, 1.2, 0.12), (0, -0.6, H - 0.02), "tint", p=4, segs=12, rings=4, name="vent"))
    for s in (-1, 1):
        b.append(geo.box((0.04, 1.6, 0.26), (s * (Wd / 2 + 0.01), -0.3, 2.66), "plain.cream", name="adpanel"))
        b.append(geo.box((0.05, 0.9, 0.1), (s * (Wd / 2 + 0.02), -0.3, 2.66), "plain.blue", name="adtext"))
        b.append(geo.sphere(0.1, (s * (Wd / 2 + 0.06), BUS_YF + 0.25, 1.95), "plain.black", scale=(0.6, 0.9, 0.8),
                            segs=6, rings=4, name="mirror"))
    plate(b, -L / 2 + 0.0, zb + 0.3, 0.5)
    body = util.part(b, "Body", (0, 0, 0))
    return [body] + wheels(Wd / 2 - 0.3, BUS_YF, BUS_YR, BUS_R, width=0.36, hub="plain.metal", segs=14)


# --------------------------------------------------------------------------
# Berlin: Trabant
# --------------------------------------------------------------------------
@model("car_berlin", "vehicles", parts=CAR, dims={"y": (3.45, 3.8), "x": (1.5, 1.95)}, budget=6000)
def build_car_berlin():
    """Cute Trabant: small boxy-soft body with little tail fins, white roof,
    wide front panel with round eyes and a slot grille, chrome bumpers, a
    white side flash."""
    L, Wd, wr, wb = 3.56, 1.54, 0.32, 2.05
    mats.set_color("tint", "#8FC9D9")
    b = []
    zb = wr * 0.8
    bh = 0.6
    b.append(geo.blob((Wd, L, bh), (0, 0, zb + bh / 2), "tint", p=4.6, pz=3.0, segs=22, rings=10, name="lower"))
    for s in (-1, 1):   # tail fins + white side flash
        b.append(geo.blob((0.16, 0.8, 0.22), (s * (Wd / 2 - 0.1), -L / 2 + 0.45, zb + bh - 0.02), "tint", p=3,
                          segs=8, rings=5, name="fin"))
        b.append(geo.box((0.03, L * 0.7, 0.07), (s * (Wd / 2 + 0.0), 0.05, zb + bh * 0.6), "plain.white",
                         name="flash"))
    top = zb + bh * 0.9
    cy = -0.25
    b.append(geo.blob((Wd * 0.86, 1.75, 0.56), (0, cy, top + 0.2), "glass", p=4.2, pz=3, segs=20, rings=8,
                      name="cabin"))
    b.append(geo.blob((Wd * 0.9, 1.7, 0.14), (0, cy - 0.02, top + 0.5), "plain.white", p=4.4, pz=2.6, segs=20,
                      rings=6, name="roof"))
    for s in (-1, 1):
        b.append(geo.box((0.06, 0.1, 0.46), (s * Wd * 0.41, cy + 0.1, top + 0.22), "plain.white", name="pillar"))
    # face: wide light panel, round eyes, slot grille, bumper + rear
    yf = L / 2
    b.append(geo.blob((Wd * 0.88, 0.1, 0.3), (0, yf - 0.02, zb + bh * 0.55), "plain.white", p=5, segs=12, rings=4,
                      name="panel"))
    eyes(b, Wd * 0.32, yf + 0.0, zb + bh * 0.55, r=0.13, tilt=4)
    b.append(geo.box((0.42, 0.04, 0.06), (0, yf + 0.04, zb + bh * 0.55), "plain.dark", name="slot"))
    b.append(geo.blob((Wd * 0.9, 0.14, 0.12), (0, yf + 0.02, zb + 0.06), "plain.metal", p=3, segs=12, rings=4,
                      name="bumper"))
    b.append(geo.blob((Wd * 0.9, 0.14, 0.12), (0, -yf, zb + 0.06), "plain.metal", p=3, segs=12, rings=4,
                      name="rbumper"))
    tails(b, Wd * 0.34, -yf + 0.06, zb + bh * 0.6, size=(0.14, 0.08, 0.14))
    mirrors(b, Wd / 2 + 0.05, cy + 0.7, top + 0.12, "plain.metal")
    plate(b, -yf - 0.05, zb + 0.28, 0.4)
    body = util.part(b, "Body", (0, 0, 0))
    return [body] + wheels(Wd / 2 - 0.17, wb / 2, -wb / 2, wr, width=0.24)

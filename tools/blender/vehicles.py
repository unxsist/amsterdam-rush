"""Vehicles: scooter, cyclist, cars, tram, boats."""
import math

from mathutils import Vector

from lib import brand, geo, mats, spec, util
from lib.registry import model
import characters as ch


# --------------------------------------------------------------------------
# shared wheel
# --------------------------------------------------------------------------
def wheel(center, R, width, hub="plain.white", tyre="plain.rubber", segs=14, hub_r=0.58, name="Wheel",
          spokes=False, cap="plain.metal", lugs=0, rsegs=7):
    """Fat toy wheel spinning around X: chunky balloon tyre + domed hubcaps on
    both sides (+ optional lug bumps). Returns parts (world space)."""
    c = Vector(center)
    tube = width / 2
    p = [geo.torus(R - tube, tube, c, tyre, rot=(0, 90, 0), segs=segs, rsegs=rsegs,
                   rscale=(1.0, 1.0), name="tyre")]
    p.append(geo.cyl(R * hub_r, width * 0.8, c, hub, rot=(0, 90, 0), segs=12, bevel=width * 0.1, name="hub"))
    for s in (-1, 1):
        # domed cap
        p.append(geo.sphere(R * 0.36, c + Vector((s * width * 0.4, 0, 0)), cap, scale=(0.42, 1.0, 1.0),
                            segs=10 if rsegs > 6 else 8, rings=5 if rsegs > 6 else 4, name="cap"))
        for i in range(lugs):
            a = math.tau * i / lugs
            p.append(geo.sphere(R * 0.06, c + Vector((s * width * 0.42, math.cos(a) * R * 0.44,
                                                      math.sin(a) * R * 0.44)), cap, segs=5, rings=3, name="lug"))
    return p


# --------------------------------------------------------------------------
# Scooter: chonky toy hero
# --------------------------------------------------------------------------
def _paint_faces(o, mat, pred):
    """Give faces whose (centre, normal) satisfy pred a second material (clean
    paint bands that follow the surface, no z-fighting decals)."""
    me = o.data
    me.materials.append(mats.get(mat))
    idx = len(me.materials) - 1
    for p in me.polygons:
        if pred(p.center, p.normal):
            p.material_index = idx
    return o


def fat_wheel(center, R, width, segs=18):
    """Big fat toy wheel spinning around X: one balloon tyre + a domed hub."""
    c = Vector(center)
    tube = width / 2
    return [geo.torus(R - tube, tube, c, "plain.rubber", rot=(0, 90, 0), segs=segs, rsegs=8, name="tyre"),
            geo.sphere(R * 0.56, c, "plain.cream", scale=(width * 0.95 / R, 1.0, 1.0), segs=12, rings=6,
                       name="hub")]


@model("scooter", "vehicles", parts=["Body", "Handlebar", "WheelFront", "WheelRear", "Box",
                                     "HeadlightSocket", "SeatSocket"],
       dims={"y": (1.9, 2.15)}, budget=5000)
def build_scooter():
    """Short, stubby toy scooter: fat round paint (`tint`) body over a navy lower
    half with one clean white stripe, big fat wheels, one big round headlight,
    cream seat, short windscreen and a fat rounded delivery box with the white
    house mark. Few, big, soft shapes."""
    mats.set_color("tint", "#7C4DDB")      # the house colour by default (game sets the paint)
    mats.set_color("plain.seat", "#F1E3C6")  # cream seat (garage recolours it)
    NAVY = "plain.navy"
    wf, wr = Vector(spec.WHEEL_FRONT), Vector(spec.WHEEL_REAR)
    R = spec.WHEEL_R
    fz = spec.FLOOR_Z
    b = []

    # --- navy floorboard between the fat rear body and the leg shield
    b.append(geo.blob((0.5, 0.78, 0.21), (0, 0.04, fz - 0.095), NAVY, p=3.2, segs=14, rings=6, name="floor"))

    # --- fat round rear body: paint on top, navy lower half, one white stripe between
    cy, cl = -0.62, 1.0
    rear = geo.blob((0.7, cl, 0.44), (0, cy, 0.53), "tint", p=2.6, segs=18, rings=12, name="body")

    def slope(v):  # the front of the body sweeps down into the floorboard
        t = max(0.0, (v.y + 0.42) / 0.3)
        if v.z > fz:
            v.z -= (v.z - fz) * min(1.0, t) * 0.7
        return v
    geo.deform(rear, slope)
    z_navy, z_stripe = 0.48, 0.54
    geo.cut(rear, "z", (z_navy, z_stripe))
    _paint_faces(rear, NAVY, lambda c, n: c.z < z_navy)
    _paint_faces(rear, "plain.white", lambda c, n: z_navy < c.z < z_stripe)
    b.append(rear)
    b.append(geo.blob((0.2, 0.08, 0.1), (0, cy - cl / 2 + 0.01, 0.6), "plain.red", p=2.6, segs=10, rings=5,
                      name="tail"))

    # --- chunky cream seat (rider sits at SeatSocket)
    sy, sz = spec.SEAT[1], spec.SEAT[2]
    b.append(geo.blob((0.44, 0.5, 0.15), (0, sy - 0.02, sz - 0.04), "plain.seat", p=3.0, segs=14, rings=7,
                      name="seat"))

    # --- fat raked leg shield (paint) with the big round headlight
    RAKE = 12
    shield = geo.blob((0.6, 0.25, 0.62), (0, 0.43, 0.75), "tint", p=3.0, pz=2.6, segs=16, rings=10,
                      rot=(-RAKE, 0, 0), name="shield")
    geo.deform(shield, lambda v: Vector((v.x * (1.0 - 0.22 * max(0.0, (v.z - 0.6) / 0.45)), v.y, v.z)))
    b.append(shield)
    hl = Vector(spec.HEADLIGHT)
    b.append(geo.sphere(0.155, hl, "lamp", scale=(1.0, 0.42, 1.0), rot=(-RAKE, 0, 0), segs=16, rings=8,
                        name="headlight"))
    b.append(geo.sphere(0.04, hl + Vector((-0.06, 0.06, 0.06)), "plain.mark", scale=(1.0, 0.4, 0.75),
                        rot=(-RAKE, 0, 20), segs=6, rings=4, name="glint"))

    # --- fat navy front fender hugging the wheel
    b.append(geo.blob((0.36, 0.6, 0.26), (wf.x, wf.y, wf.z + 0.2), NAVY, p=2.4, segs=14, rings=8,
                      name="fender"))
    body = util.part(b, "Body", (0, 0, 0))

    # --- handlebar (pivot on the steering axis): fat paint headset, navy grips, short windscreen
    hp = Vector(spec.HANDLEBAR_PIVOT)
    g = Vector(spec.GRIP)
    h = [geo.cyl(0.06, 0.24, hp + Vector((0, 0, -0.06)), "plain.metal", segs=10, name="column"),
         geo.blob((0.46, 0.3, 0.17), (0, g.y + 0.1, g.z - 0.01), "tint", p=2.6, segs=16, rings=8,
                  name="headset")]
    for s in (-1, 1):
        h.append(geo.capsule(0.055, 0.17, (s * g.x, g.y, g.z), NAVY, rot=(0, 90, 0), segs=10, rings=5,
                             name="grip"))
    h.append(geo.blob((0.4, 0.035, 0.2), (0, g.y + 0.2, g.z + 0.15), "glass", p=3.0, segs=12, rings=6,
                      rot=(22, 0, 0), name="windshield"))
    handle = util.part(h, "Handlebar", hp)

    wfront = util.part(fat_wheel(wf, R, 0.26), "WheelFront", wf)
    wrear = util.part(fat_wheel(wr, R, 0.28), "WheelRear", wr)

    # --- delivery box: fat rounded cube (brand) with the white house mark on the back and sides
    bo = Vector(spec.BOX_ORIGIN)
    bs = spec.BOX_SIZE
    x = [geo.box(bs, bo + Vector((0, 0, bs[2] / 2)), "brand", bevel=0.11, seg=3, name="box")]
    for s in (-1, 1):
        x += brand.mark_on(bo + Vector((s * (bs[0] / 2 - 0.004), 0.0, 0.08)), "+x" if s > 0 else "-x", size=0.3,
                           depth=0.022)
    x += brand.mark_on(bo + Vector((0, -(bs[1] / 2 - 0.004), 0.08)), "-y", size=0.3, depth=0.022)
    box_o = util.part(x, "Box", bo)

    hs = util.empty("HeadlightSocket", hl + Vector((0, 0.10, 0)))
    ss = util.empty("SeatSocket", Vector(spec.SEAT))
    return [body, handle, wfront, wrear, box_o, hs, ss]


# --------------------------------------------------------------------------
# Cyclist (Dutch upright bike + rider)
# --------------------------------------------------------------------------
@model("cyclist", "vehicles", parts=["Frame", "WheelFront", "WheelRear", "Rider", "LegL", "LegR"],
       dims={"y": (1.6, 2.0), "z": (1.8, 2.25)}, budget=4500)
def build_cyclist():
    import props
    mats.set_color("tint", "#7EC8E3")
    mats.set_color("tint2", "#2C3E66")
    mats.set_color("hair", "#E3B04B")
    f, w1, w2 = props.bike_parts("tint2", rider=True)
    # front basket with a baguette + flowers poking out (reads from above)
    bc = Vector((0, 0.56, 0.98))
    f.append(geo.box((0.36, 0.3, 0.2), bc, "plain.wood", bevel=0.03, seg=1, name="basket"))
    f.append(geo.box((0.38, 0.32, 0.04), bc + Vector((0, 0, 0.1)), "plain.wooddark", bevel=0.015, name="rim"))
    f.append(geo.capsule(0.045, 0.42, bc + Vector((-0.06, 0.0, 0.16)), "plain.gold", rot=(70, 0, 15), segs=6,
                         rings=4, name="baguette"))
    for i, (dx, dy) in enumerate(((0.08, 0.06), (0.12, -0.05), (0.03, -0.08))):
        f.append(geo.sphere(0.06, bc + Vector((dx, dy, 0.16)), ("plain.red", "plain.pink", "plain.yellow")[i],
                            segs=6, rings=4, name="flower"))
    f.append(geo.sphere(0.09, bc + Vector((0.09, 0.0, 0.11)), "leaf", segs=6, rings=4, name="greens"))
    frame = util.part(f, "Frame", (0, 0, 0))
    wf = util.part(w1, "WheelFront", spec.BIKE_WHEEL_FRONT)
    wr = util.part(w2, "WheelRear", spec.BIKE_WHEEL_REAR)

    saddle = Vector(spec.BIKE_SADDLE) + Vector((0, 0.0, 0.06))
    r = [ch.bean_torso(saddle + Vector((0, 0.0, -0.04)), 0.42, 0.42, 0.32, "tint", "plain.navy")]
    # scarf flapping behind (fun silhouette from above)
    r.append(geo.torus(0.12, 0.04, saddle + Vector((0, 0.02, 0.37)), "plain.red", segs=10, rsegs=4, name="scarf"))
    r.append(geo.blob((0.1, 0.3, 0.05), saddle + Vector((0.05, -0.22, 0.33)), "plain.red", p=3, rot=(-25, 0, 10),
                      segs=8, rings=4, name="scarftail"))
    neck = saddle + Vector((0, 0.03, 0.40))
    hp, c = ch.head(neck, 0.28, hair="bun")
    r += hp
    g = Vector(spec.BIKE_GRIP)
    for s in (-1, 1):
        sh = saddle + Vector((s * 0.19, 0.04, 0.31))
        hand = Vector((s * g.x, g.y, g.z))
        el = sh.lerp(hand, 0.5) + Vector((s * 0.05, 0, -0.08))
        r += ch.arm(sh, hand, 0.062, "tint", elbow=el)
    rider = util.part(r, "Rider", saddle)

    legs = []
    bb = Vector(spec.BIKE_CRANK)
    for s, nm in ((-1, "LegL"), (1, "LegR")):
        hip = saddle + Vector((s * 0.1, 0.05, 0.04))
        foot = Vector((s * 0.13, bb.y + 0.06, bb.z + 0.02))
        knee = hip.lerp(foot, 0.5) + Vector((0, 0.17, 0.04))
        lg = [geo.limb(hip, knee, 0.08, "plain.navy", r1=0.07, name="thigh"),
              geo.limb(knee, foot, 0.07, "plain.navy", r1=0.06, name="shin")]
        lg += ch.shoe(foot + Vector((0, 0.0, -0.02)), 0.075, "plain.dark")
        legs.append(util.part(lg, nm, hip))
    return [frame, wf, wr, rider] + legs


# --------------------------------------------------------------------------
# Cars: round toy cars with headlight "faces"
# --------------------------------------------------------------------------
def _face_lights(b, Wd, yfront, z, r=0.15, sep=0.33, tilt=0.0):
    """Two big round headlamps with chrome rims + a little lid: the car's eyes."""
    for s in (-1, 1):
        c = Vector((s * Wd * sep, yfront, z))
        b.append(geo.cyl(r * 1.22, 0.1, c + Vector((0, -0.03, 0)), "plain.metal", rot=(90 - tilt, 0, 0), segs=14,
                         bevel=0.025, name="lampring"))
        b.append(geo.sphere(r, c + Vector((0, 0.02, 0)), "lamp", rot=(-tilt, 0, 0), scale=(1, 0.45, 1), segs=12,
                            rings=5, name="headlight"))
        b.append(geo.sphere(r * 0.3, c + Vector((r * 0.35 * s * -1, r * 0.4, r * 0.38)), "plain.white",
                            scale=(1, 0.4, 1), segs=6, rings=3, name="glint"))


def _smile_bumper(b, Wd, yfront, z, mat="plain.metal", smile_z=None, smile_y=None):
    """Chunky rounded bumper bar + a little chrome smile (grille) above it."""
    b.append(geo.blob((Wd * 0.8, 0.22, 0.17), (0, yfront - 0.12, z + 0.08), mat, p=3.2, segs=14, rings=5,
                      name="bumper"))
    if smile_z is not None:
        sm = geo.torus(0.2, 0.035, (0, 0, 0), "plain.dark", segs=8, rsegs=4,
                       arc=(math.radians(205), math.radians(335)), name="smile")
        sm.data.transform(geo.to_matrix((0, smile_y if smile_y is not None else yfront, smile_z + 0.12), (90, 0, 0)))
        b.append(sm)


def _car_wheels(Wd, wheelbase, wheel_r, width=0.3, inset=0.16):
    out = []
    for nm, sx, sy in (("Wheel_FL", -1, 1), ("Wheel_FR", 1, 1), ("Wheel_RL", -1, -1), ("Wheel_RR", 1, -1)):
        c = Vector((sx * (Wd / 2 - inset), sy * wheelbase / 2, wheel_r))
        out.append(util.part(wheel(c, wheel_r, width, hub="plain.white", segs=12, hub_r=0.62, rsegs=6), nm, c))
    return out


@model("car_hatch", "vehicles", parts=["Body", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"],
       dims={"y": (3.5, 3.8)}, budget=6000)
def build_car_hatch():
    """Bubbly Fiat-500-ish hatch: tint body, white roof (reads from above), big round eyes."""
    L, Wd, H, wr, wb = 3.6, 1.72, 1.55, 0.36, 2.25
    mats.set_color("tint", "#F7D154")
    b = []
    zb = wr * 0.7
    bh = 0.72
    body = geo.blob((Wd, L, bh), (0, 0, zb + bh / 2), "tint", p=3.4, pz=2.6, segs=20, rings=10, name="lower")
    b.append(body)
    # fender bulges over the wheels
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.append(geo.blob((0.42, wr * 2.5, 0.5), (sx * (Wd / 2 - 0.16), sy * wb / 2, zb + 0.28), "tint", p=2.6,
                              segs=10, rings=5, name="fenderbulge"))
    top = zb + bh * 0.88
    # glass cabin + white roof cap
    cy = -0.12
    b.append(geo.blob((Wd * 0.84, L * 0.56, 0.62), (0, cy, top + 0.22), "glass", p=3.2, segs=20, rings=10,
                      name="cabin"))
    b.append(geo.blob((Wd * 0.86, L * 0.5, 0.2), (0, cy - 0.04, top + 0.53), "plain.white", p=3.6, pz=2.4, segs=20,
                      rings=8, name="roof"))
    # roof pillars (body colour) between the windows
    for s in (-1, 1):
        b.append(geo.box((0.07, 0.12, 0.5), (s * Wd * 0.405, cy + 0.1, top + 0.24), "tint", bevel=0.03,
                         name="pillar"))
    # canvas sunroof + little roof rack bars
    b.append(geo.blob((Wd * 0.5, L * 0.26, 0.05), (0, cy + 0.0, top + 0.63), "plain.canvas", p=4, segs=12, rings=4,
                      name="sunroof"))
    # face: round eyes, smile bumper, tiny badge
    _face_lights(b, Wd, L / 2 - 0.12, zb + bh * 0.62, r=0.15, sep=0.3, tilt=20)
    _smile_bumper(b, Wd, L / 2, zb + 0.0, smile_z=zb + bh * 0.3, smile_y=L / 2 - 0.08)
    b.append(geo.sphere(0.06, (0, L / 2 - 0.02, zb + bh * 0.5), "plain.metal", scale=(1, 0.4, 1), segs=8, rings=4,
                        name="badge"))
    # rear: bumper, tail lights, plate
    rb = geo.blob((Wd * 0.9, 0.2, 0.16), (0, -L / 2 + 0.02, zb + 0.08), "plain.metal", p=3, segs=12, rings=4,
                  name="rbumper")
    b.append(rb)
    for s in (-1, 1):
        b.append(geo.blob((0.16, 0.1, 0.2), (s * Wd * 0.28, -L / 2 + 0.16, zb + bh * 0.62), "plain.red", p=3,
                          segs=8, rings=4, name="tail"))
        b.append(geo.sphere(0.09, (s * (Wd / 2 + 0.05), L * 0.14, top + 0.12), "plain.white",
                            scale=(0.6, 0.9, 0.7), segs=6, rings=4, name="mirror"))
        b.append(geo.box((0.04, 0.16, 0.05), (s * Wd * 0.49, -L * 0.04, zb + bh * 0.7), "plain.metal",
                         bevel=0.015, name="handle"))
    b.append(geo.box((0.48, 0.03, 0.14), (0, -L / 2 - 0.04, zb + 0.3), "plain.white", bevel=0.01, name="plate"))
    o = util.part(b, "Body", (0, 0, 0))
    return [o] + _car_wheels(Wd, wb, wr, width=0.3, inset=0.2)


@model("car_van", "vehicles", parts=["Body", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"],
       dims={"y": (4.5, 4.8)}, budget=6000)
def build_car_van():
    """VW-bus style camper: tint lower half, white upper half with the V front,
    split windscreen, round eyes and luggage on the roof rack."""
    L, Wd, H, wr, wb = 4.6, 1.9, 2.2, 0.38, 2.9
    mats.set_color("tint", "#4ECDC4")
    b = []
    zb = wr * 0.65
    hb = H - zb - 0.22
    split = zb + hb * 0.48
    body = geo.blob((Wd, L, hb), (0, 0, zb + hb / 2), "tint", p=4.2, pz=3.4, segs=24, rings=14, name="body")
    # upper half white: recolour faces above the belt line
    me = body.data
    mats.get("plain.white")
    me.materials.append(mats.get("plain.white"))
    for poly in me.polygons:
        if poly.center.z > split:
            poly.material_index = 1
    b.append(body)
    # the iconic V on the front
    v = geo.prism([(-0.62, 0.0), (0.0, -0.5), (0.62, 0.0), (0.5, 0.06), (0.0, -0.36), (-0.5, 0.06)], 0.06,
                  (0, L / 2 - 0.03, split + 0.02), "plain.white", plane="xz", name="vee")
    v.data.transform(geo.to_matrix((0, 0, 0)))
    b.append(v)
    # split windscreen + side window band
    for s in (-1, 1):
        b.append(geo.box((Wd * 0.38, 0.1, 0.5), (s * Wd * 0.21, L / 2 - 0.05, split + 0.42), "glass",
                         bevel=0.08, name="screen"))
        for k in range(3):
            b.append(geo.box((0.1, 0.78, 0.45), (s * (Wd / 2 - 0.02), L * 0.2 - k * 0.95, split + 0.4), "glass",
                             bevel=0.08, name="sidewin"))
    # face: round eyes low on the front, smile bumper, round badge
    _face_lights(b, Wd, L / 2 - 0.02, zb + 0.5, r=0.15, sep=0.33, tilt=4)
    _smile_bumper(b, Wd, L / 2 + 0.02, zb - 0.02, "plain.white", smile_z=zb + 0.2, smile_y=L / 2 - 0.0)
    b.append(geo.cyl(0.13, 0.05, (0, L / 2 + 0.01, split - 0.12), "plain.metal", rot=(90, 0, 0), segs=14,
                     name="badge"))
    # roof rack with luggage (colour blocking from above)
    rz = H - 0.2
    b.append(geo.box((Wd * 0.8, L * 0.6, 0.05), (0, -L * 0.08, rz + 0.12), "plain.dark", bevel=0.02, name="rack"))
    for y in (-L * 0.36, -L * 0.08, L * 0.2):
        b.append(geo.box((Wd * 0.84, 0.05, 0.12), (0, y, rz + 0.08), "plain.dark", name="rackleg"))
    b.append(geo.box((0.7, 0.9, 0.36), (-0.3, -0.5, rz + 0.33), "plain.red", bevel=0.06, seg=2, name="suitcase"))
    b.append(geo.box((0.55, 0.6, 0.3), (0.38, -1.2, rz + 0.3), "plain.yellow", bevel=0.06, seg=2, name="bag"))
    b.append(geo.blob((0.32, 2.2, 0.08), (0.42, 0.1, rz + 0.2), "plain.pink", p=2.4, segs=12, rings=4,
                      name="surfboard"))
    # bumpers rear, tail lights, mirrors, hubcap-white wheel arches
    b.append(geo.blob((Wd * 0.94, 0.2, 0.16), (0, -L / 2 + 0.02, zb + 0.05), "plain.white", p=3, segs=12, rings=4,
                      name="rbumper"))
    for s in (-1, 1):
        b.append(geo.blob((0.12, 0.08, 0.26), (s * Wd * 0.4, -L / 2 + 0.04, zb + 0.5), "plain.red", p=3, segs=8,
                          rings=4, name="tail"))
        b.append(geo.sphere(0.1, (s * (Wd / 2 + 0.08), L * 0.38, split + 0.15), "plain.metal",
                            scale=(0.6, 0.8, 0.8), segs=6, rings=4, name="mirror"))
    b.append(geo.box((0.5, 0.03, 0.14), (0, -L / 2 - 0.06, zb + 0.32), "plain.white", bevel=0.01, name="plate"))
    o = util.part(b, "Body", (0, 0, 0))
    return [o] + _car_wheels(Wd, wb, wr, width=0.3, inset=0.2)


# --------------------------------------------------------------------------
# Tram (GVB style, rounded toy version)
# --------------------------------------------------------------------------
@model("tram", "vehicles", parts=["Body"], dims={"y": (13.5, 14.6), "x": (2.3, 2.75)}, budget=6500)
def build_tram():
    L, Wd = 14.0, 2.4
    b = []
    zb = 0.35
    Hs = 2.85
    sections = [(-4.7, 4.4), (0.0, 4.6), (4.7, 4.4)]
    for i, (cy, sl) in enumerate(sections):
        end = 1 if i == 2 else (-1 if i == 0 else 0)
        b.append(geo.blob((Wd, sl, Hs), (0, cy, zb + Hs / 2), "plain.white", p=6 if end == 0 else 5, pz=6, segs=16,
                          rings=10, name="sec"))
        # blue skirt + red accent stripe
        b.append(geo.box((Wd + 0.05, sl - 0.2, 0.62), (0, cy, zb + 0.34), "plain.blue", bevel=0.12,
                         name="skirt"))
        b.append(geo.box((Wd + 0.07, sl - 0.5, 0.08), (0, cy, zb + 0.72), "plain.red", name="stripe"))
        # window band: recessed dark frame + glass panes
        b.append(geo.box((Wd + 0.04, sl - 0.7, 1.2), (0, cy, zb + 1.7), "plain.dark", bevel=0.06, name="wframe"))
        n = 3
        pw = (sl - 0.9) / n
        for k in range(n):
            y = cy - (sl - 0.9) / 2 + pw * (k + 0.5)
            b.append(geo.box((Wd + 0.07, pw - 0.14, 1.04), (0, y, zb + 1.7), "glass", name="pane"))
        # doors on the kerb side (+X)
        dy = cy + sl * 0.2
        b.append(geo.box((0.06, 1.12, 2.15), (Wd / 2 + 0.01, dy, zb + 1.12), "plain.red", bevel=0.04, name="door"))
        for k in (-1, 1):
            b.append(geo.box((0.08, 0.4, 1.3), (Wd / 2 + 0.02, dy + k * 0.26, zb + 1.38), "glass",
                             name="doorglass"))
        # roof: equipment pods with grilles (seen from above)
        b.append(geo.blob((Wd * 0.62, sl * 0.5, 0.36), (0, cy - sl * 0.1, zb + Hs + 0.1), "plain.metal", p=4,
                          segs=12, rings=5, name="roofbox"))
        for k in range(4):
            b.append(geo.box((Wd * 0.5, 0.06, 0.04), (0, cy - sl * 0.25 + k * 0.28, zb + Hs + 0.28), "plain.dark",
                             name="grill"))
        # bogie
        b.append(geo.box((Wd * 0.8, 1.8, 0.35), (0, cy, 0.2), "plain.dark", bevel=0.05, name="bogie"))
    # articulation bellows
    for y in (-2.4, 2.4):
        for k in range(3):
            b.append(geo.box((Wd * 0.86 - (k % 2) * 0.08, 0.14, 2.5), (0, y - 0.15 + k * 0.15, zb + 1.4), "plain.dark",
                             bevel=0.04, name="bellows"))
    # front nose (+Y) and rear (-Y): big windscreen, lamp "eyes", destination sign
    for sy in (1, -1):
        y = sy * (L / 2 - 0.08)
        scr = geo.blob((Wd * 0.84, 0.16, 1.3), (0, y, zb + 1.8), "glass", p=4, segs=14, rings=8, name="screen")
        b.append(scr)
        b.append(geo.blob((Wd * 0.6, 0.14, 0.28), (0, y + sy * 0.02, zb + 2.65), "lamp" if sy > 0 else "plain.dark",
                          p=5, segs=12, rings=4, name="dest"))
        for s in (-1, 1):
            c = Vector((s * 0.78, y + sy * 0.04, zb + 0.98))
            b.append(geo.cyl(0.16, 0.1, c, "plain.metal", rot=(90, 0, 0), segs=12, name="lring"))
            b.append(geo.sphere(0.13, c + Vector((0, sy * 0.05, 0)), "lamp" if sy > 0 else "plain.red",
                                scale=(1, 0.5, 1), segs=8, rings=4, name="light"))
        b.append(geo.blob((Wd * 0.92, 0.26, 0.32), (0, sy * (L / 2 - 0.02), zb + 0.25), "plain.navy", p=4, segs=12,
                          rings=4, name="bumper"))
    # pantograph on the middle section
    pz = zb + Hs + 0.28
    b.append(geo.box((0.9, 0.9, 0.12), (0, 0.4, pz), "plain.dark", bevel=0.03, name="pbase"))
    b.append(geo.tube((0, 0.0, pz + 0.06), (0, 0.6, pz + 0.55), 0.035, "plain.dark", segs=5))
    b.append(geo.tube((0, 0.6, pz + 0.55), (0, 0.1, pz + 0.85), 0.03, "plain.dark", segs=5))
    b.append(geo.box((1.2, 0.1, 0.06), (0, 0.1, pz + 0.87), "plain.red", bevel=0.02, name="shoe"))
    return [util.part(b, "Body", (0, 0, 0))]


# --------------------------------------------------------------------------
# Boats (origin at waterline, bow = +Y)
# --------------------------------------------------------------------------
def boat_hull(L, Wd, above, below, mat, bow_len, stern_round=0.6, n=5, bevel=0.14, seg=2):
    hl, hw = L / 2, Wd / 2
    pts = []
    pts += [(-hw + stern_round, -hl), (hw - stern_round, -hl)]
    pts += geo.arc_pts(hw - stern_round, -hl + stern_round, stern_round, -90, 0, 3)[1:]
    pts += [(hw, hl - bow_len)]
    for i in range(1, n + 1):
        t = i / n
        pts.append((hw * math.cos(t * math.pi / 2) ** 0.8, hl - bow_len + bow_len * math.sin(t * math.pi / 2)))
    pts = pts[:-1] + [(0.0, hl)]
    mirrored = [(-x, y) for x, y in reversed(pts) if x > 1e-4]
    full = pts + mirrored
    out = []
    for p_ in full:
        if not out or (abs(out[-1][0] - p_[0]) > 1e-4 or abs(out[-1][1] - p_[1]) > 1e-4):
            out.append(p_)
    if abs(out[0][0] - out[-1][0]) < 1e-4 and abs(out[0][1] - out[-1][1]) < 1e-4:
        out.pop()
    o = geo.prism(out, above + below, (0, 0, -below), mat, plane="xy", bevel=bevel, seg=seg, name="hull")
    # tuck the bottom in so the hull looks like a rounded toy tub
    geo.deform(o, lambda v: Vector((v.x * (0.86 + 0.14 * min(1.0, (v.z + below) / (below * 0.8))),
                                    v.y * (0.95 + 0.05 * min(1.0, (v.z + below) / (below * 0.8))), v.z)))
    return o, out


def _fenders(b, outline_x, ys, z, n_side=(-1, 1)):
    for s in n_side:
        for y in ys:
            b.append(geo.torus(0.16, 0.07, (s * (outline_x + 0.05), y, z), "plain.rubber", rot=(0, 90, 0), segs=8,
                               rsegs=4, name="fender"))


@model("sail_barge", "boats", parts=["Body"], dims={"y": (13.0, 15.0), "z": (9.5, 11.5)}, budget=3500)
def build_sail_barge():
    L, Wd = 14.0, 4.2
    b = []
    hullo, outline = boat_hull(L, Wd, 0.9, 0.7, "plain.green", bow_len=3.2, stern_round=1.2)
    b.append(hullo)
    deck = [(x * 0.94, y * 0.97) for x, y in outline]
    b.append(geo.prism(outline, 0.16, (0, 0, 0.76), "plain.yellow", plane="xy", bevel=0.04, name="gunwale"))
    b.append(geo.prism(deck, 0.05, (0, 0, 0.9), "plain.wood", plane="xy", name="deck"))
    for k in range(5):
        b.append(geo.box((Wd * 0.85, 0.04, 0.01), (0, -2.0 + k * 1.2, 0.955), "plain.wooddark", name="plank"))
    # leeboards (fan shapes) on both sides
    for s in (-1, 1):
        fan = [(0.0, 0.8), (0.6, 0.85), (1.1, -1.1), (0.4, -1.5), (-0.4, -1.4), (-0.6, 0.85)]
        b.append(geo.prism([(y, z) for y, z in fan], 0.12, (s * (Wd / 2 + 0.08), 1.0, 0.1), "plain.wooddark",
                           plane="yz", bevel=0.03, name="leeboard"))
    # aft cabin with round windows, flower pots on its roof, tiller
    b.append(geo.box((2.2, 2.6, 0.9), (0, -4.0, 1.35), "plain.wooddark", bevel=0.1, seg=2, name="cabin"))
    b.append(geo.box((2.4, 2.8, 0.14), (0, -4.0, 1.86), "plain.white", bevel=0.05, seg=2, name="cabinroof"))
    for s in (-1, 1):
        b.append(geo.cyl(0.18, 0.06, (s * 1.11, -4.0, 1.35), "plain.white", rot=(0, 90, 0), segs=10, name="prim"))
        b.append(geo.cyl(0.13, 0.08, (s * 1.11, -4.0, 1.35), "window", rot=(0, 90, 0), segs=10, name="porthole"))
    for i, (x, y) in enumerate(((-0.7, -3.3), (0.7, -3.3), (-0.7, -4.7))):
        b.append(geo.cyl(0.18, 0.22, (x, y, 2.04), "plain.brick", r2=0.22, segs=8, name="pot"))
        b.append(geo.sphere(0.24, (x, y, 2.28), "leaf", segs=8, rings=5, name="plant"))
        b.append(geo.sphere(0.08, (x + 0.1, y + 0.1, 2.44), ("plain.red", "plain.yellow", "plain.pink")[i],
                            segs=6, rings=4, name="bloom"))
    b.append(geo.tube((0, -6.4, 1.2), (0, -5.3, 1.6), 0.07, "plain.wood", segs=5))
    # coiled rope + crate on the foredeck
    b.append(geo.torus(0.3, 0.07, (0.8, 3.8, 1.0), "plain.canvas", segs=12, rsegs=4, name="rope"))
    b.append(geo.box((0.6, 0.6, 0.5), (-0.8, 4.0, 1.18), "plain.wood", bevel=0.04, name="crate"))
    # mast + tanbark gaff sail + jib
    my = 2.2
    b.append(geo.cyl(0.14, 8.0, (0, my, 0.9 + 4.0), "plain.wood", r2=0.08, segs=8, name="mast"))
    sail = [(my - 0.2, 1.9), (my - 6.6, 2.1), (my - 5.3, 7.2), (my - 0.2, 7.8)]
    b.append(geo.prism(sail, 0.06, (0.15, 0, 0), "plain.brick", plane="yz", name="sail"))
    b.append(geo.tube((0, my, 1.9), (0, my - 6.8, 2.1), 0.08, "plain.wooddark", segs=6))  # boom
    b.append(geo.tube((0, my, 7.8), (0, my - 5.4, 7.2), 0.07, "plain.wooddark", segs=6))  # gaff
    for i in range(3):  # reef bands
        z0 = 3.3 + i * 1.4
        b.append(geo.box((0.08, 5.6 - i * 0.25, 0.06), (0.15, my - 3.2 + i * 0.2, z0), "plain.cream", name="reef"))
    jib = [(my + 0.2, 7.6), (my + 5.6, 1.4), (my + 1.0, 1.6)]
    b.append(geo.prism(jib, 0.05, (0.0, 0, 0), "plain.brick", plane="yz", name="jib"))
    b.append(geo.tube((0, my, 8.8), (0, L / 2 + 0.3, 1.2), 0.02, "plain.dark", segs=4))  # forestay
    b.append(geo.prism([(0, 0), (-0.9, 0.22), (0, 0.44)], 0.03, (0, my - 0.05, 8.7), "plain.red", plane="yz",
                       name="pennant"))
    b.append(geo.sphere(0.12, (0, my, 8.95), "plain.gold", segs=8, rings=5, name="masttop"))
    _fenders(b, Wd / 2 - 0.02, (-2.5, 0.5, 3.0), 0.55)
    return [util.part(b, "Body", (0, 0, 0))]


@model("tour_boat", "boats", parts=["Body"], dims={"y": (15.0, 17.0)}, budget=3800)
def build_tour_boat():
    L, Wd = 16.0, 3.8
    b = []
    hullo, outline = boat_hull(L, Wd, 0.55, 0.6, "plain.navy", bow_len=2.6, stern_round=1.0)
    b.append(hullo)
    b.append(geo.prism(outline, 0.14, (0, 0, 0.48), "plain.white", plane="xy", bevel=0.04, name="rubbing"))
    deck = [(x * 0.95, y * 0.97) for x, y in outline]
    b.append(geo.prism(deck, 0.04, (0, 0, 0.55), "plain.wood", plane="xy", name="deck"))
    # long low cabin: white sills, glass sides, curved glass roof with white ribs
    cl, cw = 10.2, 3.3
    cy = -0.6
    b.append(geo.box((cw, cl, 0.5), (0, cy, 0.85), "plain.white", bevel=0.1, seg=2, name="sill"))
    b.append(geo.box((cw - 0.06, cl - 0.06, 0.75), (0, cy, 1.45), "glass", name="sideglass"))
    for k in range(9):
        y = cy - cl / 2 + 0.05 + k * (cl - 0.1) / 8
        b.append(geo.box((cw + 0.04, 0.12, 0.78), (0, y, 1.45), "plain.white", bevel=0.03, name="mullion"))
    roof = [(-cw / 2, 0)] + geo.arc_pts(0, 0, cw / 2, 180, 0, 10, ry=0.6)[1:-1] + [(cw / 2, 0)]
    b.append(geo.prism(roof, cl, (0, cy, 1.82), "glass", cap_mat="plain.white", plane="xz", name="glassroof"))
    for k in range(6):
        y = cy - cl / 2 + 0.05 + k * (cl - 0.1) / 5
        rib = geo.torus(cw / 2 - 0.01, 0.07, (0, y, 1.82), "plain.white", rot=(90, 0, 0), segs=10, rsegs=4,
                        arc=(0, math.pi), name="rib")
        for v in rib.data.vertices:
            v.co.z = 1.82 + (v.co.z - 1.82) * (0.6 / (cw / 2))
        b.append(rib)
    b.append(geo.box((0.16, cl, 0.08), (0, cy, 2.43), "plain.white", bevel=0.03, name="ridge"))
    # open stern deck with benches + helm
    b.append(geo.box((1.1, 0.8, 1.05), (0.9, -6.6, 1.05), "plain.white", bevel=0.08, seg=2, name="helm"))
    b.append(geo.box((1.0, 0.1, 0.4), (0.9, -6.25, 1.45), "glass", name="helmglass"))
    b.append(geo.torus(0.22, 0.04, (0.9, -6.2, 1.7), "plain.wooddark", rot=(60, 0, 0), segs=10, rsegs=4,
                       name="wheel"))
    b.append(geo.box((1.6, 0.5, 0.45), (-0.6, -6.8, 0.8), "plain.wood", bevel=0.05, name="bench"))
    # lifebuoys, bow lamp, Amsterdam flag (red/black/red with white crosses suggestion)
    for s in (-1, 1):
        b.append(geo.torus(0.28, 0.08, (s * (cw / 2 + 0.06), 3.9, 0.95), "plain.red", rot=(0, 90, 0), segs=12,
                           rsegs=5, name="buoy"))
        for k in range(4):
            b.append(geo.box((0.04, 0.1, 0.17), (s * (cw / 2 + 0.06 + 0.04), 3.9 + math.cos(k * 1.57) * 0.28,
                                                  0.95 + math.sin(k * 1.57) * 0.28), "plain.white", name="buoyband"))
    b.append(geo.cyl(0.035, 1.3, (0, -7.6, 1.2), "plain.metal", segs=6, name="pole"))
    for k, m in enumerate(("plain.red", "plain.dark", "plain.red")):
        b.append(geo.box((0.03, 0.6, 0.13), (0, -7.92, 1.72 - k * 0.13), m, name="flag"))
    b.append(geo.sphere(0.12, (0, 7.3, 0.85), "lamp", segs=8, rings=5, name="bowlamp"))
    _fenders(b, Wd / 2 - 0.05, (-4.0, 0.0, 4.0), 0.3)
    return [util.part(b, "Body", (0, 0, 0))]


@model("canal_rowboat", "boats", parts=["Body"], dims={"y": (3.6, 4.4), "x": (1.4, 2.8)}, budget=5000)
def build_canal_rowboat():
    """Little wooden rowboat with two chibi people: one rowing, one waving with a
    picnic basket. Origin at the waterline."""
    mats.set_color("tint", "#F7A6C1")   # hull paint (per instance)
    mats.set_color("tint2", "#4ECDC4")  # shirts
    L, Wd = 4.0, 1.5
    b = []
    hullo, outline = boat_hull(L, Wd, 0.35, 0.22, "tint", bow_len=1.2, stern_round=0.4, bevel=0.08, seg=1)
    b.append(hullo)
    b.append(geo.prism(outline, 0.08, (0, 0, 0.3), "plain.white", plane="xy", bevel=0.025, name="gunwale"))
    inner = [(x * 0.84, y * 0.9) for x, y in outline]
    b.append(geo.prism(inner, 0.012, (0, 0, 0.375), "plain.wooddark", plane="xy", name="floor"))
    for k in range(4):
        b.append(geo.box((0.02, 3.0, 0.01), (-0.36 + k * 0.24, 0.0, 0.39), "plain.wood", name="board"))
    # thwarts (seats)
    for y in (-0.9, 0.35):
        b.append(geo.box((Wd * 0.86, 0.3, 0.06), (0, y, 0.42), "plain.wood", bevel=0.02, name="thwart"))
    # oars resting in the rowlocks, blades in the water
    for s in (-1, 1):
        b.append(geo.tube((s * 0.25, 0.12, 0.72), (s * 1.1, -0.25, 0.04), 0.03, "plain.wood", segs=5))
        b.append(geo.blob((0.06, 0.42, 0.17), (s * 1.15, -0.28, 0.03), "plain.wood", p=2.6,
                          rot=(0, -s * 25, -s * 15), segs=8, rings=4, name="blade"))
    # rower (facing aft, -Y) sitting on the front thwart
    for (y, face_dir, hair, shirt, waving) in ((0.35, -1, "short", "tint2", False), (-0.9, 1, "bun", "plain.yellow",
                                                                                     True)):
        seat = Vector((0, y, 0.45))
        tor = ch.bean_torso(seat, 0.34, 0.38, 0.3, shirt)
        b.append(tor)
        neck = seat + Vector((0, 0, 0.33))
        hp, c = ch.head(neck, 0.24, hair=hair)
        if face_dir < 0:
            geo.rotate_about(hp, seat, (0, 0, 180))
        b += hp
        for s in (-1, 1):
            sh = seat + Vector((s * 0.17, 0, 0.26))
            if waving and s > 0:
                hand = sh + Vector((0.12, 0.05, 0.3))
            elif face_dir < 0:
                hand = Vector((s * 0.25, 0.12, 0.72))
            else:
                hand = sh + Vector((s * 0.06, 0.12, -0.2))
            b += ch.arm(sh, hand, 0.055, shirt)
        for s in (-1, 1):
            knee = seat + Vector((s * 0.1, -face_dir * -0.25, 0.02))
            b.append(geo.limb(seat + Vector((s * 0.09, 0, 0.04)), knee, 0.065, "plain.navy", r1=0.06, name="thigh"))
    # picnic basket with a checked cloth + a little bunch of tulips at the bow
    b.append(geo.box((0.36, 0.26, 0.2), (0.0, -1.45, 0.48), "plain.wood", bevel=0.03, name="basket"))
    b.append(geo.box((0.38, 0.28, 0.04), (0.0, -1.45, 0.59), "plain.red", bevel=0.01, name="cloth"))
    b.append(geo.torus(0.12, 0.02, (0.0, -1.45, 0.6), "plain.wooddark", rot=(90, 0, 90), arc=(0, math.pi),
                       segs=6, rsegs=3, name="bhandle"))
    for i, (dx, dy) in enumerate(((-0.06, 1.35), (0.06, 1.4), (0.0, 1.3))):
        b.append(geo.tube((dx * 0.5, dy, 0.38), (dx, dy, 0.65), 0.012, "leaf", segs=4))
        b.append(geo.sphere(0.06, (dx, dy, 0.68), ("plain.red", "plain.yellow", "plain.pink")[i],
                            scale=(1, 1, 1.3), segs=6, rings=4, name="tulip"))
    return [util.part(b, "Body", (0, 0, 0))]

"""Food models (~0.5 m) for floating pins and icons. Origin bottom-centre.
Chunky, glossy-looking, appetising from a high 3/4 view."""
import math
import random

from mathutils import Vector

from lib import geo, util
from lib.registry import model

FOOD_DIMS = {"z": (0.25, 0.7)}


def _food(name):
    return model(f"food_{name}", "food", dims=FOOD_DIMS, budget=1200)


@_food("pizza")
def build_pizza():
    """Whole pepperoni pizza in an open delivery-box tray, one slice sliding out."""
    p = []
    # shallow cardboard tray with low walls
    p.append(geo.box((0.66, 0.66, 0.035), (0, 0, 0.0175), "plain.canvas", bevel=0.012, name="tray"))
    for k in range(4):
        w = geo.box((0.66, 0.035, 0.07), (0, 0.3125, 0.035), "plain.canvas", bevel=0.01, name="wall")
        geo.rotate_about(w, (0, 0, 0), (0, 0, 90 * k))
        p.append(w)
    c = Vector((0, 0.0, 0.035))
    R = 0.29
    gap = (math.radians(-70), math.radians(-25))
    pie = [(0.0, 0.0)] + geo.arc_pts(0, 0, R - 0.01, math.degrees(gap[1]), math.degrees(gap[0]) + 360, 16)
    p.append(geo.prism(pie, 0.04, c, "plain.yellow", plane="xy", bevel=0.012, name="cheese"))
    p.append(geo.torus(R, 0.04, c + Vector((0, 0, 0.035)), "plain.wood", segs=18, rsegs=5,
                       arc=(gap[1], gap[0] + math.tau), name="crust"))
    for i in range(8):
        a = gap[1] + 0.4 + i * (math.tau - (gap[1] - gap[0]) - 0.7) / 7
        rr = 0.17 if i % 2 else 0.09
        p.append(geo.cyl(0.045, 0.02, c + Vector((math.cos(a) * rr, math.sin(a) * rr, 0.045)), "plain.red",
                         segs=10, name="pepperoni"))
    for i in range(5):
        a = 0.6 + i * 1.15
        p.append(geo.sphere(0.024, c + Vector((math.cos(a) * 0.2, math.sin(a) * 0.2, 0.05)), "leaf",
                            scale=(1.6, 1, 0.45), rot=(0, 0, math.degrees(a)), segs=6, rings=3, name="basil"))
    # the slice, slid out of its gap and tipped up a little
    s0 = [(0.0, 0.0)] + geo.arc_pts(0, 0, R - 0.01, math.degrees(gap[0]), math.degrees(gap[1]), 4)
    am = (gap[0] + gap[1]) / 2
    sl = [geo.prism(s0, 0.04, (0, 0, 0), "plain.yellow", plane="xy", bevel=0.012, name="slice"),
          geo.torus(R, 0.04, (0, 0, 0.035), "plain.wood", segs=5, rsegs=5, arc=gap, name="slicecrust"),
          geo.cyl(0.045, 0.02, (math.cos(am) * 0.15, math.sin(am) * 0.15, 0.045), "plain.red", segs=10,
                  name="pepperoni")]
    geo.rotate_about(sl, (0, 0, 0), (0, 0, 0))
    d = Vector((math.cos(am), math.sin(am), 0))
    geo.rotate_about(sl, (0, 0, 0), (math.degrees(-d.y) * 0.25, math.degrees(d.x) * 0.25, 0))
    geo.move(sl, tuple(d * 0.12 + Vector((0, 0, 0.09))))
    p += sl
    o = util.static(p, "food_pizza")
    # tip it towards the (high, front) camera so it reads on a floating pin
    o.data.transform(geo.to_matrix((0, 0, 0), (-38, 0, 0), 0.68) @ geo.to_matrix((0, 0, 0), (0, 0, 15)))
    _ground(o)
    return [o]


@_food("ramen")
def build_ramen():
    p = [geo.lathe([(0.0, 0.0), (0.12, 0.0), (0.13, 0.03), (0.25, 0.11), (0.29, 0.25), (0.27, 0.265),
                    (0.24, 0.17), (0.0, 0.17)], (0, 0, 0), "plain.red", segs=16, shade="smooth", name="bowl")]
    p.append(geo.torus(0.27, 0.018, (0, 0, 0.215), "plain.white", segs=16, rsegs=4, name="rimband"))
    p.append(geo.cyl(0.255, 0.02, (0, 0, 0.235), "plain.gold", segs=16, name="broth"))
    # noodle swirls
    for i in range(3):
        p.append(geo.torus(0.06 + i * 0.05, 0.02, (0.03, -0.02, 0.252), "plain.yellow", segs=10, rsegs=3,
                           arc=(i * 0.9, i * 0.9 + 4.2), name="noodle"))
    # soft egg half, chashu, nori, naruto, spring onions
    p.append(geo.sphere(0.075, (-0.11, 0.07, 0.25), "plain.white", scale=(1, 1, 0.5), segs=10, rings=5, name="egg"))
    p.append(geo.sphere(0.04, (-0.11, 0.07, 0.275), "plain.orange" if False else "plain.gold", scale=(1, 1, 0.4),
                        segs=8, rings=4, name="yolk"))
    p.append(geo.cyl(0.075, 0.03, (0.1, 0.08, 0.255), "plain.wooddark", segs=10, bevel=0.01, name="chashu"))
    p.append(geo.torus(0.05, 0.012, (0.1, 0.08, 0.27), "plain.pink", segs=10, rsegs=3, name="fat"))
    p.append(geo.box((0.14, 0.02, 0.17), (0.0, 0.17, 0.3), "plain.green", rot=(-18, 0, 0), bevel=0.005, name="nori"))
    p.append(geo.cyl(0.05, 0.022, (0.12, -0.08, 0.255), "plain.white", segs=10, name="naruto"))
    p.append(geo.torus(0.025, 0.008, (0.12, -0.08, 0.267), "plain.pink", segs=8, rsegs=3, name="swirl"))
    for i in range(6):
        a = 2.4 + i * 0.5
        p.append(geo.cyl(0.018, 0.012, (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.255), "leaf", segs=6,
                         name="onion"))
    p.append(geo.tube((-0.27, -0.12, 0.33), (0.31, 0.12, 0.47), 0.014, "plain.wood", segs=5))
    p.append(geo.tube((-0.24, -0.18, 0.33), (0.32, 0.06, 0.46), 0.014, "plain.wood", segs=5))
    return [util.static(p, "food_ramen")]


@_food("fries")
def build_fries():
    p = [geo.box((0.34, 0.22, 0.3), (0, 0, 0.15), "plain.red", taper=(1.25, 1.3), bevel=0.03, seg=2, name="box")]
    p.append(geo.box((0.36, 0.24, 0.05), (0, 0.0, 0.22), "plain.white", taper=(1.04, 1.04), bevel=0.01,
                     name="band"))
    p.append(geo.cyl(0.05, 0.02, (0, 0.13, 0.13), "plain.yellow", rot=(90 - 8, 0, 0), segs=10, name="badge"))
    rnd = random.Random(2)
    for i in range(11):
        x = -0.15 + (i % 4) * 0.1 + rnd.uniform(-0.015, 0.015)
        y = -0.07 + (i // 4) * 0.07
        h = rnd.uniform(0.2, 0.3)
        p.append(geo.box((0.055, 0.055, h), (x, y, 0.22 + h / 2), "plain.yellow",
                         rot=(rnd.uniform(-14, 14), rnd.uniform(-16, 16), 0), bevel=0.012, name="fry"))
    # mayo swirl (very Dutch) + a little fork
    p.append(geo.sphere(0.08, (0.05, 0.03, 0.47), "plain.cream", scale=(1, 1, 0.6), segs=10, rings=5, name="mayo"))
    p.append(geo.sphere(0.05, (0.05, 0.03, 0.52), "plain.cream", scale=(1, 1, 0.8), segs=8, rings=4, name="mayo2"))
    p.append(geo.box((0.03, 0.02, 0.22), (-0.1, 0.06, 0.5), "plain.red", rot=(12, 18, 0), bevel=0.006, name="fork"))
    return [util.static(p, "food_fries")]


@_food("sushi")
def build_sushi():
    p = [geo.box((0.6, 0.34, 0.05), (0, 0, 0.025), "plain.wooddark", bevel=0.02, seg=2, name="board")]
    for x in (-0.17, 0.17):
        p.append(geo.box((0.22, 0.14, 0.09), (x, -0.02, 0.095), "plain.white", bevel=0.04, seg=2, name="rice"))
        p.append(geo.box((0.25, 0.17, 0.045), (x, -0.02, 0.155), "plain.pink" if x < 0 else "plain.gold", bevel=0.02,
                         seg=2, name="fish"))
        for k in (-0.055, 0.0, 0.055):
            p.append(geo.box((0.014, 0.172, 0.01), (x + k, -0.02, 0.177), "plain.white", rot=(0, 0, 18),
                             name="stripe"))
    # two maki rolls standing up at the back
    for x in (-0.07, 0.09):
        c = (x, 0.08, 0.14)
        p.append(geo.cyl(0.075, 0.12, c, "plain.green", segs=12, name="nori"))
        p.append(geo.cyl(0.062, 0.122, c, "plain.white", segs=12, name="maki"))
        p.append(geo.cyl(0.026, 0.124, c, "plain.pink" if x < 0 else "leaf", segs=8, name="fill"))
    p.append(geo.sphere(0.045, (0.25, 0.1, 0.07), "leaf", scale=(1, 1, 0.65), segs=8, rings=4, name="wasabi"))
    p.append(geo.sphere(0.045, (-0.25, 0.1, 0.07), "plain.pink", scale=(1.2, 1, 0.5), segs=8, rings=4, name="ginger"))
    # chopsticks resting across
    p.append(geo.tube((-0.3, -0.15, 0.06), (0.3, -0.12, 0.08), 0.012, "plain.red", segs=5))
    p.append(geo.tube((-0.3, -0.12, 0.06), (0.3, -0.09, 0.08), 0.012, "plain.red", segs=5))
    o = util.static(p, "food_sushi")
    _ground(o)
    lo, hi = util.bounds([o])
    if hi.z - lo.z < 0.26:  # stay inside the food size band
        o.data.transform(geo.to_matrix((0, 0, 0), (0, 0, 0), (1.0, 1.0, 0.27 / (hi.z - lo.z))))
    return [o]


@_food("icecream")
def build_icecream():
    p = [geo.lathe([(0.0, 0.0), (0.13, 0.3), (0.14, 0.33), (0.0, 0.33)], (0, 0, 0), "plain.wood", segs=12,
                   name="cone")]
    for i, z in enumerate((0.1, 0.18, 0.26)):
        p.append(geo.torus(0.13 * z / 0.3 + 0.004, 0.009, (0, 0, z), "plain.wooddark", segs=12, rsegs=3,
                           name="waffle"))
    p.append(geo.sphere(0.145, (0, 0, 0.38), "plain.pink", segs=12, rings=8, name="scoop1"))
    for i in range(6):
        a = i * math.tau / 6 + 0.3
        p.append(geo.sphere(0.045, (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.31 - (i % 2) * 0.03), "plain.pink",
                            scale=(1, 1, 1.4), segs=6, rings=4, name="drip"))
    p.append(geo.sphere(0.125, (0.01, 0.0, 0.54), "plain.cream", segs=12, rings=7, name="scoop2"))
    p.append(geo.sphere(0.045, (0.02, 0.02, 0.66), "plain.red", segs=8, rings=5, name="cherry"))
    p.append(geo.tube((0.02, 0.02, 0.68), (0.06, -0.02, 0.75), 0.006, "plain.green", segs=4))
    rnd = random.Random(3)
    for i in range(10):
        a = i * 2.4
        zz = 0.46 + rnd.uniform(0, 0.12)
        r = 0.12 if zz < 0.52 else 0.1
        p.append(geo.box((0.035, 0.012, 0.012), (math.cos(a) * r, math.sin(a) * r, zz),
                         ("plain.yellow", "plain.teal", "plain.white", "plain.red")[i % 4],
                         rot=(rnd.uniform(0, 90), 0, math.degrees(a) + 50), name="sprinkle"))
    p.append(geo.box((0.04, 0.12, 0.012), (-0.06, 0.04, 0.6), "plain.wooddark", rot=(30, -30, 20), name="wafer"))
    o = util.static(p, "food_icecream")
    o.data.transform(geo.to_matrix((0, 0, 0), (0, 0, 0), 0.88))
    return [o]


@_food("burger")
def build_burger():
    p = [geo.lathe([(0.0, 0.0), (0.21, 0.0), (0.24, 0.03), (0.24, 0.075), (0.0, 0.08)], (0, 0, 0), "plain.wood",
                   segs=14, name="bottombun")]
    # wavy lettuce
    let = geo.cyl(0.27, 0.035, (0, 0, 0.095), "leaf", segs=18, name="lettuce")
    geo.deform(let, lambda v: Vector((v.x, v.y, v.z + 0.015 * math.sin(math.atan2(v.y, v.x) * 7)
                                      * (1 if math.hypot(v.x, v.y) > 0.2 else 0))))
    p.append(let)
    p.append(geo.cyl(0.245, 0.08, (0, 0, 0.15), "plain.wooddark", segs=14, bevel=0.025, name="patty"))
    # melty cheese with drips at the corners
    p.append(geo.box((0.42, 0.42, 0.02), (0, 0, 0.198), "plain.yellow", rot=(0, 0, 45), bevel=0.008, name="cheese"))
    for k in range(4):
        a = math.radians(45 + 90 * k + 45)
        p.append(geo.sphere(0.035, (math.cos(a) * 0.27, math.sin(a) * 0.27, 0.17), "plain.yellow",
                            scale=(1, 1, 1.6), segs=6, rings=4, name="drip"))
    for k in range(3):
        a = k * 2.1
        p.append(geo.cyl(0.08, 0.025, (math.cos(a) * 0.1, math.sin(a) * 0.1, 0.222), "plain.red", segs=10,
                         name="tomato"))
    p.append(geo.lathe([(0.0, 0.0), (0.245, 0.0), (0.255, 0.05), (0.215, 0.15), (0.12, 0.215), (0.0, 0.23)],
                       (0, 0, 0.235), "plain.wood", segs=16, shade="smooth", name="topbun"))
    for i in range(9):
        a = i * 2.4
        r = 0.06 + (i % 3) * 0.055
        p.append(geo.sphere(0.016, (math.cos(a) * r, math.sin(a) * r, 0.235 + 0.225 - r * 0.5), "plain.cream",
                            scale=(1.6, 1, 0.6), rot=(0, 0, math.degrees(a)), segs=5, rings=3, name="sesame"))
    p.append(geo.tube((0, 0, 0.3), (0, 0, 0.62), 0.009, "plain.wood", segs=4))
    p.append(geo.box((0.12, 0.006, 0.07), (0.06, 0, 0.58), "plain.red", name="flag"))
    p.append(geo.sphere(0.02, (0, 0, 0.625), "plain.red", segs=5, rings=3, name="pick"))
    return [util.static(p, "food_burger")]


def _ground(o):
    lo, hi = util.bounds([o])
    o.data.transform(geo.to_matrix((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))

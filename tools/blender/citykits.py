"""City building kits for Paris / Tokyo / Barcelona (+ their street props).

Same contract as `house_body_*` + `gable_*` (DESIGN.md): per 4x4 m frontage
subtile the city builder places `<prefix>_body_2/3/4` (2/3/4 floors x 2.6 m,
flat top, front faces +Y, walls `tint`, front door `tint2`, glass `window`) and
a top piece on the body top (origin = body top centre, roof surfaces have
"roof" in the material name so they take the per-building roof tint).

Style: GoGo-toy: big readable shapes (fat frames, chunky balconies, signs, AC
units, awnings, pots of flowers) on clean flat walls, rounded corners; no
fussy surface detail."""
import math
import random

from mathutils import Vector

from lib import geo, mats, util
from lib.registry import model

import buildings as B
import clutter
import greenery

FLOOR = B.FLOOR
W = B.W
HALF = B.HALF
YF = HALF
IRON = "plain.iron"
TERRA = "plain.terracotta"
TOP_AO = {"planes": (("rect", -2.0, 2.0, -2.0, 2.0, 0.0),)}


# --------------------------------------------------------------------------
# shared kit
# --------------------------------------------------------------------------
def body_wall(H, bevel=0.16):
    return geo.box((W, W, H), (0, 0, H / 2), "tint", bevel=bevel, seg=2, bevel_edges="z", skip=("-z",), name="wall")


def finish_body(wall, p, name, H, back=True):
    geo.ao_wall(wall, p, faces=(("y", 1), ("y", -1)) if back else (("y", 1),))
    return B.clamp_z(B.clamp_x(util.static([wall] + p, name)), H)


def finish_top(p, name, wall=None):
    if wall is not None:
        geo.ao_wall(wall, [q for q in p if q is not wall], faces=(("y", 1),), ground=(0.12,))
    return B.clamp_x(util.static(p, name))


def back_windows(floors, door=True, x0=0.0):
    back = []
    for k in range(floors):
        if k == 0:
            if door:
                back += [geo.box((0.9, 0.06, 2.0), (0.9, YF + 0.03, 1.0), "tint2", skip=("-y",), name="bdoor")]
            back += B.small_window(-0.8, 0.9, 0.8, 1.0, YF)
        else:
            back += B.small_window(x0 + (0.0 if k % 2 else 0.6), k * FLOOR + 0.8, 0.8, 1.1, YF)
    return B.facade_back(back)


def iron_railing(x0, x1, y, z, h=0.72, mat=IRON, spacing=0.3, curls=True, sides=0.0):
    """Chunky wrought-iron railing along X at depth y (z = floor level): fat top
    rail, bottom rail, round balusters and a curl ring in every other bay.
    sides > 0 adds short side returns back to the wall (depth `sides`)."""
    L = x1 - x0
    xc = (x0 + x1) / 2
    p = [geo.box((L + 0.06, 0.07, 0.07), (xc, y, z + h), mat, bevel=0.025, name="rail"),
         geo.box((L, 0.035, 0.05), (xc, y, z + 0.1), mat, name="rail")]
    n = max(2, int(round(L / spacing)))
    for i in range(n + 1):
        x = x0 + L * i / n
        p.append(geo.box((0.036, 0.036, h), (x, y, z + h / 2), mat, skip=("-z", "+z"), name="baluster"))
    if curls:
        for i in range(n):
            if i % 3 == 1 or n < 3:
                x = x0 + L * (i + 0.5) / n
                p.append(geo.torus(min(0.1, L / n * 0.36), 0.022, (x, y, z + h * 0.5), mat, rot=(90, 0, 0), segs=6,
                                   rsegs=3, name="curl"))
    if sides > 0:
        for x in (x0, x1):
            p.append(geo.box((0.035, sides, 0.06), (x, y - sides / 2, z + h), mat, name="rail"))
            p.append(geo.box((0.036, 0.036, h), (x, y - sides * 0.5, z + h / 2), mat, skip=("-z", "+z"),
                             name="baluster"))
    return p


def pot_plant(x, y, z, s=1.0, bloom="plain.red", seed=0, pot=TERRA):
    """Little potted geranium/shrub for balconies (cheap): pot + soft bush + blooms."""
    rnd = random.Random(seed)
    p = [geo.cyl(0.12 * s, 0.2 * s, (x, y, z + 0.1 * s), pot, r2=0.15 * s, segs=7, bevel=0.02, name="pot"),
         geo.blob((0.36 * s, 0.34 * s, 0.3 * s), (x, y, z + 0.33 * s), "leaf", p=2.6, rot=(0, 0, rnd.uniform(0, 90)),
                  segs=7, rings=4, name="potbush")]
    if bloom:
        for j in range(2):
            a = j * 2.1 + rnd.uniform(0, 1)
            p.append(geo.blob((0.11 * s, 0.11 * s, 0.08 * s), (x + math.cos(a) * 0.09 * s, y + math.sin(a) * 0.09 * s,
                                                                z + 0.47 * s), bloom, p=2.6, segs=6, rings=3,
                              name="bloom"))
    return p


def planter_strip(x, y, z, w, d=0.3, box="plain.wood", blooms=("plain.red", "plain.white", "plain.gold"), seed=0):
    """Long low planter (window ledge / café front): box + soft hedge + blooms."""
    rnd = random.Random(seed)
    p = [geo.box((w, d, 0.26), (x, y, z + 0.13), box, bevel=0.06, seg=2, bevel_edges="vis", name="pbox"),
         geo.blob((w - 0.05, d + 0.02, 0.26), (x, y, z + 0.3), "leaf", p=3.2, segs=10, rings=5, name="phedge")]
    n = max(2, int(w / 0.32))
    for i in range(n):
        fx = x - w / 2 + 0.16 + i * (w - 0.32) / max(1, n - 1)
        p.append(geo.blob((0.14, 0.14, 0.1), (fx, y + rnd.uniform(-0.06, 0.06), z + 0.44), blooms[i % len(blooms)],
                          p=2.8, rot=(0, 0, 45), segs=6, rings=3, name="bloom"))
    return p


def arch_glass(x, w, h_jamb, yf, z0=0.0, mat="window.shop", n=8):
    """Arched glazed opening (jambs to h_jamb, half-round on top)."""
    pts = [(x - w / 2, z0), (x + w / 2, z0)] + geo.arc_pts(x, h_jamb, w / 2, 0, 180, n)[:]
    pts = [(px - x, pz) for px, pz in pts]
    return geo.prism(pts, 0.04, (x, yf + 0.02, 0), mat, plane="xz", name="aglass")


def arch_frame(x, w, h_jamb, yf, mat, t=0.16, d=0.18, z0=0.0, n=8):
    path = [(x - w / 2, z0), (x + w / 2, z0)] + geo.arc_pts(x, h_jamb, w / 2, 0, 180, n)
    return geo.sweep2d(path, geo.round_profile(t, d, 0.06, 2, -0.02), mat, True, loc=(0, yf, 0), name="aframe")


def kwin(x, z0, w, h, yf, trim="plain.white", glass="window", t=0.12, out=0.13, sill=True, bar=True, hood=False,
         shutters=None, corner=0.0, sill_mat=None, shutter_rail=True):
    """Lean kit window: fat rounded frame swept around the opening (deep
    reveal), glass set back, one soft sash bar, rounded sill, optional stone
    hood and flat shutters (one mid rail each)."""
    zc = z0 + h / 2
    p = [geo.frame_ring(x, zc, w, h, yf, t=t, d=out, r=min(0.05, t * 0.4), seg=1, mat=trim, corner=corner,
                        name="wframe"),
         geo.box((w + 0.04, 0.02, h + 0.04), (x, yf + 0.012, zc), glass, skip=("-y",), name="wglass")]
    if bar:
        p.append(geo.box((0.05, 0.035, h), (x, yf + 0.04, zc), trim, skip=("-y",), name="wbar"))
    if sill:
        sd = out + 0.12
        p.append(geo.box((w + 2 * t + 0.12, sd, 0.1), (x, yf + sd / 2 - 0.01, z0 - t + 0.02), sill_mat or trim,
                         bevel=0.04, seg=1, bevel_edges="vis", skip=("-y",), name="wsill"))
    if hood:
        hd = out + 0.08
        p.append(geo.box((w + 2 * t + 0.14, hd, 0.16), (x, yf + hd / 2 - 0.01, z0 + h + t + 0.07), trim, bevel=0.05,
                         seg=1, bevel_edges="vis", skip=("-y",), name="whood"))
    if shutters:
        sw = w / 2 + 0.04
        for sg in (-1, 1):
            sx = x + sg * (w / 2 + t + sw / 2 + 0.02)
            p.append(geo.box((sw, 0.07, h + 2 * t - 0.04), (sx, yf + 0.035, zc), shutters, bevel=0.025, seg=1,
                             skip=("-y",), name="shutter"))
            if shutter_rail:
                p.append(geo.box((sw * 0.7, 0.03, 0.07), (sx, yf + 0.08, zc), shutters, skip=("-y",), name="srail"))
    return p


def kdoor(x, w, h, yf, mat="tint2", trim="plain.white", arch=True, step=True, knob="plain.gold", glass=False):
    """Lean kit door: chunky rounded (arched) frame, recessed door slab with
    two fat panels (or a glazed upper half), knob, one rounded stone step."""
    t = 0.15
    if arch:   # open path (no sill edge): right foot -> up -> over the arch -> left foot
        path = [(x + w / 2, 0.0)] + geo.arc_pts(x, h - w / 2, w / 2, 0, 180, 6) + [(x - w / 2, 0.0)]
    else:
        path = [(x + w / 2, 0.0), (x + w / 2, h), (x - w / 2, h), (x - w / 2, 0.0)]
    p = [geo.sweep2d(path, geo.round_profile(t, 0.17, 0.06, 1, -0.02), trim, False, loc=(0, yf, 0), name="dframe")]
    if arch:
        p.append(geo.prism(arch_pts(w / 2 + 0.02, h - w / 2, 6), 0.04, (x, yf + 0.02, 0), mat, plane="xz",
                           name="door"))
    else:
        p.append(geo.box((w + 0.04, 0.04, h), (x, yf + 0.02, h / 2), mat, skip=("-y",), name="door"))
    if glass:
        p.append(geo.box((w * 0.62, 0.03, h * 0.36), (x, yf + 0.05, h * 0.62), "window.shop", skip=("-y",),
                         name="dglass"))
        p.append(geo.box((w * 0.62, 0.05, h * 0.26), (x, yf + 0.05, h * 0.22), mat, bevel=0.02, skip=("-y",),
                         name="dpanel"))
    else:
        for zz in (h * 0.25, h * 0.6):
            p.append(geo.box((w * 0.6, 0.05, h * 0.26), (x, yf + 0.05, zz), mat, bevel=0.02, skip=("-y",),
                             name="dpanel"))
    p.append(geo.sphere(0.05, (x + w * 0.32, yf + 0.09, h * 0.45), knob, segs=6, rings=3, name="knob"))
    if step:
        p.append(geo.box((w + 0.5, 0.5, 0.16), (x, yf + 0.24, 0.08), "plain.stone", bevel=0.05, seg=1,
                         bevel_edges="vis", skip=("-y",), name="step"))
    return p


# ==========================================================================
# PARIS: Haussmann-ish cream stone, iron balconies, café arch, mansard tops
# ==========================================================================
PARIS_WALL = {2: "#F4E4C8", 3: "#EFDDBE", 4: "#F7EAD3"}
PARIS_ACCENT = {2: "#3D5A80", 3: "#2F6B57", 4: "#9A3B4A"}


def paris_body(floors):
    H = floors * FLOOR
    mats.set_color("tint", PARIS_WALL[floors])
    mats.set_color("tint2", PARIS_ACCENT[floors])
    wall = body_wall(H)
    p = []
    st = "plain.stucco"
    ds = 1 if floors != 3 else -1           # door side (café on the other side)
    # ground floor: heavy stone entablature + soft plinth
    p.append(geo.box((W - 0.02, 0.3, 0.3), (0, YF + 0.12, FLOOR - 0.02), st, bevel=0.1, seg=2, bevel_edges="vis",
                     skip=("-y",), name="entab"))
    p.append(geo.box((W - 0.04, 0.12, 0.36), (0, YF + 0.04, 0.18), st, bevel=0.05, seg=1, skip=("-y", "-z"),
                     name="plinth"))
    # café: big arched shop window (tint2 frame), striped marquise, flowers on the sill
    cx, cw = -ds * 0.82, 1.95
    p.append(arch_frame(cx, cw, 1.45, YF, "tint2", t=0.17, d=0.2, z0=0.4, n=6))
    p.append(arch_glass(cx, cw + 0.04, 1.45, YF, z0=0.4, n=6))
    for k in (-1, 1):
        p.append(geo.box((0.07, 0.035, 1.3), (cx + k * 0.33, YF + 0.05, 1.05), "tint2", skip=("-y",), name="mull"))
    p += B.curved_awning(cx - cw / 2 - 0.12, cx + cw / 2 + 0.12, YF, 2.05, 0.75, 0.42, 4, mat_a="tint2",
                         valance=0.18)
    p += planter_strip(cx, YF + 0.2, 0.4, cw - 0.1, d=0.3, box="plain.iron", seed=floors)
    # door: tall arched door in a stone surround
    p += kdoor(ds * 1.22, 0.98, 2.2, YF, trim=st)
    # upper floors: tall French windows with shutters, iron balconies
    for k in range(1, floors):
        z = k * FLOOR
        top = k == floors - 1
        full = k == 1 or (top and floors >= 3)          # continuous balconies (2nd + top floor)
        for x in (-0.98, 0.98):
            p += kwin(x, z + 0.35, 0.72, 1.62, YF, trim=st, t=0.12, out=0.13, sill=not full,
                      shutters="tint2" if not (top and floors == 4) else None, hood=(k == 1))
            if not full and not (floors == 4 and k == 2):
                p += iron_railing(x - 0.42, x + 0.42, YF + 0.2, z + 0.32, h=0.55, spacing=0.28, sides=0.16,
                                  curls=False)
        if full:
            sz = z + 0.32
            p.append(geo.box((W - 0.1, 0.62, 0.14), (0, YF + 0.3, sz - 0.07), st, bevel=0.05, seg=1,
                             bevel_edges="vis", skip=("-y",), name="bslab"))
            p += iron_railing(-1.92, 1.92, YF + 0.56, sz, h=0.72, spacing=0.32, sides=0.5)
            for i, x in enumerate((-1.55, 1.55) if k == 1 else (0.0,)):
                p += pot_plant(x, YF + 0.33, sz, s=1.0, bloom=("plain.red", "plain.pink")[i % 2], seed=k * 7 + i)
    # top cornice: fat stone roll + band
    p.append(geo.box((W, 0.42, 0.3), (0, YF + 0.17, H - 0.15), st, bevel=0.11, seg=2, skip=("-y",), name="cornice"))
    p.append(geo.box((W - 0.1, 0.16, 0.12), (0, YF + 0.06, H - 0.38), st, bevel=0.05, seg=1, skip=("-y",),
                     name="cornice2"))
    # soft corner quoin strips
    for s in (-1, 1):
        p.append(geo.box((0.2, 0.08, H - FLOOR - 0.5), (s * (HALF - 0.13), YF + 0.03, (H + FLOOR) / 2 - 0.15), st,
                         bevel=0.035, seg=1, skip=("-y",), name="quoin"))
    p += back_windows(floors)
    return finish_body(wall, p, f"paris_body_{floors}", H, back=floors < 4)


for _f in (2, 3, 4):
    model(f"paris_body_{_f}", "paris", dims={"x": (4.0, 4.0), "y": (4.0, 5.2), "z": (_f * FLOOR, _f * FLOOR)},
          budget=4000)((lambda f: (lambda: [paris_body(f)]))(_f))


def chimney_stack(x, y, z0, h, length=1.2, along="y", pots=4):
    """Paris party-wall chimney stack: a long rounded block with a row of
    terracotta pots."""
    sx, sy = (0.5, length) if along == "y" else (length, 0.5)
    p = [geo.box((sx, sy, h), (x, y, z0 + h / 2), "tint", bevel=0.08, seg=2, bevel_edges="z", name="stack"),
         geo.box((sx + 0.12, sy + 0.12, 0.14), (x, y, z0 + h + 0.05), "plain.stucco", bevel=0.05, seg=1,
                 bevel_edges="vis", name="stackcap")]
    for i in range(pots):
        t = (i + 0.5) / pots - 0.5
        px, py = (x, y + t * (length - 0.2)) if along == "y" else (x + t * (length - 0.2), y)
        p.append(geo.cyl(0.085, 0.3, (px, py, z0 + h + 0.27), TERRA, r2=0.065, segs=8, name="cpot"))
    return p


def square_lathe(prof, loc=(0, 0, 0), mat="plain.roof", name="sqlathe"):
    """Lathe with 4 segments turned 45 deg: a square (hipped / curved mansard)
    roof from a (radius-to-corner, z) profile. Never gets extra segments."""
    keep = geo.SEG_SCALE
    geo.set_seg_scale(None)
    try:
        return geo.lathe(prof, loc, mat, segs=4, rot=(0, 0, 45), name=name)
    finally:
        geo.set_seg_scale(keep)


def arch_pts(hw, hj, n=6):
    """Arch outline (x, z): flat bottom, straight jambs to hj, half-round top."""
    return [(-hw, 0.0), (hw, 0.0)] + geo.arc_pts(0, hj, hw, 0, 180, n)[:]


def mansard_dormer(x, y_face, z0, w=0.8, h=1.0, depth=0.9, round_top=True):
    """Stone dormer poking out of a steep mansard slope, front face at y_face
    (facing +Y): arch-shaped stone body with a slate hood, white framed
    round-topped window (round_top) or a little pediment + square window."""
    p = []
    st = "plain.stucco"
    hw = w / 2 + 0.12
    if round_top:
        hj = h - hw
        body = geo.prism(arch_pts(hw, hj), depth, (x, y_face - depth / 2, z0), st, plane="xz", name="dormer")
        p.append(body)
        hood = geo.prism(arch_pts(hw + 0.1, hj + 0.04), depth - 0.05, (x, y_face - depth / 2 - 0.08, z0 + 0.02),
                         "plain.roofslate", plane="xz", name="dcap")
        p.append(hood)
        gw = w / 2 - 0.06
        gpts = arch_pts(gw, hj - 0.12, 6)
        p.append(geo.sweep2d([(x + a, z0 + 0.14 + b) for a, b in gpts], geo.round_profile(0.09, 0.12, 0.04, 1, -0.02),
                             "plain.white", True, loc=(0, y_face, 0), name="dframe"))
        p.append(geo.prism(gpts, 0.03, (x, y_face + 0.0, z0 + 0.14), "window", plane="xz", name="dglass"))
        p.append(geo.box((0.06, 0.05, hj - 0.1), (x, y_face + 0.03, z0 + 0.14 + (hj - 0.1) / 2), "plain.white",
                         name="dbar"))
    else:
        p.append(geo.box((w + 0.24, depth, h), (x, y_face - depth / 2, z0 + h / 2), st, bevel=0.06, seg=2,
                         bevel_edges="vis", name="dormer"))
        p.append(geo.prism([(-w / 2 - 0.2, 0.0), (0.0, 0.42), (w / 2 + 0.2, 0.0)], depth + 0.14,
                           (x, y_face - depth / 2 + 0.05, z0 + h - 0.04), "plain.roofslate", plane="xz", bevel=0.04,
                           name="dcap"))
        p += B.window(x, z0 + 0.18, w - 0.16, h - 0.4, y_face, trim="plain.white", t=0.09, out=0.1, sill=False,
                      transom=0.6)
    return p


def paris_mansard(kind):
    mats.set_color("tint", "#F2E2C6")
    slate = "plain.roofslate"
    p = []
    st = "plain.stucco"
    if kind == "a":
        # classic broken mansard: steep lower slope, low hip on top, zinc roll at the break
        p.append(geo.box((3.92, 3.92, 1.9), (0, 0, 0.95), slate, taper=(0.72, 0.72), bevel=0.08, seg=2,
                         bevel_edges="vis", name="lower"))
        p.append(geo.box((2.9, 2.9, 0.62), (0, 0, 2.18), slate, taper=(0.12, 0.12), bevel=0.1, seg=2,
                         bevel_edges="vis", name="upper"))
        p.append(geo.sweep2d(geo.rrect_pts(0, 0, 2.86, 2.86, 0.12, 2), geo.round_profile(0.1, 1.96, 0.05, 1, 1.84),
                             "plain.zinc", True, plane="xy", name="breakroll"))
        p.append(geo.sphere(0.12, (0, 0, 2.52), "plain.zinc", segs=8, rings=4, name="finial"))
        for x in (-0.95, 0.95):
            p += mansard_dormer(x, 1.97, 0.18, w=0.72, h=1.12, depth=0.9)
        p += B.facade_back(mansard_dormer(0.0, 1.97, 0.18, w=0.72, h=1.05, depth=0.9))
        p += chimney_stack(1.62, -0.35, 0.0, 2.35, length=1.5, pots=4)
        p += chimney_stack(-1.62, -0.9, 0.0, 2.1, length=0.6, pots=2)
    else:
        # bell-curved mansard (square lathe), round oeil-de-boeuf dormers, iron crest
        r2 = math.sqrt(2)
        prof = [(1.96 * r2, 0.0), (1.98 * r2, 0.25), (1.9 * r2, 0.9), (1.68 * r2, 1.5), (1.32 * r2, 1.92),
                (1.2 * r2, 2.02), (0.75 * r2, 2.22), (0.0, 2.3)]
        roof = square_lathe(prof, (0, 0, 0), slate, name="bell")
        p.append(roof)
        p.append(geo.sweep2d(geo.rrect_pts(0, 0, 2.3, 2.3, 0.1, 2), geo.round_profile(0.1, 2.08, 0.05, 1, 1.96),
                             "plain.zinc", True, plane="xy", name="breakroll"))
        # iron cresting along the top
        p += iron_railing(-0.95, 0.95, 0.95, 2.04, h=0.32, spacing=0.32, curls=True)
        for x in (-1.15, 0.0, 1.15):
            y = 2.0
            z = 0.78
            p.append(geo.box((0.64, 0.7, 0.66), (x, y - 0.35, z), st, bevel=0.1, seg=1, name="oeilbox"))
            p.append(geo.torus(0.22, 0.07, (x, y + 0.02, z), "plain.white", rot=(90, 0, 0), segs=10, rsegs=4,
                               rscale=(1.0, 1.3), name="oeil"))
            p.append(geo.lathe([(0.2, 0.0), (0.2, 0.03), (0.0, 0.03)], (x, y - 0.02, z), "window", rot=(-90, 0, 0),
                               segs=10, name="oeilglass"))
            p.append(geo.sphere(0.4, (x, y - 0.4, z + 0.33), slate, scale=(1.0, 1.0, 0.55), segs=8, rings=4,
                                name="oeilcap"))
        p += chimney_stack(-0.5, -1.55, 0.0, 2.55, length=1.3, along="x", pots=4)
        p += chimney_stack(1.62, -0.6, 0.0, 2.2, length=0.6, pots=2)
    # stone parapet lip all round where the roof meets the body cornice
    p.append(geo.sweep2d(geo.rrect_pts(0, 0, 3.86, 3.86, 0.14, 2), geo.round_profile(0.12, 0.24, 0.06, 1, 0.0),
                         st, True, plane="xy", name="lip"))
    return finish_top(p, f"paris_mansard_{kind}")


for _k in ("a", "b"):
    model(f"paris_mansard_{_k}", "paris", dims={"x": (4.0, 4.0), "z": (2.2, 3.1)}, budget=2500,
          ao=TOP_AO)((lambda k: (lambda: [paris_mansard(k)]))(_k))


# ==========================================================================
# TOKYO: pastel shop-houses with vertical signs, awnings, AC units, balconies
# ==========================================================================
TOKYO_WALL = {2: "#F7CFD3", 3: "#BFE0F0", 4: "#F4E7B3"}
TOKYO_ACCENT = {2: "#E24C3F", 3: "#F28C28", 4: "#3A9A6C"}
TOKYO_AWNING = {2: "plain.mint", 3: "plain.coral", 4: "plain.sky"}
TOKYO_NOREN = {2: "plain.navy", 3: "plain.navy", 4: "plain.lacquer"}


def ac_unit(x, y, z, wall=True):
    """Chunky outdoor AC unit (front at y + 0.32): white box, round fan grille
    with a cross, little feet / wall brackets and a pipe."""
    p = [geo.box((0.78, 0.3, 0.52), (x, y + 0.17, z + 0.28), "plain.white", bevel=0.06, seg=1, name="ac"),
         geo.lathe([(0.19, 0.0), (0.19, 0.03), (0.0, 0.03)], (x - 0.12, y + 0.31, z + 0.28), "plain.stone",
                   rot=(-90, 0, 0), segs=10, name="fan")]
    for a in (45, -45):
        p.append(geo.box((0.34, 0.02, 0.035), (x - 0.12, y + 0.345, z + 0.28), "plain.dark", rot=(0, a, 0),
                         name="grille"))
    p.append(geo.box((0.14, 0.03, 0.26), (x + 0.25, y + 0.33, z + 0.28), "plain.stone", name="vent"))
    if wall:
        for dx in (-0.28, 0.28):
            p.append(geo.box((0.035, 0.34, 0.035), (x + dx, y + 0.17, z + 0.0), "plain.metal", name="bracket"))
            p.append(geo.box((0.035, 0.035, 0.3), (x + dx, y + 0.02, z + 0.15), "plain.metal", name="bracket"))
    p.append(geo.tube((x + 0.39, y + 0.15, z + 0.18), (x + 0.5, y + 0.02, z + 0.18), 0.03, "plain.white", segs=5))
    return p


def vertical_sign(x, yf, z0, z1, mat="tint2", glyph="plain.black", seed=0):
    """Blade sign sticking out from the facade: tint2 body, white faces with
    chunky 'character' blocks on both sides, a row of bulbs on top."""
    rnd = random.Random(seed)
    h = z1 - z0
    yc = yf + 0.55
    p = [geo.box((0.2, 0.9, h), (x, yc, (z0 + z1) / 2), mat, bevel=0.07, seg=2, name="vsign"),
         geo.box((0.24, 0.66, h - 0.3), (x, yc, (z0 + z1) / 2), "plain.white", bevel=0.04, seg=1, name="vface")]
    n = max(2, int((h - 0.4) / 0.42))
    for i in range(n):
        zc = z1 - 0.38 - i * (h - 0.5) / n
        for sx in (-1, 1):
            q = rnd.random()
            p.append(geo.box((0.035, 0.4 if q < 0.5 else 0.26, 0.26), (x + sx * 0.125, yc + (0.0 if q < 0.5 else
                                                                                               -0.07), zc),
                             glyph if i % 3 else mat, skip=(("-x",) if sx > 0 else ("+x",)), name="glyph"))
            if q >= 0.5:
                p.append(geo.box((0.035, 0.1, 0.3), (x + sx * 0.125, yc + 0.15, zc), glyph,
                                 skip=(("-x",) if sx > 0 else ("+x",)), name="glyph"))
    for k in range(3):
        p.append(geo.sphere(0.06, (x, yc - 0.3 + k * 0.3, z1 + 0.06), "lamp", segs=6, rings=3, name="bulb"))
    for zz in (z0 + 0.2, z1 - 0.2):
        p.append(geo.box((0.06, 0.12, 0.06), (x, yf + 0.06, zz), "plain.metal", name="vbracket"))
    return p


def tokyo_window(x, z0, w, h, yf, curtain=None):
    """Aluminium sliding window: boxy fat frame, two panes, one half-drawn curtain."""
    p = kwin(x, z0, w, h, yf, trim="plain.white", t=0.11, out=0.12, sill=True, bar=True)
    if curtain:
        p.append(geo.box((w * 0.32, 0.025, h - 0.05), (x - w * 0.33, yf + 0.03, z0 + h / 2), curtain, skip=("-y",),
                         name="curtain"))
    return p


def jp_balcony(x, w, z, yf, plants=True, seed=0):
    """Small balcony: slab + solid white parapet panel with a rail on top,
    potted plants peeking over and a laundry pole with a towel."""
    d = 0.7
    p = [geo.box((w, d, 0.14), (x, yf + d / 2, z - 0.07), "plain.white", bevel=0.05, seg=1, bevel_edges="vis",
                 skip=("-y",), name="jslab"),
         geo.box((w, 0.08, 0.46), (x, yf + d - 0.04, z + 0.23), "plain.white", bevel=0.04, seg=1, name="jpanel"),
         geo.box((w + 0.04, 0.1, 0.07), (x, yf + d - 0.04, z + 0.86), "plain.metal", bevel=0.025, name="jrail")]
    for sx in (-1, 0, 1):
        p.append(geo.box((0.04, 0.04, 0.4), (x + sx * (w / 2 - 0.04), yf + d - 0.04, z + 0.65), "plain.metal",
                         skip=("-z", "+z"), name="jpost"))
    for sx in (-1, 1):
        p.append(geo.box((0.08, d - 0.08, 0.46), (x + sx * (w / 2 - 0.04), yf + d / 2 - 0.04, z + 0.23), "plain.white",
                         bevel=0.03, name="jside"))
    if plants:
        p += pot_plant(x - w / 2 + 0.3, yf + 0.35, z, s=1.15, bloom=None, seed=seed)
        p += pot_plant(x - w / 2 + 0.68, yf + 0.38, z, s=0.95, bloom="plain.pink", seed=seed + 1)
    # laundry pole + towel
    p.append(geo.tube((x - w / 2 + 0.1, yf + d - 0.2, z + 1.55), (x + w / 2 - 0.1, yf + d - 0.2, z + 1.55), 0.02,
                      "plain.metal", segs=4))
    p.append(geo.box((0.34, 0.03, 0.42), (x + 0.12, yf + d - 0.2, z + 1.33), ("plain.yellow", "plain.sky")[seed % 2],
                     bevel=0.012, name="towel"))
    return p


def tokyo_body(floors):
    H = floors * FLOOR
    mats.set_color("tint", TOKYO_WALL[floors])
    mats.set_color("tint2", TOKYO_ACCENT[floors])
    wall = body_wall(H, bevel=0.12)
    p = []
    aw = TOKYO_AWNING[floors]
    # --- ground floor shop: wide glazed front with sliding doors, noren, awning, shop sign
    sx, sw, sh = -0.5, 2.6, 2.05
    p.append(geo.frame_ring(sx, 0.12 + sh / 2, sw, sh, YF, t=0.12, d=0.14, r=0.04, seg=1, mat="plain.metal",
                            name="shopframe"))
    p.append(geo.box((sw + 0.04, 0.02, sh), (sx, YF + 0.012, 0.12 + sh / 2), "window.shop", skip=("-y",),
                     name="shopglass"))
    for k in (-1, 0, 1):
        p.append(geo.box((0.06, 0.035, sh), (sx + k * sw / 3 + (0.0 if k else 0.0), YF + 0.04, 0.12 + sh / 2),
                         "plain.metal", skip=("-y",), name="mull"))
    p.append(geo.box((sw + 0.2, 0.2, 0.12), (sx, YF + 0.1, 0.06), "plain.stone", bevel=0.04, seg=1, skip=("-y",),
                     name="sill"))
    nm = TOKYO_NOREN[floors]
    for i in range(3):  # noren curtain over the doorway
        nx = sx - 0.2 + (i - 1) * 0.44
        p.append(geo.box((0.4, 0.04, 0.62), (nx, YF + 0.2, 1.86), nm, bevel=0.015, name="noren"))
    p.append(geo.lathe([(0.12, 0.0), (0.12, 0.02), (0.0, 0.02)], (sx - 0.2, YF + 0.22, 1.86), "plain.white",
                       rot=(-90, 0, 0), segs=10, name="mon"))
    p.append(geo.tube((sx - 0.9, YF + 0.2, 2.17), (sx + 0.5, YF + 0.2, 2.17), 0.025, "plain.wood", segs=5))
    # slanted awning with a white lip
    p.append(geo.box((sw + 0.5, 0.95, 0.1), (sx, YF + 0.45, 2.42), aw, rot=(-14, 0, 0), bevel=0.04, seg=1,
                     name="awning"))
    p.append(geo.box((sw + 0.52, 0.08, 0.2), (sx, YF + 0.92, 2.25), "plain.white", bevel=0.04, seg=1,
                     name="awnlip"))
    # shop sign board above the awning
    p.append(geo.box((sw + 0.3, 0.16, 0.48), (sx, YF + 0.08, 2.9), "plain.white", bevel=0.06, seg=2, skip=("-y",),
                     name="signboard"))
    for i, gx in enumerate((-0.9, -0.3, 0.3, 0.9)):
        p.append(geo.box((0.34, 0.035, 0.3), (sx + gx, YF + 0.17, 2.9), ("tint2", "plain.black")[i % 2],
                         skip=("-y",), name="glyph"))
    # red paper lantern by the shop
    p.append(geo.sphere(0.2, (sx - sw / 2 - 0.05, YF + 0.42, 1.9), "lamp.red", scale=(1, 1, 1.3), segs=10, rings=6,
                        name="chochin"))
    for dz in (-0.26, 0.26):
        p.append(geo.cyl(0.1, 0.06, (sx - sw / 2 - 0.05, YF + 0.42, 1.9 + dz), "plain.black", segs=8, bevel=0.015,
                         name="lcap"))
    p.append(geo.box((0.04, 0.42, 0.04), (sx - sw / 2 - 0.05, YF + 0.21, 2.2), "plain.dark", name="lbracket"))
    # side door (tint2, glazed) + doorstep plant
    p += kdoor(1.38, 0.8, 2.1, YF, trim="plain.white", arch=False, glass=True, knob="plain.metal")
    p += pot_plant(1.9 - 0.05, YF + 0.45, 0.0, s=1.3, bloom=None, seed=floors)
    # drainpipe
    p.append(geo.tube((1.93, YF + 0.08, 0.0), (1.93, YF + 0.08, H - 0.2), 0.045, "plain.metal", segs=6))
    # --- upper floors
    for k in range(1, floors):
        z = k * FLOOR
        bal = (k % 2 == 1) if floors != 2 else True
        p += tokyo_window(-0.62, z + 0.75, 1.75, 1.25, YF, curtain=("plain.pink", "plain.sky", "plain.yellow")[k % 3])
        if bal:
            p += jp_balcony(1.12, 1.45, z + 0.12, YF, plants=not (floors == 4 and k == 3), seed=k + floors)
            p += ac_unit(1.4, YF, z + 0.12, wall=False)
        else:
            p += kwin(1.15, z + 0.95, 0.8, 1.0, YF, trim="plain.white", t=0.1, out=0.1, sill=True)
            p += ac_unit(-0.6, YF, z + 0.1)
        # floor band
        p.append(geo.box((W - 0.04, 0.08, 0.12), (0, YF + 0.03, z), "plain.white", bevel=0.03, seg=1, skip=("-y",),
                         name="band"))
    p += vertical_sign(-1.86, YF, FLOOR + 0.35, min(H - 0.45, FLOOR + 0.35 + 2.5 + 1.2 * (floors - 2)),
                       seed=floors)
    # fat coping on top
    p.append(geo.box((W, 0.3, 0.22), (0, YF + 0.08, H - 0.11), "plain.white", bevel=0.08, seg=2, skip=("-y",),
                     name="coping"))
    p += back_windows(floors)
    return finish_body(wall, p, f"tokyo_body_{floors}", H, back=floors < 4)


for _f in (2, 3, 4):
    model(f"tokyo_body_{_f}", "tokyo", dims={"x": (4.0, 4.0), "y": (4.0, 5.2), "z": (_f * FLOOR, _f * FLOOR)},
          budget=4000)((lambda f: (lambda: [tokyo_body(f)]))(_f))


def corrugated_slope(x0, x1, ys, zs, ribs=12, amp=0.06, mat="plain.roof", thick=0.1, sub=4, name="tiles"):
    """Japanese tile roof slope: a surface along the (y, z) curve `ys/zs`, rippled
    across X into round tile ribs, with a thick front lip. Returns one part."""
    import bmesh
    bm = bmesh.new()
    nx = ribs * sub
    top, bot = [], []
    for j, (y, z) in enumerate(zip(ys, zs)):
        rt, rb = [], []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            bump = amp * abs(math.sin(math.pi * i / sub))
            rt.append(bm.verts.new((x, y, z + bump)))
            rb.append(bm.verts.new((x, y, z + bump - thick)))
        top.append(rt)
        bot.append(rb)
    nj = len(ys)
    for j in range(nj - 1):
        for i in range(nx):
            bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
            bm.faces.new((bot[j][i + 1], bot[j][i], bot[j + 1][i], bot[j + 1][i + 1]))
    for i in range(nx):  # eave edge + ridge edge
        bm.faces.new((top[0][i + 1], top[0][i], bot[0][i], bot[0][i + 1]))
        bm.faces.new((top[-1][i], top[-1][i + 1], bot[-1][i + 1], bot[-1][i]))
    for j in range(nj - 1):  # side ends
        bm.faces.new((top[j][0], top[j + 1][0], bot[j + 1][0], bot[j][0]))
        bm.faces.new((top[j + 1][-1], top[j][-1], bot[j][-1], bot[j + 1][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return geo.finish(bm, mat, name, shade="smooth", recalc=False)


def tokyo_top(kind):
    p = []
    if kind == "a":
        mats.set_color("tint", "#F2E6D8")
        mats.set_color("tint2", "#E24C3F")
        # flat roof: soft parapet ring, fence, water tank, stair hut, plants, laundry
        p.append(geo.sweep2d(geo.rrect_pts(0, 0, 3.7, 3.7, 0.1, 2), geo.round_profile(0.15, 0.32, 0.06, 1, 0.0),
                             "plain.white", True, plane="xy", name="parapet"))
        p.append(geo.box((3.7, 3.7, 0.04), (0, 0, 0.02), "plain.stone", skip=("-z",), name="deck"))
        for (a, b, c) in ((-1.92, 1.92, 1.92),):
            p.append(geo.box((3.84, 0.1, 0.08), (0, c, 1.15), "plain.metal", bevel=0.03, name="fence"))
            p.append(geo.box((3.84, 0.035, 0.05), (0, c, 0.7), "plain.metal", name="fence"))
            for i in range(5):
                p.append(geo.box((0.07, 0.07, 0.85), (-1.9 + i * 3.8 / 4, c, 0.72), "plain.metal",
                                 skip=("-z", "+z"), name="fpost"))
        for sx in (-1, 1):
            p.append(geo.box((0.1, 3.84, 0.08), (sx * 1.92, 0, 1.15), "plain.metal", bevel=0.03, name="fence"))
            for i in range(1, 4):
                p.append(geo.box((0.07, 0.07, 0.85), (sx * 1.92, -1.9 + i * 3.8 / 4, 0.72), "plain.metal",
                                 skip=("-z", "+z"), name="fpost"))
        # water tank on legs
        tx, ty = 0.95, -0.85
        p.append(geo.cyl(0.55, 1.0, (tx, ty, 1.35), "plain.sky", segs=14, bevel=0.08, seg=2, name="tank"))
        p.append(geo.torus(0.555, 0.04, (tx, ty, 1.35), "plain.white", segs=14, rsegs=4, name="tankband"))
        p.append(geo.sphere(0.55, (tx, ty, 1.85), "plain.sky", scale=(1, 1, 0.3), segs=14, rings=5, name="tanktop"))
        for a in (45, 135, 225, 315):
            d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * 0.38
            p.append(geo.box((0.07, 0.07, 0.86), (tx + d.x, ty + d.y, 0.43), "plain.metal", name="leg"))
        p.append(geo.box((0.9, 0.9, 0.06), (tx, ty, 0.84), "plain.metal", bevel=0.02, name="tankdeck"))
        # stair hut with a little roof + door
        hx, hy = -1.05, -0.95
        p.append(geo.box((1.4, 1.3, 1.9), (hx, hy, 0.95), "tint", bevel=0.08, seg=2, bevel_edges="vis", name="hut"))
        p.append(geo.box((1.6, 1.5, 0.14), (hx, hy, 1.95), "plain.roof", bevel=0.05, seg=1, name="hutroof"))
        p += kdoor(hx, 0.7, 1.6, hy + 0.65, mat="tint2", trim="plain.white", arch=False, step=False,
                   knob="plain.metal")
        # plants + laundry line
        p += pot_plant(-1.4, 1.35, 0.04, s=1.5, bloom="plain.red", seed=3)
        p += pot_plant(-0.85, 1.45, 0.04, s=1.2, bloom=None, seed=4)
        p += greenery.bloom((1.45, 1.4, 0.5), "plain.pink", r=0.1)
        p += pot_plant(1.45, 1.4, 0.04, s=1.0, bloom=None, seed=5)
        p.append(geo.tube((-0.3, 0.6, 1.5), (1.6, 0.6, 1.5), 0.015, "plain.white", segs=4))
        for i, (x, m) in enumerate(((0.0, "plain.yellow"), (0.45, "plain.sky"), (0.9, "plain.pink"),
                                    (1.3, "plain.white"))):
            p.append(geo.box((0.32, 0.03, 0.4 - 0.06 * (i % 2)), (x, 0.6, 1.3 + 0.03 * (i % 2)), m, bevel=0.01,
                             name="laundry"))
        return finish_top(p, "tokyo_top_a")
    # --- b: small tiled curved roof (ridge along X), attic band, gable ends
    mats.set_color("tint", "#F6EFE2")
    attic = 0.75
    p.append(geo.box((3.9, 3.9, attic), (0, 0, attic / 2), "tint", bevel=0.06, seg=1, bevel_edges="z", name="attic"))
    p.append(geo.box((3.94, 3.94, 0.1), (0, 0, attic - 0.3), "plain.wooddark", bevel=0.03, name="beam"))
    for x in (-1.3, 0.0, 1.3):
        p.append(geo.box((0.12, 3.94, attic), (x, 0, attic / 2), "plain.wooddark", name="post"))
    ridge_z = 2.15
    eave = 2.25

    def curve(t):  # t: 0 at the eave .. 1 at the ridge; concave (sags in the middle)
        return attic - 0.05 + (ridge_z - attic + 0.05) * (t ** 1.35)
    ts = [i / 4 for i in range(5)]
    for s in (-1, 1):
        ys = [s * eave * (1 - t) for t in ts]
        zs = [curve(t) for t in ts]
        sl = corrugated_slope(-2.0, 2.0, ys, zs, ribs=9, amp=0.08, sub=3, name="tiles")
        # sweep the eave corners up (toy pagoda flick)
        geo.deform(sl, lambda v: Vector((v.x, v.y, v.z + 0.3 * max(0.0, (abs(v.x) - 1.2) / 0.8) ** 2 *
                                         max(0.0, (abs(v.y) - 1.2) / 1.1) ** 1.5)))
        p.append(sl)
    for s_ in (-1, 1):  # eave fascia boards
        p.append(geo.box((4.0, 0.1, 0.12), (0, s_ * (eave - 0.12), attic - 0.24), "plain.wooddark", name="fascia"))
    # gable ends: curved triangles of plaster + dark timber
    gpts = [(eave * (1 - t), curve(t) - 0.08) for t in ts] + [(-eave * (1 - t), curve(t) - 0.08) for t in ts[::-1]]
    gpts = [(y, z) for y, z in gpts if abs(y) <= 1.95] + [(-1.95, attic), (1.95, attic)]
    gpts = sorted(set(gpts), key=lambda q: math.atan2(q[1] - 1.0, q[0]))
    for sx in (-1, 1):
        g = geo.prism(gpts, 0.1, (sx * 1.9, 0, 0), "tint", plane="yz", name="gable")
        p.append(g)
        p.append(geo.box((0.12, 0.1, ridge_z - attic - 0.2), (sx * 1.96, 0, (ridge_z + attic) / 2 - 0.1),
                         "plain.wooddark", name="gpost"))
    # fat ridge with upturned end tiles
    p.append(geo.cyl(0.16, 3.7, (0, 0, ridge_z + 0.08), "plain.roof", rot=(0, 90, 0), segs=10, bevel=0.04,
                     name="ridgecap"))
    for sx in (-1, 1):
        p.append(geo.blob((0.3, 0.42, 0.5), (sx * 1.82, 0, ridge_z + 0.25), "plain.roof", p=3.0, segs=8, rings=5,
                          name="onigawara"))
    return B.clamp_x(util.static(p, "tokyo_top_b"))


for _k in ("a", "b"):
    model(f"tokyo_top_{_k}", "tokyo", dims={"x": (4.0, 4.0), "z": (1.6, 3.1)}, budget=2500,
          ao=TOP_AO)((lambda k: (lambda: [tokyo_top(k)]))(_k))


# ==========================================================================
# BARCELONA: warm stucco, louvred shutters, flower balconies, terracotta tops
# ==========================================================================
BCN_WALL = {2: "#F2C79A", 3: "#EFA98C", 4: "#F5D9A0"}
BCN_ACCENT = {2: "#3F8F6B", 3: "#3A79B8", 4: "#2E8C8A"}
MOSAIC = ("plain.sky", "plain.yellow", "plain.coral", "plain.mint", "plain.white", "plain.blue")


def trailing(x, y, z, s=1.0, seed=0):
    """Green trailing plant spilling over a balcony edge (two soft lumps)."""
    return [geo.blob((0.3 * s, 0.2 * s, 0.46 * s), (x, y, z - 0.08 * s), "leaf", p=2.4, rot=(0, 0, seed * 20),
                     segs=7, rings=4, name="trail")]


def bcn_balcony(x, w, z, yf, seed=0, pots=2, flag=False):
    """Small Barcelona balcony: rounded stone slab on a console, iron railing,
    geranium pots and greenery spilling over the edge."""
    d = 0.55
    p = [geo.box((w, d, 0.13), (x, yf + d / 2, z - 0.065), "plain.stucco", bevel=0.05, seg=1, bevel_edges="vis",
                 skip=("-y",), name="bslab")]
    p += iron_railing(x - w / 2 + 0.04, x + w / 2 - 0.04, yf + d - 0.06, z, h=0.7, spacing=0.26, sides=d - 0.1,
                      curls=w > 1.5)
    blooms = ("plain.red", "plain.pink", "plain.red")
    for i in range(pots):
        px = x - w / 2 + 0.28 + i * (w - 0.56) / max(1, pots - 1)
        p += pot_plant(px, yf + 0.25, z, s=1.05, bloom=blooms[(i + seed) % 3], seed=seed * 5 + i)
    p += trailing(x + (w / 2 - 0.25) * (1 if seed % 2 else -1), yf + d + 0.02, z - 0.05, s=1.0, seed=seed)
    if flag:
        # striped flag hanging from the railing
        fx = x + 0.1
        for i in range(5):
            p.append(geo.box((0.12, 0.03, 0.75), (fx - 0.24 + i * 0.12, yf + d + 0.0, z + 0.32),
                             "plain.yellow" if i % 2 == 0 else "plain.red", skip=("-y",), name="flag"))
    return p


def tile_skirt(yf, n=8, z0=0.05, h=0.55):
    """Chunky blue/white azulejo skirting along the ground floor."""
    p = [geo.box((W - 0.06, 0.1, h), (0, yf + 0.04, z0 + h / 2), "plain.white", bevel=0.04, seg=1,
                 skip=("-y", "-z"), name="skirt")]
    for i in range(n):
        x = -W / 2 + 0.25 + i * (W - 0.5) / (n - 1)
        p.append(geo.box((0.3, 0.035, 0.3), (x, yf + 0.1, z0 + h / 2), ("plain.sky", "plain.blue")[i % 2],
                         rot=(0, 45, 0), skip=("-y",), name="azulejo"))
    return p


def bcn_body(floors):
    H = floors * FLOOR
    mats.set_color("tint", BCN_WALL[floors])
    mats.set_color("tint2", BCN_ACCENT[floors])
    wall = body_wall(H)
    p = []
    st = "plain.stucco"
    ds = -1 if floors == 3 else 1
    # ground floor: arched shop + arched door, tile skirting, stone band
    sx = -ds * 0.85
    p.append(arch_frame(sx, 1.55, 1.55, YF, "tint2", t=0.16, d=0.2, z0=0.0, n=6))
    p.append(arch_glass(sx, 1.59, 1.55, YF, z0=0.0, n=6))
    p.append(geo.box((0.07, 0.035, 1.55), (sx, YF + 0.05, 0.78), "tint2", skip=("-y",), name="mull"))
    p.append(geo.box((1.55, 0.035, 0.07), (sx, YF + 0.05, 1.55), "tint2", skip=("-y",), name="transom"))
    p += kdoor(ds * 1.25, 0.95, 2.2, YF, trim=st, step=True)
    p += tile_skirt(YF)
    p.append(geo.box((W - 0.02, 0.26, 0.24), (0, YF + 0.1, FLOOR - 0.04), st, bevel=0.08, seg=2, bevel_edges="vis",
                     skip=("-y",), name="band"))
    p += pot_plant(-ds * 1.85 + ds * 0.1, YF + 0.35, 0.0, s=1.5, bloom="plain.red", seed=floors)
    # upper floors: tall balcony doors with louvred shutters + flowery balconies
    for k in range(1, floors):
        z = k * FLOOR
        full = floors == 3 and k == 1
        plain = floors == 4 and k == 2           # keep the 4-storey body inside its budget
        for i, x in enumerate((-0.98, 0.98)):
            p += kwin(x, z + 0.25 + (0.25 if plain else 0.0), 0.7, 1.8 - (0.25 if plain else 0.0), YF, trim=st,
                      t=0.11, out=0.12, sill=plain, shutters="tint2", hood=(k == floors - 1), shutter_rail=floors < 4)
            if not full and not plain:
                p += bcn_balcony(x, 1.1, z + 0.22, YF, seed=k * 3 + i, pots=1, flag=(floors == 4 and k == 1 and i))
        if full:
            p += bcn_balcony(0.0, W - 0.2, z + 0.22, YF, seed=k, pots=3, flag=True)
        if k < floors - 1:
            p.append(geo.box((W - 0.06, 0.1, 0.12), (0, YF + 0.04, z + FLOOR - 0.02), st, bevel=0.04, seg=1,
                             skip=("-y",), name="band"))
    # cornice with a soft wavy crest
    p.append(geo.box((W, 0.36, 0.26), (0, YF + 0.14, H - 0.13), st, bevel=0.1, seg=2, skip=("-y",), name="cornice"))
    p += back_windows(floors)
    return finish_body(wall, p, f"bcn_body_{floors}", H, back=floors < 4)


for _f in (2, 3, 4):
    model(f"bcn_body_{_f}", "barcelona", dims={"x": (4.0, 4.0), "y": (4.0, 5.2), "z": (_f * FLOOR, _f * FLOOR)},
          budget=4000)((lambda f: (lambda: [bcn_body(f)]))(_f))


def wavy_crest(x0, x1, base, amp, waves, n=24):
    """Contour (x, z) of a wavy parapet top, closed down to z=0."""
    pts = [(x0, 0.0), (x1, 0.0)]
    for i in range(n + 1):
        t = 1 - i / n
        x = x0 + (x1 - x0) * t
        z = base + amp * (0.5 + 0.5 * math.cos(math.tau * waves * (t - 0.5)))
        pts.append((x, z))
    return pts


def parasol(c, R=1.1, h=2.2, n=8, mats_=("plain.coral", "plain.white"), tilt=(0, 0), seed=0):
    """Striped parasol (gores + scallops) on a pole, base at c."""
    c = Vector(c)
    ztop, zr = h + 0.08, h - 0.32
    p = [geo.tube(c, c + Vector((0, 0, ztop)), 0.03, "plain.white", segs=6)]
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        m = mats_[i % len(mats_)]
        pa = c + Vector((R * math.cos(a0), R * math.sin(a0), zr))
        pb = c + Vector((R * math.cos(a1), R * math.sin(a1), zr))
        mid = (pa + pb) / 2
        p.append(clutter._gore([tuple(c + Vector((0, 0, ztop))), tuple(pa),
                                tuple(c + (mid - c) * 1.04 + Vector((0, 0, 0.06))), tuple(pb)], m))
        sc = geo.blob((R * math.sin(math.pi / n) * 1.9, 0.03, 0.16), mid - Vector((0, 0, 0.07)), m, p=2.2, segs=6,
                      rings=3, name="scallop")
        geo.rotate_about(sc, mid, (0, 0, math.degrees((a0 + a1) / 2) + 90))
        p.append(sc)
    p.append(geo.sphere(0.06, c + Vector((0, 0, ztop + 0.03)), "plain.white", segs=6, rings=3, name="tip"))
    if tilt != (0, 0):
        geo.rotate_about(p, c, (tilt[0], tilt[1], 0))
    return p


def mosaic_chimney(x, y, z0, h=1.5, seed=0):
    """Gaudí-ish swirl chimney: fat spindle lathe banded in mosaic colours with a
    cute cap."""
    prof = [(0.0, 0.0), (0.3, 0.0), (0.3, 0.1), (0.22, 0.35), (0.26, 0.7), (0.2, 1.0), (0.24, 1.2), (0.0, 1.25)]
    prof = [(r, z * h / 1.25) for r, z in prof]
    bands = [MOSAIC[(i + seed) % len(MOSAIC)] for i in range(len(prof) - 1)]
    p = [geo.lathe(prof, (x, y, z0), "plain.white", segs=10, mats_per_band=bands, name="mchim")]
    p.append(geo.blob((0.42, 0.42, 0.3), (x, y, z0 + h + 0.08), "plain.white", p=2.2, segs=10, rings=5,
                      name="mcap"))
    p.append(geo.sphere(0.09, (x, y, z0 + h + 0.28), MOSAIC[(seed + 2) % len(MOSAIC)], segs=8, rings=4,
                        name="mball"))
    return p


def bcn_top(kind):
    p = []
    st = "plain.stucco"
    terra = "plain.roofterra"
    if kind == "a":
        mats.set_color("tint", "#F2C79A")
        # low hipped terracotta roof: stacked tapered courses (soft bands from above)
        sizes = (4.02, 3.15, 2.3, 1.45)
        z = 0.0
        for i, sz in enumerate(sizes):
            nxt = sizes[i + 1] if i + 1 < len(sizes) else 0.3
            hh = 0.42
            p.append(geo.box((sz, sz, hh), (0, -0.0, z + hh / 2), terra, taper=(nxt / sz + 0.06, nxt / sz + 0.06),
                             bevel=0.07, seg=1, bevel_edges="vis", name="course"))
            z += hh - 0.04
        p.append(geo.blob((0.42, 0.42, 0.26), (0, 0, z + 0.04), terra, p=2.4, segs=8, rings=4, name="ridge"))
        # curvy Modernista front pediment with a round window + white trim
        half = [(-1.95, 0.0), (-1.95, 0.55)] + geo.arc_pts(-1.25, 0.55, 0.7, 180, 90, 4)[1:] + \
            [(-0.55, 1.25)] + geo.arc_pts(0.0, 1.25, 0.55, 180, 90, 5)[1:]
        contour = geo.mirror_x_contour(half)
        gw = geo.prism(contour, 0.24, (0, 1.86, 0), "tint", name="pediment")
        p.append(gw)
        p.append(geo.sweep2d(contour[::-1], geo.round_profile(0.16, 2.06, 0.06, 1, 1.72, u0=-0.04), "plain.white",
                             closed=False, name="ptrim"))
        p.append(geo.torus(0.3, 0.08, (0, 2.0, 1.0), "plain.white", rot=(90, 0, 0), segs=12, rsegs=4,
                           rscale=(1.0, 1.3), name="oculus"))
        p.append(geo.lathe([(0.26, 0.0), (0.26, 0.03), (0.0, 0.03)], (0, 1.98, 1.0), "window", rot=(-90, 0, 0),
                           segs=12, name="ocglass"))
        for i, x in enumerate((-1.25, 1.25)):  # mosaic dots on the shoulders
            p.append(geo.sphere(0.14, (x, 1.98, 0.66), MOSAIC[i + 1], scale=(1, 0.6, 1), segs=8, rings=4,
                                name="mdot"))
        p.append(geo.sphere(0.16, (0, 1.9, 1.86), MOSAIC[2], segs=8, rings=5, name="finial"))
        p += mosaic_chimney(1.2, -1.2, 0.3, h=1.6, seed=1)
        return finish_top(p, "bcn_top_a", wall=gw)
    # --- b: roof terrace with a wavy mosaic parapet, parasol, loungers, plants
    mats.set_color("tint", "#F5D9A0")
    p.append(geo.box((3.9, 3.9, 0.06), (0, 0, 0.03), terra, skip=("-z",), name="deck"))
    front = geo.prism(wavy_crest(-1.98, 1.98, 0.62, 0.32, 2, n=20), 0.2, (0, 1.88, 0), "tint", name="parapet")
    p.append(front)
    # trencadís: chunky mosaic chips along the wavy crest
    rnd = random.Random(4)
    for i in range(15):
        t = (i + 0.5) / 15
        x = -1.9 + 3.8 * t
        zc = 0.62 + 0.32 * (0.5 + 0.5 * math.cos(math.tau * 2 * (t - 0.5)))
        p.append(geo.blob((0.2, 0.26, 0.12), (x, 1.88, zc), MOSAIC[i % len(MOSAIC)], p=2.6,
                          rot=(0, rnd.uniform(-20, 20), 0), segs=6, rings=3, name="chip"))
    for sx in (-1, 1):
        p.append(geo.box((0.2, 3.7, 0.6), (sx * 1.88, -0.07, 0.3), "tint", bevel=0.06, seg=1, bevel_edges="vis",
                         name="sidewall"))
        p.append(geo.box((0.26, 3.72, 0.08), (sx * 1.88, -0.07, 0.62), "plain.white", bevel=0.03, name="coping"))
    p.append(geo.box((3.6, 0.2, 0.6), (0, -1.88, 0.3), "tint", bevel=0.06, seg=1, bevel_edges="vis", name="backwall"))
    p.append(geo.box((3.62, 0.26, 0.08), (0, -1.88, 0.62), "plain.white", bevel=0.03, name="coping"))
    p += parasol((-0.55, 0.35, 0.05), R=1.0, h=2.1, n=8, mats_=("plain.coral", "plain.white"))
    for i, x in enumerate((-1.2, 0.1)):  # loungers
        c = Vector((x, -0.45, 0.05))
        p.append(geo.box((0.55, 1.2, 0.1), c + Vector((0, 0, 0.32)), "plain.white", bevel=0.03, name="lframe"))
        p.append(geo.box((0.5, 0.75, 0.08), c + Vector((0, 0.18, 0.4)), ("plain.sky", "plain.yellow")[i], bevel=0.03,
                         name="lpad"))
        back = geo.box((0.5, 0.5, 0.08), c + Vector((0, -0.42, 0.55)), ("plain.sky", "plain.yellow")[i],
                       rot=(-45, 0, 0), bevel=0.03, name="lback")
        p.append(back)
        for dy in (-0.5, 0.5):
            p.append(geo.box((0.5, 0.06, 0.3), c + Vector((0, dy, 0.15)), "plain.white", name="lleg"))
    p += mosaic_chimney(1.35, -1.3, 0.05, h=1.5, seed=3)
    p += pot_plant(1.45, 1.35, 0.05, s=1.5, bloom="plain.red", seed=7)
    p += pot_plant(-1.5, 1.4, 0.05, s=1.3, bloom="plain.pink", seed=8)
    p += pot_plant(1.45, 0.4, 0.05, s=1.2, bloom=None, seed=9)
    return finish_top(p, "bcn_top_b", wall=front)


for _k in ("a", "b"):
    model(f"bcn_top_{_k}", "barcelona", dims={"x": (4.0, 4.0), "z": (1.5, 3.1)}, budget=2500,
          ao=TOP_AO)((lambda k: (lambda: [bcn_top(k)]))(_k))


# ==========================================================================
# city props (static, origin bottom-centre, front +Y)
# ==========================================================================
def lantern(c, r=0.2, mat="lamp.red", band="plain.gold"):
    """Round paper lantern: glowing body, black caps, a gold band."""
    c = Vector(c)
    return [geo.sphere(r, c, mat, scale=(1, 1, 1.25), segs=8, rings=5, name="lantern"),
            geo.cyl(r * 0.55, r * 0.28, c + Vector((0, 0, r * 1.2)), "plain.black", segs=8, bevel=0.012, name="lcap"),
            geo.cyl(r * 0.55, r * 0.28, c - Vector((0, 0, r * 1.2)), "plain.black", segs=8, bevel=0.012, name="lcap"),
            geo.torus(r * 1.0, r * 0.07, c, band, segs=8, rsegs=3, name="lband")]


@model("paper_lantern_string", "cityprops", dims={"x": (2.0, 4.2), "z": (2.2, 3.2)}, budget=2200)
def build_paper_lantern_string():
    """String of red paper lanterns (`lamp.red`, glow at night) sagging between
    two wooden poles, ~3.3 m."""
    L, top, sag = 3.2, 2.62, 0.38
    p = []
    for sx in (-1, 1):
        x = sx * L / 2
        p.append(geo.cyl(0.07, top + 0.12, (x, 0, (top + 0.12) / 2), "plain.wooddark", segs=8, name="pole"))
        p.append(geo.box((0.32, 0.32, 0.12), (x, 0, 0.06), "plain.stone", bevel=0.04, seg=1, name="foot"))
        p.append(geo.sphere(0.09, (x, 0, top + 0.16), "plain.gold", segs=8, rings=4, name="knob"))

    def at(t):
        x = -L / 2 + L * t
        return Vector((x, 0, top - sag * (1 - (2 * t - 1) ** 2)))
    n = 10
    for i in range(n):
        p.append(geo.tube(at(i / n), at((i + 1) / n), 0.012, "plain.black", segs=4))
    for k, t in enumerate((0.14, 0.32, 0.5, 0.68, 0.86)):
        a = at(t)
        drop = 0.22 + 0.08 * (k % 2)
        p.append(geo.tube(a, a - Vector((0, 0, drop - 0.2)), 0.01, "plain.black", segs=3))
        p += lantern(a - Vector((0, 0, drop + 0.08)), r=0.19 if k % 2 == 0 else 0.16)
    return [util.static(p, "paper_lantern_string")]


@model("vending_machine", "cityprops", dims={"z": (1.6, 2.1)}, budget=1500)
def build_vending_machine():
    """Bright Japanese drinks vending machine: red front, glowing display
    (`lamp.white`) with rows of colourful cans, buttons, coin panel, pickup slot."""
    red, wh = "plain.lacquer", "plain.white"
    p = [geo.box((1.0, 0.72, 1.82), (0, 0, 0.93), wh, bevel=0.08, seg=2, bevel_edges="vis", name="cabinet"),
         geo.box((0.96, 0.1, 1.78), (0, 0.33, 0.93), red, bevel=0.06, seg=2, name="front"),
         geo.box((0.84, 0.05, 0.92), (0, 0.38, 1.28), "lamp.white", bevel=0.03, seg=1, name="display"),
         geo.box((0.8, 0.06, 0.18), (0, 0.38, 1.9 - 0.12), "lamp", bevel=0.04, name="topsign"),
         geo.box((1.04, 0.76, 0.1), (0, 0, 0.05), "plain.dark", bevel=0.03, name="plinth")]
    cols = ("plain.yellow", "plain.mint", "plain.coral", "plain.sky", "plain.orange", "plain.lilac")
    for r in range(3):
        z = 0.95 + r * 0.29
        for c in range(5):
            x = -0.32 + c * 0.16
            p.append(geo.cyl(0.05, 0.17, (x, 0.42, z + 0.09), cols[(c + r * 2) % 6], segs=8, bevel=0.01,
                             name="can"))
        p.append(geo.box((0.82, 0.06, 0.03), (0, 0.42, z - 0.01), wh, name="shelf"))
        for c in range(5):
            p.append(geo.box((0.08, 0.04, 0.035), (-0.32 + c * 0.16, 0.43, z - 0.045), "plain.sky", name="button"))
    p.append(geo.box((0.26, 0.05, 0.3), (0.28, 0.38, 0.62), wh, bevel=0.03, name="coinpanel"))
    p.append(geo.box((0.04, 0.03, 0.1), (0.28, 0.42, 0.66), "plain.dark", name="coinslot"))
    p.append(geo.box((0.62, 0.08, 0.22), (-0.08, 0.38, 0.3), "plain.dark", bevel=0.05, seg=1, name="pickup"))
    p.append(geo.box((0.62, 0.05, 0.12), (-0.08, 0.41, 0.36), "plain.stone", name="flap"))
    return [util.static(p, "vending_machine")]


@model("torii_gate", "cityprops", dims={"x": (4.0, 5.4), "z": (3.6, 4.4)}, budget=1500)
def build_torii_gate():
    """Red shrine gate ~4 m: two pillars on black sleeves, tie beam, an
    upswept black-capped lintel and a centre plaque."""
    red, blk = "plain.lacquer", "plain.black"
    X = 1.65
    p = []
    for sx in (-1, 1):
        x = sx * X
        p.append(geo.cyl(0.19, 3.55, (x, 0, 3.55 / 2), red, r2=0.16, segs=12, name="pillar"))
        p.append(geo.cyl(0.24, 0.42, (x, 0, 0.21), blk, segs=12, bevel=0.04, name="sleeve"))
        p.append(geo.cyl(0.32, 0.1, (x, 0, 0.05), "plain.stone", segs=12, bevel=0.03, name="stone"))
    p.append(geo.box((4.3, 0.22, 0.26), (0, 0, 2.95), red, bevel=0.06, seg=1, name="nuki"))
    for sx in (-1, 1):
        p.append(geo.box((0.12, 0.26, 0.3), (sx * X, 0, 2.95), blk, name="wedge"))
    lint = [geo.box((5.0, 0.34, 0.26), (0, 0, 3.62), red, bevel=0.06, seg=1, name="shimaki"),
            geo.box((5.3, 0.46, 0.22), (0, 0, 3.86), blk, bevel=0.07, seg=2, name="kasagi")]
    for o in lint:
        geo.cut(o, "x", [-2.0, -1.0, 0.0, 1.0, 2.0])
    geo.deform(lint, lambda v: Vector((v.x, v.y, v.z + 0.3 * (abs(v.x) / 2.65) ** 2.4)))
    p += lint
    p.append(geo.box((0.2, 0.2, 0.5), (0, 0, 3.25), red, name="gakustem"))
    p.append(geo.box((0.62, 0.14, 0.8), (0, 0.1, 3.22), blk, bevel=0.06, seg=1, name="plaque"))
    p.append(geo.box((0.46, 0.05, 0.62), (0, 0.17, 3.22), "plain.gold", bevel=0.02, name="plaqueface"))
    for dz in (-0.14, 0.12):
        p.append(geo.box((0.26, 0.035, 0.12), (0, 0.2, 3.22 + dz), blk, skip=("-y",), name="glyph"))
    return [util.static(p, "torii_gate")]


@model("noren_stall", "cityprops", dims={"x": (1.8, 2.6), "z": (2.0, 2.7)}, budget=2500)
def build_noren_stall():
    """Ramen yatai: wooden cart with a counter, red plank roof, navy noren
    curtains, a glowing red lantern, steaming pot, bowls and stools."""
    wood, dark = "plain.wood", "plain.wooddark"
    p = [geo.box((1.9, 0.8, 0.85), (0, -0.05, 0.55), wood, bevel=0.06, seg=1, bevel_edges="vis", name="cart"),
         geo.box((2.06, 0.5, 0.08), (0, 0.42, 1.0), dark, bevel=0.03, seg=1, name="counter"),
         geo.box((1.94, 0.84, 0.06), (0, -0.05, 0.98), dark, bevel=0.02, name="top"),
         geo.box((1.92, 0.05, 0.5), (0, 0.37, 0.55), "plain.lacquer", bevel=0.02, skip=("-y",), name="apron")]
    for sx in (-1, 1):  # big cart wheels on the ends
        p.append(geo.torus(0.3, 0.06, (sx * 1.0, -0.05, 0.36), dark, rot=(0, 90, 0), segs=10, rsegs=4,
                           name="wheel"))
        p.append(geo.cyl(0.07, 0.12, (sx * 1.0, -0.05, 0.36), dark, rot=(0, 90, 0), segs=8, name="hub"))
        for a in (0, 90):
            p.append(geo.box((0.035, 0.56, 0.035), (sx * 1.0, -0.05, 0.36), dark, rot=(a, 0, 0), name="spoke"))
    for (x, y) in ((-0.9, 0.3), (0.9, 0.3), (-0.9, -0.4), (0.9, -0.4)):
        p.append(geo.cyl(0.035, 1.25, (x, y, 1.6), dark, segs=6, name="post"))
    roof = geo.box((2.3, 1.25, 0.1), (0, -0.05, 2.28), "plain.lacquer", rot=(-8, 0, 0), bevel=0.04, seg=1,
                   name="roof")
    p.append(roof)
    p.append(geo.box((2.32, 0.08, 0.2), (0, 0.58, 2.28), "plain.white", bevel=0.03, name="roofedge"))
    for i in range(5):  # noren curtains hanging from the front edge
        x = -0.84 + i * 0.42
        p.append(geo.box((0.38, 0.035, 0.5), (x, 0.5, 1.95), "plain.navy", skip=(), name="noren"))
    p.append(geo.lathe([(0.11, 0.0), (0.11, 0.02), (0.0, 0.02)], (0.0, 0.525, 1.95), "plain.white", rot=(-90, 0, 0),
                       segs=10, name="mon"))
    p += lantern((1.06, 0.48, 1.62), r=0.17)
    p.append(geo.tube((1.06, 0.48, 1.86), (1.06, 0.48, 2.2), 0.01, "plain.black", segs=3))
    # pot on the stove + steam puffs, bowls on the counter
    p.append(geo.cyl(0.22, 0.3, (-0.45, -0.15, 1.16), "plain.metal", segs=12, bevel=0.03, name="potbody"))
    for k, (dx, dz, r) in enumerate(((0.0, 0.48, 0.1), (0.06, 0.66, 0.08), (-0.03, 0.82, 0.06))):
        p.append(geo.sphere(r, (-0.45 + dx, -0.15, 1.16 + dz), "plain.white", segs=8, rings=4, name="steam"))
    for x in (0.2, 0.62):
        p.append(geo.lathe([(0.0, 0.0), (0.08, 0.0), (0.15, 0.1), (0.15, 0.12), (0.0, 0.12)], (x, 0.42, 1.04),
                           "plain.red", segs=10, name="bowl"))
        p.append(geo.cyl(0.13, 0.02, (x, 0.42, 1.15), "plain.yellow", segs=10, name="noodles"))
        p.append(geo.box((0.02, 0.25, 0.02), (x + 0.06, 0.42, 1.2), "plain.wood", rot=(20, 0, 0), name="chopstick"))
    for x in (-0.6, 0.0, 0.6):  # stools
        p.append(geo.cyl(0.17, 0.08, (x, 0.95, 0.62), "plain.lacquer", segs=10, bevel=0.03, name="stool"))
        p.append(geo.cyl(0.05, 0.6, (x, 0.95, 0.3), dark, segs=6, bevel=0.01, name="stoolleg"))
    return [util.static(p, "noren_stall")]


@model("beach_umbrella", "cityprops", dims={"x": (1.8, 2.6), "z": (1.9, 2.6)}, budget=900)
def build_beach_umbrella():
    """Tilted striped beach umbrella (`tint`/white) stuck in a little sand mound."""
    mats.set_color("tint", "#3FA7E0")
    p = [geo.blob((0.5, 0.5, 0.16), (0, 0, 0.0), "plain.sand", p=2.0, segs=10, rings=4, name="mound")]
    p += parasol((0, 0, 0.0), R=1.05, h=2.1, n=8, mats_=("tint", "plain.white"), tilt=(8, -6))
    return [ground(util.static(p, "beach_umbrella"))]


def ground(o):
    lo, _ = util.bounds([o])
    o.data.transform(geo.to_matrix((0, 0, -lo.z)))
    return o


@model("tile_bench", "cityprops", dims={"x": (2.4, 3.2), "z": (0.7, 1.1)}, budget=1800)
def build_tile_bench():
    """Gaudí-style serpentine bench: soft white body swept along an S-curve,
    covered in chunky colourful mosaic chips (trencadís)."""
    n = 22
    L = 2.8
    path = [(-L / 2 + L * i / n, 0.28 * math.sin(math.tau * i / n)) for i in range(n + 1)]
    # cross-section (u = right of travel = front/+Y side for u < 0, v = height):
    # seat front, seat, backrest, back, bottom
    prof = [(-0.3, 0.0), (-0.34, 0.36), (-0.28, 0.46), (0.06, 0.46), (0.12, 0.84), (0.23, 0.92), (0.33, 0.84),
            (0.3, 0.0), (-0.3, 0.0)]
    body = geo.sweep2d(path, prof, "plain.white", closed=False, plane="xy", name="bench")
    # trencadís: every (segment, band) face gets a mosaic colour (white grout patches in between)
    me = body.data
    for m in MOSAIC[:4] + MOSAIC[5:]:
        me.materials.append(mats.get(m))
    names = [m.name for m in me.materials]
    rnd = random.Random(6)
    bands = len(prof) - 1
    for f in me.polygons:
        if f.index >= n * bands:
            continue
        j = f.index % bands
        if j in (0, 1, 3, 4, 5, 6) and rnd.random() < 0.8:
            f.material_index = names.index(rnd.choice(MOSAIC[:4] + MOSAIC[5:]))
    p = [body]
    for i in range(0, n, 2):  # a few raised chips on the crest for a hand-made feel
        a = Vector((path[i][0], path[i][1], 0))
        b = Vector((path[i + 1][0], path[i + 1][1], 0))
        t = (b - a).normalized()
        right = Vector((t.y, -t.x, 0))
        c = (a + b) / 2 + right * 0.23 + Vector((0, 0, 0.93))
        p.append(geo.blob((0.2, 0.18, 0.09), c, MOSAIC[(i // 2) % len(MOSAIC)], p=2.4,
                          rot=(0, 0, rnd.uniform(0, 90)), segs=6, rings=3, name="chip"))
    return [ground(util.static(p, "tile_bench"))]


@model("orange_tree_pot", "cityprops", dims={"z": (1.5, 2.3)}, budget=1500)
def build_orange_tree_pot():
    """Terracotta pot with a little round orange tree dotted with fruit."""
    p, sz = clutter.pot(0.32, 0.5, segs=12)
    import props
    p.append(props.trunk(0.75, 0.06, 0.045, flare=1.3, segs=7))
    geo.move(p[-1], (0, 0, sz - 0.05))
    cz = sz + 1.05
    fn = geo.superellipsoid_fn((1.0, 1.0, 0.9), 2.2)
    p += geo.leaf_cover((0, 0, cz), fn, greenery.DEEP, n=46, seed=12, leaf=0.28, zmin=-0.5)
    rnd = random.Random(3)
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(10):
        z = 0.85 - 1.3 * (i + 0.5) / 10
        r = math.sqrt(max(0.0, 1 - z * z))
        d = Vector((math.cos(golden * i * 2.3) * r, math.sin(golden * i * 2.3) * r, z))
        q = fn(d) * 1.08 + Vector((0, 0, cz))
        p.append(geo.sphere(0.07, q, "plain.orange", segs=8, rings=5, name="orange"))
    return [ground(util.static(p, "orange_tree_pot"))]

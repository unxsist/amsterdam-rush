"""Build every model/icon of the asset contract (DESIGN.md).

    blender -b --factory-startup -P tools/blender/build_all.py
    blender -b --factory-startup -P tools/blender/build_all.py -- --only scooter,rider
    options: --only a,b  --no-preview  --no-icons  --no-scene   --no-ui  --sheets-only
    (--only ui_renders renders the key art: assets/ui/logo_v2*.png + rider_cheer/wave/scooter.png)
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MODELS_DIR = os.path.join(ROOT, "assets", "models")
ICONS_DIR = os.path.join(ROOT, "assets", "icons")
PREV_DIR = os.path.join(HERE, "previews")

import bpy  # noqa: E402

for m in [k for k in list(sys.modules) if k.split(".")[0] in
          ("lib", "characters", "vehicles", "buildings", "props", "food", "animals", "streetlife", "clutter",
           "greenery", "citykits", "landmarks", "storefronts", "cityvehicles", "london", "berlin", "gameplay",
           "icons", "hud_icons", "scene_preview", "logo", "ui_renders")]:
    del sys.modules[m]

from lib import ao, mats, render, util  # noqa: E402
from lib.registry import ICONS, MODELS  # noqa: E402
import characters  # noqa: E402,F401
import vehicles  # noqa: E402,F401
import buildings  # noqa: E402,F401
import props  # noqa: E402,F401
import food  # noqa: E402,F401
import animals  # noqa: E402,F401
import streetlife  # noqa: E402,F401
import clutter  # noqa: E402,F401
import greenery  # noqa: E402,F401
import citykits  # noqa: E402,F401
import landmarks  # noqa: E402,F401
import storefronts  # noqa: E402,F401
import cityvehicles  # noqa: E402,F401
import london  # noqa: E402,F401
import berlin  # noqa: E402,F401
import gameplay  # noqa: E402,F401
import icons  # noqa: E402,F401
import hud_icons  # noqa: E402,F401
import scene_preview  # noqa: E402
import ui_renders  # noqa: E402

CATEGORY_ORDER = ["vehicles", "characters", "animals", "buildings", "bridge", "boats", "props", "streetlife",
                  "clutter", "food", "greenery", "paris", "tokyo", "barcelona", "london", "berlin", "storefronts",
                  "cityprops", "landmarks", "gameplay"]


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = dict(only=None, preview=True, icons=True, scene=True, sheets_only=False, ui=True)
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--only":
            opts["only"] = [s.strip() for s in argv[i + 1].split(",") if s.strip()]
            i += 1
        elif a == "--no-preview":
            opts["preview"] = False
        elif a == "--no-icons":
            opts["icons"] = False
        elif a == "--no-scene":
            opts["scene"] = False
        elif a == "--no-ui":
            opts["ui"] = False
        elif a == "--sheets-only":
            opts["sheets_only"] = True
        i += 1
    return opts


def glb_path(name):
    return os.path.join(MODELS_DIR, name + ".glb")


# --------------------------------------------------------------------------
NO_GROUND = {"food", "bridge", "gameplay"}  # gameplay: hand-held / floating / on heads
NO_GROUND_MODELS = {"balloon", "rider", "hanging_basket", "wall_lantern"}
# roof pieces that sit on a 4x4 m body top (gables + the city kits' tops)
TOP_PREFIXES = ("gable_", "paris_mansard_", "tokyo_top_", "bcn_top_", "london_top_", "berlin_top_")


def ao_settings(name, objs):
    """Occluder planes + ray length for the vertex-AO bake (registry `ao=` overrides)."""
    spec = MODELS[name]
    cfg = dict(spec.get("ao") or {})
    if "planes" not in cfg:
        lo, hi = util.bounds(objs)
        if name == "wall_lantern":
            planes = (("y", 0.0),)                              # the wall it hangs on
        elif spec["category"] in NO_GROUND or name in NO_GROUND_MODELS:
            planes = ()
        elif name.startswith(TOP_PREFIXES):
            planes = (("rect", -2.0, 2.0, -2.0, 2.0, 0.0),)   # top of the house body below
        elif spec["category"] == "boats" or lo.z > -0.08:
            planes = (("z", 0.0),)                              # pavement / water line
        else:
            planes = ()
        cfg["planes"] = planes
    return cfg


SOFT = {"props": (0.3, 0.045), "streetlife": (0.3, 0.04), "clutter": (0.3, 0.035), "food": (0.3, 0.03),
        "vehicles": (0.3, 0.04), "characters": (0.3, 0.025), "animals": (0.3, 0.02), "boats": (0.25, 0.05),
        "bridge": (0.25, 0.05), "greenery": (0.3, 0.05), "paris": (0.3, 0.05), "tokyo": (0.3, 0.05),
        "barcelona": (0.3, 0.05), "london": (0.3, 0.05), "berlin": (0.3, 0.05), "cityprops": (0.3, 0.045),
        "landmarks": (0.3, 0.06), "gameplay": (0.3, 0.03)}


# smoother silhouettes for the hero-scale round shapes: (segment factor, min radius m)
SMOOTH = {"characters": (1.3, 0.12), "animals": (1.25, 0.07), "vehicles": (1.3, 0.2), "props": (1.4, 0.15),
          "streetlife": (1.4, 0.15), "clutter": (1.4, 0.15), "boats": (1.3, 0.3),
          "greenery": (1.25, 0.2), "paris": (1.25, 0.2), "tokyo": (1.25, 0.2), "barcelona": (1.25, 0.2),
          "london": (1.25, 0.2), "berlin": (1.25, 0.2), "storefronts": (1.25, 0.2),
          "cityprops": (1.4, 0.15), "landmarks": (1.3, 0.25), "gameplay": (1.3, 0.15)}


def build(name):
    spec = MODELS[name]
    util.reset()
    from lib import geo
    geo.set_auto_bevel(SOFT.get(spec["category"]))
    geo.set_seg_scale(SMOOTH.get(spec["category"]))
    try:
        objs = spec["fn"]()
    finally:
        geo.set_auto_bevel(None)
        geo.set_seg_scale(None)
    for o in objs:
        if o.type == "MESH":
            assert abs(o.scale.x - 1) < 1e-6 and o.rotation_euler.to_quaternion().angle < 1e-6, o.name
    t = time.time()
    # spinning parts (wheels, windmill sails) only occlude themselves
    ao.bake(objs, isolate=lambda o: o.name.startswith("Wheel") or o.name == "Sails", **ao_settings(name, objs))
    if os.environ.get("AO_DEBUG"):
        print(f"[ao] {name} {time.time() - t:.2f}s")
    util.export_glb(objs, glb_path(name))
    return objs


def validate(name):
    spec = MODELS[name]
    util.reset()
    objs = render.import_glb(glb_path(name))
    top = [o for o in objs if o.parent is None]
    names = sorted(o.name for o in top)
    tris = sum(util.tri_count(o) for o in objs)
    lo, hi = util.bounds(objs)
    dims = hi - lo
    matnames = sorted({s.material.name for o in objs if o.type == "MESH"
                       for s in o.material_slots if s.material})
    problems = []
    missing = [p for p in spec["parts"] if p not in names]
    if missing:
        problems.append(f"missing parts {missing}")
    extra = [n for n in names if n not in spec["parts"]]
    if extra:
        problems.append(f"unexpected objects {extra}")
    for mn in matnames:
        if mn.split(".")[0] not in mats.ROLES:
            problems.append(f"bad material {mn}")
    for ax, (a, b) in spec["dims"].items():
        v = dims["xyz".index(ax)]
        if not (a - 1e-3 <= v <= b + 1e-3):
            problems.append(f"{ax}={v:.2f} not in [{a},{b}]")
    for o in objs:
        if o.type == "MESH" and len(o.data.polygons) and not len(o.data.color_attributes):
            problems.append(f"no vertex AO (COLOR_0) on {o.name}")
    if spec["budget"] and tris > spec["budget"]:
        problems.append(f"tris {tris} > {spec['budget']}")
    # origin sanity: bottom at z=0 for ground-standing models
    zmin = lo.z
    return dict(name=name, objects=names, tris=tris, dims=tuple(round(d, 2) for d in dims),
                zmin=round(zmin, 2), materials=matnames, problems=problems)


def preview_cell(name, size=(360, 360)):
    util.reset()
    render.setup_scene(res=size, samples=14)
    render.add_lights()
    objs = render.import_glb(glb_path(name))
    if name == "scooter":  # show with rider seated
        seat = bpy.data.objects.get("SeatSocket")
        r = render.import_glb(glb_path("rider")) if os.path.exists(glb_path("rider")) else []
        for o in r:
            if o.parent is None:
                o.location = o.location + seat.location
        objs += r
    lo, hi = util.bounds(objs)
    render.ground(lo.z)
    cam = render._camera(ortho=True)
    render.frame(cam, objs, margin=1.15, bottom_pad=0.16)
    d = hi - lo
    render.label(cam, f"{name}  {d.x:.1f}x{d.y:.1f}x{d.z:.1f}")
    path = os.path.join(PREV_DIR, "cells", name + ".png")
    render.render_to(path)
    return path


def sheets():
    by_cat = {}
    for n, s in MODELS.items():
        by_cat.setdefault(s["category"], []).append(n)
    out = []
    for cat in CATEGORY_ORDER:
        names = by_cat.get(cat, [])
        paths = [os.path.join(PREV_DIR, "cells", n + ".png") for n in names]
        paths = [p for p in paths if os.path.exists(p)]
        if not paths:
            continue
        cols = min(4, len(paths))
        dst = os.path.join(PREV_DIR, f"sheet_{cat}.png")
        render.tile(paths, dst, cols, cell=(360, 360))
        out.append(dst)
    return out


def main():
    t0 = time.time()
    opts = parse_args()
    names = [n for n in MODELS if (opts["only"] is None or n in opts["only"])]
    unknown = [n for n in (opts["only"] or []) if n not in MODELS and n not in ICONS and n not in ("scene", "ui_renders")]
    assert not unknown, f"unknown names: {unknown}"
    icon_names = [n for n in ICONS if (opts["only"] is None or n in opts["only"])]
    if not opts["sheets_only"]:
        for n in names:
            t = time.time()
            build(n)
            print(f"[build] {n:18s} {time.time() - t:5.2f}s")
    report = [validate(n) for n in names]
    lines = [f"{'name':18s} {'tris':>5s}  {'dims x*y*z':>18s}  {'zmin':>5s}  objects / materials"]
    for r in report:
        d = r["dims"]
        lines.append(f"{r['name']:18s} {r['tris']:5d}  {d[0]:5.2f}x{d[1]:5.2f}x{d[2]:5.2f}  {r['zmin']:5.2f}  "
                     f"{','.join(r['objects'])} / {','.join(r['materials'])}")
        for p in r["problems"]:
            lines.append(f"    !! {p}")
    txt = "\n".join(lines)
    print(txt)
    os.makedirs(PREV_DIR, exist_ok=True)
    with open(os.path.join(PREV_DIR, "report.txt" if opts["only"] is None else "report_partial.txt"), "w") as f:
        f.write(txt + "\n")
    if opts["preview"]:
        for n in names:
            preview_cell(n)
        for s in sheets():
            print("[sheet]", s)
    if opts["icons"]:
        for n in icon_names:
            util.reset()
            p = icons.render_icon(n, os.path.join(ICONS_DIR, n + ".png"))
            print("[icon]", p)
    if opts["scene"] and (opts["only"] is None or "scene" in opts["only"]):
        util.reset()
        print("[scene]", scene_preview.render_scene(MODELS_DIR, PREV_DIR))
    if opts["ui"] and (opts["only"] is None or "ui_renders" in opts["only"]):
        util.reset()
        print("[ui_renders]", ui_renders.build())
    nprob = sum(len(r["problems"]) for r in report)
    print(f"done in {time.time() - t0:.1f}s, {len(names)} models, {nprob} problems")


main()

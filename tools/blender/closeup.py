"""Debug: render a large preview of one or more glbs, laid out side by side
(left to right as seen from the chosen view).
blender -b --factory-startup -P tools/blender/closeup.py -- name[,name2] [out.png] [res] [view]
("scooter+rider" shows the rider seated on the scooter)
views: 34 | front | top | side | back | game | above | chase (in-game lazy-chase camera, 58° pitch from behind)
AO_ONLY=1 renders the baked vertex AO (COLOR_0) unlit, nothing else.
TINTS="tint=#7fd1c7,plain.seat=#2a2730" recolours materials by name (garage paint/seat/trim previews)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from lib import render, util  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
names = argv[0].split(",")
out = argv[1] if len(argv) > 1 else os.path.join(HERE, "previews", "closeup.png")
res = int(argv[2]) if len(argv) > 2 else 700
view = argv[3] if len(argv) > 3 else "34"
eul = {"34": render.VIEW_EULER, "front": (math.radians(80), 0, math.radians(180)),
       "top": (math.radians(35), 0, math.radians(180)), "side": (math.radians(80), 0, math.radians(90)),
       "back": (math.radians(70), 0, math.radians(20)), "game": (math.radians(43), 0, math.radians(180 - 20)),
       "above": (math.radians(10), 0, math.radians(180)),
       "chase": (math.radians(32), 0, math.radians(32))}[view]
right = Euler(eul).to_matrix() @ Vector((1, 0, 0))
right.z = 0
right.normalize()
util.reset()
w = res if len(names) < 3 else int(res * 1.6)
render.setup_scene(res=(w, res), samples=24)
render.add_lights()
objs = []
x = 0.0
for n in names:
    o = []
    for k, sub in enumerate(n.split("+")):  # "scooter+rider": seat the rider on the SeatSocket
        oo = render.import_glb(os.path.join(HERE, "..", "..", "assets", "models", sub + ".glb"))
        if k and sub == "rider":
            seat = next(ob for ob in o if ob.name.startswith("SeatSocket"))
            for ob in oo:
                if ob.parent is None:
                    ob.location += seat.location
        o += oo
    lo, hi = util.bounds(o)
    ext = max(hi.x - lo.x, hi.y - lo.y)
    c = (lo + hi) / 2
    for ob in o:
        if ob.parent is None:
            ob.location += right * (x + ext / 2) - Vector((c.x, c.y, 0))
    x += ext + 0.3 * ext + 0.2
    objs += o
if os.environ.get("TINTS"):  # preview garage colours, e.g. TINTS="tint=#7fd1c7,plain.seat=#2a2730"
    from lib import mats  # noqa: E402
    for kv in os.environ["TINTS"].split(","):
        k, v = kv.split("=")
        for m in bpy.data.materials:
            if m.name == k or m.name.startswith(k + ".0"):
                col = (*mats.hex_to_linear(v), 1.0)
                for nd in (m.node_tree.nodes if m.node_tree else []):  # base colour lives in the AO Mix node
                    if nd.type in ("MIX", "BSDF_PRINCIPLED"):
                        for sk in nd.inputs:
                            if sk.type == "RGBA" and not sk.is_linked:
                                sk.default_value = col
if os.environ.get("AO_ONLY"):  # judge the baked vertex AO alone: unlit, colour attribute only
    for m in bpy.data.materials:
        if m.node_tree and "Principled BSDF" in m.node_tree.nodes:
            nt = m.node_tree
            ca = nt.nodes.new("ShaderNodeVertexColor")
            em = nt.nodes.new("ShaderNodeEmission")
            nt.links.new(ca.outputs["Color"], em.inputs["Color"])
            mo = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            nt.links.new(em.outputs["Emission"], mo.inputs["Surface"])
lo, hi = util.bounds(objs)
render.ground(lo.z)
cam = render._camera(ortho=True)
render.frame(cam, objs, euler=eul, margin=1.08)
render.render_to(out)

"""Mini diorama using the exported .glb files, seen through a game-like camera
(~55 deg pitch, narrow FOV, ~45 m away). Judges readability + cohesion."""
import math
import os
import random

import bpy
from mathutils import Euler, Vector

from lib import geo, mats, render, util

# in-game palettes (scripts/data.gd) so the preview matches what the player sees
TINTS = ["#C46A4B", "#8FB3C9", "#EFE4CF", "#E9A6A0", "#9CBF9A", "#A8553F", "#E0B86A", "#F4EFE6", "#D98F6A",
         "#B9C7D8", "#35473F", "#8C3B2E"]
DOORS = ["#2D5B3D", "#B23A32", "#2C4F8C", "#1F2326", "#E0A32E", "#5A3A7A"]
ROOFS = ["#6E7487", "#5D6476", "#A8604C", "#8F5848", "#7B8496", "#4F5566", "#6A5F66"]


# the game scales characters / small vehicles / animals up for a chunky toy look
GAME_SCALE = {"scooter": 1.4, "rider": 1.4, "cyclist": 1.35, "car_hatch": 1.3, "car_van": 1.3, "pigeon": 1.4,
              "duck": 1.4, "cat": 1.4, "dog": 1.4, "balloon": 1.3}
GAME_SCALE.update({f"pedestrian_{v}": 1.35 for v in "abcde"})
GAME_SCALE["chef"] = 1.35


def _place(models_dir, name, loc, rz=0.0, tint=None, tint2=None, roof=None, skin=None, hair=None):
    objs = render.import_glb(os.path.join(models_dir, name + ".glb"))
    root = [o for o in objs if o.parent is None]
    piv = bpy.data.objects.new("grp", None)
    bpy.context.scene.collection.objects.link(piv)
    for o in root:
        o.parent = piv
    piv.location = loc
    piv.rotation_euler = Euler((0, 0, math.radians(rz)))
    piv.scale = (GAME_SCALE.get(name, 1.0),) * 3
    for o in objs:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            m = slot.material
            if m is None:
                continue
            base = m.name.split(".")[0]
            want = {"tint": tint, "tint2": tint2, "skin": skin, "hair": hair}.get(base)
            if roof and "roof" in m.name.lower():
                want = roof
            if want:
                nm = m.copy()
                col = mats.hex_to_linear(want)
                render.set_base_color(nm, col)
                slot.material = nm
    return objs


def render_scene(models_dir, prev_dir, out_name="scene_game_view.png"):
    rnd = random.Random(3)
    util.reset()
    sc = render.setup_scene(res=(1280, 800), samples=20)
    render.add_lights(strength=3.0)
    # ground: pavement + road + canal
    mats.get("plain.road")
    mats.get("plain.stone")
    mats.get("plain.water")
    geo.box((80, 4.0, 0.2), (0, 4.0, -0.1), "plain.stone", name="pave")
    geo.box((80, 6.0, 0.2), (0, 9.0, -0.1), "plain.road", name="road")
    geo.box((80, 2.0, 0.2), (0, 13.0, -0.1), "plain.stone", name="quay")
    geo.box((80, 12.0, 0.2), (0, 20.0, -1.6), "plain.water", name="water")
    geo.box((80, 0.4, 1.6), (0, 14.2, -0.8), "plain.brick", name="wall")
    geo.box((80, 0.4, 1.6), (0, 25.8, -0.8), "plain.brick", name="wall2")
    geo.box((80, 6.0, 0.2), (0, 29.0, -0.1), "plain.stone", name="farquay")
    geo.box((80, 30, 0.2), (0, -15, -0.1), "plain.stone", name="back")

    # house row (fronts at y = 2)
    bodies = ["house_body_3", "house_body_4", "house_body_2", "house_body_3", "house_body_4", "house_body_2",
              "house_body_3"]
    gables = ["gable_step", "gable_bell", "gable_neck", "gable_cornice", "gable_spout", "gable_bell", "gable_step"]
    x = -26.0
    for i, (b, g) in enumerate(zip(bodies, gables)):
        t = TINTS[i % len(TINTS)]
        d = DOORS[i % len(DOORS)]
        r = ROOFS[i % len(ROOFS)]
        _place(models_dir, b, (x, 0, 0), tint=t, tint2=d, roof=r)
        h = {"house_body_2": 5.2, "house_body_3": 7.8, "house_body_4": 10.4}[b]
        _place(models_dir, g, (x, 0, h), tint=t, tint2=d, roof=r)
        x += 4.0
    _place(models_dir, "restaurant_front", (x + 2.0, 0, 0), tint="#3D6FD1", tint2="#2D2D2D")
    for sx, g in ((-2.0, "gable_neck"), (2.0, "gable_step")):
        _place(models_dir, g, (x + 2.0 + sx, 0, 5.2), tint=TINTS[9], tint2=DOORS[2], roof=ROOFS[1])
    x += 8.0
    _place(models_dir, "house_body_2", (x, 0, 0), tint=TINTS[7], tint2=DOORS[1], roof=ROOFS[2])
    _place(models_dir, "gable_neck", (x, 0, 5.2), tint=TINTS[7], tint2=DOORS[1], roof=ROOFS[2])
    x += 4.0
    _place(models_dir, "hub_front", (x + 2.0, 0, 0), tint="#7C4DDB", tint2="#2D2D2D")
    for sx, g in ((-2.0, "gable_bell"), (2.0, "gable_spout")):
        _place(models_dir, g, (x + 2.0 + sx, 0, 5.2), tint="#F4EFE6", tint2=DOORS[0], roof=ROOFS[0])
    x += 8.0
    for i, g in enumerate(["gable_spout", "gable_step"]):
        _place(models_dir, "house_body_3", (x, 0, 0), tint=TINTS[(i + 5) % 12], tint2=DOORS[(i + 3) % 6],
               roof=ROOFS[(i + 3) % 7])
        _place(models_dir, g, (x, 0, 7.8), tint=TINTS[(i + 5) % 12], roof=ROOFS[(i + 3) % 7])
        x += 4.0
    # a window flower box on one of the plain houses
    _place(models_dir, "planter_box", (-21.9, 2.1, 3.25))

    # street furniture along the canal edge
    for i, xx in enumerate(range(-24, 30, 9)):
        _place(models_dir, "tree_elm" if i % 2 == 0 else "tree_round", (xx, 12.8, 0),
               tint=["#8FD16A", "#F4A9C8"][(i // 2) % 2] if i % 2 else None)
        _place(models_dir, "lamp_post", (xx + 4.5, 13.2, 0), rz=90)
    for xx in range(-26, 30, 2):
        _place(models_dir, "bollard", (xx + 0.3, 12.05, 0))
    _place(models_dir, "bike_rack", (-19.5, 13.2, 0), rz=0, tint2="#B23A32")
    for i, xx in enumerate((3.2, 4.0)):
        _place(models_dir, "bike_parked", (xx, 13.0, 0), rz=-90 + 8 * (i % 2), tint2=["#2C4F8C", "#E8D9B5"][i])
    _place(models_dir, "bench", (-7.0, 13.4, 0), rz=180)
    _place(models_dir, "planter_tulips", (-11.0, 3.4, 0), tint="#FF3B5C")
    _place(models_dir, "planter_tulips", (11.5, 3.4, 0), tint="#FFD23D")
    _place(models_dir, "cafe_set", (-3.5, 4.2, 0), tint="#3D6FD1")
    _place(models_dir, "cafe_set", (-0.3, 4.6, 0), tint="#FFFFFF")
    _place(models_dir, "crates", (-0.7, 2.9, 0))
    _place(models_dir, "trash_bin", (6.0, 4.7, 0))
    _place(models_dir, "tram_stop", (-16.0, 5.0, 0))
    _place(models_dir, "bush", (14.5, 3.0, 0))
    # living world: market, organ, herring, flowers
    _place(models_dir, "market_stall", (20.0, 4.0, 0), rz=0, tint="#E8524A")
    _place(models_dir, "flower_cart", (16.6, 4.3, 0), rz=90, tint="#B388FF")
    _place(models_dir, "herring_stand", (-9.0, 13.6, 0), rz=180)
    _place(models_dir, "street_organ", (8.5, 4.4, 0), rz=-10, tint="#E85A9B")

    # street clutter (concept-art density): pots, baskets, lanterns, signs, terrace
    _place(models_dir, "chef", (4.0, 2.85, 0), rz=-8, skin="#F1C09A", hair="#3B2A22")
    _place(models_dir, "cafe_umbrella_table", (6.9, 4.5, 0), tint="#3D6FD1")
    _place(models_dir, "chalkboard_sign", (-2.0, 5.2, 0), rz=15)
    _place(models_dir, "flower_crate", (0.5, 2.45, 0), tint="#FF5A7A")
    for i, (px, n, t) in enumerate(((-24.6, "pot_plant_a", None), (-20.9, "pot_plant_b", None),
                                    (-12.6, "pot_plant_c", "#FF7AB6"), (-9.3, "pot_plant_a", None),
                                    (-4.6, "pot_plant_c", "#FFD23D"), (13.3, "pot_plant_b", None),
                                    (22.5, "pot_plant_c", "#B388FF"))):
        _place(models_dir, n, (px, 2.5, 0), rz=20 * i, tint=t)
    for px in (-22.0, -14.0, -6.0, 11.0, 26.0):
        _place(models_dir, "wall_lantern", (px, 2.0, 2.7))
    for px, t in ((-18.0, "#E8467C"), (-10.0, "#FFD23D"), (24.0, "#FF7A00")):
        _place(models_dir, "hanging_basket", (px, 2.5, 3.25), tint=t)
    _place(models_dir, "street_sign", (-25.0, 5.6, 0))
    _place(models_dir, "bike_basket", (-7.8, 5.5, 0), rz=-80, tint2="#E85A9B")
    for px, t in ((-1.5, "#FF5A7A"), (15.0, "#FFB020")):
        _place(models_dir, "planter_long", (px, 13.55, 0), tint=t)

    # people + animals on the pavement
    peds = [("pedestrian_a", (-6.0, 4.5), 200, "#FF6B6B", "#34495E", "#F1C09A", "#5A3A22"),
            ("pedestrian_b", (-5.2, 4.9), 160, "#4ECDC4", "#C8B28A", "#FFD9B8", "#C48A3C"),
            ("pedestrian_c", (8.0, 3.2), 10, "#FFD166", "#F78FB3", "#D9A074", "#2B1D14"),
            ("pedestrian_d", (12.4, 4.2), 250, "#9CBF9A", "#6B4F3A", "#FFD9B8", None),
            ("pedestrian_e", (13.4, 4.8), 230, "#F78FB3", "#2D3A6B", "#8D5A3B", "#1A1A1A"),
            ("pedestrian_a", (18.5, 5.2), 120, "#6C8CFF", "#3B3B3B", "#B77B53", "#1A1A1A"),
            ("pedestrian_e", (21.5, 5.6), 160, "#FFFFFF", "#8395A7", "#F1C09A", "#A33B20"),
            ("pedestrian_b", (-13.0, 4.0), 30, "#FF9F43", "#2D3A6B", "#F1C09A", "#E9CF7A")]
    for n, (px, py), rz, sh, pa, sk, ha in peds:
        _place(models_dir, n, (px, py, 0), rz=rz, tint=sh, tint2=pa, skin=sk, hair=ha)
    _place(models_dir, "balloon", (8.35, 3.35, 0.55), tint="#FF5A7A")
    _place(models_dir, "dog", (12.9, 5.0, 0), rz=240, tint="#D9A066", tint2="#6B4330")
    _place(models_dir, "cat", (-19.0, 2.75, 0.48), rz=20, tint="#F0A050")
    for i, (px, py, rz) in enumerate(((-6.6, 12.3, 30), (-6.0, 11.9, 200), (-5.5, 12.4, 120), (-7.4, 12.0, 300))):
        _place(models_dir, "pigeon", (px, py, 0), rz=rz)

    # traffic
    scoot = _place(models_dir, "scooter", (-2.0, 9.6, 0), rz=-90, tint="#7C4DDB")
    seat = bpy.data.objects.get("SeatSocket")
    k = GAME_SCALE["scooter"]
    rider = _place(models_dir, "rider", (-2.0 + seat.location.y * k, 9.6 - seat.location.x * k, seat.location.z * k),
                   rz=-90, tint2="#3A3F52", skin="#F1C09A", hair="#5A3A22")
    _place(models_dir, "cyclist", (5.0, 8.2, 0), rz=90, tint="#F28C8C", tint2="#2C3E66")
    _place(models_dir, "cyclist", (9.0, 10.8, 0), rz=-90, tint="#7EC8E3", tint2="#B8483F")
    _place(models_dir, "car_hatch", (16.0, 7.8, 0), rz=90, tint="#FF6B6B")
    _place(models_dir, "car_van", (-12.0, 10.5, 0), rz=-90, tint="#4ECDC4")

    # canal: bridge, boats, ducks
    _place(models_dir, "bridge_segment", (22.0, 20.0, 0))
    _place(models_dir, "houseboat_a", (-14.0, 17.5, -1.5), rz=90, tint="#C99A6B")
    _place(models_dir, "houseboat_b", (0.0, 17.5, -1.5), rz=90, tint="#7FB7A4")
    _place(models_dir, "tour_boat", (6.0, 22.5, -1.5), rz=-90)
    _place(models_dir, "canal_rowboat", (-6.0, 22.0, -1.5), rz=-70, tint="#F7A6C1", tint2="#4ECDC4")
    for i, (px, py, rz) in enumerate(((10.0, 18.6, 80), (10.7, 18.2, 95), (11.3, 18.9, 70))):
        _place(models_dir, "duck", (px, py, -1.5), rz=rz)

    # game-like camera
    cd = bpy.data.cameras.new("cam")
    cd.lens = 55  # narrow-ish FOV
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    pitch = math.radians(55)
    target = Vector((0.0, 7.0, 1.0))
    dist = 48.0
    d = Vector((0, math.cos(pitch), math.sin(pitch)))
    cam.location = target + d * dist
    cam.rotation_euler = Euler((math.radians(90) - pitch, 0, math.radians(180)))
    path = os.path.join(prev_dir, out_name)
    render.render_to(path)

    # close street view
    cd.lens = 50
    target = Vector((-4.0, 6.0, 1.5))
    cam.location = target + Vector((6, 18, 9))
    dv = target - cam.location
    cam.rotation_euler = dv.to_track_quat("-Z", "Y").to_euler()
    path2 = os.path.join(prev_dir, "scene_street.png")
    render.render_to(path2)
    return path, path2

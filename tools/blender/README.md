# Blender asset pipeline

Procedurally builds every model + icon in the DESIGN.md asset contract.
Requires Blender 4.5 LTS on PATH (CPU only is fine).

```sh
# everything: models -> assets/models/*.glb, icons -> assets/icons/*.png,
# validation report + contact sheets + game-view preview -> tools/blender/previews/
blender -b --factory-startup -P tools/blender/build_all.py

# subset (model names, icon names, or "scene")
blender -b --factory-startup -P tools/blender/build_all.py -- --only scooter,rider,tram
# flags: --no-preview  --no-icons  --no-scene  --no-logo  --sheets-only

# game logo only -> assets/ui/logo.png (1400x760) + logo_small.png (700 px); ~3 min at full quality
blender -b --factory-startup -P tools/blender/build_all.py -- --only logo
# quick draft: LOGO_SS=1 LOGO_SAMPLES=16 (env vars)

# v2 key art (premium-console direction) -> assets/ui/logo_v2.png (1400x700) + logo_v2_small.png,
# rider_cheer.png / rider_wave.png / rider_scooter.png (1024²); ~6 min. Builds in-memory, exports nothing.
blender -b --factory-startup -P tools/blender/build_all.py -- --only ui_renders
blender -b --factory-startup -P tools/blender/ui_renders.py -- logo,cheer   # subset: logo|cheer|wave|scooter
# drafts: UI_SAMPLES=32 UI_LOGO_SS=1; UI_PREVIEW=1 writes light/dark backdrop checks to previews/ui_*.png

# debug close-up of exported models, laid out side by side
# (views: 34 front top side back game above; game = the in-game 47° camera pitch)
blender -b --factory-startup -P tools/blender/closeup.py -- scooter,rider /tmp/x.png 800 34
# "a+rider" seats the rider on the scooter's SeatSocket
blender -b --factory-startup -P tools/blender/closeup.py -- scooter+rider /tmp/x.png 800 game
# view "chase" = the in-game lazy-chase camera (58° pitch, from behind);
# TINTS recolours materials by name to preview garage paints/seats/trims
TINTS="tint=#7fd1c7,plain.seat=#2a2730" blender -b --factory-startup -P tools/blender/closeup.py -- scooter+rider /tmp/x.png 800 chase
```

Full run takes ~3.5 minutes (8 cores). Set `TRIS_DEBUG=1` to print per-part triangle counts,
`AO_DEBUG=1` to time the AO bake. `AO_ONLY=1` with `closeup.py` renders only the baked AO (unlit).
Note: `--only scooter` builds the *model* and renders the *icon* of the same name.

## Clay look + baked vertex AO
- Every model is AO-baked in `build_all.build()` right before export (`lib/ao.py`): 48 cosine
  rays per (vertex, corner normal) against all parts + an occluder plane (`ao_settings`: pavement
  z=0 for ground models / water line for boats, the body top for gables, the wall for
  `wall_lantern`, none for food/bridge/floating things; `@model(..., ao={...})` overrides).
  Result: CORNER `FLOAT_COLOR` attribute `AO`, linear 0.35..1 (lamps 1, glass/windows ≥0.62),
  the only/active colour attribute → exported as glTF `COLOR_0` (`export_vertex_color="ACTIVE"`).
  The validator fails a model whose re-imported meshes have no colour attribute.
- Per-part colour variation: `ao.darken(objs, amount|rgb)` or the `vdark` layer written by
  `geo.leaf_clump` (multiplied into the AO; `util.join` zero-fills it on parts without it).
- AO needs vertices: `geo.ao_wall(wall, parts, faces=...)` refines a wall only around the parts
  touching it (clustered rects, horizontal lines first, vertical lines only inside those strips)
  plus ground-contact lines; `geo.cut(objs, axis, coords)` for plain bisects.
- Soft shapes: `geo.sweep2d` + `round_profile` (rounded trims swept along a path),
  `geo.frame_ring` (recessed window frames), `geo.rrect_pts`, `box(bevel_edges="vis")` (no bevel on
  the never-seen bottom ring; edges on `skip` sides are never bevelled).
- Per category (`build_all.SOFT` / `SMOOTH`): unbevelled boxes/cylinders get an automatic chamfer
  (`geo.AUTO_BEVEL`), and round primitives above a radius get more segments (`geo.SEG_SCALE`).
- Foliage: `geo.leaf_clump` = hidden core + Fibonacci-spread pillow leaves (8 tris each) draping
  like shingles; `props.trunk` = flared lathe trunk. `geo.leaf_cover(center, fn, ...)` puts the same
  leaves evenly (farthest-point sampling) over any shape fn: `geo.superellipsoid_fn(size, p, pz)`
  (radial projection, so flat faces of boxy hedges are covered too), `geo.taper_fn(base, k)` (cones,
  teardrops); `geo.shape_mesh` builds the matching core. `geo.ribbon(path, widths, ...)` = thick
  strip with a keel (palm fronds, water arcs).

## Layout
- `lib/geo.py` – modular primitives (rounded box, cylinder, sphere, capsule/limb, tube,
  torus/arc, lathe, prism, trim band along a polyline) plus toy shapes: `blob`
  (superellipsoid "pillow", p=2 ellipsoid … p=5 soft box), `deform` (vertex function),
  `tile_roof` (overlapping roof courses that read as soft bands from above).
  Transforms are baked into the mesh.
- `lib/mats.py` – material roles (`tint`, `tint2`, `skin`, `hair`, `brand`, `window`,
  `glass`, `lamp`, `leaf`, `plain.*`) and the default palette.
- `lib/util.py` – reset, join, finalize (cleanup + face-area weighted normals on hard-surface
  parts only), pivots, empties, glTF export, stats.
- `lib/brand.py` – the tulip mark as raised `plain.mark` geometry
  (`brand.mark_on(loc, face, size)`), used on the delivery box, rider jacket and helmet.
- `lib/spec.py` – shared dimensions (scooter seat/grips/wheels, bike) so parts line up.
- `lib/render.py` – Cycles preview/icon rendering and contact-sheet tiling.
- `characters.py`, `vehicles.py`, `buildings.py`, `props.py`, `food.py`, `animals.py`,
  `streetlife.py`, `clutter.py`, `greenery.py`, `citykits.py`, `landmarks.py`, `storefronts.py`,
  `cityvehicles.py`, `london.py`, `berlin.py`, `gameplay.py` – one builder per model, registered with
  `@model(name, category, parts=[...], dims={...}, budget=N, ao={...})`.
- `lib/ao.py` – per-vertex AO bake into the `AO` colour attribute (→ glTF COLOR_0).
  Shared kits: `characters.head/face/arm/shoe/bean_torso` (chibi pieces, also used by the
  cyclist and the rowboat crew), `buildings.window/door/flower_box/curved_awning`
  (facade kit: recessed windows in rounded swept frames, arched door frames, rounded flower
  boxes, `mini_balcony`), `props.trunk/canopy` (leafy trees), `props.puffs` (old cloud canopies),
  `props.tulip`, `vehicles.wheel`, `clutter.vox_bush/flower/flowers_on/pot/chalkboard_parts`
  (chunky voxel-ish foliage kit, also used by the restaurant front),
  `greenery.bloom/mound` (chunky flower heads, leafy mounds), `citykits.kwin/kdoor/iron_railing/
  pot_plant/planter_strip/ac_unit/vertical_sign/jp_balcony/bcn_balcony/square_lathe/parasol`
  (lean facade kit for the city building kits: fewer, fatter pieces, no auto-bevelled slivers),
  `storefronts.recessed_shell/flat_shell/classic_frame/interior/sign_board/straight_awning/
  battery_wall/battery_sign/charge_post/garage/mural/hanging_basket/barrel` (storefront kit),
  `london.sash/bay/spear_railing/portico/stack`, `berlin.altbau_window/berlin_balcony`,
  `cityvehicles.wheels/eyes` (asymmetric wheelbases, e.g. the bus).
- `logo.py` – image helpers for the logo: blur, grow, soft halo and shadow, alpha compositing in numpy.
- `ui_renders.py` – v2 key art: white Nunito-Black "Amsterdam" (per-letter bouncy baseline, clamped
  mesh bevel, oblique warm-grey extrusion) + purple brush swoosh + "RUSH", composited in numpy
  with `logo.py`'s helpers (soft halo + drop shadow); the rider re-built at high tessellation
  (`hires()` raises segment counts, Catmull-Rom densifies lathe profiles) in standing poses
  (`rider_standing("cheer"|"wave")`, `make_face` = ^^ eyes / dot eyes + open D-mouth) or seated on
  the scooter, toy-plastic materials, soft key + warm rim lights, shadow-catcher floor, transparent film.
  `fonts/Nunito-Black.ttf` = static wght-900 instance of `assets/fonts/Nunito.ttf` (fontTools
  instancer with overlap removal; Blender can't select a weight of a variable font).
  `characters.rider_head(neck, face_fn)` is the shared rider head (helmet, hair, face).
- `icons.py` – UI icons rendered at 512² and post-processed into 256² "stickers"
  (white rim + soft shadow, constants at the top); `hud_icons.py` – the tutorial-card / HUD
  `icon_*` set (box, freshness, drift, bridge, rain, sun, rainbow, vip, fragile, rush, traffic, map,
  trophy, lock, umbrella) built with the same helpers (`_pillow`, `_sweep`, `_shot`, `clock_parts`)
  plus `_cloud_pts` (union-of-circles cloud outline) and `_drop`; `scene_preview.py` – mini diorama
  through a game-like camera, using the in-game palettes and the in-game character/vehicle
  scale-up (`GAME_SCALE`).

## Conventions (see DESIGN.md)
1 unit = 1 m, front = Blender +Y, up = +Z, exported Y-up. Static models are one joined
object named after the file; multi-part models keep named top-level objects with the
origin at their pivot. Validation re-imports each .glb and checks part names, material
roles, bbox dims and triangle budgets (`previews/report.txt`).

Pivot notes:
- `scooter`: `Handlebar` pivot is on the vertical steering axis; wheels at the axle (spin X);
  `Box` bottom-centre on the rear rack; `SeatSocket` = where `rider.glb`'s origin goes. All
  positions live in `lib/spec.py` (seat, grips, wheels, box, headlight) so rider and scooter
  line up; `vehicles.fat_wheel` = the scooter's fat balloon wheel (tyre + domed hub).
  Deliberately low-detail/chonky (≤5k tris): few big soft blobs, one white stripe.
- `rider`: chonky GoGo-style hero (≤2.5k tris, head ≈55% of the height): `characters.cute_face`
  (two big oval eyes with one highlight, smile, blush; no brows/nose), `characters.shell_cap`
  (smooth dome with a rounded lip, used for the single hair cap and the helmet; the hair cap is
  tipped back + rolled so its front edge is one diagonal side-swept fringe), `stubby_shoe`.
  Hair cap, helmet and stripe are scaled like the head sphere (`HEAD_SCALE`) so skin never pokes through.
- `cyclist`: `Rider` origin at the saddle, `LegL/R` at the hip, feet near the crank.
- `barrier_arm`: origin at the hinge, arm along +Y, closed/horizontal; mount at
  `barrier_post` (0, 0, 1.0).
- `drawbridge_leaf`: hinge edge at y=0, deck top z=0, extends +Y 8 m.
- `drawbridge_frame`: bottom-centre on the hinge line, balance beams reach over the leaf (+Y).
- Boats/houseboats/`canal_rowboat`/`duck`: origin at the waterline.
- `tree_round` canopy uses `tint` (variant tree, per-instance colour); `tree_elm`/`bush` use `leaf`.
- `restaurant_front`: the ground floor is recessed 1.05 m (lit interior room behind the shop frame).
- `pedestrian_*`: `Body` origin (0,0,0), `Head` at the neck, arms at the shoulder, legs at the hip.
  `pedestrian_d` (grandpa) uses `plain.silver` hair so he stays grey whatever `hair` tint is set.
- `pigeon`: `Body` at the feet; `WingL/R` pivot at the shoulder (∓0.07, 0.07, 0.20), flap around
  the forward axis (Blender Y; in Godot that is Z with flipped sign: WingR `rotation.z = +θ`,
  WingL `rotation.z = −θ`, 0–60°); `Head` pivot at the neck (0, 0.07, 0.19), peck around X (0 to −50°).
- `duck`: `Head` pivot at the neck (0, 0.096, 0.087): dabble around X (0 to −45°), look around Z.
- `dog`: `Head` (0, 0.14, 0.325) nod X / look Z; `Tail` (0, −0.18, 0.285) wag around Z (±35°,
  6–8 Hz); `LegsF` (0, 0.10, 0.17) and `LegsB` (0, −0.115, 0.17) swing around X in opposite phase.
- `street_organ`: façade faces +Y, the cart's long axis is X.
- `balloon`: origin at the bottom of the string (attach to a hand / the cart).
- `hanging_basket`: origin at the hook top (hangs down to z ≈ −0.68).
- `wall_lantern`: origin at the back plate centre on the wall plane, lantern along +Y.
- `chef`: pedestrian contract (`Body`, `Head` at the neck, arms at the shoulder, legs at the hip).
- `scooter` `_paint_faces`: trim stripes are face-material bands on the body meshes (no decals).
- City kits (`citykits.py`): `paris_/tokyo_/bcn_body_2/3/4` follow the `house_body_*` contract
  (4×4 m wall block centred on the origin, front +Y, flat top at floors×2.6 m, `clamp_x/clamp_z`);
  tops `paris_mansard_a/b`, `tokyo_top_a/b`, `bcn_top_a/b` sit on the body top like gables
  (`build_all.TOP_PREFIXES` gives them the body-top AO plane). Categories `paris`, `tokyo`,
  `barcelona` get the soft auto-bevel, so keep tiny boxes < 4 cm thick (no bevel) to stay in budget.
- City storefronts (`storefronts.py`, category `storefronts`, no auto-bevel like `buildings`):
  `<city>_restaurant_front` / `<city>_hub_front` for paris/tokyo/bcn/london/berlin follow the
  `restaurant_front` / `hub_front` contract (8×4 m, flat top 5.2 m, origin bottom-centre, front +Y,
  awning/accent `tint`, door `tint2`). The blank white sign board is centred at (0, ≈2.2, 4.2) with
  its face at y ≈ 2.23; the game's Label3D sits at (0, 2.3, 4.3), so keep everything with
  |x| < 2, 3.7 < z < 4.7 behind y = 2.27. Restaurants recess the ground floor 1.05 m (lit room).
- City vehicles (`cityvehicles.py`): `car_paris/tokyo/bcn/london/berlin` + `bus_london` use the
  `car_hatch` parts (`Body` origin on the ground, `Wheel_FL/FR/RL/RR` origins at the axles, spin X).
  `bus_london` axles: front y=+2.95, rear y=−2.35 (Blender), wheel R 0.5, track ±0.95.
  `car_bcn`/`car_london` default `tint` black (`car_bcn` doors `tint2` taxi yellow).
- London / Berlin kits (`london.py`, `berlin.py`, categories `london`/`berlin` with the soft
  auto-bevel like the other city kits): `london_/berlin_body_2/3/4` + `london_/berlin_top_a/b`
  (`TOP_PREFIXES` has them for the body-top AO plane); props in `cityprops`, landmarks in `landmarks`.
- `landmark_windmill`: `Body` + `Sails`; `Sails` origin = hub (0, 1.38, 5.95), spin around Blender Y
  (Godot Z). Parts named `Sails` (like `Wheel*`) are AO-baked in isolation.
- `tree_palm` leans +X (trunk base at the origin); `tile_bench` seat faces +Y.
- Gameplay props (`gameplay.py`, category `gameplay`, in `NO_GROUND`: no AO ground plane):
  `umbrella_open` origin = the hand grip (J handle hooks below to z ≈ −0.2, canopy rim z ≈ 0.6,
  apex ≈ 0.9; `gameplay.canopy()` is the striped scalloped shell, also used by `icon_umbrella`);
  `rain_cloud` and `dizzy_star` origin at the bbox centre (star stands in the XZ plane, faces ±Y);
  `vip_crown` bottom-centre, one point faces +Y (`gameplay.crown_shell()` also builds `icon_vip`).
- Roofs: every material whose name contains "roof" gets the per-building roof tint in the
  game's mesh batcher, so tile courses are all `plain.roof` (bands come from geometry); the city
  kits use `plain.roofslate` (Paris, London) / `plain.roofterra` (Barcelona) / `plain.roofzinc`
  (Berlin) for a nicer default colour.

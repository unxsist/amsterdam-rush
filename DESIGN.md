# Amsterdam Rush: design

A cozy, story-first delivery game. You are a rookie delivery rider on a funky
e-scooter, rising through the ranks across a series of toy-sized European cities.
Amsterdam is the first city; every city is data (`scripts/cities.gd`).
Godot 4.7, targets **iPad + desktop**. Single player.

Reference vibe & art: *GoGo Town!* — chunky toy-like low-poly, big-head
characters, saturated pastels, soft light, tilted top-down diorama.
"Overcooked" here means: **always juggling something**, a readable diorama
view, and occasional frantic spikes — not a stress timer.

## Pillars
1. **Fun to just ride.** Bouncy, squashy arcade scooter: lean, wheelies, drift-boost.
2. **Cozy juggling.** Several orders in the box, food going cold, battery, a bridge in the way.
3. **Living miniature cities.** Each city has its own map, palette, landmarks,
   restaurants and signature props (Amsterdam: canals, gables, drawbridge, street organ).
4. **One name, one colour.** The name of the game and its house colour live in `scripts/brand.gd`.

## Full-game vision (not in slice)
Story days (rookie → legend), rival riders, regular customers, rent & living
costs, unlockable districts (Jordaan, De Pijp, Noord…), scooter garage
(paint, stickers, horns, box styles, functional upgrades), more cities.

## Milestone 1 — gameplay slice (sandbox)
First city: one Amsterdam district (≈290×190 m), endless shift, day/night cycle.

- **Driving**: tank-style accelerate/steer. Drift (brake+steer at speed) charges
  a mini-boost. Bonks bounce you back.
- **Camera**: "lazy chase" diorama camera — high tilt (~55°), narrow FOV,
  yaw slowly swings behind the scooter so left/right stays intuitive,
  slight lead in travel direction, zooms out a bit with speed.
  A fixed-north mode exists in the pause menu.
- **Orders**: restaurants light up with offers (some show a short prep timer).
  Drive into the pickup zone → order goes into the **box (3 slots)** and a
  customer door is assigned. Each order has **freshness** that decays per food
  type (ice cream melts fast, sushi is patient) and drops on bumps/drifts
  (ramen spills). Deliver → fee + tip by freshness, ★ rating, streak bonus.
- **Battery**: drains while throttling; low battery = limp mode. Swap at the
  purple **Rush hubs** (small fee).
- **Traffic**: cyclists (lots), a few cars, trams on the main street,
  pedestrians who jump aside (and wave when you honk).
- **Event — the drawbridge**: every few minutes bells ring, barriers drop and
  the skinny bridge lifts for a sailing barge. Detour or wait.
- **Rush hours**: lunch (12–13h) and dinner (18–20h) spike order rate.
- **Ranks**: XP from ★. Rookie → Canal Cruiser → Bike-Lane Boss (4th box slot)
  → Gracht Glider (insulated box) → Bitterbal Baron (big battery) → Rush
  Legend (golden paint).
- **HUD**: money, rank/XP, rotating circular minimap with pins + edge arrows,
  clock, box cards with freshness, battery bar, floating 3D pins.
- **Controls**: keyboard (WASD/arrows, Space drift, H horn), gamepad
  (RT/LT/stick), iPad touch (◀ ▶ bottom-left, GAS/BRAKE/HORN bottom-right).

## Tech
- Godot 4.7. Desktop Forward+, mobile `mobile` renderer, must also look right on
  `gl_compatibility` (dev VM only has GL). So: no reliance on SSAO/SSR/DOF;
  tilt-shift + grading are a custom screen-space shader.
- Look target: GoGo Town! "clay diorama" — no ink outlines, soft wrapped
  lighting, baked per-vertex AO (glTF COLOR_0) on every model plus SSAO/SSIL
  on Forward+, soft PCSS shadows, cool lavender shadows vs warm sun, muted
  pastel palette, rounded bevelled geometry, procedural rounded cobblestones.
  UI: muted slate translucent panels, cream/peach buttons, Fredoka, no
  outlined text; the house colour only for the main call-to-action.
- One stylized spatial shader (`shaders/stylized.gdshader`) for everything:
  soft wrapped lighting, drifting cloud shadows, per-role
  colour, night window glow, leaf sway, and a round see-through "window"
  cut into geometry between camera and player (crisp edge + warm rim).
- Post (`shaders/post3d.gdshader`, a full-screen quad on the camera drawn first
  among transparents): ink outlines from depth discontinuities, a
  depth-of-field that only softens the far background (the in-focus band
  follows the player, so nothing near the scooter smears), split-tone grade.
  Saturation/contrast live in the Environment so every renderer matches.
- Crowds and critters render through `InstancedModel` (one MultiMesh per part
  mesh); per-person shirt/trouser/skin/hair come from instance colour/custom
  data via the shader's `tint_slot`. Gameplay animates bare Node3D
  "skeletons" with the same part names, poses are copied each frame.
- Guidance: `Objective` picks the single next goal (battery > spoiling food >
  nearest drop/pick), the HUD pill, `RouteGuide` (BFS street route drawn as
  flowing chevrons + an arrow next to the scooter) and edge arrows all read it.
- City is generated from an ASCII map (`scripts/world/city_map.gd`, 8 m cells).
  Static geometry is merged per chunk+material (few draw calls on iPad).
- Assets are **generated by Blender Python scripts** (`tools/blender/`), built
  from small modular parts, exported to glTF in `assets/models/`.
- Audio in `assets/audio/` is made by the procedural synth in `tools/audio/`. The released builds have a richer
  set made with ElevenLabs, which is not in this repository.

## Layout
```
project.godot
scripts/        game code (autoloads: Brand, Game, Audio)
scripts/world/  city map, builder, traffic, bridge
scripts/player/ scooter, camera
scripts/ui/     HUD, minimap, touch controls, menus
shaders/
scenes/
assets/models/  *.glb   (generated — do not hand edit)
assets/icons/   *.png   (generated)
assets/audio/   *.ogg   (generated)
assets/fonts/
tools/blender/  bpy scripts   (.gdignore)
tools/audio/    synth scripts (.gdignore)
```

## Asset contract (Blender → Godot)

**Units & axes.** 1 unit = 1 m. Model *front* faces Blender **+Y**
(becomes Godot −Z, Godot's forward). Up is Blender +Z. Export glTF binary
(`.glb`), +Y up (exporter default), apply modifiers, no cameras/lights,
no textures (flat colours only).

**Origins.** Bottom-centre of the footprint at z=0 unless stated.

**Materials = roles.** The *material name* tells Godot how to shade a surface.
Godot replaces the material but keeps the Blender base colour for `plain`
roles, so always set a nice base colour. Names (exact, lowercase; a suffix
after a dot is allowed, e.g. `plain.red`):

| name     | meaning |
|----------|---------|
| `tint`   | primary per-instance colour (house walls, car body, shirt, scooter paint, awning, tulips, leaves of variant trees) |
| `tint2`  | secondary per-instance colour (doors, trousers, bike frame) |
| `skin`   | skin, per-instance tone |
| `hair`   | hair, per-instance colour |
| `brand`  | the house colour, purple (delivery box, jacket, hub) |
| `window` | glass of buildings — glows warm at night |
| `glass`  | vehicle glass / visor, never glows |
| `lamp`   | light bulbs, glow at night |
| `leaf`   | foliage, sways in wind |
| `plain…` | any other surface; Blender base colour used as-is |

Suffixed variants keep their role but carry their own base colour, e.g.
`glass.visor` (dark helmet visor), `window.shop` (warm lit shop interior, still
glows at night), `leaf.fresh` / `leaf.deep` (foliage greens, still sway),
`lamp.red` (paper lanterns) / `lamp.white` (vending display): glow in their
own colour. `plain.mark` is the white tulip mark: unlike
`plain.white` (scooter trim, recoloured by the garage) it is never recoloured.

**Multi-part models** keep parts as separate top-level objects with exact
names and origins at their pivot (see list). Static models are **one joined
object** (one mesh, several materials).

**Baked vertex AO (COLOR_0).** Every mesh in every `.glb` carries a vertex
colour (glTF `COLOR_0`, RGBA, linear) = ambient occlusion baked in Blender
(48-ray cosine hemisphere per vertex/normal against the whole model in its rest
pose, plus the pavement plane z=0 for ground-standing models, the body top for
gables, the wall plane for `wall_lantern`; wheels only see themselves).
Range 0.35 (deep crease) … 1.0 (open sky); `lamp` surfaces stay 1.0, `window`/
`glass` never go below ≈0.62, `window.shop` ≈0.72. It is greyscale except on
foliage, where each leaf is also slightly darkened/yellowed (per-leaf variation),
so it is safe to tint. **Godot must multiply it into albedo** (`albedo * tint *
COLOR.rgb`): the chunk batcher has to multiply the source mesh's `ARRAY_COLOR`
into its per-vertex tint colour instead of overwriting it, and instanced crowds
that use `COLOR` for instance data need the mesh colour kept separately.
Clay look: generous rounded bevels (swept rounded frames, chamfered boxes with
smooth/weighted normals), recessed windows with deep reveals, leafy clumps for
foliage.

### Model list
Characters & vehicles (multi-part; round primitives get extra segments for smooth
silhouettes, boxes soft chamfers): budgets ≈4k tris per character (chef; the hero rider is deliberately
low-detail at ≤2.5k), scooter ≤5k, cars ≤6k, tram ≤6.5k.
- `scooter.glb` ≈2.1 m long, short and stubby chonky toy scooter (GoGo-like:
  few, big, soft shapes, ≈4.4k tris); default paint is the purple house colour #7C4DDB.
  `Body`: fat round rear body in paint `tint` over a navy `plain.navy` lower half
  with ONE clean white `plain.white` stripe between them, navy floorboard and fat
  navy front fender, fat raked paint leg shield carrying one big round `lamp`
  headlight (Ø ≈0.31 m, white glint), chunky cream seat `plain.seat` (garage
  recolours it), small red tail light. No rack, exhaust, mirrors or chrome trim.
  `Handlebar` (pivot = vertical steering axis (0, 0.42, 1.02); fat paint headset,
  navy grips, short `glass` windscreen), `WheelFront` (axle (0, 0.64, 0.30)),
  `WheelRear` (axle (0, −0.60, 0.30)): origin at the axle, spin around X; big fat
  R = 0.30 balloon tyres with a domed cream hub (`plain.cream`). `Box` (brand
  fat rounded cube 0.58×0.52×0.50; origin bottom-centre (0, −0.86, 0.73) sitting
  on the body tail; raised white tulip mark (`plain.mark`) on both
  sides and the back). Empties `HeadlightSocket` (0, 0.65, 0.80), `SeatSocket`
  (0, −0.30, 0.78); grips at (±0.31, 0.20, 1.10) (`lib/spec.py`). The navy lower
  half and white stripe keep purple paint, the purple box and the purple jacket
  readable as separate masses.
- `rider.glb` seated chonky chibi rider (GoGo-like, ≈2.5k tris): huge round head
  ≈55% of the height (≈1.41 m feet to helmet top), tiny stubby body and limbs,
  origin at seat contact. `Torso` (stubby round brand jacket leaning forward ~8°,
  simple white collar, `tint2` hips + short stumpy folded legs (default dark navy
  #2E3A5C), round white shoes), `Head` (origin at the neck; big round `skin` head,
  two big dark oval eyes with one highlight each, small curved smile, two blush
  ovals, no eyebrows/nose; `hair` = one smooth cap whose front edge is a single
  diagonal side-swept fringe high on the forehead, plus a round bun at the back;
  smooth `brand` half-dome helmet with one white front-to-back stripe, no rims or
  goggles), `ArmL`, `ArmR` (origin at the shoulder; one fat purple sleeve to a
  round `skin` mitten hand on the grip).
- `chef.glb` restaurant chef waving at the door, ≈1.64 m incl. the toque
  (pedestrian contract): `Body` (origin (0,0,0); white double-breasted jacket +
  apron `plain.chefwhite`, red neckerchief, dark trousers `plain.dark`), `Head`
  (origin at the neck; `skin`, `hair` sideburns + big moustache, tall puffy toque
  `plain.chefwhite`), `ArmL`, `ArmR` (shoulder, rest pose hanging; white sleeves
  with skin forearms), `LegL`, `LegR` (hip).
- `pedestrian_a/b/c/d/e.glb` standing chibi (head ≈1:2.2), ≈1.2–1.3 m (c ≈1.0 m).
  `Body`, `Head` (origin neck), `ArmL`, `ArmR` (shoulder), `LegL`, `LegR` (hip).
  shirt `tint`, trousers `tint2`, `skin`, `hair`. Silhouettes from above:
  a: casual, baseball cap (`tint2`) + sling bag; b: tourist, bucket hat + teal
  backpack, shorts; c: kid, pigtails with bows, skirt; d: grandpa, flat cap,
  round glasses, moustache, cardigan, slight hunch (hair is always
  `plain.silver`, not `hair`); e: fashionable, big curly cloud hair, sunglasses,
  gold hoops, long coat, yellow tote.
- `cyclist.glb` upright Dutch bike + rider. `Frame` (tint2, basket with flowers +
  baguette), `WheelFront`, `WheelRear`, `Rider` (tint shirt, skin, hair, red scarf),
  `LegL`, `LegR` (hip pivot, pedal).
- `car_hatch.glb` ≈3.7 m bubbly hatch (white roof, canvas sunroof),
  `car_van.glb` ≈4.7 m VW-bus camper (tint lower / white upper, luggage on the
  roof rack). Round headlamp "eyes" + smile grille. `Body` + `Wheel_FL/FR/RL/RR`.
- City vehicles (same `Body` + `Wheel_FL/FR/RL/RR` contract as `car_hatch`: `Body`
  origin on the ground, wheel origins at the axles, spin around X; body `tint`,
  glass `glass`, lamps `lamp`; ≤6k tris, bus ≤8k):
  `car_paris` ≈1.7×3.9×1.5 m 2CV "duck": ribbed sloping bonnet, bulbous front
  wings with lamp pods on top, rear spats, cream canvas roll-top pulled half
  back (red seats peek out), gold double-chevron grille.
  `car_tokyo` ≈1.7×4.0×1.8 m boxy Tokyo taxi: soft square body, white belt
  stripe + roof, glowing andon roof sign (`lamp` on a `tint2` base), fender
  mirrors, square lamp eyes, `tint2` door plaques, lace seat covers.
  `car_bcn` ≈1.95×4.4×1.7 m Barcelona taxi: `tint` default black body with
  `tint2` (default taxi yellow) door panels, roof taxi sign with a green light
  (`lamp.green`), round eyes + chrome smile.
  `car_london` ≈1.95×4.6×1.9 m black cab (`tint` default black, pass black):
  tall glasshouse, bulbous front wings, tall chrome grille, big round eyes,
  glowing TAXI sign (`lamp`).
  `bus_london` ≈2.7×8.6×4.35 m red Routemaster-ish double-decker (`tint`
  default red): cream band between the decks, two window rows, projecting
  bonnet with chrome grille + eyes on the front wings, glowing destination
  blind, open rear platform (left) with a yellow pole. **Axles are not
  centred**: front y=+2.95, rear y=−2.35 (Blender; Godot z=−2.95 / +2.35),
  track ±0.95 m, wheel R 0.5 m; collision box ≈2.6×4.4×8.6 m.
  `car_berlin` ≈1.7×3.7×1.4 m Trabant: soft boxy body with little tail fins,
  white roof + side flash, wide white light panel with round eyes.
- `tram.glb` ≈14 m, rounded white/blue/red Amsterdam tram, `Body`.
- `sail_barge.glb` ≈14 m with ≈9 m mast (needs the drawbridge up), tanbark sails, `Body`.
- `tour_boat.glb` ≈16 m low glass-roof canal boat, `Body`.
- `canal_rowboat.glb` ≈4 m rowboat (2.45 m wide incl. oars) with two chibi people
  (rower + waving passenger, picnic basket), origin at the waterline, `Body`;
  hull `tint`, rower's shirt `tint2`.

Animals (ambient; pivots in Blender coords, see tools/blender/README.md for
axis conventions):
- `pigeon.glb` ≈0.36 m tall. `Body` (origin at the feet), `WingL`, `WingR`
  (pivot at the shoulder ≈(∓0.07, 0.07, 0.20); flap around the forward axis,
  0–60°), `Head` (pivot at the neck base ≈(0, 0.07, 0.19); peck around X).
  Grey with an iridescent teal/violet neck.
- `duck.glb` mallard drake ≈0.47 m long, origin at the waterline (hull 5 cm below
  z=0). `Body`, `Head` (pivot at the neck base ≈(0, 0.096, 0.087); dabble/nod
  around X, look around Z).
- `cat.glb` sitting cat ≈0.54 m, static single object; fur `tint` (vary it),
  tabby stripes `tint2` (a darker shade of tint), white muzzle/chest/paws.
- `dog.glb` small dog ≈0.63 m long, ≈0.53 m to the ear tips. `Body` (origin on
  the ground under the torso; red collar + gold tag), `Head` (pivot at the neck
  ≈(0, 0.14, 0.325)), `Tail` (pivot at the tail base ≈(0, −0.18, 0.285); wag
  around Z), `LegsF`, `LegsB` (front/back leg pairs, pivots on the centre line at
  shoulder/hip height ≈(0, ±0.1, 0.17); swing around X in opposite phase).
  Fur `tint`, ears/patches `tint2`.

Buildings (static, origin bottom-centre, footprint 4×4 m unless stated):
- `house_body_2/3/4.glb` canal-house body, 2/3/4 floors × 2.6 m, flat top.
  Front: door (tint2) with fan light + stone stoop and iron railings, windows
  with chunky white frames and sills, shutters (tint2) and voxel-ish flower
  boxes (tint2 box, soft `leaf` hedge, blocky `plain.red/white/gold/pink/purple`
  flower heads); house 3 has a small balcony with potted shrubs, house 4 a
  French balcony with potted shrubs; sides: tint wall; back: small windows.
  Soft clay look: rounded wall corners, recessed windows in fat rounded swept
  frames with glass set back, rounded sills/bands/cornice on corbels, arched
  rounded door frame. Extends ≈1 m in front of the facade (stoop). ≤4.5k tris.
- `gable_step/neck/bell/spout/cornice.glb` sit on a body top (origin = bottom
  centre), front gable wall + crisp white trim + attic window + hoist beam,
  tiled pitched roof behind (`plain.roof` courses = soft bands from above;
  every material with "roof" in its name takes the per-building roof tint),
  dormer, chimney with cap and pots, ≈3 m. Trim is a fat rounded profile swept
  along the outline; tile courses are thick rounded slabs. ≤2.5k tris.
- `annex.glb` low 1-floor back building (walls 2.6 m), flat roof with a small
  roof terrace (deck, pots, chair, skylight) poking up to ≈3.2 m.
- `restaurant_front.glb` 8×4 m, 2 floors (5.2 m), flat top. Deep green shop
  frame (0.34 m); the ground floor is recessed ≈1.05 m behind the facade so the
  camera looks into a warm lit room (`window.shop` back wall over wood wainscot,
  pizza oven with a `lamp` fire, counters with cakes/bottles, shelves of jars,
  pendant `lamp`s; door at the back of the porch), two striped curved awnings
  with big scallops (tint/white) over the windows, flower
  ledges, door lanterns (`lamp`), blank sign board (plain white; name is a
  Label3D) ringed with `lamp` marquee bulbs, blade sign on a scroll bracket
  (tint disc), shuttered upstairs windows with flower boxes, terracotta pots +
  corner shrubs + A-frame chalkboard on the pavement (≈1.9 m in front of the
  facade). ≤10k tris.
- `hub_front.glb` 8×4 m, 2 floors, Rush hub: purple, garage door,
  battery wall with `lamp` slots, big round battery sign (cells `lamp`), two
  charging posts on the pavement; flat top.
- City storefronts (`<city>_restaurant_front` / `<city>_hub_front`, city =
  `paris`, `tokyo`, `bcn`, `london`, `berlin`): same contract as
  `restaurant_front` / `hub_front` (8×4 m, flat top at 5.2 m, origin
  bottom-centre, front +Y, awning/accent `tint`, door `tint2`, `window` /
  lit `window.shop`), ≈5.0–6.2 m deep incl. pavement dressing; restaurants
  ≤10k tris, hubs ≤6.5k. Every one has a blank plain-white sign board centred
  at (0, 2.2, 4.2) Blender (face plane y≈2.23, ≈3.3–3.5×0.78 m) for the
  Label3D at (0, 2.3, 4.3); nothing sits in front of it. Restaurants recess the
  ground floor 1.05 m (lit room visible through the windows/door gap); hubs
  keep the hub_front kit: garage door, 3×3 battery-swap wall with glowing
  `lamp` LEDs, big round battery sign with `lamp` cells, two charging posts.
  - `paris_restaurant_front`: bistro: cream stone, navy wooden shop frame with
    gold cap, two deep striped `tint` awnings with gold-lettered valances,
    rattan café chairs + marble tables facing the street, flower ledges,
    French windows with iron balconettes + flower boxes, coffee-cup blade sign;
    inside zinc bar, espresso machine, wine shelves, gilt mirror, red
    banquette, globe lamps.
  - `paris_hub_front`: cream stone, rusticated ground floor, arched purple
    carriage door with a fan light, battery wall under a striped purple
    marquise, French window with purple shutters, Morris-column posts.
  - `tokyo_restaurant_front`: izakaya: plaster upper floor with lit shoji
    windows and timber posts, dark wood frame with lattice screens, tiled eave
    (`plain.roof`), `tint` noren over the door, red lanterns (`lamp.red`),
    hanging vertical sign (`tint`), nobori banners, beer crates, potted bamboo;
    inside counter + stools + ramen bowls, sake shelves, menu tags, lantern
    pendants.
  - `tokyo_hub_front`: pale tile box with a purple band, metal shutter,
    battery wall as purple vending-machine lockers with a glowing header,
    slanted purple awning, vertical blade sign, aluminium window.
  - `bcn_restaurant_front`: tapas bar: warm stucco arcade with three arched
    openings in white frames ringed with mosaic chips, azulejo dado, scalloped
    striped awnings, flowery iron balconies, terracotta geranium pots,
    barrel tables + stools; inside hanging hams, tiled tapas counter, wine.
  - `bcn_hub_front`: ochre stucco, arched purple garage with fan light and
    mosaic chips, trencadís frame round the battery wall, mosaic ring on the
    battery sign, azulejo skirting, flowery balcony, orange tree pot.
  - `london_restaurant_front`: Victorian pub: red brick, oxblood front with a
    deep gold-lettered fascia, small-pane windows with café curtains, plain
    `tint` shop blinds, hanging flower baskets, brass globe lamps, hanging pub
    sign (`tint`, gold crown), sash windows; inside bar with beer pumps,
    back-bar mirror + bottles, dartboard; beer barrels on the pavement.
  - `london_hub_front`: white stucco ground floor under red brick, purple
    roller door in a black frame, navy battery wall under a purple blind,
    Underground-style roundel carrying the battery, pillar-box charging posts.
  - `berlin_restaurant_front`: Imbiss: pastel Altbau upper floor, anthracite
    frame, striped `tint` awnings with festoon bulbs, cute street-art patches,
    beer-garden set with currywurst, bike hoop; inside grill counter, glowing
    menu lightbox (`lamp.white`), drinks fridge.
  - `berlin_hub_front`: light concrete box, big cute mural, steel shutter,
    battery wall under an anthracite canopy with purple lip, planter of grasses.
- `bridge_segment.glb` 8×8 m, road along Y, deck top at z=0, brick arch below,
  railings with flower boxes at x=±4.
- `drawbridge_leaf.glb` 6 m wide (X), 8 m long (+Y), origin at hinge edge.
- `drawbridge_frame.glb` white Magere-Brug-style gantry, 8 m wide, ≈6 m tall.
- `barrier_post.glb`, `barrier_arm.glb` (≈3.5 m, red/white, origin at pivot).
- `houseboat_a/b.glb` ≈12×4 m, origin at the waterline (a: roof terrace with
  loungers, parasol and string lights `lamp`; b: curved red roof, laundry line).

Props (static):
`tree_elm` (`leaf`), `tree_round` (canopy `tint`) — leafy canopies made of
clumps of chunky pillow leaves (per-leaf shade variation in COLOR_0) on flared
trunks, ≤2.5k tris; `bush` (same leaf clumps, ≤1.5k), `lamp_post` (Amsterdam canal lamp, lantern `lamp`), `bollard`
(Amsterdammertje), `bike_parked` (frame `tint2`), `bench`, `planter_tulips`
(tulip heads `tint`), `cafe_set` (table+chairs+striped parasol: `tint`/white
panels — pass a colour, white gives a plain white parasol), `crates`,
`trash_bin`, `tram_stop`, `food_pizza|ramen|fries|sushi|icecream|burger`
(≈0.5 m, for floating pins).

Street life (static, one object, origin bottom-centre, front +Y):
- `market_stall` ≈3.2×2.2×2.7 m: counter with produce crates, Gouda wheels,
  tulips; striped awning `tint`/white.
- `flower_cart` ≈1.3×2.3×1.0 m: parked bakfiets with buckets of tulips (one
  bucket group `tint`).
- `herring_stand` ≈2.7×2.8×3.7 m: white kiosk, red/white/blue striped roof,
  silver fish sign + flag on top.
- `street_organ` ≈2.6×1.3×2.9 m: ornate draaiorgel on 4 wheels; façade faces +Y
  (cart's long axis along X); panels `tint`, bulbs `lamp`.
- `balloon` ≈0.5 m balloon on a string, total ≈1.25 m, `tint`, origin at the
  string bottom.
- `bike_rack` ≈2.6×1.9×1.2 m: rack with 4 parked bikes (two frames `tint2`).
- `planter_box` ≈1.0×0.3×0.4 m window flower box.

Street clutter (static, one object, origin bottom-centre unless stated, front
+Y, chunky voxel-ish: rounded-cube `leaf` bushes, blocky flower heads,
`plain.terracotta` pots; `tint` = per-instance flower/parasol colour):
- `pot_plant_a` ≈0.6×0.6×0.76 m terracotta pot with a round blocky bush.
- `pot_plant_b` ≈0.46×0.46×1.5 m tall square pot with a stacked cone topiary.
- `pot_plant_c` ≈0.75×0.8×0.5 m low bowl overflowing with flowers (`tint`).
- `hanging_basket` ≈0.7×0.7×0.7 m wicker basket on three chains, flowers
  `tint`; **origin at the hook top**, hangs down to z≈−0.68 (lamp posts, facade
  brackets).
- `flower_crate` ≈0.67×0.45×0.45 m wooden crate of six potted flowers (`tint`
  + mixed).
- `chalkboard_sign` ≈0.56×0.42×0.9 m A-frame café menu board (chalk panels both
  sides).
- `cafe_umbrella_table` ≈2.5×2.5×2.5 m round table with a white cloth (`tint`
  hem), plates + glasses, 2 wooden chairs, 12-gore striped parasol
  (`tint`/white) with scallops.
- `street_sign` ≈0.9×0.16×2.6 m blue street-name plate (`plain.signblue`, white
  border + "lettering" blocks on both faces) and a red/white arrow plate on an
  iron pole.
- `bike_basket` ≈0.63×1.82×1.33 m parked bike leaning on its stand, frame
  `tint2`, front basket with a baguette and flowers.
- `planter_long` ≈1.9×0.54×0.76 m long wooden planter with a hedge and flower
  heads `tint`.
- `wall_lantern` ≈0.28×0.5×0.61 m wall lamp; **origin = centre of the back plate
  on the wall plane** (y=0), lantern sticks out along +Y, glass `lamp`.

City building kits (Paris / Tokyo / Barcelona / London / Berlin; static, same contract as
`house_body_*` + `gable_*`): per 4×4 m frontage subtile the city builder places
a body `<prefix>_body_2/3/4` (2/3/4 floors × 2.6 m, exactly 4 m wide, 4 m deep
wall block centred on the origin, flat top, front +Y, front details stick out
≤1.1 m onto the pavement) and a top piece on the body top (origin = body top
centre, ≤3 m tall). Walls `tint`, front door + accents `tint2`, glass `window`
(`window.shop` lit shop fronts), every roof surface has "roof" in its material
name (`plain.roof`, `plain.roofslate`, `plain.roofterra`) so it takes the roof
tint. Bodies ≤4k tris, tops ≤2.5k. Toy look: big readable pieces (fat rounded
frames, chunky iron balconies, signs, awnings, AC units, pots of flowers) on
clean flat walls.
- `paris_body_2/3/4`: Haussmann-ish cream stone; ground floor arched café
  window (`tint2` frame) with a striped `tint2`/white marquise and a flower
  ledge, arched door in a stone surround; tall French windows with `tint2`
  shutters, continuous wrought-iron balconies (2nd floor + top floor on 3/4
  floors, `plain.iron`) with geranium pots, little French railings elsewhere;
  fat stone cornice + quoins.
- `paris_mansard_a/b`: slate-blue mansard (`plain.roofslate`) with zinc roll at
  the break; a: steep lower slope + low hip, two arched stone dormers front,
  one back, party-wall chimney stacks with terracotta pots; b: bell-curved
  mansard, three round oeil-de-boeuf dormers, iron cresting, chimney stacks.
- `tokyo_body_2/3/4`: pastel shop-house; glazed shop front with sliding doors,
  navy/red noren, coloured slanted awning, shop sign board, glowing red paper
  lantern (`lamp.red`), glazed side door (`tint2`), doorstep plant,
  drainpipe; upper floors: aluminium sliding windows with half-drawn curtains,
  small balconies (white parapet, plants, laundry pole + towel) alternating
  with wall-hung AC units; vertical blade sign (`tint2` body, white faces,
  chunky glyph blocks, `lamp` bulbs) on the −X edge.
- `tokyo_top_a` flat roof: white parapet, chunky railing, blue water tank on
  legs, stair hut (`plain.roof` lid, `tint2` door), plants, laundry line.
  `tokyo_top_b` small Japanese tiled roof (`plain.roof`): ridge along X,
  concave rippled tile slopes with flicked-up corners, fat ridge with end
  tiles, plaster attic band with dark timbers, gable ends.
- `bcn_body_2/3/4`: warm stucco; arched shop window + arched door (`tint2`),
  blue/white azulejo skirting, balcony doors with louvred `tint2` shutters,
  small iron balconies with geranium pots and trailing greenery (one full-width
  balcony on body 3), striped yellow/red flag, stone bands + cornice.
- `bcn_top_a`: low hipped terracotta roof (`plain.roofterra`, stacked soft
  courses) behind a curvy Modernista pediment (`tint`) with white trim, round
  window and mosaic dots, Gaudí-ish mosaic chimney. `bcn_top_b`: roof terrace
  (`plain.roofterra` deck) with a wavy `tint` parapet crested with trencadís
  chips, coral/white parasol, two loungers, mosaic chimney, potted plants.
- `london_body_2/3/4`: terraced townhouses: 2 red brick, 3 white stucco, 4
  yellow stock brick (`tint`), white stucco rusticated ground floor, coloured
  front door (`tint2`) with fan light + stone step, black spear railings
  along the front, fat white sash windows with stucco lintels + keystones,
  canted bay windows (2: ground floor with a balcony rail, 4: two storeys),
  3: columned portico + long iron balcony on the first floor; flower boxes.
- `london_top_a`: pitched slate roof (`plain.roofslate`, ridge along X)
  behind a white parapet, brick gable walls, dormer, skylight, two brick
  party-wall chimney stacks crowded with terracotta pots, TV aerial.
  `london_top_b`: steep London mansard with two dormers, zinc flat with pots,
  chimney stacks with pots on both party walls, aerial.
- `berlin_body_2/3/4`: pastel Altbau (salmon / mint / sand `tint`), grey
  rusticated plinth with cute flat street-art patches, fat stucco window
  surrounds with hoods / pediments, add-on balconies with flower boxes, pots
  and trailing plants; 2: Späti (lit shop window, coloured sign, crates,
  bench), 3/4: grand arched double door (`tint2`); 4: white stucco Erker bay
  on floors 1–3.
- `berlin_top_a`: Berlin zinc roof (`plain.roofzinc`): steep front/back
  slopes with standing seams, two zinc dormers, flat top with solar panels,
  brick chimney. `berlin_top_b`: roof garden: wooden deck, `tint` parapet,
  raised beds (tomatoes, flowers), little tree in a pot, two striped deck
  chairs, string lights (`lamp` bulbs).

Greenery & scenery (static, one object, origin bottom-centre; foliage is
chunky pillow leaves over a hidden core with per-leaf shade variation in
COLOR_0; `leaf.fresh` = sunny yellow-green, `leaf.deep` = deeper green, both
role `leaf` (sway); `tint` = per-instance blossom colour). ≤1.5k tris, trees ≤2.5k:
- `hedge_block` ≈2.0×0.85×1.0 m rounded boxy hedge (long axis X, tiles end to end), `leaf.fresh`.
- `flower_bed` 2.0×1.0×0.63 m raised bed: rounded stone kerb, soil, three leafy
  mounds with chunky blooms (`tint`, a few white).
- `grass_tuft` ≈0.46×0.46×0.24 m clover tuft (three-lobed leaves + stubby blades).
- `bush_round_b` ≈1.75×1.45×1.05 m big puffy bush with side lumps (`leaf.fresh`).
- `bush_flowering` ≈1.5×1.4×1.05 m shrub (`leaf`) dotted with fat blossom balls (`tint`).
- `tree_cherry` ≈4.1×3.9×4.7 m blossom tree: chunky leaning trunk, fluffy canopy
  `tint` (default pink, so it can be white/plum), fallen petals (`tint`).
- `tree_palm` ≈4.8×4.8×4.8 m: curved trunk of stacked fat rings, eight broad
  lobed fronds (`leaf.deep`), coconuts. Trunk base at the origin, leans +X.
- `tree_cone` ≈1.5×1.5×4.0 m plump cone topiary / poplar on a short trunk (`leaf.deep`).
- `planter_square` ≈1.15×1.15×1.6 m white cube planter (`tint` band) with a round bush.
- `bollard_light` ≈0.34×0.34×0.83 m dark plaza bollard with a glowing `lamp` band.
- `fountain_small` ≈2.9×2.9×1.85 m round plaza fountain: stone basin + pedestal
  bowl, flat `plain.water` surfaces, six chunky water arcs, little jet.

City props (static, one object, origin bottom-centre, front +Y):
- `paper_lantern_string` ≈3.5×0.4×2.9 m: five red paper lanterns (`lamp.red`,
  glow red at night) on a sagging string between two wooden poles.
- `vending_machine` ≈1.0×0.85×1.9 m red Japanese drinks machine, glowing
  display (`lamp.white`) with colourful cans, `lamp` top sign.
- `torii_gate` ≈5.3×0.6×4.25 m red shrine gate (pillars ±1.65 m, 3.3 m clear),
  black upswept lintel, centre plaque.
- `noren_stall` ≈2.4×1.8×2.4 m ramen yatai: wooden cart, red plank roof, navy
  noren, red lantern (`lamp.red`), steaming pot, bowls, three stools (+Y side).
- `beach_umbrella` ≈2.1×2.1×2.3 m tilted striped parasol (`tint`/white) in a sand mound.
- `tile_bench` ≈3.15×1.2×1.0 m Gaudí serpentine bench: white body with
  trencadís colour patches (`plain.sky/yellow/coral/mint/blue`), seat faces +Y.
- `orange_tree_pot` ≈1.2×1.2×2.05 m terracotta pot with a little round orange tree.
- `phone_box` ≈1.17×1.17×2.6 m red K6 kiosk (`plain.postred`): domed roof over
  four round pediments, glowing TELEPHONE headers (`lamp.white`), gridded glass.
- `post_box` ≈0.64×0.64×1.53 m red pillar box: domed cap, slot, white plate,
  gold cypher, black base.
- `london_lamp` ≈0.9×0.9×4.5 m Victorian street lamp: fluted iron base, ladder
  bar, square tapered lantern (`lamp`), crown cap.
- `currywurst_stand` ≈2.4×2.7×3.4 m Imbiss kiosk: white hut, service hatch (+Y,
  `window.shop`), scalloped striped `tint` awning, glowing menu (`lamp.white`),
  giant currywurst on a paper tray as the roof sign, standing table.
- `berlin_bear` ≈1.5×0.9×2.2 m Buddy-bear statue, arms up, body `tint`
  (default pink) painted with bold dots and a red heart, stone plinth.
- `ampelmann_light` ≈0.46×0.6×3.0 m pedestrian light: red Ampelmann (arms
  out, unlit `plain.red`) above the glowing green walking Ampelmann
  (`lamp.green`), visors, yellow request box.

Landmarks (plaza showpieces, fit a 16×16 m plaza corner; origin bottom-centre,
front +Y; ≤5–6k tris):
- `landmark_eiffel` 5.8×5.8×10.2 m: chunky bronze toy Eiffel tower on a stone
  pad: splayed legs, big base arches, two platforms with gold rails, beacon
  (`lamp`) on top, flower mounds.
- `landmark_pagoda` 6.4×7.2×9.5 m: five vermilion tiers with white panels,
  jade upturned roofs, gold spire, stone plinth with steps, stone lanterns
  (`lamp`), two little blossom trees (`tint`, default pink).
- `landmark_sagrada` 7.0×6.0×10.0 m: cute mini Sagrada Família: sandy nave,
  arched portal, rose window with mosaic petals, four bulging spindle towers
  with mosaic bands and colourful finials, tall central tower with a star.
- `landmark_windmill` ≈5.1×5.1×8.4 m Amsterdam windmill, **multi-part**:
  `Body` (origin (0,0,0): brick base, wooden stage with railing and flower
  boxes, green octagonal body, thatch cap, red door) and `Sails` (four lattice
  sails, origin = hub at (0, 1.38, 5.95) Blender = Godot (0, 5.95, −1.38));
  spin `Sails` around its local forward axis (Blender Y = Godot Z). The sails
  are AO-baked in isolation so any rotation looks right.
- `landmark_bigben` 5.0×5.0×11.9 m: cute mini Big Ben: sandy tower with gold
  pilaster strips and window slits, wider clock stage with four glowing clock
  faces (`lamp`, gold rims, navy hands), open belfry, steep slate spire with
  gold pinnacles, lantern and finial, flower beds.
- `landmark_tvtower` 5.0×5.0×12.75 m: toy Fernsehturm: folded white pavilion
  skirt, tapering concrete shaft, silver sphere with a glowing window band
  (`lamp`), red/white antenna with a red beacon (`lamp.red`).

Gameplay & weather props (static, one object, category `gameplay`; no ground
plane in the AO bake because they float, sit on heads or are held; ≤1.8k tris,
crown ≤1k, star ≤220):
- `umbrella_open` ≈1.04×1.03×1.13 m handheld open umbrella. **Origin = the hand
  grip** on the straight wooden handle (`plain.wooddark`, J hook below to
  z ≈ −0.2), metal shaft up to an 8-gore domed canopy, Ø ≈1.0 m, rim at
  z ≈ 0.6, apex/finial ≈ 0.9 m; gores alternate `tint` (default coral #F2554A)
  and `plain.white`, scalloped rim with little white rib-tip balls. Parent it to
  a pedestrian's raised hand (`ArmL/ArmR` end), canopy along the arm's up axis.
- `rain_cloud` ≈4.0×1.9×1.6 m puffy cartoon cloud of overlapping soft lobes with
  a flattened belly, `plain.cloud` (#E6EBF3, soft white-grey); **origin at the
  bbox centre**. Decorative cloud overhead during rain.
- `vip_crown` ≈0.39×0.40×0.31 m chunky golden crown (`plain.gold`): five
  rounded points with ball tips (one point faces +Y), fat rim, red/blue gems
  (`plain.red`/`plain.sky`), red velvet cap inside; origin bottom-centre (sits
  on a VIP order pin or a customer's head).
- `dizzy_star` ≈0.19×0.07×0.18 m tiny puffy 5-point star (`plain.gold`) standing
  in the XZ plane (faces ±Y); **origin at its centre**. Orbit a few above a
  bonked character's head.

UI art (`assets/ui/`): `logo_v2.png` 1400×700 and a half-size copy, transparent, built by
`tools/blender/ui_renders.py` (`build_all.py -- --only ui_renders`): extruded 3D "Amsterdam" (Nunito Black) on a
bouncy baseline, "RUSH" below it and a purple brush stroke. The same script renders the rider cheering, waving and
on the scooter.

Icons (`assets/icons/*.png`, 256², transparent, white sticker rim + soft
shadow): the six foods, `coin`, `battery`, `house`, `star`, `scooter`; emotes
`emote_heart`, `emote_happy`, `emote_angry`, `emote_wow`, `emote_music`,
`emote_sweat`, `emote_question`, `emote_star`; UI `streak`, `clock`, `cold`,
`hot`, `restaurant`, `arrow` (points up).
Tutorial "new mechanic" cards + HUD (`tools/blender/hud_icons.py`, loaded as
`Tex.icon("icon_box")` etc.): `icon_box` (open purple delivery box with
fries, burger, ice cream), `icon_freshness` (steaming noodle bowl + red
thermometer), `icon_drift` (leaning scooter wheel, blue swooshes, skid marks,
spark), `icon_bridge` (canal drawbridge with its deck raised, barrier closed),
`icon_rain` (blue-grey cloud + three drops), `icon_sun`, `icon_rainbow` (five
bands between two clouds), `icon_vip` (golden crown + sparkles),
`icon_fragile` (tipping ramen bowl, broth drops, wobble marks), `icon_rush`
(dashing alarm clock + speed lines), `icon_traffic` (the `car_hatch` model in
sky blue), `icon_map` (folded three-panel map, dashed route, red pin),
`icon_trophy`, `icon_lock` (gold padlock), `icon_umbrella` (striped umbrella +
drops).

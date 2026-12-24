# Amsterdam Rush

![Riding along the canal with a pizza in the box](docs/screenshots/amsterdam.jpg)

A cosy delivery game that is always slightly too busy: ride an electric scooter through toy-sized cities, juggle
orders, and keep the food warm, the ice cream cold and the ramen in the bowl. Amsterdam comes first; Paris, Tokyo,
Barcelona, London and Berlin open up as you earn stars.

It is made for one player on a computer or an iPad, in Godot 4.7. Every model, icon and picture comes out of a
Python script for Blender, and every city is a map drawn in letters. The ideas behind it are in
[DESIGN.md](DESIGN.md).

| Paris | Tokyo | Barcelona |
|---|---|---|
| ![](docs/screenshots/paris.jpg) | ![](docs/screenshots/tokyo.jpg) | ![](docs/screenshots/barcelona.jpg) |
| **Title screen** | **Garage** | **End of a shift** |
| ![](docs/screenshots/title.jpg) | ![](docs/screenshots/garage.jpg) | ![](docs/screenshots/results.jpg) |

## How it grew

- **9 October 2026, the first slice.** One district of Amsterdam, a scooter that drifts, orders that go cold, and a
  drawbridge that opens at the wrong moment.
- **9 October, more than one city.** The game was pulled loose from Amsterdam: a city became data (map, colours,
  restaurants, music), with Paris and Tokyo as the test. A garage and a saved profile came the same day.
- **9 October, the clay look.** The first cartoon look with ink outlines made way for soft light and shading baked
  into every model, inspired by *GoGo Town!*.
- **10 October, six cities.** Barcelona, London and Berlin, each with its own buildings and landmark.
- **11 October, a career.** Each shift teaches one new thing: batteries, rain, bridges, fragile food. The camera
  went wider, the riding faster, and steering became "push where you want to go".
- **11 and 12 October, a calmer screen.** Three rounds on the interface, from candy buttons to a few quiet panels,
  and a small picture for every new mechanic.
- **13 October, behind the scooter.** The camera came down to street level, and the streets were widened to make
  that work.
- **14 October, light.** A real sky with clouds and stars, reflections in the canals and in wet streets, and street
  lamps that light the road.

## What works, and what doesn't yet

Works: six cities, the career with its shifts, ranks and tuning, weather, day and night, saving, keyboard, gamepad
and touch. An autopilot can play shifts as a test.

Not there yet: the story, regular customers and rival riders from the design. The touch controls are built, but
there is no iPad build here. Last worked on in October 2026.

## Download a build

The [releases page](../../releases) has the game for macOS, Windows and Linux. The macOS app is ad-hoc signed, not
notarised: unzip, then right-click the app and choose Open the first time.

## About the sound

The released builds have music, effects and voices made with ElevenLabs. Its terms allow them inside a finished game
but not as loose files, so this repository has the older set instead, computed from scratch by the scripts in
`tools/audio/`. Some sounds have no older version; those stay silent.

## Play from source
```sh
godot --path .            # or open the folder in the Godot editor and press F5
```
| | Keyboard | Gamepad | iPad |
|---|---|---|---|
| Ride (W/S gas & brake, A/D steer) | W A S D / arrows | left stick | joystick |
| Drift (boost on release) | Space | RB | hold Boost while steering |
| Horn | H | Y | Horn |
| Camera chase / overhead | C | Back | settings |
| Garage (at a Rush Hub) | G | LB | tap the Garage chip |
| Pause | Esc | Start | — |

Each **shift** lasts 5 minutes (17:00 into dusk): earn the three money targets
for ★★★, then see your results. The task list (top-left) shows what to pick up
or deliver next; the glowing blue route leads you there. Ride into a restaurant's
ring to grab an order (box holds 3), the customer comes out and waves when
you're close. Freshness drops over time (ice cream
melts fastest), on bumps, and while drifting (ramen spills!). Swap batteries at
the purple Rush Hubs. Lunch (12–13:30) and dinner (18–20:30) rushes bring
more orders. Rank up for perks.

**Career:** every shift introduces one new mechanic with an intro card and
tutorial tips, and difficulty ramps up: Training Day (one order at a time) →
two orders & freshness → cooking & drift boost → battery & hubs → rain &
drawbridges → VIP orders → fragile food → Pro (keeps scaling). Rain showers
make streets slippery (more tips) and end in a rainbow (+50% tips).

**Garage** (title menu, pause menu, or stop at a purple Rush Hub and press G):
paint, trim and seat for the scooter; skin, hair, trousers and name for the
rider (try any colour before buying); six tuning upgrades with 3 levels each
(speed, acceleration, grip, battery, thermo box, springs); and horns. Progress
and looks are saved to `user://profile.json`.

**Graphics** (Settings → Graphics): procedural sky with clouds, sun and stars
that also lights the scene; soft cascaded sun shadows; canal water and wet
streets with screen-space reflections; SSAO and bounce light (SSIL); light
shafts (volumetric fog); street lamps that really light the street at night;
drifting dust in the low sun; ACES tonemapping and bloom. *High* turns
everything on, *Medium* drops bounce light and light shafts, *Low* is for
iPads and older Macs. The GL fallback renderer ignores the screen-space effects.

## Rebuilding generated assets
```sh
blender -b --factory-startup -P tools/blender/build_all.py   # 3D models + icons
python3 tools/audio/build_audio.py                           # music and effects (pure Python + ffmpeg)
godot --headless --import                                    # re-import
```

## Dev flags (after `--`)
```sh
godot --path . -- --play                 # skip title
godot --path . -- --play --bot           # autopilot soak test
godot --path . -- --play --touch         # show iPad buttons on desktop
godot --path . -- --play --hour=21       # start at 21:00 (night)
godot --path . -- --play --bridge        # drawbridge event right away
godot --path . -- --play --at=15,13,180 --shot=/tmp/x.png --delay=3   # screenshot
godot --path . -- --play --no=Pedestrians,Life   # disable systems (perf checks)
godot --path . -- --money=200 --buy=motor,accel --ui=garage:tuning --shot=/tmp/g.png   # UI screenshots
godot --path . -- --look=paint:lilac,trim:black --play   # try a look (--fresh: ignore save)
godot --path . -- --unlock-all          # all cities open (normally unlocked with stars)
godot --path . -- --play --overhead     # start with the fixed overhead camera (direct controls)
godot --path . -- --play --gfx=1        # graphics preset: 0 low, 1 medium, 2 high (also in Settings)
godot --path . -- --city=paris --nohud --landmark=32,30,35 --shot=/tmp/c.png   # city-card thumbnail
```

## Code map
- `scripts/brand.gd` — the name of the game and its house colour
- `scripts/data.gd` — foods, restaurants, ranks, palettes
- `scripts/world/city_map.gd` — the district as ASCII; edit to change the map
- `scripts/world/city_builder.gd` — map → merged meshes, props, colliders
- `scripts/player/scooter.gd` / `camera_rig.gd` — handling and camera
- `scripts/orders.gd` — the delivery loop
- `scripts/objective.gd` — decides the ONE next thing to do; `route_guide.gd` draws the GPS route
- `scripts/ui/*` — HUD (objective pill, box bar, coach tips, title, receipts)
- `scripts/world/life.gd` — pigeons, ducks, gulls, cats, bunting, petals, balloons
- `scripts/world/pedestrians.gd` — crowds (instanced), sitters, organ audience, customers
- `scripts/instanced_model.gd` — draws many multi-part models via MultiMesh
- `shaders/stylized.gdshader` — the toy look (toon light, cloud shadows, window glow, see-through)
- `shaders/post3d.gdshader` — ink outlines from depth, background-only miniature blur

## Credits and licence

Models, pictures, code and the sounds in this repository were made for this game. Fonts: Fredoka, Lilita One and Nunito
(SIL Open Font License); interface icons: [Phosphor](https://phosphoricons.com) (MIT); engine:
[Godot](https://godotengine.org). No licence chosen yet: all rights reserved.

The history was tidied before publishing: times, generated audio and working notes were left out. The game first had
another working title, which showed in nearly every picture, so the steps up to 14 October were joined into one.

class_name Career
## The career: every shift is a "level" that introduces at most one new
## mechanic and nudges the difficulty up. Systems ask Career.rule(key) instead
## of hard-coding numbers. Level = number of shifts completed (capped), so the
## game teaches itself: training day → juggling → kitchens → battery →
## weather & bridges → VIPs → fragile food → pro (scaling forever).

const LEVELS := [
	{
		"name": "Training Day",
		"duration": 150.0, "targets": [8, 16, 26],
		"box": 1, "max_offers": 1, "spawn": [3.9, 5.9], "expire": 90.0, "decay": 0.25,
		"cooking": false, "battery": false, "bridge": false, "weather": false, "vip": 0.0, "fragile": false, "traffic": 0.5,
		"intro": {"icon": "scooter", "title": "Welcome, rookie!", "sub": "Your first shift starts now", "bullets": ["Ride to the glowing restaurant pin", "Grab the order, then follow the arrows", "Deliver to the door before it goes cold"], "pages": [{"icon": "ride", "title": "How to ride", "sub": "Chonky scooter, easy controls", "bullets": ["{move} to ride", "{drift} while turning to drift", "{horn} to honk at pigeons"]}],
			"text": "Ride to the glowing restaurant, grab the order and bring it to the customer's door. That's the job!"},
	},
	{
		"name": "Juggling Act",
		"duration": 180.0, "targets": [16, 34, 55],
		"box": 2, "max_offers": 3, "spawn": [3.9, 6.5], "expire": 70.0, "decay": 0.55,
		"cooking": false, "battery": false, "bridge": false, "weather": false, "vip": 0.0, "fragile": false, "traffic": 0.7,
		"intro": {"icon": "icon_box", "title": "New: Carry two orders", "sub": "Your box just got bigger", "bullets": ["Your box now fits two meals", "Freshness bars show how hot food is", "Plan a route that hits both doors"],
			"text": "Your box now fits two meals. Food cools down over time: watch the freshness bars and plan a smart route."},
	},
	{
		"name": "Kitchen Chaos",
		"duration": 210.0, "targets": [20, 42, 68],
		"box": 3, "max_offers": 4, "spawn": [4.5, 7.2], "expire": 60.0, "decay": 0.75,
		"cooking": true, "battery": false, "bridge": false, "weather": false, "vip": 0.0, "fragile": false, "traffic": 0.85,
		"intro": {"icon": "icon_drift", "title": "New: Cooking & drift boost", "sub": "Kitchens and turbo", "bullets": ["Some meals cook for a few seconds: wait at the pin", "Hold {drift} while turning to drift", "Let go for a turbo boost!"],
			"text": "Some meals need a few seconds in the kitchen. Hold Space while turning to drift, let go for a turbo boost!"},
	},
	{
		"name": "Power Hour",
		"duration": 240.0, "targets": [24, 50, 78],
		"box": 3, "max_offers": 4, "spawn": [3.9, 6.5], "expire": 55.0, "decay": 0.9,
		"cooking": true, "battery": true, "bridge": false, "weather": false, "vip": 0.0, "fragile": false, "traffic": 1.0,
		"intro": {"icon": "battery", "title": "New: Battery", "sub": "Keep an eye on the charge", "bullets": ["Your scooter runs on battery", "The green chip shows what's left", "Roll into an purple Rush Hub to swap"],
			"text": "Your scooter runs on battery. When it gets low, roll into an purple Rush Hub to swap it for a fresh one."},
	},
	{
		"name": "Rainy Days",
		"duration": 270.0, "targets": [26, 54, 84],
		"box": 3, "max_offers": 5, "spawn": [3.6, 5.9], "expire": 52.0, "decay": 1.0,
		"cooking": true, "battery": true, "bridge": true, "weather": true, "vip": 0.0, "fragile": false, "traffic": 1.0,
		"intro": {"icon": "icon_rain", "title": "New: Weather & bridges", "sub": "Slippery streets, bigger tips", "bullets": ["Rain makes the streets slippery", "Customers tip more when it's wet", "Bridges open for boats: find another way"],
			"text": "Rain makes the streets slippery but customers tip more. Bridges sometimes open for boats: find another way!"},
	},
	{
		"name": "Very Important Pizzas",
		"duration": 300.0, "targets": [30, 60, 92],
		"box": 3, "max_offers": 5, "spawn": [3.2, 5.5], "expire": 50.0, "decay": 1.0,
		"cooking": true, "battery": true, "bridge": true, "weather": true, "vip": 0.18, "fragile": false, "traffic": 1.1,
		"intro": {"icon": "icon_vip", "title": "New: VIP orders", "sub": "Royal customers, royal tips", "bullets": ["Golden-crown orders are VIPs", "They don't wait long", "But they tip like royalty"],
			"text": "Orders with a golden crown are for VIPs: they don't wait long, but they tip like royalty."},
	},
	{
		"name": "Handle With Care",
		"duration": 300.0, "targets": [32, 66, 100],
		"box": 3, "max_offers": 6, "spawn": [2.9, 5.2], "expire": 48.0, "decay": 1.05,
		"cooking": true, "battery": true, "bridge": true, "weather": true, "vip": 0.18, "fragile": true, "traffic": 1.2,
		"intro": {"icon": "icon_fragile", "title": "New: Fragile food", "sub": "Ride smooth", "bullets": ["Soups and ice cream can spill", "Bumps cost freshness", "Clean riding keeps them perfect"],
			"text": "Soups and ice cream spill when you bump into things. Ride smooth to keep them perfect!"},
	},
	{
		"name": "Pro Rider",
		"duration": 300.0, "targets": [36, 72, 110],
		"box": 3, "max_offers": 6, "spawn": [2.6, 4.9], "expire": 45.0, "decay": 1.1,
		"cooking": true, "battery": true, "bridge": true, "weather": true, "vip": 0.22, "fragile": true, "traffic": 1.3,
		"intro": {"icon": "icon_trophy", "title": "You're a pro now!", "sub": "Everything is unlocked", "bullets": ["Every shift gets a little busier", "Chase three stars in every city", "Unlock new cities with your stars"],
			"text": "Everything's unlocked. Every shift from here gets a little busier. How many stars can you collect?"},
	},
]


static func level() -> int:
	if Game._arg_value("--career") != "":
		return clampi(int(Game._arg_value("--career")), 0, 99)
	return Game.shifts_played


static func data() -> Dictionary:
	return LEVELS[mini(level(), LEVELS.size() - 1)]


## Beyond the last level things keep getting a bit harder.
static func overtime() -> int:
	return maxi(level() - (LEVELS.size() - 1), 0)


static func rule(key: String) -> Variant:
	var d := data()
	var v: Variant = d.get(key)
	var ot := overtime()
	if ot > 0:
		match key:
			"targets":
				var k := 1.0 + 0.08 * ot
				return [roundi(v[0] * k), roundi(v[1] * k), roundi(v[2] * k)]
			"expire":
				return maxf(v * pow(0.97, ot), 32.0)
			"decay":
				return v * (1.0 + 0.04 * ot)
			"spawn":
				var s := maxf(pow(0.96, ot), 0.6)
				return [v[0] * s, v[1] * s]
	return v


static func enabled(key: String) -> bool:
	return bool(rule(key))


static func shift_name() -> String:
	var n: String = data()["name"]
	return n if overtime() == 0 else "%s %d" % [n, overtime() + 1]


## Mechanic intro to show at the start of this shift (only once per level).
static func intro() -> Dictionary:
	if level() >= LEVELS.size():
		return {}
	return data().get("intro", {})


static func next_unlock() -> Dictionary:
	var n := level() + 1
	if n >= LEVELS.size():
		return {}
	return LEVELS[n].get("intro", {})

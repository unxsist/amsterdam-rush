class_name Data
## Static game content: foods, restaurants, ranks, palettes, names.

# decay: freshness % lost per second. fragility: multiplier on bumps/drifts.
const FOODS := {
	"pizza": {"name": "Pizza", "decay": 0.70, "fragility": 1.1, "tip": 4.0, "temp": "hot"},
	"ramen": {"name": "Ramen", "decay": 0.55, "fragility": 2.6, "tip": 5.0, "temp": "hot"},
	"fries": {"name": "Fries", "decay": 1.10, "fragility": 0.7, "tip": 3.0, "temp": "hot"},
	"sushi": {"name": "Sushi", "decay": 0.35, "fragility": 1.3, "tip": 4.5, "temp": "cold"},
	"icecream": {"name": "Ice cream", "decay": 1.55, "fragility": 1.0, "tip": 6.5, "temp": "frozen"},
	"burger": {"name": "Burger", "decay": 0.65, "fragility": 0.9, "tip": 3.5, "temp": "hot"},
}

# Restaurants, map layouts and city palettes live in cities.gd.

const RANKS := [
	{"name": "Rookie Rider", "xp": 0, "perk": ""},
	{"name": "Street Cruiser", "xp": 120, "perk": "New horns and paints unlocked"},
	{"name": "Bike-Lane Boss", "xp": 320, "perk": "Bigger box: 4 order slots"},
	{"name": "Rush-Hour Hero", "xp": 650, "perk": "Insulated box: food stays fresh longer"},
	{"name": "Delivery Baron", "xp": 1100, "perk": "Big battery: +50% range"},
	{"name": "Rush Legend", "xp": 1800, "perk": "Golden scooter paint"},
]

const ORDER_COLORS := [
	Color("27c4b4"), Color("ff5c8a"), Color("8b6cff"),
	Color("ffc23d"), Color("4aa8ff"), Color("7ad151"),
]

const DOORS := [
	Color("2d5b3d"), Color("b23a32"), Color("2c4f8c"), Color("1f2326"),
	Color("f1eadc"), Color("e0a32e"), Color("5a3a7a"),
]
const SHIRTS := [
	Color("ff6b6b"), Color("4ecdc4"), Color("ffd166"), Color("6c8cff"),
	Color("b388ff"), Color("ff9f43"), Color("1dd1a1"), Color("f78fb3"),
	Color("ffffff"), Color("576574"),
]
const PANTS := [
	Color("34495e"), Color("2d3a6b"), Color("6b4f3a"), Color("3b3b3b"),
	Color("8395a7"), Color("c8b28a"),
]
const SKINS := [
	Color("ffd9b8"), Color("f1c09a"), Color("d9a074"), Color("b77b53"),
	Color("8d5a3b"), Color("5e3a26"),
]
const HAIRS := [
	Color("2b1d14"), Color("5a3a22"), Color("c48a3c"), Color("e9cf7a"),
	Color("1a1a1a"), Color("a33b20"), Color("d9d9d9"),
]
const CARS := [
	Color("ff6b6b"), Color("4ecdc4"), Color("ffd166"), Color("f4f1ea"),
	Color("6c8cff"), Color("95e06c"), Color("2f3542"),
]
const BIKES := [Color("1e1e24"), Color("1e1e24"), Color("2c4f8c"), Color("b23a32"), Color("2d5b3d"), Color("e8d9b5")]

const CUSTOMERS := [
	"Sanne", "Daan", "Fleur", "Joost", "Priya", "Mo", "Lotte", "Bram", "Noor",
	"Jesse", "Femke", "Ahmed", "Yuki", "Luca", "Sem", "Isa", "Tim", "Zara",
	"Ruben", "Mila", "Kofi", "Anouk", "Wouter", "Elif", "Pieter", "Ines",
]


static func pick(arr: Array, rng: RandomNumberGenerator) -> Variant:
	return arr[rng.randi() % arr.size()]


# --- Garage: tuning & cosmetics -----------------------------------------------

## Functional upgrades, 3 levels each. `per` = effect per level (see Game).
const UPGRADES := [
	{"id": "motor", "name": "Turbo Motor", "desc": "Higher top speed", "icon": "streak", "prices": [30, 70, 140], "color": Color("ff5c5c")},
	{"id": "accel", "name": "Zippy Gears", "desc": "Snappier acceleration", "icon": "arrow", "prices": [25, 60, 120], "color": Color("ffb92e")},
	{"id": "grip", "name": "Sticky Tyres", "desc": "Sharper turns, longer drifts", "icon": "scooter", "prices": [25, 60, 120], "color": Color("27c4b4")},
	{"id": "battery", "name": "Mega Battery", "desc": "Ride longer between swaps", "icon": "battery", "prices": [30, 70, 140], "color": Color("7ad151")},
	{"id": "thermo", "name": "Thermo Box", "desc": "Food stays fresh longer", "icon": "cold", "prices": [40, 90, 180], "color": Color("4aa8ff")},
	{"id": "springs", "name": "Bouncy Springs", "desc": "Bumps spill less food", "icon": "star", "prices": [20, 50, 100], "color": Color("8b6cff")},
]

## Cosmetic options. price 0 = free; rank = minimum rank to unlock.
const PAINTS := [
	{"id": "tulip", "name": "Tulip Violet", "color": Color("7c4ddb"), "price": 0},
	{"id": "mint", "name": "Mint", "color": Color("7fd1c7"), "price": 0},
	{"id": "bubblegum", "name": "Bubblegum", "color": Color("ff8fb8"), "price": 0},
	{"id": "sunny", "name": "Sunny", "color": Color("ffd24a"), "price": 15},
	{"id": "sky", "name": "Sky", "color": Color("6fb7ff"), "price": 15},
	{"id": "lilac", "name": "Lilac", "color": Color("b79cff"), "price": 20},
	{"id": "tomato", "name": "Tomato", "color": Color("ff5a4a"), "price": 20},
	{"id": "forest", "name": "Forest", "color": Color("3f9a6a"), "price": 25},
	{"id": "cream", "name": "Cream", "color": Color("f4ead6"), "price": 25},
	{"id": "midnight", "name": "Midnight", "color": Color("2e3552"), "price": 35},
	{"id": "tangerine", "name": "Tangerine", "color": Color("ff9a3c"), "price": 35, "rank": 1},
	{"id": "candy", "name": "Candy Apple", "color": Color("d6264a"), "price": 50, "rank": 2},
	{"id": "gold", "name": "Legend Gold", "color": Color("ffcf3a"), "price": 0, "rank": 5},
]
const TRIMS := [
	{"id": "white", "name": "Classic White", "color": Color("f6f1e7"), "price": 0},
	{"id": "cream", "name": "Vanilla", "color": Color("efe0bd"), "price": 0},
	{"id": "black", "name": "Liquorice", "color": Color("2e2d38"), "price": 10},
	{"id": "pink", "name": "Flamingo", "color": Color("ffb3cf"), "price": 10},
	{"id": "teal", "name": "Lagoon", "color": Color("2fb3a8"), "price": 15},
	{"id": "chrome", "name": "Chrome", "color": Color("c9d3dd"), "price": 30, "rank": 1},
]
const SEATS := [
	{"id": "brown", "name": "Saddle Brown", "color": Color("5a4038"), "price": 0},
	{"id": "black", "name": "Night", "color": Color("2a2730"), "price": 0},
	{"id": "red", "name": "Cherry", "color": Color("c8323c"), "price": 10},
	{"id": "cream", "name": "Cream", "color": Color("efe4cf"), "price": 10},
	{"id": "plaid", "name": "Teal", "color": Color("2f7f86"), "price": 15},
]
const PANTS_OPTIONS := [
	{"id": "navy", "name": "Navy", "color": Color("2e3a5c"), "price": 0},
	{"id": "denim", "name": "Denim", "color": Color("3f6f9c"), "price": 0},
	{"id": "teal", "name": "Teal", "color": Color("3f7d8c"), "price": 0},
	{"id": "charcoal", "name": "Charcoal", "color": Color("3b3b44"), "price": 0},
	{"id": "khaki", "name": "Khaki", "color": Color("c8b28a"), "price": 0},
	{"id": "plum", "name": "Plum", "color": Color("6b3f6e"), "price": 10},
	{"id": "mustard", "name": "Mustard", "color": Color("d9a52e"), "price": 10},
]
const HORNS := [
	{"id": "horn_meep", "name": "Meep Meep", "price": 0},
	{"id": "bike_bell", "name": "Bike Bell", "price": 10},
	{"id": "horn_honk", "name": "Big Honk", "price": 20, "rank": 1},
	{"id": "duck_quack", "name": "Rubber Duck", "price": 25},
	{"id": "tram_ding_ding", "name": "Tram Ding", "price": 30},
	{"id": "car_horn", "name": "Beep Beep", "price": 15},
]


static func find(list: Array, id: String) -> Dictionary:
	for e in list:
		if e["id"] == id:
			return e
	return list[0]

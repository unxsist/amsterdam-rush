extends Node
## Theme layer: the name and the house colour of the game live here.

const BRAND_NAME := "Amsterdam Rush"
const GAME_TITLE := "Amsterdam"
const GAME_SUBTITLE := "Rush"
const TAGLINE := "Deliver happiness, one tiny city at a time"
const HUB_NAME := "Rush Hub"
const CURRENCY := "€"

const ACCENT := Color("7c4ddb")
const ACCENT_DARK := Color("5b32b0")
const ACCENT_3D := Color("7f4fe6")  # lit 3D surfaces
const ACCENT_LIGHT := Color("bba0f5")
const CREAM := Color("fff6ea")
const INK := Color("3a2a22")


func money(amount: float) -> String:
	var sign_str := "-" if amount < 0.0 else ""
	return "%s%s%.2f" % [sign_str, currency(), absf(amount)]


## Whole-euro prices for the shop ("€30").
func price(amount: float) -> String:
	return "%s%d" % [currency(), roundi(amount)]


## Currency of the city you're riding in (falls back to the brand default).
func currency() -> String:
	return Cities.current().get("currency", CURRENCY)

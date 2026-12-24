class_name Look
## Turns the saved profile into model tints for the scooter and rider, so the
## world scooter, the garage preview and the title all look the same.


static func scooter_tints(p: Dictionary = {}) -> Dictionary:
	if p.is_empty():
		p = Game.profile
	return {
		"tint": Data.find(Data.PAINTS, p["paint"])["color"],
		"tint2": Color("2d2d2d"),
		"plain.white": Data.find(Data.TRIMS, p["trim"])["color"],
		"plain.seat": Data.find(Data.SEATS, p["seat"])["color"],
	}


static func rider_tints(p: Dictionary = {}) -> Dictionary:
	if p.is_empty():
		p = Game.profile
	return {
		"skin": Data.SKINS[clampi(int(p["skin"]), 0, Data.SKINS.size() - 1)],
		"hair": Data.HAIRS[clampi(int(p["hair"]), 0, Data.HAIRS.size() - 1)],
		"tint": Brand.ACCENT,
		"tint2": Data.find(Data.PANTS_OPTIONS, p["pants"])["color"],
	}


## Builds scooter + seated rider under `parent`; returns {model, rider}.
static func build(parent: Node3D, p: Dictionary = {}) -> Dictionary:
	var model := ModelLib.instantiate("scooter", scooter_tints(p))
	parent.add_child(model)
	var rider := ModelLib.instantiate("rider", rider_tints(p))
	var seat := ModelLib.part(model, "SeatSocket")
	rider.position = seat.position if seat else Vector3(0, 0.82, 0.2)
	parent.add_child(rider)
	return {"model": model, "rider": rider}

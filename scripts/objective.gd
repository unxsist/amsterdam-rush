class_name Objective
extends Node
## Decides the ONE thing the player should do next, so the HUD pill, the GPS
## route and the edge arrows all agree. Re-evaluated a few times per second.

signal changed(goal: Dictionary)

enum K { NONE, PICKUP, DELIVER, COOKING, BATTERY }

var main: Node
var orders: OrderManager
var scooter: Scooter
## kind, title, sub, icon, color, target (Vector3), order, key (stable id)
var current := {"kind": K.NONE, "key": ""}
var _t := 0.0


func setup(m: Node) -> void:
	main = m
	scooter = m.scooter


func _ready() -> void:
	orders = main.systems.get("Orders")


func _process(delta: float) -> void:
	if Game.state != Game.State.PLAYING or orders == null:
		return
	_t -= delta
	if _t > 0.0:
		return
	_t = 0.2
	var g := _compute()
	var was: String = current.get("key", "")
	current = g
	if g["key"] != was:
		changed.emit(g)


func has_target() -> bool:
	return current.get("kind", K.NONE) != K.NONE


func _dist(p: Vector3) -> float:
	var d := p - scooter.global_position
	d.y = 0.0
	return d.length()


func _nearest_hub() -> Vector3:
	var best := Vector3.ZERO
	var bd := 1e9
	for h in orders.hubs:
		var d := _dist(h["zone"])
		if d < bd:
			bd = d
			best = h["zone"]
	return best


func _compute() -> Dictionary:
	var ready: Array = []
	var cooking: Array = []
	for o in orders.offers:
		if o.state == OrderManager.S.READY:
			ready.append(o)
		else:
			cooking.append(o)
	var room := orders.carried.size() < Game.box_slots
	if scooter.battery < 15.0:
		return {"kind": K.BATTERY, "key": "battery", "title": "Battery low!",
			"sub": "Swap it at the %s" % Brand.HUB_NAME, "icon": "battery",
			"color": Brand.ACCENT, "target": _nearest_hub(), "order": null}
	# Something about to spoil beats everything else.
	var urgent: OrderManager.Order = null
	for o in orders.carried:
		if o.freshness < 45.0 and (urgent == null or o.freshness < urgent.freshness):
			urgent = o
	var deliver: OrderManager.Order = urgent
	if deliver == null and not orders.carried.is_empty() and (not room or ready.is_empty()):
		deliver = _nearest(orders.carried, true)
	if deliver == null and not orders.carried.is_empty() and not ready.is_empty():
		# Pick up only if it is clearly closer than the nearest drop-off.
		var near_drop: OrderManager.Order = _nearest(orders.carried, true)
		var near_pick: OrderManager.Order = _nearest(ready, false)
		if _dist(near_drop.address["zone"]) < _dist(near_pick.restaurant["zone"]) * 1.3:
			deliver = near_drop
	if deliver != null:
		var food: Dictionary = Data.FOODS[deliver.food]
		return {"kind": K.DELIVER, "key": "d%d" % deliver.id,
			"title": "Deliver to %s" % deliver.customer,
			"sub": "%s · %s" % [food["name"], _fresh_word(deliver)], "icon": deliver.food,
			"color": deliver.color, "target": deliver.address["zone"], "order": deliver}
	if room and not ready.is_empty():
		var o: OrderManager.Order = _nearest(ready, false)
		var food: Dictionary = Data.FOODS[o.food]
		return {"kind": K.PICKUP, "key": "p%d" % o.id,
			"title": "Pick up at %s" % o.restaurant["name"],
			"sub": "%s for %s" % [food["name"], o.customer], "icon": o.food,
			"color": o.color, "target": o.restaurant["zone"], "order": o}
	if room and not cooking.is_empty():
		var o: OrderManager.Order = _nearest(cooking, false)
		return {"kind": K.COOKING, "key": "c%d" % o.id,
			"title": "Head to %s" % o.restaurant["name"],
			"sub": "Cooking… ready in %ds" % ceili(o.prep), "icon": o.food,
			"color": o.color, "target": o.restaurant["zone"], "order": o}
	return {"kind": K.NONE, "key": "none", "title": "Cruise around",
		"sub": "New orders pop up at restaurants soon", "icon": "scooter",
		"color": Color("8a7a70"), "target": Vector3.ZERO, "order": null}


func _nearest(list: Array, by_address: bool) -> OrderManager.Order:
	var best: OrderManager.Order = null
	var bd := 1e9
	for o in list:
		var p: Vector3 = o.address["zone"] if by_address else o.restaurant["zone"]
		var d := _dist(p)
		if d < bd:
			bd = d
			best = o
	return best


static func _fresh_word(o: OrderManager.Order) -> String:
	var temp: String = Data.FOODS[o.food]["temp"]
	if o.freshness > 85: return "piping hot" if temp == "hot" else "nice and cold"
	if o.freshness > 68: return "still good"
	if o.freshness > 50: return "hurry up!"
	if o.freshness > 30: return "going soggy!" if temp == "hot" else "melting!"
	return "oh no…"

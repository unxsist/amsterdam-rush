class_name Coach
extends Control
## Step-by-step onboarding card at the bottom of the screen. One tip at a
## time, each ticks off with a little celebration when the player does it.
## Text tokens in {braces} render as key caps ({W}, {Space}).

var main: Node
var orders: OrderManager
var scooter: Scooter
var touch := false
var card: PanelContainer
var row: HBoxContainer
var _queue: Array[Dictionary] = []
var _active: Dictionary = {}
var _done := {}
var _travel := 0.0
var _last_pos := Vector3.ZERO
var _busy := false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	card = PanelContainer.new()
	var st := UIKit.glass_style(20, Vector4(10, 7, 18, 7), 0.82)
	card.add_theme_stylebox_override("panel", st)
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(card)
	row = HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	card.add_child(row)
	card.modulate.a = 0.0
	orders = main.systems.get("Orders")
	scooter = main.scooter
	if orders:
		orders.picked.connect(_on_picked)
		orders.delivered.connect(_on_delivered)
	scooter.drift_boost.connect(func(_l): complete("drift"))
	scooter.honked.connect(func(_p): complete("honk"))
	scooter.battery_changed.connect(_on_battery)


func begin() -> void:
	_last_pos = scooter.global_position
	var lv := Career.level()
	match lv:
		0:
			if touch:
				push("ride", "Push the stick to ride, tilt it left or right to steer")
			else:
				if Game.direct_controls and not Game.camera_follow:
					push("ride", "Ride with  {W} {A} {S} {D}  or the arrow keys")
				else:
					push("ride", "Hold  {W}  to ride,  {A} {D}  to steer")
			push("pickup", "Follow the blue arrows to the restaurant and roll into the ring")
		1:
			push("juggle", "Your box fits 2 orders now. Grab both, then deliver the coldest first!", 9.0)
		2:
			if touch:
				push("drift", "Hold the lightning button while turning to drift, let go to boost!")
			else:
				push("drift", "Hold  {Space}  while turning to drift, let go to boost!")
		3:
			push("battery_intro", "Watch the battery bar (top right). Swap it at a purple %s." % Brand.HUB_NAME, 9.0)
		_:
			push("goal", "Earn the money targets for three stars. Go go go!", 6.0)


func push(key: String, text: String, auto_done := 0.0) -> void:
	if _done.has(key):
		return
	for q in _queue:
		if q["key"] == key:
			return
	if _active.get("key", "") == key:
		return
	_queue.append({"key": key, "text": text, "auto": auto_done})
	if _active.is_empty() and not _busy:
		_next()


func complete(key: String) -> void:
	_done[key] = true
	for i in range(_queue.size() - 1, -1, -1):
		if _queue[i]["key"] == key:
			_queue.remove_at(i)
	if _active.get("key", "") == key:
		_finish_active(true)


func _on_picked(o: OrderManager.Order) -> void:
	complete("pickup")
	if not _done.has("deliver"):
		push("deliver", "Bring the %s to %s's door. It cools down, so hurry!" % [Data.FOODS[o.food]["name"].to_lower(), o.customer])


func _on_delivered(_o: OrderManager.Order, _r: Dictionary) -> void:
	complete("deliver")
	if Career.level() == 0:
		if Game.deliveries <= 1 or not _done.has("goal0"):
			_done["goal0"] = true
			push("goal0", "Every delivery earns money. Hit the targets (top left) for stars!", 8.0)
		else:
			push("honk", "Say hi! Press  {%s}  to honk, people wave back" % ("♪" if touch else "H"), 9.0)


## Context tips fired by world events (weather, bridge, VIPs, fragile food).
func event_tip(key: String) -> void:
	match key:
		"rain":
			push("rain", "Rain! Streets are slippery, brake early. Customers tip extra in bad weather.", 8.0)
		"bridge":
			push("bridge", "The bridge is opening for a boat. Take another bridge or wait!", 7.0)
		"vip":
			push("vip", "A VIP order! Golden crown = huge tip, but they won't wait long.", 8.0)
		"cooking":
			push("cooking", "That kitchen needs a moment. Grab other orders while it cooks!", 7.0)
		"fragile":
			push("fragile", "Fragile food on board. Avoid bumps or it spills!", 7.0)
		"rainbow":
			push("rainbow", "A rainbow! Tips are +50% while it lasts!", 6.0)


func _on_battery(pct: float) -> void:
	if pct < 35.0:
		push("battery", "Battery low? Roll into a purple %s ring to swap it" % Brand.HUB_NAME)
	elif pct > 99.0 and _active.get("key", "") == "battery":
		complete("battery")


func _process(delta: float) -> void:
	# Bottom-left hint chip (sheet panel 1); on iPad it sits above the stick.
	card.position = Vector2(24.0, size.y - card.size.y - (250.0 if touch else 26.0))
	if Game.state != Game.State.PLAYING:
		return
	if _active.get("key", "") == "ride":
		_travel += scooter.global_position.distance_to(_last_pos)
		if _travel > 30.0:
			complete("ride")
	_last_pos = scooter.global_position
	if _active.get("key", "") == "pickup" and orders and not orders.carried.is_empty():
		complete("pickup")
	if not _active.is_empty() and _active["auto"] > 0.0:
		_active["auto"] -= delta
		if _active["auto"] <= 0.0:
			_finish_active(false)


func _set_text(text: String, done := false) -> void:
	for c in row.get_children():
		row.remove_child(c)
		c.queue_free()
	if done:
		var tick := UIKit.label("✓", 20, UIKit.GREEN, 800)
		row.add_child(tick)
	var parts := text.split("{")
	for i in parts.size():
		var part := parts[i]
		if i > 0:
			var close := part.find("}")
			if close >= 0:
				row.add_child(_keycap(part.substr(0, close)))
				part = part.substr(close + 1)
		if part.strip_edges() != "":
			row.add_child(UIKit.label(part.strip_edges(), 18, Color.WHITE, 700))


func _keycap(t: String) -> Control:
	var p := PanelContainer.new()
	var ks := UIKit.row_style(8, Vector4(8, 0, 8, 1), Color.WHITE)
	p.add_theme_stylebox_override("panel", ks)
	var l := UIKit.label(t, 16, UIKit.INK, 800)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	p.add_child(l)
	return p


func _next() -> void:
	if _queue.is_empty():
		_active = {}
		return
	_active = _queue.pop_front()
	_set_text(_active["text"])
	card.reset_size()
	await get_tree().process_frame
	card.reset_size()
	card.pivot_offset = card.size * 0.5
	card.scale = Vector2(0.97, 0.97)
	var tw := card.create_tween()
	tw.tween_property(card, "modulate:a", 1.0, 0.2)
	tw.parallel().tween_property(card, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	Audio.play("pop", -8.0)


func _finish_active(success: bool) -> void:
	_busy = true
	var key: String = _active.get("key", "")
	_active = {}
	var tw := card.create_tween()
	if success:
		_set_text("Nice!", true)
		card.size = Vector2.ZERO
		card.reset_size()
		card.pivot_offset = card.size * 0.5
		tw.tween_property(card, "scale", Vector2(1.03, 1.03), 0.08)
		tw.tween_property(card, "scale", Vector2.ONE, 0.16)
		tw.tween_interval(0.7)
		if key != "":
			Audio.play("combo", -10.0)
	tw.tween_property(card, "modulate:a", 0.0, 0.25)
	tw.tween_interval(0.6)
	tw.tween_callback(func():
		_busy = false
		_next())

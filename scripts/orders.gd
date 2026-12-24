class_name OrderManager
extends Node3D
## The delivery loop: offers appear at restaurants, ride in to grab them,
## keep them fresh, drop them at the customer's door. Also battery hubs.

signal orders_changed
signal delivered(order: Order, result: Dictionary)
signal picked(order: Order)
signal offer_added(order: Order)
signal expired(order: Order)
signal hub_progress(p: float)
signal tip_requested(key: String)

enum S { COOKING, READY, CARRIED, DONE }

## Wide streets made the districts ~15% bigger: food cools a bit slower.
const TRIP_SCALE := 0.87
const ZONE_R := 4.6
const HUB_R := 4.2
const MAX_PICK_SPEED := 11.0
const SWAP_TIME := 1.1
const SWAP_COST := 1.5
const VIP_NAMES := ["Mayor Mo", "DJ Fleur", "Chef Ramsey", "Princess Pip", "Captain Bram", "Mx. Sparkle", "Grandma Gouda", "Sir Lancelot"]

class Order:
	var id := 0
	var restaurant: Dictionary
	var food := "pizza"
	var state := 0
	var prep := 0.0
	var prep_total := 0.0
	var expire := 0.0
	var expire_total := 1.0
	var freshness := 100.0
	var address: Dictionary
	var customer := ""
	var color := Color.WHITE
	var distance := 0.0
	var carried_time := 0.0
	var pin: Pin3D
	var ring: MeshInstance3D
	var beacon: MeshInstance3D
	var ped: Variant = null      # waiting customer / restaurant staff (Pedestrians.Ped)
	var vip := false
	var flash := false
	var sizzle: Node = null


var main: Node
var player: Scooter
var peds: Node
var restaurants: Array[Dictionary] = []
var hubs: Array[Dictionary] = []
var addresses: Array[Dictionary] = []
var offers: Array[Order] = []
var carried: Array[Order] = []
var rng := RandomNumberGenerator.new()
var _spawn_timer := 2.5
var _next_id := 1
var _color_idx := 0
var _hub_t := 0.0
var _hub_rings: Array[MeshInstance3D] = []
var _hub_pins: Array[Pin3D] = []
var _zone_shader: Shader
var _beacon_shader: Shader
var _first_offer := true
var tutorial_step := 0


func setup(m: Node) -> void:
	main = m
	player = m.scooter
	restaurants = m.builder.restaurants
	hubs = m.builder.hubs
	addresses = m.builder.addresses


func _ready() -> void:
	rng.randomize()
	_zone_shader = load("res://shaders/zone.gdshader")
	_beacon_shader = load("res://shaders/beacon.gdshader")
	peds = main.systems.get("Pedestrians")
	player.bumped.connect(_on_bump)
	if peds:
		peds.ped_bumped.connect(func(_p): _jostle(5.0))
	for h in hubs:
		var ring := _make_ring(Brand.ACCENT, HUB_R * 2.0)
		ring.position = h["zone"] + Vector3(0, 0.16, 0)
		add_child(ring)
		_hub_rings.append(ring)
		var pin := Pin3D.make("battery", Brand.ACCENT, 6.5, 1.0)
		pin.position = h["zone"]
		pin.visible = false
		add_child(pin)
		_hub_pins.append(pin)


# --- visuals ----------------------------------------------------------------

func _make_ring(col: Color, size: float) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(size, size)
	mi.mesh = q
	var m := ShaderMaterial.new()
	m.shader = _zone_shader
	m.set_shader_parameter("color", col)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func _make_beacon(col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.top_radius = 0.9
	c.bottom_radius = 0.9
	c.height = 26.0
	c.cap_top = false
	c.cap_bottom = false
	c.radial_segments = 16
	mi.mesh = c
	var m := ShaderMaterial.new()
	m.shader = _beacon_shader
	m.set_shader_parameter("color", col)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func _clear_visuals(o: Order) -> void:
	if o.sizzle:
		o.sizzle.queue_free()
		o.sizzle = null
	if o.pin:
		o.pin.pop_out()
		o.pin = null
	for n in [o.ring, o.beacon]:
		if n:
			n.queue_free()
	o.ring = null
	o.beacon = null


# --- spawning ---------------------------------------------------------------

func max_offers() -> int:
	return int(Career.rule("max_offers")) + (1 if Game.is_rush() and Career.level() >= 2 else 0)


func _spawn_offer(force_vip := false, food := "") -> Order:
	if restaurants.is_empty():
		return null
	var r: Dictionary
	for cand in restaurants:
		# Dev staging: an order from a restaurant serving this food.
		if food != "" and cand["food"] == food:
			r = cand
	if not r.is_empty():
		_first_offer = false
	elif _first_offer:
		# Onboarding: first order at the restaurant nearest to the player.
		var best := 1e9
		for cand in restaurants:
			var d: float = (cand["zone"] as Vector3).distance_to(player.global_position)
			if d < best:
				best = d
				r = cand
		_first_offer = false
	else:
		for attempt in 8:
			r = restaurants[rng.randi() % restaurants.size()]
			var count := 0
			for o in offers:
				if o.restaurant == r:
					count += 1
			if count < 2:
				break
	var o := Order.new()
	o.id = _next_id
	_next_id += 1
	o.restaurant = r
	o.food = r["food"]
	o.color = Data.ORDER_COLORS[_color_idx % Data.ORDER_COLORS.size()]
	_color_idx += 1
	o.customer = Data.pick(Data.CUSTOMERS, rng)
	o.prep_total = 0.0 if not Career.enabled("cooking") or rng.randf() < 0.45 or offers.is_empty() else rng.randf_range(4.0, 12.0)
	o.prep = o.prep_total
	o.state = S.COOKING if o.prep > 0.0 else S.READY
	o.expire_total = float(Career.rule("expire")) / TRIP_SCALE * (0.8 if Game.is_rush() else 1.0)
	o.vip = force_vip or (Career.level() >= 5 and rng.randf() < float(Career.rule("vip")))
	if o.vip:
		o.expire_total *= 0.65
		o.customer = Data.pick(VIP_NAMES, rng)
	o.expire = o.expire_total
	# Pin above the restaurant, offset if several are waiting there.
	var stack := 0
	for other in offers:
		if other.restaurant == r:
			stack += 1
	o.pin = Pin3D.make(o.food, Color("ffc23d") if o.vip else o.color, 7.0 + stack * 1.9, 1.3 if o.vip else 1.15)
	if o.vip:
		o.pin.set_text("VIP")
	o.pin.position = r["door"] + (r["zone"] - r["door"]) * 0.3
	add_child(o.pin)
	o.ring = _make_ring(o.color, ZONE_R * 2.0)
	o.ring.position = (r["zone"] as Vector3) + Vector3(0, 0.15 + stack * 0.01, 0)
	add_child(o.ring)
	offers.append(o)
	if o.state == S.COOKING:
		var sz := Audio.make_loop("food_sizzle", self, true) as AudioStreamPlayer3D
		if sz:
			sz.global_position = o.restaurant["door"] + Vector3(0, 1.0, 0)
			sz.volume_db = -8.0
			sz.unit_size = 6.0
			sz.max_distance = 35.0
			o.sizzle = sz
			# steam puffs out of the kitchen while it cooks
			var steam := CPUParticles3D.new()
			steam.amount = 10
			steam.lifetime = 1.8
			steam.direction = Vector3.UP
			steam.spread = 18.0
			steam.initial_velocity_min = 1.2
			steam.initial_velocity_max = 2.0
			steam.gravity = Vector3(0.3, 0.4, 0)
			var sm := SphereMesh.new()
			sm.radius = 0.35
			sm.height = 0.7
			sm.radial_segments = 8
			sm.rings = 4
			var mat := StandardMaterial3D.new()
			mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.vertex_color_use_as_albedo = true
			sm.material = mat
			steam.mesh = sm
			var curve := Curve.new()
			curve.add_point(Vector2(0, 0.3))
			curve.add_point(Vector2(0.4, 1.0))
			curve.add_point(Vector2(1, 1.4))
			steam.scale_amount_curve = curve
			var g := Gradient.new()
			g.set_color(0, Color(1, 1, 1, 0.75))
			g.set_color(1, Color(1, 1, 1, 0.0))
			steam.color_ramp = g
			steam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			sz.add_child(steam)
			steam.position = Vector3(0, 4.6, 0)
	Audio.play("order_new", -3.0)
	if o.vip:
		Audio.play("vip_fanfare", -6.0)
		tip_requested.emit("vip")
	elif o.state == S.COOKING:
		tip_requested.emit("cooking")
	offer_added.emit(o)
	orders_changed.emit()
	return o


## Chaos event: a super-urgent order with a short fuse and double tips.
func spawn_flash() -> void:
	if restaurants.is_empty():
		return
	_spawn_offer()
	var o: Order = offers[offers.size() - 1]
	o.flash = true
	o.state = S.READY
	o.prep = 0.0
	o.expire_total = 28.0
	o.expire = o.expire_total
	o.pin.set_text("FLASH!")
	o.pin.urgent = true


func _pick_address(from: Vector3) -> Dictionary:
	var used := []
	for o in carried:
		used.append(o.address)
	var best: Dictionary = {}
	for attempt in 40:
		var a: Dictionary = addresses[rng.randi() % addresses.size()]
		if a in used:
			continue
		var d: float = (a["zone"] as Vector3).distance_to(from)
		if d > 50.0 and d < 190.0:
			return a
		best = a
	return best


# --- update -----------------------------------------------------------------

func _process(delta: float) -> void:
	if Game.state != Game.State.PLAYING:
		return
	_spawn_timer -= delta
	if _spawn_timer <= 0.0:
		var sp: Array = Career.rule("spawn")
		_spawn_timer = rng.randf_range(sp[0], sp[1]) * (0.7 if Game.is_rush() else 1.0)
		if offers.size() < max_offers():
			_spawn_offer()
	var ppos := player.global_position
	var slow := absf(player.speed) < MAX_PICK_SPEED
	# Offers
	for i in range(offers.size() - 1, -1, -1):
		var o := offers[i]
		if o.state == S.COOKING:
			o.prep -= delta
			o.pin.set_text("Cooking %ds" % ceili(o.prep))
			o.pin.set_progress(1.0 - o.prep / maxf(o.prep_total, 0.01))
			if o.prep <= 0.0:
				o.state = S.READY
				o.pin.set_text("Ready!")
				o.pin.set_progress(-1.0)
				o.pin.pop()
				if o.sizzle:
					o.sizzle.queue_free()
					o.sizzle = null
				Audio.play_at("order_ready", o.restaurant["zone"], -2.0)
		elif o.state == S.READY:
			o.expire -= delta
			o.pin.urgent = o.expire < 10.0 or o.flash
			if o.expire <= 0.0:
				_expire(o)
				continue
			var pd := ppos.distance_to(o.restaurant["zone"])
			if peds and o.ped == null and pd < 32.0 and not _staff_busy(o):
				var f := CityMap.dir_vec(o.restaurant["facing"])
				o.ped = peds.customer_appear(o.restaurant["door"] + f * 0.3, f, true)
			var near := pd < ZONE_R
			if near and slow and carried.size() < Game.box_slots:
				_pick_up(o)
	# Carried
	var drifting := player.drifting
	for i in range(carried.size() - 1, -1, -1):
		var o := carried[i]
		var food: Dictionary = Data.FOODS[o.food]
		o.carried_time += delta
		o.freshness -= food["decay"] * Game.decay_mult * TRIP_SCALE * delta
		if drifting:
			o.freshness -= 1.6 * food["fragility"] * delta
		o.freshness = maxf(o.freshness, 0.0)
		var dd := ppos.distance_to(o.address["zone"])
		if peds and o.ped == null and dd < 38.0:
			var f := CityMap.dir_vec(o.address["facing"])
			o.ped = peds.customer_appear(o.address["door"] + f * 0.2, f)
			if o.vip and ModelLib.has_model("vip_crown"):
				var crown := ModelLib.instantiate("vip_crown")
				crown.position = Vector3(0, 1.62, 0)
				crown.scale = Vector3.ONE * 1.3
				(o.ped.node as Node3D).add_child(crown)
			Audio.play_at("door_bell", o.address["door"], -6.0)
		if dd < ZONE_R and slow:
			_deliver(o)
	_update_hubs(delta, ppos)


func _staff_busy(o: Order) -> bool:
	for other in offers:
		if other != o and other.restaurant == o.restaurant and other.ped != null:
			return true
	return false


func _expire(o: Order) -> void:
	offers.erase(o)
	if o.ped != null and peds:
		peds.ped_leave(o.ped)
		o.ped = null
	_clear_visuals(o)
	Audio.play("order_expired", -4.0)
	expired.emit(o)
	orders_changed.emit()


func _pick_up(o: Order) -> void:
	offers.erase(o)
	_clear_visuals(o)
	var hop_from: Vector3 = o.restaurant["door"] + Vector3(0, 1.4, 0)
	if o.ped != null and peds:
		hop_from = (o.ped.node as Node3D).global_position + Vector3(0, 1.6, 0)
		peds.ped_leave(o.ped)
		o.ped = null
	_food_hop(o.food, hop_from, player, Vector3(0, 2.2, 0.9))
	o.state = S.CARRIED
	o.address = _pick_address(o.restaurant["zone"])
	o.distance = (o.address["zone"] as Vector3).distance_to(o.restaurant["zone"])
	carried.append(o)
	var a := o.address
	o.pin = Pin3D.make("house", o.color, 5.5 + a["floors"] * 2.6, 1.2)
	o.pin.position = a["door"]
	add_child(o.pin)
	o.ring = _make_ring(o.color, ZONE_R * 2.0)
	o.ring.position = (a["zone"] as Vector3) + Vector3(0, 0.16, 0)
	add_child(o.ring)
	o.beacon = _make_beacon(o.color)
	o.beacon.position = (a["zone"] as Vector3) + Vector3(0, 13.0, 0)
	add_child(o.beacon)
	o.pin.set_text(o.customer)
	Audio.play("pickup")
	Fx.ring(player.global_position, Color(o.color, 0.8), 4.0)
	Fx.shake(0.08)
	if Career.enabled("fragile") and Data.FOODS[o.food]["fragility"] >= 1.0:
		tip_requested.emit("fragile")
	player._squash_v += 3.0
	picked.emit(o)
	orders_changed.emit()


func _deliver(o: Order) -> void:
	carried.erase(o)
	_clear_visuals(o)
	o.state = S.DONE
	var f := o.freshness
	var stars := 1
	if f >= 85.0: stars = 5
	elif f >= 68.0: stars = 4
	elif f >= 50.0: stars = 3
	elif f >= 30.0: stars = 2
	var food: Dictionary = Data.FOODS[o.food]
	var fee := 2.5 + o.distance * 0.018
	var tip: float = food["tip"] * pow(f / 100.0, 1.6)
	if o.flash:
		tip *= 2.0
	if Game.tip_frenzy > 0.0:
		tip *= 1.5
	if o.vip:
		tip *= 2.5
		Audio.play("vip_fanfare", -2.0)
	tip *= 1.0 + 0.35 * Game.rain + (0.5 if Game.rainbow_bonus > 0.0 else 0.0)
	if stars >= 4:
		Game.streak += 1
	else:
		Game.streak = 0
	var mult := 1.0 + 0.1 * clampf(Game.streak - 1, 0, 10)
	tip *= mult
	var total := snappedf(fee + tip, 0.05)
	Game.deliveries += 1
	Game.save_profile()
	Game.add_money(total)
	Game.add_xp(stars * 6 + (8 if stars == 5 else 0))
	Audio.play("deliver")
	player.celebrate()
	if stars == 5:
		Audio.play("five_star", -2.0)
		Audio.play("crowd_cheer", -6.0)
	if Game.streak >= 2:
		Audio.play("combo", -5.0, 1.0 + minf(Game.streak, 6) * 0.05)
	if peds:
		var facing := CityMap.dir_vec(o.address["facing"])
		if o.ped != null:
			_food_hop(o.food, player.global_position + Vector3(0, 2.2, 0), o.ped.node, Vector3(0, 1.6, 0))
			peds.customer_receive(o.ped, stars >= 3, stars)
			o.ped = null
		else:
			peds.spawn_customer(o.address["door"] + facing * 0.2, facing, stars >= 3)
	_float_text(o.address["door"] + Vector3(0, 3.0, 0), "+" + Brand.money(total), Color("ffd23d"))
	_star_burst(o.address["zone"], stars)
	Fx.ring(o.address["zone"], Color(o.color, 0.8), 5.0)
	Fx.shake(0.12 + 0.05 * stars)
	if stars >= 4 or o.vip:
		Fx.coins(o.address["door"] + Vector3(0, 1.5, 0), 10 + stars * 3)
		Audio.play("coin_burst", -6.0)
	Fx.comic(o.address["door"] + Vector3(0, 4.2, 0), ["Yum!", "Thanks!", "Wow!", "Perfect!", "Speedy!"][min(stars - 1, 4)] if stars >= 3 else "Hmm...", Color("ffb92e") if stars >= 3 else Color("8395a7"), 0.8)
	if stars >= 4:
		_confetti(o.address["door"], 40 + stars * 8)
		Audio.play_at("confetti", o.address["door"], -6.0)
	delivered.emit(o, {"stars": stars, "fee": fee, "tip": tip, "total": total, "streak": Game.streak})
	orders_changed.emit()


func _on_bump(impact: float) -> void:
	_jostle(impact * 0.9)


func _jostle(amount: float) -> void:
	var fragile := Career.enabled("fragile")
	var spilled := false
	for o in carried:
		var food: Dictionary = Data.FOODS[o.food]
		var k: float = food["fragility"] * (1.0 if fragile else 0.3)
		o.freshness = maxf(o.freshness - amount * k * Game.jostle_mult, 0.0)
		if fragile and food["fragility"] >= 1.0 and amount > 4.0:
			spilled = true
	if spilled:
		Audio.play("spill_splat", -2.0, randf_range(0.9, 1.1))
		Fx.comic(player.global_position + Vector3(0, 3.2, 0), "SPLASH!", Color("4aa8ff"))
		Fx.splat(player.global_position + Vector3(0, 1.4, 0.0), Color("f2b04a"))
	if not carried.is_empty() and amount > 3.0:
		orders_changed.emit()


func _update_hubs(delta: float, ppos: Vector3) -> void:
	var low := player.battery < 35.0
	var in_zone := false
	for i in hubs.size():
		_hub_pins[i].visible = low
		if ppos.distance_to(hubs[i]["zone"]) < HUB_R and absf(player.speed) < 4.0 and player.battery < 97.0:
			in_zone = true
	if in_zone:
		_hub_t += delta
		if _hub_t >= SWAP_TIME:
			_hub_t = 0.0
			var cost := SWAP_COST if Game.money >= SWAP_COST else 0.0
			if cost > 0.0:
				Game.add_money(-cost)
			player.swap_battery()
			_float_text(ppos + Vector3(0, 2.5, 0), "Battery 100%!", Color("7ad151"))
	else:
		_hub_t = 0.0
	for r in _hub_rings:
		(r.material_override as ShaderMaterial).set_shader_parameter("progress", _hub_t / SWAP_TIME)
	hub_progress.emit(_hub_t / SWAP_TIME)


# --- juice --------------------------------------------------------------------

func _float_text(pos: Vector3, text: String, col: Color) -> void:
	var l := Label3D.new()
	l.text = text
	l.font = load("res://assets/fonts/Fredoka.ttf")
	l.font_size = 72
	l.pixel_size = 0.012
	l.outline_size = 24
	l.modulate = col
	l.outline_modulate = Color("3a2a22")
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.render_priority = 5
	l.position = pos
	l.scale = Vector3.ONE * 0.2
	add_child(l)
	var tw := l.create_tween()
	tw.tween_property(l, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "position:y", pos.y + 3.0, 1.4).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "modulate:a", 0.0, 0.35)
	tw.parallel().tween_property(l, "outline_modulate:a", 0.0, 0.35)
	tw.tween_callback(l.queue_free)


func _star_burst(pos: Vector3, stars: int) -> void:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.amount = 10 + stars * 8
	p.lifetime = 1.1
	p.explosiveness = 0.95
	p.direction = Vector3.UP
	p.spread = 70.0
	p.initial_velocity_min = 5.0
	p.initial_velocity_max = 9.0
	p.gravity = Vector3(0, -14, 0)
	var q := QuadMesh.new()
	q.size = Vector2(0.45, 0.45)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var star := Tex.icon("star")
	if star:
		m.albedo_texture = star
	else:
		m.albedo_texture = Tex.circle(32, Color.WHITE)
	q.material = m
	p.mesh = q
	var g := Gradient.new()
	g.set_color(0, Color("ffd23d"))
	g.set_color(1, Color("7c4ddb", 0.0))
	p.color_ramp = g
	p.position = pos + Vector3(0, 1.0, 0)
	add_child(p)
	p.emitting = true
	get_tree().create_timer(1.6).timeout.connect(p.queue_free)


## A little 3D food model hops in an arc from `from` to a (moving) node.
func _food_hop(food: String, from: Vector3, to_node: Node3D, to_off: Vector3) -> void:
	var m := ModelLib.instantiate("food_" + food)
	m.scale = Vector3.ONE * 1.4
	add_child(m)
	m.global_position = from
	var tw := m.create_tween()
	tw.tween_method(func(t: float):
		if not is_instance_valid(to_node):
			return
		var to := to_node.global_position + to_off
		var p := from.lerp(to, t)
		p.y += sin(t * PI) * 3.0
		m.global_position = p
		m.rotation.y = t * TAU
		m.scale = Vector3.ONE * lerpf(1.4, 0.6, t * t), 0.0, 1.0, 0.5)
	tw.tween_callback(m.queue_free)


func _confetti(pos: Vector3, amount: int) -> void:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.amount = amount
	p.lifetime = 1.8
	p.explosiveness = 0.95
	p.direction = Vector3.UP
	p.spread = 50.0
	p.initial_velocity_min = 6.0
	p.initial_velocity_max = 11.0
	p.gravity = Vector3(0, -9, 0)
	p.damping_min = 2.0
	p.damping_max = 4.0
	p.angular_velocity_min = -360.0
	p.angular_velocity_max = 360.0
	p.angle_max = 360.0
	var q := QuadMesh.new()
	q.size = Vector2(0.28, 0.16)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	q.material = m
	p.mesh = q
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.25, 0.5, 0.75, 1.0])
	g.colors = PackedColorArray([Brand.ACCENT, Color("ff5c8a"), Color("27c4b4"), Color("ffc23d"), Color("8b6cff")])
	p.color_initial_ramp = g
	p.position = pos + Vector3(0, 1.2, 0)
	add_child(p)
	p.emitting = true
	get_tree().create_timer(2.2).timeout.connect(p.queue_free)


## Where should the player go next for this order (for arrows/minimap).
static func target_of(o: Order) -> Vector3:
	if o.state == S.CARRIED:
		return o.address["zone"]
	return o.restaurant["zone"]

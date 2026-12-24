class_name Traffic
extends Node3D
## Cars, cyclists and trams. Cars and bikes wander a lane graph built from the
## street grid (right-hand traffic); trams shuttle along the tram street.

const CAR_COUNT := 11
const BIKE_COUNT := 26
const TRAM_INTERVAL := Vector2(14.0, 24.0)

class Agent:
	var body: VehicleBody
	var kind := "car"
	var cell := Vector2i.ZERO
	var dir := Vector2i(0, -1)
	var next_dir := Vector2i(0, -1)
	var p0 := Vector3.ZERO
	var p1 := Vector3.ZERO
	var p2 := Vector3.ZERO
	var seg_len := 1.0
	var s := 0.0
	var speed := 0.0
	var max_speed := 6.0
	var lane := 1.2
	var width := 1.8
	var length := 3.6
	var wait := 0.0
	var ignore := 0.0
	var honk_cd := 0.0
	var stop_cd := 0.0
	var anim := 0.0
	var wheels: Array[Node3D] = []
	var legs: Array[Node3D] = []
	var pos := Vector3.ZERO
	var fwd := Vector3.FORWARD
	var alive := true


var main: Node
var map: CityMap
var bridge: Node
var player: Scooter
var agents: Array[Agent] = []
var rng := RandomNumberGenerator.new()
var _tram_timer := [3.0, 9.0]
var tram_row := -1
var tram_stop_x := -1.0


func setup(m: Node) -> void:
	main = m
	map = m.builder.map
	player = m.scooter
	if m.builder.tram_stops.size() > 0:
		tram_stop_x = m.builder.tram_stops[0].x


func _ready() -> void:
	rng.seed = 99
	bridge = main.systems.get("Drawbridge")
	for y in map.height:
		if map.at(Vector2i(0, y)) == "t":
			tram_row = y
	var roads := map.cells_where(func(c): return map.at(c) == ".")
	roads.shuffle()
	var used := {}
	var player_cell := map.cell_of(player.global_position)
	var n_car := 0
	var n_bike := 0
	for c in roads:
		if used.has(c) or (c - player_cell).length() < 3:
			continue
		if n_car < roundi(CAR_COUNT * float(Career.rule("traffic"))):
			_spawn("car", c)
			n_car += 1
		elif n_bike < roundi(BIKE_COUNT * float(Career.rule("traffic"))):
			_spawn("bike", c)
			n_bike += 1
		else:
			break
		used[c] = true


# --- spawning ---------------------------------------------------------------

func _make_body(kind: String) -> VehicleBody:
	var b := VehicleBody.new()
	b.kind = kind
	b.collision_layer = 4
	b.collision_mask = 0
	b.sync_to_physics = false
	var model_name := "cyclist"
	var tints := {}
	match kind:
		"car":
			model_name = "car_van" if rng.randf() < 0.3 else "car_hatch"
			tints = {"tint": Data.pick(Data.CARS, rng)}
			# City-specific traffic: [model, weight, fixed colours]
			var opts: Array = Cities.current().get("cars", [])
			if not opts.is_empty():
				var r := rng.randf()
				for o in opts:
					r -= float(o[1])
					if r <= 0.0 or o == opts[opts.size() - 1]:
						if ModelLib.has_model(o[0]):
							model_name = o[0]
							if not (o[2] as Array).is_empty():
								tints = {"tint": Data.pick(o[2], rng)}
						break
		"bike":
			tints = {"tint": Data.pick(Data.SHIRTS, rng), "tint2": Data.pick(Data.BIKES, rng),
				"skin": Data.pick(Data.SKINS, rng), "hair": Data.pick(Data.HAIRS, rng)}
		"tram":
			model_name = "tram"
	var vis := ModelLib.instantiate(model_name, tints)
	# Toy-scale: actors are chunkier than the houses, GoGo-Town style.
	var k := {"car": 1.12, "bike": 1.3, "tram": 1.0}.get(kind, 1.0) as float
	vis.scale = Vector3.ONE * k
	Mats.tune_instance(vis, 160.0 if kind == "tram" else 90.0, ["Body", "Frame", "Rider"])
	b.add_child(vis)
	b.visual = vis
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	match kind:
		"car":
			var L := 9.6 if model_name.begins_with("bus") else (4.4 if model_name != "car_van" else 5.3)
			box.size = Vector3(2.0 if L < 9.0 else 2.6, 1.8 if L < 9.0 else 4.6, L)
			b.set_meta("len", L)
		"bike":
			box.size = Vector3(0.75, 2.0, 2.2)
		"tram":
			box.size = Vector3(2.5, 3.2, 14.0)
	cs.shape = box
	cs.position.y = box.size.y * 0.5
	b.add_child(cs)
	add_child(b)
	return b


func _spawn(kind: String, c: Vector2i) -> Agent:
	var a := Agent.new()
	a.kind = kind
	a.body = _make_body(kind)
	match kind:
		"car":
			a.max_speed = rng.randf_range(7.0, 9.5)
			a.lane = 2.0
			a.width = 1.8
			a.length = float(a.body.get_meta("len", 4.4))
			if a.length > 9.0:
				a.width = 2.4
				a.max_speed = 5.0
			for w in ["Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"]:
				var n := ModelLib.part(a.body.visual, w)
				if n: a.wheels.append(n)
		"bike":
			a.max_speed = rng.randf_range(4.5, 6.5)
			a.lane = 3.1
			a.width = 0.6
			a.length = 1.8
			for w in ["WheelFront", "WheelRear"]:
				var n := ModelLib.part(a.body.visual, w)
				if n: a.wheels.append(n)
			for l in ["LegL", "LegR"]:
				var n := ModelLib.part(a.body.visual, l)
				if n: a.legs.append(n)
	a.cell = c
	var opts := _options(a, c, Vector2i.ZERO)
	a.dir = opts[rng.randi() % opts.size()] if not opts.is_empty() else Vector2i(0, -1)
	a.next_dir = _choose_next(a, c, a.dir)
	# start mid-cell: entry point of the cell
	_begin_segment(a)
	a.s = a.seg_len * 0.5
	a.speed = a.max_speed * 0.5
	agents.append(a)
	_place(a)
	return a


func _spawn_tram(eastbound: bool) -> void:
	if tram_row < 0:
		return
	var a := Agent.new()
	a.kind = "tram"
	a.body = _make_body("tram")
	a.max_speed = 7.0
	a.width = 2.5
	a.length = 14.0
	var zc := map.center(Vector2i(0, tram_row)).z
	var w := map.size_m().x
	if eastbound:
		a.p0 = Vector3(-25, 0, zc + CityBuilder.TRAM_TRACK)
		a.p2 = Vector3(w + 25, 0, zc + CityBuilder.TRAM_TRACK)
	else:
		a.p0 = Vector3(w + 25, 0, zc - CityBuilder.TRAM_TRACK)
		a.p2 = Vector3(-25, 0, zc - CityBuilder.TRAM_TRACK)
	a.p1 = (a.p0 + a.p2) * 0.5
	a.seg_len = a.p0.distance_to(a.p2)
	a.speed = a.max_speed
	agents.append(a)
	_place(a)


# --- lane graph -------------------------------------------------------------

func _passable(a: Agent, from: Vector2i, to: Vector2i, d: Vector2i) -> bool:
	if not map.is_road(to):
		return false
	var ch := map.at(to)
	if ch == "t" and d.y == 0:
		return false  # only cross the tram street
	if map.at(from) == "t" and d.y == 0:
		return false
	if ch == "D" and bridge and not bridge.passable:
		return false
	if to.x <= 0 or to.x >= map.width - 1:
		return false
	return true


func _options(a: Agent, c: Vector2i, came: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for d: Vector2i in CityMap.DIRS:
		if came != Vector2i.ZERO and d == -came:
			continue
		if _passable(a, c, c + d, d):
			out.append(d)
	return out


func _choose_next(a: Agent, c: Vector2i, came: Vector2i) -> Vector2i:
	var opts := _options(a, c, came)
	if opts.is_empty():
		return -came
	if came in opts and rng.randf() < 0.55:
		return came
	return opts[rng.randi() % opts.size()]


static func _right(d: Vector2i) -> Vector3:
	return Vector3(-d.y, 0, d.x)


func _begin_segment(a: Agent) -> void:
	var center := map.center(a.cell)
	var d := CityMap.dir_vec(a.dir)
	var nd := CityMap.dir_vec(a.next_dir)
	var h := map.half(a.cell, a.dir)
	a.p0 = center - d * map.half(a.cell, -a.dir) + _right(a.dir) * a.lane
	a.p2 = center + nd * map.half(a.cell, a.next_dir) + _right(a.next_dir) * a.lane
	if a.next_dir == a.dir:
		a.p1 = (a.p0 + a.p2) * 0.5
	elif a.next_dir == -a.dir:
		a.p1 = center + d * h * 0.6
	else:
		a.p1 = center + _right(a.dir) * a.lane + _right(a.next_dir) * a.lane
		# right turns are tight, left turns are wide: both via the lane crossing
	a.seg_len = _bezier_len(a.p0, a.p1, a.p2)
	a.s = 0.0


static func _bezier(p0: Vector3, p1: Vector3, p2: Vector3, t: float) -> Vector3:
	var u := 1.0 - t
	return p0 * u * u + p1 * 2.0 * u * t + p2 * t * t


static func _bezier_len(p0: Vector3, p1: Vector3, p2: Vector3) -> float:
	var l := 0.0
	var prev := p0
	for i in range(1, 9):
		var p := _bezier(p0, p1, p2, i / 8.0)
		l += prev.distance_to(p)
		prev = p
	return maxf(l, 0.01)


# --- update -----------------------------------------------------------------

func _physics_process(delta: float) -> void:
	for i in 2:
		_tram_timer[i] -= delta
		if _tram_timer[i] <= 0.0:
			_tram_timer[i] = rng.randf_range(TRAM_INTERVAL.x, TRAM_INTERVAL.y) * 2.0
			_spawn_tram(i == 0)
	for a in agents:
		_update_agent(a, delta)
	for i in range(agents.size() - 1, -1, -1):
		if not agents[i].alive:
			agents[i].body.queue_free()
			agents.remove_at(i)


func _target_speed(a: Agent, delta: float) -> float:
	var target := a.max_speed
	var look := 3.0 + a.speed * 1.2 + a.length * 0.5
	var right := Vector3(-a.fwd.z, 0, a.fwd.x)
	var blocked_by_player := false
	# Other agents
	if a.ignore <= 0.0:
		for o in agents:
			if o == a:
				continue
			var rel := o.pos - a.pos
			var ahead := rel.dot(a.fwd)
			if ahead <= 0.0 or ahead > look + o.length * 0.5:
				continue
			if absf(rel.dot(right)) > (a.width + o.width) * 0.5 + 0.2:
				continue
			# ignore agents coming straight at us in their own lane
			if o.fwd.dot(a.fwd) < -0.7 and absf(rel.dot(right)) > 0.8:
				continue
			var gap := ahead - (a.length + o.length) * 0.5
			target = minf(target, maxf(gap - 1.2, 0.0) * 1.2)
	# Player
	var relp := player.global_position - a.pos
	var aheadp := relp.dot(a.fwd)
	if aheadp > 0.0 and aheadp < look + 1.0 and absf(relp.dot(right)) < a.width * 0.5 + 0.9:
		var gap := aheadp - a.length * 0.5 - 1.0
		var t := maxf(gap - 0.8, 0.0) * 1.3
		if t < target:
			target = t
			blocked_by_player = t < 0.5
	# Raised drawbridge ahead
	if bridge and not bridge.passable and a.kind != "tram":
		var nc := a.cell + a.next_dir
		if map.at(nc) == "D" and map.at(a.cell) != "D":
			var to_exit := a.seg_len - a.s
			target = minf(target, maxf(to_exit - 1.5, 0.0))
	# Tram stop: approach, dwell, then cooldown so we don't stop again.
	if a.kind == "tram" and tram_stop_x > 0.0:
		var dx := (tram_stop_x - a.pos.x) * signf(a.fwd.x)
		if a.stop_cd > 0.0:
			a.stop_cd = maxf(a.stop_cd - delta, 0.0)
		elif a.stop_cd < 0.0:
			target = 0.0
			a.stop_cd -= delta
			if a.stop_cd < -4.0:
				a.stop_cd = 20.0
				Audio.play_at("tram_ding_ding", a.pos, -2.0)
		elif dx > 0.0 and dx < 14.0:
			target = minf(target, maxf(dx - 0.3, 0.0) * 0.8 + 0.2)
			if dx < 0.6:
				a.stop_cd = -0.001
	if target < 0.3:
		a.wait += delta
		if blocked_by_player and a.wait > 1.0 and a.honk_cd <= 0.0:
			a.honk_cd = 3.5
			var snd: String = {"car": "car_horn", "bike": "bike_bell", "tram": "tram_bell"}[a.kind]
			Audio.play_at(snd, a.pos, 0.0, rng.randf_range(0.95, 1.08))
		if a.wait > 4.0 and not blocked_by_player and a.kind != "tram":
			a.ignore = 1.5
			a.wait = 0.0
	else:
		a.wait = 0.0
	return target


func _update_agent(a: Agent, delta: float) -> void:
	a.ignore -= delta
	a.honk_cd -= delta
	var target := _target_speed(a, delta)
	var acc := 4.0 if target > a.speed else 9.0
	a.speed = move_toward(a.speed, target, acc * delta)
	a.s += a.speed * delta
	if a.kind == "tram":
		if a.s >= a.seg_len:
			a.alive = false
			return
	else:
		while a.s >= a.seg_len:
			var over := a.s - a.seg_len
			a.cell += a.next_dir
			a.dir = a.next_dir
			a.next_dir = _choose_next(a, a.cell, a.dir)
			_begin_segment(a)
			a.s = over
	_place(a)
	# Animate
	a.anim += a.speed * delta
	for w in a.wheels:
		w.rotation.x = -a.anim / 0.33
	for i in a.legs.size():
		a.legs[i].rotation.x = sin(a.anim * 2.2 + i * PI) * 0.6


func _place(a: Agent) -> void:
	var t := clampf(a.s / a.seg_len, 0.0, 1.0)
	var p := _bezier(a.p0, a.p1, a.p2, t)
	var p_ahead := _bezier(a.p0, a.p1, a.p2, minf(t + 0.05, 1.0))
	var tangent := p_ahead - p
	if t >= 0.99:
		tangent = a.p2 - _bezier(a.p0, a.p1, a.p2, 0.95)
	if tangent.length() > 0.001:
		a.fwd = tangent.normalized()
	a.pos = p
	var yaw := atan2(-a.fwd.x, -a.fwd.z)
	var lean := 0.0
	if a.kind == "bike":
		lean = sin(a.anim * 1.1) * 0.03
	a.body.global_transform = Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.FORWARD, lean), p)


## For the minimap.
func positions() -> Array:
	var out := []
	for a in agents:
		out.append([a.pos, a.kind])
	return out

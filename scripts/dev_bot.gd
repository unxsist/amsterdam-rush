class_name DevBot
extends Node
## Debug autopilot (run with `-- --play --bot`): pathfinds over the street
## grid and does deliveries, to soak-test the gameplay loop.

var main: Node
var scooter: Scooter
var map: CityMap
var path: Array[Vector3] = []
var _repath := 0.0
var _stuck := 0.0
var _last_pos := Vector3.ZERO
var _reverse := 0.0
# soak stats, printed every 30 s of game time
var _bumps := 0
var _hard_bumps := 0
var _delivered := 0
var _stat_t := 0.0


func _ready() -> void:
	scooter = main.scooter
	map = main.builder.map
	scooter.bumped.connect(func(impact: float):
		_bumps += 1
		if impact > 7.0: _hard_bumps += 1)
	var orders = main.systems.get("Orders")
	if orders:
		orders.delivered.connect(func(_o, _r): _delivered += 1)


func _target() -> Vector3:
	var obj = main.systems.get("Objective")
	if obj and obj.has_target():
		return obj.current["target"]
	var orders = main.systems.get("Orders")
	if scooter.battery < 25.0 and orders:
		var best := Vector3.ZERO
		var bd := 1e9
		for h in orders.hubs:
			var d: float = (h["zone"] as Vector3).distance_to(scooter.global_position)
			if d < bd:
				bd = d
				best = h["zone"]
		return best
	if orders:
		if not orders.carried.is_empty() and (orders.carried.size() >= Game.box_slots or orders.offers.is_empty()):
			return orders.carried[0].address["zone"]
		var best := Vector3.INF
		var bd := 1e9
		for o in orders.offers:
			var d: float = (o.restaurant["zone"] as Vector3).distance_to(scooter.global_position)
			if d < bd:
				bd = d
				best = o.restaurant["zone"]
		if best != Vector3.INF:
			return best
		if not orders.carried.is_empty():
			return orders.carried[0].address["zone"]
	return map.center(Vector2i(18, 11))


func _bfs(from: Vector2i, to: Vector2i) -> Array[Vector3]:
	var bridge = main.systems.get("Drawbridge")
	var prev := {from: from}
	var q: Array[Vector2i] = [from]
	while not q.is_empty():
		var c: Vector2i = q.pop_front()
		if c == to:
			break
		for d: Vector2i in CityMap.DIRS:
			var n := c + d
			if prev.has(n) or not map.is_drivable(n):
				continue
			if bridge and map.at(n) == "D" and not bridge.passable:
				continue
			prev[n] = c
			q.append(n)
	var out: Array[Vector3] = []
	if not prev.has(to):
		return out
	var c := to
	while c != from:
		out.push_front(map.center(c))
		c = prev[c]
	return out


func _physics_process(delta: float) -> void:
	if Game.state != Game.State.PLAYING:
		return
	_stat_t += delta
	if _stat_t >= 30.0:
		_stat_t = 0.0
		print("[bot] 30s: bumps %d (hard %d), delivered %d total" % [_bumps, _hard_bumps, _delivered])
		_bumps = 0
		_hard_bumps = 0
	var target := _target()
	_repath -= delta
	if _repath <= 0.0 or path.is_empty():
		_repath = 1.0
		path = _bfs(map.cell_of(scooter.global_position), map.cell_of(target))
		if not path.is_empty():
			path[path.size() - 1] = target
		else:
			path = [target]
	while path.size() > 1 and scooter.global_position.distance_to(path[0]) < 5.0:
		path.pop_front()
	var goal: Vector3 = path[0]
	# Keep right (Dutch traffic) so oncoming cars don't deadlock with us.
	if path.size() > 1:
		var dir := (path[1] - path[0]).normalized()
		goal += Vector3(-dir.z, 0, dir.x) * 2.0
	var to := goal - scooter.global_position
	to.y = 0
	var ang := wrapf(atan2(-to.x, -to.z) - scooter.heading, -PI, PI)
	# stuck detection -> reverse a bit
	if scooter.global_position.distance_to(_last_pos) < 0.05 * 60.0 * delta and scooter.touch_gas:
		_stuck += delta
	else:
		_stuck = 0.0
	_last_pos = scooter.global_position
	if _stuck > 0.8:
		_reverse = 0.9
		_stuck = 0.0
		print("[bot] stuck at cell ", map.cell_of(scooter.global_position), " pos ", scooter.global_position.snapped(Vector3.ONE * 0.1), " goal ", goal.snapped(Vector3.ONE * 0.1))
	if _reverse > 0.0:
		_reverse -= delta
		scooter.touch_gas = false
		scooter.touch_brake = true
		scooter.touch_left = ang < 0.0
		scooter.touch_right = ang > 0.0
		return
	scooter.touch_brake = false
	scooter.touch_left = ang > 0.12
	scooter.touch_right = ang < -0.12
	var near_goal := path.size() == 1 and to.length() < 10.0
	scooter.touch_gas = absf(ang) < 1.2 and not (near_goal and absf(scooter.speed) > 6.0)
	if near_goal and absf(scooter.speed) > 6.5:
		scooter.touch_brake = true

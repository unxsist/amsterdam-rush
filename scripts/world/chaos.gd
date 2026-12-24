class_name Chaos
extends Node3D
## Street chaos events that keep shifts lively (GoGo-Town energy):
## flash orders, a market cart spilling oranges across the street,
## pigeon panics and tip frenzies. Unlocks from career level 2.

var main: Node
var map: CityMap
var rng := RandomNumberGenerator.new()
var _t := 25.0
var _balls: Array[Dictionary] = []   # rolling oranges: {node, vel}
var _ball_mesh: SphereMesh
var _ball_mat: Material


func setup(m: Node) -> void:
	main = m
	map = m.builder.map


func _ready() -> void:
	rng.randomize()
	_ball_mesh = SphereMesh.new()
	_ball_mesh.radius = 0.32
	_ball_mesh.height = 0.64
	_ball_mesh.radial_segments = 12
	_ball_mesh.rings = 6
	_ball_mat = Mats.get_mat("plain", Color("ff9a1f"))
	if Game._arg_value("--chaos") != "":
		_t = 2.0


func _process(delta: float) -> void:
	_update_balls(delta)
	if Game.state != Game.State.PLAYING:
		return
	if Career.level() < 2 and Game._arg_value("--chaos") == "":
		return
	_t -= delta
	if _t <= 0.0:
		_t = rng.randf_range(28.0, 45.0) * (0.85 if Game.is_rush() else 1.0)
		var forced := Game._arg_value("--chaos")
		var ev: String = forced if forced != "" else ["flash", "oranges", "pigeons", "frenzy", "flash", "oranges"][rng.randi() % 6]
		match ev:
			"flash": _flash()
			"oranges": _oranges()
			"pigeons": _pigeons()
			"frenzy": _frenzy()


func _flash() -> void:
	var orders = main.systems.get("Orders")
	if orders == null:
		return
	orders.spawn_flash()
	Audio.play("rush_start", -2.0)
	Game.banner.emit("Flash order!", "28 seconds, double tips. GO!", Color("ff5c5c"))
	Fx.shake(0.15)


func _frenzy() -> void:
	Game.tip_frenzy = 25.0
	Audio.play("coin_burst", -2.0)
	Game.banner.emit("Tip frenzy!", "+50% tips for 25 seconds", Color("ffb92e"))


func _pigeons() -> void:
	var life = main.systems.get("Life")
	if life and life.has_method("panic"):
		life.panic()
	Audio.play("pigeon_flutter", 0.0)
	Audio.play("crowd_gasp", -6.0)
	Game.banner.emit("Pigeon panic!", "Feathers everywhere!", Color("8b93a3"))


## A market cart tips over: oranges roll down the street ahead of you.
func _oranges() -> void:
	var sc: Scooter = main.scooter
	var ahead := sc.global_position + sc.forward() * 26.0
	var c := map.cell_of(ahead)
	if not map.is_road(c):
		c = map.cell_of(sc.global_position)
	var origin := map.center(c)
	# roll across the street, perpendicular-ish to the player's heading
	var side := Vector3(-sc.forward().z, 0, sc.forward().x)
	for i in 22:
		var mi := MeshInstance3D.new()
		mi.mesh = _ball_mesh
		mi.material_override = _ball_mat
		add_child(mi)
		mi.global_position = origin + side * -6.0 + Vector3(rng.randf_range(-2, 2), 0.32 + rng.randf_range(0, 2.5), rng.randf_range(-2, 2))
		var v := side * rng.randf_range(4.0, 8.0) + Vector3(rng.randf_range(-1.5, 1.5), rng.randf_range(0, 3), rng.randf_range(-1.5, 1.5))
		_balls.append({"node": mi, "vel": v, "life": rng.randf_range(10.0, 14.0)})
	Fx.comic(origin + Vector3(0, 3, 0), "OOPS!", Color("ff9a1f"))
	Audio.play_at("crowd_gasp", origin, -2.0)
	Game.banner.emit("Oranges everywhere!", "Watch your wheels", Color("ff9a1f"))


func _update_balls(delta: float) -> void:
	if _balls.is_empty():
		return
	var sc: Scooter = main.scooter
	for i in range(_balls.size() - 1, -1, -1):
		var b: Dictionary = _balls[i]
		var n: MeshInstance3D = b["node"]
		var v: Vector3 = b["vel"]
		b["life"] -= delta
		v.y -= 18.0 * delta
		var p := n.global_position + v * delta
		if p.y < 0.32:
			p.y = 0.32
			v.y = absf(v.y) * 0.45 if absf(v.y) > 1.0 else 0.0
			v.x *= 1.0 - 0.6 * delta
			v.z *= 1.0 - 0.6 * delta
		# bounce off buildings
		if map.is_building(map.cell_of(p)):
			v.x = -v.x * 0.6
			v.z = -v.z * 0.6
			p = n.global_position
		# scooter smacks oranges away
		var d := (p - sc.global_position) * Vector3(1, 0, 1)
		if d.length() < 1.1 and absf(sc.speed) > 2.0:
			v = d.normalized() * (absf(sc.speed) * 0.9 + 3.0) + Vector3(0, 5.0, 0)
			sc.speed *= 0.93
			if rng.randf() < 0.5:
				Audio.play_at("cartoon_boing", p, -8.0, rng.randf_range(1.1, 1.5))
		n.global_position = p
		n.rotate_x(v.z * delta * 2.0)
		n.rotate_z(-v.x * delta * 2.0)
		b["vel"] = v
		if b["life"] <= 0.0:
			var tw := n.create_tween()
			tw.tween_property(n, "scale", Vector3.ONE * 0.01, 0.3)
			tw.tween_callback(n.queue_free)
			_balls.remove_at(i)

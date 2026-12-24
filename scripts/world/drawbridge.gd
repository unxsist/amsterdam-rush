class_name Drawbridge
extends Node3D
## The skinny white drawbridge. Every few minutes: bells, barriers drop,
## leaves lift, a tall sailing barge passes, everything goes back down.

signal state_changed(open_for_traffic: bool)

enum Phase { DOWN, WARNING, BARRIERS, RAISING, UP, LOWERING, BARRIERS_UP }

const OPEN_ANGLE := deg_to_rad(72.0)
const CYCLE_MIN := 110.0
const CYCLE_MAX := 160.0
const BARGE_SPEED := 4.5

var main: Node
var map: CityMap
var cells: Array[Vector2i] = []
var phase: int = Phase.DOWN
var timer := 40.0
var leaves: Array[Node3D] = []
var arms: Array[Node3D] = []
var blocker: StaticBody3D
var barge: Node3D
var bridge_x := 0.0
var canal_z := 0.0
var _bell: AudioStreamPlayer3D
var _lights: Array[MeshInstance3D] = []
var _flash_t := 0.0
var passable := true


func setup(m: Node) -> void:
	main = m
	map = m.builder.map
	cells = m.builder.drawbridge_cells


func _ready() -> void:
	if cells.is_empty():
		return
	cells.sort_custom(func(a, b): return a.y < b.y)
	var north: Vector2i = cells[0]
	var south: Vector2i = cells[cells.size() - 1]
	var hinge_n := map.origin(north) + Vector3(map.size(north).x * 0.5, 0, 0)
	var hinge_s := map.origin(south) + Vector3(map.size(south).x * 0.5, 0, map.size(south).y)
	bridge_x = hinge_n.x
	canal_z = (hinge_n.z + hinge_s.z) * 0.5
	# Leaves: model extends toward its +Y(blender)= -Z(godot) from the hinge.
	# The models are built for 8 m cells: stretch them to the cell size.
	var k := map.size(north).x / CityMap.CELL
	for spec in [[hinge_n, PI], [hinge_s, 0.0]]:
		var pivot := Node3D.new()
		pivot.position = spec[0]
		pivot.rotation.y = spec[1]
		pivot.scale = Vector3(k, 1, map.size(north).y / CityMap.CELL)
		add_child(pivot)
		var leaf := ModelLib.instantiate("drawbridge_leaf", {}, false)
		pivot.add_child(leaf)
		leaves.append(pivot)
		var frame := ModelLib.instantiate("drawbridge_frame", {}, true)
		frame.position = spec[0]
		frame.rotation.y = spec[1]
		frame.scale = Vector3(k, 1, 1)
		add_child(frame)
		_add_light(spec[0] + Vector3(-3.6 * k, 0, 0))
		_add_light(spec[0] + Vector3(3.6 * k, 0, 0))
	# Barriers on the quays, one per approach, on the right-hand side.
	var edge := map.half(north + Vector2i(0, -1), Vector2i(0, 1)) - 1.4
	for spec in [[map.center(north + Vector2i(0, -1)) + Vector3(-3.0 * k, 0, edge), -PI * 0.5],
			[map.center(south + Vector2i(0, 1)) + Vector3(3.0 * k, 0, -edge), PI * 0.5]]:
		var post := ModelLib.instantiate("barrier_post", {}, false)
		post.position = spec[0]
		add_child(post)
		var arm_pivot := Node3D.new()
		arm_pivot.position = spec[0] + Vector3(0, 1.0, 0)
		arm_pivot.rotation.y = spec[1]
		add_child(arm_pivot)
		var arm := ModelLib.instantiate("barrier_arm", {}, false)
		arm_pivot.add_child(arm)
		arm_pivot.rotation.x = deg_to_rad(80)
		arms.append(arm_pivot)
	# Collision that blocks the bridge while it's not passable.
	blocker = StaticBody3D.new()
	blocker.collision_layer = 1
	for c in [north + Vector2i(0, -1), south + Vector2i(0, 1)]:
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(map.size(c).x, 4, 0.6)
		cs.shape = box
		var z_off := edge if c.y < north.y else -edge
		cs.position = map.center(c) + Vector3(0, 2, z_off)
		blocker.add_child(cs)
	add_child(blocker)
	_set_blocking(false)
	_bell = Audio.make_loop("bridge_bell_loop", self, true) as AudioStreamPlayer3D
	if _bell:
		_bell.position = Vector3(bridge_x, 2, canal_z)
		_bell.stop()
		_bell.unit_size = 20.0
	timer = 2.0 if Game.has_arg("--bridge") else 35.0


func _add_light(p: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = 0.22
	s.height = 0.44
	mi.mesh = s
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("ff3b3b")
	m.emission_enabled = true
	m.emission = Color("ff2a2a")
	m.emission_energy_multiplier = 0.0
	mi.material_override = m
	mi.position = p + Vector3(0, 2.2, 0)
	add_child(mi)
	_lights.append(mi)


func _set_blocking(on: bool) -> void:
	for c in blocker.get_children():
		(c as CollisionShape3D).disabled = not on
	if passable == (not on):
		return
	passable = not on
	state_changed.emit(passable)


func is_cell_blocked(c: Vector2i) -> bool:
	return not passable and c in cells


func _process(delta: float) -> void:
	if cells.is_empty() or Game.state == Game.State.TITLE:
		return
	timer -= delta
	match phase:
		Phase.DOWN:
			if timer <= 0.0 and not Career.enabled("bridge") and not Game.has_arg("--bridge"):
				timer = 10.0
			elif timer <= 0.0:
				_spawn_barge()
				_go(Phase.WARNING, 0.0)
		Phase.WARNING:
			if barge.position.x > bridge_x - 70.0:
				Game.banner.emit("Bridge going up!", "Barge coming through — find another way", Color("ff5c5c"))
				var hud = get_tree().current_scene.systems.get("HUD") if get_tree().current_scene.get("systems") != null else null
				if hud and hud.coach:
					hud.coach.event_tip("bridge")
				Audio.play("boat_horn", -2.0)
				if _bell:
					_bell.play()
				_go(Phase.BARRIERS, 3.0)
		Phase.BARRIERS:
			_tween_arms(0.0, delta)
			if timer <= 0.0:
				_set_blocking(true)
				Audio.play_at("bridge_creak", Vector3(bridge_x, 1, canal_z))
				_go(Phase.RAISING, 4.0)
		Phase.RAISING:
			_set_leaves(1.0 - timer / 4.0)
			if timer <= 0.0:
				_go(Phase.UP, 0.0)
		Phase.UP:
			_set_leaves(1.0)
			if barge.position.x > bridge_x + 22.0:
				Audio.play_at("bridge_creak", Vector3(bridge_x, 1, canal_z))
				_go(Phase.LOWERING, 4.0)
		Phase.LOWERING:
			_set_leaves(timer / 4.0)
			if timer <= 0.0:
				_go(Phase.BARRIERS_UP, 2.0)
		Phase.BARRIERS_UP:
			_tween_arms(deg_to_rad(80), delta)
			if timer <= 0.0:
				_set_blocking(false)
				if _bell:
					_bell.stop()
				Game.banner.emit("Bridge is down", "Traffic flows again", Color("27c4b4"))
				_go(Phase.DOWN, randf_range(CYCLE_MIN, CYCLE_MAX))
	_update_barge(delta)
	_flash_t += delta
	var flashing := phase != Phase.DOWN
	for i in _lights.size():
		var m := _lights[i].material_override as StandardMaterial3D
		var on := flashing and (int(_flash_t * 2.5) + i) % 2 == 0
		m.emission_energy_multiplier = 4.0 if on else 0.0


func _go(p: int, t: float) -> void:
	phase = p
	timer = t


func _set_leaves(f: float) -> void:
	var a := OPEN_ANGLE * smoothstep(0.0, 1.0, clampf(f, 0.0, 1.0))
	for leaf in leaves:
		leaf.rotation.x = a


func _tween_arms(target: float, delta: float) -> void:
	for arm in arms:
		arm.rotation.x = move_toward(arm.rotation.x, target, delta * 1.2)


func _spawn_barge() -> void:
	if barge == null:
		barge = ModelLib.instantiate("sail_barge", {}, false)
		add_child(barge)
	barge.position = Vector3(-30.0, CityBuilder.WATER_Y, canal_z + 1.0)
	barge.rotation.y = -PI * 0.5   # bow (-Z) pointing +X
	barge.visible = true


func _update_barge(delta: float) -> void:
	if barge == null or not barge.visible:
		return
	var speed := BARGE_SPEED
	# Wait in front of the bridge if it's not fully up yet.
	if phase in [Phase.WARNING, Phase.BARRIERS, Phase.RAISING] and barge.position.x > bridge_x - 26.0:
		speed = 0.0
	barge.position.x += speed * delta
	barge.position.y = CityBuilder.WATER_Y + sin(Time.get_ticks_msec() * 0.0015) * 0.06
	barge.rotation.z = sin(Time.get_ticks_msec() * 0.0011) * 0.02
	if barge.position.x > map.size_m().x + 30.0:
		barge.visible = false


## Fraction of the next bridge event cycle, for UI (0 = soon).
func status_text() -> String:
	match phase:
		Phase.DOWN:
			return ""
		Phase.WARNING, Phase.BARRIERS:
			return "Bridge closing"
	return "Bridge up"

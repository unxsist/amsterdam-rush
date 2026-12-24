class_name Boats
extends Node3D
## Low glass-roofed tour boats cruising the canals (pure ambience).

var main: Node
var map: CityMap
var canals: Array[float] = []   # z centre of each canal
var boats: Array[Dictionary] = []
var timer := 4.0
var rng := RandomNumberGenerator.new()


func setup(m: Node) -> void:
	main = m
	map = m.builder.map


func _ready() -> void:
	rng.seed = 3
	var y := 0
	while y < map.height:
		if map.at(Vector2i(1, y)) == "~":
			var y2 := y
			while map.at(Vector2i(1, y2 + 1)) == "~":
				y2 += 1
			canals.append((map.origin(Vector2i(1, y)).z + map.origin(Vector2i(1, y2 + 1)).z) * 0.5)
			y = y2 + 1
		else:
			y += 1


func _process(delta: float) -> void:
	timer -= delta
	if timer <= 0.0 and canals.size() > 0 and boats.size() < 3:
		timer = rng.randf_range(20.0, 40.0)
		_spawn()
	var w := map.size_m().x
	for i in range(boats.size() - 1, -1, -1):
		var b: Dictionary = boats[i]
		var n: Node3D = b["node"]
		n.position.x += b["speed"] * delta
		n.position.y = CityBuilder.WATER_Y + sin(Time.get_ticks_msec() * 0.002 + i) * 0.05
		n.rotation.z = sin(Time.get_ticks_msec() * 0.0013 + i) * 0.015
		if n.position.x < -40.0 or n.position.x > w + 40.0:
			n.queue_free()
			boats.remove_at(i)


func _spawn() -> void:
	var z: float = canals[rng.randi() % canals.size()]
	var east := rng.randf() < 0.5
	var n := ModelLib.instantiate("tour_boat", {})
	add_child(n)
	var w := map.size_m().x
	# keep right: eastbound boats on the south half
	n.position = Vector3(-30.0 if east else w + 30.0, CityBuilder.WATER_Y, z + (2.0 if east else -2.0))
	n.rotation.y = -PI * 0.5 if east else PI * 0.5
	boats.append({"node": n, "speed": 3.2 if east else -3.2})

class_name VehicleBody
extends AnimatableBody3D
## Kinematic body for traffic. Reacts when the player bonks into it.

var kind := "car"
var wobble := 0.0
var visual: Node3D


func on_bumped(_by: Node, impact: float) -> void:
	wobble = clampf(impact * 0.12, 0.3, 1.2)
	var top := global_position + Vector3(0, 3.2 if kind != "tram" else 4.6, 0)
	Fx.comic(top, {"bike": "RING RING!", "tram": "DING DING!"}.get(kind, ["HONK!", "BEEP!", "HEY!"][randi() % 3]), Color("ff5c5c"), 0.8)
	Fx.emote(self, "angry", 3.0 if kind != "tram" else 4.2)
	match kind:
		"bike":
			Audio.play_at("bike_bell", global_position, 0.0, randf_range(0.95, 1.1))
		"tram":
			Audio.play_at("tram_bell", global_position)
		_:
			Audio.play_at("car_horn", global_position, 0.0, randf_range(0.9, 1.15))


func _process(delta: float) -> void:
	if visual == null:
		return
	wobble = move_toward(wobble, 0.0, delta * 1.8)
	var t := Time.get_ticks_msec() * 0.025
	visual.rotation.z = sin(t) * wobble * 0.14
	visual.rotation.x = sin(t * 0.7 + 1.0) * wobble * 0.06
	var base_s: float = visual.get_meta("base_scale", visual.scale.x)
	visual.set_meta("base_scale", base_s)
	visual.scale = Vector3(1.0 - sin(t * 1.3) * wobble * 0.06, 1.0 + sin(t * 1.3) * wobble * 0.1, 1.0) * base_s

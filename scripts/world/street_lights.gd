class_name StreetLights
extends Node3D
## Real lights for lamp posts and shop fronts at dusk and night. The city has
## hundreds of lamps, so a small pool of OmniLights hops to the ones nearest
## the camera; the painted light pools on the ground do the far ones.

const POOL_HIGH := 24
const POOL_LOW := 8

var main: Node
var spots: Array = []         # [pos, radius, colour] from the city builder
var lights: Array[OmniLight3D] = []
var _assigned: Array[int] = []
var _t := 0.0


func setup(m: Node) -> void:
	main = m
	spots = m.builder.light_pools


func _ready() -> void:
	for i in POOL_HIGH:
		var l := OmniLight3D.new()
		l.shadow_enabled = false
		l.omni_attenuation = 1.4
		l.light_specular = 0.8
		l.light_volumetric_fog_energy = 0.6
		l.visible = false
		add_child(l)
		lights.append(l)
		_assigned.append(-1)


func _process(delta: float) -> void:
	# lamps switch on around sunset, full strength at night
	var glow := maxf(Game.night, smoothstep(18.3, 19.8, Game.time_of_day) * 0.75 * (1.0 if Game.time_of_day > 12.0 else 0.0))
	var on := glow > 0.02 and not spots.is_empty()
	_t -= delta
	if on and _t <= 0.0:
		_t = 0.4
		_reassign()
	var count := POOL_HIGH if Game.gfx_quality >= 1 else POOL_LOW
	for i in lights.size():
		var l := lights[i]
		l.visible = on and i < count and _assigned[i] >= 0
		if l.visible:
			var spot: Array = spots[_assigned[i]]
			var shop: bool = (spot[1] as float) > 6.0
			l.light_energy = glow * (2.6 if shop else 2.2)


func _reassign() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var rig = main.get("rig")
	var c: Vector3 = rig.focus if rig else cam.global_position
	var order := range(spots.size())
	order.sort_custom(func(a, b):
		return c.distance_squared_to(spots[a][0]) < c.distance_squared_to(spots[b][0]))
	for i in lights.size():
		if i >= order.size():
			_assigned[i] = -1
			continue
		var idx: int = order[i]
		_assigned[i] = idx
		var spot: Array = spots[idx]
		var shop: bool = (spot[1] as float) > 6.0
		var l := lights[i]
		l.global_position = (spot[0] as Vector3) + Vector3(0, 2.6 if shop else 3.1, 0)
		l.omni_range = 9.0 if shop else 8.0
		l.light_color = (spot[2] as Color).lerp(Color(1.0, 0.78, 0.5), 0.3)

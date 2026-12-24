class_name TitleRide
extends Node
## Title-screen key art: the scooter cruises a loop along the canal while a
## low cinematic camera tracks it from the front. Ends when the shift starts.

const SPEED := 8.5

var main: Node
var scooter: Scooter
var rig: CameraRig
var curve := Curve3D.new()
var _s := 0.0
var _len := 1.0
var active := false


func setup(m: Node) -> void:
	main = m
	scooter = m.scooter
	rig = m.rig


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var map: CityMap = main.builder.map
	# Loop around a block: north street, canal quay, two cross streets.
	var cells := [Vector2i(7, 1), Vector2i(15, 1), Vector2i(15, 4), Vector2i(7, 4)]
	var pts: Array[Vector3] = []
	for c in cells:
		pts.append(map.center(c) + Vector3(0, 0, 1.6 if c.y == 4 else 0.0))
	var r := 4.0
	for i in pts.size():
		var a: Vector3 = pts[i]
		var b: Vector3 = pts[(i + 1) % pts.size()]
		var prev: Vector3 = pts[(i - 1 + pts.size()) % pts.size()]
		var din := (a - prev).normalized()
		var dout := (b - a).normalized()
		curve.add_point(a - din * r, Vector3.ZERO, din * r * 0.55)
		curve.add_point(a + dout * r, -dout * r * 0.55, Vector3.ZERO)
	curve.add_point(curve.get_point_position(0))
	curve.bake_interval = 0.5
	_len = curve.get_baked_length()


func start() -> void:
	active = true
	scooter.cinematic = true
	scooter.collision_layer = 0
	rig.hero_mode = true
	_s = 0.0
	_place(0.0)
	rig.snap_hero()
	var lm: Vector3 = main.builder.landmark_pos
	if lm != Vector3.INF:
		# Panorama: drift slowly around the city's landmark, high enough to
		# stay above trees and roofs.
		rig.hero_mode = false
		rig.orbit_dist = 50.0
		rig.orbit_pitch = 30.0
		rig.orbit_speed = 0.035
		rig.yaw = 0.6
		rig.set_orbit(lm)
		rig.focus = lm


func stop() -> void:
	active = false
	scooter.cinematic = false
	scooter.collision_layer = 2
	rig.hero_mode = false
	rig.orbit_mode = false
	rig.orbit_dist = 62.0
	rig.orbit_pitch = 50.0
	rig.orbit_speed = 0.08


func _place(s: float) -> void:
	var p := curve.sample_baked(fposmod(s, _len))
	var q := curve.sample_baked(fposmod(s + 1.5, _len))
	var d := (q - p)
	scooter.global_position = p
	if d.length() > 0.01:
		scooter.heading = atan2(-d.x, -d.z)


func _process(delta: float) -> void:
	if not active:
		return
	_s += SPEED * delta
	_place(_s)

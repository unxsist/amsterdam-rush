class_name CameraRig
extends Node3D
## Chase camera at the title screen's low three-quarter angle: sits behind
## the scooter and swings round with it, looking down the street ahead.
## Optional fixed "overhead" mode (north up) for screen-relative controls.

@export var pitch_deg := 25.0
@export var distance := 28.0
@export var distance_speed_extra := 6.0
@export var fov := 38.0
@export var yaw_follow_rate := 4.5
## Fixed overhead view (camera_follow off).
@export var overhead_pitch := 50.0
@export var overhead_distance := 38.0
## Look at the street from a 3/4 angle (diorama view of the facades).
@export var yaw_offset_deg := 0.0

var target: Scooter
var cam: Camera3D
var yaw := 0.0
var focus := Vector3.ZERO
var lead := Vector3.ZERO
var trauma := 0.0
var fov_kick := 0.0
var _noise_t := 0.0
var _dist := 42.0
var orbit_mode := false   # title screen
var orbit_dist := 62.0
var orbit_pitch := 50.0
var orbit_speed := 0.08
var orbit_follow: Node3D    # dev staging: orbit centre tracks this node
var see_through := true
var hero_mode := false    # title key art: low camera in front of the scooter
var _hero_yaw := 0.0
var _pitch := 50.0
var _occluded := 0.0
var _orbit_center := Vector3.ZERO
var _blend := 1.0
var _blend_dur := 1.0
var _blend_from := Transform3D()


func _ready() -> void:
	cam = Camera3D.new()
	cam.fov = fov
	cam.near = 1.0
	cam.far = 400.0
	add_child(cam)
	cam.current = true


func snap() -> void:
	if target:
		yaw = target.heading + deg_to_rad(yaw_offset_deg) if Game.camera_follow else 0.0
		focus = target.global_position
		lead = Vector3.ZERO
		_dist = distance if Game.camera_follow else overhead_distance
		_pitch = pitch_deg if Game.camera_follow else overhead_pitch


## Smoothly swoop from wherever the camera is now to the chase view.
func blend_in(seconds := 1.5) -> void:
	_blend_from = cam.global_transform
	_blend = 0.0
	_blend_dur = seconds


func snap_hero() -> void:
	if target:
		_hero_yaw = target.heading + PI + 0.28
		focus = target.global_position + Vector3(0, 1.4, 0)


func set_orbit(center: Vector3) -> void:
	orbit_mode = true
	_orbit_center = center


func kick_fov(amount: float) -> void:
	fov_kick = maxf(fov_kick, amount)


func add_trauma(amount: float) -> void:
	trauma = clampf(trauma + amount, 0.0, 1.0)


func _process(delta: float) -> void:
	if hero_mode and target:
		# Low, front three-quarter view that swings gently around the rider.
		var want := target.heading + PI + 0.28 + sin(Time.get_ticks_msec() * 0.0003) * 0.18
		_hero_yaw = lerp_angle(_hero_yaw, want, 1.0 - exp(-2.0 * delta))
		yaw = _hero_yaw
		# Subject in the right third: aim the camera to the left of the scooter.
		var right := Vector3(cos(yaw), 0, -sin(yaw))
		var goal := target.global_position + Vector3(0, 1.6, 0) - right * 3.2
		focus = focus.lerp(goal, 1.0 - exp(-6.0 * delta))
		RenderingServer.global_shader_parameter_set("see_through_on", 0.0)
		_place(13.5, 24.0, delta)
		return
	RenderingServer.global_shader_parameter_set("see_through_on", 1.0 if see_through else 0.0)
	if orbit_mode:
		if orbit_follow:
			_orbit_center = orbit_follow.global_position + Vector3(0, 1.2, 0)
		yaw += delta * orbit_speed
		focus = focus.lerp(_orbit_center, 1.0 - exp(-2.0 * delta))
		_place(orbit_dist, orbit_pitch, delta)
		return
	if target == null:
		return
	var vel := target.velocity
	var chase := Game.camera_follow
	lead = lead.lerp(vel * (0.18 if chase else 0.3), 1.0 - exp(-2.5 * delta))
	var goal := target.global_position + lead + Vector3(0, 1.2, 0)
	if chase:
		# Aim ahead of the rider so the street in front fills the screen.
		goal += Vector3(-sin(yaw), 0, -cos(yaw)) * 5.0
	else:
		# Keep the scooter a bit below centre so you see more of what is ahead.
		goal += target.forward() * 2.0 + Vector3(0, 0, 2.5)
	focus = focus.lerp(goal, 1.0 - exp(-8.0 * delta))
	if chase:
		if absf(target.speed) > 1.0 and target.speed > -0.5:
			var desired := target.heading + deg_to_rad(yaw_offset_deg)
			if target.drifting and vel.length() > 3.0:
				# follow the slide, not the nose, so drifts don't whip the view
				desired = lerp_angle(desired, atan2(-vel.x, -vel.z), 0.6)
			var rate := yaw_follow_rate * clampf(absf(target.speed) / 6.0, 0.35, 1.0)
			yaw = lerp_angle(yaw, desired, 1.0 - exp(-rate * delta))
	else:
		yaw = lerp_angle(yaw, 0.0, 1.0 - exp(-3.0 * delta))
	var base_dist := distance if chase else overhead_distance
	var want_dist := base_dist + distance_speed_extra * clampf(absf(target.speed) / Scooter.MAX_SPEED, 0.0, 1.3)
	_dist = lerpf(_dist, want_dist, 1.0 - exp(-1.5 * delta))
	# Smart tilt: look down a bit more steeply while houses block the view.
	var blocked := _view_blocked()
	_occluded = move_toward(_occluded, 1.0 if blocked else 0.0, delta * (1.2 if blocked else 0.7))
	var base_pitch := pitch_deg if chase else overhead_pitch
	var want_pitch := lerpf(base_pitch, base_pitch + (10.0 if chase else 16.0), smoothstep(0.0, 1.0, _occluded))
	_pitch = lerpf(_pitch, want_pitch, 1.0 - exp(-3.0 * delta))
	_place(_dist, _pitch, delta)


func _view_blocked() -> bool:
	# Buildings on the camera side of the scooter hide the street: look down
	# more steeply. Uses the city grid (colliders are only wall-height).
	var scene := get_tree().current_scene
	var b = scene.get("builder") if scene else null
	if b == null:
		return false
	var map: CityMap = b.map
	var back := Vector3(0, 0, 1).rotated(Vector3.UP, yaw)
	for d in ([5.0, 9.0] if Game.camera_follow else [5.0, 9.0, 13.0]):
		if map.is_building(map.cell_of(target.global_position + back * d)):
			return true
	return false


func _place(dist: float, pitch: float, delta: float) -> void:
	var p := deg_to_rad(pitch)
	var offset := Vector3(0, sin(p), cos(p)) * dist
	offset = offset.rotated(Vector3.UP, yaw)
	var pos := focus + offset
	_noise_t += delta * 30.0
	fov_kick = lerpf(fov_kick, 0.0, 1.0 - exp(-4.0 * delta))
	cam.fov = fov + fov_kick + (2.0 if target and target.boost_time > 0.0 else 0.0)
	trauma = maxf(trauma - delta * 1.6, 0.0)
	var shake := trauma * trauma
	var jitter := Vector3(sin(_noise_t * 1.1), sin(_noise_t * 1.37 + 1.0), cos(_noise_t * 0.93)) * shake * 1.1
	cam.global_position = pos + jitter
	cam.look_at(focus + jitter * 0.5, Vector3.UP)
	cam.rotate_object_local(Vector3.BACK, sin(_noise_t * 0.8 + 2.0) * shake * 0.045)
	if _blend < 1.0:
		_blend = minf(_blend + delta / _blend_dur, 1.0)
		var k := smoothstep(0.0, 1.0, _blend)
		k = k * k * (3.0 - 2.0 * k)
		cam.global_transform = _blend_from.interpolate_with(cam.global_transform, k)
	RenderingServer.global_shader_parameter_set("cam_pos", cam.global_position)

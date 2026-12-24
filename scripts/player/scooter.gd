class_name Scooter
extends CharacterBody3D
## Arcade e-scooter: bouncy, leany, drifty. Steer left/right behind the
## chase camera, or point where to go with the fixed overhead camera.

signal bumped(impact: float)
signal drift_boost(level: int)
signal boosted(level: int)
signal honked(pos: Vector3)
signal battery_changed(pct: float)

const MAX_SPEED := 16.5
const BOOST_SPEED := 23.0
const REVERSE_SPEED := 4.0
const ACCEL := 15.0
const BRAKE := 26.0
const COAST := 3.5
const GRIP := 12.0
const DRIFT_GRIP := 1.6
const DRIFT_LEVELS := [0.45, 1.05]
const VISUAL_SCALE := 1.7  # chunky toy proportions vs. the houses
const BATTERY_DRAIN := 0.32  # % per second at full throttle

var heading := 0.0
var speed := 0.0            # signed speed along heading
var steer_smooth := 0.0
var throttle := 0.0
var braking := 0.0
var drifting := false
var drift_dir := 0.0
var drift_time := 0.0
var drift_level := 0
var boost_time := 0.0
var battery := 100.0
var limp := false
var input_enabled := true
var slow_zone := 0.0        # temporary slowdown after hitting pedestrians
var _direct_diff := INF     # direct controls: heading error to the pushed direction

# Touch input (set by TouchControls)
var touch_left := false
var touch_right := false
var touch_gas := false
var touch_brake := false
var touch_vec := Vector2.ZERO   # virtual joystick, screen space (-1..1)
var touch_drift := false

# Visual state
var visual: Node3D
var lean_node: Node3D
var model: Node3D
var rider: Node3D
var _box: Node3D
var _handlebar: Node3D
var _wheel_f: Node3D
var _wheel_r: Node3D
var _rider_head: Node3D
var _box_rest := Transform3D()
var _bounce_y := 0.0
var _bounce_v := 0.0
var _squash := 0.0
var _squash_v := 0.0
var _box_tilt := Vector2.ZERO
var _box_tilt_v := Vector2.ZERO
var _prev_vel := Vector3.ZERO
var _wheel_angle := 0.0
var _headlight: SpotLight3D
var _dust: CPUParticles3D
var _sparks: CPUParticles3D
var _boost_fx: CPUParticles3D
var _motor: AudioStreamPlayer3D
var _drift_snd: AudioStreamPlayer3D
var _bump_cooldown := 0.0
var _low_warned := 0
var _paint := Color("4ecdc4")
const SKID_MAX := 160
var _skid_mm: MultiMesh
var _skid_age := PackedFloat32Array()
var _skid_i := 0
var _last_skid := Vector3.INF
var _celebrate := 0.0
var _arm_l: Node3D
var _arm_r: Node3D


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1 | 4
	floor_stop_on_slope = false
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	var cs := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.6
	shape.height = 2.5
	cs.shape = shape
	cs.rotation.x = PI * 0.5
	cs.position = Vector3(0, 0.6, 0)
	add_child(cs)

	visual = Node3D.new()
	visual.name = "Visual"
	visual.scale = Vector3.ONE * VISUAL_SCALE
	add_child(visual)
	lean_node = Node3D.new()
	visual.add_child(lean_node)
	_build_model()
	_build_fx()
	_build_skids()
	Game.look_changed.connect(refresh_look)
	_motor = Audio.make_loop("scooter_motor", self, true) as AudioStreamPlayer3D
	_drift_snd = Audio.make_loop("drift_loop", self, true) as AudioStreamPlayer3D
	if _drift_snd:
		_drift_snd.volume_db = -80.0


func _build_model() -> void:
	for n in [model, rider, _headlight]:
		if n:
			n.queue_free()
	var built := Look.build(lean_node)
	model = built["model"]
	rider = built["rider"]
	_box = ModelLib.part(model, "Box")
	_handlebar = ModelLib.part(model, "Handlebar")
	_wheel_f = ModelLib.part(model, "WheelFront")
	_wheel_r = ModelLib.part(model, "WheelRear")
	if _box:
		_box_rest = _box.transform
	_rider_head = ModelLib.part(rider, "Head")
	_arm_l = ModelLib.part(rider, "ArmL")
	_arm_r = ModelLib.part(rider, "ArmR")
	var hs := ModelLib.part(model, "HeadlightSocket")
	_headlight = SpotLight3D.new()
	_headlight.position = hs.position if hs else Vector3(0, 1.0, -0.8)
	_headlight.rotation.x = -0.25
	_headlight.spot_range = 16.0
	_headlight.spot_angle = 32.0
	_headlight.light_energy = 0.0
	_headlight.light_color = Color(1.0, 0.92, 0.75)
	_headlight.shadow_enabled = false
	lean_node.add_child(_headlight)


func set_paint(_c: Color) -> void:
	_build_model()


## Rebuild after the garage changed the look; keeps physics state.
func refresh_look() -> void:
	_build_model()
	_squash_v += 4.0


func _build_fx() -> void:
	_dust = _make_particles(Color(0.95, 0.92, 0.86, 0.8), 0.35, 24)
	_dust.position = Vector3(0, 0.15, 0.8)
	_dust.direction = Vector3(0, 0.6, 1)
	_dust.spread = 35.0
	_dust.initial_velocity_min = 1.0
	_dust.initial_velocity_max = 2.5
	visual.add_child(_dust)
	_sparks = _make_particles(Color(0.4, 0.8, 1.0), 0.12, 40)
	_sparks.position = Vector3(0, 0.1, 0.75)
	_sparks.direction = Vector3(0, 1, 1)
	_sparks.spread = 60.0
	_sparks.initial_velocity_min = 2.5
	_sparks.initial_velocity_max = 5.0
	_sparks.gravity = Vector3(0, -12, 0)
	_sparks.lifetime = 0.35
	visual.add_child(_sparks)
	_boost_fx = _make_particles(Brand.ACCENT_LIGHT, 0.22, 30)
	_boost_fx.position = Vector3(0, 0.5, 0.9)
	_boost_fx.direction = Vector3(0, 0.2, 1)
	_boost_fx.spread = 12.0
	_boost_fx.initial_velocity_min = 4.0
	_boost_fx.initial_velocity_max = 7.0
	_boost_fx.lifetime = 0.3
	visual.add_child(_boost_fx)


func _build_skids() -> void:
	_skid_mm = MultiMesh.new()
	_skid_mm.transform_format = MultiMesh.TRANSFORM_3D
	_skid_mm.use_colors = true
	var q := QuadMesh.new()
	q.size = Vector2(0.32, 0.6)
	q.orientation = PlaneMesh.FACE_Y
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = Tex.circle(32, Color.WHITE)
	q.material = m
	_skid_mm.mesh = q
	_skid_mm.instance_count = SKID_MAX
	_skid_age.resize(SKID_MAX)
	for i in SKID_MAX:
		_skid_mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), Vector3.ZERO))
		_skid_age[i] = 99.0
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = _skid_mm
	mmi.top_level = true
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.extra_cull_margin = 500.0
	add_child(mmi)


func _update_skids(delta: float) -> void:
	var skidding := (drifting or (braking > 0.5 and absf(speed) > 6.0)) and Game.state == Game.State.PLAYING
	var rear := global_position + Vector3(sin(heading), 0, cos(heading)) * 0.9 + Vector3(0, 0.14, 0)
	if skidding and (_last_skid == Vector3.INF or rear.distance_to(_last_skid) > 0.3):
		_skid_mm.set_instance_transform(_skid_i, Transform3D(Basis(Vector3.UP, heading), rear))
		_skid_age[_skid_i] = 0.0
		_skid_i = (_skid_i + 1) % SKID_MAX
		_last_skid = rear
	elif not skidding:
		_last_skid = Vector3.INF
	for i in SKID_MAX:
		if _skid_age[i] < 6.0:
			_skid_age[i] += delta
			_skid_mm.set_instance_color(i, Color(0.18, 0.14, 0.16, 0.35 * (1.0 - _skid_age[i] / 6.0)))


func celebrate() -> void:
	_celebrate = 1.0
	_bounce_v += 3.0


func _make_particles(col: Color, size: float, amount: int) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = amount
	p.lifetime = 0.6
	p.emitting = false
	p.local_coords = false
	var m := SphereMesh.new()
	m.radius = size * 0.5
	m.height = size
	m.radial_segments = 6
	m.rings = 3
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = col
	mat.vertex_color_use_as_albedo = true
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.material = mat
	p.mesh = m
	p.gravity = Vector3(0, 1.5, 0)
	var curve := Curve.new()
	curve.add_point(Vector2(0, 1))
	curve.add_point(Vector2(1, 0))
	p.scale_amount_curve = curve
	return p


func forward() -> Vector3:
	return Vector3(-sin(heading), 0, -cos(heading))


func speed_frac() -> float:
	return clampf(absf(speed) / MAX_SPEED, 0.0, 1.5)


func _read_input() -> Vector3:
	_direct_diff = INF
	if not input_enabled or Game.state != Game.State.PLAYING:
		return Vector3.ZERO
	var touching := touch_left or touch_right or touch_gas or touch_brake
	if Game.direct_controls and not Game.camera_follow and not touching:
		return _direct_input()
	var steer := Input.get_axis("steer_left", "steer_right")
	var stick_gas := false
	var stick_brake := false
	if touch_vec.length() > 0.2:
		# Joystick behind the chase camera: sideways steers, anything but
		# pulling straight back keeps riding.
		steer += clampf(touch_vec.x * 1.4, -1.0, 1.0)
		stick_brake = touch_vec.y > 0.6 and absf(touch_vec.x) < 0.5
		stick_gas = not stick_brake
	if touch_left: steer -= 1.0
	if touch_right: steer += 1.0
	var gas := Input.get_action_strength("accelerate")
	if touch_gas or stick_gas: gas = 1.0
	var brk := Input.get_action_strength("brake")
	if touch_brake or stick_brake: brk = 1.0
	return Vector3(clampf(steer, -1, 1), gas, brk)


## Direct (screen-relative) controls for the fixed camera: push a direction,
## the scooter swings round and rides that way. Brake/drift still work.
func _direct_input() -> Vector3:
	var v := Input.get_vector("steer_left", "steer_right", "accelerate", "brake")
	if touch_vec.length() > 0.15:
		v = touch_vec.limit_length(1.0)
	if (Input.is_action_pressed("drift") or touch_drift) and v.length() < 0.2:
		return Vector3(0, 0, 1)
	if v.length() < 0.2:
		return Vector3.ZERO
	var cam := get_viewport().get_camera_3d()
	var yaw := cam.global_rotation.y if cam else 0.0
	var dir := Vector3(v.x, 0, v.y).rotated(Vector3.UP, yaw)
	var target := atan2(-dir.x, -dir.z)
	var diff := wrapf(target - heading, -PI, PI)
	_direct_diff = diff
	var steer := clampf(-diff * 2.0, -1.0, 1.0)
	# Ease off while swinging round so U-turns stay tight.
	var gas := v.length() * lerpf(1.0, 0.35, clampf((absf(diff) - 0.6) / 1.4, 0.0, 1.0))
	return Vector3(steer, clampf(gas, 0, 1), 0.0)


## Cinematic mode (title screen): position/heading are driven from outside,
## we only animate (lean, bounce, wheels, dust) from the motion.
var cinematic := false
var _cine_prev := Vector3.ZERO
var _cine_heading_prev := 0.0


func _physics_process(delta: float) -> void:
	if cinematic:
		var v := (global_position - _cine_prev) / maxf(delta, 0.001)
		_cine_prev = global_position
		velocity = v
		speed = v.length()
		throttle = 1.0
		steer_smooth = lerpf(steer_smooth, clampf(-wrapf(heading - _cine_heading_prev, -PI, PI) / maxf(delta, 0.001) * 0.6, -1.0, 1.0), 1.0 - exp(-6.0 * delta))
		_cine_heading_prev = heading
		_update_visuals(delta)
		_update_audio()
		RenderingServer.global_shader_parameter_set("player_pos", global_position)
		return
	var inp := _read_input()
	var steer := inp.x
	throttle = inp.y
	braking = inp.z
	steer_smooth = lerpf(steer_smooth, steer, 1.0 - exp(-14.0 * delta))
	_bump_cooldown -= delta
	slow_zone = maxf(slow_zone - delta, 0.0)

	# Drift: drift button, or gas+brake together, while steering at speed.
	var want_drift := (Input.is_action_pressed("drift") or touch_drift or (throttle > 0.5 and braking > 0.5)) and input_enabled
	if not drifting and want_drift and absf(steer) > 0.3 and speed > 6.0:
		Audio.play("tyre_skid", -8.0, randf_range(0.95, 1.1))
		drifting = true
		drift_dir = signf(steer)
		drift_time = 0.0
		drift_level = 0
		_bounce_v += 2.5
	elif drifting and (not want_drift or speed < 4.0):
		_end_drift()

	# Speed
	var top := MAX_SPEED * Game.stat("speed")
	if boost_time > 0.0:
		top = BOOST_SPEED * Game.stat("speed")
		boost_time -= delta
	if limp:
		top *= 0.38
	if slow_zone > 0.0:
		top *= 0.55
	if drifting:
		speed = move_toward(speed, top * 0.92, ACCEL * 0.6 * delta)
	elif throttle > 0.05 and braking < 0.5:
		var a := ACCEL * Game.stat("accel") * (1.6 if boost_time > 0.0 else 1.0)
		if speed < 0.0:
			a = BRAKE
		speed = move_toward(speed, top * throttle, a * delta)
	elif braking > 0.05:
		if speed > 0.3:
			speed = move_toward(speed, 0.0, BRAKE * braking * delta)
		else:
			speed = move_toward(speed, -REVERSE_SPEED, ACCEL * 0.6 * delta)
	else:
		speed = move_toward(speed, 0.0, COAST * delta)
	if speed > top:
		speed = move_toward(speed, top, 9.0 * delta)

	# Steering
	var spd := absf(speed)
	var turn := Game.stat("handling") * lerpf(1.6, 3.3, clampf(spd / 5.0, 0.0, 1.0)) * lerpf(1.0, 0.86, clampf((spd - 10.0) / 7.0, 0.0, 1.0))
	var yaw_rate := -steer_smooth * turn * (1.0 if speed >= -0.1 else -1.0)
	if _direct_diff != INF and not drifting:
		# Direct controls: swing straight to the pushed direction (no
		# overshoot), quicker than steering by hand.
		var max_rate := Game.stat("handling") * lerpf(6.0, 4.2, clampf(spd / MAX_SPEED, 0.0, 1.0))
		yaw_rate = clampf(_direct_diff * 9.0, -max_rate, max_rate)
	if drifting:
		drift_time += delta
		var bias := drift_dir * (1.0 + 0.55 * steer_smooth * drift_dir)
		yaw_rate = -bias * 2.4
		var new_level := 0
		for i in DRIFT_LEVELS.size():
			if drift_time >= DRIFT_LEVELS[i]:
				new_level = i + 1
		if new_level != drift_level:
			drift_level = new_level
			Audio.play("drift_charge", -4.0, 1.0 + drift_level * 0.2)
	heading = wrapf(heading + yaw_rate * delta, -PI, PI)

	# Velocity with lateral slip
	var fwd := forward()
	var vel_h := Vector3(velocity.x, 0, velocity.z)
	var lateral := vel_h - fwd * vel_h.dot(fwd)
	var grip := (DRIFT_GRIP if drifting else GRIP) * Game.stat("grip") * (1.0 - 0.35 * Game.rain)
	lateral *= exp(-grip * delta)
	vel_h = fwd * speed + lateral
	velocity = vel_h
	var pre := velocity
	move_and_slide()
	position.y = 0.0
	velocity.y = 0.0
	_handle_collisions(pre)
	_update_battery(delta)
	_update_visuals(delta)
	_update_skids(delta)
	_update_audio()
	RenderingServer.global_shader_parameter_set("player_pos", global_position)

	if Input.is_action_just_pressed("horn") and input_enabled and Game.state == Game.State.PLAYING:
		honk()


func honk() -> void:
	Audio.play_at(Game.profile.get("horn", "horn_meep"), global_position, 2.0)
	_squash_v -= 3.0
	Fx.emote(self, "music", 3.8)
	honked.emit(global_position)


func _end_drift() -> void:
	drifting = false
	if drift_level > 0:
		boost_time = 0.45 + 0.4 * drift_level
		speed = maxf(speed, MAX_SPEED * (1.05 + 0.1 * drift_level))
		Audio.play("boost", -2.0)
		boosted.emit(drift_level)
		Fx.puff(global_position + forward() * -1.0 + Vector3(0, 0.3, 0), 10, 0.9)
		if drift_level >= 2:
			Audio.play("wheelie", -6.0)
		_boost_fx.emitting = true
		_squash_v += 4.0
		drift_boost.emit(drift_level)
	drift_level = 0


func _handle_collisions(pre: Vector3) -> void:
	for i in get_slide_collision_count():
		var col := get_slide_collision(i)
		var n := col.get_normal()
		n.y = 0.0
		if n.length() < 0.1:
			continue
		n = n.normalized()
		var impact := -pre.dot(n)
		var along := pre - n * pre.dot(n)
		if impact > 0.0 and impact < pre.length() * 0.6 and along.length() > 3.0 and speed > 0.0:
			# Glancing: slide along the wall and turn with it, keep most speed.
			var t := along.normalized()
			heading = lerp_angle(heading, atan2(-t.x, -t.z), 0.35)
			speed = minf(speed, along.length() * 0.97)
			velocity = t * speed
			if impact > 4.0 and _bump_cooldown <= 0.0:
				_bump_cooldown = 0.35
				_squash_v -= impact * 0.4
				Audio.play_at("bump_soft", global_position, -6.0, randf_range(0.9, 1.1))
				Fx.puff(global_position + n * -0.9 + Vector3(0, 0.5, 0), 4, 0.6)
			continue
		if impact > 3.0 and _bump_cooldown <= 0.0:
			_bump_cooldown = 0.35
			var bounce := pre.bounce(n) * 0.45
			velocity = bounce
			speed = bounce.dot(forward())
			if drifting:
				drifting = false
				drift_level = 0
			_squash_v -= impact * 0.9
			_bounce_v += impact * 0.25
			var other := col.get_collider()
			if other and other.has_method("on_bumped"):
				other.call("on_bumped", self, impact)
			Audio.play_at("bonk" if impact > 7.0 else "bump_soft", global_position, 0.0, randf_range(0.9, 1.1))
			var hit := global_position + n * -0.9 + Vector3(0, 0.5, 0)
			Fx.puff(hit, 8 + int(impact), clampf(impact / 8.0, 0.6, 1.4))
			if impact > 7.0:
				Fx.comic(global_position + Vector3(0, 3.4, 0), ["BONK!", "CLONK!", "OOPS!", "BOINK!"][randi() % 4], Color("ff8a3c"))
				Fx.hitstop(0.05)
				Audio.play("comic_bonk", -6.0, randf_range(0.95, 1.1))
			if impact > 10.0 and rider:
				Fx.dizzy(rider, 1.4, 1.9)
			bumped.emit(impact)
		else:
			# scrape along walls: lose a bit of speed
			speed *= 0.995


func _update_battery(delta: float) -> void:
	var drain := BATTERY_DRAIN * throttle * (1.4 if boost_time > 0.0 else 1.0) / Game.battery_capacity_mult
	if drain > 0.0 and Game.state == Game.State.PLAYING and Career.enabled("battery"):
		battery = maxf(battery - drain * delta, 0.0)
		battery_changed.emit(battery)
	var was_limp := limp
	limp = battery <= 0.0
	if limp and not was_limp:
		Game.banner.emit("Battery empty!", "Limp to a %s to swap" % Brand.HUB_NAME, Color("ff5c5c"))
	if battery < 20.0 and _low_warned == 0:
		_low_warned = 1
		Audio.play("battery_low")
		Game.banner.emit("Battery low", "Swap at a purple %s" % Brand.HUB_NAME, Color("ffc23d"))
	elif battery < 8.0 and _low_warned == 1:
		_low_warned = 2
		Audio.play("battery_low")


func swap_battery() -> void:
	battery = 100.0
	limp = false
	_low_warned = 0
	battery_changed.emit(battery)
	_squash_v += 5.0
	Audio.play("battery_swap")


func _update_visuals(delta: float) -> void:
	visual.rotation.y = heading
	var sf := clampf(absf(speed) / MAX_SPEED, 0.0, 1.3)

	# Acceleration in local space drives pitch, box wobble and squash.
	var accel := (velocity - _prev_vel) / maxf(delta, 0.001)
	_prev_vel = velocity
	var fwd := forward()
	var right := Vector3(-fwd.z, 0, fwd.x)
	var a_fwd := clampf(accel.dot(fwd), -30.0, 30.0)
	var a_side := clampf(accel.dot(right), -30.0, 30.0)

	# Bouncy suspension spring (with tiny cobble jitter)
	var k := 180.0
	var damp := 9.0
	if absf(speed) > 2.0 and randf() < 0.14 * sf:
		_bounce_v += randf_range(-0.9, 0.9) * sf
	_bounce_v += (-k * _bounce_y - damp * _bounce_v) * delta
	_bounce_y += _bounce_v * delta
	_squash_v += (-220.0 * _squash - 11.0 * _squash_v) * delta
	_squash += _squash_v * delta

	var lean := -steer_smooth * sf * 0.42
	if drifting:
		lean = -drift_dir * 0.42
	var pitch := clampf(a_fwd * 0.012, -0.12, 0.16)
	if boost_time > 0.0:
		pitch = lerpf(lean_node.rotation.x, 0.14, 0.2)  # wheelie!
	lean_node.rotation.z = lerpf(lean_node.rotation.z, lean, 1.0 - exp(-8.0 * delta))
	lean_node.rotation.x = lerpf(lean_node.rotation.x, pitch, 1.0 - exp(-6.0 * delta))
	if drifting:
		visual.rotation.y = heading - drift_dir * 0.35
	lean_node.position.y = _bounce_y * 0.18
	var sq := clampf(_squash * 0.06, -0.25, 0.25)
	lean_node.scale = Vector3(1.0 - sq * 0.5, 1.0 + sq, 1.0 - sq * 0.5)

	# Box wobble (secondary motion)
	if _box:
		var target := Vector2(clampf(a_fwd * 0.01, -0.25, 0.25), clampf(-a_side * 0.01, -0.25, 0.25))
		_box_tilt_v += ((target - _box_tilt) * 160.0 - _box_tilt_v * 7.0) * delta
		_box_tilt += _box_tilt_v * delta
		_box.transform = _box_rest * Transform3D(Basis.from_euler(Vector3(_box_tilt.x, 0, _box_tilt.y)), Vector3.ZERO)
	if _handlebar:
		_handlebar.rotation.y = -steer_smooth * 0.45
	_wheel_angle -= speed * delta / 0.24
	if _wheel_f:
		_wheel_f.rotation.x = _wheel_angle
	if _wheel_r:
		_wheel_r.rotation.x = _wheel_angle
	if _rider_head:
		_rider_head.rotation.y = lerpf(_rider_head.rotation.y, -steer_smooth * 0.35, 0.1)
	if rider:
		rider.rotation.z = lean * 0.4
	_celebrate = maxf(_celebrate - delta * 1.2, 0.0)
	if _arm_l and _arm_r:
		var up := smoothstep(0.0, 0.25, _celebrate) * 2.6
		var wob := sin(_celebrate * 30.0) * 0.25 * _celebrate
		_arm_l.rotation.z = lerpf(_arm_l.rotation.z, -up - wob, 0.3) if _celebrate > 0.0 else lerpf(_arm_l.rotation.z, 0.0, 0.2)
		_arm_r.rotation.z = lerpf(_arm_r.rotation.z, up + wob, 0.3) if _celebrate > 0.0 else lerpf(_arm_r.rotation.z, 0.0, 0.2)

	# Particles
	_dust.emitting = (throttle > 0.5 and absf(speed) < 7.0 and absf(speed) > 0.5) or drifting
	_sparks.emitting = drifting and drift_level > 0
	if _sparks.emitting:
		var c: Color = Color(0.45, 0.8, 1.0) if drift_level == 1 else Brand.ACCENT_LIGHT
		(_sparks.mesh.surface_get_material(0) as StandardMaterial3D).albedo_color = c
	if boost_time <= 0.0:
		_boost_fx.emitting = false
	_headlight.light_energy = lerpf(0.0, 3.0, clampf(Game.night * 1.5, 0.0, 1.0))


func _update_audio() -> void:
	if _motor:
		_motor.pitch_scale = 0.8 + absf(speed) / MAX_SPEED * 0.9 + (0.25 if boost_time > 0.0 else 0.0)
		_motor.volume_db = lerpf(-20.0, -6.0, clampf(throttle + absf(speed) / MAX_SPEED * 0.5, 0.0, 1.0))
	if _drift_snd:
		_drift_snd.volume_db = -6.0 if drifting else -80.0


## Called by the world when riding into pedestrians etc.
func soft_hit(strength: float) -> void:
	speed *= 0.6
	slow_zone = 0.6
	_squash_v -= strength
	bumped.emit(strength)

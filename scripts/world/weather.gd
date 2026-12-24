class_name Weather
extends Node3D
## Cozy weather: sunny, windy or a rain shower that ends in a rainbow.
## Drives global shader params (wetness, wind), Game.rain (grip & tips),
## the sky/light tint (DayNight reads Game.rain), particles and sound.

enum S { CLEAR, RAIN, WINDY }

var main: Node
var state := S.CLEAR
var rain := 0.0          # smoothed 0..1
var wet := 0.0           # lags behind rain (streets dry slowly)
var windy := 0.0
var _target_rain := 0.0
var _target_wind := 0.0
var _schedule: Array = []   # [[start_frac, kind, duration_s]]
var _t := 0.0
var _rain_fx: CPUParticles3D
var _rain_mat: StandardMaterial3D
var _splash_fx: CPUParticles3D
var _leaf_fx: CPUParticles3D
var _rain_snd: AudioStreamPlayer
var _wind_snd: AudioStreamPlayer
var _thunder_cd := 12.0
var _rainbow: MeshInstance3D
var _rainbow_t := 0.0
var _rain_left := 0.0
var _splash_cd := 0.0
var rng := RandomNumberGenerator.new()


func setup(m: Node) -> void:
	main = m


func _ready() -> void:
	rng.randomize()
	_build_rain()
	_build_leaves()
	_rain_snd = AudioStreamPlayer.new()
	_rain_snd.stream = Audio.get_stream("rain_loop")
	_rain_snd.volume_db = -80.0
	add_child(_rain_snd)
	_wind_snd = AudioStreamPlayer.new()
	_wind_snd.stream = Audio.get_stream("wind_loop")
	_wind_snd.volume_db = -80.0
	add_child(_wind_snd)
	_plan()


## Decide this shift's weather (only once the career unlocked it).
func _plan() -> void:
	var forced := Game._arg_value("--weather")
	if forced == "rain":
		_schedule = [[0.0, S.RAIN, 120.0]]
		return
	if forced == "wind":
		_schedule = [[0.0, S.WINDY, 999.0]]
		return
	if not Career.enabled("weather"):
		return
	var r := rng.randf()
	if r < 0.55 or Career.level() == 4:
		_schedule = [[rng.randf_range(0.18, 0.45), S.RAIN, rng.randf_range(55.0, 85.0)]]
	elif r < 0.8:
		_schedule = [[rng.randf_range(0.1, 0.5), S.WINDY, rng.randf_range(50.0, 90.0)]]


func _shift_frac() -> float:
	var sh = main.systems.get("Shift")
	return sh.elapsed_frac() if sh and sh.running else 0.0


func _process(delta: float) -> void:
	_t += delta
	var playing := Game.state == Game.State.PLAYING
	if playing and not _schedule.is_empty() and _shift_frac() >= float(_schedule[0][0]):
		var ev: Array = _schedule.pop_front()
		_start(ev[1], ev[2])
	if playing and state != S.CLEAR:
		_rain_left -= delta
		if _rain_left <= 0.0:
			_stop()
	rain = move_toward(rain, _target_rain, delta * 0.25)
	windy = move_toward(windy, _target_wind, delta * 0.3)
	wet = move_toward(wet, rain, delta * (0.2 if rain > wet else 0.04))
	Game.rain = rain
	RenderingServer.global_shader_parameter_set("wetness", wet)
	RenderingServer.global_shader_parameter_set("wind", maxf(windy, rain * 0.4))
	_update_fx(delta)


func _start(kind: int, dur: float) -> void:
	state = kind
	_rain_left = dur
	match kind:
		S.RAIN:
			_target_rain = 1.0
			_target_wind = 0.2
			Audio.play("thunder_soft", -4.0)
			Fx.shake(0.15)
			Game.banner.emit("Rain shower!", "Slippery streets, extra tips", Color("5b8ff0"))
			_tip("rain")
			if Audio.has_method("set_music") and Audio.get_stream("music_rain") != null:
				Audio.set_music("music_rain", 3.0)
		S.WINDY:
			_target_wind = 1.0
			Game.banner.emit("Windy day!", "Hold on to your helmet", Color("7fbf9f"))


func _stop() -> void:
	var was_rain := state == S.RAIN
	state = S.CLEAR
	_target_rain = 0.0
	_target_wind = 0.0
	if was_rain:
		_spawn_rainbow()
		Audio.set_music(Cities.current()["music"]["day"], 3.0)


func _tip(key: String) -> void:
	var hud = main.systems.get("HUD")
	if hud and hud.coach:
		hud.coach.event_tip(key)


# --- particles ------------------------------------------------------------------

func _build_rain() -> void:
	_rain_fx = CPUParticles3D.new()
	_rain_fx.amount = 900
	_rain_fx.lifetime = 0.9
	_rain_fx.preprocess = 1.0
	_rain_fx.local_coords = false
	_rain_fx.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_rain_fx.emission_box_extents = Vector3(34, 1, 34)
	_rain_fx.direction = Vector3(0.12, -1, 0.05)
	_rain_fx.spread = 2.0
	_rain_fx.initial_velocity_min = 26.0
	_rain_fx.initial_velocity_max = 32.0
	_rain_fx.gravity = Vector3.ZERO
	_rain_fx.particle_flag_align_y = true
	var q := QuadMesh.new()
	q.size = Vector2(0.05, 1.1)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(0.85, 0.92, 1.0, 0.45)
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.billboard_keep_scale = true
	q.material = m
	_rain_mat = m
	_rain_fx.mesh = q
	_rain_fx.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_rain_fx.emitting = false
	add_child(_rain_fx)
	# little splash rings on the ground
	_splash_fx = CPUParticles3D.new()
	_splash_fx.amount = 160
	_splash_fx.lifetime = 0.35
	_splash_fx.local_coords = false
	_splash_fx.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_splash_fx.emission_box_extents = Vector3(26, 0, 26)
	_splash_fx.gravity = Vector3.ZERO
	_splash_fx.initial_velocity_min = 0.0
	_splash_fx.initial_velocity_max = 0.0
	var sq := QuadMesh.new()
	sq.size = Vector2(0.45, 0.45)
	sq.orientation = PlaneMesh.FACE_Y
	var sm := StandardMaterial3D.new()
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.vertex_color_use_as_albedo = true
	sm.albedo_texture = _ring_tex()
	sq.material = sm
	_splash_fx.mesh = sq
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.2))
	curve.add_point(Vector2(1, 1.0))
	_splash_fx.scale_amount_curve = curve
	var g := Gradient.new()
	g.set_color(0, Color(0.9, 0.95, 1.0, 0.7))
	g.set_color(1, Color(0.9, 0.95, 1.0, 0.0))
	_splash_fx.color_ramp = g
	_splash_fx.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_splash_fx.emitting = false
	add_child(_splash_fx)


static func _ring_tex() -> ImageTexture:
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var d := Vector2(x - 31.5, y - 31.5).length()
			var a := clampf(1.0 - absf(d - 26.0) / 4.0, 0.0, 1.0)
			img.set_pixel(x, y, Color(1, 1, 1, a))
	return ImageTexture.create_from_image(img)


func _build_leaves() -> void:
	_leaf_fx = CPUParticles3D.new()
	_leaf_fx.amount = 90
	_leaf_fx.lifetime = 5.0
	_leaf_fx.local_coords = false
	_leaf_fx.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_leaf_fx.emission_box_extents = Vector3(30, 5, 30)
	_leaf_fx.direction = Vector3(1, -0.15, 0.35)
	_leaf_fx.spread = 20.0
	_leaf_fx.initial_velocity_min = 5.0
	_leaf_fx.initial_velocity_max = 9.0
	_leaf_fx.gravity = Vector3(0, -0.6, 0)
	_leaf_fx.angular_velocity_min = -360.0
	_leaf_fx.angular_velocity_max = 360.0
	_leaf_fx.angle_max = 360.0
	var q := QuadMesh.new()
	q.size = Vector2(0.3, 0.2)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = Tex.circle(32, Color.WHITE)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	q.material = m
	_leaf_fx.mesh = q
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	g.colors = PackedColorArray([Color("8fd16a"), Color("f2c230"), Color("e8834a")])
	_leaf_fx.color_initial_ramp = g
	_leaf_fx.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_leaf_fx.emitting = false
	add_child(_leaf_fx)


func _update_fx(delta: float) -> void:
	var focus: Vector3 = main.rig.focus
	_rain_fx.global_position = focus + Vector3(-3, 22, 0)
	_rain_fx.emitting = rain > 0.05
	_rain_mat.albedo_color.a = 0.5 * clampf(rain, 0.1, 1.0)
	_splash_fx.global_position = focus + Vector3(0, 0.12, 0)
	_splash_fx.emitting = wet > 0.2 and rain > 0.1
	_leaf_fx.global_position = focus + Vector3(-20, 4, 0)
	_leaf_fx.emitting = windy > 0.2
	_rain_snd.volume_db = linear_to_db(maxf(rain, 0.0001)) - 8.0 + linear_to_db(maxf(Game.sfx_volume, 0.001))
	if rain > 0.01 and not _rain_snd.playing and _rain_snd.stream:
		_rain_snd.play()
	var wv := maxf(windy, rain * 0.3)
	_wind_snd.volume_db = linear_to_db(maxf(wv, 0.0001)) - 12.0 + linear_to_db(maxf(Game.sfx_volume, 0.001))
	if wv > 0.01 and not _wind_snd.playing and _wind_snd.stream:
		_wind_snd.play()
	# Occasional friendly thunder during rain
	if rain > 0.7:
		_thunder_cd -= delta
		if _thunder_cd <= 0.0:
			_thunder_cd = rng.randf_range(14.0, 26.0)
			Audio.play("thunder_soft", -6.0, rng.randf_range(0.9, 1.1))
			Fx.shake(0.1)
	# Scooter spray through puddles
	var sc: Scooter = main.scooter
	if wet > 0.4 and absf(sc.speed) > 6.0 and Game.state == Game.State.PLAYING:
		_splash_cd -= delta
		if _splash_cd <= 0.0:
			_splash_cd = rng.randf_range(0.25, 0.6)
			Fx.splat(sc.global_position + sc.forward() * -0.8 + Vector3(0, 0.2, 0), Color(0.75, 0.85, 1.0, 0.8))
			if rng.randf() < 0.3:
				Audio.play("puddle_splash", -10.0, rng.randf_range(0.9, 1.15))
	# Rainbow
	if _rainbow:
		_rainbow_t += delta
		var a := smoothstep(0.0, 3.0, _rainbow_t) * (1.0 - smoothstep(22.0, 26.0, _rainbow_t))
		(_rainbow.material_override as ShaderMaterial).set_shader_parameter("alpha", a * 0.85)
		if _rainbow_t > 26.0:
			_rainbow.queue_free()
			_rainbow = null


func _spawn_rainbow() -> void:
	var cam: Camera3D = main.rig.cam
	var fwd := -cam.global_basis.z
	fwd.y = 0
	fwd = fwd.normalized()
	_rainbow = MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = 38.0
	t.outer_radius = 44.0
	t.rings = 96
	t.ring_segments = 4
	_rainbow.mesh = t
	var m := ShaderMaterial.new()
	var sh := Shader.new()
	sh.code = """shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform float alpha = 0.0;
varying vec3 lp;
void vertex() { lp = VERTEX; }
void fragment() {
	float r = length(lp.xy);
	float k = clamp((r - 38.0) / 6.0, 0.0, 1.0);
	vec3 c = clamp(abs(fract(vec3(k * 0.85) + vec3(0.0, 0.66, 0.33)) * 6.0 - 3.0) - 1.0, 0.0, 1.0);
	c = mix(vec3(1.0), c, 0.8);
	float edge = smoothstep(0.0, 0.15, k) * smoothstep(1.0, 0.85, k);
	ALBEDO = c * 1.2;
	ALPHA = alpha * edge * smoothstep(-2.0, 6.0, lp.y);
}"""
	m.shader = sh
	m.render_priority = 3
	_rainbow.material_override = m
	_rainbow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_rainbow)
	# Stand the ring up (torus is in XZ): rotate so the hoop faces the camera.
	_rainbow.global_position = main.rig.focus + fwd * 55.0 + Vector3(0, -6, 0)
	_rainbow.look_at(_rainbow.global_position + fwd, Vector3.UP)
	_rainbow.rotate_object_local(Vector3.RIGHT, PI * 0.5)
	_rainbow_t = 0.0
	Game.rainbow_bonus = 26.0
	Audio.play("rainbow_chime", -2.0)
	Game.banner.emit("Rainbow!", "+50% tips while it lasts", Color("ff8fb8"))
	_tip("rainbow")

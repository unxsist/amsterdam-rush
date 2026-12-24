class_name DayNight
extends Node3D
## Sun, sky colour, ambient light and fog driven by Game.time_of_day.

var sun: DirectionalLight3D
var fill: DirectionalLight3D
var env: Environment
var world_env: WorldEnvironment

# hour -> [sun colour, sun energy, ambient colour, ambient energy, background, fog colour]
const KEYS := [
	[0.0, Color("8a9be0"), 0.3, Color("4c5aa6"), 0.37, Color("1d2547"), Color("2b3566")],
	[5.0, Color("8a9be0"), 0.3, Color("5560a4"), 0.39, Color("27305a"), Color("39426f")],
	[6.5, Color("ffc49a"), 1.06, Color("b7a9d6"), 0.42, Color("f2c3b0"), Color("ecc9bd")],
	[9.0, Color("ffe9c9"), 1.36, Color("b8c6e4"), 0.5, Color("a9d8ec"), Color("e3ecf2")],
	[13.0, Color("fff0d8"), 1.42, Color("b8c6e4"), 0.5, Color("9fd3ea"), Color("e6eef3")],
	# Golden hour (shifts start at 17:00): honey sun, peachy bounce light,
	# shadows that stay a soft warm lilac rather than grey.
	[16.0, Color("ffd8a4"), 1.46, Color("bcc0e0"), 0.52, Color("bcd8e6"), Color("f2e0d0")],
	[17.5, Color("ffcb8e"), 1.5, Color("b9b6de"), 0.52, Color("f6d0ae"), Color("f7d8bf")],
	[18.7, Color("ffae78"), 1.34, Color("aa9ed0"), 0.46, Color("f4b896"), Color("f2c0a8")],
	[19.8, Color("ff9a72"), 1.0, Color("9a88cc"), 0.42, Color("d98f9c"), Color("d6a3ab")],
	[20.8, Color("b490d8"), 0.5, Color("6f68b8"), 0.39, Color("4a3f7d"), Color("6a5c94")],
	[22.0, Color("8a9be0"), 0.3, Color("4c5aa6"), 0.37, Color("1d2547"), Color("2b3566")],
	[24.0, Color("8a9be0"), 0.3, Color("4c5aa6"), 0.37, Color("1d2547"), Color("2b3566")],
]


var sky_mat: ShaderMaterial
var _cloud_t := 0.0


func _ready() -> void:
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.0
	sun.shadow_blur = 1.2
	sun.directional_shadow_max_distance = 150.0
	sun.directional_shadow_split_1 = 0.06
	sun.directional_shadow_split_2 = 0.16
	sun.directional_shadow_split_3 = 0.42
	sun.directional_shadow_blend_splits = true
	sun.directional_shadow_fade_start = 0.85
	sun.light_angular_distance = 1.2   # soft contact-hardening penumbra (Forward+)
	sun.light_volumetric_fog_energy = 1.4
	add_child(sun)
	fill = DirectionalLight3D.new()
	fill.shadow_enabled = false
	fill.light_energy = 0.12
	fill.light_specular = 0.0
	fill.light_color = Color("ffcfb0")
	fill.rotation = Vector3(deg_to_rad(-35), deg_to_rad(150), 0)
	fill.light_volumetric_fog_energy = 0.0
	add_child(fill)

	sky_mat = ShaderMaterial.new()
	sky_mat.shader = load("res://shaders/sky.gdshader")
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL

	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	# Ambient: the sky's colours (blue from above, warm from the horizon)
	# blended with a hand-tuned tint per time of day.
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.35
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.78
	env.glow_enabled = true
	env.glow_normalized = true
	for i in 7:
		env.set_glow_level(i, [0.0, 0.6, 1.0, 1.0, 0.7, 0.4, 0.0][i])
	env.glow_intensity = 0.7
	env.glow_strength = 1.0
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.0
	env.glow_hdr_scale = 2.0
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = 100.0
	env.fog_depth_end = 260.0
	env.fog_depth_curve = 1.4
	env.fog_density = 0.45
	env.fog_sky_affect = 0.0
	env.fog_aerial_perspective = 0.4
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.32
	env.adjustment_contrast = 1.06
	env.adjustment_brightness = 1.0
	# Screen-space effects (Forward+; the GL fallback ignores them).
	env.ssao_radius = 1.6
	env.ssao_intensity = 1.8
	env.ssao_power = 1.5
	env.ssao_detail = 0.6
	env.ssao_horizon = 0.06
	env.ssao_light_affect = 0.2
	env.ssil_radius = 6.0
	env.ssil_intensity = 1.1
	env.ssil_sharpness = 0.98
	env.ssr_max_steps = 64
	env.ssr_fade_in = 0.12
	env.ssr_fade_out = 2.5
	env.ssr_depth_tolerance = 0.4
	# Golden-hour light shafts between the houses.
	env.volumetric_fog_density = 0.0025
	env.volumetric_fog_albedo = Color("fff1e0")
	env.volumetric_fog_anisotropy = 0.7
	env.volumetric_fog_length = 90.0
	env.volumetric_fog_detail_spread = 2.0
	env.volumetric_fog_ambient_inject = 0.0
	env.volumetric_fog_sky_affect = 0.0
	env.volumetric_fog_temporal_reprojection_enabled = true
	world_env = WorldEnvironment.new()
	world_env.environment = env
	add_child(world_env)
	_build_motes()
	apply_quality()
	Game.graphics_changed.connect(apply_quality)
	_apply(Game.time_of_day)


var motes: GPUParticles3D


## Dust and pollen drifting through the low sun (catches the light, blooms).
func _build_motes() -> void:
	motes = GPUParticles3D.new()
	motes.amount = 160
	motes.lifetime = 9.0
	motes.preprocess = 9.0
	motes.local_coords = false
	motes.visibility_aabb = AABB(Vector3(-60, -10, -60), Vector3(120, 30, 120))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(32, 5, 32)
	pm.gravity = Vector3(0, -0.02, 0)
	pm.direction = Vector3(1, 0.2, 0.3)
	pm.spread = 180.0
	pm.initial_velocity_min = 0.1
	pm.initial_velocity_max = 0.45
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 0.6
	pm.turbulence_noise_scale = 6.0
	pm.scale_min = 0.5
	pm.scale_max = 1.2
	var fade := Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 0))
	fade.add_point(0.2, Color(1, 1, 1, 1))
	fade.add_point(0.8, Color(1, 1, 1, 1))
	fade.set_color(fade.get_point_count() - 1, Color(1, 1, 1, 0))
	var ft := GradientTexture1D.new()
	ft.gradient = fade
	pm.color_ramp = ft
	motes.process_material = pm
	var q := QuadMesh.new()
	q.size = Vector2(0.09, 0.09)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = Tex.soft_dot(32)
	m.albedo_color = Color(1.0, 0.86, 0.6) * 2.2
	q.material = m
	motes.draw_pass_1 = q
	motes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(motes)


func _update_motes() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or motes == null:
		return
	var fwd := -cam.global_transform.basis.z
	fwd.y = 0.0
	var p := cam.global_position + fwd.normalized() * 22.0
	motes.global_position = Vector3(p.x, 3.5, p.z)
	motes.emitting = Game.gfx_quality >= 1 and Game.night < 0.5 and Game.rain < 0.3


## Graphics preset: 2 high, 1 medium, 0 low.
func apply_quality() -> void:
	var q := Game.gfx_quality
	env.ssr_enabled = q >= 1
	env.ssao_enabled = q >= 1
	env.ssil_enabled = q >= 2
	env.volumetric_fog_enabled = q >= 2
	sun.directional_shadow_mode = [DirectionalLight3D.SHADOW_ORTHOGONAL, DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS,
		DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS][clampi(q, 0, 2)]
	sun.directional_shadow_max_distance = 150.0 if q >= 1 else 110.0
	var vp := get_viewport()
	if vp:
		vp.msaa_3d = Viewport.MSAA_4X if q >= 2 else (Viewport.MSAA_2X if q == 1 else Viewport.MSAA_DISABLED)
		vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if q == 0 else Viewport.SCREEN_SPACE_AA_DISABLED


func _process(delta: float) -> void:
	_cloud_t += delta * (1.0 + Game.rain * 2.0)
	_apply(Game.time_of_day)
	_update_motes()


func _sample(t: float) -> Array:
	for i in KEYS.size() - 1:
		var a: Array = KEYS[i]
		var b: Array = KEYS[i + 1]
		if t >= a[0] and t <= b[0]:
			var f := smoothstep(0.0, 1.0, (t - a[0]) / (b[0] - a[0]))
			var out := [t]
			for k in range(1, a.size()):
				if a[k] is Color:
					out.append((a[k] as Color).lerp(b[k], f))
				else:
					out.append(lerpf(a[k], b[k], f))
			return out
	return KEYS[0]


func night_amount(t: float) -> float:
	if t >= 20.0 or t < 5.5:
		if t >= 20.0:
			return smoothstep(20.0, 21.5, t)
		return 1.0 - smoothstep(5.0, 6.5, t)
	return 0.0


func _apply(t: float) -> void:
	var s := _sample(t)
	var r := Game.rain
	sun.light_color = (s[1] as Color).lerp(Color("c9d4e8"), r * 0.6)
	sun.light_energy = s[2] * 1.05 * (1.0 - 0.5 * r)
	env.ambient_light_color = (s[3] as Color).lerp(Color("a8b4cc"), r * 0.5)
	env.ambient_light_energy = s[4] * 0.42 * (1.0 + 0.8 * r)
	env.background_color = s[5]
	env.fog_light_color = s[6]
	# Sky: horizon matches the fog, zenith a deeper blue by day.
	var n0 := night_amount(t)
	var zenith := Color("5a9bd8").lerp(s[5], 0.3).lerp(s[5], n0)
	var horizon: Color = (s[6] as Color).lerp(s[5], 0.25)
	var grey := Color("9aa3b4")
	sky_mat.set_shader_parameter("zenith_color", zenith.lerp(grey.darkened(0.15), r * 0.75))
	sky_mat.set_shader_parameter("horizon_color", horizon.lerp(grey, r * 0.7))
	sky_mat.set_shader_parameter("ground_color", horizon.darkened(0.25))
	sky_mat.set_shader_parameter("sun_color", (s[1] as Color).lerp(Color("c9d4e8"), r * 0.6))
	sky_mat.set_shader_parameter("cloud_light", Color("fff6ec").lerp(s[1], 0.35).lerp(Color("c8ccd6"), r))
	sky_mat.set_shader_parameter("cloud_shade", (s[3] as Color).lerp(Color("8a8f9e"), r * 0.8))
	sky_mat.set_shader_parameter("cloud_cover", lerpf(0.42, 0.95, r))
	sky_mat.set_shader_parameter("cloud_time", _cloud_t)
	sky_mat.set_shader_parameter("night", n0)
	env.volumetric_fog_albedo = (s[1] as Color).lerp(Color.WHITE, 0.5)
	# Sun arcs east -> south -> west; at night it becomes a high moon.
	var day_f := clampf((t - 6.0) / 14.0, 0.0, 1.0)
	var elev := lerpf(28.0, 62.0, sin(day_f * PI))
	var az := lerpf(-70.0, 70.0, day_f) + 200.0
	var n := night_amount(t)
	if n > 0.5:
		elev = 58.0
		az = 160.0
	sun.rotation = Vector3(deg_to_rad(-elev), deg_to_rad(az), 0)
	sun.shadow_opacity = lerpf(1.0, 0.6, n)
	sun.light_specular = lerpf(1.0, 0.15, n)
	Game.night = n
	RenderingServer.global_shader_parameter_set("night_factor", n)
	RenderingServer.global_shader_parameter_set("dusk", smoothstep(16.8, 19.3, t) * (1.0 - n))

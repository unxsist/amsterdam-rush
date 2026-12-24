class_name GarageStage
extends SubViewportContainer
## The 3D showroom inside the garage UI: scooter + rider on a turntable in a
## little studio, own world, own lights, same toon look (outlines included).
## Drag to spin. React with hops, spins and confetti.

var vp: SubViewport
var root: Node3D
var turntable: Node3D
var pivot: Node3D
var cam: Camera3D
var model: Node3D
var rider: Node3D
var _spin := PI * 0.78
var _spin_v := 0.0
var _drag := false
var _hop := 0.0
var _hop_v := 0.0
var _wave := 0.0
var _t := 0.0
var focus := "scooter"     # "scooter" | "rider" — camera framing
var _cam_k := 0.0
var preview_profile := {}
var frame_shift := 0.0     # horizontal framing, fraction of the view width
var zoom := 1.0            # >1 pulls the camera back (full-screen garage)


func _ready() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	vp = SubViewport.new()
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_2X
	vp.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(vp)
	root = Node3D.new()
	vp.add_child(root)
	_build_studio()
	rebuild(Game.profile)


func _build_studio() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("e7cfae")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("d9c9f0")
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.68
	env.tonemap_white = 6.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.15
	env.adjustment_contrast = 1.05
	env.ssao_enabled = true
	env.ssao_radius = 0.8
	env.ssao_intensity = 2.0
	env.glow_enabled = true
	env.glow_intensity = 0.4
	env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)

	var key := DirectionalLight3D.new()
	key.light_color = Color("fff1dc")
	key.light_energy = 1.0
	key.shadow_enabled = true
	key.shadow_blur = 2.0
	key.directional_shadow_max_distance = 20.0
	key.rotation = Vector3(deg_to_rad(-55), deg_to_rad(-35), 0)
	root.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.light_color = Color("b9d4ff")
	rim.light_energy = 0.35
	rim.rotation = Vector3(deg_to_rad(-20), deg_to_rad(150), 0)
	root.add_child(rim)

	# Floor: big soft disc + turntable with a purple rim.
	var floor_mi := MeshInstance3D.new()
	var fm := CylinderMesh.new()
	fm.top_radius = 14.0
	fm.bottom_radius = 14.0
	fm.height = 0.1
	fm.radial_segments = 64
	floor_mi.mesh = fm
	floor_mi.position.y = -0.3
	floor_mi.material_override = Mats.get_mat("plain", Color("d9c6b0"))
	# Back wall with a big sign and some stripes, for a cosy workshop feel.
	var wall := MeshInstance3D.new()
	var wm := BoxMesh.new()
	wm.size = Vector3(30, 12, 0.4)
	wall.mesh = wm
	wall.position = Vector3(0, 5.5, -7.5)
	wall.material_override = Mats.get_mat("plain", Color("e9cfa8"))
	root.add_child(wall)
	for i in 7:
		var stripe := MeshInstance3D.new()
		var stm := BoxMesh.new()
		stm.size = Vector3(0.12, 12, 0.1)
		stripe.mesh = stm
		stripe.position = Vector3(-12 + i * 4.0, 5.5, -7.28)
		stripe.material_override = Mats.get_mat("plain", Color("dfc097"))
		root.add_child(stripe)
	var sign := Label3D.new()
	sign.text = "THE GARAGE"
	sign.font = UIKit.font(700)
	sign.font_size = 160
	sign.pixel_size = 0.006
	sign.outline_size = 36
	sign.modulate = Color.WHITE
	sign.outline_modulate = Color("c98a5e")
	sign.position = Vector3(0, 3.1, -7.15)
	sign.pixel_size = 0.0045
	sign.shaded = false
	sign.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sign.visible = false
	root.add_child(sign)
	root.add_child(floor_mi)
	turntable = Node3D.new()
	root.add_child(turntable)
	var base := MeshInstance3D.new()
	var bm := CylinderMesh.new()
	bm.top_radius = 2.3
	bm.bottom_radius = 2.45
	bm.height = 0.3
	bm.radial_segments = 64
	base.mesh = bm
	base.position.y = -0.15
	base.material_override = Mats.get_mat("plain", Color("fbf1dc"))
	turntable.add_child(base)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 2.3
	tm.outer_radius = 2.55
	tm.rings = 64
	ring.mesh = tm
	ring.position.y = -0.05
	ring.material_override = Mats.get_mat("brand", Brand.ACCENT_3D)
	turntable.add_child(ring)
	# little light bulbs around the rim
	for i in 16:
		var b := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.07
		sm.height = 0.14
		b.mesh = sm
		var a := TAU * i / 16.0
		b.position = Vector3(cos(a) * 2.45, 0.08, sin(a) * 2.45)
		b.material_override = Mats.get_mat("plain", Color("fff3c4"), false, {"emission_day": 0.9})
		turntable.add_child(b)
	# Props for a garage vibe: tyre stack and a cone.
	for k in 3:
		var tyre := MeshInstance3D.new()
		var tt := TorusMesh.new()
		tt.inner_radius = 0.22
		tt.outer_radius = 0.48
		tyre.mesh = tt
		tyre.position = Vector3(-3.6, -0.12 + k * 0.27, -1.6)
		tyre.material_override = Mats.get_mat("plain", Color("33303a"))
		root.add_child(tyre)
	# Workshop wall: two shelves with parcels and paint tins, a pegboard.
	var shelf_col := Color("b98a5e")
	for sy in [2.3, 3.9]:
		var shelf := MeshInstance3D.new()
		var shm := BoxMesh.new()
		shm.size = Vector3(5.5, 0.14, 0.9)
		shelf.mesh = shm
		shelf.position = Vector3(-5.2, sy, -6.8)
		shelf.material_override = Mats.get_mat("plain", shelf_col)
		root.add_child(shelf)
		var rng := RandomNumberGenerator.new()
		rng.seed = int(sy * 10)
		var x := -7.6
		while x < -3.0:
			var item := MeshInstance3D.new()
			var tin := rng.randf() < 0.5
			if tin:
				var cy := CylinderMesh.new()
				cy.top_radius = 0.28
				cy.bottom_radius = 0.28
				cy.height = 0.55
				item.mesh = cy
				item.position = Vector3(x + 0.3, sy + 0.34, -6.7)
				item.material_override = Mats.get_mat("plain", [Brand.ACCENT_3D, Color("4f9df0"), Color("49c06a"), Color("f6b62d"), Color("e8574c")][rng.randi() % 5])
				x += 0.75
			else:
				var bx := BoxMesh.new()
				var w := rng.randf_range(0.6, 1.0)
				bx.size = Vector3(w, rng.randf_range(0.45, 0.8), 0.6)
				item.mesh = bx
				item.position = Vector3(x + w * 0.5, sy + 0.07 + bx.size.y * 0.5, -6.7)
				item.material_override = Mats.get_mat("plain", Color("d9a873"))
				x += w + 0.12
			root.add_child(item)
	var peg := MeshInstance3D.new()
	var pgm := BoxMesh.new()
	pgm.size = Vector3(4.2, 2.6, 0.08)
	peg.mesh = pgm
	peg.position = Vector3(5.4, 3.4, -7.2)
	peg.material_override = Mats.get_mat("plain", Color("f1dfc2"))
	root.add_child(peg)
	for k in 5:
		var tool := MeshInstance3D.new()
		var tb := BoxMesh.new()
		tb.size = Vector3(0.14, rng_len(k), 0.08)
		tool.mesh = tb
		tool.position = Vector3(3.9 + k * 0.75, 3.6, -7.1)
		tool.rotation.z = (k % 2) * 0.25 - 0.12
		tool.material_override = Mats.get_mat("plain", [Color("3b302c"), Brand.ACCENT_3D, Color("8c7f76"), Color("4f9df0"), Color("3b302c")][k])
		root.add_child(tool)
	var cone := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.02
	cm.bottom_radius = 0.32
	cm.height = 0.8
	cone.mesh = cm
	cone.position = Vector3(3.4, 0.1, -1.9)
	cone.material_override = Mats.get_mat("brand", Brand.ACCENT_3D)
	root.add_child(cone)

	pivot = Node3D.new()
	pivot.scale = Vector3.ONE * 1.6
	turntable.add_child(pivot)
	cam = Camera3D.new()
	cam.fov = 28.0
	cam.near = 0.5
	cam.far = 80.0
	root.add_child(cam)
	cam.current = true
	# Toon outlines (same post shader as the game, no blur).
	var post := MeshInstance3D.new()
	var q := QuadMesh.new()
	post.mesh = q
	post.extra_cull_margin = 16384.0
	post.position = Vector3(0, 0, -2)
	var pm := ShaderMaterial.new()
	pm.shader = load("res://shaders/post3d.gdshader")
	pm.render_priority = -128
	pm.set_shader_parameter("dof_enabled", 0.0)
	pm.set_shader_parameter("vignette", 0.0)
	pm.set_shader_parameter("outline_px", 2.0)
	post.material_override = pm
	cam.add_child(post)


func rebuild(p: Dictionary) -> void:
	preview_profile = p.duplicate(true)
	for n in [model, rider]:
		if n:
			n.queue_free()
	var built := Look.build(pivot, preview_profile)
	model = built["model"]
	rider = built["rider"]


func hop(amount := 3.5) -> void:
	_hop_v = amount


func spin(amount := 9.0) -> void:
	_spin_v += amount


func wave() -> void:
	_wave = 1.4


func confetti() -> void:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.amount = 90
	p.lifetime = 2.0
	p.explosiveness = 0.95
	p.direction = Vector3.UP
	p.spread = 55.0
	p.initial_velocity_min = 5.0
	p.initial_velocity_max = 9.0
	p.gravity = Vector3(0, -8, 0)
	p.damping_min = 1.5
	p.damping_max = 3.0
	p.angular_velocity_min = -360.0
	p.angular_velocity_max = 360.0
	p.angle_max = 360.0
	var q := QuadMesh.new()
	q.size = Vector2(0.22, 0.13)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	q.material = m
	p.mesh = q
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.25, 0.5, 0.75, 1.0])
	g.colors = PackedColorArray([Brand.ACCENT, Color("ff5c8a"), Color("27c4b4"), Color("ffc23d"), Color("8b6cff")])
	p.color_initial_ramp = g
	p.position = Vector3(0, 1.0, 0)
	root.add_child(p)
	p.emitting = true
	get_tree().create_timer(2.5).timeout.connect(p.queue_free)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		_drag = event.pressed
		if event.pressed:
			hop(2.0)
	elif event is InputEventScreenTouch:
		_drag = event.pressed
	elif (event is InputEventMouseMotion and _drag) or event is InputEventScreenDrag:
		_spin_v = event.relative.x * 0.6
		_spin += event.relative.x * 0.01


func _process(delta: float) -> void:
	_t += delta
	if not _drag:
		if focus == "rider":
			# Face the camera so the rider isn't hidden behind the box.
			var want := PI + sin(_t * 0.6) * 0.5
			var diff := wrapf(want - _spin, -PI, PI)
			_spin_v = lerpf(_spin_v, diff * 3.0, 1.0 - exp(-4.0 * delta))
		else:
			_spin_v = lerpf(_spin_v, 0.35, 1.0 - exp(-1.5 * delta))
	_spin += _spin_v * delta
	turntable.rotation.y = _spin
	_hop_v -= 18.0 * delta
	_hop = maxf(_hop + _hop_v * delta, 0.0)
	if _hop <= 0.0:
		_hop_v = 0.0
	var sq := clampf(_hop_v * 0.03, -0.12, 0.12)
	pivot.position.y = _hop
	pivot.scale = Vector3(1.6 - sq, 1.6 + sq * 1.5, 1.6 - sq)
	# Rider: idle bob, wave when asked
	_wave = maxf(_wave - delta, 0.0)
	if rider:
		var arm := ModelLib.part(rider, "ArmR")
		var head := ModelLib.part(rider, "Head")
		if arm:
			arm.rotation.z = lerpf(arm.rotation.z, (2.5 + sin(_t * 16.0) * 0.4) if _wave > 0.0 else 0.0, 0.25)
		if head:
			head.rotation.y = sin(_t * 0.8) * 0.25
			head.rotation.z = sin(_t * 1.6) * 0.05
	# Camera framing: whole scooter, or a closer look at the rider.
	_cam_k = lerpf(_cam_k, 1.0 if focus == "rider" else 0.0, 1.0 - exp(-4.0 * delta))
	var look := Vector3(0, lerpf(1.3, 2.0, _cam_k), 0)
	var dist := lerpf(13.0, 9.5, _cam_k) * zoom
	var pitch := deg_to_rad(lerpf(20.0, 14.0, _cam_k))
	cam.position = look + Vector3(0, sin(pitch), cos(pitch)) * dist
	cam.look_at(look, Vector3.UP)
	var aspect := size.x / maxf(size.y, 1.0)
	cam.h_offset = -frame_shift * 2.0 * dist * tan(deg_to_rad(cam.fov * 0.5)) * aspect


func rng_len(k: int) -> float:
	return [1.2, 0.9, 1.4, 1.0, 1.1][k % 5]


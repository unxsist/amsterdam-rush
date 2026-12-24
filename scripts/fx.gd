class_name Fx
## Small shared visual effects: emote bubbles, puffs.

## Emote speech bubble (icon) popping above a character.
static func emote(n: Node3D, name: String, h := 2.3) -> void:
	var root := Node3D.new()
	root.position = Vector3(0, h, 0)
	n.add_child(root)
	var bub := Sprite3D.new()
	bub.texture = Tex.circle(96, Color.WHITE, Color("3a2a22", 0.25), 4.0)
	bub.pixel_size = 0.0075
	_bill(bub)
	bub.render_priority = 3
	root.add_child(bub)
	var tex := Tex.icon("emote_" + name)
	if tex:
		var ic := Sprite3D.new()
		ic.texture = tex
		ic.pixel_size = 0.55 / float(tex.get_width())
		_bill(ic)
		ic.render_priority = 4
		root.add_child(ic)
	else:
		var l := Label3D.new()
		l.text = {"heart": "♥", "music": "♪", "happy": "☺", "star": "★", "wow": "!", "angry": "#", "sweat": "~", "question": "?"}.get(name, "!")
		l.font = UIKit.font(700)
		l.font_size = 56
		l.pixel_size = 0.009
		l.outline_size = 0
		l.modulate = {"heart": Color("ff5c8a"), "music": Color("8b6cff"), "star": Color("ffb92e"), "angry": Color("ff5c5c")}.get(name, Color("3a2a22"))
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.no_depth_test = true
		l.render_priority = 4
		root.add_child(l)
	root.scale = Vector3.ONE * 0.05
	var tw := root.create_tween()
	tw.tween_property(root, "scale", Vector3.ONE / maxf(n.scale.x, 0.01), 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(root, "position:y", h + 0.4, 1.2)
	tw.tween_interval(0.3)
	tw.tween_property(root, "scale", Vector3.ONE * 0.05, 0.15)
	tw.tween_callback(root.queue_free)


static func _bill(s: Sprite3D) -> void:
	s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	s.no_depth_test = true
	s.shaded = false
	s.double_sided = true
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS




static func _tree() -> SceneTree:
	return Engine.get_main_loop() as SceneTree


static func _world() -> Node:
	return _tree().current_scene


## Comic-book pop word in the world ("BONK!", "YUM!", "ZOOM!").
static func comic(pos: Vector3, text: String, col: Color, size := 1.0) -> void:
	var l := Label3D.new()
	l.text = text
	l.font = UIKit.display_font()
	l.font_size = int(110 * size)
	l.pixel_size = 0.012
	l.outline_size = 34
	l.modulate = col
	l.outline_modulate = Color.WHITE
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.render_priority = 6
	_world().add_child(l)
	l.global_position = pos
	l.scale = Vector3.ONE * 0.1
	l.rotation.z = randf_range(-0.25, 0.25)
	var tw := l.create_tween()
	tw.tween_property(l, "scale", Vector3.ONE * 1.15, 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "scale", Vector3.ONE, 0.1)
	tw.parallel().tween_property(l, "position:y", pos.y + 1.2, 0.8).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "modulate:a", 0.0, 0.2)
	tw.parallel().tween_property(l, "outline_modulate:a", 0.0, 0.2)
	tw.tween_callback(l.queue_free)


static func _particles(pos: Vector3, amount: int, lifetime: float, col: Gradient, size: Vector2, mesh_kind := "sphere") -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.amount = amount
	p.lifetime = lifetime
	p.explosiveness = 0.95
	p.local_coords = false
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if mesh_kind == "sphere":
		var m := SphereMesh.new()
		m.radius = size.x * 0.5
		m.height = size.x
		m.radial_segments = 8
		m.rings = 4
		m.material = mat
		p.mesh = m
	else:
		mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		var q := QuadMesh.new()
		q.size = size
		q.material = mat
		if mesh_kind != "quad":
			var tex := Tex.icon(mesh_kind)
			if tex:
				mat.albedo_texture = tex
		p.mesh = q
	p.color_ramp = col
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.4))
	curve.add_point(Vector2(0.2, 1.0))
	curve.add_point(Vector2(1, 0))
	p.scale_amount_curve = curve
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_world().add_child(p)
	p.global_position = pos
	p.emitting = true
	_tree().create_timer(lifetime + 0.5).timeout.connect(p.queue_free)
	return p


static func _grad(a: Color, b: Color) -> Gradient:
	var g := Gradient.new()
	g.set_color(0, a)
	g.set_color(1, b)
	return g


## Soft cartoon dust puff ring (bonks, landings, sharp turns).
static func puff(pos: Vector3, amount := 14, scale_f := 1.0) -> void:
	var p := _particles(pos, amount, 0.7, _grad(Color(1, 0.98, 0.94, 0.95), Color(1, 0.96, 0.9, 0.0)), Vector2(0.7 * scale_f, 0.7 * scale_f))
	p.direction = Vector3(0, 0.15, 0)
	p.spread = 180.0
	p.flatness = 0.85
	p.initial_velocity_min = 2.5 * scale_f
	p.initial_velocity_max = 4.5 * scale_f
	p.damping_min = 5.0
	p.damping_max = 7.0
	p.gravity = Vector3(0, 0.8, 0)


## Food / liquid splat (fragile spills).
static func splat(pos: Vector3, col: Color) -> void:
	var p := _particles(pos, 22, 0.9, _grad(col, Color(col, 0.0)), Vector2(0.25, 0.25))
	p.direction = Vector3.UP
	p.spread = 70.0
	p.initial_velocity_min = 3.0
	p.initial_velocity_max = 6.0
	p.gravity = Vector3(0, -14, 0)


## Coin fountain (big tips / VIP).
static func coins(pos: Vector3, amount := 16) -> void:
	var p := _particles(pos, amount, 1.2, _grad(Color.WHITE, Color(1, 1, 1, 0.0)), Vector2(0.55, 0.55), "coin")
	p.direction = Vector3.UP
	p.spread = 40.0
	p.initial_velocity_min = 6.0
	p.initial_velocity_max = 9.0
	p.gravity = Vector3(0, -16, 0)
	p.angular_velocity_min = -300.0
	p.angular_velocity_max = 300.0


## Little stars circling above a dazed character for `secs`.
static func dizzy(n: Node3D, secs := 1.6, h := 2.4) -> void:
	var root := Node3D.new()
	root.position = Vector3(0, h, 0)
	n.add_child(root)
	for i in 3:
		var s: Node3D
		if ModelLib.has_model("dizzy_star"):
			s = ModelLib.instantiate("dizzy_star")
			s.scale = Vector3.ONE * 1.6
		else:
			var l := Label3D.new()
			l.text = "★"
			l.font_size = 64
			l.pixel_size = 0.008
			l.modulate = Color("ffc23d")
			l.outline_size = 10
			l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			s = l
		var a := TAU * i / 3.0
		s.position = Vector3(cos(a), 0, sin(a)) * 0.45
		root.add_child(s)
	var tw := root.create_tween()
	tw.tween_method(func(t: float): root.rotation.y = t * TAU * 3.0, 0.0, 1.0, secs)
	tw.tween_callback(root.queue_free)
	Audio.play_at("dizzy_tweet", n.global_position, -4.0, randf_range(0.95, 1.15))


## Expanding ring on the ground (pickup / delivery shockwave).
static func ring(pos: Vector3, col: Color, max_r := 4.0) -> void:
	var mi := MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = 0.8
	t.outer_radius = 1.0
	t.rings = 32
	t.ring_segments = 6
	mi.mesh = t
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = col
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_world().add_child(mi)
	mi.global_position = pos + Vector3(0, 0.15, 0)
	mi.scale = Vector3(0.3, 0.15, 0.3)
	var tw := mi.create_tween().set_parallel(true)
	tw.tween_property(mi, "scale", Vector3(max_r, 0.15, max_r), 0.5).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(m, "albedo_color:a", 0.0, 0.5)
	tw.chain().tween_callback(mi.queue_free)


## Screen shake helper (any system can call it).
static func shake(amount: float) -> void:
	var w := _world()
	if w and w.get("rig"):
		w.rig.add_trauma(amount)


## Tiny freeze-frame for heavy impacts (skipped in bot / timescale runs).
static func hitstop(secs := 0.06) -> void:
	if Game.has_arg("--bot") or Game.has_arg("--timescale") or Engine.time_scale < 0.99:
		return
	Engine.time_scale = 0.05
	_tree().create_timer(secs, true, false, true).timeout.connect(func(): Engine.time_scale = 1.0)

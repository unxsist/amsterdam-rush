class_name Pin3D
extends Node3D
## Floating map pin: coloured disc with an icon, optional label, bobbing.

var disc: Sprite3D
var ring: MeshInstance3D
var _ring_mat: ShaderMaterial
var icon_sprite: Sprite3D
var icon_label: Label3D
var label: Label3D
var height := 3.6
var urgent := false
var _t := 0.0
var _base_scale := 1.0
var _popping := false
var _bounce := 0.0


static func make(icon_name: String, color: Color, h := 3.6, scale_f := 1.0) -> Pin3D:
	var p := Pin3D.new()
	p.height = h
	p._base_scale = scale_f
	p._build(icon_name, color)
	return p


func _build(icon_name: String, color: Color) -> void:
	disc = Sprite3D.new()
	disc.texture = Tex.circle(128, Color.WHITE, color, 16.0)
	disc.pixel_size = 0.0125
	_setup_sprite(disc)
	disc.render_priority = 1
	add_child(disc)
	var tex := Tex.icon(icon_name)
	if tex:
		icon_sprite = Sprite3D.new()
		icon_sprite.texture = tex
		icon_sprite.pixel_size = 1.05 / float(tex.get_width())
		_setup_sprite(icon_sprite)
		icon_sprite.render_priority = 2
		add_child(icon_sprite)
	else:
		icon_label = Label3D.new()
		icon_label.text = Tex.glyph(icon_name)
		icon_label.font_size = 64
		icon_label.pixel_size = 0.012
		icon_label.modulate = color.darkened(0.2)
		icon_label.outline_size = 0
		_setup_label(icon_label)
		icon_label.render_priority = 2
		add_child(icon_label)
	ring = MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(2.3, 2.3)
	ring.mesh = q
	_ring_mat = ShaderMaterial.new()
	_ring_mat.shader = load("res://shaders/pin_ring.gdshader")
	_ring_mat.set_shader_parameter("color", color)
	_ring_mat.render_priority = 0
	ring.material_override = _ring_mat
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.visible = false
	add_child(ring)
	label = Label3D.new()
	label.font_size = 52
	label.pixel_size = 0.012
	label.outline_size = 14
	label.modulate = Color.WHITE
	label.outline_modulate = UIKit.NAVY
	label.position = Vector3(0, -1.05, 0)
	_setup_label(label)
	label.font = UIKit.display_font()
	label.render_priority = 3
	add_child(label)
	scale = Vector3.ONE * 0.01


func _setup_sprite(s: Sprite3D) -> void:
	s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	s.no_depth_test = true
	s.shaded = false
	s.double_sided = true
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _setup_label(l: Label3D) -> void:
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.shaded = false
	l.font = load("res://assets/fonts/Fredoka.ttf")


func set_text(t: String) -> void:
	label.text = t


## Cooking progress 0..1 (ring around the pin); negative hides it.
func set_progress(p: float) -> void:
	ring.visible = p >= 0.0
	_ring_mat.set_shader_parameter("progress", clampf(p, 0.0, 1.0))


func set_color(c: Color) -> void:
	disc.texture = Tex.circle(128, Color.WHITE, c, 14.0)
	label.outline_modulate = c.darkened(0.3)


func _ready() -> void:
	var tw := create_tween()
	tw.tween_property(self, "scale", Vector3.ONE * _base_scale, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _process(delta: float) -> void:
	if _popping:
		return
	_t += delta
	# Fade out when the camera gets close (a pin under the camera would
	# otherwise fill the whole screen).
	var cam := get_viewport().get_camera_3d()
	if cam:
		var d := cam.global_position.distance_to(global_position + Vector3(0, height, 0))
		var a := smoothstep(9.0, 15.0, d)
		for n in [disc, icon_sprite, icon_label, label]:
			if n:
				n.modulate.a = a
		ring.visible = ring.visible and a > 0.05
		visible = a > 0.02 or _popping
	var bob := sin(_t * 2.6) * 0.18
	for n in [disc, icon_sprite, icon_label, ring]:
		if n:
			n.position.y = height + bob
	label.position.y = height + bob - 1.0
	if urgent:
		var s := _base_scale * (1.0 + 0.12 * sin(_t * 12.0))
		scale = Vector3.ONE * s
	elif _bounce > 0.0:
		_bounce = maxf(_bounce - delta * 2.5, 0.0)
		scale = Vector3.ONE * _base_scale * (1.0 + 0.35 * sin(_bounce * PI) * _bounce)
	elif scale.x > 0.5:
		scale = Vector3.ONE * _base_scale


func pop() -> void:
	_bounce = 1.0


func pop_out() -> void:
	_popping = true
	var tw := create_tween()
	tw.tween_property(self, "scale", Vector3.ONE * _base_scale * 1.3, 0.08)
	tw.tween_property(self, "scale", Vector3.ONE * 0.01, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(queue_free)

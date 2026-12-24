class_name SettingsPanel
extends Control
## Settings card: volumes, visual toggles, camera, touch buttons, reset.

signal closed

var main: Node
var hud: Node
var card: PanelContainer
var _confirm_reset := false
var _reset_btn: Button


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	var shade := ColorRect.new()
	shade.color = Color(0.18, 0.1, 0.12, 0.5)
	add_child(shade)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var center := CenterContainer.new()
	add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	card = PanelContainer.new()
	card.add_theme_stylebox_override("panel", UISkin.box("slate", 30, Vector4(38, 26, 38, 30), 16))
	center.add_child(card)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	v.custom_minimum_size.x = 560
	card.add_child(v)
	var title := UIKit.display("Settings", 44, Color.WHITE)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title)
	v.add_child(_slider_row("Music", Game.music_volume, func(x: float):
		Game.music_volume = x
		Audio.refresh_music_volume()
		Game.save_profile()))
	v.add_child(_slider_row("Sounds", Game.sfx_volume, func(x: float):
		Game.sfx_volume = x
		Audio.play("pop", -6.0)
		Game.save_profile()))
	v.add_child(_sep())
	v.add_child(_toggle_row("Miniature blur", "Softens the far background", Game.tilt_shift, func(on: bool):
		if main: main.set_tilt_shift(on)
		Game.save_profile()))
	v.add_child(_toggle_row("Cartoon outlines", "Ink lines around everything", Game.outlines, func(on: bool):
		Game.outlines = on
		if main: main.set_outlines(on)
		Game.save_profile()))
	v.add_child(_choice_row("Graphics", "High: reflections, bounce light, light shafts", ["Low", "Medium", "High"], Game.gfx_quality, func(i: int):
		Game.gfx_quality = i
		Game.graphics_changed.emit()
		Game.save_profile()))
	v.add_child(_toggle_row("Chase camera", "Off = fixed overhead view", Game.camera_follow, func(on: bool):
		Game.camera_follow = on
		Game.save_profile()))
	v.add_child(_toggle_row("Direct controls", "Overhead view: push a direction and the scooter goes there", Game.direct_controls, func(on: bool):
		Game.direct_controls = on
		Game.save_profile()))
	v.add_child(_toggle_row("Touch buttons", "On-screen controls for iPad", hud.touch.visible if hud else false, func(on: bool):
		if hud: hud.touch.visible = on))
	v.add_child(_sep())
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	_reset_btn = UIKit.button("Reset progress", UIKit.NAVY, Color.WHITE, 20)
	_reset_btn.pressed.connect(_on_reset)
	row.add_child(_reset_btn)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(sp)
	var done := UIKit.button("Done", UIKit.ACCENT, Color.WHITE, 26)
	done.pressed.connect(close)
	row.add_child(done)
	v.add_child(row)
	visible = false


func _sep() -> Control:
	var c := Control.new()
	c.custom_minimum_size.y = 8
	c.draw.connect(func(): c.draw_line(Vector2(0, 4), Vector2(c.size.x, 4), Color(1, 1, 1, 0.1), 2.0))
	return c


func _slider_row(text: String, value: float, cb: Callable) -> Control:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	var l := UIKit.label(text, 24, Color.WHITE, 700)
	l.custom_minimum_size.x = 130
	row.add_child(l)
	var s := HSlider.new()
	s.min_value = 0.0
	s.max_value = 1.0
	s.step = 0.05
	s.value = value
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.custom_minimum_size.y = 36
	var track := StyleBoxFlat.new()
	track.bg_color = Color(1, 1, 1, 0.15)
	track.set_corner_radius_all(8)
	track.content_margin_top = 8
	track.content_margin_bottom = 8
	var fill := track.duplicate() as StyleBoxFlat
	fill.bg_color = UIKit.ACCENT
	s.add_theme_stylebox_override("slider", track)
	s.add_theme_stylebox_override("grabber_area", fill)
	s.add_theme_stylebox_override("grabber_area_highlight", fill)
	var knob := Image.create(36, 36, false, Image.FORMAT_RGBA8)
	knob.fill(Color(0, 0, 0, 0))
	for y in 36:
		for x in 36:
			var d := Vector2(x - 17.5, y - 17.5).length()
			if d < 17.0:
				knob.set_pixel(x, y, Color.WHITE if d < 13.0 else Brand.ACCENT_DARK)
	var kt := ImageTexture.create_from_image(knob)
	s.add_theme_icon_override("grabber", kt)
	s.add_theme_icon_override("grabber_highlight", kt)
	s.value_changed.connect(cb)
	row.add_child(s)
	var pct := UIKit.label("%d%%" % roundi(value * 100), 20, Color(1, 1, 1, 0.7), 600)
	pct.custom_minimum_size.x = 56
	s.value_changed.connect(func(x: float): pct.text = "%d%%" % roundi(x * 100))
	row.add_child(pct)
	return row


func _toggle_row(text: String, sub: String, on: bool, cb: Callable) -> Control:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -4)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(UIKit.label(text, 22, Color.WHITE, 700))
	v.add_child(UIKit.label(sub, 16, Color(1, 1, 1, 0.6), 600))
	row.add_child(v)
	var t := Toggle.new()
	t.on = on
	t.toggled_to.connect(cb)
	row.add_child(t)
	return row


func _choice_row(text: String, sub: String, options: Array, current: int, cb: Callable) -> Control:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -4)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(UIKit.label(text, 22, Color.WHITE, 700))
	v.add_child(UIKit.label(sub, 16, Color(1, 1, 1, 0.6), 600))
	row.add_child(v)
	var buttons: Array[Button] = []
	for i in options.size():
		var b := UIKit.button(options[i], UIKit.ACCENT if i == current else UIKit.NAVY, Color.WHITE, 18)
		b.custom_minimum_size.x = 92
		row.add_child(b)
		buttons.append(b)
		b.pressed.connect(func():
			for k in buttons.size():
				buttons[k].queue_free()
			var idx := row.get_index()
			var parent := row.get_parent()
			cb.call(i)
			Audio.play("pop", -6.0)
			# rebuild the row so the highlight follows the choice
			var fresh := _choice_row(text, sub, options, i, cb)
			parent.add_child(fresh)
			parent.move_child(fresh, idx)
			row.queue_free())
	return row


func _on_reset() -> void:
	if not _confirm_reset:
		_confirm_reset = true
		_reset_btn.text = "Tap again to reset"
		UIKit.pop(_reset_btn, 1.1)
		return
	_confirm_reset = false
	_reset_btn.text = "Progress reset"
	Game.reset_profile()
	Audio.play("order_expired", -4.0)


func open() -> void:
	visible = true
	_confirm_reset = false
	_reset_btn.text = "Reset progress"
	card.pivot_offset = card.size * 0.5
	card.scale = Vector2(0.85, 0.85)
	modulate.a = 0.0
	var tw := create_tween().set_parallel(true)
	tw.tween_property(self, "modulate:a", 1.0, 0.15)
	tw.tween_property(card, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Audio.play("ui_open")


func close() -> void:
	Audio.play("ui_close")
	visible = false
	closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and (event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel")):
		close()
		get_viewport().set_input_as_handled()


## Chunky pill switch.
class Toggle:
	extends Button
	signal toggled_to(on: bool)
	var on := false
	var _k := 0.0

	func _init() -> void:
		flat = true
		custom_minimum_size = Vector2(86, 48)
		focus_mode = Control.FOCUS_ALL
		pressed.connect(func():
			on = not on
			Audio.play("ui_click", -4.0)
			toggled_to.emit(on))

	func _ready() -> void:
		_k = 1.0 if on else 0.0

	func _process(delta: float) -> void:
		var want := 1.0 if on else 0.0
		if absf(_k - want) > 0.001:
			_k = move_toward(_k, want, delta * 6.0)
			queue_redraw()

	func _draw() -> void:
		var r := Rect2(Vector2(2, 6), Vector2(size.x - 4, size.y - 12))
		var sb := StyleBoxFlat.new()
		sb.set_corner_radius_all(int(r.size.y * 0.5))
		sb.bg_color = Color(1, 1, 1, 0.16).lerp(UIKit.ACCENT, _k)
		if has_focus():
			sb.border_color = Brand.ACCENT
			sb.set_border_width_all(3)
		sb.draw(get_canvas_item(), r)
		var kr := r.size.y * 0.5 - 4
		var x := lerpf(r.position.x + kr + 4, r.end.x - kr - 4, smoothstep(0.0, 1.0, _k))
		var c := Vector2(x, r.get_center().y)
		draw_circle(c + Vector2(0, 2), kr, Color(0, 0, 0, 0.12))
		draw_circle(c, kr, Color.WHITE)

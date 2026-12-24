class_name TitleScreen
extends Control
## Main menu (sheet panel 3): the live city panorama behind, the wordmark on
## the left and a column of dark glass buttons on the right.

var hud: Node
var ride_btn: Button
var logo: Control
var _t := 0.0
var _shown_at := 0.0
var _menu: VBoxContainer
var _modal: Control


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var shade := ColorRect.new()
	add_child(shade)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sm := ShaderMaterial.new()
	var sh := Shader.new()
	# Soft warm vignette: a little darker behind the menu on the right and
	# along the bottom so the white text always reads.
	sh.code = """shader_type canvas_item;
void fragment() {
	float r = smoothstep(0.55, 1.0, UV.x) * 0.38;
	float t = (1.0 - smoothstep(0.0, 0.45, UV.y)) * (1.0 - smoothstep(0.0, 0.6, UV.x)) * 0.22;
	float b = smoothstep(0.8, 1.0, UV.y) * 0.25;
	COLOR = vec4(0.16, 0.11, 0.09, clamp(r + t + b, 0.0, 0.5));
}"""
	sm.shader = sh
	shade.material = sm

	logo = _build_logo()
	add_child(logo)

	_menu = VBoxContainer.new()
	_menu.add_theme_constant_override("separation", 12)
	add_child(_menu)
	ride_btn = UIKit.menu_button("Continue", "play", true, "")
	ride_btn.pressed.connect(func():
		Audio.play("countdown_go", -6.0)
		hud.city_select.call("_ride", Cities.current()["id"]))
	_menu.add_child(ride_btn)
	var cities := UIKit.menu_button("Choose city", "map-trifold")
	cities.pressed.connect(func(): hud.open_city_select())
	_menu.add_child(cities)
	var garage := UIKit.menu_button("Garage", "paint-brush")
	garage.pressed.connect(func(): hud.open_garage("scooter", false))
	_menu.add_child(garage)
	var settings := UIKit.menu_button("Settings", "gear")
	settings.pressed.connect(func(): hud.open_settings())
	_menu.add_child(settings)
	var fresh := UIKit.menu_button("New game", "arrow-counter-clockwise")
	fresh.pressed.connect(_confirm_new_game)
	_menu.add_child(fresh)
	var credits := UIKit.menu_button("Credits", "info")
	credits.pressed.connect(_show_credits)
	_menu.add_child(credits)
	for b in _menu.get_children():
		(b as Control).custom_minimum_size.x = 340

	var hint := UIKit.hint_chip("A", "Enter", "Select")
	add_child(hint)
	hint.name = "Hint"
	resized.connect(_layout)
	visible = false


func _layout() -> void:
	logo.position = Vector2(56, 40)
	_menu.reset_size()
	_menu.position = Vector2(size.x - _menu.size.x - 72, (size.y - _menu.size.y) * 0.5 + 20)
	var hint: Control = get_node("Hint")
	hint.reset_size()
	hint.position = Vector2(size.x - hint.size.x - 72, size.y - hint.size.y - 40)


func _build_logo() -> Control:
	var path := "res://assets/ui/logo_v2.png"
	if not ResourceLoader.exists(path):
		path = "res://assets/ui/logo.png"
	var tr := TextureRect.new()
	tr.texture = load(path)
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT
	tr.size = Vector2(560, 290)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return tr


func refresh_profile() -> void:
	var c := Cities.current()
	var sub := "Shift %d · %s" % [Career.level() + 1, c["name"]]
	_sub_label(ride_btn).text = sub
	(_title_label(ride_btn) as Label).text = "Continue" if Game.shifts_played > 0 else "Start shift"


func _title_label(b: Button) -> Label:
	return b.get_child(0).get_child(1).get_child(0)


func _sub_label(b: Button) -> Label:
	var v := b.get_child(0).get_child(1)
	if v.get_child_count() < 2:
		var l := UIKit.label("", 13, Color(1, 1, 1, 0.82), 600)
		v.add_child(l)
		b.custom_minimum_size.y = 72
	return v.get_child(1)


# --- modals -------------------------------------------------------------------

func _modal_card(title: String, text: String) -> VBoxContainer:
	if _modal:
		_modal.queue_free()
	_modal = Control.new()
	add_child(_modal)
	_modal.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_modal.mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := HUD.blur_backdrop()
	_modal.add_child(bg)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var cc := CenterContainer.new()
	_modal.add_child(cc)
	cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UIKit.paper_style(22, Vector4(34, 26, 34, 28)))
	cc.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	v.custom_minimum_size.x = 460
	p.add_child(v)
	var h := UIKit.label(title, 30, UIKit.INK, 900)
	h.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(h)
	if text != "":
		var t := UIKit.label(text, 18, UIKit.MUTED, 600)
		t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(t)
	UIKit.enter(p, 0.0, 8.0)
	return v


func _close_modal() -> void:
	if _modal:
		_modal.queue_free()
		_modal = null
	ride_btn.grab_focus.call_deferred()


func _confirm_new_game() -> void:
	var v := _modal_card("Start over?", "Your money, upgrades, stars and unlocked cities will be reset. Your look stays.")
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var keep := UIKit.button("Keep playing", UIKit.PAPER, UIKit.INK, 20)
	keep.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	keep.custom_minimum_size.y = 56
	keep.pressed.connect(_close_modal)
	row.add_child(keep)
	var go := UIKit.button("Start over", UIKit.RED, Color.WHITE, 20)
	go.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	go.custom_minimum_size.y = 56
	go.pressed.connect(func():
		Game.reset_profile()
		Game.skip_title = false
		get_tree().reload_current_scene())
	row.add_child(go)
	v.add_child(row)
	keep.grab_focus.call_deferred()


func _show_credits() -> void:
	var v := _modal_card("Credits", "")
	for row in [["Game", "Amsterdam Rush"], ["Engine", "Godot 4"], ["3D models", "Procedural, built in Blender"], ["Voices & sound", "ElevenLabs"], ["Font", "Nunito (OFL)"], ["Icons", "Phosphor (MIT)"]]:
		var r := PanelContainer.new()
		r.add_theme_stylebox_override("panel", UIKit.row_style(12, Vector4(16, 9, 16, 9)))
		var hb := HBoxContainer.new()
		var l := UIKit.label(row[0], 17, UIKit.MUTED, 700)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hb.add_child(l)
		hb.add_child(UIKit.label(row[1], 17, UIKit.INK, 800))
		r.add_child(hb)
		v.add_child(r)
	var ok := UIKit.cta("Thanks!", 22, "heart")
	ok.custom_minimum_size.y = 56
	ok.pressed.connect(_close_modal)
	v.add_child(ok)
	ok.grab_focus.call_deferred()


# --- show / hide --------------------------------------------------------------

func show_title() -> void:
	visible = true
	modulate.a = 1.0
	_shown_at = Time.get_ticks_msec() * 0.001
	_layout()
	logo.pivot_offset = logo.size * 0.5
	logo.scale = Vector2(0.92, 0.92)
	logo.modulate.a = 0.0
	var tw := logo.create_tween().set_parallel(true)
	tw.tween_property(logo, "modulate:a", 1.0, 0.4).set_delay(0.15)
	tw.tween_property(logo, "scale", Vector2.ONE, 0.6).set_delay(0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var i := 0
	for b in _menu.get_children():
		var c := b as Control
		c.modulate.a = 0.0
		c.create_tween().tween_property(c, "modulate:a", 1.0, 0.25).set_delay(0.35 + i * 0.05)
		i += 1
	Audio.set_music("music_title", 1.0)
	refresh_profile()
	ride_btn.grab_focus.call_deferred()


func ready_for_input() -> bool:
	return Time.get_ticks_msec() * 0.001 - _shown_at > 0.6


func hide_title() -> void:
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.4)
	tw.tween_callback(func(): visible = false)


func _process(delta: float) -> void:
	if not visible:
		return
	_t += delta
	if logo.scale.x > 0.99:
		logo.position.y = 40.0 + sin(_t * 1.6) * 3.0


func _unhandled_input(event: InputEvent) -> void:
	if visible and _modal and event.is_action_pressed("pause"):
		_close_modal()
		get_viewport().set_input_as_handled()

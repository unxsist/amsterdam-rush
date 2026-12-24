class_name ShiftResults
extends Control
## End of shift (sheet panel 7): celebrating rider on the left, cream card
## with stars, itemised earnings, total and a big "Next shift" button.

var hud: Node
var card: PanelContainer
var mascot: TextureRect
var _title: Label
var _stars := 0
var _star_k := [0.0, 0.0, 0.0]
var _stars_ctrl: Control
var _rows: VBoxContainer
var _total: Label
var _next: Button
var _unlock: PanelContainer
var _unlock_icon: TextureRect
var _unlock_l: Label
var _t := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	var bg := HUD.blur_backdrop()
	add_child(bg)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mascot = TextureRect.new()
	mascot.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	mascot.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	mascot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(mascot)
	card = PanelContainer.new()
	card.add_theme_stylebox_override("panel", UIKit.paper_style(24, Vector4(40, 30, 40, 30)))
	add_child(card)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.custom_minimum_size.x = 520
	card.add_child(v)
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 16)
	_title = UIKit.label("Great shift!", 40, UIKit.INK, 900)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_title)
	_stars_ctrl = Control.new()
	_stars_ctrl.custom_minimum_size = Vector2(150, 54)
	_stars_ctrl.draw.connect(_draw_stars)
	head.add_child(_stars_ctrl)
	v.add_child(head)
	_rows = VBoxContainer.new()
	_rows.add_theme_constant_override("separation", 0)
	v.add_child(_rows)
	var tot := HBoxContainer.new()
	var tl := UIKit.label("Total", 24, UIKit.INK, 900)
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tot.add_child(tl)
	_total = UIKit.label("", 36, UIKit.INK, 900)
	tot.add_child(_total)
	v.add_child(tot)
	_unlock = PanelContainer.new()
	_unlock.add_theme_stylebox_override("panel", UIKit.row_style(14, Vector4(12, 8, 16, 8)))
	var ur := HBoxContainer.new()
	ur.add_theme_constant_override("separation", 12)
	_unlock_icon = TextureRect.new()
	_unlock_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_unlock_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_unlock_icon.custom_minimum_size = Vector2(44, 44)
	ur.add_child(_unlock_icon)
	var uv := VBoxContainer.new()
	uv.add_theme_constant_override("separation", -3)
	uv.alignment = BoxContainer.ALIGNMENT_CENTER
	uv.add_child(UIKit.caps("Next shift unlocks", 11, UIKit.MUTED))
	_unlock_l = UIKit.label("", 18, UIKit.INK, 800)
	uv.add_child(_unlock_l)
	ur.add_child(uv)
	_unlock.add_child(ur)
	v.add_child(_unlock)
	_next = UIKit.cta("Next shift", 28)
	_next.custom_minimum_size.y = 70
	_next.pressed.connect(_next_shift)
	v.add_child(_next)
	var back := UIKit.hint_chip("B", "Esc", "Back to menu")
	back.mouse_filter = Control.MOUSE_FILTER_STOP
	back.gui_input.connect(func(e):
		if e is InputEventMouseButton and e.pressed:
			_to_menu())
	add_child(back)
	back.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	back.position += Vector2(28, -64)
	resized.connect(_layout)
	visible = false


func _layout() -> void:
	card.reset_size()
	var w := size.x
	var has_mascot := mascot.texture != null
	var cx := w * (0.6 if has_mascot else 0.5)
	card.position = Vector2(cx - card.size.x * 0.5, (size.y - card.size.y) * 0.5)
	mascot.size = Vector2(560, 560)
	mascot.position = Vector2(card.position.x - 540, (size.y - 560) * 0.5 + 30)


func _row(icon_name: String, text: String, value: String, tint := UIKit.INK) -> void:
	var r := HBoxContainer.new()
	r.add_theme_constant_override("separation", 12)
	r.custom_minimum_size.y = 40
	if icon_name == "coin":
		r.add_child(UIKit.icon_rect("coin", 24))
	else:
		r.add_child(UIKit.icon(icon_name, 22, tint))
	var l := UIKit.label(text, 18, UIKit.INK, 700)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	r.add_child(l)
	r.add_child(UIKit.label(value, 20, UIKit.INK, 900))
	_rows.add_child(r)
	var line := ColorRect.new()
	line.color = UIKit.LINE
	line.custom_minimum_size.y = 1
	_rows.add_child(line)


func show_results(s: Dictionary) -> void:
	_stars = int(s["stars"])
	for c in _rows.get_children():
		c.queue_free()
	var tips: float = s.get("tips", 0.0)
	_row("package", "Deliveries completed", str(s["deliveries"]))
	_row("coin", "Earnings", Brand.money(float(s["earned"]) - tips))
	_row("heart", "Tips", Brand.money(tips), UIKit.RED)
	_row("star", "Star bonus", "+" + Brand.money(s["bonus"]), UIKit.GOLD)
	_total.text = Brand.money(float(s["earned"]) + float(s["bonus"]))
	_title.text = ["Shift over", "Nice shift!", "Great shift!", "Legendary!"][_stars]
	var nxt := Career.intro()
	_unlock.visible = not nxt.is_empty()
	if not nxt.is_empty():
		_unlock_icon.texture = Tex.icon(nxt.get("icon", "scooter"))
		_unlock_l.text = nxt.get("title", "").replace("New: ", "")
	var art := "res://assets/ui/rider_cheer.png" if _stars >= 1 else "res://assets/ui/rider_wave.png"
	mascot.texture = load(art) if ResourceLoader.exists(art) else null
	visible = true
	_layout.call_deferred()
	modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.25)
	mascot.scale = Vector2(0.9, 0.9)
	mascot.pivot_offset = Vector2(280, 520)
	tw.parallel().tween_property(mascot, "scale", Vector2.ONE, 0.5).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_star_k = [0.0, 0.0, 0.0]
	for i in 3:
		var t := create_tween()
		t.tween_interval(0.5 + i * 0.35)
		var idx := i
		t.tween_method(func(x: float): _star_k[idx] = x, 0.0, 1.0, 0.35)
		if i < _stars:
			t.tween_callback(func(): Audio.play("five_star" if idx == 2 else "pop", -4.0, 1.0 + idx * 0.12))
	if _stars >= 2:
		get_tree().create_timer(1.6).timeout.connect(func():
			if Audio.has_method("play_jingle"):
				Audio.call("play_jingle", "jingle_rankup"))
	_next.grab_focus.call_deferred()


func _draw_stars() -> void:
	for i in 3:
		var k: float = _star_k[i]
		var lit := i < _stars
		var c := Vector2(24 + i * 50, 28 - (4 if i == 1 else 0))
		var r := (24.0 if i == 1 else 21.0) * (0.4 + 0.6 * k + 0.25 * sin(k * PI))
		UIKit.draw_star(_stars_ctrl, c + Vector2(0, 2), r, Color(0, 0, 0, 0.1))
		UIKit.draw_star(_stars_ctrl, c, r, UIKit.GOLD if lit and k > 0.0 else Color(UIKit.INK, 0.14))


func _process(delta: float) -> void:
	if visible:
		_t += delta
		_stars_ctrl.queue_redraw()
		if mascot.texture:
			mascot.rotation = sin(_t * 2.0) * 0.02


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("pause"):
		_to_menu()
		get_viewport().set_input_as_handled()


func _next_shift() -> void:
	Game.skip_title = true
	get_tree().paused = false
	get_tree().reload_current_scene()


func _to_menu() -> void:
	Game.skip_title = false
	get_tree().paused = false
	get_tree().reload_current_scene()

class_name MechanicCard
extends Control
## New-mechanic tutorial (sheet panel 8): cream card with title + subtitle,
## an illustration on the left, arrow bullets on the right, "Got it!" and page
## dots. Pauses the game until the last page is dismissed.

signal dismissed

const KEYS := {
	"move": ["W A S D", "Left stick", "the joystick"],
	"drift": ["Space", "RB", "Boost"],
	"horn": ["H", "Y", "the horn button"],
}

var card: PanelContainer
var art: PanelContainer
var icon: TextureRect
var kicker: Label
var title_l: Label
var sub_l: Label
var bullets: VBoxContainer
var dots: Control
var go_btn: Button
var _pages: Array = []
var _page := 0
var _t := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	var bg := HUD.blur_backdrop()
	add_child(bg)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var center := CenterContainer.new()
	add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	card = PanelContainer.new()
	card.add_theme_stylebox_override("panel", UIKit.paper_style(24, Vector4(36, 28, 36, 26)))
	center.add_child(card)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	v.custom_minimum_size.x = 760
	card.add_child(v)
	kicker = UIKit.caps("", 12, UIKit.ACCENT)
	kicker.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(kicker)
	title_l = UIKit.label("", 36, UIKit.INK, 900)
	title_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title_l)
	sub_l = UIKit.label("", 19, UIKit.MUTED, 700)
	sub_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(sub_l)
	var gap := Control.new()
	gap.custom_minimum_size.y = 14
	v.add_child(gap)
	var body := HBoxContainer.new()
	body.add_theme_constant_override("separation", 30)
	v.add_child(body)
	art = PanelContainer.new()
	var as_ := UIKit.row_style(18, Vector4(0, 0, 0, 0))
	as_.bg_color = Color("f6dcbf")
	art.add_theme_stylebox_override("panel", as_)
	art.custom_minimum_size = Vector2(300, 220)
	art.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	body.add_child(art)
	icon = TextureRect.new()
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	art.add_child(icon)
	bullets = VBoxContainer.new()
	bullets.add_theme_constant_override("separation", 18)
	bullets.alignment = BoxContainer.ALIGNMENT_CENTER
	bullets.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(bullets)
	var gap2 := Control.new()
	gap2.custom_minimum_size.y = 18
	v.add_child(gap2)
	go_btn = UIKit.cta("Got it!", 24, "")
	go_btn.custom_minimum_size = Vector2(260, 60)
	go_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	go_btn.pressed.connect(_advance)
	v.add_child(go_btn)
	dots = Control.new()
	dots.custom_minimum_size = Vector2(0, 22)
	dots.draw.connect(_draw_dots)
	v.add_child(dots)
	visible = false


func _keys(text: String) -> String:
	var mode := 2 if Game.force_touch or DisplayServer.is_touchscreen_available() else (1 if UIKit.using_pad() else 0)
	for k in KEYS:
		text = text.replace("{%s}" % k, KEYS[k][mode])
	return text


func show_card(level: int, shift_name: String, intro: Dictionary) -> void:
	kicker.text = "Shift %d  ·  %s" % [level + 1, shift_name]
	_pages = [intro]
	_pages.append_array(intro.get("pages", []))
	_page = 0
	_show_page()
	visible = true
	modulate.a = 0.0
	card.pivot_offset = card.size * 0.5
	card.scale = Vector2(0.96, 0.96)
	var tw := create_tween().set_parallel(true)
	tw.tween_property(self, "modulate:a", 1.0, 0.22)
	tw.tween_property(card, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	Audio.play("card_whoosh", -6.0)
	get_tree().create_timer(0.25, true, false, true).timeout.connect(func(): Audio.play("mechanic_unlock", -5.0))


func _show_page() -> void:
	var p: Dictionary = _pages[_page]
	title_l.text = p.get("title", "").replace("New: ", "")
	sub_l.text = p.get("sub", "")
	var key: String = p.get("icon", "scooter")
	var shot := "res://assets/ui/tutorial/%s.jpg" % key
	if ResourceLoader.exists(shot):
		icon.texture = load(shot)
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		icon.custom_minimum_size = Vector2.ZERO
	else:
		var tex := Tex.icon(key)
		if key == "scooter" and ResourceLoader.exists("res://assets/ui/rider_scooter.png"):
			tex = load("res://assets/ui/rider_scooter.png")
		icon.texture = tex if tex else Tex.icon("scooter")
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	for c in bullets.get_children():
		c.queue_free()
	var items: Array = p.get("bullets", [])
	if items.is_empty() and p.has("text"):
		items = [p["text"]]
	for b in items:
		var r := HBoxContainer.new()
		r.add_theme_constant_override("separation", 12)
		var a := UIKit.icon("caret-right", 20, UIKit.ACCENT)
		a.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		r.add_child(a)
		var l := UIKit.label(_keys(b), 20, UIKit.INK, 700)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		r.add_child(l)
		bullets.add_child(r)
	go_btn.text = "Got it!" if _page == _pages.size() - 1 else "Next"
	dots.visible = _pages.size() > 1
	dots.queue_redraw()
	go_btn.grab_focus.call_deferred()


func _advance() -> void:
	if _page < _pages.size() - 1:
		_page += 1
		Audio.play("pop", -10.0)
		var tw := create_tween()
		tw.tween_property(card, "modulate:a", 0.0, 0.1)
		tw.tween_callback(_show_page)
		tw.tween_property(card, "modulate:a", 1.0, 0.16)
	else:
		close()


func _draw_dots() -> void:
	var n := _pages.size()
	var x0 := dots.size.x * 0.5 - (n - 1) * 9.0
	for i in n:
		var on := i == _page
		dots.draw_circle(Vector2(x0 + i * 18.0, 14), 4.5 if on else 3.5, UIKit.ACCENT if on else Color(UIKit.INK, 0.18))


func close() -> void:
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.18)
	tw.tween_callback(func():
		visible = false
		dismissed.emit())


func _process(delta: float) -> void:
	if not visible:
		return
	_t += delta
	card.pivot_offset = card.size * 0.5
	if icon.stretch_mode == TextureRect.STRETCH_KEEP_ASPECT_CENTERED:
		icon.pivot_offset = icon.size * 0.5
		icon.rotation = sin(_t * 2.2) * 0.05
		icon.scale = Vector2.ONE * (0.82 + 0.03 * sin(_t * 4.4))
	else:
		icon.rotation = 0.0
		icon.scale = Vector2.ONE


func _unhandled_input(event: InputEvent) -> void:
	if visible and (event.is_action_pressed("ui_accept") or event.is_action_pressed("pause")):
		_advance()
		get_viewport().set_input_as_handled()

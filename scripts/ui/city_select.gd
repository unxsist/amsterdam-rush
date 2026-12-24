class_name CitySelect
extends Control
## City select (sheet panel 4): a row of portrait cards with a rendered view
## of each city, its stars and a lock until you've collected enough stars.

signal closed

var hud: Node
var _cards: Array[Button] = []
var _row: HBoxContainer
var _info_title: Label
var _info_text: Label
var _ride_btn: Button
var _focused: Dictionary = {}


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	var bg := HUD.blur_backdrop()
	add_child(bg)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var margin := MarginContainer.new()
	add_child(margin)
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right"]:
		margin.add_theme_constant_override("margin_" + side, 64)
	margin.add_theme_constant_override("margin_top", 48)
	margin.add_theme_constant_override("margin_bottom", 36)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 26)
	margin.add_child(v)
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 16)
	v.add_child(head)
	var title := UIKit.label("Choose your city", 40, Color.WHITE, 900)
	title.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.25))
	title.add_theme_constant_override("shadow_offset_y", 2)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	var total := PanelContainer.new()
	total.add_theme_stylebox_override("panel", UIKit.pill_style(Vector4(14, 6, 18, 6)))
	var tr := HBoxContainer.new()
	tr.add_theme_constant_override("separation", 8)
	tr.add_child(UIKit.icon("star", 22, UIKit.GOLD))
	var tl := UIKit.label("", 20, UIKit.INK, 900)
	tl.name = "Total"
	tr.add_child(tl)
	total.add_child(tr)
	total.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	head.add_child(total)
	_row = HBoxContainer.new()
	_row.add_theme_constant_override("separation", 18)
	_row.alignment = BoxContainer.ALIGNMENT_CENTER
	_row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(_row)
	for c in Cities.LIST:
		var card := _card(c)
		_row.add_child(card)
		_cards.append(card)
	# Info strip for the focused city.
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", 20)
	v.add_child(foot)
	var back := UIKit.hint_chip("B", "Esc", "Back")
	back.mouse_filter = Control.MOUSE_FILTER_STOP
	back.gui_input.connect(func(e):
		if e is InputEventMouseButton and e.pressed:
			close())
	back.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	foot.add_child(back)
	var iv := VBoxContainer.new()
	iv.add_theme_constant_override("separation", -2)
	iv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	iv.alignment = BoxContainer.ALIGNMENT_CENTER
	_info_title = UIKit.label("", 24, Color.WHITE, 900)
	_info_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_info_text = UIKit.label("", 17, Color(1, 1, 1, 0.82), 600)
	_info_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	for l in [_info_title, _info_text]:
		l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.3))
		l.add_theme_constant_override("shadow_offset_y", 1)
		iv.add_child(l)
	foot.add_child(iv)
	_ride_btn = UIKit.cta("Ride", 24)
	_ride_btn.custom_minimum_size = Vector2(230, 64)
	_ride_btn.focus_mode = Control.FOCUS_NONE
	_ride_btn.pressed.connect(func():
		if not _focused.is_empty():
			_pick(_focused))
	foot.add_child(_ride_btn)
	visible = false


func _thumb(c: Dictionary) -> Texture2D:
	var p := "res://assets/ui/cities/%s.jpg" % c["id"]
	return load(p) if ResourceLoader.exists(p) else null


func _card(c: Dictionary) -> Button:
	var b := Button.new()
	b.focus_mode = Control.FOCUS_ALL
	b.custom_minimum_size = Vector2(218, 360)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var n := UIKit.paper_style(18, Vector4(8, 8, 8, 12))
	var f := n.duplicate() as StyleBoxFlat
	f.border_color = UIKit.ACCENT
	f.set_border_width_all(4)
	f.shadow_color = Color(0, 0, 0, 0.28)
	f.shadow_size = 22
	f.shadow_offset = Vector2(0, 8)
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", n)
	b.add_theme_stylebox_override("pressed", f)
	b.add_theme_stylebox_override("focus", f)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(v)
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "top", "right"]:
		v.set("offset_" + side, 8 if side != "right" else -8)
	v.offset_bottom = -12
	# Rounded image: the panel's own shape clips the picture.
	var frame := Panel.new()
	var fs := StyleBoxFlat.new()
	fs.bg_color = c.get("sky", UIKit.PAPER_2)
	fs.set_corner_radius_all(12)
	frame.add_theme_stylebox_override("panel", fs)
	frame.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	frame.custom_minimum_size = Vector2(0, 252)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(frame)
	var img := TextureRect.new()
	img.texture = _thumb(c)
	img.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	img.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	img.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(img)
	img.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	img.name = "Img"
	var lock := Control.new()
	lock.name = "Lock"
	lock.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(lock)
	lock.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	lock.draw.connect(func():
		lock.draw_rect(Rect2(Vector2.ZERO, lock.size), Color(0.16, 0.12, 0.1, 0.45))
		var cpos := lock.size * 0.5
		lock.draw_circle(cpos, 30, Color(UIKit.GLASS, 0.9))
		UIKit.draw_icon(lock, "lock-simple", cpos, 30, Color.WHITE))
	var pad := MarginContainer.new()
	pad.add_theme_constant_override("margin_left", 8)
	pad.add_theme_constant_override("margin_right", 8)
	pad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(pad)
	var txt := VBoxContainer.new()
	txt.add_theme_constant_override("separation", 0)
	txt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pad.add_child(txt)
	txt.add_child(UIKit.label(c["name"], 22, UIKit.INK, 900))
	txt.add_child(UIKit.label(c["country"], 14, UIKit.MUTED, 700))
	var sr := HBoxContainer.new()
	sr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var star := UIKit.icon("star", 16, UIKit.GOLD)
	star.name = "Star"
	sr.add_child(star)
	var sl := UIKit.label("", 15, UIKit.INK, 800)
	sl.name = "Stars"
	sr.add_child(sl)
	sr.name = "StarRow"
	sr.add_theme_constant_override("separation", 6)
	txt.add_child(sr)
	b.set_meta("city", c)
	b.set_meta("stars", sl)
	b.set_meta("star_icon", star)
	b.set_meta("lock", lock)
	b.set_meta("img", img)
	b.mouse_entered.connect(func(): b.grab_focus())
	b.focus_entered.connect(func():
		Audio.play("pop", -14.0)
		_focus(c))
	b.pressed.connect(func(): _pick(c))
	return b


func _refresh() -> void:
	(find_child("Total", true, false) as Label).text = "%d" % Game.total_stars()
	for b in _cards:
		var c: Dictionary = b.get_meta("city")
		var open := Game.city_unlocked(c)
		(b.get_meta("lock") as Control).visible = not open
		(b.get_meta("img") as TextureRect).modulate = Color.WHITE if open else Color(0.75, 0.72, 0.7)
		var sl: Label = b.get_meta("stars")
		var si: TextureRect = b.get_meta("star_icon")
		if open:
			sl.text = "%d/18" % Game.city_stars(c["id"])
			si.texture = UIKit.icon_tex("star")
			si.modulate = UIKit.GOLD
		else:
			sl.text = "%d stars to unlock" % int(c.get("unlock", 0))
			si.texture = UIKit.icon_tex("lock-simple")
			si.modulate = UIKit.MUTED


func _focus(c: Dictionary) -> void:
	_focused = c
	var open := Game.city_unlocked(c)
	_info_title.text = c["name"]
	_info_text.text = c["tagline"] if open else "Collect %d more stars to unlock %s" % [int(c.get("unlock", 0)) - Game.total_stars(), c["name"]]
	_ride_btn.disabled = not open
	_ride_btn.text = "Ride" if open else "Locked"
	_ride_btn.modulate.a = 1.0 if open else 0.5


func _pick(c: Dictionary) -> void:
	if Game.city_unlocked(c):
		Audio.play("countdown_go", -4.0)
		_ride(c["id"])
	else:
		Audio.play("bump_soft", -6.0)
		for b in _cards:
			if b.get_meta("city") == c:
				UIKit.pop(b, 0.96)


func _ride(id: String) -> void:
	visible = false
	if id != Cities.current()["id"]:
		# Another city: rebuild the world for it, then go straight to riding.
		Game.profile["city"] = id
		Game.save_profile()
		Game.skip_title = true
		get_tree().reload_current_scene()
		return
	hud.main.start_game()


func open() -> void:
	_refresh()
	visible = true
	modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.2)
	for i in _cards.size():
		UIKit.enter(_cards[i], 0.03 * i, 14.0)
	Audio.play("whoosh", -8.0)
	var cur := Cities.current()
	for b in _cards:
		if b.get_meta("city")["id"] == cur["id"]:
			b.grab_focus.call_deferred()


func close() -> void:
	visible = false
	Audio.play("ui_close")
	closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and (event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel")):
		close()
		get_viewport().set_input_as_handled()

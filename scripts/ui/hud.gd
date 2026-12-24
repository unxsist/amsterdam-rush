class_name HUD
extends CanvasLayer
## Everything on screen. Design rule: ONE clear objective at the top, the box
## at a glance top-left, map top-right, everything else appears only when it
## matters (receipts, new-order pings, coach tips, banners).

var main: Node
var orders: OrderManager
var scooter: Scooter
var objective: Objective

var root: Control
var game_ui: Control
var status: HudWidgets.StatusRow
var objective_tag: HudWidgets.ObjectiveCard
var hotbar: HudWidgets.OrderColumn
var delivery_card: DeliveryCard
var city_badge: CityBadge
var results: ShiftResults
var mechanic_card: MechanicCard
var _controls_card: Control
var shift: Shift
var minimap: Minimap
var banner_box: VBoxContainer
var receipt_layer: Control
var arrows: Control
var speed_lines: Control
var touch: TouchControls
var coach: Coach
var title: TitleScreen
var pause_menu: Control
var garage: Garage
var city_select: CitySelect
var settings: SettingsPanel
var hub_chip: Button
var _garage_from_game := false
var _obj_key := ""
var _obj_angle := 0.0
var _speed_seed := 0.0
var _streak_chip: PanelContainer
var _streak_label: Label


func setup(m: Node) -> void:
	main = m
	scooter = m.scooter


func _ready() -> void:
	layer = 5
	process_mode = Node.PROCESS_MODE_ALWAYS
	orders = main.systems.get("Orders")
	objective = main.systems.get("Objective")
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	game_ui = Control.new()
	game_ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	game_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(game_ui)

	speed_lines = Control.new()
	speed_lines.set_anchors_preset(Control.PRESET_FULL_RECT)
	speed_lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	speed_lines.draw.connect(_draw_speed_lines)
	game_ui.add_child(speed_lines)
	arrows = Control.new()
	arrows.set_anchors_preset(Control.PRESET_FULL_RECT)
	arrows.mouse_filter = Control.MOUSE_FILTER_IGNORE
	arrows.draw.connect(_draw_arrows)
	game_ui.add_child(arrows)

	shift = main.systems.get("Shift")
	_build_layout()
	_build_banners()
	receipt_layer = Control.new()
	receipt_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	receipt_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	game_ui.add_child(receipt_layer)

	touch = TouchControls.new()
	touch.scooter = scooter
	game_ui.add_child(touch)
	touch.visible = Game.force_touch or DisplayServer.is_touchscreen_available()
	coach = Coach.new()
	coach.main = main
	coach.touch = touch.visible
	game_ui.add_child(coach)

	hub_chip = UIKit.button("", UIKit.PEACH, UIKit.INK, 24)
	hub_chip.text = "Tap for the Garage" if touch.visible else "Press G for the Garage"
	hub_chip.icon = Tex.icon("streak")
	hub_chip.add_theme_constant_override("icon_max_width", 34)
	hub_chip.visible = false
	hub_chip.pressed.connect(func(): open_garage("tuning", true))
	game_ui.add_child(hub_chip)
	title = TitleScreen.new()
	title.hud = self
	root.add_child(title)
	_build_pause()
	Game.money_changed.connect(_on_money)
	Game.rank_up.connect(_on_rank_up)
	Game.banner.connect(show_banner)
	Game.hour_changed.connect(_on_hour)
	if orders:
		orders.delivered.connect(_on_delivered)
		orders.offer_added.connect(_on_offer)
		orders.picked.connect(_on_picked)
		orders.expired.connect(func(o): show_banner("Order expired", "%s gave up waiting" % o.restaurant["name"], Color("8395a7")))
		scooter.bumped.connect(func(i: float):
			if i > 3.0:
				hotbar.jostle(i))
	if shift:
		shift.final_rush.connect(func():
			Audio.play("rush_start")
			show_banner("Final rush!", "30 seconds left, go go go!", UIKit.RED))
		shift.star_earned.connect(func(n: int):
			Audio.play("five_star", -2.0)
			show_banner("Star %d earned!" % n, ("Next target: %s" % Brand.price(shift.next_target())) if n < 3 else "All three stars, legend!", UIKit.NAVY_SOFT))
		shift.finished.connect(_on_shift_finished)
	if objective:
		objective.changed.connect(_on_objective)
	if orders:
		orders.tip_requested.connect(func(k: String): coach.event_tip(k))
	scooter.drift_boost.connect(_on_boost)
	game_ui.visible = false


# --- construction -------------------------------------------------------------

func _build_layout() -> void:
	# Top-left: the objective card (+ streak chip under it)
	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 10)
	left.position = Vector2(24, 22)
	left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	game_ui.add_child(left)
	objective_tag = HudWidgets.ObjectiveCard.new()
	objective_tag.objective = objective
	objective_tag.scooter = scooter
	objective_tag.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	left.add_child(objective_tag)
	_streak_chip = PanelContainer.new()
	_streak_chip.add_theme_stylebox_override("panel", UIKit.row_style(14, Vector4(10, 5, 14, 5), UIKit.ACCENT))
	var sr := HBoxContainer.new()
	sr.add_theme_constant_override("separation", 6)
	sr.add_child(UIKit.icon("star", 18, Color.WHITE))
	_streak_label = UIKit.label("", 16, Color.WHITE, 800)
	sr.add_child(_streak_label)
	_streak_chip.add_child(sr)
	_streak_chip.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_streak_chip.visible = false
	left.add_child(_streak_chip)
	city_badge = CityBadge.new()
	city_badge.visible = false
	game_ui.add_child(city_badge)
	# Top-right: timer · money/stars · battery
	status = HudWidgets.StatusRow.new()
	status.shift = shift
	status.scooter = scooter
	game_ui.add_child(status)
	# Right edge: orders in the box
	hotbar = HudWidgets.OrderColumn.new()
	hotbar.orders = orders
	game_ui.add_child(hotbar)
	# Bottom-right: minimap
	minimap = Minimap.new()
	minimap.setup(main)
	game_ui.add_child(minimap)
	delivery_card = DeliveryCard.new()
	game_ui.add_child(delivery_card)
	results = ShiftResults.new()
	results.hud = self


func _on_shift_finished(summary: Dictionary) -> void:
	Game.set_state(Game.State.PAUSED)
	pause_menu.visible = false
	results.show_results(summary)


func _build_banners() -> void:
	banner_box = VBoxContainer.new()
	banner_box.alignment = BoxContainer.ALIGNMENT_BEGIN
	banner_box.add_theme_constant_override("separation", 8)
	banner_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	banner_box.custom_minimum_size = Vector2(640, 0)
	game_ui.add_child(banner_box)
	banner_box.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	banner_box.position += Vector2(-320, 22)


static func blur_backdrop() -> ColorRect:
	var r := ColorRect.new()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/ui_blur.gdshader")
	r.material = m
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


func _build_pause() -> void:
	pause_menu = Control.new()
	pause_menu.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(pause_menu)
	pause_menu.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var shade := blur_backdrop()
	pause_menu.add_child(shade)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 14)
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	pause_menu.add_child(col)
	col.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UIKit.paper_style(22, Vector4(26, 22, 26, 26)))
	col.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.custom_minimum_size = Vector2(400, 0)
	p.add_child(v)
	var h := UIKit.label("Paused", 34, UIKit.INK, 900)
	h.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(h)
	var sp := Control.new()
	sp.custom_minimum_size.y = 4
	v.add_child(sp)
	var resume := UIKit.row_button("Resume", "play", true)
	resume.name = "Resume"
	resume.pressed.connect(func(): toggle_pause())
	v.add_child(resume)
	var g := UIKit.row_button("Garage", "paint-brush")
	g.pressed.connect(func():
		pause_menu.visible = false
		open_garage("scooter", true))
	v.add_child(g)
	var s := UIKit.row_button("Settings", "gear")
	s.pressed.connect(func(): open_settings())
	v.add_child(s)
	var c := UIKit.row_button("Controls", "game-controller")
	c.pressed.connect(func(): _show_controls())
	v.add_child(c)
	var rs := UIKit.row_button("Restart shift", "arrow-counter-clockwise")
	rs.pressed.connect(func():
		get_tree().paused = false
		Game.skip_title = true
		get_tree().reload_current_scene())
	v.add_child(rs)
	var home := UIKit.row_button("Return to menu", "house")
	home.pressed.connect(func():
		Game.save_profile()
		get_tree().paused = false
		Game.skip_title = false
		get_tree().reload_current_scene())
	v.add_child(home)
	var stats := UIKit.label("", 17, Color(1, 1, 1, 0.9), 700)
	stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	stats.name = "Stats"
	stats.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.4))
	stats.add_theme_constant_override("shadow_offset_y", 2)
	col.add_child(stats)
	col.resized.connect(func(): col.position = (root.size - col.size) * 0.5)
	pause_menu.visible = false
	_controls_card = _build_controls_card()
	root.add_child(_controls_card)
	root.add_child(results)
	mechanic_card = MechanicCard.new()
	root.add_child(mechanic_card)
	garage = Garage.new()
	root.add_child(garage)
	garage.closed.connect(_on_garage_closed)
	city_select = CitySelect.new()
	city_select.hud = self
	root.add_child(city_select)
	city_select.closed.connect(func():
		if Game.state == Game.State.TITLE:
			title.visible = true
			title.ride_btn.grab_focus())
	settings = SettingsPanel.new()
	settings.main = main
	settings.hud = self
	root.add_child(settings)


func _build_controls_card() -> Control:
	var o := Control.new()
	o.mouse_filter = Control.MOUSE_FILTER_STOP
	o.process_mode = Node.PROCESS_MODE_ALWAYS
	o.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var cc := CenterContainer.new()
	o.add_child(cc)
	cc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UIKit.paper_style(22, Vector4(30, 24, 30, 26)))
	cc.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.custom_minimum_size.x = 440
	p.add_child(v)
	var h := UIKit.label("Controls", 30, UIKit.INK, 900)
	h.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(h)
	for row in [["Ride", "W A S D / Arrows", "Left stick"], ["Drift & boost", "Space", "RB"], ["Brake", "S", "LT"], ["Honk", "H", "Y"], ["Garage at a hub", "G", "LB"], ["Pause", "Esc", "Start"]]:
		var r := PanelContainer.new()
		r.add_theme_stylebox_override("panel", UIKit.row_style(12, Vector4(16, 10, 16, 10)))
		var hb := HBoxContainer.new()
		var l := UIKit.label(row[0], 18, UIKit.INK, 800)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hb.add_child(l)
		hb.add_child(UIKit.label(row[2] if UIKit.using_pad() else row[1], 17, UIKit.MUTED, 700))
		r.add_child(hb)
		v.add_child(r)
	var close := UIKit.cta("Got it", 22, "")
	close.pressed.connect(func(): o.visible = false)
	v.add_child(close)
	o.visible = false
	return o


func _show_controls() -> void:
	_controls_card.visible = true
	UIKit.enter(_controls_card, 0.0, 8.0)


func open_garage(tab := "scooter", from_game := false) -> void:
	_garage_from_game = from_game
	if from_game and Game.state == Game.State.PLAYING:
		Game.set_state(Game.State.PAUSED)
	title.visible = false
	garage.open(tab, from_game)


func _on_garage_closed() -> void:
	if Game.state == Game.State.TITLE:
		title.visible = true
		title.refresh_profile()
		title.ride_btn.grab_focus()
	elif _garage_from_game:
		pause_menu.visible = false
		Game.set_state(Game.State.PLAYING)


func _at_hub() -> bool:
	if orders == null:
		return false
	for h in orders.hubs:
		if scooter.global_position.distance_to(h["zone"]) < OrderManager.HUB_R + 1.5 and absf(scooter.speed) < 4.0:
			return true
	return false


func open_city_select() -> void:
	title.visible = false
	city_select.open()


func open_settings() -> void:
	settings.open()


# --- title & pause --------------------------------------------------------------

func show_title() -> void:
	title.show_title()
	game_ui.visible = false
	if minimap and minimap.overlay:
		minimap.overlay.visible = false


func hide_title() -> void:
	title.hide_title()
	game_ui.visible = true
	game_ui.modulate.a = 0.0
	var tw := game_ui.create_tween()
	tw.tween_property(game_ui, "modulate:a", 1.0, 0.5)
	if minimap and minimap.overlay:
		minimap.overlay.visible = true
	touch.visible = Game.force_touch or DisplayServer.is_touchscreen_available()
	show_banner(Cities.current()["name"], "Shift %d · %s" % [Career.level() + 1, Career.shift_name()], UIKit.ACCENT)
	await get_tree().create_timer(0.9).timeout
	# New mechanic for this shift? Show the intro card (once per level).
	var intro := Career.intro()
	var key := "intro_%d" % Career.level()
	if not intro.is_empty() and not (key in Game.profile.get("seen", [])) and not Game.has_arg("--bot") and not Game.has_arg("--shot"):
		Game.set_state(Game.State.PAUSED)
		mechanic_card.show_card(Career.level(), Career.shift_name(), intro)
		await mechanic_card.dismissed
		var seen: Array = Game.profile.get("seen", [])
		seen.append(key)
		Game.profile["seen"] = seen
		Game.save_profile()
		Game.set_state(Game.State.PLAYING)
	coach.begin()


func toggle_pause() -> void:
	if Game.state == Game.State.PLAYING:
		Game.set_state(Game.State.PAUSED)
		pause_menu.visible = true
		(pause_menu.find_child("Resume", true, false) as Button).grab_focus()
		var stats := pause_menu.find_child("Stats", true, false) as Label
		stats.text = "Shift %d · %s" % [Career.level() + 1, Cities.current()["name"]]
		Audio.play("ui_open")
	elif Game.state == Game.State.PAUSED:
		Game.set_state(Game.State.PLAYING)
		pause_menu.visible = false
		Audio.play("ui_close")


func _unhandled_input(event: InputEvent) -> void:
	if Game.state == Game.State.TITLE or garage.visible or settings.visible or city_select.visible:
		return
	if event.is_action_pressed("garage") and Game.state == Game.State.PLAYING and _at_hub():
		open_garage("tuning", true)
		get_viewport().set_input_as_handled()
		return
	if event.is_action_pressed("pause"):
		toggle_pause()
	elif event.is_action_pressed("camera_toggle") and Game.state == Game.State.PLAYING:
		Game.camera_follow = not Game.camera_follow
		show_banner("Camera: " + ("Chase" if Game.camera_follow else "Overhead"), "", Color("3d6fd1"))


# --- live updates -----------------------------------------------------------------

func _process(delta: float) -> void:
	if Game.state == Game.State.TITLE:
		return
	if Game.streak >= 2:
		_streak_chip.visible = true
		_streak_label.text = "Streak ×%d  +%d%% tips" % [Game.streak, mini(Game.streak - 1, 10) * 10]
	else:
		_streak_chip.visible = false
	status.position = Vector2(root.size.x - status.size.x - 24.0, 22.0)
	hotbar.position = Vector2(root.size.x - hotbar.size.x - 24.0, 92.0)
	var mm_bottom := 28.0 + (190.0 if touch.visible else 0.0)
	minimap.position = Vector2(root.size.x - minimap.size.x - 30.0, root.size.y - minimap.size.y - mm_bottom)
	city_badge.position = Vector2((root.size.x - city_badge.size.x) * 0.5, 22.0)
	arrows.queue_redraw()
	speed_lines.queue_redraw()
	var hub := _at_hub() and Game.state == Game.State.PLAYING
	if hub and not hub_chip.visible:
		hub_chip.visible = true
		hub_chip.reset_size()
		UIKit.pop(hub_chip, 1.15)
		Audio.play("pop", -8.0)
	elif not hub:
		hub_chip.visible = false
	if hub_chip.visible:
		hub_chip.position = Vector2((root.size.x - hub_chip.size.x) * 0.5, root.size.y - 240.0)


func _on_objective(g: Dictionary) -> void:
	if g["key"] == _obj_key:
		return
	_obj_key = g["key"]
	if g["kind"] != Objective.K.NONE and Game.state == Game.State.PLAYING:
		Audio.play("whoosh", -12.0)


func _on_money(_amount: float, delta: float) -> void:
	if delta < 0.0:
		UIKit.pop(status, 0.96)


func _on_hour(h: int) -> void:
	if h == 12:
		_rush_banner("Lunch Rush!")
	elif h == 18:
		_rush_banner("Dinner Rush!")
	elif h == 21:
		show_banner("Night falls", "Lamps on, %s is glowing" % Cities.current()["name"], Color("8b6cff"))
	elif h == 7:
		show_banner("Good morning, %s" % Cities.current()["name"], "Day %d" % Game.day, Color("ffc23d"))


func _rush_banner(text: String) -> void:
	Audio.play("rush_start")
	show_banner(text, "Orders pouring in. Bigger tips!", Color("ff5c5c"))


# --- notifications ------------------------------------------------------------------

func _on_offer(_o: OrderManager.Order) -> void:
	pass


func _on_picked(o: OrderManager.Order) -> void:
	# Food icon flies from the restaurant into the box slot.
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var from := cam.unproject_position(scooter.global_position + Vector3(0, 2.5, 0))
	var slot := orders.carried.find(o)
	_fly_icon(o.food, from, hotbar.slot_center(slot), 0.55, 64.0)


func _fly_icon(icon: String, from: Vector2, to: Vector2, dur: float, sz: float, on_arrive := Callable()) -> void:
	var tex := Tex.icon(icon)
	if tex == null:
		return
	var tr := TextureRect.new()
	tr.texture = tex
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.size = Vector2(sz, sz)
	tr.pivot_offset = tr.size * 0.5
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	receipt_layer.add_child(tr)
	tr.position = from - tr.size * 0.5
	var mid := (from + to) * 0.5 + Vector2(0, -120)
	var tw := tr.create_tween()
	tw.tween_method(func(t: float):
		var a := from.lerp(mid, t)
		var b := mid.lerp(to, t)
		tr.position = a.lerp(b, t) - tr.size * 0.5
		tr.scale = Vector2.ONE * lerpf(1.3, 0.7, t)
		tr.rotation = sin(t * PI) * 0.6, 0.0, 1.0, dur).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		if on_arrive.is_valid():
			on_arrive.call()
		tr.queue_free())


# --- delivery receipt ------------------------------------------------------------------

func _on_delivered(o: OrderManager.Order, r: Dictionary) -> void:
	delivery_card.show_result(o.customer, r["total"], int(r["stars"]), root.size, float(r["tip"]), o.food)
	# Coins fly from the customer's door into the wallet.
	var cam := get_viewport().get_camera_3d()
	if cam:
		var from := cam.unproject_position(o.address["door"] + Vector3(0, 2.0, 0))
		var to := status.coin.global_position + status.coin.size * 0.5
		var n := clampi(int(r["total"]), 4, 10)
		get_tree().create_timer(0.7).timeout.connect(func(): Audio.play("cash_register", -8.0))
		for i in n:
			var delay := i * 0.06
			get_tree().create_timer(delay).timeout.connect(func():
				var jitter := Vector2(randf_range(-40, 40), randf_range(-30, 30))
				_fly_icon("coin", from + jitter, to, 0.65, 40.0, func():
					Audio.play("ui_coin", -12.0, randf_range(0.95, 1.15))
					UIKit.pop(status, 1.04)))


func _draw_star(c: Control, lit: bool) -> void:
	var ctr := c.size * 0.5
	var pts := PackedVector2Array()
	for i in 10:
		var a := TAU * i / 10.0 - PI * 0.5
		var r := 21.0 if i % 2 == 0 else 9.5
		pts.append(ctr + Vector2(cos(a), sin(a)) * r)
	var shadow := PackedVector2Array()
	for q in pts:
		shadow.append(q + Vector2(0, 3))
	c.draw_colored_polygon(shadow, Color(0.2, 0.1, 0.05, 0.15))
	c.draw_colored_polygon(pts, Color("ffc23d") if lit else Color("eadfd2"))
	if lit:
		var inner := PackedVector2Array()
		for q in pts:
			inner.append(ctr + (q - ctr) * 0.55 + Vector2(-2, -3))
		c.draw_colored_polygon(inner, Color("ffe08a"))


# --- edge arrows ----------------------------------------------------------------

func _draw_arrows() -> void:
	if orders == null or Game.state == Game.State.TITLE:
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var targets := []
	var main_key: String = objective.current.get("key", "") if objective else ""
	if objective and objective.has_target():
		targets.append([objective.current["target"], objective.current["color"], objective.current["icon"], true])
	for o in orders.carried:
		if main_key != "d%d" % o.id:
			targets.append([o.address["zone"], o.color, o.food, false])
	var vp := arrows.size
	var margin := 80.0
	var center := vp * 0.5
	for t in targets:
		var big: bool = t[3]
		var wp: Vector3 = t[0] + Vector3(0, 1.0, 0)
		var behind := cam.is_position_behind(wp)
		var sp := cam.unproject_position(wp)
		var inside := not behind and sp.x > margin and sp.x < vp.x - margin and sp.y > margin + 90 and sp.y < vp.y - margin
		if inside:
			continue
		var dir := sp - center
		if behind:
			dir = -dir
		if dir.length() < 1.0:
			dir = Vector2(0, 1)
		dir = dir.normalized()
		var k := minf(absf((vp.x * 0.5 - margin) / maxf(absf(dir.x), 0.001)), absf((vp.y * 0.5 - margin) / maxf(absf(dir.y), 0.001)))
		var p := center + dir * k
		var col: Color = t[1]
		var r := 24.0 if big else 17.0
		var side := Vector2(-dir.y, dir.x)
		var tip := p + dir * (r + 11.0)
		# glass disc + small white pointer; order colour as a thin ring
		arrows.draw_colored_polygon(PackedVector2Array([tip, p + dir * (r - 1) + side * 7.0, p + dir * (r - 1) - side * 7.0]), Color(1, 1, 1, 0.9))
		arrows.draw_circle(p, r + 2.0, Color(UIKit.GLASS, 0.78))
		arrows.draw_arc(p, r - 1.0, 0, TAU, 40, Color(col, 0.95) if not big else Color.WHITE, 2.0, true)
		arrows.draw_circle(p, r - 4.0, UIKit.PAPER)
		var tex := Tex.icon(t[2])
		if tex:
			var isz := r * 1.35
			arrows.draw_texture_rect(tex, Rect2(p - Vector2(isz, isz) * 0.5, Vector2(isz, isz)), false)


func _draw_speed_lines() -> void:
	var boost := scooter.boost_time > 0.0
	var sf := scooter.speed_frac()
	if not boost and sf < 1.02:
		return
	var a := 0.45 if boost else 0.18
	var vp := speed_lines.size
	var c := vp * 0.5
	var t := Time.get_ticks_msec() * 0.001
	var rng := RandomNumberGenerator.new()
	rng.seed = int(t * 14.0)
	for i in 26:
		var ang := rng.randf() * TAU
		var dir := Vector2(cos(ang), sin(ang))
		var r0 := vp.length() * rng.randf_range(0.36, 0.44)
		var r1 := r0 + rng.randf_range(60.0, 180.0)
		speed_lines.draw_line(c + dir * r0, c + dir * r1, Color(1, 1, 1, a * rng.randf_range(0.4, 1.0)), rng.randf_range(2.0, 5.0), true)


# --- banners --------------------------------------------------------------------

func show_banner(text: String, sub: String, col: Color) -> void:
	# Quiet event toast: glass chip, coloured dot + caps kicker, one line.
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UIKit.pill_style(Vector4(16, 9, 22, 10)))
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	p.add_child(row)
	var dot := Control.new()
	dot.custom_minimum_size = Vector2(10, 10)
	dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	dot.draw.connect(func(): dot.draw_circle(Vector2(5, 5), 5, col.lightened(0.15)))
	row.add_child(dot)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -3)
	v.add_child(UIKit.label(text, 21, UIKit.INK, 900))
	if sub != "":
		v.add_child(UIKit.label(sub, 15, UIKit.MUTED, 700))
	row.add_child(v)
	banner_box.add_child(p)
	p.modulate.a = 0.0
	var tw := p.create_tween()
	tw.tween_property(p, "modulate:a", 1.0, 0.2)
	tw.tween_interval(2.8)
	tw.tween_property(p, "modulate:a", 0.0, 0.35)
	tw.tween_callback(p.queue_free)

func _on_boost(level: int) -> void:
	if level >= 2:
		var cam := get_viewport().get_camera_3d()
		if cam:
			var l := UIKit.outlined(UIKit.label("SUPER BOOST!", 40, Brand.ACCENT, 700), Color.WHITE, 12)
			receipt_layer.add_child(l)
			var sp := cam.unproject_position(scooter.global_position + Vector3(0, 3.5, 0))
			l.position = sp - Vector2(130, 30)
			l.pivot_offset = Vector2(130, 30)
			l.scale = Vector2(0.5, 0.5)
			var tw := l.create_tween()
			tw.tween_property(l, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(l, "position:y", sp.y - 90, 0.8)
			tw.tween_property(l, "modulate:a", 0.0, 0.25)
			tw.tween_callback(l.queue_free)


func _on_rank_up(rank: int) -> void:
	if Audio.has_method("play_jingle"):
		Audio.call("play_jingle", "jingle_rankup")
	else:
		Audio.play("rank_up")
	var r: Dictionary = Data.RANKS[rank]
	show_banner("Rank up: %s!" % r["name"], r["perk"], Color("8b6cff"))
	_confetti()
	scooter.celebrate()
	if rank >= 5:
		Game.set_look("paint", "gold")


func _confetti() -> void:
	var p := CPUParticles2D.new()
	p.position = Vector2(root.size.x * 0.5, -20)
	p.amount = 140
	p.lifetime = 2.8
	p.one_shot = true
	p.explosiveness = 0.9
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(root.size.x * 0.45, 10)
	p.direction = Vector2(0, 1)
	p.spread = 30
	p.initial_velocity_min = 150
	p.initial_velocity_max = 420
	p.gravity = Vector2(0, 380)
	p.angular_velocity_min = -400
	p.angular_velocity_max = 400
	p.scale_amount_min = 7
	p.scale_amount_max = 14
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.25, 0.5, 0.75, 1.0])
	g.colors = PackedColorArray([Brand.ACCENT, Color("ff5c8a"), Color("27c4b4"), Color("ffc23d"), Color("8b6cff")])
	p.color_initial_ramp = g
	root.add_child(p)
	p.emitting = true
	Audio.play("confetti", -6.0)
	get_tree().create_timer(3.2).timeout.connect(p.queue_free)

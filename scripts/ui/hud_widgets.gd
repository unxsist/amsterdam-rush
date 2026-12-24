class_name HudWidgets
## Gameplay HUD from the approved sheet (panel 1):
##  * ObjectiveCard  – cream card top-left: DELIVER/PICK UP tag, place, distance,
##                     food icon with a direction arrow badge
##  * StatusRow      – cream pills top-right: timer · money + stars · battery
##  * OrderColumn    – cream pills down the right edge: food + freshness bar
## Minimap (cream rim) bottom-right, hint chip bottom-left.


class ObjectiveCard:
	extends PanelContainer
	var objective: Objective
	var scooter: Scooter
	var tag_l: Label
	var tag_p: PanelContainer
	var place_l: Label
	var dist_l: Label
	var food: Control
	var _angle := 0.0
	var _key := ""

	func _ready() -> void:
		add_theme_stylebox_override("panel", UIKit.pill_style(Vector4(16, 12, 14, 12)))
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		custom_minimum_size.x = 250
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		add_child(row)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 4)
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(v)
		tag_p = UIKit.tag("DELIVER")
		tag_l = tag_p.get_child(0) as Label
		v.add_child(tag_p)
		var r2 := HBoxContainer.new()
		r2.add_theme_constant_override("separation", 8)
		v.add_child(r2)
		r2.add_child(UIKit.icon("map-pin", 24, UIKit.INK))
		var v2 := VBoxContainer.new()
		v2.add_theme_constant_override("separation", -6)
		place_l = UIKit.label("", 15, UIKit.INK, 700)
		dist_l = UIKit.label("", 28, UIKit.INK, 900)
		v2.add_child(place_l)
		v2.add_child(dist_l)
		r2.add_child(v2)
		food = Control.new()
		food.custom_minimum_size = Vector2(76, 76)
		food.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		food.draw.connect(_draw_food)
		row.add_child(food)

	func _draw_food() -> void:
		var g := objective.current if objective else {}
		var tex := Tex.icon(g.get("icon", "scooter"))
		if tex:
			food.draw_texture_rect(tex, Rect2(Vector2(0, 8), Vector2(66, 66)), false)
		if objective and objective.has_target():
			# direction badge (top-right of the food icon)
			var c := Vector2(60, 16)
			food.draw_circle(c, 15, UIKit.INK)
			var f := Vector2(0, -1).rotated(_angle)
			var s := Vector2(-f.y, f.x)
			food.draw_colored_polygon(PackedVector2Array([c + f * 9, c - f * 5 + s * 7, c - f * 1.5, c - f * 5 - s * 7]), Color.WHITE)

	func _process(delta: float) -> void:
		if objective == null:
			return
		var g := objective.current
		visible = g.has("title")
		if not visible:
			return
		var kind: int = g.get("kind", 0)
		var o = g.get("order")
		var tag_text := "FREE RIDE"
		var tag_col := UIKit.MUTED
		var place := "Orders pop up soon"
		match kind:
			Objective.K.DELIVER:
				tag_text = "DELIVER"
				tag_col = UIKit.ACCENT
				place = o.customer if o else g["title"]
			Objective.K.PICKUP:
				tag_text = "PICK UP"
				tag_col = UIKit.BLUE
				place = o.restaurant["name"] if o else g["title"]
			Objective.K.COOKING:
				tag_text = "COOKING · %ds" % ceili(o.prep) if o else "COOKING"
				tag_col = UIKit.GOLD
				place = o.restaurant["name"] if o else g["title"]
			Objective.K.BATTERY:
				tag_text = "LOW BATTERY"
				tag_col = UIKit.RED
				place = Brand.HUB_NAME
		if o and o.vip:
			tag_text = "VIP · " + tag_text
		tag_l.text = tag_text
		(tag_p.get_theme_stylebox("panel") as StyleBoxFlat).bg_color = tag_col
		place_l.text = place
		if g["key"] != _key:
			_key = g["key"]
			UIKit.enter(self, 0.0, 8.0)
		var cam := get_viewport().get_camera_3d()
		if cam and objective.has_target():
			var d: Vector3 = g["target"] - scooter.global_position
			var right := cam.global_basis.x
			var fwd := -cam.global_basis.z
			fwd.y = 0
			right.y = 0
			_angle = lerp_angle(_angle, atan2(d.dot(right.normalized()), d.dot(fwd.normalized())), 1.0 - exp(-10.0 * delta))
			dist_l.text = "%d m" % (roundi(d.length() / 5.0) * 5)
		else:
			dist_l.text = "—"
		food.queue_redraw()


class StatusRow:
	extends HBoxContainer
	var shift: Shift
	var scooter: Scooter
	var time_l: Label
	var money_l: Label
	var coin: Control
	var stars: Control
	var batt: PanelContainer
	var batt_l: Label
	var batt_icon: TextureRect
	var money_pill: PanelContainer
	var _shown := 0.0
	var _frac := 0.0
	var _pop := [0.0, 0.0, 0.0]

	func _ready() -> void:
		add_theme_constant_override("separation", 10)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		var tp := _pill()
		var tr := HBoxContainer.new()
		tr.add_theme_constant_override("separation", 8)
		tr.add_child(UIKit.icon("timer", 26, UIKit.INK))
		time_l = UIKit.label("", 24, UIKit.INK, 900)
		time_l.custom_minimum_size.x = 64
		tr.add_child(time_l)
		tp.add_child(tr)
		add_child(tp)
		money_pill = _pill()
		var mr := HBoxContainer.new()
		mr.add_theme_constant_override("separation", 8)
		coin = UIKit.icon_rect("coin", 28)
		mr.add_child(coin)
		money_l = UIKit.label("", 24, UIKit.INK, 900)
		money_l.custom_minimum_size.x = 64
		mr.add_child(money_l)
		stars = Control.new()
		stars.custom_minimum_size = Vector2(82, 30)
		stars.draw.connect(_draw_stars)
		mr.add_child(stars)
		money_pill.add_child(mr)
		add_child(money_pill)
		batt = PanelContainer.new()
		batt.add_theme_stylebox_override("panel", UIKit.row_style(14, Vector4(10, 6, 12, 6), UIKit.GREEN))
		batt.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var br := HBoxContainer.new()
		br.add_theme_constant_override("separation", 4)
		batt_icon = UIKit.icon("lightning", 20, Color.WHITE)
		br.add_child(batt_icon)
		batt_l = UIKit.label("", 19, Color.WHITE, 900)
		br.add_child(batt_l)
		batt.add_child(br)
		batt.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		add_child(batt)
		_shown = Game.money
		if shift:
			shift.star_earned.connect(func(n: int): _pop[n - 1] = 1.0)

	func _pill() -> PanelContainer:
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", UIKit.pill_style(Vector4(12, 7, 14, 7)))
		p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return p

	func _draw_stars() -> void:
		var n := shift.stars if shift else 0
		for i in 3:
			var c := Vector2(13 + i * 27, 12)
			var p: float = _pop[i]
			var r := 11.0 * (1.0 + 0.4 * sin(p * PI) * p)
			UIKit.draw_star(stars, c, r, UIKit.GOLD if i < n else Color(UIKit.INK, 0.15))
		var bar := Rect2(Vector2(2, 26), Vector2(78, 4))
		stars.draw_rect(bar, Color(UIKit.INK, 0.12))
		if _frac > 0.01:
			stars.draw_rect(Rect2(bar.position, Vector2(bar.size.x * _frac, 4)), UIKit.GOLD)

	func _process(delta: float) -> void:
		if shift:
			var t := ceili(shift.time_left)
			time_l.text = "%02d:%02d" % [t / 60, t % 60]
			var hurry := shift.time_left <= 30.0 and shift.running
			time_l.add_theme_color_override("font_color", UIKit.RED if hurry and fmod(Time.get_ticks_msec() * 0.001, 1.0) < 0.6 else UIKit.INK)
			var goal := 1.0
			if shift.stars < 3:
				var tgt := float(shift.next_target())
				var prev: float = 0.0 if shift.stars == 0 else float(shift.targets[shift.stars - 1])
				goal = clampf((shift.earned - prev) / maxf(tgt - prev, 1.0), 0.0, 1.0)
			_frac = lerpf(_frac, goal, 1.0 - exp(-6.0 * delta))
		if absf(_shown - Game.money) > 0.005:
			_shown = move_toward(_shown, Game.money, maxf(absf(Game.money - _shown) * 3.0, 1.5) * delta)
		money_l.text = Brand.price(_shown) if _shown >= 100.0 else Brand.money(_shown).replace(".00", "")
		for i in 3:
			_pop[i] = maxf(_pop[i] - delta * 1.5, 0.0)
		stars.queue_redraw()
		batt.visible = Career.enabled("battery")
		if batt.visible and scooter:
			var b := scooter.battery
			batt_l.text = "%d%%" % roundi(b)
			var col := UIKit.GREEN if b > 35.0 else (UIKit.GOLD if b > 15.0 else UIKit.RED)
			if b < 15.0 and fmod(Time.get_ticks_msec() * 0.001, 0.8) < 0.4:
				col = col.lightened(0.3)
			(batt.get_theme_stylebox("panel") as StyleBoxFlat).bg_color = col


class OrderColumn:
	extends VBoxContainer
	var orders: OrderManager
	var _cards := {}
	var _shake := 0.0

	func _ready() -> void:
		add_theme_constant_override("separation", 10)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func jostle(amount: float) -> void:
		_shake = clampf(amount / 6.0, 0.3, 1.0)

	func slot_center(i: int) -> Vector2:
		var keys := _cards.keys()
		if i >= 0 and i < keys.size():
			var c: Control = _cards[keys[i]]
			return c.global_position + c.size * 0.5
		return global_position + Vector2(48, 24)

	func _process(delta: float) -> void:
		if orders == null:
			return
		var alive := {}
		for o in orders.carried:
			alive[o.id] = true
			if not _cards.has(o.id):
				var c := Control.new()
				c.custom_minimum_size = Vector2(96, 48)
				var order: OrderManager.Order = o
				c.draw.connect(func(): _draw_card(c, order))
				add_child(c)
				_cards[o.id] = c
				UIKit.enter(c, 0.0, 0.0)
		for id in _cards.keys():
			if not alive.has(id):
				var c: Control = _cards[id]
				_cards.erase(id)
				var tw := c.create_tween()
				tw.tween_property(c, "modulate:a", 0.0, 0.2)
				tw.tween_callback(c.queue_free)
		_shake = maxf(_shake - delta * 2.0, 0.0)
		for id in _cards:
			(_cards[id] as Control).queue_redraw()

	func _draw_card(c: Control, o: OrderManager.Order) -> void:
		var off := Vector2(sin(Time.get_ticks_msec() * 0.06) * 4.0 * _shake, 0)
		var r := Rect2(Vector2.ZERO + off, c.size)
		var sb := UIKit.pill_style()
		sb.set_corner_radius_all(24)
		sb.draw(c.get_canvas_item(), r)
		var tex := Tex.icon(o.food)
		if tex:
			c.draw_texture_rect(tex, Rect2(r.position + Vector2(4, 2), Vector2(44, 44)), false)
		var f := clampf(o.freshness / 100.0, 0.0, 1.0)
		var col := UIKit.GREEN if f > 0.6 else (UIKit.GOLD if f > 0.3 else UIKit.RED)
		var bar := Rect2(r.position + Vector2(52, 20), Vector2(34, 8))
		var bg := StyleBoxFlat.new()
		bg.bg_color = Color(UIKit.INK, 0.14)
		bg.set_corner_radius_all(4)
		bg.draw(c.get_canvas_item(), bar)
		var fg := StyleBoxFlat.new()
		fg.bg_color = col
		fg.set_corner_radius_all(4)
		fg.draw(c.get_canvas_item(), Rect2(bar.position, Vector2(maxf(bar.size.x * f, 6), bar.size.y)))
		c.draw_circle(r.position + Vector2(c.size.x - 8, 9), 4, o.color)
		if o.vip:
			UIKit.draw_icon(c, "crown", r.position + Vector2(10, 8), 16, UIKit.GOLD)

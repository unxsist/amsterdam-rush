class_name Garage
extends Control
## The garage: customise the scooter and rider, buy tuning upgrades and
## horns. Live 3D preview on a turntable; try any colour before buying.

signal closed

const INK := Color("4a3a3c")
const MUTED := Color("8a7a70")
const TABS := [
	["scooter", "Paint", "paint-brush"],
	["rider", "Rider", "user"],
	["tuning", "Tuning", "lightning"],
	["horn", "Horn", "megaphone"],
]
const STATS := [
	["speed", "Top speed", "motor"],
	["accel", "Acceleration", "accel"],
	["handling", "Handling", "grip"],
	["range", "Battery range", "battery"],
	["fresh", "Food freshness", "thermo"],
	["comfort", "Smooth ride", "springs"],
]

var stage: GarageStage
var money_label: Label
var money_pill: PanelContainer
var tab_buttons := {}
var content: VBoxContainer
var scroll: ScrollContainer
var buy_bar: PanelContainer
var buy_label: Label
var buy_button: Button
var stat_bars := {}       # stat id -> Control
var current_tab := "scooter"
var _pending := {}        # {slot, item, key} cosmetic being previewed
var _hover_upgrade := ""
var _from_game := false
var head_label: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build()
	visible = false
	Game.money_changed.connect(func(_m, _d): _refresh_money())


# --- construction -----------------------------------------------------------------

func _build() -> void:
	# The workshop fills the screen; menus float over it.
	stage = GarageStage.new()
	add_child(stage)
	stage.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stage.frame_shift = -0.1
	stage.zoom = 1.45

	var title := UIKit.label("Garage", 40, Color.WHITE, 900)
	title.add_theme_color_override("font_shadow_color", Color(0.2, 0.1, 0.05, 0.35))
	title.add_theme_constant_override("shadow_offset_y", 2)
	title.position = Vector2(56, 36)
	add_child(title)

	var menu := VBoxContainer.new()
	menu.add_theme_constant_override("separation", 10)
	menu.position = Vector2(56, 112)
	add_child(menu)
	for t in TABS:
		var b := UIKit.menu_button(t[1], t[2])
		b.custom_minimum_size.x = 260
		var id: String = t[0]
		b.pressed.connect(func():
			Audio.play("pop", -6.0)
			show_tab(id))
		menu.add_child(b)
		tab_buttons[id] = b

	money_pill = PanelContainer.new()
	money_pill.add_theme_stylebox_override("panel", UIKit.pill_style(Vector4(12, 6, 18, 6)))
	var mrow := HBoxContainer.new()
	mrow.add_theme_constant_override("separation", 8)
	mrow.add_child(UIKit.icon_rect("coin", 28))
	money_label = UIKit.label("", 22, UIKit.INK, 900)
	mrow.add_child(money_label)
	money_pill.add_child(mrow)
	add_child(money_pill)

	var panel := PanelContainer.new()
	panel.name = "Panel"
	panel.add_theme_stylebox_override("panel", UIKit.paper_style(22, Vector4(26, 22, 26, 22)))
	add_child(panel)
	panel.anchor_left = 1.0
	panel.anchor_right = 1.0
	panel.anchor_bottom = 1.0
	panel.offset_left = -540
	panel.offset_right = -48
	panel.offset_top = 96
	panel.offset_bottom = -40
	var right := VBoxContainer.new()
	right.add_theme_constant_override("separation", 14)
	panel.add_child(right)
	head_label = UIKit.label("", 28, UIKit.INK, 900)
	right.add_child(head_label)
	scroll = ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(scroll)
	content = VBoxContainer.new()
	content.add_theme_constant_override("separation", 18)
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(content)
	buy_bar = PanelContainer.new()
	buy_bar.add_theme_stylebox_override("panel", UIKit.row_style(14, Vector4(16, 8, 8, 8)))
	var brow := HBoxContainer.new()
	brow.add_theme_constant_override("separation", 14)
	buy_label = UIKit.label("", 18, UIKit.INK, 700)
	buy_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	buy_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	buy_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	brow.add_child(buy_label)
	buy_button = UIKit.cta("Buy", 22, "")
	buy_button.custom_minimum_size = Vector2(150, 56)
	buy_button.pressed.connect(_buy_pending)
	brow.add_child(buy_button)
	buy_bar.add_child(brow)
	buy_bar.visible = false
	right.add_child(buy_bar)
	var done := UIKit.cta("Done", 22, "")
	done.custom_minimum_size.y = 60
	done.pressed.connect(close)
	right.add_child(done)

	var back := UIKit.hint_chip("B", "Esc", "Back")
	back.mouse_filter = Control.MOUSE_FILTER_STOP
	back.gui_input.connect(func(e):
		if e is InputEventMouseButton and e.pressed:
			close())
	add_child(back)
	back.name = "Back"
	var drag := UIKit.hint_chip("", "", "Drag to spin")
	drag.name = "Drag"
	drag.get_child(0).get_child(0).visible = false
	add_child(drag)
	resized.connect(_layout)


func _layout() -> void:
	money_pill.reset_size()
	money_pill.position = Vector2(size.x - money_pill.size.x - 48, 32)
	var back: Control = get_node("Back")
	back.reset_size()
	back.position = Vector2(56, size.y - back.size.y - 40)
	var drag: Control = get_node("Drag")
	drag.reset_size()
	drag.position = Vector2((size.x - 540 + 300) * 0.5 - drag.size.x * 0.5, size.y - drag.size.y - 40)


func _style_tabs() -> void:
	var names := {}
	for t in TABS:
		names[t[0]] = t[1]
	head_label.text = names.get(current_tab, "")
	for id in tab_buttons:
		var b: Button = tab_buttons[id]
		var on: bool = id == current_tab
		for st in ["normal", "hover", "focus", "pressed"]:
			var sb := (b.get_theme_stylebox(st) as StyleBoxFlat).duplicate() as StyleBoxFlat
			sb.bg_color = UIKit.ACCENT if on else (Color(0.22, 0.19, 0.17, 0.9) if st == "hover" or st == "focus" else Color(UIKit.GLASS, 0.82))
			sb.shadow_size = 0
			b.add_theme_stylebox_override(st, sb)


func _build_stats() -> Control:
	var card := PanelContainer.new()
	card.add_theme_stylebox_override("panel", UIKit.row_style(14, Vector4(16, 12, 16, 12)))
	var grid := GridContainer.new()
	grid.columns = 1
	grid.add_theme_constant_override("h_separation", 26)
	grid.add_theme_constant_override("v_separation", 8)
	card.add_child(grid)
	for s in STATS:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var l := UIKit.label(s[1], 16, INK, 700)
		l.custom_minimum_size.x = 140
		row.add_child(l)
		var bar := Control.new()
		bar.custom_minimum_size = Vector2(150, 22)
		bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var up_id: String = s[2]
		bar.draw.connect(func(): _draw_stat(bar, up_id))
		row.add_child(bar)
		stat_bars[s[0]] = bar
		grid.add_child(row)
	return card


func _draw_stat(bar: Control, up_id: String) -> void:
	var u: Dictionary = Data.find(Data.UPGRADES, up_id)
	var lv := Game.level(up_id)
	var segs := 4   # base + 3 upgrades
	var gap := 5.0
	var w := (bar.size.x - gap * (segs - 1)) / segs
	var col: Color = UIKit.ACCENT
	for i in segs:
		var r := Rect2(Vector2(i * (w + gap), 2), Vector2(w, bar.size.y - 4))
		var sb := StyleBoxFlat.new()
		sb.set_corner_radius_all(int(r.size.y * 0.5))
		if i <= lv:
			sb.bg_color = col
		elif i == lv + 1 and _hover_upgrade == up_id:
			sb.bg_color = col.lerp(Color.WHITE, 0.55)
			sb.border_color = col
			sb.set_border_width_all(2)
		else:
			sb.bg_color = Color(UIKit.INK, 0.1)
		sb.draw(bar.get_canvas_item(), r)


# --- tabs -------------------------------------------------------------------------------

func show_tab(id: String) -> void:
	current_tab = id
	_cancel_pending()
	_style_tabs()
	for c in content.get_children():
		content.remove_child(c)
		c.queue_free()
	stage.focus = "rider" if id == "rider" else "scooter"
	match id:
		"scooter":
			_section_swatches("Paint", "paint", Data.PAINTS)
			_section_swatches("Trim & hubcaps", "trim", Data.TRIMS)
			_section_swatches("Seat", "seat", Data.SEATS)
		"rider":
			_section_name()
			_section_index_swatches("Skin tone", "skin", Data.SKINS)
			_section_index_swatches("Hair", "hair", Data.HAIRS)
			_section_swatches("Trousers", "pants", Data.PANTS_OPTIONS)
			stage.wave()
		"tuning":
			content.add_child(_build_stats())
			for u in Data.UPGRADES:
				content.add_child(_upgrade_card(u))
		"horn":
			var intro := UIKit.label("Tap play to hear it. Honk at people, they wave back!", 17, MUTED, 600)
			intro.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			content.add_child(intro)
			for h in Data.HORNS:
				content.add_child(_horn_card(h))
	scroll.scroll_vertical = 0


func _section_header(text: String, value: String) -> Control:
	var row := HBoxContainer.new()
	var l := UIKit.caps(text, 13, MUTED)
	row.add_child(l)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(sp)
	var v := UIKit.label(value, 16, UIKit.INK, 800)
	v.name = "Value"
	row.add_child(v)
	return row


func _section_swatches(title: String, key: String, items: Array) -> void:
	var cur: Dictionary = Data.find(items, Game.profile[key])
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	var header := _section_header(title, cur["name"])
	box.add_child(header)
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 10)
	flow.add_theme_constant_override("v_separation", 10)
	box.add_child(flow)
	for it in items:
		var sw := Swatch.new()
		sw.color = it["color"]
		sw.selected = it["id"] == Game.profile[key]
		sw.owned = Game.owns(key, it)
		sw.price = int(it.get("price", 0))
		sw.rank_req = int(it.get("rank", 0))
		sw.tooltip_text = it["name"]
		var item: Dictionary = it
		sw.pressed.connect(func(): _pick_cosmetic(key, item, header))
		flow.add_child(sw)
	content.add_child(box)


func _section_index_swatches(title: String, key: String, colors: Array) -> void:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	box.add_child(_section_header(title, ""))
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 10)
	flow.add_theme_constant_override("v_separation", 10)
	box.add_child(flow)
	for i in colors.size():
		var sw := Swatch.new()
		sw.color = colors[i]
		sw.selected = int(Game.profile[key]) == i
		sw.owned = true
		var idx := i
		sw.pressed.connect(func():
			Game.set_look(key, idx)
			_after_look_change()
			stage.wave())
		flow.add_child(sw)
	content.add_child(box)


func _section_name() -> void:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	box.add_child(_section_header("Rider name", ""))
	var le := LineEdit.new()
	le.text = Game.profile["name"]
	le.max_length = 14
	le.placeholder_text = "Your name"
	le.add_theme_font_override("font", UIKit.font(700))
	le.add_theme_font_size_override("font_size", 28)
	le.add_theme_color_override("font_color", INK)
	var st := UIKit.panel_style(UIKit.CREAM, 18)
	st.border_color = Color("e8d8c6")
	st.set_border_width_all(3)
	st.shadow_size = 0
	le.add_theme_stylebox_override("normal", st)
	var fst := st.duplicate() as StyleBoxFlat
	fst.border_color = Brand.ACCENT
	le.add_theme_stylebox_override("focus", fst)
	le.text_changed.connect(func(t: String):
		Game.profile["name"] = t.strip_edges() if t.strip_edges() != "" else "Rookie"
		Game.save_profile())
	box.add_child(le)
	content.add_child(box)


func _pick_cosmetic(key: String, item: Dictionary, header: Control) -> void:
	var value := header.find_child("Value", true, false) as Label
	if value:
		value.text = item["name"]
	if Game.owns(key, item):
		_cancel_pending()
		Game.set_look(key, item["id"])
		_after_look_change()
		Audio.play("pop", -6.0)
		return
	# Try before you buy: preview on the stage, offer the purchase.
	_pending = {"slot": key, "item": item}
	var p := Game.profile.duplicate(true)
	p[key] = item["id"]
	stage.rebuild(p)
	stage.hop(3.0)
	Audio.play("whoosh", -10.0)
	buy_bar.visible = true
	var need_rank := int(item.get("rank", 0))
	if Game.rank < need_rank:
		buy_label.text = "%s unlocks at rank \"%s\"" % [item["name"], Data.RANKS[need_rank]["name"]]
		buy_button.visible = false
	else:
		var price := int(item.get("price", 0))
		buy_label.text = "%s\n%s" % [item["name"], Brand.price(price)]
		buy_button.visible = true
		buy_button.text = "Buy" if Game.money >= price else "Need %s" % Brand.price(ceilf(price - Game.money))
		buy_button.disabled = Game.money < price
	UIKit.pop(buy_bar, 1.05)


## Dev/automation: preview a cosmetic as if its swatch was clicked.
func try_cosmetic(key: String, id: String) -> void:
	var lists := {"paint": Data.PAINTS, "trim": Data.TRIMS, "seat": Data.SEATS, "pants": Data.PANTS_OPTIONS}
	var order: Array = {"scooter": ["paint", "trim", "seat"], "rider": ["pants"]}.get(current_tab, [])
	var i := order.find(key)
	if i < 0 or not lists.has(key):
		return
	var sections := content.get_children()
	if current_tab == "rider":
		i = 3
	_pick_cosmetic(key, Data.find(lists[key], id), sections[i])


func _buy_pending() -> void:
	if _pending.is_empty():
		return
	var key: String = _pending["slot"]
	var item: Dictionary = _pending["item"]
	if Game.buy_cosmetic(key, item):
		Audio.play("cash_register", -4.0)
		Game.set_look(key, item["id"])
		_pending = {}
		buy_bar.visible = false
		stage.confetti()
		stage.spin(10.0)
		_after_look_change()
		show_tab(current_tab)


func _cancel_pending() -> void:
	if _pending.is_empty():
		return
	_pending = {}
	buy_bar.visible = false
	stage.rebuild(Game.profile)


func _after_look_change() -> void:
	stage.rebuild(Game.profile)
	stage.hop(3.2)
	# refresh selection rings without rebuilding (keeps scroll position)
	_refresh_selection()


func _refresh_selection() -> void:
	# Re-evaluate selected flags in the visible sections.
	var keys: Array = {"scooter": ["paint", "trim", "seat"], "rider": ["skin", "hair", "pants"]}.get(current_tab, [])
	var flows := content.find_children("*", "HFlowContainer", true, false)
	for i in mini(keys.size(), flows.size()):
		var key: String = keys[i]
		var items: Array = {"paint": Data.PAINTS, "trim": Data.TRIMS, "seat": Data.SEATS, "pants": Data.PANTS_OPTIONS}.get(key, [])
		var sws := flows[i].get_children()
		for j in sws.size():
			var sw := sws[j] as Swatch
			if items.is_empty():
				sw.selected = int(Game.profile[key]) == j
			else:
				sw.selected = items[j]["id"] == Game.profile[key]
				sw.owned = Game.owns(key, items[j])
			sw.queue_redraw()


func _upgrade_card(u: Dictionary) -> Control:
	var id: String = u["id"]
	var card := PanelContainer.new()
	card.add_theme_stylebox_override("panel", UIKit.row_style(14, Vector4(12, 10, 14, 10), UIKit.PAPER_2))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	card.add_child(row)
	var col: Color = UIKit.ACCENT
	var ic := Control.new()
	ic.custom_minimum_size = Vector2(52, 52)
	ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	ic.draw.connect(func():
		var c := ic.size * 0.5
		ic.draw_circle(c, 25, UIKit.PAPER)
		var tex := Tex.icon(u["icon"])
		if tex:
			ic.draw_texture_rect(tex, Rect2(c - Vector2(19, 19), Vector2(38, 38)), false))
	row.add_child(ic)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(UIKit.label(u["name"], 19, INK, 800))
	var desc := UIKit.label(u["desc"], 14, MUTED, 600)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(desc)
	var pips := Control.new()
	pips.custom_minimum_size = Vector2(120, 18)
	pips.draw.connect(func():
		var lv := Game.level(id)
		for i in 3:
			var r := Rect2(Vector2(i * 38, 4), Vector2(32, 12))
			var sb := StyleBoxFlat.new()
			sb.set_corner_radius_all(6)
			sb.bg_color = col if i < lv else Color(UIKit.INK, 0.1)
			sb.draw(pips.get_canvas_item(), r))
	v.add_child(pips)
	row.add_child(v)
	var price := Game.upgrade_price(id)
	var btn: Button
	if price < 0:
		btn = UIKit.button("MAX", Color("b9aca2"), Color.WHITE, 24)
		btn.disabled = true
	else:
		btn = UIKit.button(Brand.price(price), UIKit.ACCENT if Game.money >= price else Color("e6dfd6"), Color.WHITE, 19)
	btn.custom_minimum_size = Vector2(96, 48)
	btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	btn.pressed.connect(func():
		if Game.buy_upgrade(id):
			Audio.play("cash_register", -4.0)
			Audio.play("combo", -8.0, 1.0 + Game.level(id) * 0.1)
			stage.confetti()
			stage.spin(12.0)
			stage.hop(4.0)
			show_tab("tuning")
		else:
			Audio.play("bump_soft", -6.0)
			UIKit.pop(money_pill, 1.12))
	row.add_child(btn)
	for n in [card, btn]:
		n.mouse_entered.connect(func(): _set_hover(id))
		n.mouse_exited.connect(func(): _set_hover(""))
	btn.focus_entered.connect(func(): _set_hover(id))
	return card


func _set_hover(id: String) -> void:
	_hover_upgrade = id
	for k in stat_bars:
		(stat_bars[k] as Control).queue_redraw()


func _horn_card(h: Dictionary) -> Control:
	var card := PanelContainer.new()
	var selected: bool = Game.profile["horn"] == h["id"]
	var hs := UIKit.row_style(14, Vector4(12, 10, 14, 10), UIKit.PAPER_2)
	if selected:
		hs.border_color = UIKit.ACCENT
		hs.set_border_width_all(2)
	card.add_theme_stylebox_override("panel", hs)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	card.add_child(row)
	var play := UIKit.button("", UIKit.PAPER, UIKit.INK, 22)
	play.icon = UIKit.icon_tex("play")
	play.add_theme_color_override("icon_normal_color", UIKit.INK)
	play.add_theme_constant_override("icon_max_width", 20)
	play.custom_minimum_size = Vector2(52, 48)
	var hid: String = h["id"]
	play.pressed.connect(func():
		Audio.play(hid, 0.0)
		stage.hop(2.5))
	row.add_child(play)
	var name_l := UIKit.label(h["name"], 19, INK, 800)
	name_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(name_l)
	var btn: Button
	if selected:
		btn = UIKit.button("Equipped", Brand.ACCENT, Color.WHITE, 17)
	elif Game.owns("horn", h):
		btn = UIKit.button("Use", UIKit.PAPER, UIKit.INK, 17)
		btn.pressed.connect(func():
			Game.set_look("horn", hid)
			Audio.play(hid)
			stage.hop(3.0)
			show_tab("horn"))
	elif Game.rank < int(h.get("rank", 0)):
		btn = UIKit.button("Rank %d" % (int(h["rank"]) + 1), Color("c9bdb2"), Color.WHITE, 17)
		btn.disabled = true
	else:
		var price := int(h["price"])
		btn = UIKit.button(Brand.price(price), UIKit.ACCENT if Game.money >= price else Color("e6dfd6"), Color.WHITE, 17)
		btn.pressed.connect(func():
			if Game.buy_cosmetic("horn", h):
				Game.set_look("horn", hid)
				Audio.play("cash_register", -4.0)
				Audio.play(hid)
				stage.confetti()
				show_tab("horn")
			else:
				Audio.play("bump_soft", -6.0)
				UIKit.pop(money_pill, 1.12))
	btn.custom_minimum_size = Vector2(110, 48)
	btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(btn)
	return card


# --- open / close -------------------------------------------------------------------------

func open(tab := "scooter", from_game := false) -> void:
	_from_game = from_game
	visible = true
	stage.vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.rebuild(Game.profile)
	_refresh_money()
	show_tab(tab)
	_layout()
	modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.22)
	UIKit.enter(get_node("Panel"), 0.05, 12.0)
	Audio.play("whoosh", -6.0)
	stage.hop(4.0)
	(tab_buttons[tab] as Button).grab_focus()


func close() -> void:
	_cancel_pending()
	Audio.play("ui_close")
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.18)
	tw.tween_callback(func():
		visible = false
		stage.vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		closed.emit())


func _refresh_money() -> void:
	if money_label:
		money_label.text = Brand.money(Game.money)
		if visible:
			UIKit.pop(money_pill, 1.08)


func _unhandled_input(event: InputEvent) -> void:
	if visible and (event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel")):
		close()
		get_viewport().set_input_as_handled()


## Round colour chip; locked chips show a padlock and price.
class Swatch:
	extends Button
	var color := Color.WHITE
	var selected := false
	var owned := true
	var price := 0
	var rank_req := 0

	func _init() -> void:
		flat = true
		custom_minimum_size = Vector2(66, 82)
		focus_mode = Control.FOCUS_ALL
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

	func _draw() -> void:
		var c := Vector2(size.x * 0.5, 33)
		var r := 26.0
		if is_hovered() or has_focus():
			r = 28.0
		if selected:
			draw_circle(c, r + 6, Brand.ACCENT)
		draw_circle(c + Vector2(0, 3), r, Color(0.2, 0.1, 0.05, 0.15))
		draw_circle(c, r, Color.WHITE)
		draw_circle(c, r - 4, color)
		draw_arc(c + Vector2(-4, -5), r - 12, PI * 1.05, PI * 1.55, 12, Color(1, 1, 1, 0.45), 4.0, true)
		var f := UIKit.font(700)
		if selected:
			# check mark
			var pts := PackedVector2Array([c + Vector2(-9, 1), c + Vector2(-3, 8), c + Vector2(10, -7)])
			draw_polyline(pts, Color.WHITE, 6.0, true)
			draw_polyline(pts, Color("4a3a3c", 0.8), 3.0, true)
		elif not owned:
			draw_circle(c, r - 4, Color(1, 1, 1, 0.35))
			# padlock
			var body := Rect2(c + Vector2(-8, -2), Vector2(16, 13))
			draw_arc(c + Vector2(0, -3), 6, PI, TAU, 12, Color("4a3a3c"), 3.0, true)
			draw_rect(body, Color("4a3a3c"))
			var t := ("R%d" % (rank_req + 1)) if Game.rank < rank_req else Brand.price(price).replace(".00", "")
			var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_CENTER, -1, 16).x
			draw_string(f, Vector2((size.x - w) * 0.5, 78), t, HORIZONTAL_ALIGNMENT_CENTER, -1, 16, Color("8a7a70"))

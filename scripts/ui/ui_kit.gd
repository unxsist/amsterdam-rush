class_name UIKit
## Design system. Premium-console restraint, not mobile-game candy:
##  * two surfaces only: warm PAPER (menus, cards) and dark GLASS (HUD)
##  * flat fills, one soft low shadow, a single corner radius family
##  * one accent (house colour) reserved for the primary action
##  * Nunito with real hierarchy: tracked small-caps labels, heavy numbers
##  * calm motion: short eased fades/slides, no overshoot bounces

# --- palette (from the approved art-direction sheet) -----------------------
const PAPER := Color("fcf5ea")        # cream cards
const PAPER_2 := Color("f1e6d6")      # rows, fields
const LINE := Color(0.23, 0.18, 0.16, 0.10)
const INK := Color("3b302c")
const MUTED := Color("8c7f76")
const GLASS := Color(0.14, 0.12, 0.11, 0.80)   # dark menus / HUD hints
const GLASS_LINE := Color(1, 1, 1, 0.08)
const ON_GLASS_MUTED := Color(1, 1, 1, 0.62)
const ACCENT := Color("7c4ddb")
const ACCENT_DARK := Color("5b32b0")
const GOLD := Color("f6b62d")
const GREEN := Color("49c06a")
const YELLOW := Color("f6b62d")
const RED := Color("e8574c")
const BLUE := Color("4f9df0")
# legacy names kept for older call sites
const NAVY := Color("2a2421")
const NAVY_SOFT := Color("3a322e")
const SLATE_DEEP := Color("201b19")
const CREAM := PAPER
const PEACH := PAPER_2

const R_PANEL := 20
const R_CHIP := 16
const R_BUTTON := 14

static var _font_cache := {}


static func font(weight := 600) -> Font:
	var key := weight
	if _font_cache.has(key):
		return _font_cache[key]
	var base: FontFile = load("res://assets/fonts/Nunito.ttf")
	var fv := FontVariation.new()
	fv.base_font = base
	fv.variation_opentype = {"weight": clampi(weight + 100, 200, 1000)}
	_font_cache[key] = fv
	return fv


## Tracked font for small-caps labels.
static func caps_font() -> Font:
	if _font_cache.has("caps"):
		return _font_cache["caps"]
	var fv := FontVariation.new()
	fv.base_font = load("res://assets/fonts/Nunito.ttf")
	fv.variation_opentype = {"weight": 850}
	fv.spacing_glyph = 2
	_font_cache["caps"] = fv
	return fv


static func display_font() -> Font:
	return font(800)


static func label(text: String, size := 28, col := INK, weight := 600) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", font(weight))
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	return l


## Small uppercase, letter-spaced label (section titles, kickers).
static func caps(text: String, size := 13, col := MUTED) -> Label:
	var l := Label.new()
	l.text = text.to_upper()
	l.add_theme_font_override("font", caps_font())
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	return l


## Headline. Old outline args are ignored (no outlined text in this system).
static func display(text: String, size := 32, col := Color.WHITE, _outline := Color(0, 0, 0, 0), _outline_size := 0) -> Label:
	var l := label(text, mini(size, 46), col, 800)
	return l


static func outlined(l: Label, _col: Color, _size := 10) -> Label:
	return l


# --- surfaces -------------------------------------------------------------------

static func paper_style(radius := R_PANEL, pad := Vector4(28, 22, 28, 24), bg := PAPER) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.set_corner_radius_all(radius)
	s.shadow_color = Color(0.12, 0.06, 0.1, 0.16)
	s.shadow_size = 22
	s.shadow_offset = Vector2(0, 8)
	s.content_margin_left = pad.x
	s.content_margin_top = pad.y
	s.content_margin_right = pad.z
	s.content_margin_bottom = pad.w
	s.anti_aliasing = true
	return s


static func glass_style(radius := R_CHIP, pad := Vector4(14, 8, 16, 8), alpha := 0.66) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(GLASS, alpha)
	s.set_corner_radius_all(radius)
	s.border_color = GLASS_LINE
	s.set_border_width_all(1)
	s.content_margin_left = pad.x
	s.content_margin_top = pad.y
	s.content_margin_right = pad.z
	s.content_margin_bottom = pad.w
	s.anti_aliasing = true
	return s


static func row_style(radius := 12, pad := Vector4(14, 10, 14, 10), bg := PAPER_2) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.set_corner_radius_all(radius)
	s.content_margin_left = pad.x
	s.content_margin_top = pad.y
	s.content_margin_right = pad.z
	s.content_margin_bottom = pad.w
	s.anti_aliasing = true
	return s


static func panel_style(bg := PAPER, radius := R_PANEL, _border := Color(0, 0, 0, 0), _border_w := 0) -> StyleBoxFlat:
	if bg.get_luminance() < 0.4:
		return glass_style(radius)
	return paper_style(radius, Vector4(18, 12, 18, 12), PAPER if bg.get_luminance() > 0.93 else bg)


static func panel(bg := PAPER, radius := R_PANEL) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", panel_style(bg, radius))
	return p


static func dark_style(radius := R_CHIP, alpha := 0.66) -> StyleBoxFlat:
	return glass_style(mini(radius, R_PANEL), Vector4(14, 8, 16, 8), clampf(alpha * 0.75, 0.55, 0.82))


static func cream_style(radius := R_PANEL, col := PAPER) -> StyleBoxFlat:
	return paper_style(mini(radius, R_PANEL), Vector4(16, 8, 16, 8), col)


static func dark_panel(radius := R_CHIP, alpha := 0.66) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", dark_style(radius, alpha))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return p


# --- buttons -----------------------------------------------------------------------

## kind: "primary" (accent), "secondary" (paper), "ghost" (glass/translucent)
static func button(text: String, bg := ACCENT, fg := Color.WHITE, size := 22) -> Button:
	var kind := _kind_for(bg)
	var b := Button.new()
	b.text = text
	b.add_theme_font_override("font", font(800))
	b.add_theme_font_size_override("font_size", clampi(int(size * 0.72), 17, 26))
	style_button(b, kind)
	b.pressed.connect(func(): Audio.play("ui_click"))
	b.button_down.connect(func():
		b.pivot_offset = b.size * 0.5
		b.scale = Vector2(0.985, 0.985))
	b.button_up.connect(func():
		var tw := b.create_tween()
		tw.tween_property(b, "scale", Vector2.ONE, 0.12).set_ease(Tween.EASE_OUT))
	return b


static func _kind_for(c: Color) -> String:
	if c.a < 0.6 or c.get_luminance() < 0.3:
		return "ghost"
	var d := Vector3(c.r - ACCENT.r, c.g - ACCENT.g, c.b - ACCENT.b).length()
	return "primary" if d < 0.35 else "secondary"


## Legacy name used by older screens.
static func _skin_for(c: Color) -> String:
	return {"primary": "accent", "secondary": "cream", "ghost": "slate"}[_kind_for(c)]


static func style_button(b: Button, kind: String) -> void:
	var bg: Color
	var fg: Color
	match kind:
		"primary":
			bg = ACCENT
			fg = Color.WHITE
		"ghost":
			bg = Color(1, 1, 1, 0.1)
			fg = Color.WHITE
		_:
			bg = PAPER_2
			fg = INK
	var n := StyleBoxFlat.new()
	n.bg_color = bg
	n.set_corner_radius_all(R_BUTTON)
	n.content_margin_left = 26
	n.content_margin_right = 26
	n.content_margin_top = 13
	n.content_margin_bottom = 14
	n.anti_aliasing = true
	if kind == "primary":
		n.shadow_color = Color(ACCENT_DARK, 0.28)
		n.shadow_size = 12
		n.shadow_offset = Vector2(0, 4)
	if kind == "ghost":
		n.border_color = Color(1, 1, 1, 0.12)
		n.set_border_width_all(1)
	if kind == "secondary":
		n.bg_color = PAPER
		n.border_color = Color(INK, 0.14)
		n.set_border_width_all(1)
		bg = PAPER
	var h := n.duplicate() as StyleBoxFlat
	h.bg_color = bg.lightened(0.06) if kind != "ghost" else Color(1, 1, 1, 0.16)
	var p := n.duplicate() as StyleBoxFlat
	p.bg_color = bg.darkened(0.06) if kind != "ghost" else Color(1, 1, 1, 0.08)
	p.shadow_size = 4
	var f := h.duplicate() as StyleBoxFlat
	f.border_color = INK if kind == "secondary" else Color.WHITE
	f.set_border_width_all(2)
	var d := n.duplicate() as StyleBoxFlat
	d.bg_color = Color(PAPER_2, 0.7) if kind != "ghost" else Color(1, 1, 1, 0.05)
	d.shadow_size = 0
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", h)
	b.add_theme_stylebox_override("pressed", p)
	b.add_theme_stylebox_override("focus", f)
	b.add_theme_stylebox_override("disabled", d)
	for st in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		b.add_theme_color_override(st, fg)
	b.add_theme_color_override("font_disabled_color", MUTED)


# --- icons & misc ----------------------------------------------------------------------

static func icon_rect(name: String, size := 48) -> Control:
	var tex := Tex.icon(name)
	if tex:
		var tr := TextureRect.new()
		tr.texture = tex
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tr.custom_minimum_size = Vector2(size, size)
		tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return tr
	var l := label(Tex.glyph(name), int(size * 0.7))
	l.custom_minimum_size = Vector2(size, size)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return l


## Small round icon well (food etc.).
static func icon_chip(icon: String, size := 48, _ring := Color.WHITE) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(size, size)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	c.draw.connect(func():
		var ctr := c.size * 0.5
		c.draw_circle(ctr, size * 0.5, PAPER)
		var tex := Tex.icon(c.get_meta("icon", icon))
		if tex:
			var s := size * 0.82
			c.draw_texture_rect(tex, Rect2(ctr - Vector2(s, s) * 0.5, Vector2(s, s)), false))
	return c


## Subtle acknowledgement pulse (no cartoon overshoot).
static func pop(c: Control, amount := 1.15) -> void:
	c.pivot_offset = c.size * 0.5
	var a := 1.0 + (amount - 1.0) * 0.35
	var tw := c.create_tween()
	tw.tween_property(c, "scale", Vector2.ONE * a, 0.08).set_ease(Tween.EASE_OUT)
	tw.tween_property(c, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


static func pop3d(n: Node3D, amount := 1.3) -> void:
	var base := n.scale
	var tw := n.create_tween()
	tw.tween_property(n, "scale", base * amount, 0.1)
	tw.tween_property(n, "scale", base, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## Calm entrance: fade + small rise.
static func enter(c: Control, delay := 0.0, rise := 10.0) -> void:
	c.modulate.a = 0.0
	var y := c.position.y
	c.position.y = y + rise
	var tw := c.create_tween().set_parallel(true)
	tw.tween_property(c, "modulate:a", 1.0, 0.22).set_delay(delay)
	tw.tween_property(c, "position:y", y, 0.28).set_delay(delay).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## Flat five-point star.
static func draw_star(ci: CanvasItem, c: Vector2, r: float, fill: Color, edge := Color(0, 0, 0, 0)) -> void:
	var pts := PackedVector2Array()
	for i in 10:
		var a := TAU * i / 10.0 - PI * 0.5
		pts.append(c + Vector2(cos(a), sin(a)) * (r if i % 2 == 0 else r * 0.5))
	if edge.a > 0.0 and edge != Color.WHITE:
		pass
	ci.draw_colored_polygon(pts, fill)



# --- icons & glyphs (Phosphor fill set in assets/ui/icons) ---------------------

static var _icon_cache := {}


static func icon_tex(name: String) -> Texture2D:
	if _icon_cache.has(name):
		return _icon_cache[name]
	var p := "res://assets/ui/icons/%s.svg" % name
	var t: Texture2D = load(p) if ResourceLoader.exists(p) else null
	_icon_cache[name] = t
	return t


## Flat UI icon (white SVG tinted by modulate).
static func icon(name: String, size := 24.0, col := INK) -> TextureRect:
	var tr := TextureRect.new()
	tr.texture = icon_tex(name)
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	tr.custom_minimum_size = Vector2(size, size)
	tr.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tr.modulate = col
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return tr


static func draw_icon(ci: CanvasItem, name: String, center: Vector2, size: float, col: Color) -> void:
	var t := icon_tex(name)
	if t:
		ci.draw_texture_rect(t, Rect2(center - Vector2(size, size) * 0.5, Vector2(size, size)), false, col)


## Whether the player is using a gamepad (for button glyphs).
static func using_pad() -> bool:
	return not Input.get_connected_joypads().is_empty()


## Button glyph chip: round white disc with a letter (A/B) on pad, keycap on keyboard.
static func glyph(pad_label: String, key_label: String, size := 26.0) -> Control:
	var c := Control.new()
	var pad := using_pad()
	var text := pad_label if pad else key_label
	var w := size if pad else maxf(size, font(800).get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, int(size * 0.5)).x + 14.0)
	c.custom_minimum_size = Vector2(w, size)
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.draw.connect(func():
		var r := Rect2(Vector2.ZERO, c.size)
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color.WHITE
		sb.set_corner_radius_all(int(size * 0.5) if pad else 7)
		sb.anti_aliasing = true
		sb.draw(c.get_canvas_item(), r)
		var f := font(900)
		var fs := int(size * 0.55)
		var tw := f.get_string_size(text, HORIZONTAL_ALIGNMENT_CENTER, -1, fs).x
		c.draw_string(f, Vector2((c.size.x - tw) * 0.5, c.size.y * 0.5 + fs * 0.36), text, HORIZONTAL_ALIGNMENT_CENTER, -1, fs, INK))
	return c


## Dark hint chip: [glyph] text  (e.g. "A  Hold to boost", "B  Back").
static func hint_chip(pad_label: String, key_label: String, text: String) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", glass_style(18, Vector4(8, 6, 16, 6), 0.8))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	row.add_child(glyph(pad_label, key_label, 26))
	row.add_child(label(text, 17, Color.WHITE, 700))
	p.add_child(row)
	return p


## Small tag pill ("DELIVER", "PICK UP").
static func tag(text: String, col := ACCENT) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", row_style(8, Vector4(10, 1, 10, 2), col))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	p.add_child(label(text, 14, Color.WHITE, 800))
	return p


## Cream HUD pill (timer / money / battery).
static func pill_style(pad := Vector4(12, 6, 16, 6)) -> StyleBoxFlat:
	var s := paper_style(16, pad)
	s.shadow_size = 10
	s.shadow_color = Color(0.1, 0.05, 0.02, 0.22)
	s.shadow_offset = Vector2(0, 3)
	return s


## Dark menu row button with a white icon (main menu / garage side menu).
static func menu_button(text: String, icon_name: String, primary := false, sub := "") -> Button:
	var b := Button.new()
	b.text = ""
	b.custom_minimum_size = Vector2(320, 64 if sub == "" else 70)
	b.focus_mode = Control.FOCUS_ALL
	var n := StyleBoxFlat.new()
	n.bg_color = ACCENT if primary else Color(GLASS, 0.82)
	n.set_corner_radius_all(14)
	n.anti_aliasing = true
	if primary:
		n.shadow_color = Color(ACCENT_DARK, 0.35)
		n.shadow_size = 14
		n.shadow_offset = Vector2(0, 4)
	var h := n.duplicate() as StyleBoxFlat
	h.bg_color = ACCENT.lightened(0.06) if primary else Color(0.22, 0.19, 0.17, 0.9)
	var f := h.duplicate() as StyleBoxFlat
	f.border_color = Color.WHITE
	f.set_border_width_all(2)
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", h)
	b.add_theme_stylebox_override("pressed", n)
	b.add_theme_stylebox_override("focus", f)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(row)
	row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	row.offset_left = 20
	row.offset_right = -16
	row.add_child(icon(icon_name, 26, Color.WHITE))
	var v := VBoxContainer.new()
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", -4)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(label(text, 21, Color.WHITE, 800))
	if sub != "":
		v.add_child(label(sub, 13, Color(1, 1, 1, 0.78), 600))
	row.add_child(v)
	b.pressed.connect(func(): Audio.play("ui_click"))
	b.mouse_entered.connect(func(): b.grab_focus())
	return b


## Cream list row button with a dark icon (pause menu). primary = accent.
static func row_button(text: String, icon_name: String, primary := false) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2(0, 52)
	b.focus_mode = Control.FOCUS_ALL
	var n := row_style(12, Vector4(0, 0, 0, 0), ACCENT if primary else PAPER_2)
	var h := row_style(12, Vector4(0, 0, 0, 0), ACCENT.lightened(0.06) if primary else PAPER_2.darkened(0.04))
	var f := h.duplicate() as StyleBoxFlat
	f.border_color = ACCENT_DARK if primary else INK
	f.set_border_width_all(2)
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", h)
	b.add_theme_stylebox_override("pressed", n)
	b.add_theme_stylebox_override("focus", f)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(row)
	row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	row.offset_left = 22
	var fg := Color.WHITE if primary else INK
	row.add_child(icon(icon_name, 24, fg))
	var l := label(text, 19, fg, 800)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(l)
	b.pressed.connect(func(): Audio.play("ui_click"))
	b.mouse_entered.connect(func(): b.grab_focus())
	return b


## Big call-to-action with a play icon.
static func cta(text: String, size := 26, with_icon := "play") -> Button:
	var b := button("", ACCENT, Color.WHITE, size)
	b.text = text
	if with_icon != "":
		b.icon = icon_tex(with_icon)
		b.add_theme_constant_override("icon_max_width", 26)
		b.add_theme_constant_override("h_separation", 12)
	b.add_theme_font_size_override("font_size", size)
	return b

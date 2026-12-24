class_name CityBadge
extends PanelContainer
## Dark pill with the city's landmark glyph, name and tagline. Pops in at the
## start of a shift.

var _icon: Control


func _ready() -> void:
	add_theme_stylebox_override("panel", UISkin.box("slate_glass", 26, Vector4(14, 8, 22, 10)))
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var city := Cities.current()
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	add_child(row)
	_icon = Control.new()
	_icon.custom_minimum_size = Vector2(54, 60)
	_icon.draw.connect(func(): draw_landmark(_icon, Rect2(Vector2.ZERO, _icon.size), city["id"], Color.WHITE))
	row.add_child(_icon)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -6)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(UIKit.label("SHIFT %d · %s" % [Career.level() + 1, Career.shift_name().to_upper()], 15, UIKit.PEACH, 700))
	v.add_child(UIKit.display(city["name"], 38, Color.WHITE))
	v.add_child(UIKit.label(city["tagline"], 17, Color(1, 1, 1, 0.75), 600))
	row.add_child(v)


## Tiny white landmark silhouettes per city (shared with menus).
static func draw_landmark(ci: CanvasItem, r: Rect2, id: String, col: Color) -> void:
	var c := r.get_center()
	var b := r.end.y - 4
	var h := r.size.y - 8
	match id:
		"amsterdam":
			var w := r.size.x * 0.62
			var l := c.x - w * 0.5
			ci.draw_colored_polygon(PackedVector2Array([Vector2(l, b), Vector2(l, b - h * 0.62), Vector2(l + w * 0.18, b - h * 0.62), Vector2(l + w * 0.18, b - h * 0.78), Vector2(l + w * 0.36, b - h * 0.78), Vector2(l + w * 0.5, b - h), Vector2(l + w * 0.64, b - h * 0.78), Vector2(l + w * 0.82, b - h * 0.78), Vector2(l + w * 0.82, b - h * 0.62), Vector2(l + w, b - h * 0.62), Vector2(l + w, b)]), col)
			for k in 2:
				ci.draw_rect(Rect2(Vector2(c.x - 6, b - h * (0.5 - k * 0.24)), Vector2(12, 7)), UIKit.NAVY)
		"berlin":
			ci.draw_rect(Rect2(Vector2(c.x - 3, b - h * 0.85), Vector2(6, h * 0.85)), col)
			ci.draw_circle(Vector2(c.x, b - h * 0.6), 9, col)
			ci.draw_rect(Rect2(Vector2(c.x - 1, b - h), Vector2(2, h * 0.2)), col)
		"paris":
			ci.draw_colored_polygon(PackedVector2Array([Vector2(c.x - 18, b), Vector2(c.x - 2, b - h), Vector2(c.x + 2, b - h), Vector2(c.x + 18, b)]), col)
			ci.draw_circle(Vector2(c.x, b), 8, UIKit.NAVY)
		"london":
			ci.draw_rect(Rect2(Vector2(c.x - 7, b - h * 0.8), Vector2(14, h * 0.8)), col)
			ci.draw_colored_polygon(PackedVector2Array([Vector2(c.x - 7, b - h * 0.8), Vector2(c.x, b - h), Vector2(c.x + 7, b - h * 0.8)]), col)
			ci.draw_circle(Vector2(c.x, b - h * 0.62), 4, UIKit.NAVY)
		"tokyo":
			for k in 3:
				var tw := 18.0 - k * 4.0
				var ty := b - k * h * 0.3
				ci.draw_colored_polygon(PackedVector2Array([Vector2(c.x - tw, ty - 4), Vector2(c.x + tw, ty - 4), Vector2(c.x + tw * 0.6, ty - h * 0.18), Vector2(c.x - tw * 0.6, ty - h * 0.18)]), col)
				ci.draw_rect(Rect2(Vector2(c.x - tw * 0.4, ty - 4), Vector2(tw * 0.8, 4)), col)
			ci.draw_rect(Rect2(Vector2(c.x - 1, b - h), Vector2(2, h * 0.15)), col)
		"barcelona":
			for k in 3:
				var x := c.x - 12 + k * 12
				var hh := h * (0.75 + (0.25 if k == 1 else 0.0))
				ci.draw_colored_polygon(PackedVector2Array([Vector2(x - 5, b), Vector2(x, b - hh), Vector2(x + 5, b)]), col)
		_:
			ci.draw_rect(Rect2(Vector2(c.x - 16, b - h * 0.45), Vector2(32, h * 0.45)), col)
			for k in 5:
				var x := c.x - 14 + k * 7
				ci.draw_colored_polygon(PackedVector2Array([Vector2(x - 2, b - h * 0.45), Vector2(x, b - h * (0.7 + (0.25 if k == 2 else 0.0))), Vector2(x + 2, b - h * 0.45)]), col)


func pop_in() -> void:
	visible = true
	pivot_offset = Vector2(0, size.y * 0.5)
	scale = Vector2(0.5, 0.5)
	modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.15)
	tw.parallel().tween_property(self, "scale", Vector2.ONE, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(3.2)
	tw.tween_property(self, "modulate:a", 0.0, 0.4)
	tw.tween_callback(func(): visible = false)

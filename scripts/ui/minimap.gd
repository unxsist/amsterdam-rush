class_name Minimap
extends Control
## Circular minimap that rotates with the camera. Pins clamp to the rim.

const RADIUS := 92.0
const SCALE := 1.15  # px per metre

var main: Node
var map_tex: Texture2D
var layer: Control
var overlay: Control
var font: Font


func setup(m: Node) -> void:
	main = m
	map_tex = ImageTexture.create_from_image(m.builder.minimap_image())


func _ready() -> void:
	font = UIKit.font(700)
	custom_minimum_size = Vector2(RADIUS * 2, RADIUS * 2)
	size = custom_minimum_size
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# Circle that clips the rotating map; overlay (pins, rim) sits on top unclipped.
	var clip := Control.new()
	clip.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	clip.draw.connect(func(): clip.draw_circle(Vector2(RADIUS, RADIUS), RADIUS, Color("7fb6c9")))
	add_child(clip)
	layer = Control.new()
	layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.draw.connect(_draw_layer)
	clip.add_child(layer)
	overlay = Control.new()
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.draw.connect(_draw_overlay)
	add_child(overlay)


func _process(_delta: float) -> void:
	layer.queue_redraw()
	overlay.queue_redraw()


func _xf() -> Transform2D:
	var yaw: float = main.rig.yaw
	var p: Vector3 = main.scooter.global_position
	var t := Transform2D(yaw, Vector2(SCALE, SCALE), 0.0, Vector2(RADIUS, RADIUS))
	return t * Transform2D(0.0, Vector2(-p.x, -p.z))


func _to_map(world: Vector3) -> Vector2:
	return _xf() * Vector2(world.x, world.z)


func _draw_layer() -> void:
	if map_tex == null:
		return
	layer.draw_set_transform_matrix(_xf())
	layer.draw_texture(map_tex, Vector2.ZERO)
	# GPS route
	var guide = main.systems.get("RouteGuide")
	if guide and Game.state != Game.State.TITLE:
		var pts := PackedVector2Array()
		for p: Vector3 in guide.path_points():
			pts.append(Vector2(p.x, p.z))
		if pts.size() > 1:
			layer.draw_polyline(pts, Color(1, 1, 1, 0.9), 7.0 / SCALE, true)
			layer.draw_polyline(pts, UIKit.BLUE, 4.5 / SCALE, true)
	# Drawbridge state
	var bridge = main.systems.get("Drawbridge")
	if bridge and not bridge.passable:
		for c in bridge.cells:
			layer.draw_rect(main.builder.map.rect(c), Color("ff4d4d"))
	# Trams
	var traffic = main.systems.get("Traffic")
	if traffic:
		for e in traffic.positions():
			if e[1] == "tram":
				var p: Vector3 = e[0]
				layer.draw_circle(Vector2(p.x, p.z), 3.0, Color("3d6fd1"))
	layer.draw_set_transform_matrix(Transform2D.IDENTITY)


func _pin(pos: Vector3, col: Color, glyph: String, big := false) -> void:
	var c := Vector2(RADIUS, RADIUS)
	var p := _to_map(pos)
	var r := 13.0 if big else 10.0
	var off := p - c
	var edge := false
	if off.length() > RADIUS - r - 3.0:
		off = off.normalized() * (RADIUS - r - 3.0)
		edge = true
	p = c + off
	overlay.draw_circle(p + Vector2(0, 2), r + 2.0, Color(0, 0, 0, 0.2))
	overlay.draw_circle(p, r + 2.0, Color.WHITE)
	overlay.draw_circle(p, r, col)
	if glyph != "":
		var fs := 15 if big else 12
		var w := font.get_string_size(glyph, HORIZONTAL_ALIGNMENT_CENTER, -1, fs).x
		overlay.draw_string(font, p + Vector2(-w * 0.5, fs * 0.36), glyph, HORIZONTAL_ALIGNMENT_CENTER, -1, fs, Color.WHITE)
	if edge:
		var dir := off.normalized()
		var tip := p + dir * (r + 7.0)
		var side := Vector2(-dir.y, dir.x) * 5.0
		overlay.draw_colored_polygon(PackedVector2Array([tip, p + dir * (r + 1.0) + side, p + dir * (r + 1.0) - side]), col)


func _draw_overlay() -> void:
	var c := Vector2(RADIUS, RADIUS)
	# Frame: thick cream rim with a soft shadow (sheet panel 1).
	overlay.draw_arc(c + Vector2(0, 3), RADIUS + 5.0, 0, TAU, 72, Color(0.1, 0.05, 0.02, 0.22), 8.0, true)
	overlay.draw_arc(c, RADIUS + 3.0, 0, TAU, 72, UIKit.PAPER, 8.0, true)
	overlay.draw_arc(c, RADIUS - 1.0, 0, TAU, 72, Color(UIKit.INK, 0.15), 1.0, true)
	var orders = main.systems.get("Orders")
	if orders:
		for h in orders.hubs:
			_pin(h["zone"], Brand.ACCENT, "⚡" if main.scooter.battery < 35.0 else "", main.scooter.battery < 35.0)
		for o in orders.offers:
			_pin(o.restaurant["zone"], o.color, "!" if o.state == 1 else "…")
		for o in orders.carried:
			_pin(o.address["zone"], o.color, "⌂", true)
	# Player arrow
	var yaw: float = main.rig.yaw
	var h: float = main.scooter.heading
	var a := yaw - h
	var fwd := Vector2(0, -1).rotated(a)
	var side := Vector2(-fwd.y, fwd.x)
	var pts := PackedVector2Array([c + fwd * 13.0, c - fwd * 8.0 + side * 9.0, c - fwd * 4.0, c - fwd * 8.0 - side * 9.0])
	overlay.draw_colored_polygon(pts, Color.WHITE)
	var inner := PackedVector2Array([c + fwd * 9.0, c - fwd * 5.0 + side * 6.0, c - fwd * 2.5, c - fwd * 5.0 - side * 6.0])
	overlay.draw_colored_polygon(inner, Brand.ACCENT)
	# North marker
	var n := c + Vector2(0, -1).rotated(yaw) * (RADIUS - 14.0)
	overlay.draw_circle(n, 11.0, Color("4a3a3c"))
	var w := font.get_string_size("N", HORIZONTAL_ALIGNMENT_CENTER, -1, 14).x
	overlay.draw_string(font, n + Vector2(-w * 0.5, 5.0), "N", HORIZONTAL_ALIGNMENT_CENTER, -1, 14, Color.WHITE)

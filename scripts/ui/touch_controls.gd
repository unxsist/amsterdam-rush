class_name TouchControls
extends Control
## iPad controls (sheet panel 9): a virtual joystick bottom-left, round dark
## Boost and Horn buttons bottom-right. Multi-touch; the mouse also works for
## testing on desktop.

const STICK_R := 92.0
const KNOB_R := 42.0

var scooter: Scooter
var _stick_touch := -99     # touch index driving the joystick
var _knob := Vector2.ZERO   # knob offset from the base centre
var _boost_touch := -99
var _horn_flash := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)


func _base() -> Vector2:
	return Vector2(56.0 + STICK_R, size.y - 56.0 - STICK_R)


func _boost_c() -> Vector2:
	return Vector2(size.x - 70.0 - 62.0, size.y - 64.0 - 62.0)


func _horn_c() -> Vector2:
	return _boost_c() + Vector2(-150.0, 26.0)


func _press(idx: int, p: Vector2) -> bool:
	if p.distance_to(_boost_c()) < 62.0 * 1.3:
		_boost_touch = idx
		return true
	if p.distance_to(_horn_c()) < 46.0 * 1.35:
		scooter.honk()
		_horn_flash = 1.0
		return true
	# Anywhere in the lower-left quarter grabs the stick.
	if p.x < size.x * 0.4 and p.y > size.y * 0.45:
		_stick_touch = idx
		_drag(p)
		return true
	return false


func _release(idx: int) -> void:
	if idx == _stick_touch:
		_stick_touch = -99
		_knob = Vector2.ZERO
	if idx == _boost_touch:
		_boost_touch = -99


func _drag(p: Vector2) -> void:
	_knob = (p - _base()).limit_length(STICK_R)


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventScreenTouch:
		var e := event as InputEventScreenTouch
		if e.pressed:
			if _press(e.index, e.position):
				get_viewport().set_input_as_handled()
		else:
			_release(e.index)
	elif event is InputEventScreenDrag:
		var e := event as InputEventScreenDrag
		if e.index == _stick_touch:
			_drag(e.position)
	elif event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		if DisplayServer.is_touchscreen_available():
			return  # touch already handled; ignore emulated mouse
		var e := event as InputEventMouseButton
		if e.pressed:
			_press(-1, e.position)
		else:
			_release(-1)
	elif event is InputEventMouseMotion and _stick_touch == -1:
		_drag((event as InputEventMouseMotion).position)
	_apply()


func _apply() -> void:
	if scooter == null:
		return
	scooter.touch_vec = _knob / STICK_R
	scooter.touch_drift = _boost_touch != -99
	queue_redraw()


func _process(delta: float) -> void:
	if _horn_flash > 0.0:
		_horn_flash = maxf(_horn_flash - delta * 3.0, 0.0)
		queue_redraw()


func _disc(c: Vector2, r: float, on: bool) -> void:
	draw_circle(c + Vector2(0, 4), r, Color(0, 0, 0, 0.14))
	draw_circle(c, r, Color(UIKit.GLASS, 0.9 if on else 0.72))
	draw_arc(c, r - 1.0, 0, TAU, 64, Color(1, 1, 1, 0.14), 2.0, true)


func _draw() -> void:
	# Joystick: soft glass base with direction ticks, paper knob.
	var b := _base()
	draw_circle(b, STICK_R, Color(UIKit.GLASS, 0.38))
	draw_arc(b, STICK_R - 1.0, 0, TAU, 72, Color(1, 1, 1, 0.22), 2.0, true)
	for i in 4:
		var a := i * PI * 0.5
		var d := Vector2(cos(a), sin(a))
		var tip := b + d * (STICK_R - 16.0)
		var side := d.orthogonal() * 7.0
		draw_colored_polygon(PackedVector2Array([tip + d * 7.0, tip - d * 2.0 + side, tip - d * 2.0 - side]), Color(1, 1, 1, 0.5))
	var k := b + _knob
	draw_circle(k + Vector2(0, 5), KNOB_R, Color(0, 0, 0, 0.18))
	draw_circle(k, KNOB_R, UIKit.PAPER)
	draw_circle(k, KNOB_R - 10.0, UIKit.PAPER_2)
	# Boost (hold to drift, let go to boost) and horn.
	var on := _boost_touch != -99
	var bc := _boost_c()
	_disc(bc, 62.0 * (0.94 if on else 1.0), on)
	if on:
		draw_arc(bc, 62.0, 0, TAU, 64, UIKit.ACCENT, 4.0, true)
	UIKit.draw_icon(self, "lightning", bc + Vector2(0, -8), 46, UIKit.ACCENT if on else Color.WHITE)
	_label(bc + Vector2(0, 34), "Boost")
	var hc := _horn_c()
	_disc(hc, 46.0 * (1.0 - _horn_flash * 0.08), _horn_flash > 0.0)
	UIKit.draw_icon(self, "megaphone", hc + Vector2(0, -6), 32, Color.WHITE.lerp(UIKit.GOLD, _horn_flash))
	_label(hc + Vector2(0, 26), "Horn")


func _label(c: Vector2, t: String) -> void:
	var f := UIKit.font(800)
	var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_CENTER, -1, 13).x
	draw_string(f, c + Vector2(-w * 0.5, 4), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(1, 1, 1, 0.85))

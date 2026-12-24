class_name DeliveryCard
extends Control
## "Delivery complete!" card (sheet panel 2): cream card with a green check
## badge on top, the food on the left, payout + tip on the right.

const QUOTES := {
	5: ["Perfect, still hot!", "Wow, that was fast!", "Best rider in town!", "Yum yum yum!"],
	4: ["Lovely, thank you!", "Just in time!", "Smells amazing!"],
	3: ["Thanks, all good.", "Not bad at all."],
	2: ["Hmm, a bit cold…", "Took a while, huh?"],
	1: ["It's… soup now.", "Did you take the long way?"],
}

var card: PanelContainer
var food: TextureRect
var title_l: Label
var money_l: Label
var tip_l: Label
var stars_c: Control
var badge: Control
var _stars := 0
var _shown := 0.0
var _tw: Tween


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	card = PanelContainer.new()
	card.add_theme_stylebox_override("panel", UIKit.pill_style(Vector4(22, 20, 30, 18)))
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(card)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 18)
	card.add_child(row)
	food = TextureRect.new()
	food.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	food.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	food.custom_minimum_size = Vector2(96, 96)
	row.add_child(food)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(v)
	title_l = UIKit.label("Delivery complete!", 24, UIKit.INK, 900)
	v.add_child(title_l)
	var mr := HBoxContainer.new()
	mr.add_theme_constant_override("separation", 8)
	mr.add_child(UIKit.icon_rect("coin", 24))
	money_l = UIKit.label("", 21, UIKit.INK, 800)
	mr.add_child(money_l)
	v.add_child(mr)
	var tr := HBoxContainer.new()
	tr.add_theme_constant_override("separation", 8)
	tr.add_child(UIKit.icon("heart", 22, UIKit.RED))
	tip_l = UIKit.label("", 18, UIKit.MUTED, 700)
	tr.add_child(tip_l)
	v.add_child(tr)
	stars_c = Control.new()
	stars_c.custom_minimum_size = Vector2(130, 24)
	stars_c.draw.connect(func():
		for i in 5:
			var k := clampf(_shown * 6.0 - i, 0.0, 1.0)
			UIKit.draw_star(stars_c, Vector2(11 + i * 25, 12), 10.0 * (0.6 + 0.4 * k), UIKit.GOLD if i < _stars and k > 0.0 else Color(UIKit.INK, 0.14)))
	v.add_child(stars_c)
	badge = Control.new()
	badge.custom_minimum_size = Vector2(56, 56)
	badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	badge.draw.connect(func():
		var c := badge.size * 0.5
		badge.draw_circle(c, 27, Color.WHITE)
		badge.draw_circle(c, 23, UIKit.GREEN)
		UIKit.draw_icon(badge, "check", c, 28, Color.WHITE))
	add_child(badge)
	visible = false


func show_result(customer: String, total: float, stars: int, root_size: Vector2, tip := 0.0, food_name := "") -> void:
	_stars = stars
	money_l.text = Brand.money(total)
	var pool: Array = QUOTES.get(stars, QUOTES[3])
	tip_l.text = "%s: “%s”" % [customer, pool[randi() % pool.size()]] if tip <= 0.0 else "Tip %s · %s" % [Brand.money(tip), customer]
	title_l.text = "Perfect delivery!" if stars == 5 else "Delivery complete!"
	food.texture = Tex.icon(food_name) if food_name != "" else Tex.icon("pizza")
	visible = true
	card.reset_size()
	await get_tree().process_frame
	card.reset_size()
	size = card.size
	position = Vector2((root_size.x - card.size.x) * 0.5, root_size.y * 0.16)
	badge.position = Vector2((card.size.x - 56) * 0.5, -30)
	_shown = 0.0
	if _tw:
		_tw.kill()
	pivot_offset = card.size * 0.5
	scale = Vector2(0.92, 0.92)
	modulate.a = 0.0
	_tw = create_tween()
	_tw.tween_property(self, "modulate:a", 1.0, 0.18)
	_tw.parallel().tween_property(self, "scale", Vector2.ONE, 0.32).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_tw.parallel().tween_property(self, "_shown", 1.0, 0.9).set_delay(0.15)
	_tw.tween_interval(1.9)
	_tw.tween_property(self, "modulate:a", 0.0, 0.3)
	_tw.tween_callback(func(): visible = false)


func _process(_d: float) -> void:
	if visible:
		stars_c.queue_redraw()

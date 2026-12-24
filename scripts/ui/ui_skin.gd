class_name UISkin
## Thin adapter: older screens ask for named "skins"; everything now maps onto
## the two flat surfaces of the design system (UIKit paper / glass) and its
## three button kinds. No gradients, bevels or lips.


static func box(style: String, radius := 18, pad := Vector4(18, 10, 18, 10), _shadow := 10, _depth := 0, _pressed := false, _lighten := 0.0) -> StyleBox:
	var r := mini(radius, UIKit.R_PANEL)
	match style:
		"slate", "slate_glass", "dark":
			# "slate" = modal surface (solid), others = HUD glass
			return UIKit.glass_style(mini(r, UIKit.R_PANEL), pad, 0.97 if style == "slate" else 0.62)
		"peach", "disabled":
			return UIKit.row_style(mini(r, 14), pad, UIKit.PAPER_2)
		"accent":
			var s := UIKit.row_style(mini(r, 14), pad, UIKit.ACCENT)
			return s
		"blue", "green", "pink":
			var col: Color = {"blue": UIKit.BLUE, "green": UIKit.GREEN, "pink": Color("e7799b")}[style]
			return UIKit.row_style(mini(r, 14), pad, col)
		_:
			return UIKit.paper_style(r, pad)


static func panel(style := "cream", radius := 18, pad := Vector4(18, 12, 18, 12)) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", box(style, radius, pad))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return p


static func style_button(b: Button, style: String, _radius := 14, _depth := 6) -> void:
	var kind := "secondary"
	if style == "accent":
		kind = "primary"
	elif style in ["slate", "slate_glass", "dark"]:
		kind = "ghost"
	UIKit.style_button(b, kind)

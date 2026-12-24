class_name Tex
## Procedural UI textures (circles, rings) and icon loading with fallbacks.

static var _cache := {}


static func circle(size: int, fill: Color, border: Color = Color(0, 0, 0, 0), border_w := 0.0) -> ImageTexture:
	var key := "c%d%s%s%f" % [size, fill.to_html(), border.to_html(), border_w]
	if _cache.has(key):
		return _cache[key]
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	var r := size * 0.5
	for y in size:
		for x in size:
			var d := Vector2(x + 0.5 - r, y + 0.5 - r).length()
			var a := clampf(r - d, 0.0, 1.0)
			var col := fill
			if border_w > 0.0:
				var b := clampf(d - (r - border_w), 0.0, 1.0)
				col = fill.lerp(border, b)
			col.a *= a
			img.set_pixel(x, y, col)
	var t := ImageTexture.create_from_image(img)
	_cache[key] = t
	return t


## Soft round blob (alpha falls off smoothly to the edge): glows, motes.
static func soft_dot(size: int) -> ImageTexture:
	var key := "soft%d" % size
	if _cache.has(key):
		return _cache[key]
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	var r := size * 0.5
	for y in size:
		for x in size:
			var d := Vector2(x + 0.5 - r, y + 0.5 - r).length() / r
			var a := clampf(1.0 - d, 0.0, 1.0)
			img.set_pixel(x, y, Color(1, 1, 1, a * a))
	var t := ImageTexture.create_from_image(img)
	_cache[key] = t
	return t


static func icon(name: String) -> Texture2D:
	var key := "icon_" + name
	if _cache.has(key):
		return _cache[key]
	var path := "res://assets/icons/%s.png" % name
	var t: Texture2D = null
	if ResourceLoader.exists(path):
		t = load(path)
	_cache[key] = t
	return t


## Short text stand-in when an icon PNG doesn't exist yet.
static func glyph(name: String) -> String:
	return {
		"pizza": "🍕", "ramen": "🍜", "fries": "🍟", "sushi": "🍣", "icecream": "🍦",
		"burger": "🍔", "battery": "⚡", "house": "⌂", "coin": "€", "star": "★",
	}.get(name, "•")

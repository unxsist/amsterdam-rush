class_name CityMap
## A city district as an ASCII grid (layout comes from Cities). Column = +X, row = +Z.
##   #  houses            .  street          t  tram street
##   ~  canal             =  fixed bridge    D  drawbridge
##   P  plaza             G  park            H  hub
##   S  beach sand (rideable)
##   1-6 restaurants (per city, see Cities)
## Cells are CELL (8 m) square, except rows and columns that hold no
## buildings (the streets between blocks): those are WIDE, so the streets
## are roomy while house blocks keep their size.

const CELL := 8.0
const WIDE := 12.0

var rows: Array = []

const DIRS := [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]  # N E S W

var width := 0
var height := 0
var col_w := PackedFloat32Array()
var row_h := PackedFloat32Array()
var col_x := PackedFloat32Array()   # left edge of each column (+1 entry: total width)
var row_z := PackedFloat32Array()


func _init() -> void:
	rows = Cities.current()["map"]
	height = rows.size()
	width = (rows[0] as String).length()
	for x in width:
		col_w.append(WIDE if _open_line(range(1, height - 1).map(func(y): return at(Vector2i(x, y)))) else CELL)
	for y in height:
		row_h.append(WIDE if _open_line(range(1, width - 1).map(func(x): return at(Vector2i(x, y)))) else CELL)
	col_x = _prefix(col_w)
	row_z = _prefix(row_h)


## A row/column is a street (gets WIDE) if it has no buildings and is not a canal.
static func _open_line(chars: Array) -> bool:
	var water := 0
	for ch: String in chars:
		if is_building_ch(ch):
			return false
		if ch == "~":
			water += 1
	return water < chars.size() * 0.5


static func _prefix(sizes: PackedFloat32Array) -> PackedFloat32Array:
	var out := PackedFloat32Array([0.0])
	for v in sizes:
		out.append(out[out.size() - 1] + v)
	return out


func at(c: Vector2i) -> String:
	if c.x < 0 or c.y < 0 or c.x >= width or c.y >= height:
		return "#"
	return (rows[c.y] as String)[c.x]


func in_bounds(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < width and c.y < height


static func is_building_ch(ch: String) -> bool:
	return ch == "#" or ch == "H" or (ch >= "1" and ch <= "9")


func is_building(c: Vector2i) -> bool:
	return is_building_ch(at(c))


func is_water(c: Vector2i) -> bool:
	return at(c) == "~"


## Ground you can ride on (drawbridge state handled by the bridge itself).
func is_drivable(c: Vector2i) -> bool:
	var ch := at(c)
	return ch in [".", "t", "=", "D", "P", "G", "S"]


## Cells used by the traffic graph for cars & bikes.
func is_road(c: Vector2i) -> bool:
	var ch := at(c)
	return ch in [".", "t", "=", "D"]


func center(c: Vector2i) -> Vector3:
	var sz := size(c)
	return origin(c) + Vector3(sz.x * 0.5, 0.0, sz.y * 0.5)


func origin(c: Vector2i) -> Vector3:
	return Vector3(_edge(col_x, c.x), 0.0, _edge(row_z, c.y))


## Cell size in metres (x, z). Outside the map cells continue at CELL.
func size(c: Vector2i) -> Vector2:
	return Vector2(col_w[c.x] if c.x >= 0 and c.x < width else CELL,
		row_h[c.y] if c.y >= 0 and c.y < height else CELL)


## Half the cell's extent along direction d (distance from centre to that side).
func half(c: Vector2i, d: Vector2i) -> float:
	var sz := size(c)
	return (sz.x if d.x != 0 else sz.y) * 0.5


func rect(c: Vector2i) -> Rect2:
	var o := origin(c)
	return Rect2(o.x, o.z, size(c).x, size(c).y)


func cell_of(p: Vector3) -> Vector2i:
	return Vector2i(_index(col_x, p.x), _index(row_z, p.z))


func size_m() -> Vector2:
	return Vector2(col_x[width], row_z[height])


static func _edge(edges: PackedFloat32Array, i: int) -> float:
	var n := edges.size() - 1
	if i < 0:
		return i * CELL
	if i > n:
		return edges[n] + (i - n) * CELL
	return edges[i]


static func _index(edges: PackedFloat32Array, v: float) -> int:
	var n := edges.size() - 1
	if v < 0.0:
		return floori(v / CELL)
	if v >= edges[n]:
		return n + floori((v - edges[n]) / CELL)
	# binary search: last edge <= v
	var i := edges.bsearch(v, false) - 1
	return clampi(i, 0, n - 1)


static func dir_vec(d: Vector2i) -> Vector3:
	return Vector3(d.x, 0, d.y)


## Rotation (yaw) that turns a model's front (-Z) to face direction d.
static func yaw_for(d: Vector2i) -> float:
	return atan2(-float(d.x), -float(d.y))


## Direction a building cell's frontage faces (first drivable neighbour).
func facing_of(c: Vector2i) -> Vector2i:
	for d: Vector2i in DIRS:
		if is_drivable(c + d):
			return d
	return Vector2i(0, 1)


func cells_where(pred: Callable) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for y in height:
		for x in width:
			var c := Vector2i(x, y)
			if pred.call(c):
				out.append(c)
	return out

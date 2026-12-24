class_name CityBuilder
## Builds the whole district from CityMap: ground, canals, houses, props,
## colliders, plus the gameplay locations (restaurants, hubs, addresses).

## Building cells are always CELL square (wide cells are streets only).
const C := CityMap.CELL
const H := C * 0.5
## Houses are 4 m wide: SUB x SUB subtiles per building cell.
const SUB := int(C / 4.0)
const SIDEWALK := 2.2
const TRAM_SIDEWALK := 1.6
const TRAM_TRACK := 1.3
const CURB_H := 0.12
const WATER_Y := -1.15
const QUAY_DEPTH := -1.8

var COL_ROAD := Color("a8968f")
var COL_TRAM := Color("9a8d8c")
const COL_BIKELANE := Color("d98a7a")
var COL_SIDEWALK := Color("dcc6b2")
const COL_CURB := Color("e2d6cb")
const COL_QUAY_EDGE := Color("d6cdc2")
var COL_PLAZA := Color("e2b99a")
var COL_GRASS := Color("9ccf6a")
const COL_GARDEN := Color("a8d676")
const COL_BRICK := Color("9c5a47")
const COL_BRICK_DARK := Color("6e3f33")
const COL_RAIL := Color("6f747a")
const COL_STRIPE := Color("fbf8f2")

var map: CityMap
var COL_SAND := Color("f6dfa8")
var plaza_rect := Rect2i()
var park_rect := Rect2i()
var landmark_pos := Vector3.INF
var landmark_node: Node3D
var rng := RandomNumberGenerator.new()
var batch := MeshBatcher.new()
var root: Node3D
var body: StaticBody3D
var ground_mat: ShaderMaterial
var water_mat: ShaderMaterial

# Gameplay info collected while building
var restaurants: Array[Dictionary] = []
var hubs: Array[Dictionary] = []
var addresses: Array[Dictionary] = []
var drawbridge_cells: Array[Vector2i] = []
var blocks: Array[Rect2] = []        # building blocks (world xz rects)
var open_areas: Array[Rect2] = []    # plaza / park rects
var tram_stops: Array[Vector3] = []
var labels: Array[Dictionary] = []   # restaurant/hub signs to create
var light_pools: Array[Array] = []   # [pos, radius, colour]
var sit_spots: Array[Dictionary] = []   # {pos, yaw} benches & cafe chairs
var organ_pos := Vector3.INF
var pigeon_spots: Array[Vector3] = []
var bunting_spans: Array[Array] = []   # [a, b] anchor points across streets


func build(parent: Node3D, seed_value := 1234) -> Node3D:
	map = CityMap.new()
	var g: Dictionary = Cities.current().get("ground", {})
	COL_ROAD = g.get("road", COL_ROAD)
	COL_TRAM = g.get("road", COL_TRAM).darkened(0.06)
	COL_SIDEWALK = g.get("sidewalk", COL_SIDEWALK)
	COL_PLAZA = g.get("plaza", COL_PLAZA)
	COL_GRASS = g.get("grass", COL_GRASS)
	COL_SAND = g.get("sand", COL_SAND)
	plaza_rect = _rect_of("P")
	park_rect = _rect_of("G")
	rng.seed = seed_value
	root = Node3D.new()
	root.name = "City"
	parent.add_child(root)
	body = StaticBody3D.new()
	body.name = "CityCollision"
	root.add_child(body)

	ground_mat = ShaderMaterial.new()
	ground_mat.shader = load("res://shaders/ground.gdshader")
	water_mat = ShaderMaterial.new()
	water_mat.shader = load("res://shaders/water.gdshader")

	var t0 := Time.get_ticks_msec()
	_build_ground()
	_build_backdrop()
	_build_water_and_quays()
	_build_buildings()
	_build_props()
	_build_bridges()
	_build_colliders()
	_find_blocks()

	var ground_node := Node3D.new()
	ground_node.name = "Static"
	root.add_child(ground_node)
	var surfaces := batch.build(ground_node)
	print("[city] built in %d ms, %d surfaces, %d addresses" % [Time.get_ticks_msec() - t0, surfaces, addresses.size()])
	_build_signs()
	_build_light_pools()
	return root


func _build_light_pools() -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var q := PlaneMesh.new()
	q.size = Vector2(2, 2)
	mm.mesh = q
	mm.instance_count = light_pools.size()
	for i in light_pools.size():
		var lp: Array = light_pools[i]
		var r: float = lp[1]
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(r, 1, r)), (lp[0] as Vector3) + Vector3(0, 0.2, 0)))
		mm.set_instance_color(i, lp[2])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/light_pool.gdshader")
	mmi.material_override = m
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mmi)


# --- geometry helpers -------------------------------------------------------

func _quad(pos: Vector3, a: Vector3, b: Vector3, normal: Vector3, col: Color, pattern: float, mat: Material = null) -> void:
	# Quad spanning pos, pos+a, pos+a+b, pos+b
	var v := PackedVector3Array([pos, pos + a, pos + a + b, pos + b])
	var n := PackedVector3Array([normal, normal, normal, normal])
	var c := PackedColorArray([col, col, col, col])
	var uv := PackedVector2Array([Vector2(pattern, 0), Vector2(pattern, 0), Vector2(pattern, 0), Vector2(pattern, 0)])
	var cross := a.cross(b)
	var idx: PackedInt32Array
	if cross.dot(normal) < 0.0:
		idx = PackedInt32Array([0, 1, 2, 0, 2, 3])
	else:
		idx = PackedInt32Array([0, 2, 1, 0, 3, 2])
	batch.add_arrays(pos + (a + b) * 0.5, mat if mat else ground_mat, v, n, c, uv, idx)


## Flat horizontal rect (x0,z0)-(x1,z1) at height y.
func _flat(x0: float, z0: float, x1: float, z1: float, y: float, col: Color, pattern: float) -> void:
	_quad(Vector3(x0, y, z0), Vector3(x1 - x0, 0, 0), Vector3(0, 0, z1 - z0), Vector3.UP, col, pattern)


## A raised slab (sidewalk) with its visible side faces.
func _slab(x0: float, z0: float, x1: float, z1: float, h: float, col: Color, side_col: Color, pattern: float) -> void:
	_flat(x0, z0, x1, z1, h, col, pattern)
	_quad(Vector3(x0, 0, z0), Vector3(x1 - x0, 0, 0), Vector3(0, h, 0), Vector3.FORWARD, side_col, 0)
	_quad(Vector3(x0, 0, z1), Vector3(x1 - x0, 0, 0), Vector3(0, h, 0), Vector3.BACK, side_col, 0)
	_quad(Vector3(x0, 0, z0), Vector3(0, 0, z1 - z0), Vector3(0, h, 0), Vector3.LEFT, side_col, 0)
	_quad(Vector3(x1, 0, z0), Vector3(0, 0, z1 - z0), Vector3(0, h, 0), Vector3.RIGHT, side_col, 0)


func _side_rect(c: Vector2i, d: Vector2i, depth: float) -> Rect2:
	# Strip of `depth` metres inside cell c along its side d (xz rect).
	var r := map.rect(c)
	match d:
		Vector2i(0, -1): return Rect2(r.position.x, r.position.y, r.size.x, depth)
		Vector2i(0, 1): return Rect2(r.position.x, r.end.y - depth, r.size.x, depth)
		Vector2i(-1, 0): return Rect2(r.position.x, r.position.y, depth, r.size.y)
		_: return Rect2(r.end.x - depth, r.position.y, depth, r.size.y)


## Fill a whole cell's ground.
func _fill(c: Vector2i, y: float, col: Color, pattern: float) -> void:
	var r := map.rect(c)
	_flat(r.position.x, r.position.y, r.end.x, r.end.y, y, col, pattern)


func _slab_rect(r: Rect2, h: float, col: Color, side_col: Color, pattern: float) -> void:
	_slab(r.position.x, r.position.y, r.end.x, r.end.y, h, col, side_col, pattern)


# --- backdrop ---------------------------------------------------------------
# The low chase camera sees past the district's edge. A band of cells around
# the map continues its canals and streets, with a row of (non-gameplay)
# houses and trees, then ground or open sea fades into the fog.

const BAND := 3
const BACKDROP_EXTENT := 420.0


## Map character for any cell: the real map inside, the continued edge in the
## backdrop band, "~"/"" beyond (open sea or plain ground).
func _ext(c: Vector2i) -> String:
	if map.in_bounds(c):
		return map.at(c)
	var cc := Vector2i(clampi(c.x, 0, map.width - 1), clampi(c.y, 0, map.height - 1))
	var dist := maxi(absi(c.x - cc.x), absi(c.y - cc.y))
	if dist > BAND:
		return "~" if _sea_side(c) else ""
	var ch := map.at(cc)
	if ch in ["~", "=", "D"]:
		return "~"
	if ch in ["t", "S"]:
		return ch
	return "#"


## Is the open area past this edge sea? (Barcelona's beach side.)
func _sea_side(c: Vector2i) -> bool:
	var line := ""
	if c.y >= map.height:
		line = map.rows[map.height - 1]
	elif c.y < 0:
		line = map.rows[0]
	else:
		return false
	return line.count("~") > line.length() * 0.8


func _build_backdrop() -> void:
	for y in range(-BAND, map.height + BAND):
		for x in range(-BAND, map.width + BAND):
			var c := Vector2i(x, y)
			if map.in_bounds(c):
				continue
			var o := map.origin(c)
			var ch := _ext(c)
			match ch:
				"~":
					_water_cell(c)
				"t":
					_fill(c, 0.0, COL_TRAM, 5)
				"S":
					_fill(c, 0.0, COL_SAND, 7)
				_:
					_fill(c, 0.0, COL_GARDEN, 3)
					_backdrop_cell(c)
	# Open ground (or sea) out to the fog.
	var lo := map.origin(Vector2i(-BAND, -BAND))
	var hi := map.origin(Vector2i(map.width + BAND, map.height + BAND))
	var x0 := lo.x
	var z0 := lo.z
	var x1 := hi.x
	var z1 := hi.z
	var e := BACKDROP_EXTENT
	var far := COL_GRASS.lerp(COL_SIDEWALK, 0.55)
	for r: Rect2 in [Rect2(x0 - e, z0 - e, x1 - x0 + 2 * e, e), Rect2(x0 - e, z1, x1 - x0 + 2 * e, e),
			Rect2(x0 - e, z0, e, z1 - z0), Rect2(x1, z0, e, z1 - z0)]:
		var probe := map.cell_of(Vector3(r.get_center().x, 0, r.get_center().y))
		if _ext(probe) == "~":
			var v := PackedVector3Array([Vector3(r.position.x, WATER_Y, r.position.y), Vector3(r.end.x, WATER_Y, r.position.y),
				Vector3(r.end.x, WATER_Y, r.end.y), Vector3(r.position.x, WATER_Y, r.end.y)])
			batch.add_arrays(Vector3(r.get_center().x, 0, r.get_center().y), water_mat, v,
				PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP]),
				PackedColorArray([Color.WHITE, Color.WHITE, Color.WHITE, Color.WHITE]),
				PackedVector2Array([Vector2(40, 0), Vector2(40, 0), Vector2(40, 0), Vector2(40, 0)]),
				PackedInt32Array([0, 2, 1, 0, 3, 2]))
		else:
			_flat(r.position.x, r.position.y, r.end.x, r.end.y, -0.02, far, 3)


## Backdrop houses: the row facing the district, trees behind.
func _backdrop_cell(c: Vector2i) -> void:
	var inward := Vector2i(signi(clampi(c.x, 0, map.width - 1) - c.x), signi(clampi(c.y, 0, map.height - 1) - c.y))
	var ring := maxi(absi(c.x - clampi(c.x, 0, map.width - 1)), absi(c.y - clampi(c.y, 0, map.height - 1)))
	var o := map.origin(c)
	var nx := int(map.size(c).x / 4.0)
	var nz := int(map.size(c).y / 4.0)
	for sy in nz:
		for sx in nx:
			var p := o + Vector3(sx * 4.0 + 2.0, 0, sy * 4.0 + 2.0)
			# depth of this subtile from the district side (0 = nearest)
			var depth := 0
			if inward.x != 0:
				depth = (nx - 1 - sx) if inward.x > 0 else sx
			elif inward.y != 0:
				depth = (nz - 1 - sy) if inward.y > 0 else sy
			var corner := inward.x != 0 and inward.y != 0
			if ring == 1 and not corner and depth == 0:
				_place_house(p, inward, c, false)
			elif rng.randf() < (0.4 if ring == 1 else 0.2):
				_tree(p + Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)), 0.0)


func _is_waterish(c: Vector2i) -> bool:
	var ch := _ext(c)
	return ch == "~" or ch == "=" or ch == "D"


# --- ground -----------------------------------------------------------------

func _build_ground() -> void:
	for y in map.height:
		for x in map.width:
			var c := Vector2i(x, y)
			var ch := map.at(c)
			var o := map.origin(c)
			match ch:
				".":
					_fill(c, 0.0, COL_ROAD, 1)
					_street_edges(c)
				"t":
					_fill(c, 0.0, COL_TRAM, 5)
					_tram_details(c)
					_street_edges(c)
				"P":
					_fill(c, 0.0, COL_PLAZA, 2)
				"G":
					_fill(c, 0.0, COL_GRASS, 3)
					# little path through the park
					var r := map.rect(c)
					var mid := map.center(c)
					if (x - park_rect.position.x) % 3 == 1:
						_flat(mid.x - 1.1, r.position.y, mid.x + 1.1, r.end.y, 0.015, COL_SIDEWALK, 2)
					if y == park_rect.position.y and park_rect.size.y > 1:
						_flat(r.position.x, r.end.y - 1.1, r.end.x, r.end.y + 1.1, 0.02, COL_SIDEWALK, 2)
				"S":
					_fill(c, 0.0, COL_SAND, 7)


func sidewalk_width(c: Vector2i) -> float:
	return TRAM_SIDEWALK if map.at(c) == "t" else SIDEWALK


func _street_edges(c: Vector2i) -> void:
	# Sidewalks along buildings, stone edges along canals.
	var sw := sidewalk_width(c)
	for d: Vector2i in CityMap.DIRS:
		var n := c + d
		if map.is_building(n):
			_slab_rect(_side_rect(c, d, sw), CURB_H, COL_SIDEWALK, COL_CURB, 4)
		elif _is_waterish(n) and map.at(n) == "~":
			_slab_rect(_side_rect(c, d, 0.55), CURB_H, COL_QUAY_EDGE, COL_CURB, 4)
	# Corner squares where a building block's corner touches diagonally.
	for dx in [-1, 1]:
		for dy in [-1, 1]:
			var diag := c + Vector2i(dx, dy)
			if map.is_building(diag) and not map.is_building(c + Vector2i(dx, 0)) and not map.is_building(c + Vector2i(0, dy)):
				var r := map.rect(c)
				var x0: float = r.position.x if dx < 0 else r.end.x - SIDEWALK
				var z0: float = r.position.y if dy < 0 else r.end.y - SIDEWALK
				_slab(x0, z0, x0 + SIDEWALK, z0 + SIDEWALK, CURB_H, COL_SIDEWALK, COL_CURB, 4)


func _tram_details(c: Vector2i) -> void:
	var r := map.rect(c)
	var cz := map.center(c).z
	# Two tracks (rails 1.44 apart) either side of the centre line.
	for track in [-TRAM_TRACK, TRAM_TRACK]:
		for rail in [-0.72, 0.72]:
			var z: float = cz + track + rail
			_flat(r.position.x, z - 0.06, r.end.x, z + 0.06, 0.012, COL_RAIL, 0)
	# Zebra crossings where cross streets meet the tram street
	var north := map.at(c + Vector2i(0, -1))
	var south := map.at(c + Vector2i(0, 1))
	if north == "." or south == "." or north == "P" or south == "P":
		var n := int((r.size.x - 1.8) / 1.12)
		var x_start := r.position.x + (r.size.x - (n - 1) * 1.12 - 0.6) * 0.5
		for i in n:
			var x0 := x_start + i * 1.12
			_flat(x0, r.position.y + 0.4, x0 + 0.6, r.end.y - 0.4, 0.016, COL_STRIPE, 0)


# --- water ------------------------------------------------------------------

func _bank_distance(p: Vector3) -> float:
	var c := map.cell_of(p)
	var best := 99.0
	for dy in range(-2, 3):
		for dx in range(-2, 3):
			var n := c + Vector2i(dx, dy)
			if _ext(n) == "":
				continue
			if _is_waterish(n):
				continue
			var r := map.rect(n)
			var qx := clampf(p.x, r.position.x, r.end.x)
			var qz := clampf(p.z, r.position.y, r.end.y)
			best = minf(best, Vector2(p.x - qx, p.z - qz).length())
	return best


func _build_water_and_quays() -> void:
	for y in map.height:
		for x in map.width:
			var c := Vector2i(x, y)
			if _is_waterish(c):
				_water_cell(c)


func _water_cell(c: Vector2i) -> void:
	var steps := 4
	var o := map.origin(c)
	var sz := map.size(c)
	var sx := sz.x / steps
	var sy := sz.y / steps
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var cols := PackedColorArray()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	for j in steps + 1:
		for i in steps + 1:
			var p := Vector3(o.x + i * sx, WATER_Y, o.z + j * sy)
			verts.append(p)
			normals.append(Vector3.UP)
			cols.append(Color.WHITE)
			uvs.append(Vector2(_bank_distance(p), 0))
	for j in steps:
		for i in steps:
			var a := j * (steps + 1) + i
			idx.append_array([a, a + 1, a + steps + 2, a, a + steps + 2, a + steps + 1])
	batch.add_arrays(map.center(c), water_mat, verts, normals, cols, uvs, idx)
	# Quay walls toward non-water neighbours
	for d: Vector2i in CityMap.DIRS:
		if _is_waterish(c + d):
			continue
		var r := _side_rect(c, d, 0.0)
		var p0 := Vector3(r.position.x, QUAY_DEPTH, r.position.y)
		var along := Vector3(sz.x, 0, 0) if d.y != 0 else Vector3(0, 0, sz.y)
		var inward := -CityMap.dir_vec(d)
		if d.y > 0 or d.x > 0:
			p0 += CityMap.dir_vec(d) * map.half(c, d) * 2.0
		_quad(p0, along, Vector3(0, -QUAY_DEPTH, 0), inward, COL_BRICK, 0)
		# darker wet band just above the waterline
		var band := Vector3(p0.x, WATER_Y, p0.z) + inward * 0.01
		_quad(band, along, Vector3(0, 0.35, 0), inward, COL_BRICK_DARK, 0)


# --- buildings --------------------------------------------------------------

const GABLES := ["gable_step", "gable_neck", "gable_bell", "gable_spout", "gable_cornice"]


func _build_buildings() -> void:
	for y in map.height:
		for x in map.width:
			var c := Vector2i(x, y)
			var ch := map.at(c)
			if not CityMap.is_building_ch(ch):
				continue
			var skip_front := Vector2i(-99, -99)
			if ch != "#":
				skip_front = map.facing_of(c)
				_place_storefront(c, ch, skip_front)
			for sy in SUB:
				for sx in SUB:
					_place_subtile(c, Vector2i(sx, sy), skip_front)


func _subtile_exposures(c: Vector2i, s: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var cand: Array[Vector2i] = []
	if s.y == 0: cand.append(Vector2i(0, -1))
	elif s.y == SUB - 1: cand.append(Vector2i(0, 1))
	if s.x == 0: cand.append(Vector2i(-1, 0))
	elif s.x == SUB - 1: cand.append(Vector2i(1, 0))
	for d in cand:
		var n := c + d
		if map.in_bounds(n) and not map.is_building(n):
			out.append(d)
	return out


func _place_subtile(c: Vector2i, s: Vector2i, skip_front: Vector2i) -> void:
	var o := map.origin(c)
	var center := o + Vector3(s.x * 4.0 + 2.0, 0, s.y * 4.0 + 2.0)
	var exp := _subtile_exposures(c, s)
	if skip_front != Vector2i(-99, -99):
		# Storefront occupies the first two subtiles of the facing edge.
		var dv := CityMap.dir_vec(skip_front)
		var local := center - map.center(c)
		var on_front := local.dot(dv) > H - 3.0
		if on_front and local.dot(_side_of(dv)) < _store_along() + 2.5:
			return
	if exp.is_empty():
		_place_backyard(center)
		return
	var d: Vector2i = exp[0]
	if exp.size() > 1 and rng.randf() < 0.5:
		d = exp[1]
	_place_house(center, d, c)


func _place_house(center: Vector3, d: Vector2i, cell: Vector2i, address := true) -> void:
	var r := rng.randf()
	var floors := 3
	if r < 0.28: floors = 2
	elif r > 0.8: floors = 4
	if not address:
		floors = 4 if r > 0.4 else 3
	var yaw := CityMap.yaw_for(d)
	var kit: Dictionary = Cities.current()["kit"]
	var body: String = kit["body"]
	var tops: Array = kit["tops"]
	if not ModelLib.has_model("%s_%d" % [body, floors]):
		body = "house_body"
		tops = GABLES
	var lk: float = kit.get("lean", 0.0)
	var lean := Basis(Vector3.RIGHT, rng.randf_range(-lk, lk)) * Basis(Vector3.FORWARD, rng.randf_range(-lk, lk))
	var basis := Basis(Vector3.UP, yaw) * lean
	var xf := Transform3D(basis, center)
	var tints := {
		"tint": Data.pick(Cities.palette("walls"), rng),
		"tint2": Data.pick(Data.DOORS, rng),
		"roof": Data.pick(Cities.palette("roofs"), rng),
	}
	batch.add_model("%s_%d" % [body, floors], xf, tints)
	var gable: String = tops[rng.randi() % tops.size()]
	batch.add_model(gable, xf * Transform3D(Basis(), Vector3(0, floors * 2.6, 0)), tints)
	if not address:
		return
	_facade_clutter(center, d)
	addresses.append({
		"cell": cell,
		"facing": d,
		"door": center + CityMap.dir_vec(d) * 2.0,
		"zone": center + CityMap.dir_vec(d) * 3.4,
		"floors": floors,
	})


## Little things in front of houses: potted plants by the stoop, wall
## lanterns, a bike with a basket, long planters. Only if the models exist.
func _facade_clutter(center: Vector3, d: Vector2i) -> void:
	var dv := CityMap.dir_vec(d)
	var side := Vector3(dv.z, 0, -dv.x)
	var yaw := CityMap.yaw_for(d)
	var front := center + dv * 2.0
	var r := rng.randf()
	if r < 0.5 and ModelLib.has_model("pot_plant_a"):
		var kinds := ["pot_plant_a", "pot_plant_b", "pot_plant_c"]
		for s in ([-1.0, 1.0] if rng.randf() < 0.5 else [[-1.0, 1.0][rng.randi() % 2]]):
			_prop(kinds[rng.randi() % 3], front + dv * 0.55 + side * s * 1.35, rng.randf() * TAU, {"tint": Data.pick(Cities.palette("flowers"), rng)})
	elif r < 0.62 and ModelLib.has_model("planter_long"):
		_prop("planter_long", front + dv * 0.45 + side * 1.2, yaw, {"tint": Data.pick(Cities.palette("flowers"), rng)})
	elif r < 0.72 and ModelLib.has_model("bike_basket"):
		_prop("bike_basket", front + dv * 0.55 + side * 1.4, yaw + PI * 0.5 + rng.randf_range(-0.15, 0.15), {"tint2": Data.pick(Data.BIKES, rng)})
	if rng.randf() < 0.3 and ModelLib.has_model("wall_lantern"):
		_prop("wall_lantern", front + dv * 0.05 + side * 0.85 + Vector3(0, 2.3, 0), yaw)


func _place_backyard(center: Vector3) -> void:
	if rng.randf() < 0.5:
		var xf := Transform3D(Basis(Vector3.UP, (rng.randi() % 4) * PI * 0.5), center)
		batch.add_model("annex", xf, {"tint": Data.pick(Cities.palette("walls"), rng), "roof": Data.pick(Cities.palette("roofs"), rng)})
	else:
		_flat(center.x - 2, center.z - 2, center.x + 2, center.z + 2, 0.02, COL_GARDEN, 3)
		if rng.randf() < 0.55:
			_prop("tree_round", center + Vector3(rng.randf_range(-0.8, 0.8), 0, rng.randf_range(-0.8, 0.8)), rng.randf() * TAU, {"tint": Data.pick(Cities.palette("trees"), rng)})
		else:
			_prop("bush", center, rng.randf() * TAU)


## Along-street offset of a storefront's centre within its cell (it spans
## the first two 4 m subtiles of the front row).
func _store_along() -> float:
	return -(SUB - 1) * 2.0 + 2.0


static func _side_of(dv: Vector3) -> Vector3:
	return Vector3(dv.z, 0, -dv.x)


func _place_storefront(c: Vector2i, ch: String, d: Vector2i) -> void:
	var center := map.center(c) + CityMap.dir_vec(d) * (H - 2.0) + _side_of(CityMap.dir_vec(d)) * _store_along()
	var yaw := CityMap.yaw_for(d)
	var xf := Transform3D(Basis(Vector3.UP, yaw), center)
	var model := Cities.model_or(Cities.current().get("hub", ""), "hub_front") if ch == "H" \
		else Cities.model_or(Cities.current().get("storefront", ""), "restaurant_front")
	var tints := {"tint": Color("7c4ddb"), "tint2": Color("2d2d2d")}
	if ch != "H":
		var info: Dictionary = Cities.restaurant(ch)
		tints["tint"] = info["awning"]
	batch.add_model(model, xf, tints)
	var wall := {"tint": Data.pick(Cities.palette("walls"), rng), "tint2": Data.pick(Data.DOORS, rng), "roof": Data.pick(Cities.palette("roofs"), rng)}
	if ch == "H":
		wall["tint"] = Color("f4efe6")
	var tops: Array = Cities.current()["kit"]["tops"]
	if not ModelLib.has_model(tops[0]):
		tops = GABLES.slice(0, 4)
	for sx in [-2.0, 2.0]:
		var g: String = tops[rng.randi() % tops.size()]
		batch.add_model(g, xf * Transform3D(Basis(), Vector3(sx, 5.2, 0)), wall)
	var dv := CityMap.dir_vec(d)
	var zone := center + dv * 5.0
	var entry := {
		"cell": c, "facing": d, "door": center + dv * 2.0, "zone": zone, "yaw": yaw,
	}
	light_pools.append([center + dv * 3.4, 6.5, tints["tint"].lerp(Color(1, 0.85, 0.6), 0.6)])
	if ch == "H":
		hubs.append(entry)
		labels.append({"text": Brand.HUB_NAME, "pos": center + dv * 2.3 + Vector3(0, 4.3, 0), "yaw": yaw, "color": Color.WHITE, "outline": Brand.ACCENT_DARK})
	else:
		var info: Dictionary = Cities.restaurant(ch)
		entry["id"] = ch
		entry["name"] = info["name"]
		entry["food"] = info["food"]
		entry["color"] = info["awning"]
		restaurants.append(entry)
		labels.append({"text": info["name"], "pos": center + dv * 2.3 + Vector3(0, 4.3, 0), "yaw": yaw, "color": Color.WHITE, "outline": (info["awning"] as Color).darkened(0.35)})
		# terrace in front
		var side := Vector3(dv.z, 0, -dv.x)
		var terrace := "cafe_umbrella_table" if ModelLib.has_model("cafe_umbrella_table") else "cafe_set"
		_prop(terrace, center + dv * 3.3 + side * 2.6, rng.randf() * TAU, {"tint": info["awning"]})
		if ModelLib.has_model("chalkboard_sign"):
			_prop("chalkboard_sign", center + dv * 3.0 + side * 0.9, yaw + 0.3)
		if ModelLib.has_model("pot_plant_b"):
			_prop("pot_plant_b", center + dv * 2.35 + side * 1.7, 0.0, {"tint": Data.pick(Cities.palette("flowers"), rng)})
		_prop("crates", center + dv * 2.5 - side * 3.3, yaw)
		_prop(Cities.prop("planter"), center + dv * 2.45 - side * 1.6, yaw, {"tint": Data.pick(Cities.palette("flowers"), rng)})


func _build_signs() -> void:
	var font: Font = load("res://assets/fonts/Fredoka.ttf")
	for l in labels:
		var lab := Label3D.new()
		lab.text = l["text"]
		lab.font = font
		lab.font_size = 96
		lab.pixel_size = 0.0075
		lab.outline_size = 28
		lab.modulate = l["color"]
		lab.outline_modulate = l["outline"]
		lab.position = l["pos"]
		lab.rotation.y = l["yaw"] + PI
		lab.double_sided = false
		lab.shaded = false
		root.add_child(lab)


# --- props ------------------------------------------------------------------

var _colliders: Array[Dictionary] = []


func _prop(name: String, pos: Vector3, yaw: float, tints := {}, collide := 0.0) -> void:
	batch.add_model(name, Transform3D(Basis(Vector3.UP, yaw), pos), tints)
	if name == "bench":
		sit_spots.append({"pos": pos + Basis(Vector3.UP, yaw) * Vector3(0, 0, 0.1), "yaw": yaw})
	elif name == "cafe_set":
		for k in 2:
			var off := Basis(Vector3.UP, yaw) * Vector3(0.75 if k == 0 else -0.75, 0, 0)
			sit_spots.append({"pos": pos + off, "yaw": yaw + (PI * 0.5 if k == 0 else -PI * 0.5), "cafe": true})
	if name == "lamp_post":
		light_pools.append([pos, 5.5, Color(1.0, 0.8, 0.5)])
		if rng.randf() < 0.6 and ModelLib.has_model("hanging_basket"):
			batch.add_model("hanging_basket", Transform3D(Basis(Vector3.UP, yaw), pos + Vector3(0, 2.7, 0)), {"tint": Data.pick(Cities.palette("flowers"), rng)})
	if collide > 0.0:
		_colliders.append({"pos": pos, "r": collide})


func _build_props() -> void:
	for y in map.height:
		for x in map.width:
			var c := Vector2i(x, y)
			match map.at(c):
				".", "t":
					_street_props(c)
				"P":
					_plaza_props(c)
				"G":
					_park_props(c)
				"S":
					_beach_props(c)
			if map.at(c) == "~":
				_houseboat(c)


func _street_props(c: Vector2i) -> void:
	var o := map.origin(c)
	var mid := map.center(c)
	# Bunting across narrow streets with houses on both sides.
	if map.at(c) == "." and (c.x * 7 + c.y * 3) % 5 == 0:
		for pair in [[Vector2i(-1, 0), Vector2i(1, 0)], [Vector2i(0, -1), Vector2i(0, 1)]]:
			if map.is_building(c + pair[0]) and map.is_building(c + pair[1]):
				var a := mid + CityMap.dir_vec(pair[0]) * (map.half(c, pair[0]) + 0.1) + Vector3(0, 5.0, 0)
				var b := mid + CityMap.dir_vec(pair[1]) * (map.half(c, pair[1]) + 0.1) + Vector3(0, 5.0, 0)
				bunting_spans.append([a, b])
	for d: Vector2i in CityMap.DIRS:
		var n := c + d
		var dv := CityMap.dir_vec(d)
		var along := Vector3(absf(dv.z), 0, absf(dv.x))
		var hd := map.half(c, d)                        # centre to this side
		var ha := map.half(c, Vector2i(d.y, d.x))       # half the side's length
		if map.at(n) == "~":
			# Canal side: elm, lamps, bollards, bikes against the railing.
			var edge := mid + dv * hd
			if (c.x + c.y) % 2 == 0:
				_tree(edge - dv * 1.5 + along * rng.randf_range(-0.6, 0.6))
			else:
				_prop("lamp_post", edge - dv * 1.0, CityMap.yaw_for(-d))
				if rng.randf() < 0.55:
					_prop("bench", edge - dv * 1.25 + along * 2.4, CityMap.yaw_for(d))
			for i in int(ha):
				_prop("bollard", edge - dv * 0.3 + along * (-ha + 1.0 + i * 2.0), 0.0)
			if rng.randf() < 0.14:
				pigeon_spots.append(edge - dv * 2.6 + along * rng.randf_range(-2.0, 2.0))
			if rng.randf() < 0.45:
				var n_bikes := rng.randi_range(2, 4)
				for i in n_bikes:
					_prop("bike_parked", edge - dv * 0.8 + along * (-1.8 + i * 0.7) * (1 if (c.x % 2 == 0) else -1),
						CityMap.yaw_for(d) + PI * 0.5 + rng.randf_range(-0.2, 0.2), {"tint2": Data.pick(Data.BIKES, rng)})
		elif map.is_building(n):
			var edge := mid + dv * (hd - 0.7)
			var spread := ha - 1.5
			var roll := rng.randf()
			if roll < 0.3:
				var n_bikes := rng.randi_range(1, 3)
				for i in n_bikes:
					_prop("bike_parked", edge + along * (rng.randf_range(-spread, spread - 2.0) + i * 0.75),
						CityMap.yaw_for(d) + PI * 0.5 + rng.randf_range(-0.15, 0.15), {"tint2": Data.pick(Data.BIKES, rng)})
			elif roll < 0.42:
				_prop(Cities.prop("planter"), edge + along * rng.randf_range(-spread, spread), CityMap.yaw_for(d), {"tint": Data.pick(Cities.palette("flowers"), rng)})
			elif roll < 0.47:
				_prop("trash_bin", edge + along * rng.randf_range(-spread, spread), rng.randf() * TAU)
			elif roll < 0.62:
				# greenery strip: a hedge or flower bed against the facade
				var g := Cities.model_or("hedge_block", "") if rng.randf() < 0.5 else Cities.model_or("flower_bed", "")
				if g != "":
					_prop(g, edge + along * rng.randf_range(-spread, spread) + dv * 0.15, CityMap.yaw_for(d), {"tint": Data.pick(Cities.palette("flowers"), rng)})
			elif roll < 0.72:
				var extras: Array = Cities.current()["props"].get("street_extras", [])
				if not extras.is_empty():
					var ex := Cities.model_or(extras[rng.randi() % extras.size()], "")
					if ex != "":
						_prop(ex, edge + along * rng.randf_range(-spread, spread), CityMap.yaw_for(d), {"tint": Data.pick(Cities.palette("flowers"), rng), "tint2": Data.pick(Data.BIKES, rng)})
			elif roll < 0.8 and ModelLib.has_model("flower_crate"):
				_prop("flower_crate", edge + along * rng.randf_range(-spread, spread), CityMap.yaw_for(d) + rng.randf_range(-0.3, 0.3), {"tint": Data.pick(Cities.palette("flowers"), rng)})
			# street trees in the sidewalk give the GoGo-Town leafy feel
			# (not in front of restaurants and hubs: keep the way in clear)
			var storefront := map.at(n) != "#"
			if map.at(c) == "." and not storefront and (c.x * 5 + c.y * 3) % 3 == 0 and rng.randf() < 0.75:
				_tree(mid + dv * (hd - 1.3) + along * rng.randf_range(-1.5, 1.5), 0.25)
			if map.at(c) == "." and not storefront and (c.x * 3 + c.y * 5) % 4 == 0:
				_prop("lamp_post", mid + dv * (hd - SIDEWALK + 0.4) + along * (ha - 0.8), CityMap.yaw_for(-d))
	# Street name signs on some corners.
	var drivable := 0
	for d2: Vector2i in CityMap.DIRS:
		if map.is_drivable(c + d2):
			drivable += 1
	if drivable >= 3 and map.at(c) == "." and (c.x + c.y) % 3 == 0 and map.is_building(c + Vector2i(1, 1)) and ModelLib.has_model("street_sign"):
		var hs := map.size(c) * 0.5
		_prop("street_sign", mid + Vector3(hs.x - 1.1, 0, hs.y - 1.1), PI * 0.25 + PI)
	# Tram stop on the plaza edge
	if map.at(c) == "t" and map.at(c + Vector2i(0, 1)) == "P" and c.x == 18:
		var p := mid + Vector3(0, 0, -map.half(c, Vector2i(0, -1)) + 0.8)
		_prop("tram_stop", p, PI)
		tram_stops.append(p)


func _rect_of(ch: String) -> Rect2i:
	var r := Rect2i()
	var found := false
	for y in map.height:
		for x in map.width:
			if map.at(Vector2i(x, y)) == ch:
				if not found:
					r = Rect2i(x, y, 1, 1)
					found = true
				else:
					r = r.expand(Vector2i(x, y)).expand(Vector2i(x + 1, y + 1))
	return r


var _lm_cell := Vector2i(-1, -1)


## Park cell closest to the park's middle (parks can be split by streets).
func _landmark_cell() -> Vector2i:
	if _lm_cell.x >= 0:
		return _lm_cell
	var mid := Vector2(park_rect.position) + Vector2(park_rect.size) * 0.5
	var best := 1e9
	for y in range(park_rect.position.y, park_rect.end.y):
		for x in range(park_rect.position.x, park_rect.end.x):
			if map.at(Vector2i(x, y)) == "G" and map.at(Vector2i(x - 1, y)) == "G" and map.at(Vector2i(x, y - 1)) == "G":
				var d := Vector2(x, y).distance_to(mid)
				if d < best:
					best = d
					_lm_cell = Vector2i(x, y)
	if _lm_cell.x < 0:
		_lm_cell = park_rect.position
	return _lm_cell


func _tree(pos: Vector3, collide := 0.4) -> void:
	var kinds: Array = Cities.current().get("trees", ["tree_round"])
	var k: String = Cities.model_or(kinds[rng.randi() % kinds.size()], "tree_round")
	var tints := {"tint": Data.pick(Cities.palette("trees"), rng)}
	if k == "tree_elm":
		tints = {"leaf": Color.WHITE}
	_prop(k, pos, rng.randf() * TAU, tints, collide)


func _flowers(pos: Vector3, yaw: float) -> void:
	var kind := Cities.model_or("flower_bed", Cities.prop("planter"))
	_prop(kind, pos, yaw, {"tint": Data.pick(Cities.palette("flowers"), rng)})


func _plaza_props(c: Vector2i) -> void:
	var mid := map.center(c)
	var lx := c.x - plaza_rect.position.x
	var ly := c.y - plaza_rect.position.y
	var w := plaza_rect.size.x
	if lx == 0 or lx == w - 1:
		_tree(mid + Vector3(0, 0, -1.5 if ly == 0 else 1.5))
		_prop(Cities.model_or("bollard_light", "bollard"), mid + Vector3(2.5 if lx == 0 else -2.5, 0, 0), 0.0)
	elif ly == 0 and lx in [2, 3] and lx != w / 2:
		_prop(Cities.model_or("cafe_umbrella_table", "cafe_set"), mid + Vector3(rng.randf_range(-2, 2), 0, rng.randf_range(-2, 1)), rng.randf() * TAU, {"tint": Data.pick(Data.SHIRTS, rng)}, 0.7)
	elif ly == 1 and lx in [1, w - 2]:
		_prop("bench", mid + Vector3(0, 0, 2.5), PI)
		_flowers(mid + Vector3(2.5, 0, 2.5), 0.0)
	if lx == w / 2 - 1 and ly == 1:
		# Plaza centre: the city's showpiece with a little audience.
		organ_pos = mid + Vector3(4.0, 0, -2.5)
		_prop(Cities.model_or(Cities.prop("showpiece"), "street_organ"), organ_pos, PI * 0.5 + 0.3, {}, 1.4)
	if ly == 0 and lx in [1, w - 2]:
		_prop(Cities.model_or(Cities.prop("stall"), "market_stall"), mid + Vector3(0, 0, -1.2), PI, {"tint": Color("e8524a") if lx == 1 else Color("2fa58c")}, 1.4)
	if ly == 1 and lx == w / 2:
		_prop(Cities.model_or(Cities.prop("cart"), "flower_cart"), mid + Vector3(2.0, 0, 2.6), PI * 0.5, {}, 0.8)
	if ly == 1 and lx == 0:
		_prop(Cities.model_or(Cities.prop("kiosk"), "market_stall"), mid + Vector3(1.5, 0, -1.5), -PI * 0.5, {}, 1.0)
	if (lx + ly) % 2 == 0:
		pigeon_spots.append(mid + Vector3(rng.randf_range(-2, 2), 0, rng.randf_range(-2, 2)))


func _park_props(c: Vector2i) -> void:
	var mid := map.center(c)
	var lx := c.x - park_rect.position.x
	var ly := c.y - park_rect.position.y
	# The city landmark sits in the middle of the park.
	var centre := _landmark_cell()
	var lm := Cities.prop("landmark")
	if c == centre and lm != "" and ModelLib.has_model(lm):
		landmark_pos = map.origin(c)
		# Live instance (not batched) so animated parts like windmill sails move.
		landmark_node = ModelLib.instantiate(lm, {})
		landmark_node.position = landmark_pos
		landmark_node.rotation.y = PI * 0.25
		root.add_child(landmark_node)
		_colliders.append({"pos": landmark_pos, "r": 3.0})
		return
	if c.x >= centre.x - 1 and c.x <= centre.x and c.y >= centre.y - 1 and c.y <= centre.y and landmark_pos != Vector3.INF:
		_flowers(mid + Vector3(rng.randf_range(-2, 2), 0, rng.randf_range(-2, 2)), rng.randf() * TAU)
		return
	for i in 3:
		var p := mid + Vector3(rng.randf_range(-3, 3), 0, rng.randf_range(-3, 3))
		if absf(p.x - mid.x) < 1.5 and lx % 3 == 1:
			continue
		var r := rng.randf()
		if r < 0.45:
			_tree(p)
		elif r < 0.75:
			_prop(Cities.model_or("bush_flowering", "bush"), p, rng.randf() * TAU, {"tint": Data.pick(Cities.palette("flowers"), rng)})
		else:
			_prop(Cities.model_or("grass_tuft", "bush"), p, rng.randf() * TAU)
	if rng.randf() < 0.45:
		_flowers(mid + Vector3(rng.randf_range(-2, 2), 0, 2.8), 0.0)
	if rng.randf() < 0.3:
		_prop("bench", mid + Vector3(2.2, 0, rng.randf_range(-2, 2)), -PI * 0.5)


func _beach_props(c: Vector2i) -> void:
	var mid := map.center(c)
	if map.at(c + Vector2i(0, -1)) != "S":
		# upper beach row: palms along the promenade
		if c.x % 2 == 0:
			_tree(mid + Vector3(rng.randf_range(-2, 2), 0, -2.5))
		return
	if rng.randf() < 0.6:
		var p := mid + Vector3(rng.randf_range(-2.5, 2.5), 0, rng.randf_range(-1.5, 1.5))
		_prop(Cities.model_or("beach_umbrella", "cafe_set"), p, rng.randf() * TAU, {"tint": Data.pick(Cities.palette("flowers"), rng)}, 0.3)


func _houseboat(c: Vector2i) -> void:
	if not Cities.current().get("houseboats", false):
		return
	# Moor houseboats along the north bank of canals, away from bridges.
	if map.at(c + Vector2i(0, -1)) == "~":
		return
	if c.x % 4 != 1 or c.x < 2 or c.x > map.width - 3:
		return
	for dx in range(-2, 3):
		if map.at(c + Vector2i(dx, 0)) in ["=", "D"]:
			return
	var o := map.origin(c)
	var pos := Vector3(o.x + map.size(c).x * 0.75, WATER_Y, o.z + 2.1)
	var model := "houseboat_a" if rng.randf() < 0.5 else "houseboat_b"
	batch.add_model(model, Transform3D(Basis(Vector3.UP, PI * 0.5), pos), {"tint": Data.pick(Cities.palette("walls"), rng)}, false)


# --- bridges ----------------------------------------------------------------

func _build_bridges() -> void:
	for y in map.height:
		for x in map.width:
			var c := Vector2i(x, y)
			var ch := map.at(c)
			if ch == "=":
				var ns := map.is_drivable(c + Vector2i(0, -1)) or map.at(c + Vector2i(0, -1)) == "="
				var yaw := 0.0 if ns else PI * 0.5
				# the model spans an 8 m cell: stretch it to wide streets
				var sz := map.size(c) / C
				batch.add_model("bridge_segment", Transform3D(Basis.from_scale(Vector3(sz.x, 1, sz.y)) * Basis(Vector3.UP, yaw), map.center(c)), {}, false)
			elif ch == "D":
				drawbridge_cells.append(c)


# --- collision --------------------------------------------------------------

func _box(center: Vector3, size: Vector3) -> void:
	var cs := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = size
	cs.shape = b
	cs.position = center
	body.add_child(cs)


func _build_colliders() -> void:
	for y in map.height:
		for x in map.width:
			var c := Vector2i(x, y)
			var ch := map.at(c)
			if CityMap.is_building_ch(ch):
				_box(map.center(c) + Vector3(0, 5, 0), Vector3(map.size(c).x, 10, map.size(c).y))
			elif ch == "~":
				_box(map.center(c) + Vector3(0, 0.5, 0), Vector3(map.size(c).x, 4, map.size(c).y))
	for col in _colliders:
		var cs := CollisionShape3D.new()
		var cyl := CylinderShape3D.new()
		cyl.radius = col["r"]
		cyl.height = 4.0
		cs.shape = cyl
		cs.position = (col["pos"] as Vector3) + Vector3(0, 2, 0)
		body.add_child(cs)
	# Map border (tram street exits)
	var s := map.size_m()
	_box(Vector3(-1, 2, s.y * 0.5), Vector3(2, 6, s.y))
	_box(Vector3(s.x + 1, 2, s.y * 0.5), Vector3(2, 6, s.y))


# --- pedestrian areas -------------------------------------------------------

func _find_blocks() -> void:
	var seen := {}
	for y in map.height:
		for x in map.width:
			var c := Vector2i(x, y)
			if seen.has(c):
				continue
			var ch := map.at(c)
			var kind := ""
			if CityMap.is_building_ch(ch) and y > 0 and y < map.height - 1:
				kind = "b"
			elif ch == "P" or ch == "G":
				kind = ch
			if kind == "":
				continue
			var lo := c
			var hi := c
			var stack: Array[Vector2i] = [c]
			seen[c] = true
			while not stack.is_empty():
				var cur: Vector2i = stack.pop_back()
				lo = Vector2i(mini(lo.x, cur.x), mini(lo.y, cur.y))
				hi = Vector2i(maxi(hi.x, cur.x), maxi(hi.y, cur.y))
				for d: Vector2i in CityMap.DIRS:
					var n: Vector2i = cur + d
					if seen.has(n) or not map.in_bounds(n):
						continue
					var nch := map.at(n)
					var same := (kind == "b" and CityMap.is_building_ch(nch) and n.y > 0 and n.y < map.height - 1) or (kind != "b" and nch == kind)
					if same:
						seen[n] = true
						stack.append(n)
			var rect := map.rect(lo).merge(map.rect(hi))
			if kind == "b":
				# skip the outer border ring of houses
				if lo.x == 0 or hi.x == map.width - 1:
					continue
				blocks.append(rect)
			else:
				open_areas.append(rect)


## Image of the district for the minimap (1 px = 1 m).
func minimap_image() -> Image:
	var s := map.size_m()
	var img := Image.create(int(s.x), int(s.y), false, Image.FORMAT_RGBA8)
	for y in map.height:
		for x in map.width:
			var c := Vector2i(x, y)
			var ch := map.at(c)
			var col := Color("e9e1d6")
			match ch:
				"~": col = Color("7cc4c0")
				"G": col = Color("a9db86")
				"P": col = Color("f3e7d0")
				"t": col = Color("d2d6da")
				"=", "D": col = Color("e9e1d6")
				"H": col = Brand.ACCENT
				"#": col = Color("c79d8a")
			if ch >= "1" and ch <= "9":
				col = Cities.restaurant(ch)["awning"]
			var r := map.rect(c)
			img.fill_rect(Rect2i(int(r.position.x), int(r.position.y), int(r.size.x), int(r.size.y)), col)
	return img

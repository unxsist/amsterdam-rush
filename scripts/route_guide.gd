class_name RouteGuide
extends Node3D
## GPS-style guidance toward the current Objective: a flowing chevron route
## along the streets and a chunky arrow hovering next to the scooter.

const SPACING := 2.4
const MAX_LEN := 90.0
const MAX_DOTS := 40

var main: Node
var map: CityMap
var scooter: Scooter
var objective: Objective
var bridge: Node
var _mm: MultiMesh
var _mmi: MultiMeshInstance3D
var _arrow: Node3D
var _arrow_mat: ShaderMaterial
var _arrow_edge: ShaderMaterial
var _path: Array[Vector3] = []
var _repath := 0.0
var _last_key := ""
var _alpha := 0.0
var _arrow_yaw := 0.0
var _t := 0.0


func setup(m: Node) -> void:
	main = m
	map = m.builder.map
	scooter = m.scooter


func _ready() -> void:
	objective = main.systems.get("Objective")
	bridge = main.systems.get("Drawbridge")
	_mm = MultiMesh.new()
	_mm.transform_format = MultiMesh.TRANSFORM_3D
	_mm.use_colors = true
	_mm.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2(1.5, 1.5)
	q.orientation = PlaneMesh.FACE_Y
	_mm.mesh = q
	_mm.instance_count = MAX_DOTS
	_mm.visible_instance_count = 0
	_mmi = MultiMeshInstance3D.new()
	_mmi.multimesh = _mm
	_mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_mmi.extra_cull_margin = 200.0
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/route.gdshader")
	m.render_priority = 2
	_mmi.material_override = m
	add_child(_mmi)
	_build_arrow()
	if objective:
		objective.changed.connect(func(_g): _repath = 0.0)


func _build_arrow() -> void:
	_arrow = Node3D.new()
	add_child(_arrow)
	var outline := PackedVector2Array([
		Vector2(0, -1.25), Vector2(1.05, 0.05), Vector2(0.45, 0.05),
		Vector2(0.45, 0.85), Vector2(-0.45, 0.85), Vector2(-0.45, 0.05), Vector2(-1.05, 0.05)])
	_arrow_edge = Mats.get_mat("plain", Color.WHITE, false, {"emission_day": 0.25}).duplicate()
	_arrow_mat = Mats.get_mat("plain", Color(0.4, 0.64, 1.0), false, {"emission_day": 0.3}).duplicate()
	var edge := MeshInstance3D.new()
	edge.mesh = _extrude(_grow(outline, 0.2), 0.22)
	edge.material_override = _arrow_edge
	edge.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_arrow.add_child(edge)
	var top := MeshInstance3D.new()
	top.mesh = _extrude(outline, 0.32)
	top.material_override = _arrow_mat
	top.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_arrow.add_child(top)
	_arrow.scale = Vector3.ONE * 0.01
	_arrow.visible = false


static func _grow(poly: PackedVector2Array, amount: float) -> PackedVector2Array:
	var g := Geometry2D.offset_polygon(poly, amount, Geometry2D.JOIN_ROUND)
	return g[0] if not g.is_empty() else poly


## Flat polygon in XZ (y = -poly.y forward), extruded up by h.
static func _extrude(poly: PackedVector2Array, h: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var idx := Geometry2D.triangulate_polygon(poly)
	for i in range(0, idx.size(), 3):
		var t := [poly[idx[i]], poly[idx[i + 1]], poly[idx[i + 2]]]
		_tri(st, Vector3(t[0].x, h, t[0].y), Vector3(t[1].x, h, t[1].y), Vector3(t[2].x, h, t[2].y), Vector3.UP)
	var n := poly.size()
	var ctr := Vector2.ZERO
	for p in poly:
		ctr += p / n
	for i in n:
		var a := poly[i]
		var b := poly[(i + 1) % n]
		var e := (b - a).normalized()
		var out := Vector3(e.y, 0, -e.x)
		var mid := (a + b) * 0.5 - ctr
		if out.dot(Vector3(mid.x, 0, mid.y)) < 0.0:
			out = -out
		var q0 := Vector3(a.x, 0, a.y)
		var q1 := Vector3(b.x, 0, b.y)
		var q2 := Vector3(b.x, h, b.y)
		var q3 := Vector3(a.x, h, a.y)
		_tri(st, q0, q1, q2, out)
		_tri(st, q0, q2, q3, out)
	return st.commit()


## Adds a triangle facing `n` (Godot front faces wind clockwise).
static func _tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, n: Vector3) -> void:
	if (b - a).cross(c - a).dot(n) > 0.0:
		var tmp := b
		b = c
		c = tmp
	for v in [a, b, c]:
		st.set_normal(n)
		st.add_vertex(v)


func _bfs(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	var prev := {from: from}
	var q: Array[Vector2i] = [from]
	var head := 0
	while head < q.size():
		var c: Vector2i = q[head]
		head += 1
		if c == to:
			break
		for d: Vector2i in CityMap.DIRS:
			var n := c + d
			if prev.has(n) or not map.is_drivable(n):
				continue
			if bridge and map.at(n) == "D" and not bridge.passable:
				continue
			prev[n] = c
			q.append(n)
	var out: Array[Vector2i] = []
	if not prev.has(to):
		return out
	var c := to
	while c != from:
		out.push_front(c)
		c = prev[c]
	return out


func _rebuild_path() -> void:
	_path.clear()
	if objective == null or not objective.has_target():
		return
	var target: Vector3 = objective.current["target"]
	var from := map.cell_of(scooter.global_position)
	var to := map.cell_of(target)
	if not map.is_drivable(from):
		return
	var cells := _bfs(from, to)
	var pts: Array[Vector3] = [scooter.global_position]
	for i in cells.size() - 1:
		pts.append(map.center(cells[i]))
	pts.append(target)
	# Chaikin smoothing for soft corners.
	for it in 2:
		if pts.size() < 3:
			break
		var sm: Array[Vector3] = [pts[0]]
		for i in pts.size() - 1:
			sm.append(pts[i].lerp(pts[i + 1], 0.25))
			sm.append(pts[i].lerp(pts[i + 1], 0.75))
		sm.append(pts[pts.size() - 1])
		pts = sm
	_path = pts


func _process(delta: float) -> void:
	_t += delta
	var playing := Game.state == Game.State.PLAYING
	var has := playing and objective != null and objective.has_target()
	_repath -= delta
	if has and _repath <= 0.0:
		_repath = 0.35
		_rebuild_path()
	var col: Color = Color(0.36, 0.62, 1.0)   # one consistent route colour
	var target: Vector3 = objective.current.get("target", Vector3.ZERO) if has else Vector3.ZERO
	var d_target := (target - scooter.global_position) * Vector3(1, 0, 1)
	var near := d_target.length() < 9.0
	_alpha = move_toward(_alpha, 1.0 if has and not near and not _path.is_empty() else 0.0, delta * 3.0)
	_update_dots(col)
	_update_arrow(delta, col, has and not near)


func _update_dots(col: Color) -> void:
	if _alpha <= 0.01 or _path.size() < 2:
		_mm.visible_instance_count = 0
		return
	var count := 0
	var travelled := 0.0
	var next_at := 3.5   # leave room around the scooter
	for i in _path.size() - 1:
		var a := _path[i]
		var b := _path[i + 1]
		var seg := (b - a) * Vector3(1, 0, 1)
		var L := seg.length()
		if L < 0.001:
			continue
		var dir := seg / L
		while next_at <= travelled + L and count < MAX_DOTS and next_at < MAX_LEN:
			var p := a + dir * (next_at - travelled)
			var basis := Basis(Vector3.UP, atan2(-dir.x, -dir.z))
			_mm.set_instance_transform(count, Transform3D(basis, Vector3(p.x, 0.2, p.z)))
			_mm.set_instance_color(count, col)
			var fade := clampf((next_at - 3.5) / 3.0, 0.0, 1.0) * (1.0 - smoothstep(MAX_LEN * 0.7, MAX_LEN, next_at))
			_mm.set_instance_custom_data(count, Color(next_at, fade * _alpha, 0, 0))
			count += 1
			next_at += SPACING
		travelled += L
		if count >= MAX_DOTS or next_at >= MAX_LEN:
			break
	_mm.visible_instance_count = count


func _update_arrow(delta: float, col: Color, show: bool) -> void:
	if show and not _arrow.visible:
		_arrow.visible = true
	var want := 0.7 if show else 0.01
	var s := move_toward(_arrow.scale.x, want, delta * 4.0)
	_arrow.scale = Vector3.ONE * s
	if s <= 0.02 and not show:
		_arrow.visible = false
		return
	# Aim at a point ~9 m along the route (follows the streets, not walls).
	var aim := scooter.global_position + scooter.forward()
	var acc := 0.0
	for i in _path.size() - 1:
		var L := _path[i].distance_to(_path[i + 1])
		if acc + L >= 9.0:
			aim = _path[i].lerp(_path[i + 1], (9.0 - acc) / maxf(L, 0.001))
			break
		acc += L
		aim = _path[i + 1]
	var d := (aim - scooter.global_position) * Vector3(1, 0, 1)
	if d.length() > 0.1:
		_arrow_yaw = lerp_angle(_arrow_yaw, atan2(-d.x, -d.z), 1.0 - exp(-8.0 * delta))
	var dir := Vector3(-sin(_arrow_yaw), 0, -cos(_arrow_yaw))
	_arrow.global_position = scooter.global_position + dir * 3.4 + Vector3(0, 0.25 + sin(_t * 5.0) * 0.1, 0)
	_arrow.rotation = Vector3(0, _arrow_yaw, 0)
	_arrow_mat.set_shader_parameter("albedo", col)


func path_points() -> Array[Vector3]:
	return _path

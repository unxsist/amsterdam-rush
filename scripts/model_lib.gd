class_name ModelLib
## Loads generated glTF models (assets/models/*.glb). When a model is missing
## a chunky placeholder with the same part names is built instead, so the game
## always runs.

const DIR := "res://assets/models/"

static var _static_cache := {}
static var _scene_cache := {}

# Placeholder shapes: part -> {pivot, shapes:[[type, size, offset, role, colour]]}
# type: "box" (size Vector3) | "cyl" (size = Vector3(radius, height, axis 0=y 1=x)) | "ball" (size.x = radius)
const PH := {
	"scooter": {
		"Body": {"pivot": Vector3(0, 0, 0), "shapes": [
			["box", Vector3(0.6, 0.35, 1.3), Vector3(0, 0.45, 0.05), "tint", Color("4ecdc4")],
			["box", Vector3(0.5, 0.18, 0.6), Vector3(0, 0.8, 0.25), "plain", Color("3a3a3a")]]},
		"Handlebar": {"pivot": Vector3(0, 0.5, -0.65), "shapes": [
			["box", Vector3(0.2, 0.7, 0.2), Vector3(0, 0.25, 0), "tint", Color("4ecdc4")],
			["box", Vector3(0.75, 0.08, 0.1), Vector3(0, 0.62, 0.05), "plain", Color("333333")],
			["ball", Vector3(0.14, 0, 0), Vector3(0, 0.45, -0.12), "lamp", Color("fff3c4")]]},
		"WheelFront": {"pivot": Vector3(0, 0.24, -0.72), "shapes": [
			["cyl", Vector3(0.24, 0.16, 1), Vector3.ZERO, "plain", Color("2a2a2a")]]},
		"WheelRear": {"pivot": Vector3(0, 0.24, 0.62), "shapes": [
			["cyl", Vector3(0.24, 0.18, 1), Vector3.ZERO, "plain", Color("2a2a2a")]]},
		"Box": {"pivot": Vector3(0, 0.82, 0.62), "shapes": [
			["box", Vector3(0.62, 0.6, 0.6), Vector3(0, 0.3, 0), "brand", Color("7c4ddb")]]},
	},
	"rider": {
		"Torso": {"pivot": Vector3.ZERO, "shapes": [
			["box", Vector3(0.45, 0.5, 0.35), Vector3(0, 0.3, 0), "brand", Color("7c4ddb")],
			["box", Vector3(0.4, 0.2, 0.55), Vector3(0, 0.0, -0.15), "plain", Color("34495e")]]},
		"Head": {"pivot": Vector3(0, 0.58, 0), "shapes": [
			["ball", Vector3(0.3, 0, 0), Vector3(0, 0.28, 0), "brand", Color("7c4ddb")],
			["box", Vector3(0.36, 0.14, 0.1), Vector3(0, 0.26, -0.27), "glass", Color("2b2b3a")]]},
		"ArmL": {"pivot": Vector3(-0.25, 0.5, 0), "shapes": [
			["box", Vector3(0.12, 0.12, 0.45), Vector3(0, -0.05, -0.22), "brand", Color("7c4ddb")]]},
		"ArmR": {"pivot": Vector3(0.25, 0.5, 0), "shapes": [
			["box", Vector3(0.12, 0.12, 0.45), Vector3(0, -0.05, -0.22), "brand", Color("7c4ddb")]]},
	},
	"pedestrian_a": {
		"Body": {"pivot": Vector3.ZERO, "shapes": [
			["box", Vector3(0.4, 0.4, 0.28), Vector3(0, 0.62, 0), "tint", Color("ff6b6b")]]},
		"Head": {"pivot": Vector3(0, 0.82, 0), "shapes": [
			["ball", Vector3(0.24, 0, 0), Vector3(0, 0.22, 0), "skin", Color("f1c09a")],
			["ball", Vector3(0.25, 0, 0), Vector3(0, 0.3, 0.04), "hair", Color("5a3a22")]]},
		"ArmL": {"pivot": Vector3(-0.24, 0.78, 0), "shapes": [
			["box", Vector3(0.1, 0.32, 0.1), Vector3(0, -0.15, 0), "tint", Color("ff6b6b")]]},
		"ArmR": {"pivot": Vector3(0.24, 0.78, 0), "shapes": [
			["box", Vector3(0.1, 0.32, 0.1), Vector3(0, -0.15, 0), "tint", Color("ff6b6b")]]},
		"LegL": {"pivot": Vector3(-0.1, 0.42, 0), "shapes": [
			["box", Vector3(0.13, 0.42, 0.14), Vector3(0, -0.21, 0), "tint2", Color("34495e")]]},
		"LegR": {"pivot": Vector3(0.1, 0.42, 0), "shapes": [
			["box", Vector3(0.13, 0.42, 0.14), Vector3(0, -0.21, 0), "tint2", Color("34495e")]]},
	},
	"cyclist": {
		"Frame": {"pivot": Vector3.ZERO, "shapes": [
			["box", Vector3(0.08, 0.5, 1.2), Vector3(0, 0.6, 0), "tint2", Color("1e1e24")]]},
		"WheelFront": {"pivot": Vector3(0, 0.34, -0.55), "shapes": [
			["cyl", Vector3(0.34, 0.06, 1), Vector3.ZERO, "plain", Color("222222")]]},
		"WheelRear": {"pivot": Vector3(0, 0.34, 0.55), "shapes": [
			["cyl", Vector3(0.34, 0.06, 1), Vector3.ZERO, "plain", Color("222222")]]},
		"Rider": {"pivot": Vector3(0, 0.9, 0.15), "shapes": [
			["box", Vector3(0.4, 0.45, 0.28), Vector3(0, 0.25, 0), "tint", Color("4ecdc4")],
			["ball", Vector3(0.24, 0, 0), Vector3(0, 0.72, 0), "skin", Color("f1c09a")]]},
		"LegL": {"pivot": Vector3(-0.1, 0.9, 0.15), "shapes": [
			["box", Vector3(0.12, 0.45, 0.12), Vector3(0, -0.22, -0.1), "tint2", Color("34495e")]]},
		"LegR": {"pivot": Vector3(0.1, 0.9, 0.15), "shapes": [
			["box", Vector3(0.12, 0.45, 0.12), Vector3(0, -0.22, -0.1), "tint2", Color("34495e")]]},
	},
	"car_hatch": {
		"Body": {"pivot": Vector3.ZERO, "shapes": [
			["box", Vector3(1.7, 0.8, 3.5), Vector3(0, 0.65, 0), "tint", Color("ff6b6b")],
			["box", Vector3(1.5, 0.6, 1.9), Vector3(0, 1.35, 0.2), "glass", Color("bfe3f2")]]},
		"Wheel_FL": {"pivot": Vector3(-0.8, 0.32, -1.1), "shapes": [["cyl", Vector3(0.32, 0.2, 1), Vector3.ZERO, "plain", Color("222222")]]},
		"Wheel_FR": {"pivot": Vector3(0.8, 0.32, -1.1), "shapes": [["cyl", Vector3(0.32, 0.2, 1), Vector3.ZERO, "plain", Color("222222")]]},
		"Wheel_RL": {"pivot": Vector3(-0.8, 0.32, 1.1), "shapes": [["cyl", Vector3(0.32, 0.2, 1), Vector3.ZERO, "plain", Color("222222")]]},
		"Wheel_RR": {"pivot": Vector3(0.8, 0.32, 1.1), "shapes": [["cyl", Vector3(0.32, 0.2, 1), Vector3.ZERO, "plain", Color("222222")]]},
	},
	"car_van": {
		"Body": {"pivot": Vector3.ZERO, "shapes": [
			["box", Vector3(1.8, 1.7, 4.5), Vector3(0, 1.1, 0), "tint", Color("f4f1ea")],
			["box", Vector3(1.6, 0.6, 0.2), Vector3(0, 1.5, -2.25), "glass", Color("bfe3f2")]]},
		"Wheel_FL": {"pivot": Vector3(-0.85, 0.34, -1.5), "shapes": [["cyl", Vector3(0.34, 0.2, 1), Vector3.ZERO, "plain", Color("222222")]]},
		"Wheel_FR": {"pivot": Vector3(0.85, 0.34, -1.5), "shapes": [["cyl", Vector3(0.34, 0.2, 1), Vector3.ZERO, "plain", Color("222222")]]},
		"Wheel_RL": {"pivot": Vector3(-0.85, 0.34, 1.5), "shapes": [["cyl", Vector3(0.34, 0.2, 1), Vector3.ZERO, "plain", Color("222222")]]},
		"Wheel_RR": {"pivot": Vector3(0.85, 0.34, 1.5), "shapes": [["cyl", Vector3(0.34, 0.2, 1), Vector3.ZERO, "plain", Color("222222")]]},
	},
	"tram": {"Body": {"pivot": Vector3.ZERO, "shapes": [
		["box", Vector3(2.4, 2.6, 14.0), Vector3(0, 1.6, 0), "plain", Color("f4f4f0")],
		["box", Vector3(2.45, 0.8, 13.0), Vector3(0, 2.0, 0), "glass", Color("9fc8e0")],
		["box", Vector3(2.45, 0.35, 14.05), Vector3(0, 0.6, 0), "plain", Color("2c5fb3")]]}},
	"sail_barge": {"Body": {"pivot": Vector3.ZERO, "shapes": [
		["box", Vector3(3.4, 1.2, 14.0), Vector3(0, 0.3, 0), "plain", Color("6b3e26")],
		["cyl", Vector3(0.15, 9.0, 0), Vector3(0, 5.0, -1.0), "plain", Color("c8a46a")],
		["box", Vector3(0.1, 6.0, 4.5), Vector3(0, 5.5, 1.2), "plain", Color("f5efe0")]]}},
	"tour_boat": {"Body": {"pivot": Vector3.ZERO, "shapes": [
		["box", Vector3(3.6, 0.9, 16.0), Vector3(0, 0.3, 0), "plain", Color("2c4f8c")],
		["box", Vector3(3.2, 1.0, 13.0), Vector3(0, 1.2, 0), "glass", Color("bfe3f2")]]}},
	"pigeon": {
		"Body": {"pivot": Vector3.ZERO, "shapes": [
			["ball", Vector3(0.13, 0, 0), Vector3(0, 0.14, 0.02), "plain", Color("8d93a3")]]},
		"Head": {"pivot": Vector3(0, 0.22, -0.08), "shapes": [
			["ball", Vector3(0.07, 0, 0), Vector3(0, 0.04, -0.02), "plain", Color("6f7a8f")],
			["box", Vector3(0.03, 0.03, 0.06), Vector3(0, 0.03, -0.1), "plain", Color("e8a23a")]]},
		"WingL": {"pivot": Vector3(-0.1, 0.17, 0.0), "shapes": [
			["box", Vector3(0.18, 0.03, 0.16), Vector3(-0.08, 0, 0.02), "plain", Color("7d8496")]]},
		"WingR": {"pivot": Vector3(0.1, 0.17, 0.0), "shapes": [
			["box", Vector3(0.18, 0.03, 0.16), Vector3(0.08, 0, 0.02), "plain", Color("7d8496")]]},
	},
	"duck": {
		"Body": {"pivot": Vector3.ZERO, "shapes": [
			["ball", Vector3(0.2, 0, 0), Vector3(0, 0.05, 0.04), "plain", Color("f4efe4")]]},
		"Head": {"pivot": Vector3(0, 0.16, -0.12), "shapes": [
			["ball", Vector3(0.1, 0, 0), Vector3(0, 0.08, 0), "plain", Color("f4efe4")],
			["box", Vector3(0.08, 0.04, 0.1), Vector3(0, 0.06, -0.12), "plain", Color("ff9a1f")]]},
	},
	"dog": {
		"Body": {"pivot": Vector3.ZERO, "shapes": [
			["box", Vector3(0.26, 0.24, 0.5), Vector3(0, 0.3, 0), "tint", Color("c88a4a")]]},
		"Head": {"pivot": Vector3(0, 0.4, -0.25), "shapes": [
			["ball", Vector3(0.15, 0, 0), Vector3(0, 0.06, -0.05), "tint", Color("c88a4a")]]},
		"Tail": {"pivot": Vector3(0, 0.38, 0.25), "shapes": [
			["box", Vector3(0.05, 0.2, 0.05), Vector3(0, 0.08, 0.03), "tint", Color("c88a4a")]]},
	},
}

# Simple footprint placeholders for static models: [size, role, colour, y_offset]
const PH_STATIC := {
	"market_stall": [Vector3(3.0, 2.6, 2.0), "tint", Color("e8524a")],
	"street_organ": [Vector3(1.6, 2.4, 2.4), "plain", Color("d94f8a")],
	"flower_cart": [Vector3(1.2, 1.2, 2.0), "plain", Color("8bc34a")],
	"herring_stand": [Vector3(2.0, 2.4, 1.6), "plain", Color("2f6fd1")],
	"bike_rack": [Vector3(2.6, 1.0, 1.6), "tint2", Color("1e1e24")],
	"balloon": [Vector3(0.5, 0.6, 0.5), "tint", Color("ff5c8a"), 1.4],
	"cat": [Vector3(0.3, 0.45, 0.45), "tint", Color("e0913a")],
	"canal_rowboat": [Vector3(1.4, 0.5, 4.0), "plain", Color("8a5a3a")],
	"planter_box": [Vector3(1.0, 0.3, 0.3), "leaf", Color("6bbf5a")],
	"house_body_2": [Vector3(4, 5.2, 4), "tint", Color("a8553f")],
	"house_body_3": [Vector3(4, 7.8, 4), "tint", Color("a8553f")],
	"house_body_4": [Vector3(4, 10.4, 4), "tint", Color("a8553f")],
	"gable_step": [Vector3(3.6, 2.6, 3.6), "tint", Color("a8553f")],
	"gable_neck": [Vector3(3.0, 3.0, 3.6), "tint", Color("a8553f")],
	"gable_bell": [Vector3(3.2, 2.8, 3.6), "tint", Color("a8553f")],
	"gable_spout": [Vector3(3.4, 2.4, 3.6), "tint", Color("a8553f")],
	"gable_cornice": [Vector3(4.0, 0.8, 4.0), "trim", Color("f4efe6")],
	"annex": [Vector3(4, 3.0, 4), "plain", Color("b9a48c")],
	"restaurant_front": [Vector3(8, 5.2, 4), "tint", Color("e8524a")],
	"hub_front": [Vector3(8, 5.2, 4), "brand", Color("7c4ddb")],
	"bridge_segment": [Vector3(8, 0.5, 8), "plain", Color("a8553f"), -0.5],
	"drawbridge_leaf": [Vector3(6, 0.4, 8), "plain", Color("e9e2d0"), -0.4],
	"drawbridge_frame": [Vector3(8, 6, 0.6), "plain", Color("f4f1ea")],
	"barrier_post": [Vector3(0.3, 1.1, 0.3), "plain", Color("f4f1ea")],
	"barrier_arm": [Vector3(0.12, 0.12, 3.5), "plain", Color("e8524a"), -0.06],
	"houseboat_a": [Vector3(4, 2.5, 12), "tint", Color("2d5b3d")],
	"houseboat_b": [Vector3(4, 2.2, 11), "tint", Color("8c3b2e")],
	"tree_elm": [Vector3(4.5, 6.5, 4.5), "leaf", Color("6dbb5a")],
	"tree_round": [Vector3(3.0, 4.5, 3.0), "leaf", Color("7ccf63")],
	"bush": [Vector3(1.4, 1.0, 1.4), "leaf", Color("5aa84a")],
	"lamp_post": [Vector3(0.25, 4.5, 0.25), "plain", Color("2c3a33")],
	"bollard": [Vector3(0.18, 0.9, 0.18), "plain", Color("7a2b22")],
	"bike_parked": [Vector3(0.1, 1.0, 1.7), "tint2", Color("1e1e24")],
	"bench": [Vector3(1.6, 0.8, 0.6), "plain", Color("8a5a3a")],
	"planter_tulips": [Vector3(1.4, 0.7, 0.6), "tint", Color("ff3b5c")],
	"cafe_set": [Vector3(1.8, 2.2, 1.8), "tint", Color("ffffff")],
	"crates": [Vector3(0.8, 0.7, 0.6), "plain", Color("b5834d")],
	"trash_bin": [Vector3(0.5, 0.9, 0.5), "plain", Color("4a6b52")],
	"tram_stop": [Vector3(4.0, 2.6, 1.4), "glass", Color("bfe3f2")],
}


static func path_of(name: String) -> String:
	return DIR + name + ".glb"


static func has_model(name: String) -> bool:
	return ResourceLoader.exists(path_of(name))


static func _scene(name: String) -> PackedScene:
	if _scene_cache.has(name):
		return _scene_cache[name]
	var s: PackedScene = null
	if has_model(name):
		s = load(path_of(name)) as PackedScene
	_scene_cache[name] = s
	return s


## For static batching: list of {mesh, xform} pairs, in model space.
static func static_parts(name: String) -> Array:
	if _static_cache.has(name):
		return _static_cache[name]
	var parts := []
	var s := _scene(name)
	if s != null:
		var inst := s.instantiate()
		_collect(inst, Transform3D.IDENTITY, parts, true)
		inst.free()
	else:
		parts.append({"mesh": _placeholder_static(name), "xform": Transform3D.IDENTITY})
	_static_cache[name] = parts
	return parts


static func _collect(n: Node, parent_xf: Transform3D, out: Array, is_root := false) -> void:
	var xf := parent_xf
	if n is Node3D and not is_root:
		xf = parent_xf * (n as Node3D).transform
	if n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
		out.append({"mesh": (n as MeshInstance3D).mesh, "xform": xf})
	for c in n.get_children():
		_collect(c, xf, out)


## A live instance with stylized materials. `tints` keys: tint, tint2, skin, hair.
static func instantiate(name: String, tints := {}, fade := false) -> Node3D:
	var s := _scene(name)
	var root: Node3D
	if s != null:
		root = s.instantiate() as Node3D
	elif PH.has(name):
		root = _placeholder_parts(name)
	else:
		root = Node3D.new()
		var mi := MeshInstance3D.new()
		mi.mesh = _placeholder_static(name)
		root.add_child(mi)
	root.name = name
	var glossy := name.begins_with("car_") or name.begins_with("bus_") or name in ["tram", "scooter", "tour_boat"]
	Mats.apply_to(root, tints, fade, glossy)
	return root


## Find a named part anywhere in an instance (glTF may nest nodes).
static func part(root: Node, part_name: String) -> Node3D:
	var n := root.find_child(part_name, true, false)
	return n as Node3D


# --- placeholders -----------------------------------------------------------

static func _mat(role: String, col: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.resource_name = role
	m.albedo_color = col
	return m


static func _shape_arrays(type: String, size: Vector3) -> Array:
	match type:
		"box":
			var b := BoxMesh.new()
			b.size = size
			return b.get_mesh_arrays()
		"cyl":
			var c := CylinderMesh.new()
			c.top_radius = size.x
			c.bottom_radius = size.x
			c.height = size.y
			c.radial_segments = 12
			c.rings = 1
			return c.get_mesh_arrays()
		_:
			var sp := SphereMesh.new()
			sp.radius = size.x
			sp.height = size.x * 2.0
			sp.radial_segments = 12
			sp.rings = 6
			return sp.get_mesh_arrays()


static func _add_shape(mesh: ArrayMesh, shape: Array) -> void:
	var arrays := _shape_arrays(shape[0], shape[1])
	var xf := Transform3D(Basis(), shape[2])
	if shape[0] == "cyl" and int(shape[1].z) == 1:
		xf.basis = Basis(Vector3.FORWARD, PI / 2.0)
	arrays[Mesh.ARRAY_VERTEX] = xf * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
	var nb := Transform3D(xf.basis, Vector3.ZERO)
	arrays[Mesh.ARRAY_NORMAL] = nb * (arrays[Mesh.ARRAY_NORMAL] as PackedVector3Array)
	arrays[Mesh.ARRAY_TANGENT] = null
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(mesh.get_surface_count() - 1, _mat(shape[3], shape[4]))


static func _placeholder_parts(name: String) -> Node3D:
	var root := Node3D.new()
	var spec: Dictionary = PH[name]
	for part_name in spec:
		var p: Dictionary = spec[part_name]
		var mi := MeshInstance3D.new()
		mi.name = part_name
		mi.position = p["pivot"]
		var mesh := ArrayMesh.new()
		for sh in p["shapes"]:
			_add_shape(mesh, sh)
		mi.mesh = mesh
		root.add_child(mi)
	return root


static func _placeholder_static(name: String) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if name.begins_with("food_"):
		_add_shape(mesh, ["ball", Vector3(0.28, 0, 0), Vector3(0, 0.28, 0), "plain", Color("ffcc66")])
		return mesh
	var spec: Array = PH_STATIC.get(name, [Vector3(1, 1, 1), "plain", Color.MAGENTA])
	var size: Vector3 = spec[0]
	var yoff: float = spec[3] if spec.size() > 3 else 0.0
	if spec[1] == "leaf":
		_add_shape(mesh, ["box", Vector3(0.35, size.y * 0.5, 0.35), Vector3(0, size.y * 0.25, 0), "plain", Color("7a5236")])
		_add_shape(mesh, ["ball", Vector3(size.x * 0.5, 0, 0), Vector3(0, size.y * 0.65, 0), "leaf", spec[2]])
		return mesh
	_add_shape(mesh, ["box", size, Vector3(0, size.y * 0.5 + yoff, 0), spec[1], spec[2]])
	if name.begins_with("house_body"):
		for f in int(size.y / 2.6):
			for x in [-0.9, 0.9]:
				_add_shape(mesh, ["box", Vector3(0.9, 1.3, 0.1), Vector3(x, 1.5 + f * 2.6, -2.02), "window", Color("3b5a7a")])
	return mesh

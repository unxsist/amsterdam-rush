class_name InstancedModel
extends Node3D
## Draws many copies of a multi-part model (pigeons, ducks…) with one
## MultiMesh per part mesh, so a flock costs a handful of draw calls instead of
## hundreds. Pose each copy with set_pose(i, root_xform, {part: local_xform}).

var count := 0
var _parts := {}     # part name -> {rest: Transform3D, items: [{mm, xf}]}
var _hidden := Transform3D(Basis().scaled(Vector3.ZERO), Vector3.ZERO)


const SLOTS := {"tint": 0, "tint2": 1, "skin": 2, "hair": 3}
var tinted := false


## instanced_tints: each copy gets its own tint/tint2/skin/hair (set_tints),
## using the stylized shader's tint_slot path instead of baked materials.
func setup(model_name: String, n: int, tints := {}, shadows := true, vis_end := 0.0, instanced_tints := false, shadow_parts: Array = []) -> void:
	count = n
	tinted = instanced_tints
	var src: Node3D
	if instanced_tints and ModelLib._scene(model_name) != null:
		src = ModelLib._scene(model_name).instantiate() as Node3D
		_slot_materials(src)
	else:
		tinted = false
		src = ModelLib.instantiate(model_name, tints)
	for part in src.get_children():
		if not part is Node3D:
			continue
		var p3 := part as Node3D
		var items := []
		for mi in _meshes(p3):
			var mesh := mi.mesh.duplicate() as Mesh
			for s in mesh.get_surface_count():
				var m := mi.get_surface_override_material(s)
				if m:
					mesh.surface_set_material(s, m)
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = tinted
			mm.use_custom_data = tinted
			mm.mesh = mesh
			mm.instance_count = n
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			var cast := shadows and (shadow_parts.is_empty() or String(p3.name) in shadow_parts)
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mmi.extra_cull_margin = 400.0
			if vis_end > 0.0:
				mmi.visibility_range_end = vis_end
			add_child(mmi)
			var rel := p3.global_transform.affine_inverse() * mi.global_transform if mi.is_inside_tree() else _rel(p3, mi)
			items.append({"mm": mm, "xf": rel})
			for i in n:
				mm.set_instance_transform(i, _hidden)
		_parts[String(p3.name)] = {"rest": p3.transform, "items": items}
	src.free()


static var _pal_skin := PackedVector3Array()
static var _pal_hair := PackedVector3Array()


static func _palettes() -> void:
	if not _pal_skin.is_empty():
		return
	for i in 8:
		var c: Color = Data.SKINS[mini(i, Data.SKINS.size() - 1)]
		_pal_skin.append(Vector3(c.srgb_to_linear().r, c.srgb_to_linear().g, c.srgb_to_linear().b))
		var h: Color = Data.HAIRS[mini(i, Data.HAIRS.size() - 1)]
		_pal_hair.append(Vector3(h.srgb_to_linear().r, h.srgb_to_linear().g, h.srgb_to_linear().b))


## Replace raw glTF materials with stylized ones that read per-instance tints.
static func _slot_materials(root: Node) -> void:
	_palettes()
	for mi in _meshes(root):
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			var role := Mats.role_of(src)
			var slot: int = SLOTS.get(role, -2)
			var col := Color.WHITE if slot >= 0 else Mats.resolve_color(role, Mats.base_color_of(src), {})
			var m := Mats.get_mat(role, col, false, {"tint_slot": slot}, src.resource_name if src else "")
			if slot >= 2:
				m.set_shader_parameter("skin_pal", _pal_skin)
				m.set_shader_parameter("hair_pal", _pal_hair)
			mi.set_surface_override_material(i, m)


## Per-copy colours (instanced_tints mode). skin/hair are palette indices.
func set_tints(i: int, tint: Color, tint2: Color, skin_idx: int, hair_idx: int) -> void:
	if not tinted:
		return
	var a := tint.srgb_to_linear()
	a.a = clampf(skin_idx / 7.0, 0.0, 1.0)
	var b := tint2.srgb_to_linear()
	b.a = clampf(hair_idx / 7.0, 0.0, 1.0)
	for name in _parts:
		for it in _parts[name]["items"]:
			(it["mm"] as MultiMesh).set_instance_color(i, a)
			(it["mm"] as MultiMesh).set_instance_custom_data(i, b)


## Pose from absolute part transforms (relative to the model root).
func set_pose_parts(i: int, root_xf: Transform3D, part_xf: Dictionary) -> void:
	for name in _parts:
		var p: Dictionary = _parts[name]
		var base: Transform3D = root_xf * (part_xf[name] as Transform3D if part_xf.has(name) else p["rest"] as Transform3D)
		for it in p["items"]:
			(it["mm"] as MultiMesh).set_instance_transform(i, base * (it["xf"] as Transform3D))


## Bare Node3D copy of the part hierarchy (names + rest transforms), so
## gameplay code can animate "parts" exactly like on a real instance.
func make_skeleton() -> Node3D:
	var root := Node3D.new()
	for name in _parts:
		var n := Node3D.new()
		n.name = name
		n.transform = _parts[name]["rest"]
		root.add_child(n)
	return root


static func _meshes(n: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
		out.append(n)
	for c in n.get_children():
		out.append_array(_meshes(c))
	return out


static func _rel(part: Node3D, mi: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var n: Node = mi
	while n != null and n != part:
		xf = (n as Node3D).transform * xf
		n = n.get_parent()
	return xf


func has_part(name: String) -> bool:
	return _parts.has(name)


func set_pose(i: int, root_xf: Transform3D, local := {}) -> void:
	for name in _parts:
		var p: Dictionary = _parts[name]
		var base: Transform3D = root_xf * (p["rest"] as Transform3D)
		if local.has(name):
			base = base * (local[name] as Transform3D)
		for it in p["items"]:
			(it["mm"] as MultiMesh).set_instance_transform(i, base * (it["xf"] as Transform3D))


func hide_instance(i: int) -> void:
	for name in _parts:
		for it in _parts[name]["items"]:
			(it["mm"] as MultiMesh).set_instance_transform(i, _hidden)

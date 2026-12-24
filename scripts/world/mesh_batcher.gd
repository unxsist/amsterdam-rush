class_name MeshBatcher
## Merges many static model instances into a few big meshes per chunk and
## material, so the whole city costs only a handful of draw calls.

const CHUNK := 96.0

class Bucket:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	var material: Material
	var st: SurfaceTool   # model geometry, appended natively


var _buckets := {}  # chunk key -> { material key -> Bucket }
## Tinted copies of model surfaces (vertex colour = tint x baked AO), shared
## across builds: the palettes are small, so a city needs a few hundred.
static var _variants := {}


## Add every surface of a model at `xf`. Per-role tints become vertex colours.
func add_model(name: String, xf: Transform3D, tints := {}, fade := true) -> void:
	var building := name.begins_with("house_body") or name.begins_with("gable") or name == "annex" \
		or name.begins_with("paris_") or name.begins_with("tokyo_") or name.begins_with("bcn_") \
		or name.begins_with("london_") or name.begins_with("berlin_") \
		or name == "restaurant_front" or name == "hub_front"
	for part in ModelLib.static_parts(name):
		add_mesh(part["mesh"], xf * (part["xform"] as Transform3D), tints, fade, building)


func add_mesh(mesh: Mesh, xf: Transform3D, tints := {}, fade := true, building := false) -> void:
	var chunk := _chunk_key(xf.origin)
	for i in mesh.get_surface_count():
		var src := mesh.surface_get_material(i)
		var role := Mats.role_of(src)
		var base := Mats.base_color_of(src)
		var vcol := Color.WHITE
		var mat_col := base
		if role in Mats.ROLES_TINTABLE:
			mat_col = Color.WHITE
			vcol = tints.get(role, base)
		elif tints.has("roof") and src and src.resource_name.to_lower().contains("roof"):
			mat_col = Color.WHITE
			vcol = tints["roof"]
		elif role == "brand":
			mat_col = Brand.ACCENT_3D
		var extra := {}
		if building and src and src.resource_name.to_lower().contains("roof"):
			extra["tiles"] = 0.6
		elif false and src and src.resource_name.to_lower().contains("roof"):
			extra["tiles"] = 1.0
		var mat := Mats.get_mat(role, mat_col, fade, extra, src.resource_name if src else "")
		var b := _bucket(chunk, mat)
		if b.st == null:
			b.st = SurfaceTool.new()
			b.st.begin(Mesh.PRIMITIVE_TRIANGLES)
		b.st.append_from(_variant(mesh, i, vcol), 0, xf)


func _variant(mesh: Mesh, surface: int, vcol: Color) -> ArrayMesh:
	var key := "%d:%d:%s" % [mesh.get_instance_id(), surface, vcol.to_html()]
	var v: ArrayMesh = _variants.get(key)
	if v:
		return v
	var src := mesh.surface_get_arrays(surface)
	var verts: PackedVector3Array = src[Mesh.ARRAY_VERTEX]
	var n := verts.size()
	var normals: PackedVector3Array = src[Mesh.ARRAY_NORMAL] if src[Mesh.ARRAY_NORMAL] != null else PackedVector3Array()
	if normals.size() != n:
		normals = PackedVector3Array()
		normals.resize(n)
		normals.fill(Vector3.UP)
	var cols := PackedColorArray()
	cols.resize(n)
	var src_cols = src[Mesh.ARRAY_COLOR]
	if src_cols != null and (src_cols as PackedColorArray).size() == n:
		# Baked vertex AO from Blender multiplies the per-instance tint.
		var sc: PackedColorArray = src_cols
		for k in n:
			# soften baked AO a bit: light cel look, not gritty
			var ao := lerpf(sc[k].r, 1.0, 0.35)
			cols[k] = Color(vcol.r * ao, vcol.g * ao, vcol.b * ao, vcol.a)
	else:
		cols.fill(vcol)
	var uv := PackedVector2Array()
	uv.resize(n)
	var idx = src[Mesh.ARRAY_INDEX]
	if idx == null or (idx as PackedInt32Array).is_empty():
		idx = PackedInt32Array(range(n))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = cols
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = idx
	v = ArrayMesh.new()
	v.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_variants[key] = v
	return v


## Raw geometry (used by the ground builder): explicit colours and uvs.
func add_arrays(chunk_pos: Vector3, mat: Material, verts: PackedVector3Array,
		normals: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array,
		indices: PackedInt32Array) -> void:
	var b := _bucket(_chunk_key(chunk_pos), mat)
	var base := b.verts.size()
	b.verts.append_array(verts)
	b.normals.append_array(normals)
	b.colors.append_array(colors)
	b.uvs.append_array(uvs)
	for idx in indices:
		b.indices.append(base + idx)


func _bucket(chunk: Vector2i, mat: Material) -> Bucket:
	if not _buckets.has(chunk):
		_buckets[chunk] = {}
	var d: Dictionary = _buckets[chunk]
	var key := mat.get_instance_id()
	if not d.has(key):
		var b := Bucket.new()
		b.material = mat
		d[key] = b
	return d[key]


func _chunk_key(p: Vector3) -> Vector2i:
	return Vector2i(floori(p.x / CHUNK), floori(p.z / CHUNK))


## Build MeshInstance3D nodes under `parent`.
func build(parent: Node3D, cast_shadows := true) -> int:
	var count := 0
	for chunk in _buckets:
		var mesh := ArrayMesh.new()
		var d: Dictionary = _buckets[chunk]
		for key in d:
			var b: Bucket = d[key]
			if b.st != null:
				mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b.st.commit_to_arrays())
				mesh.surface_set_material(mesh.get_surface_count() - 1, b.material)
				count += 1
			if b.indices.is_empty():
				continue
			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX] = b.verts
			arrays[Mesh.ARRAY_NORMAL] = b.normals
			arrays[Mesh.ARRAY_COLOR] = b.colors
			arrays[Mesh.ARRAY_TEX_UV] = b.uvs
			arrays[Mesh.ARRAY_INDEX] = b.indices
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			mesh.surface_set_material(mesh.get_surface_count() - 1, b.material)
			count += 1
		var mi := MeshInstance3D.new()
		mi.name = "Chunk_%d_%d" % [chunk.x, chunk.y]
		mi.mesh = mesh
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(mi)
	_buckets.clear()
	return count

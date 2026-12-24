class_name Mats
## Material factory: turns Blender material *role names* into stylized shader
## materials. Cached so identical materials are shared (fewer state changes).

const ROLES_TINTABLE := ["tint", "tint2", "skin", "hair"]

static var _stylized: Shader
static var _cache := {}


static func shader() -> Shader:
	if _stylized == null:
		_stylized = load("res://shaders/stylized.gdshader")
	return _stylized


static func role_of(mat: Material) -> String:
	if mat == null:
		return "plain"
	var n := mat.resource_name.to_lower()
	if n == "":
		return "plain"
	return n.split(".")[0].split("_")[0] if not n.begins_with("plain") else "plain"


static func base_color_of(mat: Material) -> Color:
	if mat is BaseMaterial3D:
		return (mat as BaseMaterial3D).albedo_color
	return Color(0.8, 0.8, 0.8)


## Colour a surface should get, given its role and the per-instance tints.
static func resolve_color(role: String, base: Color, tints: Dictionary) -> Color:
	match role:
		"brand":
			return Brand.ACCENT_3D
		"tint", "tint2", "skin", "hair":
			return tints.get(role, base)
	return base


## Physical surface response per Blender material name (role + suffix):
## roughness, metallic, specular amount, light through leaves.
const SURFACES := {
	"window": {"roughness": 0.06, "spec": 0.9},
	"window.shop": {"roughness": 0.05, "spec": 0.9},
	"glass": {"roughness": 0.05, "spec": 0.9},
	"plain.water": {"roughness": 0.05, "spec": 0.7},
	"plain.metal": {"roughness": 0.32, "metallic": 0.85},
	"plain.iron": {"roughness": 0.45, "metallic": 0.7},
	"plain.silver": {"roughness": 0.25, "metallic": 0.9},
	"plain.zinc": {"roughness": 0.4, "metallic": 0.75},
	"plain.roofzinc": {"roughness": 0.45, "metallic": 0.6},
	"plain.gold": {"roughness": 0.3, "metallic": 0.9},
	"plain.bronze": {"roughness": 0.4, "metallic": 0.8},
	"plain.bronzelight": {"roughness": 0.35, "metallic": 0.8},
	"plain.anthracite": {"roughness": 0.5, "metallic": 0.3},
	"plain.lacquer": {"roughness": 0.22, "spec": 0.6},
	"plain.postred": {"roughness": 0.25, "spec": 0.6},
	"plain.signblue": {"roughness": 0.3, "spec": 0.5},
	"plain.roofslate": {"roughness": 0.55, "spec": 0.45},
	"plain.roof": {"roughness": 0.65, "spec": 0.4},
	"plain.tile": {"roughness": 0.35, "spec": 0.5},
	"plain.tilegreen": {"roughness": 0.35, "spec": 0.5},
	"plain.rubber": {"roughness": 0.85, "spec": 0.25},
	"plain.road": {"roughness": 0.85},
	"plain.seat": {"roughness": 0.5, "spec": 0.4},
	"plain.chalk": {"roughness": 0.95, "spec": 0.1},
	"plain.eye": {"roughness": 0.15, "spec": 0.7},
	"leaf": {"roughness": 0.75, "spec": 0.12, "transmit": 0.45},
	"leaf.deep": {"roughness": 0.75, "spec": 0.12, "transmit": 0.35},
	"leaf.fresh": {"roughness": 0.75, "spec": 0.12, "transmit": 0.5},
	"skin": {"roughness": 0.6, "spec": 0.3},
	"hair": {"roughness": 0.55, "spec": 0.35},
}
## Vehicles: painted bodywork gets a clear-coat shine.
const PAINT := {"roughness": 0.18, "spec": 0.7}
const PAINT_ROLES := ["tint", "tint2", "brand", "plain.mark", "plain.red", "plain.white",
	"plain.cream", "plain.navy", "plain.teal", "plain.yellow", "plain.orange", "plain.green", "plain.blue"]


static func surface_params(surface: String, glossy := false) -> Dictionary:
	var s := surface.to_lower()
	if glossy and (s in PAINT_ROLES or s.split(".")[0] in ["tint", "tint2", "brand"]):
		return PAINT
	if SURFACES.has(s):
		return SURFACES[s]
	var base := s.split(".")[0]
	if base in ["window", "leaf", "glass"] and SURFACES.has(base):
		return SURFACES[base]
	return {}


## fade: dither away when between camera and player (buildings, trees).
## surface: full Blender material name (e.g. "plain.metal") for its finish.
static func get_mat(role: String, color: Color, fade := false, extra := {}, surface := "", glossy := false) -> ShaderMaterial:
	var props := surface_params(surface if surface != "" else role, glossy)
	if not props.is_empty():
		extra = extra.duplicate()
		extra.merge(props)
	var key := "%s|%s|%s|%s" % [role, color.to_html(), fade, str(extra)]
	if _cache.has(key):
		return _cache[key]
	var m := ShaderMaterial.new()
	m.shader = shader()
	m.set_shader_parameter("albedo", color)
	m.set_shader_parameter("fade_enabled", 1.0 if fade else 0.0)
	match role:
		"window":
			m.set_shader_parameter("window_glow", 1.0)
		"lamp":
			m.set_shader_parameter("lamp_glow", 2.4)
		"leaf":
			m.set_shader_parameter("sway", 1.0)
		"glass":
			m.set_shader_parameter("rim", 0.25)
	for k in extra:
		m.set_shader_parameter(k, extra[k])
	_cache[key] = m
	return m


## Replace every surface material under `root` with stylized ones.
## glossy: vehicle paint (clear-coat) on the tintable body parts.
static func apply_to(root: Node, tints: Dictionary, fade := false, glossy := false) -> void:
	for mi in _mesh_instances(root):
		var mesh := mi.mesh
		if mesh == null:
			continue
		for i in mesh.get_surface_count():
			var src := mesh.surface_get_material(i)
			var role := role_of(src)
			var col := resolve_color(role, base_color_of(src), tints)
			# Exact material-name overrides, e.g. {"plain.seat": Color(...)}
			if src and tints.has(src.resource_name.to_lower()):
				col = tints[src.resource_name.to_lower()]
			mi.set_surface_override_material(i, get_mat(role, col, fade, {}, src.resource_name if src else "", glossy))


static func _mesh_instances(root: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if root is MeshInstance3D:
		out.append(root)
	for c in root.get_children():
		out.append_array(_mesh_instances(c))
	return out


## Distance-cull small dynamic things and keep shadows only on the main part.
static func tune_instance(root: Node, vis_end: float, shadow_parts: Array = []) -> void:
	for mi in _mesh_instances(root):
		mi.visibility_range_end = vis_end
		mi.visibility_range_end_margin = 6.0
		mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
		if not shadow_parts.is_empty():
			var keep := false
			var n: Node = mi
			while n != null and n != root:
				if String(n.name) in shadow_parts:
					keep = true
					break
				n = n.get_parent()
			if not keep:
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

class_name Life
extends Node3D
## Ambient critters and decorations that make the city feel lived in:
## pigeon flocks that scatter when you ride through, ducks paddling the
## canals, gulls circling overhead, cats on the quay, dogs out for a walk,
## bunting flapping over the streets and blossom petals drifting by.

const WATER_Y := -1.15

class Bird:
	var idx := 0
	var shown := true
	var hop := 0.0
	var head_rx := 0.0
	var wing := 0.0
	var home := Vector3.ZERO
	var pos := Vector3.ZERO
	var target := Vector3.ZERO
	var vel := Vector3.ZERO
	var yaw := 0.0
	var peck := 0.0
	var wait := 0.0
	var flap := 0.0

class Flock:
	var center := Vector3.ZERO
	var birds: Array[Bird] = []
	var state := 0       # 0 idle on ground, 1 flying off, 2 gone, 3 landing
	var timer := 0.0

class Duck:
	var idx := 0
	var scale := 1.0
	var x := 0.0
	var z := 0.0
	var dir := 1.0
	var speed := 0.6
	var phase := 0.0
	var lead: Duck
	var quack_cd := 0.0

class Gull:
	var pos := Vector3.ZERO
	var basis := Basis()
	var wing := 0.0
	var angle := 0.0
	var radius := 30.0
	var height := 18.0
	var speed := 0.25
	var offset := Vector3.ZERO
	var flap := 0.0

class Cat:
	var node: Node3D
	var pos := Vector3.ZERO
	var yaw := 0.0
	var hop := 0.0
	var hop_v := 0.0
	var cd := 0.0

var main: Node
var player: Scooter
var builder: CityBuilder
var map: CityMap
var rng := RandomNumberGenerator.new()
var flocks: Array[Flock] = []
var ducks: Array[Duck] = []
var gulls: Array[Gull] = []
var cats: Array[Cat] = []
var petals: CPUParticles3D
var pigeon_mm: InstancedModel
var gull_mm: InstancedModel
var duck_mm: InstancedModel
const PIGEON_SCALE := 2.1
const GULL_SCALE := 2.4
var _t := 0.0
var _chirp_t := 3.0
var _gull_t := 12.0
var _organ: AudioStreamPlayer3D


func setup(m: Node) -> void:
	main = m
	player = m.scooter
	builder = m.builder
	map = builder.map


func _ready() -> void:
	rng.seed = 99
	_spawn_pigeons()
	_spawn_ducks()
	_spawn_gulls()
	_spawn_cats()
	_build_bunting()
	_build_petals()
	_build_balloons()
	_build_food_signs()
	player.honked.connect(_on_honk)
	if builder.organ_pos != Vector3.INF and Cities.prop("showpiece_loop") != "":
		_organ = Audio.make_loop(Cities.prop("showpiece_loop"), self, true) as AudioStreamPlayer3D
		if _organ:
			_organ.global_position = builder.organ_pos + Vector3(0, 1.5, 0)
			_organ.unit_size = 10.0
			_organ.max_distance = 60.0
			_organ.volume_db = -6.0
		_spawn_notes(builder.organ_pos + Vector3(0, 2.6, 0))


# --- pigeons ------------------------------------------------------------------

func _spawn_pigeons() -> void:
	var total := 0
	var plan: Array[int] = []
	for spot in builder.pigeon_spots:
		var n := rng.randi_range(4, 7)
		plan.append(n)
		total += n
	pigeon_mm = InstancedModel.new()
	add_child(pigeon_mm)
	pigeon_mm.setup("pigeon", maxi(total, 1), {}, true)
	var idx := 0
	for k in builder.pigeon_spots.size():
		var spot: Vector3 = builder.pigeon_spots[k]
		var f := Flock.new()
		f.center = spot
		for i in plan[k]:
			var b := Bird.new()
			b.idx = idx
			idx += 1
			b.home = spot + Vector3(rng.randf_range(-1.6, 1.6), 0, rng.randf_range(-1.6, 1.6))
			b.pos = b.home
			b.target = b.home
			b.yaw = rng.randf() * TAU
			b.wait = rng.randf_range(0.0, 2.0)
			f.birds.append(b)
		flocks.append(f)


func _pose_bird(mm: InstancedModel, i: int, pos: Vector3, basis: Basis, head_rx: float, wing: float) -> void:
	mm.set_pose(i, Transform3D(basis, pos), {
		"Head": Transform3D(Basis(Vector3.RIGHT, head_rx), Vector3.ZERO),
		"WingL": Transform3D(Basis(Vector3.BACK, -wing), Vector3.ZERO),
		"WingR": Transform3D(Basis(Vector3.BACK, wing), Vector3.ZERO),
	})


func _update_flock(f: Flock, delta: float, ppos: Vector3, pspeed: float) -> void:
	var d := f.center.distance_to(ppos)
	if f.state == 0 and d < 7.5 and pspeed > 2.0:
		_scatter(f, ppos)
	elif f.state == 1:
		f.timer -= delta
		if f.timer <= 0.0:
			f.state = 2
			f.timer = rng.randf_range(10.0, 18.0)
			for b in f.birds:
				b.shown = false
				pigeon_mm.hide_instance(b.idx)
	elif f.state == 2:
		f.timer -= delta
		if f.timer <= 0.0 and d > 18.0:
			f.state = 3
			f.timer = 2.2
			for b in f.birds:
				b.shown = true
				b.pos = b.home + Vector3(rng.randf_range(-12, 12), rng.randf_range(10, 16), rng.randf_range(-12, 12))
	elif f.state == 3:
		f.timer -= delta
		if f.timer <= 0.0:
			f.state = 0
	var far := d > 75.0
	for b in f.birds:
		match f.state:
			0:
				_bird_idle(b, delta, far)
			1:
				b.vel.y = move_toward(b.vel.y, 2.5, delta * 3.0)
				b.pos += b.vel * delta
				b.yaw = lerp_angle(b.yaw, atan2(-b.vel.x, -b.vel.z), 0.2)
				_bird_flap(b, delta, 26.0)
			3:
				var k := 1.0 - exp(-2.2 * delta)
				var prev := b.pos
				b.pos = b.pos.lerp(b.home, k)
				var mv := b.pos - prev
				if mv.length() > 0.001:
					b.yaw = lerp_angle(b.yaw, atan2(-mv.x, -mv.z), 0.2)
				_bird_flap(b, delta, 22.0 if b.pos.y > 0.3 else 0.0)
		if f.state != 2 and not far:
			_pose_bird(pigeon_mm, b.idx, b.pos + Vector3(0, b.hop, 0), Basis(Vector3.UP, b.yaw).scaled(Vector3.ONE * PIGEON_SCALE), b.head_rx, b.wing)


func _bird_idle(b: Bird, delta: float, far: bool) -> void:
	if far:
		return
	b.wait -= delta
	if b.pos.distance_to(b.target) > 0.05:
		var step := (b.target - b.pos).normalized() * 0.7 * delta
		b.pos += step
		b.yaw = lerp_angle(b.yaw, atan2(-step.x, -step.z), 0.25)
		b.hop = absf(sin(_t * 18.0)) * 0.05
	else:
		b.hop = 0.0
	if b.pos.distance_to(b.target) <= 0.05 and b.wait <= 0.0:
		b.wait = rng.randf_range(0.6, 2.5)
		if rng.randf() < 0.5:
			b.target = b.home + Vector3(rng.randf_range(-1.4, 1.4), 0, rng.randf_range(-1.4, 1.4))
		else:
			b.peck = 0.5
	b.peck = maxf(b.peck - delta, 0.0)
	b.head_rx = -sin(b.peck * TAU * 2.0) * 0.9 if b.peck > 0.0 else sin(_t * 9.0 + b.home.x) * 0.08
	_bird_flap(b, delta, 0.0)


func _bird_flap(b: Bird, delta: float, rate: float) -> void:
	if rate > 0.0:
		b.flap += delta * rate
		b.wing = sin(b.flap) * 1.1
	else:
		b.wing = lerpf(b.wing, 0.0, 0.3)


## Chaos event: every flock around the player takes off at once.
func panic() -> void:
	var p := player.global_position
	for f in flocks:
		if f.state == 0 and f.center.distance_to(p) < 90.0:
			_scatter(f, f.center + Vector3(rng.randf_range(-2, 2), 0, rng.randf_range(-2, 2)))
	Fx.shake(0.12)


func _scatter(f: Flock, from: Vector3) -> void:
	f.state = 1
	f.timer = 3.0
	for b in f.birds:
		var away := (b.pos - from) * Vector3(1, 0, 1)
		if away.length() < 0.1:
			away = Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1))
		away = away.normalized().rotated(Vector3.UP, rng.randf_range(-0.6, 0.6))
		b.vel = away * rng.randf_range(4.0, 7.0) + Vector3(0, rng.randf_range(5.0, 7.5), 0)
		b.flap = rng.randf() * TAU
	Audio.play_at("pigeon_flutter", f.center, -2.0, rng.randf_range(0.9, 1.1))


func _on_honk(pos: Vector3) -> void:
	for f in flocks:
		if f.state == 0 and f.center.distance_to(pos) < 14.0:
			_scatter(f, pos)
	for c in cats:
		if c.pos.distance_to(pos) < 12.0:
			c.hop_v = 4.5


# --- ducks ----------------------------------------------------------------------

func _spawn_ducks() -> void:
	# One canal = two water rows; find their centre lines.
	var rows: Array[float] = []
	for y in map.height - 1:
		if map.at(Vector2i(3, y)) == "~" and map.at(Vector2i(3, y + 1)) == "~":
			rows.append(map.origin(Vector2i(3, y + 1)).z)
	duck_mm = InstancedModel.new()
	add_child(duck_mm)
	duck_mm.setup("duck", rows.size() * 2 * 5, {}, true)
	var idx := 0
	for zc in rows:
		for g in 2:
			var side := -1.0 if g == 0 else 1.0
			var x0 := rng.randf_range(30.0, map.size_m().x - 30.0)
			var dir := 1.0 if rng.randf() < 0.5 else -1.0
			var lead: Duck = null
			for i in rng.randi_range(3, 5):
				var d := Duck.new()
				d.idx = idx
				idx += 1
				d.scale = 1.7 if i == 0 else 1.05
				d.x = x0 - dir * i * 0.9
				d.z = zc + side * rng.randf_range(4.6, 5.4)
				d.dir = dir
				d.speed = 0.7
				d.phase = rng.randf() * TAU
				d.lead = lead
				lead = d if i == 0 else lead
				ducks.append(d)


func _update_ducks(delta: float, ppos: Vector3) -> void:
	var max_x := map.size_m().x - 10.0
	for d in ducks:
		if d.lead == null:
			d.x += d.dir * d.speed * delta
			if d.x > max_x or d.x < 10.0:
				d.dir = -d.dir
		else:
			var want := d.lead.x - d.lead.dir * 0.9 * (1.0 + float(ducks.find(d) - ducks.find(d.lead)) * 0.9)
			d.x = lerpf(d.x, want, 1.0 - exp(-1.5 * delta))
			d.dir = d.lead.dir
		d.phase += delta
		var p := Vector3(d.x, WATER_Y + sin(d.phase * 2.2) * 0.03, d.z + sin(d.phase * 0.7) * 0.25)
		if p.distance_squared_to(ppos) > 80.0 * 80.0:
			continue
		var yaw := -PI * 0.5 * d.dir + sin(d.phase * 1.3) * 0.15
		duck_mm.set_pose(d.idx, Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * d.scale), p),
			{"Head": Transform3D(Basis(Vector3.RIGHT, sin(d.phase * 3.0) * 0.12), Vector3.ZERO)})
		d.quack_cd -= delta
		if d.lead == null and d.quack_cd <= 0.0 and p.distance_to(ppos) < 22.0:
			d.quack_cd = rng.randf_range(5.0, 11.0)
			Audio.play_at("duck_quack", p, -6.0, rng.randf_range(0.95, 1.2))


# --- gulls ------------------------------------------------------------------------

func _spawn_gulls() -> void:
	gull_mm = InstancedModel.new()
	add_child(gull_mm)
	gull_mm.setup("pigeon", 5, {}, true)
	for i in 5:
		var g := Gull.new()
		g.angle = rng.randf() * TAU
		g.radius = rng.randf_range(34.0, 52.0)
		g.height = rng.randf_range(8.0, 11.0)
		g.speed = rng.randf_range(0.18, 0.3) * (1.0 if rng.randf() < 0.5 else -1.0)
		g.offset = Vector3(rng.randf_range(-20, 20), 0, rng.randf_range(-20, 20))
		gulls.append(g)


func _update_gulls(delta: float) -> void:
	var c: Vector3 = main.rig.focus
	for i in gulls.size():
		var g := gulls[i]
		g.angle += g.speed * delta
		var p := c + g.offset + Vector3(cos(g.angle) * g.radius, g.height + sin(_t * 0.5 + g.radius) * 1.5, sin(g.angle) * g.radius)
		var tangent := Vector3(-sin(g.angle), 0, cos(g.angle)) * signf(g.speed)
		if g.pos.distance_to(p) > 40.0:
			g.pos = p
		g.pos = g.pos.lerp(p, 1.0 - exp(-1.5 * delta))
		var basis := Basis.from_euler(Vector3(0, atan2(-tangent.x, -tangent.z), -0.35 * signf(g.speed))).scaled(Vector3.ONE * GULL_SCALE)
		# Mostly glide, flap now and then.
		var flapping := fmod(_t + g.radius, 6.0) < 1.4
		g.flap += delta * (9.0 if flapping else 0.0)
		var a := sin(g.flap) * 0.7 if flapping else -0.15
		g.wing = lerpf(g.wing, a, 0.3)
		_pose_bird(gull_mm, i, g.pos, basis, 0.0, g.wing)


# --- cats ---------------------------------------------------------------------------

func _spawn_cats() -> void:
	var spots := builder.sit_spots.duplicate()
	for i in mini(6, spots.size()):
		var s: Dictionary = spots[rng.randi() % spots.size()]
		if s.get("cafe", false):
			continue
		var c := Cat.new()
		var fur: Color = [Color("e0913a"), Color("3a3a3a"), Color("f2efe8"), Color("9a9a9a")][i % 4]
		c.node = ModelLib.instantiate("cat", {"tint": fur, "tint2": fur.darkened(0.3)})
		c.node.scale = Vector3.ONE * 1.4
		Mats.tune_instance(c.node, 60.0)
		add_child(c.node)
		c.pos = (s["pos"] as Vector3) + Vector3(0, 0.55, 0) + Basis(Vector3.UP, s["yaw"]) * Vector3(0.5, 0, 0)
		c.yaw = s["yaw"] + rng.randf_range(-0.5, 0.5)
		cats.append(c)


func _update_cats(delta: float, ppos: Vector3, pspeed: float) -> void:
	for c in cats:
		c.cd -= delta
		var d := c.pos.distance_to(ppos)
		if d < 5.0 and pspeed > 4.0 and c.cd <= 0.0 and c.hop <= 0.0:
			c.hop_v = 4.0
			c.cd = 4.0
			Audio.play_at("cat_meow", c.pos, -4.0, rng.randf_range(0.9, 1.25))
		c.hop_v -= 16.0 * delta
		c.hop = maxf(c.hop + c.hop_v * delta, 0.0)
		if c.hop <= 0.0:
			c.hop_v = 0.0
		var look := c.yaw
		if d < 12.0:
			look = atan2(-(ppos.x - c.pos.x), -(ppos.z - c.pos.z))
		c.node.position = c.pos + Vector3(0, c.hop, 0)
		c.node.rotation.y = lerp_angle(c.node.rotation.y, look, 1.0 - exp(-3.0 * delta))
		var sq := clampf(c.hop_v * 0.03, -0.15, 0.15)
		c.node.scale = Vector3(1.4 - sq, 1.4 + sq, 1.4 - sq)


# --- sounds & notes ---------------------------------------------------------------

func _ambient_sounds(delta: float, ppos: Vector3) -> void:
	if Game.state != Game.State.PLAYING:
		return
	_chirp_t -= delta
	if _chirp_t <= 0.0:
		_chirp_t = rng.randf_range(4.0, 10.0)
		if Game.night < 0.5:
			var p := ppos + Vector3(rng.randf_range(-18, 18), 4.0, rng.randf_range(-18, 18))
			Audio.play_at("bird_chirp", p, -12.0, rng.randf_range(0.9, 1.15))
	_gull_t -= delta
	if _gull_t <= 0.0:
		_gull_t = rng.randf_range(20.0, 40.0)
		if Game.night < 0.5:
			Audio.play("seagull", -14.0, rng.randf_range(0.95, 1.1))


func _spawn_notes(pos: Vector3) -> void:
	var p := CPUParticles3D.new()
	p.amount = 6
	p.lifetime = 2.6
	p.direction = Vector3.UP
	p.spread = 35.0
	p.initial_velocity_min = 0.8
	p.initial_velocity_max = 1.4
	p.gravity = Vector3(0.2, 0.15, 0)
	p.scale_amount_min = 0.8
	p.scale_amount_max = 1.2
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0))
	curve.add_point(Vector2(0.15, 1))
	curve.add_point(Vector2(0.85, 1))
	curve.add_point(Vector2(1, 0))
	p.scale_amount_curve = curve
	var q := QuadMesh.new()
	q.size = Vector2(0.55, 0.55)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	var tex := Tex.icon("emote_music")
	m.albedo_texture = tex if tex else Tex.circle(32, Color.WHITE)
	q.material = m
	p.mesh = q
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	g.colors = PackedColorArray([Color("ff5c8a"), Color("8b6cff"), Color("27c4b4")])
	p.color_initial_ramp = g
	p.position = pos
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)


# --- decorations ----------------------------------------------------------------------

func _build_bunting() -> void:
	if builder.bunting_spans.is_empty():
		return
	var cols := [Color("ff5c5c"), Color("ffc23d"), Color("27c4b4"), Color("7c4ddb"), Color("8b6cff"), Color("f4f1ea"), Color("4aa8ff")]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var k := 0
	for span in builder.bunting_spans:
		var a: Vector3 = span[0]
		var b: Vector3 = span[1]
		var L := a.distance_to(b)
		var n := int(L / 0.62)
		var along := (b - a).normalized()
		var side := along.cross(Vector3.UP).normalized()
		for i in n:
			var t0 := (i + 0.1) / float(n)
			var t1 := (i + 0.9) / float(n)
			var tm := (t0 + t1) * 0.5
			var p0 := a.lerp(b, t0) + Vector3(0, -sin(t0 * PI) * 0.9, 0)
			var p1 := a.lerp(b, t1) + Vector3(0, -sin(t1 * PI) * 0.9, 0)
			var tip := a.lerp(b, tm) + Vector3(0, -sin(tm * PI) * 0.9 - 0.55, 0)
			var col: Color = cols[k % cols.size()]
			k += 1
			for v in [[p0, 0.0], [p1, 0.0], [tip, 1.0]]:
				st.set_color(col)
				st.set_normal(side)
				st.set_uv(Vector2(0, v[1]))
				st.add_vertex(v[0])
		# the string
		var segs := 12
		for i in segs:
			var t0 := float(i) / segs
			var t1 := float(i + 1) / segs
			var q0 := a.lerp(b, t0) + Vector3(0, -sin(t0 * PI) * 0.9 + 0.02, 0)
			var q1 := a.lerp(b, t1) + Vector3(0, -sin(t1 * PI) * 0.9 + 0.02, 0)
			var up := Vector3(0, 0.04, 0)
			for v in [q0, q1, q1 + up, q0, q1 + up, q0 + up]:
				st.set_color(Color("f4f1ea"))
				st.set_normal(side)
				st.set_uv(Vector2(0, 0))
				st.add_vertex(v)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/bunting.gdshader")
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(mi)


func _build_petals() -> void:
	petals = CPUParticles3D.new()
	petals.amount = 70
	petals.lifetime = 14.0
	petals.preprocess = 14.0
	petals.local_coords = false
	petals.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	petals.emission_box_extents = Vector3(45, 6, 45)
	petals.direction = Vector3(1, -0.2, 0.4)
	petals.spread = 25.0
	petals.initial_velocity_min = 0.8
	petals.initial_velocity_max = 2.0
	petals.gravity = Vector3(0.3, -0.35, 0.1)
	petals.angular_velocity_min = -120.0
	petals.angular_velocity_max = 120.0
	petals.angle_max = 360.0
	petals.scale_amount_min = 0.6
	petals.scale_amount_max = 1.2
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.4, 0.7, 1.0])
	g.colors = PackedColorArray([Color("ffc0d8"), Color("ffffff"), Color("ff9fc3"), Color("b6e08a")])
	petals.color_initial_ramp = g
	var q := QuadMesh.new()
	q.size = Vector2(0.22, 0.16)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.vertex_color_use_as_albedo = true
	mat.albedo_texture = Tex.circle(32, Color.WHITE)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	q.material = mat
	petals.mesh = q
	petals.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(petals)


func _build_balloons() -> void:
	for r in builder.restaurants:
		var door: Vector3 = r["door"]
		var out: Vector3 = (r["zone"] - r["door"]).normalized()
		var side := out.cross(Vector3.UP)
		for i in 2:
			var b := ModelLib.instantiate("balloon", {"tint": [r["color"], Color("fff3c4")][i]})
			b.scale = Vector3.ONE * 1.3
			b.position = door + side * (3.2 if i == 0 else -3.2) + out * 0.3 + Vector3(0, 1.1, 0)
			b.set_meta("base", b.position)
			b.set_meta("ph", rng.randf() * TAU)
			Mats.tune_instance(b, 80.0)
			add_child(b)
			b.add_to_group("balloons")


## Giant bobbing food models above every restaurant, visible from afar.
func _build_food_signs() -> void:
	for r in builder.restaurants:
		var out: Vector3 = (r["zone"] - r["door"]).normalized()
		var m := ModelLib.instantiate("food_" + r["food"])
		m.scale = Vector3.ONE * 4.2
		var base: Vector3 = r["door"] + out * 0.6 + Vector3(0, 5.6, 0)
		m.position = base
		m.set_meta("base", base)
		m.set_meta("yaw", atan2(-out.x, -out.z))
		m.set_meta("ph", rng.randf() * TAU)
		for mi in m.find_children("*", "MeshInstance3D", true, false):
			(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		add_child(m)
		m.add_to_group("food_signs")
		# warm spotlight from below makes it glow at dusk
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.8, 0.5)
		l.light_energy = 0.0
		l.omni_range = 5.0
		l.position = base + out * 1.5 - Vector3(0, 1.4, 0)
		l.add_to_group("food_sign_lights")
		add_child(l)


func _update_food_signs() -> void:
	for n in get_tree().get_nodes_in_group("food_signs"):
		var m := n as Node3D
		var ph: float = m.get_meta("ph")
		m.position = (m.get_meta("base") as Vector3) + Vector3(0, sin(_t * 1.6 + ph) * 0.25, 0)
		m.rotation = Vector3(0.25, float(m.get_meta("yaw")) + sin(_t * 0.7 + ph) * 0.45, sin(_t * 1.1 + ph) * 0.06)
	var e := clampf(Game.night * 2.0, 0.0, 1.6)
	for n in get_tree().get_nodes_in_group("food_sign_lights"):
		(n as OmniLight3D).light_energy = e


func _update_balloons() -> void:
	for b in get_tree().get_nodes_in_group("balloons"):
		var n := b as Node3D
		var ph: float = n.get_meta("ph")
		n.position = (n.get_meta("base") as Vector3) + Vector3(sin(_t * 1.1 + ph) * 0.08, sin(_t * 1.7 + ph) * 0.12, 0)
		n.rotation = Vector3(sin(_t * 1.3 + ph) * 0.1, 0, cos(_t * 1.1 + ph) * 0.1)


func _process(delta: float) -> void:
	_t += delta
	var ppos := player.global_position
	var pspeed := absf(player.speed)
	for f in flocks:
		_update_flock(f, delta, ppos, pspeed)
	_update_ducks(delta, ppos)
	_update_gulls(delta)
	_update_cats(delta, ppos, pspeed)
	_update_balloons()
	if builder.landmark_node:
		var sails := ModelLib.part(builder.landmark_node, "Sails")
		if sails:
			sails.rotate_object_local(Vector3.FORWARD, delta * 0.8)
	_update_food_signs()
	_ambient_sounds(delta, ppos)
	if petals:
		petals.global_position = main.rig.focus + Vector3(0, 8, 0)
		petals.emitting = Game.night < 0.6

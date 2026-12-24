class_name Pedestrians
extends Node3D
## Chibi pedestrians: stroll around blocks, wander the plaza and park, hop out
## of the way, wave at your horn, and pop out of doors to collect orders.

signal ped_bumped(pos: Vector3)

const LOOP_COUNT := 80
const WANDER_COUNT := 40
const CROWD_CAP := 80
const MODELS := ["pedestrian_a", "pedestrian_b", "pedestrian_c", "pedestrian_d", "pedestrian_e"]
const EMOTES := ["heart", "music", "happy", "star", "wow"]

class Ped:
	var mm: InstancedModel = null   # crowd renderer (null = regular instance)
	var idx := -1
	var parts := {}                 # part name -> skeleton Node3D
	var node: Node3D
	var body: Node3D
	var head: Node3D
	var arm_l: Node3D
	var arm_r: Node3D
	var leg_l: Node3D
	var leg_r: Node3D
	var mode := "loop"
	var rect := Rect2()
	var s := 0.0
	var dir := 1.0
	var speed := 1.2
	var target := Vector3.ZERO
	var pos := Vector3.ZERO
	var yaw := 0.0
	var walk_phase := 0.0
	var idle := 0.0
	var dodge := Vector3.ZERO
	var hop := 0.0
	var hop_v := 0.0
	var knocked := 0.0
	var wave := 0.0
	var react_cd := 0.0
	var scale := 1.0
	var sit := false
	var anim := ""          # "", "clap", "crank", "wave_loop"
	var emote_cd := 0.0
	var look_at := Vector3.INF
	var dog: Node3D = null
	var dog_tail: Node3D = null
	var dog_head: Node3D = null
	var dog_legs_f: Node3D = null
	var dog_legs_b: Node3D = null
	var dog_hop := 0.0
	var dog_hop_v := 0.0
	var bark_cd := 0.0
	var flail := 0.0      # arms-up panic after a near miss
	var spin := 0.0       # pirouette time left
	var flat := 0.0       # lying on the ground after a knock


var main: Node
var player: Scooter
var peds: Array[Ped] = []
var rng := RandomNumberGenerator.new()
var font: Font
var _t := 0.0
var _crowds := {}      # model -> InstancedModel
var _free := {}        # model -> Array[int] free instance slots
var _rendered: Array[Ped] = []
var _umbrellas: InstancedModel
var _umbrella_k := 0.0
var _last_ui := 0
const UMBRELLA_COLS := [Color("ff6b6b"), Color("ffd166"), Color("4aa8ff"), Color("b388ff"), Color("27c4b4"), Color("ff9f43"), Color("f78fb3")]


func setup(m: Node) -> void:
	main = m
	player = m.scooter


func _ready() -> void:
	rng.seed = 7
	font = load("res://assets/fonts/Fredoka.ttf")
	var blocks: Array[Rect2] = main.builder.blocks
	var areas: Array[Rect2] = main.builder.open_areas
	for i in LOOP_COUNT:
		if blocks.is_empty():
			break
		var p := _make_ped()
		p.mode = "loop"
		p.rect = blocks[rng.randi() % blocks.size()].grow(CityBuilder.SIDEWALK * 0.5)
		p.s = rng.randf() * _perimeter(p.rect)
		p.dir = 1.0 if rng.randf() < 0.5 else -1.0
		p.pos = _loop_pos(p.rect, p.s)
		peds.append(p)
	for i in WANDER_COUNT:
		if areas.is_empty():
			break
		var p := _make_ped()
		p.mode = "wander"
		p.rect = areas[i % areas.size()].grow(-1.0)
		p.pos = _rand_in(p.rect)
		p.target = _rand_in(p.rect)
		peds.append(p)
	_spawn_dogs()
	_spawn_sitters()
	_spawn_organ_crowd()
	player.honked.connect(_on_honk)


func _make_ped(model := "", over := {}) -> Ped:
	var p := Ped.new()
	if model == "":
		model = MODELS[rng.randi() % MODELS.size()]
	var tints := {
		"tint": Data.pick(Data.SHIRTS, rng), "tint2": Data.pick(Data.PANTS, rng),
		"skin": Data.pick(Data.SKINS, rng), "hair": Data.pick(Data.HAIRS, rng),
	}
	tints.merge(over, true)
	var crowd := _crowd(model)
	if crowd and not (_free[model] as Array).is_empty():
		p.mm = crowd
		p.idx = (_free[model] as Array).pop_back()
		p.node = crowd.make_skeleton()
		p.node.set_meta("model", model)
		var skin_i := Data.SKINS.find(tints["skin"])
		var hair_i := Data.HAIRS.find(tints["hair"])
		crowd.set_tints(p.idx, tints["tint"], tints["tint2"], maxi(skin_i, 0), maxi(hair_i, 0))
		for c in p.node.get_children():
			p.parts[String(c.name)] = c
		_rendered.append(p)
	else:
		p.node = ModelLib.instantiate(model, tints)
		Mats.tune_instance(p.node, 75.0, ["Body"])
	add_child(p.node)
	p.body = ModelLib.part(p.node, "Body")
	p.head = ModelLib.part(p.node, "Head")
	p.arm_l = ModelLib.part(p.node, "ArmL")
	p.arm_r = ModelLib.part(p.node, "ArmR")
	p.leg_l = ModelLib.part(p.node, "LegL")
	p.leg_r = ModelLib.part(p.node, "LegR")
	p.speed = rng.randf_range(1.2, 2.0)
	p.emote_cd = rng.randf_range(5.0, 30.0)
	p.walk_phase = rng.randf() * TAU
	p.scale = rng.randf_range(1.3, 1.45)
	return p


func _spawn_dogs() -> void:
	var cols := [Color("c88a4a"), Color("f2efe8"), Color("3a3a3a"), Color("e0b070"), Color("8a5a3a"), Color("d9d0c6")]
	var n := 0
	for p in peds:
		if p.mode != "loop" or n >= 7:
			continue
		if rng.randf() > 0.25:
			continue
		var fur: Color = cols[n % cols.size()]
		p.dog = ModelLib.instantiate("dog", {"tint": fur, "tint2": fur.darkened(0.35)})
		p.dog.scale = Vector3.ONE * 1.5
		Mats.tune_instance(p.dog, 75.0, ["Body"])
		add_child(p.dog)
		p.dog_tail = ModelLib.part(p.dog, "Tail")
		p.dog_head = ModelLib.part(p.dog, "Head")
		p.dog_legs_f = ModelLib.part(p.dog, "LegsF")
		p.dog_legs_b = ModelLib.part(p.dog, "LegsB")
		p.speed = minf(p.speed, 1.15)
		n += 1


func _update_dog(p: Ped, delta: float, ppos: Vector3, pspeed: float) -> void:
	var side := Basis(Vector3.UP, p.yaw) * Vector3(0.9, 0, 0.3)
	var target := p.pos + p.dodge + side
	if p.dog.position.distance_to(target) > 4.0:
		p.dog.position = target
	p.dog.position = p.dog.position.lerp(Vector3(target.x, 0, target.z), 1.0 - exp(-6.0 * delta))
	p.bark_cd -= delta
	var d := p.dog.position.distance_to(ppos)
	if d < 7.0 and pspeed > 3.0 and p.bark_cd <= 0.0:
		p.bark_cd = rng.randf_range(3.0, 6.0)
		p.dog_hop_v = 3.5
		Audio.play_at("dog_bark", p.dog.position, -4.0, rng.randf_range(0.95, 1.2))
	p.dog_hop_v -= 16.0 * delta
	p.dog_hop = maxf(p.dog_hop + p.dog_hop_v * delta, 0.0)
	if p.dog_hop <= 0.0:
		p.dog_hop_v = 0.0
	var trot := absf(sin(_t * 12.0 + p.walk_phase)) * 0.06
	p.dog.position.y = p.dog_hop + trot
	var look := p.yaw
	if d < 10.0:
		look = atan2(-(ppos.x - p.dog.position.x), -(ppos.z - p.dog.position.z))
	p.dog.rotation.y = lerp_angle(p.dog.rotation.y, look, 1.0 - exp(-6.0 * delta))
	if p.dog_tail:
		p.dog_tail.rotation.y = sin(_t * 18.0) * 0.6
	if p.dog_head:
		p.dog_head.rotation.x = sin(_t * 6.0 + p.walk_phase) * 0.08
	var sw := sin(_t * 12.0 + p.walk_phase) * 0.5
	if p.dog_legs_f: p.dog_legs_f.rotation.x = sw
	if p.dog_legs_b: p.dog_legs_b.rotation.x = -sw


func _spawn_sitters() -> void:
	for spot in main.builder.sit_spots:
		if rng.randf() > (0.7 if spot.get("cafe", false) else 0.45):
			continue
		var p := _make_ped()
		p.mode = "fixed"
		p.sit = true
		p.pos = spot["pos"]
		p.yaw = spot["yaw"]
		p.emote_cd = rng.randf_range(2.0, 12.0)
		peds.append(p)


func _spawn_organ_crowd() -> void:
	var o: Vector3 = main.builder.organ_pos
	if o == Vector3.INF:
		return
	# The organ grinder
	var g := _make_ped("pedestrian_d")
	g.mode = "fixed"
	g.anim = "crank"
	g.pos = o + Vector3(1.6, 0, 0.6)
	g.look_at = o
	peds.append(g)
	for i in 4:
		var p := _make_ped()
		p.mode = "fixed"
		p.anim = "clap" if i % 2 == 0 else "sway"
		var a := PI * 0.5 + (i - 1.5) * 0.45
		p.pos = o + Vector3(sin(a), 0, cos(a)) * rng.randf_range(4.0, 5.0)
		p.look_at = o
		p.emote_cd = rng.randf_range(1.0, 8.0)
		peds.append(p)


func _crowd(model: String) -> InstancedModel:
	if _crowds.has(model):
		return _crowds[model]
	var c: InstancedModel = null
	if ModelLib._scene(model) != null:
		c = InstancedModel.new()
		c.name = "Crowd_" + model
		add_child(c)
		c.setup(model, CROWD_CAP, {}, true, 0.0, true, ["Body", "Head"])
		if not c.tinted:
			c.queue_free()
			c = null
	_crowds[model] = c
	var slots: Array[int] = []
	if c:
		for i in range(CROWD_CAP - 1, -1, -1):
			slots.append(i)
	_free[model] = slots
	return c


## Copy skeleton poses into the crowd multimeshes; recycle freed peds.
func _render_crowds() -> void:
	var cam := get_viewport().get_camera_3d()
	var cpos := cam.global_position if cam else Vector3.ZERO
	_umbrella_k = move_toward(_umbrella_k, 1.0 if Game.rain > 0.3 else 0.0, get_process_delta_time() * 2.0)
	if _umbrella_k > 0.0 and _umbrellas == null and ModelLib.has_model("umbrella_open"):
		_umbrellas = InstancedModel.new()
		add_child(_umbrellas)
		_umbrellas.setup("umbrella_open", 200, {}, true, 0.0, true, ["Body", "umbrella_open"])
		for i in 200:
			_umbrellas.set_tints(i, UMBRELLA_COLS[i % UMBRELLA_COLS.size()], Color.WHITE, 0, 0)
		Audio.play("umbrella_pop", -6.0)
	var ui := 0
	for i in range(_rendered.size() - 1, -1, -1):
		var p := _rendered[i]
		if not is_instance_valid(p.node) or p.node.is_queued_for_deletion():
			p.mm.hide_instance(p.idx)
			(_free[p.node.get_meta("model") if is_instance_valid(p.node) else _model_of(p)] as Array).append(p.idx)
			_rendered.remove_at(i)
			continue
		var gx := p.node.global_transform
		if gx.origin.distance_squared_to(cpos) > 95.0 * 95.0:
			p.mm.hide_instance(p.idx)
			continue
		var xf := {}
		for k in p.parts:
			xf[k] = (p.parts[k] as Node3D).transform
		p.mm.set_pose_parts(p.idx, gx, xf)
		if _umbrellas and ui < 200:
			if _umbrella_k > 0.01 and not p.sit and p.knocked <= 0.0 and p.mode != "fixed":
				var ux := gx * Transform3D(Basis().scaled(Vector3.ONE * _umbrella_k * 0.85), Vector3(0.32, 1.15, -0.05))
				_umbrellas.set_pose(ui, ux)
			else:
				_umbrellas.hide_instance(ui)
			ui += 1
	if _umbrellas:
		for k in range(ui, _last_ui):
			_umbrellas.hide_instance(k)
		_last_ui = ui


func _model_of(p: Ped) -> String:
	for m in _crowds:
		if _crowds[m] == p.mm:
			return m
	return ""


static func _perimeter(r: Rect2) -> float:
	return 2.0 * (r.size.x + r.size.y)


static func _loop_pos(r: Rect2, s: float) -> Vector3:
	var w := r.size.x
	var h := r.size.y
	s = fposmod(s, 2.0 * (w + h))
	if s < w:
		return Vector3(r.position.x + s, 0, r.position.y)
	s -= w
	if s < h:
		return Vector3(r.end.x, 0, r.position.y + s)
	s -= h
	if s < w:
		return Vector3(r.end.x - s, 0, r.end.y)
	s -= w
	return Vector3(r.position.x, 0, r.end.y - s)


func _rand_in(r: Rect2) -> Vector3:
	return Vector3(rng.randf_range(r.position.x, r.end.x), 0, rng.randf_range(r.position.y, r.end.y))


func _process(delta: float) -> void:
	_t += delta
	var ppos := player.global_position
	var pspeed := absf(player.speed)
	var cam := get_viewport().get_camera_3d()
	for p in peds:
		# Skip work for far-away pedestrians (cheap LOD).
		var far := p.pos.distance_squared_to(ppos) > 70.0 * 70.0
		_update_ped(p, delta, ppos, pspeed, far)
		if p.dog and not far:
			_update_dog(p, delta, ppos, pspeed)
	_render_crowds()


func _update_ped(p: Ped, delta: float, ppos: Vector3, pspeed: float, far: bool) -> void:
	p.react_cd -= delta
	var moving := false
	if p.knocked > 0.0:
		p.knocked -= delta
		if p.hop > 0.05:
			# airborne: tumble
			p.node.rotation.x -= delta * 9.0
		else:
			# landed: lie flat on the back for a moment, then pop up
			p.node.rotation.x = lerp_angle(p.node.rotation.x, -1.45 if p.knocked > 0.5 else 0.0, 0.25)
		if p.knocked <= 0.0:
			p.hop_v = 3.0
	else:
		p.node.rotation.x = lerpf(p.node.rotation.x, 0.0, 0.2)
		p.node.rotation.z = lerpf(p.node.rotation.z, 0.0, 0.2)
		if p.mode == "customer":
			var near := p.pos.distance_to(ppos) < 30.0
			p.anim = "wave_loop" if near else "idle_door"
			if near:
				p.look_at = ppos
		if p.mode == "fixed" or p.mode == "customer":
			if p.look_at != Vector3.INF:
				p.yaw = lerp_angle(p.yaw, atan2(-(p.look_at.x - p.pos.x), -(p.look_at.z - p.pos.z)), 1.0 - exp(-4.0 * delta))
		elif p.idle > 0.0:
			p.idle -= delta
		elif p.wave <= 0.0:
			moving = true
			var prev := p.pos
			if p.mode == "loop":
				p.s += p.speed * (1.0 + 0.5 * Game.rain) * p.dir * delta
				p.pos = _loop_pos(p.rect, p.s)
				if rng.randf() < 0.002:
					p.idle = rng.randf_range(1.5, 4.0)
			else:
				var to := p.target - p.pos
				if to.length() < 0.5:
					p.target = _rand_in(p.rect)
					if rng.randf() < 0.4:
						p.idle = rng.randf_range(1.5, 5.0)
				else:
					p.pos += to.normalized() * p.speed * delta
			var mv := p.pos - prev
			if mv.length() > 0.0005:
				p.yaw = lerp_angle(p.yaw, atan2(-mv.x, -mv.z), 1.0 - exp(-10.0 * delta))

	# React to the scooter
	var rel := p.pos + p.dodge - ppos
	rel.y = 0.0
	var dist := rel.length()
	if p.sit or p.mode == "customer":
		dist = 99.0
	if p.knocked <= 0.0 and dist < 1.25 and pspeed > 2.5:
		_knock(p, rel)
	elif dist < 3.4 and pspeed > 6.5 and p.react_cd <= 0.0 and p.hop <= 0.01 and p.knocked <= 0.0:
		# Close call: big cartoon jump, arms flailing, maybe a spin.
		p.hop_v = 6.5
		p.react_cd = 2.5
		p.flail = 0.9
		if rng.randf() < 0.35:
			p.spin = 0.55
		p.dodge += rel.normalized() * 1.3
		_emote(p.node, ["wow", "sweat", "angry"][rng.randi() % 3])
		Audio.play_at("cartoon_boing" if rng.randf() < 0.5 else "ped_hey", p.pos, -3.0, rng.randf_range(0.9, 1.3))
	elif dist < 5.5 and pspeed > 6.0 and p.react_cd <= 0.0 and p.hop <= 0.01:
		p.hop_v = 4.2
		p.react_cd = 2.0
		p.dodge += rel.normalized() * 0.9
		_emote(p.node, "wow")
		if rng.randf() < 0.35:
			Audio.play_at("ped_hey", p.pos, -4.0, rng.randf_range(0.9, 1.3))
	p.dodge = p.dodge.lerp(Vector3.ZERO, 1.0 - exp(-0.6 * delta))
	p.dodge = p.dodge.limit_length(1.6)
	p.hop_v -= 14.0 * delta
	p.hop = maxf(p.hop + p.hop_v * delta, 0.0)
	if p.hop <= 0.0:
		p.hop_v = 0.0
	p.wave -= delta

	p.node.position = p.pos + p.dodge + Vector3(0, p.hop, 0)
	p.flail = maxf(p.flail - delta, 0.0)
	if p.spin > 0.0:
		p.spin = maxf(p.spin - delta, 0.0)
		p.node.rotation.y = p.yaw + (1.0 - p.spin / 0.55) * TAU
	else:
		p.node.rotation.y = p.yaw
	if p.mode == "customer":
		p.node.scale = p.node.scale.lerp(Vector3.ONE * p.scale, 1.0 - exp(-10.0 * delta))
	else:
		p.node.scale = Vector3.ONE * p.scale
	if far:
		return
	# Procedural walk cycle
	if moving:
		p.walk_phase += delta * p.speed * 7.5
	_emote_tick(p, delta)
	if p.sit:
		p.node.position.y = p.hop - 0.32 * p.scale
		if p.leg_l: p.leg_l.rotation.x = 1.45
		if p.leg_r: p.leg_r.rotation.x = 1.45
		var talk := sin(_t * 2.0 + p.walk_phase)
		if p.arm_l: p.arm_l.rotation.x = 0.5 + talk * 0.15
		if p.arm_r and p.wave <= 0.0: p.arm_r.rotation.x = 0.5 + maxf(talk, 0.0) * 0.5
		if p.head: p.head.rotation.y = sin(_t * 0.7 + p.walk_phase) * 0.5
		if p.wave <= 0.0:
			return
	elif p.anim != "":
		_special_anim(p)
		if p.wave <= 0.0:
			return
	if p.flail > 0.0 or (p.knocked > 0.0 and p.hop > 0.05):
		var f := sin(_t * 30.0 + p.walk_phase)
		if p.arm_l:
			p.arm_l.rotation.x = 0.0
			p.arm_l.rotation.z = -2.4 - f * 0.5
		if p.arm_r:
			p.arm_r.rotation.x = 0.0
			p.arm_r.rotation.z = 2.4 + f * 0.5
		if p.leg_l: p.leg_l.rotation.x = f * 0.8
		if p.leg_r: p.leg_r.rotation.x = -f * 0.8
		return
	var sw := sin(p.walk_phase) * (0.55 if moving else 0.0)
	if p.leg_l: p.leg_l.rotation.x = sw
	if p.leg_r: p.leg_r.rotation.x = -sw
	if p.arm_l: p.arm_l.rotation.x = -sw * 0.8
	if Game.rain > 0.3 and p.arm_r and p.wave <= 0.0 and not p.sit and p.anim == "":
		p.arm_r.rotation.x = -0.4
		p.arm_r.rotation.z = lerpf(p.arm_r.rotation.z, 1.9, 0.2)
		if p.arm_l: p.arm_l.rotation.x = -sw * 0.8
		if p.body:
			p.body.position.y = absf(sin(p.walk_phase)) * 0.05 if moving else 0.0
		return
	if p.arm_r:
		if p.wave > 0.0:
			p.arm_r.rotation.x = 0.0
			p.arm_r.rotation.z = 2.6 + sin(p.wave * 18.0) * 0.4
		else:
			p.arm_r.rotation.x = sw * 0.8
			p.arm_r.rotation.z = lerpf(p.arm_r.rotation.z, 0.0, 0.2)
	if p.body:
		p.body.position.y = absf(sin(p.walk_phase)) * 0.05 if moving else 0.0
	if p.head:
		p.head.rotation.z = sin(p.walk_phase * 0.5) * 0.06


func _special_anim(p: Ped) -> void:
	match p.anim:
		"crank":
			if p.arm_r:
				p.arm_r.rotation.x = -0.9 + sin(_t * 5.0) * 0.6
				p.arm_r.rotation.z = cos(_t * 5.0) * 0.3
			if p.body: p.body.position.y = absf(sin(_t * 5.0)) * 0.03
			if p.head: p.head.rotation.z = sin(_t * 2.5) * 0.15
		"clap":
			var c := absf(sin(_t * 6.0 + p.walk_phase))
			if p.arm_l:
				p.arm_l.rotation.x = -1.2
				p.arm_l.rotation.z = -0.25 - c * 0.3
			if p.arm_r and p.wave <= 0.0:
				p.arm_r.rotation.x = -1.2
				p.arm_r.rotation.z = 0.25 + c * 0.3
			p.node.position.y = p.hop + absf(sin(_t * 3.0 + p.walk_phase)) * 0.06
		"wave_loop":
			if p.arm_r:
				p.arm_r.rotation.x = 0.0
				p.arm_r.rotation.z = 2.5 + sin(_t * 14.0) * 0.45
			if p.arm_l: p.arm_l.rotation.z = lerpf(p.arm_l.rotation.z, 0.0, 0.2)
			if fmod(_t + p.walk_phase, 1.6) < 0.05 and p.hop <= 0.0:
				p.hop_v = 3.0
		"idle_door":
			if p.arm_r: p.arm_r.rotation.z = lerpf(p.arm_r.rotation.z, 0.0, 0.2)
			if p.head: p.head.rotation.y = sin(_t * 0.9 + p.walk_phase) * 0.6
		"sway":
			p.node.rotation.z = sin(_t * 2.6 + p.walk_phase) * 0.12
			if p.head: p.head.rotation.z = sin(_t * 2.6 + p.walk_phase + 0.5) * 0.15
			if p.arm_l: p.arm_l.rotation.z = -0.3 - absf(sin(_t * 2.6)) * 0.4
			if p.arm_r and p.wave <= 0.0: p.arm_r.rotation.z = 0.3 + absf(sin(_t * 2.6)) * 0.4


func _emote_tick(p: Ped, delta: float) -> void:
	p.emote_cd -= delta
	if p.emote_cd > 0.0:
		return
	p.emote_cd = rng.randf_range(6.0, 16.0)
	var cam := get_viewport().get_camera_3d()
	if cam == null or cam.global_position.distance_to(p.pos) > 45.0:
		return
	var e: String = EMOTES[rng.randi() % EMOTES.size()]
	if p.anim == "clap" or p.anim == "sway" or p.anim == "crank":
		e = "music"
	_emote(p.node, e)


func _knock(p: Ped, rel: Vector3) -> void:
	p.knocked = 2.4
	p.hop_v = 7.5
	p.flail = 0.6
	p.dodge += rel.normalized() * 1.8
	_emote(p.node, "angry")
	Audio.play_at("comic_bonk", p.pos, 0.0, rng.randf_range(0.9, 1.1))
	Audio.play_at("ped_oof", p.pos, -2.0, rng.randf_range(0.85, 1.2))
	Fx.comic(p.pos + Vector3(0, 2.6, 0), ["BONK!", "OOF!", "POW!", "WHOOPS!"][rng.randi() % 4], Color("ff5c5c"))
	Fx.puff(p.pos + Vector3(0, 0.3, 0), 16, 1.1)
	Fx.shake(0.35)
	Fx.hitstop(0.07)
	get_tree().create_timer(0.7).timeout.connect(func():
		if is_instance_valid(p.node):
			Fx.dizzy(p.node, 1.6, 1.7))
	# Bystanders gasp and stare.
	var gasp := false
	for o in peds:
		if o != p and o.pos.distance_to(p.pos) < 9.0 and o.knocked <= 0.0:
			o.look_at = p.pos
			o.hop_v = 2.2
			if rng.randf() < 0.5:
				_emote(o.node, "wow")
			gasp = true
	if gasp:
		Audio.play_at("crowd_gasp", p.pos, -6.0)
	player.soft_hit(3.0)
	ped_bumped.emit(p.pos)


func _on_honk(pos: Vector3) -> void:
	for p in peds:
		if p.pos.distance_to(pos) < 14.0 and p.knocked <= 0.0 and rng.randf() < 0.75:
			p.wave = rng.randf_range(0.9, 1.4)
			p.yaw = atan2(-(pos.x - p.pos.x), -(pos.z - p.pos.z))
			p.hop_v = 2.5 + rng.randf() * 2.0
			if rng.randf() < 0.25:
				p.spin = 0.55
			if rng.randf() < 0.4:
				_emote(p.node, ["happy", "heart", "music"][rng.randi() % 3])
	Audio.play_at("ped_yay", pos, -8.0, rng.randf_range(1.0, 1.3))


func _emote(n: Node3D, name: String, h := 2.3) -> void:
	Fx.emote(n, name, h)


## A customer steps out of their door and waits, waving when you get close.
func customer_appear(door: Vector3, facing: Vector3, staff := false) -> Ped:
	var staff_model := "chef" if ModelLib.has_model("chef") else "pedestrian_a"
	var p := _make_ped(staff_model if staff else "", {"tint": Color("fbf8f2"), "tint2": Color("3a3a3a")} if staff else {})
	p.mode = "customer"
	p.pos = door + facing * 0.9
	p.yaw = atan2(-facing.x, -facing.z)
	p.look_at = door + facing * 5.0
	p.node.position = door
	p.node.scale = Vector3.ONE * 0.01
	peds.append(p)
	if not staff:
		_emote(p.node, "wow")
	return p


## Restaurant staff / customer simply goes back inside.
func ped_leave(p: Ped) -> void:
	if p == null or not is_instance_valid(p.node):
		return
	peds.erase(p)
	var tw := p.node.create_tween()
	tw.tween_property(p.node, "scale", Vector3.ONE * 0.01, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(p.node.queue_free)


## Hand-over: the customer cheers (or sulks) and goes back inside.
func customer_receive(p: Ped, happy: bool, stars := 3) -> void:
	if p == null or not is_instance_valid(p.node):
		return
	peds.erase(p)
	var n := p.node
	var tw := n.create_tween()
	if stars >= 5:
		# Perfect delivery: the customer does a backflip!
		_emote(n, "star")
		if p.arm_l:
			p.arm_l.rotation.z = -2.6
		if p.arm_r:
			p.arm_r.rotation.z = 2.6
		var y0 := n.position.y
		tw.tween_method(func(t: float):
			n.position.y = y0 + sin(t * PI) * 1.8
			n.rotation.x = -t * TAU, 0.0, 1.0, 0.75).set_trans(Tween.TRANS_SINE)
		tw.tween_callback(func():
			n.rotation.x = 0.0
			Fx.puff(n.global_position, 10, 0.7))
		tw.tween_property(n, "position:y", y0 + 0.5, 0.14).set_ease(Tween.EASE_OUT)
		tw.tween_property(n, "position:y", y0, 0.14).set_ease(Tween.EASE_IN)
		Audio.play_at("whistle_up", n.global_position, -4.0)
		Audio.play_at("customer_thanks", n.global_position, 0.0, rng.randf_range(0.95, 1.15))
		# neighbours cheer too
		for o in peds:
			if o.pos.distance_to(n.global_position) < 10.0 and o.knocked <= 0.0:
				o.wave = rng.randf_range(0.8, 1.2)
				o.hop_v = 3.5
		Audio.play_at("cheer_small", n.global_position, -4.0)
	elif happy:
		_emote(n, "heart")
		for i in 3:
			tw.tween_property(n, "position:y", 0.7, 0.16).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
			tw.tween_property(n, "position:y", 0.0, 0.16).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
		if p.arm_l:
			p.arm_l.rotation.z = -2.6
		if p.arm_r:
			p.arm_r.rotation.z = 2.6
		Audio.play_at("customer_thanks", n.global_position, 0.0, rng.randf_range(0.95, 1.15))
	else:
		_emote(n, "sweat")
		var y := n.rotation.y
		tw.tween_property(n, "rotation:y", y + 0.3, 0.2)
		tw.tween_property(n, "rotation:y", y - 0.3, 0.2)
		tw.tween_property(n, "rotation:y", y, 0.2)
	tw.tween_interval(0.4)
	tw.tween_property(n, "scale", Vector3.ONE * 0.01, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(n.queue_free)


func _bubble(n: Node3D, text: String, col: Color) -> void:
	var l := Label3D.new()
	l.text = text
	l.font = font
	l.font_size = 64
	l.pixel_size = 0.012
	l.outline_size = 18
	l.modulate = col
	l.outline_modulate = Color.WHITE
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.position = Vector3(0, 2.0, 0)
	l.scale = Vector3.ONE * 0.1
	n.add_child(l)
	var tw := l.create_tween()
	tw.tween_property(l, "scale", Vector3.ONE, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "position:y", 2.5, 0.9)
	tw.tween_property(l, "modulate:a", 0.0, 0.3)
	tw.tween_callback(l.queue_free)


## A customer pops out of a door, cheers (or grumbles), and goes back inside.
func spawn_customer(door: Vector3, facing: Vector3, happy: bool) -> void:
	var p := _make_ped()
	var yaw := atan2(-facing.x, -facing.z)
	p.node.position = door
	p.node.rotation.y = yaw
	p.node.scale = Vector3.ONE * 0.01
	var tw := p.node.create_tween()
	tw.tween_property(p.node, "scale", Vector3.ONE * 1.45, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(p.node, "position", door + facing * 0.9, 0.25)
	if p.arm_r:
		tw.tween_property(p.arm_r, "rotation:z", 2.6, 0.15)
	if happy:
		tw.tween_property(p.node, "position:y", 0.5, 0.15).set_ease(Tween.EASE_OUT)
		tw.tween_property(p.node, "position:y", 0.0, 0.15).set_ease(Tween.EASE_IN)
		tw.tween_property(p.node, "position:y", 0.4, 0.13).set_ease(Tween.EASE_OUT)
		tw.tween_property(p.node, "position:y", 0.0, 0.13).set_ease(Tween.EASE_IN)
		_bubble(p.node, "♥", Color("ff5c8a"))
	else:
		tw.tween_property(p.node, "rotation:y", yaw + 0.3, 0.2)
		tw.tween_property(p.node, "rotation:y", yaw - 0.3, 0.2)
		tw.tween_property(p.node, "rotation:y", yaw, 0.2)
		_bubble(p.node, "...", Color("8395a7"))
	tw.tween_interval(0.6)
	tw.tween_property(p.node, "scale", Vector3.ONE * 0.01, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(p.node.queue_free)

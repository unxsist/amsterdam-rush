extends Node3D
## Wires up the slice: city, scooter, camera, systems, UI.

var builder: CityBuilder
var city: Node3D
var scooter: Scooter
var rig: CameraRig
var daynight: DayNight
var post: MeshInstance3D
var post_mat: ShaderMaterial
var systems := {}


func _ready() -> void:
	daynight = DayNight.new()
	daynight.name = "DayNight"
	add_child(daynight)

	builder = CityBuilder.new()
	city = builder.build(self)

	scooter = Scooter.new()
	scooter.name = "Scooter"
	add_child(scooter)
	var hub: Dictionary = builder.hubs[0]
	scooter.global_position = hub["zone"]
	scooter.heading = CityMap.yaw_for(Vector2i(1, 0))

	rig = CameraRig.new()
	rig.name = "CameraRig"
	add_child(rig)
	rig.target = scooter
	rig.snap()
	scooter.bumped.connect(func(i: float): rig.add_trauma(clampf(i * 0.07, 0.08, 0.75)))
	scooter.boosted.connect(func(l: int):
		rig.add_trauma(0.12 * l)
		rig.kick_fov(5.0 + 3.0 * l))

	_build_post()
	_setup_systems()

	if Game.has_arg("--bot"):
		var bot := DevBot.new()
		bot.main = self
		add_child(bot)
	if Game._arg_value("--timescale") != "":
		Engine.time_scale = float(Game._arg_value("--timescale"))
		Engine.max_physics_steps_per_frame = 32
	if Game.has_arg("--overhead"):
		Game.camera_follow = false
	if Game.has_arg("--play") or Game.skip_title:
		Game.skip_title = false
		start_game()
	else:
		_show_title()
	if Game.has_arg("--shot"):
		_screenshot_mode()


func _setup_systems() -> void:
	# Optional systems are added as they come online.
	for entry in [
		["Drawbridge", "res://scripts/world/drawbridge.gd"],
		["Traffic", "res://scripts/world/traffic.gd"],
		["Pedestrians", "res://scripts/world/pedestrians.gd"],
		["Boats", "res://scripts/world/boats.gd"],
		["Life", "res://scripts/world/life.gd"],
		["StreetLights", "res://scripts/world/street_lights.gd"],
		["Weather", "res://scripts/world/weather.gd"],
		["Chaos", "res://scripts/world/chaos.gd"],
		["Orders", "res://scripts/orders.gd"],
		["Objective", "res://scripts/objective.gd"],
		["Shift", "res://scripts/shift.gd"],
		["RouteGuide", "res://scripts/route_guide.gd"],
		["TitleRide", "res://scripts/title_ride.gd"],
		["HUD", "res://scripts/ui/hud.gd"],
	]:
		if not ResourceLoader.exists(entry[1]) or entry[0] in Game._arg_value("--no").split(","):
			continue
		var n: Node = (load(entry[1]) as GDScript).new()
		n.name = entry[0]
		systems[entry[0]] = n
		if n.has_method("setup"):
			n.call("setup", self)
		add_child(n)


func _build_post() -> void:
	# Full-screen quad on the camera: outlines + background blur + grade.
	post = MeshInstance3D.new()
	post.name = "Post"
	var q := QuadMesh.new()
	q.size = Vector2(1, 1)
	post.mesh = q
	post.extra_cull_margin = 16384.0
	post.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	post.position = Vector3(0, 0, -2)
	post_mat = ShaderMaterial.new()
	post_mat.shader = load("res://shaders/post3d.gdshader")
	post_mat.render_priority = -128
	post.material_override = post_mat
	rig.cam.add_child(post)
	set_tilt_shift(Game.tilt_shift)
	set_outlines(Game.outlines)


func set_outlines(on: bool) -> void:
	Game.outlines = on
	post_mat.set_shader_parameter("outline_enabled", 1.0 if on else 0.0)


func set_tilt_shift(on: bool) -> void:
	Game.tilt_shift = on
	post_mat.set_shader_parameter("dof_enabled", 1.0 if on else 0.0)


func _show_title() -> void:
	Game.set_state(Game.State.TITLE)
	Audio.set_ambience("ambience_city")
	if systems.has("TitleRide"):
		systems["TitleRide"].call("start")
	else:
		rig.focus = builder.map.center(Vector2i(18, 11))
		rig.set_orbit(builder.map.center(Vector2i(18, 11)))
	if systems.has("HUD"):
		systems["HUD"].call("show_title")


func start_game() -> void:
	rig.orbit_mode = false
	if systems.has("TitleRide"):
		systems["TitleRide"].call("stop")
		# Shift starts at the hub.
		scooter.global_position = builder.hubs[0]["zone"]
		scooter.heading = CityMap.yaw_for(Vector2i(1, 0))
		scooter.velocity = Vector3.ZERO
		scooter.speed = 0.0
	rig.snap()
	if not Game.has_arg("--play"):
		rig.blend_in(1.8)
	Game.set_state(Game.State.PLAYING)
	if systems.has("Shift"):
		systems["Shift"].call("begin")
	Audio.set_music(Cities.current()["music"]["day"])
	Audio.set_ambience(Cities.current().get("ambience", "ambience_city"))
	if Audio.has_method("play_jingle") and not Game.has_arg("--play"):
		Audio.call("play_jingle", "jingle_shift")
	if systems.has("HUD"):
		systems["HUD"].call("hide_title")


func _process(_delta: float) -> void:
	post_mat.set_shader_parameter("focus_dist", rig.cam.global_position.distance_to(rig.focus))
	post_mat.set_shader_parameter("night", Game.night)
	if Game.state == Game.State.PLAYING:
		var night := daynight.night_amount(Game.time_of_day)
		var music: Dictionary = Cities.current()["music"]
		var want: String = music["day"]
		if Game.rain > 0.5 and Audio.get_stream("music_rain") != null:
			want = "music_rain"
		if Game.is_rush():
			want = music["rush"]
		elif night > 0.5:
			want = music["night"]
		Audio.set_music(want)
		Audio.set_ambience("ambience_night" if night > 0.5 else Cities.current().get("ambience", "ambience_city"))


# --- dev: screenshots ---------------------------------------------------------

func _screenshot_mode() -> void:
	var path := Game._arg_value("--shot")
	var delay := float(Game._arg_value("--delay")) if Game._arg_value("--delay") != "" else 2.0
	var drive := Game.has_arg("--drive")
	if Game._arg_value("--at") != "":
		var p := Game._arg_value("--at").split(",")
		scooter.global_position = builder.map.center(Vector2i(int(p[0]), int(p[1])))
		if p.size() > 2:
			scooter.heading = deg_to_rad(float(p[2]))
		rig.snap()
	if drive:
		Input.action_press("accelerate")
	if Game._arg_value("--landmark") != "" and builder.landmark_pos != Vector3.INF:
		# Dev: city-card thumbnail, orbit the landmark (--landmark=dist,pitch,yaw).
		var lp := Game._arg_value("--landmark").split(",")
		if systems.has("TitleRide"):
			systems["TitleRide"].call("stop")
		rig.hero_mode = false
		rig.orbit_dist = float(lp[0])
		rig.orbit_pitch = float(lp[1]) if lp.size() > 1 else 38.0
		rig.yaw = deg_to_rad(float(lp[2])) if lp.size() > 2 else 0.5
		rig.orbit_speed = 0.0
		rig.set_orbit(builder.landmark_pos)
		rig.focus = builder.landmark_pos
	if Game._arg_value("--stage") != "":
		_stage(Game._arg_value("--stage"))
	if Game.has_arg("--nohud") and systems.has("HUD"):
		systems["HUD"].visible = false
	var ui := Game._arg_value("--ui")
	if ui != "" and systems.has("HUD"):
		await get_tree().create_timer(0.6).timeout
		var hud: HUD = systems["HUD"]
		for u in Game._arg_value("--buy").split(",", false):
			Game.buy_upgrade(u)
		var parts := ui.split(":")
		match parts[0]:
			"garage":
				hud.open_garage(parts[1] if parts.size() > 1 else "scooter", Game.state != Game.State.TITLE)
				if parts.size() > 3:
					hud.garage.try_cosmetic(parts[2], parts[3])
			"settings":
				hud.open_settings()
			"cities":
				hud.open_city_select()
			"card":
				hud.mechanic_card.show_card(Career.level(), Career.shift_name(), Career.intro())
			"deliver":
				hud.delivery_card.show_result("Sanne", 12.40, 5, hud.root.size, 3.10, "ramen")
			"pause":
				hud.toggle_pause()
			"results":
				get_tree().paused = true
				hud.results.show_results({"stars": 2, "earned": 48.6, "tips": 7.2, "bonus": 10.0, "deliveries": 8,
					"five_stars": 3, "best_streak": 4, "targets": [16, 34, 55]})
	await get_tree().create_timer(delay).timeout
	if Game.has_arg("--pause") and systems.has("HUD"):
		systems["HUD"].call("toggle_pause")
		await get_tree().create_timer(0.5).timeout
	if drive:
		Input.action_release("accelerate")
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)
	print("[shot] saved ", path)
	print("[perf] fps=%d draw_calls=%d" % [Engine.get_frames_per_second(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	var br = systems.get("Drawbridge")
	if br:
		print("[bridge] phase=%d passable=%s leaves=%s barge=%s" % [br.phase, br.passable, [br.leaves[0].rotation.x, br.leaves[0].global_position] if br.leaves.size() else [], br.barge.position if br.barge else null])
	print("[stats] deliveries=%d money=%.2f xp=%d rank=%d battery=%.0f time=%s" % [Game.deliveries, Game.money, Game.xp, Game.rank, scooter.battery, Game.clock_text()])
	get_tree().quit()


## Dev: set up a little scene for a tutorial-card picture (--stage=name, with
## --play --nohud). Each one shows its mechanic up close, in a low 3/4 view.
func _stage(stage: String) -> void:
	var orders: OrderManager = systems.get("Orders")
	rig.see_through = false
	var orbit := func(at: Vector3, dist: float, pitch: float, yaw: float):
		rig.orbit_dist = dist
		rig.orbit_pitch = pitch
		rig.orbit_speed = 0.0
		rig.yaw = yaw
		rig.set_orbit(at)
		rig.focus = at
	# Look along the street at a building front: the camera stays in the
	# street instead of ending up inside the houses across it.
	var along := func(at: Vector3, out: Vector3, dist: float, pitch: float, toward := 0.35):
		var dir := out.cross(Vector3.UP) * cos(toward) + out * sin(toward)
		orbit.call(at, dist, pitch, atan2(dir.x, dir.z))
	# Front three-quarter view of the scooter, also along the street.
	var front := func(dist: float, pitch: float):
		orbit.call(scooter.global_position + Vector3(0, 1.2, 0), dist, pitch, scooter.heading + PI + 0.12)
	await get_tree().create_timer(0.3).timeout
	match stage:
		"box":
			# Two meals waiting at the restaurant next door, the box open.
			var o := orders._spawn_offer()
			orders._spawn_offer(false, o.food)
			_stage_restaurant(o, orbit)
		"drift":
			orbit.call(scooter.global_position, 16.0, 36.0, scooter.heading + PI - 0.2)
			rig.orbit_follow = scooter
			Input.action_press("accelerate")
			await get_tree().create_timer(1.6).timeout
			Input.action_press("steer_left")
			Input.action_press("drift")
		"battery":
			scooter.battery = 14.0
			var hub: Dictionary = builder.hubs[0]
			var f := ((hub["zone"] as Vector3) - (hub["door"] as Vector3)).normalized()
			along.call((hub["door"] as Vector3) + f * 3.0 + Vector3(0, 2.5, 0), f, 20.0, 26.0)
		"rain":
			var br = systems.get("Drawbridge")
			var at := scooter.global_position
			if br:
				at = Vector3(br.bridge_x, 0.0, br.canal_z)
			orbit.call(at, 30.0, 32.0, deg_to_rad(30.0))
		"vip":
			_stage_restaurant(orders._spawn_offer(true), orbit)
		"fragile":
			orders._pick_up(orders._spawn_offer(false, "ramen"))
			front.call(13.0, 26.0)
			for k in 4:
				await get_tree().create_timer(0.6).timeout
				orders._jostle(9.0)


func _stage_restaurant(o: OrderManager.Order, orbit: Callable) -> void:
	var r: Dictionary = o.restaurant
	var f := ((r["zone"] as Vector3) - (r["door"] as Vector3)).normalized()
	scooter.global_position = (r["zone"] as Vector3) + f.cross(Vector3.UP) * (OrderManager.ZONE_R + 2.5)
	scooter.heading = atan2(-f.x, -f.z) + PI * 0.5
	# Along the street, so the camera doesn't end up behind the houses across it.
	var dir := f.cross(Vector3.UP) * cos(0.3) + f * sin(0.3)
	orbit.call((r["door"] as Vector3) + f * 3.5 + Vector3(0, 2.6, 0), 14.0, 22.0, atan2(dir.x, dir.z))


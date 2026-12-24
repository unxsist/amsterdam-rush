extends Node
## Global game state: economy, rank, clock, settings, input map.

signal money_changed(amount: float, delta: float)
signal xp_changed(xp: int)
signal rank_up(rank_index: int)
signal banner(text: String, sub: String, color: Color)
signal hour_changed(hour: int)
signal state_changed(state: int)
signal look_changed
signal tuning_changed

enum State { TITLE, PLAYING, PAUSED }

const SECONDS_PER_HOUR := 30.0
const START_HOUR := 17.2

var state: int = State.TITLE
var money := 10.0
var xp := 0
var rank := 0
var deliveries := 0
var streak := 0
var time_of_day := START_HOUR  # hours, 0..24
var day := 1
var seconds_per_hour := SECONDS_PER_HOUR
var shifts_played := 0
var night := 0.0  # 0 day .. 1 night, set by DayNight

# Perks (driven by rank)
var box_slots := 3
var decay_mult := 1.0
var battery_capacity_mult := 1.0
var golden := false
var jostle_mult := 1.0
var rain := 0.0            # 0..1, set by Weather
var rainbow_bonus := 0.0   # seconds of rainbow tip bonus left
var tip_frenzy := 0.0      # seconds of chaos-event tip bonus left

## Player profile: looks, owned cosmetics, upgrade levels. Saved to disk.
const SAVE_PATH := "user://profile.json"
var profile := {
	"name": "Rookie",
	"city": "amsterdam",
	"paint": "tulip", "trim": "white", "seat": "cream",
	"skin": 1, "hair": 1, "pants": "navy", "horn": "horn_meep",
	"owned": [],
	"city_stars": {},
	"upgrades": {"motor": 0, "accel": 0, "grip": 0, "battery": 0, "thermo": 0, "springs": 0},
}
var _save_enabled := true
var skip_title := false   # set before reloading the scene for another city

# Settings
var camera_follow := true    # chase camera; off = fixed overhead view
var direct_controls := true   # screen-relative WASD/stick (fixed camera)
var tilt_shift := true
var outlines := true
var music_volume := 0.8
var sfx_volume := 1.0
var force_touch := false
## Graphics: 0 low (iPad / older Macs), 1 medium, 2 high (reflections,
## bounce light, light shafts). Applied by DayNight.apply_quality().
var gfx_quality := 2
signal graphics_changed

var _last_hour := -1


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_input()
	force_touch = "--touch" in OS.get_cmdline_user_args() or OS.has_feature("mobile")
	var start_arg := _arg_value("--hour")
	if start_arg != "":
		time_of_day = float(start_arg)
	_save_enabled = not (has_arg("--bot") or has_arg("--shot") or has_arg("--fresh"))
	if _save_enabled:
		load_profile()
	if OS.has_feature("mobile") and not FileAccess.file_exists(SAVE_PATH):
		gfx_quality = 0
	if _arg_value("--gfx") != "":
		gfx_quality = int(_arg_value("--gfx"))
	if _arg_value("--money") != "":
		money = float(_arg_value("--money"))
	if _arg_value("--xp") != "":
		add_xp(int(_arg_value("--xp")))
	for kv in _arg_value("--look").split(",", false):
		var p := kv.split(":")
		profile[p[0]] = int(p[1]) if p[0] in ["skin", "hair"] else p[1]
	_apply_rank_perks()


func _arg_value(key: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with(key + "="):
			return a.split("=")[1]
	return ""


func has_arg(key: String) -> bool:
	return key in OS.get_cmdline_user_args() or _arg_value(key) != ""


func _process(delta: float) -> void:
	if state != State.PLAYING:
		return
	rainbow_bonus = maxf(rainbow_bonus - delta, 0.0)
	tip_frenzy = maxf(tip_frenzy - delta, 0.0)
	time_of_day += delta / seconds_per_hour
	if time_of_day >= 24.0:
		time_of_day -= 24.0
		day += 1
	var h := int(time_of_day)
	if h != _last_hour:
		_last_hour = h
		hour_changed.emit(h)


func set_state(s: int) -> void:
	state = s
	get_tree().paused = s == State.PAUSED
	state_changed.emit(s)


# --- economy --------------------------------------------------------------

func add_money(amount: float) -> void:
	money += amount
	money_changed.emit(money, amount)
	save_profile()


func add_xp(amount: int) -> void:
	xp += amount
	save_profile.call_deferred()
	xp_changed.emit(xp)
	while rank + 1 < Data.RANKS.size() and xp >= Data.RANKS[rank + 1]["xp"]:
		rank += 1
		_apply_rank_perks()
		rank_up.emit(rank)


func _apply_rank_perks() -> void:
	var career_box: int = int(Career.rule("box"))
	box_slots = (4 if rank >= 2 else 3) if career_box >= 3 else career_box
	decay_mult = (0.7 if rank >= 3 else 1.0) * (1.0 - 0.15 * level("thermo")) * float(Career.rule("decay"))
	battery_capacity_mult = (1.5 if rank >= 4 else 1.0) * (1.0 + 0.25 * level("battery"))
	jostle_mult = 1.0 - 0.22 * level("springs")
	golden = rank >= 5


# --- garage -----------------------------------------------------------------

func level(upgrade_id: String) -> int:
	return int(profile["upgrades"].get(upgrade_id, 0))


func upgrade_price(upgrade_id: String) -> int:
	var u: Dictionary = Data.find(Data.UPGRADES, upgrade_id)
	var lv := level(upgrade_id)
	return -1 if lv >= u["prices"].size() else int(u["prices"][lv])


func buy_upgrade(upgrade_id: String) -> bool:
	var price := upgrade_price(upgrade_id)
	if price < 0 or money < price:
		return false
	profile["upgrades"][upgrade_id] = level(upgrade_id) + 1
	add_money(-price)
	_apply_rank_perks()
	tuning_changed.emit()
	save_profile()
	return true


## Is a cosmetic usable? (free, owned, or unlocked by rank with price 0)
func owns(slot: String, item: Dictionary) -> bool:
	if rank < int(item.get("rank", 0)):
		return false
	return int(item.get("price", 0)) == 0 or ("%s:%s" % [slot, item["id"]]) in profile["owned"]


func buy_cosmetic(slot: String, item: Dictionary) -> bool:
	if owns(slot, item):
		return true
	var price := int(item.get("price", 0))
	if rank < int(item.get("rank", 0)) or money < price:
		return false
	(profile["owned"] as Array).append("%s:%s" % [slot, item["id"]])
	add_money(-price)
	save_profile()
	return true


func set_look(key: String, value: Variant) -> void:
	profile[key] = value
	look_changed.emit()
	save_profile()


## Scooter speed/handling multipliers from tuning.
func stat(name: String) -> float:
	match name:
		"speed": return 1.0 + 0.08 * level("motor")
		"accel": return 1.0 + 0.18 * level("accel")
		"handling": return 1.0 + 0.1 * level("grip")
		"grip": return 1.0 + 0.15 * level("grip")
	return 1.0


# --- save -------------------------------------------------------------------

func save_profile() -> void:
	if not _save_enabled:
		return
	var data := {
		"look_v": 2, "money": money, "xp": xp, "deliveries": deliveries, "day": day, "shifts": shifts_played,
		"profile": profile,
		"settings": {"music": music_volume, "sfx": sfx_volume, "tilt": tilt_shift,
			"outlines_v3": outlines, "follow_v3": camera_follow, "direct": direct_controls, "gfx": gfx_quality},
	}
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(data, "\t"))


func load_profile() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	var data = JSON.parse_string(f.get_as_text()) if f else null
	if not data is Dictionary:
		return
	money = float(data.get("money", money))
	deliveries = int(data.get("deliveries", 0))
	day = int(data.get("day", 1))
	shifts_played = int(data.get("shifts", 0))
	var x := int(data.get("xp", 0))
	xp = 0
	rank = 0
	while rank + 1 < Data.RANKS.size() and x >= Data.RANKS[rank + 1]["xp"]:
		rank += 1
	xp = x
	var p: Dictionary = data.get("profile", {})
	for k in p:
		if k == "upgrades":
			for u in p[k]:
				profile["upgrades"][u] = int(p[k][u])
		else:
			profile[k] = p[k]
	if not data.has("shifts"):
		# Saves from before the rework of the look: adopt the new look.
		profile["paint"] = "tulip"
		profile["seat"] = "cream"
	var s: Dictionary = data.get("settings", {})
	music_volume = float(s.get("music", music_volume))
	sfx_volume = float(s.get("sfx", sfx_volume))
	tilt_shift = bool(s.get("tilt", tilt_shift))
	outlines = bool(s.get("outlines_v3", outlines))
	camera_follow = bool(s.get("follow_v3", camera_follow))
	direct_controls = bool(s.get("direct", direct_controls))
	gfx_quality = int(s.get("gfx", gfx_quality))


func reset_profile() -> void:
	shifts_played = 0
	profile["city_stars"] = {}
	profile["city"] = "amsterdam"
	money = 10.0
	xp = 0
	rank = 0
	deliveries = 0
	streak = 0
	profile["owned"] = []
	for k in profile["upgrades"]:
		profile["upgrades"][k] = 0
	profile["paint"] = "tulip"
	profile["trim"] = "white"
	profile["seat"] = "cream"
	profile["horn"] = "horn_meep"
	_apply_rank_perks()
	money_changed.emit(money, 0.0)
	xp_changed.emit(xp)
	look_changed.emit()
	tuning_changed.emit()
	save_profile()


func rank_progress() -> float:
	if rank + 1 >= Data.RANKS.size():
		return 1.0
	var a: int = Data.RANKS[rank]["xp"]
	var b: int = Data.RANKS[rank + 1]["xp"]
	return clampf(float(xp - a) / float(b - a), 0.0, 1.0)


# --- clock ----------------------------------------------------------------

func clock_text() -> String:
	var h := int(time_of_day)
	var m := int((time_of_day - h) * 60.0) / 5 * 5
	return "%02d:%02d" % [h, m]


func is_rush() -> bool:
	var t := time_of_day
	return (t >= 12.0 and t < 13.5) or (t >= 18.0 and t < 20.5)


func rush_name() -> String:
	if time_of_day >= 12.0 and time_of_day < 13.5:
		return "Lunch Rush"
	if time_of_day >= 18.0 and time_of_day < 20.5:
		return "Dinner Rush"
	return ""


func day_phase() -> String:
	var t := time_of_day
	if t < 6.0: return "Night"
	if t < 11.0: return "Morning"
	if t < 17.0: return "Afternoon"
	if t < 21.0: return "Evening"
	return "Night"


# --- input ----------------------------------------------------------------

func _setup_input() -> void:
	_action("accelerate", [KEY_W, KEY_UP], [JOY_BUTTON_A], [[JOY_AXIS_TRIGGER_RIGHT, 1.0]])
	_action("brake", [KEY_S, KEY_DOWN], [JOY_BUTTON_X], [[JOY_AXIS_TRIGGER_LEFT, 1.0]])
	_action("steer_left", [KEY_A, KEY_LEFT], [JOY_BUTTON_DPAD_LEFT], [[JOY_AXIS_LEFT_X, -1.0]])
	_action("steer_right", [KEY_D, KEY_RIGHT], [JOY_BUTTON_DPAD_RIGHT], [[JOY_AXIS_LEFT_X, 1.0]])
	_action("drift", [KEY_SPACE, KEY_SHIFT], [JOY_BUTTON_RIGHT_SHOULDER, JOY_BUTTON_B], [])
	_action("horn", [KEY_H, KEY_E], [JOY_BUTTON_Y], [])
	_action("pause", [KEY_ESCAPE, KEY_P], [JOY_BUTTON_START], [])
	_action("camera_toggle", [KEY_C], [JOY_BUTTON_BACK], [])
	_action("garage", [KEY_G], [JOY_BUTTON_LEFT_SHOULDER], [])


func _action(name: String, keys: Array, buttons: Array, axes: Array) -> void:
	if InputMap.has_action(name):
		return
	InputMap.add_action(name, 0.2)
	for k in keys:
		var e := InputEventKey.new()
		e.physical_keycode = k
		InputMap.action_add_event(name, e)
	for b in buttons:
		var e := InputEventJoypadButton.new()
		e.button_index = b
		InputMap.action_add_event(name, e)
	for a in axes:
		var e := InputEventJoypadMotion.new()
		e.axis = a[0]
		e.axis_value = a[1]
		InputMap.action_add_event(name, e)


## Stars collected per city (career stars, capped at 18 per city).
func city_stars(id: String) -> int:
	return int(profile.get("city_stars", {}).get(id, 0))


func total_stars() -> int:
	var n := 0
	for k in profile.get("city_stars", {}):
		n += int(profile["city_stars"][k])
	return n


## Cities open up as you collect stars anywhere (--unlock-all for dev).
func city_unlocked(c: Dictionary) -> bool:
	return has_arg("--unlock-all") or total_stars() >= int(c.get("unlock", 0))


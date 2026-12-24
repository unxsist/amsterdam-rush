class_name Shift
extends Node
## A shift is one round of play (Overcooked-style): a few minutes from
## late afternoon into dusk, three money targets for ★/★★/★★★, then results.
## Money, XP and garage progress persist between shifts.

signal star_earned(stars: int)
signal final_rush
signal finished(summary: Dictionary)

const START_HOUR := 17.0
const END_HOUR := 20.6

var main: Node
var orders: OrderManager
var duration := 300.0
var time_left := 300.0
var targets: Array[int] = [20, 45, 75]
var earned := 0.0
var tips := 0.0
var deliveries := 0
var five_stars := 0
var best_streak := 0
var stars := 0
var running := false
var _rush_warned := false
var _last_tick := -1


func setup(m: Node) -> void:
	main = m


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	orders = main.systems.get("Orders")
	if Game._arg_value("--shift") != "":
		duration = float(Game._arg_value("--shift"))
	var t: Array = Career.rule("targets")
	targets = [int(t[0]), int(t[1]), int(t[2])]
	if Game._arg_value("--shift") == "":
		duration = float(Career.rule("duration"))
	if orders:
		orders.delivered.connect(_on_delivered)


func begin() -> void:
	time_left = duration
	running = true
	var start := START_HOUR
	if Game._arg_value("--hour") != "":
		start = float(Game._arg_value("--hour"))
	Game.time_of_day = start
	Game.seconds_per_hour = duration / maxf(END_HOUR - start, 0.5)


func elapsed_frac() -> float:
	return 1.0 - time_left / duration


func next_target() -> int:
	return targets[mini(stars, targets.size() - 1)]


func _on_delivered(_o: OrderManager.Order, r: Dictionary) -> void:
	if not running:
		return
	earned += float(r["total"])
	tips += float(r["tip"])
	deliveries += 1
	best_streak = maxi(best_streak, int(r["streak"]))
	if int(r["stars"]) == 5:
		five_stars += 1
	while stars < targets.size() and earned >= targets[stars]:
		stars += 1
		star_earned.emit(stars)


func _process(delta: float) -> void:
	if not running or Game.state != Game.State.PLAYING:
		return
	time_left = maxf(time_left - delta, 0.0)
	if time_left <= 30.0 and not _rush_warned:
		_rush_warned = true
		final_rush.emit()
	var sec := ceili(time_left)
	if time_left <= 10.0 and sec != _last_tick:
		_last_tick = sec
		Audio.play("tick", -6.0, 1.0 + (10 - sec) * 0.03)
	if time_left <= 0.0:
		_finish()


func _finish() -> void:
	running = false
	var bonus := stars * 5.0
	if bonus > 0.0:
		Game.add_money(bonus)
	Game.add_xp(stars * 10)
	Game.shifts_played += 1
	var cs: Dictionary = Game.profile.get("city_stars", {})
	var cid: String = Cities.current()["id"]
	cs[cid] = mini(int(cs.get(cid, 0)) + stars, 18)
	Game.profile["city_stars"] = cs
	Game.save_profile()
	finished.emit({
		"stars": stars, "earned": earned, "tips": tips, "bonus": bonus, "deliveries": deliveries,
		"five_stars": five_stars, "best_streak": best_streak, "targets": targets,
	})

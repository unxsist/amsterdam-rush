extends Node
## Sound manager. Missing files are ignored so the game runs before audio exists.
##
## play("ped_hey") picks a random variant among ped_hey, ped_hey_1 .. ped_hey_9
## (whichever exist; never the same one twice in a row). Works for names that
## only exist as numbered variants too (play("bird_chirp") -> bird_chirp_1..3).
## Music runs on a "Music" bus (created if the project has none) so jingles can
## duck it without fighting the cross-fade tweens.

const DIR := "res://assets/audio/"
const MUSIC_BUS := "Music"
const LOOPS := [
	"scooter_motor", "drift_loop", "ambience_city", "ambience_night",
	"bridge_bell_loop", "music_main", "music_rush", "music_night",
	"music_title", "street_organ", "food_sizzle",
	"music_paris", "music_tokyo", "music_barcelona", "ambience_beach",
	"music_london", "music_berlin",
	"rain_loop", "rain_heavy_loop", "wind_loop", "music_rain",
]

var _cache := {}
var _variants := {}
var _last_variant := {}
var _pool: Array[AudioStreamPlayer] = []
var _pool3d: Array[AudioStreamPlayer3D] = []
var _music_a: AudioStreamPlayer
var _music_b: AudioStreamPlayer
var _music_current := ""
var _ambience: AudioStreamPlayer
var _ambience_current := ""
var _music_bus_base_db := 0.0
var _duck_tween: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ensure_music_bus()
	for i in 20:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_pool.append(p)
	for i in 16:
		var p := AudioStreamPlayer3D.new()
		p.unit_size = 14.0
		p.max_distance = 90.0
		p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		add_child(p)
		_pool3d.append(p)
	_music_a = AudioStreamPlayer.new()
	_music_b = AudioStreamPlayer.new()
	_ambience = AudioStreamPlayer.new()
	for p in [_music_a, _music_b, _ambience]:
		p.volume_db = -80.0
		add_child(p)
	_music_a.bus = MUSIC_BUS
	_music_b.bus = MUSIC_BUS


func _ensure_music_bus() -> void:
	var idx := AudioServer.get_bus_index(MUSIC_BUS)
	if idx == -1:
		AudioServer.add_bus()
		idx = AudioServer.get_bus_count() - 1
		AudioServer.set_bus_name(idx, MUSIC_BUS)
		AudioServer.set_bus_send(idx, "Master")
	_music_bus_base_db = AudioServer.get_bus_volume_db(idx)


func get_stream(name: String) -> AudioStream:
	if _cache.has(name):
		return _cache[name]
	var path := DIR + name + ".ogg"
	var s: AudioStream = null
	if ResourceLoader.exists(path):
		s = load(path)
		if s is AudioStreamOggVorbis:
			(s as AudioStreamOggVorbis).loop = name in LOOPS
	_cache[name] = s
	return s


## Existing names among `name`, `name_1` .. `name_9` (looked up once, cached).
func get_variants(name: String) -> Array:
	if _variants.has(name):
		return _variants[name]
	var list: Array = []
	if ResourceLoader.exists(DIR + name + ".ogg"):
		list.append(name)
	for i in range(1, 10):
		var v := "%s_%d" % [name, i]
		if ResourceLoader.exists(DIR + v + ".ogg"):
			list.append(v)
	_variants[name] = list
	return list


func _pick(name: String) -> AudioStream:
	var list := get_variants(name)
	if list.is_empty():
		return null
	var i := 0
	if list.size() > 1:
		i = randi() % list.size()
		if i == int(_last_variant.get(name, -1)):
			i = (i + 1) % list.size()
		_last_variant[name] = i
	var chosen: String = list[i]
	return get_stream(chosen)


func play(name: String, volume_db := 0.0, pitch := 1.0) -> void:
	_play_stream(_pick(name), volume_db, pitch)


func _play_stream(s: AudioStream, volume_db: float, pitch: float) -> void:
	if s == null:
		return
	for p in _pool:
		if not p.playing:
			p.stream = s
			p.volume_db = volume_db + linear_to_db(Game.sfx_volume)
			p.pitch_scale = pitch
			p.play()
			return


func play_at(name: String, pos: Vector3, volume_db := 0.0, pitch := 1.0) -> void:
	var s := _pick(name)
	if s == null:
		return
	for p in _pool3d:
		if not p.playing:
			p.stream = s
			p.global_position = pos
			p.volume_db = volume_db + linear_to_db(Game.sfx_volume)
			p.pitch_scale = pitch
			p.play()
			return


## A short musical sting (jingle_rankup, jingle_shift, ...) that ducks the music
## while it plays.
func play_jingle(name: String, volume_db := 0.0, duck_db := 9.0) -> void:
	var s := _pick(name)
	if s == null:
		return
	_play_stream(s, volume_db, 1.0)
	duck_music(duck_db, maxf(s.get_length() - 0.5, 0.3))


## Lower the music by `amount_db` for `seconds`, then fade it back.
func duck_music(amount_db := 8.0, seconds := 2.0) -> void:
	var idx := AudioServer.get_bus_index(MUSIC_BUS)
	if idx == -1:
		return
	if _duck_tween and _duck_tween.is_valid():
		_duck_tween.kill()
	var now := AudioServer.get_bus_volume_db(idx) - _music_bus_base_db
	var low := -absf(amount_db)
	_duck_tween = create_tween()
	_duck_tween.tween_method(_set_duck, minf(now, 0.0), low, 0.12)
	_duck_tween.tween_interval(maxf(seconds, 0.0))
	_duck_tween.tween_method(_set_duck, low, 0.0, 0.8)


func _set_duck(v: float) -> void:
	var idx := AudioServer.get_bus_index(MUSIC_BUS)
	if idx >= 0:
		AudioServer.set_bus_volume_db(idx, _music_bus_base_db + v)


## A persistent loop player owned by the caller (engine sound etc.).
func make_loop(name: String, parent: Node, positional := false) -> Node:
	var s := get_stream(name)
	var p: Node
	if positional:
		var p3 := AudioStreamPlayer3D.new()
		p3.unit_size = 12.0
		p3.max_distance = 70.0
		p3.stream = s
		p = p3
	else:
		var p2 := AudioStreamPlayer.new()
		p2.stream = s
		p = p2
	parent.add_child(p)
	if s != null:
		p.call("play")
	return p


func set_music(name: String, fade := 2.0) -> void:
	if name == _music_current:
		return
	_music_current = name
	var s := get_stream(name)
	if s == null and name.begins_with("music_"):
		s = get_stream("music_main")  # the source has no track of its own for every city
	var old := _music_a
	_music_a = _music_b
	_music_b = old
	var target := linear_to_db(maxf(Game.music_volume, 0.001)) - 6.0
	var tw := create_tween().set_parallel(true)
	tw.tween_property(_music_b, "volume_db", -80.0, fade)
	if s != null:
		_music_a.stream = s
		_music_a.volume_db = -60.0
		_music_a.play()
		tw.tween_property(_music_a, "volume_db", target, fade)


func refresh_music_volume() -> void:
	if _music_a.playing:
		_music_a.volume_db = linear_to_db(maxf(Game.music_volume, 0.001)) - 6.0


func set_ambience(name: String) -> void:
	if name == _ambience_current:
		return
	_ambience_current = name
	var s := get_stream(name)
	if s == null:
		return
	var tw := create_tween()
	tw.tween_property(_ambience, "volume_db", -60.0, 1.5)
	tw.tween_callback(func():
		_ambience.stream = s
		_ambience.play())
	tw.tween_property(_ambience, "volume_db", -14.0, 2.0)

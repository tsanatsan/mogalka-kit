extends Node
## MOGALKA Kit / analytics 1.0.0, the part inside a Godot game. It has no network,
## no key and no player id. Short facts go over the launcher's local bridge, the
## launcher checks consent and sends them. Until it says so, this node sleeps.
##   panel.analytics.begin("match", {"map_id":"meadow","mode":"race"})
##   panel.analytics.finish()            the match has reached its end
##   panel.analytics.quit("left")        the player is out before the end
## A name is a short Latin word. Never a nickname, a room code or a position.

const EVERY := 15000                        # ms between summaries of the frame rate
const STEP := 0.5                           # ms of frame time in one bucket
const BUCKETS := 200

var bridge := Callable()                    ## Sends a Dictionary to the launcher.
var enabled := false
var open := ""                              ## "match", "free" or "" outside a game
var serial := 0                             ## Number of the last begin(), to end only your own
var _frames := PackedInt32Array()
var _count := 0
var _last := 0
var _due := 0
var _pings := 0
var _ping_sum := 0
var _ping_max := 0

func _init() -> void:
	name = "Analytics"
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_process(false)
	_frames.resize(BUCKETS)

func enable(value: bool) -> void:
	if enabled == value:
		return
	enabled = value
	open = ""                               # what began in silence stays uncounted
	_last = 0
	_due = Time.get_ticks_msec() + 5000
	set_process(value)

## `kind`: "match" has an end, "free" is riding, training or walking around.
## `id` is equal for everybody in one match, see key().
func begin(kind: String, facts := {}, id := "") -> int:
	quit("left")
	open = kind
	serial += 1
	_tell(kind + "_started", facts, id)
	return serial

func finish(facts := {}) -> void:
	if open != "":
		_tell(open + ("_completed" if open == "match" else "_ended"), facts)
		open = ""

func quit(reason: String, facts := {}) -> void:
	if open != "":
		_tell(open + ("_abandoned" if open == "match" else "_ended"), facts.merged({"reason":reason}))
		open = ""

## The game could not enter a match. A reason is a code, not the text on the screen.
func refused(reason: String) -> void:
	_tell("match_join_failed", {"reason":reason})

## An event of this game only, for something that happens a few times an evening.
func event(what: String, facts := {}) -> void:
	_tell(what, facts)

func ping(ms: int) -> void:
	if enabled and ms >= 0:
		_pings += 1
		_ping_sum += ms
		_ping_max = maxi(_ping_max, ms)

static func key(parts: Array) -> String:
	return str(parts).sha256_text().left(16)

func _tell(what: String, facts: Dictionary, id := "") -> void:
	if enabled and bridge.is_valid():
		var message := {"type":"track","event":what,"props":facts}
		if id != "":
			message.match = id
		bridge.call(message)

func _notification(what: int) -> void:
	# A window in the background is throttled by the system, not slow.
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		set_process(false)
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_last = 0
		set_process(enabled)

func _process(_delta: float) -> void:
	var now := Time.get_ticks_usec()
	if _last > 0:
		_frames[clampi(int((now - _last) * .001 / STEP), 0, BUCKETS - 1)] += 1
		_count += 1
	_last = now
	if now > _due * 1000 and _count > 0:
		_due = int(now * .001) + EVERY
		_summary()

func _summary() -> void:
	var message := {"type":"perf","fps":_rate(.5),"fps_low":_rate(.95)}
	if _pings > 0:
		message.ping = roundi(float(_ping_sum) / _pings)
		message.ping_max = _ping_max
	bridge.call(message)

## Frames a second that this share of all frames reaches.
func _rate(share: float) -> int:
	var left := _count * share
	for i in BUCKETS:
		left -= _frames[i]
		if left <= 0:
			return roundi(1000.0 / ((i + .5) * STEP))
	return 10

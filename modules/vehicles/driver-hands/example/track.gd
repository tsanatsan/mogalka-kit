extends RefCounted
## сценарий проверки: угол руля (градусы, как жмут с клавиатуры) и передачи по времени
const TURN := [[0., 0.], [2.6, 0.], [2.75, 136.], [3.7, 136.], [3.85, 0.], [5.2, 0.], [5.35, -136.], [6.2, -136.], [6.5, 136.], [7.3, 136.], [7.45, 0.], [8.6, 0.], [9.4, 45.], [10.2, -45.], [11., 0.], [13., 0.]]
const GEARS := [[.1, 1], [1.1, 2], [4.3, 3], [8.0, 4], [9.3, 5], [11.3, 4], [12.0, 1]]
const LAST := 13.
static func wheel(t: float) -> float:
	for i in TURN.size() - 1: if t <= TURN[i + 1][0]: return deg_to_rad(lerpf(TURN[i][1], TURN[i + 1][1], (t - TURN[i][0]) / (TURN[i + 1][0] - TURN[i][0])))
	return 0.
static func gear(t: float) -> int:
	var g := 0
	for x in GEARS: if t >= x[0]: g = x[1]
	return g
static func make(parent: Node3D, spokes: Array):
	var l: Node3D = load("res://base/hand_l.glb").instantiate(); var r: Node3D = load("res://base/hand_r.glb").instantiate(); parent.add_child(l); parent.add_child(r)
	var h = load("res://base/driver_hands.gd").new(); h.setup(l, r, JSON.parse_string(FileAccess.get_file_as_string("res://base/hands.json")), spokes); return h

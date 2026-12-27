extends SceneTree
## прогон без картинки: печать событий, точки суставов каждого кадра в json. -- ПАПКА ВЫХОД.json
static func angle(t: float) -> float: # руль, градусы: вправо до 340, постоять, назад, влево, прямо
	var K := [[0., 0.], [.5, 0.], [2.5, 340.], [3.3, 340.], [5.2, 0.], [5.7, 0.], [7.0, -200.], [7.5, -200.], [8.7, 0.], [9.6, 0.]]
	for i in K.size() - 1:
		if t <= K[i + 1][0]: var x: float = (t - K[i][0]) / (K[i + 1][0] - K[i][0]); return lerpf(K[i][1], K[i + 1][1], x * x * (3. - 2. * x) * .75 + x * .25)
	return 0.
static func kit(d0: String, k: String, W: Node) -> Array:
	var d := GLTFDocument.new(); var st := GLTFState.new(); d.append_from_file("%s/kit_%s/hand.glb" % [d0, k], st); var m = d.generate_scene(st); W.add_child(m); return [m, JSON.parse_string(FileAccess.get_file_as_string("%s/%s.json" % [d0, k]))]
static func dump(r) -> Dictionary:
	var o := {}; for b in r.ids: var p: Vector3 = r.sk.get_bone_global_pose(r.ids[b]).origin; o[b] = [p.x, -p.z, p.y]
	for f in ["index", "middle", "ring", "pinky", "thumb"]: var g: Transform3D = r.sk.get_bone_global_pose(r.ids[f + "2"]); var tip: Vector3 = g.origin + g.basis.y.normalized() * {"index": 19.66, "middle": 21.35, "ring": 21.25, "pinky": 19.69, "thumb": 27.34}[f] * 1.06e-3; o[f + "3"] = [tip.x, -tip.z, tip.y]
	o.wrist = r.wrist_deg(); return o
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var W := Node3D.new(); root.add_child(W); var rg := []; var js := []
	for k in ["wheel", "wheel_r"]: var q := kit(a[0], k, W); await process_frame; var r = load("res://arm_rig.gd").new(); r.setup(q[0]); rg.append(r); js.append(q[1])
	var H = load("res://wheel_hands.gd").new(); H.setup(rg[0], rg[1], JSON.parse_string(FileAccess.get_file_as_string(a[0] + "/poses.json")), js[0].HM, js[1].HM)
	var ts := 1.
	for q in a.slice(2): if q.begins_with("TS="): ts = float(q.substr(3))
	for q in a.slice(2): if not q.begins_with("TS="): H.set(q.get_slice("=", 0), float(q.get_slice("=", 1)))
	var o := []; var n := int(9.6 / ts * 60)
	for i in n:
		var w := deg_to_rad(angle(i / 60. * ts)); H.update(w, 1. / 60.); o.append({"a": rad_to_deg(w), "L": dump(rg[0]), "R": dump(rg[1]), "on": [H.h[0].on, H.h[1].on], "u": [H.h[0].u, H.h[1].u], "dbg": [0., H.gap() * 1000., H.side() * 1000., H.h[0].gg, H.h[1].gg, 1 if H.h[0].pull else 0, 1 if H.h[1].pull else 0], "roll": [H.h[0].roll, H.h[1].roll]})
	for e in H.events: print(e)
	FileAccess.open(a[1], FileAccess.WRITE).store_string(JSON.stringify(o)); quit()

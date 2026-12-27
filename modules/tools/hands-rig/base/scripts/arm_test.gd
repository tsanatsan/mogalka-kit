extends SceneTree
## Godot --headless --path ПРОЕКТ_СО_СКРИПТАМИ --script arm_test.gd -- /полный/путь/hand.glb
func _initialize() -> void:
	var d := GLTFDocument.new(); var st := GLTFState.new(); var f: String = OS.get_cmdline_user_args()[0]; assert(d.append_from_file(f, st) == OK); var m: Node3D = d.generate_scene(st); root.add_child(m); await process_frame
	var a = load("res://arm_rig.gd").new(); a.setup(m); var L := {}; var worst := 0.; var slip := 0.; var jump := 0.; var wr := 0.; var lastw := Vector3(); var n := 0; var tip0 := Vector3(); var tip1 := Vector3()
	var chain := [["upper", "fore"], ["fore", "hand"]]; for q in ["index", "middle", "ring", "pinky", "thumb"]: chain.append([q + "0", q + "1"]); chain.append([q + "1", q + "2"])
	for c in chain: L[c[0]] = a.base.upper.origin.distance_to(a.base.fore.origin) if c[0] == "upper" else (a.base.fore.origin.distance_to(a.base.hand.origin) if c[0] == "fore" else a.rest[c[0]].origin.distance_to(a.rest[c[1]].origin))
	a.update(Transform3D(), 0.); tip0 = a.sk.get_bone_global_pose(a.ids.index2).origin; a.update(Transform3D(), 1.); tip1 = a.sk.get_bone_global_pose(a.ids.index2).origin
	for i in 1200:
		var t := i / 60.; var o := Transform3D(Basis(Vector3(.3, 1, .2).normalized(), sin(t * 1.7) * .14) , Vector3(sin(t * 2.1) * .02, sin(t * 3.) * .015, cos(t * 1.3) * .02)); a.sway(Vector3(sin(t * 5.) * .04, cos(t * 4.) * .04, sin(t * 3.) * .04), 1. / 60.); a.update(o, .5 + .5 * sin(t * 9.))
		for c in chain: worst = maxf(worst, absf(a.sk.get_bone_global_pose(a.ids[c[0]]).origin.distance_to(a.sk.get_bone_global_pose(a.ids[c[1]]).origin) - L[c[0]]))
		slip = maxf(slip, a.sk.get_bone_global_pose(a.ids.hand).origin.distance_to((o * a.base.hand).origin)); var e: Vector3 = a.sk.get_bone_global_pose(a.ids.fore).origin; if i > 30: jump = maxf(jump, e.distance_to(lastw))
		lastw = e; wr = maxf(wr, a.wrist_deg()); n += 1
	print("РУКА поз %d, фаз %d: кости меняют длину на %.3f мм, кисть съезжает с предмета на %.3f мм, локоть за кадр до %.1f мм, запястье до %.0f°, кончик указательного ходит на %.1f мм" % [n, a.keys.size(), worst * 1000., slip * 1000., jump * 1000., wr, tip0.distance_to(tip1) * 1000.]); quit()

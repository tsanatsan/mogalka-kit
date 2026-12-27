extends SceneTree
func tw(r, a: String, b: String, ax: Vector3) -> float: # скрутка кости a относительно b, считая от прямой позы модели
	var g := func(n: String) -> Quaternion: return (r.sk.get_bone_global_pose(r.ids[n]).basis.orthonormalized() * r.rest[n].basis.orthonormalized().inverse()).get_rotation_quaternion()
	var q: Quaternion = g.call(a) * g.call(b).inverse(); return rad_to_deg(wrapf(2. * atan2(Vector3(q.x, q.y, q.z).dot(ax), q.w), -PI, PI))
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var cam := Camera3D.new(); root.add_child(cam); await process_frame
	var d := GLTFDocument.new(); var st := GLTFState.new(); d.append_from_file(a[0], st); var H = load("res://base/weapon_hands.gd").new(); H.setup(cam, d.generate_scene(st), a[1], "one" in a)
	for i in 60: H.update(1. / 60.)
	for z in 2:
		var r = H.rigs[z]; var B: Dictionary = r.base; var u0: Vector3 = (B.fore.origin - B.upper.origin).normalized(); var f0: Vector3 = (B.hand.origin - B.fore.origin).normalized()
		var U: Transform3D = r.sk.get_bone_global_pose(r.ids.upper); var F: Transform3D = r.sk.get_bone_global_pose(r.ids.fore); var h: Transform3D = r.sk.get_bone_global_pose(r.ids.hand); var u1 := (F.origin - U.origin).normalized(); var f1 := (h.origin - F.origin).normalized()
		print("ЛП"[z], " кости %.0f+%.0f, локоть в модели %.0f°, сейчас %.0f°; скрутка в локте %.0f°, у кисти %.0f°; плечо " % [r.l1 * 1000, r.l2 * 1000, 180 - rad_to_deg(u0.angle_to(f0)), 180 - rad_to_deg(u1.angle_to(f1)), tw(r, "fore", "upper", f1), tw(r, "hand", "fore", f1)], U.origin.snapped(Vector3.ONE * .001), " локоть ", F.origin.snapped(Vector3.ONE * .001), " кисть ", h.origin.snapped(Vector3.ONE * .001))
	quit()

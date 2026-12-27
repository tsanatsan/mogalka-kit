extends SceneTree
## godot --path ПРОЕКТ -s shot.gd -- ВЫХОД ствол.glb grip.json вид(eyes|left|under|right) [one] [t0 t1 шаг]   модель и хват копируются в проект сами (run.sh)
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var L = load("res://look.gd"); root.size = Vector2i(960, 600); root.msaa_3d = Viewport.MSAA_4X; var W := Node3D.new(); root.add_child(W); await process_frame; DirAccess.make_dir_recursive_absolute(a[0]); L.light(W, Color(.32, .34, .38))
	var d := GLTFDocument.new(); var st := GLTFState.new(); d.append_from_file(a[1], st); var cam := Camera3D.new(); cam.near = .02; W.add_child(cam); cam.current = true
	var H = load("res://base/weapon_hands.gd").new(); H.setup(cam, d.generate_scene(st), a[2], "one" in a); var act: Dictionary = H.core.A; var see := cam
	if a[3] != "eyes": see = Camera3D.new(); see.near = .02; H.root.add_child(see); see.current = true
	if a[3] == "eyes": cam.fov = act.cams.eyes[2]
	else: var v: Dictionary = {"left": [act.cams.left[0], act.cams.left[1]], "right": [[520, 120, 160], [0, 40, 0]], "under": [[-300, 120, -330], [0, 40, 0]]}; see.fov = 38.; var p: Array = v[a[3]]; see.transform = Transform3D(Basis(), H.v3(p[0]) / 1000.).looking_at(H.v3(p[1]) / 1000.)
	var sl := [L.sleeve(H.root, H.rigs[0]), L.sleeve(H.root, H.rigs[1])]; var t0 := 0.; var t1 := .2; var step := 100; if a.size() > 6: t0 = float(a[-3]); t1 = float(a[-2]); step = int(a[-1])
	for i in int(t1 * 60.) + 1:
		for e in act.demo: if roundi(e[0] * 60.) == i and a.size() > 6: H.play(e[1])
		H.update(1. / 60.); for z in 2: L.sleeve_at(sl[z], H.rigs[z])
		if a.size() > 6: if i / 60. < t0 or i % step != 0: continue
		elif i < 6: continue
		for z in 2: await process_frame
		root.get_texture().get_image().save_jpg("%s/%s_%03d.jpg" % [a[0], a[3], i], .95)
		if a.size() <= 6: break
	print("запястье: левое %.0f, правое %.0f градусов" % [H.rigs[0].wrist_deg(), H.rigs[1].wrist_deg()]); quit()

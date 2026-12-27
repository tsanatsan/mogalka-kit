extends SceneTree
## съёмка перехвата: -- ПАПКА ВЫХОД вид(eyes|side) t0 t1
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var L = load("res://look.gd"); var RUN = load("res://wheel_run.gd"); root.size = Vector2i(960, 720); root.msaa_3d = Viewport.MSAA_4X; var W := Node3D.new(); root.add_child(W); var rg := []; var js := []; DirAccess.make_dir_recursive_absolute(a[1])
	for k in ["wheel", "wheel_r"]: var q: Array = RUN.kit(a[0], k, W); await process_frame; L.toon(q[0]); var r = load("res://arm_rig.gd").new(); r.setup(q[0]); rg.append(r); js.append(q[1])
	var H = load("res://wheel_hands.gd").new(); H.setup(rg[0], rg[1], JSON.parse_string(FileAccess.get_file_as_string(a[0] + "/poses.json")), js[0].HM, js[1].HM)
	var piv := Node3D.new(); W.add_child(piv); L.wheel(piv); L.dash(W); L.light(W, Color(.98, .72, .34)); var cam := Camera3D.new(); cam.near = .02; W.add_child(cam); cam.current = true
	if a[2] == "eyes": cam.fov = 58.; cam.look_at_from_position(Vector3(0, .43, .50), Vector3(0, -.005, .02))
	else: cam.fov = 40.; cam.look_at_from_position(Vector3(-.62, .62, .62), Vector3(.0, .02, .08))
	var sl := [L.sleeve(W, rg[0]), L.sleeve(W, rg[1])]
	var n := 0; var man := []; var ev := 0; var t1 := float(a[4])
	for i in int(t1 * 60) + 1:
		var t := i / 60.; var w := deg_to_rad(RUN.angle(t)); H.update(w, 1. / 60.); for z in 2: L.sleeve_at(sl[z], rg[z])
		piv.transform = Transform3D(Basis(H.nrm, -w), Vector3())
		if t < float(a[3]) or i % 5 != 0: continue
		for z in 2: await process_frame
		root.get_texture().get_image().save_jpg("%s/%s_%03d.jpg" % [a[1], a[2], n], .95); var took: bool = H.events.size() > ev and H.events.slice(ev).any(func(e): return e[2] == "взяла"); ev = H.events.size(); man.append([t, rad_to_deg(w), took, H.h[0].on, H.h[1].on]); n += 1
	FileAccess.open("%s/%s.json" % [a[1], a[2]], FileAccess.WRITE).store_string(JSON.stringify(man)); print("СНЯТО ", n); quit()

extends SceneTree
## съёмка: godot --path ПРОЕКТ -s shot.gd -- ВЫХОД вид(eyes|side) t0 t1 шаг(кадров)
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var L = load("res://look.gd"); var T = load("res://track.gd"); root.size = Vector2i(960, 600); root.msaa_3d = Viewport.MSAA_4X; var W := Node3D.new(); root.add_child(W); await process_frame; DirAccess.make_dir_recursive_absolute(a[0])
	var A := Node3D.new(); W.add_child(A); A.rotation.x = deg_to_rad(2.2); var H = T.make(A, [-13., 193.]) # руль Club Racing наклонён на 22.8°, руки посчитаны для 25°
	L.light(W, Color(.98, .72, .34)); L.dash(A); var piv := Node3D.new(); A.add_child(piv); wheel(piv, L); var lev := Node3D.new(); A.add_child(lev); lev.position = H.PIVOT; L.rod(lev, Vector3(), Vector3(0, H.LEN, 0), .007, L.mat(Color(.6, .62, .68), .3)); var s := SphereMesh.new(); s.radius = .024; s.height = .048; L.add(lev, s, L.mat(Color(.1, .1, .12)), Transform3D(Basis(), Vector3(0, H.LEN, 0)))
	var b := BoxMesh.new(); b.size = Vector3(.26, .3, .9); L.add(A, b, L.mat(Color(.20, .20, .27), .8), Transform3D(Basis(), Vector3(.33, -.68, .15)))
	var cam := Camera3D.new(); cam.near = .05; W.add_child(cam); cam.current = true
	if a[1] == "eyes": cam.fov = 61.; cam.position = Vector3(0, .297, .62)
	elif a[1] == "down": cam.fov = 61.; cam.position = Vector3(0, .297, .62); cam.rotation = Vector3(-.50, -.25, 0)
	else: cam.fov = 42.; cam.look_at_from_position(Vector3(.95, .55, .75), Vector3(.14, -.12, .10))
	var sl := [L.sleeve(A, H.rigs[0]), L.sleeve(A, H.rigs[1])]; var n := 0
	for i in int(float(a[3]) * 60.) + 1:
		var t := i / 60.; H.shift(T.gear(t)); var v: float = H.update(T.wheel(t), 1. / 60.); for z in 2: L.sleeve_at(sl[z], H.rigs[z])
		piv.transform = Transform3D(Basis(H.H.nrm, -v), Vector3()); lev.basis = H.stick
		if a[1] == "eyes": var g: float = H.sm(H.look); cam.rotation = Vector3(-.074 - .15 * g, -.09 * g, 0)
		if t < float(a[2]) or i % int(a[4]) != 0: continue
		for z in 2: await process_frame
		root.get_texture().get_image().save_jpg("%s/%s_%04d.jpg" % [a[0], a[1], i], .95); n += 1
	print("СНЯТО ", n); quit()
func wheel(p: Node3D, L) -> void:
	var n := Vector3(0, sin(deg_to_rad(25.)), cos(deg_to_rad(25.))); var up := Vector3(0, n.z, -n.y); var lea = L.mat(Color(.15, .15, .18)); var t := TorusMesh.new(); t.inner_radius = .1695; t.outer_radius = .2005; t.rings = 96; t.ring_segments = 24; L.add(p, t, lea, Transform3D(Basis(Vector3.RIGHT, n, -up), Vector3()))
	for s in [-1., 1.]: var d: Vector3 = Vector3.RIGHT * s * cos(deg_to_rad(13.)) - up * sin(deg_to_rad(13.)); L.rod(p, d * .05 - n * .02, d * .178 - n * .004, .013, L.mat(Color(.52, .54, .60), .35))
	L.rod(p, -n * .055, -n * .010, .062, lea, .050); L.rod(p, up * .18, up * .19, .017, L.mat(Color(.9, .2, .16)))

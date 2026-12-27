extends SceneTree
## точки суставов в Godot против расчёта и снимок
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var out := a[0]; root.size = Vector2i(480 * 4, 400 * 2); var n := 0
	for i in range(1, a.size()):
		var k := a[i]; var J: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("%s/%s.json" % [out, k]))
		var d := GLTFDocument.new(); var st := GLTFState.new(); d.append_from_file("%s/kit_%s/hand.glb" % [out, k], st); var vc := SubViewport.new(); vc.size = Vector2i(480, 400); vc.own_world_3d = true; vc.render_target_update_mode = SubViewport.UPDATE_ALWAYS; root.add_child(vc)
		var m = d.generate_scene(st); vc.add_child(m); await process_frame
		var r = load("res://arm_rig.gd").new(); r.setup(m); r.update(Transform3D(), 0.); await process_frame
		var worst := 0.; for f in J.points: for q in 3: var p = J.points[f][q]; worst = maxf(worst, (r.sk.global_transform * r.sk.get_bone_global_pose(r.ids[f + str(q)]).origin).distance_to(Vector3(p[0], p[2], -p[1])))
		var g = m.find_children("Glove*", "MeshInstance3D", true, false)[0]; print("GODOT %s: сустав мимо расчёта до %.3f мм, мягкая ладонь = %.0f" % [k, worst * 1000., g.get_blend_shape_value(0)])
		var e := WorldEnvironment.new(); e.environment = Environment.new(); e.environment.background_mode = Environment.BG_COLOR; e.environment.background_color = Color(.16, .16, .17); e.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.environment.ambient_light_color = Color.WHITE; e.environment.ambient_light_energy = .5; vc.add_child(e)
		var l := DirectionalLight3D.new(); vc.add_child(l); l.look_at_from_position(Vector3(-.4, .8, .5), Vector3.ZERO)
		for s in J.shapes: # предмет
			var mi := MeshInstance3D.new(); var v := func(x): return Vector3(x[0], x[2], -x[1])
			if s.type == "capsule": var c := CapsuleMesh.new(); c.radius = s.r; var A: Vector3 = v.call(s.a); var B: Vector3 = v.call(s.b); c.height = A.distance_to(B) + 2. * s.r; mi.mesh = c; mi.transform = Transform3D(Basis(Quaternion(Vector3.UP, (B - A).normalized())), (A + B) / 2.)
			elif s.type == "sphere": var c := SphereMesh.new(); c.radius = s.r; c.height = 2. * s.r; mi.mesh = c; mi.position = v.call(s.c)
			elif s.type == "torus": var c := TorusMesh.new(); c.inner_radius = s.R - s.r; c.outer_radius = s.R + s.r; c.rings = 96; mi.mesh = c; mi.transform = Transform3D(Basis(Quaternion(Vector3.UP, v.call(s.n).normalized())), v.call(s.c))
			else: var c := BoxMesh.new(); c.size = Vector3(s.half[0], s.half[1], s.half[2]) * 2.; mi.mesh = c; mi.transform = Transform3D(Basis(v.call(s.axes[0]), v.call(s.axes[1]), v.call(s.axes[2])), v.call(s.c))
			vc.add_child(mi)
		var sx := 1. if J.side == "R" else -1.; var c0 = J.points.middle[0]; var t := Vector3(c0[0], c0[2], -c0[1]); var cam := Camera3D.new(); cam.fov = 38.; cam.near = .01; vc.add_child(cam); cam.look_at_from_position(t + (Vector3(-.36 * sx, .06, -.08) if n % 2 else Vector3(-.16 * sx, .24, .34)), t); cam.current = true
		var tr := TextureRect.new(); tr.texture = vc.get_texture(); tr.position = Vector2(480 * (n % 4), 400 * (n / 4)); root.add_child(tr); n += 1
	for i in 12: await process_frame
	root.get_texture().get_image().save_png(out + "/godot.png"); quit()

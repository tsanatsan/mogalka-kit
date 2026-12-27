extends SceneTree
## проверка числами, без окна: godot --headless --path ПРОЕКТ -s test.gd -- [спица слева] [спица справа]
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var sp := [float(a[0]), float(a[1])] if a.size() > 1 else [-13., 193.]; var W := Node3D.new(); root.add_child(W); await process_frame; var T = load("res://track.gd"); var H = T.make(W, sp)
	for q in a.slice(2): (H if H.get(q.get_slice("=", 0)) != null else H.H).set(q.get_slice("=", 0), float(q.get_slice("=", 1)))
	var worst := [0., 0.]; var fast := [0., 0.]; var was := [Vector3(), Vector3()]; var stretch := 0.; var near := 999.; var lag := 0.; var top := ["", ""]; var when := ["", ""]; var both := 0; var jump := 0.; var n := int(T.LAST * 60.); var ms := Time.get_ticks_usec(); var bad := []
	for i in n:
		var t := i / 60.; H.shift(T.gear(t)); var v: float = H.update(T.wheel(t), 1. / 60.); lag = maxf(lag, absf(rad_to_deg(v - T.wheel(t))))
		for z in 2:
			var r = H.rigs[z]; var p: Vector3 = r.sk.get_bone_global_pose(r.ids.hand).origin; var e: Vector3 = r.sk.get_bone_global_pose(r.ids.fore).origin; var s: Vector3 = r.sk.get_bone_global_pose(r.ids.upper).origin; var w: float = r.wrist_deg()
			if w > worst[z]: worst[z] = w; top[z] = "%.2f с, руль %.0f, фаза %d" % [t, rad_to_deg(v), H.st]
			if i > 0 and p.distance_to(was[z]) * 60. > fast[z]: fast[z] = p.distance_to(was[z]) * 60.; when[z] = "%.2f с" % t
			was[z] = p; stretch = maxf(stretch, maxf(absf(s.distance_to(e) - r.l1), absf(e.distance_to(p) - r.l2)) * 1000.)
		if not H.H.h[0].on and not H.H.h[1].on: both += 1
		var g: float = H.H.gap() * 1000.; if g < near: near = g
		if g < 60.: bad.append("%.2f" % t)
	print("время на кадр %.3f мс" % ((Time.get_ticks_usec() - ms) / 1000. / n)); print("запястье, градусы: левое %.0f (%s), правое %.0f (%s)" % [worst[0], top[0], worst[1], top[1]]); print("скорость кисти, м/с: %.1f (%s) %.1f (%s)" % [fast[0], when[0], fast[1], when[1]]); print("кости растянулись на %.3f мм" % stretch); print("предплечья сходятся до %.0f мм; кадров ближе 60 мм: %d %s" % [near, bad.size(), " ".join(bad.slice(0, 6))]); print("обе руки в воздухе, кадров: ", both); print("руль в кадре отстаёт до %.0f градусов" % lag); print("рычаг: ", H.log, " передача ", H.gear)
	for e in H.H.events: print("   ", e)
	quit()

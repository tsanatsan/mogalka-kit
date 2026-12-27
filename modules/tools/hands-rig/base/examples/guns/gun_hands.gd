extends RefCounted
## Две руки и любой ствол. Действия описаны дорожками в act.json (act.py): ствол, детали, магазин/патрон, левая, правая, события. Времена в секундах.
## Сдвиг: [x вправо, y вперёд, z вверх мм, поворот x, y, z в градусах, как в Godot]. Каждый кадр update(место покоя, dt); действие play("reload").
const ARM := preload("arm_rig.gd")
var L; var R; var gun: Node3D; var n := {}; var home := {}; var A := {}; var act := {}; var t := 0.; var held := {}; var props := {}; var cur := {}; var gx := Transform3D(); var clock := 0.; var events := []; var pool := []; var ci := 0; var tkick := 9.; var falls := {}; var last := {}; var tsf := 9.; var speed := 1.; var finger := 0. ## вне действия: 0..1 палец жмёт спуск, меньше нуля вытянут вдоль рамки
const HIP := Transform3D(Basis(Vector3(-.4, -.25, -.88), Vector3(.30, -.95, .13), Vector3(-.87, -.21, .45)), Vector3(-.19, -.33, .20)) ## кисть у подсумка слева
const HIPR := Transform3D(Basis(Vector3(-.4, .25, .88), Vector3(-.30, -.95, .13), Vector3(.87, -.21, .45)), Vector3(.21, -.34, .20)) ## у пояса справа
const CHEST := Transform3D(Basis(Vector3(-0.758, 0.651, 0.030), Vector3(0.517, 0.628, -0.582), Vector3(-0.397, -0.426, -0.813)), Vector3(-0.190, -0.120, 0.370)) ## стрельба с одной руки: левый кулак у груди, за кадром
static func s(a: float) -> float: a = clampf(a, 0., 1.); return a * a * (3. - 2. * a)
static func ease_(a: float, k: String) -> float:
	a = clampf(a, 0., 1.)
	match k:
		"l": return a
		"a": return a * a
		"d": return 1. - (1. - a) * (1. - a)
		"h": return 0. if a < 1. else 1.
	return s(a)
static func X(o: Array) -> Transform3D: return Transform3D(Basis.from_euler(Vector3(deg_to_rad(o[3]), deg_to_rad(o[4]), deg_to_rad(o[5]))) if o.size() > 3 else Basis(), Vector3(o[0], o[2], -o[1]) / 1000.)
var ELBOW := Vector3(-.105, -.065, -.285) ## левый локоть от плеча: в сторону и чуть ниже кисти, иначе запястье в хвате ломается
const CHEST_ELBOW := Vector3(-.10, -.28, -.06)
const BACK := Vector3(0, 0, .05) ## левое плечо назад: рука прямее, запястье меньше гнётся
func setup(l, r, model: Node3D, lib: Dictionary, hml: Array, hmr: Array, a: Dictionary) -> void:
	L = l; R = r; gun = model; A = a; L.load_poses(lib, hml); L.hint = ELBOW; L.sh0 += BACK + X(A.get("shL", [0, 0, 0])).origin; R.sh0 += X(A.get("shR", [0, 0, 0])).origin; R.load_poses(lib, hmr)
	if A.has("elbowL"): var e: Array = A.elbowL; ELBOW = Vector3(e[0], e[2], -e[1]); L.hint = ELBOW
	if A.has("elbowR"): var e: Array = A.elbowR; R.hint = Vector3(e[0], e[2], -e[1])
	for x in model.find_children("*", "Node3D", true, false): n[String(x.name)] = x; home[String(x.name)] = x.transform
	for p in A.props: props[p] = Transform3D(); if n.has(p): n[p].top_level = true
	for p in A.get("hide", []): n[p].visible = false
	if n.has("case"):
		n["case"].visible = false; n["case"].top_level = true
		for i in 6: var c = n["case"].duplicate(); model.add_child(c); c.top_level = true; c.visible = false; pool.append({"n": c, "t": 99.})
	held = A.idle.duplicate(true)
func play(name: String) -> void: act = A.acts[name]; t = 0.; events.append([snappedf(clock, .01), name])
func track(k: Array, x: float, def): # ключи [t, значение, вид хода]: два соседних и доля между ними
	if k.is_empty(): return [def, def, 1.]
	if x <= k[0][0]: return [k[0], k[0], 1.]
	for i in range(1, k.size()): if x < k[i][0]: return [k[i - 1], k[i], (x - k[i - 1][0]) / (k[i][0] - k[i - 1][0])]
	return [k[-1], k[-1], 1.]
func off(k: Array, x: float) -> Transform3D: var q: Array = track(k, x, [0, [0, 0, 0]]); return X(q[0][1]).interpolate_with(X(q[1][1]), ease_(q[2], q[1][2] if q[1].size() > 2 else "s"))
func frame(name: String, rest: Transform3D) -> Transform3D:
	if name == "gun": return gx
	if name == "world": return rest
	if name.begins_with("hip:"): var p := name.substr(4); return rest * Transform3D(HIP.basis.orthonormalized(), HIP.origin) * ((L.places[p] as Transform3D) * (L.base.hand as Transform3D).orthonormalized()).affine_inverse()
	if name.begins_with("chest:"): var p := name.substr(6); return rest * Transform3D(CHEST.basis.orthonormalized(), CHEST.origin) * ((L.places[p] as Transform3D) * (L.base.hand as Transform3D).orthonormalized()).affine_inverse()
	if name.begins_with("hipr:"): var p := name.substr(5); return rest * Transform3D(HIPR.basis.orthonormalized(), HIPR.origin) * ((R.places[p] as Transform3D) * (R.base.hand as Transform3D).orthonormalized()).affine_inverse()
	if props.has(name): return props[name]
	if n.has(name): return nodeframe(name)
	push_error("нет опоры " + name); return gx
func nodeframe(name: String) -> Transform3D: # где деталь относительно своего места в стволе
	var par: Node = n[name].get_parent(); var f := gx if not home.has(String(par.name)) or par == gun else nodeframe(String(par.name)); var hp := Transform3D() if par == gun else global_home(String(par.name)); var h: Transform3D = hp * home[name]; return f * hp * n[name].transform * h.affine_inverse() if not n[name].top_level else props.get(name, gx)
func global_home(name: String) -> Transform3D: var p: Node = n[name].get_parent(); return (global_home(String(p.name)) if home.has(String(p.name)) and p != gun else Transform3D()) * home[name]
func at(rig, k: Array, rest: Transform3D) -> Transform3D: # куда поставить кисть по ключу [t, опора, поза, сдвиг, пальцы, ход, дуга]
	return frame(k[1], rest) * X(k[3] if k.size() > 3 else [0, 0, 0]) * (rig.places[k[2]] as Transform3D) * (rig.base.hand as Transform3D)
func hand(rig, ks: Array, x: float, rest: Transform3D, idle: Array) -> void:
	var q: Array = track(ks, x, idle); var a := at(rig, q[0], rest).orthonormalized(); var b := at(rig, q[1], rest).orthonormalized(); var e := ease_(q[2], q[1][5] if q[1].size() > 5 else "s"); var bow := Vector3()
	if q[1].size() > 6: var w: Array = q[1][6]; bow = rest.basis * Vector3(w[0], w[2], -w[1]) / 1000. * sin(PI * e)
	var H := Transform3D(Basis(a.basis.get_rotation_quaternion().slerp(b.basis.get_rotation_quaternion(), e)), a.origin.lerp(b.origin, e) + bow); rig.over = ARM.blend(rig.pose(q[0][4] if q[0].size() > 4 and q[0][4] != "" else q[0][2]), rig.pose(q[1][4] if q[1].size() > 4 and q[1][4] != "" else q[1][2]), ease_(q[2], q[1][5] if q[1].size() > 5 else "s"))
	last[rig] = H * (rig.base.hand as Transform3D).orthonormalized().affine_inverse()
func update(rest: Transform3D, dt: float) -> void:
	clock += dt; dt *= speed; var t0 := t; t += dt; tkick += dt
	if not act.is_empty():
		for e in act.get("ev", []):
			if e[0] >= t0 and e[0] < t:
				match String(e[1]):
					"shot": tkick = 0.
					"eject": eject()
					_: events.append([snappedf(clock, .01), e[1]])
		if t >= act.len: # что осталось сдвинутым после действия
			for k in act.get("set", {}): held[k] = act.set[k]
			act = {}
	var a: Dictionary = act; var kp: Array = A.kick; var q := tkick; var kk := s(q / kp[3]) * exp(-maxf(q - kp[3], 0.) * kp[4])
	gx = rest * off(a.get("gun", []), t) * X([kp[5] * kk, -kp[1] * kk, kp[2] * kk, kp[0] * kk, kp[5] * .3 * kk, 0]) ; gun.transform = gx
	for m in n:
		if props.has(m) or m == String(gun.name): continue
		var o := X(held[m]) if held.has(m) else Transform3D()
		if a.get("nodes", {}).has(m): o = off(a.nodes[m], t)
		n[m].transform = Transform3D(o.basis * home[m].basis, home[m].origin + o.origin) if home.has(m) else n[m].transform
	for p in props:
		var ks: Array = a.get("props", {}).get(p, []); var T := gx * (X(held[p]) if held.has(p) else Transform3D())
		if not ks.is_empty():
			var z: Array = track(ks, t, ks[0]); var fa: String = z[0][1]
			if fa == "fall":
				if not falls.has(p): falls[p] = [t, props[p], A.fallv.get(p, [0, 0, -.3])]
				var f: Array = falls[p]; var d: float = t - f[0]; var F: Transform3D = f[1]; T = Transform3D(F.basis * Basis(Vector3.RIGHT, -d * 1.6), F.origin + F.basis * Vector3(f[2][0], f[2][2], -f[2][1]) * d + Vector3(0, -4.9 * d * d, 0))
			else:
				falls.erase(p); var c := frame(fa, rest) * X(z[0][2]); var b := frame(z[1][1], rest) * X(z[1][2]) if z[1][1] != "fall" else c; var e := ease_(z[2], z[1][3] if z[1].size() > 3 else "s"); T = c.interpolate_with(b, e)
		else: falls.erase(p)
		props[p] = T
	for v in a.get("vis", {}): var z: Array = track(a.vis[v], t, [0, 1]); if n.has(v): n[v].visible = z[0][1] > 0 if z[2] < 1. else z[1][1] > 0
	for p in props: if n.has(p): n[p].global_transform = gun.get_parent().global_transform * props[p] * global_home(p)
	hand(R, a.get("R", []), t, rest, A.idleR); hand(L, a.get("L", []), t, rest, A.idleL)
	if a.is_empty() and finger != 0.: # игра сама ведёт палец на спуске
		var p0: String = A.idleR[2]; var q0: Dictionary = R.pose(p0)
		if finger > 0. and R.poses.has(p0 + ":index2"): R.over = ARM.blend(q0, R.pose(p0 + ":index2"), finger, "index")
		elif finger < 0. and R.poses.has("R_ready"): R.over = ARM.blend(q0, R.pose("R_ready"), 1., "index")
	var g: Vector3 = gx.origin - rest.origin; R.body = g * Vector3(.3, .3, .5) + rest.origin * 0.; L.body = g * .3
	L.hint = CHEST_ELBOW.lerp(ELBOW, clampf((rest * CHEST).origin.distance_to(((last[L] as Transform3D) * (L.base.hand as Transform3D)).origin) / .22, 0., 1.)) # у груди локоть опущен
	L.update((last[L] as Transform3D).orthonormalized(), 0., dt); R.update((last[R] as Transform3D).orthonormalized(), 0., dt)
	for c in pool:
		if c.t > 1.2: c.n.visible = false; continue
		c.t += dt; c.v += Vector3(0, -9.8, 0) * dt; c.p += c.v * dt; c.n.visible = true; c.n.global_transform = gun.get_parent().global_transform * Transform3D(c.b * Basis(Vector3(.3, 1, .2).normalized(), c.t * 25.), c.p)
func eject() -> void:
	if pool.is_empty(): return
	var c: Dictionary = pool[ci % pool.size()]; ci += 1; var e: Array = A.eject; c.t = 0.; c.b = gx.basis.orthonormalized(); c.p = gx * (Vector3(e[0], e[2], -e[1]) / 1000.); c.v = gx.basis * Vector3(e[3], e[5], -e[4]); 

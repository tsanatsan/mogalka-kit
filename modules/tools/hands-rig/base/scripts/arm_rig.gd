class_name ArmRig extends RefCounted
## Рука от первого лица в Godot 4. Кисть жёстко держится за предмет, плечо плавает вместе с телом, локоть решается.
## Модель: hand.glb из build_rig.py (предмет в начале координат модели). Каждый кадр: update(предмет, плечо, нажатие, dt).
var sk: Skeleton3D; var ids := {}; var rest := {}; var base := {}; var keys: Array[Dictionary] = []; var l1 := 0.; var l2 := 0.; var hint := Vector3(); var sh0 := Vector3()
var body := Vector3(); var bvel := Vector3(); var give := 0. ## body: сдвиг плеч; give: доворот кисти на ручке, рад
var axis := Vector3.ZERO; var pivot := Vector3() ## ось круглой ручки в осях предмета; ноль = кисть на предмете не проворачивается
var swing := 0. ## локоть сам уходит в сторону, чтобы запястье меньше гнулось, рад; 0 = поза хвата
var elbow_free := .7 ## насколько ему можно; 0 = локоть только по подсказке
var lift := 0. ## привстать ладонью на ручке, рад: большой тянется к кнопке; ставит игра
var easy := .30 ## излом запястья, который локоть терпит; не меньше, чем в самой позе хвата: в покое локоть стоит как задано
const GIVE := .10 ## больше 6 градусов кисть по ручке не крутить
var poses := {} ## позы пальцев из pose_lib.py: имя -> кость -> {q, o}, уже в осях этой руки
var seats := {} ## места костяшек в хвате (ладонь лодочкой)
var places := {} ## где стоит кисть в этой позе относительно предмета: сдвиг от позы хвата; предмет * places[имя] отдавать в update()
var over := {} ## чем заменить пальцы в этом кадре (blend/pose); пусто = обычные фазы нажатия
var facet := true ## вид перчатки: true гранёная, как предплечье; false гладкая. На ходу: style(model, false)
func style(model: Node3D, low: bool) -> void: # обе перчатки лежат в одном hand.glb, видна одна
	facet = low; var has: bool = model.find_children("FacetGlove*", "MeshInstance3D", true, false).size() > 0
	for x in model.find_children("*", "MeshInstance3D", true, false): if String(x.name).trim_prefix("Facet").begins_with("Glove") or String(x.name).trim_prefix("Facet").begins_with("Strap"): 
		x.visible = String(x.name).begins_with("Facet") == (low and has)
		if String(x.name).begins_with("Facet"): # тон граней лежит в цвете вершин, Godot включает его не у всех материалов
			for i in x.mesh.get_surface_count():
				var q = x.get_active_material(i)
				if q is BaseMaterial3D: q = q.duplicate(); q.vertex_color_use_as_albedo = true; q.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT; q.rim_enabled = false; x.set_surface_override_material(i, q) # мультяшный свет ступенькой: на светлой стороне грани сливаются
func setup(model: Node3D) -> void: # model уже в дереве
	sk = model.find_children("*", "Skeleton3D", true, false)[0]; var ap: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]; var nm: String = ap.get_animation_list()[0]; var len_ := ap.get_animation(nm).length
	for x in model.find_children("*", "MeshInstance3D", true, false): # мякоть ладони прижата к предмету; Godot при загрузке сам её не включает
		var k: int = x.find_blend_shape_by_name("press"); if k >= 0: x.set_blend_shape_value(k, 1.)
	style(model, facet)
	for i in sk.get_bone_count(): ids[sk.get_bone_name(i)] = i
	for b in ids: rest[b] = sk.get_bone_global_rest(ids[b])
	var cnt := maxi(1, roundi(len_ * 24. / 10.) + 1); ap.play(nm)
	for k in cnt:
		ap.seek(minf(k * 10. / 24., len_), true); var q := {}
		for b in ids: if b.right(1).is_valid_int(): q[b] = sk.get_bone_pose_rotation(ids[b])
		keys.append(q)
		if k == 0:
			for b in ids: if b.right(1) == "0": seats[b] = sk.get_bone_pose_position(ids[b])
		if k == 0: for b in ["upper", "fore", "hand", "strap"]: if ids.has(b): base[b] = sk.get_bone_global_pose(ids[b])
	ap.stop(); ap.active = false; sh0 = base.upper.origin; l1 = base.upper.origin.distance_to(base.fore.origin); l2 = base.fore.origin.distance_to(base.hand.origin); hint = base.fore.origin - sh0; easy = maxf(.30, (base.hand.origin - base.fore.origin).normalized().angle_to(base.hand.basis.y.normalized()) + .02)
func load_poses(lib: Dictionary, hm: Array) -> void: # lib: файл pose_lib.py; hm: "HM" из pose.json этой руки. Поза считалась в осях кисти, поэтому подходит любой руке
	var v := func(x: Array) -> Vector3: return Vector3(x[0], x[2], -x[1])
	var C := Basis(v.call(hm[0]), v.call(hm[1]), v.call(hm[2])) # столбцы: T, F, D в осях Godot
	for n in lib:
		var o := {}; var g := {}
		for b in lib[n]:
			if b == "_hand": var hh: Array = lib[n][b].HM; var C1 := Basis(v.call(hh[0]), v.call(hh[1]), v.call(hh[2])); places[n] = Transform3D(C1 * C.transposed(), Vector3()) * Transform3D(Basis(), -rest.hand.origin); places[n].origin += v.call(lib[n][b].W); continue
			var m: Array = lib[n][b].M; var M := Basis(Vector3(m[0][0], m[1][0], m[2][0]), Vector3(m[0][1], m[1][1], m[2][1]), Vector3(m[0][2], m[1][2], m[2][2])); g[b] = (C * M * C.transposed()) * rest[b].basis.orthonormalized()
		for b in g:
			var par: Transform3D = rest.hand; var pb: Basis = rest.hand.basis.orthonormalized() if b.right(1) == "0" else g[b.left(-1) + str(int(b.right(1)) - 1)]
			o[b] = {"q": (pb.transposed() * g[b]).orthonormalized().get_rotation_quaternion()}
			if b.right(1) == "0": var p: Array = lib[n][b].p; o[b].o = par.affine_inverse() * (rest.hand.origin + C * Vector3(p[0], p[1], p[2]))
		poses[n] = o
func pose(n: String) -> Dictionary: # своя поза хвата этой руки ("grip", "grip:1" = фаза нажатия) или из библиотеки
	if poses.has(n): return poses[n]
	var k := int(n.get_slice(":", 1)) if ":" in n else 0; var o := {}
	for b in keys[k]:
		o[b] = {"q": keys[k][b]}
		if String(b).right(1) == "0": o[b].o = seats[b]
	poses[n] = o; return o
static func blend(a: Dictionary, b: Dictionary, t: float, only := "") -> Dictionary: # only: сменить один палец ("thumb", "index"), остальные как в a
	var o := {}
	for x in a:
		if only != "" and not String(x).begins_with(only): o[x] = a[x]; continue
		o[x] = {"q": (a[x].q as Quaternion).slerp(b[x].q, clampf(t, 0., 1.))}
		if a[x].has("o") and b[x].has("o"): o[x].o = (a[x].o as Vector3).lerp(b[x].o, clampf(t, 0., 1.))
	return o
func sway(target: Vector3, dt: float, lo := Vector3(-.13, -.12, -.09), hi := Vector3(.05, .085, .09)) -> Vector3: # мягкая пружина плеч: торможение, поворот, отдача, ходьба
	bvel += ((target - body) * 150. - bvel * 17.) * minf(dt, .033); body = (body + bvel * minf(dt, .033)).clamp(lo, hi); return body
static func two_bone(a: Vector3, c: Vector3, la: float, lb: float, pole_at: Vector3) -> Vector3:
	var d := c - a; var l := clampf(d.length(), absf(la - lb) + .001, la + lb - .0006); d = d.normalized(); var x := (la * la - lb * lb + l * l) / (2. * l); var p := pole_at - a; p -= d * p.dot(d); return a + d * x + p.normalized() * sqrt(maxf(la * la - x * x, 0.))
func aim(b: String, from: Vector3, to: Vector3, old: Vector3) -> void: # доворот от позы хвата, а не поза с нуля: скрутка предплечья остаётся своей
	sk.set_bone_global_pose(ids[b], Transform3D(Basis(Quaternion(old.normalized(), (to - from).normalized())) * base[b].basis.orthonormalized(), from))
func follow(b: String, at: Vector3, dir: Vector3, by: String, by_dir: Vector3) -> void: # кость идёт за соседней без скрутки между ними: только сгиб. Иначе кожа в локте закручивается, как фантик
	var D: Basis = sk.get_bone_global_pose(ids[by]).basis.orthonormalized() * (rest[by] as Transform3D).basis.orthonormalized().inverse(); sk.set_bone_global_pose(ids[b], Transform3D(Basis(Quaternion(by_dir.normalized(), dir.normalized())) * D * (rest[b] as Transform3D).basis.orthonormalized(), at))
func bend_at(s: Vector3, w: Vector3, y: Vector3, g: float) -> float: # излом запястья, если повернуть локоть вокруг линии плечо-кисть на g
	var e := two_bone(s, w, l1, l2, s + hint.rotated((w - s).normalized(), g)); return maxf((w - e).normalized().angle_to(y) - easy, 0.) + .22 * absf(g)
func update(object: Transform3D, press := 0., dt := 1. / 60.) -> void: # object: где предмет в осях скелета (единица = как в модели); плечо = своё место + body
	var s := sh0 + body; var w := Vector3(); var h := Transform3D(); var e := Vector3()
	for pass_ in 2:
		h = object * (Transform3D(Basis(), pivot) * Transform3D(Basis(axis, give - lift), Vector3()) * Transform3D(Basis(), -pivot) if axis != Vector3.ZERO else Transform3D()) * base.hand; w = h.origin
		var far := (w - s).length() - (l1 + l2) * .985
		if far > 0.: s += (w - s).normalized() * far # не дотягивается: едет плечо, кости не растягиваются
		if pass_ == 0 and elbow_free > 0.:
			var y := h.basis.y.normalized(); var b0 := bend_at(s, w, y, 0.); var best := 0.; var bv := b0
			for i in range(-6, 7): var g := elbow_free * i / 6.; var v := bend_at(s, w, y, g); if v < bv - .0001: bv = v; best = g
			swing = lerpf(swing, best, 1. - exp(-dt * 9.)) # плавно, без щелчков
		e = two_bone(s, w, l1, l2, s + hint.rotated((w - s).normalized(), swing))
		if pass_ == 0 and axis != Vector3.ZERO: # часть излома запястья снимает проворот на ручке
			var ax := (object.basis * axis).normalized(); var f0: Vector3 = object.basis * (base.fore.origin - base.hand.origin); var f1 := e - w; f0 -= ax * f0.dot(ax); f1 -= ax * f1.dot(ax); give = lerpf(give, clampf(f0.signed_angle_to(f1, ax) * .42, -GIVE, GIVE), 1. - exp(-dt * 17.))
	aim("fore", e, w, base.hand.origin - base.fore.origin); follow("upper", s, e - s, "fore", w - e); aim("fore", e, w, base.hand.origin - base.fore.origin); sk.set_bone_global_pose(ids.hand, h)
	if ids.has("strap"): # ремешок жёсткий: поворачивается на половину сгиба запястья
		var qf: Quaternion = (sk.get_bone_global_pose(ids.fore).basis.orthonormalized() * base.fore.basis.orthonormalized().inverse()).get_rotation_quaternion(); var qh: Quaternion = (h.basis.orthonormalized() * base.hand.basis.orthonormalized().inverse()).get_rotation_quaternion(); sk.set_bone_global_pose(ids.strap, Transform3D(Basis(qf.slerp(qh, .5)) * base.strap.basis.orthonormalized(), w))
	if not over.is_empty():
		for b in over:
			sk.set_bone_pose_rotation(ids[b], over[b].q)
			if over[b].has("o"): sk.set_bone_pose_position(ids[b], over[b].o)
		return
	var u := clampf(press, 0., 1.) * (keys.size() - 1); var i := mini(int(u), maxi(keys.size() - 2, 0)); var j := mini(i + 1, keys.size() - 1)
	for b in keys[0]: sk.set_bone_pose_rotation(ids[b], keys[i][b].slerp(keys[j][b], u - i)) # пальцы: только повороты, длина фаланг не меняется
func wrist_deg() -> float: return rad_to_deg(sk.get_bone_global_pose(ids.fore).basis.y.angle_to(sk.get_bone_global_pose(ids.hand).basis.y))

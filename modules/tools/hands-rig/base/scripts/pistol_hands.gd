class_name PistolHands extends RefCounted
## Две руки и пистолет компоновки 1911: предохранитель большим, выстрелы, затворная задержка, перезарядка.
## Каждый кадр: update(где пистолет в покое, dt). Действия: safety(bool), fire(), reload(), rack() (дёрнуть затвор). Правая сидит на пистолете, левая: на пистолете, на магазине или в полёте.
const ARM := preload("arm_rig.gd")
var L: ARM; var R: ARM; var gun: Node3D; var n := {}; var home := {}; var events := []; var clock := 0.
const LOCK := .046; const FULL := .052; const PULL := .0032; const TILT := deg_to_rad(18.) ## затвор на задержке, полный ход; спуск; наклон рукояти
var WORK := Transform3D(Basis.from_euler(Vector3(deg_to_rad(20.), deg_to_rad(9.), deg_to_rad(-24.))), Vector3(.015, .035, .075)) ## рабочее место: ближе к груди, дуло выше, шахта к левой руке
var BELT := Transform3D(Basis.from_euler(Vector3(deg_to_rad(-29.), deg_to_rad(-15.), deg_to_rad(-94.))), Vector3(-.13, -.368, .081)) ## подсумок на поясе слева
## времена перезарядки, с: где чьё начало и конец
var T := {"idx": [.00, .10], "work": [.02, .26], "lgo": [.03, .13], "belt": [.13, .50], "thumb": [.10, .23], "press": [.24, .28], "back": [.34, .47], "take": [.50, .60], "come": [.60, .95], "align": [.95, 1.04], "in": [1.04, 1.22], "off": [1.28, 1.36]}
var K := {"go": [.0, .31], "grab": [.25, .34], "pull": [.35, .50], "let": .52, "away": [.52, .62], "home": [.60, .92], "gun": [.02, .30], "ready": [.54, .86], "trig": [.80, .92]} ## рывок затвора: подвести руку, обхватить, потянуть, отпустить, вернуться
var RACK := Transform3D(Basis.from_euler(Vector3(deg_to_rad(10.), deg_to_rad(34.), deg_to_rad(5.))), Vector3(.032, -.003, .048)) ## где пистолет, когда дёргаем затвор
var rounds := 3; var safe := true; var thumb := 0.; var tsafe := -1.; var tfire := 9.; var trel := -1.; var locked := false; var pull := 0.; var slide := 0.; var trigger_on := 0.; var want_trigger := false; var tslam := 9.; var gx := Transform3D(); var fall := {}; var case_ := {}; var seat := 9.; var trk := -1.; var from_ := Transform3D(); var fromp := {}; var slam_from := LOCK; var held := 0.; var after := false
static func s(t: float, a: float, b: float) -> float: var x := clampf((t - a) / maxf(b - a, .0001), 0., 1.); return x * x * (3. - 2. * x)
func k(name: String) -> float: return s(trel, T[name][0], T[name][1])
var GONE := 14.; var GONEY := 12. ## поворот кисти, когда она срывается с затвора: иначе запястье заламывается
var BOW := Vector3(-.045, .0, .02) ## дуга левой руки от донца к затвору: в обход правой
var NEAR := Transform3D(Basis(Vector3.UP, deg_to_rad(12.)), Vector3(-.050, -.010, .012)) ## откуда левая садится обратно на рукоять: сбоку и чуть спереди, чтобы не задеть правый большой
const ELBOW := Vector3(-.105, -.065, -.285) ## левый локоть от плеча: в сторону и чуть ниже кисти, иначе запястье в хвате ломается
const CHEST_ELBOW := Vector3(-.10, -.28, -.06)
const BACK := Vector3(0, 0, .05) ## левое плечо назад: рука прямее, запястье меньше гнётся
func setup(l: ARM, r: ARM, model: Node3D, lib: Dictionary, hml: Array, hmr: Array) -> void:
	L = l; R = r; gun = model; L.load_poses(lib, hml); L.hint = ELBOW; L.sh0 += BACK; R.load_poses(lib, hmr)
	for x in ["slide", "trigger", "hammer", "safety", "slidestop", "button", "mag", "round", "case"]: n[x] = model.find_child(x, true, false); home[x] = n[x].transform
	n.round.reparent(n.mag); n.old = n.mag.duplicate(); model.add_child(n.old); n.old.visible = false; n.old.top_level = true; n["case"].top_level = true; n["case"].visible = false; n.mag.top_level = true
func log_(w: String) -> void: events.append([snappedf(clock, .001), w])
var up_ := 0.; var pend := -1. ## с одной руки: левая сперва поднимается от груди, потом берёт затвор
var one := false ## стрельба с одной руки: левая ждёт у груди и приходит только на перезарядку и затвор. Включать до первого update()
const CHEST := Transform3D(Basis(Vector3(-0.758, 0.651, 0.030), Vector3(0.517, 0.628, -0.582), Vector3(-0.397, -0.426, -0.813)), Vector3(-0.190, -0.120, 0.370))
const REACH := Transform3D(Basis(), Vector3(.008, .012, -.045)) ## рука вытянута дальше
func one_hand() -> void: one = true; R.sh0 += Vector3(-.01, 0, -.05)
func safety(on: bool) -> void: safe = on; tsafe = 0.; want_trigger = not on; log_("предохранитель " + ("включён" if on else "снят"))
func fire() -> bool:
	if safe or locked or trel >= 0. or trk >= 0. or rounds <= 0: return false
	rounds -= 1; tfire = 0.; log_("выстрел"); return true
func reload() -> void: if trel < 0.: trel = 0.; want_trigger = false; log_("перезарядка")
func rack() -> bool: # дёрнуть затвор: с задержки или с закрытого
	if trk >= 0. or trel >= 0. or safe: return false
	if one and up_ < .99: pend = 0.; want_trigger = false; return true
	start_rack(); want_trigger = false; return true
func start_rack() -> void: trk = 0.; held = slide; from_ = gx.affine_inverse() * lastl; fromp = lastp; log_("рука идёт к затвору")
var lastl := Transform3D(); var lastp := {}
func q(name: String) -> float: return s(trk, K[name][0], K[name][1])
func hand(rig: ARM, obj: Transform3D) -> Transform3D: return obj * rig.base.hand
func mix(rig: ARM, a: Transform3D, b: Transform3D, t: float, bow := Vector3()) -> Transform3D: # между двумя местами кисти: ведём саму кисть, а не начало предмета
	var A := hand(rig, a).orthonormalized(); var B := hand(rig, b).orthonormalized(); var H := Transform3D(Basis(A.basis.get_rotation_quaternion().slerp(B.basis.get_rotation_quaternion(), t)), A.origin.lerp(B.origin, t) + bow * sin(PI * t)); return H * (rig.base.hand as Transform3D).orthonormalized().affine_inverse()
func update(rest: Transform3D, dt: float) -> void:
	var chest := rest * CHEST.orthonormalized() * (L.base.hand as Transform3D).orthonormalized().affine_inverse(); if one: rest = rest * REACH
	clock += dt
	if pend >= 0.:
		pend += dt
		if pend >= .30: pend = -1.; start_rack()
	up_ = move_toward(up_, 1. if trk >= 0. or pend >= 0. else 0., dt / .28)
	if tsafe >= 0.: tsafe += dt
	tfire += dt; tslam += dt; seat += dt
	if trel >= 0.: trel += dt
	if trk >= 0.: trk += dt
	# выстрел: спуск, курок, затвор, гильза
	var press := 0.; var slide_to := LOCK if locked else 0.
	if tfire < 1.:
		press = s(tfire, 0., .045) * (1. - s(tfire, .12, .20)); var q := tfire - .045
		if q >= 0.:
			var last := rounds == 0; slide_to = FULL * s(q, 0., .030) if q < .035 else lerpf(FULL, LOCK if last else 0., s(q, .035, .055 if last else .085))
			if q - dt < 0.: case_ = {"p": gx * Vector3(.012, .073, -.014), "v": gx.basis * Vector3(1.5, 1.5, .55), "a": 0.}; log_("затвор пошёл")
			if last and q >= .055 and not locked: locked = true; log_("затвор встал на задержку")
	if tslam < .2: slide_to = slam_from * (1. - pow(clampf(tslam / .035, 0., 1.), 2.))
	var tug := 0.
	if trk >= 0. and trk < K["let"]:
		tug = pow(clampf((trk - K.pull[0]) / (K.pull[1] - K.pull[0]), 0., 1.), .8); slide_to = lerpf(held, FULL, tug)
	elif trk >= K["let"] and trk - dt < K["let"]: tslam = 0.; slam_from = FULL; slide_to = FULL; locked = false; log_("затвор отпущен"); if after: rounds = 7
	slide = slide_to
	# пистолет: покой, рабочее место, отдача, толчки от досыла и затвора
	var kick := 0.; var qk := tfire - .045
	if qk > 0.: kick = s(qk, 0., .045) * exp(-maxf(qk - .045, 0.) * (9. if one else 11.)) * (1.4 if one else 1.)
	var w := 0.
	if trel >= 0.: w = k("work")
	var bump := exp(-seat * 16.) * sin(minf(seat * 40., PI)) ; var slam := exp(-tslam * 18.) * sin(minf(tslam * 45., PI))
	var add := Transform3D(Basis.from_euler(Vector3(deg_to_rad(10.) * kick + deg_to_rad(4.) * bump - deg_to_rad(2.5) * slam, deg_to_rad(-1.5) * kick, 0)), Vector3(0, .010 * kick + .014 * bump, .026 * kick - .005 * slam))
	var wr := 0.
	if trk >= 0.: wr = q("gun") * (1. - q("ready")); if after: w = 1. if q("gun") < 1. else 0.
	add = Transform3D(Basis(Vector3.RIGHT, deg_to_rad(3.) * tug), Vector3(0, .004 * tug, -.012 * tug)) * add # правая толкает пистолет навстречу рывку
	gx = rest * Transform3D.IDENTITY.interpolate_with(WORK, w).interpolate_with(RACK, wr) * add; gun.transform = gx
	# правая
	trigger_on = move_toward(trigger_on, 1. if want_trigger else 0., dt / .10); var st := s(trigger_on, 0., 1.)
	var pr := ARM.blend(ARM.blend(R.pose("R_ready"), R.pose("R_via"), s(st, 0., .5), "index"), R.pose("grip"), s(st, .5, 1.), "index") # выпрямленный палец обходит скобу сбоку
	if press > 0.: pr = ARM.blend(R.pose("grip"), R.pose("grip:2"), press)
	var sf := s(tsafe, .12, .20) if tsafe >= 0. else 1.; var off := (1. - sf) if safe else sf; if tsafe < 0.: off = 0. if safe else 1.
	var hover := 1. if safe else 0. # на предохранителе большой приподнят над рычагом: ложится, сдвигает, остаётся лежать
	if tsafe >= 0.: hover = s(tsafe, .20, .34) if safe else 1. - s(tsafe, 0., .10)
	pr = ARM.blend(pr, ARM.blend(ARM.blend(R.pose("R_on"), R.pose("R_off"), off), R.pose("R_hover"), hover), 1., "thumb"); n.safety.rotation.x = home.safety.basis.get_euler().x + deg_to_rad(-13.) * off
	if one: pr = ARM.blend(pr, R.pose("R1"), (1. - s(tsafe, 0., .10) if safe else s(tsafe, .24, .42)) if tsafe >= 0. else (0. if safe else 1.), "thumb") # большой прижат вниз на щёчку
	var or_ := gx; var btn := 0.
	if trel >= 0.:
		var b := k("thumb") * (1. - k("back")); btn = k("press") * (1. - s(trel, T.back[0], T.back[0] + .04))
		if b > 0.: pr = ARM.blend(pr, ARM.blend(R.pose("R_btn"), R.pose("R_btn2"), btn), b); or_ = gx * mix(R, Transform3D(), R.places.R_btn, b)
	R.over = pr
	n.button.position = home.button.origin + Vector3(.0022 * btn, 0, 0); n.trigger.position = home.trigger.origin + Vector3(0, 0, PULL * press)
	# левая и магазины
	var up := Vector3(0, cos(TILT), -sin(TILT)); var seated: Transform3D = Transform3D(); var lg: Transform3D = mix(L, chest, gx * NEAR, s(up_, 0., 1.), Vector3(-.03, 0, 0)) if one else gx * L.places.get("L0", Transform3D()); var homep: Dictionary = ARM.blend(L.pose("relax"), L.pose("open"), up_) if one else L.pose("L0"); var ol := lg; var pl := homep; var mag := gx; var stop := 1. if locked or slide > LOCK - .002 else 0.
	if trel >= 0.:
		if trel >= T.press[1] and fall.is_empty() and trel < T.come[0]: fall = {"d": 0., "v": .25}; n.old.visible = true; n.old.get_child(0).visible = false; log_("магазин выпал")
		var wait := gx * Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-7.)) * Basis(Vector3.FORWARD, deg_to_rad(5.)), -up * .172 + Vector3(-.012, 0, .012)); var under := gx * Transform3D(Basis(), -up * .122); var belt := rest * BELT
		var ins := pow(clampf((trel - T["in"][0]) / (T["in"][1] - T["in"][0]), 0., 1.), 1.35); var left := .122 * (1. - ins)
		mag = mix(L, belt, wait, k("come"), Vector3(-.02, -.015, .02)); mag = mag if trel < T.align[0] else wait.interpolate_with(under, k("align")); if trel >= T["in"][0]: mag = gx * Transform3D(Basis(), -up * left)
		if trel >= T["in"][1] and trel - dt < T["in"][1]: seat = 0.; log_("магазин дослан")
		if trel < T.belt[1]: # отпустила, ушла к поясу
			var g0 := lg; var away: Transform3D = gx * Transform3D(Basis(Vector3.UP, deg_to_rad(10.)), Vector3(-.055, -.030, .012)) * L.places.get("L0", Transform3D()); if one: away = lg
			ol = mix(L, g0, away, k("lgo")); if trel > T.belt[0]: ol = mix(L, away, belt * L.places.L_mag, k("belt"), Vector3(-.03, 0, 0))
			pl = ARM.blend(ARM.blend(homep, L.pose("open"), k("lgo")), L.pose("L_mag"), s(trel, .36, T.belt[1]))
		else:
			var peel := 1. - s(left, .082, .119) # пальцы раскрываются раньше, чем дойдут до рукояти
			var hold: Transform3D = mag * mix(L, L.places.L_mag, L.places.L_push, peel); pl = ARM.blend(L.pose("L_mag"), L.pose("L_push"), peel); ol = hold
			if trel > T.off[0]:
				var low: Transform3D = gx * Transform3D(Basis(), -up * .020 + Vector3(-.050, 0, .0)) * L.places.L_push; ol = mix(L, hold, low, k("off")); pl = L.pose("L_push")
		if trel >= T.off[1]: trel = -1.; fall = {}; n.old.visible = false; lastl = ol; lastp = pl; after = true; start_rack()
	if trk >= 0.:
		var on: Transform3D = gx * Transform3D(Basis(), Vector3(0, 0, slide if trk < K["let"] else FULL)) * L.places.L_rack; var above: Transform3D = gx * Transform3D(Basis(Vector3.BACK, deg_to_rad(10.)), Vector3(-.022, .036, slide)) * L.places.L_rack
		stop = stop * (1. - s(tug, .2, .6)) if locked else 0.
		var from_now: Transform3D = gx * from_; var go: float = q("go")
		if not after: from_now = mix(L, from_now, gx * Transform3D(Basis(Vector3.UP, deg_to_rad(10.)), Vector3(-.060, -.022, .012)), s(trk, .02, .13)); go = s(trk, .09, K.go[1]) # со стрелкового хвата: сперва раскрыть пальцы и отойти вбок
		ol = mix(L, from_now, above, go, BOW); pl = ARM.blend(ARM.blend(fromp, L.pose("open"), s(trk, 0., .12)), L.pose("L_rack"), q("grab"))
		if q("grab") > 0.: ol = mix(L, ol, on, q("grab"))
		if trk >= K["let"]:
			var gone: Transform3D = gx * Transform3D(Basis(Vector3.BACK, deg_to_rad(GONE)) * Basis(Vector3.UP, deg_to_rad(GONEY)), Vector3(-.030, .034, FULL + .035)) * L.places.L_rack; var near: Transform3D = gx * NEAR
			ol = mix(L, on, gone, q("away")); pl = ARM.blend(L.pose("L_rack"), L.pose("open"), s(trk, K["let"] - .01, K["let"] + .05) * (1. - .4 * s(trk, K["let"] + .06, K["let"] + .13)))
			var h1 := s(trk, K.home[0], lerpf(K.home[0], K.home[1], .72)); var h2 := s(trk, lerpf(K.home[0], K.home[1], .60), K.home[1])
			if h1 > 0.: ol = mix(L, ol, mix(L, near, lg, h2), h1, Vector3(-.05, 0, 0)); pl = ARM.blend(ARM.blend(L.pose("L_rack"), L.pose("open"), 1. - .4 * s(trk, K["let"] + .06, K["let"] + .13) * (1. - s(h1, .2, .7))), homep, h2)
			if trk >= K.trig[0]: want_trigger = true
			if trk >= K.home[1]: trk = -1.; after = false; log_("готов")
	lastl = ol; lastp = pl; L.over = pl; n.mag.global_transform = gun.get_parent().global_transform * mag; n.mag.visible = trel < 0. or trel > T.belt[1]; n.mag.get_child(0).visible = trel >= 0. or rounds > 0
	if trel >= 0. and trel <= T.press[1]: n.mag.visible = true; mag = gx; n.mag.global_transform = gun.get_parent().global_transform * mag
	n.slide.position = home.slide.origin + Vector3(0, 0, slide); n.hammer.rotation.x = .8 if not (tfire > .045 and tfire < .062) else .1; n.slidestop.rotation.x = deg_to_rad(-7.) * stop
	if not fall.is_empty(): # сначала скользит по шахте, потом летит сам
		fall.v += 9.8 * dt * (1. if fall.d > .115 else .9); fall.d += fall.v * dt
		if fall.d < .115: fall.x = gx * Transform3D(Basis(), -up * fall.d); fall.dir = -(gx.basis * up) * fall.v; fall.r = 0.
		else: fall.dir += Vector3(0, -9.8, 0) * dt; fall.r += dt * 2.5; fall.x = Transform3D((fall.x as Transform3D).basis.rotated(gx.basis.x.normalized(), -dt * 2.5), fall.x.origin + fall.dir * dt)
		n.old.global_transform = gun.get_parent().global_transform * (fall.x as Transform3D)
	if not case_.is_empty():
		case_.v += Vector3(0, -9.8, 0) * dt; case_.p += case_.v * dt; case_.a += dt * 25.; n["case"].visible = case_.a < 12.; n["case"].global_transform = gun.get_parent().global_transform * Transform3D(Basis(Vector3(.3, 1, .2).normalized(), case_.a), case_.p)
	R.body = (gx.origin - rest.origin) * Vector3(.3, .3, .5); L.body = (gx.origin - rest.origin) * .3
	L.hint = CHEST_ELBOW.lerp(ELBOW, clampf((chest * (L.base.hand as Transform3D)).origin.distance_to((ol * (L.base.hand as Transform3D)).origin) / .22, 0., 1.)) # у груди локоть опущен
	ol = ol.orthonormalized(); L.update(ol, 0., dt); R.update(or_.orthonormalized(), 0., dt)

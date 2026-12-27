class_name WheelHands extends RefCounted
## Две руки на автомобильном руле: крути руль на любой угол, руки сами перехватывают (рука над рукой) и сами возвращаются на «9 и 3».
## Каждый кадр: hands.update(угол_руля_рад, dt). Плюс = по часовой с места водителя. Техника по рисунку NZTA (hand-over-hand).
## u руки: градусы от своего места («9» у левой, «3» у правой), плюс = вверх. Взявшаяся рука по ободу не скользит: u меняется ровно с рулём.
var rigs: Array = [] ## [левая, правая] ArmRig
var nrm := Vector3(0, sin(deg_to_rad(25.)), cos(deg_to_rad(25.))) ## из руля к водителю
var up := Vector3(0, cos(deg_to_rad(25.)), -sin(deg_to_rad(25.))) ## к «12»
var R := .185; var spokes: Array = [-32., 212.] ## спицы: градусы от «9» вверх, руль прямо
const CLEAR := Vector2(-30, 34) ## где спица мешает руке: ниже и выше неё, градусы
var PULL := 100. ## сюда берётся рука, которая будет тянуть вниз
var PUSH := -6. ## сюда берётся рука, которая будет толкать вверх
var DOWN := -46. ## тянувшая отпускает здесь
var TOP := 112. ## толкавшая отпускает не раньше
var MEET := 142. ## где должна быть толкающая рука, когда вторая берётся поверх неё
var APART := Vector2(118, 228) ## сумма u двух рук: меньше первого стоят рядом, больше второго руки скрещены; между ними кисти сядут друг на друга
var HARD := 156. ## дальше запястье не терпит: другая рука торопится
var FLY := .32 ## перенос руки, с
var OVER := .10 ## рука, идущая поверх другой: подъём над ободом, м
var UNDER := .02 ## рука, уходящая из-под другой: лёгкий отрыв от обода
var BACK := .24 ## и отход назад вдоль своего предплечья, м: так оно не заденет чужое
var BIN := .20 ## за какую долю пути отходит
var BOUT := .40 ## и за какую возвращается к ободу
var HOLD := .62 ## на этой доле пути верхняя рука ждёт над рулём, пока нижняя не уйдёт за CROSS
var CROSS := 152. ## верхняя рука садится, только когда нижняя ушла сюда
var GO := .3 ## когда сходит с места
var WIDE := .15 ## за какую долю пути рука сходит с обода и пальцы раскрываются
var LATE := .0
var NEAR := .075 ## подъём над ободом при коротком переносе, м
var CURL := .7 ## насколько пальцы расслаблены в дальнем полёте; в коротком остаются раскрытыми
var STILL := .9 ## рад/с: руль почти встал, рука летит сразу домой, без лишней посадки
var OPEN := .08
var AEND := .88 ## к этой доле полёта локоть уже на месте
var AIR := 30. ## в полёте верхний локоть ниже на столько градусов, к посадке возвращается
var HIGH := 8. ## локоть руки, берущейся поверх: почти вбок, градусы (карта cross_map.gd: выше не нужно)
var LOW := -85. ## локоть нижней руки у «12» свободно висит вниз: только так предплечья расходятся
var HANG := .5 ## то же для руки, уходящей из-под другой: кисть просто висит, иначе запястье сложится
var HIN := .06 ## с какой доли пути
var LOOSE := .45 ## насколько кисть в воздухе висит по предплечью
var SIDE := .08 ## верхняя рука опускается на обод сверху-снаружи, м
var OUT := .045 ## выход с обода наружу, м
var SITZ := .08 ## насколько плечи выше, чем в расчёте хвата, м: верх руля у водителя чуть ниже плеча
var SITY := .02 ## и дальше от руля
var REACH := .94 ## рука у верха руля почти прямая: такая доля полной длины. Плечо для этого отходит назад, локоть вверх не идёт (слова владельца)
var NEARER := .05 ## нижняя рука у верха руля, наоборот, согнута: плечо ближе, локоть висит
var RISE := .6
var LEAN := .16 ## но не дальше, м
var TWIST := .12 ## доворот корпуса: плечо руки, берущейся поверх, вперёд и вверх, другое назад, м
var tw := 0.
var FAST := 99. ## рад/с: если руль крутят быстрее, руки не скрещиваются, а берутся заново каждая на своей стороне
var busy := -1 ## рука, занятая другим делом (рычаг коробки): её ведёт driver_hands.gd
var h := [{}, {}]; var wheel := 0.; var vel := 0.; var calm := 0.; var events := []; var clock := 0.
func setup(l, r, lib: Dictionary, hml: Array, hmr: Array) -> void:
	rigs = [l, r]; l.load_poses(lib, hml); r.load_poses(lib, hmr)
	for i in 2: h[i] = {"on": true, "g": 0., "roll": roll_at(0.), "t": 0., "held": 1., "u": 0., "u0": 0., "over": false, "far": false, "T": FLY, "pull": false, "gg": -50., "roll1": roll_at(0.)}; rigs[i].elbow_free = 1.; rigs[i].easy = .26; h[i].hint = rigs[i].hint
static func roll_at(u: float) -> float: return clampf(lerpf(2., 27., (u + 10.) / 150.), -4., 27.) # накат ладони на обод: сверху больше (карта излома запястья)
static func sm(x: float) -> float: x = clampf(x, 0., 1.); return x * x * (3. - 2. * x)
func sg(i: int) -> float: return 1. if i == 0 else -1.
func at(i: int, u: float, roll: float) -> Transform3D: # предмет, повёрнутый так, будто рука взяла обод в точке u
	var c := Vector3(-R * sg(i), 0, 0); return Transform3D(Basis(nrm, -sg(i) * deg_to_rad(u)), Vector3()) * Transform3D(Basis(), c) * Transform3D(Basis(up, sg(i) * deg_to_rad(roll)), Vector3()) * Transform3D(Basis(), -c)
func free_at(g: float) -> float: # ближайшее место, где под рукой нет спицы
	var best := 999.; var o := g
	for k in range(-44, 45, 2):
		var ok := true
		for s in spokes: var d := wrapf(s - (g + k), -180., 180.); if d > CLEAR.x and d < CLEAR.y: ok = false
		if ok and absf(k) < best: best = absf(k); o = g + k
	return o
func go(i: int, u1: float, over: bool, why: String) -> void: # отпустить и лететь туда, где обод окажется к концу переноса
	var s: Dictionary = h[i]; s.on = false; s.t = 0.; s.u0 = s.u; s.T = FLY; s.over = over
	if over: s.T = clampf((MEET - h[1 - i].u) / maxf(absf(rad_to_deg(vel)), 1.), FLY * .9, .55) # руль крутит одна рука, вторая ждёт в воздухе, пока та пройдёт «12»
	if over: h[1 - i].pull = false
	s.pull = over; var wp: Vector3 = rigs[i].sk.get_bone_global_pose(rigs[i].ids.hand).origin; s.back = (rigs[i].sk.get_bone_global_pose(rigs[i].ids.fore).origin - wp).normalized(); s.p0 = wp; s.want = u1; s.roll0 = s.roll; s.g = pick(i)
	s.far = absf(u1 - s.u) > 60.; events.append([clock, "ЛП"[i], "отпустила", roundf(s.u), why])
func worth(i: int) -> bool: # есть ли смысл пересаживаться: выигрыш меньше 14 градусов не стоит суеты
	var s: Dictionary = h[i]; var w0 = s.get("want", 0.); var t0: float = s.t; s.want = 0.; s.t = 0.; var u: float = pick(i) + sg(i) * rad_to_deg(wheel); s.want = w0; s.t = t0
	for q in spokes: var d := wrapf(q - s.g, -180., 180.); if d > CLEAR.x + 6. and d < CLEAR.y - 6.: return true # села на спицу, потому что рядом была другая рука: теперь можно пересесть
	return absf(s.u) - absf(u) > 14. or s.u * o_u(i) > 1600.
func o_u(i: int) -> float: return maxf(h[1 - i].u, 0.)
func pick(i: int) -> float: # куда на ободе сесть: желаемое место к концу переноса, не на спицу и не на чужую кисть
	var s: Dictionary = h[i]; var o: Dictionary = h[1 - i]; var left: float = (1. - s.t) * s.T; var turn := clampf(rad_to_deg(vel) * left, -110., 110.); var uo: float = o.u + turn * sg(1 - i); if s.pull and not s.on: uo = maxf(uo, CROSS)
	var best := 1e9; var out: float = 0.
	for k in range(-120, 61, 2):
		var u: float = s.want + k; var g: float = u - sg(i) * (rad_to_deg(wheel) + turn); var c := absf(k) * (1. if k < 0 or s.want < 50. else 2.)
		for q in spokes: var d := wrapf(q - g, -180., 180.); if d > CLEAR.x and d < CLEAR.y: c += 400.
		if u + uo > APART.x and u + uo < APART.y: c += 500. + minf(u + uo - APART.x, APART.y - u - uo) * 6.
		if u > 50. and uo > 50. and uo < (CROSS if s.pull else 50.): c += 700. # скрестить руки можно, только когда одна уже далеко за «12», иначе предплечья сойдутся
		if u > 124. or u < -40.: c += 900.
		if c < best: best = c; out = g
	return out
func update(a: float, dt: float) -> void:
	clock += dt; vel = lerpf(vel, (a - wheel) / maxf(dt, .001), 1. - exp(-dt * 14.)); wheel = a; calm = calm + dt if absf(vel) < .5 else 0.
	for i in 2:
		var s: Dictionary = h[i]; s.held += dt; if s.on: s.u = s.g + sg(i) * rad_to_deg(wheel)
	var tt := 0.
	for i in 2: if h[i].pull and h[1 - i].u > 60. and (h[i].on or h[i].t > .15): tt = TWIST * sg(i)
	tw = lerpf(tw, tt, 1. - exp(-dt * 11.))
	for i in 2: # кто отпускает
		var s: Dictionary = h[i]; var o: Dictionary = h[1 - i]
		if not s.on or not o.on or o.held < .035: continue
		var du := rad_to_deg(vel) * sg(i)
		if absf(du) > 28.:
			if du < 0. and ((s.u < -18. and o.u + absf(du) * FLY > MEET) or s.u < -50.): var far: bool = o.u + absf(du) * .5 > MEET - 14. and absf(vel) < FAST; go(i, PULL if far else (34. if absf(vel) < FAST else 0.), far, "тянула вниз")
			elif du > 0. and s.u > TOP and (o.u > 50. or s.u > 125.): go(i, PUSH, false, "толкала, другая держит сверху")
		elif calm > .16:
			var crossed: bool = s.u > 40. and o.u > 40.
			if (not s.pull if crossed else (absf(s.u) > 22. and absf(s.u) >= absf(o.u))) and worth(i): go(i, 0., not crossed and s.u < 0. and o.u > 60., "руль стоит, руки домой") # руки скрещены: первой уходит нижняя
	for i in 2:
		if i == busy: continue
		var s: Dictionary = h[i]; var o: Dictionary = h[1 - i]; var r = rigs[i]; var dir := sg(i)
		if s.on:
			s.roll = move_toward(s.roll, clampf(roll_at(s.u), s.roll1 - 12., s.roll1 + 12.), dt * 70.) # ладонь перекатывается по трубке, не больше 12° от места, где взялась
			r.over = grip(r, s.roll); place(i, at(i, s.u, s.roll), s.u, dt, 0.)
		else:
			var hurry := 1.; if o.on and o.u > TOP: hurry = 1. + clampf((o.u - TOP) / (HARD - TOP), 0., 1.) * .5
			var on_time: float = o.u + rad_to_deg(vel) * sg(1 - i) * (1. - s.t) * s.T
			if s.pull and o.on and on_time < CROSS and s.t > .2 and s.t <= HOLD + .01 and absf(vel) < STILL: s.pull = false; s.want = 0. # руль встаёт, скрещивать незачем
			if s.pull and o.on and on_time < CROSS and s.t <= HOLD and s.t + dt / s.T > HOLD: hurry = 0. # ждём над рулём
			s.t += dt / s.T * hurry; var t: float = minf(s.t, 1.); var u1: float = s.g + dir * rad_to_deg(wheel); var live: float = s.u0 # первые мгновения рука ещё едет с ободом
			if t < .62 and absf(vel) < STILL and not s.pull and o.on and absf(o.u) < 60.: s.want = 0.
			if t < .78: 
				var g1 := pick(i)
				if absf(g1 - s.g) < 60.: s.g = lerpf(s.g, g1, .25)
				else:
					if t > GO: s.t = GO; t = GO; s.u0 = s.u; live = s.u; s.roll0 = s.roll; s.p0 = r.sk.get_bone_global_pose(r.ids.hand).origin # цель далеко прыгнула: летим к ней заново отсюда, а не скачком
					s.g = g1
				u1 = s.g + dir * rad_to_deg(wheel)
			if t < .14: s.u0 += rad_to_deg(vel) * dir * dt
			var k := sm((t - GO) / (.87 - GO)); s.u = lerpf(live, u1, k); s.roll1 = clampf(roll_at(u1), 6., 14.) if absf(u1) < 200. else 8.; s.roll = lerpf(s.roll0, s.roll1, k)
			var lift := sm((t - LATE) / .32) * sm((1. - LATE - t) / .32); var out := sm((t - LATE) / WIDE) * sm((1. - LATE - t) / WIDE); var size := (OVER if s.over else UNDER) if s.far else NEAR
			var rad := (nrm.cross(up)).rotated(nrm, 0.); var c := Basis(nrm, -dir * deg_to_rad(s.u)) * Vector3(-dir, 0, 0) # наружу от центра руля
			var T := at(i, s.u, s.roll); T.origin += nrm * (size * lift + .02 * out) + c * (OUT * out + (SIDE * sm((t - .5) / .2) * sm((1. - t) / .22) if s.over and s.far else 0.))
			if s.far and not s.over: # из-под другой руки: прямая между местами вместо дуги по ободу, плюс отход вдоль предплечья
				var hp: Vector3 = (T * r.base.hand).origin; var a1: Vector3 = (at(i, u1, s.roll1) * r.base.hand).origin; var line: Vector3 = s.p0.lerp(a1, sm((t - GO) / (.90 - GO))); var mix := sm(t / .12) * sm((1. - t) / .12)
				T.origin += (line + nrm * (UNDER * lift + .02 * out) + c * OUT * out * (1. - sm(t / .5)) + c * OUT * out * sm((t - .6) / .3) + s.back * BACK * sm(t / BIN) * sm((1. - t) / BOUT) - hp) * mix
			var open := sm(t / OPEN) * sm((1. - t) / OPEN); var mid := sm((t - .2) / .2) * sm((.8 - t) / .2)
			r.over = r.blend(r.blend(grip(r, s.roll), r.pose("open"), open), r.pose("relax"), mid * (CURL if s.far else 0.)); place(i, T, s.u, dt, sm((t - (HIN if s.far and not s.over else .18)) / .2) * sm((.84 - t) / .24))
			if t >= 1.: s.on = true; s.held = 0.; s.u = u1; events.append([clock, "ЛП"[i], "взяла", roundf(s.u), ""])
func elbow(r, sh: Vector3, w: Vector3, i: int, g: float) -> Vector3:
	var ax := (w - sh).normalized(); var side := Vector3(-sg(i), 0, 0); side = (side - ax * side.dot(ax)).normalized(); return r.two_bone(sh, w, r.l1, r.l2, sh + side.rotated(ax, deg_to_rad(g) * sg(i)))
func gap() -> float: # расстояние между осями предплечий
	var p := []
	for r in rigs: p.append([r.sk.get_bone_global_pose(r.ids.fore).origin, r.sk.get_bone_global_pose(r.ids.hand).origin])
	var q := Geometry3D.get_closest_points_between_segments(p[0][0], p[0][1], p[1][0], p[1][1]); return q[0].distance_to(q[1])
func side() -> float: # на сколько предплечье той руки, что берётся поверх, выше другого в месте, где они ближе всего
	var p := []
	for r in rigs: p.append([r.sk.get_bone_global_pose(r.ids.fore).origin, r.sk.get_bone_global_pose(r.ids.hand).origin])
	var q := Geometry3D.get_closest_points_between_segments(p[0][0], p[0][1], p[1][0], p[1][1]); return (q[0] - q[1]).dot(nrm) * (1. if h[0].pull else -1.)
static func grip(r, roll: float) -> Dictionary: # пальцы под накат ладони: посчитаны для 0, 14 и 28 градусов
	return r.blend(r.pose("r0"), r.pose("r14"), roll / 14.) if roll < 14. else r.blend(r.pose("r14"), r.pose("r28"), roll / 14. - 1.)
func place(i: int, T: Transform3D, u: float, dt: float, loose: float) -> void:
	var r = rigs[i]; var s: Dictionary = h[i]; var hi := sm((u - 30.) / 90.); var lo := sm((-u - 20.) / 60.)
	var want := lerpf(-50., HIGH, sm((u - 5.) / 80.)) if s.pull else lerpf(-50., LOW, sm((u - 20.) / 100.)) # локоть: кто берётся поверх, поднимает его высоко, кто снизу, держит ниже: предплечья расходятся
	if s.pull and not s.on: want -= AIR * sm((AEND - s.t) / .3)
	s.gg = lerpf(s.gg, want, 1. - exp(-dt * 22.)); var sh := Vector3(.015 * hi * sg(i), SITZ + tw * sg(i) * RISE, SITY + .015 * lo - tw * sg(i)); var to: Vector3 = (T * r.base.hand).origin - (r.sh0 + sh); var full: float = (r.l1 + r.l2) * REACH
	sh.z += clampf(sqrt(maxf(full * full - to.x * to.x - to.y * to.y, 0.)) - absf(to.z), 0., LEAN) * maxf(hi, sm(s.t / .3)) if s.pull else -NEARER * hi
	r.sway(sh, dt, Vector3(-.13, -.12, -.15), Vector3(.05, .19, .26))
	var w: Vector3 = (T * r.base.hand).origin; var ax: Vector3 = (w - (r.sh0 + r.body)).normalized(); var side := Vector3(-sg(i), 0, 0); side = (side - ax * side.dot(ax)).normalized()
	r.elbow_free = .22; r.hint = side.rotated(ax, deg_to_rad(s.gg) * sg(i)); 
	if loose > 0.: # в воздухе кисть висит по предплечью, а не повторяет наклон обода
		var H: Transform3D = T * r.base.hand; var e: Vector3 = r.two_bone(r.sh0 + r.body, H.origin, r.l1, r.l2, r.sh0 + r.body + r.hint); var y := H.basis.y.normalized(); var q := Quaternion(y, (H.origin - e).normalized())
		H.basis = Basis(Quaternion.IDENTITY.slerp(q, loose * (HANG if s.far and not s.over else LOOSE))) * H.basis; T = H * r.base.hand.affine_inverse()
	r.update(T, 0., dt)

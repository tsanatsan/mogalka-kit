extends RefCounted
## Руки водителя: руль с перехватом и рычаг коробки. Правая рука уходит на рычаг, левая держит руль.
## Оси: начало в центре руля, Y вверх, -Z вперёд по ходу машины, метры. Наклон руля 25° (другой наклон: поверни узел-родитель на разницу).
## Каждый кадр: var угол = hands.update(нужный_угол_руля, dt), и руль в кадре ставить на этот угол. Плюс = по часовой с места водителя.
const Rig := preload("arm_rig.gd")
const Wheel := preload("wheel_hands.gd")
var MAX := 5. ## рад/с: быстрее руль в кадре не крутится, иначе руки не успевают. На езду не влияет
var ACC := 70. ## рад/с²: разгон руля в кадре, без рывка с места
var SEAT := Vector2(-.06, .08) ## плечи: вверх и назад от расчётного места (.17 над центром руля, .50 за ним). Камера низко: опускай, иначе плечо закроет вид
var PIVOT := Vector3(.31, -.55, -.02) ## шарнир рычага
var LEN := .34 ## от шарнира до центра шара, м
var STEP := Vector2(.036, .048) ## ход рычага: вбок между рядами и вперёд-назад, м
var GATE := {-1: Vector2(1, 1), 0: Vector2(0, 0), 1: Vector2(-1, -1), 2: Vector2(-1, 1), 3: Vector2(0, -1), 4: Vector2(0, 1), 5: Vector2(1, -1)} ## схема: ряд (-1 левый), -1 вперёд / 1 назад
var OUT := .24; var MOVE := .22; var BACK := .28 ## рука к рычагу, включение, обратно на руль, с
var WAIT := .6 ## столько ждём удобного момента; не дождались: рычаг переключается без руки
var LIFT := .05 ## подъём кисти над прямой, м
var rigs := []; var H; var angle := 0.; var speed := 0.; var gear := 0; var ball := Vector3(); var stick := Basis.IDENTITY ## stick: поворот рычага вокруг PIVOT
var st := 0; var t := 0.; var from := 0; var next := 0; var asked := -1.; var h0 := Transform3D(); var hint0 := Vector3(); var body0 := Vector3(); var log := []; var look := 0. ## 0..1: рука на рычаге; камере можно чуть опустить взгляд
func setup(left: Node3D, right: Node3D, data: Dictionary, spokes := [-32., 212.], facet := true) -> void: # модели уже в дереве; data = hands.json; spokes: градусы от «9» вверх
	for m in [left, right]: var r = Rig.new(); r.facet = facet; r.setup(m); rigs.append(r)
	H = Wheel.new(); H.spokes = spokes; H.FAST = 4.; H.SITZ = SEAT.x; H.SITY = SEAT.y; H.setup(rigs[0], rigs[1], data.poses, data.HM[0], data.HM[1])
	for i in 2: H.h[i].g = home(i)
	set_lever(gear, gear, 1.)
func home(_i: int) -> float: # место на ободе у «9 и 3», где нет спицы
	var best := 0.; var c := 999.
	for k in range(-40, 41, 2):
		var ok := true
		for q in H.spokes: var g := wrapf(q - k, -180., 180.); if g > H.CLEAR.x and g < H.CLEAR.y: ok = false
		if ok and absf(k) < c: c = absf(k); best = k
	return best
func slot(g: int) -> Vector2: return (GATE.get(g, Vector2.ZERO) as Vector2) * STEP
func set_lever(a: int, b: int, k: float) -> void: # из передачи a в b через нейтраль, k 0..1
	var p := [slot(a), Vector2(slot(a).x, 0), Vector2(slot(b).x, 0), slot(b)]; var L := 0.
	for i in 3: L += p[i].distance_to(p[i + 1])
	var d := L * k; var q: Vector2 = p[3]
	for i in 3:
		var l: float = p[i].distance_to(p[i + 1])
		if d <= l and l > 0.: q = p[i].lerp(p[i + 1], d / l); break
		d -= l
	stick = Basis(Vector3.BACK, -asin(q.x / LEN)) * Basis(Vector3.RIGHT, asin(q.y / LEN)); ball = PIVOT + stick * Vector3(0, LEN, 0)
func shift(g: int) -> void: ## игра включила передачу g: рука повторит, как только сможет
	if g == next and (st > 0 or asked >= 0.) or g == gear and st == 0 and asked < 0.: return
	next = g; asked = 0. if st == 0 else asked
static func sm(x: float) -> float: x = clampf(x, 0., 1.); return x * x * (3. - 2. * x)
func update(want: float, dt: float) -> float:
	speed = move_toward(speed, clampf((want - angle) * 14., -MAX, MAX), ACC * dt); angle += speed * dt; H.update(angle, dt)
	if asked >= 0.:
		asked += dt
		if H.h[0].on and H.h[1].on and absf(H.vel) < 2.5 and absf(H.h[1].u) < 60. and absf(H.h[0].u) < 60.: start()
		elif asked > WAIT: asked = -1.; set_lever(gear, next, 1.); gear = next; log.append("без руки")
	if st > 0: away(dt)
	look = move_toward(look, 1. if st in [1, 2] else 0., dt * 4.)
	return angle
func start() -> void:
	asked = -1.; st = 1; t = 0.; from = gear; var r = rigs[1]; H.busy = 1; H.h[1].on = false; H.h[1].pull = false; h0 = r.sk.get_bone_global_pose(r.ids.hand); hint0 = r.hint; body0 = r.body; log.append("на рычаг")
func away(dt: float) -> void:
	var r = rigs[1]; var s: Dictionary = H.h[1]; t += dt; var k := 1.; var open := 0.; var goal := h0
	if st == 1:
		var x := t / OUT; k = sm(x); open = sm(x / .3) * sm((1. - x) / .45)
		if x >= 1.: st = 2; t = 0.
	elif st == 2:
		var x := t / MOVE; set_lever(from, next, sm(x)); gear = next
		if x >= 1.: st = 3; t = 0.; s.want = 0.; s.t = 0.; s.T = BACK; s.g = H.pick(1); s.roll1 = clampf(H.roll_at(s.want), 6., 14.); s.roll = s.roll1
	if st == 3:
		var x := t / BACK; k = 1. - sm(x); open = sm(x / .3) * sm((1. - x) / .3); s.t = minf(x, 1.); s.u = s.g - rad_to_deg(angle); goal = H.at(1, s.u, s.roll) * r.base.hand
	var on: Transform3D = Transform3D(Basis(), ball) * r.places.gear * r.base.hand; var j: Transform3D = goal.interpolate_with(on, k); var side := sin(PI * k); j.origin += (H.nrm * LIFT + Vector3(.03, .02, 0)) * side
	r.over = r.blend(r.blend(H.grip(r, s.roll), r.pose("gear"), k), r.pose("open"), open)
	var hw := hint0
	if st == 3: var ax: Vector3 = (goal.origin - (r.sh0 + r.body)).normalized(); var o := Vector3.RIGHT; o = (o - ax * o.dot(ax)).normalized(); hw = o.rotated(ax, deg_to_rad(50.)); s.gg = -50.
	r.sway((body0 if st == 1 else Vector3(0, H.SITZ, H.SITY)).lerp(Vector3(.02, H.SITZ, .0), k), dt, Vector3(-.13, -.12, -.15), Vector3(.05, .19, .26))
	r.elbow_free = .22; r.hint = hw.normalized().slerp(Vector3(.50, -.84, .12).normalized(), k); r.update(j * r.base.hand.affine_inverse(), 0., dt)
	if st == 3 and t >= BACK: st = 0; s.on = true; s.held = 0.; H.busy = -1; log.append("на руле"); asked = 0. if next != gear else -1.

extends RefCounted
## Руки на любом оружии, вид из глаз. Модель оружия своя, файл хвата (grip.json) считает tools/anyhold.sh.
##   var arms = preload("weapon_hands.gd").new()
##   arms.setup(camera, gun_scene.instantiate(), "res://weapons/pistol/grip.json")     # one = true: стрельба с одной руки
##   каждый кадр: arms.update(dt)        выстрел: arms.kick()        свои движения: arms.play("reload")
## Смена оружия: arms.free_all() и новый setup.
const Rig := preload("arm_rig.gd")
const Core := preload("gun_hands.gd")
var root: Node3D; var gun: Node3D; var rigs := []; var core; var data := {}
var bob := Transform3D.IDENTITY ## покачивание от шага и поворота, задаёт игра
var trigger := 0. ## 0..1: палец на спуске. Меньше нуля: палец вытянут вдоль рамки
var tkick := 9.; var press := 0.
func setup(camera: Node3D, model: Node3D, grip: String, one := false, facet := true) -> void:
	data = read(grip); var dir: String = get_script().resource_path.get_base_dir(); var hm: Dictionary = read(dir + "/hands.json"); root = Node3D.new(); root.name = "Arms"; camera.add_child(root); root.transform = eye(one).affine_inverse()
	gun = Node3D.new(); gun.name = "gun"; root.add_child(gun); var inner := Node3D.new(); gun.add_child(inner); inner.add_child(model); inner.transform = place(); flatten(model)
	for k in ["l", "r"]: var m: Node3D = load("%s/hand_%s.glb" % [dir, k]).instantiate(); root.add_child(m); var r = Rig.new(); r.facet = facet; r.setup(m); rigs.append(r)
	core = Core.new(); var act: Dictionary = data["act1" if one else "act"]; core.setup(rigs[0], rigs[1], gun, data.poses, hm.HM[0], hm.HM[1], act)
static func read(p: String): var q = load(p); return q.data if q is JSON else JSON.parse_string(FileAccess.get_file_as_string(p)) # json грузится как ресурс, поэтому попадает и в готовую сборку
static func v3(a: Array) -> Vector3: return Vector3(a[0], a[2], -a[1])
func place() -> Transform3D: # модель из своих осей в оси рук: x вправо, -z вперёд, начало на оси рукояти
	var a: Array = data.axes; var X := Vector3(a[0][0], a[0][1], a[0][2]); var Y := Vector3(a[2][0], a[2][1], a[2][2]); var Z := -Vector3(a[1][0], a[1][1], a[1][2]); var B := Basis(X, Y, Z).transposed(); return Transform3D(B * float(data.scale), -v3(data.off) / 1000.)
func eye(one: bool) -> Transform3D: var c: Array = data["act1" if one else "act"].cams.eyes; var p := v3(c[0]) / 1000.; return Transform3D(Basis(), p).looking_at(v3(c[1]) / 1000.)
func flatten(model: Node3D) -> void: # подвижные детали кладём прямо под ствол: так дорожки действий работают в его осях при любом устройстве файла
	for role in data.get("nodes", {}):
		var x: Node3D = model.find_child(data.nodes[role], true, false)
		if x == null: push_warning("нет узла " + String(data.nodes[role])); continue
		var t := x.transform; var p := x.get_parent()
		while p != gun: t = (p as Node3D).transform * t; p = p.get_parent()
		x.get_parent().remove_child(x); x.owner = null; gun.add_child(x); x.transform = t; x.name = role
func kick() -> void: core.tkick = 0.; press = 1.
func play(name: String) -> bool:
	if not core.A.acts.has(name) or busy(): return false
	core.play(name); return true
func busy() -> bool: return not core.act.is_empty()
func update(dt: float) -> void:
	press = maxf(press - dt * 8., 0.); core.finger = maxf(trigger, press) if trigger >= 0. else -1.
	core.update(bob * (core.X(core.A.rest) as Transform3D), dt)
func free_all() -> void: root.queue_free(); rigs.clear(); core = null

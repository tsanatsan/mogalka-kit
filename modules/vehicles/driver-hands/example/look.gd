extends RefCounted
## общий вид съёмок: мультяшный свет, фон, рисованный предмет
static func mat(c: Color, r := .5, toon := true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = r; m.metallic = .1
	if toon: m.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON; m.specular_mode = BaseMaterial3D.SPECULAR_TOON
	return m
static func toon(m: Node) -> void:
	for x in m.find_children("*", "MeshInstance3D", true, false): for i in x.mesh.get_surface_count(): var q: Material = x.mesh.surface_get_material(i).duplicate(); q.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON; q.specular_mode = BaseMaterial3D.SPECULAR_TOON; q.rim_enabled = true; q.rim = .3; x.set_surface_override_material(i, q)
static func light(W: Node3D, bg: Color) -> void:
	var e := WorldEnvironment.new(); e.environment = Environment.new(); e.environment.background_mode = Environment.BG_COLOR; e.environment.background_color = bg; e.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.environment.ambient_light_color = Color(.86, .88, 1.); e.environment.ambient_light_energy = .55; W.add_child(e)
	var l := DirectionalLight3D.new(); W.add_child(l); l.look_at_from_position(Vector3(-.5, 1.1, .5), Vector3.ZERO); l.light_energy = 1.15; l.shadow_enabled = true; l.directional_shadow_max_distance = 3.
static func add(p: Node3D, m: Mesh, mt: Material, t := Transform3D()) -> MeshInstance3D: var mi := MeshInstance3D.new(); mi.mesh = m; mi.material_override = mt; mi.transform = t; p.add_child(mi); return mi
static func rod(p: Node3D, a: Vector3, b: Vector3, r: float, mt: Material, r2 := -1.) -> MeshInstance3D: var c := CylinderMesh.new(); c.bottom_radius = r; c.top_radius = r if r2 < 0. else r2; c.height = a.distance_to(b); c.radial_segments = 40; return add(p, c, mt, Transform3D(Basis(Quaternion(Vector3.UP, (b - a).normalized())), (a + b) / 2.))
static func wheel(p: Node3D) -> void: # обод, две спицы, ступица, метка на «12»
	var n := Vector3(0, sin(deg_to_rad(25.)), cos(deg_to_rad(25.))); var up := Vector3(0, cos(deg_to_rad(25.)), -sin(deg_to_rad(25.))); var B := Basis(Vector3.RIGHT, n, -up); var lea := mat(Color(.15, .15, .18)); var met := mat(Color(.52, .54, .60), .35); var red := mat(Color(.90, .20, .16))
	var t := TorusMesh.new(); t.inner_radius = .185 - .0155; t.outer_radius = .185 + .0155; t.rings = 96; t.ring_segments = 24; add(p, t, lea, Transform3D(B, Vector3()))
	for k in 5: var a := deg_to_rad(-6. + 3. * k); var q := Basis(n, a); rod(p, q * (up * .185 - Vector3.RIGHT * .005), q * (up * .185 + Vector3.RIGHT * .005), .0160, red)
	for s in [-1., 1.]: var d: Vector3 = (Vector3.RIGHT * s * cos(deg_to_rad(32.)) - up * sin(deg_to_rad(32.))); rod(p, d * .05 - n * .02, d * .178 - n * .004, .011, met)
	rod(p, -n * .055, -n * .010, .062, lea, .050); rod(p, -n * .010, -n * .008, .020, met)
static func dash(W: Node3D) -> void: # панель и приборы: чтобы читалось, что это машина
	var d := mat(Color(.24, .25, .33), .8); var b := BoxMesh.new(); b.size = Vector3(1.9, .30, .34); add(W, b, d, Transform3D(Basis(), Vector3(0, .02, -.46))); var c := BoxMesh.new(); c.size = Vector3(.44, .10, .10); add(W, c, d, Transform3D(Basis(Vector3.RIGHT, .3), Vector3(0, .195, -.33)))
	for x in [-.105, .105]: rod(W, Vector3(x, .205, -.292), Vector3(x, .208, -.280), .042, mat(Color(.95, .95, .90))); rod(W, Vector3(x, .207, -.284), Vector3(x + .02, .235, -.274), .0022, mat(Color(.9, .2, .16)))
	rod(W, Vector3(0, -.06, -.36), Vector3(0, -.008, -.02), .032, mat(Color(.12, .12, .14)))
static func sleeve(W: Node3D, r) -> MeshInstance3D: # закрыть срез рукава: плечо до самого сустава
	var c := CapsuleMesh.new(); c.radius = .064; c.height = r.l1 * .62; var m := mat(Color(.27, .30, .37), .9); return add(W, c, m)
static func sleeve_at(m: MeshInstance3D, r) -> void:
	var a: Vector3 = r.sk.get_bone_global_pose(r.ids.upper).origin; var b: Vector3 = r.sk.get_bone_global_pose(r.ids.fore).origin; var d := (b - a).normalized(); m.transform = Transform3D(Basis(Quaternion(Vector3.UP, d)), a + d * r.l1 * .20)

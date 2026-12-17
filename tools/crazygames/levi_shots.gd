extends SceneTree
## Leviatan pro obálku: model ze hry, několik záběrů za jedno spuštění (průhledné pozadí, vlastní světla).
var g
var f := 0
var sv: SubViewport
var shots: Array = []
var si := 0
var wait := 0
var mi: MeshInstance3D
var skel
var cam: Camera3D
var lights: Array = []
var env: Environment

func _initialize() -> void:
	shots = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("SHOTS")))
	var sc: PackedScene = load("res://scenes/main.tscn")
	g = sc.instantiate()
	g.set("demo_override", 1)
	root.add_child(g)
	root.disable_3d = true

func v3(a) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))

func _process(_d: float) -> bool:
	f += 1
	if f == 6:
		setup()
	if f < 8:
		return false
	if wait == 0:
		if si >= shots.size():
			return true
		pose(shots[si])
		wait = int(shots[si].get("wait", 6))
		return false
	wait -= 1
	if wait == 0:
		var img := sv.get_texture().get_image()
		img.save_png(str(shots[si]["out"]))
		print("SAVED ", shots[si]["out"], " ", img.get_size())
		si += 1
	return false

func setup() -> void:
	sv = SubViewport.new()
	sv.own_world_3d = true
	sv.transparent_bg = true
	sv.msaa_3d = Viewport.MSAA_4X
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(sv)
	var we := WorldEnvironment.new()
	env = Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = env
	sv.add_child(we)
	var holder := Node3D.new()
	sv.add_child(holder)
	mi = MeshInstance3D.new()
	mi.mesh = g.titan_res(g.LEVI_MODEL_PATH)
	mi.material_override = g.levi_model_mat()
	mi.extra_cull_margin = 400.0
	skel = g.levi_skeleton(holder, mi, false)
	mi.set_instance_shader_parameter("seed", 0.3)
	cam = Camera3D.new()
	cam.far = 3000.0
	sv.add_child(cam)
	cam.current = true

func pose(P: Dictionary) -> void:
	sv.size = Vector2i(int(P.get("w", 960)), int(P.get("h", 540)))
	env.ambient_light_color = Color(P.get("amb", "#5a3d8f"))
	env.ambient_light_energy = float(P.get("amb_e", 0.7))
	env.tonemap_exposure = float(P.get("exp", 1.0))
	mi.set_instance_shader_parameter("charge", float(P.get("charge", 0.8)))
	var cv := Curve3D.new()
	var ctrl: Array = P["ctrl"]
	for i in ctrl.size():
		cv.add_point(v3(ctrl[i]))
	for i in cv.point_count:
		var a: Vector3 = cv.get_point_position(maxi(i - 1, 0))
		var b: Vector3 = cv.get_point_position(mini(i + 1, cv.point_count - 1))
		var tng := (b - a) * 0.25
		cv.set_point_in(i, -tng)
		cv.set_point_out(i, tng)
	cv.bake_interval = 0.2
	var fwd: Vector3 = (cv.get_point_position(0) - cv.get_point_position(1)).normalized()
	if P.has("fwd"):
		fwd = v3(P["fwd"]).normalized()
	var head: Vector3 = cv.get_point_position(0)
	var pts := PackedVector3Array([head + fwd * g.LEVI_GAP, head])
	var L := cv.get_baked_length()
	var s := 0.0
	while pts.size() < g.LEVI_SKEL_SEGS + 2:
		s += g.LEVI_GAP
		if s <= L:
			pts.append(cv.sample_baked(s))
		else:
			pts.append(pts[pts.size() - 1] + (pts[pts.size() - 1] - pts[pts.size() - 2]))
	g.levi_pose(skel, pts, fwd, fwd, float(P.get("jaw", 0.1)))
	for l in lights:
		l.queue_free()
	lights.clear()
	for l in P["lights"]:
		var light: Light3D
		if l[0] == "dir":
			var dl := DirectionalLight3D.new()
			sv.add_child(dl)
			var d := v3(l[1]).normalized()
			dl.look_at_from_position(Vector3.ZERO, d, Vector3.UP if absf(d.y) < 0.95 else Vector3.FORWARD)
			light = dl
		else:
			var ol := OmniLight3D.new()
			ol.omni_range = float(l[4])
			ol.omni_attenuation = 1.0
			sv.add_child(ol)
			ol.position = v3(l[1])
			light = ol
		light.light_color = Color(l[2])
		light.light_energy = float(l[3])
		light.shadow_enabled = false
		lights.append(light)
	cam.fov = float(P.get("fov", 40.0))
	cam.look_at_from_position(v3(P["cam"]), v3(P["look"]), Vector3.UP)

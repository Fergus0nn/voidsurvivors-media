extends SceneTree
## 3D making-of turntable (cloud render): one game model on a pedestal, rendered as one of four passes
## wire | clay | color | lit, all on the same rotation timeline so the passes can be wiped into each other.
## Args after "--": <out_dir> <tag> <model ufon|angel|victor> <pass> <seconds>
const Vfx = preload("res://scripts/vfx.gd")
var out := "."
var tag := "tt"
var model_name := "ufon"
var pass_name := "lit"
var seconds := 8.0
var clock := 0.0
var pivot: Node3D
var mat_lit: ShaderMaterial
var cam: Camera3D
var mods := {}
var glow := Color("#54f3eb")
var H := 4.4
var started := false

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: out = a[0]
	if a.size() > 1: tag = a[1]
	if a.size() > 2: model_name = a[2]
	if a.size() > 3: pass_name = a[3]
	if a.size() > 4: seconds = float(a[4])
	var mod
	match model_name:
		"angel":
			mod = load("res://scripts/angel.gd")
			glow = Color("#ffd98a")
		"victor":
			mod = load("res://scripts/victor.gd")
			glow = Color("#ff8a5a")
		_:
			mod = load("res://scripts/ufon.gd")
			glow = Color("#54f3eb")
	H = mod.HEIGHT
	var world := Node3D.new()
	root.add_child(world)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#06040f")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#2a2846")
	env.ambient_light_energy = 0.9 if pass_name != "lit" else 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = pass_name == "lit"
	env.glow_intensity = 0.9
	env.glow_bloom = 0.08
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)
	cam = Camera3D.new()
	cam.fov = 30.0
	var dist := (H * 0.76) / tan(deg_to_rad(cam.fov * 0.5))
	cam.position = Vector3(0, H * 0.58, dist)
	world.add_child(cam)
	cam.look_at(Vector3(0, H * 0.5, 0), Vector3.UP)
	cam.current = true
	var key := DirectionalLight3D.new()
	key.light_energy = 1.6
	key.light_color = Color("#fff3e6")
	key.rotation_degrees = Vector3(-38, 32, 0)
	world.add_child(key)
	var fill := OmniLight3D.new()
	fill.light_color = Color("#cfd8ff")
	fill.light_energy = 1.2
	fill.omni_range = 16.0
	fill.position = Vector3(1.5, H * 0.7, 6.0)
	world.add_child(fill)
	var rim := OmniLight3D.new()
	rim.light_color = glow
	rim.light_energy = 3.0
	rim.omni_range = 12.0
	rim.position = Vector3(-2.2, H * 0.8, -3.2)
	world.add_child(rim)
	var rim2 := OmniLight3D.new()
	rim2.light_color = Color("#9a6bff")
	rim2.light_energy = 2.0
	rim2.omni_range = 12.0
	rim2.position = Vector3(2.6, H * 0.5, -2.6)
	world.add_child(rim2)
	# pedestal: dark disc + glowing ring
	var disc := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 2.4
	cm.bottom_radius = 2.6
	cm.height = 0.18
	disc.mesh = cm
	var dm := StandardMaterial3D.new()
	dm.albedo_color = Color("#12101e")
	dm.roughness = 0.4
	dm.metallic = 0.6
	disc.material_override = dm
	disc.position = Vector3(0, -0.09, 0)
	world.add_child(disc)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 2.38
	tm.outer_radius = 2.5
	ring.mesh = tm
	var rm := StandardMaterial3D.new()
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rm.albedo_color = glow
	ring.material_override = rm
	ring.position = Vector3(0, 0.02, 0)
	world.add_child(ring)
	pivot = Node3D.new()
	world.add_child(pivot)
	var model: Node3D = (load(mod.DIR + mod.FILE) as PackedScene).instantiate()
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	var box := AABB()
	mat_lit = mod.make_material(glow)
	var clay := StandardMaterial3D.new()
	clay.albedo_color = Color(0.74, 0.73, 0.76)
	clay.roughness = 0.62
	var wire := StandardMaterial3D.new()
	wire.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	wire.albedo_color = Color(0.78, 0.92, 1.0)
	var col := StandardMaterial3D.new()
	col.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var albedo_path: String = mod.DIR + {"ufon": "ufon2_albedo.png", "angel": "andel_atlas.png", "victor": "victor_albedo.png"}.get(model_name, "ufon2_albedo.png")
	if ResourceLoader.exists(albedo_path):
		col.albedo_texture = load(albedo_path)
	for mi in meshes:
		var m := mi as MeshInstance3D
		m.material_override = {"wire": wire, "clay": clay, "color": col}.get(pass_name, mat_lit)
		m.extra_cull_margin = 4.0
		box = m.get_aabb()
	var sc: float = H / maxf(box.size.y, 0.001)
	pivot.add_child(model)
	model.scale = Vector3(sc, sc, sc * mod.DEPTH)
	model.position = Vector3(0, -box.position.y * sc + 0.15, -(box.position.z + box.size.z * 0.5) * sc * mod.DEPTH)
	if pass_name == "wire":
		root.debug_draw = Viewport.DEBUG_DRAW_WIREFRAME
		disc.visible = false
	print("INFO tris model ", model_name, " meshes ", meshes.size(), " scale ", sc)

func _process(dt: float) -> bool:
	clock += dt
	pivot.rotation.y = deg_to_rad(-30.0 + clock * 26.0)
	if mat_lit:
		mat_lit.set_shader_parameter("anim_t", clock)
	return clock >= seconds

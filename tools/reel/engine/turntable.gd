extends SceneTree
## 3D making-of turntable (cloud render) v2: one game model hovering over a pedestal, rendered as ONE pass:
##   wire  – wireframe of the real mesh
##   clay  – grey sculpt (normal map only)
##   color – flat albedo texture
##   vcol  – the hidden vertex colours the shader reads (red arms, green crystals, blue head, yellow legs)
##   lit   – the real in-game material
## Every pass runs the model's own vertex shader on one clock-driven timeline (rotation + shader motion), so the
## passes line up exactly and can be wiped into each other in the compositor. Each frame is logged
## (t, f, screen positions of body-part anchors) for callouts.
## Args after "--": <out_dir> <tag> <model ufon> <pass> <t0> <t1> [motion idle|demo]
const Vfx = preload("res://scripts/vfx.gd")
var out := "."
var tag := "tt"
var model_name := "ufon"
var pass_name := "lit"
var t0 := 0.0
var t1 := 8.0
var motion := "idle"
var clock := 0.0
var frame := 0
var pivot: Node3D
var holder: Node3D
var mesh_i: MeshInstance3D
var mat: ShaderMaterial
var cam: Camera3D
var logf: FileAccess
var glow := Color("#54f3eb")
var H := 4.4

# rotation: a fast spin (SPIN degrees) that eases into a slow drift at DEC_B (3/4 side view), see ang_at()
const A0 := -30.0
const SPIN := 325.0
const W1 := 4.0
const DEC_A := 5.2
const DEC_B := 6.4
var w0 := 0.0

const ANCHORS := {"head": Vector3(0.0, 0.78, 0.06), "crys": Vector3(0.22, 0.79, 0.02),
	"arml": Vector3(0.30, 0.0, 0.04), "armr": Vector3(-0.29, -0.02, 0.05),
	"legl": Vector3(0.08, -0.62, 0.02), "legr": Vector3(-0.08, -0.62, 0.02),
	"top": Vector3(0.0, 0.95, 0.0), "foot": Vector3(0.0, -0.95, 0.0)}

const ANGEL_ANCHORS := {"head": Vector3(0.5, 0.9, 0.5), "chest": Vector3(0.5, 0.62, 0.5), "wingl": Vector3(0.92, 0.72, 0.5),
	"wingr": Vector3(0.08, 0.72, 0.5), "feet": Vector3(0.5, 0.04, 0.5)}

const FRAG := {
"wire": """
void fragment(){
	ALBEDO = vec3(0.0);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	EMISSION = vec3(0.55, 0.88, 1.0) * 1.15;
}
""",
"clay": """
void fragment(){
	ALBEDO = vec3(0.40, 0.395, 0.42);
	ROUGHNESS = 0.6;
	METALLIC = 0.0;
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	float fres = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	EMISSION = vec3(0.33, 0.95, 0.92) * fres * 0.22;
}
""",
"color": """
void fragment(){
	vec3 base = texture(albedo_tex, UV).rgb;
	ALBEDO = base * 0.2;
	SPECULAR = 0.0;
	EMISSION = base * 0.8;
}
""",
"vcol": """
void fragment(){
	float arm = COLOR.r;
	vec3 c = vec3(0.11, 0.11, 0.15);
	c = mix(c, vec3(0.2, 1.0, 0.45), COLOR.g);
	c = mix(c, vec3(0.25, 0.52, 1.0), COLOR.b * (1.0 - arm));
	c = mix(c, vec3(1.0, 0.8, 0.12), COLOR.a * (1.0 - arm));
	c = mix(c, vec3(1.0, 0.17, 0.28), arm);
	ALBEDO = c * 0.18;
	ROUGHNESS = 0.7;
	SPECULAR = 0.15;
	EMISSION = c * 0.8;
}
"""
}

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: out = a[0]
	if a.size() > 1: tag = a[1]
	if a.size() > 2: model_name = a[2]
	if a.size() > 3: pass_name = a[3]
	if a.size() > 4: t0 = float(a[4])
	if a.size() > 5: t1 = float(a[5])
	if a.size() > 6: motion = a[6]
	clock = t0
	w0 = (SPIN - W1 * (DEC_B - DEC_A) * 0.5) / (DEC_A + (DEC_B - DEC_A) * 0.5)
	var mod = load("res://scripts/angel.gd") if model_name == "angel" else load("res://scripts/ufon.gd")  # (lod: see setup_lod)
	H = mod.HEIGHT
	var world := Node3D.new()
	root.add_child(world)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0, 0, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#2a2846")
	env.ambient_light_energy = {"lit": 0.6, "clay": 0.55}.get(pass_name, 0.9)
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR if pass_name in ["vcol", "wire"] else Environment.TONE_MAPPER_ACES
	env.glow_enabled = pass_name == "lit" or pass_name == "vcol"
	env.glow_intensity = 0.9 if pass_name == "lit" else 0.5
	env.glow_bloom = 0.08
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)
	cam = Camera3D.new()
	cam.fov = 30.0
	world.add_child(cam)
	var cpos := Vector3(0, 3.5, 14.15)
	var ctar := Vector3(0, 2.85, 0)
	if model_name == "angel":
		var cd := float(OS.get_environment("CAMD")) if OS.get_environment("CAMD") != "" else 1.55
		var cy := float(OS.get_environment("CAMY")) if OS.get_environment("CAMY") != "" else 3.2
		cpos = Vector3(0, cy + 0.9, 14.15 * cd)
		ctar = Vector3(0, cy, 0)
	cam.transform = Transform3D(Basis.looking_at(ctar - cpos, Vector3.UP), cpos)
	cam.current = true
	var key := DirectionalLight3D.new()
	key.light_energy = 1.6
	key.light_color = Color("#fff3e6")
	key.rotation_degrees = Vector3(-38, 32, 0)
	world.add_child(key)
	var fill := OmniLight3D.new()
	fill.light_color = Color("#cfd8ff")
	fill.light_energy = 1.2
	fill.omni_range = 18.0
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
	cm.top_radius = 1.12
	cm.bottom_radius = 1.2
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
	tm.inner_radius = 1.1
	tm.outer_radius = 1.17
	ring.mesh = tm
	var rm := StandardMaterial3D.new()
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rm.albedo_color = glow
	ring.material_override = rm
	ring.position = Vector3(0, 0.02, 0)
	world.add_child(ring)
	pivot = Node3D.new()
	world.add_child(pivot)
	holder = Node3D.new()
	pivot.add_child(holder)
	if model_name == "lod":
		setup_lod(world, cm, tm, disc)
		return
	var model: Node3D = (load(mod.DIR + mod.FILE) as PackedScene).instantiate()
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	mesh_i = meshes[0] as MeshInstance3D
	var box := mesh_i.get_aabb()
	angel_box = box
	var ref: ShaderMaterial = mod.make_material(glow)
	var code: String = mod.SHADER
	if pass_name != "lit" and FRAG.has(pass_name):
		code = code.substr(0, code.find("void fragment(){")) + FRAG[pass_name]
	var sh := Shader.new()
	sh.code = code
	mat = ShaderMaterial.new()
	mat.shader = sh
	for p in ["albedo_tex", "emission_tex", "orm_tex", "normal_tex", "rim_color"]:
		mat.set_shader_parameter(p, ref.get_shader_parameter(p))
	mat.set_shader_parameter("resonance", 0.3)
	for m in meshes:
		(m as MeshInstance3D).material_override = mat
		(m as MeshInstance3D).extra_cull_margin = 4.0
	var sc: float = H / maxf(box.size.y, 0.001)
	holder.add_child(model)
	model.scale = Vector3(sc, sc, sc * mod.DEPTH)
	model.position = Vector3(0, -box.position.y * sc, -(box.position.z + box.size.z * 0.5) * sc * mod.DEPTH)
	if pass_name == "wire":
		root.debug_draw = Viewport.DEBUG_DRAW_WIREFRAME
		disc.visible = false
	logf = FileAccess.open(out + "/" + tag + "_log.jsonl", FileAccess.WRITE)
	print("INFO pass ", pass_name, " t0 ", t0, " t1 ", t1, " w0 ", w0, " scale ", sc)

var lod_deco := {}
const LOD_ANCHORS := {"nose": Vector3(0.0, 0.05, 0.94), "wingl": Vector3(1.0, -0.2, -0.48), "wingr": Vector3(-1.0, -0.2, -0.46),
	"engine": Vector3(0.0, 0.12, -0.92), "cockpit": Vector3(0.0, 0.18, 0.25), "top": Vector3(0.0, 0.2, 0.0)}

## Mothership (lod_model.gd): wide flat ship, camera higher, bigger pedestal; instance uniforms drive the shader demos.
func setup_lod(world: Node3D, cm: CylinderMesh, tm: TorusMesh, disc: MeshInstance3D) -> void:
	var lm = load("res://scripts/lod_model.gd")
	cm.top_radius = 1.4
	cm.bottom_radius = 1.5
	tm.inner_radius = 1.43
	tm.outer_radius = 1.5
	var cpos := Vector3(0, 7.0, 10.0)
	cam.transform = Transform3D(Basis.looking_at(Vector3(0, 1.1, 0) - cpos, Vector3.UP), cpos)
	mesh_i = MeshInstance3D.new()
	mesh_i.mesh = lm.mesh()
	var code: String = lm.SHADER
	if pass_name != "lit" and FRAG.has(pass_name):
		code = code.substr(0, code.find("void fragment(){")) + FRAG[pass_name]
	mat = Vfx.material("lod_tt_" + pass_name, code, lm.params())
	mesh_i.material_override = mat
	mesh_i.extra_cull_margin = 4.0
	holder.add_child(mesh_i)
	var sc := 1.6
	mesh_i.scale = Vector3(sc, sc, sc)
	mesh_i.set_instance_shader_parameter("seed", 0.3)
	if pass_name == "lit" and OS.get_environment("LOD_DECO") == "1":
		lod_deco = lm.add_deco(mesh_i)
	if pass_name == "wire":
		root.debug_draw = Viewport.DEBUG_DRAW_WIREFRAME
		disc.visible = false
	logf = FileAccess.open(out + "/" + tag + "_log.jsonl", FileAccess.WRITE)
	print("INFO lod pass ", pass_name, " t0 ", t0, " t1 ", t1)

func lod_motion(t: float) -> Dictionary:
	var thr := ramp(t, 8.0, 8.6) * (1.0 - ramp(t, 10.0, 10.6))
	var clk := ramp(t, 10.8, 11.8) * (1.0 - ramp(t, 12.3, 13.2))
	var ph := (ramp(t, 13.8, 14.3) * (1.0 - ramp(t, 14.5, 15.0))) * 0.62
	var wr := ramp(t, 15.2, 15.8)
	if motion != "demo":
		thr = 0.0; clk = 0.0; ph = 0.0; wr = 0.0
	mesh_i.set_instance_shader_parameter("thrust", thr)
	mesh_i.set_instance_shader_parameter("cloak", clk)
	mesh_i.set_instance_shader_parameter("phase", ph)
	mesh_i.set_instance_shader_parameter("wreck", wr)
	for n in lod_deco.get("thrust", []):
		(n as GeometryInstance3D).set_instance_shader_parameter("power", thr)
	for n in lod_deco.get("all", []):
		(n as Node3D).visible = clk < 0.5 and ph < 0.5
	return {"thrust": thr, "cloak": clk, "phase": ph, "wreck": wr}

func ang_at(t: float) -> float:
	var a := A0 + (float(OS.get_environment("A0OFF")) if OS.get_environment("A0OFF") != "" else 0.0) + w0 * minf(t, DEC_A)
	if t > DEC_A:
		var L := DEC_B - DEC_A
		var u := clampf((t - DEC_A) / L, 0.0, 1.0)
		a += w0 * (minf(t, DEC_B) - DEC_A) + (W1 - w0) * L * (u - sin(PI * u) / PI) * 0.5
	if t > DEC_B:
		a += W1 * (t - DEC_B)
	return a

static func sm(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)

static func ramp(t: float, a: float, b: float) -> float:
	return sm((t - a) / (b - a))

## slow version of the game's throw gesture: arm swings forward (lean), a little to the side (lift)
static func cast_at(t: float, s: float, sd: float) -> Vector3:
	var u := t - s
	if u < 0.0 or u > 1.15:
		return Vector3.ZERO
	var k := sm(u / 0.3) if u < 0.3 else (1.0 if u < 0.75 else 1.0 - sm((u - 0.75) / 0.4))
	return Vector3(-1.45 * k, 0.0, 0.16 * k * sd)

var angel_box := AABB()
## Seraphiel: calm half-open wings while it spins, then a slow full spread, two flaps (feathers lag and fan out on
## the downstroke) and golden light in the cracks.
func angel_motion(t: float) -> Dictionary:
	var st := {"cl": Vector3.ZERO, "cr": Vector3.ZERO}
	if motion != "demo":
		return st
	var spread := 0.5 + 0.55 * ramp(t, 6.5, 7.9)
	var lift := 0.0
	var fan := 0.0
	var lag := 0.0
	var u := t - 8.1
	if u > 0.0 and u < 2.4:
		var ph := u / 1.2 * TAU          # two flaps, 1.2 s each
		var k := sm(u / 0.3) * (1.0 - sm((u - 2.0) / 0.4))
		spread -= k * 0.32 * (1.0 - cos(ph)) * 0.5
		lift = k * 0.18 * sin(ph)
		fan = k * maxf(0.0, sin(ph))     # downstroke = feathers spread like fingers
		lag = k * cos(ph)
	var back := -0.05 * ramp(t, 6.5, 7.9)
	mat.set_shader_parameter("wing_l", Vector4(spread, back, lift, 0.0))
	mat.set_shader_parameter("wing_r", Vector4(spread, back, lift, 0.0))
	mat.set_shader_parameter("feath_l", Vector4(0.25 * lag, 0.15 * lag, 0.25, 0.35 + 0.4 * absf(lag)))
	mat.set_shader_parameter("feath_r", Vector4(0.25 * lag, 0.15 * lag, 0.25, 0.35 + 0.4 * absf(lag)))
	mat.set_shader_parameter("fan_l", fan)
	mat.set_shader_parameter("fan_r", fan)
	mat.set_shader_parameter("stretch", ramp(t, 6.5, 7.6) * (1.0 - ramp(t, 8.0, 8.4)))
	var dv := ramp(t, 10.6, 11.4)
	mat.set_shader_parameter("divine", dv)
	mat.set_shader_parameter("breath", sin(t * 1.4))
	st["spread"] = spread
	st["fan"] = fan
	st["divine"] = dv
	return st

func apply_motion(t: float) -> Dictionary:
	mat.set_shader_parameter("anim_t", t)
	if model_name == "angel":
		return angel_motion(t)
	var st := {"cl": Vector3.ZERO, "cr": Vector3.ZERO}
	if motion != "demo":
		return st
	var cl := cast_at(t, 10.15, 1.0)
	var cr := cast_at(t, 10.95, -1.0)
	mat.set_shader_parameter("cast_l", cl)
	mat.set_shader_parameter("cast_r", cr)
	var palm := maxf(ramp(t, 10.3, 10.45) * (1.0 - ramp(t, 10.9, 11.1)), ramp(t, 11.1, 11.25) * (1.0 - ramp(t, 11.7, 11.9)))
	mat.set_shader_parameter("palm", palm)
	var fly := ramp(t, 12.0, 12.45) * (1.0 - ramp(t, 14.0, 14.6))
	mat.set_shader_parameter("fly", fly)
	mat.set_shader_parameter("legs", Vector2(0.0, fly * 1.6))
	mat.set_shader_parameter("arms", Vector2(0.0, fly * 1.2))
	mat.set_shader_parameter("cloth", Vector2(0.0, fly * 1.8))
	mat.set_shader_parameter("thrust", fly)
	mat.set_shader_parameter("flare", ramp(t, 12.05, 12.25) * (1.0 - ramp(t, 12.4, 12.9)) * 0.8)
	var ph := ramp(t, 14.75, 15.1) * (1.0 - ramp(t, 15.25, 15.75))
	mat.set_shader_parameter("phase", ph)
	mat.set_shader_parameter("resonance", 0.3 + 0.7 * maxf(palm, fly))
	st["cl"] = cl
	st["cr"] = cr
	st["fly"] = fly
	st["palm"] = palm
	st["phase"] = ph
	return st

## palm position in mesh space after the arm deformation (same rotations as the shader, see lattice.gd)
static func palm_model(sd: float, cs: Vector3) -> Vector3:
	var sh := Vector3(sd * 0.2, 0.42, 0.0)
	var q := Vector3(sd * 0.32, -0.05, 0.03) - sh
	q = q.rotated(Vector3.BACK, cs.z).rotated(Vector3.RIGHT, cs.x).rotated(Vector3.UP, cs.y)
	return q + sh

func _process(dt: float) -> bool:
	clock += dt
	frame += 1
	pivot.rotation.y = deg_to_rad(ang_at(clock))
	if model_name == "lod":
		holder.position.y = 1.15 + sin(clock * 1.3) * 0.08
		var st2 := lod_motion(clock)
		var rec2 := {"f": frame, "t": snappedf(clock, 0.0001), "cfx": 0.0, "cfz": 0.0, "cz": 1.0, "ang": snappedf(ang_at(clock), 0.01)}
		var xf2 := mesh_i.global_transform
		for k in LOD_ANCHORS:
			var s3 := cam.unproject_position(xf2 * (LOD_ANCHORS[k] as Vector3))
			rec2[k + "x"] = snappedf(s3.x, 0.1)
			rec2[k + "y"] = snappedf(s3.y, 0.1)
		for k in st2:
			rec2[k] = snappedf(float(st2[k]), 0.001)
		logf.store_line(JSON.stringify(rec2))
		return clock >= t1
	holder.position.y = 0.5 + sin(clock * 1.6) * 0.07          # he never stands: always hovering
	var st := apply_motion(clock)
	var rec := {"f": frame, "t": snappedf(clock, 0.0001), "cfx": 0.0, "cfz": 0.0, "cz": 1.0, "ang": snappedf(ang_at(clock), 0.01)}
	var xf := mesh_i.global_transform
	if model_name == "angel":
		var bx := angel_box
		for k in ANGEL_ANCHORS:
			var q: Vector3 = ANGEL_ANCHORS[k]
			var s4 := cam.unproject_position(xf * (bx.position + bx.size * q))
			rec[k + "x"] = snappedf(s4.x, 0.1)
			rec[k + "y"] = snappedf(s4.y, 0.1)
		for k in st:
			if not (st[k] is Vector3):
				rec[k] = snappedf(float(st[k]), 0.001)
		logf.store_line(JSON.stringify(rec))
		return clock >= t1
	for k in ANCHORS:
		var s := cam.unproject_position(xf * (ANCHORS[k] as Vector3))
		rec[k + "x"] = snappedf(s.x, 0.1)
		rec[k + "y"] = snappedf(s.y, 0.1)
	for sd in [1.0, -1.0]:
		var cs: Vector3 = st["cl"] if sd > 0.0 else st["cr"]
		var s2 := cam.unproject_position(xf * palm_model(sd, cs))
		var nm := "palml" if sd > 0.0 else "palmr"
		rec[nm + "x"] = snappedf(s2.x, 0.1)
		rec[nm + "y"] = snappedf(s2.y, 0.1)
	for k in ["fly", "palm", "phase"]:
		if st.has(k):
			rec[k] = snappedf(float(st[k]), 0.001)
	logf.store_line(JSON.stringify(rec))
	return clock >= t1

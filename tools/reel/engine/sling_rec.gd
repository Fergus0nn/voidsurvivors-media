extends SceneTree
## Cloud render driver: scripted gravity-slingshot flight around Saturn with the REAL game physics.
## Args after "--": <out_dir> <tag> <mode orbit|bonk> <margin> <laps>
## The steering only replaces the keyboard (game.test_input); the camera is directed by CamNode (runs after the game).
var game: Node
var clock := 0.0
var step := 0
var out := "."
var tag := "sling"
var mode := "orbit"
var R := 1.0
var laps := 1.5
var t0 := 0.0
var phase := "settle"
var a_prev := 0.0
var ang := 0.0
var exit_dir := Vector3.ZERO
var t_exit := -1.0
var t_orbit := -1.0
var t_max := -1.0
var logf: FileAccess
var frame := 0
var cam_focus := Vector3.ZERO
var cam_zoom := 1.0
var cam_ready := false
var done := false

class CamNode extends Node:
	var drv
	func _process(dt: float) -> void:
		drv.cam_update(dt)

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: out = a[0]
	if a.size() > 1: tag = a[1]
	if a.size() > 2: mode = a[2]
	if a.size() > 3: R = float(a[3])
	if a.size() > 4: laps = float(a[4])
	game = (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(game)
	var cn := CamNode.new()
	cn.drv = self
	cn.process_priority = 1000
	root.add_child(cn)
	logf = FileAccess.open(out + "/" + tag + "_log.jsonl", FileAccess.WRITE)

func hide_hud() -> void:
	for c in game.get_children():
		if c is CanvasLayer and (c as CanvasLayer).layer != 0:
			(c as CanvasLayer).visible = false

func keep_calm() -> void:
	game.xp = 0
	game.xp_goal = 99999999
	game.next_horde_t = 1.0e9
	game.ev_next = 1.0e9
	game.next_boss_t = 1.0e9
	game.hp = game.max_hp
	game.barrier = 1.0e9
	if game.ev_name != "":
		game.end_event(true)

func _process(dt: float) -> bool:
	clock += dt
	frame += 1
	match step:
		0:
			if clock > 0.3:
				game.steam_ok = false
				step = 1
		1:
			if clock > 0.8:
				game.skin = 1
				seed(777)
				game.rng.seed = 777
				game.start_game()
				hide_hud()
				var C: Vector3 = game.Z_SATURN
				if mode == "bonk":
					game.player.position = C + Vector3(-3.0, 0, 40)
					game.velocity = Vector3(0, 0, -1) * game.speed
				else:
					game.player.position = C + Vector3(-34, 0, 20)
					game.velocity = Vector3(1, 0, -0.55).normalized() * game.speed
				game.gvel = Vector3.ZERO
				game.sling = 0.0
				for i in 6:
					var aa := TAU * float(i) / 6.0
					game.spawn_enemy("stin", game.player.position + Vector3(cos(aa), 0, sin(aa)) * randf_range(8.0, 12.0))
				cam_focus = game.player.position
				cam_zoom = 1.0
				cam_ready = true
				t0 = clock
				phase = "approach"
				step = 2
		2:
			keep_calm()
			hide_hud()
			drive(clock - t0)
	return done

func drive(t: float) -> void:
	var C: Vector3 = game.Z_SATURN
	var p: Vector3 = game.player.position
	var d := Vector3.ZERO
	if mode == "bonk":
		d = Vector3(0, 0, -1)                      # straight at the planet, no sideways component
		game.test_input = d if t < 2.42 else Vector3.ZERO   # let go right at the impact: just the bounce, no sliding
		return
	var O := Vector3(C.x, 0, C.z + 1.70)          # centre of the solid oval Saturn shows on the flight plane
	var A := 9.5 + R
	var B := 12.47 + R                            # R = margin outside the solid oval
	var q := Vector2((p.x - O.x) / A, (p.z - O.z) / B)
	var qn := q.length()
	var th := atan2(q.y, q.x)
	var tang := Vector3(-A * sin(th), 0, B * cos(th)).normalized()
	var nout := Vector3(cos(th) / A, 0, sin(th) / B).normalized()
	if phase == "approach":
		var tp := O
		if qn > 1.0:
			var aa := acos(clampf(1.0 / qn, -1.0, 1.0))
			tp = O + Vector3(cos(th + aa) * A, 0, sin(th + aa) * B)
		d = (tp - p)
		d.y = 0.0
		d = d.normalized()
		if t > 0.6 and qn < 1.08:
			phase = "orbit"
			t_orbit = t
			a_prev = th
	elif phase == "orbit":
		var e := qn - 1.0
		d = (tang - nout * e * 4.0).normalized()
		ang += wrapf(th - a_prev, -PI, PI)
		a_prev = th
		if t_max < 0.0 and game.sling >= game.speed * 1.59:
			t_max = t
		var vel: Vector3 = game.velocity + game.gvel
		var vdir := vel.normalized()
		if absf(ang) >= laps * TAU and vdir.z < -0.75:
			phase = "exit"
			exit_dir = Vector3(vdir.x, 0, vdir.z).normalized()
			t_exit = t
	else:
		d = exit_dir
	game.test_input = d

func cam_update(dt: float) -> void:
	if not cam_ready:
		return
	var t := clock - t0
	var C: Vector3 = game.Z_SATURN
	var p: Vector3 = game.player.position
	var want_f := p
	var want_z := 1.0
	if mode == "bonk":
		want_f = p.lerp(C, 0.25)
		want_z = 1.15
	elif phase == "approach":
		want_f = p.lerp(C, clampf((t - 1.2) / 2.0, 0.0, 1.0) * 0.45)
		want_z = lerpf(1.0, 1.55, clampf((t - 1.0) / 2.2, 0.0, 1.0))
	elif phase == "orbit":
		want_f = p.lerp(C, 0.5)
		want_z = 1.6
	else:
		var k := clampf((t - t_exit) / 1.6, 0.0, 1.0)
		want_f = p.lerp(C, 0.5 * (1.0 - k)) + exit_dir * 3.0 * k
		want_z = lerpf(1.6, 1.05, k)
	var s := clampf(dt * 2.6, 0.0, 1.0)
	cam_focus = cam_focus.lerp(want_f, s)
	cam_zoom = lerpf(cam_zoom, want_z, clampf(dt * 2.0, 0.0, 1.0))
	var cam: Camera3D = game.camera
	cam.position = cam_focus + game.CAM_OFFSET * cam_zoom
	cam.look_at(cam.position - game.CAM_OFFSET * cam_zoom, Vector3.UP)
	# log AFTER the camera is final for this frame (screen coords match the rendered image)
	var sp := cam.unproject_position(C)
	var se := cam.unproject_position(C + Vector3(9.5, 0, 0))
	var pp := cam.unproject_position(p)
	var vel: Vector3 = game.velocity + game.gvel
	var pv := cam.unproject_position(p + vel.normalized() * 3.0)
	var rec := {"f": frame, "t": snappedf(t, 0.0001), "phase": phase, "px": p.x, "pz": p.z,
		"r": snappedf(Vector3(p.x - C.x, 0, p.z - C.z).length(), 0.01),
		"sling": snappedf(100.0 * game.sling / maxf(game.speed, 1.0), 0.1), "kms": roundi(game.real_speed * game.KMS_PER_UNIT),
		"sx": snappedf(sp.x, 0.1), "sy": snappedf(sp.y, 0.1), "sr": snappedf(sp.distance_to(se), 0.1),
		"hx": snappedf(pp.x, 0.1), "hy": snappedf(pp.y, 0.1), "dx": snappedf(pv.x - pp.x, 0.1), "dy": snappedf(pv.y - pp.y, 0.1),
		"ang": snappedf(ang, 0.01), "t_orbit": t_orbit, "t_max": t_max, "t_exit": t_exit, "foes": game.foes.size()}
	logf.store_line(JSON.stringify(rec))
	if (mode == "bonk" and t > 4.0) or (phase == "exit" and t - t_exit > 3.5) or t > 30.0:
		logf.close()
		done = true

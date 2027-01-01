extends SceneTree
## Cloud render driver for "explainer" scenes (real game, real physics, HUD hidden, directed camera, per-frame log).
## Args after "--": <out_dir> <tag> <mode> [p1] [p2]
## Modes: boss (leap into the future at the black hole -> YOUR OTHER SELF -> phases -> shatter)
var game: Node
var clock := 0.0
var step := 0
var out := "."
var tag := "scene"
var mode := "boss"
var p1 := 0.0
var p2 := 0.0
var t0 := 0.0
var logf: FileAccess
var frame := 0
var cam_focus := Vector3.ZERO
var cam_zoom := 1.0
var cam_ready := false
var done := false
var st := {}                 # per-mode state

class CamNode extends Node:
	var drv
	func _process(dt: float) -> void:
		drv.cam_update(dt)

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: out = a[0]
	if a.size() > 1: tag = a[1]
	if a.size() > 2: mode = a[2]
	if a.size() > 3: p1 = float(a[3])
	if a.size() > 4: p2 = float(a[4])
	game = (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(game)
	var cn := CamNode.new()
	cn.drv = self
	cn.process_priority = 1000
	root.add_child(cn)
	logf = FileAccess.open(out + "/" + tag + "_log.jsonl", FileAccess.WRITE)
	# hero mode extras (env): DASHES="2.0,3.9" scripted dashes, ZOOM=0.5 camera zoom, NOPAUSE=1 keep moving
	var ds := OS.get_environment("DASHES")
	st["dashes"] = [] if ds == "" else Array(ds.split(",")).map(func(x): return float(x))
	st["zoom"] = float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 0.62
	st["nopause"] = OS.get_environment("NOPAUSE") == "1"
	st["dash_done"] = []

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
	if mode != "vac" and mode != "colossus":
		game.hp = game.max_hp
	game.barrier = 1.0e9
	if game.ev_name != "" and mode != "storm" and OS.get_environment("RPLAN") != "gold":
		game.end_event(true)

func flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0, v.z)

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
				game.skin = int(p1) if (mode == "hero" or mode == "ronin") else (int(OS.get_environment("SKIN")) if OS.get_environment("SKIN") != "" else 1)
				seed(777)
				game.rng.seed = 777
				game.start_game()
				hide_hud()
				setup()
				cam_focus = game.player.position
				cam_ready = true
				t0 = clock
				step = 2
		2:
			keep_calm()
			hide_hud()
			drive(clock - t0)
	return done

# ------------------------------------------------------------------ setup / drive per mode
func setup() -> void:
	seed(int(envf("SEED", 777.0)))       # deterministic randf() in the drivers (same run every time)
	game.gvel = Vector3.ZERO
	game.sling = 0.0
	if mode == "ronin":
		var r0 := Vector3(-60, 0, 60)
		game.player.position = r0
		game.velocity = Vector3.ZERO
		st["c0"] = r0
		cam_zoom = st["zoom"]
		cam_focus = r0 + Vector3(0, envf("FOCH", 2.6), 0)
	if mode == "hero":
		var c0 := Vector3(-60, 0, 60)
		if OS.get_environment("C0") != "":
			var cc := OS.get_environment("C0").split(",")
			c0 = Vector3(float(cc[0]), 0, float(cc[1]))
		game.player.position = c0
		game.velocity = Vector3.ZERO
		for i in 10:
			var aa := TAU * float(i) / 10.0
			game.spawn_enemy("stin", c0 + Vector3(cos(aa), 0, sin(aa)) * 9.0)
		st["c0"] = c0
		cam_zoom = st["zoom"]
	if mode == "nova":
		var Nc: Vector3 = flat(game.Z_NOVA)
		var nd0 := Vector3(0, 0, 1)
		game.player.position = Nc + nd0 * 66.0
		game.velocity = Vector3.ZERO
		cam_zoom = float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 2.2
		game.nova_set_phase("proto", false)
		Engine.time_scale = float(OS.get_environment("TS")) if OS.get_environment("TS") != "" else 3.0
		st["nx_extra"] = float(OS.get_environment("NX")) if OS.get_environment("NX") != "" else 0.25
		st["boom_ts"] = float(OS.get_environment("BOOMTS")) if OS.get_environment("BOOMTS") != "" else 0.5
		st["ts"] = Engine.time_scale
	if mode == "worm":
		var Aw: Vector3 = flat(game.Z_PORTAL_A)
		var wd3 := Vector3(0, 0, 1)
		if OS.get_environment("HDIR") != "":
			var hd3 := OS.get_environment("HDIR").split(",")
			wd3 = Vector3(float(hd3[0]), 0, float(hd3[1])).normalized()
		game.player.position = Aw + wd3 * 26.0
		game.velocity = Vector3.ZERO
		st["wd"] = wd3
		cam_zoom = float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 0.95
		for i in 10:
			var a5 := TAU * float(i) / 10.0
			game.spawn_enemy("stin", Aw + wd3 * 26.0 + Vector3(cos(a5), 0, sin(a5)) * randf_range(9.0, 14.0))
	if mode == "ship":
		var c1 := Vector3.ZERO
		if OS.get_environment("C0") != "":
			var cc1 := OS.get_environment("C0").split(",")
			c1 = Vector3(float(cc1[0]), 0, float(cc1[1]))
		game.player.position = c1
		game.velocity = Vector3.ZERO
		st["c0"] = c1
		cam_zoom = float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 1.3
	if mode == "void":
		var Vc: Vector3 = flat(game.Z_VOID)
		game.player.position = Vc + Vector3(0, 0, 1) * (float(game.VOID_R) + (float(OS.get_environment("VEDGE")) if OS.get_environment("VEDGE") != "" else 10.0))
		game.velocity = Vector3.ZERO
		cam_zoom = (float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 1.2)
		game.void_spawn_t = 0.4      # the game's own shadow spawn, just fired early once the dark takes over
	if mode == "quasar":
		var Qc: Vector3 = flat(game.Z_QUASAR)
		game.player.position = Qc + Vector3(0, 0, 1) * (float(OS.get_environment("QR")) if OS.get_environment("QR") != "" else 34.0)
		game.velocity = Vector3.ZERO
		cam_zoom = float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 2.0
		game.quasar_angle = float(OS.get_environment("QA0")) if OS.get_environment("QA0") != "" else -1.7
		st["qa0"] = game.quasar_angle
	if mode == "mag":
		var Mc: Vector3 = flat(game.Z_MAGNETAR)
		var mdir := Vector3(0, 0, 1)
		game.player.position = Mc + mdir * 22.0
		game.velocity = Vector3.ZERO
		cam_zoom = float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 1.25
		for i in 22:
			var a4 := TAU * float(i) / 22.0
			game.spawn_enemy("stin", Mc + Vector3(cos(a4), 0, sin(a4)) * randf_range(14.0, 30.0))
	if mode == "white":
		var Wc: Vector3 = flat(game.Z_WHITE)
		var wdir := Vector3(0, 0, 1)
		if OS.get_environment("HDIR") != "":
			var wd2 := OS.get_environment("HDIR").split(",")
			wdir = Vector3(float(wd2[0]), 0, float(wd2[1])).normalized()
		game.player.position = Wc + wdir * 44.0
		game.velocity = -wdir * 4.0
		st["wdir"] = wdir
		cam_zoom = float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 1.15
		for i in 14:
			var a3 := TAU * float(i) / 14.0
			game.spawn_enemy("stin", Wc + Vector3(cos(a3), 0, sin(a3)) * randf_range(14.0, 24.0))
	if mode == "storm":
		var cs0 := Vector3(envf("SX", -60.0), 0, envf("SZ", 60.0))
		game.player.position = cs0
		game.velocity = Vector3.ZERO
		st["c0"] = cs0
		cam_focus = cs0
		cam_zoom = envf("ZOOM", 1.7)
		for n in game.get_tree().get_nodes_in_group("zone_label"):
			(n as Node3D).visible = false
	if mode == "vac" or mode == "cards":
		var cv := Vector3(envf("VX", -60.0), 0, envf("VZ", 60.0)) if mode == "vac" else Vector3(envf("KX", -60.0), 0, envf("KZ", 60.0))
		game.player.position = cv
		game.velocity = Vector3.ZERO
		st["c0"] = cv
		cam_focus = cv
		cam_zoom = envf("ZOOM", 1.25 if mode == "vac" else 1.8)
		for n in game.get_tree().get_nodes_in_group("zone_label"):
			(n as Node3D).visible = false
	if mode == "colossus":
		var hz0: Vector3 = flat(game.levi_heart_pos)
		var dirc := Vector3(envf("LCX", 0.0), 0, envf("LCZ", 1.0)).normalized()
		# which way the colossus eye looks (world, horizontal) -> camera / hero can come from that side
		var eo := Vector3(0, 0, 1)
		if game.levi_eye != null and is_instance_valid(game.levi_eye) and game.levi_root != null:
			var loc: Vector3 = game.levi_eye.position - Vector3(0, -1.0, 19.0)
			eo = game.levi_root.global_transform.basis * loc
			eo.y = 0.0
			eo = eo.normalized()
		st["eyeyaw"] = atan2(eo.x, eo.z)
		if envf("LEYE", 0.0) > 0.5:
			dirc = eo.rotated(Vector3.UP, deg_to_rad(envf("LDIRADD", 0.0)))
		var start := hz0 + dirc * envf("LCD", 62.0)
		game.player.position = start
		game.velocity = Vector3.ZERO
		st["c0"] = start
		st["heartp"] = hz0
		cam_focus = start.lerp(hz0, 0.4)
		cam_zoom = envf("ZOOM", 2.0)
		for n in game.get_tree().get_nodes_in_group("zone_label"):
			(n as Node3D).visible = false
	if mode == "ny":
		var cn := Vector3(envf("NX", -60.0), 0, envf("NZ", 60.0))
		game.player.position = cn + Vector3(envf("NHX", 0.0), 0, envf("NHZ", 14.0))
		game.velocity = Vector3.ZERO
		st["c0"] = cn
		cam_focus = cn + Vector3(0, 0, envf("NFZ", 3.0))
		cam_zoom = envf("ZOOM", 1.15)
		for n in game.get_tree().get_nodes_in_group("zone_label"):
			(n as Node3D).visible = false
	if mode == "bhq":
		var Hq: Vector3 = game.Z_HOLE
		# hrdina daleko stranou (mimo dosah zpomalení času < 30 m a mimo záběr)
		game.player.position = flat(Hq) + Vector3(envf("QPX", 95.0), 0, envf("QPZ", 0.0))
		game.velocity = Vector3.ZERO
		cam_focus = Hq + Vector3(0, 1.5, 0)
		cam_zoom = envf("ZOOM", 2.0)
		for n in game.get_tree().get_nodes_in_group("zone_label"):
			(n as Node3D).visible = false
	if mode == "levi":
		var c0 := Vector3.ZERO
		if OS.get_environment("C0") != "":
			var cc0 := OS.get_environment("C0").split(",")
			c0 = Vector3(float(cc0[0]), 0, float(cc0[1]))
		game.player.position = c0
		game.velocity = Vector3.ZERO
		st["c0"] = c0
		cam_zoom = float(OS.get_environment("ZOOM")) if OS.get_environment("ZOOM") != "" else 1.9
	if mode == "hole":
		var Hh: Vector3 = flat(game.Z_HOLE)
		var dir := Vector3(0.55, 0, -0.835).normalized()
		if OS.get_environment("HDIR") != "":
			var hd := OS.get_environment("HDIR").split(",")
			dir = Vector3(float(hd[0]), 0, float(hd[1])).normalized()
		game.player.position = Hh + dir * 48.0
		game.velocity = -dir * 4.0
		st["hdir"] = dir
		cam_zoom = 1.5
		for i in 9:
			var a2 := TAU * float(i) / 9.0
			game.spawn_enemy("stin", game.player.position + Vector3(cos(a2), 0, sin(a2)) * 10.0)
	if mode == "boss":
		var H: Vector3 = game.Z_HOLE
		var away := Vector3(-H.x, 0, -H.z).normalized()
		game.player.position = H + away * 14.0          # where the hole drops you after the safe dimension
		game.velocity = away * 4.0
		st["away"] = away
		cam_zoom = 1.15

func find_boss() -> Dictionary:
	for i in game.foes.size():
		var e: Dictionary = game.foes[i]
		if str(e.get("variant", "")) == "mirror":
			st["boss_i"] = i
			return e
	return {}

func drive(t: float) -> void:
	if mode == "nova":
		drive_nova(t)
	elif mode == "quasar":
		drive_quasar(t)
	elif mode == "void":
		drive_void(t)
	elif mode == "worm":
		drive_worm(t)
	elif mode == "ship":
		drive_ship(t)
	elif mode == "mag":
		drive_mag(t)
	elif mode == "white":
		drive_white(t)
	elif mode == "levi":
		if OS.get_environment("LPLAN") == "cobra":
			drive_cobra(t)
		elif OS.get_environment("LPLAN") == "four":
			drive_four(t)
		elif OS.get_environment("LPLAN") == "final":
			drive_final(t)
		else:
			drive_levi(t)
	elif mode == "hole":
		drive_hole(t)
	elif mode == "bhq":
		drive_bhq(t)
	elif mode == "ny":
		drive_ny(t)
	elif mode == "storm":
		drive_storm(t)
	elif mode == "vac":
		drive_vac(t)
	elif mode == "cards":
		drive_cards(t)
	elif mode == "colossus":
		drive_colossus(t)
	elif mode == "boss":
		drive_boss(t)
	elif mode == "ronin":
		drive_ronin(t)
	elif mode == "hero":
		var c0: Vector3 = st["c0"]
		if game.foes.size() < 10 and t > 0.6:
			var aa := randf() * TAU
			game.spawn_enemy("stin", game.player.position + Vector3(cos(aa), 0, sin(aa)) * 11.0)
		var rel := flat(game.player.position) - c0
		var ang := atan2(rel.z, rel.x) + 0.8
		var want := c0 + Vector3(cos(ang), 0, sin(ang)) * 5.0 - flat(game.player.position)
		game.test_input = want.normalized() if (t > 0.5 and (st["nopause"] or t < 2.6 or t > 3.6)) else Vector3.ZERO
		for d in st["dashes"]:
			if t >= float(d) and not (st["dash_done"] as Array).has(d):
				(st["dash_done"] as Array).append(d)
				game.try_dash()
				st["dash_at"] = t

## Void Ronin (Kage'thal): calm with the katana sheathed (X-ray anatomy), a ring of shadows -> the first quickdraw
## in deep slow motion, real-speed slashing + one void-cut dash, nobody left -> he sheathes the katana (half speed).
## env: RWAVE (s, wave), RSTOP (s, no more shadows), RSLOW (time scale of the first draw), RSLOWLEN (game s of it)
func envf(k: String, d: float) -> float:
	return float(OS.get_environment(k)) if OS.get_environment(k) != "" else d

## Void Cut ("průsek prázdnotou"): a pack of shadows on a line, the ronin dashes through them in slow motion,
## nothing happens for 0.35 s, then the rift opens along his path. Events: wave, cut, rift (+ kills per frame).
func drive_cut(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	game.aim_mode = 0
	game.mouse_aim = false
	var p := flat(game.player.position)
	if not st.has("wave") and game.foes.size() > 0:
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
	var dd := OS.get_environment("CDIR").split(",") if OS.get_environment("CDIR") != "" else PackedStringArray(["1", "-0.25"])
	var cdir := Vector3(float(dd[0]), 0, float(dd[1])).normalized()
	var lat_v := Vector3(-cdir.z, 0, cdir.x)
	if t > envf("CW", 2.0) and not st.has("wave"):
		st["wave"] = t
		st["cam_fix"] = p + cdir * envf("CFIX", 3.0)       # kamera drží celou dráhu průseku (smečka + hrdina)
		var n := int(envf("CN", 12))
		for i in n:
			var along := envf("CA0", 1.6) + float(i) * envf("CSTEP", 0.42)
			var lat := sin(float(i) * 2.399) * envf("CLAT", 1.1)
			game.spawn_enemy("stin", p + cdir * along + lat_v * lat)
	var tc := float(st["wave"]) + envf("CDELAY", 0.12) if st.has("wave") else 1.0e9
	# žádné automatické tasení, dokud se trhlina nerozevře – smečku má rozseknout průsek, ne první sek
	if not (st.has("rift") and t > float(st["rift"]) + 0.3):
		game.shot_clock = maxf(float(game.shot_clock), 0.5)
	var dir := Vector3.ZERO
	if t > tc - 0.1 and t < tc + 0.25:
		dir = cdir
	game.test_input = dir
	if t > tc and not st.has("cut"):
		st["cut"] = t
		st["cut_from"] = [p.x, p.z]
		game.try_dash()
	if st.has("cut") and not st.has("rift") and game.void_cuts.is_empty() and t > float(st["cut"]) + 0.3:
		st["rift"] = t
	var ts := 1.0
	if st.has("wave") and t > tc - envf("CPRE", 0.06) and not (st.has("rift") and t > float(st["rift"]) + envf("CPOST", 0.5)):
		ts = envf("CSLOW", 0.15)
	Engine.time_scale = ts

## Lone Wanderer (skin 2): five crystals = his ammo. One shadow -> one scripted throw in deep slow motion, the empty
## slot regrows from dark matter (lattice.gd _update_ring), then a ring of shadows for real-speed rapid fire.
## Events: wave, fired, throw1, regrown, wave2.
func drive_crystal(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	game.aim_mode = 0
	game.mouse_aim = false
	game.test_input = Vector3.ZERO
	var p := flat(game.player.position)
	if not st.has("wave") and game.foes.size() > 0:
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
	var w1 := envf("XW1", 3.0)
	if t > w1 and not st.has("wave"):
		st["wave"] = t
		var a0 := envf("XA0", 2.6)
		game.spawn_enemy("stin", p + Vector3(cos(a0), 0, sin(a0)) * envf("XR0", 7.0))
	var tf := w1 + envf("XFIRE", 0.5)
	if t < tf:
		game.shot_clock = maxf(float(game.shot_clock), 0.3)
	elif not st.has("fired"):
		st["fired"] = t
		game.shot_clock = 0.0
	if game.lattice != null:
		var lt = game.lattice
		var mn := 1.0
		for c in lt.crystals:
			mn = minf(mn, float(c["form"]))
		if st.has("fired") and not st.has("throw1") and mn < 0.05:
			st["throw1"] = t
		if st.has("throw1") and not st.has("regrown") and mn > 0.99:
			st["regrown"] = t
	if st.has("regrown") and not st.has("wave2") and t > float(st["regrown"]) + envf("XW2", 0.5):
		st["wave2"] = t
		var n2 := int(envf("XN2", 9))
		for i in n2:
			var aa := TAU * float(i) / float(n2) + 0.3
			game.spawn_enemy("stin", p + Vector3(cos(aa), 0, sin(aa)) * envf("XR2", 9.0))
	var ts := 1.0
	if t > tf - envf("XPRE", 0.1) and not (st.has("regrown") and t > float(st["regrown"]) + envf("XPOST", 0.25)):
		ts = envf("XSLOW", 0.12)
	Engine.time_scale = ts

## Seraphiel (skin 1) holds her ground: a ring of shadows closes in, the scythe (360°) mows the front row and her
## nova (game timer, every 5 s, 8 m) wipes the ring; two waves, engine slow motion around both novas.
## Events: wave1, wave2, nova1, nova2 (frames where the kill count jumps).
func drive_horde(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	game.aim_mode = 0
	game.mouse_aim = false
	game.test_input = Vector3.ZERO
	var p := flat(game.player.position)
	if not st.has("wave1") and game.foes.size() > 0:
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
	for w in [[1, envf("HW1", 1.0), int(envf("HN1", 60))], [2, envf("HW2", 6.0), int(envf("HN2", 48))]]:
		var key := "wave%d" % int(w[0])
		if t > float(w[1]) and not st.has(key):
			st[key] = t
			var n: int = w[2]
			for i in n:
				var aa := TAU * float(i) / float(n) + randf() * 0.15
				var rr := randf_range(envf("HR0", 9.0), envf("HR1", 17.0))
				game.spawn_enemy("stin", p + Vector3(cos(aa), 0, sin(aa)) * rr)
	# kill jumps of 8+ in one frame = nova
	var kills := int(game.kills)
	var pk := int(st.get("pk", 0))
	if kills - pk >= 8:
		var nn := 1 if not st.has("nova1") else 2
		if not st.has("nova%d" % nn):
			st["nova%d" % nn] = t
	st["pk"] = kills
	var ts := 1.0
	for w2 in [[envf("HS1", 4.85), envf("HS1E", 5.45)], [envf("HS2", 9.85), envf("HS2E", 10.45)]]:
		if t > float(w2[0]) and t < float(w2[1]):
			ts = envf("HSLOW", 0.25)
	Engine.time_scale = ts

## GOLD RUSH: the golden horde event (14 golden ghosts that flee) with Kage'thal: he chases the nearest ghost and
## Void-Cuts toward it when it is within GDASH m (dash ready); the first cuts run in slow motion.
## Events: gold (event start), cut1..cutN, all (every ghost caught).
func drive_gold(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	game.aim_mode = 0
	game.mouse_aim = false
	var p := flat(game.player.position)
	if not st.has("gold") and game.foes.size() > 0:
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
	if t > envf("GW", 0.8) and not st.has("gold"):
		st["gold"] = t
		game.start_event("zlato")
	var d := Vector3.ZERO
	var best := 1.0e9
	var tgt := Vector3.ZERO
	var tv := Vector3.ZERO
	for e2 in game.foes:
		if String(e2.get("kind", "")) != "zlato":
			continue
		var q := flat((e2["node"] as Node3D).position)
		var dd := q.distance_to(p)
		if dd < best:
			best = dd
			tgt = q
			tv = e2.get("vel", Vector3.ZERO)
	st["gnear"] = best
	if best < 1.0e8 and t > envf("GGO", 1.2):
		var lead := tgt + Vector3(tv.x, 0, tv.z) * clampf(best / 30.0, 0.0, 0.6)
		d = (lead - p).normalized()
		var nc := int(st.get("ncut", 0))
		if best < envf("GDASH", 9.0) and float(game.dash_cd) <= 0.0 and float(game.dash_t) < 0.0 and t > float(st.get("lastcut", -9.0)) + 0.6:
			nc += 1
			st["ncut"] = nc
			st["cut%d" % nc] = t
			st["lastcut"] = t
			game.test_input = d
			game.try_dash()
	if st.has("gold") and not st.has("all") and game.ev_name == "" and t > float(st["gold"]) + 2.0:
		st["all"] = t
	game.test_input = d
	var ts := 1.0
	for k in [1, 2]:
		if st.has("cut%d" % k) and t < float(st["cut%d" % k]) + envf("GSLOWLEN", 0.75):
			ts = envf("GSLOW", 0.25)
	Engine.time_scale = ts

func drive_ronin(t: float) -> void:
	if OS.get_environment("RPLAN") == "gold":
		drive_gold(t)
		return
	if OS.get_environment("RPLAN") == "horde":
		drive_horde(t)
		return
	if OS.get_environment("RPLAN") == "cut":
		drive_cut(t)
		return
	if OS.get_environment("RPLAN") == "crystal":
		drive_crystal(t)
		return
	var iai = game.iaido
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9          # jen naše stíny, žádné běžné nepřátele
	# štít (bariéra z keep_calm) a kruh dosahu by zblízka zakryly postavu – ve vrstvách kamery je schováme
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	var p := flat(game.player.position)
	# míření automaticky na nejbližšího (jako v nastavení hry) – jinak by mířil na kurzor myši v xvfb
	game.aim_mode = 0
	game.mouse_aim = false
	# před vlnou žádní nepřátelé: hrdina by se k nim otočil zády ke kameře
	if not st.has("wave") and game.foes.size() > 0:
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
	if t > envf("RWAVE", 3.5) and not st.has("wave"):
		st["wave"] = t
		# první stín blíž a šikmo před hrdinou (vlevo dole): tasí k němu, takže je vidět levý bok s pochvou
		var a0 := envf("RA0", 2.79)
		game.spawn_enemy("stin", p + Vector3(cos(a0), 0, sin(a0)) * envf("RNEAR", 4.0))
		for i in 6:
			var aa := a0 + TAU * float(i + 1) / 7.0
			game.spawn_enemy("stin", p + Vector3(cos(aa), 0, sin(aa)) * envf("RRING", 6.5))
	if st.has("wave") and not st.has("stop") and t > float(st["wave"]) + 1.2 and game.foes.size() < 6:
		var ab := randf() * TAU
		game.spawn_enemy("stin", p + Vector3(cos(ab), 0, sin(ab)) * 8.5)
	if t > envf("RSTOP", 8.0) and not st.has("stop"):
		st["stop"] = t
	var ts := 1.0
	if iai != null:
		if float(iai.draw_t) >= 0.0 and not st.has("draw1"):
			st["draw1"] = t
		# zpomalení začne kousek PŘED prvním tasením (stíny jsou hned na dosah, tasí se ~0.2 s po vlně)
		var s0 := envf("RWAVE", 3.5) + envf("RPRE", -0.05)
		if t >= s0 and t < s0 + envf("RSLOWLEN", 0.55):
			ts = envf("RSLOW", 0.1)
			if not st.has("slow_start"):
				st["slow_start"] = t
		elif st.has("slow_start") and not st.has("slow_end"):
			st["slow_end"] = t
		if int(iai.sword_state) == 2:
			if not st.has("sheathe"):
				st["sheathe"] = t
			ts = envf("RSHEATHE", 0.5)
		if st.has("sheathe") and int(iai.sword_state) == 0 and not st.has("sheathed"):
			st["sheathed"] = t
	Engine.time_scale = ts
	var t_dash := (float(st["slow_end"]) + envf("RDASH", 1.4)) if st.has("slow_end") else 1.0e9
	var dir := Vector3.ZERO
	if t > t_dash - 0.15 and t < t_dash + 0.3:
		var dd := OS.get_environment("RDIR").split(",") if OS.get_environment("RDIR") != "" else PackedStringArray(["1", "-0.35"])
		dir = Vector3(float(dd[0]), 0, float(dd[1])).normalized()
	# po boji se krátce pohne ke kameře (šikmo vlevo), ať zasouvání katany ukáže zepředu s pochvou na boku
	if st.has("stop") and game.foes.size() == 0 and t > envf("RFACE", 10.4) and t < envf("RFACE", 10.4) + envf("RFACELEN", 0.25):
		dir = Vector3(-0.8, 0, 1).normalized()
		if not st.has("face"):
			st["face"] = t
	game.test_input = dir
	if t > t_dash and not st.has("dash1"):
		st["dash1"] = t
		game.try_dash()

## Great Void: walk in from the edge, the eyes wake up and the light drops, then stand still while the shadows crawl out.
func drive_void(t: float) -> void:
	var p: Vector3 = flat(game.player.position)
	var Vc: Vector3 = flat(game.Z_VOID)
	var d := Vector3.ZERO
	if t > 0.5 and t < (float(OS.get_environment("VWALK")) if OS.get_environment("VWALK") != "" else 4.2):
		d = Vc - p
	game.test_input = d.normalized() if d.length() > 0.01 else Vector3.ZERO
	if float(game.void_in) > 0.5 and not st.has("dark"):
		st["dark"] = t
	if p.distance_to(Vc) < float(game.VOID_R) and not st.has("inside"):
		st["inside"] = t

## Quasar: the beam sweeps like a lighthouse through a horde, burns it, then hits the hero (+30 % damage for 8 s).
func drive_quasar(t: float) -> void:
	game.test_input = Vector3.ZERO
	game.velocity = Vector3.ZERO
	if t > 0.25 and not st.has("horde"):
		st["horde"] = t
		var Q: Vector3 = flat(game.Z_QUASAR)
		for i in int(OS.get_environment("QN")) if OS.get_environment("QN") != "" else 28:
			var a7 := randf_range(-1.35, 0.7)
			if absf(a7) < 0.12:
				a7 += 0.3
			game.spawn_enemy("stin", Q + Vector3(sin(a7), 0, cos(a7)) * randf_range(12.0, 57.0))
	if game.quasar_buff > 7.9 and not st.has("buff"):
		st["buff"] = t

## Dying star: its whole life in fast-forward (Engine.time_scale), then the collapse warning and the supernova in real time.
func drive_nova(t: float) -> void:
	var ph := String(game.nova_state)
	if ph != String(st.get("ph_prev", "")):
		st["ph_" + ph] = frame
		st["ph_prev"] = ph
		if ph == "remnant":
			st["remnant_f"] = frame
	# speed per phase, enforced every frame (the game resets Engine.time_scale on hits and cinematic slow-mo)
	game.hitstop_cd = 1.0
	if ph == "proto" or ph == "main" or ph == "giant" or ph == "unstable":
		Engine.time_scale = float(st.get("ts", 3.0))
		game.nova_t -= float(st["nx_extra"])          # the star's life in fast-forward
		game.nova_k += float(st["nx_extra"])
	elif ph == "warn":
		Engine.time_scale = float(st.get("ts", 3.0)) if game.nova_t > 3.0 else 1.0
		if game.nova_t <= 2.0 and not st.has("horde_f"):
			st["horde_f"] = frame
			var N: Vector3 = flat(game.Z_NOVA)
			var toh := (flat(game.player.position) - N).normalized()
			var base := atan2(toh.z, toh.x)
			for i in 30:
				var a6 := base + lerpf(-1.75, 1.75, float(i) / 29.0) + randf_range(-0.05, 0.05)
				game.spawn_enemy("stin", N + Vector3(cos(a6), 0, sin(a6)) * randf_range(12.0, 40.0))
	elif ph == "boom":
		Engine.time_scale = float(st["boom_ts"])
	else:
		Engine.time_scale = 1.0
	game.test_input = Vector3.ZERO
	game.velocity = Vector3.ZERO

## Wormholes: fly into A (teleport to B), fly on, turn around, fly back into B (teleport to A).
func drive_worm(t: float) -> void:
	var p: Vector3 = flat(game.player.position)
	var A: Vector3 = flat(game.Z_PORTAL_A)
	var B: Vector3 = flat(game.Z_PORTAL_B)
	if st.has("p_prev") and p.distance_to(st["p_prev"]) > 40.0:
		var n := int(st.get("jumps", 0)) + 1
		st["jumps"] = n
		st["jump%d" % n] = t
		st["snap"] = true
	st["p_prev"] = p
	var n2 := int(st.get("jumps", 0))
	var d := Vector3.ZERO
	if n2 == 0:
		d = A - p
	elif n2 == 1:
		var since := t - float(st["jump1"])
		if since < 1.4:
			d = Vector3(1, 0, 0.2)
		elif since < 2.2:
			d = Vector3(0, 0, 1)
		else:
			d = B - p
	game.test_input = d.normalized() if d.length() > 0.01 else Vector3.ZERO
	if game.foes.size() < 12 and t > 0.4 and n2 == 0:
		var aa := randf() * TAU
		game.spawn_enemy("stin", p + Vector3(cos(aa), 0, sin(aa)) * 12.0)

## Mothership boss: jump the clock to minute 15 so the boss rotation picks the ship, spawn it, let it hunt the hero.
func find_ship() -> Variant:
	for e in game.foes:
		if typeof(e) == TYPE_DICTIONARY and String(e.get("kind", "")) == "boss" and String(e.get("variant", "")) == "lod":
			return e
	return null

func drive_ship(t: float) -> void:
	var c0: Vector3 = st["c0"]
	if not st.has("spawned") and t > 0.3:
		st["spawned"] = t
		game.t = 900.0
		game.boss_spawn()
	var e = find_ship()
	if e != null:
		e["hp"] = maxf(float(e["hp"]), float(e["max_hp"]) * 0.9)
		e["spec_t"] = maxf(float(e.get("spec_t", 11.0)), 30.0)     # specials only when the script says so
		var spec := String(e.get("spec", ""))
		if spec != "" and not st.has("spec_" + spec):
			st["spec_" + spec] = t
		var k1 := p1 if p1 > 0.0 else 6.0
		var k2 := p2 if p2 > 0.0 else 14.0
		if t >= k1 and not st.has("forced1") and spec == "":
			st["forced1"] = t
			game.ship_special_start(e, "kryt")
		if t >= k2 and not st.has("forced2") and spec == "":
			st["forced2"] = t
			game.ship_special_start(e, "skok")
	var p: Vector3 = flat(game.player.position)
	var want := c0 + Vector3(cos(t * 0.45), 0, sin(t * 0.45)) * 5.0
	var d := want - p
	game.test_input = d.normalized() * clampf(d.length() / 3.0, 0.0, 1.0) if d.length() > 0.4 else Vector3.ZERO

## Magnetar: circle it at ~20 among a crowd while its pulses blast the enemies away; at p1 s dive into the core (shock).
func drive_mag(t: float) -> void:
	var p: Vector3 = flat(game.player.position)
	var M: Vector3 = flat(game.Z_MAGNETAR)
	var rel := p - M
	var r := rel.length()
	var radial := rel / maxf(r, 0.001)
	var tang := Vector3(-radial.z, 0, radial.x)
	var shock_t := p1 if p1 > 0.0 else 12.0
	var d := Vector3.ZERO
	if t < shock_t:
		d = tang * 0.8 - radial * (r - 20.0) * 0.25
	elif not st.has("shock"):
		d = -radial
	else:
		d = Vector3.ZERO
	if float(game.mag_cd) > 1.1 and not st.has("shock"):
		st["shock"] = t
	var mp := float(game.mag_prog)
	if mp >= 0.0 and float(st.get("mp_prev", -1.0)) < 0.0:
		var n := int(st.get("pulses", 0)) + 1
		st["pulses"] = n
		st["pulse%d" % n] = t
	st["mp_prev"] = mp
	game.test_input = d.normalized() if d.length() > 0.01 else Vector3.ZERO
	var lastp := 0.0
	for k2 in ["pulse1", "pulse2", "pulse3"]:
		if st.has(k2):
			lastp = float(st[k2])
	var quiet := lastp > 0.0 and t - lastp < 2.6
	if game.foes.size() < 26 and t > 0.3 and not quiet and t - float(st.get("spawn_t", 0.0)) > 0.12:
		st["spawn_t"] = t
		var aa := randf() * TAU
		game.spawn_enemy("stin", M + Vector3(cos(aa), 0, sin(aa)) * randf_range(30.0, 44.0))
	st["dist"] = r

## White hole: fly into its centre against the push, get fired out (velocity 42, max slingshot), come back for a second shot.
func drive_white(t: float) -> void:
	var p: Vector3 = flat(game.player.position)
	var W: Vector3 = flat(game.Z_WHITE)
	var rel := p - W
	var r := rel.length()
	var cd := float(game.white_cd)
	if cd > 2.9 and float(st.get("cd_prev", 0.0)) <= 2.9:
		var n := int(st.get("launches", 0)) + 1
		st["launches"] = n
		st["launch%d" % n] = t
	st["cd_prev"] = cd
	var n2 := int(st.get("launches", 0))
	var d := Vector3.ZERO
	if n2 == 0:
		d = -rel
	elif n2 == 1:
		var since := t - float(st["launch1"])
		if since > 1.8:
			d = -rel                      # turn around, second shot
			if since < 2.6:
				d = d.normalized() * 0.6 + Vector3(-rel.z, 0, rel.x).normalized() * 0.8
	game.test_input = d.normalized() if d.length() > 0.01 else Vector3.ZERO
	if game.foes.size() < 16 and t > 0.4:
		var aa := randf() * TAU
		game.spawn_enemy("stin", W + Vector3(cos(aa), 0, sin(aa)) * randf_range(12.0, 20.0))
	st["dist"] = r

## Ancient Leviathan (titan with a real skeleton): spawn it, let it come, force a coil (p1 s) and a dive-and-burst (p2 s).
func find_levi() -> Variant:
	for e in game.foes:
		if typeof(e) == TYPE_DICTIONARY and String(e.get("variant", "")) == "levi" and e.has("skel"):
			return e
	return null

func force_levi_special(e, kind: String) -> void:
	var node: Node3D = e["node"]
	var to_p: Vector3 = game.player.position - node.position
	to_p.y = 0.0
	e["shark"] = kind
	e["last_spec"] = kind
	e["st"] = 0.0
	e["vy"] = 0.0
	e["orb"] = atan2(-to_p.z, -to_p.x)
	e["coil_warn"] = false
	e["br_set"] = false
	e["lunge"] = 0.0
	e["bite_n"] = 0
	e["bite_set"] = false
	e["bites"] = 1
	e["sc_i"] = 6
	e["sc_side"] = 1.0 if randf() < 0.5 else -1.0
	if kind == "coil":
		var c: Vector3 = game.player.position
		if e.has("mhead") and OS.get_environment("LPLAN") == "four":
			# jako hra: smyčka začne kolem bodu vedle hlavy (na straně hráče), had je hned na kruhu
			var hd: Vector2 = e["mhead"]
			var lf := Vector3.UP.cross(Vector3(hd.x, 0.0, hd.y))
			if lf.dot(to_p) < 0.0:
				lf = -lf
			c = Vector3(node.position.x, game.player.position.y, node.position.z) + lf * float(game.LEVI_COIL_R0)
		e["coil_c"] = c
		var rel := node.position - c
		e["orb"] = atan2(rel.z, rel.x)
		var tang := Vector3(-sin(float(e["orb"])), 0.0, cos(float(e["orb"])))
		e["coil_s"] = 1.0 if (e["dir"] as Vector3).dot(tang) >= 0.0 else -1.0

## Leviathan COBRA: bite 1 – the hero brakes when the circle appears (it aimed where he would be, so he stops inside it);
## bite 2 – the hero keeps full speed and the jaws slam down right behind him. Events: bite1/ring1/hit1, bite2/ring2/hit2.
func drive_cobra(t: float) -> void:
	var c0: Vector3 = st["c0"]
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	game.aim_mode = 0
	game.mouse_aim = false
	if not st.has("spawned") and t > 0.3:
		st["spawned"] = t
		game.spawn_titan("levi", 1.0)
		var e0 = find_levi()
		if e0 != null:
			e0["shark_t"] = 1e9
	var p: Vector3 = flat(game.player.position)
	var e = find_levi()
	if e != null:
		e["hp"] = maxf(float(e["hp"]), float(e["hp_max"]) * 0.8)
		e["atk"] = maxf(float(e.get("atk", 0.0)), 50.0)      # žádné obyčejné výpady hlavou, jen kobra
		var sh := String(e.get("shark", ""))
		if sh == "":
			e["shark_t"] = maxf(float(e.get("shark_t", 0.0)), 50.0)
		var hd := flat((e["node"] as Node3D).position).distance_to(p)
		var plan := [["bite1", envf("C1", 3.0)], ["bite2", -1.0]]
		for i in 2:
			var key: String = plan[i][0]
			var at_t: float = plan[i][1]
			if i == 1:
				at_t = float(st["hit1"]) + envf("GAP2", 2.4) if st.has("hit1") else 1.0e9
			# jen když hlava míří na hrdinu (kousne jen do výseče před sebou) a je na dosah
			var aim_ok := true
			if e.has("mhead"):
				var mh: Vector2 = e["mhead"]
				var hp0: Vector3 = flat((e["node"] as Node3D).position)
				var tp := p + Vector3(game.velocity.x, 0, game.velocity.z) * 0.7 - hp0
				aim_ok = absf(mh.angle_to(Vector2(tp.x, tp.z))) < envf("CAIM", 0.5)
			if t >= at_t and not st.has(key) and sh == "" and hd < envf("CRANGE", 21.0) and hd > 8.0 and aim_ok:
				st[key] = t
				var bk := p - flat((e["node"] as Node3D).position)
				st["cam_yaw"] = atan2(bk.x, bk.z)
				force_levi_special(e, "cobra")
				e["bite_n"] = 0
				e["bite_set"] = false
				e["bites"] = 1
		var n := 2 if st.has("bite2") else 1
		if st.has("bite%d" % n):
			if bool(e.get("bite_set", false)) and not st.has("ring%d" % n):
				st["ring%d" % n] = t
				var ba: Vector3 = e["bite_at"]
				st["at%d" % n] = [ba.x, ba.z]
				st["pv%d" % n] = [p.x, p.z, game.velocity.x, game.velocity.z]
			if sh == "recover" and String(st.get("prev_sh", "")) == "strike" and not st.has("hit%d" % n):
				st["hit%d" % n] = t
				var ba2: Vector3 = e["bite_at"]
				st["miss%d" % n] = snappedf(flat(ba2).distance_to(p), 0.01)
		st["prev_sh"] = sh
	# hero: hovers while the Leviathan comes head-on; when it rears up he darts sideways at full speed.
	# bite 1: he brakes as soon as the circle appears (it aimed half a second ahead, so he stops inside it);
	# bite 2: he keeps going and the jaws land behind him. Engine slow-mo around both bites.
	var d := Vector3.ZERO
	for n2 in [1, 2]:
		var kb := "bite%d" % n2
		if st.has(kb) and not st.has("dir%d" % n2) and e != null:
			var lv := p - flat((e["node"] as Node3D).position)
			var sd := Vector3(-lv.z, 0, lv.x).normalized()
			var cy := float(st.get("cam_yaw", 0.0))
			if sd.dot(Vector3(cos(cy), 0, -sin(cy))) < 0.0:
				sd = -sd
			# šikmo pryč a do strany: hlava ho stihne sledovat (kouše jen do výseče ±0.6 rad před sebou)
			var sk := envf("SIDEK", 0.6)
			st["dir%d" % n2] = (sd * sk + lv.normalized() * (1.0 - sk)).normalized()
	if st.has("dir1") and not st.has("ring1"):
		d = st["dir1"]
	if st.has("dir2") and not (st.has("hit2") and t > float(st["hit2"]) + 1.5):
		d = st["dir2"]
	var ts := 1.0
	# waiting for the Leviathan to line up: fast-forward (these frames are never used in the reel)
	var waiting := (t > 1.0 and not st.has("bite1")) or (st.has("hit1") and t > float(st["hit1"]) + 1.2 and not st.has("bite2"))
	if waiting:
		ts = envf("CFF", 3.0)
	for n3 in [1, 2]:
		if st.has("bite%d" % n3) and t >= float(st["bite%d" % n3]) + envf("SLOWPRE", 0.45) and not (st.has("hit%d" % n3) and t > float(st["hit%d" % n3]) + envf("SLOWPOST", 0.35)):
			ts = envf("CSLOW", 0.3)
	Engine.time_scale = ts
	game.test_input = d.normalized() if d.length() > 0.01 else Vector3.ZERO

## Leviathan – all four specials in a row (COIL, BREATH, SCALES, COBRA), each forced when the head points at the hero
## from 10–22 m; waiting is fast-forwarded 3x, every attack's key window runs at 0.5x. The hero reacts:
## coil – dashes out of the closing loop after the warning circle; breath – dashes sideways out of the sweep;
## scales – flies away from the body; cobra – keeps flying (the jaws land behind him).
## Events: a1..a4 (start), and the game state per frame (sh, sst).
const FOUR := ["coil", "breath", "scales", "cobra"]

func drive_four(t: float) -> void:
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	game.aim_mode = 0
	game.mouse_aim = false
	if not st.has("spawned") and t > 0.3:
		st["spawned"] = t
		game.spawn_titan("levi", 1.0)
		var e0 = find_levi()
		if e0 != null:
			e0["shark_t"] = 1e9
	var p: Vector3 = flat(game.player.position)
	var e = find_levi()
	var d := Vector3.ZERO
	var ts := 1.0
	var first := int(envf("FOURSTART", 0))   # FOURSTART=3: only the cobra (short separate render)
	var cur := int(st.get("cur", first))      # how many attacks have started
	if e != null:
		e["hp"] = maxf(float(e["hp"]), float(e["hp_max"]) * 0.8)
		e["atk"] = maxf(float(e.get("atk", 0.0)), 50.0)
		var sh := String(e.get("shark", ""))
		var sst := float(e.get("st", 0.0))
		if sh == "":
			e["shark_t"] = maxf(float(e.get("shark_t", 0.0)), 50.0)
		var hp0: Vector3 = flat((e["node"] as Node3D).position)
		var hd := hp0.distance_to(p)
		var aim_ok := true
		if e.has("mhead"):
			var mh: Vector2 = e["mhead"]
			var tp := p - hp0
			var lim := envf("CAIM", 0.5) if (cur < 4 and FOUR[mini(cur, 3)] == "cobra") else envf("CAIM2", 0.95)
			if cur == 3 and t > float(st.get("end3", 1.0e9)) + 6.0:
				lim = envf("CAIM2", 0.95)
			aim_ok = absf(mh.angle_to(Vector2(tp.x, tp.z))) < lim
		var ready_t := 1.0 if cur == first else float(st.get("end%d" % cur, 1.0e9)) + envf("GAP", 1.2)
		if cur < 4 and sh == "" and t >= ready_t and hd < envf("CRANGE", 22.0) and hd > 10.0 and aim_ok:
			var kind: String = FOUR[cur]
			cur += 1
			st["cur"] = cur
			st["a%d" % cur] = t
			st["k%d" % cur] = kind
			force_levi_special(e, kind)
			var away := (p - hp0).normalized()
			st["away"] = away
		# end of the running attack
		if cur > first and not st.has("end%d" % cur) and sh == "" and t > float(st["a%d" % cur]) + 0.3:
			st["end%d" % cur] = t
		var kind2: String = FOUR[cur - 1] if cur > 0 else ""
		var running := cur > first and not st.has("end%d" % cur)
		var away2: Vector3 = st.get("away", Vector3(0, 0, 1))
		if running:
			if kind2 == "coil":
				if sst > 2.9 and sst < 4.6:
					ts = envf("FSLOW", 0.5)
				if sst > envf("COILOUT", 3.15) and not st.has("cdash%d" % cur):
					st["cdash%d" % cur] = t
					var cc: Vector3 = e.get("coil_c", p)
					var outd := (p - flat(cc))
					outd = outd.normalized() if outd.length() > 0.5 else away2
					st["cout"] = outd
					game.test_input = outd
					game.try_dash()
				if st.has("cdash%d" % cur):
					d = st["cout"]
			elif kind2 == "breath":
				if sst > 0.7 and sst < 2.3:
					ts = envf("FSLOW", 0.5)
				if sst > envf("BROUT", 0.85) and not st.has("bdash%d" % cur):
					st["bdash%d" % cur] = t
					var side := Vector3(-away2.z, 0, away2.x)
					if e.has("br_side") and float(e["br_side"]) > 0.0:
						side = -side
					st["bout"] = side
					game.test_input = side
					game.try_dash()
				if st.has("bdash%d" % cur):
					d = st["bout"]
			elif kind2 == "scales":
				if sst > 0.8 and sst < 2.5:
					ts = envf("FSLOW", 0.5)
				d = (p - hp0).normalized()
			elif kind2 == "cobra":
				if sst > 0.6 and sst < 1.95:
					ts = envf("FSLOW", 0.5)
				var sdc := Vector3(-away2.z, 0, away2.x)
				d = (sdc * 0.6 + away2 * 0.4).normalized()
		elif t > 1.0 and cur < 4:
			ts = envf("CFF4", 5.0)
	if cur >= 4 and st.has("end4") and not st.has("done4"):
		st["done4"] = t
	game.test_input = d
	Engine.time_scale = ts

## THE FINAL CUT: Kage'thal (SKIN=4) vs the Leviathan. When a body segment passes within FDIST of him he Void-Cuts
## across it; just before the rift opens the titan's shared HP is set to 1, so the rift is the killing blow and
## the game's own titan_death runs (dissolve + bursts head -> tail, gems). Waiting is fast-forwarded, the cut,
## the 0.35 s wait and the death chain run in slow motion. Events: cut, rift, dead.
func drive_final(t: float) -> void:
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	game.aim_mode = 0
	game.mouse_aim = false
	game.hitstop_cd = 1.0
	if not st.has("spawned") and t > 0.3:
		st["spawned"] = t
		game.spawn_titan("levi", 1.0)
		var e0 = find_levi()
		if e0 != null:
			e0["shark_t"] = 1e9
	var p := flat(game.player.position)
	var e = find_levi()
	var d := Vector3.ZERO
	if e != null:
		e["atk"] = maxf(float(e.get("atk", 0.0)), 50.0)
		var sh := String(e.get("shark", ""))
		if sh == "":
			e["shark_t"] = maxf(float(e.get("shark_t", 0.0)), 50.0)
		var hp0: Vector3 = flat((e["node"] as Node3D).position)
		var hd := hp0.distance_to(p)
		if not st.has("cut"):
			e["hp"] = maxf(float(e["hp"]), float(e["hp_max"]) * 0.5)
		# 1) the leviathan comes head-on -> force the magma breath: it stops and rears up
		if not st.has("breath") and t > envf("FMIN", 1.5) and sh == "" and hd < envf("FR1", 20.0) and hd > envf("FR0", 11.0):
			var ok := true
			if e.has("mhead"):
				var mh: Vector2 = e["mhead"]
				var tp := p - hp0
				ok = absf(mh.angle_to(Vector2(tp.x, tp.z))) < envf("FAIM", 0.6)
			if ok:
				st["breath"] = t
				force_levi_special(e, "breath")
		# 2) while it charges, the ronin flies at its neck and Void-Cuts across it
		if st.has("breath") and not st.has("cut"):
			var segs: Array = e.get("segs", [])
			var si := mini(int(envf("FSEG", 4)), segs.size() - 1)
			var target: Vector3 = flat((segs[si]["node"] as Node3D).position) if si >= 0 else hp0
			var to_t := target - p
			st["near"] = to_t.length()
			d = to_t.normalized()
			if to_t.length() < envf("FDIST", 4.5) and t > float(st["breath"]) + envf("FWAIT", 0.25):
				st["cut"] = t
				st["cdir"] = to_t.normalized()
				game.test_input = st["cdir"]
				game.try_dash()
		elif st.has("cut") and not st.has("rift"):
			d = st["cdir"] if t < float(st["cut"]) + 0.3 else Vector3.ZERO
			game.shot_clock = maxf(float(game.shot_clock), 0.3)   # no quickdraw in between: the rift is the killing blow
			if not game.void_cuts.is_empty():
				if float(game.void_cuts[0]["t"]) < envf("FKILL", 0.004):
					e["phase"] = 3          # no phase change (it would make the titan immune for 1.6 s)
					e["immune"] = 0.0
					e["hp"] = 1.0
					if e.has("shield"):
						if not st.has("dbg_sh"):
							st["dbg_sh"] = true
							print("FINAL shield before: ", e["shield"])
						e["shield"] = 0.0
					if not st.has("dbg_k"):
						st["dbg_k"] = true
						var vc0: Dictionary = game.void_cuts[0]
						var nseg := 0
						var a0: Vector3 = flat(vc0["a"])
						var b0: Vector3 = flat(vc0["b"])
						for sg in e.get("segs", []):
							var sp0: Vector3 = flat((sg["node"] as Node3D).position)
							var ab0 := b0 - a0
							var k0 := clampf((sp0 - a0).dot(ab0) / maxf(ab0.length_squared(), 0.01), 0.0, 1.0)
							if sp0.distance_to(a0 + ab0 * k0) < 1.7 + float(sg.get("radius", 1.0)) * 0.6:
								nseg += 1
						print("FINAL dbg: foes0 master=", is_same(game.foes[0], e), " kind0=", game.foes[0]["kind"], " immune=", e.get("immune", 0.0), " segs_on_line=", nseg, " line=", a0, b0, " seg_in_foes=", game.foes.size())
			elif t > float(st["cut"]) + 0.3:
				st["rift"] = t
				print("FINAL rift: hp=", e["hp"], " kills=", game.kills, " foes=", game.foes.size())
				var nseg2 := 0
				for fo in game.foes:
					if fo.has("master") and is_same(fo["master"], e):
						var fp: Vector3 = flat((fo["node"] as Node3D).position)
						if fp.distance_to(p) < 8.0:
							nseg2 += 1
				print("FINAL segs(foes) within 8 m of hero: ", nseg2, " seg kind sample: ", game.foes[1]["kind"] if game.foes.size() > 1 else "-", " r=", game.foes[1].get("radius", -1) if game.foes.size() > 1 else -1)
		if st.has("cut") and not st.has("dead") and float(e["hp"]) <= 0.0:
			st["dead"] = t
			if not st.has("rift"):
				st["rift"] = t
	elif st.has("cut") and not st.has("dead"):
		st["dead"] = t
		if not st.has("rift"):
			st["rift"] = t
	game.test_input = d
	var ts := 1.0
	if not st.has("breath"):
		if t > 1.0:
			ts = envf("FFF", 3.0)
	elif not st.has("cut"):
		ts = envf("FPRE", 0.5)
	elif not st.has("dead"):
		ts = envf("FSLOW", 0.2)
	elif t < float(st["dead"]) + envf("FDEATH", 1.6):
		ts = envf("FSLOW2", 0.35)
	Engine.time_scale = ts

func drive_levi(t: float) -> void:
	var c0: Vector3 = st["c0"]
	if not st.has("spawned") and t > 0.3:
		st["spawned"] = t
		game.spawn_titan("levi", 1.0)
		var e0 = find_levi()
		if e0 != null:
			e0["shark_t"] = 1e9          # specials only when the script says so
	var e = find_levi()
	if e != null:
		e["shark_t"] = maxf(float(e.get("shark_t", 0.0)), 50.0) if String(e.get("shark", "")) == "" else float(e.get("shark_t", 0.0))
		var ct := p1 if p1 > 0.0 else 5.0
		var dt_ := p2 if p2 > 0.0 else 12.0
		if t >= ct and not st.has("coil"):
			st["coil"] = t
			force_levi_special(e, "coil")
		if t >= dt_ and not st.has("down"):
			st["down"] = t
			force_levi_special(e, "down")
		e["hp"] = maxf(float(e["hp"]), float(e["hp_max"]) * 0.8)
	# the hero drifts slowly around the start point (the coil closes around him)
	var p: Vector3 = flat(game.player.position)
	var rel := p - c0
	var want := c0 + Vector3(cos(t * 0.5), 0, sin(t * 0.5)) * 4.0
	var d := want - p
	game.test_input = d.normalized() * clampf(d.length() / 3.0, 0.0, 1.0) if d.length() > 0.4 else Vector3.ZERO

## Black hole time: approach from far away, orbit at radius p1 (default 12) for p2 seconds (default 6), escape;
## the clock jump (time debt paid after leaving the slow zone) is logged as "jump" / "jump_s".
## HOW IT'S MADE – the black hole = 3 camera-facing squares (game_3d.gd build_black_hole: lens, shadow, disk billboards,
## 120 m each). Phases (env, game seconds): Q1 lens only, Q2 shadow only, Q3 disk only, Q4 stack back, Q5 orbit start.
## Debug squares (grid + border, one tint each) are extra billboards drawn on top; in the reveal they spread along the
## view axis (nested squares), in the orbit they show that the squares keep facing the camera.
const QGRID := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled, fog_disabled;
uniform vec4 tint : source_color = vec4(0.4, 0.9, 1.0, 1.0);
uniform float a = 0.0;
uniform float fill = 0.05;
void vertex(){
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}
void fragment(){
	vec2 uv = UV;
	vec2 gg = uv * 12.0;
	vec2 g = abs(fract(gg - 0.5) - 0.5) / max(fwidth(gg), vec2(1e-4));
	float grid = 1.0 - clamp(min(g.x, g.y) / 1.5, 0.0, 1.0);
	vec2 e = min(uv, 1.0 - uv) / max(fwidth(uv), vec2(1e-5));
	float border = 1.0 - clamp(min(e.x, e.y) / 5.0, 0.0, 1.0);
	ALBEDO = tint.rgb;
	ALPHA = clamp(grid * 0.42 + border + fill, 0.0, 1.0) * a;
}
"""

func qphase(t: float) -> String:
	if t < envf("Q1", 2.4):
		return "hook"
	if t < envf("Q2", 5.2):
		return "lens"
	if t < envf("Q3", 7.6):
		return "shadow"
	if t < envf("Q4", 10.2):
		return "disk"
	if t < envf("Q5", 12.8):
		return "stack"
	if t < envf("Q6", 15.4):
		return "orbit"
	return "end"

func drive_bhq(t: float) -> void:
	game.spawn_clock = 1.0e9
	game.test_input = Vector3.ZERO
	if game.foes.size() > 0:
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
	var c: Vector3 = game.Z_HOLE + Vector3(0, 1.5, 0)
	if not st.has("bhn"):
		var arr := []
		for ch in game.celestial.get_children():
			if ch is MeshInstance3D and (ch as MeshInstance3D).mesh is QuadMesh and (ch as Node3D).position.distance_to(c) < 0.05:
				arr.append(ch)
		st["bhn"] = arr
		print("BHQ billboards: ", arr.size())
		var sh := Shader.new()
		sh.code = QGRID
		var dbg := []
		var tints := [Color("#5ff2ff"), Color("#b8b8d0"), Color("#ffb347")]
		for i in 3:
			var mi := MeshInstance3D.new()
			var qm := QuadMesh.new()
			qm.size = Vector2(120, 120)
			mi.mesh = qm
			var m := ShaderMaterial.new()
			m.shader = sh
			m.set_shader_parameter("tint", tints[i])
			m.render_priority = 30 + i
			mi.material_override = m
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.extra_cull_margin = 400.0
			mi.position = c
			game.celestial.add_child(mi)
			dbg.append(mi)
		st["dbg"] = dbg
	var bh: Array = st["bhn"]
	var dbg2: Array = st["dbg"]
	var ph := qphase(t)
	st["ph"] = ph
	# which real squares are on
	var on := [true, true, true]
	if ph == "lens":
		on = [true, false, false]
	elif ph == "shadow":
		on = [false, true, false]
	elif ph == "disk":
		on = [false, false, true]
	elif ph == "stack":
		var ts := t - envf("Q4", 10.2)
		on = [true, ts > 0.7, ts > 1.4]
	if bh.size() == 3:
		for i in 3:
			(bh[i] as Node3D).visible = on[i]
	# debug grid alpha per square + spread along the view axis
	var a := [0.0, 0.0, 0.0]
	var spread := 0.0
	if ph == "hook":
		var k := clampf((t - envf("QREV", 0.9)) / 0.35, 0.0, 1.0)
		a = [k, k, k]
		spread = k
	elif ph == "lens" or ph == "shadow" or ph == "disk":
		var idx := ["lens", "shadow", "disk"].find(ph)
		var starts: Array = [envf("Q1", 2.4), envf("Q2", 5.2), envf("Q3", 7.6)]
		var t_in: float = t - float(starts[idx])
		var blink: float = 0.75 if t_in < 1.6 else maxf(0.0, 0.75 - (t_in - 1.6) * 1.5)
		a[idx] = blink
	elif ph == "stack":
		var ts2 := t - envf("Q4", 10.2)
		a = [0.8, 0.8 if ts2 > 0.7 else 0.0, 0.8 if ts2 > 1.4 else 0.0]
		spread = clampf(1.0 - (ts2 - 1.6) / 0.6, 0.0, 1.0)
		if ts2 > 2.2:
			var f := clampf(1.0 - (ts2 - 2.2) / 0.4, 0.0, 1.0)
			a = [0.8 * f, 0.8 * f, 0.8 * f]
	elif ph == "orbit":
		var to := t - envf("Q5", 12.8)
		var f2 := clampf(to / 0.3, 0.0, 1.0) * clampf((envf("Q6", 15.4) - t) / 0.4, 0.0, 1.0)
		a = [0.7 * f2, 0.0, 0.0]
	st["qa"] = a
	st["spread"] = spread
	var cam: Camera3D = game.camera
	var to_cam := (cam.global_position - c).normalized()
	for i in 3:
		var m2: ShaderMaterial = (dbg2[i] as MeshInstance3D).material_override
		m2.set_shader_parameter("a", float(a[i]))
		(dbg2[i] as Node3D).position = c + to_cam * envf("QSPREAD", 30.0) * float(i) * spread

## New Year: 55 shadows held in the shape of "20 / 27" (5x7 dot font), countdown, then they all die in a 0.45 s chain
## (game's own death bursts + fx_burst / flash_ring sparks) = fireworks. Events: spawned, boom, boom_end.
const NY_FONT := {
	"2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
	"0": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
	"7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."]}

func ny_points(c0: Vector3) -> Array:
	var pts := []
	var ds := envf("NDS", 2.0)
	var rows := [["2", "0"], ["2", "7"]]
	for ri in 2:
		for di in 2:
			var g: Array = NY_FONT[rows[ri][di]]
			var cx0 := -5.0 if di == 0 else 1.0
			var rz0 := -8.0 if ri == 0 else 1.0
			for r in 7:
				for c in 5:
					if String(g[r])[c] == "#":
						pts.append(c0 + Vector3((cx0 + float(c)) * ds, 0, (rz0 + float(r)) * ds))
	return pts

func drive_ny(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	game.nova_clock = 99.0   # no hero nova: it would knock dots out of the formation
	game.aim_mode = 0
	game.mouse_aim = false
	game.test_input = Vector3.ZERO
	game.shot_clock = maxf(float(game.shot_clock), 0.5)
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	var c0: Vector3 = st["c0"]
	if not st.has("spawned") and game.foes.size() > 0:
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
	if t > envf("NW", 0.8) and not st.has("spawned"):
		st["spawned"] = t
		var lst := []
		for q in ny_points(c0):
			var e = game.spawn_enemy(OS.get_environment("NKIND") if OS.get_environment("NKIND") != "" else "stin", q)
			lst.append([e["node"], q])
		st["ny"] = lst
		print("NY dots: ", lst.size())
	if not st.has("ny"):
		return
	var tb := envf("NB", 6.0)
	var lst2: Array = st["ny"]
	var n := lst2.size()
	var cols := [Color(1.0, 0.82, 0.3), Color(0.37, 0.95, 1.0), Color(1.0, 0.35, 0.85), Color(0.75, 0.45, 1.0)]
	for k in n:
		var ndv = lst2[k][0]
		if not is_instance_valid(ndv):
			continue
		var nd: Node3D = ndv
		var q: Vector3 = lst2[k][1]
		var idx := -1
		for i in game.foes.size():
			if game.foes[i]["node"] == nd:
				idx = i
				break
		if idx < 0:
			continue
		var e2: Dictionary = game.foes[idx]
		nd.position = Vector3(q.x, nd.position.y, q.z)
		e2["vel"] = Vector3.ZERO
		e2["gv"] = Vector3.ZERO
		# radial chain from the centre outwards
		var due := tb + envf("NBD", 0.45) * clampf((q - c0).length() / 19.0, 0.0, 1.0)
		if t >= due:
			if not st.has("boom"):
				st["boom"] = t
			e2["hp"] = 1.0
			game.damage_enemy(idx, 2.0, false, false)
			var col: Color = cols[k % cols.size()]
			game.fx_burst(Vector3(q.x, 1.2, q.z), col)
			if k % 6 == 0:
				game.flash_ring(Vector3(q.x, 0.3, q.z), 4.0, col)
	if st.has("boom") and not st.has("boom_end") and game.foes.is_empty():
		st["boom_end"] = t

## Gravity storm (game event "gravitace"): a wandering black hole follows the hero, pulls every enemy within 26 m into
## a spiral and crushes it at < 2.6 m (the hero is pulled within 18 m). A ring of shadows chases the hero, who circles
## the hole just outside 18 m, so the horde gets dragged in. Events: storm, horde, (crushed count per frame).
func drive_storm(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	game.aim_mode = 0
	game.mouse_aim = false
	game.shot_clock = maxf(float(game.shot_clock), 0.5)   # the hero doesn't kill them – the storm does
	game.nova_clock = 99.0                                 # ... and no hero nova either
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	var p := flat(game.player.position)
	if not st.has("horde") and game.foes.size() > 0:
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
	if t > envf("SW", 0.5) and not st.has("storm"):
		st["storm"] = t
		game.start_event("gravitace")
	var hole = game.ev_data.get("hole", null) if st.has("storm") else null
	if t > envf("SH", 1.0) and not st.has("horde"):
		st["horde"] = t
		var n := int(envf("SN", 46))
		for i in n:
			var aa := TAU * float(i) / float(n) + randf() * 0.2
			var rr := randf_range(envf("SR0", 7.0), envf("SR1", 15.0))
			game.spawn_enemy("stin", p + Vector3(cos(aa), 0, sin(aa)) * rr)
	if t > envf("SH2", 1.0e9) and not st.has("horde2"):
		st["horde2"] = t
		var n2 := int(envf("SN2", 32))
		for i in n2:
			var a2 := TAU * float(i) / float(n2) + randf() * 0.2
			var r2 := randf_range(envf("SR2", 16.0), envf("SR3", 24.0))
			game.spawn_enemy("stin", p + Vector3(cos(a2), 0, sin(a2)) * r2)
	var d := Vector3.ZERO
	if hole != null and is_instance_valid(hole) and t > envf("SGO", 1.4):
		var hc := flat((hole as Node3D).position)
		var rel := p - hc
		var r := rel.length()
		var radial := rel / maxf(r, 0.001)
		var tang := Vector3(-radial.z, 0, radial.x)
		d = tang + radial * clampf((envf("SORB", 19.5) - r) / 5.0, -0.9, 0.9)
	game.test_input = d.normalized() if d.length() > 0.01 else Vector3.ZERO
	var ts := 1.0
	if t > envf("SSL0", 1.0e9) and t < envf("SSL1", 1.0e9):
		ts = envf("SSLOW", 0.4)
	Engine.time_scale = ts

func drive_hole(t: float) -> void:
	var p: Vector3 = flat(game.player.position)
	var H: Vector3 = flat(game.Z_HOLE)
	var rel := p - H
	var r := rel.length()
	var radial := rel / maxf(r, 0.001)
	var tang := Vector3(-radial.z, 0, radial.x)
	var R := p1 if p1 > 0.0 else 11.0
	var orbit_s := p2 if p2 > 0.0 else 6.0
	var d := Vector3.ZERO
	if not st.has("orbit"):
		d = -radial
		if r < R + 6.0:
			st["orbit"] = t
	elif t - float(st["orbit"]) < orbit_s:
		# sweep back and forth on the near (south) side of the hole: never behind its sphere
		var ang := atan2(rel.x, rel.z)
		if not st.has("sgn"):
			st["sgn"] = 1.0
		if ang < -0.3:
			st["sgn"] = -1.0
		elif ang > 0.3:
			st["sgn"] = 1.0
		d = tang * float(st["sgn"]) - radial * (r - R) * 0.8 + radial * 0.35
	else:
		if not st.has("escape"):
			st["escape"] = t
		d = radial
	if game.foes.size() < 12 and t > 0.4 and not st.has("escape"):
		var aa := randf() * TAU
		game.spawn_enemy("stin", game.player.position + Vector3(cos(aa), 0, sin(aa)) * 8.0)
	var gt := float(game.t)
	if st.has("gt_prev") and gt - float(st["gt_prev"]) > 1.0 and not st.has("jump"):
		st["jump"] = t
		st["jump_s"] = snappedf(gt - float(st["gt_prev"]), 0.01)
	st["gt_prev"] = gt
	st["dist"] = r
	game.test_input = d.normalized()

func drive_boss(t: float) -> void:
	var p: Vector3 = game.player.position
	var H: Vector3 = flat(game.Z_HOLE)
	if t >= 0.6 and not st.has("leap"):
		st["leap"] = t
		game.future_arrive()
	var b := find_boss()
	var d := Vector3.ZERO
	if b.is_empty():
		if not st.has("dead"):
			d = st["away"]                                  # fly out of the hole's pull, into open space
	else:
		if not st.has("boss_t"):
			st["boss_t"] = t
		var bp := flat((b["node"] as Node3D).position)
		var rel := flat(p) - bp
		var r := rel.length()
		var radial := rel / maxf(r, 0.001)
		var tang := Vector3(-radial.z, 0, radial.x)
		var R := 7.0
		d = (tang - radial * (r - R) * 0.35)
		var fromh := flat(p) - H
		if fromh.length() < 45.0:                          # stay away from the black hole (no time dilation in the fight)
			d += fromh.normalized() * 0.8
		d = d.normalized()
		var bt: float = t - float(st["boss_t"])
		var mx := float(b.get("max_hp", b["hp"]))
		if bt > 1.0 and not st.has("dash1"):
			st["dash1"] = t
			b["dash_cd"] = 0.0
		if bt > p1 and not st.has("ph2"):
			st["ph2"] = t
			b["hp"] = mx * 0.62
		if bt > p1 + 3.4 and not st.has("ph3"):
			st["ph3"] = t
			b["hp"] = mx * 0.30
		if bt > p1 + 4.0 and not st.has("dash2"):
			st["dash2"] = t
			b["dash_cd"] = 0.0
		if bt > p1 + 7.6:
			if not st.has("kill"):
				st["kill"] = t
			st["dead_pos"] = bp
			game.damage_enemy(int(st["boss_i"]), 1.0e9, false, false)
	if not st.has("dead") and st.has("kill") and find_boss().is_empty():
		st["dead"] = t
	game.test_input = d

## ---- FALSE VACUUM (REEL 54): the bubble is moved next to the hero and drifts east, a horde chases him in,
## enemies inside crawl at 20 %, the hero loses 3 HP/s inside and flies out again.
## env: VX/VZ hero start, VBX/VBZ bubble offset, VDX/VDZ drift, VH/VN/VR0/VR1 horde, VIN/VOUT/VORB/VSP2 hero, VOX/VOZ/VFAR exit
func drive_vac(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	game.nova_clock = 99.0
	game.shot_clock = 1.0
	game.aim_mode = 0
	game.mouse_aim = false
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	var c0: Vector3 = st["c0"]
	var p := flat(game.player.position)
	if not st.has("placed") and t > 0.2:
		st["placed"] = t
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
		game.vac_pos = c0 + Vector3(envf("VBX", 0.0), 0, envf("VBZ", -26.0))
		game.vac_target = game.vac_pos + Vector3(envf("VDX", 60.0), 0, envf("VDZ", 0.0))
		if game.vac_node != null:
			game.vac_node.position = game.vac_pos
	if not st.has("placed"):
		game.test_input = Vector3.ZERO
		return
	if (game.vac_pos as Vector3).distance_to(game.vac_target) < 6.0:
		game.vac_target = game.vac_pos + Vector3(envf("VDX", 60.0), 0, envf("VDZ", 0.0))
	var vc: Vector3 = flat(game.vac_pos)
	if t > envf("VH", 0.6) and not st.has("horde"):
		st["horde"] = t
		var n := int(envf("VN", 32))
		var away := p - vc
		var a0 := atan2(away.z, away.x)
		var arc := deg_to_rad(envf("VARC", 360.0))
		for i in n:
			var aa := a0 - arc * 0.5 + arc * (float(i) + randf() * 0.8) / float(n)
			var rr := randf_range(envf("VR0", 14.0), envf("VR1", 22.0))
			game.spawn_enemy("stin", p + Vector3(cos(aa), 0, sin(aa)) * rr)
	var d := Vector3.ZERO
	var sp := 1.0
	if t > envf("VIN", 2.0) and t < envf("VOUT", 10.0):
		if not st.has("go"):
			st["go"] = t
		var rel := p - vc
		var r := rel.length()
		if not st.has("in") and r > envf("VORB", 5.0) + 1.0:
			d = -rel / maxf(r, 0.001)
		else:
			var radial := rel / maxf(r, 0.001)
			var tang := Vector3(-radial.z, 0, radial.x)
			d = tang * 0.6 + radial * clampf((envf("VORB", 5.0) - r) / 3.0, -0.8, 0.8)
			d += ((game.vac_target as Vector3) - (game.vac_pos as Vector3)).normalized() * 0.25
			sp = envf("VSP2", 0.45)
	elif t >= envf("VOUT", 10.0):
		if not st.has("leave"):
			st["leave"] = t
		var dir := Vector3(envf("VOX", 0.7), 0, envf("VOZ", -0.7)).normalized()
		if p.distance_to(vc) < envf("VFAR", 30.0):
			d = dir
	game.test_input = d.normalized() * sp if d.length() > 0.01 else Vector3.ZERO
	if game.vac_inside and not st.has("in"):
		st["in"] = t
	if st.has("in") and not game.vac_inside and not st.has("out"):
		st["out"] = t

## ---- FLAT CARDS (REEL 57): 150 enemies, then every body becomes a visible grid card, a scan line wipes
## them back to ghosts, then all three cards per enemy (body, glow, flat shadow) as outlines, then attacks.
## env: KX/KZ centre, KN/KR0/KR1 horde, KRAD/KW hero circle, K1..K6 phases, ZOOM / ZOOM_K camera
func card_mat(col: Color, bill: bool, fill_a: float = 0.22, grid_a: float = 0.55) -> StandardMaterial3D:
	var key := "cm_%s_%s_%s_%s" % [col.to_html(), str(bill), str(fill_a), str(grid_a)]
	if st.has(key):
		return st[key]
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var edge := x < 2 or y < 2 or x > 61 or y > 61
			var grid := (x % 16 == 0) or (y % 16 == 0)
			var c := Color(col.r, col.g, col.b, fill_a)
			if grid:
				c = Color(col.r, col.g, col.b, grid_a)
			if edge:
				c = Color(col.r, col.g, col.b, 0.9)      # no white edges: 150 overlapping cards bloomed into a white blob
			img.set_pixel(x, y, c)
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(img)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if bill:
		m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		m.billboard_keep_scale = true
	m.render_priority = 3
	st[key] = m
	return m

func ground_hit(cam: Camera3D, sp: Vector2) -> Vector3:
	var o := cam.project_ray_origin(sp)
	var n := cam.project_ray_normal(sp)
	if absf(n.y) < 0.0001:
		return o
	return o + n * (-o.y / n.y)

func drive_cards(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	game.nova_clock = 99.0
	game.aim_mode = 0
	game.mouse_aim = false
	if t < envf("K6", 11.0):
		game.shot_clock = 1.0
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	var c0: Vector3 = st["c0"]
	var p := flat(game.player.position)
	if not st.has("placed") and t > 0.2:
		st["placed"] = t
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
		var n := int(envf("KN", 150))
		for i in n:
			var aa := randf() * TAU
			var rr := randf_range(envf("KR0", 7.0), envf("KR1", 26.0))
			var u := randf()
			var kind := "stin"
			if u > 0.9:
				kind = "elita"
			elif u > 0.8:
				kind = "bezec"
			game.spawn_enemy(kind, c0 + Vector3(cos(aa), 0, sin(aa)) * rr)
	var rel := p - c0
	var ang := atan2(rel.z, rel.x) + envf("KW", 0.35)
	var want := c0 + Vector3(cos(ang), 0, sin(ang)) * envf("KRAD", 10.0) - p
	game.test_input = want.normalized() if (t > 0.5 and want.length() > 0.3) else Vector3.ZERO
	var k1 := envf("K1", 2.5)
	var k2 := envf("K2", 5.0)
	var k3 := envf("K3", 6.6)
	var k4 := envf("K4", 8.0)
	var k5 := envf("K5", 10.2)
	var mode_c := 0
	if t >= k1 and t < k3:
		mode_c = 1
	if t >= k4 and t < k5:
		mode_c = 3
	for kk in [["k1", k1], ["k2", k2], ["k3", k3], ["k4", k4], ["k5", k5], ["k6", envf("K6", 11.0)]]:
		if t >= float(kk[1]) and not st.has(kk[0]):
			st[kk[0]] = t
	var wipe_x := -1.0e9
	if t >= k2 and t < k3:
		var u2 := clampf((t - k2) / maxf(k3 - k2, 0.01), 0.0, 1.0)
		wipe_x = lerpf(float(st.get("xl", p.x - 20.0)), float(st.get("xr", p.x + 20.0)), u2)
	st["wipe_x"] = wipe_x
	st["cardmode"] = mode_c
	var cb := card_mat(Color("#5ff2ff"), true, envf("KFILL", 0.12), envf("KGRID", 0.35))
	var cb3 := card_mat(Color("#5ff2ff"), true, 0.0, 0.0)
	var cg := card_mat(Color("#ff4fd8"), true, 0.0, 0.0)
	var cs := card_mat(Color("#ffd23f"), false, 0.0, 0.0)
	var sub := maxi(1, int(envf("KSUB", 5)))    # three-card view only on every KSUB-th enemy (readable, no white-out)
	var idx := 0
	for e in game.foes:
		idx += 1
		var node := e["node"] as Node3D
		if node == null or not is_instance_valid(node):
			continue
		var body = e["body"]
		if body == null or not is_instance_valid(body) or not (body is MeshInstance3D):
			continue
		var bmi := body as MeshInstance3D
		var bid: int = bmi.get_instance_id()
		if not st.has("om_%d" % bid):
			st["om_%d" % bid] = bmi.material_override
		var three := mode_c == 3 and idx % sub == 0
		var card := mode_c == 1 or three
		if mode_c == 1 and wipe_x > -1.0e8 and node.position.x < wipe_x:
			card = false
		bmi.material_override = (cb3 if mode_c == 3 else cb) if card else st["om_%d" % bid]
		for ch in node.get_children():
			if ch == body or not (ch is MeshInstance3D):
				continue
			var mi := ch as MeshInstance3D
			var cid: int = mi.get_instance_id()
			if not st.has("om_%d" % cid):
				st["om_%d" % cid] = mi.material_override
			if three:
				mi.material_override = cs if mi.position.y < 0.1 else cg
			else:
				mi.material_override = st["om_%d" % cid]

## ---- DEAD LEVIATHAN COLOSSUS (REEL 58): the hero flies from LCD m toward the heart at LHP health, the eye opens
## within 55 m, ribs spawn shadows, the heart = full HP + a level + 4 elites, then he backs off.
## env: LCX/LCZ or LEYE/LDIRADD start side, LCD, LHP, LGO, LSP, LSP2/LWAIT, LFIRE, LAWAY/LFAR, LTAIL, LDUR,
##      camera: ZOOM, LFOC/LFOC2, LFOCE (pull toward the eye), LYAW (deg from the eye's side) + LSPIN (deg/s)
func drive_colossus(t: float) -> void:
	game.hitstop_cd = 1.0
	game.spawn_clock = 1.0e9
	game.nova_clock = 99.0
	if not st.has("heart") or t < float(st["heart"]) + envf("LFIRE", 0.6):
		game.shot_clock = 1.0
	if game.barrier_node != null:
		game.barrier_node.layers = 0
	if game.range_ring != null:
		game.range_ring.layers = 0
	game.aim_mode = 0
	game.mouse_aim = false
	var p: Vector3 = flat(game.player.position)
	var hz: Vector3 = st["heartp"]
	if not st.has("placed"):
		st["placed"] = t
		for e in game.foes:
			(e["node"] as Node3D).queue_free()
		game.foes.clear()
		game.hp = game.max_hp * envf("LHP", 0.45)
		st["nfoes"] = 0
	if not st.has("heart"):
		var nf: int = game.foes.size()
		if nf > int(st.get("nfoes", 0)) and t > 0.5:
			st["ribspawn"] = int(st.get("ribspawn", 0)) + nf - int(st.get("nfoes", 0))
			if not st.has("spawn1"):
				st["spawn1"] = t
		st["nfoes"] = nf
	if game.levi_open > 0.6 and not st.has("open"):
		st["open"] = t
	if flat(game.player.position).distance_to(flat(game.Z_LEVI)) < 55.0 and not st.has("near"):
		st["near"] = t
	if game.levi_heart_taken and not st.has("heart"):
		st["heart"] = t
	var d := Vector3.ZERO
	if t > envf("LGO", 1.0) and not st.has("heart"):
		if not st.has("go"):
			st["go"] = t
		var tw := hz - p
		var sp := envf("LSP", 0.6)
		if st.has("open") and t < float(st["open"]) + envf("LWAIT", 0.0):
			sp = envf("LSP2", 0.25)
		d = tw.normalized() * sp
	elif st.has("heart"):
		if not st.has("away"):
			st["away"] = t
		var back := (st["c0"] as Vector3) - hz
		d = back.normalized() * envf("LAWAY", 0.7) if p.distance_to(hz) < envf("LFAR", 26.0) else Vector3.ZERO
	game.test_input = d

func cam_update(dt: float) -> void:
	if not cam_ready:
		return
	var t := clock - t0
	var p: Vector3 = flat(game.player.position)
	var want_f := p
	var want_z := 1.0
	var b := {}
	if mode == "hero" or mode == "ronin":
		want_f = p
		want_z = st["zoom"]
	if mode == "ronin":
		# blízko při klidu a zpomaleném tasení, zeširoka při boji, zase blízko při zasouvání
		if st.has("stop") and t >= float(st["stop"]) + envf("RZBACK", 2.0):
			want_z = envf("ZOOM_S", 0.26)
		elif st.has("slow_end") and t >= float(st["slow_end"]) + 0.2:
			want_z = envf("ZOOM_W", 0.8)
		else:
			want_z = envf("ZOOM_C", 0.235)
		# kamera míří na střed těla (ne na podlahu) – hrdina se vznáší, hlava je ~4 m nad zemí
		want_f = p + Vector3(0, envf("FOCH", 2.6), 0)
		if st.has("wave2") and OS.get_environment("RPLAN") == "crystal":
			want_z = envf("ZOOM_W", 0.5)
		if st.has("cam_fix") and not (st.has("rift") and t > float(st["rift"]) + envf("CFIXPOST", 0.8)):
			want_f = (st["cam_fix"] as Vector3) + Vector3(0, envf("FOCH", 2.6), 0)
	if mode == "storm":
		var hole2 = game.ev_data.get("hole", null) if st.has("storm") else null
		want_f = p
		if hole2 != null and is_instance_valid(hole2):
			want_f = p.lerp(flat((hole2 as Node3D).position), envf("SFOC", 0.45))
		want_z = envf("ZOOM", 1.7)
	if mode == "ny":
		want_f = (st["c0"] as Vector3) + Vector3(0, 0, envf("NFZ", 3.0))
		want_z = envf("ZOOM", 1.15)
		if st.has("boom"):
			want_z = envf("ZOOM_B", 1.25)
	if mode == "bhq":
		want_f = game.Z_HOLE + Vector3(0, 1.5, 0)
		var phc := String(st.get("ph", "hook"))
		want_z = envf("ZOOM", 2.0)
		if phc == "hook" and t > envf("QREV", 0.9) - 0.15:
			want_z = envf("ZOOM_OUT", 6.0)
		elif phc == "stack":
			want_z = envf("ZOOM_OUT", 6.0)
		elif phc == "orbit":
			want_z = envf("ZOOM_ORB", 3.2)
		elif phc == "end":
			want_z = envf("ZOOM", 2.0)
	if mode == "nova":
		want_f = p.lerp(flat(game.Z_NOVA), float(OS.get_environment("NFOC")) if OS.get_environment("NFOC") != "" else 0.55)
		want_z = cam_zoom
	if mode == "worm":
		want_f = p
		want_z = cam_zoom
		if st.get("snap", false):
			st["snap"] = false
			cam_focus = p
	if mode == "ship":
		var es = find_ship()
		want_f = p
		if es != null:
			var sp_: Vector3 = flat((es["node"] as Node3D).position)
			want_f = p.lerp(sp_, 0.35 if p.distance_to(sp_) < 50.0 else 0.0)
		want_z = cam_zoom
	if mode == "mag":
		want_f = p.lerp(flat(game.Z_MAGNETAR), 0.5)
		want_z = cam_zoom
	if mode == "void":
		want_f = p.lerp(flat(game.Z_VOID), (float(OS.get_environment("VFOC")) if OS.get_environment("VFOC") != "" else 0.12))
		want_z = cam_zoom
	if mode == "quasar":
		want_f = p.lerp(flat(game.Z_QUASAR), float(OS.get_environment("QFOC")) if OS.get_environment("QFOC") != "" else 0.5)
		want_z = cam_zoom
	if mode == "white":
		var Wc2: Vector3 = flat(game.Z_WHITE)
		var dw := p.distance_to(Wc2)
		want_f = p
		want_z = cam_zoom
	if mode == "levi":
		var el = find_levi()
		want_f = p
		if el != null:
			var hp_: Vector3 = flat((el["node"] as Node3D).position)
			want_f = p.lerp(hp_, envf("LLERP", 0.3) if p.distance_to(hp_) < 60.0 else 0.0)
		want_f += Vector3(0, envf("LFOCH", 0.0), 0)
		want_z = st.get("zoom_want", cam_zoom)
	if mode == "hole":
		var Hc: Vector3 = flat(game.Z_HOLE)
		var dd := p.distance_to(Hc)
		want_f = p.lerp(Hc, 0.18 * clampf(20.0 / maxf(dd, 1.0), 0.0, 1.0))
		want_z = clampf(0.55 + dd * 0.012, 0.68, 1.2)
	if mode == "boss":
		b = find_boss()
		var H: Vector3 = flat(game.Z_HOLE)
		if not b.is_empty():
			var bp := flat((b["node"] as Node3D).position)
			var dist := bp.distance_to(p)
			want_f = p.lerp(bp, 0.45)
			want_z = clampf(0.8 + dist * 0.035, 1.0, 1.5)
		elif st.has("dead"):
			want_f = (st["dead_pos"] as Vector3).lerp(p, 0.3)
			want_z = 1.05
		else:
			want_f = p.lerp(H, 0.22 if t < 2.0 else 0.0)
			want_z = 1.15
	if mode == "vac":
		want_f = p.lerp(flat(game.vac_pos), envf("VFOC", 0.55)) if st.has("placed") else p
		want_z = envf("ZOOM", 1.25)
	if mode == "cards":
		want_f = p
		want_z = envf("ZOOM", 1.8)
		if t >= envf("K4", 8.0) - 0.3 and t < envf("K5", 10.2) - 0.2:
			want_z = envf("ZOOM_K", 0.95)
	if mode == "colossus":
		want_f = p.lerp(st["heartp"], envf("LFOC", 0.4) if not st.has("heart") else envf("LFOC2", 0.25))
		if envf("LFOCE", 0.0) > 0.0 and not st.has("heart") and game.levi_eye != null and is_instance_valid(game.levi_eye):
			want_f = want_f.lerp(flat(game.levi_eye.global_position), envf("LFOCE", 0.0))
		want_z = envf("ZOOM", 2.0)
	var s := clampf(dt * (5.0 if mode == "hero" or mode == "hole" or mode == "ronin" else (9.0 if mode == "white" else 2.4)), 0.0, 1.0)
	cam_focus = cam_focus.lerp(want_f, s)
	cam_zoom = lerpf(cam_zoom, want_z, clampf(dt * (envf("QZRATE", 3.2) if mode == "bhq" else 1.8), 0.0, 1.0))
	var cam: Camera3D = game.camera
	var off: Vector3 = game.CAM_OFFSET
	if mode == "levi" and st.has("cam_yaw"):
		off = game.CAM_OFFSET.rotated(Vector3.UP, float(st["cam_yaw"]))
	if mode == "colossus" and OS.get_environment("LYAW") != "":
		off = game.CAM_OFFSET.rotated(Vector3.UP, float(st.get("eyeyaw", 0.0)) + deg_to_rad(envf("LYAW", 0.0) + envf("LSPIN", 0.0) * t))
	if mode == "ny":
		var pn := deg_to_rad(envf("NPITCH", 68.0))
		off = Vector3(0, sin(pn), cos(pn)) * game.CAM_OFFSET.length()
	if mode == "bhq":
		var pq := deg_to_rad(envf("QPITCH", 30.0))
		var yw := 0.0
		var o0 := envf("Q5", 12.8)
		var o1 := envf("Q6", 15.4)
		if t > o0:
			var u := clampf((t - o0) / (o1 - o0), 0.0, 1.0)
			yw = deg_to_rad(envf("QYAW", 80.0)) * (u * u * (3.0 - 2.0 * u))
		if t > o1:
			yw = deg_to_rad(envf("QYAW", 80.0))
		off = Vector3(sin(yw) * cos(pq), sin(pq), cos(yw) * cos(pq)) * game.CAM_OFFSET.length()
		cam.fov = 34.0
		st["yaw"] = rad_to_deg(yw)
	if mode == "ronin":
		# portrét hrdiny: nižší úhel a užší objektiv (méně zkreslení zblízka); zoom = vzdálenost / |CAM_OFFSET|
		var pit := deg_to_rad(envf("CAMP", 38.0))
		off = Vector3(0, sin(pit), cos(pit)) * game.CAM_OFFSET.length()
		cam.fov = envf("FOV", 20.0)
	cam.position = cam_focus + off * cam_zoom
	cam.look_at(cam.position - off * cam_zoom, Vector3.UP)
	var pp := cam.unproject_position(p)
	var rec := {"f": frame, "t": snappedf(t, 0.0001), "px": p.x, "pz": p.z, "hx": snappedf(pp.x, 0.1), "hy": snappedf(pp.y, 0.1),
		"cfx": cam_focus.x, "cfz": cam_focus.z, "cz": cam_zoom, "gt": snappedf(game.t, 0.01), "warp": snappedf(game.hole_warp, 0.001),
		"future": game.future_on, "foes": game.foes.size(), "ts": Engine.time_scale}
	if mode == "vac":
		rec["hp"] = snappedf(game.hp, 0.1)
		rec["hpmax"] = game.max_hp
		rec["inside"] = game.vac_inside
		if game.vac_node != null:
			var vw: Vector3 = flat(game.vac_pos)
			var R: float = 15.0 * game.vac_node.scale.x
			var gs := cam.unproject_position(vw)
			rec["gx"] = snappedf(gs.x, 0.1)
			rec["gy"] = snappedf(gs.y, 0.1)
			var exv := cam.unproject_position(vw + Vector3(R, 0, 0))
			var env_ := cam.unproject_position(vw + Vector3(0, 0, R))
			var efv := cam.unproject_position(vw + Vector3(0, 0, -R))
			rec["gvrx"] = snappedf(exv.x - gs.x, 0.1)
			rec["gvry"] = snappedf((env_.y - efv.y) * 0.5, 0.1)
			rec["gvcy"] = snappedf((env_.y + efv.y) * 0.5, 0.1)
			var frozen := 0
			for e in game.foes:
				var nd := e["node"] as Node3D
				if nd == null or not is_instance_valid(nd):
					continue
				var iid: int = nd.get_instance_id()
				var inb := flat(nd.position).distance_to(vw) < R
				if inb:
					frozen += 1
					if not st.has("slot_%d" % iid) and int(st.get("nslot", 0)) < int(envf("VSLOTS", 24)):
						st["nslot"] = int(st.get("nslot", 0)) + 1
						st["slot_%d" % iid] = st["nslot"]
					if st.has("slot_%d" % iid):
						var sl: int = st["slot_%d" % iid]
						var sp3 := cam.unproject_position(nd.position + Vector3(0, 1.2, 0))
						rec["v%dx" % sl] = snappedf(sp3.x, 0.1)
						rec["v%dy" % sl] = snappedf(sp3.y, 0.1)
			rec["frozen"] = frozen
		for k in ["placed", "horde", "go", "in", "out", "leave"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "cards":
		rec["kills"] = game.kills
		rec["cardmode"] = int(st.get("cardmode", 0))
		var vs: Vector2 = cam.get_viewport().get_visible_rect().size
		var gl := ground_hit(cam, Vector2(0, vs.y * 0.5))
		var gr := ground_hit(cam, Vector2(vs.x, vs.y * 0.5))
		st["xl"] = gl.x - 2.0
		st["xr"] = gr.x + 2.0
		var wx: float = st.get("wipe_x", -1.0e9)
		if wx > -1.0e8:
			var gt := ground_hit(cam, Vector2(vs.x * 0.5, 0))
			var gb := ground_hit(cam, Vector2(vs.x * 0.5, vs.y))
			var sa := cam.unproject_position(Vector3(wx, 0, gt.z - 6.0))
			var sb := cam.unproject_position(Vector3(wx, 0, gb.z + 6.0))
			rec["wax"] = snappedf(sa.x, 0.1)
			rec["way"] = snappedf(sa.y, 0.1)
			rec["wbx"] = snappedf(sb.x, 0.1)
			rec["wby"] = snappedf(sb.y, 0.1)
		for k in ["k1", "k2", "k3", "k4", "k5", "k6"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "colossus":
		rec["kills"] = game.kills
		rec["hp"] = snappedf(game.hp, 0.1)
		rec["hpmax"] = game.max_hp
		rec["lopen"] = snappedf(game.levi_open, 0.01)
		rec["ribspawn"] = int(st.get("ribspawn", 0))
		var hs2 := cam.unproject_position(game.levi_heart_pos)
		rec["hx2"] = snappedf(hs2.x, 0.1)
		rec["hy2"] = snappedf(hs2.y, 0.1)
		if game.levi_eye != null and is_instance_valid(game.levi_eye):
			var es := cam.unproject_position(game.levi_eye.global_position)
			rec["ex"] = snappedf(es.x, 0.1)
			rec["ey"] = snappedf(es.y, 0.1)
			rec["ewx"] = snappedf(game.levi_eye.global_position.x, 0.01)
			rec["ewz"] = snappedf(game.levi_eye.global_position.z, 0.01)
		rec["hwx"] = snappedf(game.levi_heart_pos.x, 0.01)
		rec["hwz"] = snappedf(game.levi_heart_pos.z, 0.01)
		rec["eyeyaw"] = snappedf(rad_to_deg(float(st.get("eyeyaw", 0.0))), 0.1)
		rec["ldist"] = snappedf(flat(game.player.position).distance_to(flat(game.Z_LEVI)), 0.1)
		for k in ["go", "near", "open", "spawn1", "heart", "away"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "storm":
		rec["kills"] = game.kills
		rec["crushed"] = int(game.ev_data.get("crushed", 0)) if st.has("storm") else 0
		for k in ["storm", "horde", "horde2"]:
			if st.has(k):
				rec[k] = st[k]
		var hole3 = game.ev_data.get("hole", null) if st.has("storm") else null
		if hole3 != null and is_instance_valid(hole3):
			var hw := flat((hole3 as Node3D).position)
			var hs3 := cam.unproject_position(hw)
			rec["gx"] = snappedf(hs3.x, 0.1)
			rec["gy"] = snappedf(hs3.y, 0.1)
			for pr in [["p", 26.0], ["d", 18.0]]:
				var rad: float = pr[1]
				var ex := cam.unproject_position(hw + Vector3(rad, 0, 0))
				var en := cam.unproject_position(hw + Vector3(0, 0, rad))
				var ef := cam.unproject_position(hw + Vector3(0, 0, -rad))
				rec["g%srx" % pr[0]] = snappedf(ex.x - hs3.x, 0.1)
				rec["g%sry" % pr[0]] = snappedf((en.y - ef.y) * 0.5, 0.1)
				rec["g%scy" % pr[0]] = snappedf((en.y + ef.y) * 0.5, 0.1)
	if mode == "ny":
		var c0n: Vector3 = st["c0"]
		var cs2 := cam.unproject_position(c0n)
		rec["nx0"] = snappedf(cs2.x, 0.1)
		rec["ny0"] = snappedf(cs2.y, 0.1)
		rec["kills"] = game.kills
		for k in ["spawned", "boom", "boom_end"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "bhq":
		var cq: Vector3 = game.Z_HOLE + Vector3(0, 1.5, 0)
		var rgt := cam.global_transform.basis.x
		var cs := cam.unproject_position(cq)
		rec["qx"] = snappedf(cs.x, 0.1)
		rec["qy"] = snappedf(cs.y, 0.1)
		rec["qrs"] = snappedf(cam.unproject_position(cq + rgt * 7.5).x - cs.x, 0.1)
		rec["qring"] = snappedf(cam.unproject_position(cq + rgt * 14.25).x - cs.x, 0.1)
		rec["qdisk"] = snappedf(cam.unproject_position(cq + rgt * 37.2).x - cs.x, 0.1)
		rec["ph"] = String(st.get("ph", ""))
		rec["yaw"] = snappedf(float(st.get("yaw", 0.0)), 0.01)
		rec["qa"] = st.get("qa", [0, 0, 0])
		if st.has("dbg"):
			var sq := []
			for d in st["dbg"]:
				var dp: Vector3 = (d as Node3D).global_position
				var ds := cam.unproject_position(dp)
				var de := cam.unproject_position(dp + rgt * 60.0)
				sq.append([snappedf(ds.x, 0.1), snappedf(ds.y, 0.1), snappedf(de.x - ds.x, 0.1)])
			rec["sq"] = sq
	if mode == "nova":
		var ns := cam.unproject_position(flat(game.Z_NOVA))
		rec["nx"] = snappedf(ns.x, 0.1)
		rec["ny"] = snappedf(ns.y, 0.1)
		rec["nwx"] = snappedf(float(game.Z_NOVA.x), 0.01)
		rec["nwz"] = snappedf(float(game.Z_NOVA.z), 0.01)
		rec["nst"] = String(game.nova_state)
		rec["nt"] = snappedf(float(game.nova_t), 0.01)
		rec["tsc"] = Engine.time_scale
		rec["nk"] = snappedf(float(game.nova_k), 0.01)
		rec["front"] = snappedf(float(game.nova_prog) * float(game.NOVA_R), 0.01) if String(game.nova_state) == "boom" else 0.0
		var rr := cam.unproject_position(flat(game.Z_NOVA) + Vector3(float(game.NOVA_R), 0, 0))
		rec["r60"] = snappedf(rr.x - ns.x, 0.1)
		rec["hd"] = snappedf(flat(game.player.position).distance_to(flat(game.Z_NOVA)), 0.1)
		for k in st:
			if String(k).begins_with("ph_") and k != "ph_prev":
				rec[k] = st[k]
	if mode == "worm":
		var sa := cam.unproject_position(flat(game.Z_PORTAL_A) + Vector3(0, 2.6, 0))
		var sb := cam.unproject_position(flat(game.Z_PORTAL_B) + Vector3(0, 2.6, 0))
		rec["ax"] = snappedf(sa.x, 0.1)
		rec["ay"] = snappedf(sa.y, 0.1)
		rec["bx"] = snappedf(sb.x, 0.1)
		rec["by"] = snappedf(sb.y, 0.1)
		rec["awx"] = snappedf(float(game.Z_PORTAL_A.x), 0.01)
		rec["awz"] = snappedf(float(game.Z_PORTAL_A.z), 0.01)
		rec["bwx"] = snappedf(float(game.Z_PORTAL_B.x), 0.01)
		rec["bwz"] = snappedf(float(game.Z_PORTAL_B.z), 0.01)
		rec["ab"] = snappedf(flat(game.Z_PORTAL_A).distance_to(flat(game.Z_PORTAL_B)), 0.1)
		for k in ["jump1", "jump2"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "ship":
		var es2 = find_ship()
		if es2 != null:
			var sn: Node3D = es2["node"]
			var ss := cam.unproject_position(sn.global_position)
			rec["sx"] = snappedf(ss.x, 0.1)
			rec["sy"] = snappedf(ss.y, 0.1)
			rec["spec"] = String(es2.get("spec", ""))
			rec["cloak"] = snappedf(float(es2.get("cloak", 0.0)), 0.01)
			rec["phase_s"] = int(es2.get("phase", 1))
		for k in st:
			if String(k).begins_with("spec_") or k == "spawned":
				rec[k] = st[k]
	if mode == "void":
		var Vw: Vector3 = flat(game.Z_VOID)
		var vs := cam.unproject_position(Vw)
		rec["vx"] = snappedf(vs.x, 0.1)
		rec["vy"] = snappedf(vs.y, 0.1)
		rec["vwx"] = snappedf(Vw.x, 0.01)
		rec["vwz"] = snappedf(Vw.z, 0.01)
		rec["vin"] = snappedf(float(game.void_in), 0.001)
		rec["gems"] = game.gems.size()
		rec["vd"] = snappedf(flat(game.player.position).distance_to(Vw), 0.1)
		# the eyes nearest to the hero, on screen
		var hp3: Vector3 = flat(game.player.position)
		var eyes: Array = []
		for e in game.void_eyes:
			if is_instance_valid(e):
				eyes.append([flat((e as Node3D).global_position).distance_to(hp3), (e as Node3D).global_position])
		eyes.sort_custom(func(a, b): return a[0] < b[0])
		for i in mini(6, eyes.size()):
			var es := cam.unproject_position(eyes[i][1])
			rec["e%dx" % (i + 1)] = snappedf(es.x, 0.1)
			rec["e%dy" % (i + 1)] = snappedf(es.y, 0.1)
		# the shadows nearest to the hero (they are almost invisible in the dark)
		var sh: Array = []
		for e in game.foes:
			if typeof(e) == TYPE_DICTIONARY and is_instance_valid(e.get("node")):
				var np3: Vector3 = (e["node"] as Node3D).global_position
				sh.append([flat(np3).distance_to(hp3), np3])
		sh.sort_custom(func(a, b): return a[0] < b[0])
		for i in mini(8, sh.size()):
			var ss := cam.unproject_position(sh[i][1])
			rec["s%dx" % (i + 1)] = snappedf(ss.x, 0.1)
			rec["s%dy" % (i + 1)] = snappedf(ss.y, 0.1)
			rec["s%dd" % (i + 1)] = snappedf(sh[i][0], 0.1)
		for k in ["dark", "inside"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "quasar":
		var Qw: Vector3 = flat(game.Z_QUASAR)
		var qs := cam.unproject_position(Qw)
		var qang := float(game.quasar_angle)
		var qe := cam.unproject_position(Qw + Vector3(sin(qang), 0, cos(qang)) * float(game.QUASAR_LEN))
		rec["qx"] = snappedf(qs.x, 0.1)
		rec["qy"] = snappedf(qs.y, 0.1)
		rec["qex"] = snappedf(qe.x, 0.1)
		rec["qey"] = snappedf(qe.y, 0.1)
		rec["qwx"] = snappedf(Qw.x, 0.01)
		rec["qwz"] = snappedf(Qw.z, 0.01)
		rec["qa"] = snappedf(qang, 0.001)
		rec["qb"] = snappedf(float(game.quasar_buff), 0.01)
		for k in ["horde", "buff"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "mag":
		var ms := cam.unproject_position(flat(game.Z_MAGNETAR))
		rec["mx"] = snappedf(ms.x, 0.1)
		rec["my"] = snappedf(ms.y, 0.1)
		rec["mwx"] = snappedf(float(game.Z_MAGNETAR.x), 0.01)
		rec["mwz"] = snappedf(float(game.Z_MAGNETAR.z), 0.01)
		rec["mprog"] = snappedf(float(game.mag_prog), 0.001)
		rec["mt"] = snappedf(float(game.mag_t), 0.01)
		rec["dist"] = snappedf(float(st.get("dist", 0.0)), 0.01)
		rec["hp"] = snappedf(float(game.hp), 0.1)
		rec["vel"] = snappedf(Vector3(game.velocity.x, 0, game.velocity.z).length(), 0.01)
		for k in ["shock", "pulse1", "pulse2", "pulse3", "pulse4"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "white":
		var ws := cam.unproject_position(flat(game.Z_WHITE))
		rec["wx"] = snappedf(ws.x, 0.1)
		rec["wy"] = snappedf(ws.y, 0.1)
		rec["wwx"] = snappedf(float(game.Z_WHITE.x), 0.01)
		rec["wwz"] = snappedf(float(game.Z_WHITE.z), 0.01)
		rec["sling"] = snappedf(100.0 * float(game.sling) / maxf(float(game.speed), 1.0), 0.1)
		rec["kms"] = roundi(float(game.real_speed) * float(game.KMS_PER_UNIT))
		rec["vel"] = snappedf(Vector3(game.velocity.x, 0, game.velocity.z).length(), 0.01)
		rec["wcd"] = snappedf(float(game.white_cd), 0.01)
		rec["dist"] = snappedf(float(st.get("dist", 0.0)), 0.01)
		for k in ["launch1", "launch2"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "levi":
		var el2 = find_levi()
		if OS.get_environment("LPLAN") == "final":
			rec["kills"] = game.kills
			for k in ["breath", "cut", "rift", "dead", "near"]:
				if st.has(k):
					rec[k] = st[k]
			if not game.void_cuts.is_empty():
				var vcf: Dictionary = game.void_cuts[0]
				var vaf := cam.unproject_position(flat(vcf["a"]) + Vector3(0, 1.0, 0))
				var vbf := cam.unproject_position(flat(vcf["b"]) + Vector3(0, 1.0, 0))
				rec["rax"] = snappedf(vaf.x, 0.1)
				rec["ray"] = snappedf(vaf.y, 0.1)
				rec["rbx"] = snappedf(vbf.x, 0.1)
				rec["rby"] = snappedf(vbf.y, 0.1)
				rec["rleft"] = snappedf(float(vcf["t"]), 0.001)
			if el2 != null:
				rec["lhp"] = snappedf(float(el2["hp"]) / maxf(float(el2["hp_max"]), 1.0), 0.001)
		if el2 != null and (OS.get_environment("LPLAN") == "cobra" or OS.get_environment("LPLAN") == "four"):
			for k in ["a1", "a2", "a3", "a4", "k1", "k2", "k3", "k4", "end1", "end2", "end3", "end4"]:
				if st.has(k):
					rec[k] = st[k]
			if el2.has("coil_c"):
				var ccs := cam.unproject_position(flat(el2["coil_c"]))
				rec["ccx"] = snappedf(ccs.x, 0.1)
				rec["ccy"] = snappedf(ccs.y, 0.1)
			rec["sh"] = String(el2.get("shark", ""))
			rec["sst"] = snappedf(float(el2.get("st", 0.0)), 0.001)
			var hn: Vector3 = (el2["node"] as Node3D).position
			var hs := cam.unproject_position(hn)
			rec["lhx"] = snappedf(hs.x, 0.1)
			rec["lhy"] = snappedf(hs.y, 0.1)
			rec["lhh"] = snappedf(hn.y, 0.01)
			if el2.has("bite_at") and bool(el2.get("bite_set", false)):
				var ba: Vector3 = el2["bite_at"]
				var bs := cam.unproject_position(flat(ba))
				var be := cam.unproject_position(flat(ba) + Vector3(6.0, 0, 0))
				var bn := cam.unproject_position(flat(ba) + Vector3(0, 0, 6.0))
				var bf := cam.unproject_position(flat(ba) + Vector3(0, 0, -6.0))
				rec["ax"] = snappedf(bs.x, 0.1)
				rec["ay"] = snappedf(bs.y, 0.1)
				rec["arx"] = snappedf(be.x - bs.x, 0.1)
				rec["ary"] = snappedf((bn.y - bf.y) * 0.5, 0.1)
			var pv: Vector3 = flat(game.player.position)
			var q := cam.unproject_position(pv + Vector3(game.velocity.x, 0, game.velocity.z) * 0.5)
			rec["qx"] = snappedf(q.x, 0.1)
			rec["qy"] = snappedf(q.y, 0.1)
			var ph := cam.unproject_position(game.player.position + Vector3(0, 2.0, 0))
			rec["hcx"] = snappedf(ph.x, 0.1)
			rec["hcy"] = snappedf(ph.y, 0.1)
			rec["spd"] = snappedf(Vector3(game.velocity.x, 0, game.velocity.z).length(), 0.01)
			for k in ["spawned", "bite1", "ring1", "hit1", "miss1", "bite2", "ring2", "hit2", "miss2", "at1", "at2", "pv1", "pv2"]:
				if st.has(k):
					rec[k] = st[k]
		if el2 != null:
			var skel: Skeleton3D = el2["skel"]
			var bl := []
			for i in skel.get_bone_count():
				var gp: Vector3 = (skel.global_transform * skel.get_bone_global_pose(i)).origin
				if cam.is_position_behind(gp):
					bl.append([-9999, -9999])
				else:
					var sp := cam.unproject_position(gp)
					bl.append([snappedf(sp.x, 0.1), snappedf(sp.y, 0.1)])
			rec["bones"] = bl
			# skull outline points in model space (z grows to the tail, snout at z = 0): snout, skull back, jaw tip
			var flip := Basis.from_scale(Vector3(1, 1, -1))
			var bind := Transform3D(flip, Vector3(0, 0, 2.9))
			var sk_g := skel.global_transform
			var pts := {"snout": [0, Vector3(0, 0.3, 0.6)], "skull": [0, Vector3(0, 0.5, 13.0)], "brow": [0, Vector3(0, 2.2, 6.0)],
				"jawtip": [1, Vector3(0, -1.8, 1.2)], "jawpiv": [1, Vector3(0, -1.56, 14.65)]}
			for k in pts:
				var bi: int = pts[k][0]
				var wp: Vector3 = sk_g * skel.get_bone_global_pose(bi) * bind * (pts[k][1] as Vector3)
				if cam.is_position_behind(wp):
					continue
				var s2 := cam.unproject_position(wp)
				rec[k + "x"] = snappedf(s2.x, 0.1)
				rec[k + "y"] = snappedf(s2.y, 0.1)
			var ln: Node3D = el2["node"]
			var hsp := cam.unproject_position(ln.global_position)
			rec["lx"] = snappedf(hsp.x, 0.1)
			rec["ly"] = snappedf(hsp.y, 0.1)
			rec["lyw"] = snappedf(ln.global_position.y, 0.01)
			rec["shark"] = String(el2.get("shark", ""))
			rec["lunge"] = snappedf(float(el2.get("lunge", 0.0)), 0.01)
			if el2.has("jaw"):
				rec["jaw"] = snappedf(float((el2["jaw"] as Node3D).rotation.x), 0.001)
		for k in ["spawned", "coil", "down"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "hole":
		var hs2 := cam.unproject_position(flat(game.Z_HOLE))
		rec["holex"] = snappedf(hs2.x, 0.1)
		rec["holey"] = snappedf(hs2.y, 0.1)
		rec["debt"] = snappedf(float(game.hole_debt), 0.01)
		rec["hwx"] = snappedf(float(game.Z_HOLE.x), 0.01)
		rec["hwz"] = snappedf(float(game.Z_HOLE.z), 0.01)
		rec["dist"] = snappedf(float(st.get("dist", 0.0)), 0.01)
		for k in ["orbit", "escape", "jump", "jump_s"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "boss":
		var hs := cam.unproject_position(flat(game.Z_HOLE))
		rec["holex"] = snappedf(hs.x, 0.1)
		rec["holey"] = snappedf(hs.y, 0.1)
		if not b.is_empty():
			var bp3: Vector3 = (b["node"] as Node3D).position
			var bs := cam.unproject_position(flat(bp3))
			rec["bx"] = snappedf(bs.x, 0.1)
			rec["by"] = snappedf(bs.y, 0.1)
			rec["bhp"] = snappedf(float(b["hp"]) / maxf(float(b.get("max_hp", 1.0)), 1.0), 0.001)
			rec["bph"] = int(b.get("phase", 1))
			rec["bdash"] = snappedf(float(b.get("dash", 0.0)), 0.01)
			rec["bwarn"] = snappedf(float(b.get("warn", 0.0)), 0.01)
		for k in ["leap", "boss_t", "dash1", "ph2", "ph3", "dash2", "kill", "dead"]:
			if st.has(k):
				rec[k] = st[k]
	if mode == "ronin":
		var iai = game.iaido
		if iai != null and iai.skel != null:
			var sk: Skeleton3D = iai.skel
			var bl := []
			for i in sk.get_bone_count():
				var gp: Vector3 = (sk.global_transform * sk.get_bone_global_pose(i)).origin
				var sp := cam.unproject_position(gp)
				bl.append([snappedf(sp.x, 0.1), snappedf(sp.y, 0.1)])
			rec["bones"] = bl
			if not st.has("bpar_logged"):
				st["bpar_logged"] = true
				var par := []
				var nm := []
				for i in sk.get_bone_count():
					par.append(sk.get_bone_parent(i))
					nm.append(sk.get_bone_name(i))
				rec["bpar"] = par
				rec["bnames"] = nm
			if iai.sword != null:
				var swn: Node3D = iai.sword
				var hp := cam.unproject_position(swn.global_transform * Vector3(0, 0.75, 0))
				var gd := cam.unproject_position(swn.global_transform * Vector3(0, 0.35, 0))
				var tp := cam.unproject_position(swn.global_transform * Vector3(0, -0.95, 0))
				rec["sw"] = [snappedf(hp.x, 0.1), snappedf(hp.y, 0.1), snappedf(gd.x, 0.1), snappedf(gd.y, 0.1), snappedf(tp.x, 0.1), snappedf(tp.y, 0.1)]
			rec["ss"] = int(iai.sword_state)
			rec["drt"] = snappedf(float(iai.draw_t), 0.001)
			rec["stk"] = snappedf(float(iai.strike_t), 0.001)
		rec["kills"] = game.kills
		rec["dash"] = snappedf(float(game.dash_t), 0.001)
		for k in ["wave", "slow_start", "draw1", "slow_end", "dash1", "stop", "sheathe", "sheathed", "cut", "rift", "wave1", "wave2", "nova1", "nova2", "gold", "all", "cut1", "cut2", "cut3", "cut4", "cut5", "cut6", "cut7", "cut8"]:
			if st.has(k):
				rec[k] = st[k]
		if OS.get_environment("RPLAN") == "gold":
			rec["caught"] = int(game.ev_data.get("caught", 0)) if game.ev_name == "zlato" else int(st.get("caught_last", 0))
			if game.ev_name == "zlato":
				st["caught_last"] = rec["caught"]
				rec["gleft"] = snappedf(game.ev_t, 0.01)
				# golden ghosts on screen (nearest first): z{i}x / z{i}y / z{i}d for the composer's target brackets
				var zl := []
				for ze in game.ev_data.get("list", []):
					if bool(ze.get("dead", false)) or bool(ze.get("gone", false)):
						continue
					var zn = ze.get("node", null)
					if zn == null or not is_instance_valid(zn):
						continue
					var zp: Vector3 = (zn as Node3D).position + Vector3(0, 1.4, 0)
					if cam.is_position_behind(zp):
						continue
					zl.append([flat(zp).distance_to(p), cam.unproject_position(zp)])
				zl.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
				for zi in zl.size():
					var zs: Vector2 = zl[zi][1]
					rec["z%dx" % (zi + 1)] = snappedf(zs.x, 0.1)
					rec["z%dy" % (zi + 1)] = snappedf(zs.y, 0.1)
					rec["z%dd" % (zi + 1)] = snappedf(float(zl[zi][0]), 0.1)
		if not game.void_cuts.is_empty():
			var vc: Dictionary = game.void_cuts[0]
			var va := cam.unproject_position(flat(vc["a"]) + Vector3(0, 1.0, 0))
			var vb := cam.unproject_position(flat(vc["b"]) + Vector3(0, 1.0, 0))
			rec["rax"] = snappedf(va.x, 0.1)
			rec["ray"] = snappedf(va.y, 0.1)
			rec["rbx"] = snappedf(vb.x, 0.1)
			rec["rby"] = snappedf(vb.y, 0.1)
			rec["rleft"] = snappedf(float(vc["t"]), 0.001)
		var pc := cam.unproject_position(game.player.position + Vector3(0, 2.4, 0))
		rec["pcx"] = snappedf(pc.x, 0.1)
		rec["pcy"] = snappedf(pc.y, 0.1)
		if game.lattice != null:
			var crl := []
			for c in game.lattice.crystals:
				var cp := cam.unproject_position(c["p"])
				crl.append([snappedf(cp.x, 0.1), snappedf(cp.y, 0.1), snappedf(float(c["form"]), 0.01)])
			rec["cr"] = crl
			for k in ["fired", "throw1", "regrown", "wave2"]:
				if st.has(k):
					rec[k] = st[k]
	if mode == "hero":
		rec["dash"] = snappedf(float(game.dash_t), 0.001)
		if st.has("dash_at"):
			rec["dash_at"] = st["dash_at"]
	logf.store_line(JSON.stringify(rec))
	var end_t := 30.0
	if mode == "hero":
		end_t = p2 if p2 > 0.0 else 6.0
	if mode == "ronin":
		end_t = float(st["sheathed"]) + envf("RTAIL", 1.0) if st.has("sheathed") else 40.0
		if OS.get_environment("RPLAN") == "cut":
			end_t = float(st["rift"]) + envf("CTAIL", 2.5) if st.has("rift") else 30.0
		if OS.get_environment("RPLAN") == "crystal":
			end_t = float(st["regrown"]) + envf("XTAIL", 4.0) if st.has("regrown") else 30.0
		if OS.get_environment("RPLAN") == "horde":
			end_t = envf("HDUR", 11.5)
		if OS.get_environment("RPLAN") == "gold":
			end_t = float(st["all"]) + envf("GTAIL", 2.0) if st.has("all") else envf("GDUR", 26.0)
	if mode == "hole":
		end_t = float(st["jump"]) + 3.0 if st.has("jump") else 40.0
	if mode == "bhq":
		end_t = envf("DUR", 17.4)
	if mode == "ny":
		end_t = float(st["boom"]) + envf("NTAIL", 3.6) if st.has("boom") else 20.0
	if mode == "storm":
		end_t = envf("SDUR", 15.0)
	if mode == "vac":
		end_t = envf("VDUR", 14.0)
	if mode == "cards":
		end_t = envf("KDUR", 14.0)
	if mode == "colossus":
		end_t = float(st["heart"]) + envf("LTAIL", 5.0) if st.has("heart") else envf("LDUR", 40.0)
	if mode == "levi":
		end_t = float(OS.get_environment("DUR")) if OS.get_environment("DUR") != "" else 18.0
		if OS.get_environment("LPLAN") == "cobra":
			end_t = float(st["hit2"]) + envf("TAIL2", 2.0) if st.has("hit2") else 40.0
		if OS.get_environment("LPLAN") == "four":
			end_t = float(st["end4"]) + envf("TAIL4", 1.5) if st.has("end4") else 90.0
		if OS.get_environment("LPLAN") == "final":
			end_t = float(st["dead"]) + envf("FTAIL", 2.6) if st.has("dead") else 90.0
	if mode == "white":
		end_t = float(st["launch2"]) + 2.8 if st.has("launch2") else 30.0
	if mode == "mag":
		end_t = float(st["shock"]) + 2.5 if st.has("shock") else 30.0
	if mode == "void":
		end_t = (float(OS.get_environment("VEND")) if OS.get_environment("VEND") != "" else 13.5)
	if mode == "quasar":
		end_t = float(st["buff"]) + (float(OS.get_environment("QEND")) if OS.get_environment("QEND") != "" else 3.0) if st.has("buff") else 20.0
	if mode == "ship":
		end_t = float(OS.get_environment("DUR")) if OS.get_environment("DUR") != "" else 20.0
	if mode == "worm":
		end_t = float(st["jump2"]) + 2.6 if st.has("jump2") else 30.0
	if mode == "nova":
		end_t = 1e9
		if st.has("remnant_f") and frame - int(st["remnant_f"]) > 150:
			end_t = 0.0
	if mode == "boss" and st.has("dead"):
		end_t = float(st["dead"]) + 3.2
	if t > end_t:
		logf.close()
		done = true

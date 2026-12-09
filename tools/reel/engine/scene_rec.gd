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
	game.hp = game.max_hp
	game.barrier = 1.0e9
	if game.ev_name != "":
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
				game.skin = int(p1) if mode == "hero" else (int(OS.get_environment("SKIN")) if OS.get_environment("SKIN") != "" else 1)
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
	game.gvel = Vector3.ZERO
	game.sling = 0.0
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
		drive_levi(t)
	elif mode == "hole":
		drive_hole(t)
	elif mode == "boss":
		drive_boss(t)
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
	if kind == "coil":
		var c: Vector3 = game.player.position
		e["coil_c"] = c
		var rel := node.position - c
		e["orb"] = atan2(rel.z, rel.x)
		var tang := Vector3(-sin(float(e["orb"])), 0.0, cos(float(e["orb"])))
		e["coil_s"] = 1.0 if (e["dir"] as Vector3).dot(tang) >= 0.0 else -1.0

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

func cam_update(dt: float) -> void:
	if not cam_ready:
		return
	var t := clock - t0
	var p: Vector3 = flat(game.player.position)
	var want_f := p
	var want_z := 1.0
	var b := {}
	if mode == "hero":
		want_f = p
		want_z = st["zoom"]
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
			want_f = p.lerp(hp_, 0.3 if p.distance_to(hp_) < 60.0 else 0.0)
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
	var s := clampf(dt * (5.0 if mode == "hero" or mode == "hole" else (9.0 if mode == "white" else 2.4)), 0.0, 1.0)
	cam_focus = cam_focus.lerp(want_f, s)
	cam_zoom = lerpf(cam_zoom, want_z, clampf(dt * 1.8, 0.0, 1.0))
	var cam: Camera3D = game.camera
	cam.position = cam_focus + game.CAM_OFFSET * cam_zoom
	cam.look_at(cam.position - game.CAM_OFFSET * cam_zoom, Vector3.UP)
	var pp := cam.unproject_position(p)
	var rec := {"f": frame, "t": snappedf(t, 0.0001), "px": p.x, "pz": p.z, "hx": snappedf(pp.x, 0.1), "hy": snappedf(pp.y, 0.1),
		"cfx": cam_focus.x, "cfz": cam_focus.z, "cz": cam_zoom, "gt": snappedf(game.t, 0.01), "warp": snappedf(game.hole_warp, 0.001),
		"future": game.future_on, "foes": game.foes.size(), "ts": Engine.time_scale}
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
	if mode == "hero":
		rec["dash"] = snappedf(float(game.dash_t), 0.001)
		if st.has("dash_at"):
			rec["dash_at"] = st["dash_at"]
	logf.store_line(JSON.stringify(rec))
	var end_t := 30.0
	if mode == "hero":
		end_t = p2 if p2 > 0.0 else 6.0
	if mode == "hole":
		end_t = float(st["jump"]) + 3.0 if st.has("jump") else 40.0
	if mode == "levi":
		end_t = float(OS.get_environment("DUR")) if OS.get_environment("DUR") != "" else 18.0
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

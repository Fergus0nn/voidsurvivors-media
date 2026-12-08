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
	if mode == "hole":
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
	var s := clampf(dt * (5.0 if mode == "hero" or mode == "hole" else 2.4), 0.0, 1.0)
	cam_focus = cam_focus.lerp(want_f, s)
	cam_zoom = lerpf(cam_zoom, want_z, clampf(dt * 1.8, 0.0, 1.0))
	var cam: Camera3D = game.camera
	cam.position = cam_focus + game.CAM_OFFSET * cam_zoom
	cam.look_at(cam.position - game.CAM_OFFSET * cam_zoom, Vector3.UP)
	var pp := cam.unproject_position(p)
	var rec := {"f": frame, "t": snappedf(t, 0.0001), "px": p.x, "pz": p.z, "hx": snappedf(pp.x, 0.1), "hy": snappedf(pp.y, 0.1),
		"cfx": cam_focus.x, "cfz": cam_focus.z, "cz": cam_zoom, "gt": snappedf(game.t, 0.01), "warp": snappedf(game.hole_warp, 0.001),
		"future": game.future_on, "foes": game.foes.size(), "ts": Engine.time_scale}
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
	if mode == "boss" and st.has("dead"):
		end_t = float(st["dead"]) + 3.2
	if t > end_t:
		logf.close()
		done = true

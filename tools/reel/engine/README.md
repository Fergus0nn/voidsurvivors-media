# Engine renders in the cloud (real game, vertical 1080x1920, no recording needed)

Used for the "HOW IT WORKS" explainer reels (REEL 25 = gravity slingshot). The game itself runs in the cloud
workspace with software Vulkan (lavapipe) and Godot's Movie Maker writes every frame as a PNG at a fixed fps.

Setup (once per container, ~5 min):
1. `apt-get update && apt-get install -y --no-install-recommends mesa-vulkan-drivers` (lavapipe; Xvfb is preinstalled)
2. Godot 4.7.2 Linux from GitHub: `Godot_v4.7.2-stable_linux.x86_64.zip` → `/root/build/godot/`
3. Stage from Daniel's PC (device_stage_files, ≤50 files per call): `project.godot`, `icon.png(.import)`, `scenes/main.tscn`,
   `scripts/*.gd(.uid)`, `lang/*.json`, `assets/` WITHOUT the `zdroj*` source folders and without `karta/` (hero-select videos).
   Bosses (leviathan/oko/zrout/lod) are only needed if they appear. Copy to a writable `/root/build/proj`.
4. Cloud copy only (never Daniel's file): in `scripts/game_3d.gd` add a steering hook at the top of `read_move_input()`:
   `var test_input := Vector3.INF` above the function and `if test_input != Vector3.INF: return test_input` as its first line.
5. `godot --headless --path /root/build/proj --import` (≈25 s).

Render: `render.sh <tag> <W> <H> <fps> <mode> <margin> <laps>` (writes `override.cfg` with the window size, runs the driver
under xvfb-run, frames → `/root/build/rec/out_<tag>/fNNNNNNNN.png`, log → `<tag>_log.jsonl`).
Speed: ~1.4 s per 1080x1920 frame on 2 CPUs (≈20 min for 14 s at 60 fps). Always dry-run the driver headless first
(`--headless --fixed-fps 60`, seconds) and check the log, then a 540x960 test, then the final.

Driver `sling_rec.gd`: starts a run (Seraphiel, seed 777 → Saturn at (181.45, -110.21)), hides the HUD (all CanvasLayers
except the post-effect one), keeps XP/events/bosses off and absorbs damage (barrier), steers with `test_input`
and directs the camera from a node that runs after the game (`process_priority = 1000`). Every frame it logs hero/planet
screen positions, the planet's screen radius, sling %, km/s → `explain_short.py` solves the exact camera from that
(focus x/z + zoom) and draws trails, predicted paths and gauges that stick to the footage.
Game facts used: Saturn is a solid oval on the flight plane (semi-axes 9.5 × 12.47, centre shifted 1.7 toward the camera),
the stone rings (11–20 from the centre) hurt, slingshot gain = √g · side² · 3 per s, cap +160 % (2.6× speed).

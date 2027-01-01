"""REEL 54 – HOW IT WORKS #11: the false vacuum bubble (render out_vac)."""
from genlib import Reel, first, set_accents

R = Reel("v", "/root/build/rec/out_vac2/f%08d.png", "/root/build/rec/out_vac2/vac2_log.jsonl")
rows = R.rows
t_in, t_leave, t_out = first(rows, "in"), first(rows, "leave"), first(rows, "out")
last = rows[-1]["t"]
# hook: the 2.3 s (while inside) in which the most enemies get frozen
def fz(t):
    return R.rows[min(range(len(R.rows)), key=lambda i: abs(R.rows[i]["t"] - t))].get("frozen", 0)
cands = [r["t"] for r in rows if t_in + 0.5 <= r["t"] <= t_leave - 0.2]
hb = max(cands, key=lambda t: fz(t) - fz(t - 2.0)) if cands else t_leave - 0.3
print("in", t_in, "leave", t_leave, "out", t_out, "hook end", hb, fz(hb - 2.0), "->", fz(hb), "last", last)
ELL = [0.0, 0, "v", "#8fe9ff", "FALSE VACUUM"]
R.seg("hook", 2.3, hb - 2.0, hb + 0.3, {"tags": [[0.0, 2.3, "hero", "YOU", "#5ff2ff"]], "markers": [0.2, 2.3, "v", 48, "#8fe9ff", "", 200],
      "counter": [0.0, 2.3, "frozen", "FROZEN", 1470], "punch": [[0.0, 0.05]]})
R.seg("rewind", 0.25, hb + 0.3, 0.5, {}, True)
R.seg("intro", 2.2, 0.5, 2.7, {"ellipses": [[0.2, 2.2, "v", "#8fe9ff", "FALSE VACUUM"]], "tags": [[0.0, 2.2, "hero", "YOU", "#5ff2ff"]]})
R.seg("crawl", 2.3, t_in + 1.2, t_in + 3.5, {"tags": [[0.0, 2.3, "hero", "YOU", "#5ff2ff"]], "markers": [0.3, 2.3, "v", 48, "#8fe9ff", "", 200],
      "counter": [0.0, 2.3, "frozen", "FROZEN", 1470]})
R.seg("hp", 2.3, t_in + 3.7, t_in + 6.0, {"counter": [0.0, 2.3, "hp", "HP", 1470],
      "tags": [[0.0, 2.3, "hero", "YOU", "#5ff2ff"]]})
R.seg("out", 2.3, t_leave - 0.3, t_leave + 2.0, {"tags": [[0.0, 2.3, "hero", "YOU", "#5ff2ff"]]})
R.seg("end", 2.2, t_leave + 2.0, min(last - 0.05, t_leave + 3.9), {"dim": [[0.0, 0.0], [0.4, 0.35]]})
S = R.starts()
texts = [
    {"t0": 0.05, "t1": S["rewind"], "lines": [["THIS BUBBLE", "#ffffff", 120], ["FREEZES THE HORDE", "#8fe9ff", 124]], "y": 120},
    {"t0": S["intro"] + 0.05, "t1": S["crawl"] - 0.05, "lines": [["FALSE VACUUM:", "#8fe9ff", 120], ["TIME BREAKS INSIDE", "#ffffff", 112]], "y": 120},
    {"t0": S["crawl"] + 0.05, "t1": S["hp"] - 0.05, "lines": [["ENEMIES INSIDE:", "#ffffff", 116], ["20% SPEED", "#8fe9ff", 150]], "y": 120},
    {"t0": S["hp"] + 0.05, "t1": S["out"] - 0.05, "lines": [["BUT YOU LOSE", "#ffffff", 120], ["3 HP EVERY SECOND", "#ff4a6a", 116]], "y": 120},
    {"t0": S["out"] + 0.05, "t1": S["end"] - 0.05, "lines": [["JUMP IN, DODGE,", "#ffffff", 120], ["GET OUT", "#5ff2ff", 150]], "y": 120},
]
kai = [[0.15, "This bubble freezes the horde.", 4], [S["intro"] + 0.1, "It's a false vacuum. Time breaks inside.", 2],
       [S["crawl"] + 0.1, "Enemies crawl at twenty percent speed.", 3], [S["hp"] + 0.1, "But you lose three HP a second.", 3],
       [S["out"] + 0.1, "So jump in, dodge, get out.", 2], [S["end"] + 0.1, "Think you can outrun them? Tomorrow.", 1]]
R.write("reel54_false-vacuum_spec.json", texts, "/root/build/r54/voice/voice.json", kai, "HOW IT WORKS  #11",
        {"t0": S["end"], "single": True, "q": "CAN YOU OUTRUN THEM?", "sub": "FIND OUT TOMORROW", "a": "", "b": ""},
        voice_json="/root/build/r54/voice/voice.json")
set_accents("reel54_audio.json", [[0.0, "vakuum", -6, 2.0], [S["rewind"], "vakuum", -12, 0.3], [S["crawl"] + 0.35, "vakuum", -4, 2.2],
            [S["crawl"] + 1.0, "mraz", -10, 1.0], [S["hp"] + 0.6, "srdce", -7, 0.7], [S["hp"] + 1.6, "srdce", -7, 0.7],
            [S["out"] + 0.3, "srdce", -8, 0.7], [S["out"] + 1.5, "vakuum", -9, 1.2], [S["end"] + 0.1, "vypad_1", -11, 0.6]])
print("dur", R.total(), S)

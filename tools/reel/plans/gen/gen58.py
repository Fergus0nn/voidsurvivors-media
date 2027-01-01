"""REEL 58 – HOW IT WORKS #14: the dead Leviathan colossus (render out_colossus)."""
from genlib import Reel, first, set_accents

R = Reel("l", "/root/build/rec/out_colossus/f%08d.png", "/root/build/rec/out_colossus/colossus_log.jsonl")
rows = R.rows
near, opn, sp1, heart = first(rows, "near"), first(rows, "open"), first(rows, "spawn1"), first(rows, "heart")
last = rows[-1]["t"]
print("near", near, "open", opn, "spawn1", sp1, "heart", heart, "last", rows[-1]["f"], last)
YOU = [0.0, 0, "hero", "YOU", "#5ff2ff"]
R.seg("hook", 2.4, heart - 0.4, heart + 2.0, {"counter": [0.0, 2.4, "hp", "HP", 1470], "flash": [[0.4, 120]],
      "punch": [[0.4, 0.06]], "tags": [[0.0, 2.4, "hero", "YOU", "#5ff2ff"]]})
R.seg("rewind", 0.25, heart + 2.0, near - 0.8, {}, True)
R.seg("approach", 1.75, near - 0.8, near + 0.6, {"counter": [0.0, 1.75, "ldist", "M AWAY", 1470],
      "tags": [[0.0, 1.75, "hero", "YOU", "#5ff2ff"]]})
# no footage twice: ribs end where the heart segment starts (the hook is the usual flash-forward before the rewind)
rb1 = heart - 0.95
R.seg("ribs", 2.1, rb1 - 2.1, rb1, {"counter": [0.0, 2.1, "ribspawn", "SHADOWS SPAWNED", 1470],
      "tags": [[0.0, 2.1, "hero", "YOU", "#5ff2ff"]]})
R.seg("heart", 2.3, rb1, heart + 1.35, {"counter": [0.0, 2.3, "hp", "HP", 1470],
      "tags": [[0.0, 0.95, "hx2,hy2", "THE HEART", "#ff4a6a"]], "flash": [[0.95, 110]], "punch": [[0.95, 0.05]]})
R.seg("elites", 1.8, heart + 1.35, heart + 3.15, {"tags": [[0.0, 1.8, "hero", "YOU", "#5ff2ff"]]})
R.seg("end", 2.2, heart + 3.15, min(last - 0.05, heart + 5.0), {"dim": [[0.0, 0.0], [0.4, 0.35]]})
S = R.starts()
T = R.total()
texts = [
    {"t0": 0.05, "t1": S["rewind"], "lines": [["THIS BOSS IS DEAD", "#ffffff", 110], ["ITS HEART ISN'T", "#ff4a6a", 140]], "y": 120},
    {"t0": S["approach"] + 0.05, "t1": S["ribs"] - 0.05, "lines": [["GET WITHIN", "#ffffff", 120], ["55 METERS...", "#ffd23f", 140]], "y": 120},
    {"t0": S["ribs"] + 0.05, "t1": S["heart"] - 0.05, "lines": [["...AND ITS RIBS", "#ffffff", 116], ["SPAWN SHADOWS", "#c07bff", 136]], "y": 120},
    {"t0": S["heart"] + 0.05, "t1": S["elites"] - 0.05, "lines": [["GRAB THE HEART:", "#ff4a6a", 116], ["FULL HP + 1 LEVEL", "#5ff2ff", 116]], "y": 120},
    {"t0": S["elites"] + 0.05, "t1": S["end"] - 0.05, "lines": [["BUT 4 ELITES", "#ffffff", 130], ["WAKE UP", "#ff4a6a", 160]], "y": 120},
]
kai = [[0.15, "This boss is dead. Its heart isn't.", 4], [S["approach"] + 0.1, "Get within fifty-five meters...", 2],
       [S["ribs"] + 0.1, "...and its ribs start spawning shadows.", 3], [S["heart"] + 0.1, "Grab its heart: full health, extra level.", 4],
       [S["elites"] + 0.3, "But four elites wake up.", 3], [S["end"] + 0.1, "Would you take the heart?", 1]]
R.write("reel58_dead-boss_spec.json", texts, "/root/build/r58/voice/voice.json", kai, "HOW IT WORKS  #14",
        {"t0": S["end"], "single": True, "q": "WOULD YOU TAKE THE HEART?", "sub": "COMMENT BELOW", "a": "", "b": ""},
        voice_json="/root/build/r58/voice/voice.json")
hk = S["heart"] + 0.95
set_accents("reel58_audio.json", [[0.38, "srdce_kolosu", -2, 2.0], [0.42, "leviatan_rev", -5, 1.8], [S["rewind"], "vakuum", -12, 0.3],
            [S["ribs"] + 0.1, "leviatan_rev", -8, 1.6], [S["ribs"] + (sp1 - (rb1 - 2.1)), "portal", -10, 0.9], [hk - 0.02, "srdce_kolosu", -2, 2.0],
            [hk + 0.02, "leviatan_rev", -6, 1.6], [S["elites"] + 0.1, "udalost", -9, 1.2], [S["end"] + 0.1, "vypad_1", -11, 0.6]])
print("dur", T, S)

"""REEL 57 – HOW IT'S MADE: 150 enemies, 0 3D models – every enemy is flat cards (render out_cards)."""
from genlib import Reel, first, set_accents

R = Reel("k", "/root/build/rec/out_cards2/f%08d.png", "/root/build/rec/out_cards2/cards2_log.jsonl")
rows = R.rows
k1, k2, k3, k4, k5, k6 = (first(rows, k) for k in ("k1", "k2", "k3", "k4", "k5", "k6"))
last = rows[-1]["t"]
kill0 = next((r["t"] for r in rows if r.get("kills", 0) > 0), k6 + 1.4)   # the katana needs ~1.4 s for the first draw
print("k", k1, k2, k3, k4, k5, k6, "first kill", kill0, "last", last, "kills", rows[-1].get("kills"))
R.seg("hook", 3.3, k1 - 0.7, k1 + 2.6, {"flash": [[0.7, 90]], "punch": [[0.7, 0.05]]})
R.seg("cards", 1.65, k1 + 2.6, k2 - 0.05, {})
R.seg("wipe", 1.8, k2 - 0.1, k3 + 0.1, {"scanline": [0.0, 1.8]})
R.seg("three", 2.1, k4 - 0.15, k4 + 1.95, {})
R.seg("slice", 2.15, kill0 - 0.15, kill0 + 2.0, {"counter": [0.0, 2.15, "kills", "SLICED", 1470]})
R.seg("end", 1.6, kill0 + 2.0, min(last - 0.05, kill0 + 3.6), {"dim": [[0.0, 0.0], [0.4, 0.35]]})
S = R.starts()
texts = [
    {"t0": 0.05, "t1": S["cards"] - 0.05, "lines": [["150 ENEMIES", "#ffffff", 124], ["0 3D MODELS", "#5ff2ff", 140]], "y": 120},
    {"t0": S["cards"] + 0.05, "t1": S["wipe"] - 0.05, "lines": [["EACH ONE IS", "#ffffff", 124], ["A FLAT CARD", "#5ff2ff", 140]], "y": 120},
    {"t0": S["wipe"] + 0.05, "t1": S["three"] - 0.05, "lines": [["A SHADER PAINTS", "#ffffff", 116], ["THE GHOST", "#c07bff", 140]], "y": 120},
    {"t0": S["three"] + 0.05, "t1": S["slice"] - 0.05, "lines": [["+ A GLOW CARD", "#ff4fd8", 120], ["+ A SHADOW CARD", "#ffd23f", 120]], "y": 120},
    {"t0": S["slice"] + 0.05, "t1": S["end"] - 0.05, "lines": [["THAT'S HOW HUNDREDS", "#ffffff", 104], ["FIT ON SCREEN", "#5ff2ff", 130]], "y": 120},
]
kai = [[0.15, "A hundred fifty enemies. Zero three-D models.", 4], [S["cards"] + 0.05, "Each one is a flat card.", 2],
       [S["wipe"] + 0.05, "A shader paints the ghost on it.", 3], [S["three"] + 0.1, "Plus a glow card, and a shadow.", 2],
       [S["slice"] + 0.1, "That's how hundreds fit on screen.", 4], [S["end"] + 0.1, "Did you ever notice?", 1]]
R.write("reel57_flat-cards_spec.json", texts, "/root/build/r57/voice/voice.json", kai, "HOW IT'S MADE",
        {"t0": S["end"], "single": True, "q": "DID YOU EVER NOTICE?", "sub": "COMMENT BELOW", "a": "", "b": ""},
        voice_json="/root/build/r57/voice/voice.json")
set_accents("reel57_audio.json", [[0.05, "uvod", -12, 1.5], [0.68, "ui_klik", -5, 0.3], [0.7, "krystal", -10, 0.9],
            [S["cards"], "ui_najeti", -9, 0.4], [S["wipe"] + 0.05, "vakuum", -8, 2.0], [S["three"] + 0.1, "ui_klik", -8, 0.3],
            [S["slice"] + 0.15, "sek_0", -5, 0.6], [S["slice"] + 0.6, "sek_1", -5, 0.6], [S["slice"] + 1.1, "sek_2", -5, 0.6],
            [S["slice"] + 1.6, "sek_0", -6, 0.6], [S["end"] + 0.1, "vypad_1", -11, 0.6]])
print("dur", R.total(), S)

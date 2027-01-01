"""Shared helpers for the engine-render reel generators (render log -> explain_short spec + audio accents + voice times)."""
import json, os

PLANS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(log):
    rows = []
    for l in open(log):
        if l.startswith("{"):
            rows.append(json.loads(l))
    return rows


def first(rows, k):
    """Time the render script first logged event k (or None)."""
    for r in rows:
        if k in r:
            return float(r[k])
    return None


def fr_of(rows):
    def fr(t):
        for r in rows:
            if r["t"] >= t:
                return r["f"]
        return rows[-1]["f"]
    return fr


class Reel:
    def __init__(self, take_key, frames, log):
        self.take = {take_key: {"frames": frames, "log": log}}
        self.key = take_key
        self.rows = load(log)
        self.fr = fr_of(self.rows)
        self.segs = []

    def seg(self, name, dur, t0, t1, fx=None, rewind=False):
        sg = {"name": name, "take": self.key, "by": "frame", "dur": dur,
              "map": [[0, self.fr(t0)], [dur, self.fr(t1)]], "fx": dict(fx or {})}
        if rewind:
            sg["fx"]["rewind"] = True
        self.segs.append(sg)

    def starts(self):
        out, t = {}, 0.0
        for s in self.segs:
            out[s["name"]] = round(t, 3)
            t += s["dur"]
        return out

    def total(self):
        return round(sum(s["dur"] for s in self.segs), 3)

    def write(self, spec_name, texts, kai_voice, kai_lines, pill, endcard, voice_json=None):
        spec = {"fps": 30, "takes": self.take, "segments": self.segs, "texts": texts, "stamps": [],
                "kai": {"voice": kai_voice, "lines": kai_lines}, "pill": pill, "endcard": endcard,
                "grade": {"black": 8, "white": 145, "sat": 1.25}}
        json.dump(spec, open(os.path.join(PLANS, spec_name), "w"), indent=1)
        if voice_json:   # keep the wav start times in step with the subtitle times
            v = json.load(open(voice_json))
            for i, ln in enumerate(kai_lines):
                if i < len(v):
                    v[i][0] = ln[0]
            json.dump(v, open(voice_json, "w"))
        return spec


def set_accents(audio_name, accents):
    p = os.path.join(PLANS, audio_name)
    a = json.load(open(p))
    a["accents"] = accents
    json.dump(a, open(p, "w"), indent=1)

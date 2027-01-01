"""'HOW IT WORKS' explainer short: real engine footage rendered in the cloud (vertical, from tools/reel/engine/)
+ data-driven motion graphics drawn from the render log (hero trail, predicted path, gravity field, speed gauge,
speed lines), kinetic captions, stamps, a rewind effect and Kai with his speech bubble.

Usage: python3 explain_short.py spec.json out_video_no_audio.mp4 [--only T0 T1] [--stills t1,t2,...]
spec.json (see plans/reel25_slingshot_spec.json):
{
 "fps": 30, "C": [x, z],                       # world position of the planet the log's sx/sy/sr refer to
 "takes": {"orbit": {"frames": ".../f%08d.png", "log": ".../x_log.jsonl"}},
 "segments": [{"name": "hook", "take": "orbit", "dur": 1.8, "map": [[0, 9.9], [1.8, 11.7]],   # out-local s -> game s
               "fx": {"punch": [[t, amount], ...], "shake": [[t, px]], "flash": [[t, alpha]], "aberr": [[t0, t1, px]],
                      "rewind": true, "freeze_dim": 0.0, "lines": [[t0, t1, k0, k1]], "trail": [t0, t1],
                      "path": [t0, t1, ahead_s], "field": [t0, t1], "gauge": [t0, t1]}}],
 "texts": [{"t0": 0.1, "t1": 1.8, "lines": [["PLANETS ARE", "#ffffff", 118], ["CATAPULTS", "#ffd23f", 150]], "y": 190}],
 "stamps": [{"t0": 3.9, "t1": 4.8, "kind": "bonk"|"check"|"cross"|"max"|"text", "text": "...", "x": 540, "y": 900}],
 "kai": {"voice": ".../voice.json", "lines": [[t, "text", mood]]},
 "pill": "HOW IT WORKS  #1", "endcard": {"t0": 15.7, "a": "BLACK HOLE", "b": "WHITE HOLE", "q": "WHICH ONE NEXT?"}
}
Audio is added afterwards with clean_audio.py (game music + SFX + Kai's voice only).
"""
import bisect, json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
GAME_FONTS = os.environ.get("GAME_FONTS", "/root/build/proj/assets/fonts")
CHAKRA = os.path.join(GAME_FONTS, "ChakraPetch-SemiBold.ttf")
SYNC = os.path.join(GAME_FONTS, "Syncopate-Bold.woff2")
CAM = (0.0, 47.0, 40.0)                       # game CAM_OFFSET
CAM_L = math.sqrt(CAM[1] ** 2 + CAM[2] ** 2)
CA, CB = CAM[1] / CAM_L, CAM[2] / CAM_L
_fonts = {}


def font(path, size):
    k = (path, int(size))
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, int(size))
    return _fonts[k]


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return a + (b - a) * k


def interp(points, t, default=0.0):
    """piecewise-linear [[t, v], ...]"""
    if not points:
        return default
    if t <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * (t - t0) / max(t1 - t0, 1e-9)
    return points[-1][1]


class Take:
    def __init__(self, d, C, W, H):
        self.pat = d["frames"]
        self.foff = int(d.get("foff", 0))         # PNG index = logged frame + foff (turntable.gd: -1)
        self.log = []
        for l in open(d["log"]):
            try:
                self.log.append(json.loads(l))
            except ValueError:
                pass                       # a log still being written ends with a partial line
        for r in self.log:                 # skeleton bones (scene_rec.gd levi mode) -> b0x/b0y ... for callouts
            for i, b in enumerate(r.get("bones", [])):
                if b[0] > -9000:
                    r["b%dx" % i], r["b%dy" % i] = b[0], b[1]
            if "snoutx" in r and "skullx" in r:  # skull centre for callouts
                r["skcx"] = r["snoutx"] * 0.6 + r["skullx"] * 0.4
                r["skcy"] = r["snouty"] * 0.6 + r["skully"] * 0.4
        bp = next((r for r in self.log if "bpar" in r), None)     # humanoid skeleton (ronin mode): parents + names
        if bp:
            for r in self.log:
                r.setdefault("bpar", bp["bpar"])
                r.setdefault("bnames", bp["bnames"])
            for r in self.log:                                   # sword: hilt / guard / tip -> swh / swg / swt
                if "sw" in r:
                    r["swhx"], r["swhy"], r["swgx"], r["swgy"], r["swtx"], r["swty"] = r["sw"]
        self.ts = [r["t"] for r in self.log]
        self.fs = [r["f"] for r in self.log]
        self.C = C
        self.W, self.H = W, H
        self.fpx = (H / 2) / math.tan(math.radians(d.get("fov", 34.0)) / 2)

    def rec_f(self, fno):
        """record by frame number (keeps the game's own slow motion, where t barely moves)"""
        fno = int(round(fno))
        i = bisect.bisect_left(self.fs, fno)
        return self.log[min(max(i, 0), len(self.log) - 1)]

    def rec(self, g):
        i = bisect.bisect_left(self.ts, g)
        i = min(max(i, 0), len(self.ts) - 1)
        if i > 0 and abs(self.ts[i - 1] - g) < abs(self.ts[i] - g):
            i -= 1
        return self.log[i]

    def frame(self, g):
        r = self.rec(g)
        return Image.open(self.pat % (r["f"] + self.foff)).convert("RGB"), r

    def cam(self, r):
        """Camera focus x/z + zoom: logged directly by scene_rec.gd, else solved from the planet's screen centre/radius."""
        if "cfx" in r:
            return r["cfx"], r["cfz"], r["cz"]
        D = self.fpx * 9.5 / max(r["sr"], 1e-3)
        e = (r["sy"] - self.H / 2) * D / (self.fpx * CA)
        fz = self.C[1] - e
        zoom = (D + CB * e) / CAM_L
        fx = self.C[0] - (r["sx"] - self.W / 2) * D / self.fpx
        return fx, fz, zoom

    def project(self, cam, x, z):
        fx, fz, zoom = cam
        e = z - fz
        D = CAM_L * zoom - CB * e
        return (self.W / 2 + self.fpx * (x - fx) / D, self.H / 2 + self.fpx * CA * e / D)

    def path(self, g0, g1, step=1 / 60):
        out, g = [], g0
        while g <= g1 + 1e-9:
            r = self.rec(g)
            out.append((r["px"], r["pz"], r))
            g += step
        return out


def stroke_text(d, xy, txt, f, fill, sw, anchor="mm"):
    a = fill[3] if len(fill) > 3 else 255
    d.text(xy, txt, font=f, fill=fill, stroke_width=sw, stroke_fill=(0, 0, 0, a), anchor=anchor)


def glow(layer, radius, strength=1.0):
    g = layer.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        a = np.asarray(g).astype(np.float32)
        a[..., 3] = np.clip(a[..., 3] * strength, 0, 255)
        g = Image.fromarray(a.astype(np.uint8), "RGBA")
    return g


class Comp:
    def __init__(self, spec, W, H):
        self.sp = spec
        self.W, self.H = W, H
        self.fps = spec.get("fps", 30)
        self.takes = {k: Take(v, spec.get("C", [0.0, 0.0]), W, H) for k, v in spec["takes"].items()}
        self.segs, t = [], 0.0
        for s in spec["segments"]:
            self.segs.append((t, t + s["dur"], s))
            t += s["dur"]
        self.total = t
        yy, xx = np.mgrid[0:H, 0:W]
        rr = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        self.vig = np.clip(1.0 - 0.32 * np.clip(rr - 0.55, 0, 1) ** 1.6, 0, 1)[..., None].astype(np.float32)
        kd = spec["kai"]
        self.kai_img = [Image.open(os.path.join(HERE, "assets", f"kai_{i}.png")).convert("RGBA") for i in range(6)]
        self.voice = json.load(open(kd["voice"])) if kd.get("voice") else []
        self.vdur = []
        for tv, p in self.voice:
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                 capture_output=True, text=True).stdout
            self.vdur.append(float(out.strip() or 1.5))
        self.logo = Image.open(os.path.join(HERE, "assets", "logo.png")).convert("RGBA")
        self.rng = random.Random(7)
        self.bd = self.make_backdrop() if spec.get("backdrop") else None
        self.lines_seed = [(self.rng.random(), self.rng.random(), self.rng.random()) for _ in range(90)]
        self.clean = False

    # ---------------------------------------------------------------- per-frame
    def seg_at(self, T):
        for a, b, s in self.segs:
            if a <= T < b:
                return a, s
        a, b, s = self.segs[-1]
        return a, s

    def render(self, T):
        a, s = self.seg_at(T)
        u = T - a
        take = self.takes[s["take"]]
        g = interp(s["map"], u)
        if s.get("by") == "frame":
            r = take.rec_f(g)
            img = Image.open(take.pat % (r["f"] + take.foff)).convert("RGB")
            g = r["t"]
        else:
            img, r = take.frame(g)
        fx = s.get("fx", {})
        cam = take.cam(r)
        W, H = self.W, self.H
        # ---- footage effects
        arr = np.asarray(img).astype(np.float32)
        gr = self.sp.get("grade")         # optional footage grade: {"black": 8, "white": 150, "sat": 1.25}
        if gr:
            b0, w0 = gr.get("black", 0.0), gr.get("white", 255.0)
            arr = (arr - b0) * (255.0 / max(w0 - b0, 1.0))
            if gr.get("sat", 1.0) != 1.0:
                lum0 = arr.mean(axis=2, keepdims=True)
                arr = lum0 + (arr - lum0) * gr["sat"]
            arr = np.clip(arr, 0, 255)
        wipe_y = None
        wp = fx.get("wipe")
        if wp and wp.get("t0", 0.0) <= u < wp["t1"]:
            old, _ = self.takes[wp["from"]].frame(g)
            oa = np.asarray(old).astype(np.float32)
            k = ease_in_out((u - wp.get("t0", 0.0)) / (wp["t1"] - wp.get("t0", 0.0)))
            if wp.get("dir", "down") == "down":
                wipe_y = int(H * k)
                arr[wipe_y:] = oa[wipe_y:]
                band = slice(max(0, wipe_y - 70), wipe_y)
            else:
                wipe_y = int(H * (1 - k))
                arr[:wipe_y] = oa[:wipe_y]
                band = slice(wipe_y, min(H, wipe_y + 70))
            arr[band] = arr[band] * 1.2 + np.array([3.0, 14.0, 16.0])
        xr = fx.get("xray")
        xr_y = None
        if xr and xr["t0"] <= u <= xr["t1"]:
            k = min(1.0, (u - xr["t0"]) / 0.25, (xr["t1"] - u) / 0.25) * xr.get("amt", 1.0)
            lum = arr.mean(axis=2, keepdims=True)
            xarr = arr * 0.18 + lum * np.array([0.30, 0.52, 0.70]) + np.array([4.0, 10.0, 18.0])
            if xr.get("scan"):
                s0, s1 = xr["scan"]
                xr_y = int(H * ease_in_out((u - s0) / (s1 - s0))) if u < s1 else H
                if u < s0:
                    xr_y = 0
                m = np.zeros((H, 1, 1), np.float32)
                m[:xr_y] = 1.0
            else:
                m = 1.0
            arr = arr * (1 - k * m) + xarr * (k * m)
        if s.get("bg") and self.bd is not None:
            a_ = np.clip((arr.max(axis=2, keepdims=True) - 4.0) / 22.0, 0.0, 1.0)
            arr = arr + self.backdrop(T) * (1.0 - a_)
        if fx.get("rewind"):
            arr = self.vhs(arr, T)
        gl = fx.get("glitch")
        if gl and gl[0] <= u <= gl[1]:
            arr = self.glitch(arr, T, gl[2] if len(gl) > 2 else 1.0)
        sta = fx.get("static")            # lost-signal look: [[u0, u1, amount0, amount1], ...]
        if sta:
            ks = 0.0
            for w in sta:
                if w[0] <= u <= w[1]:
                    ks = max(ks, lerp(w[2], w[3] if len(w) > 3 else w[2], (u - w[0]) / max(w[1] - w[0], 1e-6)))
            if ks > 0.01:
                arr = self.static(arr, T, ks)
        fl = fx.get("flashlight")         # [u0, u1, anchor, radius_px, gain]: lift the dark around a logged point
        if fl and fl[0] <= u <= fl[1] and (fl[2] + "x") in r:
            kf = min(1.0, (u - fl[0]) / 0.4, (fl[1] - u) / 0.3)
            cx, cy, R = r[fl[2] + "x"], r[fl[2] + "y"], fl[3]
            yy, xx = np.ogrid[:H, :W]
            dd = np.sqrt((xx - cx) ** 2 + ((yy - cy) * 1.15) ** 2)
            m = np.clip(1.0 - (dd - R * 0.45) / (R * 0.55), 0.0, 1.0).astype(np.float32)
            m = m * m * (3 - 2 * m)
            arr = arr * (1.0 + (fl[4] - 1.0) * kf * m[..., None]) + (10.0 * kf * m[..., None])
        ab = 0.0
        for t0, t1, px in fx.get("aberr", []):
            if t0 <= u <= t1:
                ab = max(ab, px * (1 - (u - t0) / max(t1 - t0, 1e-6)))
        if ab > 0.5:
            k = int(round(ab))
            arr[..., 0] = np.roll(arr[..., 0], k, axis=1)
            arr[..., 2] = np.roll(arr[..., 2], -k, axis=1)
        arr = np.clip((arr - 128) * 1.08 + 128 + 4, 0, 255) * self.vig
        dim = fx.get("dim", [])
        if dim:
            k = interp(dim, u)
            if k > 0:
                arr *= 1 - k
        img = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
        # ---- data overlays (drawn in footage space, so they follow punch/shake)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tr = fx.get("trail")
        if tr and tr[0] <= u <= tr[1]:
            self.draw_trail(ov, take, cam, g, r, alpha=ease_out((u - tr[0]) / 0.3) * ease_out((tr[1] - u) / 0.3),
                            length=tr[2] if len(tr) > 2 else 1.4)
        pa = fx.get("path")
        if pa and pa[0] <= u <= pa[1]:
            self.draw_path(ov, take, cam, g, pa, u)
        am = fx.get("aim")                # boss aim: arrow hero -> predicted point (qx/qy), danger circle (ax/ay/arx/ary)
        if am:
            self.draw_aim(ov, r, am, u)
        mk = fx.get("markers")            # [u0, u1, prefix, count, color, label, max_dist]
        if mk and mk[0] <= u <= mk[1]:
            self.draw_markers(ov, r, mk, u)
        for rg in fx.get("rings", []):
            if rg[0] <= u <= rg[1]:
                self.draw_ring(ov, take, cam, rg, u - rg[0], min(1.0, (u - rg[0]) / 0.35, (rg[1] - u) / 0.3), r)
        mt_ = fx.get("meteors")               # [u0, u1, {"all": bool, "lead": bool}]: logged meteor circles, aimed ones marked
        if mt_ and mt_[0] <= u <= mt_[1]:
            self.draw_meteors(ov, r, mt_[2] if len(mt_) > 2 else {}, u - mt_[0], min(1.0, (u - mt_[0]) / 0.2, (mt_[1] - u) / 0.2))
        wp_ = fx.get("scanline")              # [u0, u1]: logged scan line wax/way -> wbx/wby
        if wp_ and wp_[0] <= u <= wp_[1] and "wax" in r:
            self.draw_wipe(ov, r, min(1.0, (u - wp_[0]) / 0.15, (wp_[1] - u) / 0.15))
        for dt_ in fx.get("dots", []):       # [u0, u1, {opts}]: logged chain of balls (head + body) + breadcrumb trail
            if dt_[0] <= u <= dt_[1]:
                self.draw_dots(ov, r, dt_[2] if len(dt_) > 2 else {}, u - dt_[0], min(1.0, (u - dt_[0]) / 0.25, (dt_[1] - u) / 0.25))
        for el_ in fx.get("ellipses", []):   # [u0, u1, prefix, color, label]: logged screen ellipse g{p}rx/g{p}ry/g{p}cy around gx
            if el_[0] <= u <= el_[1]:
                self.draw_ellipse(ov, r, el_, u - el_[0], min(1.0, (u - el_[0]) / 0.35, (el_[1] - u) / 0.3))
        fi = fx.get("field")
        if fi and fi[0] <= u <= fi[1]:
            self.draw_field(ov, r, u - fi[0], min(1.0, (u - fi[0]) / 0.35, (fi[1] - u) / 0.3))
        if wipe_y is not None:
            self.draw_scan(ov, wipe_y, fx["wipe"].get("color", "#7ff6ff"))
        if xr and xr["t0"] <= u <= xr["t1"]:
            k = min(1.0, (u - xr["t0"]) / 0.25, (xr["t1"] - u) / 0.25)
            self.draw_skeleton(ov, r, xr, u, k, xr_y)
            if xr_y is not None and 0 < xr_y < H:
                self.draw_scan(ov, xr_y, "#8fe9ff")
        img = Image.alpha_composite(img, ov)
        # ---- camera-ish effects: punch + shake
        k = 1.0
        for tp, amt in fx.get("punch", []):
            if u >= tp:
                k = max(k, 1 + amt * math.exp(-(u - tp) * 6.5))
        sx = sy = 0.0
        for tp, amp in fx.get("shake", []):
            if u >= tp:
                e = amp * math.exp(-(u - tp) * 7.0)
                sx += e * math.sin(u * 63.0)
                sy += e * 0.7 * math.sin(u * 47.0 + 1.3)
        zb = fx.get("zoom", [])
        if zb:
            k *= interp(zb, u, 1.0)
        if k != 1.0 or sx or sy:
            k2 = max(k, 1.0 + (abs(sx) + abs(sy)) / W * 2.2)
            nw, nh = int(W * k2), int(H * k2)
            big = img.resize((nw, nh), Image.BILINEAR)
            ox = (nw - W) / 2 - sx
            oy = (nh - H) / 2 - sy
            zc = fx.get("zoomc")          # zoom toward a point: [x, y] or a logged anchor name ("a" -> ax/ay)
            if zc is not None and r is not None:
                zp = (r.get(zc + "x"), r.get(zc + "y")) if isinstance(zc, str) else tuple(zc)
                if zp[0] is not None and zp[1] is not None:
                    zx, zy = min(max(zp[0], 0), W), min(max(zp[1], 0), H)
                    ox = min(max(zx * k2 - zx - sx, 0), nw - W)
                    oy = min(max(zy * k2 - zy - sy, 0), nh - H)
            img = big.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))
        # ---- speed lines (screen space)
        for t0, t1, k0, k1 in fx.get("lines", []):
            if t0 <= u <= t1:
                kk = lerp(k0, k1, (u - t0) / max(t1 - t0, 1e-6))
                img = Image.alpha_composite(img, self.speed_lines(kk, T))
        if self.clean:                     # footage + data overlays only (cover source)
            return img.convert("RGB")
        # ---- UI layer
        ui = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ga = fx.get("gauge")
        if ga and ga[0] <= u <= ga[1]:
            self.draw_gauge(ui, r, min(1.0, (u - ga[0]) / 0.3), T)
        bb = fx.get("bossbar")
        if bb and bb[0] <= u <= bb[1] and "bhp" in r:
            self.draw_bossbar(ui, r, min(1.0, (u - bb[0]) / 0.3, (bb[1] - u) / 0.2), T)
        if xr and xr["t0"] <= u <= xr["t1"] and xr.get("badge", True):
            dB = ImageDraw.Draw(ui)
            on = int(T * 3) % 2 == 0
            dB.rounded_rectangle([60, 452, 330, 506], 26, fill=(6, 20, 32, 220), outline=(143, 233, 255, 255), width=3)
            dB.ellipse([80, 470, 98, 488], fill=(255, 70, 70, 255 if on else 90))
            dB.text((112, 479), "X-RAY VIEW", font=font(SYNC, 26), fill=(190, 240, 255, 255), anchor="lm")
        pt = fx.get("pulsetimer")
        if pt and pt[0] <= u <= pt[1]:
            self.draw_pulsetimer(ui, r, min(1.0, (u - pt[0]) / 0.3, (pt[1] - u) / 0.25), T, pt[2] if len(pt) > 2 else 6.5)
        cn_ = fx.get("counter")
        if cn_ and cn_[0] <= u <= cn_[1]:
            self.draw_counter(ui, take, g, cn_, min(1.0, (u - cn_[0]) / 0.25, (cn_[1] - u) / 0.25), T)
        sg = fx.get("speedgauge")
        if sg and sg[0] <= u <= sg[1]:
            self.draw_speedgauge(ui, r, min(1.0, (u - sg[0]) / 0.3, (sg[1] - u) / 0.25), T, sg[2] if len(sg) > 2 else 1300.0)
        tg_ = fx.get("timegauge")
        if tg_ and tg_[0] <= u <= tg_[1]:
            self.draw_timegauge(ui, r, min(1.0, (u - tg_[0]) / 0.3, (tg_[1] - u) / 0.25), T)
        dc = fx.get("dualclock")
        if dc and dc[0] <= u <= dc[1]:
            self.draw_dualclock(ui, take, g, min(1.0, (u - dc[0]) / 0.25, (dc[1] - u) / 0.25), T)
        ck = fx.get("clock")
        if ck and ck[0] <= u <= ck[1]:
            self.draw_clock(ui, take, g, u - ck[0], min(1.0, (u - ck[0]) / 0.25, (ck[1] - u) / 0.25))
        for co in fx.get("callouts", []):
            if co[0] <= u <= co[1]:
                self.draw_callout(ui, r, co, u - co[0], min(1.0, (co[1] - u) / 0.2))
        cf = fx.get("cryst")              # Lone Wanderer's crystal ring (log "cr" = [[x, y, form] x5]): numbers + regrow progress
        if cf and "cr" in r:
            self.draw_cryst(ui, r, cf, u)
        tm = fx.get("timer")              # [u0, u1, key, label, x, y]: live decimal countdown from the log (e.g. rleft)
        if tm and tm[0] <= u <= tm[1]:
            self.draw_timer(ui, r, tm, min(1.0, (u - tm[0]) / 0.2, (tm[1] - u) / 0.2))
        for tg in fx.get("tags", []):
            if tg[0] <= u <= tg[1]:
                self.draw_tag(ui, r, tg[2], tg[3], tg[4] if len(tg) > 4 else "#ffffff", min(1.0, (u - tg[0]) / 0.2, (tg[1] - u) / 0.2))
        self.draw_texts(ui, T)
        self.draw_stamps(ui, T)
        if fx.get("rewind"):
            self.rewind_badge(ui, T)
        ff = fx.get("ffwd")
        if ff and ff[0] <= u <= ff[1]:
            self.ffwd_badge(ui, T, ff[2] if len(ff) > 2 else "FAST FORWARD")
        self.draw_end(ui, img, T)
        self.draw_kai(ui, T)
        self.draw_top(ui, T)
        img = Image.alpha_composite(img, ui)
        fl = 0.0
        for tp, al in fx.get("flash", []):
            if tp <= u < tp + 0.18:
                fl = max(fl, al * (1 - (u - tp) / 0.18) ** 2)
        if fl > 0:
            img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (255, 255, 255, int(fl))))
        return img.convert("RGB")

    # ---------------------------------------------------------------- effects
    def make_backdrop(self):
        """Deep-space backdrop behind turntable passes: soft nebula + two drifting star layers."""
        W, H = self.W, self.H
        rnd = np.random.default_rng(27)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        neb = np.zeros((H, W, 3), np.float32)
        noise = Image.fromarray((rnd.random((H // 16, W // 16)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        noise = np.asarray(noise.filter(ImageFilter.GaussianBlur(40))).astype(np.float32) / 255.0
        for cx, cy, sg, col in [(0.25, 0.32, 0.42, (120, 60, 220)), (0.8, 0.68, 0.36, (30, 170, 190)),
                                (0.5, 1.02, 0.5, (150, 50, 170)), (0.85, 0.12, 0.3, (60, 70, 200))]:
            g = np.exp(-(((xx - cx * W) ** 2 + (yy - cy * H) ** 2) / (2 * (sg * W) ** 2)))
            neb += g[..., None] * np.array(col, np.float32) * 0.2
        neb *= (0.55 + 0.9 * noise)[..., None]
        self.bd_neb = np.clip(neb, 0, 60)
        self.bd_stars = []
        for n_, sz, br in [(260, 1, 170), (70, 2, 235)]:
            lay = Image.new("RGB", (W, H + 600), (0, 0, 0))
            d = ImageDraw.Draw(lay)
            for _ in range(n_):
                x, y = rnd.uniform(0, W), rnd.uniform(0, H + 600)
                b = int(br * rnd.uniform(0.35, 1.0))
                tint = (b, b, min(255, b + 25)) if rnd.random() < 0.7 else (min(255, b + 20), b, min(255, b + 30))
                d.ellipse([x - sz, y - sz, x + sz, y + sz], fill=tint)
            if sz > 1:
                lay = Image.blend(lay, lay.filter(ImageFilter.GaussianBlur(4)), 0.35)
            self.bd_stars.append(np.asarray(lay).astype(np.float32))
        return True

    def backdrop(self, T):
        out = self.bd_neb.copy()
        for i, st in enumerate(self.bd_stars):
            off = int(T * (10 + 14 * i)) % 600
            out += st[600 - off:600 - off + self.H] * (0.75 + 0.25 * math.sin(T * (2.1 + i)))
        return out

    BONE_GROUPS = {"spine": ("Hips", "Spine", "Neck", "Head"), "arms": ("Shoulder", "Arm", "Hand"),
                   "legs": ("UpLeg", "Leg", "Foot"), "cloak": ("Cloak", "Cape"), "saya": ("Saya",)}

    def bone_group(self, name):
        for g in ("cloak", "saya", "legs", "arms", "spine"):
            if any(k in name for k in self.BONE_GROUPS[g]):
                if g == "arms" and "Leg" in name:
                    continue
                return g
        return "spine"

    def draw_humanoid(self, ov, r, xr, u, a, ycut=None):
        """X-ray of a rigged hero (scene_rec.gd ronin mode): bones as joints + links to their parents, the head,
        the katana (hilt / guard / tip) and an optional count-up in breadth-first order from the hips.
        xr: kind "humanoid", count [u0, u1], hl [[u0, u1, group]...] (spine/arms/legs/cloak/saya/sword), sword true/false"""
        bones, par, names = r["bones"], r["bpar"], r["bnames"]
        n = len(bones)
        order, seen = [], set()
        roots = [i for i in range(n) if par[i] < 0]
        q = list(roots)
        while q:
            i = q.pop(0)
            if i in seen:
                continue
            seen.add(i)
            order.append(i)
            q += [j for j in range(n) if par[j] == i]
        n_show = n
        if xr.get("count"):
            c0, c1 = xr["count"]
            n_show = int(max(0.0, min(1.0, (u - c0) / (c1 - c0))) * n + 0.0001)
        shown = set(order[:n_show])
        hl = xr.get("hl", "")
        if isinstance(hl, list):
            hl = next((h[2] for h in hl if h[0] <= u <= h[1]), "")
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        col = (215, 245, 255, int(255 * a))
        hot = hexc(xr.get("hot", "#ffd23f"), int(255 * a))
        sc = xr.get("scale", 1.0)
        ok = lambda b: -400 < b[0] < self.W + 400 and -400 < b[1] < self.H + 400
        grp = [self.bone_group(nm) for nm in names]
        for i in range(n):                     # links
            p = par[i]
            if p < 0 or i not in shown or p not in shown or not (ok(bones[i]) and ok(bones[p])):
                continue
            c = hot if grp[i] == hl else col
            d.line([tuple(bones[p]), tuple(bones[i])], fill=c, width=int((9 if grp[i] == hl else 6) * sc))
        if "Head" in names and names.index("Head") in shown:      # skull
            hi = names.index("Head")
            ni = names.index("Neck") if "Neck" in names else par[hi]
            hx, hy = bones[hi]
            L = math.hypot(hx - bones[ni][0], hy - bones[ni][1])
            rr = max(14.0 * sc, L * 0.9)
            c = hot if hl == "spine" else col
            d.ellipse([hx - rr, hy - rr * 1.15, hx + rr, hy + rr * 0.85], fill=(170, 230, 255, int(40 * a)), outline=c, width=int(6 * sc))
        if xr.get("sword", True) and "swgx" in r and r.get("ss", 0) != 0 and (not xr.get("count") or n_show >= n):
            c = hot if hl in ("sword", "") else col
            d.line([(r["swhx"], r["swhy"]), (r["swgx"], r["swgy"])], fill=c, width=int(9 * sc))
            d.line([(r["swgx"], r["swgy"]), (r["swtx"], r["swty"])], fill=c, width=int(6 * sc))
            gx, gy = r["swgx"], r["swgy"]
            d.ellipse([gx - 9 * sc, gy - 9 * sc, gx + 9 * sc, gy + 9 * sc], outline=c, width=int(4 * sc))
        newest = order[n_show - 1] if 0 < n_show <= n else -1
        for i in range(n):                     # joints
            if i not in shown or not ok(bones[i]):
                continue
            x, y = bones[i]
            rr = (11 if grp[i] in ("spine", "saya") else 8) * sc
            c = hot if (grp[i] == hl or i == newest and u < (xr.get("count") or [0, -1])[1] + 0.05) else col
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(8, 18, 30, int(215 * a)), outline=c, width=int(4 * sc))
        if ycut is not None:
            cut = Image.new("L", ov.size, 0)
            ImageDraw.Draw(cut).rectangle([0, 0, self.W, ycut], fill=255)
            lay.putalpha(ImageChops.multiply(lay.getchannel("A"), cut))
        ov.alpha_composite(glow(lay, 10, 1.8))
        ov.alpha_composite(lay)
        cn = xr.get("count")
        if cn and cn[0] <= u and n_show > 0:
            bx = xr.get("badge_xy")
            dd = ImageDraw.Draw(ov)
            if bx:
                dd.text((bx[0], bx[1]), str(n_show), font=font(CHAKRA, xr.get("badge_size", 150)), fill=hot, anchor="mm",
                        stroke_width=8, stroke_fill=(0, 0, 0, int(255 * a)))
            elif newest >= 0 and ok(bones[newest]):
                x, y = bones[newest]
                dd.text((x + 24, y - 30), str(n_show), font=font(CHAKRA, 54), fill=hot, anchor="lm", stroke_width=5,
                        stroke_fill=(0, 0, 0, int(255 * a)))

    def draw_skeleton(self, ov, r, xr, u, a, ycut=None):
        """X-ray skeleton from logged bone screen positions: skull outline, jaw, spine with vertebrae (+ optional count-up)."""
        bones = r.get("bones")
        if not bones:
            return
        if xr.get("kind") == "humanoid" and "bpar" in r:
            return self.draw_humanoid(ov, r, xr, u, a, ycut)
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        col = (215, 245, 255, int(255 * a))
        hot = hexc(xr.get("hot", "#ffd23f"), int(255 * a))
        spine = ([[r["skullx"], r["skully"]]] if "skullx" in r else [bones[0]]) + bones[2:]
        n_show = len(spine)
        if xr.get("count"):
            c0, c1 = xr["count"]
            n_show = 1 + int(max(0.0, min(1.0, (u - c0) / (c1 - c0))) * (len(spine) - 1) + 0.0001)
        ok = lambda b: b[0] > -9000 and -400 < b[0] < self.W + 400 and -400 < b[1] < self.H + 400
        for i in range(1, n_show):
            p0, p1 = spine[i - 1], spine[i]
            if ok(p0) and ok(p1):
                d.line([tuple(p0), tuple(p1)], fill=col, width=7)
        for i in range(1, n_show):
            b = spine[i]
            if not ok(b):
                continue
            rr = 15 - 9 * i / len(spine)
            # rib-like spikes across the spine
            pa = spine[i - 1] if ok(spine[i - 1]) else b
            dx, dy = b[0] - pa[0], b[1] - pa[1]
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln, dx / ln
            sl = rr * 2.2
            d.line([(b[0] - nx * sl, b[1] - ny * sl), (b[0] + nx * sl, b[1] + ny * sl)], fill=col, width=4)
            fresh = xr.get("count") and i == n_show - 1 and u < xr["count"][1] + 0.05
            d.ellipse([b[0] - rr, b[1] - rr, b[0] + rr, b[1] + rr], fill=(10, 20, 30, int(200 * a)), outline=hot if fresh else col, width=4)
        # skull + jaw: outline built along the snout -> skull-back axis (top-down camera)
        g = lambda k: (r[k + "x"], r[k + "y"]) if k + "x" in r else None
        sn, sk, jt = g("snout"), g("skull"), g("jawtip")
        hl = xr.get("hl", "")
        if isinstance(hl, list):
            hl = next((h[2] for h in hl if h[0] <= u <= h[1]), "")
        if sn and sk:
            ax_, ay_ = sk[0] - sn[0], sk[1] - sn[1]
            L = math.hypot(ax_, ay_) or 1.0
            ux, uy = ax_ / L, ay_ / L
            nx, ny = -uy, ux
            P = lambda s_, w_: (sn[0] + ux * L * s_ + nx * L * w_, sn[1] + uy * L * s_ + ny * L * w_)
            prof = [(0.0, 0.07), (0.12, 0.15), (0.32, 0.22), (0.55, 0.2), (0.8, 0.17), (1.0, 0.1)]
            outline = [P(s_, w_) for s_, w_ in prof] + [P(s_, -w_) for s_, w_ in reversed(prof)]
            c2 = hot if hl == "skull" else col
            d.polygon(outline, fill=(170, 230, 255, int(45 * a)), outline=c2, width=6)
            for sd in (1, -1):
                ex, ey = P(0.36, 0.11 * sd)
                er = max(8.0, L * 0.07)
                d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(5, 12, 22, int(230 * a)), outline=c2, width=5)
            for i in range(1, 5):              # teeth along the snout
                tx, ty = P(0.04 + i * 0.045, 0.0)
                d.line([P(0.04 + i * 0.045, 0.09), P(0.04 + i * 0.045, -0.09)], fill=c2, width=3)
            if jt:
                c3 = hot if hl == "jaw" else col
                for sd in (1, -1):
                    d.line([P(0.9, 0.12 * sd), jt], fill=c3, width=7)
        if ycut is not None:
            cut = Image.new("L", ov.size, 0)
            ImageDraw.Draw(cut).rectangle([0, 0, self.W, ycut], fill=255)
            lay.putalpha(ImageChops.multiply(lay.getchannel("A"), cut))
        ov.alpha_composite(glow(lay, 10, 1.8))
        ov.alpha_composite(lay)
        cn = xr.get("count")
        if cn and cn[0] <= u:
            last = spine[n_show - 1]
            if ok(last) and n_show > 1:
                dd = ImageDraw.Draw(ov)
                dd.text((last[0] + 22, last[1] - 30), str(n_show - 1), font=font(CHAKRA, 54), fill=hot, anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0, int(255 * a)))

    def draw_scan(self, ov, y, colr):
        """Bright scan line of a wipe between two passes."""
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = hexc(colr)
        d.rectangle([0, y - 3, self.W, y + 3], fill=c[:3] + (255,))
        for i in range(14):
            x = self.rng.uniform(0, self.W)
            d.ellipse([x - 4, y - 4 - self.rng.uniform(0, 18), x + 4, y + 4], fill=(255, 255, 255, 220))
        ov.alpha_composite(glow(lay, 18, 2.2))
        ov.alpha_composite(lay)

    def draw_callout(self, ui, r, co, el, fade):
        """Label pill at the side of the frame with a leader line to a body part (anchor logged by turntable.gd)."""
        t0, t1, anc, text, colr, side, ly = co[:7]
        if anc + "x" not in r:
            return
        ax, ay = r[anc + "x"], r[anc + "y"]
        a = min(1.0, el / 0.15) * fade
        if a <= 0:
            return
        c = hexc(colr, int(255 * a))
        f = font(SYNC, 32)
        d = ImageDraw.Draw(ui)
        tw = d.textlength(text, font=f)
        bw, bh = tw + 48, 62
        if side == "l":
            x0, x1 = 40, 40 + bw
            jx = x1
        else:
            x0, x1 = self.W - 40 - bw, self.W - 40
            jx = x0
        k = ease_out((el - 0.08) / 0.3)
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        if k > 0:
            ex, ey = jx + (ax - jx) * k, ly + (ay - ly) * k
            dl.line([(jx, ly), (ex, ey)], fill=c, width=5)
            if k > 0.95:
                pr = 16 + 5 * math.sin(el * 9)
                dl.ellipse([ax - pr, ay - pr, ax + pr, ay + pr], outline=c, width=5)
                dl.ellipse([ax - 6, ay - 6, ax + 6, ay + 6], fill=c)
        ui.alpha_composite(glow(lay, 8, 1.6))
        ui.alpha_composite(lay)
        sc = 0.85 + 0.15 * ease_out(el / 0.2)
        cy = ly
        d.rounded_rectangle([x0, cy - bh / 2 * sc, x1, cy + bh / 2 * sc], 30, fill=(8, 6, 20, int(225 * a)), outline=c, width=4)
        d.text(((x0 + x1) / 2, cy + 1), text, font=f, fill=c, anchor="mm")

    def vhs(self, arr, T):
        H, W = arr.shape[:2]
        rnd = np.random.default_rng(int(T * 1000))
        out = arr.copy()
        y = 0
        while y < H:
            h = int(rnd.integers(20, 90))
            off = int(rnd.normal(0, 10))
            out[y:y + h] = np.roll(out[y:y + h], off, axis=1)
            y += h
        g = out.mean(axis=2, keepdims=True)
        out = out * 0.55 + g * 0.45
        out[..., 2] *= 1.12
        out[::3] *= 0.72
        out += rnd.normal(0, 14, out.shape[:2])[..., None]
        band = int((T * 900) % H)
        out[band:band + 26] = out[band:band + 26] * 0.4 + 150
        return np.clip(out, 0, 255)

    def speed_lines(self, k, T):
        """Anime-style speed lines: streaks from just inside the frame edge pointing at the centre."""
        W, H = self.W, self.H
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        n = int(24 + 70 * k)
        cx, cy = W / 2, H * 0.47
        for i in range(n):
            a0, l0, w0 = self.lines_seed[i % len(self.lines_seed)]
            ang = a0 * math.tau + int(T * 15) * 0.37 * (1 + i % 3)
            jitter = (math.sin(T * 37 + i * 5.1) + 1) / 2
            s0 = 0.62 + 0.22 * jitter - 0.12 * k
            s1 = s0 + (0.25 + 0.45 * l0) * (0.6 + 0.6 * k)
            c, sn = math.cos(ang), math.sin(ang)
            x0, y0 = cx + c * W * 0.5 * s0 * 1.25, cy + sn * H * 0.5 * s0
            x1, y1 = cx + c * W * 0.5 * s1 * 1.25, cy + sn * H * 0.5 * s1
            al = int(min(255, 60 + 150 * k) * (0.35 + 0.65 * w0))
            d.line([(x0, y0), (x1, y1)], fill=(235, 245, 255, al), width=int(2 + 5 * w0 * (0.5 + k)))
        return lay

    def static(self, arr, T, k):
        """Lost signal: coarse grain, washed-out colour, scanlines and a rolling bright band."""
        H, W = arr.shape[:2]
        rnd = np.random.default_rng(int(T * 1009) + 11)
        g = rnd.normal(0.0, 1.0, (H // 3 + 1, W // 3 + 1)).astype(np.float32)
        g = np.repeat(np.repeat(g, 3, axis=0), 3, axis=1)[:H, :W, None]
        lum = arr.mean(axis=2, keepdims=True)
        out = arr * (1 - 0.7 * k) + lum * (0.7 * k)
        out = out + g * (70.0 * k) + 18.0 * k
        out[::4] *= (1 - 0.4 * k)
        band = int((T * 900) % (H + 200)) - 100
        out[max(0, band):max(0, band + 60)] += 40 * k
        return np.clip(out, 0, 255)

    def draw_markers(self, ov, r, mk, u):
        """Target brackets around things the camera can't show (logged screen points <prefix>1..N)."""
        u0, u1, pre, n, col = mk[:5]
        lab = mk[5] if len(mk) > 5 else ""
        maxd = mk[6] if len(mk) > 6 else 1e9
        d = ImageDraw.Draw(ov)
        for i in range(1, n + 1):
            kx = pre + "%dx" % i
            if kx not in r or r.get(pre + "%dd" % i, 0.0) > maxd:
                continue
            t0 = u0 + 0.07 * (i - 1)
            if u < t0:
                continue
            a = max(0.0, min(1.0, (u - t0) / 0.15, (u1 - u) / 0.2))
            x, y = r[kx], r[pre + "%dy" % i]
            if not (-60 < x < self.W + 60 and -60 < y < self.H + 60):
                continue
            sz = 46 * (1 + 0.35 * max(0.0, 1 - (u - t0) / 0.25))
            L = 20
            c = hexc(col, int(255 * a))
            for sx_, sy_ in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                cx_, cy_ = x + sx_ * sz, y + sy_ * sz
                d.line([(cx_, cy_), (cx_ - sx_ * L, cy_)], fill=c, width=6)
                d.line([(cx_, cy_), (cx_, cy_ - sy_ * L)], fill=c, width=6)
            if lab:
                f = font(MONO, 26)
                d.text((x, y - sz - 22), lab, font=f, fill=c, anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, int(255 * a)))

    def draw_aim(self, ov, r, am, u):
        """Where a boss aims (scene_rec.gd levi mode, LPLAN=cobra): a dashed arrow from the hero's ground point (hx/hy)
        to the point he will reach in 0.5 s (qx/qy) with a ghost ring + label, and the danger circle (ax/ay, radii arx/ary).
        am: {"arrow": [u0, u1], "ring": [u0, u1], "lab_arrow": "...", "lab_ring": "...", "col": "#ff4fd8"}"""
        col = am.get("col", "#ff4fd8")
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        labels = []
        ar = am.get("arrow")
        if ar and ar[0] <= u <= ar[1] and "qx" in r:
            a = max(0.0, min(1.0, (u - ar[0]) / 0.2, (ar[1] - u) / 0.2))
            c = hexc(col, int(255 * a))
            x0, y0, x1, y1 = r["hx"], r["hy"], r["qx"], r["qy"]
            L = math.hypot(x1 - x0, y1 - y0)
            grow = ease_out((u - ar[0]) / 0.35)
            x1, y1 = x0 + (x1 - x0) * grow, y0 + (y1 - y0) * grow
            L *= grow
            if L > 30:
                ux, uy = (x1 - x0) / L, (y1 - y0) / L
                px, py = -uy, ux
                n = int((L - 30) // 28) + 1
                for i in range(n):
                    s0, s1 = i * 28.0, min(L - 30, i * 28.0 + 16.0)
                    if s1 > s0:
                        dl.line([(x0 + ux * s0, y0 + uy * s0), (x0 + ux * s1, y0 + uy * s1)], fill=c, width=8)
                dl.polygon([(x1, y1), (x1 - ux * 38 + px * 20, y1 - uy * 38 + py * 20), (x1 - ux * 38 - px * 20, y1 - uy * 38 - py * 20)], fill=c)
            if grow > 0.95:
                dl.ellipse([x1 - 30, y1 - 21, x1 + 30, y1 + 21], outline=c, width=6)
            if am.get("lab_arrow"):
                labels.append((x1, y1 - 62, am["lab_arrow"], c, a))
        rg = am.get("ring")
        if rg and rg[0] <= u <= rg[1] and "ax" in r:
            a = max(0.0, min(1.0, (u - rg[0]) / 0.15, (rg[1] - u) / 0.2))
            c = hexc(am.get("ring_col", col), int(255 * a))
            cx, cy, rx, ry = r["ax"], r["ay"], abs(r.get("arx", 60.0)), abs(r.get("ary", 40.0))
            pop = 1.0 + 0.35 * max(0.0, 1.0 - (u - rg[0]) / 0.25) + 0.04 * math.sin(u * 14.0)
            dl.ellipse([cx - rx * pop, cy - ry * pop, cx + rx * pop, cy + ry * pop], outline=c, width=9)
            dl.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=c)
            if am.get("lab_ring") and u <= am.get("lab_ring_t1", 1e9):
                la = a * max(0.0, min(1.0, (am.get("lab_ring_t1", 1e9) - u) / 0.15))
                labels.append((cx, cy - ry * pop - 44, am["lab_ring"], hexc(am.get("ring_col", col), int(255 * la)), la))
        ov.alpha_composite(glow(lay, 10, 1.7))
        ov.alpha_composite(lay)
        d = ImageDraw.Draw(ov)
        f = font(SYNC, 34)
        for x, y, txt, c, a in labels:
            x = min(max(x, 40 + d.textlength(txt, font=f) / 2), self.W - 40 - d.textlength(txt, font=f) / 2)
            d.text((x, y), txt, font=f, fill=c, anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, int(255 * a)))

    def draw_typed(self, ui, tx, el, rem):
        """Typewriter title: characters appear one by one with a blinking block cursor."""
        d = ImageDraw.Draw(ui)
        cps = tx["type"]
        n_total = int(el / cps)
        out = max(0.0, min(1.0, rem / 0.15))
        y = tx.get("y", 200)
        used = 0
        fp = MONO if tx.get("mono") else ANTON
        for txt, c, size in tx["lines"]:
            s_ = size
            f = font(fp, s_)
            while d.textlength(txt, font=f) > self.W - 80 and s_ > 30:
                s_ -= 4
                f = font(fp, s_)
            x0 = (self.W - d.textlength(txt, font=f)) / 2
            n = max(0, min(len(txt), n_total - used))
            used += len(txt)
            yc = y + s_ / 2
            if n > 0:
                lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
                dl = ImageDraw.Draw(lay)
                dl.text((x0, yc), txt[:n], font=f, fill=hexc(c, int(255 * out)), anchor="lm",
                        stroke_width=max(5, s_ // 12), stroke_fill=(0, 0, 0, int(255 * out)))
                if tx.get("glow", True):
                    gl_ = Image.new("RGBA", ui.size, (0, 0, 0, 0))
                    ImageDraw.Draw(gl_).text((x0, yc), txt[:n], font=f, fill=hexc(c, int(200 * out)), anchor="lm")
                    ui.alpha_composite(glow(gl_, 14, 1.3))
                ui.alpha_composite(lay)
            typing_here = n < len(txt) and n_total >= used - len(txt)
            done_last = n_total >= used and txt is tx["lines"][-1][0]
            if (typing_here or done_last) and int(el * 3.5) % 2 == 0 and out > 0.5:
                cx_ = x0 + d.textlength(txt[:n], font=f) + 8
                d.rectangle([cx_, yc - s_ * 0.36, cx_ + s_ * 0.42, yc + s_ * 0.36], fill=hexc(c, int(230 * out)))
            if typing_here:
                break
            y += int(s_ * 1.1)

    def glitch(self, arr, T, k):
        """Time-tear: bands of the frame jump sideways, colour channels split, a few frames tint magenta/cyan."""
        H, W = arr.shape[:2]
        rnd = np.random.default_rng(int(T * 997))
        out = arr.copy()
        y = 0
        while y < H:
            h = int(rnd.integers(12, 140))
            if rnd.random() < 0.55 * k:
                off = int(rnd.normal(0, 60 * k))
                out[y:y + h] = np.roll(out[y:y + h], off, axis=1)
            y += h
        sh = int(14 * k)
        out[..., 0] = np.roll(out[..., 0], sh, axis=1)
        out[..., 2] = np.roll(out[..., 2], -sh, axis=1)
        if rnd.random() < 0.35 * k:
            out = out * np.array([1.15, 0.75, 1.2])
        return np.clip(out, 0, 255)

    def draw_bossbar(self, ui, r, a, T):
        d = ImageDraw.Draw(ui)
        x0, x1, y = 110, self.W - 110, 540
        hp = max(0.0, min(1.0, r["bhp"]))
        d.text((self.W / 2, y - 38), "YOUR OTHER SELF", font=font(SYNC, 34), fill=(255, 90, 120, int(255 * a)), anchor="mm",
               stroke_width=4, stroke_fill=(0, 0, 0, int(255 * a)))
        d.rounded_rectangle([x0 - 4, y - 4, x1 + 4, y + 30], 8, fill=(0, 0, 0, int(200 * a)), outline=(255, 90, 120, int(220 * a)), width=3)
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        dl.rectangle([x0, y, x0 + (x1 - x0) * hp, y + 26], fill=(255, 40, 80, int(255 * a)))
        ui.alpha_composite(glow(lay, 8, 1.3))
        ui.alpha_composite(lay)
        for th in (0.66, 0.33):
            xx = x0 + (x1 - x0) * th
            d.line([(xx, y - 6), (xx, y + 32)], fill=(255, 255, 255, int(200 * a)), width=3)
        ph = int(r.get("bph", 1))
        d.text((x1, y + 52), f"PHASE {ph}", font=font(SYNC, 26), fill=(255, 255, 255, int(230 * a)), anchor="rm",
               stroke_width=3, stroke_fill=(0, 0, 0, int(255 * a)))

    def draw_clock(self, ui, take, g, el, a):
        """Game clock; when the log jumps (leap into the future) the digits spin up to the new time."""
        r = take.rec(g)
        val = float(r.get("gt", 0.0))
        jump = None
        for rr in take.log:
            if rr["t"] <= g and rr.get("leap") is not None:
                jump = rr["leap"]
                break
        if jump is not None and g >= jump:
            k = min(1.0, (g - jump) / 0.9)
            val = 0.4 + (val - 0.4) * (1 - (1 - k) ** 2) if k < 1 else val
        m, s_ = int(val) // 60, int(val) % 60
        txt = f"{m:02d}:{s_:02d}"
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        cx, cy = self.W / 2, 760
        d.rounded_rectangle([cx - 250, cy - 105, cx + 250, cy + 105], 30, fill=(10, 4, 22, int(200 * a)), outline=(224, 123, 255, int(255 * a)), width=4)
        d.text((cx, cy), txt, font=font(CHAKRA, 150), fill=(255, 255, 255, int(255 * a)), anchor="mm")
        ui.alpha_composite(glow(lay, 12, 1.2))
        ui.alpha_composite(lay)

    def draw_ring(self, ov, take, cam, rg, el, a, r=None):
        """Dashed circle on the flight plane (world x/z, radius R) with a label pill at its top."""
        t0, t1, cx, cz, R, colr = rg[:6]
        label = rg[6] if len(rg) > 6 else ""
        grow = ease_out(el / 0.5)
        pts = [take.project(cam, cx + math.cos(i / 96 * math.tau) * R * (0.6 + 0.4 * grow),
                            cz + math.sin(i / 96 * math.tau) * R * (0.6 + 0.4 * grow)) for i in range(97)]
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = hexc(colr, int(235 * a))
        off = int(el * 6) % 2
        for i in range(1, len(pts)):
            if (i + off) % 4 != 0:
                d.line([pts[i - 1], pts[i]], fill=c, width=7)
        ov.alpha_composite(glow(lay, 9, 1.5))
        ov.alpha_composite(lay)
        if label:
            at = rg[7] if len(rg) > 7 else "top"
            if at == "hero" and r is not None:  # visible ring point nearest to the hero
                vis = [q for q in pts if 60 < q[0] < self.W - 60 and 470 < q[1] < self.H - 470]
                if not vis:
                    return
                top = min(vis, key=lambda q: (q[0] - r["hx"]) ** 2 + (q[1] - r["hy"]) ** 2)
            elif isinstance(at, list):          # ring point nearest to a screen position
                top = min(pts, key=lambda q: (q[0] - at[0]) ** 2 + (q[1] - at[1]) ** 2)
            else:
                top = min(pts, key=lambda q: q[1] if 0 < q[0] < self.W else 1e9)
            dl = ImageDraw.Draw(ov)
            f = font(SYNC, 30)
            tw = dl.textlength(label, font=f)
            x = min(max(top[0], tw / 2 + 50), self.W - tw / 2 - 50)
            y = min(max(top[1], 480), self.H - 420)
            dl.rounded_rectangle([x - tw / 2 - 22, y - 30, x + tw / 2 + 22, y + 30], 28, fill=(10, 4, 24, int(215 * a)), outline=c, width=3)
            dl.text((x, y), label, font=f, fill=c, anchor="mm")

    def draw_meteors(self, ov, r, o, el, a):
        mets = r.get("mets") or []
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        dl = ImageDraw.Draw(ov)
        for m in mets:
            x, y, rp, prog, aimed = m[0], m[1], m[2], m[3], m[4]
            if aimed and not o.get("aimed", True):
                aimed = 0
            if aimed:
                c = hexc("#ffd23f", int(255 * a))
                pul = 1.0 + 0.08 * math.sin(el * 14)
                rr = rp * 1.25 * pul
                d.ellipse([x - rr, y - rr * 0.62, x + rr, y + rr * 0.62], outline=c, width=9)
                f = font(SYNC, 30)
                lab = o.get("label", "AIMED AT YOU")
                tw = dl.textlength(lab, font=f)
                lx = min(max(x, tw / 2 + 40), self.W - tw / 2 - 40)
                ly = y - rr * 0.62 - 44
                dl.rounded_rectangle([lx - tw / 2 - 20, ly - 28, lx + tw / 2 + 20, ly + 28], 26, fill=(10, 4, 24, int(225 * a)), outline=c, width=3)
                dl.text((lx, ly), lab, font=f, fill=c, anchor="mm")
            elif o.get("all"):
                c = hexc("#ff8a3d", int(170 * a))
                rr = rp * 1.1
                d.ellipse([x - rr, y - rr * 0.62, x + rr, y + rr * 0.62], outline=c, width=4)
        ov.alpha_composite(glow(lay, 8, 1.5))
        ov.alpha_composite(lay)
        if o.get("lead") and "ldx" in r:
            x, y = r["ldx"], r["ldy"]
            c = hexc("#5ff2ff", int(255 * a))
            dl.ellipse([x - 26, y - 26, x + 26, y + 26], outline=c, width=5)
            dl.line([(x - 44, y), (x - 14, y)], fill=c, width=5)
            dl.line([(x + 14, y), (x + 44, y)], fill=c, width=5)
            dl.line([(x, y - 44), (x, y - 14)], fill=c, width=5)
            dl.line([(x, y + 14), (x, y + 44)], fill=c, width=5)
            lab = o.get("lead_label", "YOU IN 1.1 s")
            f = font(SYNC, 28)
            tw = dl.textlength(lab, font=f)
            lx = min(max(x, tw / 2 + 40), self.W - tw / 2 - 40)
            dl.rounded_rectangle([lx - tw / 2 - 18, y + 52, lx + tw / 2 + 18, y + 104], 24, fill=(10, 4, 24, int(225 * a)), outline=c, width=3)
            dl.text((lx, y + 78), lab, font=f, fill=c, anchor="mm")

    def draw_wipe(self, ov, r, a):
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        p0, p1 = (r["wax"], r["way"]), (r["wbx"], r["wby"])
        d.line([p0, p1], fill=hexc("#5ff2ff", int(255 * a)), width=10)
        ov.alpha_composite(glow(lay, 14, 2.2))
        ov.alpha_composite(lay)

    def draw_dots(self, ov, r, o, el, a):
        """Chain of logged balls r["dots"] = [[x, y, r_px], ...] (index 0 = head) with spine lines, optional real sizes,
        breadcrumb trail r["trail"], head-to-tail reveal, numbering and a measured pair ("hl": [i, j, label])."""
        dots = r.get("dots")
        if not dots:
            return
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        n = len(dots)
        rev = float(o.get("reveal", 0.0))
        vis = n if rev <= 0 else int(min(n, max(0, el / rev * n)))
        cb = hexc(o.get("color", "#5ff2ff"), int(255 * a))
        ch = hexc(o.get("head", "#ff4fd8"), int(255 * a))
        if o.get("lines", True):
            for i in range(1, vis):
                p0, p1 = dots[i - 1], dots[i]
                if p0[0] < -999 or p1[0] < -999:
                    continue
                d.line([(p0[0], p0[1]), (p1[0], p1[1])], fill=(235, 230, 255, int(150 * a)), width=4)
        real = o.get("real", False)
        for i in range(vis):
            x, y, rp = dots[i][0], dots[i][1], dots[i][2] if len(dots[i]) > 2 else 10
            if x < -999:
                continue
            rr = max(8.0, rp * float(o.get("scale", 1.0))) if real else (15 if i == 0 else 9)
            pop = 1.0 + 0.5 * max(0.0, 1.0 - (el - (i / n) * rev) / 0.2) if rev > 0 else 1.0
            rr *= pop
            c = ch if i == 0 else cb
            if real:
                d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=c, width=4, fill=c[:3] + (int(40 * a),))
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=c)
            else:
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=c)
        if o.get("trail") and r.get("trail"):
            # the head's breadcrumb trail on top, with dashes flowing from the head towards the tail
            tr = r["trail"]
            ta = int(255 * a * min(1.0, el / 0.4))
            tc = hexc(o.get("trail_color", "#ffd23f"), ta)
            shift = int(el * 12)
            for i in range(1, len(tr)):
                if (i - shift) % 3 != 0:
                    d.line([tuple(tr[i - 1]), tuple(tr[i])], fill=tc, width=9)
        ov.alpha_composite(glow(lay, 8, 1.6))
        ov.alpha_composite(lay)
        dl = ImageDraw.Draw(ov)
        if o.get("numbers") and vis > 1:
            f = font(ANTON, 34)
            for i in [1, 10, 20, n - 1]:
                if i < vis and dots[i][0] > -999:
                    x, y = dots[i][0], dots[i][1]
                    dl.text((x + 20, y - 20), str(i), font=f, fill=(255, 255, 255, int(255 * a)), stroke_width=4, stroke_fill=(10, 4, 24, int(255 * a)))
        hl = o.get("hl")
        if hl and hl[1] < vis:
            p0, p1 = dots[hl[0]], dots[hl[1]]
            if p0[0] > -999 and p1[0] > -999:
                c = hexc("#ffd23f", int(255 * a))
                dl.line([(p0[0], p0[1]), (p1[0], p1[1])], fill=c, width=9)
                for q in (p0, p1):
                    dl.ellipse([q[0] - 16, q[1] - 16, q[0] + 16, q[1] + 16], outline=c, width=6)
                mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                f = font(SYNC, 34)
                tw = dl.textlength(hl[2], font=f)
                mx = min(max(mx, tw / 2 + 40), self.W - tw / 2 - 40)
                my = my - 70
                dl.rounded_rectangle([mx - tw / 2 - 22, my - 30, mx + tw / 2 + 22, my + 30], 28, fill=(10, 4, 24, int(225 * a)), outline=c, width=3)
                dl.text((mx, my), hl[2], font=f, fill=c, anchor="mm")

    def draw_ellipse(self, ov, r, el_, el, a):
        """Dashed ellipse logged per frame in screen space (centre gx / g{p}cy, radii g{p}rx / g{p}ry), label pill on top."""
        pfx, colr = el_[2], el_[3]
        label = el_[4] if len(el_) > 4 else ""
        if "gx" not in r or ("g%srx" % pfx) not in r:
            return
        cx, cy = float(r["gx"]), float(r["g%scy" % pfx])
        grow = 0.6 + 0.4 * ease_out(el / 0.5)
        rx, ry = abs(float(r["g%srx" % pfx])) * grow, abs(float(r["g%sry" % pfx])) * grow
        pts = [(cx + math.cos(i / 120 * math.tau) * rx, cy + math.sin(i / 120 * math.tau) * ry) for i in range(121)]
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = hexc(colr, int(235 * a))
        off = int(el * 8) % 4
        for i in range(1, len(pts)):
            if (i + off) % 5 != 0:
                d.line([pts[i - 1], pts[i]], fill=c, width=8)
        ov.alpha_composite(glow(lay, 9, 1.5))
        ov.alpha_composite(lay)
        if label:
            dl = ImageDraw.Draw(ov)
            f = font(SYNC, 32)
            tw = dl.textlength(label, font=f)
            x = min(max(cx, tw / 2 + 50), self.W - tw / 2 - 50)
            y = min(max(cy - ry, 520), self.H - 420)
            dl.rounded_rectangle([x - tw / 2 - 24, y - 32, x + tw / 2 + 24, y + 32], 30, fill=(10, 4, 24, int(220 * a)), outline=c, width=3)
            dl.text((x, y), label, font=f, fill=c, anchor="mm")

    def draw_pulsetimer(self, ui, r, a, T, period):
        """Countdown ring to the next magnetar pulse (r["mt"] seconds left); flashes PULSE! while the wave runs."""
        cx, cy, R = self.W / 2, 1470, 150
        left = max(0.0, float(r.get("mt", period)))
        live = float(r.get("mprog", -1.0)) >= 0.0
        k = 1.0 - min(1.0, left / period)
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.ellipse([cx - R - 34, cy - R - 34, cx + R + 34, cy + R + 34], fill=(6, 12, 26, int(190 * a)))
        d.arc([cx - R, cy - R, cx + R, cy + R], 0, 360, fill=(255, 255, 255, int(45 * a)), width=22)
        col = (143, 233, 255, int(255 * a))
        if live:
            col = (255, 255, 255, int(255 * a))
            d.arc([cx - R, cy - R, cx + R, cy + R], 0, 360, fill=col, width=22)
        elif k > 0.002:
            d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * k, fill=col, width=22)
        ui.alpha_composite(glow(lay, 10, 1.2 + (1.5 if live else 0.0)))
        ui.alpha_composite(lay)
        d2 = ImageDraw.Draw(ui)
        if live:
            stroke_text(d2, (cx, cy - 6), "PULSE!", font(ANTON, 96), (255, 255, 255, int(255 * a)), 6)
        else:
            stroke_text(d2, (cx, cy - 22), f"{left:.1f}s", font(CHAKRA, 92), (220, 245, 255, int(255 * a)), 6)
            d2.text((cx, cy + 52), "NEXT PULSE", font=font(SYNC, 24), fill=(160, 220, 255, int(235 * a)), anchor="mm")

    def draw_counter(self, ui, take, g, cn, a, T):
        """Big live number from the log (e.g. enemies alive) with a label; drops flash red."""
        key, label = cn[2], cn[3]
        y = cn[4] if len(cn) > 4 else 640
        r = take.rec(g)
        rnd = (lambda x: int(math.ceil(max(float(x), 0.0)))) if (len(cn) > 5 and cn[5] == "ceil") else (lambda x: int(x))
        v = rnd(r.get(key, 0))
        r0 = take.rec(g - 0.25)
        drop = v < rnd(r0.get(key, v))
        d = ImageDraw.Draw(ui)
        cx = self.W / 2
        d.rounded_rectangle([cx - 250, y - 86, cx + 250, y + 86], 30, fill=(10, 6, 24, int(205 * a)), outline=(255, 90, 110, int(255 * a)) if drop else (190, 170, 255, int(255 * a)), width=4)
        col = (255, 90, 110, int(255 * a)) if drop else (255, 255, 255, int(255 * a))
        stroke_text(d, (cx - 70, y), str(v), font(CHAKRA, 130), col, 6)
        d.text((cx + 40, y), label, font=font(SYNC, 30), fill=(220, 210, 255, int(240 * a)), anchor="lm")

    def draw_cryst(self, ui, r, cf, u):
        """cf: {"num": [u0, u1], "grow": [u0, u1], "lab": "DARK MATTER"} – numbered rings on the 5 crystals, and a progress
        arc + percentage on every crystal that is still growing back (form < 1)."""
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        d = ImageDraw.Draw(ui)
        crs = r["cr"]
        nm = cf.get("num")
        if nm and nm[0] <= u <= nm[1]:
            a = max(0.0, min(1.0, (u - nm[0]) / 0.25, (nm[1] - u) / 0.2))
            for i, (x, y, fm) in enumerate(crs):
                if fm < 0.95:
                    continue
                pop = ease_out(min(1.0, max(0.0, (u - nm[0] - i * 0.12) / 0.22)))
                if pop <= 0.0:
                    continue
                rr = 38 * (0.6 + 0.4 * pop)
                c = (95, 242, 255, int(255 * a * pop))
                dl.ellipse([x - rr, y - rr, x + rr, y + rr], outline=c, width=6)
                stroke_text(d, (x, y - rr - 30), str(i + 1), font(CHAKRA, 44), c, 6)
        gr = cf.get("grow")
        if gr and gr[0] <= u <= gr[1]:
            a = max(0.0, min(1.0, (u - gr[0]) / 0.2, (gr[1] - u) / 0.2))
            for (x, y, fm) in crs:
                if fm >= 0.995 and not cf.get("keep_full"):
                    continue
                fm = min(1.0, max(0.0, fm))
                rr = 64
                col = tuple(int(c0 + (c1 - c0) * fm) for c0, c1 in zip((176, 90, 255), (95, 242, 255)))
                c = col + (int(255 * a),)
                dl.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(255, 255, 255, int(60 * a)), width=4)
                if fm > 0.01:
                    dl.arc([x - rr, y - rr, x + rr, y + rr], -90, -90 + 360 * fm, fill=c, width=10)
                lab = cf.get("lab", "DARK MATTER")
                tx = min(max(x, 190), self.W - 190)
                stroke_text(d, (tx, y + rr + 44), f"{int(round(fm * 100))}%", font(CHAKRA, 64), c, 7)
                d.text((tx, y + rr + 98), lab, font=font(SYNC, 26), fill=c, anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, int(255 * a)))
        ui.alpha_composite(glow(lay, 8, 1.5))
        ui.alpha_composite(lay)

    def draw_timer(self, ui, r, tm, a):
        """Decimal countdown read from the log (seconds left), e.g. the void cut's 0.35 s before the rift opens."""
        key, label = tm[2], tm[3]
        x, y = (tm[4], tm[5]) if len(tm) > 5 else (self.W / 2, 640)
        v = max(0.0, float(r.get(key, 0.0)))
        d = ImageDraw.Draw(ui)
        hot = v < 0.08
        col = (255, 90, 110, int(255 * a)) if hot else (255, 255, 255, int(255 * a))
        d.rounded_rectangle([x - 230, y - 80, x + 230, y + 80], 30, fill=(10, 6, 24, int(205 * a)),
                            outline=(255, 90, 110, int(255 * a)) if hot else (190, 170, 255, int(255 * a)), width=4)
        stroke_text(d, (x - 40, y + 4), f"{v:.2f}", font(CHAKRA, 120), col, 6)
        d.text((x + 115, y - 22), "s", font=font(CHAKRA, 60), fill=col, anchor="mm")
        d.text((x, y + 108), label, font=font(SYNC, 28), fill=(220, 210, 255, int(240 * a)), anchor="mm",
               stroke_width=4, stroke_fill=(0, 0, 0, int(255 * a)))

    def draw_speedgauge(self, ui, r, a, T, vmax):
        """Speed dial in km/s (HUD units: 1 game unit/s = 30 km/s), with the multiple of normal flight speed."""
        W = self.W
        cx, cy, R = W / 2, 1470, 205
        v = max(0.0, float(r["vel"]) * 30.0 if "vel" in r else float(r.get("kms", 0)))
        k = min(1.0, v / vmax)
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle([cx - R - 46, cy - R - 40, cx + R + 46, cy + 96], 44, fill=(6, 8, 22, int(175 * a)))
        a0, a1 = 180, 360
        d.arc([cx - R, cy - R, cx + R, cy + R], a0, a1, fill=(255, 255, 255, int(55 * a)), width=26)
        segs = 48
        for i in range(int(segs * k)):
            kk = i / segs
            col = (int(lerp(150, 255, kk)), int(lerp(220, 255, kk)), 255, int(255 * a))
            s0 = a0 + (a1 - a0) * i / segs
            d.arc([cx - R, cy - R, cx + R, cy + R], s0, s0 + (a1 - a0) / segs * 0.8, fill=col, width=26)
        ang = math.radians(a0 + (a1 - a0) * k)
        d.line([(cx, cy), (cx + math.cos(ang) * (R - 20), cy + math.sin(ang) * (R - 20))], fill=(255, 255, 255, int(255 * a)), width=8)
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(255, 255, 255, int(255 * a)))
        ui.alpha_composite(glow(lay, 9, 1.0 + 1.5 * k))
        ui.alpha_composite(lay)
        t2 = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        dt = ImageDraw.Draw(t2)
        mult = v / 315.0
        hot = mult > 2.5
        col = ((255, 255, 255, int(255 * a)) if int(T * 8) % 2 == 0 else (150, 230, 255, int(255 * a))) if hot else (255, 255, 255, int(255 * a))
        stroke_text(dt, (cx, cy - 70), f"{int(round(v)):,} KM/S", font(CHAKRA, 92), col, 6)
        dt.text((cx, cy + 30), "SPEED", font=font(SYNC, 27), fill=(200, 235, 255, int(235 * a)), anchor="mm")
        dt.text((cx, cy + 70), f"\u00d7{mult:.1f} NORMAL", font=font(CHAKRA, 40), fill=(255, 255, 255, int(220 * a)), anchor="mm")
        ui.alpha_composite(t2)

    def draw_timegauge(self, ui, r, a, T):
        """Time speed dial: x1.0 (full) -> x0.5 near the black hole (r["warp"])."""
        W = self.W
        cx, cy, R = W / 2, 1470, 205
        w = max(0.0, min(1.0, float(r.get("warp", 1.0))))
        k = (w - 0.5) / 0.5
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle([cx - R - 46, cy - R - 40, cx + R + 46, cy + 96], 44, fill=(10, 4, 24, int(185 * a)))
        a0, a1 = 180, 360
        d.arc([cx - R, cy - R, cx + R, cy + R], a0, a1, fill=(255, 255, 255, int(55 * a)), width=26)
        segs = 48
        for i in range(int(segs * max(0.0, k) + 0.5)):
            kk = i / segs
            col = (int(lerp(201, 120, 1 - kk)), int(lerp(166, 90, 1 - kk)), 255, int(255 * a))
            s0 = a0 + (a1 - a0) * i / segs
            d.arc([cx - R, cy - R, cx + R, cy + R], s0, s0 + (a1 - a0) / segs * 0.8, fill=col, width=26)
        ang = math.radians(a0 + (a1 - a0) * max(0.0, k))
        d.line([(cx, cy), (cx + math.cos(ang) * (R - 20), cy + math.sin(ang) * (R - 20))], fill=(255, 255, 255, int(255 * a)), width=8)
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(255, 255, 255, int(255 * a)))
        ui.alpha_composite(glow(lay, 9, 1.3))
        ui.alpha_composite(lay)
        t2 = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        dt = ImageDraw.Draw(t2)
        slow = w < 0.95
        col = (201, 166, 255, int(255 * a)) if slow else (255, 255, 255, int(255 * a))
        stroke_text(dt, (cx, cy - 70), f"\u00d7{w:.2f}", font(CHAKRA, 104), col, 6)
        dt.text((cx, cy + 30), "TIME SPEED", font=font(SYNC, 27), fill=(220, 205, 255, int(235 * a)), anchor="mm")
        dt.text((cx, cy + 70), "SLOW MOTION" if slow else "NORMAL", font=font(CHAKRA, 40), fill=(255, 255, 255, int(220 * a)), anchor="mm")
        ui.alpha_composite(t2)

    def draw_dualclock(self, ui, take, g, a, T):
        """Two clocks: YOU (game clock) vs OUT THERE (game clock + time debt). After the jump the YOU clock spins up."""
        r = take.rec(g)
        you = float(r.get("gt", 0.0))
        out = you + float(r.get("debt", 0.0))
        jt = r.get("jump")
        if jt is not None and g >= jt:
            js = float(r.get("jump_s", 0.0))
            k = min(1.0, (g - jt) / 0.9)
            you = (you - js) + js * (1 - (1 - k) ** 2)
            out = max(out, float(r.get("gt", 0.0)))
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for i, (lab, val, colr) in enumerate([("YOU", you, (201, 166, 255)), ("OUT THERE", out, (255, 255, 255))]):
            cx, cy = (290 if i == 0 else 790), 700
            d.rounded_rectangle([cx - 225, cy - 95, cx + 225, cy + 95], 28, fill=(10, 4, 22, int(205 * a)), outline=colr + (int(255 * a),), width=4)
            m, s_ = int(val) // 60, int(val) % 60
            d.text((cx, cy + 8), f"{m:01d}:{s_:02d}", font=font(CHAKRA, 120), fill=colr + (int(255 * a),), anchor="mm")
            d.text((cx, cy - 128), lab, font=font(SYNC, 30), fill=colr + (int(255 * a),), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, int(255 * a)))
        ui.alpha_composite(glow(lay, 10, 1.1))
        ui.alpha_composite(lay)

    def draw_tag(self, ui, r, who, text, colr, a):
        if who == "boss" and "bx" not in r:
            return
        if who == "hole" and "gx" not in r:
            return
        if "," in who:                      # custom logged point: "xkey,ykey"
            kx, ky = who.split(",")
            if kx not in r or ky not in r:
                return
            x, y = r[kx], r[ky]
        else:
            x, y = (r["bx"], r["by"]) if who == "boss" else ((r["gx"], r["gy"]) if who == "hole" else (r["hx"], r["hy"]))
        y -= 230
        d = ImageDraw.Draw(ui)
        f = font(SYNC, 30)
        tw = d.textlength(text, font=f)
        x = min(max(x, tw / 2 + 40), self.W - tw / 2 - 40)
        c = hexc(colr, int(255 * a))
        d.rounded_rectangle([x - tw / 2 - 22, y - 30, x + tw / 2 + 22, y + 30], 26, fill=(8, 4, 18, int(215 * a)), outline=c, width=3)
        d.text((x, y), text, font=f, fill=c, anchor="mm")
        d.polygon([(x - 14, y + 30), (x + 14, y + 30), (x, y + 52)], fill=c)

    def draw_trail(self, ov, take, cam, g, r, alpha=1.0, length=1.4):
        pts = take.path(max(0.0, g - length), g, 1 / 60)
        if len(pts) < 3:
            return
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        n = len(pts)
        xy = [take.project(cam, x, z) for x, z, _ in pts]
        for i in range(1, n):
            k = i / n
            sl = min(1.0, pts[i][2]["sling"] / 160.0)
            if sl < 0.5:          # cyan -> white -> gold as the boost grows
                c0, c1, kk = (95, 242, 255), (255, 255, 255), sl / 0.5
            else:
                c0, c1, kk = (255, 255, 255), (255, 200, 50), (sl - 0.5) / 0.5
            col = tuple(int(lerp(c0[j], c1[j], kk)) for j in range(3)) + (int(255 * k * alpha),)
            d.line([xy[i - 1], xy[i]], fill=col, width=int(3 + 13 * k))
        ov.alpha_composite(glow(lay, 10, 1.6))
        ov.alpha_composite(lay)

    def draw_path(self, ov, take, cam, g, pa, u):
        t0, t1, ahead = pa
        reveal = ease_out((u - t0) / 0.6)
        fade = min(1.0, (t1 - u) / 0.3)
        pts = take.path(g, g + ahead * reveal, 1 / 30)
        if len(pts) < 2:
            return
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        xy = [take.project(cam, x, z) for x, z, _ in pts]
        dash = 0
        for i in range(1, len(xy)):
            if dash % 3 != 2:
                d.line([xy[i - 1], xy[i]], fill=(255, 255, 255, int(235 * fade)), width=9)
            dash += 1
        if len(xy) > 3:
            (x0, y0), (x1, y1) = xy[-3], xy[-1]
            ang = math.atan2(y1 - y0, x1 - x0)
            tip = [(x1 + math.cos(ang) * 26, y1 + math.sin(ang) * 26),
                   (x1 + math.cos(ang + 2.5) * 26, y1 + math.sin(ang + 2.5) * 26),
                   (x1 + math.cos(ang - 2.5) * 26, y1 + math.sin(ang - 2.5) * 26)]
            d.polygon(tip, fill=(255, 255, 255, int(255 * fade)))
        sh = glow(lay, 6)
        ov.alpha_composite(Image.fromarray((np.asarray(sh) * np.array([0, 0, 0, 0.9])).astype(np.uint8), "RGBA"))
        ov.alpha_composite(lay)

    def draw_field(self, ov, r, el, a):
        lay = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        cx, cy, sr = r["sx"], r["sy"] - r["sr"] * 0.12, r["sr"]
        for i in range(4):
            ph = (i / 4 + el * 0.55) % 1.0
            rad = sr * (1.95 - 0.8 * ph)
            al = int(170 * a * math.sin(math.pi * ph))
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(120, 220, 255, al), width=5)
        for i in range(10):
            ang = i / 10 * math.tau + 0.2
            rr = sr * (1.7 - 0.3 * ((el * 1.4 + i * 0.1) % 1.0))
            x, y = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr
            ia = ang + math.pi
            pts = [(x + math.cos(ia) * 26, y + math.sin(ia) * 26), (x + math.cos(ia + 2.4) * 18, y + math.sin(ia + 2.4) * 18),
                   (x + math.cos(ia - 2.4) * 18, y + math.sin(ia - 2.4) * 18)]
            d.polygon(pts, fill=(150, 235, 255, int(230 * a)))
        ov.alpha_composite(glow(lay, 7, 1.3))
        ov.alpha_composite(lay)
        lab = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lab)
        f = font(SYNC, 30)
        tx = min(max(cx + sr * 0.55, 190), self.W - 190)
        ty = min(max(cy - sr * 1.25, 470), self.H - 700)
        dl.rounded_rectangle([tx - 150, ty - 28, tx + 150, ty + 28], 28, fill=(8, 20, 40, int(200 * a)),
                             outline=(120, 220, 255, int(255 * a)), width=3)
        dl.text((tx, ty), "GRAVITY", font=f, fill=(190, 240, 255, int(255 * a)), anchor="mm")
        ov.alpha_composite(lab)

    def draw_gauge(self, ui, r, a, T):
        W = self.W
        cx, cy, R = W / 2, 1470, 205
        sl = max(0.0, r["sling"])
        k = min(1.0, sl / 160.0)
        lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle([cx - R - 46, cy - R - 40, cx + R + 46, cy + 96], 44, fill=(6, 8, 22, int(175 * a)))
        a0, a1 = 180, 360
        d.arc([cx - R, cy - R, cx + R, cy + R], a0, a1, fill=(255, 255, 255, int(55 * a)), width=26)
        segs = 48
        for i in range(int(segs * k)):
            kk = i / segs
            col = (int(lerp(95, 255, min(1, kk * 1.6))), int(lerp(242, 120, max(0, kk - 0.55) / 0.45) if kk > 0.55 else lerp(242, 210, kk / 0.55)),
                   int(lerp(255, 60, min(1, kk * 1.4))), int(255 * a))
            s0 = a0 + (a1 - a0) * i / segs
            d.arc([cx - R, cy - R, cx + R, cy + R], s0, s0 + (a1 - a0) / segs * 0.8, fill=col, width=26)
        for i in range(9):
            ang = math.radians(a0 + (a1 - a0) * i / 8)
            d.line([(cx + math.cos(ang) * (R - 30), cy + math.sin(ang) * (R - 30)),
                    (cx + math.cos(ang) * (R - 46), cy + math.sin(ang) * (R - 46))], fill=(255, 255, 255, int(160 * a)), width=4)
        ang = math.radians(a0 + (a1 - a0) * k)
        d.line([(cx, cy), (cx + math.cos(ang) * (R - 20), cy + math.sin(ang) * (R - 20))], fill=(255, 255, 255, int(255 * a)), width=8)
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(255, 255, 255, int(255 * a)))
        g = glow(lay, 9, 1.0 + k)
        ui.alpha_composite(g)
        ui.alpha_composite(lay)
        t2 = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        dt = ImageDraw.Draw(t2)
        maxed = sl >= 159.0
        col = (255, 210, 63, int(255 * a)) if sl > 100 else (255, 255, 255, int(255 * a))
        if maxed:
            col = (255, 90, 70, int(255 * a)) if int(T * 8) % 2 == 0 else (255, 210, 63, int(255 * a))
        stroke_text(dt, (cx, cy - 70), f"+{int(round(sl))}%", font(CHAKRA, 104), col, 6)
        dt.text((cx, cy + 30), "SLINGSHOT BOOST", font=font(SYNC, 27), fill=(190, 230, 255, int(235 * a)), anchor="mm")
        dt.text((cx, cy + 70), f"{r['kms']} KM/S", font=font(CHAKRA, 40), fill=(255, 255, 255, int(220 * a)), anchor="mm")
        ui.alpha_composite(t2)

    def draw_texts(self, ui, T):
        d = ImageDraw.Draw(ui)
        for tx in self.sp.get("texts", []):
            if not (tx["t0"] <= T < tx["t1"]):
                continue
            el, rem = T - tx["t0"], tx["t1"] - T
            if tx.get("type"):
                self.draw_typed(ui, tx, el, rem)
                continue
            y = tx.get("y", 200)
            for li, (txt, c, size) in enumerate(tx["lines"]):
                kk = ease_out((el - 0.07 * li) / 0.18)
                if kk <= 0:
                    y += int(size * 1.02)
                    continue
                pop = 1 + 0.3 * (1 - kk) ** 2
                out = min(1.0, rem / 0.12)
                s = max(10, int(size * pop * (0.85 + 0.15 * out)))
                f = font(ANTON, s)
                while d.textlength(txt, font=f) > self.W - 70 and s > 40:
                    s -= 4
                    f = font(ANTON, s)
                al = int(255 * min(kk, out))
                lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
                dl = ImageDraw.Draw(lay)
                stroke_text(dl, (self.W / 2, y + size / 2), txt, f, hexc(c, al), max(6, s // 11))
                if li == len(tx["lines"]) - 1 and tx.get("glow", True):
                    gl = Image.new("RGBA", ui.size, (0, 0, 0, 0))
                    ImageDraw.Draw(gl).text((self.W / 2, y + size / 2), txt, font=f, fill=hexc(c, int(al * 0.8)), anchor="mm")
                    ui.alpha_composite(glow(gl, 16, 1.4))
                ui.alpha_composite(lay)
                y += int(size * 1.02)

    def draw_stamps(self, ui, T):
        for st in self.sp.get("stamps", []):
            if not (st["t0"] <= T < st["t1"]):
                continue
            el, rem = T - st["t0"], st["t1"] - T
            k = ease_out(el / 0.16)
            out = min(1.0, rem / 0.15)
            sc = (1.6 - 0.6 * k) * (0.9 + 0.1 * out)
            al = int(255 * min(k * 1.5, 1.0) * out)
            x, y = st.get("x", self.W / 2), st.get("y", 900)
            kind = st["kind"]
            lay = Image.new("RGBA", ui.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            if kind == "bonk":
                R = 190 * sc
                pts = []
                for i in range(24):
                    rr = R if i % 2 == 0 else R * 0.62
                    ang = i / 24 * math.tau + 0.1
                    pts.append((x + math.cos(ang) * rr * 1.25, y + math.sin(ang) * rr))
                d.polygon(pts, fill=(255, 214, 40, al), outline=(0, 0, 0, al), width=8)
                f = font(ANTON, int(130 * sc))
                stroke_text(d, (x, y), st.get("text", "BONK!"), f, (230, 40, 40, al), 8)
            elif kind in ("check", "cross"):
                R = 74 * sc
                col = (61, 220, 120, al) if kind == "check" else (235, 50, 60, al)
                d.ellipse([x - R, y - R, x + R, y + R], fill=col, outline=(255, 255, 255, al), width=7)
                w = int(15 * sc)
                if kind == "check":
                    d.line([(x - R * 0.45, y + R * 0.02), (x - R * 0.1, y + R * 0.38), (x + R * 0.5, y - R * 0.38)], fill=(255, 255, 255, al), width=w, joint="curve")
                else:
                    d.line([(x - R * 0.4, y - R * 0.4), (x + R * 0.4, y + R * 0.4)], fill=(255, 255, 255, al), width=w)
                    d.line([(x - R * 0.4, y + R * 0.4), (x + R * 0.4, y - R * 0.4)], fill=(255, 255, 255, al), width=w)
                if st.get("text"):
                    f = font(ANTON, 74)
                    stroke_text(d, (x + R + 24, y), st["text"], f, (255, 255, 255, al), 7, anchor="lm")
            elif kind == "max":
                f = font(ANTON, int(118 * sc))
                bw = d.textlength(st.get("text", "MAX!"), font=f) + 70
                bh = 150 * sc
                tmp = Image.new("RGBA", (int(bw) + 40, int(bh) + 40), (0, 0, 0, 0))
                dt = ImageDraw.Draw(tmp)
                dt.rounded_rectangle([20, 20, 20 + bw, 20 + bh], 22, fill=(255, 60, 60, al), outline=(255, 255, 255, al), width=8)
                stroke_text(dt, (20 + bw / 2, 20 + bh / 2 + 4), st.get("text", "MAX!"), f, (255, 255, 255, al), 6)
                tmp = tmp.rotate(st.get("rot", -8), expand=True, resample=Image.BICUBIC)
                lay.alpha_composite(tmp, (int(x - tmp.width / 2), int(y - tmp.height / 2)))
            else:
                f = font(ANTON, int(st.get("size", 120) * sc))
                c = hexc(st.get("color", "#ffffff"), al)
                gl = Image.new("RGBA", ui.size, (0, 0, 0, 0))
                ImageDraw.Draw(gl).text((x, y), st["text"], font=f, fill=hexc(st.get("color", "#ffffff"), int(al * 0.9)), anchor="mm")
                ui.alpha_composite(glow(gl, 18, 1.5))
                stroke_text(d, (x, y), st["text"], f, c, max(6, int(f.size / 11)))
                if st.get("sub"):
                    d.text((x, y + f.size * 0.62), st["sub"], font=font(SYNC, 34), fill=(230, 240, 255, al), anchor="mm",
                           stroke_width=4, stroke_fill=(0, 0, 0, al))
            ui.alpha_composite(lay)

    def rewind_badge(self, ui, T):
        d = ImageDraw.Draw(ui)
        if int(T * 6) % 2 == 0:
            d.polygon([(70, 300), (110, 276), (110, 324)], fill=(255, 255, 255, 255))
            d.polygon([(110, 300), (150, 276), (150, 324)], fill=(255, 255, 255, 255))
        d.text((170, 300), "REWIND", font=font(SYNC, 46), fill=(255, 255, 255, 255), anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0, 255))

    def ffwd_badge(self, ui, T, label):
        d = ImageDraw.Draw(ui)
        x, y = 70, 478
        on = int(T * 6) % 2 == 0
        for k in range(2):
            xx = x + k * 40
            d.polygon([(xx, y - 24), (xx + 40, y), (xx, y + 24)], fill=(255, 255, 255, 255 if on else 150))
        d.text((x + 100, y), label, font=font(SYNC, 40), fill=(255, 255, 255, 255), anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0, 255))

    def draw_top(self, ui, T):
        d = ImageDraw.Draw(ui)
        k = T / self.total
        d.rectangle([0, 0, self.W, 10], fill=(255, 255, 255, 50))
        d.rectangle([0, 0, int(self.W * k), 10], fill=(170, 110, 255, 255))
        pill = self.sp.get("pill")
        if pill and T < self.sp.get("endcard", {}).get("t0", 1e9):
            f = font(SYNC, 26)
            tw = d.textlength(pill, font=f)
            x0, y0 = self.W / 2 - tw / 2 - 28, 62
            d.rounded_rectangle([x0, y0, x0 + tw + 56, y0 + 54], 27, fill=(16, 8, 34, 215), outline=(170, 110, 255, 255), width=3)
            d.text((self.W / 2, y0 + 27), pill, font=f, fill=(255, 255, 255, 255), anchor="mm")

    def draw_end(self, ui, img, T):
        ec = self.sp.get("endcard")
        if not ec or T < ec["t0"]:
            return
        el = T - ec["t0"]
        a = ease_out(el / 0.35)
        d = ImageDraw.Draw(ui)
        lg = self.logo
        s = 0.62
        lg2 = lg.resize((int(lg.width * s), int(lg.height * s)), Image.LANCZOS)
        al = np.asarray(lg2).astype(np.float32)
        al[..., 3] *= a
        ui.alpha_composite(Image.fromarray(al.astype(np.uint8), "RGBA"), (int(self.W / 2 - lg2.width / 2), 70))
        q = ec.get("q", "WHICH ONE NEXT?")
        qs = 92
        while qs > 56 and d.textlength(q, font=font(ANTON, qs)) > self.W - 90:
            qs -= 4
        stroke_text(d, (self.W / 2, 400), q, font(ANTON, qs), (255, 255, 255, int(255 * a)), 8)
        if ec.get("single"):              # one open question, no A / B choice
            kk = ease_out((el - 0.15) / 0.35)
            if kk > 0:
                lab = ec.get("sub", "COMMENT BELOW")
                f = font(SYNC, 40)
                tw = d.textlength(lab, font=f)
                cx, cy = self.W / 2, 560
                w, h = (tw + 90) * (0.85 + 0.15 * kk), 104 * (0.85 + 0.15 * kk)
                pul = 1 + 0.04 * math.sin(el * 6)
                d.rounded_rectangle([cx - w * pul / 2, cy - h * pul / 2, cx + w * pul / 2, cy + h * pul / 2], 52, fill=(40, 16, 70, int(235 * kk)),
                                    outline=(170, 110, 255, int(255 * kk)), width=5)
                d.text((cx, cy + 2), lab, font=f, fill=(230, 200, 255, int(255 * kk)), anchor="mm")
            return
        if ec.get("opts"):                # 2x2 grid of choices (e.g. four attacks), no "OR"
            for i, lab in enumerate(ec["opts"][:4]):
                kk = ease_out((el - 0.15 - 0.1 * i) / 0.3)
                if kk <= 0:
                    continue
                fill, tc = ((40, 16, 70), (230, 200, 255)) if i in (0, 3) else ((245, 245, 255), (20, 20, 40))
                cx = self.W / 2 + (-235 if i % 2 == 0 else 235)
                cy = 545 + (i // 2) * 150
                w, h = 420 * (0.8 + 0.2 * kk), 118 * (0.8 + 0.2 * kk)
                pul = 1 + 0.04 * math.sin(el * 7 + i * 2)
                w, h = w * pul, h * pul
                d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 30, fill=fill + (int(240 * kk),),
                                    outline=(170, 110, 255, int(255 * kk)), width=5)
                d.text((cx, cy + 2), lab, font=font(ANTON, 60), fill=tc + (int(255 * kk),), anchor="mm")
            return
        for i, (lab, fill, tc) in enumerate([(ec["a"], (40, 16, 70), (230, 200, 255)), (ec["b"], (245, 245, 255), (20, 20, 40))]):
            kk = ease_out((el - 0.15 - 0.12 * i) / 0.3)
            if kk <= 0:
                continue
            cx = self.W / 2 + (-262 if i == 0 else 262)
            cy = 545
            w, h = 405 * (0.8 + 0.2 * kk), 118 * (0.8 + 0.2 * kk)
            pul = 1 + 0.04 * math.sin(el * 7 + i * 3)
            w, h = w * pul, h * pul
            d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 30, fill=fill + (int(240 * kk),),
                                outline=(170, 110, 255, int(255 * kk)), width=5)
            d.text((cx, cy + 2), lab, font=font(ANTON, 64), fill=tc + (int(255 * kk),), anchor="mm")
        d.text((self.W / 2, 545), "OR", font=font(ANTON, 54), fill=(255, 210, 63, int(255 * a)), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 255))

    def draw_kai(self, ui, T):
        lines = self.sp["kai"]["lines"]
        if not lines or T < lines[0][0] - 0.25:
            return
        cur, idx = None, -1
        for i, ln in enumerate(lines):
            if T >= ln[0] - 0.05:
                cur, idx = ln, i
        if cur is None:
            return
        t0 = cur[0]
        dur = self.vdur[idx] if idx < len(self.vdur) else 1.6
        speaking = t0 <= T <= t0 + dur
        mood = cur[2] if len(cur) > 2 else 1
        el0 = T - (lines[0][0] - 0.25)
        pop = ease_out(el0 / 0.25)
        fr = mood
        if speaking:
            ph = (T - t0) * 9.5
            fr = 5 if (int(ph) % 2 == 0 and (ph % 1) < 0.75) else mood
        k = self.kai_img[fr]
        h = int(300 * (0.6 + 0.4 * pop))
        kw = int(k.width * h / k.height)
        k2 = k.resize((kw, h), Image.LANCZOS)
        bob = math.sin(T * 3.1) * 4
        x, y = 26, self.H - 345 + int((1 - pop) * 200) + int(bob)
        sh = Image.new("RGBA", ui.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([x - 10, y + h - 40, x + kw + 10, y + h + 20], fill=(150, 90, 255, 90))
        ui.alpha_composite(glow(sh, 22))
        ui.alpha_composite(k2, (x, y))
        txt = cur[1]
        shown = txt[:max(0, int((T - t0) * 22))] if T >= t0 else ""
        if not shown and T > t0:
            return
        hold = T <= t0 + dur + 0.9 or idx == len(lines) - 1
        if not shown or not hold:
            return
        f = font(INTER, 40)
        d = ImageDraw.Draw(ui)
        maxw = 600
        words, rows, row = shown.split(" "), [], ""
        for w_ in words:
            tt = (row + " " + w_).strip()
            if d.textlength(tt, font=f) <= maxw:
                row = tt
            else:
                rows.append(row)
                row = w_
        rows.append(row)
        bw = max(d.textlength(rw, font=f) for rw in rows) + 56
        bh = 52 * len(rows) + 36
        bx, by = x + kw - 6, self.H - 300
        d.rounded_rectangle([bx, by, bx + bw, by + bh], 26, fill=(250, 248, 255, 245), outline=(170, 110, 255, 255), width=4)
        d.polygon([(bx + 4, by + bh - 40), (bx - 26, by + bh - 8), (bx + 30, by + bh - 14)], fill=(250, 248, 255, 245))
        d.text((bx + 22, by - 30), "KAI", font=font(SYNC, 24), fill=(200, 170, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
        for i, rw in enumerate(rows):
            d.text((bx + 28, by + 18 + 52 * i), rw, font=f, fill=(20, 14, 36, 255))


def main():
    spec_p, out = sys.argv[1], sys.argv[2]
    sp = json.load(open(spec_p, encoding="utf-8"))
    first = next(iter(sp["takes"].values()))
    with Image.open(first["frames"] % json.loads(open(first["log"]).readline())["f"]) as im0:
        W, H = im0.size
    c = Comp(sp, W, H)
    c.clean = "--clean" in sys.argv
    if "--stills" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")]
        for t in ts:
            c.render(t).save(os.path.splitext(out)[0] + f"_{t:05.2f}.jpg", quality=88)
        return
    t_a, t_b = 0.0, c.total
    if "--only" in sys.argv:
        i = sys.argv.index("--only")
        t_a, t_b = float(sys.argv[i + 1]), float(sys.argv[i + 2])
    fps = c.fps
    n0, n1 = int(round(t_a * fps)), int(round(t_b * fps))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                          "-i", "-", "-f", "lavfi", "-t", f"{(n1 - n0) / fps:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
                          "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        T = n / fps
        p.stdin.write(c.render(T).tobytes())
        if n % 30 == 0:
            print(f"{T:.1f}/{c.total:.1f}", flush=True)
    p.stdin.close()
    p.wait()
    print(json.dumps({"out": out, "dur": round(c.total, 3)}))


if __name__ == "__main__":
    main()

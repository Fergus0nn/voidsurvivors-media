"""'Minute 1 vs minute 20' style short: hard cuts through a run, big in-game clock on top, Kai at the bottom.

Usage: python3 minutes_short.py spec.json out_video_no_audio.mp4
spec.json:
{
 "shots": [{"src": "/root/build/rec/hra.mp4", "ss": 562.0, "dur": 1.6, "clock": "19:49", "label": "LAST MINUTE"}, ...],
 "end_text": [["WHICH MINUTE", "#ffffff"], ["ENDS YOU?", "#ff3b4f"]],   # top text on the last shot (optional)
 "end_at": 12.1,     # optional: absolute time when end_text replaces the last shot's top text
 # per shot instead of "clock": "counter": [from, to] (+ "prefix": "+", "suffix": "×", "color") or "big": "SOLAR FLARE" (+ "color");
 # optional "bar": fraction or [from, to] for the progress bar under the title; "cx": crop x (0–576, default 288 = centre)
 # optional "speed": 0.5 = slow motion (the shot lasts "dur" seconds but uses only dur*speed seconds of the recording;
 #   60 fps recordings stay smooth down to 0.5, below that frames repeat)
 # optional "freeze": true = hold the frame at "ss" for the whole shot (cliffhanger ending); "push": 0.08 = slow zoom-in
 # optional "shake": [t0, amp] = camera shake from t0 s into the shot (impact, lightning), amp in px (12-20)
 # optional "glow": true = soft halo in the title colour behind the big title; spec-level "pop": true = titles pop in
 #   (scale 1.35 -> 1.0 in 0.2 s) on every shot after the first; spec-level "end_glow": true = halo behind end_text lines
 # optional "tag": "GAMEPLAY" = small pill in the top-left corner of the square (marks real gameplay between cinematics)
 # optional "vs": true = split-screen versus card: glowing divider down the middle of the square + a VS badge
 #   (colours from spec "vs_colors": ["#ffd23f", "#5ff2ff"] = left, right); build the split source clip beforehand
 "kai": [{"t0": 0.1, "t1": 1.5, "expr": "smirk", "text": "This is the last minute."}, ...]
}
Layout (1080x1920): blurred gameplay background, square gameplay zoom (centre 704x704 of the 1280x720 recording) at y=470,
clock + minute bar in the top area (below TikTok's top UI), Kai bottom-left (kai_overlay.py). White flash + zoom punch on every cut.
Audio is added afterwards with clean_audio.py (never the recording's own audio).
"""
import json, os, subprocess, sys
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
FG_Y = 470
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = next((p for p in ["/root/build/proj/assets/fonts/ChakraPetch-SemiBold.ttf",
                         os.path.join(HERE, "../../../VOID_SURVIVORS_v0_6_3D_UNIVERSE/assets/fonts/ChakraPetch-SemiBold.ttf")]
             if os.path.exists(p)), "/root/build/proj/assets/fonts/ChakraPetch-SemiBold.ttf")
DEV = "/root/build/dev"
# Kai layer: the repo's kai_overlay.py (Windows PC, 13. 12. 2026) or the cloud copy in /root/build/dev
KAI_OVERLAY = os.path.join(HERE, "kai_overlay.py") if os.path.exists(os.path.join(HERE, "kai_overlay.py")) else f"{DEV}/kai_overlay.py"


def src_size(path):
    """(w, h) of a source video; the square crop scales with it (704 of 720 rows, like the 1280x720 recordings)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    try:
        w, h = (int(x) for x in out.split(",")[:2])
        return w, h
    except ValueError:
        return 1280, 720


def run(cmd):
    subprocess.run(cmd, check=True)


def clock_color(minute):
    """cyan (calm) -> yellow -> orange -> red (death) by game minute."""
    stops = [(0, (90, 220, 255)), (6, (120, 255, 170)), (10, (255, 220, 70)), (14, (255, 140, 40)), (18, (255, 59, 79))]
    for (m0, c0), (m1, c1) in zip(stops, stops[1:]):
        if minute <= m1:
            k = max(0.0, (minute - m0) / (m1 - m0))
            return tuple(int(a + (b - a) * k) for a, b in zip(c0, c1))
    return stops[-1][1]


def text_center(d, y, txt, font, fill, stroke=8):
    tw = d.textlength(txt, font=font)
    d.text(((W - tw) / 2, y), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=(8, 4, 16, 255))


_glow_cache = {}


def glow_layer(txt, font, y, rgb, strength=1.0):
    """Soft halo in the title colour, cached per (text, size, y, colour)."""
    key = (txt, font.size, int(y), rgb, strength)
    if key not in _glow_cache:
        pad = 60
        top = max(0, int(y) - pad)
        hgt = font.size + 2 * pad + 40
        lay = Image.new("RGBA", (W, hgt), (0, 0, 0, 0))
        dd = ImageDraw.Draw(lay)
        tw = dd.textlength(txt, font=font)
        dd.text(((W - tw) / 2, y - top), txt, font=font, fill=rgb + (int(235 * strength),), stroke_width=14,
                stroke_fill=rgb + (int(235 * strength),))
        lay = lay.filter(ImageFilter.GaussianBlur(22))
        full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        full.alpha_composite(lay, (0, top))
        full.alpha_composite(lay, (0, top))
        _glow_cache[key] = full
    return _glow_cache[key]


def hex_rgb(h):
    return tuple(int(x) for x in bytes.fromhex(h[1:]))


def draw_vs(im, el, cols):
    """Versus card overlay: glowing divider through the square + VS badge popping in at its centre."""
    cx, cy = W // 2, FG_Y + 540
    grow = min(1.0, el / 0.22)
    half = int(540 * (1 - (1 - grow) ** 3))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([cx - 5, cy - half, cx + 5, cy + half], fill=(255, 255, 255, 230))
    glow = lay.filter(ImageFilter.GaussianBlur(10))
    im.alpha_composite(glow)
    im.alpha_composite(glow)
    im.alpha_composite(lay)
    k = max(0.0, (el - 0.12) / 0.28)
    if k <= 0:
        return im
    sc = 1.0 + 0.25 * math.sin(min(1.0, k) * math.pi) if k < 1 else 1.0
    sc *= min(1.0, k * 1.6)
    r = int(96 * sc)
    if r < 4:
        return im
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    d.ellipse([cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18], fill=(255, 255, 255, 90))
    b = b.filter(ImageFilter.GaussianBlur(14))
    d = ImageDraw.Draw(b)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(14, 8, 28, 245))
    w = max(4, int(11 * sc))
    d.arc([cx - r, cy - r, cx + r, cy + r], 90, 270, fill=hex_rgb(cols[0]) + (255,), width=w)
    d.arc([cx - r, cy - r, cx + r, cy + r], 270, 450, fill=hex_rgb(cols[1]) + (255,), width=w)
    f = ImageFont.truetype(FONT, max(10, int(104 * sc)))
    tw = d.textlength("VS", font=f)
    d.text((cx - tw / 2, cy - f.size * 0.62), "VS", font=f, fill=(255, 255, 255, 255), stroke_width=max(1, int(6 * sc)),
           stroke_fill=(8, 4, 16, 255))
    im.alpha_composite(b)
    return im


def main(spec_p, out):
    sp = json.load(open(spec_p, encoding="utf-8"))
    shots = sp["shots"]
    work = os.path.splitext(out)[0] + "_work"
    os.makedirs(work, exist_ok=True)
    # 1) base segments: blurred bg + square zoom fg with a punch-in at the start of every shot
    segs = []
    masks = sp.get("masks", [])   # [[x, y, w, h], ...] in source pixels – blurred in every shot (e.g. untranslated HUD text)
    for i, s in enumerate(shots):
        p = f"{work}/seg{i:02d}.mp4"
        mk, src_lbl = "", "[b]"
        for j, (mx, my, mw, mh) in enumerate(masks):
            mk += (f"{src_lbl}split[mb{j}][mc{j}];[mc{j}]crop={mw}:{mh}:{mx}:{my},boxblur=7:2[mm{j}];"
                   f"[mb{j}][mm{j}]overlay={mx}:{my}[mo{j}];")
            src_lbl = f"[mo{j}]"
        sw, sh_ = src_size(s["src"])
        k_src = sh_ / 720.0                 # crop numbers in the spec are in 1280x720 pixels
        sq = int(round(float(s.get("crop", 704)) * k_src))   # optional "crop": square side in 1280x720 pixels (smaller = zoom in)
        spd = float(s.get("speed", 1.0))
        push = float(s.get("push", 0.0))   # slow zoom-in over the whole shot, e.g. 0.08 = +8 % by the end
        if s.get("freeze"):                # hold the frame at "ss" for the whole shot (freeze-frame ending)
            head = f"[0:v]trim=end_frame=1,loop=loop={int(s['dur'] * FPS) + 2}:size=1:start=0,setpts=N/{FPS}/TB,split[a][b];"
            read = "0.5"
        else:
            head = f"[0:v]setpts=(PTS-STARTPTS)/{spd},fps=30,split[a][b];"
            read = f"{s['dur'] * spd + 0.05:.3f}"
        fc = (head +
              "[a]scale=-2:1920,crop=1080:1920,boxblur=22:2,eq=brightness=-0.30:saturation=1.15[bg];" + mk +
              src_lbl + f"crop={sq}:{sq}:{int(round(s.get('cx', 288) * k_src))}:{int(round(s.get('cy', 4) * k_src))},"
              f"scale=w='1080*(1+0.07*max(0,1-t/0.28)+{push}*t/{s['dur']})':h=-2:eval=frame,"
              "crop=1080:1080[fg];")
        if s.get("shake"):
            t0, amp = s["shake"]
            env = f"exp(-(t-{t0})*7.5)*gte(t,{t0})"
            fc += (f"[bg][fg]overlay=x='{amp}*sin(t*63)*{env}':"
                   f"y='{FG_Y}+{amp * 0.7:.1f}*sin(t*49+1.3)*{env}'[v]")
        else:
            fc += f"[bg][fg]overlay=0:{FG_Y}[v]"
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["ss"]), "-t", read, "-i", s["src"],
             "-filter_complex", fc, "-map", "[v]", "-an", "-t", str(s["dur"]), "-r", "30", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "16", "-pix_fmt", "yuv420p", p])
        segs.append(p)
    lst = f"{work}/list.txt"
    open(lst, "w").write("".join(f"file '{p}'\n" for p in segs))
    base = f"{work}/base.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])
    # 2) top overlay frames: label, ticking clock, minute bar, flash on cuts
    starts, t = [], 0.0
    for s in shots:
        starts.append(t)
        t += s["dur"]
    dur = t
    big = ImageFont.truetype(FONT, 150)
    small = ImageFont.truetype(FONT, 50)
    endf = ImageFont.truetype(FONT, 96)
    odir = f"{work}/ov"
    os.makedirs(odir, exist_ok=True)
    nfr = int(round(dur * FPS))
    for fi in range(nfr):
        tt = fi / FPS
        k = max(i for i, st in enumerate(starts) if st <= tt + 1e-6)
        s, el = shots[k], tt - starts[k]
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        frac = min(1.0, el / max(1e-6, s["dur"]))
        bar = None
        if "clock" in s:                      # ticking in-game clock
            mm, ss = (int(x) for x in s["clock"].split(":"))
            sec = mm * 60 + ss + int(el)
            col = clock_color(sec / 60.0) + (255,)
            main_txt = f"{sec // 60:02d}:{sec % 60:02d}"
            bar = sec / 1200.0
        elif "counter" in s:                  # ticking number, e.g. combo [32318, 32399]
            c0, c1 = s["counter"]
            val = int(round(c0 + (c1 - c0) * frac))
            col = tuple(int(x) for x in bytes.fromhex(s.get("color", "#ff4070")[1:])) + (255,)
            main_txt = f"{s.get('prefix', '')}{val:,}{s.get('suffix', '')}"
        else:                                 # plain big title, e.g. "SOLAR FLARE"
            col = tuple(int(x) for x in bytes.fromhex(s.get("color", "#ffffff")[1:])) + (255,)
            main_txt = s.get("big", "")
        if "bar" in s:
            b = s["bar"]
            bar = (b[0] + (b[1] - b[0]) * frac) if isinstance(b, list) else b
        last = k == len(shots) - 1 and sp.get("end_text") and tt >= sp.get("end_at", starts[k])
        if s.get("vs"):
            im = draw_vs(im, el, sp.get("vs_colors", ["#ffd23f", "#5ff2ff"]))
            d = ImageDraw.Draw(im)
        if last:
            y = 170
            el_end = tt - sp.get("end_at", starts[k])
            for li, (txt, c) in enumerate(sp["end_text"]):
                fe = endf
                if sp.get("pop"):
                    kk = min(1.0, max(0.0, (el_end - 0.08 * li) / 0.2))
                    if kk <= 0:
                        y += 105
                        continue
                    fe = ImageFont.truetype(FONT, int(96 * (1 + 0.35 * (1 - kk) ** 2)))
                yy = y + (96 - fe.size) // 2
                if sp.get("end_glow"):
                    im.alpha_composite(glow_layer(txt, fe, yy, hex_rgb(c)))
                    d = ImageDraw.Draw(im)
                text_center(d, yy, txt, fe, c)
                y += 105
        else:
            if s.get("label"):
                text_center(d, 150, s["label"], small, (235, 235, 245, 255), 6)
            fbig = big
            while d.textlength(main_txt, font=fbig) > 980 and fbig.size > 60:
                fbig = ImageFont.truetype(FONT, fbig.size - 8)
            if sp.get("pop") and k > 0 and el < 0.2 and main_txt:
                kk = el / 0.2
                fbig = ImageFont.truetype(FONT, int(fbig.size * (1 + 0.35 * (1 - kk) ** 2)))
                while d.textlength(main_txt, font=fbig) > 1040 and fbig.size > 60:   # long titles never leave the frame
                    fbig = ImageFont.truetype(FONT, fbig.size - 4)
            ybig = 205 + (150 - fbig.size) // 2
            if s.get("glow") and main_txt:
                im.alpha_composite(glow_layer(main_txt, fbig, ybig, col[:3]))
                d = ImageDraw.Draw(im)
            text_center(d, ybig, main_txt, fbig, col, 10)
        if s.get("tag"):                      # small pill, e.g. GAMEPLAY between cinematic shots
            ft = ImageFont.truetype(FONT, 34)
            tw = d.textlength(s["tag"], font=ft)
            x0, y0 = 34, FG_Y + 30
            d.rounded_rectangle([x0, y0, x0 + tw + 44, y0 + 54], 27, fill=(10, 6, 22, 190), outline=(255, 255, 255, 120), width=2)
            d.ellipse([x0 + 16, y0 + 21, x0 + 28, y0 + 33], fill=(255, 59, 79, 255))
            d.text((x0 + 36, y0 + 7), s["tag"], font=ft, fill=(245, 245, 250, 255))
        # progress bar (run time, combo progress or step k/n)
        if bar is not None:
            x0, x1, yb = 140, W - 140, 425
            d.rounded_rectangle([x0, yb, x1, yb + 10], 5, fill=(255, 255, 255, 60))
            fx = x0 + (x1 - x0) * max(0.0, min(1.0, bar))
            d.rounded_rectangle([x0, yb, fx, yb + 10], 5, fill=col)
            d.ellipse([fx - 11, yb - 6, fx + 11, yb + 16], fill=(255, 255, 255, 255))
        # flash right after every cut (not at t=0 so the first frame is clean gameplay)
        if k > 0 and el < 3 / FPS:
            a = int(150 * (1 - el / (3 / FPS)))
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, a)))
        im.save(f"{odir}/{fi:04d}.png")
    # 3) Kai layer
    kj = f"{work}/kai.json"
    json.dump(sp.get("kai", []), open(kj, "w"))
    kdir = f"{work}/kai"
    run([sys.executable, KAI_OVERLAY, kj, kdir, str(dur)])
    # 4) compose (no audio; clean_audio.py adds the sound)
    run(["ffmpeg", "-v", "error", "-y", "-i", base, "-framerate", "30", "-i", f"{odir}/%04d.png",
         "-framerate", "30", "-i", f"{kdir}/%04d.png", "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
         "-filter_complex", "[0:v][1:v]overlay=0:0[a];[a][2:v]overlay=0:0,format=yuv420p[v]",
         "-map", "[v]", "-map", "3:a", "-t", f"{dur:.3f}", "-r", "30", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "18", "-c:a", "aac", "-movflags", "+faststart", out])
    print(json.dumps({"out": out, "dur": round(dur, 3), "cuts": [round(x, 2) for x in starts]}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

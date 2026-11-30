"""'Before / now' progression short (the format behind the biggest indie-dev hits): two stacked panels,
the old version of the game on top (smaller), the new one below (full width), one persistent hook title,
Kai at the bottom with a speech bubble that sits between the new panel and TikTok's caption area.

Usage: python3 compare_short.py spec.json out_video_no_audio.mp4
spec.json:
{
 "title": [["3 WEEKS OF", "#ffffff", 66], ["SOLO DEV", "#ffd23f", 120]],   # top text (text, colour, px); last line glows
 "labels": ["BEFORE", "NOW"],                                           # pills on the panels
 "before_box": [140, 352, 800, 450], "now_box": [0, 818, 1080, 608],     # x, y, w, h (defaults)
 "shots": [
   {"dur": 3.8,
    "before": {"src": "...", "ss": 12.0, "freeze": true, "push": 0.05},   # freeze = hold that frame, push = slow zoom
    "now": {"src": "...", "ss": 5.1, "speed": 1.0, "push": 0.0, "shake": [1.4, 14]},
    "flash": [[1.4, 110]],          # extra white flashes inside the shot: [t, alpha 0-255] (lightning, impact)
    "accent": "#ffd23f"},           # outline colour of the NOW panel in this shot
   ...
 ],
 "end_text": [["WHAT SHOULD I", "#ffffff", 70], ["REMAKE NEXT?", "#5ff2ff", 112]], "end_at": 7.2,
 "kai": [{"t0": 0.05, "t1": 1.4, "expr": "smirk", "text": "...", "bubble": [430, 1440, 610], "fs": 44}, ...]
}
Every cut gets a short white flash and a zoom punch on the NOW panel (not at t=0). Sources are 1280x720 recordings.
Audio is added afterwards with clean_audio.py (never the recording's own audio).
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from minutes_short import FONT, DEV, W, H, FPS, glow_layer, hex_rgb, text_center  # noqa: E402


def run(cmd):
    subprocess.run(cmd, check=True)


def src_chain(inp, p, dur, box, label, punch):
    """ffmpeg chain for one panel: read, (freeze), scale to the box with optional push / punch-in, crop."""
    bw, bh = box[2], box[3]
    spd = float(p.get("speed", 1.0))
    push = float(p.get("push", 0.0))
    if p.get("freeze"):
        head = f"[{inp}:v]trim=end_frame=1,loop=loop={int(dur * FPS) + 2}:size=1:start=0,setpts=N/{FPS}/TB"
    else:
        head = f"[{inp}:v]setpts=(PTS-STARTPTS)/{spd},fps={FPS}"
    zoom = f"1+{push}*t/{dur}" + ("+0.06*max(0,1-t/0.28)" if punch else "")
    return head + f",scale=w='{bw}*({zoom})':h=-2:eval=frame,crop={bw}:{bh}[{label}]"


def read_len(p, dur):
    return "0.5" if p.get("freeze") else f"{dur * float(p.get('speed', 1.0)) + 0.05:.3f}"


def pill(d, x0, y0, txt, dot):
    ft = ImageFont.truetype(FONT, 34)
    tw = d.textlength(txt, font=ft)
    d.rounded_rectangle([x0, y0, x0 + tw + 44, y0 + 54], 27, fill=(10, 6, 22, 200), outline=(255, 255, 255, 130), width=2)
    d.ellipse([x0 + 16, y0 + 21, x0 + 28, y0 + 33], fill=dot + (255,))
    d.text((x0 + 36, y0 + 7), txt, font=ft, fill=(245, 245, 250, 255))


def draw_lines(im, lines, y0, el=None):
    """Title lines (text, colour, size); the last line gets a halo. el = seconds since the lines appeared (pop-in)."""
    d = ImageDraw.Draw(im)
    y = y0
    for li, (txt, c, size) in enumerate(lines):
        f = ImageFont.truetype(FONT, size)
        while d.textlength(txt, font=f) > 1000 and f.size > 40:
            f = ImageFont.truetype(FONT, f.size - 4)
        fs = f
        if el is not None:
            kk = min(1.0, max(0.0, (el - 0.08 * li) / 0.2))
            if kk <= 0:
                y += size + 8
                continue
            fs = ImageFont.truetype(FONT, int(f.size * (1 + 0.35 * (1 - kk) ** 2)))
            while d.textlength(txt, font=fs) > 1040 and fs.size > 40:
                fs = ImageFont.truetype(FONT, fs.size - 4)
        yy = y + (size - fs.size) // 2
        if li == len(lines) - 1:
            im.alpha_composite(glow_layer(txt, fs, yy, hex_rgb(c)))
            d = ImageDraw.Draw(im)
        text_center(d, yy, txt, fs, hex_rgb(c) + (255,), 9)
        y += size + 8
    return im


def main(spec_p, out):
    sp = json.load(open(spec_p, encoding="utf-8"))
    shots = sp["shots"]
    bb = sp.get("before_box", [140, 352, 800, 450])
    nb = sp.get("now_box", [0, 818, 1080, 608])
    work = os.path.splitext(out)[0] + "_work"
    os.makedirs(work, exist_ok=True)
    # 1) base segments: blurred NOW footage as background, BEFORE panel, NOW panel (punch-in + shake)
    segs = []
    for i, s in enumerate(shots):
        dur = s["dur"]
        p = f"{work}/seg{i:02d}.mp4"
        b, n = s["before"], s["now"]
        punch = i > 0 and s.get("cut", True)
        fc = (src_chain(0, b, dur, bb, "bf", False) + ";" +
              src_chain(1, n, dur, nb, "nf0", punch) + ";[nf0]split[nf][nbg];"
              "[nbg]scale=-2:1920,crop=1080:1920,boxblur=24:2,eq=brightness=-0.34:saturation=1.1[bg];"
              f"[bg][bf]overlay={bb[0]}:{bb[1]}[t1];")
        if n.get("shake"):
            t0, amp = n["shake"]
            env = f"exp(-(t-{t0})*7.5)*gte(t,{t0})"
            fc += f"[t1][nf]overlay=x='{nb[0]}+{amp}*sin(t*63)*{env}':y='{nb[1]}+{amp * 0.7:.1f}*sin(t*49+1.3)*{env}'[v]"
        else:
            fc += f"[t1][nf]overlay={nb[0]}:{nb[1]}[v]"
        run(["ffmpeg", "-v", "error", "-y",
             "-ss", str(b["ss"]), "-t", read_len(b, dur), "-i", b["src"],
             "-ss", str(n["ss"]), "-t", read_len(n, dur), "-i", n["src"],
             "-filter_complex", fc, "-map", "[v]", "-an", "-t", str(dur), "-r", str(FPS),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", p])
        segs.append(p)
    lst = f"{work}/list.txt"
    open(lst, "w").write("".join(f"file '{q}'\n" for q in segs))
    base = f"{work}/base.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])
    # 2) overlay frames: title / end text, panel outlines + pills, chevron between panels, flashes
    starts, t = [], 0.0
    for s in shots:
        starts.append(t)
        t += s["dur"]
    total = t
    labels = sp.get("labels", ["BEFORE", "NOW"])
    odir = f"{work}/ov"
    os.makedirs(odir, exist_ok=True)
    # static parts drawn once
    stat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(stat)
    d.rectangle([bb[0] - 2, bb[1] - 2, bb[0] + bb[2] + 1, bb[1] + bb[3] + 1], outline=(255, 255, 255, 110), width=2)
    pill(d, bb[0] + 14, bb[1] + 14, labels[0], (150, 150, 160))
    for fi in range(int(round(total * FPS))):
        tt = fi / FPS
        k = max(i for i, st in enumerate(starts) if st <= tt + 1e-6)
        s, el = shots[k], tt - starts[k]
        im = stat.copy()
        # NOW panel outline in the shot's accent colour, with a soft glow
        acc = hex_rgb(s.get("accent", "#5ff2ff"))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        dl.rectangle([nb[0] + 1, nb[1] - 3, nb[0] + nb[2] - 2, nb[1] + nb[3] + 2], outline=acc + (255,), width=4)
        im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(9)))
        im.alpha_composite(lay)
        d = ImageDraw.Draw(im)
        pill(d, nb[0] + 16, nb[1] + 16, labels[1], (61, 255, 139))
        # chevron badge between the panels (reading direction: before -> now)
        cx, cy = W // 2, (bb[1] + bb[3] + nb[1]) // 2
        d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=(14, 8, 28, 235), outline=acc + (255,), width=3)
        d.line([(cx - 13, cy - 6), (cx, cy + 8), (cx + 13, cy - 6)], fill=(255, 255, 255, 255), width=6, joint="curve")
        # top text
        if sp.get("end_text") and tt >= sp.get("end_at", total):
            im = draw_lines(im, sp["end_text"], 158, tt - sp["end_at"])
        else:
            im = draw_lines(im, sp["title"], 158)
        # flashes: after every cut (not at t=0) + extra ones inside shots
        a = 0
        if k > 0 and s.get("cut", True) and el < 3 / FPS:
            a = int(150 * (1 - el / (3 / FPS)))
        for ft, fa in s.get("flash", []):
            if ft <= el < ft + 5 / FPS:
                a = max(a, int(fa * (1 - (el - ft) / (5 / FPS))))
        if a > 0:
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, a)))
        im.save(f"{odir}/{fi:04d}.png")
    # 3) Kai layer
    kj = f"{work}/kai.json"
    json.dump(sp.get("kai", []), open(kj, "w"))
    kdir = f"{work}/kai"
    run(["python3", f"{DEV}/kai_overlay.py", kj, kdir, str(total)])
    # 4) compose (silent track; clean_audio.py adds the sound)
    run(["ffmpeg", "-v", "error", "-y", "-i", base, "-framerate", str(FPS), "-i", f"{odir}/%04d.png",
         "-framerate", str(FPS), "-i", f"{kdir}/%04d.png", "-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
         "-filter_complex", "[0:v][1:v]overlay=0:0[a];[a][2:v]overlay=0:0,format=yuv420p[v]",
         "-map", "[v]", "-map", "3:a", "-t", f"{total:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "18", "-c:a", "aac", "-movflags", "+faststart", out])
    print(json.dumps({"out": out, "dur": round(total, 3), "cuts": [round(x, 2) for x in starts]}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

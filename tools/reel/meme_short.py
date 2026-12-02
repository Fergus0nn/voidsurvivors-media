"""Meme-style short: almost full-screen 3:4 gameplay, big meme captions (Anton, white with black outline),
emoji stickers that pop in, and hard effects (zoom punch, shake, freeze-frame "deep fry", RGB split, flashes).
No narrator. Sound is added afterwards with clean_audio.py (game music/SFX + synthesized meme SFX from meme_sfx.py).

Usage: python3 meme_short.py spec.json out_video_no_audio.mp4
spec.json:
{
 "src": "rec.mp4",                       # 1280x720 recording
 "shots": [{"ss": 1496.8, "dur": 2.2, "cx": 370, "speed": 1.0, "zoom": 0.08, "punch": true,
            "shake": [t0, amp], "freeze": false, "deepfry": false, "rgbsplit": false}, ...],
 "texts": [{"t0": 0, "t1": 2.2, "text": "ME 15 MINUTES IN:", "y": 300, "size": 104, "color": "#ffffff"}, ...],
 "stickers": [{"t0": 0.3, "t1": 2.2, "img": "skull", "x": 760, "y": 1180, "size": 300, "rot": -10}, ...],
 "flashes": [[t, alpha], ...],
 "emoji_dir": "...", "font": "Anton-Regular.ttf"
}
Times in texts/stickers/flashes are on the output timeline.
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
VW, VH, VY = 1080, 1440, 240            # video window: 3:4, from y=240 to y=1680
CW, CH = 540, 720                        # crop taken from the 1280x720 source


def run(cmd):
    subprocess.run(cmd, check=True)


def shot_chain(s):
    dur = s["dur"]
    spd = float(s.get("speed", 1.0))
    zoom = float(s.get("zoom", 0.0))
    if s.get("freeze"):
        head = f"[0:v]trim=end_frame=1,loop=loop={int(dur * FPS) + 2}:size=1:start=0,setpts=N/{FPS}/TB"
    else:
        head = f"[0:v]setpts=(PTS-STARTPTS)/{spd},fps={FPS}"
    z = f"1+{zoom}*t/{dur}" + ("+0.14*max(0,1-t/0.22)" if s.get("punch") else "")
    fc = head + f",crop={CW}:{CH}:{s.get('cx', 370)}:0,split[a][b];"
    fc += "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=26:2,eq=brightness=-0.35[bg];"
    fx = f"[b]scale=w='{VW}*({z})':h=-2:eval=frame,crop={VW}:{VH}"
    if s.get("deepfry"):
        fx += ",eq=saturation=2.4:contrast=1.6:brightness=0.04,unsharp=7:7:2.5,noise=alls=18:allf=t"
    if s.get("rgbsplit"):
        fx += ",rgbashift=rh=-14:bh=14:gv=6"
    fc += fx + "[fg];"
    if s.get("shake"):
        t0, amp = s["shake"]
        env = f"exp(-(t-{t0})*7)*gte(t,{t0})"
        fc += f"[bg][fg]overlay=x='{amp}*sin(t*61)*{env}':y='{VY}+{amp * 0.7:.1f}*sin(t*47+1.1)*{env}'[v]"
    else:
        fc += f"[bg][fg]overlay=0:{VY}[v]"
    read = "0.5" if s.get("freeze") else f"{dur * spd + 0.05:.3f}"
    return fc, read


def meme_text(d, txt, y, size, color, font_path, maxw=1000):
    f = ImageFont.truetype(font_path, size)
    words, lines, cur = txt.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w_
    lines.append(cur)
    for ln in lines:
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y), ln, font=f, fill=color, stroke_width=max(6, size // 10), stroke_fill=(0, 0, 0, 255))
        y += int(size * 1.08)


def hex_rgba(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def main(spec_p, out):
    sp = json.load(open(spec_p, encoding="utf-8"))
    work = os.path.splitext(out)[0] + "_work"
    os.makedirs(work, exist_ok=True)
    segs, t = [], 0.0
    for i, s in enumerate(sp["shots"]):
        fc, read = shot_chain(s)
        p = f"{work}/seg{i:02d}.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["ss"]), "-t", read, "-i", sp["src"], "-filter_complex", fc,
             "-map", "[v]", "-an", "-t", str(s["dur"]), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "16", "-pix_fmt", "yuv420p", p])
        segs.append(p); t += s["dur"]
    total = t
    open(f"{work}/list.txt", "w").write("".join(f"file '{q}'\n" for q in segs))
    base = f"{work}/base.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{work}/list.txt", "-c", "copy", base])
    font = sp.get("font", "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf")
    emo = {}
    odir = f"{work}/ov"; os.makedirs(odir, exist_ok=True)
    for fi in range(int(round(total * FPS))):
        tt = fi / FPS
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for tx in sp.get("texts", []):
            if tx["t0"] <= tt < tx["t1"]:
                el = tt - tx["t0"]
                k = min(1.0, el / 0.12)
                size = int(tx.get("size", 104) * (1.25 - 0.25 * k))
                meme_text(d, tx["text"], tx.get("y", 300), size, hex_rgba(tx.get("color", "#ffffff")), font)
        for st in sp.get("stickers", []):
            if st["t0"] <= tt < st["t1"]:
                el = tt - st["t0"]
                if st["img"] not in emo:
                    emo[st["img"]] = Image.open(os.path.join(sp["emoji_dir"], st["img"] + ".png")).convert("RGBA")
                sc = min(1.18 * math.sin(min(el / 0.22, 1) * math.pi / 2) ** 0.6, 1.18) if el < 0.22 else 1.0 + 0.18 * math.exp(-(el - 0.22) * 10)
                sz = max(2, int(st.get("size", 280) * sc))
                rot = st.get("rot", 0) + 4 * math.sin(el * 7)
                e = emo[st["img"]].resize((sz, sz), Image.LANCZOS).rotate(rot, resample=Image.BICUBIC, expand=True)
                im.alpha_composite(e, (int(st["x"] - e.width / 2), int(st["y"] - e.height / 2)))
        a = 0
        for ft, fa in sp.get("flashes", []):
            if ft <= tt < ft + 5 / FPS:
                a = max(a, int(fa * (1 - (tt - ft) / (5 / FPS))))
        if a:
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, a)))
        im.save(f"{odir}/{fi:04d}.png")
    run(["ffmpeg", "-v", "error", "-y", "-i", base, "-framerate", str(FPS), "-i", f"{odir}/%04d.png",
         "-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
         "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p[v]", "-map", "[v]", "-map", "2:a",
         "-t", f"{total:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-c:a", "aac", "-movflags", "+faststart", out])
    print(json.dumps({"out": out, "dur": round(total, 3)}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

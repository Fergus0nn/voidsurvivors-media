"""Kai layer for minutes_short.py: Kai bottom-left + speech bubble with typed text, transparent PNG frames.

Usage: python kai_overlay.py kai.json out_dir duration_s [fps]
kai.json: [{"t0": 0.1, "t1": 1.5, "expr": "smirk", "text": "This is the last minute."}, ...]
expr: neutral | smirk | surprised | happy | annoyed (mouth opens while the text is being typed).
Writes out_dir/0000.png ... (1080x1920 RGBA). Kai is visible from the very first frame (playbook: Kai in frame 1).
Rebuilt 13. 12. 2026 for the Windows PC from make_reel.py (bubble) – same look as reels 4–23.
"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
FONT_CANDS = ["/root/build/proj/assets/fonts/ChakraPetch-SemiBold.ttf",
              os.path.join(HERE, "../../../VOID_SURVIVORS_v0_6_3D_UNIVERSE/assets/fonts/ChakraPetch-SemiBold.ttf")]
EXPR = {"neutral": 0, "talk": 0, "smirk": 1, "surprised": 2, "happy": 3, "annoyed": 4, "serious": 4}
OPEN = 5
SCALE = 1.4


def font(size):
    for p in FONT_CANDS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


KAI = []
for i in range(6):
    k = Image.open(os.path.join(HERE, "assets", f"kai_{i}.png")).convert("RGBA")
    KAI.append(k.resize((int(k.width * SCALE), int(k.height * SCALE)), Image.LANCZOS))
BUB_F = font(44)
LAB_F = font(28)


def glow_disc(w, h, rgb):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        for x in range(w):
            r = math.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2))
            a = max(0.0, 1 - r) ** 2.2
            px[x, y] = rgb + (int(150 * a),)
    return im


GLOW = glow_disc(520, 520, (150, 70, 255))


def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        test = (cur + " " + w_).strip()
        if f.getlength(test) <= maxw:
            cur = test
        else:
            lines.append(cur)
            cur = w_
    lines.append(cur)
    return lines


def bubble(text, shown):
    lines = wrap(text, BUB_F, 520)
    lh = 54
    tw = max(BUB_F.getlength(l) for l in lines)
    bw, bh = int(tw) + 60, lh * len(lines) + 40
    img = Image.new("RGBA", (bw + 50, bh + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox, oy = 34, 36
    d.rounded_rectangle((ox + 4, oy + 8, ox + bw + 4, oy + bh + 8), radius=28, fill=(0, 0, 0, 90))
    d.polygon([(ox + 2, oy + bh * 0.50), (ox - 30, oy + bh * 0.80), (ox + 2, oy + bh * 0.78)], fill=(166, 102, 255, 255))
    d.rounded_rectangle((ox, oy, ox + bw, oy + bh), radius=28, fill=(246, 241, 255, 255), outline=(166, 102, 255, 255), width=5)
    d.polygon([(ox + 6, oy + bh * 0.54), (ox - 19, oy + bh * 0.78), (ox + 6, oy + bh * 0.74)], fill=(246, 241, 255, 255))
    d.text((ox + 10, 0), "KAI", font=LAB_F, fill=(200, 170, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    left = shown
    y = oy + 18
    for l in lines:
        d.text((ox + 30, y), l[:max(0, left)], font=BUB_F, fill=(30, 20, 48, 255))
        left -= len(l) + 1
        y += lh
    return img


def ease_back(x):
    x = max(0.0, min(1.0, x))
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def main(spec_p, out, dur, fps=30):
    lines = json.load(open(spec_p, encoding="utf-8"))
    os.makedirs(out, exist_ok=True)
    n = int(round(dur * fps))
    for fi in range(n):
        tt = fi / fps
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cur = None
        for ln in lines:
            if ln["t0"] <= tt < ln["t1"] + 0.35:
                cur = ln
        base = EXPR.get((cur or (lines[0] if lines else {})).get("expr", "neutral"), 0)
        idx = base
        shown = 0
        if cur:
            lt = tt - cur["t0"]
            shown = int(lt * 30)
            talking = shown < len(cur["text"]) + 4 and tt < cur["t1"]
            if talking and (fi // 3) % 2 == 0:
                idx = OPEN
        bob = math.sin(tt * 3.2) * 6
        k = KAI[idx]
        kx, ky = 6, H - k.height + 8 + int(bob)
        im.alpha_composite(GLOW, (kx + k.width // 2 - 260, ky - 120))
        im.alpha_composite(k, (kx, ky))
        if cur and tt - cur["t0"] > 0.03:
            lt = tt - cur["t0"]
            b = bubble(cur["text"], shown)
            s = 0.6 + 0.4 * ease_back(lt / 0.22)
            b2 = b.resize((max(1, int(b.width * s)), max(1, int(b.height * s))), Image.LANCZOS)
            if lt < 0.1:
                a = b2.getchannel("A").point(lambda v: int(v * lt / 0.1))
                b2.putalpha(a)
            cx = kx + k.width - 10 + b.width / 2
            cy = H - 560 + bob * 0.5
            im.alpha_composite(b2, (int(cx - b2.width / 2), int(cy - b2.height / 2)))
        im.save(os.path.join(out, f"{fi:04d}.png"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 30)

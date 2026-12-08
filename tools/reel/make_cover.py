"""Thumbnail / cover (1080x1920 JPG) for a reel: strongest frame(s) + 2–3 big words + VOID SURVIVORS tag.

Usage: python3 make_cover.py cover.json
cover.json:
{"out": "v/2026-11-16_REEL05_minute-1-vs-20_cover.jpg",
 "layout": "split",                              # "single" = one frame, "split" = before (top) / after (bottom)
 "frames": [{"src": "rec/hra2.mp4", "t": 88.0}, {"src": "rec/hra.mp4", "t": 562.8, "focus": [640, 300]}],   # focus = optional [x, y] to centre on
 "title": [["MINUTE 1", "#5ad8ff"], ["VS", "#ffffff"], ["MINUTE 20", "#ff3b4f"]],
 "tag": "VOID SURVIVORS"}
Split extras: a frame with "fit": true shows the whole frame (letterboxed on a blur, "fit_y" = top offset);
"labels": ["BEFORE", "NOW"] adds pills to the two halves ("label_y": [620, 1290]).
Rules: max 3 short words per line, text inside the middle square (y 420–1500) so it survives the 1:1 / 4:5 grid crop,
the frame must show real gameplay (no menus, cards, desktop or Czech text).
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

W, H = 1080, 1920
TITLE_FONTS = ["/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", "C:/Windows/Fonts/ariblk.ttf",
               "/root/build/proj/assets/fonts/ChakraPetch-SemiBold.ttf"]
TAG_FONTS = ["/root/build/proj/assets/fonts/ChakraPetch-SemiBold.ttf", "../VOID_SURVIVORS_v0_6_3D_UNIVERSE/assets/fonts/ChakraPetch-SemiBold.ttf"]


def font(cands, size):
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def grab(src, t):
    if src.lower().endswith((".png", ".jpg", ".jpeg")):     # a still (e.g. a composited engine frame)
        return Image.open(src).convert("RGB")
    fd, p = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1", p], check=True)
    im = Image.open(p).convert("RGB")
    os.remove(p)
    return im


def cover_fit(im, w, h, zoom=1.0, focus=None):
    """Scale to cover w x h; focus = [x, y] in source pixels to centre on (default: frame centre)."""
    s = max(w / im.width, h / im.height) * zoom
    fx, fy = (focus if focus else (im.width / 2, im.height / 2))
    im = im.resize((int(im.width * s + 0.5), int(im.height * s + 0.5)), Image.LANCZOS)
    x = int(min(max(fx * s - w / 2, 0), im.width - w))
    y = int(min(max(fy * s - h / 2, 0), im.height - h))
    return im.crop((x, y, x + w, y + h))


def fit_size(d, text, fnt_cands, max_w, start):
    size = start
    while size > 40:
        f = font(fnt_cands, size)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 6
    return font(fnt_cands, size)


def main(p):
    c = json.load(open(p, encoding="utf-8"))
    fr = [grab(f["src"], f["t"]) for f in c["frames"]]
    if c.get("layout") == "split" and len(fr) >= 2:
        def half(i, bright):
            f = c["frames"][i]
            if f.get("fit"):   # whole frame visible (e.g. an old menu), on a blurred copy of itself
                bg = cover_fit(fr[i], W, H // 2, 1.25).filter(ImageFilter.GaussianBlur(26))
                bg = ImageEnhance.Brightness(bg).enhance(0.45)
                fg = fr[i].resize((W, round(fr[i].height * W / fr[i].width)))
                bg.paste(fg, (0, f.get("fit_y", (H // 2 - fg.height) // 2)))
                return ImageEnhance.Brightness(bg).enhance(bright)
            return ImageEnhance.Brightness(cover_fit(fr[i], W, H // 2, 1.25, f.get("focus"))).enhance(bright)
        top = half(0, 0.85)
        bot = half(1, 1.05)
        img = Image.new("RGB", (W, H))
        img.paste(top, (0, 0))
        img.paste(bot, (0, H // 2))
    else:
        img = ImageEnhance.Brightness(cover_fit(fr[0], W, H, c["frames"][0].get("zoom", 1.15), c["frames"][0].get("focus"))).enhance(0.9)
    img = img.convert("RGBA")
    # dark band behind the title, centred
    lines = c["title"]
    d0 = ImageDraw.Draw(img)
    fonts = [fit_size(d0, t, TITLE_FONTS, 940, 210 if len(t) > 3 else 120) for t, _ in lines]
    heights = [f.size * 1.02 for f in fonts]
    total = sum(heights)
    y0 = c.get("title_y", H / 2) - total / 2      # optional "title_y": centre of the title block (keep it inside y 420-1500)
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    bd.rectangle([0, y0 - 50, W, y0 + total + 40], fill=(6, 3, 14, 170))
    img = Image.alpha_composite(img, band.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    d.rectangle([90, y0 - 52, W - 90, y0 - 46], fill=(255, 59, 79, 255))
    d.rectangle([90, y0 + total + 34, W - 90, y0 + total + 40], fill=(255, 59, 79, 255))
    y = y0
    for (t, col), f, h in zip(lines, fonts, heights):
        tw = d.textlength(t, font=f)
        d.text(((W - tw) / 2, y - f.size * 0.08), t, font=f, fill=col, stroke_width=8, stroke_fill=(8, 4, 16, 255))
        y += h
    # optional pills for a split cover, e.g. "labels": ["BEFORE", "NOW"] (kept inside the 1:1 grid crop, y 420-1500)
    if c.get("labels") and c.get("layout") == "split":
        fp = font(TAG_FONTS, 44)
        for txt, yy, dot in ((c["labels"][0], c.get("label_y", [620, 1290])[0], (150, 150, 160)),
                             (c["labels"][1], c.get("label_y", [620, 1290])[1], (61, 255, 139))):
            tw = d.textlength(txt, font=fp)
            d.rounded_rectangle([40, yy, 40 + tw + 62, yy + 70], 35, fill=(10, 6, 22, 215), outline=(255, 255, 255, 150), width=3)
            d.ellipse([62, yy + 27, 78, yy + 43], fill=dot + (255,))
            d.text((88, yy + 9), txt, font=fp, fill=(245, 245, 250, 255))
    tag = c.get("tag", "VOID SURVIVORS")
    ft = font(TAG_FONTS, 46)
    tw = d.textlength(tag, font=ft)
    d.text(((W - tw) / 2, y0 + total + 60), tag, font=ft, fill=(90, 216, 255, 255), stroke_width=4, stroke_fill=(8, 4, 16, 255))
    os.makedirs(os.path.dirname(os.path.abspath(c["out"])), exist_ok=True)
    img.convert("RGB").save(c["out"], quality=92)
    print("cover:", c["out"])


if __name__ == "__main__":
    main(sys.argv[1])

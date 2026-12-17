# VOID SURVIVORS – CrazyGames cover composer
# usage: python3 cover.py <layout> <out.png>
import sys, math
import numpy as np, cv2
from PIL import Image

A = '/home/claude/voidsurvivors-game/assets/'
C = '/root/build/cgcover/'
rng = np.random.default_rng(7)


def load_rgba(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3:
        im = cv2.cvtColor(im, cv2.COLOR_BGR2BGRA)
    return im.astype(np.float32) / 255.0   # BGRA float


def warp(img, W, H, cx, cy, scale, angle=0.0, src_c=None):
    """place img (float, any channels) so that its point src_c lands at (cx,cy)"""
    h, w = img.shape[:2]
    if src_c is None:
        src_c = (w / 2, h / 2)
    M = cv2.getRotationMatrix2D(src_c, angle, scale)
    M[0, 2] += cx - src_c[0]
    M[1, 2] += cy - src_c[1]
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def over(dst, rgba, opacity=1.0):
    a = rgba[..., 3:4] * opacity
    dst[..., :3] = dst[..., :3] * (1 - a) + rgba[..., :3] * a
    return dst


def add(dst, rgb, k=1.0):
    dst[..., :3] += rgb * k
    return dst


def blur(img, sigma):
    # wide blurs at quarter size
    if sigma > 12:
        h, w = img.shape[:2]
        s = cv2.resize(img, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
        s = cv2.GaussianBlur(s, (0, 0), sigma / 4)
        return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(img, (0, 0), sigma)


def noise(W, H, scale, octaves=5, seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        sw = max(2, int(W / scale * 2 ** o)); sh = max(2, int(H / scale * 2 ** o))
        n = r.random((sh, sw)).astype(np.float32)
        out += cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC) * amp
        tot += amp; amp *= 0.5
    out /= tot
    return np.clip((out - 0.5) * 2.2 + 0.5, 0, 1)


def background(W, H, seed=1):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = np.zeros((H, W, 4), np.float32); bg[..., 3] = 1
    # deep void gradient (BGR)
    t = yy / H
    bg[..., 0] = 0.045 + 0.05 * (1 - t)
    bg[..., 1] = 0.012 + 0.012 * (1 - t)
    bg[..., 2] = 0.03 + 0.035 * (1 - t)
    # nebula clouds: magenta / violet / blue
    n1 = noise(W, H, 420, 6, seed) ** 2.2
    n2 = noise(W, H, 300, 6, seed + 5) ** 2.6
    n3 = noise(W, H, 600, 5, seed + 9) ** 2.0
    neb = np.zeros((H, W, 3), np.float32)
    neb += n1[..., None] * np.array([0.55, 0.10, 0.45], np.float32)   # violet (BGR)
    neb += n2[..., None] * np.array([0.30, 0.05, 0.55], np.float32)   # magenta
    neb += n3[..., None] * np.array([0.60, 0.25, 0.08], np.float32)   # deep blue
    bg[..., :3] += neb * 0.55
    # stars
    st = np.zeros((H, W, 3), np.float32)
    n = int(W * H / 900)
    xs = rng.integers(0, W, n); ys = rng.integers(0, H, n)
    br = rng.random(n) ** 6
    for x, y, b in zip(xs, ys, br):
        c = (0.85 + 0.15 * rng.random(), 0.85, 0.8 + 0.2 * rng.random())
        st[y, x] = np.array(c) * (0.25 + 1.6 * b)
    st = st + blur(st, 1.2) * 2.5
    bg[..., :3] += st
    return bg


def eyes_layer(W, H, n, region_fn, avoid, seed=3, size=(6, 22)):
    """glowing eye slits of the void horde; avoid = HxW mask (1 = keep clear)"""
    r = np.random.default_rng(seed)
    core = np.zeros((H, W, 3), np.float32)
    hot = np.zeros((H, W, 3), np.float32)
    shade = np.zeros((H, W), np.float32)
    placed = 0; tries = 0
    while placed < n and tries < n * 60:
        tries += 1
        x, y = r.random() * W, r.random() * H
        if r.random() > region_fn(x / W, y / H):
            continue
        if avoid is not None and avoid[int(min(H - 1, y)), int(min(W - 1, x))] > 0.05:
            continue
        depth = np.clip(y / H, 0, 1)
        s = size[0] + (size[1] - size[0]) * (depth ** 2.0) * (0.7 + 0.6 * r.random())
        gap = s * (1.35 + 0.3 * r.random())
        tilt = (r.random() - 0.5) * 0.25
        hue = r.random()
        col = (0.05, 0.22, 1.0) if hue < 0.72 else ((0.75, 0.12, 1.0) if hue < 0.9 else (0.1, 0.7, 1.0))
        cv2.ellipse(shade, (int(x), int(y + s * 0.5)), (int(gap * 1.1 + s * 0.6), int(gap * 1.0 + s * 0.8)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
        for side in (-1, 1):
            ex = x + side * gap * 0.5
            ey = y + tilt * gap * side
            ang = -side * 24 + math.degrees(tilt)
            cv2.ellipse(core, (int(ex * 8), int(ey * 8)), (int(s * 0.55 * 8), int(s * 0.15 * 8)), ang, 0, 360, col, -1, cv2.LINE_AA, 3)
            cv2.ellipse(hot, (int(ex * 8), int(ey * 8)), (int(s * 0.28 * 8), int(s * 0.06 * 8)), ang, 0, 360, (0.7, 0.9, 1.0), -1, cv2.LINE_AA, 3)
        placed += 1
    return core, hot, shade


def logo_rgba():
    return load_rgba(C + 'logo_crop_c.png')


def build(W, H, L):
    can = background(W, H, seed=L.get('seed', 1))
    # ---------------- black hole behind the hero
    bh = load_rgba(A + 'black_hole.png')
    bh[..., :3] = np.clip(bh[..., :3] * 1.25, 0, 1)
    _h, _w = bh.shape[:2]
    _yy, _xx = np.mgrid[0:_h, 0:_w].astype(np.float32)
    _e = np.minimum(np.minimum(_xx, _w - 1 - _xx) / (_w * 0.16), np.minimum(_yy, _h - 1 - _yy) / (_h * 0.16))
    bh[..., 3] *= np.clip(_e, 0, 1) ** 1.5
    bhw = warp(bh, W, H, L['bh'][0], L['bh'][1], L['bh'][2], L['bh'][3])
    can = over(can, bhw)
    glow = blur(np.clip(bhw[..., :3] * bhw[..., 3:4] - 0.35, 0, 1), 18 * W / 1920 + 6)
    can = add(can, glow, 1.6)
    glow2 = blur(bhw[..., :3] * bhw[..., 3:4], 60 * W / 1920 + 10)
    can = add(can, glow2, 0.5)
    # ---------------- golden aura (original illustration, soft ellipse)
    sera = load_rgba(A + 'seraphiel/karta/posledni_1080.png')
    sh, sw = sera.shape[:2]
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    ex, ey, rx, ry = L['aura']
    d = np.sqrt(((xx - ex) / rx) ** 2 + ((yy - ey) / ry) ** 2)
    m = np.clip((1.0 - d) / 0.55, 0, 1) ** 1.6
    aura = sera.copy()
    aura[..., 3] = m
    cut = load_rgba(C + 'sera_cut_isnet-general-use.png')
    hx, hy, hs = L['hero']
    aura_w = warp(aura, W, H, hx, hy, hs, 0, (sw / 2, sh / 2))
    can = over(can, aura_w)
    # warm light spill from the aura
    can = add(can, blur(aura_w[..., :3] * aura_w[..., 3:4], 40 * W / 1920 + 8), 0.35)
    # ---------------- crisp hero body on top
    cut_w = warp(cut, W, H, hx, hy, hs, 0, (sw / 2, sh / 2))
    body = np.clip(cut_w[..., 3] * 1.15 - 0.05, 0, 1)
    cut_w[..., 3] = body
    sep = blur(body, 10 * W / 1920 + 3)
    can[..., :3] *= (1 - 0.45 * np.clip(sep * 1.5, 0, 1))[..., None]
    hb = cut_w[..., :3]
    hb = np.clip((hb - 0.45) * 1.18 + 0.5, 0, 1) * 1.08
    cut_w[..., :3] = np.clip(hb, 0, 1)
    can = over(can, cut_w)
    er = cv2.erode(cut_w[..., 3], np.ones((3, 3), np.uint8), iterations=max(1, int(3 * W / 1920)))
    rim = np.clip(cut_w[..., 3] - er, 0, 1)
    can = add(can, blur(rim, 1.5)[..., None] * np.array([1.0, 0.45, 0.95], np.float32), 0.35)
    # avoid-mask for horde (hero + aura core + logo)
    avoid = np.maximum(blur(cut_w[..., 3], 6), np.clip(aura_w[..., 3] * 1.6 - 0.5, 0, 1))
    _lg = logo_rgba(); _lw, _lx, _ly = L['logo']; _s = _lw / _lg.shape[1]
    _la = warp(_lg[..., 3], W, H, _lx, _ly, _s, 0, (_lg.shape[1] / 2, _lg.shape[0] / 2))
    _la = cv2.dilate((_la > 0.2).astype(np.float32), np.ones((3, 3), np.uint8), iterations=int(26 * W / 1920) + 6)
    avoid = np.maximum(avoid, _la)
    # ---------------- void horde eyes
    # bottom fog where the horde lurks
    yy0 = np.mgrid[0:H, 0:W][0].astype(np.float32) / H
    fog = np.clip((yy0 - L.get('fog', 0.55)) / 0.4, 0, 1) ** 1.3
    can[..., :3] *= (1 - 0.72 * fog[..., None])
    core, hot, shade = eyes_layer(W, H, L['eyes'], L['eye_region'], avoid, seed=L.get('eye_seed', 3),
                                  size=L.get('eye_size', (5, 20)))
    shade = blur(shade, 5 * W / 1920 + 2)
    can[..., :3] *= (1 - 0.6 * shade[..., None])
    can = add(can, blur(core, 2.2 * W / 1920 + 0.8), 0.9)
    can = add(can, blur(core, 9 * W / 1920 + 3), 0.55)
    can = add(can, core, 0.9)
    can = add(can, hot, 1.0)
    # ---------------- scythe slash arc (gold)
    if L.get('slash'):
        cx0, cy0, rad, a0, a1, th = L['slash']
        layer = np.zeros((H, W, 3), np.float32)
        N = 90
        pts_o, pts_i = [], []
        for i in range(N + 1):
            t = i / N
            a = math.radians(a0 + (a1 - a0) * t)
            w = th * math.sin(math.pi * t) ** 0.8 * (0.35 + 0.65 * t)
            pts_o.append((cx0 + math.cos(a) * (rad + w * 0.5), cy0 + math.sin(a) * (rad + w * 0.5)))
            pts_i.append((cx0 + math.cos(a) * (rad - w * 0.5), cy0 + math.sin(a) * (rad - w * 0.5)))
        poly = np.array(pts_o + pts_i[::-1], np.float32)
        cv2.fillPoly(layer, [np.round(poly * 8).astype(np.int32)], (0.25, 0.75, 1.0), cv2.LINE_AA, 3)
        inner = np.zeros((H, W, 3), np.float32)
        pts_o2 = [((po[0] + pi[0]) / 2 + (po[0] - pi[0]) * 0.18, (po[1] + pi[1]) / 2 + (po[1] - pi[1]) * 0.18) for po, pi in zip(pts_o, pts_i)]
        pts_i2 = [((po[0] + pi[0]) / 2 - (po[0] - pi[0]) * 0.05, (po[1] + pi[1]) / 2 - (po[1] - pi[1]) * 0.05) for po, pi in zip(pts_o, pts_i)]
        poly2 = np.array(pts_o2 + pts_i2[::-1], np.float32)
        cv2.fillPoly(inner, [np.round(poly2 * 8).astype(np.int32)], (0.85, 0.97, 1.0), cv2.LINE_AA, 3)
        can = add(can, blur(layer, 22 * W / 1920 + 4), 1.1)
        can = add(can, blur(layer, 4 * W / 1920 + 1), 0.9)
        can = add(can, layer, 0.7)
        can = add(can, blur(inner, 1.2), 1.0)
    # ---------------- embers / sparks
    sp = np.zeros((H, W, 3), np.float32)
    r = np.random.default_rng(11)
    for i in range(int(L.get('sparks', 160))):
        x, y = r.random() * W, r.random() * H
        dist = math.hypot((x - hx) / W, (y - hy) / H)
        if r.random() < dist * 1.4:
            continue
        ln = (4 + r.random() * 16) * W / 1920
        a = -0.9 + r.random() * 0.5
        c = (0.35, 0.8, 1.0) if r.random() < 0.75 else (1.0, 0.55, 0.85)
        cv2.line(sp, (int(x), int(y)), (int(x + math.cos(a) * ln), int(y + math.sin(a) * ln)), c,
                 max(1, int(2 * W / 1920)), cv2.LINE_AA)
    can = add(can, sp, 0.9)
    can = add(can, blur(sp, 4), 1.5)
    # ---------------- grade: contrast, saturation, vignette
    img = np.clip(can[..., :3], 0, None)
    img = img / (1 + img * 0.18)            # soft roll-off of hot areas
    hsv = cv2.cvtColor(np.clip(img, 0, 1), cv2.COLOR_BGR2HSV)
    hsv[..., 1] = np.clip(hsv[..., 1] * L.get('sat', 1.2), 0, 1)
    img = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    img = np.clip((img - 0.5) * 1.08 + 0.5 + 0.0, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vd = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.8)) ** 2)
    img *= (1 - 0.55 * np.clip(vd - 0.45, 0, 1) ** 1.3)[..., None]
    # ---------------- logo
    lg = logo_rgba()
    lw, lx, ly = L['logo']
    s = lw / lg.shape[1]
    lgw = warp(lg, W, H, lx, ly, s, 0, (lg.shape[1] / 2, lg.shape[0] / 2))
    la = lgw[..., 3]
    # dark backing + purple glow so it reads on any thumbnail
    back = blur(cv2.dilate(la, np.ones((5, 5), np.uint8), iterations=max(1, int(6 * s))), 26 * s + 4)
    img *= (1 - 0.85 * np.clip(back * 1.6, 0, 1))[..., None]
    pg = blur(la, 30 * s + 4)
    img += pg[..., None] * np.array([1.0, 0.35, 0.75], np.float32) * 0.55
    img = img * (1 - la[..., None]) + lgw[..., :3] * la[..., None]
    out = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    return out


LAYOUTS = {
    'land': dict(W=1920, H=1080,
                 bh=(1040, 360, 2.1, -8), aura=(960, 430, 860, 520), hero=(1010, 410, 0.9),
                 logo=(960, 900, 800), eyes=110, fog=0.5, slash=(1010, 640, 520, 200, 268, 46),
                 eye_region=lambda u, v: np.clip((v - 0.42) * 2.2, 0, 1) * (0.25 + 0.75 * min(1, abs(u - 0.52) * 2.6)),
                 eye_size=(5, 30), sparks=200),
    'port': dict(W=800, H=1200,
                 bh=(400, 360, 1.7, -8), aura=(960, 430, 700, 520), hero=(400, 500, 0.86),
                 logo=(400, 1050, 560), eyes=70, fog=0.55, slash=(400, 720, 497, 200, 268, 44),
                 eye_region=lambda u, v: np.clip((v - 0.5) * 2.2, 0, 1),
                 eye_size=(4, 20), sparks=120),
    'port_v': dict(W=1080, H=1620,
                 bh=(540, 486, 2.295, -8), aura=(960, 430, 700, 520), hero=(540, 675, 1.161),
                 logo=(540, 1417.5, 756), eyes=70, fog=0.55, slash=(540, 972, 671, 200, 268, 59.4),
                 eye_region=lambda u, v: np.clip((v - 0.5) * 2.2, 0, 1),
                 eye_size=(5.4, 27), sparks=120),
    'sq': dict(W=800, H=800,
               bh=(420, 300, 1.5, -8), aura=(960, 430, 760, 520), hero=(420, 330, 0.74),
               logo=(400, 690, 470), eyes=60, fog=0.5, slash=(420, 519, 428, 200, 268, 38),
               eye_region=lambda u, v: np.clip((v - 0.45) * 2.2, 0, 1),
               eye_size=(4, 17), sparks=110),
}

if __name__ == '__main__':
    lay = sys.argv[1]
    L = LAYOUTS[lay]
    L['logo'] = (L['logo'][2], L['logo'][0], L['logo'][1])
    out = build(L['W'], L['H'], L)
    cv2.imwrite(sys.argv[2], out)
    print('ok', out.shape)

# VOID SURVIVORS – obálky v2 (CrazyGames): světlé syté barvy, obří tlama leviatana ze hry, Seraphiel v útoku,
# záblesk střetu, horda očí, tlustý logotyp.  python3 cover2.py <layout> <out.png>
import sys, math
import numpy as np, cv2
sys.path.insert(0, '/root/build/cgcover')
from cover import load_rgba, warp, over, add, blur, noise, eyes_layer

A = '/home/claude/voidsurvivors-game/assets/'
C1 = '/root/build/cgcover/'
C2 = '/root/build/cover2/'


def col(h):  # hex → BGR float
    h = h.lstrip('#'); r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return np.array([b, g, r], np.float32)


def radial(W, H, cx, cy, rx, ry, p=2.0):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    return np.clip(1 - d, 0, 1) ** p


def background(W, H, L):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = yy / H
    can = np.zeros((H, W, 3), np.float32)
    # základ: sytá fialová nahoře → temná dole (tam čeká horda a logo)
    top, mid, bot = col('#3b1287'), col('#5a1a9e'), col('#120626')
    t = np.clip(v / 0.55, 0, 1)[..., None]
    can = top * (1 - t) + mid * t
    t2 = np.clip((v - 0.55) / 0.45, 0, 1)[..., None] ** 1.2
    can = can * (1 - t2) + bot * t2
    s = W / 1920
    # mlhovina: purpurová, fialová, tyrkysová
    n1 = noise(W, H, 380 * s + 40, 6, 11) ** 1.8
    n2 = noise(W, H, 260 * s + 30, 6, 12) ** 2.2
    n3 = noise(W, H, 520 * s + 50, 5, 13) ** 1.6
    can += n1[..., None] * col('#ff3fd2') * 0.55
    can += n2[..., None] * col('#8a5cff') * 0.55
    # tyrkysové protisvětlo za leviatanem (oddělí fialovou hlavu od pozadí)
    tx, ty, trx, try_ = L['teal']
    can += (radial(W, H, tx, ty, trx, try_, 1.6) * (0.5 + 0.8 * n3))[..., None] * col('#19d3ff') * 0.95
    # zlaté světlo za Seraphiel
    gx, gy, grx, gry = L['gold']
    can += radial(W, H, gx, gy, grx, gry, 1.8)[..., None] * col('#ffb44a') * L.get('gold_k', 0.45)
    # hvězdy
    r = np.random.default_rng(5)
    st = np.zeros((H, W, 3), np.float32)
    n = int(W * H / 700)
    for x, y, b in zip(r.integers(0, W, n), r.integers(0, H, n), r.random(n) ** 5):
        st[y, x] = (0.9, 0.9, 1.0) if r.random() < 0.7 else (1.0, 0.8, 0.95)
        st[y, x] *= 0.3 + 1.8 * b
    can += st + blur(st, 1.3 * s + 0.4) * 3.0
    # velké jiskry hvězd (křížky)
    for i in range(int(14 * s + 4)):
        x, y = r.random() * W, r.random() * H * 0.75
        ln = (10 + r.random() * 26) * s
        for a in (0, math.pi / 2):
            cv2.line(st, (int(x - math.cos(a) * ln), int(y - math.sin(a) * ln)), (int(x + math.cos(a) * ln), int(y + math.sin(a) * ln)), (1.0, 0.95, 1.0), 1, cv2.LINE_AA)
    can += blur(st, 1.0) * 0.8
    return can


def leviathan(W, H, L):
    lv = load_rgba(C2 + L['levi_src'])
    if L.get('levi_flip'):
        lv = lv[:, ::-1].copy()
    x, y, s, ang = L['levi']
    lw = warp(lv, W, H, x, y, s, ang, L['levi_anchor'])
    a = lw[..., 3:4]
    rgb = lw[..., :3]
    # kontrast a sytost, ať tlama vystoupí
    rgb = np.clip((rgb - 0.35) * 1.25 + 0.38, 0, 1.2)
    lw[..., :3] = rgb
    return lw


def place_levi(can, lw, W, H, L):
    a = lw[..., 3]
    # tmavší silueta za hlavou (oddělení) a tyrkysový obrys
    sep = blur(a, 14 * W / 1920 + 3)
    can *= (1 - 0.35 * sep)[..., None]
    outer = np.clip(blur(a, 10 * W / 1920 + 2) - a, 0, 1)
    can += outer[..., None] * col('#38e1ff') * 1.4
    can = over(np.dstack([can, np.ones(can.shape[:2], np.float32)]), lw)[..., :3]
    er = cv2.erode(a, np.ones((3, 3), np.uint8), iterations=max(1, int(2 * W / 1920)))
    rim = np.clip(a - er, 0, 1)
    can += blur(rim, 1.2)[..., None] * col('#7ff0ff') * 0.55
    # žhavé jádro v tlamě (útok dechem)
    mx, my, mr = L['maw']
    core = radial(W, H, mx, my, mr, mr, 1.5)
    can += core[..., None] * col('#ff3fe0') * 1.25
    can += radial(W, H, mx, my, mr * 0.3, mr * 0.3, 1.2)[..., None] * col('#ffd6ff') * 1.0
    return can


def seraphiel(can, W, H, L):
    sera = load_rgba(A + 'seraphiel/karta/posledni_1080.png')
    cut = load_rgba(C1 + 'sera_cut_isnet-general-use.png')
    if L.get('sera_flip'):
        sera = sera[:, ::-1].copy(); cut = cut[:, ::-1].copy()
    sh, sw = sera.shape[:2]
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    ex, ey, rx, ry = 960, 380, 640, 330
    d = np.sqrt(((xx - ex) / rx) ** 2 + ((yy - ey) / ry) ** 2)
    m = np.clip((1.0 - d) / 0.5, 0, 1) ** 1.4
    lum = sera[..., :3].mean(-1)
    m *= np.clip((lum - 0.32) / 0.35, 0, 1)            # jen světlé části (křídla, záře), ne chrám
    aura = sera.copy(); aura[..., 3] = m
    hx, hy, hs = L['sera']
    aw = warp(aura, W, H, hx, hy, hs, 0, (sw / 2, sh / 2))
    # křídla a záře jako světlo
    can += aw[..., :3] * aw[..., 3:4] * L.get('aura_k', 0.72)
    can += blur(aw[..., :3] * aw[..., 3:4], 30 * W / 1920 + 6) * L.get('aura_glow', 0.28)
    cw = warp(cut, W, H, hx, hy, hs, 0, (sw / 2, sh / 2))
    body = np.clip(cw[..., 3] * 1.15 - 0.05, 0, 1)
    cw[..., 3] = body
    sep = blur(body, 9 * W / 1920 + 3)
    can *= (1 - 0.4 * np.clip(sep * 1.5, 0, 1))[..., None]
    hb = np.clip((cw[..., :3] - 0.45) * 1.2 + 0.52, 0, 1) * 1.06
    cw[..., :3] = hb
    can = over(np.dstack([can, np.ones(can.shape[:2], np.float32)]), cw)[..., :3]
    er = cv2.erode(body, np.ones((3, 3), np.uint8), iterations=max(1, int(3 * W / 1920)))
    rim = np.clip(body - er, 0, 1)
    can += blur(rim, 1.4)[..., None] * col('#ffd27a') * 0.7
    return can, body


def slash(can, W, H, L):
    cx0, cy0, rad, a0, a1, th = L['slash']
    layer = np.zeros((H, W, 3), np.float32); inner = np.zeros((H, W, 3), np.float32)
    N = 120; po, pi = [], []
    for i in range(N + 1):
        t = i / N
        a = math.radians(a0 + (a1 - a0) * t)
        w = th * math.sin(math.pi * min(1, t * 1.05)) ** 0.7 * (0.25 + 0.75 * t)
        po.append((cx0 + math.cos(a) * (rad + w * 0.5), cy0 + math.sin(a) * (rad + w * 0.5)))
        pi.append((cx0 + math.cos(a) * (rad - w * 0.5), cy0 + math.sin(a) * (rad - w * 0.5)))
    cv2.fillPoly(layer, [np.round(np.array(po + pi[::-1], np.float32) * 8).astype(np.int32)], tuple(float(c) for c in col('#ffb02e')), cv2.LINE_AA, 3)
    po2 = [((a[0] + b[0]) / 2 + (a[0] - b[0]) * 0.2, (a[1] + b[1]) / 2 + (a[1] - b[1]) * 0.2) for a, b in zip(po, pi)]
    pi2 = [((a[0] + b[0]) / 2 - (a[0] - b[0]) * 0.02, (a[1] + b[1]) / 2 - (a[1] - b[1]) * 0.02) for a, b in zip(po, pi)]
    cv2.fillPoly(inner, [np.round(np.array(po2 + pi2[::-1], np.float32) * 8).astype(np.int32)], (0.85, 0.97, 1.0), cv2.LINE_AA, 3)
    s = W / 1920
    can += blur(layer, 26 * s + 4) * 1.2
    can += blur(layer, 5 * s + 1) * 0.9
    can += layer * 0.8
    can += blur(inner, 1.2) * 1.1
    return can


def clash(can, W, H, L):
    x, y, r = L['clash']
    s = W / 1920
    can += radial(W, H, x, y, r * 3.2, r * 2.4, 2.2)[..., None] * col('#ffcf6a') * 0.9
    can += radial(W, H, x, y, r * 1.2, r * 1.2, 1.6)[..., None] * col('#fff4d6') * 1.6
    can += radial(W, H, x, y, r * 0.45, r * 0.45, 1.0)[..., None] * 2.0
    # paprsky
    rays = np.zeros((H, W, 3), np.float32)
    rr = np.random.default_rng(21)
    for i in range(26):
        a = rr.random() * 2 * math.pi
        ln = r * (1.6 + rr.random() * 3.2)
        w = max(1, int((2 + rr.random() * 4) * s))
        c = col('#fff1c4') if rr.random() < 0.7 else col('#ff7ae6')
        cv2.line(rays, (int(x), int(y)), (int(x + math.cos(a) * ln), int(y + math.sin(a) * ln * 0.8)), tuple(float(k) for k in c), w, cv2.LINE_AA)
    can += blur(rays, 3 * s + 1) * 0.9 + blur(rays, 14 * s + 3) * 0.6
    # jiskry a střepy odletující od střetu
    sp = np.zeros((H, W, 3), np.float32)
    for i in range(int(140 * s + 30)):
        a = rr.random() * 2 * math.pi
        dd = r * (0.6 + rr.random() ** 0.7 * 5.5)
        px, py = x + math.cos(a) * dd, y + math.sin(a) * dd * 0.75
        ln = (6 + rr.random() * 22) * s
        c = col('#ffe08a') if rr.random() < 0.6 else (col('#ff6ad5') if rr.random() < 0.6 else col('#7feaff'))
        cv2.line(sp, (int(px), int(py)), (int(px + math.cos(a) * ln), int(py + math.sin(a) * ln * 0.75)), tuple(float(k) for k in c), max(1, int(2.2 * s)), cv2.LINE_AA)
    can += sp * 1.1 + blur(sp, 4 * s + 1) * 1.4
    return can


def horde(can, W, H, L, avoid):
    yy0 = np.mgrid[0:H, 0:W][0].astype(np.float32) / H
    fog = np.clip((yy0 - L['fog']) / (1 - L['fog']), 0, 1) ** 1.2
    can *= (1 - 0.75 * fog[..., None])
    core, hot, shade = eyes_layer(W, H, L['eyes'], L['eye_region'], avoid, seed=4, size=L['eye_size'])
    shade = blur(shade, 5 * W / 1920 + 2)
    can *= (1 - 0.6 * shade[..., None])
    can += blur(core, 2.2 * W / 1920 + 0.8) * 1.0
    can += blur(core, 10 * W / 1920 + 3) * 0.6
    can += core * 0.9 + hot
    return can


def logo_layer(can, W, H, L):
    lg = np.load(C2 + 'logo2.npy')        # RGBA (RGB)
    lg = np.dstack([lg[..., 2], lg[..., 1], lg[..., 0], lg[..., 3]]).astype(np.float32)
    lw, lx, ly = L['logo']
    s = lw / lg.shape[1]
    w = warp(lg, W, H, lx, ly, s, L.get('logo_rot', 0), (lg.shape[1] / 2, lg.shape[0] / 2))
    a = w[..., 3]
    back = blur(cv2.dilate(a, np.ones((5, 5), np.uint8), iterations=max(1, int(8 * s))), 30 * s + 4)
    can *= (1 - 0.7 * np.clip(back * 1.4, 0, 1))[..., None]
    can += blur(a, 26 * s + 4)[..., None] * col('#b04dff') * 0.55
    can = can * (1 - a[..., None]) + np.clip(w[..., :3], 0, 1.4) * a[..., None]
    return can, a


def build(L):
    W, H = L['W'], L['H']
    can = background(W, H, L)
    lw = leviathan(W, H, L)
    if L.get('slash_behind'):
        can = slash(can, W, H, L)
    can = place_levi(can, lw, W, H, L)
    can, body = seraphiel(can, W, H, L)
    if not L.get('slash_behind'):
        can = slash(can, W, H, L)
    can = clash(can, W, H, L)
    # horda se vyhne hrdince, hlavě leviatana i logu
    lg = np.load(C2 + 'logo2.npy')
    lwid, lx, ly = L['logo']; ls = lwid / lg.shape[1]
    la = warp(np.dstack([lg[..., 3]] * 4).astype(np.float32), W, H, lx, ly, ls, L.get('logo_rot', 0), (lg.shape[1] / 2, lg.shape[0] / 2))[..., 3]
    avoid = np.maximum(np.maximum(blur(body, 6), blur(lw[..., 3], 6)), cv2.dilate(la, np.ones((5, 5), np.uint8), iterations=int(10 * W / 1920) + 3))
    can = horde(can, W, H, L, avoid)
    # tónování: měkké stlačení světel, sytost, lehká vinětace
    img = np.clip(can, 0, None)
    img = img / (1 + img * 0.22)
    img = np.clip(img * 1.12, 0, 1)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hsv[..., 1] = np.clip(hsv[..., 1] * L.get('sat', 1.18), 0, 1)
    img = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vd = np.sqrt(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.45) / (H * 0.85)) ** 2)
    img *= (1 - 0.35 * np.clip(vd - 0.5, 0, 1) ** 1.3)[..., None]
    img, _ = logo_layer(img, W, H, L)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


LAYOUTS = {
    'land': dict(W=1920, H=1080,
                 teal=(1450, 420, 950, 700), gold=(470, 600, 480, 420),
                 levi_src='L1.png', levi_anchor=(768, 1032), levi=(905, 335, 0.86, 0), maw=(1100, 440, 120),
                 sera_flip=True, sera=(470, 470, 1.02),
                 slash=(480, 520, 430, 190, 332, 64), clash=(895, 318, 62),
                 logo=(860, 735, 902), fog=0.64, eyes=72, eye_size=(6, 26),
                 eye_region=lambda u, v: np.clip((v - 0.64) * 3.0, 0, 1)),
    'port_v': dict(W=1080, H=1620,
                 teal=(820, 560, 760, 800), gold=(500, 900, 420, 460),
                 levi_src='P1.png', levi_anchor=(960, 1560), levi=(905, 640, 0.72, 0), maw=(900, 650, 130),
                 sera_flip=True, sera=(500, 1015, 0.95),
                 slash=(510, 1050, 465, 200, 334, 62), clash=(930, 852, 70),
                 logo=(900, 540, 1440), fog=0.74, eyes=56, eye_size=(6, 24),
                 eye_region=lambda u, v: np.clip((v - 0.76) * 3.5, 0, 1), aura_k=0.66),
    'sq': dict(W=800, H=800,
                 teal=(600, 300, 420, 420), gold=(230, 380, 240, 240),
                 levi_src='L1.png', levi_anchor=(768, 1032), levi=(405, 222, 0.46, 0), maw=(510, 278, 64),
                 sera_flip=True, sera=(210, 400, 0.5),
                 slash=(215, 420, 269, 190, 312, 34), clash=(395, 220, 34),
                 logo=(560, 330, 668), fog=0.66, eyes=48, eye_size=(4, 15),
                 eye_region=lambda u, v: np.clip((v - 0.66) * 3.0, 0, 1)),
}

if __name__ == '__main__':
    L = LAYOUTS[sys.argv[1]]
    out = build(L)
    cv2.imwrite(sys.argv[2], out)
    print('ok', out.shape)

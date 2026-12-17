# Tlustý logotyp VOID SURVIVORS pro obálky: písmo hry (Syncopate Bold), tmavý obrys, 3D hrana, O = černá díra.
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

F = '/root/build/cover2/Syncopate-Bold.ttf'


def text_mask(txt, size, track=0):
    font = ImageFont.truetype(F, size)
    # šířka s prostrkáním
    ws = [font.getbbox(ch)[2] - font.getbbox(ch)[0] for ch in txt]
    adv = [font.getlength(ch) for ch in txt]
    W = int(sum(adv) + track * (len(txt) - 1) + size)
    asc, desc = font.getmetrics()
    H = int(asc + desc + size * 0.2)
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    x = size * 0.5
    boxes = []
    for ch, a in zip(txt, adv):
        d.text((x, size * 0.1), ch, font=font, fill=255)
        bb = font.getbbox(ch)
        boxes.append((x + bb[0], size * 0.1 + bb[1], x + bb[2], size * 0.1 + bb[3]))
        x += a + track
    m = np.asarray(im).astype(np.float32) / 255.0
    ys, xs = np.where(m > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    boxes = [(b[0] - x0, b[1] - y0, b[2] - x0, b[3] - y0) for b in boxes]
    return m[y0:y1, x0:x1], boxes


def grad(h, stops):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    out = np.zeros((h, 1, 3), np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]; p1, c1 = stops[i + 1]
        k = np.clip((t - p0) / max(1e-6, p1 - p0), 0, 1)[..., None]
        sel = ((t >= p0) & (t <= p1))[..., None]
        col = np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k
        out = np.where(sel, col, out)
    return out


def hexc(h):  # → RGB 0..1
    h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


def styled(mask, fill_stops, ext=(0.0, 0.11), depth_col='#3b1270', outline='#13061f', ol=0.075, special=None):
    """mask → RGBA (float) s 3D hranou, obrysem, výplní a odleskem. ext = posun hrany (x, y) v násobcích výšky."""
    h, w = mask.shape
    S = h
    pad = int(S * 0.35)
    H2, W2 = h + 2 * pad, w + 2 * pad
    M = np.zeros((H2, W2), np.float32); M[pad:pad + h, pad:pad + w] = mask
    # 3D hrana (vysunutí dolů/doprava)
    steps = int(S * max(abs(ext[0]), abs(ext[1])))
    E = np.zeros_like(M)
    for k in range(1, steps + 1):
        dx = int(round(ext[0] * S * k / steps)); dy = int(round(ext[1] * S * k / steps))
        sh = np.roll(np.roll(M, dy, 0), dx, 1)
        E = np.maximum(E, sh)
    body = np.maximum(M, E)
    r = max(1, int(S * ol))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    OL = cv2.dilate(body, k)
    OL = cv2.GaussianBlur(OL, (0, 0), 0.8)
    rgb = np.zeros((H2, W2, 3), np.float32)
    a = OL.copy()
    rgb[:] = hexc(outline)
    # hrana: tmavý fialový gradient (dole tmavší)
    ec = grad(H2, [(0, hexc(depth_col)), (1, [c * 0.45 for c in hexc(depth_col)])])
    rgb = rgb * (1 - E[..., None]) + ec * E[..., None]
    # výplň
    fc = grad(H2, [(pad / H2 + p * h / H2, c) for p, c in fill_stops])
    # jemné zastínění zespodu uvnitř písmen
    inner = cv2.erode(M, np.ones((3, 3), np.uint8), iterations=max(1, int(S * 0.02)))
    shade = np.clip(M - cv2.GaussianBlur(inner, (0, 0), S * 0.03), 0, 1)
    fill = fc * (1 - 0.25 * shade[..., None])
    rgb = rgb * (1 - M[..., None]) + fill * M[..., None]
    # odlesk na horní hraně písmen
    top = np.clip(M - np.roll(M, int(S * 0.035), 0), 0, 1)
    top = cv2.GaussianBlur(top, (0, 0), S * 0.006 + 0.5)
    rgb = rgb + top[..., None] * 0.55
    if special is not None:
        rgb, a = special(rgb, a, M, pad)
    return np.dstack([np.clip(rgb, 0, 1.5), np.clip(a, 0, 1)]), pad


def black_hole_O(box, S):
    """O jako černá díra: díra uvnitř písmene černá, prstenec písmene žhavý (bílá → zlatá → oranžová)."""
    def f(rgb, a, M, pad):
        x0, y0, x1, y1 = box
        cx = pad + (x0 + x1) / 2; cy = pad + (y0 + y1) / 2
        rx = (x1 - x0) / 2; ry = (y1 - y0) / 2
        H2, W2 = M.shape
        yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
        d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
        ring = (d < 1.08).astype(np.float32) * M
        # žhavý prstenec: uvnitř bílý, ven oranžový
        t = np.clip((d - 0.55) / 0.5, 0, 1)
        hot = np.stack([np.ones_like(t), 0.95 - 0.45 * t, 0.75 - 0.7 * t], -1)
        hot = hot * (1.15 - 0.2 * t)[..., None]
        rgb = rgb * (1 - ring[..., None]) + hot * ring[..., None]
        # černý střed (otvor písmene)
        hole = ((d < 0.9) * (1 - M)).astype(np.float32)
        hole = cv2.GaussianBlur(hole, (0, 0), 1.0)
        rgb = rgb * (1 - hole[..., None]) + np.array([0.01, 0.0, 0.02], np.float32) * hole[..., None]
        a = np.maximum(a, hole)
        # tenký fialový prstínek světla kolem díry (čočka)
        lens = np.exp(-((d - 0.62) / 0.03) ** 2) * hole
        rgb = rgb + lens[..., None] * np.array([0.8, 0.45, 1.0], np.float32) * 0.9
        return rgb, a
    return f


def logo(scale=1.0, sub_ratio=0.40):
    S = int(420 * scale)
    vm, vb = text_mask('VOID', S, track=int(S * 0.04))
    rgba_v, pv = styled(vm, [(0.0, hexc('#ffffff')), (0.45, hexc('#efe6ff')), (1.0, hexc('#9f6dff'))],
                        special=black_hole_O(vb[1], S))
    sm, sb = text_mask('SURVIVORS', int(S * sub_ratio), track=int(S * sub_ratio * 0.10))
    rgba_s, ps = styled(sm, [(0.0, hexc('#fff8c4')), (0.5, hexc('#ffcf3a')), (1.0, hexc('#ff8a00'))],
                        ext=(0.0, 0.12), depth_col='#7a2b00', ol=0.09)
    # SURVIVORS stejně široké jako VOID (jen písmena, bez okrajů)
    tw = vm.shape[1]
    k = tw / sm.shape[1]
    rgba_s = cv2.resize(rgba_s, (int(rgba_s.shape[1] * k), int(rgba_s.shape[0] * k)), interpolation=cv2.INTER_AREA)
    ps = int(ps * k)
    gap = int(S * 0.02)
    Wt = max(rgba_v.shape[1], rgba_s.shape[1])
    Ht = rgba_v.shape[0] - pv + rgba_s.shape[0] - ps + gap
    out = np.zeros((Ht + pv, Wt, 4), np.float32)
    ox = (Wt - rgba_v.shape[1]) // 2
    out[:rgba_v.shape[0], ox:ox + rgba_v.shape[1]] = rgba_v
    sy = pv + vm.shape[0] + gap - ps + int(S * 0.1)
    ox2 = (Wt - rgba_s.shape[1]) // 2
    seg = out[sy:sy + rgba_s.shape[0], ox2:ox2 + rgba_s.shape[1]]
    hs = seg.shape[0]
    a2 = rgba_s[:hs, :, 3:4]
    seg[..., :3] = seg[..., :3] * (1 - a2) + rgba_s[:hs, :, :3] * a2
    seg[..., 3:4] = np.maximum(seg[..., 3:4], a2)
    ys, xs = np.where(out[..., 3] > 0.01)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


if __name__ == '__main__':
    L = logo(1.0)
    # náhled na tmavém i světlém pozadí
    for name, bgc in [('dark', (0.06, 0.03, 0.12)), ('light', (0.55, 0.35, 0.85))]:
        bg = np.zeros((L.shape[0] + 80, L.shape[1] + 80, 3), np.float32); bg[:] = bgc
        a = L[..., 3:4]
        bg[40:-40, 40:-40] = bg[40:-40, 40:-40] * (1 - a) + np.clip(L[..., :3], 0, 1) * a
        Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)).save('/root/build/cover2/logo2_%s.png' % name)
    np.save('/root/build/cover2/logo2.npy', L)
    print(L.shape)

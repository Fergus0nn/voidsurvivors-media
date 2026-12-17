# CrazyGames preview videos: landscape 1920x1080 + portrait 1080x1620, 30 fps, no audio,
# first frame = cover, then a montage of real gameplay at normal speed.
import subprocess, sys
import numpy as np, cv2

SRC = '/mnt/user-data/uploads/nahrávky ze hry/claude_2026-12-13/'
OUT = '/root/build/cgcover/'
FPS = 30
W, H = 1920, 1080
PW, PH = 1080, 1620

# (file, start s, duration s, portrait crop centre x)
CLIPS = [
    ('future.mp4', 18.5, 3.4, 1000),   # flight to the black hole, time slows down
    ('hard.mp4', 11.3, 3.0, 700),      # Ancient Leviathan: jaws, then the body sweeps through
    ('future.mp4', 36.2, 3.0, 960),    # "your other self" boss inside the black hole, combo
    ('future.mp4', 59.0, 2.4, 1000),   # violet ring, scythe slashes
    ('hard.mp4', 22.0, 2.4, 960),      # Leviathan body + dense horde
    ('future.mp4', 69.1, 1.8, 960),    # the dark closes in: ring of enemies
    ('future.mp4', 65.6, 2.3, 900),    # explosions, kill flash
]
HOLD = 10      # frames of the static cover
XFADE = 15     # frames of cover -> gameplay transition

# ---- grade (LUTs)
x = np.arange(256, dtype=np.float32) / 255.0
tone = np.clip(((x ** 0.84) - 0.5) * 1.14 + 0.53, 0, 1)
TONE = (tone * 255 + 0.5).astype(np.uint8)
SAT = np.clip(np.arange(256) * 1.45, 0, 255).astype(np.uint8)


def grade(f):
    f = cv2.LUT(f, TONE)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    hsv[..., 1] = cv2.LUT(hsv[..., 1], SAT)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def portrait(f, cx):
    cw = H * 2 // 3          # 720
    x0 = int(np.clip(cx - cw // 2, 0, W - cw))
    p = cv2.resize(f[:, x0:x0 + cw], (PW, PH), interpolation=cv2.INTER_CUBIC)
    b = cv2.GaussianBlur(p, (0, 0), 1.1)
    return cv2.addWeighted(p, 1.45, b, -0.45, 0)


def frames(path, start, dur):
    n = int(round(dur * FPS))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{start:.3f}', '-i', SRC + path, '-frames:v', str(n),
                          '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    for _ in range(n):
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    p.stdout.close(); p.wait()


def encoder(path, w, h):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}',
                             '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19',
                             '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                             path], stdin=subprocess.PIPE)


def zoom(img, s):
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, s)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def main():
    cover_l = cv2.imread(OUT + 'final_land.png')
    cover_p = cv2.imread(OUT + 'final_port_v.png')
    assert cover_l.shape == (H, W, 3) and cover_p.shape == (PH, PW, 3)
    el = encoder(OUT + 'VOID_SURVIVORS_preview_landscape_1920x1080.mp4', W, H)
    ep = encoder(OUT + 'VOID_SURVIVORS_preview_portrait_1080x1620.mp4', PW, PH)
    log = open(OUT + 'preview_frames.log', 'w')
    n_out = 0
    for _ in range(HOLD):
        el.stdin.write(cover_l.tobytes()); ep.stdin.write(cover_p.tobytes()); n_out += 1
    for ci, (path, start, dur, cx) in enumerate(CLIPS):
        prev = None
        for i, f in enumerate(frames(path, start, dur)):
            g = grade(f)
            gp = portrait(g, cx)
            if ci == 0 and i < XFADE:
                a = (i + 1) / (XFADE + 1)
                a = a * a * (3 - 2 * a)
                s = 1.0 + 0.18 * a
                gl = cv2.addWeighted(zoom(cover_l, s), 1 - a, g, a, 0)
                gp = cv2.addWeighted(zoom(cover_p, s), 1 - a, gp, a, 0)
                g = gl
            small = cv2.resize(f, (96, 54), interpolation=cv2.INTER_AREA).astype(np.int16)
            d = 0 if prev is None else float(np.abs(small - prev).mean())
            prev = small
            log.write(f'{n_out} clip{ci} {path} t={start + i / FPS:.3f} diff={d:.1f}\n')
            el.stdin.write(g.tobytes()); ep.stdin.write(gp.tobytes()); n_out += 1
    for e in (el, ep):
        e.stdin.close(); e.wait()
    log.close()
    print('frames', n_out, 'seconds', n_out / FPS)


if __name__ == '__main__':
    main()

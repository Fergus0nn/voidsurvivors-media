"""Funny meme-style sound effects, synthesized from scratch (no samples, no licences needed).

Usage: python3 meme_sfx.py OUT_DIR      -> writes airhorn, record_scratch, sad_trombone, boom, boing, bonk,
                                           slide_up, slide_down, ding, dun_dun_dun, whoosh, pop  (.ogg, 48 kHz stereo)
The names can be used as accents in clean_audio.py plans (put OUT_DIR files next to the game sfx).
"""
import os, subprocess, sys
import numpy as np

SR = 48000


def t_(d):
    return np.arange(int(d * SR)) / SR


def env_adsr(n, a=0.005, r=0.05):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def saw(freq_t):
    ph = np.cumsum(freq_t) / SR
    return 2 * (ph % 1.0) - 1


def lowpass(x, cutoff_t):
    """One-pole low-pass with a time-varying cutoff (Hz)."""
    y = np.empty_like(x)
    a = np.exp(-2 * np.pi * np.broadcast_to(cutoff_t, x.shape) / SR)
    p = 0.0
    for i in range(len(x)):
        p = a[i] * p + (1 - a[i]) * x[i]
        y[i] = p
    return y


def bandpass_noise(n, lo, hi, seed=1):
    rng = np.random.default_rng(seed)
    w = rng.standard_normal(n)
    spec = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, n)


def reverb(x, dur=0.8, mix=0.25, seed=3):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.18 * SR))
    ir /= np.abs(ir).sum() / 6
    wet = np.zeros(len(x) + n)
    c = np.convolve(x, ir)
    wet[: min(len(c), len(wet))] = c[: len(wet)]
    out = np.concatenate([x, np.zeros(n)]) * (1 - mix) + wet * mix
    return out


def norm(x, peak=0.89):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x


def airhorn():
    out = []
    for d in (0.16, 0.16, 0.62):
        t = t_(d)
        f0 = 466 * (1 + 0.006 * np.sin(2 * np.pi * 6 * t))
        x = sum(saw(np.full_like(t, f0 * k) * (1 + dt)) for k, dt in ((1, 0), (1.26, .004), (1.5, -.003), (2, .002)))
        x = np.tanh(2.2 * x / 4)
        x = lowpass(x, np.full_like(t, 3800))
        out += [x * env_adsr(len(t), 0.01, 0.03), np.zeros(int(0.05 * SR))]
    return reverb(np.concatenate(out), 0.5, 0.2)


def record_scratch():
    parts = []
    for d, f0, f1 in ((0.13, 300, 1400), (0.18, 1500, 200)):
        t = t_(d)
        f = np.geomspace(f0, f1, len(t))
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
        nz = bandpass_noise(len(t), 600, 5000, seed=int(f0)) * 3
        x = (0.6 * tone + 0.8 * nz) * np.sin(np.pi * np.linspace(0, 1, len(t))) ** 0.5
        parts.append(np.tanh(1.8 * x))
    return np.concatenate(parts)


def sad_trombone():
    notes = [(293.66, 0.42), (277.18, 0.42), (261.63, 0.42), (246.94, 1.25)]
    out = []
    for i, (f, d) in enumerate(notes):
        t = t_(d)
        vib = 1 + (0.012 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.25) / 0.3, 0, 1) if i == 3 else 0)
        x = saw(f * vib * np.ones_like(t)) + 0.5 * saw(2 * f * vib * np.ones_like(t))
        wah = 350 + 1400 * np.sin(np.pi * np.clip(t / min(d, 0.45), 0, 1)) ** 1.5
        if i == 3:
            wah = 350 + 1300 * np.exp(-t / 0.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 2.2 * t) ** 2)
        x = lowpass(lowpass(x, wah), wah)
        out.append(x * env_adsr(len(t), 0.03, 0.08))
    return reverb(np.concatenate(out), 0.7, 0.18)


def boom():
    t = t_(1.6)
    f = 62 * np.exp(-t / 1.2) + 34
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.55)
    click = bandpass_noise(len(t), 80, 2500, seed=7) * np.exp(-t / 0.012) * 2
    x = np.tanh(3.0 * (x + click))
    return reverb(x, 1.0, 0.3)


def boing():
    t = t_(0.7)
    f = 190 * (1 + 0.35 * np.sin(2 * np.pi * 15 * t) * np.exp(-t / 0.28)) * (1 + 0.6 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return x * np.exp(-t / 0.3) * env_adsr(len(t), 0.003, 0.05)


def bonk():
    t = t_(0.3)
    x = (np.sin(2 * np.pi * 620 * t) + 0.7 * np.sin(2 * np.pi * 1060 * t) + 0.4 * np.sin(2 * np.pi * 1730 * t)) * np.exp(-t / 0.045)
    x += bandpass_noise(len(t), 1500, 7000, seed=11) * np.exp(-t / 0.006) * 3
    return np.tanh(1.5 * x)


def slide(up=True):
    t = t_(0.55)
    f = np.geomspace(380, 1500, len(t)) if up else np.geomspace(1500, 300, len(t))
    f = f * (1 + 0.01 * np.sin(2 * np.pi * 7 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.06 * bandpass_noise(len(t), 2000, 6000, seed=5)
    return x * env_adsr(len(t), 0.04, 0.08)


def ding():
    t = t_(1.4)
    x = sum(a * np.sin(2 * np.pi * 1318.5 * k * t) * np.exp(-t / (0.9 / k)) for k, a in ((1, 1), (2.76, .45), (5.4, .25), (8.93, .12)))
    return x * env_adsr(len(t), 0.002, 0.1)


def dun_dun_dun():
    chords = [((98.0, 146.8, 196.0), 0.22, 0.0), ((98.0, 146.8, 196.0), 0.22, 0.33), ((92.5, 138.6, 185.0), 1.35, 0.66)]
    n = int(2.2 * SR)
    out = np.zeros(n)
    for fs, d, st in chords:
        t = t_(d)
        trem = 1 + (0.15 * np.sin(2 * np.pi * 7 * t) if d > 1 else 0)
        x = sum(saw(np.full_like(t, f)) + 0.5 * saw(np.full_like(t, 2 * f * 1.003)) for f in fs)
        x = lowpass(x, np.full_like(t, 1600)) * trem * env_adsr(len(t), 0.01, 0.12 if d < 1 else 0.5)
        i = int(st * SR)
        out[i:i + len(x)] += np.tanh(0.8 * x)
    return reverb(out, 0.9, 0.22)


def whoosh():
    t = t_(0.5)
    nz = bandpass_noise(len(t), 300, 9000, seed=21)
    cut = 400 + 5000 * np.sin(np.pi * t / t[-1]) ** 2
    return lowpass(nz, cut) * np.sin(np.pi * t / t[-1]) ** 1.5 * 3


def pop():
    t = t_(0.12)
    f = np.geomspace(1300, 260, len(t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035)


def scan():
    """Scanner sweep for an X-ray / pass wipe: rising sine with a buzzy edge and a little tremolo."""
    t = t_(0.55)
    f = np.geomspace(320, 1900, len(t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * 0.7 + 0.25 * np.sign(np.sin(ph * 2.0)) * 0.3
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * 38 * t)
    x += bandpass_noise(len(t), 2500, 9000, seed=31) * 0.6
    return reverb(x * env_adsr(len(t), 0.02, 0.18), 0.5, 0.2)


def blip(f0=1320.0):
    """Short UI blip for a label popping in."""
    t = t_(0.09)
    return (np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(2 * np.pi * f0 * 2 * t)) * np.exp(-t / 0.03)


SOUNDS = {"scan": scan, "blip_1": lambda: blip(990.0), "blip_2": lambda: blip(1180.0), "blip_3": lambda: blip(1320.0),
          "blip_4": lambda: blip(1560.0), "airhorn": airhorn, "record_scratch": record_scratch, "sad_trombone": sad_trombone, "boom": boom,
          "boing": boing, "bonk": bonk, "slide_up": lambda: slide(True), "slide_down": lambda: slide(False),
          "ding": ding, "dun_dun_dun": dun_dun_dun, "whoosh": whoosh, "pop": pop}


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, fn in SOUNDS.items():
        x = norm(fn()).astype(np.float32)
        st = np.stack([x, x], 1)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                        "-c:a", "libvorbis", "-q:a", "6", os.path.join(out, name + ".ogg")], input=st.tobytes(), check=True)
        print(name, f"{len(x) / SR:.2f}s")


if __name__ == "__main__":
    main(sys.argv[1])

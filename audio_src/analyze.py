"""Pictures and numbers of sounds, because nobody here can listen.
  run.sh analyze.py sheet out.png name_or_file ...     waveform, spectrogram, spectrum and figures for each sound
  run.sh analyze.py table [filter ...]                 one line of figures per file in data/snd
  run.sh analyze.py compare out.png name ...           spectra and envelopes on top of each other
  run.sh analyze.py scene out.png file.wav ...         a recorded match from tests/test_client_audio.cpp: loudness over time, spectrogram, what happened when
  run.sh analyze.py seams [name ...]                   does any loop click where it starts over?
  run.sh analyze.py course name ...                    loudness over time, one figure per two seconds"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import signal as sg
import bfw
import synth as S

SR = 48000
STOPS = np.array([[0, 0, 4], [28, 16, 68], [79, 18, 123], [129, 37, 129], [181, 54, 122], [229, 80, 100], [251, 135, 97], [254, 194, 135], [252, 253, 191]], float)


def cmap(v):
    v = np.clip(v, 0, 1) * (len(STOPS) - 1); i = np.minimum(v.astype(int), len(STOPS) - 2); f = (v - i)[..., None]
    return (STOPS[i] * (1 - f) + STOPS[i + 1] * f).astype(np.uint8)


def font(size):
    for p in ("/usr/share/fonts/TTF/DejaVuSansMono.ttf", "/usr/share/fonts/liberation/LiberationMono-Regular.ttf", "/usr/share/fonts/noto/NotoSansMono-Regular.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def load(name):
    p = name if os.path.exists(name) else os.path.join(bfw.OUT, name + ".bfw")
    if p.endswith(".wav"):
        return bfw.read_wav(p), {"gain": 1.0, "loop": False, "flags": 0}
    x, h = bfw.read(p)
    if h["rate"] == 24000:                                                 # the same interpolation as in the mixer, so its side effects show
        n = len(x); q = lambda k: x[(np.arange(n) + k) % n]; a, b, e, g = q(-1), q(0), q(1), q(2); f = .5; y = np.empty((2 * n, x.shape[1])); y[0::2] = b; y[1::2] = b + .5 * f * (e - a + f * (2 * a - 5 * b + 4 * e - g + f * (3 * (b - e) + g - a))); x = y
    return x, h


def spectrogram(x, w, h, lo=30.0, hi=20000.0, span=84):
    """Log-frequency picture, levels relative to the loudest cell; long windows for bass, short ones for treble."""
    n = len(x); img = np.zeros((h, w)); freqs = lo * (hi / lo) ** (np.arange(h) / (h - 1)); cols = np.linspace(0, n - 1, w)
    for wl, a, b in ((8192, 0, 160), (4096, 160, 480), (2048, 480, 1500), (1024, 1500, 5000), (512, 5000, 30000)):
        rows = np.nonzero((freqs >= a) & (freqs < b))[0]
        if not len(rows):
            continue
        hop = max(16, min(wl // 8, n // w + 1)); p = np.pad(x, wl // 2); win = np.hanning(wl); k = (len(p) - wl) // hop + 1; idx = np.minimum((cols / hop).astype(int), k - 1); uniq, inv = np.unique(idx, return_inverse=True)
        fr = np.stack([p[i * hop:i * hop + wl] * win for i in uniq]); m = np.abs(np.fft.rfft(fr, axis=1)) / win.sum() * 2; f = np.fft.rfftfreq(wl, 1 / SR); step = (hi / lo) ** (1 / (h - 1)); c = np.concatenate([np.zeros((len(uniq), 1)), np.cumsum(m ** 2, 1)], 1)
        for r in rows:
            i0 = int(np.searchsorted(f, freqs[r] / step ** .5)); i1 = max(i0 + 1, int(np.searchsorted(f, freqs[r] * step ** .5)))
            img[r] = ((c[:, i1] - c[:, i0]) / (i1 - i0))[inv]
    d = 10 * np.log10(img + 1e-14); return np.clip((d - d.max() + span) / span, 0, 1), freqs


def figures(x):
    m = x.mean(1) if x.ndim == 2 else x; a = np.abs(m); pk = np.abs(x).max(); e = np.sqrt(np.convolve(m ** 2, np.ones(96) / 96, "same")); top = e.argmax(); on = np.argmax(a > a.max() * .05)
    def t_db(d):
        w = np.nonzero(e > e.max() * 10 ** (d / 20))[0]; return (w[-1] - on) / SR if len(w) else 0
    p = np.abs(np.fft.rfft(m * 1.0)) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR); tot = p[(f > 20)].sum() + 1e-20
    b = [10 * np.log10(p[(f >= lo) & (f < hi)].sum() / tot + 1e-9) for lo, hi in ((20, 80), (80, 250), (250, 800), (800, 2500), (2500, 7000), (7000, 20000))]
    return dict(sec=len(m) / SR, peak=20 * np.log10(pk + 1e-9), lufs=S.lufs(x), punch=S.punch(x), crest=20 * np.log10(pk / (np.sqrt(np.mean(x ** 2)) + 1e-12)), attack=(top - on) / SR * 1000, t20=t_db(-20), t40=t_db(-40), centroid=float((f * p).sum() / p.sum()), bands=b, dc=float(m.mean()), first=float(np.abs(x[0]).max()), last=float(np.abs(x[-1]).max()))


def text_figures(name, q, h):
    return [f"{name}  {q['sec']:.2f}s  play gain {20 * np.log10(h['gain'] + 1e-9):+.1f} dB",
            f"peak {q['peak']:+.1f}  punch {q['punch']:+.1f}  LUFS {q['lufs']:+.1f}  crest {q['crest']:.1f}  centroid {q['centroid']:.0f} Hz  attack {q['attack']:.1f} ms  -20dB {q['t20'] * 1000:.0f} ms  -40dB {q['t40'] * 1000:.0f} ms",
            "bands dB  sub {:.0f}  low {:.0f}  lowmid {:.0f}  mid {:.0f}  high {:.0f}  air {:.0f}".format(*q["bands"])]


def panel(name, w=760, h=430, sec=None):
    x, info = load(name); q = figures(x); m = x.mean(1) if x.ndim == 2 else x[:, 0] if x.ndim == 2 else x
    if sec:
        k = int(sec * SR); m = m[:k] if len(m) >= k else np.pad(m, (0, k - len(m)))
    im = Image.new("RGB", (w, h), (16, 17, 20)); d = ImageDraw.Draw(im); f = font(12); y = 4
    for line in text_figures(os.path.basename(name), q, info):
        d.text((6, y), line, (225, 225, 215), f); y += 15
    L, R, W0, Wh = 46, w - 116, y + 2, 64; mid = W0 + Wh // 2; cols = np.linspace(0, len(m), R - L + 1).astype(int); pk = np.abs(m).max() + 1e-9
    for i in range(R - L):
        s = m[cols[i]:max(cols[i] + 1, cols[i + 1])]; d.line((L + i, mid - s.max() / pk * Wh / 2, L + i, mid - s.min() / pk * Wh / 2), (120, 200, 170))
    top, bot = W0 + Wh + 6, h - 20; sp, fr = spectrogram(m, R - L, bot - top); im.paste(Image.fromarray(cmap(sp[::-1])), (L, top))
    for hz in (50, 100, 200, 500, 1000, 2000, 5000, 10000):
        yy = bot - 1 - np.log(hz / fr[0]) / np.log(fr[-1] / fr[0]) * (bot - top - 1); d.line((L - 4, yy, L, yy), (150, 150, 150)); d.text((4, yy - 7), f"{hz if hz < 1000 else str(hz // 1000) + 'k'}", (170, 170, 170), f)
    dur = len(m) / SR; step = next(s for s in (.01, .02, .05, .1, .2, .5, 1, 2, 5, 10, 20, 50) if dur / s <= 9)
    for i in range(int(dur / step) + 1):
        xx = L + i * step / dur * (R - L); d.line((xx, bot, xx, bot + 4), (150, 150, 150)); d.text((xx - 8, bot + 5), f"{i * step:g}", (170, 170, 170), f)
    # long-term spectrum on the right, third-octave smoothed, 60 dB wide
    p = np.abs(np.fft.rfft(m)) ** 2; ff = np.fft.rfftfreq(len(m), 1 / SR); c = np.concatenate([[0], np.cumsum(p)]); v = []
    for hz in fr:
        a, b = np.searchsorted(ff, hz / 1.12), np.searchsorted(ff, hz * 1.12); v.append((c[max(b, a + 1)] - c[a]) + 1e-20)
    v = 10 * np.log10(np.array(v)); v = np.clip((v - v.max() + 60) / 60, 0, 1); pts = [(R + 8 + v[i] * 100, bot - 1 - i) for i in range(len(v))]; d.line(pts, (240, 190, 90), 1); d.rectangle((R + 8, top, R + 108, bot), outline=(60, 60, 66))
    return im


def sheet(out, names, cols=2, sec=None, w=760, h=430):
    ims = [panel(n, w, h, sec) for n in names]; rows = (len(ims) + cols - 1) // cols; W, H = w, h; big = Image.new("RGB", (cols * W, rows * H))
    for i, im in enumerate(ims):
        big.paste(im, ((i % cols) * W, (i // cols) * H))
    big.save(out)


def compare(out, names, sec=.4):
    pal = [(255, 120, 90), (110, 200, 255), (150, 230, 120), (240, 210, 90), (220, 140, 255), (255, 170, 200), (130, 240, 220), (200, 200, 200), (255, 150, 40), (120, 140, 255), (180, 255, 180), (255, 90, 160)]
    im = Image.new("RGB", (1500, 760), (16, 17, 20)); d = ImageDraw.Draw(im); f = font(13); lo, hi = 25.0, 20000.0
    fx = lambda hz: 50 + np.log(hz / lo) / np.log(hi / lo) * 900
    for hz in (31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000):
        d.line((fx(hz), 20, fx(hz), 420), (44, 46, 52)); d.text((fx(hz) - 10, 424), str(hz), (170, 170, 170), f)
    for i in range(7):
        d.line((50, 20 + i * 66.6, 950, 20 + i * 66.6), (44, 46, 52)); d.text((8, 12 + i * 66.6), f"-{i * 10}", (170, 170, 170), f)
    d.text((60, 2), "energy per third octave in dB, with play gain, relative to the loudest", (210, 210, 210), f); d.text((60, 446), f"level over time, dB, first {sec * 1000:.0f} ms", (210, 210, 210), f)
    cur = []
    for n in names:
        x, h = load(n); m = (x.mean(1) if x.shape[1] == 1 else x.mean(1) * 1.414) * h["gain"]; k = max(len(m), 48000); p = np.abs(np.fft.rfft(m, k)) ** 2 / 48000; ff = np.fft.rfftfreq(k, 1 / SR); c = np.concatenate([[0], np.cumsum(p)]); fr = lo * (hi / lo) ** (np.arange(300) / 299); v = np.array([c[max(np.searchsorted(ff, z * 1.12), np.searchsorted(ff, z / 1.12) + 1)] - c[np.searchsorted(ff, z / 1.12)] for z in fr]); cur.append((n, fr, 10 * np.log10(v + 1e-14), m, S.punch(x) + 20 * np.log10(h["gain"])))
    top = max(c[2].max() for c in cur)
    for i, (n, fr, v, m, pu) in enumerate(cur):
        col = pal[i % len(pal)]; d.line([(fx(a), 20 + np.clip((top - b) / 60, 0, 1) * 400) for a, b in zip(fr, v)], col, 2); d.text((965, 20 + i * 19), f"{n}  punch {pu:+.1f}", col, f)
        k = int(sec * SR); e = np.sqrt(np.convolve(np.pad(m, (0, max(0, k - len(m))))[:k] ** 2, np.ones(144) / 144, "same")); e = 20 * np.log10(e + 1e-6); xs = np.linspace(0, k - 1, 900).astype(int); d.line([(50 + j, 470 + np.clip(-e[q] / 60, 0, 1) * 270) for j, q in enumerate(xs)], col, 1)
    for i in range(5):
        d.text((50 + i * 225 - 10, 744), f"{i * sec / 4 * 1000:.0f}", (170, 170, 170), f)
    im.save(out)


def table(filters):
    for p in sorted(glob.glob(os.path.join(bfw.OUT, "*.bfw"))):
        n = os.path.basename(p)[:-4]
        if filters and not any(k in n for k in filters):
            continue
        x, h = load(n); q = figures(x); g = 20 * np.log10(h["gain"] + 1e-9)
        print(f"{n:24s} {h['channels']}ch {'adpcm' if h['codec'] else 'pcm  '} {q['sec']:6.2f}s peak {q['peak']:+5.1f} gain {g:+6.1f} punch@play {q['punch'] + g:+6.1f} lufs@play {q['lufs'] + g:+6.1f} crest {q['crest']:4.1f} cent {q['centroid']:6.0f} att {q['attack']:6.1f}ms t20 {q['t20'] * 1000:6.0f} t40 {q['t40'] * 1000:6.0f} bands {' '.join(f'{b:4.0f}' for b in q['bands'])} dc {q['dc']:+.4f} ends {q['first']:.3f}/{q['last']:.3f}")


def seams(names):
    """Would you hear a click where a loop starts over? A click is a jump in level or slope, so the bend (second difference) at the seam is compared with
    the bends of the 100 ms around it, and with the strongest ones of the whole loop: music starts with a drum on the first beat, as on every other bar."""
    bad = 0
    for p in sorted(glob.glob(os.path.join(bfw.OUT, "*.bfw"))):
        n = os.path.basename(p)[:-4]; x, h = bfw.read(p)
        if not h["flags"] & 1 or (names and n not in names):
            continue
        k = 2400; y = np.concatenate([x[-k:], x[:k]]); d = np.abs(np.diff(y, 2, axis=0)).max(1); here = d[k - 2:k].max(); near = np.sort(np.concatenate([d[:k - 4], d[k + 2:]])); ratio = here / (near[int(len(near) * .995)] + 1e-5)
        every = np.abs(np.diff(x, 2, axis=0)).max(1); m = 6000; hits = np.sort(every[:len(every) // m * m].reshape(-1, m).max(1)); hits = hits[-min(5, len(hits))]; ok = ratio < 1.5 or (n.startswith("music") and here < hits); bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {n:20s} bend at the seam {here:.4f} = {ratio:.2f} x the strongest bends nearby, {here / hits:.2f} x a strong hit of the loop")
    return bad


def course(names, step=2.0):
    """Loudness over time, one number per `step` seconds, at play level."""
    for n in names:
        x, h = load(n); g = 20 * np.log10(h["gain"] + 1e-9); k = int(step * SR); print(f"{n:18s}", " ".join(f"{S.lufs(x[i:i + k]) + g:4.0f}" for i in range(0, len(x) - k // 2, k)))


ROWS = [("my shots", ("PlayerShot",), (120, 200, 170)), ("their shots", ("EnemyShot",), (229, 80, 100)), ("hits", ("BloodHit", "ArmorHit", "ShieldHit", "Impact"), (110, 110, 120)), ("kills", ("Kill",), (255, 255, 255)), ("blasts, glass", ("Explosion", "GlassBreak", "SkylightBreak", "SmokePop", "LightPop"), (251, 160, 60)),
        ("hurt, down", ("PlayerHurt", "PlayerDown", "PlayerRevived", "PlateBreak", "DogBite"), (255, 60, 60)), ("voices, dogs", ("EnemyVoice", "DogBark"), (180, 140, 230)), ("steps", ("Footstep", "Land", "Slide"), (90, 130, 150)), ("hands", ("Reload", "Melee", "Throw", "Drink", "Medkit", "DryFire", "PickupTaken", "Purchase"), (150, 190, 110)),
        ("power, sky", ("CircuitFailing", "CircuitOff", "CircuitOn", "Blackout", "Lightning", "Heli", "RopeDrop"), (254, 220, 120)), ("doors, carts", ("DoorOpen", "CarAlarm", "CartHit", "CartGrab"), (140, 160, 255)), ("announcer, waves", ("Announce", "WaveStart", "WaveClear", "CallinStart", "FlashSale"), (120, 220, 255))]


def scene(out, files, w=1900, h=300):
    """What a player heard, on one long strip. The spectrogram is absolute: bright = -30 dB, black = -110 dB."""
    ims = []; f1, f2 = font(13), font(11)
    for p in files:
        x = load(p)[0]; x = x if x.ndim == 2 else np.stack([x, x], 1); n = len(x); sec = n / SR; y = S.kweight(x); c = np.concatenate([[0], np.cumsum((y ** 2).sum(1))]); win = int(.4 * SR); at = np.arange(0, max(1, n - win), int(.1 * SR)); mom = -.691 + 10 * np.log10((c[at + win] - c[at]) / win + 1e-12); L = 120; W = w - L - 12
        im = Image.new("RGB", (w, 150 + h + 16 * len(ROWS) + 40), (14, 16, 18)); d = ImageDraw.Draw(im); X = lambda t: L + t / sec * W; Y = lambda v: 24 + np.clip((-6 - v) / 50, 0, 1) * 116
        d.text((6, 4), f"{os.path.basename(p)}  {sec:.0f} s   integrated {S.lufs(x):.1f} LUFS   loudest 0.4 s {mom.max():.1f}   quietest tenth {np.percentile(mom, 10):.1f}   peak {20 * np.log10(np.abs(x).max() + 1e-9):.1f} dB", fill=(230, 230, 230), font=f1)
        for v in (-10, -20, -30, -40, -50):
            d.line([(L, Y(v)), (L + W, Y(v))], fill=(40, 44, 48)); d.text((70, Y(v) - 6), f"{v}", fill=(150, 150, 150), font=f2)
        d.line([(X((a + win / 2) / SR), Y(m)) for a, m in zip(at, mom)], fill=(120, 200, 170), width=1)
        m = x.mean(1); wl = 2048; cols = np.linspace(0, n - 1, W).astype(int); pad = np.pad(m, wl); acc = 0
        for o in (-.35, 0, .35):
            fr = np.stack([pad[k + wl // 2 + int(o * n / W):][:wl] for k in cols]) * np.hanning(wl); acc = acc + np.abs(np.fft.rfft(fr, axis=1)) ** 2 / 3
        f = np.fft.rfftfreq(wl, 1 / SR); hz = 40 * (16000 / 40) ** (1 - np.arange(h) / (h - 1)); cum = np.concatenate([np.zeros((len(cols), 1)), np.cumsum(acc, 1)], 1); step = (16000 / 40) ** (.5 / h); lo = np.searchsorted(f, hz / step); hi = np.maximum(lo + 1, np.searchsorted(f, hz * step)); lv = 10 * np.log10((cum[:, hi] - cum[:, lo]) / (hi - lo) / (wl * .25) ** 2 + 1e-14).T
        im.paste(Image.fromarray(cmap((lv + 110) / 80)), (L, 146))
        for q in (50, 100, 200, 500, 1000, 2000, 5000, 10000):
            yy = 146 + (1 - np.log(q / 40) / np.log(16000 / 40)) * (h - 1); d.text((70, yy - 6), f"{q if q < 1000 else str(q // 1000) + 'k'}", fill=(150, 150, 150), font=f2)
        ev = p[:-4] + ".txt"; y0 = 150 + h
        for i, (label, kinds, col) in enumerate(ROWS):
            d.text((6, y0 + i * 16), label, fill=(170, 170, 170), font=f2); d.line([(L, y0 + i * 16 + 14), (L + W, y0 + i * 16 + 14)], fill=(28, 30, 33))
        if os.path.exists(ev):
            for line in open(ev):
                q = line.split(); i = next((i for i, k in enumerate(ROWS) if q[1] in k[1]), None)
                if i is not None:
                    xx = X(float(q[0])); d.line([(xx, y0 + i * 16 + 2), (xx, y0 + i * 16 + 12)], fill=ROWS[i][2])
        for s in range(0, int(sec) + 1, 5 if sec > 30 else 1):
            d.text((X(s) - 6, y0 + 16 * len(ROWS) + 4), str(s), fill=(150, 150, 150), font=f2); d.line([(X(s), y0 + 16 * len(ROWS)), (X(s), y0 + 16 * len(ROWS) + 4)], fill=(150, 150, 150))
        ims.append(im)
    big = Image.new("RGB", (w, sum(i.height for i in ims))); y = 0
    for i in ims:
        big.paste(i, (0, y)); y += i.height
    big.save(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "sheet":
        sec = None
        if a[2].startswith("sec="):
            sec = float(a.pop(2)[4:])
        sheet(a[1], a[2:], 2 if len(a) > 3 else 1, sec)
    elif a[0] == "compare":
        sec = .4
        if a[2].startswith("sec="):
            sec = float(a.pop(2)[4:])
        compare(a[1], a[2:], sec)
    elif a[0] == "scene":
        scene(a[1], a[2:])
    elif a[0] == "seams":
        sys.exit(1 if seams(a[1:]) else 0)
    elif a[0] == "course":
        course(a[1:])
    elif a[0] == "table":
        table(a[1:])

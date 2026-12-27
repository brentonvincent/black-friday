"""Building blocks for our sounds: noise, filters, struck and scraped objects, blasts, voices, saturation, rooms, loops, loudness.
Everything works on float64 arrays at 48 kHz, mono (n,) or stereo (n, 2)."""
import zlib
import numpy as np
from numba import njit
from scipy import signal as sg

SR = 48000
TAU = 2 * np.pi


def N(seconds):
    return max(1, int(round(seconds * SR)))


def T(n):
    return np.arange(n) / SR


def db(x):
    return 10.0 ** (np.asarray(x, float) / 20)


def rng(*key):
    """The same key always gives the same sound, on every machine."""
    return np.random.default_rng(zlib.crc32("|".join(map(str, key)).encode()))


# ------------------------------------------------------------------ noise
def white(n, r):
    return r.standard_normal(n)


def shaped(n, r, pts, ch=1):
    """Gaussian noise with a drawn spectrum: pts = [(Hz, dB), ...], straight lines between the points on a log axis. RMS is 1."""
    f = np.fft.rfftfreq(max(n, 256), 1 / SR)
    lf = np.log2(np.maximum(f, 1.0))
    g = db(np.interp(lf, [np.log2(p[0]) for p in pts], [p[1] for p in pts]))
    out = []
    for _ in range(ch):
        z = (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) * g
        x = np.fft.irfft(z, max(n, 256))[:n]
        out.append(x / (np.sqrt(np.mean(x * x)) + 1e-12))
    return out[0] if ch == 1 else np.stack(out, 1)


def tilt_noise(n, r, db_per_oct, lo=20, hi=20000, ref=1000):
    o = lambda f: np.log2(f / ref) * db_per_oct
    return shaped(n, r, [(lo * .5, o(lo) - 24), (lo, o(lo)), (hi, o(hi)), (min(24000, hi * 1.2), o(hi) - 24)])


def smooth_noise(n, r, hz):
    """Slow random curve, about N(0, 1), changing roughly `hz` times a second."""
    k = max(4, int(n / SR * hz * 2) + 4)
    p = r.standard_normal(k)
    x = np.linspace(1, k - 2, n)
    i = x.astype(int)
    f = x - i
    a, b, c, d = p[i - 1], p[i], p[np.minimum(i + 1, k - 1)], p[np.minimum(i + 2, k - 1)]
    y = b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))
    return y


def loop_noise_curve(n, r, cycles):
    """Slow random curve that repeats seamlessly after n samples; `cycles` = highest number of wiggles per loop."""
    t = np.arange(n) / n * TAU
    y = np.zeros(n)
    for k in range(1, cycles + 1):
        y += r.standard_normal() * np.sin(k * t + r.uniform(0, TAU)) / np.sqrt(cycles)
    return y * 1.41


# ------------------------------------------------------------------ filters
def _sos(x, sos):
    return sg.sosfilt(sos, x, axis=0)


def lp(x, f, o=2):
    return _sos(x, sg.butter(o, min(f, 23500), "lowpass", fs=SR, output="sos"))


def hp(x, f, o=2):
    return _sos(x, sg.butter(o, f, "highpass", fs=SR, output="sos"))


def bp(x, lo, hi, o=2):
    return hp(lp(x, hi, o), lo, o)


def _rbj(x, b0, b1, b2, a0, a1, a2):
    return sg.lfilter([b0 / a0, b1 / a0, b2 / a0], [1, a1 / a0, a2 / a0], x, axis=0)


def peq(x, f, gain, q=1.0):
    A = 10 ** (gain / 40); w = TAU * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    return _rbj(x, 1 + al * A, -2 * c, 1 - al * A, 1 + al / A, -2 * c, 1 - al / A)


def shelf(x, f, gain, high=False):
    A = 10 ** (gain / 40); w = TAU * f / SR; c = np.cos(w); al = np.sin(w) / 2 * np.sqrt(2); s = 2 * np.sqrt(A) * al; k = -1 if high else 1
    return _rbj(x, A * ((A + 1) - k * (A - 1) * c + s), k * 2 * A * ((A - 1) - k * (A + 1) * c), A * ((A + 1) - k * (A - 1) * c - s), (A + 1) + k * (A - 1) * c + s, k * -2 * ((A - 1) + k * (A + 1) * c), (A + 1) + k * (A - 1) * c - s)


@njit(cache=True)
def _svf(x, fc, q, mode):
    """Trapezoidal state-variable filter; cutoff and q may change every sample. mode 0 low, 1 band (peak 1), 2 high."""
    y = np.empty_like(x)
    s1 = 0.0
    s2 = 0.0
    for i in range(x.shape[0]):
        g = np.tan(np.pi * min(max(fc[i], 5.0), 22000.0) / 48000.0)
        k = 1.0 / q[i]
        a1 = 1.0 / (1.0 + g * (g + k))
        v3 = x[i] - s2
        v1 = a1 * s1 + g * a1 * v3
        v2 = s2 + g * v1
        s1 = 2 * v1 - s1
        s2 = 2 * v2 - s2
        y[i] = v2 if mode == 0 else (k * v1 if mode == 1 else x[i] - k * v1 - v2)
    return y


def svf(x, fc, q=.7071, mode="lp"):
    n = len(x)
    fc = np.broadcast_to(np.asarray(fc, float), (n,)).copy(); q = np.broadcast_to(np.asarray(q, float), (n,)).copy()
    m = {"lp": 0, "bp": 1, "hp": 2}[mode]
    if x.ndim == 2:
        return np.stack([_svf(x[:, c].copy(), fc, q, m) for c in range(2)], 1)
    return _svf(np.ascontiguousarray(x, float), fc, q, m)


@njit(cache=True)
def _onepole(x, k):
    y = np.empty_like(x)
    s = 0.0
    for i in range(x.shape[0]):
        s += k[i] * (x[i] - s)
        y[i] = s
    return y


def lp1(x, fc):
    k = 1 - np.exp(-TAU * np.broadcast_to(np.asarray(fc, float), (len(x),)) / SR)
    return _onepole(np.ascontiguousarray(x, float), k.copy())


# ------------------------------------------------------------------ envelopes
def fall(n, t60, t0=0.0):
    """Exponential decay by 60 dB in t60 seconds, starting at t0."""
    t = T(n) - t0
    return np.where(t < 0, 0.0, 10.0 ** (-3 * np.maximum(t, 0) / t60))


def swell(n, a, t60):
    """Attack of `a` seconds (quarter sine), then exponential decay."""
    t = T(n)
    return np.where(t < a, np.sin(np.pi / 2 * np.minimum(t / max(a, 1e-6), 1)) ** 2, 10.0 ** (-3 * np.maximum(t - a, 0) / t60))


def pts(n, points, log=False):
    """Line through (seconds, value) points; log=True interpolates in decibels-like proportion."""
    x = [p[0] for p in points]; y = [p[1] for p in points]
    return np.exp(np.interp(T(n), x, np.log(np.maximum(y, 1e-7)))) if log else np.interp(T(n), x, y)


def fades(x, a=0.0, b=0.0):
    x = x.copy(); n = len(x)
    if a > 0:
        k = min(n, N(a)); w = np.sin(np.linspace(0, np.pi / 2, k)) ** 2; x[:k] *= w if x.ndim == 1 else w[:, None]
    if b > 0:
        k = min(n, N(b)); w = np.cos(np.linspace(0, np.pi / 2, k)) ** 2; x[n - k:] *= w if x.ndim == 1 else w[:, None]
    return x


def mul(x, e):
    return x * (e if x.ndim == 1 else e[:, None])


# ------------------------------------------------------------------ placing things on a timeline
def add(buf, x, at, g=1.0, pan=None):
    """Adds x into buf at `at` seconds. pan -1..1 when buf is stereo and x mono (equal power)."""
    i = int(round(at * SR)); j = 0
    if i < 0:
        j = -i; i = 0
    m = min(len(buf) - i, len(x) - j)
    if m <= 0:
        return buf
    s = x[j:j + m] * g
    if buf.ndim == 2 and s.ndim == 1:
        p = (0.0 if pan is None else pan) * .5 + .5
        s = np.stack([s * np.cos(p * np.pi / 2), s * np.sin(p * np.pi / 2)], 1)
    elif buf.ndim == 1 and s.ndim == 2:
        s = s.mean(1)
    buf[i:i + m] += s
    return buf


def shift(x, seconds):
    """Delay by a fraction of a sample too (linear), same length."""
    d = seconds * SR; i = np.arange(len(x)) - d
    return np.interp(i, np.arange(len(x)), x, left=0, right=0)


def warp(x, rate):
    """Plays x at a changing speed (array or number)."""
    rate = np.broadcast_to(np.asarray(rate, float), (len(x),))
    p = np.cumsum(rate) - rate[0]
    keep = p < len(x) - 1
    return np.interp(p[keep], np.arange(len(x)), x)


def stereo(x, r, width=.5, ms=9):
    """Mono to stereo without phasey bass: adds opposite short diffuse copies of the part above 250 Hz."""
    n = len(x); h = hp(x, 250, 1)
    k = N(ms / 1000)
    ir = r.standard_normal(k) * fall(k, ms / 1000 * 1.2); ir /= np.sqrt((ir ** 2).sum())
    side = sg.fftconvolve(h, ir)[:n]
    return np.stack([x + width * side, x - width * side], 1)


# ------------------------------------------------------------------ tones
def tone(freq, phase=0.0):
    """Sine that follows a frequency curve."""
    return np.sin(phase + TAU * np.cumsum(np.asarray(freq, float)) / SR)


@njit(cache=True)
def _blep_saw(f, ph):
    y = np.empty_like(f)
    for i in range(f.shape[0]):
        dt = f[i] / 48000.0
        v = 2 * ph - 1
        if ph < dt:
            t = ph / dt
            v -= t + t - t * t - 1
        elif ph > 1 - dt:
            t = (ph - 1) / dt
            v -= t * t + t + t + 1
        y[i] = v
        ph += dt
        if ph >= 1:
            ph -= 1
    return y


def saw(freq, phase=0.0):
    return _blep_saw(np.asarray(freq, float).copy(), float(phase) % 1.0)


def square(freq, width=.5, phase=0.0):
    f = np.asarray(freq, float)
    return .5 * (_blep_saw(f.copy(), phase % 1.0) - _blep_saw(f.copy(), (phase + width) % 1.0)) + 0.0


# ------------------------------------------------------------------ struck objects
@njit(cache=True)
def _modal(n, f, tau, a, ph):
    y = np.zeros(n)
    for k in range(f.shape[0]):
        if f[k] >= 23000.0 or a[k] == 0.0:
            continue
        w = 2 * np.pi * f[k] / 48000.0
        d = np.exp(-1.0 / (tau[k] * 48000.0))
        m = min(n, int(tau[k] * 48000.0 * 11) + 1)
        re = a[k] * np.sin(ph[k])
        im = a[k] * np.cos(ph[k])
        c = d * np.cos(w)
        s = d * np.sin(w)
        for i in range(m):
            y[i] += re
            re, im = re * c + im * s, im * c - re * s
    return y


def modal(n, f, t60, a, phase=None):
    """Sum of decaying sine modes. f in Hz, t60 in seconds, a = amplitude."""
    f = np.atleast_1d(np.asarray(f, float)); t60 = np.broadcast_to(np.asarray(t60, float), f.shape).copy(); a = np.broadcast_to(np.asarray(a, float), f.shape).copy()
    ph = np.zeros(len(f)) if phase is None else np.asarray(phase, float)
    return _modal(int(n), f, np.maximum(t60, 1e-4) / 6.908, a, ph)


def contact(x, ms):
    """A soft or slow contact cannot excite high modes: smooth with a half-sine as long as the contact."""
    k = max(1, int(ms * 48))
    if k < 2:
        return x
    w = np.sin(np.pi * (np.arange(k) + .5) / k); return sg.fftconvolve(x, w / w.sum())[:len(x)]


def modes(r, count, lo, hi, t60_lo, t60_hi, tilt=-3.0, crowd=1.0):
    """Random but believable mode set: frequencies denser upward (crowd > 1), higher ones die faster, `tilt` dB per octave."""
    u = np.sort((np.arange(count) + r.uniform(.1, .9, count)) / count) ** (1 / crowd)
    f = lo * (hi / lo) ** u; o = np.log2(f / lo) / np.log2(hi / lo)
    t60 = t60_lo * (t60_hi / t60_lo) ** o * r.uniform(.65, 1.4, count)
    a = db(tilt * np.log2(f / lo)) * r.uniform(.35, 1.0, count) * r.choice([-1, 1], count)
    return f, t60, a


def bar(f0, count=8):
    """Overtones of a free metal bar or rod."""
    k = np.arange(1, count + 1); b = (k + .5) ** 2; b[0] = 1.50562 ** 2; return f0 * b / b[0]


def plate(f0, aspect, count):
    """Overtones of a simply supported plate, sorted."""
    m = np.arange(1, 24); g = (m[:, None] ** 2 + (m[None, :] * aspect) ** 2).ravel(); g = np.sort(g); return f0 * g[:count] / g[0]


def hit(r, n, f, t60, a, ms=.12, click=0.0, click_hz=5000, spread=.0):
    """One strike: modes softened by the contact time plus an optional broadband click."""
    x = modal(n, np.asarray(f) * (1 + spread * r.standard_normal(len(f))), t60, a)
    if ms > .03:
        x = contact(x, ms)
    if click:
        m = N(.004); c = hp(white(m, r), click_hz * .5, 1) * fall(m, .0025); x[:m] += lp(c, min(20000, click_hz * 3), 1) * click * (np.abs(x).max() + 1e-9)
    return x


def grains(n, r, rate, make, t0=0.0, t1=None, amp=lambda u: 1.0, ch=1):
    """Random small events (debris, drops, sparks): `rate` per second (number or function of time 0..1), make(r) returns one grain."""
    dur = n / SR; t1 = dur if t1 is None else t1; buf = np.zeros(n) if ch == 1 else np.zeros((n, 2)); peak = max(rate(u) for u in np.linspace(0, 1, 33)) if callable(rate) else rate
    t = t0
    while peak > 0:
        t += r.exponential(1 / peak)
        if t >= t1:
            break
        u = (t - t0) / (t1 - t0)
        if callable(rate) and r.uniform() > rate(u) / peak:
            continue
        add(buf, make(r), t, amp(u) * r.uniform(.25, 1.0) ** 1.5, None if ch == 1 else r.uniform(-.9, .9))
    return buf


def rub(n, r, lo, hi, env, rough=40, depth=.6):
    """Friction: band noise whose strength flickers, as cloth, leather or a sliding magazine does."""
    x = bp(white(n, r), lo, hi, 2); m = np.abs(lp(white(n, r), rough, 1)); m /= m.mean() + 1e-12
    x = x * (1 - depth + depth * m) * env; return x / (np.sqrt(np.mean(x * x)) + 1e-12) * np.sqrt(np.mean(env * env))


# ------------------------------------------------------------------ blasts
def blast(n, ms, at=0.0, b=1.0):
    """Friedlander pressure wave: instant rise, positive phase of `ms`, shallow suction afterwards. Peak 1."""
    t = (T(n) - at) * 1000 / ms
    x = np.where(t < 0, 0.0, (1 - t) * np.exp(-b * np.maximum(t, 0)))
    return x


# ------------------------------------------------------------------ level and colour
def third_octaves(x, freqs):
    """Energy per third octave around each frequency, dB."""
    n = max(len(x), 16384); p = sum(np.abs(np.fft.rfft(c, n)) ** 2 for c in ([x] if x.ndim == 1 else x.T)); f = np.fft.rfftfreq(n, 1 / SR); c = np.concatenate([[0], np.cumsum(p)]); o = []
    for hz in freqs:
        a, b = np.searchsorted(f, hz / 1.1225), np.searchsorted(f, hz * 1.1225); o.append(c[max(b, a + 1)] - c[a])
    return 10 * np.log10(np.array(o) + 1e-20)


def min_phase(freqs, gains_db, taps=2048):
    """Filter with a drawn response and no pre-echo."""
    n = taps * 4; f = np.fft.rfftfreq(n, 1 / SR); g = np.interp(np.log2(np.maximum(f, 5)), np.log2(freqs), gains_db); lg = g * np.log(10) / 20; full = np.concatenate([lg, lg[-2:0:-1]]); c = np.fft.ifft(full).real; w = np.zeros(n); w[0] = 1; w[1:n // 2] = 2; w[n // 2] = 1
    h = np.fft.ifft(np.exp(np.fft.fft(c * w))).real[:taps]; h[taps // 2:] *= np.cos(np.linspace(0, np.pi / 2, taps - taps // 2)) ** 2; return h


def match(x, target, most=10.0, amount=1.0):
    """Bends the overall colour of x toward a drawn curve [(Hz, dB per third octave), ...]. This is how we voice sounds without ears: the curve says how the thing should sound."""
    fr = 25 * 2 ** (np.arange(30) / 3); want = np.interp(np.log2(fr), [np.log2(t[0]) for t in target], [t[1] for t in target]); have = third_octaves(x, fr); have = np.convolve(np.pad(have, 1, mode="edge"), [.25, .5, .25], "valid"); d = want - have; use = (fr >= target[0][0] * .9) & (fr <= target[-1][0] * 1.1); d -= np.average(d[use], weights=db(want[use]) + .05); d = np.clip(d, -most, most) * amount; h = min_phase(fr, d); n = len(x)
    return sg.fftconvolve(x, h)[:n] if x.ndim == 1 else np.stack([sg.fftconvolve(x[:, c], h)[:n] for c in range(2)], 1)


def sat(x, drive=1.0, bias=0.0):
    """Smooth saturation at four times the sample rate, so no harsh aliases appear."""
    y = sg.resample_poly(x, 4, 1, axis=0); y = np.tanh(y * drive + bias) - np.tanh(bias)
    return sg.resample_poly(y, 1, 4, axis=0)[:len(x)] / np.tanh(max(drive, .5))


@njit(cache=True)
def _comp(level, thr, ratio, att, rel, knee):
    g = np.empty_like(level)
    s = 0.0
    for i in range(level.shape[0]):
        l = 20 * np.log10(level[i] + 1e-9) - thr
        o = 0.0 if l < -knee else (l if l > knee else (l + knee) ** 2 / (4 * knee))
        want = -o * (1 - 1 / ratio)
        s += (want - s) * (att if want < s else rel)
        g[i] = s
    return g


def compress(x, thr=-18, ratio=4, att=.002, rel=.08, makeup=0.0, knee=4.0):
    lvl = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    g = _comp(lvl, thr, ratio, 1 - np.exp(-1 / (att * SR)), 1 - np.exp(-1 / (rel * SR)), knee)
    return mul(x, db(g + makeup))


def limit(x, ceil=.97, look=.0012, rel=.05):
    lvl = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); need = np.minimum(1, ceil / np.maximum(lvl, 1e-9)); k = N(look)
    from scipy.ndimage import minimum_filter1d
    m = minimum_filter1d(need, 2 * k + 1); s = _release(m, 1 - np.exp(-1 / (rel * SR))); w = np.hanning(2 * k + 3)[1:-1]; w /= w.sum(); g = np.convolve(np.pad(s, k, mode="edge"), w, "valid")
    return mul(x, g)


@njit(cache=True)
def _release(m, k):
    y = np.empty_like(m); s = 1.0
    for i in range(m.shape[0]):
        s = m[i] if m[i] < s else s + (m[i] - s) * k
        y[i] = s
    return y


def norm(x, peak=.97):
    return x * (peak / (np.abs(x).max() + 1e-12))


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x) ** 2)) + 1e-12)


def unit(x):
    return x / rms(x)


def trim(x, floor_db=-66, tail=.02, keep=.03):
    """Cuts the silent end below floor_db relative to the peak and fades what remains."""
    a = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); on = np.nonzero(a > a.max() * db(floor_db))[0]
    e = min(len(x), (on[-1] if len(on) else 0) + N(keep)); return fades(x[:e], 0, min(tail, e / SR * .5))


def conv(x, ir):
    if ir.ndim == 2:
        x2 = x if x.ndim == 2 else np.stack([x, x], 1); return np.stack([sg.fftconvolve(x2[:, c], ir[:, c]) for c in range(2)], 1)
    return sg.fftconvolve(x, ir) if x.ndim == 1 else np.stack([sg.fftconvolve(x[:, c], ir) for c in range(2)], 1)


def loop_blend(x, n, xf):
    """Makes the first n samples of x loop: what follows n is blended into the start (equal power, for noise-like sounds)."""
    k = min(N(xf), len(x) - n); w = np.linspace(0, np.pi / 2, k); y = x[:n].copy(); a, b = np.sin(w), np.cos(w)
    y[:k] = mul(x[:k], a) + mul(x[n:n + k], b); return y


def around(x, f):
    """Runs a filter over a loop twice, so its memory at the start matches the end."""
    return f(np.concatenate([x, x]))[len(x):]


def fold(x, n):
    """Wraps everything after n samples back to the start: tails of a musical loop ring into its beginning."""
    y = np.zeros((n,) + x.shape[1:])
    for s in range(0, len(x), n):
        p = x[s:s + n]; y[:len(p)] += p
    return y


# ------------------------------------------------------------------ the store hall: mirror images of the source in a 96 x 8.6 x 64 m box plus scattered sound
BANDS = np.array([125, 250, 500, 1000, 2000, 4000, 8000, 16000.0])


@njit(cache=True)
def _images(out, size, src, ear, look, refl, tmax, air, scatter):
    """Adds every mirror image within tmax seconds to out[band, sample]."""
    c = 343.0
    rmax = tmax * c
    nx = int(rmax / (2 * size[0])) + 1
    ny = int(rmax / (2 * size[1])) + 1
    nz = int(rmax / (2 * size[2])) + 1
    for ix in range(-nx, nx + 1):
        for iy in range(-ny, ny + 1):
            for iz in range(-nz, nz + 1):
                for q in range(8):
                    qx = q & 1
                    qy = (q >> 1) & 1
                    qz = (q >> 2) & 1
                    px = (1 - 2 * qx) * src[0] + 2 * ix * size[0] - ear[0]
                    py = (1 - 2 * qy) * src[1] + 2 * iy * size[1] - ear[1]
                    pz = (1 - 2 * qz) * src[2] + 2 * iz * size[2] - ear[2]
                    d = np.sqrt(px * px + py * py + pz * pz)
                    if d > rmax or d < .05:
                        continue
                    w0 = abs(ix - qx) + abs(ix)
                    w1 = abs(iz - qz) + abs(iz)
                    fl = abs(iy - qy)
                    ro = abs(iy)
                    k = w0 + w1 + fl + ro
                    if k == 0:
                        continue
                    cosang = (px * look[0] + py * look[1] + pz * look[2]) / d
                    g = (.62 + .38 * cosang) / d * scatter ** (w0 + w1 + ro) * .93 ** fl
                    t = d / c * 48000.0
                    i = int(t)
                    f = t - i
                    if i + 1 >= out.shape[1]:
                        continue
                    for b in range(out.shape[0]):
                        a = g * refl[0, b] ** fl * refl[1, b] ** ro * refl[2, b] ** (w0 + w1) * np.exp(-air[b] * d)
                        out[b, i] += a * (1 - f)
                        out[b, i + 1] += a * f


def _bank(x, f):
    """Splits into octave bands that sum back flat enough for our use."""
    lo, hi = f / np.sqrt(2), f * np.sqrt(2)
    if f <= 125:
        return lp(x, hi, 3)
    if f >= 16000:
        return hp(x, lo, 3)
    return hp(lp(x, hi, 3), lo, 3)


_ir_cache = {}


def hall(dist=1.0, seconds=2.8, t60=(2.7, 2.6, 2.35, 2.0, 1.55, 1.05, .6, .38), size=(96.0, 8.6, 64.0), direct=0.0, seed="hall", height=1.5, wide=1.0, diffuse=1.0):
    """Stereo impulse response between a source `dist` meters in front of the listener and two ears 0.2 m apart, without (or with) the direct sound.
    Level: the direct sound at 1 m would be a pulse of height 1."""
    key = (dist, seconds, tuple(t60), tuple(size), direct, seed, height, wide, diffuse)
    if key in _ir_cache:
        return _ir_cache[key]
    r = rng("ir", seed, dist); n = N(seconds); t = T(n); sz = np.array(size); me = np.array([.46 * sz[0], 1.66, .57 * sz[2]]); src = me + np.array([.12 * dist, height - 1.66, -dist])
    src = np.minimum(np.maximum(src, .3), sz - .3)
    a = np.array([[.02, .02, .03, .04, .05, .06, .08, .10], [.30, .24, .20, .20, .25, .32, .40, .5], [.12, .12, .14, .16, .20, .24, .30, .4]])   # floor, roof with trusses, walls behind shelves
    refl = np.sqrt(1 - a); air = np.array([.00005, .0001, .0003, .0006, .0012, .0035, .012, .035]) * .5 * 2.3
    vol = sz.prod(); out = np.zeros((n, 2))
    for e in range(2):
        s = -1 if e == 0 else 1; look = np.array([s * .82 * wide, .0, -.57]); look /= np.linalg.norm(look); ear = me + np.array([s * .1 * wide, 0, 0]); spec = np.zeros((8, n)); _images(spec, sz, src, ear, look, refl, min(seconds, 1.0), air, .80)
        for b, f in enumerate(BANDS):
            env = 10 ** (-3 * t / t60[b]) * (1 - np.exp(-np.maximum(t - dist / 343 - .004, 0) / .045))
            # reverberant energy of the box: 4/(room constant), spread over the decay; the scattered field carries most of it
            alpha = .161 * vol / t60[b] / (2 * (sz[0] * sz[1] + sz[1] * sz[2] + sz[0] * sz[2])); area = 2 * (sz[0] * sz[1] + sz[1] * sz[2] + sz[0] * sz[2]); energy = 16 * np.pi / (area * alpha / (1 - min(alpha, .9)))
            tail = white(n, r) * env; tail *= np.sqrt(energy / ((tail ** 2).sum() + 1e-12)) * diffuse
            # soften the mirror images a little more with every meter: racks and goods break them up
            m = N(.03); ker = r.standard_normal(m) * fall(m, .012); ker /= np.sqrt((ker ** 2).sum()); sharp = np.exp(-t / .09); im = spec[b] * sharp + sg.fftconvolve(spec[b] * (1 - sharp), ker)[:n]
            out[:, e] += _bank(im + tail, f)
    if direct:
        i = N(dist / 343); out[i] += direct / max(dist, .3)
    _ir_cache[key] = out
    return out


def small_room(seconds=.35, t60=.3, bright=6000, seed="room", density=2200):
    """Short stereo ambience for foley: random early taps thickening into noise."""
    r = rng("ir", seed); n = N(seconds); out = np.zeros((n, 2))
    for e in range(2):
        x = white(n, r) * fall(n, t60) * np.minimum(1, T(n) / .012); k = r.integers(N(.002), N(.05), 18); x *= .3; x[k] += r.choice([-1, 1], 18) * db(-12 * k / N(.05)) * 1.3; out[:, e] = hp(lp(x, bright, 1), 150, 1)
    return out / np.sqrt((out ** 2).sum() / 2)


# ------------------------------------------------------------------ loudness (ITU-R BS.1770 weighting)
def kweight(x):
    x = sg.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, .73248077421585], x, axis=0)
    return sg.lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, .99007225036621], x, axis=0)


def lufs(x):
    """Integrated loudness with gating; for sounds shorter than 0.4 s the whole sound counts as one block."""
    x = x[:, None] if x.ndim == 1 else x; y = kweight(np.concatenate([x, np.zeros((N(.05), x.shape[1]))])); w = N(.4); p = (y ** 2).sum(1) * (2.0 / x.shape[1] if x.shape[1] == 1 else 1.0) * (.5 if x.shape[1] == 1 else 1.0)
    if len(p) <= w:
        return -.691 + 10 * np.log10(p.sum() / w + 1e-12)
    c = np.concatenate([[0], np.cumsum(p)]); s = np.arange(0, len(p) - w, N(.1)); z = (c[s + w] - c[s]) / w; l = -.691 + 10 * np.log10(z + 1e-12); g = l > -70
    if not g.any():
        return -70.0
    rel = -.691 + 10 * np.log10(z[g].mean()) - 10; g &= l > rel; return float(-.691 + 10 * np.log10(z[g].mean() + 1e-12))


def punch(x, win=.05):
    """Loudest 50 ms after ear weighting, in dB. This is what balances one-shots against each other. A mono sound counts as played from the front (0.707 per ear)."""
    x = x[:, None] if x.ndim == 1 else x; y = kweight(np.concatenate([x, np.zeros((N(win), x.shape[1]))])); p = (y ** 2).sum(1); c = np.concatenate([[0], np.cumsum(p)]); w = N(win); w = min(w, len(p) - 1)
    return float(10 * np.log10(((c[w:] - c[:-w]) / w).max() + 1e-12))

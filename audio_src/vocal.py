"""A small throat: glottal pulses and breath pushed through moving formants. People, dogs and radio babble all come out of this."""
import numpy as np
from numba import njit
from scipy import signal as sg
import synth as S
from synth import N, T, db


@njit(cache=True)
def _glottis(f0, oq, jit, shim, sub):
    """Derivative of the airflow between the vocal folds, one pulse per cycle. Runs at 96 kHz. jit/shim: random change of length/strength per cycle, sub: every second pulse weaker (rough, growling)."""
    y = np.zeros(f0.shape[0]); ph = 0.0; k = 0; jf = 1.0; a = 1.0; m = jit.shape[0]
    for i in range(f0.shape[0]):
        o = oq[i]; t1 = o * .64; t2 = o - t1
        if ph < t1:
            y[i] = a * .5 * np.pi / t1 * np.sin(np.pi * ph / t1) * .5
        elif ph < o:
            y[i] = -a * np.pi / (2 * t2) * np.sin(np.pi * (ph - t1) / (2 * t2)) * .5
        ph += f0[i] * jf / 96000.0
        if ph >= 1.0:
            ph -= 1.0; k += 1; jf = 1.0 + jit[k % m]; a = (1.0 + shim[k % m]) * (1.0 - sub[i] * (k & 1))
    return y


def glottis(f0, r, oq=.58, jitter=.012, shimmer=.06, sub=0.0):
    n = len(f0); f = np.repeat(np.asarray(f0, float), 2); o = np.repeat(np.broadcast_to(np.asarray(oq, float), (n,)), 2).copy(); s = np.repeat(np.broadcast_to(np.asarray(sub, float), (n,)), 2).copy()
    j = np.clip(r.standard_normal(4096), -2.5, 2.5) * jitter; h = np.clip(r.standard_normal(4096), -2.5, 2.5) * shimmer; return sg.resample_poly(_glottis(f, o, j, h, s), 1, 2)[:n]


def formants(x, table):
    """Parallel resonators. table = [(Hz, bandwidth Hz, dB), ...], each value a number or a curve."""
    y = np.zeros(len(x))
    for i, (f, bw, g) in enumerate(table):
        f = np.broadcast_to(np.asarray(f, float), (len(x),)); y += (-1) ** i * S.svf(x, f, np.maximum(.6, f / bw), "bp") * db(g)
    return y


VOWELS = {"a": (730, 1090, 2440, 3400), "A": (640, 1190, 2390, 3350), "e": (530, 1840, 2480, 3450), "i": (300, 2250, 3010, 3600), "o": (570, 860, 2410, 3300), "u": (330, 920, 2240, 3200), "r": (490, 1350, 1700, 3200), "@": (500, 1500, 2500, 3500)}


def glide(n, stops, k):
    """Formant k along [(second, vowel), ...], smoothed like a tongue."""
    y = np.interp(T(n), [s[0] for s in stops], [VOWELS[s[1]][k] for s in stops]); w = N(.030); y = np.convolve(np.pad(y, w, mode="edge"), np.hanning(w) / np.hanning(w).sum(), "same")[w:-w]; return y


def speak(r, n, f0, env, stops, size=1.0, breath=.10, effort=.6, sub=0.0, jitter=.012):
    """Voiced sound. env: loudness curve. size: throat length (1 = man). effort 0..1: shouting opens the high formants and shortens the open phase."""
    src = glottis(f0, r, .66 - .22 * effort, jitter, .07, sub) * env; src /= np.abs(src).max() + 1e-9; puff = S.white(n, r) * env; puff = S.hp(puff, 700, 1); src = src + puff / (np.abs(puff).max() + 1e-9) * breath * (.5 + .5 * np.abs(src) / (np.abs(src).max() + 1e-9))
    g = [0, -5 + 4 * effort, -11 + 7 * effort, -17 + 8 * effort]; bw = [90, 110, 170, 260]; return formants(src, [(glide(n, stops, k) / size, bw[k] * (1.25 + .5 * effort), g[k]) for k in range(4)])


def hiss(r, n, env, stops, size=1.0, level=(0, -3, -6, -10)):
    """Whispered: the same mouth without the folds."""
    return formants(S.white(n, r) * env, [(glide(n, stops, k) / size, [160, 220, 320, 500][k], level[k]) for k in range(4)])

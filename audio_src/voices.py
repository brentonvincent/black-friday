"""The Liquidators talk over a scrambled radio. What you hear is the melody of an order, never a word: random syllables, squeezed through a helmet speaker that keeps losing lock.
Also the store's own announcer: a calm voice, so far away in the horn speakers that only the subtitle tells you what it says."""
import numpy as np
from recipes import sound
import synth as S
import vocal as V
from synth import N, T, db
from guns import clack

U = lambda r, a, b: r.uniform(a, b)


def babble(r, count, rate, f0, tune, size, effort, breath=.16, rough=.10):
    """`count` nonsense syllables. tune: pitch curve over the phrase as [(0..1, factor)]."""
    L = [U(r, .80, 1.25) / rate for _ in range(count)]; L[-1] *= 1.45; total = sum(L); n = N(total + .12); t = T(n); vow = list(V.VOWELS); stops, env, accents = [], np.zeros(n), np.ones(n); noise = np.zeros(n); at = .01
    for k, d in enumerate(L):
        a, b = r.choice(vow), r.choice(vow); kind = r.choice(["stop", "stop", "hiss", "hum", "none"]); on = {"stop": U(r, .028, .050), "hiss": U(r, .045, .080), "hum": U(r, .03, .05), "none": .012}[kind]; core = d - on - U(r, .008, .03); s = at + on
        i0, i1 = N(s), min(n, N(s + core)); m = i1 - i0; u = np.linspace(0, 1, m); env[i0:i1] = np.maximum(env[i0:i1], np.minimum(1, u * core / .016) * np.minimum(1, (1 - u) * core / .035) * U(r, .72, 1.0)); accents += .10 * U(r, -.6, 1.4) * np.exp(-((t - s - core * .4) / .07) ** 2); stops += [(s, a), (s + core, b)]
        if kind == "stop":
            m = N(.022); S.add(noise, S.svf(S.white(m, r), U(r, 700, 3600), 1.2, "bp") * S.fall(m, .018), s - .010, 1.3)
        if kind == "hiss":
            m = N(on); S.add(noise, S.bp(S.white(m, r), U(r, 1500, 2300), 6500, 1) * np.sin(np.pi * np.linspace(0, 1, m)) ** .7, at, .75)
        if kind == "hum":
            i0, i1 = N(at), N(at + on); env[i0:i1] = np.maximum(env[i0:i1], .28)
        at += d
    u = np.clip((t - .01) / total, 0, 1); f = f0 * np.interp(u, [p[0] for p in tune], [p[1] for p in tune]) * accents * (1 + .012 * S.smooth_noise(n, r, 9)); x = V.speak(r, n, f, S.lp1(env, 70), stops, size, breath, effort, rough, .016); return x / (np.abs(x).max() + 1e-9) + noise * .42


def squelch(r, seconds, close=True):
    n = N(seconds); x = S.bp(S.white(n, r), 500, 3400, 2) * (S.fall(n, seconds * 1.6) if close else np.linspace(.2, 1, n)); return x / np.abs(x).max()


def radio(r, x, lost=1.6, hum=47.0):
    """Encrypted handset inside a helmet. lost: dropouts per second."""
    pre, post = U(r, .045, .07), U(r, .09, .15); n = N(pre) + len(x) + N(post) + N(.05); y = np.zeros(n); S.add(y, x, pre, 1.0); t = T(n); y = S.bp(y, 420, 2900, 2); y = S.compress(y / np.abs(y).max(), -24, 6, .002, .07); y /= np.abs(y).max(); y = y * (1 - .30 + .30 * np.sin(S.TAU * hum * t))
    gate = np.ones(n); st = S.bp(S.white(n, r), 700, 3200, 1); st /= S.rms(st); k = pre + .05
    while k < pre + len(x) / 48000:                                                                         # the scrambler loses lock: a slice repeats or turns to static
        k += r.exponential(1 / lost); w = U(r, .018, .055); a, b = N(k), N(k + w)
        if b >= n - N(post):
            break
        if r.random() < .5:
            c = N(.009); y[a:b] = np.resize(y[a:a + c], b - a)
        else:
            gate[a:b] = .12; y[a:b] = y[a:b] * .12 + st[a:b] * .10
    y = S.sat(y, 3.4, .12); h = 5; y = np.repeat(y[::h], h)[:n]; y = np.round(y * 40) / 40; live = np.interp(t, [0, .006, pre + len(x) / 48000 + .02, pre + len(x) / 48000 + .03], [0, 1, 1, 0]); y = (y + st * .035) * live; y = S.hp(S.lp(y, 3700, 3), 330, 2); y = S.match(y, [(300, -11), (450, -4), (700, -1), (1100, 0), (1700, 0), (2600, -1), (3600, -7), (5000, -18)], 11); y /= np.abs(y).max()
    S.add(y, squelch(r, .030, False), .004, .22); S.add(y, clack(r, .4, .4, .7, .4, .06, .8), 0, .18); S.add(y, squelch(r, post), pre + len(x) / 48000 + .02, .30); return S.trim(S.sat(y, 1.2), -48)


def man(r, low=112, high=150):
    return U(r, low, high), U(r, .95, 1.07)


@sound("voice_alert", "voices", variants=6, punch=-17, pitch=.03, vary_db=.5, prio=145)
def voice_alert(r, v):
    """Spotted you: short, rising, loud."""
    f, z = man(r, 150, 190); return radio(r, babble(r, int(r.integers(2, 5)), 5.4, f, [(0, .92), (.35, 1.25), (.75, 1.32), (1, 1.02)], z, .95, .18, .14))


@sound("voice_attack", "voices", variants=6, punch=-17.5, pitch=.03, vary_db=.5, prio=135)
def voice_attack(r, v):
    """An order, falling at the end."""
    f, z = man(r, 135, 170); return radio(r, babble(r, int(r.integers(4, 7)), 6.0, f, [(0, 1.10), (.25, 1.22), (.7, 1.0), (1, .78)], z, .80, .16, .10))


@sound("voice_reload", "voices", variants=5, punch=-19, pitch=.03, vary_db=.5, prio=130)
def voice_reload(r, v):
    f, z = man(r, 125, 155); return radio(r, babble(r, int(r.integers(2, 4)), 6.6, f, [(0, 1.15), (.5, 1.0), (1, .84)], z, .62, .16, .08), 1.0)


@sound("voice_pain", "voices", variants=7, punch=-18, pitch=.04, vary_db=.6, prio=130)
def voice_pain(r, v):
    n = N(.42); L = U(r, .15, .26); t = T(n); u = np.clip(t / L, 0, 1); f = U(r, 150, 205) * (1 + .30 * np.sin(np.pi * u ** .6) - .30 * u); e = np.minimum(1, t / .012) * np.where(t < L, 1 - .5 * u ** 2, .5 * np.exp(-(t - L) / .03)); a, b = r.choice(["a", "A", "e", "o"]), r.choice(["@", "A"]); return radio(r, S.norm(V.speak(r, n, f, e, [(0, a), (L, b)], U(r, .95, 1.06), .28, .9, .22, .035)), .8)


@sound("voice_death", "voices", variants=7, punch=-17.5, pitch=.04, vary_db=.6, prio=140)
def voice_death(r, v):
    """The cry breaks off, the radio stays open for a moment."""
    n = N(U(r, .75, 1.05)); L = n / 48000 - .10; t = T(n); u = np.clip(t / L, 0, 1); f = U(r, 165, 215) * np.interp(u, [0, .15, .5, 1], [.95, 1.25, 1.0, .52]) * (1 + .03 * S.smooth_noise(n, r, 13)); e = np.minimum(1, t / .015) * np.interp(u, [0, .5, .85, 1], [1, .85, .4, 0]) * np.maximum(.2, 1 + .3 * S.smooth_noise(n, r, 12)); a = r.choice(["a", "A", "o"]); x = S.norm(V.speak(r, n, f, e, [(0, a), (L * .6, "A"), (L, "@")], U(r, .95, 1.06), .30, .85, .30, .045)); y = radio(r, x, 3.5)
    z = np.zeros(len(y) + N(.30)); S.add(z, y, 0, 1); S.add(z, squelch(r, .30), len(y) / 48000 - .10, .16); return S.trim(z, -46)


@sound("voice_maniac", "voices", variants=5, punch=-15.5, pitch=.03, vary_db=.4, prio=205)
def voice_maniac(r, v):
    """The Maniac runs and screams: one long cry without a radio, up, held until his voice breaks, and a gasp for air."""
    L = U(r, 1.25, 1.55); n = N(L + .34); t = T(n); u = np.clip(t / L, 0, 1); f = U(r, 208, 252) * np.interp(u, [0, .10, .30, .75, .93, 1], [.72, 1.12, 1.30, 1.36, 1.18, .80]) * (1 + .035 * np.sin(S.TAU * U(r, 5.2, 6.8) * t) * np.clip(t * 3, 0, 1) + .045 * S.smooth_noise(n, r, 17))
    e = np.minimum(1, t / .035) * np.interp(u, [0, .08, .8, .95, 1], [.5, 1, .96, .55, 0]) * np.maximum(.45, 1 + .22 * S.smooth_noise(n, r, 21)); a, b = (("A", "a"), ("a", "e"), ("A", "@"), ("a", "A"), ("e", "a"))[v % 5]; y = V.speak(r, n, f, S.lp1(e, 60), [(0, a), (L * .6, b), (L, "@")], U(r, .93, 1.02), .34, 1.0, .34, .03); y /= np.abs(y).max() + 1e-9
    g = N(.24); S.add(y, S.bp(S.white(g, r), 700, 3600, 1) * np.sin(np.pi * np.linspace(0, 1, g)) ** 1.5, L + .07, .10); y = S.peq(S.peq(S.hp(y, 150, 2), 1500, 4, .9), 3000, 3, 1.2); return S.trim(S.sat(S.compress(y / (np.abs(y).max() + 1e-9), -18, 4, .003, .09), 2.2, .08), -46)


@sound("radio_ack", "voices", variants=5, punch=-23, pitch=.0, prio=150)
def radio_ack(r, v):
    """Your own side answers a call-in: same radio, calmer man, better reception."""
    f, z = man(r, 100, 122); return radio(r, babble(r, int(r.integers(4, 7)), 5.6, f, [(0, 1.05), (.3, 1.12), (.7, .98), (1, .80)], z, .35, .10, .04), .35, 0.0)


@sound("pa_voice", "voices", variants=5, punch=-25, prio=140)
def pa_voice(r, v):
    """Horn speakers in the ceiling, several of them, all at different distances. The words drown in the hall."""
    x = babble(r, int(r.integers(8, 12)), 4.7, U(r, 186, 204), [(0, 1.0), (.2, 1.13), (.5, 1.03), (.8, .98), (1, .82)], .86, .22, .12, 0.0); x = S.bp(x, 380, 4200, 2); x = S.peq(S.peq(x, 900, 5, 1.1), 2100, 4, 1.3); x = S.sat(S.compress(x / np.abs(x).max(), -20, 3, .004, .1), 1.7); n = len(x) + N(1.7); out = np.zeros((n, 2))
    for d, g, p in ((.016, 1.0, -.25), (.041, .70, .45), (.074, .50, -.7), (.112, .34, .75)):
        S.add(out, S.lp(x, 4400 - 12000 * d, 1), d, g * .4, p)
    h = S.conv(x, S.hall(22, 2.6, seed="pa", height=5.5, diffuse=1.5)); h = h[:n] / np.abs(h).max(); m = np.zeros((n, 2)); m[:len(h)] = h; y = S.hp(out / np.abs(out).max() + m * .38, 260); return S.fades(y / np.abs(y).max(), .005, .5)

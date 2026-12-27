"""What the store sounds like when nobody shoots: rain on two acres of sheet roof, lamps, fridges, wind through broken glass, thunder, and a building that does not like the weather."""
import numpy as np
from numba import njit
from recipes import sound
import synth as S
from synth import N, T, db
from guns import clack
from foley import thud, cage
from impacts import bubble, tinkle, imp_cardboard
from creatures import steady

U = lambda r, a, b: r.uniform(a, b)


@njit(cache=True)
def _drops(out, at, f, t60, a, pan, chirp):
    """Very many tiny decaying tones, wrapped around the loop."""
    n = out.shape[0]
    for k in range(at.shape[0]):
        w = 2 * np.pi * f[k] / 48000.0; d = np.exp(-6.908 / (t60[k] * 48000.0)); g = a[k]; ph = 0.0; m = int(t60[k] * 48000.0 * 1.1); l = np.cos((pan[k] * .5 + .5) * np.pi / 2); rr = np.sin((pan[k] * .5 + .5) * np.pi / 2)
        for i in range(m):
            j = (at[k] + i) % n; y = np.sin(ph) * g * min(1.0, i / 12.0); out[j, 0] += y * l; out[j, 1] += y * rr; g *= d; ph += w; w *= 1.0 + chirp[k] / 48000.0


def drops(n, r, per_s, lo, hi, t_lo, t_hi, chirp=0.0, spread=.95, power=2.2):
    k = int(per_s * n / 48000); out = np.zeros((n, 2)); f = lo * (hi / lo) ** r.random(k); _drops(out, r.integers(0, n, k), f, r.uniform(t_lo, t_hi, k), r.random(k) ** power * (lo / f) ** .35, r.uniform(-spread, spread, k), np.full(k, float(chirp))); return out


def bed(n, r, pts, xf=.8, ch=2):
    x = S.shaped(n + N(xf), r, pts, ch); return S.loop_blend(x, n, xf)


def round_trip(x, ir):
    """Reverb for loops: the tail of the end lands in the beginning."""
    return S.fold(S.conv(np.concatenate([x, np.zeros((len(ir),) + x.shape[1:])]), ir)[:len(x) + len(ir)], len(x))


@sound("rain_inside_loop", "ambience", lufs=-32, prio=130, loop=True, stream=True)
def rain_inside(r, v):
    """Heavy rain on a corrugated steel deck eight meters up, with nothing under it but air."""
    n = N(14.0); hit = drops(n, r, 2600, 190, 1500, .02, .075) + drops(n, r, 420, 130, 520, .05, .14) * 1.6; hit /= S.rms(hit); near = drops(n, r, 26, 480, 1700, .04, .10, 0, .9, 1.0); near /= np.abs(near).max(); ir = S.hall(9, 1.9, seed="roof", height=8.2, diffuse=1.6); wet = round_trip(hit * .8 + near * 2.2, ir / np.sqrt((ir ** 2).sum() / 2)); wet /= S.rms(wet); air = bed(n, r, [(40, -14), (90, -4), (180, 0), (420, -1), (900, -5), (2000, -13), (5000, -24), (12000, -40), (19000, -56)]); gust = 1 + .16 * S.loop_noise_curve(n, r, 5)
    x = (wet * .72 + air * .62 + S.lp(hit, 1800, 1) * .20) * np.clip(gust, .6, 1.5)[:, None]; return S.around(x, lambda q: S.hp(q, 45))


@sound("rain_loop", "ambience", lufs=-29, prio=130, loop=True, stream=True)
def rain_open(r, v):
    """Under the open sky: asphalt, puddles, car roofs."""
    n = N(12.0); fine = drops(n, r, 5200, 1600, 9000, .003, .009); fine /= S.rms(fine); pud = drops(n, r, 190, 480, 2600, .010, .040, 14.0, .9, 1.6); pud /= S.rms(pud); tin = drops(n, r, 70, 300, 1100, .03, .09, 0, .8); tin /= S.rms(tin); air = bed(n, r, [(60, -20), (200, -12), (600, -7), (1500, -3), (4000, 0), (8000, -2), (14000, -9)]); gust = np.clip(1 + .18 * S.loop_noise_curve(n, r, 6), .6, 1.6)[:, None]
    x = (air * .80 + fine * .55 + pud * .34 + tin * .18) * gust; return S.around(x, lambda q: S.shelf(S.hp(q, 70), 4500, -6, True))


@sound("rain_asphalt_loop", "ambience", lufs=-29, prio=130, loop=True, stream=True)
def rain_asphalt_loop(r, v):
    """Standing in the parking lot: spatter around the boots, plopping puddles, a gutter somewhere, the hiss of the whole wide lot."""
    n = N(13.0); near = drops(n, r, 1500, 2600, 11000, .002, .006, 0, .95, 3.0); near /= S.rms(near); fine = drops(n, r, 6400, 2200, 10000, .002, .006, 0, .95, 1.2); fine /= S.rms(fine); pud = drops(n, r, 120, 520, 2100, .014, .050, 22.0, .9, 1.9); pud /= S.rms(pud); wide = bed(n, r, [(60, -22), (150, -15), (350, -9), (900, -5), (2000, -2), (4000, 0), (8000, -3), (14000, -11)])
    run = bed(n, r, [(150, -30), (400, -12), (900, 0), (1600, -4), (3000, -14), (8000, -34)]) * (1 + .45 * S.loop_noise_curve(n, r, 60))[:, None] * np.array([.35, 1.0]); gust = np.clip(1 + .22 * S.loop_noise_curve(n, r, 5), .55, 1.7)[:, None]
    x = (wide * .58 + fine * .50 + near * .52 + pud * .40) * gust + run * .13; return S.around(x, lambda q: S.shelf(S.hp(q, 80), 4500, -6, True))


@sound("rain_car_loop", "ambience", lufs=-31, prio=95, loop=True)
def rain_car_loop(r, v):
    """Rain on one parked car: a thin steel roof over a hollow cabin, the bonnet higher, the windscreen dull."""
    n = N(8.0); m = n + N(.4); x = np.zeros(m); roof = S.plate(96, 1.35, 22); hood = S.plate(163, 1.2, 16); glass = np.array([420.0, 910, 1530, 2400])
    for f, t60, rate, g in ((roof, .085, 46, 1.0), (hood, .055, 34, .75), (glass, .016, 40, .5)):
        for _ in range(int(rate * 8)):
            q = f * (1 + .01 * r.standard_normal(len(f))); y = S.modal(N(.16), q, t60 * (q / q[0]) ** -.45, np.abs(r.standard_normal(len(f))) * (q / q[0]) ** -.55, r.uniform(0, 6, len(f))); S.add(x, S.contact(y, U(r, .15, .7)), r.uniform(0, 8.0), g * U(r, .1, 1) ** 2.4)
    tick = drops(n, r, 420, 1800, 7000, .002, .005, 0, 0, 2.0).sum(1); tick /= S.rms(tick); y = S.fold(x, n); y /= S.rms(y); return S.around((y + tick * .16) * np.clip(1 + .2 * S.loop_noise_curve(n, r, 5), .5, 1.6), lambda q: S.hp(q, 70))


@sound("leak_loop", "ambience", lufs=-31, prio=100, loop=True)
def leak_loop(r, v):
    """Water falling from the skylight frame onto the shop floor. One place, so mono."""
    L = 7.0; n = N(L); m = n + N(.5); x = np.zeros(m); t = .0
    while t < L:                                                                                            # heavy drops with a splash each
        S.add(x, S.bp(S.white(N(.05), r), 900, 7000, 1) * S.fall(N(.05), .028), t, U(r, .15, .55)); S.add(x, bubble(r, 600, 2400), t + U(r, .004, .02), U(r, .2, .9)); [S.add(x, bubble(r, 1500, 5200), t + U(r, .01, .10), U(r, .05, .25)) for _ in range(3)]; t += r.exponential(.085)
    thin = S.loop_blend(S.bp(S.white(n + N(.4), r), 1200, 9000, 1), n, .4) * (1 + .3 * S.loop_noise_curve(n, r, 30)); return S.around(S.fold(x, n) + thin * .035, lambda q: S.hp(q, 200))


@sound("drip", "ambience", variants=7, punch=-31, pitch=.10, vary_db=2.0, prio=50)
def drip(r, v):
    n = N(.45); x = np.zeros(n); f = U(r, 620, 1350); S.add(x, S.bp(S.white(N(.012), r), 1800, 9000, 1) * S.fall(N(.012), .007), 0, .20); m = N(.12); t = T(m); S.add(x, S.tone(f * (1 + U(r, 2.5, 6) * t)) * S.fall(m, U(r, .04, .09)) * np.minimum(1, t / .001), U(r, .010, .022), 1.0); S.add(x, bubble(r, 1400, 3200), U(r, .045, .09), .30); return S.trim(x, -50)


@sound("hum_loop", "ambience", lufs=-36, prio=75, loop=True)
def hum_loop(r, v):
    """High-bay lamps: mains hum and a dry electric hiss. Two fixtures slightly apart, so it breathes."""
    L = 8.0; n = N(L); t = T(n); x = np.zeros(n)
    for hz, g in ((120.0, 1.0), (120.125, .55)):
        for h, a in ((1, 1.0), (2, .75), (3, .30), (4, .42), (5, .18), (6, .26), (8, .17), (10, .12), (12, .09), (16, .06), (20, .04)):
            x += np.sin(S.TAU * steady(L, hz * h) * t + U(r, 0, 6)) * a * g
    ph = (t * 120.0) % 1.0; nz = S.loop_blend(S.bp(S.white(n + N(.4), r), 2200, 9500, 1), n, .4); return x * .20 + nz * np.exp(-ph / .25) * .16


@sound("vent_loop", "ambience", lufs=-40, prio=78, loop=True, stream=True)
def vent_loop(r, v):
    """Air handlers on the roof, felt more than heard. Their stopping is what makes a blackout quiet."""
    n = N(12.0); x = bed(n, r, [(30, -9), (55, 0), (120, -3), (300, -9), (800, -19), (2200, -34), (7000, -56), (16000, -74)]); t = T(n); tone_ = sum(np.sin(S.TAU * steady(12, 58.3) * h * t + h) * a for h, a in ((1, .34), (2, .16), (3, .07), (4, .05))); return x * (1 + .10 * S.loop_noise_curve(n, r, 7))[:, None] + np.stack([tone_, np.roll(tone_, 211)], 1)


@sound("fridge_loop", "ambience", lufs=-36, prio=80, loop=True)
def fridge_loop(r, v):
    """A wall of glass-door coolers: compressor, fan, one loose grille."""
    L = 8.0; n = N(L); t = T(n); x = sum(np.sin(S.TAU * steady(L, 59.0) * h * t + U(r, 0, 6)) * a for h, a in ((.5, .30), (1, 1.0), (2, .8), (3, .35), (4, .30), (5, .14), (6, .16), (8, .09), (11, .05))) * (1 + .07 * S.loop_noise_curve(n, r, 9)); fan = S.loop_blend(S.shaped(n + N(.5), r, [(90, -12), (260, 0), (700, -6), (1800, -18), (5000, -36), (14000, -60)]), n, .5); m = n + N(.3); j = np.zeros(m)
    for k in range(int(L * 29.5)):
        S.add(j, S.modal(N(.05), [780, 1340, 2350, 3900], [.018, .015, .010, .006], [1, .8, .5, .3]), k / 29.5 + U(r, 0, .004), U(r, 0, 1) ** 3)
    return S.around(x * .30 + fan * .34 + S.fold(j, n) * .10 * np.clip(.4 + S.loop_noise_curve(n, r, 6), 0, 1.5), lambda q: S.hp(q, 25))


@sound("wind_loop", "ambience", lufs=-32, prio=95, loop=True, stream=True)
def wind_loop(r, v):
    """Storm across a hole in the roof: a low moan that finds a note now and then."""
    n = N(16.0); out = []
    for c in range(2):
        g = np.clip(1 + .55 * S.loop_noise_curve(n, r, 5) + .20 * S.loop_noise_curve(n, r, 16), .15, 2.6); two = np.concatenate([np.ones(1), g]); w = S.white(n, r); w2 = np.concatenate([w, w]); gg = np.concatenate([g, g]); y = S.svf(w2, 190 + 260 * gg, .8, "bp") * gg ** 1.4; y += S.svf(w2, 520 + 250 * gg, 11, "bp") * np.clip(gg - .9, 0, 2) ** 1.5 * 1.5 + S.svf(w2, 905 + 330 * gg, 16, "bp") * np.clip(gg - 1.15, 0, 2) ** 1.5 * 1.2; y = S.lp(y, 1100, 1); y += S.lp(w2, 170, 1) * gg * .85; out.append(y[n:])
    x = np.stack(out, 1); m = x.mean(1, keepdims=True); return S.around(m * .5 + x * .7, lambda q: S.hp(q, 32))


# ------------------------------------------------------------------ thunder: a crooked channel of a few hundred pieces, every piece sends its own shock wave, and they arrive one after another
def thunder_dry(r, near, seconds, segs=520):
    n = N(seconds); out = np.zeros((n, 2)); p = np.array([U(r, -.5, .5) * near, 0.0, -near]); d = np.array([0, 1.0, 0]); path = []
    for k in range(segs):
        d = d + r.standard_normal(3) * [.42, .16, .42]; d[1] = abs(d[1]) * .6 + (.25 if k < segs * .45 else .02); d /= np.linalg.norm(d); step = U(r, 5, 15); p = p + d * step; path.append((p.copy(), d.copy(), step))
        if k % 60 == 40:
            q, e = p.copy(), r.standard_normal(3)                                                           # side branch
            for _ in range(18):
                e = e / np.linalg.norm(e) + r.standard_normal(3) * .4; q = q + e / np.linalg.norm(e) * 11; path.append((q.copy(), e / np.linalg.norm(e), 6.0))
    t0 = min(np.linalg.norm(q) for q, _, _ in path) / 340 - .01
    for q, e, s in path:
        R = np.linalg.norm(q); at = R / 340 - t0; i = int(at * 48000)
        if i >= n - 10:
            continue
        face = abs(np.dot(e, q / R)); width = .0009 + .0032 * face + R * 2.6e-6; k = N(width * 6); u = np.arange(k) / 48000 / width; w = np.where(u < 1, 1 - 2 * u, 0.0); w = S.lp1(w, 21000 / (1 + R / 95)); a = s * (1.15 - .85 * face) * near / R; pan = np.clip(q[0] / R, -.8, .8) * .5 + .5; m = min(k, n - i); out[i:i + m, 0] += w[:m] * a * np.cos(pan * np.pi / 2); out[i:i + m, 1] += w[:m] * a * np.sin(pan * np.pi / 2)
    return out


def thunder_voice(r, near, seconds, dull, color, shape, segs=520):
    x = thunder_dry(r, near, seconds, segs); n = len(x); x = S.mul(x, S.pts(n, shape, True)); ir = np.stack([S.lp(S.white(N(1.6), r) * S.fall(N(1.6), 2.4), 380, 1) for _ in range(2)], 1); ir /= np.sqrt((ir ** 2).sum() / 2); e = S.conv(x, ir)[:n]; y = x / np.abs(x).max() + e / np.abs(e).max() * .75; y = S.match(S.lp(S.hp(y, 24, 2), dull, 1), color, 12); y = S.compress(y / np.abs(y).max(), -16, 1.8, .004, .30); return S.limit(S.fades(S.norm(S.sat(y / np.abs(y).max(), 1.6), 1.1), 0, 1.6), .96)


@sound("thunder", "ambience", variants=4, punch=-9.5, pitch=.05, vary_db=1.0, prio=190)
def thunder(r, v):
    """Close: it tears before it rolls."""
    return thunder_voice(r, U(r, 260, 480), 7.5, 5200, [(25, -7), (40, -1), (63, 0), (100, -1), (160, -3), (250, -5), (400, -7), (630, -9), (1000, -12), (1600, -15), (2500, -18), (4000, -23), (8000, -34)], [(0, 1), (.7, 1), (1.3, .45), (1.9, .62), (3.0, .26), (4.6, .13), (7.5, .03)])


@sound("thunder_far", "ambience", variants=4, punch=-19, pitch=.07, vary_db=1.5, prio=150, half=True)
def thunder_far(r, v):
    return thunder_voice(r, U(r, 1700, 2900), 10.0, 520, [(25, -4), (40, 0), (63, 0), (100, -3), (160, -7), (250, -12), (400, -18), (630, -25), (1000, -34), (2000, -48)], [(0, .25), (.9, 1), (1.8, .5), (3.0, .85), (4.6, .35), (7.0, .14), (10, .03)], 1300)


# ------------------------------------------------------------------ the building itself, between waves
@sound("creak", "ambience", variants=9, punch=-29, pitch=.08, vary_db=2.0, prio=60)
def creak(r, v):
    """Something in the dark that is probably nothing."""
    n = N(2.4); x = np.zeros(n); t = T(n); k = v % 5
    if k == 0:                                                                                              # roof truss taking load: stick-slip groan
        L = U(r, .7, 1.3); u = np.clip(t / L, 0, 1); rate = U(r, 38, 60) * (1 + .5 * np.sin(np.pi * u) + .08 * S.smooth_noise(n, r, 9)); p = np.cumsum(rate) / 48000; i = np.nonzero(np.diff(np.floor(p)) > 0)[0]; i = i[i < N(L)]; e = np.zeros(n); e[i] = np.sin(np.pi * u[i]) ** 1.2 * r.uniform(.6, 1, len(i)); f = np.sort(U(r, 170, 230) * np.array([1, 1.61, 2.47, 3.3, 4.6, 6.1, 8.3])); x += S.conv(e, S.modal(N(.3), f, .09 * (f / f[0]) ** -.4, [1, .9, .7, .6, .4, .3, .2]))[:n]
    elif k == 1:                                                                                            # sheet metal ticking as it cools
        at = .02
        for _ in range(int(r.integers(3, 6))):
            f = S.plate(U(r, 230, 420), 2.0, 14); S.add(x, S.contact(S.modal(N(.5), f, .18 * (f / f[0]) ** -.5, r.uniform(.2, 1, 14) * db(-np.arange(14.0))), .2), at, U(r, .3, 1)); at += U(r, .08, .5)
    elif k == 2:                                                                                            # a box slides off a shelf
        S.add(x, S.rub(N(.28), r, 300, 2600, np.linspace(.2, 1, N(.28)), 60, .6), 0, .16); S.add(x, imp_cardboard(r, v), .52, .8); S.add(x, thud(r, 105, .10, .6, .3, 1.0), .52, .9); S.add(x, imp_cardboard(r, v + 1), .66, .35)
    elif k == 3:                                                                                            # a cart settles somewhere
        S.add(x, cage(r, N(.8), 1, .7), .0, .8); S.add(x, thud(r, 150, .05, .5, .2, 1.0), .0, .4); S.add(x, cage(r, N(.6), 1, .5), U(r, .12, .22), .35)
    else:                                                                                                   # steel shelf upright knocks once, then again, softer
        for at, g in ((0, 1.0), (U(r, .16, .30), .45)):
            f = S.bar(U(r, 105, 150), 9); S.add(x, S.contact(S.modal(N(1.2), f, .5 * (f / f[0]) ** -.4, db(-2.0 * np.arange(9.0)), r.uniform(0, 6, 9)), .7), at, g)
    h = S.conv(x, S.hall(24, 2.4, seed="creak")).mean(1)[:n]; y = x / np.abs(x).max() * .8 + h / np.abs(h).max() * .5; return S.fades(S.lp(S.hp(y, 55), 5200, 1), 0, .6)

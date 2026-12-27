"""The floating base: wind at 600 meters, flames in concrete bells, a cable that carries everything, a long way down, and the parcels that run."""
import numpy as np
from recipes import sound
import synth as S
import vocal as V
from synth import N, T, db
from guns import clack, close_room
from foley import thud
from impacts import chip, crack
from ambience import bed, round_trip
from creatures import motor

U = lambda r, a, b: r.uniform(a, b)


def curve(n, r, cycles, lo, hi):
    """A slow random curve between two values that closes at the end of the loop."""
    c = S.loop_noise_curve(n, r, cycles); c = (c - c.min()) / (c.max() - c.min()); return lo + (hi - lo) * c


def around(x, f):
    return S.around(x, f)


# ------------------------------------------------------------------ wind
@sound("sky_wind_loop", "sky", lufs=-30, prio=130, loop=True, stream=True, half=True)
def sky_wind_loop(r, v):
    """Air that has met nothing for a hundred kilometers: deep, wide and never quite still. Two bodies of it, one after the other, left and right."""
    n = N(17.0); low = bed(n, r, [(28, -10), (55, -1), (110, 0), (220, -3), (450, -9), (900, -17), (2000, -28), (6000, -46)]); mid = bed(n, r, [(90, -26), (220, -10), (420, 0), (800, -2), (1500, -10), (3200, -24), (8000, -44)]); low /= S.rms(low); mid /= S.rms(mid)
    a, b = curve(n, r, 5, .55, 1.25), curve(n, r, 7, .10, 1.0); side = curve(n, r, 4, .72, 1.0); pan = np.stack([side, 1.72 - side], 1); hum = np.zeros((n, 2))
    for k, f in enumerate((171.0, 238.0, 322.0)):                                             # a railing sings when a gust comes: hardly a tone, more a color
        w = S.svf(S.loop_blend(S.white(n + N(.8), r), n, .8), f * (1 + .05 * curve(n, r, 6, -1, 1)), 14, "bp"); S.add(hum, w / S.rms(w) * curve(n, r, 8, 0, 1) ** 4, 0, .5, (-.5, .4, 0)[k])
    x = (low * a[:, None] * .85 + mid * (b ** 1.6)[:, None] * .62) * pan + hum * .13; return around(x, lambda q: S.hp(q, 32))


@sound("sky_edge_loop", "sky", lufs=-31, prio=130, loop=True, stream=True)
def sky_edge_loop(r, v):
    """Air pressed up over the rim of a slab, right at the feet: it hisses, flutters, and now and then finds a note."""
    n = N(11.0); air = bed(n, r, [(90, -22), (250, -9), (600, -2), (1100, 0), (2200, -5), (4500, -13), (9000, -24), (15000, -38)]); air /= S.rms(air); fl = 1 + .30 * curve(n, r, 130, -1, 1) + .25 * curve(n, r, 44, -1, 1); g = curve(n, r, 9, .35, 1.15); tone = np.zeros(n)
    for f, k in ((512.0, 1.0), (1030.0, .45), (770.0, .5)):
        w = S.svf(S.loop_blend(S.white(n + N(.8), r), n, .8), f * (1 + .07 * curve(n, r, 5, -1, 1)), 22, "bp"); tone += w / S.rms(w) * k * np.clip(curve(n, r, 7, -.6, 1), 0, 1) ** 2
    x = air * (np.clip(fl, .3, 1.8) * g)[:, None] + np.stack([tone * .8, tone], 1) * .16; return around(x, lambda q: S.hp(q, 70))


@sound("sky_fall_loop", "sky", lufs=-19, prio=235, loop=True)
def sky_fall_loop(r, v):
    """Falling: the wind tears at the ears, clothes beat, everything else is gone."""
    n = N(5.0); roar = bed(n, r, [(35, -6), (80, 0), (180, -1), (400, -4), (900, -6), (2000, -8), (4500, -12), (9000, -19), (15000, -30)], .6); roar /= S.rms(roar); t = np.arange(n) / n
    beat = np.zeros(n); at = np.sort(r.uniform(0, 5.0, 62))
    for a in at:                                                                             # a sleeve that flaps: soft slaps, crowded and uneven
        m = N(U(r, .030, .060)); y = S.bp(S.white(m, r), U(r, 180, 420), U(r, 1400, 3200), 1) * S.swell(m, .004, .05); i = int(a * 48000); beat[(i + np.arange(m)) % n] += y / (np.abs(y).max() + 1e-9) * U(r, .3, 1) ** 1.5
    am = 1 + .34 * curve(n, r, 60, -1, 1) + .18 * np.sin(2 * np.pi * 52 * t + 2.0 * np.sin(2 * np.pi * 3 * t)); x = roar * np.clip(am, .25, 1.9)[:, None]; b = np.stack([beat, np.roll(beat, 31)], 1); return around(S.sat(x * .8 + b * 1.1, 1.25), lambda q: S.hp(q, 38))


@sound("sky_gust", "sky", variants=4, lufs=-31, pitch=.05, vary_db=1.5, prio=90, half=True)
def sky_gust(r, v):
    """A gust comes over the deck, takes something loose with it for a moment and goes."""
    L = U(r, 4.2, 6.0); n = N(L); u = np.linspace(0, 1, n); e = np.sin(np.pi * u ** U(r, .7, 1.1)) ** 1.7; c = 260 + 720 * e * (1 + .12 * S.smooth_noise(n, r, 3)); x = S.svf(S.white(n, r), c, 1.1, "bp") + .8 * S.svf(S.white(n, r), c * .42, .9, "bp"); x = x / S.rms(x) * e * (1 + .14 * S.smooth_noise(n, r, 11)); y = x * .5
    if v & 1:                                                                                # a chain against a railing, somewhere
        for t in np.sort(r.uniform(L * .35, L * .72, int(r.integers(4, 9)))):
            f = U(r, 1350, 2100); m = N(.30); S.add(y, S.modal(m, np.array([1, 1.71, 2.63, 4.1]) * f, np.array([.24, .16, .10, .05]), np.array([1, .6, .4, .2])), t, U(r, .02, .06))
    return S.fades(y, .3, .5)


# ------------------------------------------------------------------ what carries the base
@sound("sky_cable", "sky", variants=4, lufs=-31, pitch=.04, vary_db=1.5, prio=95, half=True)
def sky_cable(r, v):
    """Six hundred meters of steel rope under load: it takes up slack, one strand after the other, and the whole length answers."""
    L = U(r, 5.0, 6.5); n = N(L); x = np.zeros(n); f0 = U(r, 41, 52)
    slow = U(r, 5, 8); rate = np.interp(T(n), [0, .8, L * .5, L * .8, L], [slow, slow * 2.4, slow * 3.4, slow * 1.6, slow * .7]) * (1 + .25 * S.smooth_noise(n, r, 4)); ph = np.cumsum(rate) / 48000; tick = np.flatnonzero(np.diff(np.floor(ph)) > 0)
    e = np.sin(np.pi * np.linspace(0, 1, n) ** .8) ** 1.3
    for i in tick:                                                                           # stick and slip
        m = N(.55); q = f0 * np.array([1, 2.02, 3.07, 4.18, 5.35, 7.9]) * U(r, .985, 1.015); y = S.contact(S.modal(m, q, np.array([.50, .42, .33, .25, .18, .10]), np.array([1, .8, .55, .42, .28, .12]) * np.abs(r.normal(1, .3, 6)), r.uniform(0, 6, 6)), U(r, 1.0, 3.0)); S.add(x, y, i / 48000, e[i] * U(r, .5, 1))
    ring = S.modal(n, np.array([233.0, 351.0, 498.0, 702.0]) * U(r, .95, 1.05), np.array([3.2, 2.4, 1.7, 1.1]), np.array([.5, .4, .25, .15])); S.add(x, ring * S.swell(n, .5, 9), L * .30, .16 * np.abs(x).max()); return S.fades(S.conv(np.concatenate([x, np.zeros(N(.6))]), S.hall(18, 2.2, seed="under the base", diffuse=1.4)[:, 0])[:n + N(.6)], .05, .6)


@sound("sky_hull", "sky", variants=5, lufs=-32, pitch=.05, vary_db=1.5, prio=90, half=True)
def sky_hull(r, v):
    """Concrete on steel: a long creak, a knock where two slabs meet."""
    L = U(r, 1.6, 2.8); n = N(L + .8); x = np.zeros(n); t = 0.0; k = U(r, 24, 38); f = U(r, 150, 230)
    while t < L:
        u = t / L; m = N(.13); q = f * (1 + .5 * u) * np.array([1, 1.83, 2.71, 4.4]) * U(r, .98, 1.02); y = S.contact(S.modal(m, q, np.array([.10, .075, .05, .03]), np.array([1, .6, .45, .2])), U(r, .3, .9)); S.add(x, y, t, np.sin(np.pi * min(1, u * 1.05)) ** .8 * U(r, .4, 1)); t += (1 + .6 * r.standard_normal() * .4) / k if r.random() < .93 else U(r, .08, .22)
    if v != 2: S.add(x, thud(r, U(r, 48, 66), .22, .8, .2, 1.0), U(r, .1, L), .9)
    return S.fades(S.conv(x, S.hall(14, 1.8, seed="hull", diffuse=1.5)[:, 0])[:n], .01, .5)


# ------------------------------------------------------------------ burners
def flame(n, r, low=1.0):
    """Gas that burns in a wide throat: rumble with many small claps in it."""
    x = S.shaped(n, r, [(30, -8), (60, 0), (130, -1), (260, -5), (520, -9), (1100, -14), (2400, -21), (6000, -33)], 1).reshape(n); flap = 1 + .38 * S.smooth_noise(n, r, 23) + .22 * S.smooth_noise(n, r, 61); return x / S.rms(x) * np.clip(flap, .15, 2.2) * low


@sound("sky_burner_loop", "sky", lufs=-27, prio=115, loop=True, half=True)
def sky_burner_loop(r, v):
    """The breath of a bell: the flame swells and sinks, once in five seconds."""
    n = N(10.0); x = S.loop_blend(flame(n + N(.8), r), n, .8); t = np.arange(n) / n; e = .62 + .38 * np.sin(2 * np.pi * 2 * t - .6) + .10 * S.loop_noise_curve(n, r, 9); hiss = S.loop_blend(S.bp(S.white(n + N(.8), r), 1500, 5200, 1), n, .8); return S.around(x * np.clip(e, .2, 1.3) + hiss / S.rms(hiss) * .10 * np.clip(e, .2, 1.3) ** 2, lambda q: S.hp(q, 34))


@sound("sky_burner_sink", "sky", variants=2, punch=-17, pitch=.03, prio=185)
def sky_burner_sink(r, v):
    """The gas goes away: the roar loses its breath, a last clap, and the concrete ticks while it cools."""
    n = N(5.2); t = T(n); e = np.interp(t, [0, .5, 2.4, 3.6, 4.2], [1, .95, .45, .10, 0]); x = S.svf(flame(n, r) * e, 180 + 2600 * e ** 1.6, .8, "lp"); x /= np.abs(x).max(); S.add(x, thud(r, 44, .42, .7, .25, 1.0), 3.45, .75)
    for a in np.sort(r.uniform(3.7, 5.0, 6)): S.add(x, S.modal(N(.12), np.array([1, 2.3, 3.9]) * U(r, 700, 1500), np.array([.08, .05, .02]), np.array([1, .5, .2])), a, U(r, .04, .12))
    return S.fades(x, .02, .2)


@sound("sky_burner_rise", "sky", variants=2, punch=-15, pitch=.03, prio=185)
def sky_burner_rise(r, v):
    """Clicks of the igniter, then the flame takes with one soft blow and climbs."""
    n = N(4.2); t = T(n); x = np.zeros(n)
    for k in range(4): S.add(x, crack(r) if False else chip(r, 2600, 6800, .012), .05 + k * .16, .28)
    e = np.interp(t, [0, .72, .80, 1.3, 2.6, 4.2], [0, 0, 1, .55, .75, .5]); y = S.svf(flame(n, r) * e, 160 + 2400 * np.clip(e, 0, 1), .8, "lp"); x += y / np.abs(y).max() * .8; S.add(x, thud(r, 38, .55, .8, .2, 1.1), .72, 1.0); return S.fades(x, .002, 1.1)


# ------------------------------------------------------------------ a long way down
def drop_away(x, r, seconds, far=30.0):
    """Somebody who falls: lower with his speed, duller and quieter with the distance."""
    n = len(x); t = T(n); down = np.minimum(4.9 * t ** 2, 26 * t); speed = np.minimum(9.8 * t, 34); y = S.warp(np.concatenate([x, np.zeros(N(.4))]), 343 / (343 + speed)[np.minimum(np.arange(n + N(.4)), n - 1)])[:n]; y = np.pad(y, (0, n - len(y))); g = 3.0 / (3.0 + down); y = S.svf(y * g, np.clip(11000 / (1 + down / far * 3.2), 700, 11000), .7, "lp"); return y


def cry(r, L, f, size):
    """One breath, as long as it lasts: pressed out at the start, breaking twice on the way."""
    n = N(L); t = T(n); u = t / L; p = f * np.interp(u, [0, .05, .25, .6, 1], [.82, 1.22, 1.30, 1.12, .86]) * (1 + .018 * np.sin(S.TAU * 5.6 * t) * np.minimum(1, u * 3)) * (1 + .025 * S.smooth_noise(n, r, 9)); e = np.minimum(1, t / .035) * np.interp(u, [0, .1, .7, .92, 1], [.7, 1, .85, .5, 0]) * np.clip(1 + .22 * S.smooth_noise(n, r, 13), .3, 1.5)
    return S.norm(V.speak(r, n, p, e, [(0, "@"), (.12, "a"), (L * .55, "A"), (L, "o")], size, .22, .95, .16, .030))


@sound("fall_yell", "sky", variants=5, punch=-15.5, pitch=.05, vary_db=.8, prio=190)
def fall_yell(r, v):
    """A man goes over the edge. The cry gets smaller for a long time."""
    L = U(r, 2.3, 3.1); x = cry(r, L, U(r, 185, 250), U(r, .94, 1.06)); y = np.zeros(N(L + .5)); S.add(y, x, .02, 1); return S.fades(S.trim(close_room(drop_away(y, r, L), .10), -52), 0, .25)


@sound("fall_robot", "sky", variants=3, punch=-17, pitch=.04, vary_db=.8, prio=185)
def fall_robot(r, v):
    """A machine goes over the edge: motors race without a floor, an alarm runs down."""
    L = 2.4; n = N(L); t = T(n); m = motor(r, 95 + 210 * np.minimum(1, t / .35) * (1 + .05 * S.smooth_noise(n, r, 8)), None, 13.0, 1.0); m = m / np.abs(m).max(); beep = np.zeros(n)
    for k in range(9): a = .25 + k * .22; q = N(.10); S.add(beep, S.fades(S.square(np.full(q, 1480 - 60 * k)), .004, .02), a, .30 * (1 - k * .06))
    return S.fades(S.trim(drop_away(m * .8 + S.lp(beep, 5200, 1), r, L), -50), .01, .2)


# ------------------------------------------------------------------ the Fetcher: a parcel box on four legs with a gripper
def note(r, f, L, g=1.0):
    """A small speaker in a plastic box."""
    n = N(L); t = T(n); y = S.tone(np.full(n, f)) + .34 * S.tone(np.full(n, 2.01 * f)) + .20 * S.tone(np.full(n, 3.0 * f)); y = S.fades(y, .004, .012); y = S.peq(S.hp(y, 420, 2), 1900, 5, 1.2); return S.sat(y * g, 1.7)


@sound("fetcher_beep", "sky", variants=3, punch=-15.5, pitch=.0, vary_db=.4, prio=195)
def fetcher_beep(r, v):
    """Two beeps, the second one higher: now it leaps."""
    x = np.zeros(N(.42)); f = (1046.5, 1108.7, 987.8)[v]; S.add(x, note(r, f, .085), .0, .9); S.add(x, note(r, f * 1.498, .125), .135, 1.0); return S.trim(close_room(x, .16), -50)


@sound("fetcher_call", "sky", variants=5, punch=-17, pitch=.03, vary_db=.8, prio=160)
def fetcher_call(r, v):
    """It has an address: a cheerful little tune with a scanner's chirp. The same shop chime that greets customers, only too fast."""
    x = np.zeros(N(.75)); tune = ((0, 4, 7), (7, 4, 0), (0, 7, 12), (12, 7, 4), (0, 0, 7))[v]
    for k, h in enumerate(tune): S.add(x, note(r, 783.99 * 2 ** (h / 12), .070 if k < 2 else .12), k * .088, .85)
    c = N(.09); S.add(x, S.fades(S.tone(np.linspace(2600, 4100, c)), .004, .02), .34, .22); return S.trim(close_room(x, .18), -50)


@sound("fetcher_whirr", "sky", variants=5, punch=-22, pitch=.06, vary_db=1.0, prio=130)
def fetcher_whirr(r, v):
    """Belts and small motors in a box of cardboard, busy."""
    L = U(r, .8, 1.3); n = N(L); t = T(n); f = U(r, 150, 210) * (1 + .22 * np.sin(S.TAU * U(r, 1.2, 2.2) * t) + .05 * S.smooth_noise(n, r, 9)); m = motor(r, f, None, 11.0, .8); m = m / np.abs(m).max() * np.sin(np.pi * np.linspace(0, 1, n) ** .8) ** .7; rattle = np.zeros(n)
    for a in np.sort(r.uniform(.05, L - .1, 11)): S.add(rattle, S.bp(S.white(N(.018), r), 500, 2600, 1) * S.fall(N(.018), .012), a, U(r, .2, .7))
    return S.trim(close_room(S.peq(m, 420, 5, 1.0) * .8 + rattle * .5, .12), -48)


@sound("fetcher_step", "sky", variants=7, punch=-28, pitch=.07, vary_db=1.5, prio=100)
def fetcher_step(r, v):
    """Rubber feet and a light frame."""
    n = N(.17); x = np.zeros(n); t = .002
    for k in range(int(r.integers(2, 4))): S.add(x, thud(r, U(r, 210, 290), .022, .45, .10, 1.2), t, U(r, .35, .6)); S.add(x, S.modal(N(.05), np.array([1, 1.62, 2.74]) * U(r, 820, 1250), np.array([.035, .024, .012]), np.array([1, .6, .3])), t + .002, U(r, .10, .22)); t += U(r, .032, .060)
    return S.trim(close_room(S.hp(x, 90), .16), -50)


@sound("fetcher_bite", "sky", variants=4, punch=-14, pitch=.05, vary_db=.6, prio=185)
def fetcher_bite(r, v):
    """The gripper closes and does not want to let go."""
    n = N(.90); x = np.zeros(n); S.add(x, clack(r, .9, .8, 1.0, .5, .10, 1.0), .03, 1.0); S.add(x, thud(r, 140, .06, .6, .12, 1.0), .035, .8); m = N(.62); q = motor(r, np.linspace(330, 150, m) * (1 + .10 * np.sin(S.TAU * 8.5 * T(m))), None, 9.0, 1.0); q = q / np.abs(q).max() * np.interp(np.linspace(0, 1, m), [0, .1, .8, 1], [0, 1, .8, 0]); S.add(x, q, .08, .75)
    for a in (.22, .34, .46): S.add(x, S.bp(S.white(N(.05), r), 700, 5200, 1) * S.fall(N(.05), .035), a, .35)
    return S.trim(close_room(S.sat(S.hp(x, 60), 1.4), .12))


@sound("fetcher_hurt", "sky", variants=4, punch=-18.5, pitch=.05, vary_db=.8, prio=145)
def fetcher_hurt(r, v):
    """Hit, but still running: the speaker squawks, the box rattles."""
    n = N(.42); x = np.zeros(n); k = N(U(r, .13, .19)); f = np.interp(np.linspace(0, 1, k), [0, .3, 1], [U(r, 1250, 1500), U(r, 1900, 2300), U(r, 820, 1000)]); y = S.tone(f) + .5 * S.tone(2.02 * f) + .25 * S.tone(3.1 * f); y = S.sat(y * (1 + .5 * np.sign(np.sin(S.TAU * U(r, 55, 80) * T(k)))), 1.6); S.add(x, S.fades(S.hp(y, 420, 2), .003, .03), .012, .55)
    m = N(.05); S.add(x, S.bp(S.white(m, r), 300, 3600, 1) * S.fall(m, .035), 0, .8); [S.add(x, chip(r, 1500, 5200, .010), U(r, .02, .14), U(r, .15, .4)) for _ in range(4)]; return S.trim(close_room(x, .16), -50)


@sound("fetcher_end", "sky", variants=5, punch=-16, pitch=.05, vary_db=.8, prio=165)
def fetcher_end(r, v):
    """Hit: the box bursts, the little speaker runs down."""
    n = N(1.05); x = np.zeros(n); m = N(.09); S.add(x, S.bp(S.white(m, r), 260, 4200, 1) * S.fall(m, .06), 0, 1.0); S.add(x, thud(r, 120, .07, .7, .14, 1.0), .0, .8); [S.add(x, chip(r, 1500, 6000, .012), U(r, .01, .16), U(r, .2, .6)) for _ in range(7)]
    k = N(.55); f = U(r, 900, 1150) * np.exp(-np.linspace(0, U(r, 1.3, 1.9), k)); y = S.tone(f) + .4 * S.tone(2 * f); S.add(x, S.fades(S.sat(y * (1 + .4 * np.sign(np.sin(S.TAU * 23 * T(k)))), 1.5), .01, .10), .10, .38); return S.trim(close_room(x, .16), -50)

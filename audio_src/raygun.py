"""The ray gun "Everything Must Go": a checkout's laser, far too strong. No bang: the tube strikes, the light burns a line through the air, the mirror wheel sings. And for everybody who falls to it the one sound that every shopper knows."""
import numpy as np
import synth as S
from synth import N, T
from recipes import register
from guns import clack, seq, slide, near_ir


def ray_fire(r, v):
    """Six of these a second have to melt into one burning line: a hard, bright start, a rough buzzing middle on a steady note, no long end of its own."""
    n = N(.46); t = T(n); k = 1 + .010 * r.standard_normal(); base = 196.0 * k                                                         # the same note every time: together they are one tone
    drop = base * (1 + 9.0 * np.exp(-t / .011) + 1.4 * np.exp(-t / .050)); body = np.tanh(2.6 * (S.saw(drop) * .6 + S.saw(drop * 1.498) * .35 + S.tone(drop * .5) * .6)); body = S.svf(body, 1100 + 8200 * np.exp(-t / .045), 1.6, "lp") * (S.fall(n, .24) * .9 + S.fall(n, .55) * .18)
    fizz = S.svf(S.white(n, r), 5200 + 4200 * np.exp(-t / .03), 1.4, "bp") * (.35 + .65 * (np.sin(S.TAU * 98 * k * t) > 0)) * S.fall(n, .19); arc = S.hp(S.white(n, r), 2600, 1) * (S.smooth_noise(n, r, 1100) > .62) * S.fall(n, .12)
    thump = S.tone(58 + 150 * np.exp(-t / .018)) * S.fall(n, .17) * np.minimum(1, t / .0008); wheel = S.modal(n, np.array([1318, 1976, 2637, 3951]) * k, [.30, .24, .20, .14], [.55, .5, .35, .2]) * (1 + .5 * np.sin(S.TAU * 49 * t)); snap = S.blast(n, .28, .0002)
    x = body * .85 + fizz * .30 + arc * .22 + thump * 1.0 + wheel * .10 + snap * .55; y = S.conv(x, near_ir(r, 8, .05, .06, 9500))[:n]
    y = S.match(S.hp(y, 38), [(40, -12), (63, -4), (100, -1), (160, -1.5), (250, -2), (400, -2), (630, -3), (1000, -3.5), (1600, -3.5), (2500, -4), (4000, -6), (6300, -9), (10000, -13), (16000, -22)], 8); y = S.sat(y / np.abs(y).max(), 2.0); y = S.compress(y, -13, 2.6, .002, .05); return S.fades(S.norm(y, .95), 0, .16)


def ray_tail(r, v):
    d = ray_fire(r, v).mean(1)[:N(.3)]; y = S.conv(d, S.hall(1.5, 2.2, seed=f"ray{v}"))[:N(1.8)]; y = S.hp(y, 90); n = len(y); y = S.mul(y, np.minimum(1, T(n) / .02) * np.cos(np.pi / 2 * np.clip((T(n) - .8) / 1.0, 0, 1)) ** 2); return S.norm(S.lp(y, 5200, 1), .9)


def ray_far(r, v): return S.norm(S.lp(ray_tail(r, v).mean(1)[:N(1.1)] + np.pad(S.lp(ray_fire(r, v).mean(1), 1700, 1), (0, N(1.1)))[:N(1.1)] * .6, 2600, 1), .9)


def ray_dry(r, v):
    n = N(.30); u = np.linspace(0, 1, n); no = S.square(np.where(u < .42, 392.0, 294.0)) * ((u < .36) | ((u > .46) & (u < .92))) * .5; return seq(r, .42, [(0, clack(r, .8, .5, 1.1, .3, .10, .4), .8), (.045, S.lp(no, 2600, 1), .42)])                    # the till says no


def ray_out(r, v):
    n = N(.6); w = S.saw(np.geomspace(620, 90, n)) * S.fall(n, .62) * .35 + S.tone(np.geomspace(2600, 300, n)) * S.fall(n, .4) * .25; return seq(r, .8, [(0, clack(r, .9, .6, 1.0, .5, .12, .6), .85), (.02, S.lp(w, 3000, 1), .30), (.06, slide(r, .17, 600, 4200, "out", 55), .5), (.24, clack(r, 1.3, .3, .8, 1.0, .18, .8), .6)])


def ray_in(r, v):
    n = N(.75); u = np.linspace(0, 1, n); f = 98 * 2 ** (2.0 * u ** .8); w = (S.saw(f) * .4 + S.tone(f * 2) * .3 + S.tone(f * 6.02) * .10 * u) * u ** .5 * (1 - u ** 20); return seq(r, 1.05, [(0, slide(r, .07, 500, 4000, "in", 60), .45), (.055, clack(r, 1.5, .35, .85, 1.3, .2, .9), 1.0), (.09, clack(r, .6, .6, 1.1, .3, .1, .7), .45), (.12, S.lp(w, 3400, 1), .32)])


def _beep(hz, sec):
    """A piezo in a plastic box: nearly a square wave, narrow, on and off in a thousandth of a second."""
    n = N(sec + .05); t = T(n); on = np.clip(t / .0012, 0, 1) * np.clip((sec - t) / .0018, 0, 1); x = S.square(np.full(n, float(hz))) * .6 + S.tone(np.full(n, float(hz))) * .5; return S.svf(S.lp(x, 9000, 1), hz * 1.1, .8, "bp") * on


def ray_bolt(r, v): return seq(r, .5, [(0, clack(r, 1.1, .5, .9, .8, .16, .7), .9), (.09, _beep(1568, .05), .22), (.17, _beep(2093, .09), .25)])
def ray_beep(r, v): return S.conv(np.pad(_beep(2489, .105), (0, N(.12))), S.small_room(.12, .10, 7000, "till"))[:N(.26)]


register("raygun_fire", ray_fire, "raygun", variants=4, punch=-12.2, pitch=.006, vary_db=.3, prio=190)
register("raygun_fire_sup", ray_fire, "raygun", variants=1, punch=-12.2, pitch=.006, prio=190)
register("raygun_tail", ray_tail, "raygun", variants=2, punch=-27.0, prio=120, half=True)
register("raygun_far", ray_far, "raygun", variants=2, punch=-13.0, prio=150, half=True)
register("raygun_dry", ray_dry, "raygun", variants=2, punch=-28, pitch=.01, pcm=True, prio=150)
register("raygun_mag_out", ray_out, "raygun", variants=2, punch=-26, pitch=.02, vary_db=.5, prio=150)
register("raygun_mag_in", ray_in, "raygun", variants=2, punch=-24.5, pitch=.02, vary_db=.5, prio=150)
register("raygun_bolt", ray_bolt, "raygun", variants=2, punch=-24, pitch=.0, vary_db=.3, prio=150)
register("ray_beep", ray_beep, "raygun", variants=1, punch=-21.5, pitch=0, prio=200)

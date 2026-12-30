"""The heat view of the holographic sight: a small sensor wakes up, runs dry, is ready again. Soft: they play right at the ear, often in the middle of a fight."""
import numpy as np
import synth as S
from synth import N, T
from recipes import register
from guns import clack, seq


def heat_on(r, v):
    n = N(.30); u = np.linspace(0, 1, n); f = 420 * 2 ** (1.35 * u ** .55); hum = (S.tone(f) * .6 + S.tone(f * 2.01) * .22) * u ** .5 * (1 - u) ** 1.2; air = S.svf(S.white(n, r), 2600 + 3800 * u, 1.6, "bp") * u ** .7 * (1 - u) ** 1.6
    return seq(r, .42, [(0, clack(r, .35, .8, 1.3, .15, .05), .35), (.012, hum, .55), (.012, air, .28)])


def heat_empty(r, v):
    n = N(.34); u = np.linspace(0, 1, n); f = 760 * 2 ** (-1.7 * u ** .8); return seq(r, .46, [(0, S.lp((S.tone(f) * .6 + S.square(f * .5) * .12) * (1 - u) ** 1.1 * np.minimum(1, u * 60), 3000, 1), .6), (.22, clack(r, .3, .8, 1.2, .15, .05), .3)])


def heat_ready(r, v):
    n = N(.09); t = T(n); blip = S.tone(np.full(n, 1174.0)) * S.fall(n, .09) * np.minimum(1, t / .002); return seq(r, .26, [(0, blip, .5), (.075, S.tone(np.full(n, 1568.0)) * S.fall(n, .10) * np.minimum(1, t / .002), .5)])


register("heat_on", heat_on, "sight", variants=1, punch=-27, prio=170)
register("heat_empty", heat_empty, "sight", variants=1, punch=-26, prio=170)
register("heat_ready", heat_ready, "sight", variants=1, punch=-29, prio=150)

"""Ways into the store: the steel fire door that somebody throws open, its alarm bell, gliding glass doors, the roll-up doors of the workshop. And the parked car that takes offence."""
import numpy as np
from recipes import sound
import synth as S
from synth import N, T, db
from guns import clack
from foley import thud
from guns import close_room
from impacts import crack
from creatures import steady

U = lambda r, a, b: r.uniform(a, b)


def leaf(r, n, f0=46, ring=.55, hard=1.0):
    """Hollow steel door, one meter by two and a quarter, struck once: a boom with a tinny skin."""
    f = S.plate(f0, 2.2, 34) * (1 + .015 * r.standard_normal(34)); t60 = ring * (f / f[0]) ** -.42 * r.uniform(.6, 1.3, 34); a = r.uniform(.3, 1, 34) * db(-1.6 * np.log2(f / f[0]))
    return S.norm(S.contact(S.modal(n, f, t60, a, r.uniform(0, 6, 34)), .9 / hard))


def bar_clatter(r, n):
    """The push bar goes in, two latch bolts jump out of their holes, everything rattles in its housing."""
    x = np.zeros(n); S.add(x, clack(r, 1.8, .9, .9, 1.2, .3), 0, 1.0); S.add(x, clack(r, 1.2, .8, 1.1, .8, .2), U(r, .010, .018), .7); t = .04
    for _ in range(int(r.integers(4, 7))):
        S.add(x, clack(r, U(r, .7, 1.5), 1.1, U(r, .7, 1.1), .6, .2), t, U(r, .12, .38)); t += U(r, .02, .06)
    return x


@sound("door_bang", "doors", variants=4, punch=-10.5, pitch=.03, vary_db=.6, prio=205)
def door_bang(r, v):
    """A boot against the bar, a quarter second of swing, then the leaf meets the wall."""
    n = N(1.9); x = np.zeros(n); at = U(r, .20, .26)
    S.add(x, thud(r, U(r, 72, 88), .11, .8, .4, 1.0), 0, .95); S.add(x, leaf(r, N(1.0), U(r, 50, 56), .35, 1.4), 0, .55); S.add(x, bar_clatter(r, N(.5)), .002, .60)
    f = U(r, 520, 760); m = N(at); u = np.linspace(0, 1, m); S.add(x, S.svf(S.saw(np.full(m, f) * (1 + .25 * u) * (1 + .03 * S.smooth_noise(m, r, 60))), 2300, 5, "bp") * np.sin(np.pi * u) ** 2, .01, .05)      # a dry hinge
    S.add(x, thud(r, U(r, 54, 64), .20, .7, .6, 1.0), at, 1.35); S.add(x, leaf(r, N(1.5), U(r, 44, 50), .75, 1.0), at, 1.0); S.add(x, crack(N(.07), r, .25, 900, .014), at, .85); S.add(x, bar_clatter(r, N(.6)), at + .004, .55)
    t = at + U(r, .13, .19); g = .42
    for _ in range(3):                                                                                      # it bounces off the stop
        S.add(x, leaf(r, N(.7), U(r, 46, 54), .4), t, g); S.add(x, thud(r, U(r, 70, 90), .07, .6, .25, .8), t, g * .7); t += U(r, .10, .16); g *= .45
    y = S.sat(S.hp(x, 34) / np.abs(x).max(), 2.0); y = S.match(y, [(40, -5), (63, -1), (100, 0), (160, -1), (250, -3), (400, -4), (630, -5), (1000, -6), (1600, -7), (2500, -9), (4000, -12), (6300, -16), (10000, -22), (16000, -32)], 8); return S.trim(close_room(y, .22), -52)


@sound("door_close", "doors", variants=3, punch=-23, pitch=.04, vary_db=1.0, prio=110)
def door_close(r, v):
    """The closer pulls the leaf home: a breath of air, a thump, the latch."""
    n = N(1.2); x = np.zeros(n); m = N(.34); S.add(x, S.svf(S.white(m, r), np.linspace(300, 900, m), .8, "bp") * np.linspace(0, 1, m) ** 2, 0, .16); at = .34; S.add(x, thud(r, U(r, 74, 88), .10, .4, .35, .8), at, 1.0); S.add(x, leaf(r, N(.8), U(r, 50, 56), .30, .6), at, .60); S.add(x, clack(r, 1.6, .7, .7, 1.2, .25), at + U(r, .012, .022), .55); S.add(x, clack(r, .9, .8, .9, .7, .2), at + U(r, .05, .08), .28)
    return S.trim(close_room(S.sat(S.hp(x, 42), 1.3), .16), -52)


@sound("door_slide", "doors", variants=3, punch=-27, pitch=.03, vary_db=.8, prio=85)
def door_slide(r, v):
    """Automatic glass doors: a belt motor winds up, rollers run in their rail, rubber edges meet."""
    n = N(1.55); t = T(n); go = np.interp(t, [0, .10, .28, .82, 1.02, 1.55], [0, .25, 1, 1, 0, 0]); f = 62 + 118 * go; hum = sum(np.sin(S.TAU * np.cumsum(f * h) / 48000 + h) * a for h, a in ((1, .55), (2, 1.0), (3, .35), (4, .45), (6, .22), (9, .14), (13, .10))) * go * .13 * (1 + .35 * S.smooth_noise(n, r, 22))
    roll = S.svf(S.white(n, r), 500 + 900 * go, .7, "bp") * go * (1 + .35 * S.smooth_noise(n, r, 40)) * .50; glass = np.zeros(n)
    for _ in range(26):
        S.add(glass, S.modal(N(.08), np.array([310, 690, 1180, 1900, 2850]) * U(r, .93, 1.07), [.05, .04, .03, .02, .015], [1, .8, .5, .35, .2]), U(r, .08, .95), U(r, .02, .12))
    x = hum + roll + glass * go; S.add(x, clack(r, .8, .5, .5, 1.0, .15, .5), .015, .35); S.add(x, thud(r, U(r, 100, 125), .07, .4, .25, .8), 1.0, .85); S.add(x, S.modal(N(.3), np.array([205, 455, 830, 1500]), [.14, .10, .06, .04], [1, .6, .4, .2]), 1.0, .22); return S.trim(close_room(S.hp(x, 48), .15), -52)


@sound("door_bell_loop", "doors", lufs=-22.5, prio=185, loop=True)
def door_bell_loop(r, v):
    """Exit alarm: a little motor swings a clapper against a steel gong, thirteen times a second."""
    L = 2.0; n = N(L); m = n + N(1.4); x = np.zeros(m); f = np.array([842.0, 851.0, 1998, 2017, 3480, 3507, 5210, 5260, 7120, 9150]); t60 = np.array([1.25, 1.15, .80, .75, .48, .45, .28, .26, .16, .10]); a = np.array([.50, .30, 1.0, .65, .80, .50, .42, .30, .20, .10])
    ph = r.uniform(0, 6, 10)
    for k in range(26):
        g = (1.0 if k % 2 else .86) * U(r, .88, 1.06); at = k / 13 + U(r, -.0016, .0016) + .004; S.add(x, S.contact(S.modal(N(1.3), f, t60, a * r.uniform(.8, 1.15, 10), ph + r.uniform(-.7, .7, 10)), .05), at, g * .30); S.add(x, clack(r, .8, .5, 1.1, .7, .08), at, .16)
    y = S.fold(x, n); t = T(n); y = y + sum(np.sin(S.TAU * steady(L, 104.0) * h * t) * q for h, q in ((1, .02), (2, .03), (4, .012))); return S.around(S.sat(y / np.abs(y).max(), 1.5), lambda q: S.lp(S.hp(q, 120), 11000, 1))


@sound("bay_rattle", "doors", variants=4, punch=-15.5, pitch=.05, vary_db=1.0, prio=160)
def bay_rattle(r, v):
    """Somebody ducks under the roll-up door and catches it with a shoulder: forty slats talk, the chain swings."""
    n = N(1.8); x = np.zeros(n); S.add(x, thud(r, U(r, 62, 78), .13, .6, .35, 1.0), 0, .8); t = 0.0; g = 1.0
    while t < 1.05:
        f = S.plate(U(r, 118, 230), 6.0, 16) * (1 + .03 * r.standard_normal(16)); S.add(x, S.contact(S.modal(N(.35), f, .16 * (f / f[0]) ** -.35 * r.uniform(.6, 1.4, 16), r.uniform(.2, 1, 16) * db(-.7 * np.arange(16)), r.uniform(0, 6, 16)), .22), t, g * U(r, .25, 1)); t += r.exponential(.020 + .035 * t) + .004; g = np.exp(-t / .34)
    c = U(r, .25, .45)
    for _ in range(12):                                                                                     # chain
        S.add(x, clack(r, .55, 1.3, 1.1, .3, .12), c, U(r, .03, .11)); c += U(r, .02, .11)
    y = S.sat(S.hp(x, 40) / np.abs(x).max(), 1.8); y = S.match(y, [(50, -8), (80, -3), (130, -1), (220, 0), (400, 0), (800, -1), (1600, -3), (3200, -6), (6300, -12), (12000, -22)], 8); return S.trim(close_room(y, .26), -52)


@sound("car_alarm_loop", "doors", lufs=-20.5, prio=180, loop=True)
def car_alarm_loop(r, v):
    """Two disc horns and a relay, four honks to a loop."""
    beat = .66; n = N(4 * beat); m = n + N(.4); x = np.zeros(m)
    for k in range(4):
        w = N(.375); t = T(w); e = np.minimum(1, t / .012) * np.minimum(1, (.375 - t) / .022); y = np.zeros(w); bend = 1 - .035 * np.exp(-t / .018)
        for f, g in ((409.0, 1.0), (503.0, .9)):
            y += np.tanh(2.2 * S.saw(f * bend * (1 + .0012 * S.smooth_noise(w, r, 25)))) * g
        S.add(x, y * e, k * beat + .010, 1.0); S.add(x, clack(r, .6, .4, .9, .6, .06), k * beat, .5); S.add(x, clack(r, .6, .4, .8, .5, .06), k * beat + .380, .3)
    y = S.fold(x, n); return S.around(y, lambda q: S.match(S.lp(S.hp(q, 220), 7500, 2), [(250, -26), (400, -4), (500, -4), (800, -6), (1250, -3), (2000, 0), (2500, 0), (3150, -1), (4000, -5), (6300, -14), (10000, -30)], 9))

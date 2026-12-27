"""The attack helicopter with its two miniguns, and the scanner of a specialist.
The helicopter is heavier than the one that brings paratroopers (machines.py): four blades, every second one hits harder, so the ear counts nine slow beats a second instead of twelve, over two
turbines that beat against each other. The guns fire twenty rounds a second each; forty a second are one sound, never forty voices. Everything here has to be understood from below, through a roof."""
import numpy as np
from recipes import sound
import synth as S
from synth import N, T, db
from guns import clack, near_ir, spring
from impacts import boom, crack, chip, tinkle, zap
from creatures import steady
from foley import thud
from launchers import sheet_fall

U = lambda r, a, b: r.uniform(a, b)
BLADE_HZ, HELI_S = 18.0, 6.0                                                                                # both loops are equally long and in step, so the game can cross-fade them


def twice(x):
    return np.concatenate([x, x])


def blades(r, n, make, strong=(1.0, .30, .90, .24), jitter=.0011, ripple=.08):
    """Four blades, one after the other around the loop: heavy, light, heavy, light."""
    x = np.zeros(n + N(.6)); level = 1 + .15 * S.loop_noise_curve(n, r, 5)
    for k in range(int(round(BLADE_HZ * n / S.SR))):
        at = k / BLADE_HZ; S.add(x, make(k), at + .002 + abs(jitter * r.standard_normal()), strong[k % 4] * (1 + ripple * r.standard_normal()) * max(.45, level[min(n - 1, N(at))]))
    return S.fold(x, n)


@sound("gunheli_loop", "vehicles", lufs=-12.6, prio=218, loop=True)
def gunheli_loop(r, v):
    """Over the roof, looking for you: blades that push the air down in lumps, a growling gearbox, two turbines out of tune."""
    n = N(HELI_S); t = T(n)

    def slap(k):
        m = N(.12); u = T(m); g = lambda at, w: -(u - at) / w * np.exp(.5 - .5 * ((u - at) / w) ** 2); snap = S.svf(S.white(m, r), 1500, .8, "lp") * np.exp(-((u - .016) / .0044) ** 2); rush = S.svf(S.white(m, r), 235, .8, "bp") * np.exp(-((u - .026) / .0135) ** 2); return g(.017, .0026) * 1.15 + g(.024, .0046) * .85 + g(.041, .0036) * -.40 + snap * .80 + rush * 2.0
    x = blades(r, n, slap); gate = blades(r, n, lambda k: np.exp(-((T(N(.12)) - .024) / .0155) ** 2), jitter=0); wash = S.loop_blend(S.shaped(n + N(.5), r, [(45, -6), (120, 0), (500, -3), (1800, -10), (7000, -21), (16000, -35)]), n, .5); x += wash * (.13 + 1.15 * gate) * .36
    w = S.loop_noise_curve(n, r, 9) * .0016; w -= w.mean(); jet = np.zeros(n)
    for hz, a in ((415, .046), (421.5, .043), (830, .026), (843, .024), (1245, .014), (2610, .020), (2652, .017), (5230, .010), (7840, .005)):
        jet += np.sin(S.TAU * np.cumsum(steady(HELI_S, hz) * (1 + w)) / S.SR + U(r, 0, 6)) * a
    f = steady(HELI_S, 94.5) * (1 + w * 2); ph = S.TAU * np.cumsum(f) / S.SR; growl = sum(np.sin(h * ph + h * 1.3) * h ** -.62 for h in range(1, 14)); growl = S.around(np.tanh(growl * .9), lambda q: S.lp(q, 1300, 1)) * (.22 + 1.0 * gate)
    hiss = S.loop_blend(S.bp(S.white(n + N(.5), r), 2600, 9000, 1), n, .5) * .024 * (.6 + 1.3 * gate); x = x + jet * (.85 + .5 * gate) + growl * .125 + hiss; x = S.sat(twice(x) / np.abs(x).max(), 1.55)[n:]; return S.hp(twice(x), 27)[n:]


@sound("gunheli_far_loop", "vehicles", lufs=-19, prio=208, loop=True, half=True)
def gunheli_far_loop(r, v):
    """Beyond the houses: slow, heavy, with an edge the other helicopter does not have."""
    n = N(HELI_S)

    def thump(k):
        m = N(.34); u = T(m); y = np.zeros(m)
        for d, g in ((.014, 1.0), (.037, -.50), (.070, .42), (.112, -.24), (.175, .17)):
            w = .0031 + .012 * d; y += -(u - d - .02) / w * np.exp(.5 - .5 * ((u - d - .02) / w) ** 2) * g
        whop = S.svf(S.white(m, r), 185, 1.0, "bp") * np.exp(-((u - .038) / .017) ** 2); return y + whop / np.abs(whop).max() * 1.05
    x = blades(r, n, thump, (1.0, .16, .90, .12), .002, .10); x *= np.clip(1 + .30 * S.loop_noise_curve(n, r, 4), .45, 1.7); rum = S.loop_blend(S.shaped(n + N(.5), r, [(28, -8), (60, 0), (180, -4), (500, -16), (1400, -38)]), n, .5); t = T(n); hum = np.sin(S.TAU * steady(HELI_S, 415) * t) * .022 + np.sin(S.TAU * steady(HELI_S, 421.5) * t + 1) * .020; x = x + rum * .13 + hum; return S.hp(S.lp(twice(x), 560, 1), 34)[n:]


# ------------------------------------------------------------------ the two miniguns: whine, roar, silence
WHINE = 1290.0                                                                                              # where the motors arrive after .8 s, and what sings through the roar


def whine(f, r):
    """Electric motors turning six barrels: a hard, singing tone with the gearbox on top, chopped by the barrels."""
    n = len(f); ph = S.TAU * np.cumsum(f) / S.SR; x = np.tanh(1.5 * (np.sin(ph) + .55 * np.sin(2 * ph + .7) + .34 * np.sin(3.01 * ph) + .20 * np.sin(4.02 * ph + 2))) * .62; x += np.sin(ph * 1.0065 + 1) * .30; air = S.svf(S.white(n, r), np.clip(f * 2.3, 200, 9000), 4.5, "bp") * .55; return (x + air) * (1 + .30 * np.sin(ph / 9)) * (1 + .10 * np.sin(ph / 54))


@sound("gunheli_spin", "vehicles", punch=-14.5, pitch=.008, prio=226)
def gunheli_spin(r, v):
    """Eight tenths of a second to get away. Starts with a jolt, climbs without a break, and stays up there until the roar takes over."""
    n = N(1.20); t = T(n); u = np.minimum(1, t / .80); f = 88 + (WHINE - 88) * u ** 1.45 * (1 + .010 * (1 - u) * S.smooth_noise(n, r, 9)); x = whine(f, r) * np.minimum(1, t / .025) * (.22 + .78 * u ** .8); S.add(x, clack(r, 2.4, .7, .8, 1.2, .25), 0, .75); S.add(x, thud(r, 82, .09, .7, .2, .5), 0, .5)
    growl = S.svf(S.saw(np.maximum(20, f / 6)), 900, .8, "lp") * .34 * np.minimum(1, t / .02); x = x + growl; x *= np.cos(np.pi / 2 * np.clip((t - .86) / .34, 0, 1)) ** 1.5; y = S.conv(x, near_ir(r, 9, .07, .10, 9000)).mean(1)[:n] * .35 + x; return S.fades(S.sat(S.hp(y / np.abs(y).max(), 70), 1.6), .002, .06)


def round_(r, k):
    """One of the forty. The left gun sits a little lower than the right one."""
    n = N(.15); t = T(n); low = .94 if k % 2 else 1.05; ms = .50 / low * U(r, .92, 1.08); edge = S.blast(n, ms, .0003) - .42 * S.blast(n, ms * 1.8, .0003 + ms * .0031); jet = S.shaped(n, r, [(60, -12), (260, -4), (800 * low, 0), (2400, -2.5), (6500, -8), (16000, -22)]) * S.fall(n, .046, .0003) * np.minimum(1, t / .0004); body = np.zeros(n)
    for hz, a, t60 in ((132, .9, .060), (310, .85, .050), (860, .9, .036), (2100, .7, .024)):
        z = S.svf(S.white(n, r) * S.fall(n, t60), hz * low * U(r, .96, 1.04), 1.2, "bp"); body += z / (np.abs(z).max() + 1e-9) * a
    th = S.tone((58 + 120 * np.exp(-t / .011)) * low) * S.fall(n, .050) * np.minimum(1, t / .0009); return (edge * 1.55 + jet * .55 + body * .75 + th * .85) * U(r, .88, 1.08)


ROAR = [(31, -12), (50, -3), (80, 0), (125, -1), (200, -2), (315, -2.5), (500, -2.5), (800, -2), (1250, -2.5), (2000, -4), (3150, -6), (5000, -9), (8000, -14), (12500, -21)]


def burst(r, n, count):
    x = np.zeros(n + N(.5)); [S.add(x, round_(r, k), k / 40.0 + abs(.0009 * r.standard_normal())) for k in range(count)]; return x


@sound("gunheli_roar_loop", "vehicles", lufs=-9.4, prio=228, loop=True)
def gunheli_roar_loop(r, v):
    """Forty rounds a second. Cloth tearing, as large as a house."""
    n = N(2.0); x = S.fold(burst(r, n, 80), n); y = S.conv(twice(x), near_ir(r, 14, .08, .12, 8000)).mean(1)[n:2 * n]; far = S.conv(twice(x), S.hall(9, 2.2, seed="roar"))[:, :].mean(1)[n:2 * n]; y = y / np.abs(y).max() + far / np.abs(far).max() * .15; y = S.match(twice(y), ROAR, 9)[n:]; y = S.sat(twice(y) / np.abs(y).max(), 2.6, .03)[n:]; y = S.compress(twice(y), -12, 2.0, .006, .10)[n:]
    ph = steady(2.0, WHINE); y = y / np.abs(y).max() + whine(np.full(3 * n, ph), r)[n:2 * n] * .050; return S.hp(twice(y), 30)[n:]


@sound("gunheli_stop", "vehicles", punch=-15.5, pitch=.01, prio=214)
def gunheli_stop(r, v):
    """The last rounds roll away between the walls, the barrels run down."""
    n = N(2.3); t = T(n); d = burst(r, N(.30), 11); h = S.conv(d, S.hall(12, 2.4, (2.6, 2.5, 2.2, 1.8, 1.2, .7, .4, .25), direct=0.0, seed="stop")).mean(1)[:n]; h = np.pad(h, (0, max(0, n - len(h)))); k = N(.24); h = np.concatenate([h[k:], np.zeros(k)]); h = S.compress(S.lp(h / np.abs(h).max(), 3600, 1), -16, 2.2, .004, .1); f = 60 + (WHINE - 60) * np.exp(-t / .72); w = whine(f, r) * np.exp(-t / .62) * np.clip(f / 260, 0, 1)
    ticks = np.zeros(n); at = 1.25
    for j in range(7):
        S.add(ticks, clack(r, 1.2, .5, .9, .6, .10), at, .16 * .86 ** j); at += .075 + .022 * j
    x = h / np.abs(h).max() * .95 * np.exp(-t / .75) + w * .42 + ticks; return S.fades(S.hp(x, 60), .010, .4)


# ------------------------------------------------------------------ hitting it
@sound("hit_hull", "vehicles", variants=5, punch=-16.5, pitch=.06, vary_db=.8, prio=150)
def hit_hull(r, v):
    """Thin skin over ribs, twelve meters up: a hollow tonk that carries."""
    n = N(.42); f = S.plate(U(r, 178, 250), U(r, 1.4, 1.9), 22) * (1 + .018 * r.standard_normal(22)); ring = S.contact(S.modal(n, f, U(r, .22, .32) * (f / f[0]) ** -.50, r.uniform(.3, 1, 22) * db(-.75 * np.arange(22)), r.uniform(0, 6, 22)), .14); x = crack(n, r, .11, 1900, .010) * .95 + S.norm(ring, 1) * .95 + thud(r, U(r, 120, 150), .05, .7, .42, .5) * .55
    for _ in range(int(r.integers(1, 4))):                                                                    # a loose rivet, a panel that rattles
        S.add(x, clack(r, U(r, .5, .9), .8, 1.1, .3, .10), U(r, .035, .16), U(r, .10, .24))
    y = S.conv(x, near_ir(r, 7, .05, .05, 8000)).mean(1)[:n] * .3 + x; y = S.match(S.hp(y, 70), [(80, -11), (150, -2), (300, 0), (600, -1), (1200, -1), (2400, -3), (4800, -7), (9000, -13), (15000, -22)], 8); return S.trim(S.sat(y / np.abs(y).max(), 1.8))


@sound("hit_engine", "vehicles", variants=4, punch=-14.2, pitch=.05, vary_db=.6, prio=165)
def hit_engine(r, v):
    """That was the engine: steel on steel, something shrieks, pressure escapes. Never to be mixed up with the hull."""
    n = N(.85); t = T(n); f = S.bar(U(r, 560, 720), 7); ring = S.contact(S.modal(n, f, .30 * (f / f[0]) ** -.55, r.uniform(.4, 1, 7) * db(-1.6 * np.arange(7)), r.uniform(0, 6, 7)), .06); f2 = S.plate(U(r, 330, 420), 1.7, 16) * (1 + .02 * r.standard_normal(16)); ring2 = S.contact(S.modal(n, f2, .16 * (f2 / f2[0]) ** -.4, r.uniform(.3, 1, 16) * db(-.8 * np.arange(16))), .10); x = crack(n, r, .09, 2600, .014) * 1.1 + S.norm(ring, 1) * .75 + S.norm(ring2, 1) * .60
    S.add(x, thud(r, 98, .07, .8, .3, .6), 0, .6); sag = U(r, 2500, 3300) * (1 - .38 * np.minimum(1, t / .5)) * (1 + .02 * S.smooth_noise(n, r, 26)); x += (np.tanh(1.8 * S.tone(sag)) * .5 + S.svf(S.white(n, r), sag, 7, "bp") * 1.1) * S.swell(n, .016, .55) * .24; x += S.svf(S.white(n, r), 5200, .9, "bp") * S.swell(n, .008, .40) * np.maximum(.2, 1 + .5 * S.smooth_noise(n, r, 40)) * .17
    for _ in range(3):
        S.add(x, zap(r, U(r, .02, .05), U(r, 2800, 5200)), U(r, .01, .22), U(r, .15, .35))
    y = S.conv(x, near_ir(r, 7, .05, .06, 9500)).mean(1)[:n] * .3 + x; y = S.match(S.hp(y, 80), [(90, -13), (180, -6), (360, -3), (700, -1), (1400, 0), (2800, 0), (5600, -4), (10000, -10), (16000, -19)], 8); return S.trim(S.sat(y / np.abs(y).max(), 1.7))


@sound("imp_heavy", "vehicles", variants=5, punch=-16.0, pitch=.07, vary_db=1.0, prio=118)
def imp_heavy(r, v):
    """A minigun round in the floor: a fist of concrete thrown up, not a scratch."""
    n = N(.60); x = crack(n, r, .20, 1300, .014) * 1.0 + S.svf(S.white(n, r), U(r, 560, 820), 1.3, "bp") * S.fall(n, .050) * 1.1 + S.svf(S.white(n, r), U(r, 170, 230), 1.1, "bp") * S.fall(n, .060) * 1.1; S.add(x, thud(r, U(r, 74, 92), .075, 1.0, .25, .6), 0, .85)
    dust = S.bp(S.white(n, r), 500, 4200, 1) * S.swell(n, .014, .30) * .16; debris = S.grains(n, r, lambda u: 260 * (1 - u) ** 2.0, lambda q: chip(q, 900, 5200, .018), .022, .56, lambda u: .34 * (1 - u)); y = x + dust + debris; y = S.conv(y, near_ir(r, 8, .05, .06, 6500)).mean(1)[:n] * .3 + y; y = S.match(S.hp(y, 48), [(55, -8), (100, -1), (200, 0), (400, -1), (800, -1.5), (1600, -3), (3200, -6), (6400, -11), (12000, -20)], 8); return S.trim(S.sat(y / np.abs(y).max(), 2.2))


# ------------------------------------------------------------------ the end of it
@sound("gunheli_dying_loop", "vehicles", lufs=-14, prio=222, loop=True)
def gunheli_dying_loop(r, v):
    """An engine that eats itself: howling, coughing, metal on metal once per turn. Quiet under the rotor when it is only hurt, on top of everything when it falls."""
    L = 4.0; n = N(L); t = T(n); f = 610 * (1 + .20 * np.sin(S.TAU * t * .75) + .09 * np.sin(S.TAU * t * 2.0 + 1) + .05 * S.loop_noise_curve(n, r, 30)); f *= steady(L, f.mean()) / f.mean(); ph = S.TAU * np.cumsum(f) / S.SR; howl = np.tanh(1.9 * (np.sin(ph) + .5 * np.sin(2 * ph + 1) + .3 * np.sin(3 * ph))) * (.75 + .35 * np.sin(S.TAU * t * .75 + 1)); two = S.white(n + N(.4), r); turn = blades(r, n, lambda k: np.exp(-((T(N(.09)) - .030) / .018) ** 2), (1.0, .10, .35, .10), .004, .2)
    fc = 2500 + 500 * S.loop_noise_curve(n, r, 7); screech = S.svf(twice(two[:n]), twice(np.clip(fc, 1500, 4200)), 6, "bp")[n:] * turn * 2.6; grind = S.loop_blend(S.svf(two, 420, .8, "bp") + .5 * S.svf(two, 1100, 1.2, "bp"), n, .4) * (.4 + 1.1 * turn); x = howl * .30 + screech * .55 + grind * 1.0
    pops = np.zeros(n + N(.5)); at = .15
    while at < L - .05:                                                                                         # the turbine coughs fire
        k = N(.35); S.add(pops, S.blast(k, U(r, 2.2, 3.6), .001) * 1.0 + S.svf(S.white(k, r), 300 + 1900 * np.exp(-T(k) / .035), .9, "lp") * S.fall(k, .22) * .9, at, U(r, .45, 1.0)); at += r.exponential(.42) + .10
    x = x + S.fold(pops, n) * 1.15; return S.hp(S.sat(twice(x) / np.abs(x).max(), 2.0), 60)[n:]


@sound("gunheli_crash", "vehicles", variants=2, punch=-5.4, pitch=.03, prio=246)
def gunheli_crash(r, v):
    """Ten tons of sheet metal fold on the asphalt, the blades beat themselves to pieces, the tail breaks off and comes down last."""
    n = N(4.6); t = T(n); x = np.zeros(n)

    def plate_hit(q, f0, t60, size):
        k = N(.9); f = S.plate(f0, U(q, 1.3, 2.1), 30) * (1 + .02 * q.standard_normal(30)); return S.norm(S.contact(S.modal(k, f, t60 * (f / f[0]) ** -.42, q.uniform(.3, 1, 30) * db(-.55 * np.arange(30)), q.uniform(0, 6, 30)), size), 1) + crack(k, q, .5, 700, .05) * .8
    S.add(x, thud(r, 40, .42, 1.2, 1.1, .9), 0, 1.7); S.add(x, plate_hit(r, 62, .55, .5), 0, 1.25); S.add(x, plate_hit(r, 104, .38, .35), .055, 1.0); S.add(x, plate_hit(r, 81, .45, .4), .17, .8); S.add(x, thud(r, 46, .34, 1.1, .9, .9), .24, 1.25); S.add(x, plate_hit(r, 71, .52, .45), .245, .95); S.add(x, thud(r, 52, .30, 1.0, .8, .9), .56, .95); S.add(x, plate_hit(r, 88, .46, .4), .57, .8)      # it does not fall once: the belly, the nose, the engine deck
    at, gap, g = .05, .085, 1.15                                                                                # blades on the ground: fast, then slower, then the hub stands still
    for j in range(9):
        k = N(.35); whack = thud(r, U(r, 74, 96), .10, 1.0, .35, 1.0)[:k] * 1.0; whack += S.norm(S.modal(k, S.bar(U(r, 210, 330), 6), .11, r.uniform(.4, 1, 6)), 1) * .45 + crack(k, r, .3, 900, .030) * .9; S.add(x, whack, at, g); at += gap; gap *= 1.17; g *= .90
    crush = np.maximum(0, S.smooth_noise(n, r, 26) * .8 + .5) ** 1.6; e = np.exp(-t / 1.15) * np.minimum(1, t / .02); z = S.white(n, r); metal = sum(S.svf(z, hz * (1 + .05 * S.smooth_noise(n, r, 5)), 9, "bp") * a for hz, a in ((230, 1.0), (410, 1.0), (760, .9), (1330, .8), (2350, .6), (3900, .4))); x += metal * crush * e * 2.3
    sq = 940 * (1 - .28 * np.minimum(1, t / 1.6)) * (1 + .03 * S.smooth_noise(n, r, 14)); x += np.tanh(2.2 * S.tone(sq)) * np.maximum(0, S.smooth_noise(n, r, 7)) * np.exp(-((t - .75) / .42) ** 2) * .20
    x += S.grains(n, r, lambda u: 150 * np.exp(-((u - .07) / .07) ** 2) + 16 * (1 - u), lambda q: tinkle(q, 1800, 8500), .03, 2.6, lambda u: .30 * (1 - .7 * u)); S.add(x, plate_hit(r, 92, .42, .4), U(r, 1.45, 1.65), .62); S.add(x, thud(r, 58, .2, 1.0, .5, .8), 1.52, .55)      # the tail
    for _ in range(11):
        S.add(x, sheet_fall(r), .35 + 3.1 * r.random() ** 1.3, U(r, .12, .34))
    y = S.conv(x, near_ir(r, 18, .11, .20, 6500)).mean(1)[:n] * .45 + x; y = S.match(S.hp(y, 28), [(32, -6), (50, -1), (80, 0), (125, -1), (200, -2), (400, -3), (800, -4), (1600, -6), (3200, -9), (6400, -14), (12000, -23)], 8); y = S.sat(y / np.abs(y).max(), 2.6); y = S.compress(y, -17, 3.2, .002, .16); return S.limit(S.fades(S.norm(y, 1.15), 0, .9), .97, .0008, .05)


@sound("fire_loop", "vehicles", lufs=-20, prio=150, loop=True, half=True)
def fire_loop(r, v):
    """Fuel, rubber and seats: a low flutter, a breath that comes and goes, and wood that is not wood cracking."""
    L = 6.0; n = N(L); m = n + N(.5); flut = np.maximum(.12, 1 + .75 * S.smooth_noise(m, r, 9) + .35 * S.smooth_noise(m, r, 26)); low = S.shaped(m, r, [(30, -10), (55, -1), (110, 0), (240, -4), (520, -11), (1100, -20), (3000, -34)]) * flut; mid = S.shaped(m, r, [(180, -14), (420, -2), (900, 0), (1900, -5), (4200, -13), (9000, -25)]) * np.maximum(0, .55 + .6 * S.smooth_noise(m, r, 13)); x = S.loop_blend(low + mid * .30, n, .5); x /= S.rms(x)

    def snap(q):
        k = N(.05); s = q.random() ** 3; return (S.hp(S.white(k, q), U(q, 900, 3200), 1) * S.fall(k, U(q, .003, .016)) + S.blast(k, U(q, .15, .6), .0002) * 1.6) * (.25 + 1.6 * s)
    c = S.fold(S.grains(n + N(.3), r, lambda u: 17, snap, 0, L), n); return S.hp(twice(x * .30 + c * .62), 34)[n:]


# ------------------------------------------------------------------ the specialist's scanner
@sound("scanner_ping", "vehicles", punch=-14.5, prio=222, pcm=True, half=True)
def scanner_ping(r, v):
    """Two notes, a fifth apart: a short one, then one that shivers and dies away with three copies of itself. Nothing else in the store sounds like this."""
    n = N(1.05); t = T(n); x = np.zeros(n); k = N(.042); S.add(x, np.tanh(2 * S.tone(np.full(k, 1568.0))) * np.sin(np.pi * np.linspace(0, 1, k)) ** .25, 0, .62)
    m = N(.62); u = T(m); f = 2352.0 * (1 + .05 * np.exp(-u / .006)); body = S.tone(f) + .30 * S.tone(f * 2.003) + .22 * S.tone(f * 2.76) * np.exp(-u / .05) + .10 * S.tone(f * 4.07) * np.exp(-u / .03); e = np.minimum(1, u / .0025) * np.where(u < .070, 1, np.exp(-(u - .070) / .085)) * (1 - .42 * (.5 - .5 * np.cos(S.TAU * 27 * u)) * np.minimum(1, u / .05)); note = np.tanh(1.3 * body) * e
    for j, at in enumerate((.074, .229, .384, .539)):
        S.add(x, S.lp1(note, 9000 / (1 + 1.5 * j)), at, .95 * .40 ** j)
    S.add(x, crack(N(.02), r, .05, 5000, .004), 0, .20); return S.fades(S.hp(x, 420), 0, .15)

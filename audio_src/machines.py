"""Helicopters, falling shells, lamps, breaker panels, transformers."""
import numpy as np
from recipes import sound
import synth as S
from synth import N, T, db
from guns import clack, close_room, spring, slide
from foley import thud, can
from impacts import zap, crack, tinkle, chip
from creatures import motor, steady

U = lambda r, a, b: r.uniform(a, b)
ROTOR_HZ, HELI_S = 12.0, 8.0                                                                                # two blades, six turns a second: the model on screen spins as fast


# ------------------------------------------------------------------ helicopters. Near and far loop have the same length and blade beat, so the game can cross-fade them in step.
def beats(r, n, make, jitter=.0015, ripple=.10):
    """One blade after the other around the loop; the two blades are not quite alike."""
    m = n + N(.5); x = np.zeros(m); k = 0; level = 1 + .22 * S.loop_noise_curve(n, r, 6)
    while k / ROTOR_HZ < n / 48000 - 1e-6:
        at = k / ROTOR_HZ; g = (1.0 if k % 2 else .82) * (1 + ripple * r.standard_normal()) * max(.4, level[min(n - 1, N(at))]); S.add(x, make(k), at + .002 + abs(jitter * r.standard_normal()), g); k += 1
    return S.fold(x, n)


@sound("heli_loop", "machines", lufs=-13.5, prio=215, loop=True)
def heli_loop(r, v):
    """Hovering over the skylight: slap, downwash, turbine, tail rotor."""
    n = N(HELI_S); t = T(n)

    def slap(k):
        m = N(.080); u = T(m); g = lambda at, w: -(u - at) / w * np.exp(.5 - .5 * ((u - at) / w) ** 2); snap = S.svf(S.white(m, r), 1700, .8, "lp") * np.exp(-((u - .015) / .0030) ** 2); rush = S.svf(S.white(m, r), 330, .7, "bp") * np.exp(-((u - .025) / .015) ** 2); return g(.016, .0024) * .95 + g(.021, .0044) * .55 + g(.034, .0032) * -.35 + snap * .60 + rush * 1.5
    x = beats(r, n, slap); gate = beats(r, n, lambda k: np.exp(-((T(N(.09)) - .024) / .020) ** 2), 0, .08); wash = S.loop_blend(S.shaped(n + N(.5), r, [(50, -8), (150, 0), (700, -3), (2500, -10), (9000, -22), (16000, -34)]), n, .5); x += wash * (.30 + .95 * gate) * .34
    jet = np.zeros(n)
    for hz, a in ((steady(8, 612), .045), (steady(8, 1224), .030), (steady(8, 1838), .016), (steady(8, 3310), .024), (steady(8, 7420), .010), (steady(8, 9870), .007)):
        w = S.loop_noise_curve(n, r, 10) * .0016; jet += np.sin(S.TAU * np.cumsum(hz * (1 + w - w.mean())) / 48000 + U(r, 0, 6)) * a
    tail = sum(np.sin(S.TAU * steady(8, 64.5) * h * t + h) * .055 / h ** .7 for h in range(1, 9)); hiss = S.loop_blend(S.bp(S.white(n + N(.5), r), 3000, 10500, 1), n, .5) * .032; x = x + jet * (1 + .25 * gate) + tail + hiss * (1 + .6 * gate); x = S.sat(np.concatenate([x, x]) / np.abs(x).max(), 1.7)[n:]; return S.hp(np.concatenate([x, x]), 28)[n:]


@sound("heli_far_loop", "machines", lufs=-20, prio=205, loop=True)
def heli_far_loop(r, v):
    """A mile off through the rain: only the beat gets through, and the wind keeps taking it away."""
    n = N(HELI_S)

    def thump(k):
        m = N(.30); u = T(m); y = np.zeros(m)
        for d, g in ((.012, 1.0), (.031, -.45), (.058, .40), (.094, -.22), (.150, .16)):
            w = .0029 + .012 * d; y += -(u - d - .02) / w * np.exp(.5 - .5 * ((u - d - .02) / w) ** 2) * g
        whop = S.svf(S.white(m, r), 230, 1.0, "bp") * np.exp(-((u - .036) / .017) ** 2); return y + whop / np.abs(whop).max() * .85
    x = beats(r, n, thump, .003, .14); w = 1 + .36 * S.loop_noise_curve(n, r, 5); x *= np.clip(w, .4, 1.8); rum = S.loop_blend(S.shaped(n + N(.5), r, [(30, -10), (70, 0), (220, -5), (600, -18), (1500, -40)]), n, .5); hi = np.sin(S.TAU * steady(8, 612) * T(n)) * .010; x = x + rum * .16 + hi; x = np.concatenate([x, x]); return S.hp(S.lp(x, 620, 1), 38)[n:]


@sound("shell_fall", "machines", variants=3, punch=-19, prio=205)
def shell_fall(r, v):
    """Something heavy coming down. Ends exactly at the impact: the game starts it late when there is less time."""
    n = N(1.8); t = T(n); u = t / 1.8; f = U(r, 1500, 1850) * (1 - .62 * u ** 1.7); e = u ** 2.2; x = S.tone(f) * .5 + S.tone(f * 1.51) * .12 + S.svf(S.white(n, r), f, 10, "bp") * 1.3 + S.svf(S.white(n, r), f * 2.1, 5, "bp") * .5; x *= e * (1 + .25 * np.sin(S.TAU * np.cumsum(17 + 14 * u) / 48000)); x += S.svf(S.white(n, r), 300 + 900 * u, 1.0, "bp") * u ** 4 * 1.2; return S.fades(S.hp(x, 180), .05, .012)


@sound("jet_pass", "machines", variants=1, punch=-12, prio=215)
def jet_pass(r, v):
    """The airstrike's plane: a rising tear in the sky, overhead at 2.0 s, gone by five."""
    n = N(5.5); t = T(n); at = 2.0; d = np.sqrt(140.0 ** 2 + (210 * (t - at)) ** 2); a = (140 / d) ** 1.3; dop = 1 - .33 * np.tanh((t - at) / .55); out = []
    for c in range(2):
        roar = S.svf(S.white(n, r), np.clip(900 * dop * a ** .6 + 160, 80, 4000), .7, "lp") * a; crackle = S.hp(S.white(n, r), 700, 1) * (np.abs(S.smooth_noise(n, r, 180)) > 1.5) * a ** 1.6 * np.where(t > at - .1, 1, .35); whine = S.svf(S.white(n, r), 2600 * dop, 8, "bp") * a ** 1.4 * np.where(t < at, 1, .35); out.append(roar / np.abs(roar).max() + .30 * crackle / np.abs(crackle).max() + .40 * whine / np.abs(whine).max())
    x = np.stack(out, 1); p = np.clip(.5 + .42 * np.tanh((t - at) / .8), 0, 1); x = np.stack([x[:, 0] * np.cos(p * np.pi / 2), x[:, 1] * np.sin(p * np.pi / 2)], 1) * 1.3 + x * .3; return S.fades(S.sat(S.hp(x, 32) / np.abs(x).max(), 1.8), .25, 1.6)


# ------------------------------------------------------------------ light and power
def ballast(n, r, hz=120.0, arc=1.0):
    """Discharge lamp on the mains: the arc strikes again a hundred and twenty times a second."""
    ph = (T(n) * hz + r.random()) % 1.0; pulse = np.exp(-ph / .16) * (1 - np.exp(-ph / .012)); nz = S.white(n, r); hum = sum(np.sin(S.TAU * hz * h * T(n) + h * 1.7) * a for h, a in ((1, 1.0), (2, .8), (3, .35), (4, .45), (5, .25), (6, .30), (8, .2), (10, .14), (14, .1))); return hum * .16 + S.bp(nz * pulse, 900, 9000, 1) * .55 * arc + S.svf(nz * pulse, 3400, 6, "bp") * .35 * arc


@sound("light_buzz", "machines", variants=6, punch=-31, pitch=.03, vary_db=1.5, prio=85)
def light_buzz(r, v):
    """A tube that cannot decide: starter ticks, buzz, dark, buzz."""
    n = N(U(r, .8, 1.6)); g = np.zeros(n); t = .0; x = np.zeros(n); L = n / 48000
    while t < L - .15:
        w = r.choice([U(r, .02, .06), U(r, .08, .30)]); a, b = N(t), min(n, N(t + w)); g[a:b] = U(r, .55, 1); S.add(x, chip(r, 2600, 8000, .010), t, U(r, .25, .7)); t += w + U(r, .015, .16)
    g = S.lp1(g, 220); x += ballast(n, r) * g * 1.1; S.add(x, S.modal(N(.25), [1950, 3120, 4700], [.12, .08, .05], [.4, .3, .2]), U(r, .1, .4), .25); return S.fades(S.hp(x, 90), .002, .08)


@sound("buzz_loop", "machines", lufs=-33, prio=110, loop=True)
def buzz_loop(r, v):
    """The dead breaker panel: something behind the door is still arcing."""
    L = 6.0; n = N(L); x = ballast(n, r, 120.0, 1.3) * np.clip(1 + .55 * S.loop_noise_curve(n, r, 20), .25, 2); g = np.zeros(n + N(.3)); t = .2
    while t < L:
        S.add(g, zap(r, U(r, .02, .10), U(r, 1400, 4200)), t, U(r, .3, 1.0)); t += r.exponential(.24)
    box = S.modal(N(.2), [212, 388, 655, 1130], [.08, .06, .04, .03], [1, .8, .6, .4]); knock = S.conv(S.fold(g, n), box); return S.around(x * .42 + S.fold(g, n) * 2.4 + S.fold(knock, n) * .060, lambda q: S.hp(q, 60))


@sound("light_pop", "machines", variants=6, punch=-15, pitch=.05, vary_db=1.0, prio=175)
def light_pop(r, v):
    """A lamp bursts: snap, dull body of the fixture, a rain of thin glass."""
    n = N(1.3); x = np.zeros(n); S.add(x, crack(N(.09), r, .20, 1600, .018), 0, 1.0); S.add(x, thud(r, U(r, 190, 250), .06, .9, .16, 1.0), 0, .8); f = S.plate(U(r, 300, 420), 2.2, 18); S.add(x, S.contact(S.modal(N(.6), f, .22 * (f / f[0]) ** -.5, r.uniform(.2, 1, 18) * db(-1.1 * np.arange(18))), .3), .001, .30); [S.add(x, zap(r, U(r, .02, .06), 3200), U(r, .01, .30), U(r, .3, .8)) for _ in range(4)]
    x += S.grains(n, r, lambda u: 90 * (1 - u) ** 1.5, lambda q: tinkle(q, 3000, 12500), .02, .5, lambda u: .32) + S.grains(n, r, lambda u: 60 * np.sin(np.pi * u), lambda q: tinkle(q, 2600, 9000), .72, 1.25, lambda u: .20); return S.trim(close_room(S.sat(S.hp(x, 80), 1.4), .20))


@sound("breaker_clunk", "machines", variants=3, punch=-13, pitch=.03, vary_db=.3, prio=190)
def breaker_clunk(r, v):
    """The big lever: spring loads, contacts slam home, the cabinet rings, sixty hertz comes back."""
    n = N(1.7); x = np.zeros(n); t = T(n); S.add(x, slide(r, .16, 500, 3800, "in", 40), 0, .30); S.add(x, clack(r, 1.6, .7, .7, 1.0, .2), .02, .30); at = .185; S.add(x, thud(r, 58, .20, 1.0, .5, .9), at, 1.35); S.add(x, clack(r, 3.4, 1.3, .8, 1.5, .5), at, 1.1); S.add(x, clack(r, 2.4, 1.0, 1.0, 1.0, .3), at + .021, .65); S.add(x, crack(N(.08), r, .25, 900, .016), at, .8); f = S.plate(U(r, 128, 150), 1.6, 24) * (1 + .012 * r.standard_normal(24)); ring = S.modal(N(1.1), f, .55 * (f / f[0]) ** -.5, r.uniform(.2, 1, 24) * db(-.9 * np.arange(24)), r.uniform(0, 6, 24)); S.add(x, S.contact(ring / np.abs(ring).max(), .5), at, .55); S.add(x, spring(r, 420, .5, .30), at + .03, .12)
    hum = sum(np.sin(S.TAU * 120 * h * t) * a for h, a in ((1, 1), (2, .5), (3, .25), (4, .3), (6, .12))); x += hum * np.interp(t, [at, at + .05, at + .35, 1.6], [0, .16, .06, 0]); return S.fades(close_room(S.sat(S.hp(x, 36), 1.6), .22), 0, .2)


def relay(r, big=1.0):
    """Contactor as large as a shoebox."""
    n = N(.5); x = np.zeros(n); S.add(x, thud(r, U(r, 70, 90) / big ** .4, .11, .9, .3, .9), 0, 1.0); S.add(x, clack(r, 2.4 * big, .9, .7, 1.4, .35), 0, .8); S.add(x, clack(r, 1.6, .7, .9, 1.0, .2), U(r, .012, .03), .45); return S.sat(x, 1.5)


@sound("power_down", "machines", variants=2, punch=-10.5, prio=225)
def power_down(r, v):
    """Row by row the store lets go: contactors, then every fan and transformer sinking into silence."""
    n = N(5.2); t = T(n); x = np.zeros((n, 2))
    for at, g, p in ((.0, 1.0, .0), (.26, .8, -.6), (.47, .75, .55), (.79, .65, -.85), (1.18, .5, .8), (1.75, .3, -.2)):
        S.add(x, relay(r, U(r, .9, 1.3)), at, g, p)
    sink = np.exp(-t / 1.35)
    for c in range(2):
        f = 118 * sink * (1 + .004 * c) + 7; w = np.exp(-t / 1.5); y = sum(S.tone(f * h, h + c) * a for h, a in ((1, .9), (2, .55), (3, .40), (4, .22), (5, .18), (7, .10))) * w * .20; y += S.tone(f * 5.93, c) * w * .09 + S.tone(f * 11.8, c) * w ** 2 * .05; air = S.svf(S.white(n, r), 60 + 2600 * sink ** 1.4, .8, "lp") * np.exp(-t / 1.2) * (1 + .3 * np.sin(S.TAU * np.cumsum(f * .22) / 48000)); y += air * .26; x[:, c] += y
    sub = S.tone(38 + 30 * np.exp(-t / .3)) * np.exp(-t / .9) * np.minimum(1, t / .01) * .28; x += sub[:, None]; [S.add(x, clack(r, U(r, .5, 1.2), 1.4, .8, .6, .3), U(r, 2.4, 4.4), U(r, .04, .10), U(r, -.9, .9)) for _ in range(5)]
    h = S.conv(x, S.hall(18, 2.6, seed="pd"))[:n]; y = x / np.abs(x).max() + h / np.abs(h).max() * .32; y = S.match(S.hp(y, 28), [(30, -7), (50, -1), (80, 0), (125, 0), (200, -2), (400, -5), (800, -8), (1600, -11), (3200, -16), (6400, -23), (12000, -34)], 8); return S.fades(S.sat(y / np.abs(y).max(), 1.5), 0, .9)


@sound("power_up", "machines", variants=2, punch=-14, prio=195)
def power_up(r, v):
    """Contactors pull in, ballasts plink awake down the aisles, the hum settles."""
    n = N(4.2); t = T(n); x = np.zeros((n, 2))
    for at, g, p in ((.0, 1.0, .0), (.22, .75, .5), (.41, .7, -.55), (.72, .55, .8)):
        S.add(x, relay(r, 1.0), at, g, p)
    for _ in range(26):
        at = .35 + 2.3 * r.random() ** 1.3; k = N(U(r, .10, .35)); y = ballast(k, r) * np.interp(np.linspace(0, 1, k), [0, .05, .3, 1], [0, 1, .4, 0]); S.add(y, S.modal(N(.2), np.array([1900, 3050, 4650, 6900]) * U(r, .85, 1.2), [.10, .08, .05, .03], [.6, .5, .3, .2]), 0, .5); S.add(x, S.lp(y, U(r, 2500, 8000), 1), at, U(r, .06, .22), U(r, -.95, .95))
    rise = 1 - np.exp(-t / .9)
    for c in range(2):
        f = 8 + 110 * rise * (1 + .003 * c); w = np.interp(t, [0, .5, 2.2, 4.2], [0, 1, .7, .0]); y = sum(S.tone(f * h, h + c) * a for h, a in ((1, .7), (2, .5), (3, .28), (4, .22), (6, .1))) * w * .13; y += S.svf(S.white(n, r), 100 + 1700 * rise ** 2, .8, "lp") * w * .13; x[:, c] += y
    h = S.conv(x, S.hall(14, 2.4, seed="pu"))[:n]; return S.fades(S.hp(x / np.abs(x).max() + h / np.abs(h).max() * .26, 32), 0, .8)


@sound("sabotage_loop", "machines", lufs=-24, prio=140, loop=True)
def sabotage_loop(r, v):
    """Cutting disc on a breaker panel."""
    L = 5.0; n = N(L); t = T(n); bite = np.clip(.55 + .6 * S.loop_noise_curve(n, r, 9), .12, 1.2); f = 212 * (1.10 - .16 * bite) * (1 + .004 * S.loop_noise_curve(n, r, 50)); f *= steady(L, f.mean()) / f.mean(); ph = S.TAU * np.cumsum(f) / 48000; x = sum(np.sin(ph * h + h) * h ** -.85 for h in range(1, 18)) * .16; x += np.sin(ph * 13) * .12 + np.sin(ph * 26) * .06; two = S.white(n + N(.4), r); grind = S.loop_blend(S.svf(two, 3300, 1.4, "bp") + S.svf(two, 5600, 2.5, "bp") * .7, n, .4) * bite ** 1.5 * (1 + .35 * np.sin(ph)); sp = S.fold(S.grains(n + N(.3), r, 130, lambda q: chip(q, 3500, 10000, .006), 0, L, lambda u: .22), n); return S.hp(np.concatenate([x, x])[n:] + grind * .85 + sp, 120)


@sound("dart_fuse", "machines", variants=2, punch=-20, prio=165)
def dart_fuse(r, v):
    """A stuck dart: capacitors charge up in nine tenths of a second."""
    n = N(.92); t = T(n); u = t / .92; f = 330 * (6.2 ** (u ** 1.35)); g = np.minimum(1, t / .015) * (.35 + .65 * u); p = 9 + 38 * u ** 2; am = .55 + .45 * np.sign(np.sin(S.TAU * np.cumsum(p) / 48000)); am = S.lp1(am, 300); x = (np.tanh(1.7 * (S.tone(f) + .5 * S.tone(f * 1.498) + .25 * S.tone(f * 3.01))) * .7 + S.svf(S.white(n, r), np.minimum(f * 3, 12000), 5, "bp") * .5) * g * am; [S.add(x, zap(r, .03, 3800), U(r, .1, .85), .5) for _ in range(6)]; return S.fades(S.hp(x, 180), .002, .006)

"""Everything a body does in the store: steps by surface, landings, sliding, cloth, breath, heart, drinks, bandages, plates, carts, ropes, falling brass."""
import numpy as np
from recipes import sound, register
import synth as S
import vocal as V
from synth import N, T, db
from guns import clack, slide, spring, cloth, close_room, case_drop, shell_drop
from impacts import bubble, chip, tinkle, crack, imp_cardboard

U = lambda r, a, b: r.uniform(a, b)


def thud(r, f, t60=.06, drop=.6, n=.16, noise=.5):
    """A soft heavy contact: low tone sagging in pitch inside a puff of low noise."""
    m = N(n); t = T(m); x = S.tone(f * (1 + drop * np.exp(-t / .010))) * S.fall(m, t60) * np.minimum(1, t / .0015); z = S.lp(S.white(m, r), f * 3.2, 2) * S.fall(m, t60 * .8) * np.minimum(1, t / .001); return x + z / (np.abs(z).max() + 1e-9) * noise


def sole(r, hard=1.0, size=1.0, n=.12):
    """Shoe sole meeting a floor: thud, clop, click."""
    m = N(n); f, t60, a = S.modes(r, 9, 260 / size, 2100, .030, .010, -2.6, 1.1); clop = S.contact(S.modal(m, f, t60, a), .55 - .3 * hard); tick = S.bp(S.white(m, r), 1500, 7500, 1) * S.fall(m, .010) * np.minimum(1, T(m) / .0006)
    x = thud(r, U(r, 98, 122) / size, .055, .7, n)[:m] * .75 + clop / np.abs(clop).max() * (.35 + .5 * hard) + tick / np.abs(tick).max() * .42 * hard; return x


def scuff(r, seconds, lo=1400, hi=8500):
    n = N(seconds); u = np.linspace(0, 1, n); return S.rub(n, r, lo, hi, np.sin(np.pi * u ** .6) ** 1.2, 160, .8) / 3


def step(r, hard, roll, scrape, size=1.0, seconds=.34):
    """Heel, then the ball of the foot, then a little scrape as weight moves on."""
    y = np.zeros(N(seconds)); gap = roll * U(r, .85, 1.2); S.add(y, sole(r, hard, size), .001, 1.0); S.add(y, sole(r, hard * .7, size * .88), gap, U(r, .38, .60)); S.add(y, scuff(r, U(r, .05, .09)), gap * U(r, .5, .9), scrape * U(r, .6, 1.3)); return y


CONCRETE = [(50, -15), (90, -5), (150, 0), (300, -1), (600, -3), (1200, -5), (2400, -7), (4800, -10), (9000, -16), (15000, -26)]


@sound("step_concrete", "foley", variants=8, punch=-28.5, pitch=.05, vary_db=1.2, prio=95)
def step_concrete(r, v):
    x = step(r, 1.0, .072, .16); return S.trim(close_room(S.match(S.hp(x, 45), CONCRETE, 7), .15), -52)


@sound("step_metal", "foley", variants=6, punch=-27, pitch=.05, vary_db=1.2, prio=95)
def step_metal(r, v):
    x = step(r, 1.0, .070, .14, 1.0, .55); n = len(x); f = S.plate(U(r, 150, 210), 1.7, 26) * (1 + .015 * r.standard_normal(26)); ring = S.modal(n, f, U(r, .20, .30) * (f / f[0]) ** -.45, r.uniform(.2, 1, 26) * db(-.75 * np.arange(26)), r.uniform(0, 6, 26)); ring = S.contact(ring, .5); ring /= np.abs(ring).max(); y = x * .8 + ring * .55; S.add(y, ring, .070, .28)
    return S.trim(close_room(S.match(S.hp(y, 50), [(60, -12), (120, -3), (200, 0), (400, -1), (800, -2), (1600, -4), (3200, -8), (6400, -13), (12000, -22)], 7), .16), -52)


@sound("step_wet", "foley", variants=6, punch=-27, pitch=.06, vary_db=1.2, prio=95)
def step_wet(r, v):
    n = N(.50); x = np.zeros(n); S.add(x, step(r, .55, .080, .05), 0, .7); t = T(n)
    for at, g in ((.004, 1.0), (.085, .6)):
        m = N(.22); sp = S.svf(S.white(m, r), 1100 + 3800 * np.exp(-T(m) / .035), .8, "lp") * S.swell(m, .008, .13) * np.maximum(.1, 1 + .8 * S.smooth_noise(m, r, 110)); S.add(x, S.hp(sp, 350, 1), at, .34 * g)
    x += S.grains(n, r, lambda u: 170 * (1 - u) ** 1.6, lambda q: bubble(q, 700, 3600), .010, .42, lambda u: .30 * (1 - u) ** .7); x += S.grains(n, r, lambda u: 60 * (1 - u), lambda q: chip(q, 2500, 8000, .006), .06, .48, lambda u: .10); return S.trim(close_room(S.hp(x, 60), .15), -50)


@sound("step_carpet", "foley", variants=6, punch=-31, pitch=.06, vary_db=1.2, prio=90)
def step_carpet(r, v):
    n = N(.30); x = np.zeros(n)
    for at, g in ((.002, 1.0), (.078, .5)):
        m = N(.16); S.add(x, thud(r, U(r, 78, 95), .07, .4, .16, .9), at, g); z = S.bp(S.white(m, r), 260, 2200, 1) * S.swell(m, .006, .055); S.add(x, z / np.abs(z).max(), at, .34 * g)
    S.add(x, S.bp(scuff(r, .10, 500, 3800), 400, 4000, 1), .05, .15); return S.trim(close_room(S.lp(S.hp(x, 45), 5000, 1), .07), -50)


@sound("step_glass", "foley", variants=6, punch=-26.5, pitch=.06, vary_db=1.2, prio=96)
def step_glass(r, v):
    """Broken skylight under a boot: crunch, squeak and slip."""
    n = N(.42); x = np.zeros(n); S.add(x, step(r, .8, .080, .08), 0, 1.0); crunch = S.grains(n, r, lambda u: 900 * np.exp(-((u - .18) / .16) ** 2) + 420 * np.exp(-((u - .48) / .12) ** 2), lambda q: tinkle(q, 1500, 7500)[:N(.05)] * S.fall(N(.05), .028), 0, .30, lambda u: .20); grind = S.rub(n, r, 2200, 9000, np.exp(-((T(n) - .09) / .05) ** 2), 220, .9) * .06; return S.trim(close_room(S.hp(x + crunch + grind, 70), .14), -50)


@sound("step_heavy", "foley", variants=5, punch=-20, pitch=.04, vary_db=1.0, prio=135)
def step_heavy(r, v):
    """The Juggernaut: a hundred and eighty kilos of plate on one boot."""
    n = N(.70); x = np.zeros(n); S.add(x, thud(r, U(r, 46, 54), .16, .9, .4, .8), .001, 1.0); S.add(x, sole(r, 1.0, 1.35, .16), .001, .75); S.add(x, sole(r, .7, 1.2, .16), .095, .4)
    for at, g in ((.018, .5), (.060, .35), (.115, .42), (.17, .2)):
        S.add(x, clack(r, U(r, 1.6, 2.6), 1.2, .7, 1.0, .3), at * U(r, .85, 1.15), g * .74)
    S.add(x, cloth(r, .3), .05, .5); return S.trim(close_room(S.sat(S.hp(x, 32), 1.4), .22))


@sound("gear", "foley", variants=6, punch=-34, pitch=.07, vary_db=1.5, prio=70)
def gear(r, v):
    """Webbing, buckles and spare magazines of a running man."""
    n = N(.30); x = cloth(r, .26, .9, 300, 3200); x = np.pad(x, (0, n - len(x))); [S.add(x, clack(r, U(r, .4, 1.0), .7, .9, .6, .1, U(r, .2, .9)), U(r, .01, .17), U(r, .08, .30)) for _ in range(int(r.integers(3, 7)))]; return S.trim(close_room(x, .10), -50)


@sound("land", "foley", variants=4, punch=-24, pitch=.05, vary_db=.8, prio=115)
def land(r, v):
    n = N(.60); x = np.zeros(n); S.add(x, thud(r, U(r, 64, 76), .11, .8, .3, .8), .001, 1.0); S.add(x, sole(r, .9, 1.1), .001, .8); S.add(x, sole(r, .8, 1.0), U(r, .018, .040), .65); S.add(x, scuff(r, .12), .05, .15); S.add(x, cloth(r, .30), .02, .55); [S.add(x, clack(r, U(r, .5, 1.1), .8, .9, .7, .12, .4), U(r, .03, .16), U(r, .08, .22)) for _ in range(4)]; return S.trim(close_room(S.sat(S.hp(x, 40), 1.3), .17))


@sound("jump", "foley", variants=4, punch=-29.5, pitch=.06, vary_db=.8)
def jump(r, v):
    n = N(.38); x = np.zeros(n); S.add(x, scuff(r, .09, 700, 7000), 0, .42); S.add(x, sole(r, .5, 1.0), .045, .5); S.add(x, cloth(r, .28), .02, .8); m = N(.16); S.add(x, V.hiss(r, m, np.sin(np.pi * np.linspace(0, 1, m)) ** 1.5, [(0, "@"), (.16, "A")]), .06, .10); return S.trim(close_room(S.hp(x, 60), .10), -50)


@sound("slide", "foley", variants=3, punch=-26, pitch=.04, vary_db=.5, prio=110)
def slide_floor(r, v):
    """Three quarters of a second on hip and heel across polished concrete."""
    n = N(1.0); t = T(n); go = np.interp(t, [0, .03, .10, .62, .76, .80], [0, .9, 1, .45, .12, 0]); x = S.rub(n, r, 260, 3600, go, 45, .45) + S.rub(n, r, 2500, 9500, go ** 1.6, 130, .8) * .42; rum = S.bp(S.white(n, r), 70, 240, 1) * go * np.maximum(.2, 1 + .4 * S.smooth_noise(n, r, 25)); x += rum / S.rms(rum[:N(.6)]) * .55
    for _ in range(3):
        m = N(U(r, .04, .09)); f = U(r, 900, 1700); u = np.linspace(0, 1, m); S.add(x, np.tanh(2 * S.tone(f * (1 + .25 * u))) * np.sin(np.pi * u) ** 2, U(r, .08, .55), .16)       # rubber catching for a moment
    S.add(x, land(r, v)[:N(.25)] * .9, 0, 1.0); S.add(x, sole(r, .8), .74, 1.0); S.add(x, cloth(r, .35), .60, .9); return S.trim(close_room(S.hp(x, 50), .14))


@sound("cloth", "foley", variants=6, punch=-35, pitch=.08, vary_db=1.5, prio=60)
def cloth_one(r, v):
    return S.trim(close_room(cloth(r, U(r, .20, .38)), .07), -48)


@sound("gun_draw", "foley", variants=5, punch=-29.5, pitch=.05, vary_db=.8, prio=120)
def gun_draw(r, v):
    """Weapon comes up: sling, grip, a loose part."""
    n = N(.46); x = np.zeros(n); S.add(x, cloth(r, .34), 0, .8); S.add(x, clack(r, U(r, .6, .9), .6, .8, .8, .14, .6), U(r, .05, .09), .35); S.add(x, clack(r, U(r, .8, 1.3), .7, .8, 1.0, .16, .4), U(r, .20, .26), .55); S.add(x, clack(r, .45, .9, 1.0, .3, .1), U(r, .27, .32), .20); return S.trim(close_room(x, .12))


@sound("light_switch", "foley", variants=2, punch=-32, pitch=.03, pcm=True)
def light_switch(r, v):
    n = N(.14); x = np.zeros(n); S.add(x, clack(r, .42, .5, 1.0, .5, .08, .8), 0, .7); S.add(x, clack(r, .36, .6, 1.2, .4, .08, .6), .030, 1.0); return S.trim(close_room(x, .08))


# ------------------------------------------------------------------ body
@sound("breath", "foley", variants=5, punch=-33, pitch=.05, vary_db=1.0, prio=90)
def breath(r, v):
    """Out of air after a sprint: in through the mouth, out harder."""
    n = N(1.35); t = T(n); a = U(r, .36, .46); e_in = np.interp(t, [0, .06, a * .7, a], [0, .7, 1, 0]) ** 1.4; b = a + U(r, .07, .12); L = U(r, .46, .60); e_out = np.interp(t, [b, b + .05, b + L * .4, b + L], [0, 1, .6, 0]) ** 1.3
    x = V.hiss(r, n, e_in, [(0, "@"), (a, "e")], .97, (-8, -1, 0, -3)) * .62 + V.hiss(r, n, e_out, [(b, "A"), (b + L, "@")], 1.0, (0, -1, -5, -9)) + S.bp(S.white(n, r), 90, 420, 1) * e_out * .20; return S.fades(S.hp(x, 120), .01, .06)


@sound("heartbeat", "foley", variants=2, punch=-24, pitch=.0, pcm=True, prio=170)
def heartbeat(r, v):
    """Lub, dub. The knock against the ribs (250-700 Hz) is what remains of it on small laptop speakers, which play nothing below about 250 Hz."""
    n = N(.62); x = np.zeros(n)
    for at, f, g, t60 in ((.004, 47, 1.0, .16), (.265, 58, .72, .12)):
        m = N(.32); t = T(m); y = S.tone(f * (1 + .7 * np.exp(-t / .018))) * S.fall(m, t60) * np.sin(np.pi / 2 * np.minimum(1, t / .010)); y = S.sat(y, 2.4); z = S.lp(S.white(m, r), 190, 2) * S.swell(m, .008, t60 * .7)
        k = S.lp(S.hp(S.white(m, r), 260, 2), 620, 2) * S.swell(m, .005, .060); rib = S.sat(S.tone(f * 5.6 * (1 + .5 * np.exp(-t / .012))) * S.fall(m, .075) * np.sin(np.pi / 2 * np.minimum(1, t / .004)), 1.5)
        S.add(x, S.lp(y + z / np.abs(z).max() * .35, 420, 1) + k / np.abs(k).max() * .46 + rib * .42, at, g)
    return S.fades(S.lp(x, 1500, 1), 0, .05)


@sound("hurt", "foley", variants=6, punch=-20.5, pitch=.04, vary_db=.6, prio=165)
def hurt(r, v):
    """Hit: a dull blow on the body, and the air it knocks out."""
    n = N(.62); L = U(r, .20, .36); t = T(n); u = np.clip(t / L, 0, 1); f0 = U(r, 138, 176) * (1 + .22 * np.sin(np.pi * u ** .7) - .30 * u) * (1 + .010 * S.smooth_noise(n, r, 22)); env = np.sin(np.pi / 2 * np.minimum(1, t / .022)) * np.where(t < L, 1 - .55 * u ** 1.5, .45 * np.exp(-(t - L) / .035)); vow = [("A", "@"), ("a", "A"), ("e", "@"), ("o", "A"), ("r", "@"), ("A", "o")][v % 6]
    x = V.speak(r, n, f0, env, [(0, vow[0]), (L, vow[1])], U(r, .96, 1.04), .24, .62, .12, .03); x /= np.abs(x).max(); after = V.hiss(r, n, np.exp(-((t - L - .05) / .06) ** 2), [(0, "A"), (L, "@")]); y = np.zeros(n); S.add(y, S.sat(x, 1.6), .028, .8); y += after / np.abs(after).max() * .16; S.add(y, thud(r, U(r, 72, 90), .09, .8, .2, 1.0), 0, .85); S.add(y, cloth(r, .22), .01, .5); return S.trim(close_room(S.hp(y, 50), .10))


@sound("body_fall", "foley", variants=5, punch=-24, pitch=.05, vary_db=1.0, prio=88)
def body_fall(r, v):
    """Knees, trunk, then the kit he carried."""
    n = N(1.25); x = np.zeros(n); a = U(r, .14, .24); S.add(x, thud(r, U(r, 88, 105), .07, .5, .2, .9), .001, .55); S.add(x, sole(r, .5, 1.1), .004, .25); S.add(x, thud(r, U(r, 58, 68), .14, .8, .35, 1.0), a, 1.0); S.add(x, cloth(r, .40), a - .05, .50); S.add(x, thud(r, U(r, 95, 120), .06, .5, .2, .8), a + U(r, .06, .12), .45); g = a + U(r, .05, .14)
    for k in range(int(r.integers(4, 7))):
        S.add(x, clack(r, U(r, .9, 2.0), .9, .85, 1.0, .24, U(r, 0, .7)), g, .50 * .72 ** k); g += U(r, .035, .13)
    return S.trim(close_room(S.hp(x, 45), .22))


# ------------------------------------------------------------------ pockets, bottles, bandages
def velcro(r, seconds, up=True):
    n = N(seconds); u = np.linspace(0, 1, n); rate = 260 + 520 * (u if up else 1 - u); ticks = S.grains(n, r, lambda q: 260 + 520 * q, lambda q: S.hp(S.white(N(.004), q), 1500, 1) * S.fall(N(.004), .003), 0, seconds, lambda q: 1.0); return S.bp(ticks, 700, 9000, 1) * np.sin(np.pi * u ** .8) ** .4 * (.7 + .3 * u) + S.rub(n, r, 1800, 7000, np.sin(np.pi * u) ** .5, 300, .9) * .25


def zipper(r, seconds, up=True):
    """Teeth passing one by one, faster and faster."""
    n = N(seconds); u = np.linspace(0, 1, n); f = (110 + 330 * np.sin(np.pi * u ** (.8 if up else 1.2)) ** .8); p = np.cumsum(f) / 48000; i = np.nonzero(np.diff(np.floor(p)) > 0)[0]; y = np.zeros(n); y[i] = r.uniform(.5, 1, len(i)); body = S.modal(N(.012), [2100, 3400, 5200, 7600], [.006, .005, .004, .003], [.6, 1, .8, .5]); y = S.conv(y, body)[:n]; return S.hp(y, 900, 1) / (np.abs(y).max() + 1e-9) * np.sin(np.pi * u) ** .35


@sound("pickup_ammo", "foley", variants=4, punch=-26, pitch=.05, vary_db=.6, prio=125)
def pickup_ammo(r, v):
    n = N(.60); x = np.zeros(n); S.add(x, cloth(r, .34), 0, .8); S.add(x, clack(r, 1.1, .6, .9, 1.0, .18, .5), .035, .75); S.add(x, clack(r, .8, .8, 1.0, .8, .16, .3), U(r, .11, .15), .55); x += S.grains(n, r, lambda u: 55 * (1 - u), lambda q: clack(q, U(q, .35, .5), 1.4, 1.3, .1, .09), .05, .36, lambda u: .30 * (1 - .5 * u)); S.add(x, clack(r, 1.2, .5, .7, 1.2, .16, .8), U(r, .26, .31), .6); return S.trim(close_room(x, .12))


@sound("pickup_item", "foley", variants=4, punch=-28, pitch=.06, vary_db=.6, prio=120)
def pickup_item(r, v):
    n = N(.42); x = np.zeros(n); S.add(x, cloth(r, .30), 0, 1.0); S.add(x, thud(r, U(r, 150, 210), .04, .3, .1, .6), .03, .5); S.add(x, clack(r, U(r, .6, .9), .4, .6, .9, .1, 1.0), .035, .42); S.add(x, cloth(r, .16, 1, 900, 6500), .16, .8); return S.trim(close_room(x, .10))


def can(r, n=.18, g=1.0):
    """Thin aluminium."""
    m = N(n); f = np.array([U(r, 980, 1180), U(r, 1500, 1750), U(r, 2300, 2700), U(r, 3300, 3900), U(r, 4700, 5600), U(r, 7000, 8300)]); return S.contact(S.modal(m, f, [.045, .040, .030, .024, .015, .01], [1, .8, .8, .6, .5, .3], r.uniform(0, 6, 6)), .16) * g


@sound("drink_open", "foley", variants=3, punch=-24, pitch=.03, prio=140)
def drink_open(r, v):
    n = N(1.15); t = T(n); x = np.zeros(n); S.add(x, can(r), 0, .30); S.add(x, crack(N(.05), r, .10, 2200, .010), .075, 1.0); S.add(x, can(r, .2), .075, .8); gas = S.svf(S.white(n, r), 3200 + 5200 * np.exp(-np.maximum(0, t - .08) / .07), .9, "bp") * np.where(t < .078, 0, np.minimum(1, (t - .078) / .004)) * (.9 * np.exp(-np.maximum(0, t - .08) / .055) + .16 * np.exp(-np.maximum(0, t - .08) / .30)); x += gas * 1.1; S.add(x, can(r), .20, .22); fizz = S.grains(n, r, lambda u: 420 * (1 - u) ** 1.4, lambda q: S.tone(np.full(N(.004), U(q, 5000, 11000))) * S.fall(N(.004), .003), .14, 1.1, lambda u: .16 * (1 - u)); return S.trim(close_room(S.hp(x + fizz, 250), .10))


@sound("drink_gulp", "foley", variants=2, punch=-26, pitch=.03, prio=140)
def drink_gulp(r, v):
    """Three swallows and the breath after."""
    n = N(1.95); x = np.zeros(n); at = .02
    for k in range(3):
        m = N(.17); t = T(m); f = U(r, 210, 250) * (1 + 1.1 * (t / .085) ** 1.6 * (t < .10) + 1.35 * (t >= .10)); g = S.tone(np.minimum(f, 620)) * np.sin(np.pi * np.clip(t / .115, 0, 1)) ** .7; g += .4 * S.tone(np.minimum(f, 620) * 2.03) * np.sin(np.pi * np.clip(t / .10, 0, 1)); S.add(x, g, at, .75); S.add(x, thud(r, 95, .06, .5, .15, .8), at + .015, .7); S.add(x, S.bp(S.white(N(.03), r), 900, 3800, 1) * S.fall(N(.03), .014), at + .108, .35); S.add(x, bubble(r, 420, 900), at + .13, .28); at += U(r, .30, .36)
    m = N(.60); u = np.linspace(0, 1, m); S.add(x, S.norm(V.hiss(r, m, np.sin(np.pi * u ** .55) ** 1.4, [(0, "a"), (.6, "A")], 1.0, (0, -2, -7, -12))), at + .12, .26); S.add(x, can(r, .16), at + .55, .20); return S.trim(close_room(S.hp(x, 70), .08))


@sound("medkit", "foley", variants=2, punch=-26, pitch=.02, prio=145)
def medkit(r, v):
    """Pouch, wrapper, injector (at 1.0 s), tape. As long as the action in the game: 2 seconds."""
    n = N(2.2); x = np.zeros(n); S.add(x, zipper(r, .26), .02, .45); S.add(x, cloth(r, .36), .20, .7)
    for t, g in ((.42, .5), (.47, .7), (.54, .45)):                                                              # foil wrapper
        m = N(.10); S.add(x, S.grains(m, r, lambda u: 500 * (1 - u) + 100, lambda q: chip(q, 2500, 9000, .004), 0, .09, lambda u: 1.0), t, g * .6)
    S.add(x, velcro(r, .14), .62, .28); S.add(x, clack(r, .55, .5, 1.0, .6, .1, .7), .96, .8); m = N(.26); S.add(x, S.bp(S.white(m, r), 2600, 11000, 1) * S.swell(m, .008, .20), .975, .30); S.add(x, clack(r, .5, .5, 1.1, .4, .1, .7), 1.16, .5)
    n2 = N(.28); u = np.linspace(0, 1, n2); tape = S.rub(n2, r, 900, 6500, np.minimum(1, u * 9) * (1 - u ** 8), 420, .95); S.add(x, tape / np.abs(tape).max(), 1.30, .48); S.add(x, thud(r, 160, .04, .3, .1, 1.0), 1.66, .45); S.add(x, thud(r, 170, .04, .3, .1, 1.0), 1.79, .40); S.add(x, cloth(r, .22), 1.72, .5); return S.trim(close_room(S.hp(x, 80), .10))


@sound("plate_on", "foley", variants=2, punch=-24, pitch=.03, prio=145)
def plate_on(r, v):
    """Ceramic plate slides into its pocket, flap closed over it."""
    n = N(1.35); x = np.zeros(n); S.add(x, velcro(r, .20), 0, .42); m = N(.32); S.add(x, S.rub(m, r, 350, 3200, np.linspace(.2, 1, m) ** 1.2, 60, .6) / 3, .26, .85); f, t60, a = S.modes(r, 9, 520, 4200, .050, .016, -2.0); k = N(.2); hit = S.contact(S.modal(k, f, t60, a), .4); S.add(x, hit / np.abs(hit).max(), .575, .9); S.add(x, thud(r, 105, .09, .5, .2, .8), .575, .9); S.add(x, velcro(r, .10, False), .76, .22)
    for t in (.92, 1.08):
        S.add(x, thud(r, U(r, 125, 150), .055, .4, .15, 1.0), t, .75); S.add(x, cloth(r, .10), t, .6)
    return S.trim(close_room(S.hp(x, 60), .13))


@sound("plate_break", "foley", variants=4, punch=-15.5, pitch=.04, vary_db=.4, prio=190)
def plate_break(r, v):
    """The plate gives: a hard ceramic crack, then crumbs."""
    n = N(.85); x = np.zeros(n); f, t60, a = S.modes(r, 18, 640, 9000, .075, .014, -1.2, 1.1); shell = S.contact(S.modal(N(.3), f, t60, a), .06); S.add(x, shell / np.abs(shell).max(), 0, .9); S.add(x, crack(N(.08), r, .12, 1800, .016), 0, 1.0); S.add(x, crack(N(.08), r, .09, 2600, .010), U(r, .016, .028), .6); S.add(x, thud(r, 88, .10, .9, .25, 1.0), .001, .9)
    x += S.grains(n, r, lambda u: 110 * (1 - u) ** 1.8, lambda q: chip(q, 1500, 7000, .022), .05, .72, lambda u: .28 * (1 - u) ** .6); return S.trim(close_room(S.sat(S.match(S.hp(x, 60), [(70, -9), (120, -2), (250, -4), (500, -4), (1000, -1), (2000, 0), (4000, -1), (8000, -6), (14000, -14)], 7), 1.3), .16))


# ------------------------------------------------------------------ shopping carts
def cage(r, n, g=1.0, hard=1.0):
    """Wire basket, struck once: dozens of thin rods, jangling."""
    f = np.sort(np.concatenate([U(r, 240, 330) * np.array([1, 1.47, 2.1]), 520 * (15.0) ** r.random(38)])); t60 = .34 * (f / 500) ** -.42 * r.uniform(.5, 1.5, len(f)); a = r.uniform(.15, 1, len(f)) * db(-2.2 * np.log2(f / 300)) * r.choice([-1, 1], len(f)); return S.norm(S.contact(S.modal(n, f, t60, a, r.uniform(0, 6, len(f))), .45 / hard)) * g


@sound("cart_crash", "foley", variants=5, punch=-15, pitch=.05, vary_db=.6, prio=160)
def cart_crash(r, v):
    n = N(1.5); x = np.zeros(n); S.add(x, thud(r, U(r, 78, 95), .13, .8, .35, 1.0), 0, 1.0); S.add(x, cage(r, N(.9), 1.0, 1.6), 0, .9); S.add(x, crack(N(.06), r, .18, 1300, .010), 0, .55); t = U(r, .035, .06); g = .62
    for _ in range(int(r.integers(5, 9))):
        S.add(x, cage(r, N(.6), 1, U(r, .8, 1.6)), t, g * U(r, .5, 1)); t += U(r, .03, .12); g *= .80
    for _ in range(3):
        S.add(x, imp_cardboard(r, v), U(r, .02, .32), .30)
    S.add(x, clack(r, 2.2, 1.0, .8, 1.2, .3), U(r, .20, .34), .35); return S.trim(close_room(S.sat(S.match(S.hp(x, 45), [(60, -9), (110, -2), (220, -2), (450, -1), (900, 0), (1800, -1), (3600, -3), (7200, -9), (13000, -18)], 7), 1.7), .24))


@sound("cart_grab", "foley", variants=4, punch=-26, pitch=.05, vary_db=.8, prio=115)
def cart_grab(r, v):
    n = N(.7); x = np.zeros(n); S.add(x, thud(r, 170, .04, .3, .12, .8), 0, .5); S.add(x, cage(r, N(.5), 1, .7), .004, .40); S.add(x, cage(r, N(.4), 1, .6), U(r, .08, .13), .22); S.add(x, cloth(r, .25), 0, .5); return S.trim(close_room(S.hp(x, 80), .15))


@sound("cart_roll_loop", "foley", lufs=-29, prio=95, loop=True)
def cart_roll(r, v):
    """Four small wheels, one of them flat, under an empty basket. At 2 m/s; the game bends pitch and level with speed."""
    n = N(4.0); m = n + N(.6); t = T(m); wheel = 9.0; rum = S.bp(S.white(m, r), 75, 420, 1) * (1 + .35 * np.sin(S.TAU * wheel * t) + .25 * S.smooth_noise(m, r, 30)); hiss = S.bp(S.white(m, r), 900, 4200, 1) * (1 + .3 * np.sin(S.TAU * wheel * t + 1)) * .16; x = S.loop_blend(rum + hiss, n, .5)
    j = np.zeros(m); k = 0.0
    while k < 4.0:                                                                                          # flat spot and floor joints shake the basket
        S.add(j, cage(r, N(.45), 1, U(r, .5, 1.3)), k, U(r, .05, .16)); S.add(j, thud(r, U(r, 120, 180), .03, .3, .08, 1), k, U(r, .1, .35)); k += 1 / wheel
    j += S.grains(m, r, 26, lambda q: cage(q, N(.25), 1, U(q, .5, 1.5)), 0, 4.0, lambda u: .10); return S.unit(x) * .085 + S.fold(j, n) * .95


@sound("cart_squeak", "foley", variants=6, punch=-28, pitch=.05, vary_db=2.0, prio=85)
def cart_squeak(r, v):
    """A dry bearing."""
    n = N(U(r, .16, .36)); u = np.linspace(0, 1, n); f0 = U(r, 1150, 2100); f = f0 * (1 + U(r, .06, .22) * np.sin(np.pi * u ** U(r, .6, 1.5)) + .008 * S.smooth_noise(n, r, 60)); x = S.tone(f) + .55 * S.tone(f * 2.004) + .38 * S.tone(f * 3.01) + .20 * S.tone(f * 4.02) + .1 * S.tone(f * 5.03); x *= np.sin(np.pi * u ** .8) ** 1.1 * np.maximum(.2, 1 + .35 * S.smooth_noise(n, r, 38)); x += S.svf(S.white(n, r), f, 12, "bp") * np.sin(np.pi * u) * .5; return S.trim(close_room(S.fades(x, .006, .02), .20))


# ------------------------------------------------------------------ ropes, brass, machines you can use
@sound("rope_drop", "foley", variants=3, punch=-20, pitch=.04, vary_db=.5, prio=175)
def rope_drop(r, v):
    """Forty millimeters of braided rope thrown from the roof: it hisses down for a second and slaps the floor."""
    n = N(2.1); t = T(n); hit = 1.12; e = np.where(t < hit, (t / hit) ** 1.6, 0); w = 5 + 9 * t; x = S.svf(S.white(n, r), 420 + 1500 * (t / hit) ** 1.3, 1.1, "bp") * e * (1 + .65 * np.sin(S.TAU * np.cumsum(w) / 48000)) * .9; S.add(x, thud(r, 66, .16, .8, .4, 1.0), hit, 1.6)
    k, g = hit, 1.0
    for _ in range(9):
        m = N(.12); s = S.svf(S.white(m, r), 500 + 2600 * np.exp(-T(m) / .012), .8, "lp") * S.fall(m, .06); S.add(x, s / np.abs(s).max(), k, 1.2 * g); S.add(x, thud(r, U(r, 100, 170), .05, .4, .15, .9), k, .7 * g); k += U(r, .025, .11); g *= .76
    return S.trim(close_room(S.hp(x, 45), .30))


@sound("rope_slide", "foley", variants=3, punch=-26, pitch=.05, vary_db=.8, prio=110)
def rope_slide(r, v):
    """Gloves braking on the rope."""
    n = N(1.5); t = T(n); e = np.interp(t, [0, .08, .9, 1.15, 1.35], [0, .7, 1, .8, 0]); f = 900 + 1500 * np.interp(t, [0, .7, 1.3], [0, 1, .5]); x = S.svf(S.white(n, r), f, 1.4, "bp") * e * (1 + .4 * np.sin(S.TAU * np.cumsum(38 + 30 * e) / 48000)) + S.rub(n, r, 2500, 8000, e, 90, .8) * .18; [S.add(x, gear(r, v), U(r, 0, 1.0), .5) for _ in range(3)]; return S.trim(close_room(S.hp(x, 150), .20))


register("case_brass", lambda r, v: S.trim(close_room(case_drop(r, r.uniform(.9, 1.1)), .20)), "foley", variants=8, punch=-33.5, pitch=.10, vary_db=2.0, prio=45)
register("case_big", lambda r, v: S.trim(close_room(case_drop(r, r.uniform(1.6, 1.9)), .20)), "foley", variants=4, punch=-31, pitch=.08, vary_db=1.5, prio=48)
register("case_shell", lambda r, v: S.trim(close_room(shell_drop(r), .20)), "foley", variants=5, punch=-32, pitch=.08, vary_db=1.5, prio=48)


@sound("vending", "foley", variants=1, punch=-23, prio=130)
def vending(r, v):
    """Keypad, spiral motor, and a can dropping into the tray."""
    n = N(2.2); x = np.zeros(n); t = T(n); [S.add(x, clack(r, .45, .4, .8, .7, .1, 1.0), a, .5) for a in (0, .13)]; go = np.interp(t, [.30, .36, 1.02, 1.10], [0, 1, 1, 0]); f = 96 * np.interp(t, [.30, .45, 1.1], [.6, 1, .9]); x += np.tanh(2 * S.saw(f)) * go * .10 + S.svf(S.saw(f * 11), 1300, 3, "bp") * go * .10 + S.bp(S.white(n, r), 300, 2500, 1) * go * .05
    at, g = 1.16, 1.0
    for d in (.0, .10, .07, .045, .03):
        at += d; S.add(x, can(r, .25), at, .9 * g); S.add(x, thud(r, 130, .07, .5, .2, 1.0), at, 1.0 * g); S.add(x, clack(r, 2.0, .8, .6, 1.2, .25), at, .35 * g); g *= .62
    return S.trim(close_room(S.hp(x, 60), .18))


@sound("claw_run", "foley", variants=1, punch=-25, prio=130)
def claw_run(r, v):
    """The claw machine at work for its three seconds: gantry, cable down, grab, up, over, drop into the chute."""
    n = N(3.4); x = np.zeros(n); t = T(n)
    for a, b, f in ((.05, .75, 150), (.85, 1.35, 205), (1.60, 2.15, 175), (2.20, 2.70, 150)):
        go = np.interp(t, [a, a + .05, b - .05, b], [0, 1, 1, 0]); fr = f * (1 + .04 * S.smooth_noise(n, r, 6)) * (.7 + .3 * go); x += (np.tanh(2.5 * S.saw(fr)) * .10 + S.svf(S.saw(fr * 7), 2100, 4, "bp") * .16 + S.bp(S.white(n, r), 700, 3800, 1) * .05) * go; S.add(x, clack(r, .8, .6, .8, .8, .14, .5), a, .5); S.add(x, clack(r, 1.0, .6, .8, 1.0, .14, .4), b, .6)
    S.add(x, clack(r, 1.1, 1.3, 1.0, .8, .25), 1.44, .8); S.add(x, clack(r, .8, 1.3, 1.1, .5, .25), 1.50, .5); at = 2.78
    for g in (1, .7, .45, .3):
        S.add(x, thud(r, U(r, 120, 160), .06, .5, .18, 1.0), at, g); S.add(x, clack(r, 1.6, .5, .6, 1.3, .2, .9), at, .7 * g); at += U(r, .06, .12)
    return S.trim(close_room(S.hp(x, 70), .16))


@sound("tune", "foley", variants=2, punch=-22, pitch=.02, prio=140)
def tune(r, v):
    """Tune-up bench: ratchet, driver, a part seated with a tap."""
    n = N(1.9); x = np.zeros(n); at = .02
    for k in range(7):
        S.add(x, clack(r, .45, .7, 1.1, .4, .08), at, .50); at += .050 - .003 * k
    t = T(n); go = np.interp(t, [.46, .52, .95, 1.02], [0, 1, 1, 0]); f = 310 * np.interp(t, [.46, .60, .92, 1.02], [.4, 1, .93, .5]); x += (np.tanh(2 * S.saw(f)) * .15 + S.svf(S.white(n, r), f * 9, 4, "bp") * .16 + S.svf(S.saw(f * 6.02), 3000, 2.5, "bp") * .16) * go; S.add(x, clack(r, 1.4, .8, .9, 1.0, .2), 1.18, .9); S.add(x, clack(r, 1.9, 1.1, .9, 1.2, .3), 1.40, 1.0); S.add(x, slide(r, .10, 1500, 8000, "in"), 1.31, .25); return S.trim(close_room(S.hp(x, 70), .15))

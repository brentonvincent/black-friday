"""The two launchers, the riot shield and the knife.
Clearance (bazooka): one big rocket out of an open tube, an event. Free Delivery (launcher): four small ones, quick and sharp. Both kick to the front and to the back at once,
the motor takes over while the rocket already leaves, `rocket_loop` flies with it, and the blast is one of two of their own. The shield is clear plastic on a forearm: dull, never ringing
like the steel shields of the enemies. The knife is an arm, a body and a heavy blade, not a whistle."""
import numpy as np
from recipes import sound, register
import synth as S
from synth import N, T, db
from guns import GUNS, clack, slide, spring, cloth, close_room, near_ir, seq, tail, far
from impacts import boom, crack, chip
from creatures import steady
from foley import thud

U = lambda r, a, b: r.uniform(a, b)


# ------------------------------------------------------------------ the launch
# ms, jet, thump, color, tail, far: as in guns.GUNS, for the answer of the hall. pipe: lowest note of the open tube in Hz and how long it rings. gas: (level, t60, top Hz) of what leaves at the back.
# motor: (level, second at which it burns, t60, center Hz). speed: m/s of the rocket, it gets quieter and duller as it leaves
GUNS["bazooka"] = dict(ms=1.75, jet=(1.1, .42, 700), thump=(118, 34, .060, .36, 1.0), pipe=(143, .16), gas=(1.0, .80, 7600), motor=(.70, .055, 2.0, 620), speed=45, drive=3.4, len=1.55, tail=(-12, 1.45), punch=-7.8, near=(18, .11, .22, 7500), far=(190, 1700),
                       color=[(25, -13), (40, -3), (63, 0), (100, 0), (160, -1), (250, -2), (400, -2.5), (630, -3), (1000, -4), (1600, -5), (2500, -7), (4000, -9.5), (6300, -13), (10000, -18), (16000, -26)])
GUNS["launcher"] = dict(ms=.85, jet=(.95, .18, 1500), thump=(178, 62, .026, .13, .85), pipe=(372, .085), gas=(.72, .28, 9000), motor=(.40, .020, .60, 1300), speed=55, drive=3.0, len=.82, tail=(-14, .95), punch=-10.6, near=(14, .07, .12, 9000), far=(330, 2500),
                        color=[(40, -15), (63, -6), (100, -1.5), (160, 0), (250, -1), (400, -.5), (630, -1.5), (1000, -2), (1600, -2.5), (2500, -3.5), (4000, -5.5), (6300, -9), (10000, -14), (16000, -22)])


def launch(r, g):
    """Charge, tube, gas out of the back, motor. Stereo: the kick in the middle, the gas around the shooter."""
    p = GUNS[g]; n = N(p["len"]); t = T(n); v = lambda a: 1 + a * r.uniform(-1, 1); ms = p["ms"] * v(.06)
    edge = S.blast(n, ms, .0004) * 1.0 + S.blast(n, ms * 1.8, .0004 + ms * .0034) * -.42 + S.blast(n, ms * .9, .0004 + ms * .0072) * .24
    f0, f1, gl, tt, tl = p["thump"]; kick = S.tone((f1 + (f0 - f1) * np.exp(-t / gl)) * v(.04), .25) * S.fall(n, tt) * np.minimum(1, t / .0014) * tl
    hz, ring = p["pipe"]; puff = S.white(n, r) * S.fall(n, ring * .8) * np.minimum(1, t / .001); pipe = np.zeros(n)                                       # air column of a tube that is open at both ends: every overtone, each a little shorter
    for k in range(1, 8):
        z = S.svf(puff, hz * k * v(.012), 9 + 2 * k, "bp"); pipe += z / (np.abs(z).max() + 1e-9) * k ** -.75
    pipe *= S.fall(n, ring * 2.2)
    steel = S.contact(S.modal(n, S.plate(hz * 3.1, 2.4, 14) * v(.01), ring * .9 * np.arange(1, 15) ** -.45, r.uniform(.3, 1, 14) * db(-1.3 * np.arange(14)), r.uniform(0, 6, 14)), .10)
    lvl, at, mt, mc = p["motor"]; late = np.maximum(0, t - at); d = late * p["speed"]; gone = 1 / (1 + d * .055); burn = np.minimum(1, late / .055) * gone * S.fall(n, mt, at) ** .35 * (t >= at)
    tear = np.maximum(.35, .85 + .34 * S.smooth_noise(n, r, 170)) * np.maximum(.5, 1 + .16 * S.smooth_noise(n, r, 13)); motor = S.svf(S.white(n, r), np.clip(mc * 6 * gone ** 1.4, 420, 9000), .75, "lp"); motor = S.hp(motor, 130, 2) + S.svf(S.white(n, r), np.clip(mc * (.55 + .45 * gone), 200, 4000), 1.6, "bp") * .9; motor = motor * tear * burn; motor /= np.abs(motor).max() + 1e-9
    gl_, gt, top = p["gas"]; out = np.zeros((n, 2))
    for c in range(2):
        gas = S.svf(S.white(n, r), 240 + top * np.exp(-t / (gt * .13)), .8, "lp") * S.fall(n, gt) * np.minimum(1, t / .0009) * np.maximum(.15, 1 + .45 * S.smooth_noise(n, r, 75) + .30 * S.smooth_noise(n, r, 12)); out[:, c] = gas / np.abs(gas).max() * gl_ * .95
    mid = edge * 1.45 + kick * 1.05 + pipe / np.abs(pipe).max() * .55 + steel / np.abs(steel).max() * .16; x = out + mid[:, None]
    ta, sec, t60, hz2 = p["near"]; y = S.conv(x.mean(1), near_ir(r, ta, sec, t60, hz2))[:n] * .55 + x; y = S.match(S.hp(y, 26, 2), p["color"], 9); y /= np.abs(y).max(); y = S.sat(y, p["drive"], .03); y = S.compress(y, -13, 3.0, .0015, .11); y /= np.abs(y).max()
    fly = S.stereo(motor, r, .35, 7) * lvl; cut = np.cos(np.pi / 2 * np.clip((t - p["len"] * .30) / (p["len"] * .70), 0, 1)) ** 2; y = S.mul(y, cut) + S.mul(fly, np.cos(np.pi / 2 * np.clip((t - p["len"] * .55) / (p["len"] * .45), 0, 1)) ** 2)
    if g == "bazooka":                                                                         # what lay on the shelves behind comes down
        y += S.grains(n, r, lambda u: 70 * u ** .5 * (1 - u) ** 1.5 * 2.6, lambda q: chip(q, 700, 4200, .018), .12, p["len"] * .9, lambda u: .055 * (1 - u) ** .7, 2)
    else:                                                                                      # the empty pack answers with a short plastic knock
        S.add(y, clack(r, 1.7, .25, .8, 1.1, .16, .8), .030, .16)
    return S.limit(S.norm(y, 1.18), .96, .0007, .04)


register("bazooka_fire", lambda r, v: launch(r, "bazooka"), "launchers", variants=3, punch=GUNS["bazooka"]["punch"], pitch=.015, vary_db=.3, prio=215)
register("bazooka_tail", lambda r, v: tail(r, "bazooka"), "launchers", variants=1, punch=GUNS["bazooka"]["punch"] - 12.5, pitch=.02, prio=140, half=True)
register("bazooka_far", lambda r, v: far(r, "bazooka"), "launchers", variants=2, punch=-9.0, pitch=.03, vary_db=.6, prio=170, half=True)
register("launcher_fire", lambda r, v: launch(r, "launcher"), "launchers", variants=4, punch=GUNS["launcher"]["punch"], pitch=.02, vary_db=.4, prio=200)
register("launcher_tail", lambda r, v: tail(r, "launcher"), "launchers", variants=2, punch=GUNS["launcher"]["punch"] - 14, pitch=.02, vary_db=.4, prio=130, half=True)
register("launcher_far", lambda r, v: far(r, "launcher"), "launchers", variants=2, punch=-12.0, pitch=.03, vary_db=.6, prio=150, half=True)


# ------------------------------------------------------------------ in the hands: big, hollow, with a latch
def tube_knock(r, size=2.2, hz=150, n=.30):
    """Something set against a wide steel tube: the knock and the air inside."""
    m = N(n); f = hz * np.arange(1, 7) * (1 + .01 * r.standard_normal(6)); air = S.contact(S.modal(m, f, .12 / np.arange(1, 7) ** .5, np.arange(1, 7) ** -1.1, r.uniform(0, 6, 6)), .6); return S.norm(clack(r, size, .55, .75, 1.3, n, .15) + S.norm(air) * .55, 1)


@sound("bazooka_dry", "launchers", variants=2, punch=-29, pitch=.03, prio=150)
def bazooka_dry(r, v):
    return seq(r, .42, [(0, clack(r, .9, .6, 1.0, .5, .14, .2), .55), (.024, clack(r, 1.7, .5, .8, 1.1, .2, .3), 1.0), (.030, tube_knock(r, 1.4, 143), .35)], .14, .02)


@sound("bazooka_mag_out", "launchers", variants=1, punch=-26, pitch=.03, prio=150)
def bazooka_mag_out(r, v):
    """The latch at the muzzle opens, a rocket comes out of its sling."""
    return seq(r, .95, [(0, clack(r, 1.0, .8, 1.1, .5, .14), .7), (.055, clack(r, 1.6, .7, .8, 1.0, .2, .2), .8), (.20, cloth(r, .42, 1.0, 260, 3200), 1.5), (.44, slide(r, .14, 500, 3600, "out", 60), .28), (.60, clack(r, 1.1, .4, .8, .9, .16, .6), .42)], .16, .10)


@sound("bazooka_mag_in", "launchers", variants=2, punch=-22, pitch=.025, vary_db=.4, prio=160)
def bazooka_mag_in(r, v):
    """Fins meet the rim, the rocket scrapes home, a heavy stop."""
    return seq(r, 1.0, [(0, tube_knock(r, 1.3, 190), .45), (.045, slide(r, .30, 380, 3400, "in", 46), .62), (.050, S.svf(S.white(N(.30), r), np.linspace(210, 420, N(.30)), 5, "bp") * np.linspace(.2, 1, N(.30)) * .8, .40), (.350, tube_knock(r, 3.0, 120, .42), 1.0), (.352, thud(r, 72, .13, .8, .3, .6), .85), (.375, clack(r, 1.2, .9, 1.1, .5, .18), .42)], .18, .07)


@sound("bazooka_bolt", "launchers", variants=1, punch=-23, pitch=.025, prio=150)
def bazooka_bolt(r, v):
    """A slap on the tube, the latch snaps shut."""
    return seq(r, .6, [(0, thud(r, 150, .05, .5, .14, 1.0), .35), (.10, slide(r, .04, 900, 5200, "in"), .3), (.138, clack(r, 2.0, .9, 1.0, 1.1, .26), 1.0), (.150, tube_knock(r, 1.8, 143), .4)], .16, .05)


@sound("launcher_dry", "launchers", variants=2, punch=-30, pitch=.03, prio=150)
def launcher_dry(r, v):
    return seq(r, .32, [(0, clack(r, .7, .6, 1.1, .4, .12, .4), .5), (.018, clack(r, 1.2, .4, .9, .9, .16, .6), 1.0)], .14, .02)


@sound("launcher_mag_out", "launchers", variants=2, punch=-24, pitch=.03, vary_db=.4, prio=150)
def launcher_mag_out(r, v):
    """Lever, the empty pack of four slides off its rail and hits the floor."""
    x = [(0, clack(r, 1.1, .7, 1.0, .7, .16, .3), .75), (.05, slide(r, .15, 520, 4300, "out", 60), .48), (.20, clack(r, 1.5, .3, .8, 1.1, .18, .8), .55)]
    for k, t in enumerate((.62, .74, .81)):
        x += [(t, clack(r, 2.6 - .5 * k, .25, .7, 1.4, .22, .9), (.85, .40, .18)[k]), (t, thud(r, 118 + 22 * k, .07, .5, .16, .8), (.6, .25, .1)[k])]
    return seq(r, 1.05, x, .18, .06)


@sound("launcher_mag_in", "launchers", variants=2, punch=-22.5, pitch=.025, vary_db=.4, prio=160)
def launcher_mag_in(r, v):
    """A full pack of four: rails find each other, four rockets settle, the lock bites twice."""
    x = [(0, clack(r, 1.4, .4, .8, 1.1, .18, .7), .55), (.05, slide(r, .16, 480, 4200, "in", 55), .52), (.205, clack(r, 2.6, .5, .85, 1.4, .3, .45), 1.0), (.207, thud(r, 92, .09, .7, .2, .6), .7)]
    x += [(.225 + .022 * k * U(r, .7, 1.3), clack(r, U(r, .6, .9), .5, .9, .6, .1, .3), .20) for k in range(4)]
    return seq(r, .8, x + [(.36, clack(r, 1.3, .9, 1.05, .8, .2), .62)], .17, .06)


@sound("launcher_bolt", "launchers", variants=1, punch=-24, pitch=.03, prio=150)
def launcher_bolt(r, v):
    return seq(r, .42, [(0, slide(r, .05, 800, 5200, "in"), .35), (.048, clack(r, 1.6, .7, 1.0, 1.0, .22, .25), 1.0), (.062, clack(r, .7, .9, 1.2, .3, .1), .4)], .16, .05)


# ------------------------------------------------------------------ in flight
@sound("rocket_loop", "launchers", lufs=-15.5, prio=205, loop=True)
def rocket_loop(r, v):
    """A burning motor: torn gas that crackles, a throat that whistles a little, never the same twice in its two seconds."""
    L = 2.2; n = N(L); m = n + N(.4); tear = np.maximum(.10, .60 + .80 * S.smooth_noise(m, r, 115)); slow = np.maximum(.5, 1 + .18 * S.smooth_noise(m, r, 9)); roar = S.shaped(m, r, [(50, -13), (110, -3), (240, 0), (600, -1), (1300, -4), (2800, -9), (6000, -16), (12000, -28)]) * tear * slow
    pops = S.hp(S.white(m, r), 900, 1) * np.maximum(0, np.abs(S.smooth_noise(m, r, 210)) - 1.15) * 1.5; x = S.loop_blend(roar + pops * .55, n, .35); x /= np.abs(x).max()
    w = S.loop_noise_curve(n, r, 24) * .022; whistle = np.zeros(n)
    for hz, a in ((1390, .026), (2085, .016), (3120, .008)):
        whistle += np.sin(S.TAU * np.cumsum(steady(L, hz) * (1 + w - w.mean())) / 48000 + U(r, 0, 6)) * a
    air = S.loop_blend(S.svf(S.white(m, r), 2600, 1.4, "bp"), n, .35); x = x + whistle * (1 + .5 * S.loop_noise_curve(n, r, 60)) + air / np.abs(air).max() * .16; y = S.sat(np.concatenate([x, x]) / np.abs(x).max(), 2.2)[n:]; return S.hp(np.concatenate([y, y]), 45, 2)[n:]


# ------------------------------------------------------------------ the two blasts
def sheet_fall(r):
    """A ceiling tile, a sign or a lamp frame reaching the floor: a tin slap that dances once or twice."""
    n = N(.55); y = np.zeros(n); f = S.plate(U(r, 190, 420), U(r, 1.4, 2.6), 16) * (1 + .015 * r.standard_normal(16)); t, g = 0.0, 1.0
    for _ in range(int(r.integers(2, 5))):
        k = N(.30); x = S.contact(S.modal(k, f, U(r, .08, .17) * (f / f[0]) ** -.5, r.uniform(.25, 1, 16) * db(-1.0 * np.arange(16)), r.uniform(0, 6, 16)), .22); S.add(y, x / np.abs(x).max() + crack(k, r, .15, 1300, .010) * .5, t, g); t += U(r, .05, .13); g *= U(r, .3, .6)
    return S.norm(y, 1)


@sound("explosion_rocket", "launchers", variants=3, punch=-4.6, pitch=.04, vary_db=.3, prio=250)
def explosion_rocket(r, v):
    """The big one: the shock, the roof throwing it back, a long low body, then the ceiling letting go of what hung there."""
    sec = 3.39; x = boom(r, sec, U(r, 4.6, 5.6), (96, 27, .085, .80), 130, [(25, -5), (40, 1), (63, 1), (100, 0), (160, -2), (250, -3), (400, -4), (630, -5), (1000, -6.5), (1600, -8), (2500, -10), (4000, -13), (6300, -16), (10000, -21), (16000, -29)], 1.2, -6, 3.2, 1.25); n = len(x); t = T(n)
    roof = S.lp(S.blast(n, 5.5, .047) * .30 + S.blast(n, 8, .083) * -.16, 1500, 1); x = x + roof[:, None]
    for _ in range(int(r.integers(5, 8))):
        S.add(x, sheet_fall(r), U(r, .85, 2.7), U(r, .035, .085), U(r, -.8, .8))
    dust = S.bp(S.white(n, r), 2300, 9000, 1) * np.where(t < .55, 0, S.swell(n, .35, 2.6)) * np.maximum(.3, 1 + .25 * S.smooth_noise(n, r, 6)); x += np.stack([dust, S.shift(dust, .009)], 1) * .010; return S.limit(S.fades(S.norm(x, 1.15), 0, .5), .97, .0008, .05)


@sound("explosion_small", "launchers", variants=4, punch=-7.0, pitch=.05, vary_db=.4, prio=235)
def explosion_small(r, v):
    """The small one: over before the next one arrives. More edge, less belly."""
    x = boom(r, 1.7, U(r, 1.3, 1.8), (168, 52, .040, .25), 65, [(40, -9), (63, -2), (100, 0), (160, 0), (250, -1), (400, -1.5), (630, -2), (1000, -2.5), (1600, -3), (2500, -4.5), (4000, -7), (6300, -10), (10000, -15), (16000, -23)], .7, -10.5, 3.0, .50); n = len(x); k = crack(n, r, .35, 2200, .045); x = x + k[:, None] * .30; return S.limit(S.norm(x, 1.12), .97, .0006, .04)


# ------------------------------------------------------------------ the riot shield in a player's hands
def panel(r, n, f0=88, t60=.085, soft=.38):
    """Half a square meter of clear plastic, four millimeters thick, held by an arm: a low flap and a dull clack, no note."""
    f = S.plate(f0 * U(r, .93, 1.08), 1.85, 30) * (1 + .02 * r.standard_normal(30)); return S.norm(S.contact(S.modal(n, f, t60 * (f / f[0]) ** -.42, r.uniform(.3, 1, 30) * db(-.42 * np.arange(30)), r.uniform(0, 6, 30)), soft), 1)


@sound("shield_hit", "launchers", variants=6, punch=-17, pitch=.05, vary_db=.8, prio=195)
def shield_hit(r, v):
    """A bullet stops a hand's width in front of your face."""
    n = N(.42); x = panel(r, n); y = np.zeros(n); S.add(y, clack(r, U(r, 1.7, 2.3), .12, .55, 1.3, .20, 1.0), 0, .75); S.add(y, crack(N(.08), r, .16, 1100, .009), 0, .60); S.add(y, thud(r, U(r, 78, 92), .085, .9, .2, .7), .0006, .95); S.add(y, S.svf(S.white(N(.12), r), U(r, 420, 560), 1.6, "bp") * S.fall(N(.12), .045), .001, .9)
    x = x + y; x += S.grains(n, r, lambda u: 45 * (1 - u) ** 2, lambda q: chip(q, 900, 3600, .010), .02, .34, lambda u: .13 * (1 - u)); z = S.conv(x, near_ir(r, 7, .04, .05, 5200)).mean(1)[:n] * .4 + x; z = S.match(S.hp(z, 48, 2), [(60, -7), (100, -1), (180, 0), (350, 0), (700, -2), (1400, -5), (2800, -8.5), (5600, -14), (11000, -24)], 9); return S.trim(S.sat(z / np.abs(z).max(), 2.0))


def splinter(r):
    """A piece of plastic on a concrete floor: it hops, flat and quick."""
    n = N(.42); y = np.zeros(n); size = r.random() ** 1.6; f = np.sort(r.uniform(420, 1500, 7) * (1.9 - size)); t, g = 0.0, 1.0
    for _ in range(int(r.integers(2, 6))):
        k = N(.07); x = S.contact(S.modal(k, f, (.022 + .022 * size) * r.uniform(.6, 1.3, 7), r.uniform(.3, 1, 7), r.uniform(0, 6, 7)), U(r, .10, .30)); S.add(y, x / (np.abs(x).max() + 1e-9), t, g); t += U(r, .025, .10); g *= U(r, .4, .75)
    return y


@sound("shield_break", "launchers", variants=3, punch=-10.5, pitch=.03, vary_db=.3, prio=235)
def shield_break(r, v):
    """It gives way: a deep crack, the split runs through the panel, two halves and a handful of pieces fall."""
    n = N(1.75); t = T(n); x = np.zeros((n, 2)); y = np.zeros(n)
    for at, g in ((0, 1.0), (U(r, .018, .026), .65), (U(r, .046, .060), .85), (U(r, .085, .11), .45)):
        k = N(.30); S.add(y, panel(r, k, U(r, 120, 190), .10, .12) * .8 + crack(k, r, .20, 1500, .022) * 1.0 + S.svf(S.white(k, r), U(r, 700, 1300), 1.3, "bp") * S.fall(k, .05) * 1.0, at, g)
    split = S.grains(n, r, lambda u: 700 * (1 - u) ** 2.5, lambda q: chip(q, 1100, 6500, .010), 0, .22, lambda u: .45 * (1 - u)); y += split; S.add(y, thud(r, 66, .20, 1.0, .4, .7), .001, 1.05); x += y[:, None]
    for at, g, hz in ((U(r, .40, .46), .42, 105), (U(r, .52, .62), .30, 140)):                          # the two big halves
        k = N(.45); S.add(x, panel(r, k, hz, .12, .30) + thud(r, hz * .9, .08, .5, .45, .7)[:k] * .6, at, g, U(r, -.6, .6)); S.add(x, panel(r, k, hz * 1.2, .08, .30), at + U(r, .09, .15), g * .45, U(r, -.6, .6))
    x += S.grains(n, r, lambda u: 60 * np.exp(-((u - .22) / .24) ** 2), splinter, .16, 1.45, lambda u: .26 * (1 - .7 * u), 2); z = S.conv(x.mean(1), near_ir(r, 10, .07, .10, 8000))[:n] * .35 + x; z = S.match(S.hp(z, 45, 2), [(50, -7), (90, -1), (180, 0), (360, -1), (720, -1), (1400, -1), (2800, -3), (5600, -7), (11000, -15)], 8); z = S.compress(z / np.abs(z).max(), -17, 2.6, .001, .09); return S.limit(S.fades(S.norm(z, 1.1), 0, .3), .96)


@sound("shield_crack", "launchers", variants=2, punch=-13.5, pitch=.03, vary_db=.3, prio=220)
def shield_crack(r, v):
    """A line runs through the panel: two snaps and a short, dry tearing. The sign that it will not hold much longer."""
    n = N(.50); y = np.zeros(n)
    for at, g in ((0, 1.0), (U(r, .030, .045), .7), (U(r, .085, .110), .35)):
        k = N(.18); S.add(y, crack(k, r, .16, 1700, .016) + panel(r, k, U(r, 170, 260), .07, .10) * .55 + S.svf(S.white(k, r), U(r, 1300, 2200), 1.5, "bp") * S.fall(k, .035) * .9, at, g)
    y += S.grains(n, r, lambda u: 620 * (1 - u) ** 2, lambda q: chip(q, 1500, 6800, .008), .004, .20, lambda u: .38 * (1 - u)); S.add(y, thud(r, 92, .09, .8, .2, .6), 0, .55); z = S.conv(y, near_ir(r, 7, .05, .06, 8000)).mean(1)[:n] * .35 + y; z = S.match(S.hp(z, 60, 2), [(70, -10), (120, -5), (250, -4), (500, -3), (1000, -1), (2000, 0), (4000, -2), (8000, -7), (14000, -16)], 8); return S.trim(S.sat(z / np.abs(z).max(), 1.7))


@sound("shield_up", "launchers", variants=2, punch=-26, pitch=.04, vary_db=.6, prio=140)
def shield_up(r, v):
    """Swung around to the front: a wide panel pushes the air, the rim knocks on the floor."""
    n = N(.60); t = T(n); e = np.exp(-((t - .13) / .060) ** 2); x = S.svf(S.white(n, r), 170 + 330 * e, 1.1, "bp") * e * 1.3; S.add(x, cloth(r, .30), 0, 1.2); S.add(x, clack(r, .8, .5, .9, .6, .12, .6), .03, .28); S.add(x, panel(r, N(.3), 92, .07, .45), .225, .55); S.add(x, clack(r, 2.0, .12, .55, 1.2, .2, 1.0), .225, .42); S.add(x, thud(r, 95, .07, .6, .2, .6), .226, .55); S.add(x, clack(r, .6, .5, 1.0, .4, .1, .5), .30, .16); return S.trim(close_room(x, .14))


@sound("shield_down", "launchers", variants=2, punch=-28, pitch=.04, vary_db=.6, prio=130)
def shield_down(r, v):
    """Back over the shoulder: lighter, a buckle, the panel settles against the plates."""
    n = N(.58); t = T(n); e = np.exp(-((t - .15) / .075) ** 2); x = S.svf(S.white(n, r), 210 + 300 * e, 1.0, "bp") * e * .9; S.add(x, slide(r, .05, 500, 3200, "out", 50), 0, .22); S.add(x, cloth(r, .36), .02, 1.3); S.add(x, panel(r, N(.25), 118, .05, .55), .285, .36); S.add(x, clack(r, 1.0, .4, .8, .7, .14, .7), .29, .30); S.add(x, clack(r, .5, .9, 1.1, .3, .09), .36, .15); return S.trim(close_room(x, .13))


@sound("shield_take", "launchers", variants=2, punch=-23, pitch=.03, vary_db=.4, prio=150)
def shield_take(r, v):
    """A shield taken off the floor: rim over concrete, weight, the arm goes through the grip."""
    n = N(.95); x = np.zeros(n); S.add(x, slide(r, .20, 260, 2600, "flat", 42), 0, .50); S.add(x, panel(r, N(.3), 98, .09, .40), .17, .55); S.add(x, clack(r, 2.1, .15, .6, 1.2, .2, 1.0), .17, .40); S.add(x, cloth(r, .40), .20, 1.5); S.add(x, thud(r, 84, .10, .5, .22, .7), .40, .60); S.add(x, clack(r, 1.4, .5, .8, 1.0, .18, .5), .43, .55); S.add(x, slide(r, .09, 900, 5200, "in", 70), .53, .22); S.add(x, clack(r, .9, .9, 1.1, .5, .14), .62, .42); return S.trim(close_room(x, .16))


# ------------------------------------------------------------------ the knife
@sound("knife_thrust", "launchers", variants=4, punch=-22, pitch=.05, vary_db=.6, prio=150)
def knife_thrust(r, v):
    """Shoulder, sleeve and a heavy blade going forward in an eighth of a second; the arm stops hard."""
    n = N(.50); t = T(n); e = np.exp(-((t - .100) / .040) ** 2); push = S.svf(S.white(n, r), 130 + 420 * e, .9, "lp") * e; cut = S.svf(S.white(n, r), 420 + 1500 * e, 1.3, "bp") * e ** 1.3; edge = S.svf(S.white(n, r), 3400 + 1800 * e, 3.0, "bp") * e ** 2.4
    x = push / np.abs(push).max() * 1.0 + cut / np.abs(cut).max() * .62 + edge / np.abs(edge).max() * .16; S.add(x, cloth(r, .20, 1.0, 260, 3600), .0, 1.0); S.add(x, thud(r, U(r, 88, 104), .07, .6, .18, .8), .128, .50); S.add(x, cloth(r, .20, 1.0, 400, 4200), .122, .42)
    f = np.array([2380, 3150, 4720, 6900]) * U(r, .95, 1.06); S.add(x, S.contact(S.modal(N(.3), f, [.16, .13, .08, .05], [.5, 1, .6, .4], r.uniform(0, 6, 4)), .10), .012, .035); return S.trim(close_room(S.sat(x / np.abs(x).max(), 1.5), .10))


@sound("knife_wall", "launchers", variants=3, punch=-20, pitch=.05, vary_db=.8, prio=130)
def knife_wall(r, v):
    """Steel meets something harder: the point bites, skids, the blade sings in the fist."""
    n = N(.55); x = np.zeros(n); S.add(x, crack(N(.10), r, .12, 1900, .012), 0, .8); S.add(x, clack(r, .9, 1.5, 1.2, .8, .22), 0, .8); S.add(x, thud(r, 110, .06, .7, .16, .7), .001, .7); S.add(x, slide(r, .07, 1800, 9000, "out", 90), .008, .35); f = np.array([1180, 2420, 3330, 5100, 7600]) * U(r, .94, 1.07); S.add(x, S.contact(S.modal(N(.4), f, [.20, .24, .16, .10, .06], [.5, 1, .7, .4, .25], r.uniform(0, 6, 5)), .07), .001, .16); x += S.grains(n, r, lambda u: 80 * (1 - u) ** 2, chip, .02, .40, lambda u: .16 * (1 - u)); return S.trim(close_room(x, .14))

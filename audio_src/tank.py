"""The tank in the parking lot, the building that takes its shells, and the sentry gun from the gun counter.
The tank has to be understood through a wall: that it rolls (engine and tracks), that its gun is turning (the howl of the turret drive, two pumps a third apart, far below the whine of the helicopter's
guns), that it has fired. The sentry gun is on our side: small, quick, exact. Its beeps follow the lamp on it (world_vehicles.cpp: 4 t + 3.3 t^2 winks), its legs move in 1.2 seconds."""
import numpy as np
from recipes import sound, register
import synth as S
from synth import N, T, db
import guns
from guns import clack, near_ir, spring, shot, far, slide
from impacts import boom, crack, chip, tinkle, zap
from creatures import motor, steady
from foley import thud, can
from launchers import sheet_fall
from vehicles import twice

U = lambda r, a, b: r.uniform(a, b)
LOOP_S = 4.0


def pulse(u, at, w):
    """Pressure that jumps up and is sucked back: one cylinder, one clap of air."""
    return -(u - at) / w * np.exp(.5 - .5 * ((u - at) / w) ** 2)


def steel(r, sec, f0, t60, count=26, soft=.4, damp=.45, tilt=-.6, aspect=(1.3, 2.1)):
    """A thick plate that is struck: many notes that do not fit each other."""
    n = N(sec); f = S.plate(f0, U(r, *aspect), count) * (1 + .02 * r.standard_normal(count)); return S.norm(S.contact(S.modal(n, f, t60 * (f / f[0]) ** -damp, r.uniform(.3, 1, count) * db(tilt * np.arange(count)), r.uniform(0, 6, count)), soft), 1)


# ------------------------------------------------------------------ what drives it
DIESEL = [(26, -9), (40, -3), (63, 0), (100, 0), (160, -2), (250, -3), (400, -5), (630, -7), (1000, -9), (1600, -11), (2500, -12), (4000, -15), (6300, -21), (10000, -30)]


@sound("tank_engine_loop", "tank", lufs=-13.5, prio=212, loop=True)
def tank_engine_loop(r, v):
    """Twelve cylinders, one of them worn: a hard diesel knock on every stroke, two open exhausts, a turbine that sings very quietly above it. Forty tons have to be moved with this."""
    n = N(LOOP_S); rate = 108; cyl = 1 + .22 * r.standard_normal(12); cyl[7] *= .45; cyl[2] *= 1.25; x = np.zeros(n + N(.4)); knock = np.zeros(n + N(.4))
    for k in range(int(rate * LOOP_S)):
        m = N(.05); u = T(m); w = .0013 if k % 2 else .0016; blat = pulse(u, .006, w) + .5 * pulse(u, .006 + .0075, w * 1.5) + S.svf(S.white(m, r), 520, .9, "lp") * S.fall(m, .022, .004) * .55; S.add(x, blat, k / rate + .0005 * r.standard_normal() + .001, max(.2, cyl[k % 12]) * (1 + .06 * r.standard_normal()))
        z = N(.018); S.add(knock, S.svf(S.white(z, r), U(r, 1700, 2900), 2.2, "bp") * S.fall(z, .009, .0005), k / rate + .0012 + .0004 * abs(r.standard_normal()), U(r, .25, 1.0) * max(.2, cyl[k % 12]))
    x = S.fold(x, n); knock = S.fold(knock, n); pipe = S.svf(twice(x), 118, 3.0, "bp")[n:] * .8 + S.svf(twice(x), 236, 2.4, "bp")[n:] * .75 + S.svf(twice(x), 415, 2.0, "bp")[n:] * .5; t = T(n); lump = 1 + .16 * np.sin(S.TAU * 9 * t + .4) + .10 * S.loop_noise_curve(n, r, 6)
    wob = S.loop_noise_curve(n, r, 8) * .002; wob -= wob.mean(); song = sum(np.sin(S.TAU * np.cumsum(steady(LOOP_S, hz) * (1 + wob)) / S.SR + U(r, 0, 6)) * a for hz, a in ((2350, .020), (2368, .016), (4700, .007), (648, .030), (1296, .014)))
    low = S.loop_blend(S.shaped(n + N(.5), r, [(26, -6), (48, 0), (95, -2), (190, -8), (420, -20), (1500, -40)]), n, .5); air = S.loop_blend(S.bp(S.white(n + N(.5), r), 900, 5200, 1), n, .5); y = (x / np.abs(x).max() * .95 + pipe / np.abs(pipe).max() * .38) * lump + knock / np.abs(knock).max() * .60 + low / S.rms(low) * .08 * lump + air / S.rms(air) * .030 * lump
    y = S.match(twice(y), DIESEL, 12)[n:]; y = y / np.abs(y).max() + song * .55; y = S.sat(twice(y) / np.abs(y).max(), 2.1, .05)[n:]; return S.hp(twice(y), 26)[n:]


@sound("tank_far_loop", "tank", lufs=-19, prio=206, loop=True, half=True)
def tank_far_loop(r, v):
    """Two streets away, or behind a wall: the floor hums, something iron squeals in time."""
    n = N(LOOP_S); t = T(n); x = np.zeros(n + N(.5))
    for k in range(int(18 * LOOP_S)):
        m = N(.09); u = T(m); S.add(x, pulse(u, .018, .0062) + .4 * pulse(u, .046, .0085), k / 18 + .001 * abs(r.standard_normal()), (1.0 if k % 2 else .72) * (1 + .08 * r.standard_normal()))
    x = S.fold(x, n); x *= np.clip(1 + .30 * S.loop_noise_curve(n, r, 5), .5, 1.6); drone = sum(np.sin(S.TAU * steady(LOOP_S, hz) * t + p) * a for hz, a, p in ((54, .34, 0), (55.25, .28, 1), (108, .20, 2), (162, .08, .5))); rum = S.loop_blend(S.shaped(n + N(.5), r, [(28, -8), (52, 0), (140, -3), (360, -14), (1000, -34)]), n, .5)
    sq = np.zeros(n + N(.6))
    for k in range(5):                                                                                          # dry bolts in the track, one after the other
        m = N(U(r, .16, .28)); u = np.linspace(0, 1, m); f = U(r, 560, 760) * (1 + .10 * np.sin(np.pi * u) - .06 * u); S.add(sq, S.svf(np.tanh(2 * S.tone(f)) + .4 * S.white(m, r), f, 6, "bp") * np.sin(np.pi * u) ** .8, k * .8 + U(r, .02, .12), U(r, .4, 1.0))
    sq = S.fold(sq, n); clank = np.zeros(n + N(.4)); [S.add(clank, steel(r, .16, U(r, 210, 330), .07, 10), k / 17 + U(r, 0, .008), U(r, .3, 1.0)) for k in range(int(17 * LOOP_S))]; clank = S.lp(S.fold(clank, n), 620, 1)
    y = x / np.abs(x).max() * .55 + drone * .55 + rum / S.rms(rum) * .11 + sq / np.abs(sq).max() * .085 + clank / np.abs(clank).max() * .16; return S.hp(S.lp(twice(y), 1300, 1), 32)[n:]


@sound("tank_tracks_loop", "tank", lufs=-15, prio=204, loop=True)
def tank_tracks_loop(r, v):
    """Seventeen links a second on either side fall on the asphalt; every turn of the sprocket one of them screams. At normal pitch it rolls at three meters a second."""
    n = N(LOOP_S); x = np.zeros(n + N(.6))
    for side, count in ((0, 68), (1, 66)):
        for k in range(count):
            strong = 1.35 if k % 11 == 3 * side else 1.0; m = steel(r, .22, U(r, 300, 480) * (1.08 if side else 1), U(r, .05, .09), 14, .25, .4, -.5); z = N(.05); hit = S.svf(S.white(z, r), U(r, 1500, 2600), 1.2, "bp") * S.fall(z, .014, .0003); at = k * LOOP_S / count + (0 if side else .021) + .004 * r.standard_normal() + .008; g = strong * U(r, .45, 1.0); S.add(x, m, at, g * .62); S.add(x, hit, at, g * .55); S.add(x, thud(r, U(r, 62, 84), .055, .6, .2, .5), at, g * .55)
    x = S.fold(x, n); sq = np.zeros(n + N(.7))
    for k in range(6):                                                                                          # the pin that nobody has greased since autumn
        m = N(U(r, .20, .36)); u = np.linspace(0, 1, m); f = U(r, 760, 1060) * (1 + .16 * np.sin(np.pi * u ** .7) - .07 * u) * (1 + .010 * S.smooth_noise(m, r, 40)); cry = np.tanh(2.4 * (S.tone(f) + .45 * S.tone(f * 1.618) + .3 * S.white(m, r))); S.add(sq, S.svf(cry, f, 3, "bp") * np.sin(np.pi * u) ** .7, k * LOOP_S / 6 + U(r, .03, .16), U(r, .35, 1.0))
    sq = S.fold(sq, n); grit = S.fold(S.grains(n + N(.3), r, lambda u: 95, lambda q: chip(q, 1500, 6200, .012), 0, LOOP_S, lambda u: .5), n); t = T(n); step = 1 + .55 * np.sin(S.TAU * 17 * t) + .25 * np.sin(S.TAU * 16.5 * t + 1); rum = S.loop_blend(S.shaped(n + N(.5), r, [(28, -5), (55, 0), (120, -2), (260, -9), (700, -22), (3000, -40)]), n, .5) * np.maximum(.2, step); scrape = S.loop_blend(S.shaped(n + N(.5), r, [(300, -12), (800, -2), (2200, 0), (5200, -8), (11000, -22)]), n, .5) * np.maximum(.1, step)
    y = x / np.abs(x).max() * 1.0 + sq / np.abs(sq).max() * .20 + grit / (np.abs(grit).max() + 1e-9) * .10 + rum / S.rms(rum) * .10 + scrape / S.rms(scrape) * .030; y = S.sat(twice(y) / np.abs(y).max(), 2.2)[n:]; return S.hp(twice(y), 34)[n:]


@sound("tank_stop", "tank", variants=2, punch=-17, pitch=.04, vary_db=.5, prio=190)
def tank_stop(r, v):
    """The brakes bite, forty tons lean forward and come back."""
    n = N(1.55); t = T(n); x = np.zeros(n); m = N(.62); u = np.linspace(0, 1, m); f = np.interp(u, [0, .15, .8, 1], [820, 1240, 1010, 760]) * (1 + .012 * S.smooth_noise(m, r, 60)); cry = np.tanh(2.2 * (S.tone(f) + .5 * S.tone(f * 1.41) + .35 * S.white(m, r))); S.add(x, S.svf(cry, f, 2.5, "bp") * np.sin(np.pi * u ** 1.4) ** .8, 0, .55); S.add(x, thud(r, 52, .16, 1.0, .5, .8), .58, 1.0); S.add(x, steel(r, .5, 150, .22, 18, .8), .585, .55); S.add(x, thud(r, 58, .12, .8, .4, .6), .98, .45); S.add(x, steel(r, .4, 190, .16, 14, .6), .985, .22)
    for k in range(5):
        S.add(x, clack(r, U(r, 1.2, 2.2), 1.0, .8, .9, .22), .60 + .07 * k + U(r, 0, .03), .22 * .75 ** k)
    creak = S.svf(S.white(n, r), 300 + 60 * S.smooth_noise(n, r, 6), 9, "bp") * np.maximum(0, S.smooth_noise(n, r, 34)) * np.interp(t, [.55, .7, 1.2, 1.5], [0, 1, .4, 0]); x += creak / np.abs(creak).max() * .20; return S.trim(near_mix(r, S.hp(x, 34), .30, 7000))


def near_mix(r, x, wet=.3, hz=8000, first=9, sec=.07, t60=.10):
    n = len(x); y = S.conv(x, near_ir(r, first, sec, t60, hz)).mean(1)[:n]; return x + y * wet


# ------------------------------------------------------------------ its turret: whoever hears this moves
@sound("tank_turret_loop", "tank", lufs=-13, prio=226, loop=True)
def tank_turret_loop(r, v):
    """The drive that turns nine tons of steel towards you: two pumps, a minor third apart, that never quite agree, a gear that grinds, oil under pressure."""
    L = 2.0; n = N(L); t = T(n); wob = S.loop_noise_curve(n, r, 9) * .004; wob -= wob.mean(); a, b = steady(L, 233), steady(L, 277.5); x = np.zeros(n)
    for f0, g, p in ((a, 1.0, 0), (b, .72, 1.3), (steady(L, 116.5), .45, .6)):
        ph = S.TAU * np.cumsum(f0 * (1 + wob)) / S.SR + p; x += np.tanh(1.7 * (np.sin(ph) + .55 * np.sin(2 * ph + .7) + .36 * np.sin(3 * ph + 1.9) + .22 * np.sin(4 * ph) + .14 * np.sin(6 * ph + .4))) * g * .5
    howl = np.sin(S.TAU * np.cumsum(steady(L, 932) * (1 + wob * 1.5)) / S.SR) * (.8 + .35 * np.sin(S.TAU * 3.5 * t)) + .55 * np.sin(S.TAU * np.cumsum(steady(L, 1110) * (1 + wob * 1.5)) / S.SR + 2); teeth = np.zeros(n + N(.3)); [S.add(teeth, steel(r, .10, U(r, 420, 520), .035, 9, .2), k / 29 + .0012 * r.standard_normal() + .004, U(r, .6, 1.0)) for k in range(int(29 * L))]; teeth = S.fold(teeth, n)
    oil = S.loop_blend(S.bp(S.white(n + N(.4), r), 1700, 5600, 1), n, .4); gear = S.loop_blend(S.svf(S.white(n + N(.4), r), 150, 1.4, "bp"), n, .4) * (1 + .7 * np.sin(S.TAU * 29 * t)); y = x * (1 + .16 * np.sin(S.TAU * 29 * t)) + howl * .20 + teeth / np.abs(teeth).max() * .34 + oil / S.rms(oil) * .030 + gear / S.rms(gear) * .10; y = S.sat(twice(y) / np.abs(y).max(), 1.7)[n:]; return S.hp(twice(y), 60)[n:]


@sound("tank_lock", "tank", variants=2, punch=-13.5, pitch=.02, vary_db=.4, prio=224)
def tank_lock(r, v):
    """The turret stands. A bolt as thick as an arm drops into place, the pressure goes out of the pipes. What comes next, comes soon."""
    n = N(.95); x = np.zeros(n); S.add(x, thud(r, 66, .11, 1.0, .5, .9), .004, 1.0); S.add(x, steel(r, .6, 172, .24, 20, .5), .004, .85); S.add(x, clack(r, 2.6, 1.0, .9, 1.6, .30), .002, .9); S.add(x, clack(r, 3.0, .9, .8, 1.4, .28), .105, .7); S.add(x, thud(r, 80, .07, .7, .3, .6), .107, .55); t = T(n); hiss = S.bp(S.white(n, r), 1500, 6500, 1) * np.interp(t, [.10, .125, .30, .75], [0, 1, .42, 0]) * np.maximum(.4, 1 + .3 * S.smooth_noise(n, r, 70)); x += hiss / np.abs(hiss).max() * .26; return S.trim(near_mix(r, S.sat(S.hp(x, 42) / np.abs(x).max(), 1.5), .35, 7500))


# ------------------------------------------------------------------ its gun
@sound("tank_cannon", "tank", variants=2, punch=-4.4, pitch=.025, vary_db=.3, prio=250)
def tank_cannon(r, v):
    """Out on the lot when it fires: a wall of air, the houses across the street throw it back, and behind it the shell tears the sky open."""
    sec = 3.2; x = boom(r, sec, U(r, 6.4, 7.4), (118, 29, .060, .75), 12, [(24, -4), (36, 1), (55, 2), (90, 1), (150, -1), (250, -2), (400, -2.5), (630, -3.5), (1000, -5), (1600, -6), (2500, -8), (4000, -11), (6300, -14), (10000, -19), (16000, -27)], .35, -9, 3.4, .95); n = len(x); t = T(n); k = crack(n, r, .9, 700, .11); ring = steel(r, 1.1, 205, .42, 20, .9); x = x + k[:, None] * .26; S.add(x, ring, .004, .10)
    dry = S.lp(x[:N(.34)].mean(1), 1700, 1) * np.hanning(2 * N(.34))[N(.34):]
    for at, g, p in ((.172, .62, -.7), (.243, .44, .6), (.395, .42, -.2), (.61, .26, .8), (.88, .17, -.5)):          # walls: across the street, the gas station, the end of the block
        S.add(x, S.lp(dry, 2600 * g ** .5, 1), at, g, p)
    rip = S.svf(S.white(n, r), 700 + 3600 * np.exp(-t / .13), 1.1, "bp") * np.interp(t, [.03, .07, .20, .55], [0, 1, .5, 0]) * np.maximum(.2, 1 + .6 * S.smooth_noise(n, r, 130)); x += (rip / np.abs(rip).max() * .16)[:, None] * np.array([1.0, .8]); x = S.sat(x / np.abs(x).max(), 2.4); x = S.compress(x / np.abs(x).max(), -15, 2.6, .004, .22); return S.limit(S.fades(S.norm(x, 1.12), 0, .5), .97, .0008, .05)


@sound("tank_cannon_far", "tank", variants=2, punch=-10.5, pitch=.03, vary_db=.5, prio=236, half=True)
def tank_cannon_far(r, v):
    """Inside the store: the wall hits you in the chest, and every pane of the front hums after it."""
    n = N(3.0); t = T(n); d = S.blast(N(.7), 9, .001) * 1.1 + S.blast(N(.7), 14, .034) * .5 + S.svf(S.white(N(.7), r), 700 * np.exp(-T(N(.7)) / .10) + 130, .8, "lp") * S.fall(N(.7), .55) * .8; ir = S.hall(40, 2.6, (3.0, 2.8, 2.3, 1.7, 1.1, .6, .3, .2), direct=6, seed=f"cannonfar{v}"); y = S.conv(d, ir)[N(.112):][:n].mean(1); y = np.pad(y, (0, n - len(y))); rum = S.hp(S.lp(S.white(n, r), 72, 2), 26, 2) * np.minimum(1, t / .03) * S.fall(n, 2.0) * np.maximum(.1, 1 + .6 * S.smooth_noise(n, r, 6))
    punch = S.tone(31 + 62 * np.exp(-t / .055)) * S.fall(n, .62) * np.minimum(1, t / .004); panes = np.zeros(n)
    for k in range(5):                                                                                          # glass in a loose frame buzzes on its rubber
        hz = U(r, 38, 66); b = np.maximum(0, np.sin(S.TAU * hz * t + U(r, 0, 6))) ** 8 * S.fall(n, U(r, .5, .9)) * np.minimum(1, t / .06); f = U(r, 900, 2300); panes += S.svf(S.white(n, r), f, 7, "bp") * b
    y = y / np.abs(y).max() + rum / np.abs(rum).max() * .55 + punch * .75; y = S.match(S.hp(y, 24, 2), [(28, -2), (45, 0), (70, 0), (110, -2), (180, -4), (300, -7), (500, -10), (900, -15), (1800, -22), (4000, -32)], 9); y = S.compress(S.sat(y / np.abs(y).max(), 2.0), -14, 2.4, .003, .16); return S.fades(y / np.abs(y).max() + panes / np.abs(panes).max() * .055, 0, .5)


@sound("tank_shell_loop", "tank", lufs=-11.5, prio=234, loop=True)
def tank_shell_loop(r, v):
    """Ninety meters a second: air that is torn like a bedsheet, and a howl that wobbles because the thing spins. It lasts a third of a second, and in that time you know everything."""
    L = 1.2; n = N(L); m = n + N(.4); t = T(n); wob = np.sin(S.TAU * 15 * t) * .022; x = np.zeros(n)
    for hz, a in ((steady(L, 410), 1.0), (steady(L, 613), .62), (steady(L, 1235), .30)):
        ph = S.TAU * np.cumsum(hz * (1 + wob)) / S.SR + U(r, 0, 6); x += np.tanh(1.8 * (np.sin(ph) + .4 * np.sin(2 * ph + 1))) * a
    x *= .8 + .3 * np.sin(S.TAU * 15 * t + 1); tear = S.loop_blend(S.shaped(m, r, [(60, -10), (180, -2), (500, 0), (1300, -1), (3000, -4), (7000, -11), (14000, -22)]) * np.maximum(.1, .65 + .7 * S.smooth_noise(m, r, 150)), n, .4); y = x / np.abs(x).max() * .60 + tear / np.abs(tear).max() * 1.0; y = S.sat(twice(y) / np.abs(y).max(), 2.4)[n:]; return S.hp(twice(y), 60)[n:]


@sound("explosion_tank", "tank", variants=3, punch=-4.3, pitch=.035, vary_db=.3, prio=251)
def explosion_tank(r, v):
    """It goes through a rack first and then off: iron, then fire, then the floor under your feet, then everything that hung on the ceiling."""
    sec = 3.36; x = boom(r, sec, U(r, 5.6, 6.6), (104, 25, .095, .95), 150, [(24, -4), (38, 1), (60, 2), (95, 0), (160, -1), (250, -2), (400, -2.5), (630, -4), (1000, -5.5), (1600, -7), (2500, -9), (4000, -12), (6300, -15), (10000, -20), (16000, -28)], 1.35, -5, 3.5, 1.30); n = len(x); t = T(n)
    krang = steel(r, .9, U(r, 118, 150), .40, 28, .30, .38, -.35); S.add(x, krang, 0, .46); S.add(x, crack(N(.2), r, .7, 900, .07), 0, .34); slab = S.tone(24 + 40 * np.exp(-np.maximum(0, t - .15) / .06)) * S.fall(n, .7, .15) * np.clip((t - .15) / .010, 0, 1); x += (slab * .34)[:, None]
    for _ in range(int(r.integers(8, 11))):
        S.add(x, sheet_fall(r), .75 + 2.0 * r.random(), U(r, .035, .090), U(r, -.85, .85))
    dust = S.bp(S.white(n, r), 2100, 8500, 1) * np.where(t < .5, 0, S.swell(n, .35, 2.6)) * np.maximum(.3, 1 + .25 * S.smooth_noise(n, r, 6)); x += np.stack([dust, S.shift(dust, .009)], 1) * .012; return S.limit(S.fades(S.norm(x, 1.16), 0, .5), .97, .0008, .05)


@sound("store_shake", "tank", variants=3, punch=-19, pitch=.04, vary_db=.5, prio=196, half=True)
def store_shake(r, v):
    """What a building says to that: the steel of the roof moans, every lamp dances on its two chains and hits them at the end of each swing, small things on the shelves have not finished falling."""
    n = N(3.7); t = T(n); out = np.zeros((n, 2)); moan = np.zeros(n)
    for hz, a in ((43, 1.0), (58, .9), (77, .75), (104, .55), (141, .40), (212, .22)):
        f = hz * U(r, .95, 1.05) * (1 - .05 * np.minimum(1, t / 2.2)) * (1 + .010 * S.smooth_noise(n, r, 5)); moan += S.tone(f, U(r, 0, 1)) * a * np.maximum(.15, 1 + .6 * S.smooth_noise(n, r, 8))
    stick = S.svf(S.white(n, r), 260 + 50 * S.smooth_noise(n, r, 4), 8, "bp") * np.maximum(0, S.smooth_noise(n, r, 30)) * np.maximum(0, S.smooth_noise(n, r, 3) + .3); e = np.interp(t, [0, .10, .5, 1.6, 3.5], [0, 1, .8, .30, 0]); body = S.sat(moan / np.abs(moan).max(), 2.0) * .62 + stick / (np.abs(stick).max() + 1e-9) * .28; out += (body * e)[:, None] * np.array([1.0, .93]) * .62

    def tink(q, size):
        m = N(.22); f = np.array([1, 1.51, 2.33, 3.12, 4.4]) * 1250 / size; y = S.modal(m, f, U(q, .035, .075), q.uniform(.3, 1, 5)); y = S.norm(S.contact(y, .06), 1); g = S.plate(330 / size, 2.6, 12); return y * .7 + S.norm(S.contact(S.modal(m, g, .10 * (g / g[0]) ** -.5, q.uniform(.3, 1, 12)), .2), 1) * .55
    for k in range(13):                                                                                          # thirteen lamps, near and far. Each hits its chain twice in a swing, softer every time
        half_s, pan, near, at, g, size = U(r, .36, .56), U(r, -.95, .95), U(r, .25, 1.0), U(r, .06, .42), 1.0, U(r, .75, 1.5)
        while at < 3.3 and g > .06:
            S.add(out, tink(r, size), at, g * near * .62, pan)
            if r.random() < .45: S.add(out, tink(r, size * .9), at + U(r, .018, .05), g * near * .34, pan)
            at += half_s * U(r, .93, 1.07); g *= U(r, .66, .84)
    for k in range(7):                                                                                          # a tin that rolls off, a box that tips
        S.add(out, can(r) if k % 3 == 0 else thud(r, U(r, 130, 240), .05, .5, .3, .9), U(r, .3, 2.4), U(r, .10, .28), U(r, -.9, .9))
    sand = S.hp(S.white(n, r), 3500, 1) * np.interp(t, [.2, .7, 1.6, 3.4], [0, 1, .5, 0]) * np.maximum(0, .5 + .6 * S.smooth_noise(n, r, 22)); out += np.stack([sand, S.shift(sand, .013)], 1) / np.abs(sand).max() * .055; return S.fades(S.hp(out, 34), .002, .5)


# ------------------------------------------------------------------ hitting it, and its end
@sound("hit_tank", "tank", variants=6, punch=-17, pitch=.06, vary_db=.8, prio=140)
def hit_tank(r, v):
    """A hand's breadth of steel does not care: short, hard, without an echo of its own, and every now and then the bullet sings away. Never to be mixed up with the grill."""
    n = N(.50 if v % 2 else .30); t = T(n); f = S.bar(U(r, 640, 900), 6); ring = S.contact(S.modal(n, f, .070 * (f / f[0]) ** -.5, r.uniform(.4, 1, 6) * db(-1.8 * np.arange(6)), r.uniform(0, 6, 6)), .10); x = crack(n, r, .09, 2300, .008) * 1.0 + S.norm(ring, 1) * .70
    S.add(x, thud(r, U(r, 128, 160), .035, .8, .30, .6), 0, .75)
    if v % 2:                                                                                                   # away with it
        a, b = U(r, 3300, 4300), U(r, 1300, 1900); f = b + (a - b) * np.exp(-t / U(r, .10, .18)); x += (S.tone(f) + .4 * S.tone(f * 1.52) + .5 * S.svf(S.white(n, r), f, 9, "bp")) * S.swell(n, .010, .34) * .17
    y = near_mix(r, x, .28, 8000, 6, .05, .05); y = S.match(S.hp(y, 80), [(90, -8), (160, -2), (320, -2), (640, 0), (1300, 0), (2600, -2), (5000, -6), (9000, -12), (15000, -21)], 7); return S.trim(S.sat(y / np.abs(y).max(), 1.7))


@sound("tank_burn", "tank", variants=1, punch=-10.5, pitch=.03, prio=240)
def tank_burn(r, v):
    """It is lost: fire stands out of the hatch like out of a blowtorch, louder and louder, the machine gun belts inside go off one round at a time. Get away from it."""
    n = N(2.3); t = T(n); up = np.interp(t, [0, .04, .5, 1.5, 1.9, 2.3], [0, .55, .70, 1.0, .85, 0]); tear = np.maximum(.12, .7 + .7 * S.smooth_noise(n, r, 70)) * np.maximum(.4, 1 + .25 * S.smooth_noise(n, r, 11)); roar = S.svf(S.white(n, r), 260 + 1500 * np.minimum(1, t / 1.5) ** 1.3, .8, "lp"); low = S.hp(S.lp(S.white(n, r), 90, 2), 30); x = (roar / np.abs(roar).max() * tear * 1.0 + low / np.abs(low).max() * .8) * up; f = 420 + 520 * np.minimum(1, t / 1.6) ** 1.4; f = f * (1 + .02 * S.smooth_noise(n, r, 25)); x += S.svf(S.white(n, r), f, 8, "bp") * up * .55; S.add(x, S.blast(N(.5), 5, .001) + S.svf(S.white(N(.5), r), 500, .8, "lp") * S.fall(N(.5), .3) * .9, 0, .75); at = .25
    while at < 1.75:
        k = N(.12); S.add(x, crack(k, r, .3, 900, .02) + S.svf(S.white(k, r), 700, 1.0, "bp") * S.fall(k, .05) * .8, at, U(r, .18, .50)); at += r.exponential(.11) + .025
    return S.fades(S.sat(S.hp(near_mix(r, x, .35, 7000), 32) / np.abs(x).max(), 2.0), 0, .3)


@sound("tank_wreck", "tank", variants=1, punch=-7.5, pitch=.02, prio=244)
def tank_wreck(r, v):
    """The turret has jumped up and comes down again: a church bell that somebody drops on a street, twice. Afterwards only small things."""
    n = N(4.2); t = T(n); x = np.zeros(n)
    for at, g, f0 in ((.62, 1.0, 61), (1.06, .52, 66), (1.31, .26, 72)):
        S.add(x, thud(r, 38, .40, 1.2, 1.0, .9), at, 1.25 * g); S.add(x, steel(r, 2.6, f0, 1.15, 34, .9, .40, -.42), at, .95 * g); S.add(x, steel(r, 1.2, f0 * 2.7, .55, 26, .4, .4, -.4), at + .004, .45 * g); S.add(x, crack(N(.4), r, .8, 500, .06), at, .8 * g)
    for _ in range(12):
        S.add(x, steel(r, .5, U(r, 260, 900), U(r, .08, .2), 12, .2), .75 + 2.2 * r.random() ** 1.4, U(r, .04, .16))
    for _ in range(6):
        S.add(x, sheet_fall(r), .9 + 2.2 * r.random(), U(r, .06, .16))
    x += S.grains(n, r, lambda u: 60 * np.exp(-((u - .2) / .12) ** 2) + 10 * (1 - u), lambda q: chip(q, 900, 4800, .02), .55, 3.4, lambda u: .16 * (1 - .7 * u)); creak = S.svf(S.white(n, r), 210 + 40 * S.smooth_noise(n, r, 4), 9, "bp") * np.maximum(0, S.smooth_noise(n, r, 26)) * np.interp(t, [1.4, 1.8, 2.8, 3.8], [0, 1, .6, 0]); x += creak / np.abs(creak).max() * .10
    y = near_mix(r, x, .42, 6500, 16, .10, .18); y = S.sat(S.hp(y, 28) / np.abs(y).max(), 2.0); return S.limit(S.fades(S.compress(y, -16, 2.4, .003, .18), 0, .8), .97)


# ------------------------------------------------------------------ the sentry gun
def note(hz, sec, soft=.25, bend=1.0):
    """The voice that all our own machines speak with: the robot dog has the same one."""
    m = N(sec); u = np.linspace(0, 1, m); f = hz * (1 + (bend - 1) * u); return (S.tone(f) + .30 * S.tone(f * 2) + .15 * S.tone(f * 3)) * np.sin(np.pi * u) ** soft


@sound("sentry_deploy", "tank", variants=1, punch=-19, prio=190)
def sentry_deploy(r, v):
    """Three legs swing out and slide long, the gun rises, the barrel comes out, it nods awake and says so: every part where it moves in the picture."""
    n = N(1.75); x = np.zeros(n); hum = lambda sec, a, b, g=1.0: motor(r, np.interp(np.linspace(0, 1, N(sec)), [0, .15, .8, 1], [a * .4, b, b * .9, a * .3]), np.sin(np.pi * np.linspace(0, 1, N(sec))) ** .5, 11) * g
    S.add(x, clack(r, 1.3, .8, .9, 1.0, .18), 0, .55); S.add(x, hum(.42, 130, 300), .02, .50); [S.add(x, clack(r, U(r, 1.2, 1.7), 1.0, .9, 1.2, .20), .405 + .018 * k, .60) for k in range(3)]; S.add(x, thud(r, 150, .05, .7, .3, .8), .41, .40)
    S.add(x, slide(r, .36), .27, .55); [S.add(x, clack(r, U(r, .8, 1.1), 1.0, .9, .9, .12), .655 + .012 * k, .42) for k in range(3)]; S.add(x, thud(r, 118, .06, .8, .3, .8), .66, .50); S.add(x, hum(.34, 190, 460), .55, .55); S.add(x, slide(r, .26, 1500, 8500), .75, .50); S.add(x, clack(r, 1.7, .9, .9, 1.5, .24), 1.02, .85); S.add(x, hum(.26, 240, 520), .86, .40); S.add(x, note(1174.7, .070), 1.17, .26); S.add(x, note(1568.0, .13), 1.27, .28); return S.trim(near_mix(r, S.hp(x, 80), .25, 9000, 7, .05, .06))


@sound("sentry_servo_loop", "tank", lufs=-22, prio=118, loop=True, half=True)
def sentry_servo_loop(r, v):
    """Its head turns: a small, well oiled motor."""
    n = N(1.2); hz = steady(1.2, 300); x = motor(r, np.full(3 * n, hz), None, 12); y = S.loop_blend(x[n:2 * n + N(.3)], n, .3); return S.hp(twice(y), 120)[n:]


@sound("sentry_lock", "tank", variants=2, punch=-24, pitch=.0, vary_db=.4, prio=150, half=True)
def sentry_lock(r, v):
    """It has seen somebody: two tiny notes, the second one higher. Quiet, but you know where to look."""
    n = N(.26); x = np.zeros(n); S.add(x, note(1568.0, .032, .4), .002, .6); S.add(x, note(2093.0, .050, .4), .052 + .004 * v, .7); S.add(x, clack(r, .4, .7, 1.2, .3, .07), 0, .12); return S.trim(near_mix(r, x, .2, 9000, 6, .05, .05))


guns.GUNS["sentry"] = dict(ms=.30, jet=(.55, .040, 1100), bodies=[(980, 1.0, .050), (1450, .80, .042), (360, .55, .045)], thump=(255, 165, .009, .036, .34), crack=(.85, .026), cycle=[(.010, 1.1, .34, 1.2), (.030, 1.5, .40, 1.3)], drive=2.2, press=2.2, len=.24, tail=(-22, .6), punch=-13.8, sup=-29, near=(8, .040, .055, 10500), far=(760, 2400), ring=[(1870, .070, .16), (3010, .045, .08)],
    color=[(50, -30), (80, -20), (125, -11), (200, -6), (315, -4), (500, -5), (800, -1), (1000, 0), (1600, -1), (2500, -5), (4000, -8), (6300, -11), (10000, -16), (16000, -25)])
register("sentry_fire", lambda r, v: shot(r, "sentry"), "tank", variants=6, punch=-13.8, pitch=.010, vary_db=.4, prio=176)
register("sentry_fire_far", lambda r, v: far(r, "sentry"), "tank", variants=3, punch=-15.0, pitch=.02, vary_db=.8, prio=140, half=True)

BEEPS = [(-4 + (16 + 13.2 * k) ** .5) / 6.6 for k in range(14)]                                            # when the lamp on it lights up; it blows up at 1.5 s


@sound("sentry_empty", "tank", variants=1, punch=-16.5, prio=232, half=True)
def sentry_empty(r, v):
    """Its last round is gone: the bolt stays back, the head sinks, and it starts to count, faster and faster. Everybody knows what that means."""
    n = N(1.54); x = np.zeros(n); S.add(x, clack(r, 1.8, .9, .9, 1.4, .24), 0, .55); m = N(.42); u = np.linspace(0, 1, m); S.add(x, motor(r, np.interp(u, [0, .2, 1], [420, 360, 40]), np.interp(u, [0, .1, .7, 1], [0, 1, .7, 0]), 11), .02, .22)
    for k, at in enumerate(BEEPS):
        S.add(x, np.tanh(1.7 * note(1975.5 * 2 ** (k / 13 * 3 / 12), .046 if k < 9 else .034, .3)), at, .62 + .02 * k)
    return S.fades(near_mix(r, S.hp(x, 90), .18, 10000, 6, .05, .05), 0, .03)


# ------------------------------------------------------------------ the robot dog is gone
@sound("robo_lost", "tank", variants=1, punch=-20, prio=186, half=True)
def robo_lost(r, v):
    """The three notes it said when it woke up, the other way round, and the last one does not hold."""
    n = N(1.25); x = np.zeros(n); S.add(x, note(880.0, .095), 0, .55); S.add(x, note(698.5, .095), .17, .52); m = N(.62); u = np.linspace(0, 1, m); f = 440 * (1 - .20 * np.maximum(0, u - .25) ** 1.4); S.add(x, (S.tone(f) + .3 * S.tone(2 * f) + .15 * S.tone(3 * f)) * np.minimum(1, u / .03) * (1 - u) ** 1.2 * (1 - .5 * (S.smooth_noise(m, r, 26) > .5)), .34, .60)
    for _ in range(4):
        S.add(x, zap(r, U(r, .02, .05), U(r, 1800, 4200)), U(r, .30, .95), U(r, .04, .12))
    return S.fades(near_mix(r, x, .25, 7000, 8, .06, .08), 0, .25)

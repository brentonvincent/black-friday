"""Dogs, robot dogs, the patrol drone."""
import numpy as np
from recipes import sound
import synth as S
import vocal as V
from synth import N, T, db
from guns import clack, close_room, cloth
from foley import thud, velcro
from impacts import chip, zap, crack, bubble

U = lambda r, a, b: r.uniform(a, b)


# ------------------------------------------------------------------ dogs
def bark(r, base=None, L=None, seconds=.42):
    """Pitch jumps up and sags within a fifth of a second; the throat is overblown, so half of it is noise."""
    n = N(seconds); L = L or U(r, .15, .21); u = np.clip(T(n) / L, 0, 1); f0 = (base or U(r, 225, 285)) * (1 + .62 * np.sin(np.pi * u ** .55) - .32 * u) * (1 + .02 * S.smooth_noise(n, r, 60)); env = np.interp(T(n) / L, [0, .035, .30, .70, 1.0, 1.35], [0, 1, .92, .48, .10, 0]) ** 1.2
    src = V.glottis(f0, r, .50, .035, .16, .30 * np.sin(np.pi * u)) * env; src /= np.abs(src).max(); nz = S.hp(S.white(n, r), 350, 1) * env ** 1.3 * (.6 + .4 * np.sign(src)); src = src + nz / np.abs(nz).max() * .55; op = np.sin(np.pi * u ** .7)
    x = V.formants(src, [(560 + 420 * op, 170, 0), (1350 + 480 * op, 260, -1), (2650 + 250 * op, 420, -5), (3900, 650, -11)]); x /= np.abs(x).max(); y = np.zeros(n); S.add(y, x, 0, 1.0); chest = S.lp(src, 420, 2); y += chest / np.abs(chest).max() * .55; S.add(y, thud(r, 130, .07, .6, .16, 1.0), 0, .38); rasp = S.hp(S.white(n, r), 2600, 1) * env ** 1.6 * (.55 + .45 * np.sign(src)); y += rasp / np.abs(rasp).max() * .30; return S.sat(S.match(y, [(100, -14), (200, -5), (400, 0), (800, 0), (1600, -1), (3200, -5), (6400, -12), (12000, -20)], 9), 2.3)


def growl(r, seconds, f=80, swell_=(0, .35, .75, 1.0), lvl=(0, .8, 1.0, 0)):
    """Vocal folds beating so slowly that you hear every flap."""
    n = N(seconds); u = np.linspace(0, 1, n); env = np.interp(u, swell_, lvl) ** 1.3; f0 = f * (1 + .10 * S.smooth_noise(n, r, 5) + .06 * S.smooth_noise(n, r, 24)); roll = 26 * (1 + .18 * S.smooth_noise(n, r, 4)); am = .42 + .58 * (.5 + .5 * np.sin(S.TAU * np.cumsum(roll) / 48000 + .8 * S.smooth_noise(n, r, 12))) ** 1.4
    src = V.glottis(f0, r, .46, .07, .25, .45); src /= np.abs(src).max(); nz = S.hp(S.white(n, r), 250, 1); src = (src + nz / np.abs(nz).max() * .50) * env * am; w = S.smooth_noise(n, r, 3); return V.formants(src, [(430 + 50 * w, 130, 0), (1080 + 90 * w, 220, -3), (2150 + 120 * w, 380, -7), (3300, 600, -12)])


@sound("dog_bark", "creatures", variants=7, punch=-15.5, pitch=.05, vary_db=.8, prio=160)
def dog_bark(r, v):
    if v % 3 == 2:                                                                                         # two in one breath
        n = N(.82); x = np.zeros(n); a = bark(r); S.add(x, a, 0, 1); S.add(x, bark(r, None, U(r, .13, .16)), U(r, .30, .36), .9); return S.trim(close_room(x, .14))
    x = np.zeros(N(.50)); g = growl(r, .10, 120, (0, .5, .9, 1), (0, .7, 1, .3)); S.add(x, g / np.abs(g).max(), 0, .22); S.add(x, bark(r), .055, 1.0); return S.trim(close_room(x, .14))


@sound("dog_growl", "creatures", variants=5, punch=-20, pitch=.06, vary_db=.8, prio=135)
def dog_growl(r, v):
    x = growl(r, U(r, 1.3, 1.9), U(r, 72, 92)); x = S.sat(x / np.abs(x).max(), 2.0); return close_room(S.hp(x, 60), .10)


@sound("dog_bite", "creatures", variants=4, punch=-14, pitch=.05, vary_db=.6, prio=185)
def dog_bite(r, v):
    """Snarl, snap, and cloth tearing while it shakes its head."""
    n = N(.95); x = np.zeros(n); g = growl(r, .75, U(r, 135, 165), (0, .08, .5, 1), (0, 1, .85, 0)); S.add(x, g / np.abs(g).max(), 0, 1.0); S.add(x, bark(r, 300, .12), 0, .6)
    for t in (.085, .10):
        S.add(x, chip(r, 1300, 4200, .012), t, .95); S.add(x, thud(r, 190, .03, .4, .1, 1.0), t, .55)
    m = N(.55); rip = velcro(r, .55); shake = np.maximum(0, np.sin(S.TAU * 8.5 * T(m))) ** .7; S.add(x, S.bp(rip[:m], 500, 6500, 1) * shake, .16, .75); S.add(x, cloth(r, .5, 1.2), .12, .9); return S.trim(close_room(S.sat(S.hp(x, 60), 1.5), .12))


@sound("dog_whine", "creatures", variants=5, punch=-19, pitch=.05, vary_db=.8, prio=140)
def dog_whine(r, v):
    """A yelp, then a thin whine."""
    n = N(1.15); t = T(n); a = U(r, .13, .17); u = np.clip(t / a, 0, 1); f = U(r, 640, 760) * (1 + 1.05 * np.sin(np.pi * u ** .6)); e = np.interp(t, [0, .012, a * .6, a], [0, 1, .8, 0]); y = (S.tone(f) + .55 * S.tone(2 * f) + .30 * S.tone(3 * f) + .12 * S.tone(4 * f)) * e; w0, L = a + U(r, .05, .12), U(r, .40, .62); k = np.clip((t - w0) / L, 0, 1)
    f2 = U(r, 1150, 1400) * (1 - .28 * k + .10 * np.sin(np.pi * k)) * (1 + .018 * np.sin(S.TAU * 7.5 * t)); e2 = np.sin(np.pi * k ** .7) ** 1.5; y += (S.tone(f2) + .35 * S.tone(2 * f2) + .10 * S.tone(3 * f2)) * e2 * .34; y += S.svf(S.white(n, r), f2, 6, "bp") * e2 * .16 + S.bp(S.white(n, r), 900, 5000, 1) * e * .20; return S.trim(close_room(S.sat(y, 1.3), .16))


@sound("step_dog", "creatures", variants=7, punch=-28.5, pitch=.08, vary_db=1.5, prio=100)
def step_dog(r, v):
    """Pads and claws on polished concrete."""
    n = N(.20); x = np.zeros(n); t = 0.002
    for k in range(int(r.integers(2, 4))):
        S.add(x, thud(r, U(r, 150, 195), .032, .5, .10, 1.2), t, U(r, .35, .6)); [S.add(x, chip(r, 2300, 7200, .010), t + U(r, 0, .012), U(r, .25, .75)) for _ in range(int(r.integers(2, 4)))]; t += U(r, .030, .062)
    return S.trim(close_room(S.hp(x, 90), .16), -50)


# ------------------------------------------------------------------ machines on legs and wings
def motor(r, f, load=None, gear=13.0, bright=1.0):
    """Small geared electric motor following a speed curve in Hz (0 = stopped)."""
    f = np.maximum(np.asarray(f, float), 0); n = len(f); on = np.clip(f / 60, 0, 1) ** 1.5; load = np.ones(n) if load is None else load; ff = np.maximum(f, 5) * (1 + .006 * S.smooth_noise(n, r, 35)); body = S.lp(np.tanh(1.8 * S.saw(ff)), 2600, 1) * .32; mesh = S.svf(S.saw(np.minimum(ff * gear, 9000)), np.clip(ff * gear, 200, 9000), 2.2, "bp") * .55 * bright; coil = S.tone(np.minimum(ff * gear * 2.02, 15000)) * .10 * bright; hiss = S.bp(S.white(n, r), 1800, 7500, 1) * .10 * (f / (f.max() + 1e-9)) ** 1.5; return (body + mesh + coil + hiss) * on * load


@sound("robo_servo", "creatures", variants=7, punch=-28, pitch=.06, vary_db=1.0, prio=90)
def robo_servo(r, v):
    n = N(U(r, .20, .48)); u = np.linspace(0, 1, n); a, b = U(r, 140, 220), U(r, 330, 560); f = np.interp(u, [0, .16, .5, .85, 1], [a * .3, b, b * U(r, .7, .95), a, 0]) * (1 + .03 * S.smooth_noise(n, r, 18)); x = motor(r, f, np.sin(np.pi * u ** .8) ** .5, U(r, 9, 15)); y = np.zeros(n + N(.08)); S.add(y, x, 0, 1); S.add(y, clack(r, .5, .5, .9, .5, .1, .5), n / 48000 - .02, .28); return S.trim(close_room(S.hp(y, 110), .12))


@sound("robo_step", "creatures", variants=7, punch=-28.5, pitch=.05, vary_db=1.0, prio=100)
def robo_step(r, v):
    """Rubber foot on a steel shin, with a breath of motor before it lands."""
    n = N(.26); x = np.zeros(n); m = N(.075); u = np.linspace(0, 1, m); S.add(x, motor(r, np.interp(u, [0, .5, 1], [160, 420, 120]), np.sin(np.pi * u), 11), 0, .30); S.add(x, thud(r, U(r, 135, 165), .045, .5, .12, .8), .060, .85); S.add(x, clack(r, U(r, .8, 1.1), .9, .9, .8, .14), .061, .60); S.add(x, clack(r, .5, .8, 1.0, .3, .1), .085, .22); return S.trim(close_room(S.hp(x, 80), .14), -52)


@sound("robo_boot", "creatures", variants=1, punch=-19, prio=170)
def robo_boot(r, v):
    """Relay, capacitors, three status tones, every leg tested once, ready."""
    n = N(3.0); x = np.zeros(n); t = T(n); S.add(x, clack(r, .8, .6, .9, .8, .14, .4), 0, .8); up = np.interp(t, [.04, .9, 2.5, 2.9], [0, 1, 1, .35]); f = 60 + 180 * np.minimum(1, t / .95) ** 1.5; x += S.lp(S.saw(f), 900, 2) * up * .20 + S.tone(900 + 1750 * np.minimum(1, t / .95) ** 1.4) * up * .045 + S.bp(S.white(n, r), 700, 3800, 1) * up * .05
    for at, hz, L in ((.36, 587.3, .085), (.53, 880.0, .085), (.70, 698.5, .13)):
        m = N(L); e = np.sin(np.pi * np.linspace(0, 1, m)) ** .25; S.add(x, (S.tone(np.full(m, hz)) + .3 * S.tone(np.full(m, hz * 2)) + .15 * S.tone(np.full(m, hz * 3))) * e, at, .26)
    for k, at in enumerate((1.02, 1.27, 1.54, 1.88)):
        m = N(.22); u = np.linspace(0, 1, m); S.add(x, motor(r, np.interp(u, [0, .25, .7, 1], [80, 470 + 45 * k, 300, 0]), np.sin(np.pi * u) ** .6, 12), at, .80); S.add(x, clack(r, U(r, .8, 1.2), .8, .9, .8, .16), at + .20, .5)
    for k, at in enumerate((2.30, 2.37, 2.45, 2.51)):
        S.add(x, thud(r, U(r, 135, 170), .05, .4, .12, 1.0), at, .6); S.add(x, clack(r, 1.0, .8, .9, .8, .14), at, .4)
    m = N(.16); u = np.linspace(0, 1, m); S.add(x, (S.tone(1174.7 + 393 * (u > .45)) + .25 * S.tone(2 * (1174.7 + 393 * (u > .45)))) * np.sin(np.pi * u) ** .3, 2.62, .30); return S.trim(close_room(S.hp(x, 55), .16))


@sound("robo_down", "creatures", variants=3, punch=-16, pitch=.04, vary_db=.5, prio=170)
def robo_down(r, v):
    """Short circuit, motors sag, two hundred pounds of dog meet the floor."""
    n = N(1.9); x = np.zeros(n); t = T(n); S.add(x, crack(N(.06), r, .12, 2200, .012), 0, .9)
    for _ in range(9):
        S.add(x, zap(r, U(r, .02, .08), U(r, 1500, 4000)), U(r, 0, .9), U(r, .3, .9))
    sag = np.interp(t, [0, .10, .9, 1.3], [430, 520, 60, 0]); gate = np.where(S.smooth_noise(n, r, 22) > -.55, 1.0, .12); gate = S.lp1(gate, 90); x += motor(r, sag, gate * np.interp(t, [0, .02, 1.0, 1.3], [0, 1, .6, 0]), 12) * .75; at = U(r, .34, .44); S.add(x, thud(r, 74, .15, .8, .35, 1.0), at, 1.15); g = .85
    for k in range(8):
        S.add(x, clack(r, U(r, .8, 2.3), 1.0, .85, 1.0, .28), at, g); at += U(r, .03, .12); g *= .80
    m = N(.42); u = np.linspace(0, 1, m); S.add(x, S.tone(880 * (1 - .45 * u ** 1.5)) * np.sin(np.pi * u ** .5) ** .6, 1.10, .10); return S.trim(close_room(S.sat(S.hp(x, 45), 1.3), .18))


@sound("robo_bark", "creatures", variants=4, punch=-16.5, pitch=.04, vary_db=.6, prio=160)
def robo_bark(r, v):
    """Somebody thought the warning should sound like a dog. It comes out of a four-inch speaker."""
    n = N(.46); x = bark(r, U(r, 190, 215), .19, .46); t = T(n); y = x * (.35 + .65 * np.sign(np.sin(S.TAU * U(r, 82, 96) * t))) ; k = 5; y = np.repeat(y[::k], k)[:n]; y = np.round(y * 24) / 24; y = y + .6 * S.shift(y, .0021) - .4 * S.shift(y, .0037); y = S.bp(y, 380, 4600, 2); y = S.peq(y, 1250, 7, 1.6); return S.trim(close_room(S.sat(y / np.abs(y).max(), 1.8), .14))


def steady(L, hz):
    """Nearest frequency that fits a whole number of times into a loop of L seconds."""
    return round(hz * L) / L


@sound("drone_loop", "creatures", lufs=-21, prio=150, loop=True)
def drone_loop(r, v):
    """Four rotors that never quite agree."""
    L = 4.0; n = N(L); x = np.zeros(n); t = T(n)
    for k, hz in enumerate((196.0, 203.5, 208.25, 214.75)):
        w = S.loop_noise_curve(n, r, 14) * .006 + S.loop_noise_curve(n, r, 60) * .003; f = steady(L, hz) * (1 + w - w.mean()); ph = S.TAU * np.cumsum(f) / 48000; p0 = U(r, 0, 6)
        for h in range(1, 22):
            x += np.sin(h * ph + p0 * h) * h ** -1.05 * (1.35 if h % 2 == 0 else .8) * .22 * r.uniform(.6, 1.2)
        for m, a in ((7, .10), (14, .16), (28, .07), (42, .05)):                                             # motor poles sing far above the blades
            x += np.sin(m * ph * 1.0 + 1.3 * k) * a * .5
    air = S.loop_blend(S.bp(S.white(n + N(.4), r), 700, 6500, 1), n, .4); am = 1 + .35 * np.sin(S.TAU * steady(L, 7.5) * t) + .2 * S.loop_noise_curve(n, r, 40); x += air * am * .34; return S.hp(np.concatenate([x, x]), 110)[n:]


@sound("drone_down", "creatures", variants=2, punch=-15, pitch=.04, vary_db=.5, prio=165)
def drone_down(r, v):
    n = N(1.7); x = np.zeros(n); t = T(n); fall = np.interp(t, [0, .05, .62, .66], [230, 300, 105, 0]); wob = 1 + .10 * np.sin(S.TAU * np.cumsum(11 + 16 * t) / 48000); e = np.interp(t, [0, .01, .60, .66], [0, 1, .8, 0]); f = np.maximum(20, fall * wob); y = sum(S.tone(f * h) * h ** -1.0 for h in range(1, 14)); x += (y * .30 + S.svf(S.white(n, r), f * 11, 2, "bp") * .5) * e; S.add(x, crack(N(.06), r, .12, 2200, .012), 0, .8); [S.add(x, zap(r, .05), U(r, 0, .5), .6) for _ in range(5)]; at = .64; g = 1.0
    S.add(x, thud(r, 118, .09, .7, .25, 1.0), at, 1.0)
    for k in range(9):
        S.add(x, clack(r, U(r, .5, 1.3), .7, .95, .8, .18, U(r, .3, 1)), at, g); at += U(r, .02, .10); g *= .82
    return S.trim(close_room(S.sat(S.hp(x, 70), 1.3), .18))

"""Bullets, blades and blasts against things: hits by material, passing rounds, ricochets, grenades, glass, sparks."""
import numpy as np
from recipes import sound
import synth as S
from synth import N, T, db
from guns import clack, near_ir, close_room, slide, case_drop

U = lambda r, a, b: r.uniform(a, b)


def crack(n, r, ms=.12, lo=1500, t60=.012):
    """The very first instant of a bullet striking something hard."""
    return S.blast(n, ms, .0002) * .9 + S.hp(S.white(n, r), lo, 1) * S.fall(n, t60, .0002) * .45


def chip(r, lo=1400, hi=6500, t60=.02):
    """A small hard crumb landing."""
    n = N(.05); f = np.sort(r.uniform(lo, hi, 4)); return S.contact(S.modal(n, f, t60 * r.uniform(.5, 1.3, 4), r.uniform(.3, 1, 4) * [1, .8, .6, .5]), U(r, .05, .25))


def finish(x, r, wet=.10, hz=7000, drive=1.6, color=None, cut=60):
    n = len(x); y = S.conv(x, near_ir(r, 8, .05, .05, hz)).mean(1)[:n] if wet else x; y = S.hp(x * (1 - wet) + y * (.35 + wet), cut, 2)
    if color:
        y = S.match(y, color, 8)
    return S.trim(S.sat(y / (np.abs(y).max() + 1e-9), drive))


@sound("imp_concrete", "impacts", variants=6, punch=-21, pitch=.06, vary_db=1.0, prio=80)
def imp_concrete(r, v):
    n = N(.55); x = crack(n, r, .10, 1800, .010) + S.svf(S.white(n, r), U(r, 850, 1500), 1.6, "bp") * S.fall(n, .032) * .9 + S.svf(S.white(n, r), U(r, 230, 330), 1.2, "bp") * S.fall(n, .038) * .8
    dust = S.bp(S.white(n, r), 700, 5200, 1) * S.swell(n, .010, .22) * .10; debris = S.grains(n, r, lambda u: 210 * (1 - u) ** 2.2, chip, .018, .50, lambda u: .30 * (1 - u)); return finish(x + dust + debris, r, .12, color=[(100, -12), (200, -5), (400, -3), (900, 0), (2000, -1), (4000, -3), (8000, -7), (14000, -14)])


@sound("imp_metal", "impacts", variants=6, punch=-20, pitch=.07, vary_db=1.0, prio=80)
def imp_metal(r, v):
    n = N(.70); f0 = U(r, 420, 880); f = S.plate(f0, U(r, 1.2, 1.9), 22) * (1 + .012 * r.standard_normal(22)); a = r.uniform(.25, 1, 22) * db(-1.1 * np.arange(22)); ring = S.contact(S.modal(n, f, U(r, .20, .42) * (f / f0) ** -.55, a, r.uniform(0, 6, 22)), .07); x = crack(n, r, .08, 2500, .008) * .9 + ring / np.abs(ring).max() * .75 + S.svf(S.white(n, r), 260, 1.3, "bp") * S.fall(n, .03) * .5
    zing = S.tone(U(r, 3200, 5200) * np.exp(-T(n) * U(r, .4, 1.6))) * S.fall(n, .16) * .10; return finish(x + zing, r, .08, 9000, 1.5, [(150, -14), (300, -7), (600, -2), (1200, 0), (2500, -1), (5000, -3), (9000, -7), (15000, -15)])


@sound("imp_wood", "impacts", variants=5, punch=-21.5, pitch=.07, vary_db=1.0, prio=80)
def imp_wood(r, v):
    n = N(.36); f, t60, a = S.modes(r, 12, U(r, 170, 240), 2600, .050, .012, -2.2, 1.2); x = crack(n, r, .16, 1100, .008) * .7 + S.norm(S.contact(S.modal(n, f, t60, a), .25)) * 1.0
    splinter = S.grains(n, r, lambda u: 260 * (1 - u) ** 3, lambda q: chip(q, 900, 4200, .008), .004, .22, lambda u: .34 * (1 - u)); return finish(x + splinter + S.bp(S.white(n, r), 500, 3000, 1) * S.swell(n, .004, .07) * .10, r, .10, 5000, 1.7, [(80, -14), (160, -4), (320, 0), (640, -1), (1300, -3), (2600, -6), (5000, -10), (10000, -18)])


def tinkle(r, lo=2600, hi=11500):
    """One glass splinter ringing briefly."""
    n = N(.20); f0 = lo * (hi / lo) ** r.random() ** 1.0; f = f0 * np.array([1, 1.83, 2.69, 3.45]) * (1 + .03 * r.standard_normal(4)); return S.contact(S.modal(n, f, U(r, .025, .13) * np.array([1, .7, .5, .35]), np.array([1, .6, .4, .25]) * r.uniform(.3, 1, 4), r.uniform(0, 6, 4)), .04)


@sound("imp_glass", "impacts", variants=5, punch=-21, pitch=.05, vary_db=1.0, prio=80)
def imp_glass(r, v):
    n = N(.75); x = crack(n, r, .07, 3500, .012) * 1.0; f = S.plate(U(r, 900, 1500), 1.4, 16); x += S.norm(S.contact(S.modal(n, f, U(r, .03, .07) * (f / f[0]) ** -.4, r.uniform(.2, 1, 16) * db(-.8 * np.arange(16))), .05)) * .6
    return finish(x + S.grains(n, r, lambda u: 120 * (1 - u) ** 1.6, tinkle, .012, .68, lambda u: .40 * (1 - u) ** .7), r, .10, 11000, 1.3, [(200, -20), (500, -11), (1000, -6), (2000, -3), (4000, 0), (7000, -1), (11000, -4), (16000, -10)], 150)


@sound("imp_flesh", "impacts", variants=6, punch=-21.5, pitch=.08, vary_db=1.0, prio=95)
def imp_flesh(r, v):
    n = N(.30); t = T(n); thud = S.tone(U(r, 78, 96) + 120 * np.exp(-t / .010)) * S.fall(n, .075) * np.minimum(1, t / .001); slap = S.svf(S.white(n, r), 420 + 1500 * np.exp(-t / .009), 1.0, "lp") * S.fall(n, .040); wet = S.svf(S.white(n, r), U(r, 900, 1500) + 700 * S.smooth_noise(n, r, 60), 3.0, "bp") * S.swell(n, .006, .10) * np.maximum(0, .6 + .8 * S.smooth_noise(n, r, 120))
    drops = S.grains(n, r, 60, lambda q: bubble(q, 600, 2400), .02, .16, lambda u: .16 * (1 - u)); return finish(thud * .9 + slap * 1.0 + wet * .42 + drops, r, .05, 4000, 2.0, [(50, -10), (90, -2), (180, 0), (360, -2), (720, -5), (1400, -7), (2800, -11), (5600, -18), (11000, -30)], 45)


def bubble(r, lo=500, hi=2600):
    """A droplet: tiny rising chirp of a closing air bubble."""
    n = N(.04); t = T(n); f = lo * (hi / lo) ** r.random(); return S.tone(f * (1 + U(r, 1.5, 9) * t)) * S.fall(n, U(r, .008, .030)) * np.minimum(1, t / .0008)


@sound("imp_cardboard", "impacts", variants=5, punch=-22.5, pitch=.07, vary_db=1.0, prio=75)
def imp_cardboard(r, v):
    n = N(.32); f, t60, a = S.modes(r, 9, U(r, 110, 170), 900, .055, .018, -2.5); box = S.norm(S.contact(S.modal(n, f, t60, a), .7)); rip = S.bp(S.white(n, r), 700, 4800, 1) * S.fall(n, .040) * np.maximum(0, .7 + .7 * S.smooth_noise(n, r, 300)); flut = S.bp(S.white(n, r), 400, 2600, 1) * S.swell(n, .012, .13) * np.maximum(0, S.smooth_noise(n, r, 70)); return finish(box + rip * .55 + flut * .16 + crack(n, r, .2, 900, .006) * .3, r, .08, 3500, 1.6, [(60, -12), (110, -2), (220, 0), (440, -2), (880, -4), (1800, -7), (3600, -12), (7200, -20), (14000, -32)])


@sound("imp_plastic", "impacts", variants=5, punch=-22, pitch=.07, vary_db=1.0, prio=75)
def imp_plastic(r, v):
    n = N(.30); f, t60, a = S.modes(r, 12, U(r, 340, 560), 5200, .034, .008, -1.6, 1.1); x = crack(n, r, .13, 1600, .007) * .8 + S.norm(S.contact(S.modal(n, f, t60, a), .14)) * .9; bits = S.grains(n, r, lambda u: 90 * (1 - u) ** 2, lambda q: chip(q, 900, 3800, .012), .02, .28, lambda u: .28 * (1 - u)); return finish(x + bits, r, .08, 6000, 1.6, [(120, -15), (250, -7), (500, -1), (1000, 0), (2000, -2), (4000, -5), (8000, -11), (14000, -20)])


@sound("imp_armor", "impacts", variants=5, punch=-20, pitch=.05, vary_db=.8, prio=100)
def imp_armor(r, v):
    n = N(.38); t = T(n); f, t60, a = S.modes(r, 14, U(r, 900, 1250), 7800, .070, .018, -1.6, 1.0); x = crack(n, r, .09, 2600, .009) * 1.0 + S.norm(S.contact(S.modal(n, f, t60, a), .07)) * .8 + S.tone(118 + 160 * np.exp(-t / .008)) * S.fall(n, .06) * np.minimum(1, t / .0008) * .9 + S.svf(S.white(n, r), 480, 1.4, "bp") * S.fall(n, .03) * .6; return finish(x, r, .06, 9000, 1.8, [(70, -12), (130, -3), (260, -4), (520, -4), (1000, -1), (2000, 0), (4000, -2), (8000, -6), (14000, -13)])


@sound("imp_shield", "impacts", variants=4, punch=-19.5, pitch=.05, vary_db=.8, prio=100)
def imp_shield(r, v):
    n = N(.75); f = S.plate(U(r, 215, 260), 1.75, 26) * (1 + .01 * r.standard_normal(26)); a = r.uniform(.3, 1, 26) * db(-.85 * np.arange(26)); ring = S.norm(S.contact(S.modal(n, f, U(r, .26, .36) * (f / f[0]) ** -.6, a, r.uniform(0, 6, 26)), .16)); x = crack(n, r, .12, 1600, .010) * .9 + ring * .9 + S.svf(S.white(n, r), 170, 1.2, "bp") * S.fall(n, .05) * .9; return finish(x, r, .08, 7000, 1.7, [(80, -10), (160, -2), (320, 0), (640, -1), (1300, -2), (2600, -4), (5200, -9), (10000, -16)])


# where a round lands on a person is heard: the head is a dry crack without any meat in it, the leg a blunt knock through cloth, and a whole charge of shot up close is a door that falls on him
@sound("imp_head", "impacts", variants=5, punch=-16.5, pitch=.04, vary_db=.6, prio=130)
def imp_head(r, v):
    """One hard, dry crack like a nut, a second one right behind it where cap and shell give way, a short bright ring."""
    n = N(.30); t = T(n); f, t60, a = S.modes(r, 9, U(r, 2050, 2400), 8200, .070, .020, -1.5, 1.0); shell = S.norm(S.contact(S.modal(n, f, t60, a), .04)); knock = S.tone(U(r, 560, 640) * (1 + .9 * np.exp(-t / .003))) * S.fall(n, .045) * np.minimum(1, t / .0003)
    x = crack(n, r, .045, 3600, .008) * 1.1 + shell * .95 + knock * .85; S.add(x, crack(N(.05), r, .05, 2600, .010), U(r, .011, .016), .42); x += S.grains(n, r, lambda u: 150 * (1 - u) ** 2, lambda q: chip(q, 2200, 7600, .012), .012, .16, lambda u: .16 * (1 - u))
    return finish(x, r, .07, 11000, 1.5, [(150, -20), (300, -9), (600, -1), (1000, -4), (1800, -3), (3000, 0), (5000, -1), (8000, -5), (14000, -13)], 140)


@sound("imp_leg", "impacts", variants=4, punch=-21, pitch=.06, vary_db=.8, prio=95)
def imp_leg(r, v):
    n = N(.24); t = T(n); dull = S.tone(U(r, 92, 108) + 60 * np.exp(-t / .012)) * S.fall(n, .085) * np.minimum(1, t / .003); knock = S.svf(S.white(n, r), 260 + 320 * np.exp(-t / .010), 1.1, "lp") * S.swell(n, .003, .050); rag = S.bp(S.white(n, r), 350, 1300, 1) * S.swell(n, .014, .11) * np.maximum(0, .6 + .7 * S.smooth_noise(n, r, 90)) * .16
    return finish(dull + knock / np.abs(knock).max() * .9 + rag, r, .04, 1800, 1.4, [(50, -12), (90, -1), (180, 0), (360, -3), (720, -10), (1400, -18), (2800, -28), (5600, -42)], 45)


@sound("imp_slam", "impacts", variants=4, punch=-12.5, pitch=.04, vary_db=.6, prio=165)
def imp_slam(r, v):
    """The push first, low enough to feel, then everything he carries, and his breath."""
    n = N(.55); t = T(n); push = S.tone(U(r, 42, 47) + 64 * np.exp(-t / .028)) * S.fall(n, .27) * np.minimum(1, t / .002); fist = S.svf(S.white(n, r), 160 + 1500 * np.exp(-t / .010), .9, "lp") * S.fall(n, .080); x = push * 1.15 + fist / np.abs(fist).max() * 1.0; S.add(x, imp_flesh(r, v), .004, .55)
    for _ in range(6):                                                                         # buckles, magazines, the rifle in his hands
        S.add(x, clack(r, U(r, .5, 1.2), .5, .8, .8, .10, U(r, .2, .8)), U(r, .012, .10), U(r, .08, .20))
    breath = S.svf(S.white(n, r), 700 - 260 * t / .3, 1.3, "bp") * S.swell(n, .035, .20) * np.maximum(0, .8 + .4 * S.smooth_noise(n, r, 40)); x += breath / np.abs(breath).max() * .17
    return finish(x, r, .08, 4200, 2.2, [(35, -4), (55, 0), (90, -1), (180, -3), (360, -5), (720, -8), (1400, -11), (2800, -15), (5600, -21), (11000, -31)], 34)


@sound("helmet_fall", "impacts", variants=4, punch=-24, pitch=.07, vary_db=1.0, prio=86)
def helmet_fall(r, v):
    """An empty helmet on a hard floor: a hollow knock, two or three bounces, then it rocks on its rim until it lies. The buckle of the strap ticks along."""
    n = N(1.25); x = np.zeros(n); f = np.array([430, 760, 1180, 1720, 2450, 3500, 5200]) * U(r, .92, 1.09); life = np.array([.075, .070, .055, .045, .032, .022, .014])
    def knock(size, rim):                                                                      # size: how hard, rim: 0 on the dome (hollow), 1 on the edge (thin and bright)
        m = N(.20); a = np.array([1.0, .80, .60, .42, .30, .20, .12]) * r.uniform(.6, 1.2, 7) * np.array([1 - .6 * rim, 1 - .3 * rim, 1, 1, 1 + .5 * rim, 1 + rim, 1 + 1.4 * rim])
        y = S.contact(S.modal(m, f * r.uniform(.985, 1.015, 7), life, a, r.uniform(0, 6, 7)), .55 - .25 * rim); y = y / np.abs(y).max(); return (y + crack(m, r, .10, 1900, .007) * .30) * size
    at, g, step = .001, 1.0, U(r, .19, .25)
    for k in range(int(r.integers(3, 5))):
        S.add(x, knock(g, U(r, 0, .35) if k == 0 else U(r, .2, .9)), at, 1.0); S.add(x, chip(r, 2600, 8200, .018), at + U(r, .006, .030), .16 * g); at += step; step *= U(r, .56, .70); g *= U(r, .40, .54)
    gap = U(r, .072, .092); g = max(g, .13); side = 0
    while at < 1.08 and g > .012:                                                              # from rim to rim, faster and weaker
        S.add(x, knock(g, .55 + .4 * side), at, 1.0); side = 1 - side; at += gap; gap *= .90; g *= .80
        if gap < .022: break
    return finish(x, r, .12, 6500, 1.4, [(110, -24), (220, -12), (430, -1), (760, 0), (1200, -2), (2400, -6), (4800, -13), (9600, -24)], 130)


@sound("whizz", "impacts", variants=8, punch=-19, pitch=.08, vary_db=1.0, prio=140)
def whizz(r, v):
    """A round passing your head: a small shock snap for fast ones, then torn air falling in pitch. Even numbers snap, odd ones only hiss by."""
    n = N(.36); t = T(n); at = .055; d = np.sqrt((1.0 * U(r, .5, .9)) ** 2 + (330 * (t - at)) ** 2); near = (d.min() / d) ** .85; dop = 1 - .42 * np.tanh((t - at) / .012); air = S.svf(S.white(n, r), U(r, 2600, 3800) * dop, 1.8, "bp") + .5 * S.svf(S.white(n, r), U(r, 5200, 7600) * dop, 2.5, "bp"); tail = S.svf(S.white(n, r), 1500 * dop, .9, "bp") * S.swell(n, at + .01, .16) * .22; x = air * near * 1.4 + tail
    if v % 2 == 0:
        k = N(at - .004); s = S.blast(n, .16, k / 48000) * 1.0 - S.blast(n, .16, k / 48000 + .00033) * .9; x = x * .55 + s * 1.9 + S.hp(S.white(n, r), 3200, 1) * S.fall(n, .010, k / 48000) * .55
    else:
        x += S.tone(U(r, 1500, 2300) * dop) * near ** 2 * .22 * (1 + .5 * np.sin(S.TAU * U(r, 90, 160) * t))
    x = S.hp(x, 260, 2); return S.fades(S.sat(x / np.abs(x).max(), 1.4), .002, .12)


@sound("ricochet", "impacts", variants=6, punch=-23, pitch=.08, vary_db=1.0, prio=85)
def ricochet(r, v):
    """A tumbling, flattened bullet: a whine that sags while it wobbles, thrown off with a chip of metal."""
    n = N(U(r, .55, .85)); t = T(n); f0 = U(r, 2300, 4200); sag = U(r, .35, .60); T1 = n / 48000; f = f0 * (1 - sag * (t / T1) ** U(r, .6, 1.2)) * (1 + .012 * S.smooth_noise(n, r, 14)); wob = U(r, 55, 120) * (1 - .45 * t / T1); am = 1 - .55 * (.5 + .5 * np.sin(S.TAU * np.cumsum(wob) / 48000)); w = S.tone(f) + .35 * S.tone(f * 2.02) + .16 * S.tone(f * 3.01); nz = S.svf(S.white(n, r), f, 9, "bp") * 1.6; env = np.minimum(1, t / .012) * np.exp(-t / (T1 * .30)); x = (w * .6 + nz) * am * env * .5; x[:N(.05)] += imp_metal(r, v)[:N(.05)] * .5 * np.linspace(1, 0, N(.05)); return S.fades(S.hp(x, 400), 0, .1)


# ------------------------------------------------------------------ blades
@sound("knife_swing", "impacts", variants=4, punch=-29, pitch=.07, vary_db=.8)
def knife_swing(r, v):
    n = N(.26); t = T(n); e = np.exp(-((t - .085) / .036) ** 2); x = S.svf(S.white(n, r), 700 + 2600 * e, 1.5, "bp") * e + S.svf(S.white(n, r), 5200, 2.5, "bp") * e ** 2 * .22; return S.fades(S.hp(x, 200), .004, .05)


@sound("knife_hit", "impacts", variants=4, punch=-16.5, pitch=.05, vary_db=.6, prio=175)
def knife_hit(r, v):
    """A heavy blade driven in up to the guard: the fist lands (a low, short thud), cloth and web gear give way, then it is wet."""
    x = imp_flesh(r, v); n = N(.42); t = T(n); y = np.zeros(n); S.add(y, x, .006, .75); fist = S.tone(U(r, 56, 64) * (1 + 1.5 * np.exp(-t / .012))) * S.fall(n, .15) * np.minimum(1, t / .0016); knock = S.svf(S.white(n, r), 210 + 900 * np.exp(-t / .008), .9, "lp") * S.fall(n, .060); y += fist * 1.05 + knock / np.abs(knock).max() * .80
    y += S.svf(S.white(n, r), 2400 + 2500 * np.exp(-t / .03), 1.6, "bp") * S.swell(n, .010, .10) * np.maximum(0, .7 + .6 * S.smooth_noise(n, r, 180)) * .34; S.add(y, clack(r, .8, .5, 1.0, .7, .12, .35), .004, .28); y += S.grains(n, r, lambda u: 190 * (1 - u) ** 2, lambda q: clack(q, U(q, .3, .5), .25, .7, .6, .05, .8), .008, .11, lambda u: .15 * (1 - u))
    return S.trim(S.sat(S.match(S.hp(y / np.abs(y).max(), 38, 2), [(45, -4), (70, 0), (120, -1), (240, -2), (480, -3), (1000, -5), (2000, -7), (4000, -10), (8000, -17), (14000, -27)], 7), 1.9))


# ------------------------------------------------------------------ blasts
def boom(r, seconds, ms, thump, crackle, color, rubble=1.0, hall_db=-7, drive=3.0, t60=1.0):
    """Near explosion, stereo: shock, fireball roar, ground thump, falling rubble, and the hall shouting back."""
    n = N(seconds); t = T(n); f0, f1, gl, tt = thump; shock = S.blast(n, ms, .0005) + S.blast(n, ms * 1.4, .0005 + ms * .0040) * -.45 + S.blast(n, ms * .9, .013) * .4; out = np.zeros((n, 2))
    lowtone = S.tone((f1 + (f0 - f1) * np.exp(-t / gl))) * S.fall(n, tt) * np.minimum(1, t / .002)
    for c in range(2):
        roar = S.svf(S.white(n, r), 260 + 7500 * np.exp(-t / (.050 * t60)), .8, "lp") * S.fall(n, .62 * t60) * np.maximum(.15, 1 + .5 * S.smooth_noise(n, r, 60) + .3 * S.smooth_noise(n, r, 11)); low = S.hp(S.svf(S.white(n, r), 75 + 130 * np.exp(-t / .12), .9, "lp"), 26, 2) * S.fall(n, 1.0 * t60) * np.minimum(1, t / .006); out[:, c] = shock * 1.5 + roar / np.abs(roar).max() * 1.15 + low / np.abs(low).max() * .95 + lowtone * .85
    x = S.conv(out.mean(1), near_ir(r, 22, .11, .20, 8000))[:n] * .55 + out; x = S.match(S.hp(x, 26, 2), color, 9); x /= np.abs(x).max(); x = S.sat(x, drive); x = S.compress(x, -14, 3.0, .002, .16); x /= np.abs(x).max()
    k = S.hall(2.0, 2.8, seed="boom", diffuse=1.2); h = S.conv(out.mean(1)[:N(.6)], k)[:n]; h = S.hp(S.lp(h, 3800, 1), 45); h = S.compress(h / np.abs(h).max(), -22, 2.5, .005, .2); x = x * (np.cos(np.pi / 2 * np.clip((t - seconds * .3) / (seconds * .7), 0, 1)) ** 2)[:, None] + h / np.abs(h).max() * db(hall_db) * np.minimum(1, t / .05)[:, None]
    if rubble:
        def bit(q):
            z = N(.12); s = U(q, .35, 1.0); f = np.sort(q.uniform(380, 3400, 5)) / s; return S.contact(S.modal(z, f, .030 * q.uniform(.4, 1.6, 5) * s, q.uniform(.2, 1, 5)), U(q, .15, .6))
        x += S.grains(n, r, lambda u: crackle * u ** .5 * (1 - u) ** 2.6 * 4, bit, .10, seconds * .85, lambda u: .16 * (1 - u) ** .8 * rubble, 2)
    return S.limit(S.fades(S.norm(x, 1.15), 0, .4), .97, .0008, .05)


BOOM = [(25, -9), (40, -1), (63, 0), (100, 0), (160, -2), (250, -3), (400, -4), (630, -5), (1000, -6), (1600, -8), (2500, -10), (4000, -13), (6300, -16), (10000, -21), (16000, -29)]


@sound("explosion", "impacts", variants=4, punch=-5.5, pitch=.05, vary_db=.4, prio=240)
def explosion(r, v):
    return boom(r, 3.0, U(r, 3.0, 4.2), (110, 33, .07, .55), 90, BOOM)


@sound("explosion_dart", "impacts", variants=3, punch=-8.5, pitch=.04, vary_db=.4, prio=225)
def explosion_dart(r, v):
    """The Dart Blaster's burst: a tight crack wrapped in a falling electric howl."""
    x = boom(r, 1.7, 1.5, (170, 48, .05, .30), 40, [(40, -7), (63, -1), (100, 0), (160, -1), (250, -2), (400, -2), (630, -3), (1000, -3), (1600, -4), (2500, -5), (4000, -8), (6300, -12), (10000, -18)], .5, -11, 2.8, .55); n = len(x); t = T(n); f = 180 + 1500 * np.exp(-t / .10); w = np.tanh(1.6 * (S.tone(f) + .6 * S.tone(f * 1.494))) * S.fall(n, .50); zap = S.hp(S.white(n, r), 2500, 1) * (S.smooth_noise(n, r, 500) > .7) * S.fall(n, .5); return S.limit(S.norm(x + np.stack([w * .26 + zap * .10, S.shift(w, .0007) * .26 + S.shift(zap, .003) * .10], 1), 1.0), .97)


@sound("explosion_far", "impacts", variants=3, punch=-12.5, pitch=.06, vary_db=.8, prio=200, half=True)
def explosion_far(r, v):
    n = N(3.4); t = T(n); d = S.blast(N(.6), 5, .001) + S.svf(S.white(N(.6), r), 900 * np.exp(-T(N(.6)) / .1) + 180, .8, "lp") * S.fall(N(.6), .5) * .8; ir = S.hall(55, 2.8, (3.2, 3.0, 2.5, 1.9, 1.2, .7, .35, .2), direct=6, seed=f"boomfar{v}"); y = S.conv(d, ir)[N(.155):][:n].mean(1); y = np.pad(y, (0, n - len(y))); rum = S.hp(S.lp(S.white(n, r), 85, 2), 28, 2) * np.minimum(1, t / .05) * S.fall(n, 2.4) * np.maximum(.1, 1 + .6 * S.smooth_noise(n, r, 5)); y = y / np.abs(y).max() + rum / np.abs(rum).max() * .55; y = S.match(S.hp(y, 28, 2), [(25, -8), (40, -1), (63, 0), (100, -1), (160, -3), (250, -6), (400, -9), (630, -13), (1000, -17), (2000, -25), (4000, -36)], 9); return S.fades(S.sat(y / np.abs(y).max(), 1.8), 0, 1.0)


@sound("frag_pin", "impacts", variants=2, punch=-29, pitch=.03, pcm=True, prio=150)
def frag_pin(r, v):
    n = N(.55); y = np.zeros(n); S.add(y, slide(r, .07, 2200, 9000, "in"), 0, .35); S.add(y, clack(r, .45, 1.3, 1.3, .15, .12), .065, .8); f = np.array([4150, 4210, 6900, 9400]) * (1 + .02 * r.standard_normal()); S.add(y, S.modal(N(.3), f, [.22, .20, .12, .07], [.5, .4, .3, .2]), .072, .30); S.add(y, clack(r, .8, 1.0, 1.0, .5), .27, .75); S.add(y, clack(r, .5, 1.0, 1.2, .2, .1), .295, .4); return S.trim(close_room(y))


@sound("frag_bounce", "impacts", variants=5, punch=-23, pitch=.08, vary_db=1.0, prio=150)
def frag_bounce(r, v):
    n = N(.30); f = np.array([U(r, 620, 760), U(r, 1500, 1750), U(r, 2700, 3200), U(r, 4300, 5100), U(r, 6200, 7400)]); x = S.contact(S.modal(n, f, [.060, .075, .055, .03, .02], [1, .8, .55, .4, .25], r.uniform(0, 6, 5)), .12) + S.bp(S.white(n, r), 900, 7000, 1) * S.fall(n, .012) * .5; y = np.zeros(n); S.add(y, S.norm(x), 0, 1); S.add(y, clack(r, .4, 1.1, 1.2, .2, .08), .012, .3); return finish(y, r, .08, 7000, 1.4)


@sound("frag_stick", "impacts", variants=3, punch=-19.5, pitch=.05, vary_db=.8, prio=160)
def frag_stick(r, v):
    """A grenade that sticks: the slap of the sticky pads, short and wet, a small knock of the case and a tick of the fuse behind it."""
    n = N(.26); t = T(n); y = np.zeros(n); slap = S.svf(S.white(n, r), 420 + 3600 * np.exp(-t / .012), 1.1, "lp") * S.fall(n, .034); thud = S.tone(150 + 170 * np.exp(-t / .018)) * S.fall(n, .045)
    S.add(y, slap, 0, .9); S.add(y, thud, 0, .8); S.add(y, clack(r, .5, .7, .9, .3, .10, .7), .004, .30); k = N(.09); S.add(y, S.bp(S.white(k, r), 900, 4200, 1) * np.minimum(1, T(k) / .012) * S.fall(k, .03), .040, .22); S.add(y, clack(r, .3, .25, .5, .2, .05, .9), .135, .16)
    return S.trim(close_room(S.lp(y, 9500, 1)))


@sound("claymore_arm", "impacts", variants=1, punch=-26, pcm=True, prio=150)
def claymore_arm(r, v):
    """Legs unfold, a switch, two dry beeps of our own pitch."""
    n = N(1.15); y = np.zeros(n); [S.add(y, clack(r, .7, .6, 1.0, .5, .12, .6), t, g) for t, g in ((0, .5), (.09, .45), (.24, .7), (.50, .85))]
    for t, f in ((.66, 2093 * .94), (.80, 2489 * .94)):
        k = N(.075); S.add(y, (np.sign(S.tone(np.full(k, f))) * .35 + S.tone(np.full(k, f * 2)) * .2) * np.sin(np.pi * np.linspace(0, 1, k)) ** .15, t, .16)
    return S.trim(close_room(S.lp(y, 9000, 1)))


@sound("bomb_beep", "impacts", variants=1, punch=-15.5, pcm=True, prio=232)
def bomb_beep(r, v):
    """One beep of what a dead Bomber wears: a cheap buzzer, hard and thin, that cuts through a fight. The game plays it again and again, faster and higher every time (bomb_beeps in defs.h)."""
    n = N(.14); y = np.zeros(n); k = N(.058); u = np.linspace(0, 1, k); f = np.full(k, 2637.); w = np.tanh(3. * (S.tone(f) + .35 * S.tone(f * 2.003) + .22 * S.tone(f * 3))) * np.minimum(1, u * 24) * np.minimum(1, (1 - u) * 9)
    S.add(y, w, 0, .5); S.add(y, clack(r, .35, .3, .6, .3, .06, .8), 0, .10); return S.trim(close_room(S.lp(y, 11000, 1)))


@sound("smoke_hiss", "impacts", variants=2, punch=-24, pitch=.04, prio=130)
def smoke_hiss(r, v):
    n = N(5.0); t = T(n); pop = S.svf(S.white(n, r), 500 + 2500 * np.exp(-t / .02), 1.0, "lp") * S.fall(n, .09); gas = S.bp(S.white(n, r), 900, 9500, 1) * np.minimum(1, t / .10) * np.exp(-np.maximum(0, t - 1.5) / 1.3) * np.maximum(.3, 1 + .18 * S.smooth_noise(n, r, 9) + .12 * S.smooth_noise(n, r, 45)); w = S.svf(S.white(n, r), U(r, 2300, 2700) * (1 + .03 * S.smooth_noise(n, r, 5)), 14, "bp") * np.minimum(1, t / .2) * np.exp(-np.maximum(0, t - 1.0) / 1.2); x = pop * 1.3 + gas * .30 + w * .22; S.add(x, clack(r, .7, .8, 1.0, .5), 0, .5); return S.fades(S.hp(x, 180), 0, 1.2)


# ------------------------------------------------------------------ glass
def shard_fall(r, n, dens, t0, t1, lo=1800, hi=10500, ch=2, big=.0):
    """Pieces of glass reaching a concrete floor: each lands with a clink, breaks and skitters."""
    def piece(q):
        z = N(.45); y = np.zeros(z); size = q.random() ** 2; f = (lo * (hi / lo) ** (1 - size)); t, g = 0.0, 1.0
        for _ in range(int(q.integers(1, 5))):
            S.add(y, tinkle(q, f * .7, min(13000, f * 1.6)), t, g); S.add(y, S.hp(S.white(N(.006), q), 3000, 1) * S.fall(N(.006), .004), t, g * .25); t += U(q, .02, .11); g *= U(q, .35, .7)
        if size > .55 and big:
            ff = S.plate(U(q, 480, 900), 1.6, 9); S.add(y, S.contact(S.modal(N(.2), ff, .05 * (ff / ff[0]) ** -.4, q.uniform(.2, 1, 9)), .1), 0, big)
        return y
    return S.grains(n, r, dens, piece, t0, t1, lambda u: (1 - .75 * u), ch)


@sound("glass_break", "impacts", variants=4, punch=-15, pitch=.05, vary_db=.8, prio=160)
def glass_break(r, v):
    n = N(1.9); x = np.zeros((n, 2)); k = crack(n, r, .10, 3000, .020); f = S.plate(U(r, 340, 520), 1.7, 30) * (1 + .02 * r.standard_normal(30)); p = S.norm(S.contact(S.modal(n, f, .10 * (f / f[0]) ** -.35, r.uniform(.2, 1, 30), r.uniform(0, 6, 30)), .06)); split = S.grains(n, r, lambda u: 900 * (1 - u) ** 3, lambda q: tinkle(q, 2500, 12000), 0, .20, lambda u: .6 * (1 - u), 2); x += (k * 1.0 + p * .8)[:, None] + split * 1.1 + shard_fall(r, n, lambda u: 85 * np.exp(-u * 3.2), .10, 1.5, big=.5) * .55; x = S.match(S.hp(x, 130), [(150, -18), (300, -10), (600, -7), (1200, -4), (2400, -1), (4800, 0), (8000, -2), (12000, -6), (17000, -13)], 9); x = S.compress(x / np.abs(x).max(), -16, 2.5, .001, .08); return S.fades(S.sat(x / np.abs(x).max(), 1.5), 0, .3)


@sound("skylight_break", "impacts", variants=3, punch=-9.5, pitch=.03, vary_db=.4, prio=230)
def skylight_break(r, v):
    """Eighteen square meters of wired glass come down seven meters: a hard burst overhead, half a second of falling glitter, then the floor."""
    n = N(4.2); t = T(n); x = np.zeros((n, 2))
    for at, g in ((0, 1.0), (.045, .6), (.12, .75), (.21, .4)):
        k = N(.5); f = S.plate(U(r, 170, 260), 1.8, 40) * (1 + .02 * r.standard_normal(40)); p = S.norm(S.contact(S.modal(k, f, .16 * (f / f[0]) ** -.35, r.uniform(.2, 1, 40), r.uniform(0, 6, 40)), .08)) + crack(k, r, .22, 2000, .030) * 1.1 + S.svf(S.white(k, r), 210, 1.0, "bp") * S.fall(k, .11) * 1.6; S.add(x, p, at, g, U(r, -.5, .5))
    x += S.grains(n, r, lambda u: 1300 * (1 - u) ** 2.5, lambda q: tinkle(q, 2300, 12000), 0, .5, lambda u: .55 * (1 - u), 2); x += shard_fall(r, n, lambda u: 60 * u, .35, 1.12, big=.2) * .28
    x += shard_fall(r, n, lambda u: 260 * (u * 9 if u < .11 else np.exp(-(u - .11) * 4.6)), 1.10, 3.6, big=1.0) * .75; low = S.bp(S.white(n, r), 90, 420, 1) * np.where(t < 1.12, 0, S.fall(n, .35, 1.12)) * np.minimum(1, np.maximum(0, t - 1.12) / .015); x += np.stack([low, low], 1) * .5
    x = S.match(S.hp(x, 70), [(80, -13), (150, -8), (300, -6), (600, -4), (1200, -2), (2400, 0), (4800, 0), (8000, -2), (12000, -6), (17000, -13)], 9); h = S.conv(x, S.hall(7, 2.4, seed="sky"))[:n] * 1.6; x = x / np.abs(x).max() + S.lp(h, 6000, 1) / np.abs(h).max() * .20; x = S.compress(x / np.abs(x).max(), -18, 2.8, .002, .12); return S.limit(S.fades(S.norm(x, 1.25), 0, .7), .96)


# ------------------------------------------------------------------ electricity
def zap(r, seconds=.05, hz=2500):
    """One electric discharge: a burst of irregular snaps on a 120 Hz grid."""
    n = N(seconds); t = T(n); g = (np.sin(S.TAU * 60 * t + U(r, 0, 6)) ** 2) ** 3; k = S.white(n, r) * (np.abs(S.white(n, r)) > 1.9); k = S.svf(k, U(r, .7, 1.6) * hz, .9, "bp") + S.hp(k, 4500, 1) * .5; return k * g * S.fall(n, seconds * 1.5)


@sound("spark", "impacts", variants=6, punch=-23, pitch=.08, vary_db=1.5, prio=105)
def spark(r, v):
    n = N(.55); x = np.zeros(n); t = 0.0; S.add(x, crack(N(.06), r, .06, 3000, .010), 0, .9)
    while t < .34:
        S.add(x, zap(r, U(r, .015, .07), U(r, 1800, 4200)), t, U(r, .3, 1) * (1 - t / .5)); t += r.exponential(.035)
    hum = S.square(np.full(n, 120.0), .3) * S.fall(n, .16) * .12; drops = S.grains(n, r, lambda u: 160 * (1 - u), lambda q: chip(q, 4000, 11000, .006), .05, .5, lambda u: .16 * (1 - u)); return S.trim(S.sat(S.hp(x + S.lp(hum, 1800) + drops, 250) * 1.0, 1.5))

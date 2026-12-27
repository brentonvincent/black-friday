"""The second level of the store: ladders, steel gratings, tear plate, stair treads, the vinyl tiles of the office, carpet and the plywood of the loft, under six kinds of feet, and what falls on them.
A step is built from who walks (WALK) and what he walks on (FLOOR): a foot never knows the floor, a floor never knows the foot, so thirty-six sounds stay one family.
Whoever stands below hears the underside as well (`over_*`): the deck booms, the panel rattles in its frame. The mixer knows left and right but no height, so these layers carry the mark the ear itself
uses for "above": more between 7 and 9.5 kHz, a hole around 4 kHz."""
import numpy as np
from recipes import sound, register
import synth as S
from synth import N, T, db
from guns import clack, slide, cloth, close_room, case_drop, shell_drop
from impacts import chip, crack, bubble, finish, frag_bounce
from foley import thud, sole, scuff
from creatures import motor

U = lambda r, a, b: r.uniform(a, b)
top = lambda x: x / (np.abs(x).max() + 1e-9)


# ------------------------------------------------------------------ steel
def grid(r, n, ms=.3, low=1.0, bright=1.0, damp=1.0):
    """A panel of bar grating struck once. Its bars bend over a span of 1.6 m (26 Hz times k squared), the short pieces between two cross rods all answer around 1.5 kHz: the "chank" by which one knows it. Thin edges sing above."""
    k = np.arange(2, 13); f1 = 26.5 * U(r, .92, 1.08) * k ** 2 * (1 + .02 * r.standard_normal(11)); t1 = .30 * (f1 / 110) ** -.36 * r.uniform(.7, 1.3, 11); a1 = low * db(-2.0 * np.log2(f1 / 106)) * r.uniform(.45, 1, 11)
    f2 = U(r, 1380, 1760) * (1 + .17 * np.linspace(-1, 1, 20) + .03 * r.standard_normal(20)); t2 = U(r, .27, .38) * r.uniform(.5, 1.5, 20); a2 = .36 * r.uniform(.25, 1, 20)
    f3 = np.sort(r.uniform(2700, 8200, 18)); t3 = .19 * (f3 / 3000) ** -.7 * r.uniform(.6, 1.5, 18); a3 = .17 * bright * r.uniform(.25, 1, 18) * (f3 / 3000) ** -.5
    x = S.modal(n, np.concatenate([f1, f2, f3]), np.concatenate([t1, t2, t3]) * damp, np.concatenate([a1, a2, a3]), r.uniform(0, S.TAU, 49)); return top(S.contact(x, ms))


def rattle(r, n, at, count, gap, level, bright=1.2):
    """The panel jumps in its frame: a few hard little contacts, each one weaker and closer to the last."""
    y = np.zeros(n); g = level
    for _ in range(count):
        m = min(n, N(.16)); S.add(y, S.hp(grid(r, m, .07, .15, bright, .75), 420, 1), at, g * U(r, .7, 1.2)); at += gap * U(r, .6, 1.35); gap *= .80; g *= U(r, .55, .80)
    return y


def beam(r, n, f, t60, web=.5):
    """The channels that carry it: a short low boom, and their webs above."""
    t = T(n); x = S.tone(f * (1 + .35 * np.exp(-t / .012))) * S.fall(n, t60) * np.minimum(1, t / .002); w = f * np.array([2.3, 3.4, 4.9, 6.2]) * (1 + .05 * r.standard_normal(4)); return x + S.contact(S.modal(n, w, t60 * np.array([.7, .5, .4, .3]), web * r.uniform(.3, 1, 4) * [1, .8, .5, .4], r.uniform(0, 6, 4)), .8)


def tube(r, n, f0=640., t60=.10, ms=.25):
    """A rung: half a meter of thick tube between two rails, a hand on it."""
    f = f0 * np.array([1, 2.76, 5.40, 8.93]) * (1 + .015 * r.standard_normal(4)); f = np.concatenate([f, f[:2] * 1.022]); return top(S.contact(S.modal(n, f, t60 * np.array([1, .7, .45, .3, .9, .6]), np.array([1, .55, .28, .12, .5, .25]) * r.uniform(.6, 1, 6), r.uniform(0, 6, 6)), ms))


# ------------------------------------------------------------------ floors: what they answer to one contact. w: weight of the walker, 1 = a person
def on_grate(r, n, ms, w):
    y = grid(r, n, ms, .55 + .45 * w, 1.0) + beam(r, n, U(r, 88, 104) * w ** -.35, .13 + .05 * w) * (.45 + .25 * w); return y + rattle(r, n, U(r, .012, .022), 1 + int(round(1.6 * w)), .024 + .008 * w, .16 + .11 * w)


def on_plate(r, n, ms, w):
    f = S.plate(U(r, 70, 86) * w ** -.22, U(r, 1.45, 1.8), 40) * (1 + .012 * r.standard_normal(40)); x = S.contact(S.modal(n, f, U(r, .26, .36) * (f / f[0]) ** -.52, r.uniform(.25, 1, 40) * db(-.42 * np.arange(40)), r.uniform(0, 6, 40)), ms + .25)
    return top(x) + beam(r, n, U(r, 60, 70) * w ** -.3, .20, .3) * .5 * w ** .5


def on_stair(r, n, ms, w):
    f = S.plate(U(r, 205, 285) * w ** -.12, 4.6, 26) * (1 + .015 * r.standard_normal(26)); x = S.contact(S.modal(n, f, U(r, .13, .18) * (f / f[0]) ** -.42, r.uniform(.3, 1, 26) * db(-.50 * np.arange(26)), r.uniform(0, 6, 26)), ms + .08)
    rail = S.modal(n, U(r, 560, 760) * np.array([1, 1.71, 2.62]), [.30, .22, .15], [.09, .06, .03], r.uniform(0, 6, 3)); return top(x) + rail * w + beam(r, n, U(r, 104, 122) * w ** -.3, .12) * .5 * w ** .5


def on_rug(r, n, ms, w):
    m = min(n, N(.17)); y = np.zeros(n); f = np.array([66, 97, 152, 226]) * w ** -.25 * (1 + .04 * r.standard_normal(4)); y += top(S.contact(S.modal(n, f, [.150, .115, .075, .050], [1, .75, .5, .30], r.uniform(0, .6, 4)), 2.6)); z = S.bp(S.white(m, r), 260, 2300, 1) * S.swell(m, .006, .055); y[:m] += top(z) * .30; return y


def on_ply(r, n, ms, w):
    f, t60, a = S.modes(r, 14, U(r, 112, 138) * w ** -.2, 2100, .095, .018, -2.3, 1.15); x = top(S.contact(S.modal(n, f, t60, a), .7)); y = x + beam(r, n, U(r, 58, 68) * w ** -.2, .12, .2) * .55; m = min(n, N(.10)); slap = top(S.contact(S.modal(m, f[2:9] * 1.13, t60[2:9] * .7, a[2:9]), .30)); S.add(y, slap, U(r, .011, .021), .26 + .10 * w)      # the board comes down on its joist
    return y + S.grains(n, r, lambda u: 120 * (1 - u) ** 2, lambda q: chip(q, 1800, 6000, .006), .01, min(.16, n / 48000), lambda u: .045 * (1 - u))


def on_tile(r, n, ms, w):
    """Vinyl tiles glued on a raised floor: hard and dry on top, a short hollow knock below."""
    f, t60, a = S.modes(r, 11, U(r, 148, 180) * w ** -.2, 2500, .058, .014, -2.2, 1.1); x = top(S.contact(S.modal(n, f, t60, a), .55)); y = x * .85 + beam(r, n, U(r, 70, 82) * w ** -.2, .075, .15) * .42; m = min(n, N(.05)); S.add(y, top(S.hp(S.contact(S.modal(m, U(r, 1500, 1900) * np.array([1, 1.63, 2.42]), [.016, .012, .008], [.6, .5, .3], r.uniform(0, 6, 3)), .12), 700, 1)), 0, .20)
    return y + S.grains(n, r, lambda u: 150 * (1 - u) ** 2, lambda q: chip(q, 2600, 8200, .004), .006, min(.13, n / 48000), lambda u: .035 * (1 - u))      # dirt between sole and floor


FLOOR = {                                                                                      # answer, colour, how much of the bare sole is heard
    "grate": (on_grate, [(50, -15), (85, -7), (130, -5), (250, -6), (500, -5), (900, -2), (1500, 0), (2600, -2), (4500, -5), (8000, -10), (14000, -19)], .42),
    "plate": (on_plate, [(45, -9), (75, 0), (120, 0), (240, -2), (480, -5), (950, -8), (1900, -10), (3800, -14), (7600, -20), (14000, -29)], .62),
    "stair": (on_stair, [(55, -13), (100, -5), (200, 0), (320, 0), (640, -2), (1250, -5), (2500, -8), (5000, -13), (9000, -19), (15000, -28)], .60),
    "rug": (on_rug, [(40, -9), (65, 0), (100, 0), (200, -5), (400, -10), (800, -14), (1600, -18), (3200, -24), (6400, -33)], .22),
    "ply": (on_ply, [(45, -10), (70, -3), (125, 0), (250, 0), (500, -3), (1000, -7), (2000, -12), (4000, -17), (8000, -24), (14000, -34)], .55),
    "tile": (on_tile, [(45, -14), (75, -7), (130, -2), (250, 0), (500, -1), (1000, -4), (2000, -7), (4000, -11), (8000, -18), (14000, -28)], .85)}


# ------------------------------------------------------------------ feet
def boots(r, floor, w, size, gap, toe, kit=0, scrape=.12, seconds=.46):
    """Heel, ball of the foot, a little scrape. kit: how many loose things he carries."""
    fn, color, bare = FLOOR[floor]; n = N(seconds); y = np.zeros(n); gap *= U(r, .88, 1.16)
    for at, g, hard in ((.001, 1.0, 1.0), (.001 + gap, toe * U(r, .85, 1.15), .72)):
        m = n - N(at); S.add(y, fn(r, m, .26 + .10 * (1 - hard) + .06 * w, w * (.65 + .35 * g)), at, g); S.add(y, sole(r, hard * (.4 if floor == "rug" else 1), size), at, bare * g); S.add(y, thud(r, U(r, 84, 100) * w ** -.33, .06 + .03 * w, .7, .24, .7), at, (.24 + .22 * w) * g)
    rub = scuff(r, U(r, .05, .09), 500 if floor == "rug" else 1300, 3600 if floor == "rug" else 8000); S.add(y, rub, gap * U(r, .5, .9), scrape * (.6 if floor in ("rug", "plate") else 1.0))
    if floor == "grate":                                                                       # the sole rolls over one bar after the other
        for i in range(int(r.integers(4, 7))): S.add(y, chip(r, 1500, 5200, .016), .010 + gap * (i + U(r, 0, .5)) / 6, .085 * U(r, .5, 1.2))
    low = 4.5 * np.log2(max(w, 1)); y = S.match(S.hp(top(y), 40), [(f, a + low * np.clip(np.log2(420 / f) / 1.6, 0, 1)) for f, a in color], 8, .75)
    for _ in range(kit): S.add(y, clack(r, U(r, .5, 1.1) * w ** .5, .7, .85, .7, .12, U(r, .2, .8)), U(r, .012, .15), U(r, .06, .16))
    return y


def light(r, v, floor):
    return S.trim(close_room(boots(r, floor, .85, 1.0, .068, .46), .15), -50)


def geared(r, v, floor):
    return S.trim(close_room(S.sat(top(boots(r, floor, 1.15, 1.12, .082, .56, 3, .13, .52)), 1.15), .16), -50)


def heavy(r, v, floor):
    x = top(boots(r, floor, 1.8, 1.32, .104, .62, 4, .15, .66)); n = len(x)
    if floor == "grate": x += rattle(r, n, .030, 4, .040, .20)
    if floor in ("ply", "rug") and v % 2: x += creak(r, n, U(r, 150, 230), .16) * .16
    return S.trim(close_room(S.sat(x, 1.35), .18), -50)


def juggernaut(r, v, floor):
    """A hundred and eighty kilos of plate. The panel is thrown up and slams back into its frame."""
    x = top(boots(r, floor, 3.0, 1.62, .125, .66, 0, .15, 1.0)); n = len(x); S.add(x, thud(r, U(r, 44, 52), .19, .9, .42, .7), .001, .62)
    for at, g in ((.020, .34), (.065, .24), (.130, .30), (.19, .14)): S.add(x, clack(r, U(r, 1.6, 2.6), 1.1, .7, 1.0, .3), at * U(r, .85, 1.15), g)
    if floor in ("grate", "stair"): S.add(x, grid(r, N(.45), .10, 1.0, 1.1), U(r, .062, .088), .55 if floor == "grate" else .28); x += rattle(r, n, .10, 8 if floor == "grate" else 4, .060, .30)
    if floor == "plate": S.add(x, on_plate(r, N(.6), .4, 3.0), U(r, .070, .095), .40)
    if floor in ("ply", "rug"): x += creak(r, n, U(r, 95, 150), .30, .03) * .24
    return S.trim(close_room(S.sat(top(x), 1.6), .20), -48)


def dog(r, v, floor):
    """Pads, and claws that find steel."""
    fn, color, bare = FLOOR[floor]; n = N(.30); x = np.zeros(n); t = .002; claws = {"grate": 1.0, "plate": .75, "stair": .8, "rug": .10, "ply": .55, "tile": .70}[floor]; soft = np.array(color)[:, 1] + np.interp(np.log2(np.array(color)[:, 0]), [6, 8, 11, 13], [-9, -4, 3, 5])
    for _ in range(int(r.integers(2, 4))):
        g = U(r, .55, 1.0); m = n - N(t); S.add(x, fn(r, m, .8, .30), t, .34 * g); S.add(x, thud(r, U(r, 150, 195), .032, .5, .10, 1.2), t, .40 * g)
        for _ in range(int(r.integers(2, 5))): S.add(x, chip(r, 2100, 7400, .014 if floor == "ply" else .022), t + U(r, 0, .014), claws * U(r, .25, .75) * g)
        if floor in ("grate", "stair"): S.add(x, S.hp(grid(r, N(.14), .05, .1, 1.3, .55), 900, 1), t + U(r, .002, .010), .22 * g)
        t += U(r, .032, .064)
    return S.trim(close_room(S.match(S.hp(top(x), 80), list(zip(np.array(color)[:, 0], soft)), 7, .6), .15), -48)


def robot(r, v, floor):
    """A breath of motor, then a rubber foot on a steel shin."""
    fn, color, bare = FLOOR[floor]; n = N(.40); x = np.zeros(n); m = N(.075); u = np.linspace(0, 1, m); at = .058; S.add(x, fn(r, n - N(at), .30, .75), at, .72); S.add(x, thud(r, U(r, 130, 160), .045, .5, .12, .8), at, .55); S.add(x, clack(r, U(r, .8, 1.1), .9, .9, .8, .14), at + .001, .42); S.add(x, clack(r, .5, .8, 1.0, .3, .1), at + .025, .18)
    x = S.match(S.hp(top(x), 60), color, 8, .55); S.add(x, motor(r, np.interp(u, [0, .5, 1], [160, 420, 120]), np.sin(np.pi * u), 11), 0, .20); return S.trim(close_room(x, .14), -50)


def creak(r, n, f, seconds, at=.015):
    """Something that carries weight gives a little: it sticks and slips."""
    m = N(seconds); u = np.linspace(0, 1, m); p = np.zeros(m); t, g = 0.0, 1 / f
    while t < seconds:
        S.add(p, np.array([1.0]), t, U(r, .5, 1)); t += g * U(r, .82, 1.22) * (1 + .5 * np.sin(np.pi * t / seconds))
    y = sum(S.svf(p, q * U(r, .9, 1.1), 7, "bp") * a for q, a in ((310, 1.0), (620, .9), (1150, .7), (2100, .35))); z = np.zeros(n); S.add(z, top(y * np.sin(np.pi * u) ** .8), at); return z


WALK = {"light": (light, 6), "gear": (geared, 6), "heavy": (heavy, 4), "jug": (juggernaut, 4), "dog": (dog, 6), "robo": (robot, 5)}
LEVEL = {  # loudest 50 ms at the reference distance. The steps on the ground floor: a person -28.5, on steel -27, on carpet -31, Juggernaut -20, dogs -28.5
    #         light  gear   heavy  jug    dog    robo
    "grate": (-26.5, -24.8, -21.0, -16.5, -27.5, -25.5), "plate": (-27.5, -25.8, -21.8, -17.0, -29.0, -26.5), "stair": (-27.0, -25.3, -21.5, -17.0, -28.0, -26.0), "rug": (-31.0, -29.5, -25.0, -19.0, -34.0, -30.5), "ply": (-28.0, -26.3, -22.2, -17.5, -29.5, -27.0), "tile": (-28.6, -27.0, -23.0, -18.0, -29.0, -27.0)}
for _f in FLOOR:
    for _i, (_w, (_fn, _v)) in enumerate(WALK.items()):
        register(f"up_{_f}_{_w}", lambda r, v, fn=_fn, f=_f: fn(r, v, f), "upper", variants=_v, punch=LEVEL[_f][_i], pitch=.045, vary_db=1.2, prio=(96, 100, 120, 150, 98, 100)[_i])


# ------------------------------------------------------------------ the underside
ABOVE = [(125, 0), (500, -1), (1000, -3), (2000, -5), (3200, -10), (4500, -12), (6300, -4), (8000, 3), (9500, 2), (12000, -7), (16000, -15)]
def overhead(x, low):
    """The colour of things above the head. low: what the deck itself adds below 500 Hz."""
    return S.match(S.hp(top(x), 38), [(45, low - 9), (80, low), (130, low), (250, low - 5)] + ABOVE[1:], 12, .9)


@sound("over_grate", "upper", variants=6, punch=-29, pitch=.06, vary_db=1.2, prio=104)
def over_grate(r, v):
    """A grating overhead right after a step: the frame booms, the panel clatters, the rods it hangs on tick."""
    n = N(.55); x = grid(r, n, .16, .8, 1.3, 1.25) * .7 + rattle(r, n, .008, 5, .030, .55, 1.5) + beam(r, n, U(r, 104, 128), .20) * .9
    for _ in range(3): S.add(x, S.modal(N(.2), U(r, 5200, 9000) * np.array([1, 1.012, 1.49]), [.09, .08, .05], [.5, .4, .25]), U(r, .02, .22), .16)
    return S.trim(close_room(overhead(x, 1), .20), -46)


@sound("over_floor", "upper", variants=6, punch=-28.5, pitch=.07, vary_db=1.2, prio=104)
def over_floor(r, v):
    """Somebody walks on the ceiling: a dull drum, a joint that knocks, and the panels of the ceiling tremble in their thin frames."""
    n = N(.50); x = beam(r, n, U(r, 62, 78), .20, .25) + top(S.contact(S.modal(n, np.array([118, 171, 246, 352]) * U(r, .94, 1.06), [.14, .12, .10, .075], [.7, .65, .50, .34], r.uniform(0, .8, 4)), 3.2)) * .8; m = N(.2); S.add(x, S.lp(S.white(m, r), 210, 2) * S.fall(m, .07) * 2.4, .001, .5); S.add(x, beam(r, N(.3), U(r, 66, 80), .14, .2), U(r, .062, .090), .42)
    S.add(x, S.contact(S.modal(N(.2), U(r, 330, 430) * np.array([1, 1.42, 2.1]), [.07, .055, .04], [.6, .5, .3], r.uniform(0, .8, 3)), 1.6), .004, .55); x = S.match(S.hp(top(x), 36), [(45, -9), (70, -2), (120, 0), (240, 0), (420, -2), (700, -9), (1400, -20), (2800, -32)], 10, .85)
    tiles = S.grains(n, r, lambda u: 80 * (1 - u) ** 2.2, lambda q: S.modal(N(.09), U(q, 6300, 9800) * np.array([1, 1.013, 1.31]), [.040, .032, .020], [.6, .5, .3], q.uniform(0, 6, 3)), .004, .34, lambda u: (1 - u) ** 1.3); dust = S.bp(S.white(n, r), 6800, 9800, 2) * S.swell(n, .02, .16); return S.trim(close_room(top(x) + S.hp(top(tiles), 4800, 2) * .15 + top(dust) * .045 + S.grains(n, r, 14, lambda q: chip(q, 6500, 10500, .005), .05, .35, lambda u: .06), .14), -46)


@sound("over_big", "upper", variants=4, punch=-23, pitch=.05, vary_db=1.0, prio=140)
def over_big(r, v):
    """Something very heavy up there. Everything the walkway hangs on answers."""
    n = N(1.15); x = beam(r, n, U(r, 44, 54), .36, .5) * 1.1 + beam(r, n, U(r, 78, 96), .28) * .7 + grid(r, n, .20, 1.0, 1.1, 1.5) * .45 + rattle(r, n, .015, 9, .058, .42, 1.4)
    for _ in range(8): S.add(x, S.modal(N(.3), U(r, 3600, 9000) * np.array([1, 1.011, 1.52]), [.16, .13, .07], [.5, .4, .25]), .03 + r.exponential(.16), U(r, .05, .16))
    return S.trim(close_room(S.sat(top(overhead(x, 4)), 1.3), .20), -46)


@sound("grate_groan", "upper", variants=4, punch=-30.5, pitch=.08, vary_db=1.5, prio=92)
def grate_groan(r, v):
    """A bolted joint takes the weight."""
    n = N(.62); x = creak(r, n, U(r, 62, 105), U(r, .28, .46), .01) + creak(r, n, U(r, 210, 330), .12, U(r, .20, .34)) * .4 + beam(r, n, U(r, 70, 90), .22) * .30; return S.trim(close_room(S.match(top(x), [(60, -10), (150, -3), (320, 0), (640, -1), (1250, -4), (2500, -9), (5000, -17), (10000, -28)], 8, .8), .22), -46)


# ------------------------------------------------------------------ ladders
@sound("rung", "upper", variants=8, punch=-27.5, pitch=.05, vary_db=1.3, prio=96)
def rung(r, v):
    """A boot on steel tube, a gloved hand on the next one. The rails hum along. Even numbers: the boot leads."""
    n = N(.42); x = np.zeros(n); a, b = (.001, U(r, .060, .085)) if v % 2 == 0 else (U(r, .055, .080), .001); f = U(r, 590, 690); m = n - N(a)
    S.add(x, tube(r, m, f, .105, .34), a, .85); S.add(x, sole(r, .85, 1.0), a, .60); S.add(x, thud(r, U(r, 96, 116), .05, .6, .15, .6), a, .42); S.add(x, S.modal(m, np.array([46, 83, 131, 192, 268]) * U(r, .95, 1.05), [.30, .28, .24, .18, .13], [.5, .7, .6, .4, .25], r.uniform(0, 6, 5)), a, .20)       # the rails, all of them
    k = N(.09); pat = S.svf(S.white(k, r), 520 + 900 * np.exp(-T(k) / .010), .9, "lp") * S.swell(k, .003, .045); S.add(x, top(pat), b, .34); S.add(x, tube(r, N(.2), f * 1.06, .055, .9), b, .26); S.add(x, scuff(r, .05, 700, 4200), a + .02, .10); S.add(x, cloth(r, .20), .02, .20)
    return S.trim(close_room(S.match(S.hp(x, 45), [(50, -14), (90, -5), (150, -2), (300, -3), (640, 0), (1250, -3), (1800, -3), (3500, -8), (7000, -15), (14000, -26)], 7, .7), .16), -50)


@sound("ladder_on", "upper", variants=3, punch=-26.5, pitch=.05, vary_db=.8, prio=108)
def ladder_on(r, v):
    """Both hands close around the rails, the first boot finds its rung."""
    n = N(.60); x = np.zeros(n)
    for at, g in ((.001, .7), (U(r, .045, .075), .85)):
        k = N(.10); S.add(x, top(S.svf(S.white(k, r), 600 + 1300 * np.exp(-T(k) / .008), .9, "lp") * S.swell(k, .002, .045)), at, .5 * g); S.add(x, S.modal(n - N(at), np.array([83, 131, 192, 268, 402, 655]) * U(r, .95, 1.05), [.32, .30, .24, .18, .14, .10], [.6, .7, .6, .5, .4, .35], r.uniform(0, 6, 6)), at, .30 * g)
    S.add(x, rung(r, 0), U(r, .13, .17), .95); S.add(x, cloth(r, .34), .02, .55); S.add(x, clack(r, .8, .7, .8, .7, .12, .6), U(r, .08, .2), .12); return S.trim(close_room(x, .12), -50)


@sound("ladder_top", "upper", variants=3, punch=-25.5, pitch=.05, vary_db=.8, prio=108)
def ladder_top(r, v):
    """Over the edge: a hand slaps on the deck, a knee, then the boot. The grating takes him."""
    n = N(.85); x = np.zeros(n); k = N(.10); S.add(x, top(S.svf(S.white(k, r), 700, .9, "lp") * S.swell(k, .002, .05)), .002, .40); S.add(x, grid(r, N(.3), .8, .8, .6), .002, .32); S.add(x, cloth(r, .42), .03, .75); S.add(x, thud(r, U(r, 76, 90), .08, .6, .22, .8), U(r, .13, .17), .50); S.add(x, grid(r, N(.3), .9, .9, .5), .15, .26); S.add(x, light(r, v, "grate"), U(r, .30, .35), 1.0)
    for _ in range(3): S.add(x, clack(r, U(r, .5, 1.0), .7, .8, .7, .12, .6), U(r, .05, .4), U(r, .06, .13))
    return S.trim(close_room(x, .12), -50)


@sound("ladder_slide_loop", "upper", lufs=-32.5, prio=112, loop=True)
def ladder_slide(r, v):
    """Gloves and the edges of the boots along both rails, 6.5 m/s: twenty-two rungs a second go by. The longer it lasts the warmer it would get, but nobody slides further than three meters."""
    beats = 24; n = N(beats / 21.667); m = n + N(.2); x = S.rub(m, r, 420, 2600, np.ones(m), 60, .45) + S.rub(m, r, 2300, 8800, np.ones(m), 150, .7) * .42; w = S.svf(x, 655, 5, "bp") * .55 + S.svf(x, 1810, 7, "bp") * .30; y = S.loop_blend(x * .8 + w, n, .2)
    tick = np.zeros(n + N(.1))
    for i in range(beats): S.add(tick, tube(r, N(.07), U(r, 600, 690), .035, .7), i / 21.667 + U(r, 0, .004), U(r, .20, .34)); S.add(tick, thud(r, U(r, 120, 150), .025, .4, .06, 1.0), i / 21.667 + U(r, 0, .004), .22)
    y = y / S.rms(y) * .16 + S.fold(tick, n)[:n] * .5; return S.around(y, lambda q: S.hp(q, 110, 1))


@sound("ladder_land", "upper", variants=3, punch=-20.5, pitch=.05, vary_db=.8, prio=118)
def ladder_land(r, v):
    """Down in one go: both boots on the floor, the rails still sing."""
    n = N(.85); x = np.zeros(n); S.add(x, thud(r, U(r, 60, 72), .12, .8, .32, .8), .001, 1.0); S.add(x, sole(r, 1.0, 1.15), .001, .85); S.add(x, sole(r, .9, 1.05), U(r, .016, .034), .70); S.add(x, S.modal(n, np.array([83, 131, 192, 268, 402, 655, 1810]) * U(r, .96, 1.04), [.55, .50, .42, .34, .26, .20, .12], [.5, .8, .8, .7, .5, .45, .2], r.uniform(0, 6, 7)), .002, .20); S.add(x, tube(r, N(.3), 640, .16, .5), .012, .26); S.add(x, cloth(r, .32), .03, .55)
    for _ in range(4): S.add(x, clack(r, U(r, .5, 1.1), .8, .9, .7, .12, .5), U(r, .03, .18), U(r, .07, .20))
    return S.trim(close_room(S.sat(S.hp(top(x), 40), 1.3), .17), -50)


# ------------------------------------------------------------------ what meets steel bars
CRASH = [(45, -8), (80, -2), (150, -2), (300, -4), (600, -4), (1000, -2), (1600, 0), (2800, -3), (5000, -7), (9000, -13), (15000, -22)]        # something heavy comes down on a panel


@sound("imp_grate", "upper", variants=6, punch=-18.5, pitch=.07, vary_db=1.2, prio=84)
def imp_grate(r, v):
    """A bullet clips a bar on its way through: a thin ping that sings, the panel buzzes for a moment."""
    n = N(.75); f = U(r, 1900, 2700); bar = S.modal(n, f * np.array([1, 1.006, 1.72, 2.51, 3.38]) * (1 + .006 * r.standard_normal(5)), np.array([.62, .55, .42, .26, .16]) * U(r, .8, 1.25), [1, .7, .6, .4, .25], r.uniform(0, 6, 5)); x = crack(n, r, .05, 3200, .007) * .8 + top(S.contact(bar, .04)) * .85 + grid(r, n, .05, .35, 1.5, .8) * .5 + rattle(r, n, U(r, .012, .03), 3, .022, .20, 1.6)
    return finish(x, r, .08, 11000, 1.4, [(150, -20), (300, -12), (600, -9), (1200, -4), (2300, 0), (4000, -1), (7000, -4), (11000, -9), (16000, -17)], 120)


@sound("grate_ring", "upper", variants=3, punch=-14, pitch=.05, vary_db=.8, prio=128)
def grate_ring(r, v):
    """The pressure of a blast goes through a walkway: every panel jumps, and then thirty meters of steel on thin rods sing for two seconds. The blast itself covers the first tenth, so most of it comes after that."""
    n = N(3.2); t = T(n); f = np.sort(r.uniform(230, 3300, 30)); sing = top(S.contact(S.modal(n, f, 3.0 * (f / 300) ** -.30 * r.uniform(.7, 1.3, 30), r.uniform(.35, 1, 30) * (f / 300) ** -.20, r.uniform(0, 6, 30)), .5)); sing *= 1 + .35 * np.sin(S.TAU * U(r, 2.6, 4.2) * t + U(r, 0, 6)) * np.exp(-t / 1.5)
    x = sing * (.35 + .65 * (1 - np.exp(-t / .07))) + beam(r, n, U(r, 50, 62), 1.1, .7) * .28 + beam(r, n, U(r, 92, 118), .85, .7) * .22 + S.grains(n, r, lambda u: 80 * (1 - u) ** 2.2, lambda q: S.hp(grid(q, N(.24), .06, .25, 1.3, 1.2), 300, 1), .02, 2.3, lambda u: .20 * (1 - u) ** 1.1)
    x += S.grains(n, r, lambda u: 26 * (1 - u) ** 1.5, lambda q: S.modal(N(.35), U(q, 2600, 7600) * np.array([1, 1.010, 1.49]), [.24, .20, .10], [.5, .4, .25], q.uniform(0, 6, 3)), .02, 2.5, lambda u: .13 * (1 - u)); return S.fades(S.trim(close_room(S.sat(S.match(S.hp(top(x), 36), [(45, -9), (90, -4), (180, -4), (500, -3), (1500, 0), (3000, -3), (6000, -6), (9000, -8), (15000, -19)], 8, .8), 1.5), .22), -46), 0, .25)


def bounce_through(r, make, n, first=1.0, ring=.30):
    """A small thing on bars: hard, irregular bounces, then it lies between two bars or is gone through them."""
    y = np.zeros(n); t, g, gap = .001, first, .070 * U(r, .75, 1.25)
    for _ in range(int(r.integers(2, 5))):
        S.add(y, make(r), t, g); S.add(y, S.hp(grid(r, N(.14), .05, .1, 1.4, .6), 700, 1), t, ring * g); t += gap * U(r, .8, 1.2); gap *= U(r, .50, .85); g *= U(r, .42, .70)
    return y


def brass(r, size):
    k = N(.12); f0 = 3350 / size ** .8 * (1 + .05 * r.standard_normal()); x = S.modal(k, np.array([1, 1.02, 2.31, 2.36, 3.9]) * f0, np.array([.075, .070, .05, .045, .03]) * size, np.array([.6, .5, .8, .6, .5]) * r.uniform(.4, 1, 5)); x[:N(.002)] += S.hp(S.white(N(.002), r), 5000, 1) * .25; return top(x)


register("case_grate", lambda r, v: S.trim(close_room(bounce_through(r, lambda q: brass(q, U(q, .9, 1.1)), N(.40)), .18), -46), "upper", variants=6, punch=-29.5, pitch=.10, vary_db=2.0, prio=46)
register("case_big_grate", lambda r, v: S.trim(close_room(bounce_through(r, lambda q: brass(q, U(q, 1.6, 1.9)), N(.44)), .18), -46), "upper", variants=4, punch=-27.5, pitch=.08, vary_db=1.5, prio=49)
register("case_shell_grate", lambda r, v: S.trim(close_room(bounce_through(r, lambda q: S.hit(q, N(.08), [880, 1420, 2350, 3900], [.03, .025, .02, .012], [.8, .7, .6, .3], .3, .3), N(.40), 1.0, .42), .18), -46), "upper", variants=4, punch=-28.5, pitch=.08, vary_db=1.5, prio=49)


@sound("gun_grate", "upper", variants=5, punch=-23.5, pitch=.06, vary_db=1.0, prio=94)
def gun_grate(r, v):
    """A rifle falls on steel bars: butt, barrel, magazine, and the panel under it."""
    n = N(.90); x = np.zeros(n); t, g = .001, 1.0
    for i in range(int(r.integers(3, 6))):
        S.add(x, clack(r, U(r, 1.3, 2.4), 1.0, .95, 1.0, .28, U(r, .1, .6)), t, .75 * g); S.add(x, grid(r, N(.40), .10, .9, 1.1, 1.1), t, .70 * g); S.add(x, thud(r, U(r, 105, 140), .05, .5, .12, .7), t, .30 * g); t += U(r, .055, .150) * (.75 ** i); g *= U(r, .45, .75)
    x += rattle(r, n, .05, 5, .055, .22); S.add(x, slide(r, .10, 1200, 6000, "out"), t, .10); return S.trim(close_room(S.sat(S.hp(top(x), 60), 1.25), .18), -48)


@sound("frag_grate", "upper", variants=5, punch=-21.5, pitch=.07, vary_db=1.0, prio=152)
def frag_grate(r, v):
    """Cast iron on bars. Brighter than on concrete, and the deck gives it away to everybody below."""
    n = N(.55); x = np.zeros(n); S.add(x, frag_bounce(r, v), 0, .75); S.add(x, grid(r, n, .09, .8, 1.3, 1.0), .001, .80); S.add(x, beam(r, N(.4), U(r, 96, 118), .16), .001, .34); x += rattle(r, n, U(r, .014, .026), 3, .030, .30); return finish(x, r, .08, 9000, 1.35)


@sound("claymore_grate", "upper", variants=2, punch=-26, pitch=.04, vary_db=.6, prio=150)
def claymore_grate(r, v):
    """Its feet hook into the bars, one after the other, and it is pressed home."""
    n = N(.62); x = np.zeros(n)
    for at, g in ((.001, .6), (.085, .55), (.24, .95)): S.add(x, clack(r, U(r, .7, 1.1), .9, 1.0, .7, .14, .35), at * U(r, .94, 1.06), g); S.add(x, grid(r, N(.26), .14, .5, 1.1, .8), at + .002, .52 * g)
    return S.trim(close_room(x, .15), -48)


@sound("body_grate", "upper", variants=4, punch=-20.5, pitch=.05, vary_db=1.0, prio=104)
def body_grate(r, v):
    """Knees, trunk, helmet and kit on a steel walkway: the whole panel slams, then it takes its time to be quiet."""
    n = N(1.45); x = np.zeros(n); a = U(r, .14, .22)
    for at, g, w in ((.001, .45, 1.0), (a, 1.0, 2.6), (a + U(r, .07, .13), .42, 1.0)): S.add(x, thud(r, U(r, 58, 76), .12, .8, .34, 1.0), at, .70 * g); S.add(x, on_grate(r, N(.7), .9, w), at, .62 * g)
    x += rattle(r, n, a + .03, 8, .065, .34); S.add(x, cloth(r, .40), a - .05, .40); g = a + U(r, .05, .12)
    for k in range(int(r.integers(4, 7))): S.add(x, clack(r, U(r, .9, 2.0), 1.0, .95, 1.0, .24, U(r, 0, .5)), g, .44 * .74 ** k); S.add(x, S.hp(grid(r, N(.2), .06, .2, 1.3), 500, 1), g, .20 * .74 ** k); g += U(r, .04, .15)
    return S.trim(close_room(S.sat(top(S.match(S.hp(top(x), 42), CRASH, 9, .7)), 1.35), .18), -46)


@sound("land_grate", "upper", variants=4, punch=-21.5, pitch=.05, vary_db=.8, prio=116)
def land_grate(r, v):
    n = N(.95); x = np.zeros(n); S.add(x, on_grate(r, n, .35, 1.9), .001, 1.0); S.add(x, on_grate(r, N(.6), .35, 1.2), U(r, .020, .042), .60); S.add(x, sole(r, 1.0, 1.1), .001, .50); S.add(x, thud(r, U(r, 62, 74), .12, .8, .32, .8), .001, .75); x += rattle(r, n, .040, 6, .055, .32); S.add(x, cloth(r, .30), .02, .40)
    for _ in range(3): S.add(x, clack(r, U(r, .5, 1.1), .8, .9, .7, .12, .4), U(r, .03, .16), U(r, .07, .16))
    return S.trim(close_room(S.sat(top(S.match(S.hp(top(x), 42), CRASH, 9, .8)), 1.3), .17), -48)


# ------------------------------------------------------------------ what comes down from up there
@sound("grit", "upper", variants=4, punch=-40, pitch=.10, vary_db=2.0, prio=40)
def grit(r, v):
    """Sand and flakes of paint reach the floor."""
    n = N(.55); return S.trim(close_room(S.grains(n, r, lambda u: 150 * np.exp(-((u - .25) / .22) ** 2), lambda q: chip(q, 2400, 9500, .006), 0, .50, lambda u: .8) + S.bp(S.white(n, r), 3500, 9000, 1) * S.swell(n, .09, .30) * .035, .12), -44)


@sound("blood_drip", "upper", variants=4, punch=-37, pitch=.12, vary_db=2.0, prio=42)
def blood_drip(r, v):
    """A drop from three meters up on a hard floor."""
    n = N(.16); x = np.zeros(n); k = N(.03); S.add(x, top(S.svf(S.white(k, r), U(r, 1500, 2300), 1.2, "bp") * S.fall(k, .012)), .001, .8); S.add(x, thud(r, U(r, 210, 290), .020, .4, .05, .5), .001, .5)
    for _ in range(int(r.integers(1, 4))): S.add(x, bubble(r, 600, 2300), .006 + r.exponential(.012), .30)
    return S.trim(close_room(x, .16), -46)

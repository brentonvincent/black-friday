"""The score. Two ideas carry all of it: the store's own three-tone chime (A - E - D), slowed down, sped up, bent out of tune; and percussion made of the store itself
(roller shutters, carts, shelf uprights, relays, label guns). Everything is written on an exact sample grid and wrapped around, so loops have no seam.
The fight has four layers of equal length, started in step; the game fades them by how bad things are."""
import numpy as np
from recipes import sound
import synth as S
import vocal as V
from synth import N, T, db
from guns import clack
from foley import thud, cage
from impacts import chip
from machines import relay
from ui import bell, drum, gate, low_brass, horn, NOTE
from ambience import round_trip

U = lambda r, a, b: r.uniform(a, b)


class Song:
    """`beat` samples per beat, 4 beats a bar, 16 steps a bar."""

    def __init__(self, key, beat, bars):
        self.r = S.rng("music", key); self.beat = beat; self.bars = bars; self.n = beat * 4 * bars; self.stems = {}

    def put(self, stem, x, bar, step=0.0, g=1.0, pan=0.0, late=0.0):
        """late: seconds behind the grid, never before it."""
        b = self.stems.setdefault(stem, np.zeros((self.n + N(12), 2))); S.add(b, x, ((bar * 4 + step / 4) * self.beat) / 48000 + late, g, pan if x.ndim == 1 else None)

    def steps(self, k):
        return k * self.beat / 4 / 48000

    def get(self, stem):
        return S.fold(self.stems[stem], self.n) if stem in self.stems else np.zeros((self.n, 2))


def room(x, wet, dist=12, seconds=3.0, dark=3600, seed="score"):
    ir = S.hall(dist, seconds, seed=seed, diffuse=1.5); ir = ir / np.sqrt((ir ** 2).sum() / 2); return x + round_trip(x, S.hp(S.lp(ir, dark, 1), 120)) * wet


def echo(x, seconds, fb=.45, taps=6, cross=True, dark=3000):
    y = x.copy(); z = x
    for k in range(1, taps + 1):
        z = np.roll(z, N(seconds), 0) * fb; z = z[:, ::-1] if cross else z; z = S.around(z, lambda q: S.lp(q, dark, 1)); y = y + z
    return y


def lv(x, lufs=None, punch=None):
    """The mixing desk: puts a part at a loudness (sustained things) or at a loudest moment (struck things)."""
    return x * db(lufs - S.lufs(x) if lufs is not None else punch - S.punch(x))


def pump(n, hits, depth=.6, rel=.16):
    """Everything bows to the kick drum."""
    g = np.ones(n); m = N(rel * 3); e = 1 - depth * np.exp(-T(m) / rel) * np.minimum(1, T(m) / .004)
    for h in hits:
        i = (np.arange(m) + int(h)) % n; g[i] = np.minimum(g[i], e)
    return g[:, None]


def glue(x, color, drive=1.25, thr=-14, ratio=2.2):
    """Colour, light tape, gentle hold. Works on loops."""
    n = len(x); y = np.concatenate([x, x, x[:N(.5)]]); y = S.match(y, color, 8); y /= np.abs(y).max(); y = S.compress(y, thr, ratio, .006, .16); y = S.sat(y / np.abs(y).max(), drive); return S.hp(y, 30)[n:2 * n]


# ------------------------------------------------------------------ instruments
def kick(r, f=47, t60=.40, click=1.0):
    n = N(.55); t = T(n); x = S.tone(f * (1 + 2.7 * np.exp(-t / .013) + .35 * np.exp(-t / .07)), .2) * S.fall(n, t60); c = S.bp(S.white(n, r), 900, 5000, 1) * S.fall(n, .012); return S.sat(x + c * .10 * click, 2.0) * np.minimum(1, T(n) / .0006)


def clang(r, tone=1.0, n=.9):
    """Instead of a snare: a cart basket, a shutter slat and a slap of air."""
    m = N(n); x = cage(r, m, 1, 1.5) * .7 * S.fall(m, .55); x += gate(r, n, 168 * tone, 1.2)[:m] * .55 * S.fall(m, .5); z = S.bp(S.white(m, r), 380, 5200, 1) * S.fall(m, .17); x += z / np.abs(z).max() * .8; S.add(x, thud(r, 172 * tone, .10, .7, .3, .6), 0, .8); return S.sat(x / np.abs(x).max(), 1.8)


def upright(r, hz, t60=.30, hard=1.0):
    """Shelf post struck with a glove or a wrench, tuned."""
    n = N(.8); f = S.bar(hz, 7); x = S.contact(S.modal(n, f, t60 * (f / hz) ** -.5, db(-3.2 * np.arange(7.0) / hard)), .9 / hard); z = S.bp(S.white(n, r), hz * 2, hz * 9, 1) * S.fall(n, .02); return x / np.abs(x).max() + z / np.abs(z).max() * .25


def shake(r, g=1.0, hz=5200):
    n = N(.07); x = S.svf(S.white(n, r), hz, .9, "bp") * S.swell(n, .006, .045); return x / np.abs(x).max() * g


def printer(r, seconds):
    """Receipt printer: head, paper, head."""
    n = N(seconds); t = T(n); p = np.floor(t * 62) % 5; g = (r.random(int(seconds * 62) + 2)[(t * 62).astype(int)] > .35) * (p < 4); x = S.svf(S.white(n, r), 2800, 2.2, "bp") * S.lp1(g.astype(float), 500) + .4 * S.square(np.full(n, 62.0), .3) * .3; x = S.hp(x, 500); return x / np.abs(x).max() * np.interp(t, [0, .01, seconds - .02, seconds], [0, 1, 1, 0])


def bass(r, hz, seconds, open_=700, drive=1.8, q=1.4, decay=.16):
    n = N(seconds + .05); t = T(n); x = S.saw(np.full(n, hz * 1.003), r.random()) + S.saw(np.full(n, hz * .997), r.random()) + .7 * S.square(np.full(n, hz), .5); e = np.minimum(1, t / .003) * np.where(t < seconds, 1, np.exp(-(t - seconds) / .012)); y = S.svf(x, 90 + open_ * (np.exp(-t / decay) * .8 + .2), q, "lp"); y = S.sat(y * .5, drive); y += S.tone(np.full(n, hz)) * .55; return y * e


def pluck(r, hz, seconds=.22, open_=2600, w=.35):
    n = N(seconds + .1); t = T(n); x = S.square(np.full(n, hz), w) + .5 * S.square(np.full(n, hz * 1.005), .5); return S.svf(x, 200 + open_ * np.exp(-t / .055), 1.2, "lp") * S.fall(n, seconds * 1.6) * np.minimum(1, t / .002)


def pad(r, notes, seconds, cutoff=700, attack=1.5, release=1.5, move=.35, air=0.0):
    """Slow detuned strings of electricity. notes in half steps from A4."""
    n = N(seconds + release); t = T(n); out = np.zeros((n, 2)); e = np.minimum(1, t / attack) ** 1.4 * np.where(t < seconds, 1, np.cos(np.pi / 2 * np.clip((t - seconds) / release, 0, 1)) ** 2)
    for k, h in enumerate(notes):
        for d in (-.10, .035, .085):
            w = 1 + .0016 * S.smooth_noise(n, r, .8); x = S.saw(NOTE(h) * 2 ** (d / 12) * w, r.random()); p = U(r, -.8, .8); out += np.stack([x * np.cos((p * .5 + .5) * np.pi / 2), x * np.sin((p * .5 + .5) * np.pi / 2)], 1) / (1 + .12 * k)
    fc = cutoff * 2 ** (move * S.smooth_noise(n, r, .25)) * (.6 + .4 * e); y = np.stack([S.svf(out[:, c], fc, .9, "lp") for c in range(2)], 1); y = S.mul(y, e)
    if air:
        y += S.mul(np.stack([S.svf(S.white(n, r), fc * 3, 1.5, "bp") for _ in range(2)], 1), e) * air
    return y / len(notes) ** .5


def choir(r, notes, seconds, path, attack=.5, release=.8, size=1.02, breath=.25):
    """Low men's voices on one vowel, far back in the hall."""
    n = N(seconds + release); t = T(n); e = np.minimum(1, t / attack) ** 1.3 * np.where(t < seconds, 1, np.cos(np.pi / 2 * np.clip((t - seconds) / release, 0, 1)) ** 2); out = np.zeros((n, 2))
    for h in notes:
        for k in range(3):
            f = NOTE(h) * 2 ** (U(r, -.12, .12) / 12) * (1 + .0045 * np.sin(S.TAU * U(r, 4.6, 5.7) * t + U(r, 0, 6)) + .003 * S.smooth_noise(n, r, 3)); x = V.speak(r, n, f, e, [(0, path[0]), (seconds, path[1])], size * U(r, .95, 1.06), breath, .35, 0.0, .006); S.add(out, x / np.abs(x).max(), U(r, 0, .03), 1.0, U(r, -.8, .8))
    return out / (3 * len(notes)) ** .5


def strings(r, notes, seconds, rate=0.0, cutoff=4200, attack=.05, wobble=.0):
    """High nervous strings; rate = bow changes per second."""
    n = N(seconds + .25); t = T(n); out = np.zeros((n, 2)); e = np.minimum(1, t / attack) * np.where(t < seconds, 1, np.exp(-(t - seconds) / .07))
    for h in notes:
        for k in range(3):
            am = 1.0 if not rate else .30 + .70 * (.5 + .5 * np.cos(S.TAU * np.cumsum(rate * (1 + .05 * S.smooth_noise(n, r, 2))) / 48000 + U(r, -.6, .6))) ** 1.5; w = 1 + .0028 * S.smooth_noise(n, r, 6) + wobble * np.sin(S.TAU * 5.5 * t + k); S.add(out, S.saw(NOTE(h) * 2 ** (U(r, -.09, .09) / 12) * w, r.random()) * am, 0, 1.0, U(r, -.9, .9))
    y = S.hp(S.lp(out, cutoff, 2), 300, 1); y = S.peq(S.peq(y, 1100, 3, 1.0), 2700, 3, 1.5); return S.mul(y, e) / (3 * len(notes)) ** .5


def siren(r, path, seconds):
    """A lead that slides instead of stepping. path = [(second, half steps from A4)]."""
    n = N(seconds + .5); t = T(n); h = np.interp(t, [p[0] for p in path], [p[1] for p in path]); h = S.lp1(h, 5.0); f = 440 * 2 ** (h / 12) * (1 + .006 * np.sin(S.TAU * 5.2 * t) * np.minimum(1, t / .6)); out = np.zeros((n, 2))
    for d, p in ((-.11, -.5), (.0, 0), (.12, .5)):
        S.add(out, S.saw(f * 2 ** (d / 12), r.random()), 0, .5, p)
    e = np.minimum(1, t / .08) * np.where(t < seconds, 1, np.exp(-(t - seconds) / .12)); y = np.stack([V.formants(out[:, c], [(620, 180, 0), (1250, 260, -2), (2700, 420, -7)]) for c in range(2)], 1); return S.mul(S.sat(y / np.abs(y).max(), 1.5), e)


# ------------------------------------------------------------------ the fight: 128 beats a minute, 32 bars, one minute
BEAT = 22500
ROOTS = [0, 0, 0, 0, 0, 0, 3, 1, 0, 0, 0, 0, -4, -4, -2, 1, -4, -4, -2, -2, 0, 0, -6, -5, 0, 0, 1, 1, -2, -2, -5, -5]
RIFFS = {"a": [(0, 0, 1.0, 2), (3, 0, .70, 1), (6, 0, .85, 1), (7, 12, .40, .7), (10, 0, .90, 2), (12, 1, .70, 1), (14, 0, .80, 1)],
         "b": [(0, 0, 1.0, 2), (3, 0, .70, 1), (6, 0, .80, 1), (8, 0, .60, 1), (10, 3, .80, 2), (12, 1, .80, .8), (13, 1, .50, .8), (14, 0, .80, 2)],
         "fill": [(0, 0, 1.0, 1), (2, 0, .60, 1), (4, 0, .80, 1), (6, 1, .70, 1), (8, 3, .90, 1), (10, 1, .75, 1), (12, 0, .90, 1), (14, -2, .95, 1.6)]}
riff_of = lambda bar: "fill" if bar % 8 == 7 else ("b" if bar % 2 else "a")
KICKS = {"a": (0, 6, 10), "b": (0, 3, 10, 15), "fill": (0, 4, 8, 11, 14)}


def fight_kicks(n):
    return [((bar * 4 + s / 4) * BEAT) % n for bar in range(32) for s in KICKS[riff_of(bar)]]


@sound("music_fight", "music", lufs=-26, prio=230, loop=True, stream=True)
def fight_base(r, v):
    """Always there: pulse, sub, a drone that leans on you."""
    s = Song("fight", BEAT, 32); r = s.r; low = kick(r, 44, .34, .35)
    for bar in range(32):
        f = 55.0 * 2 ** (ROOTS[bar] / 12); k = riff_of(bar)
        for st in KICKS[k]:
            s.put("kick", low, bar, st, 1.0 if st == 0 else .72)
        for st, h, g, L in RIFFS[k]:
            s.put("sub", bass(r, f * 2 ** (h / 12), s.steps(L) * .9, 260, 1.3, .9), bar, st, g * .8)
        for st in range(0, 16, 2):
            s.put("tick", chip(r, 2300, 6200, .012), bar, st, (.42, .16, .26, .16)[st // 2 % 4] * U(r, .8, 1.1), .35 * (-1) ** (st // 2))
    for sec in range(8):
        h = ROOTS[sec * 4]; s.put("pad", pad(r, [h - 24, h - 17, h - 12, (h - 11, h - 14, h - 9, h - 6)[sec % 4]], s.steps(64), 420, 1.2, 1.8, .5), sec * 4, 0, 1.0)
    for bar, h in ((3, 1), (11, 6), (19, 1), (27, 3)):
        s.put("far", bell(N(5), NOTE(h - 12), 3.2, .4), bar, 8, .7, U(r, -.5, .5))
    p = pump(s.n, fight_kicks(s.n), .55); x = lv(s.get("kick"), punch=-9) + lv(s.get("sub") * p, -16) + lv(s.get("tick"), punch=-25) + lv(s.get("pad") * p, -17) + lv(room(s.get("far"), 1.2), punch=-17)
    return glue(room(x, .10), [(31, -9), (50, -1), (80, 0), (125, 0), (250, -3), (500, -6), (1000, -11), (2000, -16), (4000, -21), (8000, -29), (14000, -38)])


@sound("music_fight_perc", "music", lufs=-27.5, prio=228, loop=True, stream=True)
def fight_perc(r, v):
    """They are in the building: the store itself starts to rattle."""
    s = Song("fight_perc", BEAT, 32); r = s.r; rattle = [cage(r, N(.35), 1, 1.1) * S.fall(N(.35), .28) for _ in range(5)]; posts = {h: [upright(r, NOTE(h), .26, q) for q in (.8, 1.2)] for h in (-24, -21, -19, -17, -14, -12)}
    toms = {"a": [(3, -17, .7), (6, -12, .8), (11, -17, .6), (14, -19, .9)], "b": [(2, -12, .6), (5, -14, .7), (6, -17, .8), (11, -17, .6), (13, -21, .7), (14, -24, .9)], "fill": [(0, -12, .9), (3, -14, .7), (6, -17, .9), (8, -12, .8), (9, -14, .6), (10, -17, .8), (12, -19, .9), (13, -21, .8), (14, -24, 1.0), (15, -24, .8)]}
    for bar in range(32):
        k = riff_of(bar)
        for st in range(16):
            s.put("shake", shake(r, 1, U(r, 4600, 6400)), bar, st, (.75, .22, .42, .25)[st % 4] * U(r, .75, 1.1), .3 * np.sin(st * 1.7), U(r, 0, .004))
        for st, h, g in toms[k]:
            s.put("post", posts[h][int(r.integers(2))], bar, st, g * U(r, .85, 1.0), {-24: 0, -21: -.3, -19: .3, -17: -.55, -14: .55, -12: .75}[h], U(r, 0, .003))
        for st, g in (((4, .55), (12, .8)) if bar % 2 == 0 else ((4, .55), (7, .3), (12, .8), (15, .35))):
            s.put("cart", rattle[int(r.integers(5))], bar, st, g, (-.45, .45)[st > 8], U(r, 0, .004))
        if bar % 4 == 0:
            s.put("relay", relay(r, 1.1), bar, 0, .8, -.2)
        if bar % 4 == 3:
            s.put("print", printer(r, s.steps(5)), bar, 11, .30, .6)
    x = lv(s.get("shake"), punch=-21) + lv(s.get("post"), punch=-10) + lv(s.get("cart"), punch=-14) + lv(s.get("relay"), punch=-15) + lv(s.get("print"), punch=-22); return glue(room(x, .22, 9, 2.2, 5200), [(63, -12), (125, -4), (250, -1), (500, 0), (1000, -2), (2000, -4), (4000, -6), (8000, -11), (14000, -19)], 1.35)


@sound("music_fight_drive", "music", lufs=-23, prio=232, loop=True, stream=True)
def fight_drive(r, v):
    """It gets serious: the big drums and the riff with its teeth showing."""
    s = Song("fight_drive", BEAT, 32); r = s.r; hard = kick(r, 48, .42, 1.3); hits = [clang(r, q) for q in (1.0, 1.03, .97)]
    for bar in range(32):
        f = 55.0 * 2 ** (ROOTS[bar] / 12); k = riff_of(bar); hot = 1.0 if bar % 16 < 8 else 1.35
        for st in KICKS[k]:
            s.put("kick", hard, bar, st, 1.0 if st in (0, 10) else .78)
        for st, g in (((8, 1.0),) if k == "a" else ((8, 1.0), (14, .35)) if k == "b" else ((4, .6), (8, 1.0), (12, .7), (14, .6), (15, .8))):
            s.put("clang", hits[int(r.integers(3))], bar, st, g, .1)
        for st, h, g, L in RIFFS[k]:
            x = bass(r, f * 2 ** (h / 12 + 1), s.steps(L) * .82, (900 + 900 * g) * hot, 3.2, 1.9, .11); s.put("riff", S.stereo(x, r, .35), bar, st, g * .7); s.put("low", bass(r, f * 2 ** (h / 12), s.steps(L) * .85, 320, 1.6, .9), bar, st, g * .7)
        if bar % 8 == 0:
            s.put("gate", gate(r, 3.0, 78), bar, 0, .9, -.3)
    p = pump(s.n, fight_kicks(s.n), .62, .13); x = lv(s.get("kick"), punch=-9) + lv(room(s.get("clang"), .40, 10, 1.8, 4800), punch=-8.5) + lv(s.get("riff") * p, -15) + lv(s.get("low") * p, -17) + lv(room(s.get("gate"), .5), punch=-13); return glue(x, [(31, -9), (50, -1), (80, 0), (125, -2), (250, -5), (500, -6), (1000, -8), (2000, -10), (4000, -13), (8000, -18), (14000, -26)], 1.6, -12, 2.6)


@sound("music_fight_peak", "music", lufs=-24.5, prio=231, loop=True, stream=True)
def fight_peak(r, v):
    """Everything at once: the chime at sixteen notes a bar, three against four, and something like a siren over it."""
    s = Song("fight_peak", BEAT, 32); r = s.r; cell = [0, 7, 5]; i = 0
    for bar in range(32):
        root = ROOTS[bar]; root = root + 12 if root < -4 else root
        for st in range(16):
            h = root + cell[i % 3] - 12 + (12 if (i // 3) % 8 == 7 else 0); s.put("arp", pluck(r, NOTE(h), .15, 1500 + 2200 * (.5 + .5 * np.sin(2 * np.pi * (bar * 16 + st) / 256))), bar, st, (.95 if i % 3 == 0 else .6) * (1.15 if st % 4 == 0 else 1), .45 * (-1) ** i); i += 1
        if bar % 2 == 0:
            s.put("stab", low_brass(r, NOTE(ROOTS[bar] - 24), s.steps(5), 2300, .02), bar, 0, .8); s.put("stab", low_brass(r, NOTE(ROOTS[bar] - 17), s.steps(5), 2000, .02), bar, 0, .5)
        else:
            s.put("stab", low_brass(r, NOTE(ROOTS[bar] - 23), s.steps(3), 2300, .02), bar, 6, .55); s.put("stab", low_brass(r, NOTE(ROOTS[bar] - 24), s.steps(4), 2300, .02), bar, 10, .7)
    two = s.steps(32)
    for bar, path in ((0, [(0, 7), (two, 7), (two * 1.02, 6), (two * 2, 6)]), (8, [(0, 0), (two * .5, 7), (two, 5), (two * 1.5, 1), (two * 2, 1)]), (16, [(0, 8), (two, 7), (two * 1.02, 5), (two * 2, 5)]), (24, [(0, 0), (two * .5, 7), (two, 10), (two * 1.5, 9), (two * 2, 8), (two * 2.6, 7), (two * 4, 7)])):
        s.put("lead", siren(r, path, path[-1][0]), bar, 0, .9)
    for bar, notes in ((4, (12, 13)), (12, (12, 15, 16)), (20, (12, 13, 18)), (28, (7, 8, 13))):
        s.put("str", strings(r, notes, s.steps(64), 128 / 60 * 4, 4600), bar, 0, .8)
    for bar in (7, 15, 23, 31):
        n = N(s.steps(16)); u = np.linspace(0, 1, n); sw = np.stack([S.svf(S.white(n, r), 500 * 14 ** u, 1.1, "bp") for _ in range(2)], 1) * (u ** 2.4 * (1 - u ** 80))[:, None]; s.put("swell", sw, bar, 0, .8)
    x = lv(echo(s.get("arp"), s.steps(3), .38, 4), -17) + lv(s.get("stab"), -17) + lv(room(s.get("lead"), .8), -21) + lv(room(s.get("str"), .5), -20) + lv(s.get("swell"), punch=-15); x *= pump(s.n, fight_kicks(s.n), .30, .10); return glue(room(x, .12), [(63, -16), (125, -7), (250, -3), (500, -1), (1000, 0), (2000, -2), (4000, -5), (8000, -12), (14000, -21)], 1.4)


# ------------------------------------------------------------------ the Juggernaut: 96 beats a minute, 24 bars, one minute
B_ROOT = [0, 0, 1, 0, 0, 0, 6, 1, -4, -4, -5, -5, 0, 0, 1, 0, 3, 3, 1, 1, -4, -4, -5, -5]


@sound("music_boss", "music", lufs=-21, prio=232, loop=True, stream=True)
def boss(r, v):
    """Slow, because he is. Two steps a bar, brass that only knows three notes, men's voices that know two."""
    s = Song("boss", 30000, 24); r = s.r; step = [drum(r, 41, 1.1, 1.8), drum(r, 44, 1.0, 1.7)]; skin = {f: drum(r, f, .45, .9, .9) for f in (62, 74, 88)}; doors = [gate(r, 2.4, f) for f in (64, 73)]
    pat = [(6, 74, .55), (7, 74, .4), (10, 62, .7), (12, 88, .45), (13, 74, .5), (14, 62, .75), (15, 62, .5)]
    for bar in range(24):
        h = B_ROOT[bar] - 36; h = h + 12 if h < -41 else h; s.put("step", step[0], bar, 0, 1.0); s.put("step", step[1], bar, 8, .85); s.put("door", doors[bar % 2], bar, 0, .55 if bar % 2 == 0 else .3, (-.3, .3)[bar % 2])
        for st, f, g in pat if bar % 4 != 3 else pat + [(1, 88, .4), (2, 74, .5), (3, 62, .6), (4, 88, .5), (5, 74, .55), (9, 88, .5), (11, 74, .6)]:
            s.put("skin", skin[f], bar, st, g * U(r, .85, 1.05), {62: 0, 74: -.45, 88: .45}[f], U(r, 0, .004))
        for st, L, d, g in ((0, 5, 0, 1.0), (6, 2, 1, .7), (8, 6, 0, .9)) if bar % 2 == 0 else ((0, 5, 0, 1.0), (6, 2, 0, .6), (8, 3, 6, .85), (12, 4, 1, .8)):
            for o, a in ((0, 1.0), (12, .55), (19, .28)):
                s.put("brass", low_brass(r, NOTE(h + d + o), s.steps(L), 1700, .03), bar, st, g * a)
        for st in range(0, 16, 2):
            s.put("chain", clack(r, U(r, .5, .9), 1.3, 1.1, .4, .14), bar, st, (.5, .2, .35, .2)[st // 2 % 4], U(r, -.6, .6), U(r, 0, .005))
    for bar in range(0, 24, 4):
        h = B_ROOT[bar]; s.put("choir", choir(r, [h - 24, h - 17, h - 12], s.steps(28), "oa"), bar, 0, 1.0); s.put("choir", choir(r, [h - 23, h - 16, h - 11], s.steps(24), "uo"), bar + 2, 0, .9)
    x = lv(s.get("step"), punch=-8) + lv(room(s.get("door"), .6), punch=-13) + lv(room(s.get("skin"), .35, 10, 2.0), punch=-12) + lv(s.get("brass") * pump(s.n, [bar * 120000 + d for bar in range(24) for d in (0, 60000)], .35, .14), -15) + lv(room(s.get("choir"), 1.0, 20, 3.4, 3000), -17.5) + lv(room(s.get("chain"), .4), punch=-22); return glue(x, [(31, -8), (50, -1), (80, 0), (125, -1), (250, -2), (500, -3), (1000, -7), (2000, -11), (4000, -16), (8000, -24), (14000, -33)], 1.6, -13, 2.4)


@sound("music_boss_peak", "music", lufs=-23.5, prio=231, loop=True, stream=True)
def boss_peak(r, v):
    """He is hurt and he has noticed."""
    s = Song("boss_peak", 30000, 24); r = s.r; hits = [clang(r, q) for q in (.80, .84)]; low = {f: drum(r, f, .30, .6, 1.2) for f in (55, 66, 82)}
    for bar in range(24):
        h = B_ROOT[bar]; h = h + 12 if h < -3 else h
        for st in range(16):
            f = (55, 82, 66, 82, 55, 66, 82, 66)[st % 8]; s.put("roll", low[f], bar, st, (.9, .45, .6, .45)[st % 4] * U(r, .8, 1.05), {55: 0, 66: -.5, 82: .5}[f], U(r, 0, .003))
        for st in (4, 12):
            s.put("clang", hits[st > 8], bar, st, .9, .1)
        for st in range(16):
            q = (0, 1, 0, 6, 0, 1, 0, 3)[st % 8]; s.put("ost", strings(r, (h + q - 12, h + q), s.steps(.75), 0, 3800, .008), bar, st, .8 if st % 4 == 0 else .5)
    bar_s = s.steps(16)
    for bar, notes in ((0, ((0, 0), (1, 7), (2, 5), (3, 1))), (8, ((0, 8), (1, 7), (2, 6), (3, 7))), (16, ((0, 3), (1, 10), (2, 8), (3, 7)))):
        for k, q in notes:
            for o, a in ((-24, 1.0), (-17, .5), (-12, .5)):
                s.put("horn", low_brass(r, NOTE(q + o), bar_s * 1.9, 2600, .06), bar + k * 2, 0, a)
    x = lv(room(s.get("roll"), .25, 8, 1.6), punch=-11) + lv(room(s.get("clang"), .5, 10, 1.8), punch=-10) + lv(room(s.get("ost"), .35, 8, 1.8), -19) + lv(room(s.get("horn"), .5), -15); return glue(x, [(40, -12), (63, -4), (125, -2), (250, -1), (500, 0), (1000, -2), (2000, -4), (4000, -8), (8000, -15), (14000, -24)], 1.5)


# ------------------------------------------------------------------ menu: 80 beats a minute, 24 bars, 72 seconds
MENU = [(-24, -12, -5, 2, 3), (-24, -12, -8, 2, 7), (-28, -12, -9, -5, 0), (-28, -16, -9, 0, 3), (-31, -12, -7, -4, 3), (-31, -19, -7, 0, 5), (-24, -12, -5, 0, 2), (-23, -11, -7, -4, 1), (-26, -14, -11, -7, 0), (-26, -12, -11, -2, 2), (-29, -12, -10, -7, 5), (-29, -17, -10, -4, 1)]


@sound("music_menu", "music", lufs=-18.5, prio=230, loop=True, stream=True, half=True)
def menu(r, v):
    """Parking lot, three in the morning. The chime plays to nobody."""
    s = Song("menu", 36000, 24); r = s.r; low = kick(r, 41, .5, .2)
    for k, notes in enumerate(MENU):
        s.put("pad", pad(r, notes[1:], s.steps(32), 820, 1.6, 2.6, .5, .015), k * 2, 0, 1.0); f = NOTE(notes[0]); n = N(s.steps(30) + .6); t = T(n); b = S.svf(S.saw(np.full(n, f * 1.002), .1) + S.saw(np.full(n, f * .998), .6), 130 + 190 * np.exp(-t / 1.6), .9, "lp") + .8 * S.tone(np.full(n, f)); s.put("bass", b * np.minimum(1, t / .05) * np.cos(np.pi / 2 * np.clip((t - s.steps(30)) / .6, 0, 1)) ** 2, k * 2, 0, .8)
    for bar in range(24):
        s.put("heart", low, bar, 0, .9); s.put("heart", low, bar, 2.6, .55)
        for st, g in ((4, .5), (12, .7)):
            s.put("tick", clack(r, .45, .6, 1.0, .5, .1, .7), bar, st, g * U(r, .7, 1.0), (.5, -.5)[st > 8])
        if bar >= 8:                                                                                       # shelf posts join after a third of the way
            for st, h, g in (((3, -12, .5), (6, -5, .4), (11, -12, .35)) if bar % 2 == 0 else ((2, -5, .35), (6, -12, .5), (10, -7, .35), (14, -9, .4))):
                s.put("post", upright(r, NOTE(h), .7, .5), bar, st, g, U(r, -.6, .6))
        if bar % 8 == 6:
            s.put("door", gate(r, 4.5, 56, .5), bar, 8, .6, U(r, -.6, .6))
    tune = [(1, ((0, 0), (4, 7), (8, 5))), (5, ((0, 0), (4, 7), (8, 8), (12, 7))), (9, ((0, 3), (4, 2), (8, -5))), (13, ((0, 0), (4, 7), (8, 6))), (17, ((0, 5), (4, 12), (8, 10), (14, 8))), (21, ((0, 0), (4, 7), (8, 5), (14, 1)))]
    for bar, notes in tune:
        for st, h in notes:
            s.put("chime", bell(N(5.0), NOTE(h), 3.0, .8), bar, st, .9, .15); s.put("ghost", bell(N(5.0), NOTE(h - 12), 3.4, .3), bar + 2, st + .12, .55, -.4)
    for bar in (3, 11, 19):
        s.put("voice", choir(r, (-17, -12), s.steps(24), "uo", 2.0, 2.5, 1.02, .5), bar, 0, .9)
    c = s.get("chime"); c = S.around(c, lambda q: S.bp(q, 330, 5200, 2)); x = lv(s.get("pad"), -19) + lv(s.get("bass"), -18) + lv(s.get("heart"), punch=-13) + lv(room(s.get("tick"), .8), punch=-25) + lv(room(s.get("post"), .9), punch=-18) + lv(room(s.get("door"), .8), punch=-19) + lv(room(c, 1.3, 20, 3.6, 4200), punch=-9.5) + lv(room(s.get("ghost"), 1.2, 20, 3.6), punch=-16) + lv(room(s.get("voice"), 1.2, 22, 3.6, 2600), -23)
    return glue(room(x, .10), [(31, -10), (50, -2), (80, 0), (125, 0), (250, -1), (500, -2), (1000, -7), (2000, -11), (4000, -17), (8000, -25), (14000, -34)], 1.2, -16, 1.8)


# ------------------------------------------------------------------ between waves: hardly music. 60 beats a minute, 20 bars, 80 seconds
@sound("music_calm", "music", lufs=-27.5, prio=229, loop=True, stream=True, half=True)
def calm(r, v):
    """Count your money. Something is counting with you."""
    s = Song("calm", 48000, 20); r = s.r
    for k, notes in enumerate(((-36, -24, -17, -12), (-36, -24, -16, -11), (-40, -24, -16, -12), (-38, -26, -14, -9), (-41, -24, -17, -13))):
        s.put("drone", pad(r, notes, s.steps(64), 340, 4.0, 5.0, .8, .03), k * 4, 0, 1.0)
        n = N(16.0); t = T(n); f = NOTE(notes[0] + 12); y = (S.tone(np.full(n, f)) + .4 * S.tone(np.full(n, f * 1.004))) * np.sin(np.pi * np.linspace(0, 1, n)) ** .7; s.put("sub", y, k * 4, 0, .7)
    for bar in range(20):
        for st in range(0, 16, 4):
            s.put("clock", clack(r, .42, .5, .9, .4, .09, .9), bar, st, (.6, .3, .42, .3)[st // 4], (.25, -.25)[(st // 4) % 2])
    for bar, st, h, g in ((1, 8, 0, .8), (1, 14, 7, .6), (5, 4, 5, .7), (8, 0, 1, .6), (8, 6, 0, .6), (11, 8, 0, .8), (11, 13, 7, .6), (12, 2, 6, .7), (15, 4, 3, .6), (17, 10, 7, .6), (18, 0, 5, .7)):
        s.put("bell", bell(N(6.0), NOTE(h - 12), 4.0, .35), bar, st, g, U(r, -.5, .5))
    for bar, f, p in ((3, 58, -.6), (9, 52, .5), (14, 66, -.3), (18, 55, .6)):
        s.put("door", gate(r, 5.0, f, .45), bar, 10, .7, p)
    for bar in (6, 13, 19):
        n = N(3.2); u = np.linspace(0, 1, n); sw = np.stack([S.svf(S.white(n, r), 260 * 5 ** u, 2.0, "bp") for _ in range(2)], 1) * (np.sin(np.pi * u ** 1.8) ** 1.5)[:, None]; s.put("wind", sw, bar, 0, .6)
    x = lv(s.get("drone"), -16) + lv(s.get("sub"), -19) + lv(room(s.get("clock"), .9, 14), punch=-27) + lv(room(s.get("bell"), 1.6, 24, 3.8, 3000), punch=-15) + lv(room(s.get("door"), 1.2, 26, 3.6, 1800), punch=-18) + lv(room(s.get("wind"), .8), punch=-22); return glue(x, [(31, -9), (50, -1), (80, 0), (125, 0), (250, -2), (500, -5), (1000, -10), (2000, -16), (4000, -23), (8000, -32), (14000, -42)], 1.15, -18, 1.6)

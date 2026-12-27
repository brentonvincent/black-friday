"""Interface sounds made from shop things (label gun, scanner, till), and the store's signature: three tones, A - E - D. The announcer uses it plain, the stingers and the
music bend it. It is ours; it is neither the broadcaster's chime nor a bell tower nor an airport."""
import numpy as np
from recipes import sound
import synth as S
from synth import N, T, db
from guns import clack, close_room
from foley import thud, cage, can
from impacts import chip, crack
from machines import relay

U = lambda r, a, b: r.uniform(a, b)
A4, D5, E5 = 440.0, 587.33, 659.26
NOTE = lambda k: 440.0 * 2 ** (k / 12)                                                                      # half steps from A4


def bell(n, hz, t60=1.6, bright=1.0, r=None):
    """Struck tone bar, as in a mechanical door chime: fundamental, a clear fourth partial, a short wooden knock."""
    f = hz * np.array([1, 1.002, 2.76, 4.0, 5.4, 8.1]); x = S.modal(n, f, t60 * np.array([1, .9, .32, .5, .16, .08]), [1, .35, .22 * bright, .30 * bright, .12 * bright, .05 * bright]); return S.contact(x, .25) * np.minimum(1, T(n) / .0008)


def horn(x, r=None, lo=330, hi=5200):
    """Ceiling speaker."""
    y = S.bp(x, lo, hi, 2); y = S.peq(S.peq(y, 1050, 4, 1.2), 2600, 3, 1.4); return S.sat(y / (np.abs(y).max() + 1e-9), 1.25)


def in_store(x, seconds, dist=16, wet=.55, seed="pa", spread=((.012, .9, -.35), (.034, .6, .5), (.067, .4, -.75), (.098, .28, .8))):
    """Played over several ceiling speakers into the hall."""
    n = N(seconds); out = np.zeros((n, 2)); [S.add(out, x, d, g, p) for d, g, p in spread]; h = S.conv(x, S.hall(dist, 2.6, seed=seed, height=5.5, diffuse=1.3))[:n]; m = np.zeros((n, 2)); m[:len(h)] = h; return out / np.abs(out).max() + S.lp(m, 4200, 1) / np.abs(m).max() * wet


@sound("ui_move", "ui", variants=3, punch=-38, pitch=.02, pcm=True)
def ui_move(r, v):
    n = N(.05); return S.trim(chip(r, 1900, 5200, .010)[:n] * .8 + S.modal(n, [880 * U(r, .97, 1.03)], .012, [.4]), -50, .004, .006)


@sound("ui_ok", "ui", variants=2, punch=-30, pitch=.01, pcm=True)
def ui_ok(r, v):
    """Label gun: squeeze, release."""
    n = N(.16); x = np.zeros(n); S.add(x, clack(r, .55, .4, .9, .8, .09, .8), 0, .75); S.add(x, clack(r, .40, .4, 1.1, .4, .07, .7), .046, .55); S.add(x, thud(r, 210, .03, .3, .06, .4), 0, .4); return S.trim(x, -52)


@sound("ui_back", "ui", variants=2, punch=-32, pitch=.01, pcm=True)
def ui_back(r, v):
    n = N(.14); x = np.zeros(n); S.add(x, clack(r, .75, .3, .6, 1.0, .09, 1.0), 0, .7); S.add(x, thud(r, 150, .04, .3, .08, .5), 0, .5); return S.trim(x, -52)


@sound("ui_buy", "ui", variants=2, punch=-23.5, pcm=True)
def ui_buy(r, v):
    """Scanner beep, till drawer, change."""
    n = N(.85); x = np.zeros(n); m = N(.075); e = np.sin(np.pi * np.linspace(0, 1, m)) ** .2; S.add(x, (S.tone(np.full(m, 1864.7)) + .25 * S.tone(np.full(m, 1864.7 * 2)) + .12 * S.tone(np.full(m, 1864.7 * 3))) * e, 0, .22); S.add(x, clack(r, 1.2, .6, .9, 1.0, .16), .115, .55); S.add(x, thud(r, 118, .07, .5, .2, .8), .175, .70); S.add(x, clack(r, 1.9, .8, .7, 1.2, .25), .175, .60)
    for k in range(6):
        f = U(r, 2900, 5200); S.add(x, S.modal(N(.22), [f, f * 1.51, f * 2.3], [.11, .07, .04], [.6, .45, .25]), .19 + .028 * k + U(r, 0, .015), U(r, .10, .24))
    return S.trim(close_room(x, .10))


@sound("ui_denied", "ui", variants=1, punch=-27, pcm=True)
def ui_denied(r, v):
    n = N(.30); x = np.zeros(n)
    for at in (0, .125):
        m = N(.095); e = np.interp(np.linspace(0, 1, m), [0, .05, .8, 1], [0, 1, .8, 0]); S.add(x, S.lp(np.tanh(1.5 * (S.saw(np.full(m, 138.6)) + S.saw(np.full(m, 146.8)))), 1500, 2) * e, at, .6)
    return S.fades(x, .001, .01)


@sound("ui_cash", "ui", variants=4, punch=-34, pitch=.015, vary_db=.5, pcm=True)
def ui_cash(r, v):
    """Two coins. Plays on every kill, so it stays small."""
    n = N(.24); x = np.zeros(n); f = [3480, 3910, 3690, 4140][v % 4]; S.add(x, S.modal(N(.2), [f, f * 1.47, f * 2.26], [.09, .06, .03], [.6, .4, .2]), 0, .5); S.add(x, S.modal(N(.2), np.array([f, f * 1.47, f * 2.26]) * 1.19, [.13, .08, .04], [.6, .4, .2]), .055, .7); return S.trim(x, -52)


@sound("ui_ping", "ui", variants=1, punch=-26, pcm=True)
def ui_ping(r, v):
    n = N(.9); x = bell(n, E5, .55, .5) * .8; S.add(x, bell(N(.8), A4 * 2, .60, .5), .085, .8); return S.fades(x, 0, .1)


@sound("ui_tick", "ui", variants=1, punch=-32, pcm=True)
def ui_tick(r, v):
    """Last seconds before the doors open."""
    n = N(.12); return S.trim(clack(r, .6, .5, .8, .9, .12, .5) * .7 + S.modal(n, [1174.7, 2349], [.05, .02], [.5, .2]), -52)


@sound("ui_scan", "ui", variants=1, punch=-23)
def ui_scan(r, v):
    """Aisle Scan: one wide sweep and what comes back from the shelves."""
    n = N(2.6); t = T(n); m = N(.55); u = np.linspace(0, 1, m); ping = (S.tone(780 * 2.2 ** u) + .3 * S.tone(1562 * 2.2 ** u)) * np.sin(np.pi * u ** .4) ** 1.5; x = np.zeros((n, 2)); S.add(x, ping, 0, .7, 0.0)
    for k in range(9):
        S.add(x, S.lp(ping, 2600 - 200 * k, 1), .16 + .145 * k * U(r, .9, 1.1), .42 * .74 ** k, U(r, -.9, .9))
    h = S.conv(x, S.hall(12, 2.2, seed="scan"))[:n]; return S.fades(S.hp(x + S.lp(h, 3500, 1) / np.abs(h).max() * .25, 200), 0, .5)


# what tells you that you hit, and how well. Short enough for a machine gun.
@sound("ui_hit", "ui", variants=4, punch=-21.5, pitch=.03, vary_db=.6, pcm=True)
def ui_hit(r, v):
    n = N(.05); return S.trim(S.bp(S.white(n, r), 1600, 6000, 1) * S.fall(n, .014) * .7 + S.modal(n, [1480 * U(r, .97, 1.03), 2790], [.018, .010], [.8, .4]), -50, .004, .006)


@sound("ui_leg", "ui", variants=3, punch=-20.5, pitch=.03, vary_db=.6, pcm=True)
def ui_leg(r, v):
    """Blunt: you hit him, but not where it counts."""
    n = N(.07); t = T(n); return S.trim(S.tone(300 * (1 + .5 * np.exp(-t / .004))) * S.fall(n, .034) * np.minimum(1, t / .001) + S.lp(S.white(n, r), 800, 2) * S.fall(n, .014) * .5, -50, .004, .006)


@sound("ui_head", "ui", variants=3, punch=-17.5, pitch=.012, vary_db=.3, pcm=True, prio=200)
def ui_head(r, v):
    """Crisp: a dry snap on hard wood, and .04 s behind it, where the shot itself has made room, a small bell."""
    n = N(.27); x = np.zeros(n); t = T(n); f = 2637 * U(r, .994, 1.006); knock = S.tone(700 * (1 + .8 * np.exp(-t / .002))) * S.fall(n, .028) * np.minimum(1, t / .0002)
    x += knock * .55 + S.hp(S.white(n, r), 4200, 1) * S.fall(n, .0065) * .45; S.add(x, S.modal(N(.22), [f, f * 1.5, f * 2.41], [.150, .085, .040], [1, .55, .30]), .040, .72); return S.trim(x, -50)


@sound("ui_headkill", "ui", variants=3, punch=-16.0, pitch=.010, vary_db=.3, pcm=True, prio=200)
def ui_headkill(r, v):
    """The best sound you can make in this store: the snap, the bell, a second one a fourth above it, and something heavy that lands under them."""
    n = N(.42); x = np.zeros(n); S.add(x, ui_head(r, v), 0, .80); S.add(x, S.modal(N(.32), [3520, 5280, 8390], [.23, .12, .050], [1, .45, .20]), .105, .66); S.add(x, thud(r, 120, .10, .7, .20, .6), .040, .55); return S.trim(x, -50)


@sound("ui_kill", "ui", variants=3, punch=-21.5, pitch=.015, vary_db=.3, pcm=True)
def ui_kill(r, v):
    n = N(.18); x = thud(r, 165, .06, .7, .16, .6)[:n]; x = np.pad(x, (0, n - len(x))); S.add(x, S.modal(N(.12), [987.8, 1975], [.045, .02], [.6, .25]), .004, .6); S.add(x, clack(r, .6, .3, .8, .6, .08, .8), 0, .35); return S.trim(x, -50)


# ------------------------------------------------------------------ announcer and stingers
@sound("pa_chime", "ui", variants=1, punch=-21, prio=185)
def pa_chime(r, v):
    """Three tones before every announcement."""
    n = N(2.0); x = np.zeros(n); [S.add(x, bell(N(1.5), f, 1.25, .8), at, g) for f, at, g in ((A4, 0, 1.0), (E5, .23, .95), (D5, .46, 1.0))]; w = 1 + .0016 * np.sin(S.TAU * 5.3 * T(n)); return S.fades(in_store(horn(S.warp(x, w)[:N(1.95)]), 3.4), 0, .8)


def swell_noise(r, seconds, lo, hi, power=2.6):
    """Reversed cymbal without a cymbal."""
    n = N(seconds); u = np.linspace(0, 1, n); return np.stack([S.svf(S.white(n, r), lo * (hi / lo) ** u, 1.2, "bp") for _ in range(2)], 1) * (u ** power * (1 - u ** 60))[:, None]


def drum(r, f=52, t60=.9, n=1.6, hard=1.0):
    """Very large drum: the skin, the shell, the stick."""
    m = N(n); t = T(m); x = S.tone(f * (1 + 1.1 * np.exp(-t / .022) + .12 * np.exp(-t / .2))) * S.fall(m, t60) + S.tone(f * 1.59 * (1 + .5 * np.exp(-t / .02))) * S.fall(m, t60 * .5) * .5 + S.tone(f * 2.3) * S.fall(m, t60 * .3) * .3; z = S.svf(S.white(m, r), 160 + 2600 * hard * np.exp(-t / .010), .8, "lp") * S.fall(m, .16); return S.sat(x + z / np.abs(z).max() * .7 * hard, 1.8)


def gate(r, n=2.2, f0=96, bright=1.0):
    """Steel roller door taking a hit."""
    m = N(n); f = S.plate(f0, 2.6, 44) * (1 + .014 * r.standard_normal(44)); x = S.contact(S.modal(m, f, 1.5 * (f / f0) ** -.55, r.uniform(.2, 1, 44) * db(-.55 * np.arange(44.0) / bright), r.uniform(0, 6, 44)), .35); return x / np.abs(x).max()


def low_brass(r, hz, seconds, open_=1400, swell=.10):
    """Dark detuned stack that growls open and closes again."""
    n = N(seconds); u = np.linspace(0, 1, n); out = np.zeros((n, 2)); vib = 1 + .003 * S.smooth_noise(n, r, 4)
    for k, d in enumerate((-.09, -.05, .0, .045, .10)):
        s = S.saw(hz * 2 ** (d / 12) * vib, U(r, 0, 1)); S.add(out, s, 0, .4, (-.8, .5, 0, -.5, .8)[k])
    e = np.minimum(1, T(n) / swell) ** 1.5 * (1 - u) ** .8; fc = 90 + open_ * e ** 1.6; y = np.stack([S.svf(out[:, c], fc, 1.3, "lp") for c in range(2)], 1); return S.sat(y, 1.6) * e[:, None]


def finish(x, seconds, wet=.35, dist=9, seed="sting", cut=30):
    n = N(seconds); y = np.zeros((n, 2)); m = min(n, len(x)); y[:m] = x[:m]; h = S.conv(y, S.hall(dist, 2.8, seed=seed, diffuse=1.4))[:n]; z = S.hp(y / np.abs(y).max() + S.lp(h, 5000, 1) / np.abs(h).max() * wet, cut); return S.limit(S.fades(S.norm(z, 1.1), 0, .9), .96)


@sound("wave_start", "ui", variants=2, punch=-13.5, prio=200)
def wave_start(r, v):
    """Breath in, and the shutters come down."""
    x = np.zeros((N(5.0), 2)); at = .42; S.add(x, swell_noise(r, at, 300, 5200), 0, .55)
    S.add(x, drum(r, 48, 1.1, 1.8), at, 1.0, 0.0); S.add(x, gate(r, 2.4, 88), at, .55, -.25); S.add(x, gate(r, 2.0, 131, .8), at + .02, .30, .5); S.add(x, low_brass(r, NOTE(-36), 3.2, 1500), at, .75); S.add(x, low_brass(r, NOTE(-35 if v else -29), 2.9, 900, .5), at + .10, .32); S.add(x, drum(r, 58, .7, 1.2, .7), at + .46, .45, .2); return finish(x, 5.0)


@sound("wave_clear", "ui", variants=2, punch=-19, prio=190)
def wave_clear(r, v):
    """The signature, resolved: A - E - F sharp. Everybody breathes out."""
    x = np.zeros((N(6.0), 2)); S.add(x, drum(r, 42, 1.4, 2.0, .3), 0, .55, 0.0)
    for f, at, g, p in ((A4, .05, .8, -.3), (E5, .33, .75, .3), (NOTE(9), .61, .85, 0.0), (NOTE(12), 1.17, .45, .4)):
        S.add(x, bell(N(3.2), f, 2.4, .6), at, g * .5, p)
    for k, (h, p) in enumerate(((-24, 0), (-12, -.5), (-5, .5), (-3 if v else 4, -.2))):
        n = N(4.6); e = np.sin(np.pi * np.linspace(0, 1, n) ** .55) ** 1.6; w = 1 + .0025 * np.sin(S.TAU * (4.2 + .3 * k) * T(n)); y = sum(S.saw(NOTE(h) * 2 ** (d / 12) * w, U(r, 0, 1)) for d in (-.07, .0, .08)); S.add(x, S.svf(y, 260 + 900 * e, .8, "lp") * e, .05, .16, p)
    return finish(x, 6.0, .50, 12)


@sound("stinger_blackout", "ui", variants=1, punch=-12.5, prio=220)
def stinger_blackout(r, v):
    """The floor drops out; far up something thin keeps ringing."""
    n = N(6.5); x = np.zeros((n, 2)); t = T(n); S.add(x, drum(r, 40, 1.6, 2.4), 0, 1.0, 0.0); f = 34 + 150 * np.exp(-t / .55); sink = np.tanh(1.6 * (S.saw(f) + S.saw(f * 1.012, .3))) * np.exp(-t / 1.1); S.add(x, S.svf(sink, 120 + 2200 * np.exp(-t / .5), 1.0, "lp"), 0, .65, 0.0); S.add(x, gate(r, 3.2, 61), .0, .5, .2)
    for k, h in enumerate((24, 25, 30, 31)):                                                                # a cluster of glass, very quiet
        m = N(5.2); e = np.sin(np.pi * np.linspace(0, 1, m) ** .8) ** 2; w = 1 + .004 * np.sin(S.TAU * (3.1 + .7 * k) * T(m) + k); S.add(x, (S.tone(NOTE(h) * w) + .3 * S.tone(NOTE(h) * 2.01 * w)) * e, .9, .055, (-.8, .7, -.3, .4)[k])
    S.add(x, drum(r, 44, .8, 1.2, .2), 3.2, .28, 0.0); S.add(x, drum(r, 41, .8, 1.2, .2), 3.55, .20, 0.0); return finish(x, 6.5, .45, 14)


@sound("stinger_boss", "ui", variants=1, punch=-10.5, prio=225)
def stinger_boss(r, v):
    """Three steps of something that does not need to run."""
    x = np.zeros((N(7.5), 2)); S.add(x, swell_noise(r, .5, 200, 3600), 0, .5)
    for k, (at, h) in enumerate(((.5, -36), (1.45, -35), (2.40, -30))):
        S.add(x, drum(r, 44 + 3 * k, 1.3, 2.0), at, 1.0, 0.0); S.add(x, gate(r, 2.6, 74 + 9 * k), at, .60, (-.4, .4, 0)[k]); S.add(x, low_brass(r, NOTE(h), 1.3 if k < 2 else 4.2, 2100, .06), at, .85); S.add(x, low_brass(r, NOTE(h + 6), 1.2 if k < 2 else 3.8, 1500, .08), at, .42)
    n = N(3.2); u = np.linspace(0, 1, n); S.add(x, S.svf(S.saw(NOTE(1) * 2 ** (.5 * np.sin(np.pi * u))), 1500, 2.5, "bp") * np.sin(np.pi * u) ** 1.5, 2.6, .16, .3); return finish(x, 7.5, .40, 10)


@sound("stinger_down", "ui", variants=1, punch=-17, prio=200)
def stinger_down(r, v):
    """You are on the floor."""
    n = N(3.2); x = np.zeros((n, 2)); t = T(n); f = NOTE(-24) * 2 ** (-5 / 12 * np.minimum(1, t / 1.6)); y = S.svf(S.saw(f) + S.saw(f * 1.008, .4), 900 * np.exp(-t / .7) + 90, 1.2, "lp") * np.minimum(1, t / .02) * np.exp(-t / 1.0); S.add(x, y, 0, .7, 0.0); S.add(x, drum(r, 46, 1.0, 1.6, .5), 0, .9, 0.0); S.add(x, bell(N(2.4), D5 / 2, 1.8, .4), .05, .25, -.2); S.add(x, bell(N(2.4), NOTE(-6), 1.8, .4), .38, .25, .2); return finish(x, 3.2, .4)


@sound("stinger_up", "ui", variants=1, punch=-21, prio=180)
def stinger_up(r, v):
    """Back on your feet."""
    x = np.zeros((N(2.6), 2)); [S.add(x, bell(N(2.0), f, 1.3, .7), at, .5, p) for f, at, p in ((A4 / 2, 0, -.2), (E5 / 2, .10, .2), (A4, .20, 0.0))]; S.add(x, drum(r, 60, .5, .8, .4), 0, .5, 0.0); return finish(x, 2.6, .35)


@sound("stinger_victory", "ui", variants=1, punch=-14.5, prio=225)
def stinger_victory(r, v):
    """Morning. The signature climbs until it opens up into A major."""
    x = np.zeros((N(10), 2)); t = 0.0
    for f, d, g in ((A4 / 2, .36, .8), (E5 / 2, .36, .8), (D5 / 2, .36, .8), (A4, .36, .9), (E5, .36, .9), (NOTE(9), .72, 1.0), (NOTE(12), 1.4, 1.0)):
        S.add(x, bell(N(3.5), f, 2.4, .8), t, g * .45, .25 * np.sin(t * 5)); t += d
    for h, at, L, p in ((-36, 0, 2.2, 0), (-24, 0, 2.2, -.4), (-31, 1.8, 2.0, .4), (-34, 1.08, 1.6, .2), (-36, 2.52, 6.5, 0), (-24, 2.52, 6.5, -.5), (-17, 2.52, 6.5, .5), (-12, 2.52, 6.5, -.2), (-8, 2.52, 6.5, .3)):
        S.add(x, low_brass(r, NOTE(h), L, 1500, .18), at, .40)
    [S.add(x, drum(r, 50, 1.0, 1.6), at, g, 0.0) for at, g in ((0, .8), (1.08, .5), (1.80, .6), (2.16, .5), (2.52, 1.0))]; return finish(x, 10, .45, 12)


@sound("stinger_defeat", "ui", variants=1, punch=-15, prio=225)
def stinger_defeat(r, v):
    """The signature backwards, each tone lower than it should be. The doors stay shut."""
    x = np.zeros((N(9.5), 2)); [S.add(x, bell(N(4), f, 3.0, .4), at, .5, p) for f, at, p in ((D5 / 2, .1, -.3), (NOTE(-6), .9, .3), (NOTE(-13), 1.7, -.1), (NOTE(-14), 3.1, .1))]
    S.add(x, low_brass(r, NOTE(-36), 6.0, 700, .6), .1, .7); S.add(x, low_brass(r, NOTE(-29), 5.0, 600, .9), .9, .35); S.add(x, low_brass(r, NOTE(-38), 5.5, 600, .5), 3.1, .6); [S.add(x, drum(r, 40, 1.5, 2.2, .5), at, g, 0.0) for at, g in ((.1, .9), (3.1, 1.0))]; S.add(x, gate(r, 3.5, 58, .6), 3.1, .4, .1); return finish(x, 9.5, .5, 14)


@sound("flash_sale", "ui", variants=1, punch=-19, prio=195)
def flash_sale(r, v):
    """Everything must go. A cheerful jingle from a tape older than the building."""
    n = N(3.4); x = np.zeros(n); beat = .150
    for k, (h, d) in enumerate(((0, 1), (4, 1), (7, 1), (12, 2), (9, 1), (7, 1), (9, 1), (12, 3))):
        at = beat * sum(q for _, q in ((0, 1), (4, 1), (7, 1), (12, 2), (9, 1), (7, 1), (9, 1), (12, 3))[:k]); m = N(beat * d * .92 + .05); e = np.interp(np.linspace(0, 1, m), [0, .02, .7, 1], [0, 1, .7, 0]); f = np.full(m, NOTE(h)); S.add(x, (S.square(f, .5) * .35 + S.square(f * 2, .5) * .14 + S.tone(f * 3) * .10) * e, at, .5); S.add(x, bell(N(.9), NOTE(h) * 2, .5, .8), at, .35)
        if k in (0, 3, 7):
            for q in (-12, -8, -5):
                S.add(x, S.square(np.full(m, NOTE(q)), .5) * e * .16, at, .5)
    t = T(n); w = 1 + .006 * np.sin(S.TAU * 1.1 * t) + .0035 * np.sin(S.TAU * 6.3 * t); y = S.warp(x, w)[:N(3.0)]; return S.fades(in_store(horn(y, None, 300, 4600), 4.6, wet=.45, seed="sale"), 0, .9)

"""Gunfire and gun handling for our eleven guns.
A shot is built the way it happens: a pressure pulse and a jet of gas at the muzzle, answered by floor, body and shelves within a few milliseconds, squeezed by the
ear (saturation and compression), with the gun's own machinery on top. The hall's answer is a separate `_tail`, the view from the other end of the store is `_far`."""
import numpy as np
from recipes import register
import synth as S
from synth import N, T, db


# ------------------------------------------------------------------ metal and plastic parts
def clack(r, size=1.0, ring=1.0, bright=1.0, body=1.0, n=.22, plastic=0.0):
    """Two gun parts meeting. size: 0.5 small lever, 1 bolt catch, 2 heavy bolt. ring: how long steel sings. plastic: 0 steel .. 1 polymer."""
    m = N(n); f, t60, a = S.modes(r, 15, 1150 / size ** .55, 10500 / size ** .2, .055 * ring * size ** .4, .012 * ring, -2.6 + 1.2 * (bright - 1), 1.25)
    a = a * np.where(f > 3000, bright, 1.0) * (1 - .75 * plastic); x = S.contact(S.modal(m, f, t60, a), .09 * size)
    f2, t2, a2 = S.modes(r, 5, 210 / size ** .5, 900 / size ** .4, .040 * size ** .3, .020, -2.0); low = S.contact(S.modal(m, f2, t2, a2), .35 * size)
    f3, t3, a3 = S.modes(r, 7, 620 / size ** .4, 3600, .016, .006, -2.5); pl = S.contact(S.modal(m, f3, t3, a3), .2)
    tick = S.bp(S.white(m, r), 1800, 14000, 1) * S.fall(m, .006 + .004 * size)
    x = x / (np.abs(x).max() + 1e-9) + low / (np.abs(low).max() + 1e-9) * .75 * body + pl / (np.abs(pl).max() + 1e-9) * plastic * 1.1 + tick / (np.abs(tick).max() + 1e-9) * .45 * bright
    return S.norm(x, 1.0)


def slide(r, seconds, lo=1200, hi=7500, shape="in", rough=70):
    """Steel or polymer sliding in a guide."""
    n = N(seconds); u = np.linspace(0, 1, n); e = {"in": u ** 1.6 * (1 - u ** 14), "out": (1 - u) ** .7 * np.minimum(1, u * 14), "flat": np.sin(np.pi * u) ** .5}[shape]; x = S.rub(n, r, lo, hi, e, rough, .75); return x / (np.abs(x).max() + 1e-9)


def spring(r, f0=950, n=.3, t60=.16):
    """Coil spring twang: closely spaced overtones that beat."""
    m = N(n); k = np.arange(1, 9); f = f0 * k ** 1.12 * (1 + .012 * r.standard_normal(8)); f = np.concatenate([f, f * (1.013 + .006 * r.random(8))]); return S.norm(S.modal(m, f, np.tile(t60 / k ** .35, 2), np.tile(k ** -1.1, 2), r.uniform(0, 6, 16)), 1)


def cloth(r, seconds, level=1.0, lo=350, hi=4200):
    n = N(seconds); e = np.exp(1.1 * S.smooth_noise(n, r, 7) - 1.2) * np.sin(np.pi * np.linspace(0, 1, n)) ** .7
    return S.rub(n, r, lo, hi, e * min(1.0, .75 / e.max()), 55, .5) / 3 * level                    # the cap keeps a lucky draw from drowning what it accompanies


ROOM = None


def close_room(x, wet=.16, seconds=None):
    """The few meters around the player, for foley."""
    global ROOM
    ROOM = S.small_room() if ROOM is None else ROOM; n = N(seconds) if seconds else len(x) + N(.12); y = S.conv(x, ROOM)[:n].mean(1); out = np.zeros(n); out[:len(x)] = x[:n]; return out + y * wet


# ------------------------------------------------------------------ the shot itself
def near_ir(r, taps, seconds, t60, hz, spread=.5):
    """What the first 60 ms of a real place do to a bang: body, floor, shelves, each a little duller and later. The floor is never at the same distance twice, so no pitch builds up."""
    n = N(seconds); out = np.zeros((n, 2)); t = np.sort(np.concatenate([[.0007 + .0005 * r.random(), .0019 + .0011 * r.random(), .0052 + .0062 * r.random()], .003 + (seconds * .85) * r.random(taps) ** 1.5]))
    for q in t:
        i = int(q * 48000); g = r.choice([-1, 1], p=[.42, .58]) * r.uniform(.45, 1) * 10 ** (-3 * q / t60) * .55; k = N(.0015); ker = S.lp1(np.concatenate([[1.0], np.zeros(k)]), hz / (1 + q * 55)); w = r.uniform(-spread, spread)
        for c in range(2):
            j = i + int(r.integers(0, 14)); m = min(len(ker), n - j)
            if m > 0:
                out[j:j + m, c] += ker[:m] * g * (1 + (w if c else -w))
    for c in range(2):
        z = S.white(n, r) * S.fall(n, t60 * 1.1) * np.minimum(1, T(n) / .003); z = S.lp(z, hz * .7, 1); out[:, c] += z / np.sqrt((z ** 2).sum()) * .70
    out[0] += 1.0; return out


# ms: length of the pressure pulse. jet: gas noise (level, t60, center Hz). bodies: noisy resonances (Hz, level, t60). thump: start Hz, end Hz, glide s, t60, level. crack: level of the sharp edge above 2.5 kHz and its t60
# cycle: (time, size, level, ring) of the moving parts. drive: how hard the ear is pushed. len: seconds. tail: level dB, size factor. punch/sup: loudness of the shot and the suppressed shot
# color: energy per third octave the finished shot should have, the gun's voice. It decides more than anything else whether two guns sound alike: keep them apart (`test_client_audio guns` prints the two that are closest)
# press: how hard the shot is squeezed (3 = dense, 1.8 = a dry snap). ring: steel that sings on (Hz, level, t60). spray: shot and wads hissing out behind (level, t60). slap: the far wall throws the crack back (s, level)
GUNS = {
    # the gift nobody asked for: a thin dry snap, the slide right behind it, hardly any bottom
    "pistol": dict(ms=.30, jet=(.60, .075, 1700), bodies=[(330, .50, .085), (760, .70, .075), (1450, .95, .070), (2700, .55, .045)], thump=(260, 128, .012, .050, .34), crack=(.95, .036), cycle=[(.017, .55, .20, 1.3), (.046, .7, .26, 1.1)], drive=1.9, press=1.8, len=.32, tail=(-23, .70), punch=-14.6, sup=-29.4, near=(10, .050, .080, 9500), far=(560, 2800),
                   color=[(50, -36), (80, -26), (125, -17), (200, -10), (315, -7), (500, -4.5), (800, -1.5), (1250, 0), (2000, -1), (3150, -2.5), (5000, -5), (8000, -9), (12500, -15), (18000, -22)]),
    # a zipper: tiny, bright, papery
    "mpistol": dict(ms=.22, jet=(.62, .050, 3000), bodies=[(620, .40, .050), (1700, .80, .045), (3300, .95, .036), (5200, .50, .026)], thump=(320, 190, .009, .034, .20), crack=(1.15, .026), cycle=[(.012, .42, .26, 1.1), (.030, .5, .30, 1.0)], drive=1.9, press=1.8, len=.21, tail=(-26, .55), punch=-16.0, sup=-30.4, near=(8, .036, .055, 11000), far=(800, 3600),
                    color=[(63, -38), (100, -30), (160, -22), (250, -16), (400, -12), (630, -8.5), (1000, -5), (1600, -2), (2500, 0), (4000, 0), (6300, -2.5), (10000, -7), (16000, -14)]),
    # a cannon with a handle: hard crack, then the floor drops out, the frame rings, the hall answers for a long time. No slide, no bolt
    "revolver": dict(ms=.74, jet=(.85, .125, 1300), bodies=[(78, 1.0, .24), (150, .60, .16), (560, .40, .075), (2300, 1.0, .060)], thump=(190, 62, .025, .25, 1.30), crack=(1.7, .050), cycle=[], drive=3.4, press=2.5, len=.90, tail=(-10, 1.30), punch=-8.0, sup=-23.6, near=(16, .095, .16, 9000), far=(230, 2500), ring=[(1870, .125, .42), (2960, .080, .30), (4410, .045, .20)],
                     color=[(31, -16), (50, -3), (80, 0), (125, -2), (200, -8), (315, -12), (500, -13), (800, -10), (1250, -4.5), (2000, -1), (3150, -2.5), (5000, -6), (8000, -12), (12500, -20)]),   # a sewing machine in a coat: dull knock from the belly, a big bolt slapping, no top
    "smg": dict(ms=.46, jet=(.50, .070, 700), bodies=[(240, .80, .090), (520, 1.0, .080), (860, .85, .060), (1500, .30, .040)], thump=(200, 104, .014, .070, .62), crack=(.34, .024), cycle=[(.015, 1.35, .34, .7), (.040, 1.6, .42, .7)], drive=2.5, press=2.4, len=.30, tail=(-22, .68), punch=-13.8, sup=-28.2, near=(11, .055, .080, 5200), far=(430, 1700),
                color=[(50, -24), (80, -12), (125, -5), (200, -2.5), (315, -1), (500, 0), (800, -.5), (1250, -4), (2000, -8), (3150, -11.5), (5000, -15), (8000, -20), (12500, -27)]),
    # a whip: the crack leads, some push below, a hole in the middle
    "rifle": dict(ms=.40, jet=(.85, .120, 3000), bodies=[(105, .80, .13), (1500, .60, .080), (3000, 1.0, .080), (5200, .60, .050)], thump=(190, 70, .020, .085, .78), crack=(1.75, .072), cycle=[(.019, .8, .13, 1.4), (.050, 1.1, .17, 1.4)], drive=2.9, len=.44, tail=(-15, .98), punch=-11.4, sup=-26.0, near=(14, .070, .115, 12500), far=(520, 3600),
                  color=[(40, -20), (63, -8), (100, -3.5), (160, -6), (250, -11), (400, -13), (630, -11), (1000, -7), (1600, -3), (2500, 0), (4000, 0), (6300, -2.5), (10000, -7), (16000, -14)]),
    # a door slammed by somebody big: slow, dark, two heavy pieces of steel behind every shot
    "hrifle": dict(ms=.90, jet=(.85, .180, 560), bodies=[(80, 1.0, .21), (210, .95, .20), (420, 1.0, .17), (800, .40, .080)], thump=(150, 52, .034, .18, 1.05), crack=(.55, .036), cycle=[(.024, 2.1, .28, 1.3), (.070, 2.5, .38, 1.2)], drive=3.4, len=.66, tail=(-12, 1.10), punch=-9.6, sup=-24.8, near=(15, .085, .155, 5600), far=(250, 1600),
                   color=[(31, -14), (50, -4), (80, 0), (125, 0), (200, -.5), (315, 0), (500, -.5), (800, -5), (1250, -9), (2000, -11), (3150, -13), (5000, -15.5), (8000, -19), (12500, -26)]),    # a wall of air: the widest bottom of all, shot and wads hissing out behind it
    "shotgun": dict(ms=1.25, jet=(1.35, .42, 600), bodies=[(52, 1.0, .42), (105, 1.0, .36), (230, .85, .28), (700, .60, .17)], thump=(120, 38, .055, .34, 1.25), crack=(.70, .060), cycle=[], drive=3.8, len=1.10, tail=(-9, 1.35), punch=-7.4, sup=-22.6, near=(20, .125, .26, 7000), far=(170, 1700), spray=(.30, .46),
                    color=[(25, -8), (40, 0), (63, 0), (100, -.5), (160, -2), (250, -3.5), (400, -4.5), (630, -5.5), (1000, -6.5), (1600, -7), (2500, -8.5), (4000, -11.5), (6300, -15.5), (10000, -21), (16000, -29)]),
    # a machine shop: nasal, ringing steel, links and box rattling along
    "lmg": dict(ms=.50, jet=(.70, .080, 1500), bodies=[(165, .95, .10), (1050, 1.0, .100), (1650, .95, .080), (2500, .50, .055)], thump=(210, 112, .016, .075, .90), crack=(.80, .040), cycle=[(.014, 1.8, .36, 1.7), (.042, 2.1, .46, 1.6)], drive=3.0, len=.42, tail=(-17, .85), punch=-10.8, sup=-25.4, near=(13, .066, .095, 8000), far=(400, 2400), ring=[(1130, .120, .18), (1790, .095, .15), (2870, .055, .10)],
                color=[(40, -28), (63, -17), (100, -6), (160, -1), (250, -2.5), (400, -6), (630, -4.5), (1000, 0), (1600, 0), (2500, -3), (4000, -7), (6300, -11), (10000, -16), (16000, -24)]),   # the last word: everything at once and the longest, the wall across the store throws it back
    "sniper": dict(ms=.80, jet=(1.2, .46, 2600), bodies=[(60, 1.0, .40), (150, .60, .26), (1200, .60, .20), (3400, 1.0, .20)], thump=(150, 40, .048, .32, 1.10), crack=(2.3, .23), cycle=[], drive=3.8, len=1.25, tail=(-7, 1.55), punch=-6.9, sup=-22.0, near=(22, .120, .28, 14000), far=(260, 3600), slap=(.112, .52),
                   color=[(25, -12), (40, -3), (63, -1), (100, -4), (160, -8), (250, -10), (400, -9), (630, -6.5), (1000, -4), (1600, -1.5), (2500, 0), (4000, 0), (6300, -2), (10000, -5.5), (16000, -11)]),}
SUP_COLOR = [(40, -16), (80, -6), (125, -2), (200, 0), (315, -1), (500, -3), (800, -6), (1250, -9), (2000, -10), (3150, -11), (5000, -14), (8000, -20), (12500, -28)]      # a push, a hiss, and the action


def sup_color(g):
    """A can makes every gun soft, but not the same: a third of its own voice stays."""
    f = [q[0] for q in SUP_COLOR]; at = lambda c: np.interp(np.log2(f), [np.log2(q[0]) for q in c], [q[1] for q in c]); mean = np.mean([at(q["color"]) for q in FIRST.values()], 0); own = np.clip(at(GUNS[g]["color"]) - mean, -14, 14) * .34; return [(h, q[1] + o) for h, q, o in zip(f, SUP_COLOR, own)]


def shot(r, g, sup=False):
    """Dry blast -> nearby reflections -> voice -> squeeze -> machinery. Stereo."""
    p = GUNS[g]; L = p["len"] * (.75 if sup else 1); n = N(L); vr = lambda a: 1 + a * r.uniform(-1, 1); ms = p["ms"] * vr(.06); tm = T(n)
    # muzzle: main pulse, a weaker second one (gas column bouncing in the barrel) and its echo
    edge = S.blast(n, ms, .0004) * 1.0 + S.blast(n, ms * 1.7, .0004 + ms * .0031) * -.34 + S.blast(n, ms * .8, .0004 + ms * .0062) * .20
    lvl, jt, jc = p["jet"]; jt *= vr(.1); j = S.shaped(n, r, [(40, -16), (jc * .35, -4), (jc, 0), (jc * 3, -4), (9000, -11), (20000, -24)]); flick = np.maximum(.1, 1 + .5 * S.smooth_noise(n, r, 420) + .35 * S.smooth_noise(n, r, 90)); jet = j * flick * S.fall(n, jt, .0004) * np.minimum(1, tm / .0006)
    body = np.zeros(n)
    for f, a, t60 in p["bodies"]:                                                              # each resonance is narrow noise, never a clean note
        z = S.white(n, r) * S.fall(n, t60 * vr(.1), .0005); z = S.svf(z, f * vr(.05), 1.25, "bp"); body += z / (np.abs(z).max() + 1e-9) * a
    f0, f1, gl, tt, tl = p["thump"]; fr = (f1 + (f0 - f1) * np.exp(-tm / gl)) * vr(.05); th = S.tone(fr, .25) * S.fall(n, tt) * np.minimum(1, tm / .0012) * tl
    low = S.svf(S.white(n, r), 1.25 * f1 + 1.2 * f0 * np.exp(-tm / .03), .9, "lp"); low = S.hp(low, 34, 2) * S.fall(n, tt * 2.1) * np.minimum(1, tm / .003); low = low / (np.abs(low).max() + 1e-9) * tl * .85     # the bottom end after the first two swings is turbulence
    cl, ct = p["crack"]; cr = S.hp(S.white(n, r), 2600, 2) * S.fall(n, ct, .0004) * np.minimum(1, np.maximum(0, tm - .0003) / .00015); cr = cr / (np.abs(cr).max() + 1e-9) * cl
    if not sup:
        x = 1.25 * edge + lvl * .62 * jet + body * .85 + th * .9 + low * .8 + cr * .85
    else:                                                                                      # the can swallows the pulse: a soft push, escaping gas, and now you hear the gun work
        push = S.lp(edge * 1.0 + body * .45 + jet * .16 * lvl, 950 if ms > .5 else 1250, 2) * .85 + (th * .30 + low * .30) * np.minimum(1, tm / .004)
        hiss = S.bp(S.white(n, r), 1700, 6800, 1) * S.swell(n, .003, .085 + .05 * ms) * np.maximum(.2, 1 + .3 * S.smooth_noise(n, r, 250)); x = push + hiss * .085 + S.lp(cr, 6500, 1) * .06
    ta, sec, t60, hz = p["near"]; ir = near_ir(r, ta, sec, t60, hz * (.55 if sup else 1)); y = S.conv(x, ir)[:n]; y = S.hp(y, 30, 2); voice = sup_color(g) if sup else p["color"]; y = S.match(y, voice, 9 if sup else 14); y /= np.abs(y).max()
    y = S.sat(y, p["drive"] * (.55 if sup else 1) * vr(.05), .04); y = S.compress(y, -13, p.get("press", 3.0), .0012, .070, 0); y = S.match(y, voice, 5 if sup else 8, .8)
    # the hall's first answers, quiet: the rest is in _tail
    early = S.conv(x, S.hall(1.0, 1.6)[:N(.16)])[:n]; e = early / (np.abs(early).max() + 1e-9); y = y / np.abs(y).max() + S.lp(e, 5200, 1) * (.10 if sup else .15)
    if "spray" in p and not sup:                                                               # nine pellets, a wad and a handful of grit leave behind the blast
        a, t60 = p["spray"]; z = S.bp(S.white(n, r), 900, 4200, 1) * S.swell(n, .016, t60) * np.maximum(.15, 1 + .7 * S.smooth_noise(n, r, 160)); y = y + (z / np.abs(z).max() * a)[:, None] * np.array([1.0, .86])
    if "slap" in p and not sup:
        at, a = p["slap"]; z = S.lp(y[:N(.12)].mean(1), 3600, 1) * np.hanning(2 * N(.12))[N(.12):]; S.add(y, np.stack([z * .8, z], 1), at * vr(.06), a)
    for f, a, t60 in p.get("ring", []):                                                        # frame, cylinder or receiver: steel that was hit hard
        z = S.contact(S.modal(n, np.array([f, f * 1.006]) * vr(.004), [t60, t60 * .8], [1.0, .6], r.uniform(0, 6, 2)), .35); y = y + (z / np.abs(z).max() * a * (.35 if sup else 1) * vr(.2))[:, None] * np.array([.9, 1.0])
    # moving parts, slightly to the right where the ejection port is; during full-auto they are what tells the guns apart
    for t, size, a, ring in p["cycle"]:
        c = clack(r, size * vr(.08), ring, 1.0, .8, .16); a = a * (1.05 if not sup else .62) * vr(.15); S.add(y, np.stack([c * .62, c * .9], 1), t * vr(.05), a)
    if "brake" in p and not sup:                                                               # the muzzle brake throws half of the gas to the sides, floor and shelves hiss
        a, t60, hz = p["brake"]; z = S.shaped(n, r, [(hz * .2, -24), (hz * .6, -4), (hz, 0), (hz * 2.5, -5), (16000, -20)]) * S.swell(n, .004, t60) * np.maximum(.2, 1 + .5 * S.smooth_noise(n, r, 120)); y = y + (z / np.abs(z).max() * a)[:, None] * np.array([.92, 1.0])
    if "crackle" in p:                                                                         # black powder goes on burning in front of the muzzle
        a, rate, sec = p["crackle"]; z = S.grains(n, r, lambda u: rate * (1 - u) ** 2, lambda q: S.hp(S.white(N(.006), q), q.uniform(900, 3200), 1) * S.fall(N(.006), .004), .012, min(L * .9, sec), lambda u: 1 - .7 * u); y = y + (z / (np.abs(z).max() + 1e-9) * a)[:, None]
    if "rattle" in p:                                                                          # links, a drum or shells that jump at every shot
        k, size, a = p["rattle"]
        for _ in range(k):
            c = clack(r, size * r.uniform(.7, 1.3), 1.1, 1.2, .2, .1); S.add(y, c * a, r.uniform(.008, .080), 1, r.uniform(-.3, .7))
    if g == "rifle":                                                                           # buffer spring
        S.add(y, np.stack([.7 * spring(r, 1180 * vr(.02), .3, .13), spring(r, 1210, .3, .13)], 1), .028, .030)
    if g == "lmg":                                                                             # belt links and the box rattle along
        for _ in range(7):
            c = clack(r, r.uniform(.35, .6), 1.1, 1.2, .2, .1); S.add(y, c * .055, r.uniform(.008, .075), 1, r.uniform(-.2, .7))
    tailcut = np.cos(np.pi / 2 * np.clip((tm - L * .35) / (L * .65), 0, 1)) ** 2; y = S.mul(y, tailcut); return S.limit(S.norm(y, 1.2), .96, .0006, .03)


def dry_bang(r, g, n):
    p = GUNS[g]; ms = p["ms"]; x = S.blast(n, ms, .0004) - .4 * S.blast(n, ms * 2.2, .0004 + ms * .003); lvl, jt, jc = p["jet"]; j = S.shaped(n, r, [(60, -10), (jc * .4, -2), (jc, 0), (jc * 3, -5), (9000, -14), (20000, -30)]) * S.fall(n, jt * .6, .0004); f0, f1, gl, tt, tl = p["thump"]; tm = T(n); th = S.tone(f1 + (f0 - f1) * np.exp(-tm / gl)) * S.fall(n, tt) * np.minimum(1, tm / .002)
    return S.match(x * 1.2 + j * .45 * lvl + th * .40 * tl, p["color"], 8)


def tail(r, g):
    """The hall answering one shot, without the shot itself."""
    p = GUNS[g]; lev, k = p["tail"]; sec = 1.15 + 1.35 * k; n = N(sec); d = dry_bang(r, g, N(.35)); t60 = tuple(np.array([2.9, 2.8, 2.5, 2.05, 1.5, .95, .52, .3]) * (.62 + .38 * k)); ir = S.hall(1.4, max(2.8, sec), t60, seed=f"tail{g}{r.integers(9)}", diffuse=1.15); y = S.conv(d, ir)[:n]
    y = S.hp(y, 55, 2); e = np.abs(y).max(); y = S.compress(y / e, -20, 2.2, .004, .12, 0); fc = 700 + 6200 * np.exp(-T(n) / (.22 * k)); y = np.stack([S.svf(y[:, c], fc, .6, "lp") for c in range(2)], 1); y = S.shelf(y, 180, 2.0)
    y = S.mul(y, np.sin(np.pi / 2 * np.clip((T(n) - .004) / .042, 0, 1)) ** 2 * np.cos(np.pi / 2 * np.clip((T(n) - sec * .6) / (sec * .4), 0, 1)) ** 2); return S.norm(y, .9)       # swells in: the edge of the shot belongs to _fire


def far(r, g):
    """Fifty meters away across the store: the edge is gone, the boom and the room arrive smeared together."""
    p = GUNS[g]; lo, hi = p["far"]; n = N(.55 + .75 * p["tail"][1]); d = dry_bang(r, g, N(.35)); ir = S.hall(48, 2.4, (2.6, 2.5, 2.2, 1.8, 1.3, .8, .4, .25), direct=0.0, seed=f"far{g}{r.integers(9)}").copy(); k = N(48 / 343)
    m = N(.004); smear = S.hp(np.concatenate([S.white(m, r) * S.fall(m, .005) * .42, np.zeros(2 * m)]), 600, 2); smear[0] += 1.6; smear = S.lp1(smear, 2600); ir[k:k + len(smear)] += smear[:, None] * .135      # shelves scatter the highs, the boom goes around them
    y = S.conv(d, ir)[N(48 / 343) - N(.002):][:n].mean(1); y = np.pad(y, (0, max(0, n - len(y))))
    y = S.hp(y, 60, 2); y = S.peq(y, lo, 4, .7); y = S.svf(y, 500 + hi * 1.5 * np.exp(-T(n) / .09), .7, "lp"); y /= np.abs(y).max(); y = S.sat(y, 1.8); y *= np.cos(np.pi / 2 * np.clip((T(n) - n / 48000 * .5) / (n / 48000 * .5), 0, 1)) ** 2; return S.norm(y, .9)


# ------------------------------------------------------------------ handling, per gun and in the order the hands work
def seq(r, seconds, items, wet=.16, rustle=.05):
    n = N(seconds); y = np.zeros(n)
    for t, x, g in items:
        S.add(y, x, t, g)
    y += cloth(r, seconds, rustle)[:n]; return S.trim(close_room(y, wet))


DRY = {"revolver": (1.0, .8), "shotgun": (1.1, .7), "sniper": (.9, 1.2), "lmg": (1.7, .7), "hrifle": (1.1, .9), "crossbow": (.8, .4), "blaster": (.8, .3)}


def dry_fire(r, g):
    c = DRY.get(g, (.7, .8)); a = clack(r, c[0] * .55, c[1], 1.1, .3, .12, .3 if g in ("blaster", "crossbow") else 0); b = clack(r, c[0], c[1], .9, .7, .16, .5 if g == "blaster" else 0)
    x = [(0, a, .35), (.016, b, 1.0)]
    if g == "blaster":
        n = N(.35); x.append((.03, S.tone(np.linspace(900, 260, n)) * S.fall(n, .25) * (1 + .5 * S.square(np.full(n, 60.0))) * .5, .5))
    return seq(r, .3, x, .14, .01)


SHAPE = {"pistol": (.8, .5, .9), "mpistol": (.75, .6, .85), "smg": (1.0, .6, 1.0), "rifle": (1.15, .45, 1.15), "hrifle": (1.45, .1, 1.45), "lmg": (1.9, .3, 1.9), "sniper": (1.1, .1, 1.35)}   # magazine size, how much of it is polymer, bolt size


def mag_out(r, g):
    v = lambda a: 1 + a * r.uniform(-1, 1)
    if g == "revolver":                                                                         # latch, cylinder swings out, six cases fall
        x = [(0, clack(r, .6, .9, 1.2, .3, .1), .55), (.05, clack(r, 1.1, 1.0, .9, .7), .75), (.17, slide(r, .06, 1500, 8000, "out"), .28)]
        for k in range(6):
            x += [(.36 + .16 * r.random() + .02 * k, case_drop(r, 1.25), .30 * v(.4))]
        return seq(r, .95, x)
    if g == "shotgun":                                                                          # fingers take a shell from the carrier
        return seq(r, .35, [(0, slide(r, .07, 900, 5200, "out", 90), .5), (.03, clack(r, .5, .3, .8, .4, .08, .9), .5), (.10, clack(r, .45, .3, .8, .3, .08, .9), .35)], .12, .12)
    if g == "lmg":                                                                              # feed cover up, belt lifted, box unhooked
        x = [(0, clack(r, 1.2, 1.0, 1.0, .8), .7), (.06, slide(r, .10, 700, 4800, "out"), .35), (.18, clack(r, 2.0, 1.3, .8, 1.0, .3), .95)]
        for k in range(12):
            x.append((.34 + .035 * k * v(.3), clack(r, r.uniform(.35, .55), 1.2, 1.2, .2, .09), .20 * v(.4)))
        return seq(r, 1.15, x + [(.82, clack(r, 1.6, .5, .7, 1.2, .2, .7), .7)])
    if g == "crossbow":                                                                         # foot in the stirrup, both hands on the string, ratchet clicks
        x = [(0, clack(r, 1.1, .5, .7, 1.0, .15, .5), .55)]
        for k in range(9):
            x.append((.12 + .048 * k, clack(r, .55 + .03 * k, .7, 1.0, .5, .09, .2), .32 + .05 * k))
        n = N(.55); creak = S.svf(S.saw(120 + 90 * np.linspace(0, 1, n) + 14 * S.smooth_noise(n, r, 30)) * np.linspace(.1, 1, n) * (S.smooth_noise(n, r, 45) > 0), 900, 3, "bp"); return seq(r, .8, x + [(.08, S.norm(creak), .16)])
    if g == "blaster":                                                                          # latch, empty dart tray slides out, the charge sinks
        n = N(.5); w = S.tone(np.geomspace(1500, 240, n)) * S.fall(n, .5) * .5 + S.tone(np.geomspace(3000, 480, n)) * S.fall(n, .35) * .2; return seq(r, .75, [(0, clack(r, .8, .4, 1.0, .5, .12, .9), .8), (.03, w, .22), (.05, slide(r, .16, 500, 3600, "out", 60), .45), (.22, clack(r, 1.5, .2, .7, 1.2, .2, 1.0), .75)])
    s, pl, _ = SHAPE[g]; return seq(r, .55, [(0, clack(r, .55, .7, 1.2, .25, .08), .42), (.016, clack(r, .75 * s, .7, .9, .6, .14, pl), .85), (.024, slide(r, .10 * s, 1100, 6800, "out"), .30), (.13 * s, clack(r, .5, .5, .9, .4, .1, pl), .22)], .16, .10)


def case_drop(r, size=1.0):
    """An empty brass case bouncing on polished concrete."""
    n = N(.42); y = np.zeros(n); f0 = 3350 / size ** .8 * (1 + .05 * r.standard_normal()); t, g, gap = 0.0, 1.0, .085 * r.uniform(.8, 1.25)
    while t < .36 and g > .03:
        k = N(.12); f = np.array([1, 1.02, 2.31, 2.36, 3.9, 5.2]) * f0; x = S.modal(k, f, np.array([.09, .085, .06, .055, .035, .02]) * size, np.array([.6, .5, .8, .6, .5, .3]) * r.uniform(.4, 1, 6)); x[:N(.002)] += S.hp(S.white(N(.002), r), 5000, 1) * .25; S.add(y, x, t, g); t += gap; gap *= r.uniform(.55, .72); g *= r.uniform(.45, .62)
    return S.norm(y, 1)


def mag_in(r, g):
    v = lambda a: 1 + a * r.uniform(-1, 1)
    if g == "revolver":                                                                         # speed loader: rounds rattle into six chambers, knob turns
        return seq(r, .5, [(0, clack(r, .8, .8, 1.0, .5), .7), (.012, clack(r, .7, .8, 1.1, .4), .6), (.026, clack(r, .9, .7, .9, .8), .9), (.09, clack(r, .45, .6, 1.2, .2, .08), .40), (.20, slide(r, .05, 1800, 8000, "out"), .20)])
    if g == "shotgun":                                                                          # thumb pushes a shell past the gate
        return seq(r, .36, [(0, slide(r, .055, 800, 5500, "in", 90), .45), (.045, clack(r, .8, .5, .9, .7, .13, .55), .85), (.072, clack(r, .55, 1.0, 1.2, .3, .10), .75)], .14, .06)
    if g == "lmg":                                                                              # box hooks on, belt laid in, cover slammed and tapped
        x = [(0, clack(r, 1.7, .5, .8, 1.2, .2, .7), .85), (.05, clack(r, .8, 1.0, 1.0, .4, .1), .4)]
        for k in range(9):
            x.append((.16 + .030 * k * v(.3), clack(r, r.uniform(.35, .55), 1.2, 1.2, .2, .09), .20 * v(.4)))
        return seq(r, 1.1, x + [(.60, clack(r, 2.3, 1.2, .9, 1.3, .35), 1.0), (.615, clack(r, 1.2, 1.0, 1.1, .5), .5)])
    if g == "crossbow":                                                                         # the bolt slides onto the rail under the clip
        return seq(r, .42, [(0, slide(r, .09, 900, 5200, "in", 50), .40), (.085, clack(r, .6, .5, 1.0, .4, .1, .5), .7), (.12, clack(r, .4, .8, 1.2, .2, .07), .35)])
    if g == "blaster":                                                                          # tray home, latch, coils charge up
        n = N(.62); u = np.linspace(0, 1, n); f = 220 * (1 + 7.5 * u ** 1.7); w = (S.tone(f) * .5 + S.tone(f * 2.01) * .22 + S.tone(f * 3.02) * .12) * u ** .6 * (1 - u ** 24) * (1 + .25 * np.sin(S.TAU * 31 * T(n))); return seq(r, .95, [(0, slide(r, .06, 500, 3800, "in", 60), .4), (.05, clack(r, 1.5, .25, .8, 1.3, .2, 1.0), 1.0), (.085, clack(r, .6, .5, 1.1, .3, .1, .8), .5), (.12, S.hp(w, 180, 1), .26)])
    s, pl, _ = SHAPE[g]; return seq(r, .5, [(0, slide(r, .032, 1300, 7200, "in"), .32), (.024, clack(r, 1.05 * s, .75, .95, 1.1, .18, pl), 1.0), (.036, clack(r, .6, .9, 1.2, .3, .1), .45), (.050, S.contact(clack(r, 1.6 * s, .1, .4, 1.4, .1, .8), .8), .40)], .16, .06)


def bolt(r, g):
    v = lambda a: 1 + a * r.uniform(-1, 1)
    if g == "revolver":
        return seq(r, .42, [(0, slide(r, .035, 1200, 6000, "in"), .25), (.03, clack(r, 1.35, 1.0, .95, 1.1, .2), 1.0), (.045, clack(r, .5, .8, 1.2, .2, .08), .4), (.13, S.norm(sum(np.pad(clack(r, .4, .6, 1.2, .2, .05), (N(.012 * k), N(.07) - N(.012 * k) + N(.1)))[:N(.2)] for k in range(5))), .18)])
    if g == "shotgun":                                                                          # the pump: back, shell out, forward
        x = [(0, slide(r, .075, 600, 5500, "in", 60), .50), (.070, clack(r, 1.75, .8, .95, 1.2, .22, .25), .92), (.082, clack(r, .8, .9, 1.1, .4), .45), (.165, slide(r, .060, 700, 6000, "in", 60), .50), (.222, clack(r, 2.0, .9, 1.0, 1.35, .25, .15), 1.0), (.238, clack(r, .9, 1.0, 1.2, .5), .5)]
        return seq(r, .62, x + [(.33, shell_drop(r), .13)], .17, .05)
    if g == "sniper":                                                                           # handle up, back, forward, down
        return seq(r, .85, [(0, clack(r, 1.0, 1.0, 1.0, .7), .75), (.075, slide(r, .10, 1100, 7500, "in", 45), .38), (.175, clack(r, 1.5, 1.1, .95, 1.0, .25), .9), (.33, slide(r, .11, 1100, 7500, "in", 45), .38), (.44, clack(r, 1.3, .9, 1.0, .9, .2), .8), (.505, clack(r, 1.1, 1.0, 1.05, .9, .2), 1.0), (.40, case_drop(r, 1.6), .14)])
    if g == "crossbow":
        return seq(r, .4, [(0, clack(r, 1.0, .5, .9, .9, .15, .3), 1.0), (.02, spring(r, 420, .25, .12), .13), (.07, clack(r, .5, .7, 1.1, .3, .08), .4)])
    if g == "blaster":
        n = N(.28); u = np.linspace(0, 1, n); return seq(r, .5, [(0, clack(r, 1.2, .3, .9, .9, .2, .8), 1.0), (.03, clack(r, .6, .8, 1.2, .3), .4), (.05, S.tone(1650 + 900 * (u > .45)) * np.sin(np.pi * np.minimum(1, (u % .45) / .45)) ** .4 * (u < .9) * .6, .14)])
    _, _, b = SHAPE[g]; heavy = g in ("lmg", "hrifle"); a = seq(r, .75 if heavy else .55, [(0, slide(r, .055, 1000, 6500, "in"), .36), (.052, clack(r, .95 * b, 1.0, 1.0, .9, .2), .72), (.060, spring(r, 760 if heavy else 980, .25, .10), .045), ((.150 if heavy else .115) * v(.06), slide(r, .035, 1200, 7500, "in"), .30), ((.185 if heavy else .148), clack(r, 1.35 * b, 1.1, 1.05, 1.25, .25), 1.0), ((.195 if heavy else .156), clack(r, .6 * b, 1.1, 1.2, .3, .12), .45)]); return a


def shell_drop(r):
    n = N(.3); y = np.zeros(n); t, g, gap = 0.0, 1.0, .10
    while t < .26 and g > .05:
        S.add(y, S.hit(r, N(.08), [880, 1420, 2350, 3900], [.03, .025, .02, .012], [.8, .7, .6, .3], .3, .3), t, g); t += gap; gap *= .62; g *= .5
    return S.norm(y, 1)


# ------------------------------------------------------------------ the two special ones
def crossbow_fire(r, v):
    """No bang: the string slaps, the limbs shudder, the bolt leaves with a short hiss."""
    n = N(.5); t = T(n); slap = S.shaped(n, r, [(80, -8), (300, 0), (900, -2), (2600, -5), (9000, -16), (18000, -36)]) * S.fall(n, .055); thud = S.tone(68 + 95 * np.exp(-t / .016)) * S.fall(n, .13) * np.minimum(1, t / .0015); f = np.array([148, 311, 467, 742, 1090, 1580]) * (1 + .02 * r.standard_normal(6)); limb = S.modal(n, f, [.16, .13, .10, .07, .05, .035], [.8, 1, .7, .6, .45, .3], r.uniform(0, 6, 6)); buzz = S.modal(n, f[1] * np.arange(1, 9) * 1.004, .22 / np.arange(1, 9) ** .3, .30 / np.arange(1, 9) ** .8) * (1 + .5 * np.sin(S.TAU * 41 * t))
    fly = S.svf(S.white(n, r), 5200 * np.exp(-t / .07) + 900, 1.3, "bp") * S.swell(n, .010, .16); x = slap * .42 + thud * .95 + S.contact(limb, .6) * .32 + buzz * .10 + fly * .16; S.add(x, clack(r, 1.0, .4, 1.0, .7, .15, .4), .001, .40); y = S.conv(x, near_ir(r, 7, .05, .06, 7000))[:n]; y = S.match(S.hp(y, 40), [(50, -12), (80, -4), (125, -1), (200, -1), (315, -2), (500, -4), (800, -5), (1250, -7), (2000, -8), (3150, -9), (5000, -12), (8000, -17), (12500, -26)], 8); y = S.sat(y / np.abs(y).max(), 1.5); return S.fades(S.norm(y, .95), 0, .15)


def crossbow_far(r, v):
    x = crossbow_fire(r, v).mean(1); return S.norm(S.lp(x, 1500, 1), .9)


def blaster_fire(r, v):
    """The toy that isn't: capacitors dump into the coils (a falling electric chirp), compressed air coughs, a foam dart leaves, plastic flexes."""
    n = N(.72); t = T(n); k = 1 + .015 * r.standard_normal(); f = 95 + 2600 * np.exp(-t / .020) + 520 * np.exp(-t / .11); z = np.tanh(2.2 * S.tone(f * k)) * .55 + .35 * S.tone(f * 1.503 * k) * S.fall(n, .14); zap = S.svf(z, 900 + 9000 * np.exp(-t / .06), .9, "lp") * (S.fall(n, .26) + .10 * S.fall(n, .8) * (1 + .6 * S.square(np.full(n, 47.0) * k)))
    arc = S.hp(S.white(n, r), 3000, 1) * (S.smooth_noise(n, r, 900) > .55) * S.fall(n, .10); cough = S.svf(S.white(n, r), 380 + 1500 * np.exp(-t / .030), 1.1, "lp") * S.swell(n, .002, .13); thump = S.tone(52 + 120 * np.exp(-t / .030)) * S.fall(n, .30) * np.minimum(1, t / .001); ring = S.modal(n, np.array([613, 921, 1544, 2071]) * k, [.34, .28, .22, .16], [.6, .5, .5, .35]) * (1 + .35 * np.sin(S.TAU * 22 * t)); pop = S.blast(n, .7, .0003)
    x = pop * 1.0 + zap * .75 + arc * .16 + cough * .85 + thump * 1.0 + ring * .11; S.add(x, clack(r, 1.6, .15, .8, 1.2, .2, 1.0), .004, .45); y = S.conv(x, near_ir(r, 9, .07, .09, 8500))[:n]; y = S.match(S.hp(y, 34), [(40, -10), (63, -3), (100, -1), (160, -2), (250, -3), (400, -2.5), (630, -2.5), (1000, -3.5), (1600, -4), (2500, -5), (4000, -7), (6300, -10), (10000, -15), (16000, -24)], 8); y = S.sat(y / np.abs(y).max(), 2.3); y = S.compress(y, -12, 2.5, .002, .06); return S.fades(S.norm(y, .95), 0, .22)


def blaster_tail(r, v):
    d = blaster_fire(r, v).mean(1)[:N(.4)]; y = S.conv(d, S.hall(1.4, 2.4, seed=f"bl{v}"))[:N(2.1)]; y = S.hp(y, 70); n = len(y); y = S.mul(y, np.minimum(1, T(n) / .02) * np.cos(np.pi / 2 * np.clip((T(n) - 1.0) / 1.1, 0, 1)) ** 2); return S.norm(S.lp(y, 4200, 1), .9)


def blaster_far(r, v):
    return S.norm(S.lp(blaster_tail(r, v).mean(1)[:N(1.2)] + np.pad(S.lp(blaster_fire(r, v).mean(1), 1400, 1), (0, N(1.2)))[:N(1.2)] * .5, 2200, 1), .9)


def crossbow_tail(r, v):
    d = crossbow_fire(r, v).mean(1)[:N(.3)]; y = S.conv(d, S.hall(1.4, 1.6, seed="xb"))[:N(1.0)]; n = len(y); return S.norm(S.lp(S.mul(S.hp(y, 90), np.minimum(1, T(n) / .02) * np.cos(np.pi / 2 * np.clip((T(n) - .4) / .6, 0, 1)) ** 2), 3500, 1), .9)


# ------------------------------------------------------------------ registry
AUTO = {"mpistol", "smg", "rifle", "hrifle", "lmg", "pistol"}
for g, p in GUNS.items():
    k = 5 if g in AUTO else 4; pr = 190
    register(f"{g}_fire", lambda r, v, g=g: shot(r, g), "guns", variants=k, punch=p["punch"], pitch=.012, vary_db=.4, prio=pr)
    register(f"{g}_fire_sup", lambda r, v, g=g: shot(r, g, True), "guns", variants=4 if g in AUTO else 3, punch=p["sup"], pitch=.015, vary_db=.5, prio=170)
    register(f"{g}_tail", lambda r, v, g=g: tail(r, g), "guns", variants=2, punch=p["punch"] + p["tail"][0], pitch=.02, vary_db=.5, prio=120, half=True)
    register(f"{g}_far", lambda r, v, g=g: far(r, g), "guns", variants=3, punch=p["punch"] - 1.0, pitch=.03, vary_db=.8, prio=150, half=True)
register("crossbow_fire", crossbow_fire, "guns", variants=3, punch=-19.0, pitch=.02, vary_db=.4, prio=180)
register("crossbow_fire_sup", crossbow_fire, "guns", variants=1, punch=-19.0, pitch=.02, prio=180)
register("crossbow_tail", crossbow_tail, "guns", punch=-39.0, prio=90, half=True)
register("crossbow_far", crossbow_far, "guns", punch=-21.0, prio=110, half=True)
register("blaster_fire", blaster_fire, "guns", variants=4, punch=-10.8, pitch=.015, vary_db=.3, prio=190)
register("blaster_fire_sup", blaster_fire, "guns", variants=1, punch=-10.8, pitch=.015, prio=190)
register("blaster_tail", blaster_tail, "guns", variants=2, punch=-25.0, prio=120, half=True)
register("blaster_far", blaster_far, "guns", variants=2, punch=-12.0, prio=150, half=True)
for g in list(GUNS) + ["crossbow", "blaster"]:
    heavy = g in ("lmg", "shotgun", "sniper", "hrifle"); register(f"{g}_dry", lambda r, v, g=g: dry_fire(r, g), "guns", variants=2, punch=-31, pitch=.03, pcm=True, prio=150)
    register(f"{g}_mag_out", lambda r, v, g=g: mag_out(r, g), "guns", variants=2, punch=-27.5 if not heavy else -26, pitch=.03, vary_db=.5, prio=150)
    register(f"{g}_mag_in", lambda r, v, g=g: mag_in(r, g), "guns", variants=2 if g != "shotgun" else 4, punch=-25.0 if not heavy else -24, pitch=.03, vary_db=.5, prio=150)
    register(f"{g}_bolt", lambda r, v, g=g: bolt(r, g), "guns", variants=3 if g in ("shotgun", "sniper") else 2, punch=-24.0 if not heavy else -22.5, pitch=.025, vary_db=.5, prio=150)


# the gunship's belt gun, heard from below: heavier and slower to fade than anything you can carry. Not one of the eleven, so it is registered by hand.
GUNS["gunship"] = dict(ms=1.05, jet=(1.0, .20, 950), bodies=[(84, 1.0, .20), (190, .95, .18), (430, .95, .14), (1150, .75, .09)], thump=(135, 44, .034, .14, 1.0), crack=(.75, .055), cycle=[(.020, 2.4, .22, 1.2), (.058, 2.7, .24, 1.2)], drive=3.4, len=.50, tail=(-12, 1.1), punch=-9.5, sup=-24, near=(16, .090, .16, 6500), far=(230, 1700),
                       color=[(31, -14), (50, -3), (80, 0), (125, 0), (200, -1), (315, -1), (500, -2), (800, -3), (1250, -4), (2000, -6), (3150, -8), (5000, -12), (8000, -17), (12500, -25)])
FIRST = dict(GUNS)                                          # for sup_color(): what is added later (guns_more.py) does not change the ones that are finished
register("gunship_fire", lambda r, v: shot(r, "gunship").mean(1), "guns", variants=5, punch=-10.5, pitch=.02, vary_db=.5, prio=175)

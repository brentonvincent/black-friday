"""Attack dog clips -> data/anim/dog.bfa.   python3 art/creatures/dog_anim.py        (needs data/anim/dog.bfs)
Contact sheets: add  --sheet <folder>  and run with a Python that has PIL.

Every clip plays at 60 keys per second with the root at the origin. Footfalls follow real dogs:
  walk   four beats, left hind - left fore - right hind - right fore, low stalking carriage
  trot   diagonal pairs with a short float between beats
  run    rotary gallop with both floats: stretched out after the hind feet push, gathered after the fore feet push"""
import sys
import numpy as np
from anim_lib import *
import dog_rig as R, dog_pose as P
from dog_pose import leg, solve, A_FORE0, A_HIND0, FORE0, HIND0

FPS = 60
GF, GH = R.J["fingers"][2], R.J["toe"][2]                     # pad joint heights on the floor


def loop_n(T): return int(round(T * FPS))


def foot(ph, td, duty, v, T, y_td, sweep_keys, gz, x_st, x_sw, a_st, d_sw, a_none=False):
    """Paw path of one leg. ph = clip phase. Stance: glued to the moving floor. Swing: keys (s, y - y_td, z, lean).
    a_st = [(u, lean)] through stance u 0..1. Returns a leg dict."""
    u = (ph - td) % 1.0
    if u < duty:
        k = u / duty; y = y_td - v * T * u; a = float(key(a_st, k)); up = max(0.0, a - a_st[0][1])
        return leg((x_st, y, gz + float(key([(0, 0), (.78, 0), (1, .016)], k))), a, d=0.0) | dict(load=float(np.sin(np.pi * min(k * 1.05, 1)) ** .8))
    s = (u - duty) / (1 - duty); L = -v * T * duty; e = v * T * (1 - duty)                                  # ground speed per unit s
    ks = [(0.0, L, gz + .016, a_st[-1][1])] + sweep_keys + [(1.0, 0.0, gz, a_st[0][1])]
    xs = np.array([k[0] for k in ks]); Y = np.array([k[1:] for k in ks], float); m = np.gradient(Y, xs, axis=0)
    dd = np.diff(Y, axis=0) / np.diff(xs)[:, None]; h = np.diff(xs)[:, None]; m[1:-1] = (dd[:-1] * h[1:] + dd[1:] * h[:-1]) / (h[1:] + h[:-1])
    m[0] = (-e * .75, 1.2 * abs(dd[0, 1]) if len(ks) > 2 else 0, dd[0, 2]); m[-1] = (-e * .55, dd[-1, 1] * .9, dd[-1, 2] * .6)   # leaves and meets the floor at floor speed
    i = min(int(np.searchsorted(xs, s, side="right")) - 1, len(xs) - 2); H = xs[i + 1] - xs[i]; w = (s - xs[i]) / H
    q = (2 * w**3 - 3 * w**2 + 1) * Y[i] + (w**3 - 2 * w**2 + w) * H * m[i] + (-2 * w**3 + 3 * w**2) * Y[i + 1] + (w**3 - w**2) * H * m[i + 1]
    x = x_st + (x_sw - x_st) * np.sin(np.pi * s); d = d_sw * float(key([(0, 0), (.16, 1), (.55, .9), (.85, -.15), (1, 0)], s))
    return leg((x, y_td + q[0], max(q[1], gz)), q[2], d)


def mirror_phase(f, n): return [f(i / n) for i in range(n + 1)]


def gallop():
    T, stride = .35, 2.87; v = stride / T; n = loop_n(T); du = .215
    td = {"hl": .00, "hr": .085, "fr": .420, "fl": .545}                              # rotary order
    hind = [(.12, -.650, .100, 66), (.30, -.590, .195, 88), (.50, -.350, .195, 62), (.70, -.085, .140, 10), (.88, .040, .080, -24)]
    fore = [(.10, -.690, .115, 78), (.28, -.660, .215, 112), (.48, -.440, .240, 104), (.65, -.185, .225, 46), (.82, .010, .150, -8), (.93, .045, .085, -24)]
    def f(ph):
        c = lambda k: float(cyc(k, ph)); lag = lambda k, d: float(cyc(k, ph - d))
        arch = [(.0, 33), (.15, 6), (.30, -15), (.38, -20), (.45, -17), (.56, -4), (.70, 15), (.80, 28), (.91, 38)]
        z = [(.0, -.045), (.14, -.066), (.30, -.044), (.37, -.036), (.48, -.050), (.61, -.068), (.77, -.042), (.88, -.026)]
        pit = [(.0, 0), (.15, 3), (.30, 3.2), (.42, .5), (.55, -3), (.68, -5), (.80, -5), (.90, -2.8)]
        p = dict(arch=c(arch), z=c(z), pitch=c(pit), y=c([(.05, -.012), (.35, .012), (.6, .008), (.85, -.008)]), yaw=c([(.05, 1.8), (.5, -1.8)]), roll=c([(.05, -2), (.5, 2)]), bend=c([(.1, 2.5), (.55, -2.5)]))
        nk = c([(.0, -34), (.2, -29), (.38, -31), (.6, -39), (.8, -37)]); hd = c([(.0, 1), (.2, 3), (.4, 0), (.62, -4), (.82, -1)])
        p |= dict(n1=nk, n2=nk + 2, head=hd, jaw=c([(.1, 15), (.35, 22), (.6, 13), (.85, 19)]), lip=.75, tongue=.8, tongue_a=c([(.1, 3), (.45, 0), (.8, 2.5)]), ear=(62 + c([(.2, 5), (.7, -5)]), 60 + c([(.25, 5), (.75, -5)])), ear_out=6, breath=c([(.1, .2), (.4, 1), (.8, -.3)]), belly=c([(.1, -.014), (.4, .012), (.75, .006)]))
        tb = [(.0, 46), (.2, 38), (.45, 42), (.7, 56), (.88, 54)]; p["tail"] = (c(tb), 8 + lag([(.1, 6), (.6, -6)], .06), 6 + lag([(.1, 9), (.6, -9)], .14), 5 + lag([(.1, 11), (.6, -11)], .22), 3 + lag([(.1, 12), (.6, -12)], .30)); p["tail_y"] = tuple(lag([(.0, 4), (.5, -4)], .08 * i) for i in range(5))
        for s, sx in (("l", -1), ("r", 1)):
            p["h" + s] = foot(ph, td["h" + s], du, v, T, .024 + (.02 if s == "r" else 0), hind, GH, sx * .086, sx * .112, [(0, -26), (.45, -5), (.75, 14), (1, 48)], 42)
            p["f" + s] = foot(ph, td["f" + s], du, v, T, .515 + (.02 if s == "l" else 0), fore, GF, sx * .044, sx * .048, [(0, -28), (.45, -19), (.78, 6), (1, 46)], 46)
        return p
    return dict(name="run", loop=True, stride=stride, par=mirror_phase(f, n))


def trot():
    T, stride = 28 / 60, 1.31; v = stride / T; n = loop_n(T); du = .43; td = {"fl": .0, "hr": .0, "fr": .5, "hl": .5}
    hind = [(.14, -.60, .078, 52), (.38, -.42, .118, 50), (.62, -.18, .100, 16), (.84, .045, .062, -14)]
    fore = [(.12, -.585, .082, 58), (.34, -.445, .155, 96), (.58, -.17, .158, 60), (.80, .040, .088, -4)]
    def f(ph):
        c = lambda k: float(cyc(k, ph)); two = lambda a, o: float(a * np.cos(4 * np.pi * (ph - o))); one = lambda a, o: float(a * np.cos(2 * np.pi * (ph - o)))
        p = dict(arch=4 + two(2.0, .02), z=-.026 - two(.011, .215), pitch=1.0 + two(.8, .10), yaw=one(1.8, .22), roll=one(1.6, .22), bend=one(4.2, .47), twist=one(2.6, .2), y=0)
        nk = -20 + two(1.6, .26); p |= dict(n1=nk, n2=nk + 3, head=-2 + two(1.0, .30), hyaw=one(-1.5, .25), jaw=9 + two(2.5, .1), lip=.35, tongue=.6, tongue_a=1 + two(1, .15), ear=(16 + two(4, .3), 14 + two(4, .34)), breath=two(1, .0), belly=two(.007, .28))
        p["tail"] = (20 + two(3, .3), 10 + two(4, .36), 8 + two(4, .42), 8 + two(4, .48), 6 + two(4, .54)); p["tail_y"] = tuple(one(4 + i, .1 + .05 * i) for i in range(5))
        for s, sx in (("l", -1), ("r", 1)):
            p["h" + s] = foot(ph, td["h" + s], du, v, T, .010, hind, GH, sx * .090, sx * .112, [(0, -28), (.5, -5), (.8, 12), (1, 42)], 30)
            p["f" + s] = foot(ph, td["f" + s], du, v, T, .462, fore, GF, sx * .042, sx * .018, [(0, -26), (.5, -18), (.8, 1), (1, 34)], 38)
        return p
    return dict(name="trot", loop=True, stride=stride, par=mirror_phase(f, n))


def walk():
    T, stride = .80, .88; v = stride / T; n = loop_n(T); du = .615; td = {"hl": .0, "fl": .22, "hr": .5, "fr": .72}
    hind = [(.16, -.56, .062, 44), (.42, -.33, .080, 30), (.68, -.08, .070, 2), (.87, .030, .050, -14)]
    fore = [(.14, -.57, .068, 52), (.36, -.42, .125, 82), (.60, -.15, .120, 46), (.82, .030, .072, -8)]
    def f(ph):
        two = lambda a, o: float(a * np.cos(4 * np.pi * (ph - o))); one = lambda a, o: float(a * np.cos(2 * np.pi * (ph - o)))
        p = dict(arch=5 + two(1.2, .1), z=-.030 + two(.007, .06), pitch=-1.2 + two(1.0, .30), yaw=one(2.2, .02), roll=one(2.6, .30), bend=one(-5.5, .05), twist=one(-3.2, .1), x=one(.008, .30))
        nk = -36 + two(2.2, .02); p |= dict(n1=nk, n2=nk + 4, head=-4 + two(1.4, .06), hyaw=one(2.5, .1), hroll=one(1.5, .2), jaw=5 + two(1.0, .1), lip=.55, tongue=0, ear=(6, 6), breath=two(1, .0), belly=two(.004, .2))
        p["tail"] = (10 + two(2, .1), 6 + two(3, .16), 4, 6, 8); p["tail_y"] = tuple(one(5 + 1.5 * i, .30 + .06 * i) for i in range(5))
        for s, sx in (("l", -1), ("r", 1)):
            p["h" + s] = foot(ph, td["h" + s], du, v, T, .005, hind, GH, sx * .088, sx * .108, [(0, -22), (.5, -7), (.8, 8), (1, 38)], 24)
            p["f" + s] = foot(ph, td["f" + s], du, v, T, .440, fore, GF, sx * .046, sx * .030, [(0, -24), (.5, -16), (.8, 2), (1, 36)], 32)
        return p
    return dict(name="walk", loop=True, stride=stride, par=mirror_phase(f, n))


# ------------------------------------------------------------------ one-shots and standing clips
def once(T, f): n = loop_n(T); return [f(i / FPS) for i in range(n + 1)]
def k_(t, *ks): return float(key(list(ks), t))                 # shorthand: value at time t through (time, value) keys
STANCE = {"fl": (.004, .030), "fr": (.000, -.012), "hl": (.004, -.050), "hr": (.000, .022)}      # a relaxed, slightly uneven stand: (outward, forward) offsets


def feet(t=0, lift=None, spread=0.0):
    """Planted paws. lift = {leg: (dx, dy, dz, lean or None, curl)} offsets for legs that move."""
    out = {}
    for k in ("fl", "fr", "hl", "hr"):
        s = k[1]; b = (FORE0 if k[0] == "f" else HIND0)[s].copy(); sx = P.SX[s]; o, y = STANCE[k]; b += (sx * (o + spread), y, 0); l = (lift or {}).get(k)
        if l: b += (sx * l[0], l[1], l[2]); out[k] = leg(b, l[3] if len(l) > 3 else None, l[4] if len(l) > 4 else 0) | dict(load=0 if l[2] > .02 else .5)
        else: out[k] = leg(b, None, 0) | dict(load=.5)
    return out


IDLE0 = dict(z=-.016, y=0, pitch=-1.0, arch=3, n1=-12, n2=-9, head=-3, jaw=3.5, lip=.35, ear=(4, 4), tail=(6, 3, 2, 2, 2))
def base(**kw): return IDLE0 | kw


def idle():
    D = 4.0
    def f(ph):
        t = ph * D; w = lambda n, o=0.0: float(np.sin(2 * np.pi * (n * ph + o))); br = w(3); yaw = float(cyc([(.0, 0), (.10, 1), (.20, 13), (.38, 14), (.50, -9), (.72, -11), (.90, -1)], ph)); fl = lambda c: float(bump(c, .012, ph) * 26)
        dip = float(cyc([(0, 0), (.3, -3), (.45, 1), (.7, -4), (.88, 0)], ph)); snarl = .35 + .35 * float(cyc([(0, 0), (.12, .1), (.2, 1), (.4, .85), (.52, .1), (.62, 1), (.76, .7), (.88, 0)], ph)) + .05 * w(23) * (ph > .18) * (ph < .8)
        return base(z=-.016 + .0022 * br, x=.0075 * w(1, .1), y=.004 * w(1, .35), roll=.9 * w(1, .12), yaw=.6 * w(1, .3), pitch=-1.0 + .35 * w(3, .1), bend=yaw * .12, breath=.9 * br, belly=.004 * w(3, .5), n1=-12 + dip * .8 + .5 * br, n2=-9 + dip + .4 * br, head=-3 + dip * .6, hyaw=yaw, hroll=yaw * -.22,
                    jaw=3.5 + 2.5 * snarl + .8 * w(3, .2), lip=snarl, tongue=.05, ear=(4 + fl(.31) + fl(.335) - yaw * .5, 4 + fl(.66) + yaw * .5), tail=(6 + 1.5 * w(1, .2), 3 + 2 * w(1, .28), 2 + 2 * w(1, .34), 2, 2), tail_y=tuple(3.2 * w(2, .06 * i) for i in range(5))) | feet()
    return dict(name="idle", loop=True, stride=0, par=mirror_phase(f, loop_n(D)))


def bark():
    D = 1.2
    def f(ph):
        t = ph * D; hit = lambda c: float(np.exp(-max(0, t - c) / .07) * smooth(c - .055, c, t)); b = max(hit(.20), hit(.62)); pre = float(bump(.10, .05, t) + bump(.52, .05, t)); w = lambda n, o=0.0: float(np.sin(2 * np.pi * (n * ph + o)))
        hop = .018 * max(float(bump(.21, .045, t)), float(bump(.63, .045, t))); L = {k: (0, .012 * b, hop * (1.0 if k == "fl" else .8)) for k in ("fl", "fr")} if hop > .002 else None
        return base(z=-.022 - .012 * pre + .010 * b, y=-.022 * pre + .030 * b, pitch=-1.5 - 1.5 * pre + 3.0 * b, arch=4 + 4 * pre - 7 * b, n1=-14 + 7 * pre - 6 * b, n2=-10 + 8 * pre - 3 * b, head=-1 - 4 * pre + 9 * b, jaw=6 + 27 * b + 3 * pre, lip=.8, tongue=.15 * b, breath=-1.2 * b + .7 * pre, belly=.010 * b, ear=(14 + 10 * b, 14 + 10 * b), hyaw=2 * w(1), tail=(24 - 6 * b, 9, 4, 0, -4), tail_y=tuple(4 * w(2, .05 * i) for i in range(5))) | feet(lift=L, spread=.004)
    return dict(name="bark", loop=True, stride=0, par=mirror_phase(f, loop_n(D)))


def howl():
    D = 3.2
    def f(t):
        up = float(smooth(.45, 1.05, t) * (1 - smooth(2.45, 3.1, t))); dn = float(bump(.36, .16, t)); v = np.sin(2 * np.pi * 5.2 * t) * up; q = float(smooth(1.0, 2.4, t)) * up
        return base(z=-.016 - .006 * dn + .004 * up, pitch=-1 + 3.2 * up - 1.5 * dn, arch=3 - 5 * up, y=-.012 * up, n1=-12 + 25 * up - 8 * dn, n2=-9 + 36 * up - 9 * dn, head=-3 + 60 * up - 7 * dn + .8 * v, jaw=3.5 + 13 * up + 1.2 * v * up, lip=.35 * (1 - up), breath=1.3 * dn + (1.0 - 2.4 * q) * up, belly=.010 * q, ear=(4 + 38 * up, 4 + 38 * up), tail=(6 - 8 * up, 3, 2, 2, 2)) | feet()
    return dict(name="howl", loop=False, stride=0, par=once(D, f))


def bite():
    """Lunge, clamp (jaws meet at 0.25 s), shake the head side to side, tear loose."""
    D = 1.0
    def f(t):
        lo = k_(t, (0, 0), (.08, -.055), (.21, .165), (.30, .150), (.50, .100), (.72, .070), (.86, .030), (1.0, 0)); sh = float(smooth(.27, .33, t) * (1 - smooth(.70, .80, t))); w = 2 * np.pi * 5.4 * (t - .30); a = np.sin(w) * sh; b = np.sin(w - .9) * sh
        step = k_(t, (0, 0), (.10, 0), (.21, .125), (.76, .125), (.90, 0), (1.0, 0)); up = float(bump(.155, .035, t) * .060 + bump(.83, .035, t) * .045); L = {k: (.018 * sh, step + (.01 if k == "fl" else -.01), up, None, 18 if up > .02 else 0) for k in ("fl", "fr")}
        return dict(y=lo, x=.018 * b, z=k_(t, (0, -.016), (.08, -.055), (.21, -.020), (.32, -.045), (.70, -.050), (1.0, -.016)), pitch=k_(t, (0, -1), (.08, 3), (.21, 5), (.32, -4), (.70, -5), (1, -1)), arch=k_(t, (0, 3), (.08, 15), (.21, -8), (.32, 4), (.70, 10), (1, 3)), bend=-9 * b, roll=3 * b, yaw=2.5 * a, twist=-5 * b,
                    n1=k_(t, (0, -12), (.08, 4), (.21, -24), (.32, -22), (.7, -26), (1, -12)), n2=k_(t, (0, -9), (.08, 9), (.21, -19), (.32, -20), (.7, -24), (1, -9)), head=k_(t, (0, -3), (.08, 12), (.17, 14), (.24, -2), (.32, -8), (.7, -10), (1, -3)), hyaw=25 * a, hroll=-22 * b,
                    jaw=k_(t, (0, 3.5), (.08, 24), (.17, 44), (.197, 40), (.25, 9), (.34, 7), (.70, 8), (.77, 20), (.88, 8), (1, 3.5)), lip=k_(t, (0, .35), (.1, 1), (.8, 1), (1, .35)), tongue=0, ear=(k_(t, (0, 4), (.12, 58), (.8, 55), (1, 4)),) * 2, ear_out=5, tail=(k_(t, (0, 6), (.2, 34), (.7, 24), (1, 6)), 6, 4, 3, 2), tail_y=tuple(9 * a * (.5 + .2 * i) for i in range(5)), breath=.5 * b) | feet(lift=L)
    return dict(name="bite", loop=False, stride=0, par=once(D, f))


def windup():
    """Plants its feet and coils; ends in the first pose of `leap`."""
    D = .30
    def f(t): return leap_pose(0.0) | {} if t >= D - 1e-6 else mixp(base() | feet(), leap_pose(0.0), float(smooth(.02, .30, t)))
    return dict(name="leap_windup", loop=False, stride=0, par=once(D, f))


def mixp(a, b, w):
    """Blend of two parameter sets."""
    out = {}
    for k in set(a) | set(b):
        x, y = a.get(k), b.get(k)
        if k in ("fl", "fr", "hl", "hr"):
            fr = k[0] == "f"; ax = x["a"] if x["a"] is not None else (A_FORE0 if fr else A_HIND0); ay = y["a"] if y["a"] is not None else (A_FORE0 if fr else A_HIND0); out[k] = leg(x["paw"] * (1 - w) + y["paw"] * w, ax * (1 - w) + ay * w, x["d"] * (1 - w) + y["d"] * w) | dict(load=x.get("load", 0) * (1 - w) + y.get("load", 0) * w)
        elif isinstance(x, tuple) or isinstance(y, tuple): n = len(x or y); x = x or (0,) * n; y = y or (0,) * n; out[k] = tuple(p * (1 - w) + q * w for p, q in zip(x, y))
        else: out[k] = (x or 0) * (1 - w) + (y or 0) * w
    return out


def leap_pose(t):
    """Running leap. Hind feet drive until 0.11 s, jaws snap shut at 0.42 s, fore feet land at 0.49 s, hind feet at 0.58 s."""
    p = dict(z=k_(t, (0, -.102), (.05, -.074), (.11, .004), (.20, .070), (.32, .070), (.44, .020), (.52, -.060), (.60, -.078), (.75, -.035)), y=k_(t, (0, -.02), (.11, .03), (.3, .02), (.5, .0), (.75, 0)), pitch=k_(t, (0, -5), (.05, 6), (.11, 20), (.18, 24), (.30, 12), (.42, -5), (.50, -11), (.60, -4), (.75, -1)),
             arch=k_(t, (0, 36), (.05, 16), (.11, -13), (.18, -19), (.30, -12), (.42, 6), (.52, 22), (.62, 24), (.75, 6)), n1=k_(t, (0, -26), (.11, -16), (.22, -22), (.36, -38), (.42, -36), (.52, -20), (.75, -14)), n2=k_(t, (0, -24), (.11, -12), (.22, -22), (.36, -40), (.42, -38), (.52, -18), (.75, -11)), head=k_(t, (0, 0), (.11, 12), (.22, 14), (.36, 10), (.42, -8), (.52, -4), (.75, -3)),
             hroll=k_(t, (0, 0), (.2, 0), (.38, 9), (.5, 4), (.75, 0)), jaw=k_(t, (0, 14), (.11, 22), (.20, 40), (.36, 48), (.42, 6), (.50, 8), (.75, 6)), lip=k_(t, (0, .8), (.15, 1), (.5, 1), (.75, .6)), tongue=k_(t, (0, .2), (.25, .3), (.42, 0), (.75, 0)), tongue_a=6.0, ear=(k_(t, (0, 58), (.4, 64), (.75, 20)),) * 2, ear_out=6.0, breath=k_(t, (0, 0), (.3, 1), (.75, 0)), belly=k_(t, (0, -.01), (.2, .012), (.55, -.012), (.75, 0)),
             tail=(k_(t, (0, 40), (.15, 62), (.35, 48), (.55, 30), (.75, 12)), k_(t, (0, 14), (.2, 2), (.4, 16), (.75, 5)), k_(t, (0, 8), (.25, -6), (.45, 14), (.75, 4)), k_(t, (0, 6), (.3, -8), (.5, 12), (.75, 3)), 4.0))
    for s, sx in (("l", -1), ("r", 1)):
        o = .012 if s == "l" else 0; h = [(0, .085, GH, -30), (.05, -.17, GH, -2), (.09, -.42, GH + .006, 28), (.11, -.545, GH + .035, 52), (.17, -.655, .185, 72), (.26, -.645, .26, 82), (.36, -.49, .265, 74), (.45, -.235, .20, 40), (.53, .00, .10, -8), (.585, .04, GH, -26), (.68, -.18, GH, -12), (.75, HIND0[s][1] + STANCE["h" + s][1], GH, A_HIND0)]
        g = [(0, .02, .20, 100), (.05, .17, .26, 84), (.11, .43, .33, 42), (.18, .555, .335, 16), (.30, .590, .300, 8), (.40, .575, .175, 0), (.46, .530, .085, -16), (.49, .490, GF, -28), (.58, .32, GF, -20), (.68, .235, GF + .02, 10), (.75, FORE0[s][1] + STANCE["f" + s][1], GF, A_FORE0)]
        for q, ks, x0, x1, rest in (("h", h, .070, .092, HIND0), ("f", g, .060, .098, FORE0)):
            v = key([(a + (o if 0 < a < .74 else 0), b, c, d) for a, b, c, d in ks], t); air = float(smooth(.11, .16, t) * (1 - smooth(.42, .49, t))) if q == "f" else float(smooth(.11, .15, t) * (1 - smooth(.50, .58, t))); w = k_(t, (0, x0), (.25, x1), (.5, x1 * .9), (.75, abs(rest[s][0])))
            p[q + s] = leg((sx * w, v[0], max(v[1], GF if q == "f" else GH)), float(v[2]), (22 if q == "f" else 38) * air * (1 if q == "h" else float(1 - 1.6 * smooth(.2, .38, t))))
    return p


def leap(): return dict(name="leap", loop=False, stride=0, par=once(.75, leap_pose))


def hit():
    """Hard flinch to its left with a yelp; the right fore leg gives way for a moment."""
    D = .50
    def f(t):
        h = k_(t, (0, 0), (.055, 1), (.12, .85), (.24, .35), (.38, .08), (D, 0)); r = k_(t, (0, 0), (.10, .5), (.17, 1), (.27, .5), (.40, .1), (D, 0)); up = k_(t, (0, 0), (.06, .045), (.13, .0), (.20, .0), (.28, .030), (.36, 0), (D, 0)); st = k_(t, (0, 0), (.06, .04), (.13, .075), (.22, .075), (.34, 0), (D, 0))
        L = {"fr": (-.6 * st, -.02 * h, up, None, 24 if up > .015 else 0), "fl": (.9 * st, .01, up * .4), "hl": (.5 * st, 0, up * .5)}
        return dict(x=-.055 * h, z=-.016 - .060 * r, y=-.020 * h, roll=-11 * h, yaw=7 * h, bend=20 * h, twist=-9 * h, pitch=-1 - 4 * r, arch=3 + 15 * h, n1=-12 + 9 * h - 8 * r, n2=-9 + 14 * h - 8 * r, head=-3 + 16 * h - 6 * r, hyaw=34 * h, hroll=-20 * h, jaw=3.5 + 27 * h, lip=.35 + .5 * h, tongue=.2 * h, ear=(4 + 52 * h, 4 + 52 * h), ear_out=8 * h, tail=(6 - 26 * h, 3 - 12 * h, 2, 2, 2), tail_y=tuple(-14 * h for _ in range(5)), breath=-1.4 * h) | feet(lift=L)
    return dict(name="hit", loop=False, stride=0, par=once(D, f))


def death():
    """Shot through the chest: fore legs fold, the hips follow, it rolls onto its right side and goes slack. Holds the last key."""
    D = 1.7
    def f(t):
        z = k_(t, (0, -.016), (.08, -.030), (.20, -.115), (.34, -.225), (.50, -.345), (.62, -.410), (.70, -.401), (.80, -.414), (D, -.416)); roll = k_(t, (0, 0), (.10, 3), (.22, 7), (.36, 24), (.50, 58), (.63, 92), (.71, 87), (.82, 90), (D, 90))
        pit = k_(t, (0, -1), (.07, 4), (.20, -13), (.34, -15), (.50, -7), (.64, 0), (D, 0)); y = k_(t, (0, 0), (.08, -.015), (.34, .045), (.62, .075), (.9, .085), (D, .085)); x = k_(t, (0, 0), (.30, .020), (.62, .13), (.8, .145), (D, .145)); shock = k_(t, (0, 0), (.05, 1), (.14, .6), (.3, 0), (D, 0)); twitch = .5 * float(bump(1.12, .035, t) + .6 * bump(1.24, .03, t))
        g = float(smooth(.30, .62, t)); gh = float(smooth(.24, .56, t)); hd = float(smooth(.42, .72, t)); flop = float(np.exp(-max(0, t - .64) / .09) * np.sin(max(0, t - .64) * 34)) * (t > .64)
        buck = k_(t, (0, 0), (.10, .0), (.22, .05), (.36, .06), (D, .06)); L = {"fl": (.02, .03 * g, 0), "fr": (.0, .02 * g, 0), "hl": (.0, 0, 0), "hr": (0, .0, 0)}
        lz = lambda s: -21 + 7 * flop if s == "l" else 2                                            # the upper legs sink toward the floor
        limp = {}
        for s in "lr":
            fx = 0 if s == "l" else 9; limp |= {f"scapula_{s}": (g, (4 + fx * .5, 0, lz(s) * .35)), f"upperarm_{s}": (g, (12 + fx + 10 * flop, 0, lz(s) * .65)), f"forearm_{s}": (g, (26 - fx + 14 * flop + 8 * twitch, 0, 0)), f"hand_{s}": (g, (-46 - 10 * twitch, 0, 0)), f"fingers_{s}": (g, (-34 - 14 * twitch, 0, 0)),
                              f"thigh_{s}": (gh, (4 - fx * 1.6 + 7 * flop, 0, lz(s))), f"calf_{s}": (gh, (-14 + fx - 8 * flop, 0, 0)), f"foot_{s}": (gh, (16 - fx, 0, 0)), f"toe_{s}": (gh, (-32 - 16 * twitch, 0, 0))}
        limp |= {"neck": (hd, (-16, 0, -7 - 3 * flop)), "neck_02": (hd, (-12, 0, -9 - 5 * flop)), "head": (hd, (4, 0, -6 - 6 * flop))} | {f"tail_0{i+1}": (hd, ((-14, -8, -2, 4, 4)[i], 0, (-9, -6, 0, 0, 2)[i] - 5 * flop)) for i in range(5)}
        return dict(x=x, y=y, z=z, roll=roll, pitch=pit, arch=k_(t, (0, 3), (.08, 16), (.3, 10), (.62, 8), (D, 7)), bend=k_(t, (0, 0), (.1, 8), (.4, -6), (.7, 3), (D, 2)), twist=k_(t, (0, 0), (.25, 8), (.45, 12), (.68, -3), (.85, 0), (D, 0)), n1=k_(t, (0, -12), (.06, 8), (.25, -28), (.5, -36), (D, -36)), n2=k_(t, (0, -9), (.06, 14), (.25, -32), (.5, -40), (D, -40)), head=k_(t, (0, -3), (.06, 18), (.25, -20), (.5, -12), (D, -12)), hyaw=12 * shock, hroll=k_(t, (0, 0), (.3, 10), (.5, 40), (D, 60)),
                    jaw=k_(t, (0, 4), (.05, 30), (.3, 16), (.66, 22), (.74, 12), (D, 13)), lip=k_(t, (0, .4), (.05, 1), (.5, .3), (D, .1)), tongue=k_(t, (0, 0), (.5, .1), (.9, 1.1), (D, 1.3)), tongue_b=k_(t, (0, 0), (.95, 0), (1.3, -3), (D, -3)), ear=(4 + 40 * shock + 20 * hd, 4 + 40 * shock + 10 * hd), breath=k_(t, (0, 0), (.6, -.8), (.95, .5), (1.35, -1.1), (D, -1.1)), tail=(6 - 20 * shock, 3, 2, 2, 2), limp=limp, floor=float(smooth(.16, .32, t))) | feet(lift=L)
    return dict(name="death", loop=False, stride=0, par=once(D, f))


CLIPS = [idle, walk, trot, gallop, bark, howl, windup, leap, bite, hit, death]


def bake(c):
    """Numbers -> world matrices; also measures foot slip against the moving floor and how far any paw target was out of reach."""
    fr, miss = [], 0.0
    for p in c["par"]:
        info = {}; fr.append(solve(p, info)); miss = max(miss, max(info["miss"].values()))
    if c.get("loop"): fr[-1] = fr[0]
    c["frames"] = fr; slip = 0.0
    if c.get("stride"):
        T = (len(fr) - 1) / FPS; v = c["stride"] / T
        for b, gz in [(f"fingers_{s}", GF) for s in "lr"] + [(f"toe_{s}", GH) for s in "lr"]:
            pt = np.array([f[b][:3, 3] for f in fr]); on = (pt[:-1, 2] < gz + .004) & (pt[1:, 2] < gz + .004); d = np.abs(np.diff(pt[:, 1]) + v / FPS); slip = max(slip, d[on].max() if on.any() else 0)
    print(f"  {c['name']:7s} {len(fr)} keys, worst reach miss {miss*1000:.1f} mm, worst slip per key {slip*1000:.1f} mm"); return c


if __name__ == "__main__":
    clips = [bake(f()) for f in CLIPS]
    if "--sheet" in sys.argv:
        d = sys.argv[sys.argv.index("--sheet") + 1]
        for c in clips:
            fr = c["frames"]; n = len(fr) - 1; k = 10; idx = [int(round(i * n / k)) for i in range(k)] if c.get("loop") else [int(round(i * n / (k - 1))) for i in range(k)]
            sheet(f"{d}/{c['name']}.png", [(c["name"], [fr[i] for i in idx])], P.PARTS, dots=P.DOTS, scale=250, cell=(330, 240))
    if "--dry" not in sys.argv: write_bfa("dog", R, clips, FPS)

"""Robot dog clips -> data/anim/robodog.bfa.   python3 art/creatures/robodog_anim.py   (needs data/anim/robodog.bfs); add --sheet <folder> for stick figures.

Motion style: a machine that was built to be exact. The hull stays level, feet travel on squared paths and settle with a tiny overshoot, joints start and stop
hard, sensors move in steps. Feet are solved with IK against the moving floor, cylinders and rods always point at each other's pins."""
import sys
import numpy as np
from anim_lib import *
import robodog_rig as R

FPS = 60
REST, RL, LEN, PAR = R.REST, R.REST_LOCAL, R.LEN, R.PARENT
SX = {"l": -1.0, "r": 1.0}
F0 = {f"f{s}": R._mir(R.J["foot_f"], s) for s in "lr"} | {f"r{s}": R._mir(R.J["foot_r"], s) for s in "lr"}
GZ = R.J["foot_f"][2]
A0 = np.arctan2(R.J["meta_r"][1] - R.J["foot_r"][1], R.J["meta_r"][2] - R.J["foot_r"][2]) / DEG
TOE0 = np.arctan2(R.J["foot_f_end"][2] - GZ, R.J["foot_f_end"][1] - R.J["foot_f"][1]) / DEG


def T(R3=None, t=(0, 0, 0)):
    m = np.eye(4)
    if R3 is not None: m[:3, :3] = R3
    m[:3, 3] = t; return m


def solve(p, info=None):
    g = lambda k, d=0.0: p.get(k, d); W = {"root": np.eye(4)}
    fk = lambda n, R3=None, t=(0, 0, 0): W.__setitem__(n, W[PAR[n]] @ RL[n] @ T(R3, t))
    piv = np.array([0, -.04, .60]); W["body"] = T(None, piv + np.array([g("x"), g("y"), g("z")])) @ T(rot(g("pitch"), g("roll"), g("yaw"))) @ T(None, -piv) @ REST["body"]
    fk("rear", rot(g("wpitch"), g("wroll"), g("wyaw"))); fk("neck", rot(g("npitch"), 0, g("nyaw")), (0, g("nout"), 0)); fk("head", rot(g("hpitch"), g("hroll"), g("hyaw")))
    fk("gun_yaw", rot(0, 0, g("gyaw"))); fk("gun_pitch", rot(g("gpitch"), 0, 0), (0, g("gback"), 0)); ax, ay = g("ant_x"), g("ant_y"); fk("antenna_01", rot(ax * .45, 0, ay * .45)); fk("antenna_02", rot(ax, 0, ay))
    for k in ("fl", "fr", "rl", "rr"):
        q = p[k]; s = k[1]; hind = k[0] == "r"; tgt = np.asarray(q["at"], float); base = W["rear" if hind else "body"] @ RL[f"hip_{k}"]; inv = np.linalg.inv(base); f = (inv @ np.array([*tgt, 1.0]))[:3]
        f0 = (np.linalg.inv(REST[f"hip_{k}"]) @ np.array([*F0[k], 1.0]))[:3]; r = np.hypot(f[0], f[2]); psi = np.arctan2(f[0], -f[2]); gam = (psi - np.arcsin(np.clip(f0[0] / r, -1, 1))) / DEG + q.get("spread", 0) * SX[s]
        if "hip" in q: gam = gam * (1 - q.get("hw", 1.0)) + q["hip"] * SX[s] * q.get("hw", 1.0)                      # fixed abduction for poses close to the floor, where the foot no longer tells it
        fk(f"hip_{k}", ry(-gam)); hip = W[f"hip_{k}"]; Rh = hip[:3, :3]; top = (hip @ RL[f"thigh_{k}"])[:3, 3]; X = Rh[:, 0]
        if not hind:
            mid, end = two_bone(top, tgt, LEN[f"thigh_{k}"], LEN[f"shank_{k}"], Rh @ np.asarray(q.get("pole", (0, -1.0, 0)), float), soft=.988); W[f"thigh_{k}"] = frame(top, mid, X); W[f"shank_{k}"] = frame(mid, end, X)
        else:
            def limb(a): hk = tgt + LEN[f"meta_{k}"] * (Rh @ np.array([0, np.sin(a * DEG), np.cos(a * DEG)])); return hk, *two_bone(top, hk, LEN[f"thigh_{k}"], LEN[f"shank_{k}"], Rh @ np.asarray(q.get("pole", (0, 1.0, 0)), float), soft=.988)
            a, wa = q.get("a"), q.get("aw", 1.0)
            if a is None or wa < 1:
                fixed = a; a = A0
                for _ in range(20): _, kn, _ = limb(a); L = Rh.T @ (kn - top); a = a * .6 + .4 * np.clip(A0 - (np.arctan2(L[1], -L[2]) / DEG - _fem0) * .85, -75, 70)
                a += q.get("da", 0); a = a if fixed is None else a * (1 - wa) + fixed * wa
            hk, mid, hk2 = limb(a); end = tgt + hk2 - hk; W[f"thigh_{k}"] = frame(top, mid, X); W[f"shank_{k}"] = frame(mid, hk2, X); W[f"meta_{k}"] = frame(hk2, end, X)
        if info is not None: info.setdefault("miss", {})[k] = float(np.linalg.norm(end - tgt))
        td = (TOE0 + q.get("toe", 0)) * DEG; yw = rz(q.get("yaw", 0)); W[f"foot_{k}"] = frame(end, end + yw @ np.array([0, np.cos(td), np.sin(td)]), yw @ np.array([1.0, 0, 0]))
    for c, r in R.CYLS:
        a = (W[PAR[c]] @ RL[c])[:3, 3]; b = (W[PAR[r]] @ RL[r])[:3, 3]; X = W[PAR[c]][:3, 0]; W[c] = frame(a, b, X); W[r] = frame(b, a, X)
    return W


_fem0 = np.arctan2(R.J["shank_r"][1] - R.J["thigh_r"][1], R.J["thigh_r"][2] - R.J["shank_r"][2]) / DEG
STAND = {k: dict(at=F0[k]) for k in F0}


def step(ph, td, duty, v, T_, y_td, lift, x, square=.55):
    """Squared foot path: quick lift, fast carry, short hover, straight set-down."""
    u = (ph - td) % 1.0
    if u < duty: return dict(at=(x, y_td - v * T_ * u, GZ), toe=0)
    s = (u - duty) / (1 - duty); L = -v * T_ * duty; e = v * T_ * (1 - duty)
    y = float(_carry(s, L, e)); z = lift * float(key([(0, 0), (.20, .82), (.42, 1), (.70, .86), (.90, .22), (1, 0)], s)); toe = float(key([(0, 0), (.15, -24), (.45, -12), (.8, 9), (1, 0)], s))
    return dict(at=(x, y_td + y, GZ + z), toe=toe)


def _carry(s, L, e):
    ks = np.array([0, .12, .80, 1.0]); Y = np.array([L, L - .035, .045, 0.0]); m = np.array([-e * .6, (Y[2] - Y[1]) / .68 * .55, (Y[2] - Y[1]) / .68 * .45, -e * .45]); i = min(int(np.searchsorted(ks, s, side="right")) - 1, 2); H = ks[i + 1] - ks[i]; w = (s - ks[i]) / H
    return (2 * w**3 - 3 * w**2 + 1) * Y[i] + (w**3 - 2 * w**2 + w) * H * m[i] + (-2 * w**3 + 3 * w**2) * Y[i + 1] + (w**3 - w**2) * H * m[i + 1]


def servo(t, stops, ramp=.16):
    """Step-and-hold sensor motion: [(time, value)], moves take `ramp` seconds with a small overshoot."""
    v = stops[0][1]
    for (t0, a), (t1, b) in zip(stops[:-1], stops[1:]):
        r = min(ramp, t1 - t0)
        if t >= t1: v = b
        elif t > t1 - r: u = (t - t1 + r) / r; v = a + (b - a) * float(u * u * (3 - 2 * u) * (1 + .10 * np.sin(np.pi * u)))
    return v


def loop(T_, f): n = int(round(T_ * FPS)); return [f(i / n) for i in range(n + 1)]
def once(T_, f): n = int(round(T_ * FPS)); return [f(i / FPS) for i in range(n + 1)]


def idle():
    D = 4.0
    def f(ph):
        t = ph * D; w = lambda n, o=0.0: float(np.sin(2 * np.pi * (n * ph + o)))
        yaw = servo(t, [(0, 0), (.70, 24), (1.55, 24), (1.85, 9), (2.55, -26), (3.35, -26), (3.85, 0)]); pit = servo(t, [(0, 0), (.9, -5), (1.9, 3), (2.75, -6), (3.6, 0)], .12)
        return dict(z=-.004 + .0022 * w(2) + .0006 * w(31), pitch=.25 * w(1, .2), roll=.22 * w(2, .1), wyaw=.8 * w(1, .3), nyaw=yaw * .42, hyaw=yaw * .58, npitch=pit * .3, hpitch=pit * .7, gyaw=yaw * .30, gpitch=.6 * w(1, .1), ant_x=1.6 * w(3) + 1.0 * w(5, .2), ant_y=1.5 * w(2, .3), **STAND)
    return dict(name="idle", loop=True, stride=0, par=loop(D, f))


def walk():
    T_, st, du = .60, 1.08, .53; v = st / T_; td = {"fl": 0, "rr": .02, "fr": .5, "rl": .52}
    def f(ph):
        two = lambda a, o: float(a * np.cos(4 * np.pi * (ph - o))); one = lambda a, o: float(a * np.cos(2 * np.pi * (ph - o)))
        p = dict(z=-.040 + two(.0045, .02), pitch=two(.5, .1) - .6, roll=one(1.1, .25), yaw=one(.7, .2), wyaw=one(-2.4, .02), wroll=one(1.2, .25), npitch=two(-.5, .1) - 2, hpitch=two(-.3, .16) + 2, hyaw=one(-.7, .2), gpitch=two(-.6, .14), gyaw=one(-.5, .2), ant_x=two(5, .20), ant_y=one(4, .3))
        for k in td: hind = k[0] == "r"; p[k] = step(ph, td[k], du, v, T_, (F0[k][1] + (.280 if not hind else .272)), .092 if not hind else .082, F0[k][0] * (1.09 if hind else .80))
        return p
    return dict(name="walk", loop=True, stride=st, par=loop(T_, f))


def run():
    T_, st, du = 22 / 60, 1.98, .29; v = st / T_; td = {"fl": 0, "rr": .015, "fr": .5, "rl": .515}
    def f(ph):
        two = lambda a, o: float(a * np.cos(4 * np.pi * (ph - o))); one = lambda a, o: float(a * np.cos(2 * np.pi * (ph - o)))
        p = dict(z=-.056 - two(.013, .15), pitch=-2.6 + two(1.1, .05), roll=one(1.5, .15), yaw=one(1.0, .1), wyaw=one(-3.6, .0), wroll=one(1.6, .15), wpitch=two(1.8, .12), npitch=-6 + two(-.8, .1), hpitch=8 + two(-.5, .16), hyaw=one(-1, .1), gpitch=1.6 + two(-1.1, .12), gyaw=one(-.8, .1), ant_x=-16 + two(9, .16), ant_y=one(7, .2), nout=-.012)
        for k in td: hind = k[0] == "r"; p[k] = step(ph, td[k], du, v, T_, (F0[k][1] + (.310 if not hind else .285)), .165 if not hind else .150, F0[k][0] * (1.09 if hind else .78))
        return p
    return dict(name="run", loop=True, stride=st, par=loop(T_, f))


# ------------------------------------------------------------------ poses for the one-shots
def mixp(a, b, w):
    """Blend of two parameter sets, legs included."""
    out = {}
    for k in set(a) | set(b):
        x, y = a.get(k), b.get(k)
        if k in F0:
            q = dict(at=np.asarray(x["at"], float) * (1 - w) + np.asarray(y["at"], float) * w); d = (0, -1.0, 0) if k[0] == "f" else (0, 1.0, 0); q["pole"] = np.asarray(x.get("pole", d), float) * (1 - w) + np.asarray(y.get("pole", d), float) * w
            for n in ("toe", "yaw", "spread", "da"): q[n] = x.get(n, 0) * (1 - w) + y.get(n, 0) * w
            hx, hy = (x.get("hw", 1.0) if "hip" in x else 0.0) * (1 - w), (y.get("hw", 1.0) if "hip" in y else 0.0) * w
            if hx + hy > 1e-6: q["hip"] = (x.get("hip", 0) * hx + y.get("hip", 0) * hy) / (hx + hy); q["hw"] = hx + hy
            wx, wy = (x.get("aw", 1.0) if x.get("a") is not None else 0.0) * (1 - w), (y.get("aw", 1.0) if y.get("a") is not None else 0.0) * w
            if wx + wy > 1e-6: q["a"] = ((x.get("a") or 0) * wx + (y.get("a") or 0) * wy) / (wx + wy); q["aw"] = wx + wy
            out[k] = q
        else: out[k] = (x or 0) * (1 - w) + (y or 0) * w
    return out


def seq(t, keys, ease=smooth):
    """keys: [(time, pose)] with eased moves in between."""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, a), (t1, b) in zip(keys[:-1], keys[1:]):
        if t <= t1: return mixp(a, b, float(ease(t0, t1, t)))
    return keys[-1][1]


def at(k, dx=0, dy=0, dz=0): return F0[k] + np.array([SX[k[1]] * dx, dy, dz])
def k_(t, *ks): return float(key(list(ks), t))
def ring_(t, t0, a, f=9.0, d=7.0): return a * np.exp(-d * (t - t0)) * np.sin(2 * np.pi * f * (t - t0)) if t > t0 else 0.0      # a struck, ringing part


DOWN = dict(z=-.533, y=0, pitch=.5, roll=2.6, wyaw=5.5, wpitch=-1.0, npitch=-9, hpitch=-13, hroll=7, hyaw=-13, nyaw=-9, gyaw=-24, gpitch=-19, ant_x=3, ant_y=-4,
            fl=dict(at=at("fl", .172, .012), yaw=10), fr=dict(at=at("fr", .205, -.030), yaw=-16), rl=dict(at=at("rl", .100, .205), a=-87), rr=dict(at=at("rr", .128, .180), a=-84, yaw=-10))      # belly on the floor, every hip turned out: knees keep the side they bend to when it stands


def fire():
    """Additive: the cradle kicks back on its slide, the hull takes the rest. First and last key are zero, so shots can follow each other quickly."""
    D = .20; n = int(round(D * FPS)); fr = []
    for i in range(n + 1):
        t = i / FPS; k = k_(t, (0, 0), (.017, 1), (.05, .62), (.10, .12), (.14, -.10), (.20, 0)); s = k_(t, (0, 0), (.03, 1), (.09, .35), (.15, -.12), (.20, 0)); w = k_(t, (0, 0), (.04, 1), (.09, -.6), (.14, .3), (.20, 0)); z = np.zeros(3)
        fr.append({"gun_pitch": (rot(1.7 * k, 0, 0), np.array([0, -.017 * k, 0])), "gun_yaw": (rot(0, 0, .35 * w), z), "body": (rot(.55 * s, 0, 0), np.array([0, -.0045 * s, -.0015 * s])), "rear": (rot(-.5 * s, 0, 0), z), "neck": (rot(-.6 * s, 0, 0), z), "head": (rot(-.3 * s, 0, 0), z), "antenna_01": (rot(1.2 * w, 0, 0), z), "antenna_02": (rot(4.0 * w, .8 * w, 0), z)})
    return dict(name="fire", loop=False, stride=0, additive=True, frames=fr)


def hit():
    """Struck from the front right: hull recoils and rolls, one fore foot is re-planted, servos over-correct and settle."""
    D = .45
    def f(t):
        h = k_(t, (0, 0), (.035, 1), (.09, .75), (.17, .18), (.24, -.16), (.33, .05), (D, 0)); g = k_(t, (0, 0), (.05, 1), (.12, .5), (.2, -.25), (.3, .08), (D, 0)); up = k_(t, (0, 0), (.05, .0), (.11, .055), (.17, .0), (D, 0)); st = k_(t, (0, 0), (.05, 0), (.17, 1), (.24, 1), (.36, .0), (D, 0)); up2 = k_(t, (0, 0), (.24, 0), (.30, .040), (.36, 0), (D, 0))
        P = {k: dict(at=F0[k]) for k in F0}; P["fl"] = dict(at=at("fl", .055 * st, -.045 * st, up + up2), toe=-14 * (up + up2) / .05)
        return dict(x=-.022 * h, y=-.036 * h, z=-.004 - .024 * h, pitch=4.6 * h, roll=-6.5 * h, yaw=4 * h, wyaw=-5 * h, wpitch=-3 * h, npitch=9 * g, hpitch=11 * g, hyaw=15 * g, hroll=-12 * g, nout=-.014 * h, gyaw=-6 * g, gpitch=5 * g, ant_x=-16 * h + ring_(t, .04, 14), ant_y=ring_(t, .04, 11, 7)) | P
    return dict(name="hit", loop=False, stride=0, par=once(D, f))


def shutdown():
    """Power fails: a shudder, the hips let go, the hull drops on its belly, bounces once, the head follows. The last key is the `boot` start."""
    D = 1.5; stand = dict(z=-.004) | {k: dict(at=F0[k]) for k in F0}
    lean = dict(z=-.090, y=-.030, pitch=5, roll=-3, wyaw=-4, wpitch=-6, npitch=10, hpitch=8, hyaw=12, gpitch=7, gyaw=6, ant_x=10) | {k: dict(at=F0[k]) for k in F0}
    half = dict(z=-.300, y=-.020, pitch=9, roll=4, wyaw=5, wpitch=-3, npitch=-2, hpitch=-4, hyaw=-6, hroll=5, gpitch=-4, gyaw=-10, ant_x=-12, fl=dict(at=at("fl", .034, .010)), fr=dict(at=at("fr", .058, -.008)), rl=dict(at=at("rl", .026, .088), a=-50), rr=dict(at=at("rr", .044, .080), a=-48))
    def f(t):
        fall = lambda a, b, x: float(np.clip((x - a) / (b - a), 0, 1) ** 1.8); p = seq(t, [(0, stand), (.07, stand), (.30, lean)]) if t < .30 else mixp(lean, half, fall(.30, .54, t)) if t < .54 else mixp(half, DOWN, min(1.0, (t - .54) / .13)); p = dict(p)
        s = .9 * np.sin(2 * np.pi * 17 * t) * float(bump(.13, .07, t)); p["pitch"] = p.get("pitch", 0) + s; p["hyaw"] = p.get("hyaw", 0) + 3 * s
        b = float(np.exp(-(t - .67) * 13) * np.abs(np.sin((t - .67) * 23))) if t > .67 else 0; p["z"] += .026 * b; p["pitch"] += 2.2 * b
        lag = k_(t, (.54, 0), (.74, 17), (.86, 0), (.93, 5), (1.0, 0), (D, 0)) if t > .54 else 0; p["npitch"] = p.get("npitch", 0) + lag * .5; p["hpitch"] = p.get("hpitch", 0) + lag * .7; gl = k_(t, (.54, 0), (.70, 16), (.88, -5), (1.02, 2), (1.2, 0), (D, 0)) if t > .54 else 0; p["gpitch"] = p.get("gpitch", 0) + gl
        p["ant_x"] = p.get("ant_x", 0) + ring_(t, .67, 26, 4.2, 3.6); p["ant_y"] = p.get("ant_y", 0) + ring_(t, .67, 14, 3.6, 3.6)
        if t >= D - 1e-6: return dict(DOWN)
        e = float(smooth(1.25, D, t)); return mixp(p, DOWN, e) if e > 0 else p
    return dict(name="shutdown", loop=False, stride=0, par=once(D, f))


def boot():
    """Self test on the floor (head, cradle, each leg), then up in two hard pushes, a scan to both sides, ready. Ends on the first `idle` key."""
    D = 2.6; end = idle()["par"][0]
    tuck = DOWN | dict(z=-.520, roll=0, wyaw=0, wpitch=0, npitch=0, hpitch=2, hroll=0, hyaw=0, nyaw=0, gyaw=0, gpitch=0, ant_x=0, ant_y=0, pitch=0, fl=dict(at=at("fl", .150, 0)), fr=dict(at=at("fr", .150, 0)), rl=dict(at=at("rl", .088, .200), a=-86), rr=dict(at=at("rr", .088, .200), a=-86))
    front = dict(z=-.225, y=.012, pitch=14, wpitch=-6, npitch=-6, hpitch=-9, fl=dict(at=at("fl", .018, .006)), fr=dict(at=at("fr", .018, .006)), rl=dict(at=at("rl", .036, .118), a=-56), rr=dict(at=at("rr", .036, .112), a=-56))
    tall = dict(end) | dict(z=.012, pitch=-1.5, y=.004); hold = dict(end) | dict(z=-.010)
    def f(t):
        if t >= D - 1e-6: return end
        p = dict(seq(t, [(0, DOWN), (.62, DOWN), (.95, tuck), (1.10, tuck), (1.36, front), (1.44, front), (1.66, tall), (1.80, hold), (1.95, end), (D, end)])); blink = lambda c, w, a: a * float(bump(c, w, t)); live = float(smooth(.10, .16, t) * (1 - smooth(.62, .8, t)))
        p["hroll"] = p.get("hroll", 0) + blink(.16, .05, -5) + blink(.30, .05, 4); p["hpitch"] = p.get("hpitch", 0) + servo(t, [(0, 0), (.40, 15), (.52, 15), (.66, 8), (.9, 0)], .11) + ring_(t, 1.44, 3.5, 7, 9) + ring_(t, 1.66, -3, 8, 9); p["gyaw"] = p.get("gyaw", 0) + blink(.44, .05, 10); p["gpitch"] = p.get("gpitch", 0) + blink(.50, .05, 9)
        for i, k in enumerate(("fr", "rl", "fl", "rr")): q = dict(p[k]); b = blink(.20 + .10 * i, .045, 1); q["at"] = q["at"] + np.array([0, .010, .014]) * b * (k[0] == "f"); q["spread"] = q.get("spread", 0) + 5 * b * live; p[k] = q
        p["z"] += .0012 * np.sin(2 * np.pi * 29 * t) * live + ring_(t, 1.44, .004, 9, 12) + ring_(t, 1.66, -.006, 8, 9); yaw = servo(t, [(0, 0), (1.80, 0), (2.02, 32), (2.12, 32), (2.32, -20), (2.38, -20), (2.54, 0)], .16)
        p["nyaw"] = p.get("nyaw", 0) + yaw * .42; p["hyaw"] = p.get("hyaw", 0) + yaw * .58; p["gyaw"] += yaw * .35; p["ant_x"] = p.get("ant_x", 0) + ring_(t, 1.36, -10, 5, 5) + ring_(t, 1.66, 12, 5, 5); return p
    return dict(name="boot", loop=False, stride=0, par=once(D, f))


def sit():
    """Rests on its haunches next to the player, keeps scanning."""
    D = 4.0
    def f(ph):
        t = ph * D; w = lambda n, o=0.0: float(np.sin(2 * np.pi * (n * ph + o))); yaw = servo(t, [(0, 0), (.6, -28), (1.5, -28), (1.8, -8), (2.4, 30), (3.3, 30), (3.8, 0)]); pit = servo(t, [(0, 0), (.8, 5), (1.6, -3), (2.6, 6), (3.7, 0)], .12)
        return dict(z=-.196 + .0018 * w(2), y=-.030, pitch=35 + .3 * w(2, .1), wpitch=9, wyaw=.8 * w(1, .3), npitch=-14 + pit * .3, hpitch=-24 + pit * .7, nyaw=yaw * .42, hyaw=yaw * .58, gyaw=yaw * .4, gpitch=-34 + .5 * w(1, .1), ant_x=-20 + 1.5 * w(3), ant_y=1.5 * w(2, .3),
                    fl=dict(at=at("fl", 0, -.040, 0)), fr=dict(at=at("fr", 0, -.028, 0)), rl=dict(at=at("rl", .050, .222), a=-33), rr=dict(at=at("rr", .058, .212), a=-33))
    return dict(name="sit", loop=True, stride=0, par=loop(D, f))


CLIPS = [idle, walk, run, fire, hit, shutdown, boot, sit]


def bake(c):
    if c.get("frames"): print(f"  {c['name']:9s} {len(c['frames'])} keys, additive"); return c
    fr, miss = [], 0.0
    for p in c["par"]: info = {}; fr.append(solve(p, info)); miss = max(miss, max(info["miss"].values()))
    if c.get("loop"): fr[-1] = fr[0]
    c["frames"] = fr; slip = 0.0
    if c.get("stride"):
        v = c["stride"] / ((len(fr) - 1) / FPS)
        for k in F0: pt = np.array([f[f"foot_{k}"][:3, 3] for f in fr]); on = (pt[:-1, 2] < GZ + .002) & (pt[1:, 2] < GZ + .002); d = np.abs(np.diff(pt[:, 1]) + v / FPS); slip = max(slip, d[on].max() if on.any() else 0)
    print(f"  {c['name']:9s} {len(fr)} keys, worst reach miss {miss*1000:.1f} mm, worst slip per key {slip*1000:.1f} mm"); return c


PARTS = [("body", .11, .10, .6, .30), ("rear", .09, .10, .6, -.24), ("neck", .05, .045, .6, .09), ("head", .05, .045, .75, .16), ("gun_yaw", .05, .04, .5, .08), ("gun_pitch", .03, .02, .45, .42), ("antenna_01", .004, .004, .4, .16), ("antenna_02", .004, .002, .4, .17)]
for _s, _g in (("l", .28), ("r", .85)):
    PARTS += [(f"thigh_f{_s}", .055, .04, _g, LEN["thigh_fl"]), (f"shank_f{_s}", .036, .022, _g, LEN["shank_fl"]), (f"foot_f{_s}", .024, .016, _g, .06), (f"thigh_r{_s}", .058, .042, _g, LEN["thigh_rl"]), (f"shank_r{_s}", .036, .026, _g, LEN["shank_rl"]), (f"meta_r{_s}", .024, .02, _g, LEN["meta_rl"]), (f"foot_r{_s}", .024, .016, _g, .06)]
    PARTS += [(f"cyl_{t}{_s}", .014, .014, min(1, _g + .12), .09) for t in ("f", "r", "2r")] + [(f"rod_{t}{_s}", .006, .006, min(1, _g + .2), .14) for t in ("f", "r", "2r")]
DOTS = [(f"foot_{k}", (0, 0, 0)) for k in F0]

if __name__ == "__main__":
    clips = [bake(f()) for f in CLIPS]
    if "--sheet" in sys.argv:
        d = sys.argv[sys.argv.index("--sheet") + 1]
        for c in clips:
            fr = c["frames"]; n = len(fr) - 1; k = 10; idx = [int(round(i * n / k)) for i in range(k)] if c.get("loop") else [int(round(i * n / (k - 1))) for i in range(k)]
            if not c.get("additive"): sheet(f"{d}/robo_{c['name']}.png", [(c["name"], [fr[i] for i in idx])], PARTS, dots=DOTS, scale=230, cell=(300, 250))
    if "--dry" not in sys.argv: write_bfa("robodog", R, clips, FPS)

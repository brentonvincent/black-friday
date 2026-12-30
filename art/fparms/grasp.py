"""Black Friday - the list of everything a hand takes hold of in first person, solved on the real meshes. Writes data/viewmodel/grasps.json and pictures of every hold.
Run: ~/gen3d/.venv/bin/python -B art/fparms/grasp.py [part of a name ...]      (only those are solved again, the rest of the file stays)
A hold is written in the axes of the thing it belongs to (metres; gun = origin of the gun mesh, a part = its own origin), so the game can put the same hand on the magazine while it moves."""
import os, sys, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rig as R, bfread as BR, solve as S, bfwrite as BW, look, hand as H
OUT = os.environ.get("BF_GRASPS") or os.path.join(BR.DATA, "viewmodel", "grasps.json"); PIC = os.path.normpath(os.path.join(HERE, "..", "out", "preview", "fparms", "holds")); X4 = np.diag([-1.0, 1, 1, 1])
PARTS = ["bolt", "mag", "slide", "cylinder", "hammer", "pump", "box", "cover", "belt", "scope8", "coil", "crane", "bolt_ammo", "shell", "limb_l", "limb_r", "string", "dart", "rocket", "barrels", "lever", "shell_a", "shell_b"]


def gun_parts(g, skip=()):
    m = BR.mesh(g); out = [(g, np.eye(4))]
    for p in PARTS:
        if p not in skip and BR.exists(f"{g}_{p}") and p in m["sock"]: out.append((f"{g}_{p}", m["sock"][p]))
    return out
def tri(parts, hide=()):
    out = []
    for n, x in parts:
        m = BR.mesh(n); F = m["F"]
        if hide: F = np.concatenate([F[a:a + c] for s, a, c in m["sub"] if not any(h in s for h in hide)])
        out.append((m["P"] @ x[:3, :3].T + x[:3, 3], F))
    return out
def within(meshes, lo, hi): return [(np.clip(P, lo + 3, hi - 3), F) for P, F in meshes]          # blocks that reach out of the measured space would be open there, and hollow for the solver
def sock(g, n): return BR.mesh(g)["sock"][n]
def rot(deg): c, k = np.cos(np.radians(deg)), np.sin(np.radians(deg)); return np.array([[c, 0, k], [0, 1, 0], [-k, 0, c]])          # about the upright axis
def trigger_point(g, up=.42):
    """Middle of the front face of the trigger."""
    m = BR.mesh(g + "_trigger"); P = m["P"] + sock(g, "trigger")[:3, 3]; lo, hi = P[:, 1].min(), P[:, 1].max(); y = lo + (hi - lo) * up; far = np.abs(P[:, 1] - y); s = far < max(4, np.partition(far, 8)[8]); return np.array([0, y, P[s, 2].min()])

POWER = dict(thumb=(6, 12, 6, 18, 22), index=(0, 48, 58, 32), middle=(0, 52, 66, 36), ring=(0, 54, 66, 36), pinky=(0, 54, 62, 34))
WIDE = dict(thumb=(2, 2, 6, 10, 14), index=(-3, 30, 46, 25), middle=(-1, 34, 48, 26), ring=(1, 38, 48, 26), pinky=(4, 40, 46, 25))
PINCH = dict(thumb=(10, 16, 14, 16, 24), index=(0, 46, 44, 26), middle=(0, 50, 48, 28), ring=(0, 56, 60, 34), pinky=(0, 60, 64, 36))
HOOK = dict(thumb=(0, 10, 0, 20, 20), index=(0, 26, 78, 48), middle=(0, 28, 80, 48), ring=(0, 32, 82, 48), pinky=(0, 36, 82, 48))
FLAT = dict(thumb=(-4, -4, 0, 6, 8), index=(-2, 8, 12, 7), middle=(0, 8, 13, 7), ring=(2, 9, 14, 8), pinky=(6, 10, 15, 8))
FIST = dict(thumb=(16, 22, 16, 34, 40), index=(0, 74, 92, 54), middle=(0, 78, 94, 54), ring=(0, 80, 94, 54), pinky=(0, 80, 92, 54))
ALLP = {f"{f}{i}": w for f in R.FINGERS for i, w in ((1, .5), (2, .8), (3, 1.0))}
PALM = {"palm": .5, "web": .8, "ball": .4, "heel": .3}


class Holds:
    def __init__(self): self.hand = S.Hand(); self.data = json.load(open(OUT)) if os.path.exists(OUT) else {}; self.data.setdefault("grasps", {}); self.only = sys.argv[1:]; os.makedirs(PIC, exist_ok=True); self.pics = []
    def wanted(self, name): return not self.only or any(o in name for o in self.only)
    def get(self, name):
        """4x4 (mm, right hand of the mirrored or real world as solved) and angles."""
        g = self.data["grasps"][name]; T = np.eye(4); T[:3, :3] = BR.quat_mat(g["r"]); T[:3, 3] = np.array(g["p"]) * 1e3; return T, np.array(g["q"]), g["side"]
    def posed(self, name):
        """The glove of a solved hold as triangles in the axes of its thing."""
        T, q, side = self.get(name); T = X4 @ T @ X4 if side == "l" else T; P = self.hand.mesh(q, T); Q = self.hand.Q; F = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); return (P * [-1, 1, 1], F[:, ::-1]) if side == "l" else (P, F)
    def put(self, name, side, T, q, info):
        if side == "l": T = X4 @ T @ X4
        self.data["grasps"][name] = dict(side=side, p=[round(float(v) * 1e-3, 5) for v in T[:3, 3]], r=[round(float(v), 5) for v in BW.quat(T[:3, :3])], q=[round(float(v), 1) for v in q], gap=info["deepest"])
    def hold(self, name, side, contact, collide, at, palm, dir, q0, touch, hold=(4, -31, -68), size=95, targets=(), show=None, view=None, **kw):
        """Everything in the real axes of the thing; the left hand is mirrored here."""
        if not self.wanted(name): return
        q0 = R.pack(q0) if isinstance(q0, dict) else q0; flip = np.array([-1.0, 1, 1]) if side == "l" else np.ones(3); at, palm, dir = [np.array(v, float) * flip for v in (at, palm, dir)]; f = lambda ms: [(P * flip, F) for P, F in ms]; T0 = S.wrist_at(at, palm, dir, hold)
        lo, hi = at - size * 1.25, at + size * 1.25; con = S.Field(f(contact), lo, hi); col = S.Field(f(contact) + within(f(collide), lo, hi), lo, hi) if collide else con
        T, q, info = S.solve(self.hand, con, col, T0, q0, touch, [(b, p, np.array(w) * flip, k) for b, p, w, k in targets], verbose=name, **kw); self.put(name, side, T, q, info); self.picture(name, show or (contact + collide), view)
        json.dump(self.data, open(OUT + ".new", "w"), separators=(",", ":")); os.replace(OUT + ".new", OUT)
    def finger(self, name, base, contact, collide, q_index, touch, targets=(), free=range(5, 9), **kw):
        """Same hand as `base`, only some fingers are placed anew."""
        if not self.wanted(name): return
        T, q, side = self.get(base); T = X4 @ T @ X4 if side == "l" else T; flip = np.array([-1.0, 1, 1]) if side == "l" else np.ones(3); f = lambda ms: [(P * flip, F) for P, F in ms]; q = q.copy(); q[list(free)] = q_index; c = T[:3, 3] - T[:3, 2] * 80; con = S.Field(f(contact), c - 125, c + 125); col = S.Field(f(contact) + within(f(collide), c - 125, c + 125), c - 125, c + 125) if collide else con
        T2, q2, info = S.solve(self.hand, con, col, T, q, touch, [(b, p, np.array(w) * flip, k) for b, p, w, k in targets], free=list(free), wrist=0.0, verbose=name, **{**dict(tries=128 if S.DEV == "cuda" else 20, steps=140, wiggle=(0, 0, 60)), **kw}); self.put(name, side, T2, q2, info); self.picture(name, contact + collide, None); json.dump(self.data, open(OUT + ".new", "w"), separators=(",", ":")); os.replace(OUT + ".new", OUT)
    def ride(self, name, base, S0):
        """The hand of a solved hold once more, but written in the axes of a part that carries it away."""
        if not self.wanted(name): return
        T, q, side = self.get(base); self.put(name, side, np.linalg.inv(S0) @ T, q, dict(deepest=0.0)); json.dump(self.data, open(OUT + ".new", "w"), separators=(",", ":")); os.replace(OUT + ".new", OUT)
    def picture(self, name, thing, view, extra=()):
        P, F = self.posed(name); Ps, Fs, Cs = [P], [F], [np.tile([.80, .62, .50], (len(P), 1))]; k = len(P)
        for p, f in list(thing) + [self.posed(e) for e in extra]: Ps.append(p); Fs.append(f + k); k += len(p); Cs.append(np.tile([.42, .47, .55], (len(p), 1)))
        P, F, C = np.concatenate(Ps), np.concatenate(Fs), np.concatenate(Cs); N = np.zeros_like(P); a = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        for i in range(3): np.add.at(N, F[:, i], a)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); c = Ps[0][self.hand.ch >= 1].mean(0); dirs = view or [((.25, -.35, -1), (0, 1, 0)), ((1, -.15, -.1), (0, 1, 0)), ((-1, -.15, -.1), (0, 1, 0)), ((0, 1, -.25), (0, 0, -1))]
        look.save(f"{PIC}/{name.replace('/', '_')}.png", [look.view(P, F, N, d, u, 420, False, C, c, 235) for d, u in dirs], 4)


def right_grip(h, g, lean, at=(0, -8, 4), index_off=True, palm=(-.93, 0, -.36), hold=(7, -34, -82), skip=(), yaw=.14, thumb=None, thumb_q=(-16, 14, 42, 18, 40), solid=(), **kw):
    """Pistol grip in the right hand: three fingers round it, thumb on the left, index finger on the trigger (…/grip_r) or straight along the frame (…/grip_r_off)."""
    if not h.wanted(f"{g}/grip_r"): return
    solid = list(solid) + FRAME.get(g, []); a = np.radians(lean * .75); body = tri(gun_parts(g, skip)); d = (yaw, -np.sin(a), -np.cos(a)); q = dict(POWER, thumb=thumb_q, index=(-3, 30, 52, 30)); touch = {**{k: v for k, v in ALLP.items() if "index" not in k}, "web": 1.6, "palm": .6, "thumb3": .7, "thumb2": .3, "ball": .3}; t = trigger_point(g)
    h.hold(f"{g}/grip_r", "r", body, list(solid), at, palm, d, q, touch, hold, targets=[("index_03", (0, -9.6, -12.5), t, 1.6)] + ([("thumb_03", (0, -10.5, -14), thumb, 1.2)] if thumb else []), **kw)
    if index_off: h.finger(f"{g}/grip_r_off", f"{g}/grip_r", body, list(solid) + tri([(g + "_trigger", sock(g, "trigger"))]), [-2, 6, 8, 5], {"index2": .8, "index3": 1.0}, [("index_03", (0, -9.6, -12.5), t + np.array([17.0, 17.0, -30.0]), .35)])


def left_guard(h, g, at=None, palm=(.42, .90, .05), dir=(.70, .16, -.70), q0=WIDE, name="grip_l", extra=(), **kw):
    """Long gun: the left hand comes from below and the left, fingers up the right side, thumb up the left side."""
    at = sock(g, "grip_l")[:3, 3] if at is None else np.array(at, float); body = tri(gun_parts(g)); h.hold(f"{g}/{name}", "l", body, list(extra), at, palm, dir, q0, {**ALLP, "palm": 1.0, "roots": .7, "thumb3": .9, "thumb2": .4, "ball": .4}, kw.pop("hold", (2, -36, -72)), size=105, **kw)


def left_cup(h, g, at=(-3, -20, -26), palm=(.95, .10, .30), dir=(.10, -.42, -.90), thumb=(-21, 40, -58), **kw):
    """Handgun: the left hand closes over the fingers of the right one, thumb forward along the frame."""
    if not h.wanted(f"{g}/grip_l"): return
    r = h.posed(f"{g}/grip_r"); body = tri(gun_parts(g)); q = dict(thumb=(-6, 0, 0, 4, 6), index=(0, 48, 52, 28), middle=(0, 52, 56, 30), ring=(0, 54, 58, 32), pinky=(0, 56, 58, 32))
    h.hold(f"{g}/grip_l", "l", [r] + body, [], at, palm, dir, q, {**ALLP, "palm": .8, "heel": .5, "ball": .5, "thumb3": .5, "thumb2": .4}, kw.pop("hold", (6, -33, -66)), size=100, show=body + [r], targets=[("thumb_03", (0, -10.5, -14), thumb, .8)], **kw)


def prism(w, *line):
    """A solid block: a convex outline of (z, y) points, against the clock, from x = -w to w."""
    n = len(line); P = np.array([[x, y, z] for x in (-w, w) for z, y in line], float); F = [[0, i, i + 1] for i in range(1, n - 1)] + [[n, n + i + 1, n + i] for i in range(1, n - 1)]
    for i in range(n): j = (i + 1) % n; F += [[i, n + i, n + j], [i, n + j, j]]
    return [(P, np.array(F))]
# Frames and receivers are open shells, a hand can slip into them without the solver noticing: the web between thumb and index finger lay two centimetres up in the pistols, the thumb went right through the rifles. These blocks fill them, down to the edge that lies on the hand
FRAME = {"wpn_pistol": prism(12, (-20, 20.5), (15, 26), (33, 30), (45, 36.5), (52, 45), (52, 72), (-20, 72)), "wpn_mpistol": prism(12, (-18, 22), (31, 27), (98, 35.5), (98, 80), (-18, 80)), "wpn_burst": prism(12, (-21, 21.5), (15, 27), (33, 31), (45, 37), (50, 41), (57, 47), (57, 78), (-21, 78)),
         "wpn_heavypistol": prism(12, (-20, 20.5), (36, 25), (46, 28), (65, 41), (65, 98), (-20, 98)), "wpn_revolver": prism(10, (-5, 28), (16.5, 12.5), (28.5, 36), (29, 42), (26, 60), (20, 70), (5, 75), (-5, 75)),
         "wpn_rifle": prism(14, (-40, 29), (20, 27), (70, 33), (88, 39), (88, 95), (-40, 95)) + prism(8, (17, 17), (33, 19.5), (35, 25), (35, 32), (17, 32)), "wpn_smg": prism(14, (-40, 27.5), (12, 24), (82, 38), (82, 95), (-40, 95)), "wpn_hrifle": prism(14, (-40, 28.3), (22, 28.3), (98, 41.5), (98, 95), (-40, 95)),
         "wpn_shotgun": prism(14, (-40, 36), (24, 36), (24, 95), (-40, 95)) + prism(13, (22, 26), (37, 18), (47, 14.5), (105, 20), (105, 75), (22, 75)), "wpn_sniper": prism(13, (-38, 21), (23, 21), (35, 32), (40, 45), (40, 95), (-38, 95)) + prism(13, (38, 45), (105, 51), (105, 95), (38, 95)),
         "wpn_blaster": prism(13, (-28, 20), (17, 25), (20, 38), (20, 95), (-28, 95)) + prism(13, (18, 38), (105, 62), (105, 95), (18, 95)), "wpn_marksman": prism(13, (-14, 23), (60, 37.5), (63, 45), (63, 95), (-14, 95)), "wpn_autoshotgun": prism(14, (-38, 30), (43, 30), (52, 33), (52, 95), (-38, 95)) + prism(9, (47, 37), (105, 20), (105, 38), (50, 55)),
         "wpn_carbine": prism(14, (-38, 30), (17, 30), (79, 37.5), (80, 95), (-38, 95)), "wpn_lightmg": prism(14, (-38, 29.5), (20, 30), (90, 40.5), (90, 95), (-38, 95)), "wpn_heavysniper": prism(16, (-35, 23), (38, 14), (62, 14.5), (88, 24), (88, 60), (-35, 60)),
         "wpn_quietpistol": prism(12, (-20, 18.5), (12, 24.5), (31, 28.5), (63, 38), (63, 95), (-20, 95)) + prism(8, (31, 27), (35, 23), (43, 25.5), (63, 37.5), (63, 50), (31, 50)), "wpn_drumsmg": prism(14, (-40, 29), (21, 29), (82, 38.5), (82, 95), (-40, 95)), "wpn_burstrifle": prism(14, (-40, 29), (19, 30), (87, 41.5), (87, 95), (-40, 95)),
         "wpn_semisniper": prism(13, (-40, 21), (33, 18), (53, 23.5), (65, 40), (65, 95), (-40, 95)), "wpn_heavymg": prism(24, (-40, 25.5), (-22, 25.5), (60, 35), (60, 95), (-40, 95)) + prism(13, (58, 35), (105, 35.5), (105, 95), (58, 95)),
         "wpn_crossbow": prism(13, (-18, 34), (25, 34), (45, 37.5), (65, 45), (65, 85), (-18, 85))}


def guns(h):
    for g, lean, at, th in (("wpn_rifle", 21, (0, -30, 10), (-19, 6, -8)), ("wpn_smg", 18, (0, -28, 10), None), ("wpn_hrifle", 19, (0, -27, 9), None), ("wpn_shotgun", 18, (0, -38, 12), (-18, -6, -4)), ("wpn_sniper", 21, (0, -28, 9), None), ("wpn_blaster", 20, (0, -16, 4), (-20, 10, -10))): right_grip(h, g, lean, at, thumb=th, tries=64 if th else 48)          # `at`: a hand's breadth below the edge that lies on the web
    right_grip(h, "wpn_crossbow", 12, (0, -21, 1), thumb=(-17, 12, -14), tries=64)
    right_grip(h, "wpn_lmg", 19, thumb=(-21, 15, -20), solid=box((-23.5, 28.5, -75), (23.5, 104, 60)), tries=16)          # its receiver is a hollow shell: without the block the thumb went through both walls
    # the web of the hand stays below the slide, which comes back 38 mm
    right_grip(h, "wpn_pistol", 20, (0, -29, 11), thumb=(-17, 24, -24), tries=48); right_grip(h, "wpn_mpistol", 10, (0, -16, 6), thumb=(-19, 24, -20), tries=48); right_grip(h, "wpn_revolver", 17, (0, -10, 4), thumb=(-19, 32, -8), tries=48)
    # The cylinder of the revolver swings out to the left, right through where the thumb lies: the thumb goes back behind the frame as long as it is open.
    if h.wanted("wpn_revolver/grip_r"): h.finger("wpn_revolver/grip_r_open", "wpn_revolver/grip_r", tri(gun_parts("wpn_revolver")), box((-60, 14, -82), (-12, 66, -3)), [-34, -6, 30, 6, 10], {"thumb3": .6}, [("thumb_03", (0, -10.5, -14), np.array([-15.0, 34.0, 17.0]), 1.0)], free=range(0, 5))
    for g in ("wpn_rifle", "wpn_hrifle", "wpn_shotgun", "wpn_sniper", "wpn_blaster"): left_guard(h, g)
    left_guard(h, "wpn_crossbow", extra=box((-70, 51, -380), (70, 90, -140)))          # the string flies 66 mm above the grip: the whole hand stays below the wings of the fore-end
    left_guard(h, "wpn_lmg", extra=box((-19, 45, -490), (19, 96, -245)))
    left_guard(h, "wpn_smg", (0, 34, -186)); left_guard(h, "wpn_mpistol", (0, 12, -106))
    for g in ("wpn_pistol", "wpn_revolver"): left_cup(h, g)


MAGH = dict(thumb=(-6, 6, 20, 14, 22), index=(-2, 40, 62, 34), middle=(0, 44, 64, 34), ring=(1, 46, 64, 34), pinky=(3, 46, 60, 32))
BIG = dict(thumb=(-14, 0, 0, 10, 12), index=(-5, 14, 26, 14), middle=(-1, 14, 28, 15), ring=(3, 16, 28, 15), pinky=(8, 20, 28, 15))
CHUCK = dict(thumb=(4, 18, 20, 10, 18), index=(-2, 44, 30, 16), middle=(0, 48, 34, 18), ring=(2, 62, 52, 28), pinky=(4, 66, 56, 30))
ONLY = lambda *n: {k: v for k, v in ALLP.items() if any(k.startswith(x) for x in n)}
def part(n): return [(lambda m: (m["P"], m["F"]))(BR.mesh(n))]
def slab(n, x, w, lo=12, hi=126):
    """Fills a shell between two planes across x."""
    P = BR.mesh(n)["P"]; q = P[(np.abs(P[:, 0] - x) < w) & (P[:, 1] > lo) & (P[:, 1] < hi)]; return box((x - w / 2, lo + 2, q[:, 2].min() + 1.5), (x + w / 2, hi - 2, q[:, 2].max() - 1.5)) if len(q) > 3 else []
def knob(n, k, sign, near=7.0):
    """Middle of the outermost piece of a part along an axis: the knob of a charging handle."""
    P = BR.mesh(n)["P"]; e = (P[:, k] * sign).max(); s = P[:, k] * sign > e - near; q = P[s]; return (q.min(0) + q.max(0)) / 2, q.min(0), q.max(0)
def bar(r, half, axis=0, n=20):
    """A round rod as a mesh, for handles that belong to somebody else's model."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); ring = np.stack([0 * a, np.cos(a) * r, np.sin(a) * r], 1); P = np.concatenate([ring + [x, 0, 0] for x in np.linspace(-half, half, 24)] + [[[-half, 0, 0]], [[half, 0, 0]]]); F = []
    for i in range(23):
        for k in range(n): u, v = i * n + k, i * n + (k + 1) % n; F += [[u, u + n, v], [v, u + n, v + n]]
    for k in range(n): F += [[24 * n, k, (k + 1) % n], [24 * n + 1, 23 * n + (k + 1) % n, 23 * n + k]]
    return [(np.roll(P, axis, 1), np.array(F))]


def box(lo, hi):
    """A solid block. Stops fingers from going through things that are hollow or open somewhere."""
    lo, hi = np.array(lo, float), np.array(hi, float); P = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); return [(P, np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]))]


def mags(h):
    """Magazines by their lower half: palm on the left side, fingers round the front edge."""
    for g, y, z, lean in (("wpn_rifle", -88, -8, .10), ("wpn_smg", -92, -10, .08), ("wpn_hrifle", -86, -8, .06)):
        for suffix, d in (("mag", 0), ("magx", -48)): m = f"{g}_{suffix}"; h.hold(f"{m}/l", "l", part(m), [], (0, y + d, z - 6 * (d != 0)), (.95, .05, -.22), (.02, .34, -.94), MAGH, {**ALLP, "palm": .9, "roots": .4, "thumb3": .8, "ball": .4}, (4, -33, -74))
    for suffix, d in (("mag", 0), ("magx", -36)): m = "wpn_sniper_" + suffix; h.hold(f"{m}/l", "l", part(m), [], (0, -24 + d, -2), (.80, .52, -.20), (.05, .28, -.95), MAGH, {**ALLP, "palm": .9, "thumb3": .8, "ball": .4}, (4, -33, -78))
    # handgun magazines: the base in the palm, index finger up along the front
    for g, y, lean, long in (("wpn_pistol", 4, 20, 28), ("wpn_mpistol", -18, 10, 44)):
        for suffix, d in (("mag", 0), ("magx", -long)):
            m = f"{g}_{suffix}"; a = np.radians(lean); up = np.array([0, np.cos(a), -np.sin(a)]); c = up * (y + d); h.hold(f"{m}/l", "l", part(m), [], c, (.80, .10, -.45), (.12, .74, -.66), dict(CHUCK, index=(-2, 24, 26, 14), middle=(0, 44, 52, 28)), {**ONLY("index", "middle", "ring"), "pinky3": .6, "thumb3": 1.0, "palm": .7, "heel": .3}, (4, -32, -74))


def moving(h):
    """Handles that the hands work with."""
    for g, side in (("wpn_rifle", "l"), ("wpn_smg", "l"), ("wpn_hrifle", "r"), ("wpn_lmg", "r")):
        m = g + "_bolt"; s = -1 if side == "l" else 1; c, lo, hi = knob(m, 0, s, 14); at = np.array([c[0], c[1], lo[2] - 1.5]); S0 = sock(g, "bolt"); body = [(P - S0[:3, 3], F) for P, F in tri([(g, np.eye(4))])] + box((-12, -16, -110), (12, 24, 100))
        h.hold(f"{m}/{side}", side, part(m), body, at, (-.10 * s, -.22, .97), (-.86 * s, .42, -.05), dict(thumb=(4, 20, 10, 26, 30), index=(0, 28, 74, 40), middle=(0, 34, 78, 42), ring=(0, 52, 84, 46), pinky=(0, 58, 84, 46)), {"index1": .4, "index2": 1.4, "index3": .8, "middle2": 1.1, "middle3": .7, "thumb3": .5}, (-14, -21, -118), size=88)
    c, lo, hi = knob("wpn_mpistol_bolt", 1, 1, 9); h.hold("wpn_mpistol_bolt/l", "l", part("wpn_mpistol_bolt"), [], (c[0], c[1], lo[2] - 1), (.12, -.80, .58), (.78, .20, -.60), dict(CHUCK, thumb=(6, 24, 26, 22, 26)), {"index2": 1.0, "index3": 1.2, "middle3": .8, "thumb3": 1.2}, (-14, -23, -122), size=80)
    h.hold("wpn_pistol_slide/l", "l", part("wpn_pistol_slide"), [], (0, 8, 26), (.12, -.97, -.12), (.93, -.05, -.32), dict(thumb=(8, 26, 30, 14, 20), index=(0, 52, 50, 28), middle=(0, 54, 50, 28), ring=(0, 58, 52, 28), pinky=(0, 62, 56, 30)), {**ALLP, "palm": .4, "roots": .9, "thumb3": 1.2}, (0, -34, -92))
    c, lo, hi = knob("wpn_sniper_bolt", 0, 1, 18); h.hold("wpn_sniper_bolt/r", "r", part("wpn_sniper_bolt"), [], c, (-.62, .30, .55), (-.55, .25, -.72), dict(thumb=(4, 24, 24, 24, 30), index=(0, 40, 62, 34), middle=(0, 46, 70, 38), ring=(0, 66, 84, 46), pinky=(0, 70, 84, 46)), {"index1": .6, "index2": 1.2, "index3": .8, "middle2": .8, "thumb3": 1.2, "indexside": .3}, (-16, -30, -112), size=88)
    h.hold("wpn_shotgun_shell/l", "l", part("wpn_shotgun_shell"), [], (0, 2, 0), (.10, -.25, .96), (.30, .92, .24), CHUCK, {"index2": .8, "index3": 1.2, "middle2": .8, "middle3": 1.2, "ring3": .5, "thumb3": 1.6}, (-12, -30, -122), size=80)
    h.hold("wpn_revolver_loader/l", "l", part("wpn_revolver_loader"), [], (0, 0, 27), (.72, .50, -.45), (.30, .42, -.86), CHUCK, {"index3": 1.3, "index2": .6, "middle3": 1.3, "middle2": .5, "ring3": .8, "thumb3": 1.5}, (-8, -42, -112), size=84)
    h.hold("wpn_revolver_cylinder/l", "l", part("wpn_revolver_cylinder"), [], (0, 0, -12), (.80, .58, .0), (.42, -.10, -.90), WIDE, {**ALLP, "palm": .5, "roots": .6, "thumb3": .9}, (0, -40, -86), size=88)
    h.hold("wpn_lmg_box/l", "l", part("wpn_lmg_box"), [], (-6, -124, 0), (.22, .97, .0), (.80, .08, -.60), dict(BIG, index=(-4, 34, 30, 16), middle=(-1, 36, 30, 16), ring=(2, 38, 30, 16), pinky=(6, 40, 30, 16)), {**ALLP, "palm": 1.0, "heel": .5, "roots": .7, "thumb3": .8}, (4, -20, -66), size=108)
    h.hold("wpn_lmg_cover/l", "l", part("wpn_lmg_cover"), [], (-3, 14, 158), (.08, -.99, .02), (.62, .04, -.78), dict(thumb=(6, 20, 26, 14, 18), index=(-2, 40, 40, 22), middle=(0, 42, 42, 22), ring=(1, 44, 42, 22), pinky=(3, 46, 42, 22)), {**ALLP, "palm": .4, "roots": .8, "thumb3": 1.0}, (0, -26, -88))
    c, lo, hi = knob("wpn_lmg_belt", 1, 1, 10); h.hold("wpn_lmg_belt/l", "l", part("wpn_lmg_belt"), [], c, (.34, -.86, .36), (.64, .10, -.76), CHUCK, {"index3": 1.2, "middle3": 1.0, "thumb3": 1.3, "index2": .3}, (-12, -26, -124), size=84)
    m = BR.mesh("wpn_crossbow_string"); c = np.array([0, 0, 184.0]); body = [(P - sock("wpn_crossbow", "string")[:3, 3] - c + [0, 0, 46], F) for P, F in tri([("wpn_crossbow", np.eye(4))])]          # in the axes of the gun, but from the middle of the string: that is where the hand pulls. It lets go 4 cm before the latch, the fingers would not fit into the housing
    h.hold("wpn_crossbow/string_l", "l", [(m["P"] - c, m["F"])], body, (-4, 5, -2), (.10, -.97, .10), (.52, .16, -.84), HOOK, {"index2": 1.2, "middle2": 1.2, "ring2": .7, "index3": .4, "middle3": .4}, (-6, -20, -122), size=88)
    h.hold("wpn_crossbow_bolt_ammo/l", "l", part("wpn_crossbow_bolt_ammo"), [], (0, 0, -140), (.45, -.80, .30), (.62, -.12, -.78), CHUCK, {"index3": 1.3, "index2": .5, "middle3": 1.2, "ring3": .6, "thumb3": 1.6}, (-10, -28, -124), size=84)
    h.hold("wpn_blaster_mag/l", "l", part("wpn_blaster_mag"), [], (-66, 0, 0), (.98, .15, .0), (.10, .42, -.90), BIG, {**ALLP, "palm": 1.0, "ball": .5, "roots": .6, "thumb3": .8}, (4, -21, -68), size=112)
    if h.wanted("att_grip/l"):           # solved below the handguard of the carbine, stored in the axes of the grip itself
        U = sock("wpn_rifle", "under"); m = BR.mesh("att_grip"); P = m["P"] @ U[:3, :3].T + U[:3, 3]; c = P.mean(0) + [0, -14, 0]; h.hold("att_grip/l", "l", [(P, m["F"])], tri(gun_parts("wpn_rifle")), c, (.93, 0, -.36), (-.06, .10, -.99), POWER, {**ALLP, "web": 1.2, "palm": .8, "thumb3": .7, "ball": .3}, (6, -36, -80))
        T, q, side = h.get("att_grip/l"); T = np.linalg.inv(U) @ T; h.data["grasps"]["att_grip/l"].update(p=[round(float(v) * 1e-3, 5) for v in T[:3, 3]], r=[round(float(v), 5) for v in BW.quat(T[:3, :3])])


def launchers(h):
    """On the right shoulder: a pistol grip in the right hand, an upright bar in the left fist, and what the left hand brings when they are loaded."""
    right_grip(h, "wpn_bazooka", 20, (0, -16, 5), thumb=(-20, 10, -20), solid=box((-17.5, 31, -118), (17.5, 66, 66)), tries=16)          # the housing over the grip is a hollow shell: without the blocks the thumb goes through its walls
    right_grip(h, "wpn_launcher", 10, (0, -13, 6), thumb=(-21, 4, -18), solid=box((-24, 13, -70), (24, 44, 10)) + box((-33, -113, -38), (33, -57, 62)), tries=8, wiggle=(4, 3, 9), keep=.03)          # between the housing and the battery there is just room for four fingers
    for g, y in (("wpn_bazooka", 4), ("wpn_launcher", -20)):
        c = sock(g, "grip_l")[:3, 3].copy(); c[1] = y; h.hold(f"{g}/grip_l", "l", tri(gun_parts(g)), [], c, (.90, -.05, .20), (.26, .20, -.94), POWER, {**ALLP, "web": 1.2, "palm": .8, "thumb3": .7, "ball": .3}, (6, -36, -80))
    # the rocket lies in the hand from below, just behind its head; the pack is carried by its lower left edge
    c = sock("wpn_bazooka_rocket", "grip")[:3, 3]; h.hold("wpn_bazooka_rocket/l", "l", part("wpn_bazooka_rocket"), [], c, (.42, .90, .05), (.70, .16, -.70), WIDE, {**ALLP, "palm": 1.0, "roots": .7, "thumb3": .9, "thumb2": .4, "ball": .4}, (2, -36, -72), size=105)
    h.hold("wpn_bazooka_rocket/push_l", "l", part("wpn_bazooka_rocket"), [], (0, 0, -300), (.04, .06, .99), (.62, .76, 0), dict(BIG, thumb=(-22, -4, 0, 8, 10)), {**ALLP, "palm": 1.2, "heel": .6, "ball": .6, "roots": .7, "thumb3": .6}, (0, -24, -62), size=105)          # the flat hand on its nose pushes it home
    h.hold("wpn_launcher_mag/l", "l", part("wpn_launcher_mag"), [], (-52, -73, -134), (.22, .97, 0), (.86, .08, -.50), dict(BIG, index=(-4, 24, 26, 14), middle=(-1, 26, 26, 14), ring=(2, 28, 26, 14), pinky=(6, 30, 26, 14)), {**ALLP, "palm": 1.0, "heel": .4, "roots": .8, "thumb3": .8}, (4, -20, -66), size=108)


def new_guns(h):
    """Two for One, Three for Two, Special Order, Stampede, Spin Cycle."""
    # right hands: three ordinary pistol grips, the rounded grip of a hunting stock with the thumb over its wrist, and a grip wrapped in a towel
    right_grip(h, "wpn_double", 40, (0, -6, 6), thumb=(-17, 22, 2), tries=24); right_grip(h, "wpn_burst", 17, (0, -14, 6), thumb=(-19, 26, -20), tries=48)
    # the thumb goes up to the lever between the barrels and pushes its end to the right, 28 degrees about (0, 76, -86)
    for n, deg, at in (("lever_a", 0, (-9, 74, -30)), ("lever_b", 28, (17, 74, -38))):
        if h.wanted(f"wpn_double/{n}"): x = sock("wpn_double", "lever").copy(); x[:3, :3] = x[:3, :3] @ rot(deg); h.finger(f"wpn_double/{n}", "wpn_double/grip_r_off", tri([("wpn_double_lever", x)]), tri(gun_parts("wpn_double", ("lever",))), [6, 10, 24, 6, 8], {"thumb3": 1.2}, [("thumb_03", (0, -10.5, -14), np.array(at, float), 1.4)], free=range(0, 5))
    right_grip(h, "wpn_marksman", 18, (0, -27, 9), tries=48); right_grip(h, "wpn_autoshotgun", 18, (0, -28, 9), tries=48); right_grip(h, "wpn_minigun", 20, tries=16)
    for g in ("wpn_double", "wpn_marksman", "wpn_autoshotgun"): left_guard(h, g)
    c = sock("wpn_burst", "grip_l")[:3, 3]; h.hold("wpn_burst/grip_l", "l", tri(gun_parts("wpn_burst")), [], c, (.90, -.05, .20), (.26, .20, -.94), POWER, {**ALLP, "web": 1.2, "palm": .8, "thumb3": .7, "ball": .3}, (6, -36, -80))          # a stubby upright grip in front of the trigger guard
    c = sock("wpn_minigun", "grip_l")[:3, 3]; iron = [(m["P"], m["F"][(m["P"][m["F"]][:, :, 1].min(1) > 203) & (np.abs(m["P"][m["F"]][:, :, 0].mean(1) - c[0]) < 26)]) for m in [BR.mesh("wpn_minigun")]]
    body = [(m["P"], m["F"][(m["P"][m["F"]][:, :, 1].max(1) < 203) & (m["P"][m["F"]][:, :, 0].mean(1) < 10)]) for m in [BR.mesh("wpn_minigun")]]
    h.hold("wpn_minigun/grip_l", "l", iron, body, c, (.76, -.64, .08), (.55, .62, -.56), POWER, {**ALLP, "web": 1.2, "palm": 1.2, "roots": .8, "thumb3": .9, "thumb2": .4, "ball": .5}, (6, -36, -80), tries=96, keep=.03, targets=[("thumb_03", (0, -10.5, -14), c + [-10, -14, 26], 1.0)], show=tri(gun_parts("wpn_minigun")))          # a fist round the handle of an old iron. The arm comes from below and from behind: the handle is higher than his shoulder, and the barrels stay in sight
    # magazines
    for suffix, d in (("mag", 0), ("magx", -30)): m = "wpn_burst_" + suffix; a = np.radians(17); up = np.array([0, np.cos(a), -np.sin(a)]); h.hold(f"{m}/l", "l", part(m), [], up * (-6 + d) + [0, 0, 4], (.80, .10, -.45), (.12, .74, -.66), dict(CHUCK, index=(-2, 24, 26, 14), middle=(0, 44, 52, 28)), {**ONLY("index", "middle", "ring"), "pinky3": .6, "thumb3": 1.0, "palm": .7, "heel": .3}, (4, -32, -74))
    for suffix, d in (("mag", 0), ("magx", -37)): m = "wpn_marksman_" + suffix; h.hold(f"{m}/l", "l", part(m), [], (0, -30 + d, -4), (.80, .52, -.20), (.05, .28, -.95), MAGH, {**ALLP, "palm": .9, "thumb3": .8, "ball": .4}, (4, -33, -78))
    h.hold("wpn_autoshotgun_mag/l", "l", part("wpn_autoshotgun_mag"), [], (-58, -132, 0), (.80, .60, 0), (.16, -.10, -.98), BIG, {**ALLP, "palm": 1.0, "ball": .5, "roots": .6, "thumb3": .8}, (4, -21, -68), size=112)          # the drum lies in the hand from below and the left
    h.hold("wpn_minigun_box/l", "l", part("wpn_minigun_box"), [], (-10, -132, 4), (.22, .97, .0), (.80, .08, -.60), dict(BIG, index=(-4, 34, 30, 16), middle=(-1, 36, 30, 16), ring=(2, 38, 30, 16), pinky=(6, 40, 30, 16)), {**ALLP, "palm": 1.0, "heel": .5, "roots": .7, "thumb3": .8}, (4, -20, -66), size=108)
    # bolts on the left side, the slide from above, and shells: one, and two at once between the thumb and three fingers
    for g in ("wpn_marksman", "wpn_autoshotgun"):
        m = g + "_bolt"; c, lo, hi = knob(m, 0, -1, 14); at = np.array([c[0], c[1], lo[2] - 1.5]); S0 = sock(g, "bolt"); body = [(P - S0[:3, 3], F) for P, F in tri([(g, np.eye(4))])] + box((-12, -16, -110), (12, 24, 100))
        h.hold(f"{m}/l", "l", part(m), body, at, (.10, -.22, .97), (.86, .42, -.05), dict(thumb=(4, 20, 10, 26, 30), index=(0, 28, 74, 40), middle=(0, 34, 78, 42), ring=(0, 52, 84, 46), pinky=(0, 58, 84, 46)), {"index1": .4, "index2": 1.4, "index3": .8, "middle2": 1.1, "middle3": .7, "thumb3": .5}, (-14, -21, -118), size=88)
    h.hold("wpn_burst_slide/l", "l", part("wpn_burst_slide"), [], (0, 10, 30), (.12, -.97, -.12), (.93, -.05, -.32), dict(thumb=(8, 26, 30, 14, 20), index=(0, 52, 50, 28), middle=(0, 54, 50, 28), ring=(0, 58, 52, 28), pinky=(0, 62, 56, 30)), {**ALLP, "palm": .4, "roots": .9, "thumb3": 1.2}, (0, -34, -92))
    # The shells like darts: the thumb from below and the left, two fingers from above, the shells stick out ahead of the palm. So wrist and elbow stay low on the left and the middle of the picture stays free. The open gun is in the way when they are pushed home, the hand 19 mm behind them
    a = part("wpn_double_shell_a"); two = a + [(P + [28.4, 0, 0], F) for P, F in part("wpn_double_shell_b")]; three = {"index3": 1.3, "index2": .5, "middle3": 1.2, "middle2": .5, "ring3": .3, "thumb3": 1.6}; c, k = np.cos(np.radians(38)), np.sin(np.radians(38)); back = np.array([[1.0, 0, 0], [0, c, -k], [0, k, c]])
    body = [((P - [0, 36, -150]) @ back.T - [-14.2, 26, 45.6 + 19], F) for P, F in tri(gun_parts("wpn_double", ("barrels", "shell_a", "shell_b")))]; dart = dict(thumb=(18, 34, 10, 22, 20), index=(-2, 52, 38, 20), middle=(0, 56, 42, 22), ring=(3, 62, 54, 30), pinky=(6, 66, 58, 34)); up, ahead = (0.662, 0.722, -0.201), (0.720, -0.687, -0.096)
    h.hold("wpn_double_shell_a/l", "l", a, body, (0, 0, -3), ahead, up, dart, three, (-8, -44, -104), size=100, targets=[("thumb_03", (0, -10.5, -14), (4, -10, -8), 1.4), ("index_03", (0, -9.6, -12.5), (3, 10, -6), 1.2), ("middle_03", (0, -9.6, -12.5), (3, 10, -24), 1.2)], tries=64)
    h.hold("wpn_double_shell_a/pair_l", "l", two, body, (14, 0, -3), ahead, up, dart, three, (-8, -44, -104), size=105, targets=[("thumb_03", (0, -10.5, -14), (16, -10, -8), 1.4), ("index_03", (0, -9.6, -12.5), (30, 10, -6), 1.2), ("middle_03", (0, -9.6, -12.5), (30, 10, -24), 1.2)], tries=64)


def more_guns(h):
    """Batch A of docs/briefs/more_guns.md: Restocking Fee, Carry Out, Overstock, Old Stock, Final Sale."""
    right_grip(h, "wpn_heavypistol", 20, (0, -28, 11), thumb=(-19, 24, -22), tries=48); left_cup(h, "wpn_heavypistol")
    for g in ("wpn_carbine", "wpn_lightmg"): right_grip(h, g, 20, (0, -27, 9), tries=48)
    right_grip(h, "wpn_heavysniper", 22, (0, -40, 14), tries=48)          # low on the grip: the head of the gavel lies right above the back of the hand
    right_grip(h, "wpn_lever", 40, (0, -18, 8), thumb=(18, 22, -20), thumb_q=(-30, 4, 4, 8, 10), tries=64)          # the same hunting stock as the Two for One, but three fingers go through the loop of the lever, and the thumb stays on the right side of the stock: over the top it would lie in the way of the hammer when he works the lever
    for g in ("wpn_carbine", "wpn_lightmg", "wpn_lever", "wpn_heavysniper"): left_guard(h, g)
    # magazines: a pistol magazine whose floor is a desk bell, a waffle, three cartons, a box of giant rounds
    a = np.radians(20); up = np.array([0, np.cos(a), -np.sin(a)]); h.hold("wpn_heavypistol_mag/l", "l", part("wpn_heavypistol_mag"), [], up * 2 + [0, 0, 4], (.80, .10, -.45), (.12, .74, -.66), dict(CHUCK, index=(-2, 24, 26, 14), middle=(0, 44, 52, 28)), {**ONLY("index", "middle", "ring"), "pinky3": .6, "thumb3": 1.0, "palm": .7, "heel": .3}, (4, -32, -74))
    for m, at in (("wpn_carbine_mag", (0, -76, -8)), ("wpn_carbine_magx", (0, -126, -14)), ("wpn_lightmg_mag", (0, -98, -4))): h.hold(f"{m}/l", "l", part(m), [], at, (.95, .05, -.22), (.02, .34, -.94), MAGH, {**ALLP, "palm": .9, "roots": .4, "thumb3": .8, "ball": .4}, (4, -33, -74))
    h.hold("wpn_heavysniper_mag/l", "l", part("wpn_heavysniper_mag"), [], (0, -72, 0), (.80, .52, -.20), (.05, .28, -.95), MAGH, {**ALLP, "palm": .9, "thumb3": .8, "ball": .4}, (4, -33, -78))
    # handles: the slide from above, a bendy straw and a ball on the left, and the head of a gavel on the right
    h.hold("wpn_heavypistol_slide/l", "l", part("wpn_heavypistol_slide"), [], (0, 10, 30), (.12, -.97, -.12), (.93, -.05, -.32), dict(thumb=(8, 26, 30, 14, 20), index=(0, 52, 50, 28), middle=(0, 54, 50, 28), ring=(0, 58, 52, 28), pinky=(0, 62, 56, 30)), {**ALLP, "palm": .4, "roots": .9, "thumb3": 1.2}, (0, -34, -92))
    for g in ("wpn_carbine", "wpn_lightmg"):
        m = g + "_bolt"; c, lo, hi = knob(m, 0, -1, 14); at = np.array([c[0], c[1], lo[2] - 1.5]); S0 = sock(g, "bolt"); body = [(P - S0[:3, 3], F) for P, F in tri([(g, np.eye(4))])] + box((-12, -16, -110), (12, 24, 100))
        h.hold(f"{m}/l", "l", part(m), body, at, (.10, -.22, .97), (.86, .42, -.05), dict(thumb=(4, 20, 10, 26, 30), index=(0, 28, 74, 40), middle=(0, 34, 78, 42), ring=(0, 52, 84, 46), pinky=(0, 58, 84, 46)), {"index1": .4, "index2": 1.4, "index3": .8, "middle2": 1.1, "middle3": .7, "thumb3": .5}, (-14, -21, -118), size=88)
    c, lo, hi = knob("wpn_heavysniper_bolt", 0, 1, 26); h.hold("wpn_heavysniper_bolt/r", "r", part("wpn_heavysniper_bolt"), [], c, (-.62, .30, .55), (-.55, .25, -.72), dict(thumb=(4, 24, 24, 24, 30), index=(0, 40, 62, 34), middle=(0, 46, 70, 38), ring=(0, 66, 84, 46), pinky=(0, 70, 84, 46)), {"index1": .6, "index2": 1.2, "index3": .8, "middle2": .8, "thumb3": 1.2, "indexside": .3}, (-16, -30, -112), size=88)
    # Old Stock: the hand rides on the lever with the thumb off the wrist. It is the very hand that holds the grip, written in the axes of the lever
    h.ride("wpn_lever_lever/r", "wpn_lever/grip_r_off", sock("wpn_lever", "lever"))
    # Its rounds go in at a gate on the right side, so the right hand brings them: like a dart, thumb below, two fingers above, nothing between the round and the gun. The nose of the round is -Y
    h.hold("wpn_lever_shell/r", "r", part("wpn_lever_shell"), [], (0, 7, 0), (-.52, .67, -.53), (-.62, -.72, -.31), dict(thumb=(6, 30, 6, 16, 18), index=(-2, 48, 36, 18), middle=(0, 54, 42, 22), ring=(3, 64, 58, 32), pinky=(6, 68, 62, 36)), {"index3": 1.4, "index2": .5, "middle3": 1.1, "middle2": .3, "thumb3": 1.7}, (-10, -40, -112), size=95, targets=[("thumb_03", (0, -10.5, -14), (3.5, 13, -5.6), 1.5), ("index_03", (0, -9.6, -12.5), (-3, 5, 6), 1.3)], tries=64)          # pinched at its rim, the nose stays free: that is what one sees going into the gate


def last_guns(h):
    """Batch B of docs/briefs/more_guns.md: Self Checkout, Family Size, Triple Points, Seasonal Item, Next Day, Wholesale."""
    right_grip(h, "wpn_quietpistol", 17, (0, -32, 12), thumb=(-17, 22, -24), tries=48); left_cup(h, "wpn_quietpistol")
    right_grip(h, "wpn_drumsmg", 18, (0, -26, 10), tries=48); right_grip(h, "wpn_burstrifle", 20, (0, -27, 9), tries=48); right_grip(h, "wpn_semisniper", 22, (0, -38, 11), tries=48); right_grip(h, "wpn_heavymg", 20, (0, -26, 8), thumb=(-22, 14, -20), tries=48)
    right_grip(h, "wpn_hunting", 40, (0, -24, 20), thumb=(-17, 14, 22), solid=box((37, 13, 0), (110, 66, 31)), tries=96)          # the hunting stock of the Two for One, but the glass ball of the bolt hangs right beside the knuckles: the hand lies behind and below it (the ball is thinner than a hand, the block tells the solver)
    for g in ("wpn_drumsmg", "wpn_burstrifle", "wpn_hunting", "wpn_semisniper"): left_guard(h, g)
    left_guard(h, "wpn_heavymg", extra=box((-22, 30, -490), (22, 96, -245)))
    # magazines: a receipt hangs out of the first one, the second is a spare wheel, the hunting rifle's lies flush in the stock, so that one gets hold of its floor only
    a = np.radians(17); up = np.array([0, np.cos(a), -np.sin(a)])
    for suffix, d in (("mag", 0), ("magx", -32)): m = "wpn_quietpistol_" + suffix; h.hold(f"{m}/l", "l", part(m), [], up * (4 + d), (.80, .10, -.45), (.12, .74, -.66), dict(CHUCK, index=(-2, 24, 26, 14), middle=(0, 44, 52, 28)), {**ONLY("index", "middle", "ring"), "pinky3": .6, "thumb3": 1.0, "palm": .7, "heel": .3}, (4, -32, -74))
    for m, at in (("wpn_burstrifle_mag", (0, -76, -8)), ("wpn_burstrifle_magx", (0, -126, -14)), ("wpn_drumsmg_mag", (0, -56, -4))): h.hold(f"{m}/l", "l", part(m), [], at, (.95, .05, -.22), (.02, .34, -.94), MAGH, {**ALLP, "palm": .9, "roots": .4, "thumb3": .8, "ball": .4}, (4, -33, -74))
    for suffix, d in (("mag", 0), ("magx", -38)): m = "wpn_semisniper_" + suffix; h.hold(f"{m}/l", "l", part(m), [], (0, -60 + d, 0), (.80, .52, -.20), (.05, .28, -.95), MAGH, {**ALLP, "palm": .9, "thumb3": .8, "ball": .4}, (4, -33, -78))
    S0 = sock("wpn_hunting", "mag"); body = [(P - S0[:3, 3], F) for P, F in tri([("wpn_hunting", np.eye(4))])]
    h.hold("wpn_hunting_mag/l", "l", part("wpn_hunting_mag"), body, (0, -11, 0), (.34, .92, -.18), (.58, -.06, -.81), dict(thumb=(4, 22, 14, 14, 18), index=(-2, 46, 34, 18), middle=(0, 48, 36, 19), ring=(2, 50, 40, 22), pinky=(4, 54, 46, 26)), {"index3": 1.2, "middle3": 1.2, "ring3": .8, "index2": .3, "middle2": .3, "thumb3": 1.4}, (-6, -42, -110), size=90, targets=[("thumb_03", (0, -10.5, -14), (-12, -9, 6), 1.2), ("middle_03", (0, -9.6, -12.5), (12, -9, -6), 1.0)], tries=64)
    h.hold("wpn_heavymg_box/l", "l", part("wpn_heavymg_box"), [], (-6, -124, 0), (.22, .97, .0), (.80, .08, -.60), dict(BIG, index=(-4, 34, 30, 16), middle=(-1, 36, 30, 16), ring=(2, 38, 30, 16), pinky=(6, 40, 30, 16)), {**ALLP, "palm": 1.0, "heel": .5, "roots": .7, "thumb3": .8}, (4, -20, -66), size=108)
    h.hold("wpn_heavymg_cover/l", "l", part("wpn_heavymg_cover"), [], (-3, 27, 160), (.08, -.99, .02), (.62, .04, -.78), dict(thumb=(6, 20, 26, 14, 18), index=(-2, 40, 40, 22), middle=(0, 42, 42, 22), ring=(1, 44, 42, 22), pinky=(3, 46, 42, 22)), {**ALLP, "palm": .4, "roots": .8, "thumb3": 1.0}, (0, -26, -88))
    c, lo, hi = knob("wpn_heavymg_belt", 1, 1, 10); h.hold("wpn_heavymg_belt/l", "l", part("wpn_heavymg_belt"), [], c, (.34, -.86, .36), (.64, .10, -.76), CHUCK, {"index3": 1.2, "middle3": 1.0, "thumb3": 1.3, "index2": .3}, (-12, -26, -124), size=84)
    # handles: the slide from above, a window crank, the barrel of a dart and a ball on the left, the handle of a beer tap and a glass ball on the right
    h.hold("wpn_quietpistol_slide/l", "l", part("wpn_quietpistol_slide"), [], (0, 8, 28), (.12, -.97, -.12), (.93, -.05, -.32), dict(thumb=(8, 26, 30, 14, 20), index=(0, 52, 50, 28), middle=(0, 54, 50, 28), ring=(0, 58, 52, 28), pinky=(0, 62, 56, 30)), {**ALLP, "palm": .4, "roots": .9, "thumb3": 1.2}, (0, -34, -92))
    for g, side in (("wpn_drumsmg", "l"), ("wpn_burstrifle", "l"), ("wpn_semisniper", "l"), ("wpn_heavymg", "r")):
        m = g + "_bolt"; s = -1 if side == "l" else 1; c, lo, hi = knob(m, 0, s, 14); at = np.array([c[0], c[1], lo[2] - 1.5]); S0 = sock(g, "bolt"); body = [(P - S0[:3, 3], F) for P, F in tri([(g, np.eye(4))])] + box((-12, -16, -110), (12, 24, 100))
        h.hold(f"{m}/{side}", side, part(m), body, at, (-.10 * s, -.22, .97), (-.86 * s, .42, -.05), dict(thumb=(4, 20, 10, 26, 30), index=(0, 28, 74, 40), middle=(0, 34, 78, 42), ring=(0, 52, 84, 46), pinky=(0, 58, 84, 46)), {"index1": .4, "index2": 1.4, "index3": .8, "middle2": 1.1, "middle3": .7, "thumb3": .5}, (-14, -21, -118), size=88)
    # the ray gun: grip, guard and front handle are those of the Dart Blaster, so are its hands (copied, not solved again); only its power cell is a thing of its own
    if h.wanted("wpn_raygun/grips"):
        for k in ("grip_r", "grip_r_off", "grip_l"): h.data["grasps"]["wpn_raygun/" + k] = dict(h.data["grasps"]["wpn_blaster/" + k])
    h.hold("wpn_raygun_mag/l", "l", part("wpn_raygun_mag"), [], (0, -66, 4), (.95, .10, -.20), (.02, .30, -.95), MAGH, {**ALLP, "palm": .9, "roots": .4, "thumb3": .8, "ball": .4}, (4, -33, -78))
    c, lo, hi = knob("wpn_hunting_bolt", 0, 1, 20); h.hold("wpn_hunting_bolt/r", "r", part("wpn_hunting_bolt"), [], c, (-.62, .30, .55), (-.55, .25, -.72), dict(thumb=(4, 24, 24, 24, 30), index=(0, 40, 62, 34), middle=(0, 46, 70, 38), ring=(0, 66, 84, 46), pinky=(0, 70, 84, 46)), {"index1": .6, "index2": 1.2, "index3": .8, "middle2": .8, "thumb3": 1.2, "indexside": .3}, (-16, -30, -112), size=88)


# The one-frame clips of data/anim/fparms.bfa (docs/ASSETS.md) and the holds they show. build.py writes them out: `python3 -B art/fparms/build.py clips`.
CLIPS = {"grip_rifle_r": "wpn_rifle/grip_r_off", "trigger_r": "wpn_rifle/grip_r", "grip_pistol_r": "wpn_pistol/grip_r", "support_guard_l": "wpn_rifle/grip_l", "support_cup_l": "wpn_pistol/grip_l", "support_foregrip_l": "att_grip/l", "hold_mag_l": "wpn_rifle_mag/l", "pinch_l": "eq_frag_pin/l",
         "open_l": "pose/open_l", "open_r": "pose/open_r", "grip_knife_r": "wpn_boxcutter/grip_r", "hold_frag_r": "eq_frag/r", "hold_phone_l": "eq_phone/l", "push_cart_l": "bar/l", "push_cart_r": "bar/r", "fist_l": "pose/fist_l"}


def gear(h):
    """Things from the belt, the knife, the bar of the shopping cart."""
    h.hold("eq_frag/r", "r", part("eq_frag"), [], (0, 4, 0), (-.94, 0, -.34), (.10, .10, -.99), POWER, {**ALLP, "palm": .9, "web": .7, "thumb3": .9, "ball": .4}, (5, -50, -76))
    h.hold("eq_frag_pin/l", "l", part("eq_frag_pin"), [], (-2, 0, 0), (.10, -.35, .93), (.93, -.08, -.10), dict(thumb=(10, 26, 24, 24, 34), index=(0, 30, 78, 46), middle=(0, 60, 88, 48), ring=(0, 68, 90, 50), pinky=(0, 70, 88, 50)), {"index2": .5}, (-26, -14, -124), size=80, targets=[("index_02", (0, -3, -12), (-2, 1, 0), 1.6)])
    for side, s in (("l", -1), ("r", 1)): h.hold(f"eq_claymore/{side}", side, part("eq_claymore"), [b for x in range(20, 112, 8) for b in slab("eq_claymore", x * s, 8)], (108 * s, 72, 4), (-.90 * s, .05, -.42), (-.22 * s, .26, -.94), dict(MAGH, index=(-2, 36, 34, 18), middle=(0, 38, 36, 20), ring=(1, 42, 38, 20), pinky=(3, 46, 40, 22)), {**ALLP, "palm": .6, "roots": .7, "thumb3": 1.2, "ball": .4}, (4, -27, -76), size=108)
    h.hold("eq_phone/l", "l", part("eq_phone"), [], (-8, 0, 14), (.12, .99, .05), (.60, .05, -.80), dict(thumb=(-10, 0, 6, 16, 22), index=(-2, 28, 48, 26), middle=(0, 32, 54, 30), ring=(1, 36, 56, 30), pinky=(3, 40, 56, 30)), {**ALLP, "palm": .7, "roots": .4, "thumb3": 1.2, "ball": .3}, (2, -22, -74))
    h.hold("eq_medkit/l", "l", part("eq_medkit"), [], (0, 190, 0), (0, -.99, .10), (.12, -.12, -.98), POWER, {**ALLP, "palm": .6, "roots": .6, "thumb3": .4}, (2, -31, -88), size=100)
    h.hold("fp_gauze/r", "r", part("fp_gauze"), [], (0, 0, 0), (-1, 0, 0), (0, 1, 0), dict(CHUCK, thumb=(2, 16, 20, 12, 20)), {"index3": 1.2, "index2": .4, "middle3": 1.2, "middle2": .4, "ring3": .7, "thumb3": 1.4}, (-8, -40, -114), size=84)
    h.hold("eq_drink/l", "l", part("eq_drink"), [], (0, 76, 0), (.94, 0, -.34), (-.02, .06, -.99), dict(POWER, index=(0, 38, 46, 25), middle=(0, 42, 50, 27), ring=(0, 46, 52, 28), pinky=(0, 48, 52, 28)), {**ALLP, "palm": .9, "web": .6, "thumb3": 1.0, "thumb2": .4}, (5, -48, -74))
    h.hold("eq_pills/l", "l", part("eq_pills"), [], (0, 38, 0), (.90, 0, -.42), (.10, .15, -.98), POWER, {**ALLP, "palm": .6, "web": .4, "thumb3": 1.1}, (4, -41, -80))
    m = BR.mesh("eq_sentry"); T = m["P"][m["F"]]; top = (T[:, :, 1].min(1) > 690) & (np.abs(T[:, :, 0]).max(1) < 24) & (T[:, :, 2].min(1) > -22) & (T[:, :, 2].max(1) < 136)          # the folded sentry gun by the handle on its back
    h.hold("eq_sentry/l", "l", [(m["P"], m["F"][top])], [(m["P"], m["F"][~top])], (0, 710, 56), (.40, -.91, .06), (.72, .24, -.65), POWER, {**ALLP, "web": 1.0, "palm": 1.3, "roots": .9, "thumb3": .8, "ball": .5}, (4, -34, -80), tries=64, size=104)
    for side, s in (("r", 1), ("l", -1)): h.hold("wpn_boxcutter/" + ("grip_r" if side == "r" else "l"), side, part("wpn_boxcutter"), [], (0, 0, 16), (-1.0 * s, .06, 0), (0, -.42, -.91), dict(POWER, thumb=(-10, 8, 30, 8, 14)), {**ALLP, "palm": .8, "thumb3": 1.0, "thumb2": .4, "ball": .4}, (5, -31, -82))
    h.hold("lever/l", "l", bar(19, 65, axis=1), [], (0, -6, 0), (.94, 0, -.34), (-.02, .06, -.99), POWER, {**ALLP, "palm": .9, "web": .6, "thumb3": 1.0, "thumb2": .4}, (5, -44, -74), size=100)          # the red grip of the breaker lever, from its middle, thumb up
    # the ladder (ladder() in art/map/upper_look.py), each thing from its middle: a rung, the flat side rail for sliding down, the round handrail above the floor. viewmodel_climb.cpp turns rung and handrail about their own axis until the wrist is straight
    flat = box((-6, -140, -27.5), (6, 140, 27.5))          # not longer than the space the solver looks at: what goes in at one side and out at the other one counts as hollow there
    for side, s in (("l", -1), ("r", 1)):
        h.hold(f"ladder_rung/{side}", side, bar(14.5, 95), [], (0, 0, 0), (0, -.93, -.36), (-.06 * s, .22, -.97), dict(POWER, thumb=(10, 26, 24, 22, 28)), {**ALLP, "palm": .8, "roots": .9, "thumb3": .9}, (2, -31, -88), size=92)
        h.hold(f"ladder_pipe/{side}", side, bar(19, 95, axis=1), [], (0, 0, 0), (-.94 * s, 0, -.34), (.02 * s, .06, -.99), POWER, {**ALLP, "palm": .9, "web": .6, "thumb3": 1.0, "thumb2": .4}, (5, -44, -74), size=100)
        h.hold(f"ladder_rail/{side}", side, flat, box((-80, -140, -15.5), (-6, 140, 15.5)) if s > 0 else box((6, -140, -15.5), (80, 140, 15.5)), (6 * s, 0, 2), (-.99 * s, 0, -.12), (-.04 * s, .10, -.99), dict(thumb=(4, 6, 14, 12, 14), index=(-2, 34, 52, 30), middle=(0, 36, 56, 32), ring=(1, 38, 56, 32), pinky=(3, 40, 54, 32)), {**ALLP, "palm": .8, "roots": .9, "thumb3": 1.4, "thumb2": .6, "ball": .4}, (6, -34, -64), tries=64, size=116)          # the rungs fly by between the rails: nothing of the hand may lie where they are
    for side, s in (("l", -1), ("r", 1)): h.hold(f"bar/{side}", side, bar(13.5, 95), [], (0, 0, 0), (0, -.93, -.36), (-.06 * s, .22, -.97), dict(POWER, thumb=(10, 26, 24, 22, 28)), {**ALLP, "palm": .8, "roots": .8, "thumb3": .8}, (2, -31, -88), size=92)


POSES = {                  # hands that hold nothing: only the fingers count
    "relaxed": dict(thumb=(0, 0, 0, 12, 18), index=(-3, 18, 30, 17), middle=(-1, 24, 34, 19), ring=(2, 29, 38, 21), pinky=(6, 33, 38, 21)),
    "open": dict(thumb=(-18, -6, 0, 4, 4), index=(-6, 6, 12, 6), middle=(-1, 6, 12, 6), ring=(4, 8, 14, 7), pinky=(10, 10, 15, 8)),
    "press": dict(thumb=(-14, -8, 0, 2, 0), index=(-3, 2, 6, 3), middle=(0, 2, 6, 3), ring=(2, 3, 6, 3), pinky=(6, 5, 8, 4)),
    "point": dict(thumb=(12, 18, 16, 26, 30), index=(0, 12, 16, 8), middle=(0, 66, 86, 48), ring=(0, 72, 88, 48), pinky=(0, 74, 86, 48)),
    "fist": FIST, "slap": dict(thumb=(4, 6, 0, 8, 10), index=(0, 6, 10, 5), middle=(0, 6, 10, 5), ring=(0, 7, 11, 6), pinky=(1, 8, 12, 6))}
def poses(h):
    for n, q in POSES.items():
        for side in "lr": h.data["grasps"][f"pose/{n}_{side}"] = dict(side=side, p=[0, 0, 0], r=[0, 0, 0, 1], q=[float(v) for v in R.pack(q)], gap=0)
    h.data["clips"] = CLIPS
    json.dump(h.data, open(OUT + ".new", "w"), separators=(",", ":")); os.replace(OUT + ".new", OUT)


if __name__ == "__main__":
    t = time.time(); h = Holds(); poses(h); guns(h); mags(h); moving(h); launchers(h); new_guns(h); more_guns(h); last_guns(h); gear(h); print("holds", len(h.data["grasps"]), "in", round(time.time() - t), "s")

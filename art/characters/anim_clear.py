"""Keeps guns and arms out of the body. The clips say where the gun and the hands are; this step looks at the finished mesh (plain, and with a vest) and
pushes the gun out of chest, head and legs and swings the elbows clear, smoothly over time. Called by anim_clips.poses(); the results are kept in base_src/anim_clear.npz.
Body, winding() and depth() are also what anim_touch.py measures with."""
import os, sys, struct, hashlib
import numpy as np, numba as nb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_rig as R, anim_core as A
_G2B = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]); C = np.eye(4); C[:3, :3] = _G2B.T; Ci = C.T                      # Blender axes -> game axes and back
ARM = ("forearm", "hand", "fingers", "thumb")
PAIRS = [("arm_l", "torso"), ("arm_r", "torso"), ("gun", "torso"), ("gun", "head"), ("arm_l", "leg_l"), ("arm_l", "leg_r"), ("arm_r", "leg_r"), ("arm_r", "leg_l"), ("arm_l", "arm_r"), ("arm_l", "head"), ("arm_r", "head"), ("leg_l", "leg_r"), ("gun", "leg_l"), ("gun", "leg_r")]


@nb.njit(cache=True, fastmath=True)
def winding(P, T):
    """Generalized winding number of the triangles around every point (about 1 inside, 0 outside, also where the shell has holes)."""
    o = np.zeros(len(P))
    for i in range(len(P)):
        s = 0.; px, py, pz = P[i]
        for t in range(len(T)):
            ax, ay, az = T[t, 0, 0] - px, T[t, 0, 1] - py, T[t, 0, 2] - pz; bx, by, bz = T[t, 1, 0] - px, T[t, 1, 1] - py, T[t, 1, 2] - pz; cx, cy, cz = T[t, 2, 0] - px, T[t, 2, 1] - py, T[t, 2, 2] - pz
            a, b, c = np.sqrt(ax * ax + ay * ay + az * az), np.sqrt(bx * bx + by * by + bz * bz), np.sqrt(cx * cx + cy * cy + cz * cz)
            s += np.arctan2(ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx), a * b * c + (ax * bx + ay * by + az * bz) * c + (ax * cx + ay * cy + az * cz) * b + (bx * cx + by * cy + bz * cz) * a)
        o[i] = s / (2 * np.pi)
    return o


@nb.njit(cache=True, fastmath=True)
def depth(P, T):
    """Distance of every point to the nearest triangle."""
    o = np.zeros(len(P))
    for i in range(len(P)):
        m = 1e9
        for t in range(len(T)):
            ax, ay, az = T[t, 0]; abx, aby, abz = T[t, 1, 0] - ax, T[t, 1, 1] - ay, T[t, 1, 2] - az; acx, acy, acz = T[t, 2, 0] - ax, T[t, 2, 1] - ay, T[t, 2, 2] - az; x, y, z = P[i, 0] - ax, P[i, 1] - ay, P[i, 2] - az
            d1, d2 = abx * x + aby * y + abz * z, acx * x + acy * y + acz * z; e, f, g = abx * abx + aby * aby + abz * abz, abx * acx + aby * acy + abz * acz, acx * acx + acy * acy + acz * acz
            d3, d4, d5, d6 = d1 - e, d2 - f, d1 - f, d2 - g; va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2; v = w = 0.
            if d1 <= 0 and d2 <= 0: pass
            elif d3 >= 0 and d4 <= d3: v = 1.
            elif vc <= 0 and d1 >= 0 and d3 <= 0: v = d1 / (d1 - d3)
            elif d6 >= 0 and d5 <= d6: w = 1.
            elif vb <= 0 and d2 >= 0 and d6 <= 0: w = d2 / (d2 - d6)
            elif va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0: w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); v = 1 - w
            else: k = 1 / (va + vb + vc); v = vb * k; w = vc * k
            d = (x - abx * v - acx * w) ** 2 + (y - aby * v - acy * w) ** 2 + (z - abz * v - acz * w) ** 2
            if d < m: m = d
        o[i] = np.sqrt(m)
    return o


class Body:
    """The finest level of a character mesh, cut into parts by the bones that lead."""
    def __init__(s, mesh="chr_base_tac", gun="wpn_rifle_world", lod=0):
        B = _files(); m = B.load(f"{B.ROOT}/data/mesh/{mesh}.bfm"); f0, n0, _ = m["L"][min(lod, len(m["L"]) - 1)]; s.bones = B.bones(); names = [None] * len(s.bones)
        for n, (i, _) in s.bones.items(): names[i] = n
        s.names = names; F = np.concatenate([m["I"][a:a + c] for a, c, _ in m["S"][f0:f0 + n0]]).reshape(-1, 3).astype(np.int64); u = np.unique(F); back = np.zeros(len(m["V"]), np.int64); back[u] = np.arange(len(u)); s.F = back[F]
        s.p = np.c_[m["V"]["p"][u].astype(float), np.ones(len(u))]; W_ = m["W"][u]; s.bi = W_[:, :4].astype(int); s.bw = W_[:, 4:] / W_[:, 4:].sum(1, keepdims=True).astype(float); lead = np.array(names)[s.bi[np.arange(len(u)), W_[:, 4:].argmax(1)]]
        R0 = {n: s.bones[n][1][:3, 3] for n in names}; part = np.full(len(u), "torso", object)
        for i, n in enumerate(lead):
            side = n[-2:] if n[-2:] in ("_l", "_r") else ""
            if n in ("head", "neck"): part[i] = "head"
            elif n.startswith(ARM): part[i] = "arm" + side
            elif n.startswith("upperarm"): part[i] = "arm" + side if np.linalg.norm(s.p[i, :3] - R0[n]) > .15 else "shoulder" + side      # the shoulder belongs to the chest and is left out
            elif n.startswith(("calf", "foot", "toe")): part[i] = "leg" + side
            elif n.startswith("thigh"): part[i] = "leg" + side if s.p[i, 1] < .74 else "hip" + side
        s.part = part; tp = part[s.F]; s.tri = {k: s.F[(tp == k).sum(1) >= 2] for k in ("head", "arm_l", "arm_r", "leg_l", "leg_r")}
        s.tri["torso"] = s.F[np.isin(tp.astype(str), ("torso", "shoulder_l", "shoulder_r", "hip_l", "hip_r")).sum(1) >= 2]; s.idx = {k: np.nonzero(part == k)[0] for k in ("arm_l", "arm_r", "leg_l", "leg_r", "head")}
        g = B.load(f"{B.ROOT}/data/mesh/{gun}.bfm"); f, n, _ = g["L"][min(1 + lod, len(g["L"]) - 1)]; k = np.unique(np.concatenate([g["I"][a:a + c] for a, c, _ in g["S"][f:f + n]])); s.gun = np.c_[g["V"]["p"][k].astype(float), np.ones(len(k))]

    def pose(s, M):
        """World positions in the game's axes from the matrices of one frame (Blender axes, as clip_from_file gives them)."""
        L = np.zeros((len(s.names), 4, 4))
        for n, (i, R0) in s.bones.items(): L[i] = C @ M[n] @ Ci @ np.linalg.inv(R0)
        return np.einsum("nk,nkij,nj->ni", s.bw, L[s.bi], s.p)[:, :3], (s.gun @ (C @ M["weapon"] @ Ci).T)[:, :3]

    def check(s, M, gun=True, pairs=PAIRS):
        """{(part, other part): (points inside, depth in mm)} for one frame."""
        P, G = s.pose(M); out = {}
        for a, b in pairs:
            if a == "gun" and not gun: continue
            q = G if a == "gun" else P[s.idx[a]]; T = P[s.tri[b]]; lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); q = q[((q > lo) & (q < hi)).all(1)]
            if not len(q): continue
            q = q[np.abs(winding(q, T)) > .5]
            if len(q): out[a, b] = (len(q), depth(q, T).max() * 1000)
        return out


def _files(): import base_render as B; return B


# ================================================================ quick distances for one moment
class Near:
    """Signed distance to a surface (negative inside) from evenly spread samples; also the way out."""
    def __init__(s, tri, rough, step=.008):
        s.rough = rough; s.lo, s.hi = rough.reshape(-1, 3).min(0), rough.reshape(-1, 3).max(0)                                                 # few triangles that decide what is inside, away from the surface
        a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]; N = np.cross(b - a, c - a); ar = np.linalg.norm(N, axis=1) / 2; k = ar > 1e-9; a, b, c, N, ar = a[k], b[k], c[k], N[k] / (2 * ar[k, None]), ar[k]
        t = np.repeat(np.arange(len(a)), np.maximum(1, np.ceil(ar / step ** 2)).astype(int)); u, v = np.random.default_rng(0).random((2, len(t))); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
        from scipy.spatial import cKDTree
        s.q = a[t] + (b - a)[t] * u[:, None] + (c - a)[t] * v[:, None]; s.n = N[t]; s.tree = cKDTree(s.q)

    def __call__(s, P, way=False):
        d, i = s.tree.query(P, k=3); w = 1 / (d + 1e-4) ** 2; e = (((P[:, None] - s.q[i]) * s.n[i]).sum(-1) * w).sum(1); r = d[:, 0].copy(); close = r < .012; r[close & (e < 0)] *= -1
        j = np.nonzero(~close & (r < .15) & ((P > s.lo) & (P < s.hi)).all(1))[0]
        if len(j): r[j[np.abs(winding(P[j], s.rough)) > .5]] *= -1
        if not way: return r
        o = (s.q[i[:, 0]] - P) * np.where(r < 0, 1, -1)[:, None]; return r, o / np.maximum(np.linalg.norm(o, axis=1), 1e-9)[:, None]


_bodies = {}


def body(mesh):
    if mesh not in _bodies:
        b = _bodies[mesh] = Body(mesh, lod=1); lead = np.array(b.names)[b.bi[np.arange(len(b.p)), b.bw.argmax(1)]]; b.take = {}; b.far = Body(mesh, lod=2)
        for s in "lr": i = b.idx["arm_" + s]; i = i[np.linspace(0, len(i) - 1, min(len(i), 110)).astype(int)]; b.take[s] = (i, np.array([n.startswith("upperarm") for n in lead[i]]))
        b.few = b.gun[_spread(b.gun[:, :3], 300)]; b.soft = np.where(b.few[:, 2] > .20, BUTT_IN, GUN_IN); b.inv = [np.linalg.inv(b.bones[n][1]) for n in b.names]
    return _bodies[mesh]


def _spread(p, n):
    """n points that are as far from each other as possible, so that no part of the gun is forgotten."""
    d = np.linalg.norm(p - p[0], axis=1); o = [0]
    for _ in range(n - 1): j = d.argmax(); o.append(j); d = np.minimum(d, np.linalg.norm(p - p[j], axis=1))
    return np.array(o)


def skin(b, M, idx):
    """Game-space positions of some points of the mesh."""
    L = np.stack([C @ M[n] @ Ci @ b.inv[i] for i, n in enumerate(b.names)]); return np.einsum("nk,nkij,nj->ni", b.bw[idx], L[b.bi[idx]], b.p[idx])[:, :3]


VEST = "fit_assault_a"                                                             # bulkiest usual outfit; its chest is only an extra wish, not a must
GUN_IN, BUTT_IN, UP_IN, LOW_IN, VEST_IN = .010, .028, .016, .002, .012            # how far gun, stock, upper arm, forearm and hand may sink in (cloth and shoulder give way), and how much of the vest is ignored
TURNS = np.arange(-40., 81., 10.)
PARTS = ("torso", "head", "leg_l", "leg_r")


class Moment:
    """What stands still while the arms are placed: chest, head and legs, plain and with a vest."""
    def __init__(s, M):
        b = body("chr_base_tac"); s.all = s._near(b, M, PARTS); s.vest = s._near(body(VEST), M, ("torso",)) if os.path.exists(f"{_files().ROOT}/data/mesh/{VEST}.bfm") else None

    def _near(s, b, M, parts):
        P, _ = b.pose(M); Q, _ = b.far.pose(M); return Near(np.concatenate([P[b.tri[k]] for k in parts]), np.concatenate([Q[b.far.tri[k]] for k in parts]))


# ================================================================ the gun
CELL = .030
SHIFTS = np.stack(np.meshgrid(np.arange(-.06, .151, .03), np.arange(-.03, .181, .03), np.arange(-.09, .121, .03), indexing="ij"), -1).reshape(-1, 3)
FRONT, REACH = .065, .530                                                         # the stock of a held rifle stays this far ahead of the chest joint; the hands stay within this distance of the shoulders


def gun_points(p): return (body("chr_base_tac").few @ (C @ A.spaces(p)["gun"] @ Ci).T)[:, :3]


def plan_gun(Q, F, idx, loop, front):
    """One way for the gun through the whole clip: per moment the shift (chest space) that keeps it out of the body and the arms, without jumping from one side to the other."""
    from scipy.ndimage import map_coordinates
    cost = []; back = "gun" in A.spaces(Q[0]) and (np.linalg.inv(A.spaces(Q[0])["chest"]) @ A.spaces(Q[0])["gun"])[1, 3] < 0; Z = SHIFTS * (1, -1, 1) if back else SHIFTS
    for q, f in zip(Q, F):
        S = A.spaces(q)
        if "gun" not in S: cost.append(np.zeros(len(Z))); continue
        ch = S["chest"]; t = (gun_points(q) @ _G2B.T - ch[:3, 3]) @ ch[:3, :3]; t = t[None] + Z[:, None]                                         # points of the gun in chest space, shifted in every way
        lo = t.min((0, 1)) - CELL; n = np.ceil((t.max((0, 1)) - lo) / CELL).astype(int) + 2; X = np.stack(np.meshgrid(*(l + CELL * np.arange(k) for l, k in zip(lo, n)), indexing="ij"), -1).reshape(-1, 3)
        d = f.all((X @ ch[:3, :3].T + ch[:3, 3]) @ _G2B).reshape(n); v = map_coordinates(d, ((t - lo) / CELL).reshape(-1, 3).T, order=1, mode="nearest").reshape(t.shape[:2])
        x = np.maximum(0, -body("chr_base_tac").soft - v) / .010; c = x.max(1) ** 2 + 6 * (x ** 2).mean(1)
        if q.gun is not None:
            if front: e = (np.linalg.inv(ch) @ S["gun"] @ np.append(R.RIFLE["butt"], 1))[:3] + Z; c = c + .6 * (np.clip(FRONT - e[:, 1], 0, .06) / .010) ** 2 * ((e[:, 0] > .09) & (e[:, 2] > -.26) & (e[:, 2] < .20))
            M = A.solve(q); hold = A.resolve(q, "l", "guard").pos; hands = [("r", M["hand_r"][:3, 3])] + ([("l", M["hand_l"][:3, 3])] if np.linalg.norm(hold - M["hand_l"][:3, 3]) < .04 else [])
            for s, h in hands: c = c + (np.clip(np.linalg.norm(h - M["upperarm_" + s][:3, 3] + Z @ ch[:3, :3].T, axis=1) - REACH, 0, .2) / .012) ** 2
        cost.append(c)
    cost = np.array(cost) + .8 * (np.linalg.norm(Z, axis=1) / .06) ** 2; n = len(cost); D2 = ((Z[:, None] - Z[None]) ** 2).sum(-1); step = np.diff(idx).astype(float)
    if loop: cost = np.concatenate([cost[:-1]] * 3); step = np.concatenate([step] * 3)[:len(cost) - 1]
    c = cost[0].copy(); prev = []
    for q, h in zip(cost[1:], step): m = c[None] + D2 / (.035 ** 2 * h); k = m.argmin(1); prev.append(k); c = m[np.arange(len(k)), k] + q
    j = c.argmin(); o = [j]
    for k in prev[::-1]: j = k[j]; o.append(j)
    o = Z[np.array(o[::-1])]
    return np.concatenate([o[n - 1:2 * (n - 1)], o[n - 1:n]]) if loop else o


def push_gun(p, F, s, steps=8):
    """What is still missing after the shift s: a small further one (chest space) out of the body, for a held gun never backward."""
    ch = A.spaces(p)["chest"][:3, :3]; G = gun_points(p) + (ch @ s) @ _G2B; t = np.zeros(3)
    for _ in range(steps):
        d, w = F.all(G + (ch @ t) @ _G2B, True); v = -body("chr_base_tac").soft - d; j = v.argmax()
        if v[j] < .001: break
        o = ch.T @ (_G2B @ w[j]); o[1] = max(o[1], 0) if p.gun is not None else o[1]; t = t + o * v[j] * 1.05
    return t * min(1, .020 / max(np.linalg.norm(t), 1e-9))


# ================================================================ the elbows
def arm_cost(p, F, side, turn):
    b = body("chr_base_tac"); i, up = b.take[side]; keep = p.turn; p.turn = dict(keep); p.turn[side] += turn; info = {}; M = A.solve(p, info); p.turn = keep; q = skin(b, M, i); d = F.all(q); x = np.maximum(0, np.where(up, -UP_IN, -LOW_IN) - d) / .010; c = x.max() ** 2 + 4 * (x ** 2).mean(); raw = x.max()
    if F.vest is not None: x = np.maximum(0, -VEST_IN - UP_IN * up - F.vest(q)) / .030; c += x.max() ** 2 + 2 * (x ** 2).mean()
    tw, wr = info["twist_" + side][0], info["wrist_" + side][0]; return c + .5 * (max(0, abs(tw) - 95) / 15) ** 2 + (turn / 45.) ** 2, raw


def _path(cost, loop):
    """Cheapest row of turns over time that does not swing around (dynamic programming)."""
    n = len(cost); Q = np.concatenate([cost] * 3) if loop else cost; J = ((TURNS[:, None] - TURNS[None]) / 14.) ** 2; c = Q[0].copy(); prev = []
    for q in Q[1:]: m = c[None] + J; k = m.argmin(1); prev.append(k); c = m[np.arange(len(k)), k] + q
    j = c.argmin(); o = [j]
    for k in prev[::-1]: j = k[j]; o.append(j)
    o = TURNS[np.array(o[::-1])]; return o[n:2 * n] if loop else o


def _smooth(x, sigma, loop):
    n = len(x); r = int(3 * sigma) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum(); y = np.concatenate([x[-1 - r:-1], x, x[1:1 + r]]) if loop else np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)]); return np.stack([np.convolve(y[:, j], k, "valid") for j in range(x.shape[1])], 1)


def measure(P, loop, rifle, front, apply):
    """-> (shift of the gun in chest space, one row per frame; turn of the elbows left and right in degrees). apply(shift) gives the poses of the clip with the gun shifted."""
    n = len(P); every = np.arange(n); shift = np.zeros((n, 3)); turn = np.zeros((n, 2)); some = np.unique(np.r_[np.arange(0, n, 2 if n <= 60 else int(np.ceil(n / 30))), n - 1]); fine = some if loop or n > 100 else every
    moments = {}; lerp = lambda v, idx: np.stack([np.interp(every, idx, v[:, j]) for j in range(v.shape[1])], 1)

    def at(i):
        if i not in moments: moments[i] = Moment(A.solve(P[i]))
        return moments[i]
    if rifle:
        F = [at(i) for i in fine]; Q = [P[i] for i in fine]; o = plan_gun(Q, F, fine, loop, front)
        if np.any(o): shift = _smooth(lerp(o, fine), .9, loop)
        for k in range(4):
            s = np.array([push_gun(q, f, shift[i]) if "gun" in A.spaces(q) else np.zeros(3) for q, f, i in zip(Q, F, fine)])
            if np.abs(s).max() < .003: break
            shift = shift + _smooth(lerp(s, fine), .75, loop)
    P = apply(shift) if np.any(shift) else P; Q = [clone(P[i]) for i in some]; F = [at(i) for i in some]
    for k, side in enumerate("lr"):
        was = [arm_cost(q, f, side, 0.) for q, f in zip(Q, F)]
        if max(w[1] for w in was) < .35: continue
        way = _smooth(lerp(_path(np.array([[arm_cost(q, f, side, a)[0] for a in TURNS] for q, f in zip(Q, F)]), loop)[:, None], some), 1.8, loop)[:, 0]
        if sum(arm_cost(q, f, side, way[i])[0] for q, f, i in zip(Q, F, some)) < .97 * sum(w[0] for w in was): turn[:, k] = way
    return shift, turn


def clone(p): import copy; q = copy.copy(p); q.feet = dict(p.feet); q.turn = dict(p.turn); q._sp = None; return q


def moved(p, s):
    """The pose with its gun moved by s (chest space). Only right where the hands hang on the gun (guard, grip) and are not already worked out."""
    if not np.any(s): return p
    q = clone(p); S = A.spaces(p); g = S["gun"].copy(); g[:3, 3] += S["chest"][:3, :3] @ s
    if p.gun is not None: q.gun = g
    else: q.gun_free = g
    return q


STORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "base_src", "anim_clear.npz"); _store = None


def clear(name, P, loop, rifle=True, front=True, apply=None):
    """The poses of a clip with gun (rifles only) and elbows moved out of the body. apply(shift): the clip made once more with the gun shifted, see anim_clips.poses()."""
    global _store
    if _store is None: _store = dict(np.load(STORE)) if os.path.exists(STORE) else {}
    apply = apply or (lambda shift: [moved(p, s) for p, s in zip(P, shift)]); m = [A.solve(P[i]) for i in np.linspace(0, len(P) - 1, 9).round().astype(int)]
    key = np.frombuffer(hashlib.blake2b(np.round(np.array([[M[b][:3] for b in sorted(M)] for M in m]), 3).tobytes() + repr((GUN_IN, BUTT_IN, UP_IN, LOW_IN, VEST_IN, FRONT, REACH, len(P), rifle, front, 7)).encode(), digest_size=8).digest(), np.uint8)
    if not (name + ":key" in _store and np.array_equal(_store[name + ":key"], key)):
        shift, turn = measure(P, loop, rifle, front, apply); _store = {**_store, **(dict(np.load(STORE)) if os.path.exists(STORE) else {})}; _store.update({name + ":key": key, name + ":gun": shift.astype(np.float32), name + ":arm": turn.astype(np.float32)}); tmp = f"{STORE}.{os.getpid()}.npz"; np.savez_compressed(tmp, **_store); os.replace(tmp, STORE)
    shift, turn = _store[name + ":gun"].astype(float), _store[name + ":arm"].astype(float); out = []
    for p, t in zip(apply(shift) if np.any(shift) else P, turn): q = clone(p); q.turn = dict(l=p.turn["l"] + t[0], r=p.turn["r"] + t[1]); out.append(q)
    if loop: out[-1] = out[0]
    return out

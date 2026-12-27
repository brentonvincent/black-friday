"""Do the glow strips and the straps of the knee pads stay on top of the cloth when the players move? A friend is recognized by his strips, so none may sink in.
    ~/gen3d/.venv/bin/python -B art/characters/gear_p_kit/hidden.py [1] [2] [3] [4]          no graphics card needed
Prints for every player, part and pose how many percent of the part have something less than 2 cm above them, exit 1 above the limit.
Shoulder strips always show 15 to 30: that is their underside, which lies on the plate carrier."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import gp_work, numpy as np, anim_view as AV, gear_check as GC, rays                                 # gp_work first: it says where numba may write
POSES = (("idle_rifle", .3), ("walk_f", .3), ("run_f", .12), ("sprint_f", .15), ("aim_rifle", .3), ("aim_pistol", .3), ("crouch_idle", .3), ("crouch_walk", .3), ("revive_helper", .9), ("revive_friend", .9), ("downed_idle", .5))
LIMIT = {"strip": .35, "strap": .30}; LEG = (.121, .010); SPOTS = np.array([[.6, .2, .2], [.2, .6, .2], [.2, .2, .6], [1 / 3] * 3])         # four places on every triangle


def matrices(clip, t):
    c = CLIPS[clip]; k = c["keys"][int(round(t * c["fps"])) % c["frames"]]; G = []
    for b, up in enumerate(PARENT): L = np.eye(4); L[:3, :3] = AV.quat_m(k["r"][b] / 32767.); L[:3, 3] = k["t"][b]; G.append(L if up < 0 else G[up] @ L)
    return np.stack([g @ i for g, i in zip(G, INV)])


def moved(m, M):
    """All points of the nearest level in a pose: x right, y front, z up."""
    X = m["P"] @ AV.G2B; return np.einsum("nk,nkij,nj->ni", m["W"], M[m["J"]], np.c_[X, np.ones(len(X))])[:, :3] @ AV.G2B.T


def normals(V, F): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); l = np.linalg.norm(n, axis=1); return n / np.maximum(l, 1e-12)[:, None], l


def pieces(V, F):
    """Triangles that hang together."""
    _, q = np.unique(np.round(V[F].reshape(-1, 3) * 1e5).astype(np.int64), axis=0, return_inverse=True); q = q.reshape(-1, 3); up = np.arange(q.max() + 1)
    def root(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for f in q: a, b, c = (root(x) for x in f); up[b] = a; up[root(c)] = a
    r = np.array([root(f[0]) for f in q]); return [np.flatnonzero(r == x) for x in np.unique(r)]


def parts(m, mat):
    """[(kind, name, triangles)] of everything that has to stay visible. Of an open strap only the side that looks away from the leg."""
    V, out = m["P"], []
    for kind in ("strip", "gear"):
        of = np.flatnonzero([kind in x for x in mat])
        for f in pieces(V, m["T"][of]) if len(of) else []:
            F = m["T"][of[f]]; lo, hi = V[F].reshape(-1, 3).min(0), V[F].reshape(-1, 3).max(0); c = (lo + hi) / 2; side = "" if abs(c[0]) < .05 else " right" if c[0] > 0 else " left"
            if kind == "strip": out.append(("strip", "knee" if c[2] < .8 else "back" if c[1] < -.12 else "shoulder" + side if side else "scarf", F))
            elif side and lo[2] > .38 and hi[2] < .64 and hi[2] - lo[2] < .045: d = V[F].mean(1)[:, :2] - (np.sign(c[0]) * LEG[0], LEG[1]); out.append(("strap", ("upper" if c[2] > .51 else "lower") + side, F[(normals(V, F)[0][:, :2] * d).sum(1) > .3 * np.linalg.norm(d, axis=1)]))
    return out


if __name__ == "__main__":
    _, PARENT, INV, _, CLIPS = AV.load_bfa("human"); bad = 0
    for k in [int(x) for x in sys.argv[1:] if x.isdigit()] or (1, 2, 3, 4):
        path = f"{ROOT}/data/mesh/fit_player_{k}.bfm"; m = AV.load_bfm(path); mat = GC.load(path)[2]; ps = parts(m, mat); below = {"strip": m["T"][[("strip" not in x) for x in mat]], "strap": m["T"][[("trousers" in x) for x in mat]]}; print(f"player_{k}: " + ", ".join(f"{a} {b}" for a, b, _ in ps))
        for clip, t in POSES:
            V = moved(m, matrices(clip, t)); R = {a: rays.Rays(V, below[a]) for a in {p[0] for p in ps}}; h = []
            for a, _, F in ps: n, l = normals(V, F); D = np.repeat(n[:, None], 4, 1).reshape(-1, 3); hit = R[a].cast(np.einsum("sj,fjk->fsk", SPOTS, V[F]).reshape(-1, 3) + D * 1e-4, D, .020)[1] >= 0; h.append((hit.reshape(-1, 4).mean(1) * l).sum() / l.sum())
            over = [x > LIMIT[p[0]] for x, p in zip(h, ps)]; bad += sum(over); print(f"  {clip:14s}" + " ".join(f"{100 * x:4.0f}{'!' if o else ' '}" for x, o in zip(h, over)))
    print("[hidden]", f"{bad} places marked with ! lie under the cloth" if bad else "everything is on top"); sys.exit(1 if bad else 0)

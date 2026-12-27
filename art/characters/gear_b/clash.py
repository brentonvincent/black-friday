"""gear_b: do arms, legs, head or the gun cut through the armor while a clip plays? Helper Python, no graphics card.
    ~/gen3d/.venv/bin/python -B art/characters/gear_b/clash.py fit_heavy_a heavy_walk,heavy_fire,stagger [--with wpn_lmg:weapon] [--step .1] [--limit 15]
Every triangle belongs to the limb of its strongest bone. Where an edge of one limb passes through a triangle of another one, the depth is how far the shorter end reaches behind it (mm).
Crossings that are already there in the rest pose (a sleeve that starts below a shoulder cap) do not count. Prints the worst places per clip: time, limbs, depth, height above the floor."""
import sys, numpy as np, numba as nb
import look as L
R, AV = L.R, L.AV
LIMB = {}
for n in R.NAMES:
    s = "r" if n.endswith("_r") else "l" if n.endswith("_l") else ""
    LIMB[n] = "upper arm " + s if n.startswith(("upperarm", "clavicle")) else "forearm " + s if s and n.split("_")[0] in ("forearm", "hand", "thumb", "index", "middle", "ring", "pinky", "finger", "prop", "weapon") or n.startswith("fingers") else "thigh " + s if n.startswith("thigh") else "shin " + s if n.startswith("calf") else "foot " + s if n.startswith(("foot", "toe", "ball")) else "head" if n in ("head", "neck", "jaw") or n.startswith("eye") else "torso"
SKIP = {("upper arm", "torso"), ("thigh", "torso"), ("head", "torso"), ("forearm", "upper arm"), ("shin", "thigh"), ("foot", "shin")}      # neighbours at a joint: tested only away from the joint


@nb.njit(cache=True, fastmath=True)
def _seg(p, q, a, b, c):
    d = q - p; e1 = b - a; e2 = c - a; h = np.cross(d, e2); det = np.dot(e1, h)
    if abs(det) < 1e-14: return -1.
    f = 1 / det; s = p - a; u = f * np.dot(s, h)
    if u < 0 or u > 1: return -1.
    k = np.cross(s, e1); v = f * np.dot(d, k)
    if v < 0 or u + v > 1: return -1.
    t = f * np.dot(e2, k)
    return t if 0 <= t <= 1 else -1.


@nb.njit(cache=True, fastmath=True)
def cross(A, B, cap):
    """A, B: (n, 3, 3) triangles. Pairs whose edges pass through each other: index in A, in B, depth in m."""
    out = np.empty((cap, 3)); n = 0; lo = np.empty((len(B), 3)); hi = np.empty((len(B), 3))
    for j in range(len(B)):
        for k in range(3): lo[j, k] = min(B[j, 0, k], B[j, 1, k], B[j, 2, k]); hi[j, k] = max(B[j, 0, k], B[j, 1, k], B[j, 2, k])
    for i in range(len(A)):
        a0 = min(A[i, 0, 0], A[i, 1, 0], A[i, 2, 0]); a1 = max(A[i, 0, 0], A[i, 1, 0], A[i, 2, 0]); b0 = min(A[i, 0, 1], A[i, 1, 1], A[i, 2, 1]); b1 = max(A[i, 0, 1], A[i, 1, 1], A[i, 2, 1]); c0 = min(A[i, 0, 2], A[i, 1, 2], A[i, 2, 2]); c1 = max(A[i, 0, 2], A[i, 1, 2], A[i, 2, 2])
        for j in range(len(B)):
            if a0 > hi[j, 0] or a1 < lo[j, 0] or b0 > hi[j, 1] or b1 < lo[j, 1] or c0 > hi[j, 2] or c1 < lo[j, 2]: continue
            best = 0.
            for S, T in ((A[i], B[j]), (B[j], A[i])):
                nn = np.cross(T[1] - T[0], T[2] - T[0]); ln = np.sqrt(np.dot(nn, nn))
                if ln < 1e-12: continue
                for k in range(3):
                    p, q = S[k], S[(k + 1) % 3]
                    if _seg(p, q, T[0], T[1], T[2]) >= 0: best = max(best, min(abs(np.dot(p - T[0], nn)), abs(np.dot(q - T[0], nn))) / ln)
            if best > 0 and n < cap: out[n, 0] = i; out[n, 1] = j; out[n, 2] = best; n += 1
    return out[:n]


def groups(m):
    d = m["J"][np.arange(len(m["J"])), m["W"].argmax(1)]; l = np.array([LIMB[R.NAMES[k]] for k in range(len(R.NAMES))]); g = l[d[m["T"]]][:, 0].astype("<U12")
    w = lambda n: np.where(m["J"] == R.NAMES.index(n), m["W"], 0).sum(1); c = (w("weapon") > 0) | ((w("forearm_r") > 0) & (w("spine_03") + w("pelvis") > 0) & (w("upperarm_r") == 0)); g[c[m["T"]].all(1)] = "chute"; return g      # the Heavy's feed chute runs to the gun on purpose


def pairs(names):
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]: out.append((a, b))
    return out


def test(name, clips, extra=(), step=.1, limit=15., show=6):
    m = L.load(name); g = groups(m); names = sorted(set(g)); X0 = {n: R.REST[n] for n in R.NAMES}; gun = [(L.load(n), b) for n, b in extra]; res = {}
    base = lambda x: " ".join(w for w in x.split() if w not in ("r", "l"))
    J = {"upper arm": "upperarm", "thigh": "thigh", "head": "neck", "forearm": "forearm", "shin": "calf", "foot": "foot"}
    def tris(X):
        P = L.pose(m, X)[0][m["T"]]; out = {k: P[g == k] for k in names}
        for q, b in gun: out["gun"] = L.pose(q, X[b])[0][q["T"]]
        return out
    def hits(X, known=None):
        T = tris(X); out = []; ks = names + (["gun"] if gun else [])
        for a, b in pairs(ks):
            near = (base(a), base(b)) in SKIP or (base(b), base(a)) in SKIP
            if "chute" in (a, b) and ("gun" in (a, b) or "forearm r" in (a, b)): continue
            if a == "gun" or b == "gun":
                if "forearm" in a or "forearm" in b: continue
            c = cross(T[a], T[b], 60000)
            if not len(c): continue
            ce = T[a][c[:, 0].astype(int)].mean(1)
            if near:
                lim = a if base(a) in J and ((base(a), base(b)) in SKIP) else b; n = J[base(lim)] + ("_" + lim.split()[-1] if lim.split()[-1] in "rl" else ""); o = np.asarray(X[n])[:3, 3]; k = np.linalg.norm(ce - o, axis=1) > (.20 if base(lim) != "foot" else .16)
                c, ce = c[k], ce[k]
            for q, e in zip(c, ce):
                key = (a, b, int(q[0]), int(q[1]))
                if known is None or key not in known: out.append((q[2] * 1000, a, b, e, key))
        return out
    rest = {h[4] for h in hits(X0)}; print(f"[clash] {name}: {len(m['T'])} triangles, {len(rest)} crossings in the rest pose are left out")
    for cl in clips:
        fr, c = L.clip(cl)
        worst = {}
        for i in range(0, len(fr), max(1, int(round(step * 30)))):
            for d, a, b, e, _ in hits(fr[i], rest):
                w = worst.setdefault((a, b), [0, None, None, 0, i]); w[3] += d > limit
                if d > w[0]: w[0], w[1], w[2] = d, i / 30, e
        k = sorted(worst.items(), key=lambda q: -q[1][0]); res[cl] = k[0][1][0] if k else 0.
        print(f"[clash]   {cl}: " + ("; ".join(f"{a} / {b} {w[0]:.0f} mm at {w[1]:.1f} s, height {w[2][2]:.2f}, side {w[2][0]:+.2f}, front {w[2][1]:+.2f} ({w[3]} over {limit:.0f} mm)" for (a, b), w in k[:show]) or "nothing"), flush=True)
    return res


def main():
    a = sys.argv[1:]; opt = {}; pos = []
    while a: x = a.pop(0); (opt.__setitem__(x[2:], a.pop(0)) if x.startswith("--") else pos.append(x))
    for n in pos[0].split(","): test(n, pos[1].split(","), [tuple(x.split(":")) for x in opt["with"].split(",")] if "with" in opt else (), float(opt.get("step", .1)), float(opt.get("limit", 15)))


if __name__ == "__main__": main()

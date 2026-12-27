"""Black Friday - the players' garments: work jacket and vest, really draped with the solver of base_cloth.py. Each layer lies on the finished layer below it.

~/gen3d/.venv/bin/python -B art/characters/gear_p_kit/cloth.py jacket|vest [--quick]        -> gear_p_kit/src/<garment>.npz (same format as base_src/shirt.npz)
"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CH = os.path.dirname(HERE); SRC = os.path.join(HERE, "src"); sys.path[:0] = [CH, HERE]
import gp_work
import base_cloth as C, base_rig as R, base_sdf as B
V = C.V; rad = np.radians


# ================================================================ layers as distance grids
def normals(X, G): q = C.quads_of(G); return C._normals(X, q)


def add_layer(F, lo, h, X, N, box, band=.05):
    """F = min(F, distance to a layer of cloth given as dense points with normals) inside box = (lo, hi)."""
    from scipy.spatial import cKDTree
    a = np.maximum(((np.array(box[0]) - lo) / h).astype(int), 0); b = np.minimum(((np.array(box[1]) - lo) / h).astype(int) + 1, F.shape); ax = [lo[i] + np.arange(a[i], b[i]) * h for i in range(3)]; W = F[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
    g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3); w = W.reshape(-1); k = np.flatnonzero(w < band + .06); d, i = cKDTree(X).query(g[k], k=3, workers=6, distance_upper_bound=band); ok = np.isfinite(d[:, 0]); k, d, i = k[ok], d[ok], np.minimum(i[ok], len(X) - 1)
    s = np.einsum("ijk,ijk->ij", g[k][:, None] - X[i], N[i]); s = np.where(np.isfinite(d), s, s[:, :1]).mean(1); s = np.where(s > 0, np.maximum(s, d[:, 0] - .003), np.maximum(s, -d[:, 0])); w = w.copy(); w[k] = np.minimum(w[k], s); W[...] = w.reshape(W.shape); return F


def ground_body():
    """Body in trousers, belt, boots and balaclava: what the jacket lies on."""
    import base_build as BB
    F, lo, h = C.field(shrink=.006, belt=.0100, neck=True); d = BB.data("trousers"); X = d["XP"]; N = BB.fine_normals(X, d["G"]); m = X[:, 2] > .78; return add_layer(F, lo, h, X[m], N[m], ((-.30, -.24, .80), (.30, .24, 1.10))), lo, h


def ground_jacket():
    F, lo, h = ground_body(); d = np.load(f"{SRC}/jacket.npz"); X, G = d["X"].astype(float), d["G"]; N = normals(X, G); q = np.char.startswith(d["qtag"], "collar") | np.char.startswith(d["qtag"], "lining"); inner = np.zeros(len(X), bool); inner[G[q].reshape(-1)] = True; m = ~inner & (np.abs(X[:, 0]) < .34); return add_layer(F, lo, h, X[m], N[m], ((-.34, -.25, .88), (.34, .27, 1.56))), lo, h


# ================================================================ patterns
N_ = 40
g_ = lambda col: rad(col * 360. / N_)
side = lambda k: min(abs((k % N_) - 10), abs((k % N_) - 30))


def jacket_cage():
    """40 columns, 0 = zip, 10 = right side, 20 = back, 30 = left side, like shirt_cage(). Hem 7 cm below the belt, stand-up collar with a gap at the zip, wide sleeves."""
    c = C.Cage(); idx = {}
    #         z     su    sv   pin  off            rows 4 and 5 are pressed on the body by the belt that everybody wears over the jacket
    rows = [(.958, 1.0, 1.0, 1, -.0060), (.928, 1.0, 1.0, 1, .0100), (.956, 1.03, 1.0, 0, .0125), (.990, 1.08, 1.05, 0, .0130), (1.028, 1.05, 1.0, 1, .0055), (1.066, 1.05, 1.0, 1, .0055), (1.110, 1.10, 1.13, 0, .0160), (1.164, 1.09, 1.10, 0, .018), (1.220, 1.06, 1.08, 0, .017), (1.278, 1.04, 1.06, 0, .015), (1.330, 1.02, 1.05, 0, .013)]
    for r, (z, su, sv, pin, off) in enumerate(rows):
        for k in range(N_): a = g_(k); zz = z - .014 * (1 - np.cos(a)) * (r < 4) * .5; idx[r, k] = i = c.v((.22 * np.sin(a), .17 * np.cos(a) - .012, zz), su, sv, pin, off, f"torso{r}"); u = max(0., 1 - r / 6.); c.tw[i] = (V(0, -.01, z), V(0, 0, 1), rad(-5.) * u * u * (3 - 2 * u)); c.slip[i] = .006 if r in (2, 3, 6, 7, 8) else 0.
    n0 = len(rows) - 1; hole = 4; inh = lambda k: side(k) < 3
    for i, z in enumerate((1.370, 1.406, 1.438)):
        for k in range(N_):
            if not inh(k): a = g_(k); w = .190 - .012 * i; edge = 1. if side(k) == 3 else 0.; idx[n0 + 1 + i, k] = c.v((w * np.sin(a) * (1 - .06 * edge), .155 * np.cos(a) - .016, z), 1.0, 1.05, 0, .011, f"chest{i}")
    nz = lambda a: 1.496 - .024 * np.cos(a); neck = lambda k: V(.080 * np.sin(g_(k)), .076 * np.cos(g_(k)) - .030, nz(g_(k)))
    for k in range(N_):
        a = g_(k); sd = side(k)
        if sd <= 3: s = 1 if np.sin(a) > 0 else -1; f = np.cos(a) / np.cos(rad(63)); p = V(s * (.178 - .010 * abs(f)), .060 * f - .026, 1.484 - .026 * f * f)
        else: p = V(.162 * np.sin(a), .132 * np.cos(a) - .020, 1.462)
        idx[n0 + 4, k] = c.v(p, 1.0, 1.02, 0, .011, "yoke0")
    for i, t in enumerate((.30, .58, .82)):
        for k in range(N_): idx[n0 + 5 + i, k] = c.v(B._lerp(c.P[idx[n0 + 4, k]], neck(k), t), 1.01, 1.0, 0, .011 - .001 * i, f"yoke{i + 1}")
    top = n0 + 8
    # stand-up collar: outside up, over the edge, inside down to the neck. It leans out a little and stands open at the zip.
    cr = [(0., 1.0, .0070), (.022, 1.045, .0090), (.044, 1.075, .0110), (.060, 1.070, .0110), (.050, 1.010, .0070), (.020, .940, .0030)]
    for i, (dz, r_, off) in enumerate(cr):
        for k in range(N_): a = g_(k); p = neck(k); f = np.cos(a); p = V(p[0] * r_, (p[1] + .030) * r_ - .030 + dz * (.10 + .10 * max(f, 0)), p[2] + dz * (1 - .16 * max(f, 0) ** 6)); idx[top + i, k] = c.v(p, 1., 1., 1, off, f"collar{i}")
    for r in range(top + len(cr) - 1):
        for k in range(N_):
            l = (k + 1) % N_
            if n0 <= r < n0 + hole and side(k) <= 3 and side(l) <= 3: continue
            c.q(idx[r + 1, k], idx[r + 1, l], idx[r, l], idx[r, k], tag="collar" if r >= top + 3 else "stand" if r >= top else "lining" if r == 0 else "torso", rc=((k, r + 1), (k + 1, r + 1), (k + 1, r), (k, r)), grp="C" if r >= top else "F" if (k + 10) % N_ < 20 else "B")
    S, E, W = R.HEAD["upperarm_r"], R.HEAD["forearm_r"], R.HEAD["hand_r"]
    #        limb t     su    sv    off
    sl = [(0, .13, 1.0, 1.03, .014), (0, .24, 1.04, 1.06, .017), (0, .37, 1.07, 1.09, .019), (0, .51, 1.08, 1.11, .019), (0, .65, 1.08, 1.14, .018), (0, .78, 1.08, 1.17, .017), (0, .89, 1.07, 1.19, .016), (0, 1.0, 1.07, 1.20, .016),
          (1, .12, 1.07, 1.19, .016), (1, .25, 1.08, 1.17, .016), (1, .40, 1.09, 1.17, .016), (1, .55, 1.10, 1.19, .016), (1, .69, 1.09, 1.22, .015), (1, .80, 1.05, 1.20, .013), (1, .875, 1.01, 1.03, .0080), (1, .965, 1., 1., .0078), (1, .930, 1., 1., -.0010)]
    for s in (1, -1):
        cols = (lambda k: k) if s > 0 else (lambda k: (N_ - k) % N_); hr = [(n0 + 4, cols(k)) for k in range(7, 13)] + [(n0 + 4 - i, cols(13)) for i in range(4)] + [(n0, cols(k)) for k in range(13, 7, -1)] + [(n0 + i, cols(7)) for i in range(4)]; prev = [idx[x] for x in hr]
        for r, (lm, t, su, sv, off) in enumerate(sl):
            a, b = (S, E) if lm == 0 else (E, W); ax = R._n(b - a); m = B._lerp(a, b, t); up = R._n(V(0, 0, 1) - ax * ax[2]); bk = np.cross(ax, up); bk = bk if bk[1] < 0 else -bk; cur = []; pin = 1 if r >= len(sl) - 3 else 0
            for i in range(20):
                an = rad((i - 3) * 18.); d = up * np.cos(an) + bk * np.sin(an); p = m + d * .070; T = t if lm == 0 else 1 + t; inner = max(0., d[1]) if .6 < T < 1.35 else 0; cur.append(c.v((p[0] * s, p[1], p[2]), su, sv + .06 * inner, pin, off, f"sleeve{r}")); u = min(1., max(0., (T - .6) / 1.2)); c.tw[cur[-1]] = (V(m[0] * s, m[1], m[2]), V(ax[0] * s, ax[1], ax[2]), rad(20. if s > 0 else -15.) * u * u * (3 - 2 * u))
            for i in range(20): k = (i + 1) % 20; q = (prev[i], prev[k], cur[k], cur[i]); c.q(*(q if s > 0 else (q[1], q[0], q[3], q[2])), tag="lining" if r == len(sl) - 1 else "cuff" if r == len(sl) - 2 else "sleeve", rc=((i, r), (i + 1, r), (i + 1, r + 1), (i, r + 1)) if s > 0 else ((i + 1, r), (i, r), (i, r + 1), (i + 1, r + 1)), grp="SR" if s > 0 else "SL")
            prev = cur
    return c.done()


def vest_cage():
    """Sleeveless, closed to the neck: the same 40 columns. Arm holes and neck end in a lip that lies down on the jacket."""
    c = C.Cage(); idx = {}
    rows = [(.985, 1.0, 1.0, 1, -.0050), (.958, 1.0, 1.0, 1, .0060), (.988, 1.04, 1.03, 0, .0080), (1.028, 1.03, 1.0, 1, .0035), (1.066, 1.03, 1.0, 1, .0035), (1.108, 1.06, 1.10, 0, .0100), (1.160, 1.05, 1.08, 0, .011), (1.214, 1.04, 1.06, 0, .010), (1.268, 1.02, 1.05, 0, .010), (1.316, 1.00, 1.03, 0, .008)]
    for r, (z, su, sv, pin, off) in enumerate(rows):
        for k in range(N_): a = g_(k); dip = max(0., 1 - (side(k) / 4.) ** 2) * {9: .034, 8: .022, 7: .010}.get(r, 0.); idx[r, k] = i = c.v((.23 * np.sin(a), .18 * np.cos(a) - .012, z - dip), su, sv, pin, off, f"torso{r}"); c.slip[i] = .006 if r in (2, 5, 6, 7) else 0.
    n0 = len(rows) - 1; inh = lambda k: side(k) < 4; top = n0 + 4
    for i, z in enumerate((1.356, 1.396, 1.432)):
        for k in range(N_):
            if not inh(k): a = g_(k); w = (.182, .164, .158)[i] / np.sin(rad(54)); idx[n0 + 1 + i, k] = c.v((w * np.sin(a) * (.80 if side(k) == 10 else 1.), .165 * np.cos(a) - .018, z), 1.0, 1.03, 0, .008, f"chest{i}")
    nz = lambda a: 1.498 - .040 * np.maximum(np.cos(a), 0) - .006 * np.cos(a); neck = lambda k: V(.082 * np.sin(g_(k)), .080 * np.cos(g_(k)) - .030, nz(g_(k)))
    for k in range(N_):
        a = g_(k); sd = side(k)
        if sd <= 4: s = 1 if np.sin(a) > 0 else -1; f = np.cos(a) / np.cos(rad(54)); p = V(s * (.176 - .012 * f * f), .074 * f - .026, 1.500 - .040 * f * f)
        else: p = V(.150 * np.sin(a), .138 * np.cos(a) - .020, 1.462)
        idx[top, k] = c.v(p, 1.0, 1.0, 0, .008, "yoke0")
    for i, t in enumerate((.34, .68, 1., 1.10)):
        for k in range(N_): last = i == 3; idx[top + 1 + i, k] = c.v(B._lerp(c.P[idx[top, k]], neck(k), t), 1.0, 1.0, 1 if last else 0, .0005 if last else .0065, f"yoke{i + 1}")
    for r in range(top + 4):
        for k in range(N_):
            l = (k + 1) % N_
            if n0 <= r < top and side(k) <= 4 and side(l) <= 4: continue
            c.q(idx[r + 1, k], idx[r + 1, l], idx[r, l], idx[r, k], tag="lining" if r == 0 else "lip" if r == top + 3 else "torso", rc=((k, r + 1), (k + 1, r + 1), (k + 1, r), (k, r)), grp="F" if (k + 10) % N_ < 20 else "B")
    for s in (1, -1):                                                                            # lip of the arm hole
        cols = (lambda k: k) if s > 0 else (lambda k: (N_ - k) % N_); hr = [(top, cols(k)) for k in range(6, 14)] + [(top - i, cols(14)) for i in range(4)] + [(n0, cols(k)) for k in range(14, 6, -1)] + [(n0 + i, cols(6)) for i in range(4)]; ring = [idx[x] for x in hr]; n = len(ring); ctr = np.mean([c.P[i] for i in ring], 0); lip = []
        for i in ring: d = ctr - c.P[i]; d[0] = 0; p = c.P[i] + d * .10 + V(s * .008, 0, 0); lip.append(c.v(p, 1., 1., 1, .0005, "armlip"))
        for i in range(n): k = (i + 1) % n; q = (ring[i], ring[k], lip[k], lip[i]); c.q(*(q if s > 0 else (q[1], q[0], q[3], q[2])), tag="lip", rc=((i, 0), (i + 1, 0), (i + 1, 1), (i, 1)) if s > 0 else ((i + 1, 0), (i, 0), (i, 1), (i + 1, 1)), grp="LR" if s > 0 else "LL")
    c.drop_unused(); return c.done()


def calm_edges(c, F, lo, h, rings, sig=2.6):
    """Hems and edges are sewn and stiff: they follow the smooth shape of what lies below, not its folds, and do not move in the simulation. rings: {tag: distance from the smooth layer below}. Returns the mask for drape(still=...)."""
    from scipy.ndimage import gaussian_filter, gaussian_filter1d
    S = gaussian_filter(F, sig); tag = np.array(c.tag); still = np.zeros(len(c.P), bool)
    for t, off in rings.items():
        i = np.flatnonzero(tag == t); P = c.P[i].copy()
        for side_ in ((P[:, 0] > 0, P[:, 0] <= 0) if t.startswith("arm") else (np.ones(len(i), bool),)):
            j = np.flatnonzero(side_); X = C._proj(P[j], np.full(len(j), off), S, lo, h)
            if not t.startswith("arm"): X = gaussian_filter1d(X, 1.2, axis=0, mode="wrap")
            P[j] = X
        c.P[i] = P; still[i] = True
    return still


CAGES = {"jacket": jacket_cage, "vest": vest_cage}


def save(name, c, X, G, idx, w, P): os.makedirs(SRC, exist_ok=True); np.savez_compressed(f"{SRC}/{name}.npz", X=X.astype(np.float32), G=G.astype(np.int32), idx=idx.astype(np.int32), w=w.astype(np.float32), P=P.astype(np.float32), P0=c.P.astype(np.float32), Q=c.Q.astype(np.int32), tag=np.array(c.tag), qtag=np.array(c.qtag), pin=c.pin, rc=np.array(c.rc, np.float32), grp=np.array(c.grp))


if __name__ == "__main__":
    quick = "--quick" in sys.argv; log = lambda *a: print(*a, flush=True)
    for n in [a for a in sys.argv[1:] if a in CAGES]:
        t = time.time(); F, lo, h = ground_body() if n == "jacket" else ground_jacket(); c = CAGES[n](); C.relax(c, F, lo, h); log(n, len(c.P), "cage points", len(c.Q), "quads", f"field {time.time() - t:.0f} s")
        still = calm_edges(c, F, lo, h, {"torso0": -.002, "torso1": .0125} if n == "jacket" else {"torso0": .002, "torso1": .0125, "yoke3": .0075, "yoke4": .0015, "armlip": .0030})
        kw = dict(bend=4.5e-5, rho=.36, g=(2.2, 2.2, 4.0), crease=14., slack=(.3, .9, 1.), uneven=.10, tether=.014) if n == "jacket" else dict(bend=5e-5, rho=.34, g=(2.2, 2.2, 4.0), crease=14., uneven=.07, tether=.012)
        X, G, idx, w = C.drape(c, F, lo, h, levels=(2, 4) if quick else (2, 4, 12), seed=7 if n == "jacket" else 11, log=log, still=still, **kw); X = C.untangle(X, C.quads_of(G), (c.pin[idx] * (w > 0)).max(1) > 0, log=log); P = C.fit(c, X, G, idx, w); save(n + ("_quick" if quick else ""), c, X, G, idx, w, P); log(f"{n} saved, {time.time() - t:.0f} s")

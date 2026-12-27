"""Black Friday - the jacket sleeve of the first-person arms: a slack tube of cloth settles around the forearm (position based dynamics), so that the folds are real ones.
sleeve.py writes the settled cloth once into settled.npy; build.py lays the game mesh on it and paint.py reads the folds from it. Units mm, right arm at rest: wrist at the origin, elbow at +Z 268, +Y up."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from work import WORK
import numba as nb
SETTLED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settled.npy")          # the cloth after it has settled; delete the file after a change of settle()
NU, NV = 112, 230                 # points around and along
Z0, Z1 = 33.0, 268.0 + 175.0      # hem .. end in the middle of the upper arm

def arm_radius(z):                # half width and half height of the arm inside the sleeve
    k = np.array([-20, 0, 40, 100, 170, 230, 268, 300, 360, 460.0]); return np.interp(z, k, [32, 33, 34, 40, 47, 50, 49, 50, 53, 56]), np.interp(z, k, [23, 23, 25, 33, 42, 47, 48, 48, 51, 54])
def rest_radius(z):               # radius of the cloth tube itself
    return np.interp(z, [30, 48, 70, 120, 200, 268, 330, 460], [38.5, 39.0, 46.0, 53.5, 60.5, 64.0, 65.0, 67.0])

@nb.njit(cache=True, fastmath=True)
def _solve(X, V, pairs, rest, stiff, inv, rx, ry, zs, g, steps, sub, dt, drag, grip):
    n = len(X)
    for st in range(steps):
        old = X.copy()
        for i in range(n):
            if inv[i] > 0:
                for a in range(3): V[i, a] = V[i, a] * drag + g[a] * dt; X[i, a] += V[i, a] * dt
        for it in range(sub):
            for c in range(len(pairs)):
                i, j = pairs[c]; dx = X[i, 0] - X[j, 0]; dy = X[i, 1] - X[j, 1]; dz = X[i, 2] - X[j, 2]; L = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9; w = inv[i] + inv[j]
                if w == 0: continue
                k = stiff[c]
                if k < 0:                                         # bending: only pushes apart
                    if L >= rest[c]: continue
                    k = -k
                s = k * (L - rest[c]) / (L * w); X[i, 0] -= dx * s * inv[i]; X[i, 1] -= dy * s * inv[i]; X[i, 2] -= dz * s * inv[i]; X[j, 0] += dx * s * inv[j]; X[j, 1] += dy * s * inv[j]; X[j, 2] += dz * s * inv[j]
            for i in range(n):                                    # the arm inside
                if inv[i] == 0: continue
                a = np.interp(X[i, 2], zs, rx) + 1.2; b = np.interp(X[i, 2], zs, ry) + 1.2; q = (X[i, 0] / a) ** 2 + (X[i, 1] / b) ** 2
                if q < 1:
                    s = 1 / np.sqrt(q + 1e-9); X[i, 0] *= s; X[i, 1] *= s
                    for a_ in range(3): X[i, a_] += (old[i, a_] - X[i, a_]) * grip * (1.0 if a_ == 2 else .35)       # the cloth sticks to the arm: folds stay where they form
        for i in range(n):
            for a in range(3): V[i, a] = (X[i, a] - old[i, a]) / dt
    return X

def settle():
    rng = np.random.default_rng(5); v = np.linspace(0, 1, NV); u = np.arange(NU) / NU * 2 * np.pi; Lz = Z1 - Z0; slack = 1.125; R = rest_radius(Z0 + v * Lz); zr = Z0 + v * Lz * slack
    U, W = np.meshgrid(u, np.arange(NV)); rest = np.stack([np.cos(U) * R[W], np.sin(U) * R[W], zr[W]], -1)
    # start: pushed together, more near the wrist and inside the elbow than elsewhere, a little twisted, with the first hint of folds that run slanted around the arm
    dens = np.interp(v, [0, .05, .16, .30, .46, .60, .72, 1], [.95, 1.35, 1.3, .95, 1.0, 1.35, 1.05, .85]); z = np.cumsum(1 / dens); z = Z0 + (z - z[0]) / (z[-1] - z[0]) * Lz; tw = np.radians(np.interp(v, [0, 1], [0, 30])); wob = np.zeros(U.shape)
    for k in range(26): m = rng.uniform(7, 19); n = rng.integers(-3, 4); c, w = rng.uniform(0, 1), rng.uniform(.06, .16); uc, uw = rng.uniform(0, 2 * np.pi), rng.uniform(.7, 1.7); d = (U - uc + np.pi) % (2 * np.pi) - np.pi; wob += rng.uniform(.8, 2.2) * np.sin(m * W / NV * 2 * np.pi + n * U + rng.uniform(0, 6)) * np.exp(-((W / NV - c) / w) ** 2 - (d / uw) ** 2)
    rr = R[W] - 1.5 + (wob + rng.normal(0, .12, U.shape)) * np.interp(W / NV, [0, .05, .1, .96, 1], [0, 0, 1, 1, 0]); A = U + tw[W]; X = np.stack([np.cos(A) * rr, np.sin(A) * rr * .95, z[W]], -1).reshape(-1, 3); rest = rest.reshape(-1, 3)
    P = []; K = []; I = np.arange(NU)
    def link(di, dj, k):
        for part in range(2):                                       # odd and even ones apart: neighbours in the list do not touch the same points
            for j in range(NV - dj): i = I[(I + j) % 2 == part]; P.append(np.stack([i + j * NU, (i + di) % NU + (j + dj) * NU], 1)); K.append(np.full(len(i), k))
    for l in [(1, 0, 1.0), (0, 1, 1.0), (1, 1, .35), (-1, 1, .35), (2, 0, -.35), (0, 2, -.35), (5, 0, -.25), (0, 5, -.30), (0, 9, -.14)]: link(*l)
    P = np.concatenate(P).astype(np.int64); K = np.concatenate(K); L = np.linalg.norm(rest[P[:, 0]] - rest[P[:, 1]], axis=1)
    hemn = 9; inv = np.ones(NU * NV); inv[:NU * hemn] = 0; inv[-NU * 2:] = 0; hem = np.arange(NU * hemn); ang = np.arctan2(X[hem, 1], X[hem, 0]); X[hem, 0] = np.cos(ang) * 40.0; X[hem, 1] = np.sin(ang) * 34.5; X[hem, 2] = Z0 + (hem // NU) * (Lz * slack / NV)
    zs = np.linspace(-20, 460, 200); rx, ry = arm_radius(zs); V = np.zeros_like(X)
    X = _solve(X, V, P, L, K, inv, rx, ry, zs, np.array([0, -1500.0, 0]), 110, 8, 1 / 200, .96, .55); V *= .3
    return _solve(X, V, P, L, K, inv, rx, ry, zs, np.array([0, -900.0, 0]), 50, 14, 1 / 200, .85, .8).reshape(NV, NU, 3)

def tame(X):
    """At rest the slack hangs down in a belly that starts right behind the cuff, and the first fold lies over the seam. In the game a turning hand takes both to any side, and on top they stood there like a horn.
    So the first ten centimeters lose most of their relief (what is left is soft gathers) and the sleeve widens gently from there."""
    from scipy.ndimage import gaussian_filter
    soft = np.stack([gaussian_filter(X[..., k], (9, 5), mode=("nearest", "wrap")) for k in range(3)], -1); z = np.linspace(Z0, Z1, NV)[:, None, None]; k = np.clip((z - 49) / 8, 0, 1) * (1 - .8 * np.clip((z - 95) / 55, 0, 1)) * .85; k[z > 150] = 0; keep = X; X = X + (soft - X) * k; X[:9] = keep[:9]
    r = np.linalg.norm(X[..., :2], axis=-1); z = X[..., 2]; most = np.interp(z, [49, 62, 85, 120, 170, 235, 268], [41, 43.5, 49, 57, 68, 84, 130]); s = np.clip((z - 49) / 7, 0, 1); over = 2 * np.logaddexp(0, (r - most) / 2) * s * s * (3 - 2 * s)
    return X * np.stack([1 - .82 * over / r] * 2 + [np.ones_like(r)], -1)

def load():
    if not os.path.exists(SETTLED): np.save(SETTLED, settle())
    return tame(np.load(SETTLED))

if __name__ == "__main__":
    import time, look; t = time.time(); X = settle(); np.save(SETTLED, X); X = tame(X); print("settled in", round(time.time() - t, 1), "s, radius", np.round(np.percentile(np.linalg.norm(X[..., :2], axis=-1), [0, 50, 100]), 1))
    P = X.reshape(-1, 3); Q = np.array([[i + j * NU, i + (j + 1) * NU, (i + 1) % NU + (j + 1) * NU, (i + 1) % NU + j * NU] for j in range(NV - 1) for i in range(NU)])
    a = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]]); N = np.zeros_like(P)
    for k in range(4): np.add.at(N, Q[:, k], a)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    if (N * (P * [1, 1, 0])).sum() < 0: N = -N; Q = Q[:, ::-1]
    look.save(f"{WORK}/sleeve.png", [look.view(P, Q, N, d, u, 640, False) for d, u in [((0, -1, 0), (0, 0, -1)), ((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((.4, -.7, .6), (0, 1, 0))]], 2)

"""The island the base is tied to, 600 m below, and the ones at the horizon. Land only: the sea is a plane in the shader of the sky. Heights are a formula, so mesh and picture (tex.py, "island") fit each other.
Center (330, 250), 2.5 km wide, the highest ridge 330 m above the water; forest everywhere, bare rock on the steep sides, a line of sand."""
import math
import numpy as np
SEA = -600.0; CX, CZ, R, HIGH = 330.0, 250.0, 1250.0, 330.0; EDGE = 1.22          # EDGE: half width of the model in radii
FAR = ((-2600, -5200, 800, 330), (-900, -8200, 1100, 420), (2300, -6200, 700, 260), (4200, -9800, 1700, 620), (-5200, -7800, 1500, 560), (-6400, -1200, 900, 380), (-3800, 600, 420, 120), (5200, -1500, 900, 300), (700, -4300, 260, 70), (-2900, 6400, 1000, 380), (3900, 7200, 1300, 430), (6900, 2600, 1100, 360))          # x, z, radius, height
def lattice(X, Z, seed):
    """Smooth noise -1..1, one hill per unit."""
    r = np.random.default_rng(seed); n = 64; G = r.uniform(-1, 1, (n, n)); x0, z0 = np.floor(X).astype(int), np.floor(Z).astype(int); fx, fz = X - x0, Z - z0; f = lambda t: t * t * t * (t * (t * 6 - 15) + 10); u, v = f(fx), f(fz); g = lambda i, j: G[(z0 + j) % n, (x0 + i) % n]
    return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v
def height(U, V, seed=7, octaves=7):
    """Height above the water, 0 to about 1; below 0 it is under water. U, V in radii from the middle."""
    rr, an = np.hypot(U, V), np.arctan2(V, U); r = np.random.default_rng(seed); e = 1 + sum(a * np.cos(m * an + p) for m, a, p in zip((2, 3, 5, 8, 13), (.10, .11, .06, .03, .015), r.uniform(0, 6.28, 5))) + .05 * lattice(U * 5, V * 5, seed + 1); d = 1 - rr / e
    wx, wz = U + .10 * lattice(U * 3, V * 3, seed + 2), V + .10 * lattice(U * 3, V * 3, seed + 3); h = np.zeros_like(U); a, f, w = 1.0, 2.6, 1.0
    for i in range(octaves): q = 1 - np.abs(lattice(wx * f, wz * f, seed + 10 + i)) * 1.9; q = q * np.abs(q); h += a * q * w; w = np.clip(.35 + q * .9, 0, 1); a *= .47; f *= 2.05          # ridges run into each other, valleys stay calm
    b = np.clip(d, 0, 1); s = b * b * (3 - 2 * b); return np.where(d > 0, .012 + s * np.maximum(.10, .52 + .42 * h) * 1.05, d * .30)
def mesh(m, k, seed, r, high, mat):
    """Everything above the water; the triangles end exactly at the coast."""
    t = np.linspace(-EDGE, EDGE, k); U, V = np.meshgrid(t, t); H = height(U, V, seed); Y = np.maximum(H, 0) * high; gx, gz = np.gradient(Y, axis=1) / (t[1] - t[0]) / r, np.gradient(Y, axis=0) / (t[1] - t[0]) / r; N = np.stack([-gx, np.ones_like(gx), -gz], 2); N /= np.linalg.norm(N, axis=2, keepdims=True)
    A = np.concatenate([np.stack([U * r, H * high, V * r], 2), N, np.stack([(U / EDGE + 1) / 2, 1 - (V / EDGE + 1) / 2], 2)], 2); Q = np.stack([A[1:, :-1], A[1:, 1:], A[:-1, 1:], A[:-1, :-1]], 2).reshape(-1, 4, 8); dry = (Q[:, :, 1] > 0).sum(1); T = []
    whole = Q[dry == 4]; T.append(whole[:, [0, 1, 2]]); T.append(whole[:, [0, 2, 3]])
    for q in Q[(dry > 0) & (dry < 4)]:
        P = []
        for a, b in zip(q, np.roll(q, -1, 0)):
            if a[1] > 0: P.append(a)
            if (a[1] > 0) != (b[1] > 0): P.append(a + (b - a) * (a[1] / (a[1] - b[1])))
        T += [np.array([[P[0], P[i], P[i + 1]]]) for i in range(1, len(P) - 1)]
    T = np.concatenate(T); m.faces(T[..., :3], mat, T[..., 6:], T[..., 3:6], (1, 0, 0))
def everything(s):
    from base import EXTERIOR, NO_SHADOW_BAKE, SKY
    s.mesh("car_island", lambda m: mesh(m, 176, 7, R, HIGH, "car_island"), lm=0); s.piece("car_island", CX, SEA, CZ, group=SKY, flags=EXTERIOR | NO_SHADOW_BAKE)
    for n, seed in (("a", 21), ("b", 34)): s.mesh("car_far_island_" + n, lambda m, seed=seed: mesh(m, 46, seed, 1.0, 1.0, "car_far_land"), lm=0)
    for i, (x, z, r, h) in enumerate(FAR): s.piece("car_far_island_" + "ab"[i % 2], x, SEA, z, yaw=i * 77, group=SKY, flags=EXTERIOR | NO_SHADOW_BAKE, scale=(r, h, r))

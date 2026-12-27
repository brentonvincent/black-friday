"""Black Friday - anatomical blockout of the base person as signed distance shapes, meshed with marching cubes.
Uses: (1) first simple body, (2) guide pictures that give the image generator our exact pose, (3) closed surface that carries the reference skin weights,
(4) the gloved hands, which are modeled here for real because generated hands are not reliable.
Run with the helper environment (numba, skimage):  ~/gen3d/.venv/bin/python -B art/characters/base_sdf.py <outdir> [part ...]
Writes <part>.npz (v, f). Parts: shirt trousers boot_r head hand_r body
"""
import os, sys, time
import numpy as np
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "char_base", "numba"))
os.environ.setdefault("NUMBA_THREADING_LAYER", "workqueue")
import numba as nb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_rig as R

nb.set_num_threads(6)


# ---------------------------------------------------------------- primitives.  row: type, group k, a(3), b(3), r1, r2, flat axis n(3), flat factor s, spare
CONE, ELL = 0, 1


def cone(a, b, r1, r2, n=(1, 0, 0), s=1.0):
    """Round cone from a to b. n, s: cross-section squeezed along n by factor s (<1 = flatter)."""
    n = np.asarray(n, float); n = n / np.linalg.norm(n)
    return np.array([CONE, 0, *a, *b, r1, r2, *n, s, 0], np.float64)


def ell(c, r, ax=None):
    """Ellipsoid, radii r along the columns of ax."""
    ax = np.eye(3) if ax is None else np.asarray(ax, float)
    row = np.zeros(20); row[0] = ELL; row[2:5] = c; row[5:8] = r; row[8:17] = ax.T.reshape(-1)
    return row


@nb.njit(cache=True, fastmath=True)
def _prim(p0, p1, p2, q):
    if q[0] == 0:
        ax, ay, az = q[2], q[3], q[4]; bx, by, bz = q[5], q[6], q[7]; r1, r2 = q[8], q[9]; nx, ny, nz, s = q[10], q[11], q[12], q[13]
        x, y, z = p0 - ax, p1 - ay, p2 - az
        if s != 1.0:
            d = (x * nx + y * ny + z * nz) * (1.0 / s - 1.0); x += nx * d; y += ny * d; z += nz * d
        bax, bay, baz = bx - ax, by - ay, bz - az
        l2 = bax * bax + bay * bay + baz * baz; rr = r1 - r2; a2 = l2 - rr * rr; il2 = 1.0 / l2
        yy = x * bax + y * bay + z * baz; zz = yy - l2
        tx, ty, tz = x * l2 - bax * yy, y * l2 - bay * yy, z * l2 - baz * yy
        x2 = tx * tx + ty * ty + tz * tz; y2 = yy * yy * l2; z2 = zz * zz * l2
        k = np.sign(rr) * rr * rr * x2
        if np.sign(zz) * a2 * z2 > k: d = np.sqrt(x2 + z2) * il2 - r2
        elif np.sign(yy) * a2 * y2 < k: d = np.sqrt(x2 + y2) * il2 - r1
        else: d = (np.sqrt(x2 * a2 * il2) + yy * rr) * il2 - r1
        return d * min(1.0, s) if s != 1.0 else d
    x, y, z = p0 - q[2], p1 - q[3], p2 - q[4]
    u = (x * q[8] + y * q[9] + z * q[10]) / q[5]; v = (x * q[11] + y * q[12] + z * q[13]) / q[6]; w = (x * q[14] + y * q[15] + z * q[16]) / q[7]
    k0 = np.sqrt(u * u + v * v + w * w)
    k1 = np.sqrt((u / q[5]) ** 2 + (v / q[6]) ** 2 + (w / q[7]) ** 2)
    if k1 < 1e-9: return -min(q[5], min(q[6], q[7]))
    return k0 * (k0 - 1.0) / k1


@nb.njit(cache=True, fastmath=True)
def _smin(a, b, k):
    if k <= 0: return min(a, b)
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * h * k * (1.0 / 6.0)


@nb.njit(cache=True, fastmath=True)
def _torso(x, y, z, T):
    """T rows: z, half width, front depth, back depth, center y, exponent."""
    n = T.shape[0]
    zc = min(max(z, T[0, 0]), T[n - 1, 0])
    i = 0
    while i < n - 2 and zc > T[i + 1, 0]: i += 1
    t = (zc - T[i, 0]) / (T[i + 1, 0] - T[i, 0])
    # Catmull-Rom between rows keeps the silhouette smooth
    i0, i3 = max(i - 1, 0), min(i + 2, n - 1)
    v = np.empty(5)
    for c in range(1, 6):
        a, b, cc, d = T[i0, c], T[i, c], T[i + 1, c], T[i3, c]
        v[c - 1] = b + 0.5 * t * (cc - a + t * (2 * a - 5 * b + 4 * cc - d + t * (3 * (b - cc) + d - a)))
    w, f, bk, cy, e = v
    yy = y - cy; dd = f if yy > 0 else bk
    r = (abs(x / w) ** e + abs(yy / dd) ** e) ** (1.0 / e)
    m = min(w, dd)
    d = (r - 1.0) * m
    over = abs(z - zc)
    return np.sqrt(max(d, 0.0) ** 2 + over * over) if over > 0 else d


@nb.njit(parallel=True, cache=True, fastmath=True)
def _field(xs, ys, zs, Q, G, gk, k_all, T, use_torso, k_torso, carve):
    nx, ny, nz = len(xs), len(ys), len(zs)
    F = np.empty((nx, ny, nz), np.float32)
    ng = len(gk)
    for i in nb.prange(nx):
        acc = np.empty(ng)
        for j in range(ny):
            for k in range(nz):
                x, y, z = xs[i], ys[j], zs[k]
                for g in range(ng): acc[g] = 1e3
                for m in range(Q.shape[0]):
                    g = G[m]; acc[g] = _smin(acc[g], _prim(x, y, z, Q[m]), gk[g])
                d = 1e3
                if use_torso: d = _torso(x, y, z, T)
                for g in range(ng): d = _smin(d, acc[g], k_torso if (use_torso and d < 1e2) else k_all)
                F[i, j, k] = d
    return F


def mesh(groups, h, pad=0.02, k_all=0.02, torso=None, k_torso=0.03, box=None, clip=None):
    """groups: list of (k, [prims]). clip: function(X,Y,Z)->signed distance to intersect with (max)."""
    from skimage.measure import marching_cubes
    Q = np.array([np.resize(np.concatenate([p, np.zeros(20)]), 20) for _, ps in groups for p in ps]); G = np.array([gi for gi, (_, ps) in enumerate(groups) for _ in ps], np.int64)
    gk = np.array([g[0] for g in groups], float)
    if box is None:
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for q in Q:
            pts = [(q[2:5], max(q[8], q[9])), (q[5:8], max(q[8], q[9]))] if q[0] == CONE else [(q[2:5], max(q[5:8]))]
            for c, r in pts: lo = np.minimum(lo, c - r); hi = np.maximum(hi, c + r)
        if torso is not None:
            lo = np.minimum(lo, (-torso[:, 1].max(), (torso[:, 4] - torso[:, 3]).min(), torso[0, 0])); hi = np.maximum(hi, (torso[:, 1].max(), (torso[:, 4] + torso[:, 2]).max(), torso[-1, 0]))
        lo, hi = lo - pad, hi + pad
    else: lo, hi = np.array(box[0], float), np.array(box[1], float)
    ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]
    F = _field(ax[0], ax[1], ax[2], Q, G, gk, k_all, torso if torso is not None else np.zeros((2, 6)), torso is not None, k_torso, 0)
    if clip is not None:
        X, Y, Z = np.meshgrid(*ax, indexing="ij", sparse=True); F = np.maximum(F, clip(X, Y, Z).astype(np.float32))
    F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = (np.maximum(a, h * .5) for a in (F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1]))
    v, f, _, _ = marching_cubes(F, 0.0, spacing=(h, h, h))
    return v + lo, f[:, ::-1].copy()                      # outward facing


# ---------------------------------------------------------------- body plan (clothed, athletic, 1.80 m)
#        z     half w  front  back   cy     exp
TORSO_SHIRT = np.array([
    (0.885, 0.205, 0.130, 0.148, -0.004, 2.35),
    (0.930, 0.203, 0.129, 0.149, -0.004, 2.35),
    (0.985, 0.192, 0.125, 0.138, -0.006, 2.35),
    (1.045, 0.174, 0.122, 0.118, -0.008, 2.35),
    (1.110, 0.163, 0.121, 0.106, -0.010, 2.35),
    (1.180, 0.166, 0.124, 0.106, -0.012, 2.35),
    (1.250, 0.178, 0.132, 0.114, -0.014, 2.35),
    (1.320, 0.190, 0.138, 0.123, -0.016, 2.40),
    (1.375, 0.189, 0.131, 0.126, -0.020, 2.45),
    (1.425, 0.168, 0.107, 0.118, -0.026, 2.35),
    (1.465, 0.125, 0.080, 0.098, -0.032, 2.15),
    (1.500, 0.082, 0.066, 0.078, -0.030, 2.05),
    (1.530, 0.069, 0.064, 0.067, -0.026, 2.0),
    (1.555, 0.067, 0.064, 0.063, -0.022, 2.0)])
TORSO_TROUSERS = np.array([
    (0.830, 0.150, 0.098, 0.112, 0.000, 2.2),
    (0.870, 0.170, 0.108, 0.128, -0.002, 2.3),
    (0.920, 0.176, 0.112, 0.134, -0.004, 2.35),
    (0.970, 0.172, 0.112, 0.128, -0.005, 2.35),
    (1.020, 0.162, 0.111, 0.112, -0.006, 2.3),
    (1.060, 0.155, 0.110, 0.102, -0.008, 2.3),
    (1.075, 0.154, 0.110, 0.101, -0.008, 2.3)])


def J(n): return R.joint(n)


def _lerp(a, b, t): return np.asarray(a) + (np.asarray(b) - np.asarray(a)) * t


def arm_prims(side="r", extra=0.0):
    S, E, W = J(f"upperarm_{side}"), J(f"forearm_{side}"), J(f"hand_{side}")
    sx = 1 if side == "r" else -1
    fwd = np.array((0, 1, 0.0))
    e = extra
    nk = np.array((0.040 * sx, -0.046, 1.512)); acr = np.array((0.158 * sx, -0.034, 1.466))
    out = [ell(S + (0.004 * sx, 0.0, -0.022), (0.064 + e, 0.068 + e, 0.062 + e)), cone(nk, acr, .034 + e, .029 + e, fwd, 1.35),
           cone(_lerp(S, E, .05), _lerp(S, E, .42), .061 + e, .056 + e, fwd, 1.06),
           cone(_lerp(S, E, .42), _lerp(S, E, .80), .056 + e, .049 + e, fwd, 1.03),
           cone(_lerp(S, E, .80), E, .049 + e, .047 + e),
           cone(E, _lerp(E, W, .28), .048 + e, .050 + e, fwd, 1.0),
           cone(_lerp(E, W, .28), _lerp(E, W, .70), .050 + e, .041 + e, fwd, 1.0),
           cone(_lerp(E, W, .70), _lerp(E, W, .985), .041 + e, .035 + e, fwd, 1.05)]
    return out


def leg_prims(side="r", extra=0.0, to_floor=True):
    H, K, A = J(f"thigh_{side}"), J(f"calf_{side}"), J(f"foot_{side}")
    sx = 1 if side == "r" else -1
    o = lambda x, y, z=0: np.array((x * sx, y, z))
    e = extra
    out = [cone(H + o(-.002, -.004, .00), _lerp(H, K, .22) + o(.002, .004), .096 + e, .092 + e, (1, 0, 0), .97),
           cone(_lerp(H, K, .22) + o(.002, .004), _lerp(H, K, .62) + o(0, .006), .092 + e, .077 + e),
           cone(_lerp(H, K, .62) + o(0, .006), K + o(0, .004), .077 + e, .069 + e),
           cone(K + o(0, .002), _lerp(K, A, .28) + o(0, -.014), .068 + e, .068 + e),
           cone(_lerp(K, A, .28) + o(0, -.014), _lerp(K, A, .60) + o(0, -.012), .068 + e, .063 + e)]
    if to_floor: out.append(cone(_lerp(K, A, .60) + o(0, -.010), _lerp(K, A, .78) + o(0, .0), .063 + e, .064 + e))
    return out


def boot_prims(side="r"):
    A, B, T = J(f"foot_{side}"), J(f"toe_{side}"), J(f"toe_end_{side}") if False else R.TAIL[f"toe_{side}"]
    K = J(f"calf_{side}")
    f = R._n((T - A) * (1, 1, 0)); up = np.array((0, 0, 1.0))
    heel = A - f * .048
    P = lambda along, z, lat=0.0: np.array((A[0], A[1], 0)) + f * along + up * z + np.cross(f, up) * lat
    return [cone(_lerp(K, A, .62), A + up * .03, .054, .049, f, 1.12), cone(A + up * .03, P(-.012, .072), .049, .047, f, 1.12),
            cone(P(-.040, .052), P(.030, .052), .040, .041), cone(P(.02, .070), P(.105, .050), .043, .037), cone(P(.105, .048), P(.178, .042), .040, .033),
            cone(P(.060, .040, .006), P(.150, .040, .008), .040, .040), cone(P(-.045, .030), P(.150, .030, .003), .034, .036)]


def head_prims(extra=0.0):
    e = extra
    return [ell((0, -.028, 1.706), (.081 + e, .097 + e, .094 + e)), ell((0, .012, 1.690), (.074 + e, .080 + e, .090 + e)), ell((0, .036, 1.630), (.054 + e, .058 + e, .070 + e)),
            ell((0, .020, 1.606), (.056 + e, .060 + e, .048 + e)), cone((0, .086, 1.676), (0, .098, 1.646), .010 + e, .014 + e), cone((-.030, .078, 1.700), (.030, .078, 1.700), .014 + e, .014 + e),
            cone((0, -.040, 1.50), (0, -.018, 1.62), .062 + e, .057 + e)]


# ---------------------------------------------------------------- the right hand, relaxed and half closed, in a thin padded glove
def hand_frame(side="r"):
    O = J("hand_r"); return lambda al, th, pa: O + al * R.HAND_DIR + th * R.HAND_THUMB + pa * R.HAND_PALM


FINGERS = {  # knuckle position (along, thumb side, palm side), segment lengths, radii at knuckle / middle / end joint / tip, splay toward the thumb in degrees
    "index": ((.0935, .0275, .001), (.0440, .0265, .0225), (.0105, .0095, .0088, .0080), 3.0),
    "middle": ((.0965, .0065, -.001), (.0480, .0300, .0235), (.0108, .0098, .0090, .0082), 0.5),
    "ring": ((.0925, -.0140, .000), (.0445, .0285, .0230), (.0102, .0093, .0086, .0078), -2.5),
    "pinky": ((.0845, -.0335, .003), (.0350, .0215, .0205), (.0092, .0084, .0078, .0071), -6.0)}
CURL = {"index": (24, 34, 22), "middle": (31, 40, 26), "ring": (36, 43, 28), "pinky": (39, 44, 28)}


def finger_joints(name, curl=None):
    """Joint positions in hand coordinates (along, thumb, palm)."""
    base, seg, rad, splay = FINGERS[name]; c = curl or CURL[name]
    p = np.array(base, float); pts = [p]; a = 0.0
    for l, d in zip(seg, c):
        a += np.radians(d); s = np.radians(splay)
        p = p + l * np.array((np.cos(a) * np.cos(s), np.sin(s) * np.cos(a * .5), np.sin(a))); pts.append(p)
    return np.array(pts), np.array(rad)


THUMB = [np.array(p) for p in ((.022, .020, .010), (.052, .038, .024), (.080, .049, .034), (.104, .051, .040))]
THUMB_R = (.0165, .0135, .0118, .0100)


def hand_prims(glove=0.0012):
    P = hand_frame(); g = glove; groups = []
    palm = [cone(P(.010, .000, .000), P(.078, .0225, -.001), .0195 + g, .0135 + g, R.HAND_PALM, .92), cone(P(.012, -.002, .000), P(.082, .0050, -.002), .0195 + g, .0140 + g, R.HAND_PALM, .92),
            cone(P(.012, -.006, .001), P(.078, -.0140, .000), .0185 + g, .0135 + g, R.HAND_PALM, .92), cone(P(.012, -.010, .003), P(.070, -.0320, .003), .0175 + g, .0125 + g, R.HAND_PALM, .95),
            ell(P(.040, .024, .015), (.030 + g, .015 + g, .0155 + g), np.array([R.HAND_DIR, R.HAND_THUMB, R.HAND_PALM]).T), ell(P(.042, -.025, .012), (.030 + g, .013 + g, .013 + g), np.array([R.HAND_DIR, R.HAND_THUMB, R.HAND_PALM]).T)]
    groups.append((.012, palm))
    for n in FINGERS:
        q, r = finger_joints(n); W = [P(*x) for x in q]
        back = W[0] - R.HAND_DIR * .020 + R.HAND_PALM * .002
        groups.append((.0035, [cone(back, W[0], r[0] * 1.02 + g, r[0] * 1.10 + g)] + [cone(W[i], W[i + 1], r[i] * (1.07 if i else 1.06) + g, r[i + 1] + g) for i in range(3)]))
    T = [P(*p) for p in THUMB]
    groups.append((.006, [cone(T[i], T[i + 1], THUMB_R[i] + g, THUMB_R[i + 1] + g) for i in range(3)]))
    return groups


def build(part):
    if part == "shirt":
        return mesh([(.02, arm_prims("r", .004)), (.02, arm_prims("l", .004))], .004, torso=TORSO_SHIRT, k_torso=.060)
    if part == "trousers":
        return mesh([(.02, leg_prims("r", .004)), (.02, leg_prims("l", .004))], .004, torso=TORSO_TROUSERS, k_torso=.040)
    if part == "boot_r":
        sole = lambda X, Y, Z: -Z
        return mesh([(.020, boot_prims("r"))], .0025, clip=sole)
    if part == "head": return mesh([(.030, head_prims(.003))], .0025)
    if part == "hand_r":
        g = hand_prims(); return mesh([g[0]] + g[1:], .0011, k_all=.008, pad=.01)
    if part == "body":                                         # one closed skin under all clothes: carries the reference weights
        g = [(.02, arm_prims("r")), (.02, arm_prims("l")), (.02, leg_prims("r")), (.02, leg_prims("l")), (.03, head_prims()), (.02, boot_prims("r")), (.02, [q for q in _mirror_prims(boot_prims("r"))])]
        h = hand_prims(0.0); g += [(k, p) for k, p in h] + [(k, _mirror_prims(p)) for k, p in h]
        return mesh(g, .005, torso=TORSO_SHIRT, k_torso=.045, k_all=.012)
    raise SystemExit("unknown part " + part)


def _mirror_prims(ps):
    out = []
    for q in ps:
        q = q.copy()
        if q[0] == CONE: q[2] *= -1; q[5] *= -1; q[10] *= -1
        else: q[2] *= -1; q[8] *= -1; q[11] *= -1; q[14] *= -1
        out.append(q)
    return out


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for part in (sys.argv[2:] or ["shirt", "trousers", "boot_r", "head", "hand_r", "body"]):
        t = time.time(); v, f = build(part); np.savez_compressed(f"{out}/{part}.npz", v=v.astype(np.float32), f=f.astype(np.int32))
        print(f"{part}: {len(v)} verts {len(f)} tris, {np.round(v.min(0), 3)} .. {np.round(v.max(0), 3)}, {time.time() - t:.1f}s", flush=True)

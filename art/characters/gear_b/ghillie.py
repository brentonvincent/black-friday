"""gear_b: the Marksman's ghillie suit - camo netting from the garden center over the clothes, a hood and a cape of the same net, a veil, and hundreds of cut-out cards with plastic leaves, net scraps, burlap threads and grass
that hang from it. Used by gear_b_looks.py (runs inside Blender). Pictures: gear_b/leaves.py."""
from gear_common import *
IX = BW.IX; H = {k: np.array(v, float) for k, v in R.HEAD.items()}; TILE = .16
CELLS = dict(ivy=[(0, 0), (0, 2), (3, 3)], maple=[(0, 1)], sprig=[(0, 3)], rag=[(1, 0), (1, 1), (1, 2), (1, 3)], burlap=[(2, 0), (2, 1), (2, 2), (2, 3)], fern=[(3, 0)], grass=[(3, 1)], dry=[(3, 2)])


def materials():
    mat("gb_net", albedo="tex/gb_net_a", normal="tex/gb_net_n", orm="tex/gb_net_orm", tint=(.92, .92, .88), rough=1., metal=1., mode="mask", two_sided=True, sheen=.1, surface="cloth"); mat("gb_veil", "gb_net", tint=(.40, .42, .34), uv_scale=1.)
    mat("gb_leaf", albedo="tex/gb_leaf_a", normal="tex/gb_leaf_n", orm="tex/gb_leaf_orm", tint=(.95, .95, .92), rough=1., metal=1., mode="mask", two_sided=True, surface="cloth")


def wrap_uv(P, W_):
    """Way around and along the body part a point belongs to, in tiles."""
    out = np.zeros((len(P), 2)); best = np.argmax(W_, 1); names = R.NAMES
    for i, b in enumerate(best):
        n = names[b]; sd = n[-2:] if n[-2:] in ("_r", "_l") else "_r"; m = 1 if sd == "_r" else -1
        A, B, rad = {"upperarm": ("upperarm", "forearm", .065), "forearm": ("forearm", "hand", .05), "hand": ("forearm", "hand", .05), "thigh": ("thigh", "calf", .09), "calf": ("calf", "foot", .075), "foot": ("calf", "foot", .075)}.get(n[:-2], (None, None, .16))
        if A is None: q = P[i] - (0, -.02, 0); out[i] = (np.arctan2(q[0], q[1]) * .155, q[2]); continue
        a, b_ = H[A + sd], H[B + sd]; ax = unit(b_ - a); q = P[i] - a; t = q @ ax; e = q - ax * t; f = unit(np.array((0, 1., 0)) - ax * ax[1]); r = np.cross(ax, f); out[i] = (np.arctan2(e @ r, e @ f) * rad, t)
    return out / TILE


def net_over(f, parts, off, keep_ratio, name):
    """A copy of the clothes, lifted, thinned out, with the net on it."""
    ob = shell(parts, lambda x, y, z: z < 1.50 and z > .16, off, 0., name, "gb_net", 1); d = ob.modifiers.new("d", "DECIMATE"); d.ratio = keep_ratio; apply_modifiers(ob); P = points(ob); W_ = f.car.at(P); uv = wrap_uv(P, W_); me = ob.data; L = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", L); u = uv[L].reshape(-1, 2); st = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", st); n = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", n)
    for a, k in zip(st, n):                                             # across the seam at the back: no face may jump around the whole limb
        q = u[a:a + k]
        for c in (0, 1): q[:, c] -= np.round((q[:, c] - q[0, c]) / 2.2) * 2.2 if np.ptp(q[:, c]) > 1.2 else 0
    me.uv_layers[0].data.foreach_set("uv", u.astype(np.float32).reshape(-1)); return ob


def net_grid(P, name, m="gb_net", scale=1., shift=(0, 0)):
    """Sheet of net from a grid of points in meters (rows from top to bottom)."""
    P = np.asarray(P, float); n, k = P.shape[:2]; x = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[n // 2], axis=0), axis=1))]); y = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); uv = np.stack(np.meshgrid(x, -y), 2).reshape(-1, 2) / TILE * scale + shift; F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(k - 1)]; X = P.reshape(-1, 3); f = np.array(F); g = np.cross(X[f[:, 2]] - X[f[:, 0]], X[f[:, 3]] - X[f[:, 1]]); out = X[f].mean(1) - (0, -.03, 0); F = [q[::-1] for q in F] if (g[:, :2] * out[:, :2]).sum() < 0 else F; return obj(name, P.reshape(-1, 3), F, uv, m)


def push(P, B, off):
    """Moves points out of the clothes until they lie `off` above them."""
    Q = np.array(P, float); s = Q.shape; Q = Q.reshape(-1, 3)
    for i, p in enumerate(Q):
        for _ in range(2):
            c, n, d = B.near(p); d = d if (p - c) @ n >= 0 else -d
            if d < off: p = c + n * off
        Q[i] = p
    return Q.reshape(s)


def cards(f, anchors, rng):
    """anchors: list of (point, normal, down, kind, width, length, lift degrees, turn degrees). Every card: 3 x 2 points... bent away from the body, tip hanging back."""
    V, F, U, N, W_ = [], [], [], [], []; car = f.car.at(np.array([a[0] for a in anchors]))
    for i, (p, n, dn, kind, w, l, lift, turn) in enumerate(anchors):
        r, c = CELLS[kind][int(rng.integers(len(CELLS[kind])))]; dn = unit(dn - n * (dn @ n)); s = np.cross(dn, n); a = np.radians(turn); dn, s = dn * np.cos(a) + s * np.sin(a), s * np.cos(a) - dn * np.sin(a); a1, a2 = np.radians(lift), np.radians(lift * rng.uniform(-.2, .5)); d1, d2 = dn * np.cos(a1) + n * np.sin(a1), dn * np.cos(a2) + n * np.sin(a2); mid = p + d1 * l * .5; end = mid + d2 * l * .5; cup = rng.uniform(.04, .16) * w; o = len(V); fl = rng.random() < .5
        for q, nn in ((p, n), (mid, unit(np.cross(s, -d1))), (end, unit(np.cross(s, -d2)))):
            for u in (-.5, 0, .5): V.append(q + s * u * w + n * (cup if u == 0 and q is not p else 0)); N.append(unit(n * .55 + unit(np.cross(d1, s)) * np.sign(np.cross(d1, s) @ n + 1e-6) * .6 + s * u * .8))
        g = np.cross(d1, s) @ n > 0                                     # the front of the card looks away from the body (the game turns the light around on the back)
        for j in range(2):
            for k in range(2): q = (o + j * 3 + k, o + (j + 1) * 3 + k, o + (j + 1) * 3 + k + 1, o + j * 3 + k + 1); F.append(q if g else q[::-1])
        e = .006
        for j in range(3):
            for k in range(3): u = k / 2; u = 1 - u if fl else u; U.append(((c + e + u * (1 - 2 * e)) / 4, 1 - (r + e + j / 2 * (1 - 2 * e)) / 4))
        W_ += [car[i]] * 9
    ob = obj("leafcards", V, F, np.array(U), "gb_leaf"); me = ob.data; me.normals_split_custom_set_from_vertices([tuple(x) for x in N]); return ob, np.array(W_)


def scatter(B, rng, want, dist, region):
    """Poisson-like points on a surface: region(p, n) -> chance 0..1."""
    T = np.array([[q[0], q[k], q[k + 1]] for q in B.F for k in range(1, len(q) - 1)]); P = B.V[T]; ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); cdf = np.cumsum(ar) / ar.sum(); out = []; cell = {}
    for _ in range(want * 30):
        t = int(np.searchsorted(cdf, rng.random())); a, b = rng.random(2); a, b = (1 - a, 1 - b) if a + b > 1 else (a, b); p = P[t, 0] + (P[t, 1] - P[t, 0]) * a + (P[t, 2] - P[t, 0]) * b; n = unit(np.cross(P[t, 1] - P[t, 0], P[t, 2] - P[t, 0])); q = region(p, n)
        if rng.random() > q: continue
        k = tuple(np.floor(p / dist).astype(int)); near = [x for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for x in cell.get((k[0] + dx, k[1] + dy, k[2] + dz), [])]
        if any(np.linalg.norm(p - x) < dist * (1.25 - .5 * q) for x in near): continue
        cell.setdefault(k, []).append(p); out.append((p, n))
        if len(out) >= want: break
    return out


LIGHT = (-.062, .146, 1.772)                                              # his red light: clipped to the brow of the hood


def covers(a, at=LIGHT):
    """Would this card hang in front of the light, seen from the front or from 40 degrees to either side?"""
    p, n, dn, kind, w, l, lift, turn = a; L = np.array(at)
    if np.linalg.norm(p - L) > .20: return False
    dn = unit(dn - n * (dn @ n)); d = dn * np.cos(np.radians(lift)) + n * np.sin(np.radians(lift))
    for g in (-40, 0, 40):
        v = np.array((np.sin(np.radians(g)), np.cos(np.radians(g)), 0)); x = np.array((v[1], -v[0], 0))
        for t in np.linspace(0, 1, 7):
            q = p + d * l * t - L
            if q @ v > -.012 and abs(q @ x) < w * .5 + .008 and abs(q[2]) < .014: return True
    return False


def suit(f, seed=3, green=1., density=1.):
    """Net, hood, cape, veil and leaves on the dressed base person."""
    materials(); rng = np.random.default_rng(seed); B = body(("shirt", "trousers", "hood")); f.add(net_over(f, ("shirt",), .010, .42, "net_shirt"), "body", keep=.8); f.add(net_over(f, ("trousers",), .010, .40, "net_trousers"), "body", keep=.8)
    # hood: over the crown, down the neck, spread over the shoulders; open in front
    A = np.radians(np.linspace(36, 324, 17)); S = []
    for k, (z, rx, ry, cy, o) in enumerate(((1.838, .004, .004, -.018, 0), (1.832, .046, .056, -.018, 0), (1.810, .088, .108, -.018, 0), (1.755, .116, .142, -.018, 0), (1.690, .122, .150, -.024, 0), (1.625, .118, .140, -.034, 0), (1.560, .128, .138, -.040, 0), (1.500, .176, .146, -.040, 0), (1.455, .232, .160, -.036, 0), (1.395, .262, .176, -.034, 0))): S.append([(np.sin(a) * rx, cy + np.cos(a) * ry * (1. if np.cos(a) < 0 else .86), z - (.016 * np.cos(a) if 0 < k < 4 else 0) + rng.normal(0, .006)) for a in A])
    S = push(np.array(S), B, .016); hood = net_grid(S, "hood_net"); n0 = np.array([(p - (0, -.03, p[2])) for p in S.reshape(-1, 3)]); n0 /= np.linalg.norm(n0, axis=1, keepdims=True) + 1e-9; hood2 = net_grid(S + n0.reshape(S.shape) * .012, "hood_net2", shift=(.37, .21)); hood3 = net_grid(S + n0.reshape(S.shape) * .021, "hood_net3", shift=(.71, .6)); W_ = lambda ob: _hood_w(f, points(ob))
    from gear_b_looks import wear
    for ob in (hood, hood2, hood3): wear(f, ob, W_(ob), 1., True)
    # brow roll: the front border of the hood, and the veil below it
    br = np.array([[(np.sin(a) * .108, .012 + np.cos(a) * .125, 1.768 - .045 * abs(np.sin(a)) ** 2 - .024 * k) for a in np.radians(np.linspace(-62, 62, 9))] for k in range(2)]); wear(f, net_grid(br, "brow", shift=(.2, .4)), W_(net_grid(br, "tmp")), 1., True)
    V_ = np.array([[(np.sin(a) * (.106 + .030 * k), -.004 + np.cos(a) * (.128 + .016 * np.sin(k * 3.1)) - .010 * k * k, 1.772 - .040 * abs(np.sin(a)) ** 2 - .320 * k - .02 * np.sin(a * 5)) for a in np.radians(np.linspace(-64, 64, 9))] for k in np.linspace(0, 1, 7)]); veil = net_grid(V_, "veil", "gb_veil", 2.4); veil2 = net_grid(V_ * (1, 1, 1) - (0, .009, 0), "veil2", "gb_veil", 2.7, (.4, .3)); [wear(f, ob, _hood_w(f, points(ob)), 1.4, True) for ob in (veil, veil2)]
    # cape: from the shoulders down over the back to the thighs
    A = np.radians(np.linspace(76, 284, 13)); C = push(np.array([[(np.sin(a) * rx, -.030 + np.cos(a) * ry, z + rng.normal(0, .012) * (z < 1.0)) for a in A] for z, rx, ry in ((1.44, .235, .165), (1.36, .240, .180), (1.26, .232, .185), (1.16, .222, .185), (1.06, .222, .190), (.96, .230, .200), (.86, .238, .212), (.78, .242, .222))]), B, .030); wear(f, net_grid(C, "cape"), "body", 1., True); wear(f, net_grid(C + unit_rows(C) * .016, "cape2", shift=(.5, .3)), "body", 1., True)
    # leaves: what kind goes where
    def region(p, n):
        x, y, z = p; ax = abs(x)
        if z > 1.80 or z < .20: return 0.
        arm = ax > .25 and z > 1.0; hand = ax > .47
        if hand: return 0.
        if z > 1.56: return 0.                                          # the head gets its own
        q = .62 if arm else 1. if z > 1.38 else .75 if y < 0 else .42 if z > 1.02 else .40 if z > .55 else .26
        if n[2] < -.35: q *= .15
        if z < 1.0 and ax < .06: q *= .1
        if arm and n[1] > .5: q *= .6
        return q
    pts = scatter(B, rng, int(300 * density), .062, region); Hd = Surface(S.reshape(-1, 3), [(i * 17 + j, (i + 1) * 17 + j, (i + 1) * 17 + j + 1, i * 17 + j + 1) for i in range(9) for j in range(16)]); hp = scatter(Hd, rng, int(125 * density), .043, lambda p, n: 0. if p[2] > 1.832 else 1. if p[2] > 1.45 else .8); Cs = Surface(C.reshape(-1, 3), [(i * 13 + j, (i + 1) * 13 + j, (i + 1) * 13 + j + 1, i * 13 + j + 1) for i in range(7) for j in range(12)]); cp = scatter(Cs, rng, int(95 * density), .070, lambda p, n: 1.); A_ = []
    def add(p, n, zone):
        x, y, z = p; n = n if zone == "body" else n * np.sign(n @ (p - (0, -.03, p[2])) + 1e-6); s = np.sign(x) or 1; arm = zone == "body" and abs(x) > .25 and z > 1.0; dn = np.array((0, 0, -1.)); dn = unit((s * .55, 0, -1.)) if arm else dn
        if abs(n[2]) > .55: dn = unit((x, y + .02, -.35 * np.hypot(x, y + .02) - .01))
        big = zone != "body" or z > 1.35; kd = rng.choice(["rag", "burlap", "ivy", "maple", "sprig", "fern", "grass", "dry"], p=np.array([.27, .22, .19 * green, .07 * green, .08 * green, .05 * green, .06, .06]) / (.61 + .39 * green)); w, l = dict(rag=(.115, .135), burlap=(.120, .175), ivy=(.110, .115), maple=(.120, .120), sprig=(.090, .110), fern=(.085, .125), grass=(.105, .140), dry=(.100, .105))[kd]; k = rng.uniform(.80, 1.22) * (1.06 if big else .86); A_.append((p + n * .012, n, dn, kd, w * k, l * k, rng.uniform(6, 34) * (1.25 if big else .8), rng.normal(0, 24)))
    for p, n in pts: add(p, n, "body")
    for p, n in hp: add(p, n, "hood")
    for p, n in cp: add(p, n, "cape")
    for a in np.radians(np.linspace(-52, 52, 9)):                       # fringe over the brow and beside the face
        p = np.array((np.sin(a) * .112, .010 + np.cos(a) * .132, 1.785 - .035 * np.sin(a) ** 2)); A_.append((p, unit((np.sin(a), np.cos(a), .25)), np.array((0, 0, -1.)), ("burlap", "rag", "ivy", "sprig")[int(rng.integers(4))], .085, .070 + .055 * abs(np.sin(a)), 24, rng.normal(0, 14)))
    A_ = [a for a in A_ if not covers(a)]; ob, w = cards(f, A_, rng); P = points(ob); hd = np.array([a[0] for a in A_]); hw = _hood_w(f, hd); wm = np.repeat(np.where((hd[:, 2] > 1.44)[:, None] & (np.abs(hd[:, 0]) < .27)[:, None], hw, f.car.at(hd)), 9, 0); wear(f, ob, wm, 1.6, True); print(f"[gear] {f.name}: {len(A_)} cards of leaves")


def unit_rows(C): q = C - np.stack([C[..., 0] * 0, C[..., 1] * 0 - .03, C[..., 2]], -1); return q / (np.linalg.norm(q, axis=-1, keepdims=True) + 1e-9)


def _hood_w(f, P):
    """The hood turns with the head and settles on the shoulders."""
    w = f.car.at(P); k = np.clip((P[:, 2] - 1.47) / .13, 0, 1); k = k * k * (3 - 2 * k); h = np.zeros_like(w); h[:, IX["head"]] = 1; return w * (1 - k)[:, None] + h * k[:, None]

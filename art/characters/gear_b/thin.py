"""gear_b: detail levels for a whole dressed person. Helper Python (~/gen3d/.venv/bin/python), called by gear_b_looks.levels() while gear_fit.py builds a look.
    thin.py <in.npz> <out.npz>
Four steps, over all parts of the person at once, so that every triangle is spent where it can be seen:
1. unseen: takes away the triangles that nobody can see in any of POSES from any side (the back of a plate, cloth under padding), except a rim of two rows around everything visible.
2. inner sides: the game does not draw the back of a surface. Where one could look right through the person that way (into a helmet beside the face, under a shoulder pad), the surface gets an inner side of its own, darker than the outside.
3. collapse: edges give way in the order of the error they make. The error is measured in millimeters in several poses, so elbows and knees keep the rows they need to bend; it also counts shading (normals) and prints (texture places).
   A corner always moves onto another corner of the same mesh: weights and normals stay exactly those of the model, open rims only get shorter along themselves, and where a texture seam is crossed the picture shifts by the length of the edge at most.
4. fit: from the second level on the corners move a little so that the few triangles run through the middle of the old surface (otherwise boots and arms get thinner), and layers move apart by `lift`."""
import heapq, os, sys, time
import numpy as np, numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
nb.set_num_threads(4)
BEND = (("aim_rifle", .3), ("heavy_walk", .35), ("sprint_f", .15), ("crouch_walk", .3))
POSES = BEND + (("idle_rifle", .3), ("walk_f", .1), ("walk_f", .65), ("run_f", .1), ("run_f", .45), ("sprint_f", .45), ("heavy_walk", .9), ("heavy_fire", .1), ("stagger", .25), ("stagger", .6), ("crouch_idle", .3), ("shield_walk", .3), ("melee", .3), ("melee", .55), ("throw", .5), ("throw", .8), ("reload_rifle", 1.),
                ("knockdown", .6), ("knockdown", 1.4), ("death_f", .4), ("death_f", 1.2), ("death_b", .5), ("death_b", 1.4), ("death_side", .6), ("handler_point", .8), ("hit_front", .15), ("hit_back", .15), ("hit_head", .15), ("vault", .4), ("rappel", .5), ("use", .5), ("sabotage", .8))


@nb.njit(cache=True, parallel=True, fastmath=True)
def _seen(P, T, both, solid, D, res, deep):
    """What is seen in which picture: P (poses, points, 3), D (directions, 3). Returns per picture and triangle: seen; number of pixels in which its BACK stands in the way and nothing of the person follows within `deep` (the game does not draw backs: there one would look right through him)."""
    nj = P.shape[0] * len(D); out = np.zeros((nj, len(T)), nb.boolean); hole = np.zeros((nj, len(T)), np.uint16)
    for j in nb.prange(nj):
        p = P[j // len(D)]; d = D[j % len(D)]; r = np.array((-d[1], d[0], 0.)); l = np.sqrt((r * r).sum()); r = r / l if l > 1e-4 else np.array((1., 0., 0.)); u = np.array((d[1] * r[2] - d[2] * r[1], d[2] * r[0] - d[0] * r[2], d[0] * r[1] - d[1] * r[0]))
        n = len(p); S = np.empty((n, 3)); lo0 = 1e9; lo1 = 1e9; hi0 = -1e9; hi1 = -1e9
        for i in range(n):
            a = p[i, 0] * r[0] + p[i, 1] * r[1] + p[i, 2] * r[2]; b = p[i, 0] * u[0] + p[i, 1] * u[1] + p[i, 2] * u[2]; S[i, 0] = a; S[i, 1] = b; S[i, 2] = -(p[i, 0] * d[0] + p[i, 1] * d[1] + p[i, 2] * d[2]); lo0 = min(lo0, a); lo1 = min(lo1, b); hi0 = max(hi0, a); hi1 = max(hi1, b)
        W = int((hi0 - lo0) / res) + 3; H = int((hi1 - lo1) / res) + 3; Z = np.full((H, W), 1e9); Id = np.full((H, W), -1, np.int64); Zb = np.full((H, W), 1e9); Ib = np.full((H, W), -1, np.int64)
        for i in range(n): S[i, 0] = (S[i, 0] - lo0) / res + 1; S[i, 1] = (S[i, 1] - lo1) / res + 1
        for step in range(2):                                             # solid things first; what one can look through is drawn over them and hides nothing
            for i in range(len(T)):
                if solid[i] != (step == 0): continue
                x0, y0, z0 = S[T[i, 0]]; x1, y1, z1 = S[T[i, 1]]; x2, y2, z2 = S[T[i, 2]]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0); back = ar < 0 and not both[i]
                if abs(ar) < 1e-9 or (back and step): continue
                ia = 1 / ar
                for y in range(max(int(np.floor(min(y0, y1, y2))), 0), min(int(np.ceil(max(y0, y1, y2))), H - 1) + 1):
                    for x in range(max(int(np.floor(min(x0, x1, x2))), 0), min(int(np.ceil(max(x0, x1, x2))), W - 1) + 1):
                        w1 = ((x + .5 - x0) * (y2 - y0) - (x2 - x0) * (y + .5 - y0)) * ia; w2 = ((x1 - x0) * (y + .5 - y0) - (x + .5 - x0) * (y1 - y0)) * ia
                        if w1 < 0 or w2 < 0 or w1 + w2 > 1: continue
                        z = z0 + (z1 - z0) * w1 + (z2 - z0) * w2
                        if back:
                            if z < Zb[y, x]: Zb[y, x] = z; Ib[y, x] = i
                        elif step == 0:
                            if z < Z[y, x]: Z[y, x] = z; Id[y, x] = i
                        elif z < Z[y, x]: out[j, i] = True
        for y in range(H):
            for x in range(W):
                if Id[y, x] >= 0: out[j, Id[y, x]] = True
                if Ib[y, x] >= 0 and Zb[y, x] < Z[y, x] - deep: hole[j, Ib[y, x]] += 1
    return out, hole


def unseen(P, F, both, solid, views=46, res=.0022):
    """Three masks: triangles that can go at every level (nobody sees them or a neighbor), those that can go from the second level on (nobody sees them; small ones next to a visible one stay, a picture may have missed them), and those whose back lets one look right through the person."""
    k = np.arange(views) + .5; z = 1 - 2 * k / views; a = k * 2.399963; s = np.sqrt(1 - z * z); D = np.stack([np.cos(a) * s, np.sin(a) * s, z], 1); see, hole = _seen(P, F, both, solid, D, res, .13); y, u = np.meshgrid(np.arange(0, 360, 24.), (-15., 5., 25., 45.)); y = np.radians(180 - y - u * .3).ravel(); u = np.radians(u).ravel(); E = np.stack([np.sin(y) * np.cos(u), -np.cos(y) * np.cos(u), np.sin(u)], 1); more, gap = _seen(P[:1], F, both, solid, E, res, .13); see = see.any(0) | more.any(0); v = np.zeros(P.shape[1], bool); v[F[see]] = True; near = v[F].any(1); p = P[0][F]; size = np.linalg.norm(p - np.roll(p, 1, 1), axis=2).max(1); return ~near, ~see & ~(near & (size < .010)), np.concatenate([hole[np.tile(D[:, 2] > -.45, len(P))], gap])          # nobody looks at him from straight below


@nb.njit(cache=True)
def _quad(q, p): return max(0., q[0] * p[0] * p[0] + q[1] * p[1] * p[1] + q[2] * p[2] * p[2] + 2 * (q[3] * p[0] * p[1] + q[4] * p[0] * p[2] + q[5] * p[1] * p[2] + q[6] * p[0] + q[7] * p[1] + q[8] * p[2]) + q[9])


@nb.njit(cache=True)
def _plane(q, n, d, w): q[0] += w * n[0] * n[0]; q[1] += w * n[1] * n[1]; q[2] += w * n[2] * n[2]; q[3] += w * n[0] * n[1]; q[4] += w * n[0] * n[2]; q[5] += w * n[1] * n[2]; q[6] += w * n[0] * d; q[7] += w * n[1] * d; q[8] += w * n[2] * d; q[9] += w * d * d


@nb.njit(cache=True)
def _cross(a, b): return np.array((a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]))


@nb.njit(cache=True)
def _closest(p, a, b, c):
    """Closest point of a triangle as shares of its corners."""
    ab = b - a; ac = c - a; ap = p - a; d1 = (ab * ap).sum(); d2 = (ac * ap).sum()
    if d1 <= 0 and d2 <= 0: return 1., 0., 0.
    bp = p - b; d3 = (ab * bp).sum(); d4 = (ac * bp).sum()
    if d3 >= 0 and d4 <= d3: return 0., 1., 0.
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: v = d1 / (d1 - d3); return 1 - v, v, 0.
    cp = p - c; d5 = (ab * cp).sum(); d6 = (ac * cp).sum()
    if d6 >= 0 and d5 <= d6: return 0., 0., 1.
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: w = d2 / (d2 - d6); return 1 - w, 0., w
    va = d3 * d6 - d5 * d4
    if va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0: w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return 0., 1 - w, w
    s = 1 / (va + vb + vc); return 1 - vb * s - vc * s, vb * s, vc * s


@nb.njit(cache=True)
def _around(u, F, alive, head, nxt, nid, cnt):
    """Neighbors of a corner and how many triangles share the edge to each. Returns (neighbors, triangles)."""
    k = 0; m = 0; c = head[u]
    while c >= 0:
        f = c // 3; i = c % 3; c = nxt[c]
        if not alive[f]: continue
        m += 1
        for e in (1, 2):
            x = F[f, (i + e) % 3]; j = 0
            while j < k and nid[j] != x: j += 1
            if j == k:
                if k >= len(nid): return -1, m
                nid[k] = x; cnt[k] = 1; k += 1
            else: cnt[j] += 1
    return k, m


@nb.njit(cache=True)
def _place(w, g, v, F, C, G, alive, head, nxt, wn, wu, pu, pa, pb, pv, ca, cb, Ln, Lu):
    """Which texture corner a triangle of piece g gets when its corner w moves to point v: one that v has in the same piece of the texture, or its own (the picture then shifts a little). Returns (corner, squared error at the old place)."""
    s, t, r = _closest(pu, pv, pa, pb); d = s * pv + t * pa + r * pb - pu; d2 = (d * d).sum(); best = 1e9; at = w; c = head[v]; first = True
    while c >= 0 or first:
        if first: x = w; first = False
        else:
            f = c // 3; x = C[f, c % 3]; c = nxt[c]
            if not alive[f] or G[f] != g or x == w: continue
        dn = s * wn[x] + t * wn[ca] + r * wn[cb]; dn = dn / (np.sqrt((dn * dn).sum()) + 1e-9) - wn[w]; du = s * wu[x] + t * wu[ca] + r * wu[cb] - wu[w]; e = d2 + Ln * Ln * (dn * dn).sum() + Lu * Lu * (du * du).sum()
        if e < best: best = e; at = x
    return at, best


@nb.njit(cache=True)
def _best(u, P, F, C, G, alive, head, nxt, Q, A, acc, size, wn, wu, Ln, Lu, buf, only=-1):
    """Cheapest neighbor onto which this corner can move: (cost, neighbor, error in meters). only = just look at this neighbor."""
    nid, cnt, vn = buf[0], buf[1], buf[2]; none = (1e9, -1, 0.); k, m = _around(u, F, alive, head, nxt, nid, cnt)
    if k <= 2 or k > 60: return none
    bnd = 0
    for j in range(k):
        if cnt[j] > 2: return none
        bnd += cnt[j] == 1
    if bnd not in (0, 2) or k != m + (bnd > 0): return none
    K = P.shape[1]; best = 1e9; at = -1; err = 0.; pu = P[u, 0]; loose = .04 if size[u] < .1 else 1.                                  # inner sides are dark: shading and print hardly count
    for j in range(k):
        if (bnd and cnt[j] != 1) or (only >= 0 and nid[j] != only): continue
        v = nid[j]; pv = P[v]; E = 0.
        for q in range(K): E = max(E, _quad(Q[u, q], pv[q]) + _quad(Q[v, q], pv[q]))
        E /= A[u] + A[v]
        if E * size[u] >= best: continue
        common = 0; c = head[v]; ne = 0                                   # neighbors of both: exactly the third corners of the triangles at this edge, otherwise the surface would be folded onto itself
        while c >= 0:
            f = c // 3; i = c % 3; c = nxt[c]
            if not alive[f]: continue
            for e in (1, 2):
                x = F[f, (i + e) % 3]; q = 0
                while q < ne and vn[q] != x: q += 1
                if q == ne and ne < len(vn): vn[ne] = x; ne += 1
        for q in range(ne):
            for i in range(k):
                if nid[i] == vn[q]: common += 1
        if common != cnt[j]: continue
        worst = 0.; c = head[u]; ok = True                                # the triangles that stay around u
        while c >= 0 and ok:
            f = c // 3; i = c % 3; c = nxt[c]
            if not alive[f]: continue
            a = F[f, (i + 1) % 3]; b = F[f, (i + 2) % 3]
            if a == v or b == v: continue
            w = C[f, i]; ca = C[f, (i + 1) % 3]; cb = C[f, (i + 2) % 3]; w2, e2 = _place(w, G[f], v, F, C, G, alive, head, nxt, wn, wu, pu, P[a, 0], P[b, 0], pv[0], ca, cb, Ln, Lu); worst = max(worst, e2 * loose)
            if (E + worst * .25) * size[u] >= best: ok = False; break
            for q in range(K):
                n0 = _cross(P[a, q] - P[u, q], P[b, q] - P[u, q]); n1 = _cross(P[a, q] - pv[q], P[b, q] - pv[q]); l0 = np.sqrt((n0 * n0).sum()); l1 = np.sqrt((n1 * n1).sum())
                if l1 < 2e-8: ok = False; break
                if l0 > 2e-8 and (n0 * n1).sum() < (.25 if q == 0 else .1) * l0 * l1: ok = False; break
                if q == 0:
                    s0 = (n0 * (wn[w] + wn[ca] + wn[cb])).sum() / max(l0, 1e-12); s1 = (n1 * (wn[w2] + wn[ca] + wn[cb])).sum() / l1
                    if s1 < 1. and s1 < s0 - .15: ok = False; break
                    ab = ((P[a, 0] - P[b, 0]) ** 2).sum(); e0 = max(ab, ((P[a, 0] - pu) ** 2).sum(), ((P[b, 0] - pu) ** 2).sum()); e1 = max(ab, ((P[a, 0] - pv[0]) ** 2).sum(), ((P[b, 0] - pv[0]) ** 2).sum())
                    if l1 / e1 < .03 and l1 / e1 < .7 * l0 / max(e0, 1e-12): ok = False; break
        if not ok: continue
        e = .5 * np.sqrt(worst); cost = (E + (acc[u] + e) ** 2) * size[u] + 1e-12 * ((pv[0] - pu) ** 2).sum()
        if cost < best: best = cost; at = v; err = e
    return best, at, err


@nb.njit(cache=True)
def _rims(P, F, C, G, soft, alive, head, nxt, Q, done, late):
    """Open rims, texture seams and borders between materials hold their line. late: only rims that came up since the last call."""
    K = P.shape[1]
    for f in range(len(F)):
        if not alive[f]: continue
        for i in range(3):
            a, b = F[f, i], F[f, (i + 1) % 3]; other = -1; oi = 0; c = head[a]
            while c >= 0:
                g_ = c // 3; j = c % 3; c = nxt[c]
                if alive[g_] and g_ != f and (F[g_, (j + 1) % 3] == b or F[g_, (j + 2) % 3] == b): other = g_; oi = j
            w = 0.
            if other < 0:
                if not done[f, i]: w = 1. if late or soft[f, i] == 1 else 60. if soft[f, i] == 2 else 6.          # (the edge of an inner side has to stay on the edge of the outside)
                done[f, i] = True
            elif not late:
                o2 = 1 if F[other, (oi + 1) % 3] == b else 2
                if C[other, oi] != C[f, i] or C[other, (oi + o2) % 3] != C[f, (i + 1) % 3] or G[other] != G[f]: w = .15
            if w == 0: continue
            for q in range(K):
                e = P[b, q] - P[a, q]; l = (e * e).sum(); h = _cross(e, _cross(e, P[F[f, (i + 2) % 3], q] - P[a, q])); lh = np.sqrt((h * h).sum())
                if lh < 1e-14: continue
                h = h / lh; d = -(h * P[a, q]).sum(); _plane(Q[a, q], h, d, w * l); _plane(Q[b, q], h, d, w * l)


@nb.njit(cache=True)
def _collapse(P, F, C, G, soft, later, last, size, wn, wu, goals, caps, small, Ln, Lu):
    """goals: triangles wanted per level, caps: largest error in meters per level, small: loose things smaller than this vanish before the level, later: triangles that go after the first level, last: the last level a triangle belongs to."""
    n, K = P.shape[0], P.shape[1]; m = len(F); F = F.copy(); C = C.copy(); alive = np.ones(m, nb.boolean); head = np.full(n, -1, np.int64); nxt = np.full(3 * m, -1, np.int64); Q = np.zeros((n, K, 10)); A = np.zeros(n); acc = np.zeros(n); stamp = np.zeros(n, np.int64); buf = np.zeros((3, 512), np.int64); ring = np.zeros(512, np.int64); done = np.zeros((m, 3), nb.boolean)
    for c in range(3 * m): v = F[c // 3, c % 3]; nxt[c] = head[v]; head[v] = c
    for f in range(m):
        for q in range(K):
            a, b, c_ = P[F[f, 0], q], P[F[f, 1], q], P[F[f, 2], q]; g = _cross(b - a, c_ - a); l = np.sqrt((g * g).sum())
            if l < 1e-12: continue
            g = g / l
            for i in range(3): _plane(Q[F[f, i], q], g, -(g * a).sum(), l / 2)
            if q == 0:
                for i in range(3): A[F[f, i]] += l / 2
    A = A + 1e-9; _rims(P, F, C, G, soft, alive, head, nxt, Q, done, False)
    heap = [(0., 0, 0)]; heap.pop(); left = m; worst = 0.; out_a = np.zeros((len(goals), m), nb.boolean); out_F = np.zeros((len(goals), m, 3), np.int64); out_C = np.zeros((len(goals), m, 3), np.int64); far = np.zeros(len(goals))
    for level in range(len(goals)):
        if level == 1:
            for f in range(m):
                if alive[f] and later[f]: alive[f] = False; left -= 1
            for u in range(n):
                if size[u] < .1: size[u] = .3                             # what is left of the inner sides must not stick out
            _rims(P, F, C, G, soft, alive, head, nxt, Q, done, True)
        for f in range(m):
            if alive[f] and last[f] < level: alive[f] = False; left -= 1
        if small[level] > 0:
            root = np.arange(n)
            for f in range(m):
                if not alive[f]: continue
                for i in (1, 2):
                    a, b = F[f, 0], F[f, i]
                    while root[a] != a: root[a] = root[root[a]]; a = root[a]
                    while root[b] != b: root[b] = root[root[b]]; b = root[b]
                    root[a] = b
            lo = np.full((n, 3), 1e9); hi = np.full((n, 3), -1e9); big = np.zeros(n)
            for f in range(m):
                if not alive[f]: continue
                a = F[f, 0]
                while root[a] != a: a = root[a]
                for i in range(3):
                    big[a] = max(big[a], np.sqrt(size[F[f, i]]))
                    for q in range(3): lo[a, q] = min(lo[a, q], P[F[f, i], 0, q]); hi[a, q] = max(hi[a, q], P[F[f, i], 0, q])
            for f in range(m):
                if not alive[f]: continue
                a = F[f, 0]
                while root[a] != a: a = root[a]
                if (hi[a] - lo[a]).max() * big[a] < small[level]: alive[f] = False; left -= 1
        if level < 2:                                                     # start, and after the hidden sides went
            heap.clear()
            for u in range(n):
                stamp[u] += 1; cost, v, _ = _best(u, P, F, C, G, alive, head, nxt, Q, A, acc, size, wn, wu, Ln, Lu, buf)
                if v >= 0: heapq.heappush(heap, (cost, u, stamp[u]))
        while left > goals[level] and len(heap):
            cost, u, s = heapq.heappop(heap)
            if s != stamp[u]: continue
            c2, v, e = _best(u, P, F, C, G, alive, head, nxt, Q, A, acc, size, wn, wu, Ln, Lu, buf)
            if v < 0: continue
            if c2 > cost * 1.001 + 1e-15: heapq.heappush(heap, (c2, u, s)); continue
            if c2 > caps[level] ** 2: heapq.heappush(heap, (c2, u, s)); break
            worst = max(worst, np.sqrt(c2)); c = head[u]; moved = [(0, 0)]; moved.pop()
            while c >= 0:
                f = c // 3; i = c % 3; c = nxt[c]
                if not alive[f]: continue
                a = F[f, (i + 1) % 3]; b = F[f, (i + 2) % 3]
                if a != v and b != v: moved.append((3 * f + i, _place(C[f, i], G[f], v, F, C, G, alive, head, nxt, wn, wu, P[u, 0], P[a, 0], P[b, 0], P[v, 0], C[f, (i + 1) % 3], C[f, (i + 2) % 3], Ln, Lu)[0]))
            c = head[u]
            while c >= 0:
                f = c // 3; i = c % 3; c = nxt[c]
                if alive[f] and (F[f, (i + 1) % 3] == v or F[f, (i + 2) % 3] == v): alive[f] = False; left -= 1
            for c, w in moved: F[c // 3, c % 3] = v; C[c // 3, c % 3] = w; nxt[c] = head[v]; head[v] = c
            head[u] = -1; stamp[u] += 1; Q[v] += Q[u]; A[v] += A[u]; acc[v] = max(acc[v], acc[u] + e); k, _ = _around(v, F, alive, head, nxt, buf[0], buf[1]); k = max(k, 0); ring[:k] = buf[0][:k]; ring[k] = v
            for j in range(k + 1):
                x = ring[j]; stamp[x] += 1; c2, t, _ = _best(x, P, F, C, G, alive, head, nxt, Q, A, acc, size, wn, wu, Ln, Lu, buf)
                if t >= 0: heapq.heappush(heap, (c2, x, stamp[x]))
        out_a[level] = alive; out_F[level] = F; out_C[level] = C; far[level] = worst
    return out_a, out_F, out_C, far


@nb.njit(cache=True)
def _corners(F, uv, N, n):
    """Texture corners: a point together with one texture place and one normal. Returns the number for every corner of every triangle, and where each was seen first."""
    head = np.full(n, -1, np.int64); nxt = []; first = []; C = np.empty_like(F)
    for f in range(len(F)):
        for i in range(3):
            v = F[f, i]; w = head[v]
            while w >= 0:
                g, j = first[w]
                if abs(uv[f, i, 0] - uv[g, j, 0]) < 2e-5 and abs(uv[f, i, 1] - uv[g, j, 1]) < 2e-5 and N[f, i, 0] * N[g, j, 0] + N[f, i, 1] * N[g, j, 1] + N[f, i, 2] * N[g, j, 2] > .998: break
                w = nxt[w]
            if w < 0: w = len(first); first.append((f, i)); nxt.append(head[v]); head[v] = w
            C[f, i] = w
    return C, first


@nb.njit(cache=True)
def _pieces(F, C, G, n):
    """Number of the piece of texture every triangle lies on (what hangs together there and has the same material); hard edges do not cut a piece."""
    m = len(F); root = np.arange(m); last = {}
    for f in range(m):
        for i in range(3):
            j = (i + 1) % 3; a, b = C[f, i], C[f, j]; k = (min(a, b), max(a, b), G[f])
            if k in last:
                a, b = last[k], f
                while root[a] != a: root[a] = root[root[a]]; a = root[a]
                while root[b] != b: root[b] = root[root[b]]; b = root[b]
                root[a] = b
            else: last[k] = f
    for f in range(m):
        a = f
        while root[a] != a: a = root[a]
        root[f] = a
    return root


@nb.njit(cache=True, parallel=True)
def _nearest(X, Xn, P, F):
    """Nearest triangle of every point that looks the same way: (number or -1, shares of its corners), and the distance to the nearest of all."""
    n = len(X); at = np.zeros(n, np.int64); bar = np.zeros((n, 3)); far = np.empty(n); N = np.empty((len(F), 3)); mid = np.empty((len(F), 3)); rad = np.empty(len(F))
    for f in range(len(F)):
        a, b, c = P[F[f, 0]], P[F[f, 1]], P[F[f, 2]]; g = _cross(b - a, c - a); N[f] = g / (np.sqrt((g * g).sum()) + 1e-12); mid[f] = (a + b + c) / 3; rad[f] = np.sqrt(max(((a - mid[f]) ** 2).sum(), ((b - mid[f]) ** 2).sum(), ((c - mid[f]) ** 2).sum()))
    for i in nb.prange(n):
        same = 1e9; near = 1e9; x = X[i]                                   # nearest one that looks the same way, nearest of all
        for f in range(len(F)):
            d0 = mid[f, 0] - x[0]; d1 = mid[f, 1] - x[1]; d2 = mid[f, 2] - x[2]; l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) - rad[f]
            if l > 0 and l * l > same: continue
            a = P[F[f, 0]]; b = P[F[f, 1]]; c = P[F[f, 2]]; s, t, r = _closest(x, a, b, c); e = s * a + t * b + r * c - x; q = (e * e).sum(); near = min(near, q)
            if q < same and N[f, 0] * Xn[i, 0] + N[f, 1] * Xn[i, 1] + N[f, 2] * Xn[i, 2] > .3: same = q; at[i] = f; bar[i, 0] = s; bar[i, 1] = t; bar[i, 2] = r
        far[i] = np.sqrt(near)
        if np.sqrt(same) > far[i] + .010: at[i] = -1                       # this side has vanished: it pulls at nothing
    return at, bar, far


@nb.njit(cache=True)
def _pull(V, F, X, w, at, bar, hold, rounds):
    """Moves the corners so that the triangles run through the points (least squares, `hold` = how strongly a corner stays where it was)."""
    V0 = V.copy(); V = V.copy(); D = hold.copy()
    for i in range(len(X)):
        for k in range(3): D[F[at[i], k]] += w[i] * bar[i, k]
    for _ in range(rounds):
        G = np.zeros_like(V)
        for i in range(len(X)):
            a, b, c = F[at[i]]; e = X[i] - bar[i, 0] * V[a] - bar[i, 1] * V[b] - bar[i, 2] * V[c]; G[a] += w[i] * bar[i, 0] * e; G[b] += w[i] * bar[i, 1] * e; G[c] += w[i] * bar[i, 2] * e
        for v in range(len(V)):
            if D[v] > 0: V[v] += (G[v] + hold[v] * (V0[v] - V[v])) / D[v]
    return V


def fit(P, F0, F, times=5):
    """A thinned part gets its volume back: with corners that only sit on the old surface everything round shrinks. Returns the points in use, their new places and how far the old surface is from the result."""
    g = np.array([(1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7)]); p = P[F0]; X = np.einsum("gk,fkc->fgc", g, p).reshape(-1, 3); n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); ar = np.linalg.norm(n, axis=1); Xn = np.repeat(n / (ar[:, None] + 1e-12), 4, 0); w = np.repeat(ar / 8, 4) + 1e-12
    use, f = np.unique(F, return_inverse=True); f = f.reshape(-1, 3); V = P[use].astype(float); V0 = V; hold = np.full(len(V), .04 * w.sum() / len(V)); X = X.astype(float); Xn = Xn.astype(float); q0 = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
    for _ in range(times): at, bar, _ = _nearest(X, Xn, V, f); k = at >= 0; V = _pull(V, f, X[k], w[k], at[k], bar[k], hold, 12)
    for _ in range(4):                                                    # a triangle that would turn over goes back
        q = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); bad = (q * q0).sum(1) < .3 * np.linalg.norm(q, axis=1) * np.linalg.norm(q0, axis=1)
        if not bad.any(): break
        k = np.unique(f[bad]); V[k] = V0[k]
    return use, V, _nearest(X[::4], Xn[::4], V, f)[2]


def inner(F, hole, may, least=5, spot=24):
    """The triangles that need an inner side: their back shows `least` pixels in some picture, gaps between them are filled, and the whole spot shows `spot` pixels in one picture. Also returns how many pixels that are for each."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = hole.max(0); s = (m >= least) & may; e = np.sort(np.r_[F[:, :2], F[:, 1:], F[:, ::2]], 1); f = np.tile(np.arange(len(F)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; q = (e[1:] == e[:-1]).all(1); a, b = f[1:][q], f[:-1][q]
    for _ in range(4): c = np.bincount(np.r_[a[s[b]], b[s[a]]], minlength=len(F)); s |= may & ((c >= 2) | ((c >= 1) & (m >= 1)))
    k = np.where(s)[0]
    if not len(k): return k, k
    q = s[a] & s[b]; c = connected_components(coo_matrix((np.ones(q.sum()), (a[q], b[q])), (len(F), len(F))), False)[1][k]; _, c = np.unique(c, return_inverse=True); big = (hole[:, k].astype(np.float32) @ np.eye(c.max() + 1, dtype=np.float32)[c]).max(0)[c]; s = big >= spot; return k[s], big[s]


def main(src, dst):
    import look as L
    t0 = time.time(); z = np.load(src, allow_pickle=False); P0, F, W, uv, N, col, mat, ob, keep = (z[k] for k in ("P", "F", "W", "uv", "N", "col", "mat", "ob", "keep")); both, solid = z["both"], z["solid"]; Li = {n: np.linalg.inv(L.R.REST[n]) for n in L.R.NAMES}; clips = {}
    def posed(c, t):
        if c not in clips: clips[c] = L.clip(c)[0]
        X = clips[c][min(len(clips[c]) - 1, int(round(t * 30)))]; K = np.array([X[n] @ Li[n] for n in L.R.NAMES]); return np.einsum("nb,bij,nj->ni", W, K[:, :3], np.c_[P0, np.ones(len(P0))])
    n0 = len(F); rigid = z["rigid"]; gone, later, hole = unseen(np.stack([P0] + [posed(*c) for c in POSES]), F, both, solid); k, big = inner(F, hole, solid & ~both & ~rigid[ob]); last = z["last"][ob]; F0 = F; turn = [0, 2, 1]; use, f = np.unique(F[k], return_inverse=True); f = f.reshape(-1, 3) + len(P0); own = np.r_[np.zeros(len(F), bool), np.ones(len(k), bool)]
    of = np.r_[np.arange(len(P0)), use]; F, uv, N, mat, ob = np.r_[F, f[:, turn]], np.r_[uv, uv[k][:, turn]], np.r_[N, -N[k][:, turn]], np.r_[mat, mat[k]], np.r_[ob, ob[k]]; dark = col[k][:, turn].copy(); dark[..., :3] *= .45; col = np.r_[col, dark]; last = np.r_[last, np.minimum(last[k], np.where(big > 400, 2, big > 200))]; gone, later = np.r_[gone, own[len(gone):] & False], np.r_[later, own[len(later):] & False]; P0, W = P0[of], W[of]
    pair = lambda f, i: (min(int(f[i]), int(f[(i + 1) % 3])), max(int(f[i]), int(f[(i + 1) % 3]))); many = {}
    for f in F0:
        for i in range(3): many[pair(f, i)] = many.get(pair(f, i), 0) + 1
    rim = np.array(sorted({v for e, c in many.items() if c == 1 for v in e}), int); n = np.cross(P0[F[own, 1]] - P0[F[own, 0]], P0[F[own, 2]] - P0[F[own, 0]]); s = np.zeros_like(P0); np.add.at(s, F[own].reshape(-1), np.repeat(n, 3, 0)); s[np.isin(of, rim)] = 0; P0 = P0 + s / (np.linalg.norm(s, axis=1, keepdims=True) + 1e-12) * float(z["deep"])          # a hair further in, but closed at the rims
    F, uv, N, col, mat, ob, later, last, own = (x[~gone] for x in (F, uv, N, col, mat, ob, later, last, own)); t1 = time.time(); inn = np.arange(len(P0)) >= len(P0) - len(use)
    # texture corners: point + texture place + normal + color
    C, first = _corners(F.astype(np.int64), uv.astype(float), N.astype(float), len(P0)); first = np.array([3 * f + i for f, i in first]); wn = N.reshape(-1, 3)[first].astype(float); wu = uv.reshape(-1, 2)[first].astype(float); wc = col.reshape(-1, col.shape[-1])[first]
    wn /= np.linalg.norm(wn, axis=1, keepdims=True) + 1e-9; p = P0[F]; a3 = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1); q = uv.astype(float); a2 = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])); no = ob.max() + 1
    dens = np.sqrt(np.bincount(ob, a3, no) / np.maximum(np.bincount(ob, a2, no), 1e-9)); wo = np.zeros(len(wn), np.int64); wo[C.reshape(-1)] = np.repeat(ob, 3); wu = wu * dens[wo][:, None]; wu[np.unique(C[own])] = 0.                                        # texture places in meters
    edge = {pair(f, i) for f in F0[gone[:len(F0)]] for i in range(3)}
    soft = np.array([[(1 if many[pair(of[f], i)] > 1 else 2) if o else int(pair(f, i) in edge) for i in range(3)] for f, o in zip(F, own)])           # rims that are only there because the rest was taken away hold less than real ones
    size = np.ones(len(P0)); size[F.reshape(-1)] = np.repeat(np.clip(keep, .35, 8.)[ob] ** 2, 3); size[inn] *= .05
    X = np.stack([P0] + [posed(*c) for c in BEND], 1); G = _pieces(F.astype(np.int64), C.astype(np.int64), mat.astype(np.int64) + 1000 * ob, len(wn)); a, Fo, Co, far = _collapse(X, F.astype(np.int64), C.astype(np.int64), G, soft, later, last, size, wn, wu, z["goals"].astype(np.int64), z["caps"].astype(float), z["small"].astype(float), float(z["shade"]), .35)
    out = {"of": of}; lift = z["lift"]
    for i in range(len(a)):
        k = a[i]; Q = P0.astype(float).copy(); far_ = []
        for o in range(no) if i else ():
            s = k & (ob == o)
            if not s.any(): continue
            use, V, d = fit(P0, F[(ob == o) & ~later], Fo[i][s]); g = np.zeros((len(P0), 3)); np.add.at(g, Fo[i][s].reshape(-1), wn[Co[i][s]].reshape(-1, 3)); g = g[use] / (np.linalg.norm(g[use], axis=1, keepdims=True) + 1e-9)
            if rigid[o]: q = P0[F[(ob == o) & ~later]]; n = z["push"][o] if z["push"][o].any() else np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]).sum(0); g[:] = n / (np.linalg.norm(n) + 1e-12)          # patch, light and slit move outward as they are
            Q[use] = V + g * np.where(inn[use], (0, .003, .008)[i], lift[i, o])[:, None]; far_.append(d)
        if i: d = np.concatenate(far_) * 1000; print(f"[gear]   level {i}: half of the surface moved less than {np.percentile(d, 50):.1f} mm, 95 % less than {np.percentile(d, 95):.1f}, 99 % less than {np.percentile(d, 99):.1f}, most {d.max():.1f}")
        out.update({f"P{i}": Q, f"F{i}": Fo[i][k], f"uv{i}": uv.reshape(-1, 2)[first][Co[i][k]], f"N{i}": wn[Co[i][k]], f"col{i}": wc[Co[i][k]], f"mat{i}": mat[k], f"ob{i}": ob[k]})
    np.savez(dst, **out); print(f"[gear] levels: {n0} triangles, {gone.sum()} never seen at all, {later.sum()} hidden ones only at the first level, {own.sum()} inner sides that were missing ({(own & a[0]).sum()}, {(own & a[1]).sum()}, {(own & a[2]).sum()} per level), then " + ", ".join(f"{a[i].sum()} ({far[i] * 1000:.1f} mm)" for i in range(len(a))) + f"   {t1 - t0:.1f} + {time.time() - t1:.1f} s")


if __name__ == "__main__": main(*sys.argv[1:3])

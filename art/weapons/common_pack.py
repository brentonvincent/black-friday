"""Black Friday - tight texture-sheet packer for the weapons. Used by Gun.finish() in common.py:
    <venv python> common_pack.py <in.npz> <out.npz>
in: uv (triangles, 3, 2) in mm, chart (chart number per triangle), tex (sheet size), pad (empty texels around every chart).
out: uv in 0..1, scale (texels per mm). Charts are turned in steps of 90 degrees and slide into the lowest free place, holes included."""
import sys, math, time
import numpy as np, numba

G = 1024                                                             # packing grid


@numba.njit(cache=True)
def _runs(tri, start, count, s, pad, cell, rotq, out, W):
    """Occupied cells of one chart, turned by rotq x 90 degrees, as rows of (row, first, last + 1). Returns count, rows, columns, offset."""
    x0 = y0 = 1e18; x1 = y1 = -1e18
    for t in range(start, start + count):
        for k in range(3):
            x, y = tri[t, k, 0], tri[t, k, 1]
            for _ in range(rotq): x, y = -y, x
            x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y)
    w = int(math.ceil(((x1 - x0) * s + 2 * pad) / cell)); h = int(math.ceil(((y1 - y0) * s + 2 * pad) / cell)); w = max(w, 1); h = max(h, 1)
    if w > W or h > W: return -1, h, w, x0, y0
    bm = np.zeros((h, w), np.uint8); px = np.empty(3); py = np.empty(3)
    for t in range(start, start + count):
        for k in range(3):
            x, y = tri[t, k, 0], tri[t, k, 1]
            for _ in range(rotq): x, y = -y, x
            px[k] = (x - x0) * s + pad; py[k] = (y - y0) * s + pad
        r0 = max(0, int((min(py[0], py[1], py[2]) - pad) / cell)); r1 = min(h - 1, int((max(py[0], py[1], py[2]) + pad) / cell))
        for r in range(r0, r1 + 1):
            lo, hi = r * cell - pad, (r + 1) * cell + pad; a, b = 1e18, -1e18
            for k in range(3):
                xa, ya, xb, yb = px[k], py[k], px[(k + 1) % 3], py[(k + 1) % 3]
                if lo <= ya <= hi: a = min(a, xa); b = max(b, xa)
                if (ya < lo) != (yb < lo): q = xa + (xb - xa) * (lo - ya) / (yb - ya); a = min(a, q); b = max(b, q)
                if (ya < hi) != (yb < hi): q = xa + (xb - xa) * (hi - ya) / (yb - ya); a = min(a, q); b = max(b, q)
            if b < a: continue
            for c in range(max(0, int((a - pad) / cell)), min(w - 1, int((b + pad) / cell)) + 1): bm[r, c] = 1
    n = 0
    for r in range(h):
        c = 0
        while c < w:
            if bm[r, c]:
                e = c
                while e < w and bm[r, e]: e += 1
                out[n, 0] = r; out[n, 1] = c; out[n, 2] = e; n += 1; c = e
            else: c += 1
    return n, h, w, x0, y0


@numba.njit(cache=True)
def _place(free, runs, n, h, w, W, best):
    """Lowest (then leftmost) position where every run of the chart lies on free cells. free[y, x] = free cells from x to the right, negative = cells until the next free one."""
    for y in range(0, W - h + 1):
        if y + h >= best: return -1, -1
        x = 0
        while x <= W - w:
            jump = 0
            for i in range(n):
                f = free[y + runs[i, 0], x + runs[i, 1]]; need = runs[i, 2] - runs[i, 1]
                if f < need:
                    j = (f - free[y + runs[i, 0], x + runs[i, 1] + f] if x + runs[i, 1] + f < W else W) if f > 0 else -f
                    if j > jump: jump = j
                    if jump >= 6: break
            if jump == 0: return y, x
            x += jump
    return -1, -1


@numba.njit(cache=True)
def _attempt(tri, st, ct, order, s, pad, cell, W, res):
    free = np.empty((W, W), np.int32); occ = np.zeros((W, W), np.uint8); buf = np.empty((4, 60000, 3), np.int32)
    for r in range(W):
        for c in range(W): free[r, c] = W - c
    for o in order:
        by = bx = bq = -1; bt = 1 << 30; N = np.zeros(4, np.int64); H = np.zeros(4, np.int64); L = np.zeros(4, np.int64); X = np.zeros(4); Y = np.zeros(4)
        for q in range(4):
            n, h, w, x0, y0 = _runs(tri, st[o], ct[o], s, pad, cell, q, buf[q], W); N[q] = n; H[q] = h; L[q] = w; X[q] = x0; Y[q] = y0
            if n < 0: continue
            y, x = _place(free, buf[q], n, h, w, W, bt)
            if y >= 0 and y + h < bt: bt = y + h; by, bx, bq = y, x, q
        if bq < 0: return False
        for i in range(N[bq]):
            r = by + buf[bq, i, 0]
            for c in range(bx + buf[bq, i, 1], bx + buf[bq, i, 2]): occ[r, c] = 1
        for r in range(by, by + H[bq]):
            c = W - 1
            while c >= 0:
                v = occ[r, c]; k = 1
                while c >= 0 and occ[r, c] == v: free[r, c] = -k if v else k; k += 1; c -= 1
        res[o, 0] = bq; res[o, 1] = bx * cell + pad; res[o, 2] = by * cell + pad; res[o, 3] = X[bq]; res[o, 4] = Y[bq]
    return True


def pack(uv, chart, tex, pad, seconds=40):
    t0 = time.time(); _, chart = np.unique(chart, return_inverse=True); o = np.argsort(chart, kind="stable"); tri = uv[o].astype(np.float64); C = chart.max() + 1; ct = np.bincount(chart, minlength=C); st = np.concatenate([[0], np.cumsum(ct)[:-1]])
    ar = np.abs((uv[:, 1, 0] - uv[:, 0, 0]) * (uv[:, 2, 1] - uv[:, 0, 1]) - (uv[:, 2, 0] - uv[:, 0, 0]) * (uv[:, 1, 1] - uv[:, 0, 1])) / 2; A = ar.sum(); lo_, hi_ = np.full((C, 2), 1e18), np.full((C, 2), -1e18)
    for k in range(3): np.minimum.at(lo_, chart, uv[:, k]); np.maximum.at(hi_, chart, uv[:, k])
    wh = hi_ - lo_; big, small = wh.max(1), wh.min(1); orders = [np.argsort(-(big + .35 * small)), np.argsort(-(wh[:, 0] * wh[:, 1])), np.argsort(-(small + .25 * big)), np.argsort(-big)]; cell = tex / G; best = None; tight = math.sqrt(tex * tex / A)
    lo = .45 * tight
    for i, od in enumerate(orders):
        a, b = lo, .97 * tight
        if best is not None:                                         # another order only counts when it beats the best one
            r = np.zeros((C, 5))
            if time.time() - t0 > seconds or not _attempt(tri, st, ct, od, lo * 1.004, pad, cell, G, r): continue
            best = (lo * 1.004, r); a = lo = best[0]
        for _ in range(8 if i == 0 else 5):
            m = math.sqrt(a * b); r = np.zeros((C, 5))
            if _attempt(tri, st, ct, od, m, pad, cell, G, r): best = (m, r); a = lo = m
            else: b = m
    if best is None: raise SystemExit("[weapons] packing failed: too many charts for the sheet")
    s, r = best; q = r[chart]; x, y = uv[..., 0].astype(np.float64), uv[..., 1].astype(np.float64); rot = q[:, 0].astype(int); X, Y = x.copy(), y.copy()
    for k in range(1, 4): m = rot >= k; X[m], Y[m] = -Y[m].copy(), X[m].copy()
    return np.stack([((X - q[:, 3:4]) * s + q[:, 1:2]) / tex, ((Y - q[:, 4:5]) * s + q[:, 2:3]) / tex], 2), s, A * s * s / tex / tex


if __name__ == "__main__":
    z = np.load(sys.argv[1]); t = time.time(); uv, s, f = pack(z["uv"], z["chart"], int(z["tex"]), float(z["pad"])); np.savez(sys.argv[2], uv=uv.astype(np.float32), scale=s, fill=f); print(f"packed {len(np.unique(z['chart']))} charts, {f * 100:.0f}% full, {time.time() - t:.1f} s")

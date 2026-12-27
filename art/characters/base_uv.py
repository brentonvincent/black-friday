"""Black Friday - unwraps the cages of the base person along real sewing seams and packs two atlases.
   cloth: trousers, shirt        ext: glove, boot, sole, face, eye, hood        (left glove and left boot mirror the right ones)
blender -b --factory-startup -P art/characters/base_uv.py -- [out.npz]
Writes art/characters/base_src/uv.npz:  <part>_uv (quads, 4 corners, 2) in 0..1 with v up, <part>_m = metres per unit of uv for every quad
"""
import bpy, bmesh, sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "base_src")
load = lambda n: dict(np.load(f"{SRC}/{n}.npz", allow_pickle=False))


def runs(tag, name):
    """First vertex of every block of equal tags called name."""
    i = np.flatnonzero(tag == name); return [int(i[0])] if len(i) else []


# ---------------------------------------------------------------- where the garments are cut: set of vertex pairs
def seams_trousers(d):
    P, Q, tag = d["P0"], d["Q"], d["tag"]; S = set(); mid = np.abs(P[:, 0]) < 2e-3
    for q in Q:
        for i in range(4):
            a, b = int(q[i]), int(q[(i + 1) % 4])
            if mid[a] and mid[b]: S.add((min(a, b), max(a, b)))
    legs = sorted({int(t[3:]) for t in tag if t.startswith("leg")}); g = np.flatnonzero(tag == "gusset")
    for s in range(2):
        prev = int(g[1])
        for r in legs: v = int(np.flatnonzero(tag == f"leg{r}")[0]) + 24 * s + 22; S.add((min(prev, v), max(prev, v))); prev = v
    return S


def label_edges(Q, lab):
    e, S = {}, set()
    for q, l in zip(Q, lab):
        for i in range(4):
            a, b = int(q[i]), int(q[(i + 1) % 4])
            if a == b: continue
            k = (min(a, b), max(a, b))
            if k in e and e[k] != l: S.add(k)
            e[k] = l
    return S


def line(ids): return {(min(a, b), max(a, b)) for a, b in zip(ids[:-1], ids[1:])}


def seams_shirt(d):
    tag, Q, qt = d["tag"], d["Q"], d["qtag"]; first = lambda n: int(np.flatnonzero(tag == n)[0]); S = label_edges(Q, [{"cuff": "sleeve"}.get(t, t) for t in qt]); n = 0
    while f"torso{n}" in tag: n += 1
    for c in (10, 30): S |= line([first(f"torso{r}") + c for r in range(n)]); S |= line([first(f"yoke{r}") + c for r in range(4)] + [first("collar0") + c])
    nc = len([t for t in set(tag.tolist()) if t.startswith("collar")]); S |= line([first(f"collar{r}") + 20 for r in range(nc)]); m = 0
    while f"sleeve{m}" in tag: m += 1
    pit = {0: first(f"torso{n - 1}") + 10, 1: first(f"torso{n - 1}") + 30}
    for s in range(2): S |= line([pit[s]] + [int(np.flatnonzero(tag == f"sleeve{r}")[20 * s + 13]) for r in range(m)])
    return S


def seams_glove(d):
    Q, qt, rc = d["Q"], d["qtag"], d["rc"]; lab = []
    for q, t, c in zip(Q, qt, rc):
        col = float(c[:, 0].min()); row = float(c[:, 1].min())
        if t in ("cuff", "back", "palm", "side", "knuckle"): k = int(c[0, 0]); lab.append("back" if k < 9 or k == 19 else "palm")
        elif t == "thumb": lab.append("thumb")
        elif col >= 69: lab.append("ttip")
        else: k = int(np.floor(c[0, 0] - 24)) % 10; lab.append("back" if k in (7, 0, 1, 2) else "palm")
    S = label_edges(Q, lab); th = [(q, c) for q, t, c in zip(Q, qt, rc) if t == "thumb"]
    for q, c in th:
        for i in range(4):
            j = (i + 1) % 4
            if c[i, 0] == c[j, 0] and c[i, 0] in (77, ): S.add((min(int(q[i]), int(q[j])), max(int(q[i]), int(q[j]))))
    return S


def by_col(d, col, rows, mod):
    """Edges along a column between two rows."""
    S = set()
    for q, c in zip(d["Q"], d["rc"]):
        for i in range(4):
            j = (i + 1) % 4
            if c[i, 0] % mod == col and c[j, 0] % mod == col and rows[0] <= min(c[i, 1], c[j, 1]) and max(c[i, 1], c[j, 1]) <= rows[1] and q[i] != q[j]: S.add((min(int(q[i]), int(q[j])), max(int(q[i]), int(q[j]))))
    return S


def seams_boot(d):
    S = by_col(d, 10, (0, 99), 20); qt, Q, rc = d["qtag"], d["Q"], d["rc"]
    for q, t, c in zip(Q, qt, rc):
        if t == "vamp":
            for i in range(4):
                j = (i + 1) % 4
                if c[i, 1] == 0 and c[j, 1] == 0 and 4 <= min(c[i, 0], c[j, 0]) and max(c[i, 0], c[j, 0]) <= 16: S.add((min(int(q[i]), int(q[j])), max(int(q[i]), int(q[j]))))
    return S


def seams_sole(d): return label_edges(d["Q"], d["qtag"]) | by_col({**d, "Q": d["Q"][d["qtag"] == "wall"], "rc": d["rc"][d["qtag"] == "wall"]}, 0, (0, 99), 22)


def seams_hood(d):
    keep = d["qtag"] != "lip"; e = {k: v[keep] if k in ("Q", "rc", "qtag") else v for k, v in d.items()}; body = {**e, "Q": e["Q"][e["qtag"] != "crown"], "rc": e["rc"][e["qtag"] != "crown"]}; S = by_col(body, 16, (1, 99), 32) | by_col(body, 0, (1, 2), 32); cr = d["Q"][d["qtag"] == "crown"]
    # over the crown: along the middle of the strip (first corner pairs of the strip quads run from side to side, so cut one long side)
    lab = {}
    for q in cr: S.add((min(int(q[0]), int(q[1])), max(int(q[0]), int(q[1]))))
    return S


PARTS = {"trousers": ("cloth", seams_trousers, 1.0), "shirt": ("cloth", seams_shirt, 1.0), "glove": ("ext", seams_glove, 1.0), "boot": ("ext", seams_boot, .92), "sole": ("ext", seams_sole, .62), "face": ("ext", None, 2.1), "eye": ("ext", None, 3.2), "hood": ("ext", seams_hood, .92)}


def islands(Q, cut):
    """Connected quads that are not separated by seams."""
    e = {}; par = list(range(len(Q)))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for qi, q in enumerate(Q):
        for i in range(4):
            a, b = int(q[i]), int(q[(i + 1) % 4])
            if a == b: continue
            k = (min(a, b), max(a, b))
            if k in cut: continue
            if k in e: par[f(qi)] = f(e[k])
            e[k] = qi
    r = [f(i) for i in range(len(Q))]; u = {x: i for i, x in enumerate(dict.fromkeys(r))}; return np.array([u[x] for x in r])


def poly_area(p): x, y = p[..., 0], p[..., 1]; return .5 * np.abs((x * np.roll(y, -1, -1) - y * np.roll(x, -1, -1)).sum(-1))


def area3(p): return .5 * np.linalg.norm(np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]), axis=1)


def unwrap(name, d, seams):
    P, Q = d["P0"].astype(float), d["Q"]; cut = seams(d); me = bpy.data.meshes.new(name); faces = [tuple(dict.fromkeys(int(i) for i in q)) for q in Q]; me.from_pydata(P.tolist(), [], faces); me.uv_layers.new(name="uv"); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for e in me.edges: e.use_seam = tuple(sorted(e.vertices)) in cut
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.02); bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=.02, iterations=60); bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); out = np.zeros((len(Q), 4, 2))
    for qi, (q, p) in enumerate(zip(Q, me.polygons)):
        m = {me.loops[l].vertex_index: uv[l] for l in p.loop_indices}
        for i in range(4): out[qi, i] = m[int(q[i])]
    bpy.data.objects.remove(ob); isl = islands(Q, cut); A = area3(P[Q])
    for k in range(isl.max() + 1): m = isl == k; s = np.sqrt(A[m].sum() / max(poly_area(out[m]).sum(), 1e-12)); out[m] = (out[m] - out[m].reshape(-1, 2).mean(0)) * s
    return out, isl


def upright(uv, isl, P, Q, up):
    """Turn every island so that the wanted 3D direction (function island -> vector) points along +v."""
    for k in range(isl.max() + 1):
        m = isl == k; q, u = P[Q[m]], uv[m]; e3 = np.concatenate([q[:, (i + 1) % 4] - q[:, i] for i in range(4)]); e2 = np.concatenate([u[:, (i + 1) % 4] - u[:, i] for i in range(4)]); d = up(k, q); d = d / np.linalg.norm(d); w = e3 @ d; v = (e2 * w[:, None]).sum(0); a = np.arctan2(v[0], v[1]); c, s = np.cos(a), np.sin(a); uv[m] = u @ np.array([[c, s], [-s, c]])
        # quads must stay counter-clockwise seen from outside
        x = uv[m]; ar = (x[..., 0] * np.roll(x[..., 1], -1, -1) - x[..., 1] * np.roll(x[..., 0], -1, -1)).sum()
        if ar > 0: x[..., 0] *= -1; uv[m] = x
    return uv


def raster(tris, n, ox, oy, cell):
    """Coverage of 2D triangles on an n x n grid (any touch of the cell centre neighbourhood counts)."""
    M = np.zeros((n, n), bool)
    for t in tris:
        t = (t - (ox, oy)) / cell; lo = np.maximum(np.floor(t.min(0) - .5).astype(int), 0); hi = np.minimum(np.ceil(t.max(0) + .5).astype(int), n); X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5); d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
        if abs(d) < 1e-9 or not X.size: continue
        g = 1 if d > 0 else -1; ins = np.ones(X.shape, bool)
        for a, b in ((0, 1), (1, 2), (2, 0)): e = t[b] - t[a]; ins &= g * (e[0] * (Y - t[a, 1]) - e[1] * (X - t[a, 0])) >= -.75 * np.hypot(*e)
        M[lo[1]:hi[1], lo[0]:hi[0]] |= ins
    return M


def pack(parts, margin, n=384):
    """Places the islands on a grid, largest first, each at the free spot nearest to a corner; quarter turns allowed; the largest scale that fits wins."""
    isl = [(k, i, uv[ii == i]) for k, (uv, ii) in parts.items() for i in range(ii.max() + 1)]; total = sum(poly_area(u).sum() for _, _, u in isl); best = None; fft, ifft = np.fft.rfft2, np.fft.irfft2; g = max(1, int(round(margin * n))); tris = lambda u: np.concatenate([u[:, [0, 1, 2]], u[:, [0, 2, 3]]])
    ext = [np.ptp(u.reshape(-1, 2), axis=0) for _, _, u in isl]; orders = [np.argsort([-e.max() for e in ext]), np.argsort([-e.prod() for e in ext]), np.argsort([-poly_area(u).sum() for _, _, u in isl])]; fill = .86
    while best is None and fill > .3:
        sc = np.sqrt(fill / total); masks = []
        for _, _, u in isl:
            r = []
            for q in range(4): c, s_ = [(1, 0), (0, 1), (-1, 0), (0, -1)][q]; w = u @ np.array([[c, s_], [-s_, c]]) * sc; o = w.reshape(-1, 2).min(0); w = w - o; e = np.ceil(w.reshape(-1, 2).max(0) * n).astype(int) + 1; m = raster(tris(w), n, 0, 0, 1. / n) if e.max() <= n - 2 * g else None; r.append((w, m, e))
            masks.append(r)
        for od in orders:
            for key in (0, 1, 2):
                occ = np.zeros((n, n), bool); occ[:g] = occ[-g:] = True; occ[:, :g] = occ[:, -g:] = True; pos = {}
                for i in od:
                    Fo = fft(occ.astype(np.float32), (2 * n, 2 * n)); cand = None
                    for q, (w, m, e) in enumerate(masks[i]):
                        if m is None: continue
                        c = ifft(Fo * np.conj(fft(m.astype(np.float32), (2 * n, 2 * n))), (2 * n, 2 * n))[:n - e[1] + 1, :n - e[0] + 1]; y, x = np.nonzero(c < .5)
                        if len(x): v = (y + e[1]) * n + x if key == 0 else np.maximum(x + e[0], y + e[1]) * 4 + .5 * (x + y) if key == 1 else (x + e[0]) * n + y; a = int(np.argmin(v)); cand = min(cand, (float(v[a]), q, x[a], y[a])) if cand else (float(v[a]), q, x[a], y[a])
                    if cand is None: break
                    _, q, x, y = cand; w, m, e = masks[i][q]; pos[i] = (q, x, y); mm = np.zeros((n, n), bool); mm[y:, x:] = m[:n - y, :n - x]
                    for _ in range(g): mm = mm | np.roll(mm, 1, 0) | np.roll(mm, -1, 0) | np.roll(mm, 1, 1) | np.roll(mm, -1, 1)
                    occ |= mm
                if len(pos) == len(isl): best = (fill, sc, pos, masks); break
            if best: break
        fill *= .97
    fill, sc, pos, masks = best; out = {k: np.zeros_like(uv) for k, (uv, _) in parts.items()}
    for i, (k, ii, u) in enumerate(isl): q, x, y = pos[i]; out[k][parts[k][1] == ii] = masks[i][q][0] + (x / n, y / n)
    return out


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; dst = a[0] if a else f"{SRC}/uv.npz"; save, atlases = {}, {}; names = [n for n in PARTS if os.path.exists(f"{SRC}/{n}.npz")]; metres = {}
    for n in names:
        atlas, seams, dens = PARTS[n]; d = load(n)
        if seams: uv, isl = unwrap(n, d, seams); A3 = area3(d["P0"].astype(float)[d["Q"]]); st = np.sqrt(poly_area(uv) / np.maximum(A3, 1e-12)); ok = A3 > 1e-7; print(f"{n}: {isl.max() + 1} islands, stretch 5..95 %: {np.percentile(st[ok], 5):.2f}..{np.percentile(st[ok], 95):.2f}", flush=True)
        else: uv = d["uv0"][d["Q"]].astype(float); uv[..., 0] *= -1; isl = islands(d["Q"], set())
        P = d["P0"].astype(float); hand = np.array((-.700, -.110, .706))
        up = {"glove": lambda k, q: hand, "sole": lambda k, q: np.array((0, 0, 1.)) if q[..., 2].std() > .006 else np.array((0, 1., 0))}.get(n, lambda k, q: np.array((0, 0, 1.)))
        if seams and n != "boot": uv = upright(uv, isl, P, d["Q"], up)
        elif n == "boot": uv = upright(uv, isl, P, d["Q"], lambda k, q: np.array((0, -.75, .66)))
        atlases.setdefault(atlas, {})[n] = (uv * dens, isl); metres[n] = dens
    for atlas, parts in atlases.items():
        out = pack(parts, .0030); tot = 0
        for n, uv in out.items(): a0 = poly_area(parts[n][0]).sum(); a1 = poly_area(uv).sum(); m = np.sqrt(a0 / a1) / metres[n]; save[f"{n}_uv"] = uv.astype(np.float32); save[f"{n}_m"] = np.float32(m); save[f"{n}_isl"] = parts[n][1]; tot += a1; print(f"  {atlas} {n}: {m * 1000 / 2048:.3f} mm per texel at 2048, {a1 * 100:.1f} % of the sheet", flush=True)
        print(f"{atlas}: {tot * 100:.0f} % used, uv {min(u.min() for u in out.values()):.3f}..{max(u.max() for u in out.values()):.3f}", flush=True)
    np.savez_compressed(dst, **save)


main()

"""Black Friday - fast contact sheets of character clips on the CPU (no window, no graphics card).
Helper environment:  ~/gen3d/.venv/bin/python -B art/characters/anim_view.py <out.png> <clip>[,<clip>..] [--views side,front,q] [--n 10] [--size 200x260] [--src code|file] [--mesh chr_base_tac] [--fps]
--src code: evaluates anim_clips.py directly (for designing); --src file: plays data/anim/human.bfa exactly as the game would (for checking what was exported).
Also usable as a module: Viewer(mesh).tile(matrices, view, ...).
"""
import os, sys, struct
import numpy as np
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "char_base", "numba")); os.environ.setdefault("NUMBA_THREADING_LAYER", "workqueue")
import numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); sys.path.insert(0, HERE)
import base_rig as R
nb.set_num_threads(6)
COL = {"chr_shirt": (.30, .32, .30), "chr_trousers": (.42, .37, .29), "chr_boots": (.16, .13, .11), "chr_gloves": (.13, .13, .14), "chr_balaclava": (.17, .17, .19), "chr_skin": (.72, .50, .40), "chr_eyes": (.9, .9, .9), "gun": (.09, .10, .11), "gun2": (.55, .25, .10), "prop": (.65, .45, .10)}
G2B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)                # game -> blender axes


def load_bfm(name, lod=0):
    b = open(name if name.endswith(".bfm") else f"{ROOT}/data/mesh/{name}.bfm", "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92
    L = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl; S = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56].split(b"\0")[0].decode()) for i in range(ns)]; o += 56 * ns
    socks = {}
    for i in range(nk): n = b[o:o + 32].split(b"\0")[0].decode(); socks[n] = struct.unpack_from("<i3f4f", b, o + 32); o += 64
    v = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)], count=nv, offset=o); o += 36 * nv; J = Wt = None
    if fl & 1: s = np.frombuffer(b, "u1", 8 * nv, o).reshape(-1, 8); J, Wt = s[:, :4].astype(np.int64), s[:, 4:].astype(np.float32) / 255; o += 8 * nv
    I = np.frombuffer(b, "<u4", ni, o); T, C = [], []
    for s in S[L[lod][0]:L[lod][0] + L[lod][1]]: t = I[s[0]:s[0] + s[1]].reshape(-1, 3); T.append(t); C.append(np.tile(np.array(COL.get(s[2], (.4, .4, .4)), np.float32), (len(t), 1)))
    return dict(P=v["p"].astype(np.float64) @ G2B.T, uv=v["u0"], J=J, W=Wt, T=np.concatenate(T).astype(np.int64), C=np.concatenate(C), socks=socks)


def load_bfa(name="human"):
    b = open(f"{ROOT}/data/anim/{name}.bfs", "rb").read(); n = struct.unpack_from("<II", b, 0)[1]; names = [b[8 + 128 * i:40 + 128 * i].split(b"\0")[0].decode() for i in range(n)]; par = [struct.unpack_from("<i", b, 40 + 128 * i)[0] for i in range(n)]
    ib = np.array([struct.unpack_from("<16f", b, 72 + 128 * i) for i in range(n)]).reshape(n, 4, 4).transpose(0, 2, 1); bind = np.array([struct.unpack_from("<3f4f", b, 44 + 128 * i) for i in range(n)])
    c = open(f"{ROOT}/data/anim/{name}.bfa", "rb").read(); _, nc, nb_ = struct.unpack_from("<III", c, 0); R_ = [(c[12 + 52 * i:44 + 52 * i].split(b"\0")[0].decode(), *struct.unpack_from("<IfIIf", c, 44 + 52 * i)) for i in range(nc)]
    K = np.frombuffer(c, dtype=[("r", "<i2", 4), ("t", "<f4", 3)], offset=12 + 52 * nc).reshape(-1, nb_); return names, par, ib, bind, {r[0]: dict(frames=r[1], fps=r[2], flags=r[3], stride=r[5], keys=K[r[4]:r[4] + r[1]]) for r in R_}


def quat_m(q): x, y, z, w = q / np.linalg.norm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


@nb.njit(cache=True, fastmath=True)
def _raster(S, N, T, C, Zb, Im, L, amb):
    H, W = Zb.shape
    for i in range(len(T)):
        a, b, c = T[i]; x0, y0, z0 = S[a]; x1, y1, z1 = S[b]; x2, y2, z2 = S[c]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9: continue
        lx, hx = max(int(np.floor(min(x0, x1, x2))), 0), min(int(np.ceil(max(x0, x1, x2))), W - 1); ly, hy = max(int(np.floor(min(y0, y1, y2))), 0), min(int(np.ceil(max(y0, y1, y2))), H - 1); ia = 1 / ar
        for y in range(ly, hy + 1):
            for x in range(lx, hx + 1):
                px, py = x + .5, y + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) * ia; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) * ia; w0 = 1 - w1 - w2
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                if z >= Zb[y, x]: continue
                n0 = w0 * N[a, 0] + w1 * N[b, 0] + w2 * N[c, 0]; n1 = w0 * N[a, 1] + w1 * N[b, 1] + w2 * N[c, 1]; n2 = w0 * N[a, 2] + w1 * N[b, 2] + w2 * N[c, 2]; l = np.sqrt(n0 * n0 + n1 * n1 + n2 * n2) + 1e-9; n0 /= l; n1 /= l; n2 /= l
                s = amb + .18 * (n2 * .5 + .5)
                for k in range(len(L)): s += max(0., n0 * L[k, 0] + n1 * L[k, 1] + n2 * L[k, 2]) * L[k, 3]
                Zb[y, x] = z
                for k in range(3): Im[y, x, k] = C[i, k] * s


@nb.njit(cache=True, fastmath=True)
def _shadow(S, T, Sh):
    H, W = Sh.shape
    for i in range(len(T)):
        a, b, c = T[i]; x0, y0 = S[a, 0], S[a, 1]; x1, y1 = S[b, 0], S[b, 1]; x2, y2 = S[c, 0], S[c, 1]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9: continue
        lx, hx = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, W - 1); ly, hy = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, H - 1); ia = 1 / ar
        for y in range(ly, hy + 1):
            for x in range(lx, hx + 1):
                w1 = ((x + .5 - x0) * (y2 - y0) - (x2 - x0) * (y + .5 - y0)) * ia; w2 = ((x1 - x0) * (y + .5 - y0) - (x + .5 - x0) * (y1 - y0)) * ia
                if w1 >= 0 and w2 >= 0 and w1 + w2 <= 1: Sh[y, x] = 1


def box(c, h, col="gun"):
    c, h = np.array(c, float), np.array(h, float) / 2; P = np.array([c + h * (i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]); q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; V, F = [], []
    for f in q: n = len(V); V += [P[i] for i in f]; F += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    return np.array(V), np.array(F), np.tile(COL[col], (len(F), 1))


def rifle_boxes():
    """Stand-in for the carbine with the reference sizes of base_rig.RIFLE."""
    return [box((0, .10, .072), (.030, .26, .052)), box((0, .30, .072), (.044, .24, .050)), box((0, .48, .075), (.018, .14, .018)), box((0, -.14, .070), (.026, .20, .030)), box((0, -.265, .040), (.030, .08, .110)), box((0, -.012, -.008), (.026, .036, .100)), box((0, .095, -.045), (.024, .060, .150), "gun2"), box((0, .02, .120), (.034, .070, .040))]


def pistol_boxes(): return [box((0, .045, .055), (.026, .19, .032)), box((0, -.008, -.010), (.028, .044, .100))]


def shield_boxes(): return [box((0, .10, .02), (.56, .012, 1.05), "gun")]


class Viewer:
    def __init__(s, mesh="chr_base_tac", ss=2, lod=0): s.m = load_bfm(mesh, lod); s.ss = ss; s._weld()

    def _weld(s): _, s.inv = np.unique(np.round(s.m["P"], 5), axis=0, return_inverse=True); s.inv = s.inv.reshape(-1); s.nw = s.inv.max() + 1

    def skin(s, M):
        """M: dict bone -> 4x4 in blender armature space."""
        K = np.array([M[n] @ np.linalg.inv(R.REST[n]) for n in R.NAMES]); P = np.c_[s.m["P"], np.ones(len(s.m["P"]))]; return np.einsum("ni,nijk,nk->nj", s.m["W"].astype(float) / s.m["W"].sum(1, keepdims=True), K[s.m["J"]][:, :, :3, :], P)

    def normals(s, P, T, inv=None, nw=None):
        f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); inv = s.inv if inv is None else inv; nw = nw or s.nw; n = np.zeros((nw, 3))
        for k in range(3): np.add.at(n, inv[T[:, k]], f)
        return n[inv]

    def tile(s, M, view=(90, 6), W=200, H=260, cen=(0, 0, .92), hh=2.05, props=(), grid=0., grid_dir=(0, 1, 0), floor=True, bg=(.30, .32, .35), P=None):
        """view = (azimuth from the front: 0 front, 90 right side, 180 back; elevation). props = [(boxes, 4x4)]. grid = meters travelled."""
        a = s.ss; w, h = W * a, H * a; P = s.skin(M) if P is None else P; T = s.m["T"]; N = s.normals(P, T); C = s.m["C"]
        for bx, X in props:
            for V, F, c in bx:
                n = len(P); Q = V @ X[:3, :3].T + X[:3, 3]; fn = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); vn = np.zeros_like(Q)
                for k in range(3): vn[F[:, k]] = fn
                P = np.concatenate([P, Q]); N = np.concatenate([N, vn]); T = np.concatenate([T, F + n]); C = np.concatenate([C, c])
        az, el = np.radians(view[0]), np.radians(view[1]); d = np.array([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)]); r = np.array([-np.cos(az), np.sin(az), 0.]); u = np.cross(d, r) * 1.0; u = u if u[2] > 0 else -u
        sc = h / hh; c = np.array(cen, float); pr = lambda X: np.c_[((X - c) @ r) * sc + w / 2, h / 2 - ((X - c) @ u) * sc, -((X - c) @ d)]
        Im = np.empty((h, w, 3)); Im[:] = bg; Zb = np.full((h, w), 1e9)
        if floor and el > .01:
            yy, xx = np.mgrid[0:h, 0:w]; X0 = c + ((xx + .5 - w / 2) / sc)[..., None] * r + ((h / 2 - yy - .5) / sc)[..., None] * u; t = X0[..., 2] / d[2]; G = X0 - t[..., None] * d; ok = np.abs(G[..., 0]) < 40
            gd = np.array(grid_dir, float) * grid; gx, gy = G[..., 0] + gd[0], G[..., 1] + gd[1]; px = d[2] * sc; fx, fy = np.abs((gx / .5 + .5) % 1 - .5) * .5, np.abs((gy / .5 + .5) % 1 - .5) * .5; ln = (fx < 1.1 / sc) | (fy < 1.1 / px); big = ((np.floor(gx / .5) + np.floor(gy / .5)) % 2 == 0)
            col = np.where(ln[..., None], .16, np.where(big[..., None], .235, .215)) * np.array((1, 1.02, 1.05)); near = np.clip(1 - np.linalg.norm(G[..., :2], axis=-1) / 3.2, 0, 1)[..., None] ** .6; Sh = np.zeros((h, w), np.uint8); ld = np.array((.25, -.10, 1.)); Pf = P - (P[:, 2:3] / ld[2]) * ld; _shadow(pr(Pf), T, Sh)
            import cv2; sh = cv2.GaussianBlur(Sh.astype(np.float32), (0, 0), 2.2 * a)[..., None]; col = col * (1 - .62 * sh); Im = np.where(ok[..., None], Im * (1 - near) + col * near, Im)
        key = d * .55 + r * -.75 + np.array((0, 0, .75)); fil = d * .6 + r * .9 + np.array((0, 0, .1)); rim = -d * .9 + r * .4 + np.array((0, 0, .7)); L = np.array([[*(R._n(key)), 1.05], [*(R._n(fil)), .30], [*(R._n(rim)), .55]])
        _raster(pr(P), N, T, C.astype(np.float64), Zb, Im, L, .10); Im = np.clip(Im, 0, 1) ** (1 / 1.5); return Im.reshape(H, a, W, a, 3).mean((1, 3))


VIEWS = {"side": (90, 7), "left": (-90, 7), "front": (0, 7), "back": (180, 7), "q": (40, 12), "qb": (140, 12), "top": (0, 80)}


def label(im, text, xy=(6, 14), s=.42, c=(1, 1, 1)):
    import cv2; b = np.ascontiguousarray((im * 255).astype(np.uint8)); cv2.putText(b, text, (xy[0] + 1, xy[1] + 1), cv2.FONT_HERSHEY_SIMPLEX, s, (0, 0, 0), 1, cv2.LINE_AA); cv2.putText(b, text, xy, cv2.FONT_HERSHEY_SIMPLEX, s, tuple(int(255 * k) for k in c), 1, cv2.LINE_AA); return b / 255.


def clip_from_file(name, base=None):
    names, par, ib, bind, clips = load_bfa(); c = clips[name]; Ci = np.eye(4); Ci[:3, :3] = G2B; C = np.linalg.inv(Ci); out = []
    def world(loc): return loc
    for f in range(c["frames"]):
        M = {}; mats = []
        for i, n in enumerate(names):
            q, t = c["keys"][f, i]["r"].astype(float) / 32767, c["keys"][f, i]["t"].astype(float)
            if c["flags"] & 2:
                bq, bt = (base[i] if base is not None else (bind[i][3:], bind[i][:3])); L = np.eye(4); L[:3, :3] = quat_m(np.array(bq)) @ quat_m(q); L[:3, 3] = np.array(bt) + t
            else: L = np.eye(4); L[:3, :3] = quat_m(q); L[:3, 3] = t
            mats.append(mats[par[i]] @ L if par[i] >= 0 else L); M[n] = Ci @ mats[i] @ C
        out.append(M)
    return out, c


def sheet(v, name, frames, info, views=("side", "front", "q"), n=10, W=200, H=260, hh=2.05, cen=(0, 0, .92), props=None):
    dur = (len(frames) - 1) / 30.; idx = np.linspace(0, len(frames) - 1, n + (1 if info["loop"] else 0)).round().astype(int)[:n]; rows = []; sp = info["stride"] / dur if info["loop"] and dur else 0; hd = np.radians(info.get("heading", 0)); gd = (-np.sin(hd), np.cos(hd), 0)
    for vw in views:
        r = []
        for i in idx:
            M = frames[i]; P = props(M, i / 30., info) if props else []; im = v.tile(M, VIEWS[vw], W, H, cen, hh, P, grid=sp * i / 30., grid_dir=gd); r.append(label(im, f"{i / 30.:.2f}s", (5, H - 7), .33))
        rows.append(np.concatenate(r, 1))
    im = np.concatenate(rows, 0); return label(im, f"{name}  {len(frames)}f {dur:.2f}s" + (f"  stride {info['stride']:.2f} m = {sp:.2f} m/s" if sp else "") + ("  loop" if info["loop"] else ""), (6, 16), .48, (1, .9, .4))


def default_props(M, t, info):
    k = info.get("gun", "rifle"); out = []; I = np.eye(4)
    if info.get("rope"): out.append(([box((0, .230, 1.6), (.034, .034, 3.4), "prop")], I))
    if info.get("cart"): out.append(([box((0, .500, 1.02), (.56, .03, .03), "prop"), box((0, 1.0, .62), (.56, .90, .03), "gun"), box((0, .56, .55), (.03, .03, .95), "gun")], I))
    if info.get("vault"): x = 1.8 * float(np.clip((t - .14) / .66, 0, 1)); out.append(([box((0, .90 - x, .475), (1.4, .50, .95), "gun2")], I))
    if k in ("rifle", "pistol"): out.append((rifle_boxes() if k == "rifle" else pistol_boxes(), M["weapon"]))
    if info.get("shield"): out.append((shield_boxes(), M["prop_l"]))
    if info.get("mag") and any(a <= t <= b for a, b in info["mag"]): out.append(([box((0, 0, -.055), (.024, .060, .150), "prop")], M["prop_l"]))
    return out


if __name__ == "__main__":
    from PIL import Image
    a = sys.argv[1:]; opt = {}; pos = []
    while a:
        x = a.pop(0)
        if x.startswith("--"): opt[x[2:]] = a.pop(0) if a and not a[0].startswith("--") else True
        else: pos.append(x)
    out, names = pos[0], pos[1].split(","); W, H = map(int, opt.get("size", "200x260").split("x")); v = Viewer(opt.get("mesh", "chr_base_tac")); ims = []; src = opt.get("src", "code")
    import anim_clips as AC
    if names == ["all"]: names = list(AC.CLIPS)
    for nme in names:
        info = AC.CLIPS[nme]
        if src == "file":
            fr, c = clip_from_file(nme, None); info = dict(info, stride=c["stride"], loop=bool(c["flags"] & 1))
            if c["flags"] & 2: b, _ = clip_from_file(info["over"]); fr = [AC.over(b[0], m, R) for m in fr]
        else: fr = AC.frames(nme)
        ims.append(sheet(v, nme, fr, info, tuple(opt.get("views", info.get("views", "side,front,q")).split(",")), int(opt.get("n", 10)), W, H, float(opt.get("hh", info.get("hh", 2.05))), tuple(info.get("cen", (0, 0, .92))), default_props))
    w = max(i.shape[1] for i in ims); im = np.concatenate([np.pad(i, ((0, 6), (0, w - i.shape[1]), (0, 0))) for i in ims]); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); Image.fromarray((im * 255).astype(np.uint8)).save(out); print(out, im.shape)

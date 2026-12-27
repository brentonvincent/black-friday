"""gear_b: quick pictures on the processor (no graphics card, no window), with textures. Helper Python (~/gen3d/.venv/bin/python).
    look.py <out.png> fit_riot_a[,fit_heavy_a] [--clip heavy_walk --t 0,.3,.6] [--views front,q,side,back] [--size 420x700] [--hh 2.05 --cen 0,0,.95] [--with shield_riot:prop_l,wpn_lmg:weapon] [--plain | --parts (clothes green, soft gear brown, hard gear grey)] [--lod 1]
For shapes, fit and clips. How things really look is judged in the game renderer (build/tools/view)."""
import json, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..")); sys.path.insert(0, os.path.join(HERE, "..")); sys.dont_write_bytecode = True
import anim_view as AV, base_rig as R, numba as nb, cv2
nb.set_num_threads(4)
_M, _I = {}, {}
def mats():
    if not _M:
        for f in sorted(os.listdir(f"{ROOT}/data/materials")): _M.update(json.load(open(f"{ROOT}/data/materials/{f}")))
    return _M
def tex(k):
    if k not in _I:
        p = f"{ROOT}/art/out/tex/{k.split('/')[-1]}.png"; im = cv2.imread(p, cv2.IMREAD_UNCHANGED) if os.path.exists(p) else None
        if im is not None: im = im.astype(np.float32) / (65535 if im.dtype == np.uint16 else 255); im = im[..., None].repeat(3, 2) if im.ndim == 2 else im; im = np.concatenate([im[..., 2::-1], im[..., 3:4] if im.shape[2] == 4 else np.ones_like(im[..., :1])], 2)
        _I[k] = im
    return _I[k]


@nb.njit(cache=True, fastmath=True)
def _ras(S, T, Z, Id, B):
    H, W = Z.shape
    for i in range(len(T)):
        a, b, c = T[i]; x0, y0, z0 = S[a]; x1, y1, z1 = S[b]; x2, y2, z2 = S[c]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9: continue
        ia = 1 / ar
        for y in range(max(int(np.floor(min(y0, y1, y2))), 0), min(int(np.ceil(max(y0, y1, y2))), H - 1) + 1):
            for x in range(max(int(np.floor(min(x0, x1, x2))), 0), min(int(np.ceil(max(x0, x1, x2))), W - 1) + 1):
                px, py = x + .5, y + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) * ia; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) * ia; w0 = 1 - w1 - w2
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                if z < Z[y, x]: Z[y, x] = z; Id[y, x] = i; B[y, x, 0] = w0; B[y, x, 1] = w1; B[y, x, 2] = w2


def load(name, lod=0):
    b = open(f"{ROOT}/data/mesh/{name}.bfm", "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92; L = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl; Sb = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56].split(b"\0")[0].decode()) for i in range(ns)]; o += 56 * ns + 64 * nk
    v = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)], count=nv, offset=o); o += 32 * nv; col = np.frombuffer(b, "u1", 4 * nv, o).reshape(-1, 4).astype(np.float32) / 255; o += 4 * nv; J = Wt = None
    if fl & 1: s = np.frombuffer(b, "u1", 8 * nv, o).reshape(-1, 8); J, Wt = s[:, :4].astype(int), s[:, 4:] / 255.; o += 8 * nv
    I = np.frombuffer(b, "<u4", ni, o); T, M = [], []; lod = min(lod, nl - 1)
    for s in Sb[L[lod][0]:L[lod][0] + L[lod][1]]: t = I[s[0]:s[0] + s[1]].reshape(-1, 3); T.append(t); M += [s[2]] * len(t)
    def oct_(q): q = q / 32767.; z = 1 - np.abs(q).sum(1); n = np.stack([q[:, 0], q[:, 1], z], 1); k = z < 0; xy = (1 - np.abs(n[k][:, 1::-1])) * np.where(n[k][:, :2] >= 0, 1, -1); n[k, :2] = xy; return n / np.linalg.norm(n, axis=1, keepdims=True)
    G = AV.G2B; return dict(P=v["p"].astype(float) @ G.T, N=oct_(v["n"].astype(float)) @ G.T, Tg=oct_(v["t"].astype(float)) @ G.T, sg=np.where(col[:, 3] > .5, 1., -1.), uv=v["u0"].astype(float), col=col[:, :3], J=J, W=Wt, T=np.concatenate(T).astype(np.int64), M=np.array(M))


def clip(name):
    """All frames of a clip as matrices per bone; an additive one (hit_front ...) on top of the first frame of the clip it was made for."""
    fr, c = AV.clip_from_file(name)
    if c["flags"] & 2: import anim_clips as AC; names, _, _, _, clips = AV.load_bfa(); k = clips[AC.CLIPS[name]["over"]]["keys"][0]; fr, c = AV.clip_from_file(name, [(k[i]["r"].astype(float) / 32767, k[i]["t"].astype(float)) for i in range(len(names))])
    return fr, c


def pose(m, X):
    """X: matrices per bone (blender space) or one matrix for a rigid thing."""
    if m["J"] is None: A = np.eye(4) if isinstance(X, dict) else np.asarray(X); return m["P"] @ A[:3, :3].T + A[:3, 3], m["N"] @ A[:3, :3].T, m["Tg"] @ A[:3, :3].T
    K = np.array([X[n] @ np.linalg.inv(R.REST[n]) for n in R.NAMES]); Bm = np.einsum("ni,nijk->njk", m["W"] / m["W"].sum(1, keepdims=True), K[m["J"]]); return np.einsum("njk,nk->nj", Bm[:, :3], np.c_[m["P"], np.ones(len(m["P"]))]), np.einsum("njk,nk->nj", Bm[:, :3, :3], m["N"]), np.einsum("njk,nk->nj", Bm[:, :3, :3], m["Tg"])


def render(things, view=(0, 7), W=420, H=700, cen=(0, 0, .95), hh=2.05, ss=2, plain=False, light=1.):
    """things = [(mesh, matrices), ...]"""
    Ps, Ns, Ts, Tg, sg, uv, Ms, col, n = [], [], [], [], [], [], [], [], 0
    for m, X in things: P, N, T3 = pose(m, X); Ps.append(P); Ns.append(N); Tg.append(T3); sg.append(m["sg"]); uv.append(m["uv"]); col.append(m["col"]); Ts.append(m["T"] + n); Ms.append(m["M"]); n += len(P)
    P, N, Tg, sg, uv, T, M, col = (np.concatenate(x) for x in (Ps, Ns, Tg, sg, uv, Ts, Ms, col)); w, h = W * ss, H * ss; az, el = np.radians(view[0]), np.radians(view[1]); d = np.array([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)]); r = np.array([-np.cos(az), np.sin(az), 0.]); u = np.cross(d, r); u = u if u[2] > 0 else -u; sc = h / hh; c = np.array(cen, float); S = np.c_[((P - c) @ r) * sc + w / 2, h / 2 - ((P - c) @ u) * sc, -((P - c) @ d)]
    MT = mats(); names = sorted(set(M.tolist())); clear = np.array([MT.get(x, {}).get("mode") in ("glass", "blend") for x in names]); mi = np.searchsorted(names, M); out = None
    def layer(sel):
        Z = np.full((h, w), 1e9); Id = np.full((h, w), -1, np.int64); B = np.zeros((h, w, 3)); _ras(S, T[sel], Z, Id, B); return Z, Id, B, sel
    masks = np.array([MT.get(x, {}).get("mode") == "mask" for x in names]); sel = np.nonzero(~clear[mi])[0]
    def shade(Z, Id, B, sel):
        ok = Id >= 0; t = T[sel[Id[ok]]]; b = B[ok]; f = lambda A: np.einsum("ij,ijk->ik", b, A[t]) if A.ndim == 2 else (b * A[t]).sum(1); nn = f(N); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; q = f(uv); tg = f(Tg); s_ = f(sg); cc = f(col); mm = mi[sel[Id[ok]]]; alb = np.full((len(nn), 3), .35); al = np.ones(len(nn)); ro = np.full(len(nn), .6); me = np.zeros(len(nn)); gl = np.zeros((len(nn), 3))
        for k, x in enumerate(names):
            j = np.nonzero(mm == k)[0]
            if plain == "parts" and len(j): alb[j] = (.55, .55, .55) if "hard" in x or "_plate" in x else (.55, .34, .12) if "soft" in x else (.12, .30, .16) if "shirt" in x or "trousers" in x else (.10, .16, .45)      # clothes against gear: what pokes through?
            if not len(j) or plain: continue
            D = MT.get(x, {}); us = D.get("uv_scale", 1.); uq = q[j] * us; tint = np.array(D.get("tint", (1, 1, 1)), float)
            def pick(key):
                im = tex(D[key]) if D.get(key) else None
                if im is None: return None
                hh_, ww_ = im.shape[:2]; return im[(np.floor(uq[:, 1] * hh_).astype(int)) % hh_, (np.floor(uq[:, 0] * ww_).astype(int)) % ww_]
            a = pick("albedo"); alb[j] = (a[:, :3] ** 2.2 if a is not None else 1.) * tint; al[j] = a[:, 3] if a is not None and D.get("mode") == "mask" else 1.; o = pick("orm"); ro[j] = D.get("rough", 1.) * (o[:, 1] if o is not None else 1.); me[j] = D.get("metal", 0. if o is None else 1.) * (o[:, 2] if o is not None else 1.)
            if o is not None: cc[j, 0] = cc[j, 0] * o[:, 0]
            nm = pick("normal")
            if nm is not None:
                v = nm[:, :2] * 2 - 1; z = np.sqrt(np.clip(1 - (v ** 2).sum(1), 0, 1)); tt = tg[j] - nn[j] * (tg[j] * nn[j]).sum(1, keepdims=True); tt /= np.linalg.norm(tt, axis=1, keepdims=True) + 1e-9; bt = np.cross(nn[j], tt) * s_[j][:, None]; e = tt * v[:, :1] + bt * v[:, 1:2] + nn[j] * z[:, None]; nn[j] = e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-9)
            if D.get("emissive_scale"): gl[j] = np.array(D.get("emissive_color", tint)) * min(1.5, D["emissive_scale"] * .12)
        key = AV.R._n(d * .55 + r * -.75 + np.array((0, 0, .75))); fil = AV.R._n(d * .6 + r * .9 + np.array((0, 0, .1))); rim = AV.R._n(-d * .9 + r * .4 + np.array((0, 0, .7))); nv = np.clip((nn * d).sum(1), 0, 1); back = (nn * d).sum(1) < 0; nn[back] *= -1; L = np.zeros((len(nn), 3)); alb = alb * (1 - .55 * cc[:, 1:2]); dif = alb * (1 - me[:, None]); f0 = .04 * (1 - me[:, None]) + alb * me[:, None]; ao = cc[:, :1]
        for l, e, cl in ((key, 3.2, (1., .97, .92)), (fil, .9, (.80, .88, 1.)), (rim, 1.8, (.85, .92, 1.))):
            nl = np.clip((nn * l).sum(1), 0, 1); hv = l + d; hv /= np.linalg.norm(hv); nh = np.clip((nn * hv).sum(1), 0, 1); a2 = np.clip(ro, .08, 1) ** 4; D_ = a2 / (np.pi * (nh ** 2 * (a2 - 1) + 1) ** 2); L += (dif / np.pi * nl[:, None] + f0 * (D_ * .25 * nl)[:, None]) * e * np.array(cl) * np.pi
        up = nn[:, 2:3] * .5 + .5; L += dif * (.10 + .30 * up) * ao + f0 * (.12 + .5 * up) * ao * (1 - .6 * ro[:, None]); L += gl; return ok, L, al
    Im = np.full((h, w, 3), .13) * (1 + .25 * np.linspace(1, -1, h)[:, None, None]); Z, Id, B, s0 = layer(sel)
    if masks[mi[sel]].any():                                            # leaves and wire: a few passes behind the holes
        done = np.zeros((h, w), bool); cur = sel
        for _ in range(4):
            ok, L, al = shade(Z, Id, B, cur); k = al > .45; idx = np.nonzero(ok); good = np.zeros((h, w), bool); good[idx[0][k], idx[1][k]] = True; new = good & ~done; full = np.zeros((h, w, 3)); full[ok] = L; Im[new] = full[new]; done |= good; hole = ok & ~good & ~done
            if not hole.any(): break
            gone = np.unique(cur[Id[hole]]); cur = np.setdiff1d(cur, gone[masks[mi[gone]]]); Z, Id, B, cur = layer(cur)
    else: ok, L, al = shade(Z, Id, B, s0); Im[ok] = L
    if clear.any():
        cs = np.nonzero(clear[mi])[0]; Zc, Ic, Bc, _ = layer(cs); ok, L, al = shade(Zc, Ic, Bc, cs); vis = ok & (Zc < Z + 1e-6); full = np.zeros((h, w, 3)); full[ok] = L; tn = np.zeros((h, w, 3)); tn[ok] = np.array([MT.get(names[q], {}).get("tint", (1, 1, 1)) for q in range(len(names))])[mi[cs[Ic[ok]]]]; Im[vis] = Im[vis] * tn[vis] + full[vis] * .10 + .035
    Im = Im * light; Im = Im * (2.51 * Im + .03) / (Im * (2.43 * Im + .59) + .14); return (np.clip(Im, 0, 1) ** (1 / 2.2)).reshape(H, ss, W, ss, 3).mean((1, 3))


VIEWS = {"front": (0, 5), "q": (38, 8), "ql": (-38, 8), "side": (90, 5), "left": (-90, 5), "back": (180, 5), "qb": (142, 10), "qbl": (-142, 10), "top": (20, 62), "low": (25, -28)}


def main():
    from PIL import Image
    a = sys.argv[1:]; opt = {}; pos = []
    while a: x = a.pop(0); (opt.__setitem__(x[2:], a.pop(0) if a and not a[0].startswith("--") else True) if x.startswith("--") else pos.append(x))
    W, H = map(int, opt.get("size", "420x700").split("x")); cen = tuple(map(float, opt.get("cen", "0,0,.95").split(","))); hh = float(opt.get("hh", 2.05)); rows = []; lod = int(opt.get("lod", 0)); ex = [x.split(":") for x in opt["with"].split(",")] if "with" in opt else []; X0 = {n: R.REST[n] for n in R.NAMES}
    for name in pos[1].split(","):
        m = load(name, lod); frames = [X0]; tl = [""]
        if "clip" in opt:
            for cl in opt["clip"].split(","):
                fr, c = clip(cl); ts = [float(q) for q in opt.get("t", "0").split(",")]
                f2 = [fr[min(len(fr) - 1, int(round(t * 30)))] for t in ts]; frames = f2 if cl == opt["clip"].split(",")[0] else frames + f2; tl = [f"{cl} {t:.2f}" for t in ts] if len(frames) == len(ts) else tl + [f"{cl} {t:.2f}" for t in ts]
        for v in opt.get("views", "front,q,side,back").split(","):
            r = []
            for X, l in zip(frames, tl): th = [(m, X)] + [(load(n), X[b]) for n, b in ex]; im = render(th, VIEWS[v] if v in VIEWS else tuple(map(float, v.split("/"))), W, H, cen, hh, plain="parts" if "parts" in opt else "plain" in opt, light=float(opt.get("light", 1.))); r.append(AV.label(im, f"{name} {l}"))
            rows.append(r)
    if len(rows[0]) == 1: k = len(opt.get("views", "front,q,side,back").split(",")); im = np.concatenate([np.concatenate([r[0] for r in rows[i:i + k]], 1) for i in range(0, len(rows), k)])
    else: im = np.concatenate([np.concatenate(r, 1) for r in rows])
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(pos[0]); print(pos[0], im.shape)


if __name__ == "__main__": main()

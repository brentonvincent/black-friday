"""Attack dog, step 7: textures. The coat is laid tuft by tuft in 3D along the flow of the hair, so no seam of the texture layout shows; muscles, folds and toes come from the sculpt.
  dog_paint.py <work folder> [size 2048] [fur,mouth,gear]     out: art/out/tex/dog_*, dog_mouth_*, dog_gear_*"""
import os, sys, time
import numpy as np
from numba import njit, prange
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog_coat as C, dog_layout as L, dog_rig as R, texkit as tk
from dog_sculpt import EYE, EAR, EAR_AXIS
from texkit import noise, smooth, mix, srgb, lin
unit = C.unit


def tris(f): return np.concatenate([f[:, [0, 1, 2]], f[f[:, 2] != f[:, 3]][:, [0, 2, 3]]]), np.concatenate([np.arange(len(f)), np.flatnonzero(f[:, 2] != f[:, 3])])
def vnormals(v, t): n = np.zeros_like(v); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); [np.add.at(n, t[:, k], fn) for k in range(3)]; return unit(n)
def surface(d, keep=None):
    """Quads with corner uvs -> the tables texkit.maps wants."""
    f, uv = d["f"], d["uv"]; k = np.ones(len(f), bool) if keep is None else keep; v = d["v"].astype(float); n = vnormals(v, tris(f)[0]); f, uv = f[k], uv[k]; t, fi = tris(f); a = f[:, 2] != f[:, 3]; u = np.concatenate([uv[:, [0, 1, 2]], uv[a][:, [0, 2, 3]]]); return dict(v=v, t=t, n=n[t], uv=u, face=np.flatnonzero(k)[fi])


@njit(parallel=True, fastmath=True, error_model="numpy")
def _lay(P, N, lo, cell, dim, start, cnt, order, tp, td, tn, tb, ln, wd, bow, rnd, ns, bias, best, who, us, rs, second):
    for i in prange(len(P)):
        ix, iy, iz = int((P[i, 0] - lo[0]) / cell), int((P[i, 1] - lo[1]) / cell), int((P[i, 2] - lo[2]) / cell); c = (ix * dim[1] + iy) * dim[2] + iz
        for k in range(start[c], start[c] + cnt[c]):
            j = order[k]; x, y, z = P[i, 0] - tp[j, 0], P[i, 1] - tp[j, 1], P[i, 2] - tp[j, 2]; u = (x * td[j, 0] + y * td[j, 1] + z * td[j, 2]) / ln[j]
            if u <= 0 or u >= 1: continue
            if abs(x * tn[j, 0] + y * tn[j, 1] + z * tn[j, 2]) > .38 * ln[j] or N[i, 0] * tn[j, 0] + N[i, 1] * tn[j, 1] + N[i, 2] * tn[j, 2] < .25: continue
            w = wd[j] * (.62 + .9 * u if u < .42 else (.62 + .378) * ((1 - u) / .58) ** 1.1); r = (x * tb[j, 0] + y * tb[j, 1] + z * tb[j, 2] - bow[j] * u * u * ln[j]) / w
            if r <= -1 or r >= 1: continue
            q = (j * 73856093) ^ (int((r * .5 + .5) * ns[j]) * 19349663) ^ 0x5bd1e995; q = (q ^ (q >> 13)) * 1274126177 & 0x7fffffff; q ^= q >> 16
            if u > 1 - .45 * ((q & 0xffff) / 65535.0): continue                                    # every strand ends on its own: ragged points
            h = bias + u * .85 + rnd[j] * .38 - .30 * r * r
            if h > best[i]: second[i] = best[i]; best[i] = h; who[i] = j; us[i] = u; rs[i] = r
            elif h > second[i]: second[i] = h


THIN = .0029                                               # half the width of the narrowest tuft (m): three strands of three texels
def scatter(surf, W, rng, over, k_len, k_wd, wander, seed):
    """Tufts spread over the skin so that every spot is covered `over` times; size follows the local hair length. Wet hair: long narrow points that cross a little."""
    v, t = surf["v"], surf["t"]; c = v[t]; fn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); area = np.linalg.norm(fn, axis=1) / 2; ln = C.length(c.mean(1), W[t].mean(1)) * k_len; q = area * over / (ln * np.maximum(ln * k_wd, THIN) * 1.12); cnt = rng.poisson(q); i = np.repeat(np.arange(len(t)), cnt); a, b = rng.random(len(i)), rng.random(len(i)); s = a + b > 1; a[s], b[s] = 1 - a[s], 1 - b[s]; B_ = np.stack([1 - a - b, a, b], 1)[..., None]
    P = (c[i] * B_).sum(1); N = unit((surf["n"][i] * B_).sum(1)); w = (W[t[i]] * B_).sum(1); T = C.flow(P, N, w, wander, seed); T = unit(T + np.cross(N, T) * rng.normal(0, .13, len(P))[:, None]); ln = C.length(P, w) * k_len * rng.uniform(.75, 1.25, len(P)); P = P - T * (ln * .5)[:, None]; return dict(p=P, n=N, d=T, b=np.cross(N, T), l=ln, w=np.maximum(ln * k_wd, THIN) * rng.uniform(.72, 1.28, len(P)), W=w, at=P + T * (ln * .5)[:, None])


def strands(half, px): return np.clip(np.round(half * 2 * px / 3.2), 3, 13)      # strands side by side in a tuft
def lay(P, N, sets, rng, px):
    n = len(P); best = np.full(n, -1.0); second = np.full(n, -1.0); who = np.full(n, -1, np.int64); us, rs = np.zeros(n), np.zeros(n); layer = np.zeros(n, np.int8); base = 0
    for q, (s, bias) in enumerate(sets):
        cell = .012; lo = P.min(0) - .02; dim = ((P.max(0) - lo + .02) / cell).astype(np.int64) + 1; m = len(s["p"]); K = []; st = np.maximum(2, np.ceil(s["l"] / (cell * .55)).astype(int))
        for k in range(st.max() + 1):
            a = np.flatnonzero(st >= k); c = s["p"][a] + s["d"][a] * (s["l"][a] * k / st[a])[:, None]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1): r = s["w"][a] + .0025; g = np.floor((c + np.stack([dx * r, dy * r, dz * r], 1) - lo) / cell).astype(np.int64); g = np.clip(g, 0, dim - 1); K.append(np.unique(((g[:, 0] * dim[1] + g[:, 1]) * dim[2] + g[:, 2]) * m + a))
        K = np.unique(np.concatenate(K)); ce, a = K // m, K % m; cnt = np.bincount(ce, minlength=int(np.prod(dim))); start = np.r_[0, np.cumsum(cnt)[:-1]]; old = best.copy()
        w2 = np.full(n, -1, np.int64); _lay(P, N, lo, cell, dim, start, cnt, a, s["p"], s["d"], s["n"], s["b"], s["l"], s["w"], rng.normal(0, .10, m), rng.random(m), strands(s["w"], px), bias, best, w2, us, rs, second); hit = w2 >= 0; who[hit] = w2[hit] + base; layer[hit] = q; base += m
    return best, second, who, us, rs, layer


@njit(fastmath=True)
def _hash(a, b):
    out = np.empty(len(a))
    for i in range(len(a)): h = (a[i] * 73856093) ^ (b[i] * 19349663) ^ 0x5bd1e995; h = (h ^ (h >> 13)) * 1274126177 & 0x7fffffff; h ^= h >> 16; out[i] = (h & 0xffff) / 65535.0
    return out


def fur(w, res):
    t0 = time.time(); sk = dict(np.load(os.path.join(w, "skin.npz"))); W = sk["w"].astype(float); s = surface(sk, ~sk["hide"]); mp = tk.maps(s, res); P, N = mp["P"], mp["N"]; n = len(P); print("[fur]", n, "texels, median", int(np.median(mp["px"])), "px per meter", flush=True); rng = np.random.default_rng(3)
    uv_t = s["t"][mp["tri"]]; e1, e2 = s["v"][uv_t[:, 1]] - s["v"][uv_t[:, 0]], s["v"][uv_t[:, 2]] - s["v"][uv_t[:, 0]]; q = P - s["v"][uv_t[:, 0]]; d11, d12, d22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1); p1, p2 = (q * e1).sum(1), (q * e2).sum(1); de = d11 * d22 - d12 * d12 + 1e-20; b1, b2 = (d22 * p1 - d12 * p2) / de, (d11 * p2 - d12 * p1) / de; TW = W[uv_t[:, 0]] * (1 - b1 - b2)[:, None] + W[uv_t[:, 1]] * b1[:, None] + W[uv_t[:, 2]] * b2[:, None]
    # ---- shape from the sculpt
    h = np.load(os.path.join(w, "dog_high.npz")); hv, ht = h["v"].astype(float), h["t"]; hn = vnormals(hv, ht); bv = tk.Bvh(hv, ht); d, ti, a, b = bv.cast(P + N * .007, -N, .022); miss = ~np.isfinite(d)
    if miss.any(): _, ti[miss], a[miss], b[miss] = bv.closest(P[miss])
    HN = unit(hn[ht[ti, 0]] * (1 - a - b)[:, None] + hn[ht[ti, 1]] * a[:, None] + hn[ht[ti, 2]] * b[:, None]); bad = (HN * N).sum(1) < .15; HN[bad] = N[bad]; print("[fur] sculpt normals %.0f s" % (time.time() - t0), flush=True)
    # ---- shadows from the whole dog with its gear
    g = np.load(os.path.join(w, "gear.npz")); m_ = np.load(os.path.join(w, "mouth.npz")); mt = tris(m_["f"][~np.isin(m_["zone"], [list(m_["zones"]).index(z) for z in ("drool",)])])[0]; vs = [s["v"], g["v"].astype(float), m_["v"]]; ts = [s["t"], g["t"] + len(s["v"]), mt + len(s["v"]) + len(g["v"])]; low = tk.Bvh(np.concatenate(vs), np.concatenate(ts)); ao = low.ao(P, N, 40, .14); ao2 = low.ao(P, HN, 24, .035); bh = bv.ao(P + N * .0045, HN, 20, .016, eps=.0012); print("[fur] shadows %.0f s" % (time.time() - t0), flush=True)
    # ---- hair in three lengths: short dense undercoat, normal tufts, long wet points on top
    sets = [(scatter(s, W, rng, 5.5, .62, .17, .22, 21), 0.0), (scatter(s, W, rng, 4.6, 1.0, .125, .20, 22), .16), (scatter(s, W, rng, 1.5, 1.45, .092, .26, 23), .52)]; print("[fur] tufts", [len(q["p"]) for q, _ in sets], flush=True); best, second, who, u, r, layer = lay(P, N, sets, rng, float(np.median(mp["px"]))); none = who < 0; print("[fur] bare texels", int(none.sum()), "%.0f s" % (time.time() - t0), flush=True)
    at = np.concatenate([q["at"] for q, _ in sets]); tn = np.concatenate([q["n"] for q, _ in sets]); tw = np.concatenate([q["W"] for q, _ in sets]); tl = np.concatenate([q["l"] for q, _ in sets]); wd = np.concatenate([q["w"] for q, _ in sets]); dark, pale, _ = C.pattern(at, tn, tw); _, _, nose = C.pattern(P, N, TW); wj = np.maximum(who, 0); tr = rng.random(len(at)); tint = rng.normal(1, .13, len(at))
    k = strands(wd[wj], float(np.median(mp["px"]))); sp = (r * .5 + .5) * k; si = np.floor(sp).astype(np.int64); fr = sp - si; hs = _hash(wj, si); hs2 = _hash(wj + 991, si); ridge = 1 - np.abs(2 * fr - 1)
    blk = (dark[wj] + (hs - .5) * .55 + (tr[wj] - .5) * .28 + .30 * (u - .5) * (dark[wj] > .12)) > .5; pl = np.clip(pale[wj] + (hs2 - .5) * .35 + (tr[wj] - .5) * .25, 0, 1); warm = noise(P, 7, 4, 91)
    base = mix(np.broadcast_to(C.TAN, (n, 3)) * (1 - .25 * warm)[:, None] + C.RED * (.25 * warm)[:, None], C.PALE, pl); base = np.where((blk & (hs2 < .22))[:, None], C.SOOT * 1.5, np.where(blk[:, None], C.BLACK * 1.5, base)); gap = np.clip((best - np.maximum(second, -.2)) / .30, 0, 1)
    shade = (.42 + .58 * smooth(0, .55, u)) * (.80 + .42 * hs) * tint[wj] * (.72 + .28 * smooth(1.0, .55, np.abs(r))) * (.70 + .38 * ridge); shade *= np.where(layer == 2, 1.10, np.where(layer == 1, 1.0, .74)); alb = base * np.clip(shade, .15, 1.7)[:, None]; H = (best * .0010 * np.clip(C.length(P, TW) / .02, .35, 1.6) + ridge * .00016); H[none] = 0; alb[none] = C.SOOT
    rough = np.where(layer == 2, .46, np.where(layer == 1, .55, .66)) + .10 * (hs - .5) - .05 * u + .24 * smooth(.015, .007, C.length(P, TW))      # short hair on face and paws scatters light, long wet guard hair glints
    # ---- bare skin: nose leather, lips, eye rims, pads of the paws, inside of the ears
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; de = np.linalg.norm(np.stack([x, y, z], 1) - EYE, axis=1); from dog_retopo import almond; al = almond(np.stack([x, y, z], 1))[0]; rim = smooth(1.62, 1.18, al) * (de < .022); L_ = max(__import__("dog_retopo").loops(sk["f"]), key=len); lp = sk["v"][L_].astype(float); lipd = tk.seg_distance(P, lp, np.roll(lp, -1, 0), None, .012); lip = smooth(.0068, .0036, lipd + .0016 * (noise(P, 130, 3, 5) - .5)); sole = smooth(-.55, -.80, N[:, 2]) * (z < .022); fdir = noise(P, 520, 2, 8); cell = tk.cells(P, 430, 4); cell = cell[0] if isinstance(cell, tuple) else cell; cell = cell[:, 0] if cell.ndim > 1 else cell
    leather = np.maximum(nose, sole); skin = np.maximum.reduce([leather, lip, rim]); cx, cy, hw = (np.interp(z, EAR[:, 0], EAR[:, i]) for i in (1, 2, 4)); ew = ((x - cx) * EAR_AXIS[0] + (y - cy) * EAR_AXIS[1]) / hw + .22 * (noise(P * [1, 1, .12], 330, 2, 9) - .5); earin = C.group(TW, "ear") * smooth(.05, .5, N[:, 1] + .3 * N[:, 0] * 0) * smooth(.80, .45, np.abs(ew - .05)) * smooth(.748, .764, z) * .85; alb = mix(alb, C.SKIN * (1.0 + .5 * fdir)[:, None], skin); alb = mix(alb, np.array([.092, .056, .049]) * (.75 + .6 * warm)[:, None], earin); cv = np.clip(cell, 0, 1); H = H * (1 - skin) + skin * (-.00016 * smooth(.25, .0, cv)) * leather; alb *= (1 - leather * .35 * smooth(.25, 0, cv))[:, None]; rough = rough * (1 - skin) + skin * np.where(leather > .5, .30, .24); rough = rough * (1 - earin) + .55 * earin
    # nostrils
    nt = np.sqrt(((x - .0087) / .0040)**2 + ((z - (.6591 - (x - .0087) * .5)) / .0050)**2) + smooth(.552, .546, y) * 3; hole = smooth(1.15, .75, nt); alb *= (1 - .93 * hole)[:, None]; H -= .0022 * hole
    # ---- wet: water darkens the coat, runs down in strands, mud on paws and belly
    wet = np.clip(.55 + .6 * (noise(P, 9, 4, 61) - .45), 0, 1) * (1 - skin); alb *= (1 - .30 * wet)[:, None]; rough -= .10 * wet; mud = np.clip(smooth(.20, .02, z + .10 * (noise(P, 22, 4, 62) - .5)) * .75, 0, 1) * (1 - skin * .5); alb = mix(alb, np.array([.060, .046, .034]) * (.6 + .8 * noise(P, 140, 3, 63))[:, None], mud * .62); rough = rough + .12 * mud
    occ = np.clip(ao * .7 + ao2 * .3, 0, 1) * (.35 + .65 * np.clip(bh, 0, 1)) * (.62 + .38 * smooth(-.05, .45, best - .35)); alb *= (.55 + .45 * smooth(.0, .55, occ))[:, None]
    nm = tk.normal_map(mp, H, 1.0); fx = nm[mp["mask"]]; tx, ty = (HN * mp["T"]).sum(1), (HN * mp["B"]).sum(1); tz = np.maximum((HN * N).sum(1), .2); o = unit(np.stack([tx / tz + fx[:, 0] / np.maximum(fx[:, 2], .2), ty / tz + fx[:, 1] / np.maximum(fx[:, 2], .2), np.ones(n)], 1)); tk.save("dog", mp, np.clip(alb, .003, .9), o, np.clip(occ * 1.15, 0, 1), np.clip(rough, .16, .95), np.zeros(n)); print("[fur] done %.0f s" % (time.time() - t0), flush=True)


# ------------------------------------------------------------------ mouth, eyes, claws: painted straight into the fields of the atlas
def mouth(res=1024):
    from PIL import Image
    from dog_mouth import ATLAS
    A = np.zeros((res, res, 3)) + .02; O = np.dstack([np.ones((res, res)), np.full((res, res), .3), np.zeros((res, res))]); H = np.zeros((res, res)); rng = np.random.default_rng(6)
    def field(z): u0, v0, u1, v1 = ATLAS[z]; y0, y1, x0, x1 = int(round((1 - v1) * res)), int(round((1 - v0) * res)), int(round(u0 * res)), int(round(u1 * res)); h, w = y1 - y0, x1 - x0; u, v = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h); return (slice(y0, y1), slice(x0, x1)), u, v
    nz = lambda u, v, f, o=4, s=0: noise(np.stack([np.ravel(u * f[0]), np.ravel(v * f[1]), 0 * np.ravel(u) + s * 7.7], 1), 1.0, o, 100 + s).reshape(np.shape(u)); M = lambda a, b, k: a * (1 - k[..., None]) + b * k[..., None]; c3 = lambda *c: np.array(c, float)
    # teeth: ivory, stained at the root, hairline cracks along the crown
    s, u, v = field("tooth"); can = v > .5; h = np.where(can, (v - .52) / .46, v / .46); n = nz(u, v, (40, 9), 4, 1); a = M(np.broadcast_to(c3(.52, .44, .30), u.shape + (3,)), c3(.70, .64, .50), smooth(.15, .8, h)); a = M(a, c3(.16, .085, .035), smooth(.30, .02, h + .22 * (n - .5)) * .85); cr = smooth(.06, .0, np.abs(nz(u, v, (52, 3.2), 3, 2) - .5) * 2) * smooth(.1, .5, h) * .22; A[s] = a * (1 - cr)[..., None] * (.86 + .28 * n)[..., None]; O[s] = np.dstack([.55 + .45 * smooth(0, .25, h), .17 + .16 * n + .12 * smooth(.3, 0, h), 0 * u]); H[s] = -.35 * cr + .10 * n
    # gums: wet pink with the black patches of a shepherd
    for z, sd in (("gum_u", 3), ("gum_l", 4)): s, u, v = field(z); n = nz(u, v, (46, 6), 5, sd); p = smooth(.52, .60, nz(u, v, (17, 2.6), 4, sd + 20)); vs = smooth(.10, 0, np.abs(nz(u, v, (60, 12), 4, sd + 40) - .5) * 2); a = M(np.broadcast_to(c3(.36, .105, .095), u.shape + (3,)), c3(.48, .19, .165), n); a = M(a, c3(.30, .035, .035), vs * .45); a = M(a, c3(.020, .013, .014), p * .92); A[s] = a * (.50 + .5 * smooth(0, .3, v) * smooth(1, .75, v))[..., None]; O[s] = np.dstack([.6 + .4 * smooth(0, .25, v), .15 + .14 * n, 0 * u]); H[s] = .8 * n + .2 * vs
    s, u, v = field("palate"); ph = (v * 9.5 + .55 * np.abs(u - .5)**1.2 * 3); rg = np.sin(ph * 2 * np.pi) * .5 + .5; n = nz(u, v, (14, 20), 4, 7); p = smooth(.50, .58, nz(u, v, (5, 6), 4, 8)); a = M(np.broadcast_to(c3(.21, .062, .058), u.shape + (3,)), c3(.44, .175, .155), smooth(.2, .9, rg)); A[s] = M(a, c3(.022, .014, .016), p * .9) * (.75 + .5 * n)[..., None]; O[s] = np.dstack([.45 + .55 * rg, .18 + .15 * n, 0 * u]); H[s] = 2.4 * rg + .5 * n
    # tongue: rough top with a groove, smooth wet underside
    s, u, v = field("tongue"); topf = smooth(.48, .40, u) + smooth(.98, 1.0, u); cen = np.abs(u - .25) / .25; n = nz(u, v, (30, 40), 4, 9); pa = nz(u, v, (170, 210), 2, 10); a = M(np.broadcast_to(c3(.43, .125, .115), u.shape + (3,)), c3(.58, .235, .215), np.clip(pa * .9 + .25 * n, 0, 1) * topf); a = M(a, c3(.24, .055, .058), smooth(.16, 0, cen) * topf * .75); a = M(a, c3(.26, .06, .07), (1 - topf) * .6); A[s] = a * (.42 + .58 * smooth(0, .42, v))[..., None]; O[s] = np.dstack([.5 + .5 * smooth(0, .4, v), .24 + .16 * pa * topf, 0 * u]); H[s] = 1.5 * pa * topf - 1.6 * smooth(.16, 0, cen) * topf + .5 * n
    s, u, v = field("lining"); n = nz(u, v, (60, 5), 4, 11); a = M(np.broadcast_to(c3(.018, .012, .013), u.shape + (3,)), c3(.150, .040, .038), smooth(.26, .52, v + .22 * (n - .5)) * smooth(.62, .48, nz(u, v, (9, 3), 4, 31))); A[s] = a * (1 - .55 * smooth(.30, .62, v))[..., None]; O[s] = np.dstack([1 - .55 * smooth(.2, .6, v), .16 + .14 * n, 0 * u]); H[s] = 1.2 * n
    s, u, v = field("throat"); n = nz(u, v, (12, 6), 4, 12); A[s] = (c3(.17, .032, .030) * (1 - smooth(.0, .75, v))[..., None] + .0015) * (.6 + .8 * n)[..., None]; O[s] = np.dstack([.7 * (1 - v), .24 + .1 * n, 0 * u]); H[s] = n
    s, u, v = field("claw"); n = nz(u, v, (8, 5), 4, 13); A[s] = M(np.broadcast_to(c3(.030, .024, .020), u.shape + (3,)), c3(.115, .085, .060), smooth(.55, 1, v) * .7) * (.6 + .9 * n)[..., None]; O[s] = np.dstack([.5 + .5 * smooth(0, .4, v), .34 + .2 * n, 0 * u]); H[s] = .5 * nz(u, v, (40, 3), 3, 14)
    s, u, v = field("drool"); A[s] = c3(.46, .47, .45); O[s] = np.dstack([0 * u + 1, 0 * u + .05, 0 * u])
    # eye: big pupil, amber iris with fibres, dark ring, dull sclera going dark under the lids
    s, u, v = field("eye"); x, y = (u - .5) * 2, (v - .5) * 2; r = np.hypot(x, y); an = np.arctan2(y, x); f = nz(np.cos(an) * 9 + 20, np.sin(an) * 9 + r * 1.5 + 20, (1, 1), 4, 15); f2 = nz(np.cos(an) * 30 + 40, np.sin(an) * 30 + r * 3 + 40, (1, 1), 3, 16); ir, pu = .555, .245 + .004 * np.sin(an * 7); a = M(np.broadcast_to(c3(.100, .040, .010), u.shape + (3,)), c3(.235, .105, .022), np.clip(f * .8 + f2 * .5 - .15, 0, 1)); a = M(a, c3(.075, .026, .008), smooth(pu + .10, pu, r) * .8); a = M(a, c3(.018, .010, .007), smooth(ir - .085, ir - .005, r)); a = M(a, c3(.0015, .0013, .0015), smooth(pu + .018, pu - .010, r)); sc = M(np.broadcast_to(c3(.135, .098, .078), u.shape + (3,)), c3(.070, .022, .018), smooth(.45, .85, nz(u, v, (14, 14), 4, 17)) * .7) * (1 - .85 * smooth(.52, .80, r))[..., None]; a = M(a, sc, smooth(ir - .004, ir + .022, r)); A[s] = a; O[s] = np.dstack([1 - .6 * smooth(.6, .95, r), 0 * u + .06, 0 * u]); H[s] = 0
    from scipy.ndimage import gaussian_filter
    gy, gx = np.gradient(gaussian_filter(H, .6)); nr = unit(np.stack([-gx * 1.1, gy * 1.1, np.ones_like(H)], -1)); sv = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(tk.TEX, f"dog_mouth_{k}.png"), compress_level=6); sv(srgb(A), "a"); sv(nr * .5 + .5, "n"); sv(O, "orm"); print("[mouth] atlas", res, flush=True)


# ------------------------------------------------------------------ harness
def gear(w, res=1024):
    from machine_paint import Paint, percent, text
    p = Paint(os.path.join(w, "gear.npz"), res, ao_rays=40, ao_radius=.05, seed=9); P, N = p.P, p.N; tb = p.mp; T, B_ = tb["T"], tb["B"]; cloth = p.on("carrier", "pad", "webbing", "pouch")
    p.base("carrier", (.020, .020, .019), .82, 0, .16); p.base("pad", (.034, .035, .031), .80, 0, .14); p.base("webbing", (.026, .026, .0245), .74, 0, .12); p.base("pouch", (.040, .038, .032), .80, 0, .14); p.base("plastic", (.014, .014, .0145), .42, 0, .10, grain=.00004); p.base("metal", (.155, .150, .145), .40, 1.0, .14); p.base("rubber", (.012, .012, .012), .62, 0, .10); p.base("patch", tuple(lin("#8C2F1B")), .84, 0, .10); p.base("led", (.10, .008, .006), .2, 0)
    # weave: fabric threads run in the texture directions of each piece
    U, V_ = (P * T).sum(1), (P * B_).sum(1); th = np.sin(U * 2 * np.pi / .00125) * np.sin(V_ * 2 * np.pi / .00125); big = np.sin((U + V_) * 2 * np.pi / .0031) * .5 + .5; p.h += cloth * .00005 * th; p.alb *= (1 + cloth * .10 * th)[:, None]; pat = p.on("patch"); tw = np.sin((U + V_) * 2 * np.pi / .0016); p.h += pat * .00007 * tw; p.alb *= (1 + pat * .14 * tw)[:, None]
    # ribbing along the straps
    d = dict(np.load(os.path.join(w, "gear.npz"))); wb = p.on("webbing"); ax = np.abs(N @ np.array([0, 1.0, 0])); p.h += wb * .00012 * np.sin(V_ * 2 * np.pi / .0034); p.alb *= (1 + wb * .13 * np.sin(V_ * 2 * np.pi / .0034))[:, None]
    # seams on pads and pouches, a row of loops on the open side of the carrier
    y, z = P[:, 1], P[:, 2]; ang = np.arctan2(np.abs(P[:, 0]), z - np.interp(y, (-.14, 0, .10, .20), (.545, .500, .480, .480))); rad = np.hypot(P[:, 0], z - .50); pad = p.on("pad") & (y < .16)
    for y0, y1 in ((.066, .119), (-.014, .058), (-.100, -.022)):
        for a0, a1 in ((-.40, .40), (.47, 1.0)):
            m = pad & (y > y0) & (y < y1) & (ang > (0 if a0 < 0 else a0 - .02)) & (ang < a1 + .02); dd = np.minimum.reduce([y - y0, y1 - y, (a1 - ang) * rad] + ([(ang - a0) * rad] if a0 > 0 else [])); g = np.exp(-((dd - .0075) / .0009)**2) * m; st = (np.sin((np.where(np.minimum(y - y0, y1 - y) < .012, ang * rad, y)) * 2 * np.pi / .0036) > -.25); p.h -= .00045 * g; p.alb *= (1 - .45 * g)[:, None]; k = g * st; p.alb = mix(p.alb, np.array([.10, .098, .088]), k * .55); p.h += .00030 * k
    car = p.on("carrier") & (ang > 1.02); 
    for zz in np.arange(.434, .58, .036): b = smooth(.0098, .0088, np.abs(z - zz)) * car; bow = np.sin((y % .038) / .038 * np.pi); p.h += (.0005 + .0006 * bow) * b; p.alb = mix(p.alb, np.array([.040, .040, .036]) * (1 + .20 * np.sin(z * 2 * np.pi / .0022))[:, None], b * .85); e = np.exp(-((np.abs(z - zz) - .0100) / .0009)**2) * car; p.alb *= (1 - .55 * e)[:, None]; q = np.exp(-(((y + .019) % .038 - .019) / .0012)**2) * smooth(.0082, .0072, np.abs(z - zz)) * car; p.h -= .0005 * q; p.alb = mix(p.alb, np.array([.075, .073, .064]), q * .55)
    # patches: embroidered mark with a stitched border
    al, ho = percent(384); im = np.dstack([al, ho]); M_ = [str(q) for q in d["bones"]]; ct = {}
    for nm in ("patch_r", "patch_l", "patch_c"):
        vi = np.flatnonzero(d["vb"] == M_.index(nm)); tt = np.isin(d["t"], vi).all(1); v = d["v"][d["t"][tt]].astype(float); fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); nn = fn.sum(0); nn /= np.linalg.norm(nn); c = (v.reshape(-1, 3).min(0) + v.reshape(-1, 3).max(0)) / 2; up = np.array([0, 0, 1.0]); up -= nn * nn[2]; up /= np.linalg.norm(up); ri = np.cross(up, nn); q = v.reshape(-1, 3) - c; hw, hh = np.abs(q @ ri).max(), np.abs(q @ up).max(); s = min(hw, hh) * 1.50; o = p.project(im, c, ri, up, s, s, depth=.05, cosm=.2); mk = o[:, 0] * pat; p.alb = mix(p.alb, np.array([.56, .53, .47]) * (1 + .12 * np.sin((U - V_) * 2 * np.pi / .0011))[:, None], mk * .93); p.h += .00028 * mk; p.alb *= (1 - .75 * o[:, 1] * pat)[:, None]
        near = pat & (np.linalg.norm(P - c, axis=1) < hw * 1.6) & (N @ nn > .3); a, b = np.abs((P - c) @ ri), np.abs((P - c) @ up); e = np.minimum(hw - a, hh - b); br = smooth(.0032, .0022, e) * near; p.alb = mix(p.alb, np.array([.085, .020, .010]) * (1 + .35 * np.sin((a + b) * 2 * np.pi / .0014))[:, None], br); p.h += .00035 * br
    p.emit[p.on("led")] = (1, 1, 1); p.scratches(["plastic", "metal"], 200, (.004, .02), .00035, light=(.12, .12, .12), metal=0); fz = noise(P, 60, 4, 77); wear = cloth * smooth(.50, .80, fz) * (.25 + .75 * smooth(.02, .0, np.minimum(p.ed, .02))); p.alb = mix(p.alb, p.alb * 1.7 + .010, wear * .5); p.dust(.42, (.095, .078, .060), low=None, up=.12); wet = np.clip(.5 + .7 * (noise(P, 11, 4, 78) - .45), 0, 1); p.alb *= (1 - .22 * wet * cloth)[:, None]; p.rough -= .16 * wet * cloth; p.cavity(.6); p.finish("dog_gear", emit=True)


if __name__ == "__main__":
    w = sys.argv[1]; res = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; what = sys.argv[3].split(",") if len(sys.argv) > 3 else ["fur", "mouth", "gear"]
    if "fur" in what: fur(w, res)
    if "mouth" in what: mouth(min(1024, res))
    if "gear" in what: gear(w, min(1024, res))

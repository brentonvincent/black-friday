"""Who wears what: places every piece of gear.py on each player's own layer of clothes. Called by gear.py fit; result src/gear_fit.npz + gear_fit.json, read in Blender by gear_p_looks.py."""
import json
import numpy as np
import gear as G, layers, pieces as PC, heads as HD, items as IT, sculpts as SC, shapes as SH
from shapes import *
LAYER = {1: "vestw", 2: "jacket", 3: "jacket", 4: "vesth"}


class Who:
    def __init__(s, k, low): s.k, s.low, s.P, s.cov, s.sock, s.tape = k, low, [], [], {}, None; s.fl = layers.torso(LAYER[k]); s.f, s.b = PC.carrier(s.fl)

    def add(s, piece, V, bone="body", keep=1., left=False, mat=None, cover=False, name=None):
        """V: points in the order of the piece's own low mesh. left: mirrored copy (points already mirrored)."""
        V = V.V if isinstance(V, Mesh) else np.asarray(V, float); assert len(V) == len(s.low[f"{piece}_V"]), (piece, len(V), len(s.low[f"{piece}_V"])); F, uv = s.low[f"{piece}_F"], s.low[f"{piece}_uv"]; F, uv = (F[:, ::-1], uv[:, ::-1]) if left else (F, uv); s.P.append(dict(name=name or piece, piece=piece, mat=mat or s.low["mat"][piece], bone=bone, keep=keep, V=V, F=F, uv=uv)); m = Mesh(V, F, uv)
        if cover: s.cov.append(m)
        return m

    def raw(s, name, m, mat, bone="body", keep=1., uv=None):
        s.P.append(dict(name=name, piece=None, mat=mat, bone=bone, keep=keep, V=m.V, F=m.F, uv=m.UV if uv is None else uv))
        if mat == "strip": s.P[-1]["far"] = [wide(m, 1.7, .0030), wide(m, 3.0, .0075, 2)]           # from far away a strip of 18 mm is thinner than a pixel
        return m

    def both(s, piece, fn, **o):
        """A band built on the right and on the left side: fn(side, rows) -> strap."""
        ref = {"strap": "strap", "cummer": "cummer", "side": "side"}[piece]; r = G.REF[ref].rows; m = fn(1, r); s.add(piece, m, name=o.pop("name", piece) + "_r", **o); l = fn(-1, r); s.add(piece, l.V.reshape(r, -1, 3)[:, ::-1].reshape(-1, 3), left=True, name=piece + "_l", **o); return m, l

    def place(s, piece, at, fn, bone="piece", keep=1., name=None, **o): m = IT.place(s.fl, at, fn(True), **o); return s.add(piece, m, bone, keep, name=name)

    def hang(s, piece, a, z, fn, drop=.10, lift=.006, bone="piece", keep=1., turn=0., name=None, lay=None):
        """Something that hangs at the belt: its up axis follows the clothes below."""
        f = (lay or s.fl).smooth(.012); t, d = f.on(V3(*IT.hip(a, z))[None], 0., 24)[0], f.on(V3(*IT.hip(a, z - drop))[None], 0., 24)[0]; _, n = f.dn(t[None]); D = unit(V3(np.sin(PC.rad(a)), np.cos(PC.rad(a)), 0) + unit(n[0]) * (1, 1, 0)); g = max(0., (d - t) @ D); u = unit((t - d) - D * 0. + 0 * D) if g > 0 else V3(0, 0, 1); y = unit(D - u * (D @ u)); M = np.stack([np.cross(y, u), y, u], 1); return s.add(piece, fn(True).moved(M @ rot((0, 1, 0), turn), t + y * lift), bone, keep, name=name)


def wide(m, k, lift, skip=1):
    """The same strip as a plain ribbon, k times as wide, a little further out: for the far detail levels."""
    P = m.V.reshape(len(m.V) // 4, 4, 3); P = P[np.unique(np.r_[np.arange(0, len(P) - 1, skip), len(P) - 1])]; c, W = (P[:, 0] + P[:, 3]) / 2, P[:, 3] - P[:, 0]; T = np.gradient(c, axis=0); T[[0, -1]] = c[1] - c[-2] if np.allclose(c[0], c[-1]) else T[[0, -1]]; N = unit(np.cross(unit(T), W)); mid = P[:, 1:3].mean(1) - c; N *= np.sign((N * mid).sum()); h = (mid * N).sum(1) + lift; Q = np.stack([c - W * k / 2 + N * h[:, None], c + W * k / 2 + N * h[:, None]], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))] / .05; r = lattice(Q, uv=np.stack(np.meshgrid(np.array([0., 1.]), L), -1)); nn = np.cross(r.V[r.F[:, 1]] - r.V[r.F[:, 0]], r.V[r.F[:, 2]] - r.V[r.F[:, 0]]); return r if (nn * np.repeat(N, 2, 0)[r.F[:, 0]]).sum() > 0 else r.flipped()


def small(V, F, uv, n):
    """The same thing with n triangles for the farthest level: shape first, then every corner takes its place on the sheet from the nearest spot of the same patch of the sheet."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    A, B = SC.decimate(V.astype(float), F, n); c = {}; e = []                                      # patches: faces that share an edge on the body and on the sheet
    for f, (t, q) in enumerate(zip(F, uv)):
        for a, b in ((0, 1), (1, 2), (2, 0)): k = tuple(sorted([(int(t[a]), *np.round(q[a], 5)), (int(t[b]), *np.round(q[b], 5))])); (e.append((f, c[k])) if k in c else c.__setitem__(k, f))
    e = np.array(e); _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(F), len(F))), directed=False)
    r = np.random.default_rng(1).random((len(F), 80, 2)); r = np.where(r.sum(2, keepdims=True) > 1, 1 - r, r); w = np.concatenate([1 - r.sum(2, keepdims=True), r], 2); S = np.einsum("fsk,fkd->fsd", w, V[F]); T = np.einsum("fsk,fkd->fsd", w, uv)
    N = lambda V, F: unit(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])); no, nn = N(V, F), N(A, B); mid = A[B].mean(1); ks = cKDTree(S.reshape(-1, 3)).query(mid, 160)[1] // 80
    home = lab[[next((i for i in ks[f] if no[i] @ nn[f] > .5), ks[f][0]) for f in range(len(B))]]; out = np.zeros((len(B), 3, 2)); big = {l: (cKDTree(S[lab == l].reshape(-1, 3)), T[lab == l].reshape(-1, 2)) for l in np.unique(home)}
    for f, l in enumerate(home): out[f] = big[l][1][big[l][0].query(A[B[f]])[1]]
    return Mesh(A, B, out)


def strip_uv(m, across=None):
    """0..1 across the band, repeats every 5 cm along it."""
    u = m.UV.copy(); u[..., 0] = (u[..., 0] - u[..., 0].min()) / np.ptp(u[..., 0]); u[..., 1] /= .05; return u


def common(w, pouches=(-.080, 0., .080), belt=True, cummer=True, belt_off=0., patch=(.043, 1.3725)):
    k, fl, f, b = w.k, w.fl, w.f, w.b; w.add("plate_f", f.mesh(True), "spine_03", cover=True); w.add("plate_b", b.mesh(True), "spine_03", cover=True); w.both("strap", lambda sx, r: PC.shoulder(fl, sx, True, r), cover=True, bone="strap")
    if cummer: w.both("cummer", lambda sx, r: PC.cummer(fl, sx, True, r), cover=True, bone="wrap")
    for x in pouches: w.add("pouch", PC.on_plate(f, PC.pouch(low=True), x, 1.190), "spine_03"); w.add("mag", PC.on_plate(f, PC.magazine(True), x, 1.252), "spine_03", .7)
    if belt: m = PC.belt(fl, True, rows=G.REF["belt"].rows, off=belt_off); w.add("belt", m, cover=belt_off == 0.); c = (m.path[0] + m.path[-1]) / 2; _, n = fl.smooth(.012).dn(c[None]); w.add("beltbuckle", IT.belt_buckle(True).moved(frame_on(unit(n[0])), c + unit(n[0]) * .0008), "piece")
    w.add("handle", PC.handle(b, True), "spine_03", .5)
    for sx in (1, -1): w.add("buckle", PC.on_plate(f, PC.buckle(low=True), sx * .0865, 1.399, .0045), "spine_03", .6)
    M, L = PC.lamp_seat(fl); w.add("lamp", PC.lamp(True).moved(M, L), "spine_03", 1.2); m = PC.lamp_lens(True).moved(M, L); w.raw("lens", m, "lens", "spine_03", 2.); R_ = M @ rot((1, 0, 0), PC.NOD); w.sock["lamp"] = dict(at=(L + M @ (V3(0, 0, .006) + rot((1, 0, 0), PC.NOD) @ V3(0, .0270, 0))).tolist(), fwd=(R_ @ V3(0, 1, 0)).tolist(), up=(R_ @ V3(0, 0, 1)).tolist()); w.seat = (M, L)
    r = G.REF["strip"].rows
    for sx in (1, -1) if w.tape is None else (): m = PC.strip_shoulder(fl, sx, True, r); w.raw(f"strip_{'r' if sx > 0 else 'l'}", m, "strip", "strap", 3., strip_uv(m))
    if w.tape: w.raw("strip_ring", w.tape, "strip", "body", 3., strip_uv(w.tape))                  # his shoulders are under the scarf
    m = PC.leg_band(layers.layer("legs"), 1, .622, PC.SG, .0040, low=True, rows=G.REF["knee"].rows, step=.021); w.raw("strip_knee", m, "strip", "body", 3., strip_uv(m)); w.patch = w.f.at(patch[0], patch[1], .0022).tolist(), w.f.frame(*patch)[:, 1].tolist()


def back_strip(w): m = PC.bar_on(w.b, -.088, .088, 1.392, PC.SG, .0034); w.raw("strip_back", m, "strip", "spine_03", 3., strip_uv(m))


def head_bits(w, bald=True):
    hd = G.HEAD(); w.add("temples", HD.temples(hd), "body")


def seat_right(w): M, L = w.seat; k = V3(-1, 1, 1); u, y = M[:, 2] * k, M[:, 1] * k; return np.stack([np.cross(y, u), y, u], 1), L * k


def night_manager(w):
    common(w); back_strip(w); hd = G.HEAD(); fl = w.fl
    w.add("cap", HD.cap(hd), "head", 1.4); w.add("brim", HD.cap_brim(hd), "head", 1.4); w.add("button", HD.cap_button(hd), "head", .4); w.add("gaiter", HD.gaiter(hd), "body", 1.2); head_bits(w)
    for sx in (1, -1): m = HD.earcup(1); w.add("cup", m if sx > 0 else m.V * (-1, 1, 1), "head", 1.2, left=sx < 0); m = HD.yoke(1); w.add("yoke", m if sx > 0 else m.V * (-1, 1, 1), "head", .3, left=sx < 0)
    w.add("band", HD.headband(), "head", 1.3); w.add("boom", HD.boom(), "head"); M, L = seat_right(w); w.add("mic", IT.speaker_mic().moved(M, L + M @ V3(0, -.0165, -.008)), "spine_03"); q = L + M @ V3(-.004, -.008, -.040); f = fl.smooth(.012); p = [q, q + V3(.014, .004, -.030), *f.on(np.array([(.138, .112, 1.338), (.150, .085, 1.285), (.152, .070, 1.236)]), .0065, 20)]; w.add("coil", IT.coil(p), "body", .6)
    w.add("badge", PC.on_plate(w.f, IT.badge(), -.0335, 1.3745, .0008), "spine_03", .6); w.hang("radio", -98., 1.030, IT.radio, .04, .0065); w.hang("keys", 40., 1.036, IT.keys, .11, .0060, keep=.5)


def stocker(w):
    common(w, belt_off=.0062); back_strip(w); hd = G.HEAD(); fl = w.fl; bd = layers.layer("legs"); m = SC.load("hood")[0]; w.add("hood", m, "body", 1.3); w.add("cord", HD.cord(w.fl), "body", .5); w.add("cord", HD.cord(w.fl, x=HD.CORDS[1]).V * (-1, 1, 1), "body", .5, left=True); w.add("sneck", HD.sweater_neck(hd), "body", .5); w.add("support", PC.support(fl, True), "body", cover=True)
    for sx in (1, -1):
        m = IT.knee_pad(bd, 1); w.add("knee", m if sx > 0 else m.V * (-1, 1, 1), "piece", left=sx < 0)
        for z in (.560, .466): m = IT.knee_strap(bd, 1, z); w.add("kstrap", m if sx > 0 else m.V * (-1, 1, 1), "body", .5, left=sx < 0)
    w.hang("cutter", 44., 1.030, IT.cutter, .06, .0125); w.hang("tape", -64., 1.040, IT.tape, .10, .0110); w.hang("gun", 88., .985, IT.price_gun, .08, .0120, turn=-78.)
    for i, x in enumerate((-.052, -.037)): w.add("marker", PC.on_plate(w.f, IT.marker(), x, 1.388 - .004 * i, .0075), "spine_03", 0., name=f"marker_{i}")


def mechanic(w):
    common(w, (-.080, 0.)); back_strip(w); hb = G.HOODH(); fl = w.fl; hd = G.HEAD()
    w.add("helmet", HD.helmet(hb), "head", 1.4); w.add("gframe", HD.goggle_frame(), "head", 1.2); w.raw("visor", HD.goggle_lens(), "visor", "head", 1.2); w.add("gstrap", HD.goggle_strap(hb), "head"); w.add("chincup", HD.chincup(hb), "head", .5)
    for sx in (1, -1):
        for n, fn in (("rail", HD.helmet_rail), ("chin", HD.chinstrap)): m = fn(hb, 1); w.add(n, m if sx > 0 else m.V * (-1, 1, 1), "head", .5, left=sx < 0)
    w.add("shearling", HD.shearling(fl), "body", 1.3); f = fl.smooth(.02); p = f.on(V3(0, -.16, 1.062)[None], 0., 24)[0]; c = p + V3(0, -.0365, .004); M = rot((0, 1, 0), 3.); w.add("roll", IT.tool_roll().moved(M, c), "pelvis")
    for i, (y, z, L, t) in enumerate(((.010, .010, .092, -8), (-.012, .006, .104, 5), (.002, -.013, .084, 12))): w.add("spanner", IT.spanner(low=True).moved(M @ rot((1, 0, 0), t * 6.) @ rot((0, 1, 0), 90.), c + M @ V3(.128 + .006 * i, y, z)), "pelvis", .6, name=f"spanner_{i}")
    for i, x in enumerate((.066, .094)): w.add("spanner", PC.on_plate(w.f, IT.spanner(low=True), x, 1.292 + .016 * i, .0165, -5. + 9 * i), "spine_03", .6, name=f"spanner_f{i}")
    w.add("pouch", PC.on_plate(w.f, PC.pouch(low=True), .080, 1.190), "spine_03"); w.hang("wrench", 92., 1.020, IT.big_wrench, .12, .0075); w.hang("loop", 92., 1.000, IT.wrench_loop, .06, .0050, keep=.4); w.hang("rag", -142., .985, IT.rag, .06, .0040, "body", 1.2)


def trim(V, F, at, w=.0200, rows=48, thick=.0030, give=.0060, taut=5):
    """Glow tape sewn along a thick scarf, once around. at(azimuth) = height of its middle (0 = front, 90 degrees = his right). It lies flat on the wool and spans the folds in a soft curve; where one stands higher, the wool gives way. -> tape, points of the scarf"""
    import rays
    from scipy.ndimage import gaussian_filter1d
    n = 360; a = np.linspace(-np.pi, np.pi, n, endpoint=False); D = np.stack([np.sin(a), np.cos(a), 0 * a], 1); z = at(a); far = .45; q = np.linspace(-.014, .014, 9); V = np.array(V, float); soft = lambda x, s: gaussian_filter1d(x, s, mode="wrap")      # it is closed at the back
    def radii(V): R_ = rays.Rays(V, F); H = np.array([(lambda h: np.where(h[1] >= 0, far - h[0], np.nan))(R_.cast(D * far + np.stack([0 * a, 0 * a, z + o], 1), -D, far)) for o in q]); return np.where(np.isfinite(H), H, np.nanmax(H, 0))
    H = radii(V); k = soft(np.clip(np.linalg.lstsq(np.stack([np.ones(9), q], 1), H, rcond=None)[0][1], -1.1, 1.1), 9); top = lambda H: (H - k * q[:, None])[np.abs(q) < w / 2 + .002].max(0); h = top(H); r = h                       # k: how the cloth leans; h: the highest thread below the tape
    for _ in range(taut): r = np.maximum(soft(r, 5), h - give)
    r = soft(r, 5); wrap = lambda x: np.r_[x, x[0]]; ring = np.r_[a, np.pi]
    for _ in range(4):                                                                             # press the wool in, look whether some of it still comes through
        s, c = V[:, 0], V[:, 1]; b, m = np.arctan2(s, c), np.hypot(s, c); dz = V[:, 2] - np.interp(b, ring, wrap(z)); lim = np.interp(b, ring, wrap(r)) + np.interp(b, ring, wrap(k)) * dz - .0020 + np.maximum(np.abs(dz) - w / 2 - .006, 0) * 1.1; g = np.where((np.abs(dz) < .045) & (m > lim), lim / np.maximum(m, 1e-6), 1.); V[:, 0] *= g; V[:, 1] *= g
        out = np.maximum(top(radii(V)) - r, 0); r = r + soft(np.maximum(out, 0), 3) * 1.2
    p = D * r[:, None] + np.stack([0 * a, 0 * a, z], 1); p = np.concatenate([p, p[:1]]); T = unit(np.roll(p[:-1], -1, 0) - np.roll(p[:-1], 1, 0)); W = np.stack([0 * a, 0 * a, 1 + 0 * a], 1) + D * k[:, None]; W = unit(W - T * (W * T).sum(1, keepdims=True)); N = np.cross(T, W); N *= np.sign((N * D).sum(1))[:, None]; W, N = (np.concatenate([x, x[:1]]) for x in (W, N))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; to = np.linspace(0, s[-1], rows + 1); f = lambda x: np.stack([np.interp(to, s, x[:, i]) for i in range(3)], 1); p, W, N = f(p), unit(f(W)), unit(f(N)); e = [(-w / 2, -.0012), (-w / 2 + .0012, thick), (w / 2 - .0012, thick), (w / 2, -.0012)]; Q = np.array([p + W * u + N * d for u, d in e]).transpose(1, 0, 2)
    m = lattice(Q, uv=np.stack(np.meshgrid(np.array([0, .0012, w - .0012, w]), to * (round(s[-1] / .05) * .05 / s[-1])), -1)); nn = np.cross(m.V[m.F[:, 1]] - m.V[m.F[:, 0]], m.V[m.F[:, 2]] - m.V[m.F[:, 0]]); print(f"tape on the scarf: {s[-1]:.2f} m, up to {(r - h).max() * 1000:.0f} mm above and {(h - r).max() * 1000:.0f} mm in the wool"); return (m if (nn * np.repeat(N, 4, 0)[m.F[:, 0]]).sum() > 0 else m.flipped()), V


def camper(w):
    scarf = SC.load("scarf")[0]; w.tape, scarf.V = trim(scarf.V, scarf.F, lambda a: 1.5555 - .034 * np.cos(a) + .004 * np.sin(a) + .018 * np.cos(2 * a) + .007 * np.sin(2 * a)); w.add("scarf", scarf, "scarf", 1.3); common(w, (-.080, 0.), belt=False, cummer=False); hd = G.HEAD(); fl = w.fl
    for z in (1.168, 1.232): w.both("side", lambda sx, r: PC.side_strap(fl, sx, z, True, r, .0055), bone="wrap")
    w.add("pouch", PC.on_plate(w.f, PC.pouch(low=True), .080, 1.190), "spine_03"); w.add("mag", PC.on_plate(w.f, PC.magazine(True), .080, 1.252), "spine_03", .7)
    for n, fn, k in (("beanie", HD.beanie, 1.4), ("cuff", HD.beanie_cuff, 1.2), ("pompom", HD.pompom, 1.6)): w.add(n, fn(hd), "head", k)
    head_bits(w);  pk, fine = SC.load("pack"); w.add("pack", pk, "spine_03", 1.3); w.add("mat", IT.mat_roll().moved(rot((0, 1, 0), 1.5), (0, -.247, 1.4850)), "spine_03", 1.3); B = rot((0, 1, 0), 3.) @ rot((1, 0, 0), 4.); w.add("pocket", IT.bottle_pocket().moved(B, (.1530, -.262, 1.1700)), "spine_03"); w.add("bottle", IT.bottle().moved(B, V3(.1530, -.262, 1.1700) + B @ V3(0, 0, .0500)), "spine_03")
    u = unit(V3(.16, .10, 1.)); t = V3(-.30, -1., .06); t = unit(t - u * (u @ t)); c = V3(-.1755, -.258, 1.2000); w.add("mug", IT.mug().moved(np.stack([u, np.cross(t, u), t], 1), c), "spine_03"); h = c + u * .0600; w.add("hook", IT.carabiner().moved(rot((0, 1, 0), 24.), h + V3(.0070, .0005, .0215)), "spine_03", .4)
    for i in range(5): w.add("shell", PC.on_plate(w.f, IT.shell(), -.098 + .0205 * i, 1.3700, .0002), "spine_03", .5, name=f"shell_{i}")
    import rays
    ry = rays.Rays(*fine); n = 6; x = np.linspace(-.092, .092, 41); q = []
    for h in (-PC.SG / 2, 0., PC.SG / 2): O = np.stack([x, np.full(41, -.60), np.full(41, 1.3830 + h)], 1); d, I, _ = ry.cast(O, np.tile(V3(0, 1, 0), (41, 1)), .5); q.append(-.60 + d)
    y = np.min(q, 0); from_ = np.ones(7) / 7; y = np.convolve(np.pad(y, 3, "edge"), from_, "valid"); y = np.minimum(y, np.min(q, 0) + .002); X = np.linspace(-.092, .092, n + 1); Y = np.interp(X, x, y); lift = [(-PC.SG / 2, .0025), (-PC.SG / 2 + .001, -.0034), (PC.SG / 2 - .001, -.0034), (PC.SG / 2, .0025)]; P = np.array([np.stack([X, Y + t, np.full(n + 1, 1.3830 + h)], 1) for h, t in lift]).transpose(1, 0, 2); u = np.array([0, .0034, PC.SG + .0014, PC.SG + .0048]); m = lattice(P, uv=np.stack(np.meshgrid(u, X - X[0]), -1), out=(0, 5., 1.38)); m = m if np.cross(m.V[m.F[:, 1]] - m.V[m.F[:, 0]], m.V[m.F[:, 2]] - m.V[m.F[:, 0]]).sum(0)[1] < 0 else m.flipped(); w.raw("strip_back", m, "strip", "spine_03", 3., strip_uv(m))


def fit(only=None):
    z = np.load(f"{G.SRC}/gear_low.npz"); low = {k: z[k] for k in z.files}; low["mat"] = json.load(open(f"{G.SRC}/gear_low.json"))["mat"]; G.ref(); out, meta = {}, {}
    for k, fn in ((1, night_manager), (2, stocker), (3, mechanic), (4, camper)):
        w = Who(k, low); fn(w); M = []
        for i, p in enumerate(w.P):
            if n := {"pack": 170, "mug": 56, "tape": 56, "roll": 56, "bottle": 44}.get(p["name"]): p["far"] = [None, small(p["V"], p["F"], p["uv"], n)]      # what makes his outline from behind: left to itself it falls apart at the farthest level
            for a in ("V", "F", "uv"): out[f"{k}_{i}_{a}"] = p.pop(a).astype(np.int32 if a == "F" else np.float32)
            for l, m in enumerate(p.pop("far", []), 1):
                if m: out[f"{k}_{i}_far{l}_V"], out[f"{k}_{i}_far{l}_F"], out[f"{k}_{i}_far{l}_uv"] = m.V.astype(np.float32), m.F.astype(np.int32), m.UV.astype(np.float32)
            M.append(p)
        g = {}
        for n in ["jacket"] + ([LAYER[k]] if LAYER[k] != "jacket" else []):                         # clothes give way under straps and bags
            V, F, _ = layers.low(n); fixed = (V[:, 2] > 1.505) & (np.abs(V[:, 0]) < .098); V2 = press(V, F, w.cov, fixed=fixed); out[f"{k}_cloth_{n}"] = V2.astype(np.float32); g[n] = float(np.linalg.norm(V2 - V, axis=1).max())
        meta[k] = dict(parts=M, sockets=w.sock, patch=w.patch, pressed=g); print(f"player_{k}: {len(M)} parts, {sum(len(out[f'{k}_{i}_F']) for i in range(len(M)))} triangles of gear, pressed {g}", flush=True)
    import skin
    out["face_V"] = skin.face_points(G.HEAD())[0].astype(np.float32); np.savez(f"{G.SRC}/gear_fit.npz", **out); json.dump(meta, open(f"{G.SRC}/gear_fit.json", "w"))

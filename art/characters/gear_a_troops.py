"""Black Friday - Assault (plate carrier, helmet with a plain faceted steel face guard), Specialist (gas mask with twin round filters, hood, smoke cans) and Paratrooper (jump harness, bump helmet, goggles).
Pieces drawn by gear_a_kit.py (ga_soft, ga_hard), shapes from gear_shapes.py, clothes of the base person.   python3 art/characters/gear_fit.py assault --show turn flash
"""
from gear_shapes import *
from gear_a_looter import goggles, wear, fleece, collar, KNIT, RIP, LEA
import gear_a_street as GS

def soft(n, c, **kw): return mat("ga_soft_" + n, albedo="tex/ga_soft_a", normal="tex/ga_soft_n", orm="tex/ga_soft_orm", detail=RIP, detail_scale=30., tint=c, tint_from="alpha", rough=1., metal=1., sheen=.16, wet=.6, surface="cloth", two_sided=True, **kw)      # pouches have no back, one can see into them where they stand off
def hard(n, c, **kw): return mat("ga_hard_" + n, albedo="tex/ga_hard_a", normal="tex/ga_hard_n", orm="tex/ga_hard_orm", tint=c, tint_from="alpha", rough=1., metal=1., wet=.7, two_sided=True, **{"surface": "metal", **kw})
def hx(c): return "_" + "".join("%02x" % int(round(255 * min(1., x) ** (1 / 2.2))) for x in c)      # material names carry their color: two looks can never overwrite each other
def shirt(n, c): return mat("ga_shirt" + hx(c), "chr_shirt", tint=c, wet=.7)
def pants(n, c): return mat("ga_cargo" + hx(c), "chr_trousers", tint=c, wet=.6)
def knit(n, c): return mat("ga_balaclava" + hx(c), "chr_balaclava", tint=c)
def boots(n, c): return mat("ga_boots" + hx(c), "chr_boots", tint=c)
def gloves(n, c): return mat("ga_gloves" + hx(c), "chr_gloves", tint=c)
class Kitbag: S = H = None
def kit():
    Kitbag.S, Kitbag.H = Atlas("ga_soft"), Atlas("ga_hard"); return Kitbag.S, Kitbag.H
def sides(P): return (1, -1)


# ================================================================ carrier
def carrier(f, m, h, pouches, side_plate=True, back=True, neck=False, front_z=(1.095, 1.440), thick=.018):
    """Plate carrier: stiff front and back bag, wide belly band, padded shoulder straps. Returns the hull on which pouches stand."""
    S, H_ = kit(); W = trunk(("shirt",)); hw = .152; rows, cols = 9, 9; phi = np.linspace(-1, 1, 41) * np.pi; zs = np.linspace(front_z[0] - .02, front_z[1] + .02, 14); hull_ = around(W, phi, zs, off=.003, stiff=6); surf = hull(hull_); out = []
    def bag(piece, sg, z0, z1, top, tk):
        X = np.linspace(-1, 1, cols); Z = np.linspace(z0, z1, rows); P = np.zeros((rows, cols, 3)); wid = np.interp(np.linspace(0, 1, rows), (0, .72, 1), (hw, hw * .97, top))
        for j in range(rows):
            y = []
            for i in range(cols): x = X[i] * wid[j]; q, _, _ = surf.ray((x, sg * .5, np.clip(Z[j], zs[0] + .001, zs[-1] - .001)), (0, -sg, 0), .6); y.append(q[1] if q is not None else np.nan)
            y = np.array(y); bad = np.isnan(y); y[bad] = np.interp(X[bad], X[~bad], y[~bad]) if (~bad).any() else sg * .1; mid = y[cols // 2]; y = mid + (y - mid) * (.90 if sg > 0 else .86); P[j] = np.stack([X * wid[j], y, np.full(cols, Z[j])], 1)
        for _ in range(3): P[1:-1, :, 1] = .5 * P[1:-1, :, 1] + .25 * (P[:-2, :, 1] + P[2:, :, 1])
        gap = min(sg * (P[j, i, 1] - surf.ray((P[j, i, 0], sg * .5, np.clip(P[j, i, 2], zs[0] + .001, zs[-1] - .001)), (0, -sg, 0), .6)[0][1]) for j in range(rows) for i in range(cols) if surf.ray((P[j, i, 0], sg * .5, np.clip(P[j, i, 2], zs[0] + .001, zs[-1] - .001)), (0, -sg, 0), .6)[0] is not None); P[..., 1] += sg * (tk - max(gap, -.030) * .75); bulge = .004 * np.outer(1 - np.linspace(-1, 1, rows) ** 4, 1 - X ** 4); P[..., 1] += sg * bulge
        d = S.p[piece]; Xm = P[..., 0] * (.156 / hw) * (1 if sg > 0 else -1); Ym = (P[..., 2] - (z0 + z1) / 2) * (d["h"] - .030) / (z1 - z0); ob = S.grid(piece, P, Xm, Ym, m, thick=tk + .006, out=(0, 0, 1.27)); f.add(ob, "body"); return ob, P
    fr, PF = bag("front", 1, *front_z, .100, thick); out.append(fr)
    if back: bk, PB = bag("back", -1, front_z[0] - .005, front_z[1] + .022, .098, thick); out.append(bk)
    for sg in (1, -1):                                                                                # belly band
        a = np.linspace(np.radians(38), np.radians(142), 9) * sg; z = np.linspace(1.118, 1.272, 5); G = around(W, a, z, off=.009, stiff=6); G += (G - G.mean(1, keepdims=True)) * 0; x = arc_x(G); ob = S.grid("side", G, x * sg, z[:, None] - z.mean(), m, thick=.010, out=(0, 0, 1.2)); f.add(ob, "body"); out.append(ob)
        if side_plate: M = on(Surface(points(ob), [tuple(p.vertices) for p in ob.data.polygons]), (sg * .30, -.012, 1.197), out=(sg, 0, 0)); f.add(S.pillow("mag_low", .080, .092, .030, m, M, puff=.005), "piece", keep=.7)
        # shoulder strap: from the top of the front bag over the shoulder to the back
        x0 = sg * .078; top_f = V3(x0, PF[-1, :, 1].max() - .012, front_z[1] - .012); top_b = V3(x0 * 1.02, (PB[-1, :, 1].min() if back else -.12) + .014, front_z[1] + .012); path = [top_f, V3(sg * .092, .060, 1.505), V3(sg * .098, -.010, 1.545), V3(sg * .092, -.085, 1.505), top_b]; C = spline(path, 9); sh = body(("shirt", "hood"))
        for i in range(1, 8): q, n, d = W.near(C[i]); C[i] = q + n * .012 if np.dot(C[i] - q, n) < .012 or 1 < i < 7 else C[i]
        for _ in range(2): C[1:-1] = .5 * C[1:-1] + .25 * (C[:-2] + C[2:])
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; L -= L[-1] / 2; G = np.zeros((9, 5, 3))
        for i in range(9): nn = unit(np.cross(np.cross(T[i], (0, 0, 1)) if abs(T[i][2]) < .9 else (0, 0, 1), T[i])); nn = W.near(C[i])[1] if 0 < i < 8 else V3(0, 1 if i == 0 else -1, .3); w = unit(np.cross(T[i], nn)); nn = unit(np.cross(w, T[i])); wd = .029 + .006 * np.sin(np.pi * i / 8); G[i] = [C[i] + w * wd * u + nn * (.006 - .010 * u * u) for u in np.linspace(-1, 1, 5)]
        ob = S.grid("pad", G, np.linspace(-.036, .036, 5)[None], np.clip(L * .95, -.146, .146)[:, None], m, thick=.010, out=(sg * .09, -.01, 1.40)); f.add(ob, "body"); out.append(ob); M = at(C[1] + unit(V3(sg * .1, 1, .6)) * .012, (0, .85, .5)); f.add(H_.plate("buckle", Piece_rect(.046, .034, .006), .008, h, M), "piece", keep=.5)
    pouches(f, Surface(points(fr), [tuple(p.vertices) for p in fr.data.polygons]), Surface(points(bk), [tuple(p.vertices) for p in bk.data.polygons]) if back else None, m, h); return out


def Piece_rect(w, h, r=0., n=3):
    if not r: return np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
    a = np.linspace(0, np.pi / 2, n); return np.array([(sx * (w / 2 - r) + r * np.cos(q + o), sy * (h / 2 - r) + r * np.sin(q + o)) for sx, sy, o in ((1, -1, -np.pi / 2), (1, 1, 0), (-1, 1, np.pi / 2), (-1, -1, np.pi)) for q in a])


def hang(bs, x, y, out, drop=.03, z=1.012, lift=.0):
    """Place for something that hangs on the belt: upright, its middle `drop` below the belt's."""
    M = on(bs, (x, y, z), out=out, lift=lift); o = unit(V3(out[0], out[1], 0)); return at(M[:3, 3] - V3(0, 0, drop), o, (0, 0, 1))


def mags(f, surf, m, h, xs=(-.088, 0., .088), z=1.150, tall=True, sg=1):
    """Open pouches with a magazine in each, a rubber band over it."""
    S, H_ = kit()
    for i, x in enumerate(xs):
        M = on(surf, (x, sg * .3, z), out=(x * .8, sg, 0), lift=.001); f.add(S.pillow("mag" if tall else "mag_low", .082, .130 if tall else .092, .034, m, M, puff=.003, r=.009, sag=.004), "piece", keep=1.2); top = (.065 if tall else .046) + .012 + .004 * (i % 2); M2 = M.copy(); M2[:3, 3] = M[:3, 3] + M[:3, 1] * top + M[:3, 2] * .005; f.add(H_.pillow("mag", .062, .052, .023, h, M2, r=.004, puff=0., nx=1, ny=2, root=0.), "piece", keep=.7)


def radio(f, surf, m, h, at_, out=(0, 1, 0), antenna=.17, lean=.0):
    S, H_ = kit(); M = on(surf, at_, out=out); f.add(S.pillow("radio", .066, .110, .038, m, M, puff=.002, r=.008), "piece"); M2 = M.copy(); M2[:3, 3] = M[:3, 3] + M[:3, 1] * .052 + M[:3, 2] * .004; f.add(H_.pillow("radio", .054, .080, .030, h, M2, r=.004, puff=0., nx=1, ny=1, root=0.), "piece", keep=.7); top = M2[:3, 3] + M2[:3, 1] * .038 + M2[:3, 2] * .014; a = top + M2[:3, 0] * .015; up = unit(M2[:3, 1] + V3(lean, -.12, 0)); f.add(H_.tube("rubber", [a, a + up * antenna * .5, a + up * antenna + V3(lean * .1, -.012, 0)], .0042, h, n=5, step=.06), "piece", keep=.6)


def belt(f, m, h, z=1.012, gear=True, off=.006):
    """Equipment belt with a buckle; pouches and a holster plate hang on it."""
    S, H_ = kit(); s = f.surface(); a = np.linspace(0, 2 * np.pi, 33); G = around(s, a, np.linspace(z - .024, z + .024, 3), off=off, stiff=8); x = np.linspace(-.25, .25, 17); X = np.concatenate([x, x[1:]]) if len(a) == 33 else x; half = [G[:, :17], G[:, 16:]]; obs = [S.grid("belt", g, x[None], np.array([-.026, 0, .026])[:, None], m, thick=.006, out=(0, -.01, z)) for g in half]; [f.add(o, "body") for o in obs]; [f.tuck(i["ob"], obs, .004, reach=.03, only=lambda x, y, z_: abs(z_ - z) < .040 and abs(x) < .21) for i in f.items if i["ob"].name.startswith(("shirt", "trousers"))]; hs = Surface(points(obs[0]), [tuple(p.vertices) for p in obs[0].data.polygons]); hs2 = Surface(np.concatenate([points(o) for o in obs]), [tuple(i + k for i in p.vertices) for o, k in zip(obs, (0, len(obs[0].data.vertices))) for p in o.data.polygons]); f.add(H_.plate("buckle", Piece_rect(.056, .044, .006), .012, h, on(hs2, (0, .3, z), out=(0, 1, 0))), "piece", keep=.6); return hs2


_leg = {}
def leg(sg):
    if sg not in _leg: s = body(("trousers",)); _leg[sg] = Surface(s.V, [q for q in s.F if s.V[list(q)][:, 0].min() * sg > 0 if sg > 0] if sg > 0 else [q for q in s.F if s.V[list(q)][:, 0].max() < 0])
    return _leg[sg]


def hoop(f, S, m, sg, c, z, piece="web38", width=.036, tilt=0., gap=.004, keep=.4, n=13, off=.0015):
    """Band around a thigh or a calf, pulled tight."""
    a = np.linspace(-np.pi, np.pi, n + 1); w = width / 2; G = around(leg(sg), a, np.array([z - w, z, z + w]), c=c, off=off, stiff=9, reach=.16); G = np.concatenate([G[:1] - (G[:1] - V3(c[0], c[1], 0)) * (1, 1, 0) * .035, G[::2], G[2:] - (G[2:] - V3(c[0], c[1], 0)) * (1, 1, 0) * .035]); G[:, -1] = G[:, 0]; G[..., 2] += tilt * np.cos(a)[None]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[1], axis=0), axis=1))]; ob = S.grid(piece, G, l[None], np.array([-w, -w * .92, w * .92, w])[:, None], m, out=(c[0], c[1], z), closed=True); f.add(ob, "body", keep=keep); squeeze(next(i["ob"] for i in f.items if i["ob"].name.startswith("trousers")), G, c, w, tilt, gap); return ob


def squeeze(ob, G, c, w, tilt, gap):
    """The cloth under a tight band: pressed in below it, swelling gently above and under it, so that no fold comes through (G = the band, three heights by angle)."""
    P = points(ob); mid = G.mean(0) if len(G) < 3 else G[len(G) // 2]; b = np.arctan2(mid[:, 0] - c[0], mid[:, 1] - c[1]); r = np.min(np.linalg.norm(G[:, :, :2] - np.asarray(c)[:2], axis=2), axis=0); o = np.argsort(b); b, r = b[o], r[o]; a = np.arctan2(P[:, 0] - c[0], P[:, 1] - c[1]); z = mid[:, 2].mean() + tilt * 0
    R_ = np.interp(a, np.r_[b - 2 * np.pi, b, b + 2 * np.pi], np.r_[r, r, r]); zb = np.interp(a, np.r_[b - 2 * np.pi, b, b + 2 * np.pi], np.tile(mid[o, 2], 3)); q = np.linalg.norm(P[:, :2] - np.asarray(c)[:2], axis=1); dz = np.abs(P[:, 2] - zb); most = R_ - gap + np.clip(dz - w - .010, 0, 1) * .55; near = (dz < w + .050) & (np.sign(P[:, 0]) == np.sign(c[0])) & (q > most) & (q < R_ + .05); k = np.where(near, most / np.maximum(q, 1e-6), 1.)
    P[:, :2] = np.asarray(c)[:2] + (P[:, :2] - np.asarray(c)[:2]) * k[:, None]; set_points(ob, P); return ob


def cup(ob, M, across, along):
    """Bends a hard shape around the limb below it (radius across and along the limb)."""
    L = place(points(ob), np.linalg.inv(M)); L[:, 2] -= L[:, 0] ** 2 / (2 * across) + L[:, 1] ** 2 / (2 * along); set_points(ob, place(L, M)); bevel_normals(ob); return ob


def knees(f, m, h):
    """Knee cups: first the two bands of each leg, which press the trousers in, then the cup close on the cloth that is left between them."""
    S, H_ = kit(); [hoop(f, S, m, sg, (sg * .117, -.002), z_) for sg in (1, -1) for z_ in (.556, .446)]; s = body(("trousers",)); tr = next(i["ob"] for i in f.items if i["ob"].name.startswith("trousers")); s = Surface(points(tr), [tuple(p.vertices) for p in tr.data.polygons])
    for sg in (1, -1): M = on(s, (sg * .118, .30, .503), out=(sg * .12, 1, .02), lift=.0065); f.add(cup(H_.pillow("knee", .118, .148, .020, h, M, r=.016, puff=.010, nx=4, ny=7, taper=.10, surf=None, root=.012), M, .078, .30), "body", keep=1.1)      # bends with the cloth at its grooves; as one stiff piece it sinks into the knee of somebody who kneels


def ring_around(s, c, r, sg=1, n=13, a0=.32, a1=None, tilt=0.):
    """Points around a limb: from its front side once around to the other front side."""
    a = np.linspace(a0 * np.pi, (2 - a0) * np.pi, n); out = []
    for x in a:
        d = V3(np.sin(x), np.cos(x), 0); far = r * 1.6 if d[0] * sg >= -1e-6 else min(r * 1.6, (abs(c[0]) - .003) / -(d[0] * sg)); q, _, _ = s.ray(np.asarray(c, float) + d * far + V3(0, 0, tilt * np.cos(x)), -d, far); out.append(q if q is not None else np.asarray(c, float) + d * min(far, r * .7))            # never start inside the other leg
    return out


# ================================================================ heads
def helmet(f, h, piece="helmet", off=.021, brim=1.728, ear=1.672, nape=1.640, cut="high", lip=.004, wid=1.0, long=1.0):
    """Shell around the head: directions from its middle, distance = smoothed head + padding; the drawing is laid on from the crown outward."""
    S, H_ = kit(); W = body(("hood",)); c = V3(0, -.010, 1.690); na, nr = 28, 8; az = np.arange(na + 1) / na * 2 * np.pi; P = np.zeros((nr + 1, na + 1, 3)); X, Y = np.zeros((nr + 1, na + 1)), np.zeros((nr + 1, na + 1)); r0 = {}
    def edge(a):                                                                                       # height of the rim: front, over the ears, nape
        k = np.cos(a); side = np.sin(a) ** 2; front = np.clip(k, 0, 1); back = np.clip(-k, 0, 1); return brim * front ** .8 * (1 - 0) + (1 - front ** .8) * (ear * (1 - back ** 1.5) + nape * back ** 1.5) if cut != "high" else brim * front ** .6 + (1 - front ** .6) * (ear * (1 - back ** 2.) + nape * back ** 2.) + .030 * side * np.exp(-((a % (2 * np.pi) - np.pi / 2) / .5) ** 2 * 0) * 1.
    dist = lambda d: (lambda l: l if l is not None else .1)(W.ray(c + d * .3, -d, .3)[2])
    def rad(d): return .3 - dist(d)
    for i in range(na + 1):
        a = az[i]; z_end = edge(a); th1 = np.pi / 2 - np.arcsin(np.clip((z_end - c[2]) / .128, -.9, .9))
        for j in range(nr + 1): th = th1 * (j / nr) ** .92; P[j, i] = (np.sin(th) * np.sin(a), np.sin(th) * np.cos(a), np.cos(th))
    D = P.copy(); R_ = np.array([[rad(D[j, i]) for i in range(na)] for j in range(nr + 1)]); R_ = np.c_[R_, R_[:, :1]]; R0 = R_.copy()
    for _ in range(10): e = np.pad(R_[:, :-1], ((1, 1), (0, 0)), "edge"); m = R_[:, :-1]; q = .4 * m + .15 * (e[:-2] + e[2:]) + .15 * (np.roll(m, 1, 1) + np.roll(m, -1, 1)); q[0] = q[0].mean(); R_ = np.c_[q, q[:, :1]]
    R_ = np.maximum(R_, R0 - .004) + off; ell = R_ * np.sqrt((D[..., 0] * wid) ** 2 + (D[..., 1] * long) ** 2 + D[..., 2] ** 2) * 1.; P = c + D * ell[..., None]; lipm = np.linspace(0, 1, nr + 1) ** 8; flare = np.stack([np.sin(az), np.cos(az), 0 * az], 1); P += flare[None] * (lip * lipm)[:, None, None]
    L = np.concatenate([np.zeros((1, na + 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), axis=0)]); X = L * np.sin(az); Y = -L * np.cos(az); ob = H_.grid(piece, P, X, Y, h, thick=.009, out=c, closed=True); b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5); b.normal_update(); b.to_mesh(ob.data); b.free(); f.add(ob, "head", keep=1.5); return Surface(points(ob), [tuple(p.vertices) for p in ob.data.polygons]), P, edge


def chin(f, m, h, x=.086, z=1.690):
    """Chin strap of a helmet: two bands from the shell to a cup under the chin."""
    S, H_ = kit(); s = f.surface()
    for sg in (1, -1):
        for y in (.030, -.052): p0 = V3(sg * x, y, z); p1 = V3(sg * .030, .066, 1.572); pts = [p0 * (1 - t) + p1 * t for t in np.linspace(0, 1, 5)]; pts = [s.near(p)[0] for p in pts]; f.add(S.strap("web25", pts, m, surf=s, width=.017, lift=.001, thick=.0016, n=6), "head", keep=.3)


def face_guard(f, h, hs):
    """Flat steel plates welded to one guard in front of the face, a narrow slit for the eyes with dark ballistic glass behind it: folded sheet steel, not a face."""
    S, H_ = kit(); half = [(1.545, -.108, (.036, .118), (.058, .092), (.063, .056)), (1.600, -.036, (.052, .143), (.090, .100), (.098, .036)), (1.664, .040, (.060, .1445), (.101, .098), (.110, .010)), (1.704, .050, (.061, .142), (.103, .096), (.112, .008)), (1.742, .098, (.060, .132), (.103, .088), (.112, .006))]      # height, height on the drawing, corners of the front, cheek and side plates
    P = np.array([[(-c[0], c[1], z) for c in q[::-1]] + [(c[0], c[1], z) for c in q] for z, _, *q in half]); P[2, (1, 4), 2] += .008; P[3, (1, 4), 2] -= .008; X = np.broadcast_to((-.145, -.105, -.052, .052, .105, .145), (5, 6)); Y = np.broadcast_to(np.array([q[1] for q in half])[:, None], (5, 6)); idx = np.arange(30).reshape(5, 6); F = [(idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]) for j in range(4) for i in range(5) if j != 2 or i in (0, 4)]
    ob = outward(obj("guard", P.reshape(-1, 3), F, H_.uv("guard", X.reshape(-1), Y.reshape(-1)), h), (0, 0, 1.64)); d = ob.modifiers.new("t", "SOLIDIFY"); d.thickness = .0045; d.offset = -1; d.use_rim = True; d.use_even_offset = True; apply_modifiers(ob); bevel_normals(ob, 9.); f.add(ob, "head", keep=3.)
    o = P[4] * (.968, .975, 1) - (0, 0, .004); q = np.array([(lambda w: w if w is not None else p)(hs.ray(p, V3(0, -.012, p[2]) - p, .12)[0]) for p in o]); q += (V3(0, -.012, 1.738) - q) * .06; x = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]      # rubber seal between plate and helmet: nobody looks in from above
    b = outward(obj("brow", np.vstack([o, q]), [(i, i + 1, 7 + i, 6 + i) for i in range(5)], H_.uv("rubber", np.r_[x, x], np.r_[x * 0 - .012, x * 0 + .012]), h), (0, 0, 1.5)); bevel_normals(b, 9.); f.add(b, "head", keep=4.)
    for sg in (1, -1): f.add(H_.plate("plate", Piece_rect(.030, .074, .006), .006, h, at(V3(sg * .117, .004, 1.712), (sg, .15, .05))), "head", keep=.6); f.add(H_.lathe([("reel", h, [(.0145, 0), (.0145, .006), (.010, .008), (0, .008)], "disc")], at(V3(sg * .120, .000, 1.722), (sg, .15, .05), lift=.004), n=10), "head", keep=.5)
    G = np.array([[V3(x, y, z) for x, y in ((-.101, .050), (-.093, .088), (-.054, .132), (.054, .132), (.093, .088), (.101, .050))] for z in (1.650, 1.718)]); gl = mat("ga_guard_glass", tint=(.020, .024, .028), rough=.14, metal=0., clearcoat=.6, tint_from="off", surface="glass", two_sided=True); ob = outward(obj("guard_glass", G.reshape(-1, 3), [(i, i + 1, 7 + i, 6 + i) for i in range(5)], np.stack(np.meshgrid(np.linspace(0, 1, 6), (0, .3)), -1).reshape(-1, 2), gl), (0, 0, 1.68)); bevel_normals(ob, 9.); f.add(ob, "head", keep=4.)


def gas_mask(f, h, m, glass=(.009, .010, .009)):
    """Full face mask: rubber body over the whole face, two round lenses, a round filter on each cheek, speaking valve in front, straps to the back of the head."""
    S, H_ = kit(); W = body(("hood",)); na, nr = 15, 9; a = np.linspace(-1, 1, na) * np.radians(98); z = np.linspace(1.556, 1.748, nr); q = np.abs(a / a[-1]); zz = 1.556 + .030 * q ** 2 + np.linspace(0, 1, nr)[:, None] * (.198 - .062 * q ** 1.6 - .030 * q ** 2); c = V3(0, -.012, 0); R_ = np.zeros((nr, na))      # its edge: high on the forehead, lower at the temples, rising along the jaw
    for j in range(nr):
        for i in range(na): d = V3(np.sin(a[i]), np.cos(a[i]), 0); q, _, l = W.ray(c + V3(0, 0, zz[j, i]) + d * .3, -d, .3); R_[j, i] = .3 - l if q is not None else .085
    R0 = R_.copy()
    for _ in range(9): e = np.pad(R_, 1, "edge"); R_ = np.maximum(.4 * R_ + .15 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]), R0)
    A, Z = np.meshgrid(a, z)[0], zz; nose = .016 * np.exp(-(A / .42) ** 2 - ((Z - 1.625) / .034) ** 2); R_ = R_ + .0085 + nose; edge = np.minimum(np.minimum(np.arange(nr)[:, None], nr - 1 - np.arange(nr)[:, None]), np.minimum(np.arange(na), na - 1 - np.arange(na))[None]); R_ -= np.where(edge == 0, .0065, 0); P = np.stack([np.sin(A) * R_, c[1] + np.cos(A) * R_, Z], -1); f.add(H_.grid("mask", P, A * .098, (Z - z.mean()) * 1.15 + .0, h, thick=.006, out=(0, -.01, 1.65)), "head", keep=1.3); ms = Surface(P.reshape(-1, 3), [(j * na + i, j * na + i + 1, (j + 1) * na + i + 1, (j + 1) * na + i) for j in range(nr - 1) for i in range(na - 1)])
    for sg in (1, -1): f.add(S.strap("web25", [W.near(V3(sg * x, y, z_))[0] for x, y, z_ in ((.030, .092, 1.744), (.034, .076, 1.775), (.036, .045, 1.800), (.034, .0, 1.812))], m, surf=W, width=.017, lift=.002, thick=.002, n=6), "head", keep=.3)
    gl = mat("ga_mask_glass" + hx(glass), tint=glass, rough=.05, metal=0., clearcoat=.5, tint_from="off", surface="glass"); eye = lambda sg: V3(sg * .0365, .3, 1.682)
    for sg in (1, -1):
        M = on(ms, eye(sg), out=(sg * .34, 1, .06), lift=-.004); f.add(H_.lathe([("rubber", h, [(.0350, -.004), (.0345, .008), (.0310, .0135), (.0278, .0130), (.0270, .0095)], "side")], M, n=16), "head", keep=1.1); t = np.linspace(0, 2 * np.pi, 17); Pg = np.array([place(np.stack([r * np.cos(t), r * np.sin(t), np.full(17, k)], 1), M) for r, k in ((.0272, .0098), (.0150, .0136), (.0001, .0150))]); f.add(outward(obj("mask_glass", Pg.reshape(-1, 3), [(j * 17 + i, j * 17 + i + 1, (j + 1) * 17 + i + 1, (j + 1) * 17 + i) for j in range(2) for i in range(16)], np.zeros((51, 2)), gl), (0, -.05, 1.68)), "head", keep=1.4)
        q = V3(sg * .060, .30, 1.606); M = on(ms, q, out=(sg * .80, 1, -.18), lift=-.004); f.add(H_.lathe([("metal", h, [(.026, 0), (.026, .012)], "side"), ("filter_side", h, [(.0440, .010), (.0492, .013), (.0500, .018), (.0500, .048), (.0480, .0525)], "side"), ("filter", h, [(.0480, .0525), (.0360, .0510), (0, .0505)], "disc")], M, n=20), "head", keep=1.3)
    M = on(ms, (0, .3, 1.600), out=(0, 1, -.22), lift=-.003); f.add(H_.lathe([("rubber", h, [(.0310, 0), (.0300, .016), (.0265, .0195)], "side"), ("valve", h, [(.0265, .0195), (0, .0205)], "disc")], M, n=14), "head", keep=.8)
    return ms


# ================================================================ Assault
def assault(shirt_, pants_, vest, steel, knit_=(.045, .046, .05), boot=(.075, .062, .050), glove=(.055, .056, .058), extra="util", number="a", knee=True, back="pack"):
    def build(f):
        n = f.name; m = soft(n, vest); h = hard(n, steel); S, H_ = kit(); f.base(light=True, face=None, eye=None, shirt=shirt(n, shirt_), trousers=pants(n, pants_), hood=knit("dark", knit_), boot=boots("assault", boot), sole=boots("assault", boot), glove=gloves("assault", glove)); sh = next(i["ob"] for i in f.items if i["ob"].name.startswith("shirt"))
        def pouches(f, front, bk, m, h):
            mags(f, front, m, h, z=1.158); radio(f, front, m, h, (.118 if extra != "util" else -.118, .3, 1.335), out=(.25 if extra != "util" else -.25, 1, 0)); M = on(front, (.045 if extra == "util" else -.045, .3, 1.330), out=(0, 1, 0)); f.add(S.pillow("flat", .150, .086, .020, m, M, puff=.004, nx=4, ny=3), "piece")
            if back == "pack": M = on(bk, (0, -.4, 1.245), out=(0, -1, 0)); f.add(S.pillow("satchel", .190, .230, .075, m, M, puff=.016, r=.020, nx=4, ny=4, taper=.08), "piece", keep=1.2)
            else: [f.add(S.pillow("util", .125, .150, .050, m, on(bk, (sg * .070, -.4, 1.190), out=(0, -1, 0)), puff=.006), "piece") for sg in (1, -1)]; f.add(S.pillow("roll", .190, .090, .055, m, on(bk, (0, -.4, 1.345), out=(0, -1, 0)), puff=.012, r=.022), "piece")
        parts = carrier(f, m, h, pouches); f.tuck(sh, parts, .013, reach=.05, only=lambda x, y, z: abs(x) < .20 and 1.02 < z < 1.49)
        bs = belt(f, m, h); f.add(S.pillow("util", .115, .135, .050, m, hang(bs, -.30, -.03, (-1, -.1, 0), .045), puff=.007), "piece"); f.add(S.pillow("mag_low", .078, .092, .034, m, hang(bs, -.125, .3, (-.8, 1, 0), .022), puff=.004), "piece", keep=.8); holster(f, m, h, bs)
        if knee: knees(f, m, h)
        hs, P, e = helmet(f, h); face_guard(f, h, hs); ear_cups(f, h); f.add(H_.plate("shroud", Piece_rect(.044, .044, .008), .009, h, on(hs, (0, .3, 1.768), out=(0, 1, .45), lift=-.001)), "head", keep=.6); [f.add(H_.plate("rail", np.array([(x, y) for y, r in ((-.013, 1), (.013, -1)) for x in np.linspace(-.056, .056, 7)[::r]]), .008, h, on(hs, (sg * .3, -.012, 1.722), out=(sg, 0, .12), turn=sg * .05), surf=hs), "head", keep=.5) for sg in (1, -1)]
        q = Surface(points(parts[0]), [tuple(p.vertices) for p in parts[0].data.polygons]).ray((0, .5, 1.408), (0, -1, 0), .6)[0]; f.patch("liq", q + V3(0, .004, 0), .078); f.led((-.135, .02, 1.515)); f.hide("shirt", "hood", "face", "eye", reach=.08, ring=1); f.hide("trousers", reach=.04, ring=2); f.ao()
    return build


def holster(f, m, h, bs, sg=1):
    """Pistol holster on the thigh: plate, pistol grip as a block, two straps."""
    S, H_ = kit(); s = f.surface(); M = on(s, (sg * .30, .010, .850), out=(sg, .12, 0), lift=.004); f.add(H_.plate("plate", np.array([(-.036, -.085), (.030, -.085), (.040, .050), (.046, .085), (-.046, .085), (-.040, .040)]), .030, h, M, bevel=.005), "piece"); M2 = M.copy(); M2[:3, 3] += M[:3, 1] * .100 + M[:3, 2] * .006; f.add(H_.pillow("mag", .034, .070, .022, h, M2, r=.005, puff=0., nx=1, ny=1, root=0.), "piece", keep=.7); [hoop(f, S, m, sg, (sg * .098, -.006), z_, tilt=0., n=15) for z_ in (.835, .775)]; top = M[:3, 3] + M[:3, 1] * .080 + M[:3, 2] * .004; f.add(S.strap("web50", [top, bs.near(top + V3(0, 0, .09))[0] + V3(sg * .004, 0, 0)], m, up=(sg, .1, 0), width=.046, n=3), "body", keep=.5)


def ear_cups(f, h):
    S, H_ = kit(); s = f.surface()
    for sg in (1, -1): M = on(body(("hood",)), (sg * .3, -.014, 1.672), out=(sg, 0, 0), lift=-.002); f.add(H_.pillow("ear", .064, .080, .034, h, M, r=.012, puff=.003, nx=2, ny=3, taper=.12), "head", keep=.7)


# ================================================================ Specialist
def open_hood(P, a0=38., a1=63., a2=125.):
    """A hood worn over a full mask: its edges lie back behind the filters, the cloth in front of the ears is pushed together."""
    P = np.array(P, float); c = np.array((0, -.012)); d = P[:, :2] - c; r = np.linalg.norm(d, axis=1); a = np.degrees(np.arctan2(d[:, 0], d[:, 1])); k = np.clip((1.775 - P[:, 2]) / .060, 0, 1) * np.clip((P[:, 2] - 1.47) / .05, 0, 1); k = k * k * (3 - 2 * k); b = np.abs(a); n = np.where(b < a2, np.where(b < a0, a1 * b / a0, a1 + (b - a0) * (a2 - a1) / (a2 - a0)), b); b = b + (n - b) * k; a = np.radians(np.sign(a) * b); r = r * (1 + .05 * k); P[:, 0], P[:, 1] = c[0] + np.sin(a) * r, c[1] + np.cos(a) * r; return P


def snug(P, W, loose=.50):
    """The hood of a protective suit lies close around head and mask; its front edge is drawn forward over the forehead."""
    P = open_hood(P); o = P.copy()
    for i, p in enumerate(P): q, n, d = W.near(p); k = np.clip((p[2] - 1.545) / .040, 0, 1); o[i] = q + (p - q) * (1 - (1 - loose) * k)
    k = np.clip((o[:, 1] + .020) / .080, 0, 1) * np.clip((o[:, 2] - 1.700) / .060, 0, 1); o[:, 1] += .024 * k; o[:, 2] -= .010 * k; return o


def specialist(suit, hood_, rig, steel, can, boot=(.050, .046, .042), glove=(.040, .041, .043), glass=(.009, .010, .009)):
    def build(f):
        n = f.name; m = soft(n, rig); h = hard(n, steel); hc = hard(n + "_can", can); S, H_ = kit(); hm = mat("ga_hood_" + n, albedo="tex/ga_street_a", normal="tex/ga_street_n", orm="tex/ga_street_orm", detail=LEA, detail_scale=52., tint=hood_, tint_from="alpha", rough=.80, metal=1., sheen=.05, clearcoat=0., wet=.75, surface="cloth", two_sided=True)
        f.base(light=True, face=None, eye=None, shirt=shirt(n, suit), trousers=pants(n, suit), hood=knit("dark", (.022, .023, .026)), boot=boots("rubber", boot), sole=boots("rubber", boot), glove=gloves("rubber", glove)); sh = next(i["ob"] for i in f.items if i["ob"].name.startswith("shirt")); base_hood = next(i["ob"] for i in f.items if i["ob"].name.startswith("hood")); ms = gas_mask(f, h, m, glass); n0 = [i["ob"] for i in f.items if i["ob"].name.startswith(("mask", "round"))]; hu = f.thin(wear(f, "hood_up", hm, move=lambda P: snug(P, body(("hood",)))), .80); f.clear(hu, n0, .006, only=lambda x, y, z: y < .075 or z > 1.70); collar(hu, sh, 1.566, .006); f.tuck(base_hood, hu, .004, only=lambda x, y, z: y < .055 or z > 1.735); f.lining(hu, off=.008)
        # chest rig: one wide panel, four smoke cans in loops, H of straps
        W = trunk(("shirt",)); a = np.linspace(-1, 1, 11) * np.radians(74); z = np.linspace(1.165, 1.325, 5); G = around(W, a, z, off=.012, stiff=12); x = arc_x(G); ob = S.grid("rig", G, x * (.192 / x[-1]), (z - z.mean())[:, None], m, thick=.012, out=(0, 0, 1.24)); f.add(ob, "body"); rs = Surface(points(ob), [tuple(p.vertices) for p in ob.data.polygons]); f.tuck(sh, ob, .006, reach=.05, only=lambda x, y, z: abs(x) < .20 and 1.02 < z < 1.45)
        for i, x_ in enumerate((-.108, -.037, .037, .108)):
            M = on(rs, (x_, .4, 1.245), out=(x_ * 2.6, 1, 0), lift=.0265); top = .052 + .006 * (i % 2); up = M @ np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]]); f.add(H_.lathe([("can", hc, [(.0285, -.058), (.0300, -.055), (.0300, top + .004), (.0285, top + .008)], "side"), ("can_top", hc, [(.0285, top + .008), (.0002, top + .0095)], "disc")], up, n=12), "piece", keep=1.); f.add(H_.lathe([("metal", hc, [(.0115, top + .008), (.0110, top + .021)], "side"), ("can_top", hc, [(.0110, top + .021), (.0002, top + .0222)], "disc")], up, n=8, name="fuse"), "piece", keep=.4); f.add(S.lathe([("can_loop", m, [(.0325, -.042), (.0327, .032)], "side")], up, n=12, name="loop"), "piece", keep=.9); lv = M @ np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]]); lv[:3, 3] += M[:3, 1] * .040 + M[:3, 2] * .0325; f.add(H_.plate("lever", Piece_rect(.012, .075), .002, hc, lv, bevel=.0006), "piece", keep=.3)
        a = np.linspace(np.radians(66), np.radians(294), 21); G = around(W, a, np.array([1.226, 1.245, 1.264]), off=.004, stiff=8); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[1], axis=0), axis=1))]; ob = S.grid("web38", G, l[None], np.array([-.018, 0, .018])[:, None], m, thick=.003, out=(0, -.008, 1.245)); f.add(ob, "body", keep=.6); f.tuck(sh, ob, .006, reach=.03, only=lambda x, y, z: abs(x) < .20); s = f.surface()
        for sg in (1, -1):
            f.add(S.strap("web50", [V3(sg * .078, .118, 1.322), V3(sg * .088, .085, 1.44), V3(sg * .098, .0, 1.540), V3(sg * .085, -.105, 1.46), V3(sg * .060, -.140, 1.33), V3(sg * .040, -.142, 1.25)], m, surf=W, width=.046, lift=.004, n=16), "body"); f.add(H_.plate("buckle", Piece_rect(.052, .038, .006), .008, h, on(s, (sg * .083, .3, 1.385), out=(0, 1, .25), turn=np.pi / 2)), "piece", keep=.5)
        # hose from the mask to the box on the hip
        q = ms.ray((0, .4, 1.578), (0, -1, 0), .6)[0]; nq = unit(V3(0, 1, -.75)); f.add(H_.lathe([("rubber", h, [(.0225, -.006), (.0225, .012), (.0190, .015)], "side")], at(q, nq), n=12), "head", keep=.8); bs = belt(f, m, h); M = hang(bs, -.30, .03, (-1, .22, 0), .020); f.add(H_.pillow("box", .110, .090, .070, h, M, r=.010, puff=.003), "piece"); end = M[:3, 3] + M[:3, 1] * .043 + M[:3, 2] * .040; f.add(S.tube("hose", [q + nq * .006, q + nq * .034, q + V3(-.012, .052, -.075), V3(-.055, .182, 1.420), V3(-.112, .176, 1.320), V3(-.170, .135, 1.190), end + V3(0, .012, .060), end], .0155, m, n=8, step=.0150, wave=.10), "body", keep=.9); f.add(S.pillow("satchel", .165, .175, .080, m, hang(bs, .30, -.02, (1, -.05, 0), .075), puff=.012, r=.016), "piece"); knees(f, m, h)
        f.patch("liq", (.050, .3, 1.432), .070, out=(.05, 1, .15)); f.led((-.145, .03, 1.505)); f.hide("shirt", "hood", "face", "eye", reach=.08, ring=1); f.hide("trousers", reach=.04, ring=2); f.ao()
    return build


# ================================================================ Paratrooper
def paratrooper(suit, strap, steel, glass=(.10, .11, .12), knit_=(.10, .105, .115), boot=(.085, .068, .050), glove=(.12, .10, .075), chute=None, mirror_=False):
    def build(f):
        n = f.name; m = soft(n, strap); mc = soft(n + "_pack", chute or strap); h = hard(n, steel); S, H_ = kit(); f.base(light=True, face=None, eye=None, shirt=shirt(n, suit), trousers=pants(n, suit), hood=knit(n, knit_), boot=boots("para", boot), sole=boots("para", boot), glove=gloves("para", glove)); W = trunk(); sh = next(i["ob"] for i in f.items if i["ob"].name.startswith("shirt"))
        for sg in (1, -1):
            # main lift web: hip, chest, over the shoulder, crossing on the back; leg loop
            f.add(S.strap("web50", [V3(sg * .128, .080, 1.030), V3(sg * .122, .115, 1.12), V3(sg * .108, .135, 1.25), V3(sg * .098, .125, 1.38), V3(sg * .095, .075, 1.475), V3(sg * .098, -.005, 1.540), V3(sg * .085, -.095, 1.470), V3(sg * .050, -.140, 1.36), V3(-sg * .02, -.150, 1.24), V3(-sg * .085, -.128, 1.10), V3(-sg * .120, -.105, 1.02)], m, surf=W, width=.047, lift=.0050, n=30, thick=.004), "body", keep=1.1)
            c = V3(sg * .095, -.004, .865); f.add(S.strap("web50", [V3(sg * .130, .085, 1.020), V3(sg * .070, .102, .930), V3(sg * .030, .060, .858), V3(sg * .030, -.045, .845), V3(sg * .085, -.115, .875), V3(sg * .150, -.085, .935), V3(sg * .165, -.010, .980), V3(sg * .152, .045, .998)], m, surf=W, width=.046, lift=.004, n=18, thick=.004), "body", keep=.9)
            s = f.surface(); M = on(s, (sg * .150, .25, 1.015), out=(sg * .7, 1, 0)); f.add(S.pillow("hip", .100, .150, .020, m, M, puff=.006, r=.018, nx=2, ny=3), "piece", keep=.7)
            for z_, k in ((1.395, "ring"), (1.105, "ring")): M = on(s, (sg * .106, .3, z_), out=(sg * .25, 1, 0), lift=.003); ring(f, H_, h, M, .028, .0036)
            f.add(H_.plate("buckle", Piece_rect(.058, .044, .006), .010, h, on(s, (sg * .113, .3, 1.215), out=(sg * .2, 1, 0), turn=np.pi / 2)), "piece", keep=.6)
        s = f.surface(); f.add(S.strap("web50", [V3(-.112, .20, 1.325), V3(-.05, .22, 1.318), V3(.05, .22, 1.318), V3(.112, .20, 1.325)], m, surf=s, width=.046, lift=.004, n=6, thick=.004), "body"); f.add(H_.plate("buckle", Piece_rect(.060, .048, .006), .014, h, on(f.surface(), (0, .3, 1.319), out=(0, 1, 0))), "piece", keep=.8); f.add(S.strap("web38", [V3(-.118, .20, 1.120), V3(0, .20, 1.110), V3(.118, .20, 1.120)], m, surf=s, width=.036, lift=.004, n=5), "body", keep=.6)
        # container on the back, reserve handle, gear line with a hook
        M = on(s, (0, -.4, 1.300), out=(0, -1, 0), lift=-.004); f.add(S.pillow("chute", .270, .360, .098, mc, M, puff=.022, r=.030, nx=5, ny=6, taper=.10, root=.03), "piece", keep=1.3); M = on(f.surface(), (-.106, .3, 1.300), out=(-.2, 1, 0), lift=.002); f.add(H_.lathe([("metal", hard(n + "_grip", (.42, .10, .035)), [(.0085, -.030), (.0100, -.026), (.0100, .026), (.0085, .030)], "side")], M @ np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, .012], [0, 0, 0, 1.]]), n=8), "piece", keep=.6)
        bs = belt(f, m, h); hook(f, H_, h, hang(bs, .085, .3, (.3, 1, 0), .062, lift=.004)); f.add(S.pillow("util", .118, .135, .048, m, hang(bs, -.30, -.03, (-1, -.1, 0), .045), puff=.007), "piece"); [f.add(S.pillow("mag", .080, .128, .036, m, hang(bs, x, .3, (x * 4.5, 1, 0), .042), puff=.004), "piece") for x in (-.145, -.060)]; coil(f, S, h, hang(bs, .30, -.01, (1, 0, 0), .050, lift=.012)); knees(f, m, h)
        hs, P, e = helmet(f, h, "bump", off=.015, ear=1.664, nape=1.648, lip=.002); chin(f, m, h); goggles(f, glass=glass, frame=(.050, .052, .056), band=(.075, .078, .085), name=n, mirror_=mirror_, n=19, rows=5); f.add(H_.plate("ear", Piece_rect(.052, .038, .006), .018, h, on(hs, (0, -.3, 1.735), out=(0, -1, .2))), "head", keep=.6)
        f.patch("liq", (.0, .3, 1.430), .078, out=(0, 1, .10)); f.led((-.110, .0, 1.80), "head"); f.hide("shirt", "hood", "face", "eye", reach=.08, ring=1); f.hide("trousers", reach=.04, ring=2); f.ao()
    return build


def ring(f, H_, h, M, r=.026, t=.0036):
    a = np.linspace(0, 2 * np.pi, 15); P = place(np.stack([r * np.cos(a), r * .92 * np.sin(a), np.full(15, t)], 1), M); f.add(torus(H_, h, P, t, 4), "piece", keep=.5)


def torus(H_, h, C, t, n=5):
    k = len(C); T = np.roll(C[:-1], -1, 0) - np.roll(C[:-1], 1, 0); T = np.concatenate([T, T[:1]]); T /= np.linalg.norm(T, axis=1, keepdims=True); c = C[:-1].mean(0); V, U = [], []; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    for i in range(k):
        o = unit(C[i] - c); o = unit(o - T[i] * np.dot(o, T[i])); b = np.cross(T[i], o)
        for j in range(n + 1): w = j / n * 2 * np.pi; V.append(C[i] + (o * np.cos(w) + b * np.sin(w)) * t); U.append((l[i], (j / n - .5) * .016))
    F = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(k - 1) for j in range(n)]; ob = obj("ring", V, F, H_.uv("metal", *np.array(U).T), h); q = ob.data.polygons[0]
    if np.dot(np.array(q.normal), np.array(q.center) - C[0]) < 0: ob.data.flip_normals()
    return ob


def hook(f, H_, h, M):
    """Snap hook on a short sling."""
    p = [(.0, .042), (.016, .036), (.020, .010), (.018, -.030), (.006, -.048), (-.012, -.044), (-.018, -.026), (-.016, .010), (-.014, .034), (0, .042)]; C = place(np.c_[spline(np.array(p), 13), np.full(13, .006)], M); f.add(torus(H_, h, C, .0042, 4), "piece", keep=.5)


def coil(f, S, h, M):
    """Rope, coiled and tied to the belt."""
    r = np.random.RandomState(5)
    for k in range(4): a = np.linspace(0, 2 * np.pi, 21) + .16 * k; w, h_ = .038 + .008 * r.rand(), .082 + .012 * r.rand(); P = np.stack([w * np.cos(a), h_ * np.sin(a) - .05, .010 * (k % 2) + .012 * k * .7 + .004 * np.sin(3 * a + k)], 1); P[-1] = P[0]; f.add(S.tube("cord", place(P, M), .0058, soft_rope(), n=3, step=.024), "piece", keep=.5)
    f.add(torus(Kitbag.H, h, place(np.stack([.016 * np.cos(np.linspace(0, 2 * np.pi, 11)), .034 + .022 * np.sin(np.linspace(0, 2 * np.pi, 11)), np.full(11, .022)], 1), M), .0034), "piece", keep=.4)


def soft_rope(): return soft("rope", (.46, .40, .30))


T = [[1, 1, 1], [.94, 1.0, 1.08], [1.14, 1.06, .94], [1.22, 1.22, 1.18]]                                                            # no tint darkens: at 15 m in the beam everybody has to stand out by 12 steps
LOOKS = {
    "assault_a": dict(type="assault", build=assault((.160, .166, .122), (.172, .155, .110), (.120, .110, .077), (.205, .210, .190)), scale=[.98, 1.03], tints=T),
    "assault_b": dict(type="assault", build=assault((.146, .151, .160), (.152, .155, .162), (.098, .101, .107), (.200, .205, .212), extra="right", back="pouches", knee=True), scale=[.97, 1.03], tints=T),
    "assault_c": dict(type="assault", build=assault((.240, .198, .138), (.125, .122, .106), (.175, .140, .091), (.240, .210, .160), boot=(.17, .125, .080), back="pouches", knee=False), scale=[.98, 1.02], tints=T[:3]),
    "specialist_a": dict(type="specialist", build=specialist((.142, .158, .132), (.100, .113, .093), (.165, .127, .073), (.190, .195, .180), (.420, .425, .400)), scale=[.98, 1.02], tints=T),
    "specialist_b": dict(type="specialist", build=specialist((.215, .180, .112), (.172, .143, .084), (.085, .087, .087), (.160, .165, .170), (.340, .120, .050), glass=(.20, .098, .016)), scale=[.97, 1.02], tints=T[:3]),
    "paratrooper_a": dict(type="paratrooper", build=paratrooper((.110, .118, .130), (.205, .164, .102), (.260, .268, .272), glass=(.018, .022, .028), chute=(.105, .112, .120), knit_=(.055, .058, .065)), scale=[.97, 1.02], tints=T),
    "paratrooper_b": dict(type="paratrooper", build=paratrooper((.128, .129, .108), (.175, .140, .089), (.165, .157, .130), glass=(.62, .34, .10), chute=(.160, .150, .110), mirror_=True), scale=[.97, 1.02], tints=T[:3]),
}

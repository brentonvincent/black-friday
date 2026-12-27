"""Black Friday - the Looters (waves 1 to 5, the first enemies anybody meets): people from the sale line in what they had on, faces covered with whatever was at hand.
Garments come from gear_a_cloth.py / gear_a_parts.py through gear_a_street.py (textures ga_street, ga_layers); here people get dressed.
    python3 art/characters/gear_fit.py looter --show turn flash
"""
from gear_shapes import *
import gear_a_street as GS

KNIT, TWILL, RIP, LEA = "tex/chr_knit_n", "tex/ga_twill_n", "tex/chr_ripstop_n", "tex/chr_leather_n"
def cloth(name, tint, sheet="street", detail=KNIT, scale=63., **kw): return mat("ga_" + name, albedo=f"tex/ga_{sheet}_a", normal=f"tex/ga_{sheet}_n", orm=f"tex/ga_{sheet}_orm", detail=detail, detail_scale=scale, tint=tint, rough=1., metal=1., **{"sheen": .3, "surface": "cloth", "wet": .8, "tint_from": "off", **kw})
OWN = dict(tint_from="alpha")      # only hoodies and puffers take the color of the single person (tints below), everything else keeps its own
def fleece(n, c): return cloth("hoodie_" + n, c, sheen=.40, two_sided=True, **OWN)      # one can look into the neck
def denim(n, c): return cloth("jeans_" + n, c, detail=TWILL, scale=84.6, sheen=.12, two_sided=True)
def nylon(n, c): return cloth("puffer_" + n, c, "layers", RIP, 66., sheen=.10, normal_scale=1., two_sided=True, **OWN)
def print_(n, c): return cloth("bandana_" + n, c, "layers", RIP, 60., sheen=.2, two_sided=True)
def wool(n, c): return cloth("beanie_" + n, c, "layers", KNIT, 38., sheen=.45)
def shoe(n, c): return cloth("sneaker_" + n, c, "layers", LEA, 31.6, sheen=0.)
def neoprene(n, c): return cloth("halfmask_" + n, c, "layers", KNIT, 60., sheen=.15)
def paper(): return cloth("bag", (1., 1., 1.), "layers", LEA, 20., sheen=0., mode="mask", cutoff=.5, two_sided=True, surface="cardboard")


# ---------------------------------------------------------------- putting on
def rainy(P, N, low=1.30, seed=0):
    """Where rain has soaked the cloth: shoulders, hood, upper back and the top of the sleeves, fading in blotches."""
    r = np.random.RandomState(seed); k = r.normal(size=(5, 3)) * 26; ph = r.uniform(0, 6.28, 5); n = np.sin(P @ k.T + ph).mean(1); up = np.clip((N[:, 2] + .15) / .6, 0, 1); return np.clip(up * np.clip((P[:, 2] - low + .05 * n) / .10, 0, 1) * (1.05 + .5 * n), 0, 1)


def wear(f, part, m, only=None, weights="body", wet=True, dirt=None, keep=1., move=None):
    """One finished garment. only(centres) keeps some of its triangles."""
    V, F, uv = GS.part(part); out = []
    for left in ((0, 1) if part in ("boot", "sole") else (0,)):
        F2, u2 = F, uv
        if only is not None: k = only(V[F].mean(1), island(uv)); F2, u2 = F[k], uv[k]
        P = V if move is None else move(V); ob = GS.build().make(part + ("_l" if left else ""), P, F2, u2, m, bool(left)); b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS"); b.normal_update(); b.to_mesh(ob.data); b.free(); P = points(ob); N = np.empty(len(P) * 3, np.float32); ob.data.vertices.foreach_get("normal", N)
        z = P[:, 2]; d = np.zeros(len(P)) if dirt is None else dirt(P); d = d + {"jeans": .20 * np.clip((.30 - z) / .20, 0, 1), "boot": .12 + .22 * np.clip((.09 - z) / .08, 0, 1), "sole": .15 + .25 * np.clip((.04 - z) / .04, 0, 1)}.get(part, 0); vertex_colors(ob, dirt=np.clip(d, 0, 1), wet=rainy(P, N.reshape(-1, 3).astype(float), seed=len(P)) if wet else 0.); f.add(ob, weights, keep=keep, sleeves=part in ("hoodie", "puffer")); out.append(ob)
    return out[0] if len(out) == 1 else out


def island(uv):
    """Number of the piece of cloth for every triangle (triangles that share points of the unwrapped pattern)."""
    k = np.round(uv.reshape(-1, 2) * 40960).astype(np.int64); _, i = np.unique(k[:, 0] * 1000003 + k[:, 1], return_inverse=True); i = i.reshape(-1, 3); lab = np.arange(i.max() + 1)
    while True:
        m = lab[i].min(1); new = lab.copy(); [np.minimum.at(new, i[:, c], m) for c in range(3)]; new = new[new]
        if (new == lab).all(): return np.unique(lab[i[:, 0]], return_inverse=True)[1]
        lab = new


def cords(f, color=(.52, .50, .46), length=(.185, .160), x=.036, z=1.452, seed=1):
    """The two strings of the hood, a knot at the end; they follow the chest."""
    s = f.surface(); m = mat("ga_cord_" + ("dark" if color[0] < .2 else "light"), tint=color, tint_from="off", rough=.92, metal=0., detail=KNIT, detail_scale=1., sheen=.3, surface="cloth"); r = np.random.RandomState(seed); obs = []
    for sg, L in zip((1, -1), length):
        P = []
        for i in range(8):
            t = i / 7; q = np.array((sg * (x + .010 * t + .006 * np.sin(t * 4 + r.uniform(0, 3))), .30, z - L * t)); h, n, _ = s.ray(q, (0, -1, 0), .5); P.append((h if h is not None else q) + np.array((0, .0045, 0)))
        P[0] = P[0] - np.array((0, .006, -.004)); C = spline(P, 9); V, U, F = [], [], []; R_ = np.r_[np.full(8, .0029), .0029]
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); C = np.concatenate([C, [C[-1] + T[-1] * .004, C[-1] + T[-1] * .010, C[-1] + T[-1] * .013]]); T = np.concatenate([T, np.repeat(T[-1:], 3, 0)]); R_ = np.r_[np.full(9, .0029), .0058, .0052, .0008]
        for i in range(len(C)):
            a = np.cross(T[i], (0, 1, 0)); a /= np.linalg.norm(a); b = np.cross(T[i], a)
            for j in range(6): w = j / 5 * 2 * np.pi; V.append(C[i] + (a * np.cos(w) + b * np.sin(w)) * R_[i]); U.append((i * .7, j / 5 * .6))
        F = [(i * 6 + j, i * 6 + j + 1, (i + 1) * 6 + j + 1, (i + 1) * 6 + j) for i in range(len(C) - 1) for j in range(5)]; ob = obj("cord", V, F, np.array(U), m); outward(ob); f.add(ob, "body", keep=.4); obs.append(ob)
    return obs


def goggles(f, glass=(.95, .34, .07), frame=(.045, .046, .05), band=(.10, .10, .105), over=None, mirror_=True, name="ski", strap=True, tilt=0., drop=0., n=25, rows=7):
    """Big ski goggles: curved lens, frame, foam to the face, elastic band around everything on the head. drop > 0 pushes them up on the forehead (metres)."""
    W = f.surface(); c = V3(0, -.012, 0); z0 = 1.6865 + drop; ph = np.linspace(-1, 1, n) * np.radians(66); up = lambda t: .0335 - .0050 * np.abs(t) ** 2.4 - .024 * np.clip((np.abs(t) - .86) / .14, 0, 1) ** 2; dn = lambda t: -.0335 + .0170 * np.exp(-(t / .17) ** 2) + .0040 * np.abs(t) ** 2 + .026 * np.clip((np.abs(t) - .84) / .16, 0, 1) ** 2; t = np.linspace(-1, 1, n)
    base = np.array([(lambda h: (np.linalg.norm((h - c)[:2]) if h is not None else .09))(W.ray(V3(np.sin(a) * .3, -.012 + np.cos(a) * .3, z0), V3(-np.sin(a), -np.cos(a), 0), .3)[0]) for a in ph]); face = lambda a, z: W.ray(V3(np.sin(a) * .3, -.012 + np.cos(a) * .3, z), V3(-np.sin(a), -np.cos(a), 0), .3)[0]
    R_ = np.maximum(.1335 - .010 * t ** 2 - .006 * t ** 4, base + .010); dirv = np.stack([np.sin(ph), np.cos(ph), 0 * ph], 1); P = lambda r, z: np.stack([c[0] + dirv[:, 0] * r, c[1] + dirv[:, 1] * r, np.broadcast_to(z, len(ph))], 1); bulge = lambda z: -.10 * (z / .034) ** 2 * .035
    G = np.array([P(R_ + bulge(up(t) * k + dn(t) * (1 - k)), z0 + up(t) * k + dn(t) * (1 - k)) for k in np.linspace(0, 1, rows)]); gl = mat(f"ga_goggles_{name}_glass", tint=glass, rough=.07, metal=1. if mirror_ else 0., clearcoat=1., tint_from="off", surface="glass"); X = np.broadcast_to(t * .08, (rows, n)); Y = np.broadcast_to(np.linspace(-.03, .03, rows)[:, None], (rows, n))
    def grid(name, G, m, out=c + V3(0, 0, z0), uv=60.):
        j, i = G.shape[:2]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[0], axis=0), axis=1))]); K = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, i // 2], axis=0), axis=1))]); ob = obj(name, G.reshape(-1, 3), [(b * i + a, b * i + a + 1, (b + 1) * i + a + 1, (b + 1) * i + a) for b in range(j - 1) for a in range(i - 1)], np.stack(np.meshgrid(L * uv, K * uv), -1).reshape(-1, 2), m); outward(ob, out); return ob
    f.add(grid("goggle_glass", G, gl), "head", keep=1.3); pl = mat(f"ga_goggles_{name}_frame", tint=frame, tint_from="off", rough=.42, metal=0., detail=LEA, detail_scale=.6, surface="plastic"); fo = mat("ga_goggles_foam", tint=(.022, .022, .024), tint_from="off", rough=.97, metal=0., surface="cloth")
    # frame: once around the lens, profile of five rings: lens edge, ridge, outside, back
    e = [(k, i) for k, i in [(1, i) for i in range(n)]] + [(0, i) for i in range(n - 1, -1, -1)]; ring = []
    for w, dr, back in ((-.0015, -.0008, 0), (.0008, .0040, 0), (.0062, .0034, 0), (.0085, -.0040, 0), (.0086, 0, .55), (.0060, 0, 1.)):
        row = []
        for k, i in e:
            s_ = 1 if k else -1; z = z0 + (up(t[i]) if k else dn(t[i])); side = np.clip((np.abs(t[i]) - .80) / .20, 0, 1); zz = z + s_ * w * (1 - .6 * side); a = ph[i] + np.sign(t[i]) * side * w / .125; r = R_[i] + bulge(z - z0) + dr; d = V3(np.sin(a), np.cos(a), 0); p = c * (1, 1, 0) + V3(0, 0, zz) + d * r
            if back: h = face(a, zz); q = (h if h is not None else p - d * .03) - d * .001; q0 = c * (1, 1, 0) + V3(0, 0, zz) + d * (R_[i] - .004); p = q0 * (1 - back) + q * back if np.dot(q0 - q, d) > 0 else q0 - d * .002 * back
            row.append(p)
        ring.append(row + row[:1])
    G2 = np.array(ring); f.add(grid("goggle_frame", G2[:4], pl, out=c + V3(0, .09, z0)), "head"); o = grid("goggle_foam", G2[3:], fo); f.add(o, "head", keep=.5)
    if strap:
        a = np.linspace(np.radians(70), np.radians(290), n); S2 = f.surface(); pts, nn = [], []
        for x in a:
            z = z0 - .004 - .010 * np.sin((x - a[0]) / (a[-1] - a[0]) * np.pi); row = []
            for q in np.linspace(-.019, .019, 4): d = V3(np.sin(x), np.cos(x), 0); h, _, _ = S2.ray(c + V3(0, 0, z + q) + d * .35, -d, .4); row.append((h if h is not None else c + V3(0, 0, z + q) + d * .1) - c * (1, 1, 0))
            r = max(np.hypot(*p[:2]) for p in row); pts.append([c * (1, 1, 0) + V3(np.sin(x) * (r + .0035), np.cos(x) * (r + .0035), z + q) for q in np.linspace(-.019, .019, 4)])
        G3 = np.array(pts).transpose(1, 0, 2); G3 = np.concatenate([G3[:1] - (G3[:1] - c) * (1, 1, 0) * .035, G3, G3[-1:] - (G3[-1:] - c) * (1, 1, 0) * .035]); sm = G3.copy(); sm[:, 1:-1] = .5 * G3[:, 1:-1] + .25 * (G3[:, :-2] + G3[:, 2:]); G3 = sm; f.add(grid("goggle_band", G3, mat(f"ga_goggles_{name}_band", tint=band, tint_from="off", rough=.9, metal=0., detail=RIP, detail_scale=.5, sheen=.2, surface="cloth"), uv=20.), "head", keep=.6)


# ---------------------------------------------------------------- people
def dress(hoodie=None, hood=None, jeans=None, puffer=None, vest=None, beanie=None, bandana=None, bag=False, half=None, shoes=None, gogg=None, knit=None, gloves=None, trousers=None, boots=None, string=(.50, .48, .44), patch=(.075, .2, 1.36), patch_up=(0, 0, 1), patch_out=None, led=(-.155, .01, 1.50), sole=None):
    def build(f):
        own = lambda name, like, c=None, **kw: mat("ga_street_" + name, like, tint_from="off", **({"tint": c} if c else {}), **kw); k = {"glove": own("gloves" + ("_" + gloves[0] if gloves else ""), "chr_gloves", gloves and gloves[1])}
        if knit: k["hood"] = own("balaclava_" + knit[0], "chr_balaclava", knit[1])
        if trousers: k["trousers"] = own("cargo_" + trousers[0], "chr_trousers", trousers[1], wet=.6)
        elif jeans: k["trousers"] = None
        if gogg is not None: k["face"] = k["eye"] = None                                              # the lens does not let anybody look in
        if boots: k["boot"] = k["sole"] = own("boots_" + boots[0], "chr_boots", boots[1])
        else: k["boot"] = k["sole"] = None
        f.base(light=("glove", "trousers", "boot"), shirt=None, **k); top = []; base_hood = next(i["ob"] for i in f.items if i["ob"].name.startswith("hood"))
        if not trousers: wear(f, "jeans", denim(*jeans), wet=False)
        if not boots: wear(f, "boot", shoe(*shoes), wet=False); wear(f, "sole", shoe(*(sole or shoes)), wet=False, keep=.7)
        legs = next(i["ob"] for i in f.items if i["ob"].name.startswith(("jeans", "trousers"))); h = None
        if hoodie: h = wear(f, "hoodie", fleece(*hoodie)); top.append(h)
        if puffer: top.append(wear(f, "puffer", nylon(*puffer)))
        if vest:
            v = wear(f, "puffer", nylon(*vest), only=lambda c, i: ~np.isin(i, [j for j in np.unique(i) if np.abs(c[i == j][:, 0]).mean() > .24])); f.tuck(h, v, .020, only=trunk_points(h)); t_ = trunk_points(h); cut(h, lambda c, i: t_[i].all() and ((abs(c[0]) < .125 and c[2] < 1.46) or c[2] < 1.16)); armholes(f, v); top.append(v)      # of the hoodie only what the armholes show is left
        for o in top: low = points(o)[np.abs(points(o)[:, 0]) < .2][:, 2].min(); f.tuck(legs, o, .022, only=lambda x, y, z: z > low + .035); f.tuck(legs, o, .010, only=lambda x, y, z: z > low + .008)
        if gogg is not None and gogg.get("under"): n0 = len(f.items); goggles(f, **{k_: x for k_, x in gogg.items() if k_ != "under"}, strap=False); spec = [i["ob"] for i in f.items[n0:]]
        if hood == "up":
            hu = wear(f, "hood_up", fleece(*hoodie))
            if gogg is not None and gogg.get("under"): f.clear(hu, spec, .005)
            if vest: f.tuck(hu, v, .012, only=lambda x, y, z: z < 1.60); collar(hu, v)
            f.tuck(base_hood, hu, .003, only=lambda x, y, z: y < .055 or z > 1.735); f.lining(hu)
        if hood == "down": wear(f, "hood_down", fleece(*hoodie))
        if hoodie and string and not vest: cords(f, string)
        if half: wear(f, "halfmask", neoprene(*half), weights="head", wet=False, keep=1.3)
        if bandana: b = wear(f, "bandana", print_(*bandana)); f.tuck(base_hood, b, .003); knot(f, b) if hood != "up" else None
        if beanie: b = wear(f, "beanie", wool(*beanie), weights="head", keep=1.2); f.tuck(base_hood, b, .003, only=lambda x, y, z: z > 1.66)
        if gogg is not None and not gogg.get("under"): goggles(f, **gogg)
        if bag: wear(f, "bag", paper(), weights="head", wet=False, keep=1.5)
        f.patch("liq", patch, .085, up=patch_up, out=patch_out); f.led(led); f.hide("hood", "face", "eye", "jeans", "trousers", "boot", "glove", "hoodie", "hood_up", reach=.08, ring=1); f.ao()
    return build


def trunk_points(ob):
    """True for the points of the front and back panels, False for the sleeves."""
    uv = np.empty(len(ob.data.loops) * 2, np.float32); ob.data.uv_layers.active.data.foreach_get("uv", uv); i = island(uv.reshape(-1, 6)); F = np.empty(len(ob.data.loops), np.int32); ob.data.loops.foreach_get("vertex_index", F); F = F.reshape(-1, 3); c = np.abs(points(ob)[F].mean(1)[:, 0]); out = np.zeros(len(ob.data.vertices), bool)
    for j in np.unique(i):
        if c[i == j].mean() < .24: out[F[i == j].reshape(-1)] = True
    return out


def collar(hood, coat, top=1.560, room=.008):
    """A hood that comes out of a standing collar: below its rim it is narrower than the collar, above it widens again."""
    P, C = points(hood), points(coat); C = C[C[:, 2] > min(top, C[:, 2].max()) - .030]; c = (C.min(0) + C.max(0))[:2] / 2; a = np.arctan2(*(C[:, :2] - c).T); r = np.linalg.norm(C[:, :2] - c, axis=1); k = np.linspace(-np.pi, np.pi, 25); inner = np.array([r[(q := np.abs((a - x + np.pi) % (2 * np.pi) - np.pi)) <= max(.22, np.sort(q)[2])].min() for x in k])
    d = P[:, :2] - c; q = np.linalg.norm(d, axis=1); most = np.interp(np.arctan2(*d.T), k, inner) - room + np.clip((P[:, 2] - top) / .055, 0, 1) ** 1.5 * .07; s = np.where((q > most) & (P[:, 2] < top + .055), most / np.maximum(q, 1e-6), 1.); P[:, :2] = c + d * s[:, None]; set_points(hood, P); return hood


def cut(ob, away):
    """Removes the faces for which away(middle, point numbers) is true."""
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[p for p in bm.faces if away(p.calc_center_median(), np.array([v.index for v in p.verts]))], context="FACES"); bm.to_mesh(ob.data); bm.free(); ob.data.update(); return ob


def knot(f, b):
    """The knot of the bandana at the back of the head and its two ends; cloth from the middle of the printed square."""
    V, F, uv = GS.part("bandana"); c = V[F].mean(1); k = np.argmin(np.linalg.norm(c - (0, .11, 1.50), axis=1)); T3, T2 = V[F[k]], uv[k]; e = T2[1:] - T2[0]; s = np.sqrt(abs(e[0, 0] * e[1, 1] - e[0, 1] * e[1, 0]) / np.linalg.norm(np.cross(T3[1] - T3[0], T3[2] - T3[0]))); u0 = T2.mean(0); m = b.data.materials[0].name; h, n, _ = f.surface().ray((0, -.4, 1.634), (0, 1, 0), .4)
    if h is None: return
    for x, dx, L, w0, tw in ((0, 0, 0, 0, 0), (1, .030, .105, .034, .5), (-1, .022, .088, .030, -.7)):
        if not x: a = np.linspace(0, 2 * np.pi, 9); G = np.array([[h + V3(np.cos(q) * .017 * r_, -.004 - z_, np.sin(q) * .013 * r_) for q in a] for r_, z_ in ((1.1, -.004), (1., .006), (.62, .013), (.05, .015))]); X, Y = np.meshgrid(np.linspace(-.02, .02, 9), np.linspace(-.012, .012, 4))
        else: t = np.linspace(0, 1, 6); G = np.array([[h + V3(x * (.006 + dx * q ** .8) + v * w0 * (.25 + .9 * np.sin(np.pi * min(q, .62) / 1.24)) * np.cos(tw * q) * (1 - .75 * max(0, q - .8) / .2), -.008 - .010 * np.sin(q * 5) - v * w0 * np.sin(tw * q) * .5, -.004 - L * q) for v in (-.5, 0, .5)] for q in t]); X, Y = np.meshgrid((-w0 / 2, 0, w0 / 2), t * L - L / 2)
        r_, c_ = G.shape[:2]; F_ = [(j * c_ + i, j * c_ + i + 1, (j + 1) * c_ + i + 1, (j + 1) * c_ + i) for j in range(r_ - 1) for i in range(c_ - 1)]; ob = obj("knot", G.reshape(-1, 3), F_, u0 + np.stack([X, Y], -1).reshape(-1, 2) * s, m); outward(ob, h + V3(0, .05, 0))
        if x: d = ob.modifiers.new("t", "SOLIDIFY"); d.thickness = .0014; d.offset = 0
        f.add(ob, "head", keep=.4)


def armholes(f, v, deep=.016):
    """The edge of a sleeveless jacket: the open rims are turned in."""
    bm = bmesh.new(); bm.from_mesh(v.data); bm.normal_update(); uvl = bm.loops.layers.uv.active; E = [e for e in bm.edges if len(e.link_faces) == 1 and all(abs(p.co.x) > .13 and 1.18 < p.co.z < 1.56 for p in e.verts)]; new = {}
    cen = {s: Vector(np.mean([np.array(p.co) for e in E for p in e.verts if p.co.x * s > 0], 0)) for s in (1, -1)}
    for e in E:
        for p in e.verts:
            if p not in new: c = cen[1 if p.co.x > 0 else -1]; d = c - p.co; d.x = 0; new[p] = bm.verts.new(p.co + d.normalized() * deep * .55 - p.normal * deep * .8)
    for e in E:
        a, b = e.verts; fc = e.link_faces[0]; la = {l.vert: l[uvl].uv.copy() for l in fc.loops}; mid = sum(la.values(), Vector((0, 0))) / len(la)
        try: q = bm.faces.new((a, b, new[b], new[a]))
        except ValueError: continue
        q.smooth = True; q.material_index = fc.material_index
        for l in q.loops: src = a if l.vert in (a, new[a]) else b; l[uvl].uv = la[src] + (mid - la[src]) * (.25 if l.vert in (new[a], new[b]) else 0)
        q.normal_update()
        if q.normal.dot(fc.normal) < -.3 or (q.calc_center_median() - cen[1 if a.co.x > 0 else -1]).dot(q.normal) > 0: q.normal_flip()
    bm.to_mesh(v.data); bm.free(); P = points(v); W = f.car.at(P); v.vertex_groups.clear(); BW.set_groups(v, BW.four(shoulders(P, W)))


BLUE, LIGHT, BLACK, GREY = ("blue", (.205, .290, .470)), ("light", (.46, .54, .66)), ("black", (.105, .108, .118)), ("grey", (.23, .235, .245)); WHITE, SOOT, SAND = ("white", (.80, .79, .76)), ("soot", (.10, .10, .105)), ("sand", (.52, .44, .33)); DARK, STONE = ("dark", (.050, .051, .055)), ("stone", (.17, .165, .155)); CREAM, OFF, SIDE = ("cream", (.95, .88, .75)), ("off", (.88, .87, .83)), (.100, .2, 1.36)
def dyes(own, *others):
    """The color of the garment as it is, and what turns it into the other colors (linear)."""
    return [[1, 1, 1]] + [[round(a / b, 3) for a, b in zip(o, own)] for o in others]


# the same cut in other colors: eight looks in four or five each. Twins in one wave would spoil the first impression. No orange or rust: the patch has to stand out
# Nothing darker than .10 on average: in the dim store a black hoodie is only a hole
NAVY, TAN, GREEN, COAL, OLIVE, ROYAL, TEAL, ASH, PLUM, SAGE, STEEL, SKY = (.082, .112, .190), (.330, .235, .118), (.108, .195, .132), (.142, .145, .155), (.220, .230, .086), (.076, .158, .320), (.064, .158, .166), (.270, .270, .280), (.180, .086, .195), (.185, .216, .152), (.120, .182, .256), (.215, .310, .400)
LOOKS = {
    "looter_a": dict(type="looter", build=dress(hoodie=("heather", (.34, .345, .36)), hood="up", jeans=BLUE, bandana=("rust", (.72, .195, .100)), shoes=WHITE, sole=CREAM, knit=DARK, patch=SIDE), scale=[.96, 1.03], tints=dyes((.34, .345, .36), NAVY, TAN, GREEN, COAL)),
    "looter_b": dict(type="looter", build=dress(puffer=("mustard", (.62, .335, .070)), beanie=("char", (.135, .138, .150)), gogg=dict(), trousers=("olive", (.145, .140, .100)), boots=("brown", (.115, .080, .054)), knit=DARK, patch=(.250, .02, 1.40), patch_out=(1, .35, .5)), scale=[.97, 1.03], tints=dyes((.62, .335, .070), OLIVE, ROYAL, COAL)),
    "looter_c": dict(type="looter", build=dress(hoodie=("wine", (.250, .046, .058)), hood="down", jeans=BLACK, bag=True, shoes=SAND, sole=OFF, knit=DARK, string=(.10, .10, .105), patch=SIDE), scale=[.97, 1.02], tints=dyes((.250, .046, .058), TEAL, ASH, PLUM)),
    "looter_d": dict(type="looter", build=dress(hoodie=("petrol", (.085, .150, .210)), hood="down", jeans=LIGHT, beanie=("rust", (.40, .125, .050)), half=("black", (.060, .062, .068)), shoes=SOOT, sole=OFF, knit=STONE, patch=SIDE), scale=[.95, 1.02], tints=dyes((.085, .150, .210), SAGE, ASH, COAL, TAN)),
    "looter_e": dict(type="looter", build=dress(hoodie=("cream", (.62, .57, .47)), hood="up", vest=("slate", (.110, .135, .165)), jeans=GREY, shoes=WHITE, sole=OFF, knit=DARK, half=("black", (.060, .062, .068)), patch=(-.075, .2, 1.37), led=(.150, .02, 1.50)), scale=[.97, 1.03], tints=[[1, 1, 1], [.55, .62, .80], [.80, .66, .50], [.56, .68, .55]]),
    "looter_f": dict(type="looter", build=dress(puffer=("teal", (.072, .188, .196)), jeans=BLUE, bandana=("navy", (.150, .210, .380)), beanie=("oat", (.55, .49, .39)), shoes=SOOT, sole=CREAM, knit=DARK, patch=(-.250, .02, 1.40), patch_out=(-1, .35, .5), led=(.150, .02, 1.50)), scale=[.97, 1.03], tints=dyes((.072, .188, .196), PLUM, TAN, STEEL)),
    "looter_g": dict(type="looter", build=dress(hoodie=("moss", (.185, .200, .105)), hood="up", jeans=GREY, gogg=dict(glass=(.35, .42, .50), name="smoke", band=(.40, .12, .05), under=True), shoes=("moss", (.20, .22, .13)), sole=OFF, knit=("black", (.040, .041, .044)), string=(.10, .10, .105), patch=SIDE), scale=[.96, 1.02], tints=dyes((.185, .200, .105), (.265, .062, .074), ASH, (.225, .152, .090), NAVY)),
    "looter_h": dict(type="looter", build=dress(puffer=("graphite", (.150, .155, .165)), bag=True, trousers=("khaki", (.270, .225, .155)), boots=("brown", (.115, .080, .054)), knit=DARK, patch=(.250, .02, 1.40), patch_out=(1, .35, .5)), scale=[.97, 1.02], tints=dyes((.150, .155, .165), (.370, .255, .075), GREEN, SKY)),
}

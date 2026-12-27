"""Black Friday - the four players: Night Manager, Stocker, Mechanic, Camper. Built with python3 art/characters/gear_fit.py player
Clothes and gear come ready made (points on the person + where they lie on the texture) from gear_p_kit/: garments.py -> sheet gp_cloth, gear.py + gear_who.py -> sheet gp_gear.
This file puts them on in Blender, gives them materials and adds glow strips, lamp and patch."""
from gear_common import *
from mathutils.kdtree import KDTree
KIT = os.path.join(HERE, "gear_p_kit"); KSRC = os.path.join(KIT, "src")
CLOTH = dict(albedo="tex/gp_cloth_a", normal="tex/gp_cloth_n", orm="tex/gp_cloth_orm", detail="tex/gp_duck_n", detail_scale=48.2, tint=(1, 1, 1), tint_from="alpha", rough=1., metal=1., sheen=.18, two_sided=True, surface="cloth")      # two_sided: one can look into cuffs, hems and collars
GEAR = dict(albedo="tex/gp_gear_a", normal="tex/gp_gear_n", orm="tex/gp_gear_orm", tint=(1, 1, 1), tint_from="alpha", rough=1., metal=1., two_sided=True)      # and behind the plates, under the helmet, into the goggles
ACCENT = {1: (.93, .60, .06), 2: (.13, .46, .91), 3: (.24, .71, .17), 4: (.78, .26, .55)}
CARRIER = {1: (.085, .088, .092), 2: (.120, .140, .170), 3: (.190, .142, .083), 4: (.150, .155, .095)}      # tint of the neutral carrier fabric
SKIN = {1: (.96, .93, .90), 2: (1., 1., 1.), 3: (.86, .80, .76), 4: (1.04, 1.02, 1.0)}
GLOW = 1.2
NEAR = 20900                                                                                       # triangles of the nearest level at most (gear_check.py allows the players 21000)
_fit = None


def material(kind, k):
    """Names and values of the materials on the gear sheet."""
    if kind == "carrier": return mat(f"gp_carrier_{k}", **{**GEAR, "tint": CARRIER[k], "detail": "tex/gp_duck_n", "detail_scale": 45., "sheen": .15, "surface": "cloth"})
    if kind == "fab": return mat("gp_gear_cloth", **GEAR, detail="tex/gp_duck_n", detail_scale=45., sheen=.18, surface="cloth")
    if kind == "knit": return mat("gp_gear_knit", **GEAR, detail="tex/chr_knit_n", detail_scale=28., sheen=.35, surface="cloth")
    if kind == "wool": return mat("gp_gear_wool", **GEAR, sheen=.40, surface="cloth")
    if kind == "scarf": return mat("gp_gear_scarf", **GEAR, sheen=.40, surface="cloth")
    if kind == "skin": return mat(f"gp_skin_{k}", **{**GEAR, "tint": SKIN[k], "tint_from": "off", "surface": "flesh"})
    if kind == "strip": c = ACCENT[k]; return mat(f"gp_player_{k}_strip", albedo="tex/gp_strip_a", normal="tex/gp_strip_n", emissive="tex/gp_strip_e", tint=[x * .55 + .05 for x in c], rough=.42, metal=0., emissive_color=c, emissive_scale=GLOW, two_sided=True, tint_from="off", surface="plastic")
    if kind == "far_strip": c = ACCENT[k]; return mat(f"gp_player_{k}_far_strip", albedo="tex/gp_strip_a", emissive="tex/gp_strip_e", tint=[x * .55 + .05 for x in c], rough=.5, metal=0., emissive_color=c, emissive_scale=GLOW * 1.35, two_sided=True, tint_from="off", surface="plastic")
    if kind == "lens": return mat("gp_lamp_lens", tint=(.72, .72, .68), rough=.10, metal=0., emissive_color=(1., .93, .80), emissive_scale=20., clearcoat=1., tint_from="off", surface="glass")
    if kind == "visor": return mat("gp_goggles_visor", tint=(.270, .118, .030), rough=.07, metal=1., clearcoat=1., tint_from="off", surface="glass")
    return mat("gp_gear", **GEAR, surface="plastic")


_fields = {}
def fields(n):
    """For every triangle of a garment the piece of cloth (group, column, row) it comes from."""
    if n not in _fields:
        z = np.load(f"{KSRC}/frames.npz"); F, uv = z[f"{n}_F"], z[f"{n}_uv"].astype(float); q = np.load(f"{KSRC}/uv.npz")[f"{n}_uv"].astype(float); d = np.load(f"{KSRC}/{n}.npz"); c = uv.mean(1); lo, hi = q.min(1), q.max(1); g, rc = d["grp"], d["rc"]; own = np.empty(len(F), int); x, y = q[..., 0], q[..., 1]
        for t in range(len(F)):                                                                    # field of the pattern that holds the middle of the triangle
            k = np.flatnonzero((lo[:, 0] <= c[t, 0]) & (hi[:, 0] >= c[t, 0]) & (lo[:, 1] <= c[t, 1]) & (hi[:, 1] >= c[t, 1])); e = np.stack([(x[k, (i + 1) % 4] - x[k, i]) * (c[t, 1] - y[k, i]) - (y[k, (i + 1) % 4] - y[k, i]) * (c[t, 0] - x[k, i]) for i in range(4)], 1); own[t] = k[np.argmax(np.maximum(e.min(1), (-e).min(1)))]
        _fields[n] = [(str(g[i]), rc[i, :, 0].min(), rc[i, :, 1].min()) for i in own]
    return _fields[n]


def garment(n, m, V=None, keep=None):
    """One garment of the clothes sheet. V: its points after bags and straps pressed on it. keep(group, column, row) -> only these fields of the pattern."""
    z = np.load(f"{KSRC}/frames.npz"); F, uv = z[f"{n}_F"], z[f"{n}_uv"].astype(float); V = z[f"{n}_V"].astype(float) if V is None else V.astype(float)
    if keep: ok = np.array([bool(keep(*q)) for q in fields(n)]); F, uv = F[ok], uv[ok]
    return bare(n, V, F, uv, m)


def bare(n, V, F, uv, m): u, i = np.unique(F, return_inverse=True); return obj(n, V[u], i.reshape(F.shape), uv.reshape(-1, 2), m)


def under_vest(g, c, r):
    """What can be seen of the jacket when a vest is worn over it: sleeves, collar, hem, and a border under the edges of the vest."""
    if g not in ("F", "B"): return True
    sd = min(abs(c + .5 - 10), abs(c + .5 - 30)); return r < 3 or r >= 17 or (9 <= r <= 14 and sd < 5)


ARMS = [n for n in R.NAMES if n.startswith(("clavicle", "upperarm", "forearm", "hand", "fingers", "thumb"))]
UP = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))


def wear(f, ob, kind, keep=1., W=None):
    """f.add with my own weights."""
    W = weights(f, ob, kind) if W is None else W; f.add(ob, "body", keep); ob.vertex_groups.clear(); BW.set_groups(ob, BW.four(W)); return ob


def weights(f, ob, kind):
    """How a piece hangs on the bones. strap: over the shoulder, its ends as stiff as the plates; scarf: like the chest, never like an arm; cloth: like the body, but the ribs below the armpit stay with the chest when an arm goes up, evened out around the armpits."""
    P = points(ob); W = shoulders(P, f.car.at(P)); arm = [BW.IX[n] for n in ARMS]; s3 = BW.IX["spine_03"]
    if kind == "cloth":
        n, key = (lambda u: (len(u[0]), u[1].reshape(-1)))(np.unique(np.round(P, 5), axis=0, return_inverse=True)); E = np.array([e.vertices[:] for e in ob.data.edges]); e = np.unique(np.sort(key[E], 1), axis=0); e = e[e[:, 0] != e[:, 1]]; c = np.bincount(key, minlength=n)[:, None]; low = lambda A: np.stack([np.bincount(key, A[:, i], n) for i in range(A.shape[1])], 1) / c
        w, p = low(W), low(P); a = w[:, arm].sum(1); body = UP((.80 - a) / .22); k = 1 - body * UP((1.385 - p[:, 2]) / .095); w[:, arm] *= k[:, None]; w[:, s3] += 1e-3; w /= w.sum(1, keepdims=True)
        deg = np.maximum(np.bincount(e.reshape(-1), minlength=n), 1)[:, None]; d = np.linalg.norm((np.abs(p[:, :1]) * (1, 0, 0) + p * (0, 1, 1) - V3(.170, -.015, 1.350)) * (1, .8, 1), axis=1); m = UP((.135 - d) / .065)[:, None] * .6; use = w.sum(0) > 1e-6; a = w[:, use]
        for _ in range(18): a = a + m * (np.stack([np.bincount(e[:, 0], a[e[:, 1], i], n) + np.bincount(e[:, 1], a[e[:, 0], i], n) for i in range(a.shape[1])], 1) / deg - a)
        w[:, use] = a; return (w / w.sum(1, keepdims=True))[key]
    if kind == "scarf":                                                                            # what the arms had goes to the collar bones and the chest
        for sd in ("r", "l"): u = [BW.IX[n + sd] for n in ("upperarm_", "forearm_", "hand_")]; g = W[:, u].sum(1); W[:, u] = 0; W[:, BW.IX["clavicle_" + sd]] += g * .6; W[:, s3] += g * .4
        return even(P, P, W)
    if kind == "strap": W = stiff(P, W, UP((1.480 - P[:, 2]) / .045))
    return W


def even(P, Q, W, wide=.030):
    """Weights for the points P: the mean of W around them (W belongs to the points Q). A thick folded cloth moves as one piece, no fold slides along its neighbour."""
    K = np.exp(-((P[:, None] - Q[None]) ** 2).sum(2) / (2 * wide ** 2)); return K @ W / K.sum(1, keepdims=True)


def stiff(P, W, t=None):
    """The share t of every point stays with the chest. Without t: what goes around the ribs is stiff where it meets the plates."""
    t = UP((np.abs(P[:, 1] + .005) - .045) / .055) if t is None else t; W = W * (1 - t[:, None]); W[:, BW.IX["spine_03"]] += t; return W


def nearest(P, ob, faces=None):
    """For every point the nearest face of another piece: its corners and their shares. faces: only these."""
    Q = points(ob); fs = [tuple(p.vertices) for p in ob.data.polygons]; fs = fs if faces is None else [q for q, ok in zip(fs, faces) if ok]; t = Surface(Q, fs); I = np.zeros((len(P), 4), int); B = np.zeros((len(P), 4))
    for i, p in enumerate(P): co, no, fi, d = t.t.find_nearest(Vector(p)); f_ = fs[fi]; w = 1. / (np.linalg.norm(Q[list(f_)] - np.array(co), axis=1) + 1e-4) ** 2; m = min(4, len(f_)); I[i, :m] = f_[:m]; B[i, :m] = w[:m] / w[:m].sum()
    return I, B


def like_cloth(f, ob, onto): I, B = nearest(points(ob), onto); G = f._weights(onto); W = np.einsum("nk,nkb->nb", B, G[I]).astype(float); return W / W.sum(1, keepdims=True)
def glue(f, ob, onto, keep=1.):
    """Moves exactly like what it lies on."""
    return wear(f, ob, None, keep, like_cloth(f, ob, onto))


SMALL = ("boom", "cord", "coil", "keys", "badge", "marker", "shell", "hook", "strip", "lens", "patch", "beltbuckle", "chin", "kstrap")
def shade(f, own, obs):
    """Soft shadows between the pieces. Skin lies under cloth: it must not darken it, and what little of it can be seen must not be dark because its other points are covered. Thin things throw no such shadow at all."""
    keep = f.items; small = [ob for n, ob in obs.items() if n.startswith(SMALL)]; others = [i["ob"] for i in keep if i["ob"] not in own]
    f.items = [i for i in keep if i["ob"] not in own and i["ob"] not in small]; f.ao(); f.items = [i for i in keep if i["ob"] not in own]; f.ao(skip=[i["ob"] for i in f.items if i["ob"] not in small])
    for ob in own: f.items = [i for i in keep if i["ob"] is ob or i["ob"] in others and i["ob"] not in small]; f.ao(dist=.05, floor=.84, skip=others)
    f.items = keep


def edge(ob):
    """The open edges of a piece, for distances to them. Points that lie on each other at a seam of the texture count as one."""
    P, key = (lambda u: (u[0], u[1].reshape(-1)))(np.unique(np.round(points(ob), 5), axis=0, return_inverse=True)); E = np.sort(np.array([[key[a], key[b]] for q in ob.data.polygons for a, b in q.edge_keys]), 1); u, c = np.unique(E[E[:, 0] != E[:, 1]], axis=0, return_counts=True); I = np.unique(u[c == 1]); t = KDTree(len(I)); [t.insert(P[i], int(i)) for i in I]; t.balance(); return t


def bare_face(ob, V):
    """The base face without a balaclava over it: its pressed edge comes up again, and it gets the sheet with skin all the way (gear_p_kit/skin.py)."""
    set_points(ob, V.astype(float)); u = ob.data.uv_layers.active.data; a = np.empty(len(u) * 2, np.float32); u.foreach_get("uv", a); a = a.reshape(-1, 2); a = np.stack([a[:, 0] * 2, (a[:, 1] - .75) * 4], 1); u.foreach_set("uv", a.reshape(-1)); ob.data.update()


def hold(f, ob, band):
    """The strip above the knee holds the cloth: below it and a little around it the trouser leg moves as one with the thigh, so that no fold comes through when the knee bends."""
    P = points(ob); s = np.sign(band[:, 0].mean()); W = f._weights(ob).astype(float); lo, hi = band[:, 2].min(), band[:, 2].max(); d = np.maximum(np.maximum(lo - P[:, 2], P[:, 2] - hi), 0); t = UP((.050 - d) / .038) * (P[:, 0] * s > .012); W *= (1 - t)[:, None]; W[:, BW.IX["thigh_r" if s > 0 else "thigh_l"]] += t; ob.vertex_groups.clear(); BW.set_groups(ob, BW.four(W)); groove(ob, band)


def groove(ob, band, c=None, deep=.0065, wide=.022, rise=.55):
    """Presses the cloth in below a band around the leg (c: middle of the leg there), so that the band lies on top in every pose. An open band presses only where it is. deep: how far under the band, wide, rise: how far around it and how steeply the cloth comes up again."""
    P = points(ob); c = band[:, :2].mean(0) if c is None else np.array(c); s = np.sign(c[0]); lo, hi = band[:, 2].min(), band[:, 2].max(); d = np.maximum(np.maximum(lo - P[:, 2], P[:, 2] - hi), 0)
    a = np.arctan2(band[:, 0] - c[0], band[:, 1] - c[1]); r = np.hypot(band[:, 0] - c[0], band[:, 1] - c[1]); n = 72; b = np.linspace(-np.pi, np.pi, n + 1)[:-1]; on = [np.abs((a - x + np.pi) % (2 * np.pi) - np.pi) < .22 for x in b]; R_ = np.array([np.median(r[w]) if w.any() else np.nan for w in on]); e = np.isnan(R_)                    # radius of the band all around; the cloth stays a little inside
    if e.any(): o = np.sort(a); i = np.searchsorted(o, b[e]); R_[e] = np.where((o[i % len(o)] - o[i - 1]) % (2 * np.pi) > .8, 9., np.interp(b[e], b[~e], R_[~e], period=2 * np.pi))          # few points: filled in between, only a real opening stays free
    q = np.arctan2(P[:, 0] - c[0], P[:, 1] - c[1]); m = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]); lim = np.interp(q, np.r_[b, np.pi], np.r_[R_, R_[0]]) - deep; near = (d < wide) & (P[:, 0] * s > .012); g = np.where(near, np.minimum(1., (lim + np.maximum(d - .004, 0) * rise) / np.maximum(m, 1e-6)), 1.); P[:, 0] = c[0] + (P[:, 0] - c[0]) * g; P[:, 1] = c[1] + (P[:, 1] - c[1]) * g; set_points(ob, P)


def export(f, far, k, things):
    """Like Fit.export, but the far levels get the wide strips, and things (rolls, mug, radio) shrink evenly: with their rims held in place, as it is right for cloth, a roll of tape turns into a pyramid."""
    import gear_common as GC
    w, thin = GC.write_mesh, GC.reduced; GC.save_materials([f"gp_player_{k}_far_strip"]); GC.reduced = lambda o, r, arm, l: thin(o, r, arm, 2 if l and o.name in things else l)
    count = lambda o: sum(len(q.vertices) - 2 for q in o.data.polygons); all_ = {i["ob"].name: count(i["ob"]) for i in f.items}; cloth = 1 - max(0, sum(all_.values()) - NEAR) / sum(n for o, n in all_.items() if o not in things)      # up close only the large pieces of cloth give something away, never a round thing
    GC.write_mesh = lambda lods, *a: w([([(far[(o.name, l)], 1.) if (o.name, l) in far else (o, r) if l else (o, 1. if o.name in things else cloth) for o, r in obs], d) for l, (obs, d) in enumerate(lods)], *a)
    try: return type(f).export(f)
    finally: GC.write_mesh, GC.reduced = w, thin


def gear_of(k):
    global _fit
    if _fit is None: _fit = np.load(f"{KSRC}/gear_fit.npz"), json.load(open(f"{KSRC}/gear_fit.json"))
    return _fit[0], _fit[1][str(k)]


def clothes(f, k, vest=None, trousers=(.060, .056, .048), **parts):
    f.budget = (26000, 8000, 2000); f.dist = (9., 22., 1e9); j = mat("gp_jacket", **CLOTH); z, meta = gear_of(k)
    f.base(shirt=None, trousers=mat(f"gp_p{k}_trousers", "chr_trousers", tint=trousers), glove=mat("gp_gloves", "chr_gloves", tint=(.050, .048, .046)), face=mat(f"gp_face_{k}", "chr_skin", tint=SKIN[k]) if parts.get("hood", 1) else mat(f"gp_face_{k}", albedo="tex/gp_face_a", normal="tex/gp_face_n", orm="tex/gp_face_orm", tint=SKIN[k], tint_from="off", surface="flesh"), **parts); of = lambda n: [i["ob"] for i in f.items if i["ob"].name.startswith(n)]
    ref = garment("jacket", j, z[f"{k}_cloth_jacket"]); ref.name = "whole"; P0 = points(ref); Wr = weights(f, ref, "cloth"); g = UP((1.300 - P0[:, 2]) / .030) * UP((P0[:, 2] - 1.090) / .030); Wr = Wr + (stiff(P0, Wr) - Wr) * (g * (np.abs(P0[:, 0]) < .23))[:, None]; D = round_shoulders(P0, Wr, [tuple(p.vertices) for p in ref.data.polygons]) - P0; top = []     # the whole jacket: jacket and vest both move like it
    if not parts.get("hood", 1): bare_face(of("face")[0], z["face_V"])
    trunk = [q[0] in ("F", "B") for q in fields("jacket")]; like = lambda P, q=None: (lambda IB: (np.einsum("nk,nkb->nb", IB[1], Wr[IB[0]]), np.einsum("nk,nkd->nd", IB[1], D[IB[0]])))(nearest(P, ref, q))
    for n, ob in [("jacket", garment("jacket", j, z[f"{k}_cloth_jacket"], under_vest if vest else None))] + ([(vest, garment(vest, mat({"vestw": "gp_vest_work", "vesth": "gp_vest_hunt"}[vest], **CLOTH), z[f"{k}_cloth_{vest}"]))] if vest else []): P = points(ob); W, d = like(P, None if n == "jacket" else trunk); set_points(ob, P + d); top.append(wear(f, ob, None, 1., W))
    if vest: f.tuck(top[0], top[1], .007, .035, only=lambda x, y, z: abs(x) < .205 and .98 < z < 1.40); rim = edge(top[1]); f.tuck(top[0], top[1], .015, .035, only=lambda x, y, z: 1.20 < z < 1.47 and .06 < abs(x) < .23 and rim.find((x, y, z))[2] > .020)      # deeper where the armhole does not show it: nothing comes through when an arm goes up
    for t in of("trousers"): f.tuck(t, top[-1], .012, .05, only=lambda x, y, z: z > .925)
    band = [i for i, p in enumerate(meta["parts"]) if p["name"] == "strip_knee"][0]; band = z[f"{k}_{band}_V"].astype(float); [hold(f, t, band) for t in of("trousers")]; obs = {}
    for V in [z[f"{k}_{i}_V"].astype(float) for i, p in enumerate(meta["parts"]) if p["name"] == "kstrap"]: [groove(t, V, (np.sign(V[:, 0].mean()) * .121, .010), .009, .035, .25) for t in of("trousers")]          # the straps of the knee pads, see knee_strap in gear_p_kit/items.py
    def put(p, V, F, uv, kind):
        """One piece of gear on its bones. Strips move with what they lie on."""
        n = p["name"]; ob = bare(n, V.astype(float), F, uv.astype(float), material(kind, k)); on = obs[{"strip_r": "strap_r", "strip_l": "strap_l"}[n]] if n in ("strip_r", "strip_l") else of("trousers")[0] if n == "strip_knee" or n.startswith("kstrap") else None
        if on: return glue(f, ob, on, p["keep"])
        if n == "strip_ring": return wear(f, ob, None, p["keep"], even(points(ob), points(obs["scarf"]), f._weights(obs["scarf"]).astype(float)))
        if n == "knee": W = like_cloth(f, ob, of("trousers")[0]); return wear(f, ob, None, p["keep"], .35 * W.mean(0) + .65 * W)      # ribs across: it lies around a bent knee, only the cap stays stiff
        if p["bone"] == "wrap": return wear(f, ob, None, p["keep"], stiff(points(ob), like(points(ob), trunk)[0]))
        return wear(f, ob, p["bone"], p["keep"]) if p["bone"] in ("strap", "scarf") else f.add(ob, p["bone"], p["keep"])
    far = {}
    for i, p in enumerate(meta["parts"]):
        p["keep"] *= {"plate_f": 2.4, "plate_b": 2.4}.get(p["name"], 1.)           # big and flat: with too few triangles the jacket comes through from far away
        q = f"{k}_{i}_"; obs[p["name"]] = put(p, z[q + "V"], z[q + "F"], z[q + "uv"], "scarf" if p["name"] == "scarf" else p["mat"])
        for l in (1, 2):
            if f"{q}far{l}_V" in z.files: far[(obs[p["name"]].name, l)] = put(p, z[f"{q}far{l}_V"], z[f"{q}far{l}_F"], z[f"{q}far{l}_uv"], "far_strip" if p["mat"] == "strip" else p["mat"]); f.items.pop()
    f.export = lambda: export(f, far, k, {ob.name for n, ob in obs.items() if n not in ("hood", "scarf", "gaiter", "sneck", "temples")} | {i["ob"].name for i in f.items if not i["base"] and len(i["ob"].data.polygons) < 420})
    bpy.data.objects.remove(ref); s = meta["sockets"]["lamp"]; f.socket("lamp", s["at"], None, s["fwd"], s["up"]); at, n = meta["patch"]; f.patch("player", at, size=.055, weights="spine_03", out=n); face = of("face"); skin = of("temples")
    if "gaiter" in obs: [f.tuck(q, obs["gaiter"], .0025, .03, only=lambda x, y, z: z < 1.672) for q in face + skin]
    if "sneck" in obs: [f.tuck(q, obs["sneck"], .0030, .03, only=lambda x, y, z: z < 1.575) for q in of("hood") if q is not obs.get("hood")]
    f.hide("trousers", "jacket", "face", "vestw", "vesth", "temples", *(["hood"] if k == 3 else []), reach=.05); shade(f, face + skin, obs)
    return obs


def player_1(f): clothes(f, 1, "vestw", (.040, .042, .048), hood=None)
def player_2(f): clothes(f, 2, None, (.045, .055, .085), hood=mat("gp_balaclava_2", "chr_balaclava", tint=(.115, .125, .145), two_sided=True))
def player_3(f): clothes(f, 3, None, (.118, .086, .049), hood=mat("gp_balaclava_3", "chr_balaclava", tint=(.040, .062, .046), two_sided=True))
def player_4(f): clothes(f, 4, "vesth", (.075, .070, .045), hood=None)


LOOKS = {f"player_{k}": dict(type="player", build=globals()[f"player_{k}"]) for k in (1, 2, 3, 4)}

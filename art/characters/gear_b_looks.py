"""gear_b: the looks of Riot, Heavy, Handler, Marksman and Juggernaut, put together from the parts that gear_b/build.py models and paints (gear_b/src/gb_hard.npz, gb_soft.npz).
Build one: python3 art/characters/gear_fit.py riot_a --show        Rigid shield: python3 art/characters/gear_b/shield.py"""
from gear_common import *
import subprocess
GB = os.path.join(HERE, "gear_b", "src"); IX = BW.IX; _Z = {}
_S = lambda n: mat(n, albedo=f"tex/{n}_a", normal=f"tex/{n}_n", orm=f"tex/{n}_orm", tint=(1, 1, 1), rough=1., metal=1., tint_from="off")
def sheets():
    """The materials of the two sheets and what shares their texture area."""
    _S("gb_hard"); mat("gb_hard", "gb_hard", surface="metal"); _S("gb_soft"); mat("gb_soft", "gb_soft", detail="tex/chr_ripstop_n", detail_scale=26., sheen=.18, surface="cloth")
    glass = dict(orm="tex/gb_hard_orm", mode="glass", rough=1., metal=0., tint_from="off", surface="glass"); mat("gb_glass_riot_visor", tint=(.66, .70, .71), two_sided=True, **glass); mat("gb_glass_shield_visor", tint=(.56, .62, .62), **glass)


def _npz(sheet):
    if sheet not in _Z: z = np.load(f"{GB}/{sheet}.npz"); _Z[sheet] = {k: z[k] for k in z.files}
    return _Z[sheet]


def arrays(key, sheet="gb_hard", tags=None, skip=()):
    """One modelled part as arrays: points, triangles, normals and texture places per corner, material names, solid number per triangle."""
    z = _npz(sheet); V, F, N, uv, S = (z[f"{key}/{k}"] for k in ("V", "F", "N", "uv", "S")); tg = z["solid_tag"]; k = np.ones(len(F), bool)
    if tags: k &= np.isin(tg[S], tags)
    if len(skip): k &= ~np.isin(tg[S], skip)
    use, inv = np.unique(F[k], return_inverse=True); return V[use].astype(float), inv.reshape(-1, 3), N[k].astype(float), uv[k], z["solid_mat"][S[k]]


def make(key, V, F, N, uv, M):
    """Mesh object with exactly these normals."""
    me = bpy.data.meshes.new(key); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).reshape(-1)); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype(np.int32).reshape(-1)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype=np.int32)); names = sorted(set(M.tolist())); [me.materials.append(blender_mat(n)) for n in names]; me.polygons.foreach_set("material_index", np.array([names.index(x) for x in M], np.int32)); me.update(calc_edges=True)
    me.uv_layers.new(name="UVMap"); me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).reshape(-1)); me.shade_smooth(); me.normals_split_custom_set(N.reshape(-1, 3).astype(np.float32)); me.update(); ob = bpy.data.objects.new(key, me); bpy.context.scene.collection.objects.link(ob); return ob


def P(key, sheet="gb_hard", left=False, tags=None, skip=(), move=None, turn=None):
    """One modelled part as an object. left = mirrored to his left side; tags = only solids with these names; move = shift in meters, turn = 3x3 matrix about `move`'s origin."""
    V, F, N, uv, M = arrays(key, sheet, tags, skip)
    if turn is not None: V = V @ np.asarray(turn).T; N = N @ np.asarray(turn).T
    if move is not None: V = V + np.asarray(move)
    if left: V = V * (-1, 1, 1); N = (N * (-1, 1, 1))[:, ::-1]; F = F[:, ::-1]; uv = uv[:, ::-1]
    return make(key + ("_l" if left else ""), V, F, N, uv, M)


def W(ob, **bones):
    """The same weights for every point: W(ob, clavicle_r=.5, upperarm_r=.5)."""
    w = np.zeros((len(ob.data.vertices), len(R.NAMES)))
    for k, v in bones.items(): w[:, IX[k]] = v
    return w


def wear(f, ob, weights, keep=1., thin=False):
    """f.add, also with a table of weights (dict of bones or array)."""
    if isinstance(weights, dict): weights = W(ob, **weights)
    if isinstance(weights, str): f.add(ob, weights, keep=keep)
    else: f.add(ob, "head", keep=keep); ob.vertex_groups.clear(); BW.set_groups(ob, BW.four(weights))
    f.items[-1]["thin"] = thin; return ob


def fasten(f, n, weights):
    """The last n things move exactly like the plate they sit on (patch: 1, light: 2)."""
    for it in f.items[-n:]: ob = it["ob"]; ob.vertex_groups.clear(); BW.set_groups(ob, BW.four(W(ob, **weights)))


def layer(ob, n):
    """A layer of the Juggernaut's armor that breaks off in the game: same texture, own material, so that it can be left out (src/game: 1 = arms below 2/3 of the armor, 2 = legs below 1/3, 3 = chest at 0)."""
    if n:
        m = blender_mat(mat(f"gb_jug_plate{n}", "gb_hard", two_sided=True))
        for i, q in enumerate(ob.data.materials):
            if q.name == "gb_hard": ob.data.materials[i] = m
    return ob


def of_limb(f, ob, which):
    """Weights of the clothes below, but only the bones of this limb: a sleeve or a trouser guard never hangs on the ribs or on the other leg, whose cloth may be closer."""
    Q = points(ob); w = f.car.at(Q).copy(); s = "r" if Q[:, 0].mean() > 0 else "l"; ok = [IX[b] for b in ((f"clavicle_{s}", f"upperarm_{s}", f"forearm_{s}") if which == "arm" else ("pelvis", "spine_01", f"thigh_{s}", f"calf_{s}"))]; k = np.zeros(w.shape[1]); k[ok] = 1; w *= k
    if which == "arm": w[:, ok[0]] = 0                                    # a stiff padded tube turns with the upper arm: with a share of the collar bone its rim at the armpit stays behind and becomes a flap
    main = ok[1] if which == "arm" else ok[2]; w[:, main] += np.maximum(.35 - w.sum(1), 0); return w / w.sum(1, keepdims=True)


def of_cap(ob, top=.30, foot=.96):
    """A shoulder cap: its upper rim stays with the collar bone, its lower rim goes with the arm, so it lies on the shoulder whether the arm hangs or aims."""
    Q = points(ob); s = "r" if Q[:, 0].mean() > 0 else "l"; J, E = np.array(R.HEAD[f"upperarm_{s}"]), np.array(R.HEAD[f"forearm_{s}"]); ax = (E - J) / np.linalg.norm(E - J); t = np.clip(((Q - J) @ ax + .085) / .170, 0, 1); a = top + (foot - top) * t * t * (3 - 2 * t); w = np.zeros((len(Q), len(R.NAMES))); w[:, IX[f"upperarm_{s}"]] = a; w[:, IX[f"clavicle_{s}"]] = 1 - a; return w


def pair(f, key, sheet, weights, **kw):
    """Right part and its mirrored twin. weights: "body", "piece", "arm", "leg" (of_limb), "cap" (of_cap) or a dict of bones for the right side."""
    for l in (False, True):
        ob = layer(P(key, sheet, left=l, **{k: v for k, v in kw.items() if k not in ("keep", "plate")}), kw.get("plate")); ob["strap"] = kw.get("tags") == ["strap"]; w = W(ob, **{(k[:-2] + "_l" if l and k.endswith("_r") else k): v for k, v in weights.items()}) if isinstance(weights, dict) else of_limb(f, ob, weights) if weights in ("arm", "leg") else of_cap(ob) if weights == "cap" else weights; wear(f, ob, w, kw.get("keep", 1.))


SEE = ("glass", "leaf", "wire", "net", "veil", "_led")                    # one can look through these: they hide nothing and throw no soft shadow
def drop(f, part, where):
    """Takes away the faces of a base part whose middle lies inside where(x, y, z): cloth that a closed tube covers from all sides in every pose."""
    for it in f.items:
        if it["base"] and it["ob"].name.split(".")[0].removesuffix("_l") == part:
            me = it["ob"].data; bm = bmesh.new(); bm.from_mesh(me); bad = [q for q in bm.faces if where(*q.calc_center_median())]; bmesh.ops.delete(bm, geom=bad, context="FACES"); bm.to_mesh(me); bm.free(); me.update(); print(f"[gear] {f.name}: {len(bad)} faces of {part} taken away inside a tube")


def hide(f, margin=2, reach=.075, only=None, spare=None, see=SEE):
    """Takes away the faces of the base clothes that lie under gear, except a rim of `margin` faces around: less to draw and nothing can cut through."""
    Vs, Fs, n = [], [], 0
    for it in f.items:
        if it["base"] or it.get("thin"): continue
        me = it["ob"].data; names = [m.name for m in me.materials]
        if all(any(q in x for q in see) for x in names): continue
        p = points(it["ob"]); Vs.append(p); Fs += [[i + n for i in q.vertices] for q in me.polygons if not any(t in names[q.material_index] for t in see)]; n += len(p)
    if not Vs: return
    cover = Surface(np.concatenate(Vs), Fs); gone = 0
    for it in f.items:
        if not it["base"]: continue
        ob = it["ob"]; nm = ob.name.split("_")[0].split(".")[0]
        if only and not any(nm.startswith(o) for o in only): continue
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update(); vh = {}
        for v in bm.verts:
            q = np.array(v.co); d = np.array(v.normal); h = 0
            for a in (d, unit(d + (0, 0, .35)), unit(d - (0, 0, .35))): h += cover.ray(q - a * .004, a, reach)[0] is not None
            vh[v.index] = h == 3 and not (spare and spare(*q))
        hid = {fc for fc in bm.faces if all(vh[v.index] for v in fc.verts)}
        for _ in range(margin): hid = {fc for fc in hid if all(g in hid for v in fc.verts for g in v.link_faces)}
        gone += len(hid); bmesh.ops.delete(bm, geom=list(hid), context="FACES"); bm.to_mesh(ob.data); bm.free(); ob.data.update()
    print(f"[gear] {f.name}: {gone} hidden faces of the base clothes removed")


sys.path.insert(0, os.path.join(HERE, "gear_b"))
import bulk


def bulky(f, fat=1.):
    """The usual body, but heavy: shirt and trousers grow outwards (same skeleton, same textures)."""
    for it in f.items:
        nm = it["ob"].name.split("_")[0].split(".")[0]
        if not it["base"] or nm not in ("shirt", "trousers", "boot", "sole"): continue
        ob = it["ob"]; Q = points(ob)
        if nm in ("boot", "sole"): k = 1 + np.array((.15, .08, .05)) * fat; c = np.array((math.copysign(R.HEAD["foot_r"][0], Q[:, 0].mean()), R.HEAD["foot_r"][1], 0)); set_points(ob, c + (Q - c) * k); continue      # bigger boots, soles stay on the floor
        set_points(ob, Q + bulk.displace(Q, f.car.at(Q), R.NAMES, R.HEAD) * fat * .001)


def base_heavy(f): f.base(); bulky(f); levels(f)


def press(f, *keys, part="trousers", gap=.004, reach=.05, only=None):
    """Cloth of the base clothes that sticks out of a plate is pushed under it."""
    pl = [it["ob"] for it in f.items if it["ob"].name.split(".")[0].removesuffix("_l") in keys]
    for it in f.items:
        if it["base"] and it["ob"].name.split(".")[0].removesuffix("_l") == part and pl: f.tuck(it["ob"], pl, gap, reach, only)


def settle(f, *keys, part="trousers", bone=("calf_r", "foot_r"), gap=.0045, z=(.17, .50), reach=.045, rounds=8):
    """A last look at the clothes below guards, pads and straps, after the thinning: the underside of a hem looks down, so press() does not find it, and a long face can come through a strap although its corners lie below. Looks from the bone outwards (bone=None: from the middle of the trunk) at many points of every face and pulls its corners in until nothing lies in front any more. reach: cloth farther out than this is meant to be there."""
    ob = [it["ob"] for it in f.items if it["ob"].name.split(".")[0].removesuffix("_l") in keys]; n = np.cumsum([0] + [len(o.data.vertices) for o in ob]); cover = Surface(np.concatenate([points(o) for o in ob]), [[i + k for i in q.vertices] for o, k in zip(ob, n) for q in o.data.polygons]); a, b = (np.array(R.HEAD[k], float) for k in bone) if bone else (np.array((0, -.015, 0.)), np.array((0, -.015, 1.))); G = [(i / 4, j / 4, 1 - (i + j) / 4) for i in range(5) for j in range(5 - i)]
    bt = [it["ob"] for it in f.items if it["base"] and it["ob"].name.split(".")[0].removesuffix("_l") == "boot"]; n = np.cumsum([0] + [len(o.data.vertices) for o in bt]); shoe = Surface(np.concatenate([points(o) for o in bt]), [[i + k for i in q.vertices] for o, k in zip(bt, n) for q in o.data.polygons])
    def core(P): o = a + (b - a) * ((P[:, 2] - a[2]) / (b[2] - a[2]))[:, None]; o[:, 0] = np.copysign(o[:, 0], P[:, 0]); return o
    for it in f.items:
        if not it["base"] or it["ob"].name.split(".")[0].removesuffix("_l") != part: continue
        P = points(it["ob"]); tri = [(q.vertices[0], q.vertices[i], q.vertices[i + 1]) for q in it["ob"].data.polygons for i in range(1, len(q.vertices) - 1)]; tri = [t for t in tri if z[0] < P[list(t), 2].mean() < z[1]]; first = most = 0; P0 = P.copy()
        for k in range(rounds):
            pull = np.zeros(len(P)); c = 0
            for t in tri:
                X = np.array([w[0] * P[t[0]] + w[1] * P[t[1]] + w[2] * P[t[2]] for w in G]); O = core(X); need = 0.
                for p, o in zip(X, O):
                    d = p - o; d[2] = 0; l = np.linalg.norm(d); h = cover.ray(o, d, l + gap)[2] if l > 1e-4 else None
                    if h is not None and l - h < reach: need = max(need, l - h + gap)
                if need > .0002: c += 1; pull[list(t)] = np.maximum(pull[list(t)], need)
            if not k: first = c
            if not c: break
            i = np.nonzero(pull)[0]; d = P[i] - core(P[i]); d[:, 2] = 0; l = np.linalg.norm(d, axis=1) + 1e-9; s = np.minimum(pull[i], np.maximum(l - .030, 0)); P[i] -= d / l[:, None] * s[:, None]; most = max(most, s.max())
        # beside guard and strap the pull fades out (at most 4 mm more per centimeter), so that a hem has no points; cloth never goes into the boot
        s = np.linalg.norm(P - P0, axis=1); E = np.array([tuple(e.vertices) for e in it["ob"].data.edges]); L = np.linalg.norm(P0[E[:, 0]] - P0[E[:, 1]], axis=1) * .4; g = s.copy()
        for _ in range(12): np.maximum.at(g, E[:, 0], g[E[:, 1]] - L); np.maximum.at(g, E[:, 1], g[E[:, 0]] - L)
        for i in np.nonzero(g > s + 1e-4)[0]:
            o = core(P[i:i + 1])[0]; d = P[i] - o; d[2] = 0; l = np.linalg.norm(d); h = shoe.ray(o + d / l * .13, -d, .13)[2]; P[i] -= d / l * max(0., min(g[i] - s[i], l - max(.13 - h + .004 if h else 0., .030)))
        set_points(it["ob"], P); print(f"[gear] {f.name}: {first} faces of the {part} lay in front of {', '.join(keys)}, {c} after {k + 1} rounds (at most {most * 1000:.0f} mm at once)")


def under(f, inner, outer, gap=.002, reach=.03):
    """A strap or pad of the gear stays below the plate it holds (both keys, soft part under hard part, each side on its own)."""
    base = lambda it: it["ob"].name.split(".")[0]; soft = lambda it: any("soft" in m.name for m in it["ob"].data.materials)
    for sd in ("", "_l"):
        pl = [it["ob"] for it in f.items if base(it) == outer + sd and not soft(it)]
        for it in f.items:
            if base(it) == inner + sd and soft(it) and pl: f.tuck(it["ob"], pl, gap, reach)


def liner(f, plate, at, size):
    """Quilted padding inside a shoulder plate (the Riot's, made `size` times bigger around `at`, millimeters from the shoulder joint), so that no plate hangs in the air."""
    J = np.array(R.HEAD["upperarm_r"]); pair(f, "riot_shoulder", "gb_soft", "cap", turn=np.eye(3) * size, move=J + np.array(at) / 1000 - size * (J + np.array((-6, -2, -12)) / 1000)); under(f, "riot_shoulder", plate, .0015, .04)


def above(f, key, a, b, gap=.0025):
    """The straps of a padded tube (solids with the tag `strap`, worn on their own) lie on top of its cloth all the way around. a, b = the bones at both ends of the limb."""
    from mathutils.bvhtree import BVHTree as BT
    grid = np.array([(i / 4, j / 4, 1 - (i + j) / 4) for i in range(5) for j in range(5 - i)])
    for sd in ("", "_l"):
        obs = [it["ob"] for it in f.items if it["ob"].name.split(".")[0] == key + sd and any("soft" in m.name for m in it["ob"].data.materials)]; strap = [o for o in obs if o.get("strap")]; pads = [o for o in obs if not o.get("strap")]
        if not strap or not pads: raise SystemExit(f"above: {key}{sd} has no strap of its own")
        A, B = (np.array(R.HEAD[x + "_r"]) * ((-1, 1, 1) if sd else (1, 1, 1)) for x in (a, b)); ax = (B - A) / np.linalg.norm(B - A); n = np.cumsum([0] + [len(o.data.vertices) for o in pads]); T = BT.FromPolygons(np.concatenate([points(o) for o in pads]).tolist(), [tuple(i + k for i in q.vertices) for o, k in zip(pads, n) for q in o.data.polygons]); out = lambda Q: (lambda d: d / np.linalg.norm(d, axis=1, keepdims=True))(Q - A - ((Q - A) @ ax)[:, None] * ax); high = 0.
        for o in strap:
            F = np.array([tuple(q.vertices) for q in o.data.polygons]); Q0 = points(o); Q = Q0.copy(); weld = np.unique(np.round(Q0, 5), axis=0, return_inverse=True)[1].reshape(-1)
            for _ in range(6):
                P_ = np.einsum("gk,fkc->fgc", grid, Q[F]).reshape(-1, 3); D = out(P_); need = np.zeros(len(Q))
                for i, (p_, d) in enumerate(zip(P_, D)):
                    h = T.ray_cast(Vector(p_ + d * .045), Vector(-d), .045 + gap)
                    if h[0] is not None: need[F[i // len(grid)]] = np.maximum(need[F[i // len(grid)]], .045 + gap - h[3])
                m = np.zeros(weld.max() + 1); np.maximum.at(m, weld, need); need = m[weld]
                if need.max() < 2e-4: break
                Q = Q + out(Q) * need[:, None]
            high = max(high, float(np.linalg.norm(Q - Q0, axis=1).max()))
            hard = [it["ob"] for it in f.items if it["ob"].name.split(".")[0] == key + sd and not any("soft" in m.name for m in it["ob"].data.materials)]
            if hard:                                                      # the last corner below the plate comes close to its edge: a long straight piece would run over the edge
                n = np.cumsum([0] + [len(x.data.vertices) for x in hard]); H = BT.FromPolygons(np.concatenate([points(x) for x in hard]).tolist(), [tuple(i + k for i in q.vertices) for x, k in zip(hard, n) for q in x.data.polygons]); hid = lambda q: H.ray_cast(Vector(q - out(q[None])[0] * .03), Vector(out(q[None])[0]), .10)[0] is not None; cov = np.array([hid(q) for q in Q]); N = Q.copy()
                for q in o.data.edges:
                    for i, j in (tuple(q.vertices), tuple(q.vertices)[::-1]):
                        l = np.linalg.norm(Q[i] - Q[j])
                        if cov[i] and not cov[j] and l > .03 and abs((Q[i] - Q[j]) @ ax) < .3 * l:
                            u, v = 0., 1.
                            for _ in range(9): m_ = (u + v) / 2; u, v = (u, m_) if hid(Q[j] + (Q[i] - Q[j]) * m_) else (m_, v)
                            N[i] = Q[j] + (Q[i] - Q[j]) * min(1., v + .011 / l)
                Q = N
            set_points(o, Q)
        print(f"[gear] {f.name}: straps of {key}{sd} raised by up to {high * 1000:.1f} mm")


def armhole(f, key, widest, depth=.06, foot=.20, side=185., open_=80.):
    """Shapes the upper rim of a padded sleeve like the armhole of a jacket. At the armpit the measured tube also went around a part of the chest; there it gets no wider than `widest` meters from the bone and its rim is cut `depth` deeper.
    Otherwise this corner runs into the armor on his back as soon as the elbow goes back. side = middle of the cut in degrees (0 outer side, 90 front, 180 body)."""
    for it in f.items:
        n = it["ob"].name.split(".")[0]
        if n.removesuffix("_l") != key or "soft" not in it["ob"].data.materials[0].name: continue
        sd = "l" if n.endswith("_l") else "r"; Q = points(it["ob"]); J, E = np.array(R.HEAD[f"upperarm_{sd}"]), np.array(R.HEAD[f"forearm_{sd}"]); ax = unit(E - J); rel = Q - J; t = rel @ ax; u = np.array((1. if sd == "r" else -1., 0, 0)); u = unit(u - ax * (u @ ax)); v = np.array((0, 1., 0)); v = unit(v - ax * (v @ ax))
        c = np.cos(np.arctan2(rel @ v, rel @ u) - math.radians(side)); m = np.clip((c - math.cos(math.radians(open_))) / (1 - math.cos(math.radians(open_))), 0, 1); m = m * m * (3 - 2 * m); k = np.clip((foot - t) / (foot - t.min()), 0, 1)
        d = rel - np.outer(t, ax); r = np.linalg.norm(d, axis=1); over_ = np.maximum(r - widest, 0); r2 = np.minimum(r, widest) + over_ * .10; set_points(it["ob"], J + np.outer(t + depth * m * k, ax) + d * (r2 / r)[:, None])


def slim(f, total=14000, show=False):
    """Brings the whole person to `total` triangles by thinning the fine clothes below the gear; armor, whose edges are drawn with few triangles, stays as it was modelled."""
    n = lambda it: sum(len(p.vertices) - 2 for p in it["ob"].data.polygons); base = [it for it in f.items if it["base"]]; gear = [it for it in f.items if not it["base"]]; g, b = sum(map(n, gear)), sum(map(n, base))
    if show: print("[gear]   " + ", ".join(f"{it['ob'].name} {n(it)}" for it in sorted(f.items, key=lambda q: -n(q))))
    left = max(total - g, .33 * b); fine = {"glove": 1.35, "hood": 1.2, "face": 1.3, "eye": 1.5}; w = [fine.get(it["ob"].name.split("_")[0].split(".")[0], 1.) for it in base]; r = left / sum(n(it) * k for it, k in zip(base, w))
    if r < 1:
        for it, k in zip(base, w):
            q = min(1., r * k)
            if q < .97: m = it["ob"].modifiers.new("slim", "DECIMATE"); m.ratio = q; apply_modifiers(it["ob"])
    c = sum(map(n, f.items)); print(f"[gear] {f.name}: gear {g}, clothes {b} -> {c - g}, together {c} triangles"); f.budget = (c + 10, max(4000, int(c * .26)), 1500)      # level 1 comes out about a third above this, because folded edges are kept


def levels(f, near=14000, mid=5000, far=1400, bend=.007, deep=.0012):
    """Own detail levels instead of the common thinning, which gives every part the same share and so tears plates and boots apart: gear_b/thin.py looks at the whole person at once. Call it last. deep: how far the inner sides lie behind the cloth."""
    f.export = lambda: _export(f, (near, mid, far), bend, deep)


def _export(f, goals, bend, deep):
    """Hands all parts to gear_b/thin.py and writes what comes back."""
    PY_ = os.path.expanduser("~/gen3d/.venv/bin/python"); tmp = os.path.join(ROOT, "build", "gear_b", f"levels_{f.name}_{os.getpid()}"); os.makedirs(os.path.dirname(tmp), exist_ok=True)
    if "head_top" not in f.sock: f.socket("head_top", (0, -.01, max(points(i["ob"])[:, 2].max() for i in f.items)), "head")
    names = sorted({m.name for i in f.items for m in i["ob"].data.materials if m}); save_materials(names); known = known_materials(); A = {k: [] for k in ("P", "F", "W", "uv", "N", "col", "mat", "ob", "of")}; n = 0; called = [it["ob"].name.split(".")[0] for it in f.items]
    own = [called.index(q.replace("sole", "boot")) if it["base"] and q.startswith("sole") else k for k, (it, q) in enumerate(zip(f.items, called))]                # a boot and its sole are one thing
    for k, it in zip(own, f.items):
        o = it["ob"]; me = bx._eval_mesh(o, 1., f.arm); nv, nf = len(me.vertices), len(me.polygons); g = lambda src, a, w, t=np.float32: (lambda q: (src.foreach_get(a, q), q.reshape(-1, w) if w > 1 else q)[1])(np.empty(len(src) * w, t)); vi = g(me.loops, "vertex_index", 1, np.int32); c = me.color_attributes["Col"]; q = g(c.data, "color", 4); w = np.zeros((nv, len(R.NAMES)), np.float32); ix = {vg.index: IX[vg.name] for vg in o.vertex_groups if vg.name in IX}
        for v in me.vertices:
            for e in v.groups:
                if e.group in ix: w[v.index, ix[e.group]] = e.weight
        A["P"].append(g(me.vertices, "co", 3)); A["F"].append(vi.reshape(-1, 3) + n); A["W"].append(w / w.sum(1, keepdims=True)); A["uv"].append(g(me.uv_layers[0].data, "uv", 2).reshape(-1, 3, 2)); A["N"].append(g(me.corner_normals, "vector", 3).reshape(-1, 3, 3)); A["col"].append((q if c.domain == "CORNER" else q[vi]).reshape(-1, 3, 4)); A["mat"].append(np.array([names.index(m.name) for m in me.materials])[g(me.polygons, "material_index", 1, np.int32)]); A["ob"].append(np.full(nf, k)); A["of"].append(np.full(nv, k)); n += nv; bpy.data.meshes.remove(me)
    A = {k: np.concatenate(v) for k, v in A.items()}; _, a, b = np.unique(np.c_[A.pop("of"), np.round(A["P"] * 1e5)], axis=0, return_index=True, return_inverse=True); A["P"], A["W"], A["F"] = A["P"][a], A["W"][a], b.reshape(-1)[A["F"]]; s = np.array([len(set(q)) == 3 for q in A["F"].tolist()]); A.update({k: A[k][s] for k in ("F", "uv", "N", "col", "mat", "ob")})      # one corner where parts only touch: they stay together
    m = A["mat"]; both = np.array([bool(known.get(x, {}).get("two_sided")) for x in names])[m]; solid = np.array([not any(q in x for q in SEE + ("_plate",)) and known.get(x, {}).get("mode", "opaque") == "opaque" for x in names])[m]; sign = [q.startswith(("patch", "led", "jug_visor")) for q in called]; hard = [any("hard" in m.name or "_plate" in m.name for m in it["ob"].data.materials) for it in f.items]
    np.savez(tmp + "_in.npz", **A, deep=deep, names=np.array(called), rigid=np.array(sign), push=np.array([tuple(f.sock["led"][0].matrix_world.col[1])[:3] if q.startswith("led") else (0., 1., 0.) if s and q != "patch" else (0., 0., 0.) for s, q in zip(sign, called)]), keep=np.array([8. if s else 2. if it["base"] and q.startswith(("boot", "sole")) else it["keep"] for s, q, it in zip(sign, called, f.items)]), last=np.array([1 if it["keep"] < .45 else 2 for it in f.items]), both=both, solid=solid, goals=goals, lift=np.array([[k * (-1.5 if it["base"] else 4. if q == "patch" else 8. if s else 2. if h else 0.) for s, h, q, it in zip(sign, hard, called, f.items)] for k in (0, .0004, .003)]), caps=(.0022, .05, .2), small=(0., .009, .024), shade=bend)
    r = subprocess.run([PY_, "-B", os.path.join(HERE, "gear_b", "thin.py"), tmp + "_in.npz", tmp + "_out.npz"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "NUMBA_CACHE_DIR": os.path.join(ROOT, "build", "gear_b", "numba")}); os.environ.get("BF_KEEP") or os.remove(tmp + "_in.npz")
    if r.returncode: raise RuntimeError("thin.py: " + r.stdout[-1500:])
    print("\n".join(x for x in r.stdout.splitlines() if x.startswith("[gear]")), flush=True); z = np.load(tmp + "_out.npz"); os.remove(tmp + "_out.npz"); lods = []
    for L, d in enumerate(f.dist):
        obs = []
        for k, it in enumerate(f.items):
            s = z[f"ob{L}"] == k
            if not s.any(): continue
            use, F = np.unique(z[f"F{L}"][s], return_inverse=True); p = z[f"P{L}"][use]
            if called[k] == "led" and L: p = p.mean(0) + (p - p.mean(0)) * (1.6 if L == 1 else 3.)          # from far away a small lamp looks as big as its glare, otherwise it would be smaller than a pixel
            ob = make(f"{it['ob'].name}_{L}", p, F.reshape(-1, 3), z[f"N{L}"][s], z[f"uv{L}"][s], np.array(names)[z[f"mat{L}"][s]]); c = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); c.data.foreach_set("color", z[f"col{L}"][s].astype(np.float32).reshape(-1)); BW.set_groups(ob, BW.four(A["W"][z["of"][use]].astype(float))); BW.bind(ob, f.arm); obs.append((ob, 1.))
        lods.append((obs, d))
    write_mesh(lods, "fit_" + f.name, f.arm, f.sock)


def shade(f, dist=.10, rays=22, floor=.30, power=.9):
    """Soft contact shadow of one thing on another (plate on leather, helmet over the face) in the vertex color; glass, wire and leaves throw none."""
    from mathutils.bvhtree import BVHTree as BT
    k = np.arange(rays) + .5; z = np.sqrt(1 - k / rays * .97); a = k * 2.39996; D = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1); solid = [it for it in f.items if not all(any(q in m.name for q in SEE) for m in it["ob"].data.materials)]; tree = {}
    for it in solid: p = points(it["ob"]); tree[id(it)] = (BT.FromPolygons(p.tolist(), [tuple(q.vertices) for q in it["ob"].data.polygons]), p.min(0) - dist, p.max(0) + dist)
    for it in f.items:
        ob = it["ob"]; me = ob.data
        if any(m.name.endswith("_led") for m in me.materials): continue
        n = len(me.vertices); N = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3).astype(float); Q = points(ob); out = np.ones(n); lo, hi = Q.min(0), Q.max(0); near = [t for i, t in tree.items() if i != id(it) and (t[1] < hi).all() and (t[2] > lo).all()]
        for i in range(n):
            nn = N[i] / (np.linalg.norm(N[i]) + 1e-12); hit = [t[0] for t in near if (t[1] < Q[i]).all() and (t[2] > Q[i]).all()]
            if not hit: continue
            u = np.cross(nn, (1, 0, 0) if abs(nn[0]) < .8 else (0, 1, 0)); u /= np.linalg.norm(u) + 1e-12; w = np.cross(nn, u); o = Vector(Q[i] + nn * .0015); occ = 0.
            for d in D[:, :1] * u + D[:, 1:2] * w + D[:, 2:] * nn:
                l = min((h[3] for h in (t.ray_cast(o, Vector(d), dist) for t in hit) if h[0] is not None), default=dist); occ += (1 - l / dist) ** .7
            out[i] = max(floor, 1 - occ / rays) ** power
        c = me.color_attributes.get("Col")
        if not c: vertex_colors(ob); c = me.color_attributes["Col"]
        C = np.empty(n * 4, np.float32); c.data.foreach_get("color", C); C = C.reshape(-1, 4); C[:, 0] *= out; c.data.foreach_set("color", C.reshape(-1))


# ================================================================ Riot
def riot_a(f, navy=(.054, .063, .084), name="gb_riot"):
    sheets(); f.base(shirt=mat(f"{name}_shirt", "chr_shirt", tint=navy), trousers=mat(f"{name}_trousers", "chr_trousers", tint=tuple(.92 * x for x in navy)), glove=mat("gb_riot_glove", "chr_gloves", tint=(.044, .044, .047), tint_from="off"), boot=mat("gb_riot_boot", "chr_boots", tint=(.036, .036, .039), tint_from="off"), sole=mat("gb_riot_boot"), hood=mat("gb_riot_balaclava", "chr_balaclava", tint=(.042, .042, .046), tint_from="off"))
    f.add(P("riot_vest", "gb_soft"), "body"); pair(f, "riot_bridge", "gb_soft", "body"); f.add(P("riot_collar", "gb_soft"), "body"); pair(f, "riot_side", "gb_soft", "body"); pair(f, "riot_side", "gb_hard", "piece")
    from mathutils.bvhtree import BVHTree as BT
    lay = [it["ob"] for it in f.items if it["ob"].name.split(".")[0] in ("riot_vest", "shirt")]; n = np.cumsum([0] + [len(o.data.vertices) for o in lay]); body_ = BT.FromPolygons(np.concatenate([points(o) for o in lay]).tolist(), [tuple(i + k for i in q.vertices) for o, k in zip(lay, n) for q in o.data.polygons])
    for it in f.items:                                                    # the side straps run on until they lie on the back panel
        if it["ob"].name.startswith("riot_side") and "soft" in it["ob"].data.materials[0].name:
            Q = points(it["ob"]); r = np.clip((.004 - Q[:, 1]) / .045, 0, 1); Q += np.stack([-np.sign(Q[:, 0]) * .020 * r, -.080 * r, 0 * r], 1)
            for i in np.nonzero(r > .15)[0]: c, nn, _, _ = body_.find_nearest(Vector(Q[i])); Q[i] = np.array(c + nn * .0075)
            set_points(it["ob"], Q)
    pair(f, "riot_chest", "gb_hard", dict(spine_03=1.)); f.add(P("riot_mid"), "spine_03"); f.add(P("riot_belly"), "piece"); pair(f, "riot_back", "gb_hard", dict(spine_03=.8, spine_02=.2)); f.add(P("riot_spine"), "piece")
    pair(f, "riot_shoulder", "gb_hard", "cap", tags=["cap"]); pair(f, "riot_shoulder", "gb_soft", "cap"); pair(f, "riot_shoulder", "gb_hard", dict(upperarm_r=1.), tags=["lame"]); pair(f, "riot_fore", "gb_hard", dict(forearm_r=1.)); pair(f, "riot_fore", "gb_soft", dict(forearm_r=1.)); pair(f, "riot_elbow", "gb_hard", dict(forearm_r=.55, upperarm_r=.45))
    pair(f, "riot_thigh", "gb_soft", "body"); pair(f, "riot_thigh", "gb_hard", dict(thigh_r=1.)); pair(f, "riot_knee", "gb_hard", dict(thigh_r=.45, calf_r=.55)); pair(f, "riot_shin", "gb_hard", dict(calf_r=1.)); pair(f, "riot_shin", "gb_soft", dict(calf_r=1.))
    f.add(P("riot_helmet", skip=["spine"]), "head", keep=1.6); f.add(rib(P("riot_helmet", tags=["spine"])), "head", keep=1.6)
    for k, sh in (("riot_visor", "gb_hard"), ("riot_helmet", "gb_soft"), ("riot_neck", "gb_soft")): f.add(P(k, sh), "head", keep=1.6)
    press(f, "riot_shin", "riot_knee", only=lambda x, y, z: z < .66 and y > -.02); under(f, "riot_shin", "riot_shin", .004); press(f, "riot_vest", part="shirt", gap=.005, reach=.06); press(f, "riot_collar", part="shirt", gap=.005, reach=.05, only=lambda x, y, z: z > 1.44); press(f, "riot_bridge", part="shirt", gap=.004, reach=.04); under(f, "riot_shoulder", "riot_shoulder"); press(f, "riot_fore", part="shirt", gap=.004, reach=.04); hide(f); slim(f, 14000, True); settle(f, "riot_shin"); settle(f, "riot_thigh", bone=("thigh_r", "calf_r"), z=(.52, .88), reach=.030, gap=.003); settle(f, "riot_side", part="shirt", bone=None, z=(1.04, 1.32), reach=.030, gap=.003); shade(f); f.patch("liq", at=(-.078, .20, 1.325), size=.082, weights="spine_03"); f.led(at=(-.075, .075, 1.86), weights="head"); levels(f)


# ================================================================ Juggernaut
def juggernaut_a(f):
    sheets(); ol = (.050, .052, .029); f.base(shirt=mat("gb_jug_shirt", "chr_shirt", tint=ol), trousers=mat("gb_jug_trousers", "chr_trousers", tint=ol), glove=mat("gb_jug_glove", "chr_gloves", tint=(.055, .040, .026), tint_from="off"), boot=mat("gb_jug_boot", "chr_boots", tint=(.034, .028, .022), tint_from="off"), sole=mat("gb_jug_boot"), hood=mat("gb_jug_balaclava", "chr_balaclava", tint=(.022, .022, .022), tint_from="off"), face=None, eye=None); bulky(f, 1.3)
    mat("gb_jug_led", tint=(.20, .03, .008), rough=.3, metal=0., emissive_color=(1., .16, .035), emissive_scale=16., tint_from="off", surface="glass")
    front = dict(spine_03=.6, spine_02=.4); back = dict(spine_03=.7, spine_02=.3)
    f.add(P("jug_suit", "gb_soft"), "body"); pair(f, "jug_arm", "gb_soft", "arm"); armhole(f, "jug_arm", .118); pair(f, "jug_thigh", "gb_soft", "leg"); pair(f, "jug_fore", "gb_soft", dict(forearm_r=1.), skip=["strap"]); pair(f, "jug_fore", "gb_soft", dict(forearm_r=1.), tags=["strap"]); pair(f, "jug_shin", "gb_soft", dict(calf_r=1.), skip=["strap"]); pair(f, "jug_shin", "gb_soft", dict(calf_r=1.), tags=["strap"]); wear(f, P("jug_collar", "gb_soft"), dict(spine_03=1.))
    for k in ("jug_chest", "jug_belly", "jug_posts", "jug_handle"): wear(f, layer(P(k), 3), front)
    for k in ("jug_back", "jug_horns", "jug_battery"): wear(f, P(k), back)
    wear(f, layer(P("jug_chain"), 3), front, .4, True); wear(f, P("jug_skirt"), dict(spine_01=.5, pelvis=.5), .5, True); wear(f, layer(P("jug_armwire", left=True), 1), dict(upperarm_l=1.), .4, True); pair(f, "jug_shoulder", "gb_hard", "cap", plate=1); pair(f, "jug_fore", "gb_hard", dict(forearm_r=1.), plate=1); pair(f, "jug_elbow", "gb_hard", dict(forearm_r=.55, upperarm_r=.45)); pair(f, "jug_thigh", "gb_hard", dict(thigh_r=1.), plate=2); pair(f, "jug_knee", "gb_hard", dict(thigh_r=.45, calf_r=.55)); pair(f, "jug_shin", "gb_hard", dict(calf_r=1.), plate=2)
    for k, sh in (("jug_helmet", "gb_hard"), ("jug_visor", "gb_hard"), ("jug_neck", "gb_soft")): f.add(P(k, sh), "head", keep=1.5)
    f.add(P("jug_seat", "gb_soft"), "body"); wear(f, layer(P("jug_tail"), 2), dict(pelvis=1.)); wear(f, P("jug_tag", tags=["card0", "string0", "card1", "string1"]), dict(spine_01=.5, pelvis=.5), .4, True); wear(f, layer(P("jug_tag", tags=["card2", "string2", "card3", "string3"]), 3), front, .4, True); liner(f, "jug_shoulder", (-14, -4, -20), 1.27); under(f, "jug_suit", "jug_belly", .016, .06); under(f, "jug_suit", "jug_chest", .008, .06); above(f, "jug_shin", "calf", "foot"); above(f, "jug_fore", "forearm", "hand"); under(f, "jug_shin", "jug_shin", .002, .04); under(f, "jug_fore", "jug_fore", .002, .04); press(f, "jug_thigh", gap=.010, reach=.05); press(f, "jug_shin", gap=.008, reach=.09, only=lambda x, y, z: z < .46); drop(f, "trousers", lambda x, y, z: z < .385); press(f, "jug_arm", part="shirt", gap=.010, reach=.05); press(f, "jug_knee", only=lambda x, y, z: z < .66 and y > -.02); hide(f, reach=.11, spare=lambda x, y, z: y > -.04 and .77 < z < .99, see=SEE + ("_plate",)); slim(f, 19000, True); shade(f); f.patch("liq", at=(0, .30, .90), size=.105, weights="piece"); f.led(at=(-.022, -.02, 1.93), weights="head"); levels(f, 16500, 6500, 2300)


# ================================================================ Heavy
def chute(f):
    """Steel feed chute from the ammo crate to the gun; gear_b/chute.py found its weights. Straight in heavy_walk, every ring of a link has its own weights, so it stretches without gaps."""
    z = np.load(f"{GB}/chute.npz"); V, F, N, uv, M = arrays("hvy_link"); bones = [str(b) for b in z["bones"]]; Vs, Fs, Ns, Us, Ms, Ws, n = [], [], [], [], [], [], 0; inv = lambda B, x: np.linalg.solve(B, x[..., None])[..., 0]
    for c, T, u in zip(z["at"], z["turn"], z["u"]):
        w = np.stack([np.interp(u + V[:, 2], z["table_u"], z["table_w"][:, k]) for k in range(len(bones))], 1); B = np.einsum("nb,bij->nij", w, z["pose"]); Vs.append(inv(B[:, :, :3], V @ T.T + c - B[:, :, 3])); q = inv(B[F][..., :3].reshape(-1, 3, 3), N.reshape(-1, 3) @ T.T); Ns.append((q / np.linalg.norm(q, axis=1, keepdims=True)).reshape(-1, 3, 3)); Fs.append(F + n); Us.append(uv); Ms.append(M); full = np.zeros((len(V), len(R.NAMES))); full[:, [IX[b] for b in bones]] = w; Ws.append(full); n += len(V)
    wear(f, make("hvy_chute", np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns), np.concatenate(Us), np.concatenate(Ms)), np.concatenate(Ws), .8, True)


def heavy_a(f, cloth=(.050, .044, .036)):
    sheets(); f.base(shirt=mat("gb_hvy_shirt", "chr_shirt", tint=cloth), trousers=mat("gb_hvy_trousers", "chr_trousers", tint=(.040, .042, .046)), glove=mat("gb_hvy_glove", "chr_gloves", tint=(.110, .060, .028), tint_from="off"), boot=mat("gb_hvy_boot", "chr_boots", tint=(.052, .034, .022), tint_from="off"), sole=mat("gb_hvy_boot"), hood=mat("gb_hvy_balaclava", "chr_balaclava", tint=(.024, .022, .020), tint_from="off"), face=None, eye=None); bulky(f, 1.); front, back = dict(spine_03=.75, spine_02=.25), dict(spine_03=1.)
    for k in ("hvy_apron", "hvy_belt"): f.add(P(k, "gb_soft"), "body")
    for k, w in (("hvy_leg", "leg"), ("hvy_strap", "body"), ("hvy_sleeve", "arm"), ("hvy_packstrap", "body")): pair(f, k, "gb_soft", w)
    armhole(f, "hvy_sleeve", .099); wear(f, P("hvy_collar", "gb_soft"), dict(spine_03=.9, neck=.1)); pair(f, "hvy_cuff", "gb_soft", dict(forearm_r=1.)); pair(f, "hvy_shin", "gb_soft", dict(calf_r=1.)); wear(f, P("hvy_breast"), front); wear(f, P("hvy_back"), back); wear(f, P("hvy_pack"), back)
    for sh in ("gb_hard", "gb_soft"): wear(f, P("hvy_belly", sh), dict(spine_02=.5, spine_01=.5))
    pair(f, "hvy_hip", "gb_hard", dict(pelvis=.65, thigh_r=.35)); pair(f, "hvy_shoulder", "gb_hard", "cap", tags=["cap", "weld"]); pair(f, "hvy_shoulder", "gb_hard", dict(upperarm_r=1.), tags=["lame", "rivet"]); pair(f, "hvy_fore", "gb_hard", dict(forearm_r=1.)); pair(f, "hvy_knee", "gb_hard", dict(thigh_r=.45, calf_r=.55)); pair(f, "hvy_shin", "gb_hard", dict(calf_r=1.))
    for k, sh in (("hvy_mask", "gb_hard"), ("hvy_bib", "gb_soft"), ("hvy_neck", "gb_soft")): f.add(P(k, sh), "head", keep=1.5)
    pair(f, "hvy_tasset", "gb_hard", "piece", tags=["tasset", "rivet"]); pair(f, "hvy_tasset", "gb_hard", "piece", tags=["tasset2"]); pair(f, "hvy_tasset", "gb_soft", dict(thigh_r=.5, pelvis=.5)); liner(f, "hvy_shoulder", (-10, -4, -16), 1.17); press(f, "hvy_shin", "hvy_knee", only=lambda x, y, z: z < .66 and y > -.02); press(f, "hvy_apron", part="shirt", gap=.005, reach=.06); press(f, "hvy_sleeve", part="shirt", gap=.008, reach=.05); press(f, "hvy_cuff", part="shirt", gap=.006, reach=.03); press(f, "hvy_leg", gap=.012, reach=.05); under(f, "hvy_shin", "hvy_shin", .004); under(f, "hvy_leg", "hvy_tasset", .010, .04); chute(f); hide(f, reach=.09); slim(f, 14000, True); settle(f, "hvy_shin"); shade(f); f.patch("liq", at=(0, .30, 1.391), size=.074, weights="piece"); fasten(f, 1, front); f.led(at=(-.100, .13, 1.800), weights="head"); levels(f, 15500, 5500, 1900)


# ================================================================ Handler
def _soft(x): t = np.clip(x, 0, 1); return t * t * (3 - 2 * t)


def _put(ob, V): ob.data.vertices.foreach_set("co", V.astype(np.float32).reshape(-1)); ob.data.update(); return ob


def tuck(ob, top, deep, axis=-.026):
    """The lower end of a tube at the neck disappears in the collar of the shirt: behind and beside him everything below the height `top` goes `deep` meters inward. Otherwise both lie in the same place and the line between them is ragged."""
    V = points(ob); d = V[:, :2] - (0, axis); r = np.linalg.norm(d, axis=1) + 1e-9; V[:, :2] -= d / r[:, None] * (deep * _soft((top - V[:, 2]) / .022) * _soft(.5 - d[:, 1] / r * 1.4))[:, None]; return _put(ob, V)


def over_nose(f, ob, stand=.0075):
    """The Handler's gaiter is modelled as a wide tube. Here it is pulled over the nose: the upper edge lies on the bridge of the nose below his eyes, the cloth spans from the nose over cheeks and chin to the ears as on a real face. Folds, thickness and seam stay. stand = how far its outer side is from the skin."""
    H = np.concatenate([points(it["ob"]) for it in f.items if it["base"] and it["ob"].name.split(".")[0] in ("hood", "face")]); c = np.array((0., -.010)); zs = np.arange(1.535, 1.675, .005); s = np.linspace(-np.pi, np.pi, 181)[:-1]; D = np.stack([np.sin(s), np.cos(s)], 1); turn = np.cos(s[:, None] - s[None]); env = np.zeros((len(zs), len(s)))
    for i, z in enumerate(zs): h = ((H[np.abs(H[:, 2] - z) < .006, :2] - c) @ D.T).max(0); env[i] = np.where(turn > .05, h[None] / np.maximum(turn, .05), 9.).min(1)      # radius of the convex outline of the head at this height
    raw = env.copy()
    for a in range(len(zs)):
        for b in range(a + 2, len(zs)): w = np.linspace(0, 1, b - a + 1)[1:-1, None]; env[a + 1:b] = np.maximum(env[a + 1:b], raw[a] * (1 - w) + raw[b] * w)      # and straight from the nose down to the chin
    V = points(ob) * 1000; hd = np.clip((V[:, 2] - 1560) / 60, 0, 1); front = V[:, 1] > -26 * (1 - hd) - 4 * hd; cy, rx, ry = -26 * (1 - hd) - 4 * hd, 91 * (1 - hd) + 96 * hd, 91 * (1 - hd) + np.where(front, 125, 113) * hd
    x, y = V[:, 0] / rx, (V[:, 1] - cy) / ry; y -= 37.5 * np.maximum(np.cos(np.arctan2(x, y)) - .8, 0) * (hd > .6) / ry; a = np.arctan2(x, y); q = np.cos(a); k = (V[:, 2] - 1470) / (204 + 32 * np.maximum(q, 0) ** 1.5 - 30 * np.maximum(-q, 0)); fold = (np.hypot(x, y) - 1) * (rx + ry) / 2
    z = 1470 + (184 + 9 * np.exp(-(a / .27) ** 2) - 12 * np.maximum(-q, 0)) * k; w = _soft((z - 1530 - 32 * np.maximum(-q, 0)) / 45)[:, None]; n = np.stack([np.sin(a), q], 1); low = np.array((0, -26.)) + n * (91 + fold)[:, None]
    fi, fj = np.clip((z / 1000 - zs[0]) / .005, 0, len(zs) - 1.001), (a + np.pi) / (2 * np.pi) * len(s); i, j = fi.astype(int), fj.astype(int) % len(s); u, v = fi - i, fj - fj.astype(int); e = lambda I, J: env[I, J % len(s)]; r = (e(i, j) * (1 - v) + e(i, j + 1) * v) * (1 - u) + (e(i + 1, j) * (1 - v) + e(i + 1, j + 1) * v) * u
    r = r * 1000 + stand * 1000 + fold * np.where(fold > 0, .8, 1); top = c * 1000 + n * r[:, None]; P2 = low * (1 - w) + top * w; o = P2 - c * 1000; l = np.linalg.norm(o, axis=1); push = np.where((z > 1540) & (l < r), r / l, 1.); P2 = c * 1000 + o * push[:, None]
    return _put(ob, np.c_[P2, z] / 1000)


def rib(ob, end=20.5, keep=37., c=(-.0055, 1.7076), r=(.1466, .1276)):
    """The raised rib over the Riot's helmet is modelled too long: it hung down between his eyes. Its front end is pulled back along the shell to the rim (end = angle there, keep = up to this angle nothing moves)."""
    V = points(ob); a = np.degrees(np.arctan2((V[:, 2] - c[1]) / r[1], (V[:, 1] - c[0]) / r[0])); k = (V[:, 1] > .05) & (a < keep); at = lambda q: np.stack([c[0] + r[0] * np.cos(q), c[1] + r[1] * np.sin(q)], 1); n = lambda q: (lambda m: m / np.linalg.norm(m, axis=1, keepdims=True))(np.stack([np.cos(q) / r[0], np.sin(q) / r[1]], 1))
    q = np.radians(a[k]); w = np.radians(end + (a[k] + 8) * (keep - end) / (keep + 8)); d = V[k][:, 1:] - at(q); N, M = n(q), n(w); h = (d * N).sum(1, keepdims=True); V[k, 1:] = at(w) + M * h; return _put(ob, V)


def turned(ob, stand=.012, fall=.012):
    """The collar of the Handler's vest, behind his neck: the part that stands goes into the shirt, the edge that is turned down reaches lower and covers the line between them."""
    V = points(ob); d = (V[:, :2] - (0, -.030)) / (.090, .086); r = np.linalg.norm(d, axis=1); k = (r - 1) / .17; behind = _soft(-d[:, 1] / r * 1.7); V[:, :2] -= (V[:, :2] - (0, -.030)) / (r[:, None] * .088) * (stand * behind * _soft((1.530 - V[:, 2]) / .020) * _soft((.62 - k) / .2))[:, None]; V[:, 2] -= fall * behind * _soft((k - .72) / .3); return _put(ob, V)


def handler_a(f, cloth=(.115, .108, .092)):
    sheets(); f.base(shirt=mat("gb_hdl_shirt", "chr_shirt", tint=cloth), trousers=mat("gb_hdl_trousers", "chr_trousers", tint=(.052, .054, .058)), glove=mat("gb_hdl_glove", "chr_gloves", tint=(.052, .036, .024), tint_from="off"), boot=mat("gb_hdl_boot", "chr_boots", tint=(.060, .040, .025), tint_from="off"), sole=mat("gb_hdl_boot"), hood=mat("gb_hdl_balaclava", "chr_balaclava", tint=(.026, .027, .025), tint_from="off"))
    f.add(P("hdl_vest", "gb_soft"), "body"); f.add(P("hdl_vest", "gb_soft", left=True, tags=["front"]), "body"); pair(f, "hdl_bridge", "gb_soft", "body"); f.add(P("hdl_zip"), "body"); wear(f, turned(P("hdl_collar", "gb_soft")), dict(spine_03=.8, neck=.2))
    for sh in ("gb_soft", "gb_hard"): f.add(P("hdl_pocket", sh), "piece"); f.add(P("hdl_pocket", sh, left=True), "piece")
    wear(f, P("hdl_ring"), dict(spine_03=1.)); wear(f, P("hdl_ring", "gb_soft"), dict(spine_03=1.)); f.add(tuck(over_nose(f, P("hdl_gaiter", "gb_soft")), 1.572, .016), "body"); [f.add(P("hdl_cap", sh), "head", keep=1.5) for sh in ("gb_soft", "gb_hard")]; f.add(P("hdl_set"), "head", keep=1.3)
    wear(f, P("hdl_sleeve", "gb_soft", left=True), dict(forearm_l=1.)); wear(f, P("hdl_buckle", left=True), dict(forearm_l=1.)); wear(f, P("hdl_sleeve2", "gb_soft", left=True), dict(upperarm_l=1.)); wear(f, P("hdl_pouch", "gb_soft"), dict(pelvis=1.)); wear(f, P("hdl_leash"), dict(pelvis=1.))
    press(f, "hdl_vest", "hdl_pouch", part="shirt", gap=.005, reach=.06); press(f, "hdl_gaiter", part="hood", gap=.004, reach=.04); press(f, "hdl_gaiter", part="face", gap=.004, reach=.04, only=lambda x, y, z: z < 1.665); hide(f); slim(f, 14000, True); shade(f); f.patch("liq", at=(-.092, .17, 1.352), size=.076, weights="piece"); f.led(at=(-.118, .02, 1.70), weights="head", out=(-.75, .66, 0)); levels(f, deep=.0025)


# ================================================================ Marksman
def marksman_a(f):
    sheets(); import ghillie; ol = (.040, .039, .022); f.base(shirt=mat("gb_mrk_shirt", "chr_shirt", tint=ol), trousers=mat("gb_mrk_trousers", "chr_trousers", tint=(.036, .032, .020)), glove=mat("gb_mrk_glove", "chr_gloves", tint=(.040, .038, .024), tint_from="off"), boot=mat("gb_mrk_boot", "chr_boots", tint=(.045, .034, .022), tint_from="off"), sole=mat("gb_mrk_boot"), hood=mat("gb_mrk_balaclava", "chr_balaclava", tint=(.020, .021, .014), tint_from="off"), face=mat("gb_mrk_face", "chr_skin", tint=(.30, .27, .20)))
    ghillie.suit(f); hide(f); slim(f, 15000, True); f.patch("liq", at=(-.10, .16, 1.33), size=.085, weights="piece"); f.led(at=ghillie.LIGHT, weights="head", out=(-.25, 1, .12)); levels(f, 15000, 6000, 2100)


def dyes(own, *others):
    """The clothes as they are, and the factors that turn shirt and trousers into the other colors (linear)."""
    return [[1, 1, 1]] + [[round(a / b, 3) for a, b in zip(o, own)] for o in others]


# Only shirt and trousers take the color of the single person (the Marksman: net and leaves); armor, leather, boots, gloves, prints and the patch keep theirs. No rust: the patch has to stand out.
# 4 or 6 colors, never 5: characters_gear.cpp takes number (pick * 5 + pick / 7) % count, and with 5 of them seven people in a row would wear the same.
LOOKS = {
    "heavy_a": dict(type="heavy", build=heavy_a, girth=1.25, scale=[1.03, 1.06], tints=dyes((.045, .043, .041), (.052, .061, .084), (.074, .078, .042), (.098, .096, .094))),
    "handler_a": dict(type="handler", build=handler_a, girth=1.05, scale=[.98, 1.02], tints=dyes((.115, .108, .092), (.069, .081, .104), (.100, .112, .052), (.068, .070, .076))),
    "marksman_a": dict(type="marksman", build=marksman_a, girth=1.05, scale=[.97, 1.01], tints=[[1, 1, 1], [1.38, .90, .55], [1.28, 1.12, .66], [.66, .90, .84]]),      # summer, autumn, dry grass, evergreen
    "juggernaut_a": dict(type="juggernaut", build=juggernaut_a, girth=1.35, scale=[1.10, 1.12], tints=[[1, 1, 1]]),
    "riot_a": dict(type="riot", build=riot_a, girth=1.12, scale=[1.0, 1.04], tints=dyes((.054, .063, .084), (.076, .082, .046), (.104, .106, .112), (.118, .098, .066), (.046, .046, .050), (.066, .080, .106))),
}

"""Black Friday - shared tools for everybody who dresses people (gear_a, gear_b, gear_players). Runs inside Blender, started by gear_fit.py.

A look is a function that gets a Fit and puts things on the base person. In your own file gear_<a|b|p>_<anything>.py:

    from gear_common import *
    def riot_a(f):
        f.base(shirt=mat("gb_shirt_navy", "chr_shirt", tint=(.03, .04, .06)), trousers=mat("gb_trousers_navy", "chr_trousers", tint=(.03, .035, .05)))      # parts you leave out keep their usual look, part=None drops one
        vest = ...any mesh object, modelled around the person in bind pose (A-pose, Z up, facing +Y, meters)...
        f.add(vest)                                   # bends like the clothes below it (weights copied from the body)
        f.add(pouch, "piece")                         # stays stiff, but follows the place where it sits (every loose piece for itself)
        f.add(helmet, "head")                         # hangs on one bone
        f.patch("liq", at=(.0, .15, 1.36), size=.085)          # velcro patch, laid on whatever is below that place
        f.led(at=(-.145, .03, 1.49))                  # the small red light every enemy has; also makes the socket `led`
    LOOKS = {"riot_a": dict(type="riot", build=riot_a, girth=1.05, scale=[.98, 1.03], tints=[[1, 1, 1], [.8, .85, .9]])}

Then:   python3 art/characters/gear_fit.py riot_a --show        -> data/mesh/fit_riot_a.bfm, your materials, its line in data/outfits.json, pictures

Material names start with ga_, gb_ or gp_ and end up in data/materials/gear_a.json, gear_b.json, gear_p.json. Endings that mean something to the game:
*_led and *_strip glow, *_lens glows while the lamp is on, *_visor is glass.
"""
import fcntl, json, math, os, sys, time
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); DATA = os.path.join(ROOT, "data"); TEX = os.path.join(ROOT, "art", "out", "tex")
for _p in (os.path.join(HERE, "..", "lib"), HERE):
    if _p not in sys.path: sys.path.insert(0, _p)
import base_rig as R, base_weights as BW
import bpy, bmesh
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree
import bfexport as bx, base_build as BB
SRC = BB.SRC; V3 = lambda *a: np.array(a, float)
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)


# ================================================================ materials
_MATS = {}
def _file(name): return {"ga": "gear_a", "gb": "gear_b", "gp": "gear_p"}[name[:2]]


def known_materials():
    d = {}
    for f in sorted(os.listdir(f"{DATA}/materials")):
        if f.endswith(".json"):
            try: d.update(json.load(open(f"{DATA}/materials/{f}")))
            except Exception as e: print("[gear] skipped", f, e)
    return d


def mat(name, like=None, **kw):
    """Your own material: a copy of `like` with other values, e.g. mat("ga_shirt_olive", "chr_shirt", tint=(.08, .09, .05)). Returns the name."""
    if like is None and not kw and name in _MATS: return name
    base = dict(_MATS.get(like) or known_materials().get(like) or {}) if like else {}
    if like and not base: print(f"[gear] material {like} is unknown, {name} starts empty")
    base.update({k: ([round(float(x), 4) for x in v] if isinstance(v, (tuple, list, np.ndarray)) else v) for k, v in kw.items()}); _MATS[name] = base; return name


def _locked(path, change):
    """Read, change and write a shared json file; several artists may do it at the same time."""
    os.makedirs(os.path.dirname(path), exist_ok=True); os.makedirs(os.path.dirname(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_json.lock"))), exist_ok=True); lk = open(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_json.lock")), "w"); fcntl.flock(lk, fcntl.LOCK_EX)
    try: d = json.load(open(path)) if os.path.exists(path) else {}
    except Exception as e: raise SystemExit(f"[gear] {path} cannot be read, repair it first: {e}")
    text = change(d); tmp = path + f".{os.getpid()}"; open(tmp, "w").write(text); os.replace(tmp, path); fcntl.flock(lk, fcntl.LOCK_UN); lk.close()


def save_materials(names):
    for fn in ("gear_a", "gear_b", "gear_p"):
        new = {n: _MATS[n] for n in names if n in _MATS and _file(n) == fn}
        if new: _locked(f"{DATA}/materials/{fn}.json", lambda d: (d.update(new), "{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in sorted(d.items())) + "\n}\n")[1])


def blender_mat(name): return bpy.data.materials.get(name) or bpy.data.materials.new(name)


# ================================================================ the dressed body as a surface: things are laid on it
class Surface:
    """Closest points and rays on triangles. Everything in meters, bind pose."""
    def __init__(s, V, F): s.V = np.asarray(V, float); s.F = F; s.t = BVHTree.FromPolygons(s.V.tolist(), [tuple(int(i) for i in f) for f in F]); s.c = s.V.mean(0)
    def near(s, p):
        co, n, i, d = s.t.find_nearest(Vector(p)); return np.array(co), np.array(n), d
    def ray(s, o, d, far=1.0):
        co, n, i, l = s.t.ray_cast(Vector(o), Vector(d).normalized(), far); return (np.array(co), np.array(n), l) if co else (None, None, None)
    def signed(s, p): co, n, d = s.near(p); return d if np.dot(np.asarray(p) - co, n) >= 0 else -d


_surf = {}
def body(parts=("shirt", "trousers", "hood"), step=3):
    """Fine surface of the base clothes (both sides), good to about a millimeter."""
    k = (tuple(parts), step)
    if k not in _surf:
        Vs, Fs, n = [], [], 0
        for p in parts:
            d = BB.data(p); X, G = d["XP"], d["G"]; S = G.shape[1] - 1; g = G[:, ::step, ::step] if S % step == 0 else G; q = np.stack([g[:, :-1, :-1], g[:, :-1, 1:], g[:, 1:, 1:], g[:, 1:, :-1]], -1).reshape(-1, 4)
            for m in ((0, 1) if p in BB.PAIR else (0,)): Vs.append(X * ((-1, 1, 1) if m else (1, 1, 1))); f = (q[:, ::-1] if m else q) + n; Fs += [list(dict.fromkeys(t)) for t in f.tolist() if len(set(t)) >= 3]; n += len(X)
        _surf[k] = Surface(np.concatenate(Vs), Fs)
    return _surf[k]


def obj(name, V, F, uv=None, m=None, smooth=True):
    """Mesh object from arrays. uv: one (u, v) per point, or per face corner (faces in order)."""
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(int(i) for i in f) for f in F]); me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth)); l = me.uv_layers.new(name="UVMap")
    if uv is not None:
        uv = np.asarray(uv, np.float32)
        if len(uv) == len(me.vertices) != len(me.loops): li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); uv = uv[li]
        l.data.foreach_set("uv", uv.reshape(-1))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if m: me.materials.append(blender_mat(m))
    me.update(); return ob


def points(ob): a = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", a); return a.reshape(-1, 3).astype(float)
def set_points(ob, P): ob.data.vertices.foreach_set("co", np.asarray(P, np.float32).reshape(-1)); ob.data.update()


def apply_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); old = ob.data; ob.modifiers.clear(); ob.data = me; bpy.data.meshes.remove(old); return ob


def vertex_colors(ob, dirt=0., wet=0., ao=1.):
    """Per point: ao (1 = open), dirt (0..1: dark, rough), wet (0..1: where rain sits, counts together with "wet" of the material). Numbers or arrays."""
    n = len(ob.data.vertices); c = ob.data.color_attributes.get("Col") or ob.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); C = np.ones((n, 4), np.float32); C[:, 0] = ao; C[:, 1] = dirt; C[:, 2] = wet
    # Blender stores byte colors as sRGB and hands out linear numbers again, so values survive as they are
    c.data.foreach_set("color", C.reshape(-1)); return ob


def join(obs, name=None):
    obs = [o for o in obs if o]; bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    if name: obs[0].name = name
    return obs[0]


def islands(ob):
    """Number of the loose piece for every point."""
    n = len(ob.data.vertices); e = np.empty(len(ob.data.edges) * 2, np.int32); ob.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); lab = np.arange(n)
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]) if len(e) else lab[:0]; new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
        if (new == lab).all(): break
        lab = new
    return np.unique(lab, return_inverse=True)[1]


# ================================================================ simple shapes
def shell(parts, keep, off=.012, thick=.004, name="shell", m=None, smooth_it=0):
    """A layer over the base clothes: copies the faces of `parts` whose centre satisfies keep(x, y, z), lifts them by off and gives them thickness."""
    fr = np.load(f"{SRC}/frames.npz"); Vs, Fs, Us, n = [], [], [], 0
    for p in parts: v, f, u = fr[f"{p}_V"].astype(float), fr[f"{p}_F"], fr[f"{p}_uv"]; c = v[f].mean(1); k = np.array([bool(keep(*x)) for x in c]); Vs.append(v); Fs.append(f[k] + n); Us.append(u[k]); n += len(v)
    ob = obj(name, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Us).reshape(-1, 2), m); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.normal_update()
    for _ in range(smooth_it): bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update(); P = [(v, v.co + v.normal * off) for v in bm.verts]
    for v, c in P: v.co = c
    bm.to_mesh(ob.data); bm.free()
    if thick: s = ob.modifiers.new("t", "SOLIDIFY"); s.thickness = thick; s.offset = 1; s.use_rim = True; apply_modifiers(ob)
    return ob


def box(center, size, rot=None, bevel=0., seg=1, name="box", m=None):
    """Box with rounded edges; rot = 3x3 matrix or None."""
    bpy.ops.mesh.primitive_cube_add(size=1); ob = bpy.context.object; ob.name = name; ob.data.transform(Matrix.Diagonal((*size, 1)))
    if bevel: b = ob.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"; apply_modifiers(ob)
    ob.data.transform(Matrix.Translation(center) @ (Matrix(np.asarray(rot).tolist()).to_4x4() if rot is not None else Matrix())); ob.data.polygons.foreach_set("use_smooth", np.ones(len(ob.data.polygons), bool))
    if m: ob.data.materials.clear(); ob.data.materials.append(blender_mat(m))
    return ob


def frame_on(p, n, up=(0, 0, 1)):
    """3x3 matrix for something that lies on a surface: X to the right, Y out of the surface, Z up."""
    n = unit(n); u = unit(np.asarray(up, float) - n * np.dot(n, up)); return np.stack([np.cross(n, u), n, u], 1)


# ================================================================ a look
LIGHT = {"trousers": 2304, "shirt": 2600, "glove": 950, "boot": 562, "sole": 152, "face": 372, "eye": 98, "hood": 1240}
def light_frames():
    """The base person with 10 k instead of 14 k triangles, for looks with a lot of gear on top. Reduced from the fine surface like the usual one, so seams and folds stay where they are; made again when the base person changes."""
    p, src = f"{HERE}/gear_src/base_light.npz", f"{SRC}/frames.npz"; fresh = lambda: os.path.exists(p) and os.path.getmtime(p) > os.path.getmtime(src)
    if not fresh():
        os.makedirs(os.path.dirname(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_light.lock"))), exist_ok=True); lk = open(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_light.lock")), "w"); fcntl.flock(lk, fcntl.LOCK_EX)
        if not fresh():
            t0 = time.time(); keep = dict(BB.TARGET); BB.TARGET.update(LIGHT); out = {}
            for n in BB.PARTS: d = BB.data(n); old = d.pop("low", None); V, F, uv = BB.low_mesh(n); out.update({f"{n}_V": V.astype(np.float32), f"{n}_F": F, f"{n}_uv": uv.astype(np.float32)}); d.pop("low", None); d.update(low=old) if old is not None else None
            BB.TARGET.update(keep); np.savez_compressed(p + ".tmp.npz", **out); os.replace(p + ".tmp.npz", p); print(f"[gear] light base person: {({n: len(out[f'{n}_F']) for n in BB.PARTS})}, {time.time() - t0:.0f} s", flush=True)
        fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    return np.load(p)


def shoulders(P, W):
    """The slope of the shoulder belongs to the chest and the collar bone, not to the neck: otherwise straps, collars and yokes swing along whenever somebody turns his head."""
    x = np.abs(P[:, 0]); t = np.clip((x - .056) / .044, 0, 1); t = t * t * (3 - 2 * t) * np.clip((1.62 - P[:, 2]) / .05, 0, 1); W = np.array(W, float); n, h, s3 = BW.IX["neck"], BW.IX["head"], BW.IX["spine_03"]; m = (W[:, n] + W[:, h]) * t; W[:, n] *= 1 - t; W[:, h] *= 1 - t; k = np.clip((x - .07) / .10, 0, .6); W[:, s3] += m * (1 - k)
    for side in ("r", "l"): W[:, BW.IX["clavicle_" + side]] += m * k * ((P[:, 0] > 0) == (side == "r"))
    return W


def round_shoulders(P, W, F, rounds=9, most=.020):
    """Arms bent down from the rest pose leave a hard corner at the top of the sleeve. This looks at the clothes in the poses people mostly have (base_src/poses.npz), eases the corner there and carries the change back to the rest pose. Only the outside of the shoulder, along the surface normal."""
    f = f"{SRC}/poses.npz"
    if not os.path.exists(f): return P
    d = np.load(f); F = np.array([(q[0], q[i], q[i + 1]) for q in F for i in range(1, len(q) - 1)]); key = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].reshape(-1); n = key.max() + 1; cnt = np.bincount(key, minlength=n)[:, None]; low = lambda A: np.stack([np.bincount(key, A[:, k], n) for k in range(A.shape[1])], 1) / cnt; p, w = low(P), low(BW.four(W)); f = key[F]; e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]; deg = np.maximum(np.bincount(e.reshape(-1), minlength=n), 1)[:, None]; mask = np.zeros(n); side = np.sign(p[:, 0])
    j, a, u = V3(.178, -.025, 1.45), unit(V3(1, 0, -1)), unit(V3(1, 0, 1)); r = p * np.array([1, 1, 1]) * np.stack([np.where(side == 0, 1, side), np.ones(n), np.ones(n)], 1) - j; mask = np.exp(-((r @ a - .012) / .078) ** 2) * np.clip((r @ u) / .035, 0, 1); mask[mask < .03] = 0
    if not mask.any(): return P
    out = np.zeros_like(p); tot = 0.
    for K, k in zip(d["K"], d["w"]):
        T = np.einsum("nb,bij->nij", w, K); Q0 = np.einsum("nij,nj->ni", T[:, :3, :3], p) + T[:, :3, 3]; Q = Q0.copy()
        for _ in range(rounds):
            fn = np.cross(Q[f[:, 1]] - Q[f[:, 0]], Q[f[:, 2]] - Q[f[:, 0]]); N = np.stack([sum(np.bincount(f[:, c], fn[:, x], n) for c in range(3)) for x in range(3)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; L = np.stack([np.bincount(e[:, 0], Q[e[:, 1], x], n) + np.bincount(e[:, 1], Q[e[:, 0], x], n) for x in range(3)], 1) / deg - Q; Q = Q + (.5 * mask * (L * N).sum(1))[:, None] * N
        D = Q - Q0; l = np.linalg.norm(D, axis=1, keepdims=True) + 1e-12; D *= np.minimum(1, most / l); out += k * np.linalg.solve(T[:, :3, :3], D[..., None])[..., 0]; tot += k
    return P + (out / tot)[key]


class Fit:
    """One person being dressed."""
    PARTS = ("trousers", "shirt", "glove", "boot", "sole", "face", "eye", "hood")

    def __init__(s, name):
        s.name = name; s.arm = R.build_armature(); s.car = BW.Carrier.load(); s.items = []; s.sock = {}; s.budget = (14000, 5000, 1400); s.dist = (10., 25., 1e9)

    # ------------------------------------------------ parts
    def base(s, light=(), **which):
        """The base clothes. part=None leaves it out, part="material name" gives it another material. light=True (or some part names) takes the version with fewer triangles: use it when a look is above 14 k, everything else would be thinned out."""
        full = np.load(f"{SRC}/frames.npz"); few = light_frames() if light else None
        for p in s.PARTS:
            m = which.get(p, BB.PARTS[p]); fr = few if light is True or (light and p in light) else full
            if m is None: continue
            for side in ((0, 1) if p in BB.PAIR else (0,)):
                ob = BB.make(p + ("_l" if side else ""), fr[f"{p}_V"], fr[f"{p}_F"], fr[f"{p}_uv"].astype(float), m, bool(side)); P = points(ob); vertex_colors(ob, dirt=BB.dirt(p, P)); s.add(ob, "head" if p in ("face", "eye") else "body", base=True, sleeves=p == "shirt")
        return s

    def add(s, ob, weights="body", keep=1., base=False, sleeves=False):
        """weights: "body" (bends like the clothes below), "piece" (every loose piece stiff), the name of a bone, or your own array (points x bones, order R.NAMES). keep: how much of its detail survives in the far levels (2 = twice as much as others, 0 = gone from level 1 on). sleeves=True: clothes with sleeves, their shoulders are rounded for hanging arms."""
        if ob.modifiers: apply_modifiers(ob)
        ob.data.transform(ob.matrix_world); ob.matrix_world = Matrix(); P = points(ob)
        named = weights if isinstance(weights, str) else ""
        if named == "body": W = shoulders(P, s.car.at(P))
        elif named == "piece": lab = islands(ob); C = np.stack([np.bincount(lab, P[:, k]) for k in range(3)], 1) / np.bincount(lab)[:, None]; W = shoulders(C, s.car.at(C))[lab]
        elif named: W = np.zeros((len(P), len(R.NAMES))); W[:, BW.IX[named]] = 1
        else: W = np.asarray(weights, float)
        if sleeves: set_points(ob, round_shoulders(P, W, [tuple(p.vertices) for p in ob.data.polygons]))
        ob.vertex_groups.clear(); BW.set_groups(ob, BW.four(W)); BW.bind(ob, s.arm)
        if not ob.data.color_attributes.get("Col"): vertex_colors(ob)
        s.items.append(dict(ob=ob, keep=keep, base=base)); return ob

    def surface(s, skip_base=False):
        """Everything worn so far as one surface: put pouches on the vest, patches on the pouches."""
        Vs, Fs, n = [], [], 0
        for it in s.items:
            if skip_base and it["base"]: continue
            P = points(it["ob"]); Vs.append(P); Fs += [[i + n for i in p.vertices] for p in it["ob"].data.polygons]; n += len(P)
        return Surface(np.concatenate(Vs), Fs)

    def bone_at(s, p): return R.NAMES[int(np.argmax(s.car.at(np.asarray(p, float)[None])[0]))]

    def socket(s, name, at, bone=None, fwd=(0, 1, 0), up=(0, 0, 1)):
        """Attach point for the game; fwd becomes its forward direction."""
        f_ = unit(fwd); r = unit(np.cross(f_, up)); u = np.cross(r, f_); M = Matrix(((r[0], f_[0], u[0], at[0]), (r[1], f_[1], u[1], at[1]), (r[2], f_[2], u[2], at[2]), (0, 0, 0, 1))); e = bpy.data.objects.new("SOCKET_" + name, None); bpy.context.scene.collection.objects.link(e); e.matrix_world = M; s.sock[name] = (e, bone or s.bone_at(at))

    # ------------------------------------------------ what every enemy wears
    def led(s, at=(-.150, .010, 1.500), weights="piece", out=None):
        """Small dim red light, its housing sits on whatever is below `at` (or looks along `out`)."""
        c, n, _ = s.surface().near(at); n = unit(out) if out is not None else n; F = frame_on(c, n); case = box(c + n * .0045, (.030, .011, .017), F, .0025, 1, "led_case", mat("ga_led_case", tint=(.012, .012, .013), tint_from="off", rough=.45, metal=0., surface="plastic")); lens = box(c + n * .0105, (.018, .005, .008), F, .0018, 1, "led", mat("ga_led", tint=(.10, .004, .003), rough=.25, metal=0., emissive_color=(1., .035, .014), emissive_scale=9., tint_from="off", surface="glass"))
        s.add(case, weights, keep=.6); s.add(lens, weights, keep=3); s.socket("led", c + n * .014, fwd=n)

    def patch(s, kind="liq", at=(0, .16, 1.36), size=.085, up=(0, 0, 1), weights="piece", out=None):
        """Velcro patch laid on what is below `at`: "liq" (rust rectangle, size = its width, 3:2) or "player" (dark red square)."""
        surf = s.surface(); at = V3(*at); c, n, d = surf.near(at); n = unit(out) if out is not None else unit(at - c) if d > .03 else n; w, h = (size, size / 1.5) if kind == "liq" else (size, size); nx, nz = 6, 4; uv = []
        for _ in range(3):                                                                         # cloth has folds, a patch is stiff: it lies in the average plane of what is below it
            F = frame_on(c, n, up); hit = [surf.ray(c + F[:, 0] * a * w + F[:, 2] * b * h + n * .06, -n, .14) for a in np.linspace(-.5, .5, 7) for b in np.linspace(-.5, .5, 5)]; q = np.array([x[0] for x in hit if x[0] is not None])
            if len(q) < 12: break
            c = c + n * np.dot(q.mean(0) - c, n); A = np.c_[(q - c) @ F[:, 0], (q - c) @ F[:, 2], np.ones(len(q))]; g = np.linalg.lstsq(A, (q - c) @ n, rcond=None)[0]; n = unit(n - F[:, 0] * np.clip(g[0], -.5, .5) - F[:, 2] * np.clip(g[1], -.5, .5))
        F = frame_on(c, n, up); dev = np.zeros((nz + 1, nx + 1)); flat = np.zeros((nz + 1, nx + 1, 3))
        for j in range(nz + 1):
            for i in range(nx + 1):
                q = c + F[:, 0] * (i / nx - .5) * w + F[:, 2] * (j / nz - .5) * h; flat[j, i] = q; l = surf.ray(q + n * .05, -n, .12)[2]; dev[j, i] = np.clip(.05 - l, -.02, .02) if l is not None else 0.
                uv.append(((i / nx) * (.6 if kind == "liq" else .4) + (0 if kind == "liq" else .6), j / nz * .8))
        soft = dev.copy()
        for _ in range(6): e = np.pad(soft, 1, "edge"); soft = .5 * soft + .125 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:])
        soft += np.percentile(dev - soft, 92); P = (flat + n * (soft + .0022)[..., None]).reshape(-1, 3)
        P = np.array(P); f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]; ob = obj("patch", P, [q[::-1] for q in f], np.array(uv), mat("ga_patch", albedo="tex/gear_patch_a", normal="tex/gear_patch_n", orm="tex/gear_patch_orm", tint=(1, 1, 1), tint_from="off", rough=1., metal=1., sheen=.1, surface="cloth"))
        nn = np.array([p.normal for p in ob.data.polygons]).mean(0)
        if np.dot(nn, n) < 0: ob.data.flip_normals()
        t = ob.modifiers.new("t", "SOLIDIFY"); t.thickness = .0022; t.offset = -1; s.add(ob, weights, keep=1.5); return ob

    # ------------------------------------------------ layers
    def tuck(s, inner, outer, gap=.004, reach=.06, only=None):
        """Presses the points of `inner` that stick out of `outer` (an object, a list of objects or a Surface) back under it, so that a shirt never comes through a vest. Looked up along the inner layer's own normals;
        if the outer layer has a lining, the point goes `gap` below the lining, otherwise `gap` below its outside. only limits the area: a function of (x, y, z) or one True/False per point."""
        o = outer if isinstance(outer, Surface) else (lambda L: Surface(np.concatenate([points(q) for q in L]), [[i + k for i in p.vertices] for q, k in zip(L, np.cumsum([0] + [len(q.data.vertices) for q in L])) for p in q.data.polygons]))(outer if isinstance(outer, (list, tuple)) else [outer]); P = points(inner); n = 0; me = inner.data; N = np.empty(len(P) * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3).astype(float); E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
        for _ in range(3): Q = N.copy(); np.add.at(Q, E[:, 0], N[E[:, 1]]); np.add.at(Q, E[:, 1], N[E[:, 0]]); N = Q / (np.linalg.norm(Q, axis=1, keepdims=True) + 1e-12)
        far = reach + min(reach, .045)
        ok = np.ones(len(P), bool) if only is None else np.array([bool(only(*p)) for p in P]) if callable(only) else np.asarray(only, bool)
        for i, p in enumerate(P):
            if not ok[i]: continue
            d = Vector(-N[i]); pos = Vector(p + N[i] * reach); t = 0.; top = low = None
            while t < far:
                co, no, _, l = o.t.ray_cast(pos, d, far - t)
                if co is None: break
                t += l; out = no.dot(d) < 0
                if top is None:
                    if not out: break                                                              # starts below the layer: nothing sticks out here
                    top = low = t
                else:
                    if not out and t - top < .030: low = t
                    break
                pos = co + d * 1e-4; t += 1e-4
            if top is not None and low + gap > reach: P[i] = p - N[i] * (low + gap - reach); n += 1
        set_points(inner, P); return n

    def thin(s, ob, share):
        """Fewer triangles for a smooth piece of cloth, before other things are fitted to it."""
        d = ob.modifiers.new("d", "DECIMATE"); d.ratio = share; ob.modifiers.move(len(ob.modifiers) - 1, 0); bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier="d"); return ob

    def clear(s, outer, inner, gap=.004, axis=(0, -.012), only=None, most=.035):
        """The other way round: widens `outer` (a hood) until it runs `gap` above `inner` (goggles, ear cups), measured from an upright axis through the head."""
        L = inner if isinstance(inner, (list, tuple)) else [inner]; t = Surface(np.concatenate([points(q) for q in L]), [[i + k for i in p.vertices] for q, k in zip(L, np.cumsum([0] + [len(q.data.vertices) for q in L])) for p in q.data.polygons]); P = points(outer); a = np.array((*axis, 0.)); D = (P - a) * (1, 1, 0); r = np.linalg.norm(D, axis=1); D /= r[:, None] + 1e-9; add = np.zeros(len(P))
        for i, p in enumerate(P):
            if only and not only(*p): continue
            far = 0.
            for dz in (-.006, 0., .006): h = t.ray(a + (0, 0, p[2] + dz) + D[i] * .35, -D[i], .35)[2]; far = max(far, .35 - h) if h is not None else far
            if far and r[i] < far + gap: add[i] = min(most, far + gap - r[i])
        E = np.empty(len(outer.data.edges) * 2, np.int32); outer.data.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); k = np.maximum(np.bincount(E.reshape(-1), minlength=len(P)), 1); full = add.copy()
        for _ in range(4): q = np.zeros(len(P)); np.add.at(q, E[:, 0], add[E[:, 1]]); np.add.at(q, E[:, 1], add[E[:, 0]]); add = np.maximum(full, .5 * add + .5 * q / k)
        set_points(outer, P + D * add[:, None]); return int((full > 0).sum())

    def lining(s, ob, m=None, share=.4, off=.0035, center=(0, -.012), keep=.6, only=None):
        """The inside of a hood or a collar one can look into: the outer faces of `ob` once more, turned around, a little further in and with fewer triangles."""
        o = ob.copy(); o.data = ob.data.copy(); o.name = "lining"; o.modifiers.clear(); o.vertex_groups.clear(); o.parent = None; bpy.context.scene.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); bad = [f for f in bm.faces if f.normal.x * (f.calc_center_median().x - center[0]) + f.normal.y * (f.calc_center_median().y - center[1]) < -.002 or (only and not only(*f.calc_center_median()))]
        bmesh.ops.delete(bm, geom=bad, context="FACES"); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4); bm.normal_update(); V = [(v, v.co - v.normal * off) for v in bm.verts]
        for v, c in V: v.co = c
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); d = o.modifiers.new("d", "DECIMATE"); d.ratio = share; apply_modifiers(o); vertex_colors(o, dirt=.08)
        if m: o.data.materials.clear(); o.data.materials.append(blender_mat(m))
        return s.add(o, "body", keep=keep)

    # ------------------------------------------------ what lies under something else
    def _weights(s, ob):
        n = len(ob.data.vertices); W = np.zeros((n, len(R.NAMES)), np.float32); ix = {g.index: BW.IX[g.name] for g in ob.vertex_groups if g.name in BW.IX}
        for v in ob.data.vertices:
            for g in v.groups:
                if g.group in ix: W[v.index, ix[g.group]] = g.weight
        return W

    def _cover(s, obs):
        """All faces of these objects as a tree, with the mean bone weights of every face: what does not move along (an arm in front of the chest) covers nothing."""
        Vs, Fs, Ws, n = [], [], [], 0
        for ob in obs: P = points(ob); W = s._weights(ob); F = [tuple(p.vertices) for p in ob.data.polygons]; Vs.append(P); Fs += [tuple(i + n for i in f) for f in F]; Ws.append(np.array([W[list(f)].mean(0) for f in F]).reshape(-1, W.shape[1])); n += len(P)
        return (BVHTree.FromPolygons(np.concatenate(Vs).tolist(), Fs), np.concatenate(Ws)) if n else (None, None)

    def hide(s, *names, reach=.06, ring=1, by=None):
        """Removes the faces of these items (parts of the base by name: "hood", "shirt" ..., or your objects) that lie under the rest and can never be seen: from every corner five rays outward must all hit cover within reach, and the cover must hang on the same bones.
        ring = rows of faces kept at the edge as a reserve for movement. by = only these objects count as cover. Call it after everything is on."""
        gone = 0
        for it in list(s.items):
            ob = it["ob"]; nm = ob.name.split(".")[0].removesuffix("_l")
            if not (ob in names or nm in names): continue
            t, FW = s._cover(by if by else [i["ob"] for i in s.items if i["ob"] is not ob])
            if not t: continue
            W = s._weights(ob); bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update(); bm.faces.ensure_lookup_table()
            def covered(c, n, w):
                """0 = open, 1 = something lies straight above it, 2 = and all around as well."""
                n = n.normalized(); u = n.orthogonal().normalized(); v = n.cross(u); o = c + n * .0004; k = 0
                for d in (n, (n + u * .75).normalized(), (n - u * .75).normalized(), (n + v * .75).normalized(), (n - v * .75).normalized()):
                    h = t.ray_cast(o, d, reach); ok = h[0] is not None and np.minimum(w, FW[h[2]]).sum() >= .5
                    if not ok and d is n: return 0
                    k += ok
                return 2 if k == 5 else 1
            v_ok = {v.index: covered(v.co, v.normal, W[v.index]) for v in bm.verts}; c_ok = {f.index: covered(f.calc_center_median(), f.normal, W[[v.index for v in f.verts]].mean(0)) for f in bm.faces}; bad = {f.index for f in bm.faces if c_ok[f.index] == 2 and all(v_ok[v.index] == 2 for v in f.verts)}
            for _ in range(4): bad |= {f.index for f in bm.faces if f.index not in bad and c_ok[f.index] and all(v_ok[v.index] for v in f.verts) and sum(any(g.index in bad for g in e.link_faces) for e in f.edges) >= 2}      # single faces under a fold of the cover: closed in from two sides
            if bad:                                                                                  # whatever somebody can look at through an opening stays
                all_ = s._cover([i["ob"] for i in s.items])[0]; fan = [Vector((np.sin(q) * np.cos(a), np.cos(q) * np.cos(a), np.sin(a))) for a in np.radians((-60, -35, -12, 12, 35, 60)) for q in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
                def seen(f_): n = f_.normal; return any(d.dot(n) > .12 and all_.ray_cast(c + n * .0008, d, 1.5)[0] is None for c in (f_.calc_center_median(), *((f_.calc_center_median() + v.co * 2) / 3 for v in f_.verts)) for d in fan)
                bad = {i for i in bad if not seen(bm.faces[i])}
            for _ in range(ring): bad = {i for i in bad if all(g.index in bad for v in bm.faces[i].verts for g in v.link_faces)}
            gone += sum(len(bm.faces[i].verts) - 2 for i in bad); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in bad], context="FACES"); bm.to_mesh(ob.data); bm.free(); ob.data.update()
            if not len(ob.data.polygons): s.items.remove(it)
        print(f"[gear] {s.name}: {gone} hidden triangles removed", flush=True); return s

    def ao(s, dist=.09, rays=20, power=.9, floor=.12, skip=()):
        """Soft shadow where one thing lies close to another (collar on neck, vest on shirt, brim over the eyes), into the vertex color. Things do not shade themselves: that is in their textures."""
        r = np.random.RandomState(7); k = np.arange(rays) + .5; z = np.sqrt(1 - k / rays * .97); a = k * 2.39996; D = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1)
        for it in s.items:
            ob = it["ob"]
            if ob in skip or any(m and m.name.endswith(("_led", "_lens", "_strip")) for m in ob.data.materials): continue
            t, FW = s._cover([i["ob"] for i in s.items if i["ob"] is not ob]); SW = s._weights(ob); me = ob.data; n = len(me.vertices); N = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3).astype(float); P = points(ob); out = np.ones(n)
            for i in range(n):
                nn = N[i] / (np.linalg.norm(N[i]) + 1e-12); u = np.cross(nn, (1, 0, 0) if abs(nn[0]) < .8 else (0, 1, 0)); u /= np.linalg.norm(u) + 1e-12; w = np.cross(nn, u); W = D[:, :1] * u + D[:, 1:2] * w + D[:, 2:] * nn; o = Vector(P[i] + nn * .0012); occ = 0.
                for d in W: h = t.ray_cast(o, Vector(d), dist); occ += (1 - h[3] / dist) ** .7 * min(1., 1.6 * float(np.minimum(SW[i], FW[h[2]]).sum())) if h[0] is not None else 0.
                out[i] = max(floor, 1 - occ / rays) ** power
            c = me.color_attributes.get("Col")
            if not c: vertex_colors(ob); c = me.color_attributes["Col"]
            C = np.empty(n * 4, np.float32); c.data.foreach_get("color", C); C = C.reshape(-1, 4); C[:, 0] *= out; c.data.foreach_set("color", C.reshape(-1))
        return s

    # ------------------------------------------------ finish
    def export(s):
        top = max(points(i["ob"])[:, 2].max() for i in s.items)
        if "head_top" not in s.sock: s.socket("head_top", (0, -.01, top), "head")
        tris = lambda ob: sum(len(p.vertices) - 2 for p in ob.data.polygons); n = [tris(i["ob"]) for i in s.items]; full = sum(n); lods = []
        for L, (b, d) in enumerate(zip(s.budget, s.dist)):
            if full > b: b *= .992                                                                     # the reduction of a single piece never hits its number exactly
            k = np.array([0. if i["keep"] <= 0 and L else i["keep"] if L else 4. if i["base"] or m < 170 else 1. for i, m in zip(s.items, n)]);          # at the first level the body and small things keep their triangles, big smooth gear gives way
            r = np.minimum(1., k * b / max(1., float(np.dot(n, k)))) if L or full > b else np.full(len(n), 1.)
            for _ in range(6):                                                                        # share what small things did not need among the others
                if (L or full > b) and np.dot(n, r) < b * .98: free = (r < 1) & (k > 0); r[free] = np.minimum(1., r[free] * (1 + (b - np.dot(n, r)) / max(1., np.dot(np.array(n)[free], r[free]))))
            lods.append(([(i["ob"], float(x)) for i, x in zip(s.items, r) if x > 0], d))
        names = sorted({m.name for i in s.items for m in i["ob"].data.materials if m}); save_materials(names)
        write_mesh(lods, "fit_" + s.name, s.arm, s.sock); print(f"[gear] {s.name}: {full} triangles, {len(names)} materials", flush=True); return full


def reduced(o, ratio, arm, level):
    """The mesh with this share of its triangles. At the first levels the folded edges (hems, cuffs, collars, rims) stay where they are: a missing corner there would be seen as a tear."""
    if ratio >= .999 or level > 1: return bx._eval_mesh(o, ratio, arm)
    if "bx_hold" not in o.vertex_groups:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); c = math.radians(105); hold = {v.index for e in bm.edges if len(e.link_faces) != 2 or e.calc_face_angle(0.) > c for v in e.verts}; bm.free(); g = o.vertex_groups.new(name="bx_hold"); g.add([v.index for v in o.data.vertices if v.index not in hold], 1., "REPLACE")
    d = o.modifiers.new("bx_slim", "DECIMATE"); d.ratio = ratio; d.use_collapse_triangulate = True; d.vertex_group = "bx_hold"; d.vertex_group_factor = 1. if level == 0 else .35
    try:
        me = bx._eval_mesh(o, 1., arm); count = lambda m: sum(len(p.vertices) - 2 for p in m.polygons)
        if level and count(me) > 1.06 * ratio * count(o.data): bpy.data.meshes.remove(me); d.vertex_group = ""; me = bx._eval_mesh(o, 1., arm)      # too many rims (straps, buckles): from this distance the number counts
        for _ in range(0 if level else 5):                                                             # held edges leave more than asked for: take a little more from the rest
            if count(me) <= 1.005 * ratio * count(o.data): break
            bpy.data.meshes.remove(me); d.ratio *= .95; me = bx._eval_mesh(o, 1., arm)
        return me
    finally: o.modifiers.remove(d)


def write_mesh(lods, name, arm, sockets, skeleton="human"):
    """Like bfexport.export_mesh, but every detail level has its own list of (object, share of triangles to keep)."""
    import struct
    bones = {b.name: i for i, b in enumerate(bx.bone_order(arm))}; Vs, Is, lod_rec, subs = [], [], [], []; area0 = 0.; base_v = nidx = 0
    dt = [("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2), ("c", "u1", 4), ("s", "u1", 8)]
    for li, (obs, dist) in enumerate(lods):
        rows, tm = [], []
        for o, ratio in obs:
            me = reduced(o, ratio, arm, li)
            if not len(me.polygons): bpy.data.meshes.remove(me); continue
            t = bx._corners(o, me, bones); bpy.data.meshes.remove(me); area0 += t["area"] if li == 0 else 0; r = np.zeros(len(t["pos"]), dtype=dt); r["p"] = np.round(t["pos"], 6); r["n"] = bx._oct(t["nrm"].astype(np.float64)); r["t"] = bx._oct(t["tan"].astype(np.float64)); r["u0"] = np.round(t["uv0"], 6); r["c"][:, :3] = t["col"]; r["c"][:, 3] = np.where(t["sgn"] >= 0, 255, 0); r["s"] = t["skin"]; rows.append(r); tm += [t["names"][min(m, len(t["names"]) - 1)] for m in t["mats"]]
        r = np.concatenate(rows); u, inv = np.unique(r.view(np.dtype((np.void, r.dtype.itemsize))).reshape(-1), return_inverse=True); inv = inv.reshape(-1); first = np.full(len(u), len(r), np.int64); np.minimum.at(first, inv, np.arange(len(r))); order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); verts = r[first[order]]; tri = rank[inv].reshape(-1, 3); tm = np.array(tm); start = len(subs)
        for m in sorted(set(tm.tolist())):
            t = tri[tm == m] + base_v; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
            if len(t): subs.append((nidx, t.size, m)); Is.append(t.astype(np.uint32).reshape(-1)); nidx += t.size
        Vs.append(verts); base_v += len(verts); lod_rec.append((start, len(subs) - start, float(min(dist, 1e9))))
    V = np.concatenate(Vs); I = np.concatenate(Is); lo, hi = V["p"].min(0), V["p"].max(0); socks = []
    for n, (e, bone) in sockets.items():
        m = bx.C @ e.matrix_world @ bx.CI; b = bones[bone]; m = (bx.C @ arm.data.bones[bone].matrix_local @ bx.CI).inverted() @ m; q = m.to_quaternion().normalized(); socks.append((n, b, tuple(m.to_translation()), (q.x, q.y, q.z, q.w)))
    path = f"{DATA}/mesh/{name}.bfm"; tmp = f"{path}.{os.getpid()}"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<7I", 0x334D4642, 1 | 8, len(V), len(I), len(lod_rec), len(subs), len(socks))); f.write(struct.pack("<8f", *lo, *hi, area0, 0.7)); f.write(skeleton.encode()[:31].ljust(32, b"\0"))
        for a, b, d in lod_rec: f.write(struct.pack("<IIf", a, b, d))
        for a, b, m in subs: f.write(struct.pack("<II", a, b)); f.write(m.encode()[:47].ljust(48, b"\0"))
        for n, b, t, q in socks: f.write(n.encode()[:31].ljust(32, b"\0")); f.write(struct.pack("<i3f4f", b, *t, *q))
        k = np.zeros(len(V), dtype=dt[:5])
        for a in k.dtype.names: k[a] = V[a]
        f.write(k.tobytes()); f.write(V["c"].tobytes()); f.write(V["s"].tobytes()); f.write(I.tobytes())
    os.replace(tmp, path); print(f"[gear] {name}: {len(V)} points, triangles per level {[sum(c for _, c, _ in subs[a:a + n]) // 3 for a, n, _ in lod_rec]}, height {hi[1] - lo[1]:.3f} m, sockets {[(n, list(bones)[b]) for n, b, _, _ in socks]}")


def outfit_entry(name, spec):
    """Writes the line of this look into data/outfits.json."""
    e = {"mesh": "fit_" + name, **{k: spec[k] for k in ("girth", "scale", "tints") if k in spec}}
    def change(d):
        L = d.setdefault("looks", {}).setdefault(spec["type"], []); i = next((i for i, x in enumerate(L) if x.get("mesh") == e["mesh"]), None)
        if i is None: L.append(e)
        else: L[i] = e
        L.sort(key=lambda x: x["mesh"]); return "{ \"looks\": {\n" + ",\n".join(f'    "{t}": [\n' + ",\n".join("      " + json.dumps(x) for x in l) + "\n    ]" for t, l in d["looks"].items()) + "\n} }\n"
    _locked(f"{DATA}/outfits.json", change)

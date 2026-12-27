"""Black Friday - from draped street clothes to game textures. Uses the machinery of the base person (base_uv, base_sheet, base_build, base_color) on the files in gear_src/.

python3 art/characters/gear_a_street.py [first step] [last step] [street] [layers]      steps: uv draw low ao bake cook
  uv    unwrap along the seams, pack two sheets: ga_street (hoodie, hoods, jeans) and ga_layers (puffer, bandana, sneaker, beanie, bag, half mask)
  draw  seams, ribs, pockets, zippers, laces as relief and masks (gear_a_paint.py)      low  game meshes with exact normals     ao  occlusion     bake  textures     cook  data/tex
The shapes come from gear_a_cloth.py and gear_a_parts.py. gear_a_looter.py dresses people with the result (part(name) below).
"""
import importlib.util, os, subprocess, sys, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); SRC = os.path.join(HERE, "gear_src"); TMP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_a/bake")); TEX = os.path.join(ROOT, "art", "out", "tex")
if HERE not in sys.path: sys.path.insert(0, HERE)
SHEETS = {"street": ("hoodie", "hood_up", "hood_down", "jeans"), "layers": ("puffer", "bandana", "boot", "sole", "beanie", "bag", "halfmask")}; NAME = {"street": "ga_street", "layers": "ga_layers"}
DENS = {"hoodie": 1., "hood_up": 1.1, "hood_down": 1., "jeans": 1., "puffer": .80, "bandana": 1.15, "boot": 1.25, "sole": .85, "beanie": 1.3, "bag": 1.1, "halfmask": 1.5}
TARGET = {"hoodie": 3300, "hood_up": 980, "hood_down": 960, "jeans": 2850, "puffer": 4700, "bandana": 560, "boot": 600, "sole": 154, "beanie": 700, "bag": 760, "halfmask": 300}
WRAP = {"hoodie": 40, "puffer": 40, "jeans": 24, "hood_down": 40, "bandana": 32, "boot": 20, "sole": 22, "beanie": 32, "bag": 28}
_m = {}


def copy_of(name, cut=None):
    """A private copy of a base module; its settings point to gear_src."""
    if name not in _m:
        if cut: m = type(sys)("gear__" + name); m.__file__ = os.path.join(HERE, name + ".py"); sys.modules[m.__name__] = m; src = open(m.__file__).read(); assert src.rstrip().endswith(cut), name + " changed"; exec(compile(src.rstrip()[:-len(cut)], m.__file__, "exec"), m.__dict__)
        else: s = importlib.util.spec_from_file_location("gear__" + name, os.path.join(HERE, name + ".py")); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m)
        m.SRC = SRC; _m[name] = m
    return _m[name]


def build():
    m = copy_of("base_build"); m.PARTS = {p: "x" for s in SHEETS.values() for p in s}; m.PAIR = ("boot", "sole"); m.TARGET = TARGET
    if not hasattr(m, "make_"): m.make_ = m.make; m.make = lambda name, *a, **k: creased(m.make_(name, *a, **k)) if name.removesuffix("_l") in SHEETS["street"] else m.make_(name, *a, **k)
    return m


def creased(ob):
    """Turned hems and cuffs: the outside keeps its own direction up to the fold. With one common direction the last centimetre would count as looking down, and the lamps above would leave it black."""
    import bmesh, math
    b = bmesh.new(); b.from_mesh(ob.data); b.normal_update()
    for e in b.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.) > math.radians(100): e.smooth = False
    b.to_mesh(ob.data); b.free(); return ob


# ================================================================ unwrap (Blender)
def seams(U):
    def col(d, sel, c, rows=(-9, 99), mod=999): e = {**d, "Q": d["Q"][sel], "rc": d["rc"][sel]}; return U.by_col(e, c, rows, mod)
    def top(und, back):
        def f(d): g = d["grp"]; return U.label_edges(d["Q"], g) | col(d, np.isin(g, ("SR", "SL")), und) | col(d, g == "C", back, mod=40)
        return f
    def jeans(d):
        P = d["P0"]; mid = np.abs(P[:, 0]) < 2e-3; S = {(min(a, b), max(a, b)) for q in d["Q"].tolist() for a, b in zip(q, q[1:] + q[:1]) if mid[a] and mid[b]}; return S | col(d, np.isin(d["qtag"], ("leg", "turn")), 22)
    def beanie(d): t = d["qtag"]; lab = np.where(np.isin(t, ("brim", "fold")), "a", t); body = t != "crown"; return U.label_edges(d["Q"], lab) | col(d, body, 16, mod=32) | col(d, t == "knit", 0, (6, 99), 32) | col(d, t == "knit", 8, (6, 99), 32) | col(d, t == "knit", 24, (6, 99), 32)
    ring = lambda c, n: (lambda d: col(d, np.ones(len(d["Q"]), bool), c, mod=n))
    return {"hoodie": top(13, 20), "puffer": top(11, 0), "jeans": jeans, "hood_up": lambda d: U.label_edges(d["Q"], d["grp"]), "hood_down": ring(20, 40), "bandana": ring(16, 32), "beanie": beanie, "bag": lambda d: U.label_edges(d["Q"], d["qtag"]), "halfmask": lambda d: set(), "boot": U.seams_boot, "sole": U.seams_sole}


def step_uv(which):
    U = copy_of("base_uv", "main()"); S = seams(U); save = {}
    for a in SHEETS:
        parts, dens = {}, {}
        for n in SHEETS[a]:
            d = dict(np.load(f"{SRC}/{n}.npz")); uv, isl = U.unwrap(n, d, S[n]); P = d["P0"].astype(float); A3 = U.area3(P[d["Q"]]); st = np.sqrt(U.poly_area(uv) / np.maximum(A3, 1e-12)); ok = A3 > 1e-7; print(f"{n}: {isl.max() + 1} islands, stretch 5..95 %: {np.percentile(st[ok], 5):.2f}..{np.percentile(st[ok], 95):.2f}", flush=True)
            up = {"sole": lambda k, q: np.array((0, 0, 1.)) if q[..., 2].std() > .006 else np.array((0, 1., 0)), "boot": lambda k, q: np.array((0, -.75, .66)), "bag": lambda k, q: np.array((0, 0, 1.)) if q[..., 2].std() > .02 else np.array((0, -1., 0))}.get(n, lambda k, q: np.array((0, 0, 1.))); uv = U.upright(uv, isl, P, d["Q"], up); parts[n] = (uv * DENS[n], isl)
        out = U.pack(parts, .0030); tot = 0
        for n, uv in out.items(): a0, a1 = U.poly_area(parts[n][0]).sum(), U.poly_area(uv).sum(); m = np.sqrt(a0 / a1) / DENS[n]; save[f"{n}_uv"] = uv.astype(np.float32); save[f"{n}_m"] = np.float32(m); save[f"{n}_isl"] = parts[n][1]; tot += a1; print(f"  {a} {n}: {m * 1000 / 2048:.3f} mm per texel at 2048, {a1 * 100:.1f} % of the sheet", flush=True)
        print(f"{a}: {tot * 100:.0f} % used, uv {min(u.min() for u in out.values()):.3f}..{max(u.max() for u in out.values()):.3f}", flush=True)
    np.savez_compressed(f"{SRC}/uv.npz", **save)


# ================================================================ sew and paint (venv python)
def sheet(a, N=4096):
    B = copy_of("base_sheet"); B.WRAP = WRAP
    if not hasattr(B.Sheet, "_pucker"): B.Sheet._pucker = B.Sheet.pucker; B.Sheet.pucker = lambda s, *q, seed=0, **k: s._pucker(*q, seed=int(seed) % 99991, **k)      # any whole number is a good seed
    return B.Sheet(SHEETS[a], N)


def step_draw(which):
    import cv2, gear_a_paint as GP
    os.makedirs(TMP, exist_ok=True); f = f"{SRC}/puff.npz"; puff = dict(np.load(f)) if os.path.exists(f) else {}
    for a in which:
        t = time.time(); s = sheet(a); [getattr(GP, n)(s) for n in s.names]; s.finish(); np.save(f"{TMP}/{a}_h.npy", s.h); np.save(f"{TMP}/{a}_big.npy", s.big); np.savez(f"{TMP}/{a}_masks.npz", **{k: np.round(np.clip(v, 0, 1) * 255).astype(np.uint8) for k, v in s.mask.items()}); np.save(f"{TMP}/{a}_pic.npy", s.pic) if hasattr(s, "pic") else None; flat = s.fill(cv2.GaussianBlur(s.mask["flat"], (0, 0), 14)) if "flat" in s.mask else None
        for n in s.names:
            d = s.parts[n]["d"]; v = s.points(n, s.big); puff[n + "_X"] = v.astype(np.float32); G, Q = d["G"], d["Q"]; S = G.shape[1] - 1; c = np.stack([G[:, 0, 0], G[:, 0, S], G[:, S, S], G[:, S, 0]], 1); u, k = np.zeros(len(d["P"])), np.zeros(len(d["P"])); np.add.at(u, Q.reshape(-1), v[c.reshape(-1)]); np.add.at(k, Q.reshape(-1), 1); puff[n + "_P"] = (u / np.maximum(k, 1)).astype(np.float32); puff.pop(n + "_S", None)
            if flat is not None and n in ("hoodie", "jeans"): puff[n + "_S"] = s.points(n, flat).astype(np.float32)
        print(f"{a}: drawn in {time.time() - t:.0f} s", flush=True)
    np.savez_compressed(f, **puff)


def step_bake(which):
    import base_bake, gear_a_paint as GP
    C = copy_of("base_color"); C.TMP, C.TEX, C.SHEETS, C.NAME = TMP, TEX, SHEETS, NAME; C.BB = build(); C.B = copy_of("base_sheet"); C.B.WRAP = WRAP
    for a in which: setattr(C, f"relief_{a}", lambda c, a=a: (c.__setitem__("NX", lambda n: C.BB.data(n)["NX"]), getattr(GP, f"relief_{a}")(c))[1]); setattr(C, f"color_{a}", lambda c, a=a: getattr(GP, f"color_{a}")({**c, **({"pic": np.load(f"{TMP}/{a}_pic.npy")} if os.path.exists(f"{TMP}/{a}_pic.npy") else {})}, C))
    C.bake(which)
    from PIL import Image
    for a in which: p = f"{TEX}/{NAME[a]}_orm.png"; im = Image.open(p); im.resize((im.width // 2, im.height // 2), Image.BOX).save(p)
    GP.tiles(C, TEX)


# ================================================================ game meshes and occlusion (Blender)
def step_low(which): build().dump_frames()


AO = [(("hoodie",), ("hoodie",), .22), (("hoodie", "jeans", "boot", "sole"), ("jeans", "boot", "sole"), .22), (("hoodie", "hood_down"), ("hood_down",), .16), (("hood_up",), ("hood_up",), .16), (("bandana",), ("bandana",), .12), (("puffer",), ("puffer",), .16), (("beanie", "halfmask"), ("beanie", "halfmask"), .10), (("bag",), ("bag",), .10)]      # company, what is baked, distance: nothing that is worn only sometimes may cast a shadow here, Fit.ao() adds that per look
def step_ao(which, samples=80):
    """Occlusion of the fine cloth in typical company, at every fine point. The base head stands in for what is inside."""
    import bpy
    M = build(); BBase = importlib.import_module("base_build"); f = f"{SRC}/ao.npz"; out = dict(np.load(f)) if os.path.exists(f) else {}; sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples; sc.render.threads_mode = "FIXED"; sc.render.threads = 6; sc.world = sc.world or bpy.data.worlds.new("w"); sc.render.bake.target = "VERTEX_COLORS"
    for ctx, want, dist in AO:
        if not any(w in SHEETS[a] for a in which for w in want) or (os.environ.get("ONLY") and not set(os.environ["ONLY"].split(",")) & set(want)): continue
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; sc.world.light_settings.distance = dist; obs = M.fine(ctx)
        if "jeans" in obs and "hoodie" in obs: q = obs["jeans"].data.vertices; P = np.empty(len(q) * 3, np.float32); q.foreach_get("co", P); P = P.reshape(-1, 3); k = np.clip((P[:, 2] - .905) / .04, 0, 1) * .09; P[:, 0] *= 1 - k; P[:, 1] = -.008 + (P[:, 1] + .008) * (1 - k); q.foreach_set("co", P.reshape(-1))      # the waist lies under the hoodie everywhere
        extra = BBase.fine(("hood", "face")) if "bag" not in ctx else {}; m = bpy.data.materials.new("m")
        for o in obs.values(): o.data.materials.append(m); o.data.color_attributes.active_color = o.data.color_attributes.new("ao", "FLOAT_COLOR", "POINT")
        for k, o in obs.items():
            if k.endswith("_l") or k.removesuffix("_r") not in want: continue
            t = time.time(); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="AO"); a = np.empty(len(o.data.vertices) * 4, np.float32); o.data.color_attributes["ao"].data.foreach_get("color", a); a = a.reshape(-1, 4)[:, 0]; out[k] = a; print(f"  ao {k}: mean {a.mean():.2f}, darkest {a.min():.2f}, {time.time() - t:.0f} s", flush=True)
    if "hoodie" in out: hem(out)
    np.savez_compressed(f, **out)


def hem(ao):
    """On one side the turned edge of the hoodie's hem swells through the ribs, the outside would be black there: such points get the light of their neighbours."""
    d = np.load(f"{SRC}/hoodie.npz"); A, X, G = ao["hoodie"], d["X"], d["G"]; q = (d["qtag"] == "torso") & (d["rc"][..., 1].min(1) < 2); p = np.unique(G[q]); bad = p[A[p] < .45]; good = p[A[p] >= .45]; o = A.copy()
    for i in range(0, len(bad), 512): k = np.linalg.norm(X[bad[i:i + 512], None] - X[good][None], axis=2); near = np.argpartition(k, 160, axis=1)[:, :160]; o[bad[i:i + 512]] = A[good][near].mean(1)
    ao["hoodie"] = o; print(f"ao hoodie: {len(bad)} points of the hem lightened to {o[bad].mean() if len(bad) else 0:.2f}")


# ================================================================ for gear_a_looter.py: finished parts as mesh data
_fr = []
def part(n):
    """Game mesh of a part: points, triangles, uv per corner."""
    if not _fr: _fr.append(np.load(f"{SRC}/frames.npz"))
    f = _fr[0]; V, F, uv = f[f"{n}_V"].astype(float), f[f"{n}_F"], f[f"{n}_uv"].astype(float); return capped(V, F, uv) if n == "beanie" else ((turned(V, F, uv) if n == "hoodie" else V), F, uv)


def capped(V, F, uv, above=1.80):
    """The knitted crown ends in a small ring; the lid on it was made and baked inside out. Closes it with a gathered middle instead, which shows the last rows of the knitting once more."""
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); lid = (V[F][:, :, 2].min(1) > above + .010) & (N[:, 2] < 0); F, uv, side = F[~lid], uv[~lid], {}
    for t, q in enumerate(F.tolist()):
        for k in range(3): side[(q[k], q[(k + 1) % 3])] = (t, k)
    rim = [(a, b, *w) for (a, b), w in side.items() if (b, a) not in side and min(V[a, 2], V[b, 2]) > above]; c = V[[a for a, *_ in rim]].mean(0) - (0, 0, .0015); m = lambda t, k: (uv[t, k] + uv[t, (k + 1) % 3]) / 2
    return np.vstack([V, c]), np.vstack([F, [(b, a, len(V)) for a, b, *_ in rim]]).astype(F.dtype), np.concatenate([uv, [(uv[t, (k + 1) % 3], uv[t, k], m(t, k) + (uv[t, (k + 2) % 3] - m(t, k)) * .30) for _, _, t, k in rim]])


def turned(V, F, uv, gap=.005):
    """The turned edge of the hoodie's hem was pushed outward by the hips in the simulation: here it is laid behind the ribs again (found over the pattern: row 0 is the turned cloth, row 1 the ribs)."""
    d = np.load(f"{SRC}/hoodie.npz"); U = np.load(f"{SRC}/uv.npz")["hoodie_uv"].astype(float); G, rc, X = d["G"], d["rc"].astype(float), d["X"].astype(float); n = G.shape[1]; a, b = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij"); w = np.stack([(1 - a) * (1 - b), (1 - a) * b, a * b, a * (1 - b)], -1)
    torso = d["qtag"] == "torso"; row = rc[..., 1].min(1); k0, k1 = np.where(torso & (row < 1))[0], np.where(torso & (row == 1))[0]; at = lambda q, k: np.einsum("ijc,qcx->qijx", w, k[q]).reshape(-1, 2); q = np.where(torso & (row < 2))[0]; pu, pr = at(q, U), at(q, rc); r1, x1 = at(k1, rc), X[G[k1]].reshape(-1, 3); out = V.copy(); done = np.zeros(len(V), bool)
    for f, t in zip(F.reshape(-1), uv.reshape(-1, 2)):
        if done[f] or V[f, 2] > .958: continue
        e = np.abs(pu - t).sum(1); i = e.argmin()
        if e[i] > .004 or pr[i, 1] > .94: continue                                                     # not on the turned edge, or on the fold itself
        c, h = pr[i, 0], 1 + (1 - pr[i, 1]) * .62; u = np.linspace(0, 1, 9); L = np.array([x1[((r1[:, 0] - c) ** 2 + (r1[:, 1] - 1 - (h - 1) * k) ** 2).argmin()] for k in u]); r = np.linalg.norm(L[:, :2] - (0, -.008), axis=1); most = min(r[0] + (r[k] - gap - r[0]) / u[k] for k in range(3, 9))      # the straight line from the fold to this point also stays behind the hollow ribs
        o = L[-1, :2] - (0, -.008); out[f] = (*(np.array((0, -.008)) + o / np.linalg.norm(o) * max(most, .08)), L[-1, 2]); done[f] = True
    return out


def wait_mem(gb=6., most=900):
    """The memory of this PC is shared by many builders: wait until enough of it is free."""
    free = lambda: next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable")) / 1048576; t = time.time()
    while free() < gb and time.time() - t < most: time.sleep(5)
    return free()


def main(a):
    steps = ["uv", "draw", "low", "ao", "bake", "cook"]; which = [x for x in a if x in SHEETS] or list(SHEETS); a = [x for x in a if x in steps] or [steps[0], steps[-1]]
    if any("blender" in os.path.basename(x) for x in (sys.argv[0], sys.executable)) or "bpy" in sys.modules: return globals()["step_" + a[0]](which)
    if "--in" in sys.argv: return globals()["step_" + a[0]](which)
    run = steps[steps.index(a[0]):steps.index(a[-1]) + 1]; PY = [os.path.expanduser("~/gen3d/.venv/bin/python"), "-B"]; me = os.path.abspath(__file__)
    for s in run:
        wait_mem(); t = time.time(); cmd = ["nice", "-n", "4", "build/tools/bfcook", "art/out/tex", "data/tex", "ga_", "--jobs", "4"] if s == "cook" else ["blender", "-b", "--factory-startup", "-P", me, "--", s, *which] if s in ("uv", "low", "ao") else PY + [me, s, *which, "--in"]
        r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "NUMBA_CACHE_DIR": os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "scratch", "gear_a/numba"))}); bad = r.returncode != 0 or "Traceback" in r.stdout
        print("\n".join("    " + l.strip() for l in r.stdout.splitlines() if any(w in l for w in ("islands", "used, uv", "mm per", "drawn", "triangles", "ao ", "written", "cooked", "failed", "MB")))[-2600:])
        if bad: print(r.stdout[-3000:]); sys.exit(f"{s} failed")
        print(f"{s}: {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__": main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

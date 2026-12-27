"""Preview renders of exported meshes: reads data/mesh/*.bfm (exactly what the game loads) and data/materials/*.json, never the modelling scripts.
  tools/gpu.sh light blender -b --factory-startup -P art/props/retail_view.py -- turn <out.png> <mesh> [mesh ...]      four sides of each mesh
  ... -- one <out.png> <mesh>[@lod] <cam x,y,z> <target x,y,z> [lens] [w h]                                            free camera (Blender axes, front = +Y)
  RV_CPU=1 in the environment renders on the processor instead (no gpu.sh needed).
  ... -- lods <out.png> <mesh>                                                                                         all LODs side by side
Other scripts import it for scenes (retail_scenes.py)."""
import json, math, os, struct, sys
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex")
MESH = {}; MATS = {}

def read_bfm(name):
    b = open(os.path.join(ROOT, "data", "mesh", name + ".bfm"), "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92
    L = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl; S = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56].split(b"\0")[0].decode()) for i in range(ns)]; o += 56 * ns
    K = [(b[o + 64 * i:o + 64 * i + 32].split(b"\0")[0].decode(), struct.unpack_from("<i7f", b, o + 64 * i + 32)) for i in range(nk)]; o += 64 * nk
    V = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)], count=nv, offset=o); o += 32 * nv; C = np.frombuffer(b, "u1", nv * 4, o).reshape(-1, 4); o += 4 * nv + (8 * nv if fl & 1 else 0); I = np.frombuffer(b, "<u4", ni, o)
    return L, S, K, V, C, I
def _unoct(e):
    p = e.astype(np.float64) / 32767; n = np.concatenate([p, (1 - np.abs(p).sum(1))[:, None]], 1); neg = n[:, 2] < 0; q = (1 - np.abs(p[:, ::-1])) * np.where(p >= 0, 1., -1.); n[neg, :2] = q[neg]; return n / np.linalg.norm(n, axis=1, keepdims=True)
def back(v): return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)                      # game axes -> Blender axes

def mesh(name, lod=0):
    if (name, lod) in MESH: return MESH[name, lod]
    L, S, K, V, C, I = read_bfm(name); lod = min(lod, len(L) - 1); a, n, _ = L[lod]; subs = S[a:a + n]; idx = np.concatenate([I[f:f + c] for f, c, _ in subs]); mi = np.concatenate([np.full(c // 3, k) for k, (f, c, _) in enumerate(subs)])
    me = bpy.data.meshes.new(f"{name}_{lod}"); m = len(idx); me.vertices.add(m); me.vertices.foreach_set("co", back(V["p"][idx]).astype(np.float32).ravel()); me.loops.add(m); me.loops.foreach_set("vertex_index", np.arange(m, dtype=np.int32)); me.polygons.add(m // 3); me.polygons.foreach_set("loop_start", np.arange(0, m, 3, dtype=np.int32)); me.polygons.foreach_set("material_index", mi.astype(np.int32)); me.update(calc_edges=True)
    for lay, k in (("UVMap", "u0"), ("LM", "u1")):
        u = V[k][idx].astype(np.float32) / (65535 if k == "u1" else 1); u = np.stack([u[:, 0], 1 - u[:, 1]], 1); me.uv_layers.new(name=lay).data.foreach_set("uv", u.ravel())
    c = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); q = C[idx].astype(np.float32) / 255; q[:, 3] = 1; c.data.foreach_set("color", q.ravel())
    at = me.attributes.new("custom_normal", 'FLOAT_VECTOR', 'CORNER'); at.data.foreach_set("vector", back(_unoct(V["n"][idx])).astype(np.float32).ravel())
    for _, _, mat in subs: me.materials.append(material(mat))
    me.update(); MESH[name, lod] = me; return me

def sockets(name): return {n: back(np.array([t[1:4]]))[0] for n, t in read_bfm(name)[2]}
def tris(name): L, S, *_ = read_bfm(name); return [sum(c for _, c, _ in S[a:a + n]) // 3 for a, n, _ in L]

_defs = None
def defs():
    global _defs
    if _defs is None:
        _defs = {}; d = os.path.join(ROOT, "data", "materials")
        for f in sorted(os.listdir(d)): _defs.update({k: v for k, v in json.load(open(os.path.join(d, f))).items() if isinstance(v, dict)})
    return _defs
def _img(rel, srgb):
    p = os.path.join(TEX, os.path.relpath(rel, "tex") + ".png")
    if not os.path.exists(p): return None
    im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return im

GLOW = {}                                                                            # material name -> multiplier (light groups off / on in scenes)
def material(name):
    if name in MATS: return MATS[name]
    d = defs().get(name); m = bpy.data.materials.new(name); MATS[name] = m; m.use_nodes = True; nt = m.node_tree; N, W = nt.nodes, nt.links; bs = N["Principled BSDF"]; out = N["Material Output"]
    if d is None: print("!! no material", name); bs.inputs["Base Color"].default_value = (1, 0, 1, 1); return m
    def node(t, **kw):
        n = N.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def mul(a, b):                                                                   # color * color
        x = node("ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); x.inputs[0].default_value = 1
        for s, v in ((6, a), (7, b)):
            if isinstance(v, tuple): x.inputs[s].default_value = v
            else: W.new(v, x.inputs[s])
        return x.outputs[2]
    def math_(op, a, b, clamp=False):
        x = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: W.new(v, x.inputs[i])
        return x.outputs[0]
    uv = node("ShaderNodeUVMap", uv_map="UVMap"); mp = node("ShaderNodeMapping"); s = d.get("uv_scale", 1); mp.inputs["Scale"].default_value = (s, s, 1); W.new(uv.outputs[0], mp.inputs[0])
    def tex(key, srgb):
        im = _img(d[key], srgb) if d.get(key) else None
        if im is None: return None
        t = node("ShaderNodeTexImage", image=im); W.new(mp.outputs[0], t.inputs[0]); return t
    tint = tuple(d.get("tint", (1, 1, 1))) + (1,); A = tex("albedo", True); col = mul(A.outputs[0], tint) if A else None
    vc = node("ShaderNodeVertexColor", layer_name="Col"); sp = node("ShaderNodeSeparateColor"); W.new(vc.outputs[0], sp.inputs[0]); base = col if col else mul(tint, (1, 1, 1, 1))
    if "macro" in d and _img(d["macro"], False):
        geo = node("ShaderNodeNewGeometry"); mm = node("ShaderNodeMapping"); k = 1 / d.get("macro_m", 16); mm.inputs["Scale"].default_value = (k, k, k); W.new(geo.outputs["Position"], mm.inputs[0]); mt = node("ShaderNodeTexImage", image=_img(d["macro"], False)); W.new(mm.outputs[0], mt.inputs[0]); ms = node("ShaderNodeSeparateColor"); W.new(mt.outputs[0], ms.inputs[0])
        g = node("ShaderNodeCombineColor"); v = math_('MULTIPLY', math_('MULTIPLY', ms.outputs[0], 2.0), mt.outputs[1]); [W.new(v, g.inputs[i]) for i in range(3)]; base = mul(base, g.outputs[0]); macro = ms
    else: macro = None
    ao = math_('ADD', math_('MULTIPLY', sp.outputs[0], .55), .45); g = node("ShaderNodeCombineColor"); [W.new(ao, g.inputs[i]) for i in range(3)]; base = mul(base, g.outputs[0])
    dm = node("ShaderNodeMix", data_type='RGBA'); W.new(math_('MULTIPLY', sp.outputs[1], .7), dm.inputs[0]); W.new(base, dm.inputs[6]); W.new(mul(base, (.33, .28, .23, 1)), dm.inputs[7]); base = dm.outputs[2]
    W.new(base, bs.inputs["Base Color"])
    O = tex("orm", False)
    if O: so = node("ShaderNodeSeparateColor"); W.new(O.outputs[0], so.inputs[0]); r = math_('MULTIPLY', so.outputs[1], d.get("rough", 1)); me = math_('MULTIPLY', so.outputs[2], d.get("metal", 1)); W.new(me, bs.inputs["Metallic"])
    else: r = math_('MULTIPLY', 1.0, d.get("rough", .5)); bs.inputs["Metallic"].default_value = d.get("metal", 0)
    if macro: r = math_('ADD', r, math_('SUBTRACT', macro.outputs[1], .5))
    r = math_('ADD', r, math_('MULTIPLY', sp.outputs[1], .25), True); r = math_('MULTIPLY', r, math_('SUBTRACT', 1.0, math_('MULTIPLY', sp.outputs[2], .75)), True); W.new(r, bs.inputs["Roughness"])
    NM = tex("normal", False)
    if NM: n = node("ShaderNodeNormalMap", uv_map="UVMap"); n.inputs[0].default_value = d.get("normal_scale", 1); W.new(NM.outputs[0], n.inputs[1]); W.new(n.outputs[0], bs.inputs["Normal"])
    bs.inputs["Coat Weight"].default_value = d.get("clearcoat", 0); bs.inputs["Coat Roughness"].default_value = .12; bs.inputs["Sheen Weight"].default_value = d.get("sheen", 0) * .5
    es = d.get("emissive_scale", 0) * GLOW.get(name, 1.0)
    if es:
        E = tex("emissive", True); ec = tuple(d.get("emissive_color", (1, 1, 1))) + (1,)
        if E: W.new(mul(E.outputs[0], ec), bs.inputs["Emission Color"])
        else: bs.inputs["Emission Color"].default_value = ec
        bs.inputs["Emission Strength"].default_value = es
    mode = d.get("mode", "opaque")
    if mode in ("mask", "blend") and A: W.new(A.outputs[1] if mode == "blend" else math_('GREATER_THAN', A.outputs[1], .5), bs.inputs["Alpha"])
    elif mode == "blend": bs.inputs["Alpha"].default_value = .22
    elif mode == "glass":
        tr = node("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = tint; gl = node("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = d.get("rough", .05); fr = node("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.5; mx = node("ShaderNodeMixShader"); W.new(math_('ADD', math_('MULTIPLY', fr.outputs[0], .9), .02, True), mx.inputs[0]); W.new(tr.outputs[0], mx.inputs[1]); W.new(gl.outputs[0], mx.inputs[2]); last = mx.outputs[0]
        if es: em = node("ShaderNodeEmission"); em.inputs[0].default_value = tint; em.inputs[1].default_value = es; ad = node("ShaderNodeAddShader"); W.new(last, ad.inputs[0]); W.new(em.outputs[0], ad.inputs[1]); last = ad.outputs[0]
        W.new(last, out.inputs[0])
    return m

def put(name, loc=(0, 0, 0), yaw=0, lod=0, rot=None, scale=1.0, tint=None):
    o = bpy.data.objects.new(name, mesh(name, lod)); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = Euler([math.radians(a) for a in (rot or (0, 0, yaw))]); o.scale = (scale,) * 3; return o
def light(loc, target, energy, size=1.0, color=(1, 1, 1), shape=None):
    l = bpy.data.lights.new("l", 'AREA'); l.energy = energy; l.color = color
    if isinstance(size, tuple): l.shape = 'RECTANGLE'; l.size, l.size_y = size
    else: l.size = size
    o = bpy.data.objects.new("l", l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
def plane(size, z=0, mat="concrete_polished"):
    me = bpy.data.meshes.new("floor"); s = size; me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="UVMap"); [setattr(u.data[i], "uv", (x, y)) for i, (x, y) in enumerate(((-s, -s), (s, -s), (s, s), (-s, s)))]; c = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); [setattr(c.data[i], "color", (1, 0, 0, 1)) for i in range(4)]; me.materials.append(material(mat)); o = bpy.data.objects.new("floor", me); bpy.context.scene.collection.objects.link(o); return o
def world(color, strength):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*color, 1); b.inputs[1].default_value = strength
def camera(loc, target, lens=40, dof=None):
    c = bpy.data.cameras.new("c"); c.lens = lens; c.clip_start = .02; o = bpy.data.objects.new("c", c); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o
    if dof: c.dof.use_dof = True; c.dof.focus_distance = dof[0]; c.dof.aperture_fstop = dof[1]
    return o
def render(path, w=1280, h=720, samples=64, exposure=0.0, look='AgX - Medium High Contrast'):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; cpu = os.environ.get("RV_CPU")          # RV_CPU=1: slower, needs no GPU slot
    if cpu: s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = int(os.environ.get("RV_THREADS", 6)); samples = min(samples, int(os.environ.get("RV_SPP", 14))); k = float(os.environ.get("RV_SCALE", .7)); w, h = int(w * k), int(h * k)
    else:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); s.cycles.device = 'GPU'
        for d in p.devices: d.use = d.type == 'OPTIX'
    s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 16; s.cycles.sample_clamp_indirect = 4; s.render.resolution_x, s.render.resolution_y = w, h; s.view_settings.exposure = exposure
    try: s.view_settings.view_transform = 'AgX'; s.view_settings.look = look
    except TypeError: pass
    s.render.image_settings.file_format = 'PNG'; s.render.filepath = path; os.makedirs(os.path.dirname(path), exist_ok=True); bpy.ops.render.render(write_still=True); print("saved", path, flush=True)
def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True); MESH.clear(); MATS.clear()

def studio(size, floor="concrete_polished", key=1.0):
    """Neutral but moody: warm key from the upper left, cool rim, dim fill."""
    world((.35, .4, .48), .22); s = size
    light((1.6 * s, 2.0 * s, 2.2 * s), (0, 0, .4 * s), 130 * s * s * key, .9 * s, (1, .93, .84)); light((-2.2 * s, .6 * s, 1.2 * s), (0, 0, .4 * s), 40 * s * s * key, 1.4 * s, (.75, .85, 1)); light((-.4 * s, -2.2 * s, 2.0 * s), (0, 0, .4 * s), 100 * s * s * key, .8 * s, (.8, .9, 1))
    if floor: plane(12 * s, -.0005, floor)
def bounds(name): _, _, _, V, _, _ = read_bfm(name); p = back(V["p"]); return p.min(0), p.max(0)
def fit(points, direction, lens, w, h, margin=.95):
    """Closest camera that looks along `direction` and still sees all points: (position, target)."""
    f = Vector(direction).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f); P = np.asarray(points); F, R, U = (P @ np.array(v) for v in (f, r, u)); tx = 18 / lens * margin; ty = tx * h / w
    a, b, c, d = (R - F * tx).max(), (-R - F * tx).max(), (U - F * ty).max(), (-U - F * ty).max(); pos = r * float(a - b) / 2 + u * float(c - d) / 2 + f * float(min(-(a + b) / (2 * tx), -(c + d) / (2 * ty)))
    return pos, pos + f
def spots(name, loc, yaw, lod=0):                                                    # vertices of a placed mesh, for fit()
    p = back(read_bfm(name)[3]["p"])[::7]; c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); return np.stack([p[:, 0] * c - p[:, 1] * s + loc[0], p[:, 0] * s + p[:, 1] * c + loc[1], p[:, 2] + loc[2]], 1)

def turn(out, names, w=1600, h=640, lod=0, samples=64, views=(25, 115, 205, 295), lift=.35, gap=1.07, exposure=0.0):
    """Every mesh from several sides, next to each other."""
    fresh(); x = 0; P = []
    for n in names:
        lo, hi = bounds(n)
        for a in views:
            c, s = abs(math.cos(math.radians(a))), abs(math.sin(math.radians(a))); d = float((hi[0] - lo[0]) * c + (hi[1] - lo[1]) * s) * gap + .04; loc = (-(x + d / 2), 0, -min(0, float(lo[2]))); put(n, loc, a, lod); P.append(spots(n, loc, a)); x += d
    P = np.concatenate(P); mid = (P.min(0) + P.max(0)) / 2; off = Vector((-mid[0], 0, 0))
    for o in bpy.context.scene.collection.objects: o.location += off
    P[:, 0] -= mid[0]; studio(max(x / 2.6, float(P[:, 2].max()))); camera(*fit(P, (0, -1, -lift), 50, w, h), 50); render(out, w, h, samples, exposure=exposure)

def hung(out, rows, w=1920, h=1080, samples=64, step=1.25, exposure=0.0):
    """Hanging things (signs, lamps) in rows, seen from the front."""
    fresh(); P = []
    for k, row in enumerate(rows):
        B = [bounds(n) for n in row]; W = sum(float(b[1][0] - b[0][0]) * 1.06 + .05 for b in B); x = W / 2; top = 1.2 + step * (len(rows) - k)
        for n, (lo, hi) in zip(row, B): d = float(hi[0] - lo[0]) * 1.06 + .05; loc = (x - d / 2, -.45 * k, top - (min(float(hi[2]), 1.1) if lo[2] > -.05 else 0)); put(n, loc); q = spots(n, loc, 0); P.append(q[q[:, 2] <= top + .02]); x -= d
    P = np.concatenate(P); studio(float(P[:, 2].max()), floor=None, key=.55); camera(*fit(P, (0, -1, .06), 50, w, h, .97), 50); render(out, w, h, samples, exposure=exposure)

if __name__ == "__main__" and "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]; v3 = lambda s: tuple(float(q) for q in s.split(","))
    if a[0] == "turn": turn(os.path.abspath(a[1]), a[2:])
    elif a[0] == "one":
        fresh(); n, _, l = a[2].partition("@"); lo, hi = bounds(n); put(n, (0, 0, -min(0, float(lo[2]))), 0, int(l or 0)); studio(float(max(hi - lo)) * .75); camera(v3(a[3]), v3(a[4]), float(a[5]) if len(a) > 5 else 40); render(os.path.abspath(a[1]), int(a[6]) if len(a) > 6 else 1280, int(a[7]) if len(a) > 7 else 800, 96)
    elif a[0] == "lods":
        fresh(); n = a[2]; k = len(tris(n)); lo, hi = bounds(n); d = float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.15; [put(n, (-(i - (k - 1) / 2) * d, 0, -min(0, float(lo[2]))), 25, i) for i in range(k)]; H = float(hi[2] - lo[2]); studio(max(H, d)); q = max(k * d / 36 * 50, H * 1600 / 640 / 36 * 50) * 1.1; camera((0, q, H * .5 + q * .25), (0, 0, H * .47), 50); render(os.path.abspath(a[1]), 1600, 640); print("tris", tris(n))

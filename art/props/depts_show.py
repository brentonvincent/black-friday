"""Pictures of the exported props. Reads data/mesh/*.bfm and data/materials/*.json, so it shows exactly what the engine gets.
  blender -b --factory-startup -P art/props/depts_show.py -- look <mesh[:lod]> [<mesh> ...] [key=value ...]     one sheet per mesh: three quarter front, front, back
       keys: out=dir res=900 samples=48 yaw=35,0,200 pitch=12 zoom=1 cpu=0/1 light=studio|store tint=r,g,b close=x,y,z,dist
  blender -b --factory-startup -P art/props/depts_show.py -- scene <name> [...]                                  department vignettes (depts_scenes.py)
Run it through tools/gpu.sh light, except with cpu=1."""
import bpy, sys, os, json, math, struct, glob
import numpy as np
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); MESH = os.path.join(ROOT, "data", "mesh"); TEX = os.path.join(ROOT, "art", "out", "tex"); OUT = os.path.join(ROOT, "art", "out", "preview", "depts")

def read_bfm(name):
    b = open(os.path.join(MESH, name + ".bfm"), "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); assert mg == 0x334D4642; box = struct.unpack_from("<8f", b, 28); o = 92
    lods = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl; subs = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56].split(b"\0")[0].decode()) for i in range(ns)]; o += 56 * ns
    socks = {}
    for i in range(nk): n = b[o:o + 32].split(b"\0")[0].decode(); bone, *f = struct.unpack_from("<i7f", b, o + 32); socks[n] = (Vector((f[0], -f[2], f[1])), f[3:]); o += 64
    V = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)], count=nv, offset=o); o += 32 * nv; C = np.frombuffer(b, "u1", 4 * nv, o).reshape(-1, 4); o += 4 * nv + (8 * nv if fl & 1 else 0); I = np.frombuffer(b, "<u4", ni, o)
    return dict(lods=lods, subs=subs, V=V, C=C, I=I, sockets=socks, lo=box[:3], hi=box[3:6])
def _oct(e):
    e = e.astype(np.float64) / 32767; n = np.stack([e[:, 0], e[:, 1], 1 - np.abs(e).sum(1)], 1); neg = n[:, 2] < 0; xy = n[neg, :2]; n[neg, :2] = (1 - np.abs(xy[:, ::-1])) * np.where(xy >= 0, 1, -1); return n / np.linalg.norm(n, axis=1, keepdims=True)

def tables():
    m = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "materials", "*.json"))):
        try: m.update(json.load(open(p)))
        except ValueError as e: print("bad material file", p, e)
    return m
MATS = tables(); _img = {}; _mat = {}; _mesh = {}; SCREEN = 1.0
def image(ref, srgb):
    if not ref: return None
    p = os.path.join(TEX, ref.replace("tex/", "", 1) + ".png")
    if not os.path.exists(p): return None
    k = (p, srgb)
    if k not in _img: im = bpy.data.images.load(p, check_existing=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; _img[k] = im
    return _img[k]
def material(name):
    if name in _mat: return _mat[name]
    d = MATS.get(name); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); _mat[name] = m
    if d is None: print("no material", name); b.inputs["Base Color"].default_value = (1, 0, 1, 1); L.new(b.outputs[0], out.inputs[0]); return m
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"; mp = N.new("ShaderNodeMapping"); s = d.get("uv_scale", 1); mp.inputs["Scale"].default_value = (s, s, 1); L.new(uv.outputs[0], mp.inputs[0])
    def tx(ref, srgb):
        im = image(d.get(ref), srgb)
        if not im: return None
        t = N.new("ShaderNodeTexImage"); t.image = im; L.new(mp.outputs[0], t.inputs[0]); return t
    def math_(op, a, c): n = N.new("ShaderNodeMath"); n.operation = op; [L.new(x, n.inputs[i]) if hasattr(x, "links") else setattr(n.inputs[i], "default_value", x) for i, x in enumerate((a, c))]; return n.outputs[0]
    def mix(f, a, c, mode='MIX'):
        n = N.new("ShaderNodeMix"); n.data_type = 'RGBA'; n.blend_type = mode; n.inputs[0].default_value = f if not hasattr(f, "links") else 0
        if hasattr(f, "links"): L.new(f, n.inputs[0])
        for x, i in ((a, 6), (c, 7)): L.new(x, n.inputs[i]) if hasattr(x, "links") else setattr(n.inputs[i], "default_value", (*x[:3], 1))
        return n.outputs[2]
    at = N.new("ShaderNodeVertexColor"); at.layer_name = "Col"; sp = N.new("ShaderNodeSeparateColor"); L.new(at.outputs[0], sp.inputs[0]); inf = N.new("ShaderNodeObjectInfo")
    a = tx("albedo", True); tint = d.get("tint", [1, 1, 1]); col = mix(1.0, a.outputs[0], tint, 'MULTIPLY') if a else tint
    if d.get("tint_from", "all") != "off": col = mix(1.0, col, inf.outputs["Color"], 'MULTIPLY')
    col = mix(1.0, col, mix(sp.outputs[0], (.18, .17, .16), (1, 1, 1)), 'MULTIPLY'); col = mix(math_('MULTIPLY', sp.outputs[1], .55), col, (.05, .042, .034))
    orm = tx("orm", False); rough = d.get("rough", 1.0); metal = d.get("metal", 0.0)
    if orm: q = N.new("ShaderNodeSeparateColor"); L.new(orm.outputs[0], q.inputs[0]); rough = math_('MULTIPLY', q.outputs[1], rough); metal = math_('MULTIPLY', q.outputs[2], metal); col = mix(1.0, col, mix(q.outputs[0], (.3, .3, .3), (1, 1, 1)), 'MULTIPLY')
    rough = math_('ADD', math_('MULTIPLY', rough, math_('SUBTRACT', 1.0, math_('MULTIPLY', sp.outputs[1], .4))), math_('MULTIPLY', sp.outputs[1], .34))
    L.new(col, b.inputs["Base Color"]); L.new(rough, b.inputs["Roughness"])
    if hasattr(metal, "links"): L.new(metal, b.inputs["Metallic"])
    else: b.inputs["Metallic"].default_value = metal
    n = tx("normal", False)
    if n: nm = N.new("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; nm.inputs[0].default_value = d.get("normal_scale", 1); L.new(n.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = d.get("clearcoat", 0); b.inputs["Coat Roughness"].default_value = .06; b.inputs["Sheen Weight"].default_value = d.get("sheen", 0) * .5
    es = d.get("emissive_scale", 0)
    if es:
        e = tx("emissive", True); ec = d.get("emissive_color", [1, 1, 1]); c = mix(1.0, e.outputs[0], ec, 'MULTIPLY') if e else ec
        if hasattr(c, "links"): L.new(c, b.inputs["Emission Color"])
        else: b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = es * SCREEN
        if name == "dp_lamp": L.new(math_("MULTIPLY", inf.outputs["Alpha"], es), b.inputs["Emission Strength"])
    mode = d.get("mode", "opaque"); shader = b.outputs[0]
    if mode in ("glass", "blend"):
        tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader")
        if mode == "glass":
            gl = N.new("ShaderNodeBsdfGlossy"); L.new(rough, gl.inputs["Roughness"]); fr = N.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.5; tr.inputs[0].default_value = (*[max(.0, min(1, t)) for t in (tint if not a else (1, 1, 1))], 1); op = 1 - min(1, sum(tint) / 3)
            mm = N.new("ShaderNodeMixShader"); mm.inputs[0].default_value = d.get("opacity", .04 + op * .3); L.new(tr.outputs[0], mm.inputs[1]); L.new(b.outputs[0], mm.inputs[2]); L.new(fr.outputs[0], ms.inputs[0]); L.new(mm.outputs[0], ms.inputs[1]); L.new(gl.outputs[0], ms.inputs[2])
            if n: L.new(nm.outputs[0], gl.inputs["Normal"]); L.new(nm.outputs[0], fr.inputs["Normal"])
        else:
            if a: L.new(a.outputs[1], ms.inputs[0])
            else: ms.inputs[0].default_value = d.get("opacity", .22)
            L.new(tr.outputs[0], ms.inputs[1]); L.new(b.outputs[0], ms.inputs[2])
        shader = ms.outputs[0]
    elif mode == "mask" and a:
        tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); L.new(math_('GREATER_THAN', a.outputs[1], .5), ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(b.outputs[0], ms.inputs[2]); shader = ms.outputs[0]
    if not d.get("two_sided") and mode != "glass":                       # the engine culls back faces: show them as holes here too
        g = N.new("ShaderNodeNewGeometry"); tr2 = N.new("ShaderNodeBsdfTransparent"); m2 = N.new("ShaderNodeMixShader"); L.new(g.outputs["Backfacing"], m2.inputs[0]); L.new(shader, m2.inputs[1]); L.new(tr2.outputs[0], m2.inputs[2]); shader = m2.outputs[0]
    L.new(shader, out.inputs[0]); return m

def mesh(name, lod=0):
    if (name, lod) in _mesh: return _mesh[(name, lod)]
    d = read_bfm(name); a, n, _ = d["lods"][min(lod, len(d["lods"]) - 1)]; subs = d["subs"][a:a + n]; idx = np.concatenate([d["I"][s[0]:s[0] + s[1]] for s in subs]); used, inv = np.unique(idx, return_inverse=True); V = d["V"][used]; tri = inv.reshape(-1, 3).astype(np.int32)
    P = V["p"]; co = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype(np.float32); g = _oct(V["n"]); nr = np.stack([g[:, 0], -g[:, 2], g[:, 1]], 1).astype(np.float32); me = bpy.data.meshes.new(name); nt = len(tri)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel()); me.loops.add(nt * 3); me.loops.foreach_set("vertex_index", tri.ravel()); me.polygons.add(nt); me.polygons.foreach_set("loop_start", np.arange(0, nt * 3, 3, dtype=np.int32)); mi = np.concatenate([np.full(s[1] // 3, i, np.int32) for i, s in enumerate(subs)])
    for s in subs: me.materials.append(material(s[2]))
    me.polygons.foreach_set("material_index", mi); me.update(calc_edges=True); li = tri.ravel(); uv = me.uv_layers.new(name="UVMap"); q = V["u0"][li].copy(); q[:, 1] = 1 - q[:, 1]; uv.data.foreach_set("uv", q.ravel().astype(np.float32)); lm = me.uv_layers.new(name="LM"); lm.data.foreach_set("uv", (V["u1"][li] / 65535).astype(np.float32).ravel())
    c = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); cc = np.ones((nt * 3, 4), np.float32); cc[:, :3] = d["C"][used][li][:, :3] / 255; c.data.foreach_set("color", cc.ravel()); me.normals_split_custom_set(nr[li].tolist()); me["sockets"] = {k: list(v[0]) for k, v in d["sockets"].items()}; me["tris"] = nt; _mesh[(name, lod)] = me; return me
def place(name, loc=(0, 0, 0), yaw=0, tint=(1, 1, 1), lod=0, scale=1, rot=None):
    ob = bpy.data.objects.new(name, mesh(name, lod)); ob.location = loc; ob.rotation_euler = [math.radians(r) for r in (rot or (0, 0, yaw))]; ob.scale = (scale,) * 3; ob.color = tuple(tint) if len(tint) == 4 else (*tint, 1); bpy.context.scene.collection.objects.link(ob); return ob

def setup(res=(1600, 900), samples=96, cpu=False, exposure=0.0, world=(.012, .016, .024), strength=1.0):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.sample_clamp_indirect = 4; s.cycles.max_bounces = 7; s.cycles.transparent_max_bounces = 24
    if cpu: s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = 6
    else:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); s.cycles.device = 'GPU'
        for d in p.devices: d.use = d.type == 'OPTIX'
    s.render.resolution_x, s.render.resolution_y = res; s.render.image_settings.file_format = 'PNG'; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = exposure
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*world, 1); w.node_tree.nodes["Background"].inputs[1].default_value = strength; return s
def area(loc, target, power, size=1.0, color=(1, 1, 1), size_y=None, spread=180):
    l = bpy.data.lights.new("a", 'AREA'); l.energy = power; l.size = size; l.color = color; l.spread = math.radians(spread)
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    o = bpy.data.objects.new("a", l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def point(loc, power, radius=.05, color=(1, 1, 1)): l = bpy.data.lights.new("p", 'POINT'); l.energy = power; l.shadow_soft_size = radius; l.color = color; o = bpy.data.objects.new("p", l); bpy.context.scene.collection.objects.link(o); o.location = loc; return o
def floor(mat="concrete_polished", size=40, loc=(0, 0, 0), wet=False):
    me = bpy.data.meshes.new("floor"); h = size / 2; me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="UVMap"); [setattr(uv.data[i], "uv", (v[0], v[1])) for i, v in enumerate([(-h, -h), (h, -h), (h, h), (-h, h)])]
    c = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set("color", [1, 0, 0, 1] * 4); me.materials.append(material(mat)); o = bpy.data.objects.new("floor", me); o.location = loc; bpy.context.scene.collection.objects.link(o); return o
def wall(p0, p1, z0, z1, mat):
    a, b = Vector((*p0, 0)), Vector((*p1, 0)); L = (b - a).length; me = bpy.data.meshes.new("wall"); me.from_pydata([(*p0, z0), (*p1, z0), (*p1, z1), (*p0, z1)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="UVMap"); [setattr(uv.data[i], "uv", v) for i, v in enumerate([(0, z0), (L, z0), (L, z1), (0, z1)])]
    c = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set("color", [1, 0, 0, 1] * 4); me.materials.append(material(mat)); o = bpy.data.objects.new("wall", me); bpy.context.scene.collection.objects.link(o); return o
def camera(loc, target, fov=50, dof=None):
    c = bpy.data.cameras.new("c"); c.angle = math.radians(fov); o = bpy.data.objects.new("c", c); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o
    if dof: c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = 4
    return o
def shoot(path): bpy.context.scene.render.filepath = path; os.makedirs(os.path.dirname(path), exist_ok=True); bpy.ops.render.render(write_still=True); print("saved", path, flush=True)
def clear(): bpy.ops.wm.read_factory_settings(use_empty=True); _img.clear(); _mat.clear(); _mesh.clear()

def look(names, kw):
    res = int(kw.get("res", 900)); samples = int(kw.get("samples", 48)); cpu = kw.get("cpu", "0") == "1"; yaws = [float(x) for x in kw.get("yaw", "35,0,200").split(",")]; pitch = float(kw.get("pitch", 12)); zoom = float(kw.get("zoom", 1)); out = kw.get("out", os.path.join(ROOT, "build", "depts_look")); tint = [float(x) for x in kw.get("tint", "1,1,1").split(",")]
    for nm in names:
        n, _, lod = nm.partition(":"); clear(); s = setup((res, int(res * float(kw.get("aspect", .75)))), samples, cpu, float(kw.get("exp", 0)), (.05, .055, .065) if kw.get("light", "studio") == "studio" else (.01, .013, .02)); ob = place(n, lod=int(lod or 0), tint=tint); bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]; lo = Vector([min(v[i] for v in bb) for i in range(3)]); hi = Vector([max(v[i] for v in bb) for i in range(3)]); cen = (lo + hi) / 2; r = (hi - lo).length / 2
        floor(size=max(30, r * 12), loc=(0, 0, min(lo.z, 0) - .0005))
        if kw.get("light", "studio") == "studio":
            area(cen + Vector((r * 1.6, r * 1.8, r * 2.2)), cen, 38 * r * r, r * 1.4, (1, .95, .88)); area(cen + Vector((-r * 2.4, r * .9, r * 1.1)), cen, 16 * r * r, r * 1.6, (.72, .83, 1)); area(cen + Vector((r * .4, -r * 2.4, r * 1.9)), cen, 26 * r * r, r * 1.2, (.95, .97, 1))
        else: area(cen + Vector((r * .5, r * .9, 5)), cen, 260, 1.2, (1, .82, .6), .3); area(cen + Vector((-r * 2.2, -r * 1.2, 6.5)), cen, 300, 3, (.55, .7, 1))
        fov = 32; dist = r / math.sin(math.radians(fov / 2)) * .98 / zoom; files = []
        if "lamp" in kw: x, y, z, pw = [float(v) for v in kw["lamp"].split(",")]; point((x, y, z), pw, .12, (1, .86, .68))
        if "close" in kw: x, y, z, dd = [float(v) for v in kw["close"].split(",")]; cen = Vector((x, y, z)); dist = dd
        for i, yw in enumerate(yaws):
            a = math.radians(yw); p = math.radians(pitch); camera(cen + Vector((math.sin(a) * math.cos(p), math.cos(a) * math.cos(p), math.sin(p))) * dist, cen, fov); f = os.path.join(out, f"{n}{'_l' + lod if lod else ''}_{i}.png"); shoot(f); files.append(f)
        sheet(files, os.path.join(out, f"{n}{'_l' + lod if lod else ''}.png")); [os.remove(f) for f in files]
def sheet(files, path, cols=None):
    ims = []
    for f in files: im = bpy.data.images.load(f, check_existing=False); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); ims.append(a.reshape(h, w, 4)[::-1]); bpy.data.images.remove(im)
    cols = cols or len(ims); rows = [np.concatenate(ims[i:i + cols] + [np.zeros_like(ims[0])] * (cols - len(ims[i:i + cols])), 1) for i in range(0, len(ims), cols)]; a = np.concatenate(rows, 0); o = bpy.data.images.new("sheet", a.shape[1], a.shape[0]); o.pixels.foreach_set(a[::-1].ravel()); o.filepath_raw = path; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o); print("sheet", path, flush=True)

if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; kw = dict(a.split("=", 1) for a in A if "=" in a); names = [a for a in A if "=" not in a]
    if names[:1] == ["look"]: look(names[1:], kw)
    elif names[:1] == ["scene"]: sys.path.insert(0, HERE); import depts_scenes; depts_scenes.main(names[1:], kw)

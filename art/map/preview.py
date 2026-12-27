"""Pictures of the finished map, path traced in Blender from the SAME files the game loads (store.bfmap, .bfm, data/materials/*.json, art/out/tex).
tools/gpu.sh light blender -b --factory-startup -P art/map/preview.py -- --cams hero,center [--size 1280x720] [--spp 96] [--out folder] [--ev 0] [--haze 0.004] [--top scale] [--clay] [--cam name:x,y,z,yaw,pitch,fov] [--off 6,9] [--limit-tex 1024] [--cpu: without the graphics card, then no gpu.sh is needed]
--top: plan view from above with the roof taken off. --clay: no lamps, soft white light, for checking shapes. --off: light groups that are switched off."""
import bpy, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "lib"))
from bfio import *
from propdb import P
try: import bfexport as bx
except Exception: bx = None
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
W, H = (int(q) for q in opt("--size", "1280x720").split("x")); SPP = int(opt("--spp", 96)); OUT = opt("--out", PREVIEW); EV = float(opt("--ev", 0)); HAZE = float(opt("--haze", 0)); TOP = float(opt("--top", 0)); CLAY = "--clay" in a; OFF = {int(q) for q in opt("--off", "").split(",") if q}; TEX = os.path.join(ROOT, "art", "out", "tex"); os.makedirs(OUT, exist_ok=True)
t0 = time.time(); m = read_map(opt("--map", os.path.join(MAP_DIR, "store.bfmap"))); G2B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
MAT = {}
for f in sorted(os.listdir(os.path.join(ROOT, "data", "materials"))):
    if f.endswith(".json"):
        try: MAT.update(json.load(open(os.path.join(ROOT, "data", "materials", f))))
        except Exception as e: print("skipped", f, e)
sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
imgs = {}
def image(path, color):
    p = os.path.join(TEX, os.path.basename(path) + ".png")
    if not os.path.exists(p): return None
    if (p, color) not in imgs: i = bpy.data.images.load(p, check_existing=False); i.colorspace_settings.name = "sRGB" if color else "Non-Color"; i.alpha_mode = "CHANNEL_PACKED"; imgs[(p, color)] = i
    return imgs[(p, color)]
def material(name):
    if name in bpy.data.materials: return bpy.data.materials[name]
    d = MAT.get(name); M = bpy.data.materials.new(name); M.use_nodes = True; T = M.node_tree; N = T.nodes; L = T.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); new = lambda t, **k: (lambda n: ([setattr(n, a_, b_) for a_, b_ in k.items()], n)[1])(N.new("ShaderNode" + t))
    if d is None: print("no material", name); d = dict(tint=[.5, .5, .5], rough=.6, metal=0)
    uvn = new("UVMap", uv_map="UV0"); us = new("VectorMath", operation="SCALE"); L.new(uvn.outputs[0], us.inputs[0]); us.inputs["Scale"].default_value = d.get("uv_scale", 1); uv = us.outputs[0]
    def tex(key, color):
        i = image(d[key], color) if d.get(key) else None
        if i is None: return None
        n = new("TexImage"); n.image = i; L.new(uv, n.inputs[0]); return n
    math_ = lambda op, x, y, clamp=False: (lambda n: ([L.new(q, n.inputs[k]) if hasattr(q, "links") else setattr(n.inputs[k], "default_value", q) for k, q in enumerate((x, y))], n.outputs[0])[1])(new("Math", operation=op, use_clamp=clamp))
    def mixc(blend, fac, x, y):
        n = new("Mix", data_type="RGBA", blend_type=blend); [L.new(q, s) if hasattr(q, "links") else setattr(s, "default_value", q) for q, s in ((fac, n.inputs[0]), (x, n.inputs[6]), (y, n.inputs[7]))]; return n.outputs[2]
    info = new("ObjectInfo"); vc = new("VertexColor", layer_name="Col"); sep = new("SeparateColor"); L.new(vc.outputs[0], sep.inputs[0]); ao, dirt, wetv = sep.outputs
    alb = tex("albedo", True); tint = (*d.get("tint", [1, 1, 1]), 1); col = mixc("MULTIPLY", 1.0, alb.outputs[0], tint) if alb else None
    if col is None: r = new("RGB"); r.outputs[0].default_value = tint; col = r.outputs[0]
    mode = d.get("mode", "opaque")
    if mode != "glass": col = mixc("MULTIPLY", 1.0, col, info.outputs["Color"])
    orm = tex("orm", False); rough, metal = d.get("rough", .6), d.get("metal", 0)
    if orm: so = new("SeparateColor"); L.new(orm.outputs[0], so.inputs[0]); rough = math_("MULTIPLY", so.outputs[1], rough); metal = math_("MULTIPLY", so.outputs[2], metal)
    puddle = None
    if d.get("macro") and image(d["macro"], False):          # sampled by world position, like the engine does
        geo = new("NewGeometry"); sp = new("SeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0]); nn = new("SeparateXYZ"); L.new(geo.outputs["True Normal"], nn.inputs[0]); flat = math_("GREATER_THAN", math_("ABSOLUTE", nn.outputs[2], 0), .7); u1 = sp.outputs[0]; v1 = math_("MULTIPLY", sp.outputs[1], -1); u2 = math_("SUBTRACT", sp.outputs[0], sp.outputs[1]); v2 = sp.outputs[2]
        lerp = lambda f, x, y: math_("ADD", math_("MULTIPLY", x, math_("SUBTRACT", 1, f)), math_("MULTIPLY", y, f)); cu, cv = lerp(flat, u2, u1), lerp(flat, v2, math_("MULTIPLY", v1, -1)); cb = new("CombineXYZ"); L.new(math_("DIVIDE", cu, d["macro_m"]), cb.inputs[0]); L.new(math_("DIVIDE", cv, d["macro_m"]), cb.inputs[1]); ma = new("TexImage"); ma.image = image(d["macro"], False); L.new(cb.outputs[0], ma.inputs[0]); sm_ = new("SeparateColor"); L.new(ma.outputs[0], sm_.inputs[0])
        k = math_("MULTIPLY", math_("MULTIPLY", sm_.outputs[0], 2), ma.outputs[1]); kk = new("CombineColor"); [L.new(k, kk.inputs[i]) for i in range(3)]; col = mixc("MULTIPLY", 1.0, col, kk.outputs[0]); rough = math_("ADD", rough, math_("SUBTRACT", sm_.outputs[1], .5), True)
        puddle = math_("DIVIDE", math_("SUBTRACT", sm_.outputs[2], math_("SUBTRACT", 1, wetv)), .2, True) if d.get("wet") else None
    elif d.get("wet"): nz = new("TexNoise"); nz.inputs["Scale"].default_value = 1.1; nz.inputs["Detail"].default_value = 6; g2 = new("NewGeometry"); L.new(g2.outputs["Position"], nz.inputs["Vector"]); puddle = math_("DIVIDE", math_("SUBTRACT", nz.outputs[0], math_("SUBTRACT", 1.02, wetv)), .16, True)
    dk = math_("SUBTRACT", 1, math_("MULTIPLY", dirt, .42)); dc = new("CombineColor"); [L.new(dk, dc.inputs[i]) for i in range(3)]; col = mixc("MULTIPLY", 1.0, col, dc.outputs[0]) if mode != "glass" else col; rough = math_("ADD", rough, math_("MULTIPLY", dirt, .16), True)
    B = new("BsdfPrincipled"); nrm = tex("normal", False)
    if d.get("wet"): damp = math_("MULTIPLY", wetv, d["wet"] * .55); rough = math_("MULTIPLY", rough, math_("SUBTRACT", 1, damp)); wd = math_("SUBTRACT", 1, math_("MULTIPLY", wetv, .35 * d["wet"])); wc = new("CombineColor"); [L.new(wd, wc.inputs[i]) for i in range(3)]; col = mixc("MULTIPLY", 1.0, col, wc.outputs[0])
    if puddle is not None: rough = math_("ADD", math_("MULTIPLY", rough, math_("SUBTRACT", 1, puddle)), math_("MULTIPLY", puddle, .03)); col = mixc("MULTIPLY", puddle, col, (.55, .55, .55, 1))
    if nrm:
        nm = new("NormalMap", uv_map="UV0"); L.new(nrm.outputs[0], nm.inputs["Color"]); st = d.get("normal_scale", 1); (L.new(math_("MULTIPLY", st, math_("SUBTRACT", 1, puddle)), nm.inputs["Strength"]) if puddle is not None else setattr(nm.inputs["Strength"], "default_value", st)); L.new(nm.outputs[0], B.inputs["Normal"])
    L.new(col, B.inputs["Base Color"]); (L.new(rough, B.inputs["Roughness"]) if hasattr(rough, "links") else setattr(B.inputs["Roughness"], "default_value", rough)); (L.new(metal, B.inputs["Metallic"]) if hasattr(metal, "links") else setattr(B.inputs["Metallic"], "default_value", metal))
    if d.get("clearcoat"): B.inputs["Coat Weight"].default_value = d["clearcoat"]; B.inputs["Coat Roughness"].default_value = .08
    if d.get("sheen"): B.inputs["Sheen Weight"].default_value = d["sheen"]
    surf = B.outputs[0]
    if d.get("emissive_scale") and not CLAY:
        e = tex("emissive", True); es = math_("MULTIPLY", info.outputs["Alpha"], d["emissive_scale"]); ec = (*d.get("emissive_color", [1, 1, 1]), 1); L.new(mixc("MULTIPLY", 1.0, e.outputs[0], ec), B.inputs["Emission Color"]) if e else setattr(B.inputs["Emission Color"], "default_value", ec); L.new(es, B.inputs["Emission Strength"])
    if mode == "glass":
        tr = new("BsdfTransparent"); tr.inputs[0].default_value = (*[min(1, q) for q in d.get("tint", [1, 1, 1])], 1); gl = new("BsdfGlossy"); gl.inputs["Roughness"].default_value = .05; fr = new("Fresnel"); fr.inputs[0].default_value = 1.5; mx = new("MixShader"); L.new(fr.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); surf = mx.outputs[0]
        if alb: df = new("BsdfDiffuse"); L.new(alb.outputs[0], df.inputs[0]); m2 = new("MixShader"); L.new(math_("MULTIPLY", alb.outputs[1], .5), m2.inputs[0]); L.new(surf, m2.inputs[1]); L.new(df.outputs[0], m2.inputs[2]); surf = m2.outputs[0]
        if d.get("emissive_scale"): em = new("Emission"); ei = tex("emissive", True); (L.new(ei.outputs[0], em.inputs[0]) if ei else None); em.inputs[1].default_value = d["emissive_scale"]; ad = new("AddShader"); L.new(surf, ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); surf = ad.outputs[0]
    elif mode in ("mask", "blend"):
        tr = new("BsdfTransparent"); mx = new("MixShader"); al = alb.outputs[1] if alb else 1.0; al = math_("GREATER_THAN", al, .5) if mode == "mask" and alb else (al if alb else .3); (L.new(al, mx.inputs[0]) if hasattr(al, "links") else setattr(mx.inputs[0], "default_value", al)); L.new(tr.outputs[0], mx.inputs[1]); L.new(surf, mx.inputs[2]); surf = mx.outputs[0]
    L.new(surf, out.inputs[0]); return M
meshes = {}; missing = set()
def mesh(name):
    if name in meshes: return meshes[name]
    try: d = mesh_data(name, 0); fail = False
    except Exception as e: fail = True; (missing.add(name))
    me = bpy.data.meshes.new(name)
    if fail:
        w, dd, h = P[name]["size"] if name in P else (.5, .5, .5); v = [(x, y, z) for z in (0, h) for y in (-dd / 2, dd / 2) for x in (-w / 2, w / 2)]; me.from_pydata(v, [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]); me.uv_layers.new(name="UV0"); me.materials.append(material("plastic_tint"))
    else:
        v = d["pos"] @ G2B.T; T = d["tri"]; n = len(T); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(n * 3); me.loops.foreach_set("vertex_index", T.ravel().astype(np.int32)); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32)); me.polygons.foreach_set("material_index", d["mat"].astype(np.int32))
        u = me.uv_layers.new(name="UV0"); q = d["uv0"][T.ravel()].copy(); q[:, 1] = 1 - q[:, 1]; u.data.foreach_set("uv", q.astype(np.float32).ravel()); c = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); cc = d["col"][T.ravel()] / 255.0; cc = np.concatenate([cc[:, :3], np.ones((len(cc), 1))], 1); c.data.foreach_set("color", cc.astype(np.float32).ravel()); [me.materials.append(material(k)) for k in d["names"]]; me.update(); me.polygons.foreach_set("use_smooth", np.ones(n, bool)); me.normals_split_custom_set((d["nrm"][T.ravel()] @ G2B.T).astype(np.float32))
    me.validate(clean_customdata=False); meshes[name] = me; return me
ROOFISH = ("arch_deck", "arch_joist", "arch_girder", "arch_bridging", "arch_ceiling", "arch_lids", "arch_sky", "arch_moon", "arch_canopy", "sprinkler", "duct", "lamp_highbay", "arch_portal", "arch_soffit", "arch_wires", "arch_tray", "sign_", "banner", "arch_pocket", "trailer_box", "arch_hang")
from mathutils import Matrix
C4 = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); CI = C4.inverted()
for k, i in enumerate(m["inst"]):
    n = m["names"][i["mesh"]]
    if (TOP or "--no-roof" in a) and n.startswith(ROOFISH): continue
    if "--only" in a and not any(n.startswith(q) for q in opt("--only").split(",")): continue
    o = bpy.data.objects.new(f"{n}.{k}", mesh(n)); x = i["x"].reshape(3, 4).tolist(); o.matrix_world = C4 @ Matrix((*x, (0, 0, 0, 1))) @ CI; lv = 0.0 if int(i["group"]) in OFF else 1.0; o.color = (*i["tint"][:3].tolist(), float(i["tint"][3]) * lv); sc.collection.objects.link(o)
for k in m["mark"]:                                         # the game slides these; here they stand half open
    if k["kind"] == b"door":
        for sd in (-1, 1): yaw = float(k["yaw"]); sh = sd * float(k["a"]) * (.25 + .46 * .35); o = bpy.data.objects.new("leaf", mesh("arch_door_leaf")); c, s_ = math.cos(yaw), math.sin(yaw); p = k["pos"] + np.array([c * sh + s_ * .03 * sd, 0, -s_ * sh + c * .03 * sd]); o.matrix_world = C4 @ Matrix(((c, 0, s_, p[0]), (0, 1, 0, p[1]), (-s_, 0, c, p[2]), (0, 0, 0, 1))) @ CI; sc.collection.objects.link(o)
print("instances", len(m["inst"]), "meshes", len(meshes), "missing", sorted(missing), round(time.time() - t0, 1), "s")
if not CLAY:
    for k, l in enumerate(m["light"]):
        if int(l["group"]) in OFF or l["intensity"] <= 0: continue
        ty = int(l["type"]); L = bpy.data.lights.new(f"L{k}", ("POINT", "SPOT", "AREA")[ty]); I = float(l["intensity"]); L.color = l["color"].tolist(); L.energy = I * math.pi * (4 if ty < 2 else 1)
        if ty == 2: L.shape = "RECTANGLE"; L.size, L.size_y = (max(.02, float(q)) for q in l["size"])
        else: L.shadow_soft_size = max(.01, float(l["size"][0]))
        if ty == 1: ang = math.acos(float(l["cos_out"])); L.spot_size = 2 * ang; L.spot_blend = 1 - math.acos(float(l["cos_in"])) / ang
        o = bpy.data.objects.new(f"L{k}", L); d = G2B @ l["dir"].astype(float); p = G2B @ l["pos"].astype(float); up = np.array([0, 0, 1.0]) if abs(d[2]) < .95 else np.array([0, 1.0, 0]); z = -d / np.linalg.norm(d); x = np.cross(up, z); x /= np.linalg.norm(x); y = np.cross(z, x); o.matrix_world = Matrix([[x[0], y[0], z[0], p[0]], [x[1], y[1], z[1], p[1]], [x[2], y[2], z[2], p[2]], [0, 0, 0, 1]]); sc.collection.objects.link(o)
if CLAY:                                                    # even white light under every roof, from above and from below
    for x, z, y, a_, b_ in [(-40 + 16 * i, -24 + 16 * k, 6.5, 13, 13) for i in range(6) for k in range(4)] + [(-10 + 20 * i, -39, 4.6, 16, 10) for i in range(2)] + [(-56, 1, 4.6, 12, 16), (40, 27, 2.8, 12, 8), (0, 30, 2.8, 14, 3), (-50, 21, 3.4, 2, 14), (-33, -34, 2.9, 20, 2), (25, -34, 2.9, 4, 2)]:
        for up in (0, 1):
            L = bpy.data.lights.new("clay", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = a_, b_; L.energy = a_ * b_ * (5.0 if not up else 2.2); L.color = (1, 1, 1); o = bpy.data.objects.new("clay", L); o.location = (x, -z, y if not up else .4); o.rotation_euler = (math.pi if up else 0, 0, 0); o.visible_camera = False; o.visible_glossy = False; sc.collection.objects.link(o)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
if CLAY or TOP: bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .55 if CLAY else .10
elif 0 in OFF: bg.inputs[1].default_value = 0
else:                                                       # backdrop: preview_sky.png, u = 0 north and growing to the west, v = 0 horizon to 1 straight up
    T = w.node_tree; N = T.nodes; nd = lambda t, **k: (lambda n: ([setattr(n, a_, b_) for a_, b_ in k.items()], n)[1])(N.new("ShaderNode" + t)); mt = lambda op, *q: (lambda n: ([T.links.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v) for i, v in enumerate(q)], n.outputs[0])[1])(nd("Math", operation=op))
    sp = nd("SeparateXYZ"); T.links.new(nd("TexCoord").outputs["Generated"], sp.inputs[0]); u = mt("DIVIDE", mt("ARCTAN2", mt("MULTIPLY", sp.outputs[0], -1), sp.outputs[1]), math.tau); v = mt("DIVIDE", mt("ARCSINE", mt("MAXIMUM", sp.outputs[2], .002)), math.pi / 2); cb = nd("CombineXYZ"); T.links.new(u, cb.inputs[0]); T.links.new(v, cb.inputs[1]); im = nd("TexImage"); im.image = bpy.data.images.load(os.path.join(HERE, "preview_sky.png")); T.links.new(cb.outputs[0], im.inputs[0]); T.links.new(im.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .34
if HAZE and not CLAY:
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 4.2)); o = bpy.context.object; o.scale = (140, 150, 8.6); M = bpy.data.materials.new("haze"); M.use_nodes = True; N = M.node_tree.nodes; N.clear(); v = N.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = HAZE; v.inputs["Anisotropy"].default_value = .45; ou = N.new("ShaderNodeOutputMaterial"); M.node_tree.links.new(v.outputs[0], ou.inputs["Volume"]); o.data.materials.append(M)
sc.render.engine = "CYCLES"; cy = sc.cycles
CPU = "--cpu" in a
if CPU: cy.device = "CPU"; sc.render.threads_mode = "FIXED"; sc.render.threads = int(opt("--threads", 5))
elif bx: bx.use_gpu()
cy.samples = SPP; cy.denoiser = "OPENIMAGEDENOISE"; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.max_bounces = 7; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transparent_max_bounces = 16; cy.sample_clamp_indirect = 4; cy.caustics_reflective = cy.caustics_refractive = False; cy.use_light_tree = True; cy.volume_max_steps = 128
sc.render.use_simplify = True
try: cy.texture_limit_render = opt("--limit-tex", "1024")
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = EV; sc.render.image_settings.file_format = "PNG"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.clip_start = .05; cam.data.clip_end = 1500
def shot(name, x, y, z, yaw, pitch, fov): cam.data.type = "PERSP"; cam.location = (x, -z, y); cam.rotation_euler = (math.pi / 2 + pitch, 0, yaw); cam.data.angle_y = fov; sc.render.filepath = os.path.join(OUT, name + ".png"); t = time.time(); bpy.ops.render.render(write_still=True); print("wrote", sc.render.filepath, round(time.time() - t, 1), "s")
if TOP:
    x0, x1, z0, z1 = (float(q) for q in opt("--area", "-66,64,-60,44").split(",")); cam.data.type = "ORTHO"; cam.data.ortho_scale = z1 - z0; sc.render.resolution_x, sc.render.resolution_y = int((x1 - x0) * TOP), int((z1 - z0) * TOP); cam.location = ((x0 + x1) / 2, -(z0 + z1) / 2, 60); cam.rotation_euler = (0, 0, 0); sc.render.filepath = os.path.join(OUT, opt("--name", "top") + ".png"); bpy.ops.render.render(write_still=True); print("wrote", sc.render.filepath)
CAMS = {c["name"].decode(): (*c["pos"].tolist(), float(c["yaw"]), float(c["a"]), float(c["b"])) for c in m["mark"] if c["kind"] == b"camera"}
for n in (opt("--cams", "") or "").split(","):
    if n == "all": [shot(k, *v) for k, v in CAMS.items()]
    elif n: shot(n + opt("--suffix", ""), *CAMS[n])
for i, q in enumerate(a):
    if q == "--cam": n, v = a[i + 1].split(":"); x, y, z, yw, pt, fv = (float(k) for k in v.split(",")); shot(n, x, y, z, math.radians(yw), math.radians(pt), math.radians(fv))

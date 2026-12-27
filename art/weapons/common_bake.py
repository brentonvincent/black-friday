"""Black Friday - GPU half of the weapon toolkit. Started by common.py on the work file that Gun.finish() saved:
    blender -b <gun>.blend -P common_bake.py -- bake|clay|shots|icon|world <gun> <workdir> <role> [--views a,b] [--fit att_holo] [--spp n] [--size WxH]
bake   writes the mesh maps the paint step needs (rounded-edge normal, occlusion, cavity, edges) as .npy into the work folder.
clay   quick pictures of the shape with flat stand-in materials. shots = pictures with the final textures in a dark, wet store set. icon = HUD silhouette.
world  exports <gun>_world.bfm, see common_world.py."""
import bpy, os, sys, json, math, time
import numpy as np
from mathutils import Matrix, Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "lib"))
import bfexport as bx
from common import ROOT, preview_dir

TEXOUT = os.path.join(ROOT, "art", "out", "tex")


def device(spp, denoise=True):
    """Graphics card when started through gpu.sh, otherwise six processor threads (clay pictures never wait for the card)."""
    if O.get("cpu"):
        s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = spp; s.cycles.use_denoising = denoise; s.render.threads_mode = 'FIXED'; s.render.threads = 6
    else: bx.use_gpu(spp, denoise)


def args():
    a = sys.argv[sys.argv.index("--") + 1:]; o = dict(stage=a[0], name=a[1], work=a[2], role=a[3], views="", fit="", spp=0, size="", suffix="", env="store", cpu="")
    i = 4
    while i < len(a): o[a[i][2:]] = a[i + 1]; i += 2
    return o


# ---------------------------------------------------------------------- bake
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt


def bake(o):
    spec = json.load(open(os.path.join(o["work"], o["name"] + ".json"))); size = spec["tex"] * 2; W = o["work"]; sc = bpy.context.scene; device(1, False); sc.cycles.use_adaptive_sampling = False
    obs = []
    for i, (k, p) in enumerate(spec["parts"].items()):              # one object, parts spread out so they do not shade each other
        ob = bpy.data.objects.get(p["name"])
        if not ob: continue
        me = ob.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); g = co * 1000 + np.array(p["origin"], np.float32)
        if spec["extra"].get("clear_glass"):                        # lenses let light through: move them out of the way, or everything behind them turns black
            mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); lens = [k for k, m in enumerate(me.materials) if m and "glass" in m.name]
            co[lv.reshape(-1, 3)[np.isin(mi, lens)].reshape(-1)] = (0, 0, -90); me.vertices.foreach_set("co", co.reshape(-1)); me.update()
        si = np.empty(len(me.polygons) * 3, np.float32); me.attributes["ids"].data.foreach_get("vector", si); dup = np.array([x.get("dup", False) for x in spec["solids"]])[si.reshape(-1, 3)[:, 0].astype(int) - 1]      # second users of a shared UV area shade others but are not baked
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); uv[np.repeat(dup, 3)] += 4; me.uv_layers[0].data.foreach_set("uv", uv.reshape(-1))
        a = me.attributes.new("gp", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", g.reshape(-1)); me.transform(Matrix.Scale(1000, 4)); ob.location = (i * 1500, 0, 0); obs.append(ob)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for ob in obs: ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    imgs = {}

    def run(key, spp, build, kind='EMIT', res=size):
        t = time.time(); img = bpy.data.images.new(key, res, res, alpha=False, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
        m, nt = node_mat("bake_" + key); out = nt.nodes.new("ShaderNodeOutputMaterial"); tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img; nt.nodes.active = tn; build(nt, out)
        skip, _ = node_mat("bake_skip"); si = bpy.data.images.new("skip", 8, 8); sn = skip.node_tree.nodes.new("ShaderNodeTexImage"); sn.image = si; skip.node_tree.nodes.active = sn
        for ob in obs:
            for i, s in enumerate(ob.data.materials): ob.data.materials[i] = m if names[ob.name][i] == spec["material"] or names[ob.name][i] in spec["extra"].get("same_uv", []) else skip
        sc.cycles.samples = spp
        bpy.ops.object.bake(type=kind, normal_space='TANGENT', margin=0, use_clear=True, target='IMAGE_TEXTURES') if kind == 'NORMAL' else bpy.ops.object.bake(type=kind, margin=0, use_clear=True, target='IMAGE_TEXTURES')
        px = np.empty(res * res * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(res, res, 4)[::-1, :, :3].copy(); np.save(os.path.join(W, f"{o['name']}_{key}.npy"), px.astype(np.float16)); bpy.data.images.remove(img); bpy.data.materials.remove(m)
        print(f"[bake] {o['name']} {key} {res} px, {spp} samples, {time.time() - t:.1f} s")
    names = {ob.name: [m.name if m else "" for m in ob.data.materials] for ob in obs}
    N = lambda nt, t: nt.nodes.new(t)

    def emit(nt, out, sock):
        e = N(nt, "ShaderNodeEmission"); nt.links.new(sock, e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])

    def occ(nt, out):
        c = N(nt, "ShaderNodeCombineXYZ")
        for i, (d, ins) in enumerate(((45.0, False), (3.0, False), (1.1, True))):
            a = N(nt, "ShaderNodeAmbientOcclusion"); a.samples = 8; a.inside = ins; a.only_local = True; a.inputs["Distance"].default_value = d; nt.links.new(a.outputs["AO"], c.inputs[i])
        emit(nt, out, c.outputs[0])

    def occ2(nt, out):
        c = N(nt, "ShaderNodeCombineXYZ")
        for i, (d, ins) in enumerate(((3.6, True), (12.0, False), (12.0, True))):
            a = N(nt, "ShaderNodeAmbientOcclusion"); a.samples = 8; a.inside = ins; a.only_local = True; a.inputs["Distance"].default_value = d; nt.links.new(a.outputs["AO"], c.inputs[i])
        emit(nt, out, c.outputs[0])

    def bev(nt, out):
        b = N(nt, "ShaderNodeBevel"); b.samples = 8; b.inputs["Radius"].default_value = spec["extra"].get("round", .45); s = N(nt, "ShaderNodeBsdfDiffuse"); nt.links.new(b.outputs[0], s.inputs["Normal"]); nt.links.new(s.outputs[0], out.inputs[0])
    lo = bool(o["cpu"])                                                 # 8 rays per sample; the painter smooths what is left of the noise. Position, normal and ids are rasterized by the painter itself
    run("occ", 10 if lo else 18, occ, res=size // 2); run("occ2", 8 if lo else 12, occ2, res=size // 2); run("bev", 6 if lo else 12, bev, 'NORMAL')


# ---------------------------------------------------------------------- materials for pictures
CLAY = dict(alu=(.10, .10, .105, 1, .42), steel=(.16, .16, .17, 1, .38), steel_dark=(.09, .09, .095, 1, .45), steel_bright=(.55, .54, .52, 1, .3), blued=(.05, .055, .075, 1, .25), polymer=(.03, .03, .032, 0, .55), polymer_tan=(.22, .17, .11, 0, .55), polymer_grey=(.09, .092, .095, 0, .55),
            rubber=(.02, .02, .02, 0, .8), wood=(.20, .085, .035, 0, .38), brass=(.72, .5, .2, 1, .28), copper=(.75, .36, .22, 1, .3), glass_dark=(.01, .012, .015, 0, .08), paint_orange=(.75, .18, .03, 0, .5), paint_white=(.7, .69, .65, 0, .5), paint_red=(.5, .03, .02, 0, .5), optic=(.02, .02, .03, 0, .05))


def principled(name, base=(.5, .5, .5), metal=0.0, rough=.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough; return m, nt, b


def glass_mat(name, tint=(.35, .5, .6), rough=.03, clear=.82):
    """Thin coated lens: mostly see-through with a coloured reflection, like the engine's glass mode."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); t = nt.nodes.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.93, .96, .95, 1); g = nt.nodes.new("ShaderNodeBsdfGlossy"); g.inputs["Color"].default_value = (*tint, 1); g.inputs["Roughness"].default_value = rough
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .25; mx = nt.nodes.new("ShaderNodeMixShader"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 1 - clear; mr.inputs[4].default_value = .9; nt.links.new(lw.outputs["Fresnel"], mr.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); return m


def textured(name, tex):
    p = lambda k: os.path.join(TEXOUT, f"{tex}_{k}.png")
    m, nt, b = principled(name)
    if not os.path.exists(p("a")): return m
    def img(k, col): n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(p(k), check_existing=True); n.image.colorspace_settings.name = col; return n
    a = img("a", "sRGB"); nt.links.new(a.outputs[0], b.inputs["Base Color"]); r = img("orm", "Non-Color"); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(r.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs["Roughness"]); nt.links.new(s.outputs[2], b.inputs["Metallic"])
    n = img("n", "Non-Color"); nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if os.path.exists(p("e")): e = img("e", "sRGB"); nt.links.new(e.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0
    return m


def load_materials():
    d = {}
    for f in sorted(os.listdir(os.path.join(ROOT, "data", "materials"))):
        if f.endswith(".json"):
            try: d.update(json.load(open(os.path.join(ROOT, "data", "materials", f))))
            except Exception as e: print("[shot] skipped", f, e)
    return d


def dress(clay):
    """Give every material in the scene a look: flat stand-ins per solid (clay) or the engine's own material files."""
    lib = load_materials()
    for m in list(bpy.data.materials):
        if m.name.startswith("set_"): continue
        d = lib.get(m.name.split(".0")[0], {})
        if d.get("mode") == "glass": glass_mat(m.name, tuple(d.get("tint", (.4, .5, .6))), d.get("rough", .04))
        elif d.get("emissive_scale", 0) > 0 and "emissive" not in d:
            _, nt, b = principled(m.name, d.get("tint", (.1, .1, .1)), 0, d.get("rough", .4)); b.inputs["Emission Color"].default_value = (*d.get("emissive_color", (1, 1, 1)), 1); b.inputs["Emission Strength"].default_value = d["emissive_scale"]
        elif "albedo" in d and not clay: textured(m.name, d["albedo"].split("tex/")[-1][:-2])
        elif not clay and os.path.exists(os.path.join(TEXOUT, m.name + "_a.png")): textured(m.name, m.name)
        else: principled(m.name, tuple(d.get("tint", (.06, .06, .065))), d.get("metal", 0), d.get("rough", .5))
    if clay:
        spec = json.load(open(os.path.join(O["work"], O["name"] + ".json"))); tab = np.array([CLAY.get(s["mat"], CLAY["steel"]) for s in spec["solids"]], float)
        for ob in bpy.data.objects:
            if ob.type != 'MESH' or "ids" not in ob.data.attributes: continue
            me = ob.data; v = np.empty(len(me.polygons) * 3, np.float32); me.attributes["ids"].data.foreach_get("vector", v); si = np.clip(v.reshape(-1, 3)[:, 0].astype(int) - 1, 0, len(tab) - 1)
            c = me.attributes.new("clay_c", "FLOAT_COLOR", "CORNER"); q = np.concatenate([tab[si, :3], np.ones((len(si), 1))], 1).repeat(3, 0); c.data.foreach_set("color", q.astype(np.float32).reshape(-1)); r = me.attributes.new("clay_r", "FLOAT_VECTOR", "FACE"); r.data.foreach_set("vector", np.stack([tab[si, 3], tab[si, 4], np.zeros(len(si))], 1).astype(np.float32).reshape(-1))
        m, nt, b = principled("clay"); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "clay_c"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"]); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "clay_r"; s = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(a.outputs["Vector"], s.inputs[0]); nt.links.new(s.outputs[0], b.inputs["Metallic"]); nt.links.new(s.outputs[1], b.inputs["Roughness"])
        bv = nt.nodes.new("ShaderNodeBevel"); bv.samples = 6; bv.inputs["Radius"].default_value = .00045; nt.links.new(bv.outputs[0], b.inputs["Normal"])
        for ob in bpy.data.objects:
            if ob.type == 'MESH' and "clay_c" in ob.data.attributes:
                for i, x in enumerate(ob.data.materials):
                    if x.name in (spec["material"], *spec["extra"].get("same_uv", [])): ob.data.materials[i] = m


# ---------------------------------------------------------------------- the dark store set
def area(loc, target, size, power, color):
    l = bpy.data.lights.new("set_l", 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = color; o = bpy.data.objects.new("set_l", l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o


def setbox(lo, hi, mat):
    v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; me = bpy.data.meshes.new("set_b"); me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(mat); o = bpy.data.objects.new("set_b", me); bpy.context.scene.collection.objects.link(o); return o


def store(eye=1.55):
    """A slice of the store around the gun: wet dark concrete, shelves in the dark, a warm lamp above, cold light from a skylight, a few small bright things to reflect. Units metres, floor at -eye."""
    f, nt, b = principled("set_floor", (.055, .052, .048), 0, .2); tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .8; n.inputs["Detail"].default_value = 8; nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); r = nt.nodes.new("ShaderNodeMapRange"); r.inputs[1].default_value = .35; r.inputs[2].default_value = .7; r.inputs[3].default_value = .06; r.inputs[4].default_value = .42; nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"])
    z = -eye; setbox((-14, -10, z - .1), (14, 26, z), f); dark, _, _ = principled("set_dark", (.02, .021, .024), 0, .6); card, _, _ = principled("set_card", (.23, .15, .085), 0, .85); goods, _, _ = principled("set_goods", (.10, .045, .03), 0, .5); steel, _, _ = principled("set_steel", (.05, .055, .06), .6, .45)
    rnd = np.random.default_rng(4)
    for x in (-4.6, -1.9, 2.4, 5.2, 8.2):
        for y in (5.5, 9.5, 13.5):
            setbox((x - .45, y, z), (x + .45, y + 3.0, z + .12), dark); setbox((x - .03, y, z), (x + .03, y + 3.0, z + 2.2), dark)
            for h in (.55, 1.0, 1.45, 1.9):
                setbox((x - .45, y, z + h), (x + .45, y + 3.0, z + h + .03), steel); t = y
                while t < y + 2.8: w = rnd.uniform(.12, .4); (rnd.random() < .72) and setbox((x - .42, t, z + h + .03), (x + .42, t + w - .02, z + h + .03 + rnd.uniform(.15, .36)), card if rnd.random() < .5 else goods); t += w
    for k in range(5): a = k % 3; setbox((1.25 + .47 * a, 3.6 + (k // 3) * .1, z + .14 + .42 * (k // 3)), (1.69 + .47 * a, 4.1, z + .54 + .42 * (k // 3)), card)
    setbox((-14, 20, z), (14, 20.3, 5), dark); setbox((-14, -10, 6.3), (14, 26, 6.5), dark); setbox((-9.5, -10, z), (-9.3, 26, 5), dark); setbox((11, -10, z), (11.2, 26, 5), dark)
    def lamp(p, s, e, c): m, nt, b = principled("set_lamp%d" % len(bpy.data.materials), (.5, .5, .5)); b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = e; setbox([p[i] - s[i] / 2 for i in range(3)], [p[i] + s[i] / 2 for i in range(3)], m)
    warm = (1.0, .72, .42); cold = (.42, .60, 1.0)
    for p in ((-1.2, 1.6, 4.4), (3.5, 6, 4.4), (-3.5, 9, 4.4), (.8, 13, 4.4)): lamp(p, (.3, 1.4, .04), 26, warm)
    lamp((-7.5, 4, 5.9), (3, 6, .02), 2.6, cold); lamp((4.2, 14.2, .4), (1.2, .02, .7), 5, (.35, .55, 1.0)); lamp((-9.25, 6, .6), (.02, 1.6, .5), 5, (1, .2, .06)); lamp((-3.0, 19.9, 1.6), (2.2, .02, .5), 2.2, (1, .55, .25))
    area((-.9, .9, 2.6), (0, .15, 0), (.5, 1.3), 34, warm); area((-3.2, -.6, 2.6), (0, .1, 0), (2.2, 2.2), 30, cold); area((2.8, 2.4, 1.2), (0, .2, 0), (.5, 1.2), 7, (1, .62, .34)); area((.6, -1.7, .9), (0, 0, 0), (1.6, .8), 2.6, (.62, .72, 1.0))
    w = bpy.data.worlds.new("set_w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.010, .013, .02, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0; bpy.context.scene.world = w


def studio():
    """Neutral grey light for checking shapes and icons."""
    w = bpy.data.worlds.new("set_w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.12, .125, .135, 1); bpy.context.scene.world = w
    area((-1.2, .5, 1.6), (0, .15, 0), (1.2, 1.2), 26, (1, .97, .92)); area((1.4, -.5, 1.0), (0, .15, 0), (1.0, 1.6), 14, (.8, .88, 1)); area((0, .2, -1.4), (0, .15, 0), (1.5, 1.5), 4, (1, 1, 1)); area((-.4, 1.9, .5), (0, .1, 0), (.8, .8), 10, (1, 1, 1)); area((-1.6, -1.2, .25), (0, .1, 0), (.4, 1.4), 9, (1, 1, 1))


# View name -> function(info) giving camera position, target or matrix, vertical field of view. Metres, gun space.
def cam_look(p, t, fov, up=(0, 0, 1), roll=0.0): return dict(p=p, t=t, fov=fov, roll=roll)


def views(I):
    lo, hi = I["lo"], I["hi"]; c = (lo + hi) / 2; L = max(hi[1] - lo[1], .16); s = I["sock"]; eye = s.get("iron_eye", (0, -.18, .14)); rail = s.get("sight", (0, 0, .1)); m = s.get("muzzle", (0, hi[1], .07))
    fit = 1.12 * max(L, 1.7778 * (hi[2] - lo[2])) / 2 / math.tan(math.radians(14)) / 1.7778; L = max(L, 1.35 * (hi[2] - lo[2])); e = lambda dx, dy, dz, k=1.0: tuple(c + np.array((dx, dy, dz)) * k)
    return {
        # the gun as the player holds it: offset right and down, turned a little so the barrel converges on the crosshair
        "hip": dict(hold=I["hold"], fov=65), "aim": dict(p=eye, t=(eye[0], eye[1] + 1, eye[2]), fov=65), "aimz": dict(p=eye, t=(eye[0], eye[1] + 1, eye[2]), fov=22),
        "optic": dict(p=I.get("eye", eye), t=(I.get("eye", eye)[0], I.get("eye", eye)[1] + 1, I.get("eye", eye)[2]), fov=50),
        "left": dict(p=e(-fit, 0, .02), t=tuple(c), fov=28), "right": dict(p=e(fit, 0, .02), t=tuple(c), fov=28), "top": dict(p=e(0, -.001, fit), t=tuple(c), fov=28),
        "front": dict(p=e(-.32 * L, 1.02 * L, .16 * L), t=tuple(c + np.array((0, .1 * L, 0))), fov=32), "back": dict(p=e(-.42 * L, -1.0 * L, .34 * L), t=tuple(c), fov=32), "rightq": dict(p=e(.55 * L, -.75 * L, .3 * L), t=tuple(c), fov=36), "leftq": dict(p=e(-.8 * L, .55 * L, .28 * L), t=tuple(c), fov=36),
        "close": dict(p=(-.17, -.02 + I["mid"][1] - .06, I["mid"][2] + .10), t=tuple(I["mid"]), fov=36), "closer": dict(p=(.17, -.02 + I["mid"][1] - .02, I["mid"][2] + .07), t=tuple(I["mid"]), fov=36),
        "rear": dict(p=(-.09, lo[1] * .35 - .12, rail[2] + .10), t=(0, .12, rail[2] - .04), fov=46), "muz": dict(p=(-.14, m[1] + .10, m[2] + .06), t=(0, m[1] - .06, m[2]), fov=32), "under": dict(p=e(-.5 * L, -.2 * L, -.8 * L), t=tuple(c), fov=36),
        "grip": dict(p=(-.26, -.10, .02), t=(0, .0, -.02), fov=34), "stockv": dict(p=(-.30, lo[1] - .06, .16), t=(0, lo[1] * .6, .03), fov=34),
    }


def render(path, v, size, spp):
    sc = bpy.context.scene; cam = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", cam); sc.collection.objects.link(o); cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(v["fov"]); cam.clip_start = .012; o.location = v["p"]; o.rotation_euler = (Vector(v["t"]) - Vector(v["p"])).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100; sc.cycles.samples = spp; sc.render.filepath = path; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o); print("[shot]", path)


def scene_info(spec):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and "ids" in ob.data.attributes and not ob.hide_render:
            for v in ob.bound_box: w = np.array(ob.matrix_world @ Vector(v)); lo = np.minimum(lo, w); hi = np.maximum(hi, w)
    s = {x[0]: tuple(np.array(x[1]) * .001) for x in spec["sockets"] if x[4] == "body"}; ex = spec["extra"]
    return dict(lo=lo, hi=hi, sock=s, hold=ex.get("hold", dict(pos=(.085, .235, -.155), yaw=2.6, pitch=2.2, roll=-1.0)), mid=np.array(ex.get("mid", (0, 40, 60))) * .001, eye=tuple(np.array(ex["eye"]) * .001) if "eye" in ex else s.get("iron_eye", (0, -.18, .14)))


def fit_parts(spec, names):
    """Bring attachments into the scene at the gun's sockets, as the game does."""
    sk = {x[0]: x for x in spec["sockets"]}; eye = None
    for n in names:
        base = n.split(":")[0]; at = n.split(":")[1] if ":" in n else dict(att_suppressor="suppressor", att_grip="under", att_laser="laser").get(base, "sight")
        if at not in sk: print("[shot] no socket", at); continue
        f = os.path.join(O["work"], base + ".blend"); sp = json.load(open(os.path.join(O["work"], base + ".json")))
        with bpy.data.libraries.load(f) as (src, dst): dst.objects = [x for x in src.objects if x.startswith(base)]
        _, p, fw, up, on = sk[at]; fw, up = Vector(fw).normalized(), Vector(up).normalized(); up = (up - fw * up.dot(fw)).normalized(); m = Matrix((fw.cross(up), fw, up)).transposed().to_4x4(); m.translation = Vector(p) * .001
        for ob in dst.objects:
            if ob is None: continue
            bpy.context.scene.collection.objects.link(ob); ob.matrix_world = m @ ob.matrix_basis
        for x in sp["sockets"]:
            if x[0] == "eye": eye = tuple(m @ (Vector(x[1]) * .001))
    return eye


def shots(o, clay):
    spec = json.load(open(os.path.join(o["work"], o["name"] + ".json"))); sc = bpy.context.scene; ex = spec["extra"]
    for ob in bpy.data.objects:                                     # alternative parts stay out of the picture
        if ob.type == 'MESH' and any(ob.name == spec["parts"][k]["name"] for k in ex.get("hidden", []) if k in spec["parts"]): ob.hide_render = True
    eye = fit_parts(spec, [x for x in o["fit"].split(",") if x]) if o["fit"] else None
    if o["fit"] and any(x.split(":")[0] in ("att_reddot", "att_holo", "att_scope4", "att_reddot_low") for x in o["fit"].split(",")):
        for ob in bpy.data.objects:                                 # an optic folds the iron sights, see README
            if ob.type != 'MESH': continue
            if ob.name == spec["name"]:
                k = [i for i, m in enumerate(ob.data.materials) if m.name.endswith("_irons")]
                if k: import bmesh; bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in k], context='FACES'); bm.to_mesh(ob.data); bm.free()
            if ob.name == spec["name"] + "_irons_down": ob.hide_render = False
    I = scene_info(spec)
    if eye: I["eye"] = eye
    dress(clay); (studio if o["env"] == "studio" else store)(); spp = int(o["spp"] or (24 if clay else 96)); device(spp); sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 6; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [x.name for x in type(sc.view_settings).bl_rna.properties['look'].enum_items] else 'None'; sc.view_settings.exposure = float(ex.get("exposure", .35))
    size = tuple(int(x) for x in o["size"].split("x")) if o["size"] else ((960, 540) if clay else (1280, 720)); V = views(I); V.update({k: v for k, v in ex.get("views", {}).items()}); want = [x for x in o["views"].split(",") if x] or (["hip", "left", "right", "aim"] if clay else ["hip", "aim", "left", "right", "front", "close"])
    gun = [ob for ob in bpy.data.objects if ob.type == 'MESH' and "ids" in ob.data.attributes]; base = {ob.name: ob.matrix_world.copy() for ob in gun}; D = preview_dir(o["role"])
    for n in want:
        v = dict(V[n])
        if "hold" in v:                                             # camera at the origin looking down +Y, gun moved into the hands
            h = v["hold"]; m = Matrix.Translation(Vector(h["pos"])) @ Euler((math.radians(h.get("pitch", 0)), math.radians(h.get("roll", 0)), math.radians(h.get("yaw", 0)))).to_matrix().to_4x4(); v.update(p=(0, 0, 0), t=(0, 1, 0))
            for ob in gun: ob.matrix_world = m @ base[ob.name]
        render(os.path.join(D if not clay else o["work"], f"{o['name']}_{'clay_' if clay else ''}{n}{o['suffix']}.png"), v, size, spp)
        if "hold" in v:
            for ob in gun: ob.matrix_world = base[ob.name]


def icon(o):
    """White side silhouette with thin see-through lines between the parts, muzzle to the left like the HUD in docs/ref, 512 x 192."""
    spec = json.load(open(os.path.join(o["work"], o["name"] + ".json"))); ex = spec["extra"]; sc = bpy.context.scene
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and any(ob.name == spec["parts"][k]["name"] for k in ex.get("hidden", []) if k in spec["parts"]): ob.hide_render = True
    for hinge, (deg, *others) in ex.get("icon_pose", {}).items():                      # a gun that breaks open shows it: {"barrels": (degrees down, parts that go along)}
        o3 = Vector(np.array(spec["parts"][hinge]["origin"]) * .001); bpy.context.view_layer.update(); turn = Matrix.Translation(o3) @ Matrix.Rotation(math.radians(-deg), 4, 'X') @ Matrix.Translation(-o3)
        for p in (hinge, *others): ob = bpy.data.objects[spec["parts"][p]["name"]]; ob.matrix_world = turn @ ob.matrix_world
        bpy.context.view_layer.update()
    I = scene_info(spec); lo, hi = I["lo"], I["hi"]; c = (lo + hi) / 2; W, H = 512, 192; k = 4; pad = 14
    device(16, False); sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '32'
    m, nt = node_mat("icon"); out = nt.nodes.new("ShaderNodeOutputMaterial"); g = nt.nodes.new("ShaderNodeNewGeometry"); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "ids"; s = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(a.outputs["Vector"], s.inputs[0]); p = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], p.inputs[0]); n = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["True Normal"], n.inputs[0]); cc = nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(s.outputs[0], cc.inputs[0]); nt.links.new(p.outputs[0], cc.inputs[1]); nt.links.new(n.outputs[0], cc.inputs[2]); e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(cc.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])
    for ob in bpy.data.objects:
        if ob.type == 'MESH':
            for i in range(len(ob.data.materials)): ob.data.materials[i] = m
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); cam.type = 'ORTHO'; sc.camera = co; co.location = (-3, c[1], c[2]); co.rotation_euler = (math.pi / 2, 0, -math.pi / 2); sp = max((hi[1] - lo[1]) / (W - 2 * pad), (hi[2] - lo[2]) / (H - 2 * pad)); cam.ortho_scale = sp * W
    sc.render.resolution_x, sc.render.resolution_y = W * k, H * k; sc.cycles.samples = 1; sc.cycles.pixel_filter_type = 'BOX'; tmp = os.path.join(o["work"], "icon.exr"); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(tmp); im.colorspace_settings.name = 'Non-Color'; px = np.empty(W * k * H * k * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(H * k, W * k, 4)[::-1]; cov = px[..., 3] > .5; sid = np.where(cov, np.round(px[..., 0]), -1); depth = np.where(cov, px[..., 1] * 1000, 50.0); nx = np.where(cov, np.abs(px[..., 2]), 1)
    tag = np.array([0] + [hash_(s) for s in spec["solids"]], float); pid = np.where(cov, tag[np.clip(sid, 0, len(tag) - 1).astype(int)], -1); line = np.zeros_like(cov); th = ex.get("icon_step", 1.6)
    slope = np.minimum(sp * 1000 / k * np.sqrt(np.maximum(0, 1 - nx * nx)) / np.maximum(nx, .02), 40)                  # depth change per sample that the tilt of the surface alone explains (round edges are no lines)
    for ax in (0, 1):
        for d in (1, -1): line |= cov & np.roll(cov, d, ax) & ((np.roll(depth, d, ax) - depth) > th + 1.6 * np.maximum(slope, np.roll(slope, d, ax)))
    near = sum(np.roll(np.roll(line, dy, 0), dx, 1).astype(np.int16) for dy in range(-4, 5) for dx in range(-4, 5)); line &= near >= 7                       # single specks go, lines stay
    r = ex.get("icon_line", 3); fat = line.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r: fat |= np.roll(np.roll(line, dy, 0), dx, 1)
    al = np.where(cov, np.where(fat, .12, 1.0), 0.0).astype(np.float32); al = al.reshape(H, k, W, k).mean((1, 3)); res = np.ones((H, W, 4), np.float32); res[..., 3] = al; out = bpy.data.images.new("iconout", W, H, alpha=True); out.pixels.foreach_set(res[::-1].reshape(-1)); d = os.path.join(TEXOUT, "ui"); os.makedirs(d, exist_ok=True); f = os.path.join(d, ex.get("icon", "icon_" + o["name"].split("_", 1)[1]) + ".png"); out.filepath_raw = f; out.file_format = 'PNG'; out.save(); os.remove(tmp); print("[shot] icon", f, f"coverage {al.mean():.2f}")


def hash_(s): return (s["part"] + s["tag"]).__hash__() % 997


O = args()
{"bake": lambda: bake(O), "clay": lambda: shots(O, True), "shots": lambda: shots(O, False), "icon": lambda: icon(O), "world": lambda: __import__("common_world").export_world(json.load(open(os.path.join(O["work"], O["name"] + ".json"))))}[O["stage"]]()

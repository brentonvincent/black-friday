"""Renders pictures from the FINISHED game files (data/mesh, data/anim, data/materials, art/out/tex), so a picture shows what the game gets.
  [tools/gpu.sh light] blender -b --factory-startup -P art/creatures/shot.py -- shots.json [name ...] [--cpu] [--fast]
shots.json: {"name": {"out": "x.png", "size": [1600, 900], "samples": 96, "env": "store"|"grey"|"night", "cam": [x,y,z], "at": [x,y,z], "lens": 50, "ortho": m, "fstop": 0,
  "items": [{"mesh": "chr_dog", "skel": "dog", "clip": "run", "t": .1, "pos": [0,0,0], "yaw": 0, "lod": 0, "roll": 0, "pitch": 0, "swap": {"old_mat": "new_mat"}, "attach": [{"socket": "gun", "mesh": "wpn_smg"}], "shadow_only": false}],
  "lights": [{"pos": [..], "at": [..], "power": 100, "size": 1, "color": [1,1,1], "spot": degrees}], "ground": "store"|"grey"|"none", "exposure": 0, "fog": 0}}"""
import json, math, os, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector
import bl_util as bu, bf_read as bf, anim_lib as al
DEFS = bf.materials(); TEX = os.path.join(bf.ROOT, "art", "out", "tex"); _clips = {}


def material(name):
    """creatures.json (or any other area) -> Cycles, same parameters the engine reads."""
    m = bpy.data.materials.get("g_" + name)
    if m: return m
    d = DEFS.get(name, {}); m = bpy.data.materials.new("g_" + name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links; out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs[0]); uv = None
    if d.get("uv_scale", 1) != 1: tc = N.new("ShaderNodeTexCoord"); uv = N.new("ShaderNodeMapping"); s = d["uv_scale"]; s = s if isinstance(s, list) else [s, s]; uv.inputs["Scale"].default_value = (*s, 1); L.new(tc.outputs["UV"], uv.inputs[0])
    def img(key, srgb):
        p = d.get(key)
        if not p: return None
        p = os.path.join(TEX, p.replace("tex/", "", 1) + ".png")
        if not os.path.exists(p): return None
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(p, check_existing=True); n.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        if uv: L.new(uv.outputs[0], n.inputs[0])
        return n
    def mul(sock, col): x = N.new("ShaderNodeMix"); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; L.new(sock, x.inputs[6]); x.inputs[7].default_value = (*col, 1); return x.outputs[2]
    tint = d.get("tint", [1, 1, 1])[:3]; a = img("albedo", True); mode = d.get("mode", "opaque")
    if a: L.new(mul(a.outputs[0], tint), b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*tint, 1)
    if a and mode == "mask": g = N.new("ShaderNodeMath"); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = d.get("cutoff", .5); L.new(a.outputs[1], g.inputs[0]); L.new(g.outputs[0], b.inputs["Alpha"])
    o = img("orm", False); r = d.get("rough", 1.0 if o else .6); me = d.get("metal", 1.0 if o else 0.0)
    if o:
        sp = N.new("ShaderNodeSeparateColor"); L.new(o.outputs[0], sp.inputs[0])
        for i, k, v in ((1, "Roughness", r), (2, "Metallic", me)): x = N.new("ShaderNodeMath"); x.operation = 'MULTIPLY'; x.inputs[1].default_value = v; L.new(sp.outputs[i], x.inputs[0]); L.new(x.outputs[0], b.inputs[k])
    else: b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = me
    n = img("normal", False)
    if n: nm = N.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = d.get("normal_scale", 1.0); L.new(n.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs["Normal"])
    if d.get("emissive_scale"):
        e = img("emissive", True); c = d.get("emissive_color", [1, 1, 1])
        if e: L.new(mul(e.outputs[0], c), b.inputs["Emission Color"])
        else: b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = d["emissive_scale"]
    if d.get("clearcoat"): b.inputs["Coat Weight"].default_value = d["clearcoat"]; b.inputs["Coat Roughness"].default_value = .06
    if d.get("sheen"): b.inputs["Sheen Weight"].default_value = d["sheen"] * .5; b.inputs["Sheen Roughness"].default_value = .35
    if a and mode == "mask" and d.get("two_sided"):                                 # hair cards: light also comes through from behind, and the outward normal counts on both faces, like in the game
        ge = N.new("ShaderNodeNewGeometry"); fl = N.new("ShaderNodeMath"); fl.operation = 'MULTIPLY_ADD'; fl.inputs[1].default_value = -2; fl.inputs[2].default_value = 1; L.new(ge.outputs["Backfacing"], fl.inputs[0]); sc = N.new("ShaderNodeVectorMath"); sc.operation = 'SCALE'; L.new((nm if n else ge).outputs["Normal"], sc.inputs[0]); L.new(fl.outputs[0], sc.inputs["Scale"]); L.new(sc.outputs[0], b.inputs["Normal"])
        tr = N.new("ShaderNodeBsdfTranslucent"); L.new(mul(a.outputs[0], tint), tr.inputs[0]); L.new(sc.outputs[0], tr.inputs["Normal"]); su = N.new("ShaderNodeAddShader"); L.new(b.outputs[0], su.inputs[0]); L.new(tr.outputs[0], su.inputs[1]); ho = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L.new(g.outputs[0], mx.inputs[0]); L.new(ho.outputs[0], mx.inputs[1]); L.new(su.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
        for q in list(b.inputs["Alpha"].links): L.remove(q)
        b.inputs["Alpha"].default_value = 1
    if mode == "blend" and a: L.new(a.outputs[1], b.inputs["Alpha"])
    elif mode == "glass" or mode == "blend": b.inputs["Transmission Weight"].default_value = .9 if mode == "glass" else 0; b.inputs["Alpha"].default_value = 1 if mode == "glass" else tint[3] if len(tint) > 3 else .5
    return m


def place(name, v, n, ms, M, swap):
    t = ms["t"]; o = bu.fast_mesh(name, v @ M[:3, :3].T + M[:3, 3], t); me = o.data
    for k in ms["mats"]: me.materials.append(material(swap.get(k, k)))
    me.polygons.foreach_set("material_index", ms["m"].astype(np.int32)); u = me.uv_layers.new(name="UVMap"); q = ms["uv"][t].reshape(-1, 2).copy(); q[:, 1] = 1 - q[:, 1]; u.data.foreach_set("uv", q.astype(np.float32).ravel()); nn = n @ np.linalg.inv(M[:3, :3]); nn /= np.linalg.norm(nn, axis=1, keepdims=True); me.normals_split_custom_set_from_vertices(nn.tolist()); return o


def add(it):
    ms = bf.read_bfm(it["mesh"], it.get("lod", 0)); y = Matrix.Translation(it.get("pos", (0, 0, 0))) @ Matrix.Rotation(math.radians(it.get("yaw", 0)), 4, 'Z') @ Matrix.Rotation(math.radians(it.get("pitch", 0)), 4, 'X') @ Matrix.Rotation(math.radians(it.get("roll", 0)), 4, 'Y'); M = np.array(y) @ np.diag([it.get("scale", 1)] * 3 + [1]); names = world = None; v, n = ms["v"], ms["n"]
    if it.get("skel"):
        names, par, inv = bf.skeleton(it["skel"]); C = _clips.setdefault(it["skel"], al.read_bfa(it["skel"])); world = bf.pose(C, it.get("clip", "idle"), it.get("t", 0))
        for b, r in it.get("turn", {}).items():                                   # extra bone rotation in its own axes, children follow
            pivot = world[b] @ al_rot(r) @ np.linalg.inv(world[b]); kids = {b}
            for k, p in zip(names, par):
                if p >= 0 and names[p] in kids: kids.add(k)
            for k in kids: world[k] = pivot @ world[k]
        v, n = bf.skinned(ms, names, inv, world)
    obs = [place(it["mesh"], v, n, ms, M, it.get("swap", {}))]
    for a in it.get("attach", []):
        S = M @ bf.socket(ms, a["socket"], names, world); A = np.array(Matrix.Translation(a.get("pos", (0, 0, 0))) @ Matrix.Rotation(math.radians(a.get("spin", 0)), 4, a.get("axis", "Z")))
        for mn in [a["mesh"]] + a.get("parts", []):
            if not os.path.exists(os.path.join(bf.ROOT, "data", "mesh", mn + ".bfm")): print("missing", mn); continue
            q = bf.read_bfm(mn); T = S @ A
            if mn != a["mesh"]:
                k = mn[len(a["mesh"]) + 1:]; body = bf.read_bfm(a["mesh"]); T = T @ bf.socket(body, k) if k in body["sockets"] else T
            obs.append(place(mn, q["v"], q["n"], q, T, a.get("swap", {})))
    return obs


def al_rot(r): m = np.eye(4); m[:3, :3] = al.rot(*r); return m


def wet_store_floor():
    """Dark polished concrete with puddles, close to the game's mood."""
    return bu.wet_floor()


def shoot(name, s, cpu, fast):
    bu.bx.reset(); sc = bpy.context.scene; env = s.get("env", "grey"); w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = s.get("exposure", 0)
    bg.inputs[0].default_value = dict(grey=(.38, .40, .43, 1), store=(.012, .016, .024, 1), night=(.010, .016, .030, 1)).get(env, (.38, .40, .43, 1)); bg.inputs[1].default_value = s.get("sky", dict(grey=.6, store=1.0, night=1.0).get(env, .6)); g = s.get("ground", "grey" if env == "grey" else "store")
    if g == "grey": bu.floor(bu.flat_mat("floor_grey", (.20, .20, .205), .5), z=s.get("ground_z", 0))
    elif g == "store": wet_store_floor()
    for it in s["items"]: add(it)
    L = s.get("lights")
    if L is None and env == "grey": L = [dict(pos=(3, 4, 4.5), at=(0, 0, .4), power=420, size=2.5, color=(1, .97, .92)), dict(pos=(4.5, -3.5, 2.2), at=(0, 0, .4), power=130, size=3, color=(.75, .85, 1)), dict(pos=(-4, -2, 3), at=(0, 0, .4), power=160, size=2)]
    if L is None: L = [dict(pos=(1.6, 2.6, 4.6), at=(0, .2, .3), power=260, size=.7, color=(1, .80, .56)), dict(pos=(-3.6, -3.4, 3.6), at=(0, 0, .5), power=300, size=1.4, color=(.50, .68, 1)), dict(pos=(3.4, -2.6, 1.6), at=(0, 0, .5), power=60, size=1.2, color=(.55, .7, 1))]
    for l in L:
        if l.get("spot"):
            q = bpy.data.lights.new("s", 'SPOT'); q.energy = l["power"]; q.spot_size = math.radians(l["spot"]); q.spot_blend = .3; q.shadow_soft_size = l.get("size", .1); q.color = l.get("color", (1, 1, 1)); o = bu.link(bpy.data.objects.new("s", q)); o.location = l["pos"]; o.rotation_euler = (Vector(l["at"]) - Vector(l["pos"])).to_track_quat('-Z', 'Y').to_euler()
        elif l.get("point"): q = bpy.data.lights.new("p", 'POINT'); q.energy = l["power"]; q.shadow_soft_size = l.get("size", .1); q.color = l.get("color", (1, 1, 1)); o = bu.link(bpy.data.objects.new("p", q)); o.location = l["pos"]
        else: bu.area(l["pos"], l["at"], l["power"], l.get("size", 1), l.get("color", (1, 1, 1)))
    if s.get("fog"):
        bpy.ops.mesh.primitive_cube_add(size=s.get("fog_size", 24), location=(0, 0, 6)); c = bpy.context.object; m = bpy.data.materials.new("fog"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial"); v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = s["fog"]; v.inputs["Color"].default_value = (.8, .85, 1, 1); nt.links.new(v.outputs[0], o.inputs["Volume"]); c.data.materials.append(m)
    cam = bu.camera(s["cam"], s["at"], s.get("lens", 50), s.get("ortho"))
    if s.get("fstop"): cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = s["fstop"]; cam.data.dof.focus_distance = s.get("focus") or (Vector(s["at"]) - Vector(s["cam"])).length
    if s.get("roll"): cam.rotation_euler.rotate_axis("Z", math.radians(s["roll"]))
    W, H = s.get("size", (1600, 900)); k = .5 if fast else 1.0; n = s.get("samples", 96); n = min(n, 40) if fast else n; path = s["out"] if os.path.isabs(s["out"]) else os.path.join(bu.PREV, s["out"])
    if cpu:
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = n; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03; sc.render.threads_mode = 'FIXED'; sc.render.threads = 5; sc.render.resolution_x, sc.render.resolution_y = int(W * k), int(H * k); sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = path; os.makedirs(os.path.dirname(path), exist_ok=True); bpy.ops.render.render(write_still=True); print("render", path, flush=True)
    else: bu.render(path, int(W * k), int(H * k), n)


if __name__ == "__main__":
    a = bu.args(); f = [x for x in a if not x.startswith("--")]; J = json.load(open(f[0]))
    for n in (f[1:] or J): shoot(n, J[n], "--cpu" in a, "--fast" in a)

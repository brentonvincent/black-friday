"""Blender helpers shared by the creature scripts: loading geometry, materials, studio renders, gait contact sheets from the exported clip files."""
import os, sys, math
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
for p in (HERE, os.path.join(HERE, "..", "lib")):
    if p not in sys.path: sys.path.insert(0, p)
sys.dont_write_bytecode = True
import bfexport as bx
import anim_lib as al
TEX = os.path.join(ROOT, "art", "out", "tex"); PREV = os.path.join(ROOT, "art", "out", "preview", "creatures"); os.makedirs(TEX, exist_ok=True); os.makedirs(PREV, exist_ok=True)


def args(): return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def link(o): bpy.context.scene.collection.objects.link(o); return o
def active(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; return o


def mesh(name, v, f, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); me.validate(); me.update()
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return link(bpy.data.objects.new(name, me))


def fast_mesh(name, v, t, smooth=True):
    """Big triangle soups without Python loops."""
    v = np.asarray(v, np.float32); t = np.asarray(t, np.int32); me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index", t.ravel())
    me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, t.size, 3, dtype=np.int32)); me.update(calc_edges=True); me.validate()
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return link(bpy.data.objects.new(name, me))


def verts(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def tris(o): o.data.calc_loop_triangles(); a = np.empty(len(o.data.loop_triangles) * 3, np.int32); o.data.loop_triangles.foreach_get("vertices", a); return a.reshape(-1, 3)
def apply_mods(o):
    active(o)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
def decimate(o, n_tris):
    m = o.modifiers.new("d", 'DECIMATE'); m.ratio = min(1.0, n_tris / max(1, len(tris(o)))); m.use_collapse_triangulate = True; apply_mods(o); return o


def flat_mat(name, col=(.4, .4, .4), rough=.6, metal=0.0, emit=None, power=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = power
    return m


def tex_mat(name, tex, mask=False, two_sided=False, emissive=0.0, emissive_tint=(1, 1, 1), rough=1.0, clearcoat=0.0, sheen=0.0, normal=1.0, tint=(1, 1, 1), extra_rough=0.0):
    """Material that reads art/out/tex/<tex>_a/_n/_orm/_e the way the game does; for previews."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs[0])
    def img(suffix, srgb):
        p = os.path.join(TEX, f"{tex}_{suffix}.png")
        if not os.path.exists(p): return None
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(p, check_existing=True); n.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; n.extension = 'REPEAT'; return n
    a = img("a", True)
    if a:
        mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L.new(a.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); L.new(mx.outputs[2], b.inputs["Base Color"])
        if mask: gt = N.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .5; L.new(a.outputs[1], gt.inputs[0]); L.new(gt.outputs[0], b.inputs["Alpha"])
    o = img("orm", False)
    if o:
        sp = N.new("ShaderNodeSeparateColor"); L.new(o.outputs[0], sp.inputs[0]); mu = N.new("ShaderNodeMath"); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = rough; mu.inputs[2].default_value = extra_rough; L.new(sp.outputs[1], mu.inputs[0]); L.new(mu.outputs[0], b.inputs["Roughness"]); L.new(sp.outputs[2], b.inputs["Metallic"])
    n = img("n", False)
    if n: nm = N.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = normal; L.new(n.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs["Normal"])
    e = img("e", True)
    if e and emissive: mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L.new(e.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*emissive_tint, 1); L.new(mx.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emissive
    if clearcoat: b.inputs["Coat Weight"].default_value = clearcoat; b.inputs["Coat Roughness"].default_value = .08
    if sheen: b.inputs["Sheen Weight"].default_value = sheen
    return m


# ------------------------------------------------------------------ studio
def studio(kind="grey", strength=1.0):
    """grey: neutral product light. store: dark wet store floor, cool moon rim, warm lamp (the game's mood)."""
    s = bpy.context.scene; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    if kind == "grey": bg.inputs[0].default_value = (.36, .39, .42, 1); bg.inputs[1].default_value = .55 * strength
    else: bg.inputs[0].default_value = (.010, .014, .022, 1); bg.inputs[1].default_value = 1.0
def area(loc, target, power, size, col=(1, 1, 1), spread=None):
    l = bpy.data.lights.new("l", 'AREA'); l.energy = power; l.size = size; l.color = col
    if spread: l.spread = math.radians(spread)
    o = link(bpy.data.objects.new("l", l)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def camera(loc, target, lens=50, ortho=None):
    c = bpy.data.cameras.new("c"); c.lens = lens
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    o = link(bpy.data.objects.new("c", c)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o; return o
def aim_camera(o, loc, target): o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
def floor(mat=None, size=30, z=0.0):
    o = mesh("floor", [(-size, -size, z), (size, -size, z), (size, size, z), (-size, size, z)], [(0, 1, 2, 3)], False); o.data.materials.append(mat or flat_mat("floor_grey", (.22, .22, .22), .5)); return o
def wet_floor():
    m = bpy.data.materials.new("wet_floor"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; N, L = nt.nodes, nt.links; tc = N.new("ShaderNodeTexCoord"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 6; L.new(tc.outputs["Object"], n.inputs["Vector"])
    r = N.new("ShaderNodeMapRange"); r.inputs[1].default_value = .38; r.inputs[2].default_value = .66; r.inputs[3].default_value = .06; r.inputs[4].default_value = .34; L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs["Roughness"]); b.inputs["Base Color"].default_value = (.060, .058, .055, 1)
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 60; bp = N.new("ShaderNodeBump"); bp.inputs[0].default_value = .03; L.new(tc.outputs["Object"], n2.inputs["Vector"]); L.new(n2.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"]); return floor(m)
def render(path, w=1400, h=900, samples=64, transparent=False):
    s = bpy.context.scene; bx.use_gpu(samples); s.render.resolution_x, s.render.resolution_y = w, h; s.render.resolution_percentage = 100; s.render.film_transparent = transparent; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'; s.render.filepath = path; os.makedirs(os.path.dirname(path), exist_ok=True); bpy.ops.render.render(write_still=True); print("render", path, flush=True)
def montage(paths, out, cols, scale=1.0):
    """Joins PNGs into one picture without PIL."""
    ims = []
    for p in paths:
        i = bpy.data.images.load(p); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); ims.append(a.reshape(h, w, 4)[::-1]); bpy.data.images.remove(i)
    h, w = ims[0].shape[:2]; rows = math.ceil(len(ims) / cols); big = np.ones((rows * h, cols * w, 4), np.float32)
    for k, a in enumerate(ims): r, c = divmod(k, cols); big[r * h:r * h + h, c * w:c * w + w] = a[:h, :w]
    o = bpy.data.images.new("m", cols * w, rows * h); o.pixels.foreach_set(big[::-1].ravel()); o.filepath_raw = out; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o); print("montage", out, (cols * w, rows * h))


# ------------------------------------------------------------------ poses from the exported files
def set_pose(arm, world):
    """world: {bone: 4x4 numpy in armature space}"""
    for b in arm.data.bones:
        pb = arm.pose.bones[b.name]; m = Matrix(world[b.name].tolist())
        if b.parent: rel = b.parent.matrix_local.inverted() @ b.matrix_local; pb.matrix_basis = rel.inverted() @ (Matrix(world[b.parent.name].tolist()).inverted() @ m)
        else: pb.matrix_basis = b.matrix_local.inverted() @ m
    bpy.context.view_layer.update()
def at(clip, t):
    """World pose at time t seconds, blended between keys like the game does (rotation nlerp in local space is close enough here)."""
    n = len(clip["world"]) - 1; f = t * clip["fps"]; f = f % n if clip["loop"] else min(max(f, 0), n); i = min(int(f), n - 1) if n else 0; w = f - i; A = clip["world"][i]
    if w < 1e-3 or n == 0: return A
    B = clip["world"][i + 1]; out = {}
    for k in A: q0, q1 = al.quat(A[k][:3, :3]), al.quat(B[k][:3, :3]); q1 = -q1 if q0 @ q1 < 0 else q1; m = np.eye(4); m[:3, :3] = al.qmat(q0 * (1 - w) + q1 * w); m[:3, 3] = A[k][:3, 3] * (1 - w) + B[k][:3, 3] * w; out[k] = m
    return out
def skin(obs, arm):
    for o in obs if isinstance(obs, (list, tuple)) else [obs]:
        if not any(m.type == 'ARMATURE' for m in o.modifiers): m = o.modifiers.new("arm", 'ARMATURE'); m.object = arm; m.use_deform_preserve_volume = False
        o.parent = arm
def frozen(obs, arm, world, offset=(0, 0, 0), yaw=0.0):
    """Copies of skinned meshes frozen in a pose, moved to offset; many poses fit in one render this way."""
    set_pose(arm, world); dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in obs: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); c = link(bpy.data.objects.new(o.name + "_f", me)); c.matrix_world = Matrix.Translation(offset) @ Matrix.Rotation(yaw, 4, 'Z') @ o.matrix_world; out.append(c)
    return out
def strip(path, obs, arm, clip, n=8, spacing=1.35, view="side", cols=None, w=2400, h=None, samples=32, times=None, cam_z=.42, kind="grey"):
    """Contact sheet: n moments of a clip side by side, rendered in one go."""
    dur = (len(clip["world"]) - 1) / clip["fps"]; ts = times if times is not None else [dur * i / (n if clip["loop"] else max(1, n - 1)) for i in range(n)]; made = []; cols = cols or len(ts); rows = math.ceil(len(ts) / cols)
    vis = [(o, o.hide_render) for o in obs]
    for i, t in enumerate(ts):
        r, c = divmod(i, cols)
        if view == "side": off = (0, (c - (cols - 1) / 2) * spacing, 0)
        else: off = ((c - (cols - 1) / 2) * -spacing, 0, 0)
        off = (off[0], off[1], (rows - 1 - r) * 1.12); made += frozen(obs, arm, at(clip, t), off)
    for o, _ in vis: o.hide_render = True
    grounds = []
    for r in range(rows): z = (rows - 1 - r) * 1.12; grounds.append(mesh("g", [(-1, -cols * spacing, z - .012), (1, -cols * spacing, z - .012), (1, cols * spacing, z - .012), (-1, cols * spacing, z - .012), (-1, -cols * spacing, z), (1, -cols * spacing, z), (1, cols * spacing, z), (-1, cols * spacing, z)] if view == "side" else [(-cols * spacing, -1, z - .012), (cols * spacing, -1, z - .012), (cols * spacing, 1, z - .012), (-cols * spacing, 1, z - .012), (-cols * spacing, -1, z), (cols * spacing, -1, z), (cols * spacing, 1, z), (-cols * spacing, 1, z)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False)); grounds[-1].data.materials.append(flat_mat("sheet_floor", (.16, .16, .165), .55))
    W = cols * spacing; H = rows * 1.12; h = h or int(w * H / W); mid = (0, 0, H / 2 - .05)
    cam = camera((14, 0, mid[2] + .9) if view == "side" else (0, 14, mid[2] + .9), mid, ortho=W)
    if kind == "grey" and not any(o.type == 'LIGHT' for o in bpy.context.scene.objects): studio("grey"); area((5, 4, 6), (0, 0, .4), 900, 4, (1, .97, .92)); area((4, -6, 2.5), (0, 0, .4), 260, 5, (.75, .85, 1))
    render(path, w, h, samples)
    for o in made + grounds + [cam]: bpy.data.objects.remove(o, do_unlink=True)
    for o, v in vis: o.hide_render = v

"""Black Friday - pose guides: renders the blockout (base_sdf.py) in flat clothing colors with a known orthographic camera, as starting pictures for SDXL.
tools/gpu.sh light blender -b --factory-startup -P art/characters/base_guide.py -- <dir with npz parts> <outdir>
Writes <name>.png and guides.json (camera center, height in meters, azimuth) so results can be placed back onto the skeleton."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode = True
src, out = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
COL = dict(shirt=(.30, .31, .28), trousers=(.40, .35, .27), boot_r=(.115, .075, .05), head=(.17, .17, .18), hand_r=(.13, .12, .11))
SKIN = (.50, .30, .21)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, c, r=.75):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m


objs = {}
for part in COL:
    d = np.load(f"{src}/{part}.npz")
    for mirror in ((False, True) if part.endswith("_r") else (False,)):
        v, f = d["v"], d["f"]
        if mirror: v, f = v * (-1, 1, 1), f[:, ::-1]
        me = bpy.data.meshes.new(part); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32))
        me.update(calc_edges=True); me.shade_smooth(); me.materials.append(mat(part, COL[part]))
        if part == "head":                                  # eye opening
            me.materials.append(mat("skin", SKIN, .5)); c = v[f].mean(1)
            eye = (np.abs(c[:, 2] - 1.683) < .021 - .25 * np.abs(c[:, 0]) ** 1.3) & (c[:, 1] > .045) & (np.abs(c[:, 0]) < .060)
            me.polygons.foreach_set("material_index", eye.astype(np.int32))
        o = bpy.data.objects.new(part, me); sc.collection.objects.link(o); objs.setdefault(part, []).append(o)

sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.80, .82, .85, 1); bg.inputs[1].default_value = .60
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
rig = bpy.data.objects.new("rig", None); sc.collection.objects.link(rig)


def light(loc, e, sz, col):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = sz; l.color = col
    o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.parent = rig; o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()


light((-2.6, 1.6, 2.2), 260, .7, (1, .97, .93)); light((2.6, 1.4, .4), 45, 1.6, (.8, .88, 1)); light((.6, -2.6, 2.0), 120, 1.0, (1, 1, 1))
sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -1.15
G = {}
for name, parts, W, H, cen, hh, az in [
    ("full", "shirt trousers boot_r head hand_r", 896, 1152, (0, 0, .915), 1.94, 0),
    ("full34", "shirt trousers boot_r head hand_r", 896, 1152, (0, 0, .915), 1.94, 35),
    ("back", "shirt trousers boot_r head hand_r", 896, 1152, (0, 0, .915), 1.94, 180),
    ("shirt", "shirt", 1216, 832, (0, 0, 1.215), .90, 0),
    ("trousers", "trousers", 768, 1344, (0, 0, .600), 1.06, 0),
    ("head", "head shirt", 1024, 1024, (0, 0, 1.640), .42, 0),
    ("head34", "head shirt", 1024, 1024, (0, 0, 1.640), .42, 35),
    ("boot", "boot_r", 1024, 1024, (.150, .035, .150), .40, 55),
    ("hand", "hand_r", 1024, 1024, (.612, .015, .985), .24, 60),
]:
    for k, os_ in objs.items():
        for i, o in enumerate(os_): o.hide_render = k not in parts.split() or (name in ("boot", "hand") and i > 0)
    r = math.radians(az); d = Vector((math.sin(r), math.cos(r), 0)); c = Vector(cen)
    co.location = c + d * 5; co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.ortho_scale = hh * max(1, W / H); rig.location = c; rig.rotation_euler = (0, 0, -r)
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = f"{out}/{name}.png"; bpy.ops.render.render(write_still=True)
    G[name] = dict(center=cen, height=hh, azimuth=az, size=(W, H))
json.dump(G, open(f"{out}/guides.json", "w"), indent=1)
print("guides", list(G))

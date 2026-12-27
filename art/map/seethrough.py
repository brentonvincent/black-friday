"""Finds surfaces that people can look at from behind. The game does not draw those, so one looks through a wall, a lintel or a sign.
From every given place a look all around (Cycles on the processor, one ray per pixel). Every pixel that first meets the back of a surface counts for that mesh if the next real surface is more than GAP behind it.
blender -b --factory-startup -P art/map/seethrough.py -- places.json result.json [threads]      places.json: [[x, y, z], ...]; art/map/check.py --backs <folder> makes the places, runs this and lists the result"""
import bpy, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from bfio import *
from mathutils import Matrix
a = sys.argv[sys.argv.index("--") + 1:]; PLACES = json.load(open(a[0])); W, H, GAP = 768, 384, .3
MAT = {}
for f in sorted(os.listdir(os.path.join(ROOT, "data", "materials"))): MAT.update(json.load(open(os.path.join(ROOT, "data", "materials", f)))) if f.endswith(".json") else None
m = read_map(os.path.join(MAP_DIR, "store.bfmap")); sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
def material(name, both):
    """Red: number of the mesh whose back is met first, green: how far that is, blue: how far the first front is (0 = sky)."""
    M = bpy.data.materials.new(name); M.use_nodes = True; N = M.node_tree.nodes; L = M.node_tree.links; N.clear(); new = lambda t, **k: (lambda n: ([setattr(n, q, v) for q, v in k.items()], n)[1])(N.new("ShaderNode" + t)); out = new("OutputMaterial"); dist = new("CameraData").outputs["View Distance"]
    front = new("Emission"); c = new("CombineColor"); L.new(dist, c.inputs[2]); L.new(c.outputs[0], front.inputs[0])
    if both: L.new(front.outputs[0], out.inputs[0]); return M
    s = new("SeparateColor"); L.new(new("ObjectInfo").outputs["Color"], s.inputs[0]); back = new("Emission"); c2 = new("CombineColor"); L.new(s.outputs[0], c2.inputs[0]); L.new(dist, c2.inputs[1]); L.new(c2.outputs[0], back.inputs[0]); first = new("Math", operation="LESS_THAN"); L.new(new("LightPath").outputs["Transparent Depth"], first.inputs[0]); first.inputs[1].default_value = .5; L.new(first.outputs[0], back.inputs[1])
    add = new("AddShader"); L.new(back.outputs[0], add.inputs[0]); L.new(new("BsdfTransparent").outputs[0], add.inputs[1]); mix = new("MixShader"); L.new(new("NewGeometry").outputs["Backfacing"], mix.inputs[0]); L.new(front.outputs[0], mix.inputs[1]); L.new(add.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0]); return M
ONE, TWO = material("one", False), material("two", True); meshes = {}
def mesh(name):
    if name not in meshes:
        meshes[name] = None; d = mesh_data(name, 0) if mesh_head(name) is not None else None
        if d is not None:
            k = [MAT.get(n, {}) for n in d["names"]]; keep = np.array([q.get("mode", "opaque") == "opaque" for q in k])[d["mat"]]; two = np.array([int(bool(q.get("two_sided"))) for q in k], np.int32)[d["mat"]]; T, two = d["tri"][keep], two[keep]
            if len(T):                                       # every face moves 0.2 mm inward, so two faces back to back in one plane count as one closed thing
                v = np.asarray(d["pos"], float)[T]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); v = (v - .0002 * (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))[:, None]).reshape(-1, 3)
                me = bpy.data.meshes.new(name); me.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], np.arange(len(v)).reshape(-1, 3).tolist()); me.materials.append(ONE); me.materials.append(TWO); me.polygons.foreach_set("material_index", two); me.update(); meshes[name] = me
    return meshes[name]
C4 = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); CI = C4.inverted()
for i in m["inst"]:
    n = m["names"][i["mesh"]]; me = mesh(n)
    if me is None: continue
    o = bpy.data.objects.new(n, me); o.matrix_world = C4 @ Matrix((*i["x"].reshape(3, 4).tolist(), (0, 0, 0, 1))) @ CI; o.color = (int(i["mesh"]) + 1, 0, 0, 1); sc.collection.objects.link(o)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = 1; cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = 0; cy.transparent_max_bounces = 64; cy.sample_clamp_direct = 0; cy.pixel_filter_type = "BOX"; cy.filter_width = .01; sc.render.threads_mode = "FIXED"; sc.render.threads = int(a[2]) if len(a) > 2 else 4; sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = W, H; s = sc.render.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGB"; s.color_depth = "32"; s.exr_codec = "NONE"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "PANO"; cam.data.panorama_type = "EQUIRECTANGULAR"; cam.data.clip_start = .02; cam.data.clip_end = 400; cam.rotation_euler = (math.pi / 2, 0, 0)
out = []; tmp = a[1] + ".exr"; t0 = time.time(); solid = np.cos((np.arange(H) + .5) / H * math.pi - math.pi / 2)
for x, y, z in PLACES:
    cam.location = (x, -z, y); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(tmp, check_existing=False); im.colorspace_settings.name = "Non-Color"; q = np.empty(W * H * im.channels, np.float32); im.pixels.foreach_get(q); q = q.reshape(H, W, -1); bpy.data.images.remove(im)
    idx = np.round(q[..., 0]).astype(int); d0, d1 = q[..., 1], q[..., 2]; bad = (idx > 0) & ((d1 <= 0) | (d1 - d0 > GAP)); r = {}
    for k in np.unique(idx[bad]):
        ys, xs = np.nonzero(bad & (idx == k)); j = len(ys) // 2; o = np.argsort(xs, kind="stable")[j]
        r[m["names"][k - 1]] = [round(float(solid[ys].sum() / (solid.sum() * W)) * 1e4, 2), round(float(180 - (xs[o] + .5) / W * 360), 1), round(float((ys[o] + .5) / H * 180 - 90), 1), round(float(d0[ys[o], xs[o]]), 2), round(float((d1[ys, xs] <= 0).mean()), 2)]          # share of the whole view in 1/10000, yaw, pitch, distance, how much of it shows sky
    out.append(dict(at=[x, y, z], back=r))
    json.dump(out, open(a[1], "w"))
os.path.exists(tmp) and os.remove(tmp); print(len(out), "places", round(time.time() - t0, 1), "s")

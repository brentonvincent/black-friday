"""Fired cartridge cases as small meshes: fx_shell_9mm, fx_shell_rifle, fx_shell_12g. Origin in the middle, the open mouth points forward (+Y here).
   tools/gpu.sh light blender -b --factory-startup -P art/fx/shells.py          materials: data/materials/fx.json"""
import sys, os, math, bpy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")); import bfexport as bx
def mat(name): return bpy.data.materials.get(name) or bpy.data.materials.new(name)
def lathe(name, rings, seg=18):
    """rings = (y in mm, radius in mm, material of the wall up to the next ring, sharp edge here)."""
    v, f, mats, names = [], [], [], []; L = max(r[0] for r in rings)
    for y, r, _, _ in rings: v += [(math.cos(k / seg * math.tau) * r / 1000, (y - L / 2) / 1000, math.sin(k / seg * math.tau) * r / 1000) for k in range(seg)]
    for i in range(len(rings) - 1):
        m = rings[i][2]
        if m not in names: names.append(m)
        for k in range(seg): a, b = i * seg + k, i * seg + (k + 1) % seg; f.append((a, a + seg, b + seg, b)); mats.append(names.index(m))
    n = len(rings)
    for ring, flip, m in ((0, True, rings[0][2]), (n - 1, False, rings[-1][2])):
        if m not in names: names.append(m)
        c = list(range(ring * seg, ring * seg + seg)); f.append(tuple(c if flip else c[::-1])); mats.append(names.index(m))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for m in names: me.materials.append(mat(m))
    uv = me.uv_layers.new(name="UVMap")
    for p, m in zip(me.polygons, mats):
        p.material_index = m; p.use_smooth = True
        for li in p.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (math.atan2(co.z, co.x) / math.tau + .5, co.y * 20)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); me.set_sharp_from_angle(angle=math.radians(38)); return ob
bpy.ops.wm.read_factory_settings(use_empty=True); B, D, H = "fx_brass", "fx_shell_inside", "fx_hull"
S = {"fx_shell_9mm": [(0, 4.5, B, 1), (.4, 4.95, B, 1), (1.2, 4.95, B, 1), (1.6, 4.3, B, 1), (2.6, 4.3, B, 1), (3.4, 4.95, B, 1), (19.0, 4.80, B, 1), (19.1, 4.45, D, 1), (5.0, 4.2, D, 1)],
     "fx_shell_rifle": [(0, 4.3, B, 1), (.4, 4.8, B, 1), (1.3, 4.8, B, 1), (1.7, 4.15, B, 1), (2.9, 4.15, B, 1), (3.8, 4.78, B, 1), (36.4, 4.50, B, 1), (39.6, 3.22, B, 1), (44.6, 3.20, B, 1), (44.7, 2.85, D, 1), (30.0, 2.8, D, 1)],
     "fx_shell_12g": [(0, 10.6, B, 1), (.5, 11.2, B, 1), (1.7, 11.2, B, 1), (2.1, 10.35, B, 1), (15.5, 10.30, B, 1), (15.7, 10.10, H, 1), (60.0, 10.05, H, 1), (65.0, 10.6, H, 1), (65.2, 9.4, H, 1), (57.0, 9.2, D, 1), (20.0, 9.2, D, 1)]}
for name, rings in S.items(): bx.export_mesh(lathe(name, rings), name, lods=[(1.0, 2.5), (.35, 1e9)])

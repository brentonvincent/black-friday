"""Exports the drone: data/mesh/drone.bfm (red lamps), drone_ally.bfm (teal), drone_rotor.bfm, drone_rotor_blur.bfm.   blender -b --factory-startup -P art/creatures/drone_export.py -- <work folder>
Rotors go on the sockets rotor_0..3 (front left, front right, rear right, rear left) and turn about the up axis; the blur disc is drawn in the same place while they spin."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_util as bu
import bpy
from mathutils import Matrix
work = bu.args()[0]; bpy.ops.wm.open_mainfile(filepath=f"{work}/drone.blend"); bx = bu.bx; o = bpy.data.objects["drone"]


def only(src, bone, shift=(0, 0, 0)):
    """Copy of the object that keeps the faces of one bone."""
    c = src.copy(); c.data = src.data.copy(); bu.link(c); gi = src.vertex_groups[bone].index; keep = {v.index for v in c.data.vertices if any(g.group == gi and g.weight > .5 for g in v.groups)}; bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.context.view_layer.objects.active = c
    for p in c.data.polygons: p.select = not all(i in keep for i in p.vertices)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT')
    for p in c.data.polygons: p.select = not all(i in keep for i in p.vertices)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT'); c.data.transform(Matrix.Translation(shift)); c.vertex_groups.clear(); return c


body, rotor = only(o, "body"), only(o, "rotor", (0, -1.0, 0)); bpy.data.objects.remove(o)
for c in (body, rotor):
    c.data.materials.clear(); c.data.materials.append(bu.flat_mat("drone"))
    for p in c.data.polygons: p.material_index = 0
S = [bx.socket(f"rotor_{i}", (x, y, .264)) for i, (x, y) in enumerate(((-.2, .2), (.2, .2), (.2, -.2), (-.2, -.2)))] + [bx.socket("muzzle", (0, .190, .080)), bx.socket("light", (0, .150, .195))]
for n, m in (("drone", "drone"), ("drone_ally", "drone_ally")): body.data.materials[0] = bu.flat_mat(m); bx.export_mesh(body, n, lods=[(1.0, 6), (.42, 14), (.13, 1e9)], sockets=S)
bx.export_mesh(rotor, "drone_rotor", lods=[(1.0, 8), (.40, 1e9)])
# soft disc: tile 2 of rotor_blur (see heli_tex.py)
n, V, F = 32, [], []; t = np.arange(n) * 2 * np.pi / n
for r, z in ((.018, .0070), (.070, .0078), (.1262, .0100)): V += [(r * np.cos(a), r * np.sin(a), z) for a in t]
F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)]; d = bu.mesh("drone_rotor_blur", V, F); lay = d.data.uv_layers.new(name="UVMap")
for l in d.data.loops: x, y, _ = V[l.vertex_index]; lay.data[l.index].uv = ((x / .1262 * .49 + .5) / 2, (y / .1262 * .49 + .5 + 1) / 2)
d.data.materials.append(bu.flat_mat("rotor_blur")); bx.export_mesh(d, "drone_rotor_blur", lods=[(1.0, 1e9)])

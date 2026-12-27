"""Exports the helicopter: data/mesh/heli.bfm, heli_rotor.bfm, heli_tailrotor.bfm.   blender -b --factory-startup -P art/creatures/heli_export.py -- <work folder>
The rotor turns about up (counterclockwise from above), the tail rotor about its local X (top blade moves back). Both carry a soft see-through disc, because at full speed a frame shows only a few blade positions."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_util as bu
import bpy
from mathutils import Matrix
work = bu.args()[0]; bpy.ops.wm.open_mainfile(filepath=f"{work}/heli.blend"); bx = bu.bx; o = bpy.data.objects["heli"]; ZONES = [str(z) for z in np.load(f"{work}/heli.npz")["zones"]]; BODY_MAT = {"glass": "heli_glass", "blur": "rotor_blur"}


def only(src, bone, shift=(0, 0, 0)):
    """Copy of the object that keeps the faces of one bone."""
    c = src.copy(); c.data = src.data.copy(); bu.link(c); gi = src.vertex_groups[bone].index; keep = {v.index for v in c.data.vertices if any(g.group == gi and g.weight > .5 for g in v.groups)}; bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.context.view_layer.objects.active = c
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for p in c.data.polygons: p.select = not all(i in keep for i in p.vertices)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT'); c.data.transform(Matrix.Translation(shift)); c.vertex_groups.clear(); return c


def materials(c):
    z = np.empty(len(c.data.polygons), np.int32); c.data.attributes["zone"].data.foreach_get("value", z); names = [BODY_MAT.get(k, "heli") for k in ZONES]; use = sorted({names[i] for i in set(z.tolist())}); c.data.materials.clear()
    for n in use: c.data.materials.append(bu.flat_mat(n))
    c.data.polygons.foreach_set("material_index", np.array([use.index(names[i]) for i in z], np.int32))


body, rotor, tail = only(o, "body"), only(o, "rotor", (0, -24.0, 0)), only(o, "tail", (0, -40.0, 0)); bpy.data.objects.remove(o)
for c in (body, rotor, tail): materials(c)
R = np.radians; S = [bx.socket("rotor", (0, 0, 3.78)), bx.socket("tailrotor", (.18, -6.30, 3.45)), bx.socket("searchlight", (.34, 4.317, .352), rot=(R(-50), 0, 0)), bx.socket("rope_l", (-1.15, .90, 2.45)), bx.socket("rope_r", (1.15, .90, 2.45)),
    bx.socket("gun", (-1.917, .20, 1.417), rot=(0, 0, R(90))), bx.socket("gun_r", (1.917, .20, 1.417), rot=(0, 0, R(-90))), bx.socket("cabin", (0, .70, 2.50)), bx.socket("nav_l", (-1.19, -4.98, 2.20)), bx.socket("nav_r", (1.19, -4.98, 2.20)), bx.socket("nav_tail", (0, -6.70, 3.62)), bx.socket("beacon", (0, -1.72, .55))]
bx.export_mesh(body, "heli", lods=[(1.0, 18), (.45, 50), (.14, 1e9)], sockets=S); bx.export_mesh(rotor, "heli_rotor", lods=[(1.0, 22), (.40, 1e9)]); bx.export_mesh(tail, "heli_tailrotor", lods=[(1.0, 18), (.40, 1e9)])

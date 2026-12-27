"""Exports the finished robot dog: data/mesh/chr_robodog.bfm, chr_robodog_ally.bfm, data/anim/robodog.bfs.   blender -b --factory-startup -P art/creatures/robodog_export.py -- <work folder>
Run after robodog_model.py; then robodog_anim.py (clips) and set_materials.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_util as bu, robodog_rig as R
import bpy
work = bu.args()[0]; bpy.ops.wm.open_mainfile(filepath=f"{work}/robodog.blend"); bx = bu.bx; o = bpy.data.objects["robodog"]; arm = R.build_armature(); bx.export_skeleton(arm, "robodog")
o.data.materials.clear(); o.data.materials.append(bu.flat_mat("robodog"))
for p in o.data.polygons: p.material_index = 0
HY = lambda y: .436 + (y - .436) * 1.12; S = [bx.socket("gun", (0, .020, .872)), bx.socket("eye", (0, HY(.590), .666)), bx.socket("light", (0, HY(.600), .666)), bx.socket("back", (0, -.250, .735))]; B = {"gun": "gun_pitch", "eye": "head", "light": "head", "back": "rear"}
for n, m in (("chr_robodog", "robodog"), ("chr_robodog_ally", "robodog_ally")):
    o.data.materials[0] = bu.flat_mat(m); bx.export_mesh(o, n, lods=[(1.0, 8), (.46, 20), (.15, 1e9)], armature=arm, skeleton="robodog", sockets=S, socket_bones=B)

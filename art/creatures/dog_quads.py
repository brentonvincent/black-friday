"""Attack dog, step 2b (Blender): even quads over the prepared half.   blender -b --factory-startup -P dog_quads.py -- <work> [quads] [seeds, comma separated]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bl_util as bu
w = bu.args()[0]; n = int(bu.args()[1]) if len(bu.args()) > 1 else 2000
seeds = [int(x) for x in bu.args()[2].split(",")] if len(bu.args()) > 2 else [3]
for f in os.listdir(w):
    if f.startswith("quads_"): os.remove(os.path.join(w, f))
a = np.load(os.path.join(w, "half.npz"))
for k in seeds:                                            # scaled up: the remesher refuses very short edges
    bu.bx.reset(); o = bu.fast_mesh("half", a["w"] * 200, a["t"]); bu.active(o); r = bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=True, smooth_normals=False, mode="FACES", target_faces=n, seed=k); print("[quads] seed", k, r, len(o.data.polygons), flush=True)
    f = [list(p.vertices) + ([p.vertices[-1]] if len(p.vertices) == 3 else []) for p in o.data.polygons]; assert all(len(x) == 4 for x in f); np.savez(os.path.join(w, f"quads_{k:02d}.npz"), v=bu.verts(o) / 200, f=np.array(f))

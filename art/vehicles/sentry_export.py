"""Exports the sentry gun: data/mesh/veh_sentry_legs, _leg, _foot, _yoke, _head, _barrel, _lamp_green, _lamp_amber, _lamp_red and eq_sentry (folded, to carry and on the counter).
  tools/room.sh 2 blender -b --factory-startup -P art/vehicles/sentry_export.py -- <work folder>
How the pieces go together (the same in src/client/world_vehicles.cpp): legs = column on the ground. Each leg hangs at its socket leg_0..2 and swings out by OPEN degrees about X; the foot sits in the leg, SLID meters down.
The yoke sits at the socket head and only turns, the head nods in it, the barrel slides back in the head, the lamp stands on the head's socket lamp."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vkit import *
work = bu.args()[0]; bpy.ops.wm.open_mainfile(filepath=f"{work}/sentry.blend"); bx = bu.bx; o = bpy.data.objects["sentry"]; ZONES = [str(z) for z in np.load(f"{work}/sentry.npz")["zones"]]; R = np.radians
AT = {"legs": 0.0, "leg": 4.0, "foot": 6.0, "yoke": 8.0, "head": 10.0, "barrel": 12.0, "lamp": 14.0}; M = {b: only(o, b, (0, -y, 0)) for b, y in AT.items()}; bpy.data.objects.remove(o); OPEN, SLID, HINGE, PIVOT = 38.0, .270, A([.074, 0, .470]), .75


def built(open_=OPEN, slid=SLID, drop=0.0, back=0.0, yaw=0.0, nod=0.0):
    """The whole gun in one piece."""
    out = [copy(M["legs"])]
    for a in (90, 210, 330):
        t = np.radians(a); m = mat4(A(rotm("Z", a - 90)), (HINGE[0] * np.cos(t), HINGE[0] * np.sin(t), HINGE[2])) @ mat4(A(rotm("X", open_))); out += [place(copy(M["leg"]), m), place(copy(M["foot"]), m @ mat4(None, (0, 0, -slid)))]
    y = mat4(A(rotm("Z", yaw)), (0, 0, PIVOT - drop)); h = y @ mat4(A(rotm("X", nod))); return out + [place(copy(M["yoke"]), y), place(copy(M["head"]), h), place(copy(M["barrel"]), h @ mat4(None, (0, -back, 0))), place(copy(M["lamp"]), h @ mat4(None, (0, -.165, .108)))]


def wet(p, z): return np.ones(len(p)), np.zeros(len(p)), np.full(len(p), .8)
show, folded = joined(built(yaw=18, nod=-3)), joined(built(open_=3.5, slid=.095, drop=.112, back=.34)); save_show(show, f"{work}/sentry_show.npz", ZONES); save_show(folded, f"{work}/sentry_folded.npz", ZONES); save_show(joined(built()), f"{work}/sentry_icon.npz", ZONES)
T = {"lamp": "veh_sentry_lamp_green"}
for c in list(M.values()) + [folded]: materials(c, ZONES, T, "veh_sentry"); vcolor(c, wet)
LEGS = [bx.socket("head", (0, 0, PIVOT))] + [bx.socket(f"leg_{i}", (HINGE[0] * np.cos(np.radians(a)), HINGE[0] * np.sin(np.radians(a)), HINGE[2]), rot=(0, 0, R(a - 90))) for i, a in enumerate((90, 210, 330))]
smart_lods({.42: .016, .15: .04}); far = [(1.0, 6), (.42, 16), (.15, 1e9)]
bx.export_mesh(M["legs"], "veh_sentry_legs", lods=far, sockets=LEGS); bx.export_mesh(M["leg"], "veh_sentry_leg", lods=far); bx.export_mesh(M["foot"], "veh_sentry_foot", lods=far); bx.export_mesh(M["yoke"], "veh_sentry_yoke", lods=far)
bx.export_mesh(M["head"], "veh_sentry_head", lods=far, sockets=[bx.socket("muzzle", (0, .612, 0)), bx.socket("eject", (.080, .020, .008), rot=(0, 0, R(-90))), bx.socket("lamp", (0, -.165, .108)), bx.socket("box", (-.128, .010, -.020)), bx.socket("eye", (0, .194, .104)), bx.socket("grip", (0, -.060, .122))]); bx.export_mesh(M["barrel"], "veh_sentry_barrel", lods=far, sockets=[bx.socket("muzzle", (0, .612, 0))])
for c in ("green", "amber", "red"): T["lamp"] = f"veh_sentry_lamp_{c}"; m = copy(M["lamp"]); materials(m, ZONES, T, "veh_sentry"); bx.export_mesh(m, f"veh_sentry_lamp_{c}")
lo = bu.verts(folded)[:, 2].min(); folded.data.transform(Matrix.Translation((0, 0, -float(lo)))); bx.export_mesh(folded, "eq_sentry", lods=[(1.0, 5), (.40, 14), (.12, 1e9)], sockets=[bx.socket("grip", (0, -.060, PIVOT - .084 + .122 - float(lo)))]); print("[sentry] folded from", round(float(lo), 3))

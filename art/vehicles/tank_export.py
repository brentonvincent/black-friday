"""Exports the tank: data/mesh/veh_tank_hull, _turret, _mantlet, _gun, _mg, _track (one link), _wheel, _sprocket, _fan and _wreck.
  tools/room.sh 3 blender -b --factory-startup -P art/vehicles/tank_export.py -- <work folder> [parts|wreck|show]
The drawing puts the links around the wheels (vkit.track_path, the same numbers in src/client/world_vehicles.cpp), so the tracks really move."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vkit import *
work = bu.args()[0]; what = (bu.args() + ["all"])[1]; bpy.ops.wm.open_mainfile(filepath=f"{work}/tank.blend"); bx = bu.bx; o = bpy.data.objects["tank"]; ZONES = [str(z) for z in np.load(f"{work}/tank.npz")["zones"]]; Zi = ZONES.index; R = np.radians
AT = {"body": 0.0, "turret": 20.0, "mantlet": 26.0, "gun": 30.0, "link": 40.0, "wheel": 44.0, "sprocket": 48.0, "fan": 52.0, "mg": 56.0}; M = {b: only(o, b, (0, -y, 0)) for b, y in AT.items()}; bpy.data.objects.remove(o)
RING, GUN, MG, FAN = A([0, 0, 1.53]), A([0, .74, .395]), A([-.36, .06, .965]), A([.505, -2.52, 1.575]); ALIVE = {"glass": "veh_glass"}


def running(link_side=lambda s: link_mats(0.0, s), skip=()):
    """Wheels and links as copies at their places."""
    out = []
    for s in (1, -1):
        flip_ = mat4(None if s > 0 else A(rotm("Z", 180)))
        for i, y in enumerate(WHEEL_Y): out.append(place(copy(M["wheel"]), mat4(None, (TRACK_X * s, y, WHEEL_Z)) @ flip_ @ mat4(A(rotm("X", 17 * i)))))
        for (y, z, _), n in ((IDLER, "wheel"), (SPROCKET, "sprocket")): out.append(place(copy(M[n]), mat4(None, (TRACK_X * s, y, z)) @ flip_ @ np.diag([1, .84, .84, 1])))
        for m in link_side(s): out.append(place(copy(M["link"]), m))
    return out


if what in ("all", "parts"):
    def wet(p, z): return np.ones(len(p)), np.zeros(len(p)), np.where(np.isin(z, [Zi("hot"), Zi("lamp")]), 0.0, .85)
    for c in M.values(): materials(c, ZONES, ALIVE, "veh_tank"); vcolor(c, wet)
    S = {"body": [bx.socket("turret", tuple(RING)), bx.socket("grill", (0, -2.52, 1.50)), bx.socket("exhaust_l", (-1.24, -3.31, 1.77), rot=(R(90), 0, 0)), bx.socket("exhaust_r", (1.24, -3.31, 1.77), rot=(R(90), 0, 0)), bx.socket("track_l", (-TRACK_X, 0, 0)), bx.socket("track_r", (TRACK_X, 0, 0)), bx.socket("lamp_l", (-1.22, 2.48, 1.42)), bx.socket("lamp_r", (1.22, 2.48, 1.42)), bx.socket("tail_l", (-.86, -3.19, 1.26), rot=(0, 0, R(180))), bx.socket("tail_r", (.86, -3.19, 1.26), rot=(0, 0, R(180))), bx.socket("fan_l", (-FAN[0], FAN[1], FAN[2])), bx.socket("fan_r", tuple(FAN))] + [bx.socket(f"wheel_{i}", (TRACK_X, y, WHEEL_Z)) for i, y in enumerate(WHEEL_Y)],
        "turret": [bx.socket("gun", tuple(GUN)), bx.socket("mg", tuple(MG)), bx.socket("hatch", (.30, -.30, .93)), bx.socket("searchlight", (.52, 1.05, .66))], "gun": [bx.socket("muzzle", (0, 4.24, 0))], "mg": [bx.socket("muzzle", (0, 1.01, .068)), bx.socket("eject", (.06, .02, .05))]}
    smart_lods({.42: .11, .14: .45}); bx.export_mesh(M["body"], "veh_tank_hull", lods=[(1.0, 24), (.42, 60), (.14, 1e9)], sockets=S["body"]); bx.export_mesh(M["turret"], "veh_tank_turret", lods=[(1.0, 24), (.42, 60), (.14, 1e9)], sockets=S["turret"])
    smart_lods({.40: .05, .15: .10}); bx.export_mesh(M["mantlet"], "veh_tank_mantlet", lods=[(1.0, 22), (.40, 1e9)]); bx.export_mesh(M["gun"], "veh_tank_gun", lods=[(1.0, 22), (.40, 60), (.15, 1e9)], sockets=S["gun"]); bx.export_mesh(M["mg"], "veh_tank_mg", lods=[(1.0, 15), (.40, 40), (.15, 1e9)], sockets=S["mg"])
    smart_lods({.45: .12, .12: .20}); bx.export_mesh(M["link"], "veh_tank_track", lods=[(1.0, 11), (.45, 26), (.12, 1e9)]); bx.export_mesh(M["wheel"], "veh_tank_wheel", lods=[(1.0, 12), (.45, 30), (.12, 1e9)]); bx.export_mesh(M["sprocket"], "veh_tank_sprocket", lods=[(1.0, 12), (.45, 30), (.12, 1e9)]); bx.export_mesh(M["fan"], "veh_tank_fan", lods=[(1.0, 18), (.45, 1e9)])

if what == "show":                                           # the whole tank in one piece, only for pictures and the icon
    for name, turn, up, roof in (("show", 24, 5, 30), ("icon", 0, 2, 0)):
        t = mat4(A(rotm("Z", turn)), RING); g = t @ mat4(A(rotm("X", up)), GUN); parts = [copy(M["body"])] + running() + [place(copy(M["turret"]), t), place(copy(M["mantlet"]), g), place(copy(M["gun"]), g), place(copy(M["mg"]), t @ mat4(A(rotm("Z", roof)), MG))] + [place(copy(M["fan"]), mat4(None, FAN * [s, 1, 1])) for s in (1, -1)]
        save_show(joined(parts), f"{work}/tank_{name}.npz", ZONES)

if what in ("all", "wreck"):
    # ---- one round too many went into the engine: turret thrown out of its ring, gun down, one track off its wheels, coolers burst
    w = Wreck(M["body"], ZONES); z = lambda q, *n: q["z"] in n; w.drop(lambda q: z(q, "glass", "hose", "cloth", "wood") or (z(q, "wire") and q["c"][1] < -2)); w.drop(lambda q: q["c"][0] > 1.0 and q["c"][1] > 2.3 and q["c"][2] > 1.2 and q["hi"][0] < 1.40)
    lid = {s: w.find(lambda q, s=s: q["c"][0] * s > .02 and -3.05 < q["c"][1] < -2.0 and q["c"][2] > 1.50 and abs(q["c"][0]) < 1.02) for s in (1, -1)}; w.turn(lid[1], (1.0, -2.5, 1.60), "Y", 62, (.12, -.05, .12)); w.turn(lid[-1], (-.5, -3.0, 1.55), "X", 21, (-.05, -.18, .02))
    sk = {s: w.find(lambda q, s=s: q["c"][0] * s > 1.55 and q["c"][2] < 1.15 and q["lo"][2] < 1.09) for s in (1, -1)}
    for s in (1, -1):
        for i, (a, b, d) in enumerate(((3.0, 1.65, 26), (1.65, .55, 9), (.55, -.55, 34 if s > 0 else 6), (-.55, -1.63, 0), (-1.63, -3.0, 17))): ids = [k for k in sk[s] if b < w.info[k]["c"][1] <= a]; w.turn(ids, (1.58 * s, (a + b) / 2, 1.12), "Y", -d * s, (0, 0, -.02 * i))
    crate = w.find(lambda q: 1.0 < q["c"][0] < 1.5 and -1.5 < q["c"][1] < .5 and q["c"][2] > 1.52); w.turn(crate, (1.2, -.4, 1.5), "Z", 9, (.03, .02, 0)); P = w.co; P[:] += vnoise(P, 1.0, 1) * [.022, .022, .024] + vnoise(P, 3.4, 2) * .009; back = np.exp(-(((P[:, 1] + 2.5) / .7)**2 + (P[:, 0] / .9)**2)) * (P[:, 2] > 1.3); P[:, 2] += back * .10; w.done()
    # the right track lies on the ground beside the wheels, the left one still hangs around them
    def off(s):
        if s < 0: return link_mats(.3, s)
        out = []; r = np.random.default_rng(4)
        for k, m in enumerate(link_mats(.0, s)):
            y, h = m[1, 3], m[2, 3]
            if h > .60 or y > 2.3: continue                   # the upper half ran off to the front
            out.append(m)
        n = TRACK_LINKS - len(out)
        for k in range(n): a = np.radians(12 + 70 * np.clip((k - 4) / 14, 0, 1) + 7 * np.sin(k * .7) - 60 * np.clip((k - 20) / 9, 0, 1)); d = A([np.sin(a), np.cos(a)]); pos = pos + d * .172 if k else A([TRACK_X, 2.12]); m = mat4(A(rotm("Z", -np.degrees(a))) @ A(rotm("Y", 180 + r.uniform(-4, 4))) @ A(rotm("X", r.uniform(-4, 4))), (pos[0], pos[1], .030 + r.uniform(0, .02))); out.append(m)
        return out
    parts = [M["body"]] + running(off); t = mat4(A(rotm("Z", -31)) @ A(rotm("X", -7)) @ A(rotm("Y", 11)), RING + [.16, .10, .10]); g = t @ mat4(A(rotm("X", -11)), GUN); gun = M["gun"]; co = bu.verts(gun).astype(float); u = np.clip((co[:, 1] - 3.70) / .5, 0, 1); ang = np.arctan2(co[:, 2], co[:, 0]); petal = u * (co[:, 1] > 3.7); rr = 1 + petal * .9 * (.6 + .4 * np.sin(ang * 5)); co[:, 0] *= rr; co[:, 2] *= rr; co[:, 1] -= petal * .16 * (.5 + .5 * np.sin(ang * 5)); gun.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); gun.data.update()
    tw = Wreck(M["turret"], ZONES); tw.drop(lambda q: z(q, "glass", "cloth", "hose") or (z(q, "rubber") and q["c"][2] > .9)); hatch = tw.find(lambda q: abs(q["c"][0] - .30) < .14 and abs(q["c"][1] + .30) < .27 and q["lo"][2] > .85 and q["hi"][2] < 1.0); tw.turn(hatch, (.30, -.57, .88), "X", -118); P = tw.co; P[:] += vnoise(P, 1.3, 6) * .016; tw.done()
    parts += [place(M["turret"], t), place(M["mantlet"], g), place(gun, g @ mat4(None, (0, -.30, 0))), place(M["mg"], t @ mat4(A(rotm("Z", 80)) @ A(rotm("X", -20)), MG))] + [place(copy(M["fan"]), mat4(A(rotm("Y", 40 * s)) @ A(rotm("X", 25)), FAN * [s, 1, 1] + [0, .1, .05])) for s in (1, -1)]
    wr = joined(parts); materials(wr, ZONES, {}, "veh_tank_burnt")
    def ash(p, z_): n1, n2 = vnoise(p, .8, 7)[:, 0], vnoise(p, 2.8, 8)[:, 1]; hot = np.exp(-(((p[:, 1] + 1.6) / 1.9)**2)) * np.clip(p[:, 2] - .6, 0, 1); return np.clip(.50 + .28 * np.clip(p[:, 2], 0, 1.6) + .12 * n2, .3, 1), np.clip(.38 + .55 * n1 + .28 * n2 + .75 * hot, 0, 1), np.full(len(p), .5)
    vcolor(wr, ash); smart_lods({.36: .12, .10: .45}); bx.export_mesh(wr, "veh_tank_wreck", lods=[(1.0, 22), (.36, 58), (.10, 1e9)], sockets=[bx.socket("fire_a", (.05, -2.35, 1.62)), bx.socket("fire_b", (-.42, .35, 1.62))]); save_show(wr, f"{work}/tank_wreck.npz", ZONES)

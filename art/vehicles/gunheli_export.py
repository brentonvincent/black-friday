"""Exports the attack helicopter: data/mesh/veh_gunheli.bfm, veh_gunheli_mount.bfm, veh_gunheli_gun.bfm and veh_gunheli_wreck.bfm.
  tools/room.sh 3 blender -b --factory-startup -P art/vehicles/gunheli_export.py -- <work folder> [body|wreck]
The mount turns about the ball in the ring under the wing, the gun spins about its own axis in the mount. The wreck is the same model after the fall: same parts, same texture space, nothing extra on the card."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vkit import *
work = bu.args()[0]; what = (bu.args() + ["all"])[1]; bpy.ops.wm.open_mainfile(filepath=f"{work}/gunheli.blend"); bx = bu.bx; o = bpy.data.objects["gunheli"]; ZONES = [str(z) for z in np.load(f"{work}/gunheli.npz")["zones"]]
MOUNT, GUN = 20.0, 30.0; ALIVE, BURNT = {"glass": "veh_glass"}, {}; Zi = ZONES.index; R = np.radians
body, mount, gun = only(o, "body"), only(o, "mount", (0, -MOUNT, 0)), only(o, "gun", (0, -GUN, 0)); bpy.data.objects.remove(o)

if what in ("all", "body"):
    def wet(p, z): x, y, h = np.abs(p[:, 0]), p[:, 1], p[:, 2]; inside = (x < .66) & (y > -.92) & (y < 2.38) & (h > .88) & (h < 2.43); return np.where(inside, .9, 1.0), np.zeros(len(p)), np.where(inside | np.isin(z, [Zi("engine"), Zi("hot")]), 0.0, .85)
    for c in (body, mount, gun): materials(c, ZONES, ALIVE, "veh_gunheli"); vcolor(c, wet)
    d = unit([0, .80, -.60]); lens = A([0, 2.66, .385]) + d * .28; down = -np.degrees(np.arcsin(.60))
    S = [bx.socket("rotor", (0, 0, 3.62)), bx.socket("tailrotor", (.22, -7.10, 2.95)), bx.socket("searchlight", tuple(lens), rot=(R(down), 0, 0)), bx.socket("rope_l", (-1.35, 0, 2.385)), bx.socket("rope_r", (1.35, 0, 2.385)), bx.socket("gun_l", (-1.25, .52, .80)), bx.socket("gun_r", (1.25, .52, .80)),
        bx.socket("nav_l", (-1.70, .72, 1.42)), bx.socket("nav_r", (1.70, .72, 1.42)), bx.socket("nav_tail", (0, -7.64, 3.78)), bx.socket("beacon", (0, -1.40, .48)), bx.socket("engine", (0, -1.35, 2.95)), bx.socket("tail", (0, -5.90, 2.40)), bx.socket("exhaust_l", (-.47, -2.14, 3.01), rot=(0, 0, R(180))), bx.socket("exhaust_r", (.47, -2.14, 3.01), rot=(0, 0, R(180)))]
    smart_lods({.42: .10, .13: .42}); bx.export_mesh(body, "veh_gunheli", lods=[(1.0, 22), (.42, 58), (.13, 1e9)], sockets=S); smart_lods({.45: .05, .16: .12}); bx.export_mesh(mount, "veh_gunheli_mount", lods=[(1.0, 16), (.45, 40), (.16, 1e9)], sockets=[bx.socket("eject", (-.20, -.13, -.41))]); bx.export_mesh(gun, "veh_gunheli_gun", lods=[(1.0, 16), (.45, 40), (.16, 1e9)], sockets=[bx.socket("muzzle", (0, .85, 0))])

if what in ("all", "wreck"):
    # ---- the hull lies on its belly, a little on its right side; skids splayed out, nose crushed, tail torn off behind the cabin and rolled on its side.
    # It stays where the rules have two solid boxes (wreck_boxes() in src/game/vehicles.cpp): cabin 2.2 x 5.2 m, tail .64 x 5 m straight behind it
    w = Wreck(body, ZONES); z = lambda q, *n: q["z"] in n
    w.drop(lambda q: z(q, "glass", "crew") or (z(q, "hose") and q["c"][1] > -.3) or (z(q, "rubber") and q["c"][2] > 1.6) or (q["c"][1] > 1.45 and q["c"][2] > 2.47) or (z(q, "lamp") and q["c"][2] > 2.3)); w.drop(lambda q: q["c"][2] < .72 and q["c"][1] > 2.0 and abs(q["c"][0]) < .5)
    tail = w.find(lambda q: q["c"][1] < -2.40 and q["hi"][1] < -2.0); skid = {s: w.find(lambda q, s=s: q["c"][0] * s > .5 and q["c"][2] < .52 and q["hi"][2] < .66 and q["c"][1] > -2.2) for s in (1, -1)}; arm = {s: w.find(lambda q, s=s: q["c"][0] * s > .30 and q["c"][2] < .64 and q["c"][1] > -2.2 and q["z"] in ("steel", "frame")) for s in (1, -1)}
    for s in (1, -1): w.turn(sorted(set(skid[s] + arm[s])), (.44 * s, 0, .60), "Y", -36 * s if s > 0 else 41, (0, 0, .0))
    wing = {s: w.find(lambda q, s=s: q["c"][0] * s > .72 and .1 < q["c"][1] < 1.05 and q["c"][2] > .98 and q["c"][2] < 1.85) for s in (1, -1)}; w.turn(wing[1], (.70, .65, 1.46), "Y", 31); w.turn(wing[1], (.70, .65, 1.40), "Z", -14); w.turn(wing[-1], (-.70, .65, 1.46), "Y", 11)
    boom = {s: w.find(lambda q, s=s: q["c"][0] * s > .55 and abs(q["c"][1]) < .35 and q["c"][2] > 2.38) for s in (1, -1)}; w.turn(boom[1], (.55, 0, 2.5), "Y", 58); w.turn(boom[-1], (-.55, 0, 2.5), "Z", 38)
    door = {s: w.find(lambda q, s=s: q["c"][0] * s > .60 and -2.05 < q["c"][1] < -.80 and q["c"][2] > .92 and q["hi"][2] < 2.62 and q["lo"][1] < -.86 and q["hi"][1] < -.80 and (z(q, "rust", "frame") or (z(q, "steel") and abs(q["c"][0]) > .70))) for s in (1, -1)}
    mast = w.find(lambda q: abs(q["c"][0]) < .3 and abs(q["c"][1]) < .3 and q["c"][2] > 2.99); w.turn(mast, (0, 0, 2.95), "X", 13); w.turn(mast, (0, 0, 2.95), "Y", 9)
    cowl = w.find(lambda q: z(q, "skin", "plate") and -.95 < q["c"][1] < -.4 and q["c"][2] > 2.5 and abs(q["c"][0]) > .1); w.turn(cowl[:3], (.5, -.66, 2.5), "Y", 35, (.10, 0, .05)); loose = w.find(lambda q: z(q, "plate") and -1.6 < q["c"][1] < -1.0 and q["c"][2] > 2.5); w.turn(loose, (0, -1.3, 2.6), "X", 24, (0, -.2, .1))
    # dents: the sheets buckle, the nose is pushed in, everything that would be under the ground is flattened
    keep = ~w.verts(list(w.gone)); P = w.co; near = keep & (P[:, 1] > -2.5); P[near] += vnoise(P[near], 1.15, 1) * A([.055, .045, .050]) + vnoise(P[near], 3.6, 2) * .020; k = np.clip((P[:, 1] - 2.05) / 1.35, 0, 1); q = k * k * near; P[:, 1] -= q * .62; P[:, 2] += q * (.16 + .10 * np.sin(P[:, 0] * 9)); P[:, 0] *= 1 + q * .10; roof = near & (P[:, 2] > 2.2) & (P[:, 1] > .9); P[roof, 2] -= .22 * np.clip((P[roof, 1] - .9) / .7, 0, 1)
    P[near] = (P[near] - [0, 0, .55]) @ A(rotm("X", -3.5)).T @ A(rotm("Y", 8.0)).T + [0, 0, .16]; t = w.verts(tail)
    # the right door hangs from one roller, the left one lies on the ground with its mark up
    c = A([.80, -.95, 2.02]); w.turn(door[1], c, "X", -23, (.05, 0, -.04)); g = w.verts(door[-1]); P[g] = (P[g] - P[g].mean(0)) @ A(rotm("Y", 86)).T @ A(rotm("Z", 27)).T; P[g] += [-2.05, -1.35, .10 - P[g][:, 2].min() * .35]; P[g, 2] = np.maximum(P[g, 2], .012)
    # tail: broken behind the cabin and rolled on its side
    v = P[t] - [0, -2.42, 2.05]; v += vnoise(v, 1.3, 3) * [.035, .03, .035]; bend = np.clip((-v[:, 1] - 1.55) / 3.4, 0, 1); v[:, 0] += bend**2 * .35; v = v @ A(rotm("Y", -62)).T @ A(rotm("X", 11.5)).T @ A(rotm("Z", 4)).T; P[t] = v + [.02, -2.72, 1.00]; under = t & (P[:, 2] < .03); P[under, 2] = .02 + np.abs(vnoise(P[under], 2.0, 5)[:, 2]) * .03
    under = near & keep & (P[:, 2] < .03); P[under, 2] = .015 + np.abs(vnoise(P[under], 2.2, 4)[:, 2]) * .035; w.co = P; w.done()
    # ---- both guns: one still in its ring under the bent wing, one torn off; the barrels of both bent a little
    def weapon(m4, bend):
        a, b = copy(mount), copy(gun); co = bu.verts(b).astype(float); u = np.clip((co[:, 1] - .3) / .55, 0, 1); co[:, 0] += bend * u * u; b.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); b.data.update(); return [place(x, m4) for x in (a, b)]
    parts = [body] + weapon(mat4(A(rotm("Z", -24)) @ A(rotm("X", -16)) @ A(rotm("Y", 38)), (1.02, .30, .36)), .05) + weapon(mat4(A(rotm("Z", 71)) @ A(rotm("Y", -100)) @ A(rotm("X", 4)), (-2.15, 1.55, .17)), -.10)
    # ---- blades: two broken stumps at the hub, two pieces on the ground. They borrow the dark paint of one large hull sheet
    me = body.data; zf = fattr(me, "zone"); ar = np.empty(len(me.polygons)); me.polygons.foreach_get("area", ar); best = max((p for p in me.polygons if zf[p.index] == Zi("skin") and len(p.vertices) == 4), key=lambda p: p.area); uv = A([me.uv_layers["UVMap"].data[i].uv[:] for i in best.loop_indices]); U0, UA, UB = uv.mean(0), (uv[1] - uv[0]) * .40, (uv[3] - uv[0]) * .40
    def blade(L, m4, curl, seed, chord=.36):
        n = 9; V, F = [], []; r = np.random.default_rng(seed)
        for i in range(n):
            s = i / (n - 1); y = L * s; dz = curl * s * s; tear = (r.uniform(-.10, .10) if i == n - 1 else 0); V += [(-chord / 2 + tear * .3, y + tear, dz), (-chord * .30, y + tear * .5, dz + .026), (chord * .10, y, dz + .022), (chord / 2, y - tear, dz - .004), (chord * .10, y, dz - .014), (-chord * .30, y, dz - .018)]
        for i in range(n - 1):
            for k in range(6): a, b = i * 6 + k, i * 6 + (k + 1) % 6; F.append([a, b, b + 6, a + 6])
        F += [list(range(6))[::-1], [(n - 1) * 6 + k for k in range(6)]]; b = bu.mesh("blade", A(V, float), F, smooth=False); m = b.data
        for nm, val in (("zone", Zi("skin")), ("part", 90000 + seed), ("mir", 0)): at = m.attributes.new(nm, 'INT', 'FACE'); at.data.foreach_set("value", np.full(len(m.polygons), val, np.int32))
        l = m.uv_layers.new(name="UVMap")
        for p in m.polygons:
            for i in p.loop_indices: x, y, _ = m.vertices[m.loops[i].vertex_index].co; l.data[i].uv = U0 + UA * (y / L * 2 - 1) + UB * (x / chord * 2)
        return place(b, m4)
    hub = A([-.06, -.16, 3.02]); T = lambda yaw, pitch, at, roll=0: mat4(A(rotm("Z", yaw)) @ A(rotm("X", pitch)) @ A(rotm("Y", roll)), at); parts += [blade(2.5, T(-58, -9, hub, 12), -.75, 1), blade(1.35, T(63, 6, hub, -20), .28, 2), blade(1.0, T(171, -30, hub, 9), -.32, 3), blade(3.4, T(38, 1.2, (2.0, .9, .05), 4), .16, 4), blade(2.1, T(112, -1, (-1.9, 3.1, .09), 170), .10, 5)]
    wr = joined(parts); materials(wr, ZONES, BURNT, "veh_gunheli_burnt")
    def ash(p, z_): n1 = vnoise(p, .9, 7)[:, 0]; n2 = vnoise(p, 3.1, 8)[:, 1]; hot = np.exp(-(((p[:, 1] + .9) / 1.9)**2 + ((p[:, 2] - 1.9) / 1.3)**2)); d = np.clip(.42 + .55 * n1 + .30 * n2 + .55 * hot, 0, 1); far = np.clip((-p[:, 1] - 3.4) / 2.5, 0, 1); return np.clip(.55 + .25 * np.clip(p[:, 2], 0, 1.6) + .15 * n2, .3, 1), d * (1 - .55 * far), np.full(len(p), .5)
    vcolor(wr, ash); co = bu.verts(wr); print("[wreck] bounds", co.min(0).round(2), co.max(0).round(2)); smart_lods({.40: .10, .12: .42}); bx.export_mesh(wr, "veh_gunheli_wreck", lods=[(1.0, 22), (.40, 58), (.12, 1e9)], sockets=[bx.socket("fire_a", (.05, -.95, 2.35)), bx.socket("fire_b", (.08, -3.05, .95))])
    me = wr.data; me.calc_loop_triangles(); lt = A([t.loops[:] for t in me.loop_triangles]).ravel(); vi = A([l.vertex_index for l in me.loops]); uvs = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uvs); nr = np.empty(len(me.loops) * 3, np.float32); me.loops.foreach_get("normal", nr); pi = A([t.polygon_index for t in me.loop_triangles]); np.savez_compressed(f"{work}/wreck.npz", v=co, t=vi[lt].reshape(-1, 3), n=nr.reshape(-1, 3)[lt].reshape(-1, 3, 3), uv=uvs.reshape(-1, 2)[lt].reshape(-1, 3, 2), zone=fattr(me, "zone")[pi], zones=np.array(ZONES), bones=np.array(["body"]), vb=np.zeros(len(co), int))

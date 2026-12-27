"""Builds the store: layout.py (plan, collision, markers) + arch.py and friends (building) -> data/map/store.bfmap and data/mesh/arch_*.bfm.
python3 art/map/build.py [--no-arch] [--no-bake]     --no-arch: place everything but do not write the building's meshes again. At the end tools/bake.sh makes the light for it (a few seconds on the graphics card); --no-bake leaves that out, then the game uses its quick light"""
import math, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bfio, layout, materials
def hull(q):
    """Corners of the convex outline around points in the plane, counter-clockwise."""
    q = sorted(set(map(tuple, q.round(5).tolist()))); out = []
    if len(q) < 3: return q
    for s in (q, q[::-1]):
        k = []
        for p in s:
            while len(k) > 1 and (k[-1][0] - k[-2][0]) * (p[1] - k[-2][1]) - (k[-1][1] - k[-2][1]) * (p[0] - k[-2][0]) <= 1e-9: k.pop()
            k.append(p)
        out += k[:-1]
    return out
def rest(p, c, R):
    """Lets a tipped thing fall on over its contact points until its middle c lies above them. Nothing stays on one edge, in the air. p: vertices of the mesh."""
    import numpy as np
    for _ in range(300):
        w = p @ R.T; h = w[:, 1] - w[:, 1].min(); q = np.array(hull(w[h < .002][:, [0, 2]])); m = (R @ c)[[0, 2]]; e = np.roll(q, -1, 0) - q; n = np.stack([e[:, 1], -e[:, 0]], 1)
        if len(q) > 2 and ((m - q) * n).sum(1).max() <= 0: break
        t = np.clip(((m - q) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1); f = q + e * t[:, None]; k = np.linalg.norm(f - m, axis=1).argmin(); o = np.linalg.norm(f[k] - m)
        if o < .004: break
        d = (m - f[k]) / o; u = (w[:, [0, 2]] - f[k]) @ d; near = (u > 1e-3) & (h >= .002)          # it turns over the point or edge nearest to its middle, until the next vertex meets the floor
        if not near.any(): break
        a = float(np.arctan2(h[near], u[near]).min()) + 1e-4; x = np.array([d[1], 0, -d[0]]); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); R = (np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K) @ R
    return R
def settle(s):
    """Tipped things lie on the ground with their real shape, in a pose in which they would stay, whatever version of the mesh is in data/mesh."""
    import numpy as np
    from propdb import P
    from layout import ground_y
    done = {}
    for i in s.instances:
        if not (i["tipped"] and i["on"] and i["tag"] in ("dressing", "tipped")): continue
        yaw = i["yaw"] * math.pi / 180; Y = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]]); own = Y.T @ i["rot"]; key = (i["mesh"], *np.round(own, 3).ravel())          # its pose without the direction it lies in
        if key not in done:
            d = bfio.mesh_data(i["mesh"], 0) if bfio.mesh_head(i["mesh"]) is not None else None; w, dp, h = P[i["mesh"]]["size"]
            if d is None: q = np.array([(a, b, c) for a in (-w / 2, w / 2) for b in (0, h) for c in (-dp / 2, dp / 2)]); done[key] = own, float((q @ own.T)[:, 1].min())
            else: q = np.asarray(d["pos"], float); t = q[d["tri"]]; a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); own = rest(q, (t.mean(1) * a[:, None]).sum(0) / a.sum(), own); done[key] = own, float((q @ own.T)[:, 1].min())
        i["rot"] = Y @ done[key][0]; i["pos"][1] = ground_y(i["pos"][0], i["pos"][2]) - done[key][1] + .002
HEAPS = ("debris_", "flyer_pile", "clothes_heap", "glass_shards", "arch_bag", "arch_cups", "arch_spill")                      # they thin out at the rim and may touch
def footprints(s):
    """Rectangles on the plan. What is solid: middle, half size, axes, from y, to y. And the loose things on the ground: the same, with the number of the instance."""
    import numpy as np
    from store import BULLETS, MOVE
    from layout import ground_y
    solid = [(c["c"][[0, 2]], c["h"][[0, 2]], np.array([[math.cos(c["yaw"]), -math.sin(c["yaw"])], [math.sin(c["yaw"]), math.cos(c["yaw"])]]), c["c"][1] - c["h"][1], c["c"][1] + c["h"][1], c["inst"]) for c in s.colliders if c["flags"] & (BULLETS | MOVE) and c["tag"] != "floor" and not c["tag"].startswith("skylight")]; loose = []; own = {c["inst"] for c in s.colliders}
    for k, i in enumerate(s.instances):
        h = bfio.mesh_head(i["mesh"])
        if h is None or k in own or i["tipped"] or i["hang"] or i["tag"] != "dressing" or i["mesh"].startswith("arch_") or h["hi"][1] - h["lo"][1] < .05 or abs(i["pos"][1] - ground_y(i["pos"][0], i["pos"][2])) > .06: continue
        a = i["yaw"] * math.pi / 180; X = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); lo, hi = np.array(h["lo"], float), np.array(h["hi"], float); m = (lo + hi)[[0, 2]] / 2; r = (hi - lo)[[0, 2]] / 2 * (.85 if i["mesh"].startswith(HEAPS) else 1)
        loose.append([i["pos"][[0, 2]] + m[0] * X[0] + m[1] * X[1], r, X, i["pos"][1] + lo[1], i["pos"][1] + hi[1], k])
    return solid, loose
def inside(at, a, b):
    """How deep does rectangle a stand in rectangle b, for many places at (n, 2) of its middle? 0 = beside it."""
    import numpy as np
    d = np.full(len(at), 9.0)
    for n in (*a[2], *b[2]): d = np.minimum(d, (np.abs(a[2] @ n) * a[1]).sum() + (np.abs(b[2] @ n) * b[1]).sum() - np.abs((b[0] - at) @ n))
    return np.maximum(d, 0)
def crowded(s, solid, loose, n, at, reach=0.0):
    """Everything loose thing n stands in, at the given places: the deepest overlap beyond what is allowed."""
    import numpy as np
    a = loose[n]; heap = s.instances[a[5]]["mesh"].startswith(HEAPS); R = np.linalg.norm(a[1]) + reach; worst = np.zeros(len(at))
    for kind, L in ((0, solid), (1, loose)):
        for m, b in enumerate(L):
            if (kind and m == n) or b[5] == a[5] or np.abs(b[0] - a[0]).max() > R + np.linalg.norm(b[1]) or min(a[4], b[4]) - max(a[3], b[3]) < .03: continue
            ok = .03 if not kind else .25 if heap or s.instances[b[5]]["mesh"].startswith(HEAPS) else .02; worst = np.maximum(worst, inside(at, a, b) - ok)
    return worst
def make_room(s):
    """Cartons and litter are strewn at random and by hand. What ends up in a shelf, a pallet or another carton goes to the nearest free place, at most 1.3 m away."""
    import numpy as np
    from layout import in_play, ground_y, cover_y
    up = lambda q: max(ground_y(*q), cover_y(*q)) if ground_y(*q) == 0 else ground_y(*q); solid, loose = footprints(s); moved = stuck = 0; ring = np.array([(r * math.sin(a), r * math.cos(a)) for r in np.arange(.04, 1.31, .06) for a in np.linspace(0, math.tau, 32, endpoint=False)])
    for n, a in enumerate(loose):
        i = s.instances[a[5]]
        if crowded(s, solid, loose, n, a[0][None])[0] <= 0: continue
        at = a[0] + ring; w = crowded(s, solid, loose, n, at, 1.3); ok = [k for k in np.flatnonzero(w <= 0) if in_play(*at[k]) or not in_play(*a[0])]
        if not ok: stuck += 1; continue
        d = at[ok[0]] - a[0]; a[0] = at[ok[0]]; i["pos"][1] += up(at[ok[0]]) - up(a[0] - d); i["pos"][0] += d[0]; i["pos"][2] += d[1]; moved += 1
    s.room = moved, stuck
def weather(s):
    """Whatever stands in the open gets the mark for it: rain runs down on it, it mirrors the sky, and no black spot of a blackout reaches it. Not under the canopy at the front doors."""
    import numpy as np
    from layout import outdoors
    for i in s.instances:
        h = bfio.mesh_head(i["mesh"])
        if h is None or i["flags"] & bfio.EXTERIOR: continue
        R = np.asarray(i["rot"], float); c = R @ ((np.array(h["lo"], float) + np.array(h["hi"], float)) / 2) + i["pos"]
        if i["mesh"].startswith("arch_decw"): c = c + .3 * R[:, 2] / max(np.linalg.norm(R[:, 2]), 1e-6)
        if outdoors(c[0], c[2]) and not (abs(c[0]) < 13.6 and 32 < c[2] < 38): i["flags"] |= bfio.EXTERIOR
def full(write=False):
    """The complete Store: plan plus building, dressing and lights."""
    import arch, arch_out, arch_yard, arch_parts, dressing, lights, upper_look
    s = layout.build(); A = arch.Arch(s, write); arch.build(A); arch_out.build(A); arch_yard.build(A); arch_parts.build(A); upper_look.build(A); dressing.build(A); lights.build(A); make_room(s); settle(s); weather(s); s.arch = A; return s
def main():
    t = time.time(); write = "--no-arch" not in sys.argv; materials.write(); s = full(write); m = dict(instances=s.instances, colliders=s.colliders, lights=s.lights, markers=s.markers, bounds=s.bounds)
    n = bfio.write_map(os.path.join(bfio.MAP_DIR, "store.bfmap"), m); print(f"store.bfmap: {len(s.instances)} instances, {len(s.colliders)} colliders, {len(s.lights)} lights, {len(s.markers)} markers, {n / 1024:.0f} KB; {len(s.arch.names)} building meshes{f' written, {s.arch.tris} triangles' if write else ''}, {time.time() - t:.1f} s")
    if "--no-bake" not in sys.argv and subprocess.run([os.path.join(bfio.ROOT, "tools", "bake.sh")], stderr=subprocess.STDOUT).returncode: print("ERROR: the light was NOT baked, it still belongs to the map before this one. Run tools/bake.sh again"); sys.exit(1)
    return s
if __name__ == "__main__": main()

"""Checks the finished store map: can everything be reached, do the doors work, does anything overlap or float, are the spawns fair and hidden, is there cover and light everywhere, how long are the sight lines, are the budgets kept.
~/gen3d/.venv/bin/python art/map/check.py [--pictures]      exit code 1 when a hard rule is broken
~/gen3d/.venv/bin/python art/map/check.py --backs <folder for its files> [places, 40]      only lists surfaces that can be seen from behind (seethrough.py, about 10 s per place)"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
import cv2, bfio, layout, build
from bfio import *
from propdb import P
import outside, upper as U
CELL = .1; STEP, TALL = .42, 1.8                            # step height and standing height of a body
FAILS, WARN = [], []
def fail(t): FAILS.append(t); print("  FAIL", t)
def warn(t): WARN.append(t); print("  note", t)
def corners(c, h, yaw): R = rot_yaw(yaw); return np.array([((R @ np.array([a * h[0], 0, b * h[2]])) + c)[[0, 2]] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
def sat_depth(A, B):
    """Overlap depth of two convex quads in the plane (0 = apart)."""
    best = 1e9
    for Q in (A, B):
        for i in range(4):
            e = Q[(i + 1) % 4] - Q[i]; n = np.array([e[1], -e[0]]); l = np.hypot(*n)
            if l < 1e-9: continue
            n /= l; a, b = A @ n, B @ n; o = min(a.max(), b.max()) - max(a.min(), b.min())
            if o <= 0: return 0.0
            best = min(best, o)
    return best

class Grid:
    def __init__(s, m):
        s.x0, s.x1, s.z0, s.z1 = -66.0, 68.0, -60.0, 75.0; s.nx, s.nz = int(round((s.x1 - s.x0) / CELL)), int(round((s.z1 - s.z0) / CELL)); C = m["col"]; s.C = C
        s.block = np.zeros((s.nz, s.nx), bool); s.floor = np.zeros_like(s.block); s.height = np.zeros((s.nz, s.nx), np.float32); s.sight = np.zeros_like(s.block); s.crouch = np.zeros_like(s.block)
        for c in C:
            lo, hi = c["c"][1] - c["h"][1], c["c"][1] + c["h"][1]; q = corners(c["c"], c["h"], c["yaw"]); f = int(c["flags"])
            if -.13 < hi <= .03: s.fill(s.floor, q); continue                     # walks at 0, ramps, asphalt at -0.12
            if f & MOVE and hi > STEP and lo < TALL: s.fill(s.block, q)
            if f & SIGHT and lo < 1.62 < hi: s.fill(s.sight, q)
            if f & SIGHT and lo < .95 < hi: s.fill(s.crouch, q)
            if f & MOVE and hi < 3 and lo < .3: s.fill(s.height, q, hi)
        s.block |= ~s.floor; s.clear = ndi.distance_transform_edt(~s.block) * CELL
        s.walk = s.clear >= .45; lab, _ = ndi.label(s.walk); s.label = lab; px, pz = next(q["pos"][[0, 2]] for q in m["mark"] if q["kind"] == b"player_spawn"); s.main = lab == lab[s.ij(px, pz)] if lab[s.ij(px, pz)] else np.zeros_like(s.walk)
    def ij(s, x, z): return min(max(int((z - s.z0) / CELL), 0), s.nz - 1), min(max(int((x - s.x0) / CELL), 0), s.nx - 1)
    def xz(s, i, j): return s.x0 + (j + .5) * CELL, s.z0 + (i + .5) * CELL
    def fill(s, img, q, v=True):
        lo, hi = q.min(0), q.max(0); j0, j1 = max(int((lo[0] - s.x0) / CELL) - 1, 0), min(int((hi[0] - s.x0) / CELL) + 2, s.nx); i0, i1 = max(int((lo[1] - s.z0) / CELL) - 1, 0), min(int((hi[1] - s.z0) / CELL) + 2, s.nz)
        if j1 <= j0 or i1 <= i0: return
        X, Z = np.meshgrid(s.x0 + (np.arange(j0, j1) + .5) * CELL, s.z0 + (np.arange(i0, i1) + .5) * CELL); ins = np.ones(X.shape, bool)
        for k in range(4): a, b = q[k], q[(k + 1) % 4]; ins &= ((b[0] - a[0]) * (Z - a[1]) - (b[1] - a[1]) * (X - a[0])) >= -1e-6
        if not ins.any():
            ins = np.ones(X.shape, bool)
            for k in range(4): a, b = q[k], q[(k + 1) % 4]; ins &= ((b[0] - a[0]) * (Z - a[1]) - (b[1] - a[1]) * (X - a[0])) <= 1e-6
        w = img[i0:i1, j0:j1]
        if img.dtype == bool: w |= ins
        else: np.maximum(w, np.where(ins, v, 0), out=w)
    def ray(s, x, z, ang, img, far=100.0):
        dx, dz = -math.sin(ang), -math.cos(ang); t = np.arange(.3, far, CELL * .8); j = ((x + dx * t - s.x0) / CELL).astype(int); i = ((z + dz * t - s.z0) / CELL).astype(int); ok = (i >= 0) & (j >= 0) & (i < s.nz) & (j < s.nx); h = np.zeros(len(t), bool); h[ok] = img[i[ok], j[ok]]; h |= ~ok; k = np.argmax(h); return t[k] if h.any() else far
    def sees(s, a, b, img):
        n = max(2, int(math.dist(a, b) / (CELL * .7))); j = ((np.linspace(a[0], b[0], n) - s.x0) / CELL).astype(int); i = ((np.linspace(a[1], b[1], n) - s.z0) / CELL).astype(int); ok = (i >= 0) & (j >= 0) & (i < s.nz) & (j < s.nx); return not img[i[ok], j[ok]].any()

class Rays:
    """Exact sight lines against the collision boxes (the same test the game makes)."""
    def __init__(s, m, need):
        C = [c for c in m["col"] if int(c["flags"]) & need]; s.c = np.array([c["c"] for c in C], float); s.h = np.array([c["h"] for c in C], float); y = np.array([c["yaw"] for c in C], float); s.R = np.array([rot_yaw(a).T for a in y])
    def blocked(s, a, b):
        a, b = np.array(a, float), np.array(b, float); o = np.einsum("kij,kj->ki", s.R, a - s.c); d = np.einsum("kij,j->ki", s.R, b - a); d = np.where(np.abs(d) < 1e-9, 1e-9, d); t0, t1 = (-s.h - o) / d, (s.h - o) / d; lo, hi = np.minimum(t0, t1).max(1), np.maximum(t0, t1).min(1); return bool(((lo <= hi) & (hi > 0) & (lo < .999) & (lo > 0)).any())

# what still glows red, green or white in a blackout: mesh -> height of the glow, how far in front of the mesh, how flat it can be looked at
GLOWS = {"lamp_emergency": (.05, .16, -.05), "exit_sign": (0, .08, .08), "breaker_panel": (1.6, .3, .05), "fridge_door": (1.3, .5, .05), "fridge_door_b": (1.3, .5, .05), "fridge_door_c": (1.3, .5, .05), "freezer_chest": (1.12, 0, -1), "vending_drink": (1.5, .5, .05), "atm": (1.5, .5, .05), "claw_machine": (1.5, .5, .05), "tv_wall": (1.8, .4, .05)}
def glows_seen(s, m, g):
    """For every square meter a person can stand on inside: how many of these glows are in sight (up to 45 m), and how many of them are red or green."""
    see = Rays(m, SIGHT); P = np.array([(x, 1.62, z) for i in range(0, g.nz, 10) for j in range(0, g.nx, 10) if g.main[i, j] for x, z in [g.xz(i, j)] if not outdoors(x, z) and x < 48.6]); tot, col, hidden = np.zeros(len(P), int), np.zeros(len(P), int), []
    for q in s.instances:
        if q["mesh"] not in GLOWS: continue
        up, front, flat = GLOWS[q["mesh"]]; a = math.radians(q["yaw"]); f = np.array([-math.sin(a), 0, -math.cos(a)]); p = np.array(q["pos"], float) + (0, up, 0) + f * front; d = P - p; l = np.linalg.norm(d, axis=1); o = np.einsum("kij,kj->ki", see.R, p - see.c); n = 0
        for k in np.flatnonzero((l < 45) & (d @ f > flat * l)):
            v = np.einsum("kij,j->ki", see.R, P[k] - p); v = np.where(np.abs(v) < 1e-9, 1e-9, v); t0, t1 = (-see.h - o) / v, (see.h - o) / v; lo, hi = np.minimum(t0, t1).max(1), np.maximum(t0, t1).min(1)
            if not ((lo <= hi) & (hi > .004) & (lo < .999)).any(): tot[k] += 1; col[k] += q["mesh"] in ("lamp_emergency", "exit_sign", "breaker_panel"); n += 1
        if n < 10 and q["mesh"] in ("lamp_emergency", "exit_sign"): hidden.append((q["mesh"], [round(float(c), 1) for c in q["pos"]], n))
    return P, tot, col, hidden

def ground_holes(s, x0=-112, z0=-96, x1=112, z1=126, k=4):
    """Places without any ground, half a meter wide or more. From the top of a van or a container people look over the walls: there has to be ground everywhere."""
    im = np.zeros(((z1 - z0) * k, (x1 - x0) * k), np.uint8); cache = {}
    for i in s.instances:
        m = i["mesh"]
        if not m.startswith("arch_") or m.startswith(("arch_dec", "arch_sheet", "arch_tree")): continue
        if m not in cache:
            h = bfio.mesh_head(m); d = bfio.mesh_data(m, 0) if h and h["lo"][1] < .3 else None; cache[m] = None
            if d: t = d["pos"][d["tri"].reshape(-1, 3)]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); cache[m] = t[n[:, 1] > .6 * np.linalg.norm(n, axis=1) + 1e-9]
        if cache[m] is None or not len(cache[m]): continue
        w = np.einsum("ij,tkj->tki", np.asarray(i["rot"], float), cache[m]) + np.asarray(i["pos"], float)
        for t in w[w[..., 1].max(1) < .35]: cv2.fillConvexPoly(im, np.round((t[:, [0, 2]] - (x0, z0)) * k * 16).astype(np.int32), 255, shift=4)
    d = ndi.distance_transform_edt(im == 0); lab, n = ndi.label(d > .25 * k); return [(x0 + (b[1].start + b[1].stop) / 2 / k, z0 + (b[0].start + b[0].stop) / 2 / k, float((lab[b] == q + 1).sum()) / k / k) for q, b in enumerate(ndi.find_objects(lab))]

def buried_marks(s, x0=-70, z0=-60, x1=70, z1=112, k=20):
    """Flat things on the floor (stains, paper, litter, paint) that lie hidden under a floor, carpet or curb, or that hang in the air. Compares the real surfaces, 5 cm apart."""
    FLOOR = ("arch_floor", "arch_lot_0", "arch_lot_1", "arch_lot_2", "arch_lot_gap", "arch_lot_side", "arch_walk", "arch_drive", "arch_alley", "arch_road", "arch_yard", "arch_cover", "arch_island", "arch_curb"); T = {}
    def up(m):
        if m not in T: d = bfio.mesh_data(m, 0); t = d["pos"][d["tri"].reshape(-1, 3)]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); T[m] = t[n[:, 1] > .9 * np.linalg.norm(n, axis=1) + 1e-9]
        return T[m]
    def world(i): return np.einsum("ij,tkj->tki", np.asarray(i["rot"], float), up(i["mesh"])) + np.asarray(i["pos"], float)
    pix = lambda t: np.round((t[..., [0, 2]] - (x0, z0)) * k * 16).astype(np.int32); size = np.array([(x1 - x0) * k, (z1 - z0) * k]); H = np.full(size[::-1], -9.0, np.float32); out = []
    def window(p): lo = np.clip(p.reshape(-1, 2).min(0) // 16 - 1, 0, size); hi = np.clip(p.reshape(-1, 2).max(0) // 16 + 2, 0, size); return lo, hi, np.zeros((hi - lo)[::-1], np.uint8)
    for i in s.instances:
        if not i["mesh"].startswith(FLOOR): continue
        w = world(i); w = w[w[..., 1].max(1) < .35] if len(w) else w
        for t, y in zip(pix(w), w[..., 1].mean(1)):
            lo, hi, on = window(t)
            if on.size: cv2.fillConvexPoly(on, t - lo * 16, 1, shift=4); q = H[lo[1]:hi[1], lo[0]:hi[0]]; q[(on > 0) & (q < y)] = y
    for i in s.instances:
        m = i["mesh"]; h = bfio.mesh_head(m) if i["tag"] == "dressing" or m.startswith(("arch_lot_", "arch_paint", "arch_bay")) else None
        if h is None or m.startswith(FLOOR) or h["hi"][1] - h["lo"][1] > .15 or abs(i["pos"][1]) > .3 or h["lo"][1] > .3 or i["rot"][1, 1] < .99 * np.linalg.norm(i["rot"][:, 1]) or not len(up(m)): continue
        w = world(i); p = pix(w); lo, hi, on = window(p)
        for t in p: cv2.fillConvexPoly(on, t - lo * 16, 1, shift=4)
        f = H[lo[1]:hi[1], lo[0]:hi[0]][on > 0]; f = f[f > -9]
        if len(f) and ((f > w[..., 1].max() + .0005).mean() > .06 or (f < w[..., 1].min() - .035).mean() > .12): out.append((m, i["pos"].round(2).tolist()))
    return out

class Eye:
    """The real surfaces that the game draws, for short looks in one direction."""
    def __init__(e, s):
        e.T = {}; e.I = []
        for i in s.instances:
            h = bfio.mesh_head(i["mesh"])
            if h is not None: lo, hi = np.array(h["lo"], float), np.array(h["hi"], float); R = np.asarray(i["rot"], float); c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ R.T + i["pos"]; e.I.append((i, lo, hi, R, c.min(0), c.max(0)))
        e.lo, e.hi = np.array([q[4] for q in e.I]), np.array([q[5] for q in e.I])
    def tri(e, m):
        if m not in e.T: d = bfio.mesh_data(m, 0); e.T[m] = d["pos"][d["tri"].reshape(-1, 3)]
        return e.T[m]
    def look(e, o, d, L, me, skip=()):
        """From the points o along d, at most L far: how far away is the first face turned to the eye, and whose is it? me: a thing that is not seen."""
        a, b = np.minimum(o, o + d * L).min(0) - .002, np.maximum(o, o + d * L).max(0) + .002; best = np.full(len(o), 9e9); who = np.full(len(o), "", object)
        for k in np.flatnonzero(((e.lo <= b) & (e.hi >= a)).all(1)):
            i = e.I[k][0]
            if k == me or i["mesh"].startswith(skip): continue
            t = np.einsum("ij,tkj->tki", e.I[k][3], e.tri(i["mesh"])) + i["pos"]; t = t[(t.min(1) <= b).all(1) & (t.max(1) >= a).all(1)]
            if not len(t): continue
            e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; h = np.cross(d, e2); det = (e1 * h).sum(1); ok = det > 1e-12; f = 1 / np.where(ok, det, 1); q = o[:, None] - t[None, :, 0]; u = f * (q * h).sum(2); w = np.cross(q, e1); v = f * (w @ d); x = f * (w * e2).sum(2)
            x = np.where(ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (x >= 0) & (x <= L), x, 9e9).min(1); near = x < best; best[near] = x[near]; who[near] = i["mesh"]
        return best, who

def standing(s, eye):
    """Does every loose thing stand where it would stay? Its underside is compared with the real surfaces below it: what carries it has to lie on all sides of its middle."""
    out = []; n = 0; feet = {}; NOT = ("strip_curtain", "gun_wall", "breaker_panel", "price_board", "arch_ivy", "arch_grass", "arch_shelf_deck", "arch_sign_cable", "arch_dec", "arch_flag_", "arch_hang_", "arch_tape", "arch_wires", "arch_litter", "arch_casings")
    for k, (i, lo, hi, R, _, _) in enumerate(eye.I):
        m = i["mesh"]
        if i["hang"] or (m.startswith("arch_") and i.get("tag") not in ("dressing", "tipped")) or hi[1] - lo[1] < .03 or m.startswith(NOT): continue
        W, X = (R, np.eye(3)) if i["tipped"] else (np.eye(3), R); key = (m, *np.round(W, 3).ravel())
        if key not in feet:
            t = eye.tri(m) @ W.T; a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); p = np.unique(t.reshape(-1, 3).round(4), axis=0); p = p[p[:, 1] < p[:, 1].min() + .06]; q0, q1 = p.min(0), p.max(0); cell = ((p - q0) / np.maximum(q1 - q0, 1e-6) * 11.99).astype(int); o = np.argsort(p[:, 1], kind="stable"); _, first = np.unique(cell[o, 0] * 100 + cell[o, 2], return_index=True)
            low = p[p[:, 1] < q0[1] + .015]; edge = [low[np.abs(low[:, [0, 2]] - c).sum(1).argmin()] for c in build.hull(low[:, [0, 2]])]
            u = t[t[:, :, 1].min(1) < q0[1] + .06]; g = np.stack(np.meshgrid(np.linspace(q0[0], q1[0], 14)[1:-1], np.linspace(q0[2], q1[2], 14)[1:-1]), -1).reshape(-1, 1, 2); A, B, C = u[None, :, 0], u[None, :, 1], u[None, :, 2]; det = (B[..., 0] - A[..., 0]) * (C[..., 2] - A[..., 2]) - (C[..., 0] - A[..., 0]) * (B[..., 2] - A[..., 2]); ok = np.abs(det) > 1e-10; det = np.where(ok, det, 1)
            v = ((g[..., 0] - A[..., 0]) * (C[..., 2] - A[..., 2]) - (C[..., 0] - A[..., 0]) * (g[..., 1] - A[..., 2])) / det; w = ((B[..., 0] - A[..., 0]) * (g[..., 1] - A[..., 2]) - (g[..., 0] - A[..., 0]) * (B[..., 2] - A[..., 2])) / det; y = np.where(ok & (v >= 0) & (w >= 0) & (v + w <= 1), A[..., 1] + v * (B[..., 1] - A[..., 1]) + w * (C[..., 1] - A[..., 1]), 9e9).min(1); on = y < q0[1] + .06
            feet[key] = np.concatenate([p[o][first], edge, np.column_stack([g[on, 0, 0], y[on], g[on, 0, 1]])]), (t.mean(1) * a[:, None]).sum(0) / a.sum()          # the lowest corner in each of 12 x 12 fields, the outline, and 144 points of the underside
        f, c = feet[key]; f, c = f @ X.T + i["pos"], X @ c + i["pos"]; n += 1; at = f"{m} at {np.round(i['pos'], 2).tolist()}"; x = eye.look(f + (0, .05, 0), np.array([0, -1.0, 0]), .075, k)[0]; q = f[x < 9e8][:, [0, 2]]; mid = c[[0, 2]]
        if len(q) == 0: out.append(f"{at} has nothing under it"); continue
        h = np.array(build.hull(q))
        if len(h) < 3: over = float(np.linalg.norm(q - mid, axis=1).min())
        else: e = np.roll(h, -1, 0) - h; nr = np.stack([e[:, 1], -e[:, 0]], 1); over = float((((mid - h) * nr).sum(1) / np.maximum(np.linalg.norm(nr, axis=1), 1e-9)).max())
        if over > .02: out.append(f"{at} would tip over: its middle hangs {100 * over:.0f} cm beyond what carries it")
    return n, out

def wall_things(s, eye):
    """Signs, boards, lamps, hoses and stains on walls, looked at from the front through 20 points, with the real surfaces that the game draws. Is the wall right behind them, do they stick in it, does something stand before them?"""
    ON = ("arch_plate_", "arch_low_door", "arch_board_", "arch_band_", "arch_bay_1", "arch_bay_2", "arch_bay_3", "arch_louver", "arch_cooler", "arch_meter", "arch_neon", "arch_hose", "arch_notice", "arch_clock", "arch_auto_care", "arch_sign_front", "arch_poster_case", "arch_switchbox", "arch_wall_lamp", "arch_decw_", "lamp_emergency", "exit_sign", "fire_ext", "price_board")
    MATE = ("arch_exit_face", "arch_case_", "arch_lamp_pipe", "arch_decw_"); out = []; n = 0; look = lambda o, d, L, me: eye.look(o, d, L, me, MATE)          # parts of the same thing, and stains, which hide nothing
    for k, (i, lo, hi, R, _, _) in enumerate(eye.I):
        m = i["mesh"]
        if not m.startswith(ON) or abs(R[1, 1]) < .9 * np.linalg.norm(R[:, 1]): continue
        n += 1; back = -1 if m.startswith("arch_") else 1; d = R[:, 2] * back; deep = (hi[2] - lo[2]) * np.linalg.norm(d); d = d / np.linalg.norm(d); front = hi[2] if back < 0 else lo[2]
        o = np.array([R @ np.array([lo[0] + (hi[0] - lo[0]) * a, lo[1] + (hi[1] - lo[1]) * b, front]) + i["pos"] for a in (.06, .28, .5, .72, .94) for b in (.08, .36, .64, .92)]) - d * 1.2; x, who = look(o, d, 1.9 + deep, k); gap = x - 1.2 - deep          # 0 = the wall touches its back
        void = gap > .06; hid = gap < -deep - .03; sunk = ~hid & (gap < -.045); at = f"{m} at {np.round(i['pos'], 2).tolist()}"; by = ", ".join(sorted(set(who[hid])))
        foot = np.array([R @ np.array([lo[0] + (hi[0] - lo[0]) * a, lo[1], (lo[2] + hi[2]) / 2]) + i["pos"] + (0, .02, 0) for a in (.2, .5, .8)]) if void.mean() > .3 else None
        if foot is not None and look(foot, np.array([0, -1.0, 0]), .05, k)[0].max() > .04: out.append(f"{at} has no wall behind {100 * void.mean():.0f}% of it and does not stand on anything")
        if hid.mean() > (.4 if m.startswith(("arch_decw_", "arch_poster_case")) else .2): out.append(f"{at} is {100 * hid.mean():.0f}% hidden by {by}")
        if sunk.mean() > .3: out.append(f"{at} sticks {100 * -gap[sunk].min():.0f} cm deep in {', '.join(sorted(set(who[sunk])))}")
    return n, out

class Upper:
    """The second level as people feel it: for every cell what carries them up there, what stops them on it and how much room is above their feet."""
    def __init__(s, m, g):
        s.top = np.zeros(g.block.shape, np.float32); C = [(c, corners(c["c"], c["h"], c["yaw"]), float(c["c"][1] - c["h"][1]), float(c["c"][1] + c["h"][1])) for c in m["col"] if int(c["flags"]) & MOVE]; wide = lambda c: corners(c["c"], np.maximum(c["h"], CELL * .75), c["yaw"])          # a railing is thinner than a cell
        for c, q, lo, hi in C:
            if 2.6 <= hi <= U.HALL + STEP: g.fill(s.top, q, hi)
        s.floor = s.top > 0; s.block = ~s.floor; s.room = np.full(s.top.shape, 9, np.float32)
        for c, q, lo, hi in C:
            if hi < 2.9 or lo > 5.8: continue
            q = wide(c); i0, j0 = g.ij(*q.min(0) - .2); i1, j1 = g.ij(*q.max(0) + .2); w = (slice(i0, i1 + 1), slice(j0, j1 + 1))
            if not s.floor[w].any(): continue
            t = np.zeros(s.top.shape, bool); g.fill(t, q); t = t[w] & s.floor[w]; h = s.top[w]; s.block[w] |= t & (hi > h + STEP) & (lo < h + TALL); over = t & (lo >= h + TALL); s.room[w] = np.where(over, np.minimum(s.room[w], lo - h), s.room[w])
        s.clear = ndi.distance_transform_edt(~s.block) * CELL; s.walk = s.clear >= .45; lab, _ = ndi.label(s.walk); s.main = lab == lab[g.ij(0, 10.6)]; lab, _ = ndi.label(s.clear >= .55); s.wide = lab == lab[g.ij(0, 10.6)]          # .55: the lanes are 1.2 m wide, the cells .1 m
    def near(s, g, img, x, z, r): i, j = g.ij(x, z); k = int(round(r / CELL)); return img[max(0, i - k):i + k + 1, max(0, j - k):j + k + 1].any()

def in_the_way(eye, g, top, walk, names):
    """What people see in their way but do not feel: things without a box in the places where an eye can be (.3 m from every wall and box), between .45 and 1.98 m above the floor. That is also the headroom: whatever hangs lower is in it."""
    out = []; K = 4; deep = ndi.distance_transform_edt(~walk) * CELL < .15          # walk keeps .45 m
    for k, (i, lo, hi, R, a, b) in enumerate(eye.I):
        if not names(i): continue
        i0, j0 = g.ij(a[0], a[2]); i1, j1 = g.ij(b[0], b[2]); w = deep[i0:i1 + 1, j0:j1 + 1]
        if not w.any(): continue
        y = float(np.median(top[i0:i1 + 1, j0:j1 + 1][w])) if top is not None else 0.0
        if b[1] < y + .45 or a[1] > y + 1.98: continue
        t = np.einsum("ij,tkj->tki", R, eye.tri(i["mesh"])) + i["pos"]; t = t[(t[..., 1].max(1) > y + .45) & (t[..., 1].min(1) < y + 1.98)]
        if not len(t): continue
        im = np.zeros((w.shape[0] * K, w.shape[1] * K), np.uint8); px = lambda p: np.round((p - (g.x0 + j0 * CELL, g.z0 + i0 * CELL)) / CELL * K).astype(np.int32); flat = np.ptp(t[..., 1], axis=1) < .1
        for f in t[flat & (t[..., 1].min(1) > y + .45) & (t[..., 1].max(1) < y + 1.98)]: cv2.fillConvexPoly(im, px(f[:, [0, 2]]), 255)
        for h in np.arange(y + .5, y + 1.98, .1):
            v = t[~flat]; v = v[(v[..., 1].min(1) < h) & (v[..., 1].max(1) > h)]
            if not len(v): continue
            S = []
            for p, q in ((0, 1), (1, 2), (2, 0)): d = v[:, q, 1] - v[:, p, 1]; f = (h - v[:, p, 1]) / np.where(np.abs(d) < 1e-9, 1e-9, d); S.append(np.where(((f >= 0) & (f <= 1))[:, None], v[:, p] + (v[:, q] - v[:, p]) * f[:, None], np.nan))
            S = np.stack(S, 1)[..., [0, 2]]; o = np.argsort(np.isnan(S[..., 0]), axis=1, kind="stable"); S = np.take_along_axis(S, o[..., None], 1)[:, :2]; S = S[~np.isnan(S).any((1, 2))]; cv2.polylines(im, list(px(S)), False, 255)
        n = ((im > 0) & np.kron(w, np.ones((K, K), bool))).sum()
        if n > 9: c = np.argwhere((im > 0) & np.kron(w, np.ones((K, K), bool))).mean(0) / K; out.append((n, f"{i['mesh']} at {np.round(i['pos'], 2).tolist()} is in the way around x {g.x0 + (j0 + c[1]) * CELL:.1f}, z {g.z0 + (i0 + c[0]) * CELL:.1f} ({n / K / K * CELL * CELL * 1e4:.0f} cm2 between .45 and 1.98 m above the floor)"))
    return [q for _, q in sorted(out, reverse=True)]

def attached(eye):
    """Does everything on the second level touch something: a floor or a shelf below it, a wall behind it, steel above it?"""
    out = []; n = 0
    for k, (i, lo, hi, R, a, b) in enumerate(eye.I):
        if not (i.get("tag") == "upper" or i["mesh"].startswith(("arch_walk", "arch_up_", "arch_rail_up"))) or a[1] < 2.0 or i["pos"][0] == i["pos"][2] == 0: continue          # those with their origin in the middle of the map are sheets of paint and strings
        n += 1; ok = False
        for ax, sg in ((1, -1), (2, -1), (1, 1), (2, 1), (0, -1), (0, 1)):
            u, v = [q for q in range(3) if q != ax]; a_, b_ = (np.linspace(lo[q] + .004, hi[q] - .004, min(max(3, int((hi[q] - lo[q]) / .04)), 60)) for q in (u, v)); a_, b_ = (q.ravel() for q in np.meshgrid(a_, b_)); o = np.zeros((len(a_), 3)); o[:, u] = a_; o[:, v] = b_; o[:, ax] = hi[ax] if sg > 0 else lo[ax]; d = R[:, ax] * sg; d = d / np.linalg.norm(d)
            if (eye.look(o @ R.T + i["pos"] - d * .05, d, .11, k)[0] < 9e8).any(): ok = True; break
        if not ok: out.append(f"{i['mesh']} at {np.round(i['pos'], 2).tolist()} touches nothing")
    return n, out

def closed_in(m, eye):
    """Lamps inside of something: how much of the room a lamp shines into is shut within .35 m? Looked at from outside toward the lamp, a closed box has no faces inside."""
    out = []; D = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], float); D /= np.linalg.norm(D, axis=1, keepdims=True); n = 0; glass = [i["pos"] for i, *_ in eye.I if i["mesh"] == "arch_lantern"]          # a flame behind glass
    for l in m["light"]:
        p = np.array(l["pos"], float)
        if outdoors(p[0], p[2]) or not 1.9 < p[1] < 6.2 or int(l["group"]) == 15 or any(np.linalg.norm(p - q) < .4 for q in glass): continue
        d = np.array(l["dir"], float); U_ = D[D @ d > .3] if np.linalg.norm(d) > .5 and int(l["type"]) != 0 else D; n += 1; shut = np.mean([eye.look((p + q * .35)[None], -q, .33, -1)[0][0] < 9e8 for q in U_])
        if shut > .6: out.append(f"lamp (type {int(l['type'])}, group {int(l['group'])}) at {np.round(p, 2).tolist()}: {100 * shut:.0f}% of what it shines at is shut within .35 m")
    return n, out

# areas that must have at least two ways out: name -> x0, x1, z0, z1
ROOMS = {"Electronics": (-48, -22, -32, -13), "Home & Living": (-17.5, 17.5, -32, -12.7), "Garden & Outdoor": (21, 48, -32, -12), "Garden yard": (48.3, 57.3, -30, -12), "Toys": (-48, -22, -9, 7), "Auto Center": (-64, -48.2, -10, 12.1), "Plaza": (-15, 15, -10, 13), "Apparel": (22, 48, -9, 10), "Grocery": (-48, -17.5, 11, 32),
         "Checkout": (-14, 14, 14.5, 23), "Vestibule": (-9, 9, 27.7, 32), "Pharmacy": (22, 48, 13, 32), "Pharmacy stock room": (32, 48, 21.9, 32), "Loading Dock": (-20, 22, -46, -32.3), "West staff corridor": (-46, -20.3, -35.9, -32.3), "East staff corridor": (22.3, 28, -35.9, -32.3), "Roof corridor": (-52, -48.3, 12.3, 30),
         "Front walk": (-14, 14, 32.4, 41.8), "Lot, middle": (-13, 13, 44, 72), "Lot, west": (-62, -22, 44, 72), "Lot, east": (22, 58, 44, 72), "Driveway": (-64, -52.5, 12.4, 32), "Side alley": (48.4, 59.8, -11.6, 32), "Rubbish yard": (53.7, 59.8, 12.2, 22.3), "Garden road": (57.6, 66.2, -25.8, -12.2), "West back yard": (-56, -29, -43, -36.2), "East back yard": (14.4, 38, -54, -46.5)}
in_play, outdoors, ground_y = layout.in_play, layout.outdoors, layout.ground_y
ENTRY = [(x - 3.4, x + 3.4, z - 3.4, z + 3.4) for g in outside.SPAWNS.values() for x, z in g[4]] + [(-15.2, -6.8, -59, -45.6)]          # places the enemies come from: closets on purpose
def in_entry(x, z): return any(a <= x <= b and c <= z <= d for a, b, c, d in ENTRY)

def main():
    t0 = time.time(); s = build.full(False); path = os.path.join(MAP_DIR, "store.bfmap"); m = read_map(path); g = Grid(m)
    print(f"store.bfmap: {len(m['inst'])} instances, {len(m['col'])} colliders, {len(m['light'])} lights, {len(m['mark'])} markers, {len(m['names'])} different meshes")
    if (len(s.instances), len(s.colliders), len(s.markers)) != (len(m["inst"]), len(m["col"]), len(m["mark"])): fail("the file is older than the layout: run build.py first")
    # ---------------------------------------------------------------- 1. connectivity
    print("1. walking (radius 0.45 m)")
    inside = g.floor & g.walk; lost = inside & ~g.main; lab, n = ndi.label(lost); area = ndi.sum(lost, lab, range(1, n + 1)) * CELL * CELL if n else []
    reach = g.main.sum() * CELL * CELL; bad = 0
    for k in range(n):
        i, j = np.argwhere(lab == k + 1)[0]; x, z = g.xz(i, j)
        if area[k] > .3 and in_play(x, z): fail(f"unreachable floor of {area[k]:.1f} m2 around x {x:.1f}, z {z:.1f}"); bad += 1
    X, Z = np.meshgrid(g.x0 + (np.arange(g.nx) + .5) * CELL, g.z0 + (np.arange(g.nz) + .5) * CELL); play = np.zeros_like(g.main); out = np.zeros_like(g.main)
    for r in layout.INSIDE + layout.YARDS: play |= (X > r[0] - .7) & (X < r[1] + .7) & (Z > r[2] - .7) & (Z < r[3] + .7)
    for r in layout.YARDS: out |= (X > r[0]) & (X < r[1]) & (Z > r[2]) & (Z < r[3])
    print(f"   reachable floor {reach:.0f} m2, {(g.main & out).sum() * CELL * CELL:.0f} m2 of it outside; unreachable pockets {bad}"); esc = np.argwhere(g.main & ~play)
    if len(esc): fail("people can leave the map at x %.1f, z %.1f" % g.xz(*esc[0]))
    up = Upper(m, g)
    # ---------------------------------------------------------------- 2. markers
    print("2. markers"); kinds = {}
    for q in m["mark"]: kinds.setdefault(q["kind"].decode(), []).append(q)
    print("   " + ", ".join(f"{k} {len(v)}" for k, v in sorted(kinds.items())))
    for k, need in dict(player_spawn=4, enemy_spawn=36, rope_spawn=14, dog_spawn=8, drone_spawn=5, breaker=4, gun_laptop=1, tech_laptop=1, buy_station=1, armor_counter=1, atm=1, tuneup_bench=1, claw_machine=1, vending=2, med_spawn=3, drink_spawn=6, cart_spawn=10, cover=100, sniper_nest=6, camera=20, zone=20, door=16).items():
        if len(kinds.get(k, [])) < need: fail(f"only {len(kinds.get(k, []))} {k} markers, need {need}")
    for k in ("player_spawn", "enemy_spawn", "rope_spawn", "dog_spawn", "cart_spawn", "sniper_nest", "patrol", "cover", "drink_spawn"):
        for q in kinds.get(k, []):
            x, y, z = q["pos"]; i, j = g.ij(x, z); r = 4 if k in ("cover",) else 1; w = (up.main if y > 2 else g.main)[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1]
            if not w.any(): fail(f"{k} {q['name'].decode()} at {x:.1f}, {z:.1f} cannot be stood on or reached")
    for k in ("breaker", "gun_laptop", "tech_laptop", "buy_station", "armor_counter", "atm", "tuneup_bench", "claw_machine", "vending", "med_spawn"):
        for q in kinds.get(k, []):
            x, y, z = q["pos"]; ys = [q["yaw"]] if k != "med_spawn" else [a * math.pi / 4 for a in range(8)]
            if not any((up.main if y > 3.4 else g.main)[g.ij(x - math.sin(a) * d, z - math.cos(a) * d)] for a in ys for d in (.7, .9, 1.1, 1.3, 1.5)): fail(f"{k} {q['name'].decode()} at {x:.1f}, {z:.1f} has no reachable spot in front of it")
    if len(kinds.get("door", [])) > 16: fail("more than 16 doors, the game only takes 16")
    for q in kinds.get("door", []):
        x, _, z = q["pos"]; nm = q["name"].decode(); a = float(q["yaw"]); f = (-math.sin(a), -math.cos(a)); u = (math.cos(a), -math.sin(a)); w, h, kind = float(q["a"]), float(q["b"]), int(q["c"]); solid = 0
        for v in np.arange(-w / 2 + .06, w / 2 - .05, .1):
            for y in np.arange(.1, h - .05, .2): p = np.array([x + u[0] * v, y, z + u[1] * v]); solid += any(int(c["flags"]) & MOVE and (np.abs(rot_yaw(c["yaw"]).T @ (p - c["c"])) < c["h"] - 1e-4).all() for c in m["col"] if abs(c["c"][0] - x) + abs(c["c"][2] - z) < c["h"][0] + c["h"][2] + 3)
        if solid: fail(f"door {nm}: something solid stands in the opening")
        inner = nm.startswith("inner"); o, i_ = (x + f[0] * 1.2, z + f[1] * 1.2), (x - f[0] * 1.2, z - f[1] * 1.2)
        if h > 1.9 and not (g.main[g.ij(*o)] and g.main[g.ij(*i_)]): fail(f"door {nm} cannot be reached from both sides")
        if not inner and not (outdoors(*o) and not outdoors(*i_)): fail(f"door {nm} does not look out of the building")
    # ---------------------------------------------------------------- 3. exits and dead ends
    print("3. ways out of every area (separate openings a 0.45 m body can use)")
    for name, (x0, x1, z0, z1) in ROOMS.items():
        i0, j0 = g.ij(x0, z0); i1, j1 = g.ij(x1, z1); ring = np.concatenate([g.main[i0, j0:j1], g.main[i0:i1, j1], g.main[i1, j0:j1][::-1], g.main[i0:i1, j0][::-1]]); runs = np.sum(ring & ~np.roll(ring, 1)); cl = np.concatenate([g.clear[i0, j0:j1], g.clear[i0:i1, j1], g.clear[i1, j0:j1][::-1], g.clear[i0:i1, j0][::-1]]); wide = np.sum((cl >= 1.2) & ~np.roll(cl >= 1.2, 1))
        if ring.mean() > .5: runs = max(runs, 4)            # mostly open border
        print(f"   {name:22s} {runs} ways out, {wide} of them 2.4 m wide or more"); (runs < 2) and fail(f"{name} has only {runs} way out")
    from skimage.morphology import skeletonize
    sk = skeletonize(ndi.binary_opening(g.main, iterations=2)); K = np.ones((3, 3), int); deg = ndi.convolve(sk.astype(int), K, mode="constant") - 1; ends = np.argwhere(sk & (deg == 1)); dead = []
    for i, j in ends:                                       # follow each loose end of the walking skeleton to the next junction
        p, q, L = (i, j), None, 0.0; seen = {p}; room = 0.0
        while True:
            nb = [(p[0] + a, p[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and sk[p[0] + a, p[1] + b] and (p[0] + a, p[1] + b) not in seen]
            if not nb or (deg[p] > 2 and L > .3): break
            q = min(nb, key=lambda c: abs(c[0] - p[0]) + abs(c[1] - p[1])); L += math.hypot(q[0] - p[0], q[1] - p[1]) * CELL; p = q; seen.add(p); room = max(room, g.clear[p])
        depth = L - g.clear[p]                              # how far the pocket reaches past the open floor it hangs on
        x, z = g.xz(i, j)
        if depth > (3.0 if room < 2.4 else 9.0) and not in_entry(x, z): dead.append((depth, x, z))
    for d, x, z in sorted(dead, reverse=True): (fail if d > 5 else warn)(f"dead end {d:.1f} m deep at x {x:.1f}, z {z:.1f}")
    wide = g.clear >= 1.2; lw, _ = ndi.label(wide); start = lw[g.ij(0, 6.2)]; miss = []
    for name, (x0, x1, z0, z1) in ROOMS.items():
        i0, j0 = g.ij(x0, z0); i1, j1 = g.ij(x1, z1)
        if not (lw[i0:i1, j0:j1] == start).any() or not start: miss.append(name)
    print(f"   areas reached from the plaza through lanes at least 2.4 m wide everywhere: {len(ROOMS) - len(miss)} of {len(ROOMS)}" + (f" (narrower doors on the way to: {', '.join(miss)})" if miss else ""))
    # ---------------------------------------------------------------- 4. overlaps and floating things
    print("4. overlaps and floating props"); O = []
    for k, i in enumerate(s.instances):
        h = mesh_head(i["mesh"]); lo, hi = (h["lo"], h["hi"]) if h else ((lambda z: (np.array([-z[0] / 2, 0, -z[1] / 2]), np.array([z[0] / 2, z[2], z[1] / 2])))(P[i["mesh"]]["size"]) if i["mesh"] in P else (np.zeros(3), np.zeros(3)))
        q = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])]) @ i["rot"].T + i["pos"]; real = q if not i["tipped"] or mesh_head(i["mesh"]) is None else bfio.mesh_data(i["mesh"], 0)["pos"] @ i["rot"].T + i["pos"]; O.append((real[:, 1].min(), real[:, 1].max(), q, lo, hi))          # tipped things: the corners of their box reach under the floor, their real points do not
    cols = [(c, corners(c["c"], c["h"], c["yaw"])) for c in s.colliders if c["flags"] != MOVE and c["tag"] not in ("floor",) and not c["tag"].startswith("skylight")]; nov = 0
    for a in range(len(cols)):
        ca, qa = cols[a]; ra = np.hypot(ca["h"][0], ca["h"][2])
        for b in range(a + 1, len(cols)):
            cb, qb = cols[b]
            if (ca["inst"] == cb["inst"] and ca["inst"] >= 0) or abs(ca["c"][0] - cb["c"][0]) + abs(ca["c"][2] - cb["c"][2]) > (ra + np.hypot(cb["h"][0], cb["h"][2])) * 1.5: continue
            v = min(ca["c"][1] + ca["h"][1], cb["c"][1] + cb["h"][1]) - max(ca["c"][1] - ca["h"][1], cb["c"][1] - cb["h"][1])
            if v < .03: continue
            if ca["tag"] == cb["tag"] == "office": continue          # posts and sills of one wall
            if {ca["tag"].split(":")[0], cb["tag"].split(":")[0]} <= {"wall", "roof", "pocket", "trailer", "glazing", "fence", "column", "column_guard", "canopy_post"}: continue
            if any(c["inst"] >= 0 and (s.instances[c["inst"]]["hang"] or s.instances[c["inst"]]["tag"] == "pile") for c in (ca, cb)): continue
            d = sat_depth(qa, qb)
            if d > .04: fail(f"{ca['tag']} at {ca['c'][0]:.1f}, {ca['c'][2]:.1f} runs {d:.2f} m into {cb['tag']} at {cb['c'][0]:.1f}, {cb['c'][2]:.1f}"); nov += 1
    tops = [(c["c"][1] + c["h"][1], corners(c["c"], c["h"], c["yaw"])) for c in s.colliders]; nfl = 0; LOOSE = {}; outside_props = {i["mesh"] for i in s.instances if not i["mesh"].startswith("arch_") and mesh_head(i["mesh"]) is not None and not -.12 < float(mesh_head(i["mesh"])["lo"][1]) < .03}
    for i, (lo_y, hi_y, q, _, _) in zip(s.instances, O):
        if i["hang"] or i["mesh"].startswith("arch_"): continue
        gy = ground_y(i["pos"][0], i["pos"][2])
        if i["on"]:
            c = q[:, [0, 2]].mean(0); ok = any(abs(t - lo_y) < .05 and _inside(c, k) for t, k in tops) or i["mesh"] == "trailer_box" or any(o[2] is not q and abs(o[1] - lo_y) < .05 and (o[2][:, [0, 2]].min(0) < c).all() and (o[2][:, [0, 2]].max(0) > c).all() for o in O)          # on a box or on another prop
            ok = ok or i["mesh"] == "pit_grate" and abs(hi_y) < .02                                               # lies in the frame of the oil pit, flush with the floor
            ok = ok or (i["tag"] == "dressing" and -.06 < lo_y < .1)                                      # tipped things lie on the floor
            if not ok: fail(f"{i['mesh']} at {i['pos'].round(2).tolist()} rests on nothing"); nfl += 1
        elif not -.12 < lo_y - gy < .03: LOOSE.setdefault(i["mesh"], []).append(lo_y - gy); nfl += 1
    for n_, v in sorted(LOOSE.items()): (warn if n_ in outside_props else fail)(f"{len(v)} x {n_}: lowest point {v[0]:+.2f} m from the ground (the mesh itself starts there)")
    print(f"   {nov} overlaps, {nfl} floating or sunk")
    print(f"   {s.room[0]} cartons and heaps that lay in a shelf, a pallet or each other were moved to the nearest free place, {s.room[1]} found none"); s.room[1] and fail(f"{s.room[1]} loose things stand inside of something")
    eye = Eye(s); n_, q = standing(s, eye); print(f"   {n_} loose things: does what lies under them carry their middle? {len(q)} would tip over or hang in the air"); [fail(e) for e in q]
    n_, q = wall_things(s, eye); print(f"   {n_} signs, boards, lamps and stains on walls looked at from the front, {len(q)} of them hang wrong"); [fail(e) for e in q]
    # ---------------------------------------------------------------- 5. fairness of the spawns
    print("5. spawns"); see = Rays(m, SIGHT); allc = Rays(m, BULLETS | MOVE | SIGHT); E = [(float(q["pos"][0]), float(q["pos"][2]), q["name"].decode(), int(q["b"]), float(q["pos"][1]), int(q["a"])) for q in kinds.get("enemy_spawn", [])]; ps = np.mean([q["pos"][[0, 2]] for q in kinds["player_spawn"]], 0); d0 = sorted(math.dist(ps, e[:2]) for e in E); print(f"   distance from the player start to the spots: nearest {d0[0]:.1f} m, middle {d0[len(d0) // 2]:.1f} m, farthest {d0[-1]:.1f} m")
    if d0[0] < 20: fail("an enemy entry is closer than 20 m to the player start")
    Zs = [q for q in kinds["zone"] if q["name"] != b"Parking Lot"]; groups = {}
    for q in kinds["enemy_spawn"] + kinds["dog_spawn"]:
        x, y, z = map(float, q["pos"]); nm = q["name"].decode(); groups.setdefault(nm, []).append(q); room = any(abs(x - k["pos"][0]) <= k["a"] and abs(z - k["pos"][2]) <= k["b"] for k in Zs)
        if room and allc.blocked((x, y + 1, z), (x, y + 16, z)): fail(f"{nm}: a spawn at {x:.1f}, {z:.1f} lies in a room")
        if not outdoors(x, z) and not -59 < z < -46.3: fail(f"{nm}: a spawn at {x:.1f}, {z:.1f} is neither under the open sky nor in a trailer")
    D_ = [(q["name"].decode(), float(q["pos"][0] - math.sin(q["yaw"]) * .8), float(q["pos"][2] - math.cos(q["yaw"]) * .8)) for q in kinds["door"] if not q["name"].startswith(b"inner")]; seen = {}
    for e in E:
        for nm, x, z in D_:
            if not all(see.blocked((x, 1.62, z), (e[0], e[4] + h, e[1])) for h in (.9, 1.6)): seen.setdefault((e[2], nm), []).append(e[:2])
    for (e, d), v in sorted(seen.items()): fail(f"{len(v)} spots of {e} can be seen from the door {d}: {[tuple(round(c, 1) for c in p) for p in v]}")
    for nm, v in groups.items():
        sides_ = {(int(q["a"]), int(q["b"])) for q in v}; n_ = sum(q["kind"] == b"enemy_spawn" for q in v)
        if len(sides_) != 1 or not 3 <= n_ <= 4: fail(f"{nm}: {n_} spots, wave and side {sides_}")
    sd = {}; [sd.setdefault("front east back west".split()[int(v[0]["b"])], []).append(f"{nm} (wave {int(v[0]['a'])})") for nm, v in groups.items()]; print("   " + "; ".join(f"{k}: {', '.join(v)}" for k, v in sd.items()))
    rng = np.random.default_rng(3); cells = np.argwhere(g.main & (g.clear > .5)); pts = [g.xz(*c) for c in cells[rng.choice(len(cells), 500, replace=False)]]; pts = [p for p in pts if not in_entry(*p)]
    def allowed(ps_, wave=99): return [e for e in E if e[5] <= wave and all(math.dist(p, e[:2]) >= 20 and not g.sees(p, e[:2], g.sight) for p in ps_)]
    for where, sel in (("inside", [p for p in pts if not outdoors(*p)]), ("outside", [p for p in pts if outdoors(*p)])):
        al = [allowed([p]) for p in sel]; grp = [len({e[2] for e in v}) for v in al]; sid = [len({e[3] for e in v}) for v in al]; w1 = [len({e[2] for e in allowed([p], 1)}) for p in sel]
        print(f"   {where}, {len(sel)} random places: allowed groups min {min(grp)}, middle {int(np.median(grp))}; different sides min {min(sid)}, middle {int(np.median(sid))}; in wave 1 min {min(w1)}, middle {int(np.median(w1))} of the 4 lot groups")
        if min(grp) < 4: fail(f"{where}: somewhere fewer than 4 groups are allowed")
        if min(w1) < 1: fail(f"{where}: somewhere no group is allowed in wave 1: {[tuple(round(c, 1) for c in p) for p, k in zip(sel, w1) if k < 1][:4]}")
    two = [len({e[2] for e in allowed((pts[k], pts[-k - 1], pts[(k * 7) % len(pts)], pts[(k * 13 + 5) % len(pts)]))}) for k in range(len(pts) // 2)]; print(f"   with four players spread at random: allowed groups min {min(two)}, middle {int(np.median(two))}")
    # ---------------------------------------------------------------- 6. cover and light
    print("6. cover and light"); cov = np.zeros_like(g.main)
    for c in s.colliders:
        if c["flags"] & BULLETS and c["flags"] & MOVE and c["c"][1] + c["h"][1] - ground_y(c["c"][0], c["c"][2]) > .7 and c["c"][1] - c["h"][1] < .5 and max(c["h"][0], c["h"][2]) > .25: g.fill(cov, corners(c["c"], c["h"], c["yaw"]))
    dc = ndi.distance_transform_edt(~cov) * CELL; lot = g.main & (Z > 43) & (X > -63) & (X < 59); print(f"   way to the next cover in the lot: middle {np.median(dc[lot]):.1f} m, 95% under {np.percentile(dc[lot], 95):.1f} m, longest {dc[lot].max():.1f} m; all reachable floor: longest {dc[g.main].max():.1f} m")
    if dc[lot].max() > 7: fail("the next cover in the lot is %.1f m away at x %.1f, z %.1f" % (dc[lot].max(), *g.xz(*np.argwhere(lot & (dc == dc[lot].max()))[0])))
    hold = []
    for q in kinds["cover"]:
        x, _, z = map(float, q["pos"]); near = np.array([g.ray(x, z, a * math.tau / 24, g.block, 12) for a in range(24)])
        if (near > 4).mean() < .2: hold.append((x, z))
    print(f"   {len(kinds['cover'])} cover places, {len(hold)} of them closed in on more than 80% of all sides" + (f": {[tuple(round(c, 1) for c in p) for p in hold[:5]]}" if hold else ""))
    for x0, x1 in ((-20.4, -13.6), (-4, 4), (13.6, 20.4)):         # the three lanes: a 3 m wide body must get from the street edge to the walk without turning around
        lane = ndi.label((g.clear > 1.5) & (X > x0 - 2) & (X < x1 + 2) & (Z > 43.5) & (Z < 72))[0]; a_, b_ = set(lane[g.ij(0, 44.2)[0]].tolist()) - {0}, set(lane[g.ij(0, 71)[0]].tolist()) - {0}
        if not a_ & b_: fail(f"the lane around x {(x0 + x1) / 2:.0f} is not 3 m wide everywhere")
    glow = [l for l in s.lights if l["group"] in (0, 12, 13, 15)]; walls = Rays(dict(col=[dict(c=c["c"], h=c["h"], yaw=c["yaw"], flags=1) for c in s.colliders if c["tag"].startswith("wall:")]), 1); worst = (0, 0, 0)
    for p in pts:
        d = min([math.dist(p, l["pos"][[0, 2]]) for l in glow if math.dist(p, l["pos"][[0, 2]]) < 24 and not walls.blocked((p[0], 1.6, p[1]), (l["pos"][0], min(l["pos"][1], 2.2), l["pos"][2]))] or [99]); worst = max(worst, (d, *p))
    for l in s.lights:                                      # a lamp inside a wall or a roof shines into the room behind it
        for c in s.colliders:
            if not c["flags"] & 4 or c["tag"].split(":")[0] not in ("wall", "roof", "floor", "block", "partition", "column", "curtain"): continue
            d = np.asarray(l["pos"], float) - c["c"]; cs, sn = math.cos(c["yaw"]), math.sin(c["yaw"]); u, v = d[0] * cs - d[2] * sn, d[0] * sn + d[2] * cs
            if abs(u) < c["h"][0] and abs(v) < c["h"][2] and abs(d[1]) < c["h"][1]: fail(f"lamp at {np.round(l['pos'], 2).tolist()} is inside {c['tag']}")
    print(f"   farthest way to a skylight, emergency lamp, lot lamp or glowing machine: {worst[0]:.1f} m at x {worst[1]:.1f}, z {worst[2]:.1f}")
    if worst[0] > 14: fail("a place is farther than 14 m from every lamp that stays on")
    gp, tot_, col_, hid = glows_seen(s, m, g); no = np.flatnonzero(tot_ == 0); print(f"   blackout, {len(gp)} places inside: a red lamp, exit sign or breaker in sight from {100 * (col_ > 0).mean():.1f}%, some glow (also fridge, screen, machine) from {100 * (tot_ > 0).mean():.1f}%; red or green ones in sight: middle {int(np.median(col_))}")
    for n_, p_, k_ in hid: fail(f"{n_} at {p_} can be seen from only {k_} places")
    if (col_ == 0).any(): fail(f"no red or green glow in sight in a blackout from {[(round(float(p[0]), 1), round(float(p[2]), 1)) for p in gp[col_ == 0][:12]]}")
    if len(no): (fail if len(no) > .003 * len(gp) else warn)(f"{len(no)} places without any glow in a blackout: {[(round(float(gp[k][0]), 1), round(float(gp[k][2]), 1)) for k in no[:12]]}")
    for x, z, a in ground_holes(s)[:8]: fail(f"no ground under the sky around x {x:.0f}, z {z:.0f} ({a:.0f} m2)")
    q = buried_marks(s); print(f"   stains, paper and litter hidden under a floor or hanging in the air: {len(q)}")
    for m, p in q[:8]: fail(f"{m} at {p} lies under a floor or hangs in the air")
    # ---------------------------------------------------------------- 7. sight lines
    from lights import PROBES                               # a light probe close under a strong lamp shows as a square of light on the wall and in the haze
    near = []
    for q in m["light"]:
        if int(q["type"]) != 1 or q["intensity"] < 25 or q["pos"][1] > 13: continue                     # the moon hangs above all probes
        f = np.floor((q["pos"] - PROBES[0]) / PROBES[1]); P8 = np.array([(f + (a, b, c)) * PROBES[1] + PROBES[0] for a in (0, 1) for b in (0, 1) for c in (0, 1)]) - q["pos"]; r = np.linalg.norm(P8, axis=1); k = np.clip((P8 @ q["dir"] / r - q["cos_out"]) / (q["cos_in"] - q["cos_out"]), 0, 1); near.append((float((q["intensity"] * k * k * (3 - 2 * k) / np.maximum(r * r, .3)).max()), q["pos"].round(1).tolist()))
    near.sort(reverse=True); print(f"   strong lamps outside: brightest light probe beside one of them {near[0][0]:.0f} at {near[0][1]}"); near[0][0] > 120 and warn(f"{sum(a > 120 for a, _ in near)} strong lamps hang right over a light probe, they throw a square of light")
    print("7. sight lines at eye height, inside"); L = np.array([[g.ray(x, z, a * math.tau / 24, g.sight) for a in range(24)] for x, z in pts if z < 32 and -48 < x < 48 and z > -32]); far = L.max(1); print(f"   longest free view per place: middle {np.median(far):.0f} m, 90% under {np.percentile(far, 90):.0f} m, longest {far.max():.0f} m; average view {L.mean():.1f} m; directions over 35 m: {100 * (L > 35).mean():.1f}%")
    # ---------------------------------------------------------------- 8. budgets
    print("8. the second level"); a = up.main.sum() * CELL * CELL; free = up.main & (ndi.distance_transform_edt(~up.wide) * CELL <= .56); low = up.main & (up.room < 2.0); lab, k = ndi.label(up.main & ~free)
    print(f"   reachable floor {a:.0f} m2, {100 * free.sum() / up.main.sum():.0f}% of it in lanes at least 1.2 m wide; lowest ceiling a box makes there {up.room[up.main].min():.2f} m")
    if low.sum() * CELL * CELL > .05: i, j = np.argwhere(low)[0]; fail("headroom %.2f m at x %.1f, z %.1f" % (up.room[low].min(), *g.xz(i, j)))
    goals = [(f"{q['kind'].decode()} {q['name'].decode()}", float(q["pos"][0]), float(q["pos"][2])) for q in m["mark"] if q["kind"] in (b"patrol", b"drink_spawn", b"med_spawn", b"sniper_nest") and q["pos"][1] > 2] + [("stairs " + n, x + dx * .2, z + dz * .2) for n, (x, z, dx, dz, *_) in U.STAIRS.items()]
    goals += [("ladder " + n, x - math.sin(math.radians(a_)) * .9, z - math.cos(math.radians(a_)) * .9) for n, (x, z, a_, _) in U.LADDERS.items()] + [("deck " + n, (q[0] + q[1]) / 2, (q[2] + q[3]) / 2) for n, q in U.DECKS.items() if n != "office"]
    for n, x, z in goals:
        if not up.near(g, up.wide, x, z, 1.0): fail(f"{n} at {x:.1f}, {z:.1f} cannot be reached through lanes at least 1.2 m wide")
    print(f"   {len(goals)} places up there (patrols, drinks, first aid, marksmen, stairs, ladders, walkways) looked for in these lanes")
    mine = lambda i: i.get("tag") == "upper" or i["mesh"].startswith(("arch_walk", "arch_up_", "arch_rail_up")); W_ = in_the_way(eye, g, up.top, up.main, lambda i: not i["mesh"].startswith(("arch_ladder", "arch_stairs"))); print(f"   {len(W_)} things reach into the lanes up there without a box or hang lower than 2 m"); [fail(q) for q in W_]
    W_ = in_the_way(eye, g, None, g.main, mine); print(f"   {len(W_)} parts of the second level do that on the ground floor"); [fail(q) for q in W_]
    k, W_ = attached(eye); print(f"   {k} things of the second level: {len(W_)} of them touch nothing"); [fail(q) for q in W_]
    k, W_ = closed_in(m, eye); print(f"   {k} lamps indoors above 1.9 m: {len(W_)} of them are inside of something"); [fail(q) for q in W_]
    # ---------------------------------------------------------------- 9. budgets
    print("9. budgets"); T = {}; tex = 0; miss = []
    for i in s.instances:
        h = mesh_head(i["mesh"])
        if h is None: miss.append(i["mesh"]); continue
        T.setdefault(i["mesh"], [0, h["tris"][0]])[0] += 1; k = float(np.mean(i["scale"])) if "scale" in i else 1
        if i["flags"] & LIGHTMAPPED: tex += h["area"] * k * k * i["lm"] ** 2 / max(h["fill"], .05)
    tot = sum(a * b for a, b in T.values()); print(f"   triangles at full detail {tot / 1e6:.2f} M (limit 6.5 M), instances {len(s.instances)} (limit 6000), lightmap texels {tex / 1e6:.1f} M = {100 * tex / 4096 ** 2:.0f}% of a 4096 atlas")
    # what the card really draws: every mesh at the level its distance asks for, seen from the sample places
    P = np.array([i["pos"] for i in s.instances if i["mesh"] in T]); N = [i["mesh"] for i in s.instances if i["mesh"] in T]; H = {n: mesh_head(n) for n in T}; eye = np.array([(p[0], 1.6, p[1]) for p in pts]); D = np.linalg.norm(P[None] - eye[:, None], axis=2); draw = np.zeros(D.shape)
    for n in T:
        k = np.array([q == n for q in N]); d = D[:, k]; r = np.full(d.shape, float(H[n]["tris"][-1]))
        for lv in range(len(H[n]["tris"]) - 1, -1, -1): r = np.where(d < H[n]["lods"][lv][2], H[n]["tris"][lv], r)
        draw[:, k] = r
    around = draw.sum(1); second = sum(a * H[n]["tris"][1 if len(H[n]["tris"]) > 3 else 0] for n, (a, b) in T.items()); w = int(around.argmax()); print(f"   without the extra level for arm's length that some shelves have: {second / 1e6:.2f} M; drawn by distance from one place, all directions, walls ignored: middle {np.median(around) / 1e6:.2f} M, most {around.max() / 1e6:.2f} M at x {pts[w][0]:.0f}, z {pts[w][1]:.0f}")
    print("   heaviest: " + ", ".join(f"{n} {a}x{b}={a * b / 1000:.0f}k" for n, (a, b) in sorted(T.items(), key=lambda q: -q[1][0] * q[1][1])[:10]))
    if tot > 6.5e6: fail("over the triangle budget")          # 6 M before the second level: its gratings have real bars within 6 m
    if around.max() > 1.2e6: fail("too many triangles from one place")      # this is what costs time; the total only counts copies of the same meshes
    if len(s.instances) > 6000: fail("over the instance budget")
    if tex > 4096 ** 2 * .8: warn("the lightmap will not fit a 4096 atlas at the wanted density")
    if miss: warn(f"{len(set(miss))} meshes do not exist yet: {', '.join(sorted(set(miss)))}")
    print(f"{len(FAILS)} problems, {len(WARN)} notes, {time.time() - t0:.1f} s")
    if "--pictures" in sys.argv:
        from PIL import Image
        c = np.clip(g.clear / 3, 0, 1); im = np.stack([c * 90, c * 140, c * 200], -1); im[~g.main] = (22, 22, 26); im[g.block & g.floor] = (90, 86, 80); im[sk] = (255, 200, 60)
        for d, x, z in dead: i, j = g.ij(x, z); im[max(0, i - 4):i + 5, max(0, j - 4):j + 5] = (255, 40, 40)
        o = os.path.join(PREVIEW, "check_walkable.png"); os.makedirs(PREVIEW, exist_ok=True); Image.fromarray(im.astype(np.uint8)).save(o); print(o)
    return 1 if FAILS else 0
def _inside(p, q):
    r = [(q[(k + 1) % 4][0] - q[k][0]) * (p[1] - q[k][1]) - (q[(k + 1) % 4][1] - q[k][1]) * (p[0] - q[k][0]) for k in range(4)]; return all(v >= -1e-6 for v in r) or all(v <= 1e-6 for v in r)
def backs(folder, n=40, seed=11):
    """Looks all around from n places spread over the reachable floor and lists what is seen from behind, the worst first. A share of 1 means 1/10000 of the whole view; other roles' things are listed apart."""
    import json, subprocess
    g = Grid(read_map(os.path.join(MAP_DIR, "store.bfmap"))); ij = np.argwhere(g.main & (g.clear > .35)); np.random.default_rng(seed).shuffle(ij); P = []; gap = math.sqrt(g.main.sum() * CELL * CELL / n) * .7
    for i, j in ij:
        x, z = map(float, g.xz(i, j))
        if all(math.hypot(x - a, z - b) > gap for a, _, b in P): P.append((x, float(1.62 + ground_y(x, z)), z))
        if len(P) >= n: break
    a, b = os.path.join(folder, "places.json"), os.path.join(folder, "backs.json"); json.dump(P, open(a, "w")); subprocess.run(["nice", "blender", "-b", "--factory-startup", "-P", os.path.join(os.path.dirname(os.path.abspath(__file__)), "seethrough.py"), "--", a, b, "4"], check=True, stdout=subprocess.DEVNULL)
    return report(b)
def report(path):
    import json
    R = json.load(open(path)); tot, worst = {}, {}
    for q in R:
        for m, v in q["back"].items():
            tot[m] = tot.get(m, 0) + v[0]
            if v[0] > worst.get(m, [[0]])[0][0]: worst[m] = (v, [round(k, 1) for k in q["at"]])
    print(f"{len(R)} places")
    for title, mine in (("building and dressing", True), ("models of other roles", False)):
        print(title); [print(f"  {m:28s} all places {tot[m]:7.2f}, worst {worst[m][0][0]:6.2f} from {worst[m][1]} yaw {worst[m][0][1]:.0f} pitch {worst[m][0][2]:.0f}, {worst[m][0][3]:.1f} m away, {100 * worst[m][0][4]:.0f}% of it shows sky") for m in sorted((m for m in tot if m.startswith("arch_") == mine and tot[m] > .5), key=lambda m: -tot[m])[:25]]
    return 0
if __name__ == "__main__":
    if "--backs" in sys.argv: k = sys.argv.index("--backs"); sys.exit(backs(sys.argv[k + 1], *(int(v) for v in sys.argv[k + 2:k + 3])))
    sys.exit(main())

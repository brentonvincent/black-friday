"""What stands outside on the plan of outside.py: concrete and steel barriers, cones, hedges, container, chiller, transformer, picnic table, pallet stacks, roof ladder, block walls, chain-link fences, and the car without wheels on the lift.
Same conventions as arch.py. outside.py places the solid things itself (names in propdb.py); walls, fences and hedges are built and placed here from the Store's lists."""
import math
import numpy as np
from kit import *
from store import *
from bfio import mesh_data, mesh_head
from arch import vnoise, lin
from outside import LOT_Y, WEST, EAST, SOUTH
X_ = EXTERIOR

def lotsign(m, name, x, y, z, w=None, h=None, mat="lot", back=False):
    """Printed panel from the parking lot sheet (art/textures/lot_atlas.json), facing local +Z, centered on x, y."""
    import atlas_uv as au
    if mat == "lot" and name in au.LOT["_cutout"]: mat = "lot_mask"
    u0, v0, u1, v1 = au.lot(name); W, H = au.lot_size(name); w = w or (h / H * W if h else W); h = h or w / W * H; m.quad((x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z), mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    if back: m.quad((x + w / 2, y - h / 2, z - .003), (x - w / 2, y - h / 2, z - .003), (x - w / 2, y + h / 2, z - .003), (x + w / 2, y + h / 2, z - .003), "metal_galv")

# ---------------------------------------------------------------- small solid things
def jersey(m):
    """Concrete barrier, 3 m along X. The foot has two slots for a forklift."""
    p = [(.30, 0), (.30, .08), (.185, .34), (.10, .77), (.072, .81), (-.072, .81), (-.10, .77), (-.185, .34), (-.30, .08), (-.30, 0)]; C = (1.0, .5, .3); m.sweep(p, (-1.5, 0, 0), (1.5, 0, 0), "arch_curb", caps=True, C=C)
    with m.lod(0):
        for x in (-.75, .75): m.box(x - .16, x + .16, 0, .075, -.302, .302, "arch_steel_dark", skip="yxX")
        for s_ in (-1, 1): m.box(s_ * 1.5 - .012, s_ * 1.5 + .012, .3, .5, -.03, .03, "metal_rust"); m.box(-.06, .06, .60, .66, s_ * .140 - .012, s_ * .140 + .012, "arch_orange")
def barrier(m):
    """Steel queue barrier, 2.3 m long, 1.1 m high."""
    r = .019; y0, y1 = .20, 1.08; L = 1.13; mat = "metal_galv"; m.pipe([(-L, y0, 0), (-L, y1 - .12, 0), (-L + .12, y1, 0), (L - .12, y1, 0), (L, y1 - .12, 0), (L, y0, 0)], r, mat, 6); m.tube((-L, y0, 0), (L, y0, 0), r, mat, 6)
    with m.lod(0): [m.tube((x, y0, 0), (x, y1, 0), .0075, mat, 4) for x in np.linspace(-L + .115, L - .115, 18)]
    with m.lod(1): [m.box(x - .006, x + .006, y0, y1, -.006, .006, mat, skip="yYxX") for x in np.linspace(-L + .115, L - .115, 18)]
    for sx in (-1, 1): m.pipe([(sx * .82, y0, 0), (sx * .82, .06, .16), (sx * .82, .015, .3)], r * .9, mat, 5); m.pipe([(sx * .82, y0, 0), (sx * .82, .06, -.16), (sx * .82, .015, -.3)], r * .9, mat, 5)
def cone(m):
    m.box(-.18, .18, 0, .03, -.18, .18, "rubber", bevel=.008, skip="y"); r = lambda y: .135 - .1 * (y - .03) / .67
    a = np.arange(17) * math.tau / 16; k = .18 / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))); I, O, T = (np.stack([f * np.cos(a), np.full(17, y), f * np.sin(a)], 1) for f, y in ((.125, 0), (k, 0), (.034, .66)))
    m.faces(np.stack([I[:-1], O[:-1], O[1:], I[1:]], 1), "rubber"); m.faces(np.stack([I[1:], T[1:], T[:-1], I[:-1]], 1), "arch_orange", C=(.3, .5, 0))          # underside with its hole and the hollow inside: some of them lie on their side
    for n, k in ((14, 0), (7, 1)):
        with m.lod(k):
            for a, b, mat in ((.03, .32, "arch_orange"), (.32, .45, "arch_trim"), (.45, .52, "arch_orange"), (.52, .59, "arch_trim"), (.59, .70, "arch_orange")): m.tube((0, a, 0), (0, b, 0), r(a), mat, n, r(b), caps="1" if b > .69 else "")
def container(m):
    """20 foot container along X, doors at +X."""
    L, W, H = 3.03, 1.22, 2.59; mat = "arch_container"; C = (1, .4, .2)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box(sx * (L - .06) - .06, sx * (L - .06) + .06, 0, H, sz * (W - .06) - .06, sz * (W - .06) + .06, mat, skip="y", C=C)
    for y0, y1 in ((.12, .24), (H - .12, H - .02)): [m.box(-L + .12, L - .12, y0, y1, sz * (W - .05) - .05, sz * (W - .05) + .05, mat, skip="xX", C=C) for sz in (-1, 1)]; m.box(L - .10, L, y0, y1, -W + .12, W - .12, mat, skip="zZ", C=C); m.box(-L, -L + .10, y0, y1, -W + .12, W - .12, mat, skip="zZ", C=C)
    m.box(-L + .05, L - .05, H - .06, H - .03, -W + .05, W - .05, mat, skip="yxXzZ", C=(1, .7, .7)); m.box(-L + .05, L - .05, .10, .12, -W + .05, W - .05, "arch_steel_dark", skip="xXzZ")
    def ribs(a, b, z, n, out):                              # pressed steel wall from a to b along local x, depth 36 mm
        q = []; p = (b - a) / n
        for k in range(n): x = a + k * p; q += [(x, 0), (x + p * .18, -.036), (x + p * .5, -.036), (x + p * .68, 0)]
        q.append((b, 0)); q = [(x, z + d * out) for x, d in q]; P = [[(x0, .24, z0), (x1, .24, z1), (x1, H - .12, z1), (x0, H - .12, z0)] for (x0, z0), (x1, z1) in zip(q, q[1:])]; m.faces(np.array(P)[:, ::(1 if out > 0 else -1)], "arch_container", None, None, C, [((m.grp, a, z), "Z" if out > 0 else "z")] * len(P))
    with m.lod(0):
        m.grp += 1; ribs(-L + .12, L - .12, W - .02, 20, 1); m.grp += 1; ribs(-L + .12, L - .12, -W + .02, 20, -1)
        with m.at(-L + .02, 0, 0, -90): m.grp += 1; ribs(-W + .12, W - .12, 0, 8, 1)
    with m.lod(1): m.box(-L + .03, L - .12, .24, H - .12, -W + .035, W - .035, mat, skip="yYX", C=C)
    with m.at(L - .02, 0, 0, 90):                           # doors
        for s_ in (-1, 1):
            a, b = sorted((s_ * .01, s_ * (W - .13))); m.box(a, b, .25, H - .13, -.05, 0, mat, C=C, skip="z")
            with m.lod(0):
                for u in (.28, .82): x = s_ * u; m.tube((x, .14, .035), (x, H - .04, .035), .017, "metal_galv", 6); [m.box(x - .05, x + .05, y - .04, y + .04, 0, .055, "metal_galv", skip="z") for y in (.3, 1.3, H - .24)]; m.box(x - .015, x + .33 * -s_, 1.14, 1.18, .045, .06, "metal_galv")
        m.sign("hazard_heavy", .62, 1.95, .012, h=.26, mat="sign_mask"); m.sign("plate_b", -.62, 2.1, .012, h=.12)
def chiller(m):
    """Cooling machine of the building, 4.4 m along X: louvre fields all around, three fans on top."""
    L, W, H = 2.2, 1.1, 2.4; mat = "arch_hvac"; m.box(-L, L, 0, .16, -W, W, "arch_steel_dark", skip="y"); m.box(-L, L, .16, .42, -W, W, mat, skip="y", C=(1, .5, .3)); m.box(-L, L, H - .34, H - .14, -W, W, mat, C=(1, .35, .2)); m.box(-L + .06, L - .06, .42, H - .34, -W + .09, W - .09, "arch_steel_dark", skip="yY")
    for x in np.linspace(-L + .05, L - .05, 5): [m.box(x - .05, x + .05, .42, H - .34, sz * (W - .05) - .05, sz * (W - .05) + .05, mat, skip="yY") for sz in (-1, 1)]
    for sx in (-1, 1): m.box(sx * (L - .05) - .05, sx * (L - .05) + .05, .42, H - .34, -.05, .05, mat, skip="yY")
    with m.lod(0):
        for y in np.arange(.50, H - .40, .11):
            for sz in (-1, 1):
                with m.at(0, y, sz * (W - .05), pitch=sz * 32): m.box(-L + .1, L - .1, -.006, .006, -.05, .05, mat, skip="xX")
            for sx in (-1, 1):
                with m.at(sx * (L - .05), y, 0, 90, pitch=sx * 32): m.box(-W + .1, W - .1, -.006, .006, -.05, .05, mat, skip="xX")
        for x in (-1.42, 0, 1.42):
            [m.lathe([(r + .012, H + .012), (r, H + .012)], "metal_galv", 18) for r in (.18, .32, .46, .58)]
            with m.at(x, 0, 0): m.tube((0, H - .14, 0), (0, H, 0), .64, mat, 18); [m.box(-.62, .62, H + .002, H + .010, -.006, .006, "metal_galv")]; [m.box(-.006, .006, H + .002, H + .010, -.62, .62, "metal_galv")]
    for x in (-1.42, 0, 1.42): m.lathe([(.60, H - .06), (.001, H - .06)], "arch_steel_dark", 18)
    with m.at(L - .001, 1.2, .55, 90): m.box(-.3, .3, -.5, .5, 0, .03, mat, bevel=.006, skip="z"); m.sign("hazard_voltage", 0, .2, .032, h=.2, mat="sign_mask")
    m.pipe([(-1.7, .5, -W), (-1.7, .5, -W - .22), (-1.7, .0, -W - .22)], .06, "rubber", 8); m.pipe([(-1.4, .5, -W), (-1.4, .5, -W - .22), (-1.4, .0, -W - .22)], .06, "rubber", 8)
def transformer(m):
    m.box(-1.2, 1.2, -.05, .14, -.9, .9, "arch_curb", bevel=.02, skip="y", C=(1, .5, .4)); m.box(-1.0, 1.0, .14, 1.62, -.62, .66, "arch_olive", bevel=.02, skip="y"); m.box(-1.03, 1.03, 1.62, 1.72, -.66, .70, "arch_olive", bevel=.02)
    for x in (-.5, .5): m.box(x - .47, x + .47, .2, 1.56, .66, .69, "arch_olive", bevel=.01, skip="z"); m.box(x * .2 - .02, x * .2 + .02, .85, 1.0, .69, .73, "metal_galv", bevel=.005)
    with m.lod(0): [m.box(-.9 + .15 * k, -.84 + .15 * k, .3, 1.45, -.74, -.62, "arch_olive", skip="Z") for k in range(13)]
    m.sign("hazard_voltage", .5, 1.22, .692, h=.3, mat="sign_mask"); m.sign("plate_c", -.55, 1.25, .692, h=.14)
def bench(m):
    """Picnic table for the smokers and for the first people in the queue."""
    mat = "wood_pallet"
    for k in range(5): z = -.31 + .155 * k; m.box(-.9, .9, .735, .775, z - .07, z + .07, mat, bevel=.004)
    for sz in (-1, 1): [m.box(-.9, .9, .425, .465, sz * z - .07, sz * z + .07, mat, bevel=.004) for z in (.54, .69)]
    for x in (-.62, .62):
        m.box(x - .02, x + .02, .36, .43, -.75, .75, mat); m.box(x - .02, x + .02, .66, .735, -.36, .36, mat); [m.bar((x + .04, 0, sz * .56), (x + .04, .72, sz * .2), .045, .09, mat, up=(0, 0, 1)) for sz in (-1, 1)]
def drape(m, xr, zr, y, drop, mat, seed=1, strap=(), n=9):
    """Loose sheet over a box: a soft hollow on top, folds down the sides, longer points at the corners. strap: places of straps across it."""
    r = np.random.default_rng(seed); cx, cz, hx, hz = sum(xr) / 2, sum(zr) / 2, (xr[1] - xr[0]) / 2, (zr[1] - zr[0]) / 2; ph = r.uniform(0, math.tau, 8)
    def line(h, k): e = [h + .035, h + drop * .45, h + drop]; q = list(np.linspace(-h + .03, h - .03, k)); return np.array([-v for v in e[::-1]] + q + e)
    def at(s_, t):
        ds, dt = np.maximum(np.abs(s_) - hx, 0), np.maximum(np.abs(t) - hz, 0); d = np.hypot(ds, dt); th = np.arctan2(dt, ds + 1e-9); a = s_ * np.sign(t) * 1.0 + t * np.sign(s_); f = np.minimum(d / drop, 1.4)
        fold = .5 + .5 * np.sin(a * 13 + ph[0]) * np.cos(a * 5.3 + ph[1]); edge = .10 * np.sin(a * 3.1 + ph[2]) + .06 * np.sin(a * 7.7 + ph[3]); out = np.where(d > 0, .012 + f * (.018 + .075 * fold + .13 * np.sin(2 * th) ** 2), 0)
        x = cx + np.clip(s_, -hx, hx) + np.sign(s_) * np.where(d > 0, np.cos(th), 0) * out * (ds > 0); z = cz + np.clip(t, -hz, hz) + np.sign(t) * np.where(d > 0, np.sin(th), 0) * out * (dt > 0)
        top = .022 * np.sin(s_ * 5 / hx * .6 + ph[4]) * np.sin(t * 5 / hz * .5 + ph[5]) - .02 * (1 - (s_ / hx) ** 2) * (1 - (t / hz) ** 2)
        return np.stack([x, y + np.where(d > 0, -d * (1 + edge * f), np.where(np.maximum(np.abs(s_) / hx, np.abs(t) / hz) < .97, top, .004)), z], -1)
    def sheet(ss, ts, mt, lift=0.0):
        S, T = np.meshgrid(ss, ts); e = 1e-3; V = at(S, T); N = np.cross(at(S, T + .03) - at(S, T - .03), at(S + .03, T) - at(S - .03, T)); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9; V = V + N * lift
        U = np.stack([S, T], 2) * per_m(mt); f = lambda A: np.stack([A[1:, :-1], A[1:, 1:], A[:-1, 1:], A[:-1, :-1]], 2).reshape(-1, 4, A.shape[2]); ao = np.stack([np.where(V[..., 1] < y - .1, .72, 1.0), np.full(S.shape, .35), np.full(S.shape, .1)], 2); m.faces(f(V), mt, f(U), f(N), f(ao))
    with m.flatten("Y"):
        with m.lod(0): sheet(line(hx, n), line(hz, n - 2), mat); [sheet(line(hx, n), np.array([v - .024, v + .024]), "arch_strap", .012) for v in strap]
        with m.lod(1): sheet(line(hx, 3), line(hz, 3), mat)
def skid(m):
    """Two stacks of empty pallets, the lower one with a tarp over it."""
    r = np.random.default_rng(5)
    def pallet(mat="wood_pallet"):
        C = (1, .45, .3); [m.box(-.6, .6, .118, .140, z - .048, z + .048, mat, C=C, skip="y") for z in (-.45, -.27, -.09, .09, .27, .45)]; [m.box(x - .05, x + .05, .022, .118, -.5, .5, mat, C=C, skip="y") for x in (-.55, 0, .55)]; [m.box(-.6, .6, 0, .022, z - .05, z + .05, mat, C=C) for z in (-.45, 0, .45)]
    for cx, n in ((-.66, 8), (.66, 5)):
        for k in range(n):
            with m.at(cx + r.uniform(-.03, .03), .143 * k, r.uniform(-.05, .05), r.uniform(-3, 3)):
                with m.lod(0): pallet()
                with m.lod(1): m.box(-.6, .6, .118, .14, -.5, .5, "wood_pallet", skip=""); m.box(-.56, .56, 0, .118, -.46, .46, "arch_steel_dark", skip="yY")
    drape(m, (.02, 1.30), (-.57, .57), .775, .46, "arch_tarp", 4, strap=(-.27, .24))
def ladder(m):
    """Roof ladder with a safety cage; a locked steel plate covers the lower rungs. The wall is at local -X, 0.42 m away from the origin."""
    x, mat = -.20, "metal_galv"
    for z in (-.21, .21): m.box(x - .03, x + .03, .25, 10.3, z - .008, z + .008, mat, skip="y"); [m.box(-.42, x, y - .02, y + .02, z - .01, z + .01, mat, skip="xX") for y in (.6, 3.0, 5.4, 7.8)]
    with m.lod(0): [m.tube((x, y, -.2), (x, y, .2), .012, mat, 5) for y in np.arange(.4, 10.2, .3)]
    with m.lod(1): [m.box(x - .01, x + .01, y - .01, y + .01, -.2, .2, mat, skip="zZ") for y in np.arange(2.5, 10.2, .3)]
    a = np.linspace(-math.pi / 2, math.pi / 2, 7); ring = [(x + .02 + .62 * math.cos(t), .36 * math.sin(t)) for t in a]
    for y in (2.6, 3.8, 5.0, 6.2, 7.4, 8.6, 9.8): [m.bar((p[0], y, p[1]), (q[0], y, q[1]), .006, .05, mat) for p, q in zip(ring, ring[1:])]
    for k in (1, 3, 5): m.bar((ring[k][0], 2.6, ring[k][1]), (ring[k][0], 9.85, ring[k][1]), .05, .006, mat, up=(1, 0, 0))
    m.box(x + .02, x + .05, .35, 2.5, -.26, .26, "arch_hvac", bevel=.006)
    with m.at(x + .052, 0, 0, 90): m.sign("employees_only", 0, 1.75, 0, w=.4); m.box(.17, .23, 1.3, 1.4, 0, .03, "arch_brass", bevel=.004)

# ---------------------------------------------------------------- hedge, walls, fences
def hedge(m, L=3.0, W=.9, H=1.5, end=False):
    """Clipped hedge: a dark core and in front of it two layers of leaf cards, the inner one in the shade (top, both long sides). end: only the leaves for the short side at the end of a row, facing +X."""
    import atlas_uv as au
    r = np.random.default_rng(6); end or m.box(-L / 2, L / 2, 0, H - .19, -W / 2 + .19, W / 2 - .19, "arch_hedge", skip="y")
    def card(c, u, v, n, s, lean=.16, lit=1.0):
        u0, v0, u1, v1 = au.leaf("hedge_" + "ab"[r.integers(2)]); c = np.array(c, float) + np.array(n) * r.uniform(-.03, .07) * lean / .16; t = r.normal(0, lean, 2); u = np.array(u, float) + np.array(n) * t[0]; v = np.array(v, float) + np.array(n) * t[1]; k = int(r.integers(4)); uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; uv = uv[k:] + uv[:k]
        m.faces(np.array([[c - u * s - v * s, c + u * s - v * s, c + u * s + v * s, c - u * s + v * s]]), "leaves", np.array([uv]), np.array(n, float) * .7 + (0, .5, 0), (lit, .1, .3 * lit))
    if end:
        for y in (.16, .52, .88, 1.24): [card((-.06, y, z), (0, 0, -1), (0, 1, 0), (1, 0, 0), .25) for z in (-.28, 0, .28)]
        for y in (.25, .75, 1.2): [card((-.15, y, z), (0, 0, -1), (0, 1, 0), (1, 0, 0), .28, .05, .35) for z in (-.2, .2)]
        return
    for k, s, st in ((0, .25, .335), (1, .42, .62)):
        with m.lod(k):
            if k == 0:                                      # the inner layer: what one sees through the gaps from close by
                for i in range(7): x = -L / 2 + (i + .5) * L / 7; [card((x, (j + .5) * (H - .1) / 3, sz * (W / 2 - .155)), (sz, 0, 0), (0, 1, 0), (0, 0, sz), .29, .05, .35) for j in range(3) for sz in (-1, 1)]; [card((x, H - .155, z), (1, 0, 0), (0, 0, -1), (0, 1, 0), .29, .05, .35) for z in (-.17, .17)]
            nx, ny, nz = round(L / st), round(H / st), max(2, round(W / st))
            for i in range(nx):
                x = -L / 2 + (i + .5) * L / nx
                for j in range(ny): y = (j + .5) * H / ny; [card((x, y, sz * (W / 2 - .06)), (sz, 0, 0), (0, 1, 0), (0, 0, sz), s) for sz in (-1, 1)]
                for j in range(nz): card((x, H - .05, -W / 2 + (j + .5) * W / nz), (1, 0, 0), (0, 0, -1), (0, 1, 0), s)
def block_wall(m, b):
    """Free-standing wall of gray blocks with a concrete cap, all four sides."""
    x0, x1, z0, z1, h = b["x0"], b["x1"], b["z0"], b["z1"], b["h"]; c = lambda q: np.stack([1 - .25 * np.exp(-q[..., 1] / .15), np.clip(.2 + .6 * np.exp(-q[..., 1] / .4) + .3 * (vnoise(q[..., 0] + q[..., 2], q[..., 1], .6, 41) - .4), 0, 1), .4 * np.exp(-q[..., 1] / .35)], -1)
    for a, d, L in (((x0, z1), (1, 0), x1 - x0), ((x1, z0), (-1, 0), x1 - x0), ((x1, z1), (0, -1), z1 - z0), ((x0, z0), (0, 1), z1 - z0)):
        t = lin(0, L, 2.0); ys = [0, .35, 1.2, h]; P = np.array([[(a[0] + d[0] * u0, y0, a[1] + d[1] * u0), (a[0] + d[0] * u1, y0, a[1] + d[1] * u1), (a[0] + d[0] * u1, y1, a[1] + d[1] * u1), (a[0] + d[0] * u0, y1, a[1] + d[1] * u0)] for u0, u1 in zip(t, t[1:]) for y0, y1 in zip(ys, ys[1:])]); m.faces(P, "arch_cmu_dark", None, None, c(P))
    m.box(x0 - .035, x1 + .035, h, h + .09, z0 - .035, z1 + .035, "arch_curb", bevel=.012)
def fence_piece(m, h=2.95, w=3.0, sag=0.0, posts=(0, 1), screen=False):
    """Chain-link between two posts; origin at the first post, runs along +X. screen: green cloth tied to the +Z side."""
    for k in posts: m.tube((k * w, 0, 0), (k * w, h + .08, 0), .038, "metal_galv", 7, caps="1")
    m.tube((0, h - .03, 0), (w, h - .03 - sag, 0), .021, "metal_galv", 5); m.quad((0, .04, 0), (w, .04, 0), (w, h - .03 - sag, 0), (0, h - .03, 0), "arch_chainlink", [(0, 0), (w, 0), (w, h), (0, h)])
    if screen:
        r = np.random.default_rng(2); xs, ys = np.linspace(.02, w - .02, 8), [.06, 1.0, 1.9, h - .06]; Z = .03 + .035 * r.random((4, 8)); Z[[0, -1]] *= .6; P = [[(xs[i], ys[j], Z[j, i]), (xs[i + 1], ys[j], Z[j, i + 1]), (xs[i + 1], ys[j + 1], Z[j + 1, i + 1]), (xs[i], ys[j + 1], Z[j + 1, i])] for j in range(3) for i in range(7)]; m.faces(np.array(P), "arch_screen")
def gate(m):
    """One leaf of the yard gates, hinge at the origin."""
    w, h = 1.75, 2.7; [m.tube(a, b, .024, "metal_galv", 6) for a, b in (((0, .1, 0), (0, h, 0)), ((w, .1, 0), (w, h, 0)), ((0, .1, 0), (w, .1, 0)), ((0, h, 0), (w, h, 0)), ((0, 1.4, 0), (w, 1.4, 0)), ((0, .1, 0), (w, 1.4, 0)))]; m.quad((0, .1, 0), (w, .1, 0), (w, h, 0), (0, h, 0), "arch_chainlink", [(0, 0), (w, 0), (w, h), (0, h)])

def raised_sedan(m):
    """The car on the lift: car_sedan without its wheels, brake drums in their place. Works with every version of car_sedan.bfm."""
    n = len(mesh_head("car_sedan")["lods"]); W = None
    for k in range(n):
        d = mesh_data("car_sedan", k); P, T = d["pos"], d["tri"]; c = P[T].mean(1)
        if W is None:                                       # where are the wheels? The low rubber or tire parts in the four corners
            tire = np.array([any(w in q for w in ("rubber", "tire", "tread", "wheel")) for q in d["names"]])[d["mat"]] & (c[:, 1] < .7); W = []
            for sx in (-1, 1):
                for sz in (-1, 1):
                    q = P[np.unique(T[tire & (c[:, 0] * sx > .6) & (c[:, 2] * sz > .35)])]
                    if len(q) < 8: W.append((np.array([sx * 1.36, .32, sz * .76]), 0.0, 0.0)); continue               # a version without wheels: keep everything
                    lo, hi = q.min(0), q.max(0); W.append(((lo + hi) / 2, max(hi[0] - lo[0], hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2 + .03))
        keep = np.ones(len(T), bool)
        for o, r, w in W: keep &= ~((np.hypot(P[T][..., 0] - o[0], P[T][..., 1] - o[1]).max(1) < r + .012) & (np.abs(c[:, 2] - o[2]) < w))
        with m.lod(k):
            for i, name in enumerate(d["names"]):
                t = T[keep & (d["mat"] == i)]
                if len(t): u = d["uv0"][t].copy(); u[..., 1] = 1 - u[..., 1]; m.faces(P[t], name, u, d["nrm"][t], d["col"][t][..., :3] / 255.0)
    for o, r, w in W: s_ = 1 if o[2] > 0 else -1; m.tube((o[0], o[1], o[2] - s_ * .10), (o[0], o[1], o[2] + s_ * .02), .15, "metal_rust", 14, caps="01"); m.tube((o[0], o[1], o[2] + s_ * .02), (o[0], o[1], o[2] + s_ * .06), .055, "metal_dark", 8, caps="01")
# ---------------------------------------------------------------- fixed to the outside walls. The wall is at local z = 0, they face +Z
def meter(m):
    """Gas meter with its regulator and pipes, standing at the wall."""
    pipe, q = "arch_yellow", .16; m.pipe([(-.36, 0, q), (-.36, 1.12, q), (-.12, 1.12, q), (-.12, .98, q)], .024, pipe, 7); m.pipe([(.12, .98, q), (.12, 1.12, q), (.36, 1.12, q), (.36, 2.35, q), (.36, 2.35, 0)], .024, pipe, 7)
    m.box(-.19, .19, .60, .98, .05, .27, "arch_gray", bevel=.03); m.box(-.09, .09, .76, .88, .27, .285, "arch_trim", bevel=.004, skip="z"); m.box(-.07, .07, .80, .85, .285, .288, "arch_steel_dark", skip="z")
    for a, b, r in ((.0, .05, .10), (.05, .09, .06)): m.tube((-.36, .52, q + a), (-.36, .52, q + b), r, "arch_gray", 12, caps="1")
    for y in (.32, .74): m.tube((-.36, y - .03, q), (-.36, y + .03, q), .036, "metal_galv", 7, caps="01")
    m.box(.30, .42, 1.62, 1.72, 0, q + .03, "metal_galv", skip="z"); m.box(-.42, -.30, .24, .30, 0, q + .03, "metal_galv", skip="z")
def switchbox(m):
    """Gray cabinet, a disconnect with a red handle and the pipes for the cables."""
    m.box(-.36, .36, .62, 1.72, 0, .24, "arch_gray", bevel=.012, skip="z"); m.box(-.33, .33, .65, 1.69, .24, .252, "arch_gray", bevel=.004, skip="z"); m.box(.24, .28, 1.08, 1.26, .252, .285, "metal_dark", bevel=.004, skip="z"); m.sign("hazard_voltage", -.02, 1.42, .2535, h=.24, mat="sign_mask"); m.sign("plate_a", -.02, 1.14, .2535, h=.09)
    m.box(.54, .84, .98, 1.50, 0, .16, "arch_gray", bevel=.01, skip="z"); m.box(.84, .87, 1.14, 1.38, .05, .09, "arch_red", bevel=.006, skip="x"); m.sign("hazard_voltage", .69, 1.30, .162, h=.13, mat="sign_mask"); m.tube((.36, 1.2, .08), (.54, 1.2, .08), .022, "metal_galv", 6)
    for x, y in ((-.22, 5.2), (-.10, 5.2), (.02, 3.6), (.69, 3.6)): y0 = 1.72 if x < .4 else 1.50; m.pipe([(x, y0, .08), (x, y - .1, .08), (x, y, 0)], .022, "metal_galv", 6); [m.box(x - .045, x + .045, k, k + .03, 0, .106, "metal_galv", skip="z") for k in np.arange(y0 + .5, y - .3, 1.3)]
def louver(m, w=1.3, h=.8):
    """Air outlet: a frame with slats, dirt runs down below it."""
    m.box(-w / 2, w / 2, -h / 2, h / 2, 0, .012, "arch_steel_dark", skip="z")
    for y0, y1 in ((-h / 2 - .05, -h / 2), (h / 2, h / 2 + .05)): m.box(-w / 2 - .05, w / 2 + .05, y0, y1, 0, .09, "arch_hvac", skip="z")
    for x0, x1 in ((-w / 2 - .05, -w / 2), (w / 2, w / 2 + .05)): m.box(x0, x1, -h / 2, h / 2, 0, .09, "arch_hvac", skip="zyY")
    for y in np.linspace(-h / 2 + .05, h / 2 - .05, 9):
        with m.at(0, y, .05, pitch=38): m.box(-w / 2, w / 2, -.004, .004, -.05, .05, "arch_hvac", skip="xX", C=(1, .5, .1))
def cooler(m):
    """Outdoor unit of an air conditioner on two brackets."""
    m.box(-.46, .46, .06, .72, .12, .46, "arch_hvac", bevel=.02); m.box(-.44, .44, .69, .73, .13, .45, "arch_hvac", bevel=.01, C=(1, .5, .4)); m.box(.24, .455, .10, .68, .46, .468, "arch_hvac", bevel=.003, skip="z")
    with m.at(-.12, .39, .462, pitch=90): m.lathe([(.27, 0), (.001, 0)], "arch_steel_dark", 18)
    for r in (.27, .20, .13, .06):
        with m.at(-.12, .39, .478, pitch=90): m.lathe([(r - .006, .0), (r, .006), (r + .006, 0)], "metal_galv", 18)
    for a in range(0, 180, 45):
        with m.at(-.12, .39, .478, roll=a): m.box(-.28, .28, -.005, .005, -.004, .004, "metal_galv", skip="xX")
    for x in (-.32, .32): m.box(x - .02, x + .02, .02, .06, 0, .44, "metal_galv"); m.bar((x, -.24, .02), (x, .03, .40), .03, .03, "metal_galv")
    m.pipe([(.40, .22, .14), (.40, .22, .05), (.40, -.22, .05), (.52, -.22, .05), (.52, -.22, 0)], .024, "rubber", 6)
def hosereel(m):
    """Garden hose on a hook, a brass tap beside it, the end lies on the ground."""
    m.box(-.05, .05, 1.05, 1.33, 0, .03, "metal_galv", skip="z"); m.box(-.05, .05, 1.18, 1.22, .03, .24, "metal_galv")
    for r, z, dx in ((.25, .07, 0), (.255, .105, .012), (.245, .14, -.01), (.262, .175, .006)): m.pipe([(dx + r * math.sin(a), 1.22 - r * .92 + r * math.cos(a) * .92 + .02, z) for a in np.linspace(0, math.tau, 17)], .0125, "arch_green", 5)
    m.pipe([(.24, .98, .19), (.30, .55, .20), (.27, .12, .24), (.36, .014, .34), (.62, .014, .52), (.98, .014, .44), (1.18, .014, .62)], .0125, "arch_green", 5); m.tube((1.18, .014, .62), (1.23, .014, .67), .018, "arch_brass", 7, caps="01")
    m.pipe([(-.42, .0, .05), (-.42, .74, .05), (-.42, .74, .14), (-.42, .66, .16)], .013, "arch_brass", 6); m.tube((-.42, .76, .09), (-.42, .80, .09), .035, "arch_red", 8, caps="01"); m.pipe([(-.42, .66, .16), (-.38, .30, .20), (-.10, .20, .22), (.12, .62, .18), (.0, .78, .16)], .0125, "arch_green", 5)
def lotplate(m, n, w=None): m.box(-(w or .44) / 2 - .008, (w or .44) / 2 + .008, -(w or .44) * .75 - .008, (w or .44) * .75 + .008, 0, .008, "metal_galv", skip="z"); lotsign(m, n, 0, 0, .0095, w=w or .44)
def neon(m):
    """OPEN sign in glass tubes, its box and its cable."""
    m.box(-.33, .33, -.18, .18, 0, .04, "arch_steel_dark", bevel=.006, skip="z"); lotsign(m, "open_sign", 0, 0, .042, w=.6, mat="lot_lit"); m.pipe([(.30, -.18, .02), (.31, -.5, .02), (.27, -.9, .015), (.30, -1.5, .015)], .005, "rubber", 4)
def wall_things(A):
    """Alley, driveway and yards: what every big store hides from its front."""
    for n, fn, lods, lm in (("meter", meter, (1e9,), 0), ("switchbox", switchbox, (1e9,), 0), ("louver", louver, (1e9,), 0), ("cooler", cooler, (1e9,), 0), ("hosereel", hosereel, (1e9,), 0), ("neon_open", neon, (1e9,), 0)): A.mesh("arch_" + n, fn, lods, lm=lm)
    for n, w in (("tow_away", .5), ("tire_ad", .9), ("employee_month", .44)): A.mesh("arch_plate_" + n, lambda m, n=n, w=w: lotplate(m, n, w), lm=0)
    P = lambda n, x, y, z, a, g=LOT, f=X_, **kw: A.put("arch_" + n, x, y, z, yaw=a, group=g, flags=f, **kw)
    for z in (-9.6, .4, 15.0, 23.2): P("downpipe", 48.33, 0, z, 90, f=X_ | LIGHTMAPPED)
    for z in (-28.8, -20.5): P("downpipe", 48.33, 0, z, 90, f=X_ | LIGHTMAPPED)
    P("meter", 48.36, 0, 8.5, 90); P("switchbox", 48.36, 0, 21.0, 90); P("louver", 48.31, 3.3, -2.2, 90); P("louver", 48.31, 3.3, 12.4, 90); P("cooler", 48.31, 2.75, 31.2, 90); P("hosereel", 48.36, 0, -22.4, 90); P("plate_tow_away", 48.312, 2.1, 25.0, 90); P("plate_tow_away", 48.312, 2.1, -7.4, 90)
    P("downpipe", -52.23, -4.45, 14.4, -90); P("switchbox", -52.26, 0, 26.6, -90); P("louver", -52.21, 2.9, 21.4, -90); P("plate_tire_ad", -52.215, 1.95, 16.9, -90); P("cooler", -52.21, 2.6, 28.6, -90)
    P("cooler", -36.2, 2.2, -36.11, 180); P("switchbox", -40.6, -.35, -36.16, 180, scale=(1, .55, 1)); P("cooler", 20.9, 2.7, -46.31, 180); P("meter", 15.6, 0, -46.36, 180); P("louver", 22.31, 3.3, -39.6, 90); P("switchbox", 22.36, 0, -37.8, 90); P("plate_tow_away", 14.442, 1.7, -49.0, 90)
    P("neon_open", -48.315, 2.35, 4.4, -90, AUTO, 0); P("plate_tire_ad", -48.312, 2.1, 1.9, -90, AUTO, 0); P("plate_employee_month", -34.6, 1.62, -32.312, 180, DOCK, 0)
def build(A):
    s = A.s
    for n, fn, lods, lm in (("jersey", jersey, (16, 1e9), 8), ("barrier", barrier, (12, 1e9), 0), ("cone", cone, (12, 1e9), 0), ("container", container, (26, 1e9), 6), ("chiller", chiller, (22, 1e9), 6), ("transformer", transformer, (22, 1e9), 6), ("bench", bench, (16, 1e9), 8), ("skid", skid, (15, 1e9), 6), ("ladder", ladder, (20, 1e9), 0), ("hedge", hedge, (20, 1e9), 0), ("hedge_end", lambda m: hedge(m, end=True), (1e9,), 0), ("yard_gate", gate, (1e9,), 0)): A.mesh("arch_" + n, fn, lods, lm=lm)
    A.mesh("arch_fence", fence_piece, lm=0); A.mesh("arch_fence_bent", lambda m: fence_piece(m, sag=.5, posts=(0,)), lm=0); A.mesh("arch_fence_screen", lambda m: fence_piece(m, screen=True), lm=0)
    A.mesh("arch_sedan_raised", raised_sedan, tuple(min(q[2], 1e9) for q in mesh_head("car_sedan")["lods"]), lm=0)
    def flood(m):                                           # floodlight on a bracket, tipped down; the wall is at z = 0
        m.box(-.05, .05, -.10, .10, 0, .02, "metal_dark"); m.bar((0, 0, .02), (0, .02, .24), .03, .03, "metal_dark")
        with m.at(0, 0, .30, pitch=38): m.box(-.24, .24, -.15, .15, -.06, .05, "metal_dark", bevel=.01); m.quad((-.21, -.12, .052), (.21, -.12, .052), (.21, .12, .052), (-.21, .12, .052), "arch_lens")
    A.mesh("arch_flood", flood, lm=0)
    wall_things(A)
    for f in s.fences:
        L, n = math.hypot(f["x1"] - f["x0"], f["z1"] - f["z0"]), f["n"]; yaw = math.degrees(math.atan2(-(f["z1"] - f["z0"]), f["x1"] - f["x0"]))
        for k in range(n): t = k / n; A.put("arch_fence_screen" if f["screen"] else "arch_fence_bent" if k in f["bent"] else "arch_fence", f["x0"] + (f["x1"] - f["x0"]) * t, 0, f["z0"] + (f["z1"] - f["z0"]) * t, yaw=yaw, scale=(L / n / 3.0, 1, 1), flags=X_, group=LOT)
    for k, b in enumerate(s.blocks): x, z = (b["x0"] + b["x1"]) / 2, (b["z0"] + b["z1"]) / 2; A.one(f"arch_block_{k}", lambda m, b=b: block_wall(m, b), round(x, 2), round(z, 2), group=LOT, flags=X_, lm=6)
    for x, z, a, r in ((50.5, -12.0, 172, 0), (53.9, -12.0, 6, 0), (57.4, -22.8, 84, -4)): A.put("arch_yard_gate", x, .02, z, yaw=a, roll=r, flags=X_, group=LOT)
    A.put("arch_yard_gate", 58.8, .05, -16.6, yaw=-28, pitch=-86, flags=X_, group=LOT)          # torn off by the van
    # the edges: hedge with a fence behind it in the west and east, grass strip with a hedge behind the barriers in the south
    for x, z0, z1 in ((WEST - .55, 12.6, SOUTH), (EAST + .55, 32.6, SOUTH)):
        n = round((z1 - z0) / 3.0); [A.put("arch_hedge_end", x, LOT_Y if z == z1 else 0, z, yaw=a, flags=X_, group=LOT) for z, a in ((z0, 90), (z1, -90))]
        for k in range(n): z = z0 + (k + .5) * (z1 - z0) / n; A.put("arch_hedge", x, 0 if z < 41 else LOT_Y, z, yaw=90 + 180 * (k % 2), scale=((z1 - z0) / n / 3.0, 1 + .06 * ((k * 7) % 3 - 1), 1), flags=X_, group=LOT); A.put("arch_fence", x + (-.75 if x < 0 else .75), LOT_Y, z0 + k * (z1 - z0) / n, yaw=-90, scale=((z1 - z0) / n / 3.0, 1, 1), flags=X_, group=LOT)

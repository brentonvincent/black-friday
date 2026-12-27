"""Paints the helicopter: art/out/tex/heli_a/_n/_orm/_e.png and rotor_blur_a.png.   <helper python> -B art/creatures/heli_tex.py <work folder> [res] [blur]
The emissive map holds the lamps, the screens and the light they throw into the cabin (ray cast with shadows), nothing on the outside of the hull."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from machine_paint import *
from PIL import Image

work = sys.argv[1]; res = int(sys.argv[2]) if len(sys.argv) > 2 else 2048


def rotor_blur(n=512):
    """Four tiles: main rotor (four blades, smear behind each), tail rotor, drone rotor, empty. Dark film with alpha."""
    out = np.zeros((2 * n, 2 * n, 4)); y, x = np.mgrid[0:n, 0:n]; u, v = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2; r, a = np.hypot(u, v) / .98, np.degrees(np.arctan2(v, u)); rng = np.random.default_rng(3); ring = np.interp(r, np.linspace(0, 1.1, 90), rng.uniform(.82, 1.1, 90)); edge = 1 - smooth(.985, 1.0, r)
    for t, (blades, base, smear, length, tip, r0) in enumerate(((4, .035, .24, 26, .06, .14), (4, .13, .10, 45, .10, .20), (2, .17, .14, 80, .16, .10))):
        behind = (0 - a) % (360 / blades); al = (base + smear * np.exp(-behind / length) * (1 - np.exp(-(behind + 1) / 2.0))) * ring * smooth(r0, r0 + .10, r) * (.70 + .30 * smooth(.2, .9, r)) * edge; tp = smooth(.925, .935, r) * (1 - smooth(.965, .975, r)); col = np.empty((n, n, 3)); col[:] = lin("#1A1B1D"); col = col * (1 - tp[..., None]) + lin("#A98F3E" if t != 2 else "#C9C5BA") * tp[..., None]
        al = np.clip(al + tip * tp, 0, 1); ty, tx = (1 - t // 2) * n, (t % 2) * n; out[ty:ty + n, tx:tx + n, :3] = tk.srgb(col); out[ty:ty + n, tx:tx + n, 3] = al
    out[:n, n:, :3] = tk.srgb(lin("#1A1B1D")); Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(os.path.join(tk.TEX, "rotor_blur_a.png")); print("[tex] rotor_blur")


rotor_blur()
if "blur" in sys.argv: sys.exit()
d = dict(np.load(f"{work}/heli.npz")); keep = d["zone"] != [str(z) for z in d["zones"]].index("blur")
for k in ("t", "n", "uv", "zone", "part", "mir"): d[k] = d[k][keep]
np.savez(f"{work}/heli_solid.npz", **d); p = Paint(f"{work}/heli_solid.npz", res, ao_rays=56 if res >= 2048 else 20, ao_radius=.32, seed=9); P, N = p.P, p.N; X, Y, Z = P.T; AX = np.abs(X); main, rot, tail = Y < 12, (Y > 12) & (Y < 32), Y > 32

p.base("skin", lin("#34373A"), .56, 0, .07, .00006, f=1.3); p.base("cabin", lin("#77736A"), .82, 0, .06, .0001, f=4); fr = p.base("frame", lin("#26272A"), .50, .35, .10); st = p.base("steel", lin("#8D8E91"), .34, 1, .06); p.base("rubber", lin("#161617"), .84, 0, .10); p.base("hose", lin("#1C1C1D"), .72, 0, .10); p.base("glass", lin("#0A0C0E"), .07); p.base("lamp", lin("#2A2A2A"), .25)
ac = p.base("accent", lin("#4C4B36"), .58, 0, .08, .00005); p.base("gun", lin("#212224"), .40, .65, .10); se = p.base("seat", lin("#4B4634"), .86, 0, .08); cr = p.base("crew", lin("#2E3229"), .80, 0, .10); p.base("panel", lin("#232426"), .55, .1, .08); bl = p.base("blade", lin("#17181A"), .50, 0, .08, .00005); du = p.base("duct", lin("#141415"), .80, 0, .10)
skin = p.on("skin").astype(float); cab = p.on("cabin").astype(float)
# cloth weave on seats and suits, helmets glossier, bags dark red, beacon lens red
for m, k in ((se, 520), (cr, 640), (p.on("hose") & main, 700)): q = P[m]; w = np.sin(q[:, 0] * k) * np.sin((q[:, 2] + q[:, 1]) * k); p.h[m] += .00018 * w; p.alb[m] *= (.86 + .20 * (w * .5 + .5))[:, None]
fold = noise(P[cr], (9, 9, 22), 3, 61); p.h[cr] += .004 * fold; p.alb[cr] *= (.70 + .6 * fold)[:, None]; hm = cr & (Z > 1.862); p.alb[hm] = lin("#1F2225"); p.rough[hm] = .34; bag = ac & (Z > 2.0) & (Y > -.8); p.alb[bag] = lin("#5E1712"); p.rough[bag] = .8; lens = ac & (Y < -1.8); p.alb[lens] = lin("#6A0E08"); p.rough[lens] = .12


# ---- panel lines: distance fields in model space
def line(f, where, w=.0085, dep=.0016, dark=.62):
    k = (1 - smooth(w * .45, w * .75, np.abs(f))) * where; p.h -= dep * k; p.alb *= (1 - dark * k)[:, None]; p.rough = np.maximum(p.rough, .74 * k); p.ao = p.ao * (1 - .5 * k); return k
def rivets(f, along, where, off=.030, pitch=.060, r=.0062):
    """Two rows of flush rivets beside a line."""
    a = (along / pitch) % 1 - .5; rr = np.hypot(a * pitch, np.abs(f) - off); k = (1 - smooth(r * .7, r * 1.1, rr)) * where; ringd = np.exp(-((rr - r) / (r * .4))**2) * where; p.h += .0007 * k - .0005 * ringd; p.alb = mix(p.alb, p.alb * 1.25 + .004, k * .7); p.alb *= (1 - .30 * ringd)[:, None]; p.metal = np.maximum(p.metal, .25 * k)
def poly(pts, U, V, where, w=.0085, rows=True, **k):
    """Closed outline in the plane of coordinates U, V."""
    q = np.asarray(pts, float); best = np.full(len(U), 9.0); al = np.zeros(len(U))
    for a, b in zip(q, np.roll(q, -1, 0)): e = b - a; L = np.linalg.norm(e); e /= L; t = np.clip((U - a[0]) * e[0] + (V - a[1]) * e[1], 0, L); dd = np.hypot(U - a[0] - e[0] * t, V - a[1] - e[1] * t); m = dd < best; best[m] = dd[m]; al[m] = t[m]
    line(best, where, w, **k)
    if rows: rivets(best, al, where)
hull = skin * main; side = hull * (AX > .30); low = hull * (Z < 1.4); body = hull * (Y > -3.06) * (Y < 5.1); shell = body * (p.d["part"][p.mp["tri"]] == 0); boom = hull * (Y < -3.06) * (Z < 2.60) * (AX < .75); part = p.d["part"][p.mp["tri"]]; deck = hull * (Z > 2.56) * (Y > -3.6) * (Y < 1.9) * (part != 0); around = np.where(AX > .55, Z, AX)
for y in (4.44, 2.02, -2.24, -2.62): line(Y - y, shell); rivets(Y - y, around, shell)
for y in (-3.62, -4.30, -5.00, -5.62): line(Y - y, boom); rivets(Y - y, np.arctan2(X, Z - 2.15) * .35, boom, pitch=.055)
line(Z - .775, shell * (Y < 4.3) * (AX > .5)); rivets(Z - .775, Y, shell * (Y < 4.3) * (AX > .5)); line(Z - 2.545, shell * (Y < 2.7) * (AX > .5)); rivets(Z - 2.545, Y, shell * (Y < 2.7) * (AX > .5)); bot = shell * (N[:, 2] < -.6)
for x in (.24, .62): line(AX - x, bot * (Y < 4.0) * (Y > -2.0)); rivets(AX - x, Y, bot * (Y < 4.0) * (Y > -2.0))
for y in (3.1, 1.25, .25, -.45, -1.45): line(Y - y, bot); rivets(Y - y, AX, bot)
poly([(2.12, .90), (2.12, 2.38), (3.13, 2.38), (3.95, 1.40), (3.74, .90)], Y, Z, shell * (AX > .4), rows=False, w=.012, dep=.0030); poly([(4.52, 1.38), (4.52, 1.62), (4.86, 1.50), (4.86, 1.34)], Y, Z, shell * (AX > .2) * (Y > 4.45), rows=False)
for a, b in (((-1.62, 2.66), (-.62, 3.02)), ((-2.62, 2.62), (-2.05, 2.82))): poly([a, (b[0], a[1]), b, (a[0], b[1])], Y, Z, deck * (np.abs(N[:, 0]) > .35))
for y in (1.42, .62, -.30, -1.72, -2.70): line(Y - y, deck * (part != 0)); rivets(Y - y, around, deck, pitch=.05)
line(AX - .30, deck * (N[:, 2] > .6) * (Y < -.9)); fin = hull * (Y < -4.7) * ((Z > 2.62) | (AX > .8) | (Z < 2.06)); line(Y + 6.36 + (Z - 3.4) * .10, fin * (Z > 2.7), w=.010); line(Y + 5.22, fin * (AX > .30) * (Z > 2.12) * (Z < 2.26), w=.010)
for z in (2.72, 3.02, 3.32, 3.62): line(Z - z, fin * (AX < .3)); rivets(Z - z, Y, fin * (AX < .3), off=.022, pitch=.045, r=.005)
# louvers behind the engines and on the boom, fuel cap, latches, drain holes, quilted cabin lining, floor studs
def louver(u, v, lo, hi, where, pitch=.034): k = where * (u > lo[0]) * (u < hi[0]) * (v > lo[1]) * (v < hi[1]); s_ = (u / pitch) % 1; q = smooth(.35, .55, s_) * (1 - smooth(.90, 1.0, s_)) * k; p.h -= .004 * q; p.alb *= (1 - .85 * q)[:, None]; p.ao = p.ao * (1 - .7 * q)
louver(Y, Z, (-2.56, 2.66), (-2.11, 2.78), deck); louver(Y, Z, (-1.50, 2.74), (-1.10, 2.94), deck * (np.abs(N[:, 0]) > .35)); louver(Z, Y, (1.62, -2.90), (1.94, -2.70), shell * (AX > .3))
c = np.hypot(Y + 2.42, Z - 1.98); fc = shell * (AX > .4); line(c - .085, fc * (c < .13), w=.007); line(c - .050, fc * (c < .1), w=.006); p.tint(fc * (c < .048), lin("#5A5B5D"), .4, .8)
for y, z in ((-1.55, 2.69), (-1.12, 2.69), (-.70, 2.69), (-1.55, 2.99), (-.70, 2.99)): k = deck * (np.abs(Y - y) < .030) * (np.abs(Z - z) < .012); p.tint(k, lin("#6E6F71"), .35, .9, h=.0012)
q1, q2 = (Y + Z) / .11 % 1 - .5, (Y - Z + X) / .11 % 1 - .5; ql = np.minimum(np.abs(q1), np.abs(q2)); p.h -= .006 * np.exp(-(ql / .10)**2) * cab; p.alb *= (1 - .28 * np.exp(-(ql / .06)**2) * cab)[:, None]
fl = du & (Z > .85) & (Y < 3.7) & (N[:, 2] > .6); g1, g2 = (X / .030 + np.floor(Y / .030) * .5) % 1 - .5, (Y / .030) % 1 - .5; std = np.exp(-(np.hypot(g1, g2) / .22)**2) * fl; p.h += .0014 * std; p.alb *= (1 + .5 * std)[:, None]
gr = p.on("cabin") & (Z > .8); p.tint(gr * smooth(.9, .55, Z - .86 + .35 * noise(P, 6, 4, 33)) * .5, lin("#2C2822"), .85)
ch = st & main & (AX > .60) & (AX < 1.10) & (Z > 1.05) & (Z < 1.60) & (Y > .05) & (Y < .60) & (part == np.bincount(part[st & main & (AX > .60) & (AX < 1.0) & (Z > 1.05) & (Z < 1.45) & (Y > .40) & (Y < .60)]).argmax()); rb = np.sin((Z * 1.0 + Y * .9 + AX * .5) * 2 * np.pi / .020); p.h[ch] += .002 * rb[ch]; p.alb[ch] *= (.45 + .35 * smooth(-.4, .4, rb[ch]))[:, None]; p.rough[ch] = .48

# ---- age: sun-faded top, two roughly painted-over spots where markings were, soot behind the exhausts, oil under the engines
fade = smooth(.1, .9, N[:, 2]) * hull; p.alb = mix(p.alb, p.alb * 1.30 + .006, fade * .55 * (.5 + noise(P, 1.7, 3, 41))); p.rough += .08 * fade
def patch(lo, hi, where, seed): w = noise(P, 14, 4, seed) - .5; b = np.minimum(np.minimum(Y - lo[0], hi[0] - Y), np.minimum(Z - lo[1], hi[1] - Z)) + .05 * w; k = smooth(0, .012, b) * where; stroke = noise(P, (2, 2.5, 60), 3, seed + 1); p.tint(k, lin("#2A2D2B") * (.80 + .4 * stroke)[:, None], .70, h=.0002)
patch((-4.92, 2.04), (-3.72, 2.34), boom * (AX > .1), 51); patch((-1.86, 1.04), (-.62, 1.34), skin * (part != 0) * (Z < 1.4) * main * (AX > .9), 53); patch((-6.30, 2.78), (-5.76, 3.10), fin * (AX < .3), 55)
sx = smooth(-1.8, -2.5, Y) * smooth(-7.2, -3.4, Y) * smooth(2.10, 2.50, Z) * smooth(.95, .35, np.abs(AX - .30)) * hull * (.35 + 1.1 * noise(P, (6, .9, 6), 4, 57)); p.tint(np.clip(sx, 0, .85), lin("#0B0A0A"), .82)
exh = st & (Z > 2.6) & (Y < -1.55) & main; an = P[exh] @ np.array([.45, -.80, .30]); an = (an - an.min()) / max(np.ptp(an), 1e-6); hot = noise(P[exh], 9, 4, 58); p.alb[exh] = mix(mix(np.tile(lin("#4A433C"), (exh.sum(), 1)), np.tile(lin("#3B3F52"), (exh.sum(), 1)), smooth(.3, .7, an + .3 * hot)), np.tile(lin("#151210"), (exh.sum(), 1)), smooth(.72, 1.0, an)); p.rough[exh] = .48 + .25 * hot; p.metal[exh] = .75; ins = p.on("duct") & (Z > 2.3); p.alb[ins] = lin("#050505"); p.rough[ins] = .9; p.metal[ins] = 0
tipb = bl & rot & (np.hypot(X, Y - 24) > 6.10) & (np.hypot(X, Y - 24) < 6.32); p.tint(tipb * smooth(.28, .45, noise(P, 26, 4, 59)), lin("#A98F3E"), .6); tipt = bl & tail & (np.hypot(Y - 40, Z) > .90) & (np.hypot(Y - 40, Z) < .99); p.tint(tipt * 1.0, lin("#A98F3E"), .6); le = bl & (p.ed < .02); p.alb[le] = mix(p.alb[le], lin("#5C5D60"), .35 * noise(P[le], 40, 3, 60)); p.rough[le] = .42

# ---- wear
p.chips(("skin",), .30, .012, (.33, .33, .32), (.13, .12, .10), f=48, extra=.12); p.chips(("frame", "panel", "accent"), .42, .007, (.36, .35, .34), (.09, .085, .08), f=70, extra=.18); p.chips(("gun",), .40, .004, f=120, extra=.15); p.scratches(("skin",), 420, (.03, .22), .0016, 1, (.20, .20, .19), .2); p.scratches(("duct", "accent"), 160, (.03, .18), .0014, 2)
p.streaks(("skin",), .42, f=22); p.streaks(("skin",), .30, (.02, .018, .016), f=60); p.rust(("steel", "frame"), .16); p.cavity(.55); p.dust(.50, low=.95, up=.12); step = p.on("rubber") & (Z < .5); p.tint(step * smooth(.4, .7, noise(P, 18, 4, 62)) * .6, lin("#6B6250"), .85); gl = p.on("glass"); p.rough[gl] = np.clip(.05 + .18 * smooth(.55, .8, noise(P[gl], 9, 4, 63)), 0, 1); p.metal[gl] = 0

# ---- light: lamps, screens, and what they throw on the inside
RED, WARM, WHITE = np.array([1.0, .30, .13]), np.array([1.0, .66, .36]), np.array([.95, .98, 1.0]); la = p.on("lamp") & main; E = p.emit
strip = la & (Z > 2.55) & (Y < 1.6); E[strip] = np.where((Y[strip] < .6)[:, None], RED, WARM) * (.75 + .25 * np.cos(X[strip] / .145 * np.pi / 2))[:, None]
scr = la & (Y > 3.4) & (Y < 3.7) & (Z > 1.3); u = np.zeros(len(P)); cx = np.select([AX < .22, AX < .47], [.115, .345], .590); hw = np.select([AX < .22, AX < .47], [.080, .100], .080); u = (AX - cx) / hw; v = (Z - 1.475) / .064; col = np.zeros((len(P), 3)); col[:] = (.004, .010, .008)
hor = v - .25 * u - .1; k = AX > .47; col[k] = np.where((hor > 0)[k, None], (.05, .22, .42), (.26, .13, .03)); col[k & (np.abs(hor) < .06)] = (.8, .8, .75); col[k & (np.abs(u) < .28) & (np.abs(v) < .05)] = (.9, .8, .1); k = (AX > .22) & (AX < .47); rr = np.hypot(u, v * .7); col[k & (np.abs((rr * 3.2) % 1 - .5) < .10)] = (.05, .55, .20); col[k & (np.abs(np.sin(u * 5 + v * 3)) < .08)] = (.10, .40, .16); col[k & (np.hypot(u - .2, v + .3) < .10)] = (.95, .30, .08)
k = AX < .22; col[k & (np.abs(u) < .85) & (((v * 3.5) % 1) < .45) & (noise(P, (90, 1, 30), 2, 71) > .47)] = (.10, .50, .22); fr_ = (np.abs(u) > .94) | (np.abs(v) > .93); col[fr_] = 0; E[scr] = col[scr] * .8
con = la & (((Z > 1.1) & (Z < 1.3) & (Y > 2.6) & (Y < 3.42)) | ((Z > 2.5) & (Y > 2.4) & (Y < 3.0))); cx_, cy_ = np.floor(X / .024), np.floor(Y / .030); h_ = np.sin(cx_ * 127.1 + cy_ * 311.7) * 43758.5453 % 1; dot = np.hypot((X / .024) % 1 - .5, (Y / .030) % 1 - .5) < .26; pal = np.array([(.10, .60, .22), (.75, .42, .08), (.55, .55, .50), (.70, .08, .04)]); E[con & dot & (h_ < .55)] = pal[(h_[con & dot & (h_ < .55)] * 7.27).astype(int) % 4] * .5
E[la & (Y > 4.2) & (Z < .6)] = WHITE; E[la & (Y < -6.4)] = WHITE * .8; bc = la & (Y < -1.5) & (Y > -1.9); p.alb[bc] = lin("#7A0F08"); E[bc] = np.array([1, .05, .02]) * .10; p.alb[la & (AX > 1.0)] = lin("#8A8C8E")
ins_ = main & (AX < 1.02) & (Y > -.66) & (Y < 4.6) & (Z > .84) & (Z < 2.64) & ~la & ~p.on("glass") & ~((p.on("skin")) | (p.on("frame") & (AX > .985)))
bv = tk.Bvh(d["v"], d["t"][~np.isin(d["zone"], [p.zones.index("glass"), p.zones.index("lamp")])]); ix = np.nonzero(ins_)[0]; Q, M = P[ix] + N[ix] * .004, N[ix]; L = np.zeros((len(ix), 3)); r = np.random.default_rng(5)
for c0, ext, col_, power, down, reach in (((0, .10, 2.585), (.14, .035), RED, .095, (0, 0, -1), 4), ((0, 1.30, 2.585), (.14, .035), WARM, .060, (0, 0, -1), 4), ((0, 3.53, 1.475), (.60, .0), np.array([.25, .62, .55]), .020, (0, -1, .1), 3), ((0, 2.72, 2.52), (.08, .2), np.array([.6, .75, .55]), .006, (0, 0, -1), 3)):
    for s_ in range(6):
        o = np.array(c0) + [r.uniform(-1, 1) * ext[0], r.uniform(-1, 1) * ext[1], 0]; D = o - Q; ds = np.linalg.norm(D, axis=1); D /= ds[:, None]; ndl = np.clip((D * M).sum(1), 0, 1); ldl = np.clip(-(D @ np.array(down, float)), 0, 1); go = (ndl * ldl > .002) & (ds < reach); vis = np.zeros(len(Q)); t, _, _, _ = bv.cast(Q[go], D[go], 1e9); vis[go] = t > ds[go] - .03; L += (power / 6 * ndl * ldl / np.maximum(ds, .22)**2 * vis)[:, None] * col_
amb = np.clip(p.ao_wide[ix], .25, 1) * smooth(-.9, .3, Y[ix]) * (1 - smooth(1.9, 2.8, Y[ix])); L += amb[:, None] * (RED * .4 + WARM * .6) * .0060; E[ix] += p.alb[ix] * 1.0 * L * 3.0
print("[heli] inside texels", len(ix), "light mean", L.mean(0).round(4), "emissive wall 95 %", np.percentile(E[ix].max(1), 95).round(4))
p.finish("heli", emit=True)

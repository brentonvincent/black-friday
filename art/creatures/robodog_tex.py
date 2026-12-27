"""Paints the robot dog: art/out/tex/robodog_a/_n/_orm/_e.png.   <helper python> -B art/creatures/robodog_tex.py <work folder> [res]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from machine_paint import *

work = sys.argv[1]; res = int(sys.argv[2]) if len(sys.argv) > 2 else 2048
p = Paint(f"{work}/robodog.npz", res, ao_rays=48 if res >= 2048 else 20, ao_radius=.13); P, N = p.P, p.N; X, Y, Z = P.T; RUST = lin("#8C2F1B")
# ---- base materials
p.base("armor", lin("#5A5E61"), .54, 0, .10, .00005); p.base("panel", lin("#3E4245"), .50, 0, .08, .00004); p.base("frame", lin("#3C3D40"), .42, .75, .12); st = p.base("steel", lin("#B4B5B8"), .24, 1, .06)
p.base("rubber", lin("#1D1D1E"), .82, 0, .15, .00008); p.base("hose", lin("#222224"), .55, 0, .10); p.base("braid", lin("#4A4541"), .62, .15, .14); p.base("glass", lin("#08090B"), .09, 0, .02); p.base("battery", lin("#6B6A55"), .58, 0, .08, .00005); p.base("accent", lin("#B4501C"), .46, 0, .08); p.base("eye", (.02, .02, .02), .25)
p.weave("braid")
brushed = noise(P[st], (40, 40, 900), 3, 5); p.rough[st] += .14 * (brushed - .5); p.alb[st] *= (.88 + .24 * brushed)[:, None]
arm = p.on("armor").astype(float); ap = p.on("armor", "panel").astype(float)

# ---- panel lines and screws on the hull (both sides) and the leg plates
def both(L): return [np.array(q) * ((1, 1, 1) if i % 2 == 0 else (-1, 1, 1)) for q in L for i in range(2)]
hull = (np.abs(X) < .125) & (Z > .53) & (Y < .37) & (Y > -.45); top = hull & (N[:, 2] > .5); side = hull & (np.abs(N[:, 0]) > .6)
A, B = [], []
for y0, y1, x in ((.140, .254, .046), (-.320, -.215, .046)):
    for sx in (1, -1): A += [(sx * x, y0, .72), (sx * x, y1, .72)]; B += [(sx * x, y1, .72), (sx * .030, y1 + .008, .72)]
def groove2(A, B, axis, where, **k):
    """Segments compared in projection along one axis, so they land on the surface wherever it is."""
    keep = p.P; q = p.P.copy(); q[:, axis] = 0; a, b = np.array(A, float), np.array(B, float); a[:, axis] = 0; b[:, axis] = 0; p.P = q; r = p.groove(a, b, where=where.astype(float), **k); p.P = keep; return r
groove2(A, B, 2, top); A, B = [], []
for y0, y1, z0, z1 in ((.150, .185, .628, .656), (-.325, -.290, .626, .654), (.292, .326, .624, .650)): c = [(0, y0, z0), (0, y1, z0), (0, y1, z1), (0, y0, z1)]; A += c; B += c[1:] + c[:1]
groove2(A, B, 0, side)
for y, z in ((.153, .6535), (.182, .6535), (.153, .6305), (.182, .6305), (-.322, .6515), (-.293, .6515), (-.322, .6285), (-.293, .6285), (.012, .652), (.012, .624), (-.100, .652), (.355, .650), (-.392, .645), (-.392, .622)):
    for sx in (1, -1): x = np.interp(z, (.606, .670), (.1165, .1135)); p.screw((sx * (x if -.36 < y < .30 else .096 if y > 0 else .100), y, z), (sx, 0, .05), .0034)
for y in (.000, .110, .140, .255, -.100, -.190, -.215, -.322):
    for sx in (1, -1): p.screw((sx * .052, y, .722 if y > .05 else .716), (0, 0, 1), .0032)
for x in np.linspace(-.09, .09, 5): p.screw((x, .470, .728), (0, 0, 1), .0030)
fr = p.on("armor") & (X > .165) & (Z < .56)
import robodog_rig as R
def leg_pt(a, b, u, w): a, b = np.array(R.J[a][1:]), np.array(R.J[b][1:]); L = np.linalg.norm(b - a); d = (b - a) / L; n = np.array([-d[1], d[0]]); n = n if n[0] > 0 else -n; return a + d * u * L + n * w
for (a, b), L in ((("thigh_f", "shank_f"), [[(.20, .040), (.44, .046)], [(.44, .046), (.72, .032)], [(.30, -.036), (.68, -.024)], [(.50, .046), (.50, -.030)]]), (("thigh_r", "shank_r"), [[(.20, .034), (.46, .044)], [(.46, .044), (.76, .030)], [(.30, -.046), (.64, -.032)], [(.52, .044), (.52, -.038)]]), (("shank_f", "foot_f"), [[(.20, .030), (.74, .020)], [(.52, .036), (.52, .0)]]), (("shank_r", "meta_r"), [[(.22, .022), (.74, .016)]])):
    groove2([(0, *leg_pt(a, b, *q[0])) for q in L], [(0, *leg_pt(a, b, *q[1])) for q in L], 0, fr & (np.abs(N[:, 0]) > .7), width=.0010)
    for u, w in ((.62, .022), (.36, -.020), (.60, -.012)): y, z = leg_pt(a, b, u, w); p.screw((.2215, y, z), (1, 0, 0), .0030)

# ---- paint: rust stripe across the hips, shoulder guards, head; stencils
def band(v, a, b, soft=.0008): return smooth(a - soft, a + soft, v) * (1 - smooth(b - soft, b + soft, v))
u = Y + np.abs(X) * .42 - (Z - .70) * .55; paint = np.zeros(len(P)); rear = (Y < -.085).astype(float) * hull
paint = np.maximum(paint, band(u, -.262, -.196) * rear); paint = np.maximum(paint, band(u, -.186, -.178) * rear)
hip = (X > .125) & (Z > .60); paint = np.maximum(paint, hip * (band(X, .188, .2085)))                                                                   # ring around the shoulder guards
head = (Y > .43) & (Z > .60); hy = Y - .10 * np.abs(X); paint = np.maximum(paint, head * band(np.abs(X), .024, .052) * (N[:, 2] > .15) * smooth(.455, .457, Y)); paint = np.maximum(paint, head * (Z > .752) * 1.0)
th = fr & (np.abs(N[:, 0]) > .7); y0, z0 = leg_pt("thigh_f", "shank_f", .58, 0); y1, z1 = leg_pt("thigh_r", "shank_r", .56, 0); paint = np.maximum(paint, th * np.maximum(band((Y - y0) * .30 - (Z - z0), -.011, .011), band((Y - y1) * -.30 - (Z - z1), -.011, .011)) * (Z > .38))
paint *= arm; worn = smooth(.30, .44, noise(P, 34, 5, 71)); p.tint(paint * worn, RUST * (.62 + .5 * noise(P, 20, 3, 72))[:, None], .52, h=.00006)
white = lin("#C9C5BA")
for sx in (1, -1):
    U = (0, sx, 0); al = p.project(text("ARU 07", size=150, stencil=8), (sx * .088, .190, .7000), U, (-sx * .7071, 0, .7071), .066, .0190, .03, .6)[:, 0]; p.tint(al * worn * arm, white, .6)
    al = p.project(text(["ASSET RECOVERY", "UNIT / VC-07"], size=90), (sx * .118, .208, .6420), U, (0, 0, 1), .052, .0145, .03, .6)[:, 0]; p.tint(al * worn * arm * .9, white, .6)
    al = p.project(text(["CAUTION", "48V 21Ah"], size=80), (sx * .142, -.158, .5862), U, (0, 0, 1), .034, .0062, .012, .6)[:, 0]; p.tint(al * .8, white, .6)
pc, ho = percent(256); al = p.project(np.dstack([pc, ho]), (0, -.245, .716), (-1, 0, 0), (0, -1, 0), .062, .062, .03, .5); w2 = smooth(.34, .46, noise(P, 60, 4, 77)); p.tint(al[:, 0] * w2 * arm, white, .62)
hz = p.on("battery") & (Z > .5775) & (Z < .5835); p.tint(hz * smooth(-.1, .1, np.sin((Y + Z) * 620)) * .9, lin("#B98A1E"), .55); p.tint(hz * smooth(-.1, .1, -np.sin((Y + Z) * 620)) * .9, (.02, .02, .02), .55)

# ---- wear, then the lamps on top
rubs = .45 * (1 - smooth(.10, .30, Z)) + .30 * smooth(.222, .232, X) + .35 * (head & (Z > .74)) + .25 * (p.on("panel") & (Z > .86)); p.chips(("armor", "panel"), .40, .0050, extra=rubs); p.chips(("battery", "accent"), .42, .0040); p.chips(("frame",), .30, .0038, (.36, .36, .36), (.09, .09, .09), extra=rubs * .6); p.scratches(("armor", "panel"), 420, seed=1); p.scratches(("armor",), 120, (.05, .16), .0008, 2, (.22, .21, .20), .4, (0, 1, .15)); p.scratches(("rubber",), 80, (.01, .04), .0008, 3, (.08, .08, .08), 0)
low = p.on("armor", "panel") & (Z < .30); big = smooth(.60, .70, noise(P, 48, 4, 81)) * low * .6; p.tint(big, (.16, .15, .14), .5, .4)
p.rust(("steel", "frame"), .30); p.streaks(("armor", "panel", "battery"), .35); p.cavity(.60); p.dust(.62, low=.34, up=.45)
gl = p.on("glass"); p.rough[gl] = np.clip(.07 + .25 * smooth(.55, .8, noise(P[gl], 60, 4, 91)) + .05 * noise(P[gl], 400, 2, 92), 0, 1); p.metal[gl] = 0
e = p.on("eye"); hd = Y > .40; bar = e & hd; seg = .74 + .26 * smooth(-.2, .5, np.cos(X * 2 * np.pi / .0072)); hot = .55 + .45 * np.exp(-(X / .055)**2) + .25 * np.exp(-((np.abs(X) - .098) / .016)**2); p.emit[bar] = (seg * hot)[bar, None]; p.emit[e & ~hd] = .55
zc = .668 + (.666 - .668) * 1.12; vis = gl & (Y > .50) & (Z > .640); d = np.abs(Z - zc) - .0062; p.emit[vis] = (np.clip(.022 * np.exp(-np.maximum(d, 0) / .0034), 0, 1) * hot)[vis, None]
if __name__ == "__main__": p.finish("robodog", emit=True)

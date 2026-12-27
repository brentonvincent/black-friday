"""Paints the drone and its rotor: art/out/tex/drone_a/_n/_orm/_e.png, plus rotor_blur.   <helper python> -B art/creatures/drone_tex.py <work folder> [res]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from machine_paint import *

work = sys.argv[1]; res = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
p = Paint(f"{work}/drone.npz", res, ao_rays=48 if res >= 1024 else 20, ao_radius=.07, seed=5); P, N = p.P, p.N; X, Y, Z = P.T; RUST = lin("#8C2F1B"); rot = Y > .7
p.base("armor", lin("#5A5E61"), .54, 0, .10, .00003); p.base("panel", lin("#3E4245"), .50, 0, .08, .00003); p.base("frame", lin("#37383B"), .44, .70, .12); st = p.base("steel", lin("#A9AAAD"), .26, 1, .06); p.base("rubber", lin("#1B1B1C"), .84, 0, .15, .00005); p.base("hose", lin("#1E1E20"), .55, 0, .10)
cb = p.base("carbon", lin("#1D1E20"), .36, 0, .06); p.base("glass", lin("#07080A"), .08, 0, .02); p.base("battery", lin("#5F604C"), .60, 0, .08, .00004); p.base("accent", lin("#B4501C"), .46, 0, .08); p.base("eye", (.02, .02, .02), .22); p.base("gun", lin("#2B2C2E"), .42, .55, .10, .00002); bl = p.base("blade", lin("#18191B"), .40, 0, .06)
# carbon twill: the thread direction flips in small squares
T, B = p.mp["T"], p.mp["B"]; u, v = (P * T).sum(1) / .0021, (P * B).sum(1) / .0021; tw = ((np.floor(u) + 2 * np.floor(v)) % 4 < 2).astype(float); th = np.where(tw > 0, u % 1, v % 1); c = cb | bl; p.alb *= np.where(c, .80 + .42 * tw * (1 - np.abs(2 * th - 1) * .3), 1)[:, None]; p.rough += c * (.06 - .10 * tw); p.h += c * .000035 * (1 - np.abs(2 * th - 1))
brushed = noise(P[st], (60, 60, 900), 3, 5); p.rough[st] += .14 * (brushed - .5); p.alb[st] *= (.88 + .24 * brushed)[:, None]
arm = p.on("armor").astype(float)

# panel lines, screws, vents
def groove2(A, B, axis, where, **k):
    keep = p.P; q = p.P.copy(); q[:, axis] = 0; a, b = np.array(A, float), np.array(B, float); a[:, axis] = 0; b[:, axis] = 0; p.P = q; r = p.groove(a, b, where=where.astype(float), **k); p.P = keep; return r
top = p.on("armor") & (N[:, 2] > .5) & (np.abs(X) < .08) & (Y < .13); L = [((-.030, .022), (.030, .022)), ((.030, .022), (.030, .082)), ((.030, .082), (-.030, .082)), ((-.030, .082), (-.030, .022))]; groove2([(*a, 0) for a, b in L], [(*b, 0) for a, b in L], 2, top, width=.0008, depth=.0004)
side = p.on("armor") & (np.abs(N[:, 0]) > .6) & (np.abs(X) < .08); L = [((-.088, .200), (-.030, .200)), ((-.030, .200), (-.030, .184)), ((-.030, .184), (-.088, .184)), ((-.088, .184), (-.088, .200))]; groove2([(0, *a) for a, b in L], [(0, *b) for a, b in L], 0, side, width=.0008, depth=.0004)
sl = side & (Y > -.084) & (Y < -.034) & (Z > .187) & (Z < .197); q = smooth(.0010, .0006, np.abs((Y + .084) % .0062 - .0031)) * sl; p.h -= .0006 * q; p.alb *= (1 - .85 * q)[:, None]; p.ao *= 1 - .6 * q
for y, z in ((-.094, .1985), (-.094, .1855), (.004, .2030), (.004, .1860), (.020, .2030), (.020, .1860), (.083, .1990), (.083, .1860)):
    for sx in (1, -1): p.screw((sx * .073, y, z), (sx, 0, .05), .0021)
for y in (-.106, .003, .021, .083):
    for sx in (1, -1): p.screw((sx * .034, y, .238), (0, 0, 1), .0021)
for x in (-.036, 0, .036): p.screw((x, .124, .219), (0, .3, 1), .0019)
for y in (-.094, -.012):
    for sx in (1, -1): p.screw((sx * .012, y, .2715), (0, 0, 1), .0018)

# ---- paint: rust stripe across the tail and down the brow, white bands on the guards, stencils, the mark on top
def band(v, a, b, soft=.0004): return smooth(a - soft, a + soft, v) * (1 - smooth(b - soft, b + soft, v))
worn = smooth(.30, .44, noise(P, 70, 5, 71)); un = Y + np.abs(X) * .42 - (Z - .24) * .45; hull = arm * (np.abs(X) < .08) * (Y < .10); paint = np.maximum(band(un, -.128, -.098), band(un, -.0935, -.0895)) * hull; paint = np.maximum(paint, band(np.abs(X), .014, .026) * arm * (Y > .115) * (N[:, 2] > .3))
p.tint(paint * worn, RUST * (.62 + .5 * noise(P, 40, 3, 72))[:, None], .52, h=.00004); white = lin("#C9C5BA")
ra = np.hypot(np.abs(X) - .2, np.abs(Y) - .2); an = np.degrees(np.arctan2(np.abs(Y) - .2, np.abs(X) - .2)); g = cb & (ra > .125) & (Z > .25) & ~rot; hz = band(np.abs(an - 45), 0, 21, .25) * g; stp = smooth(-.12, .12, np.sin((an + (Z - .263) * 900) * np.pi / 7)); p.tint(hz * worn, white, .55, h=.00003); p.tint(hz * stp * worn, RUST, .55)
for sx in (1, -1):
    U = (0, sx, 0); V = (-sx * .55, 0, .835); al = p.project(text("ARU 12", size=150, stencil=8), (sx * .058, .052, .2235), U, V, .044, .0125, .02, .5)[:, 0]; p.tint(al * worn * arm, white, .6)
    al = p.project(text(["PATROL", "UNIT A-12"], size=90), (sx * .076, .052, .1945), U, (0, 0, 1), .032, .0105, .02, .6)[:, 0]; p.tint(al * worn * arm * .9, white, .6)
    al = p.project(text(["CAUTION", "22V 16Ah"], size=80), (sx * .033, -.036, .2535), U, (0, 0, 1), .028, .0085, .008, .6)[:, 0]; p.tint(al * .85 * p.on("battery"), white, .6)
al = p.project(text(["KEEP CLEAR", "OF ROTORS"], size=90), (0, .100, .2320), (-1, 0, 0), (0, -.97, .24), .040, .0105, .02, .5)[:, 0]; p.tint(al * worn * arm * .8, white, .6)
pc, ho = percent(256); al = p.project(np.dstack([pc, ho]), (0, .048, .2465), (-1, 0, 0), (0, -1, 0), .026, .026, .01, .5); p.tint(al[:, 0] * p.on("panel") * smooth(.34, .46, noise(P, 90, 4, 77)), white, .62)
hb = p.on("battery") & (Z < .2445) & (Z > .240); p.tint(hb * smooth(-.1, .1, np.sin((Y + X + Z) * 1100)) * .9, lin("#B98A1E"), .55)
am = p.on("battery") & (Z < .11) & (np.abs(N[:, 0]) > .7); al = p.project(text(["5.8 MM", "240 RDS"], size=100, stencil=6), (.056, -.029, .0660), (0, 1, 0), (0, 0, 1), .040, .0150, .01, .6)[:, 0]; p.tint(al * worn, lin("#C2A23C"), .6)
# blades: worn leading edges, a white tip each, dust smear
r = np.hypot(X, Y - 1.0); tip = band(r, .108, .1175) * bl; p.tint(tip * worn, white, .5); le = bl & (p.ed < .0016); p.rough[le] = .62; p.alb[le] *= 1.5

# ---- wear, then the lamps on top
low = smooth(.05, .0, Z); p.chips(("armor", "panel", "battery"), .36, .0026, f=180, extra=.18 + .3 * low); p.chips(("gun", "frame"), .42, .0022, (.42, .41, .40), (.09, .09, .09), f=180, extra=.15); p.chips(("accent",), .40, .0024, f=180); p.scratches(("armor", "panel", "battery"), 300, (.006, .035), .00028, 1); p.scratches(("carbon",), 160, (.004, .020), .00025, 2, (.10, .10, .10), 0); p.scratches(("gun",), 120, (.004, .020), .00025, 3)
p.rust(("steel", "frame"), .18); p.streaks(("armor", "panel", "battery"), .30, f=130); p.cavity(.60); p.dust(.50, low=.10, up=.45); soot = np.exp(-((Y - .176) / .020)**2) * np.exp(-(np.hypot(X, Z - .08) / .016)**2) * ~rot; p.tint(soot * .7, (.012, .011, .010), .80, .2)
gl = p.on("glass"); p.rough[gl] = np.clip(.06 + .22 * smooth(.55, .8, noise(P[gl], 90, 4, 91)), 0, 1); p.metal[gl] = 0
e = p.on("eye"); vis = e & (Y > .14) & ~rot & (Z > .15); seg = .74 + .26 * smooth(-.2, .5, np.cos(X * 2 * np.pi / .0046)); hot = .60 + .40 * np.exp(-(X / .024)**2); p.emit[vis] = (seg * hot)[vis, None]; p.emit[e & (Y < -.13)] = .8; p.emit[e & (Z > .25) & ~rot] = .45; lamp = e & (np.abs(X) > .15) & (Z < .2); p.emit[lamp] = (.30 + .5 * smooth(-.4, -1, N[:, 2]))[lamp, None]; p.emit[e & (Z < .07) & ~rot] = 1
halo = gl & (Y > .125) & (Z > .17) & ~rot; d = np.maximum(np.abs(Z - .194) - .0026, 0); p.emit[halo] = (np.clip(.03 * np.exp(-d / .0022), 0, 1) * hot)[halo, None]
p.finish("drone", emit=True)

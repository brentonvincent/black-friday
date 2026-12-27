"""Paints the tank: art/out/tex/tank_{a,n,orm,e}.png.   tools/room.sh 2 <helper python> -B art/vehicles/tank_tex.py <work folder> [2048]
Dark paint over the yellow of the bulldozer it once was, bare armor, welds, roller shutters, two rusty plates with the white percent sign, the green enamel of a safe, mud up to the skirts."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtex import *

work = sys.argv[1]; res = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; p = VPaint(f"{work}/tank.npz", res, ao_rays=48 if res >= 2048 else 16, ao_radius=.40, seed=33)
P, N = p.P, p.N; X, Y, Z = P.T; AX = np.abs(X); AT = {"body": 0.0, "turret": 20.0, "mantlet": 26.0, "gun": 30.0, "link": 40.0, "wheel": 44.0, "sprocket": 48.0, "fan": 52.0, "mg": 56.0}; near = {b: np.abs(Y - y - (2 if b == "gun" else 0)) < (4 if b == "body" else 2.6 if b == "gun" else 1.9) for b, y in AT.items()}; body, tur, man, gun = near["body"], near["turret"], near["mantlet"], near["gun"]; YL = Y.copy()
for b, y in AT.items(): YL[near[b]] -= y

# ------------------------------------------------------------------ materials
DARK = lin("#474B48"); skin = p.base("skin", DARK, .54, 0, .09, .00007, f=1.2); pl = p.sheet("plate", 3, .36); p.rusty("rust", 4); p.base("frame", lin("#2A2B2B"), .60, .25, .12); st = p.base("steel", lin("#8F9091"), .42, 1, .10); ru = p.base("rubber", lin("#171718"), .86, 0, .12); p.base("hose", lin("#1E1D1C"), .66, .1, .12); p.base("glass", lin("#0A0C0E"), .07); p.base("lamp", lin("#2A2A2A"), .22); p.base("panel", lin("#232526"), .60, .1, .08)
ho = p.base("hot", lin("#4A3A31"), .70, .5, .14); am = p.base("ammo", lin("#B4531C"), .52, 0, .08, .00005); bo = p.base("bollard", lin("#D9A514"), .48, 0, .06, .00004); wi = p.base("wire", lin("#A2A4A5"), .40, 1, .06); la = p.base("lag", lin("#C3C5C6"), .30, .95, .05); sa = p.base("safe", lin("#2C4237"), .34, 0, .05, .00004); cl = p.base("cloth", lin("#33404A"), .88, 0, .08); wo = p.base("wood", lin("#8D6E47"), .80, 0, .10); li = p.base("link", lin("#6A625A"), .52, .85, .12); wh = p.base("wheel", lin("#3D403E"), .62, .1, .12); gu = p.base("gun", lin("#303234"), .42, .70, .10); bore = p.base("bore", lin("#8A8780"), .45, .8, .10); sh = p.base("shutter", lin("#93989A"), .44, .85, .09); p.base("core", lin("#1F2020"), .72, .2, .12); tg = p.base("tag", lin("#E8E2CF"), .7, 0, .03)

# roller shutters: slats; wood: grain; duct lagging: crumpled foil with tape; cloth: folds and weave
q = (Z / .048) % 1; rib = np.sin(np.pi * q)**.6; s0 = sh & (np.abs(N[:, 0]) > .5); p.h[s0] += .0075 * rib[s0]; dk = smooth(.84, 1.0, np.abs(2 * q - 1)); p.alb[s0] *= (1 - .78 * dk[s0])[:, None]; p.ao = np.where(s0, p.ao * (1 - .5 * dk), p.ao)
gr = noise(P[wo], (90, 5, 90), 4, 11); p.alb[wo] *= (.55 + .75 * gr)[:, None]; p.h[wo] += .0008 * gr
f1, f2 = noise(P[la], 26, 4, 12), noise(P[la], 85, 3, 13); cr = np.abs(f1 - .5); p.h[la] += .0045 * (1 - smooth(0, .10, cr)) * .6 + .0016 * f2; p.rough[la] = .24 + .30 * f2; p.alb[la] *= (.70 + .40 * f1)[:, None]
fo = noise(P[cl], (5, 40, 40), 3, 14); p.h[cl] += .006 * fo; p.alb[cl] *= (.70 + .6 * fo)[:, None]; w = np.sin(P[cl, 0] * 900) * np.sin(np.arctan2(P[cl, 1] - 18.72, P[cl, 2] - .66) * 90); p.h[cl] += .0002 * w

# ------------------------------------------------------------------ welds along the plates, lines, bolts, casting
ed = p.ed; bead = np.exp(-((ed - .010) / .0055)**2) * (p.on("skin") | pl) * (body | tur | man); rip = noise(P, 105, 2, 21); p.h += .0024 * bead * (.45 + .9 * rip); p.alb = mix(p.alb, p.alb * .55 + A([.012, .010, .009]), bead * .55 * (rip < .5)); near_w = np.exp(-(ed / .012)**2) * pl * (body | tur); p.heat(pl & (body | tur) & (ed < .020), np.clip(.90 - ed / .022, 0, 1), 3); p.metal = np.where(near_w > .3, np.minimum(p.metal, .85), p.metal)
flat = (p.on("skin") & body & (N[:, 2] > .85) & (Z > 1.40)).astype(float); side = (p.on("skin") & body & (np.abs(N[:, 0]) > .85) & (Z > 1.0)).astype(float)
for y in (1.02, -1.28): p.line(Y - y, flat * (AX > 1.0), .008)
p.outline([(1.16, .92), (1.16, 1.34), (1.42, 1.34), (1.42, .92)], AX, Y, flat, rows=False); p.outline([(1.10, -2.95), (1.10, -2.20), (1.44, -2.20), (1.44, -2.95)], AX, Y, flat, pitch=.07, r=.008, off=.03)
for z in (1.08, 1.40): p.rivets(Z - z, Y, side * (Y > -3.05) * (Y < 1.5), 0, .11, .009, .0016)
p.outline([(-2.35, 1.12), (-2.35, 1.34), (-2.90, 1.32), (-2.90, 1.12)], Y, Z, side, pitch=.06, r=.007); p.louver(Y, Z, (-2.86, 1.14), (-2.40, 1.30), side, .040, .005)
bs = (skin & gun).astype(float); [p.line(YL - y, bs, .006) for y in (1.76, 2.16)]
lc = li & (N[:, 2] < -.5); cast = noise(P, 46, 4, 22); p.h[li] += .0010 * cast[li]

# ------------------------------------------------------------------ the bulldozer below: yellow paint where the dark coat is gone, primer, rust
OLD = lin("#C9941A"); g1, g2, g3 = noise(P, 1.4, 4, 141), noise(P, 11, 5, 142), noise(P, 55, 4, 143); steps = np.exp(-(((X - .3) / .7)**2 + ((YL - 1.2) / .35)**2)) * body + np.exp(-(((AX - 1.25) / .3)**2 + ((Y - .7) / .5)**2)) * body * (N[:, 2] > .5) + .7 * np.exp(-((YL + .3) / .35)**2) * tur * (N[:, 2] > .7)
k = smooth(.690, .735, .26 * g1 + .36 * g2 + .38 * g3 + .09 * np.clip(steps, 0, 1.2) + .17 * np.clip(1 - ed / .035, 0, 1)) * p.on("skin") * (~gun); p.alb = mix(p.alb, OLD * (.72 + .3 * g3)[:, None], k * .92); p.rough = p.rough * (1 - k) + .45 * k; p.h -= .00012 * k; ghost = p.on("skin") * (1 - k); p.alb = mix(p.alb, p.alb + (OLD - .2) * .035, ghost); stroke = noise(P, (3, 1.6, 30), 3, 145); p.rough += .10 * (stroke - .5) * ghost; p.alb *= (1 + .16 * (stroke - .5) * ghost)[:, None]
wk = smooth(.58, .66, .4 * g2 + .4 * g3 + .30 * np.clip(1 - ed / .03, 0, 1)) * wh; p.alb = mix(p.alb, OLD * .8, wk * .8)

# ------------------------------------------------------------------ marks
pc, _ = percent(512); WHITE = lin("#DEDCD2"); CHALK = lin("#C9C7BD"); keep = p.alb.copy(), p.rough.copy(), p.metal.copy(), p.h.copy()
for sd in (1, -1): p.spray(pc, (sd * 1.61, -.005, .79), (0, sd, 0), (0, 0, 1), .62, .62, WHITE, depth=.05, cosm=.3, runs=8, seed=3 + sd)
off = body & (AX > 1.5) & ~p.on("rust"); p.alb[off], p.rough[off], p.metal[off], p.h[off] = keep[0][off], keep[1][off], keep[2][off], keep[3][off]
p.spray(pc, (0, 2.40, 1.24), (-1, 0, 0), (0, -.961, .278), .80, .80, WHITE, depth=.10, cosm=.4, runs=7, seed=9, cover=.95)
for sd in (1, -1): p.spray(text(["NO REFUNDS"], size=150, stencil=9), (sd * .138, AT["gun"] + 1.95, .01), (0, sd, 0), (0, 0, 1), .46, .070, CHALK, depth=.09, cosm=.45, seed=11 + sd)
p.spray(text(["LIQ-01"], size=150, stencil=9), (.88, 19.98, .43), (0, .995, 0), (-.30, .0, .95), .46, .135, CHALK, depth=.16, cosm=.45, seed=15); p.spray(text(["KEEP BACK", "15 FT"], size=110, stencil=7), (0, -3.14, 1.20), (-1, 0, 0), (0, 0, 1), .62, .20, CHALK, depth=.06, cosm=.4, seed=17)
p.label(card(["FLOOR MODEL", "SOLD AS IS"], 512, 256, back="#E8B514", ink="#15120C", sizes=[.40, .36]), (-.60, 20.88, .36), (-.80, -.60, 0), (0, -.30, .95), .27, .135, depth=.10, cosm=.35, seed=2)
p.label(card(["FINAL SALE", "$ 4 999 999"], 420, 270, back="#F0ECDF", ink="#B3200F", sizes=[.40, .36], hole=True), (1.063, 20.28, .27), (0, 1, 0), (0, 0, 1), .128, .083, depth=.02, cosm=.3, worn=.1, seed=3)
bx = am & (N[:, 0] > .5); p.label(card(["40 KG", "DO NOT STACK"], 512, 200, back="#EDE8DA", ink="#161616", sizes=[.46, .30]), (1.45, .15, 1.60), (0, 1, 0), (0, 0, 1), .26, .10, depth=.03, seed=1); p.label(card(["CLEARANCE"], 512, 150, back="#C43A1C", ink="#F4EFE2", border=0, sizes=[.7]), (1.44, -.52, 1.575), (0, 1, 0), (0, 0, 1), .22, .065, depth=.03, seed=6)
# the safe: a thin gold line, a maker's plate, scratches around the lock
n = unit = None; sm = sa & (tur); c = P[sm].mean(0) if sm.any() else np.zeros(3)
if sm.any():
    e = p.ed; ln = smooth(.004, .0055, np.abs(e - .055) * -1 + .0095) * sm * (np.abs(N[:, 0]) > .5); p.alb = mix(p.alb, lin("#B08A3A"), ln * .8); p.metal = np.maximum(p.metal, .7 * ln)
    fr = N[sm].mean(0); fr /= np.linalg.norm(fr); U = np.cross(A([0, 0, 1.0]), fr); U /= np.linalg.norm(U); V = np.cross(fr, U); p.label(card(["NIGHT DEPOSIT"], 512, 110, back="#B49A5C", ink="#1C1810", border=4, sizes=[.7]), c + fr * .05 + V * .175, U, V, .30, .062, depth=.08, worn=.2, seed=8)
# bollards: two black bands, reflecting tape, blows
zb = bo & body; band = zb & (((Z > .88) & (Z < .98)) | ((Z > 1.10) & (Z < 1.20))); p.alb[band] = lin("#17181A"); tape = zb & (Z > 1.005) & (Z < 1.075); p.alb[tape] = lin("#D8D9D6"); p.rough[tape] = .30; can = bo & (Y < 0); p.alb[can] = lin("#B07F1C")
p.chips(("bollard",), .52, .013, (.40, .39, .37), (.12, .06, .035), f=42, extra=.34); hit = smooth(.60, .72, noise(P, (14, 14, 5), 4, 31)) * zb; p.alb = mix(p.alb, A([.035, .035, .035]), hit * .6); p.h -= .002 * hit

# ------------------------------------------------------------------ wear
fade = smooth(.2, .9, N[:, 2]) * p.on("skin"); p.alb = mix(p.alb, p.alb * 1.20 + .005, fade * .6 * (.5 + noise(P, 1.7, 3, 161))); p.rough += .07 * fade
p.chips(("skin",), .42, .012, (.42, .42, .41), (.42, .33, .12), f=46, extra=.16); p.chips(("frame", "panel", "wheel"), .46, .009, (.38, .37, .36), (.12, .11, .10), f=66, extra=.20); p.chips(("ammo",), .50, .010, (.36, .35, .33), (.10, .055, .035), f=60, extra=.30); p.chips(("safe",), .46, .008, (.40, .39, .37), (.30, .29, .27), f=60, extra=.22); p.chips(("gun",), .42, .005, f=120, extra=.18)
p.scratches(("skin",), 700, (.04, .34), .0019, 1, (.40, .33, .16), .3); p.scratches(("plate", "shutter", "safe"), 520, (.03, .34), .0013, 2, (.55, .54, .52), .9); p.scratches(("ammo", "panel"), 260, (.02, .16), .0014, 3)
p.rust(("steel", "frame", "ammo", "wire"), .34); p.rust(("plate", "shutter", "wheel"), .30); p.rust(("gun", "lag"), .10); p.streaks(("skin",), .50, f=20); p.streaks(("plate", "shutter"), .60, (.085, .040, .020), f=24); p.streaks(("skin", "ammo", "safe"), .32, (.02, .018, .016), f=54)
# polished links and teeth, oil under the coolers, soot around the exhausts and the muzzle
pol = li & (((Z < -.070)) | (Z > .07)); p.alb[pol] = mix(p.alb[pol], A([.50, .48, .46]), np.full(pol.sum(), .75)); p.rough[pol] = .28; p.metal[pol] = 1; tooth = (np.hypot(YL, Z) > .315) & near["sprocket"] & wh; p.alb[tooth] = A([.42, .41, .39]); p.metal[tooth] = 1; p.rough[tooth] = .3
oil = smooth(.55, .72, noise(P, (9, 9, 1.3), 4, 163)) * body * smooth(-1.9, -2.3, Y) * smooth(1.52, 1.40, Z) * p.on("skin", "plate", "frame"); p.alb = mix(p.alb, A([.010, .008, .006]), oil * .7); p.rough = p.rough * (1 - oil * .8) + .22 * oil * .8
ex = body * np.exp(-(((AX - 1.24) / .30)**2 + ((Y + 3.2) / .35)**2)) * smooth(1.05, 1.5, Z); p.soot(np.clip(ex * (.5 + .8 * noise(P, 7, 4, 164)) * p.on("skin", "plate", "frame", "steel", "wood"), 0, .85)); p.soot(np.clip(gun * smooth(3.7, 4.15, YL) * (.35 + .7 * noise(P, 14, 4, 165)), 0, .85)); p.heat(gu & gun & (YL > 3.44) & (YL < 3.80), np.clip((YL - 3.42) / .42, 0, .9), 5); p.soot(np.clip(tur * gu * .5, 0, .5) * smooth(.18, .30, np.abs(YL) * 0 + .3) * .6)
# mud: thrown up from the tracks, thick on wheels and skirts
low = np.where(body, smooth(1.15, .45, Z), np.where(near["wheel"] | near["sprocket"], .75, np.where(near["link"], .55, 0.0))); m1 = noise(P, 5.5, 5, 171); m2 = noise(P, 30, 4, 172); mud = np.clip(smooth(.52, .74, .42 * m1 + .28 * m2 + .42 * low) * (low > .02), 0, 1) * np.where(p.on("rust") & body, .35, 1.0) * ~(p.on("lamp") | p.on("glass")) * np.where(pol | tooth, .15, 1); p.alb = mix(p.alb, A([.062, .050, .038]) * (.7 + .6 * m2)[:, None], mud * .92); p.rough = p.rough * (1 - mud) + .80 * mud; p.metal *= 1 - mud; p.h += .0020 * mud * (.5 + m2)
spat = smooth(.70, .74, noise(P, 38, 3, 173)) * body * smooth(1.6, .9, Z); p.alb = mix(p.alb, A([.070, .056, .042]), spat * .8); p.rough = np.maximum(p.rough, .8 * spat)
p.cavity(.60); p.dust(.40, (.115, .100, .085), low=.95, up=.12); gl = p.on("glass"); p.rough[gl] = .08; p.metal[gl] = 0

# ------------------------------------------------------------------ light: headlights, tail lamps, searchlight, and the engine glowing under the coolers
E = p.emit; lm = p.on("lamp"); COLD, RED = A([.92, .97, 1.0]), A([1.0, .10, .035]); hl = lm & body & (Y > 2); rn = np.hypot(AX - 1.22, Z - 1.42); E[hl] = COLD * (.12 + .55 * np.exp(-(rn[hl] / .035)**2))[:, None]; p.alb[hl] = lin("#8A8C8E"); tl = lm & body & (Y < -2); E[tl] = RED * .5; p.alb[tl] = lin("#7A0F08"); sl = lm & tur; E[sl] = COLD * .8
core = ho & body & (Y > -3.0) & (Z > 1.45) & (Z < 1.56); rc = np.hypot(AX - .505, Y + 2.52); gl_ = noise(P, 14, 4, 181); bars = (np.abs(((X + Y) / .062) % 1 - .5) < .20) | (np.abs(((X - Y) / .062) % 1 - .5) < .10); p.alb[core] = .012; p.metal[core] = 0; E[core] = (A([1.0, .24, .045]) * (.10 + .55 * gl_[core] * smooth(.40, .10, rc[core]))[:, None]) * np.where(bars[core], .12, 1.0)[:, None]
look(p, p.zones); p.finish("tank", emit=True); smaller("tank")

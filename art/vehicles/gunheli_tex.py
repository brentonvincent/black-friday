"""Paints the attack helicopter: art/out/tex/gunheli_{a,n,orm,e}.png.   tools/room.sh 2 <helper python> -B art/vehicles/gunheli_tex.py <work folder> [2048]
Dark paint over the white and orange of the parcel service it was taken from, bare armor plates, two rusty doors with the white percent sign, orange racking for skids, soot, oil, rain."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtex import *

work = sys.argv[1]; res = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; p = VPaint(f"{work}/gunheli.npz", res, ao_rays=48 if res >= 2048 else 16, ao_radius=.34, seed=21)
P, N = p.P, p.N; X, Y, Z = P.T; AX = np.abs(X); main, mount, gun = Y < 12, (Y > 12) & (Y < 25), Y > 25; part = p.d["part"][p.mp["tri"]]; UX, UY, UZ = np.eye(3)
MOUNT, GUN = 20.0, 30.0; YL = np.where(mount, Y - MOUNT, np.where(gun, Y - GUN, Y))
ST = A([(3.36, .17, .98, .27, 1.05, 1.24, .20, 1.34), (2.84, .34, .72, .53, .93, 1.42, .43, 1.60), (2.40, .41, .62, .63, .89, 1.53, .47, 1.72), (2.06, .44, .58, .69, .88, 1.575, .56, 1.90), (1.40, .47, .55, .73, .88, 1.60, .535, 2.40), (.98, .48, .55, .74, .88, 1.61, .54, 2.45), (.28, .48, .55, .74, .88, 1.62, .54, 2.46), (-.88, .48, .56, .74, .90, 1.64, .54, 2.46), (-1.80, .40, .78, .63, 1.10, 1.76, .47, 2.46), (-2.44, .21, 1.56, .37, 1.70, 2.16, .27, 2.44)])[::-1]; col = lambda i: np.interp(Y, ST[:, 0], ST[:, i])

# ------------------------------------------------------------------ what everything is made of
DARK = lin("#43484A"); skin = p.base("skin", DARK, .50, 0, .09, .00006, f=1.4); p.sheet("plate"); p.rusty("rust"); p.base("frame", lin("#2B2D2F"), .52, .30, .10); st = p.base("steel", lin("#A3A4A6"), .36, 1, .08); p.base("rubber", lin("#161617"), .84, 0, .10); p.base("hose", lin("#1B1B1C"), .70, 0, .10); p.base("glass", lin("#0A0C0E"), .07); p.base("lamp", lin("#2A2A2A"), .22); p.base("cabin", lin("#6E6B63"), .82, 0, .06, .0001, f=4)
se = p.base("seat", lin("#3E3A2E"), .86, 0, .08); cr = p.base("crew", lin("#2C2F29"), .80, 0, .10); p.base("panel", lin("#26282A"), .55, .1, .08); en = p.base("engine", lin("#8B8A86"), .42, .95, .10); ho = p.base("hot", lin("#5B5550"), .45, .9, .10); am = p.base("ammo", lin("#B4531C"), .50, 0, .08, .00005); dr = p.base("drum", lin("#C9CACB"), .24, 1, .05); gu = p.base("gun", lin("#2C2D30"), .38, .80, .10); p.base("bore", lin("#1A1A1C"), .55, .55, .10); p.base("core", lin("#1C1D1E"), .72, .2, .12); tg = p.base("tag", lin("#A9855A"), .80, 0, .10); sh = p.base("shutter", lin("#9A9C9D"), .42, .9, .08)
for m, k in ((se, 520), (cr, 640)): q = P[m]; w = np.sin(q[:, 0] * k) * np.sin((q[:, 2] + q[:, 1]) * k); p.h[m] += .00018 * w; p.alb[m] *= (.86 + .20 * (w * .5 + .5))[:, None]
fold = noise(P[cr], (9, 9, 22), 3, 61); p.h[cr] += .004 * fold; p.alb[cr] *= (.70 + .6 * fold)[:, None]; hm = cr & (Z > 1.985); p.alb[hm] = lin("#33373A"); p.rough[hm] = .32; vis = dr & main; p.alb[vis] = lin("#0B0D10"); p.metal[vis] = 0; p.rough[vis] = .06

# ------------------------------------------------------------------ seams, rivets, hatches on the painted sheets
hull = (skin & main & (Y > -2.46)).astype(float); below = hull * (Z < 2.44) * (AX > .02); side = below * (np.abs(N[:, 0]) > .5); belly = below * (N[:, 2] < -.35); top = hull * (N[:, 2] > .8) * (Z > 2.40)
girth = np.where(N[:, 2] < -.6, AX, Z)
for y in (3.36, 2.84, 2.40, 2.06, .98, .28, -.88, -1.80, -2.44): p.rivets(Y - y, girth, below, .036, .055)
for y in (1.52, -1.34, -2.12): p.line(Y - y, below * (Z < 1.60)); p.rivets(Y - y, girth, below * (Z < 1.60), .026, .055)
for z in (col(3), col(4), col(5)): f = Z - z; p.rivets(f, Y, side * (np.abs(f) < .08), .034, .055)
for x in (.16, .33): p.line(AX - x, belly * (N[:, 2] < -.9) * (Y < 2.3)); p.rivets(AX - x, Y, belly * (N[:, 2] < -.9) * (Y < 2.3), .024, .055)
p.outline([(2.03, .95), (2.03, 1.545), (1.02, 1.575), (1.02, .95)], Y, Z, side, rows=False, w=.013, dep=.0032)
p.outline([(-1.02, 1.16), (-1.02, 1.52), (-1.52, 1.52), (-1.52, 1.16)], Y, Z, side, pitch=.05); p.outline([(2.78, 1.05), (2.78, 1.36), (2.50, 1.42), (2.50, 1.02)], Y, Z, side, rows=False); p.outline([(.88, .98), (.88, 1.22), (.42, 1.22), (.42, .98)], Y, Z, side, pitch=.045, off=.022, r=.005)
for y in (1.25, .30, -.60, -1.30): p.line(Y - y, top); p.rivets(Y - y, X, top, .026, .055)
for x in (.24, .46): p.rivets(AX - x, Y, top, 0, .06)
box = (skin & main & (Z > 2.47) & (Y > -.45)).astype(float); p.line(Y - .74, box); p.rivets(Y - .74, np.where(N[:, 2] > .6, AX, Z), box, .024, .05); p.outline([(.68, 2.58), (.68, 2.82), (.42, 2.82), (.42, 2.58)], Y, Z, box * (AX > .3), pitch=.05, off=.02, r=.005)
boom = (skin & (Y < -2.42) & (Y > -6.95) & (AX < .32) & (Z < 2.46)).astype(float); ang = np.arctan2(X, Z - 2.2) * .30
for y in (-2.42, -3.14, -3.86, -4.62, -5.38, -6.14, -6.88): p.rivets(Y - y, ang, boom, .048 if y in (-2.42, -3.86, -5.38) else .022, .042, .0055); p.line(Y - y, boom, .007)
for z in (np.interp(Y, [-6.92, -2.42], [2.29, 1.74]), np.interp(Y, [-6.92, -2.42], [2.42, 2.32])): p.rivets(Z - z, Y, boom * (np.abs(N[:, 0]) > .6), 0, .045, .0052)
fin = (skin & (Y < -5.4) & ((Z > 2.46) | (Z < 2.27) | (AX > .13))).astype(float); p.line(Y + 6.86 + (Z - 2.9) * .36, fin * (Z > 2.6) * (AX < .09), .011, .003)
for z in (2.72, 3.02, 3.32, 3.62): p.rivets(Z - z, Y, fin * (AX < .09), 0, .045, .005)
for x in (.34, .66, .92): p.rivets(AX - x, Y, fin * (Z > 2.27) * (Z < 2.40), 0, .045, .005)
wing = (skin & main & (AX > .68) & (Y > .25) & (Y < 1.0) & (Z > 1.30) & (Z < 1.56)).astype(float); p.line(Y - .47, wing, .010, .003)
for x in (.86, 1.10, 1.36, 1.56): p.rivets(AX - x, Y, wing, 0, .045, .0055)
p.louver(Y, Z, (-1.70, 1.18), (-1.60, 1.46), side); p.louver(Y, X, (-2.36, -.13), (-2.08, .13), top, .040)
# nose lamp surround, racking holes in the skids, slats of the shutters, holes in the washing machine drums, ribs of the feed chutes
rail = am & (Z < .40) & (AX > .9) & main; ry, rz = (Y / .052) % 1 - .5, (Z - .058) / .070; sidef = np.abs(N[:, 0]) > .6
for zc in (-.22, .22): d = np.hypot(ry * .052, (rz - zc) * .070) - .0075; hole = (1 - smooth(-.001, .001, d)) * rail * sidef * (Y < 1.8); p.h -= .004 * hole; p.alb *= (1 - .92 * hole)[:, None]; p.metal *= 1 - hole; p.rough = np.maximum(p.rough, .8 * hole)
q = (Z * .97 + AX * .25) / .042 % 1; rib = np.sin(np.pi * q)**.7; p.h[sh] += .006 * rib[sh]; dk = smooth(.86, 1.0, np.abs(2 * q - 1)); p.alb[sh] *= (1 - .75 * dk[sh])[:, None]; p.ao = np.where(sh, p.ao * (1 - .5 * dk), p.ao)
dm = dr & mount; th = np.arctan2(Z, X); r_ = np.hypot(X, Z); u, v = th * 24 / np.pi, (Y - MOUNT) / .0245; u2 = (u + .5 * (np.floor(v) % 2)) % 1 - .5; v2 = v % 1 - .5; hole = (1 - smooth(.24, .30, np.hypot(u2, v2))) * dm * (r_ > .14) * (np.abs(N[:, 1]) < .3) * (YL > .085) * (YL < .235); p.h -= .003 * hole; p.alb *= (1 - .96 * hole)[:, None]; p.metal *= 1 - hole; p.rough = np.maximum(p.rough, .8 * hole)
br = p.on("bore") & ((AX > .95) | mount); rb = np.sin((Z * 1.0 + Y * .9 + AX * .5) * 2 * np.pi / .026); p.h[br] += .003 * rb[br]; p.alb[br] = A([.30, .29, .27]) * (.35 + .55 * smooth(-.4, .4, rb[br]))[:, None]; p.metal[br] = .85; p.rough[br] = .42; dn = p.on("bore") & main & (Z > 2.4); p.alb[dn] = .004; p.metal[dn] = 0; p.rough[dn] = .95

# ------------------------------------------------------------------ the parcel service it came from: white paint and an orange band under the black, coming through where hands, boots and rain wear it off
old = np.where((((Z - (1.24 + .10 * Y)) > -.14) & ((Z - (1.24 + .10 * Y)) < .10))[:, None], lin("#C8551B"), lin("#C9C8C2")); band = np.where((((Z - (2.24 + .012 * (Y + 3))) > -.075) & ((Z - (2.24 + .012 * (Y + 3))) < .055))[:, None], lin("#C8551B"), lin("#C9C8C2")); old = np.where((Y < -2.44)[:, None], band, old)
g1, g2, g3 = noise(P, 1.5, 4, 141), noise(P, 13, 5, 142), noise(P, 60, 4, 143); hands = np.exp(-(((Y - 1.05) / .22)**2 + ((Z - 1.45) / .30)**2)) + np.exp(-(((Y - .33) / .20)**2 + ((Z - 1.70) / .55)**2)) + .8 * np.exp(-((Y - 3.2) / .30)**2) + .6 * smooth(.35, .0, np.abs(Y + 5.7)); k = smooth(.655, .705, .26 * g1 + .36 * g2 + .38 * g3 + .12 * np.clip(hands, 0, 1.2) + .17 * np.clip(1 - p.ed / .035, 0, 1)) * skin * main * (Z < 2.44) * (AX > .1); p.alb = mix(p.alb, old * (.72 + .3 * g3)[:, None], k * .92); p.rough = p.rough * (1 - k) + .42 * k; p.h -= .00012 * k
ghost = skin * main * (Z < 2.44) * (1 - k); p.alb = mix(p.alb, p.alb + (old - .3) * .050, ghost)                                               # and faintly through the thin coat
stroke = noise(P, (3, 1.6, 34), 3, 145); p.rough += .10 * (stroke - .5) * ghost; p.alb *= (1 + .16 * (stroke - .5) * ghost)[:, None]

# ------------------------------------------------------------------ marks: the percent sign on both doors, stencils, tags
pc, _ = percent(512); d0 = p.on("rust") & main & (Y < -.8) & (Y > -2.1); WHITE = lin("#DEDCD2")
keep = p.alb.copy(), p.rough.copy(), p.metal.copy(), p.h.copy()
for sd in (1, -1): p.spray(pc, (sd * .80, -1.42, 1.50), (0, sd, 0), (0, 0, 1), .98, .98, WHITE, depth=.35, cosm=.3, runs=9, seed=3 + sd)
off = ~p.on("rust"); p.alb[off], p.rough[off], p.metal[off], p.h[off] = keep[0][off], keep[1][off], keep[2][off], keep[3][off]
for sd in (1, -1): p.spray(text(["EVERYTHING MUST GO"], size=150, stencil=9), (sd * .20, -4.55, 2.215), (0, sd, 0), (0, 0, 1), 2.05, .150, lin("#C9C7BD"), depth=.12, cosm=.45, seed=11 + sd, cover=.9)
p.spray(text(["LIQ-02"], size=150, stencil=9), (.0, -6.72, 3.10), (0, 1, 0), (0, 0, 1), .40, .125, lin("#C9C7BD"), depth=.09, cosm=.5, seed=15); p.spray(text(["LIQ-02"], size=150, stencil=9), (.0, -6.72, 3.10), (0, -1, 0), (0, 0, 1), .40, .125, lin("#C9C7BD"), depth=.09, cosm=.5, seed=16)
p.spray(text(["NO STEP"], size=120), (1.30, .78, 1.50), (-1, 0, 0), (0, -1, 0), .30, .055, lin("#C9C7BD"), depth=.07, cosm=.5, seed=17)
bx = am & main & (Z > 1.40) & (AX > .7); p.label(card(["20 000 ROUNDS", "BULK PACK"], 512, 200, back="#EDE8DA", ink="#161616", sizes=[.46, .34]), (1.012, .55, 1.655), (0, 1, 0), (0, 0, 1), .22, .085, depth=.03, seed=1); p.label(card(["CLEARANCE", "NO RETURNS"], 512, 256, back="#E8B514", ink="#15120C", bar=(.0, "#000000"), sizes=[.48, .32]), (.70, 1.30, 1.02), (0, 1, 0), (0, 0, 1), .26, .13, depth=.10, seed=2)
strap = tg & main & (AX > .7) & (Z > 1.48) & (Z < 1.84) & (Y > .60); p.alb[strap] = lin("#C7591A") * (.8 + .3 * noise(P[strap], 300, 2, 5))[:, None]; p.rough[strap] = .75; p.h[strap] += .0006 * np.sin(P[strap, 1] * 900)
hang = tg & main & (np.abs(Y - .335) < .004) & (AX > .7); p.alb[hang] = lin("#E8E2CF"); p.label(card(["SALE", "2 FOR 1"], 300, 200, back="#F0ECDF", ink="#B3200F", sizes=[.46, .34], hole=True), (.875, .333, 1.60), (1, 0, -.21), (.21, 0, 1), .098, .063, depth=.02, cosm=.2, seed=3, worn=.1)
p.label(card(["SPIN CYCLE", "KEEP HANDS OUT"], 420, 240, back="#F1EFE8", ink="#1A3C8C", sizes=[.44, .26]), (.189 * 1.32, MOUNT - .03, .0), (0, 1, 0), (0, 0, 1), .118, .090, depth=.03, seed=4)
tb = tg & main & (Y > .5) & (AX < .6) & (Z < 1.2); p.label(card(["THIS SIDE UP", "WAREHOUSE STOCK"], 400, 260, back="#A9855A", ink="#2A2017", border=0, sizes=[.34, .20]), (-.36, .535, 1.05), (1, 0, 0), (0, 0, 1), .26, .17, depth=.05, worn=.1, seed=5)

# ------------------------------------------------------------------ engine: castings, heat, oil; exhausts blue and black
le = -(Y + .40); p.alb[en] *= (1 - .35 * smooth(.45, .6, noise(P[en], 24, 4, 151)))[:, None]; p.heat(en & (le > .44), np.clip((le - .44) / .95, 0, 1), 1); comp = en & (le < .24); p.alb[comp] = lin("#9FA3A2") * (.75 + .4 * noise(P[comp], 30, 4, 152))[:, None]; p.metal[comp] = .7; p.rough[comp] = .46; bl = en & (np.abs(le - .33) < .055); p.alb[bl] *= (.35 + .8 * (np.sin(np.arctan2(X, Z - 2.8) * 40) > 0)[bl])[:, None]
ex = np.clip((-Y - 1.55) / .62, 0, 1); p.heat(ho, np.clip(.30 + .55 * ex, 0, 1), 2); ins = ho & (((N * A([.55 * 1, -.70, .42])).sum(1) < -.25) | (ex > .97)); p.soot(ho * smooth(.80, 1.0, ex + .18 * noise(P, 12, 4, 153)) * .9)
c0 = tg & main & (Y < -.4) & (Z > 2.5); p.alb[c0] = lin("#B9B9B4"); p.rough[c0] = .35; p.metal[c0] = .2; p.label(card(["OIL FILTER", "CHANGE BY 11/27"], 300, 200, back="#1C5B2E", ink="#F2F0E6", sizes=[.4, .28]), (-.36, -.76, 2.64), (0, -1, 0), (0, 0, 1), .22, .10, depth=.05, cosm=.3, seed=7)

# ------------------------------------------------------------------ age
fade = smooth(.2, .9, N[:, 2]) * skin * main; p.alb = mix(p.alb, p.alb * 1.22 + .005, fade * .6 * (.5 + noise(P, 1.7, 3, 161))); p.rough += .07 * fade
p.chips(("skin",), .40, .011, (.42, .42, .41), (.42, .41, .39), f=48, extra=.14); p.chips(("frame", "panel"), .44, .008, (.38, .37, .36), (.12, .11, .10), f=70, extra=.20); p.chips(("ammo",), .50, .010, (.36, .35, .33), (.10, .055, .035), f=60, extra=.30); p.chips(("gun", "engine"), .42, .004, f=120, extra=.18); p.scratches(("skin",), 620, (.03, .26), .0017, 1, (.34, .34, .33), .3); p.scratches(("plate", "drum", "shutter"), 420, (.03, .30), .0011, 2, (.55, .54, .52), .9); p.scratches(("ammo", "panel"), 260, (.02, .16), .0014, 3)
p.rust(("steel", "frame", "ammo"), .30); p.rust(("plate", "shutter"), .22); p.streaks(("skin",), .45, f=22); p.streaks(("plate", "shutter"), .55, (.085, .040, .020), f=26); p.streaks(("skin", "ammo"), .30, (.02, .018, .016), f=60)
# rust that runs down from bolts and seams of the bare plates, oil below the engine, soot behind the exhausts, burnt powder around the guns
under = noise(P, (30, 30, 1.6), 4, 162); run = smooth(.58, .74, under) * (np.abs(N[:, 2]) < .5) * skin * main; near = np.clip(np.exp(-(((Y - 1.52) / .45)**2)) * (Z < 1.42) * (Z > .85), 0, 1); p.alb = mix(p.alb, A([.13, .055, .024]), run * near * .55)
oil = smooth(.55, .72, noise(P, (13, 13, 1.1), 4, 163)) * smooth(-2.3, -1.9, Y) * smooth(.2, -.3, Y) * (AX > .40) * (Z > .9) * (Z < 2.52) * main * (p.on("skin", "plate", "frame")); p.alb = mix(p.alb, A([.010, .008, .006]), oil * .75); p.rough = p.rough * (1 - oil * .8) + .22 * oil * .8
so = smooth(-1.55, -2.5, Y) * smooth(-6.9, -3.0, Y) * smooth(1.95, 2.45, Z) * (.30 + 1.1 * noise(P, (6, .8, 6), 4, 164)) * p.on("skin", "plate", "frame", "steel") * main; p.soot(np.clip(so, 0, .88)); sf = smooth(-5.6, -6.3, Y) * smooth(2.4, 2.8, Z) * (.20 + .8 * noise(P, (6, 1.2, 4), 4, 165)) * skin; p.soot(np.clip(sf, 0, .5))
pw = p.on("skin", "plate") * main * np.exp(-(((Y - 1.25) / .42)**2 + ((Z - .85) / .30)**2)) * (AX > .4); p.soot(np.clip(pw * 1.1 * (.4 + noise(P, 9, 4, 166)), 0, .8)); muz = gun * smooth(.62, .84, YL); p.soot(np.clip(muz * .75, 0, .7)); p.heat(gu & gun & (YL > .45) & (YL < .72), np.clip((YL - .45) / .5, 0, 1), 3)
p.cavity(.55); p.dust(.42, (.115, .100, .085), low=.95, up=.10); step = p.on("panel") & (Z < .95) & main; p.tint(step * smooth(.4, .7, noise(P, 9, 4, 62)) * .6, lin("#5A5244"), .85); gl = p.on("glass"); p.rough[gl] = np.clip(.05 + .18 * smooth(.55, .8, noise(P[gl], 9, 4, 63)), 0, 1); p.metal[gl] = 0

# ------------------------------------------------------------------ light: lamps, screens, the red lamp in the cabin and what it throws on the walls, the glow in the exhausts
E = p.emit; la = p.on("lamp") & main; RED, COLD = A([1.0, .10, .035]), A([.92, .97, 1.0])
bar_ = la & (Z > 2.50) & (Y > 1.25); lx, lz = (X / .063) % 1 - .5, ((Z - 2.555) / .030) % 1 - .5; led = (np.hypot(lx * .063, lz * .030) < .0115); h_ = np.sin(np.floor(X / .063) * 91.7 + np.floor((Z - 2.555) / .030) * 47.3) * 43758.5453 % 1; E[bar_ & led & (h_ > .30)] = COLD * .55; p.alb[bar_] = np.where(led[bar_, None], .5, .02)
wl = la & (AX > 1.1) & (Z > 2.3); E[wl] = A([1.0, .74, .46]) * .8; nose = la & (Y > 3.3); rn = np.hypot(AX - .12, Z - 1.165); E[nose] = COLD * (.10 + .5 * np.exp(-(rn[nose] / .03)**2))[:, None]; p.alb[nose] = lin("#8A8C8E"); sl = la & (Y > 2.4) & (Y < 3.2) & (Z < .7); E[sl] = COLD * .9; cl = la & (Y > -.45) & (Y < -.1) & (Z > 2.3); E[cl] = RED * 1.0; bc = la & (Y < -1.2) & (Z < .7); p.alb[bc] = lin("#7A0F08"); E[bc] = RED * .10; p.alb[la & (AX > 1.5)] = lin("#8A8C8E"); E[la & (Y < -7)] = COLD * .7
scr = la & (Y > 1.9) & (Y < 2.05) & (Z > 1.35); cx = np.select([X > .16, X < -.16], [.27, -.27], 0.); hw = np.where(np.abs(X) < .16, .115, .085); u, v = (X - cx) / hw, (Z - 1.475) / .069; c = np.zeros((len(P), 3)); c[:] = (.004, .012, .009); k1 = np.abs(X) < .16; rr = np.hypot(u, v * .6); c[k1 & (np.abs((rr * 3.2) % 1 - .5) < .10)] = (.05, .55, .20); c[k1 & (np.abs(np.sin(u * 5 + v * 3)) < .08)] = (.10, .40, .16); c[k1 & (np.hypot(u - .2, v + .3) < .12)] = (.95, .30, .08); k2 = X > .16; c[k2 & (np.abs(u) < .85) & (((v * 3.5) % 1) < .45) & (noise(P, (90, 1, 30), 2, 71) > .47)] = (.10, .50, .22); k3 = X < -.16; c[k3 & (np.abs(v - .2 * u) < .06)] = (.8, .8, .75); c[(np.abs(u) > .94) | (np.abs(v) > .93)] = 0; E[scr] = c[scr] * .8
inside = main & (AX < .72) & (Y > -.92) & (Y < .96) & (Z > .88) & (Z < 2.43) & ~la & (p.on("cabin", "seat", "panel", "hose", "ammo", "tag", "rubber", "steel", "frame") | (p.on("skin") & False)) & ~(p.on("frame", "steel") & (AX > .62)); cock = main & (AX < .66) & (Y > .96) & (Y < 2.36) & (Z > .9) & (Z < 2.42) & p.on("crew", "seat", "panel", "rubber", "drum", "frame") & ~la
bv = tk.Bvh(p.d["v"], p.d["t"][~np.isin(p.d["zone"], [p.zones.index("glass"), p.zones.index("lamp")])]); rg = np.random.default_rng(5)
for sel, lamps in ((inside, (((0, -.30, 2.36), (.12, .03), RED, .16, (0, 0, -1), 4), ((0, -.30, 2.36), (.12, .03), RED, .02, (0, .4, -.6), 4))), (cock, (((0, 1.95, 1.475), (.34, .0), A([.25, .62, .55]), .020, (0, -1, .15), 3), ((0, 1.2, 2.30), (.2, .1), RED, .020, (0, .1, -1), 3)))):
    ix = np.nonzero(sel)[0]; Q, M = P[ix] + N[ix] * .004, N[ix]; L = np.zeros((len(ix), 3))
    for c0_, ext, col_, power, down, reach in lamps:
        for _ in range(6):
            o = A(c0_) + [rg.uniform(-1, 1) * ext[0], rg.uniform(-1, 1) * ext[1], 0]; D = o - Q; ds = np.linalg.norm(D, axis=1); D /= ds[:, None]; ndl = np.clip((D * M).sum(1), 0, 1); ldl = np.clip(-(D @ (A(down, float) / np.linalg.norm(down))), 0, 1); go = (ndl * ldl > .002) & (ds < reach); vs = np.zeros(len(Q)); t, _, _, _ = bv.cast(Q[go], D[go], 1e9); vs[go] = t > ds[go] - .03; L += (power / 6 * ndl * ldl / np.maximum(ds, .22)**2 * vs)[:, None] * col_
    amb = np.clip(p.ao_wide[ix], .25, 1); L += amb[:, None] * (RED * .0045 if sel is inside else A([.25, .62, .55]) * .0010); E[ix] += np.maximum(p.alb[ix], .03) * L * 3.0
hotin = ho & (ex > .30) & (np.hypot(AX - np.interp(-Y, [1.58, 1.74, 1.92, 2.08], [.06, .16, .30, .43]), Z - np.interp(-Y, [1.58, 1.74, 1.92, 2.08], [2.80, 2.82, 2.89, 2.98])) < .125); p.alb[hotin] = .01; p.metal[hotin] = 0; E[hotin] = A([1.0, .22, .04]) * .22 * (1 - smooth(.55, 1.0, ex[hotin]))[:, None]; E[en & (le > 1.10)] += A([1.0, .16, .03]) * .010
look(p, p.zones); p.finish("gunheli", emit=True); smaller("gunheli")

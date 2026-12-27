"""Paints the sentry gun: art/out/tex/sentry_{a,n,orm,e}.png.   tools/room.sh 1 <helper python> -B art/vehicles/sentry_tex.py <work folder> [1024]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtex import *
work = sys.argv[1]; res = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; p = VPaint(f"{work}/sentry.npz", res, ao_rays=56, ao_radius=.055, seed=57); P, N = p.P, p.N; X, Y, Z = P.T; AX = np.abs(X); AT = {"legs": 0.0, "leg": 4.0, "foot": 6.0, "yoke": 8.0, "head": 10.0, "barrel": 12.0, "lamp": 14.0}; at = {b: np.abs(Y - y) < .9 for b, y in AT.items()}; head = at["head"]; H = AT["head"]

GREEN, ORANGE = lin("#1E5441"), lin("#DD5B22"); sh = p.base("shell", GREEN, .52, 0, .04, .00003, f=9); ac = p.base("accent", ORANGE, .46, 0, .04, .00002, f=9); fr = p.base("frame", lin("#1D1E20"), .56, .30, .06, f=9); st = p.base("steel", lin("#A9AAAC"), .30, 1, .05, f=9); ru = p.base("rubber", lin("#151516"), .86, 0, .08, f=9); gu = p.base("gun", lin("#26272A"), .36, .80, .06, f=12); le = p.base("lens", lin("#07090C"), .05, 0, .02); tg = p.base("tag", lin("#F0C21C"), .62, 0, .02, f=9); ba = p.base("batt", lin("#19191B"), .58, 0, .05, f=9); be = p.base("belt", lin("#A8743E"), .32, 1, .05, f=9); br = p.base("brass", lin("#B98A3E"), .28, 1, .05, f=9); bx = p.base("box", lin("#3E4335"), .55, .1, .06, f=7); p.base("lampbase", lin("#222325"), .45, .2, .04); la = p.base("lamp", lin("#E6E6E2"), .25)
g = noise(P, 1500, 2, 5); pl = sh | ac | ba; p.h[pl] += .000035 * g[pl]; p.rough[pl] += .08 * (g[pl] - .5)

# seams of the two halves of the housing, ribs, vents, screws, ring of the bearing
hs = (sh & head).astype(float); p.line(X, hs * (np.abs(N[:, 0]) < .5), .0018, .0005, .7)
for y in (-.198, .215): p.line(Y - H - y, hs * (np.abs(N[:, 0]) > .5), .0016, .0004)
p.louver(Y - H, Z, (.075, .012), (.150, .034), ac & head & (np.abs(N[:, 0]) > .5), .0095, .0016); bt = ba & (np.abs(N[:, 0]) > .5); q = ((Y - H) / .012) % 1; p.h -= .0009 * smooth(.30, .40, np.abs(q - .5)) * bt * (Z < .005) * (Z > -.036)
bw = bx.astype(float); p.line(np.abs(Y - H - .010) - .060, bw * (np.abs(N[:, 0]) > .5), .0022, .0007); rib = np.abs(((Z + .02) / .040) % 1 - .5); p.h += .0010 * smooth(.32, .38, rib) * bw * (np.abs(N[:, 0]) > .5) * (np.abs(Y - H - .010) < .056)
ho = gu & at["barrel"] & (Y - AT["barrel"] > .285) & (Y - AT["barrel"] < .462); th = np.arctan2(Z, X); u, v = th * 8 / (2 * np.pi), (Y - AT["barrel"] - .31) / .022; u2 = (u + .5 * (np.floor(v) % 2)) % 1 - .5; v2 = v % 1 - .5; k = (1 - smooth(.27, .33, np.hypot(u2 * .8, v2))) * ho; p.alb *= (1 - .93 * k)[:, None]; p.h -= .0010 * k; p.metal *= 1 - k; p.rough = np.maximum(p.rough, .8 * k)
nl = (np.abs(((Z * -1 - .05) / .05) % 1 - .5) < .03) & at["foot"] & st; p.alb[nl] *= .4

# prints: the name on both sides, numbers, warnings, price
W, INK = lin("#EDEBE2"), lin("#121315"); n0 = p.h.copy()
for s in (1, -1): p.label(card(["AUTO GUARD 250"], 640, 120, back="#1E5441", ink="#EDEBE2", border=0, sizes=[.72], radius=2), (.053 * s, H + .108, -.036), (0, s, 0), (0, 0, 1), .118, .022, depth=.012, worn=.15, seed=2 + s)
p.label(card(["BLOWS UP", "WHEN EMPTY"], 420, 230, back="#C22A17", ink="#F6F1E4", sizes=[.40, .34]), (.0435, H - .254, -.010), (0, 1, 0), (0, 0, 1), .066, .036, depth=.012, worn=.12, seed=5); p.label(card(["BLOWS UP", "WHEN EMPTY"], 420, 230, back="#C22A17", ink="#F6F1E4", sizes=[.40, .34]), (-.0435, H - .254, -.010), (0, -1, 0), (0, 0, 1), .066, .036, depth=.012, worn=.12, seed=6)
p.label(card(["250", "ROUNDS"], 420, 260, back="#3E4335", ink="#E8E2CF", border=0, sizes=[.56, .24]), (-.179, H + .010, -.020), (0, -1, 0), (0, 0, 1), .100, .062, depth=.010, worn=.25, seed=7)
for s in (1, -1): p.label(card(["DOORBUSTER", "$2499"], 260, 400, back="#F2C21A", ink="#141414", bar=(.20, "#C22A17"), sizes=[.16, .30], hole=True), (.062 + .001 * s, H - .190, -.062), (0, s, 0), (0, 0, 1), .060, .039, depth=.004, cosm=.3, worn=.05, seed=8)

# wear: new from the shelf, only lightly used
p.chips(("frame", "gun", "box"), .34, .0020, (.42, .42, .41), (.30, .29, .28), f=220, extra=.10); p.chips(("shell", "accent", "batt"), .26, .0016, (.42, .50, .45), (.38, .42, .40), f=240, extra=.06); p.scratches(("shell", "box", "batt"), 160, (.008, .05), .00035, 1, (.30, .36, .33), .1); p.scratches(("frame", "steel"), 160, (.008, .05), .00030, 2, (.5, .5, .5), .9)
p.soot(np.clip(at["barrel"] * smooth(.52, .60, Y - AT["barrel"]) * (.25 + .6 * noise(P, 60, 4, 21)), 0, .7)); p.heat(gu & at["barrel"] & (Y - AT["barrel"] > .478) & (Y - AT["barrel"] < .54), np.clip((Y - AT["barrel"] - .47) / .10, 0, .8), 2); p.cavity(.60); p.dust(.16, (.115, .105, .090), low=.9, up=.04)
p.rough[le] = .05; p.metal[le] = 0; E = p.emit; rl = np.hypot(X, Z - .104); eye = le & head & (AX < .020); E[eye] = A([.03, .85, .72]) * (.10 + 1.0 * np.exp(-((rl[eye] - .0105) / .0022)**2) + .9 * np.exp(-(rl[eye] / .0030)**2))[:, None]; E[le & head & (AX > .020)] = A([.5, .02, .01]) * .5
look(p, p.zones); p.finish("sentry", emit=True); smaller("sentry")

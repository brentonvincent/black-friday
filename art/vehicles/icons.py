"""Icons of the machines, traced from our own models, nose to the left like the guns:
  art/out/tex/ui/icon_{gunheli,tank,sentry}.png   white side silhouettes with thin see-through lines, 512 x 192 (the shop)
  art/vehicles/icon_shapes.py                     the same three as square shapes on a 96 x 96 grid for the display's own sheet: SQ["icon_tank"] = ... in art/ui/icons.py (role ui), rules as there: white = ink, black = holes
Machines are long and icons are small: in the square ones the helicopter's tail and the tank's gun are drawn shorter than they are.
  <helper python> -B art/vehicles/icons.py <work folder> [preview.png]      after gunheli_model.py, tank_export.py show and sentry_export.py"""
import os, re, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); work = sys.argv[1]; UI = os.path.join(HERE, "..", "out", "tex", "ui"); os.makedirs(UI, exist_ok=True)


def tris(name, bones=None):
    d = np.load(f"{work}/{name}.npz"); v, t = d["v"].astype(np.float64), d["t"]; return v[t] if bones is None else np.concatenate([v[t[(d["vb"][t[:, 0]] == [str(b) for b in d["bones"]].index(b))]] + np.array(o, float) for b, o in bones])
def bar(y0, z0, y1, z1, w, x=0.0):                           # a flat strip seen from the side
    d = np.array([y1 - y0, z1 - z0]); n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * w / 2; q = [(x, y0 + n[0], z0 + n[1]), (x, y1 + n[0], z1 + n[1]), (x, y1 - n[0], z1 - n[1]), (x, y0 - n[0], z0 - n[1])]; return np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])


def draw(T, W, H, pad, step, line, k=4, fit=None):
    """Coverage and line mask, k samples per pixel. step: how much deeper something has to lie, in meters, to get a line. line: its half width in samples."""
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); s = min((W - 2 * pad) / (hi[1] - lo[1]), (H - 2 * pad) / (hi[2] - lo[2])) * k; c = (lo + hi) / 2; u = W * k / 2 - (T[..., 1] - c[1]) * s; v = H * k / 2 - (T[..., 2] - c[2]) * s; order = np.argsort(-T[..., 0].mean(1)); depth = np.full((H * k, W * k), 1e3, np.float32)
    P = np.round(np.stack([u, v], -1) * 16).astype(np.int32)
    for i in order: cv2.fillConvexPoly(depth, P[i], float(T[i, :, 0].mean()), shift=4)
    cov = depth < 900; big = np.where(cov, depth, 1e3); far = cv2.dilate(big, np.ones((3, 3))); edge = cov & (far - depth > step) & (far < 900); n = cv2.boxFilter(edge.astype(np.float32), -1, (9, 9), normalize=False); edge &= n >= 7; r = 2 * line + 1; fat = cv2.dilate(edge.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))) > 0; return cov, fat & cov, s / k


def below(T, z): return T[T[..., 2].max(1) < z]
def flat_legs(T): T = T.copy(); m = T[..., 2].max(1) < .56; T[m, :, 0] = 0; return T      # two legs, one behind the other, are one dark shape
def shorter(T, at, by, ahead):                               # everything beyond `at` is pressed together
    T = T.copy(); y = T[..., 1]; m = y > at if ahead else y < at; y[m] = at + (y[m] - at) * by; return T


src = open(os.path.join(HERE, "gunheli_export.py")).read() + open(os.path.join(HERE, "gunheli_model.py")).read(); far = {}      # guns and mounts are built at their own places along Y: the numbers stand in the scripts
for a_, b_ in re.findall(r"^(?:\w+, )*?(MOUNT, GUN) = ([\d.]+, [\d.]+)", src, re.M): far = dict(zip(("mount", "gun"), map(float, b_.split(","))))
assert far, "where are MOUNT and GUN?"; GUN = [(b, np.array([x, .52 - far[b], .80])) for x in (1.25, -1.25) for b in ("mount", "gun")]
heli = tris("gunheli", [("body", (0, 0, 0))] + GUN); mast, tail = (0, 3.62), (-7.10, 2.95); blades = [bar(mast[0] - .2, mast[1] + .03, mast[0] + 5.4, mast[1] - .06, .10), bar(mast[0] + .2, mast[1] + .03, mast[0] - 5.4, mast[1] - .06, .10)]; fin = [bar(tail[0], tail[1], tail[0] + .75 * np.cos(a), tail[1] + .75 * np.sin(a), .13, -.4) for a in np.radians((35, 125, 215, 305))]
THINGS = {"gunheli": (np.concatenate([heli] + blades + fin), .16, 3), "tank": (below(tris("tank_icon"), 2.95), .10, 3), "sentry": (flat_legs(tris("sentry_icon")), .020, 3)}
SMALL = {"gunheli": (np.concatenate([shorter(np.concatenate([heli] + fin), -2.6, .55, False), bar(-.2, 3.70, 3.9, 3.66, .22), bar(.2, 3.70, -3.9, 3.66, .22)]), .34, 11), "tank": (shorter(below(tris("tank_icon"), 2.95), 3.3, .42, True), .42, 11), "sentry": (flat_legs(tris("sentry_icon")), .050, 11)}
show = []; out = ['"""Square shapes of the machines on the 96 x 96 grid of art/ui/icons.py, written by art/vehicles/icons.py. White = ink."""']
for n, (T, step, line) in THINGS.items():
    cov, fat, s = draw(T, 512, 192, 14, step, line); al = np.where(cov, np.where(fat, .12, 1.0), 0).astype(np.float32).reshape(192, 4, 512, 4).mean((1, 3)); a8 = np.round(al * 255).astype(np.uint8); cv2.imwrite(f"{UI}/icon_{n}.png", np.dstack([np.full_like(a8, 255)] * 3 + [a8])); show.append(cv2.resize(a8, (512, 192))); print(f"[icon] {n} {s:.0f} px per meter, coverage {al.mean():.2f}")
for n, (T, step, line) in SMALL.items():
    cov, fat, s = draw(T, 96, 96, 4, step, line, 10); m = (cov & ~fat).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5))); m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))); c, h = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); d = ""
    for q, hh in zip(c, h[0]):
        if cv2.contourArea(q) < (90 if hh[3] < 0 else 120): continue
        q = cv2.approxPolyDP(q, 2.2, True)[:, 0] / 10; d += "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "z"
    out.append(f'{n.upper()} = \'<path fill-rule="evenodd" fill="#fff" d="{d}"/>\''); print(f"[shape] {n}: {len(d)} characters")
    g = np.zeros((960, 960), np.uint8); polys = [np.round(np.array([[float(v) for v in p.split()] for p in k.split("L")]) * 10).astype(np.int32) for k in d.replace("z", "").split("M")[1:]]; cv2.fillPoly(g, polys, 255); show.append(cv2.copyMakeBorder(cv2.resize(g, (192, 192), interpolation=cv2.INTER_AREA), 0, 0, 0, 320, cv2.BORDER_CONSTANT)); small = cv2.resize(g, (32, 32), interpolation=cv2.INTER_AREA); show[-1][80:112, 230:262] = small; show[-1][60:156, 300:396] = cv2.resize(small, (96, 96), interpolation=cv2.INTER_NEAREST)
open(os.path.join(HERE, "icon_shapes.py"), "w").write("\n".join(out) + "\n")
if len(sys.argv) > 2: cv2.imwrite(sys.argv[2], np.hstack([np.vstack(show[:3]), np.vstack(show[3:])]))

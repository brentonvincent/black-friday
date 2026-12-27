"""Helpers shared by the department scripts, on top of depts_lib (which it re-exports)."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_lib import *
from mathutils import Matrix, Vector
D2R = math.pi / 180

def pic(name, lit=False, wet=False, paper=False):
    """(material, uv rectangle, size in meters) of a picture from my atlases or the store's sign atlas."""
    a = atlas()
    if name in a: s = a[name]["sheet"]; return ({"dp_ui": "dp_ui", "dp_decals": "dp_paper" if paper else "dp_decals_wet" if wet else "dp_decals", "dp_decals2": "dp_decals2_wet" if wet else "dp_decals2", "dp_cold": "dp_cold_lit" if lit else "dp_cold", "dp_trim": "dp_trim_wet" if wet else "dp_trim", "dp_lamp": "dp_lamp"}[s], cell(name), a[name]["m"] or (1, 1))
    if name in au.LOT: return ("lot_lit" if lit else "lot_mask" if paper else "lot", au.lot(name), au.lot_size(name))
    return ("sign_lit" if lit else "sign_mask" if paper else "sign", au.sign(name), au.sign_size(name))
def fit(name, w=None, h=None):
    """Width and height that keep the picture's proportions."""
    s = pic(name)[2]; return (w, w * s[1] / s[0]) if w else (h * s[0] / s[1], h)
TAG = ((.24, .022), (.76, .022), (.962, .158), (.962, .972), (.038, .972), (.038, .158)); FLAG = ((.027, .035), (.973, .035), (.973, .733), (.5, .965), (.027, .733)); PICK = ((.067, .034), (.933, .034), (.933, .727), (.5, .968), (.067, .727))
SHAPE = {"tag_hang": TAG, "tag_clearance": TAG, "flag_save": FLAG, "flag_doorbuster": FLAG, "flag_pricedrop": FLAG, "plant_tag_a": PICK, "plant_tag_b": PICK, "dc_tag_gun_a": TAG, "dc_tag_gun_b": TAG, "dc_tag_home": TAG}     # outlines (right, down): these prints are not rectangles
def cut(mb, name, x, z, y, w, h, m, r, two=False):
    """A tag or flag in its real outline: no alpha test, no extra material."""
    for sg in (1, -1) if two else (1,):
        X = lambda u: x + sg * (w / 2 - u * w); mb.poly([(X(u), y + (sg * .0006 if two else 0), z + h - v * h) for u, v in SHAPE[name]], (0, sg, 0), m, uv=lambda p: (r[0] + (r[2] - r[0]) * (.5 + sg * (x - p.x) / w), r[1] + (r[3] - r[1]) * (p.z - z) / h))
def front(mb, name, x, z, y, w=None, h=None, lit=False, wet=False, paper=False, two=False, mat=None, rect=None):
    """Flat picture facing +Y, centered on x, bottom at z."""
    m, r, s = pic(name, lit, wet, paper); r = rect or r
    if w is None and h is None: w, h = s
    elif h is None: h = w * s[1] / s[0]
    elif w is None: w = h * s[0] / s[1]
    if name in SHAPE and not paper and rect is None: cut(mb, name, x, z, y, w, h, mat or m, r, two); return
    e = .0006 if two else 0; mb.quad((x + w / 2, y + e, z), (x - w / 2, y + e, z), (x - w / 2, y + e, z + h), (x + w / 2, y + e, z + h), mat or m, rect=r)
    if two: mb.quad((x - w / 2, y - e, z), (x + w / 2, y - e, z), (x + w / 2, y - e, z + h), (x - w / 2, y - e, z + h), mat or m, rect=r)          # printed on both sides, never mirror writing
def framed(mb, x0, x1, y, z0, z1, m, r, e=.06):
    """Picture inside a frame, facing +Y. Near by it has a narrow rim of its own, so that the shade of the frame stays at the edge and does not darken the whole picture."""
    X = [x0, x0 + e, x1 - e, x1] if mb.lod == 0 else [x0, x1]; Z = [z0, z0 + e, z1 - e, z1] if mb.lod == 0 else [z0, z1]; u = lambda x: r[0] + (r[2] - r[0]) * (x1 - x) / (x1 - x0); v = lambda z: r[1] + (r[3] - r[1]) * (z - z0) / (z1 - z0)
    for a, b in zip(X, X[1:]):
        for c, d in zip(Z, Z[1:]): mb.quad((b, y, c), (a, y, c), (a, y, d), (b, y, d), m, rect=(u(b), v(c), u(a), v(d)))
def flatpic(mb, name, x, y, z, w=None, h=None, rot=0, **kw):
    """Picture lying on a surface, readable from the front (+Y side)."""
    with mb.at((x, y, z), (90, 0, 0)):
        with mb.at((0, 0, 0), (0, -rot, 0)): m, r, s = pic(name, **kw); w, h = (w, w * s[1] / s[0]) if w and not h else (h * s[0] / s[1], h) if h and not w else (w, h) if w else s; mb.quad((w / 2, 0, -h / 2), (-w / 2, 0, -h / 2), (-w / 2, 0, h / 2), (w / 2, 0, h / 2), m, rect=r)
def sidepic(mb, name, x, y, z, sg, w=None, h=None, **kw):
    """Picture on a side wall; sg = +1 faces +X, -1 faces -X; centered on y, bottom at z."""
    with mb.at((x, y, 0), (0, 0, -90 * sg)): front(mb, name, 0, z, 0, w, h, **kw)
def card(mb, name, x, y, z, w=None, h=None, tilt=12, yaw=0, stand=True):
    """Price card in an acrylic holder."""
    w, h = fit(name, w, h) if (w or h) else pic(name)[2]
    with mb.at((x, y, z), (0, 0, yaw)):
        if stand and mb.lod < 2: mb.box(-w / 2, w / 2, -.02, .02, 0, .004, "@lgray", faces="YZXx")
        with mb.at((0, 0, .003), (-tilt, 0, 0)) if False else mb.at((0, 0, .003), (tilt, 0, 0)):
            mb.box(-w / 2, w / 2, -.0025, 0, 0, h, "@m_white", faces="yZXx" if mb.lod == 0 else "y"); front(mb, name, 0, 0, .0005, w, h)
def tray(mb, x0, x1, y0, y1, z0, z1, t, mat, floor=None, zf=None, out="xXyYz"):
    """Open box with walls of thickness t: outside, rim, inside, floor (at zf, in its own material)."""
    mb.box(x0, x1, y0, y1, z0, z1, mat, faces=out); a, b, c, e = x0 + t, x1 - t, y0 + t, y1 - t; zf = z0 + t if zf is None else zf; I, O = [(a, c), (a, e), (b, e), (b, c)], [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    for i in range(4): p, q, P, Q = I[i], I[(i + 1) % 4], O[i], O[(i + 1) % 4]; mb.quad((*p, zf), (*q, zf), (*q, z1), (*p, z1), mat); mb.quad((*p, z1), (*q, z1), (*Q, z1), (*P, z1), mat)
    mb.quad((a, c, zf), (b, c, zf), (b, e, zf), (a, e, zf), floor or mat)
def ring_screws(mb, pts, r=.004, mat="@metal:steel"):
    if mb.lod == 0:
        for p, n in pts: a = Vector(p); mb.cyl(a, a + Vector(n) * r * .6, r, mat, 6, caps=(False, True))
def caster(mb, x, y, r=.05, yaw=0, mat="rubber"):
    with mb.at((x, y, 0), (0, 0, yaw)):
        if mb.lod > 1: mb.box(-.016, .016, -r, r, 0, r * 2.2, mat, faces="xXyY"); return
        mb.cyl((-.012, 0, r), (.012, 0, r), r, mat, 14, bev=.004)
        if mb.lod < 2: mb.box(-.02, -.016, -.02, .03, r * .7, r * 2.15, "@metal:zinc"); mb.box(.016, .02, -.02, .03, r * .7, r * 2.15, "@metal:zinc"); mb.box(-.03, .03, -.03, .035, r * 2.15, r * 2.15 + .006, "@metal:zinc"); mb.cyl((-.024, 0, r), (.024, 0, r), .007, "@metal:steel", 6)
def foot(mb, x, y, h=.03, r=.02, mat="@black"): mb.cyl((x, y, 0), (x, y, h), r, mat, 10, r1=r * .7)
def wire(mb, a, b, sag=.1, r=.003, mat="@black", n=10, segs=5):
    a, b = Vector(a), Vector(b); mb.tube([a.lerp(b, i / n) + Vector((0, 0, -sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], r, mat, segs)
def coil(mb, a, b, r=.006, turns=9, wr=.0016, mat="@black"):
    """Curly security cord."""
    a, b = Vector(a), Vector(b)
    if mb.lod: wire(mb, a, b, .02, .003, mat, 4, 4); return
    d = (b - a); t = d.normalized(); u = t.orthogonal().normalized(); v = t.cross(u); N = turns * 7; mb.tube([a + d * (i / N) + (u * math.cos(i / 7 * math.tau) + v * math.sin(i / 7 * math.tau)) * r + Vector((0, 0, -.05 * 4 * (i / N) * (1 - i / N))) for i in range(N + 1)], wr, mat, 4)
def slab(mb, x0, x1, y0, y1, z0, z1, mat, bev=.004, **kw): mb.box(x0, x1, y0, y1, z0, z1, mat, bev=bev, **kw)
def cardboard_box(mb, x, y, z, w, d, h, yaw=0, name=None, mat="cardboard", tape=True):
    with mb.at((x, y, z), (0, 0, yaw)):
        mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, mat, bev=.003)
        if tape and mb.lod < 2: mb.box(-w / 2 - .0006, w / 2 + .0006, -.025, .025, h, h + .0008, "@kraft", faces="Z"); mb.quad((.025, d / 2 + .0008, h - .06), (-.025, d / 2 + .0008, h - .06), (-.025, d / 2 + .0008, h), (.025, d / 2 + .0008, h), "@kraft")
        if name: front(mb, name, w * .18, h * .3, d / 2 + .001, w=min(.15, w * .5))
def box_goods(mb, name, x, y, z, yaw=0, lit=True, full=False, scale=1.0, lay=0):
    """One boxed product from my chilled goods sheet; origin bottom center."""
    f, sd, tp = (pic(f"cold_{name}_{k}", lit) for k in ("front", "side", "top")); w, h, d = (v * scale for v in atlas()[f"cold_{name}_front"]["m"])
    with mb.at((x, y, z), (lay, 0, yaw)): mb.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, f[0], bev=.002 if full and mb.lod == 0 else 0, faces="xXyYzZ" if full else "xXYZ" if mb.lod < 2 else "Y", rects={"Y": f[1], "y": f[1], "X": sd[1], "x": sd[1], "Z": tp[1], "z": tp[1]})
    return w, h, d
def wrap_goods(mb, name, kind, x, y, z, yaw=0, lit=True, full=False):
    """Round goods with a wrap label (two repeats around): tub, bottle, jug, carton."""
    m, r, s = pic("cold_" + name, lit); a0, a1 = (0, 360) if full else (-12, 192); half = (r[2] - r[0]) / 2; u = (r[0], r[1], r[2], r[3]) if full else (r[0] + half * .47, r[1], r[0] + half * 1.60, r[3]); L = mb.lod
    with mb.at((x, y, z), (0, 0, yaw)):
        R, h = s[0] / 2, s[1]
        if L == 2:                                           # one flat front, but with shoulder and neck
            y = R * .8; pl = sub(r, .0, .0, .5, 1)
            if kind == "jug": q = .064; H = .25; mb.quad((q, y, 0), (-q, y, 0), (-q, y, H * .62), (q, y, H * .62), "@milk"); mb.quad((q * .85, y + .001, .022), (-q * .85, y + .001, .022), (-q * .85, y + .001, .147), (q * .85, y + .001, .147), m, rect=pl); mb.quad((q, y, H * .62), (-q, y, H * .62), (-q * .36, y, H * .96), (q * .36, y, H * .96), "@milk"); mb.quad((q * .36, y, H * .955), (-q * .36, y, H * .955), (-q * .36, y, H * 1.03), (q * .36, y, H * 1.03), "@blue")
            else:
                t = h if kind == "tub" else h * 1.25; mb.quad((R, y, 0), (-R, y, 0), (-R, y, t), (R, y, t), m, rect=pl)
                if kind == "bottle": mb.quad((R, y, t), (-R, y, t), (-R * .38, y, t + R * 1.6), (R * .38, y, t + R * 1.6), BOT.get(name, "@water")); mb.quad((R * .40, y, t + R * 1.46), (-R * .40, y, t + R * 1.46), (-R * .40, y, t + R * 1.85), (R * .40, y, t + R * 1.85), CAP.get(name, "@white"))
            return s
        if kind == "tub":
            mb.rev([(R * .84, 0), (R * .98, h)], m, 9, a0, a1, rect=u, lo=5); mb.rev([(R * 1.04, h - .004), (R * 1.04, h + .008), (R * .96, h + .011), (0, h + .011)], "@milk", 9, a0, a1, lo=5)
        elif kind == "bottle":
            z0 = h * .25; n = getattr(mb, "gseg", 9); t = z0 + h; col = BOT.get(name, "@water"); mb.rev([(R * .94, 0), (R, z0)], col, n, a0, a1, lo=5); mb.rev([(R * 1.003, z0), (R * 1.003, t)], m, n, a0, a1, rect=u, lo=5); mb.rev([(R, t), (R * .82, t + R * .65), (R * .38, t + R * 1.35), (R * .36, t + R * 1.5)] if n > 7 else [(R, t), (R * .80, t + R * .7), (R * .36, t + R * 1.5)], col, n, a0, a1, lo=5); mb.rev([(R * .40, t + R * 1.46), (R * .40, t + R * 1.85), (0, t + R * 1.85)], CAP.get(name, "@white"), n, a0, a1, lo=5)
        elif kind == "jug":
            q = .064; H = .25; mb.box(-q, q, -q, q, 0, H * .62, "@milk", bev=.014, faces="xXyYZz" if full else "xXYZ"); front(mb, "cold_" + name, 0, .022, q + .0008, w=q * 1.7, h=.125, mat=m, rect=sub(r, 0, 0, .5, 1)); mb.rev([(q * 1.18, H * .60), (q * .95, H * .72), (q * .34, H * .93), (q * .30, H * .97)], "@milk", 8, 0, 360, lo=5, smooth=70); mb.rev([(q * .36, H * .955), (q * .36, H * 1.03), (0, H * 1.03)], "@blue", 8, 0, 360, lo=5)
            if L == 0: mb.tube(bend([(-q * .3, 0, H * .92), (-q * 1.18, 0, H * .84), (-q * 1.18, 0, H * .52), (-q * .8, 0, H * .46)], .02, 2), .010, "@milk", 6)
    return s
BOT = dict(cola="@cola", water="@water", tea="@amber", sport="@wash"); CAP = dict(cola="@red", water="@blue", tea="@lime", sport="@charcoal")
def fruit(mb, name, p, r, rot=(0, 0, 0), sq=1.0, segs=9, half=False):
    """Apple, orange, potato ...: a small ball with its own skin picture; half = only the upper part (bottom is buried)."""
    R = food(name); dent = {"apple": .16, "green_apple": .16, "onion": .05}.get(name, .02); ang = [-45, 6, 48, 90] if half else [-90, -55, -15, 25, 62, 90]
    if mb.lod == 1: segs = max(6, segs - 2); ang = [-25, 42, 90] if half else [-90, -35, 20, 65, 90]
    if mb.lod == 2: segs = 5; ang = [-20, 35, 90] if half else [-90, 0, 90]
    V = [];
    for a in ang: c, z = math.cos(a * D2R), math.sin(a * D2R); V.append((max(0, c) * r, z * r * sq - (dent * r if a >= 90 else -dent * r * .6 if a <= -90 else 0)))
    with mb.at(p, rot): n = mb.segs; mb.segs = lambda *a, **k: segs; mb.rev(V, "dp_food", segs, rect=R, vrow=[(a - ang[0]) / (90 - ang[0]) for a in ang], smooth=100); mb.segs = n
def disc(mb, name, c, r, n=(0, 1, 0), segs=22, mat=None, spin=0.0, **kw):
    """Round picture (hub, chainring, gauge): center c, facing n (seen upright)."""
    m, R, _ = pic(name, **kw); nn = Vector(n).normalized(); up = Vector((0, 0, 1)) if abs(nn.z) < .9 else Vector((0, 1, 0)); x = up.cross(nn).normalized(); y = nn.cross(x); segs = max(6, segs if mb.lod == 0 else segs // 2); c = Vector(c); V = [tuple(c + x * (math.cos(math.tau * i / segs) * r) + y * (math.sin(math.tau * i / segs) * r)) for i in range(segs)]
    U = [((R[0] + R[2]) / 2 + (R[2] - R[0]) / 2 * .985 * math.cos(math.tau * i / segs + spin) * 1, (R[1] + R[3]) / 2 + (R[3] - R[1]) / 2 * .985 * math.sin(math.tau * i / segs + spin)) for i in range(segs)]; mb.add(V, [tuple(range(segs))], [U], mat or m, 1)
def lods(fn, n=3, seed=1):
    out = []
    for i in range(n): m = MB(i, seed); fn(m); out.append(m)
    return out
def ship(name, fn, dist=(11, 27, 1e9), seed=1, **kw): return publish(name, lods(fn, seed=seed), dist=dist, **kw)

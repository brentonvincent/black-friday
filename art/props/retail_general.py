"""Lamps, signs and small fixtures used everywhere in the store.
  blender -b --factory-startup -P art/props/retail_general.py [-- lamp_highbay sign_dept_* ...]
Things that hang (lamp_highbay, sign_dept_*, sign_aisle_*) have their origin at the top; their cables run further up into the dark."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retail_lib import *
lerp = lambda a, b, t: a + (b - a) * t
T = {}
def lods(fn, n=3, seed=7):
    out = []
    for L in range(n): mb = MB(L, seed); fn(mb); out.append(mb)
    return out
def reg(name, n=3, **pk):
    def deco(f): T[name] = lambda: publish(name, lods(f, n), **{**dict(dist=(9, 22, 1e9), ao_len=.2, grime=.35, floor=.3), **pk}); return f
    return deco
def art(mb, name, x0, x1, y, z0, z1, mat="sign", back=False, **kw):
    """One atlas picture on an upright plane facing +Y (or -Y with back)."""
    r = au.sign(name)
    if back: mb.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, rect=r, **kw)
    else: mb.quad((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1), mat, rect=r, **kw)

@reg("lamp_highbay", dist=(14, 32, 1e9), ground=False, floor=0, min_ao=.45, margin=.03)
def _(mb):
    """Four tube high-bay: folded white reflector, wire guard, two chains."""
    L = mb.lod; X = .65; zb = -.18
    pts = [(-.175, zb), (-.168, zb + .058), (-.092, zb + .072), (-.080, zb + .030), (-.004, zb + .072), (.004, zb + .072), (.080, zb + .030), (.092, zb + .072), (.168, zb + .058), (.175, zb)] if L < 2 else [(-.175, zb), (-.16, zb + .066), (.16, zb + .066), (.175, zb)]
    mb.profile(pts, -X, X, "@white", smooth=20, lm="z")      # reflector seen from below
    if L < 2:                                                # housing above
        mb.box(-X, X, -.060, .060, zb + .074, zb + .118, "metal_white", bev=.006, faces="xXyYZz"); mb.profile([(.178, zb), (.172, zb + .062), (.095, zb + .077), (-.095, zb + .077), (-.172, zb + .062), (-.178, zb)], -X, X, "metal_white", smooth=20, lm="Z")
        for sx in (-1, 1): mb.poly([(sx * X, a, b) for a, b in ((-.178, zb), (.178, zb), (.172, zb + .062), (.095, zb + .077), (-.095, zb + .077), (-.172, zb + .062))], (sx, 0, 0), "metal_white"); mb.poly([(sx * (X - .002), a, b) for a, b in ((-.178, zb), (.178, zb), (.172, zb + .062), (.095, zb + .077), (-.095, zb + .077), (-.172, zb + .062))], (-sx, 0, 0), "@white")
    else: mb.box(-X, X, -.17, .17, zb + .05, zb + .11, "metal_white", faces="yYZxX")
    for y in (-.130, -.042, .042, .130):
        if L < 2:
            mb.cyl((-X + .045, y, zb + .030), (X - .045, y, zb + .030), .0125, "lamp_tube", 8, caps=(False, False), lo=4, lm="z")
            for sx in (-1, 1): mb.cyl((sx * (X - .045), y, zb + .030), (sx * (X - .012), y, zb + .030), .0135, "@metal:alu", 8, lo=4); mb.box(sx * (X - .012) - .01, sx * (X - .012) + .01, y - .016, y + .016, zb + .010, zb + .058, "@m_white", faces="xXyYz")
        else: mb.box(-X + .04, X - .04, y - .012, y + .012, zb + .018, zb + .040, "lamp_tube", faces="yYz")
    if L == 0:
        for x in np.linspace(-.52, .52, 6): mb.tube([(x, -.172, zb + .006), (x, -.166, zb - .004), (x, .166, zb - .004), (x, .172, zb + .006)], .0016, "@metal:zinc", 4)
        for y in (-.085, 0, .085): mb.tube([(-X + .06, y, zb - .005), (X - .06, y, zb - .005)], .0016, "@metal:zinc", 4)
    if L < 2:                                                # brackets; the map hangs its own chain on them at x = +-0.5, z = 0
        for sx in (-1, 1): x = sx * .50; mb.tube(bend([(x, -.045, zb + .112), (x, -.010, -.012), (x, .010, -.012), (x, .045, zb + .112)], .008, 3 if L == 0 else 1), .0034, "@metal:zinc", 5, lo=3); mb.tube([(x, .008 * math.cos(a), -.006 + .008 * math.sin(a)) for a in [k * math.tau / 8 for k in range(8)]], .0022, "@metal:zinc", 4, closed=True) if L == 0 else None

@reg("lamp_emergency", dist=(6, 16, 1e9), ground=False, floor=0, lm=False)
def _(mb):
    mb.box(-.15, .15, -.055, .008, 0, .155, "plastic_white", bev=.007, faces="xXYzZ"); L = mb.lod
    for sx in (-1, 1):
        with mb.at((sx * .075, .010, .092), (0, 0, -sx * 16)), mb.at((0, 0, 0), (-90, 0, 0)):
            mb.rev([(.020, 0), (.034, .012), (.041, .030), (.043, .040), (.038, .0405)], "plastic_white", 14, lo=6, smooth=50); mb.rev([(.038, .038), (.026, .0415), (0, .043)], "lamp_red", 14, lo=6, smooth=70)
    if L == 0: mb.box(-.020, .020, .007, .0105, .020, .034, "@m_gray", bev=.001, faces="xXYzZ"); mb.cyl((.052, .008, .028), (.052, .0115, .028), .004, "@glow:led_green", 6); mb.cyl((.068, .008, .028), (.068, .011, .028), .004, "@red", 6); mb.tube(bend([(-.12, -.030, .150), (-.12, -.030, .30), (-.12, -.050, .34), (-.12, -.052, .50)], .02, 2), .011, "@metal:zinc", 7)
@reg("exit_sign", dist=(9, 22, 1e9), ground=False, floor=0, lm=False)
def _(mb):
    mb.box(-.19, .19, -.030, .022, 0, .205, "plastic_white", bev=.006, faces="xXYzZ"); art(mb, "exit_sign", -.18, .18, .0245, .0125, .1925, "sign_lit")
    if mb.lod == 0: mb.box(-.186, .186, .022, .030, .194, .201, "plastic_white", bev=.002, faces="xXYzZ"); mb.box(-.186, .186, .022, .030, .004, .011, "plastic_white", bev=.002, faces="xXYzZ"); mb.box(-.189, -.181, .022, .030, .004, .201, "plastic_white", bev=.002, faces="xXYzZ"); mb.box(.181, .189, .022, .030, .004, .201, "plastic_white", bev=.002, faces="xXYzZ")

def hanging(name, w, h, d):
    def f(mb):
        L = mb.lod; r = mb.rng; t = d / 2; q = au.sign(name)
        mb.box(-w / 2, w / 2, -t, t, -h, 0, "@m_white", bev=0, faces="xXyYzZ", rects={"Y": q, "y": q}, mats={"Y": "sign", "y": "sign"})
        if L < 2:                                            # folded aluminum edge, eye bolts, steel cables
            for z in (-h, 0): mb.box(-w / 2 - .006, w / 2 + .006, -t - .004, t + .004, z - .009, z + .009, "@metal:alu", bev=.002 if L == 0 else 0)
            for sx in (-1, 1): mb.box(sx * w / 2 - .008, sx * w / 2 + .008, -t - .004, t + .004, -h, 0, "@metal:alu", bev=0, faces="xXyY")
        for sx in (-1, 1):
            x = sx * w * .41
            if L == 0: mb.tube([(x + .012 * math.cos(a), 0, .020 + .012 * math.sin(a)) for a in [i * math.tau / 8 for i in range(8)]], .0028, "@metal:zinc", 4, closed=True); mb.cyl((x, 0, .03), (x, 0, .058), .0042, "@metal:steel", 5)
            if L < 2: mb.tube([(x, 0, .03), (x - sx * .02, 0, 2.2)], .0022 if L == 0 else .004, "@metal:dsteel", 3)
    return f
for n in "electronics home garden toys auto apparel grocery pharmacy checkout".split(): T["sign_dept_" + n] = (lambda n: lambda: publish(n, lods(hanging(n, 1.9, 1.0, .045)), dist=(14, 34, 1e9), ground=False, floor=0, grime=.3, margin=.03))("sign_dept_" + n)
for i in range(1, 13): T[f"sign_aisle_{i}"] = (lambda n: lambda: publish(n, lods(hanging(n, 1.33, .70, .035)), dist=(12, 30, 1e9), ground=False, floor=0, grime=.3, margin=.03))(f"sign_aisle_{i}")

@reg("banner_blackfriday", dist=(12, 30, 1e9), ground=False, floor=0, margin=.03)
def _(mb):
    """Vinyl banner on a tube, slack between its cords, one lower corner curled."""
    L = mb.lod; n = [(24, 12), (12, 5), (4, 1)][L]; q = au.sign("banner_blackfriday")
    def P(u, v, s=1):
        x = 1.5 - 3.0 * u; sag = .035 * math.sin(math.pi * min(1, max(0, (u * 3) % 1))) * v; w = (1 - v); y = .012 * math.sin(u * 17 + v * 2) * (.3 + w) + .018 * math.sin(u * 7.3 + 1.2 + v * 3) * w + .05 * max(0, u - .82) / .18 * max(0, .30 - v) / .30 * 1.6 + .006 * math.sin(u * 41 + v * 9)
        return (x * (1 - .006 * w), y, .02 + 1.545 * v - sag + (.05 * max(0, u - .86) / .14 * max(0, .2 - v) / .2))
    mb.grid(*n, P, "sign_mask", rect=q, smooth=120); H = q[3] - q[1]; cut = .05; gap = (.004, .008, .016)[L]      # back print: the same rows as the front, or the two sheets would cut through each other in the coarse levels
    def B(u, v): j = min(n[1] - 1, int(v * n[1])); t = v * n[1] - j; return Vector(P(1 - u, j / n[1])).lerp(Vector(P(1 - u, (j + 1) / n[1])), t) - Vector((0, gap, 0))
    rows = [cut] + [k / n[1] for k in range(1, n[1] + 1)]; rows = [rows[0]] + [v for v in rows[1:] if v > cut + .02]      # it ends above the torn edge
    mb.grid(n[0], len(rows) - 1, lambda u, v: B(u, rows[round(v * (len(rows) - 1))]), "sign", smooth=120, lm="y", uvfn=lambda u, v: (q[0] + (q[2] - q[0]) * u, q[1] + H * rows[round(v * (len(rows) - 1))]))
    if L < 2:
        mb.cyl((-1.53, 0, 1.580), (1.53, 0, 1.580), .016, "@metal:alu", 9, lo=5)
        for i in range(13 if L == 0 else 0): x = -1.44 + i * .24; mb.tube([(x, .018 * math.cos(a), 1.572 + .024 * math.sin(a)) for a in [k * math.tau / 7 for k in range(7)]], .0025, "@paper:rope", 3, closed=True)
        for sx in (-1, 1): mb.tube([(sx * 1.45, 0, 1.59), (sx * 1.30, 0, 2.2), (sx * 1.27, 0, 3.6)], .003, "@paper:rope", 4)

@reg("poster_stand", dist=(9, 22, 1e9))
def _(mb):
    """Floor stand: weighted steel foot, post, snap frame with a poster on each side."""
    L = mb.lod; mb.extrude([(.35 * math.cos(a) * (1.0), .25 * math.sin(a)) for a in [i * math.tau / mb.segs(24, 8) for i in range(mb.segs(24, 8))]], 0, .014, "metal_dark", bev=.004 if L == 0 else 0, bottom=False); mb.cyl((0, 0, .014), (0, 0, .72), .019, "@metal:alu", 10, lo=5); mb.cyl((0, 0, .014), (0, 0, .040), .038, "metal_dark", 12, r1=.026, lo=6)
    x, z0, z1 = .345, .70, 1.69; mb.box(-x, x, -.014, .014, z0, z1, "@metal:alu", bev=.004 if L == 0 else 0, faces="xXyYzZ")
    for nm, back in (("poster_70off", False), ("poster_doors5am", True)):
        y = -.0155 if back else .0155; art(mb, nm, -.320, .320, y, z0 + .028, z1 - .028, back=back)
    if L == 0:                                               # snap frame profile
        for s in (-1, 1):
            for a, b, c, d in ((-x, x, z0, z0 + .026), (-x, x, z1 - .026, z1)): mb.box(a, b, s * .014, s * .021, c, d, "@metal:alu", bev=.002)
            for sx in (-1, 1): mb.box(sx * x, sx * (x - .026), s * .014, s * .021, z0 + .02, z1 - .02, "@metal:alu", bev=.002)
        mb.cyl((0, 0, .60), (0, .035, .60), .012, "@charcoal", 7)

@reg("wetfloor_sign", dist=(6, 16, 1e9), ao_len=.12)
def _(mb):
    """Folding plastic caution board."""
    L = mb.lod; a = math.degrees(math.atan2(.105, .60))
    for s in (1, -1):
        with mb.at((0, 0, .612), (0, 0, 0 if s > 0 else 180)), mb.at(rot=(a, 0, 0)):
            pts = [(.148, -.612), (.128, -.03), (.112, 0), (-.112, 0), (-.128, -.03), (-.148, -.612)]; t = .006; b = au.sign("wet_floor"); uv = lambda p: (lerp(b[0], b[2], .5 - p.x / .296), lerp(b[1], b[3], (p.z + .612) / .612)); cut = [(.05, -.612), (.035, -.585), (-.035, -.585), (-.05, -.612)]
            O = pts[:1] + pts[1:5] + pts[5:] + (cut[::-1] if L == 0 else []); mb.poly([(p, t, q) for p, q in O], (0, 1, 0), "sign", uv=uv); mb.poly([(p, -t, q) for p, q in O], (0, -1, 0), "@safety")
            for i in range(len(O)): p, q = O[i], O[(i + 1) % len(O)]; n = Vector((q[1] - p[1], 0, p[0] - q[0])); mid = Vector(((p[0] + q[0]) / 2, 0, (p[1] + q[1]) / 2 + .3)); mb.poly([(p[0], t, p[1]), (q[0], t, q[1]), (q[0], -t, q[1]), (p[0], -t, p[1])], n if n.dot(mid) > 0 or abs(p[1] + .612) < .03 else -n, "@safety")
    mb.box(-.06, .06, -.014, .014, .600, .622, "@safety", bev=.004)

@reg("trash_can", dist=(8, 20, 1e9), margin=.03)
def _(mb):
    """Square bin: slatted panels in a dark frame, push-flap hood, bag edge, overflow."""
    L = mb.lod; r = mb.rng; X = .235; mb.box(-X, X, -X, X, .025, .70, "@charcoal", bev=.02, faces="xXyYZ"); mb.box(-X + .02, X - .02, -X + .02, X - .02, 0, .03, "@black", faces="xXyY")
    if L < 2:
        for k in range(4):
            with mb.at(rot=(0, 0, 90 * k)):
                for i in range(5 if L == 0 else 3): n = 5 if L == 0 else 3; w = .36 / n; x = -.18 + w * (i + .5); mb.box(x - w * .42, x + w * .42, X, X + .012, .075, .655, "@evergreen", bev=.004, faces="xXYzZ")
    p = [(-.25, .70), (-.25, .76), (-.205, .885), (.205, .885), (.25, .76), (.25, .70)]
    mb.profile([(b, z) for b, z in p[::-1]], -.25, .25, "@charcoal", smooth=30, caps=True)
    for s in (1, -1):                                        # openings with swing flaps
        with mb.at(rot=(0, 0, 0 if s > 0 else 180)): mb.quad((.17, .2475, .772), (-.17, .2475, .772), (-.17, .2145, .862), (.17, .2145, .862), "@soot"); mb.quad((.165, .2495 + (.03 if s > 0 else 0), .776), (-.165, .2495 + (.03 if s > 0 else 0), .776), (-.165, .2165, .858), (.165, .2165, .858), "@evergreen", two=True); mb.quad((.06, .2505 + (.018 if s > 0 else 0), .803), (-.06, .2505 + (.018 if s > 0 else 0), .803), (-.06, .2415 + .006 * (s > 0), .826), (.06, .2415 + .006 * (s > 0), .826), "@m_white")
    if L == 0:                                               # bag edge and litter
        for k in range(4):
            with mb.at(rot=(0, 0, 90 * k)): mb.grid(9, 1, lambda u, v: (.236 - .472 * u, .238 + .010 * math.sin(u * 31 + k) * (1 - v) + .003, .655 + .05 * v + .012 * math.sin(u * 23 + k * 2) * (1 - v)), "@black", smooth=60)
        with mb.at((.02, .245, .775), (-60, 14, 8)): canp(mb)
        with mb.at((.20, .275, .0), (0, 90, 30)), mb.at((0, 0, 0)): canp(mb)
def canp(mb): u = wrap_uv("second_rate"); mb.rev([(.027, 0), (.032, .008), (.032, .112), (.027, .122)], "rt_labels", 10, rect=u, vrow=[0, .03, .96, 1], lo=5); mb.rev([(.027, .120), (0, .119)], "@metal:lid", 10); mb.rev([(0, .001), (.027, 0)], "@metal:lid", 10)

@reg("fire_ext", dist=(6, 16, 1e9), lm=False)
def _(mb):
    L = mb.lod; R = .068; mb.rev([(R - .006, .012), (R, .022), (R, .335), (R * .92, .365), (R * .62, .392), (.022, .404)], "@red", 18, smooth=50, caps=(True, False), lo=6); mb.rev([(R - .004, 0), (R + .002, .003), (R + .002, .030)], "@black", 18, lo=6); q = au.sign("fire_ext"); mb.rev([(R + .0008, .120), (R + .0008, .275)], "sign", 8, 30, 150, rect=q, lo=2)
    mb.cyl((0, 0, .400), (0, 0, .438), .017, "@metal:brass", 10, lo=5); mb.box(-.014, .014, -.030, .060, .432, .446, "@metal:dsteel", bev=.003); mb.box(-.011, .011, -.052, .070, .462, .472, "@black", bev=.003, warp=lambda p: (p[0], p[1], p[2] + max(0, p[1]) * .30)); mb.box(-.010, .010, -.055, -.028, .430, .470, "@black")
    if L < 2:
        with mb.at((.019, 0, .420), (0, 90, 0)): mb.rev([(.016, 0), (.016, .008), (.014, .011)], "@metal:brass", 10, lo=6); g = part_uv("gauge"); n = 10; mb.poly([(.014 * math.cos(i * math.tau / n), .014 * math.sin(i * math.tau / n), .0112) for i in range(n)], (0, 0, 1), "rt_trim", uv=lambda p: (lerp(g[0], g[2], .5 + p.y / .028), lerp(g[1], g[3], .5 - p.x / .028)))
        mb.tube(bend([(-.016, 0, .420), (-.055, .010, .425), (-.086, .020, .36), (-.080, .030, .18), (-.074, .035, .12)], .03, 3), .0085, "rubber", 7); mb.cyl((-.074, .035, .12), (-.073, .037, .055), .010, "@black", 8, r1=.017, lo=5); mb.rev([(R + .002, .300), (R + .002, .318)], "@metal:dsteel", 16, lo=6)
        mb.box(-.022, .022, -.080, -.066, .06, .42, "@metal:dsteel", faces="xXyYzZ", bev=.002)
    if L == 0: mb.tube([(.016 * math.cos(a), .038 + .004 * math.sin(a), .456 + .014 * math.sin(a)) for a in [i * math.tau / 10 for i in range(10)]], .0016, "@metal:steel", 4, closed=True); mb.box(.010, .013, .02, .05, .40, .45, "@yellow", bev=0)

@reg("security_cam", dist=(6, 16, 1e9), ground=False, floor=0, lm=False)
def _(mb):
    """Bullet camera on a wall arm (wall at -Y)."""
    L = mb.lod
    with mb.at((0, -.15, .055), (-90, 0, 0)): mb.rev([(.040, 0), (.040, .008), (.022, .016)], "plastic_white", 14, caps=(False, True), lo=6)
    mb.tube(bend([(0, -.135, .055), (0, -.09, .055), (0, -.055, .040), (0, -.045, .062)], .02, 3), .0095, "plastic_white", 8)
    with mb.at((0, -.05, .085), (-12, 0, 8)):
        with mb.at(rot=(-90, 0, 0)): mb.rev([(0, -.005), (.026, -.005), (.032, .004), (.032, .150), (.029, .156), (.027, .152)], "plastic_white", 16, smooth=50, lo=6); mb.rev([(.027, .1515), (0, .1515)], "@black", 14, lo=6); mb.rev([(.012, .152), (.012, .156), (.0, .159)], "@water", 10, lo=5)
        mb.box(-.036, .036, .010, .185, .031, .036, "plastic_white", bev=.002); mb.box(-.036, -.033, .010, .185, .008, .031, "plastic_white", faces="xXyYz"); mb.box(.033, .036, .010, .185, .008, .031, "plastic_white", faces="xXyYz")
        mb.cyl((.017, .151, -.010), (.017, .1535, -.010), .0035, "@glow:led_red", 6)
    if L == 0: mb.tube(bend([(0, -.052, .080), (.018, -.09, .045), (.012, -.14, .020), (.010, -.149, -.02)], .02, 3), .003, "@black", 5)

@reg("duct_run", dist=(14, 34, 1e9), ground=False, floor=0, ao_len=.3, margin=.03)
def _(mb):
    """Rectangular sheet-metal duct, 3.0 m, with flanges, cross-broken panels, a supply grille and strap hangers. Runs butt together along X."""
    L = mb.lod; Y, Z0, Z1 = .30, .02, .48; m = "metal_galv"; n = 4 if L == 0 else 1
    for i in range(n):
        x0, x1 = -1.5 + 3 / n * i, -1.5 + 3 / n * (i + 1); xm = (x0 + x1) / 2
        for a, b, c, d, nv in (((x1, Y, Z0), (x0, Y, Z0), (x0, Y, Z1), (x1, Y, Z1), (0, 1, 0)), ((x0, -Y, Z0), (x1, -Y, Z0), (x1, -Y, Z1), (x0, -Y, Z1), (0, -1, 0)), ((x0, -Y, Z1), (x1, -Y, Z1), (x1, Y, Z1), (x0, Y, Z1), (0, 0, 1)), ((x1, -Y, Z0), (x0, -Y, Z0), (x0, Y, Z0), (x1, Y, Z0), (0, 0, -1))):
            if L: mb.quad(a, b, c, d, m); continue
            ce = sum((Vector(q) for q in (a, b, c, d)), Vector()) / 4 + Vector(nv) * .012; Q = [a, b, c, d]; w = 2.0; uv = lambda p, nv=nv: ((-p[0] if nv[1] > 0 else p[0]) * w, (p[2] if nv[1] else p[1]) * w)
            for k in range(4): p, q = Q[k], Q[(k + 1) % 4]; mb.add([p, q, tuple(ce)], [(0, 1, 2)], [[uv(p), uv(q), uv(ce)]], m, 8)
    if L < 2:
        for x in (-1.5, -.75, 0, .75, 1.5) if L == 0 else (-1.5, 0, 1.5):
            w = .016 if abs(x) == 1.5 or x == 0 else .006; h = .022 if w > .01 else .012; a, b = max(-1.5, x - w), min(1.5, x + w); mb.box(a, b, Y, Y + h, Z0 - h, Z1 + h, m, faces="xXYzZ"); mb.box(a, b, -Y - h, -Y, Z0 - h, Z1 + h, m, faces="xXyzZ"); mb.box(a, b, -Y, Y, Z1, Z1 + h, m, faces="xXZ"); mb.box(a, b, -Y, Y, Z0 - h, Z0, m, faces="xXz")
        u0, u1, vm = strip_uv("louver"); mb.box(-.42, .42, Y + .004, Y + .020, .12, .34, "@m_white", bev=.004); mb.quad((.40, Y + .0208, .14), (-.40, Y + .0208, .14), (-.40, Y + .0208, .32), (.40, Y + .0208, .32), "rt_trim", rect=(u0, 0, u1, .18 * vm * 1.0))
        for x in (-.9, .9): mb.box(x - .012, x + .012, Y + .023, Y + .026, -.004, 1.4, m, faces="xXyY"); mb.box(x - .012, x + .012, -Y - .026, -Y - .023, -.004, 1.4, m, faces="xXyY"); mb.box(x - .012, x + .012, -Y - .026, Y + .026, -.006, -.003, m, faces="xXzZ")

@reg("sprinkler_run", dist=(8, 20, 1e9), ground=False, floor=0)
def _(mb):
    """Fire sprinkler branch line, 3.0 m, one pendent head. The head's deflector is at z = 0."""
    L = mb.lod; z = .13; m = "@m_red"; mb.cyl((-1.5, 0, z), (1.5, 0, z), .021, m, 10, caps=(False, False), lo=4)
    if L == 2: mb.box(-.02, .02, -.02, .02, 0, z, m, faces="xXyY"); return
    for x in (-1.46, 1.46): mb.cyl((x - .04 * (x > 0), 0, z), (x + .04 * (x < 0), 0, z), .029, m, 10, lo=6)
    mb.cyl((-.035, 0, z), (.035, 0, z), .028, m, 10, lo=6); mb.cyl((0, 0, z), (0, 0, .062), .016, m, 9, lo=5); mb.cyl((0, 0, .066), (0, 0, .050), .015, "@metal:brass", 6, lo=5); mb.cyl((0, 0, .004), (0, 0, .001), .016, "@metal:brass", 10, lo=6)
    if L == 0:
        for s in (-1, 1): mb.tube(bend([(s * .008, 0, .052), (s * .013, 0, .030), (s * .003, 0, .008)], .01, 3), .0022, "@metal:brass", 5)
        mb.cyl((0, 0, .046), (0, 0, .012), .0022, "@red", 5)
    for x in (-.85, .85): mb.tube([(x, .024 * math.cos(a), z + .026 * math.sin(a)) for a in [i * math.tau / 10 for i in range(10)]], .0035, "@metal:zinc", 4, closed=True); mb.cyl((x, 0, z + .024), (x, 0, 1.25), .0042, "@metal:zinc", 4, caps=(False, False))
if __name__ == "__main__": run(T)

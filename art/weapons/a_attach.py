"""Attachments. Red Tag: red dot (tall for long guns, low for pistols). Window Shopper: holo sight. Fine Print: 4x scope. Quiet Please: suppressor.
Cart Handle: foregrip. Self Scan: laser. Origin = the point on the gun's rail (suppressor: the shoulder behind the muzzle device).
+Y forward, +Z away from the rail. The sight line of all tall optics is 38 mm above the rail, the same as the iron sights."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
want = lambda n: ONLY is None or n in ONLY
LODS = ((1.0, 2.5), (.4, 8.0), (.12, 1e9))


def clamp(g, y0, y1, h=7.0, gaps=()):
    """Rail claw: grips the 21 mm rail below z = 0. gaps = (y, length) windows between the claws."""
    b = prism([(-13.4, -7.4), (-13.4, h - 2), (-11.4, h), (11.4, h), (13.4, h - 2), (13.4, -7.4), (9.4, -4.6), (11.2, -2.9), (8.6, -.1), (-8.6, -.1), (-11.2, -2.9), (-9.4, -4.6)], y0, y1, "Y")
    if gaps: cut(b, *[prism(fillet([(y - w / 2, -20), (y + w / 2, -20), (y + w / 2, h - 4.2, 2), (y - w / 2, h - 4.2, 2)]), -40, 40) for y, w in gaps])
    return b


def glass(g, ob): g.extra["clear_glass"] = True; g.add("body", ob, "optic", material="optic_glass")


def lever(g, y, z=-1.0, L=25, s=-1, tag="lever"):
    """Quick lever on the claw: pivot, arm, serrated thumb end; the nut sits on the other side."""
    x = s * 13.4; g.add("body", place(cyl((0, 0, -.6), 5.6, 4.6, "Z", 22, .6), (x, y, z), (s, 0, 0)), "steel_dark", tag=tag)
    arm = prism(fillet([(y - 4.6, z - 4.6, 4.4), (y + 5, z - 4.6, 2), (y + L - 7, z - 3.4, 3), (y + L, z - 4.4, 2.4), (y + L, z + 3.4, 2.4), (y + L - 8, z + 2.6, 3), (y + 5, z + 4.6, 2), (y - 4.6, z + 4.6, 4.4)]), *sorted((x + s * 1.2, x + s * 4.4))); cut(arm, *[box((x + s * 4.6, y + L - 2.2 - 2.1 * k, z), (1.5, 1.0, 20)) for k in range(4)])
    g.add("body", arm, "steel_dark", bevel=.6, seg=2, tag=tag); g.add("body", bolt((x + s * 4.0, y, z), (s, 0, 0), 5, .6, "slot"), "steel_bright", tag=tag); g.add("body", bolt((-x, y, z), (-s, 0, 0), 8.4, 3.4), "steel_dark", tag=tag)


for name, H in (("att_reddot", 38.0), ("att_reddot_low", 19.0)):
    if not want(name): continue
    g = Gun("att_reddot", tex=1024, lods=LODS) if name == "att_reddot" else Gun("att_reddot_low", tex=1024, lods=LODS); z = H
    if H > 30:
        b = clamp(g, -21, 21, 6, ((0, 9),)); join(b, prism(fillet([(-19, 5), (19, 5), (15, z - 13.5, 4), (-17, z - 13.5, 4)]), -9.5, 9.5)); cut(b, prism(fillet([(-9, 9, 3), (8, 9, 3), (6, z - 17, 3), (-8, z - 17, 3)]), -30, 30))
        g.add("body", b, "alu", bevel=.8, seg=2, tag="mount"); lever(g, -13)
    base = prism(fillet([(-23, z - 14, 2), (23, z - 14, 2), (23, z - 7, 3), (12, z - 5.8, 2), (-19.5, z - 5.8, 2), (-23, z - 9, 2)]), -14.4, 14.4)
    if H < 30: join(base, prism(rrect(0, 0, 19, 40, 2), 0, 8, "Z"))
    cut(base, prism([(-1.6, z - 12), (1.6, z - 12), (1.6, z), (-1.6, z)], -40, -17, "Y"), box2((13.6, -17, z - 12.4), (30, 4, z - 7.4)), box2((-30, -17, z - 12.4), (-13.6, 4, z - 7.4)), *[counterbore((s * 9.6, 3, z - 5.8), (0, 0, 1), 5, 1) for s in (-1, 1)])      # rear notch, side pockets, screw seats
    g.add("body", base, "alu", bevel=.8, seg=2, tag="sight", uv=1.2)
    o = fillet([(-15.4, z - 8), (15.4, z - 8), (16.6, z + 6, 3), (11.8, z + 14, 3), (-11.8, z + 14, 3), (-16.6, z + 6, 3)]); i = fillet([(-12.6, z - 5.6, 2), (12.6, z - 5.6, 2), (13.6, z + 5, 2.4), (10, z + 10.8, 2.4), (-10, z + 10.8, 2.4), (-13.6, z + 5, 2.4)])
    hood = prism(o, 9, 21.5, "Y"); cut(hood, prism(i, 0, 40, "Y")); cut(hood, prism([(4, z - 8), (15, z + 20), (0, z + 20)], -30, 30), box((0, 19, z + 14.2), (9, 1.4, 1.4)), box((0, 16.6, z + 14.2), (9, 1.4, 1.4))); g.add("body", hood, "alu", bevel=.7, seg=2, tag="hood", uv=1.25)
    glass(g, prism(fillet([(-13, z - 6, 2), (13, z - 6, 2), (14, z + 5.2, 2.4), (10.4, z + 11.2, 2.4), (-10.4, z + 11.2, 2.4), (-14, z + 5.2, 2.4)]), 16.0, 17.2, "Y"))
    em = prism(fillet([(-5.4, -14, 1), (5.4, -14, 1), (3.6, -5, 1), (-3.6, -5, 1)]), z - 7, z - 3.4, "Z"); cut(em, cyl((0, -8, z - 4.6), 1.1, 8, "Y", 12)); g.add("body", em, "polymer_smooth", bevel=.5, tag="emitter")
    for s in (-1, 1): g.add("body", bolt((s * 9.6, 3, z - 6.8), (0, 0, 1), 4.2, .5, "torx"), "steel_dark", tag="screw", share="t")
    for k, y in enumerate((-13, -2.6)): g.add("body", prism(rrect(y, z - 9.9, 8.4, 4.2, 1.4), -14.9, -13.2), "rubber", bevel=.5, tag="button"); g.text("-+"[k], (-14.9, y, z - 9.9), "L", 2.7, .10, "white", only=["button"])
    g.add("body", place(cyl((0, 0, -1), 5.2, 2.0, "Z", 24, .4), (13.4, -6.5, z - 9.9), (1, 0, 0)), "steel_dark", tag="cap"); g.groove([(-10.4, z - 9.9), (-2.6, z - 9.9)], "R", 1.0, .5, only=["cap"])
    g.text("RED TAG 1X", (-14.4, 13.6, z - 10.2), "L", 2.2, .05, "laser", only=["sight"]); g.text("VC-RT4 0318", (14.4, 13.4, z - 10.2), "R", 1.8, .05, "laser", only=["sight"]); g.label("sale", (0, -11, z - 5.8), "T", 6.4, 6.4, 8, only=["sight"]) if H > 30 else None
    g.wear((0, 16, z + 14), 22, .7); g.wear((0, -23, z - 8), 12, .5); g.wear((-15, -6, z - 10), 14, .6, "smudge")
    g.socket("eye", (0, -210, z)); g.extra.update(mid=(0, 0, z), eye=(0, -210, z), hold=dict(pos=(.07, .30, -.09))); g.finish()

if want("att_holo"):
    g = Gun("att_holo", tex=1024, lods=LODS); z = 38.0
    g.add("body", clamp(g, -44, 40, 8, ((-13, 17), (18, 17))), "alu", bevel=.8, seg=2, tag="mount"); lever(g, -33, -1, 30)
    body = prism(fillet([(-46, 7.6, 2), (43, 7.6, 2), (43, 20, 4), (37, 24, 2), (-25, 24, 3), (-46, 18.8, 3)]), -16.8, 16.8)
    cut(body, prism(rrect(0, 12.9, 28.6, 8.2, 2), -60, -44.6, "Y"), prism(fillet([(-37, 9.8, 1.6), (6, 9.8, 1.6), (6, 21.4, 1.6), (-21, 21.4, 2), (-37, 17.4, 2)]), -40, -16.1), prism(fillet([(-37, 9.8, 1.6), (34, 9.8, 1.6), (34, 21.4, 1.6), (-21, 21.4, 2), (-37, 17.4, 2)]), 16.1, 40), *[box((0, -35 + 3.2 * k, 24.4 - .25 * max(0, 10 - 3.2 * k)), (22, 1.2, 1.8)) for k in range(5)])
    g.add("body", body, "alu", bevel=.9, seg=2, tag="sight", uv=1.15)
    for x, s in ((-9.2, "\u2193"), (0, "N"), (9.2, "\u2191")): g.add("body", prism(rrect(x, 12.9, 7.8, 5.8, 1.6), -47.2, -44, "Y"), "rubber", bevel=.7, seg=2, tag="button"); g.text(s, (x, -47.2, 12.9), "K", 3.0, .12, "white", only=["button"])
    o = fillet([(-21.6, 20), (21.6, 20), (24.2, 48.6, 7), (15.6, 62, 6), (-15.6, 62, 6), (-24.2, 48.6, 7)]); i = fillet([(-16.6, 25.2, 3), (16.6, 25.2, 3), (18.0, 46.2, 4), (12.2, 54.0, 4), (-12.2, 54.0, 4), (-18.0, 46.2, 4)]); j = fillet([(-18.2, 23.6, 4), (18.2, 23.6, 4), (19.7, 46.9, 5), (13.0, 55.8, 5), (-13.0, 55.8, 5), (-19.7, 46.9, 5)])
    edge = [(-11, 20), (-9.5, 27), (-3.5, 40), (3.5, 80)]; off = lambda d: [(a + d, b) for a, b in edge] + [(-80, 80), (-80, 20)]
    hood = prism(o, -11, 38, "Y"); cut(hood, prism(j, -50, 60, "Y")); cut(hood, prism(off(0), -40, 40)); pk = fillet([(4, 30, 3), (30, 30, 3), (30, 45.5, 3), (9, 45.5, 3)])
    cut(hood, prism(pk, 22.0, 40), prism(pk, -40, -22.0), *[box((0, 9 + 5 * k, 62.4), (14, 1.8, 2)) for k in range(5)], *[counterbore((s * 24, y, 25.2), (s, 0, 0), 6.0, 2.6) for s in (-1, 1) for y in (1.5, 32)])
    g.add("body", hood, "alu", bevel=1.0, seg=2, tag="hood", uv=1.25, tone=-.1)
    for s in (-1, 1): [g.add("body", bolt((s * 20.6, y, 25.2), (s, 0, 0), 5.4, .9), "steel_dark", tag="screw", share="hs") for y in (1.5, 32)]
    sl = prism(j, -14, 36.5, "Y"); cut(sl, prism(i, -50, 60, "Y")); cut(sl, prism(off(-1.7), -40, 40)); g.add("body", sl, "polymer_smooth", bevel=.45, tag="lining", uv=1.0)
    for y in (4, 31): glass(g, prism(fillet([(-17.0, 24.8, 3), (17.0, 24.8, 3), (18.4, 46.4, 4), (12.6, 54.6, 4), (-12.6, 54.6, 4), (-18.4, 46.4, 4)]), y, y + 1.4, "Y"))
    cap = knurl_ring((0, 0, 0), 7.2, 8.6, 20, "Z", .7); cut(cap, box((0, 0, 5), (20, 1.8, 3.2))); g.add("body", place(cap, (-19.4, 26, 14.8), (-1, 0, 0), (0, .94, .34)), "steel_dark", tag="cap")
    g.label("laser", (-16.1, -20.5, 14.4), "L", 25, 7.4, 0, wear=.6, only=["sight"]); g.emboss("wordmark", (16.1, -10, 15.6), "R", 38, 7, .05, "laser", only=["sight"]); g.text("WINDOW SHOPPER 1X", (16.1, 20, 17.2), "R", 2.0, .05, "laser", only=["sight"]); g.text("SER. VC-WS-00977", (16.1, 20, 13), "R", 1.7, .05, "laser", only=["sight"])
    g.text("WINDOW", (-22.0, 18.6, 40.2), "L", 3.2, .05, "laser", only=["hood"]); g.text("SHOPPER", (-22.0, 18.2, 34.6), "L", 3.2, .05, "laser", only=["hood"]); g.text("JUST LOOKING", (22.0, 18.4, 37.4), "R", 2.4, .05, "laser", only=["hood"]); g.text("1X", (0, -20.4, 24), "T", 2.6, .10, "white", only=["sight"])
    g.wear((0, 10, 62), 30, .7); g.wear((0, -46, 20), 16, .5); g.wear((0, -47, 13), 20, .6, "smudge"); g.wear((-24, 14, 50), 22, .45); g.wear((24, 14, 50), 22, .45)
    g.socket("eye", (0, -210, z)); g.extra.update(mid=(0, 0, 36), eye=(0, -210, z), hold=dict(pos=(.07, .21, -.108))); g.finish()

if want("att_scope4"):
    g = Gun("att_scope4", tex=1024, lods=LODS); z = 38.0
    b = clamp(g, -34, 36, 7, ((1, 26),)); join(b, prism(fillet([(-32, 6), (34, 6), (27, 21, 5), (-25, 21, 5)]), -9, 9)); cut(b, prism(fillet([(-12, 8, 3), (14, 8, 3), (10, 17, 3), (-8, 17, 3)]), -40, 40)); g.add("body", b, "alu", bevel=1.0, seg=2, tag="mount"); lever(g, -25, -1, 27)
    t = lathe([(-74, 0), (-74, 17.8), (-72.6, 19.2), (-54, 19.2), (-52, 18.0), (-36, 17.6), (-30, 15.4), (30, 15.4), (40, 19.0), (71, 21.0), (72, 21.8), (77, 21.8), (78, 20.8), (78, 0)], (0, 0, z), seg=40)
    bore = [(-90, 0), (-90, 15.6), (-61, 15.6), (-60, 13.9)] + [q for y in (-54, -42, -30, -18) for q in ((y, 13.9), (y + .5, 13.0), (y + 1.7, 13.0), (y + 2.2, 13.9))] + [(31, 13.9), (41, 17.3), (60, 17.3), (60.5, 18.0), (100, 18.0), (100, 0)]      # open from end to end, ridges against stray light
    cut(t, lathe(bore, (0, 0, z), seg=40), *[tube((0, 63 + 3.4 * k, z), 30, 20.1 + .22 * k, 1.1, "Y", 40) for k in range(3)]); g.add("body", t, "alu", tag="tube", uv=1.15)
    for y0, r in ((-68, 15.8), (70, 18.2)): glass(g, lathe([(0, 0), (0, r), (1.2, r), (1.2, 0)], (0, y0, z), seg=32))
    for k, y in enumerate((-20, 18)):
        c = tube((0, y - 6, z), 18.8, 15.2, 12, seg=36, ch=.7); join(c, box((0, y, z - 17.6), (24, 12, 6)), box((20.2, y, z), (8.6, 12, 11)), box((-20.2, y, z), (8.6, 12, 11))); cut(c, cyl((0, y - 20, z), 15.2, 40, seg=36), box((0, y, z), (60, 20, 1.0)), *[counterbore((s * 21, y, z + 5.5), (0, 0, 1), 5.6, 1.6) for s in (-1, 1)])
        g.add("body", c, "alu", bevel=.6, tag="ring", tone=.1); [g.add("body", bolt((s * 21, y, z + 3.9), (0, 0, 1), 5, 1.0), "steel_dark", share="rb", tag="ring") for s in (-1, 1)]
    g.add("body", tube((0, -13, z), 17.0, 15.0, 24, seg=36, ch=.8), "alu", tag="saddle")
    for at, ax in (((0, -1, z + 16), (0, 0, 1)), ((16, -1, z), (1, 0, 0))): g.add("body", place(cyl((0, 0, -2), 9.6, 4.4, "Z", 30, .4), at, ax), "alu", tag="turret"); kr = knurl_ring((0, 0, 0), 8.8, 9.4, 26, "Z", .55); cut(kr, box((0, 0, 9.6), (14, 1.6, 1.6))); g.add("body", place(kr, tuple(np.array(at) + 2.8 * np.array(ax)), ax), "steel_dark", tag="turret", share="tk", uv=1.2)
    g.add("body", place(cyl((0, 0, -2), 8.4, 5.6, "Z", 28, .7), (-16, -1, z), (-1, 0, 0)), "alu", tag="turret"); g.groove([(-6.2, z), (4.2, z)], "L", 1.3, .6, at=(-19.6, -1, z), reach=1.5, only=["turret"])
    eb = lathe([(-78, 16.2), (-78, 18.6), (-76.6, 20.4), (-60, 20.4), (-58.6, 19.0), (-58.6, 16.2)], (0, 0, z), seg=40, closed=True); cut(eb, *[tube((0, -74.6 + 3.6 * k, z), 30, 19.4, 1.5, "Y", 40) for k in range(4)]); g.add("body", eb, "rubber", tag="cup", uv=1.1)
    g.text("FINE PRINT", (-19.6, 51, z + 2.6), "L", 3.0, .05, "laser", reach=3, only=["tube"]); g.text("4X32", (-19.6, 51, z - 1.6), "L", 2.4, .05, "laser", reach=3, only=["tube"]); g.text("READ BEFORE FIRING", (-19.6, 51, z - 5.2), "L", 1.5, .05, "laser", reach=4, only=["tube"]); g.text("VC-FP4 02216", (19.6, 51, z), "R", 2.0, .05, "laser", reach=3, only=["tube"]); g.text("UP \u2192", (0, -10.6, z + 14.4), "T", 2.0, .05, "white", reach=6, only=["saddle"])
    g.emboss("tag", (-19.6, -46, z), "L", 9, 9, .05, "laser", reach=5, only=["tube"]); g.wear((0, 76, z), 30, .7); g.wear((0, -1, z + 26), 16, .6); g.wear((20, -1, z), 14, .6); g.wear((0, -76, z), 26, .5, "smudge")
    g.socket("eye", (0, -165, z)); g.extra.update(mid=(0, 0, 38), eye=(0, -165, z), hold=dict(pos=(.07, .21, -.108))); g.finish()

if want("att_suppressor"):
    g = Gun("att_suppressor", tex=1024, lods=LODS)
    t = lathe([(0, 14.0), (0, 16.4), (1.2, 17.6), (22, 17.6), (24, 18.8), (26, 19.4), (168, 19.4), (170, 18.6), (174, 18.6), (178, 14.6), (178, 6.0), (176.4, 5.2), (150, 5.2), (150, 13.0), (60, 14.0)], (0, 0, 0), seg=40, closed=True)
    cut(t, *[rot(move(rot(prism(stadium(40, 0, 150, 0, 4.2), -1.5, 6), -90, "Y"), (0, 0, 19.6)), 60 * k + 30, "Y") for k in range(6)]); g.add("body", t, "steel_worn", tag="tube", uv=1.1); kr = knurl_ring((0, 3, 0), 18.0, 16, 28, "Y", .7); g.add("body", kr, "steel_dark", tag="collar")
    g.text("QUIET, PLEASE", (-19.4, 95, 0), "L", 5.2, .10, "laser", reach=3, only=["tube"]); g.text("QUIET, PLEASE", (19.4, 95, 0), "R", 5.2, .10, "laser", reach=3, only=["tube"]); g.text("VC-QP 60 DB LESS, HOT WHEN USED", (0, 95, 19.4), ((0, 0, 1), (0, -1, 0)), 2.4, .08, "laser", reach=3, only=["tube"])
    g.wear((0, 178, 0), 46, .9, "soot"); g.wear((0, 100, 0), 90, .35); g.wear((0, 2, 0), 24, .4, "soot"); g.wear((0, 178, 0), 26, .6)
    g.socket("muzzle", (0, 178, 0)); g.extra.update(mid=(0, 80, 0), eye=(0, -200, 40), hold=dict(pos=(.07, .7, -.08))); g.finish()

if want("att_grip"):
    g = Gun("att_grip", tex=1024, lods=LODS); b = clamp(g, -21, 21, 6); g.add("body", b, "polymer", bevel=1.0, seg=2, tag="mount"); g.add("body", place(knurl_ring((0, 0, 0), 6.6, 7, 14, "Z", .8), (13.4, 0, 0), (1, 0, 0)), "steel_dark", tag="mount"); g.add("body", bolt((-13.4, 0, 0), (-1, 0, 0), 8, 2.6), "steel_dark", tag="mount")
    wave = lambda q: .5 - .5 * math.cos(2 * math.pi * (q - 14) / 19.0) if 14 < q < 71 else 0.0                          # three finger swells
    rows = [(4, 0, 19.6, 13.0), (8, 0, 18.2, 13.0)] + [(q, .9 * wave(q), 15.4 + 1.5 * wave(q), 13.3 + .7 * wave(q)) for q in np.linspace(14, 71, 19)] + [(76, 0, 16.6, 14.3), (81, 0, 17.6, 14.8), (85, 0, 17.6, 14.8), (86.4, 0, 16.6, 13.8)]
    gr = loft([superloop((0, y, z), (0, 1, 0), (1, 0, 0), a, b, 2.6, 28) for z, y, a, b in rows]); cut(gr, prism([(-19, 83), (-10, 83), (-10, 100), (-19, 100)], -1.4, 1.4)); g.add("body", gr, "polymer", tag="grip", uv=1.15)
    cap = prism(rrect(0, 0, 24, 30, 9), 84, 90.5, "Z"); cut(cap, box((0, 0, 91), (2.6, 19, 5))); g.add("body", cap, "paint_orange", bevel=1.2, seg=2, tag="coin")
    for s, d in ((-1, "L"), (1, "R")): g.stipple([(-14, 22), (14, 22), (14, 76), (-14, 76)], d, "hexes", 3.0, .30, only=["grip"])
    g.text("INSERT COIN", (0, -9.2, 90.5), "T", 1.9, .12, "white", only=["coin"])
    g.wear((0, 0, 45), 50, .5); g.wear((0, 0, 45), 60, .6, "smudge"); g.wear((0, 0, 90), 24, .6)
    g.socket("grip_l", (0, 0, 44)); g.extra.update(mid=(0, 0, 40), eye=(0, -200, 40), hold=dict(pos=(.07, .45, -.1))); g.finish()

if want("att_laser"):
    g = Gun("att_laser", tex=1024, lods=LODS); b = clamp(g, -26, 26, 5, ((0, 14),)); g.add("body", b, "alu", bevel=.8, seg=2, tag="mount"); case = prism(fillet([(-32, 4, 2), (32, 4, 2), (32, 21, 3), (-22, 21, 3), (-32, 14, 3)]), -15.4, 15.4)
    cut(case, prism(fillet([(-24, 7, 2), (24, 7, 2), (24, 17.6, 2), (-20, 17.6, 2), (-24, 13, 2)]), -40, -14.7), prism(fillet([(-24, 7, 2), (24, 7, 2), (24, 17.6, 2), (-20, 17.6, 2), (-24, 13, 2)]), 14.7, 40), *[box((0, 12 + 3.4 * k, 21.4), (20, 1.5, 2)) for k in range(5)], prism(rrect(0, -10, 14, 18, 4), 19.6, 40, "Z")); g.add("body", case, "polymer", bevel=1.1, seg=2, tag="box", uv=1.1)
    for x, r in ((-6.4, 5.8), (7, 4.8)): g.add("body", tube((x, 30.5, 12.8), r, r - 1.9, 5, seg=24, ch=.5), "steel_dark", tag="lens"); glass(g, cyl((x, 32.6, 12.8), r - 1.7, 1, seg=20)); g.add("body", cyl((x, 31.4, 12.8), r - 1.8, .9, seg=20), "steel_bright", tag="lens")
    g.add("body", prism(rrect(0, -10, 12.6, 16.6, 3.4), 18, 22.2, "Z"), "rubber", bevel=.8, seg=2, tag="button"); g.text("ON", (0, -10, 22.2), ((0, 0, 1), (0, -1, 0)), 3.2, .15, "white", only=["button"]); lever(g, -12, -1.5, 23)
    cap = knurl_ring((0, 0, 0), 5.4, 3.4, 16, "Z", .5); cut(cap, box((0, 0, 3.6), (14, 1.5, 1.8))); g.add("body", place(cap, (8.2, -31.4, 8.4), (0, -1, 0)), "steel_dark", tag="cap")
    g.label("laser", (-14.7, 0, 12), "L", 30, 8, 0, wear=.5, only=["box"]); g.text("SELF SCAN", (14.7, -1, 13.4), "R", 3.4, .14, "white", only=["box"]); g.text("PLACE ITEM IN THE BAGGING AREA", (14.7, 0, 9.0), "R", 1.5, .1, "white", only=["box"])
    g.wear((0, 20, 21), 22, .6); g.wear((0, -10, 22), 14, .7); g.wear((0, 0, 14), 34, .4, "smudge")
    g.socket("laser", (-6.4, 36, 12.8)); g.extra.update(mid=(0, 0, 12), eye=(0, -200, 40), hold=dict(pos=(.07, .5, -.08))); g.finish()

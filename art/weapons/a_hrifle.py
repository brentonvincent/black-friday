"""Night Shift - heavy rifle from the stockroom. Worn milled steel, walnut, and a stock cut from pallet-rack uprights with their teardrop holes. The selector
is the hand of a punch clock (OFF / 1 / OT). 7.6 mm, 30 rounds in a straight box magazine, right-hand charging handle, bolt travels 86 mm."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from a_parts import *

BORE, TOP, RAKE, CANT = 72.0, 98.0, 19.0, 6.2                    # CANT: the magazine leans forward by this angle
SIGHT = TOP + RAIL_H + 38.0
g = Gun("wpn_hrifle")
g.part("bolt", (0, 60, BORE)); g.part("mag", (0, 95, 10)); g.part("magx", (0, 95, 10), socket=False); g.part("trigger", (0, 40, 32)); g.part("irons_down", (0, 0, 0), socket=False)
IR = "wpn_hrifle_irons"; g.extra["same_uv"] = [IR]; SIDES = ((-1, "L"), (1, "R")); SW, SD = "steel_worn", "steel_dark"
lean = lambda ob: rot(ob, CANT, "X", (0, 96, 40))                                # the magazine and its well share this tilt


def tear(y, z, s=1.0):
    """Teardrop hole of a pallet rack: a round top running down into a narrow slot."""
    a = [(4.4 * math.cos(math.radians(k)), 4.4 * math.sin(math.radians(k))) for k in range(-20, 201, 22)]; return [(y + s * p, z + s * (q + 2.2)) for p, q in [(1.9, -7.4), *a, (-1.9, -7.4)]]


# ------------------------------------------------------------------ receiver: a milled block, a folded lid with cooling slots
rc = prism(fillet([(-100, 42, 4), (-60, 37, 6), (-24, 28.4, 8), (18, 28, 3), (60, 28, 2), (64, 11, 3), (128, 4, 3), (134, 25, 4), (148, 40, 5), (166, 44, 3), (166, 84, 1), (-100, 84, 1)]), -15.4, 15.4)
cut(rc, box2((-10.8, -88, 60), (10.8, 150, 100)), lean(prism(rrect(0, 96, 25.4, 63, 3), -40, 70, "Z")), prism(fillet([(14, 64.5, 2.5), (102, 64.5, 2.5), (102, 100), (14, 100)]), 2, 40), prism(stadium(4.0, 79, 22, 79, 5.2), 2, 40))      # port, and the slot behind it in which the handle travels
for s, _ in SIDES:
    cut(rc, prism(fillet([(-90, 49, 3), (-26, 41, 3), (-26, 74, 3), (-90, 74, 3)]), s * 14.0, s * 30)); cut(rc, prism(fillet([(72, 20, 3), (122, 14.6, 3), (125, 50, 4), (72, 50, 4)]), s * 14.3, s * 30))
    for k in range(3): cut(rc, prism(stadium(140 + 8 * k, 56, 143 + 8 * k, 72, 1.6), s * 12, s * 30))
cut(rc, *[box((0, 131.4 + (z - 16) * .32, z), (22, 3.4, 1.8)) for z in np.arange(12, 24, 3.4)])                            # serrated front of the well
g.add("body", rc, SW, bevel=.85, tag="receiver", uv=1.1)
lid = prism(mirror2([(0, 83), (15.9, 83), (17.0, 85), (17.0, 89.5), (11.8, TOP), (0, TOP)]), -96, 152, "Y"); cut(lid, prism(mirror2([(0, 70), (14.2, 70), (14.2, 88.6), (10.4, 95.4), (0, 95.4)]), -92, 148, "Y")); cut(lid, prism(fillet([(14, 60), (102, 60), (102, 91, 3), (14, 91, 3)]), 2, 40), prism(stadium(4.0, 79, 22, 79, 5.2), 2, 40))
for s, _ in SIDES: cut(lid, *[move(rot(prism(stadium(-86 + 9 * k, 0, -81 + 9 * k, 0, 1.6), -6, 6), -s * 32, "Y"), (s * 14.6, 0, 93.8)) for k in range(6)])
g.add("body", lid, SW, bevel=.6, tag="lid", uv=1.15); g.rail("body", -74, 150, (0, 0, TOP - .4), numbers=4)
cap = prism(fillet([(-100, 41, 3), (-100, 96, 3), (-109, 94, 5), (-113, 86, 4), (-113, 50, 4), (-106, 41, 4)]), -15.0, 15.0); cut(cap, *[counterbore((s * 10.2, -113, z), (0, -1, 0), 7.6, 1.6) for s in (-1, 1) for z in (53.4,)], prism(stadium(-7, 91.6, 7, 91.6, 1.6), -114, -107, "Y")); g.add("body", cap, SD, bevel=1.0, tag="cap", uv=1.15)
for s in (-1, 1): g.add("body", bolt((s * 10.2, -111.4, 53.4), (0, -1, 0), 6.8, 1.0), SD, share="cb", tag="cap")

# ------------------------------------------------------------------ barrel, gas parts below it, brake
g.add("body", lathe([(0, 0), (0, 11), (24, 11), (28, 9.8), (330, 9.0), (331, 8.2), (384, 8.2), (384, 0)], (0, 160, BORE), seg=28), SW, tag="barrel", uv=.8); g.add("body", cyl((0, 350, 53.6), 4.6, 32, seg=16, ch=.6), "steel_bright", tag="gas", uv=.6)
gb = prism(fillet([(378, 45, 3), (402, 45, 3), (409, 60, 8), (409, 85, 3), (378, 85, 3)]), -10.6, 10.6); cut(gb, *[prism(stadium(385 + 7 * k, 60, 385 + 7 * k, 80, 1.5), s * 9.4, s * 30) for k in range(3) for s in (-1, 1)]); g.add("body", gb, SW, bevel=1.0, tag="gasblock"); g.add("body", bolt((0, 408.4, 53.4), (0, 1, 0), 7.4, 3.0, "slot"), SD, tag="gasblock")
mz = lathe([(0, 0), (0, 10.4), (1, 11.6), (9, 11.6), (10, 14.2), (54, 14.2), (58, 11.4), (58, 5.6), (20, 4.4), (20, 0)], (0, 542, BORE), seg=30); common(mz, prism(ngon(0, BORE, 14.4, 8, 22.5), 530, 620, "Y"))
for k in range(4): cut(mz, prism(fillet([(556 + 10.4 * k, BORE - 7.6, 1.6), (561 + 10.4 * k, BORE - 7.6, 1.6), (561 + 10.4 * k, BORE + 7.6, 1.6), (556 + 10.4 * k, BORE + 7.6, 1.6)]), -30, 30))
g.add("body", mz, SW, bevel=.5, tag="muzzle", uv=1.1)

# ------------------------------------------------------------------ handguard: walnut below, punched heat shield above, bolted between two steel bands
hs = lambda k: [(-11, 39.4), (11, 39.4), (20.0 * k, 48), (21.8 * k, 62), (20.4 * k, 80), (-20.4 * k, 80), (-21.8 * k, 62), (-20.0 * k, 48)]
hg = loft([[(x, y, z) for x, z in fillet([(*p, 3.4) for p in hs(k)])] for y, k in ((172, .97), (190, 1.0), (262, 1.03), (334, 1.0), (360, .96))], wrap=(0, 0, 60, 0, 1, 0)); cut(hg, cyl((0, 160, BORE), 13.4, 220, seg=26), box2((-13.4, 160, BORE), (13.4, 380, 100)))
for s, _ in SIDES: cut(hg, *[prism(fillet([(188 + 42 * k, 56.4, 3), (212 + 42 * k, 56.4, 3), (222 + 42 * k, 70, 3), (198 + 42 * k, 70, 3)]), s * 10, s * 40) for k in range(3)])
cut(hg, *[cyl((-40, 200 + 13 * k, 35.6), 5.0, 80, "X", 18) for k in range(9)]); g.add("body", hg, "wood", bevel=1.1, seg=2, tag="wood_front", uv=1.1)
sh = prism(mirror2([(0, 95.0), (9.6, 94.4), (18.4, 86.4), (21.6, 79), (19.8, 78.2), (16.8, 85.2), (8.8, 92.6), (0, 93.2)]), 174, 358, "Y"); P = 18.4
for s, _ in SIDES: cut(sh, *[move(rot(prism(stadium(184 + P * k, -3.4, 189 + P * k, 3.4, 2.0), -8, 8), -s * 42, "Y"), (s * 14.4, 0, 89.8)) for k in range(9)])
cut(sh, *[prism(stadium(0, 187 + P * k, 0, 196 + P * k, 1.9), 85, 100, "Z") for k in range(9)]); g.add("body", sh, SW, bevel=.4, tag="shield", uv=1.15)
band = mirror2([(0, 36.4), (12.4, 36.4), (22.4, 47.4), (24.2, 62), (22.8, 81), (18.8, 89.4), (10.4, 96.6), (0, 97.2)])
for i, (y0, y1) in enumerate(((165.5, 174.5), (357.5, 367.5))):
    b = prism(band, y0, y1, "Y"); cut(b, cyl((0, 100, BORE), 11.8, 400, seg=26), *[counterbore((s * 23.4, (y0 + y1) / 2, 66), (s, 0, 0), 6.8, 1.2) for s in (-1, 1)]); g.add("body", b, SD, bevel=.9, tag="band"); [g.add("body", bolt((s * 22.4, (y0 + y1) / 2, 66), (s, 0, 0), 6, 1.2), SD, share="bb", tag="band") for s in (-1, 1)]
for y0, y1, m in ((318, 325, "hivis"), (325, 333.4, "reflex"), (333.4, 340.4, "hivis")):                                     # reflective tape, as on a night-shift vest
    t = loft([[(x * 1.016, y, 60 + (z - 60) * 1.016) for x, z in fillet([(*p, 3.6) for p in hs(1.0 - .0008 * (y - 334) if y > 334 else 1.0)])] for y in (y0, (y0 + y1) / 2, y1)], wrap=(0, 0, 60, 0, 1, 0)); cut(t, box2((-19.0, 300, 45), (19.0, 360, 100)), box2((-60, 300, 78.4), (60, 360, 100))); g.add("body", t, m, tag="tape")

# ------------------------------------------------------------------ stock: rack upright bent into a frame, walnut cheek piece, rubber pad
st = prism(fillet([(-112, 90, 2), (-112, 46, 3), (-124, 43, 8), (-280, -24, 5), (-291, -26, 2), (-291, 92, 2), (-124, 92, 5)]), -7.6, 7.6); cut(st, prism(fillet([(-128, 73, 5), (-128, 59, 8), (-272, -4, 6), (-272, 73, 5)]), -40, 40))
for s, _ in SIDES: cut(st, prism(fillet([(-120, 77, 1.5), (-287, 77, 1.5), (-287, 88, 1.5), (-120, 88, 1.5)]), s * 5.4, s * 30), prism(fillet([(-122, 53, 1.5), (-126, 47.6, 1.5), (-281, -19.6, 1.5), (-285, -8, 1.5), (-130, 58, 1.5)]), s * 5.4, s * 30))
cut(st, *[prism(tear(-137 - 13.6 * k, 82.2, .62), -40, 40) for k in range(11)]); g.add("body", st, SW, bevel=.8, tag="stock", uv=1.05)
ch = prism(fillet([(-166, 72, 3), (-172, 99, 5), (-272, 99, 5), (-276, 72, 3)]), -15.4, 15.4); cut(ch, prism([(-300, 60), (-100, 60), (-100, 92.4), (-300, 92.4)], -7.9, 7.9), *[counterbore((s * 15.4, y, 82), (s, 0, 0), 8.6, 1.4) for s in (-1, 1) for y in (-190, -252)]); g.add("body", ch, "wood", bevel=4.0, seg=3, tag="wood_cheek", uv=1.1)
for s, _ in SIDES: [g.add("body", bolt((s * 14.2, y, 82), (s, 0, 0), 7.8, 1.0, "slot"), SD, share="ws", tag="screw") for y in (-190, -252)]
bp = prism(fillet([(-290.6, -29, 2), (-290.6, 96, 2), (-300, 95, 5), (-304, 60, 26), (-302.6, 10, 26), (-303, -20, 5), (-299, -29, 4)]), -17.6, 17.6); cut(bp, *[box((0, -304.4, -18 + 9.4 * k), (60, 6.4, 3.4)) for k in range(12)]); g.add("body", bp, "rubber", bevel=1.2, tag="butt", uv=.85)
g.add("body", sweep([(-6, -262, 4), (-12, -262, 2), (-19, -262, -2), (-21, -262, -8), (-21, -262, -26), (-21, -246, -26), (-21, -246, -8), (-19, -246, 4), (-12, -246, 9), (-6, -246, 10)], 1.8, 8), "steel_dark", tag="sling", uv=.7)

# ------------------------------------------------------------------ grip: walnut with cut hexagons, steel foot plate
gr = grip(RAKE, [(37, 24, 27, 13.0, -3), (26, 24.4, 27, 13.8, -2), (14, 23.2, 25.4, 14.8, -.6), (0, 23.4, 24.6, 15.4), (-16, 22.8, 25.4, 15.7), (-32, 23.2, 25.6, 15.6), (-48, 22.6, 25.2, 15.5, -.6), (-62, 24.0, 26.0, 15.8, -1.4), (-76, 26.0, 27.0, 16.4, -2.4)]); cut(gr, box2((-40, -90, -120), (40, 60, -68))); g.add("body", gr, "wood", bevel=.9, tag="wood_grip", uv=1.15)
ring = lambda z, k: superloop((0, -26.6, z), (0, 1, 0), (1, 0, 0), 27.0 - k, 16.2 - k, 2.7, 28, ru2=28.4 - k); g.add("body", loft([ring(-67.4, .2), ring(-71.6, 0), ring(-73.0, .7), ring(-73.4, 2.2)][::-1]), SD, tag="foot"); g.add("body", bolt((0, -27, -73.4), (0, 0, -1), 8, .8, "slot"), "steel_bright", tag="foot")

# ------------------------------------------------------------------ trigger group, punch-clock selector, release
tg = prism(fillet([(17, 31), (22, 4, 3), (30, -6, 6), (56, -6, 6), (65.4, 0, 4), (67, 14), (62.6, 14), (60.6, 3, 4), (54, -1.6, 4), (33, -1.6, 5), (27, 6, 5), (26, 31)]), -6, 6); g.add("body", tg, SW, bevel=.9, tag="guard")
tr = prism(fillet([(36, 38), (44, 38), (46, 26, 6), (42.8, 16, 8), (45.6, 5.5, 1.5), (42.4, 4.2, 1.2), (37, 12, 7), (35.6, 26, 6)]), -3.8, 3.8); g.add("trigger", tr, "steel_bright", bevel=1.0, tag="trigger")
DY, DZ = 2.0, 50.0                                                                                               # middle of the dial
g.add("body", place(lathe([(-1, 0), (-1, 13.6), (1.0, 13.6), (1.7, 12.9), (1.7, 11.9), (1.0, 11.4), (1.0, 0)], axis="Z", seg=36), (-15.4, DY, DZ), (-1, 0, 0)), SD, tag="dial_rim"); g.add("body", place(cyl((0, 0, -1), 11.5, 2.15, "Z", 32), (-15.4, DY, DZ), (-1, 0, 0)), "paint_cream", tag="dial", uv=1.4)
hand = prism(fillet([(-3.6, -5, 3), (3.6, -5, 3), (2.6, 8, 2), (3.4, 17.4, 2), (-3.4, 17.4, 2), (-2.6, 8, 2)]), 0, 3.0, "Z"); cut(hand, *[box((0, 11.4 + 2.1 * k, 3.4), (12, 1.0, 1.5)) for k in range(3)])
g.add("body", place(dup(hand), (-16.7, DY, DZ), (-1, 0, 0), (0, .96, -.28)), "paint_red", bevel=.5, tag="hand", uv=1.2); g.add("body", bolt((-19.7, DY, DZ), (-1, 0, 0), 5.4, .6, "slot"), "steel_bright", tag="hand"); g.add("body", place(cyl((0, 0, -1), 6.6, 3.4, "Z", 24, .5), (15.4, DY, DZ), (1, 0, 0)), SD, tag="hand"); g.add("body", place(hand, (17.2, DY, DZ), (1, 0, 0), (0, .96, -.28)), SD, bevel=.5, tag="hand")
rel = prism(fillet([(61, 24, 2), (66.4, 24, 2), (67.4, 4, 3), (63, -6, 2), (57.4, -7, 2), (61, 6, 4)]), -8, 8); cut(rel, *[box((0, 57 + 1.4 * k, -6 + 3.2 * k), (30, 3, 1.2)) for k in range(3)]); g.add("body", rel, SD, bevel=.8, tag="ctl")
for s, _ in SIDES:
    for y, z, d in ((-94, 79.2, 6), (30, 38, 4.6), (44, 33.6, 4.6), (134, 48, 6.4), (-20, 79, 6)): g.add("body", pin((s * 15.4, y, z), (s, 0, 0), d, .7), SD, share=f"r{d}", tag="rivet")

# ------------------------------------------------------------------ bolt with the right-hand handle
bo = cyl((0, -4, BORE), 10.2, 104, seg=30, ch=1); join(bo, box2((-9.8, -4, BORE + 2), (13.8, 98, BORE + 15))); cut(bo, box2((9.0, 16, BORE - 14), (20, 62, BORE + 9)), *[prism(stadium(68 + 5 * k, BORE + 6, 68 + 5 * k, BORE + 12, 1.1), 12.8, 20) for k in range(4)]); g.add("bolt", bo, "steel_bright", bevel=.7, seg=1, tag="bolt")
g.add("bolt", sweep([(12, 90, 79), (25, 90, 79), (33, 91, 80.5), (38, 93, 82.5)], 4.5, 12), SW, tag="handle"); k = lathe([(0, 0), (0, 4.6), (1.5, 6.6), (6, 7.8), (13, 7.0), (16, 4.4), (17, 0)], axis="Z", seg=22); g.add("bolt", place(k, (37, 92.6, 82), (.93, .2, .3)), "wood_dark", tag="knob")

# ------------------------------------------------------------------ sights: octagon aperture behind, post on its own tower in front
rear_sight(g, "body", -58, TOP, SIGHT, IR, False, 8, 7.0, SD); rear_sight(g, "irons_down", -58, TOP, SIGHT, None, True, 8, 7.0, SD); FY = 393.0
tw = prism(fillet([(379, 84), (408, 84), (400, SIGHT - 12, 3), (400, SIGHT + 6.5, 2), (387, SIGHT + 6.5, 2), (387, SIGHT - 12, 3)]), -10.6, 10.6); cut(tw, prism([(-8.4, 200), (8.4, 200), (8.4, SIGHT - 4), (5.6, SIGHT - 14), (-5.6, SIGHT - 14), (-8.4, SIGHT - 4)], 300, 500, "Y"), prism(fillet([(388.6, 111, 2.5), (399, 111, 2.5), (395.6, SIGHT - 20, 2), (391, SIGHT - 20, 2)]), -40, 40)); HG = 105.0
base = dup(tw); cut(base, box2((-40, 300, HG - 1.6), (40, 500, 300)), cyl((-6.2, FY, HG), 7.6, 12.4, "X", 26)); g.add("body", base, SD, bevel=.8, tag="front", uv=1.1, tone=-.2); g.add("body", bolt((-10.6, FY, HG - 7), (-1, 0, 0), 5.4, .7, "slot"), SD, tag="front")      # foot on the gas block
cut(tw, box2((-40, 300, 0), (40, 500, HG - 1.2))); join(tw, cyl((-5.8, FY, HG), 7.0, 11.6, "X", 26))                       # the leaf that folds back over the heat shield
for part, mat, fold in (("body", IR, False), ("irons_down", None, True)):
    lie = lambda ob: rot(ob, 90, "X", (0, FY, HG)) if fold else ob
    g.add(part, lie(dup(tw)), SD, bevel=.8, tag="front", tone=-.35, material=mat, uv=1.1, share="leaf"); g.add(part, lie(prism([(-1.9, SIGHT - 15), (1.9, SIGHT - 15), (1.25, SIGHT - 3.4), (-1.25, SIGHT - 3.4)], FY - 1.6, FY + 1.6, "Y")), SD, bevel=.15, tag="front", material=mat, share="post")
    g.add(part, lie(prism([(-1.25, SIGHT - 3.4), (1.25, SIGHT - 3.4), (1.1, SIGHT), (-1.1, SIGHT)], FY - 1.6, FY + 1.6, "Y")), "paint_white", bevel=.12, tag="front", material=mat, share="tip")
delete(tw)


# ------------------------------------------------------------------ magazine: straight pressed box with crossed ribs, leaning forward with its well
def magazine(part, zb):
    n = [0]; key = lambda: (n.__setitem__(0, n[0] + 1), f"m{n[0]}")[1]; A = lambda ob, m, **k: g.add(part, lean(ob), m, tag="mag", share=key(), **k); L = 4 - zb
    A(prism(rrect(0, 96, 23.6, 60, 3.2), zb, 58, "Z"), SW, bevel=.4, uv=.95); fp = prism(rrect(0, 96, 28.4, 66, 5), zb - 5, zb + 5, "Z"); cut(fp, *[box((s * 14.4, 96 - 20 + 10 * k, zb), (2.4, 5, 5.4)) for k in range(5) for s in (-1, 1)]); A(fp, SD, bevel=1.0)
    for s in (-1, 1):
        x = sorted((s * 11.2, s * 13.2)); A(prism(stadium(75.5, -1, 116.5, zb + 14, 2.6), *x), SW, bevel=.8, uv=.9); A(prism(stadium(116.5, -1, 75.5, zb + 14, 2.6), *x), SW, bevel=.8, uv=.9)
        for y in (70.4, 121.6): A(prism(stadium(y, 0, y, zb + 13, 1.5), *x), SW, bevel=.6, uv=.9)
        A(prism([(67, 55), (125, 55), (125, 59), (114, 61), (108, 65.4), (70, 65.4), (67, 62)], *((-11.7, -9.6) if s < 0 else (9.6, 11.7))), SW, bevel=.4)
    for x, z in ((-3.4, 62.4), (3.4, 56)):
        A(lathe([(0, 0), (0, 5.4), (.9, 5.7), (1.7, 5.0), (3, 5.7), (30, 5.3), (34, 4.1), (38.6, 4.0), (38.6, 0)], (x, 69, z), seg=16), "brass"); A(lathe([(38.6, 0), (38.6, 3.9), (46, 3.4), (53, 1.6), (55, 0)], (x, 69, z), seg=16), "copper")
magazine("mag", -122); magazine("magx", -176)

# ------------------------------------------------------------------ markings
RC, LD, WD = ["receiver"], ["lid"], ["wood_cheek"]
g.text("NIGHT SHIFT", (-14.0, -58, 66.4), "L", 5.4, .22, "silver", only=RC); g.text("7.6 MM   30 PCS", (-14.0, -58, 58.6), "L", 2.5, .16, "silver", only=RC); g.text("SER. VC-2200-00613", (-14.0, -58, 53.2), "L", 2.3, .16, only=RC)
g.emboss("wordmark", (14.0, -58, 65.2), "R", 50, 9, .16, "silver", only=RC); g.text("RECEIVING DEPT. ONLY", (14.0, -58, 57.0), "R", 2.6, .16, only=RC)
for k in range(12): a = math.radians(30 * k); g.groove([(DY + 9.0 * math.cos(a), DZ + 9.0 * math.sin(a)), (DY + 10.8 * math.cos(a), DZ + 10.8 * math.sin(a))], "L", .5 if k % 3 else .9, .02, only=["dial"])
g.text("OT", (-17, DY + 4.8, DZ + 5.2), "L", 2.6, 0, "red", only=["dial"], alpha=1); g.text("1", (-17, DY - 2.4, DZ + 6.0), "L", 2.6, 0, "black", only=["dial"]); g.text("OFF", (-17, DY - 5.6, DZ - 3.6), "L", 2.1, 0, "black", only=["dial"])
g.text("PUSH HARDER", (-14.3, 98, 41), "L", 2.6, .16, only=RC); g.text("THIS SIDE UP \u2191", (-14.3, 98, 30), "L", 2.6, .16, "white", only=RC); g.text("THIS SIDE UP \u2191", (14.3, 98, 30), "R", 2.6, .16, "white", only=RC)
for i in range(3):                                                                                                 # tally marks scratched into the cheek piece
    y = -200 - 15 * i; [g.groove([(y - 2.4 * k, 84.6 + (k % 2) * .5), (y - 2.4 * k - .4, 92.4 - (k % 3) * .5)], "L", .55, .22, only=WD) for k in range(4 if i < 2 else 3)]; g.groove([(y + 1.6, 86), (y - 9.4, 91.4)], "L", .55, .22, only=WD) if i < 2 else None
for s, sd in SIDES: g.stipple(on_grip(RAKE, [(12, -17), (13, 11), (-4, 14), (-58, 14.5), (-60, -18), (-22, -18)]), sd, "diamond", 2.4, .34, only=["wood_grip"])
g.label("sale", (-20.4, 296, 47.6), ((-.92, 0, -.38), (0, -1, 0)), 11, 11, 14, reach=6, wear=.55, only=["wood_front"])
g.wear((40, 92, 82), 26, .9); g.wear((16, 60, 80), 40, .5); g.wear((0, 98, 8), 44, .6); g.wear((-17, 10, 50), 20, .5); g.wear((0, 268, 50), 80, .55); g.wear((0, -220, 100), 56, .7); g.wear((0, -150, 86), 40, .5); g.wear((0, -100, 92), 26, .5); g.wear((0, 0, -20), 50, .6)
g.wear((22, 4, 76), 26, .5, "brass"); g.wear((0, 600, BORE), 56, 1.0, "soot"); g.wear((14, 58, 76), 40, .4, "soot"); g.wear((0, 0, 0), 70, .5, "smudge"); g.wear((-18, -50, 66), 40, .3, "smudge"); g.wear((0, 112, -122), 44, .5, "dirt"); g.wear((0, 380, 60), 36, .4, "soot")

g.socket("muzzle", (0, 600, BORE)); g.socket("suppressor", (0, 543, BORE)); g.socket("eject", (16, 40, 76), fwd=(1, -.1, .35)); g.socket("sight", (0, 48, TOP + 9)); g.socket("iron_eye", (0, -178, SIGHT)); g.socket("under", (0, 300, 39.4), up=(0, 0, -1)); g.socket("laser", (0, 118, TOP + 9))
g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, 270, 42)); g.socket("stock", (0, -302, 34)); g.extra.update(hidden=["magx", "irons_down"], mid=(0, 60, 66), hold=dict(pos=(.070, .172, -.156), yaw=1.7, pitch=1.2, roll=-1.0))
g.finish()

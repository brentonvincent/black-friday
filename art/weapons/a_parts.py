"""Small parts that several of the weapons_a guns share: folding iron sights on the rail, 9 mm rounds."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *


def claw(y, L, top):
    """Low rail claw that carries a sight; y = middle, L = length, top = height of the plane the rail stands on."""
    b = prism([(-12.6, 2.5), (-12.6, 8.5), (-9.4, 11.6), (9.4, 11.6), (12.6, 8.5), (12.6, 2.5), (9.2, 5.0), (10.7, 6.6), (8.2, 9.4), (-8.2, 9.4), (-10.7, 6.6), (-9.2, 5.0)], y - L / 2, y + L / 2, "Y"); return move(b, (0, 0, top - .4))


def _put(g, part, mat, ob, metal, key, **k): g.add(part, ob, metal, tag="iron", material=mat, share=key, **k)


def rear_sight(g, part, y, top, sight, mat, fold, sides=0, hole=7.0, metal="steel_dark"):
    """Aperture on two slender legs. sides = shape of the ring (0 = round, 6 = hexagon, 8 = octagon). fold = lying flat."""
    z0 = top + 11; r = 10.6; _put(g, part, mat, claw(y, 16, top), metal, "rs_base", bevel=.6)
    p = prism(ngon(0, sight, r, sides, 22.5 if sides == 8 else 0), y - 2, y + 2, "Y") if sides else cyl((0, y - 2, sight), r, 4, seg=30, ch=.5)
    for s in (-1, 1): join(p, prism([(s * 8.2, z0 - 1), (s * 4.9, z0 - 1), (s * 3.9, sight - 7.6), (s * 7.0, sight - 5.8)][::s], y - 2, y + 2, "Y"))
    join(p, prism([(-7.4, z0 - 1), (7.4, z0 - 1), (7.0, z0 + 5), (-7.0, z0 + 5)], y - 2, y + 2, "Y")); cut(p, cyl((0, y - 10, sight), hole, 20, seg=30))
    if fold: rot(p, 90, "X", (0, y, z0 + 1.2))
    _put(g, part, mat, p, metal, "rs_ring", bevel=.5, uv=1.3); _put(g, part, mat, bolt((-12.6, y, top + 5), (-1, 0, 0), 6), metal, "rs_bolt")
    for s in (-1, 1): _put(g, part, mat, place(knurl_ring((0, 0, 0), 4.4, 4.2, 14, "Z", .5), (s * 6.9, y, z0 + 2.4), (s, 0, 0)), metal, "rs_knob")


def front_sight(g, part, y, top, sight, mat, fold, hood=True, metal="steel_dark", tip="paint_orange"):
    """Post with a coloured tip between two ears; hood = the ears close to a ring."""
    z0 = top + 11; T = lambda ob: rot(ob, 90, "X", (0, y, z0 + 1.2)) if fold else ob; _put(g, part, mat, claw(y, 16, top), metal, "fs_base", bevel=.6)
    if hood: e = prism([(-8.4, z0 - 1), (8.4, z0 - 1), (10.4, sight - 4), (0, sight + 4), (-10.4, sight - 4)], y - 3, y + 3, "Y"); join(e, cyl((0, y - 6, sight), 10.8, 12, seg=30, ch=.5)); cut(e, cyl((0, y - 20, sight), 8.9, 40, seg=30), prism(fillet([(-3.2, z0 + 5, 1.5), (3.2, z0 + 5, 1.5), (4.4, sight - 6, 1.5), (-4.4, sight - 6, 1.5)]), y - 9, y + 9, "Y") if sight - z0 > 18 else box((0, y, sight + 30), (1, 1, 1)))
    else: e = prism([(-8.4, z0 - 1), (8.4, z0 - 1), (12.0, sight + 1), (9.0, sight + 7.4), (6.4, sight + 7.4), (8.4, sight), (4.8, sight - 13.4), (-4.8, sight - 13.4), (-8.4, sight), (-6.4, sight + 7.4), (-9.0, sight + 7.4), (-12.0, sight + 1)], y - 3, y + 3, "Y")
    q = prism([(-1.7, sight - 15), (1.7, sight - 15), (1.2, sight - 3.2), (-1.2, sight - 3.2)], y - 1.4, y + 1.4, "Y"); t = prism([(-1.2, sight - 3.2), (1.2, sight - 3.2), (1.05, sight), (-1.05, sight)], y - 1.4, y + 1.4, "Y")
    _put(g, part, mat, T(e), metal, "fs_ears", bevel=.55, uv=1.1); _put(g, part, mat, T(q), metal, "fs_post", bevel=.15); _put(g, part, mat, T(t), tip, "fs_tip", bevel=.12); _put(g, part, mat, bolt((-12.6, y, top + 5), (-1, 0, 0), 6), metal, "rs_bolt")


def round9(g, part, at, share="r9"):
    """9 mm cartridge lying forward, base at the given point."""
    g.add(part, lathe([(0, 0), (0, 4.6), (1, 4.9), (1.8, 4.3), (3, 4.9), (19, 4.8), (19.01, 4.4)], at, seg=16), "brass", tag="round", share=share + "c"); g.add(part, lathe([(19, 4.4), (24, 3.6), (27.6, 1.8), (28.4, 0)], at, seg=16), "copper", tag="round", share=share + "t")

"""The small map of the floating base: one picture for each deck, both over the same square of the world -> art/out/tex/ui/minimap_carrier_{0,1}.png and data/map/carrier_minimap.json. Straight from the plan (docs/maps/carrier.py).
~/gen3d/.venv/bin/python art/maps/carrier/minimap.py"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from pic import *
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")); sys.path.insert(0, os.path.join(ROOT, "docs/maps")); sys.dont_write_bytecode = True
import carrier as C
WORLD, SIZE = (-50.0, -39.0, 50.0, 61.0), 1536
def draw(deck):
    P = Pic(SIZE, WORLD); up = deck == 1; mine = (C.UP, C.PIT) if up else (C.LOW,); color = {C.CONCRETE: HALL, C.PLATE: WALK, C.GRATE: PATH}
    if not up:
        for kind, x, z, r, y0, y1 in C.ROUND:
            if kind in ("bell", "tray_bell"): P.disc(x, z, r + .16, WARM); P.disc(x, z, r, BACK)
    for n, p, y, kind, area in C.floors():                  # the floors with a thin rim
        if y in mine: q = C.corners(p) if isinstance(p, tuple) else p; [P.line(*a, *b, .3, RAIL if area != "dock" else BOX[1]) for a, b in zip(q, q[1:] + q[:1])]
    for n, p, y, kind, area in C.floors():
        if y in mine: P.poly(C.corners(p) if isinstance(p, tuple) else p, BACK if area == "dock" or y == C.PIT else YARD if area == "landing" and kind == C.CONCRETE else color[kind])
    for n, (x, z, dx, dz, w, top, foot) in C.STAIRS.items():
        if (top in mine) if up else (foot in mine): P.stairs(x, z, dx, dz, w, len(C.steps(n)) * C.STEP_IN)
    for y in mine:                                          # outlines first, then the fills: things that touch melt into one shape
        for grow, which in ((.13, 1), (0, 0)):
            for kind, x, z, a in C.COVER[y]: w, d, h = C.KINDS[kind]; P.turned(x, z, w, d, a, (BOX if kind == "container" else LOW if h < 1.3 else MID if h < 3.2 else TALL)[which], .12, grow)
    for x, z, a in C.LIGHTERS.values() if up else ():
        P.turned(x, z, 12, 4.4, a, BOX[1], .5, .13); P.turned(x, z, 12, 4.4, a, BOX[0], .5); [P.turned(*q, BACK) for q in ((x + 3.1, z, 2.8, 3.9, a), (x + .2, z + 1.2, 3.2, 1.9, a))]          # the hold and its door
    for n, (kind, x, z, a, y) in C.SHOPS.items():
        if y in mine: P.turned(x, z, 1.6, .8, a, LOW[1], .1, .1); P.turned(x, z, 1.6, .8, a, LOW[0], .1)
    for w in C.WALLS:
        for x, z, l, th, a, lo, hi in C.wall_parts(w):
            base = 0 if up else C.LOW
            if lo < base + 1.6 and hi > base + .9 and (lo > C.BELLY - .1) == up or (up and w[0] in ("pillar",)) or (not up and w[0] == "keel" and False): P.turned(x, z, l, max(th, .5), a, WALL if hi > base + 1.5 else GLASS)
    x0, x1 = C.ANCHOR["slabs"]; z0, z1 = C.ANCHOR["z"]
    for x in (x0, x1): P.turned(x, (z0 + z1) / 2, C.ANCHOR["thick"], z1 - z0, 0, WALL)
    if up: P.turned(0, -4, 5.3, 5.2, 0, hexc(0x6A5140), .2)          # the drum
    else: P.disc(C.ANCHOR["cable"][0], C.ANCHOR["cable"][1], .5, WARM)
    for a, b, c, d, y, kind, ok in C.edges():
        if y in mine: P.line(a, b, c, d, .22 if ok else .34, RAIL if ok else ORANGE)
    for n, (x, z, a, foot, top) in C.LADDERS.items(): P.turned(x, z, .9, .5, a, hexc(0xE0B23C), .1)
    return P
def main():
    for i in (0, 1): draw(i).save(os.path.join(ROOT, f"art/out/tex/ui/minimap_carrier_{i}.png"), RAIL)
    p = os.path.join(ROOT, "data/map/carrier_minimap.json"); json.dump({"world": list(WORLD)}, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)
if __name__ == "__main__": main()

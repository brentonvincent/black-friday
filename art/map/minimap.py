"""The two map pictures of the HUD and the scoreboard, clean flat shapes, north up, no text:
    art/out/tex/ui/minimap_store.png       2048 x 2048, everything on the ground
    art/out/tex/ui/minimap_store_up.png    1024 x 1024, the upper level alone on nothing: walkways, the office, the gallery in the dock, the loft
and data/map/store_minimap.json: the piece of the world each of them shows, and the plan of the upper level (floors with their heights, stairs, the hatch), from which the display knows which floor somebody is on.
Stairs are on both pictures, so they stay bright whichever floor is the faint one. The pictograms for stairs and ladders are drawn by src/ui/minimap.cpp.
~/gen3d/.venv/bin/python art/map/minimap.py       run it after build.py whenever the plan changed, then build/tools/bfcook art/out/tex data/tex ui/minimap. tests/test_ui.cpp compares the plan with the map and says so when this was forgotten
Colors follow the plan that src/ui/minimap.cpp paints by itself when this picture is missing. Lines are at least .22 m wide, so they survive the small corner map."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageChops, ImageDraw
import build, bfio, upper
from layout import YARDS, in_play
from outside import CURB_Z, EAST, ISLANDS, ROWS, SOUTH, WEST
from store import BULLETS, MOVE, SIGHT
SIZE, OVER = 2048, 2                                        # finished size, drawn at twice the size
WORLD = (-71.0, -63.0, 69.0, 77.0)                          # x0, z0, x1, z1: a square, 14.6 pixels per meter
SIZE_UP, WORLD_UP = 1024, (-22.0, -39.4, 50.0, 32.6)        # the upper level only reaches this far
BUILDING = [(-48.3, 48.3, -32.3, 32.3), (-20.3, 22.3, -46.3, -32.2), (-46.2, 28.2, -36.1, -32.2), (-64.3, -48.2, -10.3, 12.3), (-52.2, -48.2, 12.2, 30.2), (-14.8, -12.2, -58.3, -46.2), (-9.8, -7.2, -58.3, -46.2)]
hexc = lambda h, a=1.0: (h >> 16 & 255, h >> 8 & 255, h & 255, int(a * 255 + .5))
ASPHALT, WALK, YARD, EDGE, PAINT, CURB = hexc(0x161B1E, .93), hexc(0x20272B, .95), hexc(0x1B2124, .94), hexc(0x47535A), hexc(0x2F383D), hexc(0x3F4A50)
HALL, BACK, VEST = hexc(0x343D40), hexc(0x2A3134), hexc(0x303A3E)
LOW, MID, TALL = (hexc(0x566164), hexc(0x8C9799)), (hexc(0x6B7779), hexc(0xA9B3B4)), (hexc(0x7C888A), hexc(0xB9C2C2))
WALL, PARTITION, GLASS, BLOCK, FENCE, DOOR = hexc(0xD3D9D8), hexc(0xA3ADAE), hexc(0x9CC4CB), hexc(0xA0ABAD), hexc(0x7F8B8D), hexc(0xE8894A)
CAR, CAR_LINE, CABIN, GREEN, GREEN_LINE = hexc(0x3B464B), hexc(0x74828A), hexc(0x5D6A70), hexc(0x24382E), hexc(0x4C6A58)
ROUND = ("clothes_round", "oil_drum", "trash_can", "tire_stack", "tree_pot", "plush_giant", "mannequin")
VEHICLE = ("car_", "van", "delivery_truck", "armored_truck")
SKIP = ("arch_ladder", "breaker_panel", "poster_stand", "pallet_jack", "fire_ext")
ABOVE = ("deck", "step", "cage", "rail", "office", "ladder")                                 # parts of the upper level: not on the picture of the ground
PATH, PLATE_UP, PATH_EDGE, TREAD, STAIR = hexc(0x596A70), hexc(0x46545A), hexc(0xC3CDCC), hexc(0xF4F7F5), hexc(0x20282C)

class Pic:
    def __init__(s, size=SIZE, world=WORLD, over=OVER): s.w = world; s.k = size * over / (world[2] - world[0]); s.im = Image.new("RGBA", (size * over, size * over), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def p(s, x, z): return ((x - s.w[0]) * s.k, (z - s.w[1]) * s.k)
    def rect(s, x0, x1, z0, z1, col, r=0.0): a, b = s.p(x0, z0), s.p(x1, z1); s.d.rounded_rectangle([a[0], a[1], b[0] - 1, b[1] - 1], r * s.k, fill=col)
    def line(s, x0, z0, x1, z1, w, col): s.d.line([s.p(x0, z0), s.p(x1, z1)], fill=col, width=max(1, round(w * s.k)))
    def turned(s, c, hx, hz, yaw, col, r=0.0):
        """Rectangle with round corners, turned around the up axis (yaw as in the game)."""
        cs, sn = math.cos(yaw), math.sin(yaw); r = min(r, hx, hz); q = []
        for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for t in ([a0, a0 + 22.5, a0 + 45, a0 + 67.5, a0 + 90] if r > .01 else [a0 + 45]): k = math.radians(t); u, v = (sx * (hx - r) + r * math.cos(k), sz * (hz - r) + r * math.sin(k)) if r > .01 else (sx * hx, sz * hz); q.append(s.p(c[0] + u * cs + v * sn, c[2] - u * sn + v * cs))
        s.d.polygon(q, fill=col)
    def disc(s, c, r, col): x, z = s.p(c[0], c[2]); r *= s.k; s.d.ellipse([x - r, z - r, x + r, z + r], fill=col)

def stairs(P):
    """Every staircase as broad treads, a little brighter from the foot to the top. Real steps would melt into gray on the small map."""
    for x, z, dx, dz, w, top in upper.STAIRS.values():
        L = upper.RUN * (round(top / upper.RISE) - 1); n = 6; gap = .36; t = (L - gap * n) / n; box = lambda a, b, h: (min(x + dx * a, x + dx * b) if dx else x - h, max(x + dx * a, x + dx * b) if dx else x + h, min(z + dz * a, z + dz * b) if dz else z - h, max(z + dz * a, z + dz * b) if dz else z + h)
        P.rect(*box(0, L + .16, w / 2 + .16), STAIR, .12)
        for i in range(n): a = gap + i * (t + gap); P.rect(*box(a, a + t, w / 2 - .02), tuple(int(STAIR[j] + (TREAD[j] - STAIR[j]) * (1 - .075 * i)) for j in range(3)) + (255,))
def draw_up(s):
    """The upper level alone, on a transparent ground."""
    P = Pic(SIZE_UP, WORLD_UP); O = upper.OFFICE; floors = [(a, b, c, d, k) for a, b, c, d, _, k in upper.DECKS.values()] + [(*upper.LOFT, upper.PLATE)]; y = upper.HALL
    for a, b, c, d, k in floors: P.rect(a - .02, b + .02, c - .02, d + .02, PATH if k == upper.GRATE else PLATE_UP)
    # walls, columns and tall racks that reach up here, but only right beside a floor
    near = Image.new("L", P.im.size, 0); nd = ImageDraw.Draw(near)
    for a, b, c, d, _ in floors: q, r = P.p(a - .75, c - .75), P.p(b + .75, d + .75); nd.rectangle([*q, *r], fill=255)
    W = Pic(SIZE_UP, WORLD_UP)
    for c in s.colliders:
        t = c["tag"]; lo, hi = c["c"][1] - c["h"][1], c["c"][1] + c["h"][1]
        if lo > y + .9 or hi < y + 1.6 or not c["flags"] & MOVE or t in ABOVE + ("roof", "clip", "floor", "canopy_post"): continue
        if t.startswith("wall:") or t == "pocket": W.turned(c["c"], max(c["h"][0], .19), max(c["h"][2], .19), c["yaw"], WALL)
        elif t in ("block", "partition", "glazing"): W.turned(c["c"], max(c["h"][0], .13), max(c["h"][2], .13), c["yaw"], GLASS if t == "glazing" else PARTITION)
    W.im.putalpha(ImageChops.multiply(W.im.getchannel("A"), near)); P.im.alpha_composite(W.im); P.d = ImageDraw.Draw(P.im)
    for x, z in {(round(c["c"][0], 2), round(c["c"][2], 2)) for c in s.colliders if c["tag"] == "column"}:
        if any(a - .6 < x < b + .6 and c - .6 < z < d + .6 for a, b, c, d, _ in floors): P.rect(x - .26, x + .26, z - .26, z + .26, WALL)
    for x, w, _, _ in upper.DOORS_UP: P.rect(x - w / 2, x + w / 2, -32.62, -31.85, PATH)                        # through the back wall onto the gallery
    # handrails: thin, and open where stairs, ladders and doors are
    for x0, z0, x1, z1, _ in upper.rails(s): P.rect(min(x0, x1) - .11, max(x0, x1) + .11, min(z0, z1) - .11, max(z0, z1) + .11, PATH_EDGE)
    # what stands up here
    items = [(c, LOW if c["c"][1] + c["h"][1] < y + 1.3 else MID) for c in s.colliders if c["inst"] not in (-1, None) and 2.6 < c["c"][1] - c["h"][1] < 4.4 and c["flags"] & MOVE and c["tag"] not in ABOVE + ("roof", "clip") and not c["tag"].startswith("skylight")]
    items = [q for q in items if any(a <= q[0]["c"][0] <= b and c <= q[0]["c"][2] <= d for a, b, c, d, _ in floors)]
    for grow, which in ((.13, 1), (0, 0)):
        for c, col in items: P.turned(c["c"], max(c["h"][0], .10) + grow, max(c["h"][2], .10) + grow, c["yaw"], col[which], .14)
    # the office: walls, windows to the hall, three doors
    X, z0, z1 = O["x"], O["z0"], O["z1"]; w = .17; fr = O["front"]; P.rect(-X - w, X + w, z0 - w, z0 + w, WALL); P.rect(-X - w, -X + w, z0, z1, WALL); P.rect(X - w, X + w, z0, z1, WALL); P.rect(-X - w, X + w, z1 - .02, z1 + 2 * w, WALL)
    for a, b in fr: P.rect(a, b, z0 - .10, z0 + .10, GLASS)
    P.rect(-O["door"] / 2, O["door"] / 2, z0 - w, z0 + w, PATH); P.rect(-X - w, -X + w, *O["side_w"], PATH); P.rect(X - w, X + w, *O["side_e"], PATH)
    x0, x1, z0, z1 = upper.HATCH; a = math.radians(upper.LADDERS["stock_room"][2]); fx, fz = -round(math.sin(a)), -round(math.cos(a))      # the hatch of the ladder from the stock room: a railing on three sides, open where one gets off
    P.rect(x0 - .22 * (fx >= 0), x1 + .22 * (fx <= 0), z0 - .22 * (fz >= 0), z1 + .22 * (fz <= 0), PATH_EDGE); P.rect(x0 - .3 * (fx < 0), x1 + .3 * (fx > 0), z0 - .3 * (fz < 0), z1 + .3 * (fz > 0), (12, 16, 18, 255))
    stairs(P); return P.im
def draw(s):
    P = Pic()
    # ground outside: a thin bright edge shows how far people can go
    for x0, x1, z0, z1 in YARDS: P.rect(x0 - .35, x1 + .35, z0 - .35, z1 + .35, EDGE)
    for x0, x1, z0, z1 in YARDS: P.rect(x0, x1, z0, z1, YARD)
    P.rect(WEST, EAST, CURB_Z, SOUTH, ASPHALT); P.rect(-52.3, EAST, 32.3, CURB_Z, WALK); P.rect(WEST, -52.3, 12.3, CURB_Z, YARD); P.rect(WEST, EAST, CURB_Z - .12, CURB_Z + .12, CURB)
    for z0, z1 in ROWS:                                     # parking stalls, the three lanes stay open
        for k in range(-23, 24):
            x = k * 2.75
            if WEST + 1 < x < EAST - 1 and not (abs(x) < 7.6 or 13.9 < abs(x) < 20.2): P.rect(x - .11, x + .11, z0, z1, PAINT)
    for x, z0, z1 in ISLANDS: P.rect(x - 1.35, x + 1.35, z0 - .15, z1 + .15, GREEN_LINE, 1.2); P.rect(x - 1.12, x + 1.12, z0 + .08, z1 - .08, GREEN, 1.0)
    for x, z0, z1 in ((WEST - .1, 32.6, SOUTH), (WEST - .1, 12.6, 32.6), (EAST + .1, 32.6, SOUTH)): P.rect(x - .5, x + .5, z0, z1, GREEN_LINE, .3)
    # floors inside
    for r in BUILDING[1:]: P.rect(*r, BACK)
    P.rect(*BUILDING[0], HALL); P.rect(31.9, 48, 21.7, 32, BACK); P.rect(-9, 9, 27.6, 32.3, VEST)
    # things that stand around: outlines first, then the fills, so that touching shelves melt into one shape
    items, cars, walls = [], [], []
    for c in s.colliders:
        m = s.instances[c["inst"]]["mesh"] if c["inst"] not in (-1, None) else ""; t = c["tag"]; lo, hi = c["c"][1] - c["h"][1], c["c"][1] + c["h"][1]; thin, wide = min(c["h"][0], c["h"][2]), max(c["h"][0], c["h"][2])
        if t in ABOVE: continue
        if t in ("floor", "roof", "clip", "trailer", "raised", "column_guard", "canopy_post", "bollard", "tree") or t.startswith("skylight") or m.startswith(SKIP) or not c["flags"] & MOVE: continue
        if t.startswith("wall:") or t == "pocket": walls.append((c, WALL, .19)) if lo < 1.6 else None; continue
        if t in ("block", "fence", "partition", "glazing", "curtain", "strip_curtain"): walls.append((c, dict(block=BLOCK, fence=FENCE, partition=PARTITION, glazing=GLASS).get(t, FENCE), .16 if t == "block" else .11)) if t in ("block", "fence", "partition", "glazing") and lo < 1.6 else None; continue
        if m.startswith(VEHICLE): cars.append((c, lo)); continue
        if hi < .30 or lo > 1.6 or not (in_play(c["c"][0], c["c"][2]) or c["c"][2] < SOUTH + .6): continue
        items.append((c, m, LOW if hi < 1.3 else MID if hi < 3.2 else TALL))
    for grow, which in ((.13, 1), (0, 0)):
        for c, m, col in sorted(items, key=lambda q: q[0]["c"][1] + q[0]["h"][1]):
            hx, hz = max(c["h"][0], .10) + grow, max(c["h"][2], .10) + grow
            if m.startswith(ROUND): P.disc(c["c"], (hx + hz) / 2, col[which])
            else: P.turned(c["c"], hx, hz, c["yaw"], col[which], .06 if m.startswith("shelf") or not m else .14)
    for c, lo in cars: lo < .6 and P.turned(c["c"], c["h"][0] + .12, c["h"][2] + .12, c["yaw"], CAR_LINE, .55)
    for c, lo in cars: lo < .6 and P.turned(c["c"], c["h"][0], c["h"][2], c["yaw"], CAR, .45)
    for c, lo in cars: lo >= .6 and P.turned(c["c"], c["h"][0] - .1, c["h"][2] - .12, c["yaw"], CABIN, .25)
    for c, col, least in sorted(walls, key=lambda q: (q[1] == WALL, q[1] == BLOCK)): P.turned(c["c"], max(c["h"][0], least), max(c["h"][2], least), c["yaw"], col)
    for x, z in {(round(c["c"][0], 2), round(c["c"][2], 2)) for c in s.colliders if c["tag"] == "column"}: P.rect(x - .26, x + .26, z - .26, z + .26, WALL)
    # ways into the building: an orange bar across every opening, the same places where the bell rings
    for q in s.markers:
        if q["kind"] != "door": continue
        (x, _, z), yaw, w = q["pos"], q["yaw"], q["a"] / 2; P.turned((x, 0, z), w + .05, .30, yaw, HALL); P.turned((x, 0, z), w, .13, yaw, DOOR)
    stairs(P); return P.im
def save(im, size, name, ground):
    a = np.asarray(im, np.float32) / 255; rgb = a[..., :3] ** 2.2 * a[..., 3:]; n = im.size[0] // size
    f = lambda q: q.reshape(size, n, size, n, q.shape[2]).mean((1, 3)); rgb, al = f(rgb), f(a[..., 3:]); rgb = np.where(al > 1e-4, rgb / np.maximum(al, 1e-4), 0) ** (1 / 2.2)      # shrink in linear light, weighted by coverage
    edge = al[..., 0] < 1e-4; rgb[edge] = np.array(ground[:3]) / 255                                                      # transparent parts carry the color of what lies beside them, so that smaller mips get no dark rim
    out = os.path.join(bfio.ROOT, "art/out/tex/ui", name); os.makedirs(os.path.dirname(out), exist_ok=True); Image.fromarray((np.dstack([rgb, al]).clip(0, 1) * 255 + .5).astype(np.uint8)).save(out); print(out, size, "px")
# Names of areas that the display would put onto something else: middle of the words (x, z). All others stand in the middle of their area and make room for the machines by themselves.
NAMES = {"Pharmacy": [40.0, 34.9],      # the room itself is full of cabinets: below its outer wall
    "Center Aisle": [0.0, 13.2]}      # just below the walkway that crosses the store
def main():
    s = build.full(False); save(draw(s), SIZE, "minimap_store.png", ASPHALT); save(draw_up(s), SIZE_UP, "minimap_store_up.png", PATH_EDGE); r = lambda *q: [round(float(v), 3) for v in q]
    plan = {"world": list(WORLD), "names": NAMES, "upper": {"world": list(WORLD_UP), "floors": [r(a, b, c, d, y) for a, b, c, d, y, _ in upper.DECKS.values()] + [r(*upper.LOFT, upper.HALL)], "hatch": r(*upper.HATCH),
        "stairs": [r(x, z, dx, dz, w, top, upper.RUN * (round(top / upper.RISE) - 1)) for x, z, dx, dz, w, top in upper.STAIRS.values()]}}
    json.dump(plan, open(os.path.join(bfio.MAP_DIR, "store_minimap.json"), "w"), indent=1); print(json.dumps(plan)[:400])
if __name__ == "__main__": main()

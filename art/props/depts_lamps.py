"""Car lamps and wheel faces: dp_lamp 1024 (albedo, normal, orm, glow). Drawn like the trim sheet, plus a picture of what shines when the lamps are on.
Run: ~/gen3d/.venv/bin/python art/props/depts_lamps.py    adds its cells to art/props/depts_atlas.json"""
from depts_trim import *
LAMPS = {}
def lamp(f): LAMPS[f.__name__] = f; return f
def glow(c): c.e = np.zeros((c.ny, c.nx, 3), np.float32); return c
def shine(c, d, col, soft=0.0, op=1.0): k = np.clip(.5 - d / max(c.px, soft), 0, 1)[..., None] * op; c.e = c.e * (1 - k) + np.asarray(col, np.float32) * k
def projector(c, x, y, r):
    """Projector lens in a dark bezel with a chrome ring."""
    c.put(c.ci(x, y, r + 11), (.012, .012, .013), .35, 0, base=-22); c.put(np.abs(c.ci(x, y, r + 7)) - 3.2, **CHR, base=-14, up=4, bev=3); c.put(c.ci(x, y, r + 1), (.05, .052, .056), .25, .6, base=-20); c.put(c.ci(x, y, r - 3), (.24, .27, .31), .04, .9, base=-20); c.dome(c.ci(x, y, r - 3), r - 3, r * .55)
    c.put(np.abs(c.ci(x, y, r * .62)) - .5, (.10, .11, .13), .05, .8, op=.7); d = c.ci(x, y, r - 4); shine(c, d, (.62, .72, .9), 14); shine(c, c.ci(x, y, r * .62), (1, 1, 1), 16)
@lamp
def lp_head_a():
    """Narrow lamp: inner end left, wraps round the fender on the right."""
    c = glow(Cell(420, 150, 1.2, (.016, .017, .019), .18, .2)); c.put(c.rr(-9, -9, 440, 170, 0), (.02, .021, .023), .16, .35, base=-26)
    for i in range(30): c.put(c.seg(10 + i * 14, 6, 26 + i * 14, 60, 3.2), (.075, .078, .083), .2, .8, base=-24, up=5, bev=3)
    projector(c, 168, 78, 34); projector(c, 262, 70, 31); L = [(18, 122), (232, 122), (318, 96), (398, 38)]; c.put(c.path(L, 6.5), (.70, .72, .74), .12, 0, base=-10, up=5, bev=6); shine(c, c.path(L, 8), (.55, .64, .8), 6); shine(c, c.path(L, 4.5), (1, 1, 1), 3)
    A = [(322, 70), (396, 18)]; c.put(c.path(A, 11), (.62, .22, .03), .14, .15, base=-14, up=6, bev=11); shine(c, c.path(A, 9), (.55, .16, .01), 8)
    for i in range(8): c.put(c.seg(326 + i * 9.6, 80 - i * 6.6, 322 + i * 9.6, 62 - i * 6.6, .8), (.35, .11, .015), up=1, bev=.8)
    c.put(np.abs(c.rr(3, 3, 414, 144, 10)) - 2.2, (.02, .02, .021), .3, 0, base=-4); return c
@lamp
def lp_head_b():
    """Big lamp for trucks and vans: two chrome bowls behind a clear lens, amber corner."""
    c = glow(Cell(280, 190, 1.2, (.30, .305, .31), .12, 1)); c.put(c.rr(-5, -5, 300, 200, 0), (.42, .425, .43), .13, 1, base=-20)
    for x, y, w, h in ((8, 8, 184, 104), (8, 118, 184, 64)):
        c.put(c.rr(x, y, w, h, 12), **CHR, base=-22); cx, cy = x + w / 2, y + h / 2; r = np.hypot((c.X - cx) / w, (c.Y - cy) / h); c.z = np.where(c.rr(x, y, w, h, 12) < 0, -44 + 60 * np.minimum(r, .62) ** 2 * 1.4, c.z)
        for i in range(12): c.put(np.maximum(c.rr(x + 3, y + 3, w - 6, h - 6, 10), np.abs(c.X - x - 8 - i * 15.4) - .7), (.5, .505, .51), .1, 1, up=1.4, bev=.7)
        c.put(c.ci(cx, cy, 17), (.55, .56, .57), .12, .9, up=9, bev=16); shine(c, c.rr(x + 4, y + 4, w - 8, h - 8, 10), (.40, .42, .45), 20); shine(c, c.el(cx, cy, w * .34, h * .36), (.95, .97, 1), 34)
    c.put(c.rr(200, 8, 72, 174, 10), (.60, .21, .03), .13, .15, base=-14); shine(c, c.rr(206, 60, 60, 80, 20), (.5, .15, .01), 24)
    for i in range(14): c.put(np.maximum(c.rr(200, 8, 72, 174, 10), np.abs(c.Y - 14 - i * 12.4) - 5), (.66, .24, .035), .12, .15, up=2.5, bev=5)
    c.put(np.abs(c.rr(3, 3, 274, 184, 12)) - 2.4, (.02, .02, .021), .3, 0, base=-3); c.put(np.abs(c.X - 196) - 2, (.02, .02, .021), .3, 0, base=-6); return c
def red_lens(c, P, bright=1.0): c.put(P, (.30, .014, .010), .10, 0, base=-3)
@lamp
def lp_tail_a():
    """Wide tail lamp: outer end left, two light bars, white and amber fields below."""
    c = glow(Cell(420, 160, 1.2, (.14, .008, .007), .10, .1)); c.put(c.rr(-5, -5, 440, 180, 0), (.13, .008, .007), .1, .1, base=-10)
    for i in range(42): c.put(c.rr(4 + i * 10, 6, 7.6, 148, 2), (.17, .010, .008), .10, .25, base=-11, up=3, bev=3.8)
    for y, a, b in ((38, 30, 404), (78, 16, 404)): c.put(c.seg(a, y, b, y, 11), (.42, .026, .018), .08, 0, base=-4, up=6, bev=11); shine(c, c.seg(a, y, b, y, 13), (.40, .010, .004), 12); shine(c, c.seg(a, y, b, y, 6), (1, .10, .04), 6)
    c.put(c.rr(232, 104, 172, 42, 6), (.44, .45, .46), .1, .5, base=-7); [c.put(c.rr(236 + i * 9.4, 107, 7.6, 36, 1.5), (.56, .57, .58), .09, .55, base=-7, up=2, bev=3.6) for i in range(18)]; c.put(c.rr(40, 104, 184, 42, 6), (.50, .17, .02), .11, .1, base=-7); [c.put(c.rr(44 + i * 10, 107, 8, 36, 1.5), (.60, .21, .03), .1, .1, base=-7, up=2, bev=3.6) for i in range(18)]
    c.put(np.abs(c.rr(3, 3, 414, 154, 10)) - 2, (.02, .02, .021), .3, 0, base=-2); return c
@lamp
def lp_tail_b():
    """Upright tail lamp for vans, trucks and tall cars."""
    c = glow(Cell(150, 400, 1.0, (.17, .010, .008), .1, .1)); c.put(c.rr(-5, -5, 170, 420, 0), (.17, .010, .008), .1, .1, base=-8)
    for i in range(16): c.put(c.rr(5 + i * 9, 6, 7, 388, 2), (.20, .012, .009), .1, .2, base=-9, up=3, bev=3.5)
    c.put(c.rr(14, 16, 122, 108, 26), (.40, .024, .016), .08, 0, base=-4, up=9, bev=26); shine(c, c.rr(14, 16, 122, 108, 26), (.55, .014, .005), 26); shine(c, c.rr(44, 46, 62, 48, 20), (1, .12, .05), 26)
    c.put(c.rr(14, 142, 122, 74, 12), (.55, .19, .025), .1, .1, base=-5, up=6, bev=14); c.put(c.rr(14, 228, 122, 66, 12), (.50, .51, .52), .09, .5, base=-5, up=6, bev=14)
    for i in range(12): c.put(c.rr(17 + i * 10, 145, 8, 146, 1.5), None, up=1.2, bev=3.6)
    c.put(np.abs(c.rr(3, 3, 144, 394, 10)) - 2, (.02, .02, .021), .3, 0, base=-2); return c
@lamp
def lp_round():
    c = glow(Cell(110, 110, 1.4, (.02, .02, .021), .5, 0)); c.put(c.ci(55, 55, 53), (.016, .016, .017), .4, 0, base=-3); c.put(np.abs(c.ci(55, 55, 45)) - 3, **CHR, up=3, bev=3); r = np.hypot(c.X - 55, c.Y - 55); c.put(c.ci(55, 55, 41), **CHR, base=-18); c.z = np.where(r < 41, -30 + r * r * .012, c.z)
    for i in range(9): c.put(np.maximum(c.ci(55, 55, 41), np.abs(c.X - 19 - i * 9) - .5), (.45, .46, .47), .1, .9, up=1, bev=.5)
    c.put(c.ci(55, 55, 10), (.5, .51, .53), .1, .8, up=5, bev=9); shine(c, c.ci(55, 55, 41), (.45, .47, .5), 18); shine(c, c.ci(55, 55, 24), (1, 1, 1), 22); return c
@lamp
def lp_third():
    c = glow(Cell(320, 26, 1.0, (.16, .010, .008), .1, .1)); [(c.put(c.rr(4 + i * 15.6, 4, 13, 18, 2), (.24, .014, .010), .1, .2, up=2.4, bev=6), shine(c, c.ci(10.5 + i * 15.6, 13, 6.5), (1, .05, .02), 6)) for i in range(20)]; return c
@lamp
def lp_side():
    """Side markers: amber left, red right."""
    c = glow(Cell(160, 40, 1.4, BLK, .4, 0))
    for x, col, e in ((2, (.62, .22, .03), (1, .34, .02)), (82, (.32, .014, .010), (1, .04, .015))): c.put(c.rr(x, 2, 76, 36, 8), col, .11, .1, base=0, up=5, bev=12); [c.put(c.rr(x + 5 + i * 8.4, 6, 6.6, 28, 1.5), None, up=1.4, bev=3) for i in range(8)]; shine(c, c.rr(x + 4, 5, 68, 30, 7), e, 10)
    return c
def plate(txt, ink, band, ground=(.60, .60, .57)):
    """License plate, 305 x 152 mm: pressed letters on a white sheet with a colored band."""
    c = glow(Cell(305, 152, .72, ground, .38, 0)); c.put(c.Y - 27, band, .38, 0); c.put(np.abs(c.rr(5, 5, 295, 142, 9)) - 1.6, ink, up=1.6, bev=1.6); c.text(152, 15.5, 15, "COUPON COUNTY", (.72, .72, .69)); c.text(152, 137, 11, "WHILE SUPPLIES LAST", ink); c.text(152, 82, min(78, 100 * 268 / ImageFont.truetype(FONT, 100).getlength(txt)), txt, ink, rough=.3, up=2.2)
    [c.put(c.ci(x, y, 5.5), (.30, .30, .31), .35, .8, up=2, bev=4) or c.put(c.rr(x - 4, y - .7, 8, 1.4, 0), (.05, .05, .05)) for x in (45, 260) for y in (16, 137)]; return c
@lamp
def lp_plate_a(): return plate("4A-DEAL", (.006, .055, .040), (.006, .075, .055))
@lamp
def lp_plate_b(): return plate("NO-RTRN", (.035, .012, .045), (.60, .16, .02))
@lamp
def lp_plate_c(): return plate("BF 1126", (.008, .020, .085), (.010, .035, .16))
@lamp
def lp_plate_d(): return plate("L8R-GTR", (.02, .02, .02), (.085, .012, .008), (.62, .42, .05))
def rim_face(c, x, y, R, bolts=5):
    c.put(c.ci(x, y, 34), (.40, .405, .41), .26, .95, base=-4, up=6, bev=14); [c.put(c.ci(x + 24 * math.cos(a), y + 24 * math.sin(a), 5.2), (.05, .05, .052), .5, .5, base=-5) or c.put(c.ngon(x + 24 * math.cos(a), y + 24 * math.sin(a), 4.2, 6, a), **STL, base=-4, up=2, bev=1.5) for a in [math.tau * i / bolts - math.pi / 2 for i in range(bolts)]]; c.put(c.ci(x, y, 13), (.03, .031, .033), .3, 0, base=1, up=3, bev=8); c.put(np.abs(c.ci(x, y, 11)) - .8, **CHR, up=.5)
@lamp
def lp_rim_a():
    """Alloy wheel, five split spokes, seen from outside; 432 mm across."""
    c = glow(Cell(432, 432, .62, (.008, .008, .009), .7, 0)); x = y = 216; c.put(c.ci(x, y, 150), (.09, .085, .08), .45, .9, base=-70); c.put(np.abs(c.ci(x, y, 100)) - 50, None, up=0); [c.put(c.seg(x, y, x + 148 * math.cos(a), y + 148 * math.sin(a), 1.2), (.03, .03, .03)) for a in np.linspace(0, math.tau, 24, endpoint=False)]
    c.put(-c.ci(x, y, 158), (.012, .012, .013), .6, .2, base=-55); c.put(np.abs(c.ci(x, y, 200)) - 15, (.42, .425, .43), .24, .95, base=-12, up=12, bev=9)
    for i in range(5):
        a = math.tau * i / 5 - math.pi / 2
        for s in (-1, 1): p = [(x + 30 * math.cos(a + s * .20), y + 30 * math.sin(a + s * .20)), (x + 196 * math.cos(a + s * .22), y + 196 * math.sin(a + s * .22))]; c.put(c.seg(*p[0], *p[1], 13), (.40, .405, .41), .25, .95, base=-14, up=10, bev=9)
    rim_face(c, x, y, 216); return c
@lamp
def lp_rim_b():
    """Plain steel wheel with a cap; 432 mm across."""
    c = glow(Cell(432, 432, .62, (.20, .202, .205), .42, .6)); x = y = 216; r = np.hypot(c.X - x, c.Y - y); c.z = -np.interp(r, [0, 70, 105, 150, 180, 200, 216], [14, 22, 6, 12, 44, 18, 0]).astype(np.float32)
    for i in range(10): a = math.tau * i / 10; p = c.el(x + 138 * math.cos(a), y + 138 * math.sin(a), 17, 17); c.put(p, (.005, .005, .005), .9, 0, base=-60); c.put(np.abs(p) - 1.4, None, up=1.5, bev=1.4)
    c.put(np.abs(c.ci(x, y, 206)) - 7, (.26, .262, .265), .35, .7, up=4, bev=6); rim_face(c, x, y, 216); c.put(c.ci(x, y, 40), (.23, .232, .235), .3, .8, up=6, bev=16); return c

def main():
    size = 1024; A = np.full((size, size, 3), .02, np.float32); N = np.zeros((size, size, 3), np.float32); N[..., 2] = 1; O = np.zeros((size, size, 3), np.float32); O[...] = (1, .5, 0); G = np.zeros((size, size, 3), np.float32); path = os.path.join(HERE, "depts_atlas.json"); atlas = json.load(open(path)); made = []
    for i, (n, f) in enumerate(LAMPS.items()): c = f(); a, nn, o = c.done(dirt=.12, seed=i, wear=0); e = cv2.resize(cv2.GaussianBlur(c.e, (0, 0), 2.0 / c.px), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA); made.append((n, c.w, c.h, a, nn, o, e)); print("drew", n, a.shape, flush=True)
    made.sort(key=lambda t: -t[3].shape[0]); x = y = 6; shelf = 0
    for n, w, h, a, nn, o, e in made:
        H, W = a.shape[:2]
        if x + W + 6 > size: x = 6; y += shelf + 12; shelf = 0
        assert y + H + 6 <= size, (n, "does not fit", y, H); p = 6; pad = lambda q: cv2.copyMakeBorder(q, p, p, p, p, cv2.BORDER_REPLICATE)
        for S, q in ((A, a), (N, nn), (O, o), (G, e)): S[y - p:y + H + p, x - p:x + W + p] = pad(q)
        atlas[n] = dict(sheet="dp_lamp", rect=[x, y, W, H], m=[w / 1000, h / 1000]); shelf = max(shelf, H); x += W + 12
    print("used height", y + shelf); tl.save("dp_lamp", A, N, O[..., 0], O[..., 1], O[..., 2], emissive=np.clip(G, 0, 1)); json.dump(atlas, open(path, "w"), indent=0)
if __name__ == "__main__": main()

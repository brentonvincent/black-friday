"""Free Delivery - the rocket launcher. A country mailbox with a red flag, carried on a folded moving blanket, held by the handle of a cordless drill. In front of it,
on two drawer slides, a parcel somebody armored with slotted shelf angle and shipping straps: four mailing tubes with a rocket each, and a lit doorbell button on every
nose. Four shots, then the whole parcel comes off forward and down and a new one goes on. Also builds eq_rocket_small, one of the four in flight."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

ZC, W, FL = 119.0, 70.0, 46.0                                           # middle of the parcel, half width of the mailbox, its floor
EX, EY, EZ = -124.0, -215.0, 236.0                                      # the eye: left of the mailbox and above it
Y0, Y1, TU, TR = 128.0, 436.0, 33.5, 29.5                               # parcel from Y0 to Y1; tubes 2 x TU apart, radius TR
g = Gun("wpn_launcher")
g.part("mag", (0, Y0, ZC)); g.part("nose", (TU, Y1, ZC - TU), socket=False); g.part("noses", (0, Y1, ZC), socket=False); g.part("trigger", (0, 40, 16)); g.part("fly", (0, 0, ZC), name="eq_rocket_small", socket=False)
SD, ST, SB, CUT, ZP = "steel_dark", "steel", "steel_bright", "cutsteel", "zinc_plate"
TUBES = [(TU, ZC - TU), (-TU, ZC - TU), (TU, ZC + TU), (-TU, ZC + TU)]      # nose_0 .. nose_3: the last one leaves first
RZ = 124.0                                                              # where the round roof of the mailbox starts


def rivet(at, out, d, h): return place(lathe([(-.6, 0), (-.6, d / 2), (h * .55, d * .44), (h, d * .22), (h, 0)], axis="Z", seg=8), at, out)


def house(w, z0=FL, n=24): return [(-w, z0), (w, z0)] + [(w * math.cos(a), RZ + w * math.sin(a)) for a in np.linspace(0, math.pi, n)]


# ------------------------------------------------------------------ mailbox: sheet with rolled beads and a riveted floor, bulkhead at the front
bd = prism(house(W), -302, 123, "Y"); cut(bd, prism(house(W - 1.8, FL + 1.8), 104, 140, "Y")); g.add("body", bd, "zinc", bevel=.5, tag="box", uv=1.05)
for y, r in ((-286, 3.4), (-154, 2.6), (102, 3.4)): g.add("body", prism(house(W + r * .62, FL - .5), y - r, y + r, "Y"), "zinc", bevel=r * .55, seg=2, tag="bead", uv=.9)
for s in (-1, 1):
    g.add("body", box((s * (W + .7), -89, FL + 7), (1.8, 382, 12)), "zinc", bevel=.4, tag="flange", uv=.8)
    for y in range(-270, 90, 30): g.add("body", rivet((s * (W + 1.4), y, FL + 7), (s, 0, 0), 5.4, 1.5), ZP, tag="rivet", share="rivet")
g.add("body", prism(house(W - 1.9, FL + 1.9), 97, 104.5, "Y"), SD, bevel=.4, tag="bulkhead", uv=.8)
for x, z in TUBES: g.add("body", tube((x, 104, z), 26.5, 22.5, 4.4, "Y", 20), "rubber", tag="gasket", share="gasket", uv=.6); g.add("body", cyl((x, 103, z), 4.6, 6.5, "Y", 12, .8), "brass", tag="contact", share="contact")

# ------------------------------------------------------------------ rear door with four stove pipes, hinge, latch tab
dr = prism(house(W + 3.4, FL - 1.0), -312, -297, "Y"); hole = [cyl((x * .92, -330, z * .92 + ZC * .08), 25.5, 60, "Y", 32) for x, z in TUBES]; cut(dr, *hole); g.add("body", dr, "zinc", bevel=1.6, seg=2, tag="door", uv=1.05)
for x, z in TUBES:
    c = (x * .92, 0, z * .92 + ZC * .08); g.add("body", lathe([(-324.4, 24.0), (-323.6, 27.2), (-321, 27.0), (-318.6, 28.6), (-311, 28.8), (-308, 26.0), (-262, 26.0), (-262, 24.0)], c, seg=28, closed=True), "steel_worn", tag="vent", share="vent", uv=1.0); g.add("body", cyl((c[0], -264, c[2]), 24.5, 4, "Y", 20), SD, tag="ventend", share="ventend", uv=.4)
for x0 in (-46, -12, 22): g.add("body", cyl((x0, -305, FL - 3.4), 3.8, 24, "X", 14, .5), ZP, tag="hinge", share="hinge")
g.add("body", cyl((-48, -305, FL - 3.4), 1.7, 96, "X", 8, .3), SB, tag="hinge")
lt = prism(fillet([(-10, RZ + W - 14, 2), (10, RZ + W - 14, 2), (10, RZ + W + 9, 7), (-10, RZ + W + 9, 7)]), -315.4, -312.2, "Y"); cut(lt, prism(stadium(-3.6, RZ + W + 1, 3.6, RZ + W + 1, 3.0), -320, -308, "Y")); g.add("body", lt, SB, bevel=.7, tag="handle")
g.add("body", box((0, -307, RZ + W + 1.6), (24, 16, 3.4)), SB, bevel=.8, tag="handle"); [g.add("body", rivet((x, -314, RZ + W - 9), (0, -1, 0), 4.6, 1.6), ZP, tag="rivet", share="rivet") for x in (-5.4, 5.4)]

# ------------------------------------------------------------------ flag: far enough ahead that it stays a narrow strip beside the sight
g.add("body", prism(fillet([(54, 104, 4), (78, 104, 4), (78, 140, 6), (54, 140, 6)]), -W - 2.4, -W + 1), ZP, bevel=.5, tag="flagplate"); g.add("body", bolt((-W - 6.4, 66, 122), (-1, 0, 0), 9, 3.4, kind="slot"), SB, tag="flagbolt"); g.add("body", cyl((-W - 6.6, 66, 122), 6.6, 5, "X", 18, .5), SB, tag="flagbolt")
for z in (110, 134): g.add("body", rivet((-W - 2.4, 66, z), (-1, 0, 0), 4.6, 1.4), ZP, tag="rivet", share="rivet")
fl = prism(fillet([(60, 115, 6), (72, 115, 6), (72, 175, 2), (112, 175, 3), (112, 205, 3), (60, 205, 2)]), -W - 6.2, -W - 4.6); g.add("body", fl, "flag_red", bevel=.35, tag="flag", uv=1.4)

# ------------------------------------------------------------------ drawer slides that carry the parcel, front grip
for s in (-1, 1):
    r = prism([(s * 50, FL - 8), (s * 68, FL - 8), (s * 68, FL + 4), (s * 65.5, FL + 4), (s * 65.5, FL - 5.6), (s * 52.5, FL - 5.6), (s * 52.5, FL - .4), (s * 50, FL - .4)][::s], -150, 262, "Y"); g.add("body", r, ZP, bevel=.4, tag="slide", uv=.9)
    g.add("body", box((s * 59, 262, FL - 3), (17, 4, 9)), "rubber", bevel=.8, tag="stop", share="stop")
YG = 188.0
for y, w in ((YG, 46), (-128, 30)): g.add("body", box((0, y, FL - 10.2), (134, w, 4.4)), ST, bevel=.8, tag="bridge")
rib = [(FL - 12, 0), (FL - 12, 20), (FL - 17, 21.5), (FL - 21, 19), (FL - 24, 15)] + [q for k in range(7) for q in ((FL - 28 - 9.4 * k, 14.6), (FL - 30.4 - 9.4 * k, 16.6), (FL - 34.6 - 9.4 * k, 16.6), (FL - 37 - 9.4 * k, 14.6))] + [(FL - 97, 15.4), (FL - 101, 18.6), (FL - 107, 18.6), (FL - 109, 16), (FL - 109, 0)]
g.add("body", lathe(rib, (0, YG, 0), "Z", 22), "rubber", tag="bar", uv=1.0)
for y in (YG - 17, YG + 17): [g.add("body", bolt((x, y, FL - 12.4), (0, 0, -1), 8, 5), SB, share="gb", tag="bolt") for x in (-40, 40)]
for y in (-134, -122): [g.add("body", bolt((x, y, FL - 12.4), (0, 0, -1), 6, 3.4), SB, share="gb2", tag="bolt") for x in (-59, 59)]

# ------------------------------------------------------------------ cordless drill: motor housing cut flat under the floor, torque ring, handle, battery, trigger, direction switch
hs = s_ext([(-58, 14, 9), (-52, 39, 5), (70, 39, 6), (78, 28, 8), (74, 19, 8), (24, 17, 10), (-20, 6, 16)], -21, 21, r=6); gr = s_grip((0, 14, 30), (0, -19, -62), [(0, 25, 26, 15.5), (.16, 22, 25, 15.6), (.4, 24, 25, 16.6), (.65, 23, 25, 16.4), (.9, 24, 26, 17), (1, 27, 28, 18)], 2.5, 4); ft = s_box((-29, -58, -72), (29, 34, -56), 6)
shell = s_sub(s_add(hs, gr, ft, k=9), s_box((-5.2, 18, 0), (5.2, 60, 26), 1), k=.8)
mold(g, "body", shell, (-32, -62, -76), (32, 82, 42), "plastic_green", vox=1.5, tris=2000, tag="grip", uv=1.1)
def soft(p):                                                                # rubber on the back of the handle, a hair higher than the green shell
    w = np.array((0, -33.0, -92.0)); w /= np.linalg.norm(w); t = (p - np.array((0, 14, 30))) @ w; u = (p - np.array((0, 14, 30)))[:, 1] - t * w[1]
    return np.maximum.reduce([shell(p) - 1.0 + .55 * np.clip((np.abs((t / 5.0) % 1 - .5) * 2 - .5) / .3, 0, 1), -(t - 14.0), t - 82.0, u - 4.0 + .035 * (t - 48) ** 2 / 10, p[:, 2] - 21.0 - .35 * p[:, 1]])
mold(g, "body", soft, (-22, -62, -58), (22, 26, 34), "rubber", vox=1.25, tris=1500, tag="soft", uv=1.0)
g.add("body", lathe([(70, 0), (70, 14.4), (75, 15.6), (90, 15.6), (92, 14.4), (92, 11), (98, 10.2), (100, 8.4), (100, 0)], (0, 0, 24), "Y", 30), "plastic_black", tag="torque", uv=1.1); g.add("body", knurl_ring((0, 76.5, 24), 15.6, 6.5, 14, "Y", .7), "plastic_black", tag="torque")
bt = s_sub(s_box((-31, -62, -112), (31, 38, -69), 7), s_box((-40, -70, -90), (40, 50, -87.6), .4), k=1.0); mold(g, "body", bt, (-32, -63, -113), (32, 39, -68), "plastic_black", vox=1.6, tris=1000, tag="battery", uv=1.0)
for s in (-1, 1): g.add("body", box((s * 31.2, 24, -80), (2.6, 18, 11)), "plastic_red", bevel=1.0, tag="release", share="release")
g.add("body", box((0, 4, FL - 8.4), (40, 100, 5)), ST, bevel=.8, tag="mount")
for s in (-1, 1): [g.add("body", bolt((s * 20.4, y, 31), (s, 0, 0), 5.0, 1.6, kind="torx"), SB, share="shellscrew", tag="bolt") for y in (-38, 58)]
tg = prism(fillet([(24, 27), (43, 27, 2), (44.5, 18, 8), (41.5, 9, 8), (45, .5, 3), (39, -2.5, 3), (24, -1)]), -4.9, 4.9); g.add("trigger", tg, "plastic_red", bevel=1.4, seg=2, tag="trigger")
g.add("body", cyl((-24.5, 30, 27), 4.4, 49, "X", 14, .8), "plastic_black", tag="switch")

# ------------------------------------------------------------------ doorbell wire from the drill through the wall of the mailbox
g.add("body", place(lathe([(-1, 0), (-1, 7.2), (2.0, 7.2), (3.2, 5.6), (3.2, 0)], axis="Z", seg=18), (-W, -62, 104), (-1, 0, 0)), "rubber", tag="grommet")
wp = spline([(-14, -52, 27), (-34, -56, 27), (-54, -60, 30), (-70, -62, 34), (-78.5, -62, 46), (-76.5, -62, 66), (-76.8, -62, 88), (-79, -62, 101), (-73, -62, 104.4), (-68, -62, 104.4)], 5)
for k, m in ((0, "wire_red"), (math.pi, "wire_white")): g.add("body", drag([p + 1.35 * np.array((0, math.cos(i * .85 + k), math.sin(i * .85 + k))) for i, p in enumerate(wp)], ngon(0, 0, 1.25, 6)), m, tag="wire", uv=.8)
g.add("body", box((-W - 3.6, -62, 74), (6.6, 14, 5.4)), "plastic_white", bevel=1.0, tag="clip")

# ------------------------------------------------------------------ shoulder rest: a folded moving blanket under two straps
pd = s_ext([(-292, FL - 1, 4), (-292, FL - 17, 9), (-262, FL - 28, 40), (-222, FL - 26, 50), (-182, FL - 24, 40), (-160, FL - 14, 9), (-160, FL - 1, 4)], -58, 58, r=8)
def quilt(p):
    a, b = ((p[:, 1] + p[:, 0]) / 26.0) % 1 - .5, ((p[:, 1] - p[:, 0]) / 26.0) % 1 - .5; fold = 1.4 * np.exp(-((p[:, 2] - (FL - 13)) / 1.3) ** 2) * np.clip((np.abs(p[:, 0]) - 48) / 6, 0, 1)
    return pd(p) + 1.8 * np.exp(-(a * 13.0) ** 2) + 1.8 * np.exp(-(b * 13.0) ** 2) + 1.6 * fold
mold(g, "body", quilt, (-60, -294, FL - 32), (60, -158, FL + 1), "blanket", vox=1.9, tris=2100, tag="pad", uv=.85)
def around(y, w, t, low, tag, mat):
    lo = house(W + 1.0, FL - low, 24); q = [(x, y, z) for x, z in fillet([(lo[0][0], lo[0][1], 7), (lo[1][0], lo[1][1], 7)] + lo[2:], tol=.4)]; g.add("body", drag(q, [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)], True, up=(0, 1, 0)), mat, tag=tag, uv=.95)
def cambuckle(y, z):
    """Cam buckle on the left wall: frame, toothed cam with a thumb plate, loose end of the strap."""
    x = -W - 2.2; f = prism(fillet([(y - 17, z - 13, 3), (y + 17, z - 13, 3), (y + 17, z + 13, 3), (y - 17, z + 13, 3)]), x - 3.2, x); cut(f, box((x, y, z - 6.5), (12, 26, 4.4)), box((x, y, z + 6.5), (12, 26, 4.4))); g.add("body", f, ZP, bevel=.6, tag="buckle", share="buckle")
    c = prism(fillet([(x - 2.6, z - 2, 1), (x - 9.6, z + 8, 2), (x - 8.2, z + 13, 1), (x - 5.6, z + 12, 1), (x - 1.2, z + 3, 1)]), y - 11.5, y + 11.5, "Y"); g.add("body", c, SB, bevel=.7, tag="buckle", share="cam")
for y in (-262, -200): around(y, 25, 1.8, 29, "strap", "webbing_grey")
cambuckle(-200, 104); cambuckle(-262, 104)

# ------------------------------------------------------------------ reflex sight: a clear price tag holder in a steel frame, on a bent shelf bracket
YS = 14.0
br = prism(fillet([(-W - 3.8, 84, 1), (-W - 3.8, 163, 8), (-W - 18.5, EZ - 29.8, 9), (EX - 28, EZ - 29.8, 1), (EX - 28, EZ - 26.2, 1), (-W - 16.5, EZ - 26.2, 12), (-W - .3, 165, 10), (-W - .3, 84, 1)][::-1]), YS - 13, YS + 13, "Y")
cut(br, prism(stadium(EX - 14, YS, EX + 14, YS, 3.0), EZ - 40, EZ - 20, "Z"), prism(stadium(YS, 136, YS, 152, 3.4), -W - 12, -W + 4)); g.add("body", br, CUT, bevel=.55, tag="arm", uv=1.2)
for z in (96, 118): g.add("body", bolt((-W - 3.8, YS, z), (-1, 0, 0), 8, 4.4), SB, share="armb", tag="bolt"); g.add("body", cyl((-W - 5.2, YS, z), 8.0, 1.5, "X", 18, .3), ZP, share="armw", tag="bolt")
fr = prism(fillet([(EX - 28, EZ - 26, 2), (EX + 28, EZ - 26, 2), (EX + 28, EZ + 24, 6), (EX - 28, EZ + 24, 6)]), YS - 5, YS + 5, "Y"); cut(fr, prism(fillet([(EX - 25.2, EZ - 22.2, 2), (EX + 25.2, EZ - 22.2, 2), (EX + 25.2, EZ + 21.2, 4), (EX - 25.2, EZ + 21.2, 4)]), YS - 9, YS + 9, "Y")); g.add("body", fr, SD, bevel=.6, tag="frame", uv=1.5)
for s in (-1, 1): g.add("body", box((EX + s * 26.6, YS - 5.4, EZ - 16), (3.4, 1.6, 7)), ZP, bevel=.4, tag="clamp", share="clamp"); g.add("body", box((EX + s * 26.6, YS - 5.4, EZ + 13), (3.4, 1.6, 7)), ZP, bevel=.4, tag="clamp", share="clamp")
g.add("body", box((EX, YS + 1, EZ - .5), (51.0, 1.6, 43.8)), "glass", tag="pane", material="optic_glass", uv=.3)
g.add("body", tube((EX, YS - .5, EZ), 9.0, 8.1, .5, "Y", 48), "paint_orange", tag="ring", material="wpn_glow_orange", uv=.3); g.add("body", cyl((EX, YS - .5, EZ), .85, .5, "Y", 12), "paint_orange", tag="ring", material="wpn_glow_orange", uv=.3)
g.add("body", knob((EX, YS, EZ - 38), 7.6, 8.2, 12, "Z", .7), "brass", tag="thumb"); g.add("body", cyl((EX, YS, EZ - 31), 2.6, 4, "Z", 10), SB, tag="thumb")

# ------------------------------------------------------------------ toolbox latches: plate, lever, wire bail; the hook sits on the parcel
for s in (-1, 1):
    x = s * W; g.add("body", box((x + s * 1.6, 86, 82), (3.2, 34, 30)), ZP, bevel=.9, tag="latch", share=f"latchb{s}"); [g.add("body", rivet((x + s * 3.2, yy, zz), (s, 0, 0), 4.4, 1.3), ZP, tag="rivet", share="rivet") for yy in (73.5, 98.5) for zz in (71.5, 92.5)]
    sec = [(x + s * a, y) for y, a in ((66, 7.6), (68, 9.4), (74, 6.6), (92, 7.2), (104, 7.2), (104, 4.4), (92, 4.0), (74, 3.4), (69, 5.8))]; sec = sec if s < 0 else sec[::-1]; g.add("body", prism(sec, 74.5, 89.5, "Z"), SB, bevel=.6, tag="latch", share=f"lever{s}")
    bail = fillet([(97, 91.4, 1), (142.4, 91.4, 3), (142.4, 72.6, 3), (97, 72.6, 1)]); g.add("body", sweep([(x + s * 6.0, a, b) for a, b in bail], 1.5, 7, True), SB, tag="bail", share="bail")
    g.add("mag", prism([(x + s * a, y) for y, a in ((132, 3.0), (150, 3.0), (150, 4.8), (141.6, 4.8), (141.6, 9.4), (137.6, 9.4), (136.4, 4.8), (132, 4.8))][::-s], 75, 89, "Z"), SB, bevel=.5, tag="catch", share=f"catch{s}")

# ------------------------------------------------------------------ the parcel: carton, mailing tubes, tape
bx_ = box2((-W + 1, Y0 + 3, ZC - W + 1), (W - 1, Y1 - 4, ZC + W - 1)); cut(bx_, *[cyl((x, Y0 - 20, z), TR + .1, Y1 - Y0 + 60, "Y", 32) for x, z in TUBES]); g.add("mag", bx_, "carton", bevel=1.2, seg=2, tag="carton", uv=1.0)
for x, z in TUBES: g.add("mag", tube((x, Y0 + 1, z), TR, TR - 2.6, Y1 - Y0 - 1.4, "Y", 32), "mailtube", tag="tube", share="tube", uv=.7)
A = W + 2.6                                                             # outside of the angle frame
Q = lambda ob, k: rot(ob, 90 * k, "Y", (0, 0, ZC))                      # the same thing on the next side of the parcel: 0 left, 1 top, 2 right, 3 bottom
g.add("mag", box((0, (Y0 + 6 + Y1 - 58) / 2, ZC + W - .7), (50, Y1 - 58 - Y0 - 6, 1.0)), "packtape", tag="tape", uv=1.0); g.add("mag", box((0, (Y0 + 6 + Y1 - 58) / 2, ZC - W + .7), (50, Y1 - 58 - Y0 - 6, 1.0)), "packtape", tag="tape", uv=.7)
for k in range(4): g.add("mag", Q(box((-W + .45, Y0 + 33, ZC), (1.5, 50, 118)), k), "packtape", tag="tape2", uv=.9)
FA = {0: 11, 1: 4, 2: 8, 3: 15}                                         # the front flaps are folded out over the frame; each stands off a little differently
for k, a in FA.items():
    e = 56 * math.tan(math.radians(a)); x0 = -A - .6; L = prism(fillet([(-63.8, Y1 - 1.2), (-63.8, Y1 + 1.8), (x0 - 2.6, Y1 + 1.8, 2.4), (x0 - 3.2 - e * .30, Y1 - 24, 14), (x0 - 3.2 - e, Y1 - 57.0), (x0 - .4 - e, Y1 - 57.4), (x0 - .4 - e * .30, Y1 - 24, 14), (x0, Y1 - 1.2)][::-1]), ZC - 50, ZC + 50, "Z")
    for s in (-1, 1): cut(L, prism([(Y1 - 14, ZC + s * 50.2), (Y1 - 80, ZC + s * 42), (Y1 - 80, ZC + s * 60), (Y1 - 14, ZC + s * 60)][::s], -A - 60, -A + 30))
    g.add("mag", Q(L, k), "carton", bevel=.5, tag=f"flap{k}", uv=1.1)
# ------------------------------------------------------------------ slotted shelf angle round it, bolted squares at both ends
for sx in (-1, 1):
    for sz in (-1, 1):
        L = prism([(sx * A, ZC + sz * A), (sx * (A - 19), ZC + sz * A), (sx * (A - 19), ZC + sz * (A - 2.2)), (sx * (A - 2.2), ZC + sz * (A - 2.2)), (sx * (A - 2.2), ZC + sz * (A - 19)), (sx * A, ZC + sz * (A - 19))][::sx * sz], Y0, Y1, "Y")
        at_ = range(int(Y0) + 40, int(Y1) - 30, 38); cut(L, *[prism(stadium(sx * (A - 10.5), y - 6.6, sx * (A - 10.5), y + 6.6, 2.9, 4), ZC + sz * A - 10, ZC + sz * A + 10, "Z") for y in at_], *[prism(stadium(y - 6.6, ZC + sz * (A - 10.5), y + 6.6, ZC + sz * (A - 10.5), 2.9, 4), sx * A - 10, sx * A + 10) for y in at_]); g.add("mag", L, "zinc", bevel=.4, tag="angle", uv=1.0, where=lambda q: not (A - 14 < min(abs(q.x), abs(q.z - ZC)) < A - 7))
for y in (Y0 + 1.4, Y1 - 3.6):
    q = prism(fillet([(-A, ZC - A, 2), (A, ZC - A, 2), (A, ZC + A, 2), (-A, ZC + A, 2)]), y, y + 2.2, "Y"); cut(q, prism(fillet([(-A + 13, ZC - A + 13, 3), (A - 13, ZC - A + 13, 3), (A - 13, ZC + A - 13, 3), (-A + 13, ZC + A - 13, 3)]), y - 5, y + 9, "Y")); g.add("mag", q, "zinc", bevel=.4, tag="square", uv=1.0)
    for sx in (-1, 1):
        for sz in (-1, 1): o = -1 if y < 200 else 1; g.add("mag", bolt((sx * (A - 7), y + (2.2 if o > 0 else 0), ZC + sz * (A - 7)), (0, o, 0), 5.6, 3.6), SB, share="fb", tag="bolt")
        g.add("mag", bolt((sx * A, y + (10 if y < 200 else -8), ZC + 62), (sx, 0, 0), 5.6, 3.6), SB, share="fb", tag="bolt")
for y in (204, 356):
    q = [(x, y, z) for x, z in fillet([(-A - 1, ZC - A - 1, 5), (A + 1, ZC - A - 1, 5), (A + 1, ZC + A + 1, 5), (-A - 1, ZC + A + 1, 5)], tol=.3)]; g.add("mag", drag(q, [(-.9, -13), (.9, -13), (.9, 13), (-.9, 13)], True, up=(0, 1, 0)), "webbing", tag="webbing", uv=1.0)


def ratchet(y, z):
    """Ratchet of the front strap: two cheeks with teeth, spool, handle folded down, loose end."""
    x = -A - 2.0
    for s in (-1, 1):
        g.add("mag", prism(fillet([(x, z - 21, 2), (x - 9, z - 21, 4), (x - 15, z - 4, 8), (x - 15, z + 9, 8), (x - 6, z + 19, 4), (x, z + 19, 2)][::-1]), y + s * 15.4 - 1.1, y + s * 15.4 + 1.1, "Y"), ZP, bevel=.4, tag="ratchet", share=f"cheek{s}")
        w = [(x - 7 + r * math.cos(t), z + 4 + r * math.sin(t)) for i, t in enumerate(np.linspace(0, 2 * math.pi, 23)[:-1]) for r in ((9.4 if i % 2 else 7.2),)]; g.add("mag", prism(w, y + s * 13.2 - .8, y + s * 13.2 + .8, "Y"), SB, tag="ratchet", share=f"wheel{s}")
        g.add("mag", prism(fillet([(x - 3, z + 9, 3), (x - 12, z + 9, 3), (x - 17.6, z - 18, 3), (x - 15.4, z - 31, 2), (x - 9.6, z - 31, 2), (x - 9.0, z - 14, 4)]), y + s * 18.4 - .9, y + s * 18.4 + .9, "Y"), SB, bevel=.4, tag="ratchet", share=f"arm{s}")
    g.add("mag", cyl((x - 7, y - 21, z + 4), 4.2, 42, "Y", 14, .6), SB, tag="ratchet"); g.add("mag", cyl((x - 7, y - 12.4, z + 4), 7.4, 24.8, "Y", 18), "webbing", tag="spool", uv=.8); g.add("mag", box((x - 13.2, y, z - 27), (6.4, 38.6, 9)), "plastic_red", bevel=1.6, seg=2, tag="ratchet"); g.add("mag", box((x - 2.4, y, z - 17), (3.4, 29.6, 6)), ZP, bevel=.8, tag="ratchet")
    tail = [(x - 1.4, y, z - 20), (x - 3.0, y + .4, z - 32), (x - 3.4, y + 1.0, z - 44), (x - 6.4, y + 2.0, z - 56), (x - 11, y + 3.4, z - 64)]; g.add("mag", drag(spline(tail, 5), [(-12, -.8), (12, -.8), (12, .8), (-12, .8)], up=(-1, 0, 0)), "webbing", tag="tail", uv=.9)
ratchet(356, ZC - 2)
bk = prism(fillet([(204 - 17, ZC - 14, 3), (204 + 17, ZC - 14, 3), (204 + 17, ZC + 14, 3), (204 - 17, ZC + 14, 3)]), -A - 5.0, -A - 2.0); cut(bk, box((-A - 3, 204, ZC - 7), (12, 27, 4.6)), box((-A - 3, 204, ZC + 7), (12, 27, 4.6))); g.add("mag", bk, ZP, bevel=.6, tag="buckle2")


# ------------------------------------------------------------------ the rockets
def rocket(part, x, z, y, whole):
    """y = front edge of the tube; the nose stands out in front of it."""
    A_ = lambda ob, mat, tag, sh, **k: g.add(part, ob, mat, tag=tag, share="rk_" + sh, **k); at = (x, 0, z); R = TR - 3.4
    A_(lathe([(y - 34, 0), (y - 34, R), (y - 6, R), (y + 6, R - 1.6), (y + 16, R - 7.4), (y + 21, R - 13), (y + 21, 0)], at, seg=32), "paint_red", "head", "head", uv=1.0)
    A_(lathe([(y - 3.2, R - .8), (y - 3.2, R + .55), (y + .8, R + .4), (y + .8, R - .8)], at, seg=32, closed=True), "paint_white", "band", "band"); A_(lathe([(y + 20, 0), (y + 20, 12.6), (y + 23.6, 12.6), (y + 25, 11.2), (y + 25, 8.2), (y + 23.6, 7.6), (y + 23.6, 0)], at, seg=28), "brass", "bezel", "bezel"); g.add(part, lathe([(y + 23, 0), (y + 23, 6.8), (y + 26, 6.4), (y + 27.4, 3.6), (y + 27.7, 0)], at, seg=18), "paint_white", tag="button", material="wpn_glow_orange", uv=.4)
    if not whole: return
    A_(lathe([(y - 34, 0), (y - 34, R), (y - 36, R + .8), (y - 38, R), (y - 236, R), (y - 240, R - 3), (y - 240, 0)], at, seg=32), ZP, "motor", "motor", uv=.9); A_(lathe([(y - 238, 0), (y - 238, 15), (y - 252, 13), (y - 276, 21), (y - 277, 19.4), (y - 256, 11), (y - 256, 0)], at, seg=28), "steel_worn", "nozzle", "nozzle", uv=.9)
    A_(tube((x, y - 228, z), R + 1.6, R - .2, 10, "Y", 32, .3), SB, "ferrule", "ferrule")
    for k in range(4): f = prism(fillet([(y - 232, R - 1), (y - 178, R - 1), (y - 226, R + 34, 3), (y - 254, R + 34, 3), (y - 246, R - 1)]), -.9, .9); rot(f, 90 * k + 45, "Y"); A_(move(f, (x, 0, z)), CUT, "fin", "fin", bevel=.3); q = box((0, y - 206, R + 1.4), (5.4, 40, 2.6)); rot(q, 90 * k + 45, "Y"); A_(move(q, (x, 0, z)), SB, "shoe", "shoe", bevel=.5)


rocket("nose", TU, ZC - TU, Y1, False)
for x, z in TUBES[1:]: rocket("noses", x, z, Y1, False)
rocket("fly", 0, ZC, 125.0, True)
g.marks.append(dict(kind="sleeve", image="your_order", at=(0, -9, ZC), axis=(0, 1, 0), up0=(0, 0, 1), h=164, r=TR - 3.4, only="motor", wear=.12, rough=.60, reach=1.0, thick=.05)); g.marks.append(dict(kind="heat", at=(0, 0, ZC), axis=(0, 1, 0), t=(-112, -152), only="nozzle", amount=.8))
for k, (x, z) in enumerate(TUBES): g.socket(f"nose_{k}", (x, Y1, z), on="mag")
g.socket("nozzle", (0, -152, ZC), fwd=(0, -1, 0), on="fly"); g.socket("tip", (0, 152, ZC), on="fly"); g.socket("grip", (-A, 262, ZC - 40), on="mag")

# ------------------------------------------------------------------ stickers, prints, stamps
UP = ((0, 0, 1), (1, 0, 0))                                             # on the roof, upright for the man who holds it
g.label("house_no", (0, -62, RZ + W), UP, 92, 36, reach=24, wear=.20, only="box"); g.label("no_junk", (-W, -27, 90), "L", 44, 26, rot=-3, reach=6, wear=.34, only="box"); g.label("back_door", (-W, -112, 74), "L", 76, 26, rot=1, reach=6, wear=.36, only="box"); g.label("back_door", (W, -112, 74), "R", 76, 26, reach=6, wear=.30, only="box")
g.emboss("wordmark", (-W, -111, 106), "L", 78, 13, depth=-.55, reach=8, only="box"); g.emboss("wordmark", (W, -74, 106), "R", 110, 18, depth=-.55, reach=8, only="box"); g.label("clear_tag", (W, 34, 92), "R", 62, 42, rot=5, reach=8, wear=.40, only="box")
g.label("ship_label", (-W + 1, 273, ZC + 1), "L", 100, 84, rot=1.2, reach=3, wear=.12, only="carton"); g.label("care", (W - 1, 262, ZC + 14), "R", 66, 45, rot=-4, reach=3, wear=.20, only="carton"); g.label("end_first_r", (W - 1, 292, ZC - 34), "R", 88, 32, reach=3, wear=.06, only="carton"); g.label("inspected", (0, Y1 - 4, ZC), "F", 28, 28, rot=12, reach=3, wear=.15, only="carton")
g.label("tape_print", (0, 254, ZC + W), "T", 244, 46, rot=90, reach=3, wear=.10, only="tape")
for k, n in enumerate("1 5 9 13 17 21".split()): a = math.radians(-60 - 24 * k); g.text(n, (15.6 * math.sin(a), 87.5, 24 + 15.6 * math.cos(a)), ((math.sin(a), 0, math.cos(a)), (math.cos(a), 0, -math.sin(a))), 3.0, depth=0, font="print", fill="white", reach=2.5, only="torque")
for sd, x in (("L", -31), ("R", 31)): g.label("volts", (x, -16, -101), sd, 46, 13, reach=4, wear=.12, only="battery"); g.text("VALUE CENTER TOOLS", (x * .7, -9, 31.5), sd, 3.3, depth=0, font="print", fill="white", alpha=.9, reach=8, only="grip")
for s in (-1, 1): g.groove([(-46, 24), (-40, 15)], "L" if s < 0 else "R", 2.0, 1.2, reach=5, only="grip", at=(s * 21, 0, 0)); g.groove([(-38, 24), (-32, 13)], "L" if s < 0 else "R", 2.0, 1.2, reach=5, only="grip", at=(s * 21, 0, 0)); g.groove([(-30, 24), (-24, 12)], "L" if s < 0 else "R", 2.0, 1.2, reach=5, only="grip", at=(s * 21, 0, 0))
g.marks.append(dict(kind="flute", at=(0, Y1 - 57, ZC), axis=(0, 1, 0), only=[f"flap{k}" for k in range(4)], pitch=6.4))
for at_, r, k, st in (((0, -330, ZC), 90, .85, "soot"), ((0, -286, ZC + 60), 70, .45, "soot"), ((-16, -10, -26), 46, .7, "rub"), ((16, -10, -26), 46, .6, "rub"), ((0, YG, -10), 60, .75, "rub"), ((0, 440, ZC), 95, .35, "soot"), ((-A, 262, ZC - 45), 60, .5, "dirt"), ((-A, 262, ZC - 60), 60, .6, "rub"), ((0, -220, 190), 70, .4, "rub"), ((0, -226, 20), 90, .5, "dirt"), ((-W, 86, 82), 40, .6, "rub"), ((W, 86, 82), 40, .6, "rub"), ((EX, YS, 210), 45, .5, "rub"), ((0, 40, FL), 110, .35, "dirt"), ((-W, -20, FL + 4), 90, .45, "dirt"), ((W, -20, FL + 4), 90, .45, "dirt")): g.wear(at_, r, k, st)
for y, x in ((-305, -40), (-305, 40), (-154, -W), (102, -W), (102, W), (-20, -W), (60, W)): g.marks.append(dict(kind="rust", at=(x, y, FL + 3), r=34, amount=.55, only=["box", "door", "bead", "flange"]))
g.marks.append(dict(kind="heat", at=(0, 0, ZC), axis=(0, 1, 0), t=(-296, -326), only="vent", amount=1.0))

# ------------------------------------------------------------------ sockets, views
g.socket("muzzle", (0, Y1 + 4, ZC)); g.socket("vent", (0, -324, ZC), fwd=(0, -1, 0)); g.socket("eject", (0, -324, ZC), fwd=(0, -1, 0)); g.socket("sight", (EX, YS, EZ - 26)); g.socket("iron_eye", (EX, EY, EZ)); g.socket("grip_r", (0, 0, 0)); g.socket("grip_l", (0, YG, -10)); g.socket("stock", (0, -226, FL - 27)); g.socket("under", (0, YG, FL - 12), up=(0, 0, -1))
g.extra.update(hidden=["fly"], clear_glass=True, mid=(0, 60, 110), hold=dict(pos=(.150, .330, -.270), yaw=1.6, pitch=1.4, roll=-1.0))
done(g, ((EX, EY, EZ), (-150, -330, 270)), drop=("noses",))

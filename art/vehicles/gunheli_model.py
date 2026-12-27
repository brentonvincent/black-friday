"""Attack helicopter of the Liquidators, our own design: a narrow delivery helicopter armored with sheet steel, one pilot behind flat van glass, two short wings with a gun under each,
an engine without its cowling, a repaired tail.   tools/room.sh 3 blender -b --factory-startup -P art/vehicles/gunheli_model.py -- <work folder>
Origin: on the ground between the skids. Writes <work>/gunheli.npz and .blend. Bones only separate the meshes: body, mount (built at y = 20) and gun (y = 30); gunheli_export.py moves them to their sockets."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vkit import *

ZONES = ["skin", "plate", "rust", "frame", "steel", "rubber", "hose", "glass", "lamp", "cabin", "seat", "crew", "panel", "engine", "hot", "tag", "shutter", "ammo", "drum", "gun", "bore", "core"]
K = VKit(ZONES); B = "body"; MOUNT, GUN = 20.0, 30.0; IN = lambda y: (0, y, 1.6 if y < 2.3 else 1.15)

# ------------------------------------------------------------------ hull: a table of six-cornered half sections. t runs from the middle of the belly (0) over belly edge (1), lower knee (2), upper knee (3), roof edge (4) to the middle of the roof (5)
ST = A([(3.36, .17, .98, .27, 1.05, 1.24, .20, 1.34), (2.84, .34, .72, .53, .93, 1.42, .43, 1.60), (2.40, .41, .62, .63, .89, 1.53, .47, 1.72), (2.06, .44, .58, .69, .88, 1.575, .56, 1.90), (1.40, .47, .55, .73, .88, 1.60, .535, 2.40), (.98, .48, .55, .74, .88, 1.61, .54, 2.45), (.28, .48, .55, .74, .88, 1.62, .54, 2.46), (-.88, .48, .56, .74, .90, 1.64, .54, 2.46), (-1.80, .40, .78, .63, 1.10, 1.76, .47, 2.46), (-2.44, .21, 1.56, .37, 1.70, 2.16, .27, 2.44)])[::-1]
def H(y, t, out=0.0):
    wb, zb, wm, zl, zu, wt, zt = [np.interp(y, ST[:, 0], ST[:, i]) for i in range(1, 8)]; q = [(0, zb), (wb, zb), (wm, zl), (wm, zu), (wt, zt), (0, zt)]; i = min(int(t), 4); f = t - i; a, b = A(q[i]), A(q[i + 1]); p = a + (b - a) * f; d = b - a; n = A([d[1], -d[0]]) / max(np.linalg.norm(d), 1e-6); p = p + n * out; return A([p[0], y, p[1]])
def quad(y0, y1, t0, t1): return [H(y0, t0), H(y1, t0), H(y1, t1), H(y0, t1)]
def skin(y0, y1, t0, t1, zone="skin", thick=.028, **k): return K.plate(quad(y0, y1, t0, t1), thick, zone, "r", out=IN((y0 + y1) / 2), **k)
def across(y0, y1, t, zone="skin", thick=.028, **k): a, b = H(y0, t), H(y1, t); return K.plate([a, b, flip(b), flip(a)], thick, zone, "c", out=IN((y0 + y1) / 2), **k)
def liner(y0, y1, t0, t1, zone="core", z0=-.022, z1=-.006): K.board(quad(y0, y1, t0, t1), z0, z1, zone, "r", IN((y0 + y1) / 2))

# belly, sides, roof. Seams run where sheets were riveted together; two of them are bare steel, the odd ones were bought cheap
YB = [3.36, 2.84, 2.40, 1.70, .98, .28, -.88, -1.80, -2.44]
for i, (a, b) in enumerate(zip(YB[:-1], YB[1:])): across(b, a, 1, "plate" if i == 4 else "skin"); liner(b, a, 0, 1)
for i, (a, b) in enumerate(zip(YB[:-1], YB[1:])): skin(b, a, 1, 2, "plate" if i in (2, 5) else "skin"); liner(b, a, 1, 2)
for a, b, z in ((3.36, 2.84, "skin"), (2.84, 2.40, "skin")): skin(b, a, 2, 3, z); skin(b, a, 3, 4, z); liner(b, a, 2, 4); across(b, a, 4, z); liner(b, a, 4, 5)
K.plate([H(2.40, 3), H(2.40, 4), H(2.28, 3.35), H(2.10, 3)], .026, "skin", "r", out=IN(2.3)); liner(2.06, 2.40, 2, 3); skin(2.06, 2.40, 2, 3)
liner(.98, 2.06, 2, 3); skin(.98, 2.06, 2, 3, lift=.004)                                                    # the pilot's door, below its window
skin(.28, .98, 2, 3); skin(.28, .98, 3, 4); liner(.28, .98, 2, 4); liner(.28, .98, 2, 4, "cabin", -.034, -.022)
for a, b in ((-.88, -1.80), (-1.80, -2.44)): skin(b, a, 2, 3); skin(b, a, 3, 4); liner(b, a, 2, 4)
for a, b in ((1.40, .28), (.28, -.88), (-.88, -1.80), (-1.80, -2.44)): across(b, a, 4, "skin"); liner(b, a, 4, 5)
K.plate([(-.18, 3.365, 1.00), (.18, 3.365, 1.00), (.275, 3.365, 1.06), (.275, 3.365, 1.24), (.205, 3.365, 1.335), (-.205, 3.365, 1.335), (-.275, 3.365, 1.24), (-.275, 3.365, 1.06)], .030, "skin", out=(0, 2, 1.2)); K.board([(-.18, 3.36, 1.00), (.18, 3.36, 1.00), (.275, 3.36, 1.24), (-.275, 3.36, 1.24)], -.02, -.004, "frame", out=(0, 2, 1.2))
for x in (.12,): K.lathe((x, 3.385, 1.165), Y, [(0, .098), (.030, .098), (.034, .088), (.014, .078)], "frame", B, 16, "r"); K.lathe((x, 3.398, 1.165), Y, [(0, .080), (.006, .05), (.008, 0)], "lamp", B, 14, "r")
# reinforcing strips over the seams, with bolt heads: what a workshop does when the sheet is too thin
for y in (2.40, .98, .28): K.beam(H(y, 2.05, .034), H(y, 2.95, .034), .055, .010, "frame", up=X, bevel=.002, side="r"); K.bolts([H(y, t, .038) for t in (2.12, 2.37, 2.63, 2.88)], X, .011, .009, side="r")
for y in (-1.80,): K.beam(H(y, 2.05, .034), H(y, 2.95, .034), .055, .010, "frame", up=X, bevel=.002, side="r"); K.bolts([H(y, t, .038) for t in (2.15, 2.5, 2.85)], X, .011, .009, side="r")

# ------------------------------------------------------------------ cockpit: flat panes in steel frames like a cash van
WB, WO, TB, TO = A([.45, 2.40, 1.725]), H(2.06, 3), A([.37, 1.55, 2.415]), A([.525, 1.40, 2.395])
def bar(p, q, w=.055, t=.045, side="r", zone="frame"): n = unit((p + q) / 2 - A([0, 1.55, 1.9])); K.beam(p, q, w, t, zone, up=n, bevel=.008, side=side)
bar(WB, TB); bar(WO, TO, .065); bar(flip(WB), WB, side="c"); bar(flip(TB), TB, .07, side="c"); bar(WB, WO, .06); bar(TB, TO, .07); K.beam((0, 2.405, 1.727), (0, 1.55, 2.417), .040, .035, "frame", up=(0, .6, .8), bevel=.006)
SW = [H(2.00, 3), H(1.02, 3), A([.545, 1.02, 2.38]), A([.533, 1.38, 2.375])]; bar(SW[0], SW[1], .05); bar(SW[1], SW[2], .06); bar(SW[2], SW[3], .06)
gl = lambda c, side="r": K.plate(c, .016, "glass", side, gap=.0, bevel=0, out=(0, 1.6, 1.9), lift=-.006)
gl([(.0, 2.40, 1.725), WB, TB, (0, 1.55, 2.415)]); K.solid(np.vstack([[WB, WO, TO, TB], A([WB, WO, TO, TB]) * .985 + A([0, 1.6, 1.9]) * .015]), [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "glass", B, 0, side="r"); gl(SW)
# store shutters screwed over the lower half of the door window, a visor, wipers, a lamp bar from the auto department
sh = [H(1.98, 3.02), H(1.05, 3.02), H(1.05, 3.42), H(1.62, 3.40)]; K.plate(sh, .030, "shutter", "r", gap=0, bevel=.003, out=IN(1.5), lift=.020)
for p in (H(1.90, 3.07, .05), H(1.12, 3.07, .05), H(1.12, 3.36, .05)): K.bolt(p, (1, 0, .24), .012, .010, "steel", B, "r")
K.plate([(-.44, 1.60, 2.505), (.44, 1.60, 2.505), (.40, 1.98, 2.560), (-.40, 1.98, 2.560)], .012, "plate", gap=0, bevel=.003, out=(0, 1.8, 2)); K.beam((.34, 1.56, 2.44), (.34, 1.92, 2.545), .030, .016, "steel", side="r", bevel=.003); K.beam((.34, 1.50, 2.47), (.34, 1.62, 2.505), .034, .05, "steel", side="r", bevel=.003)
K.box((0, 1.30, 2.555), (.86, .085, .085), "frame", B, .012); K.box((0, 1.346, 2.555), (.82, .012, .060), "lamp", B, .003)
for x in (-.32, 0, .32): K.box((x, 1.262, 2.555), (.045, .05, .10), "steel", B, .006)
for x in np.linspace(-.36, .36, 13): K.box((x, 1.235, 2.555), (.008, .055, .075), "frame", B, 0)
K.tube([(.20, 2.42, 1.755), (.27, 2.12, 2.000), (.30, 1.95, 2.135)], .008, "rubber", B, 5, "r"); K.box((.20, 2.43, 1.765), (.05, .05, .035), "frame", B, .008, side="r"); K.beam((.215, 2.23, 1.905), (.33, 1.84, 2.225), .016, .012, "rubber", up=(0, .6, .8), bevel=0, side="r")
K.box(H(1.42, 2.72, .052), (.026, .16, .034), "steel", B, .008, side="r"); K.box(H(1.42, 2.72, .034), (.012, .20, .070), "frame", B, .004, side="r")                         # door handle
for y in (1.90, 1.14): K.cyl(H(y, 2.93, .040) - [0, .05, 0], H(y, 2.93, .040) + [0, .05, 0], .017, "steel", B, 8, .002, side="r")
K.tube([H(.86, 2.60, .03), H(.86, 2.60, .085), H(.86, 2.93, .085), H(.86, 2.93, .03)], .011, "steel", B, 6, "r")

K.board([H(1.92, 2.10, .034), H(1.12, 2.10, .034), H(1.12, 2.62, .034), H(1.60, 2.80, .034), H(1.92, 2.80, .034)], 0, .016, "plate", "r", IN(1.5), bevel=.004); K.bolts([H(a, b, .050) for a, b in ((1.87, 2.17), (1.17, 2.17), (1.17, 2.55), (1.87, 2.73), (1.52, 2.17))], X, .013, .011, side="r")
# inside: floor, bulkheads, one seat, the pilot, instruments
K.box((0, .75, .905), (1.28, 3.10, .030), "panel", B, 0)
def wall(y, zone, t=.03): K.prism([(-.70, .92), (.70, .92), (.70, 1.62), (.505, 2.42), (-.505, 2.42), (-.70, 1.62)], y, y + t, zone, B, 0, axis="y")
wall(.94, "cabin"); wall(-.90, "cabin")
K.box((0, 1.33, 1.21), (.48, .46, .10), "seat", B, .03); K.box((0, 1.10, 1.62), (.50, .11, .86), "seat", B, .04, rot=rotm("X", 8)); K.box((0, 1.055, 2.10), (.26, .09, .20), "seat", B, .03, rot=rotm("X", 8)); K.box((0, 1.30, 1.04), (.38, .40, .24), "frame", B, .02); K.box((.285, 1.20, 1.52), (.035, .36, .62), "plate", B, .012, side="r")
e = lambda cx, cy, cz, a, b, n=10: [(cx + a * np.cos(t), cy + b * np.sin(t), cz) for t in np.arange(n) * 2 * np.pi / n]; py = 1.29
K.loft([e(0, py, 1.25, .175, .145), e(0, py - .02, 1.44, .168, .132), e(0, py - .04, 1.66, .205, .148), e(0, py - .07, 1.80, .205, .120), e(0, py - .085, 1.87, .095, .075), e(0, py - .075, 1.96, .058, .062)], "crew", B, 0, smooth=True)
K.loft([e(0, py + .015, 1.41, .178, .155), e(0, py - .005, 1.64, .196, .165), e(0, py - .04, 1.77, .150, .140)], "panel", B, 0, smooth=True)
for u, hx, hy, hz in ((.20, .06, 1.72, 1.48), (-.20, -.30, 1.50, 1.30)): K.tube(spline([(u, py - .07, 1.78), (u * 1.30, py + .05, 1.54), (hx, hy - .06, hz), (hx, hy + .04, hz + .01)], 2), [.058, .062, .056, .050, .042, .036, .040], "crew", B, 7)
for u in (.10, -.10): K.tube(spline([(u, py, 1.29), (u * 1.6, py + .43, 1.35), (u * 1.6, py + .66, 1.10), (u * 1.4, py + .80, .97)], 2), [.088, .086, .078, .066, .056, .050, .046], "crew", B, 7)
K.lathe((0, py - .045, 1.945), (0, .05, 1), [(0, .070), (.035, .112), (.09, .134), (.15, .136), (.21, .112), (.25, .066), (.262, 0)], "crew", B, 14); K.lathe((0, py - .003, 1.985), (0, .05, 1), [(0, .080), (.030, .110), (.075, .114), (.105, .100), (.112, 0)], "drum", B, 14)
for u in (1, -1): K.cyl((.118 * u, py - .05, 2.025), (.152 * u, py - .05, 2.025), .046, "rubber", B, 8, .006)
K.tube([(-.13, py - .03, 1.99), (-.11, py + .08, 1.955), (-.03, py + .115, 1.95)], .007, "rubber", B, 5); K.tube(spline([(0, 1.66, .95), (.01, 1.64, 1.20), (.06, 1.73, 1.45), (.06, 1.72, 1.56)], 2), .014, "rubber", B, 6)
K.prism([(1.92, .92), (2.34, .92), (2.36, 1.62), (2.16, 1.66), (1.98, 1.56)], -.58, .58, "panel", B, .015); K.prism([(1.90, 1.70), (2.36, 1.685), (2.36, 1.665), (1.92, 1.67)], -.56, .56, "rubber", B, .006)
for x, w in ((0, .26), (.27, .20), (-.27, .20)): K.box((x, 1.985, 1.475), (w, .018, .165), "frame", B, .004, rot=rotm("X", -12)); K.box((x, 1.973, 1.475), (w - .030, .010, .138), "lamp", B, 0, rot=rotm("X", -12))

# ------------------------------------------------------------------ cabin behind: open on both sides, red light, a bench, a crate, rope
K.box((0, -.32, 2.415), (1.02, 1.14, .02), "cabin", B, 0); K.box((0, -.30, 2.392), (.30, .10, .028), "frame", B, .006); K.box((0, -.30, 2.375), (.26, .07, .012), "lamp", B, .002)
K.box((0, -.70, 1.33), (1.24, .34, .045), "seat", B, .014); K.box((0, -.855, 1.72), (1.24, .040, .62), "seat", B, .014, rot=rotm("X", 4)); K.tube([(.58, -.55, 1.31), (.58, -.56, .92)], .015, "steel", B, 6, "r")
for x in (-.30, .30):
    for u in (-.10, .10): K.box((x + u, -.826, 1.74), (.042, .012, .56), "hose", B, 0, rot=rotm("X", 4))
K.box((.10, .74, 1.10), (.52, .30, .34), "ammo", B, .010); K.box((-.36, .70, 1.05), (.32, .34, .25), "tag", B, .006); K.tube([(.30, -.40, 2.33), (.30, .80, 2.33)], .014, "steel", B, 6, "r")
for r_ in (.10, .135, .165): K.lathe((-.36, .70, 1.185), Z, [(0, r_ - .018), (.0, r_ + .012), (.035, r_ + .012), (.035, r_ - .018)], "rubber", B, 12, closed=True)
# door frames and the sliding doors, pushed back. The left and the right one carry the mark of the Liquidators, so both are painted by themselves
for a, b in (((.28, 2.02), (.28, 2.98)), ((.28, 3.0), (.28, 3.97)), ((-.88, 2.02), (-.88, 2.98)), ((-.88, 3.0), (-.88, 3.97)), ((.28, 3.97), (-.88, 3.97)), ((.28, 2.0), (-.88, 2.0)), ((-.88, 2.0), (.28, 2.0))): K.beam(H(*a, -.004), H(*b, -.004), .060, .050, "frame", up=X, bevel=.008, side="r")
for t, y1 in ((4.0, -1.98), (3.0, -1.98)): K.beam(H(.34, t, .030) + (0, 0, .012 if t == 4 else .03), H(y1, t, .052) + (0, 0, .012 if t == 4 else .03), .026, .030, "steel", up=X, bevel=.004, side="r")
for sd in (1, -1):
    D0, D1 = -.86, -1.98; o = lambda y, t, d: H(max(y, -.88), t, d) * A([sd, 1, 1]) + A([0, y - max(y, -.88), 0]); lo, mid, hi = 2.06, 3.0, 3.93
    K.plate([o(D0, lo, .066), o(D1, lo, .066), o(D1, mid, .066), o(D0, mid, .066)], .026, "rust", "c", gap=.0, bevel=.004, out=IN(-1.4)); K.plate([o(D0, mid, .066), o(D1, mid, .066), o(D1, hi, .066), o(D0, hi, .066)], .026, "rust", "c", gap=.0, bevel=.004, out=IN(-1.4))
    K.board([o(D0, lo, .040), o(D1, lo, .040), o(D1, mid, .040), o(D0, mid, .040)], 0, .024, "core", "c", IN(-1.4)); K.board([o(D0, mid, .040), o(D1, mid, .040), o(D1, hi, .040), o(D0, hi, .040)], 0, .024, "core", "c", IN(-1.4))
    for y in np.linspace(D0 - .05, D1 + .05, 6):
        for t in (lo + .05, 2.93): K.bolt(o(y, t, .090), (sd, 0, 0), .014, .012, "steel", B, "c")
        K.bolt(o(y, hi - .06, .090), (sd, 0, .24), .014, .012, "steel", B, "c")
    for t in (2.33, 2.66): K.bolt(o(D0 - .05, t, .090), (sd, 0, 0), .014, .012, "steel", B, "c"); K.bolt(o(D1 + .05, t, .090), (sd, 0, 0), .014, .012, "steel", B, "c")
    K.tube([o(D0 - .16, 2.45, .09), o(D0 - .16, 2.45, .135), o(D0 - .16, 2.75, .135), o(D0 - .16, 2.75, .09)], .012, "steel", B, 6)

# ------------------------------------------------------------------ rope booms: steel beams out of the roof, the ropes hang 1.35 m beside the middle
K.beam((.30, 0, 2.512), (1.42, 0, 2.475), .070, .075, "frame", side="r", bevel=.008); K.tube([(.55, .40, 2.475), (1.22, .03, 2.478)], .017, "steel", B, 6, "r"); K.tube([(.55, -.40, 2.475), (1.22, -.03, 2.478)], .017, "steel", B, 6, "r"); K.box((.46, 0, 2.505), (.22, .26, .026), "steel", B, .006, side="r"); K.bolts([(x, y, 2.516) for x in (.39, .53) for y in (-.10, .10)], Z, .012, .010, side="r")
K.ring((1.35, -.013, 2.395), Y, .024, .046, .026, "steel", 12, "r"); K.box((1.35, 0, 2.452), (.05, .05, .05), "steel", B, .008, side="r"); K.cyl((1.42, 0, 2.475), (1.435, 0, 2.475), .034, "steel", B, 8, .002, side="r")

K.box((1.24, -.075, 2.435), (.13, .075, .075), "frame", B, .008, side="r"); K.box((1.24, -.116, 2.428), (.105, .010, .055), "lamp", B, .002, side="r")

# ------------------------------------------------------------------ wings, struts, pylons, ammunition boxes with their chutes
K.loft([foil((.70, .98, 1.475), (0, -.66, 0), .19), foil((1.27, .95, 1.425), (0, -.58, 0), .17), foil((1.62, .90, 1.395), (0, -.48, 0), .15)], "skin", B, .004, "r", smooth=True); K.board([(1.622, .97, 1.36), (1.622, .90, 1.29), (1.622, .40, 1.29), (1.622, .30, 1.37), (1.622, .34, 1.50), (1.622, .80, 1.50)], 0, .022, "plate", "r", (0, .6, 1.4), bevel=.004)
K.beam((.66, .66, 1.00), (1.12, .66, 1.375), .060, .030, "frame", up=Y, bevel=.006, side="r"); K.box((.735, .66, .99), (.05, .16, .12), "steel", B, .008, side="r"); K.box((1.12, .66, 1.375), (.12, .14, .03), "steel", B, .006, side="r")
K.box((1.25, .56, 1.335), (.15, .44, .080), "frame", B, .012, side="r"); K.prism([(.76, 1.31), (.34, 1.31), (.40, 1.07), (.62, 1.05), (.70, 1.08)], 1.215, 1.285, "plate", B, .010, side="r"); K.lathe((1.25, .52, 1.100), (0, 0, -1), [(0, .06), (0, .150), (.045, .155), (.095, .150), (.100, .125), (.03, .11)], "steel", B, 18, "r")
for a in range(6): t = np.radians(a * 60 + 30); K.bolt((1.25 + .135 * np.cos(t), .52 + .135 * np.sin(t), 1.100), Z, .011, .012, "steel", B, "r")
K.box((.885, .60, 1.655), (.235, .54, .250), "ammo", B, .012, side="r"); K.box((.885, .60, 1.790), (.250, .56, .022), "ammo", B, .005, side="r"); K.box((1.012, .60, 1.72), (.020, .09, .10), "steel", B, .005, side="r"); K.box((.90, .60, 1.52), (.25, .10, .05), "frame", B, .006, side="r")
K.box((.885, .705, 1.662), (.262, .045, .272), "tag", B, 0, side="r")
for y in (.42, .82): K.box((.885, y, 1.660), (.256, .030, .285), "frame", B, .004, side="r")
K.tube(spline([(1.00, .72, 1.66), (1.09, .73, 1.69), (1.17, .72, 1.64), (1.20, .70, 1.53), (1.17, .69, 1.36), (1.16, .66, 1.18)], 4), .050, "bore", B, 4, "r")
K.lathe((1.646, .72, 1.42), X, [(-.01, .032), (.012, .032), (.036, .024), (.046, 0)], "lamp", B, 10, "r")

# ------------------------------------------------------------------ engine deck: intake with a wire grid, gearbox under the mast, then the turbine in the open between its hoops
IN0 = [(-.44, 2.49), (.44, 2.49), (.40, 2.86), (.26, 2.99), (-.26, 2.99), (-.40, 2.86)]; pro = lambda y, k, dz=0.0: [(x * k, y, 2.49 + (z - 2.49) * k + dz) for x, z in IN0]
K.loft([pro(1.08, .93), pro(1.02, 1.0), pro(.50, 1.05), pro(.34, 1.05)], "skin", B, .010, open=(4 * 6 - 6,)); K.loft([pro(1.085, .80, .012), pro(.82, .72, .03)], "bore", B, 0)
for z in np.linspace(2.545, 2.84, 6): K.box((0, 1.090, z), (.70 - max(0, z - 2.76) * 2.2, .007, .007), "steel", B, 0)
for x in np.linspace(-.32, .32, 10): K.box((x, 1.094, 2.68 - max(0, abs(x) - .22) * .5), (.007, .007, .36 - max(0, abs(x) - .22) * 1.0), "steel", B, 0)
K.loft([pro(.335, 1.05), pro(.10, 1.10), pro(-.36, 1.10), pro(-.42, 1.04)], "plate", B, .010); K.lathe((0, 0, 2.95), Z, [(0, .33), (.06, .31), (.20, .20), (.33, .135), (.42, .120), (.44, .10)], "skin", B, 18); K.lathe((0, 0, 3.36), Z, [(0, .085), (.02, .125), (.050, .125), (.060, .070), (.28, .062), (.28, 0)], "steel", B, 16)
for a in (30, 150, 270): u = A([np.cos(np.radians(a)), np.sin(np.radians(a)), 0]); K.cyl(u * .24 + [0, 0, 3.02], u * .20 + [0, 0, 3.40], .015, "steel", B, 6, 0); K.cyl(u * .24 + [0, 0, 3.00], u * .23 + [0, 0, 3.12], .026, "frame", B, 8, .003)
EC = A([0, -.40, 2.80]); back = A([0, -1.0, 0])
K.lathe(EC, back, [(0, .16), (0, .235), (.05, .245), (.06, .215), (.22, .215), (.23, .250), (.27, .250), (.28, .205), (.40, .190), (.41, .235), (.44, .235), (.46, .255), (.78, .262), (.86, .230), (.87, .268), (.91, .268), (.92, .222), (1.10, .205), (1.12, .232), (1.15, .232), (1.16, .19), (1.30, .17), (1.32, 0)], "engine", B, 22)
for a in range(0, 360, 30): t = np.radians(a); K.box(EC + back * .895 + [.268 * np.cos(t), 0, .268 * np.sin(t)], (.020, .052, .020), "steel", B, 0, rot=rotm("Y", -a))
for a in (20, 65, 115, 160, 205, 335): t = np.radians(a); u = A([np.cos(t), 0, np.sin(t)]); K.tube(spline([EC + back * .30 + u * .24, EC + back * .36 + u * .285, EC + back * .50 + u * .295, EC + back * .58 + u * .262], 2), .011, "steel", B, 5)                        # fuel nozzles
K.hose([EC + back * .12 + [.24, 0, -.05], EC + back * .30 + [.31, 0, -.10], EC + back * .70 + [.32, 0, -.12], EC + back * 1.05 + [.25, 0, -.10]], .018, side="r"); K.hose([EC + back * .10 + [.12, 0, .22], EC + back * .35 + [.18, 0, .27], EC + back * .75 + [.16, 0, .29], EC + back * 1.0 + [.10, 0, .24]], .014, "steel", side="r")
K.cyl(EC + back * .20 + [-.30, 0, -.16], EC + back * .52 + [-.30, 0, -.16], .062, "tag", B, 12, .006); K.cyl(EC + back * .16 + [.30, 0, -.17], EC + back * .44 + [.30, 0, -.17], .075, "steel", B, 12, .006); K.box(EC + back * .62 + [.31, 0, -.18], (.12, .20, .15), "panel", B, .010); K.box(EC + back * .95 + [0, 0, -.27], (.60, .16, .06), "frame", B, .01); K.box(EC + back * .20 + [0, 0, -.27], (.60, .16, .06), "frame", B, .01)
# two exhausts, bent outwards and back, black at the end
for sd in (1,):
    pth = spline([(.06, -1.58, 2.80), (.16, -1.74, 2.82), (.30, -1.92, 2.89), (.43, -2.08, 2.98)], 3); K.tube(pth, [.150, .150, .148, .145, .140, .138, .136, .136, .136, .140][:len(pth)], "hot", B, 14, "r", caps=False); d = unit(pth[-1] - pth[-2]); K.lathe(pth[-1] - d * .02, d, [(0, .140), (.03, .150), (.045, .150), (.045, .126), (-.16, .118), (-.16, 0)], "hot", B, 14, "r")
    K.ring((.075, -1.60, 2.80), (.5, -.85, .06), .14, .172, .035, "steel", 14, "r")
# hoops and longerons of the lost cowling, one sheet of it is still there in front
hoop = lambda y: spline([(.50, y, 2.49), (.505, y, 2.75), (.44, y, 3.00), (.26, y, 3.12), (0, y, 3.145)], 2)
for y in (-.46, -1.02, -1.58): h_ = hoop(y); K.tube(np.vstack([h_, flip(h_)[::-1][1:]]), .017, "frame", B, 6)
for x, z in ((.503, 2.72), (.36, 3.065)): K.tube([(x, -.42, z), (x, -1.62, z)], .013, "frame", B, 6, "r")
h_ = hoop(0)[[0, 2, 4, 6, 8]]
for i in range(4): K.plate([h_[i] + [0, -.44, 0], h_[i] + [0, -.88, 0], h_[i + 1] + [0, -.88, 0], h_[i + 1] + [0, -.44, 0]], .010, "skin", "r", gap=0, bevel=0, out=(0, -.7, 2.6), lift=.018)
for i in (0,): K.plate([h_[i] + [0, -1.06, 0], h_[i] + [0, -1.56, 0], h_[i + 1] + [0, -1.56, 0], h_[i + 1] + [0, -1.06, 0]], .010, "plate", "r", gap=0, bevel=0, out=(0, -1.2, 2.6), lift=.018)
K.loft([[(-.42, -1.66, 2.47), (.42, -1.66, 2.47), (.36, -1.66, 2.62), (-.36, -1.66, 2.62)], [(-.24, -2.50, 2.44), (.24, -2.50, 2.44), (.17, -2.50, 2.56), (-.17, -2.50, 2.56)]], "skin", B, .008)
K.lathe((0, -1.40, .60), -Z, [(-.03, .062), (.014, .062), (.024, .052), (.080, .042), (.098, 0)], "lamp", B, 12)

# ------------------------------------------------------------------ tail boom: three riveted lengths, collars, the shaft on its back, one repair
BT = [(-2.42, .300, 1.62, 2.44, .11), (-3.10, .245, 1.78, 2.44, .10), (-4.00, .205, 1.92, 2.44, .085), (-5.00, .172, 2.06, 2.445, .07), (-6.00, .140, 2.18, 2.45, .055), (-6.92, .110, 2.27, 2.45, .045)]
bt = lambda y: [y] + [np.interp(y, [b[0] for b in BT[::-1]], [b[i] for b in BT[::-1]]) for i in (1, 2, 3, 4)]
for a, b in ((-2.40, -3.86), (-3.86, -5.38), (-5.38, -6.92)): K.loft([octo(*bt(a - .003)), octo(*bt((a + b) / 2)), octo(*bt(b + .003))], "skin", B, .006)
for y in (-2.42, -3.86, -5.38): q = bt(y); K.loft([octo(y - .035, q[1] + .013, q[2] - .013, q[3] + .013, q[4]), octo(y + .035, q[1] + .013, q[2] - .013, q[3] + .013, q[4])], "frame", B, .004)
K.loft([[(-.060, y, 2.44), (.060, y, 2.44), (.045, y, 2.535), (-.045, y, 2.535)] for y in (-2.46, -6.10)], "plate", B, .008)
for y in (-3.05, -3.95, -4.85, -5.75): K.box((0, y, 2.485), (.150, .05, .115), "frame", B, .008)
K.beam((.232, -3.18, 2.10), (.196, -4.52, 2.21), .012, .110, "rust", up=Z, bevel=.003); K.beam((.236, -3.18, 2.045), (.200, -4.52, 2.155), .050, .012, "rust", up=Z, bevel=.003); K.bolts([A([.240, -3.18, 2.11]) + A([-.0268, -1, .082]) * d for d in (.08, .30, .56, .94, 1.20, 1.30)], X, .013, .012)
for y in (-3.42, -4.28): q = bt(y); K.loft([octo(y - .016, q[1] + .022, q[2] - .010, q[3] + .008, q[4]), octo(y + .016, q[1] + .022, q[2] - .010, q[3] + .008, q[4])], "steel", B, 0); K.box((q[1] + .035, y, q[3] - .07), (.03, .05, .05), "steel", B, .004)
# fin, stabilizer, tail skid, gearbox of the tail rotor
K.loft([foil((0, -5.92, 2.40), (0, -1.02, 0), .13, X), foil((0, -6.20, 2.72), (0, -.90, 0), .13, X), foil((0, -6.86, 3.62), (0, -.66, 0), .13, X), foil((0, -7.05, 3.86), (0, -.54, 0), .11, X)], "skin", B, .003, smooth=True); K.box((0, -7.31, 3.885), (.075, .60, .040), "frame", B, .010)
K.loft([foil((0, -6.20, 2.32), (0, -.70, 0), .12, X), foil((0, -6.62, 1.86), (0, -.44, 0), .12, X), foil((0, -6.70, 1.80), (0, -.32, 0), .08, X)], "skin", B, .003, smooth=True); K.tube(spline([(0, -6.60, 1.90), (0, -6.86, 1.70), (0, -7.14, 1.62), (0, -7.40, 1.68)], 3), .020, "steel", B, 7)
K.tube([(-.045, -5.98, 2.52), (-.040, -6.60, 2.86), (-.035, -7.00, 2.93)], .032, "plate", B, 8); K.lathe((-.10, -7.10, 2.95), X, [(0, 0), (.008, .075), (.05, .105), (.17, .108), (.205, .085), (.215, .045), (.28, .038), (.28, 0)], "steel", B, 14)
K.loft([foil((.10, -5.42, 2.34), (0, -.50, 0), .13), foil((.62, -5.47, 2.34), (0, -.45, 0), .12), foil((1.00, -5.52, 2.34), (0, -.40, 0), .11)], "skin", B, .003, "r", smooth=True); K.loft([foil((1.012, -5.62, 2.06), (0, -.36, 0), .06, X), foil((1.012, -5.42, 2.28), (0, -.56, 0), .06, X), foil((1.012, -5.42, 2.42), (0, -.56, 0), .06, X), foil((1.012, -5.66, 2.72), (0, -.36, 0), .06, X)], "plate", B, .002, "r", smooth=True)
K.tube([(.16, -5.62, 2.21), (.62, -5.68, 2.325)], .014, "steel", B, 6, "r"); K.lathe((0, -7.58, 3.78), -Y, [(-.03, .024), (.010, .024), (.030, .016), (.036, 0)], "lamp", B, 8)

# ------------------------------------------------------------------ skids made of racking uprights, cross tubes, steps
for y in (1.12, -1.02):
    K.tube(spline([(0, y, .605), (.44, y, .60), (.70, y, .545), (.93, y, .33), (1.05, y, .135)], 3), .042, "steel", B, 8, "r", caps=False); K.box((.40, y, .592), (.14, .17, .07), "frame", B, .010, side="r"); K.box((1.05, y, .118), (.135, .20, .060), "steel", B, .008, side="r"); K.bolts([(1.05 + a, y + b, .148) for a in (-.045, .045) for b in (-.07, .07)], Z, .011, .010, side="r")
K.beam((1.05, -1.90, .058), (1.05, 1.86, .058), .082, .070, "ammo", side="r", bevel=.007); K.loft([[(1.05 + a, 1.86, .058 + c) for a, c in ((-.041, -.035), (.041, -.035), (.041, .035), (-.041, .035))], [(1.05 + a, 2.12, .115 + c) for a, c in ((-.041, -.035), (.041, -.035), (.041, .035), (-.041, .035))], [(1.05 + a, 2.34, .270 + c) for a, c in ((-.036, -.030), (.036, -.030), (.036, .030), (-.036, .030))]], "ammo", B, .007, "r"); K.box((1.05, -.02, .013), (.058, 3.50, .020), "steel", B, .005, side="r")
K.beam((.98, 1.86, .33), (.98, .10, .33), .10, .022, "plate", side="r", bevel=.004); K.tube([(.78, 1.12, .49), (.98, 1.12, .34)], .014, "steel", B, 6, "r"); K.tube([(.62, .20, .60), (.98, .20, .34)], .014, "steel", B, 6, "r")

# ------------------------------------------------------------------ nose and belly: searchlight on its yoke, camera ball, wire cutter, antennas, the small things
K.cyl((.0, 2.66, .70), (.0, 2.66, .560), .085, "frame", B, 14, .006); K.box((0, 2.66, .550), (.40, .10, .024), "frame", B, .008); K.box((.188, 2.66, .435), (.022, .09, .24), "frame", B, .008, side="r")
sd_ = unit([0, .80, -.60]); sl = A([0, 2.66, .385]); K.lathe(sl, sd_, [(-.20, 0), (-.195, .070), (-.15, .118), (-.03, .152), (.10, .160), (.125, .158), (.125, .138), (.085, .134)], "panel", B, 20); K.lathe(sl, sd_, [(.086, .1345), (.092, .08), (.095, 0)], "lamp", B, 18); K.ring(sl + sd_ * .118, sd_, .150, .170, .020, "steel", 18)
for i in range(4): K.ring(sl + sd_ * (-.145 + .032 * i), sd_, .100 + .010 * i, .142 + .006 * i, .010, "frame", 16)
K.cyl((.30, 2.20, .66), (.30, 2.20, .530), .062, "frame", B, 12, .005); K.lathe((.30, 2.20, .455), Z, [(-.105, 0), (-.095, .045), (-.060, .085), (0, .102), (.045, .095), (.08, .070)], "panel", B, 14); K.lathe((.30, 2.20, .455), (.10, .90, -.30), [(.085, .050), (.108, .050), (.106, .040), (.100, 0)], "glass", B, 12)
K.prism([(2.56, 1.69), (2.36, 1.75), (2.30, 1.96), (2.36, 1.97)], -.006, .006, "steel", B, .001); K.prism([(2.90, .74), (2.62, .66), (2.86, .46), (2.94, .47)], -.24, -.23, "steel", B, .001)
K.tube([(-.30, 3.05, .98), (-.32, 3.30, .955), (-.32, 3.68, .955)], .012, "steel", B, 6); K.tube(spline([(.22, -2.20, 2.48), (.23, -2.24, 2.75), (.25, -2.34, 3.08)], 2), .007, "rubber", B, 5); K.cyl((.22, -2.20, 2.45), (.22, -2.20, 2.50), .030, "frame", B, 8, .003); K.prism([(-.30, .57), (-.50, .57), (-.56, .42), (-.46, .42)], -.006, .006, "frame", B, .001)
K.box((-.24, -1.10, .53), (.30, .44, .07), "ammo", B, .012); K.box((.18, .55, .535), (.34, .60, .05), "plate", B, .010); K.tube([(0, .30, .56), (0, .30, .475), (0, .22, .43), (0, .15, .465), (0, .15, .50)], .017, "steel", B, 6)
for y, t in ((-2.05, 2.2), (-2.22, 2.5)): K.tube([H(y, t, -.02), H(y, t, .06) + [0, -.05, -.02]], .016, "steel", B, 6, "r")
K.cyl(H(.62, 2.55, .02), H(.62, 2.55, .045), .062, "steel", B, 14, .004, side="r"); K.cyl(H(.62, 2.55, .045), H(.62, 2.55, .058), .024, "frame", B, 8, .002, side="r")                            # fuel cap
K.box(H(2.62, 2.5, .040), (.02, .30, .22), "plate", B, .004, side="r"); K.bolts([H(2.62 + a, 2.5 + b, .048) for a in (-.12, .12) for b in (-.16, .16)], (1, .20, 0), .010, .009, side="r")
K.box((.875, .335, 1.60), (.10, .003, .065), "tag", B, 0, rot=rotm("Y", 12)); K.tube([(.86, .34, 1.70), (.875, .333, 1.635)], .002, "hose", B, 4)                                                    # its price tag still hangs there

# ------------------------------------------------------------------ gun mount: origin = the point it turns around. A ball in the ring of the pylon, the drum of a washing machine around the works, motor, feed
def fat(n, k=1.32):
    for p in K.parts[n:]: p["v"] = p["v"] * [k, 1, k]
n0 = len(K.parts); M = "mount"; K.bone = M
th = np.radians(np.linspace(90, -58, 9)); K.lathe((0, 0, 0), Z, [(.158 * np.sin(t), max(.158 * np.cos(t), 0)) for t in th[::-1]] , "gun", M, 18); K.lathe((0, 0, -.02), Y, [(-.200, 0), (-.200, .070), (-.185, .085), (-.155, .092), (-.150, .118), (.055, .122), (.060, .132), (.080, .132), (.085, .122)], "gun", M, 20)
K.lathe((0, 0, -.02), Y, [(.080, .118), (.082, .126), (.250, .126), (.255, .134), (.272, .134), (.276, .120), (.276, .062)], "drum", M, 24); K.box((.150, -.03, -.02), (.075, .20, .10), "steel", M, .010); K.cyl((-.115, -.17, .070), (-.115, .13, .070), .050, "gun", M, 14, .005); K.cyl((-.115, .13, .070), (-.115, .165, .070), .042, "steel", M, 12, .003)
K.box((-.055, -.03, -.145), (.13, .20, .045), "frame", M, .008); K.tube(spline([(-.10, -.02, -.16), (-.13, -.04, -.24), (-.15, -.10, -.31)], 3), .040, "bore", M, 4); K.hose([(-.115, -.17, .07), (-.12, -.23, .09), (-.07, -.24, .13), (-.03, -.12, .15)], .011, bone=M); K.tube(spline([(.15, -.03, .02), (.17, -.03, .09), (.13, -.02, .15), (.06, 0, .17)], 3), .042, "bore", M, 4)
for a in (45, 135, 225, 315): t = np.radians(a); K.box((.112 * np.cos(t), .30, -.02 + .112 * np.sin(t)), (.016, .05, .016), "steel", M, 0, rot=rotm("Y", -a))
K.box((0, -.21, -.02), (.10, .02, .06), "steel", M, .004); K.box((.187, -.03, -.02), (.004, .12, .07), "tag", M, 0)
K.moved(n0, (0, 0, .02)); fat(n0); K.moved(n0, (0, MOUNT, 0))
# the barrels, same origin, turning around Y through (0, 0, -.02)... the axis lies in the origin of the mesh, the mount is built around it
n1 = len(K.parts); G = "gun"; K.bone = G
for k in range(6): a = k * np.pi / 3; u = A([np.cos(a), 0, np.sin(a)]) * .048; K.cyl(u + [0, .26, 0], u + [0, .800, 0], .0145, "gun", G, 8, 0); K.lathe(u + [0, .800, 0], Y, [(0, .0145), (0, .0185), (.045, .0185), (.045, .0085), (.02, .0085), (.02, 0)], "gun", G, 8)
K.cyl((0, .24, 0), (0, .775, 0), .018, "frame", G, 8, 0)
for y, r_ in ((.262, .074), (.47, .068), (.70, .072)): K.lathe((0, y, 0), Y, [(0, .020), (0, r_), (.026, r_), (.026, .020)], "steel", G, 18)
fat(n1); K.moved(n1, (0, GUN, 0)); K.bone = B

print("[gunheli] parts", len(K.parts), "tris", K.tri_count(), {b: sum((2 if p["side"] == "r" else 1) * sum(len(q) - 2 for q in p["f"]) for p in K.parts if p["w"] == b) for b in (B, M, G)}, {z: sum((2 if p["side"] == "r" else 1) * sum(len(q) - 2 for q in p["f"]) for p in K.parts if p["zone"] == z) for z in ZONES})
work = bu.args()[0]; os.makedirs(work, exist_ok=True); o = K.finish("gunheli", [B, M, G], mirror_bone=lambda b: b, margin=.0011, uv_scale={"core": .22, "cabin": .55, "seat": .60, "crew": .85, "glass": .20, "panel": .75, "bore": .6, "frame": .85, "gun": 1.7, "drum": 1.7, "steel": .9, "lamp": 1.3, "rust": 1.25, "tag": 1.8})
save_npz(o, f"{work}/gunheli.npz", ZONES); bpy.ops.wm.save_as_mainfile(filepath=f"{work}/gunheli.blend")

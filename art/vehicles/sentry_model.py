"""The sentry gun from the gun counter, our own design: made like a cordless tool of the store's own brand. Green ribbed housing with orange parts, a slide-in battery, the lens of a store camera as its eye,
a lamp on top, an ammunition box at its side, three legs that swing out and slide long.   tools/room.sh 2 blender -b --factory-startup -P art/vehicles/sentry_model.py -- <work folder>
Every moving piece is a mesh of its own, built at its own place along Y (AT). X right, Y forward (where it shoots), Z up, meters."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vkit import *

ZONES = ["shell", "accent", "frame", "steel", "rubber", "gun", "lens", "tag", "batt", "belt", "box", "lampbase", "lamp", "brass"]
AT = {"legs": 0.0, "leg": 4.0, "foot": 6.0, "yoke": 8.0, "head": 10.0, "barrel": 12.0, "lamp": 14.0}
K = VKit(ZONES)
def box(c, s, zone, bev=.003, **k): return K.box(c, s, zone, K.bone, bev, **k)
def cyl(a, b, r, zone, n=12, bev=.0015, **k): return K.cyl(a, b, r, zone, K.bone, n, bev, **k)
def tube(p, r, zone, n=8, side="c", **k): return K.tube(p, r, zone, K.bone, n, side, **k)
def lathe(a, d, prof, zone, n=18, side="c", **k): return K.lathe(a, d, prof, zone, K.bone, n, side, **k)
def prism(prof, a, b, zone, bev=.003, **k): return K.prism(prof, a, b, zone, K.bone, bev, **k)
class part:
    def __init__(s, bone): s.bone = bone
    def __enter__(s): s.old, s.n0, K.bone = K.bone, len(K.parts), s.bone
    def __exit__(s, *_): K.moved(s.n0, (0, AT[s.bone], 0)); K.bone = s.old

# ---- column and hub, standing on the ground plane: the hub sits at .47, the head turns at .62
with part("legs"):
    lathe((0, 0, .395), Z, [(0, 0), (0, .018), (.010, .024), (.040, .024), (.045, .030)], "frame", 16); lathe((0, 0, .440), Z, [(0, .030), (.004, .056), (.056, .056), (.062, .048), (.062, .030)], "shell", 24); cyl((0, 0, .50), (0, 0, .585), .028, "steel", 16); lathe((0, 0, .560), Z, [(0, .034), (.004, .040), (.022, .040), (.026, .034)], "accent", 18)
    lathe((0, 0, .586), Z, [(0, .040), (.004, .064), (.030, .066), (.034, .060), (.034, 0)], "frame", 26)
    for a in range(0, 360, 20): t = np.radians(a); K.box((.0655 * np.cos(t), .0655 * np.sin(t), .602), (.006, .008, .020), "frame", K.bone, 0, rot=rotm("Z", a))
    for a in (90, 210, 330):
        t = np.radians(a); d = A([np.cos(t), np.sin(t), 0]); s = A([-np.sin(t), np.cos(t), 0])
        for e in (-1, 1): K.beam(d * .040 + s * (.021 * e) + [0, 0, .470], d * .088 + s * (.021 * e) + [0, 0, .470], .008, .046, "shell", bevel=.003)
        cyl(d * .074 + s * -.030 + [0, 0, .470], d * .074 + s * .030 + [0, 0, .470], .0075, "steel", 8)
    lathe((0, 0, .396), -Z, [(0, .016), (.02, .016), (.024, .012), (.024, 0)], "accent", 12); tube(arc((0, 0, .365), .020, 0, 360, 10, X, Z), .0035, "steel", 5)
# ---- upper half of a leg: turns about X in the origin and hangs down along -Z; the lower half slides in it
with part("leg"):
    box((0, 0, -.010), (.032, .030, .046), "shell", .005); K.loft([[(x * k, y * k, z) for x, y in ((-.0165, -.011), (-.011, -.0165), (.011, -.0165), (.0165, -.011), (.0165, .011), (.011, .0165), (-.011, .0165), (-.0165, .011))] for z, k in ((-.024, 1.0), (-.345, 1.0))], "frame", K.bone, .0015)
    box((0, 0, -.335), (.044, .044, .046), "accent", .006); box((.0, .028, -.335), (.014, .018, .034), "shell", .004); cyl((-.012, .030, -.322), (.012, .030, -.322), .004, "steel", 8, 0)
    for z in (-.09, -.14, -.19, -.24): box((0, .0165, z), (.012, .004, .030), "frame", 0)
with part("foot"):                                           # origin at the upper end of the tube, .33 long with its rubber foot
    cyl((0, 0, 0), (0, 0, -.300), .0115, "steel", 12, 0); lathe((0, 0, -.268), -Z, [(0, .0115), (.004, .019), (.030, .021), (.034, .030), (.046, .033), (.056, .030), (.058, 0)], "rubber", 16)
    for z in (-.10, -.15, -.20): K.ring((0, 0, z), Z, .009, .0125, .003, "gun", 12)
# ---- fork: turns on the column, holds the head. Origin on the axis the head nods about, .13 above the bearing
with part("yoke"):
    lathe((0, 0, -.130), Z, [(0, 0), (0, .060), (.004, .066), (.020, .066), (.026, .056), (.026, 0)], "shell", 26)
    for s in (1, -1): prism([(-.036, -.112), (.036, -.112), (.030, -.030), (.024, .018), (.010, .030), (-.010, .030), (-.024, .018), (-.030, -.030)], .070 * s - .007, .070 * s + .007, "frame", .003); lathe((.077 * s, 0, 0), (s, 0, 0), [(0, .024), (.010, .024), (.014, .020), (.014, 0)], "accent", 16); K.bolt((.091 * s, 0, 0), (s, 0, 0), .009, .006, "steel", K.bone, "c")
    box((0, 0, -.104), (.154, .074, .016), "frame", .004); lathe((.077, .0, -.070), X, [(0, .026), (.034, .026), (.040, .022), (.040, 0)], "gun", 16); K.hose([(.105, .012, -.075), (.118, .010, -.100), (.085, .030, -.118), (.040, .052, -.118)], .0045, "rubber", 6)
    for a in (45, 135, 225, 315): t = np.radians(a); K.bolt((.046 * np.cos(t), .046 * np.sin(t), -.104 + .0), Z, .005, .004, "steel", K.bone, "c")
# ---- head: housing, eye, battery, ammunition box, feed
with part("head"):
    prism([(-.205, -.030), (-.190, -.052), (.150, -.052), (.225, -.030), (.225, .034), (.195, .062), (-.120, .070), (-.205, .044)], -.052, .052, "shell", .007)
    for s in (1, -1): K.board([(.0522 * s, .185, -.020), (.0522 * s, .185, .030), (.0522 * s, .160, .045), (.0522 * s, .060, .047), (.0522 * s, .040, -.020)], 0, .005, "accent", "c", (0, .1, 0), bevel=.002); K.bolts([(.056 * s, y, z) for y, z in ((.170, -.008), (.170, .026), (.066, .034), (.060, -.008))], (s, 0, 0), .0042, .003)
    for s in (1, -1):
        for i in range(5): box((.0525 * s, -.045 - .024 * i, .008), (.006, .012, .062), "frame", .0015)
    # rail, camera eye with its hood, a small second lens
    box((0, .030, .072), (.026, .250, .012), "frame", .002)
    for i in range(8): box((0, -.075 + .030 * i, .0795), (.030, .014, .006), "frame", 0)
    prism([(.030, .080), (.030, .118), (.045, .128), (.165, .128), (.178, .118), (.178, .084), (.170, .080)], -.034, .034, "shell", .005); lathe((-.0, .176, .104), Y, [(0, .023), (.018, .024), (.022, .022), (.022, .018), (.010, .0165)], "frame", 20); lathe((0, .176, .104), Y, [(.011, .0168), (.015, .010), (.017, 0)], "lens", 18); K.board([(-.036, .168, .129), (.036, .168, .129), (.032, .215, .133), (-.032, .215, .133)], 0, .003, "frame", "c", (0, .1, 0), bevel=0)
    for s in (-1, 1): lathe((.0265 * s, .177, .092), Y, [(0, .0055), (.004, .0055), (.0055, .003), (.006, 0)], "lens", 8)
    # nose: ring the barrel slides in, orange collar
    lathe((0, .222, 0), Y, [(-.01, .040), (.012, .040), (.018, .036), (.030, .036), (.034, .030), (.034, .0175)], "accent", 22)
    # battery like on a cordless drill, handle to carry it
    prism([(-.300, -.044), (-.206, -.044), (-.206, .028), (-.232, .036), (-.292, .036), (-.300, .026)], -.043, .043, "batt", .006); box((0, -.250, .038), (.050, .055, .008), "accent", .002); box((0, -.304, -.012), (.052, .008, .030), "accent", .002); box((0, -.206, .0), (.090, .012, .070), "frame", .002)
    tube([(-.0, -.110, .066), (0, -.125, .108), (0, -.100, .122), (0, -.020, .122), (0, .004, .112), (0, .012, .078)], .0085, "rubber", 8)
    # lamp socket on a short mast at the back, so that everybody sees its color
    cyl((0, -.165, .058), (0, -.165, .098), .010, "frame", 10); lathe((0, -.165, .096), Z, [(0, .012), (.004, .022), (.010, .022), (.012, .018), (.012, 0)], "lampbase", 18)
    # ammunition: box on its rack at the left, belt over the top into the housing, chute for the cases at the right
    box((-.128, .010, -.020), (.100, .190, .130), "box", .006); box((-.128, .010, .050), (.106, .196, .012), "box", .003); box((-.128, .108, .030), (.030, .006, .040), "steel", .002); box((-.128, .010, .060), (.040, .100, .010), "frame", .002); K.beam((-.078, -.050, -.070), (-.050, -.050, -.040), .020, .006, "steel", up=Y, bevel=0); K.beam((-.078, .070, -.070), (-.050, .070, -.040), .020, .006, "steel", up=Y, bevel=0)
    for y in (-.065, .085): box((-.128, y, -.018), (.104, .014, .136), "frame", .0015)
    b = spline([(-.118, .020, .054), (-.108, .020, .088), (-.076, .020, .100), (-.048, .020, .088), (-.036, .020, .062)], 4)
    for i in range(1, len(b) - 1, 1): d = unit(b[i + 1] - b[i - 1]); n = A([-d[2], 0, d[0]]); q = b[i]; K.cyl(q + [0, -.026, 0], q + [0, .012, 0], .0056, "brass", K.bone, 7, 0); K.cyl(q + [0, .012, 0], q + [0, .031, 0], .0040, "belt", K.bone, 6, 0, r2=.0012)
    prism([(-.010, .010), (.050, .010), (.050, .036), (-.010, .036)], .052, .064, "gun", .001); K.board([(.064, -.012, .008), (.064, .052, .008), (.096, .056, -.012), (.096, -.016, -.012)], 0, .003, "frame", "c", (0, 0, -.2), bevel=0)
    # what it cost still hangs on it
    box((.062, -.190, -.062), (.0016, .062, .040), "tag", 0); tube([(.056, -.185, -.020), (.061, -.188, -.042)], .0009, "belt", 4)
with part("barrel"):                                         # slides back .045 at every round. Origin on the axis, at the nodding axis of the head
    lathe((0, 0, 0), Y, [(.150, 0), (.150, .0165), (.270, .0165), (.275, .0225), (.470, .0225), (.476, .0185), (.480, .0105), (.545, .0100)], "gun", 20); lathe((0, .540, 0), Y, [(0, .0100), (0, .0165), (.004, .0180), (.066, .0180), (.070, .0165), (.070, .0075), (.020, .0065), (.020, 0)], "gun", 18)
    K.ring((0, .300, 0), Y, .020, .0265, .010, "steel", 18); K.ring((0, .440, 0), Y, .020, .0265, .010, "steel", 18); box((0, .556, .0205), (.004, .010, .010), "steel", 0)
with part("lamp"):                                           # origin at its foot. The drawing gives it one of three materials: green, amber, red
    lathe((0, 0, 0), Z, [(0, .0165), (.016, .0165), (.024, .0135), (.029, .007), (.030, 0)], "lamp", 16)

tri = lambda f: sum((2 if p["side"] == "r" else 1) * sum(len(q) - 2 for q in p["f"]) for p in K.parts if f(p))
print("[sentry] parts", len(K.parts), "tris", K.tri_count(), {b: tri(lambda p: p["w"] == b) for b in AT}, {z: tri(lambda p: p["zone"] == z) for z in ZONES})
work = bu.args()[0]; os.makedirs(work, exist_ok=True); o = K.finish("sentry", list(AT), mirror_bone=lambda b: b, margin=.0020, uv_scale={"steel": .8, "rubber": .8, "tag": 1.6, "lens": 1.2, "lamp": .3, "brass": .6, "belt": .6, "box": 1.2, "shell": 1.15})
save_npz(o, f"{work}/sentry.npz", ZONES); bpy.ops.wm.save_as_mainfile(filepath=f"{work}/sentry.blend")

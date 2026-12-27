"""eq_radio - the walkie-talkie that hangs on every player's chest strap: the store's own, dropped a hundred times. Front (speaker) = +Y, up = +Z,
origin = middle of the back plate where the belt clip sits. Seen from the front the talk button is on the left (+X). The lamp on top is a piece of its own
material `radio_lamp`, so the game can light it while somebody talks. The amber window glows by itself."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_common import *

g = Gun("eq_radio", tex=1024, lods=((1.0, 1.4), (.45, 4.5), (.16, 1e9)))
H, HW = 62.0, 32.0                                                      # half height, half width; the case reaches from y = 4 to y = 38
case = s_ext([(-HW, -H, 9), (HW, -H, 9), (HW, H - 7, 9), (HW - 4, H, 7), (-HW + 4, H, 7), (-HW, H - 7, 9)], 4, 36, "Y", r=4.5)
mold(g, "body", case, (-HW - 1, 3, -H - 1), (HW + 1, 37, H + 1), "polymer", vox=1.6, tris=620, tag="case", uv=1.1)
# front plate: real slots in front of the speaker cloth, a frame round the window, two keys
pl = prism(fillet([(-25, -52, 6), (25, -52, 6), (25, 13, 6), (-25, 13, 6)]), 35.4, 38.2, "Y"); cut(pl, *[prism(stadium(-17.5 + .9 * abs(k - 2.5), -40 + 6.9 * k, 17.5 - .9 * abs(k - 2.5), -40 + 6.9 * k, 1.75, 3), 30, 45, "Y") for k in range(6)])
g.add("body", pl, "polymer_grey", bevel=.7, tag="plate", uv=1.25, where=lambda q: abs(q.x) > 20 or q.z < -47 or q.z > 8); g.add("body", box((0, 36.3, -22.8), (39, .5, 41)), "cordura", tag="cloth", uv=.5)
fr = prism(fillet([(-24.5, 20, 4), (12.5, 20, 4), (12.5, 45, 4), (-24.5, 45, 4)]), 34.4, 38.6, "Y"); cut(fr, prism(fillet([(-21.2, 23.2, 1.5), (9.2, 23.2, 1.5), (9.2, 41.8, 1.5), (-21.2, 41.8, 1.5)]), 30, 45, "Y")); g.add("body", fr, "polymer_smooth", bevel=.8, tag="bezel", uv=1.2)
g.add("body", box((-6, 36.4, 32.5), (31, 1.2, 19)), "polymer_smooth", tag="window", uv=2.0)
for k in range(2): g.add("body", box((19.0, 36.6, 26.8 + 11.4 * k), (8.4, 3.6, 7.6)), "rubber", bevel=1.1, tag="key", uv=1.4)
# antenna, volume knob, lamp in a collar, plug for the headset
g.add("body", lathe([(H - 2, 0), (H - 2, 8.6), (H + 3, 8.6), (H + 5, 7.6), (H + 8, 6.4), (H + 40, 5.2), (H + 60, 4.8), (H + 63, 3.8), (H + 63.6, 0)], (-19, 19, 0), "Z", 12), "rubber", tag="antenna", uv=.9)
star = [((8.4 if i % 2 else 7.4) * math.cos(math.pi * i / 11), 19 + (8.4 if i % 2 else 7.4) * math.sin(math.pi * i / 11)) for i in range(22)]; g.add("body", prism([(x + 15, y) for x, y in star], H - 1, H + 8.6, "Z"), "polymer_smooth", bevel=.7, tag="knob", where=lambda q: q.z > H + 4)
g.add("body", lathe([(H - 1, 5.0), (H + 1.0, 5.0), (H + 1.4, 4.4), (H + 1.0, 3.3)], (-2, 19, 0), "Z", 12), "steel", tag="collar", uv=.8); g.add("body", lathe([(H - 1, 0), (H - 1, 3.4), (H + 2.2, 3.2), (H + 3.8, 1.8), (H + 4.2, 0)], (-2, 19, 0), "Z", 10), "paint_white", tag="lamp", material="radio_lamp", uv=.4)
g.add("body", box((-HW - .4, 20, 12), (3.0, 12, 22)), "rubber", bevel=1.1, tag="plug", uv=.9)
# talk button in its own frame, belt clip on two screws
mold(g, "body", s_ext([(10, -16, 4), (30, -16, 4), (30, 30, 4), (10, 30, 4)], HW - 3, HW + 4.2, r=2.2), (HW - 4, 9, -18), (HW + 5, 31, 32), "paint_orange", vox=1.4, tris=140, tag="talk", uv=1.2)
cl = prism(fillet([(4.6, 40, 1), (4.6, 28, 2), (-1.0, 26, 3), (-1.6, -34, 3), (1.6, -39, 2), (.4, -42, 1), (-3.8, -38, 3), (-3.6, 28, 3), (1, 40, 3)]), -9, 9); g.add("body", cl, "steel", bevel=.5, tag="clip")
# prints and marks
g.marks.append(dict(kind="glow", image="radio_window", at=(-6, 37.0, 32.5), side="F", w=30.6, h=18.8, reach=1.2, only="window", power=.80)); g.label("dont_drop", (0, 38.2, 4.5), "F", 43, 9.4, rot=-1.2, reach=1.5, wear=.30, only="plate")
for t, z in (("-", 26.8), ("+", 38.2)): g.text(t, (19.0, 38.4, z), "F", 4.2, depth=0, font="print", fill="white", reach=2, only="key", alpha=.8)
g.text("TALK", (HW + 4.2, 20, 7), ((1, 0, 0), (0, 0, 1)), 4.4, depth=.3, font="engrave", reach=3, only="talk"); g.stipple([(12.5, -14), (27.5, -14), (27.5, -2), (12.5, -2)], "R", "lines", 2.4, .5, reach=4, only="talk", at=(HW + 4, 0, 0)); g.stipple([(12.5, 16), (27.5, 16), (27.5, 28), (12.5, 28)], "R", "lines", 2.4, .5, reach=4, only="talk", at=(HW + 4, 0, 0))
g.groove([(-HW, -20), (HW, -20)], "K", 1.0, .5, reach=4, only="case", at=(0, 4, 0)); [g.groove([(10, -H + 26 + 5 * k), (30, -H + 26 + 5 * k)], s, 1.6, .5, reach=3, only="case", at=(HW * (1 if s == "R" else -1), 0, 0)) for k in range(4) for s in "LR"]
for at_, r, k, st in (((HW, 20, 7), 26, .6, "rub"), ((0, 36, -H), 34, .6, "rub"), ((-HW, 36, H), 24, .5, "rub"), ((HW, 36, H - 6), 22, .6, "rub"), ((0, 38, -22), 30, .45, "dirt"), ((15, 19, H + 5), 14, .6, "rub")): g.wear(at_, r, k, st)
g.socket("clip", (0, 0, 10), fwd=(0, 1, 0)); g.socket("lamp", (-2, 19, H + 4), up=(0, 0, 1)); g.socket("speaker", (0, 38, -25)); g.socket("talk", (HW + 4, 20, 7), fwd=(1, 0, 0))
g.extra.update(mid=(0, 20, 15), hold=dict(pos=(.05, .33, -.10), yaw=200, pitch=0, roll=0)); prop_views(g, (-HW, 0, -H), (HW + 4, 38, H + 63), 1)
done(g, ())

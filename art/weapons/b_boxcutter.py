"""Box Cutter - the knife everybody starts with. Heavy snap-off cutter from the receiving dock: die-cast handle in chipped evergreen, orange thumb slider, cloth
tape on the tail, a fresh blade. The part `blade` (blade and slider) slides back 56 mm along -Y into the handle."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b_common import *

g = Gun("wpn_boxcutter", tex=1024, lods=((1.0, 2.5), (.42, 8.0), (.14, 1e9))); g.part("blade", (0, 62, 4))
CZ = 1.0                                                                 # middle of the blade channel

# handle: thicker in the palm, pinched behind the slider, flared at the nose
side = s_ext([(-62, -11, 7), (-62, 11, 7), (-34, 13.5, 40), (4, 14.5, 60), (40, 15.8, 40), (66, 14.6, 8), (70, 12.5, 3), (70, -10.8, 3), (62, -14.4, 5), (50, -13.6, 14), (41, -17.4, 5), (34, -17.0, 8), (18, -13.2, 30), (-14, -14.6, 40), (-44, -14.0, 30)], -9.2, 9.2, r=4.6, half=swell([-62, -20, 24, 52, 70], [8.2, 9.2, 8.2, 8.6, 6.6], 22, 1))
slot = s_box((-20, -26, 2.6), (-3, 58, 8.2), 1.2); channel = s_box((-1.05, -50, CZ - 9.4), (1.05, 90, CZ + 9.4), .2); eye = s_cyl((-20, -53, 0), (20, -53, 0), 3.6, 1)
jimp = [s_cyl((-20, 30 + 4.4 * k, 17.6), (20, 30 + 4.4 * k, 17.6), 2.3, .2) for k in range(6)]
mold(g, "body", s_sub(side, slot, channel, eye, *jimp, k=.6), (-10, -63, -19), (10, 72, 17), "cast_green", vox=.62, tris=2900, tag="handle", uv=1.0)

wide = swell([-62, -20, 24, 52, 70], [8.2, 9.2, 8.2, 8.6, 6.6], 22, 1)
for k in range(9):                                                      # raised ribs cast into both sides
    y = -14 + 4.7 * k; h = float(wide(np.array([[0.0, y, 0.0]]))[0])
    for s_ in (-1, 1): g.add("body", prism(stadium(y - 1.6, -8.6, y + 1.6, -1.6, 1.15, 4), min(s_ * (h - .8), s_ * (h + .62)), max(s_ * (h - .8), s_ * (h + .62))), "cast_green", bevel=.35, tag="rib", share=f"rib{s_}", uv=.9)

# steel nose with a folded lip, two rivets
ns = s_sub(s_ext([(62, -10.6, 1.5), (76, -10.0, 1.5), (78, -8.5, 2), (78, 10.2, 2), (76, 11.6, 1.5), (62, 12.0, 1.5)], -9.0, 9.0, r=1.2, half=swell([60, 68, 72, 79], [5.4, 5.3, 4.6, 3.0], 5, 1)), s_box((-1.05, 40, CZ - 9.4), (1.05, 90, CZ + 9.4), .1), s_box((-3.6, 40, -30), (3.6, 66, 30), .5), k=.4)
mold(g, "body", ns, (-8, 60, -13), (8, 80, 14), "steel_bright", vox=.5, tris=700, tag="nose", uv=1.1)
for s in (-1, 1): g.add("body", bolt((s * 8.0, 60.5, -7.2), (s, 0, 0), 4.4, 1.5, kind="button"), "steel", share="riv", tag="screw")
for y in (-40, 14): g.add("body", bolt((9.0, y, 7.0), (1, 0, 0), 5.2, 1.4, kind="torx"), "steel", share="scr", tag="screw")

# belt clip on the right side
c = prism(fillet([(8.9, 10), (8.9, -2, 1.5), (12.4, -6, 3), (12.6, -36, 6), (10.4, -46, 5), (12.8, -55, 1), (13.8, -54.4, .4), (11.6, -45.6, 5), (13.8, -36, 6), (13.7, -4.6, 3), (10.2, -.6, 1.5), (10.2, 10)]), 2.8, 11.2, "Z"); g.add("body", c, "steel_dark", bevel=.3, tag="clip", uv=1.0); g.add("body", bolt((10.1, 5, 7), (1, 0, 0), 5.0, 1.3, kind="torx"), "steel", tag="screw")

# cloth tape around the tail, loop of cord through the eye
A0, ax, e1 = np.array((0, -48.0, 0.0)), np.array((0, 1.0, 0)), np.array((0, 0, 1.0)); fat = s_grow(s_ext([(-62, -11, 7), (-62, 11, 7), (-34, 13.5, 40), (4, 14.5, 60), (20, 15, 9), (20, -13.2, 9), (-14, -14.6, 40), (-44, -14.0, 30)], -9.2, 9.2, r=4.6, half=swell([-62, -20, 24], [8.2, 9.2, 8.2], 22, 1)), .35)
def tape(p): d = p - A0; t = d[:, 1]; a = np.arctan2(d[:, 0], d[:, 2]) / (2 * math.pi); q = t / 9.0 + a; w = q - np.floor(q); return np.maximum(fat(p) - .38 * np.where(w < .88, 1 - w, .12 + (w - .88) / .12 * .88), np.maximum(-t, t - 25.0))
mold(g, "body", tape, (-12, -50, -18), (12, -21, 18), "griptape", vox=.55, tris=1500, tag="tape", uv=1.0); g.extra["tape"] = [A0.tolist(), ax.tolist(), e1.tolist(), 9.0]
cord = spline([(-9.5, -53, 0), (-11.5, -58, -3), (-8, -67, -9), (-1, -74, -12), (6, -70, -12), (10.5, -60, -5), (9.5, -53, 0), (0, -53, 0)], 3.0, closed=True); g.add("body", sweep(cord, 1.35, 8, closed=True), "cord", tag="cord", uv=.9)

# blade: 18 mm wide, ground edge below, break-off lines, plus the slider it hangs on
bl = prism([(-.5, CZ + 9), (.5, CZ + 9), (.5, CZ - 5.0), (.03, CZ - 9), (-.03, CZ - 9), (-.5, CZ - 5.0)], 8, 128, "Y"); cut(bl, prism([(128.2, CZ - 9.1), (140, CZ - 9.1), (140, 30), (116.2, 30), (116.2, CZ + 9.0)], -5, 5)); g.add("blade", bl, "blade", tag="blade", wrap=None, uv=1.25, hard=20)
for k in range(5): y = 74.5 + 9.6 * k; [g.groove([(y, CZ + 9), (y + 10.4, CZ - 9)], side=sd, w=.34, depth=.16, reach=2, only="blade") for sd in "LR"]
sl = s_add(s_box((-11.6, 36, 2.2), (-8.4, 57, 8.6), 1.3), s_ext([(38, 2.6, 1.5), (55, 2.6, 1.5), (54, 8.2, 1.5), (39, 8.2, 1.5)], -14.2, -9, r=1.2), k=1.2)
def slider(p): k = (p[:, 1] - 38) / 2.6; t = np.abs(k - np.floor(k) - .5) * 2; u = np.clip((t - .3) / .4, 0, 1); return sl(p) + .8 * u * np.clip((-12.2 - p[:, 0]) / 1.2, 0, 1)
mold(g, "blade", slider, (-15.5, 35, 1), (-8, 58, 10), "plastic_orange", vox=.5, tris=900, tag="slider", uv=1.15); g.add("blade", box2((-9.5, 38, 3.4), (-.4, 55, 7.4)), "steel", bevel=.3, tag="carrier")

g.socket("muzzle", (0, 128, CZ - 9)); g.socket("grip_r", (0, 0, 0)); g.socket("eject", (9, 0, 0)); g.socket("sight", (0, 0, 14)); g.socket("iron_eye", (0, -200, 60)); g.socket("under", (0, 0, -14), up=(0, 0, -1)); g.socket("grip_l", (0, 0, 0)); g.socket("mag", (0, 62, 4)); g.socket("stock", (0, -62, 0))
g.text("CUT AWAY FROM YOURSELF", (-8, 3.0, 11.2), "L", 2.0, depth=0, font="print", fill="white", reach=4, only="handle"); g.text("RECEIVING", (9, 40.4, -3.0), "R", 2.9, depth=.22, fill="white", reach=4, only="handle"); g.text("VC-18 HD", (-8, 44.5, -8.6), "L", 2.2, reach=5, only="handle"); g.text("18 mm", (0, 91.0, CZ + 5.4), "L", 1.7, reach=2, only="blade", depth=0, fill="dark")
g.wear((-10, 20, -6), 24, .7, "rub"); g.wear((9, -5, 4), 40, .8, "rub"); g.wear((0, 100, -8), 30, .5, "smudge"); g.wear((0, 60, 0), 22, .5, "dirt")
g.extra.update(mid=(0, 32, 0), hold=dict(pos=(.060, .215, -.078), yaw=30, pitch=20, roll=-24), icon_step=.9)
tidy(g); g.finish(cull=False)

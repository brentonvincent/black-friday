"""The few signs of the base: evergreen boards with white letters. Texts and pictures: tex.py. The artists may add more."""
import json, os
from base import *
import layout
C = layout.C; J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "signs.json"))); W, H = J["size"]
def board(name, lit=False):
    def fn(m):
        x, y, w, h, wm, hm = J["at"][name]; a, b = wm / 2, hm / 2; u0, u1, v0, v1 = x / W, (x + w) / W, 1 - (y + h) / H, 1 - y / H
        m.box(-a - .02, a + .02, -b - .02, b + .02, 0, .035, "car_green", skip="z" if not lit else ""); m.quad((a, -b, -.002), (-a, -b, -.002), (-a, b, -.002), (a, b, -.002), "car_sign_lit" if lit else "car_sign", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    return fn
# name of the print, x, y, z, angle: 0 looks north and is read by somebody who looks south
PLACES = [("gap", 4.0, .56, 3.13, 180), ("gap", -4.0, .56, -11.13, 0), ("rails", -26.6, C.LOW + .60, -8.92, 0), ("rails", 24, C.LOW + .60, 10.18, 0), ("anchor", -3.39, 1.9, -4, 90), ("lookout", 0, 7.05, -21.96, 180), ("front", 0, 5.4, 13.96, 0), ("dispatch", -21.0, 5.6, 13.96, 0), ("sorting", 21.0, 5.6, 13.96, 0),
          ("landing", 10.6, 5.75, 14.54, 180), ("landing", -10.6, 5.75, 14.54, 180), ("hangar", 9.7, C.LOW + 3.45, 13.76, 0), ("hangar", -13.3, C.LOW + 3.45, 13.76, 0), ("burner", 4.5, C.LOW + 3.0, -14.96, 180), ("west", -29.96, 3.05, 5.5, -90), ("trays", 29.96, 3.05, -1.5, 90), ("ocean", -16.6, .42, 41.81, 0), ("returns", 7.10, .58, -5.0, -90), ("wind", 0, 2.4, 14.54, 180)]
def everything(s):
    for n in sorted({p[0] for p in PLACES}): s.mesh("car_sign_" + n, board(n), lm=0)
    for n, x, y, z, a in PLACES: s.piece("car_sign_" + n, x, y, z, yaw=a)
    s.mesh("car_exit", board("exit", True), lm=0)
    for x, y, z, a in ((-10.6, 5.35, 13.93, 0), (10.6, 5.35, 13.93, 0), (-29.93, 2.85, 5.5, -90), (29.93, 2.85, -1.5, 90), (4.5, C.LOW + 2.85, -15.46, 0), (-13.3, C.LOW + 3.22, 14.36, 180), (9.7, C.LOW + 3.22, 14.36, 180), (3.0, C.LOW + 3.0, 30.24, 0)): s.piece("car_exit", x, y, z, yaw=a, group=ALWAYS)

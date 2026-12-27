"""The big lighter that brings the tank to the landing deck in wave 15 (docs/changes/map_rules.md, 10:21; drawn by client/world_view.cpp where game/map_rules.h says: tank_ship()).
Origin = the middle of the deck's edge at deck height; the hull stands behind the edge, z 3.5 to 17.5. The ramp is a model of its own, its origin is the hinge at (0, 0, 3.5).
python3 art/maps/carrier/ship.py writes only these two models. They move, so they have no baked light (lm=0)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout
from base import *
def hull(m):
    m.box(-3.6, 3.6, -.10, 0, 3.5, 17.1, "car_plate", skip="y"); m.box(-4, 4, -.6, -.10, 3.5, 17.5, "car_hull", bevel=.08); m.box(-3.0, 3.0, -1.05, -.6, 5.2, 15.8, "car_hull", bevel=.12, skip="Y")
    for e in (-1, 1):
        a, b = sorted((e * 3.6, e * 4.0)); m.box(a, b, -.10, 4.0, 3.5, 17.5, "car_hull", bevel=.05, skip="yY")
        a, b = sorted((e * 2.3, e * 4.0)); m.box(a, b, 0, 4.0, 3.5, 3.95, "car_hull", bevel=.05, skip="yY")                      # beside the opening
        a, b = sorted((e * 3.99, e * 4.03)); m.box(a, b, 2.75, 3.15, 3.7, 17.3, "car_rust"); m.box(a, b, .35, .47, 3.7, 17.3, "car_rust")
        for i in range(7): z = 5.0 + i * 1.9; a, b = sorted((e * 3.42, e * 3.6)); m.box(a, b, 0, 4.0, z - .09, z + .09, "car_steel", skip="yY")      # ribs
        a, b = sorted((e * 3.30, e * 3.42)); m.box(a, b, 1.05, 1.17, 4.6, 16.9, "car_orange", bevel=.02)                          # what the straps hang on
        a, b = sorted((e * 2.27, e * 2.33)); m.box(a, b, 0, 4.0, 3.46, 3.54, "car_orange")
        for z in (6.6, 14.4):                                                                                                 # four lift bells on short arms, as on the small ones
            with m.at(e * 5.45, 0, z): m.lathe([(1.2, .45), (1.45, .45), (1.45, .80), (1.2, 3.3), (.40, 3.55), (.02, 3.58)], "car_hull", 24); m.lathe([(.02, .85), (1.2, .85)], "car_glow_dim", 24)
            a, b = sorted((e * 3.95, e * 4.75)); m.box(a, b, 1.5, 1.9, z - .28, z + .28, "car_steel", bevel=.04); m.box(a, b, 2.5, 2.75, z - .16, z + .16, "car_steel", bevel=.03)
    m.box(-3.6, 3.6, 0, 4.0, 17.1, 17.5, "car_hull", skip="yYxX"); m.box(-4.12, 4.12, 4.0, 4.4, 3.42, 17.6, "car_hull", bevel=.10); m.box(-2.3, 2.3, 4.0, 4.02, 3.5, 3.9, "car_hull")
    for x in (-1.7, 1.7): m.box(x - .10, x + .10, 3.93, 4.0, 5.0, 16.4, "car_glow_dim", skip="Y")                                    # two strips of light along the ceiling
    m.box(-1.5, 1.5, 4.4, 4.9, 13.6, 16.6, "car_hull", bevel=.10, skip="y"); m.box(-1.2, 1.2, 4.55, 4.78, 13.57, 13.62, "car_screen_o")  # where the pilot sits
def ramp(m):
    m.box(-2.3, 2.3, -.12, 0, -4.0, 0, "car_plate", bevel=.02)
    for e in (-1, 1): a, b = sorted((e * 2.18, e * 2.3)); m.box(a, b, 0, .09, -3.95, -.05, "car_orange", bevel=.015, skip="y")
    for i in range(8): z = -.3 - i * .47; m.box(-2.05, 2.05, 0, .028, z - .035, z + .035, "car_steel", skip="y")
def everything(s): s.mesh("car_lighter_big", hull, lm=0, dirt=.5); s.mesh("car_lighter_big_ramp", ramp, lm=0, dirt=.4)
if __name__ == "__main__": s = layout.build(True); everything(s); print("car_lighter_big, car_lighter_big_ramp written")

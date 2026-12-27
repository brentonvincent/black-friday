#!/usr/bin/env python3
"""The rods that carry the walkways, in two parts: cut at the turnbuckle, where fx_sway.cpp bends them for a second after a blast. Same shape as `rod()` in art/map/upper_look.py (arch_walk_rod_*): while they stand still
the map shows its own, so nothing may jump when one takes the place of the other.   art/fx/rods.py [folder for the .bfm files, usually data/mesh]"""
import os, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(here, "..", "map"))
import kit, upper as U, upper_look
from kit import Mesh
CUT, BOLT, hexbolt = 1.71, "metal_galv", upper_look.hexbolt                              # the middle of the turnbuckle, meters over the floor of the walkway: CUT in fx_sway.cpp
if len(sys.argv) > 1: kit.MESH_DIR = os.path.abspath(sys.argv[1])

def low(m):
    m.tube((0, -.05, 0), (0, CUT, 0), .009, "metal_galv", 6)
    with m.lod(0):
        m.box(-.03, .03, -.024, -.016, -.03, .03, BOLT); m.tube((0, -.040, 0), (0, -.024, 0), .017, BOLT, 6, smooth=False, caps="0"); m.tube((0, -.004, 0), (0, .012, 0), .017, BOLT, 6, smooth=False, caps="1")
        [m.box(s * .013 - .004, s * .013 + .004, 1.62, CUT, -.009, .009, BOLT) for s in (-1, 1)]; m.tube((0, 1.60, 0), (0, 1.624, 0), .017, BOLT, 6, smooth=False, caps="01")
def high(m, top, clamp):
    m.tube((0, CUT, 0), (0, top, 0), .009, "metal_galv", 6)
    with m.lod(0):
        [m.box(s * .013 - .004, s * .013 + .004, CUT, 1.80, -.009, .009, BOLT) for s in (-1, 1)]; m.tube((0, 1.796, 0), (0, 1.820, 0), .017, BOLT, 6, smooth=False, caps="01")
        if clamp: m.box(-.055, .055, top - .02, top + .012, -.035, .035, BOLT, bevel=.003); [m.box(s * .050 - .008, s * .050 + .008, top, top + .062, -.022, .022, BOLT) for s in (-1, 1)]; hexbolt(m, (.058, top + .03, 0), (1, 0, 0))
        else: m.tube((0, top - .018, 0), (0, top - .002, 0), .017, BOLT, 6, smooth=False, caps="0"); m.box(-.026, .026, top - .002, top + .003, -.026, .026, BOLT)

for name, fn in (("fx_rod_low", low), ("fx_rod_j", lambda m: high(m, 7.71 - U.HALL, True)), ("fx_rod_t", lambda m: high(m, 7.667 - U.HALL, False)), ("fx_rod_d", lambda m: high(m, 4.89 - U.DOCK_UP, True))):
    m = Mesh(name, (14, 1e9), 0, .2); fn(m); print(name, m.save(), "triangles")

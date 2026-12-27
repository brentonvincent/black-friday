"""Pallets and pods on the landing deck that the tank rolls flat (marker "block", src/game/blocks.h). They are not in the map file: the rules put box and model there. Every kind has three models: whole, pushed about, flat on the floor."""
import math
import numpy as np
import layout
from base import *
from reuse import Parts
C = layout.C
KINDS = {                                                   # name in the card: what it is made from, stretched in height by, surface, low (one can shoot over it)
    "pallet": ("pallet_boxes_a", 1.0, "cardboard", True), "pallet_high": ("pallet_boxes_b", 1.9 / 1.65, "cardboard", False), "pod": ("car_pod", 1.0, "plastic", False)}
def wave(p, k): return math.sin(3.1 * p[0] + 5.3 * p[2] + 4.7 * p[1] + 1.9 * k)          # a number between -1 and 1 that hangs on the place: near and far levels of a model fall apart in the same way
def shoved(high):
    """Somebody ran into it: every carton a little out of its place, the upper ones more."""
    def move(lo, hi, mat):
        c = (lo + hi) / 2; up = max(c[1] - .15, 0); w = min(up, 1.2)
        return rot_yaw(.22 * wave(c, 1) * min(up * 3, 1)) @ rot_roll(.05 * wave(c, 3) * w) @ np.diag([1, high, 1]), c, (c[0] + .07 * wave(c, 2) * w, c[1] * high, c[2] + .07 * wave(c, 4) * w)
    return move
def flat(high):
    """Rolled over: cartons as flat as cardboard, spread over the floor, the boards of the pallet broken under them. Never higher than a hand is wide: one walks over it."""
    def move(lo, hi, mat):
        if mat in ("rt_metal", "metal_galv") and (hi - lo).max() < .06: return None          # nails
        c = (lo + hi) / 2; d = hi - lo; board = hi[1] < .17; far = 1.10 if board else 1.42
        thin = min(1.0, (.05 if board else .035) / max(d[1], 1e-6)); y = .045 + .018 * wave(c, 5) if board else .075 + .035 * wave(c, 6)
        return rot_yaw((.35 if board else 1.1) * wave(c, 1)) @ rot_roll(.03 * wave(c, 3)) @ np.diag([1.04, thin, 1.04]), c, (c[0] * far + .05 * wave(c, 2), y, c[2] * far + .05 * wave(c, 4))
    return move
def dent(m, src, k):
    """The pod: k = 1 a dented side and a lid that no longer closes, k = 2 pressed down to a sheet."""
    def move(lo, hi, mat):
        c = (lo + hi) / 2; lid = lo[1] > 1.1 and hi[0] - lo[0] > 1.5; w = hi[1] - lo[1]
        if k == 1: return (rot_yaw(.05 if lid else 0) @ rot_roll(.09 if lid else 0) @ np.diag([1, .97 if not lid else 1, .95 if not lid else 1]), c, (c[0] + (.05 if lid else 0), c[1] + (.05 if lid else 0), c[2]))
        y = .10 if lid else .035 + .04 * (lo[1] / 1.5); return (rot_yaw(.16 if lid else .02 * wave(c, 1)) @ np.diag([1.06, min(1.0, .045 / max(w, 1e-6)), 1.10]), c, (c[0] * 1.06 + (.10 if lid else 0), y, c[2] * 1.14))
    src.put(m, move)
def models(s):
    for kind, (name, high, _, _) in KINDS.items():
        p = Parts(name); L = [l for l in p.lods[:-1]] + [1e9]
        if kind == "pod": s.mesh("car_pod_cracked", lambda m: dent(m, p, 1), L, lm=0); s.mesh("car_pod_flat", lambda m: dent(m, p, 2), L, lm=0); continue
        if high != 1: s.mesh("car_" + kind, lambda m: p.put(m, lambda lo, hi, mat: (np.diag([1.0, high, 1.0]), np.zeros(3), np.zeros(3))), L, lm=0)
        s.mesh(f"car_{kind}_cracked", lambda m: p.put(m, shoved(high)), L, lm=0); s.mesh(f"car_{kind}_flat", lambda m: p.put(m, flat(high)), L, lm=0)
def card(): return {k: dict(mesh=[name if high == 1 else "car_" + k, f"car_{k}_cracked", f"car_{k}_flat"], surface=su, sight=True, thin=k != "pod", low=low) for k, (name, high, su, low) in KINDS.items()}
def everything(s):
    models(s)
    for k, x, z, a in C.COVER[C.UP]:
        if (k, x, z, C.UP) in layout.BLOCKS: w, d, h = C.KINDS[k]; s.mark("block", k, x, z, a, y=C.UP, a=w, b=d, c=h)

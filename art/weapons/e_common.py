"""Helpers of the fourth weapons artist (Three for Two, Special Order, Spin Cycle) on top of c_common.py. Millimeters, +Y muzzle, +Z up, +X right. Scripts e_*.py import everything from here.
  ring(n, r, ...)   points on a circle around the Y axis        around(n, make)   the same solid n times round an axis
  loop2(circles)    outline of a drive belt round two pulleys    inset(poly, d)    the same outline, d mm smaller
  on_side(s, ob)    a solid modelled for the right side, on the side s (-1 left, 1 right)"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contextlib, io, traceback
import numpy as np
from c_common import *                                               # noqa: F401,F403
from c_common import _plain_bool, _ob, _AX, _smin, _shared, FAST, done

_plain_bevel = _shared.bevel


def _line():
    w = [f for f in traceback.extract_stack() if os.path.basename(f.filename).startswith("e_") and os.path.basename(f.filename) != "e_common.py"]
    return f"line {w[-1].lineno}: {w[-1].line[:110]}" if w else "line ?"


def _named_bool(a, others, op, solver="MANIFOLD"):
    """The shared boolean, but a cutter that misses its target is reported with the line of the script."""
    t = io.StringIO()
    with contextlib.redirect_stdout(t): r = _plain_bool(a, others, op, solver)
    if "check the cutter" in t.getvalue(): print(f"[weapons] boolean {op} did nothing: {_line()}")
    return r


def _named_bevel(*a, **k):
    t = io.StringIO()
    with contextlib.redirect_stdout(t): r = _plain_bevel(*a, **k)
    if t.getvalue().strip(): print(t.getvalue().strip().replace("line ?", _line()))
    return r


_shared._bool = _named_bool; _shared.bevel = _named_bevel; bevel = _named_bevel


def ring(n, r, y=0.0, c=(0, 0), a0=0.0):
    """n points round the Y axis through c = (x, z), first one at a0 degrees (0 = right, 90 = up)."""
    return [(c[0] + r * math.cos(math.radians(a0 + 360 * k / n)), y, c[1] + r * math.sin(math.radians(a0 + 360 * k / n))) for k in range(n)]


def inset(poly, d):
    """Convex outline moved inwards by d."""
    P = np.array(poly, float); n = len(P); area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)); s = 1 if area > 0 else -1; out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; u, v = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b); n1, n2 = s * np.array((-u[1], u[0])), s * np.array((-v[1], v[0])); m = n1 + n2; m /= max(1e-9, m @ m) / 2; out.append(tuple(b + m * d))
    return out


def loop2(c1, r1, c2, r2, n1=28, n2=10):
    """Closed outline (a, b) of a belt that runs round two circles."""
    c1, c2 = np.array(c1, float), np.array(c2, float); w = c2 - c1; L = np.linalg.norm(w); a = math.degrees(math.atan2(w[1], w[0])); t = math.degrees(math.acos((r1 - r2) / L))
    return arc(*c1, r1, a + t, a + 360 - t, n1) + arc(*c2, r2, a - t, a + t, n2)


def on_side(s, ob): return ob if s > 0 else flip(ob)


def tilt(ob, yaw=0.0, pitch=0.0, roll=0.0, about=(0, 0, 0)):
    """Turn about Z, then X, then Y."""
    if yaw: rot(ob, yaw, "Z", about)
    if pitch: rot(ob, pitch, "X", about)
    if roll: rot(ob, roll, "Y", about)
    return ob

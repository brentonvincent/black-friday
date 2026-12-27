"""Additions of the third weapons artist to b_common.py (millimeters, +Y muzzle, +Z up, +X right). Scripts c_*.py import everything from here.
  FAST          True while shaping (c_build.py ... --fast): no hidden-triangle search, even texture density
  done(g, cams) tidy() and finish(), or only finish() while shaping"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contextlib, io, traceback
import numpy as np
from b_common import *                                               # noqa: F401,F403
from b_common import _plain_bool, _ob, _AX, _smin, _heal
import common as _shared
import subprocess, tempfile

FAST = bool(os.environ.get("BF_FAST"))


def _named_bool(a, others, op, solver="MANIFOLD"):
    """The shared boolean, but a cutter that misses its target is reported with the line of the script."""
    t = io.StringIO()
    with contextlib.redirect_stdout(t): r = _plain_bool(a, others, op, solver)
    if "check the cutter" in t.getvalue():
        w = [f for f in traceback.extract_stack() if os.path.basename(f.filename).startswith(("c_", "d_")) and f.name != "_named_bool"]; print(f"[weapons] boolean {op} did nothing: line {w[-1].lineno if w else '?'}: {w[-1].line[:110] if w else ''}")
    return r


_shared._bool = _named_bool


def tidy(g, cams=(), lo=.72, hi=1.25):
    """Same result as b_common.tidy (drop triangles no ray can leave, sharper paint where the cameras look), but the rays run on several cores, see c_rays.py."""
    D = tempfile.mkdtemp(prefix="c_rays_"); a, b = os.path.join(D, "in.npz"), os.path.join(D, "out.npz"); parts = [[s for s in g.solids if s["part"] == k] for k in g.parts]; parts = [S for S in parts if S]; z = dict(parts=len(parts), eyes=np.array(cams, float).reshape(-1, 3)); gone = total = 0
    for i, S in enumerate(parts): z[f"tree{i}"] = np.concatenate([s["V"][s["T"]] for s in S if "glass" not in s["material"] or len(S) == 1]); z[f"tri{i}"] = np.concatenate([s["V"][s["T"]] for s in S])
    np.savez(a, **z); subprocess.run([_shared.VENV, "-B", os.path.join(_shared.HERE, "c_rays.py"), a, b], check=True); r = np.load(b)
    for i, S in enumerate(parts):
        k = 0
        for s in S:
            n = len(s["T"]); P = s["V"][s["T"]]; area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); live, see = r[f"live{i}"][k:k + n], r[f"see{i}"][k:k + n]; k += n; total += n; s["see"] = (see * area).sum() / max(area.sum(), 1e-9)
            if s["share"] is not None: continue
            if live.any(): live = _heal(s["T"], P, area, live)
            if live.any() and not live.all(): gone += int((~live).sum()); s.update(T=s["T"][live], N=s["N"][live], G=s["G"][live])
    top = {}
    for s in g.solids:
        if s["share"] is not None: top[s["share"]] = max(top.get(s["share"], 0), s["see"])
    for s in g.solids: s["uvs"] *= lo + (hi - lo) * min(1.0, 1.7 * top.get(s["share"], s["see"]))
    os.remove(a); os.remove(b); os.rmdir(D); print(f"[weapons] {g.name}: dropped {gone} hidden triangles of {total}")


def done(g, cams, drop=()):
    """drop: helper parts that only the one-piece version needs (three of the four noses); their own mesh files are not wanted."""
    if not FAST: tidy(g, cams=cams)
    g.finish(cull=False)
    for k in drop:
        p = os.path.join(_shared.ROOT, "data", "mesh", g.parts[k]["name"] + ".bfm")
        if os.path.exists(p): os.remove(p)

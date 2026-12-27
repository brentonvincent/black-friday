"""Black Friday - numeric checks of every clip: foot sliding, foot penetration, leg stretch, joint limits, loop closure, speed jumps.
~/gen3d/.venv/bin/python -B art/characters/anim_check.py [clip,..] [--file]     --file checks data/anim/human.bfa as exported."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_rig as R, anim_core as A, anim_clips as C
H = R.HEAD


def pts(M, s):
    """World positions of heel, ball and toe tip soles."""
    f, t = M[f"foot_{s}"], M[f"toe_{s}"]; F0, T0 = np.linalg.inv(R.REST[f"foot_{s}"]), np.linalg.inv(R.REST[f"toe_{s}"]); an, ba, te = H[f"foot_{s}"], H[f"toe_{s}"], R.TAIL[f"toe_{s}"]; d = R._n((te - an) * (1, 1, 0)); fl = lambda p: np.array((p[0], p[1], 0., 1.))
    return (f @ F0 @ fl(an - d * A.HEEL_BACK))[:3], (f @ F0 @ fl(ba))[:3], (t @ T0 @ fl(te))[:3]


def check(name, fr, info, stride, loop):
    n = len(fr); dt = 1 / C.FPS; dur = (n - 1) * dt; hd = info.get("heading", 0); v = (A.rz(hd) @ np.array((0, 1, 0))) * (stride / dur if loop and stride else 0); out = {}
    slide, low = 0., 0.; seq = {s: np.array([pts(m, s) for m in fr]) for s in "rl"}
    for s in "rl":
        P = seq[s]; low = min(low, P[:, :, 2].min())
        for k in range(3):
            z = P[:, k, 2]
            for i in range(n - 1):
                if z[i] < .004 and z[i + 1] < .004: slide = max(slide, np.linalg.norm((P[i + 1, k] - P[i, k])[:2] / dt + v[:2]))
    out["slide_cm_s"] = round(slide * 100, 1); out["lowest_cm"] = round(low * 100, 1)
    i = info.get("info")
    if i: out["leg"] = round(max(i["leg_r"] + i["leg_l"]), 3); out["knee"] = (int(min(i["knee_r"] + i["knee_l"])), int(max(i["knee_r"] + i["knee_l"]))); out["arm"] = round(max(i["arm_r"] + i["arm_l"]), 2); out["twist"] = int(max(np.abs(i["twist_r"] + i["twist_l"]))); out["wrist_r"] = int(max(i["wrist_r"])); out["wrist_l"] = int(max(i["wrist_l"]))
    J = np.array([[m[b][:3, 3] for b in R.NAMES] for m in fr]); acc = np.abs(np.diff(J, 2, axis=0)) / dt / dt; w = np.unravel_index(np.argmax(np.linalg.norm(np.diff(J, 2, axis=0), axis=2)), acc.shape[:2]); out["max_acc"] = f"{np.linalg.norm(np.diff(J, 2, axis=0), axis=2).max() / dt / dt:.0f} m/s2 {R.NAMES[w[1]]}@{w[0] + 1}"; out["hips_z"] = (round(float(J[:, 1, 2].min()), 3), round(float(J[:, 1, 2].max()), 3))
    if loop: a, b = np.array([J[1] - J[0], J[-1] - J[-2]]); out["loop_jump_mm"] = round(float(np.linalg.norm(a - b, axis=1).max()) * 1000, 1)
    return out


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; names = a[0].split(",") if a else list(C.CLIPS)
    if "--file" in sys.argv: import anim_view as W
    for nme in names:
        c = C.CLIPS[nme]
        if c["add"]: print(f"{nme:14s} additive"); continue
        if "--file" in sys.argv: fr, k = W.clip_from_file(nme); r = check(nme, fr, dict(heading=c.get("heading", 0)), k["stride"], bool(k["flags"] & 1))
        else: fr = C.frames(nme); r = check(nme, fr, c, c["stride"], c["loop"])
        print(f"{nme:14s}", "  ".join(f"{k} {v}" for k, v in r.items()))

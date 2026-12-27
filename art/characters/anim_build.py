"""Black Friday - writes data/anim/human.bfa (all clips) and data/anim/human_events.json from anim_clips.py. Plain Python, about a minute.
~/gen3d/.venv/bin/python -B art/characters/anim_build.py [out folder]
Same layout and axes as art/lib/bfexport.export_clips (checked against it); additive clips are stored as pure differences with flag 2."""
import json, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); sys.path.insert(0, HERE)
import base_rig as R, anim_core as A, anim_clips as C
G = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)       # blender -> game axes


def quat(m):
    """Rotation matrix -> x, y, z, w."""
    t = np.trace(m)
    if t > 0: s = np.sqrt(t + 1) * 2; q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4)
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-12)) * 2; q = [0, 0, 0, 0]; q[i] = s / 4; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s
    q = np.array(q, float); return q / np.linalg.norm(q)


def pack(name):
    c = C.CLIPS[name]; L = C.deltas(name) if c["add"] else [A.to_local(M) for M in C.frames(name)]; F = np.zeros((len(L), len(R.NAMES)), dtype=[("r", "<i2", 4), ("t", "<f4", 3)]); prev = {}
    for f, l in enumerate(L):
        for i, n in enumerate(R.NAMES):
            m = G @ l[n] @ G.T; q = quat(m[:3, :3])
            if c["add"] and q[3] < 0: q = -q                                # differences: always the short way from identity
            elif i in prev and np.dot(prev[i], q) < 0: q = -q
            prev[i] = q; F[f, i]["r"] = np.round(np.clip(q, -1, 1) * 32767).astype(int); F[f, i]["t"] = m[:3, 3]
    if c["add"]: F[0]["r"] = F[-1]["r"] = (0, 0, 0, 32767); F[0]["t"] = F[-1]["t"] = 0
    if c["loop"]: F[-1] = F[0]
    return F


def build(out):
    names = [n.rstrip("*+") for n in R.CLIPS]; F = [pack(n) for n in names]; first = 0; os.makedirs(out, exist_ok=True); p = os.path.join(out, "human.bfa")
    with open(p + ".tmp", "wb") as f:
        f.write(struct.pack("<III", 0x31414642, len(names), len(R.NAMES)))
        for n, x in zip(names, F): c = C.CLIPS[n]; f.write(n.encode().ljust(32, b"\0") + struct.pack("<IfIIf", len(x), C.FPS, 2 if c["add"] else 1 if c["loop"] else 0, first, c["stride"])); first += len(x)
        for x in F: f.write(x.tobytes())
    os.replace(p + ".tmp", p); json.dump({n: {k: round(v, 3) for k, v in C.EVENTS[n].items()} for n in names if n in C.EVENTS}, open(os.path.join(out, "human_events.json"), "w"), indent=1); print(f"{p}: {len(names)} clips, {first} frames, {os.path.getsize(p) / 1e6:.2f} MB"); return names


if __name__ == "__main__": build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "anim"))

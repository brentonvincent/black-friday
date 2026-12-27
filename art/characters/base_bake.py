"""Black Friday - textures of the base person.
$PY art/characters/base_bake.py draw [cloth] [ext]     sews the details on the sheets: height maps and masks go to the scratch folder, art/characters/base_src/puff.npz says how far pockets and pads push the surface out
$PY art/characters/base_bake.py bake [cloth] [ext]     needs base_src/frames.npz (base_build.py low) and base_src/ao.npz (base_build.py ao): writes art/out/tex/chr_<sheet>_a/_n/_orm.png
$PY art/characters/base_bake.py tiles                  small repeating detail normals: weave, knit, leather
"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import base_sheet as B, base_paint as P
import cv2
SRC, ROOT = os.path.join(HERE, "base_src"), os.path.normpath(os.path.join(HERE, "..", "..")); TMP = os.path.join(ROOT, "build", "scratch", "char_base", "bake"); TEX = os.path.join(ROOT, "art", "out", "tex")
SHEETS = {"cloth": ("trousers", "shirt"), "ext": ("glove", "boot", "sole", "face", "eye", "hood")}


def draw(which):
    os.makedirs(TMP, exist_ok=True); f = f"{SRC}/puff.npz"; puff = dict(np.load(f)) if os.path.exists(f) else {}
    for a in which:
        t = time.time(); s = B.Sheet(SHEETS[a], 4096); P.draw(s); np.save(f"{TMP}/{a}_h.npy", s.h); np.save(f"{TMP}/{a}_big.npy", s.big); np.savez(f"{TMP}/{a}_masks.npz", **{k: np.round(np.clip(v, 0, 1) * 255).astype(np.uint8) for k, v in s.mask.items()})
        flat = sum((v * s.mask[k] for k, v in (("cargo", 1.), ("pocket", 1.), ("patch", .8), ("belt", .5), ("strap", 0.)) if k in s.mask), np.zeros((s.N, s.N), np.float32)).clip(0, 1); flat = s.fill(cv2.GaussianBlur(flat, (0, 0), 14))
        for n in s.names:
            if n in ("trousers", "shirt"): puff[n + "_S"] = s.points(n, flat).astype(np.float32)
        for n in s.names: d = s.parts[n]["d"]; v = s.points(n, s.big); puff[n + "_X"] = v.astype(np.float32); G = d["G"]; Q = d["Q"]; S = G.shape[1] - 1; c = np.stack([G[:, 0, 0], G[:, 0, S], G[:, S, S], G[:, S, 0]], 1); u = np.zeros(len(d["P"])); k = np.zeros(len(d["P"])); np.add.at(u, Q.reshape(-1), v[c.reshape(-1)]); np.add.at(k, Q.reshape(-1), 1); puff[n + "_P"] = (u / np.maximum(k, 1)).astype(np.float32); print(f"  {n}: padding up to {v.max() * 1000:.1f} mm", flush=True)
        print(f"{a}: drawn in {time.time() - t:.0f} s", flush=True)
    np.savez_compressed(f, **puff)


if __name__ == "__main__":
    a = sys.argv[1:]; w = [k for k in SHEETS if k in a] or list(SHEETS)
    if "draw" in a: draw(w)
    if "bake" in a: import base_color; base_color.bake(w)
    if "tiles" in a: import base_color; base_color.tiles()

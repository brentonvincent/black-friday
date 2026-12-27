"""Is the suit of the Juggernaut whole when his armor has fallen off? The same look from all sides as gear_check.py, once with all plates, then without the arms, without arms and legs, without any.
  blender -b --factory-startup -P art/characters/gear_b/bare.py [-- data/mesh/fit_juggernaut_a.bfm]        half a minute
Below 2 cm2 nobody sees an opening."""
import glob, json, os, sys, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); os.chdir(ROOT); sys.path.insert(0, "art/characters"); sys.dont_write_bytecode = True
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; sys.argv = sys.argv[:1]; import gear_check as K
MATS = {}
for f in glob.glob("data/materials/*.json"): j = json.load(open(f)); MATS.update(j.get("materials", j))
P, T, M, *_ = K.load(a[0] if a else "data/mesh/fit_juggernaut_a.bfm")
for gone in ((), ("plate1",), ("plate1", "plate2"), ("plate1", "plate2", "plate3")):
    idx = np.flatnonzero([not any(m.endswith(g) for g in gone) for m in M]); two = {i for i, o in enumerate(idx) if MATS.get(M[o], {}).get("two_sided")}
    H = sorted(((v, k) for k, v in K.holes(P, T[idx], two).items() if v[0] >= 2), key=lambda e: -e[0][0]); print("[bare] without", " ".join(gone) or "nothing", "-", len(H), "spots of 2 cm2 and more")
    for (cm, i, yaw, pitch), (z, side) in H[:10]: print(f"[bare]   {cm:5.1f} cm2 at {z * .05 + .025:.2f} m, {side}: next to {M[idx[i]]} (yaw {yaw:.0f}, pitch {pitch})")

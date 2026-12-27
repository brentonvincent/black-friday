"""Keeps the finished sculpt of the attack dog with the scripts, so that every later step can be repeated without the generator.
  dog_src.py pack|unpack <work folder>      art/creatures/dog_src/ holds: dog_high (the sculpt), mouth_tag (its mouth), low (the hand-checked quads)
body_b12.png, head_h43.png and jobs.json are the two generated pictures and the settings for mesh_batch.py that the sculpt was made from (a new run gives a close, not an identical one)."""
import os, sys
import numpy as np
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dog_src"); FILES = ("dog_high", "mouth_tag", "low")
do, w = sys.argv[1:3]
for n in FILES:
    a, b = (os.path.join(w, n + ".npz"), os.path.join(SRC, n + ".npz"))[:: 1 if do == "pack" else -1]; os.makedirs(os.path.dirname(b), exist_ok=True); d = dict(np.load(a))
    if do == "pack": np.savez_compressed(b, **{k: v.astype(np.int32) if v.dtype == np.int64 else v for k, v in d.items()})
    elif not os.path.exists(b): np.savez(b, **{k: v.astype(np.int64) if v.dtype == np.int32 else v for k, v in d.items()})
    print(f"[{do}] {n} {os.path.getsize(b) / 1e6:.1f} MB")

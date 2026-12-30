"""Writes data/materials/weapons_f.json. Plain python, run after painting: python3 art/weapons/f_materials.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); WORK = os.path.join(ROOT, "build", "scratch", "weapons_f", "work"); n = "wpn_raygun"
s = json.load(open(os.path.join(WORK, n + ".json"))); out = {n: dict(albedo=f"tex/{n}_a", normal=f"tex/{n}_n", orm=f"tex/{n}_orm", surface="plastic", emissive=f"tex/{n}_e", emissive_scale=2.6, detail="tex/wpn_grain_n", detail_scale=round(s["tex"] / s["info"]["texels_per_mm"] / 26.0, 2))}      # wpn_glow_red is in weapons_c.json already
p = os.path.join(ROOT, "data", "materials", "weapons_f.json"); open(p, "w").write("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n"); print("ok")

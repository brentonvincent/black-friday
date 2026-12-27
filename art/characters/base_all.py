"""Black Friday - builds the base person from nothing to the finished game files. Every step can also be run alone.

~/gen3d/.venv/bin/python -B art/characters/base_all.py [first step] [last step]      steps: parts cloth uv draw low ao bake export cook
  parts   gloves, boots, soles, face, eyes, balaclava                         2 min
  cloth   trousers and shirt, draped on the body                              6 min
  uv      unwrap and pack the two sheets                                      1 min
  draw    seams, pockets, stitches, laces ... as relief and masks             2 min
  low     game mesh with exact normals and tangents                           20 s
  ao      occlusion of the fine cloth                                         2 min
  bake    textures art/out/tex/chr_*                                          3 min
  export  data/mesh/chr_base_tac.bfm (3 LODs)           20 s
  cook    data/tex/chr_*                                                      15 s
After a change of a pattern start at cloth or parts, after a change of base_paint.py at draw, after a change of colours at bake.
"""
import os, sys, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); PY = [sys.executable, "-B"]; BL = ["blender", "-b", "--factory-startup", "-P"]; A = "art/characters/"; tmp = os.path.join(ROOT, "build", "scratch", "char_base", "all.log"); os.makedirs(os.path.dirname(tmp), exist_ok=True)
STEPS = {"parts": [PY + [A + "base_parts.py"], PY + [A + "base_head.py"]], "cloth": [PY + [A + "base_cloth.py"]], "uv": [BL + [A + "base_uv.py"]], "draw": [PY + [A + "base_bake.py", "draw"]], "low": [PY + [A + "base_weights.py", "poses"], BL + [A + "base_build.py", "--", "low"]], "ao": [BL + [A + "base_build.py", "--", "ao"]],
         "bake": [PY + [A + "base_bake.py", "bake", "tiles"]], "export": [BL + [A + "base_build.py", "--", "export"]], "cook": [["nice", "build/tools/bfcook", "art/out/tex", "data/tex", "chr_", "--jobs", "6"]]}
if __name__ == "__main__":
    k = list(STEPS); a = [x for x in sys.argv[1:] if x in k] or [k[0]]; run = k[k.index(a[0]):k.index(a[1]) + 1 if len(a) > 1 else None]; os.makedirs(os.path.dirname(tmp), exist_ok=True)
    for s in run:
        t = time.time()
        for cmd in STEPS[s]:
            with open(tmp, "a") as f: f.write(f"\n==== {s}: {' '.join(cmd)}\n"); f.flush(); r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}); f.write(r.stdout)
            bad = r.returncode != 0 or "Traceback" in r.stdout; keep = [l for l in r.stdout.splitlines() if any(w in l for w in ("triangles", "used, uv", "drawn", "written", "ao ", "[bx]", "cooked", "saved", "cage points"))]; print("\n".join("    " + l.strip() for l in keep[-12:]))
            if bad: print(r.stdout[-3000:]); sys.exit(f"{s} failed, see {tmp}")
        print(f"{s}: {time.time() - t:.0f} s", flush=True)

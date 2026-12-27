"""gear_b: writes the rigid things: data/mesh/shield_riot.bfm (hangs on the bone prop_l: origin = the fist, +Y out through the shield, +Z up), data/mesh/chr_base_heavy.bfm (the bulky body, bare).
Run it after every new layout of the sheets (build.py does it with the word `fits`).
    python3 art/characters/gear_b/shield.py"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))


def inside():
    sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "lib")]
    import gear_common as G, gear_b_looks as L, bfexport as bx, bpy
    bx.reset(); L.sheets(); ob = L.P("shield"); G.vertex_colors(ob); G.save_materials([m.name for m in ob.data.materials]); bx.export_mesh([ob], "shield_riot", lods=[(1., 9.), (.42, 22.), (.12, 1e9)]); print("[gear] shield_riot", sum(len(p.vertices) - 2 for p in ob.data.polygons), "triangles")
    if hasattr(L, "base_heavy"): bx.reset(); f = G.Fit("base_heavy"); L.base_heavy(f); f.export(); os.replace(f"{ROOT}/data/mesh/fit_base_heavy.bfm", f"{ROOT}/data/mesh/chr_base_heavy.bfm"); print("[gear] chr_base_heavy written")


if __name__ == "__main__":
    if "--" in sys.argv: inside()
    else:
        r = subprocess.run(["blender", "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--"], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}); print("\n".join(l for l in r.stdout.splitlines() if l.startswith("[gear]") or "error" in l.lower() or "bfexport" in l) if "Traceback" not in r.stdout else r.stdout[-3000:]); sys.exit(1 if "Traceback" in r.stdout else r.returncode)

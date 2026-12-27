"""Draws the sign atlas: python3 art/textures/sign_art.py  -> $BF_TMP/sign_flat.png (4096 sheet at double size, transparent where cut out)
Then:  ~/gen3d/.venv/bin/python art/textures/sign_finish.py  -> art/out/tex/sign_atlas_{a,n,orm}.png"""
import sys
sys.dont_write_bytecode = True
from sign_art_b import S, Page, render, TMP, HERE, OVER, os, json
def main(names=None):
    J = json.load(open(os.path.join(HERE, "sign_atlas.json"))); miss = [n for n in J if not n.startswith("_") and n not in S]; print(len(S), "drawn, missing:", miss)
    for band in range(4):                                                                    # four strips keep the browser's canvas small
        o = []
        for n, r in J.items():
            if n.startswith("_") or n not in S or (names and n not in names) or r[1] >= (band + 1) * 1024 or r[1] + r[3] <= band * 1024: continue
            x, y, w, h = r; p = Page(w, h, name=n); S[n](p, w, h); o.append(p.svg(w, h, x, y - band * 1024))
        render(f'<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="1024">{"".join(o)}</svg>', 4096, 1024, os.path.join(TMP, f"sign_band{band}.png"), 2); print("strip", band, len(o), flush=True)
    for q in sorted(set(OVER)): print("text leaves its canvas:", *q)
if __name__ == "__main__": main(sys.argv[1:] or None)

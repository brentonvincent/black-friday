"""Contact sheet: many finished meshes on one floor (first row at the back, so list tall things first), each seen from its front, for quick checks.
  [RV_CPU=1] blender -b --factory-startup -P art/props/retail_sheet.py -- <out.png> <columns> <mesh[:yaw]> ..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retail_view import *
def sheet(out, cols, names, w=1600, lens=60, samples=48):
    fresh(); cells = []
    for n in names:
        n, _, yaw = n.partition(":"); lo, hi = bounds(n); cells.append((n, float(yaw or 20), lo, hi, float(np.hypot(hi[0] - lo[0], hi[1] - lo[1])), float(hi[2] - lo[2])))
    cw = max(c[4] for c in cells) * 1.06; rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]; y = 0; top = 0; depth = 0
    H = [max(c[5] for c in r) for r in rows]; d = max(c[4] for c in cells) * .9; W = cw * cols
    for j, r in enumerate(rows):
        for i, (n, yaw, lo, hi, dd, hh) in enumerate(r): put(n, (W / 2 - (i + .5) * cw, y, -float(lo[2])), yaw)
        y += max(d, H[min(j + 1, len(H) - 1)] * 1.25)
    studio(max(W / 2.2, max(H))); dist = W / 36 * lens * 1.05; el = math.radians(27); cy = (y - max(d, H[-1] * 1.25)) / 2; c = Vector((0, cy + math.cos(el) * dist, math.sin(el) * dist + H[0] / 2)); camera(c, (0, cy, H[0] * .42), lens)
    h = int(w * min(1.25, max(.3, ((y - d * .4) * math.sin(el) + max(H) * math.cos(el) + d * .3) / W))); render(os.path.abspath(out), w, h, samples)
if __name__ == "__main__": a = sys.argv[sys.argv.index("--") + 1:]; sheet(a[0], int(a[1]), a[2:])

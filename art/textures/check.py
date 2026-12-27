"""Checks everything this folder delivers: files there and cooked, seams, plausible brightness, sheet layouts.  gen3d python: check.py [-v]     exit code 1 when something is wrong"""
import json, sys
from texlib import *
from materials import M, ATLAS
V = "-v" in sys.argv; BFT = os.path.join(TEX, "..", "..", "..", "data", "tex"); C = json.load(open(os.path.join(HERE, "..", "..", "data", "materials", "core.json"))); bad = []; img = lambda n: np.asarray(Image.open(os.path.join(TEX, n + ".png")), np.float32) / 255
def note(ok, text):
    if not ok: bad.append(text)
def seam(*pics):
    """Jump across the border of a repeating picture, divided by the largest jump between two neighboring rows or columns inside it. A visible seam is well above 1."""
    w = 0
    for a in pics:
        for c in range(a.shape[2]):
            for q in (a[..., c], a[..., c].T):
                inner = np.abs(np.diff(q, axis=0)).mean(1).max()
                if inner > 2e-4: w = max(w, float(np.abs(q[0] - q[-1]).mean() / inner))
    return w
def percent(a, *q): return [round(float(v), 3) for v in np.percentile(a, q)]
refs = sorted({v[4:] for m in C.values() for v in m.values() if isinstance(v, str) and v.startswith("tex/")})
for n in refs:
    p, b = os.path.join(TEX, n + ".png"), os.path.join(BFT, n + ".bft"); note(os.path.exists(p), f"{n}: picture missing"); note(os.path.exists(b), f"{n}: not cooked")
    if os.path.exists(p) and os.path.exists(b): note(os.path.getmtime(b) >= os.path.getmtime(p), f"{n}: picture is newer than the cooked file")
print(f"core.json: {len(C)} materials use {len(refs)} pictures")
seams, lows, highs, count = [], [], [], 0
for n, m in C.items():
    if "albedo" not in m: continue
    f = m["albedo"][4:]; a = img(f); al = a[..., 3] if a.shape[2] == 4 else None; l = lum(lin(a[..., :3])); l = l[al > .5] if al is not None and (al > .5).any() else l; lo, hi = percent(l, .5, 99.5); lows.append(lo); highs.append(hi); count += 1
    note(lo >= .003, f"{n}: albedo too black ({lo})"); note(hi <= .90, f"{n}: albedo too white ({hi})"); r = img(m["orm"][4:])[..., 1] if "orm" in m else None; t = f"  {n:20s} brightness {lo:.3f} .. {hi:.3f}" + (f"   roughness {percent(r, 1)[0]:.2f} .. {percent(r, 99)[0]:.2f}" if r is not None else "")
    if M[n][5] and n not in ATLAS and f != "leaves_a":                                           # repeating pictures only
        s = seam(a, *[img(m[k][4:]) for k in ("normal", "orm", "macro") if k in m]); seams.append((s, n)); note(s < 1.1, f"{n}: seam {s:.2f}"); t += f"   seam {s:.2f}"
    if V: print(t)
print(f"albedo of {count} materials: darkest {min(lows)}, brightest {max(highs)};  {len(seams)} repeating pictures, largest border jump {max(seams)[0]:.2f} of the largest inner one ({max(seams)[1]}), a seam would be well above 1")
def sheet(name, rects, size, gap=0):
    o = np.zeros((size, size), np.uint16)
    for k, (x, y, w, h) in rects: x0, y0, x1, y1 = round(x), round(y), round(x + w), round(y + h); note(x0 >= 0 and y0 >= 0 and x1 <= size and y1 <= size, f"{name} {k}: outside the sheet"); note(not o[y0:y1, x0:x1].any(), f"{name} {k}: overlaps another piece"); o[y0:y1, x0:x1] += 1
    print(f"{name}: {len(rects)} rectangles on {size} x {size}, {100 * (o > 0).mean():.0f} % used")
P = json.load(open(os.path.join(HERE, "pkg_atlas.json"))); cells = P["cells"]; sheet("packages", [(f"{c['id']}.{k}", r) for c in cells for k, r in c["rects"].items()], P["size"]); note(len({c["id"] for c in cells}) == 64, "packages: not 64 products"); print(f"  {len(cells)} products, {len({c['kind'] for c in cells})} kinds")
for n in ("sign", "lot"): J = json.load(open(os.path.join(HERE, n + "_atlas.json"))); sheet({"sign": "signs", "lot": "lot signs"}[n], [(k, r) for k, r in J.items() if k[0] != "_"], J["_size"])
for n, w in (("logo_title", 2048), ("logo_store", 2048), ("emblem_player", 0), ("emblem_liq", 0)):
    im = Image.open(os.path.join(TEX, "ui", n + ".png")); a = np.asarray(im.convert("RGBA"))[..., 3]; edge = int(max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max())); note(not w or im.width == w, f"{n}: width {im.width}"); note(n != "logo_title" or edge == 0, f"{n}: ink touches the border"); note(os.path.exists(os.path.join(BFT, "ui", n + ".bft")), f"{n}: not cooked"); print(f"{n}: {im.width} x {im.height}, ink {100 * (a > 8).mean():.0f} %, highest border alpha {edge}")
print("\n".join(["WRONG:"] + ["  " + b for b in bad]) if bad else "all good"); sys.exit(bool(bad))

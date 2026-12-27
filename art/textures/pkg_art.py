"""Draws the package atlas: python3 art/textures/pkg_art.py [rows]  -> $BF_TMP/pkg_row0..7.png (flat artwork, 8192 x 1024 each)
Then:  ~/gen3d/.venv/bin/python art/textures/pkg_finish.py  -> art/out/tex/pkg_atlas_{a,n,orm}.png
Fronts come from pkg_fronts_a/b, everything else (sides, tops, bottoms) is laid out here from each product's info."""
import sys, os, zlib
sys.dont_write_bytecode = True
from design import *
import pkg_fronts_b                                                                   # fills F, imports the first half
from pkg_fronts_a import F
import pkg_layout as PL

def title(p, name, font, x, y, w, h, col, one=False):
    """Product name in one or two lines, fitted into a box."""
    ws = name.split(); lines = [name] if one or len(name) < 9 or len(ws) < 2 else min(([" ".join(ws[:i]), " ".join(ws[i:])] for i in range(1, len(ws))), key=lambda l: max(map(len, l))); hh = h / len(lines)
    wide = max(L.box(L.word(t, font, 100))[2] for t in lines); k = min(w / wide * 100, hh * .98 / .95)
    for i, t in enumerate(lines): c = L.word(t, font, k); b = L.box(c); p.path(L.d(L.move(c, x + (w - b[2]) / 2 - b[0], y + hh * i + hh * .78)), col)
DRUG = {"plaque_friday": (("Helps protect against cavities", "and very small gremlins."), ("If you swallow a lot of it, call", "a poison center."), ("Brush after meals, twice a day.", "Spit. Rinse. Smile at strangers."), ("silica, sorbitol, mint flavor,", "water, sodium lauryl sulfate.")),
        "nope": (("For short-term relief of minor", "aches, pains and opinions."), ("Ask a doctor if pain lasts more", "than 10 days or gets worse."), ("Adults: 2 every 6 hours with", "water. No more than 6 a day."), ("starch, talc, cellulose,", "titanium dioxide.")),
        "sinus_times": (("For a stuffy nose, sinus pressure", "and slow news days."), ("Ask a doctor if symptoms last", "more than 7 days."), ("Adults: 1 every 4 hours with", "water. No more than 6 a day."), ("starch, cellulose, silica,", "magnesium stearate.")),
        "snooze_button": (("For occasional sleeplessness,", "including tonight."), ("You will get drowsy. That is", "the point. Do not drive."), ("Adults: 2 at bedtime with water.", "Then stay in the bed."), ("starch, cellulose, blue no. 1,", "magnesium stearate.")),
        "boo_boo": (("For small cuts, scrapes and", "hurt feelings."), ("For deep wounds see a doctor,", "not a cartoon."), ("Clean the cut, dry the skin,", "press, blow a kiss."), ("woven strip, pad, adhesive.", "Not made with latex."))}
def drug(p, x, y, w, act, id, ink="#111"):
    """Drug facts style box; returns its height."""
    u = w / 100; yy = [11]; o = []; use, warn, how, rest = DRUG[id]
    def t(s, sz, wt=400, it=False): o.append(("t", yy[0] + sz, s, sz, wt, it)); yy[0] += sz * 1.22
    def bar(th): o.append(("b", yy[0] + 1, th)); yy[0] += th + 2
    def part(head, lines, sz=5.6): t(head, 6.6, 900, True); [t(q, sz) for q in lines]
    bar(1.6); part("Active ingredient", (act[0], "Purpose: " + act[1]), 5.8); bar(.8); part("Uses", use); bar(.8); part("Warnings", warn); t("Keep out of reach of children.", 5.6, 700); bar(.8); part("Directions", how); bar(.8); part("Inactive ingredients", rest, 5.2); H = yy[0] + 2
    p.rect(x, y, w, H * u, "#fff", stroke=ink, sw=u * .9); p.text(x + 3 * u, y + 10 * u, "Drug Facts", 11 * u, ink, "noto", 900, "start", it=True)
    for q in o: p.rect(x + 3 * u, y + q[1] * u, 94 * u, q[2] * u, ink) if q[0] == "b" else p.text(x + 3 * u, y + q[1] * u, q[2], q[3] * u, ink, "noto", q[4], "start", it=q[5], mw=94 * u)
    return H * u
def specs(p, x, y, w, rows, ink):
    u = w / 100; h = 9.5
    for i, (a, b) in enumerate(rows): Y = y + i * h * u; p.rect(x, Y, w, h * u, ink, op=.08 if i % 2 else .16); p.text(x + 2 * u, Y + 6.8 * u, a, 5.6 * u, ink, "inter", 600, "start"); p.text(x + 98 * u, Y + 6.8 * u, b, 5.6 * u, ink, "inter", 700, "end")
    return len(rows) * h * u
def recycle(p, x, y, s, col): p.add(f'<g transform="translate({x} {y}) scale({s / 100})" fill="none" stroke="{col}" stroke-width="11"><path d="M22 62L42 26L56 50"/><path d="M58 30L78 66H52"/><path d="M42 78H24L18 66"/></g>')
SPEC = {"earmarks": [("Battery", "6 h + 18 h"), ("Radio", "5.3"), ("Weight", "4.6 g"), ("Water", "IPX4")], "pardon": [("Speaker", "2 x 10 W"), ("Radio", "Wi-Fi 6"), ("Height", "14 cm"), ("Mic off", "Yes")], "thumb_war": [("Battery", "40 h"), ("Radio", "2.4 GHz"), ("Buttons", "17"), ("Cable", "2 m")], "snap_judgment": [("Lens", "60 mm f/12"), ("Flash", "Built in"), ("Film", "SNAP-10"), ("Shots", "10")], "wanderfi": [("Speed", "AX 3000"), ("Ports", "3 x 1 Gbit"), ("Units", "3"), ("Range", "5,000 sq ft")],
        "cord_salad": [("Cables", "12"), ("Length", "1.2 m"), ("Power", "60 W"), ("Fits", "One")], "lapcat": [("Screen", "14 in 1920 x 1200"), ("Memory", "16 GB"), ("Storage", "512 GB"), ("Weight", "1.3 kg"), ("Battery", "15 h")], "overvue_tv": [("Panel", "55 in"), ("Pixels", "3840 x 2160"), ("Power", "118 W"), ("Weight", "14.2 kg")]}
def side(c, i, pic_name=None):
    """Side panel: natural size depth x height, 1000 units high."""
    w, h, d = c["size_m"]; W, H = 1000 * d / h, 1000; col, ink, kind, id = i["col"], i["ink"], i["kind"], c["id"]; p = Page(W, H, name=id + " side"); m = max(W * .07, 9); w2 = W - 2 * m; bg = p.lin([light(col, .08), dark(col, .10)]); p.rect(0, 0, W, H, bg); acc = i["acc"]; s = min(max(W * .075, 14.5), 27)
    if c["kind"] == "bag":                                                                       # the narrow edge of a pillow bag: seam and net weight only
        p.rect(W * .46, 0, W * .08, H, dark(col, .2)); p.rect(W * .5 - 1, 0, 2, H, light(col, .35)); crimp_(p, W, dark(col, .25)); p.text(W * .24, 500, i.get("net", c["name"].upper()), 22, ink, "noto", 700, rot=-90); p.text(W * .82, 500, c["name"], 44, ink, "noto", 900, rot=-90); return p
    y = 26; th = min(W * .42, 150); title(p, c["name"], i["font"], m, y, w2, th, ink); y += th + 14; p.rect(m, y, w2, 4, acc); y += 16; bc = min(W * .80, 230); bh = bc * .56
    y = p.para(m, y + s, w2, i["story"], s, ink, "noto", 600, lh=1.2, k=.545) + s * .2; bottom = H - bh - 26
    if kind == "food":
        nw = min(w2, 260); q = Page(100, 10 ** 6); hh = q.nutrition(0, 0, 100, id) * nw / 100; k = min(1, (bottom - y - 10) / hh); p.nutrition(m, y, nw * k, id); beside = w2 - nw * k - 14; ing = "INGREDIENTS: " + i["ing"]
        if beside > 120: p.para(m + nw * k + 14, y + s, beside, ing, s * .8, ink, wt=500); y += hh * k + s
        else: y += hh * k + s; y = p.para(m, y, w2, ing, s * .72, ink, wt=500) if y + s * 3.4 < bottom else y
    elif kind == "pharm": q = Page(100, 10 ** 6); hh = drug(q, 0, 0, 100, i["act"], id); k = min(w2, (bottom - y - 8) / hh * 100); drug(p, m + (w2 - k) / 2, y, k, i["act"], id); y += hh * k / 100 + 10
    else:
        for t in i["facts"]: p.rect(m, y - s * .52, s * .42, s * .42, acc); y = p.para(m + s * .8, y, w2 - s * .8, t, s * .94, ink, "noto", 700, lh=1.15, k=.55) + s * .32
        if kind == "tech" and y + 60 < bottom: sp = SPEC[id]; f = min(w2, (bottom - y - 10) / (len(sp) * 9.5) * 100); f > 60 and specs(p, m, y, f, sp, ink)
        if kind == "toy" and y + 46 < bottom: ww = min(w2, 420); t = "WARNING: CHOKING HAZARD. Small parts. Not for children under 3 years."; z = s * .6; hh = Page(ww, 1000).para(0, z, ww - 12, t, z, wt=800, lh=1.12) - z * .3 + 6; bottom -= hh + 10; p.rect(m, bottom, ww, hh, "#fff", stroke="#111", sw=2); p.para(m + 6, bottom + z + 3, ww - 12, t, z, "#111", wt=800, lh=1.12)
    room = bottom - y - 14                                                              # what is left shows the product again
    if pic_name and room > W * .42: z = min(room, w2 * 1.05); p.img(pic_name, (W - z) / 2, y + (room - z) / 2 + 4, z, z)
    p.barcode((W - bc) / 2, H - bh - 16, bc, bh, id); return p
def crimp_(p, W, col, top=34): [p.rect(0, y, W, top, col) for y in (0, 1000 - top)]
def cap(c, i, bottom=False):
    """Top or bottom panel in its natural orientation, front edge at the lower side; returned turned a quarter clockwise."""
    w, h, d = c["size_m"]; W, D = 1000 * w / h, 1000 * d / h; col, ink = i["col"], i["ink"]; p = Page(W, D, name=c["id"] + " cap"); p.rect(0, 0, W, D, dark(col, .06) if not bottom else col)
    if c["kind"] in ("bag", "bottle_flat", "jug_flat", "blister"): p.rect(0, D * .46, W, D * .08, dark(col, .3))
    elif not bottom:
        title(p, c["name"], i["font"], W * .05, D * .16, W * .50, D * .68, ink, True); f = min(D * .15, W * .032); p.text(W * .955, D * .46, c["what"].upper(), f, ink, "noto", 800, "end", mw=W * .36); p.text(W * .955, D * .46 + f * 1.4, i.get("net", "Lift here. Not there."), f * .8, ink, "noto", 500, "end", mw=W * .36); p.rect(0, D * .02, W, max(D * .02, 2), dark(col, .35), op=.5); p.path(f"M{W * .40} {D}q{W * .1} {-D * .16} {W * .2} 0", None, stroke=dark(col, .4), sw=2.5, op=.7)
    else:
        b = min(D * .9, W * .3); p.barcode(W * .05, D * .5 - b * .3, b, b * .6, c["id"]); f = min(D * .13, W * .03); r = random.Random(zlib.crc32(c["id"].encode()))
        for k, t in enumerate((f"BEST BEFORE {r.choice(['MAR', 'JUN', 'AUG', 'NOV'])} {r.randrange(10, 28)} NEXT YEAR" if i["kind"] in ("food", "pharm") else f"MODEL VC-{r.randrange(1000, 9999)}", f"LOT {r.randrange(10 ** 5, 10 ** 6)}  LINE {r.randrange(1, 9)}", "Distributed by Value Center Superstore, Aisle Nowhere", "Please recycle. Please also calm down.")): p.text(W * .07 + b + W * .03, D * .30 + k * f * 1.45, t, f, ink, "mono" if k < 2 else "noto", 600, "start", mw=W * .87 - b - min(D * .5, W * .16) - W * .03)
        z = min(D * .5, W * .16); recycle(p, W * .97 - z, D * .5 - z * .5, z, ink)
    q = Page(D, W); q.add(f'<g transform="translate({D} 0) rotate(90)">{p.svg()}</g>'); return q
def alpha(n): b = open(pic(n), "rb").read(26); return "A" if b[1:4] == b"PNG" and b[25] == 6 else ""        # cut-out pictures only
def cell_svg(c):
    f, i = F[c["id"]]; o = []; w, h, d = c["size_m"]; X0, Y0 = c["col"] * 512, c["row"] * 512
    if "label" in c["rects"]: x, y, a, b = c["rects"]["label"]; W = 1000 * math.pi * w / h; p = Page(W, 1000, name=c["id"]); f(p, W, 1000); return p.svg(a, b, x, y - Y0)
    x, y, a, b = c["rects"]["front"]; W = 1000 * w / h; p = Page(W, 1000, name=c["id"]); f(p, W, 1000); pn = next((n for n in p.imgs if "A" in alpha(n)), None); o.append(p.svg(a, b, x, y - Y0))
    for n, q in (("side", side(c, i, pn)), ("top", cap(c, i)), ("bottom", cap(c, i, True))): x, y, a, b = c["rects"][n]; o.append(q.svg(a, b, x, y - Y0))
    return "".join(o)
def main(rows=range(8), scale=2):
    J = json.load(open(os.path.join(HERE, "pkg_atlas.json")))["cells"]
    for r in rows: t = os.path.join(TMP, f"pkg_row{r}.png"); render(f'<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="512">{"".join(cell_svg(c) for c in J if c["row"] == r)}</svg>', 4096, 512, t, scale, False); print("row", r, t, flush=True)
    for o in OVER: print("text leaves its canvas:", *o)
if __name__ == "__main__": main([int(a) for a in sys.argv[1:] if a.isdigit()] or range(8))

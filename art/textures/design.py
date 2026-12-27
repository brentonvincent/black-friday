"""Drawing kit for flat artwork (packages, signs, screens, title). Runs with the system python 3; pages are rendered by headless Chromium, no window, no graphics card.
A Page is an SVG canvas in its own units; svg(w, h) squeezes it into any pixel box, which is how packages are pre-stretched.
Pictures: art/textures/photo/<name>.png|jpg (cut-outs have alpha). Fonts: only the libre families named in letters.FONTS."""
import os, sys, re, math, json, subprocess, base64, random, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import letters as L
HERE = os.path.dirname(os.path.abspath(__file__)); PHOTO = os.path.join(HERE, "photo"); ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
TMP = os.environ.get("BF_TMP") or os.path.join(ROOT, "build", "textures"); os.makedirs(TMP, exist_ok=True)      # half-finished sheets between the drawing and the finishing step
GREEN, CREAM, ORANGE, RED, RUST = "#0E5A4A", "#F3EEE2", "#F2762E", "#D8161B", "#8C2F1B"      # house colors, DESIGN.md
_n = [0]
def uid(): _n[0] += 1; return f"i{_n[0]}"
def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
FAM = {"noto": "Noto Sans", "serif": "Noto Serif", "disp": "Noto Serif Display", "inter": "Adwaita Sans", "cond": "DejaVu Sans Condensed", "lib": "Liberation Sans", "mono": "JetBrainsMono NF", "type": "Liberation Mono", "duo": "iA Writer Duo S", "quat": "iA Writer Quattro S", "dvs": "DejaVu Serif Condensed"}
import cairo, gi
gi.require_version("Pango", "1.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo
_mc = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_ALPHA, None)); _mm = {}
def measure(t, size, fam="noto", wt=700, it=False, ls=0):
    """Width of a text line in the units of its font size."""
    k = (t, fam, wt, it)
    if k not in _mm: l = PangoCairo.create_layout(_mc); fd = Pango.FontDescription(FAM.get(fam, fam)); fd.set_weight(wt); fd.set_style(Pango.Style.ITALIC if it else Pango.Style.NORMAL); fd.set_absolute_size(100 * Pango.SCALE); l.set_font_description(fd); l.set_text(t, -1); _mm[k] = l.get_size()[0] / Pango.SCALE / 100
    return _mm[k] * size * ((1.05 if wt >= 800 else 1.075) if fam == "inter" else 1) + ls * len(t)      # the browser sets Adwaita Sans wider than Pango does
OVER = []                                                                               # text that would leave its canvas, for the checks
def hexrgb(h): h = h.lstrip("#"); h = "".join(c * 2 for c in h) if len(h) == 3 else h; return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mixc(a, b, t): a, b = hexrgb(a), hexrgb(b); return "#%02x%02x%02x" % tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))
def dark(c, t=.3): return mixc(c, "#000000", t)
def light(c, t=.3): return mixc(c, "#ffffff", t)
def pic(name):
    for e in (".png", ".jpg"):
        p = os.path.join(PHOTO, name + e)
        if os.path.exists(p): return p
    if os.environ.get("BF_DRAFT"): return os.path.join(TMP, "draft.png")                    # layout test without the photos
    raise FileNotFoundError(name)
_sz = {}
def pic_size(name):
    p = pic(name)
    if p not in _sz:
        b = open(p, "rb").read(40000)
        if p.endswith(".png"): _sz[p] = (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
        else:
            i = 2
            while True:
                m, n = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
                if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC): _sz[p] = (int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")); break
                i += 2 + n
    return _sz[p]

class Page:
    def __init__(s, w, h, bg=None, name=""): s.w, s.h, s.o, s.df, s.tail, s.imgs, s.name = w, h, [], [], [], [], name; bg and s.rect(0, 0, w, h, bg)
    def add(s, x): s.o.append(x); return s
    # paint servers ---------------------------------------------------------------
    def lin(s, stops, x0=0, y0=0, x1=0, y1=1, units="objectBoundingBox"):
        i = uid(); s.df.append(f'<linearGradient id="{i}" x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" gradientUnits="{units}">' + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in s._st(stops)) + "</linearGradient>"); return f"url(#{i})"
    def rad(s, stops, cx=.5, cy=.5, r=.5, units="objectBoundingBox"):
        i = uid(); s.df.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}" gradientUnits="{units}">' + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in s._st(stops)) + "</radialGradient>"); return f"url(#{i})"
    def _st(s, st): n = len(st); return [(q if len(q) == 3 else (*q, 1)) if isinstance(q, tuple) else (k / max(n - 1, 1), q, 1) for k, q in enumerate(st)]
    def pattern(s, w, h, body, rot=0): i = uid(); s.df.append(f'<pattern id="{i}" width="{w}" height="{h}" patternUnits="userSpaceOnUse" patternTransform="rotate({rot})">{body}</pattern>'); return f"url(#{i})"
    def shadow(s, dx=0, dy=6, b=8, op=.4, col="#000"): i = uid(); s.df.append(f'<filter id="{i}" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="{dx}" dy="{dy}" stdDeviation="{b}" flood-color="{col}" flood-opacity="{op}"/></filter>'); return f"url(#{i})"
    def blur(s, b): i = uid(); s.df.append(f'<filter id="{i}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{b}"/></filter>'); return f"url(#{i})"
    def clip(s, body): i = uid(); s.df.append(f'<clipPath id="{i}">{body}</clipPath>'); return f"url(#{i})"
    # shapes ----------------------------------------------------------------------
    @staticmethod
    def at(fill=None, stroke=None, sw=None, op=None, f=None, clip=None, tr=None, ex=""):
        return (f' fill="{fill or "none"}"' + (f' stroke="{stroke}" stroke-width="{sw or 1}" stroke-linejoin="round" stroke-linecap="round"' if stroke else "") + (f' opacity="{op}"' if op is not None else "") + (f' filter="{f}"' if f else "") + (f' clip-path="{clip}"' if clip else "") + (f' transform="{tr}"' if tr else "") + (" " + ex if ex else ""))
    def rect(s, x, y, w, h, fill=None, rx=0, **k): return s.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}"{s.at(fill, **k)}/>')
    def circ(s, x, y, r, fill=None, **k): return s.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}"{s.at(fill, **k)}/>')
    def oval(s, x, y, a, b, fill=None, **k): return s.add(f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="{a:.2f}" ry="{b:.2f}"{s.at(fill, **k)}/>')
    def path(s, d, fill=None, **k): return s.add(f'<path d="{d}"{s.at(fill, **k)}/>')
    def poly(s, pts, fill=None, **k): return s.path("M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + "Z", fill, **k)
    def line(s, x0, y0, x1, y1, stroke, sw=2, **k): return s.add(f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}"{s.at(None, stroke, sw, **k)}/>')
    def star(s, x, y, r1, r2, n, fill, rot=0, **k): return s.poly([(x + (r1 if i % 2 == 0 else r2) * math.sin(math.radians(rot) + math.pi * i / n), y - (r1 if i % 2 == 0 else r2) * math.cos(math.radians(rot) + math.pi * i / n)) for i in range(2 * n)], fill, **k)
    def rays(s, x, y, r, n, fill, op=1, rot=0): return s.path("".join(f"M{x} {y}L{x + r * math.cos(a):.1f} {y + r * math.sin(a):.1f}L{x + r * math.cos(a + math.pi / n):.1f} {y + r * math.sin(a + math.pi / n):.1f}Z" for a in (math.radians(rot) + 2 * math.pi * i / n for i in range(n))), fill, op=op)
    def dots(s, x, y, w, h, step, r0, r1, fill, op=1, angle=90):
        """Halftone field whose dots grow along the angle."""
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle)); o = []; L_ = abs(w * ca) + abs(h * sa); j = 0; yy = y
        while yy < y + h:
            xx = x + (step / 2 if j % 2 else 0)
            while xx < x + w: t = ((xx - x - w / 2) * ca + (yy - y - h / 2) * sa) / L_ + .5; r = r0 + (r1 - r0) * t; (r > .2) and o.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="{r:.2f}"/>'); xx += step
            yy += step * .5 * 1.732; j += 1
        return s.add(f'<g fill="{fill}" opacity="{op}">' + "".join(o) + "</g>")
    # text ------------------------------------------------------------------------
    def text(s, x, y, t, size, fill="#000", fam="noto", wt=700, an="middle", ls=0, it=False, op=None, rot=None, wd=None, ex="", mw=None):
        """mw = widest allowed; the size shrinks to fit."""
        t = str(t); w = wd or measure(t, size, fam, wt, it, ls)
        if mw and w > mw: size, ls = size * mw / w, ls * mw / w; w = mw
        x0 = x - (w / 2 if an == "middle" else w if an == "end" else 0)
        if not rot and size > .5 and (x0 < -2 or x0 + w > s.w + 2 or y > s.h + size * .1 or y < size * .5): OVER.append((s.name, t[:40], round(x0), round(x0 + w), round(s.w), round(y)))
        return s.add(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{FAM.get(fam, fam)}" font-weight="{wt}" font-size="{size}" fill="{fill}" text-anchor="{an}"' + (f' letter-spacing="{ls}"' if ls else "") + (' font-style="italic"' if it else "") + (f' opacity="{op}"' if op is not None else "") + (f' transform="rotate({rot} {x} {y})"' if rot else "") + (f' textLength="{wd}" lengthAdjust="spacingAndGlyphs"' if wd else "") + f" {ex}>{esc(t)}</text>")
    def para(s, x, y, w, t, size, fill="#000", fam="noto", wt=400, an="start", lh=1.25, it=False, op=None, k=.53):
        """Word wrap by measured width; returns the y after the last line."""
        for block in str(t).split("\n"):
            ln = ""
            for wd in block.split(" ") + [None]:
                if wd is None or measure(ln + " " + wd, size, fam, wt, it) > w: s.text(x if an == "start" else x + w / 2 if an == "middle" else x + w, y, ln, size, fill, fam, wt, an, it=it, op=op); y += size * lh; ln = wd or ""
                else: ln = (ln + " " + wd) if ln else wd
        return y
    def logo(s, c, layers, hi=None, tr=None):
        """Word mark from outlines. layers from back to front: (fill, stroke color, stroke width, dx, dy) ; stroke width grows the letter. hi = (color, opacity, share of height) shine on the upper part."""
        p = L.d(c); g = [f'<g{" transform=" + chr(34) + tr + chr(34) if tr else ""}>']
        for fi, sc, sw, dx, dy in layers:
            n = max(1, int(max(abs(dx), abs(dy)) / 1.6)) if isinstance(dy, (int, float)) else 1
            g += [f'<path d="{p}" fill="{fi or "none"}"' + (f' stroke="{sc}" stroke-width="{sw}" stroke-linejoin="round"' if sc else "") + (f' transform="translate({dx * (i + 1) / n:.2f} {dy * (i + 1) / n:.2f})"' if dx or dy else "") + "/>" for i in reversed(range(n))]
        if hi: x, y, w, h = L.box(c); q = s.clip(f'<path d="{p}"/>'); g.append(f'<g clip-path="{q}"><path d="M{x - 5} {y - 5}H{x + w + 5}V{y + h * hi[2]}Q{x + w / 2} {y + h * (hi[2] + .16)} {x - 5} {y + h * hi[2]}Z" fill="{hi[0]}" opacity="{hi[1]}"/></g>')
        return s.add("".join(g) + "</g>")
    def curve_text(s, d, t, size, fill, fam="noto", wt=800, an="middle", off="50%", ls=0, it=False): i = uid(); s.df.append(f'<path id="{i}" d="{d}"/>'); return s.add(f'<text font-family="{FAM.get(fam, fam)}" font-weight="{wt}" font-size="{size}" fill="{fill}" text-anchor="{an}" letter-spacing="{ls}"' + (' font-style="italic"' if it else "") + f'><textPath href="#{i}" startOffset="{off}">{esc(t)}</textPath></text>')
    # pictures --------------------------------------------------------------------
    def img(s, name, x, y, w, h=None, cover=False, rot=0, flip=False, op=None, f=None, clip=None, blend=None, al="xMidYMid", ex=""):
        """Fits (or covers) a rectangle. h None = natural height."""
        s.imgs.append(name); iw, ih = pic_size(name); h = h or w * ih / iw; cx, cy = x + w / 2, y + h / 2; tr = (f"rotate({rot} {cx} {cy}) " if rot else "") + (f"translate({2 * cx} 0) scale(-1 1)" if flip else "")
        a = f'<image href="file://{pic(name)}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" preserveAspectRatio="{al} {"slice" if cover else "meet"}"' + (f' opacity="{op}"' if op is not None else "") + (f' style="mix-blend-mode:{blend}"' if blend else "") + (f' transform="{tr}"' if tr else "") + f" {ex}/>"
        if f: a = f'<g filter="{f}">{a}</g>'
        return s.add(f'<g clip-path="{clip}">{a}</g>' if clip else a)
    def put(s, p, x, y, w, h, rot=0): s.add(f'<g transform="rotate({rot} {x + w / 2} {y + h / 2})">' + p.svg(w, h, x, y) + "</g>"); return s
    def svg(s, w=None, h=None, x=0, y=0): return f'<svg xmlns="http://www.w3.org/2000/svg" x="{x}" y="{y}" width="{w or s.w}" height="{h or s.h}" viewBox="0 0 {s.w} {s.h}" preserveAspectRatio="none"><defs>{"".join(s.df)}</defs>{"".join(s.o)}{"".join(s.tail)}</svg>'
    # retail furniture --------------------------------------------------------------
    def barcode(s, x, y, w, h, seed, ink="#111", bg="#fff", digits=True):
        """A valid UPC-A pattern for a made-up number (company range 0 42xxx is only noise here)."""
        r = random.Random(zlib.crc32(str(seed).encode())); n = [0] + [r.randrange(10) for _ in range(10)]; n.append((10 - (sum(n[0::2]) * 3 + sum(n[1::2])) % 10) % 10)
        A = ["0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011"]; bits = "101" + "".join(A[k] for k in n[:6]) + "01010" + "".join("".join("10"[int(b)] for b in A[k]) for k in n[6:]) + "101"
        m = w / 113; s.rect(x, y, w, h, bg); X = x + 9 * m; hh = h * (.80 if digits else .92); y0 = y + h * .05; p = ""
        for i, b in enumerate(bits): p += f"M{X + i * m:.2f} {y0:.2f}h{m * 1.02:.2f}v{(hh + (h * .06 if digits and (i < 3 or 45 <= i < 50 or i > 91) else 0)):.2f}h{-m * 1.02:.2f}z" if b == "1" else ""
        s.path(p, ink)
        if digits: q = "".join(map(str, n)); f = min(h * .155, w * .088); yy = y + h * .985; s.text(X + 24 * m, yy, q[1:6], f, ink, "lib", 400, ls=m * .6); s.text(X + 71 * m, yy, q[6:11], f, ink, "lib", 400, ls=m * .6)
        return s
    def nutrition(s, x, y, w, seed, title="Nutrition Facts", rows=None, ink="#111", bg="#fff"):
        """Label in the usual black and white table form; returns its height."""
        r = random.Random(zlib.crc32(str(seed).encode())); u = w / 100; yy = [12.2]; o = []
        def t(a, b, sz, wt=400, ind=0): o.append(("t", 3 + ind, yy[0] + sz, a, b, sz, wt)); yy[0] += sz * 1.28
        def bar(th): o.append(("b", yy[0], th)); yy[0] += th + 1.2
        cal = r.choice([90, 110, 120, 140, 150, 160, 180, 210, 230]); rows = rows or [("Total Fat", f"{r.randrange(1, 14)} g", 0, 700), ("Saturated Fat", f"{r.randrange(0, 5)} g", 5, 400), ("Cholesterol", f"{r.randrange(0, 4) * 5} mg", 0, 700), ("Sodium", f"{r.randrange(4, 58) * 10} mg", 0, 700), ("Total Carbohydrate", f"{r.randrange(9, 40)} g", 0, 700), ("Dietary Fiber", f"{r.randrange(1, 8)} g", 5, 400), ("Total Sugars", f"{r.randrange(1, 19)} g", 5, 400), ("Protein", f"{r.randrange(1, 11)} g", 0, 700)]
        t(f"{r.randrange(4, 14)} servings per container", "", 5.6); t("Serving size", r.choice(["1 cup (39 g)", "28 g", "2/3 cup (55 g)", "1/2 cup (130 g)"]), 6.2, 700); bar(3.2); t("Calories", str(cal), 12, 900); bar(1.8)
        for a, b, ind, wt in rows: t(a, b, 6, wt, ind); bar(.35)
        bar(2.2)
        for a in (("Vitamin D", f"{r.randrange(0, 5)} mcg"), ("Calcium", f"{r.randrange(2, 30) * 10} mg"), ("Iron", f"{r.randrange(0, 9)} mg")): t(a[0], a[1], 5.6); bar(.3)
        H = yy[0] + 2; s.rect(x, y, w, H * u, bg, stroke=ink, sw=u * .9); s.text(x + 3 * u, y + 9.6 * u, title, 10.6 * u, ink, "noto", 900, "start", wd=94 * u)
        for q in o:
            if q[0] == "b": s.rect(x + 3 * u, y + (q[1] + .6) * u, 94 * u, q[2] * u, ink)
            else: s.text(x + q[1] * u, y + q[2] * u, q[3], q[5] * u, ink, "noto", q[6], "start"); q[4] and s.text(x + 97 * u, y + q[2] * u, q[4], q[5] * u, ink, "noto", 700 if q[6] > 500 else 400, "end")
        return H * u

_job = [0]
def render(html, w, h, out, scale=1, transparent=True):
    """Page of w x h CSS pixels -> PNG of w*scale x h*scale."""
    _job[0] += 1; p = os.path.join(TMP, f"page_{os.getpid()}_{_job[0]}.html"); prof = os.path.join(TMP, "chrome")
    open(p, "w").write(f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;background:transparent;overflow:hidden}}svg{{display:block}}text{{white-space:pre}}</style></head><body>{html}</body></html>')
    c = ["chromium", "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-background-networking", "--mute-audio", f"--user-data-dir={prof}", "--hide-scrollbars", "--allow-file-access-from-files", f"--force-device-scale-factor={scale}", f"--window-size={w},{h}", "--virtual-time-budget=15000", f"--screenshot={out}"] + (["--default-background-color=00000000"] if transparent else []) + [f"file://{p}"]
    r = subprocess.run(c, capture_output=True, text=True, timeout=600); os.remove(p)
    if not os.path.exists(out): raise RuntimeError("chromium: " + r.stderr[-800:])
    return out

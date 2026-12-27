"""Letter outlines as SVG paths, so words can be bent, slanted, stacked and stroked like real packaging logos. Runs with the system python 3 (cairo + Pango).
Contours are lists of N x 2 arrays (y down). word() measures and lays out with kerning, the warps move the points, d() writes the path."""
import math, functools
import numpy as np, cairo, gi
gi.require_version("Pango", "1.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo
FONTS = {"black": "Noto Sans Black", "blackit": "Noto Sans Black Italic", "bold": "Noto Sans Bold", "boldit": "Noto Sans Bold Italic", "med": "Noto Sans Medium", "reg": "Noto Sans", "light": "Noto Sans Light", "thin": "Noto Sans Thin",
         "serif": "Noto Serif Black", "serifit": "Noto Serif Black Italic", "serifb": "Noto Serif Bold", "serifbi": "Noto Serif Bold Italic", "serifr": "Noto Serif", "disp": "Noto Serif Display Black", "dispit": "Noto Serif Display Black Italic", "displ": "Noto Serif Display Light", "displi": "Noto Serif Display Light Italic",
         "inter": "Adwaita Sans Black", "interb": "Adwaita Sans Bold", "interm": "Adwaita Sans Medium", "interbi": "Adwaita Sans Black Italic", "cond": "DejaVu Sans Condensed Bold", "condit": "DejaVu Sans Condensed Bold Italic", "dvserif": "DejaVu Serif Condensed Bold", "lib": "Liberation Sans Bold", "libit": "Liberation Sans Bold Italic",
         "mono": "JetBrainsMono NF Bold", "monob": "iA Writer Mono S Bold", "duo": "iA Writer Duo S Bold", "typew": "Liberation Mono Bold"}

@functools.lru_cache(None)
def _raw(text, font, track):
    """Contours per glyph cluster at 1000 units per em, baseline at y = 0."""
    s = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None); c = cairo.Context(s); c.set_tolerance(.4); lay = PangoCairo.create_layout(c); fd = Pango.FontDescription(FONTS.get(font, font)); fd.set_absolute_size(1000 * Pango.SCALE); lay.set_font_description(fd); lay.set_text(text, -1); lay.set_single_paragraph_mode(True)
    if track: al = Pango.AttrList(); a = Pango.attr_letter_spacing_new(int(track * Pango.SCALE)); al.insert(a); lay.set_attributes(al)
    base = lay.get_baseline() / Pango.SCALE; out = []; it = lay.get_iter(); idx = 0
    PangoCairo.layout_path(c, lay); cur = []; pen = None
    for t, p in c.copy_path():
        if t == cairo.PATH_MOVE_TO: cur = [p]; pen = p
        elif t == cairo.PATH_LINE_TO:
            n = max(1, int(math.dist(pen, p) / 40)); cur += [(pen[0] + (p[0] - pen[0]) * k / n, pen[1] + (p[1] - pen[1]) * k / n) for k in range(1, n + 1)]; pen = p
        elif t == cairo.PATH_CURVE_TO:
            q = np.array([pen, p[:2], p[2:4], p[4:]]); u = np.linspace(0, 1, 13)[1:, None]; cur += [tuple(r) for r in (1 - u) ** 3 * q[0] + 3 * (1 - u) ** 2 * u * q[1] + 3 * (1 - u) * u ** 2 * q[2] + u ** 3 * q[3]]; pen = p[4:]
        elif t == cairo.PATH_CLOSE_PATH and len(cur) > 2: out.append(np.array(cur) - (0, base)); cur = []
    return out, lay.get_pixel_size()[0]
def word(text, font="black", size=100, track=0.0):
    """track = extra letter spacing in thousandths of an em."""
    c, _ = _raw(text, font, track); return [p * size / 1000 for p in c]
def box(c): a = np.concatenate(c); lo, hi = a.min(0), a.max(0); return lo[0], lo[1], hi[0] - lo[0], hi[1] - lo[1]
def move(c, dx, dy): return [p + (dx, dy) for p in c]
def scale(c, sx, sy=None, about=(0, 0)): a = np.array(about); return [(p - a) * (sx, sx if sy is None else sy) + a for p in c]
def fit(c, x, y, w, h=None, stretch=False, align=.5, valign=.5):
    """Scales into the rectangle; keeps proportions unless stretch."""
    bx, by, bw, bh = box(c); sx = w / bw; sy = sx if h is None else h / bh
    if not stretch and h is not None: sx = sy = min(sx, sy)
    hh = h if h is not None else bh * sy; return [(p - (bx, by)) * (sx, sy) + (x + (w - bw * sx) * align, y + (hh - bh * sy) * valign) for p in c]
def fn(c, f): return [np.stack(f(p[:, 0], p[:, 1]), 1) for p in c]
def skew(c, k): x, y, w, h = box(c); return fn(c, lambda px, py: (px - (py - y - h) * k, py))
def rotate(c, deg, about=None): x, y, w, h = box(c); cx, cy = about or (x + w / 2, y + h / 2); a = math.radians(deg); return fn(c, lambda px, py: (cx + (px - cx) * math.cos(a) - (py - cy) * math.sin(a), cy + (px - cx) * math.sin(a) + (py - cy) * math.cos(a)))
def arc(c, bend):
    """Bends the baseline into a circle arc; bend = rise at the center as a share of the width (positive = rainbow)."""
    x, y, w, h = box(c)
    if abs(bend) < 1e-4: return c
    s = 1 if bend > 0 else -1; r = (w / 2) ** 2 / (2 * abs(bend) * w) + abs(bend) * w / 2; cx, by = x + w / 2, y + h
    def f(px, py): t = (px - cx) / r; q = r + s * (by - py); return cx + q * np.sin(t), by + s * r - s * q * np.cos(t) - (0)
    return fn(c, f)
def bulge(c, k, bottom=True):
    """Letters grow towards the middle (k > 0) or towards the ends (k < 0)."""
    x, y, w, h = box(c)
    def f(px, py): t = (px - x) / w * 2 - 1; g = 1 + k * (1 - t * t); cy = y + h * (.5 if bottom else 1); return px, cy + (py - cy) * g
    return fn(c, f)
def wave(c, amp, n=1.0, phase=0.0): x, y, w, h = box(c); return fn(c, lambda px, py: (px, py + amp * h * np.sin((px - x) / w * 2 * math.pi * n + phase)))
def rise(c, k): x, y, w, h = box(c); return fn(c, lambda px, py: (px, y + h + (py - y - h) * (1 + k * (px - x) / w)))      # letters grow to the right
def persp(c, k): x, y, w, h = box(c); return fn(c, lambda px, py: (x + w / 2 + (px - x - w / 2) * (1 - k * (1 - (py - y) / h)), py))      # narrower at the top
def jumble(c, text, font, size, seed=0, rot=8, dy=.06, track=0.0, sc=.06):
    """Playful line: every letter turned, shifted and scaled a little."""
    r = np.random.default_rng(seed); out = []; pen = 0
    for ch in text:
        if ch == " ": pen += size * .3; continue
        g = word(ch, font, size); x, y, w, h = box(g); g = move(g, pen - x, 0); g = rotate(g, r.uniform(-rot, rot)); g = scale(g, 1 + r.uniform(-sc, sc), None, (pen + w / 2, 0)); out += move(g, 0, r.uniform(-dy, dy) * size); pen += w + size * (.045 + track / 1000)
    return out
def play(text, font="black", size=100, seed=0, rot=8, dy=.06, track=0.0, sc=.06): return jumble(None, text, font, size, seed, rot, dy, track, sc)
def rough(c, amp, scale_=18.0, seed=0):
    """Shaky hand-cut or printed edge."""
    r = np.random.default_rng(seed); k = r.normal(0, 1, (6, 4)); return fn(c, lambda x, y: (x + amp * sum(np.sin(x * a[0] / scale_ + y * a[1] / scale_ + i) for i, a in enumerate(k)) / 2.4, y + amp * sum(np.cos(x * a[2] / scale_ + y * a[3] / scale_ + i) for i, a in enumerate(k)) / 2.4))
def d(c, nd=2): return "".join("M" + "L".join(f"{x:.{nd}f} {y:.{nd}f}" for x, y in p) + "Z" for p in c)

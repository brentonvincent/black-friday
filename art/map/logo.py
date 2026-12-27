"""Outlines of the Value Center logo for solid sign letters: swinging price tag with a V cut out under the punched hole, wordmark, SUPERSTORE line, plus the department words used on the facade.
Run with ~/gen3d/.venv/bin/python art/map/logo.py [preview.png]. Writes art/map/logo_outline.json: name -> list of contours, x right, y up, unit = cap height of the wordmark, baseline y = 0; outer rings counter-clockwise, holes clockwise.
load() and size() work with plain numpy and are what the mesh scripts use."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "logo_outline.json"); FONT = "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf"
def load(name, _c={}):
    if not _c: _c.update(json.load(open(OUT)))
    return [np.array(p, float) for p in _c[name]]
def size(cs): a = np.concatenate(cs); return a.min(0), a.max(0)

def make():
    import cv2
    from PIL import Image, ImageDraw, ImageFont
    PX = 600                                                # pixels per cap height
    def trace(im, x0, base, soft, eps=.75):
        """Binary picture -> smooth outlines. soft = corner rounding in pixels."""
        a = cv2.GaussianBlur(im.astype(np.float32), (0, 0), soft) if soft else im.astype(np.float32); b = (a > 127.5).astype(np.uint8); cs, hier = cv2.findContours(b, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
        for c, h in zip(cs, hier[0]):
            if cv2.contourArea(c) < 60: continue
            p = c[:, 0].astype(np.float64); n = len(p); k = np.exp(-.5 * (np.arange(-9, 10) / 3.0) ** 2); k /= k.sum(); q = np.stack([np.convolve(np.concatenate([p[-9:, i], p[:, i], p[:9, i]]), k, "valid") for i in (0, 1)], 1); s = cv2.approxPolyDP(q.astype(np.float32)[:, None], eps, True)[:, 0].astype(np.float64)
            s = np.stack([(s[:, 0] - x0) / PX, (base - s[:, 1]) / PX], 1); ar = np.sum(s[:, 0] * np.roll(s[:, 1], -1) - np.roll(s[:, 0], -1) * s[:, 1]) / 2; hole = h[3] >= 0; out.append(s if (ar > 0) != hole else s[::-1])
        return [np.round(c, 5).tolist() for c in out]
    def text(t, weight, track=0.0, soft=9.0, eps=1.8):
        f = ImageFont.truetype(FONT, 100); f.set_variation_by_axes([32, weight]); capx = -f.getbbox("H", anchor="ls")[1]; f = ImageFont.truetype(FONT, int(100 * PX / capx)); f.set_variation_by_axes([32, weight]); W = int(f.getlength(t) + abs(track) * PX * len(t) + PX); im = Image.new("L", (W, int(PX * 2.2)), 0); d = ImageDraw.Draw(im); x = PX * .3; base = int(PX * 1.5)
        for i, ch in enumerate(t):                          # own spacing, with the font's kerning
            d.text((x, base), ch, 255, f, anchor="ls"); x += (f.getlength(t[i:i + 2]) - f.getlength(t[i + 1:i + 2]) if i + 1 < len(t) else 0) + track * PX
        return trace(np.array(im), PX * .3, base, soft, eps)
    def tag():
        """Hang tag 1.0 wide and 1.5 high, turned a little as if it swings on its string. Hole at the top, a V cut out below it."""
        S = 2; s = PX * S; W, H = int(1.9 * s), int(2.5 * s); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); a = math.radians(-9); R = lambda x, y: (x * math.cos(a) - (y - .5) * math.sin(a), .5 + x * math.sin(a) + (y - .5) * math.cos(a)); X = lambda x: W / 2 + x * s; Y = lambda y: 1.95 * s - y * s; P = lambda *q: [(X(u), Y(v)) for u, v in (R(*c) for c in q)]
        d.polygon(P((-.5, -.24), (.5, -.24), (.5, .86), (.21, 1.26), (-.21, 1.26), (-.5, .86)), 255)
        w, t = .345, .205; d.polygon(P((-w, .72), (-w + t, .72), (0, .24), (w - t, .72), (w, .72), (t * .46, -.02), (-t * .46, -.02)), 0)
        r = .088; hx, hy = R(0, 1.03); d.ellipse([X(hx - r), Y(hy + r), X(hx + r), Y(hy - r)], fill=0)
        im = np.array(im.resize((W // S, H // S), Image.LANCZOS)); return trace(im, W / 2 / S, 1.95 * PX, 11)
    def string():
        """The loop of string the tag hangs on, a thin open ring from the hole up to the right."""
        S = 2; s = PX * S; W, H = int(1.6 * s), int(1.4 * s); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); X = lambda x: .3 * s + x * s; Y = lambda y: 1.2 * s - y * s; t = np.linspace(0, 1, 90); b = lambda a, c, e, f: (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * c + 3 * (1 - t) * t * t * e + t ** 3 * f
        for x, y in zip(b(0, .02, .62, .78), b(0, .52, .86, .50)): d.ellipse([X(x) - .03 * s, Y(y) - .03 * s, X(x) + .03 * s, Y(y) + .03 * s], fill=255)
        im = np.array(im.resize((W // S, H // S), Image.LANCZOS)); return trace(im, .3 * PX, 1.2 * PX, 2)
    L = dict(tag=tag(), value=text("Value", 830, -.012, eps=1.1), center=text("Center", 830, -.012, eps=1.1), superstore=text("SUPERSTORE", 700, .30, 5.0, 4.0), pharmacy=text("Pharmacy", 780, -.005), grocery=text("Grocery", 780, -.005), auto=text("Auto Center", 780, -.005), garden=text("Garden & Outdoor", 780, -.005), home=text("Home & Living", 780, -.005), electronics=text("Electronics", 780, -.005), tagline=text("Worth the trip.", 700, 0.0, 6.0))
    json.dump(L, open(OUT, "w"), separators=(",", ":")); return L

def layout(gap=.24):
    """The full logo: name -> contours placed next to each other (cap height 1). Tag left, 'Value Center' in one line, SUPERSTORE under it."""
    tag, va, ce, su = load("tag"), load("value"), load("center"), load("superstore"); mv = lambda cs, dx, dy, k=1.0: [c * k + (dx, dy) for c in cs]; r = {}
    (a0, a1), (b0, b1), (c0, c1), (d0, d1) = size(tag), size(va), size(ce), size(su); x = 0.0; r["tag"] = mv(tag, x - a0[0], 0); x += a1[0] - a0[0] + .30; r["value"] = mv(va, x - b0[0], 0); x += b1[0] - b0[0] + gap + .06; r["center"] = mv(ce, x - c0[0], 0); end = x + c1[0] - c0[0]
    left = a1[0] - a0[0] + .32; k = .235; w = (d1[0] - d0[0]) * k; r["superstore"] = mv(su, (left + end) / 2 - w / 2 - d0[0] * k, -.47, k); return r

if __name__ == "__main__":
    L = make(); print({k: (len(v), sum(len(c) for c in v)) for k, v in L.items()})
    if len(sys.argv) > 1:
        from PIL import Image, ImageDraw
        r = layout(); lo, hi = size(sum(r.values(), [])); k = 1500 / (hi[0] - lo[0]); im = Image.new("RGB", (1600, 900), (6, 48, 38)); d = ImageDraw.Draw(im)
        def draw(cs, col, ox, oy, k):
            for hole in (False, True):
                for c in cs:
                    ar = np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]) / 2
                    if (ar < 0) == hole: d.polygon([(ox + x * k, oy - y * k) for x, y in c], (6, 48, 38) if hole else col)
        for n, cs in r.items(): draw(cs, (242, 118, 46) if n == "tag" else (243, 238, 226), 50 - lo[0] * k, 330, k)
        y = 520
        for i, n in enumerate(("pharmacy", "grocery", "auto", "garden", "home", "electronics", "tagline")): draw(load(n), (243, 238, 226), 50 + (i % 2) * 760, y + (i // 2) * 110, 60)
        im.save(sys.argv[1])

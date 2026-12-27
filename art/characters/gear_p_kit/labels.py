"""Small prints on the players' things (system python 3, cairo): gear_p_kit/src/labels/<name>.png, transparent, upright.   python3 art/characters/gear_p_kit/labels.py"""
import os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "textures")); OUT = os.path.join(HERE, "src", "labels"); os.makedirs(OUT, exist_ok=True)
import cairo, letters as L
from brand import MARK, LOGO
G, C, O = (.055, .353, .290), (.953, .933, .886), (.949, .463, .180)


class Pic:
    def __init__(s, name, w, h, bg=None): s.f = f"{OUT}/{name}.png"; s.im = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); s.c = cairo.Context(s.im); s.w, s.h = w, h; bg and s.rect(0, 0, w, h, bg)
    def rect(s, x, y, w, h, col, r=0): c = s.c; c.new_path(); r = min(r, w / 2, h / 2); [c.arc(px, py, r, a, a + math.pi / 2) for px, py, a in ((x + w - r, y + r, -math.pi / 2), (x + w - r, y + h - r, 0), (x + r, y + h - r, math.pi / 2), (x + r, y + r, math.pi))]; c.close_path(); c.set_source_rgba(*col); c.fill()
    def shape(s, cs, col):
        c = s.c; c.new_path(); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        for q in cs: c.move_to(*q[0]); [c.line_to(*p) for p in q[1:]]; c.close_path()
        c.set_source_rgba(*col); c.fill()
    def text(s, t, font, x, y, w, h, col, align=.5): s.shape(L.fit(L.word(t, font, 200, .02), x, y, w, h, align=align), col)
    def tag(s, x, y, h, col): s.shape(L.fit(MARK["tag"], x, y, h * .78, h), col)
    def logo(s, x, y, w, h, ink=C, tag=O):
        b = L.box(sum((LOGO[k] for k in ("tag", "value", "center", "superstore")), [])); k = min(w / b[2], h / b[3]); X, Y = x + (w - b[2] * k) / 2 - b[0] * k, y + (h - b[3] * k) / 2 - b[1] * k
        for n in ("tag", "value", "center", "superstore"): s.shape(L.move(L.scale(LOGO[n], k), X, Y), tag if n == "tag" else ink)
    def done(s): s.im.write_to_png(s.f); print(os.path.basename(s.f), s.w, s.h)


p = Pic("badge", 780, 270, G); p.rect(14, 14, 752, 242, (*C, 1), 26); p.rect(22, 22, 736, 226, G, 20); p.tag(42, 58, 150, O); p.text("NIGHT", "black", 180, 46, 550, 82, C, 0); p.text("MANAGER", "black", 180, 142, 550, 82, C, 0); p.done()
p = Pic("cap", 700, 400); p.logo(10, 10, 680, 380); p.done()
p = Pic("tag", 390, 500); p.tag(0, 0, 500, O); p.done()
p = Pic("stock", 1200, 260); p.text("STOCK TEAM", "black", 0, 0, 1200, 260, C); p.done()
p = Pic("price", 420, 240, (.96, .95, .90)); p.rect(0, 0, 420, 62, O); p.text("VALUE CENTER", "black", 24, 12, 372, 38, C); p.text("$4.99", "black", 24, 80, 372, 140, (.05, .05, .05)); p.done()
p = Pic("sale", 400, 400); p.c.arc(200, 200, 196, 0, 7); p.c.set_source_rgba(*O); p.c.fill(); p.text("SALE", "black", 40, 118, 320, 130, C); p.text("TODAY ONLY", "black", 74, 268, 252, 34, C); p.done()
p = Pic("service", 900, 220, (.80, .74, .56)); p.text("SERVICE DEPT.", "black", 36, 48, 828, 124, (.07, .07, .09)); p.done()
p = Pic("ch3", 260, 200, (.95, .76, .14)); p.text("CH 3", "black", 24, 40, 212, 120, (.05, .05, .05)); p.done()
p = Pic("open", 600, 200, (.90, .92, .90)); p.rect(0, 0, 600, 200, (.12, .42, .20)); p.text("OUTDOOR DEPT.", "black", 30, 40, 540, 120, C); p.done()

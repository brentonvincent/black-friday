"""Store artwork for my props: draws pieces of the shared sign sheet (art/textures/sign_art_*.py, only read) again at a larger size, with the same headless page renderer.
    python3 art/weapons/b_labels.py <folder> name ...      -> <folder>/<name>.png, longest side 2048 pixels         normally called by b_paint.py when a label is missing"""
import os, sys, json
sys.dont_write_bytecode = True
OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT, exist_ok=True); os.environ["BF_TMP"] = OUT; HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.normpath(os.path.join(HERE, "..", "textures")); sys.path.insert(0, TEX)
import design, math, random


def trails(path, w=900, h=1300):
    """Evening traffic as a long exposure: red lights leaving, white ones coming, all bending into one point."""
    import cairo
    r = random.Random(5); im = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); c = cairo.Context(im); g = cairo.LinearGradient(0, 0, 0, h)
    for t, q in ((0, (.02, .03, .09)), (.42, (.16, .06, .10)), (.50, (.42, .16, .07)), (.56, (.05, .03, .05)), (1, (.02, .02, .03))): g.add_color_stop_rgb(t, *q)
    c.set_source(g); c.paint(); c.set_operator(cairo.OPERATOR_ADD); vx, vy = w * .5, h * .47
    for k in range(260):
        side = r.random() < .52; col = (1.0, r.uniform(.05, .22), .03) if side else (1.0, r.uniform(.62, .85), r.uniform(.30, .60)); x = (r.uniform(.52, 1.35) if side else r.uniform(-.35, .48)) * w; b = r.uniform(-.10, .16) * w; a = r.uniform(.04, .30)
        for lw, al in ((r.uniform(9, 22), a * .16), (r.uniform(2, 5), a * .7), (1.1, a * 1.6)): c.set_source_rgba(*col, min(1, al)); c.set_line_width(lw); c.move_to(vx, vy); c.curve_to(vx + b * .15, vy + h * .06, vx + (x - vx) * .35 + b, h * .70, x, h * 1.03); c.stroke()
    for k in range(70): x, y, q = r.uniform(0, w), r.uniform(.20, .47) * h, r.uniform(1.5, 5); c.set_source_rgba(1, r.uniform(.6, .9), r.uniform(.3, .8), r.uniform(.15, .7)); c.arc(x, y, q, 0, 6.3); c.fill()
    im.write_to_png(path)


if not os.path.exists(os.path.join(TEX, "photo", "light_trails.png")) and not os.path.exists(os.path.join(TEX, "photo", "light_trails.jpg")): trails(os.path.join(OUT, "trails.png")); design.pic = lambda n, old=design.pic: os.path.join(OUT, "trails.png") if n == "light_trails" else old(n)
from sign_art_b import S, Page, render


# Numbers that have to be right when the label is read from a hand's distance: a drink in the nutrition table, and the time the game's smoke really lasts.
TRUE = dict(rush_label={">5 servings per container<": ">1 serving per container<", ">2/3 cup (55 g)<": ">1 can (473 mL)<", ">90<": ">220<"}, smoke_label={"60 SECONDS": "15 SECONDS"})


def can(p, w, h):
    """A calm ground under the small print of the can."""
    p.rect(w * .752, h * .080, w * .238, h * .570, "#05070f", rx=h * .02, op=.66, f=p.blur(h * .016)); p.o.insert(next(i for i, x in enumerate(p.o) if ">Contains" in x), p.o.pop())


J = json.load(open(os.path.join(TEX, "sign_atlas.json")))
for n in sys.argv[2:]:
    w, h = J[n][2:]; k = 2048 / max(w, h); p = Page(w, h, name=n); S[n](p, w, h)
    for a, b in TRUE.get(n, {}).items(): assert any(a in x for x in p.o), a; p.o = [x.replace(a, b) for x in p.o]
    n == "rush_label" and can(p, w, h); render(p.svg(int(w * k), int(h * k)), int(w * k), int(h * k), os.path.join(OUT, n + ".png"), 1); print("[label]", n, int(w * k), int(h * k), flush=True)

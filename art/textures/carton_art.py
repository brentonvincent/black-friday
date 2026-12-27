"""One-color prints for the cardboard_print material: four .5 m panels, each print sits in the middle third so any box face from .36 m up shows it whole.
  python3 art/textures/carton_art.py   -> art/textures/photo/carton_print.png and art/textures/cardboard_print.json;  then run tiles_photo.py cardboard_print"""
import sys
sys.dont_write_bytecode = True
from brand import *
INK_ = "#2a211a"; BLUE = "#1f3f74"; GRN = "#0c5243"; REDP = "#a82a1c"
def up(p, x, y, s, col): p.path(f"M{x} {y + s}V{y + s * .42}H{x - s * .22}L{x + s * .2} {y}L{x + s * .62} {y + s * .42}H{x + s * .4}V{y + s}Z", col)
def glass(p, x, y, s, col): p.path(f"M{x} {y}h{s * .62}l-{s * .09} {s * .42}a{s * .22} {s * .22} 0 0 1 -{s * .44} 0zM{x + s * .31} {y + s * .62}v{s * .30}M{x + s * .1} {y + s * .95}h{s * .42}M{x + s * .34} {y + s * .02}l-{s * .1} {s * .16} {s * .13} {s * .06}-{s * .09} {s * .18}", None, stroke=col, sw=s * .065, ex='stroke-linejoin="round"')
def umbrella(p, x, y, s, col): p.path(f"M{x} {y + s * .46}a{s * .4} {s * .4} 0 0 1 {s * .8} 0q-{s * .1} -{s * .1} -{s * .2} 0q-{s * .1} -{s * .1} -{s * .2} 0q-{s * .1} -{s * .1} -{s * .2} 0q-{s * .1} -{s * .1} -{s * .2} 0z", col); p.path(f"M{x + s * .4} {y + s * .4}v{s * .42}a{s * .08} {s * .08} 0 0 0 {s * .16} 0", None, stroke=col, sw=s * .06); [p.line(x + s * (.1 + i * .3), y - s * .14, x + s * (.04 + i * .3), y + s * .0, col, s * .05) for i in range(3)]
def stackn(p, x, y, s, col): p.path(f"M{x} {y + s * .62}h{s * .8}v{s * .36}h-{s * .8}zM{x + s * .1} {y + s * .24}h{s * .6}v{s * .30}h-{s * .6}z", None, stroke=col, sw=s * .06); p.text(x + s * .4, y + s * .90, "6", s * .30, col, "inter", 900); p.path(f"M{x + s * .4} {y - s * .12}v{s * .2}l-{s * .1} -{s * .1}m{s * .1} {s * .1}l{s * .1} -{s * .1}", None, stroke=col, sw=s * .06)
def panel_a(p, c): tag_mark(p, c - 120, c - 330, 250, GRN); store_logo(p, c - 370, c - 50, 740, 118, GRN, GRN, ("value", "center")); store_logo(p, c - 160, c + 96, 320, 34, GRN, GRN, ("superstore",)); p.path(L.d(L.fit(MARK["tagline"], c - 190, c + 178, 380, 62)), GRN, ex='fill-rule="evenodd"'); p.text(c, c + 306, "Store 0417. If found, return. We will not.", 30, GRN, "inter", 700)
def panel_b(p, c):
    up(p, c - 300, c - 300, 330, REDP); up(p, c + 160, c - 300, 330, REDP); p.path(L.d(L.fit(L.word("THIS SIDE UP", "inter", 200), c - 360, c + 62, 720, 92, True)), REDP); p.rect(c - 360, c + 176, 720, 10, REDP); p.text(c, c + 232, "The other sides are also sides.", 38, REDP, "inter", 700)
    glass(p, c - 200, c + 268, 92, REDP); umbrella(p, c - 50, c + 280, 92, REDP); stackn(p, c + 120, c + 276, 92, REDP)
def panel_c(p, c):
    p.rect(c - 360, c - 318, 720, 400, None, 16, stroke=INK_, sw=16); p.path(f"M{c - 130} {c + 128}h260M{c - 70} {c + 88}v36M{c + 70} {c + 88}v36", None, stroke=INK_, sw=16); p.path(L.d(L.fit(L.word("OverVue", "interb", 200, -6), c - 290, c - 250, 580, 130)), INK_); p.text(c, c - 26, '55 in  4K TV', 76, INK_, "inter", 900); p.text(c, c + 44, "Model OV-55. Sound: technically.", 34, INK_, "inter", 700)
    p.path(L.d(L.fit(L.word("TWO PERSON LIFT", "inter", 200), c - 360, c + 172, 720, 74, True)), INK_); p.text(c, c + 306, "One person regret.", 42, INK_, "inter", 700)
def panel_d(p, c):
    p.path(L.d(L.fit(L.word("KNOT SORRY", "black", 200), c - 360, c - 320, 720, 150, True)), BLUE); p.text(c, c - 112, "PRETZEL TWISTS", 58, BLUE, "inter", 900, ls=6); p.rect(c - 360, c - 84, 720, 9, BLUE)
    for i, (a, b) in enumerate((("CASE", "24 x 16 oz (454 g)"), ("GROSS", "12.0 kg (26.5 lb)"), ("LOT", "0417 B 55"), ("STACK", "Max 6 high. We counted."))): p.text(c - 356, c - 28 + i * 50, a, 34, BLUE, "inter", 900, "start"); p.text(c - 196, c - 28 + i * 50, b, 34, BLUE, "inter", 600, "start")
    p.barcode(c - 356, c + 182, 380, 130, "knotcase", col=BLUE, bg=None) if "bg" in p.barcode.__code__.co_varnames and "col" in p.barcode.__code__.co_varnames else p.barcode(c - 356, c + 182, 380, 130, "knotcase"); glass(p, c + 90, c + 186, 120, BLUE); umbrella(p, c + 230, c + 206, 120, BLUE)
PANELS = [("value_center", panel_a, 0, 0), ("side_up", panel_b, 1, 0), ("overvue_tv", panel_c, 0, 1), ("knot_sorry", panel_d, 1, 1)]
if __name__ == "__main__":
    o = []
    for n, f, i, j in PANELS: p = Page(1024, 1024, name=n); f(p, 512); o.append(p.svg(1024, 1024, i * 1024, j * 1024))
    render(f'<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="2048">{"".join(o)}</svg>', 2048, 2048, os.path.join(HERE, "photo", "carton_print.png"), 1)
    json.dump(dict(_about="material cardboard_print: 1 UV = 1 m. Four prints, name -> [u, v] of the middle of the print (v up). Each print is about .37 x .33 m; center a box face on it: uv = middle + (meters from the middle of the face). Helper: atlas_uv.carton()", **{n: [i * .5 + .25, 1 - (j * .5 + .25)] for n, f, i, j in PANELS}), open(os.path.join(HERE, "cardboard_print.json"), "w"), indent=1)
    for q in sorted(set(OVER)): print("text leaves its canvas:", *q)

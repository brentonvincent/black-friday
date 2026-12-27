"""Pictures on the store's screens.   python3 art/textures/screens.py [names]   draws them ($BF_TMP/scr_*.png), then
~/gen3d/.venv/bin/python art/textures/screens_finish.py     writes art/out/tex/screen_*_e.png and the shared smudged glass screen_glass_orm.png
Every picture fills UV 0..1 of its screen quad. Drawn for these shapes (width : height): register 1.44, atm 1.30, laptop 1.50, kiosk 1.55, televisions 1.78."""
import sys, os
sys.dont_write_bytecode = True
from brand import *
SIZE = {"register": (1476, 1024), "atm": (1332, 1024), "laptop": (1540, 1024), "kiosk": (1584, 1024), "tv_a": (1920, 1080), "tv_b": (1920, 1080), "tv_c": (1920, 1080), "tv_d": (1920, 1080)}
D = {}
def scr(n): return lambda f: D.setdefault(n, f)
UI = "inter"
@scr("register")
def _(p, w, h):
    items = [("OverVue 55", 1, 298.00, "PRICE DROP  was 449.00"), ("Cord Salad", 2, 12.84, ""), ("Load Bearing", 1, 9.97, "96 loads"), ("Knot Sorry", 3, 2.88, ""), ("Snooze Button", 1, 6.88, "ID CHECKED"), ("Good Boy, Probably", 1, 21.97, "30 lb"), ("Has Beens", 6, .98, "")]
    p.rect(0, 0, w, h, p.lin(["#0f1a1c", "#0a1113"])); p.rect(0, 0, w, 84, "#0b4a3d"); wordmark(p, 28, 57, 32); p.text(560, 55, "LANE 3", 30, "#ffffff", UI, 800, "start"); p.text(712, 55, "Cashier: Trainee", 26, "#b9d9cf", UI, 500, "start"); p.text(w - 28, 55, "5:04 AM", 30, "#ffffff", UI, 700, "end")
    p.rect(20, 104, 830, 654, "#f4f2ea", 10); p.rect(20, 104, 830, 46, "#dcd8ca", 10); p.rect(20, 134, 830, 16, "#dcd8ca"); [p.text(x, 137, t, 23, "#4c5650", UI, 700, a) for x, t, a in ((44, "ITEM", "start"), (600, "QTY", "middle"), (826, "PRICE", "end"))]; y = 196; tot = 0
    for i, (n, q, c, note) in enumerate(items):
        if i == len(items) - 1: p.rect(26, y - 41, 818, 72, "#ffe2c9", 6); p.rect(26, y - 41, 8, 72, ORANGE, 3)
        p.text(44, y, n, 33, "#14201c", UI, 600, "start"); note and p.text(44 + measure(n, 33, UI, 600) + 20, y, note, 21, "#c04a12" if "DROP" in note or "ID" in note else "#6d766f", UI, 600, "start"); p.text(600, y, q, 32, "#14201c", UI, 600); p.text(826, y, f"{q * c:.2f}", 33, "#14201c", UI, 600, "end"); p.line(44, y + 31, 826, y + 31, "#d9d5c6", 2); y += 82; tot += q * c
    tax = round(tot * .07, 2); p.rect(20, 776, 830, 228, "#132326", 10); [(p.text(48, 826 + i * 44, a, 29, "#a9c2ba", UI, 500, "start"), p.text(822, 826 + i * 44, f"{b:.2f}", 29, "#e4efe9", UI, 600, "end")) for i, (a, b) in enumerate((("Subtotal", tot), ("Tax 7%", tax)))]; p.line(48, 892, 822, 892, "#2f4a4b", 2); p.text(48, 966, "TOTAL", 54, "#ffffff", UI, 800, "start"); p.text(822, 970, f"${tot + tax:,.2f}", 70, "#ffb27d", UI, 800, "end")
    x0, bw, bh = 874, 184, 118; keys = [("Price\ncheck", "#1f5d72"), ("Coupon", "#1f5d72"), ("Weigh", "#1f5d72"), ("Void\nitem", "#7c2320"), ("Rain\ncheck", "#1f5d72"), ("Call\nmanager", "#8a5a12")]
    for i, (t, c) in enumerate(keys):
        x, y = x0 + i % 3 * (bw + 13), 104 + i // 3 * (bh + 13); p.rect(x, y, bw, bh, p.lin([light(c, .10), c]), 9); q = t.split("\n"); [p.text(x + bw / 2, y + bh / 2 + 10 + (j - (len(q) - 1) / 2) * 34, s, 29, "#ffffff", UI, 700) for j, s in enumerate(q)]
    for i, t in enumerate(("7", "8", "9", "4", "5", "6", "1", "2", "3", "00", "0", "CLR")): x, y = x0 + i % 3 * (bw + 13), 380 + i // 3 * 96; p.rect(x, y, bw, 84, "#27393c", 9); p.text(x + bw / 2, y + 58, t, 44 if t != "CLR" else 32, "#eef4f1", UI, 700)
    p.rect(x0, 776, 282, 146, p.lin(["#2f9e5c", "#237a46"]), 10); p.text(x0 + 141, 866, "CARD", 52, "#fff", UI, 800); p.rect(x0 + 296, 776, 282, 146, p.lin(["#e8903c", "#c8691b"]), 10); p.text(x0 + 437, 866, "CASH", 52, "#fff", UI, 800); p.circ(x0 + 14, 968, 9, "#54d98c"); p.text(x0 + 36, 978, "Scanner ready. Smile optional.", 28, "#9fb8b0", UI, 500, "start")
@scr("atm")
def _(p, w, h):
    p.rect(0, 0, w, h, p.lin(["#0b5a63", "#07323d"])); p.circ(w * .5, h * 1.42, 860, "#0a4652", op=.8); p.circ(w * .5, h * 1.46, 760, "#0c5560", op=.6); wordmark(p, w / 2, 104, 46, an="middle"); p.text(w / 2, 154, "CASH MACHINE", 27, "#a5d8d6", UI, 700, ls=9); p.text(w / 2, 318, "Welcome.", 118, "#ffffff", UI, 800); p.text(w / 2, 384, "Insert or tap your card to begin", 42, "#d4efed", UI, 600)
    x, y = w / 2 - 175, 440; p.rect(x, y, 350, 214, p.lin(["#ff9a55", "#e8641c"], 0, 0, 1, 1), 20); p.rect(x, y + 34, 350, 42, "#5a230a", op=.75); p.rect(x + 28, y + 108, 58, 44, "#ffe0b0", 8); p.line(x + 28, y + 130, x + 86, y + 130, "#b98a4a", 3); p.line(x + 57, y + 108, x + 57, y + 152, "#b98a4a", 3); p.text(x + 28, y + 192, "YOUR MONEY HERE", 26, "#fff4e6", "mono", 600, "start"); [p.path(f"M{x + 262 + i * 20} {y + 106}q17 23 0 46", None, stroke="#fff4e6", sw=6, op=.95) for i in range(3)]; p.poly([(w / 2 - 26, 676), (w / 2 + 26, 676), (w / 2, 706)], "#a5d8d6")
    for i, (t, a) in enumerate((("Withdraw cash", 0), ("Quick $40", 1), ("Balance", 0), ("Español", 1), ("Deposit", 0), ("Help", 1))):
        yy = 470 + i // 2 * 118; xx = -20 if not a else w - 318; p.rect(xx, yy, 338, 86, "#ffffff", 16, op=.13); p.rect(xx if not a else xx + 324, yy, 14, 86, ORANGE) if a else p.rect(0, yy, 14, 86, ORANGE); p.text(38 if not a else w - 38, yy + 56, t, 35, "#ffffff", UI, 700, "end" if a else "start", mw=270)
    p.rect(0, 852, w, 172, "#052830", op=.92); p.text(w / 2, 916, "A fee of $4.95 applies. This machine is not sorry.", 36, "#ffd2b0", UI, 700); p.text(w / 2, 970, "Cover the keypad. Trust no one in line behind you.", 29, "#a5d8d6", UI, 500)
@scr("laptop")
def _(p, w, h):
    p.rect(0, 0, w, h, p.lin(["#07231f", "#0d4b40", "#0a2f33"], 0, 0, 1, 1)); b = p.blur(26); b2 = p.blur(7)
    for i, (c, o, y) in enumerate((("#0f7a62", .75, 640), ("#16a37c", .55, 700), ("#f2762e", .72, 790), ("#ffb066", .60, 850), ("#c33d1d", .65, 915), ("#3a1030", .8, 985))): p.path(f"M-60 {y}C{w * .22} {y - 330 + i * 26} {w * .42} {y + 150 - i * 12} {w * .66} {y - 60}S{w * .92} {y - 420 + i * 40} {w + 60} {y - 250 + i * 34}L{w + 60} {h + 60}L-60 {h + 60}Z", c, op=o, f=b if i < 2 else b2)
    p.text(w / 2, 296, "5:02", 214, "#ffffff", UI, 600, ls=-4); p.text(w / 2, 372, "Friday, November 27", 47, "#e4f3ee", UI, 600); p.rect(54, h - 306, 500, 252, "#071411", 18, op=.78); p.text(84, h - 246, "LapCat 14", 43, "#ffffff", UI, 800, "start"); p.text(84, h - 205, "14 in screen, 16 GB, 512 GB", 26, "#bcd5cc", UI, 500, "start"); p.rect(84, h - 180, 168, 40, ORANGE, 6); p.text(168, h - 151, "PRICE DROP", 24, "#1d0d02", UI, 800); p.text(84, h - 82, "$249", 62, "#ffffff", UI, 800, "start"); p.text(84 + measure("$249", 62, UI, 800) + 20, h - 84, "was $349", 27, "#9fb8b0", UI, 500, "start"); p.text(w - 54, h - 64, "Demo unit. Please stop changing the wallpaper.", 25, "#ffffff", UI, 500, "end", op=.85)
    p.rect(w - 176, 46, 60, 28, None, 7, stroke="#ffffff", sw=4); p.rect(w - 169, 53, 14, 14, "#ffb066", 3); p.rect(w - 113, 54, 6, 12, "#ffffff", 2); [p.path(f"M{w - 262 - r} {68 - r * .62}q{r} {-r * .72} {2 * r} 0", None, stroke="#ffffff", sw=5) for r in (10, 21, 32)]; p.circ(w - 262, 70, 5, "#ffffff")
@scr("kiosk")
def _(p, w, h):
    p.rect(0, 0, w, h, "#f3eee2"); p.rect(0, 0, w, 128, GREEN); wordmark(p, 46, 84, 45); p.text(w - 46, 80, "SELF CHECKOUT 2", 38, CREAM, UI, 800, "end"); p.text(66, 246, "Scan your first item", 82, "#10241f", UI, 800, "start", mw=880); p.text(66, 306, "or touch START and reconsider.", 40, "#47584f", UI, 500, "start")
    p.rect(66, 356, 560, 420, "#ffffff", 26, stroke="#d8d1bf", sw=4); [p.path(f"M{346 + a * 232} {556 + b * 82}v{b * 48}h{-a * 60}", None, stroke=GREEN, sw=13) for a in (-1, 1) for b in (-1, 1)]; p.barcode(186, 452, 320, 210, "kiosk hint", bg="#ffffff", digits=False); p.rect(96, 560, 500, 9, RED, 4); p.rect(96, 540, 500, 48, p.lin([(0, RED, 0), (.5, RED, .35), (1, RED, 0)])); p.text(346, 742, "Hold the barcode under the red light", 26, "#47584f", UI, 600)
    f = p.shadow(0, 8, 10, .28); p.rect(674, 356, 844, 232, p.lin(["#ff8b45", "#e8641c"]), 30, f=f); p.text(1096, 510, "START", 128, "#fffaf2", UI, 900, ls=4)
    for i, (t, s) in enumerate((("Look up an item", "Apples, bolts, regrets"), ("My own bags", "We are proud of you"), ("Call for help", "Help is on break"))): x = 674 + i * 287; p.rect(x, 614, 270, 162, GREEN, 20); p.text(x + 135, 690, t, 32, CREAM, UI, 800, mw=238); p.text(x + 135, 734, s, 22, "#bfe0d5", UI, 500, mw=238)
    p.rect(0, 822, w, 104, "#ffe1c6"); p.rect(0, 822, 16, 104, ORANGE); p.path("M74 902L112 838L150 902Z", ORANGE, stroke=ORANGE, sw=8); p.text(112, 898, "!", 46, "#3b1703", UI, 900); p.text(184, 888, "Unexpected item in the bagging area. It is staring at us.", 40, "#4a1c04", UI, 700, "start", mw=w - 230); p.rect(0, 926, w, 98, "#0a3d32"); p.text(46, 988, "Cards only. No cash. No excuses.", 33, CREAM, UI, 600, "start"); [(p.rect(w - 420 + i * 194, 944, 180, 62, "#ffffff" if i == 0 else None, 31, stroke="#ffffff", sw=3), p.text(w - 330 + i * 194, 986, t, 30, "#0a3d32" if i == 0 else CREAM, UI, 700)) for i, t in enumerate(("English", "Español"))]
def tv(p, w, h, n, photo, model, size, line, price, was, side):
    """Demo picture with the small sales card a store loads on the set."""
    p.img(photo, 0, 0, w, h, cover=True); x = 70 if side < 0 else w - 640; p.rect(x, h - 298, 570, 226, "#06090b", 20, op=.80); p.text(x + 34, h - 226, "OverVue", 54, "#ffffff", UI, 800, "start"); p.text(x + 34 + measure("OverVue", 54, UI, 800) + 16, h - 226, size, 54, ORANGE, UI, 800, "start"); p.text(x + 34, h - 180, line, 28, "#c9d4d6", UI, 500, "start", mw=500); p.rect(x + 34, h - 150, 184, 44, ORANGE, 7); p.text(x + 126, h - 118, "PRICE DROP", 27, "#1d0d02", UI, 800); p.text(x + 240, h - 106, price, 62, "#ffffff", UI, 800, "start"); p.text(x + 240 + measure(price, 62, UI, 800) + 18, h - 108, was, 28, "#9aa8aa", UI, 500, "start"); p.text(w - 60 if side < 0 else 60, 84, model, 30, "#ffffff", UI, 700, "end" if side < 0 else "start", op=.75)
TV = {"tv_a": ("DEMO MODE", "65", "So sharp you can smell the snow", "$398", "was $599", -1), "tv_b": ("DEMO MODE", "55", "Night mode for night people", "$298", "was $449", 1), "tv_c": ("DEMO MODE", "65", "Now with extra orange", "$398", "was $599", -1), "tv_d": ("DEMO MODE", "55", "Nobody knows what this is", "$298", "was $449", 1)}
for n_, a_ in TV.items(): D[n_] = lambda p, w, h, n=n_, a=a_: tv(p, w, h, n, n, *a)
if __name__ == "__main__":
    for n in sys.argv[1:] or D:
        try: w, h = SIZE[n]; p = Page(w, h, name=n); D[n](p, w, h); render(p.svg(w, h), w, h, os.path.join(TMP, f"scr_{n}.png"), 1); print("[screen]", n)
        except FileNotFoundError as e: print("[screen]", n, "waits for the photo", e)
    for q in sorted(set(OVER)): print("text leaves its canvas:", *q)

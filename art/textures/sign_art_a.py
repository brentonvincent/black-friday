"""Signs, first half: store identity, departments, aisles, banners, posters, flyers, machines, checkout. S[name](p, w, h) draws one atlas piece; units = atlas pixels."""
from brand import *
S = {}
def sg(names):
    def deco(f):
        for n in names.split(): S[n] = f
        return f
    return deco
def fitword(p, t, x, y, w, h, col, font="black", layers=None, stretch=False, **k): c = L.fit(L.word(t, font, 200), x, y, w, h, stretch, k.get("align", .5), k.get("valign", .5)); p.logo(c, layers or [(col, None, 0, 0, 0)], k.get("hi")); return L.box(c)

# ---------------------------------------------------------------- pictograms in a 100 x 100 box
def icon(p, n, x, y, s, col, bg):
    k = s / 100; o = f'<g transform="translate({x} {y}) scale({k})" fill="{col}" stroke-linejoin="round" stroke-linecap="round">'; ln = lambda d, w=7: f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}"/>'; cut = lambda d, w=5: f'<path d="{d}" fill="none" stroke="{bg}" stroke-width="{w}"/>'
    if n == "electronics": o += '<rect x="4" y="16" width="92" height="58" rx="6"/><path d="M36 86H64L60 74H40Z"/><rect x="28" y="84" width="44" height="6" rx="3"/>' + f'<rect x="12" y="24" width="76" height="42" fill="{bg}"/><path d="M42 33L62 45L42 57Z"/>'
    elif n == "home": o += '<path d="M34 8H66L80 44H20Z"/><rect x="46" y="44" width="8" height="42"/><rect x="28" y="84" width="44" height="8" rx="4"/>' + ln("M66 46V58", 3) + '<circle cx="66" cy="60" r="3.500"/>'
    elif n == "garden": o += '<path d="M50 92C48 70 40 58 14 52C14 78 28 90 50 92Z"/><path d="M50 74C50 40 62 22 90 12C96 46 82 72 50 74Z"/>' + ln("M50 96V62", 6) + cut("M52 72Q62 50 80 28", 3.4) + cut("M48 86Q38 74 24 62", 3)
    elif n == "toys": o += '<circle cx="26" cy="22" r="13"/><circle cx="74" cy="22" r="13"/><circle cx="50" cy="38" r="29"/><ellipse cx="50" cy="82" rx="27" ry="16"/>' + f'<circle cx="39" cy="33" r="4" fill="{bg}"/><circle cx="61" cy="33" r="4" fill="{bg}"/><ellipse cx="50" cy="48" rx="12" ry="9" fill="{bg}"/><ellipse cx="50" cy="45" rx="5" ry="3.600"/>'
    elif n == "auto": o += '<circle cx="50" cy="50" r="46"/>' + f'<circle cx="50" cy="50" r="30" fill="{bg}"/><circle cx="50" cy="50" r="10"/>' + "".join(ln(f"M{50 + 10 * math.cos(a):.1f} {50 + 10 * math.sin(a):.1f}L{50 + 29 * math.cos(a):.1f} {50 + 29 * math.sin(a):.1f}", 9) for a in (math.radians(-90 + 72 * i) for i in range(5)))
    elif n == "apparel": o += '<path d="M34 12L6 28L16 48L26 43V90H74V43L84 48L94 28L66 12Q50 28 34 12Z"/>'
    elif n == "grocery": o += '<path d="M50 30C34 18 10 26 12 54C14 80 32 96 50 88C68 96 86 80 88 54C90 26 66 18 50 30Z"/>' + ln("M50 28Q50 14 60 6", 6) + '<path d="M54 18Q66 4 82 10Q74 24 54 18Z"/>' + cut("M28 46Q24 58 32 72", 5)
    elif n == "pharmacy": o += f'<path d="M14 44H86Q86 74 62 82V88H38V82Q14 74 14 44Z"/><rect x="8" y="36" width="84" height="9" rx="4.500"/>' + ln("M56 34L74 8", 10) + cut("M38 60H62M50 50V70", 7)
    elif n == "checkout": o += '<rect x="8" y="58" width="84" height="32" rx="5"/><path d="M20 58L28 26H72L80 58Z"/><rect x="40" y="6" width="38" height="16" rx="3"/><rect x="56" y="20" width="6" height="8"/>' + f'<rect x="34" y="32" width="32" height="9" fill="{bg}"/><rect x="30" y="47" width="40" height="5" fill="{bg}"/><rect x="22" y="70" width="56" height="7" rx="3.500" fill="{bg}"/>'
    p.add(o + "</g>")
DEPT = {"electronics": "Electronics", "home": "Home & Living", "garden": "Garden & Outdoor", "toys": "Toys", "auto": "Auto Center", "apparel": "Apparel", "grocery": "Grocery", "pharmacy": "Pharmacy", "checkout": "Checkout"}

@sg("logo_sign")
def _(p, w, h): store_logo(p, 24, 6, w - 48, h - 14)
@sg("logo_stack")
def _(p, w, h): store_stack(p, 18, 12, w - 36, h - 24)
def band(p, w, h, t, ic=None):
    p.rect(0, 0, w, h, GREEN); p.rect(0, h - 9, w, 9, ORANGE); c = L.scale(L.word(t, "interb", 200, 34), .30); b = L.box(c); iw = 74 if ic else 0; x = (w - b[2] - iw) / 2; ic and icon(p, ic, x - 6, 18, 66, ORANGE, GREEN); q = L.move(c, x + iw + (12 if ic else 0) - b[0], 72); p.path(L.d(q), CREAM, stroke=CREAM, sw=2.4)
for k_, t_ in DEPT.items(): S["band_" + k_] = lambda p, w, h, t=t_, k=k_: band(p, w, h, t, k)
S["band_service"] = lambda p, w, h: band(p, w, h, "Customer Service"); S["band_hunting"] = lambda p, w, h: band(p, w, h, "Hunting & Fishing"); S["band_tagline"] = lambda p, w, h: band(p, w, h, "Worth the trip.")

SUB = {"electronics": "TVs, cables, more cables", "home": "Sofas, beds, second thoughts", "garden": "Plants, soil, camping", "toys": "Batteries sold separately", "auto": "Tires, oil, honest work", "apparel": "Fits most, forgives all", "grocery": "Fresh, frozen, forgotten", "pharmacy": "Take a number, take two", "checkout": "Lanes 1 to 8"}
def dept(p, w, h, k):
    p.rect(0, 0, w, h, GREEN); p.rect(0, h - 58, w, 58, ORANGE); icon(p, k, 30, 44, 148, CREAM, GREEN); t = DEPT[k].split(" & "); two = len(t) > 1 or k == "auto"; ln_ = (t[0] + " &", t[1]) if len(t) > 1 else ("Auto", "Center") if two else (t[0],); X = 206; W = w - X - 26
    if two: [rounded(p, s, X, 112 + i * 82, 54, CREAM, w=W, track=30) for i, s in enumerate(ln_)]
    else: rounded(p, ln_[0], X, 0, 70, CREAM, w=W, track=30, cy=118)
    p.text(w / 2, h - 19, SUB[k], 33, "#2b1302", "inter", 700, mw=w - 40)
for k_ in DEPT: S["sign_dept_" + k_] = lambda p, w, h, k=k_: dept(p, w, h, k)
AISLE = [("Cereal", "Oatmeal", "Pancake Mix"), ("Chips", "Candy", "Cookies"), ("Soup", "Beans", "Canned Corn"), ("Soda", "Juice", "Water"), ("Dish Soap", "Detergent", "Bleach"), ("Paper Towels", "Trash Bags", "Light Bulbs"), ("Cold & Flu", "Bandages", "Toothpaste"), ("Dog Food", "Cat Food", "Cat Litter"), ("Blocks", "Board Games", "Slime"), ("TVs", "Headphones", "Cables"), ("Pans", "Blenders", "Bedding"), ("Motor Oil", "Car Wax", "Plant Food")]
def aisle(p, w, h, i):
    p.rect(0, 0, w, h, GREEN); p.rect(0, 0, 150, h, ORANGE); p.text(75, 48, "AISLE", 32, "#2b1302", "inter", 800, ls=3); c = L.fit(L.word(str(i + 1), "inter", 200), 20, 66, 110, 142); p.path(L.d(c), CREAM, stroke=CREAM, sw=4)
    for j, t in enumerate(AISLE[i]): p.text(174, 72 + j * 66, t, 46, CREAM, "inter", 800, "start", mw=w - 190); j < 2 and p.rect(174, 90 + j * 66, w - 200, 2.5, CREAM, op=.35)
for i_ in range(12): S[f"sign_aisle_{i_ + 1}"] = lambda p, w, h, i=i_: aisle(p, w, h, i)

# ---------------------------------------------------------------- banners and posters
INK, DIRTY = "#15120f", "#efe8d8"
def slab(p, t, x, y, w, h, col, seed, font="blackit", sk=.10): p.path(L.d(L.rough(L.fit(L.skew(L.word(t, font, 200), sk), x, y, w, h, True), h * .011, h * .11, seed)), col)
def brush(p, t, x, y, w, rot=-4): p.img("title_" + t.lower(), x, y, w, rot=rot)                # the painted words of the title (title_logo.py)
@sg("banner_blackfriday")
def _(p, w, h):
    c = paper(p, w, h, 11, "#17130f", 7, 9, "b", "#e9e1cf"); p.add(f'<g clip-path="{c}">'); p.rect(0, 0, w, h, p.lin(["#1c1714", "#100d0b"])); [p.rect(-40, y, w + 80, 5, RED, op=.8, tr=f"rotate(-3 {w / 2} {y})") for y in (52, 408)]; brush(p, "BLACK", 58, 40, 520); brush(p, "FRIDAY", 112, 200, 610); p.add(f'<g transform="rotate(5 {w - 118} 108)">'); p.star(w - 118, 118, 88, 74, 16, ORANGE); p.text(w - 118, 104, "DOORS", 27, INK, "inter", 900); p.text(w - 118, 150, "5 AM", 48, INK, "inter", 900); p.add("</g>"); p.text(w / 2, 440, "EVERYTHING MUST GO. YOU TOO, BY NOON.", 29, DIRTY, "inter", 800, ls=1); p.add("</g>"); [p.circ(x, y, 9, "#8d8f93", stroke="#3a3c40", sw=4) for x, y in ((24, 24), (w - 24, 24), (w / 2, 20))]
@sg("banner_sale_torn")
def _(p, w, h):
    c = paper(p, w, h, 23, "#e9e1cf", 13, 14, "trbl", "#fbf8f0"); p.add(f'<g clip-path="{c}">'); p.rect(0, 0, w, h * .53, "#17130f"); brush(p, "BLACK", 46, 40, 424); brush(p, "FRIDAY", 34, 190, 448); brush(p, "SALE", 40, 396, 432); p.text(w / 2, 648, "TODAY ONLY. WHILE IT LASTS.", 27, INK, "inter", 800, mw=w - 80); p.add("</g>")
@sg("flyer_hero")
def _(p, w, h):
    c = paper(p, w, h, 31, "#ece4d2", 5, 8); p.add(f'<g clip-path="{c}">'); p.rect(0, 0, w, 262, "#17130f"); brush(p, "BLACK", 46, 14, 362, -3); brush(p, "FRIDAY", 196, 116, 404, -3); p.rect(0, 262, w, 58, RED); p.text(w / 2, 304, "DOORS OPEN 5 AM   UP TO 70% OFF", 36, "#fff6e6", "inter", 900, mw=w - 50); x = 30
    for n, a, b in (("tv_a", "55 IN TV", "$298"), ("blender", "BLENDER", "$19"), ("earbuds", "EARBUDS", "$14"), ("wood_blocks", "BLOCKS", "$9")): p.rect(x, 338, 150, 128, "#fffdf6", 4, stroke="#c9bfa8", sw=2); p.img(n, x + 8, 343, 134, 66); p.text(x + 75, 424, a, 15, INK, "inter", 800, mw=134); p.text(x + 75, 459, b, 37, RED, "inter", 900); x += 164
    p.text(w / 2, 482, "Value Center Superstore. Worth the trip.", 14, INK, "inter", 700); p.add("</g>")
@sg("poster_blackfriday")
def _(p, w, h):
    p.rect(0, 0, w, h, "#120f0d"); p.rect(0, 0, w, h, p.rad([(0, "#7c0d12", .9), (1, "#120f0d", 0)], .5, .42, .62)); brush(p, "BLACK", 28, 70, 326); brush(p, "FRIDAY", 18, 184, 366); p.text(w / 2, 366, "ONE NIGHT. EVERY DEAL.", 28, DIRTY, "inter", 800, ls=1, mw=w - 50); p.rect(40, 392, w - 80, 74, ORANGE); p.text(w / 2, 446, "DOORS OPEN 5 AM", 40, INK, "inter", 900, mw=w - 100); p.barcode(w / 2 - 78, 486, 156, 58, "friday"); p.text(w / 2, 570, "Bring a list. Bring a friend.", 19, DIRTY, "inter", 600, it=True)
@sg("poster_doors5am")
def _(p, w, h):
    p.rect(0, 0, w, h, ORANGE); p.rays(w / 2, 300, 700, 20, "#ff9457", .55); p.text(w / 2, 84, "DOORS", 80, INK, "inter", 900, mw=w - 60); p.text(w / 2, 142, "OPEN", 56, INK, "inter", 900, ls=14); p.circ(w / 2, 318, 150, CREAM, stroke=INK, sw=13)
    for i in range(12): a = math.radians(30 * i); p.line(w / 2 + 122 * math.sin(a), 318 - 122 * math.cos(a), w / 2 + 136 * math.sin(a), 318 - 136 * math.cos(a), INK, 9 if i % 3 == 0 else 5)
    a = math.radians(150); p.line(w / 2, 318, w / 2 + 74 * math.sin(a), 318 - 74 * math.cos(a), RED, 17); p.line(w / 2, 318, w / 2, 212, INK, 11); p.circ(w / 2, 318, 14, INK); p.rect(0, 486, w, 98, INK); p.text(w / 2, 556, "5 AM SHARP", 60, ORANGE, "inter", 900, mw=w - 40)
@sg("poster_70off")
def _(p, w, h):
    p.rect(0, 0, w, h, RED); p.poly([(0, 0), (w, 0), (w, 118), (0, 176)], "#120f0d"); p.text(34, 96, "UP TO", 66, DIRTY, "inter", 900, "start"); fitword(p, "70", 20, 190, 244, 226, "#fff6e6", "inter", stretch=True); p.text(328, 296, "%", 122, "#fff6e6", "inter", 900, mw=112); p.text(328, 408, "OFF", 58, "#fff6e6", "inter", 900, mw=110); p.rect(0, 448, w, 60, ORANGE); p.text(w / 2, 491, "THINGS YOU ALREADY HAVE", 34, INK, "inter", 900, mw=w - 36); p.text(w / 2, 540, "While supplies, patience and lights last.", 20, "#ffe0cf", "inter", 700, mw=w - 40); p.text(w / 2, 566, "Not valid with other wars.", 16, "#ffc9b4", "inter", 600)
@sg("poster_hiring")
def _(p, w, h):
    p.rect(0, 0, w, h, CREAM); p.rect(0, 0, w, 210, GREEN); p.text(34, 88, "NOW", 78, CREAM, "inter", 900, "start"); p.text(34, 172, "HIRING", 78, ORANGE, "inter", 900, "start", mw=w - 60); p.text(34, 262, "Night Shift", 52, GREEN, "inter", 900, "start"); [(p.rect(36, 296 + i * 44, 20, 20, None, 3, stroke=GREEN, sw=4), hand(p, 38, 314 + i * 44, "x", 20, RED, 5, i), p.text(70, 314 + i * 44, t, 26, "#22302b", "inter", 600, "start", mw=w - 96)) for i, t in enumerate(("Flexible hours", "Quiet environment", "Free flashlight", "Great exposure"))]; p.rect(0, 500, w, 84, GREEN); p.text(w / 2, 552, "Ask at Customer Service", 30, CREAM, "inter", 800, mw=w - 40)
@sg("poster_layaway")
def _(p, w, h):
    p.rect(0, 0, w, h, "#f4d9a6"); [p.rect(0, y, w, 26, "#efcb87") for y in range(0, h, 52)]; p.rect(24, 24, w - 48, h - 48, CREAM, 12, stroke=GREEN, sw=8); p.logo(L.fit(L.arc(L.word("Layaway", "serifit", 200), .07), 50, 70, w - 100, 118, True), [(GREEN, None, 0, 0, 0)]); p.text(w / 2, 234, "Pay now. Pick up later.", 28, GREEN, "serif", 700, it=True); p.text(w / 2, 268, "Forget about it entirely.", 26, "#5b6b63", "serif", 600, it=True); x, y = w / 2 - 88, 296; p.poly([(x, y + 40), (x + 88, y + 74), (x + 88, y + 176), (x, y + 138)], "#c98a4b"); p.poly([(x + 176, y + 40), (x + 88, y + 74), (x + 88, y + 176), (x + 176, y + 138)], "#a86f38"); p.poly([(x, y + 40), (x + 88, y + 8), (x + 176, y + 40), (x + 88, y + 74)], "#dba566"); p.poly([(x + 36, y + 27), (x + 52, y + 21), (x + 140, y + 54), (x + 124, y + 60)], ORANGE); p.text(w / 2, 520, "NO INTEREST. OURS OR YOURS.", 21, GREEN, "inter", 800, mw=w - 90)

@sg("flyer_a")
def _(p, w, h):
    c = paper(p, w, h, 41, "#fdf3dc", 2.5, 4); p.add(f'<g clip-path="{c}">'); p.rect(0, 0, w, 74, RED); p.text(w / 2, 34, "WEEKLY DEALS", 27, "#fff", "inter", 900, mw=w - 30); p.text(w / 2, 60, "Prices good until they aren't", 14, "#ffe0cf", "inter", 700)
    for i, (n, t, c_) in enumerate((("steak", "Ribeye, per lb", "$8.97"), ("bread", "Bakery bread", "$1.98"), ("apples", "Red apples, per lb", "$.99"), ("corn", "Sweet corn, each", "4 for $1"))): x, y = 14 + (i % 2) * 132, 86 + (i // 2) * 126; p.rect(x, y, 126, 118, "#fff", 3, stroke="#e0cfa6", sw=1.5); p.img(n, x + 6, y + 5, 114, 65, cover=True, clip=p.clip(f'<rect x="{x + 6}" y="{y + 5}" width="114" height="65" rx="2"/>')); p.text(x + 8, y + 86, t, 12, INK, "inter", 700, "start"); p.text(x + 8, y + 112, c_, 25, RED, "inter", 900, "start")
    p.text(w / 2, 362, "Value Center. Worth the trip.", 14, GREEN, "inter", 800); p.add("</g>")
@sg("flyer_b")
def _(p, w, h):
    c = paper(p, w, h, 42, "#ffd23a", 2.5, 4); p.add(f'<g clip-path="{c}">'); p.text(w / 2, 74, "LOST", 72, INK, "inter", 900); p.rect(34, 92, w - 68, 168, "#fff"); p.img("tabby_cat", 42, 100, w - 84, 152, cover=True, al="xMidYMin", clip=p.clip(f'<rect x="42" y="100" width="{w - 84}" height="152"/>')); p.text(w / 2, 290, "\"Refund\"", 28, INK, "inter", 800); p.para(w / 2 - 118, 314, 236, "Orange. Judgmental. Last seen near Garden & Outdoor.", 15, INK, "inter", 600, "middle"); p.text(w / 2, 360, "Reward: one casserole", 15, INK, "inter", 800); p.add("</g>")
@sg("flyer_c")
def _(p, w, h):
    c = paper(p, w, h, 43, "#f6efe0", 2.5, 4); p.add(f'<g clip-path="{c}">'); p.rect(14, 14, w - 28, 92, GREEN); tag_mark(p, 28, 22, 74); p.text(104, 56, "COUPONS", 34, CREAM, "inter", 900, "start", mw=w - 128); p.text(104, 84, "Clip along the lines.", 15, CREAM, "inter", 600, "start")
    for i, (a, b) in enumerate((("$1 OFF", "any two soups"), ("50% OFF", "the other half"), ("FREE", "cart with cart"), ("$5 OFF", "$500 or more"))): y = 120 + i * 62; p.rect(18, y, w - 36, 54, None, 3, stroke=INK, sw=2, ex='stroke-dasharray="7 5"'); p.text(28, y + 37, a, 27, RED, "inter", 900, "start", mw=122); p.text(158, y + 24, b, 14, INK, "inter", 700, "start", mw=104); p.barcode(158, y + 30, 100, 18, "c" + str(i), digits=False)
    p.add("</g>")
@sg("flyer_d")
def _(p, w, h):
    c = paper(p, w, h, 44, "#2456a8", 2.5, 4); p.add(f'<g clip-path="{c}">'); p.rect(0, 0, w, 210, "#123a7c"); p.img("tv_b", 26, 60, w - 52, 134, cover=True); p.rect(26, 60, w - 52, 134, None, stroke="#0a1f44", sw=7); p.text(w / 2, 44, "BIG SCREEN EVENT", 25, "#fff", "inter", 900, mw=w - 40); fitword(p, "$298", 34, 224, w - 68, 74, "#ffd23a", "inter"); p.text(w / 2, 326, "OverVue 55 in 4K TV", 21, "#fff", "inter", 800); p.text(w / 2, 352, "Limit 1 per person per punch", 15, "#cfe0ff", "inter", 600); p.add("</g>")
@sg("receipt")
def _(p, w, h):
    c = paper(p, w, h, 45, "#f8f6f0", 1.4, 3, "b"); p.add(f'<g clip-path="{c}">'); wordmark(p, w / 2, 40, 13, "#2a2a2a", "#2a2a2a", "middle", w - 12); p.text(w / 2, 60, "STORE 0417  LANE 4", 6.6, "#333", "mono", 500); r = random.Random(4); y = 76; tot = 0
    for n, c_ in (("HONEY HOOPLA", 397), ("LOUD CHIPS", 348), ("HAS BEENS", 98), ("HAS BEENS", 98), ("PICKLE DEPT", 312), ("RUSH HOUR", 249), ("RUSH HOUR", 249), ("RUSH HOUR", 249), ("BATTERIES", 896), ("OVERVUE 55", 29800), ("OVERVUE 55", 29800)): p.text(6, y, n, 6.8, "#222", "mono", 500, "start"); p.text(w - 6, y, f"{c_ / 100:.2f}", 6.8, "#222", "mono", 500, "end"); y += 10.6; tot += c_
    p.line(6, y - 4, w - 6, y - 4, "#333", .9, ex='stroke-dasharray="3 2"'); y += 5; tax = round(tot * .0725)
    for a, b in (("SUBTOTAL", tot), ("TAX 7.25%", tax), ("TOTAL", tot + tax)): p.text(6, y, a, 7.4, "#111", "mono", 700, "start"); p.text(w - 6, y, f"{b / 100:.2f}", 7.4, "#111", "mono", 700, "end"); y += 11
    [p.text(w / 2, y + 8 + i * 9.6, t, 6.4, "#333", "mono", 500) for i, t in enumerate(("YOU SAVED 212.40", "YOU SPENT MORE", "", "ALL SALES FINAL", "RETURNS: NO", "", "THANK YOU, PROBABLY"))]; p.barcode(12, h - 62, w - 24, 34, "receipt"); p.add("</g>")
@sg("shopping_list")
def _(p, w, h):
    c = paper(p, w, h, 46, "#fbf6d9", 2, 3, "b"); p.add(f'<g clip-path="{c}">'); [p.line(0, y, w, y, "#9fc3df", .8, op=.7) for y in range(24, h, 15)]; p.line(20, 0, 20, h, "#e08a8a", .9)
    for i, t in enumerate(("milk", "eggs", "TV (big one)", "bread", "batteries!!", "bandages", "more bandages", "cat food", "exit")): hand(p, 26, 34 + i * 15, t, 8.4, "#23346e", 1.25, i); i in (0, 1, 3) and p.path(f"M24 {30 + i * 15}q20 -3 {24 + len(t) * 7} 1", None, stroke="#23346e", sw=1.3)
    p.add("</g>")

# ---------------------------------------------------------------- machines
@sg("vending_front")
def _(p, w, h):
    p.rect(0, 0, w, h, p.lin(["#150a10", "#0a1230", "#05070f"])); c = p.clip(f'<rect x="14" y="14" width="{w - 128}" height="{h - 28}" rx="10"/>'); p.img("light_trails", 14, 14, w - 128, h - 28, cover=True, clip=c); p.rect(14, 14, w - 128, h - 28, p.lin([(0, "#05070f", .7), (.32, "#05070f", 0), (.75, "#05070f", 0), (1, "#05070f", .7)]), 10); rush_word(p, 32, 44, w - 172, 168); can(p, 86, 280, 440); p.text((w - 114) / 2, 780, "NEXT STOP: MORE.", 30, "#fff", "inter", 900, it=True, mw=w - 160); p.text((w - 114) / 2, 816, "Ice cold energy drink", 21, "#ffd9a0", "inter", 700); p.text((w - 114) / 2, 880, "16 FL OZ (473 mL)", 16, "#c9ced6", "inter", 600)
    X = w - 104; p.rect(X, 14, 90, h - 28, "#1a1d24", 8, stroke="#343a46", sw=3); [(p.rect(X + 10, 44 + i * 78, 70, 66, "#0a0c12", 7, stroke="#ff5a2a", sw=2.5), can(p, X + 17, 50 + i * 78, 54), p.text(X + 60, 76 + i * 78, "$2", 17, "#ffd9a0", "inter", 900), p.text(X + 60, 94 + i * 78, ".49", 12, "#ffd9a0", "inter", 800)) for i in range(5)]; p.rect(X + 14, 452, 62, 34, "#071207", 4); p.text(X + 45, 477, "2.49", 22, "#7dff8a", "mono", 700); p.rect(X + 18, 506, 54, 10, "#05070a", 3, stroke="#59616f", sw=2); p.text(X + 45, 538, "BILLS", 12, "#c9ced6", "inter", 800); p.rect(X + 40, 556, 9, 34, "#05070a", 3, stroke="#59616f", sw=2); p.text(X + 45, 612, "COINS", 12, "#c9ced6", "inter", 800); p.rect(X + 16, 636, 58, 74, "#10131a", 6, stroke="#59616f", sw=2); [p.path(f"M{X + 37 + i * 7} {673 - 8 - i * 6}a{14 + i * 9} {14 + i * 9} 0 0 1 0 {16 + i * 12}", None, stroke="#7fb5ff", sw=3.2) for i in range(3)]; p.text(X + 45, 726, "TAP", 12, "#c9ced6", "inter", 800); p.para(X + 9, 752, 74, "Do not rock, tip or hug the machine.", 11.5, "#c9ced6", "inter", 600, "middle")
@sg("vending_side")
def _(p, w, h):
    p.rect(0, 0, w, h, "#0c1026"); p.img("light_trails", 0, 0, w, h, cover=True, op=.8, clip=p.clip(f'<rect width="{w}" height="{h}"/>')); p.rect(0, 0, w, h, p.lin([(0, "#05070f", .2), (1, "#05070f", .75)])); q = Page(620, 260); rush_word(q, 10, 14, 580, 220); p.add(f'<g transform="translate(34 {h - 40}) rotate(-90)">{q.svg(620, 236)}</g>')
S["rush_label"] = lambda p, w, h: rush_label_art(p, w, h)
@sg("claw_marquee")
def _(p, w, h):
    p.rect(0, 0, w, h, p.lin(["#5b1fb8", "#2b0d66"])); p.rays(w / 2, h, 700, 22, "#ff4fd0", .22); [p.circ(x, y, 7, "#ffe9a8", stroke="#ffb400", sw=2.5) for x in range(16, w, 32) for y in (13, h - 13)]; p.logo(L.fit(L.arc(L.word("PRIZE CLAW", "inter", 200), .05), 46, 40, w - 92, 116, True), [("#1b0542", "#1b0542", 16, 0, 7), ("#fff", "#fff", 6, 0, 0), (p.lin(["#ffe96a", "#ff8a1a"]), None, 0, 0, 0)], ("#fff", .35, .42))
@sg("claw_side")
def _(p, w, h):
    p.rect(0, 0, w, h, p.lin(["#5b1fb8", "#8a1f9c", "#2b0d66"])); p.dots(0, 0, w, h, 34, 0, 11, "#ff4fd0", .35, 90); q = Page(100, 170); q.path("M50 0V46M50 46C22 52 14 84 24 112L36 104M50 46C78 52 86 84 76 112L64 104M50 46V104", None, stroke="#fff", sw=8); q.circ(50, 48, 13, "#ffb400", stroke="#fff", sw=5); p.put(q, 70, 20, 150, 255); p.circ(w / 2 + 2, 300, 46, "#7fe3c4", stroke="#1b0542", sw=6); p.circ(w / 2 - 14, 292, 6, "#1b0542"); p.circ(w / 2 + 18, 292, 6, "#1b0542"); p.path(f"M{w / 2 - 14} 316Q{w / 2 + 2} 328 {w / 2 + 18} 316", None, stroke="#1b0542", sw=5); [p.logo(L.fit(L.word(t, "inter", 200), 24, 384 + i * 74, w - 48, 58, True), [("#1b0542", "#1b0542", 12, 0, 5), (c, None, 0, 0, 0)]) for i, (t, c) in enumerate((("SO CLOSE", "#ffe96a"), ("EVERY TIME", "#fff")))]
@sg("claw_panel")
def _(p, w, h):
    p.rect(0, 0, w, h, "#1d0f3d"); p.rect(8, 8, w - 16, h - 16, None, 10, stroke="#ff4fd0", sw=3); p.circ(110, 84, 42, None, stroke="#ffe96a", sw=3, ex='stroke-dasharray="7 6"'); [p.poly([(110 + 52 * a - 8 * b, 84 + 52 * b - 8 * a), (110 + 52 * a + 8 * b, 84 + 52 * b + 8 * a), (110 + 63 * a, 84 + 63 * b)], "#ffe96a") for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]; p.text(110, 172, "MOVE", 17, "#ffe96a", "inter", 900, ls=2); p.circ(w - 104, 90, 40, None, stroke="#ff5a5a", sw=3, ex='stroke-dasharray="7 6"'); p.text(w - 104, 160, "DROP", 19, "#ff8a8a", "inter", 900, ls=2); p.text(w / 2 + 3, 46, "$1 PER TRY", 23, "#fff", "inter", 900, mw=112); p.para(w / 2 - 51, 74, 108, "One prize per win. One win per lifetime. No refunds.", 13.5, "#d9c9ff", "inter", 600, "middle")
def pose(p, i, x, y, w, h):
    """One of four shots of a photo booth strip: two dogs, each once from farther away and once closer and turned."""
    n, z, turn = (("booth_dog_a", 1.0, False), ("booth_dog_b", 1.0, False), ("booth_dog_a", 1.55, True), ("booth_dog_b", 1.5, True))[i % 4]; p.img(n, x - (z - 1) * w / 2, y - (z - 1) * h * (.95 if i % 2 == 0 else .45), w * z, h * z, cover=True, flip=turn, clip=p.clip(f'<rect x="{x}" y="{y}" width="{w}" height="{h}"/>'))
@sg("photo_side")
def _(p, w, h):
    p.rect(0, 0, w, h, "#e2447a"); [p.poly([(i * 80 - 420, h), (i * 80 - 380, h), (i * 80 + 40, 0), (i * 80, 0)], "#f0628f") for i in range(12)]; q = Page(118, 316, "#fff"); [pose(q, i, 9, 9 + i * 76, 100, 70) for i in range(4)]; p.rect(42, 58, 118, 316, "#000", 3, op=.25, tr="rotate(-6 97 210)"); p.put(q, 38, 52, 118, 316, -6); [p.logo(L.fit(L.word(t, "blackit", 200), 184, 84 + i * 82, 200, 62, True), [("#6d0f36", None, 0, 4, 6), (c, None, 0, 0, 0)]) for i, (t, c) in enumerate((("PHOTO", "#fff"), ("BOOTH", "#ffe04a")))]; p.text(284, 292, "4 poses. $3.", 31, "#fff", "inter", 800); p.text(284, 330, "Look surprised.", 24, "#ffe0ea", "inter", 700, it=True)
@sg("photo_sign")
def _(p, w, h): p.rect(0, 0, w, h, "#e2447a"); [p.circ(x, y, 6, "#fff3c0") for x in range(16, w, 32) for y in (12, h - 12)]; fitword(p, "PHOTO BOOTH", 40, 30, w - 80, 68, "#fff", "inter", [("#6d0f36", None, 0, 0, 5), ("#fff", None, 0, 0, 0)])
@sg("photo_strip")
def _(p, w, h): p.rect(0, 0, w, h, "#f5f3ee"); [pose(p, i + 1, 8, 8 + i * 86, w - 16, 80) for i in range(4)]; wordmark(p, w / 2, h - 6, 7, "#8a8578", "#8a8578", "middle")
@sg("atm_header")
def _(p, w, h): p.rect(0, 0, w, h, p.lin(["#1773c9", "#0b3f7d"])); fitword(p, "ATM", 26, 26, 170, 78, "#fff", "inter"); p.rect(216, 24, 3, h - 48, "#fff", op=.5); p.text(236, 60, "Cash is king.", 27, "#fff", "inter", 800, "start"); p.text(236, 94, "Fee is also king.", 21, "#cfe4ff", "inter", 600, "start")
@sg("atm_labels")
def _(p, w, h): p.rect(0, 0, w, h, "#d7dade"); [(p.rect(10, 10 + i * 50, w - 20, 42, "#0b3f7d", 5), p.text(24, 39 + i * 50, a, 21, "#fff", "inter", 800, "start"), p.text(w - 22, 37 + i * 50, b, 13, "#cfe4ff", "inter", 600, "end")) for i, (a, b) in enumerate((("CARD", "stripe down"), ("CASH", "out only"), ("RECEIPT", "if you dare")))]
@sg("service_counter")
def _(p, w, h): p.rect(0, 0, w, h, GREEN); p.rect(0, h - 10, w, 10, ORANGE); tag_mark(p, 34, 14, 96); rounded(p, "Customer Service", 140, 72, 38, CREAM, w=w - 180, track=30); p.text(142, 102, "Returns, exchanges, sympathy", 21, "#bfe0d3", "inter", 600, "start")

# ---------------------------------------------------------------- checkout and shelves
for i_ in range(1, 9): S[f"lane_{i_}"] = lambda p, w, h, i=i_: (p.rect(0, 0, w, h, "#f7f2e4"), p.rect(7, 7, w - 14, h - 14, None, 12, stroke=GREEN, sw=7), p.path(L.d(L.fit(L.word(str(i), "inter", 200), 30, 24, w - 60, h - 48)), GREEN))
S["lane_express"] = lambda p, w, h: (p.rect(0, 0, w, h, GREEN), p.text(w / 2, 58, "EXPRESS LANE", 45, CREAM, "inter", 900, mw=w - 40), p.text(w / 2, 93, "10 items or so", 25, "#ffc89e", "inter", 700))
S["lane_closed"] = lambda p, w, h: (p.rect(0, 0, w, h, "#b3141a"), p.text(w / 2, 58, "LANE CLOSED", 47, "#fff6e6", "inter", 900, mw=w - 40), p.text(w / 2, 93, "Next register, please", 24, "#ffd2c4", "inter", 700))
@sg("endcap_doorbuster")
def _(p, w, h): p.rect(0, 0, w, h, "#17130f"); p.poly([(w * .68, 0), (w, 0), (w, h), (w * .60, h)], RED); slab(p, "DOORBUSTER", 24, 30, w * .60, 70, DIRTY, 12); p.text(28, 132, "Gone when it's gone.", 23, "#cfc6b3", "inter", 700, "start"); p.text(w - 104, 74, "UNTIL", 28, "#fff6e6", "inter", 800); p.text(w - 104, 126, "11 AM", 49, "#fff6e6", "inter", 900)
@sg("endcap_pricedrop")
def _(p, w, h): p.rect(0, 0, w, h, ORANGE); fitword(p, "PRICE DROP", 30, 26, w - 190, 74, INK, "inter", stretch=False, align=0); p.text(32, 130, "It fell. We looked away.", 25, "#4a2106", "inter", 700, "start"); p.poly([(w - 122, 18), (w - 62, 18), (w - 62, 78), (w - 30, 78), (w - 92, 138), (w - 154, 78), (w - 122, 78)], CREAM)
@sg("endcap_clearance")
def _(p, w, h): p.rect(0, 0, w, h, "#ffd23a"); fitword(p, "CLEARANCE", 26, 24, w - 52, 78, RED, "inter", align=0); p.text(28, 134, "No box. No returns. No questions.", 27, INK, "inter", 800, "start", mw=w - 56)
@sg("endcap_new")
def _(p, w, h): p.rect(0, 0, w, h, GREEN); fitword(p, "NEW", 28, 28, 210, 96, CREAM, "inter", align=0); p.text(262, 76, "and slightly", 40, "#ffc89e", "inter", 800, "start"); p.text(262, 122, "improved", 40, "#ffc89e", "inter", 800, "start"); tag_mark(p, w - 104, 18, 108)
import pkg_layout as _PL
_PR = [(c["name"], c["price"], c["what"]) for c in _PL.cells()]
def price(p, x, y, h, v, col, an="start"):
    """Shelf style price: big dollars, raised cents."""
    a, b = f"{v:.2f}".split("."); w1 = measure(a, h, "inter", 900); w0 = measure("$", h * .5, "inter", 800); w2 = measure(b, h * .52, "inter", 900); X = x - (w0 + w1 + w2 if an == "end" else (w0 + w1 + w2) / 2 if an == "middle" else 0); p.text(X, y - h * .33, "$", h * .5, col, "inter", 800, "start"); p.text(X + w0, y, a, h, col, "inter", 900, "start"); p.text(X + w0 + w1 + h * .02, y - h * .33, b, h * .52, col, "inter", 900, "start"); return w0 + w1 + w2
def strip(p, w, h, k):
    p.rect(0, 0, w, h, "#e9e6de"); p.rect(0, 0, w, 3, "#c9c5ba"); r = random.Random(k * 7 + 1); pool = _PR[k * 16:k * 16 + 16]; x = 6; n = 0
    while x < w - 100:
        t = pool[(n * 5 + k) % 16]; drop = r.random() < .28; ww = 112; p.rect(x, 5, ww - 4, h - 8, ORANGE if drop else "#fffefa", 2, stroke="#b9b4a6", sw=.8); p.text(x + 4, 13, ("PRICE DROP " if drop else "") + t[0], 6.6, INK, "inter", 800, "start", mw=ww - 12); price(p, x + 4, 33, 18 if t[1] < 100 else 15, t[1], INK); p.barcode(x + ww - 48, 16, 40, 15, t[0], digits=False, bg="#fff"); x += ww + r.choice((2, 2, 10, 26)); n += 1
for i_, k_ in enumerate("abcd"): S["shelf_strip_" + k_] = lambda p, w, h, i=i_: strip(p, w, h, i)
def flag(p, w, h, a, b, bg, ink, sub):
    p.path(f"M14 6H{w - 14}Q{w - 6} 6 {w - 6} 14V{h - 60}L{w / 2} {h - 8}L6 {h - 60}V14Q6 6 14 6Z", bg, stroke=dark(bg, .25), sw=2); p.text(w / 2, 76, a, 60, ink, "inter", 900, mw=w - 30); p.text(w / 2, 136, b, 60, ink, "inter", 900, mw=w - 30); p.text(w / 2, 168, sub, 16, ink, "inter", 700, mw=w - 70) if sub else wordmark(p, w / 2, 169, 13, ink, ink, "middle")
S["flag_pricedrop"] = lambda p, w, h: flag(p, w, h, "PRICE", "DROP", ORANGE, INK, ""); S["flag_doorbuster"] = lambda p, w, h: flag(p, w, h, "DOOR", "BUSTER", "#17130f", "#ffefe0", "Until 11 AM"); S["flag_save"] = lambda p, w, h: flag(p, w, h, "SAVE", "BIG-ISH", RED, "#fff6e6", "See shelf for details")
def tag(p, w, h, i):
    n, v, what = _PR[(i * 9 + 3) % 64]; drop = i % 3 == 1; p.rect(0, 0, w, h, "#fffefa"); p.rect(0, 0, w, 15, ORANGE if drop else GREEN); p.text(w / 2, 11.5, "PRICE DROP", 9.5, INK, "inter", 900, ls=1) if drop else wordmark(p, w / 2, 11.4, 7.6, an="middle"); p.text(5, 26, n, 9, INK, "inter", 800, "start", mw=w - 10); p.text(5, 34.5, what, 6.6, "#555", "inter", 500, "start", mw=w - 10); price(p, 5, 67, 32 if v < 10 else 27 if v < 100 else 21, v, INK); p.barcode(w - 44, 42, 40, 28, n)
for i_, k_ in enumerate("abcdefgh"): S["tag_" + k_] = lambda p, w, h, i=i_: tag(p, w, h, i)
def hang(p, w, h, bg, ink, a, v, b):
    p.path(f"M28 4H{w - 28}L{w - 5} 30V{h - 12}Q{w - 5} {h - 5} {w - 12} {h - 5}H12Q5 {h - 5} 5 {h - 12}V30ZM{w / 2 - 8} 22a8 8 0 1 0 16 0a8 8 0 1 0 -16 0Z", bg, stroke=dark(bg, .2), sw=1.5, ex='fill-rule="evenodd"'); p.text(w / 2, 62, a, 17, ink, "inter", 900, mw=w - 20); price(p, w / 2, 118, 50, v, ink, "middle"); p.text(w / 2, 142, b, 11, ink, "inter", 700, mw=w - 20); p.barcode(16, 152, w - 32, 40, a)
S["tag_hang"] = lambda p, w, h: hang(p, w, h, CREAM, "#1d2a26", "VALUE", 12.97, "Size M, or close"); S["tag_clearance"] = lambda p, w, h: hang(p, w, h, "#e02020", "#fff6e6", "CLEARANCE", 3.0, "Was $29.97")
def card(p, w, h, head, rows, v, sub): p.rect(0, 0, w, h, "#fffefa"); p.rect(0, 0, w, 34, GREEN); p.text(12, 24, head, 18, CREAM, "inter", 800, "start", mw=w - 24); [p.text(12, 54 + i * 17, t, 12.5, "#33413c", "inter", 600, "start", mw=w - 24) for i, t in enumerate(rows)]; pw = price(p, 12, h - 16, 48 if v < 100 else 42, v, INK); p.text(w - 12, h - 18, sub, 12, "#c0420a", "inter", 800, "end", mw=w - pw - 34)
S["card_tv"] = lambda p, w, h: card(p, w, h, "OverVue 55 in 4K TV", ("3840 x 2160, 60 Hz, 3 HDMI", "Sound: technically", "Limit one per cart"), 298, "Doorbuster"); S["card_deal"] = lambda p, w, h: card(p, w, h, "Thumb War controller", ("Wireless, 40 h battery", "Two sticks, one winner", "Blue one is pretend sold out"), 24.96, "Was $44.96"); S["card_demo"] = lambda p, w, h: card(p, w, h, "Demo unit", ("Please touch gently", "Tethered for its own good", "Ask us anything but why"), 349, "In stock-ish")
@sg("cart_handle")
def _(p, w, h): p.rect(0, 0, w, h, GREEN); wordmark(p, 16, 30, 19); p.path(L.d(L.fit(MARK["tagline"], w - 170, 11, 152, 22, align=1)), "#ffc89e", ex='fill-rule="evenodd"')
@sg("cart_flap")
def _(p, w, h): p.rect(0, 0, w, h, CREAM); p.rect(0, 0, w, 40, ORANGE); p.text(w / 2, 29, "CHILD SEAT", 25, INK, "inter", 900, ls=1); cart(p, 14, 50, 74, GREEN); p.para(100, 68, w - 112, "Buckle up. Carts steer to the left. They always have.", 16, "#22302b", "inter", 700); p.text(w / 2, h - 12, "Max 35 lb. No grown-ups.", 14, "#22302b", "inter", 600)
@sg("cart_return")
def _(p, w, h): p.rect(0, 0, w, h, GREEN); p.rect(10, 10, w - 20, h - 20, None, 12, stroke=CREAM, sw=5); cart(p, 30, 56, 140, CREAM); p.text(186, 108, "CART", 58, CREAM, "inter", 900, "start"); p.text(186, 164, "RETURN", 45, CREAM, "inter", 900, "start", mw=w - 206); p.text(188, 198, "They miss each other.", 18, "#ffc89e", "inter", 700, "start", mw=w - 212); p.poly([(188, 214), (300, 214), (300, 206), (326, 220), (300, 234), (300, 226), (188, 226)], ORANGE)

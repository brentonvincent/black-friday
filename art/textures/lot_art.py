"""Second sign sheet: parking lot, Auto Care, delivery truck, pavement paint.   python3 art/textures/lot_art.py   -> $BF_TMP/lot_flat.png (4096, transparent where cut out)
then  ~/gen3d/.venv/bin/python art/textures/lot_finish.py   -> art/out/tex/lot_atlas_{a 2048, n, orm, e 1024}.png
Positions are published in lot_atlas.json (same form as sign_atlas.json) and never move; new pieces are added below."""
import sys, os, json, math
sys.dont_write_bytecode = True
from sign_art_a import *
from brand import *
N = 2048; LOT = {}
#  name: pixels w, h, meters w, h, flags (c = cut-out, l = glows, d = decal with soft edges, made in lot_finish.py; p = painted on the ground)
P = [("price_board", 1024, 512, 2.4, 1.2, ""), ("courier_side", 1024, 448, 4.6, 2.0125, "c"), ("auto_care", 1024, 256, 5.0, 1.25, "l"), ("courier_back", 512, 256, 2.0, 1.0, "c"), ("paint_stop", 448, 224, 2.4, 1.2, "p"), ("paint_pickup", 448, 160, 2.6, .93, "p"), ("paint_arrow", 160, 448, .9, 2.52, "p"),
     ("pickup_1", 256, 384, .6, .9, ""), ("pickup_2", 256, 384, .6, .9, ""), ("pickup_3", 256, 384, .6, .9, ""), ("tire_ad", 256, 384, .6, .9, ""), *[(f"row_{c}", 192, 288, .6, .9, "") for c in "abcdef"], ("accessible", 176, 264, .3, .45, ""), ("employee_month", 176, 264, .3, .45, ""), ("tow_away", 176, 264, .3, .45, ""), ("speed_5", 192, 256, .45, .6, ""), ("paint_accessible", 256, 256, 1.2, 1.2, "p"),
     ("oil_a", 320, 320, 1.1, 1.1, "d"), ("oil_b", 320, 256, 1.3, 1.04, "d"), ("oil_d", 256, 256, .6, .6, "d"), ("coolant", 256, 256, .9, .9, "d"), ("drops", 256, 256, .8, .8, "d"), ("courier_door", 256, 192, .6, .45, "c"), ("bay_1", 160, 160, .6, .6, ""), ("bay_2", 160, 160, .6, .6, ""), ("bay_3", 160, 160, .6, .6, ""), ("low_door", 288, 160, .54, .3, ""), ("open_sign", 192, 96, .6, .3, "l"), ("arrow_entrance", 384, 128, 1.2, .4, ""), ("arrow_garden", 384, 128, 1.2, .4, ""), ("arrow_autocare", 384, 128, 1.2, .4, ""), ("oil_c", 512, 128, 2.0, .5, "d"), ("skid_a", 768, 96, 5.0, .625, "d"), ("skid_b", 768, 96, 5.0, .625, "d")]
def layout():
    f = os.path.join(HERE, "lot_atlas.json"); old = json.load(open(f)) if os.path.exists(f) else {}; R = {k: v for k, v in old.items() if not k.startswith("_")}; free = lambda x, y, w, h: x + w <= N and y + h <= N and all(x + w <= a or a + c <= x or y + h <= b or b + d <= y for a, b, c, d in R.values())
    for n, w, h, *_ in sorted(P, key=lambda q: (-q[2], -q[1])):
        if n in R: continue
        xs = sorted({0} | {a + c for a, b, c, d in R.values()}); ys = sorted({0} | {b + d for a, b, c, d in R.values()}); y, x = min((y, x) for y in ys for x in xs if free(x, y, w, h)); R[n] = [x, y, w, h]
    q = lambda c: [p[0] for p in P if c in p[5]]; J = {**R, "_meters": {p[0]: [p[3], p[4]] for p in P}, "_cutout": q("c") + q("p") + q("d"), "_lit": q("l"), "_decal": q("d"), "_paint": q("p"), "_size": N, "_texture": "tex/lot_atlas_a", "_about": "Pixels from the top left. Materials: lot (opaque signs), lot_mask (cut-out: truck lettering, pavement paint), lot_lit (light boxes), lot_decal (soft stains on the ground: oil_*, coolant, drops, skid_*). atlas_uv.lot(name) gives ready UV corners."}
    json.dump(J, open(f, "w"), indent=1); return J
def lot(n): return lambda f: LOT.setdefault(n, f)
AMB, NAVY, SEA = "#ffb27a", "#14243b", "#12a5b5"
@lot("auto_care")
def _(p, w, h):
    p.rect(0, 0, w, h, GREEN); p.rect(0, h - 46, w, 46, ORANGE); icon(p, "auto", 34, 26, 158, CREAM, GREEN); rounded(p, "Auto Care", 226, 0, 104, CREAM, w=500, track=20, cy=106); store_logo(p, 770, 62, 222, 92); p.text(w / 2, h - 12, "TIRES     OIL     BRAKES     HONEST GUESSES", 31, "#2b1302", "inter", 900, ls=1)
@lot("price_board")
def _(p, w, h):
    p.rect(0, 0, w, h, p.lin(["#1b1e22", "#141619"])); p.rect(0, 0, w, 84, GREEN); icon(p, "auto", 24, 12, 60, CREAM, GREEN); p.text(100, 58, "Auto Care", 46, CREAM, "inter", 900, "start"); p.text(w - 28, 56, "Today's prices. Yesterday's coffee.", 25, "#bfe0d5", "inter", 600, "end"); p.rect(0, 84, w, 7, ORANGE)
    L_ = [("Oil change", "5 quarts, new filter, one sigh", "29.97"), ("Tire, mounted", "Round when it leaves here", "64.97"), ("Tire rotation", "They were rotating anyway", "14.97"), ("Flat repair", "We find the nail. We keep the nail", "19.97"), ("Brake pads", "Recommended for stopping", "119.97")]; R_ = [("Tune-up I", "It runs", "49.97"), ("Tune-up II", "It runs well", "89.97"), ("Tune-up III", "It runs from you", "149.97"), ("Battery check", "Yes or no", "FREE"), ("New car smell", "Pine or doubt", "3.97")]
    for x, q in ((34, L_), (w / 2 + 22, R_)):
        for i, (a, b, c) in enumerate(q): y = 142 + i * 66; p.text(x, y, a, 32, "#f5f1e6", "inter", 800, "start"); p.text(x, y + 23, b, 17, "#9aa2ad", "inter", 600, "start"); p.text(x + w / 2 - 58, y + 8, c if c == "FREE" else "$" + c, 37, AMB, "inter", 900, "end"); i < 4 and p.line(x, y + 38, x + w / 2 - 58, y + 38, "#3a3f46", 2)
    p.line(w / 2, 112, w / 2, 440, "#3a3f46", 2); p.rect(0, h - 46, w, 46, ORANGE); p.text(w / 2, h - 13, "Ask how long it takes. We would like to know too.", 27, INK, "inter", 800)
def swoosh(p, x, y, s, c1, c2, dash="#fff"):
    """Courier mark: a road that ends just short of the map pin."""
    p.path(f"M{x} {y + s * .92}C{x + s * .5} {y + s * .92} {x + s * .55} {y + s * .60} {x + s * .30} {y + s * .52}S{x + s * .35} {y + s * .16} {x + s * .74} {y + s * .20}", None, stroke=c1, sw=s * .17, ex='stroke-linecap="butt"'); p.path(f"M{x} {y + s * .92}C{x + s * .5} {y + s * .92} {x + s * .55} {y + s * .60} {x + s * .30} {y + s * .52}S{x + s * .35} {y + s * .16} {x + s * .74} {y + s * .20}", None, stroke=dash, sw=s * .024, ex=f'stroke-dasharray="{s * .07} {s * .055}"'); X, Y, R_ = x + s * 1.02, y + s * .13, s * .155; p.path(f"M{X} {Y + R_ * 2.35}C{X - R_ * .35} {Y + R_ * 1.5} {X - R_} {Y + R_ * .9} {X - R_} {Y}A{R_} {R_} 0 1 1 {X + R_} {Y}C{X + R_} {Y + R_ * .9} {X + R_ * .35} {Y + R_ * 1.5} {X} {Y + R_ * 2.35}Z", c2); p.circ(X, Y, R_ * .42, "#ffffff")
@lot("courier_side")
def _(p, w, h):
    swoosh(p, 26, 40, 330, NAVY, ORANGE); c = L.skew(L.word("Almost There", "blackit", 200), .04); p.path(L.d(L.fit(c, 420, 96, 578, 128)), NAVY); p.text(424, 286, "PARCEL DELIVERY", 50, SEA, "inter", 900, "start", ls=6, mw=570); p.rect(424, 312, 570, 7, ORANGE); p.text(424, 366, "Your package is in good hands. We forget whose.", 25, NAVY, "inter", 700, "start", mw=570); p.text(424, 410, "How is my parking? Call 555-0142", 25, NAVY, "inter", 600, "start", mw=570)
@lot("courier_back")
def _(p, w, h): swoosh(p, 14, 22, 124, NAVY, ORANGE); p.path(L.d(L.fit(L.skew(L.word("Almost There", "blackit", 200), .04), 196, 36, 302, 68)), NAVY); p.text(198, 142, "PARCEL DELIVERY", 24, SEA, "inter", 900, "start", ls=3, mw=296); p.text(w / 2, 206, "Stops at every house. Eventually yours.", 24, NAVY, "inter", 700, mw=w - 30); p.text(w / 2, 240, "Keep back 50 ft. Keep hope closer.", 20, NAVY, "inter", 600, mw=w - 30)
@lot("courier_door")
def _(p, w, h): swoosh(p, 34, 10, 104, NAVY, ORANGE); p.path(L.d(L.fit(L.skew(L.word("Almost There", "blackit", 200), .04), 14, 126, w - 28, 30)), NAVY); p.text(w / 2, 180, "TRUCK 7 OF 6", 17, SEA, "inter", 900, ls=3)
def pick(p, w, h, i): p.rect(0, 0, w, h, GREEN, 14); p.rect(7, 7, w - 14, h - 14, None, 10, stroke=CREAM, sw=4); p.rect(26, 26, w - 52, 116, ORANGE, 8); p.text(w / 2, 78, "ONLINE", 36, INK, "inter", 900); p.text(w / 2, 122, "PICKUP", 44, INK, "inter", 900, mw=w - 70); p.path(L.d(L.fit(L.word(str(i), "inter", 200), 40, 164, w - 80, 116)), CREAM); p.text(w / 2, 316, "Call 555-0104 when parked", 15.5, CREAM, "inter", 700, mw=w - 40); p.text(w / 2, 344, ("We will bring it out.", "We can see you.", "Trunk open. Heart open.")[i - 1], 17, AMB, "inter", 700, mw=w - 40)
for i_ in (1, 2, 3): LOT[f"pickup_{i_}"] = lambda p, w, h, i=i_: pick(p, w, h, i)
ROW = {"a": "Remember A", "b": "Not row A", "c": "Good luck", "d": "Take a photo", "e": "Bring water", "f": "Say goodbye"}
for k_, t_ in ROW.items(): LOT["row_" + k_] = lambda p, w, h, k=k_, t=t_: (p.rect(0, 0, w, h, GREEN, 10), p.path(L.d(L.fit(L.word(k.upper(), "inter", 200), 34, 30, w - 68, 152)), CREAM), p.rect(0, h - 70, w, 70, ORANGE), p.text(w / 2, h - 26, t, 26, INK, "inter", 800, mw=w - 16))
@lot("tire_ad")
def _(p, w, h): p.rect(0, 0, w, h, ORANGE); p.circ(w / 2, 214, 104, "#17191c"); p.circ(w / 2, 214, 66, "#c9ccd0"); p.circ(w / 2, 214, 58, "#8f949a"); [p.path(f"M{w / 2 + 14 * math.sin(a - .5):.1f} {214 - 14 * math.cos(a - .5):.1f}L{w / 2 + 56 * math.sin(a - .16):.1f} {214 - 56 * math.cos(a - .16):.1f}L{w / 2 + 56 * math.sin(a + .16):.1f} {214 - 56 * math.cos(a + .16):.1f}L{w / 2 + 14 * math.sin(a + .5):.1f} {214 - 14 * math.cos(a + .5):.1f}Z", "#d9dcdf") for a in [2 * math.pi * k / 5 for k in range(5)]]; p.circ(w / 2, 214, 15, "#6c7178"); [p.line(w / 2 + 92 * math.sin(a), 214 - 92 * math.cos(a), w / 2 + 104 * math.sin(a + .06), 214 - 104 * math.cos(a + .06), "#2f3338", 5) for a in [2 * math.pi * k / 40 for k in range(40)]]; p.text(w / 2, 66, "TIRES.", 62, INK, "inter", 900, mw=w - 40); p.text(w / 2, 94, "Round since day one.", 20, INK, "inter", 700, mw=w - 30); p.rect(0, 330, w, 54, GREEN); wordmark(p, w / 2, 365, 18, an="middle")
def metal(p, w, h, edge, bg="#f3f1ea"): p.rect(0, 0, w, h, bg, 12); p.rect(6, 6, w - 12, h - 12, None, 8, stroke=edge, sw=4)
def chair(p, x, y, s, col, sw=9):
    """Accessible parking: the common public symbol, drawn by us."""
    p.add(f'<g transform="translate({x} {y}) scale({s / 100})" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"><path d="M42 26V56H70L82 86L92 83"/><path d="M43 38H64"/><path d="M36 46A25 25 0 1 0 67 70"/></g>'); p.circ(x + s * .42, y + s * .12, s * .075, col)
@lot("accessible")
def _(p, w, h): metal(p, w, h, "#174f9c"); p.rect(26, 24, w - 52, 122, "#174f9c", 8); chair(p, 38, 32, 104, "#ffffff"); p.text(w / 2, 180, "RESERVED", 27, "#174f9c", "inter", 900, mw=w - 30); p.text(w / 2, 206, "PARKING", 27, "#174f9c", "inter", 900, mw=w - 30); p.text(w / 2, 240, "Permit required", 16, "#222", "inter", 700)
@lot("employee_month")
def _(p, w, h): metal(p, w, h, GREEN); p.text(w / 2, 52, "RESERVED", 27, GREEN, "inter", 900, mw=w - 30); p.star(w / 2, 104, 38, 16, 5, ORANGE); p.text(w / 2, 168, "EMPLOYEE", 22, INK, "inter", 900, mw=w - 30); p.text(w / 2, 193, "OF THE MONTH", 18, INK, "inter", 900, mw=w - 30); p.text(w / 2, 226, "Position open", 17, RED, "inter", 800, mw=w - 30); p.text(w / 2, 246, "since March", 14, RED, "inter", 700)
@lot("tow_away")
def _(p, w, h): metal(p, w, h, RED); p.text(w / 2, 56, "NO", 44, RED, "inter", 900); p.text(w / 2, 90, "OVERNIGHT", 23, RED, "inter", 900, mw=w - 26); p.text(w / 2, 118, "CAMPING", 28, RED, "inter", 900, mw=w - 26); p.path(f"M{w / 2 - 42} 176L{w / 2} 134L{w / 2 + 42} 176Z", "#2b2b2b"); p.path(f"M{w / 2 - 10} 176L{w / 2} 150L{w / 2 + 10} 176Z", "#f3f1ea"); p.line(w / 2 - 50, 184, w / 2 + 50, 132, RED, 8); p.text(w / 2, 218, "Except in line", 17, INK, "inter", 800, mw=w - 26); p.text(w / 2, 240, "for televisions", 17, INK, "inter", 800, mw=w - 26)
@lot("speed_5")
def _(p, w, h): metal(p, w, h, "#1a1a1a"); p.text(w / 2, 48, "SPEED", 32, INK, "inter", 900); p.text(w / 2, 78, "LIMIT", 32, INK, "inter", 900); p.path(L.d(L.fit(L.word("5", "inter", 200), 40, 92, w - 80, 106)), INK); p.text(w / 2, 230, "Even today", 22, RED, "inter", 800)
for i_ in (1, 2, 3): LOT[f"bay_{i_}"] = lambda p, w, h, i=i_: (p.rect(0, 0, w, h, GREEN, 8), p.text(w / 2, 36, "BAY", 26, AMB, "inter", 900, ls=6), p.path(L.d(L.fit(L.word(str(i), "inter", 200), 30, 46, w - 60, 98)), CREAM))
@lot("low_door")
def _(p, w, h): p.rect(0, 0, w, h, "#fbf8ee"); [p.rect(x, y, 46, 16, "#d9cfa8", op=.85, tr=f"rotate({r} {x} {y})") for x, y, r in ((-8, 14, -38), (w - 34, -2, 38))]; p.text(w / 2, 62, "DOOR 3 STUCK", 33, "#1c2f7a", "hand" if "hand" in FAM else "inter", 800, mw=w - 40); p.text(w / 2, 104, "DUCK", 48, RED, "inter", 900); p.text(w / 2, 138, "Third week. Parts are on a truck.", 14.5, "#1c2f7a", "inter", 600, mw=w - 30)
@lot("open_sign")
def _(p, w, h):
    """Neon tubes: a wide soft glow, the colored tube, a pale hot core."""
    p.rect(0, 0, w, h, "#120b0c", 10); word = L.d(L.fit(L.word("OPEN", "inter", 200), 30, 28, w - 60, 40)); g = p.blur(5)
    for f, o, a, b, k in ((g, .85, "#2f8cff", "#ff2a14", 7), (None, 1, "#3f9dff", "#ff4028", 4.4), (None, 1, "#cfe6ff", "#ffd2c4", 1.5)):
        p.add(f'<g opacity="{o}"' + (f' filter="{f}">' if f else ">")); p.rect(10, 10, w - 20, h - 20, None, 9, stroke=a, sw=k); p.path(word, None, stroke=b, sw=k); p.add("</g>")
for n_, t_, s_ in (("entrance", "Entrance", "The doors. You know the ones."), ("garden", "Garden & Outdoor", "Mud included"), ("autocare", "Auto Care", "Drive around, please")): LOT["arrow_" + n_] = lambda p, w, h, t=t_, s=s_: (p.rect(0, 0, w, h, GREEN, 8), p.rect(0, 0, 104, h, ORANGE, 8), p.rect(52, 0, 52, h, ORANGE), p.path("M80 64H34M50 40L26 64L50 88", None, stroke=INK, sw=13), p.text(126, 66, t, 45, CREAM, "inter", 800, "start", mw=w - 146), p.text(126, 100, s, 21, AMB, "inter", 600, "start", mw=w - 146))
WHT = "#efece2"
@lot("paint_stop")
def _(p, w, h): p.path(L.d(L.fit(L.word("STOP", "inter", 200), 10, 12, w - 20, h - 24, True)), WHT)
@lot("paint_pickup")
def _(p, w, h): p.path(L.d(L.fit(L.word("PICKUP", "inter", 200), 10, 12, w - 20, h - 24, True)), WHT)
@lot("paint_arrow")
def _(p, w, h): p.poly([(w / 2, 8), (w - 10, 176), (w / 2 + 26, 152), (w / 2 + 26, h - 10), (w / 2 - 26, h - 10), (w / 2 - 26, 152), (10, 176)], WHT)
@lot("paint_accessible")
def _(p, w, h): p.rect(6, 6, w - 12, h - 12, "#2a5fae", 10); chair(p, 26, 22, 212, WHT, 9)
def main():
    J = layout(); o = []; miss = [q[0] for q in P if q[0] not in LOT and "d" not in q[5]]; print(len(LOT), "drawn, missing:", miss)
    for n, f in LOT.items(): x, y, w, h = J[n]; p = Page(w, h, name=n); f(p, w, h); o.append(p.svg(w, h, x, y))
    render(f'<svg xmlns="http://www.w3.org/2000/svg" width="{N}" height="{N}">{"".join(o)}</svg>', N, N, os.path.join(TMP, "lot_flat.png"), 2)
    for q in sorted(set(OVER)): print("text leaves its canvas:", *q)
if __name__ == "__main__": main()

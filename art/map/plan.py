"""Top-down plan of the store for people: areas, ways in, where enemies come from, shops, breakers, skylights and cameras -> art/out/preview/map/plan.png
~/gen3d/.venv/bin/python art/map/plan.py                                                 the whole plan with legend
... art/map/plan.py --area x0 x1 z0 z1 [--out file] [--scale px_per_m] [--names] [--no-cover]             a technical view of one part: every box and marker"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from bfio import *
FONT = "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf"
def font(px):
    for p in (FONT, "/usr/share/fonts/TTF/AdwaitaSans-Regular.ttf", "/usr/share/fonts/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, px)
    return ImageFont.load_default()
SURF = {CONCRETE: (120, 126, 134), METAL: (108, 124, 146), WOOD: (150, 122, 88), GLASS: (96, 170, 190), CLOTH: (140, 104, 150), PLASTIC: (100, 140, 120), CARDBOARD: (172, 136, 92), DIRT: (96, 136, 80)}
MARK = {"player_spawn": (90, 220, 120), "enemy_spawn": (240, 70, 60), "rope_spawn": (255, 150, 40), "dog_spawn": (200, 90, 200), "drone_spawn": (120, 160, 255), "breaker": (255, 230, 60), "cart_spawn": (180, 220, 255), "med_spawn": (120, 255, 190), "drink_spawn": (255, 120, 180), "battery_spawn": (230, 230, 120), "camera": (70, 200, 255), "sniper_nest": (255, 90, 160), "cover": (90, 200, 160), "patrol": (130, 130, 170)}
SHOP = {"buy_station", "gun_laptop", "tech_laptop", "atm", "armor_counter", "tuneup_bench", "claw_machine", "vending"}
def draw(area=(-68, 66, -62, 82), k=16, out=None, names=False, path=None, covers=True):
    m = read_map(path or os.path.join(MAP_DIR, "store.bfmap")); x0, x1, z0, z1 = area; W, H = int((x1 - x0) * k), int((z1 - z0) * k); im = Image.new("RGB", (W, H), (18, 21, 26)); d = ImageDraw.Draw(im); P = lambda x, z: ((x - x0) * k, (z - z0) * k)
    for g in range(int(x0) // 4 * 4, int(x1) + 1, 4): d.line([P(g, z0), P(g, z1)], fill=(28, 32, 38) if g % 16 else (44, 50, 58))
    for g in range(int(z0) // 4 * 4, int(z1) + 1, 4): d.line([P(x0, g), P(x1, g)], fill=(28, 32, 38) if g % 16 else (44, 50, 58))
    def poly(c, h, yaw, **kw): R = rot_yaw(yaw); d.polygon([P(*((R @ np.array([a * h[0], 0, b * h[2]])) + c)[[0, 2]]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], **kw)
    C = m["col"]; order = np.argsort(C["c"][:, 1] + C["h"][:, 1])
    for i in order:
        c = C[i]; top = c["c"][1] + c["h"][1]; bot = c["c"][1] - c["h"][1]
        if top <= .02: poly(c["c"], c["h"], c["yaw"], fill=(30, 34, 40)); continue
        if bot > 2.2: continue
        if c["flags"] == MOVE: poly(c["c"], c["h"], c["yaw"], outline=(150, 60, 60)); continue
        f = SURF.get(int(c["surface"]), (128, 128, 128)); t = .55 if c["flags"] & LOW else (.35 if top < .5 else 1.0); poly(c["c"], c["h"], c["yaw"], fill=tuple(int(v * t) for v in f), outline=(200, 205, 210) if top > 1.4 else (90, 96, 104))
    f1, f2 = font(max(10, int(k * .8))), font(max(12, int(k * 1.7)))
    for q in m["mark"]:
        kind = q["kind"].decode(); x, y, z = q["pos"]; nm = q["name"].decode(); px, pz = P(x, z)
        if not (0 <= px < W and 0 <= pz < H): continue
        if kind == "zone":
            a, b = q["a"], q["b"]; d.rectangle([P(x - a, z - b), P(x + a, z + b)], outline=(70, 90, 80)); 
            if a * b > 30: d.text((px, pz - k), nm, font=f2, fill=(110, 190, 160), anchor="mm")
            continue
        if kind == "leak": d.rectangle([P(x - q["a"], z - q["b"]), P(x + q["a"], z + q["b"])], outline=(80, 150, 230)); continue
        if kind in SHOP: d.ellipse([px - k * .6, pz - k * .6, px + k * .6, pz + k * .6], fill=(242, 118, 46)); d.text((px, pz + k), nm or kind, font=f1, fill=(255, 190, 130), anchor="mt"); continue
        if kind == "cover" and not covers: continue
        col = MARK.get(kind, (200, 200, 200)); r = k * (.18 if kind in ("cover", "patrol") else .35); d.ellipse([px - r, pz - r, px + r, pz + r], fill=col)
        if kind in ("enemy_spawn", "player_spawn", "camera", "sniper_nest", "breaker", "cover", "dog_spawn"): d.line([px, pz, px - math.sin(q["yaw"]) * k * .8, pz - math.cos(q["yaw"]) * k * .8], fill=col, width=max(1, k // 9))
        if kind in ("camera", "breaker") or names: d.text((px + k * .4, pz), nm, font=f1, fill=col, anchor="lm")
    out = out or os.path.join(PREVIEW, "plan.png"); os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out); print(out, im.size)
# ---------------------------------------------------------------- the plan for people
AREAS = {"Electronics": (-37.4, -25.4), "Home & Living": (0, -22.8), "Garden & Outdoor": (31.4, -20.2), "Garden Yard": (52.9, -21.6), "Toys": (-36, -3.6), "Auto Center": (-57.0, -5.2), "Plaza": (0, 9.0), "Apparel": (35.4, 7.2), "Grocery": (-34.8, 20.0), "Checkout": (0, 23.7), "Pharmacy": (35.4, 18.9),
         "Loading Dock": (1.0, -39.4), "Front Walk": (0, 36.4), "Parking Lot": (0, 57.5), "Driveway": (-57.2, 36.4), "Side Alley": (54.4, -4.4), "Garden Road": (61.6, -13.2), "Trash Yard": (54.8, 24.4), "Staff Yard": (-37.6, -38.9), "Back Yard": (31.0, -46.2), "Service Hall": (-37.5, -34.2)}
def nice(n): w = n.replace("_", " ").split(); w[-1] = dict(w="west", e="east", n="north", s="south", c="center", sw="corner").get(w[-1], w[-1]); return " ".join(w).capitalize()
def guide(out=None):
    import build, minimap
    s = build.full(False); K, O = 20, 2; X0, Z0, X1, Z1 = minimap.WORLD; W, H, B = int((X1 - X0) * K), int((Z1 - Z0) * K), 280; bg = (13, 16, 18)
    base = Image.new("RGB", (W, H + B), bg); pic = minimap.draw(s).resize((W, H), Image.LANCZOS); base.paste(pic, (0, 0), pic); over = Image.new("RGBA", (W * O, (H + B) * O), bg + (0,)); d = ImageDraw.Draw(over); P = lambda x, z: ((x - X0) * K * O, (z - Z0) * K * O); m_ = K * O; fonts, taken = {}, []
    def f(px, wt=500):
        if (px, wt) not in fonts:
            q = ImageFont.truetype(FONT, px * O) if os.path.exists(FONT) else font(px * O)
            try: q.set_variation_by_axes([14, wt])
            except Exception: pass
            fonts[px, wt] = q
        return fonts[px, wt]
    def text(px, py, t, size, col, wt=500, place=True, off=.55, fixed=None):
        """Writes next to a point, on the side where the least is covered."""
        q = f(size, wt); lines = t.split("\n"); w = max(d.textlength(l, q) for l in lines); h = size * O * 1.16 * len(lines); r = off * m_
        c = [fixed] if fixed else [(px + r, py - h / 2), (px - r - w, py - h / 2), (px - w / 2, py - r - h), (px - w / 2, py + r), (px + r * .7, py + r * .5), (px + r * .7, py - r * .5 - h), (px - r * .7 - w, py + r * .5), (px - r * .7 - w, py - r * .5 - h)]
        def cost(k, a): x, y = a; return k * 260 + sum(max(0, min(x + w, g[2]) - max(x, g[0])) * max(0, min(y + h, g[3]) - max(y, g[1])) for g in taken) * 3 + (1e6 if x < 8 or y < 8 or x + w > W * O - 8 or y + h > H * O - 8 and place else 0)
        x, y = min(enumerate(c), key=lambda a: cost(*a))[1]; taken.append((x - 4, y - 2, x + w + 4, y + h + 2)); [d.text((x, y + i * size * O * 1.16), l, font=q, fill=col, stroke_width=3 * O // 2, stroke_fill=(10, 13, 15, 235)) for i, l in enumerate(lines)]
    M = {}; [M.setdefault(q["kind"], []).append(q) for q in s.markers]; dot = lambda x, y, r, col, line=(10, 13, 15, 255): d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=line, width=2 * O); seen = lambda q: X0 < q["pos"][0] < X1 and Z0 < q["pos"][2] < Z1; at = lambda q: P(q["pos"][0], q["pos"][2])
    RED, DOG, CAM, YEL, SHOPC, DOORC, SKY, GO, NEST, MED = (240, 84, 70), (198, 116, 226), (92, 204, 250), (255, 214, 64), (242, 118, 46), (244, 168, 116), (150, 205, 255), (96, 224, 132), (255, 96, 164), (120, 240, 190)
    for q in M["cover"]: x, y = at(q); d.line([x, y, x - math.sin(q["yaw"]) * .55 * m_, y - math.cos(q["yaw"]) * .55 * m_], fill=(104, 176, 150, 190), width=3); d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(104, 176, 150, 220))
    lid = {}; [lid.setdefault(q["name"], []).append(at(q)) for q in M["rope_spawn"]]
    for n, v in lid.items(): cx, cy = np.mean(v, 0); d.rectangle([cx - 3 * m_, cy - 1.5 * m_, cx + 3 * m_, cy + 1.5 * m_], outline=SKY + (230,), fill=SKY + (26,), width=2 * O)
    for q in M["camera"]:
        if not seen(q): continue
        x, y = at(q); a = q["yaw"]; e = .42; r = 3.4 * m_; d.polygon([(x, y)] + [(x - math.sin(a + k) * r, y - math.cos(a + k) * r) for k in np.linspace(-e, e, 9)], fill=CAM + (62,)); dot(x, y, .30 * m_, CAM)
    for (n, (tx, tz)) in AREAS.items(): x, y = P(tx, tz); q = f(30, 700); w = d.textlength(n, q); text(x, y, n, 30, (238, 240, 234, 255), 700, fixed=(x - w / 2, y - 30 * O * .58))
    for q in M["door"]: x, y = at(q); a = abs(math.cos(q["yaw"])) > .5; hw, hh = (q["a"] / 2 * m_, 8) if a else (8, q["a"] / 2 * m_); taken.append((x - hw, y - hh, x + hw, y + hh))
    for k in ("enemy_spawn", "dog_spawn"):
        for q in M[k]: x, y = at(q); taken.append((x - 16, y - 16, x + 16, y + 16))
    groups = {}; [groups.setdefault(q["name"], []).append(q) for q in M["enemy_spawn"]]
    for q in M["dog_spawn"]: x, y = at(q); dot(x, y, .26 * m_, DOG)
    for n, v in groups.items():
        for q in v: x, y = at(q); d.line([x, y, x - math.sin(q["yaw"]) * .95 * m_, y - math.cos(q["yaw"]) * .95 * m_], fill=RED, width=5); dot(x, y, .30 * m_, RED)
        cx, cy = np.mean([at(q) for q in v], 0); r = max(np.hypot(at(q)[0] - cx, at(q)[1] - cy) for q in v) / m_ + .4; text(cx, cy, f"{nice(n)}\nfrom wave {int(v[0]['a'])}", 15, RED, 600, off=min(r, 3.2))
    for q in M["drone_spawn"]: x, y = at(q); r = .42 * m_; d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=(132, 160, 255), outline=(10, 13, 15), width=3)
    for q in M["sniper_nest"]: x, y = at(q); r = .5 * m_; d.polygon([(x, y - r), (x + r * .9, y + r * .7), (x - r * .9, y + r * .7)], fill=NEST, outline=(10, 13, 15), width=3)
    for q in M["med_spawn"]: x, y = at(q); r = .34 * m_; d.rectangle([x - r, y - r * .36, x + r, y + r * .36], fill=MED); d.rectangle([x - r * .36, y - r, x + r * .36, y + r], fill=MED)
    for q in M["player_spawn"]: dot(*at(q), .30 * m_, GO)
    text(*P(0, 5.6), "Players start here", 16, GO, 650, off=.6)
    for k in SHOP:                                                                                                      # all dots first: a name must not run into the dot of the next machine
        for q in M.get(k, []): x, y = at(q); dot(x, y, .52 * m_, SHOPC); r = .56 * m_; taken.append((x - r, y - r, x + r, y + r)); taken.append((x - r, y - r, x + r, y + r))
    for k in SHOP:
        for q in M.get(k, []): x, y = at(q); text(x, y, q["name"] or k, 17, (255, 190, 132), 650, off=.8)
    for q in M["breaker"]: x, y = at(q); r = .55 * m_; d.rounded_rectangle([x - r, y - r, x + r, y + r], 6, fill=YEL, outline=(10, 13, 15), width=3); d.text((x, y), str(int(q["a"]) + 1), font=f(16, 800), fill=(20, 20, 16), anchor="mm"); text(x, y, "Breaker", 17, YEL, 650, off=.8)
    for n, v in lid.items(): cx, cy = np.mean(v, 0); t_ = "Skylight " + n.split("_")[1]; text(cx, cy, t_, 14, SKY, 550, fixed=(cx - d.textlength(t_, f(14, 550)) / 2, cy - 1.4 * m_))
    for q in M["door"]:
        if q["name"].startswith("inner"): continue
        x, y = at(q); t_ = nice(q["name"]); w = d.textlength(t_, f(15, 600)); out_ = -math.sin(q["yaw"]), -math.cos(q["yaw"])                      # written outside, in front of the door
        text(x, y, t_, 15, DOORC, 600, fixed=(x - w / 2, y + (.45 * m_ if out_[1] > 0 else -.45 * m_ - 15 * O * 1.16)) if abs(out_[1]) > .5 else (x + .45 * m_ if out_[0] > 0 else x - .45 * m_ - w, y - 15 * O * .58))
    for q in M["camera"]: seen(q) and text(*at(q), q["name"].replace("_", " "), 14, CAM, 550, off=.55)
    # legend
    y0 = (H + 18) * O; d.line([40, y0 - 8, W * O - 40, y0 - 8], fill=(70, 80, 84), width=2); d.text((60, y0 + 22), "Value Center, plan of the map", font=f(34, 750), fill=(238, 240, 234)); d.text((60, y0 + 104), "North is up, the back of the store. The camera of the title screen stands on the street south of the lot.", font=f(17), fill=(170, 178, 178))
    x = W * O - 60 - 20 * m_; d.line([x, y0 + 66, x + 20 * m_, y0 + 66], fill=(220, 224, 220), width=5); [d.line([x + k * m_, y0 + 54, x + k * m_, y0 + 78], fill=(220, 224, 220), width=4) for k in (0, 10, 20)]; [d.text((x + k * m_, y0 + 50), v, font=f(16), fill=(220, 224, 220), anchor="mb") for k, v in ((0, "0"), (10, "10 m"), (20, "20 m"))]
    L = [("dot", GO, "Player start"), ("bar", (232, 137, 74), "Door or roll-up bay (16)"), ("dot", RED, "Enemies come in here, line = where they look"), ("dot", DOG, "Dogs"), ("dia", (132, 160, 255), "Drones"), ("tri", NEST, "Place for a marksman"), ("dot", SHOPC, "Shop or machine"), ("sq", YEL, "Breaker, number = power circuit"), ("rect", SKY, "Skylight, ropes come down here"), ("plus", MED, "Medicine"), ("dot", CAM, "Camera of a preview picture"), ("tick", (104, 176, 150), "Cover, line = side it protects")]
    for i, (k, col, tx) in enumerate(L):
        x, y = 80 + (i % 4) * 1360, y0 + 200 + (i // 4) * 78; r = 16
        if k == "dot": dot(x, y, r, col)
        elif k == "bar": d.rectangle([x - 26, y - 7, x + 26, y + 7], fill=col)
        elif k == "dia": d.polygon([(x, y - 20), (x + 20, y), (x, y + 20), (x - 20, y)], fill=col)
        elif k == "tri": d.polygon([(x, y - 20), (x + 19, y + 15), (x - 19, y + 15)], fill=col)
        elif k == "sq": d.rounded_rectangle([x - 19, y - 19, x + 19, y + 19], 6, fill=col)
        elif k == "rect": d.rectangle([x - 26, y - 15, x + 26, y + 15], outline=col, width=5)
        elif k == "plus": d.rectangle([x - 16, y - 6, x + 16, y + 6], fill=col); d.rectangle([x - 6, y - 16, x + 6, y + 16], fill=col)
        else: d.line([x, y + 12, x, y - 16], fill=col, width=4); d.ellipse([x - 7, y + 5, x + 7, y + 19], fill=col)
        d.text((x + 48, y), tx, font=f(19), fill=(206, 212, 210), anchor="lm")
    over = over.resize((W, H + B), Image.LANCZOS); base.paste(over, (0, 0), over); out = out or os.path.join(PREVIEW, "plan.png"); os.makedirs(os.path.dirname(out), exist_ok=True); base.save(out, optimize=True); print(out, base.size)
if __name__ == "__main__":
    a = sys.argv[1:]; kw = {}
    if "--area" in a: i = a.index("--area"); kw["area"] = tuple(float(v) for v in a[i + 1:i + 5])
    if "--out" in a: kw["out"] = a[a.index("--out") + 1]
    if "--scale" in a: kw["k"] = int(a[a.index("--scale") + 1])
    draw(names="--names" in a, covers="--no-cover" not in a, **kw) if "area" in kw else guide(kw.get("out"))

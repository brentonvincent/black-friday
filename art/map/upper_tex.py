"""Images of the second level: what the security cameras see, papers and signs, OSB and vinyl floors, paint that has seen hands, boots and pallet jacks.
Run: ~/gen3d/.venv/bin/python art/map/upper_tex.py [names...]   ->  art/out/tex/arch_up_*.png and art/map/upper_atlas.json (name -> [x, y, w, h] pixels, natural width and height in meters)
Then: build/tools/bfcook art/out/tex data/tex arch_up_
The camera pictures are photographs of the real store, taken by the game itself: art/map/upper_cams.txt is the script (640 x 480), the folder with its pictures goes into CAMS."""
import json, math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from textures import TEX, save, srgb, fbm, noise, sm
CAMS = os.environ.get("CAMS", os.path.join(HERE, "upper_cams"))
ADW, MONO = "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf", "/usr/share/fonts/Adwaita/AdwaitaMono-Bold.ttf"
def font(px, weight=700, mono=False):
    f = ImageFont.truetype(MONO if mono else ADW, px)
    if not mono: f.set_variation_by_axes([32, weight])
    return f
# ---------------------------------------------------------------- the monitors
CELLS = ["c03_lanes", "c04_kiosk", "c02_entry", "c15_lot", "c07_grocery", "c06_toys", "c05_tv", "c17_home", "c09_guns", "c10_apparel", "c11_pharmacy", "c13_dock2", "c14_auto", "c21_catwalk", "c18_stock", "c16_alley", "c01_front", "nosignal", "noise", "menu"]
NAMES = dict(c03_lanes="CHECKOUT", c04_kiosk="PLAZA", c02_entry="ENTRANCE", c15_lot="LOT EAST", c07_grocery="GROCERY", c06_toys="TOYS", c05_tv="ELECTRONICS", c17_home="HOME", c09_guns="HUNTING", c10_apparel="APPAREL", c11_pharmacy="PHARMACY", c13_dock2="DOCK", c14_auto="AUTO CENTER", c21_catwalk="CATWALK W", c18_stock="STOCK ROOM", c16_alley="ALLEY", c01_front="FRONT DOORS")
def cctv():
    """4 x 5 pictures of 256 x 192, below them a strip of small displays and lamps."""
    S = np.zeros((1024, 1024, 3), np.float32); r = np.random.default_rng(3); W, H = 256, 192
    for k, n in enumerate(CELLS):
        x, y = k % 4 * W, k // 4 * H
        if n in NAMES:
            a = np.asarray(Image.open(os.path.join(CAMS, n + ".png")).convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255; g = a @ np.array([.3, .6, .1], np.float32); lo, hi = np.percentile(g, (2, 99.2)); g = np.clip((g - lo) / (hi - lo), 0, 1) ** .72; keep = (.55, .18, .75, 0)[k % 4]; c = a / np.maximum(a.max(2, keepdims=True), .02)
            tint = np.array(((.86, 1.0, .93), (.92, .98, 1.0), (1.0, .98, .92), (.80, 1.0, .86))[k % 4], np.float32); a = g[..., None] * (tint * (1 - keep) + c * keep); a = a * .92 + .035
        elif n == "nosignal": a = np.zeros((H, W, 3), np.float32) + np.array([.02, .05, .42], np.float32)
        elif n == "noise": a = np.repeat(r.random((H, W // 2)).astype(np.float32).repeat(2, 1)[..., None] ** 2.2, 3, 2) * .75; a[70:84] *= .3; a[120:123] = .8
        else: a = np.zeros((H, W, 3), np.float32) + .035
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); f = font(15, mono=True)
        def t(xy, s, c=(235, 240, 235), f=f): d.text((xy[0] + 1, xy[1] + 1), s, (0, 0, 0), f); d.text(xy, s, c, f)
        if n in NAMES: t((8, 5), f"CAM {k + 1:02d}"); t((8, H - 22), NAMES[n]); t((W - 82, H - 22), "05:00:00"); d.ellipse((W - 17, 9, W - 8, 18), fill=(235, 40, 30))
        elif n == "nosignal": g = font(26, mono=True); w = d.textlength("NO SIGNAL", g); d.text(((W - w) / 2, 80), "NO SIGNAL", (240, 240, 240), g); t((8, 5), "CAM 18")
        elif n == "menu":
            d.rectangle((0, 0, W, 24), fill=(14, 90, 74)); t((8, 4), "VALUE CENTER DVR")
            for q, (l, c) in enumerate((("22 CAMERAS", (220, 225, 220)), ("17 ONLINE", (90, 230, 120)), (" 5 OFFLINE", (240, 80, 60)), ("DISK 99% FULL", (245, 170, 40)), ("GUARDS ON DUTY 0", (240, 80, 60)), ("LAST TAPE 1998", (220, 225, 220)))): d.text((12, 34 + 25 * q), l, c, font(17, mono=True))
        a = np.asarray(im, np.float32) / 255
        if n != "menu": v, u = np.mgrid[0:H, 0:W]; a = a * (1 - .45 * (((u / W - .5) * 2) ** 4 + ((v / H - .5) * 2) ** 4)[..., None].clip(0, 1)) * (.93 + .07 * (v % 2))[..., None]
        S[y:y + H, x:x + W] = a
    im = Image.fromarray((np.clip(S, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); f = font(40, mono=True)
    for x, s, c in ((8, "05:00", (255, 60, 30)), (200, "CH 9", (70, 255, 110)), (360, "0.00", (70, 255, 110))): d.text((x, 966), s, c, f)
    for i in range(24): d.rectangle((520 + 20 * i, 970, 532 + 20 * i, 978), fill=((60, 255, 90), (60, 255, 90), (255, 170, 30), (12, 30, 14), (255, 40, 24))[int(r.integers(0, 5))]); d.rectangle((520 + 20 * i, 990, 532 + 20 * i, 998), fill=((60, 255, 90), (12, 30, 14), (60, 160, 255))[int(r.integers(0, 3))])
    im.save(os.path.join(TEX, "arch_up_cctv_e.png")); print("arch_up_cctv_e", im.size)
# ---------------------------------------------------------------- papers, boards and small signs
def papers():
    W, H = 2048, 2048; S = Image.new("RGBA", (W, H), (120, 118, 110, 255)); at = {}; pen = [4, 4, 0]; G, O, INK, PAPER = (14, 90, 74), (232, 118, 42), (34, 34, 36), (236, 234, 226)
    def put(n, im, w):                                      # w: natural width in meters
        if pen[0] + im.width + 4 > W: pen[0] = 4; pen[1] += pen[2] + 8; pen[2] = 0
        S.paste(im, (pen[0], pen[1])); S.paste(im.crop((0, 0, im.width, 1)).resize((im.width, 3)), (pen[0], pen[1] - 3)); S.paste(im.crop((0, im.height - 1, im.width, im.height)).resize((im.width, 3)), (pen[0], pen[1] + im.height)); at[n] = [pen[0], pen[1], im.width, im.height, w, round(w * im.height / im.width, 4)]; pen[0] += im.width + 8; pen[2] = max(pen[2], im.height); assert pen[1] + im.height < H, n
    def sheet(w, h, c=PAPER): im = Image.new("RGB", (w, h), c); return im, ImageDraw.Draw(im)
    def mid(d, w, y, s, px, c=INK, weight=700, mono=False): f = font(px, weight, mono); d.text(((w - d.textlength(s, f)) / 2, y), s, c, f)
    def hand(size, lines, c, px, tilt=0, bg=None):          # felt pen: heavy letters, leaning, uneven
        im = Image.new("RGBA", size, bg or (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(len(lines[0]))
        for i, l in enumerate(lines):
            x = px * .5
            for ch in l: f = font(px, 500); d.text((x, px * (.35 + 1.22 * i) + r.uniform(-.05, .05) * px), ch, c, f); x += d.textlength(ch, f) + r.uniform(-.02, .05) * px
        return im.transform(size, Image.AFFINE, (1, .16, -.10 * size[1], 0, 1, 0), Image.BICUBIC).rotate(tilt, Image.BICUBIC)
    # fire plan: the real plan of the store
    import layout
    s = layout.build(); w, h = 760, 560; im, d = sheet(w, h, (244, 243, 236)); d.rectangle((0, 0, w, 58), fill=(188, 24, 20)); mid(d, w, 9, "EVACUATION PLAN  ·  UPPER LEVEL", 30, (255, 255, 255), 800); k = 5.4; X = lambda x: 372 + x * k; Z = lambda z: 318 + z * k
    d.rectangle((X(-48), Z(-32), X(48), Z(32)), fill=(255, 255, 255)); d.rectangle((X(-20), Z(-46), X(22), Z(-32)), fill=(255, 255, 255)); d.rectangle((X(-64), Z(-10), X(-48), Z(12)), fill=(255, 255, 255))
    for c in s.colliders:
        if c["tag"] in ("floor", "roof", "clip", "deck", "step", "rail", "cage", "ladder") or c["c"][1] - c["h"][1] > 1.2 or c["c"][1] + c["h"][1] < 1 or abs(c["c"][0]) > 65 or not -47 < c["c"][2] < 33: continue
        a = c["yaw"]; q = [(c["c"][0] + math.cos(a) * i * c["h"][0] + math.sin(a) * j * c["h"][2], c["c"][2] - math.sin(a) * i * c["h"][0] + math.cos(a) * j * c["h"][2]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; wall = c["h"][1] > 1.4; d.polygon([(X(x), Z(z)) for x, z in q], fill=(60, 62, 64) if wall else (196, 198, 194))
    import upper as U
    for x0, x1, z0, z1, *_ in list(U.DECKS.values()) + [U.LOFT]: d.rectangle((X(x0), Z(z0), X(x1), Z(z1)), fill=(150, 205, 175), outline=G)
    for x, z in ((0, 30), ): d.ellipse((X(x) - 9, Z(z) - 9, X(x) + 9, Z(z) + 9), fill=(214, 30, 24)); d.text((X(x) + 14, Z(z) - 13), "YOU ARE HERE", (214, 30, 24), font(18, 850))
    for p in (((0, 27), (0, 12)), ((-3, 10.6), (-16, 10.6)), ((3, 10.6), (16, 10.6)), ((-19.1, 8), (-19.1, -28)), ((19.5, 8), (19.5, -28)), ((10.5, 31.2), (17, 31.2))): (a, b), (e, f_) = p; d.line((X(a), Z(b), X(e), Z(f_)), fill=(10, 130, 70), width=4); L = math.hypot(e - a, f_ - b); u, v = (e - a) / L, (f_ - b) / L; d.polygon([(X(e) + u * 10, Z(f_) + v * 10), (X(e) - v * 7, Z(f_) + u * 7), (X(e) + v * 7, Z(f_) - u * 7)], fill=(10, 130, 70))
    d.text((20, h - 40), "In case of fire: walk. In case of a sale: also walk.", INK, font(20, 650)); d.rectangle((0, 0, w - 1, h - 1), outline=(40, 40, 40), width=3); put("fire_plan", im, .62)
    # clock face that stopped at five
    n = 256; im, d = sheet(n, n, (244, 243, 238)); c = n / 2
    for i in range(60): a = math.tau * i / 60; r0 = c * (.80 if i % 5 else .74); d.line((c + math.sin(a) * r0, c - math.cos(a) * r0, c + math.sin(a) * c * .88, c - math.cos(a) * c * .88), fill=INK, width=2 if i % 5 else 6)
    f = font(30, 700); [d.text((c + math.sin(math.tau * i / 12) * c * .60, c - math.cos(math.tau * i / 12) * c * .60), str(i or 12), INK, f, anchor="mm") for i in range(12)]; mid(d, n, 78, "Value Center", 15, G); mid(d, n, 172, "QUARTZ", 11, (120, 120, 120))
    a = math.tau * 5 / 12; d.line((c - math.sin(a) * 14, c + math.cos(a) * 14, c + math.sin(a) * 62, c - math.cos(a) * 62), fill=(16, 16, 18), width=10); d.line((c, c + 18, c, c - 92), fill=(16, 16, 18), width=7); a = math.tau * 41 / 60; d.line((c - math.sin(a) * 24, c + math.cos(a) * 24, c + math.sin(a) * 96, c - math.cos(a) * 96), fill=(200, 30, 24), width=3); d.ellipse((c - 9, c - 9, c + 9, c + 9), fill=(16, 16, 18)); put("clock", im, .30)
    # calendar
    im, d = sheet(230, 300); d.rectangle((0, 0, 230, 62), fill=(190, 26, 20)); mid(d, 230, 10, "NOVEMBER", 32, (255, 255, 255), 850)
    for i in range(30): x, y = 12 + (i + 6) % 7 * 30, 76 + (i + 6) // 7 * 36; d.text((x + 4, y), str(i + 1), INK if i != 26 else (190, 26, 20), font(20, 600 if i != 26 else 900)); (i < 26) and i % 1 == 0 and d.line((x + 2, y + 24, x + 26, y + 2), fill=(60, 60, 160), width=2)
    d.ellipse((12 + (26 + 6) % 7 * 30 - 6, 76 + (26 + 6) // 7 * 36 - 6, 12 + (26 + 6) % 7 * 30 + 34, 76 + (26 + 6) // 7 * 36 + 30), outline=(190, 26, 20), width=4); put("calendar", im, .30)
    # rota: everybody called in sick
    im, d = sheet(330, 420); d.text((16, 12), "NIGHT SHIFT", INK, font(34, 850)); d.text((16, 52), "week 48  ·  security", (90, 90, 90), font(18, 500))
    for i, (a, b) in enumerate((("Mon", "Bob"), ("Tue", "Bob"), ("Wed", "Bob"), ("Thu", "Bob"), ("Fri", "Bob (sorry Bob)"), ("Sat", "?"), ("Sun", "closed"))): y = 92 + i * 44; d.rectangle((14, y, 316, y + 38), outline=(120, 120, 120), width=2); d.text((22, y + 7), a, INK, font(20, 700)); d.text((92, y + 7), b, (40, 50, 140) if i != 4 else (190, 26, 20), font(20, 600))
    put("rota", im, .21)
    # whiteboard
    w, h = 720, 460; im, d = sheet(w, h, (238, 240, 240)); im = im.convert("RGBA")
    for (x, y), size, l, c, px, tl in (((14, 4), (700, 90), ["BLACK FRIDAY PLAN"], (24, 24, 28, 255), 54, 0), ((26, 92), (460, 250), ["1. open doors", "2. step aside", "3. do NOT step back", "4. count the carts"], (20, 60, 150, 255), 34, 0), ((420, 270), (290, 110), ["who has the", "gate key??"], (200, 30, 24, 255), 34, 4), ((26, 356), (520, 90), ["days without a stampede:"], (24, 24, 28, 255), 32, 0), ((478, 320), (200, 140), ["0"], (200, 30, 24, 255), 88, -4)): q = hand(size, l, c, px, tl); im.alpha_composite(q, (x, y))
    d = ImageDraw.Draw(im); d.rectangle((470, 96, 700, 250), outline=(20, 60, 150), width=4); [d.line((490 + 34 * i, 108, 490 + 34 * i, 238), fill=(20, 60, 150), width=3) for i in range(1, 6)]; d.line((476, 172, 694, 172), fill=(200, 30, 24), width=5); d.polygon([(694, 172), (676, 162), (676, 182)], fill=(200, 30, 24)); a = np.asarray(im.convert("RGB"), np.float32); q = fbm(h, w, 3, 91, 5)[..., None]; im = Image.fromarray(np.clip(a - 16 * np.clip(q, 0, 1) - 6, 0, 255).astype(np.uint8)); put("whiteboard", im, 1.20)
    # pictures of people who ran too fast: enlarged stills of the cameras
    for k, (n, t) in enumerate((("c03_lanes", "HAVE YOU SEEN\nTHIS CART?"), ("c04_kiosk", "RETURNED IT\nTWICE"), ("c06_toys", "TOOK THE LAST\nBEAR"))):
        im, d = sheet(200, 250); p = os.path.join(CAMS, n + ".png")
        if os.path.exists(p): q = Image.open(p).convert("L"); u, v = ((120, 210), (20, 150), (90, 190))[k]; im.paste(Image.merge("RGB", [q.crop((u, v, u + 150, v + 130)).resize((176, 152), Image.BICUBIC)] * 3), (12, 12))
        d.multiline_text((100, 206), t, INK, font(21, 850), anchor="mm", align="center", spacing=4); put("still_%d" % k, im, .18)
    for n, t, c in (("note_a", ["feed", "the dog", "(not", "the robot)"], (250, 226, 92)), ("note_b", ["code", "4 5 6 7"], (250, 160, 170)), ("note_c", ["coffee is", "NOT", "evidence"], (150, 214, 240))): im = Image.new("RGBA", (150, 150), (*c, 255)); im.alpha_composite(hand((150, 150), t, (30, 30, 40, 255), 27, 2)); put(n, im.convert("RGB"), .076)
    # signs for the steel
    def plate(n, w, h, bg, fg, rows, wide, rim=None):
        im, d = sheet(w, h, bg); y = h * .5 - sum(px * 1.16 for _, px, _ in rows) / 2; [d.ellipse((x - 4, q - 4, x + 4, q + 4), fill=(90, 90, 88)) for x in (12, w - 12) for q in (12, h - 12)]; d.rectangle((3, 3, w - 4, h - 4), outline=rim or fg, width=4)
        for t, px, wt in rows: mid(d, w, y - px * .12, t, px, fg, wt); y += px * 1.16
        put(n, im, wide)
    plate("load", 380, 190, (240, 238, 230), INK, (("MAX. LOAD", 50, 900), ("3 PERSONS OR 1 TV", 34, 700)), .42); plate("mind_head", 420, 120, (240, 190, 30), (20, 20, 20), (("MIND YOUR HEAD", 46, 900),), .60); plate("ladder", 260, 330, (240, 190, 30), (20, 20, 20), (("ONE", 72, 900), ("PERSON", 52, 900), ("AT A TIME", 40, 900), ("both hands on the rungs", 19, 600)), .22)
    plate("security", 520, 120, G, (240, 240, 232), (("SECURITY OFFICE", 52, 850),), .72, O); plate("cctv_note", 330, 330, (240, 238, 230), INK, (("SMILE!", 70, 900), ("22 CAMERAS", 38, 800), ("ARE WATCHING YOU.", 28, 700), ("Nobody is watching", 25, 600), ("the cameras.", 25, 600)), .30); plate("keep_gate", 420, 120, (188, 24, 20), (250, 250, 245), (("KEEP CHAIN CLOSED", 40, 900),), .40)
    plate("keys", 300, 80, G, (240, 240, 232), (("KEYS", 48, 850),), .26, O); plate("lost", 380, 120, (240, 238, 230), INK, (("LOST & FOUND", 46, 900), ("mostly lost", 24, 600)), .44); plate("tag_ok", 120, 200, (60, 150, 70), (250, 250, 245), (("STEEL", 28, 900), ("CHECKED", 23, 900), ("03 / 98", 28, 900)), .07); plate("season", 420, 120, (240, 238, 230), INK, (("SEASONAL", 56, 900), ("holiday · do not open before july", 20, 600)), .56)
    for n, t in (("walk_w", "W"), ("walk_e", "E"), ("walk_c", "C"), ("walk_m", "M"), ("walk_l", "L")): plate(n, 110, 110, (240, 238, 230), INK, ((t, 84, 900),), .16)
    # keyboard, phone keys, binders, number strip of the lockers
    im, d = sheet(420, 150, (26, 26, 28)); r = np.random.default_rng(5)
    for j in range(5):
        x = 10
        while x < 396: k_ = 24 if j < 4 else (60 if x < 100 or x > 260 else 120); d.rounded_rectangle((x, 10 + j * 27, min(x + k_ - 4, 408), 32 + j * 27), 3, fill=(54, 54, 57)); x += k_
    put("keys_pc", im, .44)
    im, d = sheet(400, 240, (40, 40, 42)); x = 6
    for i in range(11): w_ = int(r.integers(26, 42)); c = [(20, 92, 76), (180, 40, 30), (30, 60, 130), (216, 214, 204), (30, 30, 32), (224, 120, 40)][int(r.integers(0, 6))]; d.rectangle((x, int(r.integers(2, 14)), x + w_ - 3, 240), fill=c); d.rectangle((x + 5, 60, x + w_ - 8, 150), fill=(238, 236, 228)); d.line((x + w_ // 2, 70, x + w_ // 2, 138), fill=INK, width=3); x += w_
    put("binders", im.crop((0, 0, x, 240)), .52)
    im, d = sheet(300, 40, (238, 236, 228)); [(d.rectangle((i * 60 + 2, 2, i * 60 + 57, 37), outline=INK, width=2), d.text((i * 60 + 30, 20), str(i + 1), INK, font(28, 850), anchor="mm")) for i in range(5)]; put("numbers", im, .40)
    im, d = sheet(260, 190, (238, 236, 228)); d.text((14, 10), "INCIDENT REPORT", INK, font(24, 850)); [d.line((14, 52 + 18 * i, 246 - (i * 37) % 60, 52 + 18 * i), fill=(120, 120, 130), width=3) for i in range(7)]; put("report", im, .21)
    plate("santa", 400, 236, (188, 24, 20), (250, 250, 245), (("PHOTO WITH SANTA", 38, 900), ("$14.99", 74, 900), ("smile not included", 24, 600)), .62, (232, 190, 60)); plate("safety", 420, 206, (240, 238, 230), INK, (("DAYS SINCE THE", 36, 850), ("LAST ACCIDENT", 36, 850), ("0", 84, 900)), .72, (30, 120, 60))
    plate("gallery", 470, 130, (240, 190, 30), (20, 20, 20), (("DOCK GALLERY", 50, 900), ("look before you lean", 26, 650)), .80); im, d = sheet(300, 206, (62, 66, 66)); r = np.random.default_rng(14)
    for i in range(3):
        for j in range(5): x, y = 12 + i * 96, 14 + j * 38; d.rectangle((x, y + 8, x + 84, y + 34), fill=(236, 232, 214) if r.random() < .84 else (40, 42, 42)); d.text((x + 6, y + 10), ("Bob", "Ann", "Joe", "Kim", "Sue", "Max", "Bob", "Pat", "Liz", "Bob", "Tom", "Eve", "Bob", "Ray", "Bob")[i * 5 + j], INK, font(15, 700)); d.line((x + 44, y + 21, x + 78, y + 21), fill=(190, 40, 30), width=2); d.rectangle((x - 2, y + 30, x + 86, y + 36), fill=(30, 32, 32))
    put("cards", im, .36); plate("lights_3b", 240, 100, (240, 238, 230), INK, (("LIGHTING 3B", 32, 850), ("mostly decorative", 19, 600)), .20)
    json.dump({"_size": [W, H], "_about": "name -> x, y, width, height in pixels of tex/arch_up_papers_a, natural width and height in meters. Made by upper_tex.py", **at}, open(os.path.join(HERE, "upper_atlas.json"), "w"), indent=1); a = np.asarray(S.convert("RGB"), np.float32) / 255; q = fbm(H, W, 9, 31, 6)[..., None]; a = a * (.97 - .10 * np.clip(q + .1, 0, 1)); save("arch_up_papers_a", a)
# ---------------------------------------------------------------- floors
def osb():
    """Strand board, one tile 2.44 x 2.44 m = two sheets of 1.22 m: thousands of flat strands, joints, screws, dust and the tracks of a pallet jack."""
    N = 1024; r = np.random.default_rng(8); px = N / 2.44; im = np.zeros((N, N, 3), np.uint8) + np.array([116, 84, 48], np.uint8); hgt = np.zeros((N, N), np.uint8)
    for i in range(17000):
        x, y = r.uniform(0, N, 2); L, w = r.uniform(.05, .13) * px, r.uniform(.006, .024) * px; a = r.normal(0, .55) + (math.pi / 2 if r.random() < .22 else 0); u, v = np.array([math.cos(a), math.sin(a)]) * L / 2, np.array([-math.sin(a), math.cos(a)]) * w / 2; q = np.array([(x, y)]) + np.array([u + v * r.uniform(.3, 1), u - v * r.uniform(.3, 1), -u - v, -u + v * r.uniform(.5, 1)]); t = r.beta(3, 2.2); c = np.array([196, 152, 96]) * (.50 + .62 * t) + r.normal(0, 7, 3); c = np.clip(c * np.array([1, 1 - .05 * r.random(), 1 - .16 * r.random()]), 0, 255); g = int(90 + 120 * r.random())
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                p = q + (ox, oy)
                if p[:, 0].max() < 0 or p[:, 0].min() > N or p[:, 1].max() < 0 or p[:, 1].min() > N: continue
                p = (p * 16).astype(np.int32); cv2.fillPoly(im, [p], tuple(float(z) for z in c), cv2.LINE_AA, 4); cv2.fillPoly(hgt, [p], g, cv2.LINE_AA, 4)
    a = im.astype(np.float32) / 255; v, u = np.mgrid[0:N, 0:N] / N; n = fbm(N, N, 3, 21, 7)
    joint = np.minimum.reduce([np.abs(((u + .5) % 1) - .5), np.abs(((v * 2 + .5) % 1) - .5) / 2]) * 2.44; gap = 1 - sm(.0015, .0045, joint); a *= (1 - .80 * gap)[..., None]
    sx = np.abs(((u * 8 + .5) % 1) - .5) / 8 * 2.44; ej = np.minimum(np.abs(np.abs(((v * 2 + .5) % 1) - .5) / 2 * 2.44 - .02), np.abs(np.abs((v * 2) % 1 - .5) / 2 * 2.44)); screw = 1 - sm(.0035, .0055, np.hypot(sx, ej)); a = a * (1 - .75 * screw[..., None])
    dust = np.clip(.42 + .5 * n + .25 * fbm(N, N, 9, 4, 5), 0, 1); a = a * (1 - .48 * dust[..., None]) + np.array([.52, .49, .44], np.float32) * (.48 * dust)[..., None] * .80; dark = np.clip(fbm(N, N, 6, 55, 6) * 1.5 - .32, 0, 1); a *= (1 - .42 * dark)[..., None]
    for x0, wob in ((.31, .012), (.47, .010)): tr = np.exp(-((u - x0 - wob * np.sin(v * math.tau)) * 2.44 / .035) ** 2) * (.5 + .5 * np.clip(fbm(N, N, 6, 77, 4) + .4, 0, 1)); a *= (1 - .30 * tr)[..., None]
    a = np.clip((a.mean(2, keepdims=True) + (a - a.mean(2, keepdims=True)) * .66) * np.array([.95, .955, .985], np.float32), 0, 1); save("arch_up_osb_a", a); hh = hgt.astype(np.float32) / 255 * .5 - gap * 1.2 - screw * .8; gx = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) * .9; gy = (np.roll(hh, -1, 0) - np.roll(hh, 1, 0)) * .9; nn = np.stack([-gx, gy, np.ones_like(gx)], 2); nn /= np.linalg.norm(nn, axis=2, keepdims=True); save("arch_up_osb_n", nn * .5 + .5)
def vct():
    """Vinyl tiles of a back office, 8 x 8 of 30.5 cm: chips of color, wax that is gone where people walk, black heel marks."""
    N = 1024; r = np.random.default_rng(12); K = 8; v, u = np.mgrid[0:N, 0:N] / N; i, j = (u * K).astype(int), (v * K).astype(int); tone = r.normal(1, .035, (K, K)); base = np.array([.60, .575, .52], np.float32); alt = np.array([.20, .30, .265], np.float32); green = np.zeros((K, K), bool); green[1::4, 1::4] = True; green[3::4, 3::4] = True
    a = np.where(green[j, i][..., None], alt, base) * tone[j, i][..., None].astype(np.float32); s1 = np.repeat(np.repeat(r.random((N // 4, N // 4)), 4, 0), 4, 1); sp = cv2.GaussianBlur((s1 > .90).astype(np.float32), (0, 0), 1.6); sp2 = cv2.GaussianBlur((s1 < .08).astype(np.float32), (0, 0), 1.6); a = a * (1 - .35 * sp[..., None]) + .12 * sp2[..., None]
    e = np.minimum(np.abs((u * K) % 1 - .5), .5), np.minimum(np.abs((v * K) % 1 - .5), .5); joint = np.maximum(*e); gap = sm(.488, .497, joint); a *= (1 - .62 * gap)[..., None]; dirt = np.clip(fbm(N, N, 5, 41, 7) * 1.0 + .14, 0, 1); a = a * (1 - .42 * dirt[..., None]) + np.array([.07, .06, .045]) * (.42 * dirt)[..., None]; heel = np.zeros((N, N), np.uint8)
    for _ in range(150):
        x, y = r.uniform(0, N, 2); q = r.uniform(0, math.tau); L = r.uniform(14, 70); b = r.uniform(-.5, .5); p = np.array([(x + math.cos(q + b * t) * L * t, y + math.sin(q + b * t) * L * t) for t in np.linspace(0, 1, 7)])
        for ox in (-N, 0, N):
            for oy in (-N, 0, N): cv2.polylines(heel, [((p + (ox, oy)) * 16).astype(np.int32)], False, float(r.uniform(60, 190)), int(r.integers(1, 5)), cv2.LINE_AA, 4)
    hm = cv2.GaussianBlur(heel, (0, 0), 1.1).astype(np.float32) / 255; a *= (1 - .55 * hm)[..., None]; save("arch_up_vct_a", srgb(np.clip(a, 0, 1) ** 1.55))
    rough = np.clip(.30 + .34 * np.clip(fbm(N, N, 4, 66, 6) + .35, 0, 1) + .25 * dirt + .3 * gap + .25 * hm, .2, .95); save("arch_up_vct_orm", np.stack([1 - .5 * gap, rough, np.zeros_like(rough)], 2))
# ---------------------------------------------------------------- paint on steel
def paint():
    """1 m of painted steel, 512 px: scratches along the bar, chips down to primer and steel with a brown rim, grease. Once in safety yellow, once in gray; the same map of roughness and metal for both."""
    N = 512; r = np.random.default_rng(31); chip = fbm(N, N, 26, 5, 5, .62) + .42 * fbm(N, N, 5, 9, 3); hard = sm(.39, .43, chip); rim = sm(.31, .39, chip) * (1 - hard); scr = np.zeros((N, N), np.uint8)
    for _ in range(190):
        x, y = r.uniform(0, N, 2); L = r.uniform(12, 120); a = r.normal(math.pi / 2, .16) if r.random() < .7 else r.uniform(0, math.pi); p = np.array([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)])
        for ox in (-N, 0, N):
            for oy in (-N, 0, N): cv2.line(scr, *[tuple(int(q) for q in z) for z in ((p + (ox, oy)) * 16)], float(r.uniform(70, 230)), 1, cv2.LINE_AA, 4)
    sc = np.clip(scr.astype(np.float32) / 255, 0, 1) * np.clip(.5 + 1.4 * fbm(N, N, 5, 71, 4), 0, 1); grease = np.clip(fbm(N, N, 5, 13, 6) * 1.5 + .05, 0, 1); drip = np.clip(fbm(N, N, 3, 19, 5, .6, 26) * 1.7 - .35, 0, 1)
    steel = np.array([.34, .335, .32]) * (.8 + .5 * np.clip(fbm(N, N, 20, 3, 4), -.5, 1))[..., None]; rust = np.array([.21, .085, .032])
    for n, c, rk in (("y", (.70, .385, .022), .75), ("g", (.150, .153, .157), .8)):
        a = np.broadcast_to(np.array(c), (N, N, 3)) * (.95 + .10 * fbm(N, N, 9, 88, 5))[..., None]; a = a * (1 - .50 * grease[..., None]) + np.array([.035, .030, .024]) * (.5 * grease)[..., None]; light = np.clip(np.array(c) * 1.25 + .05, 0, 1); a = a * (1 - .55 * sc[..., None]) + (light if n == "y" else np.array([.30, .30, .30])) * (.55 * sc)[..., None]
        a = a * (1 - .45 * drip[..., None] * rk) + rust * (.45 * drip * rk)[..., None]; a = a * (1 - rk * rim[..., None]) + rust * (rk * rim)[..., None]; a = a * (1 - hard[..., None]) + steel * hard[..., None]; save(f"arch_up_paint_{n}_a", srgb(np.clip(a, 0, 1)))
    rough = np.clip(.46 + .22 * grease + .25 * rim + .20 * drip - .10 * sc - .04 * hard, .2, .95); save("arch_up_paint_orm", np.stack([1 - .25 * rim, rough, .85 * hard + .25 * sc * hard], 2)); hh = -(hard * .55 + sc * .30) + .05 * fbm(N, N, 40, 2, 2); gx = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) * 1.3; gy = (np.roll(hh, -1, 0) - np.roll(hh, 1, 0)) * 1.3; nn = np.stack([-gx, gy, np.ones_like(gx)], 2); nn /= np.linalg.norm(nn, axis=2, keepdims=True); save("arch_up_paint_n", nn * .5 + .5)
# ---------------------------------------------------------------- paint from a can
STROKES = {                                                 # letters as strokes of one hand, x 0..1, y 0..1.4 from the top
    "A": [[(0, 1.4), (.45, 0), (.95, 1.42)], [(.16, .92), (.86, .88)]], "B": [[(.05, 1.4), (0, .02), (.62, .06), (.80, .34), (.55, .62), (.06, .68)], [(.55, .62), (.94, .92), (.72, 1.34), (0, 1.42)]], "C": [[(.95, .22), (.58, 0), (.14, .28), (.02, .82), (.28, 1.32), (.66, 1.40), (.98, 1.16)]],
    "D": [[(.02, 0), (.05, 1.4), (.56, 1.30), (.96, .80), (.76, .20), (0, .02)]], "E": [[(.90, .02), (.02, .04), (.04, 1.38), (.96, 1.36)], [(.04, .70), (.70, .66)]], "F": [[(.92, .02), (.02, .04), (.04, 1.46)], [(.04, .70), (.70, .66)]], "G": [[(.92, .20), (.55, 0), (.12, .30), (.02, .85), (.30, 1.36), (.80, 1.30), (.94, .84), (.56, .84)]],
    "H": [[(.02, 0), (.05, 1.42)], [(.90, -.02), (.92, 1.44)], [(.04, .74), (.92, .66)]], "I": [[(.30, 0), (.32, 1.42)]], "J": [[(.80, 0), (.78, 1.05), (.52, 1.40), (.10, 1.14)]], "K": [[(.02, 0), (.05, 1.42)], [(.90, .02), (.08, .80), (.96, 1.42)]], "L": [[(.05, 0), (.04, 1.36), (.92, 1.34)]], "M": [[(0, 1.42), (.10, .02), (.50, .84), (.92, 0), (1.02, 1.42)]],
    "N": [[(.02, 1.42), (.05, .02), (.88, 1.38), (.90, -.02)]], "O": [[(.52, 0), (.10, .26), (.02, .86), (.36, 1.40), (.80, 1.24), (.96, .60), (.72, .08), (.48, .02)]], "Q": [[(.52, 0), (.10, .26), (.02, .86), (.36, 1.40), (.80, 1.24), (.96, .60), (.72, .08), (.48, .02)], [(.56, .96), (1.04, 1.50)]], "P": [[(.05, 1.44), (0, .04), (.64, .04), (.90, .38), (.62, .76), (.04, .80)]], "R": [[(.05, 1.42), (0, .04), (.64, .04), (.86, .36), (.58, .70), (.04, .76)], [(.46, .74), (.96, 1.44)]],
    "S": [[(.90, .18), (.52, 0), (.12, .24), (.22, .58), (.74, .80), (.90, 1.10), (.58, 1.40), (.04, 1.22)]], "T": [[(-.02, .06), (.98, 0)], [(.48, .04), (.46, 1.44)]], "U": [[(.02, 0), (.05, .98), (.40, 1.40), (.82, 1.10), (.92, 0)]], "V": [[(0, 0), (.46, 1.40), (.94, -.02)]], "W": [[(-.04, 0), (.22, 1.38), (.50, .46), (.80, 1.40), (1.06, -.02)]], "Y": [[(0, 0), (.48, .70)], [(.98, -.02), (.40, 1.44)]],
    "5": [[(.88, .02), (.16, .06), (.10, .62), (.62, .56), (.92, .94), (.60, 1.40), (.04, 1.22)]], "0": [[(.52, 0), (.10, .26), (.02, .86), (.36, 1.40), (.80, 1.24), (.96, .60), (.72, .08), (.48, .02)]], "?": [[(.06, .28), (.40, 0), (.86, .22), (.76, .62), (.46, .84), (.44, 1.06)], [(.44, 1.36), (.45, 1.38)]], "!": [[(.30, 0), (.28, 1.0)], [(.28, 1.36), (.29, 1.38)]], ".": [[(.2, 1.36), (.21, 1.38)]]}
def tags():
    """Messages from a can and from a fat marker, cut out: a round nozzle that runs dry, mist, drips where the hand stood still."""
    W, H = 2048, 1024; col = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32); at = {}; r = np.random.default_rng(77); pen = [8, 8, 0]
    def smooth(p):                                          # a curve through all points (Catmull-Rom)
        p = [np.array(q, float) for q in p]; q = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; return [.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3) for i in range(1, len(q) - 2) for t in np.linspace(0, 1, 14, endpoint=False)] + [p[-1]]
    def put(n, w, h, wide, color, strokes, nib, spray=True, drips=6):
        """strokes: lists of points in pixels of a field w x h. nib: width of the line."""
        if pen[0] + w + 8 > W: pen[0] = 8; pen[1] += pen[2] + 8; pen[2] = 0
        assert pen[1] + h < H, n
        f = np.zeros((h, w), np.uint8); mist = np.zeros((h, w), np.uint8)
        for s in strokes:
            c = smooth(s) if len(s) > 2 else [np.array(s[0], float) + (np.array(s[1], float) - np.array(s[0], float)) * t for t in np.linspace(0, 1, 16)]; c = [p + r.normal(0, nib * .035, 2) for p in c]; k = nib * r.uniform(.90, 1.10)
            for i, (a, b) in enumerate(zip(c, c[1:])): e = 1 - .30 * (i / len(c)) if spray else 1; cv2.line(f, *[tuple(int(v * 16) for v in q) for q in (a, b)], 255, max(1, int(k * e)), cv2.LINE_AA, 4); spray and cv2.line(mist, *[tuple(int(v * 16) for v in q) for q in (a, b)], 255, max(1, int(k * 1.9)), cv2.LINE_AA, 4)
        a = cv2.GaussianBlur(f.astype(np.float32) / 255, (0, 0), nib * (.10 if spray else .05)); fine = r.random((h, w)).astype(np.float32); fine = cv2.GaussianBlur(fine, (0, 0), 1.0); fine = (fine - fine.mean()) / fine.std()
        if spray:
            m = cv2.GaussianBlur(mist.astype(np.float32) / 255, (0, 0), nib * .42); a = np.maximum(a, sm(1.45, 2.3, fine + m * 1.35) * (m > .08) * .85); ys, xs = np.nonzero(f > 200)
            for _ in range(drips if len(xs) else 0): i = int(r.integers(0, len(xs))); L = int(r.uniform(.06, .26) * h); x, y = int(xs[i]), int(ys[i]); cv2.line(a, (x, y), (x, min(h - 6, y + L)), 1.0, max(2, int(nib * .16)), cv2.LINE_AA); cv2.circle(a, (x, min(h - 6, y + L)), max(2, int(nib * .15)), 1.0, -1, cv2.LINE_AA)
        a = np.clip(a - (.35 if spray else .22) * np.clip(fbm(h, w, 6, int(r.integers(1, 999)), 5) + .10, 0, 1) * (fine > -.3), 0, 1); tone = 1 - .25 * np.clip(fbm(h, w, 5, 4, 4) + .2, 0, 1)
        Y, X = slice(pen[1], pen[1] + h), slice(pen[0], pen[0] + w); al[Y, X] = np.maximum(al[Y, X], a); col[Y, X] = np.array(color, np.float32) * tone[..., None]; at[n] = [pen[0], pen[1], w, h, wide, round(wide * h / w, 4)]; pen[0] += w + 8; pen[2] = max(pen[2], h)
    def word(text, x, y, px, lean=.10, jit=.05):
        out = []
        for ch in text:
            if ch == " ": x += px * .62; continue
            o = r.uniform(-jit, jit) * px; k = r.uniform(.94, 1.06); out += [[(x + (u + lean * (1.4 - v)) * px * .78 * k, y + o + v * px * k) for u, v in s] for s in STROKES[ch]]; x += px * (.42 if ch in "I!." else .98)
        return out
    WHITE, BLACK, RED, GREEN, YELL, BLUE = (.80, .79, .74), (.018, .018, .020), (.52, .022, .014), (.05, .30, .14), (.74, .46, .03), (.05, .16, .44)
    put("five", 700, 210, 1.75, BLACK, word("5 AM", 40, 24, 60) + word("FOREVER", 40, 116, 56) + [[(330, 150), (660, 142)]] * 0, 14); put("bob", 560, 210, 1.05, BLACK, word("BOB WAS", 26, 22, 56) + word("HERE", 130, 112, 58), 9, False)
    n = [];                                                 # the waves somebody counted
    for g in range(7):
        for i in range(4): n.append([(34 + g * 88 + i * 17, 30 + r.uniform(-6, 6)), (30 + g * 88 + i * 17, 124 + r.uniform(-8, 8))])
        g < 6 and n.append([(20 + g * 88, 104), (98 + g * 88, 48)])
    put("tally", 660, 170, .92, BLACK, n, 8, False)
    put("up", 270, 300, .78, YELL, word("UP", 30, 177, 73) + [[(135, 160), (136, 26)], [(72, 88), (135, 22), (201, 92)]], 15, True, 5)
    put("dogs", 700, 210, 1.55, RED, word("ONLY THE", 30, 20, 52) + word("DOGS KNOW", 30, 110, 56), 13)
    put("face", 300, 300, .85, (.62, .24, .03), [[(u * .75, v * .75) for u, v in q] for q in [[(200, 40), (70, 110), (44, 220), (110, 330), (220, 360), (330, 310), (362, 190), (300, 80), (196, 38)], [(120, 236), (160, 292), (220, 302), (284, 230)]] + [q for x in (136, 262) for q in ([(x + 22, 132), (x - 14, 128), (x - 12, 158), (x + 20, 170), (x + 18, 200), (x - 20, 194)], [(x + 2, 112), (x, 216)])]], 13, True, 7)
    put("jump", 420, 260, .80, BLACK, word("JUMP?", 30, 24, 66) + [[(210, 128), (208, 236)], [(160, 192), (208, 240), (262, 190)]], 14, True, 4)
    put("norefunds", 700, 220, 1.6, RED, word("NO REFUNDS", 24, 40, 60) + [[(20, 170), (240, 160), (460, 172), (670, 156)]], 14); put("liq", 420, 220, 1.0, BLACK, word("LIQ", 70, 30, 96), 20, True, 9)
    put("love", 560, 200, .70, BLUE, word("R + M", 30, 40, 74) if "+" in STROKES else word("R", 40, 40, 74) + word("M", 300, 40, 74) + [[(180, 96), (256, 92)], [(218, 58), (216, 132)], [(140, 176), (460, 168)]], 9, False)
    # stencils: straight letters with bridges, for the floor and the walls of the dock
    for k, t, w, wide, c in (("st_forklift", "LOOK DOWN", 570, 2.4, YELL), ("st_bay1", "BAY 1", 310, 1.5, WHITE), ("st_bay2", "BAY 2", 310, 1.5, WHITE), ("st_xmas", "XMAS", 290, 1.1, WHITE), ("st_oct", "HALLOWEEN", 570, 2.0, WHITE), ("st_old", "NEVER SOLD", 600, 2.1, WHITE)):
        h = 112; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); f = font(84, 900); L = d.textlength(t, f); x = (w - L) / 2; d.text((x, 8), t, 255, f)
        for ch in t: q = d.textlength(ch, f); d.rectangle((x + q / 2 - 3, 0, x + q / 2 + 3, h), fill=0) if ch in "OAUBDR0" else None; x += q
        a = cv2.GaussianBlur(np.asarray(im, np.float32) / 255, (0, 0), 1.6); a = np.clip(a - .9 * np.clip(fbm(h, w, 14, len(t), 5) * 1.6 - .05, 0, 1), 0, 1)
        if pen[0] + w + 8 > W: pen[0] = 8; pen[1] += pen[2] + 8; pen[2] = 0
        assert pen[1] + h < H, k
        Y, X = slice(pen[1], pen[1] + h), slice(pen[0], pen[0] + w); al[Y, X] = a; col[Y, X] = c; at[k] = [pen[0], pen[1], w, h, wide, round(wide * h / w, 4)]; pen[0] += w + 8; pen[2] = max(pen[2], h)
    for _ in range(6): m = al > .02; g = cv2.dilate(col, np.ones((9, 9))); col[~m] = g[~m]                             # color goes on beyond the edge, so that small sizes stay clean
    save("arch_up_tags_a", np.dstack([srgb(np.clip(col, 0, 1)), al])); json.dump({"_size": [W, H], "_about": "name -> x, y, width, height in pixels of tex/arch_up_tags_a, natural width and height in meters. Made by upper_tex.py", **at}, open(os.path.join(HERE, "upper_tags.json"), "w"), indent=1)
def scene():
    """The painted wall behind the chair of the store's Santa, 3.0 x 2.25 m: night, hills of snow, firs, a cottage with light in its windows. Painted by hand, cracked where it was folded."""
    W, H = 1024, 768; r = np.random.default_rng(24); v, u = np.mgrid[0:H, 0:W].astype(np.float32); v /= H; u /= W; sky = np.stack([.030 + .10 * v, .055 + .17 * v, .16 + .26 * v], 2); mx, my = .78, .20; d = np.hypot((u - mx) * W / H, v - my); a = sky + np.array([.55, .56, .46]) * np.exp(-(d / .16) ** 2)[..., None] * .45; a = np.where((d < .072)[..., None], np.array([.90, .86, .70]) * (1 - .12 * fbm(H, W, 9, 5, 4))[..., None], a)
    im = Image.fromarray((srgb(np.clip(a, 0, 1)) * 255).astype(np.uint8)); g = ImageDraw.Draw(im)
    for _ in range(150): x, y, s = r.uniform(0, W), r.uniform(0, H * .5), r.uniform(.8, 2.4); g.ellipse((x - s, y - s, x + s, y + s), fill=(236, 232, 206))
    hill = lambda x, b, h, k, o: b - h * (.5 + .5 * math.sin(x / W * math.tau * k + o)) - h * .25 * math.sin(x / W * math.tau * k * 2.7 + o * 3)
    for j, (b, h, k, o, c, n, hh) in enumerate(((470, 90, .8, 1.0, (92, 120, 160), 26, 46), (560, 80, 1.1, 2.6, (150, 176, 206), 17, 96), (690, 90, .7, 4.4, (222, 230, 238), 8, 190))):
        for i in range(n):                                  # firs stand on the edge of their hill
            x = (i + r.uniform(.1, .9)) * W / n; y = hill(x, b, h, k, o) + 8; s = hh * r.uniform(.7, 1.25)
            if j == 2 and 380 < x < 720: continue
            for q in range(4): w = s * (.13 + .085 * q); y1 = y - s * (1 - .25 * (q + 1)) - s * .02; y0 = y1 - s * .36; g.polygon([(x, y0), (x - w, y1), (x + w, y1)], fill=tuple(int(z * (.75 + .1 * q)) for z in ((22, 52, 56), (20, 66, 52), (16, 72, 46))[j])); g.line([(x - w * .1, y0 + s * .05), (x - w * .8, y1 - s * .02)], fill=(206, 220, 232), width=max(1, int(s * .035)))
        g.polygon([(x, hill(x, b, h, k, o)) for x in range(0, W + 8, 8)] + [(W, H), (0, H)], fill=c)
    x, y = 500, 640; g.rectangle((x, y - 96, x + 170, y + 10), fill=(108, 58, 34)); [g.line((x, y - 96 + 15 * i, x + 170, y - 96 + 15 * i), fill=(74, 38, 24), width=2) for i in range(8)]; g.polygon([(x - 26, y - 90), (x + 85, y - 172), (x + 196, y - 90)], fill=(232, 238, 244)); g.rectangle((x + 122, y - 184, x + 146, y - 126), fill=(96, 70, 62)); g.rectangle((x + 118, y - 190, x + 150, y - 180), fill=(236, 240, 246))
    for a0, b0 in ((x + 18, y - 72), (x + 112, y - 72)): g.rectangle((a0, b0, a0 + 40, b0 + 38), fill=(255, 206, 96)); g.line((a0 + 20, b0, a0 + 20, b0 + 38), fill=(92, 48, 28), width=4); g.line((a0, b0 + 19, a0 + 40, b0 + 19), fill=(92, 48, 28), width=4)
    g.rectangle((x + 68, y - 58, x + 100, y + 10), fill=(150, 26, 22)); g.ellipse((x + 90, y - 26, x + 95, y - 21), fill=(236, 200, 90)); f = font(66, 900); t_ = "SEASON'S SAVINGS"; w = g.textlength(t_, f); g.text(((W - w) / 2 + 3, 43), t_, (60, 8, 6), f); g.text(((W - w) / 2, 40), t_, (226, 46, 34), f, stroke_width=3, stroke_fill=(250, 246, 236))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255; brush = fbm(H, W, 40, 6, 3)[..., None]; a = a * (1 + .10 * brush); fold = np.minimum(np.abs(u - .333), np.abs(u - .667)) * W; crack = (1 - sm(1.5, 4.5, fold + 7 * np.clip(fbm(H, W, 30, 2, 4), 0, 1))); dirt = np.clip(fbm(H, W, 4, 66, 6) * 1.2 + .5 * sm(.86, 1.0, v), 0, 1)[..., None]; a = a * (1 - .30 * dirt) + np.array([.30, .27, .22]) * .10 * dirt; a = a * (1 - .55 * crack[..., None]) + np.array([.62, .60, .55]) * (.55 * crack)[..., None]; save("arch_up_scene_a", np.clip(a, 0, 1))
ALL = dict(scene=scene, cctv=cctv, papers=papers, osb=osb, vct=vct, paint=paint, tags=tags)
if __name__ == "__main__": [ALL[n]() for n in (sys.argv[1:] or ALL)]

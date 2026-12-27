"""Surface textures of the bigger props: cart metal, far wire mesh, torn banner cloth, kraft boxes, stretch film. Same environment as retail_tex.py:
  ~/gen3d/.venv/bin/python art/props/retail_tex_surf.py [zinc] [shelf] [tags] [wire] [banner] [box] [flyer]"""
import random
from retail_tex import *
def ridged(n, cells, seed, oct=4): return 1 - np.abs(fbm(n, cells, seed, oct) * 2 - 1)
def sharp(x, k=6): return np.clip((x - .5) * k + .5, 0, 1)

def rust_colors(n, seed):
    """Layered rust: bright orange dust on dark brown scale."""
    a = fbm(n, 10, seed, 6, .6); b = fbm(n, 48, seed + 5, 4, .6); c = np.zeros((n, n, 3), np.float32); c[:] = hx("#432718"); c = mix(c, hx("#6b3a1e"), smooth(a, .42, .62)); c = mix(c, hx("#935428"), smooth(b * .6 + a * .4, .58, .74) * .7); c = mix(c, hx("#24140d"), smooth(fbm(n, 30, seed + 9, 4), .56, .74) * .85); return c * (.86 + .28 * fbm(n, 160, seed + 3, 2))[..., None]

def zinc():
    """rt_zinc: plated cart wire and tube, handled for years, rust specks. rt_zrust: the same metal after winters outside. One tile = 0.5 m, 1024 px."""
    n = 1024; base = np.zeros((n, n, 3), np.float32); base[:] = hx("#b4b6b6"); sp = fbm(n, 9, 3, 5, .55); base *= (.80 + .34 * sp)[..., None]; scr = fbm(n, (220, 5), 8, 3, .6); base *= (.93 + .14 * scr)[..., None]
    patch = smooth(fbm(n, 7, 21, 4), .56, .72); fine = fbm(n, 90, 22, 3, .6); rust = np.clip(smooth(fine, .70, .78) * (.25 + patch) + smooth(fbm(n, 26, 23, 5, .62), .66, .72) * patch, 0, 1); halo = np.clip(wblur(rust, 4) * 1.8, 0, 1); a = mix(base, np.array(hx("#8d7f6c"), np.float32), halo * .55); a = mix(a, rust_colors(n, 40), rust)
    h = fbm(n, 120, 5, 3) * .02 + rust * (fbm(n, 200, 6, 2) * .09 + .03); r = .30 + .16 * sp + .14 * (scr - .5) + .1 * halo; r = r * (1 - rust) + .88 * rust; m = 1 - np.clip(rust * 1.1 + halo * .18, 0, 1)
    save("rt_zinc", a, normal(h, n / 500, strength=1.2), np.dstack([(1 - rust * .2) * 255, r * 255, m * 255]))
    c = rust_colors(n, 60); pits = smooth(fbm(n, 70, 64, 4, .6), .54, .70); scale = fbm(n, 24, 65, 5, .6); left = smooth(fbm(n, 8, 66, 5, .6), .60, .68) * smooth(fbm(n, 60, 67, 3), .34, .5); steel = np.zeros((n, n, 3), np.float32); steel[:] = hx("#77787a"); steel *= (.7 + .5 * fbm(n, 40, 68, 3))[..., None]
    a = mix(c * (1 - pits * .4)[..., None], steel, left); h = scale * .30 - pits * .28 + fbm(n, 220, 69, 2) * .07; h = h * (1 - left) + (.26 + fbm(n, 90, 70, 2) * .02) * left; r = .80 + .14 * (scale - .5); r = r * (1 - left) + .46 * left; m = .12 + .75 * left
    save("rt_zrust", a, normal(h, n / 500, strength=1.0), np.dstack([(1 - pits * .35) * 255, r * 255, m * 255]))

def shelf():
    """rt_shelf: powder-coated store shelving, twenty years in service. Layout in retail_names.py (SHELF_PX): two back panels, six boards, one clean band."""
    n = SHELF_PX; r = np.random.default_rng(417); base = np.array((198, 194, 183), np.float32); a = np.zeros((n, n, 3), np.float32); a[:] = base; ro = np.full((n, n), .40, np.float32); me = np.zeros((n, n), np.float32)
    a *= (.985 + .03 * fbm(n, 300, 1, 2))[..., None]; a *= (.965 + .07 * fbm(n, 5, 2, 3))[..., None]; ro += .10 * (fbm(n, 14, 3, 4) - .5)
    def stroke(w, h, items):                                  # soft anti-aliased marks on their own layer: items = (points, width px, strength)
        k = 4; m = np.zeros((h, w), np.float32)
        for pts, wd, st in items:
            t = np.zeros((h, w), np.uint8); cv2.polylines(t, [np.round(np.array(pts) * 16).astype(np.int32)], False, 255, max(1, int(round(wd))), cv2.LINE_AA, 4); m = np.maximum(m, t.astype(np.float32) / 255 * st)
        return m
    def scuffs(w, h, count, along, long, wide, st, seed):      # rubbed streaks, broken up by noise
        q = np.random.default_rng(seed); it = []
        for _ in range(count):
            x, y, l, t = q.uniform(0, w), q.uniform(0, h), q.uniform(*long), (math.pi / 2 if along else 0) + q.normal(0, .10 if along else .35); it.append(([(x, y), (x + math.cos(t) * l * .5 + q.normal(0, 1.5), y + math.sin(t) * l * .5), (x + math.cos(t) * l, y + math.sin(t) * l)], q.uniform(*wide), st * q.uniform(.25, 1)))
        return cv2.GaussianBlur(stroke(w, h, it), (0, 0), .9) * (.15 + .85 * smooth(fbm(w, 11, seed + 3, 4, .6, h), .36, .64))
    def layer(x, y, w, h, m, col, rough=None, metal=None):
        s = np.s_[y:y + h, x:x + w]; a[s] = mix(a[s], np.array(col, np.float32), m)
        if rough is not None: ro[s] = ro[s] * (1 - m) + rough * m
        if metal is not None: me[s] = np.maximum(me[s], m * metal)
    def chips(w, h, count, seed, front=False):
        q = np.random.default_rng(seed); m = np.zeros((h, w), np.uint8)
        for _ in range(count): x, y = q.uniform(0, w), (h - abs(q.normal(0, 9)) if front else q.uniform(0, h)); c = q.uniform(.7, 2.3) ** 1.2; cv2.fillPoly(m, [np.round(np.array([(x + math.cos(t) * c * q.uniform(.5, 1.5), y + math.sin(t) * c * q.uniform(.4, 1.1)) for t in np.linspace(0, 6.2, 8)]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        return m.astype(np.float32) / 255
    # --- boards: 1024 x 341 px = 1204 x 400 mm, front edge at the bottom
    W, H = n // 2, n // 6; mm = W / 1204
    for i in range(6):
        x0, y0 = (i % 2) * W, n - (i // 2 % 3 + 1) * H - (1 if i // 2 % 3 == 2 else 0); q = np.random.default_rng(50 + i); Y = (np.arange(H) + .5)[:, None] / H; X, YY = np.meshgrid(np.arange(W), np.arange(H)); sd = 100 + i * 17
        dust = np.repeat(smooth(1 - Y, .35, 1.0), W, 1) * (.35 + .65 * fbm(W, 9, sd, 4, .55, H)); layer(x0, y0, W, H, dust * .20, (122, 114, 99), .85)
        for _ in range(q.integers(3, 7)):                     # clean footprints where boxes stood in the dust
            w_, d_ = q.uniform(70, 230) * mm, q.uniform(50, 110) * mm; cx, cy = q.uniform(60, W - 60), q.uniform(.12, .55) * H; f = smooth(-np.maximum(np.abs(X - cx) - w_ / 2, np.abs(YY - cy) - d_ / 2), -1, 2); layer(x0, y0, W, H, f.astype(np.float32) * .16, (214, 210, 199), .36)
        layer(x0, y0, W, H, scuffs(W, H, 70, True, (30, 210), (1, 2.2), .24, sd + 1), (92, 89, 83), .5); layer(x0, y0, W, H, scuffs(W, H, 40, True, (30, 150), (1, 2), .40, sd + 2), (226, 223, 215), .26); layer(x0, y0, W, H, scuffs(W, H, 5, False, (40, 160), (1, 2), .20, sd + 3), (84, 80, 74), .5)
        edge = np.repeat(smooth(Y, .90, 1.0), W, 1) * (.3 + .7 * smooth(fbm(W, (3, 60), sd + 4, 4, .6, H), .35, .65)); layer(x0, y0, W, H, edge * .42, (120, 116, 108), .34)
        for _ in range(q.integers(2, 5)):                     # rings of cans and jars, some rusty
            R = q.uniform(33, 42) * mm; cx, cy = q.uniform(40, W - 40), q.uniform(.15, .92) * H; d = np.abs(np.hypot(X - cx, YY - cy) - R); ring = (smooth(-d, -2.2, -.2) * smooth(fbm(W, 13, int(q.integers(1e6)), 5, .7, H), .42, .64) + .30 * smooth(-np.abs(d - 2), -5, 0) * smooth(fbm(W, 10, int(q.integers(1e6)), 4, .6, H), .45, .7)).clip(0, 1); rusty = q.random() < .55; layer(x0, y0, W, H, ring.astype(np.float32) * q.uniform(.18, .46), (116, 68, 36) if rusty else (112, 108, 100), .7)
        if i in (1, 2, 5):                                    # something leaked and dried
            cx, cy, R = q.uniform(.2, .8) * W, q.uniform(.4, .75) * H, q.uniform(55, 95) * mm; t = np.arctan2(YY - cy, X - cx); g = R * (1 + .16 * np.sin(t * 3 + q.uniform(0, 6)) + .09 * np.sin(t * 7 + q.uniform(0, 6))); d = np.hypot(X - cx, (YY - cy) * 1.25) - g + 46 * (fbm(W, 16, sd + 8, 5, .6, H) - .5) + np.maximum(0, YY - cy) * .15; body = smooth(-d, -2, 9) * (.35 + .65 * fbm(W, 22, sd + 9, 4, .6, H)); rim = smooth(-np.abs(d + 2.5), -5, -.2) * smooth(fbm(W, 18, sd + 10, 4, .6, H), .30, .60); col = ((74, 40, 22), (138, 52, 30), (120, 86, 30))[i % 3]; layer(x0, y0, W, H, (body * .24 + rim * .30).astype(np.float32).clip(0, 1), col, .16)
        c = chips(W, H, 15, sd + 6, True); layer(x0, y0, W, H, np.clip(cv2.GaussianBlur(c, (0, 0), 2.6) * 1.4, 0, 1) * .40, (128, 84, 52), .7); layer(x0, y0, W, H, c * .75, (84, 70, 60), .6, .35)
    # --- back panels: 1024 x 1000 px = 1204 x 1950 mm, floor at the bottom
    W, H = n // 2, 1000; my = H / 1950
    for i in range(2):
        x0, y0 = i * W, 0; q = np.random.default_rng(80 + i); sd = 300 + i * 23; Y = np.arange(H)[:, None] / H; X, YY = np.meshgrid(np.arange(W), np.arange(H))
        layer(x0, y0, W, H, np.repeat(smooth(Y, .72, 1.0), W, 1) * (.3 + .7 * fbm(W, 12, sd, 4, .55, H)) * .30, (104, 95, 82), .75)
        for _ in range(26): cx, cy = q.uniform(0, W), q.uniform(0, H); sx, sy = q.uniform(26, 95), q.uniform(6, 22); layer(x0, y0, W, H, np.exp(-((X - cx) / sx) ** 2 - ((YY - cy) / sy) ** 2).astype(np.float32) * q.uniform(.04, .13), (90, 86, 80), .55)       # hands and boxes rubbing
        layer(x0, y0, W, H, scuffs(W, H, 70, False, (20, 160), (1, 2), .34, sd + 1), (96, 92, 85), .5); layer(x0, y0, W, H, scuffs(W, H, 30, True, (20, 120), (1, 1.6), .36, sd + 2), (224, 221, 212), .28)
        for _ in range(4):                                    # torn-off stickers: glue and a paper rest
            w_, h_ = q.uniform(34, 70), q.uniform(12, 20); cx, cy = q.uniform(60, W - 60), q.uniform(60, H - 60); d = np.maximum(np.abs(X - cx) - w_ / 2, np.abs(YY - cy) - h_ / 2); s_ = smooth(-d, -1, 1.5) * smooth(fbm(W, 60, int(q.integers(1e6)), 3, .6, H), .34, .56); layer(x0, y0, W, H, s_.astype(np.float32) * .30, (150, 126, 82), .8); layer(x0, y0, W, H, (s_ * smooth(X - cx + 22 * (fbm(W, 30, int(q.integers(1e6)), 3, .6, H) - .5), 2, 7)).astype(np.float32) * .85, (226, 224, 216), .85)
        for z in (.55, 1.02, 1.50) if i == 0 else (.62, 1.16, 1.62):                                               # splice rails between the panel sheets
            y = int(H - (z - .13) * 1000 * my); q_ = slice(y0 + y, y0 + y + 3); a[y0 + y - 2:y0 + y, x0:x0 + W] *= 1.06; a[q_, x0:x0 + W] *= .34; a[y0 + y + 3:y0 + y + 9, x0:x0 + W] *= .90; a[y0 + y + 9:y0 + y + 11, x0:x0 + W] *= 1.05
        c = chips(W, H, 16, sd + 6); layer(x0, y0, W, H, c * .7, (104, 92, 80), .6, .3)
    save("rt_shelf", a, None, cv2.resize(np.dstack([np.full((n, n), 255., np.float32), np.clip(ro, .08, .95) * 255, me * 255]).astype(np.float32), (n // 2, n // 2), interpolation=cv2.INTER_AREA))

def tags():
    """Price tags with the right name and price for every product on the shelves, and a band of empty price rail."""
    import zlib
    W, H = TAG_PX; k = 3; im = Image.new("RGB", (W * k, H * k), hx("#c9c6bc")); d = ImageDraw.Draw(im); F = {}
    def f(size, wght):
        if (size, wght) not in F: q = ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", "Adwaita Sans"], capture_output=True, text=True).stdout, int(size * k)); q.set_variation_by_axes([14, wght] if len(q.get_variation_axes()) > 1 else [wght]); F[size, wght] = q
        return F[size, wght]
    items = tag_list(); assert len(items) <= 110, len(items)
    for i, (pid, name, price) in enumerate(items):
        x, y, w, h = tag_cell(i); r = random.Random(zlib.crc32(pid.encode())); sale = pid in SALE; T = lambda a, b, t, q, col, anchor="la": d.text(((x + a) * k, (y + b) * k), t, font=q, fill=col, anchor=anchor)
        ink = "#191a1b"; d.rounded_rectangle((x * k, y * k, (x + w) * k - 1, (y + h) * k - 1), 5 * k, fill=hx("#e9722d" if sale else "#edebe3"), outline=hx("#9c4a1c" if sale else "#a5a298"), width=k)
        size = 17.0
        while f(size, 740).getlength(name) > (w - 16) * k: size -= .5
        T(8, 6, name, f(size, 740), ink); usd, cts = f"{price:.2f}".split("."); x1 = 8 + f(20, 760).getlength("$") / k + 1; bs = 43
        while x1 + (f(bs, 860).getlength(usd) + f(21, 800).getlength(cts)) / k + 2 > w - 75: bs -= 1
        big = f(bs, 860); T(8, 35, "$", f(20, 760), ink); T(x1, 78, usd, big, ink, "ls"); T(x1 + big.getlength(usd) / k + 2, 35, cts, f(21, 800), ink)
        bx, by, bw, bh = w - 66, 44, 58, 24; d.rectangle(((x + bx - 3) * k, (y + by - 3) * k, (x + bx + bw + 3) * k, (y + by + bh + 11) * k), fill=hx("#f3f1ea")); q = bx
        while q < bx + bw - 1:
            b = r.choice((.7, .7, 1.4, 2.1)); d.rectangle(((x + q) * k, (y + by) * k, (x + min(q + b, bx + bw)) * k - 1, (y + by + bh) * k), fill=hx(ink)); q += b + r.choice((.7, 1.4, 1.4, 2.1))
        T(bx + bw / 2, by + bh + 1.5, "".join(r.choice("0123456789") for _ in range(12)), f(7.5, 500), ink, "ma")
        if sale: d.rounded_rectangle(((x + bx - 3) * k, (y + 27) * k, (x + bx + bw + 3) * k, (y + 38.5) * k), 2 * k, fill=hx(ink)); T(bx + bw / 2, 32.7, "PRICE DROP", f(8.6, 800), "#f4efe3", "mm")
        else: T(bx + bw, 28, f"unit {max(price * r.uniform(2, 9), 1.0):.1f}\u00a2/oz" if i < 32 or pid in DRINKS or pid in ("petcan", "purrsuasion", "litter_ally") else "limit 1" if price > 30 else "each", f(8.6, 560), "#55564f", "ra")
    a = cv2.resize(np.array(im).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA); y0 = 960; band = np.arange(H - y0)[:, None]; s_ = np.interp(band, [0, 3, 6, 8, 52, 56, 60, 64], [.82, .95, 1.1, 1.0, .98, 1.08, .80, .74]); a[y0:] *= s_[..., None]
    g = fbm(W, (12, 24), 41, 5, .6, H); a *= (1 - .10 * g)[..., None]; r = np.random.default_rng(43); sc = np.zeros((H, W), np.uint8)
    for _ in range(420): x, y = r.integers(0, W), r.integers(0, H); t = r.normal(0, .35); l = r.integers(6, 60); cv2.line(sc, (int(x), int(y)), (int(x + l * math.cos(t)), int(y + l * math.sin(t))), int(r.integers(60, 200)), 1, cv2.LINE_AA)
    a = mix(a, (232, 229, 220), blur(sc.astype(np.float32) / 255, .5) * .5); gr = smooth(fbm(W, (128, 256), 47, 3, .6, H), .68, .88) * smooth(fbm(W, (6, 12), 48, 3, .5, H), .45, .7); a = mix(a, (92, 84, 72), gr * .4); save("rt_tags", a)

def wire():
    """rt_wire: cart basket seen from far away. One tile = 0.25 m; upright wires every 1/8, two cross wires. Alpha is cut out."""
    n = 512; k = n / 250.0; X, Y = np.meshgrid((np.arange(n) + .5) / k, (np.arange(n) + .5) / k); al = np.zeros((n, n), np.float32); nx = np.zeros_like(al); ny = np.zeros_like(al)
    def add(d, r, ax):
        nonlocal al
        on = np.abs(d) < r; al[on] = 1; (nx if ax == 0 else ny)[on] = np.clip(d[on] / r, -.95, .95); (ny if ax == 0 else nx)[on] = 0
    p = 250 / 8; add((X % p) - p / 2, 3.4, 0); add((Y % 125) - 62.5, 3.6, 1)
    a = np.zeros((n, n, 3), np.float32); a[:] = hx("#8f8f8d"); a *= (.8 + .4 * fbm(n, 8, 5, 4))[..., None]; a = mix(a, hx("#6d4a30"), smooth(fbm(n, 12, 9, 4), .58, .74) * .7); z = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, .05, 1)); N = np.dstack([(nx * .5 + .5) * 255, (-ny * .5 + .5) * 255, (z * .5 + .5) * 255]); save("rt_wire", a, N, np.dstack([np.full((n, n), 255.), np.full((n, n), 115.), np.full((n, n), 205.)]), alpha=al * 255)

def weave(n, count, seed):
    """Plain weave height 0..1, `count` threads across."""
    x = (np.arange(n) + .5) / n * count; X, Y = np.meshgrid(x, x); i, j = np.floor(X).astype(int), np.floor(Y).astype(int); fx, fy = X - i - .5, Y - j - .5; over = ((i + j) % 2) == 0; warp_ = np.sqrt(np.clip(1 - (fx * 2.1) ** 2, 0, 1)) * (.55 + .45 * np.cos(fy * math.pi)); weft = np.sqrt(np.clip(1 - (fy * 2.1) ** 2, 0, 1)) * (.55 + .45 * np.cos(fx * math.pi)); return np.where(over, np.maximum(warp_, weft * .5), np.maximum(weft, warp_ * .5))

def banner():
    """rt_banner: the cloth banner on the title screen cart (0.62 x 0.85 m), torn, washed out by rain, muddy at the bottom. 2048 x 2048, alpha cut out."""
    W, H = 1024, 1400
    html = f"""<html><body style='margin:0;width:{W}px;height:{H}px;background:#8a1518;position:relative;overflow:hidden;font-family:Noto Sans'>
<div style='position:absolute;left:0;top:0;width:100%;height:120px;background:#161414'></div>
<div style='position:absolute;left:0;top:22px;width:100%;text-align:center;color:#ece4d2;font:800 56px Noto Sans;letter-spacing:16px'>VALUE CENTER</div>
<svg style='position:absolute;left:0;top:0' width='{W}' height='{H}'>
<g font-family='Noto Sans' font-weight='900' text-anchor='middle'>
<text x='512' y='392' font-size='268' fill='#ece4d2' textLength='900' lengthAdjust='spacingAndGlyphs'>BLACK</text>
<text x='512' y='640' font-size='250' fill='#ece4d2' textLength='900' lengthAdjust='spacingAndGlyphs'>FRIDAY</text>
<rect x='62' y='690' width='900' height='14' fill='#ece4d2'/>
<text x='512' y='1040' font-size='400' fill='#f0a23a' textLength='900' lengthAdjust='spacingAndGlyphs'>SALE</text>
<rect x='62' y='1094' width='900' height='14' fill='#ece4d2'/>
<text x='512' y='1196' font-size='76' fill='#ece4d2' font-weight='800' textLength='880' lengthAdjust='spacingAndGlyphs'>ONE DAY ONLY. DOORS OPEN 5 AM.</text>
</g></svg></body></html>"""
    im = chromium(html, W, H, "banner.png"); n = 2048; art = cv2.resize(im, (n, n), interpolation=cv2.INTER_CUBIC); Y, X = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n, indexing="ij")
    lum = art.mean(2); ink = np.clip((lum - 60) / 110, 0, 1); wv = cv2.resize(weave(n, 340, 1).astype(np.float32), (n, n)); cr = fbm(n, 70, 3, 5, .68); fade = fbm(n, 5, 4, 5, .55); red = np.zeros((n, n, 3), np.float32); red[:] = hx("#5f1213")
    worn = smooth(cr * .65 + fade * .35 + (1 - wv) * .08, .535, .62); a = mix(art, red, ink * worn * .88)                         # cracked print shows the cloth
    a *= (.60 + .55 * fade)[..., None]; mud = np.clip(smooth(Y + (fbm(n, 9, 6, 5) - .5) * .45, .70, 1.02), 0, 1); a = mix(a, np.array(hx("#2c231b"), np.float32), mud * .72); st = smooth(fbm(n, 4, 12, 6, .6), .55, .66); ring = np.abs(np.gradient(wblur(st, 3))[0]) * 40; a *= (1 - st * .22 - np.clip(ring, 0, .25))[..., None]
    drip = smooth(fbm(n, (3, 60), 15, 4), .56, .74) * smooth(Y, .1, .9); a *= (1 - drip * .38)[..., None]; a *= (.76 + .34 * wv)[..., None]
    # torn outline: clean hem at the top, ragged sides, strips at the bottom, a long rip and holes
    e1 = fbm(n, (14, 14), 31, 6, .62); e2 = fbm(n, (7, 40), 33, 5, .6); left = .012 + .055 * smooth(Y, .15, 1) * e1 * 2; right = 1 - (.012 + .085 * smooth(Y, .3, 1) * fbm(n, 12, 35, 6, .62) * 2); bottom = .985 - .24 * e2 ** 1.2 * 1.25 - .05 * smooth(X, .55, 1.0)
    keep = (X > left) & (X < right) & (Y < bottom) & (Y > .004); rip = np.abs(X - (.70 + (fbm(n, (18, 2), 41, 5) - .5) * .11 - (1 - Y) * .06)); keep &= ~((rip < .020 * smooth(Y, .60, .98)) & (Y > .60)); rip2 = np.abs(X - (.27 + (fbm(n, (16, 2), 43, 5) - .5) * .12)); keep &= ~((rip2 < .013 * smooth(Y, .74, 1.0)) & (Y > .74))
    for cx, cy, r, s in ((.86, .47, .030, 51), (.17, .60, .018, 52), (.52, .83, .024, 53), (.90, .23, .012, 54)): q = np.hypot((X - cx) * .73, Y - cy) + (fbm(n, 26, s, 4) - .5) * .035; keep &= q > r
    al = keep.astype(np.float32); d = cv2.distanceTransform((al > 0).astype(np.uint8), cv2.DIST_L2, 5); fr = smooth(d, 0, 22); thread = (np.random.default_rng(3).random((n, 1)) * .6 + np.random.default_rng(4).random((1, n)) * .6); al = np.where((d < 7) & (thread > .78), 0, al); a *= (.62 + .38 * fr)[..., None]
    hem = (np.abs(Y - .035) < .0018) & ((X * 260 % 1) > .35); a[hem] = a[hem] * .5 + 70; h = wv * .16 + ink * (1 - worn) * .05 + cr * .1 - ((np.abs(Y - .035) < .003) * .5); r = np.clip(.86 - ink * (1 - worn) * .22 + mud * .05, 0, 1)
    save("rt_banner", a, normal(h, n / 620, strength=2.2), np.dstack([(.72 + .28 * wv) * 255, r * 255, np.zeros((n, n))]), alpha=al * 255)

def box():
    """rt_box: printed shipping cartons with tape, labels, dents and wear, 1 px = 1 mm."""
    n = BOX_PX; EV, BK, OR, RD = "#17614f", "#2a2522", "#c4551c", "#a02018"; ink, lab = [], []
    logo = lambda w, h, c: store_svg(f"store_logo(p, 0, 0, {w}, {h}, {c!r}, {c!r})", w, h)
    def T(x, y, t, s, c=BK, w=900, a="middle", fit=None, ex=""): f = f" textLength='{fit}' lengthAdjust='spacingAndGlyphs'" if fit else ""; return f"<text x='{x}' y='{y}' font-family='Noto Sans' font-weight='{w}' font-size='{s}' fill='{c}' text-anchor='{a}'{f} {ex}>{t}</text>"
    def put(L, d, f, body): x, y, w, h = BOXES[d][f]; L.append(f"<svg style='position:absolute;left:{x}px;top:{y}px' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>{body}</svg>")
    up = lambda x, y, s, c=BK: f"<g transform='translate({x} {y}) scale({s})' fill='{c}'><path d='M0 30L18 6L36 30H26V62H10V30ZM46 30L64 6L82 30H72V62H56V30Z'/><rect x='-4' y='70' width='90' height='7'/></g>"
    glass = lambda x, y, s, c=BK: f"<g transform='translate({x} {y}) scale({s})' fill='{c}'><path d='M4 0H48L42 34Q38 46 30 48V68H42V76H10V68H22V48Q14 46 10 34Z'/><path d='M30 0L22 14L32 22L24 34' fill='none' stroke='#fff' stroke-width='4'/></g>"
    dry = lambda x, y, s, c=BK: f"<g transform='translate({x} {y}) scale({s})' fill='{c}'><path d='M2 40Q6 8 40 8T78 40Q70 32 62 40Q52 32 40 40Q28 32 18 40Q10 32 2 40Z'/><path d='M38 36H43V66Q43 78 32 78Q22 78 22 68H27Q27 73 32 73Q38 73 38 66Z'/><path d='M14 4L10 -8M34 0L30 -12M54 0L50 -12M72 6L68 -6' stroke='{c}' stroke-width='4'/></g>"
    bars = lambda x, y, w, h, sd, c=BK: "".join(f"<rect x='{x + q:.1f}' y='{y}' width='{b}' height='{h}' fill='{c}'/>" for q, b in _bars(w, sd))
    def _bars(w, sd): r = np.random.default_rng(sd); q = 0; o = []
    def _bars(w, sd):
        r = np.random.default_rng(sd); q = 0.; o = []
        while q < w - 4: b = float(r.choice((1.4, 1.4, 2.8, 4.2))); o.append((q, b)); q += b + float(r.choice((1.4, 2.8, 4.2)))
        return o
    lg = logo(420, 110, EV); at = lambda svg, x, y: f"<g transform='translate({x} {y})'>{svg}</g>"
    # a1 house brand
    put(ink, "a1", "f", at(lg, 90, 92) + f"<rect x='0' y='300' width='600' height='62' fill='{EV}'/>" + T(300, 344, "WORTH THE TRIP.", 38, "#fff", 900, fit=420) + T(30, 46, "MADE FOR SHELVES 1 TO 14", 17, EV, 800, "start") + T(570, 46, "QTY 24", 26, EV, 900, "end"))
    put(ink, "a1", "s", up(52, 60, 1.35, EV) + dry(232, 78, 1.35, EV) + T(200, 236, "THIS SIDE UP", 34, EV) + T(200, 268, "The other side is down.", 17, EV, 600) + f"<rect x='0' y='300' width='400' height='62' fill='{EV}'/>" + T(200, 343, "KEEP DRY", 36, "#fff"))
    # a2 held stock for the big day
    st = "".join(f"<path d='M{x} 0h34l-40 44h-34z' fill='{OR}'/>" for x in range(-20, 700, 68))
    put(ink, "a2", "f", f"<svg width='600' height='44'>{st}</svg><svg y='356' width='600' height='44'>{st}</svg>" + T(300, 128, "DOORBUSTER", 78, BK, fit=520) + T(300, 210, "HOLD FOR FRIDAY", 60, OR, fit=520) + T(300, 262, "DO NOT OPEN BEFORE 5 AM", 30, BK, 800) + T(300, 304, "Yes, we can tell. The tape is dated.", 21, BK, 600))
    put(ink, "a2", "s", f"<svg width='400' height='44'>{st}</svg><svg y='356' width='400' height='44'>{st}</svg>" + T(200, 150, "DOOR", 92, BK, fit=330) + T(200, 236, "BUSTER", 92, BK, fit=330) + T(200, 300, "HOLD FOR FRIDAY", 32, OR, fit=330))
    # a3 fragile
    put(ink, "a3", "f", glass(40, 96, 2.2, RD) + T(370, 170, "FRAGILE", 96, RD, fit=390) + T(370, 220, "HANDLE LIKE IT IS YOURS", 27, BK, 800, fit=390) + T(370, 252, "(it is not yours)", 20, BK, 600) + up(196, 292, .85) + dry(320, 300, .85) + T(400, 344, "MAX STACK 4", 24, BK, 800, "start") + T(30, 40, "LOT 1127-B", 17, BK, 700, "start") + T(570, 40, "NET WT 11.4 KG / 25 LB", 17, BK, 700, "end"))
    put(ink, "a3", "s", glass(150, 60, 2.0, RD) + T(200, 278, "FRAGILE", 66, RD, fit=300) + T(200, 322, "CONTENTS HAVE FEELINGS", 21, BK, 800))
    # b1 energy drink case, b2 canned beans
    bolt = f"<path d='M46 0L0 74H30L16 132L74 48H40L58 0Z' fill='{OR}'/>"
    put(ink, "b1", "f", f"<g transform='translate(26 60) scale(1.1)'>{bolt}</g>" + T(270, 124, "RUSH HOUR", 66, BK, fit=310, ex="font-style='italic'") + T(270, 164, "ENERGY DRINK", 31, OR, fit=310) + T(270, 214, "24 CANS x 16 FL OZ (473 ML)", 20, BK, 700) + f"<rect y='244' width='450' height='30' fill='{OR}'/>" + T(225, 267, "NOW WITH LEGAL AMOUNTS OF CAFFEINE", 18, "#fff", 800))
    put(ink, "b1", "s", f"<g transform='translate(130 24) scale(1.2)'>{bolt}</g>" + T(175, 226, "RUSH HOUR", 48, BK, fit=270, ex="font-style='italic'") + f"<rect y='244' width='350' height='30' fill='{OR}'/>" + T(175, 267, "24 CANS", 19, "#fff", 800))
    put(ink, "b2", "f", f"<rect width='450' height='52' fill='{EV}'/>" + T(225, 38, "CANNED GOODS", 30, "#fff", fit=300) + T(225, 142, "HAS BEENS", 74, EV, fit=390) + T(225, 184, "Baked beans. Peaked in high school.", 20, BK, 600) + T(225, 246, "48 x 15 OZ", 42, BK) + T(225, 278, "ROTATE STOCK. ROTATE SHOULDERS.", 15, BK, 700))
    put(ink, "b2", "s", f"<rect width='350' height='52' fill='{EV}'/>" + T(174, 118, "HAS", 72, EV) + T(174, 190, "BEENS", 72, EV) + up(134, 214, .9))
    # c1 candy, c2 small parcel, c3 electronics
    put(ink, "c1", "f", T(175, 74, "GUMMY", 62, RD, fit=290) + T(175, 128, "LAWYERS", 56, RD, fit=290) + T(175, 160, "36 BAGS. ALL RIGHTS RESERVED.", 16, BK, 700) + f"<rect y='180' width='350' height='10' fill='{RD}'/>")
    put(ink, "c1", "s", T(125, 88, "36", 84, RD) + T(125, 126, "BAGS", 36, RD) + T(125, 156, "KEEP COOL. THEY ARE.", 14, BK, 700) + f"<rect y='180' width='250' height='10' fill='{RD}'/>")
    put(ink, "c2", "f", at(logo(230, 60, EV), 60, 30) + T(175, 150, "SHIPS FAST. ARRIVES EVENTUALLY.", 15, EV, 700)); put(ink, "c2", "s", up(62, 46, 1.4, EV))
    put(ink, "c3", "f", T(175, 86, "PARDON", 66, BK, fit=290) + T(175, 118, "noise cancelling earbuds", 20, BK, 600) + T(175, 160, "20 CT  /  SERIALIZED, WE COUNT THEM", 14, OR, 800)); put(ink, "c3", "s", glass(98, 26, 1.05) + T(125, 146, "20 CT", 30, BK) + T(125, 172, "ELECTRONICS", 18, OR, 800))
    # labels and tape
    def ship(x, y, s, sd, rot=0): return f"<g transform='translate({x} {y}) rotate({rot}) scale({s})'><rect width='150' height='100' fill='#e9e5da'/><rect x='4' y='4' width='142' height='92' fill='none' stroke='#222' stroke-width='1'/>" + T(9, 17, "FROM: VALUE CENTER DC 4", 7.4, "#1c1c1c", 700, "start") + T(9, 27, "TO: STORE 0117", 10.5, "#1c1c1c", 900, "start") + T(9, 37, "AISLE EVENTUALLY", 7.4, "#1c1c1c", 600, "start") + "<path d='M4 42H146M96 4V42' stroke='#222'/>" + T(121, 32, "D4", 24, "#1c1c1c") + bars(12, 48, 126, 32, sd, "#151515") + T(75, 91, f"1127 {sd:04d} 5500", 7.6, "#1c1c1c", 700) + "</g>"
    tape = lambda w, y, h, seed: "".join([f"<rect x='0' y='{y}' width='{w}' height='{h}' fill='#b48f5b' fill-opacity='.80'/>", f"<rect x='0' y='{y}' width='{w}' height='1.2' fill='#8d6c40'/><rect x='0' y='{y + h - 1.2}' width='{w}' height='1.2' fill='#8d6c40'/>"])
    vct = lambda w, y, h: f"<rect x='0' y='{y}' width='{w}' height='{h}' fill='#cfc7b2'/>" + "".join(T(x + 78, y + h * .68, "VALUE CENTER", 19, EV, 900) + f"<circle cx='{x + 166}' cy='{y + h / 2}' r='3.4' fill='{OR}'/>" for x in range(-60, w, 172))
    vt = lambda x, y, h, vc: f"<rect x='{x - 24}' y='{y}' width='48' height='{h}' fill='{'#cfc7b2' if vc else '#b48f5b'}' fill-opacity='{1 if vc else .80}'/>"
    for d, vc in (("a1", 1), ("a2", 1), ("a3", 0), ("b1", 0), ("b2", 0), ("c1", 0), ("c2", 1), ("c3", 0)):
        w, h = BOXES[d]["t"][2:]; put(lab, d, "t", (vct(w, h / 2 - 24, 48) if vc else tape(w, h / 2 - 24, 48, 1)) + (ship(w * .60, h * .08 if h > 300 else 8, 1.05 if w > 400 else .68, 1000 + ord(d[0]) * 7 + int(d[1])) if d in ("a1", "a3", "b1", "c2", "c3") else "")); w2, h2 = BOXES[d]["s"][2:]; put(lab, d, "s", vt(w2 / 2, 0, 62 if h2 > 250 else 40, vc) + vt(w2 / 2, h2 - (46 if h2 > 250 else 30), 50, vc))
    put(lab, "a2", "f", ship(438, 306, .74, 4417, -4)); put(lab, "b2", "f", ship(330, 196, .72, 2093, 2)); put(lab, "c1", "f", ""); put(lab, "a3", "f", f"<g transform='translate(18 318) rotate(-3)'><circle cx='30' cy='30' r='26' fill='#d6461f'/>" + T(30, 27, "NOT", 13, "#fff") + T(30, 42, "HEAVY", 12, "#fff") + "</g>")
    put(lab, "plain", "f", ship(250, 60, 1.15, 7731, 1.5) + vt(110, 0, 58, 0)); put(lab, "plain", "s", "")
    page = lambda L, bg: f"<html><body style='margin:0;background:{bg};width:{n}px;height:{n}px;position:relative;overflow:hidden'>{''.join(L)}</body></html>"
    I = chromium(page(ink, "#fff"), n, n, "box_ink.png") / 255.; LB = chromium(page(lab, "transparent"), n, n, "box_lab.png", transparent=True); la = LB[..., 3] / 255.
    # kraft board
    K = np.zeros((n, n, 3), np.float32); K[:] = hx("#ab8a64"); fib = fbm(n, (400, 90), 3, 3, .6); big = fbm(n, 7, 4, 5, .55); K *= (.80 + .22 * big + .16 * fib)[..., None]; g = np.random.default_rng(8).random((n, n)).astype(np.float32); g = blur(g, .7); K *= (1 - .55 * smooth(g, .66, .80) + .18 * smooth(1 - g, .68, .8))[..., None]
    H = np.zeros((n, n), np.float32); Y, X = np.meshgrid(np.arange(n) + .5, np.arange(n) + .5, indexing="ij"); H += .030 * np.sin(X * math.tau / 7.2); edge = np.zeros((n, n), np.float32); low = np.zeros_like(edge); crease = np.zeros_like(edge); r = np.random.default_rng(12)
    for d, b in BOXES.items():
        for f, q in b.items():
            if f == "size": continue
            x, y, w, h = q; S = np.s_[y:y + h, x:x + w]; xx, yy = X[S] - x, Y[S] - y; dd = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); edge[S] = np.exp(-dd / 5.0)
            if f in "fs" and d != "plain": low[S] = np.exp(-(h - yy) / 34.)
            for _ in range(3 if w > 300 else 2): cx, cy, rad = r.uniform(0, w), r.uniform(0, h), r.uniform(22, 60); H[S] += r.uniform(-2.0, .8) * np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2 * r.uniform(.5, 2)) / rad ** 2) ** 1.4)
            for _ in range(3): a, cx, cy, ln = r.uniform(0, math.pi), r.uniform(.05, .95) * w, r.uniform(.05, .95) * h, r.uniform(20, 90); u = (xx - cx) * math.cos(a) + (yy - cy) * math.sin(a); v = -(xx - cx) * math.sin(a) + (yy - cy) * math.cos(a) + 6 * np.sin(u / 23.); crease[S] = np.maximum(crease[S], np.exp(-(v / 1.6) ** 2) * (np.abs(u) < ln) * r.uniform(.3, 1))
            if f == "t": sm = np.exp(-((yy - h / 2) / 1.6) ** 2); H[S] -= sm * .9; K[S] *= (1 - .6 * sm)[..., None]
            if d == "plain" and f == "t": K[S] *= .72
    rub = smooth(fbm(n, 60, 21, 5, .62), .50, .66); ed = edge * (.35 + rub); a = K * (1 - (1 - I) * (.90 - .55 * smooth(fbm(n, 150, 31, 3), .60, .72))[..., None])                                             # printing with patchy ink
    a = mix(a, np.array(hx("#c9ac84"), np.float32), np.clip(ed * .75 + crease * .4, 0, .85)); a *= (1 - .32 * low * (.4 + big))[..., None]; stain = smooth(fbm(n, 6, 41, 6, .6), .52, .74); a *= (1 - .10 * stain)[..., None]
    t = la * (1 - .5 * smooth(ed, .5, .9)); a = mix(a, LB[..., :3] * (.90 + .1 * big)[..., None], t); hard = (la > .25).astype(np.float32); H += hard * .16 - crease * .55 + wblur(fbm(n, 100, 51, 3), 1) * .06 + ed * -.25
    tape_ = (la > .1) & (la < .95) | ((np.abs(LB[..., 0] - 0xcf) < 12) & (np.abs(LB[..., 2] - 0xb2) < 14) & (la > .9)); r_ = .88 - .07 * (1 - I.mean(2)) + .05 * (big - .5); r_ = np.where(tape_, .30 + .16 * rub, np.where(la > .9, .58, r_)); wr = tape_ * fbm(n, (30, 200), 61, 3) * .10; H += wr
    save("rt_box", a, normal(H, 1.0, strength=1.8), np.dstack([(1 - .25 * crease - .15 * edge) * 255, np.clip(r_, 0, 1) * 255, np.zeros((n, n))]))

def flyer():
    """rt_flyer: the big wet flyer on the title screen, 0.42 x 0.30 m, own layout."""
    W, H = 1400, 1000; EV = "#0E5A4A"
    lg = store_svg("store_logo(p, 0, 0, 470, 124, '#F3EEE2', '#F2762E')", 470, 124)
    html = f"""<html><body style='margin:0;width:{W}px;height:{H}px;background:#F3EEE2;position:relative;overflow:hidden'><svg width='{W}' height='{H}' font-family='Noto Sans' font-weight='900'>
<rect width='{W}' height='190' fill='{EV}'/><g transform='translate(48 32)'>{lg}</g><text x='1352' y='84' font-size='44' fill='#F3EEE2' text-anchor='end'>BLACK FRIDAY</text><text x='1352' y='142' font-size='40' fill='#F2762E' text-anchor='end'>DOORS OPEN 5 AM</text>
<rect y='190' width='{W}' height='600' fill='#c5181b'/><path d='M0 190h{W}v44L0 300z' fill='#a81215'/>
<text x='64' y='372' font-size='124' fill='#F3EEE2' textLength='330' lengthAdjust='spacingAndGlyphs'>UP TO</text>
<text x='50' y='742' font-size='500' fill='#F3EEE2' textLength='800' lengthAdjust='spacingAndGlyphs'>70%</text>
<text x='900' y='620' font-size='268' fill='#ffc23d' textLength='450' lengthAdjust='spacingAndGlyphs'>OFF</text><text x='906' y='700' font-size='46' fill='#F3EEE2' textLength='440' lengthAdjust='spacingAndGlyphs'>ALMOST EVERYTHING</text>
<text x='906' y='748' font-size='30' font-weight='700' fill='#F3EEE2'>Ask about the almost.</text>
<g font-weight='800' fill='#1d1c1a'><text x='56' y='850' font-size='42'>One day only. No rain checks. Bring a friend.</text><text x='56' y='902' font-size='30' font-weight='600'>Limit one television per human. Carts are not vehicles. Prices valid while the building is.</text><text x='56' y='948' font-size='26' font-weight='600' fill='#57534a'>Value Center, 1127 Frontage Road. Worth the trip.</text></g></svg></body></html>"""
    n = 1024; art = cv2.resize(chromium(html, W, H, "flyer.png"), (n, n), interpolation=cv2.INTER_AREA); Y, X = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n, indexing="ij"); ck = np.zeros((n, n), np.float32); h = np.zeros((n, n), np.float32)
    for a_, b, c, s in ((1, .02, .503, 1), (.03, 1, .505, -1), (1, .4, .96, 1), (.8, -1, .22, -1), (.5, 1, 1.12, 1)):
        v = a_ * X + b * Y - c + (fbm(n, 9, int(c * 100), 4) - .5) * .012; ck = np.maximum(ck, np.exp(-(v / .0022) ** 2)); h += s * np.exp(-np.abs(v) / .02) * 1.4
    wrk = fbm(n, 9, 5, 5, .55); h += wrk * 5; soak = smooth(fbm(n, 4, 9, 6, .58) + (Y - .5) * .25, .46, .56); worn = smooth(fbm(n, 90, 12, 3), .62, .72); a = mix(art, np.array(hx("#d8d0bf"), np.float32), np.clip(ck * .75 + ck * worn, 0, .9)); a *= (1 - .30 * soak)[..., None]; rim_ = np.abs(cv2.Laplacian(wblur(soak, 2), cv2.CV_32F)) * 14; a *= (1 - np.clip(rim_, 0, .22))[..., None]
    mud = smooth(fbm(n, 14, 17, 6, .62), .60, .72); a = mix(a, np.array(hx("#3a2f25"), np.float32), mud * .5); foot = np.zeros((n, n), np.float32)
    for i in range(9): v = (X - .62) * .9 + (Y - .60 - i * .028) * .35; u = -(X - .62) * .35 + (Y - .60 - i * .028) * .9; foot = np.maximum(foot, ((np.abs(u) < .008) & (np.abs(v + .02 * math.sin(i)) < .055 - .004 * abs(i - 4))).astype(np.float32))
    a *= (1 - .42 * blur(foot, 1.5) * smooth(fbm(n, 60, 23, 4), .40, .58))[..., None]; e = fbm(n, 40, 28, 4); d = np.minimum(np.minimum(X, 1 - X), np.minimum(Y, 1 - Y)); keep = (d > .002 + .006 * e) & (X + Y * .8 > .085 + .05 * e) & ~((np.abs(X - .83 - (e - .5) * .05) < .010 * smooth(1 - Y, .82, 1)) & (Y < .18))
    al = keep.astype(np.float32); dd = cv2.distanceTransform(al.astype(np.uint8), cv2.DIST_L2, 5); a = mix(np.array(hx("#cfc6b4"), np.float32)[None, None], a, smooth(dd, 1, 6)); save("rt_flyer", a, normal(h, 2.4, False, 1.0), np.dstack([np.full((n, n), 255.), (.62 - .22 * soak) * 255, np.zeros((n, n))]), alpha=al * 255)

if __name__ == "__main__":
    g = globals(); jobs = ["zinc", "shelf", "tags", "wire", "banner", "box", "flyer"]
    for w in sys.argv[1:] or jobs: g[w]()
    materials()

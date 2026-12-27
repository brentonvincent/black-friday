"""Contact sheets of everything the textures folder publishes, from the finished files in art/out/tex.
  ~/gen3d/.venv/bin/python art/textures/sheets.py [surfaces packages signs lot screens marks leaves]
Writes art/out/preview/textures/sheet_<name>.png. Nothing here is used by the game."""
import sys, json
from texlib import *
from PIL import ImageDraw, ImageFont, ImageFilter
from materials import M, ATLAS
import swatch
HERE = os.path.dirname(os.path.abspath(__file__)); PV = os.path.normpath(os.path.join(TEX, "..", "preview", "textures"))
BG, INK, DIM = (24, 25, 26), (240, 235, 224), (158, 160, 156)
def font(s, bold=True): return ImageFont.truetype("/usr/share/fonts/noto/NotoSans-%s.ttf" % ("Bold" if bold else "Regular"), s)
def tex(n): return Image.open(os.path.join(TEX, n + ".png"))
def layout(n): return json.load(open(os.path.join(HERE, n + "_atlas.json")))
def page(w, h, title, note):
    im = Image.new("RGB", (w, h), BG); d = ImageDraw.Draw(im); d.text((32, 22), title, font=font(38), fill=INK); d.text((34 + d.textlength(title, font=font(38)) + 22, 39), note, font=font(20, False), fill=DIM); return im, d
def save(im, n): os.makedirs(PV, exist_ok=True); p = os.path.join(PV, f"sheet_{n}.png"); im.save(p, optimize=True); print(p, im.size, os.path.getsize(p) // 1024, "KB", flush=True)
def fit(im, w, h): k = min(w / im.width, h / im.height); return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
def show(im, d, pic, x, y, w, h, bottom=False):
    """Pastes pic (kept in proportion) into the box, with a soft shadow."""
    q = fit(pic, w, h); px, py = x + (w - q.width) // 2, y + (h - q.height if bottom else (h - q.height) // 2); q = q.convert("RGBA"); al = q.getchannel("A"); sh = Image.new("L", (q.width + 40, q.height + 40)); sh.paste(al, (20, 20)); sh = sh.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * .55)); im.paste((0, 0, 0), (px - 17, py - 12), sh); im.paste(q, (px, py), al); return px, py, q.width, q.height
def surfaces():
    """One repeat pattern of 2 x 2 m (or 4 x 4 tiles for small ones) in low light, and a close look at full size."""
    names = [n for n, v in M.items() if v[5] and os.path.exists(os.path.join(TEX, ATLAS.get(n, n) + "_a.png")) and n not in ATLAS and n != "leaves"]; s, gap, lab, cols = 270, 14, 34, 4; cw = 2 * s + 4 + gap; rows = -(-len(names) // cols)
    im, d = page(cols * cw + 50, rows * (s + lab + gap) + 100, "Surfaces", f"{len(names)} repeating materials. Left: 3 x 3 repeats under a low lamp. Right: close up.")
    for i, n in enumerate(names):
        a, nr, o, al = swatch.load(n); ex = M[n][6]; ns = ex.get("normal_scale", 1)
        if al is not None and ex.get("mode") in ("blend", "glass", "mask"): y, x = np.indices(al.shape); g = al.shape[0] // 8; ck = np.where(((x // g) + (y // g)) % 2 == 0, .05, .16)[..., None].astype(np.float32); a = mix(ck, a, al)
        h, w = a.shape[:2]; k = min(max((.30 / max(float(lum(a).mean()), .02)) ** .5, .75), 2.6) * 1.5; sm = lambda q: cv2.resize(q, (s // 3, s // 3), interpolation=cv2.INTER_AREA); t = lambda q: np.tile(sm(q), (3, 3, 1)); c = min(s, h); cut = lambda q: q[h // 3:h // 3 + c, w // 3:w // 3 + c]
        low = [((-.62, .55, .30), (1.75, 1.52, 1.22)), ((.75, -.35, .38), (.44, .58, .84))]; one = swatch.view(swatch.lit(t(a), t(nr), t(o), 1, ns, low, (.075, .080, .090)), k); two = swatch.view(swatch.lit(cut(a), cut(nr), cut(o), 1, ns, low, (.075, .080, .090)), k); x, y = 25 + (i % cols) * cw, 90 + (i // cols) * (s + lab + gap)
        im.paste(Image.fromarray(one), (x, y + lab)); im.paste(Image.fromarray(two), (x + s + 4, y + lab)); d.text((x + 2, y + 4), n, font=font(19), fill=INK); d.text((x + 10 + d.textlength(n, font=font(19)), y + 7), f"{M[n][5]:g} m", font=font(15, False), fill=DIM)
    save(im, "surfaces")
def packages():
    J = layout("pkg"); A = tex("pkg_atlas_a").convert("RGB"); cw, ch = 300, 372; im, d = page(8 * cw + 60, 8 * ch + 110, "Packages", "64 invented products")
    for c in J["cells"]:
        x, y, w, h = c["rects"].get("front") or c["rects"]["label"]; sw, sh = c["size_m"][:2]; round_ = "label" in c["rects"]; asp = (sw / sh) if not round_ else 1.0; q = A.crop((round(x), round(y), round(x + w), round(y + h)))
        if round_: q = q.crop((round(w * .26), 0, round(w * .74), q.height)); asp = min(sw / sh * 1.0, 1.25)
        q = q.resize((round(512 * asp), 512), Image.LANCZOS)
        if round_: a = np.asarray(q, np.float32); u = np.linspace(-1, 1, a.shape[1]); k = np.clip(np.sqrt(1 - (u * .93) ** 2) * .85 + .22, 0, 1) + .22 * np.exp(-((u + .45) / .13) ** 2); s = np.interp(np.arcsin(np.linspace(-.97, .97, a.shape[1])) / 1.32, u, np.arange(a.shape[1])); q = Image.fromarray(np.clip(a[:, np.clip(s.round().astype(int), 0, a.shape[1] - 1)] * k[None, :, None], 0, 255).astype(np.uint8))
        X, Y = 30 + c["col"] * cw, 92 + c["row"] * ch; show(im, d, q, X + 10, Y, cw - 20, ch - 52, True); t = c["name"]; d.text((X + cw / 2 - d.textlength(t, font=font(17)) / 2, Y + ch - 44), t, font=font(17), fill=INK)
    save(im, "packages")
def on_ground(n, ground, k=1.0, panel=()):
    """A sheet with transparent parts laid on one of our own surfaces."""
    A = tex(n).convert("RGBA"); g = tex(ground).convert("RGB"); g = g.resize((A.width // 2, A.width // 2), Image.LANCZOS); B = Image.new("RGB", A.size); [B.paste(g, (x, y)) for x in range(0, A.width, g.width) for y in range(0, A.height, g.height)]
    if k != 1: B = B.point(lambda v: min(255, int(v * k)))
    [B.paste((206, 206, 200), (x, y, x + w, y + h)) for x, y, w, h in panel]; B.paste(A.convert("RGB"), (0, 0), A.getchannel("A")); return B      # panel = painted truck side
def signs():
    J = layout("sign"); n = sum(1 for k in J if k[0] != "_"); q = on_ground("sign_atlas_a", "metal_dark_a", 1.5).resize((2560, 2560), Image.LANCZOS); im, d = page(2620, 2680, "Signs, posters, tags and labels", f"{n} pieces, all drawn for Value Center"); im.paste(q, (30, 90)); save(im, "signs")
def lot():
    J = layout("lot"); n = sum(1 for k in J if k[0] != "_"); q = on_ground("lot_atlas_a", "asphalt_wet_a", 1.35, [J[k] for k in J if k.startswith("courier")]); im, d = page(2108, 2168, "Parking lot, auto bays and delivery truck", f"{n} pieces on our asphalt"); im.paste(q, (30, 90)); save(im, "lot")
def screens():
    N = [("tv_a", 16 / 9), ("tv_b", 16 / 9), ("tv_c", 16 / 9), ("tv_d", 16 / 9), ("register", 1.44), ("atm", 1.30), ("laptop", 1.50), ("kiosk", 1.55)]; im, d = page(1960, 1880, "Screens", "Four television pictures, the register, the cash machine, the laptop and the self checkout")
    for i, (n, a) in enumerate(N):
        q = tex(f"screen_{n}_e").convert("RGB"); w = 930; h = round(w / (16 / 9)) if i < 4 else 0
        if i < 4: q = q.resize((w, h), Image.LANCZOS); im.paste(q, (35 + (i % 2) * (w + 20), 100 + (i // 2) * (h + 20)))
        else: hh = 312; q = q.resize((round(hh * a), hh), Image.LANCZOS); x = 35 + sum(round(312 * N[j][1]) + 14 for j in range(4, i)); show(im, d, q, x, 1190, q.width, hh)
    save(im.crop((0, 0, 1960, 1545)), "screens")
def marks():
    im, d = page(2200, 1850, "Title and marks", "all lettering and emblems are our own"); T = tex("ui/logo_title").convert("RGBA")
    g = np.zeros((980, 2140, 3), np.float32); yy, xx = np.mgrid[0:980, 0:2140]; v = np.exp(-(((xx - 1070) / 900) ** 2 + ((yy - 470) / 520) ** 2)); g[:] = np.array((.020, .024, .030)); g += v[..., None] * np.array((.050, .043, .038)); im.paste(Image.fromarray((srgb(g) * 255 + .5).astype(np.uint8)), (30, 90)); q = fit(T, 1720, 960); im.paste(q, (30 + (2140 - q.width) // 2, 100), q.getchannel("A"))
    x = 30
    for n, w, c in (("logo_store", 980, (14, 90, 74)), ("emblem_player", 560, (52, 54, 55)), ("emblem_liq", 560, (52, 54, 55))): d.rectangle((x, 1100, x + w, 1700), fill=c); show(im, d, tex("ui/" + n), x + 50, 1140, w - 100, 520); d.text((x + 4, 1712), {"logo_store": "Store logo", "emblem_player": "Players' patch", "emblem_liq": "Liquidators' patch"}[n], font=font(20), fill=INK); x += w + 20
    save(im.crop((0, 0, 2200, 1770)), "marks")
def leaves(): q = on_ground("leaves_a", "drywall_a", .8).resize((1600, 1600), Image.LANCZOS); im, d = page(1660, 1720, "Plants and dry leaves", "drawn by our own generator"); im.paste(q, (30, 90)); save(im, "leaves")
if __name__ == "__main__":
    for n in sys.argv[1:] or ("surfaces", "packages", "signs", "lot", "screens", "marks", "leaves"): globals()[n]()

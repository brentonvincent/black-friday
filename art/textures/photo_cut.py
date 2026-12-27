"""Cuts the generated product photos out of their white studio background and stores them where the drawings look for them (art/textures/photo).
  ~/gen3d/.venv/bin/python art/textures/photo_cut.py <folder with name_seed.png> [names...]
Seven ways, chosen per picture in PICK: full = keep the whole photo (jpg), cut = objects on white: a saliency network finds the main thing (bowl, cat, camera), color finds everything that is not neutral background,
soft shadows stay out; heap = the main thing only; bowl = the same as cut plus a round bowl seen from above (white on white, so its rim is found as a circle); disc = only that bowl; glow = a lamp on a dark ground, as bright as it is opaque; fade = the whole photo, melting away around a point. All cut-outs get clean edges: the color of the background is taken out of half-covered pixels."""
import os, sys, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "photo"); NET = os.environ.get("BF_U2NET") or os.path.expanduser("~/.local/share/.u2net/u2net.onnx")
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(np.float32); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, None) ** (1 / 2.4) - .055).astype(np.float32); step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
#  name: (seed, way, options)
PICK = {
 "tv_a": (1, "full", {}), "tv_b": (1, "full", {}), "tv_c": (1, "full", {}), "tv_d": (1, "full", {}), "butter_cookies": (1, "full", {}), "frosted_squares": (1, "full", {}), "trail_mix": (1, "full", {}), "pretzels": (1, "full", {}), "popcorn": (1, "full", {}),
 "beans": (1, "disc", {}), "tomato_soup": (1, "bowl", dict(whole=34)), "chili": (1, "bowl", dict(whole=30, circle=(.484, .483, .328))), "bran_raisin": (1, "bowl", dict(whole=26, drop=[(.61, .04, .87, .285)])), "cheese_crackers": (21, "cut", dict(whole=20, net=0, hole=120, s0=.24, s1=.36, tint=0)), "cocoa_balls": (21, "cut", dict(net=0, floating=.74, hole=30, balls=(32, 46))), "granola_bars": (1, "heap", {}), "gummies": (1, "cut", dict(whole=18, net=0)), "honey_rings": (21, "bowl", {}), "oat_clusters": (1, "bowl", dict(whole=26)), "oatmeal": (1, "bowl", dict(whole=30, s0=.16, s1=.28, drop=[(.44, 0, 1, .32), (.82, .36, 1, .84), (.10, 0, .5, .37)])),
 "pancakes": (1, "heap", {}), "ridge_chips": (21, "cut", dict(net=0)), "toaster_pastry": (21, "heap", {}),
 "corn": (1, "full", {}), "peaches": (1, "cut", dict(net=0, whole=52)), "peanut_butter": (1, "cut", dict(crop=(0, 0, 1, .925), whole=34, drop=[(.80, .195, 1, .40)])), "salsa": (21, "cut", {}), "pickles": (21, "cut", {}), "lemon_bubbles": (1, "full", {}), "towels_lavender": (21, "heap", {}), "oil_splash": (1, "cut", {}), "dandelion": (1, "cut", dict(net=0, keep=[(.29, .175), (.40, .173), (.43, .161), (.50, .161), (.56, .175), (.66, .175), (.735, .20), (.735, .255), (.76, .268), (.815, .265), (.83, .40), (.80, .485), (.81, .63), (.745, .635), (.75, .84), (.67, .955), (.60, .92), (.60, 1), (.53, 1), (.45, .86), (.42, .79), (.33, .79), (.20, .80), (.10, .77), (.06, .66), (.035, .50), (.15, .495), (.18, .45), (.18, .40), (.195, .36), (.205, .31), (.235, .285), (.245, .255), (.31, .25)])), "tomato_plant": (1, "cut", dict(net=0, keep=[(.415, .165), (.43, .08), (.50, .03), (.55, 0), (.585, 0), (.60, .10), (.64, .06), (.72, 0), (.80, 0), (.86, .07), (.97, .12), (.97, .20), (.90, .215), (.90, .26), (.80, .275), (.80, .58), (.815, .70), (.76, .71), (.728, .76), (.716, .84), (.69, .946), (.456, .946), (.43, .87), (.402, .76), (.375, .70), (.24, .66), (.235, .58), (.04, .61), (.04, .50), (.09, .40), (.17, .41), (.17, .33), (.09, .38), (.08, .26), (.02, .25), (0, .20), (.15, .19), (.20, .22), (.27, .19), (.30, .14)])), "wood_blocks": (21, "heap", {}), "steak": (1, "full", {}), "bread": (1, "full", {}), "apples": (1, "full", {}),
 "dino_bones": (1, "heap", {}), "office_hero": (1, "heap", dict(add=[[(.53, .38), (.60, .418), (.68, .453), (.769, .493), (.822, .529), (.858, .582), (.884, .644), (.902, .716), (.908, .804), (.902, .893), (.893, 1), (.60, 1), (.56, .60)], [(.262, .80), (.250, .85), (.246, .92), (.252, 1), (.46, 1), (.46, .70), (.36, .70)]])), "toy_minivan": (1, "heap", dict(soft=[(.260, .722, .420, .775, 9)])), "slime": (21, "heap", {}), "dart_toy": (21, "heap", {}), "earbuds": (1, "heap", {}), "speaker": (1, "heap", {}), "gamepad": (1, "heap", dict(crop=(0, .47, 1, 1), wipe=[(.374, .590, .438, .645)])), "instant_camera": (21, "heap", {}), "router": (1, "heap", {}), "cable_salad": (1, "disc", dict(circle=(.512, .474, .258))), "laptop_cat": (1, "heap", {}), "blender": (1, "heap", dict(keep=[(.23, .13), (.66, .13), (.76, .20), (.76, .50), (.66, .57), (.66, .80), (.70, .89), (.69, .958), (.575, .958), (.55, .935), (.38, .935), (.35, .958), (.23, .958), (.23, .88), (.27, .80), (.28, .57), (.28, .30), (.24, .22)], wipe=[(.375, .620, .567, .650), (.428, .800, .478, .830), (.484, .800, .534, .830)])), "toothpaste": (1, "full", {}), "sheets": (1, "full", {}),
 "guilty_dog": (1, "heap", {}), "tabby_cat": (1, "cut", dict(net=0, s0=.10, s1=.20, close=10, hole=400000)), "gray_cat": (1, "heap", {}), "bulb": (1, "fade", dict(fade=(.50, .42, .27, .50))), "cart_race": (1, "full", dict(soft=[(.32, .455, .39, .53, -15), (.38, .43, .478, .545, -17), (.75, .26, .875, .355, -17), (.95, .30, 1, .39, -17), (.62, .01, .77, .17, -11), (.86, .01, 1, .24, -11)])), **{n: (1, "full", {}) for n in ("blue_sky", "wet_red_paint", "lawn", "light_trails", "plush_pile", "booth_dog_a", "booth_dog_b", "mag_fish", "mag_cake", "mag_chihuahua")},
        "mag_garden": (1, "full", dict(crop=(0, .146, 1, .908), wipe=[(0, 0, 1, .141, 1), (.065, 0, .30, .212, 1), (.735, 0, .955, .232, 1), (.855, .562, .905, .588)], paint=[(4, .80, (28, 64), [(.04, .42), (.07, .35), (.12, .325), (.335, .312), (.34, .36), (.22, .36), (.205, .40), (.21, .47), (.25, .50), (.30, .52), (.45, .56), (.61, .59), (.68, .68), (.70, .80), (.68, .86), (.56, .86), (.54, .80), (.30, .80), (.12, .80), (.10, .70), (.13, .645), (.03, .52)]), (4, .80, (28, 110), [(.505, .455), (.54, .46), (.60, .413), (.70, .400), (.72, .402), (.80, .448), (.90, .52), (.915, .545), (.912, .64), (.938, .652), (.94, .68), (.89, .712), (.75, .712), (.70, .63), (.65, .575), (.56, .535)])])),
}
_net = None
def salient(im):
    global _net
    if _net is None:
        import onnxruntime as ort; o = ort.SessionOptions(); o.intra_op_num_threads = 6; _net = ort.InferenceSession(NET, o, providers=["CPUExecutionProvider"])
    a = np.asarray(im.convert("RGB").resize((320, 320), Image.LANCZOS), np.float32); a = (a / max(a.max(), 1) - (.485, .456, .406)) / (.229, .224, .225); p = _net.run(None, {_net.get_inputs()[0].name: a.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]; p = (p - p.min()) / max(p.max() - p.min(), 1e-6); return cv2.resize(p, im.size, interpolation=cv2.INTER_CUBIC)
def guided(I, p, r, e):
    b = lambda x: cv2.boxFilter(x, -1, (r, r)); mi, mp = b(I), b(p); a = (b(I * p) - mi * mp) / (b(I * I) - mi * mi + e); return np.clip(b(a) * I + b(mp - a * mi), 0, 1)
def background(a):
    """Smooth studio backdrop, estimated from its brightest neutral parts and filled in below the objects."""
    l = a.mean(-1); sat = a.max(-1) - a.min(-1); w = ((sat < .07) & (l > np.percentile(l, 99) * .80)).astype(np.float32); w = ndi.binary_erosion(w > .5, iterations=5).astype(np.float32) + 1e-4; g = lambda x: cv2.GaussianBlur(x, (0, 0), 60); return np.stack([g(a[..., k] * w) / g(w) for k in range(3)], -1)
def fill(m, l, small=60, hole=300):
    """Drops specks and closes holes, unless a hole is as bright as the backdrop (then it is a real gap between things)."""
    m = m > .5; q, n = ndi.label(m); keep = np.concatenate([[False], np.asarray(ndi.sum(m, q, range(1, n + 1))) >= small]); m = keep[q]; h, n = ndi.label(~m)
    if not n: return m
    i = range(1, n + 1); size, med = np.asarray(ndi.sum(~m, h, i)), np.asarray(ndi.median(l, h, i)); rim = set(np.unique(np.concatenate([h[0], h[-1], h[:, 0], h[:, -1]]))); hole = np.array([False] + [(k not in rim) and (size[k - 1] < hole or (med[k - 1] < .90 and size[k - 1] < m.size * .03)) for k in i]); return m | hole[h]
def alpha(im, way, o):
    a = np.asarray(im.convert("RGB"), np.float32) / 255; bg = background(a); r = np.clip(a / np.maximum(bg, .2), 0, 1.2); l = r.mean(-1); hi = r.max(-1); chroma = hi - r.min(-1); sat = chroma / np.maximum(hi, .05); I = a.mean(-1)
    key = np.maximum(np.maximum(step(o.get("s0", .27), o.get("s1", .40), sat), step(.07, .15, chroma) * step(.74, .84, hi) * o.get("tint", 1)), step(.34, .22, l) if o.get("dark", 1) else 0)      # colored | pale but bright and tinted | nearly black. A soft shadow is none of these
    if o.get("floating"): key = np.maximum(key, step(o["floating"], o["floating"] - .25, l))                                     # nothing throws a shadow here, so every dark spot belongs to an object
    if o.get("close"): key = np.maximum(key, ndi.grey_closing(key, footprint=np.hypot(*np.mgrid[-o["close"]:o["close"] + 1, -o["close"]:o["close"] + 1]) <= o["close"]))
    for x0, y0, x1, y1 in o.get("drop", ()): key[int(y0 * key.shape[0]):int(y1 * key.shape[0]), int(x0 * key.shape[1]):int(x1 * key.shape[1])] = 0
    net = np.zeros_like(l)
    if way in ("cut", "heap") and o.get("net", 1):
        net = salient(im); net = guided(I, step(.35, .75, net), 21, 1e-4); m = net > .5
        if way == "heap": q, n = ndi.label(m); m = q == (1 + int(np.argmax(ndi.sum(m, q, range(1, n + 1))))) if n else m
        net = np.where(ndi.binary_dilation(m, iterations=4), net, 0)
    al = net if way == "heap" else np.maximum(net, np.where(fill(key, l, 60, o.get("hole", 300)), key, 0)); solid = fill(al, l, 90, o.get("hole", 450)); al = np.where(ndi.binary_erosion(solid, iterations=2), 1, np.where(ndi.binary_dilation(solid, iterations=2), al, 0)); al = np.clip(cv2.GaussianBlur(al.astype(np.float32), (0, 0), .7) * 1.35 - .30, 0, 1)
    for q in o.get("add", ()): m = np.zeros(l.shape, np.float32); cv2.fillPoly(m, [np.round(np.array(q) * (l.shape[1], l.shape[0]) * 16).astype(np.int32)], 1, cv2.LINE_AA, 4); al = np.maximum(al, step(.25, .75, guided(I, m, 17, 2e-5)))      # white cloth on white paper: outline drawn by hand, pulled onto the nearest edge
    if o.get("keep"): m = np.zeros(l.shape, np.float32); cv2.fillPoly(m, [np.round(np.array(o["keep"]) * (l.shape[1], l.shape[0]) * 16).astype(np.int32)], 1, cv2.LINE_AA, 4); al = al * m      # neighbors that touch the thing we want are left outside of this outline
    if o.get("balls"):                                                                                    # round pieces: only complete ones stay
        c = cv2.HoughCircles(cv2.GaussianBlur((a.mean(-1) * 255).astype(np.uint8), (0, 0), 1.5), cv2.HOUGH_GRADIENT, 1.2, o["balls"][0], param1=90, param2=22, minRadius=o["balls"][0], maxRadius=o["balls"][1])[0]; h, w = l.shape; m = np.zeros(l.shape, np.float32); Y, X = np.mgrid[0:h, 0:w]
        for x, y, r in c:
            if min(x, y, w - x, h - y) > r + 2 and al[int(y), int(x)] > .5: m = np.maximum(m, step(r + 1, r - 1, np.hypot(X - x, Y - y)))
        al = al * m
    if o.get("whole"): al = al * whole(al > .5, o["whole"])
    m = ndi.binary_opening(al > .5, iterations=2); q, n = ndi.label(m)                                                    # no hair lines, no crumbs
    if n: size = np.asarray(ndi.sum(m, q, range(1, n + 1))); ok = np.concatenate([[False], size >= (size.max() if o.get("one") else 110)]); al = al * ndi.binary_dilation(ok[q], iterations=4)
    if way == "bowl": al = np.maximum(al, disc(im, o)[2])
    return a, bg, al
def whole(m, r):
    """0 for every piece that the border of the photo cuts through, 1 elsewhere. Touching pieces are told apart by their shape; r = about half the size of the smallest piece, in pixels."""
    from skimage.feature import peak_local_max; from skimage.segmentation import watershed
    d = ndi.gaussian_filter(ndi.distance_transform_edt(np.pad(m, 1, mode="edge")).astype(np.float32)[1:-1, 1:-1], r * .12); pk = peak_local_max(d, min_distance=int(r), labels=ndi.label(m)[0], exclude_border=False); k = np.zeros(m.shape, np.int32); k[tuple(pk.T)] = np.arange(1, len(pk) + 1); q = watershed(-d, k, mask=m); rim = np.concatenate([q[:3].ravel(), q[-3:].ravel(), q[:, :3].ravel(), q[:, -3:].ravel()]); n = np.bincount(q.ravel()); bad = [i for i in np.unique(rim) if i and n[i] < m.size * .12]; print("   cut pieces removed:", len(bad), "of", len(pk)); return 1 - cv2.GaussianBlur(ndi.binary_dilation(np.isin(q, bad), iterations=2).astype(np.float32), (0, 0), .8) * 1.0
def disc(im, o={}):
    """A bowl or plate seen from above: finds its rim as a circle (or takes the given one: center x, y and radius as parts of the width)."""
    a = np.asarray(im.convert("RGB"), np.float32) / 255; g = cv2.GaussianBlur((a.mean(-1) * 255).astype(np.uint8), (0, 0), 2); h, w = g.shape
    if "circle" in o: cx, cy, r = (v * w for v in o["circle"])
    else:
        m = salient(im) > .5; y, x = np.nonzero(m); cx, cy, r = x.mean(), y.mean(), math_r(m); c = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, 1.2, 40, param1=90, param2=30, minRadius=int(r * .8), maxRadius=int(r * 1.25))
        if c is not None: b = min(c[0], key=lambda q: abs(q[0] - cx) + abs(q[1] - cy) + .6 * abs(q[2] - r)); cx, cy, r = b
    Y, X = np.mgrid[0:h, 0:w]; print("   circle %.3f %.3f %.3f" % (cx / w, cy / w, r / w)); return a, a, step(r - .5, r - 3, np.hypot(X - cx, Y - cy)).astype(np.float32)
def math_r(m): return float(np.sqrt(m.sum() / np.pi))
def main():
    src = sys.argv[1]; names = sys.argv[2:] or list(PICK); os.makedirs(OUT, exist_ok=True)
    for n in names:
        seed, way, o = PICK[n]; f = os.path.join(src, f"{n}_{seed}.png")
        if not os.path.exists(f): print("missing", n, seed); continue
        im = Image.open(f).convert("RGB")
        for x0, y0, x1, y1, *rect in o.get("wipe", ()): box = [int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)]; m = np.zeros((im.height, im.width), np.uint8); cv2.rectangle(m, box[:2], box[2:], 255, -1) if rect else cv2.ellipse(m, ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), ((box[2] - box[0]) // 2, (box[3] - box[1]) // 2), 0, 0, 360, 255, -1); im = Image.fromarray(cv2.inpaint(np.asarray(im), m, 9, cv2.INPAINT_TELEA))      # an emblem or lettering disappears
        for hue, val, (h0, h1), q in o.get("paint", ()): a = cv2.cvtColor(np.asarray(im, np.float32) / 255, cv2.COLOR_RGB2HSV); m = np.zeros(a.shape[:2], np.float32); cv2.fillPoly(m, [np.round(np.array(q) * im.size).astype(np.int32)], 1, cv2.LINE_AA); m = cv2.GaussianBlur(m, (0, 0), 1) * step(h0 - 5, h0 + 2, a[..., 0]) * step(h1 + 5, h1 - 2, a[..., 0]) * step(.16, .34, a[..., 1]); b = a.copy(); b[..., 0] = hue; b[..., 2] *= val; k = m[..., None]; im = Image.fromarray(np.clip((cv2.cvtColor(a, cv2.COLOR_HSV2RGB) * (1 - k) + cv2.cvtColor(b, cv2.COLOR_HSV2RGB) * k) * 255 + .5, 0, 255).astype(np.uint8))      # another paint color for a machine, so that it looks like nobody's brand
        for x0, y0, x1, y1, k in o.get("soft", ()): a = np.asarray(im).copy(); q = (slice(int(y0 * im.height), int(y1 * im.height)), slice(int(x0 * im.width), int(x1 * im.width))); a[q] = cv2.GaussianBlur(a[q], (0, 0), k, borderType=cv2.BORDER_REPLICATE) if k > 0 else cv2.medianBlur(cv2.medianBlur(np.ascontiguousarray(a[q]), -k), -k); im = Image.fromarray(a)      # lettering disappears: k > 0 blurred, k < 0 flat patches as if painted
        if o.get("crop"): x0, y0, x1, y1 = o["crop"]; im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        for e in (".png", ".jpg"):
            if os.path.exists(os.path.join(OUT, n + e)): os.remove(os.path.join(OUT, n + e))
        if way == "full": im.save(os.path.join(OUT, n + ".jpg"), quality=93); print(n, "full", im.size); continue
        if way == "fade": x, y, r0, r1 = o["fade"]; Y, X = np.mgrid[0:im.height, 0:im.width] / im.width; al = step(r1, r0, np.hypot(X - x, Y - y)); Image.fromarray(np.dstack([np.asarray(im), (al * 255 + .5).astype(np.uint8)]), "RGBA").save(os.path.join(OUT, n + ".png")); print(n, way, im.size); continue
        if way == "glow":
            c = lin(np.asarray(im, np.float32) / 255); b = np.median(np.concatenate([c[:30].reshape(-1, 3), c[-30:].reshape(-1, 3)]), 0); c = np.clip(c - b, 0, 1); al = np.clip(c.max(-1) ** .62 * 1.15, 0, 1); al *= step(.985, .80, np.hypot(*(np.mgrid[0:im.height, 0:im.width] / im.width * 2 - 1))); rgba = np.dstack([np.clip(srgb(np.clip(c / np.maximum(al, 1e-3)[..., None], 0, 1)) * 255 + .5, 0, 255), al * 255 + .5]).astype(np.uint8); Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, n + ".png")); print(n, way, rgba.shape[:2]); continue
        a, bg, al = disc(im, o) if way == "disc" else alpha(im, way, o); c = lin(a); b = lin(bg) if way != "disc" else None
        if b is not None: t = np.clip(al, .05, 1)[..., None]; c = np.clip((c - b * (1 - t)) / t, 0, 1)                      # background light out of soft edges
        i = ndi.distance_transform_edt(al < .92, return_distances=False, return_indices=True); near = c[i[0], i[1]]; k = step(.92, .4, al)[..., None]; c = c * (1 - k) + near * k; ys, xs = np.nonzero(al > .02); y0, y1, x0, x1 = max(ys.min() - 2, 0), ys.max() + 3, max(xs.min() - 2, 0), xs.max() + 3
        rgba = np.dstack([np.clip(srgb(c) * 255 + .5, 0, 255), al * 255 + .5]).astype(np.uint8)[y0:y1, x0:x1]; Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, n + ".png")); print(n, way, rgba.shape[:2], "covered %.2f" % al.mean())
if __name__ == "__main__": main()

"""Bakes every interface letter and icon into one signed-distance atlas: data/ui/ui.bfu (read by src/ui/draw.cpp).

    ~/gen3d/.venv/bin/python -B art/ui/bake_font.py [--preview out.png]

File layout, little-endian: "BFUI", u32 version, u32 width, u32 height, u32 range (atlas texels covered by the values 0..1), u32 faces, u32 icons
  face:  u32 glyphs, f32 em (texels per em), f32 line, glyph[] sorted by code, i8 kern[128][128] (left, right; 1/1000 em)
  glyph: u32 code, u16 x, y, w, h (atlas rect), f32 ox, oy (rect corner relative to pen and baseline, em, y down), f32 advance
         codes 48..57 are tabular figures (all one width), 0xE030..0xE039 the same drawings with their natural width
  icon:  u32 fnv1a(name), u16 x, y, w, h (atlas rect), f32 pad (texels around the drawing box), u16 bw, bh (drawing box, texels)
  then width * height bytes: 0..255, 128 = edge, brighter = inside.
Faces in order: Regular, Medium, Bold, Mono, Display (enum class Font). Regular, Medium, Bold and Display are ours (typeface.py); Mono is JetBrains Mono (SIL OFL 1.1).
"""
import struct, sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import typeface as tf, icons

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
RANGE, WIDTH = 14, 2048
MONO = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"

def sdf(mask, scale, x0, y0, w, h):
    """mask: high resolution shape (>127 = inside). Returns a w x h texel field; texel (i, j) covers mask pixels x0 + i / scale ..."""
    pad = 4; k = 1 / scale; X, Y = int(np.floor(x0 - pad)), int(np.floor(y0 - pad)); W, H = int(np.ceil(w * k)) + 2 * pad + 2, int(np.ceil(h * k)) + 2 * pad + 2
    c = np.zeros((H, W), np.uint8); sx0, sy0 = max(X, 0), max(Y, 0); sx1, sy1 = min(X + W, mask.shape[1]), min(Y + H, mask.shape[0])
    if sx1 > sx0 and sy1 > sy0: c[sy0 - Y:sy1 - Y, sx0 - X:sx1 - X] = (mask[sy0:sy1, sx0:sx1] > 127) * 255
    if not c.any(): return np.zeros((h, w), np.uint8)
    d = cv2.distanceTransform(c, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) - cv2.distanceTransform(255 - c, cv2.DIST_L2, cv2.DIST_MASK_PRECISE); d -= np.sign(d) * .5
    n = max(1, int(round(k / 2))); g = np.zeros((h, w), np.float32)                                  # small box average around every texel center
    cx = (np.arange(w) + .5) * k + x0 - X - .5; cy = (np.arange(h) + .5) * k + y0 - Y - .5
    if n > 1: d = cv2.blur(d, (n | 1, n | 1), borderType=cv2.BORDER_REPLICATE)
    g = cv2.remap(d, np.tile(cx.astype(np.float32), (h, 1)), np.tile(cy.astype(np.float32)[:, None], (1, w)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return np.clip(np.round((g * scale / RANGE + .5) * 255), 0, 255).astype(np.uint8)

class Packer:
    def __init__(s): s.items = []
    def add(s, im): s.items.append(im); return len(s.items) - 1
    def pack(s):
        order = sorted(range(len(s.items)), key=lambda i: (-s.items[i].shape[0], -s.items[i].shape[1])); pos = {}; x = y = row = 0
        for i in order:
            h, w = s.items[i].shape
            if x + w > WIDTH: x, y, row = 0, y + row, 0
            pos[i] = (x, y); x += w; row = max(row, h)
        H = (y + row + 63) // 64 * 64; a = np.zeros((H, WIDTH), np.uint8)
        for i, (x, y) in pos.items(): h, w = s.items[i].shape; a[y:y + h, x:x + w] = s.items[i]
        return a, pos

def own_face(name, em, packer):
    f = tf.make(name); chars = [c for c in tf.CHARSET if not (f.caps_only and (c.isalpha() and c != c.upper() or c in "ßªºµƒ" or (ord(c) > 0x2200 and c not in "\ufffd")))]; m = tf.Metrics(f, chars); sc = em / 1000.; pad = RANGE / 2 + 1; out = []
    for c in chars:
        g = f.glyph(c); b = g.box(); l, t = np.floor(b[0] * sc - pad), np.floor(-b[3] * sc - pad); w, h = int(np.ceil(b[2] * sc + pad) - l), int(np.ceil(-b[1] * sc + pad) - t)
        im = packer.add(sdf(g.m, sc, l / sc - tf.X0, t / sc + (tf.Y0 + tf.CH), w, h)); out.append((ord(c) + (0xE000 if c in tf.TAB else 0), im, w, h, (l + m.lsb[c] * sc) / em, t / em, m.adv[c] / 1000))
        if c in tf.TAB: out.append((ord(c), im, w, h, (l + m.tab[c][0] * sc) / em, t / em, m.tab[c][1] / 1000))
    out.append((32, None, 0, 0, 0, 0, m.adv[" "] / 1000)); out.append((160, None, 0, 0, 0, 0, m.adv[" "] / 1000))
    ks = np.zeros((128, 128), np.int8); main = [c for c in chars if ord(c) < 128]
    for a in main:
        for b in main: ks[ord(a), ord(b)] = m.kern(a, b)
    return out, ks, em, 1.22

def ttf_face(path, em, packer):
    """Latin glyphs of an installed libre font, scaled so its capitals match ours (.70 em)."""
    big = 1000; ft = ImageFont.truetype(path, big); cap = -ft.getbbox("H", anchor="ls")[1]; k = tf.H / cap; ft = ImageFont.truetype(path, int(round(big * k))); sc = em / 1000.; pad = RANGE / 2 + 1; out = []
    for c in tf.CHARSET:
        if c in "✓✕▲▼∞←→↑↓\ufffd\u00ad": continue
        b = ft.getbbox(c, anchor="ls"); im = Image.new("L", (1600, 1800)); ImageDraw.Draw(im).text((300, 1200), c, font=ft, fill=255, anchor="ls"); g = np.array(im)
        l, t = np.floor(b[0] * sc - pad), np.floor(b[1] * sc - pad); w, h = int(np.ceil(b[2] * sc + pad) - l), int(np.ceil(b[3] * sc + pad) - t); out.append((ord(c), packer.add(sdf(g, sc, l / sc + 300, t / sc + 1200, w, h)), w, h, l / em, t / em, ft.getlength(c) / 1000))
    adv = ft.getlength("0") / 1000; out += [(32, None, 0, 0, 0, 0, adv), (160, None, 0, 0, 0, 0, adv)]; return out, np.zeros((128, 128), np.int8), em, 1.3

def fnv(s):
    h = 2166136261
    for c in s.encode(): h = ((h ^ c) * 16777619) & 0xffffffff
    return h

def main():
    pk = Packer(); faces = [own_face("regular", 56, pk), own_face("medium", 56, pk), own_face("bold", 56, pk), ttf_face(MONO, 48, pk), own_face("display", 96, pk)]
    ic = []
    for name, mask, sc in icons.masks():                    # mask pixels, texels per mask pixel
        pad = RANGE / 2 + 1; bh, bw = mask.shape; w, h = int(np.ceil(bw * sc + 2 * pad)), int(np.ceil(bh * sc + 2 * pad)); ic.append((name, pk.add(sdf(mask, sc, -pad / sc, -pad / sc, w, h)), w, h, pad, round(bw * sc), round(bh * sc)))
    atlas, pos = pk.pack(); H = atlas.shape[0]
    b = bytearray(b"BFUI" + struct.pack("<6I", 1, WIDTH, H, RANGE, len(faces), len(ic)))
    for gl, ks, em, line in faces:
        gl = sorted(gl, key=lambda g: g[0]); b += struct.pack("<I2f", len(gl), em, line)
        for code, i, w, h, ox, oy, adv in gl: x, y = pos[i] if i is not None else (0, 0); b += struct.pack("<I4H3f", code, x, y, w, h, ox, oy, adv)
        b += ks.tobytes()
    assert len({fnv(n) for n, *_ in ic}) == len(ic)
    for n, i, w, h, pad, bw, bh in ic: x, y = pos[i]; b += struct.pack("<I4Hf2H", fnv(n), x, y, w, h, pad, bw, bh)
    b += atlas.tobytes(); os.makedirs(f"{ROOT}/data/ui", exist_ok=True); p = f"{ROOT}/data/ui/ui.bfu"; open(p + ".tmp", "wb").write(b); os.replace(p + ".tmp", p)
    print(f"{p}: {WIDTH}x{H}, {sum(len(f[0]) for f in faces)} glyphs, {sum(int((f[1] != 0).sum()) for f in faces)} kerning pairs, {len(ic)} icons, {len(b) / 1e6:.1f} MB")
    if "--preview" in sys.argv: cv2.imwrite(sys.argv[sys.argv.index("--preview") + 1], atlas)

if __name__ == "__main__": main()

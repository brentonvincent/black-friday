"""Additions for the ray gun to b_paint.py: red laser light in a tube, the stickers of a closing-down sale, a customer display that has stopped at 0.00.
    <venv python> f_paint.py <gun> <workdir> [--cpu]          normally started by f_build.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch
import b_paint as b
from b_paint import RECIPES, LABELS, SPECIAL, DUST, BPainter, _axis, _fit, GREEN, ORANGE
from common_paint import fbm, spread, smooth, lerp, _font
from PIL import Image, ImageDraw, ImageFilter

RED, YEL, INK = (206, 18, 22, 255), (255, 214, 20, 255), (20, 18, 18, 255)


def m_plasma_red(s, i):
    """Laser light in a glass tube: a white-hot thread in the middle, red haze around it, darker at the ends."""
    p = s.pos[i]; a, t, r0 = _axis(s, i); y = p[:, 1]; best = torch.zeros_like(y)
    for j in range(4):
        q = torch.stack([y, torch.full_like(y, 23.3 * j), y * 0], 1); w = a / (2 * math.pi) - (fbm(q, 60, 3, 90 + j, .55) - .5) * 1.1 - j * .25; w = (w - torch.round(w)).abs() * 2 * math.pi * 12.6; best = torch.maximum(best, torch.exp(-(w / 1.1) ** 2) + .5 * torch.exp(-(w / 4.0) ** 2))
    haze = .42 + .20 * spread(fbm(p, 15, 3, 97)); core = smooth(.6, 1.2, best); C = lambda c: torch.tensor([c], device=s.dev); e = C((.92, .045, .018)) * (haze + best * .55)[:, None]; e = lerp(e, C((1.0, .50, .34)), (core * .8)[:, None]); s.emi[i] = e.clamp(0, 1).float(); s.lit = True
    return C((.06, .012, .008)).expand_as(e) + e * .05, torch.full_like(y, .32), torch.zeros_like(y), torch.zeros_like(y)


SPECIAL["plasma_red"] = m_plasma_red; DUST["plasma_red"] = 0


def _pic(w, h, k): im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); return im, ImageDraw.Draw(im), int(w * k), int(h * k)


def must_go(w, h, k):
    """The banner of a closing-down sale."""
    im, d, W, H = _pic(w, h, k); d.rounded_rectangle([0, 0, W - 1, H - 1], int(H * .06), fill=RED); d.rectangle([W * .02, H * .055, W * .98, H * .945], outline=YEL, width=int(H * .03))
    d.text((W * .5, H * .43), "EVERYTHING", (255, 255, 255), _font(W * .152, 900), anchor="ms"); d.text((W * .5, H * .87), "MUST GO!", YEL, _font(W * .180, 900), anchor="ms"); return im


def must_go_line(w, h, k):
    """The same in one line, for the flat strip above the green stripe of the stock."""
    im, d, W, H = _pic(w, h, k); d.rounded_rectangle([0, 0, W - 1, H - 1], int(H * .10), fill=RED); d.rectangle([H * .09, H * .09, W - H * .09, H * .91], outline=YEL, width=max(1, int(H * .045))); px = H * .62; a, b = "EVERYTHING ", "MUST GO!"
    while _font(px, 900).getlength(a + b) > W - H * .44: px *= .97
    f = _font(px, 900); x = (W - f.getlength(a + b)) * .5; y = H * .5 + px * .355; d.text((x, y), a, (255, 255, 255), f, anchor="ls"); d.text((x + f.getlength(a), y), b, YEL, f, anchor="ls"); return im


def beam_warning(w, h, k):
    im, d, W, H = _pic(w, h, k); d.rounded_rectangle([0, 0, W - 1, H - 1], int(H * .07), fill=YEL); d.rounded_rectangle([W * .02, H * .03, W * .98, H * .97], int(H * .05), outline=INK, width=int(H * .025))
    cx, cy, r = W * .205, H * .53, H * .275; d.polygon([(cx, cy - r * 1.15), (cx + r * 1.05, cy + r * .72), (cx - r * 1.05, cy + r * .72)], fill=INK); q = r * .76; d.polygon([(cx, cy - q * 1.13), (cx + q * 1.02, cy + q * .70), (cx - q * 1.02, cy + q * .70)], fill=YEL)
    y0 = cy + r * .20
    for j in range(12): a = math.pi * j / 6; d.line([(cx, y0), (cx + math.cos(a) * r * (.30 if j % 2 else .40), y0 + math.sin(a) * r * (.30 if j % 2 else .40))], fill=INK, width=max(1, int(r * .05)))
    d.line([(cx, y0), (cx + r * .55, y0)], fill=INK, width=int(r * .09)); d.ellipse([cx - r * .13, y0 - r * .13, cx + r * .13, y0 + r * .13], fill=INK)
    for j, (t, z) in enumerate((("LASER LIGHT", .155), ("DO NOT LOOK", .135), ("INTO THE BEAM.", .115), ("OR AT ANYBODY.", .115))): _fit(d, (W * .41, H * (.29 + .175 * j)), t, INK, H * z, 850, W * .54)
    return im


def checkout7(w, h, k):
    """Number plate of the till it was made of."""
    im, d, W, H = _pic(w, h, k); d.rounded_rectangle([0, 0, W - 1, H - 1], int(H * .10), fill=GREEN + (255,)); d.text((W * .5, H * .24), "CHECKOUT", (255, 255, 255), _font(W * .165, 850), anchor="ms"); d.text((W * .5, H * .82), "7", (255, 255, 255), _font(H * .66, 900), anchor="ms"); d.rectangle([W * .10, H * .87, W * .90, H * .915], fill=ORANGE + (255,)); return im


def scan_here(w, h, k):
    """Bar code between two arrows, read from behind the gun."""
    im, d, W, H = _pic(w, h, k); d.rounded_rectangle([0, 0, W - 1, H - 1], int(W * .05), fill=(240, 238, 230, 255)); r = np.random.default_rng(11); x = W * .11
    while x < W * .89: z = W * r.choice([.008, .008, .016, .024]); d.rectangle([x, H * .22, min(x + z, W * .89), H * .74], fill=INK); x += z + W * r.choice([.008, .012, .02])
    d.text((W * .5, H * .15), "SCAN ITEMS", INK, _font(W * .135, 850), anchor="ms"); d.text((W * .5, H * .86), "0 00000 00000 0", INK, _font(W * .092, 700), anchor="ms"); d.text((W * .5, H * .955), "WALK AWAY FAST", RED, _font(W * .092, 850), anchor="ms"); return im


SEG = {"0": "abcdef", "T": "", ".": ""}
def total(w, h, k):
    """Customer display: TOTAL 0.00 in green digits."""
    im, d, W, H = _pic(w, h, k); d.rectangle([0, 0, W, H], fill=(4, 12, 7, 255)); on, off = (96, 255, 150, 255), (9, 34, 18, 255); x0 = W * .34; dh = H * .62; dw = min(H * .34, (W * .96 - x0 - H * .16) / (3 * 1.45 + 1)); th = H * .075
    def digit(x, y, lit):
        P = dict(a=((0, 0), (1, 0)), b=((1, 0), (1, .5)), c=((1, .5), (1, 1)), d=((0, 1), (1, 1)), e=((0, .5), (0, 1)), f=((0, 0), (0, .5)), g=((0, .5), (1, .5)))
        for s, (p, q) in P.items(): sl = lambda v: x + v[0] * dw + (1 - v[1]) * dh * .10; dx, dy = (q[0] - p[0]) * dw, (q[1] - p[1]) * dh; e = .13; d.line([(sl(p) + dx * e, y + p[1] * dh + dy * e), (sl(q) - dx * e, y + q[1] * dh - dy * e)], fill=on if s in lit else off, width=int(th))
    y = H * .19
    for j in range(4): digit(x0 + j * dw * 1.45 + (H * .09 if j > 1 else 0), y, "" if j == 0 else "abcdef")
    x = x0 + 2 * dw * 1.45 - H * .01; d.ellipse([x - th * .7, y + dh - th * .7, x + th * .7, y + dh + th * .7], fill=on); d.text((W * .055, H * .50), "TOTAL", on, _font(H * .235, 800), anchor="ls"); d.text((W * .055, H * .80), "DUE", on, _font(H * .235, 800), anchor="ls")
    g = im.filter(ImageFilter.GaussianBlur(H * .05)); a = np.asarray(im, np.float32); c = np.asarray(g, np.float32); a[..., :3] = np.clip(a[..., :3] + c[..., :3] * .45, 0, 255); return Image.fromarray(a.astype(np.uint8))


LABELS.update(must_go=must_go, must_go_line=must_go_line, beam_warning=beam_warning, checkout7=checkout7, scan_here=scan_here, total=total)

if __name__ == "__main__":
    with torch.no_grad(): BPainter(sys.argv[1], sys.argv[2], "--cpu" in sys.argv).paint()

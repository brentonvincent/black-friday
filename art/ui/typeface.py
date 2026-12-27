"""Black Friday - our own HUD typeface, drawn by code.

A squared, slightly condensed grotesque: straight sides, softly chamfered bowls, flat terminals, tabular figures. One parametric
drawing gives three weights (Regular, Medium, Bold) and a wide heavy display cut for titles. Every shape here is constructed by us;
no outlines come from another font. Units: 1000 per em, baseline y = 0, capitals 700 tall, lower case 520.

Each glyph is painted into a high resolution mask (1 pixel = 1 unit) with boolean shape operations; bake_font.py turns the masks into
signed-distance glyphs. `python typeface.py specimen.png` renders a proof sheet.
"""
import math
import numpy as np, cv2

X0, Y0, CW, CH = -300, -360, 1900, 1500        # canvas in units: x from X0, y from Y0 (up)
H, X, ASC, DSC = 700, 520, 735, 190            # capitals, lower case, ascender, descender depth


def bez_corner(p, a, b, ra, rb, k):
    """Rounded corner at p between points a (before) and b (after): starts ra before p, ends rb after it. k: 0 = chamfer, .55 = circle, 1 = square."""
    p, a, b = np.array(p, float), np.array(a, float), np.array(b, float)
    da, db = a - p, b - p
    la, lb = np.hypot(*da), np.hypot(*db)
    s, e = p + da / max(la, 1e-6) * min(ra, la), p + db / max(lb, 1e-6) * min(rb, lb)
    c1, c2 = s + (p - s) * k, e + (p - e) * k
    t = np.linspace(0, 1, 28)[:, None]
    return (1 - t) ** 3 * s + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * e


def round_path(pts, radii, k, closed=False):
    out, n = [], len(pts)
    for i, p in enumerate(pts):
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        if (not closed and i in (0, n - 1)) or not r:
            out.append(np.array([p], float)); continue
        ra, rb = r if isinstance(r, tuple) else (r, r)
        out.append(bez_corner(p, pts[i - 1], pts[(i + 1) % n], ra, rb, k))
    return np.concatenate(out)


class Pen:
    """Paints one glyph. Coordinates in font units, y up."""
    def __init__(s): s.m = np.zeros((CH, CW), np.uint8)
    @staticmethod
    def px(pts):
        a = np.asarray(pts, float); q = np.empty_like(a); q[:, 0] = a[:, 0] - X0; q[:, 1] = (Y0 + CH) - a[:, 1]
        return np.round((q - .5) * 16).astype(np.int32)
    def poly(s, pts, v=255): cv2.fillPoly(s.m, [s.px(pts)], v, cv2.LINE_8, 4); return s
    def rect(s, x0, y0, x1, y1, v=255): return s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], v)
    def cut(s, x0, y0, x1, y1): return s.rect(x0, y0, x1, y1, 0)
    def cutp(s, pts): return s.poly(pts, 0)
    def add(s, other): s.m = np.maximum(s.m, other.m); return s
    def rbox(s, x0, y0, x1, y1, r, k, v=255):
        """Rounded box; r = (bottom-left, bottom-right, top-right, top-left), each 0 or (rx, ry)."""
        c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; rr = []
        for i, q in enumerate(r):
            if not q: rr.append(0); continue
            rx, ry = q if isinstance(q, tuple) else (q, q)
            rr.append((ry, rx) if i in (0, 2) else (rx, ry))     # arriving direction alternates between vertical and horizontal
        return s.poly(round_path(c, rr, k, True), v)
    def ring(s, x0, y0, x1, y1, tv, th, r, k, corners="1111", ki=None, rmin=14, tr=None):
        """Bowl: rounded box minus its inset. corners = which of bl, br, tr, tl are round. tr = own thickness of the right side."""
        rx, ry = r if isinstance(r, tuple) else (r, r)
        o = [(rx, ry) if c == "1" else 0 for c in corners]
        ix, iy = max(rx - tv * .92, rmin), max(ry - th * .92, rmin)
        i = [(ix, iy) if c == "1" else 0 for c in corners]
        t = Pen(); t.rbox(x0, y0, x1, y1, o, k); t.rbox(x0 + tv, y0 + th, x1 - (tr or tv), y1 - th, i, ki or k, 0)
        return s.add(t)
    def stroke(s, pts, tv, th):
        """Path drawn with an upright elliptical nib tv wide and th tall."""
        p = np.asarray(pts, float); d = np.hypot(*np.diff(p, axis=0).T); t = np.concatenate([[0], np.cumsum(d)]); n = max(2, int(t[-1] / 2))
        u = np.linspace(0, t[-1], n); q = s.px(np.stack([np.interp(u, t, p[:, 0]), np.interp(u, t, p[:, 1])], 1)); ax = (int(tv * 8), int(th * 8))
        for x, y in q: cv2.ellipse(s.m, (int(x), int(y)), ax, 0, 0, 360, 255, -1, cv2.LINE_8, 4)
        return s
    def diag(s, xa, ya, xb, yb, t, v=255):
        """Straight slanted stroke from (xa, ya) to (xb, yb); xa, xb = left edges, ends cut horizontally, t = thickness across the stroke."""
        dy, dx = yb - ya, xb - xa; w = t * math.hypot(dx, dy) / abs(dy)
        return s.poly([(xa, ya), (xa + w, ya), (xb + w, yb), (xb, yb)], v)
    @staticmethod
    def dw(dx, dy, t): return t * math.hypot(dx, dy) / abs(dy)
    def flip180(s, w, h):
        """Turns the glyph half a revolution inside the box 0..w x 0..h."""
        m = cv2.warpAffine(s.m, np.array([[-1, 0, w - 2 * X0 - 1], [0, -1, 2 * (Y0 + CH) - h - 1]], np.float32), (CW, CH), flags=cv2.INTER_NEAREST); s.m = m; return s
    def mirror(s, w):
        s.m = cv2.warpAffine(s.m, np.array([[-1, 0, w - 2 * X0 - 1], [0, 1, 0]], np.float32), (CW, CH), flags=cv2.INTER_NEAREST); return s
    def paste(s, o, dx=0, dy=0, sx=1., sy=1.):
        """Adds another glyph, scaled about the origin and moved."""
        m = np.array([[sx, 0, (dx - X0) + X0 * sx], [0, sy, (Y0 + CH) * (1 - sy) - dy]], np.float32)
        s.m = np.maximum(s.m, cv2.warpAffine(o.m, m, (CW, CH), flags=cv2.INTER_AREA if sx < 1 else cv2.INTER_LINEAR)); return s
    def box(s):
        ys, xs = np.nonzero(s.m > 127)
        return (0, 0, 0, 0) if len(xs) == 0 else (xs.min() + X0, Y0 + CH - ys.max() - 1, xs.max() + 1 + X0, Y0 + CH - ys.min())


class Face:
    def __init__(f, name, V, T, wide=1., k=.40, r=.40, caps_only=False, track=0., grow=.45):
        f.name, f.V, f.T, f.wide, f.k, f.rf, f.caps_only, f.track, f.grow = name, V, T, wide, k, r, caps_only, track, grow
        f.D = V * .96                                    # slanted strokes look heavier than upright ones
        f.cache = {}
    def w(f, base): return base * f.wide + (f.V - 98) * f.grow
    def r(f, w, h=1e9): q = min(w * f.rf, h * .46); return (q, q * 1.04)

    # ---------------------------------------------------------------- capitals
    def g_A(f):
        w, V, T, D, p = f.w(540), f.V, f.T, f.D, Pen(); a = Pen.dw(w * .42, H, D); ap = a * 1.10; c = w / 2
        p.diag(0, 0, c - ap / 2, H, D); p.diag(w - a, 0, c + ap / 2 - a, H, D)
        y = 150; lo = (c - ap / 2) * (y / H) + a * .6; p.rect(lo, y, w - lo, y + T); return p
    def bowlR(f, p, y0, y1, w, corners="0110"):          # stem on the left, bowl to the right
        p.ring(0, y0, w, y1, f.V, f.T, f.r(w * .92, y1 - y0), f.k, corners)
    def g_B(f):
        w, V, p = f.w(452), f.V, Pen(); m = 376; f.bowlR(p, 0, m + f.T / 2, w); f.bowlR(p, m - f.T / 2, H, w - 22); return p
    def g_C(f):
        w, p = f.w(450), Pen(); p.ring(0, 0, w, H, f.V, f.T, f.r(w), f.k); p.cut(w - f.V - 60, 214, w + 5, H - 214); return p
    def g_D(f):
        w, p = f.w(464), Pen(); p.ring(0, 0, w, H, f.V, f.T, f.r(w), f.k, "0110"); return p
    def g_E(f):
        w, T, p = f.w(388), f.T, Pen(); p.rect(0, 0, f.V, H); p.rect(0, 0, w, T); p.rect(0, H - T, w, H); m = 362; p.rect(0, m - T / 2, w - 34, m + T / 2); return p
    def g_F(f):
        w, T, p = f.w(376), f.T, Pen(); p.rect(0, 0, f.V, H); p.rect(0, H - T, w, H); m = 346; p.rect(0, m - T / 2, w - 34, m + T / 2); return p
    def g_G(f):
        w, V, T, p = f.w(462), f.V, f.T, Pen(); y = 330 + (T - 88) * .5; p.ring(0, 0, w, H, V, T, f.r(w), f.k); p.cut(w - V - 60, y, w + 5, H - 214 + (T - 88) * .5); p.rect(w * .52, y - T, w, y); return p
    def g_H(f):
        w, V, T, p = f.w(464), f.V, f.T, Pen(); p.rect(0, 0, V, H); p.rect(w - V, 0, w, H); m = 358; p.rect(0, m - T / 2, w, m + T / 2); return p
    def g_I(f): return Pen().rect(0, 0, f.V, H)
    def g_J(f):
        w, V, T, p = f.w(372), f.V, f.T, Pen(); p.ring(0, 0, w, H + 400, V, T, f.r(w * 1.1), f.k, "1100"); p.cut(-5, 196, w - V, H + 420); p.cut(-5, H, w + 5, H + 420); return p
    def kay(f, p, w, h, y, D, top, kick):
        V = f.V; a = Pen.dw(w - V, h - y, D); x0, x1 = V - a * .72, w - a - (0 if h == H else 6); p.diag(x0, y, x1, h, D); q = Pen(); b = Pen.dw(w * .55, top, D); q.diag(w + kick - b, 0, V + (w - V) * .20 - b * .1, top, D)
        m = lambda yy: x0 + (x1 - x0) * (yy - y) / (h - y) + a * .5; q.cutp([(m(y - 60) - 400, y - 60), (m(y - 60), y - 60), (m(h), h), (m(h) - 900, h)]); p.add(q); return p.cut(-280, -5, 0, h + 5)
    def g_K(f): p = Pen(); f.kay(p, f.w(478), H, 236, f.D, 470, 14); return p.rect(0, 0, f.V, H)
    def g_L(f):
        w, T, p = f.w(372), f.T, Pen(); p.rect(0, 0, f.V, H); p.rect(0, 0, w, T); return p
    def g_M(f):
        w, V, D, p = f.w(590), f.V, f.D, Pen(); p.rect(0, 0, V, H); p.rect(w - V, 0, w, H); y = 190; a = Pen.dw(w / 2 - V * .5, H - y, D * .94); ap = a * 1.02; c = w / 2
        p.diag(c - ap / 2, y, 0, H, D * .94); p.diag(c + ap / 2 - a, y, w - a, H, D * .94); return p
    def g_N(f):
        w, V, D, p = f.w(474), f.V, f.D, Pen(); p.rect(0, 0, V, H); p.rect(w - V, 0, w, H); a = Pen.dw(w - V, H, D); p.diag(w - a, 0, 0, H, D); return p
    def g_O(f): p = Pen(); w = f.w(474); p.ring(0, 0, w, H, f.V, f.T, f.r(w), f.k); return p
    def g_P(f):
        w, p = f.w(440), Pen(); p.rect(0, 0, f.V, H); f.bowlR(p, 268, H, w); return p
    def g_Q(f):
        w, V, p = f.w(474), f.V, Pen(); p.ring(0, 0, w, H, V, f.T, f.r(w), f.k); t = f.D * .92; p.diag(w - 32 - Pen.dw(120, 210, t), -88, w - 178 - Pen.dw(120, 210, t) * .2, 150, t); return p
    def g_R(f):
        w, V, D, p = f.w(452), f.V, f.D, Pen(); p.rect(0, 0, V, H); f.bowlR(p, 288, H, w - 4); a = Pen.dw(150, 330, D); p.diag(w + 14 - a, 0, w * .44, 330, D); return p
    def ess(f, p, w, h, term):                            # S spine: top bowl opens right, bottom bowl opens left
        V, T = f.V, f.T; term -= (T - 88) * .5; xl, xr, yb, yt = V / 2, w - V / 2, T / 2, h - T / 2; m = h * .515; d = h * .040; r = max(f.r(w)[0] - V * .46, 40); e = r * 1.04; rm = (r * 1.15, r * 1.30)
        path = [(xr, yt - term), (xr, yt), (xl, yt), (xl, m + d), (xr, m - d), (xr, yb), (xl, yb), (xl, yb + term)]
        rad = [0, (e, r), (r, e), (min(e * 1.06, (yt - m - d) * .5), rm[1]), (rm[1], min(e * 1.06, (m - d - yb) * .5)), (e, r), (r, e), 0]
        q = Pen(); q.stroke(round_path(path, rad, f.k + .06), V, T); g = V / 2 + 6                     # the nib leaves round ends: cut them flat
        q.cut(xr - g, yt - term - T / 2 - 4, xr + g, yt - term); q.cut(xl - g, yb + term, xl + g, yb + term + T / 2 + 4); return p.add(q)
    def g_S(f): w = f.w(446); return f.ess(Pen(), w, H, 170)
    def g_T(f):
        w, V, p = f.w(444), f.V, Pen(); p.rect(0, H - f.T, w, H); p.rect(w / 2 - V / 2, 0, w / 2 + V / 2, H); return p
    def g_U(f):
        w, p = f.w(464), Pen(); p.ring(0, 0, w, H + 400, f.V, f.T, f.r(w), f.k, "1100"); p.cut(-5, H, w + 5, H + 420); return p
    def vee(f, p, w, h, t, ap=1.06):
        a = Pen.dw(w * .42, h, t); b = a * ap; c = w / 2; p.diag(c - b / 2, 0, 0, h, t); p.diag(c + b / 2 - a, 0, w - a, h, t); return p
    def g_V(f): return f.vee(Pen(), f.w(520), H, f.D)
    def dub(f, p, w, h, t, mid=1.):
        a = Pen.dw(w * .19, h, t); b = a * 1.04; x1, x2 = w * .272, w * .728; c = w / 2; hm = h * mid; am = Pen.dw(w * .2, hm, t)
        p.diag(x1 - b / 2, 0, 0, h, t); p.diag(x2 + b / 2 - a, 0, w - a, h, t); p.diag(x1 + b / 2 - am, 0, c + am * .5 - am, hm, t); p.diag(x2 - b / 2, 0, c - am * .5, hm, t); return p
    def g_W(f): return f.dub(Pen(), f.w(770) + (f.V - 98) * .5, H, f.D * .97)
    def g_X(f):
        w, D, p = f.w(496), f.D, Pen(); a = Pen.dw(w * .7, H, D); p.diag(0, 0, w - 12 - a, H, D); p.diag(w - a, 0, 12, H, D); return p
    def g_Y(f):
        w, V, D, p = f.w(500), f.V, f.D, Pen(); y = 300; a = Pen.dw(w * .42, H - y, D); c = w / 2; b = max(a * 1.0, V * 1.02)
        p.diag(c - b / 2, y, 0, H, D); p.diag(c + b / 2 - a, y, w - a, H, D); p.rect(c - V / 2, 0, c + V / 2, y + 40); return p
    def g_Z(f):
        w, T, D, p = f.w(430), f.T, f.D, Pen(); p.rect(0, 0, w, T); p.rect(0, H - T, w - 6, H); a = Pen.dw(w * .72, H - 2 * T, D); p.diag(0, T - 2, w - 6 - a, H - T + 2, D); return p

    # ---------------------------------------------------------------- lower case
    def g_a(f):
        w, V, T, p = f.w(388), f.V, f.T * .96, Pen(); r = f.r(w * .95)
        q = Pen(); q.ring(0, -300, w, X, V, T, r, f.k, "0011"); q.cut(-5, -310, w - V, X - T - 78); q.cut(-5, -310, w + 5, 0); q.cut(-5, X - 300, 30, X - T - 78) ; q.cut(-5, -310, 26, X - T * 2.0); p.add(q)
        b = 304; p.ring(0, 0, w, b, V * .97, T * .94, (r[0] * .86, b * .43), f.k, "1001"); p.rect(w - V, 0, w, X - r[1]); return p
    def g_b(f):
        w, V, p = f.w(400), f.V, Pen(); p.rect(0, 0, V, ASC); p.ring(0, 0, w, X, V, f.T, f.r(w), f.k, "0110"); return p
    def g_c(f):
        w, V, p = f.w(372), f.V, Pen(); p.ring(0, 0, w, X, V, f.T, f.r(w), f.k); p.cut(w - V - 40, 172, w + 5, X - 172); return p
    def g_d(f):
        w, V, p = f.w(400), f.V, Pen(); p.rect(w - V, 0, w, ASC); p.ring(0, 0, w, X, V, f.T, f.r(w), f.k, "1001"); return p
    def g_e(f):
        w, V, T, p = f.w(394), f.V, f.T, Pen(); y = 222; p.ring(0, 0, w, X, V, T, f.r(w), f.k); t = T * .90; p.cut(w - V - 40, 152, w + 5, y); p.rect(V * .5, y, w, y + t); return p
    def g_f(f):
        w, V, T, p = f.w(276), f.V, f.T, Pen(); x = 66 * f.wide; r = f.r(w * 1.1); p.ring(x, -500, x + 420, ASC, V, T, r, f.k, "0001"); p.cut(w, -510, 1000, ASC + 5); p.cut(-5, -510, 1000, 0); p.rect(0, X - T, w - 8, X); return p
    def g_g(f):
        w, V, T, p = f.w(400), f.V, f.T, Pen(); p.ring(0, 0, w, X, V, T, f.r(w), f.k, "1001"); q = Pen(); q.ring(0, -DSC, w, X, V, T, f.r(w), f.k, "1100"); q.cut(-5, -DSC - 5, 28, X); q.cut(-5, -DSC + T, w - V, X + 5); return p.add(q)
    def arch(f, p, x0, w):                                 # stem at x0 plus shoulder to x0 + w
        q = Pen(); q.ring(x0, -400, x0 + w, X, f.V, f.T, f.r(w), f.k, "0010"); q.cut(x0 - 5, -410, x0 + w + 5, 0); return p.add(q)
    def g_h(f): p = Pen(); p.rect(0, 0, f.V, ASC); return f.arch(p, 0, f.w(394))
    def dot(f, p, x, y): t = f.V * 1.06; return p.rect(x - t / 2, y, x + t / 2, y + t * .98)
    def g_i(f): p = Pen(); p.rect(0, 0, f.V, X); return f.dot(p, f.V / 2, X + 88)
    def g_dotlessi(f): return Pen().rect(0, 0, f.V, X)
    def g_j(f):
        V, T, p = f.V, f.T, Pen(); w = f.w(210); p.ring(0, -DSC, w, X + 400, V, T, f.r(w * 1.5), f.k, "0100"); p.cut(-5, -DSC + T, w - V, X + 420); p.cut(-5, X, w + 5, X + 420); return f.dot(p, w - V / 2, X + 88)
    def g_k(f): p = Pen(); f.kay(p, f.w(404), X, 166, f.D * .95, 350, 12); return p.rect(0, 0, f.V, ASC)
    def g_l(f): return Pen().rect(0, 0, f.V, ASC)
    def g_m(f):
        V, T = f.V, f.T; w = f.w(630) + (V - 98) * .5; r = f.r(f.w(394)); p, c = Pen(), (w - V) / 2; i = (max(r[0] - V * .92, 14), max(r[1] - T * .92, 14)); p.rbox(0, -200, w, X, [0, 0, r, 0], f.k)
        for x in (V, c + V): p.rbox(x, -220, x + c - V, X - T, [0, 0, i, 0], f.k, 0)
        return p.cut(-5, -230, w + 5, 0)
    def g_n(f): return f.arch(Pen(), 0, f.w(394))
    def g_o(f): p = Pen(); w = f.w(402); p.ring(0, 0, w, X, f.V, f.T, f.r(w), f.k); return p
    def g_p(f):
        w, V, p = f.w(400), f.V, Pen(); p.rect(0, -DSC, V, X); p.ring(0, 0, w, X, V, f.T, f.r(w), f.k, "0110"); return p
    def g_q(f):
        w, V, p = f.w(400), f.V, Pen(); p.rect(w - V, -DSC, w, X); p.ring(0, 0, w, X, V, f.T, f.r(w), f.k, "1001"); return p
    def g_r(f):
        w, V, T, p = f.w(258), f.V, f.T, Pen(); p.rect(0, 0, V, X); p.rect(0, X - T, w, X); return p
    def g_s(f): return f.ess(Pen(), f.w(368), X, 112)
    def g_t(f):
        w, V, T, p = f.w(276), f.V, f.T, Pen(); x = 62 * f.wide; p.ring(x, 0, x + 420, 1100, V, T, f.r(w * 1.1), f.k, "1000"); p.cut(w, -5, 1200, 1110); p.cut(-5, X + 138, 1200, 1110); p.rect(0, X - T, w - 6, X); return p
    def g_u(f):
        w, V, T, p = f.w(394), f.V, f.T, Pen(); p.rect(w - V, 0, w, X); q = Pen(); q.ring(0, 0, w, X + 400, V, T, f.r(w), f.k, "1000"); q.cut(-5, X, w + 5, X + 420); return p.add(q)
    def g_v(f): return f.vee(Pen(), f.w(412), X, f.D * .97)
    def g_w(f): return f.dub(Pen(), f.w(632) + (f.V - 98) * .5, X, f.D * .92)
    def g_x(f):
        w, D, p = f.w(404), f.D, Pen(); a = Pen.dw(w * .68, X, D); p.diag(0, 0, w - 8 - a, X, D); p.diag(w - a, 0, 8, X, D); return p
    def g_y(f):
        w, D, p = f.w(412), f.D * .97, Pen(); a = Pen.dw(w * .42, X, D); b = a * 1.06; c = w / 2; p.diag(c - b / 2, 0, 0, X, D); sl = (w - a - (c + b / 2 - a)) / X; yb = -DSC; p.diag(c + b / 2 - a + sl * yb, yb, w - a, X, D)
        xl = c + b / 2 - a + sl * yb; p.rect(xl - 62 * f.wide, yb, xl + a * .6, yb + f.T); return p
    def g_z(f):
        w, T, D, p = f.w(360), f.T, f.D, Pen(); p.rect(0, 0, w, T); p.rect(0, X - T, w - 4, X); a = Pen.dw(w * .7, X - 2 * T, D); p.diag(0, T - 2, w - 4 - a, X - T + 2, D); return p

    # ---------------------------------------------------------------- figures (all the same width)
    def fw(f): return f.w(432)
    def g_zero(f): p = Pen(); w = f.fw(); p.ring(0, 0, w, H, f.V, f.T, f.r(w), f.k); return p
    def g_one(f):
        w, V, p = f.fw(), f.V, Pen(); x = w * .53; p.rect(x - V / 2 + 6, 0, x + V / 2 + 6, H); q = x - V / 2 + 6; t = f.T * 1.02; p.poly([(q + 4, H), (q - 118 * f.wide, H - 96), (q - 118 * f.wide, H - 96 - t * 1.22), (q + 4, H - t * 1.28)]); return p
    def g_two(f):
        w, V, T, p = f.fw(), f.V, f.T, Pen(); xl, xr, yt = V / 2, w - V / 2 - 4, H - T / 2; r = max(f.r(w)[0] - V * .46, 40); e = r * 1.04; t = 174 - (T - 88) * .5; g = V / 2 + 6
        p.stroke(round_path([(xl, yt - t), (xl, yt), (xr, yt), (xr, 414), (xl - 6, T * .30)], [0, (e, r), (r, e), (min(r * .85, 110), 150), 0], f.k + .05), V, T); p.cut(xl - g, yt - t - T / 2 - 4, xl + g, yt - t)
        p.cut(-280, -300, w + 200, 2); p.cut(-280, -300, 0, 300); return p.rect(0, 0, w, T)
    def g_three(f):
        w, V, T, p = f.fw(), f.V, f.T, Pen(); m = 368; p.ring(0, 0, w, m + T / 2, V, T, f.r(w, m + T), f.k, "1110"); p.ring(8, m - T / 2, w - 14, H, V, T, f.r(w, H - m + T), f.k, "0111"); q = 178 - (T - 88) * .5; p.cut(-5, q, w * .30, H - q); return p
    def g_four(f):
        w, V, T, D, p = f.fw(), f.V, f.T, f.D, Pen(); xs = w * .60; y = 142; p.rect(xs, 0, xs + V, H * .60); p.rect(0, y, w + 6, y + T); a = Pen.dw(w * .5, H - y, D); p.diag(0, y + T * .5, xs + V - a * 1.02, H, D); p.cut(-90, -5, 0, H)
        p.rect(xs, H * .55, xs + V, H * .62); return p
    def g_five(f):
        w, V, T, p = f.fw(), f.V, f.T, Pen(); h = 438; p.ring(0, 0, w, h, V, T, f.r(w, h), f.k, "1110"); p.cut(-5, 176, V + 60, h - T); p.rect(8, h - T, 8 + V * .96, H); p.rect(8, H - T, w - 26, H); p.cut(-5, h - T - 80, 7, h + 5); return p
    def g_six(f):
        w, V, T, p = f.fw(), f.V, f.T, Pen(); p.ring(0, 0, w, 436, V, T, f.r(w, 436), f.k); q = Pen(); q.ring(0, 0, w, H, V, T, f.r(w), f.k); q.cut(w - V - 40, -5, w + 5, H - 178); q.cut(V, -5, w, 200); return p.add(q)
    def g_seven(f):
        w, V, T, D, p = f.fw(), f.V, f.T, f.D, Pen(); p.rect(0, H - T, w, H); a = Pen.dw(w * .55, H, D * 1.02); p.diag(w * .24 - a * .3, 0, w - a, H, D * 1.02); return p
    def g_eight(f):
        w, V, T, p = f.fw(), f.V, f.T, Pen(); m = 366; p.ring(0, 0, w, m + T / 2, V, T, f.r(w, m + T), f.k); p.ring(12, m - T / 2, w - 12, H, V, T, f.r(w, H - m + T), f.k); return p
    def g_nine(f): return f.g_six().flip180(f.fw(), H)

    # ---------------------------------------------------------------- punctuation and symbols
    def d_(f): return f.V * 1.10
    def g_period(f): t = f.d_(); return Pen().rect(0, 0, t, t)
    def g_comma(f): t = f.d_(); p = Pen(); p.rect(0, 0, t, t); p.poly([(t * .22, 1), (t, 1), (t * .52, -t * 1.12), (-t * .10, -t * 1.12)]); return p
    def g_colon(f): t = f.d_(); return Pen().rect(0, 0, t, t).rect(0, X - 40 - t, t, X - 40)
    def g_colonmid(f): t = f.d_(); return Pen().rect(0, 120, t, 120 + t).rect(0, 580 - t, t, 580)
    def g_semicolon(f): t = f.d_(); return f.g_comma().rect(0, X - 40 - t, t, X - 40)
    def g_exclam(f): t = f.d_(); p = Pen(); p.rect(0, 0, t, t); y = t + 92 - (t - 110) * .4; p.poly([(t * .10, y), (t * .90, y), (t, H), (0, H)]); return p
    def g_question(f):
        w, V, T, p = f.w(388), f.V, f.T, Pen(); t = f.d_(); y = t + 84 - (t - 110) * .4; b = y + 70 - (t - 110) * .3; x = w * .5 - V / 2; q = Pen(); q.ring(0, b, w, H, V, T, f.r(w, H - b), f.k); q.cut(-5, y - 5, V + 40, H - 178 + (T - 88) * .5); q.cut(-5, y - 5, x, b + T + 30); p.add(q)
        p.rect(x, y, x + V, b + T); p.rect(w * .5 - t / 2, 0, w * .5 + t / 2, t); return p
    def g_hyphen(f): return Pen().rect(0, 238, f.w(238), 238 + f.T)
    def g_minus(f): return Pen().rect(0, 306, f.w(400), 306 + f.T)
    def g_endash(f): return Pen().rect(0, 248, f.w(420), 248 + f.T * .95)
    def g_emdash(f): return Pen().rect(0, 248, f.w(760), 248 + f.T * .95)
    def g_plus(f): w, T, p = f.w(410), f.T, Pen(); c = 306 + T / 2; p.rect(0, c - T / 2, w, c + T / 2); p.rect(w / 2 - T / 2, c - w / 2, w / 2 + T / 2, c + w / 2); return p
    def g_equal(f): w, T = f.w(400), f.T; return Pen().rect(0, 400, w, 400 + T).rect(0, 210, w, 210 + T)
    def g_multiply(f):
        w, D, p = f.w(340), f.T * .98, Pen(); y0 = 180; h = w * .98; a = Pen.dw(w * .72, h, D); p.diag(0, y0, w - a, y0 + h, D); p.diag(w - a, y0, 0, y0 + h, D); return p
    def g_divide(f): w, T, t = f.w(410), f.T, f.d_() * .95; c = 306 + T / 2; return Pen().rect(0, c - T / 2, w, c + T / 2).rect(w / 2 - t / 2, c + 92, w / 2 + t / 2, c + 92 + t).rect(w / 2 - t / 2, c - 92 - t, w / 2 + t / 2, c - 92)
    def g_plusminus(f): p = Pen(); q = f.g_plus(); p.paste(q, 0, 74); return p.rect(0, 60, f.w(410), 60 + f.T)
    def g_slash(f): p = Pen(); D = f.D * .86; a = Pen.dw(230, 800, D); return p.diag(0, -50, 236 * f.wide, H + 40, D)
    def g_backslash(f): p = f.g_slash(); return p.mirror(p.box()[2])
    def g_bar(f): return Pen().rect(0, -130, f.V * .86, H + 70)
    def g_brokenbar(f): return Pen().rect(0, -130, f.V * .86, 230).rect(0, 380, f.V * .86, H + 70)
    def g_underscore(f): return Pen().rect(0, -110, f.w(470), -110 + f.T * .9)
    def paren(f, k, r): V, T, p = f.V * .92, f.T, Pen(); w = f.w(205); p.ring(0, -120, w + 300, H + 70, V, T, r, k, "1001"); p.cut(w, -130, 900, H + 90); return p
    def g_parenleft(f): return f.paren(f.k, (f.w(205) * .95, 230))
    def g_parenright(f): p = f.g_parenleft(); return p.mirror(p.box()[2])
    def g_bracketleft(f): return f.paren(f.k, (.1, .1))
    def g_bracketright(f): p = f.g_bracketleft(); return p.mirror(p.box()[2])
    def g_braceleft(f):
        V, T, p = f.V * .88, f.T, Pen(); w = f.w(250); x = 80 * f.wide; c = 290; p.ring(x, -120, w + 400, H + 70, V, T, (70, 80), f.k, "1001"); p.cut(w, -130, 1000, H + 90); p.poly([(0, c), (x + 6, c + 58), (x + V * .8, c + 30), (x + V * .8, c - 30), (x + 6, c - 58)]); return p
    def g_braceright(f): p = f.g_braceleft(); return p.mirror(p.box()[2])
    def g_quotesingle(f): t = f.V * .98; return Pen().poly([(0, H), (t, H), (t * .86, H - 220), (t * .14, H - 220)])
    def g_quotedbl(f): t = f.V * .98; return f.g_quotesingle().paste(f.g_quotesingle(), t + 62, 0)
    def g_grave(f): return Pen().poly([(0, H + 40), (120, H + 40), (190, H - 100), (106, H - 100)])
    def g_quoteright(f): t = f.d_(); p = Pen(); p.rect(0, H - t, t, H); p.poly([(t * .22, H - t + 1), (t, H - t + 1), (t * .52, H - t * 2.1), (-t * .10, H - t * 2.1)]); return p
    def g_quoteleft(f): p = f.g_quoteright(); b = p.box(); q = Pen(); q.m = p.m; return q.flip180(b[0] + b[2], b[1] + b[3])
    def g_quotedblright(f): return f.g_quoteright().paste(f.g_quoteright(), f.d_() + 70, 0)
    def g_quotedblleft(f): return f.g_quoteleft().paste(f.g_quoteleft(), f.d_() + 70, 0)
    def g_quotesinglbase(f): return f.g_comma()
    def g_quotedblbase(f): return f.g_comma().paste(f.g_comma(), f.d_() + 70, 0)
    def g_ellipsis(f): t = f.d_(); return Pen().rect(0, 0, t, t).rect(t + 118, 0, 2 * t + 118, t).rect(2 * t + 236, 0, 3 * t + 236, t)
    def g_periodcentered(f): t = f.d_(); return Pen().rect(0, 290, t, 290 + t)
    def g_bullet(f): p = Pen(); return p.rbox(0, 220, 230, 450, [70] * 4, f.k)
    def g_asterisk(f):
        p = Pen(); c = (165, H - 165)
        for a in range(0, 180, 60):
            d = np.array([math.cos(math.radians(a + 90)), math.sin(math.radians(a + 90))]); n = np.array([-d[1], d[0]]) * f.T * .42; q = np.array(c, float); p.poly([q + d * 165 + n, q + d * 165 - n, q - d * 165 - n, q - d * 165 + n])
        return p
    def g_numbersign(f):
        w, T, p = f.w(500), f.T * .84, Pen(); t = f.V * .78; p.rect(10, 440, w, 440 + T); p.rect(0, 186, w - 10, 186 + T); p.diag(w * .14, 0, w * .26, H, t); p.diag(w * .56, 0, w * .68, H, t); return p
    def g_dollar(f):
        w = f.fw(); p = f.ess(Pen(), w, H, 160); t = f.V * .72; p.rect(w / 2 - t / 2, H - 8, w / 2 + t / 2, H + 78); p.rect(w / 2 - t / 2, -78, w / 2 + t / 2, 8); return p
    def small(f, w, h, r=.42, V=None, T=None): p = Pen(); p.ring(0, 0, w, h, V or f.V * .82, T or f.T * .82, f.r(w, h), f.k); return p
    def g_percent(f):
        w, p = f.w(640), Pen(); s = f.small(f.w(250), 340); p.paste(s, 0, H - 340); p.paste(s, w - f.w(250), 0); D = f.D * .72; a = Pen.dw(w * .5, H, D); p.diag(w * .5 - 150 * f.wide - a / 2, 0, w * .5 + 150 * f.wide - a / 2, H, D); return p
    def g_ampersand(f):
        V, T = f.V * .96, f.T; w, p = f.w(520), Pen(); r = max(f.r(w * .8)[0] - V * .46, 36); xl, xt, xr = V / 2, w * .13 + V / 2, w * .70; ym = H * .57
        p.stroke(round_path([(w + 20, -40), (xt, ym + 40), (xt, H - T / 2), (xr, H - T / 2), (xr, ym + 34), (xl, ym - 96), (xl, T / 2), (w * .76, T / 2), (w * .86, 330)],
                            [0, (120, 70), (r * .9, r * .8), (r * .8, r * .9), (74, 90), (110, 74), (r * 1.04, r), (r, r * 1.1), 0], f.k + .06), V, T); p.cut(-200, -300, w + 260, 0); p.cut(w * .6, 300, w + 100, 420); return p
    def g_at(f):
        w, p = f.w(740), Pen(); V, T = f.V * .74, f.T * .74; p.ring(0, -120, w, H, V, T, f.r(w), f.k); p.cut(w * .62, -130, w + 5, 118); p.rect(w * .5, -120, w * .74, -120 + T); q = f.small(f.w(300), 400, V=V, T=T); p.paste(q, w * .28, 118); x = w * .28 + f.w(300); p.rect(x - V, 118, x, 518); p.rect(x - 4, 118, w - V * .5, 118 + T); return p
    def g_less(f):
        w, D, p = f.w(390), f.T, Pen(); c = 340; h = 190; a = D * .60
        p.poly([(0, c + a), (w, c + h + a), (w, c + h - a * 1.1), (a * 2.6, c), (w, c - h + a * 1.1), (w, c - h - a), (0, c - a)]); return p
    def g_greater(f): p = f.g_less(); return p.mirror(p.box()[2])
    def g_asciicircum(f): p = Pen(); w = f.w(380); D = f.T * .9; a = Pen.dw(w * .4, 260, D); b = a * 1.05; p.diag(0, H - 260, w / 2 - b / 2, H, D); p.diag(w - a, H - 260, w / 2 + b / 2 - a, H, D); return p
    def g_asciitilde(f):
        w, T, p = f.w(430), f.T, Pen(); y = 340; q = Pen(); q.stroke(round_path([(T / 2, y - 90), (T / 2 + 14, y + 52), (w * .5, y), (w - T / 2 - 14, y - 52), (w - T / 2, y + 90)], [0, 95, 0, 95, 0], .55), T, T); return p.add(q)

    # ---------------------------------------------------------------- Latin-1 specials
    def g_ae(f):
        a, e, p = f.g_a(), f.g_e(), Pen(); w = f.w(388); p.add(a); p.paste(e, w - f.V, 0); return p
    def g_AE(f):
        w, V, T, D, p = f.w(700), f.V, f.T, f.D, Pen(); x = w * .46; a = Pen.dw(x, H, D); p.rect(x, 0, x + V, H); p.rect(x, 0, w, T); p.rect(x, H - T, w, H); p.rect(x, 362 - T / 2, w - 34, 362 + T / 2); p.diag(0, 0, x - a * .15, H, D); p.rect(x * .5, 150, x + 5, 150 + T); return p
    def g_oe(f): p = f.g_o(); return p.paste(f.g_e(), f.w(402) - f.V, 0)
    def g_OE(f): p = Pen(); w = f.w(474); p.ring(0, 0, w, H, f.V, f.T, f.r(w), f.k, "1001"); return p.paste(f.g_E(), w - f.V, 0)
    def slashed(f, p, w, h, e=52): D = f.D * .72; a = Pen.dw(w * .7, h, D); q = Pen(); q.diag(w * .06 - a * .2, -e, w * .94 - a * .8, h + e, D); return p.add(q)
    def g_oslash(f): return f.slashed(f.g_o(), f.w(402), X)
    def g_Oslash(f): return f.slashed(f.g_O(), f.w(474), H)
    def g_Eth(f): p = Pen(); p.paste(f.g_D(), 0, 0); return p.rect(-62, 358 - f.T / 2, 250 * f.wide, 358 + f.T / 2)
    def g_Thorn(f): w, p = f.w(440), Pen(); p.rect(0, 0, f.V, H); f.bowlR(p, 146, 580, w); return p
    def g_thorn(f): w, V, p = f.w(400), f.V, Pen(); p.rect(0, -DSC, V, ASC); p.ring(0, 0, w, X, V, f.T, f.r(w), f.k, "0110"); return p
    def g_eth(f):
        w, V, T, p = f.w(402), f.V, f.T, Pen(); p.ring(0, 0, w, 452, V, T, f.r(w, 452), f.k); q = Pen(); q.stroke(round_path([(w - V / 2, 200), (w - V / 2, 420), (20, ASC + 60)], [0, 150, 0], f.k + .1), V, T); q.cut(-200, ASC, 500, 1100); p.add(q)
        d = np.array([150., 118.]); d /= np.hypot(*d); n = np.array([-d[1], d[0]]) * T * .40; c = np.array([206., 610.]); return p.poly([c - d * 132 + n, c - d * 132 - n, c + d * 132 - n, c + d * 132 + n])
    def g_germandbls(f):
        w, V, T, p = f.w(430), f.V, f.T, Pen(); m = 424; q = Pen(); q.ring(0, m - T, w - 34, ASC, V, T, f.r(w, ASC - m + T), f.k, "0111"); q.cut(V, m - T - 5, w * .38, m + 5); p.add(q)
        b = Pen(); b.ring(0, 0, w, m, V, T, f.r(w, m), f.k, "0110"); b.cut(-5, -5, w * .38, m + 5); p.add(b); return p.rect(0, 0, V, ASC - 200)
    def g_mu(f): p = f.g_u(); return p.rect(0, -DSC, f.V, 200)
    def g_cent(f): p = f.g_c(); w = f.w(372); t = f.V * .72; return p.rect(w / 2 - t / 2, X - 8, w / 2 + t / 2, X + 86).rect(w / 2 - t / 2, -86, w / 2 + t / 2, 8)
    def g_sterling(f):
        w, V, T, p = f.w(430), f.V, f.T, Pen(); q = Pen(); q.ring(74 * f.wide, -300, w - 8, H, V, T, f.r(w * .8), f.k, "0011"); q.cut(-5, -310, w + 5, 0); q.cut(74 * f.wide + V, -5, w + 5, H - 178); p.add(q); p.rect(0, 0, w, T); p.rect(0, 322, w * .72, 322 + T * .9); return p
    def g_yen(f): p = f.g_Y(); w = f.w(500); T = f.T * .74; return p.rect(w * .14, 250, w * .86, 250 + T).rect(w * .14, 120, w * .86, 120 + T)
    def g_euro(f):
        w, V, T, p = f.w(470), f.V, f.T, Pen(); q = Pen(); q.ring(56, 0, w, H, V, T, f.r(w), f.k); q.cut(w - V - 60, 196, w + 5, H - 196); p.add(q); return p.rect(-10, 402, w * .68, 402 + T * .74).rect(-10, 252, w * .64, 252 + T * .74)
    def g_currency(f):
        p = Pen(); s = f.w(330); q = Pen(); q.ring(0, 0, s, s, f.V * .8, f.T * .8, (s * .4, s * .4), f.k); p.paste(q, 50, 190); t = f.T * .7
        for sx in (0, 1):
            for sy in (0, 1):
                x, y = 50 + s * (.12 + .76 * sx), 190 + s * (.12 + .76 * sy); d = np.array([sx * 2 - 1, sy * 2 - 1]) / 1.414; n = np.array([-d[1], d[0]]) * t / 2; c = np.array([x, y]); p.poly([c + n, c - n, c - n + d * 82, c + n + d * 82])
        return p
    def g_section(f):
        w = f.w(380); p = Pen(); s = f.ess(Pen(), w, 520, 112); p.paste(s, 0, H - 480, 1, .92); p.paste(s, 0, -100, 1, .92); return p
    def g_paragraph(f): w, V, p = f.w(440), f.V * .8, Pen(); p.rbox(0, 300, w * .6, H, [(150, 160), 0, 0, (150, 160)], f.k); p.rect(w * .56 - V, -100, w * .56, H); p.rect(w - V, -100, w, H); p.rect(w * .5, H - f.T * .8, w, H); return p
    def circ(f, inner, k=.5):
        d = 700; p = Pen(); p.ring(0, 0, d, d, f.V * .58, f.V * .58, (d * .5, d * .5), .55); b = inner.box(); s = k; w, h = (b[2] - b[0]) * s, (b[3] - b[1]) * s; return p.paste(inner, d / 2 - w / 2 - b[0] * s, d / 2 - h / 2, s, s)
    def g_copyright(f): return f.circ(f.g_C())
    def g_registered(f): return f.circ(f.g_R())
    def g_trademark(f): p = Pen(); p.paste(f.g_T(), 0, H * .5, .5, .5); return p.paste(f.g_M(), f.w(444) * .5 + 40, H * .5, .5, .5)
    def g_degree(f): p = Pen(); return p.paste(f.small(f.w(230), 230), 0, H - 230)
    def g_ordfeminine(f): p = Pen(); p.paste(f.g_a(), 0, 340, .68, .68); return p.rect(0, 250, f.w(388) * .68, 250 + f.T * .6)
    def g_ordmasculine(f): p = Pen(); p.paste(f.g_o(), 0, 340, .68, .68); return p.rect(0, 250, f.w(402) * .68, 250 + f.T * .6)
    def sup(f, g): p = Pen(); return p.paste(g, 0, H * .42, .58, .58)
    def g_onesuperior(f): return f.sup(f.g_one())
    def g_twosuperior(f): return f.sup(f.g_two())
    def g_threesuperior(f): return f.sup(f.g_three())
    def frac(f, a, b): p = Pen(); w = f.fw() * .58; p.paste(a, 0, H * .42, .58, .58); p.paste(b, w + 190, 0, .58, .58); D = f.D * .72; return p.diag(w - 30, 0, w + 190, H, D)
    def g_onequarter(f): return f.frac(f.g_one(), f.g_four())
    def g_onehalf(f): return f.frac(f.g_one(), f.g_two())
    def g_threequarters(f): return f.frac(f.g_three(), f.g_four())
    def g_exclamdown(f): p = f.g_exclam(); return p.flip180(f.d_(), X)
    def g_questiondown(f): p = f.g_question(); return p.flip180(f.w(388), X)
    def chev(f, x, p): D = f.T * .95; a = Pen.dw(110, 170, D); p.diag(x, 262, x + 118 * f.wide, 432, D); p.diag(x + 118 * f.wide, 92, x, 262, D); return p
    def g_guilsinglleft(f): return f.chev(0, Pen())
    def g_guillemotleft(f): return f.chev(170 * f.wide, f.chev(0, Pen()))
    def g_guilsinglright(f): p = f.g_guilsinglleft(); return p.mirror(p.box()[2])
    def g_guillemotright(f): p = f.g_guillemotleft(); return p.mirror(p.box()[2])
    def g_logicalnot(f): w, T = f.w(400), f.T; return Pen().rect(0, 340, w, 340 + T).rect(w - T, 200, w, 340 + T)
    def g_softhyphen(f): return f.g_hyphen()
    # arrows for key caps, a tick and a cross
    def arrow(f, a):
        p = Pen(); c = np.array([250., 350.]); R = lambda v: c + np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)]); t = f.T * .55; h = 175
        p.poly([R(q) for q in [(-230, t), (100, t), (100, -t), (-230, -t)]]); u = f.T * 1.35; p.poly([R(q) for q in [(240, 0), (240 - h, h), (240 - h - u * .72, h - u * .72 + 20), (240 - u * 1.45, 0), (240 - h - u * .72, -h + u * .72 - 20), (240 - h, -h)]]); return p
    def g_arrowright(f): return f.arrow(0)
    def g_arrowup(f): return f.arrow(math.pi / 2)
    def g_arrowleft(f): return f.arrow(math.pi)
    def g_arrowdown(f): return f.arrow(-math.pi / 2)
    def g_check(f): p = Pen(); t = f.V * 1.05; p.poly([(0, 300), (t * .72, 300 + t * .72), (190, 110 + t * 1.42), (460, 380 + t * 1.42), (460 + t * .72, 380 + t * .70), (190, 110)]); return p
    def g_cross(f): p = Pen(); D = f.V * .95; a = Pen.dw(400, 400, D); w = 470; p.diag(0, 120, w - a, 590, D); p.diag(w - a, 120, 0, 590, D); return p
    def g_triup(f): return Pen().poly([(0, 150), (460, 150), (230, 560)])
    def g_tridown(f): return Pen().poly([(0, 560), (460, 560), (230, 150)])
    def g_infinity(f): p = Pen(); w = f.w(360); p.ring(0, 180, w, 520, f.V, f.T, f.r(w, 340), f.k); p.ring(w - f.V, 180, 2 * w - f.V, 520, f.V, f.T, f.r(w, 340), f.k); return p
    def g_notdef(f): p = Pen(); return p.ring(0, 0, 400, H, 50, 50, (1, 1), 1.)

    # ---------------------------------------------------------------- accents, centred on x = 0, sitting above y = 0
    def acc(f, kind):
        T, V, p = f.T * .92, f.V, Pen(); D = f.T * .98
        if kind == "acute": a = Pen.dw(70, 130, D); p.diag(-60 - a / 2 + 14, 0, 40 - a / 2 + 14, 132, D)
        elif kind == "grave": a = Pen.dw(70, 130, D); p.diag(46 - a / 2, 0, -54 - a / 2, 132, D)
        elif kind in ("circ", "caron"):
            w = 236; a = Pen.dw(80, 122, D * .92); b = a * 1.05; p.diag(-w / 2, 0, -b / 2, 124, D * .92); p.diag(w / 2 - a, 0, b / 2 - a, 124, D * .92)
            if kind == "caron": p.flip180(0, 124)
        elif kind == "tilde": w = 250; q = Pen(); q.stroke(round_path([(-w / 2 + T / 2, 10), (-w / 2 + T / 2 + 8, 92), (0, 62), (w / 2 - T / 2 - 8, 32), (w / 2 - T / 2, 114)], [0, 62, 0, 62, 0], .55), T * .92, T * .92); p.add(q)
        elif kind == "dier": t = V * .98; p.rect(-52 - t, 10, -52, 10 + t); p.rect(52, 10, 52 + t, 10 + t)
        elif kind == "ring": s = 176; q = Pen(); q.ring(0, 0, s, s, f.V * .62, f.T * .62, (s * .45, s * .45), .5); p.paste(q, -s / 2, -14)
        elif kind == "macron": p.rect(-120, 30, 120, 30 + T * .9)
        elif kind == "cedil": t = f.T * .72; p.rect(-t / 2, -70, t / 2, 6); p.ring(-104, -186, 78, -56, t, t, (62, 62), f.k); p.cut(-112, -150, -40, -56 - t)
        return p
    def comp(f, base, acc, dy=None, dx=0):
        b = f.glyph(base); bb = b.box(); p = Pen(); p.add(b); a = f.acc(acc); cap = base in "AEIOUYNCSZ" or base == "D"; y = (H + 58 if cap else X + 74) if acc != "cedil" else 0
        return p.paste(a, (bb[0] + bb[2]) / 2 + dx, y if dy is None else dy)

    ACC = {"À": "A grave", "Á": "A acute", "Â": "A circ", "Ã": "A tilde", "Ä": "A dier", "Å": "A ring", "Ç": "C cedil", "È": "E grave", "É": "E acute", "Ê": "E circ", "Ë": "E dier", "Ì": "I grave", "Í": "I acute", "Î": "I circ", "Ï": "I dier", "Ñ": "N tilde",
           "Ò": "O grave", "Ó": "O acute", "Ô": "O circ", "Õ": "O tilde", "Ö": "O dier", "Ù": "U grave", "Ú": "U acute", "Û": "U circ", "Ü": "U dier", "Ý": "Y acute", "Ÿ": "Y dier", "Š": "S caron", "Ž": "Z caron",
           "à": "a grave", "á": "a acute", "â": "a circ", "ã": "a tilde", "ä": "a dier", "å": "a ring", "ç": "c cedil", "è": "e grave", "é": "e acute", "ê": "e circ", "ë": "e dier", "ì": "ı grave", "í": "ı acute", "î": "ı circ", "ï": "ı dier", "ñ": "n tilde",
           "ò": "o grave", "ó": "o acute", "ô": "o circ", "õ": "o tilde", "ö": "o dier", "ù": "u grave", "ú": "u acute", "û": "u circ", "ü": "u dier", "ý": "y acute", "ÿ": "y dier", "š": "s caron", "ž": "z caron"}
    NAMES = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine", ".": "period", ",": "comma", ":": "colon", ";": "semicolon", "!": "exclam", "?": "question", "-": "hyphen", "−": "minus",
             "–": "endash", "—": "emdash", "+": "plus", "=": "equal", "×": "multiply", "÷": "divide", "±": "plusminus", "/": "slash", "\\": "backslash", "|": "bar", "¦": "brokenbar", "_": "underscore", "(": "parenleft", ")": "parenright", "[": "bracketleft", "]": "bracketright",
             "{": "braceleft", "}": "braceright", "'": "quotesingle", '"': "quotedbl", "`": "grave", "’": "quoteright", "‘": "quoteleft", "”": "quotedblright", "“": "quotedblleft", "‚": "quotesinglbase", "„": "quotedblbase", "…": "ellipsis", "·": "periodcentered", "•": "bullet",
             "*": "asterisk", "#": "numbersign", "$": "dollar", "%": "percent", "&": "ampersand", "@": "at", "<": "less", ">": "greater", "^": "asciicircum", "~": "asciitilde", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ø": "oslash", "Ø": "Oslash", "Ð": "Eth", "ð": "eth", "Þ": "Thorn",
             "þ": "thorn", "ß": "germandbls", "µ": "mu", "¢": "cent", "£": "sterling", "¥": "yen", "€": "euro", "¤": "currency", "§": "section", "¶": "paragraph", "©": "copyright", "®": "registered", "™": "trademark", "°": "degree", "ª": "ordfeminine", "º": "ordmasculine",
             "¹": "onesuperior", "²": "twosuperior", "³": "threesuperior", "¼": "onequarter", "½": "onehalf", "¾": "threequarters", "¡": "exclamdown", "¿": "questiondown", "‹": "guilsinglleft", "›": "guilsinglright", "«": "guillemotleft", "»": "guillemotright", "¬": "logicalnot",
             "\u00ad": "softhyphen", "→": "arrowright", "←": "arrowleft", "↑": "arrowup", "↓": "arrowdown", "✓": "check", "✕": "cross", "▲": "triup", "▼": "tridown", "∞": "infinity", "ı": "dotlessi", "\ufffd": "notdef"}
    LONE = {"´": "acute", "¨": "dier", "¸": "cedil", "¯": "macron"}

    def glyph(f, ch):
        if ch in f.cache: return f.cache[ch]
        if ch in f.ACC: b, a = f.ACC[ch].split(); p = f.comp(b, a)
        elif ch in f.LONE: p = Pen(); p.paste(f.acc(f.LONE[ch]), 120, 0 if ch == "¸" else X + 74)
        elif ch in f.NAMES: p = getattr(f, "g_" + f.NAMES[ch])()
        elif ch.isalpha() and ord(ch) < 128: p = getattr(f, "g_" + ch)()
        else: raise KeyError(ch)
        f.cache[ch] = p; return p


ASCII = "".join(chr(c) for c in range(33, 127))
LATIN1 = "".join(chr(c) for c in range(161, 256))
EXTRA = "–—−‘’‚“”„•…€™‹›ŒœŠšŽžŸ←→↑↓✓✕▲▼∞\ufffd"
CHARSET = ASCII + LATIN1 + EXTRA

FACES = {
    "regular": dict(V=82, T=73, k=.45, r=.39),
    "medium": dict(V=100, T=88, k=.45, r=.39),
    "bold": dict(V=130, T=112, k=.45, r=.41),
    "display": dict(V=178, T=146, wide=1.42, k=.40, r=.33, caps_only=True, grow=.55, track=22),
}
def make(name): return Face(name, **FACES[name])


# ---------------------------------------------------------------- spacing: equal optical white on both sides, then pair kerning from the same measure
TAB = set("0123456789")
def profile(p, y0, y1):
    """Ink edges per row between y0 and y1 (units): distance of the leftmost and rightmost ink from the glyph box, large where the row is empty."""
    bx = p.box(); rows = p.m[Y0 + CH - int(y1):Y0 + CH - int(y0), bx[0] - X0:bx[2] - X0] > 127; w = rows.shape[1]; has = rows.any(1)
    l = np.where(has, rows.argmax(1), 10 ** 4).astype(float); r = np.where(has, rows[:, ::-1].argmax(1), 10 ** 4).astype(float); return l, r, w
def zone(ch):
    if ch.isupper() or ch.isdigit() or ch in "$%&?!#@€£¥()[]{}/\\|": return 0, H
    return 0, X
class Metrics:
    def __init__(m, face, chars, white=None, depth=78):
        m.f, m.depth = face, depth; m.white = white if white is not None else 96 - (face.V - 100) * .26 + face.track; m.adv, m.lsb, m.prof = {}, {}, {}
        for ch in chars:
            p = face.glyph(ch); y0, y1 = zone(ch); l, r, w = profile(p, y0, y1); b = p.box()
            if ch in "'\"’‘“”*°´`¨¯^ªº¹²³™": l, r, w = profile(p, H - 260, H)
            if ch in ".,;:…·•-–—−_~=+<>×÷±¬«»‹›\u00ad": sl = sr = m.white * (.50 if ch in ".,;:…·" else .62)
            else:
                L, R = np.minimum(l, depth).mean(), np.minimum(r, depth).mean(); sl, sr = max(m.white - L, m.white * .10), max(m.white - R, m.white * .10)
            m.lsb[ch] = sl - b[0]; m.adv[ch] = sl + sr + w
        fw = round(face.fw() + m.white * 1.24); m.tab = {}                                                         # tabular figures for timers and counters: pen offset inside one fixed advance
        for c in TAB:
            if c in m.adv: b = face.glyph(c).box(); m.tab[c] = ((fw - (b[2] - b[0])) / 2 - b[0], fw)
        m.adv[" "] = 232 * (1 + (face.wide - 1) * .5)
        for ch in chars:
            l, r, w = profile(face.glyph(ch), -DSC, ASC); b = face.glyph(ch).box(); m.prof[ch] = (l + m.lsb[ch] + b[0], m.adv[ch] - (m.lsb[ch] + b[0] + w) + r)
    def kern(m, a, b):
        """Extra advance between a and b (negative = tighter) so the white between them matches the standard."""
        _, r = m.prof[a]; l, _ = m.prof[b]; y0, y1 = max(zone(a)[0], zone(b)[0]), min(max(zone(a)[1], 1), max(zone(b)[1], 1)); lo, hi = ASC - y1, ASC - y0
        gap = np.minimum(r, 900) + np.minimum(l, 900); near = gap.min(); g = gap[lo:hi]; d = m.depth * 1.75
        white = np.minimum(np.minimum(r[lo:hi], 900) + np.minimum(l[lo:hi], 900), near + d).mean(); target = m.white * 2
        k = (target - white) * .50
        k = max(k, m.white * .62 - near)                 # never let the shapes come closer than this
        k = max(k, -105); return int(round(k)) if k < -9 else (int(round(min(k, 40))) if k > 14 else 0)


def line(face, met, text, size, kern=True):
    """Anti-aliased one-line proof at `size` pixels per em, white on black."""
    S = 4; k = size * S / 1000.; x = 40.; W = int((sum(met.adv.get(c, 250) for c in text) + 200) * k) + 8; Ht = int(1500 * k); im = np.zeros((Ht, W), np.uint8); prev = None
    for ch in text:
        if ch == " ": x += met.adv[" "]; prev = None; continue
        if prev and kern: x += met.kern(prev, ch)
        g = face.glyph(ch).m; M = np.array([[k, 0, (x + met.lsb[ch] + X0) * k], [0, k, 0]], np.float32); im = np.maximum(im, cv2.warpAffine(g, M, (W, Ht), flags=cv2.INTER_AREA)); x += met.adv[ch]; prev = ch
    im = im[:, :int((x + 60) * k)]; return cv2.resize(im, (max(1, im.shape[1] // S), max(1, im.shape[0] // S)), interpolation=cv2.INTER_AREA)

def sheet(rows, width=1900, bg=(24, 22, 20)):
    ims = []
    for im in rows:
        ys = np.nonzero(im.max(1) > 20)[0]; a, b = (ys[0], ys[-1] + 1) if len(ys) else (0, 10); im = im[max(0, a - 6):b + 10]; c = np.zeros((im.shape[0], width), np.uint8); w = min(width - 20, im.shape[1]); c[:, 20:20 + w] = im[:, :w]; ims.append(c)
    a = np.concatenate(ims).astype(float)[..., None] / 255; return (np.array(bg) * (1 - a) + np.array([236, 240, 242]) * a).astype(np.uint8)

if __name__ == "__main__":
    import sys
    out = sys.argv[1]; rows = []
    want = sys.argv[2].split(",") if len(sys.argv) > 2 else ["medium"]
    for n in want:
        f = make(n); chars = [c for c in CHARSET if not (f.caps_only and c.islower() and c.isalpha())]; m = Metrics(f, chars)
        big = 100
        rows += [line(f, m, t, big) for t in ["ABCDEFGHIJKLMNOPQRSTU", "VWXYZ 0123456789 $&?!%#@"]]
        if not f.caps_only: rows += [line(f, m, t, big) for t in ["abcdefghijklmnopqrstuvwxyz", "Hamburgefonstiv Quickly jumped"]]
        rows += [line(f, m, t, 44) for t in ["$2,850   0:35.2   30 | 180   WAVE 3 / 10   100", "VALUE CENTER   SURVIVAL - WAVE 3   LIMITED QUANTITIES"]]
        if not f.caps_only: rows += [line(f, m, t, 23) for t in ["Primary Weapon   Secondary Weapon   Grenade   Claymore   Interact / Use   Reload   Crouch / Slide   Enemies: 27   Next Wave: 0:20"]]
    cv2.imwrite(out, sheet(rows))

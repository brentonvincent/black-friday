"""Our marks and lettering tools: Value Center tag logo, wordmark, player emblem (cart in crosshair), Liquidator percent, a hand-drawn stroke alphabet, stencils, torn paper, drink can. System python 3."""
from design import *
import letters as L

# ---------------------------------------------------------------- Value Center: the official outlines (art/map/logo_outline.json, the same shapes as the building signs)
def _official():
    import importlib.util as iu; s = iu.spec_from_file_location("vc_logo", os.path.join(HERE, "..", "map", "logo.py")); m = iu.module_from_spec(s); s.loader.exec_module(m); f = lambda cs: [np.asarray(c, float) * (1, -1) for c in cs]
    return {k: f(v) for k, v in m.layout().items()}, {k: f(m.load(k)) for k in ("tag", "value", "center", "superstore", "tagline")}
LOGO, MARK = _official()                                                   # placed next to each other / each at its own origin; unit = cap height, y down, baseline 0
def tag_mark(p, x, y, h, tag=ORANGE):
    """The swinging tag alone, centered in a slot h high and .78 h wide. The V and the hole show whatever is behind. Returns the slot width."""
    p.path(L.d(L.fit(MARK["tag"], x, y, h * .78, h)), tag, ex='fill-rule="evenodd"'); return h * .78
def wordmark(p, x, y, h, ink=CREAM, tag=ORANGE, an="start", w=None):
    """Tag and Value Center on one line without SUPERSTORE (small sizes). h = cap height, y = baseline. Returns the width."""
    c = {k: LOGO[k] for k in ("tag", "value", "center")}; b = L.box(sum(c.values(), [])); k = h if not w else min(h, w / b[2]); X = x - b[0] * k - b[2] * k * dict(start=0, middle=.5, end=1)[an]
    for n, q in c.items(): p.path(L.d(L.move(L.scale(q, k), X, y)), tag if n == "tag" else ink, ex='fill-rule="evenodd"')
    return b[2] * k
def store_logo(p, x, y, w, h, ink=CREAM, tag=ORANGE, parts=("tag", "value", "center", "superstore")):
    """The full logo, as large as it fits into the box, centered."""
    b = L.box(sum((LOGO[k] for k in parts), [])); k = min(w / b[2], h / b[3]); X, Y = x + (w - b[2] * k) / 2 - b[0] * k, y + (h - b[3] * k) / 2 - b[1] * k
    for n in parts: p.path(L.d(L.move(L.scale(LOGO[n], k), X, Y)), tag if n == "tag" else ink, ex='fill-rule="evenodd"')
def store_stack(p, x, y, w, h, ink=CREAM, tag=ORANGE):
    """The same shapes stacked: tag, Value, Center, SUPERSTORE."""
    q = {}; ce = lambda n, Y, k=1.0: L.move(L.scale(MARK[n], k), -(L.box(MARK[n])[0] + L.box(MARK[n])[2] / 2) * k, Y); q["value"] = ce("value", 0); q["center"] = ce("center", 1.26); q["superstore"] = ce("superstore", 1.78, .245); t = MARK["tag"]; b = L.box(t); q["tag"] = L.move(L.scale(t, 1.25), -(b[0] + b[2] / 2) * 1.25, -1.30 - (b[1] + b[3]) * 1.25)
    b = L.box(sum(q.values(), [])); k = min(w / b[2], h / b[3])
    for n, c in q.items(): p.path(L.d(L.move(L.scale(c, k), x + (w - b[2] * k) / 2 - b[0] * k, y + (h - b[3] * k) / 2 - b[1] * k)), tag if n == "tag" else ink, ex='fill-rule="evenodd"')
def rounded(p, t, x, y, h, col, font="interb", track=0, w=None, bold=.038, an="start", cy=None):
    """Bold rounded grotesque: outlines with round joins. h = cap height (smaller when w is the limit), y = baseline or cy = middle of the capitals; returns the width."""
    c = L.word(t, font, 200, track); cap = L.box(L.word("H", font, 200))[3]; k = h / (cap * (1 + bold)); c = L.scale(c, k); b = L.box(c)
    if w and b[2] > w: c = L.scale(c, w / b[2]); h *= w / b[2]; b = L.box(c)
    c = L.move(c, x - b[0] - (b[2] / 2 if an == "middle" else b[2] if an == "end" else 0), y if cy is None else cy + h / 2); p.path(L.d(c), col, stroke=col, sw=h * bold); return b[2]

# ---------------------------------------------------------------- players: shopping cart inside a crosshair
def cart(p, x, y, s, col="#fff", bg=None, sw=5.2, grid=True):
    """Side view of a cart in a 100 x 100 box."""
    g = f'<g transform="translate({x} {y}) scale({s / 100})" fill="none" stroke="{col}" stroke-linejoin="round" stroke-linecap="round" stroke-width="{sw}">'
    g += '<path d="M3 17H15Q18 17 19 20L32 66Q33 70 37 70H86"/><path d="M21.500 29L95 35L84 60H30.500"/>'
    if grid: g += f'<g stroke-width="{sw * .62}"><path d="M25 40L91 44M28 50L88 52"/><path d="M36 31L41 59M50 32L52.500 59M64 33L64 59M79 34L74 59"/></g>'
    p.add(g + f'<circle cx="41" cy="82" r="6.200" fill="{bg or "none"}"/><circle cx="80" cy="82" r="6.200" fill="{bg or "none"}"/><path d="M35 70L41 76M86 70L80 76"/></g>')
def crosshair(p, x, y, r, col="#fff", w=.085, gap=.30, tick=.34):
    """Ring with four ticks that cross it."""
    p.circ(x, y, r, None, stroke=col, sw=r * w); [p.line(x + a * r * (1 - tick), y + b * r * (1 - tick), x + a * r * (1 + tick * .62), y + b * r * (1 + tick * .62), col, r * w * 1.15) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
def emblem(p, x, y, r, col="#fff", bg=None): crosshair(p, x, y, r, col); cart(p, x - r * .60, y - r * .60, r * 1.16, col, bg)

# ---------------------------------------------------------------- Liquidators: percent sign from two bullet holes and a slash
def hole(p, x, y, r, col, seed=1, cracks=True):
    """Punched metal: ragged ring, lip and short cracks."""
    g = random.Random(seed); n = 34; a = [(1 + g.uniform(-.13, .16)) for _i in range(n)]; b = [(.50 + g.uniform(-.07, .07)) for _i in range(n)]
    P = lambda q: "M" + "L".join(f"{x + r * q[i] * math.cos(2 * math.pi * i / n):.2f} {y + r * q[i] * math.sin(2 * math.pi * i / n):.2f}" for i in range(n)) + "Z"
    d = P(a) + P(b)
    if cracks:
        for i in range(7): t = 2 * math.pi * (i + g.uniform(-.25, .25)) / 7; q = r * g.uniform(1.25, 1.62); w = .085; d += f"M{x + r * .9 * math.cos(t - w):.2f} {y + r * .9 * math.sin(t - w):.2f}L{x + q * math.cos(t):.2f} {y + q * math.sin(t):.2f}L{x + r * .9 * math.cos(t + w):.2f} {y + r * .9 * math.sin(t + w):.2f}Z"
    p.path(d, col, ex='fill-rule="evenodd"')
def percent(p, x, y, s, col="#fff", seed=3, cracks=True):
    """s = height; the slash is a blade cut with chipped ends."""
    k = s / 100; P = lambda q: "M" + "L".join(f"{x + a * k:.2f} {y + b * k:.2f}" for a, b in q) + "Z"
    p.path(P([(66, 0), (82, 3), (73, 21), (70, 24), (63, 40), (35, 92), (30, 100), (17, 97), (22, 86), (27, 80), (46, 42), (55, 24)]), col); hole(p, x + 21 * k, y + 27 * k, 17.5 * k, col, seed, cracks); hole(p, x + 78 * k, y + 73 * k, 17.5 * k, col, seed + 1, cracks)

# ---------------------------------------------------------------- hand printing, one stroke per line; ~ = curved
_G = {"A": "0 1,.48 0,1 1|.2 .64,.82 .62", "B": ".05 0,.05 1|~.05 0,.7 .05,.8 .25,.5 .46,.05 .48|~.05 .48,.75 .5,.9 .75,.6 .98,.05 1", "C": "~.95 .15,.55 0,.1 .3,.05 .65,.4 1,.95 .88", "D": ".05 0,.05 1|~.05 0,.7 .1,.95 .5,.7 .92,.05 1", "E": ".9 0,.05 0,.05 1,.92 1|.05 .5,.7 .48", "F": ".9 0,.05 0,.05 1|.05 .48,.7 .46", "G": "~.92 .15,.5 0,.08 .35,.1 .75,.5 1,.92 .85,.92 .55|.92 .55,.55 .55", "H": ".05 0,.05 1|.9 0,.9 1|.05 .5,.9 .48", "I": ".5 0,.5 1", "J": "~.8 0,.8 .7,.5 1,.1 .8", "K": ".05 0,.05 1|.85 0,.05 .55,.9 1", "L": ".05 0,.05 1,.85 1", "M": "0 1,.1 0,.5 .65,.9 0,1 1", "N": ".05 1,.05 0,.9 1,.9 0", "O": "~.5 0,.08 .3,.1 .75,.5 1,.92 .7,.9 .25,.45 0", "P": ".05 1,.05 0|~.05 0,.75 .05,.85 .3,.5 .55,.05 .56", "Q": "~.5 0,.08 .3,.1 .75,.5 1,.92 .7,.9 .25,.45 0|.6 .7,1 1.08", "R": ".05 1,.05 0|~.05 0,.75 .05,.85 .3,.5 .52,.05 .54|.4 .54,.9 1", "S": "~.88 .12,.5 0,.12 .2,.3 .45,.75 .6,.85 .85,.45 1,.05 .88", "T": "0 0,1 .02|.5 0,.5 1", "U": "~.05 0,.08 .75,.45 1,.85 .75,.9 0", "V": "0 0,.48 1,1 0", "W": "0 0,.25 1,.5 .35,.78 1,1 0", "X": "0 0,.95 1|.95 0,0 1", "Y": "0 0,.5 .5|1 0,.35 1", "Z": ".05 0,.92 0,.05 1,.95 1",
      "0": "~.5 0,.12 .3,.14 .75,.5 1,.86 .7,.86 .25,.45 0", "1": ".2 .2,.5 0,.5 1", "2": "~.08 .2,.5 0,.88 .25,.5 .6,.05 1|.05 1,.95 1", "3": "~.1 .1,.55 0,.85 .22,.45 .46|~.45 .46,.9 .6,.8 .92,.4 1,.05 .88", "4": ".7 1,.7 0,.05 .68,.98 .68", "5": ".88 0,.15 0,.12 .42|~.12 .42,.6 .36,.92 .65,.6 1,.08 .9", "6": "~.8 .02,.3 .3,.08 .7,.4 1,.88 .8,.6 .5,.12 .65", "7": ".05 0,.95 0,.4 1", "8": "~.5 .46,.15 .25,.5 0,.85 .22,.5 .46,.08 .75,.5 1,.92 .75,.5 .46", "9": "~.85 .3,.5 .55,.12 .3,.45 0,.85 .25,.8 .6,.55 1",
      ".": ".1 .97,.16 1", ",": ".2 .92,.08 1.14", "!": ".3 0,.26 .66|.24 .95,.28 1", "?": "~.08 .2,.5 0,.9 .22,.52 .5,.48 .7|.46 .95,.5 1", "'": ".2 0,.14 .24", "-": ".12 .54,.8 .52", "/": ".85 0,.1 1", "%": ".9 0,.08 1|~.2 .05,.05 .2,.22 .35,.38 .18,.2 .05|~.8 .65,.62 .8,.8 .97,.96 .8,.8 .65", "$": "~.88 .16,.5 .05,.14 .25,.3 .46,.75 .58,.85 .82,.45 .96,.08 .84|.5 -.1,.48 1.1", "&": "~.95 1,.3 .35,.45 0,.68 .2,.12 .7,.4 1,.9 .6", ":": ".2 .3,.24 .34|.2 .8,.24 .84", "+": ".45 .22,.45 .8|.14 .52,.78 .5", "(": "~.5 -.05,.2 .5,.5 1.05", ")": "~.1 -.05,.42 .5,.1 1.05", "\"": ".12 0,.1 .22|.42 0,.4 .22", "=": ".1 .4,.8 .38|.1 .64,.8 .62", ">": ".1 .2,.8 .5,.12 .8", "x": ".1 .4,.8 1|.8 .4,.1 1"}
_NW = {"I": .34, "1": .5, ".": .22, ",": .24, "!": .34, "'": .22, ":": .3, "M": .92, "W": .98, "-": .55, " ": .42, "(": .4, ")": .4, "\"": .38, "J": .6, "L": .6, "E": .64, "F": .62}
def hand(p, x, y, t, h, col="#1c2a55", sw=None, seed=0, an="start", slant=.08, jit=.045, op=None):
    """Block capitals by hand; y = baseline. Returns the width."""
    r = random.Random(seed + len(t)); out = []; X = 0
    for ch in re.sub(r"[A-Za-z]+", lambda m: m[0] if m[0] == "x" else m[0].upper(), str(t)):      # a lone x is a times sign
        w = _NW.get(ch, .72) * h * .84; dy = r.uniform(-.05, .05) * h; k = r.uniform(.94, 1.06)
        for s in _G.get(ch, _G.get(ch.upper(), "")).split("|") if ch != " " else []:
            cv = s.startswith("~"); q = [tuple(map(float, a.split())) for a in s.lstrip("~").split(",")]; q = [((a + r.uniform(-jit, jit)) * w * k, (b - 1 + r.uniform(-jit, jit) * .8) * h * k + dy) for a, b in q]; q = [(X + a - b * slant, b) for a, b in q]
            if cv and len(q) > 2: z = [q[0]] + q + [q[-1]]; d_ = f"M{q[0][0]:.2f} {q[0][1]:.2f}" + "".join(f"C{z[i][0] + (z[i + 1][0] - z[i - 1][0]) / 6:.2f} {z[i][1] + (z[i + 1][1] - z[i - 1][1]) / 6:.2f} {z[i + 1][0] - (z[i + 2][0] - z[i][0]) / 6:.2f} {z[i + 1][1] - (z[i + 2][1] - z[i][1]) / 6:.2f} {z[i + 1][0]:.2f} {z[i + 1][1]:.2f}" for i in range(1, len(z) - 2))
            else: d_ = "M" + "L".join(f"{a:.2f} {b:.2f}" for a, b in q)
            out.append(d_)
        X += w + h * (.17 if ch != " " else 0)
    X -= h * .17; dx = x - (X / 2 if an == "middle" else X if an == "end" else 0); p.add(f'<path d="{"".join(out)}" transform="translate({dx:.2f} {y:.2f})" fill="none" stroke="{col}" stroke-width="{sw or h * .11}" stroke-linecap="round" stroke-linejoin="round"' + (f' opacity="{op}"' if op else "") + "/>"); return X

# ---------------------------------------------------------------- stencil, spray and paper
def stencil(p, lines, x, y, w, h, col, font="cond", gap=.10, bridge=.075, f=None):
    """Lines of cut-out letters filling the box; letters with closed shapes get bridges."""
    hh = (h - (len(lines) - 1) * h * gap / len(lines)) / len(lines); g = []; m = uid(); bars = []
    for i, t in enumerate(lines):
        Y = y + i * (hh + h * gap / len(lines)); full = L.word(t, font, 200); bx = L.box(full); sx, sy = w / bx[2], hh / bx[3]; pen = 0
        for ch in t:
            c = L.word(ch, font, 200)if ch != " " else None; a0 = L._raw(t[:pen], font, 0)[1] * .2 if pen else 0; pen += 1
            if ch in "OQD0RAPB4689&%" and c: b = L.box(c); cx = x + (a0 + b[0] + b[2] * (.5 if ch not in "RPB" else .52) - bx[0]) * sx; bw = 200 * bridge * sx; bars.append(f'<rect x="{cx - bw / 2:.1f}" y="{Y - 2:.1f}" width="{bw:.1f}" height="{hh + 4:.1f}" fill="#000"/>')
        g.append(f'<path d="{L.d(L.fit(full, x, Y, w, hh, True))}"/>')
    p.df.append(f'<mask id="{m}" maskUnits="userSpaceOnUse" x="{x - 9}" y="{y - 9}" width="{w + 18}" height="{h + 18}"><rect x="{x - 9}" y="{y - 9}" width="{w + 18}" height="{h + 18}" fill="#fff"/>{"".join(bars)}</mask>'); p.add(f'<g fill="{col}" mask="url(#{m})"' + (f' filter="{f}"' if f else "") + ">" + "".join(g) + "</g>")
def spray(p, amt=3.0, seed=1, freq=.09, holes=.0):
    """Filter: fuzzy, uneven paint edge."""
    i = uid(); p.df.append(f'<filter id="{i}" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="3" seed="{seed}" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="{amt * 2}" xChannelSelector="R" yChannelSelector="G" result="d"/><feGaussianBlur in="d" stdDeviation="{amt * .16}" result="e"/><feTurbulence type="fractalNoise" baseFrequency="{freq * 4.5}" numOctaves="3" seed="{seed + 5}" result="m"/><feColorMatrix in="m" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 6 0 0 {-.75 - holes}" result="k"/><feComposite in="e" in2="k" operator="in"/></filter>'); return f"url(#{i})"
def torn(w, h, seed=0, amp=6, inset=8, sides="trbl", step=5):
    """Outline of a torn sheet; untouched sides stay straight."""
    r = np.random.default_rng(seed)
    def edge(n):
        m = max(int(n / step), 4); t = np.linspace(.012, .988, m); y = np.zeros(m)
        for o, a in ((3, 1.), (7, .7), (17, .42), (41, .28), (90, .16)): y += np.interp(t, np.linspace(0, 1, o + 2), r.normal(0, 1, o + 2)) * a
        return t, y * amp
    out = []
    for s in "trbl":
        t, y = edge(w if s in "tb" else h); y = np.abs(y) * .9 if s in sides else y * 0; q = inset if s in sides else 1.0
        out += [(a * w, q + b) if s == "t" else (w - q - b, a * h) if s == "r" else (w - a * w, h - q - b) if s == "b" else (q + b, h - a * h) for a, b in zip(t, y)]
    x0, y0 = (inset if "l" in sides else 1), (inset if "t" in sides else 1); x1, y1 = w - (inset if "r" in sides else 1), h - (inset if "b" in sides else 1); return [(min(max(a, x0), x1), min(max(b, y0), y1)) for a, b in out]
def paper(p, w, h, seed, col="#f1ead8", amp=6, inset=8, sides="trbl", core="#fbf8f0"):
    """Torn sheet: pale fibre edge, then the printed face. Returns a clip for the print."""
    a = torn(w, h, seed, amp, inset, sides); b = torn(w, h, seed + 71, amp * .8, inset + 3.5, sides); P = lambda q: '<path d="M' + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + 'Z"/>'; p.poly(a, core); o = p.clip(P(a)); c = p.clip(P(b)); p.df[-1] = p.df[-1].replace("<clipPath ", f'<clipPath clip-path="{o}" ', 1); p.rect(0, 0, w, h, col, clip=c); return c

# ---------------------------------------------------------------- Rush Hour energy drink
def rush_word(p, x, y, w, h, hi="#fff"):
    c = L.fit(L.skew(L.word("RUSH", "interbi", 200, -8), .16), x, y, w * .93, h * .56, True); p.logo(c, [("#12060a", None, 0, h * .028, h * .040), (p.lin(["#ff5a2a", "#e0141e"]), None, 0, 0, 0)]); c = L.fit(L.skew(L.word("HOUR", "interbi", 200, -8), .16), x + w * .07, y + h * .585, w * .93, h * .415, True); p.logo(c, [("#12060a", None, 0, h * .028, h * .040), (hi, None, 0, 0, 0)])
def rush_label_art(p, W, H, small=True):
    """Label all the way around; the front is the middle third."""
    p.rect(0, 0, W, H, p.lin(["#0b1230", "#05070f", "#1a0710"])); c = p.clip(f'<rect x="0" y="0" width="{W}" height="{H}"/>')
    for i in range(3): p.img("light_trails", W * (i / 3) - 1, 0, W / 3 + 2, H, cover=True, op=.92, clip=c, flip=i % 2 == 1, al="xMidYMax")
    p.rect(0, 0, W, H, p.lin([(0, "#05070f", .85), (.45, "#05070f", .10), (1, "#05070f", .55)])); p.rect(0, 0, W, H * .035, "#c9ced6"); p.rect(0, H * .965, W, H * .035, "#c9ced6"); k = 1 if small else .80; w = W * .31 * k; x = (W - w) / 2; rush_word(p, x, H * (.16 + .03 * (1 - k) / .2), w, H * .36 * (.5 + .5 * k)); p.text(W / 2, H * .605, "ENERGY DRINK", H * .052 * k, "#ffd9a0", "inter", 800, ls=H * .008 * k); p.path(f"M{x} {H * .635}H{x + w}", None, stroke="#ff5a2a", sw=H * .006); p.text(W / 2, H * .70, "Get there before everyone.", H * .036 * k, "#fff", "inter", 600, it=True); p.text(W / 2, H * .935, "16 FL OZ (473 mL)", H * .034, "#fff", "inter", 700)
    if small: p.nutrition(W * .035, H * .10, W * .17, "rush", rows=[("Total Carbohydrate", "54 g", 0, 700), ("Total Sugars", "52 g", 5, 400), ("Sodium", "180 mg", 0, 700), ("Caffeine", "160 mg", 0, 700), ("Vitamin B6", "4 mg", 0, 400)]); p.barcode(W * .80, H * .73, W * .15, H * .19, "rush"); y = p.para(W * .765, H * .13, W * .215, "Contains caffeine, sugar and unearned confidence. Not for children, pets or people already in a hurry.", H * .034, "#fff", "inter", 600); p.para(W * .765, y + H * .015, W * .215, "Ingredients: carbonated water, sugar, citric acid, taurine, caffeine, flavor, color.", H * .027, "#c9ced6", "inter", 500)
def can(p, x, y, h, turn=0):
    """A lit drink can for posters and the vending machine. Width = .42 h."""
    w = h * .42; q = Page(w * 3.1, h * .86); rush_label_art(q, q.w, q.h, False); b = p.clip(f'<path d="M{x + w * .10} {y + h * .03}H{x + w * .90}L{x + w} {y + h * .10}V{y + h * .93}Q{x + w} {y + h * .955} {x + w * .93} {y + h * .97}L{x + w * .88} {y + h * .995}H{x + w * .12}L{x + w * .07} {y + h * .97}Q{x} {y + h * .955} {x} {y + h * .93}V{y + h * .10}Z"/>'); p.add(f'<g clip-path="{b}">'); p.rect(x, y, w, h, "#b9bec7"); p.add(q.svg(q.w, q.h, x - w * 1.05, y + h * .095))
    p.rect(x, y, w, h, p.lin([(0, "#000", .72), (.10, "#000", .30), (.24, "#fff", .34), (.34, "#fff", .05), (.62, "#000", 0), (.86, "#000", .42), (1, "#000", .80)], 0, 0, 1, 0)); p.rect(x, y + h * .03, w, h * .065, p.lin([(0, "#fff", .5), (1, "#000", .25)])); p.add("</g>"); p.oval(x + w / 2, y + h * .032, w * .40, h * .020, "#d7dbe1"); p.oval(x + w / 2, y + h * .034, w * .36, h * .015, "#8e949d")

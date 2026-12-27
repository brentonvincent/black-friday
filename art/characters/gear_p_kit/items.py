"""Belongings of the players. Small things are modelled around the origin: +Y looks away from the body, Z up; place() lays them on a layer of clothes."""
import numpy as np
from shapes import *
from pieces import spl, rad, tube, rrect, circle, ring_pts, pouch


def place(fl, at, m, up=(0, 0, 1), lift=0., turn=0., out=None, soft=.012):
    """Puts a thing on a layer near `at`; it looks out of the smoothed surface there."""
    f = fl.smooth(soft); p = f.on(V3(*at)[None], lift, 24)[0]; _, n = f.dn(p[None]); n = unit(np.asarray(out, float)) if out is not None else unit(n[0]); M = frame_on(n, up); r = m.moved(M @ rot((0, 1, 0), turn), p); r.frame, r.center, r.nrm = M, p, n; return r


def hip(a, z, r=(.21, .16)): return (r[0] * np.sin(rad(a)), -.01 + r[1] * np.cos(rad(a)), z)


# ------------------------------------------------ all four
def belt_buckle(low=True): b = prism(rrect(.052, .046, .006, 1 if low else 6), .0085, .0018, 1 if low else 4, False).moved(None, (0, .0062, 0)); c = prism(rrect(.030, .024, .003, 0 if low else 5), .0050, .0012, 1 if low else 3, False).moved(None, (0, .0120, 0)); return merge([b, c])


# ------------------------------------------------ Night Manager
def radio(low=True):
    b = rbox(.056, .031, .098, .0050, 1 if low else 5, bulge=.0010, n=1 if low else 8).moved(None, (0, .0165, 0)); n = 8 if low else 40; an = lathe([(.0075, 0), (.0070, .018), (.0052, .024), (.0046, .110), (.0036, .1165), (.0003, .1175)] if low else [(.0075, 0), (.0076, .002), (.0074, .017), (.0066, .0205), (.0053, .0225), (.0049, .030), (.0046, .110), (.0040, .1150), (.0025, .1172), (.0003, .1175)], n, False, False).moved(None, (-.0185, .0165, .0480)); kn = lathe([(.0075, 0), (.0072, .0105), (.0003, .0110)] if low else [(.0076, 0), (.0076, .0090), (.0070, .0105), (.0055, .0110), (.0003, .0110)], n + 1, False, False).moved(None, (.0140, .0165, .0480)); clip = rbox(.020, .006, .062, .002, 1 if low else 3).moved(None, (0, -.0020, .010)); return merge([b, an, kn, clip])
def speaker_mic(low=True): return merge([rbox(.046, .022, .062, .0070, 1 if low else 6, bulge=.0030, n=1 if low else 8).moved(None, (0, .0130, 0)), rbox(.014, .008, .030, .002, 1 if low else 3, back=False).moved(None, (.0255, .0120, .006))])


def coil(pts, r=.0060, wire=.0018, turns=16, low=True):
    """Coiled cord: the game mesh is a tube, the fine one a real spiral."""
    c = spl(pts, 9 if low else 900)
    if low: return sweep(c, circle(r, 5), up=(0, 1, .2), caps=False)
    T, S_, U = frames_along(c, (0, 1, .2)); a = np.linspace(0, turns * 2 * np.pi, len(c)); w = sm(np.minimum(np.arange(len(c)), np.arange(len(c))[::-1]) / 40.); q = c + (S_ * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * ((r - wire) * w)[:, None]; return sweep(q, circle(wire, 10), up=(0, 1, .2), caps=False)


def key(length=.052, bow=.0125, low=True, kind=0):
    a = np.linspace(rad(120), rad(-240 + 120 + 240 - 300), 7 if low else 30) if False else np.linspace(rad(115), rad(-295 + 180 + 180), 2); n = 8 if low else 32; t = np.linspace(rad(-58), rad(238), n); head = [(bow * np.cos(x) * (1.0 if kind else .92), bow * np.sin(x)) for x in t]; w = .0042; L = -length; te = [(-w, -.013), (-w, L + .004), (-w * .2, L), (w * .7, L + .002)] if low else [(-w, -.013), (-w, L + .004), (-w * .2, L), (w * .7, L + .002), (w * .7, L + .006), (w * .3, L + .009), (w, L + .012), (w * .5, L + .016), (w, L + .019), (w * .4, L + .023), (w, L + .027)]; o = np.array(head + te + [(w, -.013)]); return prism(o, .0022, .0004, 1, True)
def carabiner(low=True): n = 12 if low else 90; a = np.linspace(0, 2 * np.pi, n, endpoint=False); q = np.stack([.0150 * np.cos(a) * (1 + .25 * np.sin(a)), 0 * a, .0270 * np.sin(a)], 1); return sweep(q, circle(.0028, 4 if low else 14), up=(0, 1, 0), closed_path=True)


def keys(low=True):
    """Snap hook on the belt, ring, five keys and a tag."""
    m = [carabiner(low).moved(None, (0, .0060, -.014))]; n = 10 if low else 80; a = np.linspace(0, 2 * np.pi, n, endpoint=False); m.append(sweep(np.stack([.0165 * np.cos(a), .0030 * np.sin(a), .0165 * np.sin(a)], 1), circle(.0011, 3 if low else 10), up=(0, 1, 0), closed_path=True).moved(rot((0, 0, 1), 62), (0, .0070, -.0530)))
    for i, (tilt, turn, ln, k) in enumerate(((-26, 12, .052, 0), (-11, -16, .058, 1), (3, 10, .050, 0), (17, -8, .060, 1), (31, 14, .048, 0))): m.append(key(ln, .0118 + .001 * k, low, k).moved(rot((0, 1, 0), -tilt) @ rot((0, 0, 1), turn), V3(0, .0075 + .0021 * i, -.0665) + V3(np.sin(rad(tilt)) * -.0040, 0, -.004)))
    tag = prism(rrect(.020, .040, .004, 1 if low else 6), .0030, .0008, 1 if low else 3).moved(rot((0, 1, 0), 22) @ rot((0, 0, 1), -10), (-.0190, .0060, -.0860)); return merge(m + [tag])


def badge(low=True): return prism(rrect(.078, .027, .0035, 1 if low else 6), .0032, .0007, 1 if low else 4, False).moved(None, (0, .0010, 0))


# ------------------------------------------------ Stocker
def cutter(low=True):
    """Leather holder with a box cutter in it."""
    h = rbox(.040, .017, .070, .0045, 1 if low else 5, bulge=.0015, n=1 if low else 8).moved(None, (0, .0090, -.020)); k = rbox(.0230, .0095, .074, .0030, 1 if low else 5, n=1 if low else 8).moved(None, (.001, .0095, .0210)); s_ = rbox(.0085, .0045, .0150, .0015, 1 if low else 3, back=False).moved(None, (.001, .0150, .0370)); return merge([h, weld(k), weld(s_)])


def tape(low=True):
    """Roll of packing tape on a loop of webbing at the belt."""
    n = 18 if low else 120; w, ro, ri = .0235, .0530, .0385; pr = [(ri, -w), (ro, -w), (ro, w), (ri, w), (ri, -w)] if low else [(ri, -w + .0008), (ri + .0008, -w), (ro - .0008, -w), (ro, -w + .0008), (ro, w - .0008), (ro - .0008, w), (ri + .0008, w), (ri, w - .0008), (ri, -w + .0008)]; m = lathe(pr, n, False, False).moved(rot((1, 0, 0), -90), (0, .0260, -.0750)); lp = spl([(0, .0010, .0250), (0, .0010, -.0250), (0, .0060, -.0395), (0, .0260, -.0400), (0, .0500, -.0395), (0, .0570, -.0240), (0, .0420, -.0020), (0, .0090, .0200)], 10 if low else 90); return merge([m, sweep(lp, rrect(.0240, .0022, .0006, 0 if low else 3), up=(0, 1, 0) if False else (0, 0, -1))])


def price_gun(low=True):
    """Hand labeller, nose to +X, handle down; thickness along Y."""
    B = np.array([(-.066, .004), (-.060, .046), (-.040, .056), (.012, .056), (.040, .044), (.066, .020), (.070, .002), (.052, -.006), (.004, -.006), (-.004, -.010), (-.030, -.090), (-.040, -.096), (-.058, -.090), (-.062, -.080), (-.044, -.016)]); T = np.array([(.012, -.006), (.024, -.012), (.006, -.070), (-.004, -.078), (-.010, -.072)]); R_ = [(-.020 + .030 * np.cos(x), .050 + .030 * np.sin(x)) for x in np.linspace(0, 2 * np.pi, 12 if low else 60, endpoint=False)]
    if not low: B = _rounded(B, .005, 6); T = _rounded(T, .003, 5)
    m = [prism(B, .030, .0035, 1 if low else 5), prism(T, .013, .0015, 1 if low else 4), prism(np.array(R_), .023, .0020, 1 if low else 4), rbox(.020, .036, .010, .002, 1 if low else 3).moved(None, (.050, 0, -.006))]; return merge(m).moved(None, (0, .018, 0))


def _rounded(O, r, n):
    """Outline with rounded corners."""
    out = []; m = len(O)
    for i in range(m):
        p, a, b = O[i], O[i - 1], O[(i + 1) % m]; u, v = unit(a - p), unit(b - p); k = min(r, .45 * np.linalg.norm(a - p), .45 * np.linalg.norm(b - p)); s, e = p + u * k, p + v * k
        for t in np.linspace(0, 1, n): out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e)
    return np.array(out)


def knee_pad(fl, sx, low=True):
    """Cap over the knee, thicker in the middle, with a raised lower part."""
    H = .176; w = lambda v: np.interp(v, [0, .12, .32, .62, .88, 1.], [.034, .046, .056, .060, .050, .036]); m = pad(fl.smooth(.010), (w, H), .0085, (.119, .080, .515), out=(0, 1, .02), low=low, nx=4, nz=6, r=.011, off=.0015, puff=.0085); return m if sx > 0 else m.mirrored()
def knee_strap(fl, sx, z, low=True, rows=9):
    a = np.linspace(52, 308, 15); p = np.stack([.121 + .10 * np.sin(rad(a)), .010 + .10 * np.cos(rad(a)), np.full(15, z)], 1); m = strap(fl.smooth(.008), p, .0240, .0022, .0004, low, .036, .0006, 3., rows=rows); return m if sx > 0 else m.mirrored()


def marker(low=True): return lathe([(.0040, -.030), (.0052, -.029), (.0052, .006), (.0058, .008), (.0058, .030), (.0003, .031)] if low else [(.0040, -.0300), (.0050, -.0295), (.0052, -.0285), (.0052, .0060), (.0048, .0066), (.0048, .0076), (.0058, .0082), (.0058, .0290), (.0052, .0304), (.0003, .0310)], 7 if low else 32, False, False)


# ------------------------------------------------ Mechanic
def tool_roll(low=True):
    """Rolled canvas with two leather straps, lies across the lower back; wrenches look out of one end."""
    n = 12 if low else 90; r = .0345; L = .104; pr = [(.0060, -L + .004), (r - .003, -L), (r, -L + .004), (r, L - .004), (r - .003, L), (.0060, L - .004)] if low else [(.0040, -L + .006), (r * .5, -L + .003), (r - .0030, -L), (r - .0006, -L + .0014), (r, -L + .004)] + [(r + .0009 * np.sin(z * 170.) * np.cos(z * 61.), z) for z in np.linspace(-L + .008, L - .008, 60)] + [(r, L - .004), (r - .0006, L - .0014), (r - .0030, L), (r * .5, L - .003), (.0040, L - .006)]; R90 = rot((0, 1, 0), 90); m = [lathe(pr, n, True, True, squash=(1., .94)).moved(R90)]
    for x in (-.055, .055): m.append(lathe([(r - .0010, -.0110), (r + .0016, -.0105), (r + .0016, .0105), (r - .0010, .0110)] if low else [(r - .0010, -.0112), (r + .0014, -.0110), (r + .0020, -.0100), (r + .0020, .0100), (r + .0014, .0110), (r - .0010, .0112)], n, False, False, squash=(1., .94)).moved(R90, (x, 0, 0)))
    return merge(m)


def spanner(L=.12, w=.0070, jaw=.0165, low=True, ring_=False):
    """Open end wrench, jaw at the top (Z)."""
    a = np.linspace(rad(-60), rad(48), 4 if low else 16); b = np.linspace(rad(132), rad(240), 4 if low else 16); hd = [(jaw * np.cos(x), jaw * np.sin(x)) for x in a] + [(jaw * .42, jaw * .95), (jaw * .42, jaw * .10), (0, -jaw * .22), (-jaw * .42, jaw * .10), (-jaw * .42, jaw * .95)] + [(jaw * np.cos(x), jaw * np.sin(x)) for x in b]; o = np.array([(w, -jaw * 1.25)] + hd + [(-w, -jaw * 1.25), (-w, -L), (w, -L)]); return prism(o, .0055, .0009, 1 if low else 3)


def big_wrench(low=True):
    """Adjustable wrench, 24 cm: handle down, jaw up."""
    H = np.array([(-.0100, -.150), (.0100, -.150), (.0135, -.140), (.0085, -.010), (.0150, .010), (.0270, .022), (.0290, .034), (.0060, .034), (.0060, .050), (.0000, .066), (-.0130, .064), (-.0230, .046), (-.0240, .026), (-.0160, .008), (-.0085, -.010), (-.0135, -.140)]); J = np.array([(.0100, .0370), (.0280, .0370), (.0290, .0440), (.0210, .0560), (.0120, .0620), (.0090, .0560)])
    if not low: H = _rounded(H, .004, 5); J = _rounded(J, .002, 4)
    m = [prism(H, .0100, .0018, 1 if low else 4), lathe([(.0068, -.0070), (.0068, .0070)] if low else [(.0062, -.0070), (.0068, -.0062)] + [(.0068 - .0007 * (i % 2), -.006 + .0012 * i) for i in range(11)] + [(.0068, .0062), (.0062, .0070)], 7 if low else 36, True, True).moved(rot((0, 1, 0), 90), (.0165, 0, .0300)), prism(J, .0085, .0012, 1 if low else 3)]; return merge(m).moved(None, (0, .0080, 0))


def wrench_loop(low=True): q = spl([(-.0290, .0010, 0), (-.0230, .0120, 0), (0, .0180, 0), (.0230, .0120, 0), (.0290, .0010, 0)], 6 if low else 60); return sweep(q, rrect(.0020, .0260, .0006, 0 if low else 3), up=(0, 0, 1) if True else None)


def rag(low=True):
    """Cloth hanging out of the back pocket."""
    nu, nv = (6, 6) if low else (70, 90); u = np.linspace(-1, 1, nu + 1); v = np.linspace(0, 1, nv + 1); U, V_ = np.meshgrid(u, v); w = .030 + .026 * V_ ** .8; x = U * w + .006 * np.sin(5 * V_ + 1.) * V_; y = .008 + .011 * np.sin(U * 5.2 + 1.5 * V_) * (.35 + .65 * V_) + .006 * np.sin(U * 9.7 + 2.) * V_; z = -.172 * V_ * (1 + .10 * np.sin(U * 2.6 + .6)); P = np.stack([x, y, z], -1); a = lattice(P); a = a if np.cross(a.V[a.F[:, 1]] - a.V[a.F[:, 0]], a.V[a.F[:, 2]] - a.V[a.F[:, 0]])[:, 1].sum() > 0 else a.flipped(); b = Mesh(a.V - (0, .0012, 0), a.F[:, ::-1], a.UV[:, ::-1] * (-1, 1)); return merge([a, b])


# ------------------------------------------------ Camper
def mat_roll(low=True):
    """Foam mat, rolled up, with two straps; along X."""
    n = 14 if low else 110; r = .0540; L = .215; R90 = rot((0, 1, 0), 90); m = [lathe([(r - .003, -L), (r, -L + .005), (r, L - .005), (r - .003, L)] if low else [(r - .0030, -L), (r - .0008, -L + .0010), (r, -L + .0035), (r, L - .0035), (r - .0008, L - .0010), (r - .0030, L)], n, True, True, squash=(1., .96)).moved(R90)]
    for x in (-.105, .105): m.append(lathe([(r - .0020, -.0115), (r + .0014, -.0110), (r + .0014, .0110), (r - .0020, .0115)], n, False, False, squash=(1., .96)).moved(R90, (x, 0, 0)))
    return merge(m)


def bottle(low=True): return lathe([(.0290, -.100), (.0330, -.096), (.0330, .050), (.0220, .070), (.0205, .074), (.0225, .076), (.0225, .100), (.0190, .103)] if low else [(.0270, -.1000), (.0310, -.0990), (.0328, -.0965), (.0332, -.0930), (.0332, .0480), (.0320, .0560), (.0275, .0650), (.0222, .0705), (.0205, .0725), (.0205, .0752), (.0222, .0756), (.0226, .0770), (.0226, .0985), (.0216, .1015), (.0190, .1030)], 11 if low else 72, True, True)


def bottle_pocket(low=True):
    """Stretchy side pocket of the pack, sewn on; the bottle stands in it."""
    return lathe([(.0240, -.0560), (.0350, -.0520), (.0372, -.0100), (.0362, .0400), (.0384, .0450), (.0350, .0455)] if low else [(.0200, -.0562), (.0310, -.0552), (.0350, -.0515), (.0368, -.0400), (.0374, -.0100), (.0366, .0250), (.0360, .0360), (.0370, .0385), (.0386, .0410), (.0388, .0440), (.0376, .0458), (.0350, .0455)], 11 if low else 90, True, False)


def carabiner(low=True): a = np.linspace(0, 2 * np.pi, 12 if low else 80, endpoint=False); q = np.stack([.0125 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8 * (1 + .12 * np.sin(a)), 0 * a, .0270 * np.sin(a)], 1); return sweep(q, circle(.0022, 4 if low else 12), up=(0, 1, 0), caps=False, closed_path=True)


def mug(low=True):
    """Enamel mug, opening up."""
    n = 11 if low else 80; ro, ri, h = .0400, .0380, .0360; b = lathe([(.0340, -h), (ro - .0015, -h + .004), (ro, h), (ri, h), (ri - .001, -h + .006), (.0003, -h + .0055)] if low else [(.0340, -h), (.0375, -h + .0015), (ro - .0008, -h + .0050), (ro, h - .0030), (ro + .0012, h - .0008), (ro + .0006, h + .0006), (ri + .0004, h + .0002), (ri, h - .0040), (ri - .0010, -h + .0080), (ri - .0040, -h + .0060), (.0003, -h + .0055)], n, True, False); hd = sweep(spl([(.0385, 0, .0240), (.0560, 0, .0260), (.0640, 0, .0040), (.0560, 0, -.0180), (.0385, 0, -.0200)], 8 if low else 60), rrect(.0095, .0045, .0012, 0 if low else 3), up=(1, 0, .2)); return merge([b, hd])


def shell(low=True):
    """One shotgun shell; the elastic loop that holds it is painted on."""
    return lathe([(.0092, -.028), (.0096, -.026), (.0096, -.012), (.0090, -.010), (.0106, -.0065), (.0106, .0165), (.0090, .0180), (.0090, .030), (.0070, .032), (.0003, .0315)] if low else [(.0080, -.0280), (.0100, -.0278), (.0102, -.0262), (.0095, -.0256), (.0095, -.0125), (.0091, -.0115), (.0091, -.0068), (.0106, -.0062), (.0106, .0160), (.0091, .0166), (.0091, .0290), (.0084, .0312), (.0062, .0318), (.0050, .0306), (.0003, .0302)], 7 if low else 48, False, False).moved(None, (0, .0085, 0))

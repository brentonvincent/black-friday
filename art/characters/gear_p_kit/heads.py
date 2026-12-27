"""Headgear of the players as shapes: low=True game mesh, low=False fine mesh for the textures. hd = bare head, hb = head in the balaclava (layers.layer("head"), ("hood")). Angles in degrees: 0 front, 90 right ear, 180 back."""
import numpy as np
from shapes import *
from pieces import spl, rad, polar, tube, rrect, circle
AX = np.array((0, -.014, 0.))


def dirs(a): a = rad(np.asarray(a, float)); return np.stack([np.sin(a), np.cos(a), 0 * a], -1)


def ring(fl, a, z, off=0., c=AX):
    """Points on a layer around the head: angle and height (same shape), off away from it (measured outward from the axis)."""
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float)); D = dirs(a); O = c + D * .24; O[..., 2] = z; p = fl.ray(O, -D, .26); r = ((p - c) * D).sum(-1).clip(.02, .20) + off; q = c + D * r[..., None]; q[..., 2] = z; return q


def wrap(a): return (np.asarray(a, float) + 180.) % 360. - 180.


# ================================================================ Night Manager: ball cap, headset, knit half mask
def cap_rim(hd, a): return ring(hd, a, 1.7170 + .0175 * np.cos(rad(a)), .0075)


def cap(hd, low=True):
    k = 1 if low else 7; nu, nv = 20 * k, 5 * k; a = np.arange(nu) * 360. / nu; t = np.linspace(0, 1, nv + 1); R_ = cap_rim(hd, a); top = V3(0, -.020, 1.8330); P = []; fr = np.clip(np.cos(rad(a)), 0, 1) ** 1.5
    for s in t:
        w = rad(90 * s); f = np.cos(w) ** (.74 - .16 * fr); z = np.sin(w) ** (.96 + .04 * fr); c = top + (R_ - top) * f[:, None]; c[:, 2] = R_[:, 2] + (top[2] - R_[:, 2]) * z; P.append(c)
    P = np.array(P); d, n = hd.dn(P); P = P + n * np.clip(.0065 - d, 0, .03)[..., None]
    if not low:                                                                                    # six panels: seams lie a little deeper, the front is stiff
        for m in range(6): x = wrap(a - 60 * m) / 60. * .100 * np.cos(rad(90 * t))[:, None]; P[:, :, :] -= (dirs(a) * .7 + V3(0, 0, .7))[None] * (.0011 * np.exp(-(x / .0030) ** 2) * (t[:, None] > .02))[..., None]
    P[-1] = P[-1].mean(0); return polar(P, a, out=(0, -.014, 1.70))


def cap_brim(hd, low=True):
    nu, nv = (12, 3) if low else (96, 24); u = np.linspace(-1, 1, nu + 1); v = np.linspace(0, 1, nv + 1); q = cap_rim(hd, u * 63.) + V3(0, -.0035, .0015); L = .073 * (1 - np.abs(u) ** 2.7) ** .50; P = []
    for s in v: x = q[:, 0] * (1 + .10 * s); y = q[:, 1] + L * s; z = q[:, 2] - .013 * s * (L / .073) - .0175 * s ** .8 * (q[:, 0] / .075) ** 2; P.append(np.stack([x, y, z], 1))
    P = np.array(P); up = lattice(P, uv=np.stack([-P[..., 0], P[..., 1]], -1)); up = up if np.cross(up.V[up.F[:, 1]] - up.V[up.F[:, 0]], up.V[up.F[:, 2]] - up.V[up.F[:, 0]])[:, 2].sum() > 0 else up.flipped(); B = P - V3(0, 0, .0034); dn = lattice(B, uv=np.stack([P[..., 0] + .20, P[..., 1]], -1)); dn = dn if np.cross(dn.V[dn.F[:, 1]] - dn.V[dn.F[:, 0]], dn.V[dn.F[:, 2]] - dn.V[dn.F[:, 0]])[:, 2].sum() < 0 else dn.flipped()
    m = 2 if low else 7; e = [P[-1] + (B[-1] - P[-1]) * s + dirs(u * 40) * (.0010 * np.sin(np.pi * s)) for s in np.linspace(0, 1, m)]; ed = lattice(np.array(e), out=(0, .03, 1.725)); g = ed.UV; ed.UV = np.stack([-(g[..., 0] - g[..., 0].mean()), g[..., 1] + .19], -1); return weld(cat([up, dn, ed]))


def cap_button(hd, low=True): return lathe([(.0062, 0.), (.0058, .0020), (.0036, .0036), (.0003, .0040)] if low else [(.0066, 0.), (.0066, .0012), (.0060, .0024), (.0047, .0034), (.0028, .0040), (.0003, .0042)], 7 if low else 30, False, False).moved(None, (0, -.020, 1.8325))


CUP = V3(.0725, -.0150, 1.6630)
def earcup(sx, low=True):
    """Cushion and shell of one ear cup; the cushion touches the head."""
    n = 14 if low else 72; cu = [(.0290, .0000), (.0375, .0030), (.0385, .0100), (.0350, .0150)] if low else [(.0240, .0030), (.0265, .0008), (.0300, .0000), (.0345, .0008), (.0373, .0030), (.0386, .0062), (.0386, .0100), (.0374, .0132), (.0350, .0150)]
    sh = [(.0350, .0145), (.0372, .0180), (.0350, .0275), (.0240, .0330), (.0003, .0336)] if low else [(.0345, .0148), (.0366, .0152), (.0374, .0166), (.0374, .0185), (.0366, .0196), (.0366, .0206), (.0372, .0212), (.0366, .0246), (.0348, .0278), (.0318, .0300), (.0292, .0306), (.0286, .0300), (.0270, .0300), (.0262, .0312), (.0200, .0326), (.0100, .0334), (.0003, .0336)]
    m = merge([lathe(cu, n, False, False, squash=(1.18, 1.)), lathe(sh, n, False, False, squash=(1.18, 1.))]).moved(rot((0, 1, 0), 90)).moved(rot((0, 0, 1), -4) @ rot((0, 1, 0), 5), CUP); return m if sx > 0 else m.mirrored()


def headband(low=True):
    a, b, c, d = (.0985, -.0150, 1.6890), (.0975, -.0155, 1.7450), (.0815, -.0160, 1.8010), (.0450, -.0165, 1.8375); pts = [a, b, c, d, (0, -.0170, 1.8490), *[(-x, y, z) for x, y, z in (d, c, b, a)]]; q = spl(pts, 17 if low else 120); band = sweep(q, rrect(.020, .0045, .0015, 0 if low else 3), up=(1, 0, 0)); p2 = spl([(.0620, -.0163, 1.8210), (.0340, -.0165, 1.8380), (0, -.0168, 1.8435), (-.0340, -.0165, 1.8380), (-.0620, -.0163, 1.8210)], 8 if low else 70); pad_ = sweep(p2, rrect(.026, .0095, .0035, 0 if low else 4), up=(.6, 0, 1)); return merge([band, pad_])


def yoke(sx, low=True):
    m = rbox(.0065, .0150, .0360, .0020, 1 if low else 4, back=False).moved(None, (.1010, -.0150, 1.6860)); m = weld(m); return m if sx > 0 else m.mirrored()


def boom(low=True):
    """Microphone on its arm, left side."""
    arm = tube([(-.1035, -.006, 1.6480), (-.1010, .030, 1.6300), (-.0840, .074, 1.6120), (-.0560, .1060, 1.6050)], .0021, 4, 9, low); t = unit(V3(.030, .030, -.004)); tip = lathe([(.0035, -.011), (.0072, -.006), (.0076, .005), (.0040, .011), (.0003, .012)] if low else [(.0035, -.0110), (.0058, -.0092), (.0071, -.0060), (.0077, -.0010), (.0076, .0045), (.0062, .0090), (.0034, .0114), (.0003, .0120)], 7 if low else 32, False, False); z = t; x = unit(np.cross((0, 0, 1), z)); y = np.cross(z, x); hub = lathe([(.0095, 0), (.0095, .0060), (.0070, .0080), (.0003, .0082)], 9 if low else 40, False, False).moved(rot((0, 1, 0), -90), (-.1010, -.006, 1.6480)); return merge([arm, tip.moved(np.stack([x, y, z], 1), (-.0500, .1100, 1.6042)), hub])


def gaiter(hd, low=True, top=(1.6735, 1.6560, 1.6020), bottom=1.488, hang=.72, n=(24, 7), c=AX, puff=0.):
    """Knitted tube pulled up over the nose: from the nose it hangs down to the collar in soft folds. top = height at front, side, back."""
    nu, nv = n if low else (220, 120); a = np.arange(nu) * 360. / nu; ca = np.cos(rad(a)); T = np.where(ca >= 0, top[1] + (top[0] - top[1]) * np.abs(ca) ** 1.6, top[1] + (top[2] - top[1]) * np.abs(ca) ** 1.2); m = 61; k = np.linspace(0, 1, m); Z = T[None] + (bottom - T[None]) * k[:, None]; q = ring(hd, np.repeat(a[None], m, 0), Z, .0052); R_ = np.linalg.norm((q - c)[..., :2], axis=2); env = R_.copy()
    for j in range(nu):                                                                            # stretched over what sticks out: outer hull of the profile
        z, r = Z[:, j], R_[:, j]; h = []
        for i in range(m):
            while len(h) > 1 and (r[h[-1]] - r[h[-2]]) * (z[h[-2]] - z[i]) <= (r[i] - r[h[-2]]) * (z[h[-2]] - z[h[-1]]): h.pop()
            h.append(i)
        env[:, j] = np.interp(np.arange(m), h, r[h])
    from scipy.ndimage import gaussian_filter
    R_ = R_ + (env - R_) * hang; R_ = gaussian_filter(R_, (1.2, nu / 90.), mode=("nearest", "wrap")); i = np.linspace(0, m - 1, nv + 1); j0 = np.floor(i).astype(int).clip(0, m - 2); f = (i - j0)[:, None]; R2 = R_[j0] * (1 - f) + R_[j0 + 1] * f; Z2 = Z[j0] * (1 - f) + Z[j0 + 1] * f; s = (i / (m - 1))[:, None]
    if not low or True:
        A = rad(a)[None]; w = sm((s - .30) / .25) * (1 - .3 * s); fold = np.sin(2 * np.pi * (Z2 / .0215 + .55 * np.sin(A + .6) + .23 * np.sin(3 * A + 1.)) + 1.1 * np.sin(2 * A)); amp = .0026 * (1 + .45 * np.sin(2 * A + 2.1) + .35 * np.sin(5 * A + .4)); R2 = R2 + w * amp * (np.sign(fold) * np.abs(fold) ** .8) * (.65 if low else 1.) + puff * np.sin(np.pi * s.clip(0, 1))
    P = c + dirs(np.repeat(a[None], nv + 1, 0)) * R2[..., None]; P[..., 2] = Z2; inn = P[0] - (dirs(a) * .0036) - V3(0, 0, .0070); inn0 = P[0] - dirs(a) * .0016 + V3(0, 0, .0012); P = np.concatenate([inn[None], inn0[None], P]); return lattice(P, True, out=lambda q: np.stack([q[:, 0] * 0 + c[0], q[:, 1] * 0 + c[1], q[:, 2]], 1))


def temples(hd, low=True, z0=1.572, z1=1.752):
    """Skin and short hair around the bare head. It starts exactly at the edge of the base face (skin.rim) and runs from its level down to the head; behind the ears a plain shell."""
    import skin
    from scipy.ndimage import gaussian_filter1d
    f = hd.smooth(.0045); _, r, a, z, d = skin.face_points(hd); s = rad(a) * .0745; n = len(r); q = np.stack([s, z], 1); t = np.roll(q, -1, 0) - np.roll(q, 1, 0); N = np.stack([t[:, 1], -t[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); N *= np.sign((N * (q - q.mean(0))).sum(1).sum()); N = gaussian_filter1d(N, 1.2, axis=0, mode="wrap"); N /= np.linalg.norm(N, axis=1, keepdims=True)
    k = 1 if low else 6; i = np.arange(n * k) / k; at = lambda v: np.stack([np.interp(i, np.arange(n + 1), np.r_[c, c[:1]]) for c in np.asarray(v).reshape(n, -1).T], 1); q, N, d = at(q), at(N), at(d)[:, 0]; D = np.array([-.0045, 0., .0060, .0140, .0240, .0360]); D = D if low else np.unique(np.concatenate([np.linspace(u, v, 6) for u, v in zip(D[:-1], D[1:])]))
    P = []
    for e in D: g = q + N * e; o = d * np.exp(-(max(e, 0.) / .017) ** 2) - (.0001 + .0024 * sm(-e / .0045)); P.append(ring(f, np.degrees(g[:, 0] / .0745), g[:, 1], 0.) + dirs(np.degrees(g[:, 0] / .0745)) * o[:, None])
    front = lattice(np.array(P), True, out=lambda c: np.stack([c[:, 0] * 0, c[:, 1] * 0 - .014, c[:, 2]], 1)); nu, nv = (17, 6) if low else (160, 60); A, Z = np.meshgrid(np.linspace(84, 276, nu + 1), np.linspace(z1, z0, nv + 1)); off = -.0012 * sm((102 - np.abs(wrap(A))) / 14); return merge([front, lattice(ring(f, A, Z, 0.) + dirs(A) * off[..., None], out=lambda c: np.stack([c[:, 0] * 0, c[:, 1] * 0 - .014, c[:, 2]], 1))])


# ================================================================ Mechanic: bump helmet, goggles pushed up, shearling collar
def helm_rim(hb, a, off=.0125):
    b = np.abs(wrap(a)); z = np.interp(b, [0, 38, 62, 80, 118, 140, 180], [1.7430, 1.7400, 1.7270, 1.7180, 1.7060, 1.6760, 1.6640]); return ring(hb, a, z, off)


def helmet(hb, low=True):
    k = 1 if low else 7; nu, nv = 24 * k, 6 * k; a = np.arange(nu) * 360. / nu; b = np.abs(wrap(a)); t = np.linspace(0, 1, nv + 1); R_ = helm_rim(hb, a); from_ = np.ones(9) / 9
    if not low: R_ = np.stack([np.convolve(np.r_[R_[-4:, i], R_[:, i], R_[:4, i]], from_, "valid") for i in range(3)], 1)
    top = V3(0, -.016, 1.8330); P = []
    for s in t: w = rad(90 * s); f = np.cos(w) ** .80; z = np.sin(w); c = top + (R_ - top) * f; c[:, 2] = R_[:, 2] + (top[2] - R_[:, 2]) * z; P.append(c)
    P = np.array(P); d, n = hb.dn(P); P = P + n * np.clip(.0115 - d, 0, .03)[..., None]; th = t[:, None]; out = unit(P - V3(0, -.014, 1.715)); lift = np.zeros(P.shape[:2]); soft = lambda x, w, e: sm((w - np.abs(x)) / e + .5)
    if True:                                                                                       # raised spine and two shoulders like a skate helmet, ledge above the rim
        x = P[..., 0]; y = P[..., 1]; z = P[..., 2]; e = .010 if low else .0045; ridge = soft(x, .017, e) * sm((z - 1.770) / .010) * sm((.062 - np.abs(y + .020)) / .012); lift += .0042 * ridge; side_ = soft(np.abs(x) - .046, .0095, e) * sm((z - 1.772) / .010) * sm((.052 - np.abs(y + .022)) / .012); lift += .0036 * side_
    P = P + out * lift[..., None]; P[-1] = P[-1].mean(0); m = polar(P, a, out=(0, -.014, 1.70)); m.outer = P; rim = P[0]; i1 = rim - dirs(a) * .0022 + V3(0, 0, -.0022); i2 = rim - dirs(a) * .0070; i3 = i2 + V3(0, 0, .020) - dirs(a) * .0015; e = lattice(np.array([rim, i1, i2, i3]) if low else np.array([rim, rim - dirs(a) * .0004 - V3(0, 0, .0014), i1 + dirs(a) * .0006, i1, i1 - dirs(a) * .0016 + V3(0, 0, .0003), i2, i3]), True, out=lambda q: q + unit(q - (0, -.014, 1.715)) * (1, 1, 0) * -.02 + (0, 0, .02)); g = e.UV; return merge([m, e])


def helmet_rail(hb, sx, low=True):
    """Plastic rail on each side of the helmet."""
    n = 6 if low else 50; a = np.linspace(66, 118, n); p = helm_rim(hb, a, .0140) + V3(0, 0, .0155); p[:, 2] = np.linspace(1.7440, 1.7330, n); q = ring_out(hb, p, .0135); m = sweep(q, rrect(.0125, .0050, .0012, 0 if low else 3), up=(1, 0, .2)); return m if sx > 0 else m.mirrored()


def ring_out(hb, p, off): f = hb.smooth(.006); return f.on(p, off, 10)


def chinstrap(hb, sx, low=True):
    """From the helmet in front of and behind the ear down to the cup under the chin."""
    f = hb.smooth(.004); a = strap(f, [(.0790, .022, 1.7250), (.0730, .036, 1.6700), (.0610, .050, 1.6230), (.0380, .0660, 1.5880), (.0160, .0740, 1.5745)], .0125, .0018, .0008, low, .022, .0005, 2.); b = strap(f, [(.0760, -.052, 1.7080), (.0750, -.022, 1.6560), (.0700, .014, 1.6240), (.0560, .0480, 1.6060)], .0125, .0016, .0008, low, .026, .0005, 2.); m = merge([a, b]); return m if sx > 0 else m.mirrored()


def chincup(hb, low=True): f = hb.smooth(.004); return strap(f, [(-.0260, .0700, 1.5790), (0, .0770, 1.5745), (.0260, .0700, 1.5790)], (.018, .030, .018), .0034, .0010, low, .018, .0014, 2.)


GO = dict(z=1.7810, tilt=-34., half=64.)
def _goggle(low, rows):
    """Curved front of the goggles, laid on the front of the helmet: list of (height, distance) rows -> points."""
    n = 13 if low else 110; ph = np.linspace(-1, 1, n) * rad(GO["half"]); c = V3(0, -.0160, GO["z"]); T = rot((1, 0, 0), -GO["tilt"]); out = []
    for h, r in rows: h_ = h(ph) if callable(h) else np.full(n, h); r_ = r(ph) if callable(r) else np.full(n, r); q = np.stack([np.sin(ph) * r_, np.cos(ph) * r_, h_], 1); out.append(q)
    P = np.array(out); P = (P - V3(0, .1000, 0)) @ T.T + V3(0, .1000, 0); return P + c, ph


UPG = lambda p: .0300 - .0060 * (np.abs(p) / 1.22) ** 2.2 - .0170 * sm((np.abs(p) / 1.22 - .80) / .20) ** 2
DNG = lambda p: -.0300 + .0100 * np.exp(-(p / .17) ** 2) + .0040 * (np.abs(p) / 1.22) ** 2 + .0150 * sm((np.abs(p) / 1.22 - .80) / .20) ** 2


def goggle_lens(low=True):
    m = 4 if low else 40; rows = [((lambda p, k=k: (UPG(p) - .0060) * (1 - k) + (DNG(p) + .0060) * k), (lambda p, k=k: .1130 + .0050 * (1 - (2 * k - 1) ** 2))) for k in np.linspace(0, 1, m)]; P, _ = _goggle(low, rows); return lattice(P, out=(0, -.05, 1.74))


def goggle_frame(low=True):
    """Ring of soft plastic around the lens with foam behind."""
    n = 13 if low else 110; prof = [(-.0060, .1115), (-.0030, .1150), (.0030, .1140), (.0045, .1060), (.0020, .0960)] if low else [(-.0064, .1118), (-.0062, .1142), (-.0046, .1156), (-.0010, .1158), (.0022, .1150), (.0038, .1134), (.0044, .1100), (.0040, .1072), (.0050, .1066), (.0054, .1020), (.0046, .0975), (.0022, .0955)]
    up, _ = _goggle(low, [((lambda p, d=d: UPG(p) + d), r) for d, r in prof]); dn, _ = _goggle(low, [((lambda p, d=d: DNG(p) - d), r) for d, r in prof]); loop = np.concatenate([up, dn[:, ::-1]], 1); c = V3(0, .075, 1.785); m = lattice(loop, True); nn = np.cross(m.V[m.F[:, 1]] - m.V[m.F[:, 0]], m.V[m.F[:, 2]] - m.V[m.F[:, 0]]); mid = m.V[m.F].mean(1); fr = (np.arange(len(m.F)) // (loop.shape[1])) % (len(prof) - 1); k = m.F[:, 0] // loop.shape[1] == 1; s = (nn[k] * (mid[k] - V3(0, -.016, GO["z"]))).sum(); return m if s > 0 else m.flipped()


def goggle_strap(hb, low=True):
    """Elastic band from the goggles around the helmet, laid on the helmet itself."""
    import rays
    P, _ = _goggle(True, [(0., .1060)]); e = P[0, -1]; a0 = np.degrees(np.arctan2(e[0], e[1] + .014)) - 3; n = 19 if low else 130; a = np.linspace(a0, 360 - a0, n); b = np.abs(wrap(a)); z = np.interp(b, [a0, a0 + 12, 90, 125, 180], [e[2] - .001, e[2] - .0005, 1.7640, 1.7625, 1.7590]); hw = .0118; m = helmet(hb, low); R_ = rays.Rays(m.V, m.F); D = dirs(a); x = np.array([-1, 1.]) if low else np.linspace(-1, 1, 24)
    def rad_(A, Z): d = dirs(A); o = AX + d * .20; o[:, 2] = Z; t, i, _ = R_.cast(o, -d, .20); return np.where(i >= 0, .20 - t, .06)
    R2 = np.stack([rad_(a, z + hw * u) for u in x], 1) + .0020
    if low:                                                                                        # the straight pieces between the points must stay outside, too
        for _ in range(8):
            for t in (.2, .4, .6, .8):
                A = a[:-1] + (a[1:] - a[:-1]) * t
                for j, u in enumerate(x): p = (dirs(a[:-1]) * R2[:-1, j, None]) * (1 - t) + dirs(a[1:]) * R2[1:, j, None] * t; r = np.hypot(p[:, 0], p[:, 1]); A = np.degrees(np.arctan2(p[:, 0], p[:, 1])); up = np.maximum(rad_(A, (z[:-1] + (z[1:] - z[:-1]) * t) + hw * u) + .0012 - r, 0); R2[:-1, j] += up * .7; R2[1:, j] += up * .7
    O = AX + D[:, None] * R2[..., None]; O[..., 2] = z[:, None] + hw * x[None]; c = sm((b - a0) / 10)[:, None, None]; end = np.stack([e * (np.sign(wrap(a))[:, None] * (1, 0, 0) + (0, 1, 1)) + V3(0, 0, hw * u * .9) for u in x], 1); O = end + (O - end) * c; m = lattice(O); nn = np.cross(m.V[m.F[:, 1]] - m.V[m.F[:, 0]], m.V[m.F[:, 2]] - m.V[m.F[:, 0]]); return m if (nn * np.repeat(D, len(x), 0)[m.F[:, 0]]).sum() > 0 else m.flipped()


def shearling(jk, low=True):
    """Thick wool collar: up around the collar of the jacket, over and down again; open in front."""
    n = 20 if low else 200; a = np.linspace(17, 343, n); b = np.abs(wrap(a)); fr = sm((75 - b) / 50); f = jk.smooth(.006); R_ = np.linalg.norm((ring(f, a, 1.5400 - .0140 * fr, 0.) - AX)[:, :2], axis=1); k = np.ones(5) / 5; R_ = np.convolve(np.r_[[R_[0]] * 2, R_, [R_[-1]] * 2], k, "valid") if low else np.convolve(np.r_[[R_[0]] * 20, R_, [R_[-1]] * 20], np.ones(41) / 41, "valid"); R_ = np.clip(R_, .066, .086); top = 1.5880 - .0400 * fr; D = dirs(a); wide = 1 + .28 * fr
    q = np.array([(.0020, -.0560), (.0018, -.0180), (.0060, -.0050), (.0140, .0000), (.0235, -.0070), (.0290, -.0250), (.0285, -.0480), (.0200, -.0600)]); q = q if low else spl(np.array([(.0020, -.0560), (.0016, -.0360), (.0018, -.0180), (.0060, -.0050), (.0140, .0000), (.0235, -.0070), (.0290, -.0250), (.0285, -.0480), (.0200, -.0600)]), 60)
    A = rad(a); back = 1 - fr; top = top + (.0042 * np.sin(2 * A + .9) + .0030 * np.sin(5 * A + 2.)) * (.4 + .6 * back) + .0050 * np.exp(-(wrap(a - 180) / 46.) ** 2); wide = wide * (1 + .13 * np.sin(4 * A + 1.3) + .08 * np.sin(7 * A + .2)); deep = 1 + .18 * fr + .12 * np.sin(3 * A + 2.2) + .07 * np.sin(6 * A + .5); lean = .0035 * np.sin(3 * A + .4)
    P = np.array([AX * (1, 1, 0) + D * (R_ + r * wide + lean * np.clip(1 + z / .05, 0, 1))[:, None] + V3(0, 0, 1) * (top + z * (deep if z < -.02 else 1 + .18 * fr))[:, None] for r, z in q]); d, g = f.dn(P); lay = sm((np.arange(len(q)) / (len(q) - 1.) - .60) / .35)[:, None]; P = P - g * (np.clip(d - .0050, 0, .024) * lay)[..., None] + g * np.clip(.0035 - d, 0, .02)[..., None]
    w = np.minimum(np.arange(n), np.arange(n)[::-1]) / (n - 1.) * 2; cl = np.sqrt(np.clip(1 - (1 - np.clip(w / .10, 0, 1)) ** 2, 0, 1)); mid = P.mean(0); P = mid[None] + (P - mid[None]) * np.maximum(cl, .15)[None, :, None]; return lattice(P, out=lambda x: mid[np.argmin(np.linalg.norm(x[:, None] - mid[None], axis=2), 1)])


CORDS = (.0315, .0425)                                                                             # knots of the hood right and left
def cord(jk, low=True, x=CORDS[0]):
    """Cord of the hood: hangs from its knot in front of the collar and lies down on the chest, with a knot at the end."""
    f = jk.smooth(.006); r = .0027; y = lambda px, z: float(f.on(V3(px, .10, z)[None], r + .0007, 24)[0][1]); p = [(x, .0665, 1.5640), (x + .0004, .0680, 1.5400), (x + .0012, .0695, 1.5000), (x + .0014, max(.0712, y(x + .0014, 1.466)), 1.466), (x + .0004, max(.0730, y(x + .0004, 1.4400)), 1.4400)]; c = spl(p, 9 if low else 160)
    m = sweep(c, circle(r, 5 if low else 14), up=(1, 0, .1), caps=False); t = unit(c[-1] - c[-2]); M = np.stack([V3(1, 0, 0) - t * t[0], -np.cross(V3(1, 0, 0), t), -t], 1); M = np.stack([unit(M[:, 0]), np.cross(-t, unit(M[:, 0])), -t], 1); k = lathe([(.0010, -.0070), (.0050, -.0040), (.0054, .0020), (.0024, .0062)] if low else [(.0005, -.0072), (.0030, -.0066), (.0048, -.0045), (.0053, -.0012), (.0053, .0012), (.0044, .0042), (.0027, .0062)], 6 if low else 28, False, False).moved(M, c[-1]); return merge([m, k])


# ================================================================ Camper: knit beanie
def beanie_rim(hd, a, off=.0070): b = np.abs(wrap(a)); return ring(hd.smooth(.004), a, np.interp(b, [0, 40, 85, 130, 180], [1.7190, 1.7130, 1.6830, 1.6640, 1.6600]), off)


def beanie(hd, low=True):
    """Dome with a loose fold at the back; the cuff is beanie_cuff."""
    k = 1 if low else 8; nu, nv = 20 * k, 6 * k; a = np.arange(nu) * 360. / nu; R_ = beanie_rim(hd, a, .0085) + V3(0, 0, .036); top = V3(0, -.040, 1.8430); P = []
    for s in np.linspace(0, 1, nv + 1): w = rad(90 * s); f = np.cos(w) ** .70; z = np.sin(w) ** .92; c = top + (R_ - top) * f; c[:, 2] = R_[:, 2] + (top[2] - R_[:, 2]) * z; P.append(c)
    P = np.array(P); d, n = hd.dn(P); P = P + n * np.clip(.0070 - d, 0, .03)[..., None]; A = rad(a); s = np.linspace(0, 1, nv + 1)[:, None]; P = P + unit(P - V3(0, -.02, 1.73)) * (.0035 * np.sin(np.pi * s.clip(0, 1)) * (np.sin(3 * A + 1.2 + 3 * s) * .6 + np.sin(5 * A + .3 - 2 * s) * .4))[..., None]; P[-1] = P[-1].mean(0); return polar(P, a, out=(0, -.014, 1.72))


def beanie_cuff(hd, low=True):
    nu = 22 if low else 200; a = np.arange(nu) * 360. / nu; lo_ = beanie_rim(hd, a, .0060); D = dirs(a); H = .047; prof = [(-.0010, .0060), (.0000, .0000), (.0052, .0010), (.0070, .5), (.0058, .93), (.0010, 1.)] if low else [(-.0010, .0070), (-.0006, .0010)] + [(.0026 - .0030 * np.cos(x), -.0012 * np.sin(x)) for x in np.linspace(0, np.pi, 9)] + [(.0056 + .0018 * np.sin(np.pi * s) + .0004, s) for s in np.linspace(.03, .95, 40)] + [(.0050, .985), (.0028, 1.0), (.0, .99)]
    P = np.array([lo_ + D * r + V3(0, 0, 1) * (z * H if z > .02 or not low and z > .02 else z) for r, z in prof]); m = lattice(P, True, out=lambda q: np.stack([q[:, 0] * 0, q[:, 1] * 0 - .014, q[:, 2]], 1)); return m


def pompom(low=True):
    c = V3(.004, -.048, 1.8640); n, m = (10, 6) if low else (90, 60); th = np.linspace(0, np.pi, m + 1)[1:-1]; a = np.arange(n) * 2 * np.pi / n; r = .0300; P = c + r * np.stack([np.sin(th)[:, None] * np.cos(a), np.sin(th)[:, None] * np.sin(a), np.cos(th)[:, None] * np.ones(n)], -1)
    if not low: P = P + unit(P - c) * (.0030 * np.sin(23 * a + 9 * np.sin(5 * th)[:, None]) * np.sin(31 * th)[:, None])[..., None]
    P = np.concatenate([np.repeat((c + V3(0, 0, r))[None, None], n, 1), P, np.repeat((c - V3(0, 0, r))[None, None], n, 1)]); return lattice(P, True, out=c)


def sweater_neck(hd, low=True):
    """Neck of the sweater under the raised hood: closes the space between hood and jacket collar."""
    n = 22 if low else 180; a = np.arange(n) * 360. / n; fr = np.cos(rad(a)); out = []
    for z0, z1, w in ((1.598, 1.572, .012), (1.572, 1.548, .016), (1.545, 1.522, .013), (1.515, 1.500, .008)) if low else [(np.interp(t, [0, .3, .7, 1.], [1.598, 1.572, 1.545, 1.515]), np.interp(t, [0, .3, .7, 1.], [1.572, 1.548, 1.522, 1.500]), np.interp(t, [0, .3, .7, 1.], [.012, .016, .013, .008])) for t in np.linspace(0, 1, 50)]:
        z = z1 + (z0 - z1) * (1 - fr) / 2; out.append(ring(hd.smooth(.006), a, z, w))
    return lattice(np.array(out), True, out=lambda q: np.stack([q[:, 0] * 0, q[:, 1] * 0 - .03, q[:, 2]], 1))

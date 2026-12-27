"""The players' gear as shapes. Every function(low) gives the game mesh (low=True) or the fine mesh the textures are baked from (low=False). fl = layer of clothes it lies on (shapes.Field).
Person faces +Y, right side = +X, bind pose, metres."""
import numpy as np
from shapes import *
rad = np.radians


def spl(pts, n, closed=False):
    """Smooth path through points, n even steps."""
    from scipy.interpolate import CubicSpline
    p = np.asarray(pts, float)
    if closed: p = np.concatenate([p, p[:1]])
    if len(p) == 2: return lerp(p[0], p[1], np.linspace(0, 1, n)[:, None])
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; c = CubicSpline(t, p, bc_type="periodic" if closed else "not-a-knot" if len(p) > 3 else "natural"); q = c(np.linspace(0, t[-1], 400)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; at = np.linspace(0, s[-1], n + 1)[:-1] if closed else np.linspace(0, s[-1], n); return np.stack([np.interp(at, s, q[:, k]) for k in range(p.shape[1])], 1)


def lin(a, b, n, low, k=8): return np.linspace(a, b, n if low else (n - 1) * k + 1)


# ================================================================ stiff plate bags of the carrier
class Plate:
    """Front (sg = 1) or back (sg = -1) bag: a curved plate that hovers over the clothes, its sides reach down to them. at(x, z, lift) = place on it, frame(x, z) = axes there (right as seen from outside, out, up)."""
    def __init__(s, fl, sg, z0, z1, half, thick=.021, R=.40, press=.008, tops=.0):
        s.fl, s.sg, s.z0, s.z1, s.half, s.thick, s.R = fl, sg, z0, z1, half, thick, R; z = np.linspace(z0, z1, 26); x = np.linspace(-1, 1, 17); Z = np.repeat(z[:, None], 17, 1); X = x[None] * half((z - z0) / (z1 - z0))[:, None]; Y = sg * s.ground(X, Z); s.zm = (z0 + z1) / 2; k = np.abs(X) < .07; T = Z - s.zm; A = np.stack([np.ones(k.sum()), T[k], T[k] ** 2], 1); c = np.linalg.lstsq(A, (Y + X * X / (2 * R))[k], rcond=None)[0]; c[2] = np.clip(c[2], -1.2, .2); s.c = c; s.c[0] += np.max(Y + X * X / (2 * R) - (c[0] + c[1] * T + c[2] * T * T)) - press

    def ground(s, X, Z): O = np.stack([X, np.full(np.shape(X), s.sg * .275 if s.sg > 0 else -.25), Z], -1); return s.fl.ray(O.reshape(-1, 3), (0, -s.sg, 0), .4)[:, 1].reshape(np.shape(X))

    def y(s, X, Z): T = Z - s.zm; return s.c[0] + s.c[1] * T + s.c[2] * T * T - X * X / (2 * s.R)

    def at(s, x, z, lift=0.): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, s.sg * (s.y(x, z) + s.thick + lift), z], -1)

    def frame(s, x, z): e = 1e-3; a = s.at(x + e, z) - s.at(x - e, z); b = s.at(x, z + e) - s.at(x, z - e); n = unit(np.cross(a, b)); n = n * s.sg if n[1] * s.sg > 0 or True else n; n = n if n[1] * s.sg > 0 else -n; u = unit(b - n * (b @ n)); return np.stack([np.cross(n, u), n, u], 1)

    def mesh(s, low=True, nx=4, nz=5, r=.009):
        H = s.z1 - s.z0; k = 6; ed = np.linspace(0, 1, 2 if low else k + 1); arc = lambda t: np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
        def axis(half, n): core = np.linspace(-half + r, half - r, n if low else n * 9); a = -half + r * ed[:-1]; return np.r_[-half, a, core, -a[::-1], half]
        zc = axis(H / 2, nz) + s.zm; hv = s.half(np.clip((zc - s.z0) / H, 0, 1)); X = np.array([axis(h, nx) for h in hv]); Z = np.repeat(zc[:, None], X.shape[1], 1); n1, n2 = X.shape; ring = np.minimum(np.minimum(np.arange(n1)[:, None], np.arange(n1)[::-1][:, None]), np.minimum(np.arange(n2)[None], np.arange(n2)[::-1][None])); de = np.minimum(hv[:, None] - np.abs(X), H / 2 - np.abs(Z - s.zm)).clip(0); f = arc(np.clip(de / r, 0, 1)); Y = s.y(X, Z) + s.thick - r * (1 - f); g = s.sg * s.ground(X, Z) - .004; Y = np.where(ring == 0, np.clip(g, Y - .020, Y - .004), Y); d = (s.thick + .006) * 1.; U = np.stack([-s.sg * X, Z], -1); off = np.where(ring == 0, 1, 0)
        ox = np.where(np.arange(n2) == 0, -d, np.where(np.arange(n2) == n2 - 1, d, 0)); oz = np.where(np.arange(n1) == 0, -d, np.where(np.arange(n1) == n1 - 1, d, 0)); U = U + np.stack([-s.sg * np.repeat(ox[None], n1, 0), np.repeat(oz[:, None], n2, 1)], -1); return lattice(np.stack([X, s.sg * Y, Z], -1), uv=U, out=lambda c: c - np.array((0, s.sg * 1., 0)))


def on_plate(p, m, x, z, lift=0., turn=0.):
    """Puts a mesh that is modelled around (0, 0, 0), looking to +Y, standing up in Z, on a plate."""
    M = p.frame(x, z); return m.moved(M @ rot((0, 1, 0), turn), p.at(x, z, lift))


FRONT = lambda v: np.interp(v, [0, .68, 1], [.126, .126, .092]); BACK = lambda v: np.interp(v, [0, .70, 1], [.128, .128, .094])
def carrier(fl): return Plate(fl.smooth(.007), 1, 1.118, 1.415, FRONT, .021), Plate(fl.smooth(.007), -1, 1.118, 1.445, BACK, .019)


SP = [(.086, .118, 1.390), (.099, .085, 1.462), (.117, .020, 1.516), (.117, -.045, 1.512), (.102, -.105, 1.463), (.086, -.140, 1.425)]                         # middle line of the right shoulder strap
def side(pts, sx): return [(p[0] * sx, *p[1:]) for p in pts]
SW = (.044, .056, .058, .056, .050)
def shoulder(fl, sx, low=True, rows=None): return strap(fl.smooth(.012), side(SP, sx), SW, .0100, 0., low, .026, .0035, 3., rows=rows)
def cummer(fl, sx, low=True, rows=None): return strap(fl.smooth(.014), side([(.098, .125, 1.190), (.150, .085, 1.190), (.190, .0, 1.192), (.165, -.080, 1.195), (.098, -.120, 1.200)], sx), .108, .0062, 0., low, .040, .0025, 3., cross=5, rows=rows)
def side_strap(fl, sx, z, low=True, rows=None, off=0.): return strap(fl.smooth(.010), side([(.100, .125, z), (.150, .085, z), (.190, .0, z), (.165, -.080, z), (.100, -.120, z)], sx), .025, .0022, off, low, .045, .0008, 3., rows=rows)


def ring_pts(z, a0, a1, n, rx=.19, ry=.14, y0=-.01, tilt=0.): a = rad(np.linspace(a0, a1, n)); return np.stack([rx * np.sin(a), y0 + ry * np.cos(a), np.full(n, z) + tilt * np.cos(a)], 1)
def belt(fl, low=True, width=.044, thick=.0050, z=1.047, rows=None, off=0.): return strap(fl.smooth(.006), ring_pts(z, 1, 359, 25), width, thick, off, low, .043, .0012, 3., rows=rows)
def support(fl, low=True): return strap(fl.smooth(.011), [(x, y, z + .020 * (1 - np.cos(a)) / 2 + .010) for (x, y, z), a in zip(ring_pts(1.045, 2, 358, 25), rad(np.linspace(2, 358, 25)))], (.088, .092, .110, .150, .182, .182, .150, .110, .092, .088), .0065, .001, low, .043, .0030, 3., cross=6)


def leg_band(fl, sx, z, width, thick, a0=0., a1=360., low=True, off=0., step=.034, c=(.121, .010), rows=None):
    a = np.linspace(a0, a1, 21); r = .10; p = np.stack([sx * c[0] + r * np.sin(rad(a)) * 1., c[1] + r * np.cos(rad(a)), np.full(21, z)], 1); return strap(fl.smooth(.008), p, width, thick, off, low, step, .0010, 3., rows=rows)


# ================================================================ pouches and small things, modelled around the origin
def pouch(w=.070, h=.112, d=.028, low=True): return rbox(w, d, h, .0045, 1 if low else 5, bulge=.0015, back=False, n=1 if low else 14).moved(None, (0, d / 2, 0))
def magazine(low=True): return rbox(.056, .020, .040, .003, 1 if low else 4, back=False, n=1 if low else 6).moved(None, (0, .014, 0))


NOD = -24.
def lamp(low=True):
    """Right angle torch: upright body, head looks to +Y, belt clip behind. Lens is separate (lamp_lens)."""
    n = 10 if low else 48; b = lathe([(.0100, -.052), (.0140, -.049), (.0140, -.020), (.0150, -.018), (.0150, -.004), (.0160, .010), (.0150, .020), (.0085, .0245)] if low else [(.0100, -.052), (.0125, -.0515), (.0140, -.0490), (.0140, -.0440), (.0132, -.0430), (.0132, -.0405), (.0140, -.0395), (.0140, -.0205), (.0146, -.0200), (.0150, -.0180), (.0150, -.0165), (.0142, -.0160), (.0142, -.0140), (.0150, -.0135), (.0150, -.0040), (.0160, .0060), (.0162, .0120), (.0158, .0180), (.0140, .0225), (.0085, .0245)], n, True, True)
    h = lathe([(.0130, -.004), (.0165, .004), (.0200, .010), (.0200, .024), (.0172, .0245), (.0168, .0200)] if low else [(.0130, -.004), (.0150, .001), (.0168, .0045), (.0190, .0075), (.0198, .0100), (.0200, .0120)] + [(r, .0125 + .0019 * i + dz) for i in range(5) for r, dz in ((.0200, .0), (.0188, .0004), (.0188, .0010), (.0200, .0014))] + [(.0202, .0228), (.0198, .0240), (.0185, .0245), (.0172, .0243), (.0169, .0232), (.0168, .0200)], 14 if low else 60, False, False).moved(rot((1, 0, 0), NOD) @ rot((1, 0, 0), -90), V3(0, 0, .006) + rot((1, 0, 0), NOD) @ V3(0, .004, 0))
    c = rbox(.014, .0045, .060, .0014, 1 if low else 3).moved(None, (0, -.0165, -.022)); return merge([b, h, c])
def lamp_lens(low=True): return lathe([(.0168, 0.), (.0120, .0014), (.0050, .0022), (.0004, .0024)] if low else [(r, .0024 * (1 - (r / .0168) ** 2)) for r in np.linspace(.0168, .0004, 14)], 14 if low else 60, False, False).moved(rot((1, 0, 0), NOD) @ rot((1, 0, 0), -90), V3(0, 0, .006) + rot((1, 0, 0), NOD) @ V3(0, .0240, 0))


def buckle(w=.034, h=.030, d=.0075, low=True): return prism(rrect(w, h, .004, 1 if low else 6), d, .0016, 1 if low else 4, False).moved(None, (0, d / 2 - .001, 0))
def tube(pts, r, n=5, seg=10, low=True, caps=True, scale=None): m = seg if low else seg * 6; q = spl(pts, m + 1); return sweep(q, circle(r, n if low else 20), up=(0, .3, 1), caps=caps, scale=None if scale is None else np.interp(np.linspace(0, 1, m + 1), np.linspace(0, 1, len(scale)), scale))


def handle(p, low=True):
    """Drag handle on top of the back bag."""
    a, b = p.at(-.052, 1.418, .001), p.at(.052, 1.418, .001); q = spl([a, a + V3(.004, -.010, .022), (a + b) / 2 + V3(0, -.016, .032), b + V3(-.004, -.010, .022), b], 9 if low else 60); return sweep(q, rrect(.0035, .024, .001, 0 if low else 3), up=(0, -1, 0))


# ================================================================ heads
def shell_dome(rim, top, bulge, nu, nv, low, field=None, off=.004, k=7, back=None):
    """Hat: closed rim curve (function of the angle 0..360, 0 = front, 90 = right side) -> top point. bulge(t) = how round. nu, nv = columns and rows of the game mesh."""
    a = np.linspace(0, 360, nu if low else nu * k, endpoint=False); t = np.linspace(0, 1, nv + 1 if low else nv * k + 1); R_ = np.array([rim(x) for x in a]); P = []
    for s in t: f, z = bulge(s); c = lerp(np.array(top)[None], R_, f); c[:, 2] = R_[:, 2] + (top[2] - R_[:, 2]) * z; P.append(c)
    P = np.array(P); P[-1] = np.array(top)
    if field is not None:
        d, n = field.dn(P); P = P + n * np.clip(off - d, 0, .03)[..., None]
    return P, a, t


def dome_uv(P, a, t, turn=180.):
    """Unrolled like a flower of two halves: polar around the top, true lengths along the ribs."""
    d = np.linalg.norm(np.diff(P[::-1], axis=0), axis=2); r = np.r_[np.zeros((1, P.shape[1])), np.cumsum(d, 0)][::-1]; r = np.concatenate([r, r[:, :1]], 1); th = rad(np.r_[a, 360.]); return r, th


def polar(P, a, out=(0, 0, 1.70), squeeze=.84):
    """Hat as a mesh; texture: two half discs (front half, back half), slightly squeezed because a dome is not flat."""
    n = P.shape[1]; r, th = dome_uv(P, a, None); h = n // 4; m = []
    for part in (0, 1):                                                                            # front half: -90..90, back half: 90..270
        i = np.arange(-h, h + 1) + (0 if part == 0 else n // 2); q = P[:, i % n]; ang = (rad(a[1] - a[0]) * np.arange(-h, h + 1)) * squeeze; rr = r[:, i % n]; uv = np.stack([rr * np.sin(-ang), -rr * np.cos(ang)], -1); m.append(lattice(q, uv=uv, out=out))
    lo = m[0].UV.reshape(-1, 2).max(0)[0] - m[1].UV.reshape(-1, 2).min(0)[0] + .004; m[1].UV = m[1].UV + (lo, 0); return weld(cat(m))


# ================================================================ glow strips
SG = .0180
def strip_shoulder(fl, sx, low=True, rows=None, off=.0096):
    """Along the outer half of the shoulder strap, from the chest over the shoulder to the shoulder blade."""
    q = spl([(p[0] + (.012 if 0 < i < 5 else .006), *p[1:]) for i, p in enumerate(SP)], 60)[6:-4]; return strap(fl.smooth(.012), side(q.tolist(), sx), SG, .0032, off, low, .020, .0010, 3., rows=rows)
def bar_on(p, x0, x1, z, w, thick, low=True, lift=-.0008, bow=0.):
    """Straight band on a plate bag."""
    n = 6 if low else 80; x = np.linspace(x0, x1, n + 1); y = [(-w / 2, 0.), (-w / 2 + .0010, thick), (w / 2 - .0010, thick), (w / 2, 0.)]; P = np.array([p.at(x, z + h + bow * (1 - (2 * (x - x0) / (x1 - x0) - 1) ** 2), lift + t) for h, t in y]).transpose(1, 0, 2); u = np.array([0, thick, w - .002 + thick, w - .002 + 2 * thick]); m = lattice(P, uv=np.stack(np.meshgrid(u - u.mean(), x - x0), -1)); nn = np.cross(m.V[m.F[:, 1]] - m.V[m.F[:, 0]], m.V[m.F[:, 2]] - m.V[m.F[:, 0]]).sum(0); return m if nn[1] * p.sg > 0 else m.flipped()


def lamp_seat(fl, z=1.430):
    """Where the lamp sits: on the left shoulder strap in front. Returns axes (3 x 3) and place."""
    m = shoulder(fl, -1); c = m.path; i = c[:, 1] > .02; q = c[i]; q = q[np.argsort(q[:, 2])]; at = lambda h: np.array([np.interp(h, q[:, 2], q[:, k]) for k in range(3)]); t = unit(at(z + .015) - at(z - .015)); u = unit((.34 * t + .66 * V3(0, 0, 1)) * (.3, 1, 1)); y = unit(np.cross(u, (1, 0, 0))); y = y if y[1] > 0 else -y; M = np.stack([np.cross(y, u), y, u], 1); _, n = fl.smooth(.012).dn(at(z)[None]); return M, at(z) + unit(n[0]) * .0104 + y * .0185

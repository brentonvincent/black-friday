"""Black Friday - attack dog, step 1: one clean symmetric high resolution sculpt from the generated ones, fitted to the joints in dog_rig.py.
The body comes from sculpt b12 (its better foreleg and its better hind leg, mirrored to the other side), the head from a separate snarling head, the tail is ours.
Everything is joined as signed distance volumes, so the skin is one closed surface with a real mouth cavity.
Run with the helper Python (docs/ASSETS.md):   dog_sculpt.py body|head|all|refine <work folder> <folder of the generated sculpts>"""
import os, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdf_lib as sl
import dog_rig as dr
from sdf_lib import ss
STEP = .0015                                               # voxel size
J = {k: np.array(p, float) for k, p in dr.J.items()}


def raw(folder, name, scale, dy=0.0, yaw=0.0, roll=0.0, x0=0.0):
    """Generator space -> ours: meters, +Y forward, +Z up, standing on the floor, symmetry plane at x = 0."""
    d = np.load(os.path.join(folder, name + ".npz")); v = d["v"].astype(float); t = d["t"].astype(np.int64); v = np.stack([-v[:, 2], -v[:, 0], v[:, 1]], 1) * scale; v[:, 2] -= v[:, 2].min(); v[:, 1] += dy; v[:, 0] -= x0
    c, s = np.cos(yaw), np.sin(yaw); v = v @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T; c, s = np.cos(roll), np.sin(roll); v[:, 2] -= .5; v = v @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T; v[:, 2] += .5; return v, t


ANCHOR = [(x, y, z) for y in (-.30, -.18, -.06, .06, .16) for x, z in ((0, .66), (.10, .56), (0, .36))] + [(0, .30, .66), (0, .36, .52), (0, .30, .40), (.10, .28, .52), (.06, .36, .62), (0, .50, .60), (0, -.36, .56), (.05, -.36, .46), (0, -.30, .36)]
FORE = [((.090, .168, .328), (.086, .150, .320)), ((.088, .160, .230), (.083, .156, .230)), ((.085, .163, .118), (.079, .166, .118)), ((.103, .203, .036), (.082, .194, .036)), ((.108, .268, .010), (.084, .258, .010)), ((.100, .180, .0), (.082, .174, .0)), ((.090, .255, .430), (.086, .258, .432))]
HIND = [((.070, -.215, .305), (.082, -.188, .302)), ((.066, -.290, .220), (.078, -.280, .222)), ((.052, -.322, .150), (.072, -.322, .152)), ((.058, -.316, .090), (.072, -.314, .092)), ((.080, -.306, .034), (.075, -.306, .034)), ((.088, -.262, .010), (.076, -.252, .010)), ((.082, -.325, .0), (.075, -.325, .0)), ((.070, -.262, .460), (.070, -.258, .460))]


def body(folder, out):
    v, t = raw(folder, "b12_1", .571, .03, .0076, .0074, .0515); lo, hi = (-.0045, -.555, -.012), (.1305, .585, .87)
    def half(verts, tri, pairs):
        w = sl.Tps([p[0] for p in pairs] + ANCHOR, [p[1] for p in pairs] + ANCHOR)(verts); return sl.from_mesh(w, tri, lo, hi, STEP, BAND)
    front, ax = half(v * [-1, 1, 1], t[:, ::-1], FORE); hind, _ = half(v, t, HIND); X, Y, Z = np.meshgrid(*ax, indexing="ij")
    d = front + (hind - front) * ss(Y, -.02, -.10).astype(np.float32)
    # clean-up: the picture had a harness, whose edges and tufts are only ledges here
    def soften(d, sigma, *balls):
        b = sl.blur(np.concatenate([d[:0:-1][-12:], d]), sigma, STEP)[12:]; m = np.zeros_like(d)
        for c, r, f in balls: m = np.maximum(m, ss(np.sqrt((X - c[0])**2 + (Y - c[1])**2 + ((Z - c[2]) / f)**2), r, r * .55))
        return d + (b - d) * m.astype(np.float32)
    d = soften(d, .012, ((.10, .125, .47), .10, 2.0), ((0, .28, .44), .10, 1.0), ((.05, .30, .52), .08, 1.0), ((.03, -.33, .555), .045, 1.0))
    d = soften(d, .007, ((.08, .125, .100), .040, 1.3), ((.055, .165, .085), .030, 1.6), ((.0, -.02, .40), .13, .8), ((.10, .125, .335), .040, 1.0))
    # tail: bushy in the middle, pointed at the end
    P = [J[k] for k in ("tail_01", "tail_02", "tail_03", "tail_04", "tail_05", "tail_end")]; c = sl.Clay(); R = [.030, .031, .036, .038, .030, .010]; c.cone((0, -.26, .575), P[0], .034, R[0], .03)
    for i in range(5): c.cone(P[i], P[i + 1], R[i], R[i + 1], .018)
    tail = sl.field(*ax, np.array(c.k), np.array(c.a, float), np.array(c.b, float), np.array(c.r, float), np.array(c.w, float), np.array(c.m, float)); d = sl.smin(d, np.minimum(tail, STEP * 6), .022)
    d = np.maximum(d, -(Z + .0002)).astype(np.float32)     # flat soles
    np.savez_compressed(os.path.join(out, "body_sdf.npz"), d=d, x=ax[0], y=ax[1], z=ax[2]); return d, ax


# ------------------------------------------------------------------ head
BAND = STEP * 14                                           # distances are exact this far from the skin
HINGE = np.array([.372, .645])                             # pivot of the jaw in the side view (y, z): where the whole lower jaw turns without sliding along the lips
CORNER = np.array([.4250, .6100])                          # center of the skin's fan, in the open gap just before the corner of the mouth (sculpt pose)
OPENED, REST_OPEN = 32.0, 16.0                             # the sculpt gapes 32 degrees; the rest pose of the game model 16
JAW_LEN = .97
UPPER = np.array([(.300, .560), (.4170, .6110), (.424, .6190), (.435, .629), (.450, .637), (.465, .642), (.480, .6435), (.500, .641), (.520, .636), (.532, .634), (.539, .638), (.546, .648), (.600, .656)])   # lip lines (y, z), open pose
LOWER = np.array([(.300, .640), (.4170, .6110), (.424, .6005), (.434, .5905), (.446, .585), (.458, .576), (.470, .565), (.484, .5535), (.497, .5470), (.508, .5420), (.600, .500)])


def jaw_weight(y, z, corner=CORNER):
    """0 = skull, 1 = lower jaw: a fan around the corner of the mouth, fading out towards the neck."""
    f = (np.degrees(np.arctan2(z - corner[1], y - corner[0])) - 30.0) % 360.0; w = ss(f, 60, 232); w = np.where(f > 322, 0.0, w); return w * ss(y + (z - .60) * .35, .322, .405)


def close_jaw(v, deg, corner=CORNER):
    """Moves points of the open sculpt towards the closed jaw."""
    v = v.copy(); y, z = v[:, 1] - HINGE[0], v[:, 2] - HINGE[1]; w = jaw_weight(v[:, 1], v[:, 2], corner); r = np.hypot(y, z); a = np.arctan2(z, y) + np.radians(deg) * w; r = r * (1 - (1 - JAW_LEN) * w * ss(r, .055, .150)); v[:, 1], v[:, 2] = HINGE[0] + r * np.cos(a), HINGE[1] + r * np.sin(a); return v


def closed_yz(p, deg=OPENED - REST_OPEN): q = close_jaw(np.array([[0, p[0], p[1]]], float), deg)[0]; return q[1:]


def head(folder, out, bd, ax, name="h43_2"):
    d0 = np.load(os.path.join(folder, name + ".npz")); v = d0["v"].astype(float); t = d0["t"].astype(np.int64); v = np.stack([-v[:, 2] * .94, -v[:, 0], v[:, 1]], 1) * .212; a = np.radians(-6.0); c, s = np.cos(a), np.sin(a); v = v @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T + np.array((0, .360, .640))
    lo, hi = (-.0045, .1305, .432), (.1305, .585, .870); d, hx = sl.from_mesh(v, t, lo, hi, STEP, BAND); X, Y, Z = np.meshgrid(*hx, indexing="ij")
    def soften(d, sigma, *balls):
        b = sl.blur(np.concatenate([d[:0:-1][-12:], d]), sigma, STEP)[12:]; m = np.zeros_like(d)
        for c, r in balls: m = np.maximum(m, ss(np.sqrt((X - c[0])**2 + (Y - c[1])**2 + (Z - c[2])**2), r, r * .5))
        return d + (b - d) * m.astype(np.float32)
    d = soften(d, .0045, ((.064, .393, .615), .034)); d = soften(d, .0065, ((.090, .315, .625), .070), ((.085, .335, .565), .060)); d = soften(d, .003, ((.05, .345, .640), .055), ((.085, .30, .69), .05))
    puff = lambda d, pts, sigma, amp: d - (amp * np.exp(-(curve_dist(X, Y, Z, pts) / sigma)**2)).astype(np.float32)          # swells the skin along a line
    chin = np.sqrt((X / .0185)**2 + ((Y - .4935) * .77 - (Z - .5385) * .64)**2 / .0150**2 + ((Y - .4935) * .64 + (Z - .5385) * .77)**2 / .0112**2); d = sl.smin(d, ((chin - 1) * .0112).astype(np.float32), .010)
    # ---- mouth: open the gap between the lips, then hollow the inside, leaving lips of even thickness
    y1, z1 = hx[1], hx[2]; up, lw = np.interp(y1, *UPPER.T), np.interp(y1, *LOWER.T); gap = np.maximum(Z - up[None, :, None], lw[None, :, None] - Z); gap = np.maximum(gap, .416 - Y); fill = sl.Clay().cone2((.0185, .425, .578), (.0095, .488, .5405), .0130, .0098, .006).cone((0, .425, .568), (0, .490, .539), .016, .0095, .006).cone2((.022, .420, .640), (.0085, .524, .6525), .0200, .0125, .006).cone((0, .410, .645), (0, .528, .656), .024, .0130, .006).cone((0, .385, .612), (0, .425, .606), .030, .026, .006); d = sl.smin(d, sl.field(*hx, np.array(fill.k), np.array(fill.a, float), np.array(fill.b, float), np.array(fill.r, float), np.array(fill.w, float), np.array(fill.m, float)), .004); d = soften(d, .003, ((0, .507, .546), .022)); solid = d.copy()
    d = sl.smax(d, -gap, .0035)
    palate = np.interp(y1, (.36, .40, .43, .46, .50, .53, .56), (.622, .634, .647, .655, .656, .652, .650)); fl = np.interp(y1, (.36, .40, .42, .44, .46, .48, .50, .52), (.590, .585, .577, .566, .554, .538, .524, .516))
    lip = np.interp(y1, (.40, .42, .45, .47), (.017, .014, .008, .0062)); cav = np.maximum(np.maximum(solid + lip[None, :, None], Z - palate[None, :, None] - .10 * X), fl[None, :, None] - Z); cav = sl.smax(cav, .388 - Y, .012); d = sl.smax(d, -cav, .0025)
    # ---- eyes: pocket for the eyeball and an almond opening, outer corner higher; a hard brow above
    E, R0 = EYE, EYE_R; f, s2, u2 = eye_axes()
    px, py, pz = X - E[0], Y - E[1], Z - E[2]; ds = np.sqrt(px**2 + py**2 + pz**2); a1 = px * s2[0] + py * s2[1] + pz * s2[2]; b1 = px * u2[0] + py * u2[1] + pz * u2[2]; c1 = px * f[0] + py * f[1] + pz * f[2]
    d = puff(d, [(.012, .476, .7020), (.028, .467, .7118), (.044, .452, .7215), (.057, .434, .7280)], .0070, .0058); d = puff(d, [(.020, .463, .694), (.034, .458, .691), (.047, .447, .694)], .0050, .0016)      # brow, lower lid
    hw, hh = LID_W, np.where(b1 > 0, LID_UP, LID_DOWN); alm = (np.sqrt((a1 / hw)**2 + (b1 / hh)**2) - 1) * hh * .9; alm = np.maximum(alm, -(ds - (R0 - .0016))); alm = np.maximum(alm, -c1 + .002); d = sl.smax(d, -alm, .0022).astype(np.float32)      # opening between the lids, with a bed for the eyeball
    d = soften(d, .0009, (tuple(E), .024)); np.savez_compressed(os.path.join(out, "head_open.npz"), d=d, x=hx[0], y=hx[1], z=hx[2]); hv, ht = sl.to_mesh(d, hx)
    iu, il = np.interp(hv[:, 1], *UPPER.T), np.interp(hv[:, 1], *LOWER.T); f = trilinear(cav, hx, hv); deep = (np.abs(f) < .0014) & ((hv[:, 2] > iu + .0028) | (hv[:, 2] < il - .0028) | (hv[:, 1] < .4160))      # skin inside the mouth, behind the lips
    # ---- half close the jaw, lift the lip off the teeth
    jw = jaw_weight(hv[:, 1], hv[:, 2]); hv = close_jaw(hv, OPENED - REST_OPEN); hv = lift_lip(hv); d_ = np.maximum(hv[:, 1] - .506, 0); hv[:, 1] -= (d_ - d_ / (1 + d_ / .065)) * ss(jw, .5, .95);      # the chin tucks in behind the upper front teeth
    np.savez(os.path.join(out, "mouth_raw.npz"), v=hv.astype(np.float32), deep=deep, jaw=jw.astype(np.float32)); h2, _ = sl.from_mesh(hv, ht, lo, hi, STEP, BAND)
    # ---- on the neck of the body
    i0 = [int(round((l - a[0]) / STEP)) for l, a in zip(lo, ax)]; sl_ = tuple(slice(i, i + n) for i, n in zip(i0, h2.shape)); q = (Y - .292) * .80 + (Z - .598) * .60; w = ss(q, -.034, .020).astype(np.float32); full = bd.copy(); sub = full[sl_]; full[sl_] = sub * (1 - w) + h2 * w
    b = sl.blur(np.concatenate([full[:0:-1][-24:], full]), .011, STEP)[24:]; XX, YY, ZZ = np.meshgrid(*ax, indexing="ij"); m = np.zeros_like(full)      # ease the seams of the neck
    for c, r in (((0, .195, .625), .085), ((.075, .235, .565), .075), ((0, .262, .665), .045), ((.05, .315, .50), .055)): m = np.maximum(m, ss(np.sqrt((XX - c[0])**2 + (YY - c[1])**2 + (ZZ - c[2])**2), r, r * .45).astype(np.float32))
    return full + (b - full) * m


def trilinear(d, ax, p):
    from scipy.ndimage import map_coordinates
    return map_coordinates(d, [(p[:, k] - ax[k][0]) / STEP for k in range(3)], order=1, mode="nearest")


def curve_dist(X, Y, Z, pts):
    """Distance of grid points to a polyline."""
    best = np.full(X.shape, 1e3, np.float32)
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float); u = b - a; k = np.clip(((X - a[0]) * u[0] + (Y - a[1]) * u[1] + (Z - a[2]) * u[2]) / (u @ u), 0, 1); best = np.minimum(best, np.sqrt((X - a[0] - k * u[0])**2 + (Y - a[1] - k * u[1])**2 + (Z - a[2] - k * u[2])**2))
    return best


EYE = np.array([.0325, .4465, .7040]); EYE_R = .0112; EYE_DIR = np.array([.60, .80, .06])
LID_W, LID_UP, LID_DOWN, LID_TILT = .0122, .0031, .0047, np.radians(18)      # half width and heights of the opening between the lids: narrowed, outer corner up


def eye_axes():
    f = EYE_DIR / np.linalg.norm(EYE_DIR); side = np.cross((0, 0, 1.0), f); side /= np.linalg.norm(side); side *= np.sign(side[0]); up = np.cross(f, side); up *= np.sign(up[2]); t = LID_TILT; return f, side * np.cos(t) + up * np.sin(t), up * np.cos(t) - side * np.sin(t)


FOLDS = [([(.537, .672), (.517, .678), (.497, .684), (.478, .694)], .0014), ([(.532, .6625), (.512, .667), (.490, .673), (.469, .684)], .0020), ([(.522, .653), (.503, .657), (.480, .664), (.461, .675)], .0019), ([(.500, .649), (.478, .654), (.458, .665)], .0013)]


FORE_C = np.array([(0, .083, .215), (.036, .082, .200), (.05, .081, .186), (.08, .0795, .172), (.12, .079, .164), (.16, .080, .160), (.23, .0815, .158), (.30, .083, .162), (.36, .084, .160)])      # z, x, y: middle of the lower legs
HIND_C = np.array([(0, .076, -.290), (.034, .075, -.300), (.06, .0735, -.308), (.09, .072, -.314), (.12, .072, -.317), (.15, .072, -.318), (.185, .074, -.300), (.22, .076, -.280), (.25, .077, -.262), (.30, .080, -.235), (.38, .083, -.205)])
FORE_S = np.array([(0, .95), (.035, .95), (.055, .89), (.08, .82), (.12, .86), (.16, .84), (.22, .90), (.28, .96), (.33, 1)])      # z, thickness
HIND_S = np.array([(0, .95), (.034, .95), (.06, .88), (.09, .84), (.13, .88), (.17, .92), (.22, .93), (.27, .97), (.33, 1)])


# the upright ear: height, middle (x, y), how much wider the blade gets there; half width afterwards. The blade runs from the inner front edge to the outer back edge.
EAR = np.array([[.752, .0600, .3640, 1.00, .0400], [.760, .0620, .3650, 1.05, .0340], [.770, .0640, .3685, 1.20, .0330], [.780, .0655, .3705, 1.37, .0315], [.790, .0675, .3710, 1.51, .0288], [.800, .0690, .3710, 1.60, .0256], [.810, .0705, .3710, 1.61, .0217], [.820, .0720, .3710, 1.50, .0172], [.830, .0725, .3710, 1.36, .0116], [.840, .0725, .3705, 1.20, .0045]])
EAR_AXIS = np.array([.766, -.643])


def refine(v):
    """Last touches on the finished surface: lean lower legs, a clear point of the hock, ears that stand upright and closer together, a stronger nose."""
    v = v.copy(); s = np.sign(v[:, 0]); x, y, z = np.abs(v[:, 0]), v[:, 1].copy(), v[:, 2].copy()
    for C, S, m in ((FORE_C, FORE_S, (y > .05) & (y < .32)), (HIND_C, HIND_S, (y > -.380) & (y < -.10) & (x > .028))):
        k = np.where(m & (z < .33), np.interp(z, *S.T), 1.0); cx, cy = np.interp(z, C[:, 0], C[:, 1]), np.interp(z, C[:, 0], C[:, 2]); x = cx + (x - cx) * k; y = cy + (y - cy) * k
    y -= .0050 * np.exp(-((x - .073)**2 + (y + .345)**2 + (z - .158)**2) / .013**2); z += .0015 * np.exp(-((x - .073)**2 + (y + .345)**2 + (z - .164)**2) / .012**2)
    e = .006 * np.logaddexp(0, (z - .742) / .006) * ss(x, .018, .042) * ss(y, .300, .325) * ss(y, .455, .430); x = x - e * .17 - .0030 * ss(e, 0, .02)
    cx, cy, k = (np.interp(z, EAR[:, 0], EAR[:, i]) for i in (1, 2, 3)); on = (z > .752) & (x > .028) & (y > .315) & (y < .425); u = ((x - cx) * EAR_AXIS[0] + (y - cy) * EAR_AXIS[1]) * (k - 1) * on; x = x + u * EAR_AXIS[0]; y = y + u * EAR_AXIS[1]      # a broad blade instead of a horn
    c = np.array([0, .5520, .6635]); q = np.stack([x, y, z], 1) - c; g = 1 + .11 * ss(np.linalg.norm(q, axis=1), .030, .012); x, y, z = (c + q * g[:, None]).T
    return np.stack([np.where(s == 0, 0, s * np.maximum(x, 0)), y, z], 1)


def lift_lip(v):
    """Snarl: the upper lip draws up over the canine and the first cheek teeth, the skin piles up in folds between lip and nose."""
    v = v.copy(); s = np.sign(v[:, 0]); x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; fr = ss(y, .518, .536); g = np.exp(-(np.minimum(y - .515, 0) / .034)**2 - ((z - (.640 - .005 * fr)) / (.0135 - .0075 * fr))**2) * (.75 + .25 * ss(x, .006, .020)); up = z > np.interp(y, *UPPER.T) - .004; v[:, 2] += .0082 * g * up
    side = ss(x, .008, .016) * up
    for pts, amp in FOLDS:
        P = np.array(pts, float); lo, hi = P[:, 0].min(), P[:, 0].max(); q = (y - lo) / (hi - lo); wob = .0013 * np.sin(y * 150 + amp * 9000) + .0004 * np.sin(y * 390 + amp * 4000)      # folds wander and die out at both ends
        dz = np.abs(z - np.interp(y, P[::-1, 0], P[::-1, 1]) - wob) * .95; fade = ss(q, -.02, .30) * ss(q, 1.04, .72) * (.9 + .25 * np.sin(y * 170 + amp * 7000))
        v[:, 0] += s * amp * side * fade * (np.exp(-(dz / .0027)**2) - .45 * np.exp(-(dz / .0050)**2)) * 1.6
    return v


def mirror(d, ax):
    """Half volume (x from a little below 0) -> whole one."""
    k = int(np.argmin(np.abs(ax[0]))); full = np.concatenate([d[:k:-1], d[k:]]); return full, [np.concatenate([-ax[0][:k:-1], ax[0][k:]]), ax[1], ax[2]]


if __name__ == "__main__":
    what, out, folder = sys.argv[1:4]                      # refine: only the last touches, takes seconds
    if what != "refine":
        if what in ("body", "all"): d, ax = body(folder, out)
        else: q = np.load(os.path.join(out, "body_sdf.npz")); d, ax = q["d"], [q["x"], q["y"], q["z"]]
        if what in ("head", "all"): d = head(folder, out, d, ax)
        v, t = sl.biggest(*sl.to_mesh(*mirror(d, ax))); np.savez(os.path.join(out, "dog_raw.npz"), v=v.astype(np.float32), t=t)
    q = np.load(os.path.join(out, "dog_raw.npz")); v, t = refine(q["v"].astype(float)), q["t"]; np.savez(os.path.join(out, "dog_high.npz"), v=v.astype(np.float32), t=t); q = np.load(os.path.join(out, "mouth_raw.npz")); np.savez(os.path.join(out, "mouth_tag.npz"), v=refine(q["v"].astype(float)).astype(np.float32), deep=q["deep"], jaw=q["jaw"]); print("[sculpt]", len(t), "triangles", v.min(0).round(3), v.max(0).round(3))

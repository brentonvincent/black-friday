"""Black Friday - full-body pose solver and motion curves for the `human` skeleton. Plain numpy, no Blender needed.

A clip describes what a person does (where the hips, chest, head, hands, gun and feet are); `solve()` turns that into bone matrices with two-bone IK.
Angles in degrees. Body angles are triples (yaw, lean, side): yaw + turns left, lean + tips forward, side + tips to the right.
Space: the armature space of base_rig.py (Z up, facing +Y, right = +X). The root bone always stays at the origin; the ground is z = 0.
"""
import functools, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_rig as R

D = np.pi / 180
V = lambda *a: np.array(a, float)


# ---------------------------------------------------------------- rotations (3x3)
def rx(a): c, s = np.cos(a * D), np.sin(a * D); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a * D), np.sin(a * D); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a * D), np.sin(a * D); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def raxis(ax, a):
    ax = R._n(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); s, c = np.sin(a * D), np.cos(a * D)
    return np.eye(3) + s * K + (1 - c) * K @ K


def body(yaw=0., lean=0., side=0.): return rz(yaw) @ rx(-lean) @ ry(side)


def rotvec(M):
    """Rotation matrix -> axis * angle (radians)."""
    c = np.clip((np.trace(M) - 1) / 2, -1, 1); a = np.arccos(c)
    if a < 1e-7: return np.zeros(3)
    if a > np.pi - 1e-4:
        B = (M + np.eye(3)) / 2; i = int(np.argmax(np.diag(B))); v = B[i] / np.sqrt(max(B[i, i], 1e-12)); return R._n(v) * a
    return np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) * a / (2 * np.sin(a))


def expm(v):
    a = np.linalg.norm(v)
    return np.eye(3) if a < 1e-9 else raxis(v / a, a / D)


def slerp(A, B, t): return A @ expm(rotvec(A.T @ B) * t)


def frame(y, z):
    """Rotation whose Y axis is y and whose Z axis is as close as possible to z."""
    y = R._n(y); z = np.asarray(z, float) - y * np.dot(z, y); z = R._n(z); return np.stack([np.cross(y, z), y, z], 1)


def look(y, up=(0, 0, 1)): return frame(y, up)


def aimed(a, b):
    """Smallest rotation taking direction a to b."""
    a, b = R._n(a), R._n(b); c = np.cross(a, b); d = np.dot(a, b)
    if d < -.99999: return raxis(np.cross(a, V(0, 0, 1)) if abs(a[2]) < .9 else V(1, 0, 0), 180)
    K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]]); return np.eye(3) + K + K @ K / (1 + d)


def T(rot, pos):
    m = np.eye(4); m[:3, :3] = rot; m[:3, 3] = pos; return m


def inv(M):
    m = np.eye(4); m[:3, :3] = M[:3, :3].T; m[:3, 3] = -M[:3, :3].T @ M[:3, 3]; return m


# ---------------------------------------------------------------- curves
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def smoother(x): x = np.clip(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10)
def ramp(t, a, b): return smooth((t - a) / (b - a))
def bump(t, a, b): x = np.clip((t - a) / (b - a), 0, 1); return np.sin(np.pi * x) ** 2


def _vals(pts): return np.array([p[0] for p in pts], float), np.array([np.atleast_1d(np.asarray(p[1], float)) for p in pts])


def keys(t, *pts, ease="auto"):
    """Interpolate keys (time, value). auto: smooth, never overshoots (monotone cubic); soft: rounder, may overshoot a little; lin: straight."""
    x, y = _vals(pts); scalar = np.ndim(pts[0][1]) == 0; n = len(x)
    if t <= x[0]: r = y[0]
    elif t >= x[-1]: r = y[-1]
    else:
        i = int(np.searchsorted(x, t) - 1); h = x[i + 1] - x[i]; u = (t - x[i]) / h
        if ease == "lin": r = y[i] + (y[i + 1] - y[i]) * u
        else:
            d = np.diff(y, axis=0) / np.diff(x)[:, None]; m = np.zeros_like(y)
            if n > 2:
                h0, h1 = np.diff(x)[:-1, None], np.diff(x)[1:, None]
                if ease == "auto":
                    s = d[:-1] * d[1:]; w1, w2 = 2 * h1 + h0, h1 + 2 * h0
                    with np.errstate(divide="ignore", invalid="ignore"): hm = (w1 + w2) / (w1 / d[:-1] + w2 / d[1:])
                    m[1:-1] = np.where(s > 0, hm, 0)
                else: m[1:-1] = (d[:-1] * h1 + d[1:] * h0) / (h0 + h1)
            r = _herm(y[i], m[i] * h, y[i + 1], m[i + 1] * h, u)
    return float(r[0]) if scalar else np.array(r)


def _herm(p0, m0, p1, m1, u): u2, u3 = u * u, u * u * u; return (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 + (3 * u2 - 2 * u3) * p1 + (u3 - u2) * m1


def cyc(u, *pts):
    """Periodic smooth curve through (phase, value) keys; phase 0..1."""
    x, y = _vals(pts); scalar = np.ndim(pts[0][1]) == 0; o = np.argsort(x); x, y = x[o], y[o]; n = len(x); u = u % 1.0
    if u < x[0]: u += 1
    X = np.concatenate([x, x[:3] + 1]); Y = np.concatenate([y, y[:3]]); i = int(np.searchsorted(X, u, side="right") - 1); i = min(i, n - 1)
    P = lambda k: (x[k % n] + (k // n), y[k % n])
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = P(i - 1), P(i), P(i + 1), P(i + 2); h = x2 - x1
    m1 = ((y1 - y0) / (x1 - x0) * (x2 - x1) + (y2 - y1) / (x2 - x1) * (x1 - x0)) / (x2 - x0); m2 = ((y2 - y1) / (x2 - x1) * (x3 - x2) + (y3 - y2) / (x3 - x2) * (x2 - x1)) / (x3 - x1)
    r = _herm(y1, m1 * h, y2, m2 * h, (u - x1) / h); return float(r[0]) if scalar else r


def wave(u, amp, phase=0., n=1): return amp * np.cos(2 * np.pi * n * (u - phase))


def noise(u, seed, amp=1., cycles=(1, 2, 3)):
    """Loopable drift for idles."""
    r = np.random.RandomState(seed); return amp * sum(np.sin(2 * np.pi * (c * u + r.rand())) * (.9 ** c) / (i + 1) for i, c in enumerate(cycles)) / 1.6


def spring(vals, dt, freq, damp=.7, loop=False, init=None):
    """Second-order follow-through: vals (frames, k) -> lagging, slightly overshooting copy. For loops it runs until periodic."""
    v = np.asarray(vals, float); one = v.ndim == 1; v = v[:, None] if one else v; w = 2 * np.pi * freq; x = v[0].copy() if init is None else np.array(init, float); s = np.zeros_like(x); out = np.empty_like(v); sub = 8; h = dt / sub; n = len(v); m = n - 1 if loop else n
    for rep in range(6 if loop else 1):
        for i in range(m):
            out[i] = x; a = v[i]; b = v[(i + 1) % m] if loop else v[min(i + 1, n - 1)]
            for k in range(sub): tgt = a + (b - a) * (k + 1) / sub; s += (w * w * (tgt - x) - 2 * damp * w * s) * h; x = x + s * h
    if loop: out[-1] = out[0]
    return out[:, 0] if one else out


# ---------------------------------------------------------------- rest data
REST = R.REST; HEAD = R.HEAD
L_UA, L_FA, L_TH, L_CA = R.LEN["upperarm_r"], R.LEN["forearm_r"], R.LEN["thigh_r"], R.LEN["calf_r"]
SOLE = HEAD["foot_r"][2]                                             # ankle height with the foot flat
FOOT_YAW0 = -np.degrees(np.arctan2(*(HEAD["toe_r"] - HEAD["foot_r"])[:2]))   # rest toe-out of the right foot (negative yaw = turned right)
HEEL_BACK, BALL_FWD, TOE_FWD = .072, float(np.linalg.norm((HEAD["toe_r"] - HEAD["foot_r"])[:2])), float(np.linalg.norm((R.TAIL["toe_r"] - HEAD["foot_r"])[:2]))
BALL_H = HEAD["toe_r"][2]
W_LOCAL, P_LOCAL = R.REST_LOCAL["weapon"], R.REST_LOCAL["prop_l"]


class Arm:
    """Where a hand goes. pos = wrist, rot = hand frame (columns: back/palm axis, along the fingers, thumb side), elbow = direction the elbow points."""
    def __init__(s, pos, rot, elbow=(0, 0, -1), curl=0., thumb=0., space="world", clav=(0., 0.), elbow_space=None): s.pos, s.rot, s.elbow, s.curl, s.thumb, s.space, s.clav, s.elbow_space, s.palm = np.asarray(pos, float), np.asarray(rot, float), np.asarray(elbow, float), curl, thumb, space, clav, elbow_space, False


def hand_rot(along, thumb, side):
    """Hand frame from two directions: along the fingers and toward the thumb."""
    return frame(along, thumb)


class Foot:
    """Ankle position, yaw (0 = straight ahead, + left), pitch (+ toes up), roll, toe bend (+ toes up relative to the foot), knee = direction the knee points or None."""
    def __init__(s, pos, yaw=0., pitch=0., roll=0., toe=0., knee=None): s.pos, s.yaw, s.pitch, s.roll, s.toe, s.knee = np.asarray(pos, float), yaw, pitch, roll, toe, knee


def flat_foot(x, y, yaw=0., heel=0., side="r"):
    """Foot standing on the ground at ankle (x, y). heel > 0 lifts the heel by that many degrees around the ball, toes stay down."""
    d = rz(yaw) @ V(0, 1, 0); ball = V(x, y, 0) + d * BALL_FWD + V(0, 0, BALL_H); M = rz(yaw) @ rx(-heel); return Foot(ball - M @ V(0, BALL_FWD, BALL_H - SOLE), yaw, -heel, 0, heel)


def _ik(a, c, l1, l2, pole, soft=.985):
    """Middle joint of a two-bone chain from a to c. Returns (mid, reached end, stretch ratio)."""
    d = c - a; L = np.linalg.norm(d); full = l1 + l2; ratio = L / full; n = d / max(L, 1e-6)
    if ratio > soft:                                                # ease into the straight limb instead of snapping
        L = full * (soft + (1 - soft) * (1 - np.exp(-(ratio - soft) / (1 - soft)))) * .9995
    L = max(L, abs(l1 - l2) + .02); p = np.asarray(pole, float); p = p - n * np.dot(p, n); p = R._n(p) if np.linalg.norm(p) > 1e-6 else R._n(np.cross(n, V(1, .3, .1)))
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(l1 * l1 - x * x, 1e-8)); return a + n * x + p * h, a + n * L, ratio


def _turned(sh, pos, pole, deg):
    """The elbow direction swung around the line from shoulder to hand."""
    if not deg: return pole
    d = R._n(pos - sh); q = np.asarray(pole, float); return raxis(d, deg) @ (q - d * np.dot(q, d))


def _swing_twist(rest_rot, y, x_axis, base, keep):
    """Bone frame with Y along y. Roll: `keep` of the way from the plain swing of the rest frame (carried by base) to the hinge axis x_axis."""
    S = aimed(base @ rest_rot[:, 1], y) @ base @ rest_rot; x = x_axis - y * np.dot(x_axis, y); x = R._n(x); a = np.arctan2(np.dot(np.cross(S[:, 0], x), y), np.dot(S[:, 0], x)); return raxis(y, a / D * keep) @ S


class Pose:
    """Everything a clip says about one frame. Unset things take sensible standing values."""
    def __init__(s, **k):
        s.pelvis = V(0, 0, 0)            # offset of the hips from the standing position
        s.hips = (0., 0., 0.); s.chest = (0., 0., 0.); s.head = (0., 0., 0.)
        s.gun = None                     # 4x4 grip transform (see gun_in_chest); the right hand holds it
        s.grip = (0., 13., 0.)           # small turn of the gun inside the right hand (yaw, lean, side)
        s.gun_free = None                # 4x4: gun not in the right hand (world)
        s.r = None; s.l = None           # Arm, or for l the string "guard" / "pistol" = on the gun
        s.elbow_r = V(.55, -.25, -1); s.elbow_l = V(-.45, .10, -1)
        s.curl_r = 26.; s.curl_l = 22.; s.thumb_r = 12.; s.thumb_l = 8.
        s.clav_r = (0., 0.); s.clav_l = (0., 0.)     # extra (up, forward)
        s.feet = {"r": flat_foot(HEAD["foot_r"][0], HEAD["foot_r"][1], FOOT_YAW0), "l": flat_foot(HEAD["foot_l"][0], HEAD["foot_l"][1], -FOOT_YAW0)}
        s.spine = (.30, .66); s.neck = .45; s.prop = None    # prop: 4x4 world transform for prop_l
        s.bend = 0.                      # neck this much further forward and down while the head keeps its direction (cheek on the stock)
        s.turn = {"l": 0., "r": 0.}      # elbows swung outward by so many degrees around the line from shoulder to hand (anim_clear.py)
        s.guard = None                   # override of the support hand on the gun: (pos, along, thumb) in gun space
        for a, b in k.items(): setattr(s, a, b)


# support hand under the handguard: palm up, fingers wrap to the right, thumb runs along the left side toward the muzzle
def _support(pos, along, thumb, elbow=None): return dict(pos=np.asarray(pos, float), along=R._n(along), thumb=R._n(thumb))


def guard_hand(roll=33., cross=22., tilt=-6., pos=None):
    """Support hand around the handguard. roll 0 = palm straight up under the gun, 90 = palm on its left side; cross = angle between fingers and barrel."""
    base = frame((np.sin(cross * D), np.cos(cross * D), np.tan(tilt * D)), (-np.cos(cross * D), np.sin(cross * D), 0)); q = ry(roll) @ base; r0 = .012      # contact point moves around the handguard with the roll
    c = V(*R.RIFLE["grip_l"]) + V(0, 0, .030) if pos is None else np.asarray(pos, float); return dict(pos=c + ry(roll) @ V(0, 0, -.030 + 0 * r0), along=q[:, 1], thumb=q[:, 2])


GUARD = guard_hand()
PISTOL_SUPPORT = _support(R.PISTOL["grip_l"], (.42, .90, .05), (-.05, .15, 1.0))


def elbow_out(deg, side="l"):
    """Elbow direction: 0 = straight down, 90 = straight out to the side, negative = tucked under the gun."""
    sx = 1 if side == "r" else -1; return V(np.sin(deg * D) * sx, -.12, -np.cos(deg * D))


def auto_guard(p, rolls=range(0, 91, 10), crosses=range(0, 91, 10), elbows=range(15, 91, 15), pos=None, prefer=(40, 40, 14)):
    """Support hand placement and elbow swing that keep forearm twist and wrist bend within human limits for this pose. Evaluate once per clip and keep it."""
    best = None; keep = p.elbow_l
    for eb in elbows:
        p.elbow_l = elbow_out(eb)
        for ro in rolls:
            for cr in crosses:
                p.guard = guard_hand(ro, cr, pos=pos); i = {}; solve(p, i); tw, wr = i["twist_l"][0], i["wrist_l"][0]
                c = (max(0, abs(tw) - 84) / 12) ** 2 + (max(0, wr - 12) / 20) ** 2 + ((ro - prefer[0]) / 60) ** 2 + ((cr - prefer[1]) / 70) ** 2 + ((eb - prefer[2]) / 20) ** 2
                if best is None or c < best[0]: best = (round(float(c), 2), ro, cr, eb, int(tw), int(wr))
    p.guard = guard_hand(best[1], best[2], pos=pos); p.elbow_l = elbow_out(best[3]); return p.guard, p.elbow_l, best


def palm_to_wrist(palm_pos, rot, side):
    """Wrist position for a palm center: the grip point sits GRIP_ALONG up the hand and GRIP_PALM out of the palm."""
    palm = rot[:, 0] * (-1 if side == "r" else 1); return palm_pos - rot[:, 1] * R.GRIP_ALONG - palm * R.GRIP_PALM - rot[:, 2] * R.GRIP_THUMB


def as3(a): return a if np.ndim(a) == 2 else body(*a)


def spaces(p):
    """Everything a hand or the gun can be attached to, as world transforms: chest, hips, head, neck, gun, prop."""
    if getattr(p, "_sp", None) is not None and p._sp[0] is p.gun and p._sp[1] is p.prop: return p._sp[2]
    Rp, Rc, Rh = as3(p.hips), as3(p.chest), as3(p.head); c0 = V(0, 0, HEAD["thigh_r"][2]); a = c0 + np.asarray(p.pelvis, float) + Rp @ (HEAD["pelvis"] - c0); d1, d2 = slerp(Rp, Rc, p.spine[0]), slerp(Rp, Rc, p.spine[1])
    s1 = a + Rp @ (HEAD["spine_01"] - HEAD["pelvis"]); s2 = s1 + d1 @ (HEAD["spine_02"] - HEAD["spine_01"]); s3 = s2 + d2 @ (HEAD["spine_03"] - HEAD["spine_02"]); nk = s3 + Rc @ (HEAD["neck"] - HEAD["spine_03"]); dn = slerp(Rc, Rh, p.neck); dn = raxis(slerp(Rc, Rh, .5)[:, 0], -p.bend) @ dn if p.bend else dn; hd = nk + dn @ (HEAD["head"] - HEAD["neck"])
    S = {"world": np.eye(4), "chest": T(Rc, s3), "hips": T(Rp, a), "head": T(Rh, hd), "neck": T(dn, nk), "_s1": T(d1, s1), "_s2": T(d2, s2)}
    for k in ("gun", "prop"):
        g = getattr(p, k); g = p.gun_free if g is None and k == "gun" else g
        if g is not None: S[k] = S[g[0]] @ g[1] if isinstance(g, tuple) else g
    p._sp = (p.gun, p.prop, S); return S


def resolve(p, side, a):
    """Any hand target -> Arm in world space."""
    S = spaces(p); sx = 1 if side == "r" else -1; el, cu, th, cl = (p.elbow_r, p.curl_r, p.thumb_r, p.clav_r) if side == "r" else (p.elbow_l, p.curl_l, p.thumb_l, p.clav_l)
    if a == "grip" or (a is None and side == "r" and p.gun is not None): W = S["gun"] @ inv(T(body(*p.grip), V(0, 0, 0))); H = W @ inv(W_LOCAL); return Arm(H[:3, 3], H[:3, :3], el, cu, th, clav=cl)
    if a is None and side == "l" and p.gun is not None: a = "guard"
    if isinstance(a, str) and a in ("guard", "pistol"):
        g = p.guard if a == "guard" and p.guard is not None else (GUARD if a == "guard" else PISTOL_SUPPORT); rot = S["gun"][:3, :3] @ frame(g["along"], g["thumb"]); palm = (S["gun"] @ np.append(g["pos"], 1))[:3]; return Arm(palm_to_wrist(palm, rot, side), rot, el, cu, th, clav=cl)
    if a is None or a == "hang": a = swing_arm(side, 4, 9, 16)
    if a.palm: Q = S[a.space]; rot = Q[:3, :3] @ a.rot; return Arm(palm_to_wrist((Q @ np.append(a.pos, 1))[:3], rot, side), rot, (S["chest"] if a.elbow_space == "chest" else np.eye(4))[:3, :3] @ a.elbow, a.curl, a.thumb, clav=a.clav)
    Q = S[a.space]; return Arm((Q @ np.append(a.pos, 1))[:3], Q[:3, :3] @ a.rot, (Q if a.elbow_space is None else S[a.elbow_space])[:3, :3] @ a.elbow, a.curl, a.thumb, clav=a.clav)


def swing_arm(side, fwd=0., out=8., elbow=15., inward=0., thumb=(0, .45, 1), curl=20., th=10., wrist=0., clav=(0., 0.)):
    """Free arm by joint angles, in chest space: fwd = upper arm forward (+) or back, out = away from the body, elbow = bend, inward = forearm turned toward the middle."""
    sx = 1 if side == "r" else -1; O = ry(-out * sx); ua = O @ rx(fwd) @ V(0, 0, -1); fa = O @ rz(inward * sx) @ rx(fwd + elbow) @ V(0, 0, -1); sh = HEAD[f"upperarm_{side}"] - HEAD["spine_03"]; al = O @ rz(inward * sx) @ rx(fwd + elbow + wrist) @ V(0, 0, -1)
    return Arm(sh + ua * L_UA + fa * L_FA, frame(al, thumb), ua, curl, th, "chest", clav)


def palm_at(space, pos, along, thumb, elbow=(0, 0, -1), curl=22., th=10., clav=(0., 0.), elbow_space="chest"):
    """Hand target given by the middle of the palm instead of the wrist. The elbow direction is in chest space."""
    a = Arm(pos, frame(along, thumb), elbow, curl, th, space, clav, elbow_space); a.palm = True; return a


def _ease_keys(t, times, rows, ease="auto"): return keys(t, *zip(times, rows), ease=ease)


def forearm(p, side, pos, elbow):
    """Frame of the forearm (y toward the wrist) for a hand at pos: same rule as in solve(), with the shoulder at rest in the chest."""
    C_ = spaces(p)["chest"]; sh = (C_ @ np.append(HEAD[f"upperarm_{side}"] - HEAD["spine_03"], 1))[:3]; el, wr, _ = _ik(sh, pos, L_UA, L_FA, elbow); ua, fa = R._n(el - sh), R._n(wr - el); h = np.cross(ua, fa); h = R._n(h) if np.linalg.norm(h) > 1e-5 else C_[:3, :3] @ REST[f"upperarm_{side}"][:3, 0]; return frame(fa, np.cross(h, fa))


def wrist(p, side, a):
    """Hand rotation as a person feels it: turn of the forearm (degrees) and bend of the wrist (2 numbers)."""
    FA = forearm(p, side, a.pos, a.elbow); fa = FA[:, 1]; H0 = a.rot @ REST[f"hand_{side}"][:3, :3].T @ REST[f"forearm_{side}"][:3, :3]; H1 = aimed(H0[:, 1], fa) @ H0; tw = np.arctan2(np.dot(np.cross(FA[:, 0], H1[:, 0]), fa), np.dot(FA[:, 0], H1[:, 0])) / D; sx = 1 if side == "r" else -1
    if tw * sx < -125: tw += 360 * sx                                              # a forearm turns from about -90 (palm down) to +110
    q = (raxis(fa, tw) @ FA).T @ H0[:, 1]; an = np.arccos(np.clip(q[1], -1, 1)); k = an / max(np.hypot(q[0], q[2]), 1e-9); return np.array([tw, q[0] * k, q[2] * k])


def from_wrist(p, side, pos, elbow, w):
    FA = forearm(p, side, pos, elbow); Tw = raxis(FA[:, 1], w[0]) @ FA; an = np.hypot(w[1], w[2]); q = V(0, 1, 0) if an < 1e-9 else V(np.sin(an) * w[1] / an, np.cos(an), np.sin(an) * w[2] / an); H0 = aimed(Tw[:, 1], Tw @ q) @ Tw; return H0 @ REST[f"forearm_{side}"][:3, :3].T @ REST[f"hand_{side}"][:3, :3]


def hand_keys(p, t, side, *pts, ease="auto"):
    """Moves a hand between targets that may live in different spaces ("guard", "pistol", "grip", "hang" or Arm). Returns a world-space Arm.
    The rotation in between goes through forearm turn and wrist bend, so the hand never flips over or takes a way that an arm cannot take."""
    A_ = [resolve(p, side, a) for _, a in pts]; ts = [x[0] for x in pts]; f = lambda g: _ease_keys(t, ts, [np.atleast_1d(np.asarray(g(a), float)) for a in A_], ease)
    pos, elb = f(lambda a: a.pos), f(lambda a: R._n(a.elbow)); return Arm(pos, from_wrist(p, side, pos, elb, f(lambda a: wrist(p, side, a))), elb, float(f(lambda a: a.curl)[0]), float(f(lambda a: a.thumb)[0]), clav=tuple(f(lambda a: a.clav)))


def T_keys(p, t, *pts, ease="auto"):
    """Interpolates transforms given as 4x4 or (space, 4x4). Returns a world 4x4."""
    S = spaces(p); M = [S[m[0]] @ m[1] if isinstance(m, tuple) else m for _, m in pts]; ts = [x[0] for x in pts]; f = lambda c: _ease_keys(t, ts, [m[:3, c] for m in M], ease)
    return T(frame(f(1), f(2)), f(3))


def foot_keys(t, *pts, lift=.10, ease="auto"):
    """Foot between keys (time, Foot). Where two neighbouring keys differ, the foot is lifted in an arc in between; equal keys stand still."""
    ts = [x[0] for x in pts]; F = [x[1] for x in pts]; f = lambda g: _ease_keys(t, ts, [np.atleast_1d(np.asarray(g(a), float)) for a in F], ease); pos = f(lambda a: a.pos); i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)); a, b = F[i], F[i + 1]; d = np.linalg.norm((b.pos - a.pos)[:2])
    k = np.clip((t - ts[i]) / (ts[i + 1] - ts[i]), 0, 1); L = lift[i] if np.ndim(lift) else lift; h = L * min(1, d / .15) * np.sin(np.pi * smooth(k)) if d > .005 else 0.; kn = None if all(a.knee is None for a in F) else f(lambda a: R._n(a.knee if a.knee is not None else rz(a.yaw) @ V(0, 1, 0)))
    return Foot(pos + V(0, 0, h), *(float(f(lambda a, n=n: getattr(a, n))[0]) for n in ("yaw", "pitch", "roll", "toe")), knee=kn)


def solve(p, info=None):
    """Pose -> {bone: 4x4 armature-space matrix}."""
    M = {"root": REST["root"].copy()}; S = spaces(p); Rp, Rc, Rh = S["hips"][:3, :3], S["chest"][:3, :3], S["head"][:3, :3]; pel, s3 = S["hips"][:3, 3], S["chest"][:3, 3]
    put = lambda n, rot, pos: M.__setitem__(n, T(rot, pos)); child = lambda b, par, dR, pos: pos + dR @ (HEAD[b] - HEAD[par])
    for n, k in (("pelvis", "hips"), ("spine_01", "_s1"), ("spine_02", "_s2"), ("spine_03", "chest"), ("neck", "neck"), ("head", "head")): put(n, S[k][:3, :3] @ REST[n][:3, :3], S[k][:3, 3])
    arms = {s: resolve(p, s, getattr(p, s)) for s in "rl"}
    if p.gun is not None and p.r is None: M["weapon"] = S["gun"]
    for s in "rl":
        a = arms[s]; sx = 1 if s == "r" else -1; cl0 = child(f"clavicle_{s}", "spine_03", Rc, s3); up, fw = a.clav
        for it in range(2):                                         # shoulder girdle follows the arm: raised arms lift it, reaching pulls it forward
            Rcl = Rc @ rz(fw * sx) @ ry(-up * sx); sh = cl0 + Rcl @ (HEAD[f"upperarm_{s}"] - HEAD[f"clavicle_{s}"]); el, wr, ratio = _ik(sh, a.pos, L_UA, L_FA, _turned(sh, a.pos, a.elbow, -sx * p.turn[s]))
            if it == 0:
                q = Rc.T @ R._n(el - sh); reach = Rc.T @ R._n(a.pos - sh); elev = np.degrees(np.arccos(np.clip(-q[2], -1, 1))); up = a.clav[0] + np.clip(.24 * (elev - 45), -5, 26); fw = a.clav[1] + np.clip(16 * q[1] + 6 * max(0, -reach[0] * sx) + 10 * max(0, ratio - .85) / .15 * max(0, reach[1]), -12, 24)
        ua, fa = R._n(el - sh), R._n(wr - el); hinge = np.cross(ua, fa); hinge = R._n(hinge) if np.linalg.norm(hinge) > 1e-5 else Rc @ REST[f"upperarm_{s}"][:3, 0]
        put(f"clavicle_{s}", Rcl @ REST[f"clavicle_{s}"][:3, :3], cl0); put(f"upperarm_{s}", _swing_twist(REST[f"upperarm_{s}"][:3, :3], ua, hinge, Rcl, .80), sh)
        # forearm: half of the hand's roll happens along the forearm, as in a real arm; beyond 90 degrees less and less, so that nothing jumps where the angle wraps at 180
        FA = frame(fa, np.cross(hinge, fa)); H0 = a.rot @ REST[f"hand_{s}"][:3, :3].T @ REST[f"forearm_{s}"][:3, :3]; H1 = aimed(H0[:, 1], fa) @ H0; tw = np.arctan2(np.dot(np.cross(FA[:, 0], H1[:, 0]), fa), np.dot(FA[:, 0], H1[:, 0])) / D
        put(f"forearm_{s}", raxis(fa, .55 * tw * min(1., (180 - abs(tw)) / 90)) @ FA, el); put(f"hand_{s}", a.rot, wr); Hd = a.rot @ REST[f"hand_{s}"][:3, :3].T
        put(f"fingers_{s}", raxis(a.rot[:, 2], a.curl * sx) @ Hd @ REST[f"fingers_{s}"][:3, :3], wr + Hd @ (HEAD[f"fingers_{s}"] - HEAD[f"hand_{s}"])); put(f"thumb_{s}", raxis(a.rot[:, 1], -a.thumb * sx) @ Hd @ REST[f"thumb_{s}"][:3, :3], wr + Hd @ (HEAD[f"thumb_{s}"] - HEAD[f"hand_{s}"]))
        if info is not None: info.setdefault("arm_" + s, []).append(ratio); info.setdefault("twist_" + s, []).append(tw); info.setdefault("wrist_" + s, []).append(np.degrees(np.arccos(np.clip(np.dot(fa, a.rot[:, 1]), -1, 1))))
    if "weapon" not in M: M["weapon"] = S["gun"] if "gun" in S else M["hand_r"] @ W_LOCAL
    M["prop_l"] = S["prop"] if "prop" in S else M["hand_l"] @ P_LOCAL
    # legs
    for s in "rl":
        f = p.feet[s]; sx = 1 if s == "r" else -1; hp = pel + Rp @ (HEAD[f"thigh_{s}"] - HEAD["pelvis"]); Rf = rz(f.yaw) @ rx(f.pitch) @ ry(f.roll)
        if f.knee is None: pole = R._n(rz(f.yaw) @ V(0, 1, 0) + .8 * (Rp @ V(.10 * sx, 1, 0)))
        else: pole = np.asarray(f.knee, float)
        kn, an, ratio = _ik(hp, f.pos, L_TH, L_CA, pole, .992); th, ca = R._n(kn - hp), R._n(an - kn); hinge = -np.cross(th, ca); hinge = R._n(hinge) if np.linalg.norm(hinge) > 1e-5 else Rp @ V(1, 0, 0)
        put(f"thigh_{s}", _swing_twist(REST[f"thigh_{s}"][:3, :3], th, hinge, Rp, .85), hp); C = frame(ca, np.cross(hinge, ca)); fx = Rf[:, 0]; tw = np.arctan2(np.dot(np.cross(C[:, 0], fx), ca), np.dot(C[:, 0], fx)) / D; tw = (tw + 180) % 360 - 180; put(f"calf_{s}", raxis(ca, np.clip(.45 * tw, -35, 35)) @ C, kn)
        # foot rest frames already contain the toe-out, so remove it before applying the wanted yaw
        fr = Rf @ rz(-(FOOT_YAW0 if s == "r" else -FOOT_YAW0)); put(f"foot_{s}", fr @ REST[f"foot_{s}"][:3, :3], an); toe = an + fr @ (HEAD[f"toe_{s}"] - HEAD[f"foot_{s}"]); Rt = Rf @ rx(f.toe) @ rz(-(FOOT_YAW0 if s == "r" else -FOOT_YAW0)); put(f"toe_{s}", Rt @ REST[f"toe_{s}"][:3, :3], toe)
        if info is not None: info.setdefault("leg_" + s, []).append(ratio); info.setdefault("knee_" + s, []).append(np.degrees(np.arccos(np.clip(np.dot(th, ca), -1, 1))))
    return M


def gun_in(space, pos, yaw=0., pitch=0., roll=0.):
    """Gun transform relative to 'chest', 'hips', 'head' or 'world'. pos in meters from that joint (right, forward, up); yaw + left, pitch + muzzle up, roll + top tips to the right."""
    return (space, T(rz(yaw) @ rx(pitch) @ ry(roll), np.asarray(pos, float)))


def mix_T(A, B, t): return T(slerp(A[:3, :3], B[:3, :3], t), A[:3, 3] + (B[:3, 3] - A[:3, 3]) * t)


def mix_M(A, B, t): return {n: mix_T(A[n], B[n], t) for n in A}


def to_local(M):
    """Armature-space matrices -> matrices relative to the parent bone."""
    return {n: (inv(M[R.PARENT[n]]) @ M[n]) if R.PARENT[n] else M[n] for n in R.NAMES}


def from_local(L):
    M = {}
    for n in R.NAMES: M[n] = (M[R.PARENT[n]] @ L[n]) if R.PARENT[n] else L[n]
    return M


# ---------------------------------------------------------------- walking and running
class Gait:
    """Feet that never slide: during contact a foot point stays fixed on ground that moves backward at stride / duration.
    heading: travel direction in degrees (0 forward, 90 left, -90 right, 180 backward). duty: share of the cycle a foot is on the ground.
    pitch keys: (share of contact, foot pitch) with + = toes up. Positive pitch rolls over the heel, negative over the ball while the toes stay flat."""
    def __init__(s, stride, duty, reach, width=.10, heading=0., foot_yaw=(6., 6.), strike=((0, 20), (.16, 0), (.55, 0), (.80, -18), (1, -56)), toe_off=.80, swing=((.25, .20, .245), (.60, .66, .145), (.86, .95, .128)), swing_pitch=((.25, -40), (.55, -4), (.80, 14)), spread=(0., 0.), swing_out=.0, toe_roll=30., clear=.020, land=.9):
        s.stride, s.duty, s.reach, s.width, s.heading, s.foot_yaw, s.strike, s.toe_off, s.swing, s.swing_pitch, s.spread, s.swing_out, s.toe_roll, s.clear, s.land = stride, duty, reach, width, heading, foot_yaw, strike, toe_off, swing, swing_pitch, spread, swing_out, toe_roll, clear, land
        s.dir = rz(heading) @ V(0, 1, 0)

    def _pitch(s, q):
        """Foot pitch over the whole cycle: one smooth periodic curve through the contact and the swing keys."""
        if not hasattr(s, "_pk"): s._pk = [(k * s.duty, v) for k, v in s.strike] + [(s.duty + k * (1 - s.duty), v) for k, v in s.swing_pitch]; s._pk = [(x - 1, v) for x, v in s._pk[-3:]] + s._pk + [(x + 1, v) for x, v in s._pk[:3]]
        return keys(q, *s._pk)

    def _contact(s, q, side):
        """q = time since touchdown in cycles. Ankle position and angles while on the ground."""
        sx = 1 if side == "r" else -1; yaw = -s.foot_yaw[0] if side == "r" else s.foot_yaw[1]; k = q / s.duty
        a = s._pitch(q); lat = rz(yaw) @ V(0, 1, 0); base = V(sx * s.width, 0, 0) + V(s.spread[0] * sx, s.spread[1] * sx, 0) + s.dir * (s.reach - s.stride * q)      # where the flat ankle would be
        if a >= 0: heel = base - lat * HEEL_BACK; M = rz(yaw) @ rx(a); pos = heel - M @ V(0, -HEEL_BACK, -SOLE); return pos, yaw, a, 0.
        x = np.clip((k - s.toe_off) / (1 - s.toe_off), 0, 1) if s.toe_off < 1 else 0.; tp = -s.toe_roll * x * x                                 # the very end rolls over the toe cap
        ball = base + lat * BALL_FWD + V(0, 0, BALL_H)
        if tp < 0: tip = base + lat * TOE_FWD; ball = tip - rz(yaw) @ rx(tp) @ V(0, TOE_FWD - BALL_FWD, -BALL_H)
        M = rz(yaw) @ rx(a); pos = ball - M @ V(0, BALL_FWD, BALL_H - SOLE); return pos, yaw, a, tp - a

    def foot(s, u, side):
        q = (u - (0. if side == "r" else .5)) % 1.0
        if q <= s.duty: pos, yaw, a, toe = s._contact(q, side); return Foot(pos, yaw, a, 0, toe)
        sx = 1 if side == "r" else -1; k = (q - s.duty) / (1 - s.duty); e = 1e-3; w = 1 - s.duty
        p0, yaw, a0, t0 = s._contact(s.duty, side); p00 = s._contact(s.duty - e, side)[0]; p1, _, a1, t1 = s._contact(0., side); p11 = s._contact(e, side)[0]; v0, v1 = (p0 - p00) / e * w, (p11 - p1) / e * w
        # path along the travel direction and height through the given swing keys, with the speed matched at both ends
        ts = np.array([0.] + [x[0] for x in s.swing] + [1.]); y0, y1 = np.dot(p0, s.dir), np.dot(p1, s.dir); ys = np.array([y0] + [y0 + (y1 - y0) * x[1] for x in s.swing] + [y1]); zs = np.array([p0[2]] + [x[2] for x in s.swing] + [p1[2]])
        def sp(vals, m0, m1):
            n = len(ts); m = np.empty(n); d = np.diff(vals) / np.diff(ts); m[0], m[-1] = m0, m1
            for i in range(1, n - 1): h0, h1 = ts[i] - ts[i - 1], ts[i + 1] - ts[i]; m[i] = (d[i - 1] * h1 + d[i] * h0) / (h0 + h1)
            i = min(int(np.searchsorted(ts, k, side="right") - 1), n - 2); h = ts[i + 1] - ts[i]; return _herm(vals[i], m[i] * h, vals[i + 1], m[i + 1] * h, (k - ts[i]) / h)
        fwd = sp(ys, np.dot(v0, s.dir), np.dot(v1, s.dir) * s.land); z = sp(zs, max(v0[2], 0), min(v1[2], 0)); lat = (p0 - s.dir * y0) * (1 - smooth(k)) + (p1 - s.dir * y1) * smooth(k); pos = lat * (1, 1, 0) + s.dir * fwd + V(0, 0, z); pos = pos + V(sx * s.swing_out * np.sin(np.pi * k), 0, 0)
        a = s._pitch(q); toe = t0 * (1 - smooth(k / .30)); M = rx(a); low = min((M @ V(0, -HEEL_BACK, -SOLE))[2], (M @ V(0, BALL_FWD, -SOLE))[2], (M @ V(0, BALL_FWD, BALL_H - SOLE) + rx(a + toe) @ V(0, TOE_FWD - BALL_FWD, -BALL_H))[2])
        need = s.clear * smooth(k / .16) * smooth((1 - k) / .10) - low; pos[2] = max(pos[2], need)                                                # never scuff the floor
        return Foot(pos, yaw, a, 0, toe)

    def feet(s, u): return {"r": s.foot(u, "r"), "l": s.foot(u, "l")}


def lift_to_reach(pelvis_z_offset, hips_rot, pelvis_xy, feet, limit=.985):
    """Highest pelvis offset at which both feet can still be reached (keeps legs from over-stretching)."""
    Rp = as3(hips_rot); c0 = V(0, 0, HEAD["thigh_r"][2]); best = pelvis_z_offset
    for s in "rl":
        hp = c0 + V(pelvis_xy[0], pelvis_xy[1], 0) + Rp @ (HEAD[f"thigh_{s}"] - c0); d = feet[s].pos - hp; h2 = d[0] ** 2 + d[1] ** 2; L = (L_TH + L_CA) * limit
        if h2 < L * L: best = min(best, np.sqrt(L * L - h2) + feet[s].pos[2] - hp[2])
    return best


def _filt(z, r, sig, loop, fn):
    n = len(z); q = (lambda i: i % n) if loop else (lambda i: min(max(i, 0), n - 1)); e = np.array([fn([z[q(i + k)] for k in range(-r, r + 1)]) for i in range(n)]); K = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2); K /= K.sum(); return np.array([sum(K[k + r] * e[q(i + k)] for k in range(-r, r + 1)) for i in range(n)])


def settle(P, loop, limit=.985, r=2):
    """Lowers the hips smoothly wherever a leg would be over-stretched."""
    m = len(P) - 1 if loop else len(P); z = np.array([lift_to_reach(p.pelvis[2], p.hips, p.pelvis, p.feet, limit) for p in P[:m]])
    if max(P[i].pelvis[2] - z[i] for i in range(m)) < 1e-4: return
    z = np.minimum(_filt(z, r, r * .6, loop, min), z)
    for i in range(m): P[i].pelvis = V(P[i].pelvis[0], P[i].pelvis[1], z[i]); P[i]._sp = None


@functools.lru_cache(None)
def skin_points(n=2600):
    """Points on the body surface with their bone weights, for floor contact."""
    f = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "base_src", "body_weights.npz")); v = f["V"].astype(float); W = f["W"].astype(float) / 65535; W /= W.sum(1, keepdims=True); i = np.random.RandomState(1).permutation(len(v))[:n]; return v[i], W[i]


def lowest(M):
    v, W = skin_points(); K = np.array([M[n] @ np.linalg.inv(REST[n]) for n in R.NAMES]); return np.einsum("ni,ijk,nk->nj", W, K[:, 2:3, :], np.c_[v, np.ones(len(v))])[:, 0].min()


def on_floor(P, w, up_only=True, r=2, sink=.006):
    """Moves the hips up (or, where w > 0, also down) so that the body lies on the floor instead of in it or above it. w: weight per frame."""
    d = np.array([lowest(solve(p)) + sink for p in P]); lift = np.where(d < 0, -d, -np.clip(w, 0, 1) * d); lift = _filt(lift, r, r * .7, False, lambda x: x[len(x) // 2])
    for p, x in zip(P, lift): p.pelvis = V(p.pelvis[0], p.pelvis[1], p.pelvis[2] + x); p._sp = None
    return d

"""Attack dog - turns a handful of readable numbers per frame (spine arch, body pitch, paw positions, jaw...) into a full pose.

All angles in degrees, lengths in meters, Blender space (+Y forward, Z up). Positive pitch = nose up. Paw targets are the pad joint
(hand->fingers, foot->toe joint); `a` = lean of the pastern from vertical, positive when its upper end leans forward; `d` = toe curl, 0 = flat on the floor."""
import numpy as np
import dog_rig as R
from anim_lib import *

REST, RL, LEN, PAR = R.REST, R.REST_LOCAL, R.LEN, R.PARENT
SX = {"l": -1.0, "r": 1.0}
H0 = np.array([0, *R.J["thigh"][1:]]); S0 = np.array([0, *R.J["scapula"][1:]]); MID0 = (H0 + S0) / 2
_h = lambda bone, p: (np.linalg.inv(REST[bone]) @ np.array([*p, 1.0]))          # point in bone space
H_L, S_L = _h("pelvis", H0), _h("spine_03", S0)
LINE0 = np.arctan2(S0[2] - H0[2], S0[1] - H0[1]) / DEG
FORE0 = {s: R.joint("fingers", s) for s in "lr"}; HIND0 = {s: R.joint("toe", s) for s in "lr"}
A_FORE0 = np.arctan2(R.J["hand"][1] - R.J["fingers"][1], R.J["hand"][2] - R.J["fingers"][2]) / DEG
A_HIND0 = np.arctan2(R.J["foot"][1] - R.J["toe"][1], R.J["foot"][2] - R.J["toe"][2]) / DEG
TOE0F = np.arctan2(R.J["fingers_end"][2] - R.J["fingers"][2], R.J["fingers_end"][1] - R.J["fingers"][1]) / DEG
TOE0H = np.arctan2(R.J["toe_end"][2] - R.J["toe"][2], R.J["toe_end"][1] - R.J["toe"][1]) / DEG
SPINE_SHARE = {"spine_01": .36, "spine_02": .38, "spine_03": .26}
SCAP_PIVOT = .22                                              # the shoulder blade turns about a point this far down its length


def T(R3=None, t=(0, 0, 0)):
    m = np.eye(4)
    if R3 is not None: m[:3, :3] = R3
    m[:3, 3] = t; return m


def leg(paw, a=None, d=0.0, yaw=0.0): return dict(paw=np.asarray(paw, float), a=a, d=d, yaw=yaw)


def solve(p, info=None):
    g = lambda k, dflt=0.0: p.get(k, dflt); W = {"root": np.eye(4)}
    fk = lambda n, R3=None, t=(0, 0, 0): W.__setitem__(n, W[PAR[n]] @ RL[n] @ T(R3, t))
    # ---- trunk: spine shape first, then place the hip-withers line
    arch, bend, twist = g("arch"), g("bend"), g("twist"); fk("pelvis")
    for n, w in SPINE_SHARE.items(): fk(n, rot(-arch * w, twist * w, bend * w))
    h, s = (W["pelvis"] @ H_L)[:3], (W["spine_03"] @ S_L)[:3]; now = np.arctan2(s[2] - h[2], s[1] - h[1]) / DEG - LINE0
    ctr = MID0 + np.array([g("x"), g("y"), g("z")]); G = T(None, ctr) @ T(rz(g("yaw")) @ rx(g("pitch") - now) @ ry(g("roll"))) @ T(None, -(h + s) / 2)
    for n in ("pelvis", *SPINE_SHARE): W[n] = G @ W[n]
    chest, pelvis = W["spine_03"], W["pelvis"]; cR = chest[:3, :3] @ REST["spine_03"][:3, :3].T; pR = pelvis[:3, :3] @ REST["pelvis"][:3, :3].T
    # ---- neck and head: world pitch relative to rest, so the gaze can stay level while the body works
    byaw = g("yaw") + bend * .8; hy = g("hyaw"); broll = np.arctan2(-cR[2, 0], cR[2, 2]) / DEG
    def world(n, pit, yw, rl):
        m = W[PAR[n]] @ RL[n]; m = m.copy(); m[:3, :3] = rz(byaw + yw) @ rx(pit) @ ry(rl) @ REST[n][:3, :3]; W[n] = m
    world("neck", g("n1"), hy * .30, broll * .7 + g("hroll") * .2); world("neck_02", g("n2", g("n1")), hy * .65, broll * .3 + g("hroll") * .55); world("head", g("head"), hy, g("hroll"))
    if g("nstretch"): W["head"][:3, 3] += W["neck_02"][:3, 1] * g("nstretch")
    fk("jaw", rx(R.JAW_REST - g("jaw"))); tg = g("tongue"); fk("tongue_01", rx(g("tongue_a")), (0, .012 * tg, .002 * tg)); fk("tongue_02", rx(g("tongue_b") - 15 * tg), (0, .012 * tg, 0))   # it rests on the front teeth and the lip (tonguecheck.py)
    el, er = p.get("ear", (0, 0)); eo = g("ear_out")
    for s, e in (("l", el), ("r", er)):                                            # raised ears open to the front, pinned ears turn sideways
        u = np.clip((45 - e) / 32, 0, 1); fk(f"ear_{s}", rot(e, 0, 0) @ rot(0, (eo + 15 * u * u * (3 - 2 * u)) * SX[s], 0)); lp = g("lip"); fk(f"lip_{s}", rot(5 * lp, 0, 0), (SX[s] * .003 * lp, -.004 * lp, .010 * lp))
    br = g("breath"); fk("rib_l", None, (0, .008 * br, 0)); fk("rib_r", None, (0, .008 * br, 0)); fk("belly", None, (0, -.006 * br + g("belly"), 0))
    # ---- fore legs
    for s in "lr":
        q = p["f" + s]; a = A_FORE0 if q["a"] is None else q["a"]; P = q["paw"]; n = lambda b: f"{b}_{s}"
        fwd = rz(q["yaw"]) @ np.array([0, 1.0, 0]); car = P + LEN[n("hand")] * (fwd * np.sin(a * DEG) + np.array([0, 0, np.cos(a * DEG)]))
        base = chest @ RL[n("scapula")]; y = base[:3, 1]; piv = base[:3, 3] + y * LEN[n("scapula")] * SCAP_PIVOT
        # the blade follows the paw: it takes about 45 % of the limb's swing and rides up when the leg carries weight
        v = cR.T @ (car - piv); v0 = R.joint("hand", s) - (REST[n("scapula")][:3, 3] + REST[n("scapula")][:3, 1] * LEN[n("scapula")] * SCAP_PIVOT)
        sw = np.arctan2(v[1], -v[2]) / DEG - np.arctan2(v0[1], -v0[2]) / DEG; sw = (sw + 180) % 360 - 180
        ang = np.clip(sw * .46, -30, 30) + q.get("scap", 0); up = q.get("load", 0) * .016
        S = T(None, piv) @ T(cR @ rx(ang) @ cR.T) @ T(None, -piv) @ base; S[:3, 3] += cR @ np.array([0, sw * .00022, up]); W[n("scapula")] = S
        sh = S[:3, 3] + S[:3, 1] * LEN[n("scapula")]; elb, car2 = two_bone(sh, car, LEN[n("upperarm")], LEN[n("forearm")], cR @ np.array([SX[s] * .10, -1, -.15]))
        P2 = P + (car2 - car); X = cR @ np.array([1.0, 0, 0]); X = unit(X * .6 + rz(q["yaw"]) @ np.array([1.0, 0, 0]) * .4)
        W[n("upperarm")] = frame(sh, elb, cR[:, 0]); W[n("forearm")] = frame(elb, car2, X); W[n("hand")] = frame(car2, P2, X); td = TOE0F - q["d"]
        W[n("fingers")] = frame(P2, P2 + fwd * np.cos(td * DEG) + np.array([0, 0, np.sin(td * DEG)]), X)
        if info is not None: info.setdefault("miss", {})["f" + s] = float(np.linalg.norm(car2 - car))
    # ---- hind legs
    for s in "lr":
        q = p["h" + s]; P = q["paw"]; n = lambda b: f"{b}_{s}"; hip = (pelvis @ RL[n("thigh")])[:3, 3]; fwd = rz(q["yaw"]) @ np.array([0, 1.0, 0]); pole = pR @ np.array([SX[s] * .12, 1, .1])
        def limb(a):
            hk = P + LEN[n("foot")] * (fwd * np.sin(a * DEG) + np.array([0, 0, np.cos(a * DEG)])); return hk, *two_bone(hip, hk, LEN[n("thigh")], LEN[n("calf")], pole)
        a = q["a"]
        if a is None:                                          # thigh and pastern stay about parallel, as in a real hind leg
            a = A_HIND0
            for _ in range(24): _, st, _ = limb(a); a = a * .6 + .4 * np.clip(_panto(np.arctan2(st[1] - hip[1], hip[2] - st[2]) / DEG), -60, 80)
            a += q.get("da", 0)
        hk, st, hk2 = limb(a); P2 = P + (hk2 - hk); X = unit(pR[:, 0] * .6 + rz(q["yaw"]) @ np.array([1.0, 0, 0]) * .4)
        W[n("thigh")] = frame(hip, st, pR[:, 0]); W[n("calf")] = frame(st, hk2, X); W[n("foot")] = frame(hk2, P2, X); td = TOE0H - q["d"]
        W[n("toe")] = frame(P2, P2 + fwd * np.cos(td * DEG) + np.array([0, 0, np.sin(td * DEG)]), X)
        if info is not None: info.setdefault("miss", {})["h" + s] = float(np.linalg.norm(hk2 - hk))
    # ---- tail: positive lifts it up behind the dog, negative tucks it under the belly
    tp, ty = p.get("tail", (0,) * 5), p.get("tail_y", (0,) * 5)
    for i in range(5): fk(f"tail_0{i+1}", rot(-tp[i], 0, ty[i]))
    if p.get("limp"): W = relax(W, p["limp"])
    if p.get("floor"): W = lie_on_floor(W, p["floor"])
    return W


# limbs that may touch the floor when the animal lies: bones from the body outward, with the half thickness of the flesh at the far end of each
CHAINS = [[(f"upperarm_{s}", .036), (f"forearm_{s}", .022), (f"hand_{s}", .020), (f"fingers_{s}", .016)] for s in "lr"] + [[(f"thigh_{s}", .046), (f"calf_{s}", .021), (f"foot_{s}", .019), (f"toe_{s}", .016)] for s in "lr"] + [[("tail_01", .040), ("tail_02", .048), ("tail_03", .050), ("tail_04", .046), ("tail_05", .022)]]


def lie_on_floor(W, weight):
    """Bones that would sink into the floor are swung up about their joint until their far end lies on it; everything further out follows."""
    W = {n: m.copy() for n, m in W.items()}
    for ch in CHAINS:
        for i, (b, r) in enumerate(ch):
            H = W[b][:3, 3]; d = W[b][:3, 1] * LEN[b]; low = r - H[2]
            if d[2] >= low: continue
            L = np.linalg.norm(d); z = float(np.clip(low, -L * .999, L * .985)); flat = d[:2] / max(np.linalg.norm(d[:2]), 1e-6); to = np.array([*(flat * np.sqrt(L * L - z * z)), z]); u, v = unit(d), unit(to); ax = np.cross(u, v); sn = np.linalg.norm(ax)
            if sn < 1e-9: continue
            ax /= sn; an = np.arctan2(sn, u @ v) * weight; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); M = np.eye(3) + np.sin(an) * K + (1 - np.cos(an)) * K @ K; G = T(None, H) @ T(M) @ T(None, -H)
            for n, _ in ch[i:]: W[n] = G @ W[n]
    return W


def relax(W, limp):
    """Muscles let go: limp = {bone: (weight, (x, y, z) angles relative to rest)}. Those joints blend from the solved pose to hanging angles, children follow."""
    out = {}
    for n in R.NAMES:
        if PAR[n] is None: out[n] = W[n]; continue
        L = np.linalg.inv(RL[n]) @ np.linalg.inv(W[PAR[n]]) @ W[n]
        if n in limp:
            w, ang = limp[n]; q0, q1 = quat(L[:3, :3]), quat(rot(*ang)); q1 = -q1 if q0 @ q1 < 0 else q1; L = T(qmat(q0 * (1 - w) + q1 * w), L[:3, 3] * (1 - w))
        out[n] = out[PAR[n]] @ RL[n] @ L
    return out


_femur0 = np.arctan2(R.J["calf"][1] - R.J["thigh"][1], R.J["thigh"][2] - R.J["calf"][2]) / DEG   # forward lean of the thigh at rest
def _panto(fem): return A_HIND0 - (fem - _femur0) * .9         # thigh forward -> hock drops back behind the paw


PARTS = [("pelvis", .075, .075, .62, .10), ("spine_01", .085, .085, .62, .11), ("spine_02", .09, .10, .62, .11), ("spine_03", .115, .10, .62, .17), ("neck", .075, .062, .62, .124), ("neck_02", .062, .058, .62, .118),
         ("head", .062, .03, .7, .205), ("jaw", .022, .014, .85, .145), ("tail_01", .028, .028, .6, .082), ("tail_02", .03, .034, .6, .082), ("tail_03", .034, .034, .6, .084), ("tail_04", .034, .028, .6, .083), ("tail_05", .028, .008, .6, .081)]
for _s, _g in (("l", .30), ("r", .82)):
    PARTS += [(f"scapula_{_s}", .045, .045, _g, .203), (f"upperarm_{_s}", .048, .036, _g, .163), (f"forearm_{_s}", .033, .018, _g, .199), (f"hand_{_s}", .018, .018, _g, .087), (f"fingers_{_s}", .02, .012, _g, .062),
              (f"thigh_{_s}", .075, .05, _g, .198), (f"calf_{_s}", .045, .02, _g, .203), (f"foot_{_s}", .02, .017, _g, .117), (f"toe_{_s}", .019, .012, _g, .062), (f"ear_{_s}", .024, .004, _g, .105)]
DOTS = [(f"{b}_{s}", (0, 0, 0)) for b in ("fingers", "toe") for s in "lr"]

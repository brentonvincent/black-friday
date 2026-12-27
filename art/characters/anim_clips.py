"""Black Friday - every motion clip of the `human` skeleton, written as code. Plain numpy (see anim_core.py for the conventions).

Look at clips:    ~/gen3d/.venv/bin/python -B art/characters/anim_view.py out.png walk_f,run_f
Check numbers:    ... art/characters/anim_check.py
Write the game file data/anim/human.bfa:   ... art/characters/anim_build.py
Times of events inside a clip (magazine out, throw release ...) are in EVENTS and are exported to data/anim/human_events.json.
"""
import copy, functools, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_rig as R
import anim_core as A, anim_clear
from anim_core import V, Pose, Arm, Foot, Gait, flat_foot, keys, cyc, wave, noise, bump, ramp, smooth, smoother, spring, body, frame, T, gun_in, rx, ry, rz, D, hand_keys, T_keys, foot_keys, palm_at, swing_arm

FPS = 30
CLIPS, EVENTS = {}, {}


def clip(name, dur, loop=False, stride=0., add=False, events=None, **info):
    def deco(fn): CLIPS[name] = dict(fn=fn, dur=dur, loop=loop, stride=stride, add=add, **info); EVENTS.update({name: events} if events else {}); return fn
    return deco


def count(name): return int(round(CLIPS[name]["dur"] * FPS)) + 1


def make(name, shift=None):
    """The poses of a clip as its function gives them. shift: one row per frame, the gun moved in chest space (gun_keys adds it before the hands are placed)."""
    c = CLIPS[name]; n = count(name); src = poses(c["over"])[0] if c.get("over") else None; P = []; NOW["keyed"] = False
    for i in range(n):
        NOW["shift"] = None if shift is None else shift[i]; q = (i / FPS, i / (n - 1))
        if src is None: P.append(c["fn"](*q))
        else: a = clone(src); a.src = src; P.append(c["fn"](*q, a))
    NOW["shift"] = None; keyed = NOW["keyed"]
    if shift is not None and not keyed: P = [anim_clear.moved(p, s) for p, s in zip(P, shift)]
    if src is not None and src.bend:                                             # the neck straightens as soon as the gun leaves the shoulder
        at = lambda p: (A.inv(A.spaces(p)["chest"]) @ A.spaces(p)["gun"])[:3, 3]; g0 = at(src)
        for p in P: q = min(max((np.linalg.norm(at(p) - g0) - .05) / .13, 0), 1) if "gun" in A.spaces(p) else 1.; p.bend = src.bend * (1 - q * q * (3 - 2 * q))
        for seq in (P, P[::-1]):
            for p, r in zip(seq, seq[1:]): r.bend = max(r.bend, p.bend - 5)      # at most 5 degrees per frame, however fast the gun moves
        for p in P: p._sp = None
    if c["loop"]: P[-1] = P[0]
    if c.get("post"): c["post"](P)
    if c.get("settle"): A.settle(P, c["loop"], c["settle"])
    if P[0].gun is not None and P[0].l is None and P[0].guard is None:           # one hand placement for the whole clip, chosen on its middle frame
        if "hold" not in c: c["hold"] = A.auto_guard(P[n // 2])
        g, e, c["guard"] = c["hold"]
        for p in P: p.guard, p.elbow_l = g, e
    return P


NOW = {"shift": None, "keyed": False}


@functools.lru_cache(None)
def poses(name):
    """The finished Pose of every frame. In the clips of this file gun and elbows are kept out of the body (anim_clear.py); clips of other files ask for it with @clip(..., clear=True)."""
    c = CLIPS[name]; P = make(name)
    if c["add"] or not c.get("clear", c["fn"].__module__ == __name__): return P
    return anim_clear.clear(name, P, c["loop"], c.get("gun") == "rifle" and not c.get("exact"), c.get("front", True), lambda shift: make(name, shift))


@functools.lru_cache(None)
def frames(name):
    """All frames of a clip as bone -> matrix dictionaries. Additive clips come out applied to their base pose."""
    c = CLIPS[name]; c["info"] = {}; out = [A.solve(p, c["info"]) for p in poses(name)]
    if c["loop"]: out[-1] = out[0]
    return out


def clone(p): q = copy.copy(p); q.feet = dict(p.feet); q._sp = None; return q


@functools.lru_cache(None)
def deltas(name):
    """Additive clip as local differences: bone -> 4x4 (rotation and translation offset in the bone's own space)."""
    base = A.to_local(A.solve(poses(CLIPS[name]["over"])[0])); out = []
    for M in frames(name):
        L = A.to_local(M); out.append({n: T(base[n][:3, :3].T @ L[n][:3, :3], L[n][:3, 3] - base[n][:3, 3]) for n in R.NAMES})
    return out


def over(base, delta_local, R_=R):
    """Base pose matrices plus an additive clip frame."""
    L = A.to_local(base); return A.from_local({n: T(L[n][:3, :3] @ delta_local[n][:3, :3], L[n][:3, 3] + delta_local[n][:3, 3]) for n in R.NAMES})


# ---------------------------------------------------------------- guns held against the body
EYE_R = V(.032, .087, .070)                                              # right eye from the head joint
POCKET = V(.128, .088, .128)                                             # where the butt sits, from the chest joint


def shoulder_gun(p, yaw=0., pitch=0., roll=0., pocket=(0, 0, 0), aim=True, up=.06):
    """Butt in the shoulder pocket, barrel in a world direction. With aim, the gun slides sideways and up (at most by `up`) so that the sight line runs through the right eye."""
    t = A.spaces(p); Rg = rz(yaw) @ rx(pitch) @ ry(roll); butt = (t["chest"] @ np.append(POCKET + V(*pocket), 1))[:3]; o = butt - Rg @ V(*R.RIFLE["butt"])
    if aim: eye = (t["head"] @ np.append(EYE_R, 1))[:3]; off = Rg.T @ (eye - o) - V(*R.RIFLE["eye"]); o = o + Rg @ V(np.clip(off[0], -.035, .035), 0, np.clip(off[2], -.06, up))
    return T(Rg, o)


def eye_gun(p, dist, drop=.082, yaw=0., pitch=0., roll=0., side=0.):
    """Pistol in front of the right eye."""
    eye = (A.spaces(p)["head"] @ np.append(EYE_R, 1))[:3]; Rg = rz(yaw) @ rx(pitch) @ ry(roll); return T(Rg, eye + Rg @ V(side, dist, -drop))


def hold(p, gun, roll, cross, along, out_l, out_r):
    """Rifle in both hands: how the left hand lies around the handguard (A.guard_hand, `along` = meters toward the muzzle) and how far the elbows stand out (degrees)."""
    p.gun = gun; p.guard = A.guard_hand(roll, cross, pos=V(*R.RIFLE["grip_l"]) + V(0, along, .030)); p.elbow_l = A.elbow_out(out_l); p.elbow_r = V(np.sin(out_r * D), -.25, -np.cos(out_r * D)); p._sp = None; return p


# The numbers of these three were found by a search that keeps gun and arms clear of the chest and of a vest and the joints within their limits.
def carry_low(p, sway=(0, 0, 0), turn=(0, 0, 0)):
    """Relaxed ready: rifle low across the body, muzzle down to the left, both arms loose."""
    return hold(p, gun_in("chest", V(.062, .312, -.148) + V(*sway), 32.5 + turn[0], -24 + turn[1], -9 + turn[2]), 74, 30, .015, 35, 47)


def carry_run(p, sway=(0, 0, 0), turn=(0, 0, 0)):
    """Rifle level across the chest, elbows out."""
    return hold(p, gun_in("chest", V(.131, .225, -.012) + V(*sway), 72 + turn[0], 4 + turn[1], -32 + turn[2]), 0, 105, -.050, 54, 46)


def slung(p, sway=(0, 0, 0), turn=(0, 0, 0)):
    """Rifle hanging on its sling across the belly, both hands free."""
    p.gun_free = A.spaces(p)["chest"] @ T(rz(62 + turn[0]) @ rx(-38 + turn[1]) @ ry(-18 + turn[2]), V(.085, .205, -.215) + V(*sway)); p._sp = None; return p



def on_back(p, sway=(0, 0, 0)):
    """Rifle on the sling across the back: muzzle down to the left hip, stock at the right shoulder blade, its right side on the shirt."""
    f = R._n(V(-.44, .11, -.90)); x = R._n(V(0, 1, 0) - f * f[1]); p.gun_free = A.spaces(p)["chest"] @ T(np.stack([x, f, np.cross(x, f)], 1), V(.090, -.140, -.050) + V(*sway)); p._sp = None; return p


def stance_r(): return {"r": flat_foot(.155, -.115, -24), "l": flat_foot(-.120, .120, 4)}
def stance_aim(): return {"r": flat_foot(.150, -.185, -38), "l": flat_foot(-.115, .165, 2)}


# ================================================================ standing
@clip("idle_rifle", 4.0, True, gun="rifle")
def idle_rifle(t, u):
    br = wave(u, 1, .0, 1); sh = noise(u, 3, 1, (1, 2)); p = Pose(); p.feet = stance_r()
    p.pelvis = V(.012 + .012 * noise(u, 1, 1, (1,)), -.005 + .005 * noise(u, 2, 1, (1, 2)), -.030 - .003 * br); p.hips = (-14 + 1.5 * sh, 3, -1.2 * noise(u, 1, 1, (1,)))
    p.chest = (-9 + 1.5 * sh, 5.5 - 1.3 * br, .6 * noise(u, 5, 1, (1, 2))); p.head = (3 + cyc(u, (0, 0), (.22, 1), (.34, 13), (.52, 12), (.64, -6), (.82, -5)), 3 + 1.2 * noise(u, 6, 1, (1, 2)), 0)
    p.clav_r = p.clav_l = (1.6 * br, 0); return carry_low(p, (0, .004 * br, .005 * br), (1.5 * noise(u, 7), 2.0 * noise(u, 8, 1, (1, 2)), 0))


@clip("aim_rifle", 3.0, True, gun="rifle", exact=True)
def aim_rifle(t, u):
    br = wave(u, 1) - 1; p = Pose(); p.feet = stance_aim(); p.pelvis = V(-.004, .012 + .002 * noise(u, 2), -.062 - .002 * br); p.hips = (-30, 5, 0)
    p.chest = (-24 + .4 * noise(u, 4), 11.5 - .7 * br, 3.); p.head = (-3, 14.5 - .3 * br, 16); p.bend = 25.; p.clav_r = (9 + .8 * br, 8); p.clav_l = (1 + .8 * br, 4); p.gun = shoulder_gun(p, .25 * noise(u, 9), .35 * br + .25 * noise(u, 10), 0, pocket=(-.030, 0, .018), up=.046); p.elbow_r = V(.62, -.30, -1); return p


@clip("idle_pistol", 4.0, True, gun="pistol")
def idle_pistol(t, u):
    br = wave(u, 1); sh = noise(u, 13, 1, (1, 2)); p = Pose(); p.feet = {"r": flat_foot(.150, -.085, -20), "l": flat_foot(-.130, .075, 12)}
    p.pelvis = V(-.010 + .012 * noise(u, 11, 1, (1,)), .004 * noise(u, 12), -.026 - .003 * br); p.hips = (-8 + 1.5 * sh, 3, 1.2 * noise(u, 11, 1, (1,))); p.chest = (-3 + 1.5 * sh, 6 - 1.3 * br, 0); p.head = (cyc(u, (0, 0), (.18, 0), (.32, -16), (.50, -14), (.66, 12), (.84, 9)), 4 + noise(u, 16, 1, (1, 2)), 0)
    p.clav_r = p.clav_l = (1.6 * br, 2); p.gun = gun_in("chest", V(.030, .345, -.215 + .005 * br), 6 + noise(u, 17), -42 + 1.5 * noise(u, 18, 1, (1, 2)), 0); p.l = "pistol"; p.elbow_r = V(.75, -.35, -1); p.elbow_l = V(-.75, -.25, -1); return p


@clip("aim_pistol", 3.0, True, gun="pistol")
def aim_pistol(t, u):
    br = wave(u, 1) - 1; p = Pose(); p.feet = {"r": flat_foot(.165, -.120, -24), "l": flat_foot(-.135, .110, 8)}; p.pelvis = V(0, .020 + .002 * noise(u, 2), -.060 - .002 * br); p.hips = (-12, 5, 0)
    p.chest = (-5 + .3 * noise(u, 4), 11 - .6 * br, 0); p.head = (1, 5 - .3 * br, 4); p.clav_r = p.clav_l = (5 + .8 * br, 9); p.gun = eye_gun(p, .505, yaw=.3 * noise(u, 9), pitch=.4 * br + .3 * noise(u, 10)); p.l = "pistol"; p.elbow_r = V(.95, -.1, -1); p.elbow_l = V(-.95, 0, -1); return p


# ================================================================ walking and running
def gait_pose(u, g, z0, bob, sway, yaw=(0., 4.5), lean=(4., 1.), lst=3.2, chest=(0., 4.), clean=(8., 1.3), head=(0., 5.), fwd=.012, k=None, low=None):
    """Trunk motion that belongs to a gait: hips drop at double support, swing over the standing foot, turn with the forward leg; the chest turns against them."""
    run = g.duty < .5; mid = g.duty / 2; low = (mid if run else (g.duty - .5) / 2) if low is None else low; k = mid if k is None else k; p = Pose(); p.feet = g.feet(u); sg = np.sign(np.cos(g.heading * D)) or 1
    p.pelvis = V(wave(u, sway, k), fwd + wave(u, .007, low + .36, 2), z0 - wave(u, bob, low, 2)); p.hips = (yaw[0] + sg * wave(u, yaw[1], 0), lean[0] + wave(u, lean[1], low, 2), wave(u, -lst, k - .06))
    p.chest = (chest[0] - sg * wave(u, chest[1], .04), clean[0] + wave(u, clean[1], low + .07, 2), wave(u, lst * .5, k)); p.head = (head[0] + wave(u, .8, .1), head[1] + wave(u, clean[1] * .7, low + .13, 2), wave(u, -.4, k)); return p


WALK = Gait(1.46, .61, .262, .088, foot_yaw=(8, 8), strike=((0, 19), (.14, 0), (.47, 0), (.64, -9), (.82, -33), (1, -62)), swing=((.26, .24, .252), (.60, .68, .148), (.86, .97, .130)), swing_pitch=((.07, -70), (.30, -42), (.58, -4), (.82, 16)))


@clip("walk_f", 32 / 30, True, 1.46, gun="rifle", settle=.988)
def walk_f(t, u):
    p = gait_pose(u, WALK, -.034, .018, .021, yaw=(-4, 5.), chest=(-3, 4.2)); return carry_low(p, (wave(u, .005, .30), .003 * np.cos(4 * np.pi * u), wave(u, .007, .16, 2)), (wave(u, 2.0, .08), wave(u, 1.8, .20, 2), wave(u, 1.5, .3)))


WALKB = Gait(1.06, .64, .215, .100, heading=180, foot_yaw=(12, 8), strike=((0, -30), (.10, -20), (.28, 0), (.72, 0), (.90, 9), (1, 15)), swing=((.25, .22, .135), (.58, .66, .150), (.85, .96, .150)), swing_pitch=((.18, 14), (.50, -6), (.82, -30)), toe_off=1., clear=.030)


@clip("walk_b", 30 / 30, True, 1.06, gun="rifle", heading=180, settle=.985)
def walk_b(t, u):
    p = gait_pose(u, WALKB, -.052, .013, .022, yaw=(-14, 4.5), lean=(6, .8), chest=(-8, 3.5), clean=(9, 1.), head=(0, 6), fwd=.030); p.gun = shoulder_gun(p, 14 + wave(u, 1.5, .1), -24 + wave(u, 1.2, .2, 2), 0, aim=False); p.elbow_r = V(.62, -.30, -1); return p


def strafe(side):
    """Sidestep with the hips half turned into the direction of travel while the chest keeps facing the enemy."""
    s = 1 if side == "r" else -1; lead, trail = (62, -34) if side == "r" else (-34, 62)
    g = Gait(1.22, .60, .215, .0, heading=-90 * s, foot_yaw=(lead, trail), strike=((0, 14), (.14, 0), (.50, 0), (.66, -8), (.84, -28), (1, -54)), swing=((.26, .24, .225), (.60, .68, .145), (.86, .97, .126)), swing_pitch=((.07, -58), (.30, -36), (.58, -3), (.82, 12)), spread=(0., -.140 * s))
    def fn(t, u):
        p = gait_pose(u, g, -.055, .014, 0., yaw=(-50 * s - 4, 5.), lean=(5, .8), lst=2.6, chest=(-10 - 5 * s, 3.2), clean=(9, 1.1), head=(0, 6), fwd=0.); m = p.pelvis; p.pelvis = V(.004 * s + wave(u, .008, .42, 2), wave(u, -.016 * s, .30), m[2]); p.gun = shoulder_gun(p, 10 + wave(u, 1.5, .1), -20 + wave(u, 1.2, .2, 2), 0, aim=False); p.elbow_r = V(.62, -.30, -1); return p
    return fn


clip("strafe_l", 27 / 30, True, 1.22, gun="rifle", heading=90, settle=.985)(strafe("l"))
clip("strafe_r", 27 / 30, True, 1.22, gun="rifle", heading=-90, settle=.985)(strafe("r"))

RUN = Gait(2.80, .325, .285, .068, foot_yaw=(5, 5), strike=((0, 9), (.14, 0), (.40, 0), (.58, -10), (.80, -36), (1, -62)), toe_off=.80, swing=((.16, .09, .345), (.36, .34, .455), (.62, .75, .300), (.86, 1.02, .175)), swing_pitch=((.10, -78), (.28, -72), (.50, -36), (.72, -4), (.90, 11)), clear=.03)


@clip("run_f", 21 / 30, True, 2.80, gun="rifle", settle=.990)
def run_f(t, u):
    mid = RUN.duty / 2; p = gait_pose(u, RUN, -.055, .034, .012, yaw=(-3, 7.5), lean=(9, 2.), lst=4.2, chest=(-2, 7.), clean=(15, 1.8), head=(0, 7), fwd=.03)
    return carry_run(p, (wave(u, .010, .27), 0, -wave(u, .013, mid + .07, 2)), (wave(u, 4.0, .10), -wave(u, 3.0, mid + .10, 2), wave(u, 3.0, .3)))


SPRINT = Gait(4.00, .232, .345, .058, foot_yaw=(3, 3), strike=((0, 3), (.12, 0), (.34, 0), (.55, -14), (.78, -40), (1, -66)), toe_off=.78, swing=((.14, .06, .42), (.34, .30, .56), (.60, .74, .40), (.85, 1.04, .20)), swing_pitch=((.10, -88), (.28, -92), (.50, -52), (.72, -8), (.90, 8)), clear=.03)


@clip("sprint_f", 18 / 30, True, 4.00, gun="rifle", settle=.992)
def sprint_f(t, u):
    mid = SPRINT.duty / 2; p = gait_pose(u, SPRINT, -.060, .036, .009, yaw=(-3, 10.), lean=(14, 2.5), lst=4.5, chest=(-4, 11.), clean=(22, 2.2), head=(0, 9), fwd=.05)
    return hold(p, gun_in("chest", V(.092 + wave(u, .022, .02), .245 + wave(u, .020, .52), -.029 - wave(u, .016, mid + .07, 2)), 69 + wave(u, 8, .05), 22 + wave(u, 7, .30) - wave(u, 4, mid + .1, 2), -30 + wave(u, 6, .3)), 0, 87, -.050, 47, 41)


@clip("run_pistol", 21 / 30, True, 2.80, gun="pistol", settle=.990)
def run_pistol(t, u):
    p = gait_pose(u, RUN, -.055, .034, .012, yaw=(-2, 8.), lean=(9, 2.), lst=4.2, chest=(0, 9.), clean=(14, 1.8), head=(0, 7), fwd=.03); f = lambda ph: wave(u, 1, ph); s = f(.52)                          # right arm forward together with the left leg
    a = swing_arm("r", 2 + 33 * s, 26, 88 + 14 * s, 18, thumb=(0, .5, 1)); H = A.resolve(p, "r", a); p.gun = T(H.rot, H.pos + H.rot[:, 1] * R.GRIP_ALONG - H.rot[:, 0] * R.GRIP_PALM + H.rot[:, 2] * R.GRIP_THUMB) @ T(body(*p.grip), V(0, 0, 0)); p.gun = p.gun; p.elbow_r = H.elbow
    q = f(.02); p.l = swing_arm("l", 0 + 36 * q, 26, 86 + 18 * q, 20, curl=30, th=16); return p


CROUCH = Gait(1.36, .63, .255, .108, foot_yaw=(12, 10), strike=((0, 12), (.14, 0), (.46, 0), (.64, -14), (.82, -36), (1, -60)), swing=((.26, .24, .225), (.60, .68, .150), (.86, .97, .124)), swing_pitch=((.07, -66), (.30, -40), (.58, -4), (.82, 11)))


@clip("crouch_walk", 28 / 30, True, 1.36, gun="rifle", settle=.985, hh=1.75, cen=(0, 0, .72))
def crouch_walk(t, u):
    p = gait_pose(u, CROUCH, -.300, .012, .020, yaw=(-8, 7.), lean=(24, .8), lst=2.4, chest=(-9, 4.), clean=(31, 1.), head=(0, 9), fwd=-.075); p.gun = shoulder_gun(p, 5 + wave(u, 1.2, .1), -10 + wave(u, 1., .2, 2), 0, aim=False); p.elbow_r = V(.55, -.30, -1); return p


def kneel(rx_=.150, ry_=-.300, lx=-.135, ly=.300): return {"r": A.Foot(flat_foot(rx_, ry_, -10, 68).pos, -10, -68, 0, 66, knee=V(.28, 1, -.45)), "l": flat_foot(lx, ly, 6)}


@clip("crouch_idle", 3.6, True, gun="rifle", hh=1.6, cen=(0, 0, .62))
def crouch_idle(t, u):
    br = wave(u, 1); p = Pose(); p.feet = kneel(); p.pelvis = V(.004 + .004 * noise(u, 21, 1, (1,)), -.060 + .004 * noise(u, 22), -.468 - .002 * br); p.hips = (-20, 8, 1); p.chest = (-13 + noise(u, 23, .8), 15 - 1.1 * br, 1)
    p.head = (cyc(u, (0, -2), (.2, -2), (.36, 10), (.54, 8), (.70, -12), (.86, -10)), 7 + noise(u, 26, .8), 2); p.clav_r = p.clav_l = (1.4 * br, 2); p.gun = shoulder_gun(p, 12 + noise(u, 27, .8), -17 + .6 * br + noise(u, 28, .7), 0, aim=False); p.elbow_r = V(.62, -.30, -1); return p


HEAVY = Gait(1.24, .66, .250, .128, foot_yaw=(14, 14), strike=((0, 16), (.12, 0), (.54, 0), (.68, -8), (.84, -28), (1, -54)), swing=((.26, .24, .235), (.60, .68, .155), (.86, .97, .135)), swing_pitch=((.07, -62), (.30, -38), (.58, -4), (.82, 14)))


def gun_keys(p, t, *K, src=None, ahead=.080, q=.36):
    """T_keys for the rifle. A key given as a plain matrix is the gun in the shoulder and moves with the chest: the stock first comes straight forward out of it, and goes back in from the
    front, and only ahead of the chest does the rifle turn. Otherwise it would sweep through the shoulder. Call it before the hands are placed: the shift of anim_clear.py is in it."""
    S = A.spaces(p); src = src or p.src; ch = S["chest"][:3, :3]; own = S["chest"] @ A.inv(A.spaces(src)["chest"]); K = [(a, b if isinstance(b, tuple) else own @ b) for a, b in K]
    W = lambda k: S[k[0]] @ k[1] if isinstance(k, tuple) else k; end = V(*R.RIFLE["butt"]); out = []; at = lambda M: M[:3, :3] @ end + M[:3, 3]
    for (t0, a), (t1, b) in zip(K, K[1:]):
        out.append((t0, a))
        if isinstance(a, tuple) == isinstance(b, tuple) or not ahead: continue
        aim, far, tv = (a, W(b), t0 + q * (t1 - t0)) if isinstance(b, tuple) else (b, W(a), t1 - q * (t1 - t0)); H = frame(aim[:3, 1] * .8 + far[:3, 1] * .2, aim[:3, 2] * .8 + far[:3, 2] * .2)
        d = ch.T @ (at(far) - at(aim)); go = V(.25 * max(d[0], 0), ahead, .25 * d[2]); out.append((tv, T(H, at(aim) + ch @ go - H @ end)))
    G = T_keys(p, t, *out, K[-1]); NOW["keyed"] = True
    if NOW["shift"] is not None: G = T(G[:3, :3], G[:3, 3] + ch @ NOW["shift"])
    return G


def low_gun(p, sway=(0, 0, 0), turn=(0, 0, 0)):
    """Big gun at the right hip, left arm across the front."""
    return hold(p, gun_in("chest", V(.202, .240, -.165) + V(*sway), 8 + turn[0], -5 + turn[1], -8 + turn[2]), 46, 47, -.019, 15, 35)


@clip("heavy_walk", 36 / 30, True, 1.24, gun="rifle", settle=.985, front=False)
def heavy_walk(t, u):
    p = gait_pose(u, HEAVY, -.062, .021, .036, yaw=(-7, 6.), lean=(5, 1.4), lst=3.6, chest=(-6, 5.), clean=(9, 1.8), head=(2, 6), fwd=.015); p.chest = (p.chest[0], p.chest[1], wave(u, 3.6, HEAVY.duty / 2 + .03)); return low_gun(p, (wave(u, .008, .34), 0, -wave(u, .013, .14, 2)), (wave(u, 2.4, .08), -wave(u, 2.4, .18, 2), wave(u, 2., .3)))


@clip("heavy_fire", 1.0, True, gun="rifle", front=False)
def heavy_fire(t, u):
    """Braced suppressive fire, ten shots per second."""
    k = np.exp(-((u * 10) % 1.0) * 2.4); s = np.sin(2 * np.pi * 10 * u); p = Pose(); p.feet = {"r": flat_foot(.215, -.260, -40), "l": flat_foot(-.170, .215, 4)}; d = noise(u, 31, 1, (1, 2, 3))
    p.pelvis = V(-.004 + .004 * d, .035 - .009 * k, -.118 - .004 * k); p.hips = (-24 - 1.0 * k, 9, 0); p.chest = (-14 + .8 * d - 2.0 * k, 15 - 1.6 * k, 2 + .5 * s); p.head = (0 + .5 * k, 9 - 1.2 * k, 3); p.clav_r = (2, 4 - 5 * k); p.clav_l = (1, 5)
    return low_gun(p, (.002 * s, -.020 * k, .005 * k), (-6 + 1.2 * d + .8 * s, 5 + 2.1 * k + .8 * noise(u, 33, 1, (2, 3)), 4))


# ================================================================ shield
def shield_pose(p, y=.30, z=-.205, x=-.045):
    """Shield on the left forearm: prop_l sits at the fist, +Y out through the shield, +Z up, always upright and facing forward."""
    c = A.spaces(p)["chest"]; o = c[:3, 3] + V(x, y, z); p.prop = T(np.eye(3), o); p.l = Arm(o + V(-.065, -.045, .010), frame((.93, .05, .10), (.0, .25, 1)), V(-1, -.35, -.62), 40, 26); p.l.elbow_space = "world"; p._sp = None
    p.gun = T(rz(1.5) @ ry(-6), o + V(.325, -.055, .275)); p.elbow_r = V(.62, -.75, -1); return p


@clip("shield_idle", 3.0, True, gun="pistol", shield=True)
def shield_idle(t, u):
    br = wave(u, 1); p = Pose(); p.feet = {"r": flat_foot(.150, -.225, -34), "l": flat_foot(-.120, .165, 2)}; p.pelvis = V(.004 * noise(u, 41, 1, (1,)), -.015, -.150 - .003 * br); p.hips = (-22, 12, 0); p.chest = (-8 + noise(u, 43, .6), 17 - br, 0); p.head = (noise(u, 44, 2.5, (1, 2)), 8, 0); return shield_pose(p, .345 + .003 * noise(u, 45), -.215 + .003 * br)


SHIELD = Gait(.96, .66, .200, .105, foot_yaw=(16, 8), strike=((0, 11), (.12, 0), (.50, 0), (.68, -10), (.84, -28), (1, -50)), swing=((.26, .24, .200), (.60, .68, .140), (.86, .97, .122)), swing_pitch=((.07, -56), (.30, -34), (.58, -3), (.82, 10)))


@clip("shield_walk", 27 / 30, True, .96, gun="pistol", shield=True, settle=.985)
def shield_walk(t, u):
    p = gait_pose(u, SHIELD, -.150, .012, .018, yaw=(-14, 4.5), lean=(13, .8), lst=2.4, chest=(-6, 2.5), clean=(18, 1.), head=(0, 8), fwd=-.015); return shield_pose(p, .345 + wave(u, .004, .2, 2), -.215 - wave(u, .008, .12, 2), -.045 + wave(u, .006, .3))


# ================================================================ gun handling
@clip("fire_rifle", 8 / 30, add=True, over="aim_rifle", gun="rifle")
def fire_rifle(t, u, p):
    k = keys(t, (0, 0), (.034, 1), (.10, .42), (.19, -.07), (8 / 30, 0)); h = keys(t, (0, 0), (.067, 1), (.15, .30), (8 / 30, 0)); y, l, s = p.chest; p.chest = (y - 1.6 * k, l - 1.9 * k, s); y, l, s = p.head; p.head = (y + .4 * h, l - 1.0 * h, s); p.clav_r = (p.clav_r[0], p.clav_r[1] - 5 * k)
    G = p.gun; p.gun = T(G[:3, :3] @ rx(1.7 * k), G[:3, 3] + G[:3, :3] @ V(.001 * h, -.021 * k, .005 * k)); return p


@clip("fire_pistol", 10 / 30, add=True, over="aim_pistol", gun="pistol")
def fire_pistol(t, u, p):
    k = keys(t, (0, 0), (.034, .8), (.067, 1), (.15, .40), (.25, -.06), (10 / 30, 0)); y, l, s = p.chest; p.chest = (y, l - 1.3 * k, s); y, l, s = p.head; p.head = (y, l - .5 * k, s); G = p.gun; p.gun = T(G[:3, :3] @ rx(8.5 * k), G[:3, 3] + V(0, -.034 * k, .020 * k)); p.elbow_r = p.elbow_r + V(.25 * k, 0, 0); p.elbow_l = p.elbow_l + V(-.2 * k, 0, 0); return p


def mag_hand(z=-.088, curl=30.): return palm_at("prop", (-.012, .030, z), (.28, .06, .96), (-.88, -.42, .12), (-.35, .15, -1), curl, 14)


def mag_in_hand(palm, along, thumb, rel=((-.012, .030, -.088), (.28, .06, .96), (-.88, -.42, .12))):
    """Where a magazine is when the hand that holds it as in mag_hand() has its palm at `palm`, fingers along `along`, thumb toward `thumb`."""
    H = frame(along, thumb) @ frame(rel[1], rel[2]).T; return T(H, V(*palm) - H @ V(*rel[0]))


@clip("reload_rifle", 2.4, gun="rifle", over="aim_rifle", mag=[(.38, 1.60)], events=dict(mag_out=.42, mag_new=1.00, mag_in=1.52, bolt=1.86))
def reload_rifle(t, u, p):
    """The rifle goes straight out of the shoulder and the stock under the right arm, muzzle up, the magazine well turned toward the left hand; and back the same way."""
    e = keys(t, (0, 0), (.32, 1), (1.95, 1), (2.36, 0)); hit = bump(t, 1.48, 1.68); slap = bump(t, 1.82, 1.98); pull = bump(t, .38, .56); y, l, s = p.chest; p.chest = (y + 9 * e - 1.5 * hit, l + 2.5 * e - 1.2 * hit, s); y, l, s = p.head; look_ = keys(t, (.05, 0), (.34, 1), (.72, .8), (.95, 1.15), (1.5, .9), (1.95, .55), (2.3, 0)); p.head = (y + 13 * look_, l + 15 * look_, s - 7 * e)
    aim = p.gun; push = ("chest", T(rz(29) @ rx(25) @ ry(25), V(.080, .449, .045))); work = ("chest", T(rz(20) @ rx(28) @ ry(24), V(.103, .338, .033))); p.pelvis = p.pelvis + V(0, 0, -.006 * e); p._sp = None; G = gun_keys(p, t, (0, aim), (.24, push), (.36, work), (1.92, work), (2.13, push), (2.36, aim)); p.gun = T(G[:3, :3] @ rx(3.0 * hit - 2.5 * pull) @ ry(-7 * slap), G[:3, 3] + V(0, 0, .013 * hit - .012 * pull) + G[:3, :3] @ V(.008 * slap, 0, 0)); p._sp = None
    m = V(*R.RIFLE["mag"]); I = np.eye(3); inn, out = ("gun", T(I, m)), ("gun", T(rx(-16) @ ry(12) @ rz(8), m + V(-.015, -.010, -.145)))
    turn = ("chest", mag_in_hand((-.150, .330, -.170), (.55, .82, -.10), (-.55, .30, .78))); pouch = ("chest", mag_in_hand((-.175, .200, -.255), (.42, .30, -.86), (-.10, .95, .30)))      # wrist turns over, fingers point down into the pouch
    p.prop = T_keys(p, t, (0, inn), (.42, inn), (.57, out), (.76, turn), (.95, pouch), (1.04, pouch), (1.20, turn), (1.39, ("gun", T(rx(-3) @ ry(6), m + V(-.005, 0, -.085)))), (1.47, ("gun", T(I, m + V(0, 0, -.034)))), (1.53, inn), (2.4, inn)); p._sp = None
    rel = palm_at("gun", (-.040, .060, .052), (.52, .78, .34), (-.10, -.35, .93), (-.5, .1, -1), 0, 2)
    p.l = hand_keys(p, t, "l", (0, "guard"), (.10, "guard"), (.33, mag_hand()), (1.56, mag_hand()), (1.66, mag_hand(-.110)), (1.84, rel), (1.92, rel), (2.20, "guard"), (2.4, "guard")); return p


@clip("reload_pistol", 1.7, gun="pistol", over="aim_pistol", mag=[(.62, 1.14)], events=dict(mag_out=.22, mag_new=.62, mag_in=1.08, bolt=1.26))
def reload_pistol(t, u, p):
    e = keys(t, (0, 0), (.26, 1), (1.30, 1), (1.62, 0)); hit = bump(t, 1.05, 1.20); rack = bump(t, 1.22, 1.36); y, l, s = p.chest; p.chest = (y - 6 * e, l - 1 * e, s); y, l, s = p.head; q = keys(t, (.04, 0), (.28, 1), (1.12, 1), (1.6, 0)); p.head = (y + 3 * q, l + 15 * q, s); aim = p.gun
    p._sp = None; work = ("chest", T(rz(20) @ rx(24) @ ry(24), V(.075, .330, .045))); G = T_keys(p, t, (0, aim), (.26, work), (1.30, work), (1.62, aim)); p.gun = T(G[:3, :3] @ rx(5 * hit - 4 * rack), G[:3, 3] + V(0, 0, .012 * hit)); p.elbow_r = p.elbow_r * (1 - e) + V(.5, -.4, -1) * e; p._sp = None
    m = V(*R.PISTOL["mag"]); I = np.eye(3); inn = ("gun", T(I, m)); rel = ((-.008, .012, -.052), (.20, .30, .93), (-.80, -.55, .2))
    pouch = ("chest", mag_in_hand((-.180, .195, -.265), (.40, .34, -.85), (-.10, .95, .32), rel)); turn = ("chest", mag_in_hand((-.115, .330, -.150), (.55, .80, .15), (-.60, .20, .78), rel))
    p.prop = T_keys(p, t, (0, pouch), (.60, pouch), (.68, pouch), (.83, turn), (.99, ("gun", T(rx(5), m + V(0, .005, -.090)))), (1.08, inn), (1.7, inn)); p._sp = None
    hold = palm_at("prop", (-.008, .012, -.052), (.20, .30, .93), (-.80, -.55, .2), (-.6, -.3, -1), 34, 10); top = palm_at("gun", (-.012, -.020, .078), (.86, -.10, .10), (.05, -.6, .8), (-.9, 0, -.6), 34, 20)
    p.l = hand_keys(p, t, "l", (0, "pistol"), (.12, "pistol"), (.60, hold), (1.12, hold), (1.24, top), (1.32, top), (1.52, "pistol"), (1.7, "pistol")); return p


@clip("throw", 1.3, gun="rifle", over="aim_rifle", events=dict(pin=.30, release=.68))
def throw(t, u, p):
    e = keys(t, (0, 0), (.28, 1), (.86, 1), (1.25, 0)); y0, l0, s0 = p.chest; p.chest = keys(t, (0, (y0, l0, s0)), (.26, (y0 + 6, 9, 0)), (.50, (y0 + 58, -7, -9)), (.68, (y0 + 4, 15, 9)), (.82, (y0 - 14, 23, 8)), (1.25, (y0, l0, s0))); h0 = p.hips; p.hips = keys(t, (0, h0), (.26, (h0[0] + 2, 5, 0)), (.46, (h0[0] + 24, 0, 0)), (.64, (h0[0] + 5, 8, 0)), (.82, (h0[0] - 4, 11, 0)), (1.25, h0))
    p.pelvis = p.pelvis + keys(t, (0, V(0, 0, 0)), (.44, V(.015, -.070, -.020)), (.68, V(0, .055, .012)), (.84, V(0, .075, -.030)), (1.25, V(0, 0, 0))); y, l, s = p.head; p.head = (y + 4 * e, l - 7 * e, s - 11 * e); p._sp = None; aim = p.gun
    p.gun = gun_keys(p, t, (0, aim), (.28, ("chest", T(rz(16) @ rx(14) @ ry(-6), V(.195, .160, -.175)))), (.86, ("chest", T(rz(24) @ rx(-10) @ ry(-10), V(.190, .150, -.185)))), (1.25, aim)); p.elbow_r = keys(t, (0, V(.62, -.30, -1)), (.3, V(.7, -.9, -.8)), (.9, V(.7, -.9, -.8)), (1.25, V(.62, -.30, -1))); p._sp = None
    pouch = palm_at("chest", (-.085, .185, -.110), (.80, .10, -.35), (.2, .3, .9), (-.9, -.2, -.7), 30, 14); cock = Arm(V(-.330, -.130, .285), frame((.05, -.55, .85), (.75, .15, .1)), V(-.8, .25, -.5), 30, 18, "chest"); mid = Arm(V(-.300, .110, .440), frame((.15, .15, 1), (.9, -.2, 0)), V(-.8, .5, -.1), 26, 14, "chest")
    rel = Arm(V(-.215, .430, .400), frame((.12, .93, .35), (.95, -.1, .1)), V(-.8, .2, -.4), -24, 0, "chest"); fol = Arm(V(.030, .400, -.040), frame((.45, .65, -.62), (.8, -.1, .55)), V(-.8, .1, -.6), -16, 2, "chest")
    out = Arm(V(-.415, .150, .030), frame((-.25, .75, .62), (.85, .1, .3)), V(-.55, -.45, -.75), 32, 18, "chest")            # around the shoulder, not through it
    p.l = hand_keys(p, t, "l", (0, "guard"), (.06, "guard"), (.24, pouch), (.31, pouch), (.42, out), (.52, cock), (.61, mid), (.68, rel), (.84, fol), (1.20, "guard"), (1.3, "guard")); return p


@clip("melee", .9, gun="rifle", over="aim_rifle", events=dict(hit=.34))
def melee(t, u, p):
    """Butt stroke: winds up to the right, steps in with the hips and drives the stock forward at chest height, so that the barrel passes below hoods and helmets."""
    y0, l0, s0 = p.chest; p.chest = keys(t, (0, (y0, l0, s0)), (.16, (y0 - 24, 5, 4)), (.34, (y0 + 50, 17, -5)), (.44, (y0 + 58, 19, -6)), (.88, (y0, l0, s0))); h0 = p.hips; p.hips = keys(t, (0, h0), (.14, (h0[0] - 9, 4, 0)), (.32, (h0[0] + 24, 9, 0)), (.44, (h0[0] + 26, 10, 0)), (.88, h0)); p.pelvis = p.pelvis + keys(t, (0, V(0, 0, 0)), (.15, V(0, -.045, -.025)), (.34, V(0, .115, -.040)), (.46, V(0, .125, -.045)), (.88, V(0, 0, 0)))
    p.feet = {"r": Foot(flat_foot(.150, -.185, -38, keys(t, (.14, 0), (.34, 26), (.5, 24), (.8, 0))).pos, -38, -keys(t, (.14, 0), (.34, 26), (.5, 24), (.8, 0)), 0, keys(t, (.14, 0), (.34, 26), (.5, 24), (.8, 0))), "l": p.feet["l"]}; y, l, s = p.head; q = keys(t, (0, 0), (.2, 1), (.55, 1), (.88, 0)); p.head = (y, l - 6 * q, s - 9 * q); p._sp = None; aim = p.gun
    g = lambda f, up, o: ("world", T(frame(f, up), V(*o))); p.gun = gun_keys(p, t, (0, aim), (.16, g((-.42, .72, .55), (0, -.3, 1), (.210, .130, 1.250))), (.26, g((-1.07, .28, .27), (.1, .35, .9), (.114, .464, 1.243))), (.34, g((-.72, -.62, .10), (-.1, .45, .85), (-.040, .680, 1.225))), (.43, g((-.62, -.72, .08), (-.15, .42, .85), (-.085, .715, 1.205))), (.62, g((-.98, .40, .38), (.0, .3, .9), (.029, .391, 1.227))), (.88, aim)); p._sp = None
    er, el = p.src.elbow_r, p.src.elbow_l; out = V(.93, -.34, .08); low, ahead = V(-.05, -.34, -.94), V(-.05, .20, -.97); r0, c0 = CLIPS["aim_rifle"]["guard"][1:3]; e = keys(t, (0, 0), (.05, 0), (.29, 1), (.50, 1), (.80, 0)); p.guard = A.guard_hand(r0 + (-58 - r0) * e, c0 + (74 - c0) * e)      # both hands give way around grip and handguard, as in a real butt stroke
    p.grip = (38 * keys(t, (0, 0), (.17, 0), (.31, 1), (.46, 1), (.60, .3), (.72, 0)), 13., 0.); p.elbow_r = keys(t, (0, er), (.14, V(.30, -.45, -.85)), (.30, out), (.46, out), (.64, V(.45, -.40, -.80)), (.88, er)); p.elbow_l = keys(t, (0, el), (.12, low), (.22, low), (.32, ahead), (.50, ahead), (.60, low), (.74, low), (.88, el)); return p


# ================================================================ being hit
def whip(t, a, b, peak, dur): return keys(t, (0, 0), (a, 1), (b, -peak), (dur, 0))


@clip("hit_front", .43, add=True, over="aim_rifle", gun="rifle")
def hit_front(t, u, p):
    c, h, g = whip(t, .067, .25, .16, .43), whip(t, .10, .30, .22, .43), whip(t, .10, .32, .10, .43); y, l, s = p.chest; p.chest = (y - 10 * c, l - 12 * c, s + 3 * c); y, l, s = p.head; p.head = (y - 5 * h, l + 6 * c - 15 * h, s + 4 * h); p.clav_r = (p.clav_r[0] + 4 * c, p.clav_r[1] - 9 * c); p.clav_l = (p.clav_l[0] + 4 * c, p.clav_l[1] - 4 * c); G = p.gun; p.gun = T(G[:3, :3] @ rz(-6 * g) @ rx(-9 * g) @ ry(6 * g), G[:3, 3] + V(.018 * g, -.050 * c, -.040 * g)); return p


@clip("hit_back", .43, add=True, over="aim_rifle", gun="rifle")
def hit_back(t, u, p):
    c, h, g = whip(t, .067, .26, .15, .43), whip(t, .10, .30, .20, .43), whip(t, .10, .32, .10, .43); y, l, s = p.chest; p.chest = (y + 7 * c, l + 13 * c, s - 3 * c); y, l, s = p.head; p.head = (y + 3 * h, l - 14 * c + 13 * h, s); p.clav_r = (p.clav_r[0] + 5 * c, p.clav_r[1] - 11 * c); p.clav_l = (p.clav_l[0] + 5 * c, p.clav_l[1] - 11 * c); G = p.gun; p.gun = T(G[:3, :3] @ rx(8 * g) @ ry(-4 * g), G[:3, 3] + V(0, .035 * c, -.012 * g)); return p


@clip("hit_head", .47, add=True, over="aim_rifle", gun="rifle")
def hit_head(t, u, p):
    h, c, g = whip(t, .05, .27, .20, .47), whip(t, .10, .30, .14, .47), whip(t, .12, .33, .10, .47); y, l, s = p.head; p.head = (y - 16 * h, l - 32 * h, s + 11 * h); y, l, s = p.chest; p.chest = (y - 7 * c, l - 8 * c, s + 4 * c); G = p.gun; p.gun = T(G[:3, :3] @ rx(-12 * g) @ ry(8 * g), G[:3, 3] + V(.012 * g, -.024 * g, -.052 * g)); return p


def loose(p, side, t, *pts): return hand_keys(p, t, side, *pts)


@clip("stagger", 1.0, gun="rifle", over="aim_rifle")
def stagger(t, u, p):
    y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet); p.chest = keys(t, (0, (y0, l0, s0)), (.10, (y0 - 26, -17, 9)), (.24, (y0 - 34, -9, 12)), (.44, (y0 - 22, 24, 7)), (.66, (y0 - 5, 17, 2)), (1, (y0, l0, s0))); p.hips = keys(t, (0, h0), (.12, (h0[0] - 10, -9, 4)), (.30, (h0[0] - 14, 4, 4)), (.50, (h0[0] - 8, 16, 2)), (1, h0))
    p.pelvis = p.pelvis + keys(t, (0, V(0, 0, 0)), (.12, V(.020, -.085, -.020)), (.30, V(.030, -.175, -.110)), (.46, V(.025, -.170, -.150)), (.72, V(.010, -.070, -.060)), (1, V(0, 0, 0))); p.head = keys(t, (0, p.head), (.10, (-26, -2, 10)), (.19, (-20, 28, 5)), (.42, (-10, 30, 6)), (.66, (-2, 9, 6)), (1, p.head))
    b = flat_foot(.205, -.520, -46); p.feet = {"r": foot_keys(t, (0, f["r"]), (.06, f["r"]), (.25, b), (.62, b), (.88, f["r"]), (1, f["r"]), lift=.11), "l": Foot(f["l"].pos + V(0, 0, 0), f["l"].yaw, keys(t, (.05, 0), (.17, 17), (.32, 0)), 0, 0)}; a = p.feet["l"]; a.pos = a.pos + (V(0, 0, 0) if a.pitch <= 0 else V(0, -A.HEEL_BACK, -A.SOLE) - rx(a.pitch) @ V(0, -A.HEEL_BACK, -A.SOLE)); p._sp = None; aim = p.gun
    p.gun = gun_keys(p, t, (0, aim), (.12, ("chest", T(rz(22) @ rx(34) @ ry(26), V(.200, .235, -.020)))), (.30, ("chest", T(rz(34) @ rx(10) @ ry(20), V(.190, .235, -.110)))), (.55, ("chest", T(rz(34) @ rx(-22) @ ry(-6), V(.125, .225, -.085)))), (1, aim)); p._sp = None
    fl = Arm(V(-.440, .240, .120), frame((-.55, .60, .55), (.5, .1, .85)), V(-.6, -.3, -.7), -22, -4, "chest"); p.l = hand_keys(p, t, "l", (0, "guard"), (.03, "guard"), (.17, fl), (.30, Arm(V(-.400, .270, -.020), frame((-.30, .85, .15), (.5, .1, .85)), V(-.6, -.3, -.8), -14, 0, "chest")), (.62, "guard"), (1, "guard")); return p


# ================================================================ falling
SIDE_R, SIDE_L = V(1, .1, 0), V(-1, .1, 0)


def lying_foot(pos, yaw, pitch, roll=0., toe=0., knee=(0, 0, 1)): return Foot(V(*pos), yaw, pitch, roll, toe, V(*knee))


def prone_foot(x, y, out=18., up=0., pitch=-140., toe=6.):
    """Foot of a leg lying face down: toes point back, instep on the floor. out = toes turned outward."""
    sx = 1 if x > 0 else -1; return lying_foot((x, y, .152 + up), out * sx, pitch, 0, toe, (.25 * sx, .1, -1))


def fall_post(w): return lambda P: A.on_floor(P, np.array([w(i / FPS) for i in range(len(P))]))


@clip("death_b", 1.8, gun="rifle", over="aim_rifle", post=fall_post(lambda t: ramp(t, .58, .74)), hh=2.6, cen=(0, -.55, .82), views="side,q")
def death_b(t, u, p):
    """Hit in the chest: thrown back, one step that does not hold, falls on the back."""
    y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet)
    p.chest = keys(t, (0, (y0, l0, s0)), (.08, (y0 - 15, -14, 6)), (.24, (-18, -26, 8)), (.44, (-14, -50, 7)), (.62, (-10, -82, 3)), (.72, (-9, -89, 2)), (.86, (-8, -86, 2)), (1.0, (-8, -88, 2)), (1.8, (-8, -88, 2))); p.hips = keys(t, (0, h0), (.12, (h0[0] - 2, -7, 3)), (.28, (-20, -20, 4)), (.46, (-14, -44, 4)), (.60, (-10, -74, 2)), (.74, (-8, -86, 1)), (1.8, (-8, -86, 1)))
    p.pelvis = keys(t, (0, p.pelvis), (.10, V(.01, -.060, -.070)), (.24, V(.02, -.210, -.180)), (.36, V(.02, -.345, -.340)), (.50, V(.02, -.500, -.640)), (.60, V(.02, -.570, -.845)), (.70, V(.02, -.600, -.850)), (1.8, V(.02, -.615, -.852)))
    p.head = keys(t, (0, p.head), (.07, (-8, 16, 8)), (.20, (-8, -4, 6)), (.46, (-6, -16, 4)), (.66, (-6, -62, 2)), (.76, (2, -96, 0)), (.90, (10, -88, 0)), (1.10, (18, -92, 0)), (1.8, (20, -92, 0))); p.spine = (.33, .70)
    b = flat_foot(.190, -.560, -30); p.feet = {"r": foot_keys(t, (0, f["r"]), (.05, f["r"]), (.24, b), (.40, b), (.66, lying_foot((.215, -.020, .115), -26, 24, 10, 0, (.35, .3, 1))), (.80, lying_foot((.225, .010, .105), -28, 20, 12, 0, (.4, .3, 1))), (1.05, lying_foot((.235, .060, .105), -30, 14, 14, 0, (.55, .2, 1))), (1.8, lying_foot((.240, .070, .104), -30, 13, 14, 0, (.6, .2, 1))), lift=.07),
              "l": foot_keys(t, (0, f["l"]), (.10, f["l"]), (.30, Foot(f["l"].pos + V(0, .020, .040), 6, 26)), (.50, lying_foot((-.130, .230, .235), 10, 44, 0, 0, (-.2, .4, 1))), (.66, lying_foot((-.140, .255, .175), 14, 52, -6, 0, (-.2, .3, 1))), (.78, lying_foot((-.145, .235, .110), 18, 62, -10, 0, (-.2, .2, 1))), (1.8, lying_foot((-.150, .235, .095), 26, 64, -16, 0, (-.3, .1, 1))), lift=0)}
    p._sp = None; aim = p.gun; p.gun = gun_keys(p, t, (0, aim), (.12, ("chest", T(rz(8) @ rx(38) @ ry(18), V(.190, .270, .010)))), (.36, ("chest", T(rz(-14) @ rx(46) @ ry(34), V(.310, .250, .010)))), (.62, ("world", T(rz(-62) @ rx(12) @ ry(60), V(.560, -.900, .190)))), (.76, ("world", T(rz(-72) @ rx(0) @ ry(82), V(.600, -.930, .050)))), (1.8, ("world", T(rz(-74) @ rx(0) @ ry(84), V(.605, -.935, .045))))); p.elbow_r = keys(t, (0, V(.62, -.3, -1)), (.4, V(.9, -.4, -.4)), (.7, V(.9, -.2, -.5)), (1.8, V(.9, -.2, -.5))); p._sp = None
    p.l = hand_keys(p, t, "l", (0, "guard"), (.07, "guard"), (.24, Arm(V(-.420, .330, .180), frame((-.35, .75, .6), (.6, 0, .8)), V(-.7, -.3, -.6), -20, -4, "chest")), (.48, Arm(V(-.480, .240, .170), frame((-.65, .65, .4), (.4, .2, .85)), V(-.6, -.4, -.6), -24, -4, "chest")), (.68, Arm(V(-.620, -.900, .110), frame((-.90, .15, -.10), (.1, .9, .3)), V(-.6, -.5, -.2), -16, 0)), (.78, Arm(V(-.640, -.905, .045), frame((-.93, .20, .02), (.2, .95, .1)), V(-.6, -.6, -.2), -10, 0)), (1.8, Arm(V(-.640, -.905, .045), frame((-.93, .20, .02), (.2, .95, .1)), V(-.6, -.6, -.2), 0, 2))); return p


@clip("death_f", 1.9, gun="rifle", over="aim_rifle", post=fall_post(lambda t: ramp(t, .98, 1.12)), hh=2.6, cen=(0, .45, .82), views="side,q")
def death_f(t, u, p):
    """The legs give way: down on the knees, a moment upright, then flat on the face."""
    y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet)
    p.chest = keys(t, (0, (y0, l0, s0)), (.09, (y0 + 4, -5, 2)), (.26, (-16, 12, 3)), (.44, (-10, 26, 4)), (.56, (-8, 21, 4)), (.70, (-5, 32, 3)), (.86, (-2, 58, 1)), (1.00, (2, 87, 0)), (1.10, (3, 91, 0)), (1.9, (3, 90, 0))); p.hips = keys(t, (0, h0), (.12, (h0[0], 1, 0)), (.30, (-22, 3, 2)), (.46, (-14, 1, 2)), (.62, (-10, 9, 2)), (.80, (-6, 36, 1)), (.96, (-2, 74, 0)), (1.08, (0, 88, 0)), (1.9, (0, 88, 0)))
    p.pelvis = keys(t, (0, p.pelvis), (.10, V(0, .015, -.085)), (.22, V(0, .040, -.215)), (.34, V(0, .060, -.390)), (.43, V(0, .060, -.510)), (.52, V(0, .070, -.500)), (.68, V(0, .130, -.520)), (.84, V(0, .300, -.610)), (.98, V(0, .430, -.800)), (1.08, V(0, .460, -.850)), (1.9, V(0, .470, -.850)))
    p.head = keys(t, (0, p.head), (.10, (-4, -12, 6)), (.28, (-6, 20, 3)), (.46, (-4, 40, 2)), (.60, (-2, 40, 0)), (.84, (4, 50, 0)), (1.00, (24, 72, 0)), (1.09, (44, 84, 0)), (1.9, (48, 84, 0))); K = V(.10, 1, -.7); Kl = V(-.10, 1, -.7)
    p.feet = {"r": foot_keys(t, (0, f["r"]), (.08, f["r"]), (.42, Foot(flat_foot(.165, -.330, -20, 62).pos, -20, -62, 0, 58, K)), (.66, Foot(flat_foot(.165, -.330, -16, 66).pos, -16, -66, 0, 60, K)), (.86, Foot(flat_foot(.165, -.330, -12, 70).pos, -12, -70, 0, 60, K)), (1.02, lying_foot((.165, -.400, .195), 4, -108, 0, 24, (.1, .2, -1))), (1.16, prone_foot(.170, -.420, 16)), (1.9, prone_foot(.178, -.422, 24)), lift=.04),
              "l": foot_keys(t, (0, f["l"]), (.14, f["l"]), (.47, Foot(flat_foot(-.135, -.290, 10, 62).pos, 10, -62, 0, 58, Kl)), (.70, Foot(flat_foot(-.135, -.290, 12, 66).pos, 12, -66, 0, 60, Kl)), (.88, Foot(flat_foot(-.135, -.290, 12, 70).pos, 12, -70, 0, 60, Kl)), (1.05, lying_foot((-.140, -.370, .200), -4, -106, 0, 24, (-.1, .2, -1))), (1.20, prone_foot(-.150, -.392, 24)), (1.9, prone_foot(-.160, -.394, 34)), lift=.05)}
    p._sp = None; aim = p.gun; p.gun = gun_keys(p, t, (0, aim), (.14, ("chest", T(rz(14) @ rx(-8) @ ry(6), V(.140, .270, .030)))), (.40, ("chest", T(rz(10) @ rx(-40) @ ry(10), V(.230, .220, -.170)))), (.66, ("world", T(rz(4) @ rx(-30) @ ry(22), V(.330, .420, .520)))), (.92, ("world", T(rz(-12) @ rx(-4) @ ry(70), V(.430, .860, .110)))), (1.02, ("world", T(rz(-16) @ rx(0) @ ry(84), V(.440, .900, .045)))), (1.9, ("world", T(rz(-16) @ rx(0) @ ry(84), V(.440, .905, .045))))); p.elbow_r = keys(t, (0, V(.62, -.3, -1)), (.5, V(.7, -.6, -.6)), (.9, V(1, -.3, 0)), (1.1, V(1, -.4, .1)), (1.9, V(1, -.4, .1))); p._sp = None
    p.l = hand_keys(p, t, "l", (0, "guard"), (.12, "guard"), (.40, Arm(V(-.300, .180, -.300), frame((.1, .35, -.9), (.5, .8, .2)), V(-.6, -.7, -.4), -6, 0, "chest")), (.64, Arm(V(-.300, .220, -.300), frame((.05, .45, -.85), (.5, .8, .2)), V(-.6, -.7, -.4), -10, 0, "chest")), (.90, Arm(V(-.340, .880, .150), frame((-.15, .92, -.25), (.95, .15, .1)), V(-1, -.2, .2), -20, -4)), (1.02, Arm(V(-.350, .930, .042), frame((-.20, .97, .02), (.97, .2, .05)), V(-1, -.3, .1), -14, 0)), (1.9, Arm(V(-.350, .935, .042), frame((-.20, .97, .02), (.97, .2, .05)), V(-1, -.3, .1), 0, 2))); return p


@clip("death_side", 1.8, gun="rifle", over="aim_rifle", post=fall_post(lambda t: ramp(t, .80, .95)), hh=2.6, cen=(.35, 0, .82), views="front,q")
def death_side(t, u, p):
    """Spun around by the hit, the right leg folds, lands on the right hip and shoulder."""
    y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet)
    p.chest = keys(t, (0, (y0, l0, s0)), (.09, (y0 - 24, 0, 12)), (.26, (-58, 8, 18)), (.46, (-58, 18, 34)), (.64, (-44, 20, 58)), (.80, (-34, 14, 84)), (.92, (-32, 12, 92)), (1.06, (-30, 14, 89)), (1.8, (-29, 15, 89))); p.hips = keys(t, (0, h0), (.12, (h0[0] - 12, 2, 6)), (.30, (-52, 4, 14)), (.48, (-48, 10, 34)), (.64, (-38, 14, 62)), (.80, (-30, 12, 82)), (.92, (-28, 12, 86)), (1.8, (-27, 13, 86)))
    p.pelvis = keys(t, (0, p.pelvis), (.10, V(.020, -.010, -.080)), (.26, V(.075, -.030, -.220)), (.42, V(.165, -.050, -.460)), (.56, V(.260, -.060, -.710)), (.66, V(.300, -.060, -.820)), (.80, V(.330, -.060, -.815)), (1.8, V(.340, -.060, -.818)))
    p.head = keys(t, (0, p.head), (.08, (-16, 4, 22)), (.28, (-40, 12, 6)), (.52, (-46, 22, 22)), (.80, (-34, 20, 66)), (.92, (-32, 22, 98)), (1.08, (-30, 26, 90)), (1.8, (-28, 28, 92)))
    p.feet = {"r": foot_keys(t, (0, f["r"]), (.10, f["r"]), (.40, Foot(f["r"].pos + V(-.02, .02, .0), -50, 0, 18, 0, V(.9, .8, 0))), (.66, lying_foot((.110, .040, .105), -14, -8, 58, 0, (.35, 1, .15))), (.84, lying_foot((.050, .070, .062), 12, -3, 80, 0, (.2, 1, .1))), (1.8, lying_foot((.040, .075, .060), 20, -2, 84, 0, (.2, 1, .1))), lift=.02),
              "l": foot_keys(t, (0, f["l"]), (.18, f["l"]), (.46, Foot(f["l"].pos + V(-.03, 0, .02), 4, 0, 16, 0, V(.1, 1, .2))), (.70, lying_foot((-.230, .060, .230), 6, -8, 50, 0, (.1, 1, .5))), (.92, lying_foot((-.340, -.020, .130), 18, -8, 70, 0, (.1, 1, .4))), (1.08, lying_foot((-.365, -.035, .082), 24, -5, 76, 0, (.1, 1, .25))), (1.8, lying_foot((-.370, -.040, .076), 27, -4, 78, 0, (.1, 1, .2))), lift=.03)}
    p._sp = None; aim = p.gun; p.gun = gun_keys(p, t, (0, aim), (.12, ("chest", T(rz(4) @ rx(18) @ ry(14), V(.150, .280, .010)))), (.36, ("chest", T(rz(20) @ rx(-14) @ ry(10), V(.110, .270, -.100)))), (.62, ("world", T(rz(-18) @ rx(-4) @ ry(34), V(.700, .330, .330)))), (.84, ("world", T(rz(-6) @ rx(0) @ ry(76), V(.840, .420, .060)))), (1.8, ("world", T(rz(-4) @ rx(0) @ ry(80), V(.850, .425, .045))))); p.elbow_r = keys(t, (0, V(.62, -.3, -1)), (.5, V(.5, .6, -1)), (.85, V(.3, 1, -.3)), (1.8, V(.3, 1, -.3))); p._sp = None
    p.l = hand_keys(p, t, "l", (0, "guard"), (.10, "guard"), (.30, Arm(V(-.330, .300, .050), frame((-.10, .85, .30), (.6, 0, .8)), V(-.8, -.2, -.6), -16, 0, "chest")), (.60, Arm(V(-.200, .360, -.050), frame((.25, .85, -.25), (.6, 0, .8)), V(-.8, 0, -.6), -16, 0, "chest")), (.90, Arm(V(.560, .420, .130), frame((.60, .72, -.25), (-.4, .6, .4)), V(-.6, .5, .6), -8, 0)), (1.8, Arm(V(.565, .430, .110), frame((.60, .75, -.22), (-.4, .6, .4)), V(-.6, .5, .5), 0, 2))); return p


@clip("knockdown", 2.8, gun="rifle", over="aim_rifle", post=fall_post(lambda t: ramp(t, .60, .72) * (1 - ramp(t, 1.30, 1.42))), hh=2.5, cen=(0, -.25, .82), views="side,q")
def knockdown(t, u, p):
    """Blown off the feet, lies dazed for a moment, sits up, gets a knee under the body and stands."""
    y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet)
    p.chest = keys(t, (0, (y0, l0, s0)), (.10, (-16, -22, 3)), (.30, (-10, -34, 3)), (.50, (-8, -56, 2)), (.64, (-6, -84, 0)), (.76, (-6, -80, 0)), (1.12, (-6, -83, 0)), (1.38, (8, -46, 0)), (1.60, (14, 14, -4)), (1.86, (6, 40, 0)), (2.12, (-6, 34, 0)), (2.76, (y0, l0, s0))); p.hips = keys(t, (0, h0), (.12, (-22, -14, 0)), (.30, (-14, -30, 0)), (.50, (-8, -58, 0)), (.64, (-6, -80, 0)), (1.16, (-6, -82, 0)), (1.40, (2, -58, 0)), (1.62, (6, -18, 0)), (1.88, (0, 16, 0)), (2.14, (-14, 16, 0)), (2.76, h0))
    p.pelvis = keys(t, (0, p.pelvis), (.10, V(0, -.080, -.035)), (.28, V(0, -.300, -.220)), (.46, V(0, -.460, -.600)), (.56, V(0, -.510, -.830)), (.70, V(0, -.525, -.840)), (1.30, V(0, -.525, -.840)), (1.62, V(0, -.420, -.800)), (1.88, V(-.010, -.180, -.520)), (2.14, V(0, -.080, -.400)), (2.46, V(0, .010, -.150)), (2.76, p.pelvis))
    p.head = keys(t, (0, p.head), (.10, (-6, 6, 4)), (.34, (-4, -10, 0)), (.60, (-2, -46, 0)), (.72, (4, -88, 0)), (.84, (4, -76, 0)), (1.10, (-10, -74, 0)), (1.36, (4, -14, 0)), (1.62, (8, 16, 0)), (1.90, (4, 22, 0)), (2.16, (-4, 14, 0)), (2.76, p.head)); b = flat_foot(.180, -.480, -26); K = V(-.35, 1, .1)
    r0, r1 = lying_foot((.150, .000, .140), -14, 22, 0, 0, (.15, .4, 1)), Foot(flat_foot(.175, -.090, -18).pos, -18, 0, 0, 0, V(.25, 1, .9)); p.feet = {"r": foot_keys(t, (0, f["r"]), (.04, f["r"]), (.22, b), (.34, b), (.58, r0), (.74, lying_foot((.150, .020, .102), -14, 6, 0, 0, (.15, .4, 1))), (1.18, lying_foot((.150, .020, .102), -14, 6, 0, 0, (.15, .4, 1))), (1.50, r1), (2.30, r1), (2.62, f["r"]), (2.8, f["r"]), lift=[0, .08, 0, 0, 0, 0, .05, 0, .06, 0]),
              "l": foot_keys(t, (0, f["l"]), (.12, f["l"]), (.36, lying_foot((-.130, .230, .270), 6, 34, 0, 0, (-.1, .5, 1))), (.60, lying_foot((-.130, .250, .230), 8, 40, 0, 0, (-.1, .5, 1))), (.76, lying_foot((-.135, .240, .100), 10, 48, 0, 0, (-.1, .4, 1))), (1.24, lying_foot((-.135, .230, .095), 10, 48, 0, 0, (-.1, .4, 1))), (1.62, lying_foot((-.200, -.220, .120), 40, -30, -40, 20, (-1, .6, .3))), (1.88, Foot(flat_foot(-.130, -.560, 6, 66).pos, 6, -66, 0, 60, V(-.2, 1, -.5))), (2.12, Foot(flat_foot(-.130, -.560, 6, 60).pos, 6, -60, 0, 56, V(-.2, 1, -.3))), (2.46, f["l"]), (2.8, f["l"]), lift=[0, 0, 0, 0, 0, .04, .05, 0, .10, 0])}
    p._sp = None; aim = p.gun; low = ("chest", T(rz(50) @ rx(-24) @ ry(-10), V(.120, .235, -.080))); p.gun = gun_keys(p, t, (0, aim), (.14, ("chest", T(rz(10) @ rx(44) @ ry(20), V(.200, .280, .020)))), (.40, ("chest", T(rz(8) @ rx(36) @ ry(26), V(.260, .290, .000)))), (.64, ("chest", T(rz(34) @ rx(20) @ ry(30), V(.200, .240, -.080)))), (1.20, ("chest", T(rz(40) @ rx(8) @ ry(16), V(.180, .230, -.100)))), (1.42, ("chest", T(rz(-4) @ rx(38) @ ry(4), V(.345, .190, .000)))), (1.72, ("chest", T(rz(-2) @ rx(30) @ ry(4), V(.350, .215, -.010)))), (1.92, ("chest", T(rz(20) @ rx(8) @ ry(0), V(.300, .270, .010)))), (2.16, low), (2.76, aim)); p._sp = None
    fl = Arm(V(-.480, .230, .180), frame((-.60, .60, .45), (.4, .2, .85)), V(-.6, -.4, -.6), -24, -4, "chest"); gd = Arm(V(-.360, -.560, .045), frame((-.55, -.80, -.02), (.80, -.55, .1)), V(-.8, -.6, .2), -28, -6); p.l = hand_keys(p, t, "l", (0, "guard"), (.06, "guard"), (.24, fl), (.50, fl), (.66, Arm(V(-.520, -.780, .050), frame((-.85, .35, -.05), (.3, .9, .1)), V(-.6, -.6, -.1), -14, 0)), (1.14, Arm(V(-.520, -.780, .050), frame((-.85, .35, -.05), (.3, .9, .1)), V(-.6, -.6, -.1), -8, 0)), (1.40, gd), (1.70, gd), (1.96, Arm(V(-.150, .170, .620), frame((.30, .80, -.40), (.8, -.3, .3)), V(-1, -.2, .1), -8, 0)), (2.12, Arm(V(-.150, .170, .640), frame((.30, .80, -.40), (.8, -.3, .3)), V(-1, -.2, .1), -8, 0)), (2.50, "guard"), (2.8, "guard")); return p


# ================================================================ moving over things and down ropes
@clip("vault", .95, gun="rifle", over="aim_rifle", hh=2.5, cen=(0, 0, 1.0), views="side,front,q", vault=True, events=dict(hand_down=.24, over=.46, land=.76))
def vault(t, u, p):
    """Side vault over something 0.95 m high. The game moves the root 1.8 m straight ahead at floor height between 0.14 s and 0.80 s; the body lifts itself."""
    x = 1.8 * ramp_lin(t, .14, .80); top = .95; y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet)
    p.chest = keys(t, (0, (y0, l0, s0)), (.14, (-10, 26, -3)), (.28, (4, 34, -16)), (.46, (10, 26, -34)), (.62, (0, 22, -16)), (.76, (-10, 18, 0)), (.84, (-16, 26, 2)), (.95, (y0, l0 + 4, s0))); p.hips = keys(t, (0, h0), (.14, (-14, 16, 0)), (.28, (0, 18, -22)), (.46, (8, 10, -52)), (.62, (0, 6, -24)), (.76, (-20, 6, 0)), (.84, (-26, 16, 0)), (.95, (h0[0], 9, 0)))
    p.pelvis = keys(t, (0, p.pelvis), (.12, V(0, .030, -.130)), (.24, V(.020, .100, .060)), (.36, V(.060, .060, .245)), (.46, V(.070, .020, .300)), (.58, V(.050, -.020, .230)), (.70, V(.010, -.040, .020)), (.77, V(0, -.030, -.060)), (.85, V(0, .000, -.190)), (.95, V(0, .012, -.110))); p.head = keys(t, (0, p.head), (.14, (-2, 14, 0)), (.30, (0, 16, -8)), (.46, (0, 20, -14)), (.64, (0, 24, -4)), (.80, (0, 16, 2)), (.95, (-3, 13, 8)))
    # feet in the air are given relative to the moving body
    p.feet = {"r": foot_keys(t, (0, f["r"]), (.08, f["r"]), (.24, Foot(V(.220, -.260, .420), -20, -50, 0, 0, V(.4, 1, .2))), (.36, Foot(V(.420, .020, 1.020), -14, -20, -10, 0, V(.5, 1, .8))), (.46, Foot(V(.440, .180, 1.110), -10, -6, -14, 0, V(.4, 1, 1))), (.58, Foot(V(.300, .260, .820), -10, 0, -6, 0, V(.2, 1, .6))), (.70, Foot(V(.180, .200, .330), -14, -8, 0, 0, V(.1, 1, .3))), (.77, Foot(flat_foot(.160, .120, -16).pos + V(0, 0, .0), -16, 0)), (.80, flat_foot(.160, .100, -16)), (.95, flat_foot(.160, .100, -16)), lift=0),
              "l": foot_keys(t, (0, f["l"]), (.14, f["l"]), (.24, Foot(f["l"].pos + V(0, -.200, .010), 2, -40, 0, 30)), (.36, Foot(V(.080, -.280, .720), 0, -60, -12, 0, V(.3, 1, .2))), (.46, Foot(V(.190, -.060, 1.020), 0, -40, -16, 0, V(.3, 1, .6))), (.58, Foot(V(.050, .040, .900), 0, -20, -8, 0, V(-.1, 1, .8))), (.72, Foot(V(-.090, -.060, .420), 2, -24, 0, 0, V(-.1, 1, .5))), (.84, Foot(V(-.120, .150, .180), 2, -4, 0, 0)), (.90, flat_foot(-.115, .165, 2)), (.95, flat_foot(-.115, .165, 2)), lift=0)}
    p._sp = None; aim = p.gun; c = ("chest", T(rz(28) @ rx(18) @ ry(-6), V(.190, .200, -.060))); p.gun = gun_keys(p, t, (0, aim), (.16, c), (.70, c), (.95, aim)); p._sp = None; plant = lambda tt: Arm(V(-.190, .620 - (1.8 * ramp_lin(tt, .14, .80)), top + .035), frame((.05, .99, -.05), (.95, 0, .05)), V(-.7, -.6, .1), -30, -6)
    if .24 <= t <= .50: p.l = plant(t)
    elif t < .24: p.l = hand_keys(p, t, "l", (0, "guard"), (.05, "guard"), (.24, plant(.24)))
    else: p.l = hand_keys(p, t, "l", (.50, plant(.50)), (.66, Arm(V(-.340, .120, -.020), frame((-.1, .9, .1), (.6, 0, .8)), V(-.6, -.6, -.6), -10, 0, "chest")), (.92, "guard"))
    return p


def ramp_lin(t, a, b): return float(np.clip((t - a) / (b - a), 0, 1))


@clip("rappel", 1.4, True, gun="rifle", rope=True, hh=2.6, cen=(0, .05, 1.05))
def rappel(t, u):
    """Sliding down a rope: it runs straight down 0.23 m in front of the root, through both hands and between the boots. Rifle on the sling."""
    s = wave(u, 1, .1); d = wave(u, 1, .35, 2); p = Pose(); p.pelvis = V(.012 * s, -.120 + .008 * d, .060); p.hips = (4 * s, -6, 1.5 * s); p.chest = (2 * s, 3 + 1.2 * d, -1.0 * s); p.head = (-7 + 5 * s, 24 + 2 * d, 0); y = .230; p.spine = (.35, .70)
    p.feet = {"r": Foot(V(.075, .150 + .010 * d, .300), -12, -18, 14, 0, V(.5, 1, .2)), "l": Foot(V(-.060, .245 - .010 * d, .245), 14, -14, -12, 0, V(-.5, 1, .2))}
    p.r = palm_at("world", (.030, y - .012, 1.400 + .006 * d), (-.62, .50, .62), (.30, .10, .95), (.75, -.45, -1), 36, 22); p.l = palm_at("world", (-.030, y - .012, 1.690 + .006 * d), (.62, .50, .62), (-.30, .10, .95), (-.75, -.2, -1), 36, 22); return slung(p, (0, -.004 * d, 0), (3 * s, 2 * d, 0))


@clip("land", .7, gun="rifle", settle=.985, events=dict(touch=.033))
def land(t, u):
    """Off the rope or down a step: soak it up with the knees, gun comes up."""
    p = Pose(); q = poses("aim_rifle")[0]; f = q.feet; p.guard, p.elbow_l = q.guard, q.elbow_l; h = keys(t, (0, 14), (.05, 0), (1, 0)); a = lambda F, k: Foot(flat_foot(F.pos[0] * k, F.pos[1] * k, F.yaw, h).pos, F.yaw, -h, 0, h); p.feet = {"r": a(f["r"], 1.), "l": a(f["l"], 1.)}
    p.pelvis = keys(t, (0, V(0, -.030, -.055)), (.05, V(0, -.030, -.130)), (.17, V(0, -.070, -.370)), (.24, V(0, -.070, -.385)), (.46, V(0, -.010, -.150)), (.66, q.pelvis)); p.hips = keys(t, (0, (-28, 3, 0)), (.18, (-30, 30, 0)), (.26, (-30, 31, 0)), (.66, q.hips)); p.chest = keys(t, (0, (-18, 3, 0)), (.20, (-20, 42, 2)), (.28, (-20, 41, 2)), (.68, q.chest)); p.head = keys(t, (0, (-3, 18, 4)), (.10, (-3, 12, 4)), (.24, (-3, 22, 4)), (.66, q.head))
    p.bend = keys(t, (0, 0), (.38, 0), (.68, q.bend)); p._sp = None; low = lambda z, y: gun_in("chest", V(.062, .312, z), 32.5 + y, -24, -9); p.gun = gun_keys(p, t, (0, low(-.110, 4)), (.16, low(-.085, 8)), (.30, low(-.100, 4)), (.68, q.gun), src=q)
    e = keys(t, (.30, 1), (.64, 0)); r0, c0 = CLIPS["aim_rifle"]["guard"][1:3]; p.guard = A.guard_hand(r0 + (74 - r0) * e, c0 + (30 - c0) * e, pos=V(*R.RIFLE["grip_l"]) + V(0, .015 * e, .030)); p.elbow_l = q.elbow_l * (1 - e) + A.elbow_out(35 + 25 * bump(t, .03, .42)) * e; p.elbow_r = q.elbow_r * (1 - e) + V(np.sin(47 * D), -.25, -np.cos(47 * D)) * e; p._sp = None; return p


# ================================================================ working, helping, being down
@clip("handler_point", 1.5, gun="rifle", over="idle_rifle", events=dict(point=.40))
def handler_point(t, u, p):
    """Sends the dogs: a sharp throw of the left arm toward the target, held for a moment."""
    e = keys(t, (0, 0), (.18, -.35), (.40, 1.06), (.52, 1), (1.05, 1), (1.48, 0)); y0, l0, s0 = p.chest; p.chest = (y0 - 16 * e, l0 + 7 * e, s0 + 2 * e); p.hips = (p.hips[0] - 5 * e, p.hips[1] + 3 * e, p.hips[2]); p.pelvis = p.pelvis + V(0, .045 * e, -.022 * abs(e)); h = keys(t, (0, 0), (.24, 1), (1.05, 1), (1.45, 0)); p.head = tuple(np.array(p.head) * (1 - h) + np.array((2 + 0 * t, 2, 0)) * h); p._sp = None
    car = p.gun; g1 = ("chest", T(rz(38) @ rx(-46) @ ry(-10), V(.165, .195, -.150))); p.gun = gun_keys(p, t, (0, car), (.26, g1), (1.05, g1), (1.48, car), ahead=0); p._sp = None; wind = Arm(V(-.260, .150, .110), frame((.35, .55, .78), (.75, -.1, .5)), V(-.9, -.1, -.5), 8, 4, "chest"); sh = (A.spaces(p)["chest"] @ np.append(R.HEAD["upperarm_l"] - R.HEAD["spine_03"], 1))[:3]; d = R._n(V(.10, 1, -.03)); pt = Arm(sh + d * .585, rz(13) @ frame(d, (.28, 0, 1)), V(-.45, 0, -1), -42, -6)
    p.l = hand_keys(p, t, "l", (0, "guard"), (.04, "guard"), (.20, wind), (.40, pt), (.52, Arm(pt.pos - d * .010 + V(0, 0, .010), pt.rot, pt.elbow, -42, -6)), (1.05, pt), (1.42, "guard"), (1.5, "guard")); return p


@clip("sabotage", 2.4, True, gun="rifle", slung=True)
def sabotage(t, u):
    """Works on a panel at chest height, 0.50 m in front, with both hands; looks over the shoulder once per loop."""
    br = wave(u, 1); p = Pose(); p.feet = {"r": flat_foot(.150, -.060, -14), "l": flat_foot(-.120, .080, 6)}; g = cyc(u, (0, 0), (.50, 0), (.60, 1), (.74, 1), (.84, 0)); p.pelvis = V(.010 - .01 * g, .015, -.050 - .003 * br); p.hips = (-6 - 5 * g, 6, 0); p.chest = (-2 - 12 * g + 1.2 * noise(u, 51, 1, (2, 3)), 15 - 6 * g - br, 1.5 * noise(u, 52, 1, (2, 3))); p.head = (-1 - 58 * g + 2 * noise(u, 53), 17 - 11 * g, 0)
    a = wave(u, 1, 0, 6) * (1 - .8 * g); b = wave(u, 1, .1, 3) * (1 - .8 * g); p.r = palm_at("world", (.095, .465 + .008 * a, 1.305 + .018 * a), (-.35, .85, .25), (-.35, -.30, .85), (.75, -.4, -1), 24, 16); p.l = palm_at("world", (-.090, .470, 1.270 + .010 * b), (.42, .82, .20), (.35, -.25, .88), (-.75, -.3, -1), 14, 8); return slung(p, (0, -.010, 0))


@clip("use", 1.6, True, gun="rifle")
def use(t, u):
    """Left hand works a screen or switch 0.5 m in front at chest height, right hand keeps the gun."""
    br = wave(u, 1); tap = max(0, wave(u, 1, .08, 4)); p = Pose(); p.feet = {"r": flat_foot(.150, -.090, -22), "l": flat_foot(-.120, .095, 4)}; p.pelvis = V(0, .010, -.036 - .003 * br); p.hips = (-12, 4, 0); p.chest = (-15, 11 - 1.2 * br, 1); p.head = (-1 + 1.5 * noise(u, 61), 15, 0); p.gun = gun_in("chest", V(.105, .290, -.165 + .004 * br), 36, -36, -8); x = .035 * cyc(u, (0, 0), (.25, -1), (.5, .6), (.75, -.2)); z = .030 * cyc(u, (0, .5), (.25, 0), (.5, -1), (.75, .8))
    p.l = Arm(V(-.105 + x, .400 + .022 * tap, 1.250 + z), frame((.20, .93, .22), (.62, -.20, .75)), V(-.6, -.2, -1), -6, -2); return p


@clip("revive", 1.6, True, gun="rifle", slung=True, hh=1.6, cen=(0, .15, .60))
def revive(t, u):
    """Kneels over somebody lying 0.45 m in front and presses with both hands."""
    k = cyc(u, (0, 0), (.14, 1), (.34, .12), (.50, 0), (.64, 1), (.84, .12)); p = Pose(); p.feet = kneel(.145, -.350, -.250, .150); p.pelvis = V(.010, -.090 + .012 * k, -.480 - .010 * k); p.hips = (-4, 25 + 2 * k, 0); p.chest = (0 + 1.0 * noise(u, 71), 53 + 4.5 * k, 0); p.head = (2 * noise(u, 72, 1, (1, 2)), 44 + 2 * k, 0)
    z = .262 - .040 * k; p.r = palm_at("world", (.020, .425, z + .030), (-.30, .92, -.15), (-.90, -.30, .1), (.8, -.2, -.5), -18, -2); p.l = palm_at("world", (-.020, .430, z), (.30, .92, -.15), (.90, -.30, .1), (-.8, -.2, -.5), -18, -2); return on_back(p)


HELP = .60                                                       # distance between the two when one helps the other (root to root, face to face)


@clip("revive_helper", 1.6, True, gun="rifle", slung=True, hh=1.8, cen=(0, .15, .62))
def revive_helper(t, u):
    """Kneels in front of the friend who half sits 0.60 m ahead (clip revive_friend, same length, start both together): right hand presses on his chest, left hand holds his shoulder."""
    k = cyc(u, (0, 0), (.14, 1), (.34, .12), (.50, 0), (.64, 1), (.84, .12)); p = Pose(); p.feet = kneel(.150, -.330, -.200, .150); p.pelvis = V(.010, -.075 + .010 * k, -.470 - .006 * k); p.hips = (-3, 20 + 2 * k, 0); p.chest = (6 + 1.0 * noise(u, 71), 37 + 3.5 * k, 1); p.head = (2 + 2 * noise(u, 72, 1, (1, 2)), 31 + 2 * k, 0)
    p.r = palm_at("world", (.040, .500 + .012 * k, .505 - .006 * k), (-.35, .80, .48), (-.80, -.10, .60), (.9, -.3, -.6), -16, -4); p.l = palm_at("world", (-.185, .560, .655), (.35, .90, -.20), (.60, -.05, .80), (-.8, -.2, -.6), 16, 14); return on_back(p)


@clip("revive_friend", 1.6, True, gun="pistol", hh=1.8, cen=(.15, -.15, .45), views="q,front,left")
def revive_friend(t, u):
    """Half sits on the left hip, leans on the left hand, reaches out and holds on to the arm of the friend kneeling 0.60 m in front (clip revive_helper). The pistol lies in the lap."""
    k = cyc(u, (0, 0), (.14, 1), (.34, .12), (.50, 0), (.64, 1), (.84, .12)); br = noise(u, 91, 1, (1, 2)); p = Pose(); p.pelvis = V(.085, -.215, -.835); p.hips = (-34, 14, -30); p.chest = (-6 + .8 * br, 9 - 3.0 * k, -13 - 1.0 * k); p.head = (2 + 1.5 * noise(u, 92), -21 + 3 * noise(u, 93), -5); p.spine = (.34, .70)
    fr = flat_foot(.585, -.170, -42); p.feet = {"l": lying_foot((.545, -.500, .098), -108, -4, -76, 6, (1, .60, .03)), "r": Foot(fr.pos, -42, 0, 0, 0, V(.45, .55, 1))}
    p.l = Arm(V(-.330, -.190, .058), frame((-.55, .80, -.06), (.80, .55, .1)), V(-.75, -.75, .1), -26, -4); p.r = palm_at("world", (.215 + .004 * k, .315, .735 + .006 * k), (-.30, .72, .55), (-.62, .10, .78), (.85, -.45, -.75), 26, 16)
    p.gun_free = A.spaces(p)["hips"] @ T(rz(70) @ rx(0) @ ry(80), V(.085, .150, .020)); p._sp = None; return p


@clip("revive_rise", 1.4, gun="rifle", over="idle_rifle", hh=2.3, cen=(.10, -.10, .85), views="side,q,front")
def revive_rise(t, u, p):
    """Gets up after the help: from the first frame of revive_friend over the left knee to idle_rifle. The right hand lets go of the friend and takes the gun."""
    q = poses("revive_friend")[0]; f = dict(p.feet); c1, h1 = p.chest, p.hips
    p.chest = keys(t, (0, q.chest), (.30, (0, 24, -8)), (.60, (6, 36, -2)), (.92, (0, 20, 0)), (1.36, c1)); p.hips = keys(t, (0, q.hips), (.30, (-20, 20, -14)), (.60, (-6, 26, 0)), (.92, (-8, 11, 0)), (1.36, h1)); p.spine = tuple(keys(t, (0, V(*q.spine)), (.8, V(*p.spine)), (1.4, V(*p.spine))))
    p.head = keys(t, (0, q.head), (.34, (2, 8, -4)), (.62, (2, 14, 0)), (1.0, (4, 6, 0)), (1.36, p.head)); p.pelvis = keys(t, (0, q.pelvis), (.12, q.pelvis + V(-.004, .010, .008)), (.30, V(.050, -.190, -.690)), (.44, V(.028, -.150, -.480)), (.64, V(.010, -.100, -.430)), (.92, V(.004, -.030, -.130)), (1.18, p.pelvis + V(0, .008, -.010)), (1.36, p.pelvis))
    r = flat_foot(.180, .010, -18); r = Foot(r.pos, -18, 0, 0, 0, V(.30, 1, .3)); l = Foot(flat_foot(-.070, -.545, 4, 64).pos, 4, -64, 0, 60, V(-.15, 1, -.5)); w = Foot(f["r"].pos, f["r"].yaw, 0, 0, 0, V(.30, 1, .3))
    p.feet = {"r": foot_keys(t, (0, q.feet["r"]), (.05, q.feet["r"]), (.36, r), (1.02, r), (1.24, w), (1.4, w), lift=[0, .13, 0, .045, 0]), "l": foot_keys(t, (0, q.feet["l"]), (.08, q.feet["l"]), (.28, Foot(V(.230, -.570, .195), -50, -48, -30, 34, V(.70, 1, .40))), (.46, Foot(l.pos, l.yaw, l.pitch, 0, l.toe, V(-.05, 1, .45))), (.66, l), (1.06, Foot(f["l"].pos, f["l"].yaw, 0, 0, 0, V(-.15, 1, .2))), (1.4, Foot(f["l"].pos, f["l"].yaw, 0, 0, 0, V(-.15, 1, .2))), lift=[0, .03, .01, 0, .10, 0])}
    p._sp = None; idle = p.gun; lap = q.gun_free; p.gun = gun_keys(p, t, (0, ("world", lap)), (.34, ("hips", T(rz(60) @ rx(-10) @ ry(40), V(.120, .200, .060)))), (.62, ("chest", T(rz(48) @ rx(-30) @ ry(0), V(.130, .225, -.170)))), (1.0, ("chest", T(rz(44) @ rx(-34) @ ry(-6), V(.140, .215, -.120)))), (1.36, idle), ahead=0); p._sp = None
    push = q.l; p.r = hand_keys(p, t, "r", (0, q.r), (.22, q.r), (.58, "grip"), (1.4, "grip")); knee = Arm(V(-.130, .130, .640), frame((.30, .80, -.40), (.8, -.3, .3)), V(-1, -.2, .1), -4, 4); p.l = hand_keys(p, t, "l", (0, push), (.36, push), (.62, Arm(V(-.260, .080, .420), frame((-.10, .90, -.40), (.8, -.1, .5)), V(-1, -.3, -.2), -6, 4)), (1.08, "guard"), (1.4, "guard")); return p


def prone(p, u, pull=0.): return p


@clip("downed_idle", 2.6, True, gun="pistol", hh=2.0, cen=(0, -.35, .42), views="side,front,q")
def downed_idle(t, u):
    """Propped on the left forearm with the backup pistol up; the eyes are 0.55 m above the floor."""
    br = wave(u, 1); w = noise(u, 82, 1, (1, 2)); p = Pose(); p.pelvis = V(.020, -.360, -.822); p.hips = (-6, 74, 10); p.chest = (-4 + w, 46 - 1.8 * br, 7 + .8 * w); p.head = (1 - w, 5 + 1.5 * noise(u, 83), 4); p.spine = (.34, .70); down_legs(p, 0., 0.); down_left(p, V(-.255, .115, 0), 0.)
    p.gun = T(rz(.8 * noise(u, 84)) @ rx(1.5 + .8 * br + .6 * noise(u, 85)), V(.085, .560, .468 + .006 * br)); p.elbow_r = V(.8, -.1, -1); return p


def down_left(p, e, up):
    """Left forearm on the floor, elbow at e, turned inward."""
    d = R._n(V(.42, .90, .10)); w = e + V(0, 0, .034 + up) + d * A.L_FA; p.l = Arm(w, frame((.40, .91, -.02), (.88, -.40, .25)), V(-.35, -1, -.6), 18, 8)


def down_legs(p, r, l):
    """Trailing legs: r, l = how far each knee is drawn up (0..1)."""
    p.feet = {"r": lying_foot((.205 + .075 * r, -1.130 + .32 * r, .150 - .030 * r), 16 + 18 * r, -138 + 14 * r, 0, 8, (1.0 + .3 * r, .25, -.22 + .25 * r)), "l": lying_foot((-.115 - .06 * l, -1.180 + .28 * l, .150 - .030 * l), -16 - 18 * l, -140 + 14 * l, 0, 6, (-.3 - .7 * l, .2, -1 + .9 * l))}


CRAWL = .56


@clip("downed_crawl", 1.4, True, CRAWL, gun="pistol", hh=2.0, cen=(0, -.35, .42), views="side,front,q")
def downed_crawl(t, u):
    """Drags the body forward on the left forearm while the right leg pushes. Pull from 0 to 0.6 of the loop, reach forward after that."""
    d = .60; pull = u < d; surge = wave(u, .018, .42); w = wave(u, 1, .3); p = Pose(); p.pelvis = V(.020 + .012 * w, -.360 + surge, -.822 + .010 * wave(u, 1, .35)); p.hips = (-6 + 5 * wave(u, 1, .25), 74, 10 + 3 * w); p.chest = (-4 - 7 * wave(u, 1, .05), 47 + 3 * wave(u, 1, .8), 7 - 4 * wave(u, 1, .85)); p.head = (1, 7 + 2 * wave(u, 1, .2), 3); p.spine = (.34, .70)
    y0, y1 = .290, .290 - CRAWL * d; k = smooth((u - d) / (1 - d)); y = y0 - CRAWL * u if pull else _match(u, d, 1., y1, y0, -CRAWL, -CRAWL); down_left(p, V(-.255, y, 0), 0. if pull else .085 * np.sin(np.pi * k)); f0, f1 = .10, .62                       # right foot pushes between f0 and f1
    a = -.86; r = a - CRAWL * (u - f0) if f0 <= u <= f1 else _match(u if u > f1 else u + 1, f1, 1 + f0, a - CRAWL * (f1 - f0), a, -CRAWL, -CRAWL); up = 0 if f0 <= u <= f1 else .035 * np.sin(np.pi * (((u if u > f1 else u + 1) - f1) / (1 + f0 - f1))); kn = np.clip((r + 1.12) / .30, 0, 1); down_legs(p, 0, 0); p.feet["r"] = lying_foot((.230 + .05 * kn, r, .196 + up), -6 - 10 * kn, -84 - 14 * up / .035, 0, 58, (.9 + .4 * kn, .3, -.35 + .35 * kn)); p.feet["l"].pos = p.feet["l"].pos + V(.0, .020 * wave(u, 1, .5), 0)
    p.gun = T(rz(3 * w) @ rx(3 + 2 * wave(u, 1, .1)), V(.095, .555 + .020 * wave(u, 1, .4), .468 + .012 * wave(u, 1, .2))); p.elbow_r = V(.8, -.1, -1); return p


def _match(u, a, b, ya, yb, va, vb): h = b - a; return float(A._herm(ya, va * h, yb, vb * h, (u - a) / h))


CART = Gait(1.34, .61, .150, .090, foot_yaw=(8, 8), strike=((0, 12), (.12, 0), (.42, 0), (.60, -12), (.80, -36), (1, -64)), swing=((.26, .24, .252), (.60, .68, .150), (.86, .97, .126)), swing_pitch=((.07, -70), (.30, -44), (.58, -6), (.82, 11)))


@clip("push_cart", 30 / 30, True, 1.34, gun="rifle", slung=True, settle=.988, cart=True)
def push_cart(t, u):
    """Hands on a cart handle 1.02 m high and 0.50 m in front of the root."""
    p = gait_pose(u, CART, -.075, .015, .018, yaw=(0, 5.), lean=(12, 1.), lst=3., chest=(0, 3.), clean=(21, 1.2), head=(0, 6), fwd=-.105); h = lambda x, s: palm_at("world", (x, .500, 1.040), (-.06 * s, .72, -.42), (-.98 * s, 0, 0), (.9 * s, -.5, -.8), 38, 16)
    p.r, p.l = h(.200, 1), h(-.200, -1); return slung(p, (wave(u, .004, .3), .01, .02), (wave(u, 2, .1), 0, 0))

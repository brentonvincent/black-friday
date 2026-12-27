"""Black Friday - clips that only the character system (src/client/characters*.cpp) needs, beside the 44 of anim_clips.py. Same tools, same axes.
Writes data/anim/human_run.bfs (the skeleton again, so the file can be loaded by itself) and data/anim/human_run.bfa:
    ~/gen3d/.venv/bin/python -B art/characters/run_clips.py
Look at them without a graphics card:   ... art/characters/run_clips.py --sheet out.png [kick,slide]     Check numbers:  ... art/characters/run_clips.py --check
A clip here that has the name of one in human.bfa replaces it in the game.
"""
import os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); sys.path.insert(0, HERE)
import base_rig as R, anim_core as A, anim_clips as C, anim_build as B
from anim_core import V, Pose, Arm, Foot, Gait, flat_foot, keys, wave, noise, frame, T, gun_in, rx, ry, rz, hand_keys, T_keys, foot_keys, palm_at
from anim_clips import clip, poses, gait_pose, shoulder_gun, shield_pose, gun_keys

MINE = ["kick", "slide", "climb", "phone", "medkit", "place", "shield_bash", "cover", "go_down", "run_b", "thrust_rifle", "thrust_pistol", "thrust_knife", "fall_leg_r", "fall_leg_l", "fall_shield_r", "fall_shield_l", "tube_aim", "tube_low", "tube_load", "spin_aim", "spin_load", "place_tall", "stagger_shield"]
I = np.eye(3); GUARD = "guard"
CLOSE = ("chest", T(rz(40) @ rx(12) @ ry(-12), V(.125, .200, -.075)))            # gun held against the body, out of the way
LOW = ("chest", T(rz(24) @ rx(-46) @ ry(-8), V(.180, .170, -.175)))              # one hand holds it, muzzle down


@clip("kick", .9, gun="rifle", clear=True, over="aim_rifle", events=dict(hit=.34), hh=2.2)
def kick(t, u, p):
    """Front kick with the sole against a door about 0.95 m ahead: knee up, hips behind it, push, then he puts the foot down in front."""
    y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet); aim = p.gun
    p.chest = keys(t, (0, (y0, l0, s0)), (.12, (-12, 14, 0)), (.22, (4, 4, -2)), (.34, (10, -7, -3)), (.44, (8, -3, -2)), (.64, (-10, 18, 0)), (.90, (y0, l0 + 5, s0))); p.hips = keys(t, (0, h0), (.12, (-22, 9, 0)), (.22, (6, -9, -3)), (.34, (16, -21, -4)), (.44, (14, -17, -3)), (.64, (-2, 10, 0)), (.90, (-10, 7, 0)))
    p.pelvis = keys(t, (0, p.pelvis), (.12, V(-.050, .035, -.085)), (.22, V(-.075, .075, -.030)), (.34, V(-.070, .175, -.020)), (.44, V(-.065, .180, -.040)), (.64, V(-.010, .160, -.100)), (.90, V(0, .070, -.060))); p.head = keys(t, (0, p.head), (.2, (0, 6, 0)), (.36, (2, 8, 0)), (.6, (0, 12, 0)), (.9, p.head)); p._sp = None
    down = flat_foot(.130, .330, -14)
    p.feet = {"r": foot_keys(t, (0, f["r"]), (.07, Foot(flat_foot(.150, -.185, -34, 30).pos, -34, -30, 0, 30)), (.21, Foot(V(.120, .270, .560), -8, 12, 0, 0, V(.25, 1, .9))), (.335, Foot(V(.050, 1.010, .860), -4, 76, 0, 0, V(.2, .4, 1))), (.42, Foot(V(.052, 1.000, .845), -4, 74, 0, 0, V(.2, .4, 1))), (.53, Foot(V(.110, .640, .560), -8, 26, 0, 0, V(.25, 1, .9))), (.68, down), (.90, down), lift=0),
              "l": foot_keys(t, (0, f["l"]), (.10, f["l"]), (.16, flat_foot(-.115, .165, 10)), (.62, flat_foot(-.115, .165, 10)), (.90, flat_foot(-.115, .165, 10, 24)), lift=0)}
    p.gun = gun_keys(p, t, (0, aim), (.16, CLOSE), (.66, CLOSE), (.90, aim)); p.elbow_r = V(.55, -.45, -1); return p


@clip("slide", .8, gun="rifle", clear=True, over="aim_rifle", hh=1.6, cen=(0, .1, .55), views="side,q,front", post=C.fall_post(lambda t: 0. if t < .10 else 1.))
def slide(t, u, p):
    """Down on the right hip out of a run: left leg ahead with the heel on the floor, right leg folded under it, gun up."""
    k = keys(t, (0, 0), (.16, 1), (.8, 1)); j = (1 - u) * .4; sh = noise(u, 101, 1, (3, 5)) * j; p.pelvis = keys(t, (0, V(0, .02, -.16)), (.08, V(.02, -.06, -.46)), (.16, V(.045, -.165, -.800)), (.8, V(.045, -.150, -.800))) + V(0, 0, .004 * sh)
    p.hips = keys(t, (0, (-10, 6, 0)), (.16, (-32, -36, -10)), (.8, (-30, -33, -9))); p.chest = keys(t, (0, (-12, 10, 0)), (.16, (-20, -14, -3)), (.8, (-20, -9 + sh, -2))); p.head = keys(t, (0, (-3, 12, 4)), (.16, (-4, 0, 6)), (.8, (-4, 3, 6))); p.spine = (.36, .72); p._sp = None
    lead = Foot(V(-.120, .690, .115 + .003 * sh), 4, 24, 0, 0, V(-.15, .5, 1)); under = C.lying_foot((-.060, .255, .100), 66, -30, 62, 4, (1, .55, .12))
    p.feet = {"l": foot_keys(t, (0, flat_foot(-.110, .240, 4)), (.16, lead), (.8, Foot(lead.pos + V(0, -.030, 0), 4, 20, 0, 0, lead.knee)), lift=0), "r": foot_keys(t, (0, flat_foot(.140, -.200, -10, 40)), (.16, under), (.8, under), lift=0)}
    p.gun = shoulder_gun(p, 0, 1.5, 0); p.elbow_r = V(.75, -.35, -.8); return p


@clip("climb", .52, gun="rifle", clear=True, over="aim_rifle", events=dict(hand=.05, top=.33), hh=2.3, cen=(0, .1, .9))
def climb(t, u, p):
    """Up on something about a meter high. The game lifts the root to the top (there at .33 s) and then moves it ahead; the left hand presses down on the edge, the right knee comes first."""
    q = min(1., t / .345); edge = 1. - (q * q * (3 - 2 * q)); y0, l0, s0 = p.chest; f = dict(p.feet); aim = p.gun
    p.chest = keys(t, (0, (-6, 26, -4)), (.12, (4, 42, -10)), (.26, (4, 52, -8)), (.38, (-6, 42, 0)), (.52, (-16, 20, 2))); p.hips = keys(t, (0, (-10, 14, 0)), (.12, (0, 26, -8)), (.26, (0, 38, -8)), (.38, (-10, 26, 0)), (.52, (-24, 10, 0))); p.pelvis = keys(t, (0, V(0, -.020, -.120)), (.12, V(.02, -.020, -.030)), (.26, V(.01, -.060, -.240)), (.36, V(0, -.060, -.400)), (.52, V(0, .000, -.170))); p.head = keys(t, (0, (0, 2, 0)), (.2, (0, 24, 0)), (.38, (0, 18, 0)), (.52, (-3, 13, 8))); p._sp = None
    p.feet = {"r": foot_keys(t, (0, Foot(V(.130, -.080, .160), -8, -24, 0, 20)), (.12, Foot(V(.170, .110, .560), -14, 6, 0, 0, V(.4, 1, .8))), (.22, Foot(V(.170, .230, .500), -14, 4, 0, 0, V(.4, 1, .9))), (.31, flat_foot(.150, .160, -12)), (.52, flat_foot(.150, -.040, -18)), lift=0),
              "l": foot_keys(t, (0, Foot(V(-.110, -.160, .100), 4, -40, 0, 34)), (.16, Foot(V(-.110, -.260, .040), 4, -54, 0, 10)), (.30, Foot(V(-.120, -.260, .280), 4, -40, 0, 0)), (.42, Foot(V(-.120, .020, .230), 4, -4, 0, 0)), (.50, flat_foot(-.115, .165, 2)), (.52, flat_foot(-.115, .165, 2)), lift=0)}
    hand = Arm(V(-.215, .330 - .10 * q, edge + .045), frame((.10, .98, -.08), (.95, -.1, .05)), V(-.8, -.5, .1), -26, -6); away = Arm(V(-.300, .180, .020), frame((-.1, .9, .1), (.6, 0, .8)), V(-.7, -.5, -.6), -8, 0, "chest")
    p.gun = gun_keys(p, t, (0, CLOSE), (.34, CLOSE), (.52, aim)); p._sp = None; p.l = hand if t <= .155 else hand_keys(p, t, "l", (.155, hand), (.30, away), (.52, GUARD)); return p


@clip("phone", 1.0, gun="rifle", clear=True, over="aim_rifle", events=dict(up=.24, tap=.52), hh=1.9)
def phone(t, u, p):
    """Takes the phone in the left hand, looks at it and taps with the thumb. Between .30 and .74 s it can be held as long as needed."""
    e = keys(t, (0, 0), (.24, 1), (.78, 1), (1., 0)); y0, l0, s0 = p.chest; h0 = p.hips; aim = p.gun; tap = A.bump(t, .44, .56) + A.bump(t, .60, .70); p.chest = (y0 + 13 * e, l0 - 2 * e, s0 - 1 * e); p.hips = (h0[0] + 12 * e, h0[1] - 2 * e, 0); p.pelvis = p.pelvis + V(0, -.012, .026) * e; y, l, s = p.head; p.head = (y + 5 * e, l + 13 * e, s - 10 * e); p._sp = None
    p.gun = gun_keys(p, t, (0, aim), (.22, LOW), (.78, LOW), (1., aim)); p.elbow_r = V(.62, -.55, -1); n = frame((.08, .52, .85), (-.05, -.86, .52)); face = T(n, V(-.045, .335, .080)); bag = T(rz(20) @ rx(-60), V(-.190, .150, -.260)); p._sp = None
    p.prop = T_keys(p, t, (0, ("chest", bag)), (.08, ("chest", bag)), (.25, ("chest", face)), (.76, ("chest", face)), (.92, ("chest", bag)), (1., ("chest", bag))); p._sp = None
    hold = palm_at("prop", (-.006, -.010, -.006), (.93, .30, -.10), (-.30, .93, .10), (-.55, -.15, -1), 40, 4 + 16 * tap); p.l = hand_keys(p, t, "l", (0, GUARD), (.08, hold), (.90, hold), (1., GUARD)); return p


@clip("medkit", 2.0, gun="rifle", clear=True, over="aim_rifle", events=dict(press=.60), hh=1.9)
def medkit(t, u, p):
    """Presses the kit against the ribs with the left hand, twice; winces, breathes out."""
    e = keys(t, (0, 0), (.30, 1), (1.62, 1), (1.96, 0)); k = A.bump(t, .50, .95) + A.bump(t, 1.00, 1.50); y0, l0, s0 = p.chest; h0 = p.hips; aim = p.gun; p.chest = (y0 + 15 * e, l0 + (7 + 5 * k) * e, s0 + 3 * e); p.hips = (h0[0] + 12 * e, h0[1] + 2 * e, 0); p.pelvis = p.pelvis + V(0, -.010, -.030 - .018 * k) * e; y, l, s = p.head; p.head = (y + (6 - 4 * k) * e, l + (22 - 9 * k) * e, s - (10 - 3 * k) * e); p._sp = None
    p.gun = gun_keys(p, t, (0, aim), (.26, LOW), (1.62, LOW), (1.98, aim)); p.elbow_r = V(.62, -.55, -1); bag = T(rz(12), V(-.230, .040, -.400)); on = T(rz(6) @ rx(8), V(.015, .235 - .022 * k, -.075)); off = T(rz(8) @ rx(4), V(-.030, .300, -.080)); p._sp = None
    p.prop = T_keys(p, t, (0, ("chest", bag)), (.16, ("chest", bag)), (.44, ("chest", off)), (.60, ("chest", on)), (1.46, ("chest", on)), (1.62, ("chest", off)), (1.84, ("chest", bag)), (2., ("chest", bag))); p._sp = None
    hold = palm_at("prop", (0, 0, .004), (.12, .30, -1), (1, .05, .1), (-.75, -.30, -.6), 66, 26); p.l = hand_keys(p, t, "l", (0, GUARD), (.16, hold), (1.80, hold), (1.98, GUARD)); return p


@clip("place", .9, gun="rifle", clear=True, over="aim_rifle", events=dict(down=.55), hh=1.9, cen=(0, .15, .75))
def place(t, u, p):
    """Drops to one knee, sets something on the floor half a meter ahead with the left hand and comes up again."""
    e = keys(t, (0, 0), (.34, 1), (.60, 1), (.90, 0)); f = dict(p.feet); aim = p.gun; y0, l0, s0 = p.chest; h0 = p.hips; K = C.kneel(.150, -.330, -.150, .230); a, b = K["r"], K["l"]
    p.pelvis = p.pelvis * (1 - e) + V(-.010, .000, -.470) * e; p.hips = tuple(np.array(h0) * (1 - e) + np.array((-14, 28, 0)) * e); p.chest = tuple(np.array((y0, l0, s0)) * (1 - e) + np.array((-20, 58, -6)) * e); p.head = tuple(np.array(p.head) * (1 - e) + np.array((-4, 46, 0)) * e); p._sp = None
    p.feet = {"r": foot_keys(t, (0, f["r"]), (.08, f["r"]), (.32, a), (.62, a), (.86, f["r"]), (.9, f["r"]), lift=.03), "l": foot_keys(t, (0, f["l"]), (.10, f["l"]), (.30, b), (.64, b), (.86, f["l"]), (.9, f["l"]), lift=.04)}
    p.gun = gun_keys(p, t, (0, aim), (.24, ("chest", T(rz(34) @ rx(-20) @ ry(-10), V(.180, .150, -.150)))), (.64, ("chest", T(rz(34) @ rx(-20) @ ry(-10), V(.180, .150, -.150)))), (.90, aim)); p.elbow_r = V(.8, -.4, -.5); p._sp = None; bag = ("chest", T(rz(15), V(-.210, .090, -.360))); side = T(I, V(-.285, .290, .600)); mid = T(I, V(-.210, .545, .330)); spot = T(I, V(-.040, .560, .080)); up = T(I, V(-.150, .640, .400))
    p.prop = T_keys(p, t, (0, bag), (.10, bag), (.23, side), (.36, mid), (.53, spot), (.58, spot), (.72, up), (.90, up)); p._sp = None
    hold = palm_at("prop", (0, 0, .022), (.30, .35, -.88), (.92, -.25, .20), (-.75, -.25, .3), 44, 20); p.l = hand_keys(p, t, "l", (0, GUARD), (.12, hold), (.70, hold), (.88, GUARD), (.90, GUARD)); return p


@clip("shield_bash", .8, gun="pistol", over="shield_idle", shield=True, events=dict(hit=.34), hh=2.0)
def shield_bash(t, u, p):
    """Winds up behind the shield, then steps in and drives it forward with the whole body."""
    f = dict(p.feet); y0, l0, s0 = p.chest; h0 = p.hips; b = keys(t, (0, 0), (.17, -1), (.34, 1.7), (.42, 1.5), (.78, 0)); w = keys(t, (0, 0), (.17, 1), (.34, 0), (.8, 0)); h = keys(t, (0, 0), (.20, 0), (.34, 1), (.44, 1), (.78, 0))
    p.chest = (y0 - 16 * w + 9 * h, l0 - 6 * w + 9 * h, s0 - 3 * w); p.hips = (h0[0] - 10 * w + 14 * h, h0[1] - 3 * w + 5 * h, 0); p.pelvis = p.pelvis + V(0, -.075 * w + .190 * h, -.045 * w - .035 * h); p.head = (p.head[0] + 6 * w - 4 * h, p.head[1], 0); p._sp = None
    fwd = flat_foot(-.110, .400, 4); p.feet = {"r": Foot(flat_foot(.150, -.225, -34, 34 * h).pos, -34, -34 * h, 0, 34 * h), "l": foot_keys(t, (0, f["l"]), (.18, f["l"]), (.33, fwd), (.50, fwd), (.76, f["l"]), (.8, f["l"]), lift=.07)}
    return shield_pose(p, .345 + .055 * b * (1 if b < 0 else 1.55), -.215 + .050 * w + .020 * h, -.045 + .02 * h)


@clip("cover", 3.2, True, gun="rifle", clear=True, hh=1.95)
def cover(t, u):
    """Pressed against something: knees bent, shoulders drawn in, the gun upright and close to the chest."""
    br = wave(u, 1); p = Pose(); p.feet = {"r": flat_foot(.165, -.110, -30), "l": flat_foot(-.125, .110, 12)}; p.pelvis = V(.006 * noise(u, 111, 1, (1,)), -.010, -.105 - .004 * br); p.hips = (-12, 9, 0); p.chest = (-6 + noise(u, 113, .8), 15 - 1.8 * br, 1); p.head = (2 + 2 * noise(u, 116, 1, (1, 2)), 4, 0)
    p.clav_r = p.clav_l = (7 + 1.8 * br, 5); p.gun = gun_in("chest", V(.085, .190, -.130 + .005 * br), 24 + noise(u, 117), 57 + noise(u, 118, 1.2), -26); p.elbow_r = V(.42, -.35, -1); p.elbow_l = V(-.40, -.05, -1); return p


@clip("go_down", .8, gun="rifle", clear=True, over="aim_rifle", events=dict(knees=.26, floor=.60), hh=2.2, cen=(0, -.25, .85), views="side,q,front")
def go_down(t, u, p):
    """The legs give way: on both knees, then forward onto the left hand and forearm. Ends in the first frame of downed_idle."""
    q = poses("downed_idle")[0]; f = dict(p.feet); y0, l0, s0 = p.chest; h0 = p.hips; aim = p.gun; end = A.resolve(q, "l", q.l)
    p.chest = keys(t, (0, (y0, l0, s0)), (.10, (-12, 24, -4)), (.26, (-8, 34, -6)), (.46, (-4, 50, -4)), (.78, q.chest)); p.hips = keys(t, (0, h0), (.10, (-20, 14, 0)), (.26, (-12, 10, -3)), (.46, (-8, 40, 2)), (.62, (-6, 66, 8)), (.78, q.hips)); p.head = keys(t, (0, p.head), (.12, (0, 34, -4)), (.30, (0, 26, 0)), (.55, (0, 12, 2)), (.78, q.head)); p.spine = tuple(keys(t, (0, V(*p.spine)), (.8, V(*q.spine))))
    p.pelvis = keys(t, (0, p.pelvis), (.10, V(0, -.030, -.190)), (.26, V(.010, -.110, -.500)), (.36, V(.010, -.120, -.520)), (.50, V(.015, -.220, -.640)), (.64, V(.020, -.330, -.790)), (.78, q.pelvis)); p._sp = None
    kr, kl = Foot(flat_foot(.170, -.520, -8, 66).pos, -8, -66, 0, 60, V(.15, 1, -.5)), Foot(flat_foot(-.140, -.500, 8, 66).pos, 8, -66, 0, 60, V(-.15, 1, -.5))
    p.feet = {"r": foot_keys(t, (0, f["r"]), (.05, f["r"]), (.25, kr), (.42, kr), (.74, q.feet["r"]), (.8, q.feet["r"]), lift=[0, .05, 0, .02, 0]), "l": foot_keys(t, (0, f["l"]), (.08, f["l"]), (.27, kl), (.44, kl), (.76, q.feet["l"]), (.8, q.feet["l"]), lift=[0, .05, 0, .02, 0])}
    p.gun = gun_keys(p, t, (0, aim), (.16, ("chest", T(rz(20) @ rx(-20) @ ry(8), V(.190, .240, -.120)))), (.44, ("chest", T(rz(6) @ rx(24) @ ry(6), V(.230, .400, .020)))), (.76, ("world", q.gun)), (.8, ("world", q.gun))); p.elbow_r = keys(t, (0, V(.62, -.30, -1)), (.5, V(.8, -.2, -1)), (.8, q.elbow_r)); p._sp = None
    fall = Arm(V(-.330, .330, -.120), frame((-.10, .85, -.35), (.8, .0, .5)), V(-.8, -.3, -.6), -14, 0, "chest"); hand = Arm(V(-.200, .330, .060), frame((-.12, .98, -.05), (.95, .1, .05)), V(-.75, -.55, .3), -22, -4); p.l = hand_keys(p, t, "l", (0, GUARD), (.06, GUARD), (.24, fall), (.46, hand), (.56, hand), (.76, end), (.8, end)); return p


BACKRUN = Gait(2.15, .37, .355, .086, heading=180, foot_yaw=(9, 7), strike=((0, -34), (.16, -20), (.36, 0), (.78, 0), (.92, 6), (1, 12)), swing=((.20, .15, .190), (.48, .55, .270), (.80, .96, .200)), swing_pitch=((.20, 12), (.50, -14), (.82, -36)), toe_off=1., clear=.030)


@clip("run_b", 18 / 30, True, 2.15, gun="rifle", clear=True, heading=180, settle=.988)
def run_b(t, u):
    """Quick low steps backward, on the balls of the feet, the trunk still leaning toward the enemy."""
    mid = BACKRUN.duty / 2; p = gait_pose(u, BACKRUN, -.085, .024, .014, yaw=(-12, 6.), lean=(9, 1.4), lst=3.2, chest=(-8, 5.), clean=(13, 1.6), head=(0, 6), fwd=.055); p.gun = shoulder_gun(p, 12 + wave(u, 2, .1), -20 + wave(u, 1.8, mid + .1, 2), 0, aim=False); p.elbow_r = V(.62, -.30, -1); return p


# ---- the knife (Act::Melee): the point is in at .13 s, everything is over at .52 s. The clips run three times slower than the game plays them, so that the quick part has enough pictures ----
SLOW = 3.; HIT, STAY, GONE, HOME, OVER = .39, .54, .96, 1.29, 1.56            # in, stays in, the knife is put away, hand back on the gun, over
FLIP = np.diag([-1., 1., 1.])


def knife_arm(p, side, at, way, elbow, roll=-35., space="chest", clav=(0., 0.)):
    """Hand with the box cutter in it: `at` = middle of the palm, `way` = where the blade points. The left hand is the right one in a mirror."""
    f = FLIP if side == "l" else np.eye(3); fwd = R._n(f @ V(*way)); K = T(frame(fwd, V(0, 0, 1)) @ ry(roll), f @ V(*at)) @ A.inv(T(A.body(0, 13, 0), V(0, 0, 0))) @ A.inv(A.W_LOCAL)
    return Arm(f @ K[:3, 3], f @ K[:3, :3] @ f, V(*elbow), 34, 14, space, clav)


def stab_arm(p, side, aim=(0, 2.2, 1.36), reach=.985):
    """The arm at full length from where the shoulder is in this frame, toward a point straight ahead of him."""
    C_ = A.spaces(p)["chest"]; up, fw = (p.clav_r if side == "r" else p.clav_l); sh = (C_ @ np.append(A.HEAD[f"upperarm_{side}"] - A.HEAD["spine_03"], 1))[:3] + C_[:3, :3] @ V(0, .16 * np.sin(fw * A.D), .16 * np.sin(up * A.D)); d = R._n(V(*aim) - sh); hand = frame(d, V(0, 0, 1)) @ ry(-35. if side == "r" else 35.)
    a = knife_arm(p, side, (0, 0, 0), FLIP @ d if side == "l" else d, (.35 if side == "r" else -.35, -.3, -.9), space="world", clav=(up, fw)); a.pos = sh + d * (A.L_UA + A.L_FA) * reach; return a


def thrust(t, p, side):
    """Trunk and hips of the thrust: that shoulder goes far ahead, the whole upper body behind it."""
    s = 1 if side == "r" else -1; y0, l0, s0 = p.chest; h0 = p.hips; p.chest = keys(t, (0, (y0, l0, s0)), (.11, (y0 - 7 * s, l0 - 2, s0)), (HIT, (40 * s, 19, -5 * s)), (STAY, (43 * s, 20, -5 * s)), (GONE, (y0 + 8 * s, l0 + 2, s0)), (HOME, (y0, l0, s0)), (OVER, (y0, l0, s0)))
    p.hips = keys(t, (0, h0), (.11, (h0[0] - 4 * s, h0[1], 0)), (HIT, (12 * s, 11, 0)), (STAY, (13 * s, 11, 0)), (GONE, (h0[0] + 5 * s, h0[1] + 1, 0)), (HOME, h0), (OVER, h0)); p.pelvis = p.pelvis + keys(t, (0, V(0, 0, 0)), (.11, V(0, -.018, -.012)), (HIT, V(-.010 * s, .135, -.050)), (STAY, V(-.010 * s, .142, -.054)), (GONE, V(0, .030, -.012)), (HOME, V(0, 0, 0)), (OVER, V(0, 0, 0)))
    q = keys(t, (0, 0), (.20, 1), (.62, 1), (1.20, 0)); y, l, sd = p.head; p.head = (y * (1 - q), l * (1 - q) + 7 * q, sd * (1 - q)); c = keys(t, (0, 0), (.12, -.5), (HIT, 1), (STAY, 1), (GONE, 0), (OVER, 0)); setattr(p, "clav_" + side, tuple(np.array(getattr(p, "clav_" + side)) + np.array((2, 20)) * c)); p._sp = None; return p


@clip("thrust_rifle", OVER, gun="rifle", over="aim_rifle", events=dict(hit=HIT), hh=2.0, cen=(0, .25, .95), views="side,q,front")
def thrust_rifle(t, u, p):
    """His right hand leaves the gun and drives the knife straight ahead; the left hand swings the gun upright, out of its way."""
    aim = p.gun; thrust(t, p, "r"); up = rz(9) @ rx(74) @ ry(-24); port = ("chest", T(up, V(-.150, .385, .010) - up @ V(*R.RIFLE["grip_l"]))); p.gun = gun_keys(p, t, (0, aim), (HIT - .03, port), (.62, port), (1.32, aim), (OVER, aim)); p._sp = None
    back = knife_arm(p, "r", (.235, .100, -.120), (-.10, 1, .10), (.45, -.9, -.25)); hip = knife_arm(p, "r", (.230, .060, -.215), (.05, 1, -.35), (.50, -.8, -.45)); p.r = hand_keys(p, t, "r", (0, "grip"), (.13, back), (HIT, stab_arm(p, "r")), (STAY, stab_arm(p, "r")), (GONE, hip), (HOME, "grip"), (OVER, "grip")); return p


@clip("thrust_pistol", OVER, gun="pistol", over="aim_pistol", events=dict(hit=HIT), hh=2.0, cen=(0, .25, .95), views="side,q,front")
def thrust_pistol(t, u, p):
    """The left hand drives the knife straight ahead, the right one takes the pistol back to the ribs."""
    aim = p.gun; thrust(t, p, "l"); ribs = ("chest", T(rz(-4) @ rx(24) @ ry(10), V(.185, .215, -.090))); p.gun = gun_keys(p, t, (0, aim), (HIT - .03, ribs), (.62, ribs), (1.32, aim), (OVER, aim)); p.elbow_r = keys(t, (0, p.elbow_r), (HIT, V(.55, -.7, -.7)), (.7, V(.55, -.7, -.7)), (1.3, p.elbow_r)); p._sp = None
    back = knife_arm(p, "l", (.235, .100, -.120), (-.10, 1, .10), (-.45, -.9, -.25)); hip = knife_arm(p, "l", (.230, .060, -.215), (.05, 1, -.35), (-.50, -.8, -.45)); p.l = hand_keys(p, t, "l", (0, "pistol"), (.13, back), (HIT, stab_arm(p, "l")), (STAY, stab_arm(p, "l")), (GONE, hip), (HOME, "pistol"), (OVER, "pistol")); return p


@clip("thrust_knife", OVER, gun="pistol", over="aim_pistol", events=dict(hit=HIT), hh=2.0, cen=(0, .25, .95), views="side,q,front")
def thrust_knife(t, u, p):
    """With the box cutter in his hand already: the right hand itself, the left one stays up in front of him."""
    aim = p.gun; thrust(t, p, "r"); a = lambda x: A.resolve(p, "r", x); W = lambda x: T(x.rot, x.pos) @ A.W_LOCAL @ T(A.body(0, 13, 0), V(0, 0, 0)); back = knife_arm(p, "r", (.215, .140, -.040), (-.08, 1, .06), (.45, -.9, -.25)); K = lambda x: ("world", W(a(x)))
    p.gun = gun_keys(p, t, (0, aim), (.13, K(back)), (HIT, K(stab_arm(p, "r"))), (STAY, K(stab_arm(p, "r"))), (GONE, K(back)), (HOME, aim), (OVER, aim)); p.elbow_r = keys(t, (0, p.elbow_r), (HIT, V(.35, -.3, -.9)), (STAY, V(.35, -.3, -.9)), (1.0, V(.45, -.8, -.5)), (1.3, p.elbow_r)); p._sp = None
    guard = Arm(V(-.130, .270, .120), frame((.35, .45, .82), (-.55, .80, -.2)), V(-.6, -.2, -.8), 60, 30, "chest"); p.l = hand_keys(p, t, "l", (0, "pistol"), (.30, guard), (.70, guard), (HOME, "pistol"), (OVER, "pistol")); return p

# ---- a leg gives way (EState::Fallen): on the floor at .45 s, down until 1.35 s, on his feet again at 2.3 s. Those three times belong to the rules (FALL_DOWN_S, FALL_UP_AT_S, FALL_S in src/game/sim.h) ----
FALL = 2.3


def side(g): return 1 if g == "r" else -1


def give_way(t, p, s, bent=1.):
    """Trunk, head and legs: the hit leg is knocked from under him, he falls over it, tries to stand on it, it slips away, then he gets up over the good one. s = side of the hit leg (1 right, -1 left).
    bent = how far the trunk goes down (1 = on both hands, less = he hangs on his shield). Returns how much his arms shake under the load."""
    h, g = ("r", "l") if s > 0 else ("l", "r"); y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet); q0 = p.pelvis; e = keys(t, (0, 0), (.44, 0), (.52, 1), (1.30, 1), (1.6, .3), (2.0, .3), (2.3, 0)); u = t / FALL; sh = (noise(u, 201, 1, (17, 23)) + .6 * noise(u, 202, 1, (31,))) * e; b = bent
    p.pelvis = keys(t, (0, q0), (.06, q0 + V(.030 * s, .010, -.050)), (.13, V(.075 * s, .025, -.190)), (.20, V(.085 * s, .030, -.345)), (.29, V(.065 * s, .000, -.470)), (.44, V(.026 * s, -.110 * b, -.478)), (.56, V(.020 * s, -.150 * b, -.490)), (.80, V(-.020 * s, -.105 * b, -.450)), (.91, V(.040 * s, -.165 * b, -.496)), (1.16, V(-.004 * s, -.150 * b, -.478)), (1.36, V(-.030 * s, -.125 * b, -.462)), (1.60, V(-.050 * s, -.050, -.430)), (1.76, V(-.062 * s, -.010, -.330)), (1.97, V(-.066 * s, -.004, -.140)), (2.13, V(-.045 * s, -.004, -.075)), (2.3, q0))
    p.hips = keys(t, (0, h0), (.06, (h0[0] * .8, 5, 11 * s)), (.13, (h0[0] * .5, 12, 19 * s)), (.21, (-8, 22, 19 * s)), (.30, (-5, 38, 12 * s)), (.44, (-2, 64 * b, 6 * s)), (.56, (0, 70 * b, 8 * s)), (.80, (-3 * s, 57 * b, 1 * s)), (.91, (3 * s, 71 * b, 12 * s)), (1.16, (0, 66 * b, 6 * s)), (1.36, (0, 50 * b, 0)), (1.60, (-2, 24, -4 * s)), (1.78, (-6, 27, -7 * s)), (1.97, (-12, 17, -6 * s)), (2.13, (h0[0] * .8, 8, -3 * s)), (2.3, h0))
    p.chest = keys(t, (0, (y0, l0, s0)), (.06, (y0, l0 + 5, s0 + 10 * s)), (.13, (y0 * .6, 22, 17 * s)), (.21, (-6, 40, 15 * s)), (.31, (-4, 58, 8 * s)), (.45, (0, 80 * b, 3 * s)), (.56, (0, 85 * b, 6 * s)), (.80, (4 * s, 66 * b, -2 * s)), (.91, (0, 87 * b, 9 * s)), (1.16, (0, 80 * b, 4 * s)), (1.36, (0, 60 * b, 0)), (1.60, (-2, 41, -3 * s)), (1.78, (-4, 43, -5 * s)), (1.97, (-8, 28, -4 * s)), (2.13, (y0 * .8, 15, -1 * s)), (2.3, (y0, l0, s0)))
    p.chest = (p.chest[0] + .5 * sh, p.chest[1] + .7 * sh, p.chest[2] + .6 * sh); p.head = keys(t, (0, p.head), (.06, (-4 * s, -4, 12 * s)), (.15, (-10 * s, 26, 12 * s)), (.24, (-6 * s, 36, 8 * s)), (.35, (0, 42, 3 * s)), (.47, (0, 80 * b, 2 * s)), (.60, (0, 86 * b, 0)), (.79, (-6 * s, 46, -5 * s)), (.92, (6 * s, 92 * b, 7 * s)), (1.14, (4 * s, 82 * b, 3 * s)), (1.34, (-3 * s, 32, 0)), (1.60, (0, 12, 0)), (1.80, (0, 22, -2 * s)), (2.05, (0, 12, 0)), (2.3, p.head)); p._sp = None
    kn = lambda sd, y, yaw=8, up=66: Foot(flat_foot(.150 * sd, y, -yaw * sd, up).pos, -yaw * sd, -up, 0, 60, V(.15 * sd, 1, -.5)); o = side(g)
    drag, slip = C.lying_foot((.420 * s, -.735, .150), 26 * s, -136, 0, 8, (.80 * s, .30, -1)), C.lying_foot((.450 * s, -.770, .150), 30 * s, -138, 0, 8, (.80 * s, .30, -1)); pull = C.lying_foot((.270 * s, -.540, .170), -4 * s, -84, 0, 50, (.55 * s, .8, -.8)); set_ = Foot(flat_foot(.150 * o, .270, -6 * o).pos, -6 * o, 0, 0, 0, V(.10 * o, 1, .3))
    toe = lambda y, up: Foot(flat_foot(f[h].pos[0], y, f[h].yaw, up).pos, f[h].yaw, -up, 0, up, V(.12 * s, 1, -.1)); x, y = f[h].pos[:2]; feet = {}
    feet[h] = foot_keys(t, (0, f[h]), (.035, Foot(flat_foot(x, y, f[h].yaw, 26).pos, f[h].yaw, -26, 0, 26, V(-.25 * s, 1, 0))), (.13, Foot(V(x + .060 * s, y - .260, .240), f[h].yaw + 16 * s, -62, 0, 8, V(-.10 * s, 1, -.3))), (.27, kn(s, min(y - .28, -.470))), (.45, C.lying_foot((.290 * s, -.690, .165), 12 * s, -112, 0, 26, (.6 * s, .4, -1))), (.60, drag), (.80, pull), (.92, slip), (1.32, drag), (1.60, kn(s, -.460)), (1.74, kn(s, -.440)), (1.98, toe(-.330, 52)), (2.18, toe(y, 24)), (2.3, f[h]), lift=[0, 0, 0, .02, .02, .015, 0, .02, .03, .02, .03, .02, 0])
    feet[g] = foot_keys(t, (0, f[g]), (.15, f[g]), (.39, kn(-s, -.500)), (.48, kn(-s, -.540)), (1.16, kn(-s, -.540)), (1.52, set_), (1.90, set_), (2.12, f[g]), (2.3, f[g]), lift=[0, .05, 0, 0, .10, 0, .05, 0]); p.feet = feet
    return sh


def fall_leg(t, u, p, s):
    """With both hands free of anything but the gun: down on the left hand and on the fist that holds the gun."""
    aim = p.gun; sh = give_way(t, p, s); floor = T(rz(26) @ ry(-84), V(.255, .330, .058)); low = ("chest", T(rz(20) @ rx(10) @ ry(-10), V(.225, .190, -.190)))
    p.gun = gun_keys(p, t, (0, aim), (.10, ("chest", T(rz(16) @ rx(-8) @ ry(4), V(.165, .285, -.030)))), (.27, ("chest", T(rz(16) @ rx(6) @ ry(-40), V(.235, .400, .040)))), (.43, ("world", floor)), (1.30, ("world", floor)), (1.56, low), (1.88, low), (2.24, aim), (2.3, aim)); p.elbow_r = keys(t, (0, V(.62, -.30, -1)), (.30, V(.9, -.5, -.3)), (.45, V(.8, -.8, .1)), (1.3, V(.8, -.8, .1)), (1.6, V(.6, -.8, -.5)), (2.3, V(.62, -.30, -1))); p._sp = None
    fling = Arm(V(-.420, .280, .060), frame((-.35, .80, .30), (.6, 0, .8)), V(-.8, -.3, -.6), -16, 0, "chest"); reach = Arm(V(-.300, .420, .330), frame((-.10, .80, -.45), (.9, .1, .1)), V(-.9, -.4, -.1), -22, -4); palm = Arm(V(-.255, .345, .056 + .002 * sh), frame((-.16, .97, -.04), (.95, .14, .05)), V(-.85, -.75, .1), -20, -4)
    if s > 0: hold = palm; a = Arm(V(-.150, .165, .610), frame((.22, .86, -.42), (.85, -.25, .35)), V(-1, -.3, -.1), -8, 0); b = Arm(V(-.150, .140, .680), frame((.22, .80, -.50), (.85, -.25, .35)), V(-1, -.4, -.1), -8, 0)      # pushes himself up on the good knee
    else: hold = Arm(V(-.235, -.110, .330), frame((.30, -.20, -.90), (.45, .85, 0)), V(-1, -.1, .6), 22, 8); a = Arm(V(-.215, .060, .430), frame((.30, .62, -.72), (.80, .10, .50)), V(-1, -.4, -.1), 14, 6); b = Arm(V(-.205, .070, .560), frame((.30, .60, -.74), (.80, .10, .50)), V(-1, -.4, -.1), 14, 6)          # reaches for the hit thigh and holds it
    p.l = hand_keys(p, t, "l", (0, GUARD), (.04, GUARD), (.15, fling), (.30, reach), (.43, palm), (.94, palm), (1.10, hold), (1.27, hold), (1.56, a), (1.80, b), (2.16, GUARD), (2.3, GUARD)); return p


def fall_shield(t, u, p, s):
    """The shield opens to his left, its lower edge hits the floor, and he hangs on it like on a crutch: head and body are free for a shot. It brings him up again."""
    c0 = A.spaces(p)["prop"].copy(); g0 = p.gun.copy(); sh = give_way(t, p, s, .82)
    up = lambda x, y, z, yaw, lean, tip: T(rz(yaw) @ ry(tip) @ rx(lean), V(x, y, z)); stand = up(-.480, .230, .545, 74, 5, -7); down = up(-.505, .240, .530, 80, 7, -13)
    p.prop = T_keys(p, t, (0, c0), (.05, c0), (.17, up(-.360, .330, .900, 40, 10, -10)), (.34, up(-.470, .270, .600, 70, 6, -9)), (.45, stand), (.80, up(-.470, .240, .572, 72, 3, -5)), (.93, down), (1.30, stand), (1.62, up(-.430, .260, .610, 62, 4, -4)), (1.80, up(-.380, .270, .780, 44, 3, -2)), (2.08, up(-.150, .340, 1.030, 10, 2, 0)), (2.3, c0)); p._sp = None
    S_ = p.prop; R_ = S_[:3, :3]; p.l = Arm(S_[:3, 3] + R_ @ V(-.065, -.045, .010), R_ @ frame((.93, .05, .10), (.0, .25, 1)), V(-.8, -.6, -.4), 40, 26); p.l.elbow_space = "world"
    fist = T(rz(8) @ rx(6) @ ry(-22), V(.265, .345, .118)); low = ("chest", T(rz(10) @ rx(20) @ ry(-8), V(.235, .200, -.200)))
    p.gun = gun_keys(p, t, (0, ("world", g0)), (.12, ("chest", T(rz(6) @ rx(20) @ ry(10), V(.330, .260, .020)))), (.30, ("chest", T(rz(6) @ rx(20) @ ry(-40), V(.270, .400, .020)))), (.45, ("world", fist)), (1.28, ("world", fist)), (1.56, low), (1.88, low), (2.24, ("world", g0)), (2.3, ("world", g0)), ahead=0); p.elbow_r = keys(t, (0, V(.62, -.75, -1)), (.30, V(.9, -.5, -.3)), (.45, V(.9, -.7, .1)), (1.3, V(.9, -.7, .1)), (1.6, V(.6, -.8, -.5)), (2.3, V(.62, -.75, -1))); p._sp = None; return p


LEG = dict(events=dict(down=.45, up=1.35), hh=2.1, cen=(0, 0, .85), views="front,side,q")


@clip("fall_leg_r", FALL, gun="rifle", over="aim_rifle", **LEG)
def fall_leg_r(t, u, p): return fall_leg(t, u, p, 1)


@clip("fall_leg_l", FALL, gun="rifle", over="aim_rifle", **LEG)
def fall_leg_l(t, u, p): return fall_leg(t, u, p, -1)


@clip("fall_shield_r", FALL, gun="pistol", over="shield_idle", shield=True, **LEG)
def fall_shield_r(t, u, p): return fall_shield(t, u, p, 1)


@clip("fall_shield_l", FALL, gun="pistol", over="shield_idle", shield=True, **LEG)
def fall_shield_l(t, u, p): return fall_shield(t, u, p, -1)


@clip("stagger_shield", 1.0, gun="pistol", over="shield_idle", shield=True, events=dict(open=.18), hh=2.1, cen=(0, 0, .95), views="front,side,q")
def stagger_shield(t, u, p):
    """A blow tears the shield open to his left like a door and that side of him goes back with it: one step, he stands open with the pistol arm out for balance, then he gets behind it again."""
    c0 = A.spaces(p)["prop"].copy(); g0 = p.gun.copy(); y0, l0, s0 = p.chest; h0 = p.hips; f = dict(p.feet)
    p.chest = keys(t, (0, (y0, l0, s0)), (.09, (y0 + 22, -13, -7)), (.22, (y0 + 38, -7, -10)), (.42, (y0 + 30, 17, -7)), (.62, (y0 + 14, 20, -3)), (.86, (y0 - 2, l0 + 2, s0)), (1, (y0, l0, s0))); p.hips = keys(t, (0, h0), (.11, (h0[0] + 14, -8, -3)), (.28, (h0[0] + 34, 2, -4)), (.50, (h0[0] + 28, 13, -2)), (.72, (h0[0] + 10, 12, 0)), (.92, h0), (1, h0))
    p.pelvis = p.pelvis + keys(t, (0, V(0, 0, 0)), (.11, V(-.020, -.080, -.015)), (.28, V(-.035, -.170, -.085)), (.46, V(-.030, -.165, -.125)), (.70, V(-.012, -.070, -.050)), (.92, V(0, 0, 0)), (1, V(0, 0, 0))); p.head = keys(t, (0, p.head), (.08, (15, -9, -8)), (.18, (10, 20, -5)), (.40, (4, 24, -4)), (.64, (0, 13, -2)), (.9, p.head), (1, p.head)); p._sp = None
    back = flat_foot(-.235, -.455, 40); p.feet = {"l": foot_keys(t, (0, f["l"]), (.05, f["l"]), (.25, back), (.56, back), (.84, f["l"]), (1, f["l"]), lift=.10), "r": Foot(f["r"].pos + V(0, 0, 0), f["r"].yaw, keys(t, (.05, 0), (.17, 15), (.32, 0)), 0, 0)}; a = p.feet["r"]; a.pos = a.pos + (V(0, 0, 0) if a.pitch <= 0 else V(0, -A.HEEL_BACK, -A.SOLE) - rx(a.pitch) @ V(0, -A.HEEL_BACK, -A.SOLE)); p._sp = None
    up = lambda x, y, z, yaw, lean, tip: T(rz(yaw) @ ry(tip) @ rx(lean), V(x, y, z))
    p.prop = T_keys(p, t, (0, c0), (.035, up(c0[0, 3] - .015, c0[1, 3] - .045, c0[2, 3] + .010, 8, 5, -3)), (.11, up(-.355, .285, 1.150, 48, -4, 8)), (.20, up(-.545, .020, 1.175, 92, -9, 13)), (.31, up(-.590, -.085, 1.130, 106, -5, 8)), (.46, up(-.560, -.030, 1.060, 98, 3, -4)), (.60, up(-.455, .130, 1.055, 70, 6, -7)), (.75, up(-.240, .300, 1.110, 30, 4, -4)), (.90, c0), (1, c0)); p._sp = None
    S_ = p.prop; R_ = S_[:3, :3]; p.l = Arm(S_[:3, 3] + R_ @ V(-.065, -.045, .010), R_ @ frame((.93, .05, .10), (.0, .25, 1)), R_ @ keys(t, (0, V(-1, -.35, -.62)), (.13, V(-.7, -1.1, -.55)), (.62, V(-.7, -1.1, -.55)), (.90, V(-1, -.35, -.62)), (1, V(-1, -.35, -.62))), 40, 26); p.l.elbow_space = "world"
    p.gun = gun_keys(p, t, (0, ("world", g0)), (.12, ("chest", T(rz(-30) @ rx(26) @ ry(18), V(.355, .235, .035)))), (.30, ("chest", T(rz(-40) @ rx(4) @ ry(14), V(.365, .205, -.075)))), (.52, ("chest", T(rz(-26) @ rx(-14) @ ry(6), V(.315, .225, -.080)))), (.86, ("world", g0)), (1, ("world", g0)), ahead=0); p.elbow_r = keys(t, (0, V(.62, -.75, -1)), (.2, V(.8, -.7, -.7)), (.5, V(.8, -.7, -.7)), (.86, V(.62, -.75, -1)), (1, V(.62, -.75, -1))); p._sp = None; return p


# ---- the two launchers: the tube lies on the right shoulder, his head is on its left. Made with the bazooka; the game brings pad, eye and hands to the sockets of either one ----
EYE, PAD, BAR, SEAT, MOUTH = V(-.115, -.230, .205), V(0, -.300, .021), V(0, .205, .012), V(0, .200, .122), V(0, .402, .122)         # iron_eye, stock, grip_l, rocket, muzzle of wpn_bazooka in the axes of the clips
SHOULDER = V(.150, .010, .212)                                               # where the pad lies, from the chest joint


def bar_hand(space="gun", at=BAR, swing=24., lift=16., elbow=(-.62, -.12, -1)):
    """A fist round an upright bar, the forearm from behind and below."""
    s, l = swing * A.D, lift * A.D; return palm_at(space, at, (np.sin(s) * np.cos(l), np.cos(s) * np.cos(l), np.sin(l)), (0, -np.sin(l), np.cos(l)), elbow, 66, 34)


def tube_eye(p, yaw=0., pitch=0., roll=0.): Rg = rz(yaw) @ rx(pitch) @ ry(roll); return T(Rg, (A.spaces(p)["head"] @ np.append(C.EYE_R, 1))[:3] - Rg @ EYE)      # his right eye looks through the sight
def tube_on(yaw=0., pitch=0., roll=0., off=(0, 0, 0)): Rg = rz(yaw) @ rx(pitch) @ ry(roll); return ("chest", T(Rg, SHOULDER + V(*off) - Rg @ PAD))                # the pad lies on his shoulder, wherever that goes


@clip("tube_aim", 3.0, True, gun="tube", exact=True)
def tube_aim(t, u):
    """Standing square behind it, the shoulder pushed up under the tube, both elbows below their hands."""
    br = wave(u, 1) - 1; p = Pose(); p.feet = {"r": flat_foot(.150, -.180, -34), "l": flat_foot(-.120, .165, 3)}; p.pelvis = V(-.012 + .003 * noise(u, 21, 1, (1,)), .004, -.060 - .002 * br); p.hips = (-24, 3, -2); p.chest = (-15 + .5 * noise(u, 22), 6 - .7 * br, -5); p.head = (0, 9 - .3 * br, 4)
    p.clav_r = (15 + .8 * br, 3); p.clav_l = (2 + .8 * br, 9); p.elbow_r = V(.60, -.10, -1); p.gun = tube_eye(p, .25 * noise(u, 23), .3 * br + .25 * noise(u, 24)); p.l = bar_hand(); return p


@clip("tube_low", 4.0, True, gun="tube")
def tube_low(t, u):
    """Carried on the way: before his belly, the mouth ahead to the left and a little down, the left hand on the bar. Found by a search: wrists straight, both hands reach, clear of the vest."""
    br = wave(u, 1, .0, 1); sh = noise(u, 3, 1, (1, 2)); p = Pose(); p.feet = C.stance_r(); p.pelvis = V(.010 + .010 * noise(u, 1, 1, (1,)), -.005, -.032 - .003 * br); p.hips = (-12 + 1.2 * sh, 3, 0); p.chest = (-6 + 1.2 * sh, 7 - 1.2 * br, 4); p.head = (2 + 3 * noise(u, 25, 1, (1, 2)), 3 + noise(u, 26, 1, (1, 2)), 0)
    p.clav_r = (1.4 * br, -4); p.clav_l = (1.4 * br, 6); Rg = rz(25.5 + noise(u, 27)) @ rx(-10.4 + 1.2 * noise(u, 28)) @ ry(12.8); p.gun = ("chest", T(Rg, V(.121, .281, -.199 + .004 * br))); p.elbow_r = V(.964, -.52, -.8); p.l = bar_hand(swing=53.6, lift=6.1, elbow=(-1.2, .386, -1)); return p


def rocket_hand(space, at, elbow=(-.7, -.1, -1)):
    """Fingers round the rocket from the left, its nose ahead: the thumb on top."""
    return palm_at(space, V(*at) + V(-.030, 0, -.012), (.62, .52, -.58), (.10, .55, .83), elbow, 34, 22)


@clip("tube_load", 2.4, gun="tube", over="tube_aim", held=[(1.00, 1.56, "rocket")], events=dict(mag_out=.42, mag_new=1.00, mag_in=1.52, bolt=1.86))
def tube_load(t, u, p):
    """The tube comes off the shoulder and lies under his right arm, the mouth up in front of his chest. The left hand goes behind his hip for the next one, leads it to the mouth, pushes it in and slaps after it."""
    e = keys(t, (0, 0), (.36, 1), (1.93, 1), (2.34, 0)); look_ = keys(t, (.05, 0), (.36, 1), (.70, .55), (1.05, 1.1), (1.55, 1.0), (1.95, .5), (2.3, 0)); push = A.bump(t, 1.40, 1.62); slap = A.bump(t, 1.76, 1.95)
    y, l, s = p.chest; p.chest = (y + 4 * e - 2 * push, l + 7 * e + 2 * push, s + 5 * e); y, l, s = p.head; p.head = (y + 8 * look_, l + 14 * look_, s - 4 * e); p.pelvis = p.pelvis + V(0, -.010 * e, -.012 * e); p.clav_r = (p.clav_r[0] * (1 - e), p.clav_r[1]); p._sp = None
    aim = p.gun; off = ("chest", T(rz(27) @ rx(15) @ ry(0), V(.262, .285, .075))); work = ("chest", T(rz(36) @ rx(31), V(.222, .272, -.100)))
    G = gun_keys(p, t, (0, aim), (.18, off), (.40, work), (1.90, work), (2.12, off), (2.36, aim)); p.gun = T(G[:3, :3] @ rx(-3 * push - 2 * slap), G[:3, 3] + V(0, 0, -.018 * push - .010 * slap)); p._sp = None
    I = np.eye(3); inn = ("gun", T(I, SEAT)); mouth = ("gun", T(I, SEAT + V(0, .47, 0))); over_ = ("gun", T(rx(6) @ rz(6), SEAT + V(-.03, .53, .03))); hip = ("chest", T(rz(150) @ rx(-52), V(-.265, .020, -.300))); way = ("chest", T(rz(60) @ rx(20), V(-.260, .330, -.120)))
    p.prop = T_keys(p, t, (0, inn), (.42, inn), (.80, hip), (1.00, hip), (1.16, way), (1.32, over_), (1.40, mouth), (1.52, inn), (2.4, inn)); p._sp = None
    bar = bar_hand(); carry = rocket_hand("prop", (0, -.05, .037)); palm = rocket_hand("gun", MOUTH + V(0, .10, .0)); reach = rocket_hand("chest", (-.27, .02, -.26), (-1, -.5, -.3)); touch = palm_at("gun", MOUTH + V(-.055, -.02, .02), (.45, .75, .45), (-.1, -.5, .85), (-.6, 0, -1), 14, 8)
    p.l = hand_keys(p, t, "l", (0, bar), (.10, bar), (.40, bar), (.56, rocket_hand("chest", (-.30, .18, -.20))), (.82, reach), (.98, reach), (1.06, carry), (1.40, carry), (1.47, palm), (1.55, palm), (1.68, touch), (1.86, touch), (1.94, touch), (2.16, bar), (2.4, bar)); return p


# ---- Spin Cycle: a washing machine's motor with six barrels, carried low before the right hip, the left hand from above round the handle of the iron on top ----
IRON, TUB = V(-.004, .188, .231), V(0, .149, .014)                           # grip_l and box of wpn_minigun in the axes of the clips


def iron_hand(space="gun", at=IRON, turn=22.8, drop=7., elbow=(-1.32, -.08, -1)):
    """A fist from above round a bar that lies along the gun: the forearm from the left, the fingers over its right side, the thumb around its left one. turn: how far the knuckles point ahead."""
    s, d = turn * A.D, drop * A.D; return palm_at(space, at, (np.cos(s) * np.cos(d), np.sin(s) * np.cos(d), -np.sin(d)), (np.sin(s), -np.cos(s), 0), elbow, 70, 36)


def spin_body(t, u, k=1.):
    """He leans back against the weight, feet wide apart."""
    br = wave(u, 1) - 1; p = Pose(); p.feet = {"r": flat_foot(.180, -.200, -36), "l": flat_foot(-.150, .190, 5)}; p.pelvis = V(-.004 + .004 * noise(u, 41, 1, (1,)), -.012, -.074 - .003 * br); p.hips = (-6, 1, 0); p.chest = (-21.4 + .5 * noise(u, 42), 3 - .8 * br, 3); p.head = (0 + noise(u, 43, .8, (1, 2)), 4, 0); p.clav_r = (-2 + .5 * br, 0); p.clav_l = (3 + .5 * br, 8); return p


@clip("spin_aim", 3.0, True, gun="spin", exact=True)
def spin_aim(t, u):
    """Low before the right hip, the barrels level."""
    p = spin_body(t, u); p.gun = ("chest", T(rz(27.3 + .3 * noise(u, 44)) @ rx(-3 + .4 * noise(u, 45)) @ ry(-2.2), V(.162, .286, -.267))); p.elbow_r = V(.375, -.471, -.8); p.l = iron_hand(); return p


def tub_hand(space, at, elbow=(-.75, -.2, -1)):
    """The palm on the left side of the tub, the fingers under its floor."""
    return palm_at(space, V(*at) + V(-.092, .004, -.088), (.42, .86, -.28), (-.42, -.10, .90), elbow, 40, 24)


@clip("spin_load", 2.4, gun="spin", over="spin_aim", held=[(.40, 1.54, "tub")], events=dict(mag_out=.42, mag_new=1.00, mag_in=1.52, bolt=1.86))
def spin_load(t, u, p):
    """The right arm alone clamps the machine against his hip and turns it toward the left hand. That one leaves the handle, pulls the empty tub off to the left, takes a full one from behind his hip, pushes it in from the left and slaps on it twice."""
    e = keys(t, (0, 0), (.32, 1), (1.95, 1), (2.36, 0)); look_ = keys(t, (.05, 0), (.34, 1), (.70, .6), (1.05, 1.1), (1.55, 1.05), (1.95, .6), (2.3, 0)); tug = A.bump(t, .36, .56); push = A.bump(t, 1.42, 1.62); s1 = A.bump(t, 1.63, 1.75); s2 = A.bump(t, 1.80, 1.93)
    y, l, s = p.chest; p.chest = (y + 6 * e + 2 * tug - 2.5 * push - 1.2 * (s1 + s2), l + 8 * e, s - 2 * e); y, l, s = p.head; p.head = (y + 14 * look_, l + 18 * look_, s - 4 * e); p.pelvis = p.pelvis + V(0, -.004 * e, -.016 * e); p._sp = None
    aim = p.gun; work = ("chest", T(rz(37) @ rx(5) @ ry(6), V(.180, .275, -.200))); G = gun_keys(p, t, (0, aim), (.34, work), (1.94, work), (2.36, aim)); p.gun = T(G[:3, :3] @ rz(2.2 * tug - 2.6 * push - 1.6 * (s1 + s2)), G[:3, 3] + G[:3, :3] @ V(-.012 * tug + .016 * push + .007 * (s1 + s2), 0, 0)); p._sp = None
    I = np.eye(3); inn, free = ("gun", T(I, TUB)), ("gun", T(I, TUB + V(-.018, 0, 0))); away = ("gun", T(ry(9) @ rx(-5), TUB + V(-.110, .050, -.100))); side = ("chest", T(rz(22) @ rx(-8), V(-.240, .285, -.285))); hip = ("chest", T(rz(14) @ rx(-10), V(-.285, .035, -.315))); near_ = ("gun", T(ry(5) @ rx(-3), TUB + V(-.095, .040, -.050)))
    p.prop = T_keys(p, t, (0, inn), (.40, inn), (.45, free), (.58, away), (.76, side), (.96, hip), (1.04, hip), (1.22, side), (1.38, near_), (1.47, free), (1.52, inn), (2.4, inn)); p._sp = None
    iron = iron_hand(); tub = tub_hand("prop", (0, 0, 0)); on = tub_hand("gun", TUB); slap = palm_at("gun", TUB + V(-.088, .000, -.062), (.30, .92, .10), (-.15, -.05, .98), (-.75, -.2, -1), 10, 6); out = palm_at("gun", TUB + V(-.175, -.010, -.050), (.36, .90, .10), (-.15, -.05, .98), (-.75, -.2, -1), 14, 8)
    p.l = hand_keys(p, t, "l", (0, iron), (.07, iron), (.31, on), (.40, on), (.45, tub), (1.50, tub), (1.55, on), (1.62, out), (1.69, slap), (1.77, out), (1.865, slap), (1.94, out), (2.17, iron), (2.4, iron)); return p


@clip("place_tall", .9, gun="rifle", clear=True, over="aim_rifle", events=dict(down=.55), hh=1.9, cen=(0, .15, .75))
def place_tall(t, u, p):
    """The folded sentry gun hangs from his left hand by its handle, .74 m above its feet. He takes one step and sets it down on them, bowing, not kneeling."""
    e = keys(t, (0, 0), (.20, .30), (.38, .85), (.53, 1), (.60, .92), (.90, 0)); w = keys(t, (0, 0), (.16, 1), (.56, 1), (.72, .2), (.90, 0)); f = dict(p.feet); aim = p.gun; y0, l0, s0 = p.chest; h0 = p.hips
    p.pelvis = p.pelvis + V(-.020 * e, .150 * e, -.150 * e); p.hips = tuple(np.array(h0) * (1 - e) + np.array((-20, 16, -5)) * e); p.chest = tuple(np.array((y0, l0, s0)) * (1 - e) + np.array((-34, 40, -9)) * e + np.array((0, -2, 5)) * w * (1 - e)); p.head = tuple(np.array(p.head) * (1 - e) + np.array((6, 34, 0)) * e); p.clav_l = (0, -7 * w); p._sp = None
    step = flat_foot(-.150, .420, 6); p.feet = {"r": Foot(flat_foot(.150, -.235, -30, 24 * e).pos, -30, -24 * e, 0, 24 * e), "l": foot_keys(t, (0, f["l"]), (.22, f["l"]), (.42, step), (.62, step), (.86, f["l"]), (.9, f["l"]), lift=.06)}
    low = ("chest", T(rz(34) @ rx(-20) @ ry(-10), V(.180, .150, -.150))); p.gun = gun_keys(p, t, (0, aim), (.20, low), (.66, low), (.90, aim)); p.elbow_r = V(.8, -.4, -.5); p._sp = None
    I = np.eye(3); bag = T(rz(24), V(-.395, -.060, .840)); hang = T(rz(6) @ rx(2), V(-.330, .290, .865)); swing = T(rx(-5), V(-.250, .560, .835)); spot = T(I, V(-.140, .665, .738)); off = T(I, V(-.200, .560, .900))
    p.prop = T_keys(p, t, (0, bag), (.05, bag), (.18, hang), (.22, hang), (.42, swing), (.53, spot), (.60, spot), (.74, off), (.90, off)); p._sp = None
    hold = palm_at("prop", (0, 0, 0), (.16, .10, -1), (.05, 1, .10), (-.8, -.35, -.2), 66, 30); p.l = hand_keys(p, t, "l", (0, GUARD), (.13, hold), (.60, hold), (.86, GUARD), (.90, GUARD)); return p


def build(out):
    F = [B.pack(n) for n in MINE]; first = 0; path = os.path.join(out, "human_run.bfa"); shutil.copyfile(os.path.join(out, "human.bfs"), os.path.join(out, "human_run.bfs.tmp")); os.replace(os.path.join(out, "human_run.bfs.tmp"), os.path.join(out, "human_run.bfs"))
    with open(path + ".tmp", "wb") as f:
        f.write(struct.pack("<III", 0x31414642, len(MINE), len(R.NAMES)))
        for n, x in zip(MINE, F): c = C.CLIPS[n]; f.write(n.encode().ljust(32, b"\0") + struct.pack("<IfIIf", len(x), C.FPS, 2 if c["add"] else 1 if c["loop"] else 0, first, c["stride"])); first += len(x)
        for x in F: f.write(x.tobytes())
    os.replace(path + ".tmp", path); print(f"{path}: {len(MINE)} clips, {first} frames, {os.path.getsize(path) / 1e6:.2f} MB")


if __name__ == "__main__":
    a = sys.argv[1:]; names = [x for x in a if not x.startswith("--") and not x.endswith(".png")]; names = names[0].split(",") if names else MINE
    if "--check" in a:
        import anim_check as K
        for n in names: c = C.CLIPS[n]; print(f"{n:12s}", "  ".join(f"{k} {v}" for k, v in K.check(n, C.frames(n), c, c["stride"], c["loop"]).items()))
    elif "--sheet" in a:
        view = os.path.join(HERE, "anim_view.py"); sys.argv = [view, next(x for x in a if x.endswith(".png")), ",".join(names), "--n", "10"]; exec(compile(open(view).read(), view, "exec"), {"__name__": "__main__", "__file__": view})
    else: build(os.path.join(ROOT, "data", "anim"))

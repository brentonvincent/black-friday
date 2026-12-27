"""Black Friday - skeleton of the robot dog ("asset recovery unit"). Plain numpy, usable inside and outside Blender. Same axis rules as dog_rig.py:
Blender space, Z up, faces +Y, right side +X; local Y runs along the bone, local X points right, so +X rotation = nose up / leg forward.

Fore legs have two segments with a passive paw, hind legs three (thigh, shank, cannon) like an animal. Every hydraulic cylinder is a pair of bones:
cyl_* sits on the upper part and points at the rod's pin, rod_* sits on the lower part and points back at the cylinder's pin, so the rod slides in and out.
gun_yaw turns and gun_pitch tilts the weapon cradle; socket `gun` rides on gun_pitch (weapon origin = its pistol grip, forward = gun forward)."""
import numpy as np
from dog_rig import frame, _build

SIDES = ("l", "r")
J = {
    "root": (0, 0, 0), "body": (0, -.020, .600), "body_end": (0, .180, .600), "rear": (0, -.070, .600), "rear_end": (0, .060, .600),
    "neck": (0, .330, .632), "head": (0, .418, .668), "head_end": (0, .580, .668),
    "gun_yaw": (0, .020, .742), "gun_yaw_end": (0, .150, .742), "gun_pitch": (0, .020, .842), "gun_pitch_end": (0, .150, .842),
    "antenna_01": (-.098, -.330, .705), "antenna_02": (-.104, -.372, .860), "antenna_end": (-.110, -.420, 1.030),
    # fore leg
    "hip_f": (.120, .245, .600), "hip_f_end": (.120, .345, .600), "thigh_f": (.196, .245, .600), "shank_f": (.204, .128, .372), "foot_f": (.206, .240, .062), "foot_f_end": (.206, .300, .018),
    # hind leg
    "hip_r": (.112, -.330, .600), "hip_r_end": (.112, -.230, .600), "thigh_r": (.184, -.330, .600), "shank_r": (.196, -.214, .404), "meta_r": (.200, -.418, .236), "foot_r": (.202, -.352, .062), "foot_r_end": (.202, -.292, .018),
}
# cylinder pins: (upper bone, point on it, lower bone, point on it), right side, rest pose
PINS = {"f": ("thigh_f", (.232, .262, .520), "shank_f", (.232, .082, .392)), "r": ("thigh_r", (.222, -.372, .545), "shank_r", (.224, -.262, .442 - .004)), "r2": ("shank_r", (.226, -.238, .352), "meta_r", (.226, -.462, .262))}
PINS["r"] = ("thigh_r", (.222, -.366, .556), "shank_r", (.224, -.250, .428))

_B = [("root", None, "root", None), ("body", "root", "body", "body_end"), ("rear", "body", "rear", "rear_end"), ("neck", "body", "neck", "head"), ("head", "neck", "head", "head_end"),
      ("gun_yaw", "body", "gun_yaw", "gun_yaw_end"), ("gun_pitch", "gun_yaw", "gun_pitch", "gun_pitch_end"), ("antenna_01", "rear", "antenna_01", "antenna_02"), ("antenna_02", "antenna_01", "antenna_02", "antenna_end")]
for _s in SIDES: _B += [(f"hip_f{_s}", "body", "hip_f", "hip_f_end"), (f"thigh_f{_s}", f"hip_f{_s}", "thigh_f", "shank_f"), (f"shank_f{_s}", f"thigh_f{_s}", "shank_f", "foot_f"), (f"foot_f{_s}", f"shank_f{_s}", "foot_f", "foot_f_end")]
for _s in SIDES: _B += [(f"hip_r{_s}", "rear", "hip_r", "hip_r_end"), (f"thigh_r{_s}", f"hip_r{_s}", "thigh_r", "shank_r"), (f"shank_r{_s}", f"thigh_r{_s}", "shank_r", "meta_r"), (f"meta_r{_s}", f"shank_r{_s}", "meta_r", "foot_r"), (f"foot_r{_s}", f"meta_r{_s}", "foot_r", "foot_r_end")]
_mir = lambda p, s: np.array(p, float) * ((-1, 1, 1) if s == "l" else (1, 1, 1))


def _bones():
    out = []
    for n, p, h, t in _B:
        s = n[-1] if n[:-1] in ("hip_f", "thigh_f", "shank_f", "foot_f", "hip_r", "thigh_r", "shank_r", "meta_r", "foot_r") else "r"
        out.append((n, p, _mir(J[h], s), _mir(J[t], s) if t else np.array((0, .15, 0.0))))
    for s in SIDES:
        for k, (ub, up, lb, lp) in PINS.items():
            a, b = _mir(up, s), _mir(lp, s); tag = {"f": f"f{s}", "r": f"r{s}", "r2": f"2r{s}"}[k]; m = (a + b) / 2
            out.append((f"cyl_{tag}", f"{ub}{s}", a, m)); out.append((f"rod_{tag}", f"{lb}{s}", b, m))
    return out


BONES = _bones(); NAMES = [b[0] for b in BONES]; PARENT = {b[0]: b[1] for b in BONES}; HEAD = {b[0]: b[2] for b in BONES}; TAIL = {b[0]: b[3] for b in BONES}
REST = {n: frame(h, t) for n, p, h, t in BONES}
REST_LOCAL = {n: (np.linalg.inv(REST[PARENT[n]]) @ REST[n]) if PARENT[n] else REST[n] for n in NAMES}
LEN = {n: float(np.linalg.norm(TAIL[n] - HEAD[n])) for n in NAMES}
CYLS = [(f"cyl_f{s}", f"rod_f{s}") for s in SIDES] + [(f"cyl_r{s}", f"rod_r{s}") for s in SIDES] + [(f"cyl_2r{s}", f"rod_2r{s}") for s in SIDES]


def build_armature(name="robodog"): return _build(name, BONES, REST, ("root",))


if __name__ == "__main__":
    print(len(BONES), "bones")
    for n in NAMES: print(f"{n:12s} {str(PARENT[n]):12s} {np.round(HEAD[n], 3)} len {LEN[n]:.3f}")

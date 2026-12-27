"""Black Friday - the one human skeleton. Single source of truth for joint positions; plain numpy, usable inside and outside Blender.

Space: Blender armature space. Meters, Z up, the person faces +Y, so the RIGHT side is +X and the LEFT side is -X.
Size: 1.80 m to the crown, boots on (3 cm sole). A-pose: arms 45 degrees down, elbows bent 8 degrees, feet 28 cm apart.

Bone axes (local Y always runs along the bone):
  pelvis, spine, neck, head   Y up, X right, Z back          +X rotation bends forward ... see `flex` notes in anim_core.py
  thigh, calf                 Y down, X right, Z front       +X = leg swings forward (hip flexion), so knees bend with -X
  foot, toe                   Y toward the toes, X right, Z up   +X = toes up
  clavicle, upperarm, forearm Y toward the hand, Z front     +X = elbow bends
  hand, fingers               Y toward the fingertips, Z toward the thumb side
  thumb                       Y toward the thumb tip, Z toward the back of the hand
  weapon (child of hand_r)    origin = middle of the right-hand grip, Y = gun forward (muzzle), Z = gun up
  prop_l (child of hand_l)    origin = middle of the left palm, Y = along the hand, Z = thumb side. In reload clips it carries the magazine:
                              attach the magazine mesh with an identity transform and it meets the gun at the insertion frame.
"""
import numpy as np

HEIGHT = 1.80
SIDES = ("l", "r")


def _n(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


# ---------------------------------------------------------------- joints, right side; the left side mirrors X
_P = {
    "root": (0, 0, 0),
    "pelvis": (0, -0.008, 0.960),
    "spine_01": (0, -0.018, 1.065),
    "spine_02": (0, -0.030, 1.185),
    "spine_03": (0, -0.041, 1.315),
    "neck": (0, -0.044, 1.500),
    "head": (0, -0.012, 1.615),
    "crown": (0, -0.004, 1.800),
    "clavicle": (0.028, -0.006, 1.468),
    "upperarm": (0.178, -0.025, 1.450),
    "thigh": (0.089, 0.000, 0.960),
    "calf": (0.117, 0.012, 0.528),
    "foot": (0.141, -0.030, 0.100),
    "toe": (0.160, 0.098, 0.030),
    "toe_end": (0.172, 0.178, 0.026),
}
UPPERARM_LEN, FOREARM_LEN = 0.300, 0.258
_ua = _n((0.7071, -0.02, -0.7071))
_fa = _n((0.7015, 0.128, -0.7015))
_P["forearm"] = tuple(np.array(_P["upperarm"]) + UPPERARM_LEN * _ua)
_P["hand"] = tuple(np.array(_P["forearm"]) + FOREARM_LEN * _fa)
# Hand frame in the A-pose: fingers point along HAND_DIR, thumb side is forward, palm faces the thigh.
HAND_DIR = _n((0.700, 0.110, -0.706))
HAND_THUMB = _n(np.array((0.0, 1.0, 0.0)) - HAND_DIR * HAND_DIR[1])
HAND_BACK = np.cross(HAND_DIR, HAND_THUMB)      # out of the back of the right hand
HAND_PALM = -HAND_BACK
HAND_LEN = 0.092                                # wrist to knuckle row
_P["fingers"] = tuple(np.array(_P["hand"]) + HAND_LEN * HAND_DIR + 0.004 * HAND_BACK - 0.004 * HAND_THUMB)
_P["thumb"] = tuple(np.array(_P["hand"]) + 0.030 * HAND_DIR + 0.027 * HAND_THUMB + 0.012 * HAND_PALM)
# Where a grip sits in the palm: used for `weapon` and `prop_l`
GRIP_ALONG, GRIP_PALM, GRIP_THUMB = 0.074, 0.030, 0.004


def hand_point(along, thumb, palm, side="r"):
    """Bind-pose position given in hand coordinates (meters from the wrist: along the fingers, toward the thumb, out of the palm)."""
    p = np.array(_P["hand"]) + along * HAND_DIR + thumb * HAND_THUMB + palm * HAND_PALM
    return p if side == "r" else p * (-1, 1, 1)


def _finger_dir(curl_deg=38.0):
    a = np.radians(curl_deg)
    return _n(HAND_DIR * np.cos(a) + HAND_PALM * np.sin(a))


FINGER_DIR = _finger_dir()                       # knuckle to fingertip of the relaxed, half closed hand
THUMB_DIR = _n(0.66 * HAND_DIR + 0.50 * HAND_THUMB + 0.56 * HAND_PALM)


def joint(name):
    """Joint position by bone name, e.g. joint('forearm_l')."""
    if name.endswith("_l"):
        return np.array(_P[name[:-2]], float) * (-1, 1, 1)
    if name.endswith("_r"):
        return np.array(_P[name[:-2]], float)
    return np.array(_P[name], float)


def _mir(v, side):
    v = np.asarray(v, float)
    return v if side == "r" else v * (-1, 1, 1)


def _bone_table():
    """(name, parent, head, tail, z_axis_hint) with parents first."""
    B = []
    J = lambda n: np.array(_P[n], float)
    back, front, up = (0, -1, 0), (0, 1, 0), (0, 0, 1)
    B.append(("root", None, J("root"), (0, 0.20, 0), up))
    B.append(("pelvis", "root", J("pelvis"), J("spine_01"), back))
    B.append(("spine_01", "pelvis", J("spine_01"), J("spine_02"), back))
    B.append(("spine_02", "spine_01", J("spine_02"), J("spine_03"), back))
    B.append(("spine_03", "spine_02", J("spine_03"), J("neck"), back))
    B.append(("neck", "spine_03", J("neck"), J("head"), back))
    B.append(("head", "neck", J("head"), J("crown"), back))
    for s in SIDES:
        m = lambda v: _mir(v, s)
        B.append((f"clavicle_{s}", "spine_03", m(J("clavicle")), m(J("upperarm")), front))
        B.append((f"upperarm_{s}", f"clavicle_{s}", m(J("upperarm")), m(J("forearm")), front))
        B.append((f"forearm_{s}", f"upperarm_{s}", m(J("forearm")), m(J("hand")), front))
        B.append((f"hand_{s}", f"forearm_{s}", m(J("hand")), m(J("hand") + HAND_LEN * HAND_DIR), m(HAND_THUMB)))
        B.append((f"fingers_{s}", f"hand_{s}", m(J("fingers")), m(J("fingers") + 0.078 * FINGER_DIR), m(HAND_THUMB)))
        B.append((f"thumb_{s}", f"hand_{s}", m(J("thumb")), m(J("thumb") + 0.075 * THUMB_DIR), m(HAND_BACK)))
        if s == "r":
            g = hand_point(GRIP_ALONG, GRIP_THUMB, GRIP_PALM)
            B.append(("weapon", "hand_r", g, g + 0.12 * HAND_DIR, HAND_THUMB))
        else:
            g = hand_point(GRIP_ALONG, GRIP_THUMB, GRIP_PALM, "l")
            B.append(("prop_l", "hand_l", g, g + 0.08 * m(HAND_DIR), m(HAND_THUMB)))
    for s in SIDES:
        m = lambda v: _mir(v, s)
        B.append((f"thigh_{s}", "pelvis", m(J("thigh")), m(J("calf")), front))
        B.append((f"calf_{s}", f"thigh_{s}", m(J("calf")), m(J("foot")), front))
        B.append((f"foot_{s}", f"calf_{s}", m(J("foot")), m(J("toe")), up))
        B.append((f"toe_{s}", f"foot_{s}", m(J("toe")), m(J("toe_end")), up))
    return [(n, p, np.asarray(h, float), np.asarray(t, float), np.asarray(z, float)) for n, p, h, t, z in B]


BONES = _bone_table()
NAMES = [b[0] for b in BONES]
PARENT = {b[0]: b[1] for b in BONES}
HEAD = {b[0]: b[2] for b in BONES}
TAIL = {b[0]: b[3] for b in BONES}


def _rest(h, t, z):
    y = _n(np.asarray(t, float) - h)
    z = np.asarray(z, float)
    z = _n(z - y * np.dot(z, y))
    x = np.cross(y, z)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, h
    return m


REST = {n: _rest(h, t, z) for n, p, h, t, z in BONES}                # armature-space rest matrices
REST_LOCAL = {n: (np.linalg.inv(REST[PARENT[n]]) @ REST[n]) if PARENT[n] else REST[n] for n in NAMES}
LEN = {n: float(np.linalg.norm(TAIL[n] - HEAD[n])) for n in NAMES}

# ---------------------------------------------------------------- reference gun used while animating (gun space: origin = grip, +Y muzzle, +Z up)
# The real guns bring their own sockets; characters.cpp re-targets the left hand to `grip_l`. These are the numbers the clips were posed with.
RIFLE = dict(muzzle=(0, 0.555, 0.075), butt=(0, -0.305, 0.045), sight=(0, 0.03, 0.135), eye=(0, -0.185, 0.148), grip_l=(0, 0.300, 0.040),
             mag=(0, 0.095, 0.010), charge=(0.020, 0.050, 0.075), length=0.86)
PISTOL = dict(muzzle=(0, 0.145, 0.058), eye=(0, -0.42, 0.082), grip_l=(-0.012, 0.012, -0.012), mag=(0, -0.008, -0.045), slide=(0, -0.010, 0.062))

CLIPS = ("idle_rifle* walk_f* walk_b* strafe_l* strafe_r* run_f* sprint_f* crouch_idle* crouch_walk* idle_pistol* run_pistol* aim_rifle* aim_pistol* "
         "fire_rifle+ fire_pistol+ reload_rifle reload_pistol throw melee hit_front+ hit_back+ hit_head+ stagger knockdown death_f death_b death_side vault "
         "rappel* land shield_walk* shield_idle* heavy_walk* heavy_fire* handler_point sabotage* downed_idle* downed_crawl* revive* push_cart* use* revive_helper* revive_friend* revive_rise").split()


# ---------------------------------------------------------------- Blender side
def build_armature(name="human"):
    """Creates the armature object in the current scene (Blender only)."""
    import bpy
    from mathutils import Vector
    ad = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, ad)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, p, h, t, z in BONES:
        b = ad.edit_bones.new(n)
        b.head, b.tail = Vector(h), Vector(t)
        b.align_roll(Vector(z))
        if p:
            b.parent = ad.edit_bones[p]
            b.use_connect = False
        b.use_deform = n not in ("root", "weapon", "prop_l")
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in ad.bones:                             # what Blender built must equal REST, or every clip would be off
        err = np.abs(np.array(b.matrix_local) - REST[b.name]).max()
        assert err < 2e-4, (b.name, err)
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


if __name__ == "__main__":
    print(len(BONES), "bones; upper arm %.3f forearm %.3f thigh %.3f calf %.3f" % tuple(LEN[b] for b in ("upperarm_r", "forearm_r", "thigh_r", "calf_r")))
    for n in NAMES:
        print(f"{n:12s} {str(PARENT[n]):12s} {np.round(HEAD[n], 3)}")

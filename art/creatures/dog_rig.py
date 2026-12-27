"""Black Friday - skeleton of the attack dog. Single source of truth for its joint positions; plain numpy, usable inside and outside Blender.

Space: Blender armature space. Meters, Z up, the dog faces +Y, so its RIGHT side is +X. Working shepherd, 0.63 m at the withers.
Bone axes: local Y runs along the bone, local X points to the dog's right for EVERY bone (left and right legs alike).
  So +X rotation always means: nose up, tail root down, leg swings forward. Elbow and hock open with -X on the lower bone, stifle and carpus with +X.
Names follow the human skeleton where the parts match (pelvis, spine_*, neck, head, upperarm_*, forearm_*, hand_*, thigh_*, calf_*, foot_*, toe_*),
so ragdoll and helper code can treat both alike. hand = front pastern, fingers = front toes, foot = rear pastern (hock to toes), toe = rear toes.
"""
import numpy as np

SIDES = ("l", "r")
JAW_REST = 16.0                                             # the rest pose holds the jaw open by this many degrees; clips count from the closed mouth
# joints, right side; the left side mirrors X. Measured on the finished sculpt (see dog_sculpt.py).
J = {
    "root": (0, 0, 0),
    "pelvis": (0, -0.262, 0.500), "spine_01": (0, -0.168, 0.556), "spine_02": (0, -0.056, 0.566), "spine_03": (0, 0.052, 0.550),
    "neck": (0, 0.222, 0.496), "neck_02": (0, 0.292, 0.598), "head": (0, 0.352, 0.700), "head_end": (0, 0.560, 0.672),
    "jaw": (0, 0.372, 0.645), "jaw_end": (0, 0.530, 0.578),
    "tongue_01": (0, 0.424, 0.602), "tongue_02": (0, 0.468, 0.600), "tongue_end": (0, 0.514, 0.592),
    "ear": (0.063, 0.368, 0.750), "ear_end": (0.074, 0.371, 0.839),
    "lip": (0.027, 0.462, 0.668), "lip_end": (0.021, 0.530, 0.664),
    "rib": (0.050, 0.060, 0.470), "rib_end": (0.120, 0.060, 0.440), "belly": (0, -0.060, 0.480), "belly_end": (0, -0.060, 0.390),
    "tail_01": (0, -0.330, 0.548), "tail_02": (0, -0.384, 0.486), "tail_03": (0, -0.410, 0.408), "tail_04": (0, -0.428, 0.326), "tail_05": (0, -0.450, 0.246), "tail_end": (0, -0.482, 0.172),
    "scapula": (0.042, 0.150, 0.600), "upperarm": (0.082, 0.262, 0.436), "forearm": (0.084, 0.150, 0.318), "hand": (0.078, 0.166, 0.120), "fingers": (0.078, 0.188, 0.036), "fingers_end": (0.078, 0.250, 0.012),
    "thigh": (0.056, -0.262, 0.480), "calf": (0.084, -0.184, 0.300), "foot": (0.074, -0.322, 0.152), "toe": (0.074, -0.306, 0.036), "toe_end": (0.074, -0.244, 0.012),
}
_B = [  # name, parent, head joint, tail joint
    ("root", None, "root", None), ("pelvis", "root", "pelvis", "spine_01"), ("spine_01", "pelvis", "spine_01", "spine_02"), ("spine_02", "spine_01", "spine_02", "spine_03"), ("spine_03", "spine_02", "spine_03", "neck"),
    ("neck", "spine_03", "neck", "neck_02"), ("neck_02", "neck", "neck_02", "head"), ("head", "neck_02", "head", "head_end"), ("jaw", "head", "jaw", "jaw_end"),
    ("tongue_01", "jaw", "tongue_01", "tongue_02"), ("tongue_02", "tongue_01", "tongue_02", "tongue_end"),
    ("ear_l", "head", "ear", "ear_end"), ("ear_r", "head", "ear", "ear_end"), ("lip_l", "head", "lip", "lip_end"), ("lip_r", "head", "lip", "lip_end"),
    ("rib_l", "spine_03", "rib", "rib_end"), ("rib_r", "spine_03", "rib", "rib_end"), ("belly", "spine_02", "belly", "belly_end"),
]
for _s in SIDES:
    _B += [(f"scapula_{_s}", "spine_03", "scapula", "upperarm"), (f"upperarm_{_s}", f"scapula_{_s}", "upperarm", "forearm"), (f"forearm_{_s}", f"upperarm_{_s}", "forearm", "hand"),
           (f"hand_{_s}", f"forearm_{_s}", "hand", "fingers"), (f"fingers_{_s}", f"hand_{_s}", "fingers", "fingers_end")]
for _s in SIDES:
    _B += [(f"thigh_{_s}", "pelvis", "thigh", "calf"), (f"calf_{_s}", f"thigh_{_s}", "calf", "foot"), (f"foot_{_s}", f"calf_{_s}", "foot", "toe"), (f"toe_{_s}", f"foot_{_s}", "toe", "toe_end")]
_B += [("tail_01", "pelvis", "tail_01", "tail_02")] + [(f"tail_0{i}", f"tail_0{i-1}", f"tail_0{i}", f"tail_0{i+1}" if i < 5 else "tail_end") for i in range(2, 6)]

NODEFORM = ("root",)


def joint(name, side=None):
    p = np.array(J[name], float)
    return p * (-1, 1, 1) if side == "l" else p


def _bones():
    out = []
    for n, p, h, t in _B:
        s = n[-1] if n[-2:] in ("_l", "_r") else None
        out.append((n, p, joint(h, s), joint(t, s) if t else np.array((0, 0.15, 0.0))))
    return out


def frame(head, tail, x_hint=(1, 0, 0)):
    """4x4 bone matrix: Y from head to tail, X as close as possible to x_hint."""
    h = np.asarray(head, float); y = np.asarray(tail, float) - h; y = y / np.linalg.norm(y)
    x = np.asarray(x_hint, float); x = x - y * np.dot(x, y)
    if np.linalg.norm(x) < 1e-3: x = np.cross(y, (0, 0, 1.0))
    x = x / np.linalg.norm(x); z = np.cross(x, y)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, h
    return m


BONES = _bones()
def _x_hint(n):                                            # ribs point sideways: their X runs along the spine instead
    return (0, 1, 0) if n.startswith("rib") else (1, 0, 0)
NAMES = [b[0] for b in BONES]; PARENT = {b[0]: b[1] for b in BONES}; HEAD = {b[0]: b[2] for b in BONES}; TAIL = {b[0]: b[3] for b in BONES}
REST = {n: frame(h, t, _x_hint(n)) for n, p, h, t in BONES}
REST_LOCAL = {n: (np.linalg.inv(REST[PARENT[n]]) @ REST[n]) if PARENT[n] else REST[n] for n in NAMES}
LEN = {n: float(np.linalg.norm(TAIL[n] - HEAD[n])) for n in NAMES}


def build_armature(name="dog"):
    """Creates the armature object in the current Blender scene."""
    return _build(name, BONES, REST, NODEFORM)


def _build(name, bones, rest, nodeform=()):
    import bpy
    from mathutils import Vector
    ad = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, ad); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
    for n, p, h, t in bones:
        b = ad.edit_bones.new(n); b.head, b.tail = Vector(h), Vector(t); b.align_roll(Vector(rest[n][:3, 2]))
        if p: b.parent = ad.edit_bones[p]; b.use_connect = False
        b.use_deform = n not in nodeform
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in ad.bones:
        err = np.abs(np.array(b.matrix_local) - rest[b.name]).max(); assert err < 5e-4, (b.name, err)
    for pb in ob.pose.bones: pb.rotation_mode = "QUATERNION"
    return ob


if __name__ == "__main__":
    print(len(BONES), "bones")
    for n in NAMES: print(f"{n:12s} {str(PARENT[n]):12s} head {np.round(HEAD[n], 3)} len {LEN[n]:.3f}")

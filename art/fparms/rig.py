"""Black Friday - first-person arms: bones, joint limits and sizes. Everything else in this folder reads them from here.

Units: millimetres. Hand space of the RIGHT hand: origin = wrist joint, -Z toward the finger tips, +Y = back of the hand, thumb at -X.
The left hand is the mirror image (x -> -x). Every finger bone looks down its own -Z, its +Y is the back of the finger, so bending a joint is a
negative turn about its own X on both hands. src/client/viewmodel_rig.cpp works out the same bones from the finger angles in data/viewmodel/grasps.json.
"""
import numpy as np

FINGERS = ["index", "middle", "ring", "pinky"]
# knuckle (MCP) in hand space | lengths to PIP, DIP, tip | radii at MCP, PIP, DIP, tip | rest: spread (degrees, + = away from the thumb), bend of the three joints
FINGER = {
    "index":  dict(at=(-26.5, 2.0, -92.0), len=(46.0, 27.0, 26.5), r=(12.6, 11.3, 10.3, 9.3), spread=-5.0, bend=(16, 24, 14)),
    "middle": dict(at=(-6.0, 4.5, -95.0),  len=(50.5, 31.0, 27.5), r=(12.8, 11.6, 10.6, 9.5), spread=-0.5, bend=(18, 25, 14)),
    "ring":   dict(at=(14.0, 2.5, -89.0),  len=(46.5, 29.0, 27.0), r=(12.3, 11.0, 10.1, 9.1), spread=5.0, bend=(20, 26, 14)),
    "pinky":  dict(at=(31.5, -3.0, -79.0), len=(37.0, 22.0, 24.5), r=(11.1, 9.9, 9.0, 8.2), spread=12.0, bend=(22, 26, 14)),
}
# Thumb: base joint (CMC), lengths, radii. Its rest frame is written out because the thumb lies turned against the palm: nail side = up.
THUMB = dict(at=(-19.0, -9.0, -20.0), len=(47.0, 34.0, 30.5), r=(16.5, 14.4, 12.6, 11.2), dir=(-.60, -.30, -.74), up=(-.66, .70, .25), bend=(0, 10, 14))
WEB = {"index": (17.0, 23.0), "middle": (20.0, 19.5), "ring": (25.0, 16.0), "pinky": (25.0, 16.0)}          # the skin between the fingers starts this far in front of the knuckle: thumb side, other side
FOREARM = 268.0        # elbow to wrist
UPPERARM = 300.0       # shoulder to elbow

# Largest and smallest bend in degrees, used by the grasp solver and by the tests
LIMITS = {"mcp": (-20, 92), "pip": (0, 108), "dip": (-4, 74), "spread": (-14, 14), "t_flex": (-30, 45), "t_abd": (-36, 40), "t_twist": (-25, 55), "t_mcp": (-14, 62), "t_ip": (-14, 78)}


def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def rot(axis, deg):
    a = unit(axis); t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
def frame(d, up):
    """Rotation whose -Z looks along d and whose +Y is as near as possible to up."""
    z = -unit(d); x = unit(np.cross(up, z)); return np.stack([x, np.cross(z, x), z], 1)
def xf(R, t): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = t; return m


def bones():
    """[(name, parent, 4x4 in hand space)] of the right hand at rest: hand, then thumb_01.., index_01.., then the helpers *_k1.. (k = knuckle).
    A helper sits on a joint and always turns by half of it: it keeps the knuckles round when the fingers are closed."""
    out = [("hand", None, np.eye(4))]; helpers = []
    def chain(n, base, lens, bend, at):
        m = xf(base, at); parent = "hand"
        for i in range(3):
            half = m @ xf(rot((1, 0, 0), -bend[i] * .5), (0, 0, 0)); helpers.append((f"{n}_k{i + 1}", parent, half))
            m = m @ xf(rot((1, 0, 0), -bend[i]), (0, 0, 0)); out.append((f"{n}_0{i + 1}", parent, m.copy())); parent = f"{n}_0{i + 1}"
            m = m @ xf(np.eye(3), (0, 0, -lens[i]))
    chain("thumb", frame(THUMB["dir"], THUMB["up"]), THUMB["len"], THUMB["bend"], THUMB["at"])
    for f in FINGERS:
        d = FINGER[f]; chain(f, rot((0, 1, 0), -d["spread"]), d["len"], d["bend"], d["at"])
    return out + helpers


def pose(q):
    """Hand-space matrices of all bones for finger angles q: {finger: (spread, mcp, pip, dip)}, thumb: (abduct, flex, twist, mcp, ip), degrees, measured from the straight open hand (not from the rest pose)."""
    M = {"hand": np.eye(4)}
    for f in FINGERS:
        d = FINGER[f]; s, *b = q[f]; m = xf(rot((0, 1, 0), -s), d["at"]); par = m
        for i in range(3):
            M[f"{f}_k{i + 1}"] = m @ xf(rot((1, 0, 0), -(b[i]) * .5), (0, 0, 0)); m = m @ xf(rot((1, 0, 0), -b[i]), (0, 0, 0)); M[f"{f}_0{i + 1}"] = m.copy(); m = m @ xf(np.eye(3), (0, 0, -d["len"][i]))
    a, fl, tw, b1, b2 = q["thumb"]; t = THUMB; R = frame(t["dir"], t["up"]); m0 = xf(R, t["at"]); turn = rot((0, 1, 0), -a) @ rot((1, 0, 0), -fl) @ rot((0, 0, 1), tw); half = rot((0, 1, 0), -a * .5) @ rot((1, 0, 0), -fl * .5) @ rot((0, 0, 1), tw * .5)
    M["thumb_k1"] = m0 @ xf(half, (0, 0, 0)); m = m0 @ xf(turn, (0, 0, 0)); M["thumb_01"] = m.copy(); m = m @ xf(np.eye(3), (0, 0, -t["len"][0]))
    for i, b in ((2, b1), (3, b2)):
        M[f"thumb_k{i}"] = m @ xf(rot((1, 0, 0), -b * .5), (0, 0, 0)); m = m @ xf(rot((1, 0, 0), -b), (0, 0, 0)); M[f"thumb_0{i}"] = m.copy(); m = m @ xf(np.eye(3), (0, 0, -t["len"][i - 1]))
    return M


REST = {**{f: (FINGER[f]["spread"], *FINGER[f]["bend"]) for f in FINGERS}, "thumb": (0, 0, 0, THUMB["bend"][1], THUMB["bend"][2])}

ORDER = ["thumb"] + FINGERS                                # 21 numbers of a hand pose in data/viewmodel/grasps.json: thumb (abduct, flex, twist, mcp, ip), then index, middle, ring, pinky (spread, mcp, pip, dip)
def unpack(q): return {"thumb": tuple(q[:5]), **{f: tuple(q[5 + 4 * i:9 + 4 * i]) for i, f in enumerate(FINGERS)}}
def pack(d): return [float(v) for k in ORDER for v in d[k]]


# The whole skeleton `fparms`: root, then for each side
#   upperarm, elbow_k (half of the elbow's bend), forearm (no roll), forearm_twist (half of the hand's roll, in the middle), forearm_end (all of the roll, at the wrist), wrist_k (half of the wrist's bend), hand, fingers, knuckle helpers.
def skeleton():
    """[(name, parent, 4x4 model space, metres)] at rest: both arms straight ahead, palms down, wrists 0.36 m apart, shoulders behind."""
    out = [("root", None, np.eye(4))]; X = np.diag([-1.0, 1, 1, 1])
    for side, s in (("l", -1.0), ("r", 1.0)):
        def add(n, p, z): out.append((f"{n}_{side}", p if p == "root" else f"{p}_{side}", xf(np.eye(3), (s * .18, 0, z * 1e-3))))
        add("upperarm", "root", FOREARM + UPPERARM); add("elbow_k", "upperarm", FOREARM); add("forearm", "upperarm", FOREARM); add("forearm_twist", "forearm", FOREARM * .45); add("forearm_end", "forearm", 0); add("wrist_k", "forearm", 0)
        W = xf(np.eye(3), (s * .18, 0, 0))
        for n, p, m in bones():
            m = X @ m @ X if side == "l" else m.copy()              # mirror image: the bone keeps its own axes, so a bend is a negative turn about X on both sides
            m[:3, 3] *= 1e-3; out.append((f"{n}_{side}", f"forearm_{side}" if p is None else f"{p}_{side}", W @ m))
    return out


if __name__ == "__main__":
    for n, p, m in skeleton(): print(f"{n:16s} {str(p):16s} {np.round(m[:3, 3], 3)}")

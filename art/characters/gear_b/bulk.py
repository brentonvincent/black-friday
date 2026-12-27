"""gear_b: how much thicker the bulky body (Heavy, Juggernaut) is than the usual one. The same numbers grow the clothes (gear_b_looks.py) and the tubes on which armor is laid (kit.py), so both always fit.
grow(part, t, th): millimetres to add at height t along a part and angle th around it (0 = front, positive to his right for torso and right leg)."""
import numpy as np
st = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def grow(part, t, th):
    t, th = np.broadcast_arrays(np.asarray(t, float), np.asarray(th, float)); c, s = np.cos(th), np.sin(th)
    if part == "torso": belly = np.exp(-((t - 95) / 95) ** 2); chest = np.exp(-((t - 330) / 95) ** 2); a = 24 + belly * (26 * np.clip(c, 0, 1) ** .8 + 12 * np.abs(s) + 6 * np.clip(-c, 0, 1)) + chest * (12 * np.clip(c, 0, 1) + 14 * np.clip(-c, 0, 1)); return a * (1 - .80 * st(395, 480, t))
    if part == "upper": return 22 * np.ones_like(t)
    if part == "fore": return 21 - 18 * st(150, 228, t)
    if part == "thigh": return (17 + 13 * s + 6 * c) * np.ones_like(t)
    if part in ("shin", "knee"): u = t - (110 if part == "knee" else 0); return (17 + 4 * s) * (1 - .55 * st(300, 390, u))
    return np.zeros_like(t)


def displace(P, W, names, H):
    """P (n, 3) in meters in bind pose, W (n, bones) skin weights, H: joint positions in meters. Returns the shift of every point in mm, straight away from the axis of its body part (not along the wrinkles)."""
    ix = {n: i for i, n in enumerate(names)}; Q = P * 1000; g = lambda *b: sum(W[:, ix[x]] for x in b if x in ix); o = Q - np.stack([Q[:, 0] * 0, Q[:, 0] * 0 - 20, Q[:, 2]], 1); l = np.linalg.norm(o, axis=1, keepdims=True); out = o / np.maximum(l, 1) * (g("root", "pelvis", "spine_01", "spine_02", "spine_03", "clavicle_r", "clavicle_l", "neck", "head") * grow("torso", Q[:, 2] - 1000, np.arctan2(Q[:, 0], Q[:, 1] + 20)))[:, None]
    for sd in ("r", "l"):
        m = 1 if sd == "r" else -1
        for part, a, b, bs in (("upper", "upperarm", "forearm", ("upperarm",)), ("fore", "forearm", "hand", ("forearm", "hand")), ("thigh", "thigh", "calf", ("thigh",)), ("shin", "calf", "foot", ("calf", "foot"))):
            A, B = H[f"{a}_{sd}"] * 1000, H[f"{b}_{sd}"] * 1000; ax = (B - A) / np.linalg.norm(B - A); q = Q - A; t = q @ ax; e = q - ax * t[:, None]; f = np.array((0, 1., 0)) - ax * ax[1]; f /= np.linalg.norm(f); r = np.cross(ax, f); r = r * np.sign(r[0] * m + 1e-9); th = np.arctan2(e @ r, e @ f); out = out + e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1) * (g(*[f"{x}_{sd}" for x in bs]) * grow(part, t, th))[:, None]
    return out

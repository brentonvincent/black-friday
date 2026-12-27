"""Black Friday - animation math for the creatures: curves, bone frames, IK, clip files, contact sheets. Plain numpy (PIL only for sheets).

Clips are computed as world matrices per bone (Blender armature space, Z up, facing +Y) and written straight to data/anim/<name>.bfa in the
layout of src/asset/formats.h, in the bone order of data/anim/<name>.bfs (written by art/lib/bfexport.py from the same rig module)."""
import os, struct
import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
C3 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)              # blender -> game
DEG = np.pi / 180


# ------------------------------------------------------------------ rotations
def rx(a): c, s = np.cos(a * DEG), np.sin(a * DEG); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a * DEG), np.sin(a * DEG); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a * DEG), np.sin(a * DEG); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rot(x=0, y=0, z=0): return rz(z) @ ry(y) @ rx(x)
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)


def axis_rot(axis, deg):
    a = unit(axis); c, s = np.cos(deg * DEG), np.sin(deg * DEG); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) * c + s * K + (1 - c) * np.outer(a, a)


def frame(head, tail, x_hint=(1, 0, 0)):
    """4x4 bone matrix: Y from head to tail, X as close as possible to x_hint (same rule as the rig modules)."""
    h = np.asarray(head, float); y = unit(np.asarray(tail, float) - h); x = np.asarray(x_hint, float); x = x - y * np.dot(x, y)
    if np.linalg.norm(x) < 1e-3: x = np.cross(y, (0, 0, 1.0))
    x = unit(x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, np.cross(x, y), h
    return m


def quat(m):
    """xyzw from a 3x3 rotation."""
    t = np.trace(m)
    if t > 0: s = np.sqrt(t + 1) * 2; q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4)
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-12)) * 2; q = [0, 0, 0, (m[k, j] - m[j, k]) / s]; q[i] = s / 4; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s
    q = np.array(q, float); return q / np.linalg.norm(q)


def qmat(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


# ------------------------------------------------------------------ curves
def _hermite(xs, ys, m, x):
    i = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, len(xs) - 2); h = xs[i + 1] - xs[i]; u = (x - xs[i]) / h
    sh = lambda a: a.reshape(a.shape + (1,) * (ys.ndim - 1)); u, h = sh(u), sh(h)
    return (2 * u**3 - 3 * u**2 + 1) * ys[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (-2 * u**3 + 3 * u**2) * ys[i + 1] + (u**3 - u**2) * h * m[i + 1]


def _tangents(xs, ys, snug):
    d = np.diff(ys, axis=0) / np.diff(xs).reshape((-1,) + (1,) * (ys.ndim - 1)); m = np.empty_like(ys); m[0], m[-1] = d[0], d[-1]
    if len(xs) > 2:
        h = np.diff(xs).reshape((-1,) + (1,) * (ys.ndim - 1)); m[1:-1] = (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[1:] + h[:-1])
        if snug:                                                # no overshoot: flat at extremes, limited slope elsewhere
            s = d[:-1] * d[1:]; lim = 3 * np.minimum(np.abs(d[:-1]), np.abs(d[1:])); m[1:-1] = np.where(s <= 0, 0, np.clip(m[1:-1], -lim, lim))
    return m


def cyc(keys, phase, snug=True):
    """Periodic smooth curve. keys = [(phase 0..1, value or tuple)], sampled at any phase (array)."""
    keys = sorted((k[0] % 1.0, *k[1:]) for k in keys); xs = np.array([k[0] for k in keys], float); ys = np.array([k[1] if len(k) == 2 else k[1:] for k in keys], float); n = len(xs)
    if n == 1: return np.repeat(ys, np.size(phase), 0).reshape(np.shape(phase) + ys.shape[1:])
    r = 2 if n > 1 else 1; xs = np.concatenate([xs[-r:] - 1, xs, xs[:r] + 1]); ys = np.concatenate([ys[-r:], ys, ys[:r]]); m = _tangents(xs, ys, snug)
    return _hermite(xs, ys, m, np.asarray(phase, float) % 1.0)


def key(keys, t, snug=True):
    """Smooth curve through (time, value or tuple) keys, flat outside."""
    xs = np.array([k[0] for k in keys], float); ys = np.array([k[1] if len(k) == 2 else k[1:] for k in keys], float)
    if len(xs) == 1: return np.repeat(ys, np.size(t), 0)
    m = _tangents(xs, ys, snug); m[0] *= 0; m[-1] *= 0
    return _hermite(xs, ys, m, np.clip(np.asarray(t, float), xs[0], xs[-1]))


def smooth(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def bump(c, w, x): return np.exp(-((np.asarray(x, float) - c) / w) ** 2)


# ------------------------------------------------------------------ IK
def two_bone(a, c, l1, l2, pole, soft=.965):
    """Middle joint of a two-bone limb from a to c bending toward pole. Returns (mid, reachable end). From `soft` of its length on the limb eases into the straight pose, so the joint never snaps."""
    a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; r = np.linalg.norm(d); mx = l1 + l2; mn = abs(l1 - l2) * 1.02 + 1e-4; q = r / mx
    if q > soft: r = mx * (soft + (.9985 - soft) * (1 - np.exp(-(q - soft) / (.9985 - soft))))
    u = d / max(np.linalg.norm(d), 1e-9); r2 = max(r, mn); c = a + u * r2; x = (l1 * l1 - l2 * l2 + r2 * r2) / (2 * r2); h = np.sqrt(max(l1 * l1 - x * x, 0)); p = np.asarray(pole, float); p = unit(p - u * np.dot(p, u))
    return a + u * x + p * h, c


# ------------------------------------------------------------------ files
def read_bfs(name):
    b = open(os.path.join(ROOT, "data", "anim", name + ".bfs"), "rb").read(); mg, n = struct.unpack_from("<II", b, 0); assert mg == 0x31534642
    return [b[8 + 128 * i:40 + 128 * i].split(b"\0")[0].decode() for i in range(n)], [struct.unpack_from("<i", b, 40 + 128 * i)[0] for i in range(n)], [struct.unpack_from("<16f", b, 72 + 128 * i) for i in range(n)]


def check_bfs(name, rig):
    """The skeleton file must describe the same rest pose as the rig module, or every clip would be off."""
    names, par, inv = read_bfs(name); assert sorted(names) == sorted(rig.NAMES), set(names) ^ set(rig.NAMES)
    for n, p, iv in zip(names, par, inv):
        assert (names[p] if p >= 0 else None) == rig.PARENT[n], n
        g = np.eye(4); g[:3, :3] = C3 @ rig.REST[n][:3, :3] @ C3.T; g[:3, 3] = C3 @ rig.REST[n][:3, 3]; e = np.abs(np.array(iv).reshape(4, 4).T @ g - np.eye(4)).max(); assert e < 2e-3, (n, e)
    return names, par


def write_bfa(name, rig, clips, fps=60):
    """clips: list of dict(name, frames=[{bone: 4x4 world}], loop, stride, additive). Additive frames must already be local differences: {bone: (R3x3, t3)}."""
    names, par = check_bfs(name, rig); recs, blobs, first = [], [], 0
    for c in clips:
        n = len(c["frames"]); F = np.zeros((n, len(names)), dtype=[("r", "<i2", 4), ("t", "<f4", 3)]); prev = {}
        for fi, W in enumerate(c["frames"]):
            for bi, bn in enumerate(names):
                if c.get("additive"): R, t = W.get(bn, (np.eye(3), np.zeros(3)))
                else: L = np.linalg.inv(W[names[par[bi]]]) @ W[bn] if par[bi] >= 0 else W[bn]; R, t = L[:3, :3], L[:3, 3]
                q = quat(C3 @ R @ C3.T); q = -q if (bi in prev and np.dot(prev[bi], q) < 0) or (bi not in prev and q[3] < 0) else q; prev[bi] = q
                F[fi, bi]["r"] = np.round(np.clip(q, -1, 1) * 32767).astype(np.int16); F[fi, bi]["t"] = C3 @ t
        assert np.isfinite(F["t"]).all(), c["name"]
        recs.append((c["name"], n, float(c.get("fps", fps)), (1 if c.get("loop") else 0) | (2 if c.get("additive") else 0), first, float(c.get("stride", 0)))); blobs.append(F.tobytes()); first += n
    p = os.path.join(ROOT, "data", "anim", name + ".bfa"); tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x31414642, len(recs), len(names)))
        for nm, n, fp, fl, ff, st in recs: f.write(nm.encode()[:31].ljust(32, b"\0")); f.write(struct.pack("<IfIIf", n, fp, fl, ff, st))
        for b in blobs: f.write(b)
    os.replace(tmp, p); print(f"[anim] {name}.bfa: {len(recs)} clips, {first} frames, {os.path.getsize(p) // 1024} KB: " + ", ".join(f"{r[0]} {(r[1]-1)/r[2]:.2f}s" for r in recs))


def read_bfa(name):
    """Back from the file: {clip: dict(fps, loop, additive, stride, world=[{bone: 4x4 in Blender space}])}. Used by every preview, so previews show what the game plays."""
    names, par, _ = read_bfs(name); b = open(os.path.join(ROOT, "data", "anim", name + ".bfa"), "rb").read(); mg, n, nb = struct.unpack_from("<III", b, 0); assert mg == 0x31414642 and nb == len(names); out = {}; base = 12 + 52 * n
    for i in range(n):
        o = 12 + 52 * i; nm = b[o:o + 32].split(b"\0")[0].decode(); cnt, fps, fl, ff, st = struct.unpack_from("<IfIIf", b, o + 32); K = np.frombuffer(b, dtype=[("r", "<i2", 4), ("t", "<f4", 3)], count=cnt * nb, offset=base + ff * nb * 20).reshape(cnt, nb); W = []
        for f in range(cnt):
            w = {}
            for bi, bn in enumerate(names):
                m = np.eye(4); m[:3, :3] = C3.T @ qmat(K[f, bi]["r"] / 32767.0) @ C3; m[:3, 3] = C3.T @ K[f, bi]["t"]
                w[bn] = m if (par[bi] < 0 or fl & 2) else w[names[par[bi]]] @ m
            W.append(w)
        out[nm] = dict(fps=fps, loop=bool(fl & 1), additive=bool(fl & 2), stride=st, world=W)
    return out


# ------------------------------------------------------------------ quick look: capsule figures (no GPU)
def sheet(path, rows, parts, view="side", scale=260, cell=(330, 250), ground=True, dots=()):
    """rows: list of (label, [world dicts]). parts: list of (bone, r0, r1, shade 0..1) drawn head->tail in order. view side/front/top."""
    from PIL import Image, ImageDraw
    n = max(len(r[1]) for r in rows); W, H = cell; im = Image.new("RGB", (W * n * 2, H * len(rows) * 2), (232, 232, 230)); dr = ImageDraw.Draw(im); s = scale * 2
    def pr(p, cx, cy): return {"side": (cx + p[1] * s, cy - p[2] * s), "front": (cx - p[0] * s, cy - p[2] * s), "top": (cx + p[1] * s, cy + p[0] * s)}[view]
    for ri, (lab, frs) in enumerate(rows):
        for fi, w in enumerate(frs):
            cx, cy = W * 2 * fi + W, H * 2 * ri + (H * 2 - 40 if view != "top" else H)
            if ground and view != "top": dr.line([(W * 2 * fi + 8, cy), (W * 2 * (fi + 1) - 8, cy)], fill=(150, 150, 150), width=2)
            order = sorted(parts, key=lambda p: (w[p[0]][0, 3] if view == "side" else -w[p[0]][1, 3] * -1))
            for bn, r0, r1, sh, ln in order:
                m = w[bn]; a = m[:3, 3]; b = a + m[:3, 1] * ln; pa, pb = np.array(pr(a, cx, cy)), np.array(pr(b, cx, cy)); g = int(40 + 150 * sh); col = (g, g, int(g * .95)); d = pb - pa; L = np.hypot(*d)
                if L > 1: nrm = np.array([-d[1], d[0]]) / L; dr.polygon([tuple(pa + nrm * r0 * s), tuple(pb + nrm * r1 * s), tuple(pb - nrm * r1 * s), tuple(pa - nrm * r0 * s)], fill=col)
                for c, r in ((pa, r0), (pb, r1)): dr.ellipse([c[0] - r * s, c[1] - r * s, c[0] + r * s, c[1] + r * s], fill=col)
            for bn, off in dots:
                p = w[bn] @ np.array([*off, 1.0]); c = pr(p[:3], cx, cy); hot = p[2] < 0.02; dr.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill=(210, 40, 30) if hot else (60, 120, 220))
            dr.text((W * 2 * fi + 10, H * 2 * ri + 6), f"{lab} {fi}", fill=(20, 20, 20), font_size=22)
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS); os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path); print("sheet", path, im.size)

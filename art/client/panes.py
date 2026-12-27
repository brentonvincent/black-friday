"""Makes glass that can burst pane by pane: the front windows, fridge doors, show cases, the pharmacy counter, the claw machine.

For every mesh in GLASS it reads data/mesh/<mesh>.bfm (made by its own builder, never changed here) and writes
    <mesh>_panes.bfm    all glass of the mesh. Submesh k = pane k exactly as it was; one more submesh for glass that never bursts (rounded table tops, holes from the start)
    <mesh>_burst.bfm    submesh k = what is left of pane k in its frame
    <mesh>_edges.bfm    submesh k = the bright broken edges and cracks of those remains
src/client/world_glass.cpp shows a pane from the first file or from the other two. Another thing with glass: add its name to GLASS and run this again.

    python3 art/client/panes.py            write the files (a few seconds)
    python3 art/client/panes.py --check    only say whether they still fit their meshes (exit code 1 = run it again)
"""
import json, os, struct, sys
import numpy as np
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); MESH = os.path.join(ROOT, "data", "mesh")
GLASS = ["arch_entrance_glass", "arch_upper_glass", "fridge_door", "fridge_door_b", "fridge_door_c", "pharm_counter", "glass_counter", "claw_machine"]
EDGE = {"pane_edge": {"tint": [.36, .47, .44], "rough": .16, "metal": 0, "uv_scale": 1, "surface": "glass"}}                         # data/materials/client.json
VERT = np.dtype([("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("uv", "<f4", 2), ("uv1", "<u2", 2)])
MAGIC, MOST, THICK = 0x334D4642, 63, .008                   # MOST: bits in DrawItem::submesh_mask, one is for the glass that stays


def mark(blob):
    """24 bits of FNV-1a over the whole file (map_file_hash in src/asset/formats.h): tells whether the mesh has changed since."""
    h = 14695981039346656037
    for b in blob: h = ((h ^ b) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h & 0xFFFFFF


def load(name):
    """All glass triangles of the most detailed version."""
    b = open(os.path.join(MESH, name + ".bfm"), "rb").read(); h = struct.unpack_from("<7I", b, 0); assert h[0] == MAGIC, name; o = 92
    lod = struct.unpack_from("<IIf", b, o); o += 12 * h[4]; subs = [struct.unpack_from("<II48s", b, o + 56 * k) for k in range(h[5])]; o += 56 * h[5] + 64 * h[6]
    v = np.frombuffer(b, VERT, h[2], o).copy(); o += 32 * h[2]; c = np.frombuffer(b, "u1", 4 * h[2], o).reshape(-1, 4).copy(); o += 4 * h[2]; ix = np.frombuffer(b, "<u4", h[3], o)
    part = [s for s in subs[lod[0]:lod[0] + lod[1]] if b"glass" in s[2]]; assert len({s[2] for s in part}) == 1, f"{name}: needs exactly one glass material"
    return b, part[0][2].split(b"\0")[0], v, c, np.concatenate([ix[a:a + n] for a, n, _ in part]).reshape(-1, 3)


def save(name, parts, fingerprint):
    """parts: list of (material, vertices, colors, triangles), one submesh each."""
    v = np.concatenate([p[1] for p in parts]); c = np.concatenate([p[2] for p in parts]).astype("u1"); ix, subs, base, at = [], [], 0, 0
    for mat, pv, _, t in parts: ix.append((t + base).reshape(-1)); subs.append(struct.pack("<II48s", at, t.size, mat)); base += len(pv); at += t.size
    ix = np.concatenate(ix).astype("<u4"); q = v["p"][ix.reshape(-1, 3)]; area = float(np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum() / 2)
    blob = struct.pack("<7I6f2f32s", MAGIC, 8, len(v), len(ix), 1, len(parts), 0, *v["p"].min(0), *v["p"].max(0), area, float(fingerprint), b"") + struct.pack("<IIf", 0, len(parts), 1e9) + b"".join(subs) + v.tobytes() + c.tobytes() + ix.tobytes()
    p = os.path.join(MESH, name + ".bfm"); tmp = p + ".tmp"; open(tmp, "wb").write(blob); os.replace(tmp, p); return len(blob)


def split(v, tri):
    """Triangles that belong together: their boxes touch. Front and back of a pane are 1 cm apart, two panes at least 4 cm. Sorted by place, so the numbers stay the same."""
    q = v["p"][tri]; lo, hi = q.min(1), q.max(1); group = np.arange(len(tri))
    for i in range(len(tri)):
        near = np.all((lo <= hi[i] + .012) & (hi >= lo[i] - .012), axis=1); g = np.unique(group[near]); group[np.isin(group, g)] = g.min()
    sets = [np.flatnonzero(group == g) for g in np.unique(group)]
    def place(s): a, b = lo[s].min(0), hi[s].max(0); return (int(np.argmin(b - a)), round(float(b[2]), 1), round(float(a[1]), 1), round(float(a[0]), 2), round(float(a[2]), 2))
    return sorted(sets, key=place)


def is_pane(v, tri):
    """A flat upright rectangle, seen from one side or from both."""
    p = v["p"][np.unique(tri)]; e = np.sort(p.max(0) - p.min(0)); return len(tri) in (2, 4) and e[0] < .02 and e[1] > .3 and int(np.argmin(p.max(0) - p.min(0))) != 1


def take(v, c, tri): used, inv = np.unique(tri, return_inverse=True); return v[used], c[used], inv.reshape(-1, 3)
def oct_(n):
    n = n / np.abs(n).sum(1, keepdims=True); x, y = n[:, 0].copy(), n[:, 1].copy(); neg = n[:, 2] < 0
    a, b = (1 - np.abs(y)) * np.where(x >= 0, 1, -1), (1 - np.abs(x)) * np.where(y >= 0, 1, -1); x[neg], y[neg] = a[neg], b[neg]; return np.round(np.stack([x, y], 1) * 32767).astype("<i2")


def outline(r, w, h):
    """Points on the frame and, for each, how far the glass still reaches in: slanted blades of all sizes, bare spots, bigger pieces in the corners."""
    k = float(np.clip(min(w, h) / 1.7, .42, 1)); corner = np.array([(0, 0), (w, 0), (w, h), (0, h)], float); inward = np.array([(0, 1), (-1, 0), (0, -1), (1, 0)], float); rim, tip, deep = [], [], []
    for side in range(4):
        s, e = corner[side], corner[(side + 1) % 4]; length = float(np.linalg.norm(e - s)); along = (e - s) / length; d = k * r.uniform(.05, .27); rim.append(s); tip.append(s + (inward[side] + inward[side - 1]) * d); deep.append(d); at, up = k * r.uniform(.07, .22), r.random() < .4
        while at < length - .05 * k:
            d = k * min(.62, .05 + r.gamma(1.25, .115)) if up else k * (r.uniform(.004, .03) if r.random() < .7 else r.uniform(.04, .10)); d = min(d, min(at, length - at) * .8 + .02, .40 * min(w, h)); lean = r.uniform(-.10, .10) * k if up else 0
            rim.append(s + along * at); tip.append(s + along * float(np.clip(at + lean, .01, length - .01)) + inward[side] * d); deep.append(d); at += k * r.uniform(.06, .21); up = (not up) if r.random() < .84 else up
    return np.array(rim), np.array(tip), np.array(deep), k


def remains(v, c, tri, seed):
    r = np.random.default_rng(seed); p = v["p"]; lo, hi = p.min(0), p.max(0); n = int(np.argmin(hi - lo)); a = 2 if n == 0 else 0; rim, tip, deep, k = outline(r, float(hi[a] - lo[a]), float(hi[1] - lo[1])); m = len(rim); i = np.arange(m); j = (i + 1) % m
    def solid(flat, z): q = np.zeros((len(flat), 3), "f4"); q[:, a] = flat[:, 0] + lo[a]; q[:, 1] = flat[:, 1] + lo[1]; q[:, n] = z; return q
    faces = []                                              # place along the normal, which way it looks, a vertex to copy
    for t in tri[::2]: f = float(np.sign(np.cross(p[t[1]] - p[t[0]], p[t[2]] - p[t[0]])[n])); faces.append((float(p[t[0]][n]), f, t[0]))
    faces = list({round(z, 4): (z, f, q) for z, f, q in faces}.values()); G, E = [], []
    # glass: the zigzag ring, with the picture coordinates of the pane that was here
    for z, f, q in faces:
        face = np.flatnonzero(np.abs(p[:, n] - z) < .002); fit = np.linalg.lstsq(np.c_[p[face, a] - lo[a], p[face, 1] - lo[1], np.ones(len(face))], v["uv"][face], rcond=None)[0]; flat = np.concatenate([rim, tip]); nv = np.zeros(2 * m, VERT); nv[:] = v[q]; nv["p"] = solid(flat, z); nv["uv"] = np.c_[flat, np.ones(2 * m)] @ fit; nv["uv1"] = 0
        T = np.concatenate([np.c_[i, j, j + m], np.c_[i, j + m, i + m]]); g = np.cross(nv["p"][T[:, 1]] - nv["p"][T[:, 0]], nv["p"][T[:, 2]] - nv["p"][T[:, 0]])[:, n]; T, g = T[np.abs(g) > 1e-7], g[np.abs(g) > 1e-7]; w = g * f < 0; T[w] = T[w][:, ::-1]; G.append((nv, np.repeat(c[q:q + 1], 2 * m, 0), T))
    # edges: a narrow band on both faces and the broken thickness between them; and some cracks through the bigger pieces
    zs = sorted(z for z, _, _ in faces); front, back = zs[-1], zs[0]
    if len(zs) == 1: front, back = (zs[0], zs[0] - THICK) if faces[0][1] > 0 else (zs[0] + THICK, zs[0])
    def quad(a0, b0, b1, a1, z0, z1, look):                 # flat corners in order, their place along the normal, the direction they look
        q = np.stack([solid(a0, z0), solid(b0, z0), solid(b1, z1), solid(a1, z1)], 1); l = np.broadcast_to(look, (len(q), 3)); keep = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0]), axis=1) > 1e-7; q, l = q[keep], l[keep]
        wrong = np.einsum("ij,ij->i", np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), l) < 0; q[wrong] = q[wrong][:, ::-1]; nv = np.zeros(4 * len(q), VERT); nv["p"] = q.reshape(-1, 3); nv["n"] = np.repeat(oct_(l.astype(float)), 4, 0); up = np.zeros((1, 3)); up[0, 1 if abs(l[0][1]) < .5 else a] = 1; nv["t"] = oct_(up)[0]
        b = 4 * np.arange(len(q))[:, None]; E.append((nv, np.tile(np.array([[255, 0, 0, 255]], "u1"), (len(nv), 1)), np.concatenate([b + [0, 1, 2], b + [0, 2, 3]])))
    back_off = rim - tip; dist = np.linalg.norm(back_off, axis=1, keepdims=True); band = tip + back_off / np.maximum(dist, 1e-6) * np.minimum(dist, .0065); normal = np.zeros(3); normal[n] = 1; hole = np.array([(hi[a] - lo[a]) / 2, (hi[1] - lo[1]) / 2])
    for z, s in ((front + .0006, 1), (back - .0006, -1)): quad(tip, tip[j], band[j], band, z, z, normal * s)
    seg = tip[j] - tip; side = np.stack([-seg[:, 1], seg[:, 0]], 1); side *= np.sign(np.einsum("ij,ij->i", side, hole - tip))[:, None] + 1e-9; side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6); look = np.zeros((m, 3)); look[:, a] = side[:, 0]; look[:, 1] = side[:, 1]; quad(tip, tip[j], tip[j], tip, front, back, look)
    big = [q for q in range(m) if deep[q] > .15 * k and r.random() < .75]
    if big:
        A = np.array([tip[q - 1] if r.random() < .5 else tip[(q + 1) % m] for q in big]); B = np.array([rim[q] + (rim[(q + 1) % m] - rim[q - 1]) * r.uniform(-.35, .35) for q in big]); d = B - A; o = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) * .0011
        for z, s in ((front + .0005, 1), (back - .0005, -1)): quad(A - o, B - o * .4, B + o * .4, A + o, z, z, normal * s)
    def join(L): b, t = 0, []; [(t.append(x[2] + b), b := b + len(x[0])) for x in L]; return np.concatenate([x[0] for x in L]), np.concatenate([x[1] for x in L]), np.concatenate(t)
    return join(G), join(E)


def main():
    stale = []; mats = os.path.join(ROOT, "data", "materials", "client.json"); check = "--check" in sys.argv
    if not check: json.dump(EDGE, open(mats + ".tmp", "w"), indent=1); os.replace(mats + ".tmp", mats)
    for name in GLASS:
        files = [os.path.join(MESH, name + e + ".bfm") for e in ("_panes", "_burst", "_edges")]
        if check:
            try: now = float(mark(open(os.path.join(MESH, name + ".bfm"), "rb").read())); ok = all(struct.unpack_from("<f", open(f, "rb").read(60), 56)[0] == now for f in files)
            except (OSError, struct.error): ok = False
            if not ok: stale.append(name)
            continue
        blob, mat, v, c, tri = load(name); sets = split(v, tri); fp = mark(blob); panes = [take(v, c, tri[s]) for s in sets if is_pane(v, tri[s])]; other = [tri[s] for s in sets if not is_pane(v, tri[s])]; assert 0 < len(panes) <= MOST, f"{name}: {len(panes)} panes"
        whole = [(mat, *q) for q in panes] + ([(mat, *take(v, c, np.concatenate(other)))] if other else []); left = [remains(*q, 7100 + 97 * k + len(name)) for k, q in enumerate(panes)]
        size = save(name + "_panes", whole, fp) + save(name + "_burst", [(mat, *g) for g, _ in left], fp) + save(name + "_edges", [(b"pane_edge", *e) for _, e in left], fp)
        print(f"{name}: {len(panes)} panes{', other glass stays' if other else ''}, {size / 1024:.0f} KB")
    if stale: print("These have changed, run python3 art/client/panes.py: " + ", ".join(stale)); sys.exit(1)


if __name__ == "__main__": main()

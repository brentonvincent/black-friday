"""Reading and writing the engine's map and mesh files with plain numpy (formats: src/asset/formats.h).
Everything here is in GAME axes: +X east, +Y up, +Z south; yaw 0 faces -Z (north) and grows to the left (90 = west, 180 = south, -90 = east)."""
import os, math, struct
import numpy as np
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MESH_DIR = os.path.join(ROOT, "data", "mesh"); MAP_DIR = os.path.join(ROOT, "data", "map"); PREVIEW = os.path.join(ROOT, "art", "out", "preview", "map")
# instance flags, collider flags and surfaces, as in formats.h
LIGHTMAPPED, PROBE_LIT, NO_COLLIDE, NO_SHADOW_BAKE, EXTERIOR, SKYLIGHT_GLASS, BREAKABLE = 1, 2, 4, 8, 16, 32, 64
BULLETS, MOVE, SIGHT, LOW, THIN = 1, 2, 4, 8, 16
CONCRETE, METAL, WOOD, GLASS, CLOTH, FLESH, PLASTIC, CARDBOARD, WATER, DIRT, GRATING = range(11)
NO_INSTANCE = 0xFFFF
MAP_MAGIC, MESH_MAGIC = 0x3250414D, 0x334D4642

def rot_yaw(yaw): c, s = math.cos(yaw), math.sin(yaw); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_pitch(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_roll(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def _name(s, n): b = s.encode(); assert len(b) < n, f"name too long for the file format: {s}"; return b.ljust(n, b"\0")

I_INST = np.dtype([("mesh", "<u4"), ("flags", "<u4"), ("group", "<u4"), ("x", "<f4", 12), ("lm", "<f4"), ("tint", "<f4", 4)])
I_COL = np.dtype([("c", "<f4", 3), ("h", "<f4", 3), ("yaw", "<f4"), ("surface", "u1"), ("flags", "u1"), ("inst", "<u2")])
I_LIGHT = np.dtype([("type", "<u4"), ("group", "<u4"), ("pos", "<f4", 3), ("dir", "<f4", 3), ("color", "<f4", 3), ("intensity", "<f4"), ("radius", "<f4"), ("size", "<f4", 2), ("cos_in", "<f4"), ("cos_out", "<f4"), ("flicker", "<f4")])
I_MARK = np.dtype([("kind", "S24"), ("name", "S24"), ("pos", "<f4", 3), ("yaw", "<f4"), ("a", "<f4"), ("b", "<f4"), ("c", "<f4")])
assert (I_INST.itemsize, I_COL.itemsize, I_LIGHT.itemsize, I_MARK.itemsize) == (80, 32, 72, 76)

def write_map(path, m):
    """File order: MapHeader, MapMeshName[], MapInstance[], MapCollider[], MapLight[], MapMarker[]."""
    names = sorted({i["mesh"] for i in m["instances"]}); ix = {n: k for k, n in enumerate(names)}
    I = np.zeros(len(m["instances"]), I_INST)
    for k, i in enumerate(m["instances"]): I[k] = (ix[i["mesh"]], i["flags"], i["group"], np.concatenate([i["rot"], i["pos"][:, None]], 1).reshape(-1), i["lm"], i["tint"])
    C = np.zeros(len(m["colliders"]), I_COL)
    for k, c in enumerate(m["colliders"]): C[k] = (c["c"], c["h"], c["yaw"], c["surface"], c["flags"], c["inst"] if 0 <= c["inst"] < NO_INSTANCE else NO_INSTANCE)
    L = np.zeros(len(m["lights"]), I_LIGHT)
    for k, l in enumerate(m["lights"]): L[k] = tuple(l[f] for f in ("type", "group", "pos", "dir", "color", "intensity", "radius", "size", "cos_in", "cos_out", "flicker"))
    M = np.zeros(len(m["markers"]), I_MARK)
    for k, q in enumerate(m["markers"]): _name(q["kind"], 24), _name(q["name"], 24); M[k] = (q["kind"].encode(), q["name"].encode(), q["pos"], q["yaw"], q["a"], q["b"], q["c"])
    lo, hi = m["bounds"]; head = struct.pack("<6I6f", MAP_MAGIC, len(I), len(C), len(L), len(M), len(names), *lo, *hi)
    blob = head + b"".join(_name(n, 48) for n in names) + I.tobytes() + C.tobytes() + L.tobytes() + M.tobytes()
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = path + ".tmp"; open(tmp, "wb").write(blob); os.replace(tmp, path)      # others may be loading it right now
    return len(blob)

def read_map(path):
    b = open(path, "rb").read(); h = struct.unpack_from("<6I6f", b, 0); assert h[0] == MAP_MAGIC, "not a map"; o = 48
    names = [b[o + 48 * k:o + 48 * k + 48].split(b"\0")[0].decode() for k in range(h[5])]; o += 48 * h[5]; r = dict(names=names, lo=h[6:9], hi=h[9:12])
    for key, n, t in (("inst", h[1], I_INST), ("col", h[2], I_COL), ("light", h[3], I_LIGHT), ("mark", h[4], I_MARK)): r[key] = np.frombuffer(b, t, n, o); o += n * t.itemsize
    assert o == len(b), f"size mismatch {o} vs {len(b)}"; return r

V_DT = np.dtype([("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)])
_cache = {}
def mesh_head(name):
    """Bounds, triangle counts and sockets of a finished mesh, or None when the file does not exist."""
    p = os.path.join(MESH_DIR, name + ".bfm")
    try: st = os.stat(p)
    except FileNotFoundError: return None
    key = (name, st.st_mtime_ns)
    if key in _cache: return _cache[key]
    with open(p, "rb") as f: b = f.read(92 + 64 * 512)
    if len(b) < 92: return None
    mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); q = struct.unpack_from("<8f", b, 28)
    if mg != MESH_MAGIC: return None
    o = 92; L = [struct.unpack_from("<IIf", b, o + 12 * k) for k in range(nl)]; o += 12 * nl; S = [(*struct.unpack_from("<II", b, o + 56 * k), b[o + 56 * k + 8:o + 56 * k + 56].split(b"\0")[0].decode()) for k in range(ns)]; o += 56 * ns
    K = {b[o + 64 * k:o + 64 * k + 32].split(b"\0")[0].decode(): struct.unpack_from("<3f", b, o + 64 * k + 36) for k in range(nk)}
    r = dict(lo=np.array(q[:3]), hi=np.array(q[3:6]), area=q[6], fill=q[7], flags=fl, verts=nv, lods=L, subs=S, sockets=K, tris=[sum(s[1] for s in S[a:a + n]) // 3 for a, n, _ in L], size=st.st_size)
    _cache[key] = r; return r

def mesh_data(name, lod=0):
    """Full geometry of one LOD: positions, normals, uv0, uv1, colors, triangles and the material of every triangle."""
    b = open(os.path.join(MESH_DIR, name + ".bfm"), "rb").read(); mg, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); o = 92
    L = [struct.unpack_from("<IIf", b, o + 12 * k) for k in range(nl)]; o += 12 * nl; S = [(*struct.unpack_from("<II", b, o + 56 * k), b[o + 56 * k + 8:o + 56 * k + 56].split(b"\0")[0].decode()) for k in range(ns)]; o += 56 * ns + 64 * nk
    V = np.frombuffer(b, V_DT, nv, o); o += 32 * nv; C = np.frombuffer(b, "u1", 4 * nv, o).reshape(-1, 4); o += 4 * nv + (8 * nv if fl & 1 else 0); I = np.frombuffer(b, "<u4", ni, o)
    a, n, _ = L[min(lod, nl - 1)]; T = []; M = []; names = []
    for first, cnt, mat in S[a:a + n]:
        if mat not in names: names.append(mat)
        T.append(I[first:first + cnt].reshape(-1, 3)); M.append(np.full(cnt // 3, names.index(mat)))
    T = np.concatenate(T); M = np.concatenate(M); used, inv = np.unique(T, return_inverse=True); V = V[used]
    e = V["n"].astype(np.float64) / 32767; n = np.stack([e[:, 0], e[:, 1], 1 - np.abs(e).sum(1)], 1); neg = n[:, 2] < 0
    x = (1 - np.abs(n[:, 1])) * np.where(n[:, 0] >= 0, 1, -1); y = (1 - np.abs(n[:, 0])) * np.where(n[:, 1] >= 0, 1, -1); n[neg, 0], n[neg, 1] = x[neg], y[neg]; n /= np.linalg.norm(n, axis=1, keepdims=True)
    return dict(pos=V["p"].astype(np.float64), nrm=n, uv0=V["u0"].astype(np.float64), uv1=V["u1"] / 65535.0, col=C[used], tri=inv.reshape(-1, 3), mat=M, names=names, flags=fl)

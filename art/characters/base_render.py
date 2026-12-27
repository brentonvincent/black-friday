"""Black Friday - quick pictures of the finished person, drawn by the game's own renderer without the store around him (build/tools/view, no window, through tools/gpu.sh). The good ones in the real store come from base_beauty.sh.

~/gen3d/.venv/bin/python -B art/characters/base_render.py [name ...] [--out folder] [--mesh chr_base_tac] [--gun wpn_rifle_world]      all pictures of SHOTS and STRIPS and "revive", or some of them -> art/out/preview/characters: view_<name>.png, strips of moves as base_move_<name>.png, all strips on one sheet as base_moves.png

For another person or outfit: --mesh and --out. merge() welds guns or gear onto bones, so that the viewer shows them together with a clip; the welded copy lives in a private data folder and never touches data/.
"""
import os, shlex, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); sys.path.insert(0, HERE); TMP = os.path.join(ROOT, "build", "scratch", "char_base", "render"); VIEW = os.path.abspath(os.environ.get("BF_VIEW", f"{ROOT}/build/tools"))          # folder with view.bin and shaders/
VT = np.dtype([("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("u0", "<f4", 2), ("u1", "<u2", 2)])

#  name            size          clip, second          what is in the middle (bone, offset in the game's axes: right, up, back)   half size  yaw pitch fov  light   exposure
SHOTS = {
    "front":      ((1080, 1620), ("idle_rifle", .5),   ("root", (0, .90, 0)),             .93,   0,  2, 26, "store", 1.5),
    "quarter":    ((1080, 1620), ("idle_rifle", .5),   ("root", (0, .90, 0)),             .93,  38,  3, 26, "store", 1.5),
    "back":       ((1080, 1620), ("idle_rifle", .5),   ("root", (0, .90, 0)),             .93, 205,  3, 26, "store", 1.5),
    "aim":        ((1620, 1080), ("aim_rifle", .5),    ("spine_03", (-.02, .06, -.30)),   .47,  62,  4, 26, "store", 1.5),
    "face":       ((1080, 1080), ("idle_rifle", .5),   ("head", (0, .085, -.02)),         .150, 24,  2, 24, "store", 1.5),
    "hands":      ((1620, 1080), ("idle_rifle", .5),   ("weapon", (-.14, -.08, -.12)),    .22,  12,  6, 24, "store", 1.6),
    "boots":      ((1350, 1080), ("idle_rifle", .5),   ("root", (.03, .135, -.02)),       .26,  42, 10, 24, "store", 1.8),
    "run":        ((1080, 1350), ("run_f", .23),       ("root", (0, .90, 0)),             .93,  50,  3, 26, "store", 1.5),
}

#  name          clip            gun                 moments (seconds)                              metres between two figures   width height of the picture  view (degrees, -90 = from his right side)
STRIPS = {
    "move_walk":   ("walk_f",       "wpn_rifle_world",  [i * 1.067 / 7 for i in range(7)],             1.05, (2400, 660), -90),
    "move_run":    ("run_f",        "wpn_rifle_world",  [i * .7 / 7 for i in range(7)],                1.30, (2400, 560), -90),
    "move_reload": ("reload_rifle", "wpn_rifle_world",  [0, .50, .75, 1.10, 1.42, 1.90, 2.30],         1.00, (2400, 720), 48),
    "move_melee":  ("melee",        "wpn_rifle_world",  [0, .16, .26, .34, .47, .62, .87],             1.15, (2400, 700), 32),
    "move_vault":  ("vault",        "wpn_rifle_world",  [0, .20, .35, .50, .65, .80, .97],             1.35, (2400, 620), -90),
    "move_death":  ("death_f",      None,               [0, .20, .40, .60, .80, 1.0, 1.4],             1.55, (2400, 520), -70),
}


# ================================================================ mesh files
def load(p):
    b = open(p, "rb").read(); _, fl, nv, ni, nl, ns, nk = struct.unpack_from("<7I", b, 0); h = struct.unpack_from("<8f", b, 28); sk = b[60:92]; o = 92; L = [struct.unpack_from("<IIf", b, o + 12 * i) for i in range(nl)]; o += 12 * nl
    S = [(*struct.unpack_from("<II", b, o + 56 * i), b[o + 56 * i + 8:o + 56 * i + 56]) for i in range(ns)]; o += 56 * ns + 64 * nk; V = np.frombuffer(b, VT, nv, o).copy(); o += 32 * nv; C = np.frombuffer(b, "u1", 4 * nv, o).reshape(-1, 4).copy(); o += 4 * nv; W = None
    if fl & 1: W = np.frombuffer(b, "u1", 8 * nv, o).reshape(-1, 8).copy(); o += 8 * nv
    return dict(fl=fl, h=h, sk=sk, L=L, S=S, V=V, C=C, W=W, I=np.frombuffer(b, "<u4", ni, o).copy())


def _dec(o):
    f = o.astype(float) / 32767; n = np.stack([f[:, 0], f[:, 1], 1 - np.abs(f[:, 0]) - np.abs(f[:, 1])], 1); t = np.clip(-n[:, 2], 0, 1); n[:, 0] += np.where(n[:, 0] >= 0, -t, t); n[:, 1] += np.where(n[:, 1] >= 0, -t, t); return n / np.linalg.norm(n, axis=1, keepdims=True)


def _enc(n):
    n = n / np.abs(n).sum(1, keepdims=True); x, y = n[:, 0].copy(), n[:, 1].copy(); m = n[:, 2] < 0; a, b = (1 - np.abs(y)) * np.where(x >= 0, 1, -1), (1 - np.abs(x)) * np.where(y >= 0, 1, -1); x[m], y[m] = a[m], b[m]; return np.round(np.stack([x, y], 1) * 32767).clip(-32767, 32767).astype(np.int16)


def bones():
    """Rest matrices of the skeleton in the game's axes: {name: (index, 4x4)}."""
    b = open(f"{ROOT}/data/anim/human.bfs", "rb").read(); out = {}
    for i in range(struct.unpack_from("<I", b, 4)[0]): r = b[8 + 128 * i:8 + 128 * (i + 1)]; out[r[:32].split(b"\0")[0].decode()] = (i, np.linalg.inv(np.frombuffer(r, "<f4", 16, 64).reshape(4, 4).T.astype(float)))
    return out


def merge(base, parts, out):
    """One skinned mesh out of the person and rigid things: parts = [(mesh, bone, 4x4 in the bone's axes or None)]. Finest detail level only."""
    m = load(f"{ROOT}/data/mesh/{base}.bfm"); B = bones(); f0, n0, _ = m["L"][0]; V, C, W, I, S = [m["V"]], [m["C"]], [m["W"]], [], []; nb = len(m["V"]); at = 0
    for a, c, name in m["S"][f0:f0 + n0]: I.append(m["I"][a:a + c]); S.append((at, c, name)); at += c
    for mesh, bone, X in parts:
        g = load(f"{ROOT}/data/mesh/{mesh}.bfm"); i, M = B[bone]; M = M if X is None else M @ X; v = g["V"].copy(); v["p"] = (v["p"] @ M[:3, :3].T + M[:3, 3]).astype(np.float32); v["n"], v["t"] = _enc(_dec(v["n"]) @ M[:3, :3].T), _enc(_dec(v["t"]) @ M[:3, :3].T)
        w = np.zeros((len(v), 8), np.uint8); w[:, 0] = i; w[:, 4] = 255; f, n, _ = g["L"][0]
        for a, c, name in g["S"][f:f + n]: I.append(g["I"][a:a + c] + nb); S.append((at, c, name)); at += c
        V.append(v); C.append(g["C"]); W.append(w); nb += len(v)
    V, C, W, I = map(np.concatenate, (V, C, W, I)); _write(out, m, V, C, W, I, S)


def _write(out, m, V, C, W, I, S, bounds=None):
    lo, hi = bounds or (V["p"].min(0), V["p"].max(0))
    with open(out, "wb") as f:
        f.write(struct.pack("<7I", 0x334D4642, m["fl"], len(V), len(I), 1, len(S), 0) + struct.pack("<8f", *lo, *hi, *m["h"][6:]) + m["sk"] + struct.pack("<IIf", 0, len(S), 1e9))
        for a, c, name in S: f.write(struct.pack("<II", a, c) + name)
        f.write(V.tobytes() + C.tobytes() + W.tobytes() + I.astype("<u4").tobytes())


def in_pieces(gun, clip, t):
    """[(mesh, bone, place)]: the gun whole, or, while its magazine is out (rifle reload, .40 to 1.54 s, as in the game), its body with the loose parts and the magazine in the left hand."""
    body = gun.removesuffix("_world"); I4 = np.eye(4)
    if clip != "reload_rifle" or not .40 < t < 1.54 or body == gun: return [(gun, "weapon", I4)]
    d = open(f"{ROOT}/data/mesh/{body}.bfm", "rb").read(); nl, ns, nk = struct.unpack_from("<3I", d, 16); o = 92 + 12 * nl + 56 * ns; out = [(body, "weapon", I4), (f"{body}_mag", "prop_l", I4)]
    for i in range(nk):                                                                              # a socket: name, bone, place, turn
        name = d[o + 64 * i:o + 64 * i + 32].split(b"\0")[0].decode(); X = np.eye(4); X[:3, 3] = struct.unpack_from("<3f", d, o + 64 * i + 36)
        if name in ("bolt", "trigger") and os.path.exists(f"{ROOT}/data/mesh/{body}_{name}.bfm"): out.append((f"{body}_{name}", "weapon", X))
    return out


def posed(clip, t, gun=None, mesh="chr_base_tac", at=(0, 0, 0), yaw=0., on=None):
    """A person frozen in a clip and put somewhere (game axes, yaw in degrees, 0 = looks along -Z): list of (vertices, colours, indices, materials). on = (clip, seconds): the pose an additive clip is laid upon."""
    import anim_view as A
    if on: k = A.load_bfa()[4][on[0]]["keys"][int(round(on[1] * 30))]; on = [(q["r"].astype(float) / 32767, q["t"].astype(float)) for q in k]
    C = np.eye(4); C[:3, :3] = A.G2B.T; Ci = C.T; F = A.clip_from_file(clip, on)[0]; M = F[min(int(round(t * 30)), len(F) - 1)]; B = bones(); a = np.radians(yaw); X = np.eye(4); X[:3, :3] = [[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]; X[:3, 3] = at
    G = {n: X @ C @ M[n] @ Ci for n in B}; K = np.zeros((len(B), 4, 4))
    for n, (i, R0) in B.items(): K[i] = G[n] @ np.linalg.inv(R0)
    out = []
    for f, name, at in [(mesh, None, None)] + (in_pieces(gun, clip, t) if gun else []):
        m = load(f"{ROOT}/data/mesh/{f}.bfm"); v = m["V"].copy(); p = np.c_[v["p"].astype(float), np.ones(len(v))]
        L = np.einsum("nk,nkij->nij", m["W"][:, 4:] / m["W"][:, 4:].sum(1, keepdims=True), K[m["W"][:, :4]]) if name is None else np.broadcast_to(G[name] @ at, (len(v), 4, 4))
        v["p"] = np.einsum("nij,nj->ni", L, p)[:, :3].astype(np.float32)
        for k in ("n", "t"): v[k] = _enc(np.einsum("nij,nj->ni", L[:, :3, :3], _dec(v[k])))
        f0, n0, _ = m["L"][0]; out.append((v, m["C"], [(m["I"][a:a + c], nm) for a, c, nm in m["S"][f0:f0 + n0]]))
    return out


def group(people, out, bounds=None):
    """Several posed people as one unmoving mesh (hangs on the root bone): for pictures of two or more together."""
    m = load(f"{ROOT}/data/mesh/chr_base_tac.bfm"); V, C, I, S = [], [], [], []; nb = at = 0
    for v, c, parts in [x for q in people for x in q]:
        for i, name in parts: I.append(i + nb); S.append((at, len(i), name)); at += len(i)
        V.append(v); C.append(c); nb += len(v)
    V, C, I = np.concatenate(V), np.concatenate(C), np.concatenate(I); W = np.zeros((len(V), 8), np.uint8); W[:, 4] = 255; _write(out, m, V, C, W, I, S, bounds)


# ================================================================ pictures
def private_data(mesh, gun):
    """Folder with links to the real data and the welded mesh."""
    os.makedirs(f"{TMP}/data/mesh", exist_ok=True)
    for f in os.listdir(f"{ROOT}/data"):
        l = f"{TMP}/data/{f}"
        if f == "mesh" or os.path.exists(l): continue
        if os.path.lexists(l): os.remove(l)                                                          # points into a folder that was moved
        os.symlink(f"{ROOT}/data/{f}", l)
    p = f"{TMP}/data/mesh/show.bfm"; merge(mesh, [(gun, "weapon", None)] if gun else [], p); return open(p, "rb").read()


def where(clip, t, bone, off):
    """Point of the posed person in the game's axes (the viewer looks at the middle of the bounds)."""
    import anim_view as A
    F = A.clip_from_file(clip)[0]; M = F[min(int(round(t * 30)), len(F) - 1)]; p = np.zeros(3) if bone == "root" else M[bone][:3, 3]; return np.array((p[0], p[2], -p[1])) + off


def render(shots, out, mesh="chr_base_tac", gun="wpn_rifle_world", strips={}, revive=False):
    raw = private_data(mesh, gun); lines = []; os.makedirs(out, exist_ok=True)
    for name, ((w, h), (clip, t), (bone, off), half, yaw, pitch, fov, light, exposure) in shots.items():
        c = where(clip, t, bone, off); b = bytearray(raw); h3 = np.array((half, min(half, c[1]), half)); struct.pack_into("<6f", b, 28, *(c - h3), *(c + h3)); open(f"{TMP}/data/mesh/show_{name}.bfm", "wb").write(b); dist = half / np.tan(np.radians(fov) / 2) * 1.06
        lines.append(f"view_{name}.png --mesh show_{name} --anim {clip} --at {t} --yaw {yaw} --pitch {pitch} --dist {dist:.3f} --fov {fov} --size {w}x{h} --light {light} --post exposure={exposure},vignette=.25 --quality ultra --out {name}.png")
    for name, (clip, g, times, step, (w, h), yaw) in strips.items():                                  # moments of a clip side by side, later ones further ahead
        n = len(times); a = np.radians(yaw); side = np.array((-np.cos(a), 0, np.sin(a))); mid = (n - 1) / 2; P = [posed(clip, t, g, mesh, at=side * (i - mid) * step) for i, t in enumerate(times)]
        E = np.concatenate([q[0]["p"] for f in P for q in f]).astype(float); e = np.stack([E @ side, E[:, 1]], 1); near = E @ (-np.sin(a), 0, -np.cos(a)); m = (e.min(0) + e.max(0)) / 2; half = 1.
        for _ in range(12):                                                                           # the frame closes around all figures; what is closer to the camera takes more room
            x = (e - m) / (1 - near * np.tan(np.radians(6)) / half)[:, None]; m = m + (x.min(0) + x.max(0)) / 2; r = np.ptp(x, 0) / 2 + (.16, .10); half = max(r[0] * h / w, r[1])
        c = side * m[0] + (0, m[1] + (half - r[1]) * .4, 0); h3 = np.array((half, c[1], half))
        group(P, f"{TMP}/data/mesh/show_{name}.bfm", (c - h3, c + h3)); lines.append(f"base_{name}.png --mesh show_{name} --yaw {yaw} --pitch 3 --dist {half / np.tan(np.radians(6)):.3f} --fov 12 --size {w}x{h} --light store --post exposure=1.5,vignette=.15 --quality ultra --out {name}.png")
    if revive:                                                                                        # one helps the other up: two clips made for each other, 0.60 m apart
        c, h = np.array((.03, .58, -.30)), np.array((.66, .58, .66)); group([posed("revive_friend", .3, None, mesh), posed("revive_helper", .3, gun, mesh, at=(0, 0, -.60), yaw=180)], f"{TMP}/data/mesh/show_revive.bfm", (c - h, c + h))
        lines.append(f"view_revive.png --mesh show_revive --yaw 62 --pitch 9 --dist 3.15 --fov 26 --size 1620x1080 --light store --post exposure=1.5,vignette=.25 --quality ultra --out revive.png")
    # one place in the queue for all pictures; a picture that failed because the graphics memory was full is tried again
    sh = []; q = shlex.quote
    for l in lines:
        name, l = l.split(" ", 1); l, tmp = l.rsplit(" ", 1); tmp, log, done = q(f"{TMP}/{tmp}"), q(f"{TMP}/log.txt"), q(f"{out}/{name}")
        sh.append(f"rm -f {tmp}; for k in 1 2 3 4 5 6; do {q(VIEW)}/view.bin {l} {tmp} > /dev/null 2> {log} < /dev/null; [ -s {tmp} ] && mv {tmp} {done} && echo {done} && break; sleep 5; done")
    open(f"{TMP}/shots.sh", "w").write("\n".join(sh) + "\n"); subprocess.run(["tools/gpu.sh", "light", "bash", f"{TMP}/shots.sh"], cwd=ROOT, env={**os.environ, "BF_DATA": f"{TMP}/data", "BF_SHADERS": f"{VIEW}/shaders"})
    if len(strips) > 1:
        from PIL import Image
        im = [Image.open(f"{out}/base_{n}.png").convert("RGB") for n in strips]; O = Image.new("RGB", (im[0].width, sum(i.height for i in im))); y = 0
        for i in im: O.paste(i, (0, y)); y += i.height
        O.save(f"{out}/base_moves.png")


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda k, d: (lambda i: (a.pop(i), a.pop(i))[1])(a.index(k)) if k in a else d; out = os.path.abspath(opt("--out", f"{ROOT}/art/out/preview/characters")); mesh, gun = opt("--mesh", "chr_base_tac"), opt("--gun", "wpn_rifle_world")
    render({k: v for k, v in SHOTS.items() if not a or k in a}, out, mesh, gun if gun != "none" else None, {k: v for k, v in STRIPS.items() if not a or k in a}, not a or "revive" in a)

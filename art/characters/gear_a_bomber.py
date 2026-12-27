"""Black Friday - the Bomber and the Maniac. The Bomber looks and fights like everybody else; whoever looks closely sees the charges on his backpack. The Maniac has no gun, runs at you and wears them around his chest for everybody to see. The lamp (ga_bomb_lens) stays dark until he is dead, then it blinks.
    python3 art/characters/gear_fit.py bomber --show turn flash
"""
from gear_shapes import *
import gear_a_looter as L, gear_a_troops as TR

Z0, Z1, TALL, THICK = 1.105, 1.335, .165, .0215        # the belt from .. to, the charges


def grid(name, P, m, back=.012, smooth=True):
    """A strip of cloth or tape: the outer face P [rows, cols, 3] with its rim turned in towards the body."""
    a, b, _ = P.shape; V = P.reshape(-1, 3); F = [(j * b + i, j * b + i + 1, (j + 1) * b + i + 1, (j + 1) * b + i) for j in range(a - 1) for i in range(b - 1)]; closed = np.linalg.norm(P[:, 0] - P[:, -1], axis=1).max() < .004
    c = np.array((0, -.008)); inner = V.copy(); d = V[:, :2] - c; l = np.linalg.norm(d, axis=1, keepdims=True); inner[:, :2] = c + d / l * (l - back); n = len(V)
    rim = [(i, i + 1) for i in range(b - 1)][::-1] + [((a - 1) * b + i, (a - 1) * b + i + 1) for i in range(b - 1)]; G = [(p, p + n, q + n, q) if p < b else (p, q, q + n, p + n) for p, q in rim]
    if not closed: G += [(j * b, (j + 1) * b, (j + 1) * b + n, j * b + n) for j in range(a - 1)] + [(j * b + b - 1, j * b + b - 1 + n, (j + 1) * b + b - 1 + n, (j + 1) * b + b - 1) for j in range(a - 1)]
    uv = np.stack([np.tile(np.linspace(0, 4, b), a), np.repeat(np.linspace(0, .5, a), b)], 1); ob = obj(name, np.r_[V, inner], F + G, np.r_[uv, uv], m, smooth); b_ = bmesh.new(); b_.from_mesh(ob.data); bmesh.ops.recalc_face_normals(b_, faces=b_.faces); b_.to_mesh(ob.data); b_.free(); return ob


def stick(M, r, h, m, n=14):
    """One charge: a tube with folded ends, standing in the frame M (its axis = up of M)."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); prof = [(.0, -h / 2), (r * .55, -h / 2 + .001), (r * .90, -h / 2 + .002), (r, -h / 2 + .006), (r, h / 2 - .006), (r * .90, h / 2 - .002), (r * .55, h / 2 - .003), (.0, h / 2 - .003)]
    V = [(q * np.cos(t), z, q * np.sin(t)) for q, z in prof for t in a]; F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]
    ob = obj("stick", place(np.array(V), M), F, np.array([(i / n * 1.0, z / .1) for q, z in prof for i in range(n)]), m); b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(ob.data); b.free(); bevel_normals(ob, 40.); return ob


def wire(P, r, m, n=6, k=22):
    C = spline(np.array(P, float), k); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); V, F = [], []
    u = unit(np.cross(T[0], (.2, .3, 1.)))
    for i in range(k):
        u = unit(u - T[i] * np.dot(u, T[i])); w = np.cross(T[i], u); V += [C[i] + r * (np.cos(a) * u + np.sin(a) * w) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)]
        if i: F += [((i - 1) * n + j, (i - 1) * n + (j + 1) % n, i * n + (j + 1) % n, i * n + j) for j in range(n)]
    ob = obj("wire", V, F, None, m); b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(ob.data); b.free(); return ob


def stuff():
    """What the charges are made of: nothing on him shines or has a bright color."""
    if LOUD: return dict(web=mat("ga_man_web", "chr_shirt", tint=(.030, .030, .032), sheen=.1, tint_from="off", surface="cloth"), charge=mat("ga_man_charge", tint=(.360, .022, .014), rough=.55, metal=0., tint_from="off", surface="cardboard"), tape=mat("ga_man_tape", tint=(.420, .420, .410), rough=.34, metal=.25, tint_from="off", surface="plastic"), case=mat("ga_man_case", tint=(.040, .041, .040), rough=.45, metal=0., tint_from="off", surface="plastic"),
                yellow=mat("ga_man_wire_y", tint=(.70, .50, .05), rough=.45, metal=0., tint_from="off", surface="plastic"), blue=mat("ga_man_wire_b", tint=(.04, .12, .46), rough=.45, metal=0., tint_from="off", surface="plastic"), lamp=stuff_lamp())
    return dict(web=mat("ga_bomb_web", "chr_shirt", tint=(.060, .060, .055), sheen=.1, tint_from="off", surface="cloth"), charge=mat("ga_bomb_charge", tint=(.105, .098, .062), rough=.62, metal=0., tint_from="off", surface="cardboard"), tape=mat("ga_bomb_tape", tint=(.020, .020, .021), rough=.36, metal=0., tint_from="off", surface="plastic"), case=mat("ga_bomb_case", tint=(.050, .052, .048), rough=.50, metal=0., tint_from="off", surface="plastic"),
                yellow=mat("ga_bomb_wire_y", tint=(.40, .27, .035), rough=.45, metal=0., tint_from="off", surface="plastic"), blue=mat("ga_bomb_wire_b", tint=(.05, .11, .33), rough=.45, metal=0., tint_from="off", surface="plastic"), lamp=mat("ga_bomb_lens", tint=(.16, .006, .004), rough=.25, metal=0., emissive_color=(1., .035, .014), emissive_scale=22., tint_from="off", surface="glass"))


LOUD = False        # the Maniac: he does not hide them


def stuff_lamp(): return mat("ga_bomb_lens", tint=(.16, .006, .004), rough=.25, metal=0., emissive_color=(1., .035, .014), emissive_scale=22., tint_from="off", surface="glass")


def lamp_box(f, q, n, up=(0, 0, 1)):
    """The box with the lamp, standing on q and looking along n. Returns its right and its up."""
    s = stuff(); n = unit(n); F = frame_on(q, n, up); u, r = F[:, 2], F[:, 0]; f.add(box(q + n * .015, (.098, .032, .062), F, .004, 2, "bomb_case", s["case"]), "piece", keep=2.)
    f.add(box(q + n * .0325 + u * .006 + r * .026, (.028, .007, .028), F, .003, 2, "bomb_lens", s["lamp"]), "piece", keep=4.); f.add(box(q + n * .0315 + u * .006 - r * .020, (.044, .004, .024), F, .001, 1, "bomb_glass", s["tape"]), "piece", keep=1.5); return r, u


def bomber_a(f, hoodie=("bomber", (.300, .300, .285)), shoes=L.SOOT):
    L.dress(hoodie=hoodie, hood="up", jeans=L.BLACK, half=("black", (.060, .062, .068)), shoes=shoes, sole=L.OFF, knit=("black", (.040, .041, .044)), string=None, patch=(.250, .02, 1.40), patch_out=(1, .35, .5), led=(-.150, .02, 1.50))(f)
    s = stuff(); web, red, tape, yellow, blue = s["web"], s["charge"], s["tape"], s["yellow"], s["blue"]
    ho = next(i["ob"] for i in f.items if i["ob"].name.split(".")[0] == "hoodie"); on_trunk = L.trunk_points(ho); PH = points(ho); W = Surface(PH, [tuple(q.vertices) for q in ho.data.polygons if on_trunk[list(q.vertices)].all()])      # only front and back: no sleeves, no hood
    phi = np.linspace(-1, 1, 61) * np.pi; belt = around(W, phi, np.linspace(Z0, Z1, 9), off=.006, stiff=6); f.add(grid("belt", belt, web), "body"); B = hull(belt)
    # over the shoulders: two straps, from the front of the belt to its back
    for sx in (1, -1):
        G = []
        for t in np.radians(np.linspace(-62, 242, 27)):          # a turn in the plane x = const, front, over the shoulder, back
            c = V3(sx * .098, -.012, 1.33); d = V3(0, np.cos(t), np.sin(t)); q, n, _ = W.ray(c + d * .55, -d, .55)
            if q is None: continue
            G.append([q + d * .008 + V3(k * .021, 0, 0) for k in (-1., -.5, 0., .5, 1.)])
        G = np.array(G); k = np.array((.25, .5, .25)); lift = G.copy()
        for _ in range(3): G[1:-1] = np.where(np.linalg.norm(.25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:] - V3(sx * .098, -.012, 1.33), axis=2, keepdims=True) > np.linalg.norm(lift[1:-1] - V3(sx * .098, -.012, 1.33), axis=2, keepdims=True), .25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:], lift[1:-1])
        a, b, _ = G.shape; V = G.reshape(-1, 3); inner = (G - .008 * unit_rows(G - V3(sx * .098, -.012, 1.33))).reshape(-1, 3); n = len(V); F = [(j * b + i, j * b + i + 1, (j + 1) * b + i + 1, (j + 1) * b + i) for j in range(a - 1) for i in range(b - 1)] + [q for j in range(a - 1) for q in ((j * b, (j + 1) * b, (j + 1) * b + n, j * b + n), (j * b + b - 1, j * b + b - 1 + n, (j + 1) * b + b - 1 + n, (j + 1) * b + b - 1))]
        ob = obj("strap", np.r_[V, inner], F, None, web); b_ = bmesh.new(); b_.from_mesh(ob.data); bmesh.ops.recalc_face_normals(b_, faces=b_.faces); b_.to_mesh(ob.data); b_.free(); f.add(ob, "body")
    # the charges: seven in front, four behind, each standing on the belt
    tops, sticks = [], []; zc = (Z0 + Z1) / 2
    for a in np.radians([-66, -44, -22, 0, 22, 44, 66, 132, 157, 203, 228]):
        d = V3(np.sin(a), np.cos(a), 0); q, n, _ = B.ray(V3(0, -.008, zc) + d * .6, -d, .6)
        if q is None: continue
        o = unit(V3(n[0], n[1], 0) + d); M = at(q + o * (THICK * .86), o); sticks.append(f.add(stick(M, THICK, TALL, red), "piece", keep=2.)); tops.append((np.degrees(a), q + o * THICK, o))
    all_ = Surface(np.concatenate([points(o) for o in sticks]), [tuple(int(v) + n for v in q.vertices) for o, n in zip(sticks, np.r_[0, np.cumsum([len(o.data.vertices) for o in sticks])[:-1]]) for q in o.data.polygons]); both = Surface(np.r_[all_.V, B.V], list(all_.F) + [tuple(int(v) + len(all_.V) for v in q) for q in B.F])
    for z in (zc - .048, zc + .048): f.add(grid("tape", around(both, phi, np.linspace(z - .013, z + .013, 3), off=.0022, stiff=3), tape, back=.006), "body", keep=1.5)
    # the box with the lamp, between the straps on the chest, and the wires
    q, n, _ = W.ray((0., .5, 1.392), (0, -1, 0), .6); n = unit(n + V3(0, 1.2, 0)); rt, up = lamp_box(f, q, n)
    ends = [t for t in tops if abs(t[0]) < 70]
    for i, (a, p, o) in enumerate(ends):
        top = p - o * THICK + V3(0, 0, TALL / 2 - .004); s = q + n * .018 + rt * (.054 if np.dot(rt, o) > .05 else -.054 if np.dot(rt, o) < -.05 else .02) + up * (-.018 + .008 * (i % 4)); out = unit(V3(s[0] - q[0], 0, 0) + 1e-6); mid = (top + s) / 2 + o * (.034 + .006 * (i % 3)) + out * .030 + V3(0, 0, .004 * (i % 3)); f.add(wire([top - V3(0, 0, .006), top + o * .008 + V3(0, 0, .022), mid, s + out * .016 + n * .006, s - out * .012], .0034, yellow if i % 2 else blue), "piece", keep=1.5)


def unit_rows(A): return A / np.linalg.norm(A, axis=-1, keepdims=True)


def bomber_b(f):
    """A soldier like the others. On his backpack: four charges under two strips of tape, and the box with the lamp."""
    TR.LOOKS["assault_a"]["build"](f); s = stuff(); W = f.surface(); z = 1.262; sticks = []
    q0, _, _ = W.ray((0, -.6, z), (0, 1, 0), .6)
    for k in (-1.5, -.5, .5, 1.5): M = at(V3(k * .043, q0[1] - .017, z), (0, -1, 0)); sticks.append(f.add(stick(M, .0205, .150, s["charge"]), "piece", keep=1.5))
    for dz in (-.042, .042): f.add(box(V3(0, q0[1] - .0185, z + dz), (.182, .046, .024), None, .012, 2, "tape", s["tape"]), "piece", keep=1.5)
    q, _, _ = W.ray((0, -.6, z + .108), (0, 1, 0), .6); r, u = lamp_box(f, q + V3(0, .004, 0), (0, -1, .12))
    for i, k in enumerate((-1.5, -.5, .5, 1.5)): top = V3(k * .043, q0[1] - .017, z + .073); e = q + V3(0, -.018, 0) + r * (.05 if r[0] * k > 0 else -.05) + u * (-.012 + .010 * (i % 2)); f.add(wire([top, top + V3(0, -.006, .018), (top + e) / 2 + V3(np.sign(k) * .020, -.018, .004), e], .0032, s["yellow"] if i % 2 else s["blue"], k=14), "piece", keep=1.)


def maniac_a(f):
    """No gun, a yellow hoodie, and around his chest what the others hide: whoever sees him coming knows what he is."""
    global LOUD; LOUD = True
    try: bomber_a(f, hoodie=("maniac", (.560, .330, .022)), shoes=L.OFF)
    finally: LOUD = False


LOOKS = {
    "maniac_a": dict(type="maniac", build=maniac_a, scale=[.98, 1.04], tints=[(1, 1, 1)]),
    "bomber_b": dict(type="bomber", build=bomber_b, scale=[.98, 1.03], tints=TR.LOOKS["assault_a"]["tints"]),
}

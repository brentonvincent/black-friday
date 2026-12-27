"""Blender half of the kit.
blender -b --factory-startup -P art/characters/gear_p_kit/uv.py -- garments              unwraps the draped garments along their sewing seams -> src/uv.npz (format of base_src/uv.npz)
                                                                 -- unwrap in.npz out.npz   unwraps low meshes: in  <n>_V, <n>_F, <n>_seam (vertex pairs); out <n>_uv (faces, 3, 2) in metres
                                                                 -- frames in.npz out.npz   exact normals and tangents of low meshes: in <n>_V, <n>_F, <n>_uv; out <n>_N, <n>_T, <n>_S per corner
"""
import bpy, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CH = os.path.dirname(HERE); SRC = os.path.join(HERE, "src"); sys.path[:0] = [HERE, CH, os.path.join(CH, "..", "lib")]
_src = open(os.path.join(CH, "base_uv.py")).read(); _src = _src[:_src.rindex("\nmain()")]; _ns = {"__file__": os.path.join(CH, "base_uv.py"), "__name__": "base_uv_tools"}; exec(compile(_src, "base_uv.py", "exec"), _ns)          # its tools without its main()
label_edges, islands, poly_area, area3, upright, pack, unwrap = (_ns[k] for k in ("label_edges", "islands", "poly_area", "area3", "upright", "pack", "unwrap"))


def cut_cols(d, grps, col, mod):
    S = set()
    for q, c, g in zip(d["Q"], d["rc"], d["grp"]):
        if g not in grps: continue
        for i in range(4):
            j = (i + 1) % 4
            if c[i, 0] % mod == col and c[j, 0] % mod == col and q[i] != q[j]: S.add((min(int(q[i]), int(q[j])), max(int(q[i]), int(q[j]))))
    return S


def seams(d): return label_edges(d["Q"], d["grp"].tolist()) | cut_cols(d, ("C",), 20, 40) | cut_cols(d, ("SR", "SL"), 13, 20) | cut_cols(d, ("LR", "LL"), 0, 24)


def garments(names=("jacket", "vest")):
    parts, met, save = {}, {}, {}
    for n in names:
        d = dict(np.load(f"{SRC}/{n}.npz")); uv, isl = unwrap(n, d, seams); A3 = area3(d["P0"].astype(float)[d["Q"]]); st = np.sqrt(poly_area(uv) / np.maximum(A3, 1e-12)); ok = A3 > 1e-7; print(f"{n}: {isl.max() + 1} islands, stretch {np.percentile(st[ok], 5):.2f}..{np.percentile(st[ok], 95):.2f}", flush=True)
        g = d["grp"]; arm = lambda k: str(g[np.flatnonzero(isl == k)[0]]); up = lambda k, q: np.array((-.70, 0, .71)) if arm(k) == "SR" else np.array((.70, 0, .71)) if arm(k) == "SL" else np.array((0, 0, 1.)); parts[n] = (upright(uv, isl, d["P0"].astype(float), d["Q"], up), isl)
    out = pack(parts, .0030); tot = 0
    for n, uv in out.items(): a0 = poly_area(parts[n][0]).sum(); a1 = poly_area(uv).sum(); m = np.sqrt(a0 / a1); save[f"{n}_uv"] = uv.astype(np.float32); save[f"{n}_m"] = np.float32(m); save[f"{n}_isl"] = parts[n][1]; tot += a1; print(f"  {n}: {m * 1000 / 2048:.3f} mm per texel at 2048, {a1 * 100:.1f} % of the sheet", flush=True)
    np.savez_compressed(f"{SRC}/uv.npz", **save); print(f"{tot * 100:.0f} % used")


def names_of(z): return [k[:-2] for k in z.files if k.endswith("_V")]


def unwrap_low(src, dst):
    z = np.load(src); out = {}
    for n in names_of(z):
        V, F = z[f"{n}_V"].astype(float), z[f"{n}_F"]; S = z[f"{n}_seam"] if f"{n}_seam" in z.files else np.zeros((0, 2), int); cut = {(min(a, b), max(a, b)) for a, b in S.tolist()}; me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name="uv"); ob = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(ob)
        for e in me.edges: e.use_seam = tuple(sorted(e.vertices)) in cut
        bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.02); bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=.02, iterations=60); bpy.ops.object.mode_set(mode="OBJECT"); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, F.shape[1], 2); bpy.data.objects.remove(ob); isl = islands(F, cut); a3 = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
        for k in range(isl.max() + 1): m = isl == k; s = np.sqrt(a3[m].sum() / max(poly_area(uv[m]).sum(), 1e-12)); uv[m] = (uv[m] - uv[m].reshape(-1, 2).mean(0)) * s
        out[f"{n}_uv"] = uv.astype(np.float32); print(f"{n}: {isl.max() + 1} islands")
    np.savez(dst, **out)


def frames(src, dst):
    """Shading is smooth except where <n>_flat says 1 for a face or <n>_sharp lists an edge."""
    z = np.load(src); out = {}
    for n in names_of(z):
        V, F, uv = z[f"{n}_V"].astype(float), z[f"{n}_F"], z[f"{n}_uv"]; me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1).astype(np.float32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update()
        me.calc_tangents(uvmap="UVMap"); g = lambda a, k: (lambda b: (me.loops.foreach_get(a, b), b)[1])(np.empty(len(me.loops) * k, np.float32)).reshape(-1, 3, k); out.update({f"{n}_N": g("normal", 3), f"{n}_T": g("tangent", 3), f"{n}_S": g("bitangent_sign", 1)[..., 0]})
    np.savez(dst, **out)


a = sys.argv[sys.argv.index("--") + 1:]
if a[0] == "garments": garments(tuple(a[1:]) or ("jacket", "vest"))
elif a[0] == "unwrap": unwrap_low(a[1], a[2])
elif a[0] == "frames": frames(a[1], a[2])

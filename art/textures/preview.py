"""Pictures of the materials, with the same math as shaders/material.glsl (building-scale map, wet film, puddles).
  tools/gpu.sh light blender -b --factory-startup -P art/textures/preview.py -- <scene> out.png [key=value ...]        add cpu=1 to stay off the graphics card
Scenes:  aisle wet=0..1            store aisle, eye height, lamps mirrored in the floor
         boards names=a,b,c        sample boards of materials standing on a wet floor
         still                    main materials on simple shapes, standing in a puddle of the store floor
         repeat names=a,b,c        4 x 4 repeats of each tile under a very low lamp (seams, repetition, relief)
Common keys: size=1280x720 spp=96 wet=0"""
import bpy, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex")
a = sys.argv[sys.argv.index("--") + 1:]; SCENE, OUT = a[0], os.path.abspath(a[1]); K = dict(q.split("=", 1) for q in a[2:]); W, H = map(int, K.get("size", "1280x720").split("x")); WET = float(K.get("wet", 0)); MATS = json.load(open(os.path.join(ROOT, "data", "materials", "core.json")))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; cy = sc.cycles; cy.samples = int(K.get("spp", 96)); cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 6; cy.sample_clamp_indirect = 6; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
if "cpu" not in K:
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; cy.device = "GPU"
else: sc.render.threads_mode = "FIXED"; sc.render.threads = int(K.get("threads", 8))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = K.get("look", "AgX - Medium High Contrast"); sc.view_settings.exposure = float(K.get("ev", 0)); sc.render.image_settings.file_format = "PNG"
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (.35, .45, .6, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = float(K.get("sky", .02))

class G:
    """Tiny helper: arithmetic on node sockets."""
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.n = s.t.nodes; s.l = s.t.links; s.n.clear()
    def new(s, kind, **k): q = s.n.new(kind); [setattr(q, a, b) for a, b in k.items()]; return q
    def put(s, sock, v):
        if hasattr(v, "is_output") or isinstance(v, bpy.types.NodeSocket): s.l.new(v, sock)
        else: sock.default_value = v
    def m(s, op, *v, clamp=False): q = s.new("ShaderNodeMath", operation=op, use_clamp=clamp); [s.put(q.inputs[i], x) for i, x in enumerate(v)]; return q.outputs[0]
    def add(s, a, b): return s.m("ADD", a, b)
    def mul(s, a, b): return s.m("MULTIPLY", a, b)
    def sub(s, a, b): return s.m("SUBTRACT", a, b)
    def mix(s, a, b, t): return s.add(s.mul(a, s.sub(1, t)), s.mul(b, t))
    def smooth(s, lo, hi, x): t = s.m("DIVIDE", s.sub(x, lo), hi - lo, clamp=True); return s.mul(s.mul(t, t), s.sub(3, s.mul(2, t)))
    def scale(s, v, k): q = s.new("ShaderNodeVectorMath", operation="SCALE"); s.put(q.inputs[0], v); s.put(q.inputs["Scale"], k); return q.outputs[0]
    def vmul(s, v, c): q = s.new("ShaderNodeVectorMath", operation="MULTIPLY"); s.put(q.inputs[0], v); s.put(q.inputs[1], c); return q.outputs[0]
    def vadd(s, v, c): q = s.new("ShaderNodeVectorMath", operation="ADD"); s.put(q.inputs[0], v); s.put(q.inputs[1], c); return q.outputs[0]
    def tex(s, ref, uv, raw):
        p = os.path.join(TEX, ref[4:] + ".png"); im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = "Non-Color" if raw else "sRGB"; im.alpha_mode = "CHANNEL_PACKED"; q = s.new("ShaderNodeTexImage", image=im, interpolation="Linear"); s.l.new(uv, q.inputs[0]); return q
    def split(s, c): q = s.new("ShaderNodeSeparateColor"); s.put(q.inputs[0], c); return q.outputs
_M = {}
def material(name, wet=None, uvk=1.0, tint=None, glow=1.0):
    wet = WET if wet is None else wet; key = (name, wet, uvk, tint, glow)
    if key in _M: return _M[key]
    d = MATS[name]; m = bpy.data.materials.new(name); g = G(m); out = g.new("ShaderNodeOutputMaterial"); b = g.new("ShaderNodeBsdfPrincipled"); g.l.new(b.outputs[0], out.inputs[0]); uv = g.scale(g.new("ShaderNodeTexCoord").outputs["UV"], d["uv_scale"] * uvk); geo = g.new("ShaderNodeNewGeometry"); tn = [t * (tint[i] if tint else 1) for i, t in enumerate(d["tint"])]
    alpha = 1.0
    if "albedo" in d: t = g.tex(d["albedo"], uv, False); col = g.vmul(t.outputs[0], tn); alpha = t.outputs[1]
    else: col = g.vmul((1, 1, 1), tn)
    ao = 1.0; ro = d["rough"]; me = d["metal"]
    if "orm" in d: q = g.split(g.tex(d["orm"], uv, True).outputs[0]); ao = q[0]; ro = g.mul(q[1], d["rough"]); me = g.mul(q[2], d["metal"])
    puddle = 0.0; cav = 1.0; wl = d.get("wet", 0)
    if "macro" in d:
        k = g.tex(d["macro"], g.scale(geo.outputs["Position"], 1 / d["macro_m"]), True); q = g.split(k.outputs[0]); cav = k.outputs[1]; col = g.scale(col, g.mul(g.mul(q[0], 2), g.add(.55, g.mul(.45, cav)))); ro = g.m("MAXIMUM", g.m("MINIMUM", g.add(ro, g.sub(q[1], .5)), 1), .03); puddle = g.mul(g.smooth(0, .2, g.sub(q[2], 1 - wet)), wl)
    ao = g.mul(ao, cav); col = g.scale(col, g.add(.5, g.mul(.5, ao))); film = wl * .45 * wet
    if wet and wl:
        porous = g.mul(g.m("MULTIPLY", g.sub(ro, .35), 1.6, clamp=True), g.sub(1, me)); col = g.scale(col, g.sub(1, g.mul(.48, g.mul(g.m("MAXIMUM", film * .9, puddle), porous)))); ro = g.mix(ro, g.m("MAXIMUM", .1, g.mul(ro, .42)), film * .75); ro = g.mix(ro, .035, puddle)
    nrm = None
    if "normal" in d:
        q = g.new("ShaderNodeNormalMap"); g.l.new(g.tex(d["normal"], uv, True).outputs[0], q.inputs["Color"]); st = d.get("normal_scale", 1) * (1 - .35 * film); g.put(q.inputs["Strength"], g.mul(st, g.sub(1, g.mul(puddle, .96))) if wet and wl and "macro" in d else st); g.l.new(q.outputs[0], b.inputs["Normal"])
    g.put(b.inputs["Base Color"], col); g.put(b.inputs["Roughness"], ro); g.put(b.inputs["Metallic"], me); b.inputs["IOR"].default_value = 1.5
    if d.get("clearcoat"): b.inputs["Coat Weight"].default_value = d["clearcoat"]; b.inputs["Coat Roughness"].default_value = .08
    if d.get("sheen"): b.inputs["Sheen Weight"].default_value = d["sheen"] * .5
    if d.get("emissive_scale"):
        if "emissive" in d: g.l.new(g.tex(d["emissive"], uv, False).outputs[0], b.inputs["Emission Color"])
        else: b.inputs["Emission Color"].default_value = (*d.get("emissive_color", (1, 1, 1)), 1)
        b.inputs["Emission Strength"].default_value = d["emissive_scale"] * glow
    mode = d.get("mode", "opaque")
    if mode in ("mask", "blend"): g.put(b.inputs["Alpha"], g.m("GREATER_THAN", alpha, .5) if mode == "mask" else alpha)
    if mode == "glass": b.inputs["Transmission Weight"].default_value = .9; g.put(b.inputs["Alpha"], .55)
    _M[key] = m; return m
def emit(col, k): m = bpy.data.materials.new("e"); g = G(m); o = g.new("ShaderNodeOutputMaterial"); e = g.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = k; g.l.new(e.outputs[0], o.inputs[0]); return m
def mesh(name, v, f, uv, mat, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f]); u = me.uv_layers.new(name="uv"); u.data.foreach_set("uv", np.asarray(uv, np.float32).ravel()); me.materials.append(mat); me.polygons.foreach_set("use_smooth", [smooth] * len(f)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def plane(x0, y0, x1, y1, z, mat): return mesh("floor", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], mat)
def box(x0, x1, y0, y1, z0, z1, mat):
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]; dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    uv = []; [uv.extend([(0, 0), (s, 0), (s, t), (0, t)]) for s, t in ((dx, dz), (dy, dz), (dx, dz), (dy, dz), (dx, dy), (dx, dy))]; return mesh("box", v, f, uv, mat)
def rect_lamp(x, y, z, sx, sy, col, k): box(x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, z, z + .05, emit(col, k))
def camera(loc, look, lens): c = bpy.data.cameras.new("c"); c.lens = lens; o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); o.location = loc; d = np.array(look) - np.array(loc); o.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(-d[0], d[1])); sc.camera = o; return o
def quad(cx, cy, cz, w, h, yaw, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))): c, s = math.cos(yaw), math.sin(yaw); return mesh("q", [(cx + x * c, cy + x * s, cz + z) for x, z in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))], [(0, 1, 2, 3)], uv, mat)
def sign_uv(n): J = json.load(open(os.path.join(HERE, "sign_atlas.json"))); x, y, w, h = J[n]; return [(x / 4096, 1 - (y + h) / 4096), ((x + w) / 4096, 1 - (y + h) / 4096), ((x + w) / 4096, 1 - y / 4096), (x / 4096, 1 - y / 4096)]

def aisle():
    plane(-20, -8, 20, 48, 0, material("concrete_polished"))
    for i, y in enumerate(np.arange(2, 46, 5.5)):
        for x in (-6.6, 0, 6.6):
            on = not (i in (2, 5) and x == 0); rect_lamp(x, y, 5.6, .28, 2.4, (1, .93, .80) if on else (.02, .02, .02), 16 if on else 1)
    for s in (-1, 1):
        for j in range(9):
            y = 1.5 + j * 5; box(s * 2.2, s * 3.2, y, y + 4.4, 0, 2.1, material("metal_dark"))
            for z in (.18, .58, .98, 1.38, 1.78): box(s * 2.12 if s > 0 else s * 2.4, s * 2.4 if s > 0 else s * 2.12, y + .05, y + 4.35, z, z + .27, material("cardboard"))
    quad(0, 22, 3.6, 5.6, 2.95, 0, material("sign", 0), sign_uv("sign_dept_electronics")); quad(-3.6, 12, 4.0, 3.0, 1.6, .0, emit((1, .05, .03), 5)); rect_lamp(5.0, 7, 3.6, .1, 3.0, (1, .30, .05), 26); rect_lamp(-5.4, 16, 3.4, .1, 3.0, (.1, .55, 1), 18)
    camera((.35, -3.2, 1.68), (.1, 8, .15), 26)
def board(w=.92, h=1.0, r=.22, k=24):
    """A panel that rolls over at the top: flat face, bend with highlight, short lip. Returns profile points (y back, z) and arc length."""
    p = [(0, 0), (0, h - r)] + [(r - r * math.cos(t), h - r + r * math.sin(t)) for t in np.linspace(0, math.pi * .62, k)][1:]; s = np.concatenate([[0], np.cumsum([math.dist(p[i], p[i + 1]) for i in range(len(p) - 1)])]); return p, s
def area(loc, look, w, h, col, k):
    l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.color, l.energy = w, h, col, k; o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc; d = np.array(look, float) - np.array(loc); o.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(-d[0], d[1])); return o
def boards():
    """A sample wall like in a paint shop, mirrored in the wet store floor: every material on a flat face with a rolled top edge, 1 m high."""
    names = K["names"].split(","); cols = int(K.get("cols", 6)); rows = math.ceil(len(names) / cols); plane(-14, -9, 14, 9, 0, material("concrete_polished")); p, s = board(); X = lambda c: (c - (cols - 1) / 2) * 1.08; top = .16 + rows * 1.17
    unit = lambda n: 1.0 if MATS[n]["surface"] in ("concrete", "wood", "cardboard", "dirt", "glass") or n in ("corrugated", "carpet", "shrinkwrap", "metal_rust") else .5
    for i, n in enumerate(names):
        c, r = i % cols, rows - 1 - i // cols; x, y, z = X(c), .06 * r, .16 + r * 1.17; u = 1 / unit(n); m = material(n, 0); v = [(x + dx, y + a, z + b) for a, b in p for dx in (-.46, .46)]; f = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(p) - 1)]; uv = []; [uv.extend([(0, s[j] * u), (.92 * u, s[j] * u), (.92 * u, s[j + 1] * u), (0, s[j + 1] * u)]) for j in range(len(p) - 1)]; mesh(n, v, f, uv, m, True)
        t = bpy.data.curves.new("t", "FONT"); t.body = n; t.size = .078; t.align_x = "CENTER"; o = bpy.data.objects.new("t", t); sc.collection.objects.link(o); o.location = (x, y - .03, z - .098); o.rotation_euler = (math.pi / 2, 0, 0); t.materials.append(emit((1, .90, .74), 1.1))
    w = cols * .54 + .10; dark = emit((.012, .013, .015), 1); [box(-w, w, .06 * r - .02, .9, .16 + r * 1.17 - .15, .16 + r * 1.17 - .002, dark) for r in range(rows)]; box(-w, w, .62, .9, 0, top, dark); C = (0, .2, top * .5)
    area((-w - 2.6, -5.2, top + 1.6), C, 2.4, 2.4, (1, .95, .87), 430); area((w + 3.4, -4.4, 1.9), C, .5, 3.0, (.62, .78, 1), 170); area((-w - 1.6, -.9, top * .55), (w, .1, top * .45), .25, top * 1.1, (1, .97, .92), 330); D = 8.6 if cols <= 6 else 10.6; camera((0, -D - 1.2, 1.05), (0, 0, top * .42), float(K.get("lens", 41)))
def ball(x, y, r, mat, unit=1.0, n=64, z=None):
    """Sphere with its poles left and right, so no pinched point faces the camera."""
    v, uv, f = [], [], []
    for j in range(n + 1):
        for i in range(2 * n + 1): a, b = math.pi * j / n, math.pi * i / n; v.append((x - r * math.cos(a), y - r * math.sin(a) * math.cos(b), (r if z is None else z) + r * math.sin(a) * math.sin(b))); uv.append((a * r / unit, b * r / unit))
    w = 2 * n + 1; F = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(n) for i in range(2 * n)]; return mesh("ball", v, F, [uv[k] for q in F for k in q], mat, True)
def drum(x, y, r, h, mat, unit=1.0, uv=None, z=0, turn=0, n=96, lid=None):
    """Upright cylinder; uv = one rectangle once around (labels), otherwise natural size."""
    v = [(x + r * math.sin(2 * math.pi * i / n + turn), y - r * math.cos(2 * math.pi * i / n + turn), z + q) for q in (0, h) for i in range(n)]; f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; U = (lambda t, q: (uv[0] + (uv[2] - uv[0]) * ((t + .5) % 1.0000001), uv[1] + (uv[3] - uv[1]) * q)) if uv else (lambda t, q: (t * 2 * math.pi * r / unit, q * h / unit)); T = []
    for i in range(n): a, b = (i / n, (i + 1) / n) if not uv else ((i / n + .5) % 1 - .5, (i / n + .5) % 1 - .5 + 1 / n); T += [U(a, 0), U(b, 0), U(b, 1), U(a, 1)]
    mesh("drum", v, f, T, mat, True); m2 = lid or mat; mesh("lid", v[n:], [tuple(range(n))], [((p[0] - x) / unit, (p[1] - y) / unit) for p in v[n:]], m2)
def crate(x, y, w, d, h, yaw, faces, z=0):
    """Box turned by yaw; faces = {front|back|left|right|top: (material, four uv corners or None for natural size)}, front looks at the camera."""
    c, s = math.cos(yaw), math.sin(yaw); P = lambda a, b, q: (x + a * c - b * s, y + a * s + b * c, z + q); X, Y = w / 2, d / 2
    pts = dict(front=[(-X, -Y, 0), (X, -Y, 0), (X, -Y, h), (-X, -Y, h)], back=[(X, Y, 0), (-X, Y, 0), (-X, Y, h), (X, Y, h)], right=[(X, -Y, 0), (X, Y, 0), (X, Y, h), (X, -Y, h)], left=[(-X, Y, 0), (-X, -Y, 0), (-X, -Y, h), (-X, Y, h)], top=[(-X, -Y, h), (X, -Y, h), (X, Y, h), (-X, Y, h)])
    for k, q in pts.items(): m, uv = faces.get(k) or faces["all"]; a, b = (w, h) if k in ("front", "back") else (d, h) if k in ("left", "right") else (w, d); mesh("crate_" + k, [P(*t) for t in q], [(0, 1, 2, 3)], uv or [(0, 0), (a, 0), (a, b), (0, b)], m)
def still():
    """Simple shapes in the main materials on the wet store floor, two store lamps, a red sign and a blue television as side lights."""
    sys.path.insert(0, HERE); import atlas_uv as au
    B = lambda n, **k: material(n, 0, **k); q = lambda r: [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]; card = lambda n, w, h: (B("cardboard_print"), q(au.carton(n, w, h)))
    plane(-9, -7, 9, 4.2, 0, material("concrete_polished")); mesh("wall", [(-9, 2.6, 0), (9, 2.6, 0), (9, 2.6, 5), (-9, 2.6, 5)], [(0, 1, 2, 3)], [(0, 0), (18, 0), (18, 5), (0, 5)], B("cmu_block")); box(-9, 9, 2.54, 2.6, 2.55, 5, emit((.004, .050, .036), 1.0)); box(-9, 9, 2.52, 2.6, 2.50, 2.56, emit((.62, .13, .02), .7))
    su = q(au.sign("logo_sign")); quad(0, 2.50, 3.25, 4.4, 1.1, 0, material("sign_mask", 0), su)
    def pack(id, x, y, yaw, z=0): w, h, d = au.pkg_size(id); u = au.pkg_box(id); crate(x, y, w, d, h, yaw, {k: (B("pkg"), u[k]) for k in ("front", "back", "left", "right", "top")}, z)
    def can(id, x, y, turn=0, z=0): d, h, _ = au.pkg_size(id); g = B("metal_galv"); drum(x, y, d / 2, h, B("pkg"), uv=au.pkg(id, "label"), z=z + .006, turn=turn); [drum(x, y, d / 2 + .0015, .006, g, z=z + zz, turn=turn) for zz in (0, h + .006)]
    crate(-1.62, .95, .86, .62, .62, .16, dict(all=(B("cardboard"), None), front=card("overvue_tv", .60, .46))); crate(-1.55, .92, .56, .44, .42, -.10, dict(all=(B("cardboard"), None), front=card("value_center", .52, .40)), .62)
    crate(1.62, 1.02, .80, .62, .14, -.14, dict(all=(B("wood_pallet"), None))); [crate(1.62 + a * math.cos(-.14), 1.02 + a * math.sin(-.14), .10, .62, .10, -.14, dict(all=(B("wood_pallet"), None)), .14) for a in (-.35, 0, .35)]; crate(1.62, 1.02, .80, .62, .022, -.14, dict(all=(B("wood_pallet"), None)), .24); drum(1.62, 1.0, .27, .74, B("metal_rust"), 1.0, z=.262, turn=.7, lid=B("metal_rust"))
    ball(0, .62, .40, B("chrome"), .5); ball(-.80, .22, .27, B("leather"), .5); ball(.80, .24, .27, B("metal_brushed"), .5); ball(-.30, -.42, .155, B("plastic_tint", tint=(.62, .045, .03)), .5); ball(1.32, -.30, .17, B("rubber"), .5); ball(-1.34, -.26, .18, B("metal_galv"), .5)
    pack("honey_hoopla", .34, -.30, -.20); pack("loud_chips", .60, -.18, .22); can("has_beens", .16, -.66, .15); can("soup_yesterday", .30, -.62, -.25); can("chili_forecast", .235, -.64, .05, .122)
    for x, y in ((-1.7, -.6), (1.5, .4)): rect_lamp(x, y, 3.7, .24, 2.6, (1, .945, .85), 15)
    rect_lamp(-4.6, .2, 2.2, .1, 2.2, (1, .06, .03), 20); box(4.4, 4.45, -1.6, .4, .8, 2.0, emit((.12, .42, 1), 10)); area((0, -4.6, 3.2), (0, .4, .4), 3.0, 1.2, (1, .96, .90), 60)
    e = bpy.data.objects.new("e", None); sc.collection.objects.link(e); camera((.10, -3.75, .92), (0, .1, .50), float(K.get("lens", 40))); c = sc.camera.data; c.dof.use_dof = True; c.dof.focus_distance = 3.9; c.dof.aperture_fstop = 5.6; [setattr(o, "parent", e) for o in list(sc.collection.objects) if o is not e]; e.location = (float(K.get("ox", 1.75)), float(K.get("oy", 6.6)), 0)
def repeat():
    names = K["names"].split(","); cols = int(K.get("cols", 4)); rows = math.ceil(len(names) / cols); mod = 1.04
    for i, n in enumerate(names): c, r = i % cols, i // cols; x, y = c * mod, -r * mod; u = 4 / MATS[n]["uv_scale"]; mesh(n, [(x, y, 0), (x + 1, y, 0), (x + 1, y + 1, 0), (x, y + 1, 0)], [(0, 1, 2, 3)], [(0, 0), (u, 0), (u, u), (0, u)], material(n))
    l = bpy.data.lights.new("s", "SUN"); l.energy = float(K.get("sun", 5)); l.angle = .01; o = bpy.data.objects.new("s", l); sc.collection.objects.link(o); o.rotation_euler = (math.radians(float(K.get("low", 76))), 0, math.radians(38)); wd.node_tree.nodes["Background"].inputs[1].default_value = .25
    c = camera((0, 0, 10), (0, 0, 0), 50); c.data.type = "ORTHO"; c.location = ((cols * mod - .04) / 2, 1 - (rows * mod - .04) / 2, 10); c.rotation_euler = (0, 0, 0); c.data.ortho_scale = max(cols * mod - .04, (rows * mod - .04) * W / H)
dict(aisle=aisle, boards=boards, still=still, repeat=repeat)[SCENE](); sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print("[preview]", OUT)

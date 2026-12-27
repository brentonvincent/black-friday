"""Shows the retail props the way players will meet them. Pictures go to art/out/preview/retail/.
  tools/gpu.sh light blender -b --factory-startup -P art/props/retail_scenes.py -- aisle|front|title [out.png] [width height samples]
  tools/gpu.sh light blender -b --factory-startup -P art/props/retail_scenes.py -- sheets [turn_cart ...]     turntables of the hero props
RV_CPU=1 renders small and slow on the processor instead."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retail_view as V
from retail_view import *
SHOW = os.path.join(ROOT, "art", "out", "preview", "retail"); WARM, COLD = (1, .80, .58), (.55, .70, 1)

def wet_floor(x0, x1, y0, y1, mat, wet, n=.35, scale=.45):
    """Floor with puddles: vertex color B is wetness, the same rule as in the game."""
    nx, ny = int((x1 - x0) / n), int((y1 - y0) / n); P = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0) for j in range(ny + 1) for i in range(nx + 1)]; F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new("f"); me.from_pydata(P, [], F); u = me.uv_layers.new(name="UVMap"); c = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); from mathutils import noise
    for l in me.loops: p = P[l.vertex_index]; u.data[l.index].uv = (p[0], p[1]); q = noise.fractal(Vector((p[0] * scale, p[1] * scale, 3.1)), 1, 2, 4) * .5 + .5; c.data[l.index].color = (1, .10 + .25 * q, max(0, min(1, wet[0] + (q - .5) * wet[1])), 1)
    me.materials.append(material(mat)); o = bpy.data.objects.new("f", me); bpy.context.scene.collection.objects.link(o)
def wall(x0, x1, y, z, mat, facing=1):
    me = bpy.data.meshes.new("w"); P = [(x0, y, 0), (x1, y, 0), (x1, y, z), (x0, y, z)]; me.from_pydata(P, [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="UVMap"); c = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    for l in me.loops: p = P[l.vertex_index]; u.data[l.index].uv = (p[0], p[2]); c.data[l.index].color = (.9, .3, 0, 1)
    me.materials.append(material(mat)); o = bpy.data.objects.new("w", me); bpy.context.scene.collection.objects.link(o)
def fog(lo, hi, density, tint=(.75, .82, .95)):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.location = [(a + b) / 2 for a, b in zip(lo, hi)]; o.scale = [b - a for a, b in zip(lo, hi)]; m = bpy.data.materials.new("fog"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); v = nt.nodes.new("ShaderNodeVolumeScatter"); v.inputs["Density"].default_value = density; v.inputs["Color"].default_value = (*tint, 1); v.inputs["Anisotropy"].default_value = .45; nt.links.new(v.outputs[0], out.inputs["Volume"]); o.data.materials.append(m); o.display_type = 'WIRE'
def spot(loc, target, energy, cone, color=COLD, size=.3, blend=.35):
    l = bpy.data.lights.new("s", 'SPOT'); l.energy = energy; l.color = color; l.spot_size = math.radians(cone); l.spot_blend = blend; l.shadow_soft_size = size; o = bpy.data.objects.new("s", l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def point(loc, energy, color, size=.08):
    l = bpy.data.lights.new("p", 'POINT'); l.energy = energy; l.color = color; l.shadow_soft_size = size; o = bpy.data.objects.new("p", l); bpy.context.scene.collection.objects.link(o); o.location = loc; return o
def off(o):
    """A dead lamp: same mesh, tubes without glow."""
    o.data = o.data.copy()
    for i, m in enumerate(o.data.materials):
        if m.name.startswith("lamp_"): o.data.materials[i] = material("metal_white")
    return o
def lamp(x, y, z=6.32, on=True, energy=210, yaw=0, color=WARM, chain=True):
    o = put("lamp_highbay", (x, y, z), yaw)
    if chain and exists("arch_lamp_chain"): put("arch_lamp_chain", (x, y, z), yaw)
    if on: light((x, y, z - .20), (x, y, 0), energy, (1.2, .3), color)
    else: off(o)
    return o
def exists(n): return os.path.exists(os.path.join(ROOT, "data", "mesh", n + ".bfm"))
def roof(y0, y1, z=8.6, x=11):
    wall_ = bpy.data.meshes.new("r"); P = [(-x, y0, z), (-x, y1, z), (x, y1, z), (x, y0, z)]; wall_.from_pydata(P, [], [(0, 1, 2, 3)]); u = wall_.uv_layers.new(name="UVMap"); [setattr(u.data[l.index], "uv", P[l.vertex_index][:2]) for l in wall_.loops]; c = wall_.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER'); [setattr(d, "color", (.8, .3, 0, 1)) for d in c.data]; wall_.materials.append(material("corrugated")); o = bpy.data.objects.new("r", wall_); bpy.context.scene.collection.objects.link(o)
    for n, step, rot in (("arch_joist_16", 2.0, 0), ("arch_girder_12", 8.0, 0)):
        if not exists(n): continue
        lo, hi = bounds(n); cz = z - .06 - float(hi[2]); yy = y0 + 1
        if n == "arch_joist_16":                             # joists run along Y, one every 2 m
            for i in range(int(2 * x / 2) + 1): [put(n, (-x + 2 * i, y + 8, cz), 0) for y in np.arange(y0, y1, 16)]
        else:
            while yy < y1: [put(n, (a - float(lo[0] + hi[0]) / 2, yy, 6.6 - float(lo[2])), 0) for a in (-6, 6)]; yy += step

def aisle(out, w, h, spp):
    """Grocery aisle after the stampede: two rows of ten sections, half of the lamps dead, a moon shaft through the roof."""
    fresh(); world((.30, .42, .66), .035); wet_floor(-11, 11, -26, 10, "concrete_polished", (.95, 1.7)); roof(-26, 10); wall(-11, 11, -25, 8.6, "cmu_block")
    R = "shelf_cereal_loot shelf_snacks shelf_cereal shelf_cans shelf_snacks_loot shelf_bottles shelf_bottles_loot shelf_cans_loot shelf_cereal shelf_empty".split(); Q = "shelf_cans shelf_bottles_loot shelf_cans_loot shelf_snacks_loot shelf_bottles shelf_cereal_loot shelf_snacks shelf_cans shelf_empty shelf_cereal_loot".split()
    for i in range(10):
        y = 5.9 - i * 1.225; put(R[i], (1.92, y, 0), 90); put(Q[i], (-1.92, y, 0), -90)
        if i > 4: put(R[(i + 3) % 10], (5.7, y, 0), 90); put(Q[(i + 5) % 10], (-5.7, y, 0), -90)
    for x in (1.92, -1.92, 5.7, -5.7): put("shelf_end", (x, 5.9 - 9.5 * 1.225 - .23, 0), 180)
    for i in range(6): put(("shelf_home", "shelf_books", "shelf_toys_a_loot", "shelf_electro_loot", "shelf_auto", "shelf_home_loot")[i], (6.4 - i * 1.225, -13.6, 0), 0)
    put("pallet_boxes_b", (.95, -9.1, 0), 8); put("pallet_tvs", (-1.0, -9.6, 0), -14); put("pallet_boxes_a", (-2.9, -9.0, 0), 30); [put(n, (x, -21.5, 0), 0) for n, x in (("rack_full_a", -5.6), ("rack_full_b", -2.8), ("rack_full_a", 0), ("rack_full_b", 2.8), ("rack_full_a", 5.6))]
    put("sign_aisle_2", (0, -1.0, 4.25), 0); put("sign_dept_grocery", (0, -10.2, 4.3), 0); put("banner_blackfriday", (-4.4, -12.0, 3.7), 4)
    put("cart", (-.62, 3.0, 0), 152); put("cart", (.62, -2.5, .27), rot=(0, 90, 24)); put("shelf_fallen", (.25, -5.6, 0), 14)
    for n, x, y, a in (("debris_a", .52, 3.7, 30), ("flyer_pile", .28, 1.8, 0), ("debris_d", -.55, .75, 140), ("debris_c", .55, -.55, 60), ("debris_b", -.45, -1.7, 200), ("debris_a", -.35, -3.7, 110), ("glass_shards", .35, 5.05, 0), ("debris_b", .1, -7.6, 20), ("box_crushed", 1.02, 2.55, 40), ("box_b", -1.0, -.6, 65), ("box_c", .92, .62, 12), ("wetfloor_sign", -.86, 1.2, 200)): put(n, (x, y, .001), a)
    lamp(0, -2.6, energy=520); lamp(0, 5.6, energy=230); lamp(0, -7.6, on=False); lamp(0, -13.6, energy=430); lamp(-5.6, -4.4, energy=300); lamp(5.6, 1.0, on=False); lamp(5.6, -9.0, energy=280); lamp(-5.6, -17, energy=260); lamp(5.6, -18, energy=220)
    o = put("lamp_highbay", (.35, 1.6, 5.7)); o.rotation_euler = (math.radians(6), math.radians(38), .3); off(o); [put("duct_run", (-3.9, y, 6.1), 90) for y in (5.2, 2.2, -.8, -3.8, -6.8)]; [put("sprinkler_run", (1.3, y, 6.35), 90) for y in (5, 2, -1, -4, -7)]
    spot((-4.4, -.6, 8.45), (.5, 1.0, 0), 5200, 17, COLD, .3, .5); spot((4.4, -9.6, 8.45), (-.4, -7.0, 0), 4200, 20, COLD, .3, .5); put("lamp_emergency", (3.4, -24.9, 3.6), 0); point((3.4, -24.6, 3.5), 60, (1, .10, .05)); put("exit_sign", (-3.4, -24.9, 3.0), 0); point((-3.4, -24.6, 3.0), 8, (1, .2, .12)); light((0, 11, 4.4), (0, 0, 1.2), 60, 4.0, COLD)
    fog((-11, -25, 0), (11, 10, 8.4), .0042); camera((.30, 7.35, 1.60), (-.08, -2.0, 1.28), 24, dof=(6.0, 5.6)); render(out, w, h, spp, exposure=.40)

def front_(out, w, h, spp):
    """Checkout lanes from the store side, customer service behind the camera's right shoulder, machines at the wall."""
    fresh(); world((.30, .42, .66), .035); wet_floor(-14, 14, -20, 9, "concrete_polished", (.90, 1.7)); roof(-20, 9, x=14); wall(-14, 14, -13.5, 8.6, "arch_green" if "arch_green" in defs() else "cmu_block")
    for i, n in enumerate((4, 3, 2, 1)): x = 6.6 - i * 3.5; put("checkout_lane" if n == 1 else f"checkout_lane_{n}", (x, 0, 0), 180); put("impulse_rack" if i % 2 else "shelf_end", (x, 2.35, 0), 0)
    put("sign_dept_checkout", (1.2, -.6, 4.3), 0); put("vending_drink", (-.2, -12.9, 0), 0); put("vending_drink", (-1.4, -12.9, 0), 0); put("claw_machine", (3.1, -12.9, 0), 0); put("claw_head", (3.13, -12.85, 1.72)); put("atm", (4.6, -13.0, 0), 0); put("photo_booth", (-3.4, -12.95, 0), 0); put("trash_can", (1.4, -13.0, 0), 0)
    put("cart", (1.25, 1.5, 0), 26); put("cart_row", (-6.6, -9.6, 0), 90); put("cart_row", (-6.6, -10.4, 0), 90); put("basket_stack", (-1.9, 3.0, 0), 20); put("poster_stand", (.9, -3.9, 0), 12)
    for n, x, y, a in (("debris_b", 1.9, 3.7, 30), ("flyer_pile", -1.7, 1.2, 80), ("debris_d", 1.45, -1.0, 0), ("debris_a", 5.0, 3.6, 60), ("debris_c", -2.0, -3.6, 20), ("box_open", 2.65, 4.4, 150), ("debris_b", 4.6, -5.6, 50), ("wetfloor_sign", -1.55, 4.1, 188), ("box_b", 1.15, -5.6, 30), ("glass_shards", -.6, 4.6, 0)): put(n, (x, y, .001), a)
    lamp(3.1, .6, energy=420); lamp(-3.9, .6, on=False); lamp(-3.9, -7, energy=330); lamp(3.1, -7, on=False); lamp(8.6, -5, energy=260)
    light((-.8, -12.3, 1.1), (-.8, 0, .2), 26, (1.6, 1.6), (.75, .85, 1)); point((3.1, -12.5, 1.5), 14, (.62, .80, 1)); point((-3.4, -12.3, 1.8), 10, (1, .45, .62)); point((4.6, -12.4, 1.5), 5, (.4, .7, 1)); spot((6, 5.6, 8.45), (.2, 1.8, 0), 4200, 20); spot((-9, -3.4, 8.45), (-2.2, -4.2, 0), 4200, 18); light((0, 10, 4), (0, 0, 1), 60, 4, COLD); fog((-14, -13.4, 0), (14, 9, 8.4), .0040); camera((-.10, 7.4, 1.66), (.25, -3.0, 1.22), 24, dof=(6, 5.6)); render(out, w, h, spp, exposure=.6)

def title(out, w, h, spp):
    fresh(); world((.20, .28, .42), .05); wet_floor(-14, 14, -26, 8, "asphalt_wet", (.75, 1.2), .3, .55); put("cart_title", (.35, .05, 0), 118); f = put("flyer_hero", (-.72, 1.02, .004), 16)
    put("flyer_pile", (1.7, -1.4, .002), 40); put("box_crushed", (2.0, -2.2, 0), 30); put("debris_b", (-1.5, -2.6, .002), 10); put("cart", (-2.3, -4.6, .27), rot=(0, 90, 70)); put("cart_row", (3.4, -6.0, 0), 70)
    light((-2.6, 2.4, 2.6), (.2, 0, .5), 46, 1.2, (.62, .76, 1)); light((3.6, -2.8, 2.4), (0, 0, .6), 120, 1.6, (1, .74, .48)); point((-3.6, -5.0, .35), 210, (1, .07, .03), .25); light((0, -13, 5.5), (0, 0, .5), 900, (9, 2.2), (1, .80, .56)); light((-1.4, 1.9, .9), (-.75, 1.05, 0), 5, .5, (.75, .85, 1))
    fog((-14, -26, 0), (14, 8, 7), .020); camera((-.95, 2.75, .74), (.12, -.1, .47), 34, dof=(2.6, 3.2)); render(out, w, h, spp, exposure=.35)

ALL4, TWO = (25, 115, 205, 295), (28, 205)
SHEETS = dict(                                               # turntables: file name -> (meshes, turning angles, height of the picture)
    turn_cart=("cart", ALL4, 720), turn_cart_title=("cart_title", ALL4, 720), turn_machines=("claw_machine vending_drink atm photo_booth", TWO, 640), turn_checkout=("checkout_lane checkout_lane_7", (30, 210), 620), turn_kiosk=("kiosk_service", (28, 208), 720),
    turn_carts=("cart_row cart_corral", (40, 220), 520), turn_fallen=("shelf_fallen shelf_empty", (24, 204), 620),
    turn_pallets=("pallet_boxes_a pallet_boxes_b pallet_wrap pallet_tvs", TWO, 560), turn_cartons=("box_a box_b box_c box_open box_crushed pallet", TWO, 380), turn_panel=("breaker_panel laptop_gun laptop_tech", (20, 60, 200), 720), turn_racks=("rack_full_a rack_full_b rack_pallet", (25,), 900),
    turn_shelves_a=("shelf_cereal shelf_cans shelf_bottles shelf_snacks shelf_cleaning shelf_pet shelf_pharmacy", (24,), 620), turn_shelves_b=("shelf_toys_a shelf_toys_b shelf_home shelf_books shelf_garden shelf_auto shelf_electro", (24,), 620),
    turn_shelves_loot=("shelf_cereal_loot shelf_cans_loot shelf_bottles_loot shelf_snacks_loot shelf_cleaning_loot shelf_toys_a_loot shelf_home_loot shelf_electro_loot", (24,), 560), turn_debris=("debris_a debris_b debris_c debris_d flyer_pile glass_shards", (0,), 420), turn_small=("poster_stand wetfloor_sign trash_can fire_ext basket_stack impulse_rack shelf_end", (25,), 620))
WALL = [["sign_dept_" + n for n in ("grocery", "electronics", "home", "toys", "garden")], ["sign_dept_" + n for n in ("auto", "apparel", "pharmacy", "checkout")] + ["exit_sign", "lamp_emergency"], [f"sign_aisle_{i}" for i in range(1, 7)], [f"sign_aisle_{i}" for i in range(7, 13)], ["lamp_highbay", "banner_blackfriday", "security_cam"]]
def sheets(only):
    if not only or "turn_signs" in only: hung(os.path.join(SHOW, "turn_signs.png"), WALL, 1920, 1200, 96)
    for n, (m, v, h) in SHEETS.items():
        if not only or n in only: turn(os.path.join(SHOW, n + ".png"), m.split(), 1920, h, samples=96, views=v, lift=.62 if n == "turn_debris" else .30)

if __name__ == "__main__" and "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]; q = a[2:] if len(a) > 2 else []
    if a[0] == "sheets": sheets(a[1:])
    else: dict(aisle=aisle, front=front_, title=title)[a[0]](os.path.abspath(a[1]) if len(a) > 1 else os.path.join(SHOW, a[0] + ".png"), int(q[0]) if q else 1920, int(q[1]) if len(q) > 1 else 1080, int(q[2]) if len(q) > 2 else 160)

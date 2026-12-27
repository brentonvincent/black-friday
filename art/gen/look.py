"""Clay turntable of a mesh: blender -b -P look.py -- in.glb out.png [views]"""
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index("--")+1:]; src, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
lo = mathutils.Vector((1e9,)*3); hi = -lo
for o in obs:
    for c in o.bound_box:
        w = o.matrix_world @ mathutils.Vector(c); lo = mathutils.Vector(map(min, lo, w)); hi = mathutils.Vector(map(max, hi, w))
cen = (lo+hi)/2; size = max(hi-lo)
m = bpy.data.materials.new("clay"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.42,.40,.38,1); b.inputs["Roughness"].default_value = .6
for o in obs: o.data.materials.clear(); o.data.materials.append(m); o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.shade_smooth()
s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
s.cycles.device = 'GPU'; s.cycles.samples = 48; s.cycles.use_denoising = True
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.35,.38,.42,1); w.node_tree.nodes["Background"].inputs[1].default_value = .5
def light(loc, e, sz, col):
    l = bpy.data.lights.new("l", 'AREA'); l.energy = e; l.size = sz; l.color = col; o = bpy.data.objects.new("l", l); s.collection.objects.link(o); o.location = cen + mathutils.Vector(loc)*size; o.rotation_euler = (cen - o.location).to_track_quat('-Z','Y').to_euler()
light((-1.2,-1.4,1.3), 130*size*size, .8*size, (1,.95,.9)); light((1.6,-.6,.6), 45*size*size, 1.2*size, (.7,.8,1)); light((.3,1.7,1.2), 90*size*size, .8*size, (1,1,1))
c = bpy.data.cameras.new("c"); c.type = 'ORTHO'; c.ortho_scale = size*1.12; co = bpy.data.objects.new("c", c); s.collection.objects.link(co); s.camera = co
s.render.resolution_x = 560; s.render.resolution_y = 900; s.render.image_settings.file_format = 'PNG'
c.ortho_scale = max((hi-lo).z*1.06, (hi-lo).x*1.06*900/560) 
views = [0, 45, 90, 180]
for i, d in enumerate(views):
    r = math.radians(d); co.location = cen + mathutils.Vector((math.sin(r), -math.cos(r), .0))*size*3; co.rotation_euler = (cen-co.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath = f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)

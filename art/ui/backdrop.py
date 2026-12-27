"""Backdrops for the pictures of the HUD, shops and menus (tests/test_ui.cpp): the real store map with a gun in view, path traced in Blender.
It runs the map's own art/map/preview.py for the scene and only adds the gun and a flashlight. The game never loads these pictures.
tools/gpu.sh light blender -b --factory-startup -P art/ui/backdrop.py -- --view name:camera[:gun[:light]],... --size 1920x1080 --spp 96 --out folder [--off 1,2,...]"""
import math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); PRE = os.path.join(HERE, "..", "map", "preview.py"); __file__ = PRE
exec(compile(open(PRE).read(), PRE, "exec"))
GUN = {"rifle": (["wpn_rifle", "wpn_rifle_bolt", "wpn_rifle_mag"], (.105, -.135, -.23)), "pistol": (["wpn_pistol", "wpn_pistol_slide", "wpn_pistol_mag"], (.09, -.12, -.42)), "shotgun": (["wpn_shotgun", "wpn_shotgun_pump"], (.105, -.14, -.25)), "smg": (["wpn_smg", "wpn_smg_mag"], (.105, -.135, -.25))}
def view(name, camera, gun="", light="0", *_):
    c = [float(q) for q in camera.split("/")] if "/" in camera else list(CAMS[camera]); x, y, z, yaw, pitch, fov = c; fov = max(fov, math.radians(58)); extra = []
    cam.location = (x, -z, y); cam.rotation_euler = (math.pi / 2 + pitch, 0, yaw); cam.data.angle_y = fov; bpy.context.view_layer.update(); base = cam.matrix_world.copy()
    if gun:
        parts, off = GUN[gun]; here = base @ Matrix.Translation(off) @ Matrix.Rotation(math.radians(2.2), 4, "Y") @ Matrix.Rotation(math.radians(.6), 4, "X") @ CI
        for q in parts: o = bpy.data.objects.new(q, mesh(q)); o.matrix_world = here; o.color = (1, 1, 1, 1); sc.collection.objects.link(o); extra.append(o)
    if float(light) > 0:
        L = bpy.data.lights.new("torch", "SPOT"); L.energy = float(light); L.spot_size = math.radians(46); L.spot_blend = .8; L.shadow_soft_size = .015; L.color = (1, .95, .86); o = bpy.data.objects.new("torch", L); o.matrix_world = base @ Matrix.Translation((.16, -.03, -.6)); sc.collection.objects.link(o); extra.append(o)
    shot(name, x, y, z, yaw, pitch, fov)
    for o in extra: bpy.data.objects.remove(o)
for v in opt("--view", "").split(","):
    if v: view(*v.split(":"))

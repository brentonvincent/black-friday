"""All pictures in art/out/preview/creatures: beauty shots and gait sheets, rendered from the finished game files.
  python3 -B art/creatures/beauty.py plan <work>/shots.json                                                                    writes the shot list
  tools/gpu.sh light blender -b --factory-startup -P art/creatures/shot.py -- <work>/shots.json [name ...]                      renders (rows of the sheets go to <work>)
  <helper python> -B art/creatures/beauty.py sheets <work>                                                                     puts the rows together with labels"""
import json, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); PREV = os.path.join(ROOT, "art", "out", "preview", "creatures")
DOG = dict(mesh="chr_dog", skel="dog"); BOT = dict(mesh="chr_robodog", skel="robodog"); ALLY = dict(BOT, mesh="chr_robodog_ally")
GUN = [dict(socket="gun", mesh="wpn_smg", parts=["wpn_smg_mag", "wpn_smg_bolt"])]
ROT = lambda ally=False, blur=True: [dict(socket=f"rotor_{i}", mesh="drone_rotor", spin=(37, 118, 64, 151)[i]) for i in range(4)] + ([dict(socket=f"rotor_{i}", mesh="drone_rotor_blur") for i in range(4)] if blur else [])
HELI = [dict(socket="rotor", mesh="heli_rotor", spin=24), dict(socket="tailrotor", mesh="heli_tailrotor", spin=30, axis="X")]
WARM, COOL = [1, .80, .56], [.50, .68, 1]
# rows of a sheet: name -> (item, clip, times, spacing, height of the picture in meters)
ROWS = {
    "dog_walk": (DOG, "walk", [i * .80 / 6 for i in range(6)], 1.55, 1.22), "dog_trot": (DOG, "trot", [i * .4667 / 6 for i in range(6)], 1.55, 1.22), "dog_run1": (DOG, "run", [i * .35 / 12 for i in range(6)], 1.62, 1.22), "dog_run2": (DOG, "run", [i * .35 / 12 for i in range(6, 12)], 1.62, 1.22),
    "dog_leap": (DOG, "leap", [.02, .12, .24, .38, .50, .66], 1.62, 1.50), "dog_bite": (DOG, "bite", [.05, .16, .24, .36, .50, .70], 1.55, 1.22), "dog_death": (DOG, "death", [.05, .30, .50, .75, 1.05, 1.69], 1.62, 1.22),
    "bot_walk": (BOT, "walk", [i * .60 / 6 for i in range(6)], 1.62, 1.42), "bot_run": (BOT, "run", [i * .3667 / 6 for i in range(6)], 1.70, 1.42), "bot_down": (BOT, "shutdown", [.05, .30, .55, .80, 1.10, 1.49], 1.62, 1.42), "bot_boot": (BOT, "boot", [.05, .50, .90, 1.30, 1.75, 2.30], 1.62, 1.42)}
SHEETS = {"dog_gaits": [("dog_walk", "walk, 1.1 m/s"), ("dog_trot", "trot, 2.8 m/s"), ("dog_run1", "run (gallop), 8.2 m/s"), ("dog_run2", "run, second half")], "dog_attack": [("dog_leap", "leap"), ("dog_bite", "bite"), ("dog_death", "death")], "robodog_moves": [("bot_walk", "walk, 1.8 m/s"), ("bot_run", "run, 5.4 m/s"), ("bot_down", "shutdown"), ("bot_boot", "boot")]}


def aisle(back=-7.4, near=3.7):
    """A real aisle of our store around the subject: floor, shelves on the left and far side, pallets, a column."""
    row = ["shelf_snacks_loot", "shelf_cereal_loot", "shelf_bottles_loot", "shelf_snacks", "shelf_cans_loot", "shelf_cereal", "shelf_snacks_loot", "shelf_cans", "shelf_cereal_loot"]; r = [dict(mesh="arch_floor_22", pos=[0, -2, 0]), dict(mesh="arch_floor_21", pos=[-16, -2, 0]), dict(mesh="arch_floor_21", pos=[0, -18, 0]), dict(mesh="arch_floor_22", pos=[-16, -18, 0])]
    r += [dict(mesh=n, pos=[-2.75, near - 1.22 * i, 0], yaw=90) for i, n in enumerate(row)]                                       # left row, seen at an angle
    r += [dict(mesh=n, pos=[2.0 - 1.22 * i, back, 0], yaw=180) for i, n in enumerate(["shelf_home_loot", "shelf_electro_loot", "shelf_home", "shelf_toys_a_loot"])]
    r += [dict(mesh="pallet_tvs", pos=[.9, back + 1.6, 0], yaw=8), dict(mesh="pallet_boxes_b", pos=[-.65, back + 1.35, 0], yaw=-6), dict(mesh="arch_column", pos=[-1.65, back + .8, 0]), dict(mesh="box_open", pos=[-1.45, -2.9, 0], yaw=30), dict(mesh="box_crushed", pos=[-1.7, .9, 0], yaw=70), dict(mesh="wetfloor_sign", pos=[1.2, -3.6, 0], yaw=200)]
    return r


def lamps(k=1.0, torch=(2.0, 3.3, 1.45), at=(-.1, 0, .5), power=300, wide=44):
    """The dark store: a few tired ceiling lamps, cold light from the front windows, a red emergency lamp far back, and a player's flashlight on the subject."""
    r = [dict(pos=[0, y, 5.8], at=[0, y, 0], power=p * k, size=.7, color=[1, .88, .72]) for y, p in ((1.2, 46), (-4.6, 90), (-9.0, 60))] + [dict(pos=[-5.5, -9, 4.5], at=[-1.5, -4, .5], power=230 * k, size=1.5, color=[.42, .60, 1]), dict(pos=[4.2, -4.6, 2.8], at=[-1.5, -4.5, .8], power=70 * k, size=.5, color=[1, .10, .05])]
    return r + ([dict(pos=list(torch), at=list(at), power=power, spot=wide, size=.035, color=[.93, .97, 1])] if power else [])


def plan(path):
    work = os.path.dirname(os.path.abspath(path)); J = {}
    for n, (it, clip, ts, gap, high) in ROWS.items():
        w = gap * 6; a = "side" if n != "x" else ""; J["row_" + n] = dict(out=f"{work}/row_{n}.png", size=[2400, int(2400 * high / w)], samples=40, env="grey", ortho=w, cam=[8, 0, high / 2 - .10 + .55], at=[0, 0, high / 2 - .10], items=[dict(it, clip=clip, t=t, pos=[0, (i - 2.5) * gap, 0]) for i, t in enumerate(ts)],
            lights=[dict(pos=[5, 5, 6], at=[0, 0, .4], power=900, size=4, color=[1, .97, .92]), dict(pos=[6, -6, 3], at=[0, 0, .4], power=420, size=4, color=[.80, .88, 1]), dict(pos=[-5, 0, 5], at=[0, 0, .4], power=500, size=4)])
    key = lambda x, y, z, p, c=WARM, at=(0, .1, .5), s=.7: dict(pos=[x, y, z], at=list(at), power=p, size=s, color=c)
    J["dog"] = dict(out="dog.png", size=[1700, 1150], samples=112, env="store", ground="none", cam=[1.52, 2.10, .40], at=[.0, .10, .455], lens=57, fstop=3.2, focus=2.2, items=aisle() + [dict(DOG, clip="bark", t=.30, turn={"jaw": [-15, 0, 0]})], lights=lamps(.45, power=900, wide=30, torch=(2.5, 2.6, 1.5), at=(-.1, .1, .5)) + [dict(pos=[-2.0, -1.9, 2.3], at=[0, 0, .6], power=150, size=.8, color=COOL)])
    J["dog_head"] = dict(out="dog_head.png", size=[1700, 1150], samples=128, env="store", ground="none", cam=[.72, 1.60, .69], at=[.03, .60, .655], lens=74, fstop=8, focus=1.32, items=aisle() + [dict(DOG, clip="bark", t=.30, turn={"jaw": [-17, 0, 0]})], lights=lamps(.45, torch=(1.75, 2.3, 1.25), at=(0, .55, .68), power=420, wide=30) + [dict(pos=[-1.4, -.7, 1.7], at=[0, .5, .75], power=26, size=.6, color=COOL)])
    J["dog_run"] = dict(out="dog_run.png", size=[1900, 1050], samples=112, env="store", ground="none", cam=[2.70, 1.62, .36], at=[-.45, -.62, .50], lens=40, fstop=5.6, focus=2.55, items=aisle() + [dict(DOG, clip="run", t=.10, pos=[.30, .22, 0], yaw=-6), dict(DOG, clip="run", t=.235, pos=[-.70, -2.10, 0], yaw=-3), dict(DOG, clip="run", t=.02, pos=[.15, -3.7, 0], yaw=4)], lights=lamps(.55, power=1100, wide=36, torch=(3.1, 2.9, 1.5), at=(-.3, -.2, .55)) + [dict(pos=[-1.9, -3.4, 2.6], at=[-.3, -.4, .5], power=240, size=.9, color=COOL)])
    J["robodog"] = dict(out="robodog.png", size=[1800, 1200], samples=112, env="store", ground="none", cam=[1.78, 2.40, .62], at=[.0, .02, .56], lens=50, fstop=4, focus=2.5, items=aisle() + [dict(BOT, clip="walk", t=.10, attach=GUN, turn={"gun_yaw": [0, 0, -14]})], lights=lamps(.6, power=800, wide=32, torch=(2.7, 2.7, 1.7), at=(-.1, .1, .55)) + [dict(pos=[-2.0, -1.9, 2.3], at=[0, 0, .6], power=170, size=.8, color=COOL)])
    J["robodog_ally"] = dict(out="robodog_ally.png", size=[1800, 1200], samples=112, env="store", ground="none", cam=[1.95, 2.70, .95], at=[-.10, .0, .42], lens=46, fstop=5.6, focus=2.8, items=aisle() + [dict(ALLY, clip="sit", t=.6, pos=[.42, .05, 0], yaw=-10, attach=GUN), dict(ALLY, clip="boot", t=.05, pos=[-.85, -.55, 0], yaw=20)], lights=lamps(.7, power=700, wide=40, torch=(2.7, 2.9, 1.8), at=(-.2, -.1, .4)) + [dict(pos=[-2.0, -2.2, 2.3], at=[0, 0, .5], power=170, size=.8, color=COOL)])
    J["drone"] = dict(out="drone.png", size=[1800, 1100], samples=112, env="store", ground="none", cam=[1.05, 1.55, 1.28], at=[-.06, -.05, 1.50], lens=50, fstop=4, focus=1.75, items=aisle() + [dict(mesh="drone", pos=[.12, .10, 1.34], pitch=-8, roll=5, yaw=6, attach=ROT()), dict(mesh="drone_ally", pos=[-.85, -.95, 1.66], pitch=-4, roll=-6, yaw=-26, attach=ROT(True))], lights=lamps(.6, power=420, wide=34, torch=(2.3, 2.2, 1.2), at=(0, 0, 1.5)) + [dict(pos=[-1.8, -1.6, 2.9], at=[0, 0, 1.5], power=150, size=.7, color=COOL)])
    J["heli"] = dict(out="heli.png", size=[1900, 1150], samples=112, env="night", ground="none", sky=.6, fog=.0045, fog_size=90, cam=[9.6, 12.2, 8.2], at=[.3, -.6, 11.2], lens=44, items=[dict(mesh="heli", pos=[0, 0, 10], pitch=-6, roll=5, yaw=6, attach=HELI + [dict(socket="rope_r", mesh="rope"), dict(socket="rope_l", mesh="rope")])], lights=[dict(pos=[-15, -16, 19], at=[0, 0, 11], power=8500, size=5, color=[.42, .60, 1]), dict(pos=[13, 13, 21], at=[0, 1, 11], power=1900, size=5, color=[.60, .74, 1]), dict(pos=[7, 8, 1], at=[0, 1, 11], power=520, size=3, color=[1, .55, .28]), dict(pos=[.6, 4.45, 10.0], at=[5.2, 14.5, 0], power=9000, spot=16, size=.08, color=[.86, .93, 1])])
    json.dump(J, open(path, "w")); print(path, len(J), "shots:", " ".join(J))


def sheets(work):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf" if os.path.exists("/usr/share/fonts/TTF/DejaVuSans.ttf") else "/usr/share/fonts/liberation/LiberationSans-Regular.ttf", 26); os.makedirs(PREV, exist_ok=True)
    for n, rows in SHEETS.items():
        if not all(os.path.exists(f"{work}/row_{r}.png") for r, _ in rows): continue
        im = [(Image.open(f"{work}/row_{r}.png").convert("RGB"), label) for r, label in rows]; W = Image.new("RGB", (im[0][0].width, sum(i.height for i, _ in im) + 6 * (len(im) - 1)), (30, 30, 32)); y = 0
        for i, label in im: W.paste(i, (0, y)); ImageDraw.Draw(W).text((16, y + 10), label, fill=(236, 234, 226), font=f); y += i.height + 6
        W.save(os.path.join(PREV, n + ".png")); print(n, W.size)


if __name__ == "__main__": plan(sys.argv[2]) if sys.argv[1] == "plan" else sheets(sys.argv[2])

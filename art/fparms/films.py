#!/usr/bin/env python3
"""Films of the hands in the real game: every gun through everything it does, and everything the hands do besides guns.
    python3 art/fparms/films.py build/<role>/blackfriday [rifle pistol ... hands helped] [--fov 100] [--night] [--only-script]
One film per name -> art/out/preview/fparms/<name>.mp4 and <name>.jpg with single frames of it (4 a second). A film takes one to five minutes,
depending on what else the graphics card has to do."""
import glob, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, "art/out/preview/fparms")
#         name in the shop       extras shown             rounds  automatic  seconds a shot  reload  empty  draw
GUNS = {
    "pistol": ("stocking_stuffer", "suppressor laser", 15, 0, .16, 1.45, 1.85, .40), "mpistol": ("impulse_buy", "reddot", 22, 1, .062, 1.55, 2.05, .42), "revolver": ("price_check", "", 6, 0, .38, 2.7, 2.9, .50),
    "smg": ("express_lane", "holo suppressor", 30, 1, .074, 1.95, 2.45, .50), "rifle": ("assembly_required", "reddot", 30, 1, .084, 2.05, 2.65, .60), "hrifle": ("night_shift", "scope grip", 30, 1, .102, 2.35, 3.0, .66),
    "shotgun": ("doorbuster", "", 8, 0, .80, .55 * 3, .55 * 7 + .75, .60), "lmg": ("bulk_buy", "", 100, 1, .076, 5.0, 5.7, .95), "sniper": ("layaway", "", 5, 0, 1.32, 2.9, 3.5, .85),
    "crossbow": ("rain_check", "", 1, 0, 1.0, 1.75, 1.75, .70), "blaster": ("dart_blaster", "", 12, 0, .36, 2.6, 2.8, .70)}
HEAD = "load store 7\nset preset high\nset size 1280x720\nset hud off\nset fov {fov}\nstart\ngod\nwave 1 prep\nwait .5\n"
PLACE = "teleport -13 0 16 20 -2\n"


def gun(name):
    shop, extra, rounds, auto, shot, reload, empty, draw = GUNS[name]; s = PLACE + f"give {shop} {extra}\nwait 1.6\n"; big = rounds > 50

    def fire(n, aimed=0):
        t = ("hold aim\nwait .6\n" if aimed else "")
        t += f"hold fire\nwait {n * shot:.2f}\nrelease fire\n" if auto else "".join(f"press fire\nwait {shot}\n" for _ in range(n))
        return t + ("wait .25\nrelease aim\nwait .4\n" if aimed else "wait .3\n")
    if big: s += fire(rounds - 24)                                                                            # nobody wants to watch a hundred rounds go
    s += "film FILM 30\nwait .5\n" + fire(min(3, rounds) if not auto else 6, 1); emptied = f"wait {empty + .7:.2f}\n"; topped = f"press reload\nwait {reload + .45:.2f}\n"; look = "press inspect\nwait 3.0\n"
    s += emptied + look + fire(1) + emptied if rounds < 2 else fire(24) + emptied + look + fire(14) + topped if big else topped + look + fire(rounds) + emptied
    s += "teleport -20 0 12 -90 -3\nwait .2\nhold forward\nwait .9\nhold sprint\nwait 1.0\npress crouch\nwait .9\nrelease all\nwait .5\n"   # walk, run, slide
    s += "press jump\nwait .9\nhold crouch\nwait .6\nrelease crouch\nwait .3\npress melee\nwait .75\n"
    return s + f"press weapon_next\nwait {.9 + draw:.2f}\npress weapon_next\nwait {.7 + draw:.2f}\n"


HANDS = """give assembly_required holo
give stocking_stuffer
press weapon_next
teleport -17.9 0 11 90
look at -19.4 .8 11
wait 1.4
film FILM 30
wait .3
hold use
wait .4
pan 68 -36 .5
hold forward
wait 1.4
release forward
wait .3
release use
wait .7
teleport -14.3 0 18.9 -90 -10
wait .3
hold forward
wait .2
hold jump
wait .9
release all
wait .5
""" + PLACE + """give frags 4
give claymores 2
wait .4
hold frag
wait .9
release frag
wait .7
press claymore
wait 1.3
money 5000
teleport vending:1 1.0
wait .3
hold use
wait .7
release use
wait 2.2
""" + PLACE + """give scan
wait .3
press callin_q
wait 1.4
god off
give medkit
give health 45
press medkit
wait 2.4
god
friend ahead 1.2 down
wait .2
look at -13.45 .4 14.85
hold use
wait 3.3
release use
wait .5
blackout
teleport breaker:1 1.1
wait .8
hold use
wait 3.4
release use
wait .8
blackout off
teleport -20 0 12 -90 -3
wait .3
god off
kill me
wait 1.4
press fire
wait .3
press fire
wait .3
hold forward
wait .8
release forward
press reload
wait 2.2
"""


def helped(game):
    """Being helped up takes a friend: two copies of the game play helped.txt, and the film runs as fast as it happened."""
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([os.path.join(ROOT, "tools/two.sh"), game, os.path.join(ROOT, "art/fparms/helped.txt"), "--size", "960x540", "--out", d], capture_output=True, text=True)
        p = sorted(glob.glob(d + "/**/h[0-9][0-9]*.png", recursive=True))
        if r.returncode or len(p) < 2: sys.exit("helped: " + (r.stdout + r.stderr).strip()[-600:])
        fps = (len(p) - 1) / (os.path.getmtime(p[-1]) - os.path.getmtime(p[0])); os.mkdir(d + "/f")
        for i, x in enumerate(p): os.rename(x, f"{d}/f/{i:03d}.png")
        mp4 = os.path.join(OUT, "helped.mp4"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", f"{fps:.3f}", "-i", d + "/f/%03d.png", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-r", "30", mp4], stdin=subprocess.DEVNULL)
        print(f"helped {len(p)} pictures, {fps:.1f} a second, {mp4}", flush=True); sheet(mp4)


def sheet(mp4): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", "fps=4,scale=480:-1,tile=8x12", "-frames:v", "1", "-q:v", "3", mp4[:-3] + "jpg"], stdin=subprocess.DEVNULL)


def main():
    a = sys.argv[1:]; opt = [x for x in a if x.startswith("--")]; fov = "80"
    if "--fov" in a: i = a.index("--fov"); fov = a[i + 1]; del a[i:i + 2]
    a = [x for x in a if not x.startswith("--")]; game = a[0]; names = a[1:] or [*GUNS, "hands", "helped"]; os.makedirs(OUT, exist_ok=True); tmp = os.environ.get("TMPDIR", "/tmp")
    for n in names:
        if n == "helped": helped(game); continue
        s = HEAD.format(fov=fov) + ("blackout\nset auto_light on\n" if "--night" in opt else "") + (HANDS if n == "hands" else gun(n)) + "film off\n"; name = n + ("_night" if "--night" in opt else "") + (f"_fov{fov}" if fov != "80" else "")
        p = os.path.join(tmp, f"fp_{name}.txt"); open(p, "w").write(s)
        if "--only-script" in opt: print(p); continue
        mp4 = os.path.join(OUT, name + ".mp4"); r = subprocess.run([os.path.join(ROOT, "tools/film.sh"), p, mp4, game], capture_output=True, text=True); os.remove(p); print(name, (r.stdout + r.stderr).strip().replace("\n", " | ")[-300:], flush=True)
        for line in r.stdout.splitlines():                                                                    # the single pictures are big and no longer needed
            if line.startswith("pictures: "): subprocess.run(["rm", "-rf", os.path.dirname(line.split()[1])])
        sheet(mp4)


if __name__ == "__main__": main()

"""Two short films from the real game, without a window: the dogs (through the player's eyes, from the side, then at a quarter of the speed)
and the robot dog (shot down, rebooted by the player, follows him, shoots a looter). `stills` takes two pictures of the dogs in a dark store.
  python3 art/creatures/film.py <program, for example build/app/blackfriday> [dogs] [robodog] [stills]      -> art/out/preview/creatures/film_dogs.mp4, film_robodog.mp4, game_dogs_dark.png, game_dogs_player_view.png
When the enemies get new habits, the cameras and waiting times below may need a new look."""
import glob, os, shutil, subprocess, sys, tempfile
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = "art/out/preview/creatures"
HEAD = "load store {}\nset preset high\nset size 1280x720\nstart\ngod\nset hud off\nwave 1 prep\nwait 1\n"
SIDE = HEAD.format(1) + """teleport 19.5 0 20.5 0 -5
wait 1
spawn dog 1 at 19.3 0 4.5
spawn dog 1 at 20.1 0 1.9
spawn dog 1 at 18.7 0 -0.6
cam 15.7 0.80 17.6 -90 -5 58
wait 1.5
film W/side 60
wait 3.3
film off
"""
EYES = HEAD.format(3) + """give rifle
teleport 21.0 0 20.5 8 -4
blackout
wait 2.5
spawn dog 1 at 18.3 0 7.0
spawn dog 1 at 17.4 0 3.6
film W/eyes 30
wait 0.35
""" + "pan enemy 0.15\n" * 14 + "film off\n"
PACK = HEAD.format(3).replace("1280x720", "1920x1080") + """give rifle
teleport 19.5 0 20.5 0 -5
blackout
wait 2.5
spawn dog 1 at 19.3 0 11.5
spawn dog 1 at 20.4 0 10.6
spawn dog 1 at 18.6 0 9.4
wait 0.25
"""
STILLS = PACK + "film W/still 20\n" + "pan enemy 0.1\n" * 5 + "freeze\nfilm off\ncam 18.3 0.42 19.0 -14 -1 44\nwarm 40\nshot W/dark.png\nfreeze off\ncam off\nfilm W/still2 20\npan enemy 0.1\npan enemy 0.1\nfilm off\n"
ROBOT = HEAD.format(3) + """give rifle
teleport 20.3 0 20.0 0 -5
blackout
wait 2.0
spawn robodog 1 at 19.9 0 14.4
wait 0.1
cam 17.0 0.7 15.0 -82 -4 46
film W/down 30
wait 1.2
kill robodog
wait 1.7
film off
walk 20.1 16.0
look robodog
hold use
wait 4.0
cam 17.2 0.7 15.2 -76 -3 46
film W/boot 30
wait 1.4
release use
wait 2.6
walk 20.6 19.2
wait 1.0
film off
spawn looter 1 at 19.4 0 6.5
cam 18.7 0.85 18.7 -17 -4 50
film W/fight 30
wait 3.0
film off
"""


def shoot(prog, w, name, text):
    for l in text.splitlines():
        if l.startswith("film W/"): os.makedirs(os.path.join(w, l.split()[1][2:]), exist_ok=True)
    f = os.path.join(w, name + ".txt"); open(f, "w").write(text.replace("W/", w + "/")); r = subprocess.run(["tools/gpu.sh", "light", prog, "--script", f], capture_output=True, text=True); print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l or " failed" in l)[-600:])


def join(w, pics, out):
    d = os.path.join(w, "seq_" + out); os.makedirs(d)
    for i, p in enumerate(pics): os.symlink(p, f"{d}/f{i:05d}.png")
    o = f"{OUT}/{out}.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", d + "/f%05d.png", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-threads", "4", o], stdin=subprocess.DEVNULL, check=True); print(o, len(pics), "pictures", f"{len(pics) / 30:.1f} s", f"{os.path.getsize(o) / 1e6:.1f} MB")


if __name__ == "__main__":
    prog, what = sys.argv[1], sys.argv[2:] or ["dogs", "robodog"]; os.makedirs("build/scratch", exist_ok=True); w = tempfile.mkdtemp(prefix="film_dogs.", dir=os.path.abspath("build/scratch")); P = lambda n: sorted(glob.glob(f"{w}/{n}/f*.png"))
    try:
        if "dogs" in what: shoot(prog, w, "s_eyes", EYES); shoot(prog, w, "s_side", SIDE); a = P("side"); join(w, P("eyes") + a[::2] + [p for p in a[6:132] for _ in range(2)], "film_dogs")
        if "robodog" in what: shoot(prog, w, "s_robot", ROBOT); join(w, P("down") + P("boot") + P("fight"), "film_robodog")
        if "stills" in what: shoot(prog, w, "s_stills", STILLS); shutil.copy(w + "/dark.png", OUT + "/game_dogs_dark.png"); shutil.copy(P("still2")[1], OUT + "/game_dogs_player_view.png"); print(OUT + "/game_dogs_dark.png, game_dogs_player_view.png")
    finally: shutil.rmtree(w)

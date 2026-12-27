#!/usr/bin/env python3
"""Every player once on the floor and once as his helper, in light and in a blackout: four copies of the game in one room, seen from outside.

    ~/gen3d/.venv/bin/python -B art/characters/gear_p_kit/pictures/revive_all_four.py [build/<role>]        -> shots/people/revive_all_four.png, about 90 s"""
import os, shutil, subprocess, sys
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); B = sys.argv[1] if len(sys.argv) > 1 else "build/gear_players"; T = f"{R}/build/pictures.{os.getpid()}"; N = ["Sam", "Alex", "Kim", "Lee"]; ROOM = '"Sam\'s store" "mop-bucket-27"'
PAIRS = ((1, 0), (0, 1), (3, 2), (2, 3))                                                             # who helps, who is on the floor


def scene(dark):
    """The helper looks to +X, the one on the floor lies in front of him. The camera belongs to somebody who has nothing to do."""
    L = ["load store 7", f"Sam:  host {ROOM}", "wait 1"] + [x for i, n in enumerate(N[1:]) for x in (f"{n}: join {ROOM}", f"meet in{i}")] + ["wait until players == 4 60", "Sam:  start", "wait until phase == Prep 30", "Sam:  set hud off", "Alex: set hud off", "Sam:  wave 1 prep", "Sam:  give assembly_required", "Sam:  player 1 give impulse_buy", "Sam:  player 2 give doorbuster", "Sam:  player 3 give bulk_buy", "wait .5"] + (["Sam:  blackout", "wait 2.5"] if dark else [])
    put = lambda i, x, z, y: f"Sam:  teleport {x} 0 {z} {y} 0" if i == 0 else f"Sam:  player {i} teleport {x} 0 {z} {y}"
    for n, (h, d) in enumerate(PAIRS):
        c = N[1 if 0 in (h, d) else 0]; L += [put(i, -30 - 2 * k, -12, 90) for k, i in enumerate(i for i in range(4) if i not in (h, d))] + ["wait .6"]      # first the spot must be free: whoever is put where somebody stands is shoved aside, out of reach
        L += [put(h, -38.3, -20.2, -90), put(d, -36.35, -20.3, 90), "wait .7", "Sam:  kill me" if d == 0 else f"Sam:  player {d} kill me", f"wait until player{d}.stance == Downed 15", "wait 1.2", f"{N[h]}: look at -36.35 .35 -20.3", f"{N[d]}: look at -37.15 .92 -20.27", "wait .2", f"{N[h]}: hold use", "wait .9"]
        L += [f"{c}: cam -35.1 .55 -22.2 143 3 40", f"{c}: warm 40", f"{c}: shot K{n}", f"{c}: cam off", f"wait until player{d}.stance == Stand 15", f"{N[h]}: release all", "wait .3", f"meet up{n}"]
    return "\n".join(L) + "\n"


def main():
    os.makedirs(T); W = Image.new("RGB", (4 * 500, 2 * 500)); bad = 0
    try:
        for r, dark in enumerate((0, 1)):
            open(f"{T}/{r}.txt", "w").write(scene(dark)); q = subprocess.run(["tools/two.sh", f"{B}/blackfriday", f"{T}/{r}.txt", "--size", "1280x720", "--set", "preset=high", "--out", f"{T}/{r}"], cwd=R, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); bad |= q.returncode; print("\n".join(l for l in q.stdout.splitlines() if "checks," in l or "ERROR" in l), flush=True)
            for c, (h, d) in enumerate(PAIRS): W.paste(Image.open(f"{T}/{r}/K{c}_{'Alex' if 0 in (h, d) else 'Sam'}.png").convert("RGB").crop((280, 0, 1000, 720)).resize((500, 500), Image.LANCZOS), (c * 500, r * 500))
        W.save(f"{R}/shots/people/revive_all_four.png"); print("shots/people/revive_all_four.png")
    finally: shutil.rmtree(T, ignore_errors=True)
    return bad


sys.exit(main())

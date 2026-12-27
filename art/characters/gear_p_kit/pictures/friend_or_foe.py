"""Is a friend recognized at once? Looter, friend and Assault side by side in the real game, 5, 15 and 30 m away, in light, in the beam of the flashlight and in the dark (power out, red emergency lamps only).
    ~/gen3d/.venv/bin/python -B art/characters/gear_p_kit/pictures/friend_or_foe.py [build/<role>]      -> shots/people/friend_or_foe.png, about half a minute
Columns: the four players. Rows: 5 m light, beam, dark; 15 m light, beam, dark; 30 m light, beam, dark. The far ones are enlarged: seen on a screen of 1600 x 900 with a field of view as in the game."""
import glob, json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../..")); B = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(max(glob.glob("build/*/blackfriday"), key=os.path.getmtime))
X, Z = 15., 22.45; NAMES = "Night Manager", "Stocker", "Mechanic", "Camper"; LIGHT = "light", "beam", "dark"; FAR = 5, 15, 30; W, H = 480, 330; CROP = {5: (900, 30), 15: (440, 0), 30: (250, 0)}
sheet = Image.new("RGB", (4 * W, 9 * H)); bad = 0
with tempfile.TemporaryDirectory(dir="build") as T:
    T = os.path.abspath(T)
    for k in range(1, 5):
        d = f"{T}/{k}"; os.mkdir(d); [os.symlink(os.path.abspath(f), f"{d}/{os.path.basename(f)}") for f in glob.glob("data/*") if not f.endswith("outfits.json")]
        j = json.load(open("data/outfits.json")); j["looks"]["player"] = [{"mesh": f"fit_player_{k}"}]; json.dump(j, open(f"{d}/outfits.json", "w"))
        L = ["load store 3", "start", "god all", "set hud off", "wave 1 prep", "wait .5", f"teleport {X - 2} 0 {Z} -90 0", "friend ahead 2", "wait .3", "player 1 give assembly_required"]
        for m in LIGHT:
            L += {"light": [], "beam": ["blackout", "wait 2.5"], "dark": ["press light", "wait .3"]}[m]                      # in a blackout the flashlight comes on by itself
            for a in FAR: L += ["kill all", f"teleport {X - a} 0 {Z} -90 {-6 if a < 8 else -2}", "wait .7", f"spawn looter 1 at {X} 0 {Z - 1.05}", f"spawn assault 1 at {X} 0 {Z + .95}", "wait .45", "freeze", "wait .1", f"shot {d}/{m}_{a}.png", "freeze off"]
        open(f"{d}/s.txt", "w").write("\n".join(L) + "\n"); r = subprocess.run(["tools/gpu.sh", "light", f"{B}/blackfriday", "--data", d, "--script", f"{d}/s.txt", "--size", "1600x900"], capture_output=True, text=True); bad |= r.returncode
        for y, (a, m) in enumerate((a, m) for a in FAR for m in LIGHT):
            i = Image.open(f"{d}/{m}_{a}.png").convert("RGB"); w, right = CROP[a]; h = w * H // W; x0, y0 = i.width // 2 - w // 2 + right, i.height // 2 - h // 2 + (40 if a == 5 else 0); i = i.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS); t = ImageDraw.Draw(i); t.rectangle((0, H - 17, 190, H), fill=(0, 0, 0)); t.text((6, H - 15), f"{NAMES[k - 1]}, {a} m, {m}", fill=(235, 235, 235)); sheet.paste(i, ((k - 1) * W, y * H))
os.makedirs("shots/people", exist_ok=True); sheet.save("shots/people/friend_or_foe.png"); print("shots/people/friend_or_foe.png", sheet.size, "exit codes", bad); sys.exit(bad)

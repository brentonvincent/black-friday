#!/usr/bin/env python3
"""A walk through the whole map with a camera: a picture in four directions every three meters, on every floor. Says where it is too dark while the power is on (mean below 25 of 255), and puts these pictures on one sheet.
    python3 art/maps/common/survey.py <map> <program> <folder for the pictures> [--wave 8] [--step 3] [--dark] [--only area] [--set "set preset medium"]
BF_ROOT=<copy> takes the map of a copy. The pictures go through tools/gpu.sh. --dark: with the power cut; then every place must be dark, but show something that glows."""
import argparse, importlib, math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.environ.get("BF_ROOT") or os.path.join(HERE, "..", "..", "..")); SHARED = os.path.abspath(os.path.join(HERE, "..", "..", "..")); SIZE = (480, 270)
def places(name, step, only):
    """Free places on all floors: name of the area, x, height of the floor, z."""
    sys.path[:0] = [os.path.join(HERE, "..", name), HERE]; layout = importlib.import_module("layout"); s = layout.build(write=False); C = layout.C; out = []
    from base import within
    boxes = [(c["c"], c["h"], c["yaw"]) for c in s.colliders if c["tag"] != "clip"]
    def free(x, y, z):
        for c, h, a in boxes:
            if abs(y - c[1]) > h[1] + .15: continue
            dx, dz = x - c[0], z - c[2]
            if abs(dx * math.cos(a) - dz * math.sin(a)) < h[0] + .25 and abs(dx * math.sin(a) + dz * math.cos(a)) < h[2] + .25: return False
        return True
    for n, p, y, kind, area in s.floors:
        if area == "dock" or (only and only != area): continue
        x0, x1, z0, z1 = min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p); nx, nz = max(1, round((x1 - x0) / step)), max(1, round((z1 - z0) / step))
        for i in range(nx):
            for k in range(nz):
                x, z = x0 + (i + .5) * (x1 - x0) / nx, z0 + (k + .5) * (z1 - z0) / nz
                if within(p, x, z) and free(x, y + 1.62, z) and all(math.dist((x, y, z), q[1:4]) > step * .6 for q in out): out.append((area, x, y, z))
    return out
def main():
    a = argparse.ArgumentParser(); a.add_argument("map"); a.add_argument("program"); a.add_argument("folder"); a.add_argument("--wave", type=int, default=8); a.add_argument("--step", type=float, default=3); a.add_argument("--dark", action="store_true"); a.add_argument("--only", default=""); a.add_argument("--set", default="set preset medium"); a.add_argument("--least", type=float, default=25); o = a.parse_args()
    P = places(o.map, o.step, o.only); d = os.path.abspath(o.folder); os.makedirs(d, exist_ok=True); [os.remove(os.path.join(d, f)) for f in os.listdir(d) if f.endswith(".png")]; shots = []
    script = [f"load {o.map} 5", "start", "god", "set hud off", "set auto_light off", o.set, f"wave {o.wave} prep", "wait 22"] + (["blackout cut 900", "wait 6"] if o.dark else []) + ["warm 8"]
    for area, x, y, z in P:
        for yaw in (0, 90, 180, 270): n = f"{len(shots):04d}"; shots.append((area, x, y, z, yaw, n)); script += [f"cam {x:.2f} {y + 1.62:.2f} {z:.2f} {yaw} -4 80", f"shot {d}/{n}.png"]
    open(f"{d}/walk.txt", "w").write("\n".join(script) + "\n"); env = dict(os.environ, XDG_DATA_HOME=f"{d}/home", XDG_CONFIG_HOME=f"{d}/home")
    r = subprocess.run([f"{SHARED}/tools/gpu.sh", "light", o.program, "--headless", "--data", f"{ROOT}/data", "--size", "%dx%d" % SIZE, "--script", f"{d}/walk.txt"], stdout=open(f"{d}/log.txt", "w"), stderr=subprocess.STDOUT, env=env)
    if r.returncode: sys.exit(f"the program ended with {r.returncode}, see {d}/log.txt")
    w, h = 96, 54; light = []
    for i in range(0, len(shots), 200):
        raw = subprocess.run(["magick"] + [f"{d}/{q[5]}.png" for q in shots[i:i + 200]] + ["-resize", f"{w}x{h}!", "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout; light.append(np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3))
    c = np.concatenate(light).astype(float); mean = (c @ [.2126, .7152, .0722])[:, h // 6:h * 5 // 6, w // 8:w * 7 // 8].mean((1, 2)); glow = np.percentile(c.max(3).reshape(len(c), -1), 99.5, axis=1); by = {}
    for q, m, g in zip(shots, mean, glow): by.setdefault(q[0], []).append((m, g, q))
    wrong = [(m, g, q) for L in by.values() for m, g, q in L if (m > 34 or g < 55 if o.dark else m < o.least)]; print(f"{len(P)} places, {len(shots)} pictures, wave {o.wave}{', power cut' if o.dark else ''}")
    for area, L in by.items(): m = [q[0] for q in L]; print(f"  {area:10s} {len(L):4d} pictures, mean {np.mean(m):5.1f}, darkest {min(m):5.1f}, brightest {max(m):5.1f}, {sum(q in wrong for q in L)} not as wanted")
    wrong.sort(key=lambda q: q[0]); [print(f"  {q[0]:10s} x {q[1]:6.1f}  y {q[2]:4.1f}  z {q[3]:6.1f}  looking {q[4]:3d}: mean {m:4.1f}, brightest spot {g:.0f}") for m, g, q in wrong[:40]]
    if wrong: subprocess.run(["montage"] + [f"{d}/{q[5]}.png" for m, g, q in wrong[:48]] + ["-tile", "6x", "-geometry", "320x180+2+2", f"{d}/wrong.jpg"], check=False)
    print("all as wanted" if not wrong else f"{len(wrong)} not as wanted, sheet {d}/wrong.jpg"); return len(wrong) > 0
if __name__ == "__main__": sys.exit(main())

"""Photographs props where they stand in the finished map, with the game itself (no window, no sound).
  python3 art/props/depts_game.py out_folder [mesh ...] [size=960x600] [game=build/app/blackfriday] [views=1] [lamp=1 (blackout, flashlight)] [cols=4]
Finds the best lit free-standing example of every mesh, puts a camera in front of it where nothing is in the way, and writes <mesh>.png and sheet_<n>.png."""
import math, os, subprocess, sys
import numpy as np
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); sys.path.insert(0, os.path.join(ROOT, "art", "map")); os.chdir(ROOT)
import bfio
MINE = """tv_wall tv_fallen demo_table glass_counter service_desk sofa sofa_b armchair bed_display dresser kitchen_island lamp_floor dining_set planter_table tree_pot_a tree_pot_b tent_camp grill fence_panel soil_pallet gun_counter gun_wall bike bike_b ball_bin plush_giant playhouse
car_sedan car_wreck car_hatch car_suv car_pickup delivery_truck van armored_truck car_lift tire_stack tire_rack tool_chest tuneup_bench oil_drum tire_changer wheel_balancer wheel engine_hoist oil_rack pit_grate auto_counter price_board air_compressor
clothes_round clothes_rail clothes_rail_b clothes_heap_a clothes_heap_b mannequin_a mannequin_b fitting_booth shirt_table fridge_door fridge_door_b fridge_door_c freezer_chest produce_stand bread_rack pharm_counter med_shelf chair_row trailer_box forklift pallet_jack strip_curtain conveyor dumpster lamp_post""".split()
def aim(eye, at): d = np.asarray(at, float) - eye; d /= np.linalg.norm(d); return math.degrees(math.atan2(-d[0], -d[2])), math.degrees(math.asin(d[1]))
class Map:
    def __init__(s, path="data/map/store.bfmap"):
        m = bfio.read_map(path); s.names, s.inst, s.col, s.light = m["names"], m["inst"], m["col"], m["light"]; s.X = s.inst["x"].reshape(-1, 3, 4)
        c = s.col; s.c, s.h, s.cy, s.sy, s.ci = c["c"].astype(float), c["h"].astype(float), np.cos(c["yaw"]), np.sin(c["yaw"]), c["inst"]
    def inside(s, P, skip=None, pad=.0):
        """Which points lie in any collision box."""
        d = P[:, None, :] - s.c[None]; x = d[..., 0] * s.cy - d[..., 2] * s.sy; z = d[..., 0] * s.sy + d[..., 2] * s.cy; q = (np.abs(x) < s.h[:, 0] + pad) & (np.abs(d[..., 1]) < s.h[:, 1] + pad) & (np.abs(z) < s.h[:, 2] + pad)
        if skip is not None: q[:, s.ci == skip] = False
        return q.any(1)
    def lit(s, p):
        L = s.light; d = np.linalg.norm(L["pos"] - p, axis=1); return float((L["intensity"] / np.maximum(d, .6) ** 2 * (d < L["radius"])).sum())
    def best(s, name, views=1):
        """[(eye, target, fov)] for the best examples of a mesh."""
        if name not in s.names: return []
        h = bfio.mesh_head(name); lo, hi = h["lo"], h["hi"]; ce, r = (lo + hi) / 2, np.linalg.norm(hi - lo) / 2; car = name.startswith(("car_", "van", "armored", "delivery", "forklift")) and name != "car_lift"; out = []
        for k in np.flatnonzero(s.inst["mesh"] == s.names.index(name)):
            X = s.X[k]; R, t = X[:, :3], X[:, 3]
            if R[1, 1] < .9 * np.linalg.norm(R[1]): continue
            at = R @ ce + t; light = s.lit(at + R @ np.array([0, .2, -.6 * (hi[2] - lo[2])])); found = 0
            for off in ((38, -38, 142, -142, 90) if car else (24, -24, 0, 42, -42, 65, -65)):
                a = math.radians(off); fit = r / math.sin(math.radians(25)) * (.80 if r < 3 else .72)
                for dist in (fit, fit * .8):
                    d = R @ np.array([math.sin(a), 0, -math.cos(a)]); d /= np.linalg.norm(d); eye = at + d * dist; eye[1] = t[1] + min(max(1.25, (hi[1] - lo[1]) * .62), 2.2) if r > .5 else at[1] + dist * .45
                    q = np.linspace(0, 1, 40)[:, None]; end = at + (eye - at) * min(.9, r * .75 / dist); line = end + (eye - end) * q
                    if s.inside(line, k).any() or s.inside(eye[None], None, .15).any(): continue
                    out.append((min(light, 12) - abs(off) * .012 - (dist != fit) * 1.0, tuple(eye), tuple(at), k)); found = 1; break
                if found and views == 1: break
        out.sort(key=lambda o: -o[0]); keep = []
        for o in out:
            if all(np.linalg.norm(np.subtract(o[1], p[1])) > .5 for p in keep): keep.append(o)
            if len(keep) == views: break
        return [(o[1], o[2], -.12 if s.X[o[3]][1, 3] < -.05 else 0.) for o in keep]
def shoot(jobs, folder, size="960x600", game="build/app/blackfriday", lamp=0, extra=(), shaders=None):
    """jobs: [(file name, eye, yaw, pitch, fov)]"""
    os.makedirs(folder, exist_ok=True); L = ["load store 1", "start", "god", "set hud off", "set auto_light off", "wave 1 prep", "wait 1", *extra] + (["blackout"] if lamp else [])
    if lamp: L += ["press light", "wait 0.5"]
    for n, e, y, p, f in jobs:
        L += [f"teleport {e[0]:.3f} {e[1] - 1.62:.3f} {e[2]:.3f} {y:.2f} {p:.2f}", "wait 0.5"] if lamp else [f"cam {e[0]:.3f} {e[1]:.3f} {e[2]:.3f} {y:.2f} {p:.2f} {f}"]
        L += [f"shot {os.path.abspath(folder)}/{n}.png"]
    path = os.path.join(folder, "script.txt"); open(path, "w").write("\n".join(L) + "\n"); env = dict(os.environ); sh = shaders or os.path.join(os.path.dirname(game), "shaders"); env["BF_SHADERS"] = os.path.abspath(sh)
    r = subprocess.run(["tools/gpu.sh", "light", game, "--size", size, "--script", path], env=env, capture_output=True, text=True); bad = [l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l or "failed" in l]; print("\n".join(bad[-6:])); os.remove(path); return r.returncode
def main():
    kw = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a); want = [a for a in sys.argv[2:] if "=" not in a] or MINE; folder = sys.argv[1]; m = Map(); jobs = []; none = []; v = int(kw.get("views", 1))
    for n in want:
        b = m.best(n, v)
        if not b: none.append(n)
        for i, (e, at, fl) in enumerate(b): e = (e[0], fl + 1.64, e[2]) if int(kw.get("lamp", 0)) else e; y, p = aim(np.array(e), at); jobs.append((n + (f"_{i}" if v > 1 else ""), e, y, p, 50))
    if none: print("not placed upright where a camera fits:", *none)
    shoot(jobs, folder, kw.get("size", "960x600"), kw.get("game", "build/app/blackfriday"), int(kw.get("lamp", 0))); C = int(kw.get("cols", 4)); per = C * int(kw.get("rows", 4))
    for i in range(0, len(jobs), per):
        a = [x for j in jobs[i:i + per] for x in ("-label", j[0], os.path.join(folder, j[0] + ".png"))]; subprocess.run(["montage", *a, "-tile", f"{C}x", "-geometry", kw.get("cell", "480x300") + "+3+3", "-background", "#222", "-fill", "#ddd", os.path.join(folder, f"sheet_{i // per}.png")])
    print(len(jobs), "pictures in", folder)
if __name__ == "__main__": main()

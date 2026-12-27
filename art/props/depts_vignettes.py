"""One picture of every department, taken by the game itself in the finished map (no window, no sound).
  python3 art/props/depts_vignettes.py [name ...] [game=build/<yours>/blackfriday] [size=1600x900] [out=art/out/preview/depts] [lamp=1 (power cut, flashlight)] [cols=6]
Writes <name>.png (dark_<name>.png with lamp=1) and an overview sheet. Take them again after a change of the light or of the map."""
import os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import depts_game as g

# name: (eye, looks at, field of view); game coordinates in meters
CAMS = dict(
    electronics=((-30.4, 1.6, -23.2), (-30.8, 1.15, -17.4), 60),
    electronics_counter=((-26.6, 1.6, -25.6), (-30.6, 1.0, -19.6), 66),
    electronics_tables=((-33.8, 1.6, -23.4), (-36.6, 0.7, -26.6), 60),
    beds=((-9.4, 1.62, -21.4), (-14.0, 0.62, -27.0), 64),
    living=((1.0, 1.5, -19.6), (2.9, 0.6, -17.0), 58),
    dining=((8.6, 1.62, -21.6), (5.0, 0.6, -26.6), 64),
    kitchen=((10.4, 1.62, -22.4), (14.6, 0.7, -26.4), 62),
    garden=((45.8, 1.6, -25.6), (41.0, 0.8, -20.6), 62),
    garden_b=((39.5, 1.6, -25.2), (42.2, 0.8, -18.8), 62),
    grills=((27.0, 1.6, -24.0), (23.6, 0.7, -27.2), 60),
    hunting=((32.0, 1.62, -25.8), (34.4, 1.25, -31.2), 62),
    gun_counter=((34.9, 1.6, -28.3), (33.2, 1.05, -31.6), 62),
    camping=((29.6, 1.6, -23.4), (33.0, 0.6, -20.8), 62),
    toys=((-29.4, 1.5, 4.9), (-27.0, 0.75, -2.4), 58),
    toys_b=((-25.0, 1.5, -1.0), (-27.4, 0.6, -6.2), 62),
    bikes=((-44.4, 1.5, 1.0), (-46.9, 0.5, 3.4), 60),
    auto=((-62.6, 1.65, -1.4), (-54.0, 1.25, 2.4), 70),
    auto_bench=((-54.6, 1.6, -6.6), (-53.8, 1.0, -9.8), 62),
    apparel=((31.0, 1.6, 4.0), (26.0, 1.0, 5.8), 58),
    apparel_racks=((32.0, 1.6, -3.8), (35.6, 1.0, -6.4), 58),
    apparel_rails=((42.4, 1.6, 4.4), (39.8, 1.0, 7.6), 62),
    apparel_tables=((33.4, 1.6, 2.8), (29.8, 0.6, -0.4), 60),
    fridges=((-43.4, 1.62, 25.0), (-47.4, 1.12, 17.6), 60),
    frozen=((-32.6, 1.65, 25.9), (-39.4, 0.85, 30.6), 62),
    produce=((-21.0, 1.6, 26.8), (-25.6, 0.7, 29.2), 62),
    bread=((-32.6, 1.6, 28.4), (-28.6, 0.9, 30.4), 62),
    pharmacy=((32.4, 1.62, 17.4), (38.0, 1.15, 22.8), 60),
    pharmacy_wait=((43.6, 1.6, 18.8), (36.6, 1.0, 20.8), 64),
    dock=((-11.0, 1.65, -38.0), (-11.0, 1.4, -48.0), 65),
    forklift=((-0.6, 1.6, -37.6), (3.4, 0.9, -41.0), 58),
    conveyor=((-8.0, 1.65, -36.4), (-12.4, 0.8, -41.4), 62),
    lot=((32.6, 1.6, 65.6), (35.6, 0.8, 60.4), 60),
    lot_front=((-13.6, 1.6, 56.0), (-9.6, 0.8, 50.8), 60),
    lot_truck=((13.6, 1.62, 72.4), (9.0, 1.3, 66.6), 62),
    lot_pickup=((-35.0, 1.62, 56.0), (-28.0, 0.9, 50.0), 62),
    lot_van=((55.4, 1.62, 60.8), (51.6, 1.1, 67.0), 62),
    lot_blue=((-56.0, 1.62, 57.0), (-52.6, 1.2, 65.0), 64),
    armored=((22.6, 1.6, 35.6), (17.4, 1.3, 39.2), 58),
    armored_back=((12.2, 1.55, 34.6), (17.8, 1.3, 39.4), 58),
)
DARK = "electronics toys apparel gun_counter auto living fridges lot_front".split()                                      # the places worth seeing with the flashlight

def main():
    kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); lamp = int(kw.get("lamp", 0)); want = [a for a in sys.argv[1:] if "=" not in a] or (DARK if lamp else list(CAMS)); out = kw.get("out", "art/out/preview/depts"); jobs = []
    for n in want: e, t, f = CAMS[n]; y, p = g.aim(np.array(e, float), np.array(t, float)); jobs.append((("dark_" if lamp else "") + n, e, y, p, f))
    code = g.shoot(jobs, out, kw.get("size", "1600x900"), kw.get("game", "build/app/blackfriday"), lamp); have = [j[0] for j in jobs if os.path.exists(f"{out}/{j[0]}.png")]
    a = [x for n in have for x in ("-label", n, f"{out}/{n}.png")]; subprocess.run(["montage", *a, "-tile", kw.get("cols", "6") + "x", "-geometry", "400x225+3+3", "-background", "#222", "-fill", "#ddd", "-depth", "8", "-quality", "95", f"{out}/{'dark_' if lamp else ''}overview.png"])
    print(f"{len(have)} of {len(jobs)} pictures in {out}"); return code or len(have) < len(jobs)
if __name__ == "__main__": sys.exit(main())

"""Builds the floating base: docs/maps/carrier.py (the plan) + layout.py (collision, markers) + look.py (what one sees) + lights -> data/map/carrier.bfmap, data/mesh/car_*.bfm, the card and the small map.
python3 art/maps/carrier/build.py [--gray] [--keep]      --gray: collision boxes instead of models. --keep: place everything but do not write the models again"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blocks, card, island, kit_concrete, kit_steel, lamps, layout, mats, shell, signs, things
from base import *
def main():
    t = time.time(); s = layout.build("--keep" not in sys.argv)
    mats.write()
    if "--gray" in sys.argv: lamps.colors(s); shell.gray(s, prefix="car_gray")
    else:
        for part in (kit_concrete, kit_steel, things, blocks, lamps, signs, island): part.everything(s)
    if s.write:                                             # models of an older plan go away
        STORE = ("car_hatch", "car_lift", "car_pickup", "car_sedan", "car_suv", "car_wreck")          # real cars: they belong to the store
        for f in os.listdir(MESH_DIR):
            if f.startswith("car_") and f.endswith(".bfm") and f[:-4] not in s.lm and not f.startswith(STORE): os.remove(os.path.join(MESH_DIR, f))
    card.write(); n = s.save(); print(f"{s.id}.bfmap: {len(s.instances)} pieces, {len(s.colliders)} boxes, {len(s.lights)} lamps, {len(s.markers)} markers, {n / 1024:.0f} KB; {len(s.names)} models of our own, {s.tris} triangles, {time.time() - t:.1f} s"); return s
if __name__ == "__main__": main()

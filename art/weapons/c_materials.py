"""Writes data/materials/weapons_c.json from what is painted so far. Plain python, run after painting: python3 art/weapons/c_materials.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex"); WORK = os.path.join(ROOT, "build", "scratch", "weapons_c", "work"); GRAIN_MM = 26.0
# name: (flat color, roughness, metal) until the textures exist, surface kind for sounds and impacts, strength of the glow sheet
ITEMS = dict(wpn_bazooka=([.060, .085, .072], .48, .3, "metal"), wpn_launcher=([.20, .145, .090], .62, .1, "cardboard"), eq_radio=([.030, .030, .032], .55, 0, "plastic", 1.6),
             wpn_double=([.105, .060, .034], .42, .2, "wood"), wpn_autoshotgun=([.050, .048, .048], .46, .5, "metal"),
             wpn_heavypistol=([.16, .155, .15], .40, .8, "metal"), wpn_lever=([.115, .072, .036], .46, .5, "metal"),
             wpn_heavysniper=([.30, .18, .03], .42, .5, "metal"), wpn_quietpistol=([.35, .345, .32], .45, 0, "plastic"),
             wpn_hunting=([.30, .185, .09], .45, .1, "wood"), wpn_semisniper=([.05, .06, .11], .42, .4, "metal"))
IRONS = ("wpn_autoshotgun",)                                             # the raised sights are a material of their own, so that the game can fold them
# plain materials without textures. radio_lamp: the game may raise emissive_scale while somebody talks
BULB = lambda tint, light: dict(tint=tint, rough=.10, metal=0, emissive_color=light, emissive_scale=1.0, surface="glass")                       # fairy lights: glass that shines, brighter than the dots of the sights
PLAIN = dict(wpn_bulb_red=BULB([.30, .012, .010], [1.0, .0, .0]), wpn_bulb_green=BULB([.010, .22, .040], [.0, .62, .035]), wpn_bulb_orange=BULB([.34, .13, .010], [1.0, .20, .0]), wpn_bulb_blue=BULB([.010, .040, .32], [.0, .055, 1.0]),
             wpn_glow_red=dict(tint=[.14, .02, .015], rough=.35, metal=0, emissive_color=[1.0, .06, .03], emissive_scale=.8, surface="glass"), 
             radio_lamp=dict(tint=[.05, .16, .07], rough=.30, metal=0, emissive_color=[.10, 1.0, .28], emissive_scale=1.2, surface="plastic"))


def main():
    p = os.path.join(ROOT, "data", "materials", "weapons_c.json"); old = json.load(open(p)) if os.path.exists(p) else {}; out = {}
    for n, (tint, rough, metal, surf, *glow) in ITEMS.items():
        if os.path.exists(os.path.join(TEX, n + "_orm.png")):
            m = dict(albedo=f"tex/{n}_a", normal=f"tex/{n}_n", orm=f"tex/{n}_orm", surface=surf)
            if glow and os.path.exists(os.path.join(TEX, n + "_e.png")): m.update(emissive=f"tex/{n}_e", emissive_scale=glow[0])
            try: s = json.load(open(os.path.join(WORK, n + ".json"))); m.update(detail="tex/wpn_grain_n", detail_scale=round(s["tex"] / s["info"]["texels_per_mm"] / GRAIN_MM, 2))
            except (OSError, KeyError): m.update({k: v for k, v in old.get(n, {}).items() if k.startswith("detail")})      # work files are gone: keep the grain as it was
        else: m = dict(tint=tint, rough=rough, metal=metal, surface=surf)
        out[n] = m
        if n in IRONS: out[n + "_irons"] = dict(m)
    out.update(PLAIN); open(p + ".tmp", "w").write("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n"); os.replace(p + ".tmp", p); print("materials:", sum("albedo" in v for v in out.values()), "textured of", len(out))


if __name__ == "__main__": main()

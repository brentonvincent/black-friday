"""Writes data/materials/weapons_d.json from what is painted so far. Plain python, run after painting: python3 art/weapons/e_materials.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "data", "tex"); WORK = os.path.join(ROOT, "build", "scratch", "weapons_d", "work"); GRAIN_MM = 26.0
# name: (flat color, roughness, metal) until the textures are in data/tex, surface kind for sounds and impacts, strength of the glow sheet
ITEMS = dict(wpn_burst=([.20, .20, .195], .42, .75, "metal"), wpn_marksman=([.115, .062, .036], .45, .2, "wood"), wpn_minigun=([.30, .30, .295], .40, .6, "metal", .9),
    wpn_carbine=([.10, .09, .06], .45, .2, "metal"), wpn_lightmg=([.24, .13, .06], .50, .2, "metal"), wpn_burstrifle=([.12, .03, .025], .45, .3, "metal"),
    wpn_drumsmg=([.10, .15, .17], .42, .3, "metal"), wpn_heavymg=([.36, .36, .35], .36, .7, "metal"))
IRONS = ("wpn_carbine", "wpn_lightmg", "wpn_burstrifle", "wpn_drumsmg", "wpn_heavymg")                                                      # their raised sights are a piece of their own that can be hidden


def main():
    p = os.path.join(ROOT, "data", "materials", "weapons_d.json"); old = json.load(open(p)) if os.path.exists(p) else {}; out = {}
    for n, (tint, rough, metal, surf, *glow) in ITEMS.items():
        if os.path.exists(os.path.join(TEX, n + "_orm.bft")):
            m = dict(albedo=f"tex/{n}_a", normal=f"tex/{n}_n", orm=f"tex/{n}_orm", surface=surf)
            if glow and os.path.exists(os.path.join(TEX, n + "_e.bft")): m.update(emissive=f"tex/{n}_e", emissive_scale=glow[0])
            try: s = json.load(open(os.path.join(WORK, n + ".json"))); m.update(detail="tex/wpn_grain_n", detail_scale=round(s["tex"] / s["info"]["texels_per_mm"] / GRAIN_MM, 2))
            except (OSError, KeyError): m.update({k: v for k, v in old.get(n, {}).items() if k.startswith("detail")})      # work files are gone: keep the grain as it was
        else: m = dict(tint=tint, rough=rough, metal=metal, surface=surf)
        out[n] = m
        if n in IRONS: out[n + "_irons"] = dict(m)
    open(p + ".tmp", "w").write("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n"); os.replace(p + ".tmp", p); print("materials:", sum("albedo" in v for v in out.values()), "textured of", len(out))


if __name__ == "__main__": main()

"""Writes data/materials/weapons_b.json from what is painted so far. Plain python, run after painting: python3 art/weapons/b_materials.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex"); WORK = os.path.join(ROOT, "build", "scratch", "weapons_b", "work"); GRAIN_MM = 26.0
# name: (flat color, roughness, metal) until the textures exist, surface kind for sounds and impacts, strength of the glow sheet, finest grain on top
M, P = "metal", "plastic"
ITEMS = dict(wpn_shotgun=([.035, .036, .040], .45, .5, M), wpn_lmg=([.060, .055, .045], .48, .4, M), wpn_sniper=([.040, .046, .040], .42, .4, M), wpn_crossbow=([.040, .042, .046], .45, .4, M), wpn_blaster=([.20, .06, .33], .36, 0, P, 1.9), wpn_boxcutter=([.030, .10, .075], .45, .3, M),
             eq_frag=([.070, .078, .036], .55, .2, M), eq_claymore=([.070, .078, .036], .60, 0, P, 5.0), eq_medkit=([.62, .61, .56], .45, 0, P), eq_pills=([.60, .30, .08], .30, 0, P), eq_drink=([.10, .05, .06], .25, .6, M), eq_plate=([.030, .031, .033], .85, 0, "cloth"), eq_cash=([.42, .50, .38], .85, 0, "cardboard"),
             eq_ammo=([.070, .078, .036], .55, .3, M), eq_bolt=([.030, .032, .034], .35, .1, M), eq_dart=([.33, .61, .03], .84, 0, P, 4.0), eq_phone=([.020, .020, .022], .60, 0, P, 1.6), eq_flashlight=([.030, .030, .032], .42, .6, M, 6.0), eq_toolbox=([.26, .055, .025], .50, .3, M), eq_smoke=([.17, .18, .17], .52, .3, M))
IRONS = ("wpn_shotgun", "wpn_lmg", "wpn_crossbow")


def main():
    p = os.path.join(ROOT, "data", "materials", "weapons_b.json"); old = json.load(open(p)) if os.path.exists(p) else {}; out = {}
    for n, (tint, rough, metal, surf, *glow) in ITEMS.items():
        if os.path.exists(os.path.join(TEX, n + "_orm.png")):
            m = dict(albedo=f"tex/{n}_a", normal=f"tex/{n}_n", orm=f"tex/{n}_orm", surface=surf)
            if glow and os.path.exists(os.path.join(TEX, n + "_e.png")): m.update(emissive=f"tex/{n}_e", emissive_scale=glow[0])
            try: s = json.load(open(os.path.join(WORK, n + ".json"))); m.update(detail="tex/wpn_grain_n", detail_scale=round(s["tex"] / s["info"]["texels_per_mm"] / GRAIN_MM, 2))
            except (OSError, KeyError): m.update({k: v for k, v in old.get(n, {}).items() if k.startswith("detail")})      # work files are gone: keep the grain as it was
        else: m = dict(tint=tint, rough=rough, metal=metal, surface=surf)
        out[n] = m
        if n in IRONS: out[n + "_irons"] = dict(m, **(dict(emissive=f"tex/{n}_e", emissive_scale=.9) if os.path.exists(os.path.join(TEX, n + "_e.png")) else {}))      # glowing dots of the raised sights
    out["wpn_glow_cyan"] = dict(tint=[.03, .10, .12], rough=.4, metal=0, emissive_color=[.10, .80, 1.0], emissive_scale=.9, surface="glass")
    open(p + ".tmp", "w").write("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n"); os.replace(p + ".tmp", p); print("materials:", sum("albedo" in v for v in out.values()), "textured of", len(out))


if __name__ == "__main__": main()

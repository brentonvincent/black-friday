"""Writes data/materials/core.json, the shared material table (names are a contract, see docs/ASSETS.md).
Run with any python 3:  python3 art/textures/materials.py
A material whose images are not in art/out/tex yet is written with flat colors, so the names always work.

Columns: unit  = meters that UV 1.0 covers on the model (docs/ASSETS.md: 1 m for building surfaces, wood and cardboard, 0.5 m for metal, plastic, cloth)
         tile  = meters that one repeat of the image covers.   uv_scale = unit / tile.   unit 0 = the UVs address the image directly (atlas, screen)."""
import json, os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TEX = os.path.join(ROOT, "art", "out", "tex")

# name: (surface, linear flat color, flat roughness, flat metal, unit, tile, extra keys)
M = {
 "concrete_polished": ("concrete", (.300, .284, .262), .26, 0, 1, 4, dict(wet=1, normal_scale=round(1 / 6, 4), macro="tex/concrete_polished_m", macro_m=16)),
 "concrete_rough":    ("concrete", (.330, .318, .298), .85, 0, 1, 2, dict(wet=1)),
 "asphalt_wet":       ("concrete", (.040, .040, .042), .55, 0, 1, 2.5, dict(wet=1, macro="tex/asphalt_wet_m", macro_m=20)),
 "drywall":           ("wood",     (.560, .548, .515), .80, 0, 1, 2, {}),
 "cmu_block":         ("concrete", (.500, .488, .455), .74, 0, 1, 2, dict(wet=.4)),
 "metal_white":       ("metal",    (.560, .550, .520), .42, 0, .5, .5, {}),
 "metal_dark":        ("metal",    (.034, .035, .037), .46, 0, .5, .5, {}),
 "metal_galv":        ("metal",    (.560, .570, .580), .42, 1, .5, .5, {}),
 "metal_brushed":     ("metal",    (.560, .552, .540), .32, 1, .5, .5, {}),
 "metal_rust":        ("metal",    (.170, .078, .038), .82, .15, .5, 1, {}),
 "metal_gun":         ("metal",    (.052, .053, .056), .44, .85, .5, .25, {}),
 "corrugated":        ("metal",    (.420, .425, .425), .50, .6, 1, 1.2, {}),
 "chrome":            ("metal",    (.640, .645, .650), .10, 1, .5, .5, {}),
 "plastic_black":     ("plastic",  (.022, .022, .023), .48, 0, .5, .25, {}),
 "plastic_white":     ("plastic",  (.640, .630, .600), .40, 0, .5, .25, {}),
 "plastic_tint":      ("plastic",  (.700, .700, .700), .42, 0, .5, .25, {}),
 "rubber":            ("plastic",  (.024, .023, .022), .78, 0, .5, .25, {}),
 "wood_pallet":       ("wood",     (.330, .225, .135), .80, 0, 1, 1, {}),
 "wood_laminate":     ("wood",     (.430, .300, .185), .42, 0, 1, 1, dict(clearcoat=.2)),
 "wood_dark":         ("wood",     (.095, .052, .030), .46, 0, 1, 1, dict(clearcoat=.2)),
 "cardboard":         ("cardboard",(.360, .235, .135), .86, 0, 1, 1, {}),
 "cardboard_print":   ("cardboard",(.360, .235, .135), .84, 0, 1, 1, {}),
 "fabric_dark":       ("cloth",    (.026, .027, .030), .92, 0, .5, .25, dict(sheen=.35)),
 "fabric_tint":       ("cloth",    (.560, .555, .545), .92, 0, .5, .25, dict(sheen=.35)),
 "leather":           ("cloth",    (.055, .034, .024), .48, 0, .5, .5, {}),
 "glass":             ("glass",    (.900, .930, .920), .04, 0, 1, 1, dict(mode="glass")),
 "glass_dirty":       ("glass",    (.700, .720, .700), .18, 0, 1, 2, dict(mode="glass")),
 "glass_lit":         ("glass",    (.850, .900, .920), .06, 0, 1, 1, dict(mode="glass", emissive_scale=.25)),
 "tile_white":        ("concrete", (.620, .612, .585), .16, 0, 1, 1.2, dict(clearcoat=.3)),
 "soil":              ("dirt",     (.062, .042, .028), .95, 0, 1, 1, {}),
 "leaves":            ("cloth",    (.075, .135, .036), .55, 0, 0, 1, dict(mode="mask", two_sided=True)),
 "paper":             ("cardboard",(.680, .665, .620), .88, 0, .5, .5, dict(two_sided=True)),
 "foam":              ("plastic",  (.700, .695, .680), .82, 0, .5, .25, {}),
 "carpet":            ("cloth",    (.085, .088, .098), .97, 0, 1, 1, dict(sheen=.2)),
 "shrinkwrap":        ("plastic",  (.850, .860, .870), .16, 0, 1, 1, dict(mode="blend", two_sided=True)),
 "lamp_tube":         ("glass",    (.850, .850, .830), .40, 0, 1, 1, dict(emissive_scale=14, emissive_color=(1, 1, 1))),
 "lamp_red":          ("glass",    (.400, .030, .020), .35, 0, 1, 1, dict(emissive_scale=8, emissive_color=(1, .045, .02))),
 "neon_orange":       ("glass",    (.600, .200, .060), .35, 0, 1, 1, dict(emissive_scale=9, emissive_color=(1, .22, .035))),
 "screen_tv_a":       ("glass",    (.010, .010, .011), .14, 0, 0, 1, dict(emissive_scale=2.6, emissive_color=(.10, .22, .42))),
 "screen_tv_b":       ("glass",    (.010, .010, .011), .14, 0, 0, 1, dict(emissive_scale=2.6, emissive_color=(.05, .35, .30))),
 "screen_tv_c":       ("glass",    (.010, .010, .011), .14, 0, 0, 1, dict(emissive_scale=2.6, emissive_color=(.42, .16, .06))),
 "screen_tv_d":       ("glass",    (.010, .010, .011), .14, 0, 0, 1, dict(emissive_scale=2.6, emissive_color=(.30, .08, .34))),
 "screen_laptop":     ("glass",    (.010, .010, .011), .18, 0, 0, 1, dict(emissive_scale=1.8, emissive_color=(.05, .18, .15))),
 "screen_atm":        ("glass",    (.010, .010, .011), .18, 0, 0, 1, dict(emissive_scale=2.0, emissive_color=(.05, .20, .26))),
 "screen_register":   ("glass",    (.010, .010, .011), .18, 0, 0, 1, dict(emissive_scale=1.8, emissive_color=(.16, .20, .18))),
 "screen_kiosk":      ("glass",    (.010, .010, .011), .18, 0, 0, 1, dict(emissive_scale=2.0, emissive_color=(.08, .26, .20))),
 "pkg":               ("cardboard",(.450, .330, .240), .46, 0, 0, 1, {}),
 "sign":              ("plastic",  (.013, .098, .072), .48, 0, 0, 1, {}),
 "sign_mask":         ("cardboard",(.550, .520, .450), .60, 0, 0, 1, dict(mode="mask", two_sided=True)),
 "sign_lit":          ("plastic",  (.300, .290, .260), .35, 0, 0, 1, dict(emissive_scale=1.8, emissive_color=(.50, .45, .36))),
 "lot":               ("metal",    (.013, .098, .072), .48, 0, 0, 1, dict(wet=.5)),
 "lot_mask":          ("concrete", (.550, .530, .480), .62, 0, 0, 1, dict(mode="mask", two_sided=True, wet=1)),
 "lot_lit":           ("plastic",  (.300, .290, .260), .35, 0, 0, 1, dict(emissive_scale=1.8, emissive_color=(.50, .45, .36))),
 "lot_decal":         ("concrete", (.016, .013, .010), .35, 0, 0, 1, dict(mode="blend")),
}
ATLAS = {"lot": "lot_atlas", "lot_mask": "lot_atlas", "lot_lit": "lot_atlas", "lot_decal": "lot_atlas", "pkg": "pkg_atlas", "sign": "sign_atlas", "sign_mask": "sign_atlas", "sign_lit": "sign_atlas"}      # materials that share another name's images

def build():
    out = {}; flat = []
    for n, (surf, col, rough, metal, unit, tile, ex) in M.items():
        t = ATLAS.get(n, n); has = lambda s: os.path.exists(os.path.join(TEX, f"{t}_{s}.png")); ex = dict(ex); m = {}
        ecol = ex.pop("emissive_color", None); macro = ex.pop("macro", None); macro_m = ex.pop("macro_m", 0)
        if has("a"): m["albedo"] = f"tex/{t}_a"; m["tint"] = [1, 1, 1]
        else: m["tint"] = list(col); flat.append(n)
        if has("n"): m["normal"] = f"tex/{t}_n"
        if has("orm"): m["orm"] = f"tex/{t}_orm"; m["rough"] = 1; m["metal"] = 1
        elif n.startswith("screen_") and os.path.exists(os.path.join(TEX, "screen_glass_orm.png")): m["orm"] = "tex/screen_glass_orm"; m["rough"] = 1; m["metal"] = 1
        else: m["rough"] = rough; m["metal"] = metal
        if has("e") and n not in ("sign", "sign_mask", "lot", "lot_mask", "lot_decal"): m["emissive"] = f"tex/{t}_e"
        elif n == "sign_lit" and has("a"): m["emissive"] = f"tex/{t}_a"
        elif ecol: m["emissive_color"] = list(ecol)
        m["uv_scale"] = round(unit / tile, 4) if unit else 1
        if macro and os.path.exists(os.path.join(TEX, macro[4:] + ".png")): m["macro"] = macro; m["macro_m"] = macro_m
        m.update(ex); m["surface"] = surf; out[n] = m
    p = os.path.join(ROOT, "data", "materials", "core.json"); os.makedirs(os.path.dirname(p), exist_ok=True)
    s = "{\n" + ",\n".join(f'  "{n}": {json.dumps(m)}' for n, m in out.items()) + "\n}\n"; json.loads(s)
    with open(p + ".tmp", "w") as f: f.write(s)
    os.replace(p + ".tmp", p); print(f"[materials] {len(out)} materials, still flat: {flat or 'none'}")
if __name__ == "__main__": build()

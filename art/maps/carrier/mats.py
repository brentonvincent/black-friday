"""The materials of the floating base -> data/materials/car.json (format: src/asset/formats.h). Concrete is ours (tex.py), steel, plate and grating are the store's."""
import json, os
from base import ROOT
T = lambda n, **k: dict(albedo=f"tex/{n}_a", normal=f"tex/{n}_n", orm=f"tex/{n}_orm", rough=1, metal=1, **k)
glow = lambda c, k, base=.5: dict(tint=[base * v for v in c], rough=.5, metal=0, uv_scale=1, emissive_color=list(c), emissive_scale=k, surface="glass")
W = dict(macro="tex/car_weather_m", macro_m=16)
MATS = {
    "car_board": T("car_board", tint=[1.10, 1.08, 1.05], uv_scale=.25, surface="concrete", **W), "car_smooth": T("car_smooth", tint=[1.06, 1.04, 1.01], uv_scale=.25, surface="concrete", **W),
    "car_ceiling": T("car_board", tint=[.98, .955, .92], uv_scale=.25, surface="concrete"), "car_belly": T("car_smooth", tint=[.86, .84, .81], uv_scale=.25, surface="concrete", **W), "car_bell": T("car_smooth", tint=[1.22, 1.20, 1.16], uv_scale=.25, surface="concrete", **W),
    "car_floor": dict(albedo="tex/concrete_polished_a", normal="tex/concrete_polished_n", orm="tex/concrete_polished_orm", tint=[1.16, 1.09, 1.0], rough=1, metal=1, uv_scale=.25, macro="tex/concrete_polished_m", macro_m=16, normal_scale=.1667, surface="concrete"),
    "car_deck": dict(albedo="tex/concrete_polished_a", normal="tex/concrete_polished_n", orm="tex/concrete_polished_orm", tint=[1.45, 1.38, 1.28], rough=1.5, metal=1, uv_scale=.25, macro="tex/concrete_polished_m", macro_m=16, normal_scale=.1667, surface="concrete"),
    "car_steel": T("metal_dark", tint=[1.0, 1.0, 1.0], uv_scale=2.0, surface="metal"), "car_hull": T("metal_dark", tint=[.80, .79, .78], uv_scale=1.0, surface="metal"), "car_plate": T("car_plate", tint=[.66, .66, .66], uv_scale=1.0, surface="metal", **W),
    "car_rope": T("car_rope", tint=[1.75, 1.38, 1.05], uv_scale=1.0, surface="metal"), "car_rail": dict(tint=[.70, .37, .030], normal="tex/metal_white_n", rough=.42, metal=0, uv_scale=2.0, surface="metal"),
    "car_green": dict(tint=[.028, .118, .084], normal="tex/metal_white_n", rough=.48, metal=0, uv_scale=2.0, surface="metal"), "car_orange": dict(tint=[.78, .17, .018], normal="tex/metal_white_n", rough=.5, metal=0, uv_scale=2.0, surface="metal"),
    "car_edge": dict(tint=[.86, .20, .012], normal="tex/metal_white_n", rough=.6, metal=0, uv_scale=2.0, emissive_color=[1, .24, .015], emissive_scale=.035, surface="concrete"),          # paint along the open edges; in the dark it shimmers a little
    "car_sign": dict(albedo="tex/car_signs_a", tint=[1, 1, 1], rough=.45, metal=0, uv_scale=1, surface="metal"), "car_sign_lit": dict(albedo="tex/car_signs_a", tint=[1, 1, 1], rough=.45, metal=0, emissive="tex/car_signs_a", uv_scale=1, emissive_scale=1.6, surface="plastic"),
    "car_island": dict(albedo="tex/car_island_a", normal="tex/car_island_n", tint=[1, 1, 1], rough=.95, metal=0, uv_scale=1, surface="dirt"), "car_far_land": dict(tint=[.022, .040, .020], rough=.95, metal=0, uv_scale=1, surface="dirt"),
    "car_exit": glow((.06, 1.0, .34), 2.2), "car_rust": dict(tint=[.20, .052, .020], normal="tex/metal_white_n", rough=.62, metal=0, uv_scale=2.0, surface="metal"), "car_glow_dim": glow((1.0, .36, .09), .8),
    "car_lamp": glow((1.0, .66, .36), 9.0), "car_lamp_w": glow((1.0, .93, .84), 6.0), "car_glow": glow((1.0, .40, .10), 9.0), "car_red": glow((1.0, .05, .02), 7.0), "car_screen": glow((.20, .75, .55), 1.1, .1), "car_screen_o": glow((1.0, .42, .10), 1.0, .1)}
def write():
    p = os.path.join(ROOT, "data", "materials", "car.json"); t = json.dumps(MATS, indent=0); open(p + ".tmp", "w").write(t + "\n"); os.replace(p + ".tmp", p); return MATS

"""Writes data/materials/depts.json: every dp_* material of the department props. Run: python3 art/props/depts_materials.py
A material points at a texture only if the picture exists in art/out/tex; until then its flat color is used."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..")); TEX = os.path.join(ROOT, "art", "out", "tex"); M = {}
has = lambda n: os.path.exists(os.path.join(TEX, n + ".png"))
def lin(h): h = h.lstrip("#"); return [round((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255), 4) for i in (0, 2, 4)]
def m(name, base=None, color="#808080", rough=.5, metal=0.0, tint=None, uv=1.0, surface="plastic", albedo=None, em=None, **kv):
    """base = picture set (base_a, base_n, base_orm). color = flat stand-in; tint multiplies the picture."""
    d = {}; a = albedo or (base + "_a" if base else None)
    if a and has(a): d["albedo"] = "tex/" + a; d["tint"] = tint or [1, 1, 1]
    else: d["tint"] = [round(x * y, 4) for x, y in zip(lin(color), tint or [1, 1, 1])]
    if base and has(base + "_n"): d["normal"] = f"tex/{base}_n"
    if base and has(base + "_orm"): d["orm"] = f"tex/{base}_orm"; d["rough"] = kv.pop("rough_k", 1.0); d["metal"] = kv.pop("metal_k", .72)          # never pure metal: in a dark store it has nothing to mirror and turns black in the flashlight
   
    else: d["rough"] = rough; d["metal"] = metal; kv.pop("rough_k", 0); kv.pop("metal_k", 0)
    if em and has(em): d["emissive"] = "tex/" + em
    d["uv_scale"] = uv; d["surface"] = surface; d.update(kv); M[name] = d
GR = [1.0, 1.0, 1.0]

# ---- atlases (UVs address the picture directly)
m("dp_pal", "dp_pal", surface="plastic"); m("dp_pal_metal", "dp_pal", surface="metal"); m("dp_pal_cloth", "dp_pal", surface="cloth", sheen=.3); m("dp_pal_glow", "dp_pal", surface="glass", em="dp_pal_a", emissive_scale=5.0); m("dp_pal_soft", "dp_pal", surface="plastic", em="dp_pal_a", emissive_scale=.55); m("dp_pal_wet", "dp_pal", surface="metal", wet=1.0, clearcoat=.6)
m("dp_trim", "dp_trim", "#3a3b3d", surface="metal"); m("dp_trim_wet", "dp_trim", "#3a3b3d", surface="metal", wet=1.0, clearcoat=.5)
m("dp_decals", "dp_decals", "#c8c4b8", .5); m("dp_decals_wet", "dp_decals", "#c8c4b8", .32, wet=1.0, clearcoat=.8, surface="metal"); m("dp_decals2", "dp_decals2", "#c8c4b8", .5); m("dp_decals2_wet", "dp_decals2", "#c8c4b8", .32, wet=1.0, clearcoat=.8, surface="metal"); m("dp_paper", "dp_decals", "#c8c4b8", .85, surface="cardboard", two_sided=True)
m("dp_ui", None, "#050506", .1, surface="glass", em="dp_ui_e", emissive_scale=2.4)
m("dp_cold", "dp_cold", "#b8b4a8", .40, surface="cardboard"); m("dp_cold_lit", "dp_cold", "#b8b4a8", .40, surface="cardboard", em="dp_cold_a", emissive_scale=.55); m("dp_pkg_lit", None, "#b8b4a8", .42, albedo="pkg_atlas_a", surface="cardboard", em="pkg_atlas_a", emissive_scale=.45)
m("dp_leaves", "dp_leaves", "#3f6b2c", .5, mode="mask", surface="cloth"); m("dp_food", "dp_food", "#b0522a", .45, surface="dirt"); m("dp_pile", "dp_pile", "#b0522a", .45, surface="dirt"); m("dp_bread", "dp_bread", "#a5562a", .28, surface="plastic")
m("dp_guns", "dp_guns", "#2a2b2d", .5, mode="mask", surface="metal", metal_k=1.0)
m("dp_screen_dead", "dp_screen_dead", "#060607", .12, surface="glass", em="dp_screen_dead_e", emissive_scale=2.2)
m("dp_tire", "dp_tire", "#1b1a19", .8); m("dp_tire_wet", "dp_tire", "#1b1a19", .8, wet=1.0)
# ---- vehicles: wet paint. The relief is rain beads, so every color shares it
for k, c, met in (("graphite", "#35393f", .55), ("red", "#7c1216", .25), ("cream", "#c9c2ae", .05), ("blue", "#1d3a5e", .45), ("silver", "#9ba0a4", .7), ("green", "#23453a", .4), ("white", "#d6d4cc", 0.0), ("rust", "#5b2415", .15), ("primer", "#4b4a47", 0.0)):
    m("dp_paint_" + k, None, c, .30, met, uv=1.0, surface="metal", wet=1.0, clearcoat=1.0 if k != "primer" else .15)
    if has("dp_wet_n"): M["dp_paint_" + k].update(normal="tex/dp_wet_n", orm="tex/dp_wet_orm", rough=.36 if k != "primer" else .7, metal=met)
m("dp_paint_car", None, "#e4e4e0", .26, .5, uv=2.0, surface="metal", wet=1.0, clearcoat=1.0)          # neutral: the map tints every car
if has("dp_wet_n"): M["dp_paint_car"].update(normal="tex/dp_wet_n", orm="tex/dp_wet_orm", rough=.34, metal=.5, normal_scale=.55)          # half metal: with less the cars look like plastic in the rain
m("dp_lamp", "dp_lamp", "#5a5a5c", surface="glass", wet=1.0, clearcoat=1.0, em="dp_lamp_e", emissive_scale=26.0)          # car lamps and wheel faces; the glow follows tint[3] of the car
m("dp_glass_dark", None, "#0a0c0d", .05, surface="glass", wet=1.0)
m("dp_glass_car", None, "#5d6766", .05, mode="glass", surface="glass", wet=1.0); m("dp_glass_case", None, "#e4ece9", .04, mode="glass", surface="glass"); m("dp_glass_door", None, "#dfe9ea", .05, mode="glass", surface="glass")
if has("dp_wet_n"): M["dp_glass_car"].update(normal="tex/dp_wet_n", uv_scale=1.0)
m("dp_crack", "dp_crack", None, 1.0, mode="blend", surface="glass"); m("dp_pvc", "dp_pvc", "#b9b58e", .28, mode="blend", two_sided=True, surface="plastic")
# ---- shop metal
for k, c in dict(yellow="#d29a10", red="#9c1c18", green="#24503c", blue="#1d4a86", gray="#8c8f90", orange="#c2551a").items():
    m("dp_pm_" + k, "dp_pm", c, .42, uv=.5, surface="metal"); has(f"dp_pm_{k}_a") and M["dp_pm_" + k].update(albedo=f"tex/dp_pm_{k}_a", tint=[1, 1, 1])
    m(f"dp_pmw_{k}", "dp_pm", c, .42, uv=.5, surface="metal", wet=1.0, clearcoat=.35); has(f"dp_pm_{k}_a") and M["dp_pmw_" + k].update(albedo=f"tex/dp_pm_{k}_a", tint=[1, 1, 1])
for k, c, met in (("graphite", "#3a3e43", .35), ("red", "#8d1a19", .1), ("silver", "#a3a7aa", .6), ("cream", "#cfc8b4", 0.0)): m("dp_enamel_" + k, "dp_enamel", c, .34, met, uv=.5, surface="metal", clearcoat=.55); has("dp_pm_n") and M["dp_enamel_" + k].update(normal="tex/dp_pm_n", normal_scale=.25)          # dry, clean machine paint
m("dp_tread", "dp_tread", "#8b8c8d", .45, 1.0, surface="metal"); m("dp_mesh", "dp_mesh", "#8f9294", .5, .8, mode="mask", two_sided=True, surface="metal")
m("dp_gunblack", "metal_gun", "#2a2b2d", .44, .85, uv=1.0, surface="metal")
# ---- wood, stone
m("dp_wood_light", "wood_laminate", "#b99a6d", .45, normal_scale=.35, tint=[1.45, 1.6, 1.85], surface="wood", clearcoat=.2); m("dp_wood_white", "wood_laminate", "#c9c4b8", .42, normal_scale=.3, tint=[1.9, 2.4, 3.1], surface="wood", clearcoat=.2); m("dp_wood_gray", "wood_dark", "#6f6a62", .5, tint=[2.6, 3.4, 4.4], surface="wood")
m("dp_quartz", "dp_quartz", "#c9c5bb", .16, surface="concrete", clearcoat=.3); m("dp_bark", "dp_bark", "#5b4a38", .9, surface="wood"); m("dp_wicker", "dp_wicker", "#a98a5e", .7, surface="wood", uv=2.0)
# ---- cloth. Pictures come from art/props/depts_tex.py; one weave serves several colors
def cl(name, base, color, tint=None, **kv): m(name, base, color, kv.pop("rough", .9), tint=tint, surface="cloth", sheen=kv.pop("sheen", .3), **kv)
for k, c, t in (("gray", "#77756f", [1, 1, 1]), ("teal", "#2b5f62", [.30, .72, .80]), ("rust", "#8d4a2c", [1.45, .48, .22]), ("oat", "#b3a68c", [1.75, 1.60, 1.30]), ("navy", "#2b3a55", [.30, .42, .78]), ("green", "#47573c", [.50, .72, .36])): cl("dp_uph_" + k, "dp_upholstery", c, t)
for k, c, t in (("cream", "#c2b79d", [1, 1, 1]), ("red", "#7e2021", [.60, .10, .12]), ("green", "#2f5a3c", [.16, .42, .22]), ("blue", "#33507c", [.18, .33, .66]), ("must", "#a87d28", [.85, .52, .12]), ("gray", "#6d6d6c", [.35, .37, .42]), ("black", "#232325", [.05, .052, .06])): cl("dp_knit_" + k, "dp_knit", c, t, uv=2.0)
cl("dp_plaid_red", "dp_plaid_red", "#7a2a26", two_sided=True); cl("dp_plaid_blue", "dp_plaid_blue", "#33496b", two_sided=True);          # shirts are single sheets of cloth
cl("dp_botanical", "dp_botanical", "#8a9a86"); cl("dp_tweed", "dp_tweed", "#6a6257"); cl("dp_camo", "dp_camo", "#5b5a40"); cl("dp_burlap", "dp_burlap", "#a08a62", sheen=0.0); cl("dp_denim", "dp_denim", "#2f4260", two_sided=True); cl("dp_denim_black", "dp_denim", "#26272b", [.45, .40, .36], two_sided=True); cl("dp_denim_light", "dp_denim", "#6d86a6", [2.6, 2.4, 2.1], two_sided=True)
for k, c, t in (("bear", "#8a5a34", [1, 1, 1]), ("dark", "#4a2f1e", [.42, .36, .33]), ("light", "#c2a27a", [1.7, 1.9, 2.2])): cl("dp_fur_" + k, "dp_fur", c, t, sheen=.8)
for k, c in (("white", "#cfcbc0"), ("red", "#8c2a22"), ("navy", "#1f2a42"), ("green", "#3f5c40"), ("must", "#a77f2c"), ("pink", "#b98491"), ("black", "#1f1f21"), ("sky", "#7e9bb0"), ("plum", "#54324c")):
    t = [round(v / .55, 3) for v in lin(c)]; cl("dp_tee_" + k, "fabric_tint", c, t if has("fabric_tint_a") else None, sheen=.2, two_sided=True)
for k, c in (("orange", "#c9591c"), ("teal", "#1f6a6c"), ("gray", "#8b8f8f"), ("navy", "#22304a"), ("olive", "#565b3a")): t = [round(v / .9, 3) for v in lin(c)]; m("dp_rip_" + k, "dp_ripstop", c, .55, tint=t if has("dp_ripstop_a") else None, surface="cloth", sheen=.15)
for k, c in (("black", "#1d1f22"), ("orange", "#c4521a"), ("olive", "#4a4d33"), ("blue", "#24476e"), ("red", "#8e2020"), ("cream", "#cfc6b0")): t = [round(v / .86, 3) for v in lin(c)]; m("dp_puff_" + k, "dp_puff", c, .5, tint=t if has("dp_puff_a") else None, surface="cloth", sheen=.1)
m("dp_mirror", None, "#dde2e2", .03, 1.0, surface="glass")
m("dp_quilt", "dp_quilt", "#cfccc4", .86, surface="cloth", sheen=.2); cl("dp_sheet_white", "fabric_tint", "#cfcbc0", [1.15, 1.13, 1.08]); cl("dp_sheet_blue", "fabric_tint", "#8fa9ba", [.45, .62, .80]); cl("dp_sheet_green", "fabric_tint", "#8a9a7c", [.45, .60, .42])
m("dp_leather_tan", "leather", "#7b5233", .5, tint=[3.2, 2.9, 2.5], surface="cloth"); m("dp_leather_black", "leather", "#1d1b1a", .45, tint=[.30, .40, .52], surface="cloth"); m("dp_leather_red", "leather", "#571b18", .45, tint=[1.7, .35, .38], surface="cloth")
# ---- plastics with the shared grain
for k, c in dict(red="#b0251f", yellow="#d9a51d", blue="#1f5aa8", green="#2f8a45", teal="#1c8288", orange="#d2621f", evergreen="#0e5a4a", cream="#d9ceb2", gray="#8a8c8d", dgray="#3d4043").items(): t = [round(v / .70, 3) for v in lin(c)]; m("dp_pl_" + k, "plastic_tint", c, .42, tint=t if has("plastic_tint_a") else None, surface="plastic", uv=1.0)
m("dp_manq_a", "dp_manq_a", "#8a5a3a", .6, surface="plastic", sheen=.15); m("dp_manq_b", "dp_manq_b", "#a5743f", .8, surface="plastic", sheen=.25); m("dp_bear", "dp_bear", "#8d5a2e", .95, surface="cloth", sheen=.7)
m("dp_bag_black", "dp_bag", "#17181a", .34, uv=2.0, surface="plastic"); m("dp_bag_white", "dp_bag", "#a9aba6", .40, uv=2.0, surface="plastic")          # trash bags
m("dp_mannequin", "plastic_white", "#cfcabd", .38, tint=[1.0, .98, .94], surface="plastic", clearcoat=.25)
m("dp_flame", None, "#1a1a1a", .5, surface="metal", emissive_color=[1.0, .30, .05], emissive_scale=5.0); m("dp_strip", None, "#e8f0f4", .4, surface="glass", emissive_color=[.78, .92, 1.0], emissive_scale=9.0); m("dp_strip_warm", None, "#f4ead8", .4, surface="glass", emissive_color=[1.0, .80, .55], emissive_scale=8.0)
m("dp_shade", "fabric_tint", "#cdbf9e", .9, surface="cloth", emissive_color=[1.0, .74, .42], emissive_scale=1.1, two_sided=True)

for k in M: M[k].setdefault("tint_from", "all" if k == "dp_paint_car" else "off")            # the map tints cars: only their paint may change color
out = os.path.join(ROOT, "data", "materials", "depts.json"); os.makedirs(os.path.dirname(out), exist_ok=True); tmp = out + ".tmp"
open(tmp, "w").write("{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in M.items()) + "\n}\n"); os.replace(tmp, out); used = {t for v in M.values() for t in v.values() if isinstance(t, str) and t.startswith("tex/")}; print(len(M), "materials,", len(used), "pictures;", "missing:", ", ".join(sorted({b for b in ("dp_upholstery", "dp_knit", "dp_plaid_red", "dp_plaid_blue", "dp_botanical", "dp_tweed", "dp_camo", "dp_burlap", "dp_denim", "dp_fur", "dp_bark", "dp_quartz", "dp_wicker", "dp_leaves", "dp_food") if not has(b + "_a")})) or "none")

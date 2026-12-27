"""Writes data/materials/arch.json: the building's own materials. They reuse the shared images with other paint colors, plus the few images made by textures.py.
Run: python3 art/map/materials.py"""
import json, os
from bfio import ROOT
GREEN = (.0044, .102, .069); ORANGE = (.80, .175, .026)     # Value Center evergreen #0E5A4A and tag orange, linear
def tex(n, tint, surface, uv=1.0, normal=True, orm=True, **kw): return dict(albedo=f"tex/{n}_a", tint=[round(t, 4) for t in tint], **({"normal": f"tex/{n}_n"} if normal else {}), **(dict(orm=f"tex/{n}_orm", rough=1, metal=1) if orm else dict(rough=.6, metal=0)), uv_scale=uv, surface=surface, **kw)
def paint(c, rough, surface="metal", n="metal_white", uv=2.0, **kw): return dict(tint=[round(t, 4) for t in c], normal=f"tex/{n}_n", rough=rough, metal=0, uv_scale=uv, surface=surface, **kw)       # plain coat of paint: flat color, fine surface from the image
G = dict(macro="tex/arch_grime_m", macro_m=16)
CMU, DRY, MET, COR = "cmu_block", "drywall", "metal_white", "corrugated"
M = {
 # walls. UV 1 = 1 m; cmu image covers 2 m, drywall 2 m, corrugated 1.2 m
 "arch_cmu": tex(CMU, (1.10, 1.10, 1.08), "concrete", .5, wet=.4, **G), "arch_cmu_low": tex(CMU, (.62, .60, .56), "concrete", .5, wet=.4, **G), "arch_cmu_gray": tex(CMU, (.52, .53, .53), "concrete", .5, wet=.5, **G), "arch_cmu_green": tex(CMU, (.016, .215, .155), "concrete", .5, wet=.4, **G),
 "arch_cmu_dark": tex(CMU, (.30, .27, .235), "concrete", .5, wet=1, **G), "arch_drywall": tex(DRY, (1.05, 1.05, 1.03), "wood", .5, **G), "arch_facade": tex(DRY, (.62, .53, .43), "concrete", .5, wet=1, **G), "arch_facade_green": dict(tint=list(GREEN), normal="tex/drywall_n", rough=.5, metal=0, uv_scale=.5, surface="metal", wet=1, **G),
 "arch_liner": tex(COR, (.40, .41, .42), "metal", .8333, **G), "arch_deck": tex(MET, (.36, .36, .355), "metal", 1.0, **G), "arch_steel": dict(tint=[.17, .172, .172], rough=.62, metal=0, uv_scale=1, surface="metal"), "arch_steel_dark": dict(tint=[.035, .036, .038], rough=.5, metal=0, uv_scale=1, surface="metal"),
 # paint and trim
 "arch_green": paint(GREEN, .42), "arch_green_dark": paint((.0025, .045, .031), .5), "arch_orange": paint(ORANGE, .45), "arch_trim": paint((.60, .585, .54), .4), "arch_yellow": paint((.66, .36, .022), .5), "arch_red": paint((.42, .022, .014), .45), "arch_gray": paint((.12, .122, .125), .5),
 "arch_alu": tex("metal_brushed", (.62, .62, .62), "metal", 2.0), "arch_mirror": dict(tint=[.86, .88, .87], rough=.025, metal=1, uv_scale=1, surface="glass"), "arch_plywood": tex("wood_pallet", (1.45, 1.35, 1.2), "wood", 1.0), "arch_laminate": tex("wood_laminate", (.85, .85, .85), "wood", 1.0, clearcoat=.2), "arch_ceiling": tex(DRY, (1.1, 1.1, 1.08), "wood", .5),
 # the second level (images from upper_tex.py): camera pictures, papers and signs, strand board, vinyl tiles, worn paint on rails and beams
 "arch_up_cctv": dict(tint=[.01, .01, .011], orm="tex/screen_glass_orm", rough=1, metal=1, uv_scale=1, emissive="tex/arch_up_cctv_e", emissive_scale=1.5, surface="glass"), "arch_up_papers": dict(albedo="tex/arch_up_papers_a", tint=[.95, .95, .95], rough=.72, metal=0, uv_scale=1, surface="cardboard"),
 "arch_grate_bar": dict(tint=[.50, .505, .51], rough=.72, metal=.1, uv_scale=1, surface="metal"), "arch_up_tags": dict(albedo="tex/arch_up_tags_a", tint=[1, 1, 1], rough=.62, metal=0, uv_scale=1, mode="mask", surface="concrete"), "arch_up_scene": dict(albedo="tex/arch_up_scene_a", tint=[.86, .86, .86], rough=.78, metal=0, uv_scale=1, surface="wood"),
 "arch_up_osb": dict(albedo="tex/arch_up_osb_a", normal="tex/arch_up_osb_n", tint=[.92, .92, .92], rough=.86, metal=0, uv_scale=.40984, surface="wood"), "arch_up_vct": dict(albedo="tex/arch_up_vct_a", orm="tex/arch_up_vct_orm", tint=[1, 1, 1], rough=1, metal=1, uv_scale=.40984, clearcoat=.12, surface="concrete"),
 "arch_rail": dict(albedo="tex/arch_up_paint_y_a", normal="tex/arch_up_paint_n", orm="tex/arch_up_paint_orm", tint=[1, 1, 1], rough=1, metal=1, uv_scale=1, surface="metal"), "arch_beam": dict(albedo="tex/arch_up_paint_g_a", normal="tex/arch_up_paint_n", orm="tex/arch_up_paint_orm", tint=[1, 1, 1], rough=1, metal=1, uv_scale=1, surface="metal"),
 # outside
 "arch_curb": tex("concrete_rough", (1.0, .99, .97), "concrete", .5, wet=1), "arch_curb_red": dict(tint=[.33, .028, .018], normal="tex/concrete_rough_n", rough=.6, metal=0, uv_scale=.5, surface="concrete", wet=1), "arch_curb_yellow": dict(tint=[.55, .32, .03], normal="tex/concrete_rough_n", rough=.6, metal=0, uv_scale=.5, surface="concrete", wet=1),
 "arch_roof": tex("concrete_rough", (.42, .43, .45), "concrete", .5, wet=1),                                                       # gray membrane on the low roofs
 "arch_asphalt": tex("asphalt_wet", (1, 1, 1), "concrete", .4, macro="tex/arch_lot_m", macro_m=20, wet=1),       # shared asphalt with my own large picture: seams along the paving lanes instead of a tangle
 "arch_ground": tex("soil", (.62, .75, .62), "dirt", .5), "arch_bark": dict(tint=[.045, .036, .029], rough=.85, metal=0, normal="tex/wood_pallet_n", uv_scale=1.0, surface="wood"),
 "arch_paint_white": dict(albedo="tex/arch_paint_a", tint=[.62, .62, .60], rough=.6, metal=0, uv_scale=.5, mode="mask", surface="concrete", wet=1), "arch_paint_yellow": dict(albedo="tex/arch_paint_a", tint=[.80, .44, .035], rough=.6, metal=0, uv_scale=.5, mode="mask", surface="concrete", wet=1), "arch_paint_blue": dict(albedo="tex/arch_paint_a", tint=[.04, .14, .42], rough=.6, metal=0, uv_scale=.5, mode="mask", surface="concrete", wet=1),
 "arch_chainlink": dict(albedo="tex/arch_chainlink_a", tint=[.9, .92, .93], rough=.45, metal=.8, uv_scale=2.0, mode="mask", two_sided=True, surface="metal"),
 "arch_grating": dict(albedo="tex/arch_grating_a", tint=[.60, .61, .62], rough=.72, metal=.35, uv_scale=2.0, mode="mask", two_sided=True, surface="metal"), "arch_plate": dict(albedo="tex/arch_plate_a", normal="tex/arch_plate_n", tint=[.42, .43, .44], rough=.48, metal=.6, uv_scale=2.0, surface="metal", **G),
 "arch_carpet": dict(tint=[.030, .036, .042], normal="tex/fabric_dark_n", rough=.95, metal=0, uv_scale=3, surface="cloth"),
 "arch_container": tex(COR, (.34, .085, .05), "metal", .8333, wet=.8, **G), "arch_olive": paint((.052, .072, .045), .5, wet=.6), "arch_hvac": paint((.33, .335, .32), .5, wet=.6), "arch_curtain": paint((.40, .395, .37), .46, wet=.7), "arch_hedge": dict(tint=[.012, .019, .009], rough=.95, metal=0, uv_scale=1, surface="dirt"), "arch_grass": tex("soil", (.42, .62, .30), "dirt", .5),
 "arch_screen": dict(tint=[.012, .045, .030], normal="tex/fabric_dark_n", rough=.85, metal=0, uv_scale=4, two_sided=True, surface="cloth"), "arch_tarp": dict(tint=[.050, .068, .060], normal="tex/fabric_tint_n", rough=.5, metal=0, uv_scale=3, two_sided=True, surface="cloth", wet=.6), "arch_strap": dict(tint=[.62, .20, .03], normal="tex/fabric_tint_n", rough=.7, metal=0, uv_scale=4, two_sided=True, surface="cloth"),
 # glowing things. The light group of the instance scales them
 "arch_letter_white": dict(tint=[.7, .68, .62], rough=.35, metal=0, uv_scale=1, emissive_color=[1, .93, .78], emissive_scale=1.7, surface="plastic"), "arch_letter_orange": dict(tint=[.7, .2, .05], rough=.35, metal=0, uv_scale=1, emissive_color=[1, .19, .012], emissive_scale=1.9, surface="plastic"),
 "arch_letter_dead": dict(tint=[.42, .41, .37], rough=.35, metal=0, uv_scale=1, surface="plastic"), "arch_lens": dict(tint=[.8, .8, .78], rough=.4, metal=0, uv_scale=1, emissive_color=[1, 1, 1], emissive_scale=7.0, surface="glass"), "arch_led_red": dict(tint=[.3, .02, .02], rough=.3, metal=0, uv_scale=1, emissive_color=[1, .03, .015], emissive_scale=6.0, surface="glass"),
 "arch_exit": dict(albedo="tex/arch_exit_a", tint=[1, 1, 1], rough=.35, metal=0, uv_scale=1, emissive="tex/arch_exit_e", emissive_scale=.35, surface="plastic"),
 "arch_pane": dict(tint=[.020, .024, .028], rough=.12, metal=0, uv_scale=1, surface="glass"), "arch_window": dict(tint=[.05, .045, .04], rough=.3, metal=0, uv_scale=1, emissive_color=[1, .62, .30], emissive_scale=.9, surface="glass"),
 "arch_treeline": dict(albedo="tex/arch_treeline_a", tint=[.35, .35, .35], rough=1, metal=0, uv_scale=1, mode="blend", two_sided=True, emissive="tex/arch_treeline_e", emissive_scale=.8, surface="wood"),
 "arch_treeline2": dict(albedo="tex/arch_treeline2_a", tint=[.35, .35, .35], rough=1, metal=0, uv_scale=1, mode="blend", two_sided=True, emissive="tex/arch_treeline2_e", emissive_scale=.8, surface="wood"),
 "arch_clay": dict(albedo="tex/concrete_rough_a", tint=[1.05, .46, .25], normal="tex/concrete_rough_n", rough=.85, metal=0, uv_scale=2, surface="concrete"), "arch_brass": dict(tint=[.62, .36, .12], rough=.28, metal=1, uv_scale=1, surface="metal"), "arch_tape": dict(albedo="tex/arch_tape_a", tint=[1, 1, 1], rough=.45, metal=0, uv_scale=1, surface="plastic"),
 # marks on floors and walls
 "arch_decal_blood": dict(albedo="tex/arch_decals_a", tint=[1.7, .45, .4], emissive_color=[1, .035, .02], emissive_scale=.012, rough=.88, metal=0, uv_scale=1, mode="mask", surface="concrete"),
 "arch_decal_soft": dict(albedo="tex/arch_decals_a", orm="tex/decal_orm", tint=[1, 1, 1], rough=1, metal=1, uv_scale=1, mode="blend", surface="concrete"),
 "arch_decal": dict(albedo="tex/arch_decals_a", tint=[1, 1, 1], rough=.75, metal=0, uv_scale=1, mode="mask", surface="concrete", wet=1), "arch_decal_gloss": dict(albedo="tex/arch_decals_a", tint=[1, 1, 1], rough=.32, metal=0, uv_scale=1, mode="mask", surface="concrete"),
}
def write():
    p = os.path.join(ROOT, "data", "materials", "arch.json"); os.makedirs(os.path.dirname(p), exist_ok=True); t = p + ".tmp"
    open(t, "w").write("{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in M.items()) + "\n}\n"); os.replace(t, p); return len(M)
if __name__ == "__main__": print("arch.json:", write(), "materials")

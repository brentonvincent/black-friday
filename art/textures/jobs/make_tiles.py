"""Prompts for the seamless photo bases. python3 make_tiles.py > tiles.json, then run gen_batch.py on it (see its header)."""
import json
F = "flat orthographic texture scan, top-down, even diffuse lighting, sharp, highly detailed photo"
N = "perspective, shadows, light falloff, vignette, reflections, highlights, objects, text, letters, watermark, frame, border, blurry, cartoon, drawing, pattern repetition"
J = [
 ("concrete_polished_a", "old polished concrete supermarket floor, warm light gray, soft cloudy mottling, faint swirl trowel marks, very fine sand grain, slightly stained and worn", "joints, tiles, grid, holes, dots, cork", [11, 12, 13]),
 ("concrete_polished_b", "ground and polished concrete slab, warm gray, salt and pepper fine aggregate, mottled tone, subtle hairline crazing, worn traffic marks", "joints, tiles, grid, holes, cork, terrazzo", [21, 22, 23]),
 ("concrete_rough", "rough weathered gray concrete slab, broom finish, small pits, water stains, few hairline cracks", "tiles, grid, bricks", [31, 32, 33]),
 ("asphalt", "old dark gray asphalt parking lot surface, coarse small stones embedded in worn black bitumen, close-up", "lines, markings, tiles, large rocks, gravel path", [41, 42, 43, 44]),
 ("rust", "heavily rusted steel sheet, flaking orange and dark brown rust, pitting, few remains of old gray paint", "rivets, screws, bolts, holes", [51, 52, 53]),
 ("wood_pallet", "one wide board of rough sawn weathered pine, long straight horizontal grain, splinters, saw marks, few knots, gray brown", "gaps, planks, seams between boards, nails", [61, 62, 63]),
 ("wood_laminate", "light oak veneer, long straight horizontal grain, satin finish, warm honey tone, fine pores", "gaps, planks, seams, knots", [71, 72, 73]),
 ("wood_dark", "dark walnut veneer, long straight horizontal grain, fine pores, deep brown", "gaps, planks, seams, knots", [81, 82, 83]),
 ("cardboard", "plain brown corrugated cardboard sheet, kraft paper fibers, very faint flute lines, slight scuffs and creases", "tape, print, holes, torn", [91, 92, 93]),
 ("leather", "dark brown leather, fine pebbled grain, soft creases, slightly worn", "stitching, seams, buttons", [101, 102]),
 ("soil", "dark moist potting soil, small bark pieces, fibers, few white perlite grains", "plants, leaves, stones", [111, 112]),
 ("carpet", "commercial loop pile carpet, charcoal gray with small blue and beige flecks, dense short loops", "pattern, stripes, tiles", [121, 122]),
 ("galvanized", "hot dip galvanized steel sheet, large zinc crystal spangle, cool gray, dull", "rust, screws, seams", [131, 132]),
 ("paper", "white kraft paper sheet, crumpled and flattened again, fine creases", "text, lines, holes", [141, 142]),
]
print(json.dumps([dict(name=n, prompt=f"{p}, {F}", neg=f"{q}, {N}", w=1024, h=1024, seeds=s, tile=True, steps=26, cfg=5.0) for n, p, q, s in J], indent=1))

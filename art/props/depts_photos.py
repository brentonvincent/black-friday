"""Photo sources for the department props: writes the job list for art/textures/gen_batch.py (SDXL, offline).
  python3 art/props/depts_photos.py /tmp/x/jobs.json
  tools/gpu.sh heavy env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 ~/gen3d/.venv/bin/python art/textures/gen_batch.py /tmp/x/jobs.json /tmp/x/photos 14
The pictures that made it into the game are kept as jpg in art/props/depts_src/ and depts_tex.py works from those, so nobody has to run this again."""
import json, sys
SCAN = ", flat orthographic texture scan, top-down, even diffuse lighting, sharp, highly detailed photo"
NT = "perspective, shadows, light falloff, vignette, highlights, objects, buttons, text, letters, watermark, logo, frame, border, blurry, cartoon, drawing"
CUT = ", isolated on a pure white background, flat lay seen from directly above, no shadow, even soft light, sharp botanical photo"
NC = "pot, vase, soil, hand, shadow, text, letters, watermark, logo, frame, border, blurry, cartoon, drawing, painting, multiple panels, collage"
OBJ = ", full object in frame, centered, plain light gray studio background, soft even light, sharp product photo"
NO = "cropped, cut off, text, letters, watermark, logo, people, face, multiple objects, blurry, cartoon, drawing, dramatic shadow"
J = []
def tile(name, prompt, seeds, neg=""): J.append(dict(name="t_" + name, prompt=prompt + SCAN, neg=(neg + ", " if neg else "") + NT, w=1024, h=1024, seeds=seeds, tile=True, steps=24, cfg=5.0))
def cut(name, prompt, seeds, w=1024, h=1024, neg=""): J.append(dict(name="c_" + name, prompt=prompt + CUT, neg=(neg + ", " if neg else "") + NC, w=w, h=h, seeds=seeds, steps=28, cfg=6.0))
def obj(name, prompt, seeds, w=832, h=1216, neg=""): J.append(dict(name="o_" + name, prompt=prompt + OBJ, neg=(neg + ", " if neg else "") + NO, w=w, h=h, seeds=seeds, steps=30, cfg=6.5))
# sculpt sources first: they block the most work
obj("mannequin_m", "male store display mannequin, glossy white abstract body with a smooth featureless egg-shaped head, wearing an open dark puffer jacket over a gray hoodie, straight blue jeans and brown work boots, standing upright, arms hanging slightly away from the body, front view, full length", [1, 2, 3], neg="eyes, mouth, nose, hair, human skin")
obj("mannequin_f", "female store display mannequin, glossy white abstract body with a smooth featureless egg-shaped head, wearing a knee length wool coat, thick knitted scarf, slim dark trousers and ankle boots, one hand on the hip, standing upright, front view, full length", [1, 2, 3], neg="eyes, mouth, nose, hair, human skin")
obj("bear", "giant sitting plush teddy bear, honey brown shaggy fur, round belly, short thick legs stretched forward, light cream muzzle and paw pads, chunky knitted green scarf, front view", [1, 2, 3], 1024, 1024)
obj("armchair", "classic brown leather club armchair, soft worn cushions with creases, rounded rolled arms, short wooden feet, three quarter front view", [1, 2], 1024, 1024)
obj("sofa", "modern three seat fabric sofa, light gray woven upholstery, plump seat and back cushions with soft wrinkles, wide arms, short wooden legs, front view slightly from above", [1, 2], 1216, 832)
# plants
cut("ficus", "one single branch of a weeping fig tree, many small glossy pointed green leaves, thin brown twig", [1, 2])
cut("spruce", "one single flat spruce branch, dense dark green needles, several side twigs", [1, 2])
cut("fern", "one single long boston fern frond, bright green", [1])
cut("palm", "one single areca palm frond, long thin green leaflets on both sides of the stem", [1])
cut("monstera", "one single big monstera leaf with its stem, deep green with holes", [1])
cut("poinsettia", "one red poinsettia plant, big red star shaped bracts above dark green leaves", [1, 2])
cut("mums", "dense round dome of a chrysanthemum plant, many small golden yellow and orange flowers with some green leaves", [1, 2])
cut("heather", "bunch of purple blooming heather stems with small green leaves", [1])
cut("grass", "one tuft of tall green ornamental grass, thin blades fanning upward", [1])
cut("snake", "one snake plant, seven upright stiff pointed leaves, dark green with yellow edges, side view", [1])
# cloth
tile("upholstery", "light warm gray woven linen upholstery fabric, clearly visible basket weave threads", [1, 2])
tile("plaid_red", "red and black buffalo check flannel shirt fabric, soft brushed cotton, straight pattern", [1, 2])
tile("plaid_blue", "navy blue, gray and cream tartan flannel shirt fabric, soft brushed cotton, straight pattern", [1, 2])
tile("denim", "medium blue denim jeans fabric, diagonal twill weave, slightly faded", [1], "seams, stitching, pockets")
tile("knit", "cream chunky knit wool sweater fabric, regular vertical cable and rib stitches", [1, 2])
tile("tweed", "charcoal gray herringbone wool coat fabric", [1])
tile("fur", "honey brown plush toy fur, short dense soft synthetic pile, slightly tousled", [1, 2])
tile("botanical", "off white cotton duvet cover fabric printed with small sage green leaf sprigs, regular pattern", [1, 2])
tile("camo", "hunting camouflage fabric printed with realistic autumn leaves, twigs and bark, brown and olive", [1])
tile("burlap", "natural brown burlap jute sackcloth, coarse open weave", [1])
tile("wicker", "woven brown wicker basket surface, tight horizontal weave", [1])
# surfaces
tile("bark", "gray brown tree bark, fine vertical cracks", [1])
tile("quartz", "polished white quartz countertop with soft thin gray marble veins", [1, 2])
tile("chipped", "old green painted steel sheet, scratches, chipped paint with rust spots, grime", [1, 2], "rivets, screws, bolts, holes")
# food
tile("crust", "golden brown bread crust, matte, dusted with a little flour, fine cracks", [1])
tile("apple", "red apple skin macro, fine pale speckles, soft yellow streaks", [1], "droplets, water")
tile("orange", "orange fruit peel macro, fine dimples", [1], "droplets, water")
tile("potato", "washed potato skin macro, light brown, small eyes and spots", [1])
tile("cabbage", "green savoy cabbage leaf surface, crinkled with pale veins", [1])
if __name__ == "__main__":
    json.dump(J, open(sys.argv[1], "w"), indent=1); print(len(J), "prompts,", sum(len(j["seeds"]) for j in J), "pictures")

"""Prompts for pictures on packages, posters, screens and for the leaf cards. python3 make_objects.py > objects.json, then run gen_batch.py on it."""
import json
WHITE = "isolated on a plain white background, professional studio product photography, soft even light, sharp focus, highly detailed"
GRAY = "isolated on a plain medium gray background, professional studio product photography, soft light, sharp focus, highly detailed"
N = "text, letters, words, label, logo, brand, packaging, watermark, signature, hands, people, table edge, cluttered background, cropped, cut off, frame, blurry, cartoon, drawing, low quality"
NF = "text, letters, logo, watermark, signature, frame, border, people, blurry, low quality, cartoon, drawing"
J = []
def c(name, p, seeds=(1, 2), bg=WHITE, w=768, h=768, neg=N, cfg=6.0): J.append(dict(name=name, prompt=f"{p}, {bg}" if bg else p, neg=neg, w=w, h=h, seeds=list(seeds), steps=24, cfg=cfg))
def f(name, p, seeds=(1, 2), w=768, h=768, neg=NF): c(name, p, seeds, "", w, h, neg)
# breakfast
c("honey_rings", "white ceramic bowl heaped with golden toasted oat ring cereal, milk splash, wooden honey dipper dripping golden honey above")
c("oat_clusters", "blue ceramic bowl full of crunchy golden granola oat clusters with almonds and milk")
c("cocoa_balls", "round chocolate cereal puffs falling into a splash of milk, flying in the air")
c("frosted_squares", "bowl of frosted shredded wheat squares cereal with thick white sugar glaze and milk")
c("bran_raisin", "bowl of bran flakes cereal with raisins, spoon")
c("oatmeal", "bowl of hot creamy oatmeal topped with blueberries, brown sugar and a cinnamon stick, steam")
c("pancakes", "very tall leaning stack of fluffy pancakes, melting butter on top, maple syrup running down")
c("toaster_pastry", "two rectangular toaster pastries with white icing and red sprinkles, one broken open showing strawberry jam filling")
# snacks
c("ridge_chips", "ridged golden potato chips exploding outward, flying in the air"); c("cheese_crackers", "heap of small square orange baked cheese crackers with a hole in the middle")
c("pretzels", "heap of brown sourdough pretzels with coarse salt crystals"); c("popcorn", "exploding heap of fluffy popcorn with caramel drizzle, flying kernels", bg=GRAY)
f("trail_mix", "top-down full frame photo of trail mix, almonds, cashews, raisins, dried cranberries, pumpkin seeds, chocolate drops, even light, sharp")
c("gummies", "heap of colorful translucent fruit gummy candies in simple rounded shapes, red green orange yellow"); c("butter_cookies", "stack of round golden butter cookies with sugar, one broken, crumbs")
c("granola_bars", "two chewy granola bars with oats, honey and chocolate chips, stacked")
# cans and jars
c("beans", "white bowl of baked beans in glossy tomato sauce, seen from slightly above"); c("tomato_soup", "bowl of creamy tomato soup with a basil leaf and swirl of cream, seen from slightly above")
c("chili", "rustic bowl of thick beef chili with red kidney beans, seen from slightly above"); c("corn", "two ears of bright yellow sweet corn with green husks")
c("peaches", "ripe peaches with green leaves, one cut in half and slices"); c("peanut_butter", "swirl of creamy peanut butter on a butter knife with whole peanuts")
c("salsa", "ripe tomatoes, red chili pepper, onion, garlic and cilantro, fresh vegetables arranged together"); c("pickles", "green dill pickles, whole and sliced spears, with fresh dill and garlic")
# cleaning
c("lemon_bubbles", "fresh lemon slices and shiny soap bubbles floating"); c("towels_lavender", "stack of soft folded pastel towels with lavender flowers")
# toys
c("wood_blocks", "castle built from colorful painted wooden toy blocks, cubes, arches and cylinders"); c("dino_bones", "toy tyrannosaurus skeleton half buried in a block of sand with a small brush and chisel")
c("office_hero", "plastic toy action figure of a tired middle-aged superhero wearing a white office shirt, red necktie, blue cape, holding a coffee mug, full body, standing", neg=N.replace("people, ", "").replace("hands, ", ""))
c("toy_minivan", "silver toy minivan with big black rubber wheels and a radio antenna, three quarter view"); c("slime", "glossy green slime dripping and stretching, glitter inside")
f("cart_race", "vintage 1980s board game cover painting, shopping carts racing through a supermarket aisle, speed lines, bright colors, dynamic", neg="text, letters, logo, watermark, frame, border, blurry, low quality")
f("blue_sky", "clear blue sky with two tiny white clouds, smooth gradient")
c("dart_toy", "chunky plastic toy foam dart launcher in purple and lime green with magenta details, soft foam darts in front, obvious cartoon-like children's toy, side view", neg=N.replace("cartoon, ", "") + ", realistic gun, metal, black")
# electronics
c("earbuds", "pair of simple white wireless earbuds next to an open round white charging case", bg=GRAY); c("speaker", "small round smart home speaker covered in heather gray fabric, glowing ring light on top")
c("gamepad", "wireless game controller, matte graphite with teal thumbsticks, unusual angular shape, three quarter view"); c("instant_camera", "small mint green instant camera with a big lens, a photo coming out", bg=WHITE)
c("router", "white triangular mesh wifi router with a blue light, modern minimal design", bg=GRAY); c("cable_salad", "wooden salad bowl filled with a tangle of colorful usb cables and plugs, two salad forks")
c("laptop_cat", "gray cat sitting on the keyboard of an open silver laptop, looking at the camera")
# home and pharmacy
c("blender", "retro countertop blender with glass jar full of purple berry smoothie, berries around"); c("bulb", "one glowing warm LED light bulb", bg="isolated on a plain dark navy background, studio photo, sharp")
c("toothpaste", "swoosh of white and mint green striped toothpaste gel"); c("sheets", "neat stack of folded white bed sheets and pillowcases")
# auto, garden, pet
c("oil_splash", "crown shaped splash of golden motor oil"); f("wet_red_paint", "macro photo of glossy dark red car paint covered in round water beads, reflections")
c("dandelion", "dandelion weed with yellow flower, leaves and long root with soil"); c("tomato_plant", "lush tomato plant in a terracotta pot with ripe red tomatoes"); f("lawn", "lush dense green lawn grass, low angle macro, morning light, blue sky")
c("guilty_dog", "scruffy brown mixed breed dog with a guilty look, head and chest portrait, one ear up"); c("tabby_cat", "fluffy orange tabby cat staring intensely at the camera, head and chest portrait"); c("gray_cat", "elegant gray short hair cat sitting upright, full body, proud")
# signs and machines
f("light_trails", "long exposure of rush hour traffic at night, red tail lights and amber streaks curving, dark blue city, motion blur", w=768, h=1152); f("plush_pile", "full frame pile of colorful plush toys, bears, bunnies, frogs, elephants, top-down, bright even light", w=768, h=1024)
c("steak", "raw ribeye steak with rosemary"); c("bread", "rustic loaf of bread and baguettes in a basket"); c("apples", "heap of shiny red apples")
f("booth_dog_a", "black and white photo booth picture of a golden retriever wearing a party hat, flash, plain curtain behind"); f("booth_dog_b", "black and white photo booth picture of a pug wearing big round glasses, flash, plain curtain behind")
f("mag_garden", "garden gnome on a riding lawn mower, sunny garden, magazine cover photo", w=768, h=960); f("mag_fish", "old fisherman boat on a misty lake at sunrise, magazine cover photo", w=768, h=960); f("mag_cake", "enormous chocolate layer cake with cherries, magazine cover photo", w=768, h=960); f("mag_chihuahua", "chihuahua wearing sunglasses and a scarf in a convertible car, magazine cover photo", w=768, h=960)
# screens
T = "ultra detailed professional photograph, vivid color, high dynamic range"
f("tv_a", f"snowy mountain range mirrored in a still alpine lake at blue hour, first warm light on the peaks, {T}", (1, 2, 3), 1344, 768); f("tv_b", f"green and violet aurora borealis over black sea cliffs and calm ocean, stars, {T}", (1, 2, 3), 1344, 768)
f("tv_c", f"glowing orange sand dunes at sunset with long soft shadows and a tiny camel caravan, {T}", (1, 2, 3), 1344, 768); f("tv_d", f"abstract macro of magenta, violet and gold ink swirling in water, black background, {T}", (1, 2, 3), 1344, 768)
# leaf cards
for n, p in dict(leaf_monstera="one single large monstera leaf, flat, seen from above", leaf_ficus="one leafy ficus twig with many glossy green leaves, flat lay", leaf_fern="one single green fern frond, flat lay", leaf_palm="one single green areca palm frond, flat lay",
                 leaf_ivy="one long hanging pothos vine with heart shaped leaves, flat lay", leaf_box="one small boxwood hedge twig with many tiny green leaves, flat lay", leaf_dry="five different dry brown and yellow autumn leaves lying apart, flat lay", leaf_flower="one twig with small red and white flowers and green leaves, flat lay").items():
    c(n, p, (1, 2), "isolated on a plain white background, botanical scan, even diffuse light, no shadow, sharp, highly detailed", 1024 if n in ("leaf_monstera", "leaf_ficus") else 768, 1024 if n in ("leaf_monstera", "leaf_ficus") else 768)
J.sort(key=lambda j: not j["name"].startswith("tv_")); J = [dict(j, seeds=j["seeds"][:1]) for j in J] + [dict(j, seeds=j["seeds"][1:]) for j in J if len(j["seeds"]) > 1]      # one picture of everything first
print(json.dumps(J, indent=1))

"""The 64 invented products of the package atlas. Run: python3 art/textures/pkg_layout.py  -> art/textures/pkg_atlas.json
The art itself is drawn by pkg_art.py, which reads this table. Order = atlas cells, row 0 at the top."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); SIZE, CELL = 4096, 512
# id, name on the pack, what it is, mesh kind, width, height, depth in meters (can/jar/bottle: diameter, label height, 0), shelf price
P = [
 [("honey_hoopla", "Honey Hoopla", "honey oat rings cereal", "box", .19, .30, .06, 3.97), ("crunch_oclock", "Crunch O'Clock", "oat clusters cereal", "box", .19, .30, .06, 4.12),
  ("cocoa_comets", "Cocoa Comets", "chocolate puffs cereal", "box", .20, .30, .065, 3.86), ("frosted_regrets", "Frosted Regrets", "frosted wheat squares", "box", .21, .305, .07, 4.28),
  ("bran_new_day", "Bran New Day", "bran flakes with raisins", "box", .19, .29, .075, 3.64), ("grandmas_alibi", "Grandma's Alibi", "instant oatmeal", "box", .15, .20, .09, 2.98),
  ("pancake_panic", "Pancake Panic", "pancake mix", "box", .15, .23, .055, 2.47), ("toaster_slabs", "Toaster Slabs", "strawberry toaster pastries", "box", .16, .21, .07, 2.76)],
 [("loud_chips", "LOUD.", "potato chips", "bag", .21, .30, .08, 3.48), ("cheese_adjacent", "Cheese Adjacent", "baked cheese crackers", "box", .16, .23, .06, 2.96),
  ("knot_sorry", "Knot Sorry", "sourdough pretzels", "bag", .20, .28, .07, 2.88), ("popped_off", "Popped Off", "kettle popcorn", "bag", .22, .32, .10, 3.24),
  ("trail_mixup", "Trail Mixup", "nut and fruit mix", "bag", .16, .23, .06, 5.97), ("gummy_lawyers", "Gummy Lawyers", "fruit gummies", "bag", .15, .21, .04, 1.98),
  ("crumb_punishment", "Crumb & Punishment", "butter cookies", "box", .17, .24, .06, 3.33), ("break_room", "Break Room", "chewy granola bars", "box", .17, .20, .07, 2.79)],
 [("has_beens", "Has Beens", "baked beans", "can", .075, .105, 0, .98), ("soup_yesterday", "Soup of Yesterday", "tomato soup", "can", .067, .095, 0, 1.12),
  ("chili_forecast", "Chili Forecast", "chili with beans", "can", .075, .105, 0, 1.87), ("corn_fusion", "Corn Fusion", "sweet corn", "can", .075, .105, 0, .84),
  ("peach_therapy", "Peach Therapy", "sliced peaches", "can", .075, .105, 0, 1.46), ("smear_campaign", "Smear Campaign", "peanut butter", "jar", .085, .085, 0, 2.94),
  ("mild_panic", "Mild Panic", "chunky salsa", "jar", .085, .085, 0, 2.68), ("pickle_dept", "Pickle Dept.", "dill pickles", "jar", .090, .100, 0, 3.12)],
 [("sudden_suds", "Sudden Suds", "dish soap", "bottle", .075, .120, 0, 2.64), ("ghost_white", "Ghost White", "bleach", "jug", .130, .160, 0, 3.98),
  ("grime_scene", "Grime Scene", "all-purpose cleaner", "spray", .080, .150, 0, 3.47), ("lint_condition", "Lint Condition", "fabric softener", "jug", .115, .165, 0, 4.86),
  ("load_bearing", "Load Bearing", "laundry detergent", "jug", .150, .180, 0, 9.97), ("streaks_over", "Streak's Over", "glass cleaner", "spray", .080, .150, 0, 2.97),
  ("drain_thought", "Drain of Thought", "drain opener", "bottle", .090, .150, 0, 5.24), ("floor_show", "Floor Show", "floor cleaner", "bottle", .090, .165, 0, 4.38)],
 [("block_party", "Block Party", "wooden building blocks", "box", .28, .36, .09, 14.88), ("bone_zone", "Bone Zone", "dinosaur dig kit", "box", .24, .32, .07, 12.97),
  ("captain_overtime", "Captain Overtime", "action figure", "blister", .20, .30, .06, 9.96), ("race_register", "Race to the Register", "board game", "box", .27, .40, .055, 17.88),
  ("rc_commuter", "RC Commuter", "remote control minivan", "box", .30, .26, .16, 24.97), ("slime_century", "Slime of the Century", "slime lab kit", "box", .18, .24, .08, 8.88),
  ("sky_puzzle", "1000 Pieces of Sky", "jigsaw puzzle", "box", .25, .35, .05, 11.47), ("dart_blaster", "Dart Blaster", "foam dart launcher", "box", .34, .30, .08, 19.97)],
 [("overvue_tv", "OverVue 55", "55 inch 4K TV", "box", 1.32, .82, .14, 298.00), ("earmarks", "Earmarks", "wireless earbuds", "box", .10, .15, .04, 34.88),
  ("pardon", "Pardon?", "smart speaker", "box", .13, .19, .13, 39.97), ("thumb_war", "Thumb War", "wireless game controller", "box", .17, .20, .07, 44.96),
  ("snap_judgment", "Snap Judgment", "instant camera", "box", .16, .17, .10, 58.88), ("wanderfi", "WanderFi", "mesh wifi router", "box", .28, .24, .08, 79.97),
  ("cord_salad", "Cord Salad", "12-in-1 cable pack", "box", .16, .24, .06, 12.84), ("lapcat", "LapCat 14", "laptop computer", "box", .44, .32, .08, 349.00)],
 [("blendetta", "Blendetta", "countertop blender", "box", .22, .36, .20, 39.96), ("brightish", "Brightish", "LED light bulbs, 4 pack", "box", .12, .14, .06, 6.97),
  ("plaque_friday", "Plaque Friday", "whitening toothpaste", "box", .13, .20, .045, 4.44), ("nope", "NOPE", "pain relief caplets", "box", .065, .11, .045, 7.98),
  ("sinus_times", "Sinus of the Times", "sinus relief", "box", .10, .13, .035, 8.46), ("snooze_button", "Snooze Button", "sleep aid", "box", .09, .13, .05, 6.88),
  ("boo_boo", "Boo-Boo Bureau", "adhesive bandages", "box", .09, .12, .04, 3.26), ("thread_count", "The Thread Count", "400 thread bed sheets", "box", .26, .34, .08, 27.97)],
 [("slick_decision", "Slick Decision", "motor oil 5W-30", "bottle_flat", .11, .23, .06, 6.47), ("wax_poetic", "Wax Poetic", "car wax", "box", .14, .16, .07, 9.88),
  ("weed_whisperer", "Weed Whisperer", "weed killer", "jug_flat", .20, .30, .10, 13.97), ("grow_up", "Grow Up!", "plant food", "box", .14, .20, .06, 7.64),
  ("seed_money", "Seed Money", "lawn seed", "bag", .26, .40, .10, 18.88), ("good_boy", "Good Boy, Probably", "dog food", "bag", .38, .60, .12, 21.97),
  ("purrsuasion", "Purrsuasion", "cat food", "box", .16, .26, .07, 6.24), ("litter_ally", "Litter-Ally", "cat litter", "box", .25, .34, .18, 11.86)],
]
LABEL_ROWS = (2, 3)
def cells():
    for r, row in enumerate(P):
        for c, (id, name, what, kind, w, h, d, price) in enumerate(row): yield dict(id=id, name=name, what=what, kind=kind, row=r, col=c, size_m=[w, h, d], price=price)
def build():
    out = dict(_about="Package atlas. Pixels, origin top left. Material 'pkg'. Rows 2 and 3 are wrap-around labels: u runs once around the can or bottle, the brand faces u = 0.5, size_m = [diameter, label height, 0]. "
               "All other cells: front, side (use it for both sides, upright), top, bottom; size_m = [width, height, depth]; use the front again for the back. The art is pre-stretched, so mapping a rect onto a face of that size looks right. "
               "Top strip: its left edge touches the front, its upper end is the viewer's left. Bottom strip: its left edge touches the front, its upper end is the viewer's right. Helper with ready UV corners: art/textures/atlas_uv.py",
               texture="tex/pkg_atlas_a", material="pkg", size=SIZE, cell=CELL, cells=[])
    for c in cells():
        x, y = c["col"] * CELL, c["row"] * CELL; r = lambda a, b, w, h: [round(x + a * CELL + 2, 2), round(y + b * CELL + 2, 2), round(w * CELL - 4, 2), round(h * CELL - 4, 2)]      # 2 px inside the cell so mips do not bleed
        c["rects"] = dict(label=r(0, 0, 1, 1)) if c["row"] in LABEL_ROWS else dict(front=r(0, 0, .62, 1), side=r(.62, 0, .24, 1), top=r(.86, 0, .14, .5), bottom=r(.86, .5, .14, .5))
        if c["row"] in LABEL_ROWS: c["rects"]["label"][0] = float(x); c["rects"]["label"][2] = float(CELL)                                                # labels wrap, so they use the full width
        out["cells"].append(c)
    p = os.path.join(HERE, "pkg_atlas.json"); s = json.dumps({k: v for k, v in out.items() if k != "cells"}, indent=1)[:-2] + ',\n "cells": [\n' + ",\n".join("  " + json.dumps(c) for c in out["cells"]) + "\n ]\n}\n"
    json.loads(s); open(p, "w").write(s); print(f"[pkg] {len(out['cells'])} products -> {p}")
if __name__ == "__main__": build()

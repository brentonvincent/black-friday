"""Names, sizes and places of everything on the sign atlas. Run: python3 art/textures/sign_layout.py -> art/textures/sign_atlas.json
Rectangles that were published once never move: a rerun only finds room for new names. The art is drawn by sign_art.py."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SIZE, GAP = 4096, 8
OUT = os.path.join(HERE, "sign_atlas.json")
# name: (px w, px h, meters w, meters h, flags)   flags: m = has a cut-out shape (use material sign_mask), l = meant to glow (material sign_lit)
S = {}
def a(names, w, h, mw, mh, fl=""):
    for n in names.split(): S[n] = (w, h, mw, mh, fl)
# store identity
a("logo_sign", 1536, 384, 8.0, 2.0, "ml"); a("logo_stack", 480, 480, 1.0, 1.0, "ml")
a("band_electronics band_home band_garden band_toys band_auto band_apparel band_grocery band_pharmacy band_checkout band_service band_hunting band_tagline", 896, 112, 6.4, .8, "l")
a("sign_dept_electronics sign_dept_home sign_dept_garden sign_dept_toys sign_dept_auto sign_dept_apparel sign_dept_grocery sign_dept_pharmacy sign_dept_checkout", 560, 296, 1.9, 1.0)
a(" ".join(f"sign_aisle_{i}" for i in range(1, 13)), 456, 240, 1.9, 1.0)
# paper and cloth
a("banner_blackfriday", 896, 480, 3.0, 1.6, "m"); a("banner_sale_torn", 512, 704, .62, .85, "m"); a("flyer_hero", 704, 504, .42, .30, "m")
a("poster_blackfriday poster_doors5am poster_70off poster_hiring poster_layaway", 400, 584, .65, .95)
a("flyer_a flyer_b flyer_c flyer_d", 288, 380, .22, .29, "m"); a("receipt", 96, 384, .08, .32, "m"); a("shopping_list", 128, 176, .10, .1375, "m")
# machines
a("vending_front", 448, 928, .92, 1.90, "l"); a("vending_side", 304, 696, .85, 1.95); a("rush_label", 576, 456, .167, .132)
a("claw_marquee", 640, 192, .88, .264, "l"); a("claw_side", 288, 548, .88, 1.67); a("claw_panel", 448, 192, .80, .343)
a("photo_side", 416, 416, .8, .8); a("photo_sign", 640, 128, 1.6, .32, "l"); a("photo_strip", 112, 368, .05, .164)
a("atm_header", 448, 128, .56, .16, "l"); a("atm_labels", 256, 160, .32, .2); a("service_counter", 640, 128, 2.5, .5)
# checkout and shelves
a(" ".join(f"lane_{i}" for i in range(1, 9)), 128, 128, .3, .3, "l"); a("lane_express lane_closed", 384, 112, .6, .175, "l")
a("endcap_doorbuster endcap_pricedrop endcap_clearance endcap_new", 608, 152, .95, .2375)
a("shelf_strip_a shelf_strip_b shelf_strip_c shelf_strip_d", 1024, 40, 1.22, .0477)
a("flag_pricedrop flag_doorbuster flag_save", 224, 224, .22, .22, "m"); a("tag_a tag_b tag_c tag_d tag_e tag_f tag_g tag_h", 120, 76, .06, .038)
a("tag_hang tag_clearance", 120, 208, .05, .0867, "m"); a("card_tv card_deal card_demo", 240, 176, .15, .11)
a("cart_handle", 512, 44, .46, .04); a("cart_flap", 256, 160, .32, .2); a("cart_return", 384, 256, 1.2, .8)
# boxes and labels
a("label_ship_a label_ship_b label_ship_c", 240, 160, .15, .10); a("label_fragile", 240, 88, .15, .055); a("tape_vc", 512, 44, .55, .047); a("label_up", 112, 112, .1, .1)
# building
a("exit_sign", 384, 192, .36, .18, "l"); a("breaker_label", 240, 304, .3, .38); a("breaker_danger", 240, 152, .24, .152); a("breaker_id_1 breaker_id_2 breaker_id_3 breaker_id_4", 176, 88, .2, .1); a("breaker_reset", 128, 88, .11, .075)
a("hazard_voltage hazard_flammable hazard_crush hazard_laser hazard_forklift hazard_heavy", 128, 128, .16, .16, "m"); a("hazard_stripe", 512, 64, 1.0, .125)
a("wet_floor", 224, 448, .28, .56); a("fire_ext", 176, 240, .11, .15); a("fire_sign", 112, 168, .2, .3); a("camera_notice", 224, 224, .3, .3)
a("restroom", 224, 224, .3, .3); a("employees_only", 304, 152, .4, .2); a("dock_1 dock_2", 144, 144, .6, .6, "m"); a("max_height", 512, 88, 3.0, .5156)
a("store_hours", 240, 352, .4, .5867); a("door_auto", 144, 144, .2, .2, "m"); a("door_push door_pull", 112, 64, .14, .08); a("dept_dropoff dept_pickup dept_fitting", 416, 112, 1.2, .323)
a("floor_sale", 320, 320, .9, .9, "m"); a("floor_queue", 352, 160, 1.0, .4545, "m"); a("floor_arrow", 192, 192, .5, .5, "m")
a("park_stop", 176, 176, .6, .6, "m"); a("park_fire", 176, 264, .3, .45); a("park_row_a park_row_b park_row_c", 112, 176, .4, .6286)
a("plate_a plate_b plate_c plate_d", 240, 120, .305, .1525)
# departments
a("bag_soil bag_mulch", 320, 472, .40, .59); a("plant_tag_a plant_tag_b", 96, 144, .05, .075, "m"); a("auto_menu", 384, 384, 1.0, 1.0); a("tire_label", 224, 224, .3, .3, "m"); a("drum_label", 320, 204, .5, .31875)
a("torque_logo", 240, 72, .2, .06); a("fridge_dairy fridge_frozen fridge_drinks", 608, 88, 1.6, .2316, "l"); a("chalk_a chalk_b chalk_c", 240, 176, .3, .22)
a("book_spines", 1024, 208, 1.2, .24375); a("magazines", 576, 192, .84, .28); a("shirt_a shirt_b shirt_c", 176, 176, .28, .28, "m"); a("laptop_stickers", 240, 160, .15, .1, "m")
# liquidators, players, gear
a("patch_player", 256, 256, .09, .09, "m"); a("patch_liq", 368, 248, .11, .0741, "m"); a("no_refunds", 336, 504, .40, .60, "m"); a("liq_truck", 512, 256, 1.6, .8, "m"); a("liq_percent", 224, 224, .5, .5, "m")
a("paperbag", 336, 440, .28, .3667); a("name_tag", 144, 88, .075, .0458); a("medkit", 176, 176, .14, .14); a("pills_label", 240, 88, .12, .044); a("battery_label", 240, 120, .09, .045); a("ammo_label", 240, 120, .12, .06)
a("claymore_text", 240, 88, .16, .0587); a("smoke_label", 152, 88, .09, .0521); a("cash_bill", 384, 160, .156, .065)

def pack(old):
    """Largest first into the free space (maximal rectangles, best short side)."""
    free = [(0, 0, SIZE, SIZE)]; res = {}
    def cut(x, y, w, h):
        nonlocal free; nf = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy: nf.append((fx, fy, fw, fh)); continue
            if x > fx: nf.append((fx, fy, x - fx, fh))
            if x + w < fx + fw: nf.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy: nf.append((fx, fy, fw, y - fy))
            if y + h < fy + fh: nf.append((fx, y + h, fw, fy + fh - y - h))
        free = [r for i, r in enumerate(nf) if not any(j != i and q[0] <= r[0] and q[1] <= r[1] and q[0] + q[2] >= r[0] + r[2] and q[1] + q[3] >= r[1] + r[3] and (q != r or j < i) for j, q in enumerate(nf))]
    for n, (w, h, *_r) in S.items():
        if n in old and old[n][2:] == [w, h]: res[n] = old[n]; cut(old[n][0] - GAP // 2, old[n][1] - GAP // 2, w + GAP, h + GAP)
    todo = sorted((n for n in S if n not in res), key=lambda n: (-max(S[n][:2]), -S[n][0] * S[n][1])); miss = []
    for n in todo:
        w, h = S[n][0] + GAP, S[n][1] + GAP; best = None
        for fx, fy, fw, fh in free:
            if fw >= w and fh >= h:
                k = (min(fw - w, fh - h), max(fw - w, fh - h), fy, fx)
                if best is None or k < best[0]: best = (k, fx, fy)
        if not best: miss.append(n); continue
        _, x, y = best; res[n] = [x + GAP // 2, y + GAP // 2, S[n][0], S[n][1]]; cut(x, y, w, h)
    return res, miss
def build():
    area = sum(v[0] * v[1] for v in S.values()); print(f"[sign] {len(S)} pieces, {area / SIZE / SIZE:.1%} of the sheet")
    old = {k: v for k, v in json.load(open(OUT)).items() if not k.startswith("_")} if os.path.exists(OUT) and "--repack" not in sys.argv else {}
    res, miss = pack(old)
    if miss: sys.exit(f"no room for {miss}")
    about = "name -> [x, y, width, height] in pixels, origin top left, sheet 4096 x 4096. _meters: natural size. _cutout: has a transparent outline, use material sign_mask (material sign shows the same art on a plain backing). _lit: meant to glow, use material sign_lit. Helper: art/textures/atlas_uv.py"
    J = lambda o: json.dumps(o)
    s = "{\n" + f' "_about": {J(about)},\n "_texture": "tex/sign_atlas_a", "_size": {SIZE},\n' + ",\n".join(f' "{n}": {J(res[n])}' for n in S) + ",\n"
    s += ' "_meters": ' + J({n: [v[2], v[3]] for n, v in S.items()}) + ',\n "_cutout": ' + J([n for n, v in S.items() if "m" in v[4]]) + ',\n "_lit": ' + J([n for n, v in S.items() if "l" in v[4]]) + "\n}\n"
    json.loads(s); open(OUT, "w").write(s); print("[sign] ->", OUT)
if __name__ == "__main__": build()

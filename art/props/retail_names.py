"""Names and rectangles of the store fixture textures. Plain data, used by retail_tex.py (draws them) and by the modelling scripts (reads them).
rt_palette  256 px: 16 x 16 swatches. In models a material written as '@red' means: this swatch of rt_palette.
rt_trim    2048 px: hardware details. STRIPS run the full height and tile in V; PARTS are single pictures.
rt_labels  2048 px: wrap-around drink labels and small packs that the shared package atlas does not have."""
PAL = {}
def _p(rough, metal, **kv): PAL.update({k: (v, rough, metal) for k, v in kv.items()})
_p(.36, 0, white="#dedbd2", cream="#d9ceb2", black="#1b1c1e", charcoal="#303235", gray="#7c7e80", lgray="#aeb0b0", red="#a51f1c", dred="#6d1614", orange="#c8571a", tag="#e06a26", yellow="#d8a51d", lime="#7fa62a", green="#2c7a3a", evergreen="#0e5a4a",
   dgreen="#0a3a30", teal="#147a80", cyan="#2f9fc4", blue="#1f58a8", navy="#182c55", purple="#5b2f86", pink="#c7517f", brown="#5a3a22", tan="#a98a5e", ivory="#d6cfbb")
_p(.78, 0, m_white="#cfcbc0", m_gray="#8a8a86", m_dgray="#454644", m_black="#222221", m_red="#8c2a22", m_orange="#b9581f", m_yellow="#b8912d", m_green="#3f6b3a", m_blue="#2e4f82", m_navy="#1f2a42", m_brown="#5b4029", terracotta="#a4553a", m_tan="#a08a68", kraft="#9a7650",
   m_pink="#b77088", m_teal="#2f6e6e", m_plum="#573450", m_sage="#8a9a7c", m_sky="#8fa9ba", m_sand="#b9a888", foam_w="#d8d6cf", dust="#6f675a", soot="#1c1a18")
# metals keep a share of plain color: store metal is dull and dusty, and pure metal turns black in a flashlight beam as soon as one is out of its highlight
_p(.27, .76, steel="#a9abad", alu="#b9bbbd", dsteel="#5c5e61", brass="#b08d4a", copper="#a8623f", lid="#c3c4c3", gold="#c9a04a")
_p(.55, .70, zinc="#8f9294", dzinc="#66696b", rusty="#6b4630")
_p(.07, 0, cola="#1d0e0a", water="#9fc3cf", osoda="#d8661a", lsoda="#8dbb3a", punch="#a81626", grape="#4a1f5e", oil="#c98f1c", soy="#241410", jelly="#7c1422", pickle="#5f6f24", salsa="#9a2a14", peanut="#a9713a", amber="#7a3d0e", syrup="#3a1a0a", blueglass="#2a5a86", clear="#b8c4c4", milk="#e4e2da", wash="#2c79b8")
_p(.5, 0, rack_g="#17513f", rack_o="#c65a1c", safety="#d29a12", panel="#b9b5a8", kick="#25272a", belt="#1a1a1b", bumper="#2a2b2d", hanger="#c9c6bd", breaker_gray="#74797b")
_p(.3, 0, led_red="#ff2a18", led_green="#2cff62", led_amber="#ffa21c", led_white="#fff4e0", led_blue="#3aa0ff", led_off="#3a1210")
_p(.92, 0, cloth_red="#7c1f22", cloth_blue="#2b4870", cloth_gray="#75746f", cloth_white="#cfcabd", cloth_green="#405c44", cloth_teal="#2a6668", cloth_must="#a77f2c", cloth_plum="#54324c", rope="#a58e66", moss="#4b5a2b", dirt="#4a3a2a")
_p(.55, 0, s_white="#d8d5cb", s_black="#1d1e20", s_red="#a02420", s_blue="#2257a0", s_pink="#c0557f", s_navy="#1a2e56", s_yellow="#d2a324", s_green="#2c743a", s_orange="#c25a20")      # satin: caps and lids
_p(.48, .60, tin="#b3b1aa")
PAL_N, PAL_PX = 16, 256
def pal_uv(name): i = list(PAL).index(name); return ((i % PAL_N + .5) / PAL_N, 1 - (i // PAL_N + .5) / PAL_N)
assert len(PAL) <= PAL_N * PAL_N

TRIM_PX = 2048
STRIPS = dict(                                               # name: (x, width px, meters across, meters per full height)
    upright_w=(0, 64, .032, 1.024), rack=(72, 144, .080, 1.25), flute=(224, 32, .006, .64), ribs=(264, 64, .05, .5), louver=(336, 160, .20, 1.0), webbing=(504, 64, .04, .5), treads=(576, 160, .20, 1.0))
PARTS = dict(                                                # name: (x, y, w, h) pixels from the top left
    keypad=(760, 8, 320, 320), register=(1088, 8, 320, 320), wheel=(1416, 8, 256, 256), scanner=(1680, 8, 320, 320), laptop_keys=(760, 336, 640, 256), pinpad=(1408, 336, 176, 336), vent=(1592, 336, 256, 256), lens=(1856, 336, 160, 160),
    cashslot=(760, 600, 448, 128), cardslot=(760, 736, 288, 112), receipt=(1056, 736, 288, 112), coins=(1216, 600, 176, 128), gauge=(1856, 504, 160, 160), speaker=(1592, 600, 192, 192), lock=(1408, 680, 96, 96), screw=(1512, 680, 64, 64),
    vend_keys=(760, 856, 224, 608), claw_deck=(992, 856, 512, 288), ports=(992, 1152, 384, 72), touchpad=(1384, 1152, 192, 128), outlet=(1792, 672, 112, 176), warn_a=(1512, 800, 272, 160), warn_b=(1512, 968, 272, 160), barcode=(1792, 856, 192, 96),
    breakers=(992, 1288, 512, 624), hinge=(1912, 672, 64, 176), plate=(1584, 1136, 192, 144), monitor_back=(1512, 1288, 384, 288), basket=(1512, 1584, 384, 256), slots_h=(760, 1472, 224, 224), knob=(1792, 960, 160, 160), keys_row=(992, 1232, 384, 48), peel=(1784, 1128, 176, 144), grille=(760, 1704, 224, 224))
def strip_uv(name): x, w, *_ = STRIPS[name]; return (x + 1.5) / TRIM_PX, (x + w - 1.5) / TRIM_PX, 1 / STRIPS[name][3]        # u0, u1, v repeats per meter
def part_uv(name): x, y, w, h = PARTS[name]; return ((x + 1) / TRIM_PX, 1 - (y + h - 1) / TRIM_PX, (x + w - 1) / TRIM_PX, 1 - (y + 1) / TRIM_PX)

LABEL_PX = 2048                                              # drink labels: 512 x 256, wrap once around, brand faces u = .5
DRINKS = ["second_rate", "lime_mgmt", "you_late", "punch_out", "tap_dance", "oils_well", "soy_far", "ketchup_later", "grape_nephew", "root_cause", "ice_tea", "sparkle"]
WRAPS = {n: ((i % 4) * 512, (i // 4) * 256, 512, 256) for i, n in enumerate(DRINKS)}
SMALL = dict(                                                # flat fronts
    towel_tag=(0, 768, 256, 160), tote_label=(256, 768, 256, 160), hose_card=(512, 768, 320, 256), glove_card=(832, 768, 224, 256), petcan=(1056, 768, 512, 160), washer=(1568, 768, 480, 320), leash_card=(1056, 928, 256, 320), mat_wrap=(1312, 928, 256, 160), filter_box=(0, 928, 256, 256), tool_case=(256, 928, 256, 160),
    pot_tag=(1312, 1088, 128, 160), tee_card=(832, 1024, 224, 224), poster_shift=(1568, 1088, 384, 512), receipt_long=(1952, 1088, 96, 512), flyer_wet=(0, 1184, 400, 520), promo_floor=(400, 1184, 432, 432), lanes_open=(832, 1248, 512, 160), kiosk_menu=(832, 1408, 384, 256), kiosk_rules=(1216, 1408, 352, 256), bagtag=(1344, 1248, 224, 160), battery_card=(0, 1704, 256, 320), bulbs_card=(256, 1704, 256, 320), cables_card=(512, 1704, 256, 320), pills_strip=(768, 1664, 512, 128), poly_bag=(768, 1792, 256, 256), candy_a=(1024, 1792, 256, 128), candy_b=(1280, 1792, 256, 128), gum_a=(1024, 1920, 256, 128), gum_b=(1280, 1920, 256, 128), mag_a=(1568, 1600, 240, 320), mag_b=(1808, 1600, 240, 320))
def wrap_uv(name): x, y, w, h = WRAPS[name]; return (x / LABEL_PX, 1 - (y + h - 2) / LABEL_PX, (x + w) / LABEL_PX, 1 - (y + 2) / LABEL_PX)
def small_uv(name): x, y, w, h = SMALL[name]; return ((x + 1) / LABEL_PX, 1 - (y + h - 1) / LABEL_PX, (x + w - 1) / LABEL_PX, 1 - (y + 1) / LABEL_PX)
def small_m(name, width): x, y, w, h = SMALL[name]; return width, width * h / w

BOX_PX = 2048                                                # carton artwork, 1 px = 1 mm: design -> face -> (x, y, w, h). f = long side, s = short side, t = top
BOXES = dict(
    a1=dict(f=(0, 0, 600, 400), s=(600, 0, 400, 400), t=(1000, 0, 600, 400), size=(.6, .4, .4)), a2=dict(f=(0, 400, 600, 400), s=(600, 400, 400, 400), t=(1000, 400, 600, 400), size=(.6, .4, .4)), a3=dict(f=(0, 800, 600, 400), s=(600, 800, 400, 400), t=(1000, 800, 600, 400), size=(.6, .4, .4)),
    b1=dict(f=(0, 1200, 450, 300), s=(450, 1200, 350, 300), t=(800, 1200, 450, 350), size=(.45, .30, .35)), b2=dict(f=(1250, 1200, 450, 300), s=(1700, 1200, 348, 300), t=(0, 1550, 450, 350), size=(.45, .30, .35)),
    c1=dict(f=(450, 1550, 350, 200), s=(800, 1550, 250, 200), t=(1050, 1550, 350, 250), size=(.35, .20, .25)), c2=dict(f=(1400, 1550, 350, 200), s=(1750, 1550, 250, 200), t=(450, 1750, 350, 250), size=(.35, .20, .25)), c3=dict(f=(800, 1800, 350, 200), s=(1150, 1800, 250, 200), t=(1400, 1800, 350, 248), size=(.35, .20, .25)),
    plain=dict(f=(1600, 0, 448, 400), s=(1600, 400, 448, 400), t=(1600, 800, 448, 400), size=(.448, .4, .4)))                              # unprinted: f scuffed outside, s cleaner outside, t inside of a box
def box_uv(design, face): x, y, w, h = BOXES[design][face]; return ((x + 1.5) / BOX_PX, 1 - (y + h - 1.5) / BOX_PX, (x + w - 1.5) / BOX_PX, 1 - (y + 1.5) / BOX_PX)

SHELF_PX = 2048                                              # painted shelf steel: two back panels (1.2 x 1.95 m) on top, six boards (1.2 x 0.41 m, v = 1 at the back) below, a clean band for lips and small parts
def shelf_panel(i): x = (i % 2) * .5; return (x + .004, .520, x + .496, .996)
def shelf_board(i): x = (i % 2) * .5; y = (i // 2 % 3) / 6; return (x + .003, y + .002, x + .497, y + .165)
SHELF_CLEAN = (.01, .5035, .99, .5155)

SPINES = [(0, 36.4, 180), (36.4, 29.1, 200), (65.6, 32.0, 180), (97.6, 38.3, 180), (135.9, 47.5, 208), (183.4, 45.9, 180), (229.3, 27.6, 200), (257.0, 43.6, 208), (300.5, 44.0, 180), (344.6, 28.0, 190), (372.6, 40.5, 180), (413.1, 45.4, 208), (458.5, 38.2, 208), (496.7, 39.4, 180), (536.1, 36.5, 180), (572.6, 40.1, 208), (612.7, 33.8, 190), (646.5, 28.5, 200), (675.0, 34.2, 180), (709.2, 26.6, 208), (735.8, 30.9, 208), (766.7, 30.5, 208), (797.2, 29.9, 200), (827.1, 35.5, 200), (862.6, 37.3, 208), (899.9, 32.2, 190), (932.1, 47.0, 190), (979.2, 30.0, 208)]
SPINE_M = 1.2 / 1024                                         # book_spines in the shared sign atlas: (x, width, height) in its pixels of every whole spine; meters per pixel
TAG_PX = (2048, 1024)                                        # price tags, one per product, 72 x 36 mm; below them a band of plain price rail
TAG_M = (.072, .036)
OWN_TAGS = dict(                                             # goods that the package atlas does not have: name on the tag, price
    second_rate=("Second Rate Cola", 1.78), lime_mgmt=("Lime Management", 1.78), you_late=("Orange You Late?", 1.78), punch_out=("Punch Out Early", 2.47), tap_dance=("Tap Dance Water", 1.24), oils_well=("Oil's Well", 6.97), soy_far=("Soy Far So Good", 2.34),
    ketchup_later=("Ketchup Later", 2.88), grape_nephew=("Grape Nephew", 2.98), root_cause=("Root Cause", 1.78), ice_tea=("Nice Try Iced Tea", 1.98), sparkle=("Bubble Trouble", 1.64), towels=("Bath Towels 2 pk", 8.97), tote_a=("Storage Tote 18 gal", 9.97), tote_b=("Tote, Orange Lid", 10.97),
    ball_a=("Play Ball 9 in", 3.97), ball_b=("Play Ball 8 in", 2.97), ball_c=("Play Ball 10 in", 4.97), pot_a=("Clay Pot 10 in", 7.97), pot_b=("Clay Pot 7 in", 4.97), pot_c=("Glazed Pot 9 in", 11.97), hose=("Kink Free Hose 50 ft", 24.97), can_water=("Watering Can", 12.97), washer=("Washer Fluid 1 gal", 3.97),
    toolcase=("Torque Tool Set", 39.97), filters=("Oil Filter", 8.97), batt=("Watt's Left AA", 4.97), bulbs=("Dim Idea Light", 5.97), cables=("Wrong Cable 6 ft", 9.97), leash=("Lead On Leash", 12.97), petcan=("Chow, Finally", 1.28), paperback=("Paperbacks", 7.97), hardcover=("Hardcovers", 16.97), magazine=("Magazines", 4.97),
    last_chance=("Last Chance", 1.00))
SALE = set("crunch_oclock grandmas_alibi pancake_panic loud_chips trail_mixup soup_yesterday mild_panic lint_condition load_bearing bone_zone rc_commuter dart_blaster snap_judgment thumb_war blendetta nope slick_decision seed_money good_boy second_rate you_late oils_well sparkle tote_b ball_a hose toolcase cables petcan hardcover last_chance".split())
def tag_list():
    """[(product, name, price)] in sheet order: the 64 products of the package atlas, then our own."""
    import json, os
    c = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures", "pkg_atlas.json")))["cells"]; return [(q["id"], q["name"], q["price"]) for q in c] + [(k, n, p) for k, (n, p) in OWN_TAGS.items()]
_TAGS = {}
def tag_cell(i): return (i % 11) * 186 + 5, (i // 11) * 96 + 4, 176, 88                                              # pixels from the top left
def tag_uv(name):
    if not _TAGS: _TAGS.update({t[0]: i for i, t in enumerate(tag_list())})
    x, y, w, h = tag_cell(_TAGS[name]); W, H = TAG_PX; return ((x + .5) / W, 1 - (y + h - .5) / H, (x + w - .5) / W, 1 - (y + .5) / H)
TAG_RAIL = (.004, 1 - 1019 / 1024, .996, 1 - 965 / 1024)

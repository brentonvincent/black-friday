"""Names shared by the department scripts: palette swatches (dp_pal, 256 px, 16 x 16) and atlas rectangles (depts_atlas.json).
In models a material written as '@red' means "this swatch of dp_pal"; '@metal:red', '@cloth:red' and '@glow:red' pick the surface type."""
import json, os
PAL = {}
def _p(rough, metal, **kv): PAL.update({k: (v, rough, metal) for k, v in kv.items()})
_p(.36, 0, white="#dedbd2", cream="#d9ceb2", black="#1b1c1e", charcoal="#303235", gray="#7c7e80", lgray="#aeb0b0", red="#a51f1c", dred="#6d1614", orange="#c8571a", tag="#e06a26", yellow="#d8a51d", lime="#7fa62a", green="#2c7a3a", evergreen="#0e5a4a",
   dgreen="#0a3a30", teal="#147a80", cyan="#2f9fc4", blue="#1f58a8", navy="#182c55", purple="#5b2f86", pink="#c7517f", brown="#5a3a22", tan="#a98a5e", ivory="#d6cfbb")
_p(.78, 0, m_white="#cfcbc0", m_gray="#8a8a86", m_dgray="#454644", m_black="#222221", m_red="#8c2a22", m_orange="#b9581f", m_yellow="#b8912d", m_green="#3f6b3a", m_blue="#2e4f82", m_navy="#1f2a42", m_brown="#5b4029", terracotta="#a4553a", m_tan="#a08a68", kraft="#9a7650",
   m_pink="#b77088", m_teal="#2f6e6e", m_plum="#573450", m_sage="#8a9a7c", m_sky="#8fa9ba", m_sand="#b9a888", foam_w="#d8d6cf", dust="#6f675a", soot="#1c1a18")
_p(.24, 1, steel="#a9abad", alu="#b9bbbd", dsteel="#5c5e61", brass="#b08d4a", copper="#a8623f", lid="#c3c4c3", gold="#c9a04a")
_p(.55, 1, zinc="#8f9294", dzinc="#66696b", rusty="#6b4630")
_p(.07, 0, cola="#1d0e0a", water="#9fc3cf", osoda="#d8661a", lsoda="#8dbb3a", punch="#a81626", grape="#4a1f5e", oil="#c98f1c", soy="#241410", jelly="#7c1422", pickle="#5f6f24", salsa="#9a2a14", peanut="#a9713a", amber="#a34f12", syrup="#3a1a0a", blueglass="#2a5a86", clear="#b8c4c4", milk="#e4e2da", wash="#2c79b8")
_p(.5, 0, rack_g="#17513f", rack_o="#c65a1c", safety="#d29a12", panel="#b9b5a8", kick="#25272a", belt="#1a1a1b", bumper="#2a2b2d", hanger="#c9c6bd", breaker_gray="#74797b", skin_a="#c99b78", mannequin="#d9d5cb", enamel="#e6e3da", trimgray="#3d4043")
_p(.3, 0, led_red="#ff2a18", led_green="#2cff62", led_amber="#ffa21c", led_white="#fff4e0", led_blue="#3aa0ff", led_off="#3a1210", ember="#ff5a14", fridge_white="#e8f3ff")
_p(.92, 0, cloth_red="#7c1f22", cloth_blue="#2b4870", cloth_gray="#75746f", cloth_white="#cfcabd", cloth_green="#405c44", cloth_teal="#2a6668", cloth_must="#a77f2c", cloth_plum="#54324c", rope="#a58e66", moss="#4b5a2b", dirt="#4a3a2a", cloth_black="#1f1f21", cloth_pink="#b98491", cloth_sky="#7e9bb0", cloth_rust="#93482a", cloth_cream="#c9bfa6", wool="#8f8878")
PAL_N, PAL_PX = 16, 256
assert len(PAL) <= PAL_N * PAL_N
def pal_uv(name): i = list(PAL).index(name); return ((i % PAL_N + .5) / PAL_N, 1 - (i // PAL_N + .5) / PAL_N)
PAL_MAT = {"": "dp_pal", "metal": "dp_pal_metal", "cloth": "dp_pal_cloth", "glow": "dp_pal_glow", "soft": "dp_pal_soft", "wet": "dp_pal_wet"}

SHEET_PX = dict(dp_ui=(1024, 1024), dp_decals=(1024, 1024), dp_decals2=(1024, 1024), dp_cold=(2048, 2048), dp_trim=(2048, 2048), dp_lamp=(1024, 1024), dp_leaves=(2048, 2048), dp_food=(2048, 1024), dp_guns=(1024, 1024))
FOOD = dict(apple=(0, 0), green_apple=(1, 0), orange=(2, 0), lemon=(3, 0), potato=(0, 1), cabbage=(1, 1), crust=(2, 1), onion=(3, 1))          # 512 px cells of dp_food
def food(name): x, y = FOOD[name]; return ((x * 512 + 3) / 2048, 1 - (y * 512 + 509) / 1024, (x * 512 + 509) / 2048, 1 - (y * 512 + 3) / 1024)
_atlas = None
def atlas():
    global _atlas
    if _atlas is None: _atlas = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "depts_atlas.json")))
    return _atlas
def cell(name, inset=.5):
    """Atlas cell -> uv rectangle (left, bottom, right, top)."""
    e = atlas()[name]; W, H = SHEET_PX[e["sheet"]]; x, y, w, h = e["rect"]; return ((x + inset) / W, 1 - (y + h - inset) / H, (x + w - inset) / W, 1 - (y + inset) / H)
def cell_m(name): return atlas()[name]["m"]
def sub(r, u0, v0, u1, v1):
    """Part of a uv rectangle, fractions measured from its lower left."""
    return (r[0] + (r[2] - r[0]) * u0, r[1] + (r[3] - r[1]) * v0, r[0] + (r[2] - r[0]) * u1, r[1] + (r[3] - r[1]) * v1)

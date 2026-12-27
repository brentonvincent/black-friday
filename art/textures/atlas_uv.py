"""UV rectangles of the package and sign atlases for model scripts. Plain python, works inside Blender:
  sys.path.insert(0, ".../art/textures"); import atlas_uv as au
  u0, v0, u1, v1 = au.sign("sign_dept_toys")              Blender UVs (v grows upward): u0,v0 = lower left corner, u1,v1 = upper right corner
  au.sign_size("sign_dept_toys")                          natural width, height in meters
  u0, v0, u1, v1 = au.pkg("loud_chips", "front")          part = front | side | top | bottom | label;  a product can be named by id or by (row, col)
  w, h, d = au.pkg_size("loud_chips")                     meters (cans, jars, bottles of rows 2 and 3: diameter, label height, 0)
  u0, v0, u1, v1 = au.leaf("fern"); au.leaf_size("fern")   material leaves (cut-out plants, dry leaves, litter), names: au.leaves()
  u0, v0, u1, v1 = au.lot("price_board"); au.lot_size("price_board")   parking lot, Auto Care, delivery truck; names: au.lots().  Materials lot | lot_mask | lot_lit | lot_decal
  faces = au.pkg_box("honey_hoopla")                      UV corners for all six sides of a box that faces +Y in Blender, see box_corners()
  au.products(kind="can")                                 list of ids
  u0, v0, u1, v1 = au.carton("side_up", .5, .4)           material cardboard_print: a box face of .5 x .4 m with that print in its middle
                                                          (value_center, side_up, overvue_tv, knot_sorry; faces up to about .6 m). Faces without print: material cardboard"""
import json, os
_D = os.path.dirname(os.path.abspath(__file__))
PKG = json.load(open(os.path.join(_D, "pkg_atlas.json"))); SIGN = json.load(open(os.path.join(_D, "sign_atlas.json")))
_BY = {c["id"]: c for c in PKG["cells"]}; _RC = {(c["row"], c["col"]): c for c in PKG["cells"]}

def _uv(r, size): x, y, w, h = r; return x / size, 1 - (y + h) / size, (x + w) / size, 1 - y / size
def cell(p): return _RC[tuple(p)] if isinstance(p, (tuple, list)) else _BY[p]
def pkg(p, part="front"): return _uv(cell(p)["rects"][part], PKG["size"])
def pkg_size(p): return tuple(cell(p)["size_m"])
def products(kind=None, row=None): return [c["id"] for c in PKG["cells"] if (kind is None or c["kind"] == kind) and (row is None or c["row"] == row)]
def sign(name): return _uv(SIGN[name], SIGN["_size"])
def sign_size(name): return tuple(SIGN["_meters"][name])
def carton(name, w, h): u, v = json.load(open(os.path.join(_D, "cardboard_print.json")))[name]; return u - w / 2, v - h / 2, u + w / 2, v + h / 2
LEAF = json.load(open(os.path.join(_D, "leaves_atlas.json")))
def leaf(name): return _uv(LEAF[name], LEAF["_size"])
def leaf_size(name): return tuple(LEAF["_meters"][name])
def leaves(): return [k for k in LEAF if not k.startswith("_")]
LOT = json.load(open(os.path.join(_D, "lot_atlas.json")))
def lot(name): return _uv(LOT[name], LOT["_size"])
def lot_size(name): return tuple(LOT["_meters"][name])
def lots(prefix=""): return [k for k in LOT if not k.startswith("_") and k.startswith(prefix)]
def signs(prefix=""): return [k for k in SIGN if not k.startswith("_") and k.startswith(prefix)]

def box_corners(w, d, h):
    """The six faces of a box standing on the floor, centered on x and y, front towards +Y. Each face: 4 points counter-clockwise seen from outside, starting at that face's lower left."""
    x, y = w / 2, d / 2                                     # facing +Y, the viewer's left is +X
    return dict(front=[(x, y, 0), (-x, y, 0), (-x, y, h), (x, y, h)], back=[(-x, -y, 0), (x, -y, 0), (x, -y, h), (-x, -y, h)],
                right=[(-x, y, 0), (-x, -y, 0), (-x, -y, h), (-x, y, h)], left=[(x, -y, 0), (x, y, 0), (x, y, h), (x, -y, h)],
                top=[(x, y, h), (-x, y, h), (-x, -y, h), (x, -y, h)], bottom=[(x, -y, 0), (-x, -y, 0), (-x, y, 0), (x, y, 0)])
def pkg_box(p):
    """UVs that belong to the points of box_corners(), same order."""
    q = lambda r: [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    f, s, t, b = (pkg(p, k) for k in ("front", "side", "top", "bottom"))
    # The top strip is stored turned a quarter clockwise: its left edge is the front edge, its upper end the viewer's left. The bottom strip is stored turned the other way.
    top = [(t[0], t[3]), (t[0], t[1]), (t[2], t[1]), (t[2], t[3])]; bot = [(b[2], b[1]), (b[2], b[3]), (b[0], b[3]), (b[0], b[1])]
    return dict(front=q(f), back=q(f), right=q(s), left=q(s), top=top, bottom=bot)

"""Hunting, camping and toys: gun_counter, gun_wall, tent_camp, bike, ball_bin, playhouse.
Guns are reduced copies of our own data/mesh/wpn_*, from 7 m on true pictures of them (depts_tex.py guns). Whenever those meshes change: depts_tex.py guns, build/tools/bfcook art/out/tex data/tex dp_guns, then gun_wall and gun_counter here.
blender -b --factory-startup -P art/props/depts_sport.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_soft import *
R3 = lambda x=0, y=0, z=0: Matrix.Rotation(z * D2R, 4, 'Z') @ Matrix.Rotation(y * D2R, 4, 'Y') @ Matrix.Rotation(x * D2R, 4, 'X')
def gun(mb, name, m, hi, extra=(), side=(0, 1, 0)):
    """hi = triangles at full detail; side = direction of the viewers."""
    d = m.to_3x3().inverted() @ Vector(side); d.normalize()
    if mb.lod: mb.merge(game_card(name, d), m); return
    see = tuple(round(x * 2) / 2 for x in d); mb.merge(game_part(name, hi, 2, extra or (fitted(name) if name.startswith("wpn_") else ()), .010, see), m)
LONG = ["wpn_hrifle", "wpn_shotgun", "wpn_sniper", "wpn_rifle", "wpn_hrifle", "wpn_smg", "wpn_shotgun", "wpn_lmg"]

def gun_wall(mb):
    """Dark timber wall: barrel racks left and right, a lit display with five pieces in the middle, ammunition shelves below."""
    L = mb.lod; X, H = 2.50, 2.60; Y0, Y1 = -.125, .125; W = "wood_dark"; r = random.Random(4); rt = random.Random(41); yb = -.095
    mb.box(-X, X, Y0, yb, 0, H, W, faces="YxXyZ", bev=0); mb.box(-X, X, yb, Y1, 0, .10, W, bev=.003); mb.box(-X, X, yb, Y1, H - .06, H, W, bev=.004); mb.box(-X + .04, X - .04, yb, Y1 - .01, H - .62, H - .585, W, bev=.003)
    for x in (-X + .02, -.98, .98, X - .02): mb.box(x - .02, x + .02, yb, Y1 - .004, .10, H - (.62 if abs(x) < 2 else .06), W, bev=.003, turn=True)
    front(mb, "band_hunting", 0, H - .575, Y1 - .035, w=4.92 - .02, h=.505) if False else None; m, R, s = pic("band_hunting"); k = (.5 / 4.90) / (s[1] / s[0]); mb.quad((X - .05, yb + .16, H - .575), (-X + .05, yb + .16, H - .575), (-X + .05, yb + .16, H - .068), (X - .05, yb + .16, H - .068), m, rect=sub(R, 0, .5 - min(.5, k / 2), 1, .5 + min(.5, k / 2)))
    if L == 2: mb.quad((X - .04, yb + .004, .98), (-X + .04, yb + .004, .98), (-X + .04, yb + .004, 1.97), (X - .04, yb + .004, 1.97), "dp_wood_light")
    if L < 2:                                                # grooves in the back boards (light oak, the black guns must stand out in a dark store)
        for z in [.98 + i * .16 for i in range(7)]: [mb.box(a, b, yb, yb + .004, z, z + .150, "dp_wood_light", bev=.0015, faces="YzZ") for a, b in (((-X + .04, -X + .16), (-X + .16, -1.12), (-1.12, -.98), (-.98, -.84), (-.84, .84), (.84, .98), (.98, 1.12), (1.12, X - .16), (X - .16, X - .04)) if L == 0 else ((-X + .04, X - .04),))]          # pieces: the shade of the posts stays beside the posts
    for a, b in ((-X + .04, -1.0), (-.96, .96), (1.0, X - .04)):
        mb.box(a, b, yb, Y1 - .02, H - .632, H - .622, "dp_strip_warm", faces="Yz", mats={"Y": "@metal:brass"})
    # racks: felt lined ledge with cut-outs above
    for sd in (-1, 1):
        a, b = sorted((sd * 1.0, sd * (X - .04))); mb.box(a, b, yb, Y1 - .005, .90, .945, W, bev=.004); mb.box(a, b, yb + .004, Y1 - .012, .945, .949, "@cloth:evergreen", faces="Z"); mb.box(a, b, Y1 - .025, Y1 - .005, .945, .985, W, bev=.003); mb.box(a, b, yb, yb + .055, 1.60, 1.64, W, bev=.004); mb.box(a, b, yb + .055, yb + .062, 1.602, 1.638, "@cloth:evergreen", faces="YzZ" if L == 0 else "Y")
        n = 9; gone = {-1: (3, 4, 7), 1: (1, 6)}[sd]
        for i in range(n):
            x = a + .085 + i * (b - a - .17) / (n - 1)
            if L == 0: [mb.cyl((x + o, yb + .055, 1.62), (x + o, yb + .125, 1.625), .006, "rubber", 6, caps=(False, True)) for o in (-.028, .028)]
            if i in gone: L < 2 and mb.quad((x + .03, yb + .0045, 1.18), (x - .03, yb + .0045, 1.18), (x - .03, yb + .0045, 1.24), (x + .03, yb + .0045, 1.24), "@m_white") if False else None; continue
            nm = LONG[(i + (0 if sd > 0 else 3)) % len(LONG)]; nm = "wpn_shotgun" if nm == "wpn_crossbow" and False else nm; butt = {"wpn_hrifle": .30, "wpn_shotgun": .289, "wpn_sniper": .337, "wpn_rifle": .294, "wpn_smg": .245, "wpn_lmg": .34, "wpn_crossbow": .305}[nm]
            yaw = 62 + r.uniform(-4, 4); m = Matrix.Translation((x, .012, .953 + butt)) @ R3(z=yaw) @ R3(x=90) @ Matrix.Translation((0, 0, -.02)); gun(mb, nm, m, 720)
            if L < 2: tag_at(mb, x + .02, Y1 - .003, 1.16 + rt.uniform(-.02, .02), rt)          # own dice: the shelves below must hold the same boxes at every distance
        if L < 2: wire(mb, (a + .02, .07, 1.205), (b - .02, .07, 1.21), .03, .0035, "@metal:steel", 14, 4); mb.box(b - .035, b - .005, .045, .095, 1.17, 1.24, "@metal:brass", bev=.004)
    # middle: display pieces lying on brackets
    for i, (nm, z, x, f) in enumerate((("wpn_sniper", 1.80, .10, 1), ("wpn_rifle", 1.585, .46, 1), ("wpn_lmg", 1.345, .44, 1), ("wpn_shotgun", 1.115, .44, 1), ("wpn_crossbow", 1.44, -.46, 1))):
        c = {"wpn_sniper": .26, "wpn_rifle": .14, "wpn_smg": .05, "wpn_crossbow": .14, "wpn_lmg": .21, "wpn_shotgun": .21}[nm]
        top = nm == "wpn_crossbow"; gun(mb, nm, Matrix.Translation((x - c * 1, yb + (.105 if top else .072), z)) @ R3(z=-90) @ R3(y=-90 if top else 0), 1600 if top else 1400)
        if L < 2: [mb.tube(bend([(x + o, yb + .003, z - .010), (x + o, yb + .062, z - .010), (x + o, yb + .062, z + .010)], .008, 2), .0045, "@metal:brass", 6) for o in (-.16, .14)]; front(mb, "dc_tag_gun_" + "ab"[i % 2], x + .30, z - .125, yb + .02, w=.05) if L == 0 else None
    front(mb, "dc_gunrule", -.55, .985, yb + .0052, w=.34)
    # shelves with ammunition
    mb.box(-X + .04, X - .04, yb, Y1 - .01, .50, .522, W, bev=.002); mb.box(-X + .04, X - .04, yb, yb + .003, .10, .90, W, faces="Y")
    for z, top in ((.10, .50), (.522, .90)):
        for a, b in ((-X + .05, -1.01), (-.95, .95), (1.01, X - .05)):
            x = a + .02
            while x < b - .10:
                q = r.randrange(3); w, h, d = ((.135, .062, .075), (.155, .095, .11), (.105, .05, .07))[q]; col = ("dc_ammo_a", "dc_ammo_b", "dc_ammo_c")[q]; n_ = r.randint(1, max(1, int((top - z - .06) / h))) if r.random() > .16 else 0
                for j in range(n_):
                    e0, e1 = r.uniform(0, .004), r.uniform(0, .012)
                    if L == 2 and j: continue
                    hh = h * n_ if L == 2 else h; m_, R, _ = pic(col); mb.box(x + e0, x + w, Y1 - .035 - d, Y1 - .035 - e1, z + j * h, z + j * h + hh - .001, m_, faces="YxXZ" if L == 0 else "Y", bev=0, rects={"Y": R, "x": sub(R, .0, .0, .06, 1), "X": sub(R, 0, 0, .06, 1), "Z": sub(R, .0, .92, 1, 1)})
                x += w + r.uniform(.006, .02) + (.12 if r.random() < .1 else 0)
        if L < 2: m_, R, _ = pic("shelf_strip_b"); [mb.quad((x1, Y1 - .0095, z + .0), (x0, Y1 - .0095, z + .0), (x0, Y1 - .0095, z + .032), (x1, Y1 - .0095, z + .032), m_, rect=R) for x0, x1 in ((-2.45, -1.02), (-.95, .45), (.97, 2.40))] if False else None
def tag_at(mb, x, y, z, r):
    with mb.at((x, y, z), (0, 0, r.uniform(-25, 25))): n = "dc_tag_gun_" + "ab"[int(abs(x) * 9) % 2]; w, h = fit(n, .036); front(mb, n, 0, -h, 0, w, h, two=mb.lod == 0); mb.lod == 0 and mb.tube([(0, 0, 0), (-.012, -.02, .06)], .0008, "@white", 3)

def gun_counter(mb):
    """Glass counter with handguns, scopes and knives on felt; wooden ends, mat and bell on top."""
    L = mb.lod; X, Y, H = 2.50, .40, 1.05; W = "wood_dark"; B = "@metal:brass"; r = random.Random(3); FELT = "@cloth:cloth_cream"; zb = .46
    mb.box(-X, X, -Y, Y - .02, .10, zb, W, bev=.004); mb.box(-X + .03, X - .03, -Y + .05, Y - .08, 0, .10, "@kick", faces="xXyY")
    if L < 2:
        for i in range(5): a, b = -X + .05 + i * .98, -X + .05 + i * .98 + .96; mb.box(a, b, Y - .02, Y - .005, .135, zb - .035, W, bev=.004); mb.box(a + .06, b - .06, Y - .005, Y - .0035, .185, zb - .085, W, bev=0, faces="Y")
    for x0, x1 in ((-X, -X + .06), (X - .06, X)): mb.box(x0, x1, -Y, Y, zb, H - .022, W, bev=.004, turn=True)
    mb.box(-X + .06, X - .06, -Y, -Y + .020, zb, H - .022, W, faces="yYZ"); mb.box(-X, X, -Y, -Y + .20, H - .022, H, W, bev=.004); mb.box(X - .34, X, -Y + .20, Y, H - .022, H, W, bev=.004); mb.box(-X, -X + .06, -Y + .20, Y, H - .022, H, W, bev=.004)
    mb.quad((X - .06, Y - .004, zb), (-X + .06, Y - .004, zb), (-X + .06, Y - .004, H - .022), (X - .06, Y - .004, H - .022), "dp_glass_case"); mb.quad((X - .34, Y, H - .001), (-X + .06, Y, H - .001), (-X + .06, -Y + .20, H - .001), (X - .34, -Y + .20, H - .001), "dp_glass_case")
    mb.box(-X, X, Y - .012, Y, zb - .005, zb + .014, B, faces="yYzZ"); mb.box(-X, X, Y - .014, Y + .001, H - .022, H, B, bev=.002, faces="yYzZ"); [mb.box(x - .008, x + .008, Y - .012, Y, zb, H - .02, B, faces="xXY") for x in (-1.24, -.0, 1.24)]
    mb.box(-X + .07, X - .07, Y - .040, Y - .018, H - .036, H - .024, "dp_strip_warm", faces="yYzZ", mats={"Y": B, "Z": B})
    # felt floor and a raised step
    mb.box(-X + .06, X - .06, -Y + .02, Y - .012, zb, zb + .006, FELT, faces="Z"); y1 = .06; mb.poly([(X - .06, y1, zb + .10), (X - .06, y1 - .30, zb + .22), (-X + .06, y1 - .30, zb + .22), (-X + .06, y1, zb + .10)], (0, .37, .93), FELT); mb.quad((X - .06, y1, zb + .006), (-X + .06, y1, zb + .006), (-X + .06, y1, zb + .10), (X - .06, y1, zb + .10), FELT); mb.quad((X - .06, y1 - .30, zb + .22), (-X + .06, y1 - .30, zb + .22), (-X + .06, y1 - .30, H - .03), (X - .06, y1 - .30, H - .03), FELT)
    kinds = [("wpn_revolver", 1000, ()), ("wpn_pistol", 420, ()), ("wpn_mpistol", 800, ())]; tilt = math.degrees(math.atan2(.12, .30)); i = 0
    for k in range(13):                                      # upper step
        x = X - .22 - k * .355
        if k in (4, 9): continue                             # sold (or taken)
        nm, t, ex = kinds[k % 3]; m = Matrix.Translation((x, y1 - .15, zb + .165)) @ R3(x=-tilt) @ R3(z=-90 + r.uniform(-6, 6)) @ R3(y=90) @ Matrix.Translation((-.0, .06, 0)) if False else Matrix.Translation((x - .06, y1 - .13, zb + .178)) @ R3(x=-tilt) @ R3(x=-90) @ R3(z=-90 + r.uniform(-5, 5)) @ Matrix.Translation((0, 0, 0))
        gun(mb, nm, m, t, ex, (0, .5, 1))
        if L < 2:
            with mb.at((x, y1 - .008, zb + .105), (48, 0, 0)): front(mb, "tag_e", 0, 0, 0, w=.062) if k % 3 == 1 else front(mb, "dc_tagset", 0, -.008, 0, w=.040)
    for k in range(14):                                      # floor: sights, magazines, knives, boxes
        x = X - .20 - k * .335; q = k % 5; y = .20 + r.uniform(-.02, .02); z = zb + .007
        if k in (6, 10): continue
        if q in (0, 2): nm, dz = (("att_scope4", .007), ("att_holo", .007))[q // 2]; gun(mb, nm, Matrix.Translation((x, y, z + dz)) @ R3(z=60 + r.uniform(-30, 30)), 420, side=(0, 0, 1))
        elif q == 1: gun(mb, "att_suppressor", Matrix.Translation((x + .08, y, z + .019)) @ R3(z=90 + r.uniform(-9, 9)), 160, side=(0, 0, 1)); gun(mb, "att_laser", Matrix.Translation((x - .02, y - .07, z + .007)) @ R3(z=30), 160, side=(0, 0, 1))
        elif q == 3: m_, R, _ = pic("dc_ammo_a"); mb.box(x - .068, x + .068, y - .04, y + .035, z, z + .062, m_, rects={"Y": R, "x": sub(R, 0, 0, .06, 1), "X": sub(R, 0, 0, .06, 1), "Z": sub(R, 0, .9, 1, 1)}, faces="xXYZ")
        elif L == 2:
            with mb.at((x, y, z), (0, 0, r.uniform(-16, 16))): mb.quad((-.02, -.012, .004), (.12, -.012, .004), (.12, .013, .004), (-.02, .013, .004), "@metal:steel"); mb.quad((-.125, -.012, .016), (-.02, -.012, .016), (-.02, .012, .016), (-.125, .012, .016), "wood_dark")
        else:                                                # hunting knife next to its sheath
            with mb.at((x, y, z), (0, 0, r.uniform(-16, 16))): mb.poly([(-.02, -.012, .004), (.10, -.012, .004), (.128, .004, .004), (.098, .013, .004), (-.02, .013, .004)], (0, 0, 1), "@metal:steel"); mb.box(-.125, -.02, -.012, .012, .0, .018, "wood_dark", bev=.005); mb.box(-.024, -.018, -.018, .018, 0, .016, B, bev=.001)
        if L < 2 and k % 2 == 0: card(mb, "tag_e", x, y + .085, z, w=.055, tilt=30)
    if L < 2:                                                # on the wooden end: rubber mat with a cleaning rod, a bell, sign
        mb.box(X - .33, X - .03, -.06, .30, H, H + .003, "@cloth:charcoal", faces="xXyYZ"); mb.cyl((X - .30, .02, H + .006), (X - .06, .24, H + .006), .003, B, 6); mb.rev([(.030, 0), (.034, .003), (.030, .012), (.018, .026), (0, .030)], "@metal:steel", 14) if False else None
        with mb.at((X - .10, -.20, H)): mb.rev([(.040, 0), (.042, .006), (.036, .010), (.034, .022), (.018, .036), (0, .040)], "@metal:steel", 16); mb.cyl((0, 0, .038), (0, 0, .046), .005, "@metal:steel", 8)
    card(mb, "dc_gunrule", X - .22, -.28, H, w=.26, tilt=8)

# ------------------------------------------------------------------------------------------------ camping
def tent_camp(mb):
    """Two-pole dome tent with a rain fly; the door is rolled aside, a lantern burns inside."""
    L = mb.lod; X, Y, H = 1.10, .97, 1.36; A = "dp_rip_orange"; B = "dp_rip_gray"; F = "dp_rip_teal"; N = "dp_rip_navy"; nu = (10, 6, 4)[min(L, 2)]; top = .5558
    def pole(c, v): a = (1 - v) * math.pi / 2; q = math.sin(a) ** .72; return Vector((c[0] * X * q, c[1] * Y * q, H * math.cos(a) ** .80))
    C = [(-1, 1), (1, 1), (1, -1), (-1, -1)]                 # corners, seen from above, going from front right to front left ...
    bow = lambda s: 4 * s * (1 - s)
    def panel(i, s, v, out=0.0, sag=.17):
        a, b = pole(C[i], v), pole(C[(i + 1) % 4], v); p = a.lerp(b, s); mid = Vector((0, 0, p.z)) - p; w = bow(s); k = sag * w * (1 - v) ** .6 * (.35 + .65 * min(1, v * 3)); p += mid * k; wr = .006 * math.sin(s * 21 + v * 9 + i) * math.sin(v * 17 + i * 2) * w * (L < 2); n = Vector((p.x, p.y, .35 * p.z)); n = n.normalized() if n.length > 1e-6 else Vector((0, 0, 1)); return p + n * (out + wr)
    # walls: the same lines around the door at every distance, so that it never changes its shape
    vs = (0, .072, .1507, .245, .3393, .4507, .5557, .6636, .7737, .8860, 1) if L == 0 else (0, .13, .28, .42, top, .78, 1) if L == 1 else (0, .25, top, .78, 1)
    def node(i, s, v):                                       # close up, the cloth around a window ends at its rim: hidden cloth would only bleed darkness into the baked light around it
        ra = (.27, .20, .27)[i - 1]; a, b = (s - .5) / (ra * .83), (v - .245) / .0943; m = max(abs(a), abs(b))
        if L or not i or not .97 < m < 1.03: return s, v
        x, y = min(1, abs(a)), min(1, abs(b)); x, y = (.826, .826) if min(x, y) > .97 else (x, (1 - x ** 3.636) ** .275) if y > .97 else ((1 - y ** 3.636) ** .275, y); return .5 + math.copysign(ra * .955 * x, a), .245 + math.copysign(.115 * .955 * y, b)
    for i in range(4):
        us = (0, .15, .30, .50, .70, .85, 1) if i == 0 and L else (0, .11, .22, .336, .42, .5, .58, .664, .78, .89, 1) if i == 2 and L == 0 else (0, .1, .19, .2786, .39, .5, .61, .7214, .81, .9, 1) if i and L == 0 else [k / nu for k in range(nu + 1)]; V, ix, Fa, U = [], {}, [], []; hw = (.27, .20, .27)[i - 1] * .83
        for sd in (0, 1):
            for s0, s1 in zip(us, us[1:]):
                for v0, v1 in zip(vs, vs[1:]):
                    if i == 0 and s0 > .29 and s1 < .71 and v1 < .56: continue          # the door
                    if sd and L == 2 and (i == 0 or v1 > .56): continue                  # inside: only what the door shows
                    if sd == 0 and L == 0 and i and s0 > .5 - hw and s1 < .5 + hw and v0 > .15 and v1 < .34: continue        # behind the window net
                    q = [(s1, v0), (s0, v0), (s0, v1), (s1, v1)]; f = []
                    for s_, v_ in q:
                        key = (round(s_, 4), round(v_, 4), sd)
                        if key not in ix: ix[key] = len(V); V.append(tuple(panel(i, *node(i, s_, v_), -.004 * sd)))
                        f.append(ix[key])
                    uv = [(s_ * 4.2 * (1 - .75 * v_), v_ * 3.6) for s_, v_ in q]
                    for t in ((0, 1, 2), (0, 2, 3)): t = t if sd == 0 else t[::-1]; Fa.append([f[j] for j in t]); U.append([uv[j] for j in t])
        mb.add(V, Fa, U, A if i in (0, 2) else B, 70)
        # the tub of the floor comes up a hand's width; three walls have a window of dark netting with a sewn rim
        o = .003 if L < 2 else .012; tub = lambda s: .070 + .014 * bow(s); at_ = lambda u: us[round(u * nu)]
        for sa, sb in ((0, .295), (.705, 1)) if i == 0 else ((0, 1),): mb.grid((3, 2, 1)[min(L, 2)] if i == 0 else nu, 1, lambda u, v: panel(i, sa + (sb - sa) * u if i == 0 else at_(u), tub(sa + (sb - sa) * u if i == 0 else at_(u)) * v, o), N, lm="l", uvfn=lambda u, v: (u * 4 * (sb - sa), v * .3), smooth=70, flip=True)
        if i:
            ra, rb = (.27, .20, .27)[i - 1], .115; sq = lambda t: math.copysign(abs(t) ** .55, t); m_ = 24 if L == 0 else 12
            rim = lambda t, k, o_: panel(i, .5 + ra * k * sq(math.cos(t)), .245 + rb * k * sq(math.sin(t)), o_)
            if L < 2: mb.grid(m_, 2, lambda u, v: rim(math.tau * u, 1 - v * .999, .005), "@cloth:black", uvfn=lambda u, v: (.5 + (1 - v) * .5 * math.cos(math.tau * u), .5 + (1 - v) * .5 * math.sin(math.tau * u)), smooth=70, flip=True, lm="l"); mb.tube([tuple(rim(math.tau * k / m_, 1, .006)) for k in range(m_)], .009, F, 5 if L == 0 else 3, closed=True, lm="l")
            else: mb.grid(2, 1, lambda u, v: panel(i, .5 + ra * .95 * (2 * u - 1), .245 + rb * .95 * (2 * v - 1), .012), "@cloth:black", smooth=70, flip=True)
        # rain fly over the upper part; neighbors share their points along the poles
        fb = i in (0, 2); n2 = (5, 3, 2)[min(L, 2)]; lo = lambda s: (.50 if fb else .40) + .10 * bow(s); m0 = lambda s: lo(s) if fb else .50 + .06 * bow(s); nr = n2 if fb else n2 + 1; oo = .035 if L < 2 else .055
        def fly(u, v, d): r = round(v * nr); r -= 0 if fb else 1; q = lo(u) if r < 0 else m0(u) + (1 - m0(u)) * r / n2; return panel(i, u, q, d + .012 * math.sin(u * 9 + i) * bow(u) * (1 - q))
        mb.grid(nu, nr, lambda u, v: fly(u, v, oo), F, uvfn=lambda u, v: (u * 3.6 * (1 - .8 * v), v * 2), smooth=70, flip=True, lm="Z")
        if L == 0: mb.grid(nu, nr, lambda u, v: fly(u, v, .016), F, uvfn=lambda u, v: (u * 3.6 * (1 - .8 * v), v * 2), smooth=70, lm="z")
        if L < 2: mb.tube([tuple(fly(s / 10, 0, oo + .001)) for s in range(11)], .006, "@black", 4, lm="l"); mb.tube([tuple(panel(i, 0, .50 + .5 * k / n2, oo + .002)) for k in range(n2 + 1)], .010, F, 6 if L == 0 else 4, lm="l")          # hem, sleeves over the poles
    if L < 2:                                                # crossing poles
        for c in C[:2]: P = [pole(c, v / 9) + Vector((c[0], c[1], .2)).normalized() * .014 for v in range(10)] + [pole((-c[0], -c[1]), 1 - v / 9) + Vector((-c[0], -c[1], .2)).normalized() * .014 for v in range(1, 10)]; mb.tube([tuple(p) for p in P], .0055, "@metal:dsteel", 6 if L == 0 else 4, lm="l")
    # floor, rolled door, sleeping bag, lantern, sign
    mb.box(-X * .97, X * .97, -Y * .97, Y * .97, .004, .010, "@m_gray", faces="Z"); mb.tube([tuple(panel(0, .324 - .006 * (1 - v / 6), .04 + v * .080, .012)) for v in (range(7) if L < 2 else (0, 3, 6))], .040, A, 8 if L == 0 else 6 if L == 1 else 4, caps=True, lm="l")
    if L == 2:
        mb.box(.09, .75, -.89, .53, .012, .138, N, faces="xXYZ"); mb.box(.19, .65, -.84, -.56, .138, .215, "dp_plaid_red", faces="xXYZ"); mb.box(-.395, -.305, .055, .145, .065, .16, "@glow:led_amber", faces="xXyY")
        with mb.at((-.93, 1.10, 0), (0, 0, 8)): mb.box(-.19, .19, -.005, .004, .28, .44, "@m_white", faces="yYZ"); front(mb, "dc_tent", 0, .287, .0046, w=.37); mb.box(-.006, .006, -.006, .006, 0, .30, "@black", faces="xXyY"); mb.box(-.20, .20, -.012, .012, 0, .02, "@black", faces="xXyYZ")
        return
    softbox(mb, (.42, -.18, .075), (.66, 1.42, .13), .06, "dp_rip_navy", puff=.02, n=(4, 8, 2), wob=.010, seed=2); softbox(mb, (.42, -.70, .165), (.50, .30, .11), .05, "dp_plaid_red", puff=.02, n=(4, 3, 2), wob=.006)
    with mb.at((-.35, .10, .010)): lantern(mb)
    for c in C: mb.cyl((c[0] * X, c[1] * Y, 0), (c[0] * X, c[1] * Y, .035), .022, "@black", 8)
    with mb.at((-.93, 1.10, 0), (0, 0, 8)): mb.box(-.20, .20, -.012, .012, 0, .02, "@black"); mb.box(-.006, .006, -.006, .006, .02, .30, "@black", faces="xXyY"); mb.box(-.19, .19, -.005, .004, .28, .28 + .16, "@m_white", bev=.002); front(mb, "dc_tent", 0, .287, .0046, w=.37)
def lantern(mb):
    mb.rev([(.058, 0), (.062, .01), (.058, .045), (.048, .055)], "@evergreen", 14); mb.rev([(.044, .055), (.048, .10), (.044, .15)], "@glow:led_amber", 14); mb.rev([(.050, .150), (.062, .160), (.046, .185), (.02, .200), (0, .203)], "@evergreen", 14); [mb.cyl((.053 * math.cos(a), .053 * math.sin(a), .05), (.053 * math.cos(a), .053 * math.sin(a), .155), .003, "@metal:steel", 4) for a in (0, 1.571, 3.1416, 4.712)] if mb.lod == 0 else None; mb.tube([(-.05, 0, .165), (-.045, 0, .23), (0, 0, .26), (.045, 0, .23), (.05, 0, .165)], .003, "@metal:steel", 5) if mb.lod == 0 else None

# ------------------------------------------------------------------------------------------------ toys and bikes
def wheel(mb, x, z, R, mat="@black", hub="@metal:alu"):
    L = mb.lod; n = 40 if L == 0 else 20 if L == 1 else 14; P = [(x + (R - .024) * math.cos(math.tau * i / n), 0, z + (R - .024) * math.sin(math.tau * i / n)) for i in range(n)]
    mb.tube(P, .024, "rubber", 8 if L == 0 else 5 if L == 1 else 4, closed=True, up=(0, 1, 0)) ; P2 = [(x + (R - .055) * math.cos(math.tau * i / n), 0, z + (R - .055) * math.sin(math.tau * i / n)) for i in range(n)]; mb.tube(P2, .013, "@metal:alu", 5 if L < 2 else 3, closed=True, up=(0, 1, 0))
    if L == 0:
        for i in range(n): a = P2[i]; q = Vector(a) - Vector((x, 0, z)); q2 = q.lerp(Vector(P2[(i + 4) % n]) - Vector((x, 0, z)), 0); mb.cyl((x, .035 * (1 if i % 2 else -1), z + .0), (a[0], a[1] + .002, a[2]), .0011, "@metal:steel", 3, caps=False) if False else None
        for i in range(24): t = math.tau * i / 24; sg = 1 if i % 2 else -1; t2 = t + .5 * (1 if i % 4 < 2 else -1); a = Vector((x + .024 * math.cos(t2), .034 * sg, z + .024 * math.sin(t2))); b = Vector((x + (R - .060) * math.cos(t), 0, z + (R - .060) * math.sin(t))); mb.tube([tuple(a), tuple(b)], .0013, "@metal:steel", 3, caps=False)
    if L < 2: mb.cyl((x, -.048, z), (x, .048, z), .014, hub, 10); [mb.cyl((x, s * .030, z), (x, s * .036, z), .028, hub, 12) for s in (-1, 1)]
    else: mb.box(x - .022, x + .022, -.045, .045, z - .022, z + .022, hub, faces="xXyYzZ")
def saddle(mb, c):
    """Bike saddle: narrow nose (toward -X), wide back, sides drawn down."""
    L = mb.lod; nu, nv = ((12, 14), (7, 8), (4, 6))[L]; ss = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (t - a) / (b - a))))
    def f(u, v):
        e = max(0.0, 1 - abs(2 * u - 1) ** 7) ** .5; w = (.017 + .058 * ss(.30, .82, u)) * (.25 + .75 * e); top = .030 + .016 * ss(.60, 1, u) - .007 * math.sin(math.pi * u); a = math.tau * v; y = w * math.sin(a); h = math.cos(a)
        return (c.x - .160 + .300 * u, -y, c.z + (top * (.35 + .65 * e) * h ** .55 if h > 0 else -.016 * e * (-h) ** .5) - (.018 + .014 * ss(.4, .9, u)) * (abs(y) / max(w, 1e-6)) ** 3 * e)
    mb.grid(nu, nv, f, "@black", smooth=80, flip=True)
    if L < 2: [mb.tube(bend([(c.x - .12, s * .010, c.z - .004), (c.x - .05, s * .021, c.z - .026), (c.x + .05, s * .021, c.z - .026), (c.x + .10, s * .034, c.z - .004)], .02, 2), .0035, "@metal:steel", 5) for s in (-1, 1)]
def make_bike(name, paint, seed):
    def f(mb):
        """Hardtail bike, front wheel at -X, standing on its kickstand."""
        L = mb.lod; R = .315; wf, wb = -.50, .48; zc = R; bb = Vector((.06, 0, .285)); hd = Vector((-.335, 0, .72)); hb = Vector((-.355, 0, .60)); st = Vector((.215, 0, .70)); s8 = 10 if L == 0 else 6 if L == 1 else 4
        with mb.at((0, 0, 0), (0, 4 * 0, 0)):
            with mb.at((0, 0, 0), (-3.5, 0, 0)):
                wheel(mb, wf, zc, R); wheel(mb, wb, zc, R); T = lambda a, b, r, m=paint: mb.tube([tuple(a), tuple(b)], r, m, s8)
                T(hb, bb, .022); T(hd + Vector((.01, 0, -.03)), st + Vector((0, 0, -.035)), .017); T(bb, st, .0165); mb.cyl(tuple(hb + Vector((-.008, 0, -.02))), tuple(hd + Vector((.004, 0, .015))), .023, paint, s8)
                for s in (-1, 1): T(bb + Vector((.01, s * .035, 0)), Vector((wb, s * .062, zc)), .0095); T(st + Vector((0, s * .012, -.05)), Vector((wb, s * .062, zc)), .0085); T(Vector((-.385, s * .058, .535)), Vector((wf, s * .058, zc)), .0145, "@black"); T(Vector((-.378, s * .058, .56)), Vector((-.41, s * .058, .47)), .018, "@metal:alu") if L < 2 else None
                mb.box(-.405, -.352, -.075, .075, .545, .585, "@black", bev=.008)
                T(st, st + Vector((.03, 0, .11)), .0135, "@black"); saddle(mb, st + Vector((.035, 0, .134))); mb.cyl(tuple(st + Vector((0, 0, -.014))), tuple(st + Vector((.004, 0, .010))), .0205, "@metal:alu", s8) if L < 2 else None; mb.cyl((bb.x, -.036, bb.z), (bb.x, .036, bb.z), .0245, paint, s8) if L < 2 else None
                hz = .80; T(hd + Vector((0, 0, .01)), Vector((-.325, 0, hz - .01)), .015, "@black"); T(Vector((-.325, 0, hz)), Vector((-.385, 0, hz)), .015, "@black"); mb.tube(bend([(-.355, -.29, hz + .015), (-.385, -.10, hz), (-.385, .10, hz), (-.355, .29, hz + .015)], .06, 3), .011, "@black", s8)
                if L == 2:                                   # from afar: chainring, crank and pedals
                    disc(mb, "tr_chainring", (bb.x, .05, bb.z), .082, segs=20); mb.box(bb.x - .02, bb.x + .02, -.06, .048, bb.z - .02, bb.z + .02, "@metal:dsteel", faces="xXyzZ")
                    for s, a in ((1, -38), (-1, 142)): d = Vector((math.cos(a * D2R), 0, math.sin(a * D2R))) * .165; q = bb + Vector((0, s * .068, 0)); mb.tube([tuple(q), tuple(q + d)], .011, "@metal:alu", 6); p = q + d; mb.box(p.x - .045, p.x + .045, *sorted((s * .078, s * .165)), p.z - .010, p.z + .010, "@black", faces="xXyYzZ")
                if L < 2:
                    for s in (-1, 1): mb.cyl((-.367, s * .195, hz + .010), (-.355, s * .294, hz + .015), .0155, "rubber", 14, bev=.004); L == 0 and [mb.cyl((-.367 + .012 * t, s * (.195 + .097 * t), hz + .010 + .005 * t), (-.367 + .012 * (t + .05), s * (.195 + .097 * (t + .05)), hz + .010 + .005 * (t + .05)), q, "rubber", 14) for t, q in ((0, .0205), (.22, .0168), (.40, .0168), (.58, .0168), (.76, .0168))]; mb.tube(bend([(-.385, s * .16, hz + .004), (-.43, s * .17, hz - .02), (-.44, s * .245, hz - .03)], .012, 2), .004, "@metal:steel", 5)
                    wire(mb, (-.40, .16, hz), (-.36, .02, .56), .10, .0025, "@black", 8, 4); wire(mb, (-.40, -.16, hz), (-.335, -.026, .60), .06, .0025, "@black", 8, 4)
                    mb.cyl((bb.x, .046, bb.z), (bb.x, .052, bb.z), .078, "@metal:dsteel", 20); disc(mb, "tr_chainring", (bb.x, .0526, bb.z), .082, segs=24); mb.cyl((wb, .040, zc), (wb, .052, zc), .045, "@metal:dsteel", 14)
                    for s, a in ((1, -38), (-1, 142)): d = Vector((math.cos(a * D2R), 0, math.sin(a * D2R))) * .165; q = bb + Vector((0, s * .068, 0)); mb.tube([tuple(q), tuple(q + d)], .011, "@metal:alu", 6); p = q + d; mb.box(p.x - .045, p.x + .045, min(s * .078, s * .165), max(s * .078, s * .165), p.z - .010, p.z + .010, "@black", bev=.004)
                    for z0, z1 in ((.080, .045), (-.080, -.045)): mb.tube([(bb.x, .049, bb.z + z0), (wb, .046, zc + z1)], .0035, "@metal:dsteel", 4)
                    mb.box(wb - .012, wb + .015, .045, .060, zc - .12, zc - .03, "@black", bev=.004)
                    a = hb; b = bb; d = (b - a).normalized(); ang = math.degrees(math.atan2(d.z, d.x)); c = a.lerp(b, .42)
                    for s in (1, -1):
                        with mb.at((c.x, s * .0228, c.z), (0, -ang if s > 0 else -ang, 0)): w = .24; h = fit("dc_bike", w)[1]; front(mb, "dc_bike", 0, -h / 2, 0, w, h) if s > 0 else back(mb, "dc_bike", 0, -h / 2, 0, w, h)
            mb.tube([(.10, -.05, .27), (.20, -.20, .008)], .008, "@metal:alu", 6) if L < 2 else None
    return lambda: ship(name, f, dist=(8, 20, 1e9), seed=seed, grime=.1)
def back(mb, name, x, z, y, w, h):
    m, r, s = pic(name); mb.quad((x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h), m, rect=r)
def ball(mb, p, r, k, rot):
    """Play ball: two colors in a swirl of gores."""
    L = mb.lod; a, b = k; n, m = (18, 9) if L == 0 else (12, 5) if L == 1 else (6, 4)
    with mb.at(p, rot):
        P = lambda i, j: (r * math.sin(math.pi * j / m) * math.cos(math.tau * i / n), r * math.sin(math.pi * j / m) * math.sin(math.tau * i / n), r * math.cos(math.pi * j / m)); V = [P(i, j) for j in range(1, m) for i in range(n)] + [(0, 0, r), (0, 0, -r)]; F, M, U = [], [], []; ix = lambda i, j: (j - 1) * n + i % n
        for i in range(n):
            c = a if (i * 6 // n) % 2 else b; F.append((ix(i, 1), ix(i + 1, 1), len(V) - 2)); M.append(c); F.append((ix(i + 1, m - 1), ix(i, m - 1), len(V) - 1)); M.append(c)
            for j in range(1, m - 1): F.append((ix(i, j + 1), ix(i + 1, j + 1), ix(i + 1, j), ix(i, j))); M.append(c)
        mb.add(V, F, [[(0, 0)] * len(f) for f in F], M, 80)
def ball_bin(mb):
    """Wire cage full of play balls."""
    L = mb.lod; X, H = .60, 1.05; r = random.Random(8); C = "@white"
    for sx in (-1, 1):
        for sy in (-1, 1): mb.box(sx * X, sx * (X - .03), sy * X, sy * (X - .03), .06, H, C, bev=.004, faces="xXyYZ"); caster(mb, sx * (X - .05), sy * (X - .05), .035)
    for z in (.10, .55, H - .025): [mb.box(-X, X, s * X, s * (X - .022), z, z + .025, C) for s in (-1, 1)]; [mb.box(s * X, s * (X - .022), -X, X, z, z + .025, C) for s in (-1, 1)]
    mb.box(-X + .02, X - .02, -X + .02, X - .02, .10, .115, C, faces="zZ")
    if L < 2:
        for i in range(1, 9 if L == 0 else 5): t = -X + i * 2 * X / (9 if L == 0 else 5); [mb.tube([(t, s * (X - .011), .11), (t, s * (X - .011), H - .01)], .0035, C, 4, caps=False) for s in (-1, 1)]; [mb.tube([(s * (X - .011), t, .11), (s * (X - .011), t, H - .01)], .0035, C, 4, caps=False) for s in (-1, 1)]
        for z in (.25, .40, .70, .85): [mb.tube([(-X, s * (X - .011), z), (X, s * (X - .011), z)], .003, C, 4, caps=False) for s in (-1, 1)]; [mb.tube([(s * (X - .011), -X, z), (s * (X - .011), X, z)], .003, C, 4, caps=False) for s in (-1, 1)]
    K = [("@red", "@white"), ("@blue", "@yellow"), ("@green", "@white"), ("@orange", "@navy"), ("@purple", "@yellow"), ("@cyan", "@white"), ("@pink", "@white"), ("@teal", "@orange")]
    if "b" not in BALLS: BALLS["b"] = pour(50, X - .026, .117, 2)
    P = BALLS["b"]
    for i, (x, y, z, R) in enumerate(P):
        rim = max(abs(x), abs(y)) > X - .026 - R * 1.7; top = not any(math.hypot(a - x, b - y) < R * .9 and c > z for a, b, c, _ in P)
        if rim or top: ball(mb, (x, y, z), R, K[(i * 5) % 8], (r.uniform(0, 180), r.uniform(0, 180), 0))
    mb.box(-.26, .26, X - .002, X + .006, .60, .60 + .30, C, bev=.002); front(mb, "dc_balls", 0, .605, X + .0066, w=.50)
BALLS = {}
def pour(n, X, z0, seed):
    """Drops n balls into a square bin and lets them roll until they rest: [(x, y, z, radius)]."""
    g = np.random.default_rng(seed); R = g.choice([.125, .137, .148], n); P = np.stack([g.uniform(-X + .16, X - .16, n), g.uniform(-X + .16, X - .16, n), z0 + .2 + np.arange(n) * .055], 1); V = np.zeros((n, 3)); dt = 1 / 120
    for step in range(4200):
        V[:, 2] -= 9.81 * dt; V *= .995; Q = P + V * dt
        for _ in range(6):
            d = Q[:, None] - Q[None]; L = np.linalg.norm(d, axis=2) + np.eye(n); pen = np.maximum(0, R[:, None] + R[None] - L); np.fill_diagonal(pen, 0); Q += (d / L[..., None] * (pen * .42)[..., None]).sum(1); w = X - R; Q[:, 0] = np.clip(Q[:, 0], -w, w); Q[:, 1] = np.clip(Q[:, 1], -w, w); Q[:, 2] = np.maximum(Q[:, 2], z0 + R)
        V = (Q - P) / dt * .985; P = Q
    print("     balls: highest top %.2f" % (P[:, 2] + R).max()); return [(float(a), float(b), float(c), float(q)) for (a, b, c), q in zip(P, R)]
def playhouse(mb):
    """Moulded plastic play cottage."""
    L = mb.lod; X, Y = .70, .60; W = "dp_pl_cream"; B = "dp_pl_blue"; RO = "dp_pl_red"; G = "dp_pl_green"; e = .055; zt = .96; b = .012
    def wall(p, ax, a0, a1, z0, z1, m=W): p0, p1 = sorted((p, p - math.copysign(e, p))); mb.box(*((p0, p1, a0, a1) if ax == 0 else (a0, a1, p0, p1)), z0, z1, m, bev=b)
    # front with a doorway on the left and a window on the right
    wall(Y, 1, X - .16, X, 0, zt); wall(Y, 1, .06, .16, 0, zt); wall(Y, 1, .16, X - .16, .80, zt); wall(Y, 1, -X, .06, 0, .42); wall(Y, 1, -X, -.52, .42, zt); wall(Y, 1, -.10, .06, .42, zt); wall(Y, 1, -.52, -.10, .80, zt)
    wall(-Y, 1, -X, X, 0, .42); wall(-Y, 1, -X, -.30, .42, zt); wall(-Y, 1, .30, X, .42, zt); wall(-Y, 1, -.30, .30, .80, zt)
    for s in (-1, 1): wall(s * X, 0, -Y + e, Y - e, 0, .42); wall(s * X, 0, -Y + e, -.24, .42, zt); wall(s * X, 0, .24, Y - e, .42, zt); wall(s * X, 0, -.24, .24, .80, zt)
    for s in (-1, 1): mb.poly([(s * (X - .004), Y, zt - .01), (s * (X - .004), 0, 1.44), (s * (X - .004), -Y, zt - .01)], (s, 0, 0), W); mb.poly([(s * (X - e), Y, zt - .01), (s * (X - e), 0, 1.44), (s * (X - e), -Y, zt - .01)], (-s, 0, 0), W)
    if L < 2:
        for i in range(5): z = .14 + i * .075; [mb.box(-X + .02, .05, Y - .003, Y + .006, z, z + .062, W, bev=.004)] if i < 4 else None
    # roof: two slabs with moulded shingles
    a = math.degrees(math.atan2(.50, Y + .06))
    for s in (1, -1):
        with mb.at((0, 0, 1.475), (0, 0, 0 if s > 0 else 180)):
            with mb.at((0, 0, 0), (-a, 0, 0)):
                l = math.hypot(.50, Y + .06) + .04; mb.box(-X - .05, X + .05, 0, l, -.045, 0, RO, bev=.014)
                if L == 2: [mb.box(-X - .03, X + .03, .05 + j * l / 4.3, .05 + (j + 1) * l / 4.3 - .012, 0, .010, RO, faces="xXYZ") for j in range(4)]
                if L < 2:
                    for j in range(4):
                        for i in range(6): w = (2 * X + .06) / 6; o = (w / 2 if j % 2 else 0); x0 = -X - .03 + i * w + o; x1 = min(x0 + w - .012, X + .03); x0 = max(x0, -X - .03); y0 = .05 + j * l / 4.3; mb.box(x0, x1, y0, y0 + l / 4.3 - .012, 0, .010, RO, bev=.005, faces="xXyYZ" if L == 0 else "xXYZ") if x1 - x0 > .05 else None
    mb.box(-X - .06, X + .06, -.05, .05, 1.455, 1.50, RO, bev=.016)
    # door standing open, shutters, flower box, letter box
    with mb.at((X - .165, Y - .01, 0), (0, 0, 62)): mb.box(-.325, 0, -.03, .01, .03, .78, B, bev=.012); L < 2 and [mb.box(-.29, -.035, .008, .018, z0, z1, B, bev=.006) for z0, z1 in ((.09, .36), (.42, .72))]; L < 2 and mb.cyl((-.28, .01, .39), (-.28, .045, .39), .020, "dp_pl_yellow", 10, bev=.005)
    if L == 2:                                               # far away: shutters, flower box and sign as plain shapes
        for x, k in ((-.635, .055), (0, .048)): mb.quad((x + k, Y + .014, .43), (x - k, Y + .014, .43), (x - k, Y + .014, .79), (x + k, Y + .014, .79), G)
        mb.box(-.55, -.07, Y, Y + .11, .33, .425, "dp_pl_yellow"); [mb.quad((x + .034, Y + .062, .47), (x - .034, Y + .062, .47), (x - .034, Y + .062, .54), (x + .034, Y + .062, .54), c) for x, c in ((-.49, "dp_pl_red"), (-.40, "@pink"), (-.31, "dp_pl_orange"), (-.22, "dp_pl_red"), (-.13, "@pink"))]
        front(mb, "dc_playhouse", .33, .845, Y + .0012, w=.30)
    if L < 2:
        for x in (-.635, -.0): mb.box(x - .055 if x < -.1 else x - .048, x + .055 if x < -.1 else x + .048, Y - .002, Y + .016, .43, .79, G, bev=.006)
        mb.box(-.55, -.07, Y, Y + .11, .33, .425, "dp_pl_yellow", bev=.012); r = random.Random(1)
        for i in range(5): x = -.49 + i * .09; mb.tube([(x, Y + .055, .40), (x + .01, Y + .06, .50)], .006, G, 5); mb.cyl((x + .01, Y + .056, .505), (x + .01, Y + .068, .505), .034, ("dp_pl_red", "@pink", "dp_pl_orange")[i % 3], 10, bev=.005); mb.cyl((x + .01, Y + .066, .505), (x + .01, Y + .074, .505), .013, "dp_pl_yellow", 8)
        mb.box(-.52, -.10, Y - .035, Y - .018, .60, .622, W); mb.box(-.32, -.30, Y - .035, Y - .018, .42, .80, W)
        front(mb, "dc_playhouse", .33, .845, Y + .0012, w=.30)
        mb.box(-X + .055, X - .055, -Y + .055, Y - .055, .0, .012, "dp_pl_gray", faces="Z"); mb.rev([(.0, 0), (.14, .0), (.14, .02), (.05, .03), (.04, .26), (.16, .28), (.16, .30), (0, .30)], "dp_pl_yellow", 12) if False else None
        ball(mb, (-.30, -.25, .115), .10, ("@orange", "@white"), (20, 40, 0))

T = dict(gun_wall=lambda: ship("gun_wall", gun_wall, dist=(8, 20, 1e9), ao_len=.2), gun_counter=lambda: ship("gun_counter", gun_counter, dist=(7, 18, 1e9), ao_len=.2, sockets={"laptop": ((-1.0, 0, 1.05), (0, 0, 0))}), tent_camp=lambda: ship("tent_camp", tent_camp, dist=(8, 20, 1e9), sockets={"light": ((-.35, .10, .30), (0, 0, 0))}),
    bike=make_bike("bike", "@red", 1), bike_b=make_bike("bike_b", "@teal", 2), ball_bin=lambda: ship("ball_bin", ball_bin, dist=(8, 20, 1e9), grime=.1), playhouse=lambda: ship("playhouse", playhouse, dist=(9, 22, 1e9), grime=.15))
if __name__ == "__main__": run(T)

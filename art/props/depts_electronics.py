"""Electronics: tv_wall, tv_fallen, demo_table, glass_counter, service_desk.
blender -b --factory-startup -P art/props/depts_electronics.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_kit import *

def tv(mb, x, z, w, mat, y=0.0, roll=0.0, rect=(0, 0, 1, 1), mount=True):
    """Flat television, back toward -Y at y, z = lower edge."""
    h = w * 9 / 16; b = .007; chin = .016; W, H = w + 2 * b, h + b + chin; d = .032
    with mb.at((x, y, z + H / 2), (0, roll, 0)), mb.at((0, 0, -H / 2)):
        if mb.lod == 2: mb.box(-W / 2, W / 2, 0, d, 0, H, "plastic_black", faces="xXzZ"); mb.quad((W / 2, d, 0), (-W / 2, d, 0), (-W / 2, d, H), (W / 2, d, H), mat, rect=rect); return H
        mb.box(-W / 2, W / 2, d - .012, d, 0, H, "plastic_black", bev=.002, faces="xXzZy"); x1, x0, z0, z1 = w / 2, -w / 2, chin, chin + h
        for q in ((-W / 2 + .002, W / 2 - .002, .002, z0), (-W / 2 + .002, W / 2 - .002, z1, H - .002), (x1, W / 2 - .002, z0, z1), (-W / 2 + .002, x0, z0, z1)): mb.quad((q[1], d, q[2]), (q[0], d, q[2]), (q[0], d, q[3]), (q[1], d, q[3]), "plastic_black")
        if mb.lod == 0:
            for a, e in (((x1, z0), (x0, z0)), ((x0, z0), (x0, z1)), ((x0, z1), (x1, z1)), ((x1, z1), (x1, z0))): mb.quad((a[0], d, a[1]), (e[0], d, e[1]), (e[0], d - .002, e[1]), (a[0], d - .002, a[1]), "plastic_black", two=True)
            mb.box(-.035, .035, d, d + .003, .001, .010, "@charcoal", faces="xXYzZ"); mb.box(-.0025, .0025, d + .003, d + .0036, .004, .007, "@glow:led_red", faces="Y")
        mb.quad((x1, d - .002, z0), (x0, d - .002, z0), (x0, d - .002, z1), (x1, d - .002, z1), mat, rect=rect)
        mb.box(-W * .36, W * .36, -.012, d - .012, H * .06, H * .52, "plastic_black", bev=.006, faces="xXzZy")
        if mount: [mb.box(sx * W * .14 - .015, sx * W * .14 + .015, -.05, -.012, H * .2, H * .8, "metal_dark", faces="xXyzZ") for sx in (-1, 1)]
    return H

def soundbar(mb, x, y, z, w, r=.030):
    m, rc, _ = pic("tr_speaker"); mb.box(x - w / 2, x + w / 2, y - .045, y + .045, z + .006, z + .066, "plastic_black", bev=.012, faces="xXyzZY", rects={"Y": rc}, mats={"Y": m})
    if mb.lod == 0: [mb.box(x + s * w * .4 - .02, x + s * w * .4 + .02, y - .03, y + .03, z, z + .008, "rubber", faces="xXyY") for s in (-1, 1)]; mb.box(x - .012, x + .012, y + .045, y + .0465, z + .034, z + .038, "@glow:led_white", faces="Y")
def consolebox(mb, x, y, z, yaw=0, col="@charcoal"):
    with mb.at((x, y, z), (0, 0, yaw)): mb.box(-.055, .055, -.05, .05, .003, .028, col, bev=.008); mb.lod == 0 and mb.box(-.03, .03, .05, .0508, .012, .015, "@glow:led_blue", faces="Y")
def laptop(mb, x, y, z, yaw=0, ui="ui_laptop_a", open_=108, w=.31, d=.21):
    with mb.at((x, y, z), (0, 0, yaw)):
        k = pic("tr_kb"); mb.box(-w / 2, w / 2, -d / 2, d / 2, .003, .015, "@metal:alu", bev=.003, rects={"Z": (k[1][2], k[1][3], k[1][0], k[1][1])}, mats={"Z": k[0]}) if False else mb.box(-w / 2, w / 2, -d / 2, d / 2, .003, .014, "@metal:alu", bev=.003)
        m, r, s = pic("tr_kb"); mb.quad((w * .5 - .003, d * .5 - .003, .0144), (-w * .5 + .003, d * .5 - .003, .0144), (-w * .5 + .003, -d * .5 + .003, .0144), (w * .5 - .003, -d * .5 + .003, .0144), m, rect=r)
        with mb.at((0, -d / 2 + .004, .013), (open_ - 90, 0, 0)):
            mb.box(-w / 2, w / 2, -.007, 0, 0, d, "@metal:alu", bev=.003, faces="xXyzZY"); mb.quad((w * .485, .0004, .010), (-w * .485, .0004, .010), (-w * .485, .0004, d - .004), (w * .485, .0004, d - .004), "@black"); front(mb, ui, 0, .017, .0009, w * .94, d - .027)
            if mb.lod == 0: mb.cyl((-w * .4, -.002, .001), (w * .4, -.002, .001), .0055, "@charcoal", 6)
def tablet(mb, x, y, z, yaw=0, ui="ui_tablet_a", lean=28, w=.155, h=.215):
    with mb.at((x, y, z), (0, 0, yaw)):
        mb.box(-.04, .04, -.075, .02, 0, .006, "@metal:alu", bev=.002); mb.box(-.012, .012, -.052, -.044, .004, .11, "@metal:alu", faces="xXyYZ")
        with mb.at((0, .012, .03), (lean, 0, 0)): mb.box(-w / 2, w / 2, -.008, 0, 0, h, "@charcoal", bev=.003); mb.quad((w * .485, .0004, .003), (-w * .485, .0004, .003), (-w * .485, .0004, h - .003), (w * .485, .0004, h - .003), "@black"); front(mb, ui, 0, .010, .0009, w * .92, h - .020)
def phone(mb, x, y, z, yaw=0, ui="ui_phone_a", lean=32, puck=True, col="@charcoal", w=.072, h=.150):
    with mb.at((x, y, z), (0, 0, yaw)):
        if puck: mb.cyl((0, 0, 0), (0, 0, .030), .028, "@white", 12, r1=.022); coil(mb, (0, -.028, .012), (.01, -.13, .004))
        with mb.at((0, .004 if puck else 0, .034 if puck else .0), (lean, 0, 0)):
            z0 = -.055 if puck else 0; mb.box(-w / 2, w / 2, -.008, 0, z0, z0 + h, col, bev=.0028); front(mb, ui, 0, z0 + .004, .0006, w * .93, h - .008)
def watch(mb, x, y, z, yaw=0, ui="ui_watch_a", band="@m_black"):
    with mb.at((x, y, z), (0, 0, yaw)):
        mb.tube([(0, .036 * math.cos(a * D2R), .042 + .036 * math.sin(a * D2R)) for a in range(-250, 71, 32)], .0085, band, 6, squash=(.22, 1.0), up=(1, 0, 0)) if False else mb.rev([(.030, -.010), (.032, -.010), (.032, .010), (.030, .010)], band, 12) if False else None
        with mb.at((0, 0, .036), (0, 90, 0)): mb.rev([(.031, -.010), (.033, -.010), (.033, .010), (.031, .010)], band, 14, lo=8)
        with mb.at((0, .030, .049), (32, 0, 0)): mb.box(-.017, .017, -.003, .007, -.019, .019, "@metal:dsteel", bev=.003); front(mb, ui, 0, -.0155, .0074, .031, .031)
        mb.box(-.02, .02, -.02, .02, 0, .02, "@m_white", bev=.004)
def camera(mb, x, y, z, yaw=0, lens=.055):
    m, r, s = pic("tr_camera")
    with mb.at((x, y, z), (0, 0, yaw)):
        mb.box(-.065, .065, -.022, .020, 0, .078, "plastic_black", bev=.006, rects={"Y": sub(r, 0, 0, 1, .84)}, mats={"Y": m}); mb.box(.030, .065, .018, .038, .004, .074, "rubber", bev=.008, faces="xXYzZ"); mb.box(-.022, .022, -.018, .022, .078, .100, "plastic_black", bev=.007, faces="xXyYZ")
        mb.cyl((.045, .004, .078), (.045, .004, .086), .011, "@metal:dsteel", 10, caps=(False, True)); mb.cyl((-.045, -.002, .078), (-.045, -.002, .090), .010, "@charcoal", 10, caps=(False, True)); L = lens; mb.rev([(.031, 0), (.032, .008), (.034, .012), (.034, L * .5), (.032, L * .55), (.036, L * .62), (.036, L), (.030, L)], "plastic_black", 18) if False else None
        with mb.at((-.008, .020, .038), (-90, 0, 0)): mb.rev([(.030, 0), (.030, .010), (.033, .014), (.033, L * .55), (.031, L * .60), (.035, L * .68), (.035, L), (.030, L), (.029, L - .006)], "plastic_black", 16, lo=8); m2, r2, _ = pic("tr_lens"); u = lambda p: (r2[0] + (r2[2] - r2[0]) * (.5 - p[0] / .060), r2[1] + (r2[3] - r2[1]) * (.5 - p[1] / .060)); mb.poly([(.029 * math.cos(a * math.tau / 14), .029 * math.sin(a * math.tau / 14), L - .006) for a in range(14)], (0, 0, 1), m2, uv=u)
def headphones(mb, x, y, z, yaw=0, col="@charcoal"):
    with mb.at((x, y, z), (0, 0, yaw)):
        if mb.lod == 2:                                      # from afar: stand, band, cups
            mb.box(-.045, .045, -.045, .045, 0, .008, "@white", faces="xXyYZ"); mb.box(-.007, .007, -.004, .004, .008, .20, "@metal:alu", faces="xXyY"); mb.tube([(.072 * math.cos(a * D2R), 0, .135 + .085 * math.sin(a * D2R)) for a in range(0, 181, 60)], .010, col, 9, up=(0, 1, 0)); [mb.cyl((s * .050, 0, .112), (s * .088, 0, .112), .036, col, 18) for s in (-1, 1)]; return
        mb.cyl((0, 0, 0), (0, 0, .008), .05, "@white", 14); mb.cyl((0, 0, .008), (0, 0, .21), .007, "@metal:alu", 8); mb.tube([(.072 * math.cos(a * D2R), 0, .135 + .085 * math.sin(a * D2R)) for a in range(0, 181, 15)], .009, col, 7, squash=(.45, 1.2), up=(0, 1, 0))
        for s in (-1, 1): mb.cyl((s * .060, 0, .112), (s * .088, 0, .112), .036, col, 14, bev=.006); mb.cyl((s * .048, 0, .112), (s * .062, 0, .112), .034, "@m_black", 12, bev=.005)

def tv_wall(mb):
    L = mb.lod; X = 3.0; y0 = -.25
    # back wall: frame, slats, plinth
    mb.box(-X + .01, X - .01, y0 + .004, y0 + .03, .50, 2.40, "metal_dark", faces="Yy")
    if L == 0:
        p = .0889; n = int((2.36 - .56) / p); pts = []
        for i in range(n): z = .56 + i * p; pts += [(y0 + .046, z), (y0 + .046, z + p - .014), (y0 + .034, z + p - .012), (y0 + .034, z + p)]
        mb.profile(pts, -X + .05, X - .05, "wood_dark", nx=1, smooth=20)
    else: mb.box(-X + .05, X - .05, y0 + .03, y0 + .045, .55, 2.37, "wood_dark", faces="Y", turn=True)
    for s in (-1, 1): mb.box(s * X, s * (X - .05), y0, .10, 0, 2.80, "metal_dark", bev=.004)
    mb.box(-X + .05, X - .05, y0, .22, .08, .50, "wood_dark", bev=.003, faces="Yy"); mb.box(-X + .05, X - .05, y0, .16, 0, .08, "@kick", faces="Y"); mb.box(-X + .05, X - .05, y0 + .003, .245, .50, .535, "dp_quartz", bev=.006, faces="xXyYzZ")
    if L < 2:
        for i in range(8):                                   # doors of the plinth: gaps and pulls
            x = -X + .05 + (2 * X - .1) * i / 8; mb.box(x - .002, x + .002, .2195, .2208, .085, .495, "@black", faces="Y"); mb.box(x + .28, x + .46, .220, .234, .440, .452, "@metal:dsteel", bev=.003, faces="xXYzZ")
    # header with the lit department sign and a light strip washing the sets
    mb.box(-X + .05, X - .05, y0, .16, 2.40, 2.80, "metal_dark", bev=.006); w = 3.04; front(mb, "band_electronics", 0, 2.41, .1625, w=w, lit=True); mb.box(-X + .08, X - .08, .05, .11, 2.392, 2.399, "dp_strip", faces="zY")
    for s in (-1, 1): L == 0 and mb.box(s * w / 2, s * (w / 2 + .02), .16, .172, 2.405, 2.795, "@metal:dsteel", faces="xXYzZ"); front(mb, "flag_doorbuster", s * 2.42, 2.47, .1615, w=.26)
    # sets: 98 inch in the middle, two 65 inch left and right, one of them has met a shopping cart
    y = y0 + .10; W65 = 1.36; zlo, zhi = .70, 1.52
    tv(mb, 0, .93, 2.22, "screen_tv_a", y); tv(mb, 1.95, zhi, W65, "screen_tv_b", y); tv(mb, 1.95, zlo, W65, "screen_tv_c", y); tv(mb, -1.95, zhi, W65, "screen_tv_d", y); tv(mb, -1.95, zlo - .015, W65, "dp_screen_dead", y + .012, roll=-3.4)
    # goods on the plinth
    z = .535
    soundbar(mb, 0, .10, z, 1.10); soundbar(mb, 1.62, .11, z, .80); soundbar(mb, -2.25, .12, z, .62)
    if L == 2: [front(mb, n, x, z + .004, .20, w=.12, h=.16) for x, n in ((.70, "card_tv"), (-.70, "card_deal"), (2.18, "card_tv"), (1.10, "card_deal"), (-1.55, "card_tv"))]
    if L < 2:
        consolebox(mb, .86, .11, z, 8); consolebox(mb, 2.36, .10, z, -6, "@white"); consolebox(mb, -.86, .10, z, -12)
        for x, n in ((.70, "card_tv"), (-.70, "card_deal"), (2.18, "card_tv"), (1.10, "card_deal"), (-1.55, "card_tv"), (-2.70, "card_demo"), (2.62, "tag_clearance")): card(mb, n, x, .19, z, w=.05 if n == "tag_clearance" else .15)
        with mb.at((-1.42, .06, z), (78, 0, 24)): mb.box(-.022, .022, -.009, .009, -.09, .09, "@charcoal", bev=.004)      # remote left behind
    if L == 0:
        for x, za, dx in ((1.95, .70, .16), (-1.95, .69, -.35), (0, .93, .5), (.35, .93, .42)): wire(mb, (x, y + .01, za + .02), (x + dx, y0 + .06, z + .001), .02 if za < .8 else .12, .0035)
        wire(mb, (-2.35, y + .02, .72), (-2.62, .24, .30), .05, .0035); mb.tube([(-2.62, .24, .30), (-2.63, .252, .22), (-2.60, .25, .15)], .0035, "@black", 5); mb.box(-2.622, -2.598, .243, .263, .105, .15, "@charcoal", bev=.004)

def tv_fallen(mb):
    """A 55 inch set, pulled off the wall, face up on its broken foot."""
    w = 1.13; h = w * 9 / 16; b = .008; W, H = w + 2 * b, h + .026; L = mb.lod
    with mb.at((0, 0, .062), (0, 3.2, 0)), mb.at((0, 0, 0), (86.5, 0, 0)), mb.at((0, 0, -H / 2)):
        mb.box(-W / 2, W / 2, -.010, .002, 0, H, "plastic_black", bev=.002, faces="xXzZy"); z0 = .018; z1 = z0 + h
        for q in ((-W / 2, W / 2, 0, z0), (-W / 2, W / 2, z1, H), (w / 2, W / 2, z0, z1), (-W / 2, -w / 2, z0, z1)): mb.quad((q[1], .002, q[2]), (q[0], .002, q[2]), (q[0], .002, q[3]), (q[1], .002, q[3]), "plastic_black")
        n = (10, 6) if L == 0 else (3, 2) if L == 1 else (1, 1)
        def scr(u, v): d = math.hypot((u - .63) * 1.7, v - .6); return (w / 2 - u * w, .0005 - .012 * math.exp(-(d / .13) ** 2), z0 + v * h)
        mb.grid(*n, scr, "dp_screen_dead", smooth=40); mb.box(-W * .36, W * .36, -.042, -.010, H * .08, H * .55, "plastic_black", bev=.006, faces="xXzZy")
        if L == 0: mb.box(-.03, .03, .002, .005, .002, .012, "@charcoal", faces="xXYzZ")
    if L < 2:
        r = random.Random(4)
        for i in range(16 if L == 0 else 6):                 # glass splinters
            a = r.uniform(0, 6.28); d = r.uniform(.30, .60); x, y = .10 + d * math.cos(a), d * .62 * math.sin(a); s = r.uniform(.008, .030); P = [(x + s * math.cos(a + k * 2.1 + r.uniform(-.4, .4)), y + s * math.sin(a + k * 2.1 + r.uniform(-.4, .4)), .002 + r.uniform(0, .004)) for k in range(3)]; mb.poly(P, (0, 0, 1), "@cyan" if i % 7 == 0 else "@black")
        wire(mb, (.30, -.30, .05), (.55, -.33, .004), .0, .0035); mb.tube(bend([(.55, -.33, .004), (.58, -.12, .004), (.44, .05, .004), (.56, .26, .004)], .09, 5), .0035, "@black", 5); mb.box(.545, .575, .26, .30, 0, .018, "@charcoal", bev=.004); mb.box(-.52, -.44, .24, .31, 0, .05, "metal_dark", bev=.003); mb.box(-.50, -.46, .16, .24, 0, .006, "metal_dark")

def demo_table(mb):
    L = mb.lod; X, Y, Z = .90, .45, .72
    mb.box(-X, X, -Y, Y, Z - .045, Z, "dp_wood_light", bev=.004); mb.box(-X + .07, X - .07, -Y + .07, Y - .07, Z - .11, Z - .045, "metal_dark", faces="xXyYz")
    for sx in (-1, 1):
        for sy in (-1, 1): mb.box(sx * (X - .11), sx * (X - .05), sy * (Y - .11), sy * (Y - .05), .012, Z - .045, "metal_dark", bev=.003, faces="xXyYz"); L < 2 and foot(mb, sx * (X - .08), sy * (Y - .08), .014, .022)
        mb.box(sx * (X - .095), sx * (X - .065), -Y + .11, Y - .11, .10, .13, "metal_dark", bev=.002)
    mb.box(-X + .095, X - .095, -.016, .016, .10, .13, "metal_dark", bev=.002)
    if L < 2:                                                # cable tray and mains lead
        mb.box(-.42, .42, -.10, .10, Z - .20, Z - .11, "@charcoal", bev=.006, faces="xXyYz"); wire(mb, (.42, 0, Z - .15), (.80, -.36, .11), .05, .004); m, r, s = pic("tr_outlet"); mb.box(-.16, .16, .10, .135, Z - .175, Z - .115, "@white", bev=.004, faces="xXYzZ", rects={"Y": r}, mats={"Y": m})
    laptop(mb, .62, .14, Z, 9, "ui_laptop_a"); laptop(mb, .16, .12, Z, -4, "ui_laptop_b"); laptop(mb, -.60, -.17, Z, 172, "ui_laptop_b", 116)
    tablet(mb, -.24, .15, Z, -8, "ui_tablet_a"); tablet(mb, .66, -.24, Z, 178, "ui_tablet_b"); phones = ((-.48, .27, -10, "ui_phone_a", "@charcoal"), (-.62, .25, -14, "ui_phone_b", "@metal:alu"), (-.76, .22, -18, "ui_phone_c", "@navy"), (.30, -.28, 176, "ui_phone_d", "@charcoal"), (.12, -.29, 184, "ui_phone_a", "@metal:gold")); cards = ((.62, .36, 6, "card_deal"), (.16, .35, -3, "card_demo"), (-.60, .38, -8, "card_tv"), (-.60, -.38, 176, "card_deal"))
    if L == 2:
        for x, y, a, u, c in phones:
            with mb.at((x, y + .004, Z + .034), (0, 0, a)), mb.at((0, 0, 0), (32, 0, 0)): front(mb, u, 0, -.051, .0006, .067, .142)
        for x, y, a, n in cards: card(mb, n, x, y, Z, w=.10, yaw=a)
        headphones(mb, .40, -.10, Z, 12, "@m_red"); q = pic("dc_touch")[2]
        with mb.at((-.27, -.20, Z), (0, 0, 184)): mb.box(-q[0] / 2, q[0] / 2, -.004, .0, 0, .006 + q[1], "@white", faces="xXyZ"); front(mb, "dc_touch", 0, .006, .0006)
        return
    for x, y, a, u, c in phones: phone(mb, x, y, Z, a, u, col=c)
    headphones(mb, .40, -.10, Z, 12, "@m_red"); watch(mb, -.03, -.24, Z, 180, "ui_watch_a"); watch(mb, -.12, -.25, Z, 176, "ui_watch_b", "@m_blue")
    for x, y, a, n in cards: card(mb, n, x, y, Z, w=.10, yaw=a)
    w, h = pic("dc_touch")[2]
    with mb.at((-.27, -.20, Z), (0, 0, 184)): mb.box(-w / 2, w / 2, -.03, .03, 0, .006, "@lgray", bev=.002); mb.box(-w / 2, w / 2, -.004, .0, .006, .006 + h, "@white", faces="xXyZ"); front(mb, "dc_touch", 0, .006, .0006)
    if L == 0:
        for a, b in (((.62, .03, Z + .012), (.55, -.02, Z + .001)), ((.16, .01, Z + .012), (.10, -.04, Z + .001)), ((-.60, -.06, Z + .012), (-.52, 0, Z + .001))): wire(mb, a, b, 0, .0025); mb.cyl((b[0], b[1], Z), (b[0], b[1], Z + .004), .014, "@charcoal", 10)

def glass_counter(mb):
    L = mb.lod; X, Y, H = .90, .30, 1.0; z0 = .42
    mb.box(-X, X, -Y, Y, .08, z0, "wood_dark", bev=.003, faces="xXyYZ"); mb.box(-X + .03, X - .03, -Y + .03, Y - .04, 0, .08, "@kick", faces="xXyY"); mb.box(-X, X, -Y, Y, z0, z0 + .02, "@m_white", faces="Z"); t = .028
    for sx in (-1, 1):                                       # aluminium edges
        for sy in (-1, 1): mb.box(sx * X, sx * (X - t), sy * Y, sy * (Y - t), z0, H - .012, "metal_brushed", bev=.002, faces="xXyY")
        mb.box(sx * X, sx * (X - t), -Y + t, Y - t, z0, z0 + t, "metal_brushed", bev=.002, faces="xXZ"); mb.box(sx * X, sx * (X - t), -Y + t, Y - t, H - .012 - t, H - .012, "metal_brushed", bev=.002, faces="xXzZ")
    for sy in (-1, 1): mb.box(-X + t, X - t, sy * Y, sy * (Y - t), z0, z0 + t, "metal_brushed", bev=.002, faces="yYZ"); mb.box(-X + t, X - t, sy * Y, sy * (Y - t), H - .012 - t, H - .012, "metal_brushed", bev=.002, faces="yYzZ")
    mb.box(-X, X, -Y, Y, H - .012, H, "dp_glass_case", bev=.002 if L == 0 else 0); mb.quad((X - t, Y - .006, z0 + t), (-X + t, Y - .006, z0 + t), (-X + t, Y - .006, H - .012 - t), (X - t, Y - .006, H - .012 - t), "dp_glass_case")
    for s in (-1, 1): mb.quad((s * (X - .006), -s * (Y - t), z0 + t), (s * (X - .006), s * (Y - t), z0 + t), (s * (X - .006), s * (Y - t), H - .012 - t), (s * (X - .006), -s * (Y - t), H - .012 - t), "dp_glass_case")
    for a, b in ((-X + t, .01), (-.01, X - t)): mb.box(a, b, -Y + .008, -Y + .016, z0 + t, H - .012 - t, "@m_white" if a < -.5 else "@m_white", faces="yY")   # sliding back doors
    mb.box(-X + t, X - t, Y - t - .022, Y - t - .004, H - .026, H - .013, "dp_strip", faces="yYzZ", mats={"Z": "metal_brushed", "Y": "metal_brushed"}); zs = .715; mb.box(-X + t, X - t, -Y + .05, Y - .09, zs, zs + .008, "dp_glass_case"); mb.box(-X + t, X - t, Y - .091, Y - .089, zs, zs + .008, "@cyan", faces="yY")
    if L < 2:
        for x in (-X + .012, 0, X - .012): mb.box(x - .008, x + .008, -Y + .05, Y - .10, zs - .014, zs, "@metal:alu", faces="xXYzZ")
        mb.box(-.10, .10, Y, Y + .001, .16, .16 + .10, "@m_white", faces="Y") if False else front(mb, "card_deal", .55, .22, Y + .001, w=.18); front(mb, "camera_notice", -.62, .16, Y + .001, w=.17); m, r, _ = pic("tr_kick"); mb.quad((X - .04, Y - .0395, .01), (-X + .04, Y - .0395, .01), (-X + .04, Y - .0395, .075), (X - .04, Y - .0395, .075), m, rect=r)
        mb.box(-.013, .013, -Y - .012, -Y + .008, .66, .70, "@metal:steel", bev=.003)
    a, b = z0 + .02, zs + .008; cam = [(.70, 0), (.42, -.03), (.12, .02), (-.18, -.01)]
    for i, (x, y) in enumerate(cam): camera(mb, x, y - .04, b, [8, -10, 14, -6][i], [.055, .085, .045, .11][i]); L < 2 and front(mb, f"tag_{'abcd'[i]}", x, b + .001, y + .11, w=.05)
    for i, x in enumerate((-.42, -.52, -.62, -.72, -.80)): watch(mb, x, .02, b, 4 * i - 6, "ui_watch_a" if i % 2 else "ui_watch_b", ["@m_black", "@m_blue", "@m_pink", "@m_white", "@m_green"][i])
    if L == 2:                                               # far away: dark goods left and right, the lit phones between them
        [headphones(mb, x, -.02, a, 10 * i, ["@charcoal", "@white", "@teal"][i]) for i, x in enumerate((.72, .56, .40))]; [mb.cyl((x, -.02, a), (x, -.02, a + h), .034, "plastic_black", 18, r1=.038) for x, h in ((-.46, .10), (-.62, .15), (-.78, .08))]; front(mb, "card_deal", .55, .22, Y + .001, w=.18); front(mb, "camera_notice", -.62, .16, Y + .001, w=.17)
        for i in range(5):
            with mb.at((.22 - i * .12, .02, a)), mb.at((0, 0, 0), (40, 0, 0)): front(mb, "ui_phone_" + "abcda"[i], 0, .004, .0006, .067, .142)
        return
    for i, x in enumerate((.72, .56, .40)): headphones(mb, x, -.02, a, 10 * i, ["@charcoal", "@white", "@teal"][i])
    for i in range(5): phone(mb, .22 - i * .12, .02, a, 0, "ui_phone_" + "abcda"[i], 40, False, ["@charcoal", "@metal:alu", "@navy", "@metal:gold", "@charcoal"][i])
    for i, x in enumerate((-.46, -.62, -.78)):               # lenses standing on their caps
        h = [.10, .15, .08][i]; mb.rev([(.030, 0), (.033, .006), (.033, h * .4), (.036, h * .45), (.036, h * .8), (.033, h * .84), (.038, h * .9), (.038, h), (.030, h)], "plastic_black", 16, lo=8) if False else mb.cyl((x, -.02, a), (x, -.02, a + h), .034, "plastic_black", 16, r1=.038, bev=.004); mb.rev([(.0345, h * .3), (.036, h * .3), (.036, h * .32)], "@red", 14) if False else None
        with mb.at((x, -.02, a + h + .0008)): m2, r2, _ = pic("tr_lens"); mb.poly([(.034 * math.cos(k * math.tau / 14), .034 * math.sin(k * math.tau / 14), 0) for k in range(14)], (0, 0, 1), m2, uv=lambda p: (r2[0] + (r2[2] - r2[0]) * (.5 - p[0] / .070), r2[1] + (r2[3] - r2[1]) * (.5 - p[1] / .070)))
    for i, x in enumerate((.72, .40, .1, -.2, -.6)): front(mb, "tag_" + "efghc"[i], x, a + .001, .13, w=.05)

def service_desk(mb):
    """Front (+Y) faces the customers. The top is one flat plate at 1.05 m; the terminal stands on it."""
    L = mb.lod; X, Y, H = 1.60, .40, 1.05
    mb.box(-X + .05, X - .05, -Y + .10, Y - .09, 0, .10, "@kick", faces="xXyY"); mb.box(-X, X, -Y, Y, H - .04, H, "dp_quartz", bev=.005)
    n = 4; pw = (2 * X - .04) / n                            # front panels
    for i in range(n):
        x1 = X - .02 - i * pw; x0 = x1 - pw; mb.box(x0 + .002, x1 - .002, Y - .06, Y - .04, .10, H - .075, "dp_pl_evergreen", bev=.003, faces="xXYzZ")
    mb.box(-X + .02, X - .02, Y - .058, Y - .050, .10, H - .04, "@black", faces="Y"); mb.box(-X + .02, X - .02, Y - .04, Y - .034, .20, .235, "@tag", faces="YzZ") ; mb.box(-X + .04, X - .04, Y - .07, Y - .035, H - .072, H - .064, "dp_strip_warm", faces="Yz")
    for s in (-1, 1): mb.box(s * (X - .02), s * X, -Y + .04, Y - .04, .02, H - .04, "wood_laminate", bev=.003, turn=True)
    w = 1.90; h = w / 5; front(mb, "service_counter", 0, .43, Y - .0370, w=w)
    mb.box(-w / 2 - .012, w / 2 + .012, Y - .0398, Y - .0392, .43 - .012, .43 + h + .012, "@cream", faces="Y")
    if L < 2:
        m, r, _ = pic("tr_kick"); [mb.quad((X - .06 - i * .77, Y - .0893, .012), (X - .06 - (i + 1) * .77, Y - .0893, .012), (X - .06 - (i + 1) * .77, Y - .0893, .092), (X - .06 - i * .77, Y - .0893, .092), m, rect=r) for i in range(4)]
    front(mb, "no_refunds", 1.28, .30, Y - .0375, w=.34, paper=True); front(mb, "poster_layaway", -1.28, .30, Y - .0375, w=.30)
    # staff side: two shelves with returns, bins and forms
    mb.box(-X + .02, X - .02, Y - .10, Y - .08, .10, H - .04, "@panel", faces="y")
    for z in (.10, .52): mb.box(-X + .02, X - .02, -Y + .06, Y - .08, z, z + .022, "wood_laminate", bev=.002, faces="yYzZ")
    for x in (-.52, .52): mb.box(x - .01, x + .01, -Y + .06, Y - .08, .12, H - .04, "wood_laminate", faces="xXy", turn=True)
    r = random.Random(3)
    for x, z, w_, d_, h_, a in ((1.25, .122, .42, .36, .30, 4), (.82, .122, .30, .30, .22, -7), (.05, .122, .50, .34, .27, 2), (-.95, .122, .46, .36, .33, -3), (-1.36, .122, .26, .30, .18, 8), (1.30, .542, .34, .30, .20, -5), (-.30, .542, .28, .26, .24, 6), (-1.3, .542, .40, .30, .26, 3)): cardboard_box(mb, x, -.02, z, w_, d_, h_, 180 + a, ["label_ship_a", "label_ship_b", "label_fragile"][r.randrange(3)])
    if L == 2: [mb.box(.88 - i * .17, 1.02 - i * .17, -.22, .02, .542, .60, c, faces="xXyZ", mats={"Z": "@m_white"}) for i, c in enumerate(("@red", "@blue", "@yellow"))]; flatpic(mb, "dc_paper", .62, .12, H + .0010, rot=8, paper=True); flatpic(mb, "dc_notes", 1.32, -.10, H + .0010, rot=6, paper=True); mb.box(-1.39, -1.33, .11, .17, H, H + .10, "@m_white", faces="xXyYZ"); mb.box(-1.385, -1.335, .13, .15, H + .10, H + .15, "@navy", faces="xXyYZ")
    if L < 2:
        for i, c in enumerate(("@red", "@blue", "@yellow")): x = .95 - i * .17; tray(mb, x - .07, x + .07, -.22, .02, .542, .60, .004, c, "@m_white", .575)
        flatpic(mb, "dc_paper", .62, .12, H + .0010, rot=8, paper=True); flatpic(mb, "dc_paper", .66, .11, H + .0018, rot=-5, paper=True); flatpic(mb, "dc_notes", 1.32, -.10, H + .0010, rot=6, paper=True); flatpic(mb, "receipt", -.70, .16, H + .0012, w=.07, rot=-14, paper=True)
        mb.cyl((.90, .20, H), (.90, .20, H + .004), .042, "@metal:dsteel", 16); mb.rev([(.040, H + .010), (.036, H + .030), (.020, H + .042), (0, H + .045)], "chrome", 16, smooth=80) if False else None
        with mb.at((.90, .20, 0)): mb.rev([(.038, H + .008), (.036, H + .024), (.022, H + .037), (.004, H + .041)], "chrome", 16, smooth=80); mb.cyl((0, 0, H + .041), (0, 0, H + .050), .004, "chrome", 6)
        mb.tube(bend([(.48, .22, H + .004), (.50, .10, H + .004), (.60, .06, H + .004)], .05, 4), .0014, "@metal:steel", 4); mb.cyl((.60, .06, H + .005), (.73, .02, H + .005), .0045, "@navy", 6); mb.cyl((.48, .22, H), (.48, .22, H + .006), .012, "@metal:dsteel", 8)
        mb.cyl((-1.36, .14, H), (-1.36, .14, H + .10), .036, "@m_white", 14, bev=.003, caps=(False, False)); mb.cyl((-1.36, .14, H + .001), (-1.36, .14, H + .004), .036, "@m_white", 12)
        for i in range(5): a = i * 1.3; mb.cyl((-1.36 + .015 * math.cos(a), .14 + .015 * math.sin(a), H + .006), (-1.36 + .040 * math.cos(a), .14 + .040 * math.sin(a), H + .155), .0038, ["@navy", "@red", "@black", "@tag", "@navy"][i], 6)

T = dict(
    tv_wall=lambda: ship("tv_wall", tv_wall, dist=(13, 32, 1e9), grime=.3),
    tv_fallen=lambda: ship("tv_fallen", tv_fallen, dist=(8, 20, 1e9)),
    demo_table=lambda: ship("demo_table", demo_table, dist=(8, 20, 1e9), grime=.25),
    glass_counter=lambda: ship("glass_counter", glass_counter, dist=(7, 18, 1e9), grime=.25),
    service_desk=lambda: ship("service_desk", service_desk, dist=(9, 22, 1e9), sockets={"laptop": ((0, 0, 1.05), (0, 0, 0))}))
if __name__ == "__main__": run(T)

"""Vehicles for the parking lot: car_sedan, car_hatch, car_suv, car_pickup, car_wreck, van, and the loose wheel (delivery_truck and armored_truck are in depts_trucks.py).
Paint is neutral: the map gives every car its color through the instance tint (tint[3] = 0 switches the lamps off).
blender -b --factory-startup -P art/props/depts_cars.py -- [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from depts_carlib import *
SIDE = [(0, .09), (.027, .055), (.08, .032), (.176, .022), (.338, .012), (.405, .010), (.58, .004), (.716, 0), (.804, .004), (.878, .018), (.932, .036), (.966, .055), (.993, .080), (1, .100)]
NOSE = [(0, .13), (.06, .07), (.2, .025), (.45, 0), (.62, .005), (.70, .03), (.85, .055), (.95, .085), (1, .13)]; TAIL = [(0, .12), (.05, .06), (.2, .015), (.4, 0), (.48, .005), (.53, .035), (.75, .045), (.9, .055), (.96, .075), (1, .12)]
cellr = lambda n, *q: sub(pic(n)[1], *q) if q else pic(n)[1]
flipu = lambda r: (r[2], r[1], r[0], r[3])

# ------------------------------------------------------------------------------------------------ sedan
SEDAN = dict(xf=2.30, xr=-2.30, w=.885, cf=1.25, cr=-1.35, nf=2.9, nr=3.3, prof=SIDE, fprof=NOSE, rprof=TAIL, zb=[(2.3, .19), (1.8, .17), (-1.8, .17), (-2.3, .22)], under=.014, tub=.52, track=.752,
             zt=[(2.30, .66), (2.0, .735), (1.6, .80), (1.1, .865), (.6, .895), (0, .91), (-1.0, .935), (-1.7, .955), (-2.3, .93)], cz=[(2.17, 0), (2.05, .012), (1.8, .030), (1.4, .045), (1.0, .05), (0, .05), (-1.5, .045), (-1.9, .035), (-2.1, .015), (-2.18, 0)],
             cab0=(1.10, -1.80, .765, .25, -1.0, 3.0, 3.2), cab1=(.36, -1.10, .580, -.12, -.65, 3.4, 3.6), cab2=(.27, -1.02, .505, -.17, -.60, 3.4, 3.6), ze=[(.36, 1.372), (0, 1.392), (-.4, 1.396), (-1.10, 1.362)], zr=[(.27, 1.394), (-.1, 1.412), (-.4, 1.414), (-1.02, 1.384)], crown=.036,
             hoodline=(curve([(2.1, .50), (1.0, .60)]), .010, .016), wheels=((1.40, .32), (-1.32, .32)), ra=.362)
def sedan_low(c):
    sh = c.sh; n, sd = sh.nose, sh.side; R = lambda y, z: sh.nose(y, z, True); L = c.L
    lamp = c.P([n(.41, .548), n(.62, .553), sd(1.985, .598), sd(1.80, .700), sd(1.955, .712), n(.60, .640), n(.40, .604)], [.01, .03, .03, .008, .03, .03, .01]); tail = c.P([sd(-1.93, .835), sd(-2.00, .705), R(.70, .672), R(.40, .690), R(.40, .800), R(.72, .838)], [.02, .03, .04, .015, .015, .04])
    q = [dict(p=lamp, mat="dp_lamp", inset=.004, uv=cellr("lp_head_a"), trim=1, far=1), dict(p=tail, mat="dp_lamp", inset=.004, uv=cellr("lp_tail_a"), trim=1, far=1)]
    if L < 3:
        q += [dict(p=c.P([n(0, .548), n(.33, .550), n(.355, .600), n(0, .606)], [0, .015, .02, 0]), mat="dp_trim_wet", inset=.018, uv=cellr("tr_grille", .5, .2, .95, .52)), dict(p=c.P([n(0, .235), n(.44, .240), n(.52, .335), n(0, .345)], [0, .03, .03, 0]), mat="dp_trim_wet", inset=.03, uv=cellr("tr_grille", .5, .02, 1, .5))]
        q += [dict(p=c.P([n(.60, .265), sd(2.03, .30), sd(2.05, .385), n(.61, .375)], [.03, .03, .03, .03]), mat="@m_black", inset=.02), dict(p=c.P([R(0, .245), R(.60, .245), R(.56, .345), R(0, .345)], [0, .02, .03, 0]), mat="@m_black", inset=.008), dict(p=c.P([R(0, .615), R(.20, .615), R(.225, .795), R(0, .795)], [0, .015, .02, 0]), mat="dp_paint_car", inset=.014, skirt="dp_paint_car")]
    return q
def sedan_win(c):
    a, x = c.sh.cabt, c.sh.cab; return [(c.P([a(0, .055), a(.166, .055), a(.166, .83), a(0, .86)], [0, .06, .08, 0]), 1), (c.P([a(.203, .07), a(.206, .80), x(-.205, .83), x(-.225, .06)], [.035, .05, .012, .012]), 1), (c.P([x(-.305, .06), x(-.285, .83), a(.762, .81), a(.772, .26), a(.755, .065)], [.012, .012, .07, .06, .05]), 1), (c.P([a(1, .075), a(.842, .075), a(.846, .80), a(1, .83)], [0, .05, .07, 0]), 1)] + ([(c.P([x(-.232, .06), x(-.212, .83), x(-.278, .83), x(-.298, .06)]), 0)] if c.L == 0 else [])
def sedan_gaps(c):
    sh = c.sh; sd = sh.side; n = sh.nose; R = lambda y, z: sh.nose(y, z, True); B = lambda x: float(sh.zt(x)) - .012
    return [[sd(.83, .245), sd(.835, .45), sd(.80, .70), sd(.76, B(.76))], [sd(-.235, .245), sd(-.235, B(-.235))], [sd(-.90, .245), sd(-.915, .40), sd(-1.02, .62), sd(-1.12, .74), sd(-1.19, B(-1.19))], [sd(.83, .245), sd(-.90, .245)], [sd(1.768, .56), sd(1.90, .592), sd(1.985, .592)], [sd(-1.690, .56), sd(-1.86, .655), sd(-1.995, .70)],
            [R(.40, .690), R(.385, .600), R(.20, .588), R(0, .588)], [R(.40, .80), R(.50, .862), R(.56, .90)], [n(.40, .606), n(.2, .616), n(0, .617)]]
def sedan_cgaps(c):
    a, x = c.sh.cabt, c.sh.cab; return [[a(.194, .0), a(.196, .50), a(.200, .86), x(-.24, .895)], [x(-.262, 0), x(-.245, .89)], [x(-.24, .895), a(.775, .865), a(.792, .30), a(.780, 0)]]
def sedan_dgaps(c): return [[(2.03, .655), (1.9, .715), (1.5, .752), (1.12, .757)], [(-1.79, .66), (-2.0, .635), (-2.12, .575)]]
def trims(c, sill=(.98, -.90)):
    sh = c.sh; w = .052; return [([sh.side(sill[0], .195), sh.side(sill[1], .195)], w, "@m_black")]
def sedan_c(c):
    sh = c.sh; a = sh.cabt; return [([a(0, .012), a(.10, .012), a(.165, .012)], .05, "@m_black"), ([a(.196, .030), sh.cab(-.26, .030), a(.775, .030)], .016, "@m_black")]
def small(c, mirror_at, handles, plates=((.445, 0), (.705, 1)), plate="lp_plate_a", wip=((.02, .150), (-.135, -.012))):
    mb, sh = c.mb, c.sh
    if c.L < 3: mirrored(mb, lambda: mirror(mb, *mirror_at))
    if c.L < 2: mirrored(mb, lambda: [c.handle(*h) for h in handles]); [c.plate(z, r, *q, name=plate) for z, r, *q in plates]
    if c.L == 0:
        for a, b in wip: c.wiper(b, a, .03, .40)
        p, n = c.on(sh.lowf, c.bl, sh.side(sh.wheels[0][0] - sh.ra - .10, .66)); m, R, _ = pic("lp_side"); mirrored(mb, lambda: mb.quad((p.x + .035, p.y + .003, p.z - .012), (p.x - .035, p.y + .003, p.z - .012), (p.x - .035, p.y + .003, p.z + .012), (p.x + .035, p.y + .003, p.z + .012), m, rect=sub(R, .02, .1, .48, .9)))
SEDAN_SP = dict(low=sedan_low, win=sedan_win, gaps=sedan_gaps, cgaps=sedan_cgaps, dgaps=sedan_dgaps, bands=trims, cbands=sedan_c, tub=(1.0, -1.72), dash=.62, seats=[(.02, .37, .27), (.02, -.37, .27), (-.86, 0, .25, dict(w=1.24, h=.44))])
def sedan(mb, style="a", more=None):
    sh = Shell(**SEDAN); c = Car(mb, sh, SEDAN_SP); c.shellpart(); c.inside(); c.under(); c.wheels(.215, style); small(c, (.66, .775, .955), [(-.115, .775), (-1.00, .795)]); more and more(c); return c
def car_sedan(mb): sedan(mb)

# ------------------------------------------------------------------------------------------------ hatchback
HATCH = dict(xf=1.99, xr=-1.99, w=.862, cf=1.02, cr=-1.42, nf=2.8, nr=4.0, prof=SIDE, fprof=[(0, .11), (.06, .06), (.2, .02), (.45, 0), (.62, .008), (.70, .03), (.85, .06), (.95, .09), (1, .13)], rprof=[(0, .10), (.06, .045), (.2, .01), (.38, 0), (.46, .006), (.51, .035), (.75, .040), (.92, .048), (1, .070)], zb=[(2, .19), (1.6, .17), (-1.6, .175), (-2, .22)], under=.014, tub=.50, track=.735,
             zt=[(1.99, .70), (1.75, .775), (1.4, .85), (.95, .915), (.5, .94), (0, .95), (-1.0, .975), (-1.99, .985)], cz=[(1.88, 0), (1.75, .012), (1.5, .032), (1.0, .05), (0, .05), (-1.5, .03), (-1.85, 0)], cab0=(1.03, -1.885, .742, .20, -1.35, 3.0, 4.2), cab1=(.31, -1.64, .592, -.15, -1.15, 3.4, 4.2), cab2=(.22, -1.57, .515, -.2, -1.1, 3.4, 4.2),
             ze=[(.31, 1.415), (0, 1.438), (-.5, 1.442), (-1.64, 1.405)], zr=[(.22, 1.438), (-.12, 1.459), (-.5, 1.463), (-1.57, 1.428)], crown=.036, hoodline=(curve([(1.85, .46), (.9, .57)]), .010, .016), wheels=((1.255, .31), (-1.235, .31)), ra=.350)
def hatch_low(c):
    sh = c.sh; n, sd = sh.nose, sh.side; R = lambda y, z: sh.nose(y, z, True)
    lamp = c.P([n(.40, .565), n(.60, .560), sd(1.70, .610), sd(1.505, .745), sd(1.62, .765), n(.60, .690), n(.42, .650)], [.02, .04, .03, .01, .04, .04, .02]); tail = c.P([sd(-1.80, .640), R(.60, .635), R(.555, .700), R(.600, .925), sd(-1.74, .930), sd(-1.72, .82)], [.03, .02, .03, .02, .03, .04])
    q = [dict(p=lamp, mat="dp_lamp", inset=.004, uv=cellr("lp_head_a"), trim=1, far=1), dict(p=tail, mat="dp_lamp", inset=.004, uv=flipu(cellr("lp_tail_b")), trim=1, far=1)]
    if c.L < 3:
        q += [dict(p=c.P([n(0, .555), n(.34, .560), n(.345, .600), n(0, .600)], [0, .015, .015, 0]), mat="@m_black", inset=.014), dict(p=c.P([n(0, .235), n(.50, .240), n(.40, .400), n(0, .405)], [0, .04, .05, 0]), mat="dp_trim_wet", inset=.03, uv=cellr("tr_grille", .5, .02, 1, .9))]
        q += [dict(p=c.P([n(.58, .255), sd(1.72, .29), sd(1.73, .40), n(.60, .43)], [.04, .04, .05, .04]), mat="@m_black", inset=.02), dict(p=c.P([R(0, .245), R(.66, .245), R(.60, .36), R(0, .36)], [0, .03, .04, 0]), mat="@m_black", inset=.008), dict(p=c.P([R(0, .640), R(.24, .640), R(.265, .815), R(0, .815)], [0, .015, .03, 0]), mat="dp_paint_car", inset=.014, skirt="dp_paint_car")]
    return q
def hatch_win(c):
    a, x, y_ = c.sh.cabt, c.sh.cab, c.sh.caby; return [(c.P([a(0, .055), a(.166, .055), a(.166, .83), a(0, .86)], [0, .06, .08, 0]), 1), (c.P([a(.203, .07), a(.206, .80), x(-.395, .83), x(-.415, .06)], [.035, .05, .012, .012]), 1), (c.P([x(-.495, .06), x(-.475, .83), a(.735, .80), a(.745, .40), a(.735, .065)], [.012, .012, .08, .05, .05]), 1), (c.P([a(1, .085), y_(.60, .085), y_(.55, .82), a(1, .84)], [0, .05, .06, 0]), 1)] + ([(c.P([x(-.422, .06), x(-.402, .83), x(-.468, .83), x(-.488, .06)]), 0)] if c.L == 0 else [])
def hatch_gaps(c):
    sh = c.sh; sd = sh.side; n = sh.nose; R = lambda y, z: sh.nose(y, z, True); B = lambda x: float(sh.zt(x)) - .012
    return [[sd(.69, .245), sd(.695, .45), sd(.665, .72), sd(.63, B(.63))], [sd(-.425, .245), sd(-.425, B(-.425))], [sd(-.825, .245), sd(-.84, .40), sd(-.95, .62), sd(-1.07, .74), sd(-1.15, B(-1.15))], [sd(.69, .245), sd(-.825, .245)], [sd(1.612, .54), sd(1.68, .575), sd(1.71, .605)], [sd(-1.575, .56), sd(-1.70, .62), sd(-1.80, .655)], [R(.60, .650), R(.585, .600), R(.5, .582), R(0, .582)], [R(.60, .90), R(.66, .955)], [n(.42, .652), n(.2, .640), n(0, .638)]]
def hatch_cgaps(c):
    a, x = c.sh.cabt, c.sh.cab; return [[a(.194, .0), a(.196, .50), a(.200, .86), x(-.43, .895)], [x(-.452, 0), x(-.435, .89)], [x(-.43, .895), a(.750, .865), a(.765, .40), a(.752, 0)], [c.sh.caby(.655, 0), c.sh.caby(.63, .5), c.sh.caby(.60, .90), c.sh.caby(.54, .945), a(1, .945)]]
def hatch_dgaps(c): return [[(1.74, .605), (1.62, .665), (1.3, .705), (1.05, .715)]]
def hatch_c(c): a = c.sh.cabt; return [([a(0, .012), a(.10, .012), a(.165, .012)], .05, "@m_black"), ([a(.196, .030), c.sh.cab(-.45, .030), a(.750, .030)], .016, "@m_black")]
HATCH_SP = dict(low=hatch_low, win=hatch_win, gaps=hatch_gaps, cgaps=hatch_cgaps, dgaps=hatch_dgaps, bands=lambda c: trims(c, (.86, -.84)), cbands=hatch_c, tub=(.95, -1.82), dash=.55, seats=[(-.08, .36, .27), (-.08, -.36, .27), (-.92, 0, .27, dict(w=1.20, h=.50))])
def car_hatch(mb):
    c = Car(mb, Shell(**HATCH), HATCH_SP); c.shellpart(); c.inside(); c.under(); c.wheels(.205, "a"); small(c, (.56, .755, .985), [(-.305, .80), (-.93, .82)], ((.465, 0), (.725, 1)), "lp_plate_b", ((.02, .150), (-.135, -.012)))
    sh = c.sh
    if c.L < 3:                                              # roof spoiler, rear wiper, short aerial
        def sp():
            x = np.array([-1.50, -1.62, -1.735, -1.73, -1.60]); z = np.array([1.452, 1.446, 1.420, 1.400, 1.395]); Y = (0, .30, .47, .515); dx = (0, .012, .04, .09)
            for (y0, d0), (y1, d1) in zip(zip(Y, dx), zip(Y[1:], dx[1:])):
                for i in range(4): mb.quad((x[i + 1] + d1, y1, z[i + 1] - d1 * .25), (x[i + 1] + d0, y0, z[i + 1] - d0 * .25), (x[i] + d0, y0, z[i] - d0 * .25), (x[i] + d1, y1, z[i] - d1 * .25), "dp_paint_car")
            mb.poly([(x[i] + dx[-1], Y[-1], z[i] - dx[-1] * .25) for i in range(5)], (0, 1, 0), "dp_paint_car")
        mirrored(mb, sp); m, R, _ = pic("lp_third"); mb.quad((-1.7375, .14, 1.404), (-1.7375, -.14, 1.404), (-1.7385, -.14, 1.418), (-1.7385, .14, 1.418), m, rect=R)
    if c.L == 0: p, n = c.on(sh.cabf, c.bc, sh.cabt(.99, .13), .012); mb.box(p.x - .02, p.x + .03, -.03, .03, p.z - .03, p.z + .02, "@m_black", bev=.008); mb.tube([(p.x - .012, 0, p.z), (p.x + .02, .16, p.z + .10), (p.x + .045, .34, p.z + .165)], .007, "@m_black", 5); mb.tube([(-1.38, 0, 1.488), (-1.50, 0, 1.60)], .004, "@m_black", 5)

# ------------------------------------------------------------------------------------------------ SUV
BOXY = [(0, .075), (.027, .045), (.08, .026), (.176, .018), (.338, .010), (.50, .004), (.716, 0), (.804, .004), (.878, .018), (.932, .034), (.966, .050), (.993, .072), (1, .090)]
SUV = dict(xf=2.39, xr=-2.39, w=.958, cf=1.50, cr=-1.90, nf=3.6, nr=5.0, prof=BOXY, fprof=[(0, .16), (.08, .07), (.2, .02), (.4, 0), (.62, .004), (.75, .02), (.88, .045), (.95, .07), (1, .11)], rprof=[(0, .14), (.08, .05), (.2, .01), (.36, 0), (.43, .006), (.48, .035), (.75, .040), (.92, .050), (1, .070)], zb=[(2.4, .30), (1.9, .26), (-1.9, .26), (-2.4, .32)], under=.014, tub=.55, track=.822,
           zt=[(2.39, .90), (2.2, .975), (1.8, 1.045), (1.3, 1.090), (.9, 1.112), (0, 1.122), (-2.39, 1.130)], cz=[(2.28, 0), (2.1, .015), (1.8, .035), (1.2, .05), (0, .05), (-1.9, .03), (-2.3, 0)], cab0=(1.22, -2.285, .836, .35, -1.80, 3.0, 5.2), cab1=(.56, -2.115, .712, .05, -1.65, 3.4, 5.2), cab2=(.47, -2.05, .632, 0, -1.6, 3.4, 5.2),
           ze=[(.56, 1.685), (.2, 1.712), (-.5, 1.722), (-2.12, 1.690)], zr=[(.47, 1.712), (.1, 1.735), (-.5, 1.745), (-2.05, 1.715)], crown=.030, bulge=.020, hoodline=(curve([(2.2, .55), (1.1, .66)]), .016, .018), wheels=((1.475, .365), (-1.425, .365)), ra=.415, flare=.016)
def suv_low(c):
    sh = c.sh; n, sd = sh.nose, sh.side; R = lambda y, z: sh.nose(y, z, True); lamp = c.P([n(.545, .735), n(.78, .735), sd(2.08, .760), sd(2.02, .880), n(.76, .885), n(.545, .865)], [.02, .03, .03, .04, .04, .02]); tail = c.P([sd(-2.18, .70), R(.74, .70), R(.70, .78), R(.72, 1.055), sd(-2.13, 1.06)], [.03, .02, .03, .02, .03])
    q = [dict(p=lamp, mat="dp_lamp", inset=.004, uv=cellr("lp_head_b"), trim=1, far=1), dict(p=tail, mat="dp_lamp", inset=.004, uv=flipu(cellr("lp_tail_b")), trim=1, far=1)]
    if c.L < 3:
        q += [dict(p=c.P([n(0, .665), n(.47, .680), n(.505, .870), n(0, .885)], [0, .04, .03, 0]), mat="dp_trim_wet", inset=.03, uv=cellr("tr_grille", .5, .02, 1, .98), skirt="@metal:steel", trim=1), dict(p=c.P([n(0, .365), n(.56, .370), n(.50, .475), n(0, .480)], [0, .03, .03, 0]), mat="@m_black", inset=.03)]
        q += [dict(p=c.P([n(.67, .50), n(.79, .50), n(.79, .60), n(.67, .60)], .02), mat="dp_lamp", inset=.012, uv=sub(cellr("lp_round"), .06, .06, .94, .94), skirt="@m_black"), dict(p=c.P([R(0, .70), R(.25, .70), R(.28, .90), R(0, .90)], [0, .02, .03, 0]), mat="dp_paint_car", inset=.014, skirt="dp_paint_car"), dict(p=c.P([R(0, .28), R(.78, .28), R(.76, .47), R(0, .47)], [0, .02, .04, 0]), mat="@m_dgray", inset=-.006, skirt="@m_dgray")] + clad(c, .07, .395, (1.03, -.98))
    return q
def suv_win(c):
    a, x, y_ = c.sh.cabt, c.sh.cab, c.sh.caby; return [(c.P([a(0, .06), a(.170, .06), a(.170, .83), a(0, .86)], [0, .06, .08, 0]), 1), (c.P([a(.207, .07), a(.210, .82), x(-.215, .84), x(-.235, .06)], [.035, .05, .012, .012]), 1), (c.P([x(-.315, .06), x(-.295, .84), x(-1.20, .84), x(-1.235, .30), x(-1.21, .06)], [.012, .012, .04, .1, .02]), 1), (c.P([x(-1.315, .075), x(-1.32, .30), x(-1.29, .84), a(.770, .83), a(.772, .075)], [.02, .1, .03, .06, .05]), 1), (c.P([a(1, .085), y_(.685, .085), y_(.63, .82), a(1, .84)], [0, .05, .06, 0]), 1)] + ([(c.P([x(-.242, .06), x(-.222, .84), x(-.288, .84), x(-.308, .06)]), 0)] if c.L == 0 else [])
def suv_gaps(c):
    sh = c.sh; sd = sh.side; n = sh.nose; R = lambda y, z: sh.nose(y, z, True); B = lambda x: float(sh.zt(x)) - .012
    return [[sd(.88, .43), sd(.885, .60), sd(.855, .85), sd(.82, B(.82))], [sd(-.245, .43), sd(-.245, B(-.245))], [sd(-.985, .43), sd(-1.00, .56), sd(-1.10, .74), sd(-1.21, .85), sd(-1.285, B(-1.285))], [sd(.88, .43), sd(-.985, .43)], [sd(1.905, .66), sd(2.02, .72), sd(2.08, .75)], [sd(-1.86, .60), sd(-2.02, .645), sd(-2.17, .70)], [R(.74, .705), R(.72, .655), R(.6, .640), R(0, .640)], [R(.72, 1.05), R(.78, 1.10)], [n(.545, .880), n(.3, .905), n(0, .910)]]
def suv_cgaps(c):
    a, x = c.sh.cabt, c.sh.cab; return [[a(.198, .0), a(.200, .50), a(.204, .88), x(-.25, .905)], [x(-.272, 0), x(-.255, .90)], [x(-.25, .905), x(-1.22, .90), x(-1.272, .80), x(-1.275, .30), x(-1.27, 0)], [c.sh.caby(.745, 0), c.sh.caby(.725, .5), c.sh.caby(.69, .88), c.sh.caby(.62, .945), a(1, .945)]]
def suv_dgaps(c): return [[(2.10, .715), (1.95, .775), (1.6, .80), (1.24, .805)]]
def clad(c, w=.075, sill=.38, x=(1.05, -1.0), mat="@m_dgray", up=.007):
    """Dark plastic round the wheels and along the sill, a little proud of the paint."""
    sh = c.sh; out = [dict(p=dens([sh.side(x[0], .18), sh.side(x[1], .18), sh.side(x[1], sill), sh.side(x[0], sill)], (.10, .25, .6, 2)[c.L]), mat=mat, inset=-up, skirt=mat)]; k = sh.ra + w
    return out + [dict(p=np.array([sh.side(xw + k * math.cos(t), r + k * math.sin(t)) for t in np.linspace(math.pi + .45, -.45, (20, 12, 8, 6)[c.L])]), mat=mat, inset=-up, skirt=mat) for xw, r in sh.wheels]
SUV_SP = dict(low=suv_low, win=suv_win, gaps=suv_gaps, cgaps=suv_cgaps, dgaps=suv_dgaps, cbands=lambda c: [([c.sh.cabt(0, .012), c.sh.cabt(.10, .012), c.sh.cabt(.165, .012)], .05, "@m_black"), ([c.sh.cabt(.200, .030), c.sh.cab(-.27, .030), c.sh.cab(-1.25, .03), c.sh.cabt(.775, .030)], .016, "@m_black")],
              tub=(1.12, -2.2), dash=.70, seats=[(.08, .42, .36, dict(h=.64)), (.08, -.42, .36, dict(h=.64)), (-.86, 0, .36, dict(w=1.36, h=.58))])
def car_suv(mb):
    c = Car(mb, Shell(**SUV), SUV_SP); c.shellpart(); c.inside(); c.under(); c.wheels(.235, "a"); small(c, (.74, .845, 1.17, 1.12), [(-.125, .975), (-1.06, .99)], ((.575, 0), (.80, 1)), "lp_plate_c")
    sh = c.sh
    if c.L < 3:                                              # roof rails, dark rear bumper
        def rail():
            X = np.linspace(.18, -1.86, 9 if c.L == 0 else 4); Q = [(x, .600, float(sh.roof(x, .600)) + (.038 if 0 < i < len(X) - 1 else .0)) for i, x in enumerate(X)]; mb.tube(Q, .013, "@black", 7 if c.L == 0 else 4, lo=3)
            [mb.box(x - .03, x + .03, .588, .612, float(sh.roof(x, .6)) - .01, float(sh.roof(x, .6)) + .035, "@black", faces="xXyY") for x in ((-.85,) if c.L == 0 else ())]
        mirrored(mb, rail)
    if c.L < 2: p, n = c.on(sh.cabf, c.bc, sh.cabt(.995, .93), .0015); m, R, _ = pic("lp_third"); mb.quad((p.x - .004, .16, p.z - .012), (p.x - .004, -.16, p.z - .012), (p.x + .004, -.16, p.z + .012), (p.x + .004, .16, p.z + .012), m, rect=R)

# ------------------------------------------------------------------------------------------------ pickup
PICK = dict(xf=2.69, xr=-2.69, w=.958, cf=1.80, cr=-2.45, nf=3.7, nr=9.0, prof=BOXY, fprof=[(0, .16), (.08, .07), (.2, .02), (.4, 0), (.62, .004), (.75, .02), (.88, .045), (.95, .07), (1, .11)], rprof=[(0, .10), (.08, .03), (.2, 0), (.34, 0), (.40, .03), (.45, .055), (.75, .055), (.95, .06), (1, .075)], zb=[(2.7, .36), (2.2, .31), (-2.2, .31), (-2.7, .38)], under=.014, tub=.54, track=.818, bar=.020,
            zt=[(2.69, .935), (2.5, 1.005), (2.1, 1.055), (1.5, 1.085), (1.2, 1.095), (-2.69, 1.100)], cz=[(2.58, 0), (2.4, .015), (2.0, .035), (1.4, .05), (.8, .04), (-.5, .01), (-.9, 0)], cab0=(1.42, -.86, .835, .60, -.55, 3.0, 8), cab1=(.74, -.79, .712, .25, -.5, 3.4, 8), cab2=(.65, -.74, .632, .2, -.46, 3.4, 8),
            ze=[(.74, 1.720), (.35, 1.758), (0, 1.768), (-.79, 1.760)], zr=[(.65, 1.750), (.3, 1.787), (0, 1.797), (-.74, 1.790)], crown=.038, bulge=.018, hoodline=(curve([(2.5, .56), (1.3, .68)]), .020, .018), wheels=((1.745, .39), (-1.715, .39)), ra=.445, flare=.020, bedhole=np.array([(-.945, 0), (-.945, .765), (-2.585, .765), (-2.585, 0)]))
def pick_low(c):
    sh = c.sh; n, sd = sh.nose, sh.side; R = lambda y, z: sh.nose(y, z, True); lamp = c.P([n(.555, .765), n(.80, .765), sd(2.37, .780), sd(2.33, .915), n(.78, .925), n(.555, .915)], [.02, .03, .03, .04, .04, .02]); tail = c.P([sd(-2.46, .715), R(.83, .715), R(.74, .715), R(.74, 1.065), sd(-2.455, 1.065)], [.03, .0, .02, .02, .03])
    q = [dict(p=lamp, mat="dp_lamp", inset=.004, uv=cellr("lp_head_b"), trim=1, far=1), dict(p=tail, mat="dp_lamp", inset=.004, uv=flipu(cellr("lp_tail_b")), trim=1, far=1)]
    if c.L < 3: q += [dict(p=c.P([n(0, .690), n(.50, .700), n(.515, .925), n(0, .935)], [0, .03, .03, 0]), mat="dp_trim_wet", inset=.035, uv=cellr("tr_grille", .5, .02, 1, .98), skirt="@metal:steel", trim=1), dict(p=c.P([n(0, .425), n(.60, .430), n(.55, .520), n(0, .525)], [0, .03, .03, 0]), mat="@m_black", inset=.03), dict(p=c.P([R(.17, .800), R(0, .800), R(0, .900), R(.17, .900)], [.02, 0, 0, .02]), mat="@m_black", inset=.02)] + clad(c, .05, .43, (1.27, -1.24))
    return q
def pick_win(c):
    a, x, y_ = c.sh.cabt, c.sh.cab, c.sh.caby; return [(c.P([a(0, .06), a(.170, .06), a(.170, .83), a(0, .86)], [0, .06, .08, 0]), 1), (c.P([a(.207, .07), a(.210, .82), x(.075, .84), x(.055, .06)], [.035, .05, .012, .012]), 1), (c.P([x(-.025, .06), x(-.005, .84), x(-.555, .84), x(-.575, .06)], [.012, .012, .04, .03]), 1), (c.P([a(1, .12), y_(.60, .12), y_(.57, .80), a(1, .80)], [0, .05, .05, 0]), 1)] + ([(c.P([x(.048, .06), x(.068, .84), x(.002, .84), x(-.018, .06)]), 0)] if c.L == 0 else [])
def pick_gaps(c):
    sh = c.sh; sd = sh.side; n = sh.nose; R = lambda y, z: sh.nose(y, z, True); B = lambda x: float(sh.zt(x)) - .012
    return [[sd(1.13, .45), sd(1.135, .62), sd(1.10, .85), sd(1.06, B(1.06))], [sd(.045, .45), sd(.045, B(.045))], [sd(-.655, .45), sd(-.655, B(-.655))], [sd(1.13, .45), sd(-.655, .45)], [sd(-.905, .34), sd(-.905, B(-.905))], [sd(2.185, .66), sd(2.30, .72), sd(2.37, .765)], [R(.735, .60), R(.735, 1.085)], [R(.735, .60), R(0, .60)], [n(.555, .930), n(.3, .955), n(0, .960)]]
def pick_cgaps(c): a, x = c.sh.cabt, c.sh.cab; return [[a(.198, .0), a(.200, .50), a(.204, .88), x(.04, .905)], [x(.018, 0), x(.035, .90)], [x(.04, .905), x(-.60, .90), x(-.632, .80), x(-.645, .30), x(-.645, 0)]]
def pick_dgaps(c): return [[(2.40, .725), (2.25, .785), (1.9, .81), (1.44, .815)]]
PICK_SP = dict(low=pick_low, win=pick_win, gaps=pick_gaps, cgaps=pick_cgaps, dgaps=pick_dgaps, cbands=lambda c: [([c.sh.cabt(0, .012), c.sh.cabt(.10, .012), c.sh.cabt(.165, .012)], .05, "@m_black"), ([c.sh.cabt(.200, .030), c.sh.cab(.03, .030), c.sh.cab(-.62, .03)], .016, "@m_black")],
               tub=(1.32, -.78), dash=.92, seats=[(.36, .42, .42, dict(h=.62)), (.36, -.42, .42, dict(h=.62)), (-.42, 0, .42, dict(w=1.36, h=.56))])
def car_pickup(mb):
    c = Car(mb, Shell(**PICK), PICK_SP); c.shellpart(); c.inside(); c.under(); c.wheels(.25, "a"); small(c, (1.00, .845, 1.16, 1.18), [(.165, .965), (-.545, .965)], ((.620, 0),), "lp_plate_d"); sh = c.sh; L = c.L
    K = "@m_black"; x0, x1, y, zf, zt = -2.585, -.945, .765, .70, 1.100
    if L == 3: mb.quad((x0 - .02, -y - .03, zt - .10), (x1 + .03, -y - .03, zt - .10), (x1 + .03, y + .03, zt - .10), (x0 - .02, y + .03, zt - .10), K)          # from the far end of the lot the open bed is a dark field
    if L < 3:                                                # the bed: ribbed liner, wheel boxes, rail caps, tailgate top
        def half():
            mb.quad((x0, y, zf), (x1, y, zf), (x1, y, zt), (x0, y, zt), "@m_dgray"); xw, r = sh.wheels[1]
            if L < 2: mb.box(xw - .42, xw + .42, .515, y, zf, zf + .20, "@m_dgray", faces="xXyZ", bev=.03 if L == 0 else 0); mb.box(x0 - .02, x1 + .03, y - .012, y + .072, zt - .004, zt + .012, K, faces="xXyYZ", bev=.004 if L == 0 else 0)
        mirrored(mb, half); mb.quad((x1, y, zf), (x1, -y, zf), (x1, -y, zt), (x1, y, zt), "@m_dgray"); mb.quad((x0, -y, zf), (x0, y, zf), (x0, y, zt), (x0, -y, zt), "@m_dgray"); mb.quad((x0, -y, zf), (x1, -y, zf), (x1, y, zf), (x0, y, zf), "@m_dgray")
        if L == 0: [mb.box(x0 + .01, x1 - .01, q - .022, q + .022, zf - .001, zf + .012, "@m_dgray", faces="yYZ") for q in np.linspace(-.48, .48, 9)]; mb.box(x0 - .055, x0 + .004, -y + .01, y - .01, zt - .002, zt + .010, K, faces="xXZ", bev=.004)
        z = .485; mb.box(-2.76, -2.60, -.86, .86, z - .075, z + .075, "@metal:steel", bev=.03 if L == 0 else 0); L < 2 and mb.box(-2.755, -2.62, -.60, .60, z + .074, z + .082, K, faces="xXyYZ")
        if L < 2: c2 = Vector((-2.762, 0, z)); mb.at; [front(mb, "lp_plate_d", 0, 0) for _ in ()]
        with mb.at((-2.762, 0, z - .005), (0, 0, 90)): L < 2 and front(mb, "lp_plate_d", 0, -.066, .003, w=.264, h=.132)
        if L == 0: mb.cyl((-2.74, 0, .395), (-2.86, 0, .395), .025, "@metal:dsteel", 8); mb.cyl((-2.835, 0, .40), (-2.835, 0, .45), .012, "@metal:dsteel", 8); mb.sphere((-2.835, 0, .465), .025, "@metal:steel") if hasattr(mb, "sphere") else None; mb.box(-2.62, -2.56, -.05, .05, .84, .86, K)

# ------------------------------------------------------------------------------------------------ panel van
VAN = dict(xf=2.59, xr=-2.59, w=.985, cf=1.85, cr=-2.30, nf=3.4, nr=9.0, prof=[(0, .075), (.027, .045), (.08, .026), (.176, .018), (.338, .010), (.50, .004), (.70, 0), (.86, .004), (.93, .010), (.966, .016), (.993, .022), (1, .026)], fprof=[(0, .14), (.06, .06), (.2, .02), (.36, 0), (.50, .01), (.70, .05), (.88, .09), (.95, .11), (1, .14)], rprof=[(0, .10), (.05, .03), (.12, 0), (.24, 0), (.28, .03), (.32, .05), (.75, .05), (1, .06)], zb=[(2.6, .28), (2.1, .24), (-2.2, .25), (-2.6, .30)], under=.014, tub=.55, track=.845, bar=.016,
           zt=[(2.59, .87), (2.45, .965), (2.2, 1.06), (1.9, 1.125), (1.5, 1.165), (-2.59, 1.180)], cz=[(2.45, 0), (2.3, .015), (2.0, .04), (1.6, .05), (.5, .02), (-.5, 0)], cab0=(2.08, -2.515, .945, 1.25, -2.25, 3.0, 9), cab1=(1.26, -2.50, .865, .75, -2.25, 3.4, 9), cab2=(1.12, -2.44, .745, .7, -2.2, 3.4, 9),
           ze=[(1.26, 1.815), (.9, 1.872), (.4, 1.888), (-2.50, 1.880)], zr=[(1.12, 1.862), (.8, 1.920), (.4, 1.940), (-2.44, 1.932)], crown=.058, bulge=.014, cedge=.90, wheels=((1.67, .345), (-1.60, .345)), ra=.392, flare=.012)
def van_low(c):
    sh = c.sh; n, sd = sh.nose, sh.side; R = lambda y, z: sh.nose(y, z, True); lamp = c.P([n(.555, .700), n(.80, .695), sd(2.21, .715), sd(2.07, .915), n(.70, .890), n(.57, .850)], [.02, .04, .04, .06, .05, .03]); tail = c.P([sd(-2.44, .72), R(.88, .72), R(.83, .72), R(.83, 1.14), sd(-2.44, 1.14)], [.02, 0, .02, .02, .02])
    q = [dict(p=lamp, mat="dp_lamp", inset=.004, uv=cellr("lp_head_b"), trim=1, far=1), dict(p=tail, mat="dp_lamp", inset=.004, uv=flipu(cellr("lp_tail_b")), trim=1, far=1)]
    if c.L < 3: q += [dict(p=c.P([n(0, .655), n(.46, .660), n(.44, .755), n(0, .760)], [0, .03, .03, 0]), mat="dp_trim_wet", inset=.03, uv=cellr("tr_grille", .5, .1, 1, .8)), dict(p=c.P([n(0, .330), n(.62, .335), n(.56, .435), n(0, .440)], [0, .03, .03, 0]), mat="@black", inset=.03), dict(p=c.P([n(0, .27), n(.70, .275), sd(2.13, .34), sd(2.16, .49), n(.72, .50), n(0, .505)], [0, .02, .02, .05, .03, 0]), mat="@m_dgray", inset=-.006, skirt="@m_dgray")] + clad(c, .045, .40, (1.24, -1.18))
    return q
def van_win(c):
    a, x, y_ = c.sh.cabt, c.sh.cab, c.sh.caby; g = [(c.P([a(0, .05), a(.172, .05), a(.172, .85), a(0, .87)], [0, .06, .08, 0]), 1), (c.P([a(.210, .07), a(.214, .83), x(.335, .84), x(.315, .06)], [.035, .05, .03, .03]), 1), (c.P([y_(.07, .12), y_(.68, .12), y_(.64, .78), y_(.07, .78)], .04), 1)]
    return g
def van_pressed(c): x = c.sh.cab; return [dict(p=c.P([x(xa, .07), x(xa, .80), x(xb, .80), x(xb, .07)], .05), mat="dp_paint_car", inset=.009, skirt="dp_paint_car") for xa, xb in ((.10, -.96), (-1.10, -2.32))] if c.L == 0 else []
def van_gaps(c):
    sh = c.sh; sd = sh.side; n = sh.nose; R = lambda y, z: sh.nose(y, z, True); B = lambda x: float(sh.zt(x)) - .004
    return [[sd(1.235, .40), sd(1.24, .60), sd(1.25, .90), sd(1.25, B(1.25))], [sd(.205, .40), sd(.205, B(.205))], [sd(1.235, .40), sd(.205, .40)], [sd(.165, .36), sd(.165, B(.165))], [sd(-1.03, .36), sd(-1.03, B(-1.03))], [sd(.165, .36), sd(-1.03, .36)], [R(.80, .56), R(.80, 1.16)], [R(.80, .56), R(0, .56)], [n(.57, .870), n(.3, .905), n(0, .915)], [sd(2.07, .60), sd(2.16, .66), sd(2.21, .70)], [R(.0021, .56), R(.0021, 1.17)]]
def van_cgaps(c): a, x = c.sh.cabt, c.sh.cab; return [[a(.200, .0), a(.203, .50), a(.207, .87), a(.212, .90), x(.70, .905), x(.27, .905), x(.215, .89), x(.205, .82), x(.205, 0)], [x(.165, 0), x(.165, .82), x(.150, .885), x(.08, .895), x(-.94, .895), x(-1.015, .885), x(-1.03, .82), x(-1.03, 0)], [c.sh.caby(.80, 0), c.sh.caby(.79, .84), c.sh.caby(.77, .89), c.sh.caby(.70, .90), a(1, .90)], [a(.9985, 0), a(.9985, .90)]]
def van_bands(c): sh = c.sh; return [([sh.side(-1.06, 1.075), sh.side(-2.36, 1.075)], .030, "@m_black")] if c.L < 2 else []
VAN_SP = dict(low=van_low, win=van_win, gaps=van_gaps, cgaps=van_cgaps, bands=van_bands, cpoly=van_pressed, cbands=lambda c: [([c.sh.cabt(0, .012), c.sh.cabt(.10, .012), c.sh.cabt(.168, .012)], .05, "@m_black")], tub=(1.95, -2.40), dash=1.42, dashz=1.235, seats=[(.78, .44, .44, dict(h=.64)), (.78, -.44, .44, dict(h=.64))])
def van(mb):
    c = Car(mb, Shell(**VAN), VAN_SP); c.shellpart(); c.inside(); c.under(); c.wheels(.225, "b"); small(c, (1.33, .950, 1.24, 1.30), [(.345, 1.000), (.055, 1.000)], ((.545, 0),), "lp_plate_b", ((.02, .150), (-.135, -.012))); sh = c.sh; L = c.L
    if L < 3:                                                # step bumper at the back, bulkhead behind the seats
        mb.box(-2.68, -2.54, -.90, .90, .33, .47, "@m_dgray", bev=.03 if L == 0 else 0)
        if L < 2: h = [(.90, .48), (.90, 1.0), (.84, 1.72), (.79, 1.82), (.68, 1.87)]; q = [(.30, y, z) for y, z in h] + [(.30, -y, z) for y, z in h[::-1]]; mb.poly(q, (1, 0, 0), "@m_gray"); mb.poly(q, (-1, 0, 0), "@m_gray"); p, n = c.on(sh.lowf, c.bl, sh.nose(.3, .70, True), .004)
        if L < 2:
            with mb.at((p.x, 0, .0), (0, 0, 90)): front(mb, "lp_plate_b", -.38, .66, .003, w=.305, h=.152); mb.box(.06, .10, -.03, -.004, .80, .98, "@m_black", bev=.006) if L == 0 else None
        if L == 0:
            for zz in (.66, 1.02): mirrored(mb, lambda: mb.box(p.x - .012, p.x + .03, .845, .90, zz - .05, zz + .05, "@m_black", bev=.006))

# ------------------------------------------------------------------------------------------------ wreck
def crash(P):
    """The dents of car_wreck: a hit on the left front corner, a buckled hood, dents in door, roof, trunk and quarter panel."""
    P = P.copy(); x, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy(); st = lambda a, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((a - lo) / (hi - lo), 0, 1))
    k = st(x, 1.62, 2.35) * st(y, -.15, .78); P[:, 0] -= .27 * k; P[:, 1] -= .10 * k; P[:, 2] += .035 * k * np.sin(z * 17 + y * 5) - .03 * k                              # crushed corner
    h = np.exp(-((x - 1.55 - .22 * y) / .20) ** 2) * st(z, .70, .82) * np.exp(-((y - .12) / .75) ** 2) * (x > .95); P[:, 2] += .115 * h; w = st(x, 1.15, 1.35) * st(-x, -2.2, -2.0) * st(z, .70, .80); P[:, 2] += .010 * w * np.sin(9 * y + 6 * x) + .006 * w * np.sin(23 * x - 11 * y)       # hood folds
    for (cx, cy, cz), r, d in (((.33, .90, .60), .42, (0, -.075, -.01)), ((-.05, .88, .42), .26, (0, -.045, 0)), ((-1.83, .86, .62), .33, (.03, -.095, 0)), ((-.45, .10, 1.44), .46, (0, 0, -.075)), ((-2.2, -.35, .66), .40, (.115, 0, 0)), ((.55, -.90, .55), .30, (0, .05, 0)), ((-1.0, -.90, .72), .22, (0, .035, 0)), ((1.95, -.82, .50), .28, (-.03, .06, 0))): q = np.exp(-(((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / r ** 2) * 1.6) * (1 + .22 * np.sin(14 * x + 9 * z)); P += q[:, None] * np.array(d)
    lean = .030 + .024 * np.clip(x / 1.4, -1, 1) + .020 * np.clip(y / .8, -1, 1); P[:, 2] -= lean * st(z, .0, .22); return P
FLAT = {(1, 1): .060, (-1, 1): .045}                        # wheels without air: (front/rear, side) -> how far the car has sunk there
def car_wreck(mb):
    sh = Shell(**SEDAN); c = Car(mb, sh, SEDAN_SP); L = c.L; rng = random.Random(4)
    with mb.set(dirt=.42): c.shellpart()
    with mb.set(dirt=.3): c.inside(); c.under()
    small(c, (.66, .775, .955), [(-.115, .775), (-1.00, .795)], ((.705, 1),)); black = pal_uv("soot"); lit = PAL_MAT[""]
    for i, m in enumerate(mb.M):                             # the hit lamp is an empty socket
        p = mb.V[mb.F[i][0]]
        if m == "dp_lamp" and p[0] > 1.6 and p[1] > .1 and p[2] > .5: mb.M[i] = lit; mb.UV[i] = [black] * len(mb.UV[i])
    G = "dp_glass_car" if L < 2 else "dp_glass_dark"; front_l = lambda m, p: m == G and all(-.24 < q.x < .9 and q.y > .4 for q in p) and max(q.y for q in p) - min(q.y for q in p) < .3 and sum(q.x for q in p) / len(p) < .75
    back_l = lambda m, p: m == G and all(q.x < -1.02 and abs(q.y) < .62 for q in p); gone, back = (drop(mb, front_l), drop(mb, back_l)) if L < 2 else ([], [])
    if L > 1:                                                # from afar the broken windows are black openings
        for i, f in enumerate(mb.F):
            if front_l(mb.M[i], [Vector(mb.V[k]) for k in f]) or back_l(mb.M[i], [Vector(mb.V[k]) for k in f]): mb.M[i] = lit; mb.UV[i] = [black] * len(mb.UV[i])
    drop(mb, lambda m, p: m == "dp_mirror" and p[0].y > 0)
    if L == 0:
        shards(mb, gone, rng, .11); shards(mb, back, rng, .16)
        for m, p in [(m, [Vector(mb.V[k]) for k in f]) for f, m in zip(list(mb.F), list(mb.M)) if m == G]:   # cracks over the windshield
            if min(q.x for q in p) > -.02 and max(q.x for q in p) > .30 and max(abs(q.y) for q in p) < .66 and abs((p[1] - p[0]).cross(p[2] - p[0]).normalized().x) > .3: n = (p[1] - p[0]).cross(p[2] - p[0]).normalized(); mb.add([q + n * .0025 for q in p], [tuple(range(len(p)))], [[(.5 + q.y / 1.36, (q.z - .88) / .56) for q in p]], "dp_crack", 60)
        for _ in range(90): q = Vector((rng.gauss(.25, .4), rng.uniform(.95, 1.25), .003)); a = rng.uniform(0, 6.3); r = rng.uniform(.006, .016); mb.add([q + Vector((r * math.cos(a + t), r * math.sin(a + t), 0)) for t in (0, 2.0, 4.2)], [(0, 1, 2)], [[(0, 0), (.02, 0), (0, .02)]], G, 1)
    warp(mb, crash)
    for xw, r in sh.wheels:
        for sg in (1, -1):
            d = FLAT.get((1 if xw > 0 else -1, sg), 0.0); v0, f0 = len(mb.V), len(mb.F); style = "b" if (xw > 0 and sg > 0) or (xw < 0 and sg < 0) else "a"; turn = 9 if xw > 0 else 0
            with mb.set(dirt=.55), mb.at((xw - (.035 if xw > 0 and sg > 0 else 0), sg * sh.track, r - d), (0, 0, (0 if sg > 0 else 180) + turn)): c.wheel(xw, sg, r, .215, style)
            if d:
                def flat(Q, d=d, cy=sg * sh.track): Q = Q.copy(); k = np.clip((.16 - Q[:, 2]) / .16, 0, 1.4); Q[:, 1] = cy + (Q[:, 1] - cy) * (1 + .55 * k ** 1.5); Q[:, 2] = np.where(Q[:, 2] < .16, .16 - (.16 - np.maximum(Q[:, 2], -d)) * .16 / (.16 + d), Q[:, 2]); return Q
                warp(mb, flat, v0, f0)

DIST4 = (8, 20, 70, 1e9); four = lambda name, fn, dist=DIST4, **kw: publish(name, lods(fn, 4), dist=dist, **kw)
def loose_wheel(mb):
    with mb.at((0, 0, .32)): wheel(mb, "a", .32, .215, True, back=True)
T = {n: (lambda n=n, f=f: four(n, f)) for n, f in dict(car_sedan=car_sedan, car_hatch=car_hatch, car_suv=car_suv, car_pickup=car_pickup, van=van, car_wreck=car_wreck).items()}
T["wheel"] = lambda: publish("wheel", lods(loose_wheel, 4), dist=(6, 14, 30, 1e9))
if __name__ == "__main__": run(T)

"""Black Friday - draws the gear sheets of the Assault, the Specialist and the Paratrooper: ga_soft (vest, pouches, webbing, packs) and ga_hard (helmets, face guard, gas mask, filters, cans, buckles).
~/gen3d/.venv/bin/python -B art/characters/gear_a_kit.py [soft] [hard] [--cook]      The shapes that wear these pieces: gear_a_troops.py
Own designs: plain numbers and words of the Value Center's stock room, no real makes, units or insignia."""
import subprocess, sys
import numpy as np
from gear_sheet import Kit, ROOT
H = lambda pts: np.array(pts, float)
def pals(p, x0, x1, ys, cell=.038, tone=.93, w=.025):
    """Rows of webbing, sewn down every 38 mm, as on any load carrier."""
    n = max(1, int(round((x1 - x0) / cell)))
    for y in ys: p.web((x0, y), (x1, y), w, .0017, tacks=[(x1 - x0) * i / n for i in range(n + 1)], tone=tone)


# ================================================================ soft
def soft():
    k = Kit("ga_soft", 2048, mm=.70); P = {}
    def new(n, w, h, **kw): P[n] = k.piece(n, w, h, **kw); return P[n]
    for n, h in (("web25", .027), ("web38", .041), ("web50", .054), ("elastic", .042), ("cord", .024), ("hose", .100)): new(n, 1, h, tile=True)
    new("front", .36, .38); new("back", .36, .42); new("side", .26, .19); new("pad", .10, .30); new("mag", .165, .215); new("mag_low", .165, .175); new("util", .250, .270); new("radio", .155, .245); new("flat", .215, .155); new("roll", .250, .175); new("belt", .52, .075); new("chute", .440, .520, mm=.95); new("hip", .13, .22); new("rig", .40, .175); new("can_loop", .215, .105); new("knee_soft", .20, .25, mm=.80); new("satchel", .300, .320, mm=.76); new("collar", .46, .10); new("tag", .10, .04); new("shoulder", .20, .22, mm=.80); k.layout()
    # ---- webbing that repeats along its length
    for n, w in (("web25", .025), ("web38", .038), ("web50", .050)):
        p = P[n]; p.fill("webbing"); L = p.w / 2; p.dirt(.18)
        for s in (-1, 1): p.stroke(H([(-L, s * (w / 2 - .0022)), (L, s * (w / 2 - .0022))]), .0030, .0005, tone=.90, soft=1.)
        p.stroke(H([(-L, 0), (L, 0)]), w * .34, .0003, tone=1.06, soft=1.)
    p = P["elastic"]; p.fill("elastic", 1.1); L = p.w / 2; [p.stroke(H([(-L, y), (L, y)]), .0016, .0004, tone=1.4, soft=1.) for y in (-.0135, .0135)]; [p.stroke(H([(-L, y), (L, y)]), .0050, -.0002, tone=.6, soft=1.) for y in (-.0085, .0085)]
    p = P["cord"]; p.fill("webbing", .9); L = p.w / 2; n = 170; [p.stroke(H([(-L + i * 2 * L / n, -.012), (-L + (i + 1.6) * 2 * L / n, .012)]), .0026, .0006, soft=1.) for i in range(n)]
    p = P["hose"]; p.fill("rubber", 1.5); L = p.w / 2; n = int(p.w / .0090); [p.stroke(H([(-L + (i + .5) * 2 * L / n, -.05), (-L + (i + .5) * 2 * L / n, .05)]), .0062, .0030, soft=.9, tone=1.7) for i in range(n)]; p.dirt(.25)
    # ---- plate carrier
    p = P["front"]; p.fill("cordura"); p.wrinkle(amp=.0004, scale=.08); w = .150; p.panel(H([(-.112, .176), (.112, .176), (.150, .110), (.158, -.176), (-.158, -.176), (-.150, .110)]), .0022, None, None, puff=.0040, puff_r=.03, big=True, lines=(.0045, .0085)); p.velcro(p.rect(-.105, .094, .105, .166, .006), .82); pals(p, -.142, .142, (.060, .022, -.016, -.054)); p.panel(p.rect(-.150, -.172, .150, -.092, .010), .0024, "cordura", .96, lines=(.0035, .0075), puff=.0015); p.web((-.05, -.150), (.05, -.150), .019, .0014, tacks=(.003, .097)); p.seam(H([(-.155, -.080), (.155, -.080)]), "flat"); p.panel(p.rect(-.030, .108, .070, .124, .001), .0006, "webbing", 1.25); p.dirt(.22); p.dirt(.55, p.rect(-.18, -.19, .18, -.12), .06)
    p = P["back"]; p.fill("cordura"); p.wrinkle(amp=.0004, scale=.08); p.panel(H([(-.105, .196), (.105, .196), (.150, .120), (.158, -.196), (-.158, -.196), (-.150, .120)]), .0022, None, None, puff=.0040, puff_r=.03, big=True, lines=(.0045, .0085)); p.velcro(p.rect(-.105, .070, .105, .120, .005), .82); pals(p, -.142, .142, (.044, .006, -.032, -.070, -.108, -.146)); p.web((-.055, .165), (.055, .165), .038, .0050, tacks=(.004, .012, .098, .106), tone=.88); p.dirt(.28)
    p = P["side"]; p.fill("cordura", .97); p.wrinkle(amp=.0003, scale=.06); p.panel(p.all(.004, .008), .0018, None, None, lines=(.0035,), puff=.0020); pals(p, -.118, .118, (.056, .018, -.020, -.058)); p.dirt(.2)
    p = P["pad"]; p.fill("cordura", .95); p.panel(p.all(.004, .012), .0014, None, None, lines=(.0035, .0075), puff=.0045, puff_r=.02, big=True); p.web((0, -.135), (0, .135), .025, .0016, tacks=(.02, .08, .14, .20, .25)); [p.stitch(H([(-.04, y), (.04, y)])) for y in (-.09, -.03, .03, .09)]; p.dirt(.3)
    # ---- pouches: front in the middle, their sides around it
    def pouch(n, w, h, d, flap=None, bungee=False, mesh=False, webs=1, lid_tone=.96):
        p = P[n]; p.fill("cordura", .96); p.wrinkle(amp=.00036, scale=.050); e = .0025; [p.stroke(H([(sx * w / 2, -p.h / 2), (sx * w / 2, p.h / 2)]), .0044, .0014, "webbing", .85, soft=.7) for sx in (-1, 1)]; p.seam(H([(-p.w / 2, -h / 2), (p.w / 2, -h / 2)]), "edge"); [p.stitch(H([(sx * (w / 2 - .0055), -h / 2), (sx * (w / 2 - .0055), h / 2)])) for sx in (-1, 1)]
        if webs == 1: p.web((0, -h / 2 - d), (0, h / 2), .025, .0016, tacks=(d + .012, d + .050), tone=.92)
        if webs == 2: pals(p, -w / 2 + .010, w / 2 - .010, (-h * .30, -h * .30 + .038))
        if flap: p.panel(p.rect(-w / 2 - .002, h / 2 - flap, w / 2 + .002, p.h / 2, .008), .0026, "cordura", lid_tone, lines=(.0032,), puff=.0016); p.stroke(H([(-w / 2 - .002, h / 2 - flap), (w / 2 + .002, h / 2 - flap)]), .0040, .0012, "webbing", .8, soft=.6); p.web((0, h / 2 - flap - .014), (0, p.h / 2), .025, .0020, tacks=(.020,), tone=.9)
        if bungee: q = H([(-w / 2, h * .30), (-w * .2, h * .44), (w * .2, h * .44), (w / 2, h * .30)]); p.stroke(q, .0052, .0040, "elastic", 1.3, soft=.9, round_=.01)
        if mesh: p.panel(p.rect(-w * .36, -h * .36, w * .36, h * .16, .006), .0012, "mesh", .9, lines=(.0030,))
        p.dirt(.22); p.dirt(.5, p.rect(-p.w / 2, -p.h / 2, p.w / 2, -h * .36), .05); return p
    pouch("mag", .082, .135, .038, bungee=True); pouch("mag_low", .082, .095, .038); pouch("util", .140, .160, .052, flap=.062, webs=2); p = P["util"]; p.zipper(H([(-.066, .010), (.066, .010)]), .024, pull=.82) if False else None
    pouch("radio", .068, .150, .040, bungee=True); p = P["flat"]; p.fill("cordura", .96); p.wrinkle(amp=.0003, scale=.05); p.zipper(H([(-.080, .038), (.080, .038)]), .026, pull=.90); p.velcro(p.rect(-.062, -.036, .062, .012, .004), .84); [p.stitch(p.all(q, .01), closed=True) for q in (.026, .030)]; p.dirt(.2)
    p = P["roll"]; p.fill("cordura", .97); p.wrinkle(amp=.0005, scale=.05); p.zipper(H([(-.100, .020), (.100, .020)]), .026, pull=.10); [p.web((x, -.0875), (x, .0875), .025, .0018, tacks=(.05, .13), tone=.92) for x in (-.055, .055)]; p.dirt(.3)
    p = P["belt"]; p.fill("cordura", .92); p.panel(p.all(.003, .006), .0014, None, None, lines=(.0030, .0060)); pals(p, -.25, .25, (.0135, -.0135), w=.022); p.dirt(.25)
    p = P["rig"]; p.fill("cordura", .95); p.wrinkle(amp=.0003, scale=.06); p.panel(p.all(.004, .012), .0018, None, None, lines=(.0035, .0075), puff=.0025, big=True); pals(p, -.185, .185, (.056, -.058)); p.stroke(H([(-.19, 0), (.19, 0)]), .060, .0004, None, .9, soft=.2); p.dirt(.3)
    p = P["can_loop"]; p.fill("cordura", .94); p.wrinkle(amp=.0003, scale=.05); [p.stroke(H([(-.108, y), (.108, y)]), .012, .0014, "webbing", .85, soft=.3) for y in (.045, -.045)]; [p.stitch(H([(-.108, y), (.108, y)])) for y in (.040, .050, -.040)]; p.web((0, -.0525), (0, .0525), .025, .0016, tacks=(.012, .088)); p.dirt(.25)
    p = P["knee_soft"]; p.fill("cordura", .9); p.panel(p.all(.006, .040), .0026, None, None, lines=(.0045,), puff=.0060, puff_r=.03, big=True); [p.stitch(H([(-.09, y), (.09, y)])) for y in (-.082, .082)]; p.dirt(.45)
    p = P["satchel"]; p.fill("canvas", .95); p.wrinkle(amp=.0006, scale=.06); w, h = .180, .200; [p.seam(H([(sx * w / 2, -.16), (sx * w / 2, .16)]), "edge") for sx in (-1, 1)]; p.panel(p.rect(-w / 2 - .003, -.018, w / 2 + .003, .160, .014), .0026, "canvas", 1., lines=(.0035, .0075), puff=.0030); [(p.web((x, -.075), (x, .06), .025, .0020, tacks=(.006, .100), tone=.9), p.snap(x, -.045)) for x in (-.045, .045)]; p.text("STOCK ROOM 4", 0, .092, .013, tone=.55, alpha=.75); p.dirt(.35)
    p = P["collar"]; p.fill("cordura", .95); p.panel(p.all(.004, .010), .0016, None, None, lines=(.0035, .0070), puff=.0030, big=True); p.dirt(.3)
    p = P["shoulder"]; p.fill("cordura", .96); p.panel(p.all(.004, .030), .0020, None, None, lines=(.0040, .0080), puff=.0050, puff_r=.03, big=True); [p.web((-.085, y), (.085, y), .025, .0016, tacks=(.01, .057, .113, .16)) for y in (-.030, .030)]; p.dirt(.28)
    p = P["tag"]; p.fill("webbing", 1.5); p.stitch(p.all(.003, .002), closed=True); p.text("RACK 12", 0, 0, .014, tone=.05)
    # ---- parachute container and hip pads of the harness
    p = P["chute"]; p.fill("cordura", .95); p.wrinkle(amp=.0007, scale=.09); w, h = .270, .360; [p.seam(H([(sx * w / 2, -.26), (sx * w / 2, .26)]), "edge") for sx in (-1, 1)]; [p.seam(H([(-.22, sy * h / 2), (.22, sy * h / 2)]), "edge") for sy in (-1, 1)]
    flap = lambda Q: p.panel(H(Q), .0024, "cordura", 1., lines=(.0040, .0080), puff=.0030, puff_r=.03); flap([(-w / 2, -.165), (w / 2, -.165), (.020, -.012), (-.020, -.012)]); flap([(-w / 2, .165), (-.020, .012), (.020, .012), (w / 2, .165)]); flap([(-w / 2 + .004, -.150), (-.022, -.014), (-.022, .014), (-w / 2 + .004, .150)]); flap([(w / 2 - .004, -.150), (w / 2 - .004, .150), (.022, .014), (.022, -.014)]); p.panel(p.rect(-.034, -.050, .034, .050, .008), .0034, "cordura", 1.06, lines=(.0035,)); p.panel(p.oval(0, 0, .018, .018), .0024, "gun", 1.); p.panel(p.oval(0, 0, .009, .009), -.002, None, .3, cover=False); p.stroke(H([(0, 0), (.004, -.080), (-.003, -.150)]), .0050, .0030, "elastic", 1.6, soft=1., round_=.03); p.text("PACKED 11-24", .072, -.135, .012, tone=.75, alpha=.8); p.dirt(.3)
    p = P["hip"]; p.fill("cordura", .92); p.panel(p.all(.004, .030), .0020, None, None, lines=(.0040,), puff=.0060, puff_r=.03, big=True); p.web((0, -.10), (0, .10), .044, .0020, tacks=(.02, .10, .18)); p.dirt(.35)
    k.save()


# ================================================================ hard
def hard():
    k = Kit("ga_hard", 2048, mm=.56); P = {}
    def new(n, w, h, **kw): P[n] = k.piece(n, w, h, **kw); return P[n]
    for n, h in (("ribbed", .046), ("rubber", .040), ("plain", .030), ("metal", .020)): new(n, 1, h, tile=True)
    new("helmet", .430, .470, mm=.54); new("bump", .430, .470, mm=.54); new("guard", .300, .230, mm=.45); new("mask", .400, .280, mm=.54); new("filter", .112, .112, mm=.40); new("filter_side", .330, .055); new("valve", .066, .066, mm=.38); new("can", .200, .125, mm=.47); new("can_top", .070, .070, mm=.42); new("lever", .030, .120); new("mag", .115, .110, mm=.42); new("radio", .125, .170); new("radio_top", .070, .045, mm=.42); new("buckle", .062, .050, mm=.40); new("ring", .070, .080, mm=.42); new("hook", .060, .120, mm=.42); new("knee", .190, .220, mm=.59); new("ear", .150, .165); new("rail", .150, .040, mm=.42); new("shroud", .070, .060, mm=.42); new("reel", .100, .100); new("spool", .060, .030); new("box", .130, .110); new("plate", .100, .200); k.layout(); r = np.random.RandomState(4)
    for n, kd in (("ribbed", "rubber"), ("rubber", "rubber"), ("plain", "plastic"), ("metal", "gun")): P[n].fill(kd, 1.2).dirt(.2)
    p = P["ribbed"]; L = p.w / 2; n = int(p.w / .0045); [p.stroke(H([(-L + (i + .5) * 2 * L / n, -.023), (-L + (i + .5) * 2 * L / n, .023)]), .0026, -.0012, soft=.8, tone=.75) for i in range(n)]
    # ---- helmets, seen from above: front edge down (y < 0), distance from the middle = way over the shell
    def shell(p, vents, rails=True):
        p.fill("steel_paint", .98); p.worn(1.15); p.dirt(.18)
        for x in (-1, 1): p.dirt(.45, p.rect(x * .20 - .03, -.23, x * .20 + .03, .23), .05)
        for v in vents: p.panel(H(v), -.0030, None, .35, edge=.0016, cover=False)
        [p.screw(x, y, .0048, "gun", "hex") for x, y in ((-.150, -.070), (.150, -.070), (-.155, .075), (.155, .075))]
    p = P["helmet"]; shell(p, []); p.velcro(p.rect(-.055, .028, .055, .125, .016), .74); [p.velcro(H([(sx * .075, -.050), (sx * .120, -.066), (sx * .130, .045), (sx * .080, .060)]), .74) for sx in (1, -1)]; p.panel(H([(-.040, -.205), (.040, -.205), (.030, -.135), (-.030, -.135)]), .0016, "gun", .9); [p.screw(x, y, .0040, "gun", "cross") for x, y in ((-.026, -.190), (.026, -.190), (0, -.146))]; p.text("07", .0, -.085, .034, tone=.72, alpha=.7); p.stroke(H([(-.05, -.105), (.05, -.105)]), .003, .0002, None, .8, soft=1.)
    p = P["bump"]; o = [[(sx * a, b), (sx * (a + .012), b + .004), (sx * (a + .014), b + e), (sx * (a + .002), b + e - .004)] for sx in (1, -1) for a, b, e in ((.028, -.080, .052), (.028, -.010, .052), (.030, .060, .050), (.074, -.060, .048), (.076, .010, .048))]; shell(p, o); [p.stroke(H([(sx * .056, -.150), (sx * .060, 0), (sx * .054, .150)]), .0100, .0022, None, 1.03, soft=.8, round_=.05) for sx in (1, -1)]; p.panel(H([(-.030, -.200), (.030, -.200), (.024, -.150), (-.024, -.150)]), .0014, "plastic", 1.3); [p.screw(x, -.176, .0036, "gun", "cross") for x in (-.018, .018)]; p.panel(p.rect(-.020, .110, .020, .165, .004), .0010, "velcro", .7)
    # ---- face guard: five flat plates, welded, painted, with slots to breathe; drawn unrolled
    p = P["guard"]; p.fill("steel_paint", 1.); p.worn(1.0); p.dirt(.22)
    for x in (-.052, .052, -.105, .105): p.stroke(H([(x, -.115), (x * .94, .115)]), .0052, .0016, None, .92, soft=.9); [p.stroke(H([(x * (1 - .06 * (t + .5)), t * .23), (x * (1 - .06 * (t + .5)) + .001, t * .23 + .002)]), .0056, -.0007, soft=1.) for t in np.arange(-.48, .48, .022)]
    for sg in (1, -1):
        for b in (.004, -.009, -.022): p.panel(p.rect(sg * .079 - .015, b - .0030, sg * .079 + .015, b + .0030, .0028), -.0040, None, .10, edge=.0010, cover=False)      # three level slots to breathe on each cheek: off to the side and lying, so they never look like teeth
        [p.screw(sg * x, y, .0044, "gun", "hex") for x, y in ((.118, .052), (.118, -.030), (.040, .070), (.040, -.088))]
    p.stroke(H([(-.145, -.036), (.145, -.036)]), .0050, .0015, None, .93, soft=.9); [p.stroke(H([(x, -.0375), (x + .002, -.0345)]), .0050, -.0006, soft=1.) for x in np.arange(-.142, .142, .0052)]; [p.stroke(H([(r.uniform(-.12, .12), a := r.uniform(-.10, .09)), (r.uniform(-.12, .12), a + r.uniform(-.02, .02))]), .0009, -.0003, "steel", .9, soft=1.) for _ in range(9)]; [p.panel(p.oval(x, y, .011, .010), -.0028, "steel", .7, edge=.0040, cover=False) for x, y in ((-.076, .070), (.024, -.004), (.090, -.076))]
    # ---- gas mask: rubber body unrolled around the face, nose in the middle
    p = P["mask"]; p.fill("rubber", 1.55); p.worn(1.); p.stroke(p.all(.010, .06), .0120, .0014, tone=1.3, soft=.6, closed=True)
    for sg in (1, -1): Q = H([(sg * a, b) for a, b in ((.016, .060), (.040, .078), (.074, .074), (.086, .046), (.074, .016), (.042, .006), (.018, .024))]); p.panel(Q, .0040, None, 1.8, edge=.0060, cover=False); p.stroke(H([(sg * .020, -.004), (sg * .060, -.012), (sg * .110, .010), (sg * .150, .040)]), .0060, .0018, tone=1.5, soft=1., round_=.04); p.stroke(H([(sg * .016, -.030), (sg * .040, -.075), (sg * .090, -.100)]), .0060, .0016, tone=1.5, soft=1., round_=.04)
    p.dirt(.25)
    p = P["filter"]; p.fill("plastic", 1.6); p.worn(1.); [p.stroke(p.oval(0, 0, 2 * q, 2 * q, 48), .0030, -.0014, tone=.8, soft=.8, closed=True) for q in (.050, .036)]; p.holes(p.oval(0, 0, .062, .062, 24), .0062, .0017, -.0024); p.panel(p.oval(0, 0, .015, .015), .0016, "plastic", 2.2); [p.stroke(H([(.036 * np.cos(a), .036 * np.sin(a)), (.049 * np.cos(a), .049 * np.sin(a))]), .0028, .0012, soft=.8) for a in np.arange(12) * np.pi / 6]; p.dirt(.25)
    p = P["filter_side"]; p.fill("plastic", 1.6); p.worn(1.); [p.stroke(H([(x, -.0275), (x, .0275)]), .0034, .0014, tone=1.9, soft=.9) for x in np.arange(-.162, .166, .0070)]; p.stroke(H([(-.165, .012), (.165, .012)]), .0140, .0014, "steel_paint", .7, soft=.15); p.text("CLEAN AIR  P-2", .0, .012, .0085, tone=.06); p.text("CLEAN AIR  P-2", .16 - .055, .012, .0085, tone=.06) if False else None; p.dirt(.2)
    p = P["valve"]; p.fill("plastic", 1.5); p.worn(1.); [p.stroke(p.oval(0, 0, 2 * q, 2 * q, 36), .0022, .0010, tone=2., soft=1., closed=True) for q in (.027, .019)]; [p.panel(p.rect(-.016, y - .0013, .016, y + .0013, .001), -.0026, None, .2, edge=.0008, cover=False) for y in np.arange(-.0095, .0100, .0048)]; [p.screw(.0235 * np.cos(a), .0235 * np.sin(a), .0018, "gun", "none") for a in np.arange(6) * np.pi / 3]
    # ---- smoke can
    p = P["can"]; p.fill("steel_paint", .95); p.worn(1.35); [p.stroke(H([(-.10, y), (.10, y)]), .0050, .0014, tone=.9, soft=1.) for y in (.056, .048, -.052, -.057)]; p.stroke(H([(-.10, .033), (.10, .033)]), .0110, .0002, "ink", 9., soft=.05); [(p.text("SMOKE", x, .008, .0150, tone=.9), p.text("GREY  LOT 24", x, -.010, .0070, tone=.9), p.text("STAND CLEAR", x, -.024, .0070, tone=.9)) for x in (-.048, .050)]; p.dirt(.2)
    p = P["can_top"]; p.fill("steel_paint", .8); p.worn(1.3); [p.panel(p.oval(.021 * np.cos(a), .021 * np.sin(a), .0055, .0055, 14), -.003, None, .15, edge=.0008, cover=False) for a in np.arange(4) * np.pi / 2 + .5]; p.panel(p.oval(0, 0, .021, .021), .0030, "gun", 1.); p = P["lever"]; p.fill("steel_paint", 1.1); p.worn(1.5); p.stroke(H([(0, -.055), (0, .055)]), .0070, -.0012, soft=1.)
    # ---- magazines, radio, small things
    p = P["mag"]; p.fill("plastic", 1.35); p.worn(1.2); [p.stroke(H([(x, -.055), (x, .055)]), .0045, -.0012, soft=.6, tone=1.1) for x in (-.022, -.008, .008, .022)]; p.stroke(H([(-.06, .036), (.06, .036)]), .0030, .0010, soft=.8); p.panel(p.rect(-.028, .024, .028, .044, .003), .0014, None, 1.5); p.dirt(.15)
    p = P["radio"]; p.fill("plastic", 1.5); p.worn(1.2); p.holes(p.rect(-.022, .004, .022, .046), .0050, .0014, -.002); p.panel(p.rect(-.022, -.046, .022, -.008, .003), .0010, "plastic", 1.1); p.text("STORE 118", 0, -.026, .0080, tone=.55); [p.panel(p.rect(-.018 + i * .0125, -.062, -.008 + i * .0125, -.054, .0015), .0010, "rubber", 2.) for i in range(3)]; p.panel(p.rect(.032, .000, .040, .040, .002), .0018, "rubber", 2.4)
    p = P["radio_top"]; p.fill("plastic", 1.3); [p.panel(p.oval(x, 0, .013, .013), .0030, "plastic", 1.9) for x in (-.012, .004)]; p.panel(p.oval(.020, 0, .010, .010), .002, "gun", 1.)
    p = P["buckle"]; p.fill("plastic", 1.5); p.worn(1.2); p.panel(p.rect(-.026, -.017, .010, .017, .004), .0018, None, 1.5); p.panel(H([(.010, -.013), (.026, -.010), (.026, .010), (.010, .013)]), .0010, None, 1.4); [p.stroke(H([(x, -.013), (x, .013)]), .0020, -.0012, soft=.8) for x in (-.021, -.016)]; [p.stroke(H([(-.004, sg * .010), (.010, sg * .010)]), .0030, -.0016, None, .6, soft=.6) for sg in (1, -1)]
    P["ring"].fill("gun", 1.6).worn(1.2); P["hook"].fill("steel", .75).worn(1.); p = P["hook"]; p.panel(p.rect(-.028, -.010, -.014, .028, .003), .0012, "gun", 1.4); P["plate"].fill("plastic", 1.4).worn(1.1); p = P["plate"]; [p.stroke(H([(x, -.09), (x, .09)]), .0060, .0016, soft=.8) for x in (-.030, .030)]; [p.screw(x, y, .0040, "gun", "hex") for x, y in ((-.02, .06), (.02, .06), (-.02, -.05), (.02, -.05))]; p.dirt(.2)
    p = P["knee"]; p.fill("plastic", 1.75); p.worn(1.8); p.panel(p.oval(0, 0, .150, .180, 40, 2.6), .0024, None, None, edge=.0060); [p.stroke(H([(-.055, y), (0, y - .012), (.055, y)]), .0080, -.0022, soft=.7, tone=1.4, round_=.02) for y in (-.045, -.015, .015, .045)]; [p.rivet(x, y, .0050) for x, y in ((-.062, .058), (.062, .058), (-.062, -.058), (.062, -.058))]; p.dirt(.4)
    p = P["ear"]; p.fill("plastic", 1.5); p.worn(1.2); p.panel(p.rect(-.032, -.040, .032, .040, .018), .0026, None, 1.7, edge=.004); p.panel(p.rect(-.018, -.026, .018, .020, .008), -.0016, None, 1.2, edge=.003); [p.panel(p.rect(-.010, y - .003, .010, y + .003, .002), .0016, "rubber", 2.2) for y in (.028,)]; p.stroke(p.rect(-.040, -.048, .040, .048, .022), .0060, .0024, "foam", 1.2, soft=.9, closed=True)
    p = P["rail"]; p.fill("plastic", 1.5); p.worn(1.2); p.stroke(H([(-.07, 0), (.07, 0)]), .0100, -.0030, None, .8, soft=.3); [p.panel(p.rect(x - .0030, -.0145, x + .0030, .0145, .001), -.0022, None, .9, edge=.0008, cover=False) for x in np.arange(-.054, .056, .0120)]; [p.screw(x, 0, .0036, "gun", "hex") for x in (-.066, .066)]
    p = P["shroud"]; p.fill("plastic", 1.4); p.worn(1.3); p.panel(p.rect(-.018, -.020, .018, .020, .004), -.0040, None, .7, edge=.0016); p.panel(p.rect(-.010, -.012, .010, .010, .002), .0024, "gun", 1.); [p.screw(x, y, .0034, "gun", "cross") for x, y in ((-.024, .018), (.024, .018), (0, -.025))]
    p = P["reel"]; p.fill("plastic", 1.5); p.worn(1.2); [p.stroke(p.oval(0, 0, 2 * q, 2 * q, 36), .0040, .0016, soft=.8, closed=True) for q in (.020, .034)]; p.screw(0, 0, .006, "gun"); P["spool"].fill("gun", 1.2); p = P["box"]; p.fill("plastic", 1.4); p.worn(1.2); p.panel(p.rect(-.030, -.022, .030, .022, .004), .0014, None, 1.6); [p.panel(p.oval(x, .010, .010, .010), .0020, "rubber", 2.2) for x in (-.014, .014)]; p.text("BASEMENT", 0, -.010, .0070, tone=.6)
    k.save()


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")] or ["soft", "hard"]; [globals()[x]() for x in a]
    if "--cook" in sys.argv: [print(subprocess.run(["build/tools/bfcook", "art/out/tex", "data/tex", f"ga_{x}", "--jobs", "4"], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout[-400:]) for x in a]

"""The guns that came later: five of docs/briefs/second_evening.md, eleven of docs/briefs/more_guns.md. Built like the first ones in guns.py, with parts that only they have.
Whoever listens with closed eyes has to know which one it is. So each has its own place in the spectrum (`color`), its own length, and its own machinery behind the shot."""
import numpy as np
from recipes import register, sound
import guns
import synth as S
from guns import SHAPE, bolt, case_drop, clack, cloth, dry_fire, far, mag_in, mag_out, near_ir, seq, shell_drop, shot, slide, spring, tail
from synth import N, T

MORE = {
    # two for one: a hollow roar out of two short pipes. Bottom, then a hole, then the pipes themselves. No edge, no hiss, and it goes on and on
    "double": dict(ms=1.75, jet=(1.4, .55, 360), bodies=[(46, 1.0, .46), (330, 1.0, .36), (440, .90, .30), (900, .16, .08)], thump=(105, 34, .070, .38, 1.35), crack=(.22, .025), cycle=[], drive=4.0, len=1.30, tail=(-8, 1.45), punch=-6.8, sup=-22, near=(22, .140, .30, 2900), far=(150, 1200), spray=(.05, .30),
                   color=[(25, -5), (40, 0), (63, -1), (100, -9), (160, -10), (250, -2), (400, 0), (630, -5), (1000, -14), (1600, -20), (2500, -24), (4000, -28), (6300, -33), (10000, -40)]),
    # three for two: a wooden clap with sand in it, three times before you can say it. Nothing below, a hole where other pistols crack
    "burst": dict(ms=.34, jet=(.40, .050, 700), bodies=[(480, .90, .070), (640, 1.0, .070), (820, .60, .050), (7800, .60, .045)], thump=(330, 185, .010, .040, .22), crack=(.80, .030), cycle=[(.010, .7, .26, .9), (.027, .9, .30, .9)], drive=2.1, press=2.0, len=.22, tail=(-23, .62), punch=-15.2, sup=-29.4, near=(9, .040, .060, 12000), far=(640, 2200),
                  color=[(63, -38), (100, -27), (160, -15), (250, -7), (400, -1), (630, 0), (1000, -5), (1600, -14), (2500, -18), (4000, -13), (6300, -5), (10000, -3), (16000, -8)]),
    # special order: one round, full crack, clean and long, with a wall behind it. Nothing rattles on it
    "marksman": dict(ms=.52, jet=(.95, .24, 1700), bodies=[(120, .45, .16), (900, .80, .15), (1350, 1.0, .160), (2000, .60, .100)], thump=(165, 74, .024, .13, .60), crack=(1.05, .070), cycle=[(.030, 1.3, .10, 1.2), (.074, 1.5, .12, 1.2)], drive=2.9, press=2.6, len=.90, tail=(-10, 1.35), punch=-8.9, sup=-24.4, near=(16, .095, .18, 9000), far=(420, 2600), slap=(.086, .34),
                     color=[(40, -28), (63, -18), (100, -12), (160, -11), (250, -11), (400, -9), (630, -4.5), (1000, -.5), (1600, 0), (2500, -4), (4000, -10), (6300, -16), (10000, -22), (16000, -30)]),
    # stampede: a pile driver. Boom and blat, a bolt like a drawer full of cutlery, a drum of shells jumping behind it
    "autoshotgun": dict(ms=.95, jet=(1.1, .17, 1500), bodies=[(62, 1.0, .20), (110, .50, .12), (1300, 1.0, .120), (1850, .75, .090)], thump=(150, 48, .026, .17, 1.15), crack=(.60, .050), cycle=[(.030, 2.3, .34, .9), (.092, 2.7, .42, .9)], drive=3.6, press=3.2, len=.60, tail=(-13, 1.05), punch=-8.3, sup=-23.4, near=(17, .085, .13, 7000), far=(210, 1700), spray=(.24, .20), rattle=(6, .9, .10),
                        color=[(31, -8), (50, 0), (80, -1), (125, -7), (200, -13), (315, -14), (500, -11), (800, -5), (1250, -.5), (2000, -1), (3150, -7), (5000, -14), (8000, -20), (12500, -28)]),
    # restocking fee: a punch in the chest. Fat and dry, a hole in the middle, one hard click on top, over at once. A heavy slide behind it
    "heavypistol": dict(ms=.80, jet=(.45, .080, 500), bodies=[(125, 1.0, .14), (170, 1.0, .13), (240, .60, .10), (3300, .45, .030)], thump=(215, 104, .018, .13, 1.30), crack=(.75, .022), cycle=[(.021, 1.3, .24, 1.0), (.060, 1.6, .32, .9)], drive=3.1, press=2.4, len=.42, tail=(-15, .95), punch=-10.4, sup=-25, near=(13, .070, .11, 7500), far=(300, 1900),
                        color=[(40, -20), (63, -8), (100, -1), (160, 0), (250, -4), (400, -12), (630, -17), (1000, -18), (1600, -15), (2500, -11), (4000, -10), (6300, -14), (10000, -20), (16000, -28)]),
    # carry out: a flat clap with a short thud under it, and gone. Nothing between the two
    "carbine": dict(ms=.36, jet=(.60, .065, 2100), bodies=[(190, 1.0, .080), (1900, 1.0, .060), (2500, .50, .045)], thump=(240, 140, .012, .050, .60), crack=(.70, .030), cycle=[(.013, .7, .16, 1.0), (.036, .9, .20, 1.0)], drive=2.6, press=2.2, len=.27, tail=(-19, .75), punch=-12.3, sup=-27.0, near=(9, .038, .055, 9000), far=(560, 2700),
                    color=[(63, -26), (100, -12), (160, -1), (250, -2), (400, -12), (630, -16), (1000, -9), (1600, -1), (2500, 0), (4000, -7), (6300, -12), (10000, -17), (16000, -25)]),
    # overstock: a chatter. Hollow box in the middle, a loose belt jingling on top, nothing between them and nothing below
    "lightmg": dict(ms=.38, jet=(.50, .060, 800), bodies=[(520, .80, .075), (680, 1.0, .085), (4900, .90, .055), (5900, .60, .045)], thump=(210, 135, .013, .050, .36), crack=(1.1, .036), cycle=[(.013, 1.1, .30, 1.5), (.038, 1.3, .36, 1.4)], drive=2.6, press=2.4, len=.30, tail=(-18, .85), punch=-11.9, sup=-26.6, near=(11, .055, .075, 9500), far=(460, 2300), rattle=(10, .42, .13), ring=[(4650, .085, .10)],
                    color=[(63, -30), (100, -19), (160, -13), (250, -11), (400, -4), (630, 0), (1000, -5), (1600, -14), (2500, -11), (4000, -1.5), (6300, -2), (10000, -9), (16000, -17)]),
    # old stock: grandfather's rifle. A round, soft boom, and the powder goes on crackling in the smoke
    "lever": dict(ms=1.35, jet=(1.0, .36, 330), bodies=[(110, .80, .26), (200, 1.0, .26), (330, .90, .20), (700, .35, .09)], thump=(150, 62, .045, .24, .95), crack=(.28, .030), cycle=[], drive=2.6, press=2.2, len=.95, tail=(-10, 1.25), punch=-9.4, sup=-24, near=(16, .110, .22, 3400), far=(210, 1300), crackle=(.055, 90, .70),
                  color=[(40, -13), (63, -6), (100, -2), (160, 0), (250, 0), (400, -3), (630, -9), (1000, -15), (1600, -20), (2500, -22), (4000, -23), (6300, -26), (10000, -32)]),
    # final sale: the building coughs. Pressure first, then a tearing edge, then the hall falls over
    "heavysniper": dict(ms=1.75, jet=(1.6, .70, 1900), bodies=[(38, 1.0, .60), (75, .90, .46), (520, .60, .30), (4600, 1.0, .26)], thump=(130, 30, .070, .46, 1.35), crack=(2.2, .30), cycle=[(.034, 2.9, .10, .8)], drive=4.6, press=3.4, len=1.70, tail=(-5.5, 1.85), punch=-6.0, sup=-21, near=(24, .150, .36, 13000), far=(120, 2600), slap=(.150, .60), brake=(.42, .34, 3400),
                        color=[(20, -7), (31, 0), (50, 0), (80, -3), (125, -8), (200, -11), (315, -10), (500, -7.5), (800, -7.5), (1250, -7), (2000, -5), (3150, -2.5), (5000, -1.5), (8000, -4), (12500, -9)]),
    # self checkout: a stapler in the next room
    "quietpistol": dict(ms=.40, jet=(.25, .040, 700), bodies=[(230, .60, .060), (520, .50, .050)], thump=(170, 88, .014, .060, .60), crack=(.10, .010), cycle=[(.014, .75, .75, .6), (.038, .95, .95, .6)], drive=1.4, press=1.8, len=.24, tail=(-28, .60), punch=-28.6, sup=-28.6, near=(6, .030, .045, 6000), far=(300, 900),
                        color=[(63, -14), (100, -5), (160, 0), (250, -1), (400, -4), (630, -7), (1000, -9), (1600, -9), (2500, -7), (4000, -9), (6300, -14), (10000, -21), (16000, -30)]),
    # family size: tock, tock, tock. A hammer on a barrel, with sixty rounds rolling in the drum
    "drumsmg": dict(ms=.62, jet=(.35, .070, 380), bodies=[(260, .90, .10), (340, 1.0, .110), (420, .50, .070)], thump=(230, 118, .016, .085, .70), crack=(.16, .012), cycle=[(.017, 2.2, .10, .3), (.047, 2.6, .12, .3)], drive=2.6, press=2.5, len=.36, tail=(-20, .75), punch=-12.9, sup=-27.4, near=(11, .058, .085, 2600), far=(290, 1300), rattle=(12, .26, .17),
                    color=[(40, -32), (63, -20), (100, -8), (160, -3), (250, 0), (400, -1), (630, -14), (1000, -24), (1600, -24), (2500, -16), (4000, -11), (6300, -13), (10000, -22)]),
    # triple points: a needle. Three hisses with a small hard knock in them
    "burstrifle": dict(ms=.30, jet=(.85, .090, 5600), bodies=[(240, .85, .085), (5400, 1.0, .070), (7600, .60, .045)], thump=(260, 150, .013, .055, .55), crack=(1.9, .060), cycle=[(.014, .6, .10, 1.6), (.040, .8, .12, 1.6)], drive=2.7, press=2.4, len=.36, tail=(-17, .90), punch=-11.6, sup=-26.2, near=(12, .055, .085, 15000), far=(620, 4200),
                       color=[(63, -24), (100, -13), (160, -5), (250, -3), (400, -9), (630, -14), (1000, -13), (1600, -8), (2500, -3.5), (4000, -.5), (6300, 0), (10000, -2), (16000, -8)]),
    # seasonal item: one honest shot over a field. Broad and round, no show, and the echo comes back late
    "hunting": dict(ms=.85, jet=(.80, .20, 480), bodies=[(170, .80, .18), (330, 1.0, .18), (520, 1.0, .16), (1100, .30, .07)], thump=(160, 72, .028, .16, .75), crack=(.50, .040), cycle=[], drive=2.4, press=2.2, len=1.05, tail=(-8.5, 1.55), punch=-8.8, sup=-24.2, near=(16, .100, .20, 5200), far=(330, 1900), slap=(.190, .30),
                    color=[(40, -18), (63, -9), (100, -5), (160, -4), (250, -1), (400, 0), (630, -1.5), (1000, -7), (1600, -12), (2500, -14), (4000, -15), (6300, -19), (10000, -25), (16000, -33)]),
    # next day: hard, tearing, impatient. The brake slaps both your ears, the action is already back
    "semisniper": dict(ms=.56, jet=(1.1, .26, 3600), bodies=[(92, .90, .22), (1700, .50, .10), (3800, 1.0, .150), (6000, .60, .09)], thump=(170, 56, .030, .20, 1.0), crack=(2.2, .130), cycle=[(.032, 2.4, .20, 1.3), (.082, 2.8, .28, 1.2)], drive=3.8, press=3.2, len=.78, tail=(-11, 1.30), punch=-7.7, sup=-23, near=(18, .095, .19, 14000), far=(330, 3800), brake=(.40, .20, 5200),
                       color=[(31, -14), (50, -5), (80, -1), (125, -3), (200, -10), (315, -14), (500, -13), (800, -9), (1250, -5.5), (2000, -2.5), (3150, 0), (5000, 0), (8000, -2.5), (12500, -7)]),
    # wholesale: a hammer mill. Slow, low, a hole, and then the whole receiver rings like an anvil long after the shot
    "heavymg": dict(ms=1.15, jet=(.75, .130, 620), bodies=[(54, 1.0, .20), (820, 1.0, .13), (1010, .70, .11)], thump=(135, 42, .030, .19, 1.30), crack=(.40, .034), cycle=[(.026, 2.7, .34, 1.7), (.078, 3.0, .44, 1.6)], drive=3.7, press=3.2, len=.62, tail=(-12.5, 1.10), punch=-8.3, sup=-24, near=(16, .080, .13, 5200), far=(190, 1500), rattle=(8, 1.0, .10), ring=[(806, .150, .34), (1262, .125, .30), (2010, .080, .24), (2870, .050, .18)],
                    color=[(31, -6), (50, 0), (80, -2), (125, -10), (200, -17), (315, -17), (500, -9), (800, 0), (1250, -5), (2000, -13), (3150, -17), (5000, -20), (8000, -25), (12500, -32)]),
    # spin cycle: only its very first round is heard alone, everything after that is minigun_roar_loop
    "minigun": dict(ms=.33, jet=(.60, .045, 3200), bodies=[(168, .80, .060), (1650, 1.0, .040), (2900, .60, .030)], thump=(230, 112, .010, .045, .55), crack=(.90, .026), cycle=[(.012, .7, .12, 1.0)], drive=2.4, press=2.2, len=.20, tail=(-19, .80), punch=-12.4, sup=-27, near=(10, .045, .060, 11000), far=(420, 3000),
                    color=[(63, -20), (100, -7), (160, -1), (250, -5), (400, -9), (630, -8), (1000, -4), (1600, 0), (2500, 0), (4000, -3), (6300, -7), (10000, -13), (16000, -21)]),
}
guns.GUNS.update(MORE)
guns.DRY.update({"double": (1.1, .9), "heavypistol": (1.0, .9), "autoshotgun": (1.4, .7), "lever": (1.0, 1.1), "heavysniper": (1.5, 1.0), "semisniper": (1.1, .9), "heavymg": (2.0, .7), "lightmg": (1.3, .7), "quietpistol": (.6, .4), "drumsmg": (.9, .5), "marksman": (.8, 1.0), "hunting": (.8, 1.1)})
SHAPE.update({"burst": (.95, .5, 1.0), "marksman": (1.1, .15, 1.2), "autoshotgun": (2.1, .35, 2.0), "heavypistol": (1.0, .15, 1.4), "carbine": (1.0, .45, 1.0), "lightmg": (1.7, .4, 1.5), "heavysniper": (2.2, .1, 2.4), "quietpistol": (.75, .6, .7), "drumsmg": (1.8, .2, 1.15), "burstrifle": (1.05, .4, 1.1), "hunting": (.7, .1, 1.0), "semisniper": (1.6, .1, 1.7)})


# ------------------------------------------------------------------ handling that is different
def links(r, t0, t1, count, size=.45, level=.20):
    return [(t0 + (t1 - t0) * (k + .3 * r.random()) / count, clack(r, size * r.uniform(.8, 1.2), 1.2, 1.2, .2, .09), level * r.uniform(.6, 1.3)) for k in range(count)]


def tub(r, size, level_hz=170):
    """A plastic tub full of brass, set down or knocked: hollow, soft, with a rattle inside."""
    n = N(.30); f = np.array([1, 1.52, 2.24, 2.71, 3.6, 4.8]) * level_hz * (1 + .03 * r.standard_normal(6)); x = S.contact(S.modal(n, f, [.10, .08, .06, .05, .03, .02], [1, .8, .7, .5, .35, .2], r.uniform(0, 6, 6)), .9); x = x / np.abs(x).max() * .9; S.add(x, clack(r, size, .1, .5, 1.4, .2, 1.0), 0, .6)
    for _ in range(6):
        S.add(x, clack(r, r.uniform(.3, .5), 1.1, 1.1, .1, .08), r.uniform(.01, .12), .12)
    return S.norm(x, 1)


def bell(r, hz=2310, sec=.9):
    """The bell of a service desk, under the heel of a hand."""
    n = N(sec); return S.norm(S.contact(S.modal(n, np.array([1, 1.004, 2.76, 2.78, 5.40]) * hz, np.array([.95, .9, .5, .48, .22]) * sec, [1, .7, .45, .3, .2], r.uniform(0, 6, 5)), .10), 1)


def double_out(r, v):                                                                               # the lever, the barrels fall open, two hulls jump out
    return seq(r, 1.35, [(.030, clack(r, .8, .9, 1.1, .4, .12), .60), (.110, slide(r, .125, 500, 3600, "in", 40), .36), (.244, clack(r, 2.3, .8, .8, 1.4, .30, .1), 1.0), (.256, clack(r, .8, 1.1, 1.1, .4), .35), (.285, slide(r, .050, 900, 5200, "out", 70), .30), (.300, clack(r, .55, .2, .8, .6, .10, 1.0), .42), (.318, clack(r, .55, .2, .85, .6, .10, 1.0), .38), (.84, shell_drop(r), .24), (.93, shell_drop(r), .20)], .16, .08)


def double_in(r, v):                                                                                # both at once out of one hand, never quite together: t-tock
    d = .021 * r.uniform(.8, 1.3); return seq(r, .34, [(0, slide(r, .022, 900, 5600, "in", 80), .34), (.012, clack(r, 1.0, .35, .8, 1.0, .15, .7), .90), (.012 + d, clack(r, .85, .4, .9, .8, .14, .7), .70), (.030 + d, clack(r, .5, 1.1, 1.2, .2, .08), .26)], .15, .08)


def double_bolt(r, v):                                                                              # closed with a jerk of the wrist: the best sound this gun has
    return seq(r, .55, [(0, slide(r, .044, 500, 4000, "in", 40), .30), (.042, clack(r, 2.5, .9, 1.0, 1.5, .34), 1.0), (.054, clack(r, 1.0, 1.1, 1.15, .4), .55), (.088, clack(r, .5, .8, 1.2, .2, .08), .25)], .18, .05)


def lever_out(r, v):                                                                                # a cartridge out of its loop on the stock
    return seq(r, .34, [(0, slide(r, .06, 700, 3800, "out", 60), .40), (.055, clack(r, .45, 1.1, 1.1, .2, .09), .45)], .12, .16)


def lever_in(r, v):                                                                                 # past the gate: click, spring, click
    return seq(r, .34, [(0, clack(r, .5, 1.1, 1.1, .3, .10), .55), (.018, slide(r, .050, 1000, 6000, "in", 60), .32), (.066, clack(r, .85, .9, 1.0, .7, .13), .85), (.075, spring(r, 1350, .16, .07), .07), (.092, clack(r, .45, 1.1, 1.2, .2, .08), .40)], .14, .05)


def lever_bolt(r, v):                                                                               # down and up, one movement: it has to sound like a hinge that likes its work
    return seq(r, .74, [(0, clack(r, .9, 1.0, 1.0, .6, .14), .70), (.018, slide(r, .070, 900, 6200, "in", 50), .36), (.088, clack(r, 1.45, 1.1, 1.0, 1.0, .22), .90), (.098, clack(r, .6, 1.0, 1.2, .3, .10), .35), (.185, slide(r, .065, 900, 6400, "in", 50), .36), (.250, clack(r, 1.7, 1.0, 1.0, 1.25, .25), 1.0), (.262, clack(r, .8, 1.1, 1.15, .4, .12), .50), (.40, case_drop(r, 1.3), .15)], .17, .05)


def heavysniper_bolt(r, v):                                                                         # a gavel for a handle, eleven centimetres of travel
    return seq(r, 1.15, [(0, clack(r, 1.7, .9, .8, 1.1, .26), .80), (.09, slide(r, .15, 600, 5200, "in", 34), .42), (.235, clack(r, 2.5, 1.0, .8, 1.4, .36), .95), (.43, slide(r, .16, 600, 5200, "in", 34), .42), (.588, clack(r, 2.2, .8, .85, 1.3, .30), .90), (.675, clack(r, 1.9, 1.0, .9, 1.3, .30), 1.0), (.56, case_drop(r, 2.4), .22)], .18, .06)


def hunting_bolt(r, v):                                                                             # a glass ball for a handle, and little lamps along the barrel that tinkle
    x = [(0, clack(r, .8, 1.1, 1.1, .6), .70), (.065, slide(r, .085, 1300, 7500, "in", 55), .34), (.150, clack(r, 1.2, 1.1, 1.0, .8, .22), .85), (.285, slide(r, .090, 1300, 7500, "in", 55), .34), (.375, clack(r, 1.0, .9, 1.05, .8, .2), .75), (.430, clack(r, .9, 1.0, 1.1, .8, .2), .95), (.33, case_drop(r, 1.5), .14)]
    for _ in range(6):
        n = N(.12); f = r.uniform(3800, 6400); x.append((r.choice([0, .15, .375, .43]) + .02 * r.random(), S.modal(n, [f, f * 2.31], [.09, .04], [1, .4]), .035 * r.uniform(.4, 1)))
    return seq(r, .74, x)


def heavypistol_in(r, v):                                                                           # home with the palm, and the floor of the magazine is a desk bell
    n = N(1.05); y = np.zeros(n); x = mag_in(r, "heavypistol"); y[:len(x)] = x[:n]; S.add(y, bell(r) * np.abs(x).max(), .058, .17); return S.trim(y)


def quiet_out(r, v):                                                                                # the receipt that hangs out of it rustles
    x = mag_out(r, "quietpistol"); y = np.zeros(max(len(x), N(.5))); y[:len(x)] = x; S.add(y, cloth(r, .28, 1.0, 2600, 11000) * np.abs(x).max(), .05, .55); return y


def minigun_out(r, v):                                                                              # the hook, the tub comes out of its cuff, he throws it away, it lands
    return seq(r, 1.75, [(0.028, clack(r, 1.1, .3, .9, .8, .16, .9), .62), (.10, slide(r, .25, 260, 2400, "in", 24), .45), (.364, tub(r, 2.0), .80), (1.13, tub(r, 2.1, 132), 1.0), (1.29, tub(r, 1.4, 150), .42), (1.40, tub(r, 1.2, 158), .20)] + links(r, .30, .62, 8, .45, .14), .16, .06)


def minigun_in(r, v):                                                                               # a full one, it is heavy: it finds the edge, slides, and is home after .54 s
    return seq(r, 1.25, [(0, tub(r, 1.7, 150), .45), (.25, slide(r, .29, 260, 2600, "in", 24), .50), (.540, tub(r, 2.7, 136), 1.0), (.552, clack(r, 1.4, .7, .9, .9), .70)] + links(r, .60, .98, 11, .45, .16), .16, .06)


def minigun_bolt(r, v):                                                                             # START
    n = N(.16); t = T(n); e = np.clip(np.minimum(t / .004, (.13 - t) / .010), 0, 1); beep = S.tone(np.full(n, 1318.5)) * e * .8 + S.tone(np.full(n, 2637.0)) * e * .2
    return seq(r, .42, [(0, clack(r, .55, .5, 1.1, .4, .09, .6), .60), (.016, beep, .30), (.075, clack(r, 1.6, .4, .7, 1.3, .2), .50)], .16, .02)


@sound("minigun_slap", "guns_more", variants=3, punch=-23.5, pitch=.03, vary_db=.8, prio=150)
def minigun_slap(r, v):
    """The flat hand on the lid. It has never needed that."""
    n = N(.05); hand = S.bp(S.white(n, r), 260, 2600, 1) * S.fall(n, .022); return seq(r, .34, [(0, tub(r, 1.7, 205), .85), (0, S.norm(hand, 1), .55)], .18, .03)


# ------------------------------------------------------------------ spin cycle: forty rounds a second are one sound
MOTOR = 392.0                                                                                       # the motor of a washing machine at full speed. Far below the whine of the attack helicopter (1290 Hz): that one means run


def twice(x):
    return np.concatenate([x, x])


@sound("minigun_motor_loop", "guns_more", lufs=-19.5, prio=205, loop=True)
def minigun_motor_loop(r, v):
    """Full speed; the game turns it down to a quarter while the barrels start and stop. A brush motor, a belt with one bad spot, a drum that is not quite round."""
    n = N(2.0); t = T(n); hz = lambda f: round(f * 2.0) / 2.0; w = S.loop_noise_curve(n, r, 7) * .0022; w -= w.mean(); ph = S.TAU * np.cumsum(hz(MOTOR) * (1 + w)) / S.SR
    x = np.tanh(1.7 * (np.sin(ph) * .8 + .62 * np.sin(2 * ph + .7) + .40 * np.sin(3 * ph + 2.1) + .24 * np.sin(5 * ph + 1))) * .42 * (1 + .22 * np.sin(S.TAU * hz(40) * t) + .16 * np.sin(S.TAU * hz(6.5) * t + 1))
    brush = S.loop_blend(S.shaped(n + N(.5), r, [(700, -22), (1800, -5), (3400, 0), (6500, -6), (13000, -20)]), n, .5) * (.55 + .45 * np.sin(ph * .5) ** 2); drum = S.loop_blend(S.shaped(n + N(.5), r, [(35, -7), (70, 0), (140, -3), (320, -14), (900, -34)]), n, .5) * (1 + .55 * np.sin(S.TAU * hz(6.5) * t))
    flap = np.zeros(n + N(.4))
    for k in range(13):
        S.add(flap, clack(r, .8, .15, .6, 1.2, .10, 1.0), k / 6.5 + .003 * r.standard_normal() + .01, r.uniform(.7, 1.0))
    x = x / np.abs(x).max() * .55 + brush / np.abs(brush).max() * .20 + drum / np.abs(drum).max() * .62 + S.fold(flap, n) * .13; return S.hp(twice(S.sat(twice(x) / np.abs(x).max(), 1.3)[n:]), 32)[n:]


def buzz_round(r):
    """One of the forty, out of a barrel right in front of you: small, hard, bright."""
    n = N(.12); t = T(n); ms = .33 * r.uniform(.93, 1.07); edge = S.blast(n, ms, .0003) - .40 * S.blast(n, ms * 1.7, .0003 + ms * .0031); jet = S.shaped(n, r, [(80, -20), (500, -7), (1500, -1), (3400, 0), (8000, -6), (16000, -18)]) * S.fall(n, .036, .0003) * np.minimum(1, t / .0004); body = np.zeros(n)
    for hz, a, t60 in ((168, .85, .050), (640, .55, .034), (1650, .95, .030), (2900, .70, .022)):
        z = S.svf(S.white(n, r) * S.fall(n, t60), hz * r.uniform(.96, 1.04), 1.2, "bp"); body += z / (np.abs(z).max() + 1e-9) * a
    th = S.tone(104 + 130 * np.exp(-t / .009)) * S.fall(n, .042) * np.minimum(1, t / .0009); return (edge * 1.5 + jet * .65 + body * .8 + th * .55) * r.uniform(.86, 1.1)


def buzz(r, n, count):
    x = np.zeros(n + N(.4)); [S.add(x, buzz_round(r), k / 40.0 + abs(.0006 * r.standard_normal())) for k in range(count)]; return x


BUZZ = [(31, -19), (50, -9), (80, -3), (125, -.5), (200, -1.5), (315, -6), (500, -7.5), (800, -5), (1250, -2), (2000, 0), (3150, -.5), (5000, -4), (8000, -9.5), (12500, -17)]


@sound("minigun_roar_loop", "guns_more", lufs=-11.6, prio=226, loop=True)
def minigun_roar_loop(r, v):
    """A zip as long as the store, pulled open in your hands."""
    n = N(2.0); x = S.fold(buzz(r, n, 80), n); y = S.conv(twice(x), near_ir(r, 13, .07, .10, 12000)).mean(1)[n:2 * n]; hall = S.conv(twice(x), S.hall(5, 2.0, seed="buzz")).mean(1)[n:2 * n]
    y = y / np.abs(y).max() + hall / np.abs(hall).max() * .13; y = S.match(twice(y), BUZZ, 9)[n:]; y = S.sat(twice(y) / np.abs(y).max(), 2.2, .03)[n:]; y = S.compress(twice(y), -12, 2.0, .005, .09)[n:]; return S.hp(twice(y), 34)[n:]


@sound("minigun_start", "guns_more", variants=2, punch=-25, pitch=.02, vary_db=.4, prio=180)
def minigun_start(r, v):
    """The relay, the drum gives a jerk, the belt complains once."""
    n = N(.09); u = np.linspace(0, 1, n); chirp = np.tanh(2.2 * S.tone(780 + 560 * u ** .6 + 26 * S.smooth_noise(n, r, 60))) * np.sin(np.pi * u) ** .8
    return seq(r, .42, [(0, clack(r, .55, .7, 1.2, .5, .10, .3), .80), (.022, tub(r, 1.9, 118), .85), (.050, S.hp(chirp, 500), .16), (.10, clack(r, .9, .3, .7, 1.1, .14, .8), .35)], .16, .02)


@sound("minigun_stop", "guns_more", variants=2, punch=-19, pitch=.015, vary_db=.4, prio=196)
def minigun_stop(r, v):
    """The hall gives the noise back, and the brass that is still in the air comes down."""
    n = N(2.1); t = T(n); d = buzz(r, N(.28), 10); h = S.conv(d, S.hall(6, 2.3, (2.5, 2.4, 2.1, 1.7, 1.2, .75, .4, .25), direct=0.0, seed="buzzstop")).mean(1); k = N(.22); h = h[k:k + n]; h = np.pad(h, (0, max(0, n - len(h)))); h = S.compress(S.lp(h / np.abs(h).max(), 4200, 1), -16, 2.2, .004, .1) * np.exp(-t / .6)
    brass = S.grains(n, r, lambda u: 34 * max(0.0, 1 - u) ** 1.6 + 1.5 * (u < .9), lambda q: case_drop(q, q.uniform(1.1, 1.6)), .02, 1.25); return S.fades(S.hp(h / np.abs(h).max() * .85 + brass / np.abs(brass).max() * .42, 70), .008, .35)


OUT = {"double": double_out, "lever": lever_out, "quietpistol": quiet_out, "minigun": minigun_out, "heavymg": lambda r, v: mag_out(r, "lmg")}
IN = {"double": double_in, "lever": lever_in, "heavypistol": heavypistol_in, "minigun": minigun_in, "heavymg": lambda r, v: mag_in(r, "lmg")}
BOLT = {"double": double_bolt, "lever": lever_bolt, "heavysniper": heavysniper_bolt, "hunting": hunting_bolt, "minigun": minigun_bolt, "heavymg": lambda r, v: bolt(r, "heavymg")}
SHAPE["heavymg"] = (2.4, .1, 2.6)


# ------------------------------------------------------------------ the shots
AUTO = {"burst", "carbine", "lightmg", "drumsmg", "burstrifle", "heavymg", "autoshotgun", "minigun"}; QUIET = {"burst", "marksman", "carbine", "lightmg", "drumsmg", "burstrifle", "hunting"}         # who may have a silencer
HEAVY = {"minigun", "double", "autoshotgun", "heavysniper", "semisniper", "heavymg", "lightmg", "lever"}
for g, p in MORE.items():
    auto = g in AUTO; register(f"{g}_fire", lambda r, v, g=g: shot(r, g, g == "quietpistol"), "guns_more", variants=5 if auto else 4, punch=p["punch"], pitch=.012, vary_db=.4, prio=170 if g == "quietpistol" else 190)
    if g in QUIET:
        register(f"{g}_fire_sup", lambda r, v, g=g: shot(r, g, True), "guns_more", variants=4 if auto else 3, punch=p["sup"], pitch=.015, vary_db=.5, prio=170)
    register(f"{g}_tail", lambda r, v, g=g: tail(r, g), "guns_more", variants=2, punch=p["punch"] + p["tail"][0], pitch=.02, vary_db=.5, prio=120, half=True)
    register(f"{g}_far", lambda r, v, g=g: far(r, g), "guns_more", variants=3, punch=p["punch"] - 1.0, pitch=.03, vary_db=.8, prio=150, half=True)
for g in MORE:
    heavy = g in HEAVY; register(f"{g}_dry", lambda r, v, g=g: dry_fire(r, g), "guns_more", variants=2, punch=-31, pitch=.03, pcm=True, prio=150)
    register(f"{g}_mag_out", OUT.get(g, lambda r, v, g=g: mag_out(r, g)), "guns_more", variants=2, punch=-26 if heavy else -27.5, pitch=.03, vary_db=.5, prio=150)
    register(f"{g}_mag_in", IN.get(g, lambda r, v, g=g: mag_in(r, g)), "guns_more", variants=4 if g == "lever" else 2, punch=-24 if heavy else -25, pitch=.03, vary_db=.5, prio=150)
    register(f"{g}_bolt", BOLT.get(g, lambda r, v, g=g: bolt(r, g)), "guns_more", variants=3 if g in ("lever", "hunting", "heavysniper") else 2, punch=-22.5 if heavy else -24, pitch=.025, vary_db=.5, prio=150)

"""Lamps and their light: lit panels sunk into the ceiling of the hall, small caged lamps under the belly, hall lamps in the hangar, floodlights on the south front, the fire in the bells, red lamps and green signs that never go out.
Light is one color per group; strength = brightness on a surface straight in front times its distance squared, as in the store (a hall lamp there: 58)."""
from base import *
from forms import *
import layout, kit_concrete
C = layout.C; WARM, EMBER, WHITE = (1.0, .64, .355), (1.0, .55, .27), (1.0, .88, .74)
COLORS = {SKY: (.62, .74, 1.0), RED: (1.0, .10, .05), ALWAYS: (1.0, .72, .42), SUN: (1.0, .52, .22), OUT: (1.0, .44, .13)}
COFFER, CAGE, BAY, FLOOD, BELL, SMALL, SLIT = 460, 62, 62, 170, 60, 14, 6.0; SUN_SIDE, SUN_HIGH = 10.4, 6.0
LIGHT_BOX = ((-50.5, -13.0, -39.0), (50.5, 13.0, 61.0))          # where the light is measured in the air, every meter and a half
def colors(s): s.colors |= COLORS | {s.group(a): {"warm": WARM, "ember": EMBER, "white": WHITE}[C.AREAS[a][3]] for a in layout.AREAS}
def cage(m):
    m.tube((0, 0, 0), (0, .55, 0), .022, "car_steel", 8); m.tube((0, -.02, 0), (0, .06, 0), .10, "car_steel", 12, r1=.05, caps="0")
    with m.at(0, -.16, 0): m.sphere(.115, "car_lamp", 12)
    with m.lod(0): [m.pipe([(.12 * math.cos(a), -.02, .12 * math.sin(a)), (.155 * math.cos(a), -.14, .155 * math.sin(a)), (.12 * math.cos(a), -.28, .12 * math.sin(a)), (0, -.33, 0)], .006, "car_steel", 5) for a in np.arange(6) * math.tau / 6]; ringtube(m, 0, -.14, 0, .155, .006, "car_steel", 18, 5)
def bay(m): m.lathe([(.32, 0), (.30, .10), (.12, .26), (.05, .34)], "car_steel", 20); m.tube((0, .3, 0), (0, .80, 0), .02, "car_steel", 6); t = np.arange(21) * math.tau / 20; m.faces(np.array([[(0, .015, 0), (.30 * math.cos(p), .015, .30 * math.sin(p)), (.30 * math.cos(q), .015, .30 * math.sin(q))] for p, q in zip(t, t[1:])]), "car_lamp_w")
def flood(m): m.box(-.62, .62, -.16, .16, -.02, .12, "car_steel", bevel=.01); m.quad((-.57, -.13, .125), (.57, -.13, .125), (.57, .13, .125), (-.57, .13, .125), "car_lamp_w"); [m.box(x - .03, x + .03, -.05, .05, -.35, 0, "car_steel") for x in (-.4, .4)]
def rim(m): m.box(-.28, .28, -.07, .07, -.02, .05, "car_steel", bevel=.01); m.quad((-.25, -.045, .052), (.25, -.045, .052), (.25, .045, .052), (-.25, .045, .052), "car_lamp")
def mast(m): m.box(-.30, .30, 0, .04, -.30, .30, "car_steel", bevel=.01); m.tube((0, .04, 0), (0, 1.15, 0), .045, "car_steel", 10); m.box(-.5, .5, 1.12, 1.19, -.03, .03, "car_steel")
def deck(s):
    """The open deck at night: small lamps in the parapet every few meters, and four floodlights on containers and concrete towers that light its southern half from the middle and from the stern."""
    g = s.group("landing"); n = 0
    for x0, z0, x1, z1, y in s.parapets:
        L = math.dist((x0, z0), (x1, z1)); k = round(L / 6.4) if L > 2.5 else 0
        if y != C.UP or max(z0, z1) < 14.6: continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L; nx, nz = (-dz, dx) if layout.floor_below((x0 + x1) / 2 - dz * .6, (z0 + z1) / 2 + dx * .6, C.UP) else (dz, -dx); a = math.degrees(math.atan2(nx, nz))
        for i in range(k): f = (i + .5) / k * L; x, z = x0 + dx * f + nx * .15, z0 + dz * f + nz * .15; n += 1; s.piece("car_lamp_rim", x, .56, z, yaw=a, group=g, flags=NO_SHADOW_BAKE); s.lamp("spot", g, (x + nx * .12, .58, z + nz * .12), 15, 13, dir=(nx, .12, nz), size=(.5, .1), cone=(50, 86))
    for x, y, z, tx, tz in ((-4.0, 2.6, 35.6, -13, 41), (6.8, 2.6, 31.6, 19, 40), (-15.7, 2.3, 39.6, -4, 28), (15.7, 2.3, 39.8, 5, 28), (-25.0, 2.6, 23.2, -19, 34), (26.4, 2.6, 24.4, 20, 34)):
        d = math.hypot(tx - x, tz - z); ux, uz = (tx - x) / d, (tz - z) / d; a = math.degrees(math.atan2(ux, uz)); s.piece("car_lamp_mast", x, y, z, yaw=a, group=g, flags=NO_SHADOW_BAKE); s.piece("car_lamp_flood", x, y + 1.36, z, yaw=a, group=g, flags=NO_SHADOW_BAKE); s.lamp("spot", g, (x + ux * .2, y + 1.36, z + uz * .2), 120, 28, dir=(ux, -.24, uz), size=(.9, .3), cone=(42, 80))
    for x, z, a in C.LIGHTERS.values(): s.lamp("sphere", g, (x + .6, 3.0, z - .5), 9, 9, size=(.4, .4))
def red(m):
    """A lamp for emergencies on a wall that lies behind it (+z)."""
    m.box(-.09, .09, -.11, .11, .06, .14, "car_steel", bevel=.01)
    with m.at(0, 0, .04): m.sphere(.075, "car_red", 12)
def wall_side(x, z, y):
    """The angle of a lamp that hangs on the nearest wall, and how far that is."""
    best = (9.0, 0.0)
    for what, bx, bz, w, d, a, y0, y1 in C.solids():
        if not y0 < y + 2.7 < y1 or what in ("shop", "vending"): continue
        u, v = turn(x - bx, z - bz, -a); du, dv = max(abs(u) - w / 2, 0), max(abs(v) - d / 2, 0); k = math.hypot(du, dv)
        if k < best[0]: nx, nz = (math.copysign(1, u), 0) if abs(u) - w / 2 > abs(v) - d / 2 else (0, math.copysign(1, v)); p = turn(nx, nz, a); best = (k, math.degrees(math.atan2(-p[0], -p[1])))
    return best
def everything(s):
    colors(s); s.mesh("car_panel_lamp", lambda m: m.quad((-1.7, 0, -.6), (1.7, 0, -.6), (1.7, 0, .6), (-1.7, 0, .6), "car_lamp"), lm=0); s.mesh("car_lamp_cage", cage, (9, 1e9), lm=0); s.mesh("car_lamp_bay", bay, lm=0); s.mesh("car_lamp_flood", flood, lm=0); s.mesh("car_lamp_rim", rim, lm=0); s.mesh("car_lamp_mast", mast, lm=0); deck(s); s.mesh("car_lamp_red", red, lm=0)
    a, h = math.radians(SUN_SIDE), math.radians(SUN_HIGH); s.lights.append(dict(type=3, group=SUN, pos=(0, 30, 0), dir=(math.sin(a) * math.cos(h), -math.sin(h), math.cos(a) * math.cos(h)), color=(1, 1, 1), intensity=1.0, radius=4000.0, size=(0, 0), cos_in=1.0, cos_out=1.0, flicker=0))          # low in the north; its color and strength come from the hour
    lo, hi = LIGHT_BOX; s.mark("light_box", "light", (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, 0, y=(lo[1] + hi[1]) / 2, a=(hi[0] - lo[0]) / 2, b=(hi[1] - lo[1]) / 2, c=(hi[2] - lo[2]) / 2)
    for e in (-1, 1): s.piece("car_lamp_flood", e * 5.6, 7.35, 9.2, yaw=180 - e * 24, group=s.group("front"), flags=NO_SHADOW_BAKE); s.lamp("spot", s.group("front"), (e * 5.55, 7.25, 9.0), 260, 26, dir=(-e * 3.6, -3.6, -11.5), size=(.9, .9), cone=(20, 44))          # two of them light the Anchor
    for area, (kind, L) in C.LAMPS.items():
        g = s.group(area); y = C.AREAS[area][1]
        for x, z in L:
            if kind == "coffer": s.piece("car_panel_lamp", x, C.ROOF + kit_concrete.COFFER[2] - .02, z, group=g, flags=NO_SHADOW_BAKE); s.lamp("rect", g, (x, C.ROOF - .01, z), COFFER, 24, size=(3.3, 1.1))
            elif kind == "cage": s.piece("car_lamp_cage", x, C.BELLY - .55, z, group=g, flags=NO_SHADOW_BAKE); s.lamp("sphere", g, (x, C.BELLY - .74, z), CAGE, 13, size=(.24, .24))
            elif kind == "bay": s.piece("car_lamp_bay", x, C.BELLY - .80, z, group=g, flags=NO_SHADOW_BAKE); s.lamp("spot", g, (x, C.BELLY - .84, z), BAY, 16, size=(.5, .5), cone=(55, 82)); s.lamp("sphere", g, (x, C.BELLY - 1.15, z), 9, 9, size=(.5, .5))          # the second one is what the floor throws back at the beams
            else: s.piece("car_lamp_flood", x, 6.45, z + .35, group=g, flags=NO_SHADOW_BAKE); s.lamp("spot", g, (x, 6.4, z + .55), FLOOD, 34, dir=(0, -.42, 1), size=(.9, .9), cone=(38, 72))
    for i, (x, z, r, y0, y1) in enumerate(kit_concrete.BELLS): s.lamp("sphere", OUT, (x, y0 - .35, z), BELL, 26, size=(3.6, 3.6)); [s.lamp("rect", OUT, (x + (r + .06) * math.cos(a), y0 + 3.4, z + (r + .06) * math.sin(a)), SLIT, 11, dir=(math.cos(a), 0, math.sin(a)), size=(2.4, 2.4)) for a in np.arange(6) * math.tau / 6 + .4]
    for x, z, r, y0, y1 in kit_concrete.SMALL: s.lamp("sphere", OUT, (x, y0 - .25, z), SMALL, 14, size=(1.4, 1.4))
    for x, z, y in C.RED:
        k, a = wall_side(x, z, y); o = turn(0, k - .14, a) if k < 1.5 else (0, 0); X, Z = x + o[0], z + o[1]; s.piece("car_lamp_red", X, y + 2.7, Z, yaw=a, group=RED, flags=NO_SHADOW_BAKE); p = turn(0, -.16, a); s.lamp("sphere", RED, (X + p[0], y + 2.66, Z + p[1]), 3.6, 11, size=(.1, .1))
    for c, (area, x, z, a, y) in C.BREAKERS.items(): p = turn(0, -.45, a); s.lamp("sphere", ALWAYS, (x + p[0], y + 2.25, z + p[1]), 1.6, 6, size=(.1, .1))          # one always finds the switch
    for n, (kind, x, z, a, y) in C.SHOPS.items(): p = turn(0, -.5, a); s.lamp("sphere", ALWAYS, (x + p[0], y + 2.3, z + p[1]), 3.2, 7, size=(.2, .2))
    for n, d in C.ways_in().items():                        # one weak lamp in every dock, at the corner: whoever comes out is seen as a dark shape
        x, z = d["mouth"]; u, v = d["body"][0], d["body"][1]; k = .45; s.lamp("sphere", ALWAYS, (x + (u - x) * k, d["y"] + 2.4, z + (v - z) * k), 1.5, 7, size=(.15, .15))

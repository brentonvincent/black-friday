"""Gear of the four players: every piece with its shape, its paint and its place on each of them.   PY = ~/gen3d/.venv/bin/python -B
$PY gear.py low                  low meshes + places on the sheet -> src/gear_low.npz        (then: blender ... uv.py -- frames src/gear_low.npz src/gear_frames.npz)
$PY gear.py bake [name ...]      -> art/out/tex/gp_gear_a/_n/_orm.png                       (names: only these, for a quick look; quick=1: half size)
$PY gear.py fit                  who wears what where -> src/gear_fit.npz + .json, read by gear_p_looks.py
gear.sh runs all of it."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import layers, pieces as PC, heads as HD, items as IT, sculpts as SC, shapes as SH
from shapes import *
from pieces import rad
SRC = layers.SRC; clip01 = lambda x: np.clip(x, 0, 1); C3 = lambda *a: np.array(a, np.float32)


# ================================================================ paint
def label(n):
    from PIL import Image
    return np.asarray(Image.open(f"{SRC}/labels/{n}.png").convert("RGBA"), np.float32) / 255


def lin(a): return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def base(c, col, rough=.86, var=.12, metal=0., s=.032):
    v = 1 + var * (c.n(s, 1, 3) * .7 + c.n(s * .16, 2, 3) * .5); c.col[...] = np.asarray(col, np.float32) * v[..., None]; c.rough[...] = rough + .04 * c.n(s * .5, 3, 3); c.metal[...] = metal


def grime(c, k=.5, col=(.050, .043, .035), s=.05): d = clip01((1 - c.ao) * 1.5 - .10) * .75 + clip01(c.n(s, 5, 4) * .95 - .22) * .8; c.put(clip01(d) * k, col, rough=.94)


def edges(c, col, amt=.7, lo=110., hi=420., s=.008, rough=None, metal=None): e = sm((c.curv - lo) / (hi - lo)) * clip01(.55 + 1.2 * c.n(s, 7, 3)); c.put(e * amt, col, rough, metal); return e


def dust(c, amt=.22, col=(.30, .265, .215)): c.put(clip01(c.N[..., 2] * 1.2 - .1) * amt * clip01(.6 + .9 * c.n(.03, 9, 3)), col, rough=.95)


def fabric(c, col, rough=.88, var=.12, fade=1.5, wear=.5, dirt=.42, s=.032): base(c, col, rough, var, 0., s); edges(c, clip01(np.asarray(col) * fade + .012), wear, 60., 330.); grime(c, dirt)


def strokes(c, n, long=(.008, .045), seed=0, px=1, cluster=0, where=None):
    """Mask with random fine scratches."""
    import cv2
    h, w = c.h.shape; r = np.random.RandomState(c.seed + seed); m = np.zeros((h, w), np.uint8); a = h * w * c.m ** 2; k = max(1, int(n * a / .01))
    for _ in range(k):
        x, y, a_ = r.uniform(0, w), r.uniform(0, h), r.uniform(0, np.pi); L = r.uniform(*long) / c.m
        for j in range(1 + (r.randint(cluster + 1) if cluster else 0)): d = r.normal(0, .0012 / c.m, 2) * 3 if j else (0, 0); b = a_ + r.normal(0, .08) * (j > 0); l = L * r.uniform(.4, 1); cv2.line(m, (int(x + d[0]), int(y + d[1])), (int(x + d[0] + l * np.cos(b)), int(y + d[1] + l * np.sin(b))), int(r.uniform(90, 255)), px, cv2.LINE_AA)
    m = m.astype(np.float32) / 255; return m if where is None else m * where


def print_(c, name, X, w, cx=0., cy=0., relief=.0002, wear=.35, where=None, rough=None, gain=1., ang=0.):
    """Label on the piece; X = (to the right as seen, up) in metres."""
    im, m = c.image(label(name), cx, cy, w, ang, X); a = im[..., 3] * m * (where if where is not None else 1); a = a * (1 - wear * clip01(c.n(.004, 31, 3) * 1.6 + .1)); col = lin(im[..., :3] / np.maximum(im[..., 3:], 1e-3)) * gain; c.put(a, col, rough); c.h += relief * im[..., 3] * m; return a


def webbing(c, x, z, zc, xw, w=.0254, pitch=.038, h=.0013, col=None, seed=0):
    """Rows of woven tape, tacked down every pitch. x along the tape, z across, zc = heights of the rows."""
    out = np.zeros_like(c.h)
    for k, z0 in enumerate(zc):
        d = np.abs(z - z0); b = sm((w / 2 - d) / .0009 + .5) * sm((xw - np.abs(x)) / .0009 + .5); t = np.abs(x - np.round(x / pitch) * pitch); tack = sm((.0021 - t) / .0008 + .5) * b; bow = np.cos(np.pi * (x / pitch - np.round(x / pitch))) ** 2; c.h += (h + .0008 * bow) * b - .0010 * tack; out = np.maximum(out, b); c.mul(tack * (.5 + .5 * np.sin(z / .0011 * 1.6)), .55); c.mul(b * sm((d - w / 2 + .0022) / .0010), .80); c.put(b * .8, (np.asarray(col) if col is not None else c.col * 0 + C3(.52, .52, .52)) * (1 + .06 * np.sin(z / .0032 * 6.283))[..., None]) if col is not None else None
    return out


def binding(c, d, w=.0075, col=.62, h=.0008):
    """Sewn-on edge tape: d = distance from the edge."""
    b = sm((w - d) / .0008 + .5); c.h += h * b; c.mul(b, col); s = np.exp(-((d - w * .72) / .0007) ** 2); c.h -= .0004 * s; c.mul(s, .75); return b


NEUTRAL = C3(.58, .58, .57)
def p_plate(front):
    def paint(c):
        x = c.U[..., 0] * (-1 if front else 1); z = c.U[..., 1]; pl = PLATES[0 if front else 1]; hv = pl.half(clip01((z - pl.z0) / (pl.z1 - pl.z0))); d = np.minimum(np.minimum(hv - np.abs(x), pl.z1 - z), z - pl.z0); fabric(c, NEUTRAL, .90, .10, 1.25, .35, .55); inner = sm((d - .010) / .001)
        if front: rows = (1.143, 1.181, 1.219, 1.257, 1.295); lz, lh, lw = 1.3725, .0660, .150
        else: rows = (1.143, 1.181, 1.219, 1.257, 1.295, 1.333); lz, lh, lw = 1.3920, .0500, .170
        b = webbing(c, x, z, rows, .112); X = np.stack([x, z], -1); v = c.box(0, lz, lw, lh, .004, .0005, X); c.h += .0011 * v + .0005 * v * c.n(.0016, 11, 2); c.put(v, NEUTRAL * .56 * (1 + .16 * c.n(.0022, 12, 2))[..., None], .97); e = v * (1 - c.box(0, lz, lw - .007, lh - .007, .003, .0005, X)); c.mul(e, .72); c.h += .0004 * e; c.stitch([(-lw / 2 + .0035, lz - lh / 2 + .0035), (lw / 2 - .0035, lz - lh / 2 + .0035), (lw / 2 - .0035, lz + lh / 2 - .0035), (-lw / 2 + .0035, lz + lh / 2 - .0035)], closed=True, X=X, col=NEUTRAL * .9); binding(c, d); c.h += .0005 * inner * c.n(.03, 13, 2); c.put(sm((.012 - z + pl.z0) / .02) * .25, (.10, .085, .065), .95); dust(c, .16)
    return paint


def p_strap(c):
    u, v = c.U[..., 0], c.U[..., 1]; L = REF["strap"].at[-1]; w = np.interp(v / L, np.linspace(0, 1, 5), PC.SW); d = w / 2 - np.abs(u); fabric(c, NEUTRAL * .92, .90, .10, 1.25, .45, .45); q = np.abs(v - np.round(v / .048) * .048); c.h += .0014 * (1 - np.exp(-(q / .0050) ** 2)) * sm((d - .008) / .006); c.h -= .0006 * np.exp(-(q / .0008) ** 2); webbing(c, v, u, (0.,), L, .0254, .040, .0015); binding(c, d, .0070, .60); dust(c, .22)


def p_cummer(c):
    u, v = c.U[..., 0], c.U[..., 1]; L = REF["cummer"].at[-1]; fabric(c, NEUTRAL * .96, .90, .10, 1.25, .45, .55); webbing(c, v - L / 2, u, (-.036, 0., .036), L, .0254); binding(c, .054 - np.abs(u), .0070, .62); dust(c, .10)


def p_sidestrap(c): u, v = c.U[..., 0], c.U[..., 1]; fabric(c, NEUTRAL * .85, .90, .10, 1.2, .5, .5); c.h += .0003 * np.cos(u / .0045 * 6.283); c.stitch([(.0085, -1), (.0085, 1)], col=NEUTRAL * .6); c.stitch([(-.0085, -1), (-.0085, 1)], col=NEUTRAL * .6)


def p_pouch(c):
    x, z = c.P[..., 0], c.P[..., 2]; fr = sm((c.nl[..., 1] - .55) / .2); fabric(c, NEUTRAL * 1.02, .90, .10, 1.3, .55, .5); webbing(c, z + .004, x * fr + (1 - fr), (0.,), .046, .0254, .046, .0016); hem = sm((z - .0475) / .0008 + .5); c.h += .0010 * hem; c.mul(hem, .66); c.mul(np.exp(-((z - .0478) / .0007) ** 2), .7); e = sm((np.abs(x) - .0305) / .0008 + .5) * fr; c.h += .0005 * e; c.stitch([(-.0295, -.05), (-.0295, .046)], X=np.stack([x * fr + (1 - fr), z], -1), col=NEUTRAL * .62); c.stitch([(.0295, -.05), (.0295, .046)], X=np.stack([x * fr + (1 - fr), z], -1), col=NEUTRAL * .62)
    cord = np.exp(-((np.abs(x) - .0085) / .0013) ** 2) * fr * sm((z - .012) / .004); c.h += .0016 * cord; c.put(cord * .9, (.03, .03, .032), .8); tab = c.box(0, .010, .024, .014, .002, .0005, np.stack([x, z], -1)) * fr; c.h += .0012 * tab; c.put(tab, (.05, .05, .052), .75); c.put(sm((-.035 - z) / .02) * .30, (.10, .085, .065), .95); dust(c, .2)


def plastic(c, col, rough=.5, wear=(.16, .16, .165), amt=.55, scr=5, dirt=.35):
    base(c, col, rough, .06, 0., .02); c.h += .00006 * c.n(.0012, 21, 2); m = strokes(c, scr, seed=1, cluster=2); c.put(m * .45, clip01(np.asarray(col) * 2.2 + .03), rough + .12); edges(c, wear, amt, 160., 700., .006, rough + .06); grime(c, dirt, (.075, .066, .055))


def steel(c, col=(.50, .49, .47), rough=.34, scr=8, dirt=.35):
    base(c, col, rough, .07, 1., .02); m = strokes(c, scr, seed=1, cluster=3); c.put(m * .5, np.asarray(col) * 1.25, rough + .14); o = clip01(c.n(.012, 8, 4) * 1.2 - .35); c.put(o * .45, np.asarray(col) * .45, rough + .22); d = clip01((1 - c.ao) * 1.6 - .1) * dirt; c.put(d, (.05, .042, .035), .8, .2)


def leather(c, col=(.150, .072, .032), rough=.56):
    base(c, col, rough, .20, 0., .018); c.h += .00018 * c.n(.0022, 21, 3); edges(c, np.asarray(col) * 1.9 + .02, .7, 90., 500., .007, rough + .10); c.put(strokes(c, 6, seed=2) * .4, np.asarray(col) * 1.6, rough + .1); grime(c, .45)


def p_mag(c): plastic(c, (.030, .031, .033), .52, amt=.8); z = c.P[..., 2]; [c.h.__isub__(.0011 * np.exp(-((z - q) / .0010) ** 2)) for q in (.012, .004, -.004)]
def p_lamp(c):
    z, y = c.P[..., 2], c.P[..., 1]; base(c, (.026, .026, .028), .44, .05, .0); c.put(strokes(c, 9, (.003, .015), 1) * .6, (.32, .32, .33), .36, .8); edges(c, (.42, .42, .43), .85, 220., 900., .005, .34, 1.); grime(c, .3)
    if c.part == 0: k = c.box(0, -.032, .013, .020, .002, .0004, np.stack([c.P[..., 0], z], -1)) * (y > 0); c.put(k, (.55, .36, .05), .6); c.h += .0002 * k; c.put(sm(.5 - np.abs(z + .032) / .001) * k, (.03, .03, .03))
def p_buckle(c): plastic(c, (.028, .028, .030), .50, amt=.7); z = c.P[..., 2]; [c.h.__isub__(.0016 * np.exp(-((z - q) / .0016) ** 2)) for q in (-.0055, .0055)]
def p_beltbuckle(c): plastic(c, (.030, .030, .033) if c.part == 0 else (.045, .045, .048), .46, amt=.9); c.put(clip01(c.curv / 800. - .2) * .6, (.40, .40, .41), .34, .9)
def p_belt(c): u, v = c.U[..., 0], c.U[..., 1]; fabric(c, NEUTRAL * .62, .88, .10, 1.4, .6, .5); c.h += .00025 * np.cos(u / .0056 * 6.283); [c.stitch([(q, -1), (q, 2)], col=NEUTRAL * .42) for q in (-.0175, -.0125, .0125, .0175)]; t = np.abs(v - np.round(v / .076) * .076); c.h -= .0007 * np.exp(-(t / .0009) ** 2); c.mul(np.exp(-(t / .0011) ** 2), .7)
def p_handle(c): u, v = c.U[..., 0], c.U[..., 1]; fabric(c, NEUTRAL * .75, .9, .1, 1.3, .6, .4); c.h += .0002 * np.cos(u / .004 * 6.283)
def p_kstrap(c): u = c.U[..., 0]; fabric(c, (.030, .030, .032), .84, .1, 2.2, .6, .4); c.h += .0003 * np.cos(u / .0040 * 6.283)


def angle(c, y0=-.014): return np.degrees(np.arctan2(c.P[..., 0], c.P[..., 1] - y0)), np.hypot(c.P[..., 0], c.P[..., 1] - y0)


def knit(c, x, pitch, h=.0005, v=None, vp=.0045):
    """Ribs across x with the zigzag of stitches along v."""
    r = np.cos(x / pitch * 6.2832); c.h += h * np.sign(r) * np.abs(r) ** .7; c.mul(clip01(-r) * .55, .72)
    if v is not None: w = np.cos((v / vp + .25 * np.sign(np.sin(x / pitch * 6.2832))) * 6.2832); c.h += h * .45 * w * clip01(r)


CAPC = C3(.033, .035, .043)
def p_cap(c):
    a, r = angle(c, -.020); z = c.P[..., 2]; fabric(c, CAPC, .90, .16, 1.9, .75, .30, .026); c.put(clip01(c.N[..., 2]) * clip01(.45 + c.n(.02, 14, 4)) * .55, CAPC * 2.0); s = np.full_like(z, 9.)
    for m in range(6): s = np.minimum(np.abs((a - 60 * m + 180) % 360 - 180) * np.pi / 180 * r, s)
    c.h += .0010 * np.exp(-((s - .0042) / .0030) ** 2) - .0012 * np.exp(-(s / .0010) ** 2); st = np.exp(-((s - .0052) / .0006) ** 2) * (np.sin(z / .0032 * 6.283) > -.2); c.h += .0003 * st; c.put(st * .6, CAPC * 1.9); rim = z - (1.7170 + .0175 * np.cos(rad(a))); q = np.exp(-((rim - .0065) / .0006) ** 2); c.h -= .0004 * q; c.mul(q, .7); c.put(sm((.0028 - rim) / .0015) * .8, CAPC * 2.4, .92)
    for m in range(6): am = 30 + 60 * m; X = np.stack([((a - am + 180) % 360 - 180) * np.pi / 180 * r, z - 1.7900], -1); d = np.hypot(X[..., 0], X[..., 1]); k = np.exp(-((d - .0042) / .0014) ** 2); c.h += .0009 * k; c.put(k * .9, CAPC * 1.5); c.h -= .0020 * sm((.0026 - d) / .0010); c.put(sm((.0026 - d) / .0008), (.004, .004, .004))
    line = rim - (.020 + .009 * c.n(.03, 33, 3)); c.put(np.exp(-(line / .0030) ** 2) * .075 + sm((line + .014) / .016) * sm(-line / .003) * .055, (.30, .28, .25)); X = np.stack([-c.P[..., 0], z], -1); fr = c.P[..., 1] > 0; a_ = print_(c, "cap", X, .074, 0, 1.7730, .0010, .10, fr, .80, .80); c.h += .0002 * a_ * np.sin((X[..., 0] + X[..., 1]) / .0014 * 6.283)
def p_brim(c):
    x, y = c.P[..., 0], c.P[..., 1]; fabric(c, CAPC, .90, .16, 1.9, .8, .30, .026); q = HD.cap_brim(HEAD(), True); e = BRIM_EDGE(); D, _, _ = c.path(e, X=np.stack([x, y], -1))
    if c.part_n[2] > .3:
        for k in range(1, 8): c.h -= .0006 * np.exp(-((D - .0065 * k) / .0008) ** 2); c.put(np.exp(-((D - .0065 * k) / .0006) ** 2) * .35, CAPC * 1.8)
        c.put(sm((.004 - D) / .004) * .55 * clip01(.6 + c.n(.01, 4)), CAPC * 2.6, .93); dust(c, .14)
    else: c.mul(np.ones_like(D), .8)
def BRIM_EDGE(): a = np.linspace(-1, 1, 97); q = HD.cap_rim(HEAD(), a * 63.); L = .073 * (1 - np.abs(a) ** 2.7) ** .50; return np.stack([q[:, 0] * 1.10, q[:, 1] - .0035 + L], 1)


GAIT = C3(.050, .051, .056)
def p_gaiter(c):
    a, r = angle(c); v = c.U[..., 1]; base(c, GAIT, .93, .14, 0., .02); c.col *= (1 + .10 * c.n(.0016, 22, 2))[..., None]; knit(c, rad(a) * .070, .0034, .00035, v); st = sm((.0065 - np.abs(v - v0_(c) - .030)) / .0012 + .5); c.put(st * .92, C3(.320, .185, .020) * (1 + .10 * c.n(.0018, 23, 2))[..., None]); c.put(sm((.0035 - np.abs(v - v0_(c) - .0430)) / .0010 + .5) * .8, C3(.320, .185, .020) * .9); hem = np.exp(-((v - v0_(c) - .0150) / .0007) ** 2); c.h -= .0005 * hem; c.mul(hem, .7); grime(c, .35); c.put(sm((.05 - np.abs(a) / 1000.) / .1) * 0, GAIT)
def v0_(c): return 0.0


def p_temples(c): import skin; col, ro, h, _ = skin.paint(c.P); c.col[...] = col; c.rough[...] = ro; c.h += h


def p_cup(c):
    q = (c.P - HD.CUP) @ (rot((0, 0, 1), -4) @ rot((0, 1, 0), 5) @ V3(1, 0, 0))
    if c.part == 0: base(c, (.022, .022, .024), .60, .10); c.h += .0004 * c.n(.004, 3, 3); edges(c, (.07, .068, .065), .5, 60., 300.); grime(c, .3)
    else: plastic(c, (.024, .025, .028), .44, amt=.7); g = np.exp(-((q - .0200) / .0008) ** 2); c.put(g, (.62, .37, .025), .5); d = np.hypot(c.P[..., 1] - HD.CUP[1], c.P[..., 2] - HD.CUP[2]); c.h -= .0006 * np.exp(-((d - .0200) / .0008) ** 2)
def p_band(c):
    if c.part == 0: plastic(c, (.026, .026, .029), .48, amt=.8)
    else: base(c, (.024, .024, .026), .62, .10); c.h += .0004 * c.n(.004, 3, 3); v = c.U[..., 1]; c.h -= .0008 * np.exp(-((v - np.round(v / .016) * .016) / .0012) ** 2); edges(c, (.08, .078, .075), .5, 60., 300.)
def p_yoke(c): steel(c, (.40, .40, .41), .36)
def p_boom(c):
    if c.part == 1: base(c, (.012, .012, .013), 1., .2); c.h += .0004 * c.n(.0016, 4, 2)
    else: plastic(c, (.024, .024, .026), .5)


def p_radio(c):
    x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]; X = np.stack([-x, z], -1)
    if c.part == 0:
        plastic(c, (.034, .035, .039), .52, amt=.8, scr=8); f = (c.nl[..., 1] > .6).astype(np.float32); d = c.box(0, .0270, .040, .0200, .0025, .0004, X) * f; c.h -= .0008 * d; c.put(d, (.055, .072, .040), .14); im = np.sin(X[..., 0] / .0040 * 6.283) * (np.abs(X[..., 1] - .0285) < .0040) * (np.abs(X[..., 0]) < .012); c.put(clip01(im * 2) * d, (.012, .016, .010))
        for q in range(7): s = c.box(0, -.0110 - .0046 * q, .036, .0019, .0009, .0003, X) * f; c.h -= .0018 * s; c.put(s, (.004, .004, .004), .9)
        print_(c, "ch3", X, .0200, .0135, .0095, .0002, .3, f); side_ = c.box(.0170, .0120, .016, .030, .002, .0004, np.stack([y, z], -1)) * (np.abs(c.nl[..., 0]) > .6); c.h += .0010 * side_; c.put(side_, (.020, .020, .022), .75)
    elif c.part == 1: base(c, (.016, .016, .017), .78, .08); c.h += .0003 * np.cos(z / .0036 * 6.283) * (z < .066)
    else: plastic(c, (.030, .030, .033), .5); c.h += .0004 * np.cos(np.arctan2(y - .0165, x - .014) * 14) * (c.part == 2)
def p_mic(c):
    x, z = c.P[..., 0], c.P[..., 2]; plastic(c, (.030, .031, .034), .54, amt=.8, scr=8)
    if c.part == 0: f = c.nl[..., 1] > .6; gx, gz = x / .0046, (z - .004) / .0046; d = np.hypot(gx - np.round(gx), gz - np.round(gz)) * .0046; in_ = (np.hypot(x, z - .004) < .0165) * f; h = sm((.0014 - d) / .0006) * in_; c.h -= .0016 * h; c.put(h, (.003, .003, .003), .9); r = np.hypot(x, z - .004); c.h -= .0007 * np.exp(-((r - .0190) / .0008) ** 2) * f
    else: c.fill((.055, .055, .058), .7)
def p_coil(c): base(c, (.018, .018, .019), .55, .08); edges(c, (.06, .06, .06), .5, 300., 900.)
def p_keys(c):
    if c.part == 0: steel(c, (.62, .36, .045), .34)
    elif c.part == 7: plastic(c, (.018, .115, .085), .45); X = np.stack([-c.L[..., 0], c.L[..., 2]], -1)
    else: steel(c, (.50, .48, .44) if c.part % 2 else (.52, .35, .13), .30)
def p_badge(c): X = np.stack([-c.P[..., 0], c.P[..., 2]], -1); c.fill(lin(np.array((.055, .353, .290))), .34); print_(c, "badge", X, .078, 0, 0, .0001, .06, c.nl[..., 1] > .5, .34); c.put(strokes(c, 14, (.004, .02), 1) * .4, (.45, .46, .42), .6); edges(c, (.55, .53, .47), .5, 200., 900.)


HOOD = C3(.060, .098, .180)
def p_hood(c):
    fabric(c, HOOD, .95, .14, 1.45, .45, .34, .03); c.col *= (1 + .13 * c.n(.0014, 22, 2))[..., None]; c.h += .00025 * c.n(.0016, 23, 2); x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]; cord = sm((c.curv - 120) / 80) * sm((1.592 - z) / .006) * sm((y - .040) / .01); c.put(cord, (.46, .45, .41), .85); up = sm((z - 1.62) / .02); s = np.exp(-((np.abs(x) - .0032) / .0006) ** 2) * up * (c.N[..., 2] > -.2); c.h -= .0004 * s; c.mul(s, .75); c.h -= .0008 * np.exp(-(x / .0009) ** 2) * up
def p_cord(c): u, v = c.U[..., 0], c.U[..., 1]; base(c, (.360, .345, .300), .90, .10); w = np.cos((v / .0050 + u / .0170) * 6.283); c.h += .0005 * w * (c.part == 0); c.mul(clip01(-w) * .5, .6); grime(c, .45)
def p_sneck(c): a, r = angle(c, -.03); base(c, HOOD * .95, .95, .14); c.col *= (1 + .13 * c.n(.0014, 22, 2))[..., None]; knit(c, rad(a) * .075, .0042, .0005); grime(c, .3)


def p_support(c):
    u, v = c.U[..., 0], c.U[..., 1]; L = REF["support"].at[-1]; w = np.interp(v / L, np.linspace(0, 1, 10), (.088, .092, .110, .150, .182, .182, .150, .110, .092, .088)); base(c, (.028, .029, .032), .90, .10); c.h += .00035 * np.cos(v / .0042 * 6.283); s = v - L / 2; k = np.abs(s) < L * .30
    for q in np.arange(-4, 5) * .062: b = sm((.0070 - np.abs(s - q)) / .0010 + .5) * k; c.h += .0016 * b; c.put(b * .8, (.045, .046, .050), .82); c.mul(np.exp(-((np.abs(s - q) - .0070) / .0009) ** 2) * k, .5)
    f = sm((np.abs(s) - L * .36) / .001); c.put(f, (.040, .041, .045), .72); c.h += .0010 * f; e = np.exp(-((np.abs(s) - L * .36 - .004) / .0008) ** 2); c.mul(e, .6); binding(c, w / 2 - np.abs(u), .0090, .75, .0010); edges(c, (.105, .10, .095), .55, 50., 300.); X = np.stack([-s, u], -1); print_(c, "stock", X, .200, 0, .010, .0004, .45, None, .7, .85); grime(c, .5, (.11, .095, .075)); dust(c, .14)


def p_knee(c):
    x, z = c.U[..., 0], c.U[..., 1]; w = np.interp(clip01(z / .176 + .5), [0, .12, .32, .62, .88, 1.], [.034, .046, .056, .060, .050, .036]); d = np.minimum(w - np.abs(x), .088 - np.abs(z)); cap = sm((d - .0110) / .0010); fabric(c, (.034, .034, .037), .9, .1, 2., .5, .4); base_ = C3(.026, .026, .029) * (1 + .08 * c.n(.02, 1))[..., None]; c.put(cap, base_, .58); c.h += .0018 * cap
    for q in (-.040, -.012, .016, .044): c.h -= .0022 * np.exp(-((z - q - 5.5 * x * x) / .0018) ** 2) * cap
    c.stitch([(-.030, .080), (.030, .080)], col=(.12, .12, .12)); scuff = cap * clip01(1.25 - np.hypot(x / .040, (z + .012) / .060)) * clip01(.55 + .9 * c.n(.006, 6, 4)); c.put(scuff * .55, (.130, .122, .112), .86); c.put(strokes(c, 16, (.006, .030), 3, cluster=3) * cap * .55, (.20, .19, .175), .85); grime(c, .55, (.12, .10, .08))


def p_cutter(c):
    if c.part == 0: leather(c, (.115, .058, .028)); z = c.P[..., 2]; f = c.nl[..., 1] > .5; X = np.stack([c.P[..., 0] * f + (1 - f), z], -1); [c.stitch([(q, -.050), (q, .012)], X=X, col=(.45, .36, .22)) for q in (-.0165, .0165)]
    elif c.part == 1: base(c, (.026, .100, .245), .42, .06); c.put(strokes(c, 14, (.004, .02), 1, cluster=2) * .6, (.30, .36, .44), .5); edges(c, (.36, .37, .39), .8, 160., 700., .005, .36, .8); z = c.P[..., 2]; [c.h.__isub__(.0008 * np.exp(-((z - q) / .0009) ** 2)) for q in (.046, .051)]
    else: plastic(c, (.028, .028, .030), .55); z = c.P[..., 2]; c.h += .0005 * np.cos(z / .0028 * 6.283)
def p_tape(c):
    if c.part == 1: p_kstrap(c); return
    r = np.hypot(c.P[..., 0], c.P[..., 2] + .075); flat = sm((np.abs(c.nl[..., 1]) - .6) / .2); inn = (r < .0400) & (np.abs(c.nl[..., 1]) < .5); from bake import noise; rn = noise(np.stack([r, 0 * r, 0 * r], -1), .0009, 3, 3); base(c, (.330, .195, .085), .20, .05, 0., .02); c.put(flat, C3(.420, .270, .135) * (1 + .22 * rn)[..., None], .55); c.h += .0002 * rn * flat; core = np.maximum(inn, flat * sm((.0412 - r) / .0006)); c.put(core, (.400, .300, .185), .95); lab = (np.abs(c.nl[..., 1]) < .4) * (r > .05); X = np.stack([np.arctan2(c.P[..., 0], -(c.P[..., 2] + .075)) * .053, c.P[..., 1] - .026], -1); c.put(np.exp(-((X[..., 0] - .04 - .06 * X[..., 1]) / .0008) ** 2) * lab, (.12, .07, .03)); grime(c, .30)
def p_gun(c):
    x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]; X = np.stack([np.where(y > .018, -x, x), z], -1); f = np.abs(c.nl[..., 1]) > .7
    if c.part == 0: plastic(c, (.028, .105, .250), .42, (.34, .37, .40), .55, 5); g = c.box(0, .028, .058, .030, .003, .0005, np.stack([x + .004, z], -1)) * f; c.put(g, (.52, .51, .47), .5); c.h -= .0004 * g; [c.h.__isub__(.0009 * np.exp(-((z + .030 + .0085 * k) / .0014) ** 2) * (x < -.008)) for k in range(6)]; print_(c, "price", X, .040, np.where(y > .018, .004, -.004), .028, .0002, .25, g * f)
    elif c.part == 1: plastic(c, (.52, .52, .49), .45, (.30, .29, .27), .5)
    elif c.part == 2: plastic(c, (.52, .52, .49), .45, (.30, .29, .27), .5); r = np.hypot(x + .020, z - .050); c.h -= .0008 * np.exp(-((r - .021) / .0010) ** 2) * f; c.put(sm((.0045 - r) / .0008) * f, (.05, .05, .05))
    else: plastic(c, (.035, .035, .037), .5)
def p_marker(c): z = c.P[..., 2]; base(c, (.55, .55, .53), .5, .05); c.put(sm((z - .0070) / .0004), (.020, .075, .270), .4); c.put(sm((-.0275 - z) / .0004), (.020, .075, .270), .4); c.put((np.abs(z + .010) < .008) * 1., (.020, .075, .270)); grime(c, .4)


HELM = C3(.470, .455, .395)
def p_helmet(c):
    if c.part == 1: base(c, (.020, .020, .021), .85, .1); c.h += .0004 * c.n(.003, 3); return
    x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]; base(c, HELM, .46, .06, 0., .05); q = np.abs(np.abs(x) - .0315)
    for y0, y1 in ((-.072, -.046), (-.034, -.006), (.006, .032)): s = sm((.0042 - q) / .0010 + .5) * sm((np.minimum(y - y0, y1 - y)) / .0012 + .5) * (z > 1.775); c.h -= .0030 * s; c.put(s, (.008, .008, .009), .9)
    st = sm((.0115 - np.abs(x)) / .0006 + .5) * (z > 1.735) * (y < .045); chip = clip01(c.n(.006, 41, 4) * 2.4 - 1.15); c.put(st * (1 - chip), (.085, .290, .066), .42); chips = clip01(c.n(.009, 42, 4) * 3.4 - 2.45) + sm((c.curv - 60) / 120) * clip01(.2 + 1.6 * c.n(.006, 43, 3)); c.put(clip01(chips) * .85, (.120, .118, .112), .70); c.h -= .0004 * clip01(chips); c.put(strokes(c, 1.6, (.008, .045), 1, cluster=4) * .60, (.200, .190, .170), .7); c.put(strokes(c, 1.2, (.004, .018), 2, 1, 2) * .55, (.090, .085, .078), .75)
    L = np.stack([-y, z], -1); print_(c, "service", L, .070, .062, 1.7580, .0002, .16, x < -.03, .8, ang=2.5); R = np.stack([y, z], -1); print_(c, "sale", R, .034, -.034, 1.7660, .0002, .40, x > .03, .55, ang=-11.); print_(c, "price", R, .030, -.068, 1.7360, .0002, .35, x > .02, .7, ang=6.); grime(c, .55, (.13, .115, .09), .045); dust(c, .12)
def p_rail(c): plastic(c, (.026, .026, .028), .5, amt=.8); v = c.U[..., 1]; c.h -= .0010 * sm((.0030 - np.abs(v - np.round(v / .011) * .011)) / .0008)
def p_chin(c): u = c.U[..., 0]; fabric(c, (.034, .034, .036), .85, .1, 2., .6, .35)
def p_chincup(c): base(c, (.026, .026, .028), .75, .1); c.h += .0005 * c.n(.003, 3); edges(c, (.09, .088, .085), .5, 60., 300.)
def p_gframe(c): base(c, (.024, .024, .026), .56, .08); v = c.U[..., 1]; edges(c, (.10, .098, .095), .6, 120., 600.); grime(c, .4, (.12, .105, .085))
def p_gstrap(c):
    u, v = c.U[..., 0], c.U[..., 1]; u = u - .0125; fabric(c, (.030, .031, .034), .86, .1, 1.8, .5, .35); c.h += .0003 * np.cos(v / .0030 * 6.283); s = sm((.0022 - np.abs(np.abs(u) - .0072)) / .0006 + .5); c.put(s * .95, (.085, .290, .066), .8); k = np.abs(v - np.round(v / .050) * .050); b = sm((.0045 - np.abs(u)) / .0006 + .5) * sm((.0100 - k) / .0006 + .5); c.put(b * .85, (.40, .40, .38), .7)


def p_shearling(c):
    v = c.U[..., 1]; L = float(np.nanmax(REF["wool"].UV[..., 1])); n1, n2, n3 = c.n(.0055, 11, 3), c.n(.0019, 12, 3), c.n(.045, 15, 3); base(c, (.560, .490, .365), .97, .10, 0., .02); c.h += .0034 * n1 + .0011 * n2; c.mul(clip01(-n1 * 1.4), .60); c.put(clip01(-n1 - .10) * .55, (.27, .21, .14)); c.put(clip01(n3 * 1.2 - .1) * .30, (.36, .30, .21))
    e = sm((v - (L - .0110)) / .0012); c.put(e, C3(.105, .058, .032) * (1 + .22 * c.n(.012, 13, 4))[..., None], .62); c.h -= .0030 * e * n1; s = np.exp(-((v - (L - .0085)) / .0006) ** 2); c.h -= .0004 * s; grime(c, .40)


def p_roll(c):
    x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]
    if c.part: leather(c, (.105, .050, .025)); b = c.box(0, -.0365, .026, .020, .003, .0005, np.stack([x + .055 * (1 if c.part == 1 else -1), y], -1)) * (z > 0); return
    fabric(c, (.235, .180, .100), .93, .16, 1.35, .6, .4, .02); r, a = np.hypot(y, z), np.arctan2(z, y) / (2 * np.pi); end = np.abs(c.nl[..., 0]) > .6; sp = np.cos((r / .0052 - a) * 6.283); c.h += .0014 * sp * end; c.mul(clip01(-sp) * end, .35); oil = sm((c.n(.026, 51, 4) - .30) / .20); c.put(oil * .62, (.052, .042, .030), .74); e = np.exp(-((np.abs(x) - .094) / .0007) ** 2) * ~end; c.h -= .0005 * e; c.mul(e, .7)
def p_spanner(c): steel(c, (.560, .555, .540), .28, 14, .5); o = clip01(c.n(.010, 52, 4) * 1.6 - .4); c.put(o * .5, (.060, .050, .040), .5, .5)
def p_wrench(c):
    z = c.P[..., 2]; steel(c, (.330, .325, .320), .36, 14, .5)
    if c.part == 0: g = sm((-.030 - z) / .0012 + .5); base_ = C3(.028, .150, .065); c.put(g, base_ * (1 + .10 * c.n(.01, 1))[..., None], .46, 0.); w = clip01(c.n(.007, 53, 4) * 2.4 - .7) * g; c.put(w * .9, (.33, .325, .32), .4, 1.); c.h += .0004 * g * (1 - w)
def p_loop(c): leather(c, (.105, .050, .025))
def p_rag(c): fabric(c, (.034, .150, .152), .96, .18, 1.4, .4, .3, .02); u, v = c.U[..., 0], c.U[..., 1]; oil = sm((c.n(.024, 54, 4) - .22) / .20); c.put(oil * .70, (.030, .032, .030), .80); c.h += .0003 * np.cos(v / .0035 * 6.283) * np.cos(u / .0035 * 6.283)


ROSE = C3(.330, .108, .148); OAT = C3(.440, .372, .275); PLUM = C3(.085, .034, .060)
def p_beanie(c):
    a, r = angle(c, -.040); z = c.P[..., 2]; base(c, OAT, .97, .12, 0., .02); c.col *= (1 + .12 * c.n(.0018, 22, 2))[..., None]; knit(c, a / 360. * .620, .0074, .0011, z, .0060)
    for q, w, col in ((1.7770, .0100, ROSE), (1.7990, .0050, PLUM)): c.put(sm((w - np.abs(z - q)) / .0010 + .5 + .25 * np.cos(a / 360. * .620 / .0074 * 6.283)) * .93, col * (1 + .12 * c.n(.0018, 23, 2))[..., None])
    grime(c, .32)
def p_cuff(c): a, r = angle(c); z = c.P[..., 2]; base(c, ROSE, .97, .12, 0., .02); c.col *= (1 + .12 * c.n(.0018, 22, 2))[..., None]; knit(c, a / 360. * .620, .0074, .0013, z, .0060); grime(c, .32); dust(c, .10)
def p_pompom(c): base(c, OAT * 1.08, 1., .12, 0., .01); n = c.n(.0040, 5, 3); c.h += .0026 * n; c.mul(clip01(-n * 1.6), .55); c.put(clip01(c.n(.006, 6, 2) * 2 - .5) * .75, ROSE); grime(c, .2)
def p_scarf(c):
    base(c, ROSE * 1.05, .97, .16, 0., .03); n = c.n(.0022, 22, 3); c.col *= (1 + .16 * n)[..., None]; c.h += .0005 * n; x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]; fl = clip01(c.n(.0030, 24, 2) * 3 - 1.55); c.put(fl * .65, OAT); w = z - .26 * x + .20 * y * (y < 0) + .004 * c.n(.05, 25, 2); q = np.mod(w, .088); s1 = sm((.0090 - np.abs(q - .024)) / .0022 + .5); s2 = sm((.0026 - np.abs(q - .043)) / .0016 + .5); c.put(s1 * .88, OAT * (1 + .14 * n)[..., None]); c.put(s2 * .85, PLUM * 1.2); c.mul(clip01((1 - c.ao) * 1.4 - .1), .58); edges(c, ROSE * 1.35 + .03, .25, 60., 300.); grime(c, .25)


def p_pack(c):
    x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]; back = sm((-c.N[..., 1] + .35) / .3); fabric(c, (.128, .118, .056), .92, .18, 1.6, .65, .38, .03); st = np.where(x > 0, np.abs(x - .0595), np.abs(x + .0585)); s = sm((.0128 - st) / .0010 + .5) * ((z > 1.150) & (z < 1.440)) * sm((-y - .262) / .010); top = sm((.0128 - st) / .0010 + .5) * (z > 1.430) * sm((c.N[..., 2] - .2) / .2); m = np.maximum(s, top); L = C3(.175, .088, .038) * (1 + .22 * c.n(.012, 15, 4))[..., None]; c.put(m, L, .58); c.put(m * sm((c.curv - 90) / 200) * .55, (.33, .20, .10)); g = s * np.maximum(sm((.0085 - np.abs(z - 1.2985)) / .001), sm((.0060 - np.abs(z - 1.3920)) / .001)); c.put(g * .9, (.40, .33, .19), .36, 1.); bot = sm((1.1330 + .006 * np.sin(x * 14) - z) / .0012 + .5); c.put(bot * (1 - m), C3(.075, .046, .026) * (1 + .2 * c.n(.01, 16, 3))[..., None], .70); c.mul(np.exp(-((z - 1.1330) / .0012) ** 2), .5)
    c.put(sm((1.17 - z) / .06) * clip01(.4 + c.n(.02, 17, 4)) * .45, (.16, .125, .085), .96); X = np.stack([x, z], -1); print_(c, "open", X, .056, 0., 1.2150, .0004, .30, back * (y < -.30), .8); dust(c, .22)
def p_mat(c):
    x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]
    if c.part: p_kstrap(c); return
    base(c, (.135, .066, .118), .86, .08, 0., .03); end = np.abs(c.nl[..., 0]) > .6; r, a = np.hypot(y, z), np.arctan2(z, y); sp = np.cos((r / .0086 - a / 6.283) * 6.283); c.h += .0020 * np.sign(sp) * np.abs(sp) ** .5 * end; c.mul(clip01(-sp - .3) * end * 1.4, .25); gx, ga = np.cos(x / .0092 * 6.283), np.cos(a * .054 / .0092 * 6.283); c.h += .0009 * gx * ga * ~end; c.mul(clip01(-gx * ga) * ~end * .5, .75); f = np.exp(-(((a + .6) * .054) / .0016) ** 2) * ~end; c.h -= .0022 * f; c.mul(f, .4); grime(c, .5); dust(c, .22)
def p_bottle(c):
    z = c.P[..., 2]; steel(c, (.460, .465, .465), .33, 14, .4); w = sm((z - .0735) / .0008); c.put(w, (.022, .023, .025), .55, 0.); a = np.arctan2(c.P[..., 0], c.P[..., 1]); k = sm((.036 - np.abs(z + .022)) / .0008); c.put(k, (.030, .125, .062), .45, 0.); c.put(k * clip01(c.n(.005, 61, 4) * 2.4 - .8) * .9, (.44, .445, .445), .4, 1.); c.put(np.exp(-((np.abs(z + .022) - .030) / .0014) ** 2), (.52, .47, .36), .5, 0.); edges(c, (.50, .50, .50), .6, 200., 700., .005, .35, 1.)
def p_mug(c):
    z = c.P[..., 2]; base(c, (.500, .465, .375), .26, .05, 0., .03); rim = sm((z - .0322) / .0006 + .5) if c.part == 0 else np.zeros_like(z); c.put(rim, (.022, .040, .110), .22); ch = clip01(c.n(.006, 62, 4) * 3.4 - 2.6) + sm((c.curv - 260) / 300) * clip01(.1 + 1.6 * c.n(.004, 63, 3)); c.put(clip01(ch), (.018, .018, .020), .6); c.h -= .0003 * clip01(ch); grime(c, .35)
def p_pocket(c): z = c.P[..., 2]; x = np.arctan2(c.P[..., 0], c.P[..., 1]) * .0372; fabric(c, (.034, .035, .034), .93, .10, 1.7, .5, .4); w = np.cos((x + z) / .0052 * 6.283) * np.cos((x - z) / .0052 * 6.283); net = sm((.0370 - z) / .001); c.h += .0004 * w * net; c.mul(clip01(-w) * net * .7, .45); c.h += .0004 * np.cos(x / .0030 * 6.283) * (1 - net); dust(c, .2)
def p_hook(c): steel(c, (.470, .470, .465), .34, 10, .4)
def p_shell(c): z = c.P[..., 2]; base(c, (.022, .100, .040), .38, .06); c.h += .0002 * np.cos(np.arctan2(c.P[..., 0], c.P[..., 1] - .0085) * 16) * (z > .018); b = sm((-.0110 - z) / .0004); c.put(b, (.62, .44, .16), .32, 1.); w = sm((.0114 - np.abs(z - .0050)) / .0005 + .5); c.put(w, (.030, .030, .032), .88, 0.); c.h += .0002 * w * np.cos(z / .0024 * 6.283); grime(c, .3)


# ================================================================ the list
_h = {}
def HEAD(): return layers.layer("head")
def HOODH(): return layers.layer("hood")
def TORSO(n): return layers.torso(n)
REF, PLATES = {}, []


def ref():
    """Reference shapes on the jacket: all four share their place on the texture."""
    if REF: return
    fl = TORSO("jacket"); PLATES.extend(PC.carrier(fl)); REF["strap"] = PC.shoulder(fl, 1); REF["cummer"] = PC.cummer(fl, 1); REF["side"] = PC.side_strap(fl, 1, 1.20); REF["belt"] = PC.belt(fl); REF["support"] = PC.support(fl); REF["strip"] = PC.strip_shoulder(fl, 1); REF["wool"] = HD.shearling(fl); REF["knee"] = PC.leg_band(layers.layer("legs"), 1, .622, PC.SG, .0040, step=.021)


def defs():
    """name: (low, high, paint, material, options)"""
    ref(); fl = TORSO("jacket"); bd = layers.layer("legs"); hd, hb = HEAD(), HOODH(); f, b = PLATES; D = {}
    def add(n, fn, paint, mat="gear", **o): D[n] = (fn, paint, mat, o)
    add("plate_f", lambda l: f.mesh(l), p_plate(True), "carrier", reach=(.006, .012)); add("plate_b", lambda l: b.mesh(l), p_plate(False), "carrier", reach=(.006, .012)); add("strap", lambda l: PC.shoulder(fl, 1, l), p_strap, "carrier"); add("cummer", lambda l: PC.cummer(fl, 1, l), p_cummer, "carrier", dens=.9); add("side", lambda l: PC.side_strap(fl, 1, 1.20, l), p_sidestrap, "carrier"); add("pouch", lambda l: PC.pouch(low=l), p_pouch, "carrier", dens=1.1); add("belt", lambda l: PC.belt(fl, l), p_belt, "carrier", dens=.9); add("handle", lambda l: PC.handle(b, l), p_handle, "carrier")
    add("mag", lambda l: PC.magazine(l), p_mag); add("lamp", lambda l: PC.lamp(l), p_lamp, dens=1.5); add("buckle", lambda l: PC.buckle(low=l), p_buckle, dens=1.3); add("beltbuckle", lambda l: IT.belt_buckle(l), p_beltbuckle, dens=1.2)
    add("cap", lambda l: HD.cap(hd, l), p_cap, "fab", dens=1.15); add("brim", lambda l: HD.cap_brim(hd, l), p_brim, "fab", dens=1.1); add("button", lambda l: HD.cap_button(hd, l), lambda c: fabric(c, CAPC * 1.3), "fab"); add("gaiter", lambda l: HD.gaiter(hd, l), p_gaiter, "knit"); add("temples", lambda l: HD.temples(hd, l), p_temples, "skin", dens=1.1); add("cup", lambda l: HD.earcup(1, l), p_cup, dens=1.2); add("band", lambda l: HD.headband(l), p_band); add("yoke", lambda l: HD.yoke(1, l), p_yoke); add("boom", lambda l: HD.boom(l), p_boom, dens=1.1); add("radio", IT.radio, p_radio, dens=1.4); add("mic", IT.speaker_mic, p_mic, dens=1.5); add("keys", IT.keys, p_keys, dens=1.1); add("badge", IT.badge, p_badge, dens=2.2)
    add("coil", lambda l: IT.coil([(0, 0, .10), (.012, .004, .05), (.008, .006, 0), (-.012, .004, -.05), (0, 0, -.10)], low=l), p_coil, dens=1.1, reach=(.004, .010))
    add("hood", lambda l: SC.load("hood")[0] if l else SC.load("hood")[1], p_hood, "knit", reach=(.012, .014), dens=.82); add("sneck", lambda l: HD.sweater_neck(hd, l), p_sneck, "knit", dens=.8); add("cord", lambda l: HD.cord(fl, l), p_cord, "fab"); add("support", lambda l: PC.support(fl, l), p_support, "fab", dens=.85); add("knee", lambda l: IT.knee_pad(bd, 1, l), p_knee, dens=1.15); add("kstrap", lambda l: IT.knee_strap(bd, 1, .560, l), p_kstrap, "fab", dens=.9); add("cutter", IT.cutter, p_cutter, dens=1.5); add("tape", IT.tape, p_tape); add("gun", IT.price_gun, p_gun, dens=1.3); add("marker", IT.marker, p_marker, dens=1.3)
    add("helmet", lambda l: HD.helmet(hb, l), p_helmet, dens=1.1); add("rail", lambda l: HD.helmet_rail(hb, 1, l), p_rail); add("chin", lambda l: HD.chinstrap(hb, 1, l), p_chin, "fab"); add("chincup", lambda l: HD.chincup(hb, l), p_chincup); add("gframe", lambda l: HD.goggle_frame(l), p_gframe); add("gstrap", lambda l: HD.goggle_strap(hb, l), p_gstrap, "fab", dens=1.2); add("shearling", lambda l: HD.shearling(fl, l), p_shearling, "gear"); add("roll", IT.tool_roll, p_roll, "fab"); add("spanner", lambda l: IT.spanner(low=l), p_spanner); add("wrench", IT.big_wrench, p_wrench, dens=1.2); add("loop", IT.wrench_loop, p_loop); add("rag", IT.rag, p_rag, "fab", dens=.8)
    add("beanie", lambda l: HD.beanie(hd, l), p_beanie, "wool", dens=.95); add("cuff", lambda l: HD.beanie_cuff(hd, l), p_cuff, "wool", dens=1.05); add("pompom", lambda l: HD.pompom(l), p_pompom, "wool", reach=(.008, .008)); add("scarf", lambda l: SC.load("scarf")[0] if l else SC.load("scarf")[1], p_scarf, "wool", reach=(.012, .014), dens=.74); add("pack", lambda l: SC.load("pack")[0] if l else SC.load("pack")[1], p_pack, "fab", reach=(.012, .014), dens=.88); add("mat", IT.mat_roll, p_mat, dens=.62); add("bottle", IT.bottle, p_bottle); add("mug", IT.mug, p_mug); add("pocket", lambda l: IT.bottle_pocket(l), p_pocket, "fab"); add("hook", lambda l: IT.carabiner(l), p_hook); add("shell", IT.shell, p_shell, dens=1.2); return D


def make(names=None, high=False):
    import bake
    out = []
    for n, (fn, paint, mat, o) in defs().items():
        lo = fn(True); hi = fn(False) if high and (names is None or n in names) else lo; p = bake.Piece(n, lo, hi, paint, **o); p.mat = mat; out.append(p)
    return out


def low():
    import bake
    P = make(); t = bake.pack(P, 4096); np.savez(f"{SRC}/gear_low.npz", **{f"{p.name}_{k}": v for p in P for k, v in (("V", p.low.V), ("F", p.low.F), ("uv", p.uv))}); json.dump(dict(texel=float(t), scale={p.name: float(p.scale) for p in P}, mat={p.name: p.mat for p in P}), open(f"{SRC}/gear_low.json", "w")); print(sum(len(p.low.F) for p in P), "triangles in", len(P), "pieces")


def do_bake(names, quick):
    import bake
    N = 2048 if quick else 4096; P = make(names or None, True); z = np.load(f"{SRC}/gear_low.npz"); fr = np.load(f"{SRC}/gear_frames.npz"); m = json.load(open(f"{SRC}/gear_low.json"))
    for p in P: assert len(p.low.F) == len(z[f"{p.name}_F"]), p.name; p.uv = z[f"{p.name}_uv"]; p.scale = m["scale"][p.name] * N / 4096
    bake.bake(P, "gp_gear", {p.name: (fr[f"{p.name}_N"], fr[f"{p.name}_T"], fr[f"{p.name}_S"]) for p in P}, N, 2048, set(names) if names else None)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "low": low()
    elif a[0] == "bake": do_bake([x for x in a[1:] if "=" not in x], "quick=1" in a)
    elif a[0] == "fit": import gear_who; gear_who.fit()

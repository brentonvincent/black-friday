"""Attack dog - the coat: which way the hair runs, how long it is and what color it has at any point of the body. One source for the painted fur and the fur cards.
All inputs are rest pose positions, normals and skin weights; colors are linear."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog_rig as R
from dog_sculpt import EYE
from texkit import noise, smooth, mix
B = R.NAMES; ix = B.index
_D = {"pelvis": (0, -.88, -.45), "spine_01": (0, -1, -.28), "spine_02": (0, -1, -.24), "spine_03": (0, -.90, -.42), "neck": (0, -.70, -.72), "neck_02": (0, -.66, -.70), "head": (0, -1, -.10), "jaw": (0, -.95, -.25), "tongue_01": (0, -1, 0), "tongue_02": (0, -1, 0), "belly": (0, -1, 0),
      "tail_01": (0, -.66, -.75), "tail_02": (0, -.32, -.95), "tail_03": (0, -.21, -.98), "tail_04": (0, -.26, -.96), "tail_05": (0, -.40, -.92)}
for s_, k_ in (("r", 1), ("l", -1)): _D.update({f"ear_{s_}": (.10 * k_, -.10, 1), f"lip_{s_}": (0, -1, -.15), f"rib_{s_}": (0, -1, -.30), f"scapula_{s_}": (0, -.60, -.80), f"upperarm_{s_}": (0, -.55, -.83), f"forearm_{s_}": (0, -.22, -1), f"hand_{s_}": (0, .20, -1), f"fingers_{s_}": (0, .85, -.5), f"thigh_{s_}": (0, -.45, -.90), f"calf_{s_}": (0, -.62, -.78), f"foot_{s_}": (0, .06, -1), f"toe_{s_}": (0, .85, -.5)})
DIR = np.array([_D.get(b, (0, -1, 0)) for b in B], float); DIR /= np.linalg.norm(DIR, axis=1)[:, None]
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
def group(W, *names): return sum(W[:, ix(n)] if n in B else W[:, ix(n + "_l")] + W[:, ix(n + "_r")] for n in names)


def flow(P, N, W, wander=.0, seed=5):
    """Direction the hair lies in, tangent to the skin."""
    d = W @ DIR; x, y, z = P.T; s = np.sign(x); hd = group(W, "head", "lip")
    d += hd[:, None] * np.stack([s * smooth(.012, .040, np.abs(x)) * .35, 0 * x, -smooth(.40, .36, y) * .5 + smooth(.70, .73, z) * .10], 1)      # over the cheeks outwards and down, up over the forehead
    d += (group(W, "neck", "neck_02", "spine_03") * smooth(.25, .30, y) * smooth(.62, .5, z))[:, None] * np.stack([s * .25, 0 * x, 0 * x - .5], 1)      # parting line of the breast
    if wander: d = d + wander * (np.stack([noise(P, 26, 3, seed + k) for k in range(3)], 1) - .5) * 2
    d = d - N * (d * N).sum(1)[:, None]; return unit(d)


def length(P, W):
    """Hair length in meters."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; L = group(W, "pelvis", "spine_01", "spine_02", "spine_03", "rib", "scapula") * .030 + group(W, "neck", "neck_02") * .040 + group(W, "tail_01", "tail_02", "tail_03", "tail_04", "tail_05") * .052 + group(W, "belly") * .026 + group(W, "thigh") * (.028 + .016 * smooth(-.27, -.33, y)) + group(W, "upperarm") * .024 + group(W, "calf") * .020 + group(W, "forearm") * (.013 + .008 * smooth(.15, .13, y)) + group(W, "hand", "foot") * .011 + group(W, "fingers", "toe") * .009 + group(W, "ear") * .010
    muzzle = smooth(.425, .470, y); cheek = smooth(.42, .37, y) * smooth(.71, .67, z); L += group(W, "head", "lip", "jaw", "tongue_01", "tongue_02") * (.0125 - .0060 * muzzle + .016 * cheek); return np.maximum(L, .005)


BLACK, SOOT, TAN, RED, PALE, SKIN = (np.array(c) for c in ((.0105, .0092, .0085), (.040, .030, .022), (.215, .112, .046), (.175, .078, .028), (.345, .232, .135), (.012, .010, .0105)))


def pattern(P, N, W):
    """0..1 share of black hair, 0..1 share of pale hair, 0..1 bare black skin (nose, lips, eye rims)."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; n1 = noise(P, 14, 4, 71) - .5; n2 = noise(P, 60, 3, 72) - .5; w = lambda *b: group(W, *b)
    body = w("pelvis", "spine_01", "spine_02", "spine_03", "rib", "scapula", "belly"); line = np.interp(y, (-.36, -.26, -.12, .02, .12, .22), (.500, .505, .492, .478, .500, .545)); dark = body * smooth(-.040, .042, z - line + n1 * .07 + n2 * .025)
    c = np.array([0, .292, .598]); up = (P[:, 1] - c[1]) * -.825 + (P[:, 2] - c[2]) * .566; dark += w("neck", "neck_02") * smooth(-.030, .045, up + n1 * .06 + n2 * .02) * .95
    dark += w("thigh") * smooth(-.05, .06, z - .455 + (x - .08) * .8 + n1 * .06) * .9; dark += w("upperarm") * smooth(-.02, .09, z - .47 + n1 * .05) * .8; tl = w("tail_01", "tail_02", "tail_03", "tail_04", "tail_05"); dark += tl * np.clip(smooth(-.35, .55, -N[:, 1] * .75 + N[:, 2] * .5 + n1 * .8) * .92 + smooth(.330, .185, z + n1 * .16 + n2 * .05), 0, 1)
    # head: black mask over the muzzle, dark rings around the eyes, sable forehead, black ears
    hd = w("head", "lip", "jaw", "tongue_01", "tongue_02"); de = np.linalg.norm(np.stack([x, y, z], 1) - EYE, axis=1); mask = smooth(.450, .492, y - (z - .69) * .28 + n1 * .020 + n2 * .010) * .97; ring = smooth(.0265, .0140, de + n2 * .006); fore = smooth(.690, .735, z) * smooth(.47, .44, y) * (.50 + .55 * smooth(.030, .006, x)); brow = np.exp(-(((x - .0235) / .0085)**2 + ((y - .455) / .010)**2 + ((z - .7275) / .0065)**2)); stripe = smooth(.0125, .0050, x) * smooth(.685, .70, z) * .75
    lowj = w("jaw") * smooth(.470, .505, y + n1 * .01) * .85; cheek_line = np.exp(-(((y - (.418 + (.66 - z) * .25)) / .010)**2)) * smooth(.70, .68, z) * smooth(.60, .62, z) * .35      # dark line down from the corner of the eye
    dark += hd * np.clip(np.maximum.reduce([mask, ring, fore * (1 - .85 * brow), stripe, lowj, cheek_line]) - .55 * brow, 0, 1); dark += w("ear") * np.clip(.80 + .3 * smooth(.2, -.2, N[:, 1]), 0, 1); toes = w("fingers", "toe") * smooth(.60, .72, noise(P * [1, .25, .25], 95, 2, 74)) * smooth(0, .4, N[:, 2]) * .55; dark = np.clip(dark + toes, 0, 1)
    pale = np.clip(w("belly") * .8 + w("spine_01", "spine_02", "spine_03") * smooth(.40, .36, z) + w("thigh", "calf") * (smooth(.055, .035, x) + .75 * smooth(-.30, -.335, y)) + w("forearm", "upperarm") * smooth(.070, .055, x) * .7 + (w("neck", "neck_02", "spine_03")) * smooth(-.030, -.075, up + n1 * .03) * .75 + hd * (smooth(.62, .59, z) * smooth(.47, .42, y) + .45 * smooth(.40, .37, y) * smooth(.70, .66, z)) + tl * smooth(.1, .8, N[:, 1]) * .55, 0, 1) * (.75 + .5 * n1)
    nose = smooth(.0150, .0122, np.sqrt((x / 1.15)**2 + ((y - .5585) / 1.0)**2 + ((z - .6635) / 1.05)**2)); return dark, np.clip(pale, 0, 1), nose

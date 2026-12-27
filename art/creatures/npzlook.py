"""Clay view of a hard.save_npz model with one color per zone.   npzlook.py model.npz out.png [az,el ...] [span=1.2] [ctr=x,y,z] [w=900] [h=700]"""
import sys, os
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quicklook import look
PAL = dict(armor=(.42, .43, .45), panel=(.30, .32, .34), frame=(.22, .22, .24), steel=(.78, .78, .80), rubber=(.12, .12, .13), hose=(.14, .13, .12), braid=(.45, .33, .20), glass=(.05, .06, .09), battery=(.35, .38, .33), accent=(.75, .33, .12), eye=(1.0, .25, .15), paint=(.36, .38, .40), window=(.10, .14, .20), cabin=(.55, .45, .30), lamp=(1, .9, .6), dark=(.06, .06, .07), blade=(.2, .2, .2), tip=(.8, .7, .2))
if __name__ == "__main__":
    from PIL import Image
    d = np.load(sys.argv[1]); o = dict(a.split("=") for a in sys.argv[3:] if "=" in a); vw = [tuple(float(x) for x in a.split(",")) for a in sys.argv[3:] if "=" not in a] or [(90, 5), (35, 12), (0, 5), (145, 18)]; v = d["v"][d["t"]].reshape(-1, 3); n = d["n"].reshape(-1, 3); c = np.repeat(np.array([PAL.get(str(z), (.5, .5, .5)) for z in d["zones"]])[d["zone"]], 3, 0)
    im = look(v, np.arange(len(v)).reshape(-1, 3), vw, (int(o.get("w", 900)), int(o.get("h", 700))), c, tuple(float(x) for x in o["ctr"].split(",")) if "ctr" in o else None, float(o["span"]) if "span" in o else None, n)
    k = int(o.get("cols", 2)); W = im.shape[1] // len(vw); r = [np.concatenate([im[:, i * W:(i + 1) * W] for i in range(j, min(j + k, len(vw)))] + [np.full((im.shape[0], W, 3), 220, np.uint8)] * max(0, j + k - len(vw)), 1) for j in range(0, len(vw), k)]; Image.fromarray(np.concatenate(r)).save(sys.argv[2]); print(sys.argv[2], len(d["t"]), "tris")

#!/usr/bin/env python3
"""Packs every effect sprite into one color and one data picture and writes data/fx_atlas.json.
   art/fx/run.sh                 paint what is missing, pack, cook
   art/fx/run.sh spark ring      paint these again first
The fireball exists twice: 64 small pictures in the atlas, and the 36 of them that burn once more three times as wide in two pictures of their own (fx_blaze_glow, fx_blaze_cover), for whoever stands next to it.
Pictures that were painted once are kept in art/fx/frames/<name>.npz, simulated ones (gas.py) come from there, too."""
import json, os, sys, time, numpy as np, cv2
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here)); sys.path.insert(0, here)
import bits
from lib import srgb, edge_fade
SIZE = 2048; store = os.path.join(here, 'frames')
# name -> (columns, rows). Order = index in the game (fx_sprite), names are a contract (docs/ASSETS.md); the ones after `crack` are ours.
SHEET = {'smoke': (8, 4), 'dust': (8, 4), 'haze': (1, 1), 'fire': (8, 8), 'muzzle_a': (2, 2), 'muzzle_b': (2, 2), 'muzzle_c': (2, 2), 'spark': (1, 1), 'glow': (1, 1), 'streak': (1, 1), 'blood_puff': (4, 4), 'blood_drop': (2, 1), 'water_drop': (1, 1), 'splash': (4, 4),
         'ripple': (1, 1), 'ring': (1, 1), 'feather': (1, 2), 'paper_bit': (2, 2), 'wood_bit': (2, 2), 'glass_bit': (2, 2), 'electric': (2, 2), 'shell_9mm': (8, 1), 'shell_rifle': (8, 1), 'shell_12g': (8, 1), 'bullet_concrete': (2, 2), 'bullet_metal': (2, 2), 'bullet_wood': (2, 2), 'bullet_glass': (2, 2),
         'bullet_cardboard': (2, 1), 'bullet_plastic': (2, 1), 'blood_splat_a': (1, 1), 'blood_splat_b': (1, 1), 'scorch': (1, 1), 'crack': (1, 1), 'tracer': (1, 1), 'chip': (2, 2), 'star': (1, 1), 'trickle': (4, 2), 'burst': (4, 4), 'spray': (10, 1)}
def load(name, again):
    p = os.path.join(store, name + '.npz')
    if hasattr(bits, name) and (again or not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(os.path.join(here, 'bits.py'))):
        f = getattr(bits, name)().astype(np.float32); os.makedirs(store, exist_ok=True); np.savez_compressed(p, f=f.astype(np.float16)); return f
    return np.load(p)['f'].astype(np.float32) if os.path.exists(p) else None
def forge(film):
    """The glow of the large fireball (blaze.py): bright cores, a dark red skin around them, black folds. A flame is orange down to its last glow and then black: a lump that slowly turns red as a whole looks like paint. In the first tenth of a second there is hardly any soot: the whole ball glows. Then the bright places get smaller and dimmer from picture to picture, and the rest is soot. How bright the brightest place is, is said by `top`."""
    out = film.copy(); n = len(film)
    for i in range(n):
        g, c = film[i, ..., 0], film[i, ..., 1]; hot = np.percentile(g[c > .3], 98.5)
        if hot < .004: out[i, ..., 0] = 0; continue
        x = g / hot; low = np.interp(i, [0, 3, 8, 14, 30], [0, .04, .26, .40, .48]); early = np.interp(i, [0, 3, 9], [.45, .70, 1.]); top = np.interp(i, [0, 8, 12, 16, 20, 24, 28, 32, n - 1], [1.10, .92, .80, .72, .64, .57, .50, .40, 0]); core = np.clip((x - low) / (1 - low), 0, 1.10) ** (1.35 * early); skin = np.clip(x, 0, 1) ** (1.9 * early)
        q = top * (.68 * core + .32 * skin); late = np.interp(i, [12, 34], [0, 1.1]); out[i, ..., 0] = cv2.GaussianBlur(q, (0, 0), late) if late > .3 else q
    return np.clip(edge_fade(out, 5), 0, 1)
def main():
    want = sys.argv[1:]; sheets, info = [], []; film = forge(np.load(os.path.join(store, 'blaze.npz'))['f'].astype(np.float32)); BURN, WIDE = len(film), film.shape[1]
    for name, (cols, rows) in SHEET.items():
        f = load(name, name in want)
        if f is None: sys.exit(f'{name}: no pictures yet, run gas.py {name}')
        if name == 'fire':                                  # the same glow, small
            k = WIDE // f.shape[1]; w = film[..., 1:] + 1e-3; small = lambda q: q.reshape(BURN, f.shape[1], k, f.shape[2], k).mean((2, 4)); f[..., 6] = 0; f[:BURN, ..., 6] = small((film[..., :1] * w)[..., 0]) / small(w[..., 0])
        n, h, w = f.shape[:3]; n = min(n, cols * rows); s = np.zeros((rows * h, cols * w, 8), np.float32); s[..., 7] = .5
        for i in range(n): y, x = i // cols * h, i % cols * w; s[y:y + h, x:x + w] = f[i]
        sheets.append(s); info.append({'name': name, 'cols': cols, 'rows': rows, 'frames': n})
    # biggest first into the lowest free place, on a grid of 32 pixels; long strips last
    G = 32; used = np.zeros((SIZE // G, SIZE // G), bool); atlas = np.zeros((SIZE, SIZE, 8), np.float32); atlas[..., 7] = .5
    for i in sorted(range(len(sheets)), key=lambda i: (sheets[i].shape[1] > 6 * sheets[i].shape[0], -max(sheets[i].shape[:2]), -sheets[i].shape[0] * sheets[i].shape[1], i)):
        h, w = sheets[i].shape[:2]; gh, gw = -(-h // G), -(-w // G); acc = np.pad(used.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0))); free = (acc[gh:, gw:] - acc[:-gh, gw:] - acc[gh:, :-gw] + acc[:-gh, :-gw]) == 0
        # keep places aligned to the size of the frames, so that small sizes never mix two sprites
        al = max(1, min(gh, gw, 4)); yy, xx = np.nonzero(free); ok = (yy % al == 0) & (xx % al == 0); yy, xx = yy[ok], xx[ok]
        if not len(yy): sys.exit(f"no room for {info[i]['name']} ({w} x {h})")
        k = np.argmin(yy * 1000 + xx); y, x = yy[k], xx[k]; used[y:y + gh, x:x + gw] = True; atlas[y * G:y * G + h, x * G:x * G + w] = sheets[i]; info[i]['rect'] = [int(x * G), int(y * G), w, h]
    out = os.path.join(root, os.environ.get('FX_OUT', 'art/out/tex')); os.makedirs(out, exist_ok=True); rng = np.random.default_rng(1)
    c = srgb(atlas[..., :3]); a = np.concatenate([c, np.clip(atlas[..., 3:4], 0, 1)], -1); m = np.stack([atlas[..., 4] * .5 + .5, atlas[..., 5] * .5 + .5, atlas[..., 6], atlas[..., 7]], -1)
    def save(name, v, dither):
        v = np.clip(v, 0, 1) * 255; 
        if dither: v = np.where(v > .3, v + rng.uniform(-.45, .45, v.shape), v)
        v = np.clip(np.round(v), 0, 255).astype(np.uint8); tmp = os.path.join(out, f'.{name}.tmp.png'); cv2.imwrite(tmp, v[..., [2, 1, 0, 3]]); os.replace(tmp, os.path.join(out, name + '.png'))
    save('fx_atlas_a', a, True); save('fx_atlas_m', m, False); C = int(np.ceil(BURN ** .5)); big = np.zeros((-(-BURN // C) * WIDE, C * WIDE, 2), np.float32)
    for i in range(BURN): y, x = i // C * WIDE, i % C * WIDE; big[y:y + WIDE, x:x + WIDE] = film[i]
    for k, n in enumerate(('fx_blaze_glow', 'fx_blaze_cover')): tmp = os.path.join(out, f'.{n}.tmp.png'); cv2.imwrite(tmp, np.clip(np.round(big[..., k] * 255), 0, 255).astype(np.uint8)); os.replace(tmp, os.path.join(out, n + '.png'))
    p = os.path.join(root, os.environ.get('FX_JSON', 'data/fx_atlas.json')); lines = ',\n  '.join(json.dumps({'name': s['name'], 'rect': s['rect'], 'cols': s['cols'], 'rows': s['rows'], 'frames': s['frames']}) for s in info)
    open(p + '.tmp', 'w').write('{"texture": "fx_atlas_a", "normal": "fx_atlas_m", "size": %d, "film": {"of": "fire", "glow": "fx_blaze_glow", "cover": "fx_blaze_cover", "cols": %d, "frames": %d}, "sprites": [\n  %s\n]}\n' % (SIZE, C, BURN, lines)); os.replace(p + '.tmp', p); print(f'{len(info)} sprites, {used.mean() * 100:.0f} % of the atlas used')
if __name__ == '__main__': main()

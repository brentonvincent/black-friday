#!/usr/bin/env python3
"""Checks that a game picture is as bright, or as dark, as the user wants it. Usage: python3 tools/brightness.py [store|dim|dark|lamp] <picture.png> ...   (the word counts for the pictures after it)
  store  lights on, flashlight off. Yardstick: the user's own picture docs/ref/1-hud_look.jpg (mean 46, middle 36, 18 % nearly black)
  dim    a dim or flickering department, lights still on
  dark   a blackout WITHOUT flashlight: too dark to play in on purpose, but a red or green light glows somewhere
  lamp   the same place WITH the flashlight: what the beam hits is easy to see
The user, 2026-12-26: "when an area of the store is dark, I want it to be a little bit more dark. That way the flashlight actually makes sense. I still would like a glowing light somewhere, a red light or a green light, but the flashlight would be necessary."
Judge pictures without the HUD; the front doors and the parking lot keep their street lights and are not judged as dark. Values are sRGB brightness, 0 to 255. A picture taken during a flash of lightning is brighter: take it again. 'blackout' is the old word for 'dark'."""
import subprocess, sys
import numpy as np
#         name: (lowest, highest) for each number that counts
RULES = {'store': {'mean': (45, 999), 'middle': (34, 999), 'dark tenth': (9, 999), 'nearly black %': (0, 20)}, 'dim': {'mean': (38, 999), 'middle': (28, 999), 'dark tenth': (8, 999), 'nearly black %': (0, 25)},
         'dark': {'mean': (4, 32), 'middle': (0, 28), 'brightest spot': (55, 999)}, 'lamp': {'mean': (33, 95), 'beam': (60, 200), 'glaring white %': (0, 3)}}
def look(path):
    raw = subprocess.run(['magick', path, '-resize', '480x270!', '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    c = np.frombuffer(raw, np.uint8).reshape(270, 480, 3).astype(float); v = c @ [.2126, .7152, .0722]
    return {'mean': v.mean(), 'middle': np.median(v), 'dark tenth': np.percentile(v, 10), 'nearly black %': 100 * (v < 16).mean(), 'brightest spot': np.percentile(c.max(2), 99.5), 'beam': np.percentile(v[70:200, 130:350], 75), 'glaring white %': 100 * (v > 250).mean()}
if __name__ == '__main__':
    args, bad = ['dark' if a == 'blackout' else a for a in sys.argv[1:]], 0
    if not args: sys.exit(__doc__)
    if unknown := [a for a in args if a not in RULES and '.' not in a]: sys.exit(f'unknown word {unknown[0]!r}: use store, dim, dark or lamp')
    kind = next((a for a in args if a in RULES), 'store') if args[0] not in RULES else args[0]       # "<picture> dark" works too
    for a in args:
        if a in RULES: kind = a; continue
        got = look(a); wrong = [f'{k} {"too low" if got[k] < lo else "too high"} ({lo} to {hi})' for k, (lo, hi) in RULES[kind].items() if not lo <= got[k] <= hi]; bad += bool(wrong)
        print(f"{'ok ' if not wrong else 'BAD'} {kind:5s} " + '  '.join(f'{k} {got[k]:5.1f}' for k in RULES[kind]) + f"  {a}" + (f"   <- {', '.join(wrong)}" if wrong else ''))
    sys.exit(1 if bad else 0)

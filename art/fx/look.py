#!/usr/bin/env python3
"""Plays a scene of the real game and lays chosen moments side by side on one sheet: the way to judge an effect.
   art/fx/look.py hits out.png [--only metal,wood] [--at 1,2,4,8] [--crop x0,y0,x1,y1] [--cols 5] [--width 640] [--size 1280x720] [--preset high] [--set key=value]
   art/fx/look.py boom out.png --mp4 film.mp4          the same scene as a film with 60 pictures per second
scene = a file in art/fx/scripts, commands as in tests/scripts/README.md. Blocks are separated by empty lines, the first one prepares everything. The line `look <name> 1,2,4,8` in a block takes
pictures that many steps (1/60 s) after this place; each such name becomes one row of the sheet. The same name again in the same block goes on counting (hold fire, look a 1, release fire, look a 2,4,8). The game's own look commands (look 90 0, look enemy, look at x y z) stay what they are. --at replaces the numbers, --only leaves out all other blocks, --crop cuts out a part (in shares of the picture),
--soft draws with the processor (tools/soft.sh): slow, but it also works while somebody plays. Then better --preset low --size 960x540."""
import argparse, os, shutil, subprocess, sys, tempfile, glob, cv2, numpy as np
a = argparse.ArgumentParser(); a.add_argument('scene'); a.add_argument('out')
for n, d in (('at', ''), ('only', ''), ('crop', '0,0,1,1'), ('cols', 5), ('width', 640), ('size', '1280x720'), ('preset', 'high'), ('mp4', ''), ('game', 'build/fx/blackfriday'), ('warm', 10)): a.add_argument('--' + n, default=d, type=type(d))
a.add_argument('--set', action='append', default=[]); a.add_argument('--soft', action='store_true'); o = a.parse_args(); here = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(os.path.dirname(here)))
src = o.scene if os.path.exists(o.scene) else os.path.join(here, 'scripts', o.scene + '.txt'); d = tempfile.mkdtemp(prefix='look_', dir=os.environ.get('FX_TMP')); blocks = open(src).read().split('\n\n'); keep = [k for k in o.only.split(',') if k]
if keep: blocks = blocks[:1] + [b for b in blocks[1:] if any(l.split()[:2] == ['look', k] for l in b.splitlines() for k in keep)]
out, rows, clock = [f'warm {o.warm}'], [], {}
for l in '\n\n'.join(blocks).splitlines():
    w = l.split()
    if len(w) != 3 or w[0] != 'look' or w[1].lstrip('-')[:1].isdigit() or not w[2][:1].isdigit(): out += (['film off'] if o.mp4 and not w else []) + [l]; continue
    at = [int(k) for k in (o.at or w[2]).split(',')]; now = clock.get(w[1], 0); at = [k for k in at if k > now or k == 0]; old = next((r for r in rows if r[0] == w[1]), None)
    if old: old[1].extend(at)
    else: rows.append((w[1], list(at)))
    if o.mp4:
        if not at: continue
        out += ([f'film {d}/{w[1]} 60'] if not old else []) + [f'wait frames {at[-1] - now}']; os.makedirs(f'{d}/{w[1]}', exist_ok=True); clock[w[1]] = at[-1]; continue
    for k in at:
        if k > now: out.append(f'wait frames {k - now}')
        out.append(f'shot {d}/{w[1]}_{k:05d}.png'); now = k
    clock[w[1]] = now
open(d + '/s.txt', 'w').write('\n'.join(out) + '\n'); extra = sum([['--set', s] for s in o.set], [])
try:
    r = subprocess.run([*(['tools/soft.sh'] if o.soft else ['tools/gpu.sh', 'light']), o.game, '--size', o.size, '--set', 'preset=' + o.preset, *extra, '--script', d + '/s.txt'], capture_output=True, text=True, env=dict(os.environ, XDG_DATA_HOME=d + '/home')); log = r.stdout + r.stderr
    for l in log.splitlines():
        if 'ERROR' in l or 'WARN' in l or ' failed,' in l or 'fx:' in l or '  event ' in l or ('s.txt:' in l and '=' in l): print(l[:240])
    if o.mp4:
        for n, at in rows: f = o.mp4 if len(rows) == 1 else o.mp4.replace('.mp4', f'_{n}.mp4'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '60', '-i', f'{d}/{n}/f%05d.png', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f], stdin=subprocess.DEVNULL); print(f)
    x0, y0, x1, y1 = map(float, o.crop.split(',')); sheet = []
    for n, at in rows:
        ims = []
        for k in at:
            im = cv2.imread(f'{d}/{n}/f{k - 1:05d}.png' if o.mp4 else f'{d}/{n}_{k:05d}.png')
            if im is None: continue
            h, w = im.shape[:2]; im = im[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]; im = cv2.resize(im, (o.width, round(im.shape[0] * o.width / im.shape[1])), interpolation=cv2.INTER_AREA if im.shape[1] > o.width else cv2.INTER_CUBIC)
            for c, t in ((0, 3), (255, 1)): cv2.putText(im, f'{n} {k}', (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (c, c, c), t, cv2.LINE_AA)
            ims.append(im)
        cols = max(len(at) for _, at in rows) if len(rows) > 1 else o.cols
        while ims and len(ims) % cols: ims.append(np.zeros_like(ims[0]))
        sheet += [np.concatenate(ims[k:k + cols], 1) for k in range(0, len(ims), cols)]
    if not sheet: print(log[-3000:]); sys.exit(1)
    cv2.imwrite(o.out, np.concatenate(sheet, 0)); print(o.out, 'exit', r.returncode)
finally: shutil.rmtree(d, ignore_errors=True)
